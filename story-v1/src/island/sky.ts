import * as THREE from 'three';
import { pageColour, pageLook } from '../site/theme';
import { clamp, lerp, smooth } from '../stage/ease';
import { programs } from './ready';

// THE SKY. The island sits on a sheet of paper and its sky is painted on that sheet round it: a wash with a source of
// light in it, a few broad shafts falling from that, banks of cloud low behind the island, and by night a moon and
// stars. It is paint, so it is never opaque: the page shows through all of it (CAP), the paper's own tooth runs through
// it (LAID), and it thins to bare paper before it reaches the page's words.
//
// It turns with the page and not with the island (site/theme.ts pageLook), so sky and paper are always at the same time
// of day. It is laid out in the island's own measure, `q`: from the island's middle, 1 at its rim. As the island docks
// the same sky settles onto the map's horizon (`dock` 0 to 1), its light and its clouds each going to a second place.
//
// Three draws at the far plane, so only where the island is not: the wash with its light and moon (one pass over the
// screen), the stars, the clouds. A cloud covers what is behind it and yet lets the paper through as the wash does:
// where it lies the wash and the stars are taken off and the cloud put there at the same cap (its blending, below).

/** the most of the page any of it covers, by day and by night */
const CAP = { day: 0.5, night: 0.75 };
/** how strongly the paper's tooth shows by day and by night, and the size its tile is shown at: as styles.css has them */
const TOOTH = { day: 0.2, night: 0.17, size: 512 };

// ---- the palette, one a look (chips.json looks, blender/looks_v4.py), as the screen shows it: the sky low, in the middle and
// high; the light's own colour and the shafts'; a cloud's shade, its body and its lit side
const PAINT = ['low', 'mid', 'high', 'light', 'shaft', 'shade', 'body', 'lit'] as const;
export type SkyPaint = Record<(typeof PAINT)[number], string>;
type Paints = Record<'day' | 'night', Record<'clear' | 'rain' | 'snow', { sky: SkyPaint }>>;

// ---- the layout, in q: afloat, then docked (there y is up from the horizon)
/** the wash's reach: left, right, down, up; and the middle it is densest about */
const REACH = { page: [-1.42, 2.08, -1.34, 1.56], film: [-2.3, 2.3, -1.3, 1.6], dock: [-2.4, 2.4, -0.4, 1.25] };
const HEART = { float: [0.15, 0.02], dock: [0, 0.26] };
const SUN = { float: [-0.72, 1.5], dock: [-1.62, 0.92] }, MOON = { float: [-0.92, 1.03], dock: [0.64, 0.69] };
/** the clouds, from the back: the picture, how far back it is (1 the furthest), then where the middle of its base is and
 *  how wide it is, afloat and docked. In groups, one large among smaller, and none under the page's words or controls */
const CLOUDS: [picture: number, back: number, float: [number, number, number], dock: [number, number, number]][] = [
  [1, 1, [0.95, 0.42, 1.5], [-0.2, 0.0, 1.5]],
  [3, 1, [-0.75, 0.2, 0.9], [1.2, 0.03, 1.15]],
  [5, 0.9, [0.74, 1.1, 0.44], [-1.3, 0.46, 0.5]],
  [0, 0.5, [1.45, -0.04, 1.36], [-1.32, -0.02, 1.35]],
  [4, 0.5, [-1.08, -0.2, 0.78], [0.72, -0.02, 0.85]],
  [2, 0, [1.1, -0.42, 0.98], [1.3, -0.04, 0.8]],
  [5, 0, [-0.98, -0.56, 0.62], [-0.85, -0.05, 0.6]],
];

/** where the map ends behind the docked island, in the stage's units: how far off, and how high it lies */
const EDGE = { far: 12.4, y: -0.36 };
/** and from how far off the sky's low air lies over the map, which is pale there already (dock.ts fades it into the page) */
const AIR = 6.8;

/** the same chance on every visit */
function dice(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const NOISE = /* glsl */ `
  float hash(vec2 p) { vec3 a = fract(vec3(p.xyx) * 0.1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
  }
  float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 7.3; a *= 0.5; }
    return s / 0.9375;
  }
`;

// what all three draws share: where they are, and the paper
const PARS = /* glsl */ `
  uniform vec2 uAt, uScale; // q's middle and measure on the screen
  uniform vec4 uReach; uniform vec2 uHeart; uniform float uDock;
  uniform float uSky, uCap, uNight, uFair, uTime;
  uniform vec2 uSource, uMoon; uniform float uShine; // the sun or the moon, whichever is up, and how much it shines
  // how far out of the wash a point is: 0 at its heart, 1 where nothing of it is left
  float outOf(vec2 q) {
    vec2 d = q - uHeart;
    d.x *= 1.0 + (1.0 - uDock) * (0.42 * max(0.0, -q.y - 0.1) + 0.22 * max(0.0, q.y - 0.5)); // drawn in below and above, so it has no corners
    vec2 e = vec2(d.x < 0.0 ? uHeart.x - uReach.x : uReach.y - uHeart.x, d.y < 0.0 ? uHeart.y - uReach.z : uReach.w - uHeart.y);
    float n = mix(2.9, 3.0, uDock);
    return pow(pow(abs(d.x) / e.x, n) + pow(abs(d.y) / e.y, n), 1.0 / n);
  }
`;
const LAID = /* glsl */ `
  uniform sampler2D uPaper; uniform vec3 uSheet; uniform float uTooth;
  // the page's tile where this pixel lies on it, and a colour with that tooth on it, as the page lays it (hard-light)
  float tooth() { return texture2D(uPaper, vec2(uSheet.x + gl_FragCoord.x / uSheet.z, uSheet.y - gl_FragCoord.y / uSheet.z) / ${TOOTH.size.toFixed(1)}).r; }
  vec3 laid(vec3 c, float s) { return mix(c, s <= 0.5 ? 2.0 * c * s : 1.0 - 2.0 * (1.0 - c) * (1.0 - s), uTooth); }
`;

const WASH = /* glsl */ `
  uniform vec3 uLow, uMid, uHigh, uLight, uShaft;
  uniform float uAir;
  varying vec2 vQ;
  ${NOISE}${PARS}${LAID}
  // six broad shafts from the light, each on a slow breath of its own
  float shafts(vec2 d) {
    float turn = atan(d.x, -d.y), s = 0.0;
    for (int i = 0; i < 6; i++) {
      float n = float(i), wide = 0.045 + 0.05 * hash(vec2(n, 3.0));
      float way = -0.2 + n * 0.25 + 0.09 * hash(vec2(n, 1.0)) + 0.02 * sin(uTime * (0.11 + 0.03 * hash(vec2(n, 5.0))) + n * 2.0);
      float breath = 0.72 + 0.28 * sin(uTime * (0.19 + 0.07 * hash(vec2(n, 9.0))) + n * 1.7);
      float x = (turn - way) / wide;
      // one edge a little crisper than the other, as light past the edge of a cloud
      s = max(s, smoothstep(-1.3, -0.55, x) * (1.0 - smoothstep(0.3, 1.5, x)) * breath * (0.55 + 0.45 * hash(vec2(n, 7.0))));
    }
    return s;
  }
  void main() {
    float out0 = outOf(vQ);
    if (out0 >= 1.0) discard;
    float s = tooth();
    // the hand: a slow warp for the edge, long level strokes for the body
    float slow = fbm(vQ * 1.35 + 3.0), stroke = fbm(vec2(vQ.x * 1.1 + slow, vQ.y * 5.2) + 11.0);
    float edge = 1.0 - smoothstep(0.6, 0.98, out0 + (slow - 0.5) * 0.75 + (stroke - 0.5) * 0.3 + (s - 0.5) * 0.15);
    edge *= 1.0 - smoothstep(0.88, 1.0, out0);
    // docked, its low air comes down over the map's far end, so that no bare paper is left between the two
    edge *= mix(1.0, smoothstep(-uAir, 0.0, vQ.y), uDock);

    vec2 d = vQ - uSource;
    float far = length(d);
    float high = clamp((vQ.y - uReach.z) / (uReach.w - uReach.z) + (slow - 0.5) * 0.3 + vQ.x * 0.09, 0.0, 1.0);
    vec3 c = mix(uLow, uMid, smoothstep(0.08, 0.5, high));
    // the light: warm air round the sun, which is itself bare paper; the moon's halo
    float glow = exp(-far * far * mix(0.85, 2.4, uNight)) * uShine;
    c = mix(c, uHigh, smoothstep(0.4, 0.95, high) * (1.0 - (1.0 - uNight) * uFair * min(1.0, 1.5 * glow))); // (no blue under the gold: that is green)
    c = mix(c, uLight, glow * mix(0.8, 0.5, uNight) * mix(0.35, 1.0, uFair));
    c = mix(c, uLight, 0.4 * uNight * uShine * exp(-far * far * 16.0));
    // the strokes, lighter and darker along the level
    c = mix(c, uShaft, smoothstep(0.54, 0.8, stroke) * mix(0.42, 0.1, uNight));
    c *= 1.0 - mix(0.05, 0.16, uNight) * smoothstep(0.52, 0.25, stroke);
    float fall = shafts(d) * smoothstep(0.1, 0.5, far) * (1.0 - smoothstep(1.3, 2.9, far)) * uFair * uShine;
    c = mix(c, uShaft, fall * mix(0.85, 0.26, uNight));

    float a = edge * mix(0.84, 1.0, smoothstep(0.3, 0.7, stroke));
    a *= 1.0 - (1.0 - uNight) * 0.45 * fall; // by day a shaft is paint lifted off the sheet
    a *= 1.0 - (1.0 - uNight) * 0.8 * exp(-far * far * 12.0) * uFair * uShine;
    // the pigment lies thicker in the paper's hollows
    a *= 1.0 + (0.5 - s) * 0.12;

    if (uNight > 0.5) {
      // the moon: a small crisp disc, its shadowed side just seen, three faint seas
      float R = mix(0.105, 0.085, uDock);
      vec2 m = d / R;
      float r = length(m), px = fwidth(r);
      float disc = (1.0 - smoothstep(1.0 - px, 1.0 + px, r)) * uShine * uFair;
      if (disc > 0.0) {
        vec3 n = vec3(m, sqrt(max(0.0, 1.0 - r * r)));
        float lit = smoothstep(-0.04, 0.26, dot(n, normalize(vec3(-0.62, 0.28, 0.62))));
        float seas = smoothstep(0.5, 0.15, length((m - vec2(-0.32, 0.3)) * vec2(1.0, 1.3))) + smoothstep(0.36, 0.1, length(m - vec2(-0.05, -0.18))) + 0.7 * smoothstep(0.3, 0.05, length(m - vec2(-0.52, -0.32)));
        vec3 face = mix(vec3(0.99, 0.965, 0.9), vec3(0.8, 0.81, 0.83), min(1.0, seas) * 0.7) * (0.86 + 0.14 * n.z);
        c = mix(c, mix(mix(c, uLight, 0.09), face, lit), disc);
        a = mix(a, 1.0, disc);
      }
    }
    a = min(a, 1.0) * uCap * uSky;
    gl_FragColor = vec4(laid(c, s) * a, a);
  }
`;

const STARS = {
  vertex: /* glsl */ `
    attribute vec4 star; // where in the sky (0 to 1 each way), how bright, its seed
    uniform vec2 uPixel; uniform vec3 uTints[3];
    varying vec2 vP; varying vec3 vTint; varying float vSize, vGlint;
    ${NOISE}${PARS}
    void main() {
      vec2 q = vec2(mix(uReach.x, uReach.y, star.x) * mix(1.0, 0.8, uDock), mix(mix(uReach.z, 0.05, 0.7), uReach.w, star.y));
      float seed = star.w, bright = star.z;
      float high = (q.y - uReach.z) / (uReach.w - uReach.z);
      float show = (1.0 - smoothstep(0.55, 0.85, outOf(q) + (fbm(q * 1.35 + 3.0) - 0.5) * 0.75)) * smoothstep(mix(0.3, 0.34, uDock), 0.55, high);
      show *= smoothstep(0.125, 0.24, length(q - uMoon)); // none on the moon, few in its light
      vec2 on = uAt + q * uScale, at = abs(on - vec2(0.0, 0.7)); // nor under the story's caption and controls
      show *= 1.0 - uDock * (1.0 - smoothstep(0.26, 0.32, at.x)) * (1.0 - smoothstep(0.05, 0.09, at.y));
      show *= 1.0 - uDock * smoothstep(0.76, 0.82, on.x);
      float twinkle = 1.0 - (0.18 + 0.3 * fract(seed * 91.7)) * (0.5 + 0.5 * sin(uTime * (0.35 + 1.1 * fract(seed * 37.3)) + seed * 40.0));
      vGlint = smoothstep(0.8, 0.9, bright);
      vSize = mix(0.66, 0.82, uDock) + 0.8 * bright;
      float half_ = vGlint > 0.0 ? 9.0 : 3.5;
      vP = position.xy * half_;
      vTint = uTints[int(fract(seed * 13.1) * 2.999)] * show * twinkle * (mix(0.42, 0.6, uDock) + 0.58 * bright) * uSky * uNight * uFair;
      gl_Position = vec4(uAt + q * uScale + vP * uPixel, 1.0, 1.0);
      if (show * uNight * uFair <= 0.001) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    }`,
  // light on the paper, not paint: added to what is there
  fragment: /* glsl */ `
    varying vec2 vP; varying vec3 vTint; varying float vSize, vGlint;
    ${LAID}
    void main() {
      float r = dot(vP, vP), v = exp(-r / (vSize * vSize * 1.6));
      vec2 a = abs(vP);
      v += vGlint * 0.7 * (exp(-a.y * a.y * 2.2 - a.x * 0.42) + exp(-a.x * a.x * 2.2 - a.y * 0.42)) * smoothstep(9.0, 3.0, max(a.x, a.y));
      gl_FragColor = vec4(laid(vTint * min(v, 1.0), tooth()), 0.0);
    }`,
};

const CLOUD = {
  vertex: /* glsl */ `
    attribute vec4 float_, dock_; // each: the middle of its base, how wide it is; then its picture, and how far back it is
    varying vec2 vUv, vQ, vIn; varying float vBack;
    ${PARS}
    void main() {
      vec3 at = mix(float_.xyz, dock_.xyz, uDock);
      float back = dock_.w, cell = float_.w;
      // each layer wanders on its own clock, the far ones slower and less
      at.x += mix(0.07, 0.025, back) * sin(uTime * mix(0.052, 0.03, back) + cell * 2.1);
      vIn = vec2(position.x + 0.5, position.y);
      vUv = (vec2(mod(cell, 2.0), floor(cell / 2.0)) + vIn) / vec2(2.0, 3.0);
      vQ = at.xy + vec2(position.x, (position.y - 0.16) * 0.5) * at.z;
      vBack = back;
      gl_Position = vec4(uAt + vQ * uScale, 1.0, 1.0);
    }`,
  fragment: /* glsl */ `
    uniform sampler2D uPuffs; uniform vec3 uShade, uBody, uLit, uLow, uMid, uLight;
    varying vec2 vUv, vQ, vIn; varying float vBack;
    ${PARS}${LAID}
    void main() {
      vec4 t = texture2D(uPuffs, vUv);
      // its base goes off into the low air, sooner the further back it is and toward its two ends, which are upright there;
      // and it is gone where the wash is, and, docked, before the map's edge can cut it
      float base = mix(0.22, 0.42, vBack) + 0.2 * smoothstep(0.2, 0.42, abs(vIn.x - 0.5));
      float there = t.r * smoothstep(0.1, base, vIn.y) * (1.0 - smoothstep(0.62, 0.95, outOf(vQ))) * uSky;
      there *= mix(1.0, smoothstep(0.02, 0.13, vQ.y), uDock);
      if (there <= 0.002) discard;
      vec3 air = mix(uLow, uMid, 0.8);
      float near = exp(-dot(vQ - uSource, vQ - uSource) * 0.7) * uShine;
      vec3 shade = mix(uShade, air, 0.06 + 0.34 * vBack), body = mix(uBody, air, 0.34 * vBack), lit = mix(uLit, uLight, near * mix(0.12, 0.45, uNight));
      lit = mix(lit, body, 0.3 * vBack * uNight);
      // three flat tones, their borders soft only as a brush leaves them
      vec3 c = mix(shade, body, smoothstep(0.38, 0.46, t.g));
      c = mix(c, lit, smoothstep(0.62, 0.7, t.g) * mix(1.0, 0.75 + 0.5 * near, uNight));
      c = mix(air, c, smoothstep(0.1, 0.36, vIn.y) * 0.6 + 0.4);
      gl_FragColor = vec4(laid(c, tooth()) * uCap * there, there);
    }`,
};

// ---- the clouds' pictures, painted once at the start: six of them, each a flat-based heap of five to nine great puffs
// with smaller ones breaking its outline. Red is how much cloud there is, green how lit it is from the upper left
const PICTURES = 6, PUFFS = 30;
const PUFFED = /* glsl */ `
  uniform vec3 uPuff[${PICTURES * PUFFS}];
  varying vec2 vAt;
  ${NOISE}
  void main() {
    vec2 grid = vAt * vec2(2.0, 3.0), cell = floor(grid), p = fract(grid) * vec2(2.0, 1.0);
    int first = int(cell.x + cell.y * 2.0 + 0.5) * ${PUFFS};
    vec2 own = cell * 9.0;
    p += (vec2(fbm(p * 7.0 + own), fbm(p * 7.0 + own + 40.0)) - 0.5) * 0.03 + (vec2(fbm(p * 24.0 + own), fbm(p * 24.0 + own + 40.0)) - 0.5) * 0.01;
    float inside = -1.0, top = -1.0, sum = 0.0;
    vec3 n = vec3(0.0);
    for (int i = 0; i < ${PUFFS}; i++) {
      vec3 b = uPuff[first + i];
      if (b.z <= 0.0) continue;
      vec2 d = (p - b.xy) / b.z;
      if (d.y < 0.0) d.y *= 0.6; // no waist where two meet: it goes down to its base as a wall
      float k = 1.0 - dot(d, d);
      inside = max(inside, k * b.z);
      if (k <= 0.0) continue;
      float z = sqrt(k) * b.z + b.z * 0.25, w = exp(z * 60.0);
      n += vec3(d, sqrt(k)) * w;
      sum += w;
    }
    float cover = smoothstep(0.0, 0.007, inside);
    float tone = 0.0;
    if (sum > 0.0) {
      n = normalize(n);
      tone = dot(n, normalize(vec3(-0.62, 0.66, 0.42))) * 0.62 + 0.36;
      tone = mix(0.2, tone, smoothstep(0.14, 0.42, p.y)); // down at the base it is all one shade
      tone += (p.y - 0.42) * 0.34 + (fbm(p * 11.0 + own) - 0.5) * 0.14;
    }
    // it keeps clear of its neighbours
    vec2 e = min(p, vec2(2.0, 1.0) - p);
    cover *= smoothstep(0.0, 0.04, min(e.x, e.y));
    // and its base is level, as cumulus is, only a little uneven
    cover *= smoothstep(0.155, 0.185, p.y + (fbm(vec2(p.x * 5.0, 2.0) + own) - 0.5) * 0.07);
    gl_FragColor = vec4(cover, clamp(tone, 0.0, 1.0), 0.0, 1.0);
  }
`;

function paintClouds(gl: THREE.WebGLRenderer) {
  const puffs: THREE.Vector3[] = [];
  for (let c = 0; c < PICTURES; c++) {
    const r = dice(41 + c * 17), own: THREE.Vector3[] = [], base = 0.16;
    const many = 5 + Math.floor(r() * 5), wide = 1.42, peak = 0.32 + 0.34 * r();
    for (let i = 0; i < many; i++) {
      const x = (i + 0.5 + (r() - 0.5) * 0.7) / many, off = Math.abs(x - peak) / Math.max(peak, 1 - peak);
      const size = Math.max((0.62 * wide) / many, lerp(0.27, 0.12, off ** 0.8) * (0.85 + 0.3 * r()));
      own.push(new THREE.Vector3(0.29 + x * wide, base + size * (0.55 + 0.55 * r() * (1 - off)), size));
    }
    // the tallest gets a second storey
    const king = own.reduce((a, b) => (b.z > a.z ? b : a));
    own.push(new THREE.Vector3(king.x + (r() - 0.4) * 0.14, king.y + king.z * 0.62, king.z * 0.66));
    const great = own.length;
    while (own.length < PUFFS) {
      const on = own[Math.floor(r() * great)], a = Math.PI * (0.05 + 0.9 * r()), size = Math.max(0.05, on.z * (0.36 + 0.26 * r()));
      own.push(new THREE.Vector3(on.x + Math.cos(a) * on.z * 0.74, Math.min(0.9 - size, on.y + Math.sin(a) * on.z * 0.74), size));
    }
    puffs.push(...own);
  }
  const target = new THREE.WebGLRenderTarget(1280, 960, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: { uPuff: { value: puffs } }, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vAt; void main() { vAt = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: PUFFED,
  }));
  quad.frustumCulled = false;
  // (painted once its shader is built, while the island is still a drawing: there is no sky over that)
  const scene = new THREE.Scene().add(quad), cam = new THREE.Camera();
  void programs(gl, [{ of: quad, cam, lit: [], into: target }]).then(() => {
    const was = gl.getRenderTarget();
    gl.setRenderTarget(target);
    gl.render(scene, cam);
    gl.setRenderTarget(was);
    quad.geometry.dispose();
    quad.material.dispose();
  });
  return target.texture;
}

export interface SkyAt {
  /** the camera it is seen with, and how far the island's rim reaches in it (half the frame's height is 1) */
  lens: THREE.PerspectiveCamera; reach: number;
  /** how much of it is there (0 to 1, with the paint); how far the island has docked; how far the page's words have the left */
  amount: number; dock: number; words: number;
  /** seconds since the last frame (0 under reduced motion) */
  dt: number;
}
export interface Sky {
  /** the wash's middle colour as it looks on the page: what the puddles mirror (camp.ts) */
  mid: THREE.Color;
  /** the six looks' colours, once their file is in */
  paint(looks: Paints): void;
  at(gl: THREE.WebGLRenderer, seen: SkyAt): void;
}

export function createSky(gl: THREE.WebGLRenderer, scene: THREE.Scene): Sky {
  const paper = new THREE.TextureLoader().load('/art/paper.webp');
  paper.wrapS = paper.wrapT = THREE.RepeatWrapping;
  paper.flipY = false;
  paper.generateMipmaps = false;
  paper.minFilter = THREE.LinearFilter;

  const raw = (hex: string) => new THREE.Color().setStyle(hex, THREE.LinearSRGBColorSpace); // (kept as the screen shows it)
  const now = Object.fromEntries(PAINT.map((k) => [`u${k[0].toUpperCase()}${k.slice(1)}`, { value: new THREE.Color() }]));
  const middle = now.uMid.value;
  let looks: THREE.Color[][][] | null = null; // [day, night][clear, rain, snow][paint]
  const U = {
    uAt: { value: new THREE.Vector2() }, uScale: { value: new THREE.Vector2(1, 1) }, uPixel: { value: new THREE.Vector2() },
    uReach: { value: new THREE.Vector4() }, uHeart: { value: new THREE.Vector2() }, uDock: { value: 0 }, uSource: { value: new THREE.Vector2() }, uMoon: { value: new THREE.Vector2() }, uShine: { value: 1 }, uAir: { value: 0.05 }, uOver: { value: 0 },
    uSky: { value: 0 }, uCap: { value: CAP.day }, uNight: { value: 0 }, uFair: { value: 1 }, uTime: { value: 40 },
    uPaper: { value: paper }, uSheet: { value: new THREE.Vector3(0, 0, 1) }, uTooth: { value: TOOTH.day },
    uPuffs: { value: paintClouds(gl) }, uTints: { value: [raw('#fff1dc'), raw('#f4f6ff'), raw('#cfdcff')] },
    ...now,
  };
  const add = (geometry: THREE.BufferGeometry, order: number, material: THREE.ShaderMaterialParameters) => {
    // at the far plane, after everything solid and before what else is seen through (fx.ts)
    const m = new THREE.Mesh(geometry, new THREE.ShaderMaterial({ uniforms: U, transparent: true, premultipliedAlpha: true, depthWrite: false, ...material }));
    m.frustumCulled = false;
    m.renderOrder = order;
    scene.add(m);
    return m;
  };
  // two pieces that meet at the map's edge, one paint: over it at the far plane; under it straight after the map itself
  // (dock.ts) and before all else that is solid, so that the low air lies on the map's end and on nothing that stands or
  // grows over it
  const piece = (low: boolean, how: THREE.ShaderMaterialParameters) =>
    add(new THREE.PlaneGeometry(2, 1).translate(0, 0.5, 0), -5, {
      vertexShader: /* glsl */ `
        uniform vec2 uAt, uScale; uniform float uDock, uAir, uOver; varying vec2 vQ;
        void main() {
          float edge = clamp(uAt.y + uOver, -1.0, 1.0); // (a little over it, since the map's corners stand higher than its middle)
          float foot = uDock < 1.0 ? -1.0 : clamp(uAt.y - uAir * uScale.y, -1.0, edge); // (docked, there is none under the low air)
          vec2 at = vec2(position.x, ${low ? 'mix(foot, edge, position.y)' : 'mix(edge, 1.0, position.y)'});
          vQ = (at - uAt) / uScale;
          gl_Position = vec4(at, 1.0, 1.0);
        }`,
      fragmentShader: WASH, ...how,
    });
  piece(false, {});
  piece(true, { transparent: false, depthTest: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });

  // ---- the stars: a few bright, many faint; loosely gathered, as chance gathers them
  const N = 180, r = dice(7), stars = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) stars.set([r(), r(), i < 9 ? 1 - i * 0.02 : 0.8 * r() ** 2.2, r()], i * 4);
  const starry = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(2, 2) as unknown as THREE.InstancedBufferGeometry);
  starry.instanceCount = N;
  starry.setAttribute('star', new THREE.InstancedBufferAttribute(stars, 4));
  const starMesh = add(starry, -4, { vertexShader: STARS.vertex, fragmentShader: STARS.fragment });

  // ---- the clouds
  const cloudy = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0) as unknown as THREE.InstancedBufferGeometry);
  cloudy.instanceCount = CLOUDS.length;
  cloudy.setAttribute('float_', new THREE.InstancedBufferAttribute(new Float32Array(CLOUDS.flatMap(([picture, , f]) => [...f, picture])), 4));
  cloudy.setAttribute('dock_', new THREE.InstancedBufferAttribute(new Float32Array(CLOUDS.flatMap(([, back, , d]) => [...d, back])), 4));
  const cloudMesh = add(cloudy, -3, {
    vertexShader: CLOUD.vertex, fragmentShader: CLOUD.fragment,
    // colour and cover go on as usual, but the page's share is set to the cap wherever the cloud is, not added to
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.ConstantAlphaFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
  });
  const cloudPaint = cloudMesh.material as THREE.ShaderMaterial;

  const mid = new THREE.Color(), v = new THREE.Vector3(), page = new THREE.Color();
  const two = (a: number[], b: number[], k: number) => a.map((x, i) => lerp(x, b[i], k));
  return {
    mid,
    paint(file) {
      looks = (['day', 'night'] as const).map((light) => (['clear', 'rain', 'snow'] as const).map((wx) => PAINT.map((k) => raw(file[light][wx].sky[k]))));
    },
    at(gl, { lens, reach, amount, dock, words, dt }) {
      // ---- the look, which is the page's
      const { night, rain, snow } = pageLook(), wet = Math.min(1, rain + snow);
      U.uNight.value = night;
      U.uFair.value = 1 - wet;
      U.uCap.value = cloudPaint.blendAlpha = lerp(CAP.day, CAP.night, night) * amount;
      U.uTooth.value = lerp(TOOTH.day, TOOTH.night, night);
      U.uSky.value = amount;
      U.uTime.value += dt;
      if (looks) {
        const of = (light: THREE.Color[][], i: number, out: THREE.Color) => out.copy(light[0][i]).lerp(light[1][i], rain).lerp(light[2][i], snow);
        Object.values(now).forEach((c, i) => of(looks![0], i, c.value).lerp(of(looks![1], i, page), night));
      }
      pageColour(night, rain, snow, page);
      mid.copy(middle).lerp(page, 1 - lerp(CAP.day, CAP.night, night));

      // ---- where it lies: round the island, then over the far edge of the map it docks on (dock.ts)
      v.set(0, 0, 0).project(lens);
      const x = v.x, y = v.y;
      const air = lens.getWorldDirection(v).setY(0).setLength(AIR).setY(EDGE.y).project(lens).y;
      lens.getWorldDirection(v).setY(0).setLength(EDGE.far).setY(EDGE.y).project(lens);
      const wide = lens.aspect, size = lerp(reach, 1.02 * (reach / 2) ** 0.35, dock);
      const { uAt, uScale } = U;
      U.uAt.value.set(lerp(x, x * 0.3, dock), dock > 0 ? lerp(y, v.y, dock) : y);
      U.uScale.value.set(size / wide, size);
      U.uDock.value = dock;
      // (from the map's edge itself and not from `uAt`, which is still on its way there while the island docks: measured from
      // that the low air has no depth, and the wash ends in a ruled line)
      U.uAir.value = Math.max(1e-3, (v.y - air) / size);
      U.uOver.value = 0.05 * dock;
      // it thins out inside the window's own edges, if they are nearer than it would reach
      const [l, rt, d, u] = two(two(REACH.film, REACH.page, words), REACH.dock, dock);
      U.uReach.value.set(
        Math.max(l, (-1.03 - uAt.value.x) / uScale.value.x), Math.min(rt, (1.03 - uAt.value.x) / uScale.value.x),
        Math.max(d, (-1 - uAt.value.y) / uScale.value.y), Math.min(u, (lerp(1, 1.18, dock) - uAt.value.y) / uScale.value.y),
      );
      U.uHeart.value.fromArray(two(HEART.float, HEART.dock, dock));
      // the sun is out before the moon comes: halfway, with the page mid-grey, neither shines
      U.uMoon.value.fromArray(two(MOON.float, MOON.dock, dock));
      if (night > 0.5) U.uSource.value.copy(U.uMoon.value);
      else U.uSource.value.fromArray(two(SUN.float, SUN.dock, dock));
      // docked in a narrow window they come in from its sides, so that they are seen at all
      const side = (x: number) => (x - uAt.value.x) / uScale.value.x;
      for (const at of [U.uSource.value, U.uMoon.value]) at.x = lerp(at.x, clamp(at.x, side(-0.92), side(0.5)), dock);
      U.uShine.value = smooth(clamp((Math.abs(night - 0.5) - 0.05) / 0.4));

      // ---- where the page's paper lies under it: the tile is fixed to the window, the canvas is not
      const box = gl.domElement.getBoundingClientRect(), dpr = gl.getPixelRatio();
      U.uSheet.value.set(box.left, box.top + box.height, dpr);
      U.uPixel.value.set(2 / box.width, 2 / box.height);
      starMesh.visible = night * (1 - wet) * amount > 1e-3;
    },
  };
}
