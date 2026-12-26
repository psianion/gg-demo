import * as THREE from 'three';

// THE MEADOW. How the grass and the flowers move: gusts cross the lawn and leave it at rest between them, a flower comes
// round a beat after the grass at its foot, a plant leans away from a foot that comes down beside it and springs back, and
// one that has only just come up shivers. All of it happens in the vertex shader (life.ts runs MEADOW_VERTEX wherever it
// runs its own: in the colour, the shadow and the pencil's lines alike), from where each vertex is and one attribute:
//
// `_bend` is (how high the vertex is above its plant's root, metres; 1 on a flower's head, else 0). Whatever has none
// reads 0 and stands still. Nothing here knows how many plants a mesh holds.
//
// It has no sines but a footprint's spring: a sine comes round again, and a lawn on one swings like a metronome.

/** enough for every foot at a run, and what the last second and a half of them left */
const PRINTS = 40;

/** shared by every kit material, through LIFE (life.ts) */
export const MEADOW = {
  /** the wind's own clock: it runs slower by night */
  uMdTime: { value: 0 },
  /** how hard it blows, how far a plant gives (snow stiffens it), how much the rain has it quiver, how far the wet hangs it down */
  uMdAir: { value: new THREE.Vector4(1, 1, 0, 0) },
  /** where feet are or have just been (x, y, z), and how hard each presses: under 0 as the grass swings back past upright */
  uMdFeet: { value: Array.from({ length: PRINTS }, () => new THREE.Vector4()) },
  /** the other end of each: the heel (x, z) */
  uMdHeels: { value: Array.from({ length: PRINTS }, () => new THREE.Vector2()) },
  uMdPrints: { value: 0 },
  /** how far the land had grown a moment ago (table.ts): what has come up since is still shivering */
  uMdLand: { value: 1 },
};

/** a gust comes by about every `every` seconds, its front going over the ground at `speed` metres a second: when it comes, how hard
 *  and how long are chance, but there is always a rest before the next. Over it goes a finer band, slower on its feet, that
 *  leaves some of the lawn out of it */
const GUST = { every: 6, speed: 3.2, late: 1.3, rise: 0.55, full: 0.8, falls: [1.3, 2.3] };
const FINE = { along: 0.5, across: 0.36, by: 1.05 };

/** the gust itself, 0 to 1 at a place of the kit's (x, z): it needs LF_WIND (life.ts) */
const GUST_GLSL = /* glsl */ `
  float mdHash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
  }
  float mdNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mdHash(i), mdHash(i + vec2(1.0, 0.0)), f.x), mix(mdHash(i + vec2(0.0, 1.0)), mdHash(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  float mdGust(vec2 p, float t) {
    float along = dot(p, LF_WIND), across = dot(p, vec2(0.6, 0.8));
    // the front is not straight, and no two are bent alike
    float s = (t - along / ${GUST.speed.toFixed(2)} - 1.4 * mdNoise(vec2(across * 0.3, t * 0.1))) / ${GUST.every.toFixed(2)};
    float n = floor(s), since = fract(s) * ${GUST.every.toFixed(2)} - ${GUST.late.toFixed(2)} * mdHash(vec2(n, 3.0));
    float gone = ${GUST.full.toFixed(2)} + mix(${GUST.falls[0].toFixed(2)}, ${GUST.falls[1].toFixed(2)}, mdHash(vec2(n, 7.0)));
    float blows = smoothstep(0.0, ${GUST.rise.toFixed(2)}, since) * (1.0 - smoothstep(${GUST.full.toFixed(2)}, gone, since));
    float fine = mdNoise(vec2(along * ${FINE.along.toFixed(2)} - t * ${FINE.by.toFixed(2)}, across * ${FINE.across.toFixed(2)} + 9.0));
    return blows * (0.6 + 0.4 * mdHash(vec2(n, 13.0))) * (0.5 + 0.5 * fine);
  }
`;

// after life.ts's own declarations: it needs LF_WIND
export const MEADOW_PARS = /* glsl */ `
  attribute vec2 _bend;
  uniform float uMdTime;
  uniform vec4 uMdAir;
  uniform vec4 uMdFeet[${PRINTS}];
  uniform vec2 uMdHeels[${PRINTS}];
  uniform int uMdPrints;
  uniform float uMdLand;
${GUST_GLSL}`;

/** The painted lawn answers a gust as the plants on it do (chips.ts, the ground's own colour): it goes a little lighter as the front
 *  passes, for from above there is more of it to see than of them. `at` is the place in the kit; only what is painted green has blades */
export const LAWN_PARS = /* glsl */ `
  uniform float uLife;
  uniform float uMdTime;
  uniform vec4 uMdAir;
${GUST_GLSL}
  float mdLawn(vec3 paint, vec2 at) {
    float top = max(paint.g, 1e-3);
    float green = smoothstep(-0.05, 0.08, (paint.g - paint.r) / top) * smoothstep(0.3, 0.5, (paint.g - paint.b) / top);
    return green * uLife * uMdAir.y * min(1.0, mdGust(at, uMdTime) * uMdAir.x);
  }
`;

// `lfOn` (life.ts) is how far the plant's piece has popped, and 0 under reduced motion
export const MEADOW_VERTEX = /* glsl */ `
  if (_bend.x > 0.0) {
    float h = _bend.x, up = 1.0;
    #ifdef USE_INSTANCING
      mat3 mdTurn = mat3(instanceMatrix);
      float mdSize = length(mdTurn[1]);
      h *= mdSize;
      vec3 at = (instanceMatrix * vec4(transformed, 1.0)).xyz;
    #else
      vec3 at = transformed;
      // how much of its size it has yet, while it comes up; and one shrunk into its foot has no height left to bend
      vec3 whole = position - anchor.xyz;
      up = clamp(dot(transformed - anchor.xyz, whole) / max(dot(whole, whole), 1e-6), 0.0, 1.0);
      h = min(h * up, 1.5 * distance(transformed, anchor.xyz));
    #endif
    if (lfOn > 0.0 && h > 0.0) {
      float t = uMdTime;
      // neighbours are out of step, but a plant is one with itself: its place in time drifts over the ground, slowly enough that
      // a tall one's head is not pulled apart, and quicker for the low grass, which hardly moves by comparison
      float own = 3.0 * mdNoise(at.xz * 0.9) + 4.0 * mdNoise(at.xz * 3.0) * (1.0 - smoothstep(0.07, 0.18, h));
      // the higher, the later it hears of the gust and the longer it keeps it: so a flower comes after its grass
      float late = h * 1.2;
      float g = mix(mdGust(at.xz, t - late), mdGust(at.xz, t - late - 0.7), 0.55 * smoothstep(0.08, 0.3, h)) * uMdAir.x;
      vec2 sway = vec2(mdNoise(vec2(t * 0.8 + own, 3.0)), mdNoise(vec2(t * 0.7 - own, 7.0))) - 0.5;
      vec2 ripple = vec2(mdNoise(vec2(t * 3.3 + own * 1.5, 11.0)), mdNoise(vec2(t * 3.9 - own * 1.5, 17.0))) - 0.5;
      vec2 quiver = vec2(mdNoise(vec2(t * 11.0 + own, 23.0)), mdNoise(vec2(t * 13.0 - own, 29.0))) - 0.5;
      float fresh = 4.0 * up * (1.0 - up);
      #ifdef LAND_GROWS
        fresh = max(fresh, step(pop.y, uLandS) * smoothstep(0.0, 0.5, pop.y - uMdLand));
      #endif
      vec2 lean = LF_WIND * 6.0 * g + sway * (0.7 + 1.1 * g) + ripple * 2.2 * g;
      lean = lean * uMdAir.y + quiver * (2.2 * uMdAir.z + 7.0 * fresh);
      // the low grass is stirred more than its height would have it, or nobody would see it
      lean *= 1.0 + 1.8 * (1.0 - smoothstep(0.07, 0.2, h));
      // the wet hangs them over, each patch its own way
      float way = 6.3 * mdNoise(at.xz * 0.25);
      lean += vec2(cos(way), sin(way)) * 1.5 * uMdAir.w;
      float flat_ = 0.0;
      for (int i = 0; i < ${PRINTS}; i++) {
        if (i >= uMdPrints) break;
        vec4 foot = uMdFeet[i];
        // how far it is from the sole, heel to toe
        vec2 sole = uMdHeels[i] - foot.xz, off = at.xz - foot.xz;
        off -= sole * clamp(dot(off, sole) / max(dot(sole, sole), 1e-5), 0.0, 1.0);
        float far = length(off);
        float press = foot.w * (1.0 - smoothstep(0.08, 0.36, far)) * (1.0 - smoothstep(0.1, 0.22, abs(at.y - h - foot.y)));
        lean += off / (far + 0.04) * 10.0 * press;
        flat_ = max(flat_, press * (1.0 - smoothstep(0.05, 0.13, far)));
      }
      // it bends by the square of its height, but never lies down, and it grows no longer for bending
      vec2 d = lean * h * h / (1.0 + 1.6 * h * length(lean));
      vec3 moved = vec3(d.x, sqrt(max(h * h - dot(d, d), 0.0)) - h, d.y);
      moved.y -= h * 0.12 * uMdAir.w;
      // and what is under the sole is trodden flat
      moved.y = mix(moved.y, 0.012 - h, step(0.012, h) * 0.95 * flat_);
      moved += _bend.y * g * uMdAir.y * vec3(LF_WIND.x * 0.012, -0.008, LF_WIND.y * 0.012);
      moved *= lfOn;
      #ifdef USE_INSTANCING
        moved = transpose(mdTurn) * moved / (mdSize * mdSize);
      #endif
      transformed += moved;
      // bent over, the blades show the sky their pale sides: so a gust is seen crossing the lawn from above too
      #if defined(USE_COLOR) || defined(USE_COLOR_ALPHA)
        vColor.rgb *= 1.0 + 1.2 * lfOn * g * uMdAir.y * (1.0 - _bend.y) * smoothstep(0.02, 0.12, h);
      #endif
    }
  }
`;

// ---------------------------------------------------------------------------------------------------------------
// what kit.ts and life.ts ask of it

/** `_bend` for a mesh of a piece that is grass or flowers. `flat` is the mesh already moved into the kit's space, its corners
 *  no longer shared. A model that brings its own keeps it; the older ones have it read off their height. */
export function bend(piece: THREE.Object3D, mesh: THREE.Mesh, flat: THREE.BufferGeometry) {
  const own = mesh.geometry.getAttribute('_bend'), p = flat.getAttribute('position');
  if (!own && !/^(grass|flowers)$/.test(piece.userData.slot)) return;
  const out = new Float32Array(p.count * 2), index = mesh.geometry.index, size = mesh.matrixWorld.getMaxScaleOnAxis();
  const top = ((piece.userData.bounds as number[] | undefined)?.[5] ?? 1) * piece.scale.x;
  for (let i = 0; i < p.count; i++) {
    const j = index ? index.getX(i) : i, h = own ? own.getX(j) * size : Math.max(0, p.getY(i) - piece.position.y);
    out[i * 2] = h;
    out[i * 2 + 1] = own ? own.getY(j) : piece.userData.slot === 'flowers' && h > 0.7 * top ? 1 : 0;
  }
  flat.setAttribute('_bend', new THREE.BufferAttribute(out, 2));
}

/** which way it blows (life.ts WIND), and whether it is a fair day */
let wind = { x: 0, z: 0 }, fair = true;

/** The wind over the lawn, from the island's clock and its weather (life.ts stepLife). */
export function blow(dt: number, way: { x: number; z: number }, sky: { rain: number; snow: number; night: number; wet: number; cover: number }) {
  MEADOW.uMdTime.value += dt * (1 - 0.4 * sky.night);
  MEADOW.uMdAir.value.set((1 + 0.35 * sky.rain) * (1 - 0.25 * sky.night), 1 - 0.7 * sky.cover, sky.rain, sky.wet);
  wind = way;
  fair = sky.night < 0.4 && sky.rain < 0.1 && sky.snow < 0.1;
}

const hash = (x: number, y: number) => {
  const f = (v: number) => v - Math.floor(v);
  let a = f(x * 0.1031), b = f(y * 0.1031), c = a;
  const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33);
  a += d;
  b += d;
  c += d;
  return f((a + b) * c);
};
const { smoothstep } = THREE.MathUtils;
const noise = (x: number, y: number) => {
  const i = Math.floor(x), j = Math.floor(y), s = (f: number) => f * f * (3 - 2 * f), u = s(x - i), v = s(y - j);
  const a = hash(i, j), b = hash(i, j + 1);
  return a + (hash(i + 1, j) - a) * u + (b + (hash(i + 1, j + 1) - b) * u - a - (hash(i + 1, j) - a) * u) * v;
};
/** How hard a gust is on the lawn at (x, z), 0 to 1. Mirrors mdGust. */
export function lawnGust(x: number, z: number, t: number) {
  const along = x * wind.x + z * wind.z, across = x * 0.6 + z * 0.8;
  const s = (t - along / GUST.speed - 1.4 * noise(across * 0.3, t * 0.1)) / GUST.every, n = Math.floor(s);
  const since = (s - n) * GUST.every - GUST.late * hash(n, 3), gone = GUST.full + GUST.falls[0] + (GUST.falls[1] - GUST.falls[0]) * hash(n, 7);
  const blows = smoothstep(since, 0, GUST.rise) * (1 - smoothstep(since, GUST.full, gone));
  return blows * (0.6 + 0.4 * hash(n, 13)) * (0.5 + 0.5 * noise(along * FINE.along - t * FINE.by, across * FINE.across + 9));
}

const vary = (a: number, b: number) => noise(a, b) - 0.5;
/** How far the wind has moved a plant's head that stands at `p`, `h` above its root, added to `out`. Mirrors MEADOW_VERTEX, but for
 *  the quiver and the feet, for whatever sits on it. */
export function ride(p: THREE.Vector3, h: number, part: number, out: THREE.Vector3) {
  const t = MEADOW.uMdTime.value, air = MEADOW.uMdAir.value, late = h * 1.2, k = 0.55 * smoothstep(h, 0.08, 0.3);
  const own = 3 * noise(p.x * 0.9, p.z * 0.9) + 4 * noise(p.x * 3, p.z * 3) * (1 - smoothstep(h, 0.07, 0.18));
  const g = ((1 - k) * lawnGust(p.x, p.z, t - late) + k * lawnGust(p.x, p.z, t - late - 0.7)) * air.x;
  const s = 0.7 + 1.1 * g, low = 1 + 1.8 * (1 - smoothstep(h, 0.07, 0.2)), way = 6.3 * noise(p.x * 0.25, p.z * 0.25);
  let x = (wind.x * 6 * g + vary(t * 0.8 + own, 3) * s + vary(t * 3.3 + own * 1.5, 11) * 2.2 * g) * air.y * low + Math.cos(way) * 1.5 * air.w;
  let z = (wind.z * 6 * g + vary(t * 0.7 - own, 7) * s + vary(t * 3.9 - own * 1.5, 17) * 2.2 * g) * air.y * low + Math.sin(way) * 1.5 * air.w;
  const bent = (h * h) / (1 + 1.6 * h * Math.hypot(x, z));
  x *= bent;
  z *= bent;
  const nod = g * air.y;
  out.x += (x + wind.x * 0.012 * nod) * part;
  out.y += (Math.sqrt(Math.max(h * h - x * x - z * z, 0)) - h - h * 0.12 * air.w - 0.008 * nod) * part;
  out.z += (z + wind.z * 0.012 * nod) * part;
}

/** The topmost head of every flower on the island, and how high it is above the flower's root: somewhere to sit. */
export type Seat = THREE.Vector3 & { h: number };
export function seats(root: THREE.Object3D): Seat[] {
  const heads = new Map<string, THREE.Vector4[]>();
  root.traverse((o) => {
    const g = (o as THREE.Mesh).geometry, bent = g?.getAttribute('_bend'), p = g?.getAttribute('position'), anchor = g?.getAttribute('anchor');
    if (!bent || !anchor) return;
    for (let i = 0; i < p.count; i++) {
      if (bent.getY(i) < 0.5) continue;
      const key = `${anchor.getX(i).toFixed(3)}|${anchor.getZ(i).toFixed(3)}`;
      if (!heads.has(key)) heads.set(key, []);
      heads.get(key)!.push(new THREE.Vector4(p.getX(i), p.getY(i), p.getZ(i), bent.getX(i)));
    }
  });
  return [...heads.values()].map((all) => {
    const top = all.reduce((a, b) => (b.y > a.y ? b : a)), mid = new THREE.Vector3();
    const own = all.filter((q) => Math.hypot(q.x - top.x, q.y - top.y, q.z - top.z) < 0.05);
    for (const q of own) mid.add(at.set(q.x, q.y, q.z));
    return Object.assign(mid.divideScalar(own.length).setY(top.y - 0.006), { h: top.w });
  });
}

// ---------------------------------------------------------------------------------------------------------------
// what a gust carries off by day: a petal or two at a time

const PETALS = 2;
/** where one is, how old, and seconds until the next may go */
const aloft = Array.from({ length: PETALS }, (_, i) => ({ at: new THREE.Vector3(), age: Infinity, wait: 4 + 7 * i }));
/** seconds one is carried, and metres from the middle of the island past which it is let go of */
const CARRIED = 5, OUT = 5.4;
/** what stands in their way: where, how wide, how high its top is */
type Solid = { x: number; z: number; r: number; top: number };
const solids = new WeakMap<THREE.Object3D, Solid[]>();
function solidsOf(root: THREE.Object3D) {
  let list = solids.get(root);
  if (!list) {
    list = [];
    root.traverse((o) => {
      const slot = o.userData.slot as string | undefined, b = o.userData.bounds as number[] | undefined;
      if (!slot || !b || /^(island|cloud|grass|flowers|pebbles|path_stones|rubble|mushroom|d20)$/.test(slot)) return;
      // (of the big tree only its trunk is as low as they fly)
      const r = slot === 'hero_tree' ? 0.5 : Math.max(-b[0], -b[1], b[3], b[4]);
      list!.push({ x: o.position.x, z: o.position.z, r: r * o.scale.x + 0.08, top: o.position.y + b[5] * o.scale.x + 0.08 });
    });
    if (list.length) solids.set(root, list); // (the island comes in a moment after the figures)
  }
  return list;
}
let petals: THREE.InstancedMesh | null = null;
let picked = 0;
const m4 = new THREE.Matrix4(), turn = new THREE.Quaternion(), tip = new THREE.Euler(), size = new THREE.Vector3();

/** The petals are put in `root`, none of them out yet: from the start, so that they are got ready with the island (Stage.tsx). */
export function petalsIn(root: THREE.Object3D) {
  if (!petals) {
    // a petal, cupped, notched at its tip and deeper toward its base; it is not lit, for it is out only by day, so its one side
    // is painted a little in shade
    const edge = [[0, 0, -0.026], [0.011, 0.005, -0.01], [0.016, 0.009, 0.008], [0.009, 0.007, 0.022], [0, 0.002, 0.016]], place: number[] = [], paint: number[] = [];
    for (const side of [1, -1])
      for (let i = 0; i < 4; i++)
        for (const [x, y, z] of [[0, 0, 0], edge[i], edge[i + 1]]) {
          place.push(side * x, y, z);
          const k = (side > 0 ? 1 : 0.82) * (0.78 + 0.22 * smoothstep(z, -0.026, 0.004));
          paint.push(k, k * (0.8 + 0.2 * smoothstep(z, -0.026, 0.004)), k * 0.97);
        }
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(place, 3)).setAttribute('color', new THREE.Float32BufferAttribute(paint, 3));
    petals = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, vertexColors: true }), PETALS);
    for (let i = 0; i < PETALS; i++) petals.setColorAt(i, new THREE.Color(['#fff6e6', '#f6c9c4'][i % 2]));
    petals.frustumCulled = petals.visible = false;
  }
  if (petals.parent !== root) root.add(petals);
  return petals;
}
function carry(dt: number, on: number, root: THREE.Object3D, figures: THREE.Object3D[]) {
  const petals = petalsIn(root);
  // (in the freeze, which is drawn in pencil, there are none)
  petals.visible = on > 0 && dt > 0 && fair;
  if (!petals.visible) return;
  const t = MEADOW.uMdTime.value;
  const inWay = [...solidsOf(root), ...figures.filter(shows).map((o) => ({ x: o.position.x, z: o.position.z, r: 0.42, top: o.position.y + 1.5 }))];
  let n = 0;
  for (const p of aloft) {
    if (p.age === Infinity) {
      p.wait -= dt;
      if (p.wait > 0) continue;
      // it goes when a gust comes by the flower it was on, somewhere on the windward side
      const along = -3.6 + 2.6 * hash(picked, 41), across = 3 * (2 * hash(picked, 43) - 1);
      const x = along * wind.x + across * 0.6, z = along * wind.z + across * 0.8;
      picked++;
      if (lawnGust(x, z, t) < 0.4 || inWay.some((s) => Math.hypot(x - s.x, z - s.z) < s.r)) continue;
      p.at.set(x, 0.32, z);
      p.age = 0;
    }
    p.age += dt;
    if (p.age > CARRIED || Math.hypot(p.at.x, p.at.z) > OUT) {
      p.age = Infinity;
      p.wait = 5 + 9 * hash(picked, 47);
      continue;
    }
    const g = lawnGust(p.at.x, p.at.z, t), own = 31 * n + picked, go = (0.35 + 2.4 * g) * dt;
    p.at.x += (wind.x + 0.7 * (noise(t * 0.9, own) - 0.5)) * go;
    p.at.z += (wind.z + 0.7 * (noise(t * 0.8, own + 7) - 0.5)) * go;
    p.at.y = Math.min(1.1, Math.max(0.22, p.at.y + (0.75 * g + 0.5 * (noise(t * 1.3, own + 13) - 0.5) - 0.14) * dt));
    // round what it meets, not through it
    for (const s of inWay) {
      const dx = p.at.x - s.x, dz = p.at.z - s.z, d = Math.hypot(dx, dz);
      if (d >= s.r || p.at.y > s.top) continue;
      p.at.x = s.x + (dx / Math.max(d, 1e-3)) * s.r;
      p.at.z = s.z + (dz / Math.max(d, 1e-3)) * s.r;
    }
    turn.setFromEuler(tip.set(9 * noise(t * 0.7, own + 17), 9 * noise(t * 0.5, own + 19), 9 * noise(t * 0.6, own + 23)));
    const k = Math.min(smoothstep(p.age, 0, 0.3), 1 - smoothstep(p.age, CARRIED - 0.7, CARRIED), 1 - smoothstep(Math.hypot(p.at.x, p.at.z), OUT - 0.6, OUT));
    petals.setMatrixAt(n, m4.compose(p.at, turn, size.setScalar(k)));
    n++;
  }
  petals.count = n;
  petals.instanceMatrix.needsUpdate = true;
}

// ---------------------------------------------------------------------------------------------------------------
// the feet

/** a toe this near the level its figure stands on is down (metres), and one that has slid this far has been put down anew */
const DOWN = 0.035, SLID = 0.12;
/** the grass goes over in `press` seconds; let go, it swings back at `swings` radians a second and is still in about `still` */
const SPRING = { press: 0.05, swings: 9, damped: 3.4, still: 1.5 };

/** seconds: how slowly a plant that has just come up stops shivering */
const SETTLES = 0.8;

type Print = { at: THREE.Vector3; heel: THREE.Vector2; held: boolean; age: number; w: number; from: number };
const prints: Print[] = Array.from({ length: PRINTS }, () => ({ at: new THREE.Vector3(), heel: new THREE.Vector2(), held: false, age: Infinity, w: 0, from: 0 }));
const toes = new WeakMap<THREE.Object3D, { toe: THREE.Object3D; heel: THREE.Object3D; down: THREE.Vector3; print: Print | null }[]>();
const toesOf = (figure: THREE.Object3D) => {
  let list = toes.get(figure);
  if (!list) {
    list = [];
    figure.traverse((o) => {
      if ((o as THREE.Bone).isBone && /^toes\W?[lr]$/.test(o.name)) list!.push({ toe: o, heel: o.parent!, down: new THREE.Vector3(), print: null });
    });
    toes.set(figure, list);
  }
  return list;
};
const at = new THREE.Vector3(), back = new THREE.Vector3();
const shows = (o: THREE.Object3D | null): boolean => !o || (o.visible && shows(o.parent));
const letGo = (p: Print) => {
  p.held = false;
  p.from = p.w;
  p.age = 0;
};

/** The feet among the grass, once every figure has its pose for the frame. `root` is the island they stand on; `on` is 0
 *  under reduced motion, when the grass does not answer them. `land`: how far the land has grown (table.ts) */
export function tread(dt: number, on: number, root: THREE.Object3D, figures: THREE.Object3D[], land: number) {
  MEADOW.uMdLand.value += (land - MEADOW.uMdLand.value) * (on ? 1 - Math.exp(-dt / SETTLES) : 1);
  if (dt > 0 || !on)
    for (const figure of figures) {
      const seen = on > 0 && shows(figure);
      for (const foot of toesOf(figure)) {
        let down = false;
        if (seen) {
          root.worldToLocal(at.setFromMatrixPosition(foot.toe.matrixWorld));
          down = at.y - figure.position.y < DOWN;
        }
        if (foot.print && (!down || foot.down.distanceTo(at) > SLID)) {
          letGo(foot.print);
          foot.print = null;
        }
        if (down && !foot.print) {
          // only one the grass has done with: none is cut short (a foot that finds none asks again the next frame)
          const p = prints.find((x) => !x.held && x.age >= SPRING.still);
          if (!p) continue;
          foot.print = p;
          p.held = true;
          p.w = 0;
          // from the heel to the tips of the toes, a little on from the joint
          root.worldToLocal(back.setFromMatrixPosition(foot.heel.matrixWorld));
          p.heel.set(back.x, back.z);
          p.at.copy(at).addScaledVector(back.sub(at).setY(0), -0.4);
          foot.down.copy(at);
        }
      }
    }
  let n = 0;
  for (const p of prints) {
    if (p.held) p.w += (1 - p.w) * (1 - Math.exp(-dt / SPRING.press));
    else {
      p.age += dt;
      p.w = p.age < SPRING.still ? p.from * Math.exp(-SPRING.damped * p.age) * Math.cos(SPRING.swings * p.age) : 0;
    }
    if (!on || p.w === 0) continue;
    MEADOW.uMdHeels.value[n].copy(p.heel);
    MEADOW.uMdFeet.value[n++].set(p.at.x, p.at.y, p.at.z, p.w);
  }
  MEADOW.uMdPrints.value = n;
  carry(dt, on, root, figures);
}
