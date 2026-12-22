// THE PAINTER: a small brush (bristles that run dry), a wash (pigment that pools at its edge), and the roadside camp
// painted with them. Places are in scene units on the page: x right, y down, the die's place on the paper at 0,0.
// To repaint: node mockups/404/paint/bake.mjs, which runs this in a browser page. Nothing here ships.

// ---- chance, the same every time
let seed = 1;
const rnd = () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const ran = (a, b) => a + (b - a) * rnd();
const pick = (a) => a[Math.floor(rnd() * a.length)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => {
  const t = clamp((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const hash = (x, y) => {
  let h = Math.imul(x, 374761393) + Math.imul(y, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const noise1 = (x, y) => {
  const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v;
};
/** 0 to 1, about 0.5 */
const noise = (x, y, o = 3) => {
  let s = 0, a = 0.5, n = 0;
  for (let i = 0; i < o; i++) (s += a * noise1(x, y)), (n += a), (a /= 2), (x = x * 2.03 + 17), (y = y * 2.03 + 31);
  return s / n;
};

// ---- colour, mixed in OKLab so two pigments never go grey between them
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gam = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
const lab = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(hex.slice(i, i + 2), 16) / 255));
  const l = Math.cbrt(0.4122 * r + 0.5363 * g + 0.0515 * b), m = Math.cbrt(0.2119 * r + 0.6807 * g + 0.1074 * b), s = Math.cbrt(0.0883 * r + 0.2817 * g + 0.63 * b);
  return [0.2105 * l + 0.7936 * m - 0.0041 * s, 1.978 * l - 2.4286 * m + 0.4506 * s, 0.0259 * l + 0.7828 * m - 0.8087 * s];
};
const rgb = ([L, a, b]) => {
  const l = (L + 0.3963 * a + 0.2158 * b) ** 3, m = (L - 0.1056 * a - 0.0639 * b) ** 3, s = (L - 0.0895 * a - 1.2915 * b) ** 3;
  return [4.0767 * l - 3.3077 * m + 0.231 * s, -1.2684 * l + 2.6098 * m - 0.3413 * s, -0.0042 * l - 0.7034 * m + 1.7076 * s].map((v) => Math.round(255 * clamp(gam(clamp(v)))));
};
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const ramp = (stops, v) => {
  const p = clamp(v) * (stops.length - 1), i = Math.min(Math.floor(p), stops.length - 2);
  return mix(stops[i], stops[i + 1], p - i);
};
const css = (c, a = 1) => `rgb(${rgb(c).join(' ')} / ${a})`;
const shift = (c, d) => [c[0] + d, c[1], c[2]];
const labs = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v.map(lab)]));

// ---- six pigments and what they make: viridian, moss, ochre, umber, vermilion, white. Dark to light.
const DAY = labs({
  sky: ['#9fd0cf', '#d6e6d2', '#fbe3b0'],
  far: ['#86b9b4', '#a6cec3', '#cfe5d3'],
  mid: ['#2f7775', '#4f9583', '#86b985', '#c0d692'],
  leaf: ['#123a40', '#2f6d55', '#5f9440', '#a5bd41', '#dcd766'],
  grass: ['#205650', '#578f45', '#8fb13f', '#bccb4d', '#e2dd74'],
  path: ['#8d7446', '#bd9a5a', '#dfc080', '#f1dda6'],
  wood: ['#34292a', '#5d4433', '#94704a', '#cfa66a'],
  board: ['#8a6238', '#c4965a', '#e3bd7e', '#f3dba6'],
  four: ['#0e2226', '#143034', '#1d4342', '#33605a'],
  stone: ['#4b6a68', '#7d9790', '#b4c0a9', '#dcdcc0'],
  iron: ['#1c2a2d', '#2f4345', '#5b7572'],
  glass: ['#d9b25c', '#f0d88f', '#fbf0c8'],
  cloth: ['#5a2230', '#a3412f', '#d9703f', '#f3ae72'],
  shade: ['#12383f', '#1d5450'],
  gold: ['#d89a2e', '#f0c04e', '#fbe08c'],
});
const NIGHT = labs({
  sky: ['#1f3350', '#25405a', '#2c4c5e'],
  far: ['#27485a', '#27465a', '#2b4c5c'],
  mid: ['#15303f', '#1c3d4b', '#285059', '#386866'],
  leaf: ['#0c1e2a', '#112b36', '#193d43', '#24534f', '#35695a'],
  grass: ['#10272f', '#17363b', '#1f4644', '#2a574c', '#3a6a55'],
  path: ['#22373f', '#31494b', '#436058', '#577465'],
  wood: ['#10191f', '#1d2a30', '#33413f', '#4d5a50'],
  board: ['#262d2d', '#393d37', '#4c4c40', '#605c4a'],
  four: ['#7f9c9e', '#a3b9b2', '#c3d0c0', '#dfe2d0'],
  stone: ['#1b3039', '#2d4a50', '#46666a', '#628080'],
  iron: ['#0c1519', '#17242a', '#2c3b40'],
  glass: ['#ffb640', '#ffd873', '#fff3c4'],
  cloth: ['#22182a', '#3d2538', '#5c3946', '#7b5458'],
  shade: ['#06121b', '#0c222c'],
  gold: ['#e8a634', '#fccb58', '#ffe79a'],
});
// the same things in the lantern's light
const LAMP = labs({
  sky: ['#54533e', '#54533e'],
  far: ['#4d5d48', '#6b6d47'],
  mid: ['#3a4a38', '#66693c', '#a1903f', '#d6b154'],
  leaf: ['#2a3a26', '#5c5e2a', '#96852f', '#d6a93d', '#ffd876'],
  grass: ['#3b4a2c', '#76702c', '#b3953a', '#e8b949', '#ffe08a'],
  path: ['#7d5a30', '#bd853f', '#eeb557', '#ffe19a'],
  wood: ['#38241b', '#74482a', '#bd7c3c', '#f4bb62'],
  board: ['#6e4727', '#a8713a', '#d99c50', '#f7c878'],
  four: ['#dc9b4a', '#f3bf68', '#ffdc93', '#fff0c4'],
  stone: ['#5e4c34', '#9c7a45', '#dcac5c', '#ffdc92'],
  iron: ['#2a1c14', '#6e4524', '#cf8c3e'],
  glass: ['#ffb640', '#ffd873', '#fff3c4'],
  cloth: ['#5c2416', '#a8442a', '#e07a3c', '#ffc070'],
  shade: ['#14201c', '#24301f'],
  gold: ['#e8a634', '#fccb58', '#ffe79a'],
});

// ---- a sheet: P px to a scene unit, x0,y0 its top left
let P = 300, X0 = 0, Y0 = 0, theme = 'day', lamp = null;
const sheet = (w, h) => {
  const c = new OffscreenCanvas(Math.round(w * P), Math.round(h * P));
  const g = c.getContext('2d', { willReadFrequently: true });
  g.lineCap = 'round';
  g.lineJoin = 'round';
  return g;
};
const px = (x) => (x - X0) * P, py = (y) => (y - Y0) * P;

/** how much of the lantern falls on a place: a flat pool on the ground, round in the air */
const lit = (x, y, flat = true) => {
  if (theme === 'day' || !lamp) return 0;
  const dx = (x - lamp.x) / (flat ? 2.5 : 1.75), dy = (y - (flat ? lamp.gy : lamp.y)) / (flat ? 0.95 : 1.4);
  return clamp(1.12 * Math.exp(-(dx * dx + dy * dy) * 1.25) - 0.03);
};
/** a pigment at a value (0 dark to 1 light), in the light that falls there */
const paint = (what, v, x, y, flat) => {
  if (theme === 'day') return ramp(DAY[what], v);
  const l = lit(x, y, flat);
  return mix(ramp(NIGHT[what], v), ramp(LAMP[what], v), smooth(0, 0.85, l));
};

// ---- the brush
/** pts: [x, y] in scene units, w: width in scene units. The paint is thick at the start and breaks into hairs at the end */
function stroke(g, pts, w, col, { a = 0.92, dry = 0.35, jit = 0.035, taper = 0.55 } = {}) {
  const N = 14, q = [];
  // an even run of points along the line, smoothed through the ones given
  const seg = pts.length - 1;
  for (let i = 0; i <= N; i++) {
    const s = (i / N) * seg, k = Math.min(Math.floor(s), seg - 1), t = s - k;
    const p0 = pts[Math.max(k - 1, 0)], p1 = pts[k], p2 = pts[k + 1], p3 = pts[Math.min(k + 2, seg)];
    const f = (c) => 0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t * t * t);
    q.push([px(f(0)), py(f(1))]);
  }
  const W = w * P;
  const n = q.map((p, i) => {
    const b = q[Math.min(i + 1, N)], c = q[Math.max(i - 1, 0)], l = Math.hypot(b[0] - c[0], b[1] - c[1]) || 1;
    return [-(b[1] - c[1]) / l, (b[0] - c[0]) / l];
  });
  const wide = (t) => Math.min(1, taper + (1 - taper) * Math.sin(Math.min(1, t * 3.2) * Math.PI * 0.5)) * (1 - 0.45 * smooth(0.7, 1, t));
  // the body of the stroke
  const end = Math.max(4, Math.round(N * (1 - dry * 0.75)));
  g.beginPath();
  for (let i = 0; i <= end; i++) {
    const o = W * 0.46 * wide(i / N) * ran(0.9, 1.06);
    g.lineTo(q[i][0] + n[i][0] * o, q[i][1] + n[i][1] * o);
  }
  for (let i = end; i >= 0; i--) {
    const o = -W * 0.46 * wide(i / N) * ran(0.9, 1.06);
    g.lineTo(q[i][0] + n[i][0] * o, q[i][1] + n[i][1] * o);
  }
  g.closePath();
  g.fillStyle = css(col, a);
  g.fill();
  // its hairs
  const hairs = Math.max(3, Math.round(W / 2.6));
  for (let h = 0; h < hairs; h++) {
    const o = (h + ran(0.1, 0.9)) / hairs - 0.5, a0 = Math.floor(rnd() * 2.5), a1 = Math.round(N * (1 - dry * rnd() ** 1.6));
    g.strokeStyle = css(shift(col, (rnd() + rnd() - 1) * jit * 1.7), a * ran(0.45, 0.95));
    g.lineWidth = (W / hairs) * ran(0.7, 1.5);
    g.beginPath();
    for (let i = a0; i <= a1; i++) g.lineTo(q[i][0] + n[i][0] * o * W * wide(i / N), q[i][1] + n[i][1] * o * W * wide(i / N));
    g.stroke();
  }
}
/** one touch of a loaded brush, l long and w wide */
const dab = (g, x, y, l, w, ang, col, o = {}) => {
  const c = Math.cos(ang) * l * 0.5, s = Math.sin(ang) * l * 0.5, b = ran(-0.18, 0.18) * l;
  stroke(g, [[x - c, y - s], [x - s * b * 3, y + c * b * 3], [x + c, y + s]], w, col, { dry: 0.22, jit: 0.022, taper: 0.4, ...o });
};

/** what the paper's tooth does to thin paint: it catches the high points and misses the low ones */
function tooth(g, k = 1) {
  const { width: w, height: h } = g.canvas, d = g.getImageData(0, 0, w, h), a = d.data;
  for (let y = 0, i = 0; y < h; y++)
    for (let x = 0; x < w; x++, i += 4) {
      if (!a[i + 3]) continue;
      const t = noise1(x / 2.3, y / 2.3) * 0.6 + noise1(x / 5.1 + 40, y / 4.6) * 0.4, al = a[i + 3] / 255;
      a[i + 3] = 255 * al * (1 - k * (1 - smooth(t * 0.85 - 0.12, t * 0.85 + 0.22, al)));
      const v = 1 + (t - 0.5) * 0.055 * k;
      a[i] *= v;
      a[i + 1] *= v;
      a[i + 2] *= v;
    }
  g.putImageData(d, 0, 0);
}

/** a wash: field(x, y) is above 0 inside it. Pigment settles in the tooth and gathers in a line at the wet edge */
function wash(g, field, colour, { a = 0.5, edge = 0.05, rim = 0.35, rag = 0.1 } = {}) {
  const { width: w, height: h } = g.canvas, d = g.getImageData(0, 0, w, h), o = d.data;
  for (let j = 0, i = 0; j < h; j++)
    for (let k = 0; k < w; k++, i += 4) {
      const x = X0 + k / P, y = Y0 + j / P;
      let f = field(x, y);
      if (f < -rag * 1.6) continue;
      f += (noise(x * 5, y * 5, 4) - 0.5) * 2 * rag;
      if (f <= 0) continue;
      const wet = Math.exp(-(((f - edge * 0.45) / (edge * 0.4)) ** 2)) * rim * smooth(0.35, 0.7, noise(x * 2.2 + 9, y * 2.2, 2));
      const settle = 0.74 + 0.52 * noise(x * 1.7 + 50, y * 1.9, 4), grain = 0.9 + 0.2 * noise1(k / 2.4, j / 2.4);
      const [c, ca = 1] = colour(x, y);
      const al = clamp((smooth(0, edge * 0.3, f) * a * settle * grain + wet * a) * ca), [r, gr, b] = rgb(c), ba = o[i + 3] / 255, na = al + ba * (1 - al);
      if (!na) continue;
      o[i] = (r * al + o[i] * ba * (1 - al)) / na;
      o[i + 1] = (gr * al + o[i + 1] * ba * (1 - al)) / na;
      o[i + 2] = (b * al + o[i + 2] * ba * (1 - al)) / na;
      o[i + 3] = 255 * na;
    }
  g.putImageData(d, 0, 0);
}
const over = (g, top) => (g.drawImage(top.canvas, 0, 0), g);

// ---- the things of the camp
/** a mass of leaves: dark first, then the light side in smaller touches */
function clump(g, x, y, rx, ry, { size = 0.13, low = 0, high = 1, what = 'leaf', flat = false } = {}) {
  const area = rx * ry, count = Math.round((area / (size * size)) * 5.5);
  const passes = [[1.02, 0.05, 1.2, 1], [0.86, 0.3, 1, 0.9], [0.66, 0.56, 0.82, 0.62], [0.46, 0.82, 0.62, 0.3]];
  passes.forEach(([reach, v, s, many], p) => {
    for (let i = 0; i < count * many; i++) {
      const t = ran(0, Math.PI * 2), r = Math.sqrt(rnd()) * reach;
      // the light comes from the upper left: each lighter pass sits further that way
      const dx = Math.cos(t) * r * rx - p * 0.12 * rx, dy = Math.sin(t) * r * ry - p * 0.17 * ry;
      if (p > 1 && noise((x + dx) * 3.6, (y + dy) * 3.6, 2) < 0.42) continue;
      const ang = Math.atan2(dy + ry * 0.7, dx) + ran(-0.7, 0.7);
      dab(g, x + dx, y + dy, size * s * ran(0.75, 1.35), size * s * ran(0.42, 0.62), ang, paint(what, clamp(low + (high - low) * v + ran(-0.05, 0.05)), x + dx, y + dy, flat));
    }
  });
}
function trunk(g, pts, w, light = 0.45) {
  stroke(g, pts, w, paint('wood', 0.08, pts[0][0], pts[0][1], false), { dry: 0.05, taper: 1 });
  for (let i = 0; i < 5; i++) {
    const o = ran(-0.32, 0.05) * w;
    stroke(g, pts.map(([x, y]) => [x + o, y]), w * ran(0.12, 0.24), paint('wood', light * ran(0.6, 1.2), pts[0][0], pts[0][1], false), { dry: 0.6 });
  }
}
function tree(g, x, foot, top, spread, o = {}) {
  const h = foot - top;
  trunk(g, [[x + 0.04, foot], [x - 0.02, foot - h * 0.3], [x + 0.03, foot - h * 0.65]], 0.13 * spread + 0.03);
  for (const [dx, dy, r] of [[-0.12, 0.45, 0.34], [0.42, 0.44, 0.44], [-0.45, 0.5, 0.46], [0.05, 0.62, 0.56], [-0.3, 0.76, 0.42], [0.32, 0.8, 0.4], [0.02, 0.92, 0.34]])
    clump(g, x + dx * spread * ran(0.9, 1.1), foot - h * dy, r * spread, r * spread * 0.74, { size: 0.115 + 0.03 * spread, ...o });
}
function tuft(g, x, y, s = 1, v = 0.75) {
  const n = Math.round(ran(4, 7));
  for (let i = 0; i < n; i++) {
    const l = (i / (n - 1) - 0.5) * 1.3 + ran(-0.1, 0.1), h = 0.15 * s * ran(0.65, 1.15) * (1 - Math.abs(l) * 0.45);
    stroke(g, [[x + l * 0.05 * s, y], [x + l * 0.08 * s, y - h * 0.6], [x + l * 0.16 * s, y - h]], 0.026 * s, paint('grass', clamp(v + ran(-0.25, 0.2)), x, y), { dry: 0.15, taper: 0.9, jit: 0.02 });
  }
}
function stone(g, x, y, r) {
  dab(g, x + r * 0.35, y + r * 0.3, r * 2.5, r * 0.7, 0.05, paint('shade', 0, x, y), { a: 0.45 });
  dab(g, x, y, r * 2, r * 1.15, 0, paint('stone', 0.25, x, y), { dry: 0.02 });
  dab(g, x - r * 0.15, y - r * 0.22, r * 1.5, r * 0.6, -0.08, paint('stone', 0.8, x, y), { dry: 0.15 });
}
/** a far pine: a stem, then boughs that droop and widen on the way down */
function pine(g, x, foot, h, v, what = 'far') {
  const c = (d) => paint(what, clamp(v + d), x, foot - h * 0.5, false), w = h * ran(0.24, 0.32) + 0.03;
  stroke(g, [[x, foot], [x + ran(-0.01, 0.01), foot - h * 0.5], [x, foot - h]], h * 0.03 + 0.012, c(-0.2), { dry: 0.05, a: 0.85 });
  const n = Math.round(5 + h * 3.5);
  for (let i = 0; i < n; i++) {
    const t = (i + 0.25) / n, y = foot - h + h * 0.86 * t;
    for (let k = 0; k < 3; k++)
      for (const side of [-1, 1]) {
        const e = w * (0.16 + t * 0.9) * ran(0.45, 1.12), y1 = y + ran(-0.02, 0.04) * h;
        stroke(g, [[x, y1 - h * 0.02], [x + side * e * 0.6, y1 + h * 0.035], [x + side * e, y1 + h * ran(0.08, 0.12)]], (h * ran(0.4, 0.62)) / n, c(side < 0 ? ran(0, 0.35) : ran(-0.3, 0.05)), { dry: 0.55, a: 0.8, taper: 0.7 });
      }
  }
}
/** a farther tree with a round head */
function round(g, x, foot, h, r) {
  trunk(g, [[x, foot], [x + r * 0.05, foot - h * 0.4], [x - r * 0.04, foot - h * 0.7]], r * 0.13, 0.3);
  for (const [dx, dy, k] of [[0.5, 0.5, 0.55], [-0.5, 0.52, 0.6], [0.05, 0.72, 0.72], [-0.2, 0.92, 0.45]]) clump(g, x + dx * r, foot - h * dy, r * k, r * k * 0.8, { size: 0.062 + r * 0.07, what: 'mid', low: 0.02, high: 0.95 });
}

// ---- what somebody left at the camp
/** a ring of stones, and a kettle hung over what is left of the fire */
function fire(g, x, y) {
  dab(g, x + 0.2, y - 0.02, 0.62, 0.13, -0.08, paint('shade', 0.3, x, y), { a: 0.55, dry: 0.5 });
  const ring = [];
  for (let i = 0; i < 9; i++) ring.push([x + Math.cos((i / 9) * 6.283) * 0.19, y - 0.045 + Math.sin((i / 9) * 6.283) * 0.075]);
  ring.sort((a, b) => a[1] - b[1]);
  const st = ([a, b]) => {
    dab(g, a, b, 0.095, 0.07, 0, paint('stone', ran(0.05, 0.3), a, b), { dry: 0.02 });
    dab(g, a - 0.012, b - 0.016, 0.065, 0.032, -0.1, paint('stone', ran(0.65, 0.95), a, b), { dry: 0.1 });
  };
  ring.slice(0, 5).forEach(st);
  dab(g, x, y - 0.05, 0.27, 0.09, 0, paint('iron', 0.05, x, y), { dry: 0.05 });
  for (let i = 0; i < 9; i++) dab(g, x + ran(-0.09, 0.09), y - 0.055 + ran(-0.02, 0.02), 0.04, 0.02, ran(-0.8, 0.8), lab(pick(['#d8502c', '#f08a3c', '#ffc864'])), { dry: 0.1 });
  for (const [a, b] of [[-0.2, 0.0], [0.2, 0.0], [0.05, -0.1]]) stroke(g, [[x + a, y + b], [x + a * 0.5, y - 0.22], [x - a * 0.08, y - 0.44]], 0.022, paint('wood', 0.3 + (a < 0 ? 0.35 : 0), x, y), { dry: 0.02, taper: 1 });
  stroke(g, [[x, y - 0.42], [x, y - 0.36], [x, y - 0.29]], 0.009, paint('iron', 0.1, x, y), { dry: 0, taper: 1 });
  stroke(g, [[x - 0.055, y - 0.24], [x, y - 0.31], [x + 0.055, y - 0.24]], 0.012, paint('iron', 0.2, x, y), { dry: 0, taper: 1 });
  dab(g, x, y - 0.19, 0.15, 0.115, 0, paint('iron', 0.1, x, y), { dry: 0.02, taper: 0.7 });
  stroke(g, [[x + 0.06, y - 0.19], [x + 0.095, y - 0.21], [x + 0.115, y - 0.245]], 0.022, paint('iron', 0.15, x, y), { dry: 0, taper: 1 });
  dab(g, x - 0.03, y - 0.21, 0.06, 0.03, -0.5, paint('iron', 0.95, x, y), { dry: 0.3 });
  ring.slice(5).forEach(st);
  // a thread of smoke, thin paint
  stroke(g, [[x + 0.01, y - 0.46], [x + 0.06, y - 0.62], [x + 0.0, y - 0.78], [x + 0.07, y - 0.98]], 0.045, paint('sky', 1, x, y - 0.7, false), { a: 0.3, dry: 0.8 });
}
/** a blanket roll on its side, strapped */
function bedroll(g, x, y) {
  dab(g, x + 0.12, y + 0.015, 0.66, 0.1, -0.05, paint('shade', 0, x, y), { a: 0.7, dry: 0.4 });
  for (let i = 0; i < 9; i++) {
    const t = i / 8, dy = -0.2 + t * 0.185;
    stroke(g, [[x - 0.24, y + dy], [x, y + dy + ran(-0.004, 0.004)], [x + 0.23, y + dy - 0.004]], 0.04, paint('cloth', clamp(0.86 - t * 0.85 + ran(-0.06, 0.06)), x, y), { dry: 0.04, taper: 0.95 });
  }
  for (const q of [-0.17, -0.05, 0.13]) stroke(g, [[x + q, y - 0.215], [x + q + 0.016, y - 0.11], [x + q, y - 0.005]], q === -0.05 ? 0.03 : 0.036, q === -0.05 ? paint('path', 0.85, x, y) : paint('wood', 0.3, x, y), { dry: 0.04, taper: 1 });
  dab(g, x + 0.24, y - 0.105, 0.19, 0.11, 1.5, paint('cloth', 0.12, x, y), { dry: 0.02, taper: 0.7 });
  const sp = [];
  for (let i = 0; i < 9; i++) sp.push([x + 0.24 + Math.cos(i * 0.95) * (0.042 - i * 0.0042), y - 0.105 + Math.sin(i * 0.95) * (0.08 - i * 0.008)]);
  stroke(g, sp, 0.013, paint('cloth', 0.95, x, y), { dry: 0.1, taper: 1 });
}
/** a pack, leaned on whatever stands at x - 0.1 */
function pack(g, x, y) {
  dab(g, x + 0.14, y + 0.01, 0.5, 0.09, -0.06, paint('shade', 0, x, y), { a: 0.7, dry: 0.4 });
  for (let i = 0; i < 9; i++) {
    const t = i / 8 - 0.5;
    stroke(g, [[x + t * 0.27 + 0.02, y], [x + t * 0.3, y - 0.17], [x + t * 0.2 - 0.03, y - 0.34]], 0.056, paint('wood', clamp(0.62 - (t + 0.5) * 0.52 + ran(-0.07, 0.07)), x, y), { dry: 0.03, taper: 0.9 });
  }
  for (let i = 0; i < 6; i++) stroke(g, [[x - 0.14 + i * 0.052, y - 0.33 + Math.abs(i - 2.5) * 0.012], [x - 0.142 + i * 0.056, y - 0.25], [x - 0.135 + i * 0.054, y - 0.175 - Math.abs(i - 2.5) * 0.013]], 0.06, paint('wood', clamp(0.95 - i * 0.12), x, y), { dry: 0.06, taper: 0.9 });
  stroke(g, [[x - 0.16, y - 0.375], [x - 0.02, y - 0.395], [x + 0.12, y - 0.365]], 0.085, paint('cloth', 0.35, x, y), { dry: 0.03, taper: 0.9 });
  stroke(g, [[x - 0.15, y - 0.395], [x - 0.02, y - 0.415], [x + 0.08, y - 0.4]], 0.03, paint('cloth', 0.85, x, y), { dry: 0.4 });
  stroke(g, [[x - 0.01, y - 0.27], [x, y - 0.2], [x + 0.005, y - 0.12]], 0.024, paint('wood', 0.05, x, y), { dry: 0.05, taper: 1 });
  dab(g, x + 0.003, y - 0.15, 0.035, 0.03, 0, paint('path', 0.95, x, y), { dry: 0 });
}
const along = (pts, t) => {
  const s = clamp(t) * (pts.length - 1), i = Math.min(Math.floor(s), pts.length - 2), f = s - i;
  return pts[i].map((v, k) => v + (pts[i + 1][k] - v) * f);
};

/** the painting itself, for a wide window or a tall one */
function camp(th, c) {
  theme = th;
  seed = 404;
  P = c.P;
  X0 = c.x0;
  Y0 = c.y0;
  lamp = c.lamp;
  const g = sheet(c.w, c.h), night = th === 'night';
  const blob = (list) => (x, y) => Math.max(...list.map(([cx, cy, rx, ry]) => (1 - Math.hypot((x - cx) / rx, (y - cy) / ry)) * Math.min(rx, ry)));

  // the sky, wet on the paper
  wash(g, blob(c.sky), (x, y) => [paint('sky', smooth(c.top, -1.2, y), x, y, false)], { a: night ? 0.7 : 0.62, rag: 0.24, edge: 0.07, rim: 0.3 });
  // the far wood, pale and cool: a rise in the ground, pines on it, then rounder trees standing nearer, with mist between
  const line = c.rise;
  wash(g, (x, y) => Math.min(y - (line[0] + line[1] * Math.cos(x * line[2] + 2.4) + (noise(x * 1.6, 3) - 0.5) * 0.3), -0.75 - y, c.reach - Math.abs(x + 0.1) - Math.abs(y + 1.1) * 0.5 - noise(y * 2.2, x * 2.2) * 0.9), (x, y) => [paint('far', smooth(-2, -1, y), x, y, false)], { a: 0.62, rag: 0.05, edge: 0.05, rim: 0.3 });
  const pines = sheet(c.w, c.h);
  for (const t of c.pines) pine(pines, ...t);
  tooth(pines, 0.7);
  g.globalAlpha = 0.86;
  over(g, pines);
  g.globalAlpha = 1;
  wash(g, blob(c.mist), (x, y) => [paint('sky', 0.92, x, y, false)], { a: night ? 0.34 : 0.5, rag: 0.1, edge: 0.2, rim: 0 });
  const rounds = sheet(c.w, c.h);
  for (const t of c.rounds) round(rounds, ...t);
  tooth(rounds, 0.6);
  over(g, rounds);

  // the clearing: a thin wash first, then strokes that follow the ground, dark at the rim and light where the sun falls
  const inside = (x, y) => {
    const [cx, cy, rx, ry, low = ry] = c.ground;
    return 1 - Math.hypot((x - cx) / rx, (y - cy) / (y < cy ? ry * 0.96 : low)) + (noise(x * 1.3 + 7, y * 2.6, 3) - 0.5) * 0.34;
  };
  wash(g, (x, y) => inside(x, y) + 0.06, (x, y) => [paint('grass', 0.45, x, y)], { a: 0.55, rag: 0.07, edge: 0.05, rim: 0.4 });
  const field = sheet(c.w, c.h);
  const sun = (x, y) => {
    const d = Math.hypot((x - c.sun[0]) / c.sun[2], (y - c.sun[1]) / c.sun[3]);
    return clamp(1.02 - d * 0.62 + (noise(x * 1.5 + 3, y * 3.4, 3) - 0.5) * 0.62);
  };
  for (const [n, len, wid, lo] of [[c.w * 330, 0.42, 0.105, 0.03], [c.w * 330, 0.28, 0.062, 0.12], [c.w * 230, 0.17, 0.034, 0.2]])
    for (let i = 0; i < n; i++) {
      const x = ran(c.x0, c.x0 + c.w), y = ran(-1.35, c.y0 + c.h), e = inside(x, y);
      if (e < lo) continue;
      const lean = -0.05 + (noise(x * 0.8, y * 1.2, 2) - 0.5) * 0.9, l = len * ran(0.6, 1.3), v = sun(x, y);
      dab(field, x, y, l, wid * ran(0.7, 1.2), lean, paint('grass', v + ran(-0.07, 0.07), x, y), { dry: 0.55, jit: 0.03 });
    }
  tooth(field, 0.9);
  over(g, field);

  // the road: in from the left, past the die, on to the right
  const road = sheet(c.w, c.h);
  const half = (t) => along(c.road, t)[2];
  for (const [n, wid, base] of [[520, 0.1, 0.34], [420, 0.055, 0.66], [200, 0.028, 0.92]])
    for (let i = 0; i < n * c.roadLoad; i++) {
      const t = rnd(), [x, y] = along(c.road, t), [x2, y2] = along(c.road, t + 0.03), o = (rnd() + rnd() - 1) * 1.05, k = half(t);
      const edge = Math.abs(o);
      if (rnd() < smooth(0.1, 0, t) * 0.75) continue;
      const v = clamp(base - edge * 0.35 + (noise(x * 2, y * 5, 2) - 0.5) * 0.5 + 0.22 - 0.3 * smooth(0.3, 1.6, Math.hypot((x - c.sun[0]) / c.sun[2], (y - c.sun[1]) / c.sun[3])));
      dab(road, x, y + o * k, ran(0.16, 0.36), wid * ran(0.7, 1.2), Math.atan2(y2 - y, x2 - x || 0.01) + ran(-0.1, 0.1), paint('path', v, x, y + o * k), { dry: 0.6, jit: 0.028 });
    }
  // on a tall sheet a second track comes up it from the foot of the picture
  if (c.track)
    for (const [n, wid, base] of [[420, 0.11, 0.3], [340, 0.06, 0.6], [150, 0.03, 0.88]])
      for (let i = 0; i < n; i++) {
        const t = rnd(), [x, y, k0] = along(c.track, t), [x2, y2] = along(c.track, t + 0.04), k = k0 * (0.72 + 0.6 * noise(t * 7 + 3, n)), o = (rnd() + rnd() - 1) * 1.05;
        if (rnd() < smooth(0.16, 0, t) * 0.8) continue;
        const v = clamp(base - Math.abs(o) * 0.35 + (noise(x * 3 + o, y * 4, 2) - 0.5) * 0.5 + 0.18 - 0.26 * smooth(0.3, 1.5, y));
        dab(road, x + o * k, y, ran(0.16, 0.34), wid * ran(0.7, 1.2), rnd() < 0.5 ? Math.atan2(y2 - y, x2 - x) + ran(-0.3, 0.3) : ran(-0.35, 0.1), paint('path', v, x, y), { dry: 0.6, jit: 0.028 });
      }
  tooth(road, 1);
  over(g, road);

  // shadows lie on the ground, away from the light, before anything stands in them
  const cast = sheet(c.w, c.h);
  wash(cast, blob(c.casts), (x, y) => [paint('shade', 0.7, x, y)], { a: 0.42, rag: 0.09, edge: 0.05, rim: 0 });
  // one low sun, up on the left: a thing h tall lays its top 0.68 h to the right and a little up the page
  const letter = glyph('4', 1.5, 1.7, 1.95, 0.85, 1.75);
  wash(cast, (x, y) => {
    const X = x + (noise(x * 9, y * 9, 2) - 0.5) * 0.05, Y = y + (noise(x * 9 + 40, y * 9, 2) - 0.5) * 0.03, h = (c.foot - Y) / 0.27;
    return h > -0.06 && c.fours.some((f) => letter(X - f - 0.68 * h, -Math.max(h, 0.01))) ? 0.1 : -1;
  }, (x, y) => [paint('shade', 0.15, x, y), 1 - 0.4 * smooth(0, 0.4, c.foot - y)], { a: 0.86, rag: 0.01, edge: 0.02, rim: 0 });
  for (const [x, y, h] of c.posts)
    for (let i = 0; i < 4; i++) stroke(cast, [[x, y], [x + h * 0.34, y - h * 0.1], [x + h * 0.68, y - h * 0.2]], 0.07 - i * 0.012, paint('shade', 0.2, x, y), { a: 0.42, dry: 0.4, taper: 1 });
  tooth(cast, 0.12);
  g.globalCompositeOperation = 'source-atop';
  over(g, cast);
  g.globalCompositeOperation = 'source-over';

  // the wood at the clearing's back, and the undergrowth at its foot
  const wood = sheet(c.w, c.h);
  for (const t of c.trees) tree(wood, ...t);
  for (const [x, y, rx, ry, hi = 0.9] of c.bushes) clump(wood, x, y, rx, ry, { size: 0.1, high: hi, low: 0.02 });
  tooth(wood, 0.55);
  over(g, wood);

  // the small things, last
  const last = sheet(c.w, c.h);
  fire(last, ...c.fire);
  for (const [x, y, r] of c.stones) stone(last, x, y, r);
  for (let i = 0; i < c.tufts; i++) {
    const x = ran(c.x0 + 0.3, c.x0 + c.w - 0.3), y = ran(-0.95, c.low ?? 0.85), e = inside(x, y);
    if (e < 0.05 || e > 0.62 || noise(x * 3, y * 4, 2) < 0.44) continue;
    if (c.track && y > 0.1) {
      const [tx, , tk] = along(c.track, (1.6 - y) / 1.4);
      if (Math.abs(x - tx) < tk * 0.8) continue;
    }
    if (c.road.some((_, k) => k && Math.abs(y - along(c.road, (x - c.road[0][0]) / (c.road[c.road.length - 1][0] - c.road[0][0]))[1]) < 0.2)) continue;
    tuft(last, x, y, ran(0.75, 1.15) * (1 + y * 0.3), sun(x, y) + 0.08);
  }
  wash(last, blob(c.dark.map(([x, y, rx, ry]) => [x, y - 0.02, rx * 1.1, ry * 0.9])), (x, y) => [paint('grass', 0.02, x, y)], { a: 0.55, rag: 0.08, edge: 0.08, rim: 0 });
  // the near edge is the darkest: leaves and blades with their backs to the light
  for (const [x, y, rx, ry] of c.dark) {
    clump(last, x, y, rx, ry, { size: 0.12, low: 0, high: 0.42 });
    for (let i = 0; i < 5; i++) tuft(last, x + ran(-1, 1) * rx, y + ry * 0.4, ran(1.5, 2.1), 0.1);
  }
  for (const [x, y] of c.flowers)
    for (let i = 0; i < 5; i++) dab(last, x + ran(-0.13, 0.13), y + ran(-0.07, 0.07), 0.035, 0.028, ran(0, 3), paint('stone', 1, x, y), { dry: 0 });
  tooth(last, 0.4);
  over(g, last);
  {
    // the sides end in paint, not in a cut
    const d = g.getImageData(0, 0, g.canvas.width, g.canvas.height);
    for (let j = 0, i = 3; j < d.height; j++)
      for (let k = 0; k < d.width; k++, i += 4) d.data[i] *= smooth(0.05, 0.075, Math.min(k, d.width - k) / P - noise(k / P * 3, (j / P) * 7, 4) * 0.4 + 0.1);
    g.putImageData(d, 0, 0);
  }
  return g;
}

const WIDE = {
  P: 250, x0: -3.75, y0: -2.6, w: 7.5, h: 3.65, top: -2.3, reach: 3.1, foot: 0.41, fours: [-1.31, 1.33],
  lamp: { x: -2.2, y: -1.3, gy: 0.0 },
  sky: [[-1.1, -1.4, 2.1, 0.95], [1.3, -1.35, 1.9, 0.85], [0.1, -1.2, 2.7, 0.8]],
  rise: [-1.3, 0.16, 1.1],
  pines: [[-1.72, -1.1, 0.95, 0.3], [-1.5, -1.05, 0.7, 0.45], [-1.28, -1.1, 1.0, 0.35], [-1.06, -1.05, 0.55, 0.55], [-0.62, -1.05, 0.42, 0.7], [-0.12, -1.0, 0.32, 0.8], [0.98, -1.05, 0.5, 0.7], [1.2, -1.05, 0.78, 0.5], [1.42, -1.05, 0.6, 0.5], [1.66, -1.1, 0.98, 0.35], [1.9, -1.1, 0.8, 0.4]],
  mist: [[-1.4, -1.08, 1.3, 0.24], [1.5, -1.06, 1.2, 0.22], [0.1, -1.1, 1.2, 0.2]],
  rounds: [[-1.95, -0.92, 0.62, 0.3], [-1.02, -0.98, 0.42, 0.2], [2.02, -0.92, 0.6, 0.27], [1.18, -0.98, 0.32, 0.15]],
  ground: [0, -0.2, 3.45, 1.02],
  sun: [0.1, -0.08, 1.95, 0.72],
  road: [[-3.7, 0.55, 0.12], [-3, 0.47, 0.18], [-2, 0.3, 0.22], [-0.9, 0.12, 0.24], [0.2, 0.06, 0.24], [1.2, 0, 0.2], [2, -0.16, 0.16], [2.6, -0.38, 0.12], [3.1, -0.62, 0.08]],
  roadLoad: 1.4,
  casts: [[-2.3, -0.6, 1.0, 0.24], [2.5, -0.66, 0.8, 0.2], [-1.35, -0.88, 0.5, 0.1]],
  posts: [[-2.6, 0.14, 1.9], [2.48, 0.16, 1.5]],
  trees: [[-2.85, -0.62, -2.28, 0.78], [-2.2, -0.85, -1.82, 0.46], [2.85, -0.62, -2.0, 0.66]],
  bushes: [[-3.1, -0.45, 0.36, 0.24], [-2.6, -0.62, 0.38, 0.22], [-1.95, -0.86, 0.36, 0.17], [-1.4, -0.95, 0.28, 0.12], [1.5, -0.94, 0.32, 0.14], [2.05, -0.84, 0.34, 0.18], [2.65, -0.62, 0.38, 0.2], [3.15, -0.42, 0.3, 0.22]],
  fire: [-0.46, -1.05],
  stones: [[-2.25, 0.62, 0.075], [-2.1, 0.66, 0.045], [2.05, 0.2, 0.055], [2.8, 0.36, 0.06], [1.75, 0.62, 0.06]],
  dark: [[-2.75, 0.58, 0.34, 0.09], [-2.2, 0.62, 0.22, 0.07], [2.75, 0.48, 0.4, 0.12], [2.2, 0.6, 0.26, 0.08]],
  tufts: 240,
  flowers: [[-0.75, 0.56], [2.2, 0.42]],
};
const TALL = {
  P: 212, x0: -2.35, y0: -4.85, w: 4.7, h: 6.6, top: -4.5, low: 1.4, reach: 2.6, foot: 0.41, fours: [-1.24, 1.24],
  lamp: { x: -1.05, y: -1.75, gy: -0.1 },
  sky: [[-0.5, -2.7, 2.0, 1.95], [0.7, -2.6, 1.9, 1.85], [0, -1.6, 2.4, 1]],
  rise: [-1.55, 0.2, 1.3],
  pines: [[-1.45, -1.0, 2.1, 0.3], [-1.12, -1.05, 1.5, 0.4], [-0.82, -1.0, 0.75, 0.55], [-0.12, -1.0, 0.45, 0.75], [0.85, -1.05, 0.7, 0.6], [1.12, -1.05, 1.35, 0.4], [1.5, -1.0, 2.0, 0.3]],
  mist: [[-1.2, -1.12, 1, 0.26], [1.2, -1.1, 1, 0.26], [0, -1.1, 1, 0.2]],
  rounds: [[-1.02, -0.95, 0.5, 0.24], [1.05, -0.95, 0.46, 0.2]],
  ground: [0, -0.2, 2.7, 1.0, 1.78],
  sun: [0.1, -0.08, 1.4, 0.74],
  road: [[-2.4, 0.5, 0.2], [-1.4, 0.26, 0.23], [-0.6, 0.1, 0.24], [0.2, 0.06, 0.24], [1.1, -0.02, 0.2], [1.8, -0.22, 0.16], [2.4, -0.5, 0.12]],
  track: [[-0.75, 1.6, 0.46], [-0.42, 1.2, 0.4], [0.02, 0.85, 0.33], [0.2, 0.55, 0.27], [0.05, 0.2, 0.2]],
  roadLoad: 0.9,
  casts: [[-1.6, -0.6, 0.8, 0.22], [1.6, -0.62, 0.6, 0.18]],
  posts: [[-1.6, -0.5, 1.6], [1.15, -1.34, 1.2]],
  trees: [[-1.85, -0.85, -4.1, 0.95], [-2.0, -0.62, -2.7, 0.75], [2.0, -0.85, -4.3, 0.85], [2.1, -0.62, -2.6, 0.7]],
  bushes: [[-1.75, -0.7, 0.42, 0.24], [-1.1, -0.9, 0.36, 0.16], [1.25, -0.9, 0.36, 0.18], [1.85, -0.62, 0.42, 0.24]],
  fire: [-0.44, -1.05],
  stones: [[-1.0, 0.78, 0.075], [-0.86, 0.83, 0.045], [1.25, 0.9, 0.07], [0.35, 1.3, 0.06]],
  dark: [[-1.75, 1.12, 0.42, 0.14], [-1.15, 1.32, 0.3, 0.09], [1.75, 1.08, 0.42, 0.15], [1.25, 1.3, 0.28, 0.09]],
  tufts: 320,
  flowers: [[1.0, 0.72], [-1.35, 0.95], [0.95, 1.14]],
};

// ---- the kit: everything that stands in front of the painting on its own. One sheet, cells in scene units
const KIT = { w: 6.5, h: 4.35 };
/** paints one cell with its own middle-bottom at 0,0 (or its top left, for flat ones) */
function cell(g, x, y, w, h, ox, oy, draw, at, k = 0.6) {
  X0 = -ox;
  Y0 = -oy;
  const s = sheet(w, h);
  if (theme === 'night') lamp = at;
  draw(s);
  tooth(s, k);
  g.drawImage(s.canvas, Math.round(x * P), Math.round(y * P));
}
/** is this place inside the lettering? tall: its height, standing on 0,0. The cell is w by h with 0,0 at ox,oy */
function glyph(text, tall, w, h, ox, oy) {
  const R = 220, c = new OffscreenCanvas(w * R, h * R), m = c.getContext('2d');
  m.font = `600 ${(tall / 0.7) * R}px Display`;
  m.textAlign = 'center';
  m.fillText(text, ox * R, oy * R);
  const d = m.getImageData(0, 0, c.width, c.height).data;
  return (x, y) => {
    const X = Math.round((x + ox) * R), Y = Math.round((y + oy) * R);
    return X >= 0 && Y >= 0 && X < c.width && Y < c.height && d[(Y * c.width + X) * 4 + 3] > 127;
  };
}
/** lettering done with the brush: a ground coat, strokes the long way of each limb, an edge that breaks here and there.
    k: the brush, against the one for a letter 1.5 tall */
function lettered(g, text, tall, [cw, ch, ox, oy], colour, k = tall / 1.5, many = 420) {
  const at = glyph(text, tall, cw, ch, ox, oy), { width: w, height: h } = g.canvas;
  // the outline wobbles a little, as a loaded brush does round a corner
  const on = (x, y) => at(x + (noise((x * 7) / k, (y * 7) / k, 2) - 0.5) * 0.045 * k, y + (noise((x * 7) / k + 30, (y * 7) / k, 2) - 0.5) * 0.045 * k);
  const im = g.getImageData(0, 0, w, h);
  for (let j = 0, i = 0; j < h; j++)
    for (let q = 0; q < w; q++, i += 4) {
      const x = X0 + q / P, y = Y0 + j / P;
      if (on(x, y)) im.data.set([...rgb(colour(0.32 + (noise((x * 3) / k, (y * 3) / k, 3) - 0.5) * 0.5, x, y)), 250], i);
    }
  g.putImageData(im, 0, 0);
  for (const wid of [0.1 * k, 0.05 * k])
    for (let i = 0; i < many; i++) {
      const x = ran(-ox, cw - ox), y = ran(-tall * 1.05, 0);
      if (!on(x, y)) continue;
      let best = 0, ang = 0, from = 0;
      for (let a = 0; a < Math.PI; a += Math.PI / 16) {
        const run = (s) => {
          let t = 0;
          while (t < tall && on(x + Math.cos(a) * t * s, y + Math.sin(a) * t * s)) t += 0.02 * k;
          return t;
        };
        const f = run(1), b = run(-1);
        if (f + b > best) (best = f + b), (ang = a), (from = b);
      }
      const l = Math.min(best, ran(0.3, 0.75) * k), s = -Math.min(from, l * rnd()), c = Math.cos(ang), q = Math.sin(ang);
      // lighter toward the upper left, and where the left edge of a limb turns to the light
      const rim = on(x - wid * 1.1, y - wid * 0.5) ? 0 : 0.5;
      const v = clamp(0.14 + rim + (0.35 - ((x + y) / k + 0.75) * 0.16) * 0.5 + ran(-0.1, 0.12)), e = s + l - wid * 0.4;
      stroke(g, [[x + c * s, y + q * s], [x + c * (s + e) * 0.5, y + q * (s + e) * 0.5], [x + c * e, y + q * e]], wid * ran(0.6, 1), colour(v, x, y), { dry: 0.7, a: 0.7, jit: 0.03 });
    }
  const ink = g.getImageData(0, 0, w, h), near = (x, y, q) => on(x + q, y) || on(x - q, y) || on(x, y + q) || on(x, y - q) || on(x + q * 0.7, y + q * 0.7) || on(x - q * 0.7, y - q * 0.7);
  for (let j = 0, i = 3; j < h; j++)
    for (let q = 0; q < w; q++, i += 4) {
      const x = X0 + q / P, y = Y0 + j / P;
      if (ink.data[i] && !on(x, y)) ink.data[i] *= near(x, y, 0.018 * k) ? 1 : near(x, y, 0.045 * k) ? 0.6 * smooth(0.5, 0.7, noise((x * 14) / k, (y * 14) / k, 2)) : 0;
    }
  g.putImageData(ink, 0, 0);
}
/** a big 4, 1.5 tall, on its foot at 0,0 */
function four(g) {
  lettered(g, '4', 1.5, [1.7, 1.95, 0.85, 1.75], (v, x, y) => paint('four', v, x, y, false));
  // grass over its foot, so it stands in the clearing and not on it
  for (let i = 0; i < 11; i++) tuft(g, ran(-0.02, 0.62), ran(0.02, 0.09), ran(0.65, 1.05), ran(0.45, 0.85));
}
function kit(th) {
  theme = th;
  seed = 20;
  P = 320;
  lamp = null;
  const g = sheet(KIT.w, KIT.h);
  // the two 4s: the left one stands nearer the lantern, which is on its left; the right one catches less
  cell(g, 0, 0, 1.7, 1.95, 0.85, 1.75, four, { x: -1.0, y: -1.2, gy: 0 }, 0.75);
  cell(g, 1.75, 0, 1.7, 1.95, 0.85, 1.75, four, { x: -1.85, y: -1.0, gy: 0 }, 0.75);
  // the lantern's post: 2 tall, its arm to the right
  cell(g, 3.5, 0, 1.35, 2.35, 0.75, 2.2, (s) => {
    bedroll(s, -0.38, -0.03);
    trunk(s, [[0.02, 0.02], [-0.015, -0.9], [0.01, -2.02]], 0.1, 0.62);
    stroke(s, [[-0.1, -1.86], [0.2, -1.9], [0.5, -1.87]], 0.06, paint('wood', 0.2, 0.3, -1.8, false), { dry: 0.08, taper: 1 });
    stroke(s, [[-0.08, -1.88], [0.2, -1.92], [0.46, -1.89]], 0.022, paint('wood', 0.85, 0.3, -1.8, false), { dry: 0.5 });
    stroke(s, [[0.02, -1.55], [0.12, -1.72], [0.27, -1.86]], 0.042, paint('wood', 0.25, 0.2, -1.6, false), { dry: 0.1, taper: 1 });
    for (let i = 0; i < 6; i++) tuft(s, ran(-0.12, 0.14), ran(0.02, 0.07), ran(0.7, 1), ran(0.4, 0.8));
  }, { x: 0.5, y: -1.4, gy: 0 });
  // the lantern, hung from 0,0
  cell(g, 4.85, 0, 0.6, 0.75, 0.3, 0.05, (s) => {
    const k = (v) => paint('iron', v, 9, 9, false), gl = (v) => ramp((th === 'day' ? DAY : NIGHT).glass, v);
    stroke(s, [[0, -0.02], [0.004, 0.05], [0, 0.12]], 0.022, k(0.2), { dry: 0, taper: 1 });
    for (let i = 0; i < 9; i++) stroke(s, [[-0.1 + i * 0.025, 0.24], [-0.105 + i * 0.026, 0.36], [-0.095 + i * 0.024, 0.5]], 0.05, gl(clamp(0.75 - Math.abs(i - 4) * 0.13 + ran(-0.1, 0.1))), { dry: 0.05, taper: 1 });
    dab(s, 0.0, 0.39, 0.15, 0.085, Math.PI / 2, gl(1), { dry: 0.1 });
    for (const x of [-0.125, 0, 0.125]) stroke(s, [[x * 0.92, 0.22], [x * 1.06, 0.36], [x * 0.92, 0.51]], x ? 0.028 : 0.014, k(x < 0 ? 0.6 : 0.15), { dry: 0.02, taper: 1 });
    stroke(s, [[-0.175, 0.215], [0, 0.2], [0.175, 0.215]], 0.05, k(0.15), { dry: 0.02, taper: 0.9 });
    stroke(s, [[-0.09, 0.155], [0, 0.145], [0.09, 0.155]], 0.075, k(0.25), { dry: 0.02, taper: 0.9 });
    stroke(s, [[-0.13, 0.19], [-0.05, 0.15], [0.02, 0.14]], 0.02, k(0.95), { dry: 0.4 });
    stroke(s, [[-0.145, 0.525], [0, 0.54], [0.145, 0.525]], 0.055, k(0.1), { dry: 0.02, taper: 0.9 });
    stroke(s, [[-0.13, 0.512], [-0.04, 0.52], [0.05, 0.52]], 0.016, k(0.9), { dry: 0.4 });
  }, null, 0.4);
  // blades over the die's foot, once it lies still
  cell(g, 0, 2.95, 1.4, 0.4, 0.7, 0.3, (s) => {
    for (const [x, y, k] of [[-0.43, -0.03, 0.8], [-0.3, 0.02, 1.05], [-0.17, 0.05, 0.7], [0.1, 0.06, 0.8], [0.3, 0.02, 1.1], [0.42, -0.03, 0.75]]) tuft(s, x, y, k, 0.62);
  }, { x: -2.2, y: 0, gy: 0 }, 0.4);
  // dust: three puffs of the road's own colour
  for (let i = 0; i < 3; i++)
    cell(g, 2.6 + i * 0.55, 2.95, 0.5, 0.4, 0.25, 0.2, (s) => {
      for (let k = 0; k < 9; k++) dab(s, ran(-0.12, 0.12), ran(-0.07, 0.07), ran(0.1, 0.17), ran(0.06, 0.1), ran(-0.6, 0.6), ramp((th === 'day' ? DAY : LAMP).path, ran(0.5, 1)), { a: 0.6, dry: 0.5 });
    }, null, 1);
  // the 20's flourish: a fan of gold strokes, opening from 0,0
  cell(g, 4.3, 2.95, 1.9, 1.15, 0.95, 1.1, (s) => {
    for (let i = 0; i < 13; i++) {
      const a = -Math.PI * (0.1 + (i / 12) * 0.8) + ran(-0.03, 0.03), r0 = ran(0.64, 0.7), r1 = r0 + (i % 3 ? ran(0.1, 0.17) : ran(0.24, 0.3));
      const at = (r, b = 0) => [Math.cos(a + b) * r, Math.sin(a + b) * r];
      stroke(s, [at(r0), at((r0 + r1) / 2, 0.02), at(r1, 0.05)], i % 3 ? 0.024 : 0.038, ramp((th === 'day' ? DAY : NIGHT).gold, ran(0.4, 1)), { dry: 0.6, taper: 0.15 });
    }
  }, null, 0.9);
  return g;
}

/** the signpost, in parts, so a board can be any length: long planks to crop, the pointed ends that go over them (they
    fade in over the plank's last strokes), a long post to crop from the top, and the small things between. A board is
    0.32 high, and 0,0 is the middle of its square end (or of the place where a point begins) */
const SIGN = { w: 4, h: 3.5 };
function planks(g, len, left, point) {
  const sg = left ? -1 : 1, X = (x) => x * sg, wood = (v, x = 0) => {
    // by night the lantern, off to the left, warms the near end; the cut can fall anywhere, so the rest is even
    if (theme === 'day') return ramp(DAY.board, clamp(v));
    const glow = left ? (point ? 0.44 + x * 0.5 : 0.44) : point ? 0.36 : 0.36 + 0.34 * Math.exp(-Math.max(0, x) * 2.4);
    return mix(ramp(NIGHT.board, clamp(v)), ramp(LAMP.board, clamp(v)), glow);
  };
  const top = (x) => -0.158 + (noise(x * 3 + (left ? 20 : 0), g.canvas.width, 2) - 0.5) * 0.016, bot = (x) => 0.158 + (noise(x * 3 + 9, g.canvas.height + seed % 7, 2) - 0.5) * 0.018;
  const line = [];
  if (point) line.push([0, top(0)], [0.15, top(0.15)], [0.29, top(0.29)], [0.36, -0.1], [0.4, -0.075], [0.46, 0.008], [0.41, 0.052], [0.4, 0.075], [0.31, bot(0.3)], [0.14, bot(0.14)], [0, bot(0)]);
  else {
    // the square end: sawn, then split and chipped by weather
    for (let i = 0; i <= 12; i++) line.push([(i / 12) * len, top((i / 12) * len)]);
    for (let i = 12; i >= 0; i--) line.push([(i / 12) * len, bot((i / 12) * len)]);
    line.push([0.012, 0.09], [0.035, 0.066], [0.004, 0.055], [-0.012, 0.0], [0.0, -0.04], [0.022, -0.056], [-0.008, -0.075]);
  }
  const shape = (dx, dy) => {
    g.beginPath();
    for (const [x, y] of line) g.lineTo(px(X(x) + dx), py(y + dy));
    g.closePath();
  };
  // its thickness, seen from below and on the side away from the sun
  g.fillStyle = css(wood(0));
  for (const q of [0.012, 0.024, 0.036]) shape(q * 0.45, q), g.fill();
  shape(0, 0);
  g.save();
  g.clip();
  const row = (y) => 0.74 - ((y + 0.16) / 0.32) * 0.3;
  const L = point ? 0.5 : len;
  for (let y = -0.17; y < 0.18; y += 0.034)
    for (let x = -0.05; x < L; x += 0.5) stroke(g, [[X(x), y], [X(x + 0.3), y + ran(-0.006, 0.006)], [X(x + 0.62), y]], 0.05, wood(row(y) + ran(-0.05, 0.05), x), { dry: 0.12, taper: 1, jit: 0.02 });
  for (let i = 0; i < L * 16; i++) {
    const x = ran(-0.1, L), y = ran(-0.13, 0.13);
    dab(g, X(x), y, ran(0.16, 0.5), ran(0.025, 0.06), ran(-0.05, 0.05), wood(row(y) + pick([-0.24, -0.14, 0.12, 0.2]) + ran(-0.04, 0.04), x), { a: 0.6, dry: 0.6 });
  }
  // grain: a few long lines that bend round a knot, and splits running in from the end
  const kx = point ? 9 : ran(0.62, 0.9), ky = ran(-0.06, 0.07);
  for (const y0 of [-0.115, -0.07, -0.012, 0.045, 0.098]) {
    const pts = [];
    for (let i = 0; i <= 10; i++) {
      const x = (i / 10) * L, near = Math.exp(-(((x - kx) / 0.13) ** 2));
      pts.push([X(x), y0 + (noise(x * 2.2, y0 * 50 + 3, 2) - 0.5) * 0.035 + near * Math.sign(y0 - ky || 1) * 0.028]);
    }
    stroke(g, pts, ran(0.008, 0.013), wood(0.12), { a: 0.5, dry: 0.3, taper: 1 });
  }
  if (!point) {
    dab(g, X(kx), ky, 0.075, 0.04, 0.1, wood(0.18), { dry: 0.02 });
    dab(g, X(kx), ky, 0.036, 0.018, 0.1, wood(0), { dry: 0.02 });
    for (const [y, l] of [[0.062, 0.24], [-0.056, 0.15]]) stroke(g, [[X(0), y], [X(l * 0.5), y - 0.006], [X(l), y + 0.004]], 0.014, wood(0), { a: 0.85, dry: 0.5, taper: 1 });
  } else stroke(g, [[X(0.41), 0.03], [X(0.33), 0.026], [X(0.24), 0.034]], 0.012, wood(0), { a: 0.8, dry: 0.4, taper: 1 });
  // the top edge takes the light; the bottom one turns under
  for (const [a, b] of line.slice(0, -1).map((p, i) => [p, line[i + 1]])) {
    const dx = X(b[0]) - X(a[0]), dy = b[1] - a[1], up = (a[1] + b[1]) / 2 < 0;
    if (Math.abs(dx) + Math.abs(dy) < 0.02) continue;
    stroke(g, [a, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], b].map(([x, y]) => [X(x), y + (up ? 0.009 : -0.012)]), up ? 0.02 : 0.026, wood(up ? 1 : 0.14, a[0]), { a: up ? 0.9 : 0.55, dry: 0.25, taper: 0.9 });
  }
  if (!point) stroke(g, [[X(0.012), -0.14], [X(0.004), 0], [X(0.012), 0.14]], 0.024, wood(left ? 0.08 : 0.95), { a: 0.8, dry: 0.3, taper: 0.9 });
  g.restore();
  if (point) {
    const d = g.getImageData(0, 0, g.canvas.width, g.canvas.height);
    for (let j = 0, i = 3; j < d.height; j++) for (let k = 0; k < d.width; k++, i += 4) d.data[i] *= smooth(0, 0.05, X(X0 + k / P) - 0.02 - 0.12 * noise(3, (j / P) * 34, 2));
    g.putImageData(d, 0, 0);
  }
}
function signs(th) {
  theme = th;
  seed = 31;
  P = 270;
  lamp = null;
  const g = sheet(SIGN.w, SIGN.h), far = { x: -2.6, y: -0.2, gy: 0 };
  for (let i = 0; i < 4; i++) {
    const left = i > 1;
    cell(g, 0, i * 0.5, 2.36, 0.46, left ? 2.32 : 0.04, 0.23, (s) => planks(s, 2.36, left, false), far, 0.25);
    cell(g, 2.4, i * 0.5, 0.54, 0.46, left ? 0.52 : 0.02, 0.23, (s) => planks(s, 0.5, left, true), far, 0.25);
  }
  // the post, squared with an axe: a lit face on the left, a turned one, the dark side; the pack leans on it
  cell(g, 3.02, 0, 0.95, 3.45, 0.3, 3.3, (s) => {
    dab(s, 0.03, 0.02, 0.36, 0.1, -0.05, paint('shade', 0, 9, 9), { a: 0.7, dry: 0.4 });
    for (const [x, w, v] of [[0.035, 0.09, 0.06], [-0.005, 0.07, 0.42], [-0.04, 0.055, 0.8]])
      for (let y = 0.03; y > -3.3; y -= 0.34) stroke(s, [[x, y], [x + ran(-0.005, 0.005), y - 0.24], [x, y - 0.5]], w, paint('wood', clamp(v + ran(-0.09, 0.09)), x, y, false), { dry: 0.3, taper: 1 });
    for (let i = 0; i < 44; i++) {
      const x = ran(-0.055, 0.06), y = ran(-3.2, -0.05);
      stroke(s, [[x, y], [x + 0.003, y - 0.07], [x, y - ran(0.12, 0.3)]], ran(0.008, 0.018), paint('wood', x < -0.01 ? pick([0.35, 1]) : pick([0, 0.3]), x, y, false), { a: 0.7, dry: 0.5 });
    }
    pack(s, 0.22, 0.02);
    for (let i = 0; i < 9; i++) tuft(s, ran(-0.15, 0.17), ran(0.02, 0.08), ran(0.7, 1.1), ran(0.35, 0.8));
  }, { x: -3.2, y: -1, gy: 0 });
  // the shadow a board drops on the next one, and the one it drops on the post
  cell(g, 0, 2.05, 1.7, 0.14, 0, 0, (s) => {
    for (let i = 0; i < 26; i++) {
      const x = ran(-0.1, 1.5), y = ran(0, 0.038);
      stroke(s, [[x, y], [x + 0.2, y + 0.004], [x + ran(0.3, 0.6), y]], ran(0.025, 0.045), ramp((th === 'day' ? DAY : NIGHT).board, 0), { a: 0.5, dry: 0.6 });
    }
  }, null, 0.4);
  cell(g, 0, 2.25, 0.3, 0.2, 0.15, 0, (s) => {
    for (let i = 0; i < 6; i++) stroke(s, [[-0.07, 0.02 + i * 0.012], [0, 0.03 + i * 0.014], [0.08, 0.035 + i * 0.017]], 0.04, paint('wood', 0, 9, 9), { a: 0.45, dry: 0.15, taper: 1 });
  }, null, 0.2);
  // two nails, a little off each other
  cell(g, 0.4, 2.25, 0.16, 0.34, 0.08, 0.17, (s) => {
    for (const [x, y] of [[-0.018, -0.118], [0.02, 0.112]]) {
      dab(s, x + 0.008, y + 0.01, 0.036, 0.026, 0.3, paint('wood', 0, 9, 9), { a: 0.6, dry: 0 });
      dab(s, x, y, 0.03, 0.028, 0, paint('iron', 0.3, 9, 9), { dry: 0 });
      dab(s, x - 0.005, y - 0.006, 0.012, 0.009, 0, paint('iron', 1, 9, 9), { dry: 0 });
    }
  }, null, 0);
  // the post's sawn top
  cell(g, 0.62, 2.25, 0.3, 0.24, 0.15, 0.1, (s) => {
    for (const [x, w, v] of [[0.035, 0.09, 0.06], [-0.005, 0.07, 0.42], [-0.04, 0.055, 0.8]]) stroke(s, [[x, 0.14], [x, 0.07], [x, 0]], w, paint('wood', v, 9, 9, false), { dry: 0, taper: 1 });
    dab(s, 0, -0.005, 0.15, 0.06, -0.06, paint('board', 0.6, 9, 9, false), { dry: 0.03, taper: 0.7 });
    dab(s, -0.01, -0.012, 0.09, 0.03, -0.06, paint('board', 1, 9, 9, false), { dry: 0.2 });
    dab(s, 0.012, -0.002, 0.03, 0.012, 0, paint('board', 0.1, 9, 9, false), { dry: 0 });
  }, null, 0.2);
  return g;
}
/** two shadows laid on the grass with a flat brush, off to the right and a little up the page, darkest where the thing
    touches the ground: the die's, and under it on the sheet the goblin's. Each 1.9 by 0.9, its contact at 0.55, 0.6 */
function shade(th) {
  theme = th;
  seed = 7;
  P = 170;
  lamp = null;
  X0 = Y0 = 0;
  const g = sheet(1.9, 1.8), dark = (v) => paint('shade', v, 9, 9);
  [[0.43, 0.27, 0.72, 1], [0.27, 0.15, 1.0, 0.6]].forEach(([rx, ry, far, end], n) => {
    const s = sheet(1.9, 1.8), x = 0.55, y = 0.6 + n * 0.9;
    for (let i = 0; i < 40; i++) {
      const o = ran(-1, 1), k = Math.sqrt(1 - o * o), x1 = x - k * rx, y1 = y + o * ry, l = k * rx * 2 * ran(0.4, 0.9) + far * ran(0.55, 1);
      stroke(s, [[x1, y1], [x1 + l * 0.5, y1 - l * 0.13 - o * ry * (1 - end) * 0.3], [x1 + l, y1 - l * 0.28 - o * ry * (1 - end)]], ran(0.05, 0.1), dark(ran(0.2, 0.9)), { a: 0.26, dry: 0.7 });
    }
    for (let i = 0; i < 26; i++) {
      const o = ran(-0.75, 0.75);
      dab(s, x + ran(-0.35, 0.45) * rx, y + (o * 0.55 + 0.1) * ry, rx * ran(0.7, 1.2), 0.06, -0.12, dark(0), { a: 0.34, dry: 0.5 });
    }
    tooth(s, 0.8);
    over(g, s);
  });
  return g;
}
/** the die's paint, 120 px to an em: its twenty numerals, five to a row, and three faces' worth of brushwork to lay over
    a face's colour (each fills the triangle 0,0 1,0 0,1) */
const NUM = [1.7, 1.1];
function die() {
  seed = 11;
  P = 120;
  const g = sheet(NUM[0] * 5, NUM[1] * 4 + 1.7), ink = labs({ i: ['#26091a', '#3b1020', '#571c2a', '#7c2f33'] }).i;
  for (let n = 1; n <= 20; n++) {
    X0 = -NUM[0] / 2;
    Y0 = -0.35 - NUM[1] / 2;
    const s = sheet(...NUM);
    lettered(s, n === 6 || n === 9 ? n + '.' : String(n), 0.7, [NUM[0], NUM[1], NUM[0] / 2, 0.35 + NUM[1] / 2], (v) => ramp(ink, v * 0.9), 0.62, 260);
    tooth(s, 0.5);
    g.drawImage(s.canvas, Math.round(((n - 1) % 5) * NUM[0] * P), Math.round(Math.floor((n - 1) / 5) * NUM[1] * P));
  }
  for (let f = 0; f < 3; f++) {
    X0 = Y0 = 0;
    const s = sheet(1.6, 1.6), a = [0.15, 0.95, -0.6][f];
    s.save();
    s.beginPath();
    s.moveTo(0, 0), s.lineTo(1.6 * P, 0), s.lineTo(0, 1.6 * P);
    s.clip();
    for (let i = 0; i < 46; i++) {
      const x = ran(0, 1.4), y = ran(0, 1.4), l = ran(0.35, 0.95), lean = a + ran(-0.22, 0.22), c = Math.cos(lean) * l, q = Math.sin(lean) * l;
      const light = rnd() < 0.55;
      stroke(s, [[x - c / 2, y - q / 2], [x, y + ran(-0.03, 0.03)], [x + c / 2, y + q / 2]], ran(0.06, 0.2), lab(light ? '#ffd9a0' : '#5a1230'), { a: light ? 0.3 : 0.24, dry: 0.8, jit: 0.05 });
    }
    s.restore();
    tooth(s, 0.15);
    g.drawImage(s.canvas, Math.round(f * 1.7 * P), Math.round(NUM[1] * 4 * P));
  }
  return g;
}
/** brushwork to lay over the goblin, 1.6 by 1.8: strokes that hang down the form, light ones and dark */
function coat() {
  seed = 9;
  P = 130;
  X0 = -0.8;
  Y0 = 0;
  const g = sheet(1.6, 1.8);
  for (let i = 0; i < 900; i++) {
    const x = ran(-0.8, 0.8), y = ran(-0.05, 1.8), l = ran(0.06, 0.16), a = Math.PI / 2 - x * 0.9 + ran(-0.8, 0.8), light = rnd() < 0.5;
    dab(g, x, y, l, ran(0.012, 0.032), a, lab(light ? '#fff2cf' : '#1c1330'), { a: ran(0.35, 0.8), dry: 0.6, jit: 0.02 });
  }
  tooth(g, 0.9);
  return g;
}

const url = async (g, q) => {
  const b = await g.canvas.convertToBlob({ type: 'image/webp', quality: q });
  return new Promise((r) => {
    const f = new FileReader();
    f.onload = () => r(f.result);
    f.readAsDataURL(b);
  });
};
var PICTURES = {
  'shade-day': () => url(shade('day'), 0.7),
  'shade-night': () => url(shade('night'), 0.7),
  die: () => url(die(), 0.75),
  coat: () => url(coat(), 0.5),
  'wide-day': () => url(camp('day', WIDE), 0.72),
  'wide-night': () => url(camp('night', WIDE), 0.72),
  'tall-day': () => url(camp('day', TALL), 0.7),
  'tall-night': () => url(camp('night', TALL), 0.7),
  'sign-day': () => url(signs('day'), 0.74),
  'sign-night': () => url(signs('night'), 0.74),
  'kit-day': () => url(kit('day'), 0.72),
  'kit-night': () => url(kit('night'), 0.72),
};
