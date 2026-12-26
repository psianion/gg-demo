import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { COORD, FRONT } from './blockout';
import type { Dock } from './dock';
import type { Fx } from './fx';
import type { Built } from './kit';
import { gust, hinge, HINGED, LIFE, random, seedOf, SKY, WIND } from './life';
import { ride, seats } from './meadow';
import { breathe } from '../stage/slices';

// THE CAMP ANSWERS, and lives a little of its own. Two things are here:
//
//   - what moves because something happened to it: the rope quivers at each pull, the lantern swings once it is lit and in
//     the rain's wind, the signpost's boards wobble as the rope is tied to it, the chest's lid rattles at a thump, the sack
//     squirms before the skeletons are out of it and sags after, the die leaves a dent where it lands. chips.ts and table.ts
//     say when. What is merged into the island (kit.ts) turns in its shader (life.ts HINGED); springs here say how far;
//   - what comes and goes: butterflies by day, moths round the lit lantern by night, a robin that leaves when the goblin
//     comes by, leaves off the big tree; puddles and drips with the rain, a cap on every top with the snow, and prints in it.
//     The wet and the settled snow follow the weather at a pace of their own (SKY), so none of it is there at a stroke.
//
// Where a thing is follows from the island's clock and the weather; only the springs, the robin and the prints remember.
// Under reduced motion each stands where it rests: the butterflies on their flowers, the leaves on the grass.
// None of it is on the drawing: each waits for the paint to have passed the ground it is over.
//
// All of it in the kit's space, Y up.

const KIT = '/models/kit/';
const DEG = Math.PI / 180;
// how long the snow takes to settle and to melt, the ground to be wet through and to dry, in seconds
const COVER = { in: 4.5, out: 3.2 }, WET = { in: 2.5, out: 9 };
const PRINTS = 56, DENTS = 2;

const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const toward = (x: number, to: number, up: number, down: number) => (to > x ? Math.min(to, x + up) : Math.max(to, x - down));
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const hash = (i: number, k: number) => seedOf(i + 1.3, k + 0.7);

export interface Camp {
  /** what flies and falls: it moves, so the snow does not lie on it facet by facet (chips.ts dresses it as the goblin) */
  movers: THREE.Group;
  /** the lantern has just been lit */
  lit(): void;
  /** he heaves on the rope, or draws its knot tight: `k` how hard */
  heave(k: number): void;
  tied(): void;
  /** something heavy comes down near by */
  jolt(k: number): void;
  /** a foot comes down at a place, in snow if there is any */
  print(at: THREE.Vector3, yaw: number): void;
  /** dent `i`, `size` across, at a place on the turf: how far it is there, 0 to 1 */
  dent(i: number, at: THREE.Vector3, size: number, k: number): void;
  /** once a frame, SKY's rain, snow and night set. `lantern`: how far it is lit; `place`: where along the story what is being acted
   *  is, NaN if nothing is; `p`: where the story itself is; `out`: the skeletons are out of the sack; `put`: the look has been
   *  set at a stroke, not reached */
  at(dt: number, on: number, lantern: number, place: number, p: number, out: boolean, put: boolean): void;
}

/** `lampAt` is where the lantern's light is: kept there as it swings. */
export async function createCamp(built: Built, dock: Dock, fx: Fx, lamp: THREE.PointLight | undefined, lampAt: THREE.Vector3, popped: (x: number, z: number) => number, turfAt: (x: number, y: number) => number, sky: THREE.Color): Promise<Camp> {
  const { root } = built, goblin = built.goblin.node;
  const loader = new GLTFLoader();
  const [butterflyFile, mothFile, birdFile, puddleFile] = await Promise.all(['butterfly', 'moth', 'bird', 'puddle'].map((n) => loader.loadAsync(`${KIT}${n}__a.glb`)));
  const pieceOf = (slot: string) => root.children.find((o) => o.userData.slot === slot);
  /** the ground at a place of the kit's */
  const turf = (x: number, z: number) => turfAt(x, -z);
  const up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), w = new THREE.Vector3();
  const q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m = new THREE.Matrix4(), e = new THREE.Euler(0, 0, 0, 'YXZ');
  const movers = new THREE.Group();
  root.add(movers);

  // ---------------------------------------------------------------------------------------------------------------
  // what hangs or is hinged: where each turns about (life.ts HINGED), and its springs
  root.updateMatrixWorld(true);
  const hinges = HINGED.map(([slot, node]) => {
    const piece = pieceOf(slot), part = piece?.getObjectByName(node);
    return { at: part ? root.worldToLocal(part.getWorldPosition(new THREE.Vector3())) : new THREE.Vector3(), turn: piece?.quaternion.clone() ?? new THREE.Quaternion() };
  });
  const [LANTERN, LID, BOARD] = [0, 1, 2];
  /** a part goes to a turn of `a` radians about an axis of the kit's */
  const swing = (i: number, axis: THREE.Vector3, a: number) => {
    q.setFromAxisAngle(axis, a);
    LIFE.uSwing.value[i].set(q.x, q.y, q.z, q.w);
  };
  const lampRest = lampAt.clone();
  const lean = { x: 0, z: 0, vx: 0, vz: 0 }; // the lantern's, in radians, the way its foot goes
  const lid = { a: 0, v: 0, more: 0 };
  const boards = [0, 1, 2].map((i) => ({ a: 0, v: 0, w: 17 + 4 * i }));
  const hingeAxis = new THREE.Vector3(1, 0, 0).applyQuaternion(hinges[LID].turn), nail = new THREE.Vector3(0, 0, 1).applyQuaternion(hinges[BOARD].turn);

  // ---- the rope's quiver, in its own shader over whichever of its shapes it is in: taut from his hands over the edge and
  // down, or from the edge to the post
  const taut = { uTaut: { value: new THREE.Vector3() } }; // how far it goes while hauled, once tied; the seconds since
  let rope: THREE.Mesh | undefined;
  dock.rope.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) rope = o as THREE.Mesh;
  });
  const shapes = (name: string) => rope?.morphTargetInfluences?.[rope.morphTargetDictionary?.[name] ?? -1] ?? 0;
  const inShader = (material: THREE.Material, uniforms: Record<string, THREE.IUniform>, name: string, pars: string, body: string) => {
    const before = material.onBeforeCompile, key = material.customProgramCacheKey;
    material.onBeforeCompile = (shader, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${pars}`).replace('#include <morphtarget_vertex>', `#include <morphtarget_vertex>\n${body}`);
    };
    material.customProgramCacheKey = () => `${key.call(material)}|${name}`;
    material.needsUpdate = true;
  };
  if (rope)
    inShader(rope.material as THREE.Material, taut, 'taut', 'uniform vec3 uTaut;', /* glsl */ `{
      float tt = uTaut.z;
      float held = 3.1416 * clamp((transformed.z - 3.45) / 1.1, 0.0, 1.0), down = 3.1416 * clamp((0.1 - transformed.y) / 3.3, 0.0, 1.0);
      transformed.xy += uTaut.x * (sin(held) * vec2(sin(tt * 41.0), 0.7 * sin(tt * 47.0)) + vec2(sin(down) * sin(tt * 31.0) + 0.6 * sin(3.0 * down) * sin(tt * 53.0), 0.0));
      float along = clamp((transformed.z - 0.45) / 2.95, 0.0, 1.0);
      transformed.y += uTaut.y * (sin(3.1416 * along) * sin(tt * 37.0) + 0.5 * sin(6.2832 * along) * sin(tt * 59.0));
    }`);
  const pull = { haul: 0, tied: 0, t: 0 };

  // ---- the sack: lumps that travel about in it while it is full of bones, away from its two ends (he has it by the
  // mouth). Dropped empty it slumps: out of its `full` shape, which is how table.ts takes it on at u 8
  const sack = pieceOf('sack');
  const bag = { uBag: { value: new THREE.Vector2() } }; // how full of life, the seconds
  const bagged: THREE.Mesh[] = [];
  sack?.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || mesh.morphTargetDictionary?.full === undefined) return;
    bagged.push(mesh);
    const material = mesh.material as THREE.MeshStandardMaterial;
    material.flatShading = true; // its facets as they bulge
    inShader(material, bag, 'bag', 'uniform vec2 uBag;', /* glsl */ `{
      vec3 r = transformed - vec3(0.0, 0.1, 0.0);
      vec3 n = r / max(length(r), 1e-3);
      float t = uBag.y;
      vec3 a = normalize(vec3(sin(t * 3.1), 0.55 + 0.4 * sin(t * 4.3), 0.7 * sin(t * 2.3 + 1.0)));
      vec3 b = normalize(vec3(sin(t * 3.7 + 2.6), 0.5 + 0.4 * sin(t * 5.1 + 1.0), 0.7 * sin(t * 2.9 + 4.0)));
      float lump = pow(max(dot(n, a), 0.0), 9.0) + pow(max(dot(n, b), 0.0), 9.0);
      transformed += n * uBag.x * (0.01 + 0.17 * lump) * (1.0 - smoothstep(0.14, 0.3, abs(transformed.z)));
    }`);
  });
  const sackCap = sack?.getObjectByName('cap');
  const sackRest = sack?.position.clone();
  let squirm = 0;
  const sag = { a: 0, v: 0 };

  // ---------------------------------------------------------------------------------------------------------------
  await breathe();
  // the caps of snow (kit.ts places them, one mesh): each facet grows from its own middle, in an order of its own, till they
  // meet; on a part that swings they swing with it
  const capped = { uCap: { value: 0 } };
  const caps: THREE.Mesh[] = [];
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || !(mesh.material as THREE.Material).userData.snow) return;
    caps.push(mesh);
    mesh.castShadow = mesh.visible = false; // (it lies on what throws the shadow)
    const p = mesh.geometry.getAttribute('position'), anchor = mesh.geometry.getAttribute('anchor'), life = mesh.geometry.getAttribute('life') as THREE.BufferAttribute;
    if (!anchor) return;
    const mid = new Float32Array(p.count * 4);
    for (let i = 0; i < p.count; i += 3) {
      const [x, y, z] = [0, 1, 2].map((c) => (p.getComponent(i, c) + p.getComponent(i + 1, c) + p.getComponent(i + 2, c)) / 3);
      const seed = hash(x * 9, z * 7);
      const on = hinges.findIndex(({ at }, h) => {
        const piece = pieceOf(HINGED[h][0]);
        if (!piece || Math.abs(anchor.getX(i) - piece.position.x) + Math.abs(anchor.getZ(i) - piece.position.z) > 1e-3) return false;
        return h === LID || (h === LANTERN ? y < at.y - 0.02 && Math.hypot(x - at.x, z - at.z) < 0.3 : y > at.y && y < at.y + 0.22);
      });
      for (let j = i; j < i + 3; j++) {
        mid.set([x, y - 0.02, z, seed], j * 4);
        if (on >= 0) life.setXYZW(j, hinge(on), hinges[on].at.x, hinges[on].at.y, hinges[on].at.z);
      }
    }
    mesh.geometry.setAttribute('mid', new THREE.BufferAttribute(mid, 4));
  });
  if (caps.length) {
    const material = caps[0].material as THREE.Material, before = material.onBeforeCompile, key = material.customProgramCacheKey;
    material.onBeforeCompile = (shader, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, capped);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec4 mid;\nuniform float uCap;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = mix(mid.xyz, transformed, smoothstep(mid.w * 0.6, mid.w * 0.6 + 0.4, uCap));');
    };
    material.customProgramCacheKey = () => `${key.call(material)}|cap`;
  }

  await breathe();
  // ---- the puddles: level water, a little of the sky in it and rings where drops fall. One mesh; each spreads from its
  // middle, once the paint is there
  const pool = { uPool: { value: 0 }, uSkyIn: { value: sky }, uTime: LIFE.uTime, uLife: LIFE.uLife, uRain: { value: 0 } };
  const puddles = (() => {
    const parts: THREE.BufferGeometry[] = [];
    puddleFile.scene.updateMatrixWorld(true);
    puddleFile.scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      for (const [x, y, z, yaw, size] of built.life.puddles) {
        const g = (mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone()).applyMatrix4(mesh.matrixWorld);
        g.applyMatrix4(m.compose(v.set(x, z, -y), q.setFromAxisAngle(up, yaw * DEG), w.setScalar(size)));
        const anchor = new Float32Array(g.getAttribute('position').count * 4);
        for (let i = 0; i < anchor.length; i += 4) anchor.set([x, z, -y, 1], i);
        g.setAttribute('anchor', new THREE.BufferAttribute(anchor, 4));
        parts.push(g);
      }
    });
    const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.12, flatShading: true });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, FRONT, pool);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${COORD}\nattribute vec4 anchor;\nuniform float uPool;\nvarying vec3 vPlAt;`)
        .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
          vPlAt = position;
          float plK = uPool * smoothstep(0.0, 0.9, rvCoord(anchor.xyz) - uFront);
          transformed = anchor.xyz + (position - anchor.xyz) * vec3(plK) - vec3(0.0, 0.03 * (1.0 - plK), 0.0);`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', /* glsl */ `#include <common>
          uniform vec3 uSkyIn; uniform float uTime; uniform float uLife; uniform float uRain;
          varying vec3 vPlAt;
          float plHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
          float plRings(vec2 p) {
            // drops in a grid of cells, each falling somewhere else in its cell every time
            float s = 0.0;
            for (int i = 0; i < 2; i++) {
              vec2 g = p * 3.2 + float(i) * 0.5, c = floor(g);
              float t = uTime * 1.3 + plHash(c + float(i) * 7.0) * 9.0, k = fract(t), n = floor(t);
              float d = length(g - c - 0.3 - 0.4 * vec2(plHash(c + n), plHash(c + n + 3.0)));
              s += (1.0 - k) * (1.0 - smoothstep(0.02, 0.06, abs(d - k * 0.3)));
            }
            return s;
          }`)
        .replace('#include <fog_fragment>', /* glsl */ `#include <fog_fragment>
          float plF = pow(1.0 - clamp(dot(normalize(vViewPosition), normal), 0.0, 1.0), 2.0);
          gl_FragColor.rgb = mix(gl_FragColor.rgb * 0.8, uSkyIn * 0.85, 0.08 + 0.5 * plF) + 0.18 * plRings(vPlAt.xz) * uRain * uLife;`);
    };
    material.customProgramCacheKey = () => 'puddle';
    const mesh = new THREE.Mesh(mergeGeometries(parts), material);
    mesh.receiveShadow = true;
    mesh.visible = false;
    root.add(mesh);
    return mesh;
  })();

  // ---- what is pressed into the ground: his prints in the snow, the die's dents in the dust. Each darkens whatever ground is
  // under it, most on the side the sun does not get down to; in the freeze it is a ring in pencil (table.ts shares `uPencil`)
  const seen = (hex: string) => new THREE.Color(hex).convertLinearToSRGB(); // as the screen shows it
  const DUG = seen('#b0a38c');
  const marks = (() => {
    const g = new THREE.CircleGeometry(0.5, 12).rotateX(-Math.PI / 2);
    const material = new THREE.ShaderMaterial({
      uniforms: { uPencil: { value: 0 } },
      vertexShader: /* glsl */ `
        varying vec2 vAcross; varying vec3 vTint;
        void main() {
          vAcross = position.xz * 2.0;
          vTint = instanceColor;
          gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uPencil;
        varying vec2 vAcross; varying vec3 vTint;
        void main() {
          float r = length(vAcross);
          float a = (1.0 - smoothstep(0.55, 0.95, r)) * clamp(0.6 + 0.6 * dot(vAcross, vec2(-0.78, 0.63)), 0.25, 1.0);
          float ring = 0.45 * (1.0 - smoothstep(0.03, 0.07, abs(r - 0.82)));
          a = mix(a, ring, uPencil);
          gl_FragColor = vec4(mix(vTint, vec3(0.3), uPencil) * a, a);
        }`,
      // the ground times the tint, as far as it is there
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    });
    const mesh = new THREE.InstancedMesh(g, material, DENTS + PRINTS);
    mesh.frustumCulled = false;
    m.makeScale(0, 0, 0);
    for (let i = 0; i < DENTS + PRINTS; i++) {
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, DUG);
    }
    mesh.visible = false;
    root.add(mesh);
    return mesh;
  })();
  const dents = Array.from({ length: DENTS }, () => 0);
  const prints = Array.from({ length: PRINTS }, () => ({ at: new THREE.Vector3(), q: new THREE.Quaternion(), age: Infinity }));
  let nextPrint = 0;
  const PRESSED = seen('#7f99c4'), SETTLED = seen('#ffffff'), tint = new THREE.Color();
  /** the turf as a sole meets it: over the joints between the tiles, not down in them */
  const sole = (x: number, z: number) => Math.max(turf(x, z), turf(x + 0.025, z + 0.025), turf(x - 0.025, z - 0.025));
  /** how the turf lies under a thing `r` across, so that it lies on it */
  const lie = (x: number, z: number, r: number, out: THREE.Quaternion) => {
    const [a, b, c, d] = [sole(x + r, z), sole(x - r, z), sole(x, z + r), sole(x, z - r)];
    return out.setFromUnitVectors(up, v.set(b - a, 2 * r, d - c).normalize());
  };

  // ---------------------------------------------------------------------------------------------------------------
  // what flies: a body and two wings, merged, the wings turned in the shader. `flap`: how far up they are (radians), and
  // how far they are opened out from lying along the flanks (the robin's; the others' are always out)
  const winged = (scene: THREE.Group, n: number) => {
    scene.updateMatrixWorld(true);
    const parts: THREE.BufferGeometry[] = [];
    let material: THREE.MeshStandardMaterial | undefined;
    scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      material = mesh.material as THREE.MeshStandardMaterial;
      const g = (mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone()).applyMatrix4(mesh.matrixWorld);
      const node = /^wing_[lr]/.test(mesh.name) ? mesh.parent! : null, side = !node ? 0 : /^wing_l/.test(mesh.name) ? -1 : 1;
      node?.getWorldPosition(v);
      const wing = new Float32Array(g.getAttribute('position').count * 4);
      for (let i = 0; i < wing.length; i += 4) wing.set(node ? [v.x, v.y, v.z, side] : [0, 0, 0, 0], i);
      g.setAttribute('wing', new THREE.BufferAttribute(wing, 4));
      parts.push(g);
    });
    material!.flatShading = true;
    material!.side = THREE.DoubleSide;
    material!.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec4 wing;\nattribute vec2 flap;\nvec2 wgTurn(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }')
        .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
          if (wing.w != 0.0) {
            vec3 r = transformed - wing.xyz;
            r.xy = wgTurn(r.xy, wing.w * flap.y * 1.5708);
            r.xz = wgTurn(r.xz, wing.w * flap.y * 1.5708);
            r.xy = wgTurn(r.xy, wing.w * flap.x);
            transformed = wing.xyz + r;
          }`);
    };
    material!.customProgramCacheKey = () => 'winged';
    const geometry = mergeGeometries(parts), flap = new THREE.InstancedBufferAttribute(new Float32Array(n * 2), 2);
    geometry.setAttribute('flap', flap);
    const mesh = new THREE.InstancedMesh(geometry, material!, n);
    mesh.frustumCulled = false;
    mesh.visible = false;
    mesh.userData.lens = true; // (too small for the freeze's lines, which would not follow its wings)
    movers.add(mesh);
    return {
      mesh,
      put(i: number, at: THREE.Vector3, yaw: number, pitch: number, roll: number, size: number, lift: number, open = 0) {
        mesh.setMatrixAt(i, m.compose(at, q.setFromEuler(e.set(pitch, yaw, roll)), w.setScalar(size)));
        flap.setXY(i, lift, open);
        mesh.instanceMatrix.needsUpdate = flap.needsUpdate = true;
      },
    };
  };

  // ---- the butterflies go from flower to flower and back again, sitting a while on each
  // (their model is 19 cm across its wings: on the page they are a meadow's own, under 6; the moths 4.5)
  const FLIES = 5, LEG = 5.2, UP = 0.55; // how many; seconds from one flower to the next, and the part of them in the air
  const butterflies = winged(butterflyFile.scene, FLIES);
  const heads = seats(root).filter((p) => p.z > -2); // (those at the back are behind the camp)
  const rounds = Array.from({ length: FLIES }, (_, i) => {
    const list = [heads[Math.floor(((i + 0.5) / FLIES) * heads.length)]];
    for (let n = 1; n < 6; n++) {
      const from = list[n - 1], near = heads.filter((h) => h !== from && h.distanceTo(from) > 0.35 && h.distanceTo(from) < 2.4);
      list.push(near.length ? near[Math.floor(hash(i, n) * near.length)] : from);
    }
    return [...list, ...list.slice(1, -1).reverse()];
  });
  const headed = (a: THREE.Vector3, b: THREE.Vector3) => Math.atan2(b.x - a.x, b.z - a.z);
  const flit = (t: number, on: number, here: number) => {
    butterflies.mesh.visible = here > 1e-3;
    if (!butterflies.mesh.visible) return;
    rounds.forEach((list, i) => {
      const f = on ? t / LEG + hash(i, 20) * list.length : i + 0.9, leg = Math.floor(f), k = f - leg;
      const at = (n: number) => list[(leg + n + list.length) % list.length], a = at(0), b = at(1);
      const s = smooth(k / UP), air = k < UP ? Math.sin(Math.PI * Math.min(1, k / UP)) : 0;
      v.lerpVectors(a, b, s);
      if (on) {
        // it goes with its flower as the wind bends it (meadow.ts)
        ride(a, a.h, 1 - s, v);
        ride(b, b.h, s, v);
      }
      v.x += air * 0.16 * Math.sin(t * 2.9 + i * 2);
      v.y += air * (0.42 + 0.12 * Math.sin(t * 5.3 + i));
      v.z += air * 0.16 * Math.cos(t * 2.3 + i * 3);
      const was = headed(at(-1), a), yaw = was + wrap(headed(a, b) - was) * smooth(k / 0.12);
      // in the air they beat; at rest they stand folded and open slowly now and again
      const beat = 0.25 + 0.85 * Math.sin(t * 27 + i * 2.1), rest = 0.75 + 0.4 * Math.sin(t * 1.9 + i * 1.7);
      butterflies.put(i, v, yaw, -0.25 * Math.min(1, air * 3), 0, 0.31 * here * popped(v.x, v.z), lerp(rest, beat, Math.min(1, air * 6)));
    });
  };

  // ---- the moths go round the lantern, never quite the same way
  const MOTHS = 5;
  const moths = winged(mothFile.scene, MOTHS);
  const circle = (t: number, on: number, here: number) => {
    moths.mesh.visible = here > 1e-3;
    if (!moths.mesh.visible) return;
    for (let i = 0; i < MOTHS; i++) {
      const way = i % 2 ? -1 : 1, a = way * (t * (1.7 + 1.1 * hash(i, 31)) + 0.7 * Math.sin(t * 1.3 + i)) + i * 1.9;
      const r = 0.3 + 0.14 * Math.sin(t * 2.1 + i * 2.7) + 0.12 * hash(i, 32);
      v.set(lampAt.x + r * Math.cos(a), lampAt.y + 0.05 + 0.24 * Math.sin(t * 1.7 + i * 1.3) * Math.cos(t * 0.6 + i), lampAt.z + r * Math.sin(a));
      moths.put(i, v, -a + (way > 0 ? 0 : Math.PI), -0.3, 0.3 * way, 0.28 * smooth(here * 1.8 - hash(i, 33) * 0.8), on ? 0.7 * Math.sin(t * 43 + i * 2) : 0.2);
    }
  };

  // ---- the robin: it hops, pecks and looks about; when he comes near it is off, and later on another perch
  const bird = winged(birdFile.scene, 1);
  const perches = built.life.perches.map(([x, y, z, yaw]) => ({ at: new THREE.Vector3(x, z, -y), yaw: yaw * DEG }));
  const OFF = 1.9, SHY = 1.35, BACK = 6; // seconds it takes to be gone; how near he may come; how long it stays away
  const robin = { on: 0, mode: 'sit' as 'sit' | 'go' | 'away' | 'come', t: 0, away: 0 };
  const him = { x: NaN, z: 0 };
  const clearOf = (p: THREE.Vector3) => Math.hypot(p.x - goblin.position.x, p.z - goblin.position.z);
  const hop = (dt: number, on: number, t: number, asleep: boolean, put: boolean) => {
    const speed = dt > 0 && Number.isFinite(him.x) ? Math.hypot(goblin.position.x - him.x, goblin.position.z - him.z) / dt : 0;
    him.x = goblin.position.x;
    him.z = goblin.position.z;
    const R = robin;
    if (put || !on) {
      // simply where it would be: on the first perch he is not at
      R.mode = asleep ? 'away' : 'sit';
      R.t = R.away = 0;
      R.on = Math.max(0, perches.findIndex((p) => clearOf(p.at) > SHY + 0.2));
    } else {
      R.t += dt;
      if (R.mode === 'sit' && (asleep || (clearOf(perches[R.on].at) < SHY && speed > 0.25))) {
        // off to the side he is not on, a little toward the front, and up
        const p = perches[R.on].at;
        R.away = asleep ? hash(R.on, 41) * 6 : Math.atan2(p.x > goblin.position.x ? 1 : -1, 0.3);
        [R.mode, R.t] = ['go', 0];
        fx.dust(v.copy(p), 2, 0.03, 0, 0);
      } else if (R.mode === 'go' && R.t >= OFF) [R.mode, R.t] = ['away', 0];
      else if (R.mode === 'away' && !asleep && R.t > BACK) {
        const next = [1, 2, 3, 4].map((n) => (R.on + n) % perches.length).find((n) => clearOf(perches[n].at) > SHY + 0.9);
        if (next !== undefined) [R.on, R.mode, R.t, R.away] = [next, 'come', 0, hash(next, 42) * 6.28];
      } else if (R.mode === 'come' && R.t >= OFF) [R.mode, R.t] = ['sit', 0];
    }
    bird.mesh.visible = R.mode !== 'away';
    if (!bird.mesh.visible) return;
    const p = perches[R.on], here = popped(p.at.x, p.at.z);
    if (R.mode === 'sit') {
      const slot = Math.floor(R.t / 1.5), k = on ? R.t / 1.5 - slot : 0, turn = (n: number) => (n < 0 || !on ? 0 : (hash(n, 43) - 0.5) * 1.8), does = on ? hash(slot, 44) : 1;
      const yaw = p.yaw + lerp(turn(slot - 1), turn(slot), smooth(k / 0.14));
      const peck = does < 0.35 ? Math.max(0, Math.sin(k * Math.PI * 6)) * (k > 0.33 ? 1 : 0) : 0, jump = does > 0.7 ? Math.max(0, Math.sin(Math.min(1, k / 0.14) * Math.PI)) : 0;
      bird.put(0, v.copy(p.at).setY(p.at.y + 0.05 * jump), yaw, 0.75 * peck - 0.12 * jump, 0, 1.6 * here, 0, 0.25 * jump);
      return;
    }
    // in the air: gone out along a rising line, or in down one; small as it comes and goes, so it is not there at a stroke
    const s = R.mode === 'go' ? R.t / OFF : 1 - R.t / OFF, far = 5.2 * s ** 1.35;
    v.set(p.at.x + Math.sin(R.away) * far, p.at.y + 2.6 * s ** 1.3, p.at.z + Math.cos(R.away) * far);
    const yaw = p.yaw + wrap(R.away + (R.mode === 'go' ? 0 : Math.PI) - p.yaw) * smooth(s / 0.15), open = smooth(s / 0.08);
    bird.put(0, v, yaw, (R.mode === 'go' ? -0.35 : 0.2) * open, 0, 1.6 * here * (1 - smooth((s - 0.72) / 0.28)), 0.15 + 0.85 * Math.sin(R.t * 34) * open, open);
  };

  // ---- leaves let go of the big tree one at a time, rock down on the wind and lie a while
  const LEAVES = 9, FALL = 13, DOWN = 0.52;
  const leaves = (() => {
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.07, 0.035, 0.014, 0, 0, 0, 0.07, 0, 0, -0.07, 0, 0, 0.07, -0.035, 0.014, 0], 3));
    g.computeVertexNormals();
    const mesh = new THREE.InstancedMesh(g, Object.assign(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, flatShading: true, roughness: 0.9 }), { name: 'facet' }), LEAVES);
    const tree = pieceOf('hero_tree')?.position ?? new THREE.Vector3();
    const each = Array.from({ length: LEAVES }, (_, i) => {
      mesh.setColorAt(i, new THREE.Color(['#8da23c', '#b99a3a', '#6f9140'][i % 3]));
      const a = hash(i, 51) * Math.PI * 2, r = 0.6 + 0.9 * hash(i, 52);
      const from = new THREE.Vector3(tree.x + r * Math.cos(a), tree.y + 2.5 + 0.9 * hash(i, 53), tree.z + 0.5 + r * 0.8 * Math.sin(a));
      const to = new THREE.Vector3(from.x + 1.5 * WIND.x + 0.4 * hash(i, 54), 0, from.z + 1.2 * WIND.z + 0.6);
      return { from, to: to.setY(turf(to.x, to.z) + 0.02), at: hash(i, 55) };
    });
    mesh.frustumCulled = false;
    mesh.visible = false;
    mesh.userData.lens = true;
    movers.add(mesh);
    return { mesh, each };
  })();
  const shed = (t: number, on: number, here: number) => {
    leaves.mesh.visible = here > 1e-3;
    if (!leaves.mesh.visible) return;
    leaves.each.forEach(({ from, to, at }, i) => {
      const k = on ? (t / FALL + at) % 1 : 0.7, s = Math.min(1, k / DOWN), air = 1 - smooth((s - 0.9) / 0.1), rock = Math.sin(t * 2.4 + i * 2);
      v.lerpVectors(from, to, s);
      v.x += air * 0.22 * rock * smooth(s * 5);
      v.z += air * 0.14 * Math.cos(t * 1.9 + i) * smooth(s * 5);
      q.setFromEuler(e.set(air * 0.5 * Math.cos(t * 2.1 + i), i * 1.7 + air * t * 0.6, air * 0.8 * rock));
      const size = smooth(k / 0.03) * (1 - smooth((k - 0.92) / 0.08)) * here * popped(from.x, from.z);
      leaves.mesh.setMatrixAt(i, m.compose(v, q, w.setScalar(size * 1.3)));
    });
    leaves.mesh.instanceMatrix.needsUpdate = true;
  };

  // ---- where the wet lets go from: the lantern's foot, the ends of the boards, the table's rim, the banner, the tree
  const eaves = (() => {
    const out: { at: THREE.Vector3; ground: number }[] = [];
    for (const [slot, places] of Object.entries({
      lantern_post: [[0.78, 1.76, 0], [0.4, 2.5, 0]], signpost: [[0.85, 1.9, 0.1], [-0.7, 1.52, -0.1], [0.6, 1.16, 0.2]],
      table: [[0.5, 0.56, 0.1], [-0.3, 0.56, 0.42], [0.1, 0.56, 0.5]], banner: [[0.35, 1.3, 0.05], [-0.3, 1.3, 0.05]], bench: [[0.6, 0.36, 0.12]],
      hero_tree: [[0.9, 1.5, 0.7], [-0.6, 1.55, 0.9], [0.2, 1.5, 1.0], [1.0, 1.6, 0.1]],
    })) {
      const piece = pieceOf(slot);
      if (!piece) continue;
      for (const p of places) {
        const at = new THREE.Vector3(...(p as [number, number, number])).multiply(piece.scale).applyQuaternion(piece.quaternion).add(piece.position);
        out.push({ at, ground: turf(at.x, at.z) });
      }
    }
    return out;
  })();
  let owed = 0;

  let first = true, lift = 0, crowd = 1;
  const camp: Camp = {
    movers,
    lit() {
      // he lets go of the post and jumps down off it
      lean.vx += 0.5;
      lean.vz -= 0.32;
    },
    heave(k) {
      pull.haul = Math.max(pull.haul, 0.085 * k);
      pull.t = 0;
      // the dust it has lain in, off the stretch between his hands and the edge
      for (let i = 0; i < 4; i++) fx.dust(v.set(0.55, 0.5 - 0.5 * (i / 3), 3.5 + 0.7 * (i / 3)), 1, 0.022, 0, 0);
    },
    tied() {
      pull.tied = 0.055;
      pull.t = 0;
      for (let i = 0; i < 6; i++) fx.dust(v.set(-2.1 + 1.6 * (i / 5), 0.52 - 0.27 * (i / 5), 0.75 + 2.4 * (i / 5)), 1, 0.024, 0, 0);
      boards.forEach((b, i) => (b.v += (i % 2 ? -1 : 1) * (2.3 - 0.3 * i)));
    },
    jolt(k) {
      lid.v += 3 * k;
      lid.more = 0.75 * k;
      lean.vz += 0.12 * k;
      boards.forEach((b, i) => (b.v += (i % 2 ? 0.35 : -0.35) * k));
    },
    print(at, yaw) {
      if (SKY.cover < 0.35) return;
      const p = prints[nextPrint];
      nextPrint = (nextPrint + 1) % PRINTS;
      p.at.set(at.x, sole(at.x, at.z) + 0.012, at.z);
      lie(at.x, at.z, 0.06, p.q).multiply(q.setFromAxisAngle(up, yaw));
      p.age = 0;
    },
    dent(i, at, size, k) {
      if (dents[i] === k) return;
      dents[i] = k;
      lie(at.x, at.z, size * 0.4, q2);
      marks.setMatrixAt(i, m.compose(v.set(at.x, sole(at.x, at.z) + 0.018, at.z), q2, w.set(size, 1, size).multiplyScalar(Math.max(k, 1e-4))));
      marks.instanceMatrix.needsUpdate = true;
    },

    at(dt, on, lantern, place, p, out, put) {
      const t = LIFE.uTime.value;
      put ||= first;
      first = false;
      const at = !on || put;
      SKY.cover = at ? SKY.snow : toward(SKY.cover, SKY.snow, dt / COVER.in, dt / COVER.out);
      SKY.wet = at ? SKY.rain : toward(SKY.wet, SKY.rain, dt / WET.in, dt / WET.out);

      // ---- the island coming down on its sheet is felt in the camp
      const over = dock.ground - dock.sheet.position.y;
      if (!at && lift > 0.06 && over <= 0.06) camp.jolt(1);
      lift = over;

      // ---- the springs. The lantern is a weight on a hook: the wind leans it and lets it go
      if (at) {
        Object.assign(lean, { x: 0, z: 0, vx: 0, vz: 0 });
        Object.assign(lid, { a: 0, v: 0, more: 0 });
        for (const b of boards) b.a = b.v = 0;
        pull.haul = pull.tied = 0;
        sag.v = 0;
      } else if (dt > 0) {
        const wind = gust(lampAt.x, lampAt.z, t) * (0.02 + 0.1 * SKY.rain), w2 = 17;
        lean.vx += (w2 * (WIND.x * wind - lean.x) - 0.55 * lean.vx) * dt;
        lean.vz += (w2 * (WIND.z * wind - lean.z) - 0.55 * lean.vz) * dt;
        lean.x += lean.vx * dt;
        lean.z += lean.vz * dt;
        // the lid falls shut and bounces, each time less
        if (lid.a > 0 || lid.v > 0) {
          lid.v -= 26 * dt;
          lid.a += lid.v * dt;
          if (lid.a <= 0) {
            lid.a = 0;
            lid.v = lid.more > 0.12 ? 3 * lid.more : 0;
            lid.more *= 0.72;
          }
        }
        for (const b of boards) {
          b.v += (-b.w * b.w * b.a - 2.6 * b.v + 9 * SKY.rain * (random() - 0.5)) * dt;
          b.a += b.v * dt;
        }
        pull.t += dt;
        pull.haul *= Math.exp(-dt / 0.3);
        pull.tied *= Math.exp(-dt / 0.45);
      }
      const far = Math.hypot(lean.x, lean.z);
      swing(LANTERN, w.set(-lean.z, 0, lean.x).divideScalar(far || 1), far);
      if (lamp?.parent) {
        // (`q` is the turn just made) its light goes with it
        lampAt.copy(lampRest).sub(hinges[LANTERN].at).applyQuaternion(q).add(hinges[LANTERN].at);
        lamp.position.copy(lamp.parent.worldToLocal(root.localToWorld(v.copy(lampAt))));
      }
      swing(LID, hingeAxis, -lid.a);
      boards.forEach((b, i) => swing(BOARD + i, nail, b.a));
      taut.uTaut.value.set(pull.haul * shapes('haul'), pull.tied * shapes('tied'), pull.t);

      // ---- the sack: from as he comes for it till they are out; and once it is down and empty
      const full = on && place > 6.02 && place < 7.02 ? smooth((place - 6.02) / 0.12) * (1 - smooth((place - 6.95) / 0.07)) : 0;
      squirm = at ? 0 : toward(squirm, full, dt / 0.4, dt / 0.25);
      const empty = p < 8 && (Number.isFinite(place) ? place >= 7.04 : out) ? 1 : 0;
      if (at) sag.a = empty;
      else if (dt > 0) {
        // it slumps a little past where it ends, and lifts back
        sag.v += (60 * (empty - sag.a) - 9 * sag.v) * dt;
        sag.a += sag.v * dt;
      }
      bag.uBag.value.set(squirm, t);
      if (p <= 8) for (const s of bagged) s.morphTargetInfluences![s.morphTargetDictionary!.full] = Math.min(1, 1 - sag.a);
      if (sackCap && sack && sackRest) {
        sackCap.visible = SKY.cover > 0 && sag.a < 0.05 && sack.position.distanceTo(sackRest) < 0.02;
        sackCap.scale.setScalar(1 - 0.6 * squirm);
      }

      // ---- the weather's leavings
      capped.uCap.value = SKY.cover;
      for (const c of caps) c.visible = SKY.cover > 1e-3;
      puddles.visible = SKY.wet > 1e-3;
      pool.uPool.value = smooth(SKY.wet);
      pool.uRain.value = SKY.rain;
      if (!at) {
        // drips once it has stopped falling: off the wet, and off the snow as it goes
        owed += dt * 18 * Math.max(SKY.wet * (1 - SKY.rain), SKY.cover * (1 - SKY.snow));
        for (; owed >= 1; owed--) {
          const e = eaves[Math.floor(random() * eaves.length)];
          fx.drip(v.set(e.at.x + 0.12 * (random() - 0.5), e.at.y, e.at.z + 0.12 * (random() - 0.5)), e.ground);
        }
      }
      let any = dents.some((k) => k > 0);
      prints.forEach((p, i) => {
        if (p.age === Infinity) return;
        p.age = at || SKY.cover < 0.02 ? Infinity : p.age + dt;
        // the snow fills them again
        const k = p.age === Infinity ? 0 : 1 - smooth((p.age - 14) / 10);
        if (k <= 0) p.age = Infinity;
        any ||= k > 0;
        marks.setMatrixAt(DENTS + i, m.compose(p.at, p.q, k > 0 ? w.set(0.15, 1, 0.23).multiplyScalar(Math.min(1, SKY.cover * 1.6)) : w.set(0, 0, 0)));
        marks.setColorAt(DENTS + i, tint.copy(SETTLED).lerp(PRESSED, k));
        marks.instanceMatrix.needsUpdate = marks.instanceColor!.needsUpdate = true;
      });
      marks.visible = any;

      // ---- what lives here. (With the party in, from u 8, the camp is theirs)
      const fair = (1 - SKY.rain) * (1 - SKY.snow), alone = p > 8 ? 0 : 1;
      crowd = at ? alone : toward(crowd, alone, dt / 1.5, dt / 1.5);
      flit(t, on, smooth((1 - SKY.night) * fair * crowd));
      circle(t, on, lantern * smooth((SKY.night - 0.4) / 0.5) * (1 - SKY.rain) * (1 - 0.75 * SKY.snow) * popped(lampRest.x, lampRest.z));
      hop(dt, on, t, SKY.night > 0.5 || SKY.rain > 0.4 || !alone, put);
      shed(t, on, 1 - SKY.cover);
    },
  };
  return camp;
}
