import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { figure, type Built } from './kit';
import type { Dock } from './dock';
import { worth, type Act, type ActGoblin } from './act';
import { createAlive, createPastimes, own, type Alive, type Spot } from './alive';
import { createCamp, type Camp } from './camp';
import { createFx, Cues, type Fx } from './fx';
import { face, mend, reaches, strain, THROWN, travel, type Of } from './pace';
import { LAWN, LIFE, SKY } from './life';
import { pageColour, pageLook } from '../site/theme';
import type { SkyPaint } from './sky';
import { PENCIL_LEAD } from '../hero/film/pencil.ts';
import { COORD, FRONT } from './blockout';
import { actions, saved, settled, state, type ActionKind, type Chip, type Effective, type Weather } from '../stage/state';
import { wind } from '../stage/wind';
import { breathe, spent } from '../stage/slices';
import { kept } from '../kept';

// THE CHIPS (Beat 2, u 2 to 8). The goblin acts out the three settings on the kit island: Light (he lights the
// lantern with a taper and night falls, then blows it out), Weather (he lassoes a passing cloud and hauls it down: it
// rains; he shakes it and it snows; he shoos it off) and Encounters (he tips three skeletons out of a sack and lines
// them up; a second click packs them away). All of it is keyed in Blender (blender/chips.py, weather_chip.py,
// encounters_chip.py) and written to chips.json twice over: `scroll`, sampled along u as dock.json is, and `takes`,
// each action sampled along its own progress, which a click plays in real time from wherever he stands (he trots
// there first). The night and the weather are numbers over the same kit (blender/night.py, weather.py, looks_v4.py): six
// looks for the lights the stage already has, a tint and a snow cover in the kit's shader, streaks and flakes. While the
// island is still a drawing (blockout.ts) the rain, the snow, the line and the storm cloud are drawn in pencil too, each
// taking its colour as the paint reaches it, and what only shines (the glows, the fireflies) waits for the paint.
//
// IN THE STORY NOTHING HERE IS SCRUBBED. Read at the scroll's own u, a visitor's wheel ran a minute of acting in a few
// seconds; so the goblin, the light, the weather and the skeletons are read at `p` instead, the performance's own
// place along the same tracks, which goes after the scroll in its own time and bounds on when the scroll has left an
// act behind (act.ts). A skip eases the looks to where it puts the story; the goblin's bound is act.ts's.
// The camera, the words and the rest of the page still follow u. Under reduced motion, and off the story, p is u.
//
// Blender is Z-up, the kit Y-up: (x, y, z) there is (x, z, -y) here; a quaternion (w, x, y, z) there is (x, z, -y, w).
//
// LIGHTS. Each look's own (chips.json `looks`, blender/looks_v4.py) are in the page's units. A lamp is the file's candela
// over 10000 (kit.ts), which for W watts is W x 683 / 4pi / 10000; the lantern's pool is still written in watts:
const WATT = 683 / (4 * Math.PI) / 10000; // Blender lamp watts -> Point/SpotLight intensity, the kit's own scale
// Calibrated once against Blender's night frames (blender/out/look/light2/chip_u3.4, night_dock_night): this scene's
// lamps fall off as the inverse square from a point with no Blender soft radius, so the lantern's pool needs this much
// more than its watts to light the same patch of dirt; the emissive glows (spots, eyes, fireflies, the taper) are
// Blender's emission strengths times GLOW, since nothing here blooms.
const POOL_GAIN = 2.5;
export const GLOW = 0.6;

const KIT = '/models/kit/';
const DEG = Math.PI / 180;

type Track = number[];
type Clips = Record<string, { w: Track; t: Track }>;
interface Group {
  goblin: { x: Track; y: Track; z: Track; yaw: Track };
  clips: Clips;
  taper?: { socket: Track; lit: Track };
  lantern?: Track; night?: Track; brim?: Track;
  camera?: { up: Track; into: Track };
  cloud?: { x: Track; y: Track; z: Track; sx: Track; sz: Track };
  grey?: Track; rain?: Track; snow?: Track; hush?: Track;
  line?: { coil: Track; reach: Track; held: Track; sway: Track };
  sack?: { x: Track; y: Track; z: Track; qw: Track; qx: Track; qy: Track; qz: Track };
  monsters?: { x: Track; y: Track; z: Track; qw: Track; qx: Track; qy: Track; qz: Track; size: Track; sockets: Track; clips: Clips }[];
}
interface Take extends Group {
  seconds: number; rate: number; u: Track | null; cues?: Record<string, number | number[]>;
  /** which way his spring is bowed when he is not at the take's own start, metres for each metre off it (light_take.py) */
  bow?: [number, number];
  /** the seconds its walk to where the work starts takes (weather_chip.py, encounters_chip.py) */
  walking?: number; to_sack?: number;
}
interface Night {
  lantern: { night: number; pool: number; cone: number }; fire: { day: number };
  fill: { color: string; way: [number, number, number] };
  sheet: { paper: string; ink: string; luma: [number, number] };
  spots: { color: [number, number, number]; strength: number };
  fireflies: { color: string; strength: number; size: number };
  sockets: { color: [number, number, number]; strength: number };
}
/** One of the six looks: the wash behind the island and its haze, the light from all round (from above, from below), the
 *  sun or the moon, the light with no shadow (`back`), the two lamps, and how much of the lantern's pool there is */
interface Light {
  sky: SkyPaint; haze: string; world: { color: string; ground: string; strength: number };
  key: { color: string; strength: number }; back: number; fire: number; lantern: number; pool: number;
}
type Lights = Record<Weather, Light>;
export interface ChipsFile {
  per_u: number; span: [number, number]; sockets: string[]; files: Record<string, string>;
  scroll: Group; takes: Record<string, Take>; night: Night;
  looks: { day: Lights; night: Lights; back: { color: string; way: [number, number, number] } };
  fireflies: { x: number; y: number; z: number; drift: number }[];
  weather: {
    look: {
      cloud: { scale: number; puff: [number, number]; paint: Record<Weather, number> };
      wet: { tint: string; tint_by: number; rough: number; cloud: string; fire: number; flames: [number, number] };
      snow: { color: string; cover: [number, number]; turn: number; greens: [number, number]; cloud: string; flames: [number, number] };
      rain: { width: number; slant: number; color: string; glow: number; alpha: number; top: number };
      flakes: { color: string; glow: number; top: number };
    };
    streaks: { x: number; y: number; z: number; len: number }[];
    flakes: { x: number; y: number; z: number; r: number }[];
    line: { behind: number; length: number; arc: number; ring: number; points: number };
  };
}

/** What the page needs back from a frame: the camera's drift from the dock framing (its look point up, metres of the
 *  kit, and in, a part of its distance) and the island's looks, for the stage's lights and the site's palette. */
export interface ChipsLook { up: number; into: number; night: number; lantern: number; rain: number; snow: number; grey: number; hush: number }

/** `still`: in the freeze only he lives */
export interface Seen { his: Spot[]; theirs: Spot[]; up: number; still: boolean }

export interface Chips {
  /** everything at u, the goblin included (after dock.at, before his mixer runs); `dt` runs the clicked takes.
   *  `play`: the performance's clock (act.ts): in the story he and the looks are read at its p, not at u */
  at(u: number, dt: number, reduced: boolean, play?: Act | null): ChipsLook;
  /** the seconds of playing each sample of the scroll is worth, from u 2 (act.ts) */
  secs: Float32Array;
  /** the least each can be gone through in (pace.ts) */
  least: Float32Array;
  /** he is in the air on the Light take's own leap */
  leaping(): boolean;
  /** the goblin as act.ts needs him: every action of his, and the bound */
  goblin: ActGoblin;
  /** the stretches of scroll the story does not play: a clicked chip's is the visitor's */
  passed(): [number, number][];
  /** what his work gives off, for the beats after this one (in the kit's space) */
  fx: Fx;
  /** and what the camp answers with (camp.ts) */
  camp: Camp;
  /** after his mixer has run and the blockout has set the lamps: his brim, the taper's flame, the line, the lights.
   *  `real`: the frame's own time, which he and what he kicks up keep in Beat 3's freeze (dt is 0 in it) */
  after(dt: number, on: number, cam: THREE.Camera, real?: number): void;
  /** between his mixer and act.ts's last word on his bones: what he and the skeletons do of themselves (alive.ts) */
  alive(dt: number, on: boolean, cam: THREE.Camera): void;
  /** what there is to see from u 8, for him and for them, and how far his ears are up at it (table.ts) */
  see(what: Seen | null): void;
  /** the toggles as the island shows them, for the chip rail */
  effective(u: number): Effective;
  /** what the goblin is doing: following the scroll, on a take, held where one left him, or trotting */
  doing(): 'scroll' | 'take' | 'held' | 'trot';
  /** past u 8 the chips are done: whatever it is doing or has waiting is finished at once, its end state applied */
  settle(): void;
  /** the three skeletons, their clips in MON_CLIPS order: from u 8 Beat 3 stands them in their row (table.ts) */
  monsters: { holder: THREE.Group; eyes?: THREE.MeshStandardMaterial; acts: (THREE.AnimationAction | null)[]; alive: Alive;
    /** seconds its idle has run on by itself, over the time the tracks give it */
    idle: number }[];
  /** the weather on what the island gains after this (table.ts's land and figures), as on the island's own */
  dress(o: THREE.Object3D, role: 'goblin' | 'land'): void;
}

export interface ChipsStage {
  scene: THREE.Scene;
  lights: { hemi: THREE.HemisphereLight; key: THREE.DirectionalLight; back: THREE.DirectionalLight };
  /** the sky's middle colour (sky.ts), and the haze: turned from the day's to the night's */
  sky: { mid: THREE.Color }; fog: THREE.Fog;
  mixers: THREE.AnimationMixer[];
  /** what falls (createFall), which was there before the models were */
  fall: Fall;
  /** how far a piece standing at (x, z) has popped in (blockout.ts), so nothing moving shows before its ground */
  popped: (x: number, z: number) => number;
}

// ---------------------------------------------------------------------------------------------------------------
// reading the tracks: a group of them flattened, so a frame is read into one array and two frames blend as arrays

const lerpAt = (tr: Track, i: number, k: number) => tr[i] + (tr[i + 1] - tr[i]) * k;

/** A set of tracks read together at a fractional sample; a missing track reads 0. */
class Reader {
  n: number;
  constructor(public tracks: (Track | undefined)[]) {
    this.n = tracks.find((t) => t)?.length ?? 1;
  }
  read(f: number, out: Float32Array) {
    const at = Math.min(Math.max(f, 0), this.n - 1);
    const i = Math.min(Math.floor(at), this.n - 2), k = at - i;
    this.tracks.forEach((tr, j) => (out[j] = tr ? (this.n > 1 ? lerpAt(tr, Math.max(i, 0), k) : tr[0]) : 0));
  }
}

// the goblin's frame: where he stands, his brim, the taper, the camera's drift, then each of his clips' weight and time
const G = { x: 0, y: 1, z: 2, yaw: 3, brim: 4, socket: 5, lit: 6, up: 7, into: 8, clips: 9 };
// the light: how far night has fallen, how far the lantern is lit
const L = { night: 0, lantern: 1, size: 2 };
// the weather: the cloud's middle, belly and squash; how grey, rain, snow, the hush; the line
const W = { x: 0, y: 1, z: 2, sx: 3, sz: 4, grey: 5, rain: 6, snow: 7, hush: 8, coil: 9, reach: 10, held: 11, sway: 12, size: 13 };
// the encounter: the sack's place and turn, then each monster's place, turn, size, sockets and its clips (w, t)
export const MON_CLIPS = ['bundle', 'rise', 'idle', 'shuffle', 'rattle'] as const;
const MON = 9 + MON_CLIPS.length * 2;
const E = { sack: 0, mon: 7, size: 7 + 3 * MON };

function readers(g: Group, names: string[]) {
  const gob = [g.goblin.x, g.goblin.y, g.goblin.z, g.goblin.yaw, g.brim, g.taper?.socket, g.taper?.lit, g.camera?.up, g.camera?.into];
  for (const n of names) gob.push(g.clips[n]?.w, g.clips[n]?.t);
  const c = g.cloud, l = g.line;
  const ms = g.monsters ?? [];
  const enc: (Track | undefined)[] = g.sack ? [g.sack.x, g.sack.y, g.sack.z, g.sack.qw, g.sack.qx, g.sack.qy, g.sack.qz] : [];
  for (const m of ms) {
    enc.push(m.x, m.y, m.z, m.qw, m.qx, m.qy, m.qz, m.size, m.sockets);
    for (const n of MON_CLIPS) enc.push(m.clips[n]?.w, m.clips[n]?.t);
  }
  return {
    g: new Reader(gob),
    l: g.night ? new Reader([g.night, g.lantern]) : null,
    w: c ? new Reader([c.x, c.y, c.z, c.sx, c.sz, g.grey, g.rain, g.snow, g.hush, l?.coil, l?.reach, l?.held, l?.sway]) : null,
    e: g.sack ? new Reader(enc) : null,
  };
}
type Readers = ReturnType<typeof readers>;

// the takes a click plays, and the chips' segments of the scroll (a clicked chip's segment holds: state.ts)
const TAKE_OF: Record<ActionKind, string> = {
  lightOn: 'light_on', lightOff: 'light_off', rain: 'rain_on', snow: 'snow_on', clear: 'clear', monsters: 'monsters_on', swap: 'monsters_off',
};
// on the homepage at rest the Light's two are the quick ones, cut from the same clips (blender/light_take.py): each ends
// just as its long one does. The story has the long ones, by the scroll and by a click in its rail
const QUICK: Partial<Record<ActionKind, string>> = { lightOn: 'light_on_quick', lightOff: 'light_off_quick' };
const isQuick = (name: string) => Object.values(QUICK).includes(name);
const takeOf = (kind: ActionKind) => (!actions.story && QUICK[kind]) || TAKE_OF[kind];
const CHIP_OF: Record<string, Chip> = {
  light_on_quick: 'light', light_off_quick: 'light',
  light_on: 'light', light_off: 'light', rain_on: 'weather', snow_on: 'weather', clear: 'weather', monsters_on: 'encounters', monsters_off: 'encounters',
};
const SEGMENT: Record<Chip, [number, number]> = { light: [2, 4], weather: [4, 6], encounters: [6, 8] };
// the trot from wherever he is to where a take starts (or back to the scroll): a scurry at 1.3 times the clip's own
// speed (`clip`, goblin_anim SCURRY_SPEED). Already on his mark, he only settles into the take's first pose, over `stand`
const TROT = { speed: 1.2, clip: 0.913, turn: 7, fade: 0.2, settle: 0.35, stand: 0.2 };
// A CLICK'S TAKE plays at one pace, in the story and on the homepage: the Light's two as they were cut
// (blender/light_take.py paces them itself), the rest at PACE times the speed their clips were keyed at. A take that
// opens with a walk to where the work is (rain_on, monsters_on) is taken up past it, `lead` seconds on: the trot has
// brought him there
const PACE: Record<string, number> = { light_on: 1, light_off: 1, light_on_quick: 1, light_off_quick: 1 };
const PACED = 1.25;
const LEAD = 0.08;
// A quick take has no time for a trot. The one that lights the lantern he plays from wherever he is: he springs for the arm
// from there. For the one that puts it out he has to be under it: from further off than `near` he gets there in one bound,
// `pace` times the leap clip's own speed on the ground and `air` seconds off it, `lift` metres up at the least, and is
// at work `land` seconds after. Either way he is out of what he was doing over `fade`. For the spring and for the bound:
// he goes `over` metres higher for each metre there is to go, clear of the flames, and is bowed toward the camera, round the
// lantern, `late` on the way (1 is evenly), so that he is by the fire before he swings out
const SPRING = { near: 0.3, pace: 1.5, air: 0.52, land: 0.08, fade: 0.2, lift: 0.06, over: [0.25, 0.13], late: [1.15, 2.5] };
// the scroll's walks (to the weather's spot) are scurried, as the dock's are (dock.ts SCURRIED)
const WALKS = { stride: 0.3286 / 0.913, pace: 1.3 };
// the story starts from the visitor's saved look and eases to its own over the first stretch of scroll (and back)
const SAVED_U = 0.5;
// the island's three looks, each driven by a take of its own chip only
const LOOK_OF = { l: 'light', w: 'weather', e: 'encounters' } as const;
// rain falls at 4 to 5.5 m/s, leaning with the wind (stage/wind.ts), flakes at 0.4 to 0.7 m/s, each swaying a
// little on its own (amp metres, at hz)
/** how much of the light a cloud's shadow takes, at noon on a clear day */
const SHADED = 0.12;
const FALL = { rain: [4, 5.5], flakes: [0.4, 0.7], sway: { amp: [0.03, 0.08], hz: [0.3, 0.7] } };

const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const wrapDeg = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;

// Blender's axes to the kit's
const kit = (x: number, y: number, z: number, out: THREE.Vector3) => out.set(x, z, -y);
const hash = (i: number, k: number) => {
  const s = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
  return s - Math.floor(s);
};

export const readChips = () => fetch(kept(`${KIT}chips.json`)).then((r) => r.json() as Promise<ChipsFile>);

/** The storm cloud as it hangs over the camp once it rains or snows, for the drawing (blockout.ts add): its own solid, and
 *  where it stands. */
export async function readStorm(file: ChipsFile, weather: 'rain' | 'snow') {
  const { scene } = await new GLTFLoader().loadAsync(KIT + file.files.cloud);
  scene.updateMatrixWorld(true);
  const parts: THREE.BufferGeometry[] = [];
  scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const bare = new THREE.BufferGeometry().setAttribute('position', mesh.geometry.getAttribute('position').clone()).setIndex(mesh.geometry.index);
    parts.push((bare.index ? bare.toNonIndexed() : bare).applyMatrix4(mesh.matrixWorld));
  });
  const c = file.takes[weather === 'rain' ? 'rain_on' : 'snow_on'].cloud!, s = file.weather.look.cloud.scale;
  const [x, y, z, sx, sz] = [c.x, c.y, c.z, c.sx, c.sz].map((t) => t.at(-1)!);
  return { solid: mergeGeometries(parts), placed: new THREE.Matrix4().makeScale(s * sx, s * sz, s * sx).setPosition(kit(x, y, z, new THREE.Vector3())) };
}

// WHAT FALLS is drawn in pencil till the paint has passed it: a streak is a stroke, a flake a small diamond in outline,
// a little larger than it will be so that it reads as drawn. None is there before the pencil has been by.
function drawnFirst(m: THREE.Material, flake: boolean, grown: THREE.IUniform<number>) {
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, FRONT, { uDrawLead: PENCIL_LEAD, uGrown: grown });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${COORD}\nuniform float uGrown;\nvarying float vDwPaint;\nvarying vec3 vDwAt;`)
      .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        float dwC = rvCoord(instanceMatrix[3].xyz);
        vDwPaint = smoothstep(0.0, 0.9, dwC - uFront);
        vDwAt = position;
        transformed *= step(dwC, uDrawn) * mix(uGrown, 1.0, vDwPaint)${flake ? ' * mix(1.7, 1.0, vDwPaint)' : ''};`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uDrawLead;\nvarying float vDwPaint;\nvarying vec3 vDwAt;')
      .replace('#include <dithering_fragment>', /* glsl */ `#include <dithering_fragment>
        ${flake ? `{
          // an octahedron's edges are where one of its three is nothing
          vec3 dwE = abs(vDwAt) / max(fwidth(vDwAt), vec3(1e-4));
          if (vDwPaint < 0.5 && min(dwE.x, min(dwE.y, dwE.z)) > 1.0) discard;
        }` : ''}
        gl_FragColor.rgb = mix(uDrawLead, gl_FragColor.rgb, vDwPaint);`);
  };
  m.customProgramCacheKey = () => `fall${flake ? '-flake' : ''}`;
}

export interface Fall {
  group: THREE.Group;
  /** the models are in: each comes down to the turf under it, going on from where it is */
  land(turfAt: (x: number, y: number) => number): void;
  /** `rain` and `snow`, 0 to 1; `on` is 0 under reduced motion; `cam` is whoever is watching, and without one the last
   *  it was drawn for */
  at(dt: number, on: number, rain: number, snow: number, cam?: THREE.Camera): void;
}

/** The rain's streaks and the snow's flakes: each falls from its top to the turf under it and round again, at a speed
 *  of its own, and comes down on its own x and y. On the way it is carried across the screen by the wind the page's own
 *  rain and snow go by (stage/wind.ts), however the island is turned. At time 0 each is at its written height, which is
 *  where they stand under reduced motion. They need only the chips' file, so they fall on the drawing while the models
 *  load. */
export function createFall(file: ChipsFile): Fall {
  const WX = file.weather.look, group = new THREE.Group();
  const grown = { value: 0 };
  let clock = 0;
  // THE LEAN is the screen's: a tangent there, to its right. What falls goes along the camera's right laid flat on the
  // island's ground (`side`, in the kit's axes), by as much for each metre down as the lens then shows as that lean; and
  // that is a little different at every place, for a lens that looks down shows uprights apart from its middle aslant
  let seen: THREE.Camera | null = null;
  const view = new THREE.Matrix4(), side = new THREE.Vector3(1, 0, 0), at3 = new THREE.Vector3();
  const watch = (cam: THREE.Camera) => {
    cam.updateWorldMatrix(true, false);
    group.updateWorldMatrix(true, false);
    view.copy(cam.matrixWorld).invert().multiply(group.matrixWorld);
    const e = view.elements;
    side.set(e[0], 0, e[8]).normalize();
  };
  /** metres to the camera's right for each metre up (to its left, then: below 0), at a point of the kit's, for a lean of `tan` on the screen */
  const slant = (p: THREE.Vector3, tan: number) => {
    if (!seen) return -tan;
    const e = view.elements, v = at3.copy(p).applyMatrix4(view), far = -v.z;
    const sx = e[0] * side.x + e[8] * side.z, sy = e[1] * side.x + e[9] * side.z, sz = e[2] * side.x + e[10] * side.z;
    // how a metre up and a metre to the side go over the picture, each across and up
    const upX = e[4] * far + v.x * e[6], upY = e[5] * far + v.y * e[6], sideX = sx * far + v.x * sz, sideY = sy * far + v.y * sz;
    return -(tan * upY + upX) / (sideX + tan * sideY);
  };
  // one that falls: where it is written, how fast it goes, the highest and the lowest it is
  const lots = (at: { x: number; y: number; z: number }[], half: number[], speeds: number[], k: number) => {
    const from = at.map((p) => p.z), low = [...half], speed = at.map((_, i) => lerp(speeds[0], speeds[1], hash(i, k)));
    const z = (i: number, t: number, top: number) => {
      const span = top - low[i];
      return t > 0 && span > 0.05 ? top - ((((top - from[i] + speed[i] * t) % span) + span) % span) : at[i].z;
    };
    const land = (turfAt: (x: number, y: number) => number, top: number) =>
      at.forEach((p, i) => {
        const now = z(i, clock, top);
        low[i] = turfAt(p.x, p.y) + half[i];
        from[i] = clock > 0 ? now + speed[i] * clock : p.z;
      });
    return { z, low, land };
  };
  const rain = (() => {
    const R = WX.rain, S = file.weather.streaks;
    const g = new THREE.CylinderGeometry(R.width / 2, R.width / 2, 1, 3, 1).translate(0, -0.5, 0);
    const m = new THREE.MeshStandardMaterial({
      color: R.color, emissive: R.color, emissiveIntensity: R.glow, roughness: 0.5, transparent: true, opacity: 0, depthWrite: false,
    });
    drawnFirst(m, false, grown);
    const mesh = new THREE.InstancedMesh(g, m, S.length);
    const lot = lots(S, S.map((st) => st.len), FALL.rain, 1);
    const p = new THREE.Vector3(), mt = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0), way = new THREE.Vector3();
    const place = (t: number, tan: number) => {
      S.forEach((st, i) => {
        // its foot comes down at its own x and y
        const z = lot.z(i, t, R.top), by = slant(kit(st.x, st.y, z, p), tan), long = Math.hypot(1, by);
        p.addScaledVector(side, by * (z - lot.low[i] + st.len));
        q.setFromUnitVectors(up, way.copy(up).addScaledVector(side, by).normalize());
        mesh.setMatrixAt(i, mt.compose(p, q, s.set(1, st.len * long, 1)));
      });
      mesh.instanceMatrix.needsUpdate = true;
    };
    return { mesh, m, lot, place };
  })();
  const flakes = (() => {
    const F = WX.flakes, S = file.weather.flakes, SW = FALL.sway;
    const m = new THREE.MeshStandardMaterial({ color: F.color, emissive: F.color, emissiveIntensity: F.glow, roughness: 0.5, flatShading: true });
    drawnFirst(m, true, grown);
    const mesh = new THREE.InstancedMesh(new THREE.OctahedronGeometry(1, 0), m, S.length);
    const e = new THREE.Euler();
    // turned at random, the same every time, so each catches the light a facet at a time
    const q = S.map((_, i) => new THREE.Quaternion().setFromEuler(e.set(((i * 2.39) % 3.14), ((i * 1.71) % 3.14), ((i * 0.97) % 3.14))));
    const s = S.map((f) => new THREE.Vector3(f.r, f.r * 1.4, f.r));
    const lot = lots(S, S.map((f) => f.r), FALL.flakes, 2);
    const amp = S.map((_, i) => lerp(SW.amp[0], SW.amp[1], hash(i, 3)));
    const hz = S.map((_, i) => lerp(SW.hz[0], SW.hz[1], hash(i, 4)) * Math.PI * 2);
    const phase = S.map((_, i) => hash(i, 5) * Math.PI * 2);
    const p = new THREE.Vector3(), mt = new THREE.Matrix4();
    const place = (t: number, tan: number) => {
      S.forEach((f, i) => {
        const a = hz[i] * t + phase[i], z = lot.z(i, t, F.top);
        const x = f.x + amp[i] * (Math.sin(a) - Math.sin(phase[i])), y = f.y + amp[i] * (Math.cos(a * 0.8) - Math.cos(phase[i]));
        kit(x, y, z, p).addScaledVector(side, slant(p, tan) * (z - lot.low[i]));
        mesh.setMatrixAt(i, mt.compose(p, q[i], s[i]));
      });
      mesh.instanceMatrix.needsUpdate = true;
    };
    return { mesh, lot, place };
  })();
  for (const { mesh, place } of [rain, flakes]) {
    mesh.frustumCulled = false;
    mesh.visible = false;
    mesh.onBeforeRender = (_gl, _scene, cam) => (seen = cam);
    group.add(mesh);
    place(0, 0);
  }
  return {
    group,
    land(turfAt) {
      rain.lot.land(turfAt, WX.rain.top);
      flakes.lot.land(turfAt, WX.flakes.top);
    },
    at(dt, on, rainK, snowK, cam) {
      rain.mesh.visible = rainK > 1e-3;
      rain.m.opacity = WX.rain.alpha * rainK;
      flakes.mesh.visible = snowK > 1e-3;
      grown.value = on ? Math.min(1, grown.value + dt / 0.8) : 1;
      const was = clock;
      clock = on ? clock + dt : 0;
      if (clock !== was || !on) {
        if ((seen = cam ?? seen)) watch(seen);
        if (rain.mesh.visible) rain.place(clock, on ? wind.rain() : wind.still.rain);
        if (flakes.mesh.visible) flakes.place(clock, on ? wind.snow() : wind.still.snow);
      }
    },
  };
}

export async function createChips(built: Built, dock: Dock, stage: ChipsStage, file: ChipsFile): Promise<Chips> {
  const loader = new GLTFLoader();
  const [goblinManifest, kitManifest] = (await Promise.all([
    fetch(kept(`${KIT}goblin__lp_manifest.json`)).then((r) => r.json()),
    fetch(kept(`${KIT}manifest.json`)).then((r) => r.json()),
  ])) as [{ clips: { name: string; loop: boolean }[] }, { slots: { skeleton: { variants: Record<string, { glb: string; clips: { name: string; loop: boolean }[] }> } } }];
  // each of the three skeletons has a file of its own, or is another copy of the first's
  const bones = kitManifest.slots.skeleton.variants, SKELETONS = ['a', 'b', 'c'].map((k) => (bones[k] ?? bones.a).glb);
  const [taperFile, cloudFile, ...skeletonFiles] = await Promise.all(
    [file.files.taper, file.files.cloud, ...new Set(SKELETONS)].map((f) => loader.loadAsync(KIT + f)),
  );
  const skeletonOf = (i: number) => skeletonFiles[[...new Set(SKELETONS)].indexOf(SKELETONS[i])];
  const N = file.night, WX = file.weather.look, root = built.root;

  // ---- the goblin: every clip he has, each stepped (never played). The dock's own are shared with dock.ts, which
  // sets them below u 2; his idle keeps a clock of its own on top of the time the tracks give it
  const { node: goblin, mixer, clips: rigClips } = built.goblin;
  const loops = new Set(goblinManifest.clips.filter((c) => c.loop).map((c) => c.name));
  const names: string[] = [];
  const acts: THREE.AnimationAction[] = [];
  for (const clip of rigClips) {
    names.push(clip.name);
    acts.push(mixer.clipAction(clip));
  }
  const rest = dock.actions.get('rest');
  if (rest) {
    names.push('rest');
    acts.push(rest);
  }
  for (const a of acts) {
    a.play();
    a.setEffectiveTimeScale(0);
  }
  const idleAt = names.indexOf('idle_alive');
  const docks = new Set([...dock.actions.values(), ...(idleAt >= 0 ? [acts[idleAt]] : [])]);
  // the bound that carries him over what the story skips (act.ts): its frames off and on the ground, as seconds
  const leapClip = goblinManifest.clips.find((c) => c.name === 'leap') as { last: number; cues?: { off: number; on: number } } | undefined;
  const leapAt = names.indexOf('leap');
  const leapAct = leapClip?.cues && leapAt >= 0
    ? { action: acts[leapAt], off: (leapClip.cues.off / leapClip.last) * rigClips[leapAt].duration, on: (leapClip.cues.on / leapClip.last) * rigClips[leapAt].duration }
    : null;
  let idleClock = 0, idleFrom = 0; // (in the story it runs on from where that began: the track's own time for it is the scroll's)
  const NG = G.clips + names.length * 2;

  // ---- the tracks, read through once (pace.ts): their slips mended, he turned to where he is going, and the least
  // each sample can be gone through in found, for the story's own and for each take's
  const skelClip = new Map(skeletonOf(0).animations.map((c) => [c.name, c]));
  const hisClips: Of = (name) => {
    const i = names.indexOf(name === 'walk' ? 'scurry' : name);
    return i < 0 ? undefined : { clip: acts[i].getClip(), rate: name === 'walk' ? WALKS.stride : name === 'idle_alive' ? 0 : 1 };
  };
  const theirs: Of = (name) => {
    const clip = skelClip.get(name);
    return clip && { clip, rate: 1 };
  };
  const read = (g: Group) => {
    const least = new Float32Array(g.goblin.x.length - 1);
    mend(g.clips);
    face(g.goblin, g.clips, ['walk', 'scurry']);
    strain(g.clips, hisClips, least);
    travel(g.goblin, least, g.clips.leap?.w);
    for (const m of g.monsters ?? []) {
      mend(m.clips);
      strain(m.clips, theirs, least);
      // where one is while it does not exist is nowhere (0, 0, 0): it comes out where it is first seen, and goes where last
      for (let i = m.size.length - 2; i >= 0; i--)
        if (m.size[i] <= 1e-3 && m.size[i + 1] > 1e-3) for (const k of ['x', 'y', 'z', 'qw', 'qx', 'qy', 'qz'] as const) m[k][i] = m[k][i + 1];
      for (let i = 1; i < m.size.length; i++)
        if (m.size[i] <= 1e-3 && m.size[i - 1] > 1e-3 && !m.x[i] && !m.y[i]) for (const k of ['x', 'y', 'z', 'qw', 'qx', 'qy', 'qz'] as const) m[k][i] = m[k][i - 1];
      travel(m, least, undefined, THROWN);
    }
    if (g.sack) travel(g.sack, least, undefined, THROWN);
    return least;
  };
  const least = read(file.scroll);
  const scroll = readers(file.scroll, names);
  /** `at`: the seconds into the take, as it is played, that each of its samples comes at */
  interface Playing { take: Take; r: Readers; last: number; at: Float32Array }
  const takes = new Map<string, Playing>();
  for (const [name, take] of Object.entries(file.takes)) {
    if (spent()) await breathe();
    const slow = read(take), each = 1 / take.rate / (PACE[name] ?? PACED), at = new Float32Array(slow.length + 1);
    for (let i = 0; i < slow.length; i++) at[i + 1] = at[i] + Math.max(each, slow[i]);
    takes.set(name, { take, r: readers(take, names), last: take.goblin.x.length - 1, at });
  }
  /** how far into a take (0 to 1) `dt` seconds more of it bring him from `p` */
  const further = ({ at, last }: Playing, p: number, dt: number) => {
    const f = Math.min(p * last, last), i0 = Math.min(Math.floor(f), last - 1), t = at[i0] + (at[i0 + 1] - at[i0]) * (f - i0) + dt;
    let i = i0;
    while (i < last - 1 && at[i + 1] <= t) i++;
    return Math.min(1, (i + (t - at[i]) / (at[i + 1] - at[i])) / last);
  };
  const perU = file.per_u, [U0, U1] = file.span;
  const fOf = (u: number) => (Math.min(Math.max(u, U0), U1) - U0) * perU;

  // ---- what each sample of the scroll is worth in seconds of playing (act.ts). Where a take covers it, the take's
  // own clock (its `u`: each of its samples' place on the scroll), at its pace; elsewhere the most any clip of his
  // or of a skeleton's moves on over it, at PACED (a walk at the scurry it is played as)
  const secs = new Float32Array(file.scroll.goblin.x.length - 1);
  const covered = new Uint8Array(secs.length);
  for (const [name, { take }] of takes) {
    const us = take.u;
    if (!us || isQuick(name)) continue; // (the story plays the long ones)
    const pace = PACE[name] ?? PACED;
    let k = 0;
    for (let i = Math.ceil(fOf(us[0]) - 1e-6); i < secs.length && (U0 + (i + 1) / perU) <= us[us.length - 1] + 1e-6; i++) {
      // the take's seconds at this sample's two ends
      const at = (u: number) => {
        while (k < us.length - 2 && us[k + 1] < u) k++;
        const span = us[k + 1] - us[k];
        return (k + (span > 0 ? Math.min(1, Math.max(0, (u - us[k]) / span)) : 0)) / take.rate;
      };
      const a = at(U0 + i / perU), b = at(U0 + (i + 1) / perU);
      secs[i] = (b - a) / pace;
      covered[i] = name in PACE ? 2 : 1;
    }
  }
  // (a take keyed along the scroll fades from clip to clip over a sample or two: those are given their time, as
  // `worth` gives it elsewhere. The Light's two were cut in seconds and fade as they should)
  const fades = new Float32Array(secs.length);
  worth(file.scroll.clips, fades, () => 0);
  for (let i = 0; i < secs.length; i++) if (covered[i] === 1) secs[i] = Math.max(secs[i], fades[i]);
  worth(file.scroll.clips, secs, (name) => (name === 'idle_alive' || name === 'rest' ? 0 : name === 'walk' ? WALKS.stride / WALKS.pace : 1 / PACED), covered);
  for (const m of file.scroll.monsters ?? []) worth(m.clips, secs, (name) => (name === 'idle' ? 0 : 1 / PACED), covered);
  // (the walk inside a take's stretch is scurried too: it is worth the scurry's seconds, not the walk's)
  {
    const c = file.scroll.clips.walk;
    if (c) for (let i = 0; i < secs.length; i++) if (covered[i] && Math.min(c.w[i], c.w[i + 1]) > 0.5) secs[i] = (Math.abs(c.t[i + 1] - c.t[i]) * WALKS.stride) / WALKS.pace;
  }

  // his parts: the sockets the taper rides, the brim, the belt coil of rope, his hands for the line
  const named = (n: string) => goblin.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(n));
  const sockets = file.sockets.map((s) => named(s)!);
  const brim = named('hood_brim');
  const coil: THREE.Object3D[] = [];
  goblin.traverse((o) => {
    if (/^gl_rope|_rope\d*$/.test(o.name)) coil.push(o);
  });
  const handR = named('grip.r'), handL = named('hand.l');
  // the brim turns down about his own left-right axis (goblin_lp BRIM_DROP degrees at 1), from where it rests: both
  // from the bind pose, since his clips have already posed him
  const brimRest = new THREE.Quaternion(), brimAxis = new THREE.Vector3(1, 0, 0);
  goblin.traverse((o) => {
    const skin = o as THREE.SkinnedMesh;
    if (!skin.isSkinnedMesh || !brim) return;
    const bones = skin.skeleton.bones, b = bones.indexOf(brim as THREE.Bone), p = bones.indexOf(brim.parent as THREE.Bone);
    if (b < 0 || p < 0) return;
    const mb = skin.skeleton.boneInverses[b].clone().invert(), mp = skin.skeleton.boneInverses[p].clone().invert();
    const qb = new THREE.Quaternion().setFromRotationMatrix(mb.clone().extractRotation(mb));
    brimRest.setFromRotationMatrix(new THREE.Matrix4().extractRotation(mp.invert().multiply(mb)));
    brimAxis.set(1, 0, 0).applyQuaternion(qb.invert());
  });
  const BRIM_DROP = 32 * DEG;
  /** the most the brim's track is followed by, a second (the story only) */
  const BRIM_RATE = 10;
  let brimAt = NaN;

  await breathe();
  // ---- the taper: on one of his sockets, its grip at the socket bone's head and its stick along the bone; its
  // flame stands upright whatever the stick does
  const taper = taperFile.scene;
  sockets[0]?.add(taper); // from the start, so that it is got ready with him (Stage.tsx)
  const flame = taper.getObjectByName('flame')!;
  let taperLamp: THREE.PointLight | undefined;
  const flameParts: THREE.Object3D[] = [];
  taper.traverse((o) => {
    if ((o as THREE.PointLight).isPointLight) {
      taperLamp = o as THREE.PointLight;
      taperLamp.intensity /= 10000; // as kit.ts does every lamp the files carry
    }
    if ((o as THREE.Mesh).isMesh) {
      o.castShadow = true;
      if (((o as THREE.Mesh).material as THREE.Material).name === 'taper_flame') flameParts.push(o);
    }
  });
  const taperLampFull = taperLamp?.intensity ?? 0;
  // the lamp itself stands in the island and is brought to its place on the taper each frame (after): hidden with him it would
  // be one lamp fewer, and with that the shaders of all that is lit would be others
  const wick = new THREE.Object3D();
  if (taperLamp) {
    wick.position.copy(taperLamp.position);
    taperLamp.parent!.add(wick);
    root.add(taperLamp);
  }
  const sv = new THREE.Vector3(), rv = new THREE.Vector3();
  let socketAt = -1;
  // what of the taper is shown: past a skip it is put away and taken up where it is wanted, small in between
  const inHand = { socket: 0, lit: 0, was: [0, 0], full: 1 };

  // ---- the lantern and the fire: their lamps (set each frame by the blockout, then by the night here), the lantern's
  // pool, the mushrooms' spots
  const lampOf = (slot: string) => {
    let found: THREE.PointLight | undefined;
    root.children.find((o) => o.userData.slot === slot)?.traverse((o) => {
      if ((o as THREE.PointLight).isPointLight) found = o as THREE.PointLight;
    });
    return found;
  };
  const fireLamp = lampOf('campfire'), lanternLamp = lampOf('lantern_post');
  const pool = new THREE.SpotLight(new THREE.Color(1, 0.62, 0.22), 0, 0, (N.lantern.cone / 2) * DEG, 0.45, 2);
  pool.visible = !!lanternLamp;
  root.add(pool, pool.target);
  if (lanternLamp) {
    lanternLamp.updateWorldMatrix(true, false);
    root.worldToLocal(lanternLamp.getWorldPosition(pool.position));
    pool.position.y -= 0.12;
    pool.target.position.copy(pool.position).setY(pool.position.y - 1);
  }
  let spots: THREE.MeshStandardMaterial | undefined;
  root.traverse((o) => {
    const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined;
    if ((o as THREE.Mesh).isMesh && m?.name === 'spot') spots = m;
  });
  const SPOT = new THREE.Color(...N.spots.color);

  // ---- the night's own lights: the moon's fill from the camera's side (a sun with no shadow), in the stage's space
  const { hemi, key, back: nightFill } = stage.lights;
  const C = (hex: string) => new THREE.Color(hex);
  // by day the same light comes warm and low from behind the island. (night.py points the sun's -Z along `way`, in island
  // axes, so it shines from the other way; the kit is turned half round in the stage: Stage.tsx)
  const from = ([x, y, z]: [number, number, number], far: number) => new THREE.Vector3(x, z, -y).multiplyScalar(far).applyAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
  const FILL = { night: C(N.fill.color), day: C(file.looks.back.color), front: from(N.fill.way, -22), behind: from(file.looks.back.way, 22) };
  // the six looks: their colours (the haze, the key's, the light from all round's two) and strengths
  const lit = (x: Light) => ({
    c: [x.haze, x.key.color, x.world.color, x.world.ground].map(C),
    n: [x.key.strength, x.world.strength, x.back, x.fire, x.lantern, x.pool],
  });
  type Lit = ReturnType<typeof lit>;
  const litAll = (x: Lights) => ({ clear: lit(x.clear), rain: lit(x.rain), snow: lit(x.snow) });
  const LIT = { day: litAll(file.looks.day), night: litAll(file.looks.night) };
  const DAY = lit(file.looks.day.clear), NIGHT = lit(file.looks.night.clear); // each as the weather has it now
  const under = (x: Record<Weather, Lit>, rain: number, snow: number, out: Lit) => {
    out.c.forEach((c, i) => c.copy(x.clear.c[i]).lerp(x.rain.c[i], rain).lerp(x.snow.c[i], snow));
    out.n.forEach((_, i) => (out.n[i] = lerp(lerp(x.clear.n[i], x.rain.n[i], rain), x.snow.n[i], snow)));
  };
  dock.inks(C(N.sheet.ink), C(N.sheet.paper), N.sheet.luma);
  const wet = WX.wet, sn = WX.snow;
  const WET = { tint: new THREE.Color(1, 1, 1).lerp(C(wet.tint), wet.tint_by), cloud: C(wet.cloud) };
  const SNOW = { color: C(sn.color), cloud: C(sn.cloud) };

  // ---- the weather in the kit's own shader: every facet multiplied by the wet tint and made glossier; snow whitens
  // each facet by how far it faces up (land only: on what moves it would flicker facet by facet), and the greens under it
  // are duller; the clouds grey
  const U = {
    uWet: { value: 0 }, uWetTint: { value: WET.tint }, uRough: { value: wet.rough },
    uSnow: { value: 0 }, uSnowColor: { value: SNOW.color }, uCover: { value: new THREE.Vector2(...sn.cover) }, uGreens: { value: new THREE.Vector2(...sn.greens) },
    uGrey: { value: 0 }, uGreyColor: { value: WET.cloud.clone() }, uCloudTint: { value: new THREE.Color(1, 1, 1) }, uCloudAir: { value: 0 },
    uTime: LIFE.uTime, uShade: { value: 0 }, uPaint: { value: 1 },
  };
  const PARS = 'uniform float uWet; uniform vec3 uWetTint; uniform float uRough; uniform float uSnow; uniform vec3 uSnowColor; uniform vec2 uCover; uniform vec2 uGreens; uniform float uGrey; uniform vec3 uGreyColor; uniform vec3 uCloudTint; uniform float uCloudAir;' +
    ' uniform float uTime; uniform float uShade; uniform float uPaint; varying vec3 vWxAt;';
  // by day the shadows of clouds nobody sees go over the camp on the wind, and whoever is in it: two broad waves crossing
  const SHADE = `{
      vec2 wxP = vWxAt.xz * 0.95 + vec2(0.32, -0.24) * uTime;
      float wxS = sin(wxP.x + 0.7 * sin(wxP.y * 0.8)) + sin(wxP.y * 1.3 - 0.4 * wxP.x + 1.0);
      diffuseColor.rgb *= 1.0 - uShade * smoothstep(0.55, 1.35, wxS);
    }`;
  const COVER = {
    // light goes through a cloud: its shaded side is lit by the air it hangs in, and never as dark as a stone's
    cloud: 'diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uGreyColor, uGrey) * uCloudTint; totalEmissiveRadiance += diffuseColor.rgb * uCloudAir;',
    // the weather's own cloud is painted dark: brought up till it is a fair day's as he ropes it, and let down again as it greys
    storm: 'diffuseColor.rgb = pow(diffuseColor.rgb, vec3(uPaint)) * mix(vec3(1.0), uGreyColor, uGrey);',
    goblin: `diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, uWet);${SHADE}`,
    land: `diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, uWet);
      float wxTop = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b));
      float wxGreen = uSnow * smoothstep(0.0, 0.25, (diffuseColor.g - max(diffuseColor.r, diffuseColor.b)) / max(wxTop, 1e-3));
      diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(wxTop), diffuseColor.rgb, uGreens.x) * uGreens.y, wxGreen);
      float wxUp = dot(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
      diffuseColor.rgb = mix(diffuseColor.rgb, uSnowColor, uSnow * smoothstep(uCover.x, uCover.y, wxUp));${SHADE}`,
    // the painted ground (kit.ts painted): what looks down is only damp, or the rock under the rim goes black; the snow lies on
    // the flat of a tile and thins where the paint is dark or the edge rolls over, so the joints stay to be seen
    ground: `float wxOwn = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
      float wxBlown = mdLawn(diffuseColor.rgb, vWxKit);
      float wxUp = dot(nonPerturbedNormal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
      diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, uWet * (0.08 + 0.92 * smoothstep(0.0, 0.7, wxUp)));
      float wxTop = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b));
      float wxGreen = uSnow * smoothstep(0.0, 0.25, (diffuseColor.g - max(diffuseColor.r, diffuseColor.b)) / max(wxTop, 1e-3));
      diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(wxTop), diffuseColor.rgb, uGreens.x) * uGreens.y, wxGreen);
      float wxLies = smoothstep(uCover.x, uCover.y, wxUp) * smoothstep(0.02, 0.24, wxOwn) * (0.45 + 0.47 * smoothstep(0.90, 0.995, wxUp));
      diffuseColor.rgb = mix(diffuseColor.rgb, uSnowColor, uSnow * wxLies);
      // a gust crosses its grass (meadow.ts), a twentieth lighter to the eye at its hardest; none where snow lies on it
      diffuseColor.rgb *= 1.0 + 0.13 * (1.0 - uSnow) * smoothstep(0.5, 0.8, wxUp) * wxBlown;${SHADE}`,
    // the grass and the flowers: the wet a little less than the ground's, for they lie in their own dark; the snow on their tips
    // and not their roots, and little of it on a flower's head (vWxBend: meadow.ts's _bend)
    plant: `diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, 0.7 * uWet);
      float wxTop = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b));
      diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(wxTop), diffuseColor.rgb, 0.6 * uGreens.x) * uGreens.y, uSnow * (1.0 - vWxBend.y));
      diffuseColor.rgb = mix(diffuseColor.rgb, uSnowColor, uSnow * mix(0.35 + 0.57 * smoothstep(0.0, 0.055, vWxBend.x), 0.35, vWxBend.y));${SHADE}`,
  };
  // a figure's metal (kit.ts figure) has no colour of its own for the light from all round to fall on, and nothing here to
  // mirror, so it was black out of the sun: it mirrors that light, whatever the look has made of it
  const METAL = /* glsl */ `
    #if NUM_HEMI_LIGHTS > 0
      radiance += metalnessFactor * RECIPROCAL_PI * getHemisphereLightIrradiance(hemisphereLights[0], reflect(-geometryViewDir, geometryNormal));
    #endif`;
  const weathered = new Set<THREE.Material>();
  const weather = (m: THREE.Material, role: keyof typeof COVER) => {
    if (weathered.has(m) || !(m.name === 'facet' || m.userData.figure || role === 'plant')) return; // the flames, the lit glass, the spots and the eyes are left be
    weathered.add(m);
    if (role === 'land' && m.userData.ground) role = 'ground';
    const before = m.onBeforeCompile, key = m.customProgramCacheKey;
    m.onBeforeCompile = (shader, renderer) => {
      before.call(m, shader, renderer);
      Object.assign(shader.uniforms, U);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWxAt;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvWxAt = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${PARS}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${role === 'cloud' || role === 'storm' ? '' : 'roughnessFactor = mix(roughnessFactor, min(roughnessFactor, uRough), uWet);'}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${COVER[role]}`);
      if (role === 'ground') {
        Object.assign(shader.uniforms, { uLife: LIFE.uLife, uMdTime: LIFE.uMdTime, uMdAir: LIFE.uMdAir });
        shader.vertexShader = shader.vertexShader
          .replace('varying vec3 vWxAt;', 'varying vec3 vWxAt;\nvarying vec2 vWxKit;')
          .replace('#include <project_vertex>', 'vWxKit = transformed.xz;\n#include <project_vertex>');
        shader.fragmentShader = shader.fragmentShader.replace('varying vec3 vWxAt;', `varying vec3 vWxAt;\nvarying vec2 vWxKit;\n${LAWN}`);
      }
      if (role === 'plant') {
        shader.vertexShader = shader.vertexShader
          .replace('varying vec3 vWxAt;', 'varying vec3 vWxAt;\nvarying vec2 vWxBend;')
          .replace('#include <project_vertex>', 'vWxBend = _bend;\n#include <project_vertex>');
        // a card is lit the same from both sides: its turns look up, not out of its face
        shader.fragmentShader = shader.fragmentShader
          .replace('varying vec3 vWxAt;', 'varying vec3 vWxAt;\nvarying vec2 vWxBend;')
          .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
      }
      if (m.userData.figure) shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>\n${METAL}`);
    };
    m.customProgramCacheKey = () => `${key.call(m)}|wx-${role}${m.userData.figure ? '-figure' : ''}`;
    m.needsUpdate = true;
  };
  const weatherAll = (o: THREE.Object3D, role: keyof typeof COVER | null) =>
    o.traverse((c) => {
      const mesh = c as THREE.Mesh;
      if (!mesh.isMesh) return;
      // what was merged keeps a `life` attribute saying what it is (kit.ts): 2 is a cloud
      const life = mesh.geometry.getAttribute('life');
      const m = mesh.material as THREE.Material;
      weather(m, m.name?.startsWith('plant_') ? 'plant' : role ?? (life && Math.floor(life.getX(0)) === 2 ? 'cloud' : 'land'));
    });

  // ---- the weather cloud, the sack
  const cloud = cloudFile.scene;
  root.add(cloud);
  cloud.traverse((o) => (o.castShadow = o.receiveShadow = true));
  const sack = root.children.find((o) => o.userData.slot === 'sack');

  // ---- the three skeletons, each its own clips, stepped
  const skelClips = bones.a.clips;
  const skelLoops = new Set(skelClips.filter((c) => c.loop).map((c) => c.name));
  const SOCKETS = new THREE.Color(...N.sockets.color);
  const monsters = [0, 1, 2].map((i) => {
    const holder = new THREE.Group();
    const body = clone(skeletonOf(i).scene);
    holder.add(body);
    figure(body);
    let eyes: THREE.MeshStandardMaterial | undefined;
    body.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const m = mesh.material as THREE.MeshStandardMaterial;
      if (m.name.startsWith('skeleton_sockets')) {
        eyes ??= m.clone();
        eyes.emissive.copy(SOCKETS);
        mesh.material = eyes;
      }
    });
    const mx = new THREE.AnimationMixer(body);
    const clipActs = MON_CLIPS.map((n) => {
      const clip = skeletonOf(i).animations.find((c) => c.name === n);
      const a = clip ? mx.clipAction(clip) : null;
      a?.play();
      a?.setEffectiveTimeScale(0);
      a?.setEffectiveWeight(0);
      return a;
    });
    stage.mixers.push(mx);
    holder.visible = false;
    root.add(holder);
    return { holder, eyes, acts: clipActs, alive: createAlive(`skeleton ${i}`, 'bones', holder, []), idle: 0 };
  });

  await breathe();
  // ---- the turf under each streak and flake is found once, down onto the island's ground
  // (its triangles by the half metre they lie in, so that each look down reads the few that are there and not all of them)
  const turfAt = (() => {
    const CELL = 0.5, cells = new Map<string, number[]>(), at = (x: number) => Math.floor(x / CELL);
    const t = [0, 1, 2].map(() => new THREE.Vector3());
    root.traverse((o) => {
      const g = (o as THREE.Mesh).geometry;
      const anchor = (o as THREE.Mesh).isMesh ? g.getAttribute('anchor') : undefined;
      if (!anchor || g.index) return;
      // merged in the island's own space (kit.ts batch), the ground carrying 0 in its anchor's w
      const p = g.getAttribute('position');
      for (let i = 0; i < p.count; i += 3) {
        if (anchor.getW(i) !== 0) continue;
        const xs = [0, 1, 2].map((j) => p.getX(i + j)), zs = [0, 1, 2].map((j) => p.getZ(i + j));
        for (let a = at(Math.min(...xs)); a <= at(Math.max(...xs)); a++)
          for (let b = at(Math.min(...zs)); b <= at(Math.max(...zs)); b++) {
            const key = `${a}|${b}`;
            if (!cells.has(key)) cells.set(key, []);
            for (let j = 0; j < 3; j++) cells.get(key)!.push(xs[j], p.getY(i + j), zs[j]);
          }
      }
    });
    const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0)), hit = new THREE.Vector3();
    return (x: number, y: number) => {
      const from = kit(x, y, 20, ray.origin), pos = cells.get(`${at(from.x)}|${at(from.z)}`) ?? [];
      let top = -Infinity;
      for (let i = 0; i < pos.length; i += 9) {
        t.forEach((v, j) => v.fromArray(pos, i + j * 3));
        if (ray.intersectTriangle(t[0], t[1], t[2], false, hit)) top = Math.max(top, hit.y);
      }
      return top > -Infinity ? top : 0;
    };
  })();
  stage.fall.land(turfAt);
  const flies = (() => {
    const F = file.fireflies;
    const m = new THREE.MeshBasicMaterial({ color: C(N.fireflies.color).multiplyScalar(1.3), transparent: true, opacity: 0, depthWrite: false });
    const mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(N.fireflies.size * 1.4, 1), m, F.length);
    mesh.frustumCulled = false;
    mesh.visible = false;
    root.add(mesh);
    return {
      mesh, m, at: F.map((f) => kit(f.x, f.y, f.z, new THREE.Vector3())), drift: F.map((f) => f.drift),
      // each wakes at its own depth of dusk, and breathes its light at its own pace
      wake: F.map((_, i) => 0.6 * hash(i, 7)), pace: F.map((_, i) => lerp(1.1, 2.3, hash(i, 8))),
    };
  })();

  // ---- what his work gives off (fx.ts): the glows round the small lights, and what the sparks and the dust hang on
  const fx = createFx();
  root.add(fx.group);
  const lampAt = new THREE.Vector3(), fireAt = new THREE.Vector3(), tip = new THREE.Vector3();
  if (lanternLamp) root.worldToLocal(lanternLamp.getWorldPosition(lampAt));
  const lampHung = lampAt.clone();
  if (fireLamp) {
    fireLamp.updateWorldMatrix(true, false);
    root.worldToLocal(fireLamp.getWorldPosition(fireAt));
  }
  const halo = {
    lantern: fx.glow('#ffab52'), taper: fx.glow('#ffc068'), fire: fx.glow('#ff8438'),
    flies: file.fireflies.map(() => fx.glow(N.fireflies.color)),
  };
  const flameSize = flame.scale.clone();
  // his feet, for the dust: each one's height over his root, the range it has lately moved through, and whether it
  // was coming down
  const feet = ['toes.l', 'toes.r'].map((n) => ({ bone: named(n), h: NaN, low: 0, high: 0, falling: false, since: 1 }));
  const went = { x: NaN, y: 0, z: 0, now: NaN, lit: false, lantern: false }; // where he was a frame ago, how far into his take, and what burned
  const way = new THREE.Vector3(); // his velocity, eased: the taper's flame leans back from it
  const camp = await createCamp(built, dock, fx, lanternLamp, lampAt, stage.popped, turfAt, stage.sky.mid);
  let ignite = 0; // the lantern's flare as it takes: 1 at that moment, dying away
  let skipNow = false; // the look is easing to where a skip has put it: what the weather leaves comes in its own time
  let quiet = true; // the look has just been set, not reached: nothing catches, nothing goes out
  const LINE = file.weather.line, BLACK = new THREE.Color(0);
  const ROPE = (() => {
    const most = LINE.points + 8;
    const color = new THREE.Color(0.62, 0.4, 0.19), m = new THREE.MeshStandardMaterial({ color, roughness: 0.85, flatShading: true });
    weather(Object.assign(m, { name: 'facet' }), 'goblin');
    const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.024, 0.024, 1, 5, 1).translate(0, 0.5, 0), m, most);
    mesh.castShadow = true;
    mesh.frustumCulled = false;
    mesh.count = 0;
    root.add(mesh);
    return { mesh, m, color, pts: Array.from({ length: most }, () => new THREE.Vector3()) };
  })();

  await breathe();
  // weather on everything the kit draws: the goblin and what he carries (wet only), the skeletons (wet only), the
  // weather cloud (greys), then the island and all else on it (land; their clouds grey). In that order, since the
  // island's own pass would take them all for land
  weatherAll(goblin, 'goblin');
  weatherAll(taper, 'goblin');
  weatherAll(camp.movers, 'goblin');
  for (const m of monsters) weatherAll(m.holder, 'goblin');
  weatherAll(cloud, 'storm');
  weatherAll(root, null);

  // ---------------------------------------------------------------------------------------------------------------
  // the frame: the goblin's from his source, then the light, the weather and the encounter each from theirs

  const gScroll = new Float32Array(NG), gTake = new Float32Array(NG), gTarget = new Float32Array(NG);
  const gShown = new Float32Array(NG), gFrom = new Float32Array(NG), gHeld = new Float32Array(NG);
  const l = new Float32Array(L.size), w = new Float32Array(W.size), e = new Float32Array(E.size);
  const lSnap = new Float32Array(L.size), wSnap = new Float32Array(W.size), eSnap = new Float32Array(E.size);
  const tmpL = new Float32Array(L.size), tmpW = new Float32Array(W.size), tmpE = new Float32Array(E.size);

  /** the goblin as dock.ts left him (below u 2): read back off his node and the dock's clips */
  const dockPose = (out: Float32Array) => {
    out.fill(0);
    out[G.x] = goblin.position.x;
    out[G.y] = -goblin.position.z;
    out[G.z] = goblin.position.y;
    out[G.yaw] = goblin.rotation.y / DEG;
    acts.forEach((a, i) => {
      // only the dock's own clips and his idle are its; the rest are out, whatever the chips last left them at
      out[G.clips + i * 2] = docks.has(a) ? a.getEffectiveWeight() : 0;
      out[G.clips + i * 2 + 1] = i === idleAt ? 0 : a.time;
    });
  };
  const WALK = names.indexOf('walk'), SCURRY = names.indexOf('scurry');
  const scrollPose = (gu: number, out: Float32Array) => {
    if (gu < U0) return dockPose(out);
    scroll.g.read(fOf(gu), out);
    // a walk keyed along the scroll is scurried, over the same ground (WALKS)
    if (WALK >= 0 && SCURRY >= 0 && out[G.clips + WALK * 2] > 0) {
      const w = out[G.clips + WALK * 2], s = out[G.clips + SCURRY * 2];
      if (w >= s) out[G.clips + SCURRY * 2 + 1] = out[G.clips + WALK * 2 + 1] * WALKS.stride;
      out[G.clips + SCURRY * 2] = s + w;
      out[G.clips + WALK * 2] = 0;
    }
  };
  const takeAt = (name: string, p: number) => {
    const t = takes.get(name)!;
    return { t, f: Math.min(Math.max(p, 0), 1) * t.last };
  };
  /** how far into a take a click takes it up: past its walk to where the work is */
  const leadOf = (name: string) => {
    const { take, last } = takes.get(name)!;
    const walk = take.walking ?? take.to_sack ?? 0;
    return walk > 0 ? Math.min(1, ((walk + LEAD) * take.rate) / last) : 0;
  };
  /** a toggle's resting look once a take of it has ended: that take's last frame */
  const endOf = (name: string, which: 'l' | 'w' | 'e', out: Float32Array) => {
    const t = takes.get(name)!;
    t.r[which]?.read(t.last, out);
  };

  /** blend two goblin frames: places and weights mix, a clip's time is the one that weighs more, the taper goes with
   *  whichever is nearer */
  const blend = (a: Float32Array, b: Float32Array, k: number, out: Float32Array) => {
    for (const i of [G.x, G.y, G.z, G.brim, G.up, G.into]) out[i] = lerp(a[i], b[i], k);
    out[G.yaw] = a[G.yaw] + wrapDeg(b[G.yaw] - a[G.yaw]) * k;
    out[G.socket] = k < 0.5 ? a[G.socket] : b[G.socket];
    out[G.lit] = k < 0.5 ? a[G.lit] : b[G.lit];
    for (let i = G.clips; i < NG; i += 2) {
      const wa = a[i] * (1 - k), wb = b[i] * k;
      out[i] = wa + wb;
      out[i + 1] = wa >= wb ? a[i + 1] : b[i + 1];
    }
  };

  // where the goblin's frame comes from. `scroll`: the scroll's tracks at the performance's place (a clicked chip's
  // segment holding him); `take`: a clicked take, `p` along it (from `from`); `held`: where the last take left him,
  // until the scroll moves; `trot`: on his way to where a take starts, or back to the scroll, from wherever he was;
  // `bound`: on his way to where a quick take starts. A quick take has `off`: how far from its start he was, and for how long it has run
  interface Off { x: number; y: number; z: number; yaw: number; head: number; to: number; far: number; t: number }
  type Mode =
    | { kind: 'scroll' }
    | { kind: 'take'; name: string; p: number; from: number; off?: Off }
    | { kind: 'bound'; next: string; off: Off }
    | { kind: 'held'; name: string; u: number }
    | { kind: 'trot'; next: string | null; x: number; y: number; yaw: number; stride: number; fade: number; arrive: number; gone?: number };
  let mode: Mode = { kind: 'scroll' };
  let lastGu = NaN, wasHeld = false;
  let source = ''; // which frame the goblin is on, so the line knows whether his hands are where it thinks
  // the story as it is played (act.ts): where the performance is, whether it is being played (not scrubbed) and
  // acted (not skipped over), and the looks a skip eases from
  let pAt = U0, told = false, acting = false, bounding = false;
  const lWas = new Float32Array(L.size), wWas = new Float32Array(W.size), eWas = new Float32Array(E.size);
  const look: ChipsLook = { up: 0, into: 0, night: 0, lantern: 0, rain: 0, snow: 0, grey: 0, hush: 0 };

  /** the scroll's u for him: a clicked chip's own segment holds him where its last take leaves him */
  const holdOf = (chip: Chip) => {
    if (chip === 'light') return takes.get(state.light.night > 0.5 ? 'light_on' : 'light_off')!.take.u!.at(-1)!;
    if (chip === 'weather') {
      const k = state.weather.kind;
      return takes.get(k === 'rain' ? 'rain_on' : k === 'snow' ? 'snow_on' : 'clear')!.take.u!.at(-1)!;
    }
    return state.encounters.show > 0.5 ? takes.get('monsters_on')!.take.u!.at(-1)! : SEGMENT.encounters[0];
  };
  const goblinU = (u: number) => {
    for (const chip of ['light', 'weather', 'encounters'] as const) {
      const [a, b] = SEGMENT[chip];
      if (state[chip].clicked && u > a && u < b) return holdOf(chip);
    }
    return u;
  };

  const weatherTake = (kind: Weather) => (kind === 'rain' ? 'rain_on' : kind === 'snow' ? 'snow_on' : 'clear');
  const shown = () => (e[E.mon + 7] > 0.5);

  /** a take has ended: what it did now belongs to the visitor, and sticks (it was saved at the click: state.ts) */
  const finish = (name: string) => {
    const chip = CHIP_OF[name];
    const t = takes.get(name)!;
    if (chip === 'light') {
      t.r.l!.read(t.last, tmpL);
      state.light.night = tmpL[L.night] > 0.5 ? 1 : 0;
      saved.night = state.light.night;
    } else if (chip === 'weather') {
      t.r.w!.read(t.last, tmpW);
      const kind: Weather = tmpW[W.rain] > 0.5 ? 'rain' : tmpW[W.snow] > 0.5 ? 'snow' : 'clear';
      Object.assign(state.weather, { kind, rain: tmpW[W.rain], snow: tmpW[W.snow], cloud: kind === 'clear' ? 0 : 1 });
      if (kind !== 'clear') state.weather.lastWet = kind;
      saved.weather = kind;
    } else {
      t.r.e!.read(t.last, tmpE);
      state.encounters.show = tmpE[E.mon + 7] > 0.5 ? 1 : 0;
    }
    actions.running = null;
    settled(chip);
  };

  /** the toggle a take belongs to becomes the visitor's, seeded with what is on screen */
  const claim = (name: string) => {
    const chip = CHIP_OF[name];
    if (chip === 'light') Object.assign(state.light, { clicked: true, night: l[L.night] });
    else if (chip === 'weather') {
      const kind = effective().weather;
      Object.assign(state.weather, { clicked: true, kind, rain: w[W.rain], snow: w[W.snow], cloud: kind === 'clear' ? 0 : 1 });
    } else state.encounters.clicked = true;
  };

  /** how far he is, as he is shown, from a quick take's first sample; `head`: the turn that faces him to (x, y);
   *  `to`: the whole turns he ends on, by the shorter way round. Where there is little in it he springs round by the camera's
   *  side, or he would sweep his taper through the lantern, and bounds round by the other, his hands away from the fire */
  const offOf = (name: string, x: number, y: number, springs: boolean): Off => {
    takes.get(name)!.r.g.read(0, gTarget);
    const [dx, dy] = [gShown[G.x] - gTarget[G.x], gShown[G.y] - gTarget[G.y]], far = Math.hypot(dx, dy);
    const yaw = wrapDeg(gShown[G.yaw] - gTarget[G.yaw]);
    // (yaw 0 faces -Y, island axes)
    const head = far > SPRING.near ? wrapDeg(Math.atan2(x - gShown[G.x], gShown[G.y] - y) / DEG - gShown[G.yaw]) : 0;
    const to = Math.round((yaw + head + (springs ? -20 : 20)) / 360) * 360;
    return { x: dx, y: dy, z: gShown[G.z] - gTarget[G.z], yaw, head, to, far, t: 0 };
  };
  /** what is left of that: he turns to where he is going while he gathers himself (`ready`, 0 to 1), and is there, turned as
   *  the take has him, as he has `flown`; bowed aside by `bow`, `late`, and `high` metres up on the way */
  const bring = (o: Off, ready: number, flown: number, [bx, by]: [number, number], late: number, high: number, out: Float32Array) => {
    const aside = Math.sin(Math.PI * flown ** late) * o.far;
    out[G.x] += o.x * (1 - flown) + bx * aside;
    out[G.y] += o.y * (1 - flown) + by * aside;
    out[G.z] += o.z * (1 - flown) + high * 4 * flown * (1 - flown);
    out[G.yaw] += lerp(o.yaw + o.head * smooth(ready), o.to, smooth(flown / 0.9));
  };
  /** the quick take `name`, from wherever he is */
  const quick = (name: string) => {
    const { take, last } = takes.get(name)!, air = take.cues?.air as number[] | undefined;
    // the arm he springs for, or the spot he bounds to
    const i = air ? Math.round(air[1] * take.rate) : 0, off = offOf(name, take.goblin.x[Math.min(i, last)], take.goblin.y[Math.min(i, last)], !!air);
    gFrom.set(gShown);
    mode = !air && leapAct && off.far > SPRING.near ? { kind: 'bound', next: name, off } : { kind: 'take', name, p: 0, from: 0, off };
  };

  let reducedNow = false;
  const begin = (kind: ActionKind) => {
    const name = takeOf(kind);
    claim(name);
    actions.running = kind;
    lSnap.set(l);
    wSnap.set(w);
    eSnap.set(e);
    if (reducedNow) {
      // reduced motion: no trot and no take, the island is simply in its new look, he where the take leaves him
      finish(name);
      mode = { kind: 'held', name, u: NaN };
      return;
    }
    // clicked while the story has him at this very errand: it is the visitor's from where he is in it
    const t = takes.get(name)!, us = t.take.u;
    if (told && mode.kind === 'scroll' && us && pAt > us[0] + 1e-3 && pAt < us[t.last] - 1e-3) {
      let k = 0;
      while (k < t.last && us[k] < pAt) k++;
      mode = { kind: 'take', name, p: k / t.last, from: k / t.last };
      return;
    }
    if (isQuick(name)) return quick(name);
    mode = { kind: 'trot', next: name, x: gShown[G.x], y: gShown[G.y], yaw: gShown[G.yaw], stride: 0, fade: 0, arrive: -1 };
    gFrom.set(gShown);
  };

  const effective = (): Effective => ({
    night: l[L.night],
    weather: w[W.rain] > 0.5 ? 'rain' : w[W.snow] > 0.5 ? 'snow' : 'clear',
    shown: shown(),
  });

  // ---- what his work gives off, hung on where along the story it is done (fx.ts Cues). A take that a click plays runs
  // over the same places, so it has the same
  const cv = new THREE.Vector3(), hv = new THREE.Vector3();
  const S = file.scroll, DC = dock.clips;
  /** u where the `n`th time a clip gets to `t` seconds, from u `from` */
  const uAt = (name: string, t: number, from: number) => U0 + reaches(S.clips[name], t, Math.round((from - U0) * perU)) / perU;
  const dockAt = (name: string, t: number, from = 0) => reaches(DC[name], t, Math.round(from * perU)) / perU;
  const here = (y = 0.01) => cv.copy(goblin.position).setY(goblin.position.y + y);
  const hands = () => {
    if (!handR || !handL) return here(0.6);
    root.worldToLocal(handR.getWorldPosition(cv));
    return cv.lerp(root.worldToLocal(handL.getWorldPosition(hv)), 0.5);
  };
  const feetDust = (n: number, size: number) => () => fx.dust(here(), n, size, 0, 0);
  const clap = () => fx.dust(hands(), 5, 0.035, 0, 0);
  const mist = (n: number, size = 14) => () => fx.wisp(cv.copy(cloud.position).setY(cloud.position.y + 0.15), n, false, size);
  const sackDust = (n: number, size: number) => () => sack && fx.dust(cv.copy(sack.position).setY(sack.position.y + 0.02), n, size, 0, 0);
  const cues = new Cues([
    // the rope: he takes hold, digs his heels in at each pull, ties it off
    [dockAt('take_rope', 0.9), () => { feetDust(3, 0.045)(); camp.heave(0.5); }],
    ...[0.25, 1.25, 2.25, 3.25, 4.25, 5.25, 6.25, 7.25].map((t): [number, () => void] => [dockAt('haul_rope', t), () => { feetDust(4, 0.055)(); camp.heave(1); }]),
    [dockAt('tie_off', 1.3, 1.5), () => { fx.dust(hands(), 4, 0.03, 0, 0); camp.tied(); }],
    ...[0.35, 0.7].map((t): [number, () => void] => [dockAt('dust_hands', t, 1.6), clap]),
    // the cloud: the noose lands on it, it is hauled down, he claps the dust off and calls the rain
    [uAt('throw_rope', 25 / 24, 4.2), feetDust(4, 0.05)],
    [uAt('throw_rope', 30 / 24, 4.2), mist(8)],
    ...[0.25, 0.75, 1.25].flatMap((t): [number, () => void][] => [[uAt('haul_cloud', t, 4.3), feetDust(4, 0.055)], [uAt('haul_cloud', t + 0.1, 4.3), mist(3)]]),
    ...[0.35, 0.7].map((t): [number, () => void] => [uAt('dust_hands', t, 4.75), clap]),
    [4.985, mist(9, 18)],
    // shaken out of it, the snow; the flake he catches; and off it goes
    ...[22, 34, 46].flatMap((f): [number, () => void][] => [[uAt('shake_cloud', f / 24, 5.25), mist(7)], [uAt('shake_cloud', f / 24 + 0.03, 5.25), () => fx.splash(cv.copy(cloud.position), 5, true)]]),
    [uAt('catch_flake', 18 / 24, 5.5), () => fx.splash(hands(), 4, true)],
    [uAt('shoo', 7 / 24, 5.65), mist(5)],
    [uAt('shoo', 0.9, 5.65), mist(9, 18)],
    // the sack: taken up, dragged, shaken, flung away, down
    [uAt('pick_up', 1, 6.3), sackDust(5, 0.07)],
    ...[0.25, 0.65, 1, 1.4, 1.75, 2.15, 2.5].map((t): [number, () => void] => [uAt('drag_sack', t, 6.4), sackDust(3, 0.08)]),
    ...[26, 34, 42].map((f): [number, () => void] => [uAt('tip_sack', f / 24, 6.8), () => sack && fx.dust(cv.copy(sack.position), 3, 0.06, 0, 0)]),
    [uAt('tip_sack', 46 / 24, 6.8), feetDust(6, 0.07)],
    [uAt('tip_sack', 60 / 24, 6.8), feetDust(5, 0.06)],
    [7.13, () => { sackDust(14, 0.13)(); camp.jolt(0.6); }],
    // each skeleton: out in a burst, down with a thump, its eyes lighting as it stands
    ...(S.monsters ?? []).flatMap((m, i): [number, () => void][] => {
      const out = m.size.findIndex((x) => x > 1e-3), at = (o: number) => () => cv.copy(monsters[i].holder.position).setY(monsters[i].holder.position.y + o);
      let down = out;
      while (down < m.z.length - 1 && !(m.z[down] < 0.12 && Math.abs(m.z[down + 1] - m.z[down]) < 0.01)) down++;
      const eyes = m.sockets.findIndex((x) => x > 0.3), low = at(0.01);
      // (at the skull, wherever the rise has it: the three are not of one height)
      const skull = monsters[i].holder.getObjectByName('jaw'), high = () => (skull ? root.worldToLocal(skull.getWorldPosition(cv)) : at(0.75)());
      return [
        [U0 + out / perU, () => { fx.dust(at(0)(), 9, 0.08, 0, 0); fx.sparks(cv, 5, 1.3); }],
        [U0 + down / perU, () => { fx.dust(low(), 9, 0.09, 0, 0); camp.jolt(0.8); }],
        [U0 + eyes / perU, () => fx.flash(high(), file.night.sockets ? new THREE.Color(...N.sockets.color) : '#9fd8ff', 1.1, 0.7, 0.8)],
      ];
    }),
    // lined up: the prod, the one that is prodded, his two hops back
    [uAt('nudge', 14 / 24, 7.5), () => fx.dust(cv.copy(monsters[0].holder.position), 6, 0.055, 0, 0)],
    ...[24, 38].map((f): [number, () => void] => [uAt('nudge', f / 24, 7.5), feetDust(4, 0.05)]),
    ...[0.35, 0.7].map((t): [number, () => void] => [uAt('dust_hands', t, 7.7), clap]),
  ]);
  // packed away: he claps, and each folds up in a puff
  const PACK = file.takes.monsters_off, folds = (PACK?.cues?.folds ?? []) as number[], claps = (PACK?.cues?.claps ?? []) as number[];
  const packing = new Cues([
    ...claps.map((t): [number, () => void] => [t * PACK.rate, clap]),
    ...folds.map((t, i): [number, () => void] => [t * PACK.rate, () => monsters[i] && fx.dust(cv.copy(monsters[i].holder.position), 9, 0.09, 0, 0)]),
  ]);
  let playedLast = false, drops = 0;

  // ---- what he does of himself (alive.ts), and with his time while the story waits
  const him = createAlive('goblin', 'goblin', goblin, rigClips), pastimes = createPastimes(rigClips);
  const wOf = (...of: string[]) => of.reduce((sum, n) => sum + (names.includes(n) ? acts[names.indexOf(n)].getEffectiveWeight() : 0), 0);
  const lip = new THREE.Vector3(dock.lip[0], 0, dock.lip[1]), toFire = new THREE.Vector3();
  let seen: Seen | null = null;
  let pWas = NaN, waits = false, stands = false, pastime = pastimes.at(0, false, '', () => false);
  const keyOf = () => `${Math.round(pAt * 2)}|${mode.kind}|${look.night > 0.5}|${look.rain > 0.5}|${look.snow > 0.5}|${shown()}`;
  /** what he is about, the first of all; `cam` is whoever is watching */
  const sights = (cam: THREE.Camera): Spot[] => {
    const name = mode.kind === 'take' || mode.kind === 'held' ? mode.name : mode.kind === 'scroll' ? null : mode.next;
    const chip = name ? CHIP_OF[name] : pAt > 2.28 && pAt <= 3.93 ? 'light' : pAt > 3.93 && pAt < 5.8 ? 'weather' : pAt > 5.97 ? 'encounters' : null;
    if (chip === 'light') return [lampAt, cam, fireAt];
    if (chip === 'weather') return cloud.visible ? [cloud, cam] : [cam, fireAt];
    if (chip === 'encounters') return shown() ? [...monsters.map((m) => m.alive.head), cam] : sack ? [sack, cam] : [cam];
    return pAt > 0.05 && pAt < 1.9 ? [lip, cam] : [cam, fireAt, lampAt];
  };
  // the turf round his spot under the cloud, where the drops are seen to land
  const wetGround = Array.from({ length: 48 }, (_, i) => {
    const r = 0.5 + 2 * Math.sqrt(hash(i, 11)), a = hash(i, 12) * Math.PI * 2, x = 2 + r * Math.cos(a), y = -0.4 + r * Math.sin(a);
    return kit(x, y, turfAt(x, y) + 0.01, new THREE.Vector3());
  });

  const v = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion();
  const vR = new THREE.Vector3(), vL = new THREE.Vector3(), vA = new THREE.Vector3();
  const flameQ = new THREE.Quaternion();
  const mt = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0);
  const col = new THREE.Color();
  let gu = U0;

  return {
    at(u, dt, reduced, play) {
      reducedNow = reduced;
      idleClock += reduced ? 0 : dt;
      him.undo();
      if (play?.jumped) {
        idleClock = 0;
        him.reset();
      }
      if (play?.jumped || reduced) pastimes.reset();
      monsters.forEach((m, i) => {
        m.alive.undo();
        if (play?.jumped) {
          m.idle = 0;
          m.alive.reset();
        } else if (!reduced && (play ? play.p : u) <= U1) m.idle += dt * lerp(0.75, 1.2, own(`skeleton ${i}`));
      });

      // ---- where the performance is (act.ts): in the story its own playhead, else the scroll's u. A skip puts it
      // somewhere at once: the looks ease there from what is on screen, and nothing is thrown off on the way
      const p = play ? play.p : u;
      told = !!play && actions.story && !reduced;
      const skipping = told && play!.eased < 1;
      if (told && play!.skipped) {
        lWas.set(l);
        wWas.set(w);
        eWas.set(e);
      }
      if (told && (play!.jumped || play!.skipped)) quiet = true;
      skipNow = told && play!.skipped && !play!.jumped;
      bounding = told && play!.bounding;
      acting = told && !skipping && !play!.jumped;
      pAt = p;

      // ---- clicks: the chip rail's queue (state.ts) is the island's while it is on screen
      if ((mode.kind === 'scroll' || mode.kind === 'held') && actions.queue.length) begin(actions.queue.shift()!);

      // ---- the goblin
      gu = goblinU(p);
      scrollPose(gu, gScroll);
      const held = gu !== p;
      if (mode.kind === 'scroll') {
        // a held segment's edge moves his u at a jump: he trots across rather than leap (the scroll itself, however
        // fast, he simply follows)
        const edge = held || wasHeld;
        if (!reduced && edge && Number.isFinite(lastGu) && Math.abs(gu - lastGu) > 0.05 && Math.hypot(gScroll[G.x] - gShown[G.x], gScroll[G.y] - gShown[G.y]) > 0.15) {
          mode = { kind: 'trot', next: null, x: gShown[G.x], y: gShown[G.y], yaw: gShown[G.yaw], stride: 0, fade: 0, arrive: -1 };
          gFrom.set(gShown);
        } else {
          gShown.set(gScroll);
          source = `u${gu.toFixed(3)}`;
        }
      }
      if (mode.kind === 'held') {
        // until the scroll moves on, he stands where the take left him; then back to the scroll
        if (!Number.isFinite(mode.u)) mode.u = u;
        if (Math.abs(u - mode.u) > 0.02) {
          mode = { kind: 'trot', next: null, x: gShown[G.x], y: gShown[G.y], yaw: gShown[G.yaw], stride: 0, fade: 0, arrive: -1 };
          gFrom.set(gShown);
          if (reduced) mode = { kind: 'scroll' };
        } else {
          const { t, f } = takeAt(mode.name, 1);
          t.r.g.read(f, gShown);
          const end = t.take.u?.at(-1);
          source = end !== undefined ? `u${end.toFixed(3)}` : `end:${mode.name}`;
        }
      }
      if (mode.kind === 'trot') {
        const m = mode;
        const target = gTarget;
        const tdt = dt;
        if (m.next) {
          const { t, f } = takeAt(m.next, leadOf(m.next));
          t.r.g.read(f, target);
        } else target.set(gScroll);
        const dx = target[G.x] - m.x, dy = target[G.y] - m.y, d = Math.hypot(dx, dy);
        if (m.arrive < 0) {
          if (d > 0.03) {
            // a goblin facing yaw 0 faces -Y (island axes): he turns to where he is going as he goes
            const heading = Math.atan2(dx, -dy) / DEG;
            m.yaw += Math.sign(wrapDeg(heading - m.yaw)) * Math.min(Math.abs(wrapDeg(heading - m.yaw)), (TROT.turn / DEG) * tdt);
            const step = Math.min(d, TROT.speed * tdt * Math.max(0.25, Math.cos(wrapDeg(heading - m.yaw) * DEG)));
            m.x += (dx / d) * step;
            m.y += (dy / d) * step;
            m.stride += step;
            m.gone = (m.gone ?? 0) + step;
          } else m.arrive = 0;
        }
        m.fade = Math.min(1, m.fade + tdt / TROT.fade);
        // scurrying: what he was doing fades as the scurry comes in (over whatever scurry he was already at)
        const trot = gTake;
        trot.set(gFrom);
        for (let i = G.clips; i < NG; i += 2) trot[i] = gFrom[i] * (1 - smooth(m.fade));
        if (SCURRY >= 0) {
          trot[G.clips + SCURRY * 2] += smooth(m.fade);
          trot[G.clips + SCURRY * 2 + 1] = m.stride / TROT.clip;
        }
        trot[G.x] = m.x;
        trot[G.y] = m.y;
        trot[G.z] = lerp(target[G.z], gFrom[G.z], Math.min(1, d / 0.5)); // his footing comes to the target's as he nears
        trot[G.yaw] = m.yaw;
        if (m.arrive >= 0) {
          // already on his mark when sent, he has not scurried: he only settles into the pose that waits there
          const stood = !m.gone;
          m.arrive = Math.min(1, m.arrive + tdt / (stood ? TROT.stand : TROT.settle));
          blend(stood ? gFrom : trot, target, smooth(m.arrive), gShown);
          if (m.arrive >= 1) mode = m.next ? { kind: 'take', name: m.next, p: leadOf(m.next), from: leadOf(m.next) } : { kind: 'scroll' };
        } else gShown.set(trot);
        source = 'trot';
      }
      if (mode.kind === 'bound') {
        const o = mode.off, { off, on } = leapAct!, s = (o.t += dt), crouch = off / SPRING.pace;
        const flown = Math.min(1, Math.max(0, (s - crouch) / SPRING.air)), landed = Math.max(0, s - crouch - SPRING.air);
        const [bx, by] = takes.get('light_on_quick')!.take.bow!;
        takes.get(mode.next)!.r.g.read(0, gShown);
        for (let i = G.clips; i < NG; i += 2) gShown[i] = 0;
        gShown[G.clips + leapAt * 2] = 1;
        gShown[G.clips + leapAt * 2 + 1] = Math.min(s * SPRING.pace, off) + flown * (on - off) + landed * SPRING.pace;
        bring(o, s / crouch, flown, [bx / 2, by / 2], SPRING.late[1], SPRING.lift + SPRING.over[1] * o.far, gShown);
        blend(gFrom, gShown, smooth(s / Math.min(crouch, SPRING.fade)), gShown);
        source = 'trot';
        if (landed >= SPRING.land) quick(mode.next);
      }
      let taking: { name: string; f: number; from: number; t: Playing } | null = null;
      if (mode.kind === 'take') {
        const { t } = takeAt(mode.name, mode.p);
        mode.p = further(t, mode.p, dt);
        const f = mode.p * t.last;
        source = `take:${mode.name}`;
        t.r.g.read(f, gShown);
        if (mode.off) {
          const air = (t.take.cues?.air as number[]) ?? [0, SPRING.fade], now = mode.p * t.take.seconds;
          bring(mode.off, now / (air[0] || 1), Math.min(1, Math.max(0, (now - air[0]) / (air[1] - air[0]))), t.take.bow ?? [0, 0], SPRING.late[0], SPRING.over[0] * mode.off.far, gShown);
          mode.off.t += dt;
          if (mode.off.t < SPRING.fade) blend(gFrom, gShown, smooth(mode.off.t / SPRING.fade), gShown);
        }
        taking = { name: mode.name, f, from: mode.from * t.last, t };
        if (mode.p >= 1) {
          finish(mode.name);
          mode = { kind: 'held', name: mode.name, u };
        }
      }
      lastGu = gu;
      wasHeld = held;

      // ---- the light, the weather and the encounter: from a take of their own chip while it runs (blending in from
      // what was on screen over its first moments; held as it was while he trots to it), else from the visitor's
      // choice once clicked in this visit, else from the scroll at u, eased from the saved look over its first stretch
      const su = fOf(p);
      const fromTake = (which: 'l' | 'w' | 'e', out: Float32Array, snap: Float32Array, tmp: Float32Array) => {
        if (!taking?.t.r[which] || CHIP_OF[taking.name] !== LOOK_OF[which]) return false;
        taking.t.r[which]!.read(taking.f, out);
        taking.t.r[which]!.read(taking.from, tmp);
        const k = 1 - smooth((taking.f - taking.from) / (taking.t.last - taking.from || 1) / 0.15);
        if (k > 0) for (let i = 0; i < out.length; i++) out[i] += (snap[i] - tmp[i]) * k;
        return true;
      };
      const pending = (mode.kind === 'trot' || mode.kind === 'bound') && mode.next ? CHIP_OF[mode.next] : null;
      const back = 1 - smooth(u / SAVED_U);
      const toSaved = (which: 'l' | 'w', name: string, out: Float32Array, tmp: Float32Array) => {
        if (back <= 0) return;
        endOf(name, which, tmp);
        for (let i = 0; i < out.length; i++) out[i] = lerp(out[i], tmp[i], back);
      };
      // a skip (act.ts): the story's own looks ease from what was on screen to where it has put them
      const ek = skipping ? smooth(play!.eased) : 1;
      if (!fromTake('l', l, lSnap, tmpL)) {
        if (pending === 'light') l.set(lSnap);
        else if (state.light.clicked) l.fill(state.light.night);
        else {
          scroll.l!.read(su, l);
          toSaved('l', saved.night > 0.5 ? 'light_on' : 'light_off', l, tmpL);
          if (ek < 1) for (let i = 0; i < l.length; i++) l[i] = lerp(lWas[i], l[i], ek);
        }
      }
      let wFrom = `u${(Math.min(Math.max(p, U0), U1)).toFixed(3)}`;
      if (fromTake('w', w, wSnap, tmpW)) wFrom = source;
      else if (pending === 'weather') w.set(wSnap);
      else if (state.weather.clicked) {
        const name = weatherTake(state.weather.kind);
        endOf(name, 'w', w);
        wFrom = `u${takes.get(name)!.take.u!.at(-1)!.toFixed(3)}`;
      } else {
        scroll.w!.read(su, w);
        toSaved('w', weatherTake(saved.weather), w, tmpW);
        // (the cloud, its grey and what falls ease; the line is at once as it is there)
        if (ek < 1) for (let i = 0; i <= W.hush; i++) w[i] = lerp(wWas[i], w[i], ek);
      }
      if (!fromTake('e', e, eSnap, tmpE)) {
        if (pending === 'encounters') e.set(eSnap);
        else if (state.encounters.clicked) endOf(state.encounters.show > 0.5 ? 'monsters_on' : 'monsters_off', 'e', e);
        else {
          scroll.e!.read(su, e);
          if (ek < 1) {
            // the sack slides over; a skeleton that is to stand there grows where it will stand, one that is to
            // be gone shrinks where it stood
            for (let i = E.sack; i < E.mon; i++) e[i] = lerp(eWas[i], e[i], ek);
            for (let m = 0; m < monsters.length; m++) {
              const o = E.mon + m * MON, size = lerp(eWas[o + 7], e[o + 7], ek);
              if (e[o + 7] < eWas[o + 7]) e.set(eWas.subarray(o, o + MON), o);
              else if (eWas[o + 7] > 0.5) {
                // there before and after: it hops over
                const d = Math.hypot(e[o] - eWas[o], e[o + 1] - eWas[o + 1]);
                for (let i = o; i < o + 7; i++) e[i] = lerp(eWas[i], e[i], ek);
                e[o + 2] += Math.min(0.3, 0.5 * d) * 4 * ek * (1 - ek);
              }
              e[o + 7] = size;
            }
          }
        }
      }
      // his hands hold the line only if he is on the frame the weather is on; else it hangs from the cloud
      if (wFrom !== source) w[W.held] = 0;

      // ---- set him: place, turn, clips
      goblin.position.set(gShown[G.x], gShown[G.z], -gShown[G.y]);
      goblin.rotation.y = gShown[G.yaw] * DEG;
      // (the story waits, or the homepage does, and there is nothing in his hands: one of his pastimes)
      toFire.subVectors(fireAt, goblin.position);
      const byFire = Math.hypot(toFire.x, toFire.z) < 1.7 && Math.abs(wrapDeg(Math.atan2(toFire.x, toFire.z) / DEG - gShown[G.yaw])) < 40;
      stands = p === pWas && !bounding && (mode.kind === 'scroll' || mode.kind === 'held');
      waits = !reduced && stands && p <= U1 && gShown[G.lit] < 0.5
        && w[W.held] < 0.01 && !(p > 0.03 && p < 1.9) && stage.popped(goblin.position.x, goblin.position.z) > 0.99;
      pWas = p;
      pastime = pastimes.at(reduced ? 0 : dt, waits, keyOf(), (n) => n !== 'warm_hands' || byFire);
      acts.forEach((a, i) => {
        const his = names[i] === pastime.name;
        const wt = gShown[G.clips + i * 2] * (1 - pastime.w) + (his ? pastime.w : 0), t = his ? pastime.t : gShown[G.clips + i * 2 + 1], long = a.getClip().duration;
        a.setEffectiveWeight(wt);
        if (i === idleAt) a.time = ((told ? idleFrom : (idleFrom = t)) + idleClock) % long;
        else a.time = loops.has(names[i]) ? ((t % long) + long) % long : Math.min(Math.max(t, 0), long - 1e-4);
      });
      // the taper on its socket
      if (told && play!.skipped) inHand.was = [inHand.socket, inHand.lit];
      const swap = skipping && (inHand.was[0] !== Math.round(gShown[G.socket]) || inHand.was[1] !== Math.round(gShown[G.lit]));
      [inHand.socket, inHand.lit] = swap && play!.eased < 0.5 ? inHand.was : [Math.round(gShown[G.socket]), Math.round(gShown[G.lit])];
      const s = inHand.socket;
      if (s !== socketAt && sockets[s]) {
        socketAt = s;
        sockets[s].add(taper);
        // at its true size in the kit, whatever the rig's own scale (goblin_lp: 1 / 0.5021); he stands at 1 in it
        sockets[s].updateWorldMatrix(true, false);
        sockets[s].getWorldScale(sv);
        goblin.getWorldScale(rv);
        inHand.full = rv.x / sv.x;
      }
      taper.scale.setScalar(inHand.full * (swap ? Math.max(0.02, smooth(Math.abs(2 * play!.eased - 1))) : 1));
      const lit = inHand.lit > 0.5;
      for (const p of flameParts) p.visible = lit;
      if (taperLamp) taperLamp.intensity = lit ? taperLampFull : 0;
      for (const c of coil) c.visible = w[W.coil] >= 0.5;

      // ---- the weather cloud, the sack, the monsters
      kit(w[W.x], w[W.y], w[W.z], cloud.position);
      const cs = file.weather.look.cloud.scale;
      // (it comes out of its drawing as the paint gets to it, as the island's pieces do)
      const come = stage.popped(cloud.position.x, cloud.position.z);
      cloud.scale.set(cs * w[W.sx], cs * w[W.sz], cs * w[W.sx]).multiplyScalar(lerp(0.7, 1, come));
      cloud.visible = w[W.x] < 8 && come > 0; // it waits off past the frame
      const snow = Math.min(1, Math.max(0, w[W.snow]));
      if (sack) {
        kit(e[E.sack], e[E.sack + 1], e[E.sack + 2], sack.position);
        sack.quaternion.set(e[E.sack + 4], e[E.sack + 6], -e[E.sack + 5], e[E.sack + 3]).normalize();
        sack.visible = stage.popped(sack.position.x, sack.position.z) > 0.5;
      }
      monsters.forEach((m, i) => {
        const o = E.mon + i * MON;
        const size = e[o + 7];
        if (m.eyes) m.eyes.emissiveIntensity = (N.sockets.strength * l[L.night] + 4 * e[o + 8]) * GLOW;
        m.holder.visible = size > 1e-3;
        if (!m.holder.visible) return;
        kit(e[o], e[o + 1], e[o + 2], m.holder.position);
        m.holder.quaternion.set(e[o + 4], e[o + 6], -e[o + 5], e[o + 3]).normalize();
        m.holder.scale.setScalar(size);
        m.acts.forEach((a, j) => {
          if (!a) return;
          const wt = e[o + 9 + j * 2], t = e[o + 10 + j * 2] + (MON_CLIPS[j] === 'idle' ? m.idle : 0), long = a.getClip().duration;
          a.setEffectiveWeight(wt);
          a.time = skelLoops.has(MON_CLIPS[j]) ? ((t % long) + long) % long : Math.min(Math.max(t, 0), long - 1e-4);
        });
      });

      look.up = gShown[G.up];
      look.into = gShown[G.into];
      look.night = Math.min(1, Math.max(0, l[L.night]));
      look.lantern = Math.min(1, Math.max(0, l[L.lantern]));
      look.rain = Math.min(1, Math.max(0, w[W.rain]));
      look.snow = snow;
      look.grey = Math.min(1, Math.max(0, w[W.grey]));
      look.hush = Math.min(1, Math.max(0, w[W.hush]));
      return look;
    },

    after(dt, on, cam, real = dt) {
      const k = look.night, rainK = look.rain, snowK = look.snow;
      // while the island is a drawing: how far the paint has brought in what stands where each of these is
      const at = { cloud: stage.popped(cloud.position.x, cloud.position.z), lantern: stage.popped(lampAt.x, lampAt.z), fire: stage.popped(fireAt.x, fireAt.z) };

      // ---- how he is moving, in the kit: for the lean of the taper's flame (eased, so it trails him) and the dust
      const gp = goblin.position, time = LIFE.uTime.value;
      const still = quiet || real <= 0 || !Number.isFinite(went.x);
      const vx = still ? 0 : (gp.x - went.x) / real, vy = still ? 0 : (gp.y - went.y) / real, vz = still ? 0 : (gp.z - went.z) / real;
      const trail = still ? 1 : 1 - Math.exp(-real / 0.12);
      way.x += (vx - way.x) * trail;
      way.z += (vz - way.z) * trail;

      // ---- his brim, over what his clips have it do
      if (brim) {
        // (in the story it follows at no more than BRIM_RATE: a skip puts the track somewhere else at a stroke)
        const b = gShown[G.brim], most = BRIM_RATE * dt;
        brimAt = told && dt > 0 && Number.isFinite(brimAt) ? brimAt + Math.min(most, Math.max(-most, b - brimAt)) : b;
        brim.quaternion.copy(brimRest).multiply(q.setFromAxisAngle(brimAxis, BRIM_DROP * brimAt));
      }
      // ---- the taper's flame stands upright
      flame.parent!.updateWorldMatrix(true, false);
      root.getWorldQuaternion(flameQ);
      flame.parent!.getWorldQuaternion(q2);
      flame.quaternion.copy(q2.invert().multiply(flameQ));
      if (taperLamp) {
        root.worldToLocal(wick.getWorldPosition(taperLamp.position));
        if (!goblin.visible) taperLamp.intensity = 0;
      }
      // and leans back from the way he carries it, stretching as it does; it is never quite still
      const pace = Math.hypot(way.x, way.z);
      if (pace > 0.02) flame.quaternion.multiply(q.setFromAxisAngle(v.set(-way.z / pace, 0, way.x / pace), Math.min(0.75, pace * 0.5)));
      flame.scale.copy(flameSize).multiply(v.set(
        1 - 0.05 * on * Math.sin(time * 23.1),
        1 + on * (0.1 * Math.sin(time * 17.3) * Math.sin(time * 6.1) + 0.25 * Math.min(1, pace)),
        1 - 0.05 * on * Math.sin(time * 19.7),
      ));

      // ---- the line (weather_chip.py line_points), in island metres, then into the kit
      const n = LINE.points;
      let count = 0;
      if (w[W.coil] < 0.5 && handR && handL) {
        goblin.updateWorldMatrix(true, true);
        const toIsland = (o: THREE.Object3D, local: THREE.Vector3, out: THREE.Vector3) => {
          root.worldToLocal(o.localToWorld(out.copy(local)));
          return out.set(out.x, -out.z, out.y);
        };
        toIsland(handR, v.set(0, 0, 0), vR);
        toIsland(handL, v.set(0, 0.1, 0), vL);
        const cs = file.weather.look.cloud;
        vA.set(w[W.x] + cs.puff[0] * cs.scale * w[W.sx], w[W.y] + cs.puff[1] * cs.scale * w[W.sx], w[W.z]);
        const pts = ROPE.pts;
        if (w[W.reach] < 1) {
          const r = w[W.reach];
          const tip = v.copy(vR).lerp(vA, r).add(up.set(0, 0, LINE.arc * 4 * r * (1 - r)));
          if (tip.distanceTo(vR) > 0.05) for (let i = 0; i < n; i++) pts[count++].copy(vR).lerp(tip, i / (n - 1));
          else pts[count++].copy(vR);
          for (let t = 1; t <= 8; t++)
            pts[count++].copy(tip).add(up.set(Math.sin((t / 8) * Math.PI * 2) * LINE.ring, 0, -LINE.ring + Math.cos((t / 8) * Math.PI * 2) * LINE.ring));
        } else {
          const yaw = gShown[G.yaw] * DEG;
          const turf = up.set(gShown[G.x] - Math.sin(yaw) * LINE.behind, gShown[G.y] + Math.cos(yaw) * LINE.behind, gShown[G.z] + 0.03).clone();
          const [near, far] = vR.distanceTo(vA) < vL.distanceTo(vA) ? [vR, vL] : [vL, vR];
          const held = resample([vA, near, far, turf], n);
          const hang = resample([vA, vA.clone().add(up.set(w[W.sway], 0, -LINE.length))], n);
          for (let i = 0; i < n; i++) pts[count++].copy(hang[i]).lerp(held[i], w[W.held]);
        }
      }
      const rope = ROPE.mesh, drawn = at.cloud <= 0; // on the drawing the line is one stroke
      ROPE.m.color.copy(drawn ? BLACK : ROPE.color);
      ROPE.m.emissive.copy(drawn ? col.copy(PENCIL_LEAD.value).convertSRGBToLinear() : BLACK);
      rope.count = Math.max(0, count - 1);
      for (let i = 0; i < count - 1; i++) {
        const a = kit(ROPE.pts[i].x, ROPE.pts[i].y, ROPE.pts[i].z, vR), b = kit(ROPE.pts[i + 1].x, ROPE.pts[i + 1].y, ROPE.pts[i + 1].z, vL);
        const len = a.distanceTo(b);
        q.setFromUnitVectors(up.set(0, 1, 0), v.subVectors(b, a).divideScalar(Math.max(len, 1e-6)));
        rope.setMatrixAt(i, mt.compose(a, q, vA.set(drawn ? 0.35 : 1, len + 0.012, drawn ? 0.35 : 1)));
      }
      rope.instanceMatrix.needsUpdate = true;

      // ---- the lights. What says the time of day is the page's (site/theme.ts), as the sky is: the key from the sun to the
      // moon, the light from all round, the haze. The lantern and the fire are his doing, and are the island's own at once: he
      // lights the lantern, and then the world turns. Day and night each as the weather has them
      const dark = pageLook().night;
      under(LIT.day, rainK, snowK, DAY);
      under(LIT.night, rainK, snowK, NIGHT);
      const [keyK, worldK, backK, fireK, lanternK, poolK] = DAY.n.map((d, i) => lerp(d, NIGHT.n[i], i < 3 ? dark : k));
      key.intensity = keyK;
      key.color.lerpColors(DAY.c[1], NIGHT.c[1], dark);
      hemi.intensity = worldK;
      hemi.color.lerpColors(DAY.c[2], NIGHT.c[2], dark);
      hemi.groundColor.lerpColors(DAY.c[3], NIGHT.c[3], dark);
      nightFill.intensity = backK;
      nightFill.color.lerpColors(FILL.day, FILL.night, dark);
      nightFill.position.lerpVectors(FILL.behind, FILL.front, dark);
      // the two warm pools: the fire's, and the lantern's as lit as it is (it flares as it takes: `ignite`). Their lamps
      // carry the files' watts, the entrance's rise and the flames' flicker
      if (fireLamp) fireLamp.intensity *= fireK / (N.fire.day * WATT);
      if (lanternLamp) lanternLamp.intensity *= (lanternK / (N.lantern.night * WATT)) * look.lantern * (1 + 0.9 * ignite);
      pool.intensity = poolK * N.lantern.pool * WATT * POOL_GAIN * look.lantern * (1 + 0.9 * ignite) * at.lantern;
      LIFE.uFlames.value.set(lerp(lerp(1, wet.flames[0], rainK), sn.flames[0], snowK), lerp(lerp(1, wet.flames[1], rainK), sn.flames[1], snowK));
      if (spots) {
        spots.emissive.copy(SPOT);
        spots.emissiveIntensity = N.spots.strength * dark * GLOW;
      }

      // ---- the shader's weather, the clouds' grey (rain's grey, or snow's paler one)
      U.uWet.value = rainK;
      U.uSnow.value = snowK * sn.turn;
      U.uGrey.value = look.grey;
      U.uCloudAir.value = lerp(0.34, 0.1, dark);
      U.uCloudTint.value.setRGB(lerp(1, 0.47, dark), lerp(1, 0.49, dark), lerp(1, 0.44, dark));
      const paint = WX.cloud.paint;
      U.uPaint.value = lerp(paint.clear, rainK + snowK > 0 ? (paint.rain * rainK + paint.snow * snowK) / (rainK + snowK) : paint.rain, look.grey);
      U.uShade.value = SHADED * (1 - dark) * (1 - 0.7 * rainK) * (1 - 0.5 * snowK);
      U.uGreyColor.value.copy(SNOW.cloud).lerp(WET.cloud, rainK + snowK > 0 ? rainK / (rainK + snowK) : 1);

      // ---- the haze and the sheet, straight from the day's to the night's. (The sky itself turns with the page: sky.ts)
      stage.fog.color.lerpColors(DAY.c[0], NIGHT.c[0], dark);
      dock.night(dark, pageColour(k, rainK, snowK, col)); // the page it fades into is the site's own (site/theme.ts)

      // ---- what only the night has: the fireflies; the weather puts them out
      const lights = dark * (1 - look.hush);
      flies.mesh.visible = lights > 1e-3;
      if (flies.mesh.visible) {
        flies.m.opacity = lights;
        const t = LIFE.uTime.value;
        flies.at.forEach((p, i) => {
          const r = flies.drift[i] * on, ph = i * 1.7;
          v.set(p.x + r * Math.sin(t * 0.53 + ph), p.y + r * 0.5 * Math.sin(t * 0.81 + ph * 2.1), p.z + r * Math.cos(t * 0.47 + ph * 1.3));
          // each comes out at its own depth of dusk and breathes its light (steady under reduced motion)
          const awake = smooth((lights - flies.wake[i]) / 0.25) * stage.popped(p.x, p.z), breath = on ? 0.45 + 0.55 * Math.sin(t * flies.pace[i] + ph * 3.1) ** 2 : 1;
          const size = awake * (0.55 + 0.45 * breath);
          flies.mesh.setMatrixAt(i, mt.makeScale(size, size, size).setPosition(v));
          const g = halo.flies[i];
          g.at.copy(v);
          g.size = 0.26;
          g.strength = 0.55 * awake * breath;
        });
        flies.mesh.instanceMatrix.needsUpdate = true;
      } else for (const g of halo.flies) g.strength = 0;

      // ---- rain and snow, falling (standing at their points under reduced motion, where `on` is 0)
      stage.fall.at(dt, on, rainK, snowK, cam);

      // ---- what his work gives off (fx.ts), hung on what his tracks and his feet do: sparks and a flash as the
      // taper catches and as the lantern takes, a wisp of smoke as either dies, dust where a foot comes down at a
      // scurry and where he lands. Nothing is thrown when the look was only set (`quiet`), or under reduced motion
      flame.getWorldPosition(tip);
      root.worldToLocal(tip);
      // (the lantern is lit past a half and out under a quarter, so its gutter at his first puff is neither; and it
      // only sparks or smokes when he is at it, in a take or as the story plays: set by a skip, it is simply so)
      const burns = inHand.lit > 0.5, lanternNow = went.lantern ? look.lantern > 0.25 : look.lantern > 0.5;
      // seconds into what he is at: his take, or the story's own lighting of the lantern (laid evenly along the scroll)
      const lit = takes.get('light_on')!, us = lit.take.u!;
      const doing = mode.kind === 'take' ? mode.name : acting && mode.kind === 'scroll' && pAt > us[0] && pAt <= us[lit.last] ? 'light_on' : null;
      const now = mode.kind === 'take' ? mode.p * takes.get(mode.name)!.take.seconds
        : doing ? ((pAt - us[0]) / (us[lit.last] - us[0])) * lit.take.seconds : NaN;
      if (!quiet && on && !bounding && goblin.visible) {
        if (burns && !went.lit) {
          fx.sparks(tip, 16, 1.5);
          fx.flash(tip, '#ffd08a', 0.9, 0.35, 0.9);
        }
        if (!burns && went.lit) fx.wisp(tip, 4, true);
        if (mode.kind === 'take' || acting) {
          if (lanternNow && !went.lantern) {
            fx.sparks(lampAt, 22, 1.9);
            fx.flash(lampAt, '#ffc680', 3.2, 0.55, 1);
            ignite = 1;
            camp.lit();
          }
          if (!lanternNow && went.lantern) fx.wisp(v.copy(lampAt).setY(lampAt.y + 0.1), 7);
        }
        const live = mode.kind === 'take' || mode.kind === 'trot' || mode.kind === 'bound' || acting, over = Math.hypot(vx, vz);
        // he springs, and he lands: the take marks when his feet leave the ground and when they meet it
        const cues = doing ? takes.get(doing)!.take.cues : undefined;
        const air = cues?.air as number[] | undefined, landing = cues?.contact as number | undefined;
        if (air && went.now < air[0] && now >= air[0]) fx.dust(v.set(gp.x, gp.y + 0.01, gp.z), 6, 0.06, -vx * 0.1, -vz * 0.1);
        if (landing !== undefined && went.now < landing && now >= landing) fx.dust(v.set(gp.x, gp.y + 0.01, gp.z), 10, 0.075, vx * 0.15, vz * 0.15);
        for (const f of feet) {
          if (!f.bone) continue;
          root.worldToLocal(f.bone.getWorldPosition(v));
          const h = v.y - gp.y, falling = h < f.h - 1e-4;
          if (!Number.isFinite(f.h)) f.low = f.high = h;
          f.low = Math.min(h, f.low + real * 0.04);
          f.high = Math.max(h, f.high - real * 0.04);
          f.since += real;
          // a foot comes down: it was sinking, it has stopped, and it is near the bottom of its swing
          if (live && f.falling && !falling && h < f.low + 0.3 * (f.high - f.low) && over > 0.45 && Math.abs(vy) < 0.6 && f.since > 0.14) {
            fx.dust(v.setY(gp.y + 0.01), 2, 0.04, -vx * 0.2, -vz * 0.2);
            camp.print(v, goblin.rotation.y);
            f.since = 0;
          }
          f.falling = falling;
          f.h = h;
        }
      }
      // the rest hangs on the track (Cues), read at the story's place or at a take's own
      const tk = mode.kind === 'take' ? takes.get(mode.name)! : null, tf = mode.kind === 'take' ? Math.min(mode.p * tk!.last, tk!.last - 1e-4) : 0;
      const place = tk ? (tk.take.u ? lerpAt(tk.take.u, Math.floor(tf), tf - Math.floor(tf)) : NaN) : acting && mode.kind === 'scroll' ? pAt : NaN;
      const live = !quiet && on > 0 && !bounding && Number.isFinite(place);
      if (Number.isFinite(place)) cues.at(place, live && playedLast);
      playedLast = live;
      packing.at(tk && mode.kind === 'take' && mode.name === 'monsters_off' ? tf : -1, !quiet && on > 0 && !!tk);
      // where the rain and the snow come down round him
      if (on && dt > 0 && goblin.visible) {
        drops += dt * (rainK * 26 + snowK * 7);
        for (; drops >= 1; drops--) {
          const g = wetGround[Math.floor(Math.random() * wetGround.length)];
          fx.splash(g, rainK > snowK ? 2 : 1, snowK >= rainK);
        }
      }
      Object.assign(SKY, { rain: rainK, snow: snowK, night: dark });
      camp.at(dt, on, look.lantern, place, pAt, shown(), quiet && !skipNow);
      if (lanternLamp) {
        pool.position.copy(lampAt).y -= 0.12;
        pool.target.position.copy(lampAt).y -= 1.12;
        pool.target.position.addScaledVector(v.subVectors(lampAt, lampHung), 3);
      }
      Object.assign(went, { x: gp.x, y: gp.y, z: gp.z, now, lit: burns, lantern: lanternNow });
      ignite *= Math.exp(-real / 0.3);
      quiet = false;
      // the glows: the lantern's, flaring as it takes; the taper's; the fire's, by night only (the day's fire is as
      // it was); the fireflies' are set with them above
      const flicker = 1 + 0.06 * Math.sin(time * 9.1) + 0.04 * Math.sin(time * 23.7 + 1.3);
      halo.lantern.at.copy(lampAt);
      halo.lantern.size = 1.7 + 1.2 * ignite;
      halo.lantern.strength = lanternLamp ? look.lantern * (0.16 + 0.3 * k) * flicker * (1 + 1.2 * ignite) * at.lantern : 0;
      halo.taper.at.copy(tip);
      halo.taper.size = 0.5;
      halo.taper.strength = burns ? (0.3 + 0.25 * k) * flicker : 0;
      halo.fire.at.copy(fireAt);
      halo.fire.size = 3;
      halo.fire.strength = fireLamp ? 0.22 * k * flicker * lerp(1, wet.fire, rainK) * at.fire : 0;
      fx.update(real, on, k);
    },

    alive(dt, on, cam) {
      if (!on) return;
      const key = keyOf(), wet = { rain: look.rain, snow: look.snow };
      const idle = wOf('idle_alive', 'rest');
      him.at(dt, {
        key, ...wet, loose: bounding ? 0 : Math.min(1, Math.max(idle, waits ? 0.85 : stands ? 0.35 : 0) + 0.5 * pastime.w), looks: pastime.w > 0.5 ? [] : seen ? seen.his : sights(cam), must: idle < 0.5 || !!seen?.up,
        work: stands ? 0 : wOf('haul_rope', 'haul_cloud', 'drag_sack', 'scurry', 'climb'), flare: ignite, up: seen?.up ?? 0,
      });
      for (const m of monsters) {
        if (!m.holder.visible) continue;
        m.alive.at(seen?.still ? 0 : dt, { key, ...wet, loose: (m.acts[MON_CLIPS.indexOf('idle')]?.getEffectiveWeight() ?? 0) + (stands ? 0.8 * (m.acts[MON_CLIPS.indexOf('rattle')]?.getEffectiveWeight() ?? 0) : 0), looks: seen ? seen.theirs : [him.head, ...monsters.filter((o) => o !== m).map((o) => o.alive.head)] });
      }
    },
    see: (what) => (seen = what),

    effective,
    doing: () => (mode.kind === 'bound' ? 'trot' : mode.kind),
    monsters,
    dress: (o, role) => weatherAll(o, role),
    secs,
    least,
    leaping: () => !!leapAct && leapAct.action.getEffectiveWeight() > 0.3 && leapAct.action.time > leapAct.off - 0.05,
    goblin: { node: goblin, acts, leap: leapAct },
    passed: () => (['light', 'weather', 'encounters'] as const).filter((c) => state[c].clicked).map((c) => SEGMENT[c]),
    fx,
    camp,

    settle() {
      if (mode.kind === 'take') finish(mode.name);
      else if ((mode.kind === 'trot' || mode.kind === 'bound') && mode.next) finish(mode.next);
      while (actions.queue.length) {
        const name = takeOf(actions.queue.shift()!);
        claim(name);
        finish(name);
      }
      if (mode.kind !== 'scroll') mode = { kind: 'scroll' };
    },
  };
}

/** n points evenly along a polyline */
function resample(line: THREE.Vector3[], n: number) {
  const lengths = line.slice(1).map((p, i) => p.distanceTo(line[i]));
  const total = lengths.reduce((a, b) => a + b, 0) || 1;
  const out: THREE.Vector3[] = [];
  for (let i = 0; i < n; i++) {
    let d = (i / (n - 1)) * total, j = 0;
    while (j < lengths.length - 1 && d > lengths[j]) d -= lengths[j++];
    out.push(line[j].clone().lerp(line[j + 1], lengths[j] > 0 ? Math.min(1, d / lengths[j]) : 0));
  }
  return out;
}
