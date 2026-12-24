import * as THREE from 'three';
import { heroFraming, HERO_FOV } from '../hero/film/stages/hero.ts';
import { lerp, seg, smoother } from './ease';

// Camera framings, solved per viewport (on resize only — never per frame). A pose is spherical about a look point
// so moves interpolate as arcs, not chords.

const DEG = Math.PI / 180;

export interface Pose {
  look: THREE.Vector3;
  az: number; // off −z, like the hero
  el: number;
  d: number;
}

const tmpCam = new THREE.PerspectiveCamera(HERO_FOV, 1, 0.1, 200);
const v = new THREE.Vector3();

export function placeCamera(cam: THREE.Camera, p: Pose): void {
  cam.position.set(
    p.look.x + p.d * Math.cos(p.el) * Math.sin(p.az),
    p.look.y + p.d * Math.sin(p.el),
    p.look.z - p.d * Math.cos(p.el) * Math.cos(p.az),
  );
  cam.lookAt(p.look);
}

function poseFrom(pos: THREE.Vector3, look: THREE.Vector3): Pose {
  const o = pos.clone().sub(look);
  const d = o.length();
  return { look: look.clone(), d, el: Math.asin(o.y / d), az: Math.atan2(o.x, -o.z) };
}

function rimBox(p: Pose, aspect: number, pts: THREE.Vector3[]) {
  tmpCam.aspect = aspect;
  tmpCam.updateProjectionMatrix();
  placeCamera(tmpCam, p);
  tmpCam.updateMatrixWorld();
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const q of pts) {
    v.copy(q).project(tmpCam);
    const sx = (v.x + 1) / 2;
    const sy = (1 - v.y) / 2; // y down
    x0 = Math.min(x0, sx); x1 = Math.max(x1, sx);
    y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
  }
  return { x0, x1, y0, y1 };
}

/**
 * Frame the island at a given angle so its rim box hits a target box (viewport
 * fractions, y down). Distance is fitted to whichever of width/height binds; the look
 * point walks in the camera plane until the box lands where asked.
 */
function frameIsland(
  aspect: number,
  az: number,
  el: number,
  want: { w: number; h: number; cx: number; bottom?: number; cy?: number },
  pts: THREE.Vector3[],
): Pose {
  const p: Pose = { look: new THREE.Vector3(), az, el, d: 10 };
  const right = new THREE.Vector3();
  for (let i = 0; i < 10; i++) {
    let b = rimBox(p, aspect, pts);
    const k = Math.max((b.x1 - b.x0) / want.w, (b.y1 - b.y0) / want.h);
    p.d *= k;
    b = rimBox(p, aspect, pts);
    right.setFromMatrixColumn(tmpCam.matrixWorld, 0);
    const viewH = 2 * p.d * Math.tan((HERO_FOV * DEG) / 2);
    const ex = (b.x0 + b.x1) / 2 - want.cx;
    const ey = want.bottom !== undefined ? b.y1 - want.bottom : (b.y0 + b.y1) / 2 - (want.cy ?? 0.5);
    // slide sideways in the camera plane; place vertically by raising/lowering the look
    // point (the camera then looks a little above or below the island). A world-y step
    // reads linearly at every elevation; a ground step blew up below ~20° (review 1).
    p.look.addScaledVector(right, ex * viewH * aspect);
    p.look.y -= (ey * viewH) / Math.cos(el);
  }
  return p;
}

/** The hero's framing for a window (hero.ts): where the kit island's own view starts from. */
export function heroPose(width: number, height: number): Pose {
  const hf = heroFraming(width, height);
  return poseFrom(hf.position, hf.look);
}

/**
 * Beat 1–2: a level camera, eye height (review 1). It looks a little above the island,
 * so the island is a thin ellipse (≈ 0.16 tall:wide, seen from ≈ 13°) hugging the
 * bottom edge, and the ground grid recedes to a horizon just above mid-frame. `rim` is
 * the island's rim (the kit island docks into this framing, dock.ts).
 */
export function frameDock(aspect: number, rim: THREE.Vector3[]): Pose {
  const DOCK_EL = 2 * DEG;
  return aspect < 1
    ? frameIsland(aspect, 0, DOCK_EL, { w: 1.04, h: 0.5, cx: 0.5, bottom: 0.9 }, rim)
    : frameIsland(aspect, 0, DOCK_EL, { w: 0.92, h: 0.64, cx: 0.5, bottom: 1.02 }, rim);
}

/** One act seen from closer. `at` is its middle in the island's metres, as the tracks have them (x to the right, y away,
 *  z up); the frame is `tall` metres high there and never less than `wide` metres across, with `at` at `to` of the
 *  window (across, down); `el` degrees are added to the tilt, to see over the grass at the rim. */
interface View {
  at: [number, number, number];
  tall: number;
  wide: number;
  to: [number, number];
  el: number;
}
interface Act {
  /** u: starts in, is in, starts out, is out */
  span: [number, number, number, number];
  land: View;
  port?: View; // on a portrait window, where the width binds; without one the beat's own framing is as close as all fit
}

// The camera eases in on each act and back out to the beat's own framing (the dock framing, then table.json's track),
// which is all there is before, between and after them: the hero, the freeze's drawing (u 11.64 to 12.55) and the room
// are not touched. Each view holds everything its act needs, since the performance may still be on it when the
// scroll has gone on (island/act.ts), and leaves the captions, the pill and the chips their places.
export const ACTS: Act[] = [
  { // the haul on the rope
    span: [0.3, 1.2, 1.35, 1.95],
    land: { at: [0.3, -2.9, 0.7], tall: 3.2, wide: 4.6, to: [0.5, 0.62], el: 3 },
    port: { at: [0.1, -2.6, 0.8], tall: 4, wide: 3.6, to: [0.5, 0.56], el: 3 },
  },
  { // the lantern: from the fire, where he lights the taper, to the top of the post
    span: [2.2, 2.65, 3.3, 3.95],
    land: { at: [1.9, 0.4, 1.4], tall: 3.7, wide: 5.6, to: [0.67, 0.58], el: 3 },
    port: { at: [0.9, 0.2, 1.4], tall: 4, wide: 4.1, to: [0.5, 0.55], el: 3 },
  },
  { // the weather: him, and the cloud on its line
    span: [4.1, 4.55, 5.45, 5.95],
    land: { at: [2.7, -0.35, 1.9], tall: 4.4, wide: 6, to: [0.57, 0.52], el: 2 },
    port: { at: [3.1, -0.35, 1.9], tall: 4.4, wide: 4, to: [0.5, 0.52], el: 2 },
  },
  { // the three out of the sack
    span: [6.3, 6.8, 7.9, 8.5],
    land: { at: [2.85, -1.45, 0.85], tall: 3.3, wide: 5.4, to: [0.47, 0.58], el: 6 },
    port: { at: [2.9, -1.45, 0.85], tall: 4, wide: 4.6, to: [0.46, 0.56], el: 6 },
  },
  { // the party at the table
    span: [9.1, 9.7, 10, 10.8],
    land: { at: [-0.8, -2, 0.9], tall: 3.7, wide: 5.6, to: [0.45, 0.6], el: 0 },
    port: { at: [-0.9, -2, 0.9], tall: 4, wide: 3.9, to: [0.5, 0.55], el: 0 },
  },
  { // Rook and the die
    span: [10.8, 11.25, 11.4, 11.64],
    land: { at: [1.6, -2.3, 0.7], tall: 3.9, wide: 7, to: [0.58, 0.54], el: 0 },
  },
  { // the hit, and the cheer
    span: [12.55, 12.72, 12.77, 13],
    land: { at: [0.2, -1.9, 0.9], tall: 4.2, wide: 6.6, to: [0.47, 0.51], el: 0 },
  },
];

const back = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(), aim = new THREE.Vector3();

/** Ease `p`, the beat's own framing at u, toward the act there. `size`: the stage's units to an island metre.
 *  `free`: 1, less while he is on something clicked that is not this beat's, and may take him out of the frame. */
export function closer(u: number, p: Pose, aspect: number, size: number, free: number): void {
  const a = ACTS.find((x) => u > x.span[0] && u < x.span[3]), w = aspect < 1 ? a?.port : a?.land;
  if (!a || !w) return;
  const k = free * smoother(seg(u, a.span[0], a.span[1])) * (1 - smoother(seg(u, a.span[2], a.span[3])));
  const el = p.el + w.el * DEG;
  const tall = Math.max(w.tall, w.wide / aspect) * size;
  const d = tall / (2 * Math.tan((HERO_FOV * DEG) / 2));
  // the look point that puts `at` where it is asked, in the plane it lies in across the view
  back.set(Math.cos(el) * Math.sin(p.az), Math.sin(el), -Math.cos(el) * Math.cos(p.az));
  right.set(0, 1, 0).cross(back).normalize();
  up.crossVectors(back, right);
  aim.set(-w.at[0], w.at[2], w.at[1]).multiplyScalar(size)
    .addScaledVector(right, (0.5 - w.to[0]) * tall * aspect)
    .addScaledVector(up, (w.to[1] - 0.5) * tall);
  p.look.lerp(aim, k);
  p.el = lerp(p.el, el, k);
  p.d = Math.exp(lerp(Math.log(p.d), Math.log(d), k));
}
