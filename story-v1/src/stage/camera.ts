import * as THREE from 'three';
import { heroFraming, HERO_FOV } from '../hero/film/stages/hero.ts';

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
