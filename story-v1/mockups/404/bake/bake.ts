import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

// The goblin of ../natural-1-camp.ts alone on a clear ground, through an orthographic camera, for bake.mjs to
// photograph; and the die's shape and motion as numbers. The performance is copied from there as it was reviewed, desktop
// staging only. By hand: bake.html?theme=night&act=twenty&t=9.4

type Theme = 'day' | 'night';
const ask = new URLSearchParams(location.search);
const PPM = Number(ask.get('ppm') ?? 360); // sprite pixels a metre
const SS = 2; // drawn this much larger, then averaged down, on top of the canvas's own antialiasing
const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const smooth = (x: number) => ((x = clamp(x)), x * x * (3 - 2 * x));

const EL = 43 * DEG;
const DIE = 1.5;
const MID = 0.307 * DIE;
const TALL = 1.25;
const TO_DIE = -27 * DEG;
const REACH = 0.31 * DIE + 0.36 * TALL;
const MARK = { x: -Math.sin(TO_DIE) * REACH, z: -Math.cos(TO_DIE) * REACH };
const STANCE = -10 * DEG;

// ---- the window round his root, in metres: wide enough for thrown-up arms and ears
const WIN = { left: -2, right: 2, top: 3, bottom: -1 };
const W = Math.round((WIN.right - WIN.left) * PPM), H = Math.round((WIN.top - WIN.bottom) * PPM);
const RX = Math.round(-WIN.left * PPM), RY = Math.round(WIN.top * PPM); // his root's pixel in it

const gl = new THREE.WebGLRenderer({ canvas: document.querySelector<HTMLCanvasElement>('#scene')!, antialias: true, alpha: true });
gl.toneMapping = THREE.NoToneMapping;
gl.shadowMap.enabled = true;
gl.shadowMap.type = THREE.VSMShadowMap;
gl.setClearColor(0, 0);
gl.setSize(W * SS, H * SS, false);
const scene = new THREE.Scene();
const cam = new THREE.OrthographicCamera(WIN.left, WIN.right, WIN.top, WIN.bottom, 1, 120);

function lights(night: boolean) {
  const set = new THREE.Group();
  set.add(night ? new THREE.HemisphereLight('#7f97d8', '#2c3350', 1.15) : new THREE.HemisphereLight('#fff0dc', '#6b5a48', 1.5));
  const key = new THREE.DirectionalLight(night ? '#a9c2ff' : '#ffebcc', night ? 0.8 : 2.1);
  key.position.set(-1.7, 8.2, 6.2);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 24 });
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  key.shadow.radius = 6;
  key.shadow.blurSamples = 16;
  const fill = new THREE.DirectionalLight(night ? '#9aa8ff' : '#ccdeff', night ? 0.45 : 1.1);
  fill.position.set(27, 18, 23);
  set.add(key, fill);
  if (night) {
    const bounce = new THREE.PointLight('#ffb066', 10);
    bounce.position.set(0.1, 1.8, 0.2);
    set.add(bounce);
  }
  scene.add(set);
  return set;
}
const LIGHTS = { day: lights(false), night: lights(true) };

// the ground is never seen, but this kind of shadow map draws whatever receives, and that softens the shadows on his feet
const ground = new THREE.Mesh(new THREE.PlaneGeometry(20, 20).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ colorWrite: false, depthWrite: false }));
ground.position.y = 0.004;
ground.receiveShadow = true;
scene.add(ground);

const curve = (points: number[][]) => new THREE.CatmullRomCurve3(points.map(([x, z]) => new THREE.Vector3(x, 0.012, z)));

// ---- the die's motion
const die = new THREE.Object3D(); // never drawn
const ONE = new THREE.Quaternion().setFromAxisAngle(UP, -18 * DEG);
const TWENTY = new THREE.Quaternion().setFromAxisAngle(UP, -42 * DEG).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI));
let corners: THREE.Vector3[] = [];

const v = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion();
/** the height its middle must have, turned to `at`, for its lowest corner to touch the paper */
const rest = (at: THREE.Quaternion) => corners.reduce((low, c) => Math.max(low, -v.copy(c).applyQuaternion(at).y), 0);

const FACE = Math.PI - Math.acos(-Math.sqrt(5) / 3); // from one face of a d20 over an edge to the next
interface Throw {
  at: number; long: number; from: [number, number]; // when, for how long, from where on the paper
  q0: THREE.Quaternion; q1: THREE.Quaternion; // how it lies before and after
  way: [number, number]; spins: number; hops: [number, number][]; // which way it rolls, how far round, [height, share of the flight]
}
// the third time he turns it by hand: over the edge away from him, a face at a time, drawing it back after each
const STEP = 0.52, OVER = 0.3; // seconds a face, and how much of that the die is going over
const FACES = 5; // from the 1 to the 20
const SLIP = 0.5; // his hands hold it back, so it only goes half as far as it would roll
interface Turned { at: number; q: THREE.Quaternion[]; way: THREE.Vector3[]; inset: number }
function turnOver(at: number): Turned {
  const qs = [ONE.clone()], ways: THREE.Vector3[] = [], toward = new THREE.Vector3(Math.sin(TO_DIE), 0, Math.cos(TO_DIE));
  // its corners are rounded, several points each: the 12 they stand for
  const twelve: THREE.Vector3[] = [];
  for (const c of corners) {
    const near = twelve.find((p) => p.angleTo(c) < 0.5);
    if (near) near.add(c);
    else twelve.push(c.clone());
  }
  for (const c of twelve) c.setLength(0.36 * DIE);
  let inset = 0;
  for (let i = 0; i < FACES; i++) {
    // the edges of the face it lies on, each opposite a corner: over the one that is most away from him
    const edges = twelve.map((c) => c.clone().applyQuaternion(qs[i])).sort((a, b) => a.y - b.y).slice(0, 3).map((c) => c.setY(0).negate());
    const way = edges.reduce((a, b) => (a.dot(toward) > b.dot(toward) ? a : b));
    inset = way.length() / 2;
    ways.push(way.normalize());
    qs.push(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3().crossVectors(UP, way), FACE).multiply(qs[i]));
  }
  return { at, q: qs, way: ways, inset };
}
const TURNED = FACES * STEP; // when the 20 is up; then he squares it to us
const SQUARE = 0.65;
function turning(w: Turned, t: number) {
  const e = t - w.at, i = Math.min(FACES - 1, Math.floor(e / STEP)), k = e - i * STEP;
  const a = FACE * clamp(k / OVER) ** 1.7, back = smooth((k - OVER) / (STEP - OVER - 0.04));
  die.quaternion.setFromAxisAngle(v.crossVectors(UP, w.way[i]), a).multiply(w.q[i]);
  if (e > TURNED) die.quaternion.slerpQuaternions(w.q[FACES], TWENTY, smooth((e - TURNED) / SQUARE));
  const far = (w.inset - w.inset * Math.cos(a) + MID * Math.sin(a)) * SLIP * (1 - back);
  die.position.copy(w.way[i]).multiplyScalar(far).setY(rest(die.quaternion));
}
/** where in the shove his hands are meanwhile: up to it, then out with each face and back */
function hands(w: Turned, t: number) {
  const e = t - w.at, k = e - Math.floor(e / STEP) * STEP;
  if (e < 0) return 0.3 * smooth(1 + e / 0.35);
  if (e > TURNED) return 0.3 + 0.08 * Math.sin(Math.PI * clamp((e - TURNED) / SQUARE));
  return 0.3 + 0.2 * (smooth(k / OVER) - smooth((k - OVER) / (STEP - OVER - 0.04)));
}

/** the die at time t of a throw: hops while it spins, then over its last edge and a small rock on to the final face */
function tumble(w: Throw, t: number) {
  // the edge of the face it ends on that lies most square to its way: the last roll is over that edge
  const low = corners.map((c) => c.clone().applyQuaternion(w.q1)).filter((c) => c.y < -MID * 0.97);
  const way = new THREE.Vector3(w.way[0], 0, w.way[1]).normalize();
  const tip = low.reduce((a, b) => (a.dot(way) < b.dot(way) ? a : b)).clone().setY(0).normalize();
  // the corner farthest back faces the edge it goes over last
  const over = tip.clone().negate();
  const axis = new THREE.Vector3().crossVectors(UP, over);
  const inset = Math.max(...low.map((c) => c.dot(over)));
  const TIP = 0.42; // the last roll and the rock, in seconds
  const flight = w.long - TIP, s = clamp((t - w.at) / flight), e = t - w.at - flight;
  const total = w.spins * 2 * Math.PI;
  let left: number;
  if (e < 0) left = FACE + (total - FACE) * (1 - s) ** 1.25;
  else if (e < 0.22) left = FACE * (1 - (e / 0.22) ** 1.5);
  else left = 0.1 * Math.max(0, Math.sin(((e - 0.22) / 0.2) * Math.PI)) * (e < TIP ? 1 : 0);
  // turning back by `left`: at the start it lies as it did, at the end as it must
  q2.setFromAxisAngle(axis, total).multiply(w.q0);
  q2.slerp(w.q1, smooth(s));
  q.setFromAxisAngle(axis, -left).multiply(q2);
  die.quaternion.copy(q);
  // over an edge the middle swings round it; the edge is `inset` behind where the die ends
  const swing = (a: number) => -inset + inset * Math.cos(a) - MID * Math.sin(a);
  let hop = 0, from = 0;
  for (const [h, share] of w.hops) {
    const k = (s - from) / share;
    if (k >= 0 && k <= 1) hop = 4 * h * k * (1 - k);
    from += share;
  }
  const d = e < 0 ? swing(FACE) * s - 0.35 * Math.sin(Math.PI * s) : swing(left);
  die.position.set(w.from[0] * (1 - s) + over.x * d, rest(q) + hop, w.from[1] * (1 - s) + over.z * d);
}

// ---- the goblin
const DIE_NOW = 'die'; // his eyes follow it
type Cue = [at: number, clip: string, face: number | typeof DIE_NOW];
type Say = [at: number, heading: string, line: string];
interface Act { cues: Cue[]; throws: Throw[]; turned?: Turned; says: Say[]; over: number }
const US = 0, WAIT = -8 * DEG;
const DOWN = -24 * DEG;
const LAND = 1.65;
const HIT = 0.5;
const shove = (at: number, q0: THREE.Quaternion): Throw => ({
  at, long: 1.5, from: [0, 0], q0, q1: ONE, way: [MARK.x, MARK.z], spins: 2, hops: [[0.8, 0.62], [0.24, 0.26], [0.05, 0.12]],
});
const WALK = curve([[-5.4, 0.95], [-4.3, 0.42], [-2.6, -0.42], [-1.3, -1.1], [-0.35, -1.5], [0.25, -1.32], [MARK.x, MARK.z]]);
const LONG = WALK.getLength();
const PACE = 2.5, HERE = 2.75, SLOW = 0.4;
const STRIDE = 1.08 * TALL; // what the scurry's planted foot covers in a second of the clip
const walked = (t: number) => {
  const left = Math.max(0, HERE - t);
  return Math.max(0, LONG - PACE * (left > SLOW ? left - SLOW / 2 : (left * left) / (2 * SLOW)));
};
const rollIn: Act = {
  throws: [{ at: 0.1, long: LAND - 0.1, from: [-6.2, 1.1], q0: TWENTY, q1: ONE, way: [1, -0.12], spins: 3, hops: [[0.9, 0.42], [0.5, 0.3], [0.17, 0.18], [0.04, 0.1]] }],
  cues: [[0, 'scurry', US], [1.25, 'scurry', DIE_NOW], [1.95, 'scurry', US], [HERE, 'look_die', DOWN], [3.45, 'look_us', US], [4.1, 'shrug', US], [5.5, 'idle_alive', WAIT]],
  says: [[0, 'Natural 1', 'Page not found. The goblin rolled for directions.']],
  over: 5.5,
};
const again = (n: number, q0: THREE.Quaternion): Act => {
  const cues: Cue[] = [[0, 'idle_alive', WAIT], [0.02, 'idle_alive', DOWN], [0.3, 'shove', DOWN], [1.3, 'look_us', DIE_NOW], [2.45, 'look_die', DOWN]];
  const throws = [shove(0.3 + HIT, q0)];
  if (n < 3) {
    cues.push([3.2, 'shrug', US], [4.6, 'idle_alive', WAIT]);
    return { cues, throws, says: [
      ...(n === 1 ? [[0.8, ...rollIn.says[0].slice(1)] as Say] : []), // the 20 of the last round leaves with the die
      [2.35, 'Natural 1', n === 1 ? 'Another 1. Page still not found.' : 'A third 1. Page still not found.'],
    ], over: 4.6 };
  }
  // the third time he settles it himself: a look at us, his hands on it, and over it goes; then he looks at us again
  const at = 4.3, done = at + TURNED + SQUARE;
  cues.push([3.15, 'look_us', US], [at - 0.35, 'shove', DOWN], [done + 0.25, 'dust_hands', WAIT], [done + 1.4, 'look_us', US], [done + 2.9, 'idle_alive', WAIT]);
  return { cues, throws, turned: turnOver(at), says: [[2.35, 'Natural 1', 'One more 1. Page still not found.'], [done, 'Natural 20', 'He turned it over by hand. Page still not found.']], over: done + 2.9 };
};

const goblin = new THREE.Group();
goblin.scale.setScalar(TALL);
scene.add(goblin);
let head: THREE.Object3D;
const kept = new THREE.Quaternion();
const RAISE = 21 * DEG; // his chin up this much more than the clips have it, for this camera
const CHIN: Record<string, number> = { look_die: 3, shove: 0.7, scurry: 1.9, dust_hands: 1.8 }; // more where the clip bows it, less while he pushes
const ASIDE: Record<string, number> = { look_die: -28 * DEG }; // the clip that turns his head itself
let mixer: THREE.AnimationMixer;
const clips = new Map<string, THREE.AnimationAction>();
const LOOPS = new Set(['idle_alive', 'scurry']);
const FADE = 0.18, GLANCE = 0.32;

function pose(act: Act, t: number) {
  if (act.turned && t >= act.turned.at) turning(act.turned, t);
  else tumble(act.throws[0], t);

  // where he is and how he stands: on the way in, his legs go as far as he does
  const coming = act === rollIn && t < HERE, went = walked(t);
  goblin.visible = !coming || went > 0;
  let yaw = STANCE;
  if (coming) {
    const way = WALK.getTangentAt(went / LONG);
    goblin.position.copy(WALK.getPointAt(went / LONG)).setY(0);
    yaw = THREE.MathUtils.lerp(Math.atan2(way.x, way.z) - 10 * DEG, STANCE, smooth((t - HERE + 0.5) / 0.5));
  } else goblin.position.set(MARK.x, 0, MARK.z);
  goblin.rotation.y = yaw;

  // each cue fades in over the one before it, and his face turns from there to its mark
  const weight = new Map<string, number>(), time = new Map<string, number>();
  const toDie = Math.atan2(die.position.x - goblin.position.x, die.position.z - goblin.position.z);
  let face = US;
  for (const [at, clip, to] of act.cues) {
    if (t < at) break;
    const k = at === 0 ? 1 : smooth((t - at) / FADE);
    for (const [c, w] of weight) weight.set(c, w * (1 - k));
    weight.set(clip, (weight.get(clip) ?? 0) + k);
    time.set(clip, t - at);
    face += ((to === DIE_NOW ? toDie : to) - face) * (at === 0 ? 1 : smooth((t - at) / GLANCE));
  }
  for (const [name, a] of clips) {
    const long = a.getClip().duration, at = time.get(name) ?? 0;
    a.setEffectiveWeight(weight.get(name) ?? 0);
    let own = at;
    if (name === 'scurry') own = went / STRIDE;
    if (name === 'idle_alive') own = t; // one breath through the whole act
    // the shrug is held at its height (0.21 to 0.45 s into the clip) for most of a second before it drops
    if (name === 'shrug' && at > 0.3) own = Math.max(0.3, at - 0.8);
    if (name === 'shove' && act.turned && t > act.turned.at - 1) own = hands(act.turned, t);
    a.time = LOOPS.has(name) ? own % long : Math.min(own, long - 1e-3);
  }
  mixer.update(0);
  // by hand: his chin up about his own left-to-right axis, and his face round to where it is wanted
  let up = 0, aside = yaw;
  for (const [c, w] of weight) {
    up += w * RAISE * (CHIN[c] ?? 1);
    aside += w * (ASIDE[c] ?? 0);
  }
  const round = THREE.MathUtils.clamp(face - aside, -62 * DEG, 62 * DEG);
  goblin.updateMatrixWorld(true);
  head.parent!.getWorldQuaternion(q2);
  v.set(1, 0, 0).applyQuaternion(goblin.quaternion);
  const turn = new THREE.Quaternion().setFromAxisAngle(UP, round).multiply(q.setFromAxisAngle(v, -up));
  kept.copy(head.quaternion); // the mixer skips what has not changed, so what is turned by hand is put back after the frame
  head.quaternion.premultiply(q2).premultiply(turn).premultiply(q2.invert());
}

// ---- the acts, and what a player has to know of each
let ACTS: Record<string, Act>;
const PUNCH: Record<string, number> = { opening: 4.7, reroll: 3.9, reroll2: 3.9, twenty: 9.4, reroll20: 3.9 };
/** over once the last face turn into the idle has eased out; on a twelfth of a second, where 12, 24 and 60 a second meet */
const duration = (act: Act) => Math.ceil((act.over + GLANCE) * 12 - 1e-6) / 12;

function cues(name: string, act: Act) {
  const w = act.throws[0], flight = w.long - 0.42, inset = MID / 1.309 / 2; // half as far in as a face's corner is out: its edge
  const hard = (speed: number) => Math.min(1, +(speed / 7.6).toFixed(2)); // against the first bounce of the way in, m/s
  const impacts: number[][] = [];
  let from = 0;
  for (const [h, share] of w.hops) {
    from += share;
    impacts.push([w.at + flight * from, hard((4 * h) / (share * flight))]);
  }
  // then the far corner of the face it falls on, and the small rock after it
  const far = 3 * inset;
  impacts.push([w.at + flight + 0.22, hard(((FACE * 1.5) / 0.22) * far)], [w.at + w.long, hard(((0.1 * Math.PI) / 0.2) * far)]);
  const out: Record<string, unknown> = { land: impacts[0][0], settled: w.at + w.long, punch: PUNCH[name] };
  if (name !== 'opening') out.contact = out.release = w.at;
  if (act.turned) {
    const { at } = act.turned;
    for (let i = 0; i < FACES; i++) impacts.push([at + i * STEP + OVER, hard(((FACE * 1.7) / OVER) * far)]);
    Object.assign(out, { settledOne: out.settled, shove: w.at, settled: at + TURNED + SQUARE, contact: at, release: at + TURNED + SQUARE + 0.25 });
  }
  for (const k in out) out[k] = +(out[k] as number).toFixed(4);
  out.impacts = impacts.map(([t, s]) => [+t.toFixed(4), s]);
  return out;
}

const round = (a: number[], n: number) => a.map((x) => +x.toFixed(n) + 0);
function track(act: Act) {
  const pos: number[][] = [], quat: number[][] = [], before = new THREE.Quaternion();
  for (let i = 0; i <= Math.round(duration(act) * 60); i++) {
    const t = i / 60;
    if (act.turned && t >= act.turned.at) turning(act.turned, t);
    else tumble(act.throws[0], t);
    const now = die.quaternion.clone().normalize();
    if (i && now.dot(before) < 0) now.set(-now.x, -now.y, -now.z, -now.w); // the short way between samples
    before.copy(now);
    pos.push(round(die.position.toArray(), 4));
    quat.push(round(now.toArray(), 5));
  }
  return { hz: 60, pos, quat };
}

// ---- the die's shape. Which number each face of the file carries, by the way the face looks, read off its numerals
const NUMBERS: [number, number, number, number][] = [
  [1, 0, 1, 0], [2, -0.21, 0.75, -0.63], [3, -0.45, 0.75, 0.5], [4, 0.65, 0.75, 0.14], [5, 0.32, 0.33, -0.89], [6, 0.85, 0.33, -0.41],
  [7, -0.78, 0.33, -0.53], [8, -0.93, 0.33, 0.17], [9, 0.61, 0.33, 0.72], [10, -0.07, 0.33, 0.94], [11, 0.07, -0.33, -0.94], [12, -0.61, -0.33, -0.72],
  [13, 0.93, -0.33, -0.17], [14, 0.78, -0.33, 0.53], [15, -0.85, -0.33, 0.41], [16, -0.32, -0.33, 0.89], [17, -0.65, -0.75, -0.14], [18, 0.45, -0.75, -0.5],
  [19, 0.21, -0.75, 0.63], [20, 0, -1, 0],
];
// a numeral's top is toward its face's highest corner; where two are as high, this one (degrees round from +z). The 1 and
// the 20 lie flat, and are turned to stand upright at rest
const TOPS: Record<number, number> = { 2: -102, 3: 18, 4: 18 };
const MARKS: Record<number, { turn: number; size: number; corner: number }> = { 1: { turn: 60, size: 1.55, corner: 18 }, 20: { turn: -60, size: 1.35, corner: -42 } };
const STRETCH = 1.22;
const spot = (deg: number) => new THREE.Vector3(Math.sin(deg * DEG), 0, Math.cos(deg * DEG));

function shape(d: THREE.Object3D) {
  // the file's corners are rounded off: these are where its flat faces would meet, so that it rests on them exactly
  const sum: THREE.Vector3[] = [];
  for (const c of corners) {
    const near = sum.find((p) => p.angleTo(c) < 0.5);
    if (near) near.add(c);
    else sum.push(c.clone());
  }
  const verts = sum.map((c) => c.setLength(MID / 0.7946545));
  const edge = verts[0].length() * 1.0514622;
  // the numerals' triangles, in the die's space
  const mesh = d.getObjectByName('d20c_numerals') as THREE.Mesh, p = mesh.geometry.getAttribute('position'), index = mesh.geometry.index!;
  const at = (i: number) => new THREE.Vector3().fromBufferAttribute(p as THREE.BufferAttribute, index.getX(i)).applyMatrix4(mesh.matrixWorld);
  const faces = NUMBERS.map(([n, ...way]) => {
    const looks = new THREE.Vector3(...way).normalize();
    const v3 = verts.map((_, i) => i).sort((a, b) => verts[b].dot(looks) - verts[a].dot(looks)).slice(0, 3);
    const middle = v3.reduce((s, i) => s.add(verts[i]), new THREE.Vector3()).divideScalar(3), normal = middle.clone().normalize();
    if (normal.dot(looks) < 0.999) throw new Error(`no face looks the way of the ${n}`);
    const [a, b, c] = v3.map((i) => verts[i]);
    if (b.clone().sub(a).cross(c.clone().sub(a)).dot(normal) < 0) v3.reverse();
    const own = MARKS[n];
    let up: THREE.Vector3;
    // as built the 1's top is toward the corner at 138 degrees and the 20's at 198
    if (own) up = spot((n === 1 ? 138 : 198) + own.turn);
    else {
      const top = n in TOPS ? v3.map((i) => verts[i]).reduce((a, b) => (b.clone().setY(0).normalize().dot(spot(TOPS[n])) > a.clone().setY(0).normalize().dot(spot(TOPS[n])) ? b : a)) : v3.map((i) => verts[i]).reduce((a, b) => (b.y > a.y ? b : a));
      up = top.clone().sub(middle).normalize();
    }
    const right = up.clone().cross(normal);
    const xs: number[] = [], ys: number[] = [];
    for (let i = 0; i < index.count; i += 3) {
      const tri = [at(i), at(i + 1), at(i + 2)];
      if (!tri.every((c) => c.dot(normal) > MID * 0.98 && c.clone().addScaledVector(normal, -c.dot(normal)).length() < edge * 0.5)) continue;
      for (const c of tri) {
        if (own) {
          // as markResults draws it: larger, longer away from us, and a little toward the corner that is nearest us
          const s = new THREE.Vector3(c.x, 0, c.z).applyAxisAngle(UP, (own.turn - own.corner) * DEG).multiplyScalar(own.size);
          s.z *= STRETCH;
          c.copy(s.applyAxisAngle(UP, own.corner * DEG).addScaledVector(spot(own.corner), 0.085 * 0.4545455 * DIE)).setY(middle.y);
        }
        xs.push(c.dot(right));
        ys.push(c.dot(up));
      }
    }
    const mid = (a: number[]) => (Math.min(...a) + Math.max(...a)) / 2;
    const center = middle.clone().addScaledVector(right, mid(xs)).addScaledVector(up, mid(ys));
    const size = (Math.max(...ys) - Math.min(...ys)) / edge;
    return { n, v: v3, up: round(up.toArray(), 5), size: +size.toFixed(4), at: round(center.toArray(), 4), stretch: own ? STRETCH : 1 };
  });
  const reach = Math.max(...corners.map((c) => c.length()));
  return { verts: verts.map((c) => round(c.toArray(), 4)), faces, restY: +MID.toFixed(4), reach: +reach.toFixed(4) };
}

// ---- the pictures
function show(theme: Theme, act: string, t: number) {
  LIGHTS.day.visible = theme === 'day';
  LIGHTS.night.visible = theme === 'night';
  document.body.className = theme;
  pose(ACTS[act], t);
  const { x, z } = goblin.position;
  cam.position.set(x, Math.sin(EL) * 40, z + Math.cos(EL) * 40);
  cam.lookAt(x, 0, z);
  gl.render(scene, cam);
  head.quaternion.copy(kept);
}

const big = new Uint8Array(W * SS * H * SS * 4);
/** his picture at time t, cut to `box` or to what is drawn: straight alpha, rows top down, packed for the wire */
async function shoot(theme: Theme, act: string, t: number, box?: number[]) {
  show(theme, act, t);
  const c = gl.getContext();
  c.readPixels(0, 0, W * SS, H * SS, c.RGBA, c.UNSIGNED_BYTE, big);
  // what the canvas holds is premultiplied, so a plain mean of it is right at the edges
  const sum = new Uint16Array(W * H * 4);
  let x0 = W, y0 = H, x1 = -1, y1 = -1;
  for (let y = 0; y < H * SS; y++) {
    const oy = H - 1 - ((y / SS) | 0);
    for (let x = 0, i = y * W * SS * 4; x < W * SS; x++, i += 4) {
      if (!big[i + 3]) continue;
      const ox = (x / SS) | 0, o = (oy * W + ox) * 4;
      for (let k = 0; k < 4; k++) sum[o + k] += big[i + k];
      if (ox < x0) x0 = ox;
      if (ox > x1) x1 = ox;
      if (oy < y0) y0 = oy;
      if (oy > y1) y1 = oy;
    }
  }
  if (x0 < 1 || y0 < 1 || x1 > W - 2 || y1 > H - 2) if (x1 >= 0) throw new Error(`${act} at ${t} runs out of the window`);
  // before he has come in there is nothing: a small clear square stands for it
  const own = x1 < 0 ? [RX, RY, 4, 4] : [x0 - 2, y0 - 2, x1 - x0 + 5, y1 - y0 + 5];
  const [bx, by, w, h] = box ? [box[0] + RX, box[1] + RY, box[2], box[3]] : own;
  const out = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = ((y + by) * W + x + bx) * 4, o = (y * w + x) * 4, a = sum[i + 3];
      if (!a) continue;
      for (let k = 0; k < 3; k++) out[o + k] = Math.min(255, Math.round((sum[i + k] * 255) / a));
      out[o + 3] = Math.round(a / (SS * SS));
    }
  return { box: [bx - RX, by - RY, w, h], own: [own[0] - RX, own[1] - RY, own[2], own[3]], root: round([goblin.position.x, goblin.position.z], 4), data: await pack(out) };
}
async function pack(bytes: Uint8Array<ArrayBuffer>) {
  const blob = await new Response(new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate'))).blob();
  const url = await new Promise<string>((done) => {
    const r = new FileReader();
    r.onload = () => done(r.result as string);
    r.readAsDataURL(blob);
  });
  return url.slice(url.indexOf(',') + 1);
}
/** a finished picture as the browser decodes it */
async function decode(url: string) {
  const image = await createImageBitmap(await (await fetch(url, { cache: 'no-store' })).blob(), { premultiplyAlpha: 'none' });
  const g = new OffscreenCanvas(image.width, image.height).getContext('2d')!;
  g.drawImage(image, 0, 0);
  return { w: image.width, h: image.height, data: await pack(new Uint8Array(g.getImageData(0, 0, image.width, image.height).data)) };
}

const loader = new GLTFLoader();
Promise.all([loader.loadAsync('/models/kit/goblin__lp.glb'), loader.loadAsync('/models/kit/d20__c.glb')]).then(([g, d]) => {
  g.scene.traverse((m) => {
    if (!(m as THREE.Mesh).isMesh) return;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
  });
  goblin.add(g.scene);
  head = g.scene.getObjectByName('head')!;
  mixer = new THREE.AnimationMixer(g.scene);

  d.scene.scale.setScalar(DIE);
  d.scene.position.y = -MID;
  d.scene.updateMatrixWorld(true);
  const seen = new Map<string, THREE.Vector3>();
  d.scene.traverse((o) => {
    const p = (o as THREE.Mesh).geometry?.getAttribute('position');
    for (let i = 0; p && i < p.count; i++) {
      const c = new THREE.Vector3().fromBufferAttribute(p as THREE.BufferAttribute, i).applyMatrix4(o.matrixWorld);
      if (c.length() > 0.345 * DIE) seen.set(c.toArray().map((n) => n.toFixed(2)).join(), c);
    }
  });
  corners = [...seen.values()];
  ACTS = {
    opening: rollIn, reroll: again(1, ONE), reroll2: again(2, ONE), twenty: again(3, ONE), reroll20: again(1, TWENTY),
    idle: { cues: [[0, 'idle_alive', WAIT]], throws: [shove(99, ONE)], says: [], over: 0 },
  };
  const used = new Set(Object.values(ACTS).flatMap((a) => a.cues.map((c) => c[1])));
  for (const clip of g.animations) if (used.has(clip.name)) clips.set(clip.name, mixer.clipAction(clip).play().setEffectiveTimeScale(0));
  const loop = clips.get('idle_alive')!.getClip().duration;

  const facts = () => ({
    el: 43, ppm: PPM, die: shape(d.scene), loop,
    size: [gl.getContext().drawingBufferWidth, W * SS],
    card: gl.getContext().getParameter(gl.getContext().getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL ?? 7937),
    acts: Object.fromEntries(['opening', 'reroll', 'reroll2', 'twenty', 'reroll20'].map((name) => {
      const act = ACTS[name];
      return [name, { duration: duration(act), die: track(act), cues: cues(name, act), says: act.says.map(([t, ...words]) => [+t.toFixed(4), ...words]), endsIdleAt: +(duration(act) % loop).toFixed(4), performance: JSON.stringify(act.cues) }];
    })),
  });
  Object.assign(window, { __bake: { pose: show, shoot, decode, facts } });
  show(ask.get('theme') === 'night' ? 'night' : 'day', ask.get('act') ?? 'opening', Number(ask.get('t') ?? 4.7));
  document.documentElement.dataset.ready = '1';
});
