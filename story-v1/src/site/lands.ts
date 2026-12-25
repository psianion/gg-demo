// WHAT THE FALL LANDS ON. The rain splashes on the top edges of the nav, the cards and the buttons, and the snow settles
// there as a drift, drawn in the same pencil (fall.ts, which steps and draws this too).
//
// An edge is found on the page as it is, when the page changes and never in a frame. Its drift is a small canvas of its own
// that lies in the page at the edge's place, so it goes with the page by itself as it scrolls; it is drawn again only as it
// grows, thins or changes colour. The splashes and the lumps of a drift shaken off are quick, and share one canvas over
// the page.

export type Kind = 'rain' | 'snow';
export type Span = [number, number];

// ---- chance and noise, for the fall as well ----------------------------------------------------------------------------
export function dice(seed: number) {
  let a = seed | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export type Dice = () => number;
export const within = (r: number, [a, b]: Span) => a + (b - a) * r;
export const clamp = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
export const smooth = (x: number) => ((x = clamp(x)), x * x * (3 - 2 * x));
export const hash = (i: number) => {
  const s = Math.sin(i * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};
/** a wandering line, 0 to 1, one bend a unit */
export const wander = (x: number) => {
  const i = Math.floor(x);
  return hash(i) + (hash(i + 1) - hash(i)) * smooth(x - i);
};

/** the blue a mark's ink leans to, and a flake's shadow on white paper */
export const COOL = '#6f8bab', SHADE = '#7f9dc4';

// ---- the numbers -------------------------------------------------------------------------------------------------------
type What = 'nav' | 'card' | 'button';
const WHERE: Record<What, string> = { nav: '.pill-nav', card: '.mount, .tool-also, .road-tabs, .prose pre', button: '.btn, .crumb' };
/** all it lands on */
export const LANDS = Object.values(WHERE).join();
/** how high the snow lies when it is all there, CSS pixels */
const HIGH: Record<What, Span> = { nav: [8.3, 9], card: [7.2, 8], button: [4.5, 5] };
/** seconds: from nothing to that, and to nothing again when it clears and when it turns to rain */
const GATHERS = 30, MELTS = { clear: 2.6, rain: 1.5 };
/** one splash a second for so many pixels of an edge */
const PATTER = 110;

// ---- an edge -----------------------------------------------------------------------------------------------------------
export interface Ledge {
  el: HTMLElement;
  what: What;
  /** it stays in the window (the nav); all others lie on the page */
  fixed: boolean;
  /** the paper shows through it */
  sheer: boolean;
  /** left, top, right, bottom, on the page or in the window, and the round of its corners */
  box: [number, number, number, number];
  round: number;
  /** the level part of its top, left and right */
  from: number;
  to: number;
  /** how far the page's own code has moved it from there, and how much of it shows */
  dx: number;
  dy: number;
  seen: number;
  /** seconds until it may splash again */
  next: number;
  /** its snow: its own seed and shape (0 to 1 for every pixel along it), the dabs it begins as, its height, how much had fallen when it was last
   *  bare, whether something is pointing at it, and what was last drawn of it */
  seed: number;
  mound: Float32Array;
  dabs: { x: number; from: number; wide: number }[];
  high: number;
  bare: number;
  busy: boolean;
  drift: HTMLCanvasElement | null;
  drawn: string;
}
export type Stamp = (g: CanvasRenderingContext2D, x: number, y: number, dx: number, dy: number, way: number, a: number) => void;

interface Splash { on: Ledge; x: number; age: number; life: number; dark: number; ticks: { from: number; x: number; up: number; way: number }[] }
interface Lump { on: Ledge; x: number; y: number; vx: number; vy: number; turn: number; spin: number; age: number; life: number; look: HTMLCanvasElement }

/** The shape of an edge's snow: low humps run into one another, no two as wide or as high and longer on a long edge, the
 *  highest of them somewhere off the middle, thin toward both ends */
function shape(long: number, seed: number) {
  const rnd = dice(seed), n = Math.max(2, Math.ceil(long) + 1), p = new Float32Array(n), a = rnd() * 900, broad = Math.max(1, Math.sqrt(long / 230));
  const top = (rnd() < 0.5 ? within(rnd(), [0.26, 0.4]) : within(rnd(), [0.6, 0.74])) * long;
  const ends = [0, 1].map(() => Math.min(long * within(rnd(), [0.16, 0.28]), within(rnd(), [40, 90])));
  const humps: { x: number; wide: number; high: number }[] = [{ x: top, wide: Math.min(long * 0.42, within(rnd(), [44, 72]) * broad), high: 1 }];
  for (let x = within(rnd(), [4, 24]); x < long; x += within(rnd(), [36, 86]) * broad) {
    const near = 1 - Math.abs(x - top) / long;
    humps.push({ x, wide: within(rnd(), [26, 62]) * broad, high: within(rnd(), [0.68, 1]) * (0.6 + 0.4 * near) });
  }
  let most = 0;
  for (let x = 0; x < n; x++) {
    let h = 0.32;
    for (const o of humps) h = Math.max(h, o.high * clamp(1 - ((x - o.x) / o.wide) ** 2) ** 0.85);
    h += 0.07 * (wander(a + x / 11) - 0.5);
    p[x] = h * smooth(x / ends[0]) ** 0.8 * smooth((long - x) / ends[1]) ** 0.8;
    most = Math.max(most, p[x]);
  }
  // (a hand would not leave the corner where two humps meet)
  return p.map((h, x) => Math.max(0, x > 2 && x < n - 3 ? (p[x - 3] + p[x - 2] + p[x - 1] + h + p[x + 1] + p[x + 2] + p[x + 3]) / 7 : h) / most);
}

/** Where the first of it lies: along the edge at uneven distances, each begun at its own time (a part of the whole) */
function dabs(long: number, seed: number) {
  const rnd = dice(seed + 3), all: Ledge['dabs'] = [];
  for (let x = within(rnd(), [16, 40]); x < long - 12; x += within(rnd(), [22, 74])) all.push({ x, from: 0.42 * rnd() ** 1.4, wide: within(rnd(), [22, 60]) });
  return all;
}

/** the colours a drift is drawn in, from the page's ink: by day white under a pencil line, by night light on dark */
interface Inks { line: string; body: string; shade: string; breath: string; key: string }
function inksOf(line: string): Inks {
  const g = document.createElement('canvas').getContext('2d')!;
  const rgb = (c: string) => ((g.fillStyle = c), [1, 3, 5].map((i) => parseInt((g.fillStyle as string).slice(i, i + 2), 16)));
  const mix = (a: number[], b: number[], k: number) => a.map((v, i) => Math.round(v + (b[i] - v) * k));
  const ink = rgb(line), night = smooth((ink[1] / 255 - 0.3) / 0.4), css = (c: number[]) => `rgb(${c.join()})`;
  return {
    line: css(mix(ink, rgb(COOL), 0.2 - 0.14 * night)),
    body: css(mix([255, 255, 255], [178, 194, 217], night)),
    shade: css(mix([104, 133, 174], [74, 92, 124], night)),
    breath: `rgba(96, 128, 176, ${0.6 * (1 - night)})`,
    key: line,
  };
}

/** Snow between `top` and `foot` (heights over the edge at each pixel along it, CSS pixels), from x = 0, on the line y = 0
 *  of `g` in device pixels. The dabs are dealt by their place along it, so it keeps its texture as it grows. */
function snow(g: CanvasRenderingContext2D, k: number, long: number, top: (x: number) => number, foot: ((x: number) => number) | null, ink: Inks, seed: number) {
  const step = 0.5;
  g.beginPath();
  g.moveTo(0, 0);
  for (let x = 0; x <= long; x += step) g.lineTo(x * k, -top(x) * k);
  for (let x = long; foot && x >= 0; x -= step) g.lineTo(x * k, -foot(x) * k);
  g.closePath();
  g.globalAlpha = 1;
  g.fillStyle = ink.body;
  g.shadowColor = ink.breath; // (white on white paper: a breath of blue round it)
  g.shadowBlur = 5 * k;
  g.fill();
  g.shadowColor = 'transparent';
  // the shadow in it, where it meets the edge and on the lee side of each rise
  g.save();
  g.clip();
  g.fillStyle = ink.shade;
  for (let x = 0; x < long; x += 0.5) {
    const h = top(x), low = foot ? foot(x) : 0;
    if (h - low < 0.3) continue;
    const falls = clamp((top(x - 3) - top(x + 3)) / 1.6), deep = (h - low) * (0.56 + 0.34 * falls) * (0.75 + 0.5 * wander(seed + x / 5));
    for (let i = 0; i < 3; i++) {
      g.globalAlpha = 0.3 + 0.16 * falls;
      const part = (deep * (i + 1)) / 3;
      g.fillRect(x * k, -(low + part) * k, k * 0.5, part * k);
    }
  }
  g.restore();
  // the pencil along the top of it: once all the way, and again here and there
  g.fillStyle = ink.line;
  const along = (at: (x: number) => number, press: number, wide: number, from: number, to: number, salt: number) => {
    for (let i = Math.ceil(from / 0.22); i * 0.22 < to; i++) {
      const x = i * 0.22, h = Math.abs(top(x) - (foot ? foot(x) : 0));
      if (h < 0.12) continue;
      const a = hash(seed + salt + i), b = hash(seed + salt + i * 1.7 + 400), c = hash(seed + salt + i * 2.3 + 800);
      const lift = smooth((x - from) / 5) * smooth((to - x) / 7) * smooth((h - 0.2) / 2.2);
      const hand = lift * (0.7 + 0.3 * wander(seed + salt + x / 9)) * (0.78 + 0.22 * wander(seed + salt + 70 + x / 2.4));
      if (c > 0.7 + 0.5 * hand) continue; // (where the hand is light the paper's tooth shows)
      g.globalAlpha = clamp(press * (0.3 + 0.7 * hand) * 0.8);
      g.beginPath();
      g.arc((x + (a - 0.5) * wide * 0.5) * k, (-at(x) + (b - 0.5) * wide * 0.36) * k, wide * k * (0.24 + 0.16 * hand) * (0.75 + 0.5 * c), 0, 7);
      g.fill();
    }
  };
  along((x) => top(x) - 0.25, 1.25, 1.35, 0, long, 0);
  for (let i = 0; i < Math.max(1, Math.round(long / 240)); i++) {
    const from = hash(seed + 31 + i) * long * 0.8, off = 0.5 + 0.5 * hash(seed + 47 + i);
    along((x) => top(x) - 0.25 + off, 0.5, 0.8, from, Math.min(long, from + 18 + 40 * hash(seed + 53 + i)), 100 + i * 9);
  }
  if (foot) along(foot, 0.7, 1, 0, long, 300);
  g.globalAlpha = 1;
}

/** Whether this code was asked for as the page first showed (Site.tsx PageFall), and not later, by a visitor who switched the
 *  weather on */
function opened() {
  const [asked] = performance.getEntriesByName(import.meta.url), [paint] = performance.getEntriesByName('first-contentful-paint');
  return !paint || (asked ?? { startTime: performance.now() }).startTime < paint.startTime + 700;
}

/** where an element has been put by the page's own code, by the styles written on it and on what holds it */
function moved(l: Ledge) {
  l.dx = l.dy = 0;
  l.seen = 1;
  for (let e: HTMLElement | null = l.el; e && e !== document.body; e = e.parentElement) {
    const { transform, opacity } = e.style;
    if (opacity) l.seen *= +opacity;
    if (!transform || transform === 'none') continue;
    try {
      const m = new DOMMatrixReadOnly(transform);
      l.dx += m.m41;
      l.dy += m.m42;
    } catch {
      // (a transform in parts of its own size: none that holds an edge has one)
    }
  }
}
const alpha = (colour: string) => (colour.startsWith('rgba') || colour.includes('/') ? parseFloat(colour.match(/([\d.]+)\)$/)![1]) : 1);

export type Lands = ReturnType<typeof makeLands>;
/** `watch`: is told of every edge that is new, so that its size is followed */
export function makeLands(quiet: MediaQueryList, watch: (e: Element) => void) {
  const root = document.documentElement, rnd = dice(41);
  const div = (name: string) => {
    const e = document.createElement('div');
    e.className = name;
    e.setAttribute('aria-hidden', 'true');
    document.body.append(e);
    return e;
  };
  /** what lies on the page, and what lies on the nav */
  const page = div('fall-lies'), held = div('fall-lies on-nav');
  const quick = document.createElement('canvas'), qg = quick.getContext('2d')!;
  quick.className = 'fall-quick';
  quick.setAttribute('aria-hidden', 'true');
  document.body.append(quick);

  const sky = (): Kind | null => (root.classList.contains('snow') ? 'snow' : root.classList.contains('rain') ? 'rain' : null);
  const off = () => root.classList.contains('story-pinned') || root.classList.contains('film-held');

  let ledges: Ledge[] = [], splashes: Splash[] = [], lumps: Lump[] = [];
  let ratio = 1, wet = false, ink: Inks | null = null;
  /** seconds of snow that lie, and how far that has melted, 0 to 1. A page opened in snow has it all */
  let pile = sky() === 'snow' && opened() ? GATHERS : 0, melt = 0;

  // ---- finding them
  const shift = new MutationObserver((all) => {
    for (const l of ledges)
      if (all.some((m) => m.target.contains(l.el))) {
        moved(l);
        lay(l);
      }
  });
  let placed = false;
  function place() {
    const was = new Map(ledges.map((l) => [l.el, l])), narrow = root.clientWidth < 700, count: Record<What, number> = { nav: 0, card: 0, button: 0 };
    ledges = [];
    shift.disconnect();
    for (const el of document.querySelectorAll<HTMLElement>(LANDS)) {
      const what = (Object.keys(WHERE) as What[]).find((k) => el.matches(WHERE[k]))!, nth = count[what]++;
      // not on a thing that lies on another, nor in the menu
      if ((what === 'button' && narrow) || el.parentElement!.closest(LANDS) || el.closest('.menu')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 40 || r.height < 20) continue;
      const css = getComputedStyle(el), through = alpha(css.backgroundColor);
      if (css.visibility === 'hidden') continue;
      // the nav's glass clears away over a phone's hero and over the open menu
      if (what === 'nav' && through < 1 && (css.backdropFilter || 'none') === 'none') continue;
      // still on its way in
      const riser = quiet.matches ? null : el.closest('[data-reveal] > *');
      if (riser) {
        const { opacity, translate } = getComputedStyle(riser);
        if (+opacity < 0.99 || /[1-9]/.test(translate)) continue;
      }
      const known = was.get(el);
      let seed = 7 + nth * 131 + what.length * 17;
      for (const c of location.pathname) if (what !== 'nav') seed = (seed * 31 + c.charCodeAt(0)) % 99991;
      const l: Ledge = known ?? {
        el, what, fixed: what === 'nav', sheer: true, box: [0, 0, 0, 0], round: 0, from: 0, to: 0, dx: 0, dy: 0, seen: 1, next: rnd() * 0.6,
        seed, mound: new Float32Array(0), dabs: [], high: within(hash(seed), HIGH[what]), bare: 0, busy: false, drift: null, drawn: '',
      };
      moved(l);
      const x = r.left - l.dx, y = r.top - l.dy + (l.fixed ? 0 : scrollY), round = Math.min(parseFloat(css.borderTopLeftRadius) || 0, r.height / 2);
      // where a round corner has gone down half a pixel the level part ends
      const from = x + round - Math.sqrt(round), to = x + r.width - round + Math.sqrt(round);
      const fresh = l.mound.length !== Math.ceil(to - from) + 1;
      if (fresh) {
        l.mound = shape(to - from, l.seed);
        l.dabs = dabs(to - from, l.seed);
      }
      Object.assign(l, { sheer: through < 1, box: [x, y, x + r.width, y + r.height], round, from, to });
      for (let e: HTMLElement | null = el; e && e !== document.body; e = e.parentElement) shift.observe(e, { attributes: true, attributeFilter: ['style'] });
      if (!known) watch(el);
      ledges.push(l);
      was.delete(el);
      if (l.drift && fresh) {
        l.drawn = '';
        settle(l);
      } else if (l.drift) lay(l);
      else if (placed && !known) l.drawn = 'new'; // (one that comes to a page that is there fades in)
    }
    for (const l of was.values()) l.drift?.remove();
    splashes = splashes.filter((s) => ledges.includes(s.on));
    lumps = lumps.filter((s) => ledges.includes(s.on));
    placed = true;
  }

  // ---- the snow on an edge
  const PAD = 4;
  const level = (l: Ledge) => (quiet.matches ? +(sky() === 'snow') : clamp((pile - l.bare) / GATHERS));
  /** How high it lies along the edge. It begins as small dabs, some sooner than others, that widen and run together into the
   *  drift; and it melts from its ends */
  function height(l: Ledge, g: number, m: number) {
    const last = l.mound.length - 1, whole = smooth((g - 0.6) / 0.4);
    const all = l.mound.map((p, x) => {
      let part = whole;
      for (const d of l.dabs) {
        const age = g - d.from, wide = 7 + age * d.wide * 1.2;
        if (part < 1 && age > 0) part = Math.max(part, clamp(1 - ((x - d.x) / wide) ** 2) ** 1.3 * smooth(age / 0.3 + 0.2));
      }
      const h = (p * g + Math.min(p, 0.5) * (1 - g)) * part;
      return Math.max(0, m ? h * (1 - 0.6 * m) - m * (0.4 + 0.9 * ((2 * x) / last - 1) ** 2) : h) * l.high;
    });
    return (x: number) => {
      const at = Math.min(last, Math.max(0, x)), i = Math.min(last - 1, Math.floor(at));
      return all[i] + (all[i + 1] - all[i]) * (at - i);
    };
  }
  /** its canvas to the edge's place, to the very pixel the browser draws the edge on */
  function lay(l: Ledge) {
    if (!l.drift) return;
    const snap = (v: number) => Math.round(v * ratio) / ratio, { style } = l.drift;
    style.left = `${snap(l.from) - PAD}px`;
    style.top = `${snap(l.box[1]) - l.drift.height / ratio}px`;
    style.transform = l.dx || l.dy ? `translate(${l.dx}px, ${l.dy}px)` : '';
    style.opacity = l.seen < 1 ? String(l.seen) : '';
  }
  function settle(l: Ledge) {
    const g = level(l);
    if (!ink || !g || melt >= 1) {
      l.drift?.remove();
      l.drift = null;
      return;
    }
    const steps = Math.floor(g * 60 + (g < 1 ? hash(l.seed + 5) : 0)) / 60, m = quiet.matches ? 0 : Math.round(melt * 40) / 40, now = `${steps} ${m} ${ink.key} ${ratio}`;
    if (now === l.drawn && l.drift) return;
    if (!l.drift) {
      l.drift = document.createElement('canvas');
      l.drift.className = l.drawn === 'new' && !quiet.matches ? 'fall-in' : '';
      (l.fixed ? held : page).append(l.drift);
    }
    l.drawn = now;
    const c = l.drift, long = l.to - l.from, high = Math.ceil((l.high + 6) * ratio);
    c.width = Math.ceil((long + 2 * PAD) * ratio); // (which clears it)
    c.height = high;
    c.style.width = `${c.width / ratio}px`;
    lay(l);
    const d = c.getContext('2d')!;
    d.translate(PAD * ratio, high);
    const top = height(l, Math.min(1, steps), m);
    snow(d, ratio, long, top, null, ink, l.seed);
    // a few grains that lie on their own, beyond the ends
    d.fillStyle = ink.line;
    for (let i = 0; i < 6; i++) {
      const x = (i % 2 ? 1 - 0.13 * hash(l.seed + i) : 0.13 * hash(l.seed + i)) * long;
      if (steps < 0.5 + 0.08 * i || m > 0.2 || top(x) > 1.2) continue;
      d.globalAlpha = 0.5;
      d.beginPath();
      d.arc(x * ratio, -(top(x) + 0.7) * ratio, (0.4 + 0.25 * hash(l.seed + 20 + i)) * ratio, 0, 7);
      d.fill();
    }
  }

  // ---- shaken off
  function shake(l: Ledge) {
    const g = level(l), long = l.to - l.from, top = height(l, g, melt);
    l.bare = pile;
    if (!g || !ink || quiet.matches || melt > 0 || off()) return;
    // a few lumps, no two apart by the same or as big, and crumbs between them
    for (let x = within(rnd(), [6, 20]), i = 0; x < long && i < 40; i++) {
      const crumb = rnd() < 0.45, wide = crumb ? within(rnd(), [2, 4]) : within(rnd(), [7, 19]);
      const h = crumb ? within(rnd(), [1.4, 2.4]) : top(x) * within(rnd(), [0.75, 1.1]) + 0.5;
      const at = x;
      x += wide / 2 + (rnd() ** 2 * long) / 5 + 2;
      if (top(at) < (crumb ? 0.4 : 0.9)) continue;
      const look = document.createElement('canvas'), seed = Math.floor(rnd() * 9000), tilt = within(rnd(), [0.32, 0.68]);
      look.width = Math.ceil((wide + 6) * ratio);
      look.height = Math.ceil((h * 1.5 + 6) * ratio);
      const d = look.getContext('2d')!, hill = (u: number) => Math.sin(Math.PI * clamp(u) ** (Math.log(0.5) / Math.log(tilt))) ** 0.75;
      d.translate(3 * ratio, (h + 3) * ratio);
      const rough = (u: number, s: number) => 0.8 + 0.4 * wander(seed + s + u * 4);
      snow(d, ratio, wide, (u) => h * hill(u / wide) * rough(u / wide, 0), (u) => -h * 0.42 * hill(u / wide) * rough(u / wide, 60), ink, seed);
      lumps.push({
        on: l, x: at, y: -h * 0.3, vx: within(rnd(), [-26, 42]), vy: -within(rnd() ** 1.5, crumb ? [30, 84] : [8, 52]), turn: 0, spin: within(rnd(), [-4, 4]),
        age: -0.07 * rnd(), life: within(rnd(), [0.3, 0.42]), look,
      });
    }
    l.drift?.remove();
    l.drift = null;
    l.drawn = '';
  }
  /** what is pointed at or has the focus shakes, and stays bare for as long */
  const point = (on: boolean) => (e: Event) => {
    const link = (e.target as Element).closest?.('a, button'), to = (e as PointerEvent).relatedTarget as Node | null;
    if (!link || (to && link.contains(to)) || (e as PointerEvent).pointerType === 'touch') return;
    for (const l of ledges) {
      if (l.what === 'nav' || !link.contains(l.el)) continue;
      if (on && !l.busy) shake(l);
      l.busy = on || link.matches(':hover, :focus-visible');
    }
  };
  document.addEventListener('pointerover', point(true), { passive: true });
  document.addEventListener('pointerout', point(false), { passive: true });
  document.addEventListener('focusin', point(true));
  document.addEventListener('focusout', point(false));

  // ---- a frame
  const topOf = (l: Ledge, scroll: number) => l.box[1] + l.dy - (l.fixed ? 0 : scroll);
  return {
    get ledges() {
      return ledges;
    },
    place,
    topOf,
    /** whether an element is one of them, or in one */
    holds: (e: Element) => ledges.some((l) => l.el.contains(e)),
    /** the page's ink, when it changes */
    tint(line: string) {
      if (line !== ink?.key) ink = inksOf(line);
    },
    /** there is something that has yet to go */
    busy: () => splashes.length > 0 || lumps.length > 0 || (!quiet.matches && pile > 0 && (sky() !== 'snow' || melt > 0)),
    lying: () => pile > 0 || ledges.some((l) => l.drift),
    /** the foot of a stroke of the rain has come down on an edge at x, and all of it will be down in `left` seconds: then it
     *  splashes, if the edge has not just done so */
    hit(l: Ledge, x: number, depth: number, dark: number, left: number) {
      if (l.next > 0 || off()) return;
      l.next = (within(rnd(), [0.3, 1.5]) * PATTER) / (l.to - l.from);
      const size = depth === 2 ? within(rnd(), [1.3, 1.6]) : within(rnd(), [0.8, 0.95]), lee = within(rnd(), [7.5, 11.5]);
      // (each sets off a little way from where it came down: from one point they would draw an arrow)
      const ticks = [
        { from: within(rnd(), [1.5, 3]), x: lee, up: within(rnd(), [7, 11.5]) },
        { from: -within(rnd(), [1.5, 3.5]), x: -within(rnd(), [4, 7.5]), up: within(rnd(), [4.5, 9]) },
      ];
      if (depth === 2 && rnd() < 0.4) ticks.push({ from: within(rnd(), [-0.5, 1]), x: within(rnd(), [3, 5.5]), up: within(rnd(), [11, 14]) });
      splashes.push({
        on: l, x: x - l.dx, age: -left, life: within(rnd(), [0.27, 0.34]), dark,
        ticks: ticks.map((k) => ({ from: k.from * size, x: k.x * size, up: k.up * size, way: Math.floor(rnd() * 9) })),
      });
    },
    /** goes on by `dt` seconds; `real`: by the clock on the wall, which the snow gathers by */
    advance(dt: number, real: number) {
      for (const l of ledges) {
        l.next -= dt;
        if (l.busy) l.bare = pile;
      }
      for (const s of splashes) s.age += dt;
      for (const s of lumps) {
        s.age += dt;
        if (s.age < 0) continue;
        s.vy += 330 * dt;
        s.x += s.vx * dt;
        s.y += s.vy * dt;
        s.turn += s.spin * dt;
      }
      splashes = splashes.filter((s) => s.age < s.life);
      lumps = lumps.filter((s) => s.age < s.life);
      const now = sky();
      if (now === 'snow') {
        if (melt > 0) melt = Math.max(0, melt - real / MELTS.clear);
        else pile += real;
      } else if (pile > 0) {
        melt += real / MELTS[now ?? 'clear'];
        if (melt >= 1) {
          pile = melt = 0;
          for (const l of ledges) l.bare = 0;
        }
      }
    },
    /** the drifts that are due, near the window; and all that is quick. `tick` draws one short stroke of the rain's */
    draw(scroll: number, W: number, H: number, k: number, tick: Stamp) {
      if (ratio !== k || quick.width !== Math.round(W * k) || quick.height !== Math.round(H * k)) {
        ratio = k;
        quick.width = Math.round(W * k);
        quick.height = Math.round(H * k);
        quick.style.width = `${W}px`;
      }
      const none = off();
      page.classList.toggle('off', none);
      held.classList.toggle('off', none);
      for (const l of ledges) {
        const y = topOf(l, scroll);
        if ((y > -H / 2 && y < H * 1.5) || !level(l)) settle(l);
      }
      if (wet) {
        qg.setTransform(1, 0, 0, 1, 0, 0);
        qg.clearRect(0, 0, quick.width, quick.height);
      }
      wet = !none && splashes.length + lumps.length > 0;
      if (!wet) return;
      for (const s of splashes) {
        if (s.age < 0) continue;
        const y = topOf(s.on, scroll), x = s.x + s.on.dx, u = s.age / s.life, a = s.dark * s.on.seen * (1 - smooth((u - 0.5) / 0.5));
        // out quickly and up, and bent over by its own weight; it is as long as the way it has just come
        for (const t of s.ticks) {
          const at = (v: number): [number, number] => ((v = clamp(v)), [t.from + t.x * (1 - (1 - v) ** 2), t.up * ((1 - v) ** 2 - 1 + 0.45 * v * v)]);
          const [hx, hy] = at(u + 0.16), [fx, fy] = at(u - 0.36);
          if (y > 0) tick(qg, x + (hx + fx) / 2, y - 0.6 + (hy + fy) / 2, hx - fx, hy - fy, t.way, a);
        }
      }
      for (const s of lumps) {
        const cos = Math.cos(s.turn), sin = Math.sin(s.turn), x = (s.on.from + s.on.dx + s.x) * k, y = (topOf(s.on, scroll) + s.y) * k;
        const u = clamp(s.age / s.life), less = 1 - 0.35 * u; // (one that has yet to go waits in its place)
        qg.setTransform(cos * less, sin * less, -sin * less, cos * less, x, y);
        qg.globalAlpha = 1 - smooth((u - 0.4) / 0.6);
        qg.drawImage(s.look, -s.look.width / 2, -s.look.height / 2);
      }
    },
    /** every edge: what it is, its box as it is in the window, its level part, how high its snow is and how much of its time it
     *  has had, and the splashes on it */
    list: (scroll: number) =>
      ledges.map((l) => {
        const top = topOf(l, scroll), g = level(l), h = height(l, g, melt);
        let high = 0;
        for (let x = 0; x < l.to - l.from; x++) high = Math.max(high, h(x));
        return { el: l.el, what: l.what, left: l.box[0] + l.dx, top, right: l.box[2] + l.dx, from: l.from + l.dx, to: l.to + l.dx, sheer: l.sheer, high, level: g, drift: l.drift, splashes: splashes.filter((s) => s.on === l).length };
      }),
  };
}
