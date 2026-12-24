import * as THREE from 'three';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';

// The pencil: the strokes the island is drawn in while it loads, and the ones the rope, the room and the freeze use.
// `LineBasicMaterial.linewidth` is clamped to 1px by nearly every GL driver, so lines here are screen-space quads
// (LineSegments2) with real width tiers, and every stroke carries baked-in wobble and corner overshoot.

export const PAPER = 0xffffff;
export const LINE = 0x222222;
export const LINE_NIGHT = 0xd1d4db;

// Drawn strokes live on their own layer; the camera has to enable it to see them.
export const STROKE_LAYER = 2;

// Weight is how a drawing says "this matters" and "this is far away". Silhouettes and
// the things the camera is about carry a heavier stroke; background set dressing thins
// out and lets fog finish the job.
export type Weight = 'hero' | 'form' | 'faint';

const WIDTH: Record<Weight, number> = { hero: 3.4, form: 2.1, faint: 1.1 };

// Phones get thinner strokes and straighter lines: the same drawing, cheaper to draw.
// Composition never varies by device, only stroke cost.
const reduced = typeof window !== 'undefined' && window.innerWidth < 700;
const SUB = reduced ? 1 : 3; // sub-segments per edge — the wobble needs interior points
// …but only on edges long enough for the wobble to land on a pixel. See strokes().
const SUB_MIN = 0.25; // world units
const SCALE = reduced ? 0.75 : 1;

const materials: Record<Weight, LineMaterial> = {
  hero: pencilMaterial('hero'),
  form: pencilMaterial('form'),
  faint: pencilMaterial('faint'),
};

// By night the page is dark and the drawing is made in a light line: the strokes' colour and the hatching's, by day and by
// night. PENCIL_LEAD is the hatching's now, as the screen shows it, for the shaders that draw in pencil.
const NIB = {
  day: { line: new THREE.Color(LINE), lead: new THREE.Color(0.3, 0.3, 0.3) },
  night: { line: new THREE.Color(LINE_NIGHT), lead: new THREE.Color(0.62, 0.64, 0.7) },
};
export const PENCIL_LEAD = { value: NIB.day.lead.clone() };
/** `night`, 0 to 1: how far the drawing has gone to its light line. The room's drawing is on paper of its own: 0 there. */
export function pencilNight(night: number) {
  for (const m of Object.values(materials)) m.color.lerpColors(NIB.day.line, NIB.night.line, night);
  PENCIL_LEAD.value.lerpColors(NIB.day.lead, NIB.night.lead, night);
}

function pencilMaterial(w: Weight): LineMaterial {
  const m = new LineMaterial({
    color: LINE,
    linewidth: WIDTH[w] * SCALE,
    worldUnits: false,
    // no fog on ink: a drawing shows distance with a lighter line, never by dissolving it
    fog: false,
    alphaToCoverage: true,
  });
  m.userData.role = 'stroke';
  return m;
}

// LineMaterial needs pixel dimensions to size its quads; without this every stroke
// renders at the wrong weight. Stage.tsx calls this on every resize.
export function setPencilResolution(width: number, height: number) {
  for (const m of Object.values(materials)) m.resolution.set(width, height);
}

// Deterministic, so the drawing is identical on every load. A re-randomising wobble
// would shimmer on reload and read as noise rather than as someone's hand.
let seed = 0x9e3779b9;
function rand(): number {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

const jitter = () => rand() - 0.5;

// Turn clean edge pairs into drawn strokes: overshoot the corners the way a hand does
// when it doesn't stop exactly on the join, and bow the span slightly off true.
function strokes(src: Float32Array | THREE.TypedArray): number[] {
  const out: number[] = [];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const dir = new THREE.Vector3();
  const p = new THREE.Vector3();
  const q = new THREE.Vector3();
  const n1 = new THREE.Vector3();
  const n2 = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  const alt = new THREE.Vector3(1, 0, 0);

  for (let i = 0; i < src.length; i += 6) {
    a.set(src[i], src[i + 1], src[i + 2]);
    b.set(src[i + 3], src[i + 4], src[i + 5]);
    dir.subVectors(b, a);
    const len = dir.length();
    if (len < 1e-6) continue;
    dir.divideScalar(len);

    // two axes across the stroke, so the wobble isn't confined to one plane
    n1.crossVectors(dir, Math.abs(dir.y) > 0.9 ? alt : up).normalize();
    n2.crossVectors(dir, n1).normalize();

    const over = Math.min(len * 0.06, 0.05);
    const amp = Math.min(len * 0.035, 0.024);

    a.addScaledVector(dir, -over * rand());
    b.addScaledVector(dir, over * rand());

    // subdivide only where the wobble shows: under SUB_MIN the bow is smaller than a screen pixel, so the extra
    // points would buy a longer geometry and an identical picture
    const sub = len >= SUB_MIN ? SUB : 1;
    for (let s = 0; s < sub; s++) {
      p.lerpVectors(a, b, s / sub);
      q.lerpVectors(a, b, (s + 1) / sub);
      // endpoints stay put; only the interior of a stroke drifts
      if (s > 0) p.addScaledVector(n1, jitter() * amp).addScaledVector(n2, jitter() * amp);
      if (s < sub - 1) q.addScaledVector(n1, jitter() * amp).addScaledVector(n2, jitter() * amp);
      out.push(p.x, p.y, p.z, q.x, q.y, q.z);
    }
  }
  return out;
}

function drawn(positions: number[], w: Weight): LineSegments2 {
  const geom = new LineSegmentsGeometry();
  geom.setPositions(positions);
  const line = new LineSegments2(geom, materials[w]);
  line.computeLineDistances();
  line.layers.set(STROKE_LAYER);
  return line;
}

// The drawn edges of one solid: every edge whose faces meet at more than `threshold` degrees.
export function sketch(geom: THREE.BufferGeometry, threshold = 25): LineSegments2 {
  const edges = new THREE.EdgesGeometry(geom, threshold);
  const line = drawn(strokes(edges.getAttribute('position').array as Float32Array), 'form');
  edges.dispose();
  return line;
}

/** Loose lines (six numbers each) in the same hand, six numbers a stroke. */
export const handDrawn = (lines: Float32Array): number[] => strokes(lines);

// A drawn line through a run of points. Corners get the same overshoot as every other stroke, so the joins overlap
// the way a hand's do.
export function polyline(points: THREE.Vector3[], w: Weight = 'form'): LineSegments2 {
  const src: number[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    src.push(points[i].x, points[i].y, points[i].z, points[i + 1].x, points[i + 1].y, points[i + 1].z);
  }
  return drawn(strokes(new Float32Array(src)), w);
}
