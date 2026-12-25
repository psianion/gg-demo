import { wind } from '../stage/wind';
import { clamp, COOL, dice, LANDS, makeLands, SHADE, smooth, wander, within, type Dice, type Kind, type Lands, type Span, type Stamp } from './lands';

// THE FALL. Rain and snow over the whole page, in the pencil the site is drawn with. One set of marks, seen through two
// canvases of the window's own size: one lies between the paper and everything on it, the other over the homepage's
// island and under its words (.home-fall, Home.tsx). Each is cut to its own part of the page by the browser itself
// (site.css), so they meet without a seam however the page scrolls. A third, coarse one in front of everything holds a few
// large flakes out of focus. The marks are drawn a few ways each into one sheet, once, and stamped from it.
//
// It follows the root's classes (rain, snow, night: theme.ts) and comes and goes by itself. What it has to know of the
// page (where the words are, where the homepage's layer is, the edges it lands on) is measured when the layout changes,
// never in a frame. What it does where it lands is in lands.ts.

/** marks in the air over a 1440 x 800 window */
const MARKS = { rain: 250, snow: 245 };
/** and how they are shared out: far, middle, near */
const SHARE = { rain: [0.3, 0.38, 0.32], snow: [0.36, 0.42, 0.22] };
/** flakes in front, on a wide window and on a phone */
const FRONT = 4, PHONE_FRONT = 2;

/** far, middle, near: CSS pixels, and CSS pixels a second */
const RAIN: { long: Span; wide: number; speed: Span; dark: Span }[] = [
  { long: [9, 16], wide: 1.05, speed: [520, 640], dark: [0.46, 0.64] },
  { long: [18, 30], wide: 1.3, speed: [760, 900], dark: [0.6, 0.82] },
  { long: [32, 54], wide: 1.65, speed: [1050, 1300], dark: [0.78, 1] },
];
/** the same, and in front; `turn`: degrees a second */
const SNOW: { size: Span; speed: Span; turn: Span; dark: Span }[] = [
  { size: [3, 5.4], speed: [28, 45], turn: [0, 0], dark: [0.6, 0.9] },
  { size: [7.5, 13], speed: [45, 70], turn: [4, 22], dark: [0.72, 1] },
  { size: [18, 34], speed: [60, 95], turn: [10, 40], dark: [0.85, 1] },
  { size: [54, 90], speed: [38, 60], turn: [3, 9], dark: [0.7, 1] },
];
const SWAY: { wide: Span; every: Span } = { wide: [8, 30], every: [3, 7] };
/** how far each depth slides with the page as it scrolls, a part of the scroll */
const SLIDE = [0.05, 0.12, 0.24, 0.4];

/** seconds: the last drop and the last flake set off by, a flake that was swept in is down to its own pace after (so long
 *  that none is seen to brake), and the snow has thinned out by */
const COMES = { rain: 2, snow: 1.1 }, SETTLES = 4.6, THINS = 2.9;
/** behind words this much of the fall is left, and it thins over this many pixels round them */
const THIN = 0.33, EDGE = 36;
/** and beside and below a see-through thing that lies on the page (the nav's glass), under which there is none */
const RIM = 28;
/** the reading pages: how many of the marks, and how dark */
const READING = { marks: 0.55, dark: 0.75 };
const PHONE = 700, PHONE_EDGE = 18; // (its words fill its width: the fall comes closer to them)
const STILL = 0.4; // of the marks, under reduced motion

// ---- the pencil --------------------------------------------------------------------------------------------------------
type Point = [number, number];

/** One pass of the pencil along `line`: small dabs, close together, pressed harder and lighter as the hand goes, down
 *  quickly and lifted slowly. Sheet pixels. */
function pass(g: CanvasRenderingContext2D, line: Point[], wide: number, press: number, rnd: Dice, ends: Span = [0.14, 0.3]) {
  const at = rnd() * 900;
  let long = 0;
  for (let i = 1; i < line.length; i++) long += Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]);
  const gap = Math.max(0.4, wide * 0.11), bend = 1 / (wide * 5);
  let gone = 0, next = 0;
  for (let i = 1; i < line.length; i++) {
    const [ax, ay] = line[i - 1], [bx, by] = line[i], d = Math.hypot(bx - ax, by - ay);
    for (; next <= gone + d; next += gap) {
      const k = d ? (next - gone) / d : 0, s = next / long;
      const lift = smooth(s / ends[0]) * smooth((1 - s) / ends[1]);
      const hand = lift * (0.5 + 0.5 * wander(at + next * bend)) * (0.72 + 0.28 * wander(at + 300 + next * bend * 3.1));
      const r = wide * (0.2 + 0.2 * hand) * (0.7 + 0.6 * rnd()), over = wide * (0.22 + 0.26 * hand);
      g.globalAlpha = clamp(press * hand * 0.55);
      g.beginPath();
      g.arc(ax + (bx - ax) * k + (rnd() * 2 - 1) * over, ay + (by - ay) * k + (rnd() * 2 - 1) * over, r, 0, 7);
      g.fill();
    }
    gone += d;
  }
}

// the snowflake of the Weather button, in a 48 box (src/ui/Drawn.tsx, SKY.snow)
const FLAKE = [
  'M24.1 4.4C23.8 17.4 24.3 30.6 23.9 43.6',
  'M7.2 14C18.4 20.7 29.6 27.2 40.9 33.9',
  'M40.8 14.2C29.7 20.6 18.3 27.4 7.1 33.8',
  'M19.2 7.8C20.7 9.7 22.4 11.3 24 13C25.7 11.3 27.3 9.6 28.9 7.7',
  'M19.1 40.3C20.7 38.4 22.4 36.7 24 35.1C25.7 36.8 27.4 38.4 28.8 40.4',
  'M7.4 20.1C9.8 19.7 12.1 19.1 14.4 18.5C13.8 16.1 13.1 13.8 12.5 11.5',
  'M35.5 36.7C34.9 34.3 34.2 31.9 33.7 29.6C36 28.9 38.4 28.4 40.7 27.8',
  'M35.4 11.3C34.8 13.7 34.3 16 33.6 18.3C35.9 19.1 38.3 19.5 40.7 20.2',
  'M12.6 36.8C13.1 34.4 13.8 32 14.3 29.7C12 29 9.6 28.5 7.3 27.9',
];
/** a path of one M and its Cs, as points about the box's middle, in a box of 1 */
function pointsOf(d: string): Point[] {
  const n = d.match(/-?[\d.]+/g)!.map((v) => +v / 48 - 0.5), out: Point[] = [[n[0], n[1]]];
  for (let i = 2; i < n.length; i += 6) {
    const [x, y] = out[out.length - 1];
    for (let k = 1; k <= 8; k++) {
      const t = k / 8, u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, e = t * t * t;
      out.push([a * x + b * n[i] + c * n[i + 2] + e * n[i + 4], a * y + b * n[i + 1] + c * n[i + 3] + e * n[i + 5]]);
    }
  }
  return out;
}

/** a mark's place on the sheet, and the size it was drawn for, CSS pixels */
interface Cell { x: number; y: number; w: number; h: number; size: number; pad: number }
interface Sheet { rain: Cell[][]; snow: Cell[][]; ink: HTMLCanvasElement; shade: HTMLCanvasElement; body: HTMLCanvasElement; out: HTMLCanvasElement }

/** Every kind of mark, drawn a few ways: the ink, and for the day the white under it (which paper swallows, and the painted
 *  island shows: a dark stroke alone is lost on its greens) and a flake's shadow */
function drawSheet(k: number): Sheet {
  const W = 1024, H = Math.ceil(k * 512), rnd = dice(20);
  const layer = () => {
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    return { c, g };
  };
  const ink = layer(), shade = layer(), body = layer();
  let x = 0, y = 0, row = 0;
  const cell = (w: number, h: number, size: number, pad: number): Cell => {
    w = Math.ceil(w);
    h = Math.ceil(h);
    if (x + w > W) {
      x = 0;
      y += row + 2;
      row = 0;
    }
    const c = { x, y, w, h, size, pad };
    x += w + 2;
    row = Math.max(row, h);
    return c;
  };
  const on = (c: Cell, draw: () => void) => {
    for (const { g } of [ink, shade, body]) {
      g.save();
      g.translate(c.x + c.w / 2, c.y + c.h / 2);
    }
    draw();
    for (const { g } of [ink, shade, body]) g.restore();
  };
  /** a breath of shadow round it (and evenly round it, for the flake turns) */
  const breath = (r: number, a: number) => {
    const g = shade.g, f = g.createRadialGradient(0, 0, 0, 0, 0, r);
    f.addColorStop(0, `rgba(0,0,0,${a})`);
    f.addColorStop(0.5, `rgba(0,0,0,${a * 0.6})`);
    f.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = f;
    g.fillRect(-r * 1.3, -r * 1.3, r * 2.6, r * 2.6);
  };

  // a drop: a stroke drawn downward, never quite straight; the nearer ones gone over again on the same line, lighter and
  // not all the way
  const rain = RAIN.map(({ long, wide }, depth) =>
    Array.from({ length: 9 }, (_, i) => {
      const size = within((i + 0.5) / 9, long), l = size * k, w = wide * k * (0.85 + 0.3 * rnd());
      const c = cell(w * 5, l + 4, size, 4 / k);
      const bow = (rnd() - 0.5) * w * 0.7, off = (rnd() - 0.5) * w * 0.5;
      const line = (from: number, to: number, dx: number, tip: number): Point[] =>
        Array.from({ length: 9 }, (__, j) => [dx + tip * (j / 8) + bow * Math.sin((j / 8) * Math.PI), (from + (to - from) * (j / 8) - 0.5) * l]);
      on(c, () => {
        pass(body.g, line(0.04, 0.96, off + w * 0.4, 0), w * 1.6, 1, rnd, [0.25, 0.2]);
        pass(ink.g, line(0, 1, off, 0), w, 1, rnd, [0.3, 0.14]);
        if (depth) pass(ink.g, line(0.2 + 0.25 * rnd(), 0.72 + 0.25 * rnd(), off + (rnd() - 0.5) * w * 0.3, (rnd() - 0.5) * w * 0.4), w * 0.8, 0.5, rnd, [0.35, 0.35]);
      });
      return c;
    }),
  );

  /** a small lump of snow: a loop that does not quite close */
  const lump = (r: number, w: number) => {
    const turn = rnd() * 7, flat = 0.75 + 0.25 * rnd(), a = rnd() * 9;
    const loop: Point[] = Array.from({ length: 17 }, (_, i) => {
      const t = turn + (i / 16) * 5.8, q = r * (0.8 + 0.34 * wander(a + i * 0.45));
      return [Math.cos(t) * q, Math.sin(t) * q * flat];
    });
    body.g.beginPath();
    loop.forEach(([px, py]) => body.g.lineTo(px, py));
    body.g.fill();
    pass(shade.g, loop, w * 2.6, 0.3, rnd);
    pass(ink.g, loop, w, 1, rnd, [0.1, 0.25]);
  };
  const star = (r: number, w: number, arms: number) => {
    const turn = rnd() * 3;
    for (let i = 0; i < arms; i++) {
      const t = turn + (i * Math.PI) / arms + (rnd() - 0.5) * 0.34, a = r * (0.78 + 0.3 * rnd()), b = r * (0.78 + 0.3 * rnd()), o = (rnd() - 0.5) * r * 0.22;
      const cx = Math.cos(t), cy = Math.sin(t), bow = (rnd() - 0.5) * r * 0.25;
      const line: Point[] = [[-cx * a - cy * o, -cy * a + cx * o], [-cy * bow, cx * bow], [cx * b - cy * o, cy * b + cx * o]];
      pass(shade.g, line, w * 2.8, 0.3, rnd);
      pass(ink.g, line, w, 1, rnd, [0.16, 0.3]);
    }
  };
  const flake = (size: number, w: number) => {
    for (const d of FLAKE) {
      const line = pointsOf(d), dx = (rnd() - 0.5) * 0.045, dy = (rnd() - 0.5) * 0.045, tip = 1 + (rnd() - 0.5) * 0.16;
      const cos = tip * Math.cos((rnd() - 0.5) * 0.16), sin = Math.sin((rnd() - 0.5) * 0.16);
      const by = (sx: number, sy: number): Point[] => line.map(([a, b]) => [(a * cos - b * sin + dx + sx) * size, (a * sin + b * cos + dy + sy) * size]);
      pass(shade.g, by(0, 0), w * 3.4, 0.34, rnd);
      pass(ink.g, by(0, 0), w, 1, rnd, [0.1, 0.24]);
      // the long strokes gone over again, lighter
      if (line.length < 10) pass(ink.g, by(0.026, -0.018), w * 0.65, 0.55, rnd, [0.3, 0.4]);
    }
  };
  const box = (size: number, draw: (s: number) => void, a: number) => {
    const s = size * k, c = cell(s * 1.7, s * 1.7, size, 0);
    on(c, () => {
      breath(s * 0.6, a);
      draw(s);
    });
    return c;
  };
  const snowFrom = y + row + 2;
  x = 0;
  y = snowFrom;
  row = 0;
  const far = Array.from({ length: 10 }, (_, i) => box(5.4, (s) => (i % 5 < 1 ? lump(s * 0.36, k * 0.9) : star(s * 0.5, k * 1.05, i % 5 === 1 ? 1 : i % 2 ? 2 : 3)), 0.25));
  const middle = Array.from({ length: 12 }, (_, i) => box(13, (s) => star(s * 0.5, k * 1.25, 3), 0.16));
  const near = Array.from({ length: 5 }, () => box(34, (s) => flake(s, k * 1.5), 0.13));

  // the paper's tooth in the ink: where the hand is light the pencil only catches the paper's high places
  const sheet = ink.g.getImageData(0, 0, W, H), px = sheet.data, side = 128;
  const tooth = Float32Array.from({ length: side * side }, () => rnd());
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      const o = (j * W + i) * 4 + 3;
      if (!px[o]) continue;
      const u = (i / k) * 1.25, v = (j / k) * 1.25, a = Math.floor(u), b = Math.floor(v), fu = u - a, fv = v - b;
      const at = (m: number, n: number) => tooth[(n % side) * side + (m % side)];
      const high = (at(a, b) * (1 - fu) + at(a + 1, b) * fu) * (1 - fv) + (at(a, b + 1) * (1 - fu) + at(a + 1, b + 1) * fu) * fv;
      const p = px[o] / 255;
      const least = j < snowFrom ? 0.22 : 0.6; // (a flake's strokes are too short to lose much of)
      px[o] = 255 * p * (least + (1 - least) * smooth((p * 0.75 + 0.15 - high * 0.95) / 0.35 + 0.5));
    }
  ink.g.putImageData(sheet, 0, 0);

  // in front: the same flake drawn with a very broad, very light touch, which is how it looks out of focus
  const front = Array.from({ length: 3 }, () => {
    const s = 100, c = cell(s * 1.5, s * 1.5, 66, 0);
    on(c, () => {
      const g = ink.g;
      for (const [i, d] of FLAKE.entries()) {
        const line = pointsOf(d), n = i > 2 ? 14 : 40;
        for (let j = 0; j <= n; j++) {
          const q = (j / n) * (line.length - 1.001), o = Math.floor(q), [a, b] = [0, 1].map((e) => line[o][e] + (line[o + 1][e] - line[o][e]) * (q - o));
          const r = s * (0.06 + 0.02 * rnd()), press = i > 2 ? 0.045 : 0.075 * Math.min(1, 0.5 + 2.5 * Math.hypot(a, b)), f = g.createRadialGradient(a * s * 0.86, b * s * 0.86, 0, a * s * 0.86, b * s * 0.86, r);
          f.addColorStop(0, `rgba(0,0,0,${press})`);
          f.addColorStop(0.5, `rgba(0,0,0,${press * 0.45})`);
          f.addColorStop(1, 'rgba(0,0,0,0)');
          g.globalAlpha = 1;
          g.fillStyle = f;
          g.fillRect(-s * 0.75, -s * 0.75, s * 1.5, s * 1.5);
        }
      }
    });
    return c;
  });
  return { rain, snow: [far, middle, near, front], ink: ink.c, shade: shade.c, body: body.c, out: layer().c };
}

/** The sheet in the page's ink as it is now */
function tint(s: Sheet, line: string, night: boolean, kind: Kind) {
  const g = s.out.getContext('2d')!, { width: W, height: H } = s.out;
  const under = (mask: HTMLCanvasElement, colour: string, a: number, cool = 0) => {
    // what is there already stays on top: the ink goes in first
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    const t = c.getContext('2d')!;
    t.drawImage(mask, 0, 0);
    t.globalCompositeOperation = 'source-in';
    t.fillStyle = colour;
    t.fillRect(0, 0, W, H);
    if (cool) {
      t.globalCompositeOperation = 'source-atop';
      t.globalAlpha = cool;
      t.fillStyle = COOL;
      t.fillRect(0, 0, W, H);
    }
    g.globalAlpha = a;
    g.drawImage(c, 0, 0);
  };
  g.globalCompositeOperation = 'source-over';
  g.clearRect(0, 0, W, H);
  g.globalCompositeOperation = 'destination-over';
  under(s.ink, line, 1, kind === 'rain' ? 0.46 : night ? 0.08 : 0.5);
  if (night) return;
  under(s.body, kind === 'rain' ? '#e6eff8' : '#ffffff', kind === 'rain' ? 0.55 : 0.95);
  if (kind === 'rain') return;
  under(s.shade, SHADE, 1);
}

// ---- the marks ---------------------------------------------------------------------------------------------------------
interface Mark {
  kind: Kind;
  depth: number;
  cell: Cell;
  x: number;
  y: number;
  speed: number;
  size: number;
  dark: number;
  /** a lean of its own (rain), or how it is turned (snow), radians; and how fast it turns */
  turn: number;
  spin: number;
  sway: number;
  every: number;
  phase: number;
  /** which marks go first where the fall is thinned, 0 to 1 */
  place: number;
  /** seconds since it set off; below 0 it waits above the window */
  age: number;
  /** snow being swept in: how far above its place it began */
  lift: number;
  /** how far it gives way to one beside it, 1 not at all */
  gives: number;
  /** the last time down (rain), or the age at which it goes (snow) */
  last: boolean;
  goes: number;
  /** where it was last drawn, how it was turned and how strongly it showed */
  at: [number, number, number, number] | null;
}

export interface Fall {
  /** stops the fall's own frames, so that it is stepped by hand; or gives them back */
  hold(on: boolean): void;
  /** goes on by so many seconds and draws once */
  step(seconds: number): void;
  /** every mark as last drawn: its place in the list, depth, size, x, y, lean and how strongly it shows */
  air(): number[][];
  /** every edge it lands on, and what lies there (lands.ts) */
  lies(): ReturnType<Lands['list']>;
}
/** the page's own, once it has begun */
export let fall: Fall | undefined;
export const startFall = () => void (fall ??= begin());

function begin(): Fall {
  const root = document.documentElement;
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');

  const canvas = (name: string) => {
    const c = document.createElement('canvas');
    c.className = name;
    c.setAttribute('aria-hidden', 'true');
    return { c, g: c.getContext('2d')! };
  };
  const under = canvas('fall'), over = canvas('fall'), fore = canvas('fall-front');
  const back = document.createElement('div'); // what cuts the homepage's part out of the canvas under everything
  back.className = 'fall-back';
  back.append(under.c);
  document.body.append(back, fore.c);
  const lands = makeLands(quiet, (e) => sizes.observe(e));

  let W = 0, H = 0, ratio = 0;
  let sheet: Sheet | null = null;
  const inks: Record<Kind, HTMLCanvasElement | null> = { rain: null, snow: null };
  let inkDue = true, inkAt = -1;
  let t = 0, rnd = dice(7), marks: Mark[] = [];
  let scroll = scrollY, slid = scroll;
  const pointer = { x: -999, y: -999, vx: 0, vy: 0 };

  // ---- the homepage's layer: what is over it is drawn there, and all the rest under everything
  let home: Element | null = null, part = { top: 0, bottom: 0 };
  /** drawn on both sides of where they meet, this far: a quick scroll moves the cut before the marks */
  const MEET = 200;
  function house() {
    home = document.querySelector('.home-fall');
    if (!home) {
      over.c.remove();
      back.style.clipPath = '';
      return;
    }
    if (over.c.parentNode !== home) {
      home.append(over.c);
      sizes.observe(home);
    }
    const r = home.getBoundingClientRect(), l = r.left, top = r.top + scrollY, bottom = r.bottom + scrollY, far = 1e5;
    part = { top, bottom };
    const all = `${-far}px ${-far}px, ${far}px ${-far}px, ${far}px ${far}px, ${-far}px ${far}px, ${-far}px ${-far}px`;
    back.style.clipPath = `polygon(evenodd, ${all}, ${l}px ${top}px, ${r.right}px ${top}px, ${r.right}px ${bottom}px, ${l}px ${bottom}px, ${l}px ${top}px)`;
  }

  // ---- the page: where the words are, and whether it is one to read
  const CELL = 16;
  let cols = 0, rows = 0, cover = new Float32Array(0), glass = new Float32Array(0);
  let reading = false;
  function measure() {
    W = root.clientWidth;
    H = innerHeight;
    reading = /^\/(docs|legal)(\/|$)/.test(location.pathname);
    const was = ratio;
    ratio = Math.min(2, devicePixelRatio || 1);
    const w = Math.round(W * ratio), h = Math.round(H * ratio);
    if (under.c.width !== w || under.c.height !== h) {
      for (const { c } of [under, over]) {
        c.width = w;
        c.height = h;
      }
      fore.c.width = Math.round(W / 2);
      fore.c.height = Math.round(H / 2);
    }
    for (const { c } of [under, over, fore]) c.style.width = `${W}px`;
    if (was !== ratio) {
      sheet = drawSheet(ratio * 2);
      inkDue = true;
      inkAt = -1;
      marks = [];
    }
    house();

    const top = (scroll = scrollY);
    cols = Math.ceil(W / CELL) + 2;
    rows = Math.ceil(root.scrollHeight / CELL) + 2;
    cover = new Float32Array(cols * rows);
    glass = new Float32Array(cols * rows);
    lands.place();
    const range = document.createRange(), soft = W < PHONE ? PHONE_EDGE : EDGE;
    for (const part of document.querySelectorAll('main, footer')) {
      const words = document.createTreeWalker(part, NodeFilter.SHOW_TEXT);
      for (let n = words.nextNode(); n; n = words.nextNode()) {
        // (nothing falls over the words on a card or a button, nor behind them)
        if (!n.nodeValue!.trim() || lands.holds(n.parentElement!)) continue;
        range.selectNodeContents(n);
        const r = range.getBoundingClientRect();
        if (r.width < 3 || r.height < 3) continue;
        let bottom = r.bottom;
        // a column that stays in view as the page goes by has the whole height of what it goes along
        for (let e = n.parentElement; e && e !== part; e = e.parentElement)
          if (getComputedStyle(e).position === 'sticky') bottom = Math.max(bottom, e.parentElement!.getBoundingClientRect().bottom);
        mark(cover, soft, r.left, r.top + top, r.right, bottom + top);
      }
    }
    for (const e of document.querySelectorAll('header *, main *, footer *')) {
      if (lands.holds(e)) continue;
      const icon = e.tagName === 'svg', css = icon ? null : getComputedStyle(e);
      if (css && !(sheer(css.backgroundColor) || (css.backdropFilter && css.backdropFilter !== 'none'))) continue;
      const r = e.getBoundingClientRect();
      // (what is on the island itself, the play mark with it, does not hold the fall back)
      if (!r.width || !r.height || r.width * r.height > W * H * 0.5 || e.closest('.home-island, .home-over') || getComputedStyle(e).visibility === 'hidden') continue;
      if (icon) {
        if (r.width < 90) mark(cover, soft, r.left, r.top + top, r.right, r.bottom + top);
      } else if (!e.closest('.site-header')) mark(glass, RIM, r.left, r.top + top, r.right, r.bottom + top);
    }
    aim();
    wake();
  }
  /** a colour that lets the paper through, but is there */
  function sheer(colour: string) {
    const a = colour.startsWith('rgba') || colour.includes('/') ? parseFloat(colour.match(/([\d.]+)\)$/)![1]) : 1;
    return a > 0 && a < 1;
  }
  function mark(on: Float32Array, soft: number, l: number, tp: number, r: number, b: number) {
    // (a cell's width more all round, so that between two cells the box itself is wholly covered)
    (l -= CELL), (tp -= CELL), (r += CELL), (b += CELL);
    const x0 = Math.max(0, Math.floor((l - soft) / CELL)), x1 = Math.min(cols - 1, Math.ceil((r + soft) / CELL));
    const y0 = Math.max(0, Math.floor((tp - soft) / CELL)), y1 = Math.min(rows - 1, Math.ceil((b + soft) / CELL));
    for (let j = y0; j <= y1; j++)
      for (let i = x0; i <= x1; i++) {
        const x = i * CELL, y = j * CELL;
        const c = 1 - smooth(Math.hypot(Math.max(l - x, 0, x - r), Math.max(tp - y, 0, y - b)) / soft);
        const o = j * cols + i;
        if (c > on[o]) on[o] = c;
      }
  }
  const read = (from: Float32Array, x: number, y: number) => {
    const u = Math.min(cols - 1.01, Math.max(0, x / CELL)), v = Math.min(rows - 1.01, Math.max(0, y / CELL));
    const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, o = j * cols + i;
    return (from[o] * (1 - a) + from[o + 1] * a) * (1 - b) + (from[o + cols] * (1 - a) + from[o + cols + 1] * a) * b;
  };
  /** how much of a column of the window is open to a mark, 0 to 1, by a look at five heights */
  function open(depth: number, x: number) {
    let sum = 0;
    for (let i = 0; i < 5; i++) {
      const y = ((i + 0.5) / 5) * H + scroll;
      sum += (1 - read(glass, x, y)) * (1 - (depth === 2 ? 1 : 1 - THIN) * read(cover, x, y));
    }
    return sum / 5;
  }
  /** a stroke that falls beside another gives way to it, softly, or the two read as one drawn twice */
  function giveWay(lean: number) {
    const rain = marks.filter((m) => m.kind === 'rain' && m.age >= 0).sort((a, b) => a.y - b.y);
    for (const m of rain) m.gives = 1;
    for (let i = 0; i < rain.length; i++) {
      const a = rain[i];
      for (let j = i + 1; j < rain.length; j++) {
        const b = rain[j], down = b.y - a.y, reach = (a.size + b.size) / 2 + 6;
        if (down > 66) break;
        const beside = Math.abs(b.x - a.x - down * lean);
        if (beside > 14 || down > reach) continue;
        const less = a.size * a.dark < b.size * b.dark ? a : b;
        less.gives = Math.min(less.gives, 1 - smooth((14 - beside) / 6) * smooth((reach - down) / 14));
      }
    }
  }
  /** How strongly a mark shows where it is, 0 to 1: not at all under glass, and thinned behind words, where the near ones
   *  do not go at all. A stroke is asked for at both its ends too. What comes down on an edge ends at it: a stroke runs into
   *  it, and is cut there (`cut`: how far down the window it may go), a flake sinks away; beside and below a see-through
   *  thing it thins out. */
  let cut = Infinity;
  function shows(m: Mark, x: number, y: number, turn: number) {
    let k = 1, words = 0;
    if (m.depth < 3) {
      let under = 0;
      const long = m.size * 0.5, dx = m.kind === 'rain' ? -Math.sin(turn) * long : 0, dy = m.kind === 'rain' ? Math.cos(turn) * long : long;
      for (let e = -1; e <= 1; e++) {
        const px = x + dx * e, py = y + dy * e;
        words = Math.max(words, read(cover, px, py + scroll));
        under = Math.max(under, read(glass, px, py + scroll));
      }
      const tan = m.kind === 'rain' ? Math.tan(-turn) : 0, head = y - Math.abs(dy), foot = y + Math.abs(dy);
      for (const l of lands.ledges) {
        const t = lands.topOf(l, scroll), b = t + l.box[3] - l.box[1], left = l.box[0] + l.dx, right = l.box[2] + l.dx;
        if (foot < t || head > b + RIM + 4 || x < left - RIM - 20 || x > right + RIM + 20) continue;
        if (m.kind === 'rain') {
          if (!l.sheer) continue; // (it goes behind)
          // where its line comes to the height of the edge: that says for all of its way down whether it lands
          const at = x - tan * (y - t), lands = at >= left && at + (tan * (b - t)) / 2 <= right;
          if (lands && head < t) {
            if (l.seen > 0.5 && foot > (t + b) / 2) cut = Math.min(cut, (t + b) / 2);
            continue;
          }
          const side = lands ? 0 : Math.max(left - x, 0, x - right), away = Math.hypot(side, Math.max(0, head - b));
          under = Math.max(under, l.seen * (1 - smooth((away - 4) / RIM)) * (lands ? 1 : smooth((foot - t) / RIM)));
        } else if (x >= left && x <= right) {
          const gone = y < t ? 1 - (t - y) / long : l.sheer ? 1 - smooth((head - b - 4) / RIM) : 1 - smooth((foot - b) / m.size);
          under = Math.max(under, l.seen * clamp(gone));
        } else if (l.sheer) under = Math.max(under, l.seen * (1 - smooth((Math.hypot(Math.max(left - x, x - right), Math.max(0, y - b)) - 4) / RIM)) * smooth((foot - t) / RIM));
      }
      k = (1 - under) * (1 - (m.depth === 2 ? 1 : 1 - THIN) * words);
    }
    return clamp((k - m.place * 0.85) / 0.15) * (1 - 0.3 * words);
  }

  // ---- how many there should be, and seeing to it
  const weather = (): Kind | null => {
    const c = root.classList;
    if (c.contains('story-pinned') || c.contains('film-held')) return null;
    return c.contains('rain') ? 'rain' : c.contains('snow') ? 'snow' : null;
  };
  function wanted(kind: Kind, depth: number) {
    if (weather() !== kind) return 0;
    const phone = W < PHONE;
    if (depth === 3) return quiet.matches ? 0 : phone ? PHONE_FRONT : FRONT;
    const part = phone ? 0.34 : Math.min(1.04, Math.max(0.5, (W * H) / (1440 * 800)));
    const [far, middle, near] = SHARE[kind];
    // the near ones do not go behind words, so on a phone half of them are middle ones
    const share = (phone ? [far, middle + near / 2, near / 2] : [far, middle, near])[depth];
    return Math.round(MARKS[kind] * part * share * (reading ? READING.marks : 1) * (quiet.matches ? STILL : 1));
  }
  function aim() {
    if (!sheet) return;
    for (const kind of ['rain', 'snow'] as const)
      for (let depth = 0; depth < (kind === 'rain' ? 3 : 4); depth++) {
        const want = wanted(kind, depth), here = marks.filter((m) => m.kind === kind && m.depth === depth);
        const staying = here.filter((m) => !m.last && m.goes === Infinity);
        for (const m of staying.slice(want)) {
          if (kind === 'rain') m.last = true;
          else m.goes = m.age + 0.1 + (THINS - 0.7) * rnd();
        }
        let more = want - staying.length;
        // called back on the way out: those still in the air stay
        for (const m of here) if (more > 0 && !staying.includes(m) && m.goes > m.age) (m.last = false), (m.goes = Infinity), more--;
        for (; more > 0; more--) marks.push(made(kind, depth));
      }
    marks = marks.filter((m) => !(m.age < 0 && (m.last || m.goes < Infinity)));
    if (quiet.matches) marks = marks.filter((m) => !m.last && m.goes === Infinity);
  }
  function made(kind: Kind, depth: number): Mark {
    const m: Mark = {
      kind, depth, cell: sheet!.rain[0][0], x: 0, y: 0, speed: 0, size: 0, dark: 0, turn: 0, spin: 0, sway: 0, every: 1, phase: 0, place: 0,
      age: 0, lift: 0, gives: 1, last: false, goes: Infinity, at: null,
    };
    deal(m);
    if (quiet.matches) m.y = -EDGE + rnd() * (H + 2 * EDGE);
    else if (kind === 'rain') m.age = -COMES.rain * Math.sqrt(rnd());
    else {
      m.y = rnd() * H;
      m.lift = m.y + m.size + 4;
      m.age = -COMES.snow * rnd();
    }
    spread(m);
    return m;
  }
  /** where across the window it sets off: of a few places the one farthest from the marks it would fall beside, so that
   *  chance does not draw two strokes for one. Most of the places it would hardly be seen from are passed over */
  function spread(m: Mark) {
    const high = (o: Mark) => (o.age < 0 && !o.lift ? o.y + o.age * o.speed : o.y), y = high(m);
    const beside = marks.filter((o) => o !== m && o.kind === m.kind && o.depth < 3 && Math.abs(high(o) - y) < 80);
    let most = -1;
    for (let i = 0; i < 6; i++) {
      const x = rnd() * (W + 2 * EDGE) - EDGE;
      if (i && rnd() > 0.2 + 0.8 * open(m.depth, x)) continue;
      let clear = 1e4;
      for (const o of beside) clear = Math.min(clear, Math.abs(o.x - x));
      if (clear > most) (most = clear), (m.x = x);
    }
  }
  /** a mark's own numbers, dealt anew each time it comes round, at the top */
  function deal(m: Mark) {
    m.place = rnd();
    if (m.kind === 'rain') {
      const k = RAIN[m.depth], cells = sheet!.rain[m.depth], q = rnd();
      m.cell = cells[Math.floor(rnd() * cells.length)];
      m.size = within(q, k.long);
      m.speed = within(0.7 * q + 0.3 * rnd(), k.speed);
      m.dark = within(rnd(), k.dark);
      m.turn = (rnd() + rnd() - 1) * 0.042;
      m.y = -m.size;
    } else {
      const k = SNOW[m.depth], cells = sheet!.snow[m.depth], q = rnd();
      m.cell = cells[Math.floor(rnd() * cells.length)];
      m.size = within(q ** 1.4, k.size);
      m.speed = within(0.6 * q + 0.4 * rnd(), k.speed);
      m.dark = within(rnd(), k.dark);
      m.turn = rnd() * 6.283;
      m.spin = ((within(rnd(), k.turn) * Math.PI) / 180) * (rnd() < 0.5 ? -1 : 1);
      m.sway = within(rnd(), SWAY.wide) / 2;
      m.every = 6.283 / within(rnd(), SWAY.every);
      m.phase = rnd() * 6.283;
      m.y = -m.size;
    }
  }

  // ---- a frame
  function advance(dt: number, real = dt) {
    t += dt;
    lands.advance(dt, real);
    const by = scroll - slid, calm = Math.exp(-3 * dt), rain = Math.atan(wind.rain()), snow = wind.snow();
    slid = scroll;
    pointer.vx *= calm;
    pointer.vy *= calm;
    for (const m of marks) {
      m.age += dt;
      if (m.age < 0) continue;
      const edge = Math.max(EDGE, m.size);
      m.y += m.speed * dt - by * SLIDE[m.depth];
      if (m.kind === 'rain') {
        m.x += m.speed * Math.tan(rain - m.turn) * dt;
        if (m.depth) land(m, rain, m.speed * dt - by * SLIDE[m.depth], by);
      }
      else {
        m.x += m.speed * snow * dt;
        m.turn += m.spin * dt;
        if (m.depth < 3) {
          const dx = m.x - pointer.x, dy = m.y - pointer.y, d = Math.hypot(dx, dy) || 1;
          if (d < 90) {
            const push = (1 - d / 90) ** 2 * dt;
            m.x += (110 * (dx / d) + 0.5 * pointer.vx) * push;
            m.y += (110 * (dy / d) + 0.5 * pointer.vy) * push;
          }
        }
      }
      // out at a side, in again at the other; both are out of sight
      if (m.x < -edge) m.x += W + 2 * edge;
      else if (m.x > W + edge) m.x -= W + 2 * edge;
      if (m.y > H + m.size) {
        if (m.last) m.goes = 0;
        else {
          deal(m);
          spread(m);
        }
      } else if (m.y < -m.size * 1.2 - 2) m.y += H + m.size * 2; // the page went up past it
    }
    marks = marks.filter((m) => m.goes > m.age);
  }

  /** whether the foot of a stroke has come down on an edge in this step: it went `down` so far, and the page `by` */
  function land(m: Mark, rain: number, down: number, by: number) {
    const lean = rain - m.turn, foot = m.y + (Math.cos(lean) * m.size) / 2;
    if (Math.abs(by) > 60) return;
    for (const l of lands.ledges) {
      const top = lands.topOf(l, scroll);
      if (top < 0 || top > H || foot < top || foot - down >= top + (l.fixed ? 0 : by)) continue;
      const x = m.x + (Math.sin(lean) * m.size) / 2 - Math.tan(lean) * (foot - top);
      if (x < l.from + l.dx || x > l.to + l.dx || l.seen < 0.6) continue;
      // (an edge that has gone under the nav)
      if (!l.fixed && lands.ledges.some((n) => n.fixed && top < n.box[3] + 4 && x > n.box[0] && x < n.box[2])) continue;
      const a = shows(m, m.x, m.y, m.turn - rain) * m.dark * m.gives * (reading ? READING.dark : 1);
      if (a > 0.25) lands.hit(l, x, m.depth, Math.max(a, 0.9), (0.8 * m.size) / m.speed);
    }
  }

  function draw() {
    if (!sheet) return;
    if (document.querySelector('.home-fall') !== home) house(); // the homepage has come or gone
    const kind = weather(), night = root.classList.contains('night'), still = quiet.matches;
    if (inkDue && (inkAt < 0 || Math.abs(t - inkAt) > 0.12 || still || held)) {
      const line = getComputedStyle(root).getPropertyValue('--line').trim();
      for (const k of ['rain', 'snow'] as const) {
        if (kind !== k && !marks.some((m) => m.kind === k)) continue;
        tint(sheet, line, night, k);
        const c = (inks[k] ??= document.createElement('canvas'));
        c.width = sheet.out.width;
        c.height = sheet.out.height;
        c.getContext('2d')!.drawImage(sheet.out, 0, 0);
      }
      lands.tint(line);
      inkAt = t;
      inkDue = false;
    }
    const all = reading ? READING.dark : 1, lean = still ? wind.still.rain : wind.rain(), leans = Math.atan(lean);
    const top = home ? part.top - scroll : Infinity, bottom = home ? part.bottom - scroll : Infinity;
    giveWay(lean);
    for (const { c, g } of [under, over, fore]) {
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, c.width, c.height);
    }
    for (const m of marks) {
      const from = inks[m.kind];
      m.at = null;
      if (m.age < 0 || !from) continue;
      const front = m.depth === 3;
      let x = m.x, y = m.y, turn = m.turn, grown = 1;
      if (m.kind === 'rain') turn -= leans;
      else {
        x += m.sway * Math.sin(m.age * m.every + m.phase);
        turn += 0.25 * Math.sin(m.age * m.every + m.phase + 1);
        if (m.lift) {
          // swept in from above and from the wind's side, and slowing to its own pace
          const left = (1 - clamp(m.age / SETTLES)) ** 2;
          y -= m.lift * left;
          x -= m.lift * 0.3 * left;
        }
        if (m.goes < Infinity) grown = smooth((m.goes - m.age) / 0.6);
      }
      if (still) {
        const all = H + 2 * EDGE; // it lies on the page, and goes with it
        y = ((((m.y + EDGE - scroll) % all) + all) % all) - EDGE;
      }
      if (y < -m.size || y > H + m.size) continue;
      cut = Infinity;
      const a = shows(m, x, y, turn) * m.dark * m.gives * all * grown * (front ? (night ? 0.4 : 0.3) : 1);
      m.at = [x, y, turn, a];
      if (a < 0.01) continue;
      const { cell } = m, k = 1 / (ratio * 2);
      // a stroke is as long as it is, and no wider for it
      const sy = m.kind === 'rain' ? (m.size + cell.pad) / cell.h : (m.size / cell.size) * (front ? 66 / 100 : k) * (0.7 + 0.3 * grown);
      const sx = m.kind === 'rain' ? k : sy;
      // (cut short: so much of it, from its head)
      const whole = m.kind === 'rain' ? clamp((cut - y + (Math.cos(turn) * m.size) / 2) / (Math.cos(turn) * m.size)) : 1;
      const stamp = (g: CanvasRenderingContext2D, r: number) => {
        const cos = Math.cos(turn) * r, sin = Math.sin(turn) * r;
        g.setTransform(cos * sx, sin * sx, -sin * sy, cos * sy, x * r, y * r);
        g.globalAlpha = Math.min(1, a);
        g.drawImage(from, cell.x, cell.y, cell.w, cell.h * whole, -cell.w / 2, -cell.h / 2, cell.w, cell.h * whole);
      };
      if (front) stamp(fore.g, fore.c.width / W);
      else {
        if (y > top - MEET && y < bottom + MEET) stamp(over.g, ratio);
        if (y < top + MEET || y > bottom - MEET || !home) stamp(under.g, ratio);
      }
    }
    // and nothing is left inside a see-through thing: what came down on it ends at its very edge, round the corners too
    for (const l of lands.ledges) {
      const y = lands.topOf(l, scroll), [left, tp, right, btm] = l.box;
      if (!l.sheer || y > H || y + btm - tp < 0) continue;
      for (const { g } of [under, over]) {
        g.setTransform(ratio, 0, 0, ratio, 0, 0);
        g.globalCompositeOperation = 'destination-out';
        g.globalAlpha = l.seen;
        g.beginPath();
        g.roundRect(left + l.dx, y, right - left, btm - tp, l.round);
        g.fill();
        g.globalCompositeOperation = 'source-over';
      }
    }
    lands.draw(scroll, W, H, ratio, tick);
  }
  /** a short stroke of the rain's own, from its middle, so far across and down (a splash: lands.ts) */
  const tick: Stamp = (g, x, y, dx, dy, way, a) => {
    const from = inks.rain, long = Math.hypot(dx, dy);
    if (!from || long < 0.8) return;
    const cell = sheet!.rain[2][way], cos = dy / long, sin = -dx / long, sx = 1.15 / (ratio * 2), sy = (long * 1.3 + 1) / cell.h; // (its ends are light)
    g.setTransform(cos * sx * ratio, sin * sx * ratio, -sin * sy * ratio, cos * sy * ratio, x * ratio, y * ratio);
    g.globalAlpha = Math.min(1, a);
    g.drawImage(from, cell.x, cell.y, cell.w, cell.h, -cell.w / 2, -cell.h / 2, cell.w, cell.h);
  };

  // ---- its frames: asked for only while there is something in the air
  let asked = 0, last = 0, held = false;
  const busy = () => (!quiet.matches && (marks.length > 0 || weather() !== null)) || lands.busy();
  function run(now: number) {
    asked = 0;
    if (held || document.hidden) return;
    const gone = Math.max(0, (now - last) / 1000);
    if (!quiet.matches) advance(Math.min(0.05, gone), gone);
    last = now;
    draw();
    if (busy() || inkDue) ask();
  }
  function ask() {
    if (!asked && !held && !document.hidden) asked = requestAnimationFrame(run);
  }
  /** something has changed: go on, or draw the still once */
  function wake() {
    if (!asked) last = performance.now();
    ask();
  }

  // ---- what it listens to
  let due = 0, later = 0;
  const layout = () => {
    clearTimeout(due);
    clearTimeout(later);
    due = window.setTimeout(measure, 120);
    later = window.setTimeout(measure, 1200); // once the page has risen in
  };
  let seen = '', classes = '';
  const looked = () => {
    // the nav's glass comes and goes with a class of the root's
    const all = [...root.classList].filter((c) => !c.startsWith('lenis')).join(' ');
    if (all !== classes) {
      lands.place();
      layout();
    }
    classes = all;
    const c = root.classList, now = `${weather()} ${c.contains('night')} ${root.style.getPropertyValue('--line')}`;
    if (now === seen) return;
    seen = now;
    inkDue = true;
    aim();
    if (marks.length || weather() || lands.lying()) wake();
  };
  const onScroll = () => {
    scroll = scrollY;
    if (quiet.matches) wake();
  };
  const onPointer = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse' || W < PHONE) return;
    pointer.vx += (e.clientX - pointer.x) * 4;
    pointer.vy += (e.clientY - pointer.y) * 4;
    pointer.vx = Math.max(-600, Math.min(600, pointer.vx));
    pointer.vy = Math.max(-600, Math.min(600, pointer.vy));
    pointer.x = e.clientX;
    pointer.y = e.clientY;
  };
  const restart = () => {
    marks = [];
    aim();
    wake();
  };
  const passive = { passive: true };
  addEventListener('resize', layout, passive);
  addEventListener('scroll', onScroll, passive);
  addEventListener('pointermove', onPointer, passive);
  document.addEventListener('visibilitychange', wake);
  quiet.addEventListener('change', restart);
  // what has gone or moved takes its snow with it before the next frame is painted; the rest is measured in a moment
  const again = () => {
    lands.place();
    layout();
    if (lands.lying()) wake();
  };
  const sizes = new ResizeObserver(again);
  new MutationObserver((all) => {
    const some = (n: Node) => n instanceof Element && (n.matches(LANDS) || !!n.querySelector(LANDS));
    if (all.some((m) => [...m.addedNodes, ...m.removedNodes].some(some))) again();
  }).observe(document.getElementById('root')!, { childList: true, subtree: true });
  // a block of the page has risen in (site.css [data-reveal])
  document.addEventListener('transitionend', (e) => {
    if (e.propertyName === 'translate' && (e.target as Element).parentElement?.hasAttribute('data-reveal')) again();
  });
  new MutationObserver(looked).observe(root, { attributes: true, attributeFilter: ['class', 'style'] });
  new MutationObserver(layout).observe(document.head, { childList: true, subtree: true, characterData: true });
  sizes.observe(document.body);
  void document.fonts.ready.then(layout);
  measure();
  looked();

  return {
    hold(on) {
      held = on;
      if (!on) return wake();
      cancelAnimationFrame(asked);
      asked = 0;
    },
    step(seconds) {
      if (!quiet.matches) for (let left = seconds; left > 1e-6; left -= 1 / 60) advance(Math.min(left, 1 / 60));
      draw();
    },
    air: () => marks.flatMap((m, i) => (m.at ? [[i, m.depth, m.size, ...m.at]] : [])),
    lies: () => lands.list(scroll),
  };
}
