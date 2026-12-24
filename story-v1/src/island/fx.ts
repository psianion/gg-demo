import * as THREE from 'three';
import { COOL, Pool, put3, shardMaterial } from './fire';
import { gust, LIFE, random, WIND } from './life';

// WHAT HIS WORK GIVES OFF. Sparks where a flame catches, a wisp of smoke where one dies, dust where a foot comes
// down at a scurry or he lands, and the glow round every small light: a flash as the lantern takes, a halo while it
// burns, one on the taper, one on each firefly. The sparks, the smoke and the dust are the fire's own faceted shards
// (fire.ts); a glow is a soft disc that faces the lens and adds its light to what is behind it, since nothing here
// blooms. chips.ts says when and where: it hangs them on what the goblin's tracks and his feet do.
//
// All of it lives in the kit's space, so it rides the island's bob. Fixed pools, nothing allocated per frame.

const SPARKS = 128, PUFFS = 180, GLOWS = 30, FLASHES = 8;
// dust is the camp's trodden earth, smoke a pale grey. By night the dust is down in the firelight, where he walks,
// and the smoke has risen out of it, into the moon's
const DUST = { day: new THREE.Color('#c4b08f'), night: new THREE.Color('#8a6444') };
// what the rain throws up off the ground, and the snow: water's grey-blue, snow's white
const DROP = { day: new THREE.Color('#dfe8f2'), night: new THREE.Color('#93a4c8') };
const SMOKE = { day: new THREE.Color('#d8d2ca'), night: new THREE.Color('#6a7088'), hot: new THREE.Color('#e0935a') };

const smoothstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** A glow the caller keeps: where it is (kit space), how wide across (metres), how strong (0: not drawn). */
export interface Glow { at: THREE.Vector3; size: number; colour: THREE.Color; strength: number }

export interface Fx {
  group: THREE.Group;
  /** a steady glow: set its place, size and strength each frame */
  glow(colour: THREE.ColorRepresentation): Glow;
  /** a flash at a point: it swells to `size` across and is gone in `life` seconds */
  flash(at: THREE.Vector3, colour: THREE.ColorRepresentation, size: number, life: number, strength?: number): void;
  /** n sparks thrown from a point at about `speed` m/s, mostly upward */
  sparks(at: THREE.Vector3, n: number, speed: number): void;
  /** n puffs of smoke rising from a point; `hot`: lit from below by a flame as they leave it; `size`: times a wick's,
   *  spread as wide (a cloud's own mist) */
  wisp(at: THREE.Vector3, n: number, hot?: boolean, size?: number): void;
  /** n puffs of dust from the ground at a point, about `size` across, thrown (vx, vz) and outward */
  dust(at: THREE.Vector3, n: number, size: number, vx: number, vz: number): void;
  /** a drop meets the ground: n flecks thrown up and gone at once; `soft`: a flake's, which only settle */
  splash(at: THREE.Vector3, n: number, soft?: boolean): void;
  /** a drop lets go of whatever it hung from at a point, falls to `ground` and breaks there */
  drip(at: THREE.Vector3, ground: number): void;
  /** `on` is 0 under reduced motion; `dark` is how far night has fallen, for the dust and the smoke */
  update(dt: number, on: number, dark: number): void;
}

const c = new THREE.Color(), tone = new THREE.Color(), fell = new THREE.Vector3();

/** What an act gives off, hung on its own places along the track: each fires as the performance plays past it. Put past
 *  one (a skip) it does not; taken back over one and on again (the haul, which is the scroll's) it does not again */
export class Cues {
  private was = NaN;
  private most = -Infinity;
  private list: [number, () => void][];
  constructor(list: [number, () => void][]) {
    this.list = list.filter(([at]) => Number.isFinite(at)).sort((a, b) => a[0] - b[0]);
  }
  /** the performance is at p; `live`: it played there from the last frame */
  at(p: number, live: boolean): void {
    if (live && p >= this.was) {
      for (const [at, fire] of this.list) if (at > this.was && at <= p && at > this.most) fire();
      this.most = Math.max(this.most, p);
    } else if (!live) this.most = p;
    this.was = p;
  }
}

export function createFx(): Fx {
  const sparks = new Pool(SPARKS, new THREE.OctahedronGeometry(1, 0), shardMaterial(0.35, false));
  const puffs = new Pool(PUFFS, new THREE.IcosahedronGeometry(1, 0), shardMaterial(1, true));
  puffs.mesh.renderOrder = 1; // over the sky's wash, as the fire's smoke is
  const kind = new Uint8Array(PUFFS); // 0 dust, 1 smoke, 2 smoke lit from below, 3 a splash, 4 a flake settling, 5 a drop falling

  // ---- the glows: one quad each, turned to the lens in the shader and brought a little toward it, so a glow lies
  // over the light it belongs to but behind whatever stands nearer. In Beat 3's freeze they go out (table.ts shares
  // its pencil into `uPencil`, as it does for the shards)
  const quad = new THREE.InstancedBufferGeometry();
  quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  quad.setIndex([0, 1, 2, 0, 2, 3]);
  const gAt = new THREE.InstancedBufferAttribute(new Float32Array(GLOWS * 4), 4); // its place, and half its width
  const gTint = new THREE.InstancedBufferAttribute(new Float32Array(GLOWS * 4), 4); // its colour, and its strength
  gAt.setUsage(THREE.DynamicDrawUsage);
  gTint.setUsage(THREE.DynamicDrawUsage);
  quad.setAttribute('at', gAt);
  quad.setAttribute('tint', gTint);
  quad.instanceCount = GLOWS;
  const glowMaterial = new THREE.ShaderMaterial({
    uniforms: { uPencil: { value: 0 } },
    vertexShader: /* glsl */ `
      attribute vec4 at; attribute vec4 tint;
      varying vec2 vAcross; varying vec4 vTint;
      void main() {
        vAcross = position.xy;
        vTint = tint;
        float metre = length(modelViewMatrix[0].xyz);
        vec4 mv = modelViewMatrix * vec4(at.xyz, 1.0);
        mv.xy += position.xy * at.w * metre;
        mv.z += at.w * metre * 0.5;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uPencil;
      varying vec2 vAcross; varying vec4 vTint;
      void main() {
        float a = max(0.0, 1.0 - length(vAcross));
        a = a * a * (3.0 - 2.0 * a);
        gl_FragColor = vec4(vTint.rgb, a * a * vTint.a * (1.0 - uPencil));
        #include <colorspace_fragment>
      }
    `,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
  });
  const glows = new THREE.Mesh(quad, glowMaterial);
  glows.frustumCulled = false;
  glows.renderOrder = 2;

  const group = new THREE.Group();
  group.add(sparks.mesh, puffs.mesh, glows);

  const kept: Glow[] = [];
  const flashes = Array.from({ length: FLASHES }, () => ({ at: new THREE.Vector3(), colour: new THREE.Color(), size: 0, life: 0, age: 0, strength: 0 }));

  const puff = (k: number, x: number, y: number, z: number, vx: number, vy: number, vz: number, size: number, life: number) => {
    const i = puffs.take(size, (0.4 + 0.9 * random()) * (random() < 0.5 ? -1 : 1));
    if (i < 0) return;
    kind[i] = k;
    put3(puffs.p, i, x, y, z);
    put3(puffs.v, i, vx, vy, vz);
    puffs.life[i] = life;
  };

  return {
    group,

    glow(colour) {
      const g = { at: new THREE.Vector3(), size: 0, colour: new THREE.Color(colour), strength: 0 };
      kept.push(g);
      return g;
    },

    flash(at, colour, size, life, strength = 1) {
      const f = flashes.find((x) => x.age >= x.life) ?? flashes[0];
      f.at.copy(at);
      f.colour.set(colour);
      Object.assign(f, { size, life, age: 0, strength });
    },

    sparks(at, n, speed) {
      for (; n > 0; n--) {
        const i = sparks.take(0.007 + 0.009 * random(), 6 + 14 * random());
        if (i < 0) return;
        // thrown in a cone about straight up, a few low and wide
        const round = random() * Math.PI * 2, out = random() ** 0.7, v = speed * (0.45 + 0.75 * random());
        put3(sparks.p, i, at.x, at.y, at.z);
        put3(sparks.v, i, Math.cos(round) * out * v * 0.75, (1 - 0.55 * out) * v, Math.sin(round) * out * v * 0.75);
        sparks.life[i] = 0.32 + 0.5 * random() ** 1.6;
      }
    },

    wisp(at, n, hot = false, size = 1) {
      const wide = 0.03 * size;
      for (let j = 0; j < n; j++)
        puff(hot ? 2 : 1, at.x + (random() - 0.5) * wide, at.y + (size > 1 ? (random() - 0.5) * wide * 0.4 : j * 0.018), at.z + (random() - 0.5) * wide,
          (random() - 0.5) * 2 * wide, (0.3 + 0.2 * random()) / Math.sqrt(size), (random() - 0.5) * 2 * wide, (0.016 + 0.012 * random()) * Math.sqrt(size) * 1.3, 1.0 + 0.8 * random());
    },

    splash(at, n, soft = false) {
      for (let j = 0; j < n; j++) {
        const round = random() * Math.PI * 2, out = soft ? 0.05 : 0.25 + 0.3 * random();
        puff(soft ? 4 : 3, at.x, at.y + (soft ? 0.05 : 0.01), at.z, Math.cos(round) * out, soft ? -0.05 : 0.7 + 0.5 * random(), Math.sin(round) * out,
          soft ? 0.016 : 0.007 + 0.006 * random(), soft ? 0.7 : 0.2 + 0.1 * random());
      }
    },

    drip(at, ground) {
      puff(5, at.x, at.y, at.z, 0, 0, 0, 0.018, 0.25 + Math.sqrt(Math.max(0.02, at.y - ground) / 4.5));
    },

    dust(at, n, size, vx, vz) {
      for (let j = 0; j < n; j++) {
        const round = random() * Math.PI * 2, out = 0.25 + 0.55 * random();
        puff(0, at.x + Math.cos(round) * size * 0.6, at.y + size * 0.3 * random(), at.z + Math.sin(round) * size * 0.6,
          vx + Math.cos(round) * out, 0.12 + 0.3 * random(), vz + Math.sin(round) * out, size * (0.55 + 0.6 * random()), 0.42 + 0.4 * random());
      }
    },

    update(dt, on, dark) {
      // ---- the glows are drawn whatever the motion: a lit lantern has its halo standing still too
      let n = 0;
      const put = (at: THREE.Vector3, size: number, colour: THREE.Color, strength: number) => {
        if (n >= GLOWS || strength <= 1e-3 || size <= 0) return;
        gAt.setXYZW(n, at.x, at.y, at.z, size / 2);
        gTint.setXYZW(n, colour.r, colour.g, colour.b, strength);
        n++;
      };
      for (const g of kept) put(g.at, g.size, g.colour, g.strength);
      for (const f of flashes) {
        if (f.age >= f.life) continue;
        f.age += dt;
        const k = Math.min(1, f.age / f.life);
        // out fast, then dying away: most of its width in the first fifth of its life
        put(f.at, f.size * (0.35 + 0.65 * smoothstep(0, 0.2, k)), f.colour, f.strength * (1 - k) * (1 - k));
      }
      quad.instanceCount = n;
      gAt.needsUpdate = gTint.needsUpdate = true;
      glows.visible = n > 0;

      if (!on) {
        // reduced motion: nothing is thrown, nothing drifts
        if (sparks.mesh.visible) {
          sparks.clear();
          puffs.clear();
          sparks.mesh.visible = puffs.mesh.visible = false;
        }
        return;
      }
      sparks.mesh.visible = puffs.mesh.visible = true;
      const t = LIFE.uTime.value;

      const drag = Math.exp(-2.2 * dt);
      for (let i = 0; i < SPARKS; i++) {
        if (!sparks.live[i]) continue;
        const age = (sparks.age[i] += dt), life = sparks.life[i];
        if (age >= life) {
          sparks.end(i);
          continue;
        }
        const k = age / life, j = i * 3, P = sparks.p, V = sparks.v;
        // a spark is thrown, not carried: it arcs and falls, losing its speed to the air
        V[j] *= drag;
        V[j + 1] = V[j + 1] * drag - 4.2 * dt;
        V[j + 2] *= drag;
        P[j] += V[j] * dt;
        P[j + 1] += V[j + 1] * dt;
        P[j + 2] += V[j + 2] * dt;
        sparks.turn[i] += sparks.spin[i] * dt;
        sparks.put(i, sparks.size[i] * smoothstep(0, 0.05, k) * (1 - smoothstep(0.55, 1, k)));
        const cool = Math.min(1, k * (0.75 + 0.4 * sparks.seed[i])) * (COOL.length - 3);
        const m = Math.min(COOL.length - 2, Math.floor(cool));
        c.copy(COOL[m]).lerp(COOL[m + 1], cool - m);
        const twinkle = 1 + 0.3 * (1 - k) * Math.sin(t * (22 + 12 * sparks.seed[i]) + sparks.seed[i] * 40);
        sparks.tint.setXYZW(i, c.r * twinkle, c.g * twinkle, c.b * twinkle, 1);
      }

      const settle = Math.exp(-4.5 * dt), drift = Math.exp(-0.9 * dt);
      for (let i = 0; i < PUFFS; i++) {
        if (!puffs.live[i]) continue;
        const age = (puffs.age[i] += dt), life = puffs.life[i];
        if (age >= life) {
          puffs.end(i);
          if (kind[i] === 5) this.splash(fell.fromArray(puffs.p, i * 3), 2);
          continue;
        }
        const k = age / life, j = i * 3, P = puffs.p, V = puffs.v, sd = puffs.seed[i] * 6.2832;
        if (kind[i] === 0) {
          // dust is kicked out along the ground, stops short and hangs as it thins
          V[j] *= settle;
          V[j + 1] = V[j + 1] * settle + 0.05 * dt;
          V[j + 2] *= settle;
          puffs.put(i, puffs.size[i] * (0.6 + 1.5 * smoothstep(0, 0.5, k)) * smoothstep(0, 0.08, k));
          tone.copy(DUST.day).lerp(DUST.night, dark);
          puffs.tint.setXYZW(i, tone.r, tone.g, tone.b, 0.5 * smoothstep(0, 0.1, k) * (1 - smoothstep(0.3, 1, k)));
        } else if (kind[i] === 5) {
          // it swells where it hangs, a quarter of a second, then falls
          if (age > 0.25) V[j + 1] -= 9 * dt;
          puffs.put(i, puffs.size[i] * smoothstep(0, 0.2, age));
          tone.copy(DROP.day).lerp(DROP.night, dark).multiplyScalar(0.78);
          puffs.tint.setXYZW(i, tone.r, tone.g, tone.b, 0.9);
        } else if (kind[i] >= 3) {
          // a drop's flecks go up and fall back; a flake lies where it came down and is gone
          if (kind[i] === 3) V[j + 1] -= 9 * dt;
          puffs.put(i, puffs.size[i] * smoothstep(0, 0.1, k) * (1 - smoothstep(0.6, 1, k)));
          tone.copy(DROP.day).lerp(DROP.night, dark);
          puffs.tint.setXYZW(i, tone.r, tone.g, tone.b, 0.85);
        } else {
          // smoke rises, sways and leans downwind, swelling as it thins
          const w = 0.3 * gust(P[j], P[j + 2], t);
          V[j] = (V[j] + (0.22 * Math.sin(P[j + 1] * 5 + t * 1.1 + sd) + WIND.x * w) * dt) * drift;
          V[j + 1] *= drift;
          V[j + 2] = (V[j + 2] + (0.22 * Math.cos(P[j + 1] * 4.3 - t * 0.9 + sd * 1.7) + WIND.z * w) * dt) * drift;
          puffs.put(i, puffs.size[i] * (1 + 2.6 * k) * smoothstep(0, 0.12, k));
          tone.copy(SMOKE.day).lerp(SMOKE.night, dark);
          if (kind[i] === 2) tone.lerp(SMOKE.hot, 0.6 * (1 - smoothstep(0, 0.25, k)));
          puffs.tint.setXYZW(i, tone.r, tone.g, tone.b, 0.42 * smoothstep(0, 0.12, k) * (1 - smoothstep(0.3, 1, k)));
        }
        P[j] += V[j] * dt;
        P[j + 1] += V[j + 1] * dt;
        P[j + 2] += V[j + 2] * dt;
        puffs.turn[i] += puffs.spin[i] * dt;
      }

      sparks.mesh.instanceMatrix.needsUpdate = puffs.mesh.instanceMatrix.needsUpdate = true;
      sparks.tint.needsUpdate = puffs.tint.needsUpdate = true;
    },
  };
}
