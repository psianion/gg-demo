import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { batch, figure, painted, place, plant, sown, upload, type Apart, type Built, type Plan } from './kit';
import { GLOW, MON_CLIPS, type Chips } from './chips';
import { worth, type Act } from './act';
import { Cues } from './fx';
import { createAlive, own, type Alive, type Spot } from './alive';
import { face, mend, reaches, strain, travel, type Of } from './pace';
import { LIFE, LIFE_PARS, lifeVertex } from './life';
import { LINE } from '../hero/film/pencil.ts';
import { pageColour } from '../site/theme';
import { clock } from '../stage/clock';
import { nav, table as bridge } from '../stage/bus';
import { lerp, seg, smooth, smoother } from '../stage/ease';
import type { Pose } from '../stage/camera';

// THE TABLE (Beat 3, u 8 to 13). The party runs in as the goblin dives into the sack the skeletons came from; the
// land rises out of the map round the island, tile by tile, until it fills the frame; the leader steps up; the visitor rolls the die (the Roll
// button in the turn pill, or it throws itself past u 11.5): a 1. Everything freezes into the entrance's pencil but
// the goblin and the die; he climbs out, shoves the die over face by face to 20 and ducks back in as the colour
// returns, and the fighter's
// critical hit lands. All of it is keyed in Blender (blender/table.py) and written to table.json, sampled along u as
// chips.json is; at(u) reads it. The throw is the one thing in real time: its frames are in seconds, played once from
// where the button is on the screen into the baked path, which ends on the die's rest.
//
// Blender is Z-up, the kit Y-up: (x, y, z) there is (x, z, -y) here; a quaternion (w, x, y, z) there is (x, z, -y, w).

const KIT = '/models/kit/';
const DEG = Math.PI / 180;
const WHO = ['fighter', 'warlock', 'monk', 'bard'] as const;
// the old film's names for them; the fighter leads, and is Rook in the turn pill
export const NAMES: Record<(typeof WHO)[number], string> = { fighter: 'Rook', warlock: 'Mira', monk: 'Bram', bard: 'Tess' };
// the throw leaves the button and has joined its baked path by this many seconds in
const JOIN = 0.45;
// the camera keeps the party, the die and the sack this far inside the frame's edge (a part of half the frame) on a
// window narrower than Blender's (1600 by 760)
const FIT = 0.86;
// and from u 10 the frame's top edge meets the grown land no farther than this from the look point (island metres;
// the land reaches about 33 m out behind the camp, less toward its corners)
const REACH = 18;

type Track = number[];
type Clips = Record<string, { w: Track; t: Track }>;
type V3 = [number, number, number];
type Q4 = [number, number, number, number];
interface Figure { x: Track; y: Track; z: Track; yaw: Track; shown: Track; clips: Clips }
interface Monster { x: Track; y: Track; z: Track; qw: Track; qx: Track; qy: Track; qz: Track; size: Track; sockets: Track; clips: Clips }
interface Pose3 { at: V3; q: Q4; scale: number }
export interface TableFile {
  per_u: number; span: [number, number];
  files: { goblin: string; sack: string; skeleton: string; party: Record<string, string>; die: string; land: string };
  scroll: {
    goblin: { x: Track; y: Track; z: Track; yaw: Track; shown: Track };
    clips: Clips;
    sack: { full: Track; x: Track; y: Track; z: Track; qw: Track; qx: Track; qy: Track; qz: Track };
    party: Record<string, Figure>;
    monsters: Monster[];
    land: { s: Track };
    die: { x: Track; y: Track; z: Track; qw: Track; qx: Track; qy: Track; qz: Track; scale: Track; shown: Track };
  };
  camera: { look: { x: Track; y: Track; z: Track }; d: Track; el: Track; az: Track };
  table: {
    squares: Record<string, { at: V3 }>;
    lane: { steps: [number, number][] };
    sack: { at: [number, number] };
    // the shove's tumble: the die's pose every 0.002 of u through `span` (scroll.die has it 100 a unit)
    die: { roll: { span: [number, number]; samples: { u: number; at: V3; q: Q4 }[] } };
    land: {
      pieces: { slot: string; variant: string; at: V3; yaw: number; scale: number; pop: [number, number]; tint?: V3 }[];
      /** its grass and flowers, a line each (kit.ts sown): readTable puts them with the pieces */
      meadow?: string[];
      cleared: { slot: string; variant: string; at: V3 }[];
      cleared_shrink: [number, number];
    };
  };
  throw: { fps: number; seconds: number; frames: (Pose3 & { t: number })[]; rest: Pose3 };
  cues: {
    freeze: { grey_in: [number, number]; grey_out: [number, number] };
    pill: { appear: number; throw: number; shows_20: number; reset_below: number };
    damage: { show: [number, number]; anchor: V3 };
    strike: { impact: number };
    captions: { text: string; show: [number, number] }[];
  };
}

export const readTable = async () => {
  const file = (await fetch(`${KIT}table.json`).then((r) => r.json())) as TableFile;
  file.table.land.pieces.push(...sown(file.table.land.meadow));
  return file;
};

/** What the kit must merge apart for the beat (kit.ts batch): the pieces the land clears. */
export function apartOf(file: TableFile): Apart {
  const cleared = file.table.land.cleared;
  return (piece) => {
    const x = piece.position.x, y = -piece.position.z;
    return cleared.some((c) => c.slot === piece.userData.slot && Math.abs(c.at[0] - x) < 0.01 && Math.abs(c.at[1] - y) < 0.01) ? 'cleared' : '';
  };
}

export interface Table {
  /** the party, the skeletons, the sack, the goblin (after chips.at has set him), the land and the die's throw at u.
   *  `p`: where the performance is (act.ts): everyone acted is read there, the land at the further on of the two.
   *  The beat's other calls (still, grey, after) are given p. `play`: its clock. Where it has put p somewhere without
   *  playing there, whoever is on the table hops over, and the die is not thrown for it: it has been */
  at(u: number, dt: number, reduced: boolean, p?: number, play?: Act | null): void;
  /** the performance may not pass this u yet: the die is still to be thrown */
  gate(): number;
  /** the party, once loaded: figures act.ts keeps from snapping */
  figures(): THREE.Object3D[];
  /** the seconds of playing each sample of the beat is worth, from u 8 (act.ts) */
  secs: Float32Array;
  /** the least each can be gone through in (pace.ts); the party's part of it is known once it has loaded */
  least: Float32Array;
  /** the camera from the dock framing the page ended Beat 2 on (`from`) into the beat's own track, kept wide enough
   *  for the window; written into `out` */
  camera(u: number, from: Pose, aspect: number, out: Pose): void;
  /** the clocks of everything but the goblin and the die stand still: the freeze */
  still(u: number): boolean;
  /** how far into the pencil the island is, 0 to 1 */
  grey(u: number): number;
  /** after the blockout and the chips have had the frame, and the camera its last turn: the goblin's visibility, the
   *  die, the fire's light, the pencil's paper, where the names and the number go */
  after(u: number, look: { night: number; rain: number; snow: number } | null, cam: THREE.PerspectiveCamera, dt?: number, play?: Act | null): void;
  /** between the mixers and act.ts's last word on their bones: what the party does of itself (alive.ts), and what there is to
   *  see for the goblin and the skeletons (chips.ts) */
  alive(u: number, dt: number, on: boolean, look: { rain: number; snow: number } | null, cam: THREE.Camera): void;
  /** the pencil's own lines, over the frame just drawn (the freeze only) */
  ink(gl: THREE.WebGLRenderer, cam: THREE.Camera): void;
  /** the party, the land, its dressing and the die: loaded once, after the entrance; their shaders warmed */
  load(gl: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.Camera): Promise<void>;
  loaded: boolean;
}

// ---------------------------------------------------------------------------------------------------------------
// the pencil (blockout.ts's look on the real meshes): paper where a facet faces the light, straight strokes laid
// across it where it does not, the darkest crossed; drawn by `uPencil` over whatever the material made of it

const PENCIL = { uPencil: { value: 0 }, uPaper: { value: new THREE.Color() }, uLead: { value: new THREE.Color(0.3, 0.3, 0.3) }, uPcScale: { value: 1 } };
// by night the page is dark, and the pencil is drawn light on it (as the site's own lines are)
const LEAD = { day: { lead: new THREE.Color(0.3, 0.3, 0.3), line: new THREE.Color(LINE) }, night: { lead: new THREE.Color(0.62, 0.64, 0.7), line: new THREE.Color(0.82, 0.83, 0.86) } };
const PENCIL_VERTEX = /* glsl */ `
  {
    vec4 pcW = vec4(transformed, 1.0);
    #ifdef USE_BATCHING
      pcW = batchingMatrix * pcW;
    #endif
    #ifdef USE_INSTANCING
      pcW = instanceMatrix * pcW;
    #endif
    vPcW = (modelMatrix * pcW).xyz;
  }
`;
const PENCIL_PARS = /* glsl */ `
  uniform float uPencil; uniform vec3 uPaper; uniform vec3 uLead; uniform float uPcScale;
  varying vec3 vPcW;
  float pcStrokes(vec3 p, vec3 across, float perMetre) {
    float v = dot(p, across) * perMetre;
    return 1.0 - smoothstep(0.45, 1.1, abs(fract(v) - 0.5) / max(fwidth(v), 1e-4));
  }
`;
// the facet's own normal, from how its place changes across the pixel; the light is blockout's, turned half round
// with the kit (Stage.tsx)
const PENCIL_FRAGMENT = /* glsl */ `
  if (uPencil > 0.0) {
    vec3 pcN = normalize(cross(dFdx(vPcW), dFdy(vPcW)));
    float pcLit = dot(pcN, normalize(vec3(0.52, 0.74, -0.42)));
    vec3 pcP = vPcW / uPcScale;
    float pcInk = (1.0 - step(0.3, pcLit)) * pcStrokes(pcP, vec3(0.62, 0.74, 0.26), 7.0);
    pcInk = max(pcInk, (1.0 - step(-0.15, pcLit)) * pcStrokes(pcP, vec3(-0.55, 0.7, 0.45), 7.0));
    gl_FragColor.rgb = mix(gl_FragColor.rgb, mix(uPaper, uLead, pcInk * 0.6), uPencil);
  }
`;
// (a smooth figure's own turn, not its small triangles': kit.ts figure)
const PENCIL_SMOOTH = PENCIL_FRAGMENT.replace('normalize(cross(dFdx(vPcW), dFdy(vPcW)))', 'inverseTransformDirection(nonPerturbedNormal, viewMatrix)');
// (the skeletons: their sockets and the hollows between their bones are painted, so the darker the paint the more lead)
const boned = (m: THREE.Material) => !!m.userData.figure && m.name.startsWith('skeleton');
const PENCIL_BONED = PENCIL_SMOOTH.replace('pcInk * 0.6', 'max(pcInk * 0.6, 1.0 - smoothstep(0.02, 0.16, dot(diffuseColor.rgb, vec3(0.333))))');
// (the grass and the flowers: paper cut to their shape, with lead where they are painted dark)
const leafy = (m: THREE.Material) => m.name.startsWith('plant_');
const PENCIL_LEAFY = 'if (uPencil > 0.0) gl_FragColor.rgb = mix(gl_FragColor.rgb, mix(uPaper, uLead, 0.5 * (1.0 - smoothstep(0.03, 0.22, dot(diffuseColor.rgb, vec3(0.333))))), uPencil);';
const pencilled = new WeakSet<THREE.Material>();
function pencilOn(m: THREE.Material) {
  const any = m as THREE.MeshStandardMaterial & { isMeshBasicMaterial?: boolean; isMeshLambertMaterial?: boolean; isMeshPhongMaterial?: boolean };
  if (pencilled.has(m) || !(any.isMeshStandardMaterial || any.isMeshBasicMaterial || any.isMeshLambertMaterial || any.isMeshPhongMaterial)) return;
  pencilled.add(m);
  const before = m.onBeforeCompile, key = m.customProgramCacheKey;
  m.onBeforeCompile = (shader, renderer) => {
    before.call(m, shader, renderer);
    Object.assign(shader.uniforms, PENCIL);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPcW;')
      .replace('#include <project_vertex>', `#include <project_vertex>\n${PENCIL_VERTEX}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${PENCIL_PARS}`)
      .replace('#include <dithering_fragment>', `#include <dithering_fragment>\n${leafy(m) ? PENCIL_LEAFY : boned(m) ? PENCIL_BONED : m.userData.figure ? PENCIL_SMOOTH : PENCIL_FRAGMENT}`);
  };
  m.customProgramCacheKey = () => `${key.call(m)}|pencil${leafy(m) ? '-leafy' : boned(m) ? '-boned' : m.userData.figure ? '-smooth' : ''}`;
  m.needsUpdate = true;
}

// ---------------------------------------------------------------------------------------------------------------
// the land's dressing: one merged mesh a material (kit.ts batch), each vertex knowing its piece's place (`anchor`),
// its life (life.ts: the wind) and its pop range in how far the land has grown (`pop`), so the shader grows every piece as
// the ground reaches it. Pieces of the land have nothing to paint: they are always past the entrance's front

export const LAND = { uLandS: { value: 1 } };
const GROW = /* glsl */ `
  {
    float grS = pop.y > pop.x ? smoothstep(pop.x, pop.y, uLandS) : 1.0;
    transformed = mix(transformed, anchor.xyz + (transformed - anchor.xyz) * grS, anchor.w);
  }
`;
const GROW_PARS = /* glsl */ `
  #define LAND_GROWS
  attribute vec4 anchor;
  attribute vec2 pop;
  uniform float uLandS;
  const float uFront = -100.0;
  float rvCoord(vec3 p) { return 0.0; }
`;
const LIFE_VERTEX = lifeVertex(1.8);
function growOn(m: THREE.Material) {
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, LAND, LIFE);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${GROW_PARS}${LIFE_PARS}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${GROW}${LIFE_VERTEX}`);
  };
  m.customProgramCacheKey = () => 'grow';
}
// the land itself is tiles (blender/floor_v5.py): each lies under the map till the land has grown as far as it (_rise.x), then
// comes up its way (_rise.z, metres) and is there by _rise.y. One that has not started is folded into a point, for the map pales
// out far behind the camp and would show it lying there
const RISE = /* glsl */ `
  transformed.y -= _rise.z * (1.0 - smoothstep(_rise.x, _rise.y, uLandS));
  transformed *= step(_rise.x, uLandS);
`;
const RISE_PARS = /* glsl */ `
  attribute vec3 _rise;
  uniform float uLandS;
`;
function riseOn(m: THREE.Material) {
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, LAND);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${RISE_PARS}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${RISE}`);
  };
  m.customProgramCacheKey = () => 'rise';
}

// ---------------------------------------------------------------------------------------------------------------
// the pencil's lines: the island drawn once more in its facets' turns and its depth (the goblin and the die marked),
// then a line wherever the turn breaks by more than about 25 degrees (blockout's sketch threshold) or the depth
// steps; the goblin and the die get an outline but none across them, nor the skeletons, whose bones are no wider than
// the lines

// as the mesh moves in its own shader: the land rises, its dressing grows and sways, the island's merged pieces sway (kit.ts gives
// them `life`), the rest only skin and morph, a smooth figure in its own turns; the goblin and the die are the mask
type InkKind = 'rise' | 'grow' | 'life' | 'plain' | 'smooth' | 'mask';
/** `cut`: the picture a plant's cards are cut out by */
function inkMaterial(kind: InkKind, cut?: THREE.Texture) {
  const m = new THREE.MeshNormalMaterial({ flatShading: kind !== 'smooth' && !cut, side: cut ? THREE.DoubleSide : THREE.FrontSide });
  const moves = kind === 'rise' ? RISE : kind === 'grow' ? `${GROW}${LIFE_VERTEX}` : kind === 'life' ? LIFE_VERTEX : '';
  const pars = kind === 'rise' ? RISE_PARS : kind === 'grow' ? `${GROW_PARS}${LIFE_PARS}` : kind === 'life' ? `attribute vec4 anchor;\nconst float uFront = -100.0;\nfloat rvCoord(vec3 p) { return 0.0; }\n${LIFE_PARS}` : '';
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, LAND, LIFE, cut && { tCut: { value: cut } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${pars}\nvarying float vInkZ;${cut ? '\nvarying vec2 vInkUv;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${moves}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\nvInkZ = -mvPosition.z;${cut ? '\nvInkUv = uv;' : ''}`);
    if (cut) shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);'); // as chips.ts lights them
    shader.fragmentShader = `varying float vInkZ;${cut ? '\nvarying vec2 vInkUv;\nuniform sampler2D tCut;' : ''}\n${shader.fragmentShader}`.replace(
        'gl_FragColor = vec4( normalize( normal ) * 0.5 + 0.5, diffuseColor.a );',
        `${cut ? 'if (texture2D(tCut, vInkUv).a < 0.5) discard;\n' : ''}gl_FragColor = vec4(${kind === 'mask' ? 'vec3(0.0)' : 'normalize(normal) * 0.5 + 0.5'}, 1.0 / (1.0 + vInkZ));\nreturn;`,
      );
  };
  m.customProgramCacheKey = () => `ink-${kind}${cut ? '-cut' : ''}`;
  return m;
}
const INK_FRAGMENT = /* glsl */ `
  uniform sampler2D tInk;
  uniform vec2 uStep;
  uniform float uAmount;
  uniform vec3 uColor;
  varying vec2 vUv;
  float inHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float inNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(inHash(i), inHash(i + vec2(1.0, 0.0)), f.x), mix(inHash(i + vec2(0.0, 1.0)), inHash(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  bool inMasked(vec4 c) { return c.r + c.g + c.b < 0.05; }
  float inEdge(vec4 c, vec2 at) {
    vec4 q = texture2D(tInk, at);
    if (inMasked(q)) return 1.0;
    float near = max(c.a, q.a);
    if (near <= 0.0) return 0.0;
    float e = smoothstep(0.015, 0.04, abs(c.a - q.a) / near);
    return max(e, smoothstep(0.08, 0.2, 1.0 - dot(c.rgb * 2.0 - 1.0, q.rgb * 2.0 - 1.0)));
  }
  void main() {
    // the hand wobbles: each line is looked for a little off where it lies, by a slow noise over the screen
    vec2 at = vUv + (vec2(inNoise(gl_FragCoord.xy * 0.04), inNoise(gl_FragCoord.yx * 0.04 + 7.0)) - 0.5) * 2.0 * uStep;
    vec4 c = texture2D(tInk, at);
    if (inMasked(c)) discard;
    float e = max(max(inEdge(c, at + vec2(uStep.x, 0.0)), inEdge(c, at - vec2(uStep.x, 0.0))),
                  max(inEdge(c, at + vec2(0.0, uStep.y)), inEdge(c, at - vec2(0.0, uStep.y))));
    gl_FragColor = vec4(uColor, e * uAmount);
  }
`;

// ---------------------------------------------------------------------------------------------------------------

const lerpAt = (tr: Track, f: number) => {
  const i = Math.min(Math.floor(f), tr.length - 2), k = f - i;
  return tr[i] + (tr[i + 1] - tr[i]) * k;
};

export function createTable(built: Built, chips: Chips, file: TableFile, plan: Plan, size: number, mixers: THREE.AnimationMixer[]): Table {
  const root = built.root;
  const loader = new GLTFLoader();
  const perU = file.per_u, [U0, U1] = file.span;
  const fOf = (u: number) => (Math.min(Math.max(u, U0), U1) - U0) * perU;
  const kit = (x: number, y: number, z: number, out: THREE.Vector3) => out.set(x, z, -y);
  const quat = (w: number, x: number, y: number, z: number, out: THREE.Quaternion) => out.set(x, z, -y, w).normalize();
  const C = file.cues, FREEZE = C.freeze;
  const HOLD: [number, number] = [FREEZE.grey_in[0], FREEZE.grey_out[1]];
  PENCIL.uPcScale.value = size;

  const loopsOf = (slot: string) => {
    const s = plan.manifest.slots[slot];
    return new Set((s?.variants[s.default]?.clips ?? []).filter((c) => c.loop).map((c) => c.name));
  };
  const timeOf = (a: THREE.AnimationAction, t: number, loop: boolean) => {
    const long = a.getClip().duration;
    return loop ? ((t % long) + long) % long : Math.min(Math.max(t, 0), long - 1e-4);
  };
  const S = file.scroll;
  // what each sample is worth in seconds of playing (act.ts): the most any clip of anyone's moves on over it, at
  // ACTING times the speed it was keyed at
  const ACTING = 1.15;
  const secs = new Float32Array(S.goblin.x.length - 1), least = new Float32Array(secs.length);
  // (mended before anything is read off them: pace.ts)
  for (const c of [S.clips, ...WHO.map((w) => S.party[w].clips), ...S.monsters.map((m) => m.clips)]) mend(c);
  face(S.goblin, S.clips, ['scurry']);
  travel(S.goblin, least);
  for (const w of WHO) travel(S.party[w], least);
  const paced = (idle: string) => (name: string) => (name === idle ? 0 : 1 / ACTING);
  worth(S.clips, secs, paced('idle_alive'));
  for (const who of WHO) worth(S.party[who].clips, secs, paced('idle'));
  for (const m of S.monsters) worth(m.clips, secs, paced('idle'));

  // ---- what of the island the beat changes: the pieces the land clears (shrinking into their feet), merged apart by kit.ts
  const cleared: { mesh: THREE.Mesh; was: Float32Array; anchor: THREE.BufferAttribute }[] = [];
  root.traverse((o) => {
    if (o.userData.apart === 'cleared') {
      const mesh = o as THREE.Mesh, p = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
      cleared.push({ mesh, was: Float32Array.from(p.array as Float32Array), anchor: mesh.geometry.getAttribute('anchor') as THREE.BufferAttribute });
    }
  });
  let clearedK = 1;

  // ---- on a portrait window the turned camera (see TURN) looks past a few plants standing between it and the
  // party: while it is turned they shrink into their feet, as the cleared ones do. Which ones is found for the window
  // (shape) from the pieces' places and heights in the files; their vertices in the merged meshes when first needed
  const TUCK: [number, number] = [9.3, 9.6];
  const spot = (x: number, z: number) => `${x.toFixed(3)}|${z.toFixed(3)}`;
  const plants = (() => {
    const out: { key: string; at: THREE.Vector3; top: number }[] = [];
    const add = (slot: string, variant: string | undefined, pos: V3, scale = 1) => {
      const s = plan.manifest.slots[slot], vr = s?.variants[variant ?? s.default];
      if (!vr || !/^(pine|hero_tree|bush|grass|flowers)$/.test(slot)) return;
      out.push({ key: spot(pos[0], -pos[1]), at: new THREE.Vector3(-pos[0] * size, pos[2] * size, pos[1] * size), top: (vr.bounds?.[5] ?? 1) * scale * size });
    };
    for (const i of plan.layout.instances) add(i.slot, i.variant, i.pos, i.scale);
    for (const p of file.table.land.pieces) add(p.slot, p.variant, p.at, p.scale);
    return out;
  })();
  const tucked = new Set<string>();
  const lens = new THREE.PerspectiveCamera(32, 1, 0.1, 200);
  type Tuck = { p: THREE.BufferAttribute; idx: number[]; was: Float32Array; a: THREE.Vector3 };
  const tucks = new Map<string, Tuck[]>();
  let tuckK = 0, tuckSeen = 0, tuckNew = false;
  /** shrink the tucked plants k of the way into their feet (and every other one back to whole) */
  const tuck = (k: number) => {
    const meshes: THREE.Mesh[] = [];
    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh && m.geometry.getAttribute('anchor') && m.userData.apart !== 'cleared') meshes.push(m);
    });
    if (meshes.length !== tuckSeen) {
      // the land's dressing has come in since: put back what was moved, and look again
      for (const list of tucks.values())
        for (const { p, idx, was } of list) {
          idx.forEach((i, j) => p.setXYZ(i, was[j * 3], was[j * 3 + 1], was[j * 3 + 2]));
          p.needsUpdate = true;
        }
      tucks.clear();
    }
    tuckSeen = meshes.length;
    for (const key of tucked)
      if (!tucks.has(key)) {
        const list: Tuck[] = [];
        for (const m of meshes) {
          const an = m.geometry.getAttribute('anchor') as THREE.BufferAttribute, p = m.geometry.getAttribute('position') as THREE.BufferAttribute;
          const idx: number[] = [];
          for (let i = 0; i < an.count; i++) if (spot(an.getX(i), an.getZ(i)) === key) idx.push(i);
          if (!idx.length) continue;
          const was = new Float32Array(idx.length * 3);
          idx.forEach((i, j) => was.set([p.getX(i), p.getY(i), p.getZ(i)], j * 3));
          list.push({ p, idx, was, a: new THREE.Vector3(an.getX(idx[0]), an.getY(idx[0]), an.getZ(idx[0])) });
        }
        tucks.set(key, list);
      }
    for (const [key, list] of tucks) {
      const s = tucked.has(key) ? 1 - k : 1;
      for (const { p, idx, was, a } of list) {
        idx.forEach((i, j) => p.setXYZ(i, a.x + (was[j * 3] - a.x) * s, a.y + (was[j * 3 + 1] - a.y) * s, a.z + (was[j * 3 + 2] - a.z) * s));
        p.needsUpdate = true;
      }
      if (!tucked.has(key)) tucks.delete(key);
    }
  };
  let portrait = false;

  // ---- the goblin: every clip he has, as chips.ts set them up (stepped, never played); his idle keeps the time
  // chips.ts gives it (its own clock on top), so the hand-over at u 8 does not jump
  const { node: goblin, mixer: goblinMixer, clips: rigClips } = built.goblin;
  const goblinActs = rigClips.map((c) => ({ name: c.name, a: goblinMixer.clipAction(c) }));
  strain(S.clips, (name) => {
    const clip = rigClips.find((c) => c.name === name);
    return clip && { clip, rate: 1 };
  }, least);
  const theirs: Of = (name) => {
    const clip = chips.monsters[0]?.acts[MON_CLIPS.indexOf(name as (typeof MON_CLIPS)[number])]?.getClip();
    return clip && { clip, rate: 1 };
  };
  for (const m of S.monsters) strain(m.clips, theirs, least);
  const goblinLoops = new Set(['idle_alive', 'walk', 'haul_rope', 'walk_shield', 'climb', 'haul_cloud', 'scurry', 'drag_sack']);
  const sack = root.children.find((o) => o.userData.slot === 'sack');
  const sackShapes: THREE.Mesh[] = [];
  sack?.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh && mesh.morphTargetDictionary?.full !== undefined) sackShapes.push(mesh);
  });
  let fireLamp: THREE.PointLight | undefined;
  root.children.find((o) => o.userData.slot === 'campfire')?.traverse((o) => {
    if ((o as THREE.PointLight).isPointLight) fireLamp = o as THREE.PointLight;
  });
  const skelLoops = loopsOf('skeleton');

  // ---- the pencil goes on everything the island has now (the fire's embers included) but the goblin and what he
  // carries; what comes later is given it as it arrives. Before the first frame, so no shader is built twice
  const pencil = (o: THREE.Object3D, skip: THREE.Object3D[] = []) =>
    o.traverse((c) => {
      const mesh = c as THREE.Mesh;
      if (!mesh.isMesh) return;
      for (let p: THREE.Object3D | null = c; p; p = p.parent) if (skip.includes(p)) return;
      for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) pencilOn(m);
    });
  pencil(root, [goblin]);
  // what draws itself has no pencil: it is put away in the freeze. The fire's embers and smoke draw their own
  // (fire.ts), from the same uniforms, so they hold still in it
  const drawsItself: THREE.Object3D[] = [];
  root.traverse((o) => {
    const material = (o as THREE.Mesh).material as THREE.ShaderMaterial;
    if (!(o as THREE.Mesh).isMesh || !material.isShaderMaterial) return;
    if (material.uniforms.uPencil) Object.assign(material.uniforms, PENCIL);
    else drawsItself.push(o);
  });

  // ---- loaded later: the party, the land and its dressing, the die
  type Member = { who: (typeof WHO)[number]; holder: THREE.Group; acts: { name: string; a: THREE.AnimationAction; loop: boolean }[]; plateFrom: number;
    /** how far it is there: it is set down small and grows, and goes as it came */
    here: number;
    alive: Alive;
    /** seconds its idle has run on by itself, at a pace of its own and from a place of its own in it */
    idle(): number };
  const party: Member[] = [];
  const figures: THREE.Object3D[] = [];
  let land: THREE.Mesh | null = null;
  let dressing: THREE.Group | null = null;
  let firstPop = Infinity;
  let die: THREE.Group | null = null;

  // ---- the throw: not a function of u. Fired once by the Roll button from u 11.2, and by nothing else: the story
  // waits at 11.5 for it (gate). Landed at once on a page that opens (or jumps) past 11.5, when the scroll goes on
  // into the room without it, and under reduced motion as the scroll passes 11.5; undone below 11.2
  const TH = file.throw;
  let throwT = -1, landed = false, asked = false, prevU = NaN, seenJumps = -1;
  bridge.roll = () => (asked = true);
  bridge.captions = C.captions;
  const frame0 = new THREE.Vector3(), start = new THREE.Vector3(), off = new THREE.Vector3();
  // ---- the shove's tumble (u, not time): the file's fine samples, the last running on to the rest the scroll holds
  // from the roll's end
  const ROLL = (() => {
    const R0 = file.table.die.roll, D = S.die, e = fOf(R0.span[1]), E = (tr: Track) => lerpAt(tr, e);
    return [...R0.samples, { u: R0.span[1], at: [E(D.x), E(D.y), E(D.z)] as V3, q: [E(D.qw), E(D.qx), E(D.qy), E(D.qz)] as Q4 }];
  })();
  const ROLL_STEP = ROLL[1].u - ROLL[0].u;

  // ---- clocks: the party's and the skeletons' idles run on while the scroll rests, but not past the goblin's
  // stretch (u 8) going back, and not in the freeze
  let idleClock = 0;
  let packed = false; // the visitor had put the skeletons away when the beat began: they stand up again at u 8

  const v = new THREE.Vector3(), v2 = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion();
  const col = new THREE.Color();
  const right = new THREE.Vector3(), back = new THREE.Vector3(), upV = new THREE.Vector3(0, 1, 0);
  const keyPoints: THREE.Vector3[] = (() => {
    // what must stay in frame (island metres, then the page's world): the party where they stand and where the
    // fighter strikes from, at their feet and at head height, the die where it lands on 1 and where it comes to rest
    // on 20 (its foot and its top), and the sack
    const T = file.table, pts: V3[] = [], D = file.scroll.die, last = D.x.length - 1;
    for (const w of WHO) pts.push([T.squares[w].at[0], T.squares[w].at[1], 0], [T.squares[w].at[0], T.squares[w].at[1], 1.6]);
    for (const [x, y] of T.lane.steps) pts.push([x, y, 0], [x, y, 1.6]);
    for (const [x, y] of [TH.rest.at, [D.x[last], D.y[last]]]) pts.push([x, y, 0], [x, y, 1.3]);
    pts.push([T.sack.at[0], T.sack.at[1], 0.5]);
    return pts.map(([x, y, z]) => new THREE.Vector3(-x * size, z * size, y * size));
  })();
  // on a portrait window the skeletons as well, where they stand as the freeze begins
  const tallPoints: THREE.Vector3[] = (() => {
    const f = fOf(FREEZE.grey_in[0]), R = (tr: Track) => lerpAt(tr, f);
    return [...keyPoints, ...S.monsters.flatMap((m) => [0, 1.3].map((z) => new THREE.Vector3(-R(m.x) * size, z * size, R(m.y) * size)))];
  })();

  /** the camera's track at u in the page's world (the kit turned half round and scaled: Stage.tsx), kept wide
   *  enough for the window and steep enough for the land */
  const look = new THREE.Vector3(), baked = new THREE.Vector3(), atDock: Pose = { look: new THREE.Vector3(), az: 0, el: 0, d: 1 };
  const fit = (el: number, az: number, d: number, aspect: number) => {
    // on a window narrower than Blender's: back along the view until the key points are inside
    back.set(Math.cos(el) * Math.sin(az), Math.sin(el), -Math.cos(el) * Math.cos(az));
    right.crossVectors(upV, back).normalize();
    v2.crossVectors(back, right); // the camera's up
    const tanV = Math.tan((32 * DEG) / 2) * FIT, tanH = tanV * aspect;
    let need = d;
    for (const p of aspect < 1 ? tallPoints : keyPoints) {
      const rx = p.x - look.x, ry = p.y - look.y, rz = p.z - look.z;
      const along = rx * back.x + ry * back.y + rz * back.z;
      need = Math.max(need, Math.abs(rx * right.x + ry * right.y + rz * right.z) / tanH + along, Math.abs(rx * v2.x + ry * v2.y + rz * v2.z) / tanV + along);
    }
    return need;
  };
  // on a portrait window the fit binds across: the camera turns this far round the camp (its long side then runs
  // more into the frame's depth, which a tall frame has room for), and the look moves to the key points' middle,
  // so it comes in closer; it looks down a little more, over the trees that side. It turns as the camera rises (u 9.4
  // to 10.4), after the run-in, and back by the laptop framing at u 13
  const TURN = 40 * DEG, TILT = 12 * DEG;
  const centre = (el: number, az: number, d: number, aspect: number) => {
    const tanV = Math.tan((32 * DEG) / 2), tanH = tanV * aspect;
    for (let i = 0; i < 4; i++) {
      d = fit(el, az, d, aspect); // sets back, right and v2 for this view
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (const p of tallPoints) {
        const rx = p.x - look.x, ry = p.y - look.y, rz = p.z - look.z;
        const z = d - (rx * back.x + ry * back.y + rz * back.z);
        const x = (rx * right.x + ry * right.y + rz * right.z) / (z * tanH), y = (rx * v2.x + ry * v2.y + rz * v2.z) / (z * tanV);
        [x0, x1, y0, y1] = [Math.min(x0, x), Math.max(x1, x), Math.min(y0, y), Math.max(y1, y)];
      }
      look.addScaledVector(right, ((x0 + x1) / 2) * tanH * d).addScaledVector(v2, ((y0 + y1) / 2) * tanV * d);
    }
  };
  // where the baked distance starts out again, to the laptop framing
  const outFrom = (() => {
    const D = file.camera.d;
    let i = D.length - 1;
    while (i > 0 && D[i - 1] < D[i] - 1e-6) i--;
    return U0 + i / perU;
  })();
  const track = (u: number, aspect: number, out: Pose) => {
    const f = fOf(u), R = (tr: Track) => lerpAt(tr, f), K = file.camera;
    look.set(-R(K.look.x) * size, R(K.look.z) * size, R(K.look.y) * size);
    const turn = aspect < 1 ? TURN * smoother(seg(u, 9.4, 10.4)) * (1 - smoother(seg(u, outFrom, U1))) : 0;
    const az = R(K.az) * DEG + turn, d0 = R(K.d) * size;
    let el = R(K.el) * DEG + (TILT * turn) / TURN;
    if (turn > 0) {
      baked.copy(look);
      centre(el, az, d0, aspect);
      look.lerp(baked, 1 - turn / TURN);
    }
    let d = fit(el, az, d0, aspect);
    // once the land has grown, the frame's top edge must meet it well inside its far rim, however far back the
    // window put the camera: the least tilt up (within 40 degrees) at which the top ray lands within REACH of the look
    // point, found by halving, so that it moves on smoothly with u (a degree at a time, it jumped a degree at once)
    const near = (s: number) => {
      const pitch = s - 16 * DEG, h = look.y + d * Math.sin(s);
      return pitch > 0 && h / Math.tan(pitch) - d * Math.cos(s) <= REACH * size;
    };
    let steep = el;
    if (!near(el)) {
      let lo = el, hi = el + 40 * DEG;
      for (let i = 0; i < 24; i++) {
        const mid = (lo + hi) / 2;
        if (near(mid)) hi = mid;
        else lo = mid;
      }
      steep = hi;
    }
    if (steep !== el) {
      el += (steep - el) * smooth(seg(u, 9.4, 10));
      d = fit(el, az, d0, aspect);
    }
    out.look.copy(look);
    out.az = az;
    out.el = el;
    out.d = d;
  };

  /** the track, with the page's own dock framing at u 8 eased into it: what differs between the two at u 8 is
   *  carried and let go by u 10 */
  const rawCamera = (u: number, from: Pose, aspect: number, out: Pose) => {
    track(U0, aspect, atDock);
    v.subVectors(from.look, atDock.look);
    const az = from.az - atDock.az, el = from.el - atDock.el, d = Math.log(from.d) - Math.log(atDock.d);
    track(u, aspect, out);
    const w = 1 - smoother(seg(u, U0, 10));
    out.look.addScaledVector(v, w);
    out.az += az * w;
    out.el += el * w;
    out.d *= Math.exp(d * w);
  };

  // The baked camera only ever tilts up, and comes in until it is held (then eases out to the laptop framing). What
  // the page lays over it (the tilt that keeps the land's far rim out of the top of the frame, the distance that
  // keeps the party, the die and the sack in) can turn it back for a while: the rim's need eases as the camera comes
  // in, and the tilt sank 0.2 degrees before the track's own rise took over (u 9.97 to 10.11 at 1920 by 911). So both
  // are made once for the window, every STEP of u: the tilt held wherever it would sink, the distance wherever it would
  // grow before the hold, each then averaged over SPAN of u either side (a function of u: no lag) so that the hold
  // starts and ends without a kink. Holding only raises the tilt and the distance, so the rim stays hidden and
  // everything stays in frame.
  const STEP = 0.005, SPAN = 8; // samples: 0.04 of u
  const shaped = { key: '', el: [] as number[], d: [] as number[] };
  // where the baked distance stops coming in (the hold before the ease out to the laptop)
  const inUntil = (() => {
    const D = file.camera.d;
    let i = 1;
    while (i < D.length && D[i] <= D[i - 1] + 1e-6) i++;
    return U0 + (i - 1) / perU;
  })();
  const averaged = (a: number[], i0: number, i1: number) => {
    const out = a.slice();
    for (let i = i0; i <= i1; i++) {
      const k = Math.min(SPAN, i - i0, i1 - i);
      let s = 0;
      for (let j = i - k; j <= i + k; j++) s += a[j];
      out[i] = s / (2 * k + 1);
    }
    return out;
  };
  const scratch: Pose = { look: new THREE.Vector3(), az: 0, el: 0, d: 1 };
  const shape = (from: Pose, aspect: number) => {
    const at: Pose = { look: from.look.clone(), az: from.az, el: from.el, d: from.d };
    const n = Math.round((U1 - U0) / STEP) + 1, el: number[] = [], d: number[] = [];
    for (let i = 0; i < n; i++) {
      rawCamera(U0 + i * STEP, at, aspect, scratch);
      el.push(scratch.el);
      d.push(scratch.d);
    }
    for (let i = 1; i < n; i++) el[i] = Math.max(el[i], el[i - 1]);
    const end = Math.round((inUntil - U0) / STEP);
    for (let i = end - 1; i >= 0; i--) d[i] = Math.max(d[i], d[i + 1]);
    shaped.el = averaged(el, 0, n - 1);
    shaped.d = averaged(d, 0, end);
    // on a portrait window, the plants that stand between the turned camera and the party, over its knees
    tucked.clear();
    tuckNew = true;
    if (aspect >= 1) return;
    lens.aspect = aspect;
    lens.updateProjectionMatrix();
    const rect = (a: THREE.Vector3, b: THREE.Vector3, half: number) => {
      // a's and b's places on the screen, widened by `half` (world) either side; and how far a is along the view
      const pa = a.clone().project(lens), pb = b.clone().project(lens), side = right.copy(upV).cross(back).normalize();
      const w = Math.abs(v2.copy(a).addScaledVector(side, half).project(lens).x - pa.x);
      return { x0: Math.min(pa.x, pb.x) - w, x1: Math.max(pa.x, pb.x) + w, y0: Math.min(pa.y, pb.y), y1: Math.max(pa.y, pb.y), z: -a.clone().applyMatrix4(lens.matrixWorldInverse).z };
    };
    for (let u = TUCK[0]; u <= outFrom; u += 0.05) {
      rawCamera(u, at, aspect, scratch);
      const f = (u - U0) / STEP;
      scratch.el = lerpAt(shaped.el, f);
      scratch.d = lerpAt(shaped.d, f);
      back.set(Math.cos(scratch.el) * Math.sin(scratch.az), Math.sin(scratch.el), -Math.cos(scratch.el) * Math.cos(scratch.az));
      lens.position.copy(scratch.look).addScaledVector(back, scratch.d);
      lens.lookAt(scratch.look);
      lens.updateMatrixWorld();
      const members = WHO.map((_, i) => {
        const [feet, head] = [keyPoints[i * 2], keyPoints[i * 2 + 1]];
        const r = rect(feet, head, 0.3 * size);
        r.y0 += (r.y1 - r.y0) * 0.3; // over the knees
        return r;
      });
      for (const p of plants) {
        if (tucked.has(p.key)) continue;
        const r = rect(p.at, v.copy(p.at).setY(p.at.y + p.top), 0.4 * p.top);
        if (members.some((m) => r.z < m.z && r.x0 < m.x1 && r.x1 > m.x0 && r.y0 < m.y1 && r.y1 > m.y0)) tucked.add(p.key);
      }
    }
  };

  const grey = (u: number) => smooth(seg(u, FREEZE.grey_in[0], FREEZE.grey_in[1])) * (1 - smooth(seg(u, FREEZE.grey_out[0], FREEZE.grey_out[1])));
  const still = (u: number) => u > HOLD[0] && u < HOLD[1];
  let shownAt8 = true;
  let wasOn = false;
  // how far on the land is shown, and was when the performance last skipped; whether the goblin was last on screen
  let farNow = U0, farWas = U0, seenHim = true, dieHere = 0;

  // ---- put somewhere by a skip (act.ts), a figure does not slide there: it hops, as a mini is moved on a table
  const hops = new Map<THREE.Object3D, { p: THREE.Vector3; q: THREE.Quaternion; s: number; at: THREE.Vector3; turn: THREE.Quaternion; size: number; t: number; long: number }>();
  const carry = (o: THREE.Object3D, dt: number, play: Act | null | undefined, hop = true) => {
    let h = hops.get(o);
    if (!h) hops.set(o, (h = { p: o.position.clone(), q: o.quaternion.clone(), s: o.scale.x, at: new THREE.Vector3(), turn: new THREE.Quaternion(), size: 1, t: 1, long: 1 }));
    if (play?.jumped) h.t = h.long;
    else if (play?.skipped) {
      h.at.copy(h.p);
      h.turn.copy(h.q);
      h.size = h.s;
      h.t = 0;
      h.long = Math.max(0.4, 0.58 * h.at.distanceTo(o.position)); // (at most 2.6 m/s at the middle of it)
    }
    if (h.t < h.long) {
      h.t += dt;
      const k = smooth(Math.min(1, h.t / h.long)), d = h.at.distanceTo(o.position);
      o.position.lerpVectors(h.at, o.position, k);
      if (hop) o.position.y += Math.min(0.4, 0.5 * d) * 4 * k * (1 - k);
      o.quaternion.slerpQuaternions(h.turn, o.quaternion, k);
      o.scale.setScalar(lerp(h.size, o.scale.x, k));
    }
    h.p.copy(o.position);
    h.q.copy(o.quaternion);
    h.s = o.scale.x;
  };

  // ---- what the beat gives off, on the same pools as his work before it (fx.ts), hung on where along it each is done
  const fx = chips.fx, cv = new THREE.Vector3();
  const hisAt = (name: string, t: number, from = U0) => U0 + reaches(S.clips[name], t, Math.round((from - U0) * perU)) / perU;
  const dust = (o: () => THREE.Object3D | null | undefined, n: number, size: number, up = 0.01) => () => {
    const at = o();
    if (at) fx.dust(cv.copy(at.position).setY(at.position.y + up), n, size, 0, 0);
  };
  const him = () => goblin, bag = () => sack, cube = () => die;
  const cues = new Cues([
    [hisAt('startle', 0.35), dust(him, 4, 0.05)],
    // into the sack, his legs after him; out of it again, and down
    [hisAt('dive_in', 0.1), dust(him, 6, 0.065)],
    [hisAt('dive_in', 20 / 24), dust(bag, 14, 0.11, 0.1)],
    [hisAt('dive_in', 1.35), dust(bag, 6, 0.08, 0.2)],
    [hisAt('climb_out', 0.15, 11.6), dust(bag, 9, 0.09, 0.2)],
    [hisAt('climb_out', 1.2, 11.6), dust(him, 7, 0.065)],
    // the die: his shoulder to it, over it goes, and it settles on 20
    [hisAt('shove', 0.1, 12.1), dust(him, 5, 0.06)],
    [C.pill.shows_20 - 0.245, dust(cube, 7, 0.08)],
    [12.33, dust(cube, 6, 0.08)],
    [12.445, () => { dust(cube, 12, 0.11)(); chips.camp.jolt(0.6); }],
    [hisAt('dive_in', 0.1, 12.3), dust(him, 6, 0.065)],
    [Math.min(hisAt('dive_in', 20 / 24, 12.3) || 13, 12.6), dust(bag, 12, 0.11, 0.1)],
    // the blow, and what it leaves of the one it lands on
    [C.strike.impact, () => {
      const at = chips.monsters[0]?.holder.position;
      if (!at) return;
      fx.flash(cv.copy(at).setY(at.y + 0.7), '#ffe2a6', 2.4, 0.4, 1);
      fx.sparks(cv, 34, 2.8);
      fx.dust(cv.setY(at.y + 0.01), 6, 0.08, 0.3, -0.2);
    }],
    [12.74, dust(() => chips.monsters[0]?.holder, 14, 0.12)],
    // the party's feet as they run in, and each one's heels as it pulls up
    ...WHO.flatMap((who, i): [number, () => void][] => {
      const P = S.party[who], from = P.shown.findIndex((x) => x > 0.5), o = () => party[i]?.holder, list: [number, () => void][] = [];
      const lap = 0.25; // (a stride of the run is half a second: a foot comes down every half of that)
      for (let f = Math.max(from, 0); f < P.clips.run.w.length - 1; f++)
        if (P.clips.run.w[f] > 0.5 && Math.floor(P.clips.run.t[f] / lap) !== Math.floor(P.clips.run.t[f + 1] / lap)) list.push([U0 + (f + 1) / perU, dust(o, 2, 0.05)]);
      const pull = reaches(P.clips.pull_up, 0.12);
      list.push([U0 + pull / perU, dust(o, 6, 0.075)], [U0 + pull / perU + 0.03, dust(o, 6, 0.085)], [U0 + pull / perU + 0.07, dust(o, 4, 0.07)]);
      return list;
    }),
  ]);
  // (the die in its throw: where its frames first bring it down to the turf, and again as it comes to rest)
  // (and the dents it leaves in the dust: where it lay on its 1, and where it lies on its 20)
  const thrown = (() => {
    const list: [number, () => void][] = [], F = TH.frames;
    F.forEach((f, i) => {
      if (i && F[i - 1].at[2] > TH.rest.at[2] + 0.12 && f.at[2] <= TH.rest.at[2] + 0.12) {
        list.push([i / TH.fps, () => { dust(cube, 12, 0.1)(); chips.camp.jolt(0.7); }]);
      }
    });
    list.push([TH.seconds - 0.12, dust(cube, 5, 0.07)]);
    return new Cues(list);
  })();

  /** everything the beat added hidden: below u 8, or until it has loaded */
  const off8 = () => {
    if (land) land.visible = false;
    if (dressing) dressing.visible = false;
    for (const m of party) m.holder.visible = false;
    if (die) die.visible = false;
    bridge.plates = [];
    bridge.damage = null;
    bridge.die = null;
  };

  const inkColour = new THREE.Color(LINE);
  const ink = (() => {
    const inks = { rise: inkMaterial('rise'), grow: inkMaterial('grow'), life: inkMaterial('life'), plain: inkMaterial('plain'), smooth: inkMaterial('smooth'), mask: inkMaterial('mask') };
    const cuts = new Map<string, THREE.Material>();
    let rt: THREE.WebGLRenderTarget | null = null;
    const quad = new THREE.Mesh(
      new THREE.PlaneGeometry(2, 2),
      new THREE.ShaderMaterial({
        uniforms: { tInk: { value: null }, uStep: { value: new THREE.Vector2() }, uAmount: { value: 0 }, uColor: { value: inkColour } },
        vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: INK_FRAGMENT,
        transparent: true, depthTest: false, depthWrite: false,
      }),
    );
    quad.frustumCulled = false;
    const flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const size2 = new THREE.Vector2(), clear = new THREE.Color();
    const swapped: { mesh: THREE.Mesh; material: THREE.Material | THREE.Material[] }[] = [];
    const hidden: THREE.Object3D[] = [];
    return (gl: THREE.WebGLRenderer, cam: THREE.Camera, amount: number) => {
      gl.getDrawingBufferSize(size2);
      if (!rt || rt.width !== size2.x || rt.height !== size2.y) {
        rt?.dispose();
        rt = new THREE.WebGLRenderTarget(size2.x, size2.y, { type: THREE.HalfFloatType });
      }
      // every mesh of the island in its turn and depth, the goblin and the die marked
      swapped.length = 0;
      hidden.length = 0;
      const colour = [goblin, ...(die ? [die] : [])];
      root.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        if ((mesh.material as THREE.ShaderMaterial).isShaderMaterial || mesh.userData.lens || mesh.userData.apart === 'low') {
          // what draws itself has no turn or depth to give, a lens is seen through, and the low grass outlined blade by blade is a scribble
          if (mesh.visible) hidden.push(mesh);
          mesh.visible = false;
          return;
        }
        let marked = false;
        for (let p: THREE.Object3D | null = o; p && !marked; p = p.parent) marked = colour.includes(p);
        swapped.push({ mesh, material: mesh.material });
        const g = mesh.geometry;
        if (leafy(mesh.material as THREE.Material)) {
          const kind = g.getAttribute('pop') ? 'grow' : 'life';
          if (!cuts.has(kind)) cuts.set(kind, inkMaterial(kind, (mesh.material as THREE.MeshStandardMaterial).map!));
          mesh.material = cuts.get(kind)!;
          return;
        }
        mesh.material = marked || boned(mesh.material as THREE.Material) ? inks.mask : g.getAttribute('_rise') ? inks.rise : g.getAttribute('pop') ? inks.grow : g.getAttribute('life') ? inks.life : (mesh.material as THREE.Material).userData.figure ? inks.smooth : inks.plain;
      });
      const autoUpdate = gl.shadowMap.autoUpdate, autoClear = gl.autoClear, alpha = gl.getClearAlpha();
      gl.getClearColor(clear);
      gl.shadowMap.autoUpdate = false;
      gl.setRenderTarget(rt);
      gl.setClearColor(0x8080ff, 0);
      gl.clear();
      gl.render(root, cam);
      gl.setRenderTarget(null);
      gl.setClearColor(clear, alpha);
      for (const s of swapped) s.mesh.material = s.material;
      for (const o of hidden) o.visible = true;
      // the lines over the frame
      const m = quad.material as THREE.ShaderMaterial;
      m.uniforms.tInk.value = rt.texture;
      const px = Math.max(1, gl.getPixelRatio() * 0.75);
      m.uniforms.uStep.value.set(px / size2.x, px / size2.y);
      m.uniforms.uAmount.value = amount;
      gl.autoClear = false;
      gl.render(quad, flat);
      gl.autoClear = autoClear;
      gl.shadowMap.autoUpdate = autoUpdate;
    };
  })();

  const t: Table = {
    loaded: false,

    async load(gl, scene, cam) {
      const files = new Map<string, Promise<THREE.Group>>();
      const sceneOf = (name: string) => {
        if (!files.has(name)) files.set(name, loader.loadAsync(KIT + name).then((g) => g.scene));
        return files.get(name)!;
      };
      const [landFile, dieFile, ...members] = await Promise.all([
        loader.loadAsync(KIT + file.files.land),
        loader.loadAsync(KIT + file.files.die),
        ...WHO.map((w) => loader.loadAsync(KIT + file.files.party[w])),
      ]);

      // the land: one mesh, every tile knowing when it comes up (its shadow too)
      landFile.scene.traverse((o) => {
        if ((o as THREE.Mesh).isMesh) land = o as THREE.Mesh;
      });
      const landMesh = land as THREE.Mesh | null;
      if (landMesh) {
        landMesh.removeFromParent();
        landMesh.castShadow = landMesh.receiveShadow = true;
        painted(landMesh);
        riseOn(landMesh.material as THREE.Material);
        landMesh.customDepthMaterial = new THREE.MeshDepthMaterial();
        riseOn(landMesh.customDepthMaterial);
        chips.dress(landMesh, 'land');
        pencil(landMesh);
        landMesh.visible = false;
        root.add(landMesh);
      }

      // its dressing: every piece placed as kit.ts places the island's, then merged by material
      const pieces = new THREE.Group();
      const pops = new Map<string, [number, number]>();
      const keyOf = (x: number, z: number) => `${x.toFixed(3)}|${z.toFixed(3)}`;
      await Promise.all(
        file.table.land.pieces.map(async (p) => {
          const slot = plan.manifest.slots[p.slot];
          const variant = slot?.variants[p.variant];
          if (!variant) return;
          const from = await sceneOf(variant.glb);
          const node = variant.node ? plant(from, variant.node, p.tint ?? [1, 1, 1]) : from.clone();
          place(node, p.at, p.yaw, p.scale);
          node.userData.slot = p.slot;
          node.userData.bounds = variant.bounds;
          pieces.add(node);
          pops.set(keyOf(node.position.x, node.position.z), p.pop);
          firstPop = Math.min(firstPop, p.pop[0]);
        }),
      );
      const merged = batch(pieces, new Set());
      const depth = new THREE.MeshDepthMaterial();
      growOn(depth);
      const cut = depth.clone(); // (blockout.ts attach: a plant's shadow is cut out by its picture)
      growOn(cut);
      merged.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const anchor = mesh.geometry.getAttribute('anchor');
        const pop = new Float32Array(anchor.count * 2);
        for (let i = 0; i < anchor.count; i++) pop.set(pops.get(keyOf(anchor.getX(i), anchor.getZ(i))) ?? [0, 0], i * 2);
        mesh.geometry.setAttribute('pop', new THREE.BufferAttribute(pop, 2));
        growOn(mesh.material as THREE.Material);
        mesh.customDepthMaterial = leafy(mesh.material as THREE.Material) ? cut : depth;
      });
      chips.dress(merged, 'land');
      pencil(merged);
      merged.visible = false;
      dressing = merged;
      root.add(merged);

      // the party: each its own rig, every clip stepped
      members.forEach((gltf, i) => {
        const who = WHO[i];
        const holder = new THREE.Group();
        const body = gltf.scene;
        holder.add(body);
        figure(body);
        body.traverse((o) => (o.frustumCulled = false));
        const mx = new THREE.AnimationMixer(body);
        const loops = loopsOf(`party_${who}`);
        const acts = gltf.animations.map((clip) => {
          const a = mx.clipAction(clip);
          a.play();
          a.setEffectiveTimeScale(0);
          a.setEffectiveWeight(0);
          return { name: clip.name, a, loop: loops.has(clip.name) };
        });
        mixers.push(mx);
        chips.dress(holder, 'goblin');
        pencil(holder);
        holder.visible = false;
        root.add(holder);
        // the name shows once they have pulled up and stand idle
        const idle = S.party[who].clips.idle.w;
        const at = idle.findIndex((w, j) => w > 0.99 && S.party[who].shown[j] > 0.5);
        party.push({
          who, holder, acts, plateFrom: U0 + Math.max(0, at) / perU, here: 0, alive: createAlive(who, 'party', holder, gltf.animations),
          idle: () => 2 * own(`${who} idle`) + idleClock * lerp(0.72, 1.08, own(who)),
        });
        strain(S.party[who].clips, (name) => {
          const clip = gltf.animations.find((c) => c.name === name);
          return clip && { clip, rate: 1 };
        }, least);
        figures.push(holder);
      });

      // the die, in colour throughout
      die = new THREE.Group();
      die.add(dieFile.scene);
      dieFile.scene.traverse((o) => {
        if ((o as THREE.Mesh).isMesh) o.castShadow = o.receiveShadow = true;
      });
      chips.dress(die, 'goblin');
      die.visible = false;
      root.add(die);

      // build their shaders now, not on the frame each first shows
      const fresh: THREE.Object3D[] = [merged, die, ...party.map((m) => m.holder)];
      if (landMesh) fresh.push(landMesh);
      for (const o of fresh) o.visible = true;
      const warm = [gl.compileAsync(scene, cam)];
      // and again for when he is in the sack, the taper's lamp gone with him: one lamp fewer is another shader
      const seen = goblin.visible;
      goblin.visible = !seen;
      warm.push(gl.compileAsync(scene, cam));
      goblin.visible = seen;
      for (const o of fresh) o.visible = false;
      await Promise.all(warm).catch(() => {});
      // and what compiling leaves to the first frame each is drawn in (it stalled 8 to 22 ms at u 8.62, 8.72, 8.84,
      // 9.06 as the party and the dressing first showed): their textures' upload, and their shadows' programs, which
      // only a drawn frame builds (here into a pixel nobody sees)
      // (the skeletons with them: they wait in the island from the start, but nothing has drawn them)
      const waiting = chips.monsters.map((m) => m.holder), shown = waiting.map((o) => o.visible);
      for (const o of [...fresh, ...waiting]) upload(gl, o);
      const pixel = new THREE.WebGLRenderTarget(1, 1);
      for (const o of [...fresh, ...waiting]) o.visible = true;
      gl.setRenderTarget(pixel);
      gl.render(scene, cam);
      gl.setRenderTarget(null);
      for (const o of fresh) o.visible = false;
      waiting.forEach((o, i) => (o.visible = shown[i]));
      pixel.dispose();
      t.loaded = true;
    },

    secs,
    least,
    gate: () => (landed ? Infinity : C.pill.throw),
    figures: () => figures,

    at(u, dt, reduced, p = u, play) {
      for (const m of party) {
        m.alive.undo();
        if (play?.jumped) m.alive.reset();
      }
      if (play?.jumped) idleClock = 0;
      // ---- the throw first: it is the visitor's, and runs whether or not the rest has loaded
      // (it waits for the performance as well as the scroll: the die is not thrown into a scene still catching up)
      const tu = Math.min(u, p);
      const put = !Number.isFinite(prevU) || clock.jumps !== seenJumps || !!play?.jumped || !!play?.skipped;
      if (put) {
        prevU = tu;
        seenJumps = clock.jumps;
      }
      if (u < C.pill.reset_below) {
        throwT = -1;
        landed = false;
      } else if (throwT < 0 && !landed) {
        // it waits for the button, however long. Only a scrubbed film cannot (reduced motion): there it lands as the
        // scroll passes
        const crossed = reduced && prevU < C.pill.throw && tu >= C.pill.throw;
        if (asked || crossed) {
          if (reduced || nav.jumping || !t.loaded) landed = true;
          else {
            throwT = 0;
            // the wheel is held while it rolls (Story.tsx), unless the scroll has already gone on to the room
            if (clock.u < 13) window.dispatchEvent(new CustomEvent('gg-die'));
          }
        }
        // opened or jumped past it, or the scroll has left the table and its button behind for the room (Overlay's
        // LEFT; the page's own u, this one stops at the table's end): it has been thrown, as the room takes it to be
        else if ((put && tu >= C.pill.throw) || clock.u >= U1 + 0.05) landed = true;
      }
      if (throwT >= 0) {
        throwT += dt;
        if (throwT >= TH.seconds || reduced) {
          throwT = -1;
          landed = true;
        }
      }
      // (it comes and goes over a moment, in after(); with nothing moving there are no moments: it is there or it is not)
      if (reduced) dieHere = landed ? 1 : 0;
      asked = false;
      prevU = tu;
      bridge.pill = tu < C.pill.appear ? 'turn' : throwT >= 0 ? 'rolling' : landed ? (p >= C.strike.impact ? 'hit' : p >= C.pill.shows_20 ? 'twenty' : 'one') : 'roll';
      bridge.p = p;

      // the land is the camera's (it grows as the view pulls back) and the party's (they run in over it): it is as
      // far on as the further of the scroll and the performance
      const ahead = Math.max(u, p);
      if (play?.skipped) farWas = farNow;
      const far = (farNow = play && play.eased < 1 ? lerp(Math.max(farWas, U0), Math.max(ahead, U0), smooth(play.eased)) : ahead);
      const on = t.loaded && (far > U0 || party.some((m) => m.here > 0 && !play?.jumped));
      if (!on) {
        if (wasOn || !t.loaded) off8();
        wasOn = false;
        idleClock = 0;
        if (tuckK !== 0) tuck((tuckK = 0));
        for (const m of party) m.here = 0;
        hops.clear();
        if (far <= U0) shownAt8 = chips.effective(u).shown;
        return;
      }
      if (!wasOn) packed = !shownAt8;
      wasOn = true;
      if (!reduced && !still(p)) idleClock += dt;
      if (!reduced && !still(p)) chips.monsters.forEach((m, i) => p > U0 && (m.idle += dt * lerp(0.75, 1.2, own(`skeleton ${i}`))));
      const f = fOf(p);
      const R = (tr: Track) => lerpAt(tr, f);

      // ---- the land: as far out as s(u), in rims of the island; the dressing grows as it reaches each piece, and
      // what it clears shrinks into the turf
      const s = lerpAt(S.land.s, fOf(far));
      if (land) land.visible = true;
      LAND.uLandS.value = s;
      if (dressing) dressing.visible = s > firstPop;
      const ck = 1 - smooth(seg(far, file.table.land.cleared_shrink[0], file.table.land.cleared_shrink[1]));
      if (ck !== clearedK) {
        clearedK = ck;
        for (const c of cleared) {
          const p = c.mesh.geometry.getAttribute('position') as THREE.BufferAttribute, a = c.anchor;
          for (let i = 0; i < p.count; i++)
            p.setXYZ(i, a.getX(i) + (c.was[i * 3] - a.getX(i)) * ck, a.getY(i) + (c.was[i * 3 + 1] - a.getY(i)) * ck, a.getZ(i) + (c.was[i * 3 + 2] - a.getZ(i)) * ck);
          p.needsUpdate = true;
          c.mesh.visible = ck > 0;
        }
      }
      const tk = portrait ? smoother(seg(u, TUCK[0], TUCK[1])) * (1 - smoother(seg(u, outFrom, U1))) : 0;
      if (tk !== tuckK || tuckNew) {
        tuckK = tk;
        tuckNew = false;
        tuck(tk);
      }

      // (with the scroll past u 8 and the performance not yet: he, the sack and the skeletons are still the chips')
      const mine = p > U0;

      // ---- the goblin: from where chips.ts left him at u 8, into the sack and out again
      const G = S.goblin;
      if (mine) {
        kit(R(G.x), R(G.y), R(G.z), goblin.position);
        goblin.rotation.y = R(G.yaw) * DEG;
        for (const { name, a } of goblinActs) {
          const c = S.clips[name];
          a.setEffectiveWeight(c ? R(c.w) : 0);
          if (c && name !== 'idle_alive') a.time = timeOf(a, R(c.t), goblinLoops.has(name));
        }
      }

      // ---- the sack: where the Encounters fling left it, filled out round him while he is in it
      const K = S.sack;
      if (sack && mine) {
        kit(R(K.x), R(K.y), R(K.z), sack.position);
        quat(R(K.qw), R(K.qx), R(K.qy), R(K.qz), sack.quaternion);
        carry(sack, dt, play, false);
        for (const m of sackShapes) m.morphTargetInfluences![m.morphTargetDictionary!.full] = R(K.full);
      } else if (sack) carry(sack, dt, play, false);

      // ---- the skeletons: in their row whatever the visitor did with them (standing up again if they had been put
      // away), rattling and turning to face the party; the struck one folds back into its bundle
      const grow = packed ? smooth(seg(p, U0, U0 + 0.25)) : 1;
      chips.monsters.forEach((m, i) => {
        const M = S.monsters[i];
        if (!M) return;
        if (!mine) return carry(m.holder, dt, play); // (as chips.ts has just set it)
        const size = R(M.size) * grow;
        m.holder.visible = size > 1e-3;
        kit(R(M.x), R(M.y), R(M.z), m.holder.position);
        quat(R(M.qw), R(M.qx), R(M.qy), R(M.qz), m.holder.quaternion);
        m.holder.scale.setScalar(Math.max(size, 1e-3));
        carry(m.holder, dt, play);
        m.acts.forEach((a, j) => {
          if (!a) return;
          const c = M.clips[MON_CLIPS[j]];
          a.setEffectiveWeight(c ? R(c.w) : 0);
          if (c) a.time = timeOf(a, R(c.t) + (MON_CLIPS[j] === 'idle' ? m.idle : 0), skelLoops.has(MON_CLIPS[j]));
        });
        if (m.eyes) m.eyes.emissiveIntensity += 4 * R(M.sockets) * GLOW;
      });

      // ---- the party
      for (const m of party) {
        const P = S.party[m.who];
        const there = R(P.shown) > 0.5 && far > U0;
        m.here = play?.jumped || reduced || !play ? (there ? 1 : 0) : Math.min(1, Math.max(0, m.here + (there ? dt : -dt) / 0.3));
        m.holder.visible = m.here > 0;
        m.holder.scale.setScalar(Math.max(smooth(m.here), 1e-3));
        // (one that is going goes from where it stands)
        if (!there) continue;
        kit(R(P.x), R(P.y), R(P.z), m.holder.position);
        m.holder.rotation.y = R(P.yaw) * DEG;
        carry(m.holder, dt, m.here < 1 && !play?.skipped ? null : play);
        for (const { name, a, loop } of m.acts) {
          const c = P.clips[name];
          a.setEffectiveWeight(c ? R(c.w) : 0);
          if (c) a.time = timeOf(a, R(c.t) + (name === 'idle' ? m.idle() : 0), loop);
        }
      }
    },

    camera(u, from, aspect, out) {
      // the tilt and the distance along u for this window and this dock framing, made once (`from` is `out` in
      // Stage.tsx: read before it is written)
      const key = `${aspect}|${from.look.toArray().join()}|${from.az}|${from.el}|${from.d}`;
      if (key !== shaped.key) {
        shaped.key = key;
        portrait = aspect < 1;
        shape(from, aspect);
      }
      rawCamera(u, from, aspect, out);
      const f = (Math.min(Math.max(u, U0), U1) - U0) / STEP;
      // on a portrait window the held distance is more than the dock framing's at u 8 (the fit binds across), so it
      // is let in over the first half unit rather than taken at once
      const k = portrait ? smoother(seg(u, U0, U0 + 0.5)) : 1;
      out.el += (lerpAt(shaped.el, f) - out.el) * k;
      out.d += (lerpAt(shaped.d, f) - out.d) * k;
    },

    still: (u) => t.loaded && still(u),
    grey: (u) => (t.loaded ? grey(u) : 0),

    after(u, look, cam, dt = 0, play = null) {
      const on = t.loaded && u > U0;
      const g = on ? grey(u) : 0;
      PENCIL.uPencil.value = g;
      for (const o of drawsItself) o.visible = g < 0.5;
      cues.at(u, on && !!play && dt > 0 && play.eased >= 1 && !play.bounding && !play.jumped);
      thrown.at(throwT, throwT > 0 && dt > 0);
      if (!on) {
        seenHim = true;
        for (let i = 0; i < 2; i++) chips.camp.dent(i, goblin.position, 1, 0);
        return;
      }
      const f = fOf(u), R = (tr: Track) => lerpAt(tr, f);
      // he is in the sack (the blockout shows him once its paint has passed: that is long done here)
      // (on a bound he is seen till he is down in it, or from when he leaves it)
      const shows = R(S.goblin.shown) > 0.5;
      goblin.visible = shows || (seenHim && !!play?.bounding);
      seenHim = goblin.visible;
      // the fire's light goes out in the pencil
      if (fireLamp) fireLamp.intensity *= 1 - g;
      pageColour(look?.night ?? 0, look?.rain ?? 0, look?.snow ?? 0, col);
      PENCIL.uPaper.value.copy(col);
      const night = (look?.night ?? 0) > 0.5;
      PENCIL.uLead.value.copy(night ? LEAD.night.lead : LEAD.day.lead);
      inkColour.copy(night ? LEAD.night.line : LEAD.day.line);

      // ---- the die: along its throw from the button, then where the scroll has it (at rest, then tipped)
      if (die) {
        const D = S.die;
        // (taken back, it goes as it stands: small, and gone)
        dieHere = throwT >= 0 || (landed && !(dieHere < 1 && play)) ? 1 : Math.min(1, Math.max(0, dieHere + (landed ? dt : -dt) / 0.25));
        die.visible = dieHere > 0;
        chips.camp.dent(0, kit(...TH.rest.at, cv), 0.95, throwT >= 0 ? smooth(seg(throwT, TH.seconds - 0.2, TH.seconds - 0.08)) : smooth(dieHere));
        const last = D.x.length - 1;
        chips.camp.dent(1, kit(D.x[last], D.y[last], D.z[last], cv), 0.95, landed ? smooth(seg(u, 12.43, 12.46)) : 0);
        if (throwT < 0 && !landed) die.scale.multiplyScalar(dt > 0 && dieHere > 0 ? 0.85 : 1);
        if (throwT >= 0) {
          const at = Math.min(throwT * TH.fps, TH.frames.length - 1);
          const i = Math.min(Math.floor(at), TH.frames.length - 2), k = at - i;
          const a = TH.frames[i], b = TH.frames[i + 1];
          kit(lerp(a.at[0], b.at[0], k), lerp(a.at[1], b.at[1], k), lerp(a.at[2], b.at[2], k), die.position);
          quat(...a.q, q);
          quat(...b.q, q2);
          die.quaternion.slerpQuaternions(q, q2, k);
          die.scale.setScalar(lerp(a.scale, b.scale, k));
          // where the button is, at the depth the baked path starts at, eased into the path
          const from = bridge.from?.();
          if (from) {
            root.updateWorldMatrix(true, false);
            const F0 = TH.frames[0].at;
            root.localToWorld(kit(F0[0], F0[1], F0[2], frame0));
            const depth = -frame0.applyMatrix4(cam.matrixWorldInverse).z;
            start.set(from.x, from.y, 0.5).unproject(cam).sub(cam.position).normalize();
            cam.getWorldDirection(v);
            start.multiplyScalar(depth / Math.max(start.dot(v), 1e-3)).add(cam.position);
            root.worldToLocal(start);
            kit(F0[0], F0[1], F0[2], frame0);
            off.subVectors(start, frame0).multiplyScalar(1 - smooth(Math.min(1, throwT / JOIN)));
            die.position.add(off);
          }
        } else if (landed) {
          const rest = u < C.pill.throw;
          const P = TH.rest;
          if (rest) {
            kit(P.at[0], P.at[1], P.at[2], die.position);
            quat(...P.q, die.quaternion);
            die.scale.setScalar(P.scale);
          } else {
            kit(R(D.x), R(D.y), R(D.z), die.position);
            quat(R(D.qw), R(D.qx), R(D.qy), R(D.qz), die.quaternion);
            die.scale.setScalar(R(D.scale));
            // through the shove's tumble, from its own finer samples
            if (u >= ROLL[0].u && u < ROLL[ROLL.length - 1].u) {
              const i = Math.min(Math.floor((u - ROLL[0].u) / ROLL_STEP), ROLL.length - 2), a = ROLL[i], b = ROLL[i + 1];
              const k = Math.min(1, Math.max(0, (u - a.u) / (b.u - a.u)));
              kit(lerp(a.at[0], b.at[0], k), lerp(a.at[1], b.at[1], k), lerp(a.at[2], b.at[2], k), die.position);
              quat(...a.q, q);
              quat(...b.q, q2);
              die.quaternion.slerpQuaternions(q, q2, k);
            }
          }
          carry(die, dt, play);
          die.scale.multiplyScalar(Math.max(smooth(dieHere), 1e-3));
        }
      }

      // ---- where the names go (under each one's feet, once they have pulled up) and the damage number
      // they go as the fighter's blow lands (from a little before the impact, as they did with the first die's cues)
      const hit = C.strike.impact;
      const plates = 1 - smooth(seg(u, hit - 0.06, hit + 0.09));
      // a name the die covers gives way to it (Overlay.tsx, which knows the names' boxes): the die's disc on the
      // screen, its middle 0.307 of its size from its root and its reach the corners' 0.387 (d20__c's bounds)
      bridge.die = null;
      if (die?.visible) {
        die.updateWorldMatrix(true, true);
        die.localToWorld(v2.set(0, 0.307, 0));
        die.getWorldScale(v);
        const r = 0.387 * v.x;
        v.copy(v2).project(cam);
        const [dx, dy] = [v.x, v.y];
        cam.getWorldDirection(v);
        v.cross(cam.up).normalize().multiplyScalar(r).add(v2).project(cam);
        bridge.die = { x: dx, y: dy, r: Math.hypot((v.x - dx) * cam.aspect, v.y - dy) };
      }
      bridge.plates = party.map((m) => {
        const k = smooth(seg(u, m.plateFrom, m.plateFrom + 0.15)) * plates;
        if (k <= 0 || !m.holder.visible) return null;
        m.holder.getWorldPosition(v).project(cam);
        return v.z < 1 ? { x: v.x, y: v.y, k } : null;
      });
      const [d0, d1] = C.damage.show;
      if (u > d0 && u < d1) {
        const A = C.damage.anchor;
        root.localToWorld(kit(A[0], A[1], A[2], v)).project(cam);
        bridge.damage = { x: v.x, y: v.y, k: seg(u, d0, d1) };
      } else bridge.damage = null;
    },

    alive(u, dt, on, look, cam) {
      chips.see(null);
      if (!t.loaded || !on || u <= U0) return;
      const heads: Spot[] = party.filter((m) => m.holder.visible).map((m) => m.alive.head), bones: Spot[] = chips.monsters.map((m) => m.alive.head);
      const struck = u > 12.55 && u < 12.95, dice = !!die?.visible && u > 11.2 && !struck && u < 12.75;
      chips.see({ his: dice ? [die!, ...heads] : heads, theirs: dice ? [die!, ...heads] : heads, up: dice ? 1 : 0, still: still(u) });
      // running in they have eyes for the skeletons; then for the sack, each other and whoever is watching, whose roll it is
      const roll = u >= 11.2 && !dice;
      party.forEach((m, i) => {
        if (!m.holder.visible) return;
        const w = Object.fromEntries(m.acts.map((c) => [c.name, c.a.getEffectiveWeight()])), others = heads.filter((h) => h !== m.alive.head);
        m.alive.at(dt, {
          key: `${Math.round(u * 2)}|${dice}|${struck}|${bridge.pill}`, rain: look?.rain, snow: look?.snow,
          loose: Math.min(1, w.idle + 0.75 * (w.look_up + w.ready + w.dismay) + (u >= U1 ? 0.6 * w.cheer : 0)), work: w.run,
          looks: dice ? [die!, ...others] : struck ? [bones[0]] : roll ? [cam, bones[i % 3], ...others] : u > 12.9 ? [heads[0] === m.alive.head ? cam : heads[0], cam, ...others] : [bones[i % 3], ...(sack ? [sack] : []), ...others, cam],
          must: dice || struck, flare: u >= C.strike.impact && u < C.strike.impact + 0.04 ? 1 : 0,
        });
      });
    },

    ink(gl, cam) {
      const g = PENCIL.uPencil.value;
      if (g > 0) ink(gl, cam, g);
    },
  };
  return t;
}
