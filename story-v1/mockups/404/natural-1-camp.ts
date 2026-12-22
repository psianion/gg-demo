import '@fontsource-variable/bricolage-grotesque/opsz.css';
import '@fontsource-variable/schibsted-grotesk/index.css';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { polyline, setPencilResolution, STROKE_LAYER } from '../../src/hero/film/pencil';

// NATURAL 1, AT THE CAMP. A 404 inked on a map, its zero the kit's d20, with the camp's lantern post and signpost either
// side. The die bounces in and lands on 1, the goblin scurries in after it, looks at it, looks at us, shrugs. The
// signboards are the way out: each has a real link laid over it.
// He and the die follow from the scene playing (`act`) and its time, so ?t= can hold any moment (?roll=1 to 3 picks a
// reroll). The lantern and the boards run on `clock`, which a reroll does not start over.

const ask = new URLSearchParams(location.search);
const still = ask.has('still') || matchMedia('(prefers-reduced-motion: reduce)').matches;
const held = ask.has('t') ? Number(ask.get('t')) : null;
const root = document.documentElement;
const night = root.classList.contains('night');
const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const smooth = (x: number) => ((x = clamp(x)), x * x * (3 - 2 * x));

// ---- the stage: metres, the die's place at the origin. The camera is low enough for the posts to stand tall and the
// boards to be read, high enough for the die's top face
const EL = 43 * DEG;
const PHONE = innerWidth < innerHeight * 0.8; // a tall window: the posts stand behind the number, not beside it
const DIE = PHONE ? 1.6 : 1.5; // its scale (1.5 is 1.16 m across)
const MID = 0.307 * DIE; // its middle above the ground (d20__c's bounds)
// the 4s, as tall and wide on the screen as this, level with the die's middle
const INK = { tall: PHONE ? 1.5 : 1.42, wide: 1.22, x: PHONE ? 1.1 : 1.2, z: -MID / Math.tan(EL) };
const TALL = PHONE ? 1.3 : 1.25; // the goblin's scale
// his one mark: behind the die at arm's length, in the open corner of the second 4. He never leaves it and keeps his
// body to the die, so his feet have nothing to slide for: the looks are his head's
const TO_DIE = (PHONE ? -3 : -27) * DEG;
const REACH = 0.31 * DIE + 0.36 * TALL;
const MARK = { x: -Math.sin(TO_DIE) * REACH, z: -Math.cos(TO_DIE) * REACH };
const STANCE = (PHONE ? -6 : -10) * DEG; // squarer to us than to the die, so both his arms show in the shrug
const SIGN = PHONE ? { x: 0.86, z: -2.6, size: 0.9 } : { x: 2.5, z: -0.6, size: 1.08 };
const LAMP = PHONE ? { x: -1.45, z: -2.2, yaw: -20, size: 1 } : { x: -2.55, z: -0.75, yaw: -20, size: 1 };
// the pencilled way in, in front of the lantern post, over the first 4 and on to the signpost
const TRAIL = PHONE
  ? [[-6, -1.6], [-3.4, -1.85], [-2, -1.95], [-1, -1.85], [-0.2, -1.85], [0.4, -2.0], [0.75, -2.35]]
  : [[-7, 1.5], [-5.5, 0.95], [-4.3, 0.42], [-3, -0.18], [-2.1, -0.75], [-1.55, -1.4], [-0.8, -1.78], [0.3, -1.85], [1.3, -1.8], [2.05, -1.35], [2.42, -0.8]];

const gl = new THREE.WebGLRenderer({ canvas: document.querySelector<HTMLCanvasElement>('#scene')!, antialias: true, alpha: true });
gl.toneMapping = THREE.NoToneMapping;
gl.shadowMap.enabled = true;
gl.shadowMap.type = THREE.VSMShadowMap;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(4, 1, 20, 160); // a long lens from far back, so the posts stand upright;
cam.layers.enable(STROKE_LAYER);

scene.add(night ? new THREE.HemisphereLight('#7f97d8', '#2c3350', 1.15) : new THREE.HemisphereLight('#fff0dc', '#6b5a48', 1.5));
const key = new THREE.DirectionalLight(night ? '#a9c2ff' : '#ffebcc', night ? 0.8 : 2.1);
key.position.set(-1.7, 8.2, 6.2); // its shadows fall back, so the lantern's clears the first 4
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 24 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.02;
key.shadow.radius = 6;
key.shadow.blurSamples = 16;
const fill = new THREE.DirectionalLight(night ? '#9aa8ff' : '#ccdeff', night ? 0.45 : 1.1);
fill.position.set(27, 18, 23);
scene.add(key, fill);
if (night) {
  // the lantern's light come back off the paper, so his face and the boards are not lost in the dark
  const bounce = new THREE.PointLight('#ffb066', PHONE ? 8 : 10);
  bounce.position.set(PHONE ? -0.4 : 0.1, 1.8, 0.2);
  scene.add(bounce);
}

// ---- what is on the paper, bottom up: the map's squares, the lantern's pool, the 4s, the way in, the shadows
const ink = new THREE.Color(getComputedStyle(root).getPropertyValue('--line').trim());
function flat(w: number, h: number, y: number, material: THREE.Material) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h).rotateX(-Math.PI / 2), material);
  m.position.y = y;
  m.renderOrder = y * 1000;
  scene.add(m);
  return m;
}
flat(16, 16, 0, new THREE.ShaderMaterial({
  uniforms: { ink: { value: ink.clone().convertLinearToSRGB() }, amount: { value: night ? 0.13 : 0.12 } },
  vertexShader: 'varying vec2 p; void main() { p = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform vec3 ink; uniform float amount; varying vec2 p;
    void main() {
      vec2 q = p / 0.76 + 0.5, d = abs(fract(q - 0.5) - 0.5) / fwidth(q);
      float line = 1.0 - smoothstep(0.4, 1.3, min(d.x, d.y));
      gl_FragColor = vec4(ink, line * amount * (1.0 - smoothstep(0.35, 1.0, length((p - vec2(0.0, -0.5)) / vec2(4.6, p.y > -0.5 ? 2.0 : 3.4)))));
    }`,
  transparent: true, depthWrite: false,
}));
const shade = flat(20, 20, 0.004, new THREE.ShadowMaterial({ opacity: night ? 0.36 : 0.26, color: night ? '#05070d' : '#3a2a18', depthWrite: false }));
shade.receiveShadow = true;

const curve = (points: number[][]) => new THREE.CatmullRomCurve3(points.map(([x, z]) => new THREE.Vector3(x, 0.012, z)));
{
  const trail = curve(TRAIL), long = trail.getLength(), at = (s: number) => trail.getPointAt(clamp(s / long));
  for (let s = 0.05; s < long - 0.1; s += 0.3) {
    const dash = polyline([at(s), at(s + 0.08), at(s + 0.16)], 'hero');
    dash.material.color.set(night ? '#c9c6c0' : '#3a3632');
    dash.renderOrder = 3;
    scene.add(dash);
  }
}

/** a soft round patch on the paper: the lantern's pool, and the dark under the die */
function pool(x: number, z: number, wide: number, deep: number, strength: number, rgb = '255, 176, 84', y = 0.001) {
  const c = document.createElement('canvas'), g = c.getContext('2d')!;
  c.width = c.height = 256;
  const fade = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  for (const [at, a] of [[0, 1], [0.25, 0.72], [0.5, 0.34], [0.75, 0.09], [1, 0]]) fade.addColorStop(at, `rgba(${rgb}, ${a * strength})`);
  g.fillStyle = fade;
  g.fillRect(0, 0, 256, 256);
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  const m = flat(wide, deep, y, new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false }));
  m.position.x = x;
  m.position.z = z;
  return m;
}

function inkFours() {
  const c = document.createElement('canvas'), g = c.getContext('2d')!;
  c.width = c.height = 1024;
  g.font = '600 1200px "Bricolage Grotesque Variable"';
  const m = g.measureText('4');
  const w = m.actualBoundingBoxRight + m.actualBoundingBoxLeft, h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent;
  g.fillStyle = '#fff';
  g.setTransform(1000 / w, 0, 0, 1000 / h, 12, 12);
  g.fillText('4', m.actualBoundingBoxLeft, m.actualBoundingBoxAscent);
  const map = new THREE.CanvasTexture(c);
  map.anisotropy = gl.capabilities.getMaxAnisotropy();
  const material = new THREE.MeshBasicMaterial({ map, color: ink, transparent: true, depthWrite: false });
  // drawn longer than they are, so that from up here they stand in their own proportions
  for (const s of [-1, 1]) flat(INK.wide, INK.tall / Math.sin(EL), 0.002, material).position.set(s * INK.x, 0.002, INK.z);
}

// ---- the die. Its file lies with the 1 up; the 20 is opposite. It comes to rest with a corner of its top face toward us,
// so that no side face looks straight at the camera and the number rolled is the one read first
const die = new THREE.Group();
scene.add(die);
// where it meets the paper: the key's soft shadow leaks light there
const under = pool(0, 0, 0.95 * DIE, 0.95 * DIE, night ? 0.9 : 0.55, night ? '5, 7, 13' : '40, 28, 16', 0.003);
const ONE = new THREE.Quaternion().setFromAxisAngle(UP, -18 * DEG);
const TWENTY = new THREE.Quaternion().setFromAxisAngle(UP, -42 * DEG).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI));

/** the 1 and the 20 cut out of the numerals' mesh, turned upright for that rest, larger and lighter; the rest quieter */
function markResults(numerals: THREE.Mesh) {
  const g = numerals.geometry, p = g.getAttribute('position'), index = g.index!;
  const parts: number[][] = [[], [], []]; // the others, the 1, the 20
  for (let i = 0; i < index.count; i += 3) {
    const tri = [0, 1, 2].map((k) => index.getX(i + k));
    const side = tri.every((k) => p.getY(k) > 0.655) ? 1 : tri.every((k) => p.getY(k) < -0.655) ? 2 : 0;
    parts[side].push(...tri);
  }
  const bright = new THREE.MeshLambertMaterial({ color: '#fff6e0', emissive: '#fff0d0', emissiveIntensity: 0.35, side: THREE.DoubleSide });
  // `corner` is where the corner toward us lies in the file: each number moves a little that way, to its face's middle
  for (const [side, turn, size, corner] of [[1, 60, 1.55, 18], [2, -60, 1.35, -42]]) {
    const own = g.clone();
    own.setIndex(parts[side]);
    const m = new THREE.Mesh(own, bright);
    m.rotation.y = (turn - corner) * DEG;
    m.scale.set(size, 1, size);
    // and is drawn a little longer than it is, away from us, to stand upright from this low
    const drawn = new THREE.Group().add(m);
    drawn.rotation.y = corner * DEG;
    drawn.scale.z = 1.22;
    drawn.position.set(Math.sin(corner * DEG) * 0.085, 0, Math.cos(corner * DEG) * 0.085);
    numerals.add(drawn);
    results.push([drawn, side === 1 ? 1 : -1]);
  }
  g.setIndex(parts[0]);
  const quiet = numerals.material as THREE.MeshLambertMaterial;
  quiet.color.lerp(new THREE.Color(0.3, 0.018, 0.016), 0.55); // toward the body's red
}
/** the 1 and the 20, and which way each faces in the file */
const results: [THREE.Object3D, number][] = [];
let corners: THREE.Vector3[] = []; // its corners about its middle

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

// ---- the camp
const loader = new GLTFLoader();
const loops: THREE.AnimationMixer[] = [];
async function piece(name: string, x: number, z: number, yaw = 0, size = 1) {
  const { scene: node, animations } = await loader.loadAsync(`/models/kit/${name}.glb`);
  node.position.set(x, 0, z);
  node.rotation.y = yaw * DEG;
  node.scale.setScalar(size);
  node.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) o.castShadow = o.receiveShadow = true;
  });
  scene.add(node);
  const loop = animations.find((a) => /creak|swing|sway/.test(a.name));
  if (loop) {
    const m = new THREE.AnimationMixer(node);
    m.clipAction(loop).play();
    loops.push(m);
  }
  return node;
}

const PAINT = night ? '#f6e2ba' : '#fbedcb';
/** a name painted on a signboard: `back` is the board that is turned round, so we see its other face */
function letter(board: THREE.Object3D, text: string, middle: number, back: boolean) {
  const c = document.createElement('canvas'), g = c.getContext('2d')!;
  c.width = 512;
  c.height = 128;
  g.font = '600 98px "Bricolage Grotesque Variable"';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillStyle = '#ffffff';
  const m = g.measureText(text);
  g.fillText(text, 256, 64 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  // unlit, so all three names read the same however far the board is from the lantern
  const face = new THREE.Mesh(new THREE.PlaneGeometry(0.96, 0.26), new THREE.MeshBasicMaterial({ map, color: PAINT, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  face.position.set(middle, 0, back ? -0.034 : 0.034);
  face.renderOrder = 5; // after the paper, or its clear corners would hide what lies there
  if (back) face.rotation.y = Math.PI;
  board.add(face);
  return face;
}
interface Board { node: THREE.Object3D; link: HTMLAnchorElement; near: number; tip: number; face: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>; knocked: number }
let boards: Board[] = [];
function hang(sign: THREE.Object3D) {
  // each board: its link, its lettering, and how much of it (along the board) the link covers
  boards = ([['board_0', 'Home', 0.4, -0.16, 0.99], ['board_1', 'Docs', 0.44, 0.1, 0.86], ['board_2', 'Discord', 0.38, -0.16, 0.9]] as const).map(([name, text, middle, near, tip]) => {
    const node = sign.getObjectByName(name)!;
    const link = document.querySelector<HTMLAnchorElement>(`[data-board="${text}"]`)!;
    const board: Board = { node, link, near, tip, face: letter(node, text, middle, name === 'board_1'), knocked: -9 };
    const answer = () => {
      const on = link.matches(':hover, :focus-visible');
      board.face.material.color.set(on ? '#ffffff' : PAINT);
      board.face.scale.setScalar(on ? 1.12 : 1);
      if (on) board.knocked = clock;
      if (still || held !== null) draw();
    };
    for (const e of ['pointerenter', 'pointerleave', 'focus', 'blur']) link.addEventListener(e, answer);
    return board;
  });
}
/** lay each link over its board as the camera now sees it */
function lay() {
  const w = gl.domElement.clientWidth, h = gl.domElement.clientHeight, tall = matchMedia('(pointer: coarse)').matches ? 44 : 32;
  scene.updateMatrixWorld(true);
  for (const b of boards) {
    const xs: number[] = [], ys: number[] = [];
    for (const x of [b.near, b.tip]) for (const y of [-0.13, 0.13]) {
      b.node.localToWorld(v.set(x, y, 0)).project(cam);
      xs.push(((v.x + 1) / 2) * w);
      ys.push(((1 - v.y) / 2) * h);
    }
    const left = Math.min(...xs), top = Math.min(...ys), high = Math.max(...ys) - top, over = Math.max(0, tall - high);
    Object.assign(b.link.style, { left: `${left}px`, top: `${top - over / 2}px`, width: `${Math.max(...xs) - left}px`, height: `${high + over}px` });
  }
}

// ---- the goblin: which clip from when, and where his face is turned by then (0 is to us)
const DIE_NOW = 'die'; // his eyes follow it
type Cue = [at: number, clip: string, face: number | typeof DIE_NOW];
type Say = [at: number, heading: string, line: string];
interface Act { cues: Cue[]; throws: Throw[]; turned?: Turned; says: Say[]; over: number }
const US = 0, WAIT = -8 * DEG;
const DOWN = PHONE ? -16 * DEG : -24 * DEG; // at the die, as far round as his face still reads
const LAND = 1.65;
// he hits it low: it hops away from him, toward us and clear of his face, and its backspin rolls it back into place
const HIT = 0.5; // his palms drive into it this far into the shove
const shove = (at: number, q0: THREE.Quaternion): Throw => ({
  at, long: 1.5, from: [0, 0], q0, q1: ONE, way: [MARK.x, MARK.z], spins: 2, hops: [[0.8, 0.62], [0.24, 0.26], [0.05, 0.12]],
});
// he comes in along the trail after his die, in front of the lantern post, and round behind the number to his mark
const WALK = curve(PHONE ? [[-3.2, -1.75], [-2.2, -1.85], [-1.2, -1.75], [-0.4, -1.6], [0.08, -1.35], [MARK.x, MARK.z]] : [[-5.4, 0.95], [-4.3, 0.42], [-2.6, -0.42], [-1.3, -1.1], [-0.35, -1.5], [0.25, -1.32], [MARK.x, MARK.z]]);
const LONG = WALK.getLength();
const PACE = 2.5, HERE = PHONE ? 2.5 : 2.75, SLOW = 0.4; // metres a second; when he is there; how long he takes to pull up
const STRIDE = 1.08 * TALL; // what the scurry's planted foot covers in a second of the clip
const walked = (t: number) => {
  const left = Math.max(0, HERE - t);
  return Math.max(0, LONG - PACE * (left > SLOW ? left - SLOW / 2 : (left * left) / (2 * SLOW)));
};
const rollIn: Act = {
  throws: [{ at: 0.1, long: LAND - 0.1, from: PHONE ? [-6.2, 0.3] : [-6.2, 1.1], q0: TWENTY, q1: ONE, way: [1, -0.12], spins: 3, hops: [[0.9, 0.42], [0.5, 0.3], [0.17, 0.18], [0.04, 0.1]] }],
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
  under.position.x = die.position.x;
  under.position.z = die.position.z;
  (under.material as THREE.Material).opacity = clamp(1 - (die.position.y - rest(die.quaternion)) / 0.5);
  // the number it lies on is larger than its face: out of sight while it is underneath
  for (const [mark, way] of results) mark.visible = v.set(0, way, 0).applyQuaternion(die.quaternion).y > -0.8;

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

// ---- the frame: the canvas is the whole page, the number and the camp fitted into what the copy leaves of it
const copy = document.querySelector<HTMLElement>('.copy')!;
function frame() {
  const w = gl.domElement.clientWidth, h = gl.domElement.clientHeight;
  gl.setPixelRatio(Math.min(devicePixelRatio, 2));
  gl.setSize(w, h, false);
  setPencilResolution(w, h);
  const top = parseFloat(getComputedStyle(root).getPropertyValue('--header-h')), room = copy.offsetTop - top;
  // how far the drawing reaches over and under the die's foot on the screen, in metres: the posts or his ears, the 4s' feet
  const up = (z: number, high: number) => -z * Math.sin(EL) + high * Math.cos(EL);
  const over = 1.02 * Math.max(up(SIGN.z, 2.46 * SIGN.size), up(LAMP.z, 2.65 * LAMP.size), up(MARK.z, 1.35 * TALL)), under = INK.tall / 2 - MID * Math.cos(EL) + 0.14;
  const px = Math.min(PHONE ? (w * 0.96) / (2 * INK.x + INK.wide) : w / 7.7, (room * 0.97) / (over + under)); // pixels a metre
  const d = h / px / (2 * Math.tan((cam.fov / 2) * DEG));
  cam.aspect = w / h;
  cam.position.set(0, Math.sin(EL) * d, Math.cos(EL) * d);
  cam.lookAt(0, 0, 0);
  // the drawing's middle in the middle of the room
  cam.setViewOffset(w, h, 0, h / 2 - ((over - under) / 2) * px - (top + room / 2), w, h);
  cam.updateMatrixWorld();
  lay();
}

// ---- the run
const heading = document.querySelector<HTMLElement>('h1')!;
const line = document.querySelector<HTMLElement>('#line')!;
const button = document.querySelector<HTMLButtonElement>('#again')!;
let act = rollIn, rolls = 0, t = 0, clock = 0, last = 0;
function draw() {
  for (const m of loops) m.setTime(clock);
  // a board that is pointed at rocks on its nail and settles
  const hung = boards.map((b) => b.node.quaternion.clone());
  for (const b of boards) {
    const e = clock - b.knocked;
    if (e < 2 && !still) b.node.rotateZ(0.1 * Math.sin(e * 11) * Math.exp(-e * 2.6));
  }
  pose(act, t);
  const say = act.says.filter((s) => t >= s[0]).pop();
  if (say && line.textContent !== say[2]) [heading.textContent, line.textContent] = [say[1], say[2]];
  const busy = String(!still && t < act.over);
  if (button.getAttribute('aria-disabled') !== busy) button.setAttribute('aria-disabled', busy);
  gl.render(scene, cam);
  head.quaternion.copy(kept);
  boards.forEach((b, i) => b.node.quaternion.copy(hung[i]));
}
/** the time of the act's punchline: mid-shrug, or by the 20 */
const outcome = () => [4.7, 3.9, 3.9, 9.4][rolls];
function next() {
  rolls = (rolls % 3) + 1;
  act = again(rolls, act.turned ? TWENTY : ONE);
  t = 0;
}
button.addEventListener('click', () => {
  if (button.getAttribute('aria-disabled') === 'true') return; // he is still busy with the last one
  next();
  if (still) {
    // nothing moves: straight to how it comes out
    t = outcome();
    draw();
  }
});

// the dressing: a phone has room for a little of it
const dressing: [string, number, number, number, number][] = PHONE
  ? [['grass__lp', -1.6, -2.35, 60, 0.9], ['grass__lp', 1.08, -2.42, 140, 0.9], ['mushroom__a', 1.45, -2.3, 0, 1]]
  : [
      ['rock_medium__lp', 3.2, -0.85, 30, 0.9], ['rock_small__lp', 3.45, -0.4, 200, 0.75], ['rock_small__lp', -3.1, -1.0, 80, 0.9],
      ['grass__lp', 2.2, -0.8, 20, 1.1], ['grass__lp', 2.78, -0.62, 140, 1], ['grass__lp', 2.95, -0.35, 80, 0.75],
      ['grass__lp', -2.85, -1.1, 60, 1.1], ['grass__lp', -2.38, -1.1, 200, 0.9], ['flowers__lp', -2.12, -1.4, 10, 0.95], ['mushroom__a', 2.98, 0.02, 0, 1],
    ];
Promise.all([
  loader.loadAsync('/models/kit/goblin__lp.glb'),
  loader.loadAsync('/models/kit/d20__c.glb'),
  document.fonts.load('600 100px "Bricolage Grotesque Variable"', '4'),
  piece('signpost__a', SIGN.x, SIGN.z, 0, SIGN.size),
  piece('lantern_post__a', LAMP.x, LAMP.z, LAMP.yaw, LAMP.size),
  ...dressing.map((d) => piece(...d)),
]).then(([g, d, , sign, lamp]) => {
  inkFours();
  hang(sign);
  // the file's lamp is in candela for the island's scale; here it has one small camp to light
  lamp.traverse((o) => {
    if ((o as THREE.PointLight).isPointLight) (o as THREE.PointLight).intensity = night ? (PHONE ? 11 : 15) : 0.4;
  });
  // what glows throws no shadow of its own (this kind of shadow map draws whatever receives, too)
  if (night) lamp.getObjectByName('lantern')!.traverse((o) => (o.castShadow = o.receiveShadow = false));
  // brightest under the lantern, and out as far as the die and him
  const foot = lamp.getObjectByName('lantern_lamp')!.getWorldPosition(new THREE.Vector3());
  pool(foot.x, foot.z + 0.1, 4, 3.6, night ? 0.5 : 0.1);
  pool(foot.x + (PHONE ? 0.4 : 0.9), foot.z + (PHONE ? 0.9 : 0), PHONE ? 5.5 : 8.4, PHONE ? 6 : 6.4, night ? 0.5 : 0.07);
  for (const o of [g.scene, d.scene])
    o.traverse((m) => {
      if (!(m as THREE.Mesh).isMesh) return;
      m.castShadow = m.receiveShadow = true;
      m.frustumCulled = false; // skinned: its bounds are the bind pose's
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
  // no shine on it: a face that caught the light went pale and outshone its number
  d.scene.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const was = m.material as THREE.MeshStandardMaterial;
    m.material = new THREE.MeshLambertMaterial({ color: was.color, map: was.map, vertexColors: was.vertexColors, side: was.side });
  });
  markResults(d.scene.getObjectByName('d20c_numerals') as THREE.Mesh);
  die.add(d.scene);
  const used = new Set([rollIn, again(3, ONE), again(1, ONE)].flatMap((a) => a.cues.map((c) => c[1])));
  for (const clip of g.animations) if (used.has(clip.name)) clips.set(clip.name, mixer.clipAction(clip).play().setEffectiveTimeScale(0));

  for (let i = 0; i < Number(ask.get('roll') ?? 0); i++) next();
  t = held ?? (still ? outcome() : 0);
  if (still || held !== null) gl.domElement.style.transition = 'none'; // a held frame does not fade in either
  clock = t;
  frame();
  draw();
  new ResizeObserver(() => (frame(), draw())).observe(gl.domElement);
  requestAnimationFrame(() => (root.dataset.ready = '1'));
  if (still || held !== null) return;
  gl.setAnimationLoop((now) => {
    const step = last ? Math.min(0.05, (now - last) / 1000) : 0; // a tab that was away picks up where it left off
    t += step;
    clock += step;
    last = now;
    draw();
  });
});
