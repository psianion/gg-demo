import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import type { Built } from './kit';
import type { Dock } from './dock';
import { LIFE } from './life';
import { pageColour } from '../site/theme';
import { actions, saved, settled, state, type ActionKind, type Chip, type Effective, type Weather } from '../stage/state';

// THE CHIPS (Beat 2, u 2 to 8). The goblin acts out the three settings on the kit island: Light (he lights the
// lantern with a taper and night falls, then blows it out), Weather (he lassoes a passing cloud and hauls it down: it
// rains; he shakes it and it snows; he shoos it off) and Encounters (he tips three skeletons out of a sack and lines
// them up; a second click packs them away). All of it is keyed in Blender (blender/chips.py, weather_chip.py,
// encounters_chip.py) and written to chips.json twice over: `scroll`, sampled along u as dock.json is, and `takes`,
// each action sampled along its own progress, which a click plays in real time from wherever he stands (he trots
// there first). The night and the weather are numbers over the same kit (blender/night.py, weather.py): a light rig
// over the lights the stage already has, a tint and a snow cover in the kit's shader, streaks and flakes.
//
// Blender is Z-up, the kit Y-up: (x, y, z) there is (x, z, -y) here; a quaternion (w, x, y, z) there is (x, z, -y, w).
//
// LIGHTS. The page lights the kit live, and the day stage was matched to Blender's day by eye (Stage.tsx): its key is
// 1.75 for Blender's sun of 2.0, its hemisphere 1.15 for Blender's world of 0.30, and a lamp is the file's candela
// over 10000 (kit.ts), which for W watts is W x 683 / 4pi / 10000. The night's and the weather's light numbers are in
// Blender's units, so they are carried over by those same ratios:
const SUN = 1.75 / 2.0; //            Blender sun strength -> DirectionalLight intensity (the key, the moon, the night fill)
const WORLD = 1.15 / 0.3; //          Blender world strength -> HemisphereLight intensity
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
interface Take extends Group { seconds: number; u: Track | null }
type Stops = [number, string][];
interface Night {
  moon: { color: string; strength: number }; world: { color: string; strength: number };
  lantern: { day: number; night: number; pool: number; cone: number }; fire: { day: number; night: number };
  fill: { color: string; strength: number; way: [number, number, number] };
  dusk: { page: Stops; world: Stops; key: Stops };
  sky: [string, string, string]; page: string; haze: string;
  sheet: { paper: string; ink: string; luma: [number, number] };
  spots: { color: [number, number, number]; strength: number };
  fireflies: { color: string; strength: number; size: number };
  stars: { color: string; strength: number };
  sockets: { color: [number, number, number]; strength: number };
}
interface Look {
  tint: string; rough: number; key: number; key_color: string; key_turn: number;
  world: number; world_color: string; world_turn: number; fire: number; cloud: string;
}
interface ChipsFile {
  per_u: number; span: [number, number]; sockets: string[]; files: Record<string, string>;
  scroll: Group; takes: Record<string, Take>; night: Night;
  fireflies: { x: number; y: number; z: number; drift: number }[];
  stars: { dots: { x: number; y: number; r: number }[]; lines: [number, number][][]; line: number; gap: number };
  weather: {
    look: {
      cloud: { scale: number; puff: [number, number] };
      wet: Look & { flames: [number, number] };
      snow: Look & { color: string; cover: [number, number]; turn: number };
      rain: { width: number; slant: number; color: string; glow: number; alpha: number; top: number };
      flakes: { color: string; glow: number; top: number };
    };
    streaks: { x: number; y: number; z: number; len: number }[];
    flakes: { x: number; y: number; z: number; r: number }[];
    line: { behind: number; length: number; arc: number; ring: number; points: number };
    snow_cap: { at: [number, number, number]; yaw: number };
  };
}

/** What the page needs back from a frame: the camera's drift from the dock framing (its look point up, metres of the
 *  kit, and in, a part of its distance) and the island's looks, for the stage's lights and the site's palette. */
export interface ChipsLook { up: number; into: number; night: number; lantern: number; rain: number; snow: number; grey: number; hush: number }

export interface Chips {
  /** everything at u, the goblin included (after dock.at, before his mixer runs); `dt` runs the clicked takes */
  at(u: number, dt: number, reduced: boolean): ChipsLook;
  /** after his mixer has run and the blockout has set the lamps: his brim, the taper's flame, the line, the lights */
  after(dt: number, on: number, cam: THREE.Camera): void;
  /** the toggles as the island shows them, for the chip rail */
  effective(u: number): Effective;
  /** what the goblin is doing: following the scroll, on a take, held where one left him, or trotting */
  doing(): 'scroll' | 'take' | 'held' | 'trot';
  /** past u 8 the chips are done: whatever it is doing or has waiting is finished at once, its end state applied */
  settle(): void;
  /** the three skeletons, their clips in MON_CLIPS order: from u 8 Beat 3 stands them in their row (table.ts) */
  monsters: { holder: THREE.Group; eyes?: THREE.MeshStandardMaterial; acts: (THREE.AnimationAction | null)[] }[];
  /** the weather on what the island gains after this (table.ts's land and figures), as on the island's own */
  dress(o: THREE.Object3D, role: 'goblin' | 'land'): void;
}

export interface ChipsStage {
  scene: THREE.Scene;
  lights: { hemi: THREE.HemisphereLight; key: THREE.DirectionalLight };
  /** the wash of sky round the hero (as the screen shows it), and its haze: turned from the day's to the night's */
  sky: { low: THREE.Color; mid: THREE.Color; high: THREE.Color }; fog: THREE.Fog;
  mixers: THREE.AnimationMixer[];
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
const CHIP_OF: Record<string, Chip> = {
  light_on: 'light', light_off: 'light', rain_on: 'weather', snow_on: 'weather', clear: 'weather', monsters_on: 'encounters', monsters_off: 'encounters',
};
const SEGMENT: Record<Chip, [number, number]> = { light: [2, 4], weather: [4, 6], encounters: [6, 8] };
// takes run at clip speed, but lighting the lantern is long, so it runs at twice that
const SPEED: Record<string, number> = { light_on: 2 };
// the trot from wherever he is to where a take starts (or back to the scroll): scurry is about this fast at clip speed
const TROT = { speed: 0.9, turn: 7, fade: 0.2, settle: 0.35 };
// on the homepage he is small at the rest framing, so there the trot runs at twice its speed, the takes at two and
// a quarter times theirs and lighting the lantern at 4.6 times: the look starts to change within 4.5 s of a Weather
// click and 6 s of a Light click (in the story they run as above)
const HOME = { trot: 2, take: 2.25, light_on: 4.6 };
// the story starts from the visitor's saved look and eases to its own over the first stretch of scroll (and back)
const SAVED_U = 0.5;
// the island's three looks, each driven by a take of its own chip only
const LOOK_OF = { l: 'light', w: 'weather', e: 'encounters' } as const;
// rain falls at 4 to 5.5 m/s (its streaks lean as they fall, rain.slant), flakes at 0.4 to 0.7 m/s, each swaying a
// little on its own (amp metres, at hz)
const FALL = { rain: [4, 5.5], flakes: [0.4, 0.7], sway: { amp: [0.03, 0.08], hz: [0.3, 0.7] } };

const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const wrapDeg = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;

/** A colour k of the way from day to night through the dusk stops (night.py dusk): day at 0, night at 1, never grey. */
function dusk(day: THREE.Color, night: THREE.Color, k: number, stops: [number, THREE.Color][], out: THREE.Color) {
  let k0 = 0, c0 = day;
  for (const [k1, c1] of [...stops, [1, night] as [number, THREE.Color]]) {
    if (k <= k1) return out.copy(c0).lerp(c1, k1 > k0 ? (k - k0) / (k1 - k0) : 1);
    [k0, c0] = [k1, c1];
  }
  return out.copy(night);
}

export async function createChips(built: Built, dock: Dock, stage: ChipsStage): Promise<Chips> {
  const loader = new GLTFLoader();
  const [file, goblinManifest, kitManifest] = (await Promise.all([
    fetch(`${KIT}chips.json`).then((r) => r.json()),
    fetch(`${KIT}goblin__lp_manifest.json`).then((r) => r.json()),
    fetch(`${KIT}manifest.json`).then((r) => r.json()),
  ])) as [ChipsFile, { clips: { name: string; loop: boolean }[] }, { slots: { skeleton: { variants: { a: { clips: { name: string; loop: boolean }[] } } } } }];
  const [taperFile, skeletonFile, cloudFile, capFile] = await Promise.all(
    [file.files.taper, file.files.skeleton, file.files.cloud, file.files.snow_cap].map((f) => loader.loadAsync(KIT + f)),
  );
  const N = file.night, WX = file.weather.look, root = built.root;
  const kit = (x: number, y: number, z: number, out: THREE.Vector3) => out.set(x, z, -y);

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
  let idleClock = 0;
  const NG = G.clips + names.length * 2;

  const scroll = readers(file.scroll, names);
  const takes = new Map<string, { take: Take; r: Readers; last: number }>();
  for (const [name, take] of Object.entries(file.takes)) takes.set(name, { take, r: readers(take, names), last: take.goblin.x.length - 1 });
  const perU = file.per_u, [U0, U1] = file.span;
  const fOf = (u: number) => (Math.min(Math.max(u, U0), U1) - U0) * perU;

  // his parts: the sockets the taper rides, the brim, the belt coil of rope, his hands for the line
  const named = (n: string) => goblin.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(n));
  const sockets = file.sockets.map((s) => named(s)!);
  const brim = named('hood_brim');
  const coil: THREE.Object3D[] = [];
  goblin.traverse((o) => {
    if ((o as THREE.Mesh).isMesh && o.name.startsWith('gl_rope')) coil.push(o);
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

  // ---- the taper: on one of his sockets, its grip at the socket bone's head and its stick along the bone; its
  // flame stands upright whatever the stick does
  const taper = taperFile.scene;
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
  const sv = new THREE.Vector3(), rv = new THREE.Vector3();
  let socketAt = -1;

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
  const { hemi, key } = stage.lights;
  const day = {
    hemi: hemi.intensity, sky: hemi.color.clone(), ground: hemi.groundColor.clone(), key: key.intensity, keyColor: key.color.clone(),
  };
  const nightFill = new THREE.DirectionalLight(N.fill.color, 0);
  {
    // night.py points the sun's -Z along `way`, in island axes, so it shines from the other way; the kit is turned
    // half round in the stage (Stage.tsx)
    const [x, y, z] = N.fill.way;
    nightFill.position.set(x, z, -y).multiplyScalar(-22).applyAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
  }
  stage.scene.add(nightFill, nightFill.target);
  const C = (hex: string) => new THREE.Color(hex);
  const stopsOf = (s: Stops) => s.map(([k, c]) => [k, C(c)] as [number, THREE.Color]);
  const DUSK = { page: stopsOf(N.dusk.page), world: stopsOf(N.dusk.world), key: stopsOf(N.dusk.key) };
  const MOON = C(N.moon.color), WORLD_NIGHT = C(N.world.color);
  const SKY_DAY = [stage.sky.low, stage.sky.mid, stage.sky.high].map((c) => c.clone().convertSRGBToLinear());
  const SKY_NIGHT = N.sky.map(C);
  const HAZE_DAY = stage.fog.color.clone(), HAZE_NIGHT = C(N.haze);
  dock.inks(C(N.sheet.ink), C(N.sheet.paper), N.sheet.luma);
  const wet = WX.wet, sn = WX.snow;
  const WET = { tint: C(wet.tint), key: C(wet.key_color), world: C(wet.world_color), cloud: C(wet.cloud) };
  const SNOW = { color: C(sn.color), key: C(sn.key_color), world: C(sn.world_color), cloud: C(sn.cloud) };

  // ---- the weather in the kit's own shader: every facet multiplied by the wet tint and made glossier; snow whitens
  // each facet by how far it faces up (land only: on what moves it would flicker facet by facet); the clouds grey
  const U = {
    uWet: { value: 0 }, uWetTint: { value: WET.tint }, uRough: { value: wet.rough },
    uSnow: { value: 0 }, uSnowColor: { value: SNOW.color }, uCover: { value: new THREE.Vector2(...sn.cover) },
    uGrey: { value: 0 }, uGreyColor: { value: WET.cloud.clone() },
  };
  const PARS = 'uniform float uWet; uniform vec3 uWetTint; uniform float uRough; uniform float uSnow; uniform vec3 uSnowColor; uniform vec2 uCover; uniform float uGrey; uniform vec3 uGreyColor;';
  const COVER = {
    cloud: 'diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uGreyColor, uGrey);',
    goblin: 'diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, uWet);',
    land: `diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uWetTint, uWet);
      float wxUp = dot(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
      diffuseColor.rgb = mix(diffuseColor.rgb, uSnowColor, uSnow * clamp((wxUp - uCover.x) / (uCover.y - uCover.x), 0.0, 1.0));`,
  };
  const weathered = new Set<THREE.Material>();
  const weather = (m: THREE.Material, role: keyof typeof COVER) => {
    if (weathered.has(m) || m.name !== 'facet') return; // the flames, the lit glass, the spots and the eyes are left be
    weathered.add(m);
    const before = m.onBeforeCompile, key = m.customProgramCacheKey;
    m.onBeforeCompile = (shader, renderer) => {
      before.call(m, shader, renderer);
      Object.assign(shader.uniforms, U);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${PARS}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${role === 'cloud' ? '' : 'roughnessFactor *= mix(1.0, uRough, uWet);'}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${COVER[role]}`);
    };
    m.customProgramCacheKey = () => `${key.call(m)}|wx-${role}`;
    m.needsUpdate = true;
  };
  const weatherAll = (o: THREE.Object3D, role: keyof typeof COVER | null) =>
    o.traverse((c) => {
      const mesh = c as THREE.Mesh;
      if (!mesh.isMesh) return;
      // what was merged keeps a `life` attribute saying what it is (kit.ts): 2 is a cloud
      const life = mesh.geometry.getAttribute('life');
      weather(mesh.material as THREE.Material, role ?? (life && Math.floor(life.getX(0)) === 2 ? 'cloud' : 'land'));
    });

  // ---- the weather cloud, the signpost's cap of snow, the sack
  const cloud = cloudFile.scene;
  root.add(cloud);
  cloud.traverse((o) => (o.castShadow = o.receiveShadow = true));
  const capAt = file.weather.snow_cap.at;
  const cap = capFile.scene;
  kit(capAt[0], capAt[1], capAt[2], cap.position);
  cap.rotation.y = file.weather.snow_cap.yaw * DEG;
  const capParts: { o: THREE.Object3D; s: THREE.Vector3 }[] = [];
  cap.traverse((o) => {
    if (!(o as THREE.Mesh).isMesh) return;
    o.castShadow = o.receiveShadow = true;
    capParts.push({ o, s: o.scale.clone() });
  });
  root.add(cap);
  const sack = root.children.find((o) => o.userData.slot === 'sack');

  // ---- the three skeletons: one file, three copies, each its own clips, stepped
  const skelClips = kitManifest.slots.skeleton.variants.a.clips;
  const skelLoops = new Set(skelClips.filter((c) => c.loop).map((c) => c.name));
  const SOCKETS = new THREE.Color(...N.sockets.color);
  const monsters = [0, 1, 2].map(() => {
    const holder = new THREE.Group();
    const body = clone(skeletonFile.scene);
    holder.add(body);
    let eyes: THREE.MeshStandardMaterial | undefined;
    body.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.frustumCulled = false; // skinned: its bounds are the bind pose's
      const m = mesh.material as THREE.MeshStandardMaterial;
      if (m.name === 'skeleton_sockets') {
        eyes ??= m.clone();
        eyes.emissive.copy(SOCKETS);
        mesh.material = eyes;
      }
    });
    const mx = new THREE.AnimationMixer(body);
    const clipActs = MON_CLIPS.map((n) => {
      const clip = skeletonFile.animations.find((c) => c.name === n);
      const a = clip ? mx.clipAction(clip) : null;
      a?.play();
      a?.setEffectiveTimeScale(0);
      a?.setEffectiveWeight(0);
      return a;
    });
    stage.mixers.push(mx);
    holder.visible = false;
    root.add(holder);
    return { holder, eyes, acts: clipActs };
  });

  // ---- rain streaks and snowflakes: each falls from its top to the turf under it and round again, at a speed of its
  // own, keeping its own x and y (a streak drifts by its slant as it falls). At time 0 each is at its written point,
  // which is where they stand under reduced motion. The turf under each is found once, down onto the island's ground
  const turfAt = (() => {
    const pos: number[] = [];
    root.traverse((o) => {
      const g = (o as THREE.Mesh).geometry;
      const anchor = (o as THREE.Mesh).isMesh ? g.getAttribute('anchor') : undefined;
      if (!anchor || g.index) return;
      // merged in the island's own space (kit.ts batch), the ground carrying 0 in its anchor's w
      const p = g.getAttribute('position');
      for (let i = 0; i < p.count; i += 3) if (anchor.getW(i) === 0) for (let j = i; j < i + 3; j++) pos.push(p.getX(j), p.getY(j), p.getZ(j));
    });
    const ground = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    const mesh = new THREE.Mesh(ground, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
    const ray = new THREE.Raycaster(), from = new THREE.Vector3(), down = new THREE.Vector3(0, -1, 0);
    return (x: number, y: number) => {
      ray.set(kit(x, y, 20, from), down);
      return ray.intersectObject(mesh, false)[0]?.point.y ?? 0;
    };
  })();
  const hash = (i: number, k: number) => {
    const s = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
    return s - Math.floor(s);
  };
  const rain = (() => {
    const R = WX.rain, S = file.weather.streaks;
    const g = new THREE.CylinderGeometry(R.width / 2, R.width / 2, 1, 3, 1).translate(0, -0.5, 0);
    const m = new THREE.MeshStandardMaterial({
      color: R.color, emissive: R.color, emissiveIntensity: R.glow, roughness: 0.5, transparent: true, opacity: 0, depthWrite: false,
    });
    const mesh = new THREE.InstancedMesh(g, m, S.length);
    const lean = Math.atan(R.slant), q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -lean);
    const s = S.map((st) => new THREE.Vector3(1, st.len / Math.cos(lean), 1));
    // its top runs from `top` down till its foot is on the turf
    const low = S.map((st) => turfAt(st.x, st.y) + st.len);
    const speed = S.map((_, i) => lerp(FALL.rain[0], FALL.rain[1], hash(i, 1)));
    mesh.frustumCulled = false;
    mesh.visible = false;
    root.add(mesh);
    const p = new THREE.Vector3(), mt = new THREE.Matrix4();
    const place = (t: number) => {
      S.forEach((st, i) => {
        const span = R.top - low[i];
        const z = t > 0 && span > 0.05 ? R.top - ((((R.top - st.z + speed[i] * t) % span) + span) % span) : st.z;
        mesh.setMatrixAt(i, mt.compose(kit(st.x - R.slant * (st.z - z), st.y, z, p), q, s[i]));
      });
      mesh.instanceMatrix.needsUpdate = true;
    };
    place(0);
    return { mesh, m, place };
  })();
  const flakes = (() => {
    const F = WX.flakes, S = file.weather.flakes, SW = FALL.sway;
    const m = new THREE.MeshStandardMaterial({ color: F.color, emissive: F.color, emissiveIntensity: F.glow, roughness: 0.5, flatShading: true });
    const mesh = new THREE.InstancedMesh(new THREE.OctahedronGeometry(1, 0), m, S.length);
    const e = new THREE.Euler();
    // turned at random, the same every time, so each catches the light a facet at a time
    const q = S.map((_, i) => new THREE.Quaternion().setFromEuler(e.set(((i * 2.39) % 3.14), ((i * 1.71) % 3.14), ((i * 0.97) % 3.14))));
    const s = S.map((f) => new THREE.Vector3(f.r, f.r * 1.4, f.r));
    const low = S.map((f) => turfAt(f.x, f.y) + f.r);
    const speed = S.map((_, i) => lerp(FALL.flakes[0], FALL.flakes[1], hash(i, 2)));
    const amp = S.map((_, i) => lerp(SW.amp[0], SW.amp[1], hash(i, 3)));
    const hz = S.map((_, i) => lerp(SW.hz[0], SW.hz[1], hash(i, 4)) * Math.PI * 2);
    const phase = S.map((_, i) => hash(i, 5) * Math.PI * 2);
    mesh.frustumCulled = false;
    mesh.visible = false;
    root.add(mesh);
    const p = new THREE.Vector3(), mt = new THREE.Matrix4();
    const place = (t: number) => {
      S.forEach((f, i) => {
        const span = F.top - low[i], a = hz[i] * t + phase[i];
        const z = t > 0 && span > 0.05 ? F.top - ((((F.top - f.z + speed[i] * t) % span) + span) % span) : f.z;
        const x = f.x + amp[i] * (Math.sin(a) - Math.sin(phase[i])), y = f.y + amp[i] * (Math.cos(a * 0.8) - Math.cos(phase[i]));
        mesh.setMatrixAt(i, mt.compose(kit(x, y, z, p), q[i], s[i]));
      });
      mesh.instanceMatrix.needsUpdate = true;
    };
    place(0);
    return { mesh, m, place };
  })();
  let fallClock = 0;
  const flies = (() => {
    const F = file.fireflies;
    const m = new THREE.MeshBasicMaterial({ color: C(N.fireflies.color).multiplyScalar(1.3), transparent: true, opacity: 0, depthWrite: false });
    const mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(N.fireflies.size * 1.4, 1), m, F.length);
    mesh.frustumCulled = false;
    mesh.visible = false;
    root.add(mesh);
    return { mesh, m, at: F.map((f) => kit(f.x, f.y, f.z, new THREE.Vector3())), drift: F.map((f) => f.drift) };
  })();
  const LINE = file.weather.line;
  const ROPE = (() => {
    const most = LINE.points + 8;
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.62, 0.4, 0.19), roughness: 0.85, flatShading: true });
    weather(Object.assign(m, { name: 'facet' }), 'goblin');
    const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.024, 0.024, 1, 5, 1).translate(0, 0.5, 0), m, most);
    mesh.castShadow = true;
    mesh.frustumCulled = false;
    mesh.count = 0;
    root.add(mesh);
    return { mesh, pts: Array.from({ length: most }, () => new THREE.Vector3()) };
  })();

  // ---- the stars: pencil dots and three ruled constellations on the paper behind the island, in coordinates no
  // framing changes (night.py): x across the frame, -1 to 1; y from 0 at the island's middle up to 1 at the top. Sizes
  // are parts of the frame's width. Drawn at the far plane, so only where nothing else is
  const stars = (() => {
    const st = file.stars;
    // a dot is an eight-sided fan about its star; each vertex carries the star and its offset from it
    const at: number[] = [], off: number[] = [];
    const rim = (r: number, t: number) => [Math.cos((t / 8) * Math.PI * 2) * r, Math.sin((t / 8) * Math.PI * 2) * r];
    for (const d of st.dots)
      for (let a = 0; a < 8; a++) {
        at.push(d.x, d.y, d.x, d.y, d.x, d.y);
        off.push(0, 0, ...rim(d.r, a), ...rim(d.r, a + 1));
      }
    // a line is built in the shader from its two ends: each vertex carries its end, the other end and its side
    const lineAt: number[] = [], lineOff: number[] = [];
    for (const line of st.lines)
      for (let i = 0; i < line.length - 1; i++) {
        const [a, b] = [line[i], line[i + 1]];
        const corners: [number[], number[], number][] = [[a, b, -1], [b, a, 1], [b, a, -1], [a, b, 1]];
        for (const j of [0, 1, 2, 0, 2, 3]) {
          const [p, q, side] = corners[j];
          lineAt.push(p[0], p[1]);
          lineOff.push(q[0], q[1], side);
        }
      }
    const dots = new THREE.BufferGeometry();
    dots.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((at.length / 2) * 3), 3));
    dots.setAttribute('at', new THREE.Float32BufferAttribute(at, 2));
    dots.setAttribute('off', new THREE.Float32BufferAttribute(off, 2));
    const lines = new THREE.BufferGeometry();
    lines.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array((lineAt.length / 2) * 3), 3));
    lines.setAttribute('at', new THREE.Float32BufferAttribute(lineAt, 2));
    lines.setAttribute('off', new THREE.Float32BufferAttribute(lineOff, 3));
    const uniforms = {
      uHorizon: { value: 0 }, uAspect: { value: 1 }, uFade: { value: 0 },
      uColor: { value: C(N.stars.color).convertLinearToSRGB().multiplyScalar(Math.min(1, N.stars.strength / 0.9)) },
      uLine: { value: st.line }, uGap: { value: st.gap },
    };
    const frag = 'uniform vec3 uColor; uniform float uFade; void main() { gl_FragColor = vec4(uColor * uFade, uFade); }';
    const place = /* glsl */ `
      uniform float uHorizon; uniform float uAspect;
      vec2 ndc(vec2 p) { return vec2(p.x, mix(uHorizon, 1.0, p.y)); }
      vec2 wide(vec2 d) { return vec2(d.x * 2.0, d.y * 2.0 * uAspect); }
    `;
    const material = (vertex: string) =>
      new THREE.ShaderMaterial({
        uniforms, vertexShader: place + vertex, fragmentShader: frag,
        transparent: true, premultipliedAlpha: true, depthWrite: false,
      });
    const dotMesh = new THREE.Mesh(dots, material('attribute vec2 at; attribute vec2 off; void main() { gl_Position = vec4(ndc(at) + wide(off), 1.0, 1.0); }'));
    const lineMesh = new THREE.Mesh(lines, material(/* glsl */ `
      uniform float uLine; uniform float uGap;
      attribute vec2 at; attribute vec3 off;
      void main() {
        // the line from this end toward the other, in screen proportions, stopping uGap short of each star
        vec2 a = ndc(at), b = ndc(off.xy);
        vec2 way = normalize(vec2((b.x - a.x), (b.y - a.y) / uAspect));
        vec2 side = vec2(-way.y, way.x);
        gl_Position = vec4(a + wide(way * uGap + side * off.z * uLine * 0.5), 1.0, 1.0);
      }`));
    for (const m of [dotMesh, lineMesh]) {
      m.frustumCulled = false;
      m.renderOrder = -1;
      m.visible = false;
      stage.scene.add(m);
    }
    return { meshes: [dotMesh, lineMesh], uniforms };
  })();

  // weather on everything the kit draws: the goblin and what he carries (wet only), the skeletons (wet only), the
  // weather cloud (greys), then the island and all else on it (land; their clouds grey). In that order, since the
  // island's own pass would take them all for land
  weatherAll(goblin, 'goblin');
  weatherAll(taper, 'goblin');
  for (const m of monsters) weatherAll(m.holder, 'goblin');
  weatherAll(cloud, 'cloud');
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
  const scrollPose = (gu: number, out: Float32Array) => {
    if (gu < U0) dockPose(out);
    else scroll.g.read(fOf(gu), out);
  };
  const takeAt = (name: string, p: number) => {
    const t = takes.get(name)!;
    return { t, f: Math.min(Math.max(p, 0), 1) * t.last };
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

  // where the goblin's frame comes from. `scroll`: the scroll at his u (a clicked chip's segment holding him); `take`:
  // a clicked take, `p` along it; `held`: where the last take left him, until the scroll moves; `trot`: on his way to
  // the start of a take, or back to the scroll, from wherever he was
  type Mode =
    | { kind: 'scroll' }
    | { kind: 'take'; name: string; p: number }
    | { kind: 'held'; name: string; u: number }
    | { kind: 'trot'; next: string | null; x: number; y: number; yaw: number; stride: number; fade: number; arrive: number };
  let mode: Mode = { kind: 'scroll' };
  let lastGu = NaN, wasHeld = false;
  let source = ''; // which frame the goblin is on, so the line knows whether his hands are where it thinks
  const SCURRY = names.indexOf('scurry');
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

  let reducedNow = false;
  const begin = (kind: ActionKind) => {
    const name = TAKE_OF[kind];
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
    mode = { kind: 'trot', next: name, x: gShown[G.x], y: gShown[G.y], yaw: gShown[G.yaw], stride: 0, fade: 0, arrive: -1 };
    gFrom.set(gShown);
  };

  const effective = (): Effective => ({
    night: l[L.night],
    weather: w[W.rain] > 0.5 ? 'rain' : w[W.snow] > 0.5 ? 'snow' : 'clear',
    shown: shown(),
  });

  const v = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion();
  const vR = new THREE.Vector3(), vL = new THREE.Vector3(), vA = new THREE.Vector3();
  const flameQ = new THREE.Quaternion();
  const mt = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0);
  const col = new THREE.Color();
  let gu = U0;

  return {
    at(u, dt, reduced) {
      reducedNow = reduced;
      idleClock += reduced ? 0 : dt;

      // ---- clicks: the chip rail's queue (state.ts) is the island's while it is on screen
      if ((mode.kind === 'scroll' || mode.kind === 'held') && actions.queue.length) begin(actions.queue.shift()!);

      // ---- the goblin
      gu = goblinU(u);
      scrollPose(gu, gScroll);
      const held = gu !== u;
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
        const tdt = dt * (actions.story ? 1 : HOME.trot);
        if (m.next) {
          const { t } = takeAt(m.next, 0);
          t.r.g.read(0, target);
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
          } else m.arrive = 0;
        }
        m.fade = Math.min(1, m.fade + tdt / TROT.fade);
        // scurrying: what he was doing fades as the scurry comes in
        const trot = gTake;
        trot.set(gFrom);
        for (let i = G.clips; i < NG; i += 2) trot[i] = gFrom[i] * (1 - smooth(m.fade));
        if (SCURRY >= 0) {
          trot[G.clips + SCURRY * 2] = smooth(m.fade);
          trot[G.clips + SCURRY * 2 + 1] = m.stride / TROT.speed;
        }
        trot[G.x] = m.x;
        trot[G.y] = m.y;
        trot[G.z] = lerp(target[G.z], gFrom[G.z], Math.min(1, d / 0.5)); // his footing comes to the target's as he nears
        trot[G.yaw] = m.yaw;
        if (m.arrive >= 0) {
          m.arrive = Math.min(1, m.arrive + tdt / TROT.settle);
          blend(trot, target, smooth(m.arrive), gShown);
          if (m.arrive >= 1) mode = m.next ? { kind: 'take', name: m.next, p: 0 } : { kind: 'scroll' };
        } else gShown.set(trot);
        source = 'trot';
      }
      let taking: { name: string; f: number; t: { take: Take; r: Readers; last: number } } | null = null;
      if (mode.kind === 'take') {
        const { t } = takeAt(mode.name, mode.p);
        const speed = actions.story ? (SPEED[mode.name] ?? 1) : mode.name === 'light_on' ? HOME.light_on : HOME.take;
        mode.p = Math.min(1, mode.p + (dt * speed) / t.take.seconds);
        const f = mode.p * t.last;
        t.r.g.read(f, gShown);
        taking = { name: mode.name, f, t };
        source = `take:${mode.name}`;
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
      const su = fOf(u);
      const fromTake = (which: 'l' | 'w' | 'e', out: Float32Array, snap: Float32Array, tmp: Float32Array) => {
        if (!taking?.t.r[which] || CHIP_OF[taking.name] !== LOOK_OF[which]) return false;
        taking.t.r[which]!.read(taking.f, out);
        taking.t.r[which]!.read(0, tmp);
        const k = 1 - smooth(taking.f / taking.t.last / 0.15);
        if (k > 0) for (let i = 0; i < out.length; i++) out[i] += (snap[i] - tmp[i]) * k;
        return true;
      };
      const pending = mode.kind === 'trot' && mode.next ? CHIP_OF[mode.next] : null;
      const back = 1 - smooth(u / SAVED_U);
      const toSaved = (which: 'l' | 'w', name: string, out: Float32Array, tmp: Float32Array) => {
        if (back <= 0) return;
        endOf(name, which, tmp);
        for (let i = 0; i < out.length; i++) out[i] = lerp(out[i], tmp[i], back);
      };
      if (!fromTake('l', l, lSnap, tmpL)) {
        if (pending === 'light') l.set(lSnap);
        else if (state.light.clicked) l.fill(state.light.night);
        else {
          scroll.l!.read(su, l);
          toSaved('l', saved.night > 0.5 ? 'light_on' : 'light_off', l, tmpL);
        }
      }
      let wFrom = `u${(Math.min(Math.max(u, U0), U1)).toFixed(3)}`;
      if (fromTake('w', w, wSnap, tmpW)) wFrom = source;
      else if (pending === 'weather') w.set(wSnap);
      else if (state.weather.clicked) {
        const name = weatherTake(state.weather.kind);
        endOf(name, 'w', w);
        wFrom = `u${takes.get(name)!.take.u!.at(-1)!.toFixed(3)}`;
      } else {
        scroll.w!.read(su, w);
        toSaved('w', weatherTake(saved.weather), w, tmpW);
      }
      if (!fromTake('e', e, eSnap, tmpE)) {
        if (pending === 'encounters') e.set(eSnap);
        else if (state.encounters.clicked) endOf(state.encounters.show > 0.5 ? 'monsters_on' : 'monsters_off', 'e', e);
        else scroll.e!.read(su, e);
      }
      // his hands hold the line only if he is on the frame the weather is on; else it hangs from the cloud
      if (wFrom !== source) w[W.held] = 0;

      // ---- set him: place, turn, clips
      goblin.position.set(gShown[G.x], gShown[G.z], -gShown[G.y]);
      goblin.rotation.y = gShown[G.yaw] * DEG;
      acts.forEach((a, i) => {
        const wt = gShown[G.clips + i * 2], t = gShown[G.clips + i * 2 + 1], long = a.getClip().duration;
        a.setEffectiveWeight(wt);
        if (i === idleAt) a.time = (t + idleClock) % long;
        else a.time = loops.has(names[i]) ? ((t % long) + long) % long : Math.min(Math.max(t, 0), long - 1e-4);
      });
      // the taper on its socket
      const s = Math.round(gShown[G.socket]);
      if (s !== socketAt && sockets[s]) {
        socketAt = s;
        sockets[s].add(taper);
        // at its true size in the kit, whatever the rig's own scale (goblin_lp: 1 / 0.5021); he stands at 1 in it
        sockets[s].updateWorldMatrix(true, false);
        sockets[s].getWorldScale(sv);
        goblin.getWorldScale(rv);
        taper.scale.setScalar(rv.x / sv.x);
      }
      const lit = gShown[G.lit] > 0.5;
      for (const p of flameParts) p.visible = lit;
      if (taperLamp) taperLamp.intensity = lit ? taperLampFull : 0;
      for (const c of coil) c.visible = w[W.coil] >= 0.5;

      // ---- the weather cloud, the cap, the sack, the monsters
      kit(w[W.x], w[W.y], w[W.z], cloud.position);
      const cs = file.weather.look.cloud.scale;
      cloud.scale.set(cs * w[W.sx], cs * w[W.sz], cs * w[W.sx]);
      cloud.visible = w[W.x] < 8 && stage.popped(cloud.position.x, cloud.position.z) > 0.5; // it waits off past the frame
      const snow = Math.min(1, Math.max(0, w[W.snow]));
      cap.visible = snow > 0;
      const grow = Math.max(0.02, snow);
      for (const c of capParts) c.o.scale.set(c.s.x * lerp(0.7, 1, grow), c.s.y * grow, c.s.z * lerp(0.7, 1, grow));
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
          const wt = e[o + 9 + j * 2], t = e[o + 10 + j * 2], long = a.getClip().duration;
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

    after(dt, on, cam) {
      const k = look.night, rainK = look.rain, snowK = look.snow;

      // ---- his brim, over what his clips have it do
      if (brim) {
        const b = gShown[G.brim];
        brim.quaternion.copy(brimRest).multiply(q.setFromAxisAngle(brimAxis, BRIM_DROP * b));
      }
      // ---- the taper's flame stands upright
      flame.parent!.updateWorldMatrix(true, false);
      root.getWorldQuaternion(flameQ);
      flame.parent!.getWorldQuaternion(q2);
      flame.quaternion.copy(q2.invert().multiply(flameQ));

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
      const rope = ROPE.mesh;
      rope.count = Math.max(0, count - 1);
      for (let i = 0; i < count - 1; i++) {
        const a = kit(ROPE.pts[i].x, ROPE.pts[i].y, ROPE.pts[i].z, vR), b = kit(ROPE.pts[i + 1].x, ROPE.pts[i + 1].y, ROPE.pts[i + 1].z, vL);
        const len = a.distanceTo(b);
        q.setFromUnitVectors(up.set(0, 1, 0), v.subVectors(b, a).divideScalar(Math.max(len, 1e-6)));
        rope.setMatrixAt(i, mt.compose(a, q, vA.set(1, len + 0.012, 1)));
      }
      rope.instanceMatrix.needsUpdate = true;

      // ---- the lights. The key goes from the sun to the moon through dusk's colours, the light from all round from
      // the day's to the night's; then rain dims and cools both, snow pales them
      const keyK = lerp(2.0, N.moon.strength, k) * SUN * lerp(1, wet.key, rainK) * lerp(1, sn.key, snowK);
      key.intensity = (keyK / (2.0 * SUN)) * day.key;
      dusk(day.keyColor, MOON, k, DUSK.key, key.color).lerp(WET.key, wet.key_turn * rainK).lerp(SNOW.key, sn.key_turn * snowK);
      const worldK = (lerp(0.3, N.world.strength, k) / 0.3) * lerp(1, wet.world, rainK) * lerp(1, sn.world, snowK);
      hemi.intensity = day.hemi * worldK;
      dusk(day.sky, WORLD_NIGHT, k, DUSK.world, hemi.color).lerp(WET.world, wet.world_turn * rainK).lerp(SNOW.world, sn.world_turn * snowK);
      // the ground's share of it turns with the sky's (the day's cool fill stays as it is: Blender's day has none)
      const H = hemi.color, D = day.sky;
      hemi.groundColor.setRGB((day.ground.r * H.r) / D.r, (day.ground.g * H.g) / D.g, (day.ground.b * H.b) / D.b);
      nightFill.intensity = N.fill.strength * SUN * k;
      // the two warm pools: the fire half again as bright by night, guttering in the rain; the lantern as lit as it is
      if (fireLamp) fireLamp.intensity *= lerp(1, N.fire.night / N.fire.day, k) * lerp(1, wet.fire, rainK) * lerp(1, sn.fire, snowK);
      if (lanternLamp) lanternLamp.intensity *= look.lantern;
      pool.intensity = N.lantern.pool * WATT * POOL_GAIN * look.lantern;
      LIFE.uFlames.value.set(lerp(1, wet.flames[0], rainK), lerp(1, wet.flames[1], rainK));
      if (spots) {
        spots.emissive.copy(SPOT);
        spots.emissiveIntensity = N.spots.strength * k * GLOW;
      }

      // ---- the shader's weather, the clouds' grey (rain's grey, or snow's paler one)
      U.uWet.value = rainK;
      U.uSnow.value = snowK * sn.turn;
      U.uGrey.value = look.grey;
      U.uGreyColor.value.copy(SNOW.cloud).lerp(WET.cloud, rainK + snowK > 0 ? rainK / (rainK + snowK) : 1);

      // ---- the sky round the hero, its haze, the sheet: the night's, reached through dusk
      // (the wash's colours are written as the screen shows them, so they are turned in light and written back)
      dusk(SKY_DAY[0], SKY_NIGHT[0], k, DUSK.page, stage.sky.low).convertLinearToSRGB();
      dusk(SKY_DAY[1], SKY_NIGHT[1], k, DUSK.page, stage.sky.mid).convertLinearToSRGB();
      dusk(SKY_DAY[2], SKY_NIGHT[2], k, DUSK.page, stage.sky.high).convertLinearToSRGB();
      dusk(HAZE_DAY, HAZE_NIGHT, k, DUSK.page, stage.fog.color);
      dock.night(k, pageColour(k, rainK, snowK, col)); // the page it fades into is the site's own (site/theme.ts)

      // ---- what only the night has: the stars behind the island, the fireflies; the weather puts both out
      const lights = k * (1 - look.hush);
      stars.uniforms.uFade.value = lights;
      for (const m of stars.meshes) m.visible = lights > 1e-3;
      if (lights > 1e-3) {
        root.getWorldPosition(v).project(cam);
        stars.uniforms.uHorizon.value = v.y;
        stars.uniforms.uAspect.value = (cam as THREE.PerspectiveCamera).aspect ?? 1;
      }
      flies.mesh.visible = lights > 1e-3;
      if (flies.mesh.visible) {
        flies.m.opacity = lights;
        const t = LIFE.uTime.value;
        flies.at.forEach((p, i) => {
          const r = flies.drift[i] * on, ph = i * 1.7;
          v.set(p.x + r * Math.sin(t * 0.53 + ph), p.y + r * 0.5 * Math.sin(t * 0.81 + ph * 2.1), p.z + r * Math.cos(t * 0.47 + ph * 1.3));
          flies.mesh.setMatrixAt(i, mt.makeTranslation(v.x, v.y, v.z));
        });
        flies.mesh.instanceMatrix.needsUpdate = true;
      }

      // ---- rain and snow, falling (standing at their points under reduced motion, where `on` is 0)
      rain.mesh.visible = rainK > 1e-3;
      rain.m.opacity = WX.rain.alpha * rainK;
      flakes.mesh.visible = snowK > 1e-3;
      const was = fallClock;
      fallClock = on ? fallClock + dt : 0;
      if (fallClock !== was || !on) {
        if (rain.mesh.visible) rain.place(fallClock);
        if (flakes.mesh.visible) flakes.place(fallClock);
      }
    },

    effective,
    doing: () => mode.kind,
    monsters,
    dress: (o, role) => weatherAll(o, role),

    settle() {
      if (mode.kind === 'take') finish(mode.name);
      else if (mode.kind === 'trot' && mode.next) finish(mode.next);
      while (actions.queue.length) {
        const name = TAKE_OF[actions.queue.shift()!];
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
