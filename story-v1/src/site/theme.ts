import { Color } from 'three';
import { saved } from '../stage/state';
import { theme } from '../stage/bus';

// THE SITE'S THEME IS THE ISLAND'S LOOK. Two switches, six looks: Light (day, night) and Weather (clear, rain, snow).
// Day is white paper, night dark grey; rain a cooler, greyer tint of whichever is on; snow a frost-blue one. The six end
// palettes are the classes in styles.css (:root.night, .rain, .snow), which index.html puts on the root from the
// visitor's saved choice before first paint; the same numbers are here, so the page can turn from one to another.
//
// The page turns in its own time. The island only says which look is on; the paper then goes straight there, once and
// slowly, however fast the scroll or the goblin turned the island.

const TOKENS = ['--paper', '--paper-2', '--paper-3', '--line', '--quiet', '--pine', '--pine-deep'] as const;
type Token = (typeof TOKENS)[number];
type Palette = Record<Token, string>;

// day and night, each clear, under rain and under snow: the same as styles.css
const LOOKS: Record<'day' | 'night', Record<'clear' | 'rain' | 'snow', Palette>> = {
  day: {
    clear: { '--paper': '#ffffff', '--paper-2': '#efece5', '--paper-3': '#e7e3da', '--line': '#222222', '--quiet': '#4a4844', '--pine': '#2f6b3f', '--pine-deep': '#24532f' },
    rain: { '--paper': '#eceef0', '--paper-2': '#e3e6ea', '--paper-3': '#d9dde3', '--line': '#23272d', '--quiet': '#4a4f57', '--pine': '#2f6b3f', '--pine-deep': '#24532f' },
    snow: { '--paper': '#f1f6fb', '--paper-2': '#e6eef7', '--paper-3': '#d9e4f0', '--line': '#1c2431', '--quiet': '#445062', '--pine': '#25664a', '--pine-deep': '#1b4f39' },
  },
  night: {
    clear: { '--paper': '#2b2b2e', '--paper-2': '#333337', '--paper-3': '#3d3d42', '--line': '#f0e9da', '--quiet': '#bcb9c8', '--pine': '#5fae74', '--pine-deep': '#86c998' },
    rain: { '--paper': '#27292d', '--paper-2': '#2f3237', '--paper-3': '#393c42', '--line': '#e4e6ea', '--quiet': '#b3b8c2', '--pine': '#5aa673', '--pine-deep': '#81c096' },
    snow: { '--paper': '#2a2e36', '--paper-2': '#323741', '--paper-3': '#3d434f', '--line': '#eef3fa', '--quiet': '#bdc6d6', '--pine': '#5cab7c', '--pine-deep': '#85c79f' },
  },
};
/** how strongly the paper's tooth shows (body::before), by day and by night: the same as styles.css */
const TOOTH = { day: 0.2, night: 0.17 };

/** a turn's length from 5% to 95% of the way, seconds; and under prefers-reduced-motion */
const TURN = 1.8, TURN_REDUCED = 0.2;
/** the ink changes over while the paper is mid-grey, where dark ink and light read equally well: at this much night,
 *  over this much of it. The classes flip there too */
const INK = { at: 0.6, over: 0.16 };

// ---- colours are mixed in OKLab, where the way from white to dark grey is even to the eye and stays grey
type Lab = [number, number, number];
const c = new Color();
function labOf(hex: string): Lab {
  c.set(hex); // linear light
  const l = Math.cbrt(0.4122214708 * c.r + 0.5363325363 * c.g + 0.0514459929 * c.b);
  const m = Math.cbrt(0.2119034982 * c.r + 0.6806995451 * c.g + 0.1073969566 * c.b);
  const s = Math.cbrt(0.0883024619 * c.r + 0.2817188376 * c.g + 0.6299787005 * c.b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
function colourOf([L, a, b]: Lab, out: Color) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return out.setRGB(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s);
}
const LAB = Object.fromEntries(TOKENS.map((t) => [t, (['day', 'night'] as const).map((light) => (['clear', 'rain', 'snow'] as const).map((wx) => labOf(LOOKS[light][wx][t])))])) as Record<Token, Lab[][]>;

// ---- the look the page is showing, and the one it is going to
const LOOK = ['night', 'rain', 'snow'] as const;
const start = () => ({ night: saved.night > 0.5 ? 1 : 0, rain: saved.weather === 'rain' ? 1 : 0, snow: saved.weather === 'snow' ? 1 : 0 });
const shown = start(), target = start();
/** each on its way: where it left from, how fast it was already going (a second), seconds gone and seconds in all */
const way = { night: { from: 0, speed: 0, t: 0, long: 0 }, rain: { from: 0, speed: 0, t: 0, long: 0 }, snow: { from: 0, speed: 0, t: 0, long: 0 } };
let turning = false, at = 0, frame: unknown = null; // `at`: when it was last brought up; `frame`: which frame that was

/** One token's colour as shown now (linear light): the weathers by their shares, over day and over night, then day to night */
function tone(token: Token, out: Color) {
  const { night, rain, snow } = shown, clear = 1 - rain - snow, ink = token.startsWith('--paper') ? night : inkOf(night);
  const [day, dark] = LAB[token].map(([a, b, d]) => a.map((x, i) => x * clear + b[i] * rain + d[i] * snow));
  return colourOf(day.map((x, i) => x + (dark[i] - x) * ink) as Lab, out);
}
const inkOf = (night: number) => {
  const x = Math.min(1, Math.max(0, (night - INK.at) / INK.over + 0.5));
  return x * x * (3 - 2 * x);
};

/** as CSS, finer than a hex can say: near the dark end a whole step of 255 is one the eye can catch */
const cssOf = (x: Color) => {
  x.convertLinearToSRGB();
  return `rgb(${[x.r, x.g, x.b].map((v) => (Math.min(1, Math.max(0, v)) * 255).toFixed(2)).join(' ')})`;
};

/** Where one of the three is on its way: a cubic that leaves at the speed it had and arrives at rest */
const placeOf = ({ from, speed, t, long }: (typeof way)['night'], to: number) => {
  const s = t / long;
  return to + (from - to) * (1 - s * s * (3 - 2 * s)) + speed * long * s * (1 - s) ** 2;
};
const speedOf = ({ from, speed, t, long }: (typeof way)['night'], to: number) => {
  if (t >= long) return 0;
  const s = t / long;
  return ((to - from) * 6 * s * (1 - s)) / long + speed * (1 - s) * (1 - 3 * s);
};

/** Brings the shown look up to this frame, once a frame whoever asks first, so the page and what the canvas paints in
 *  its colour (pageColour) are never a frame apart. An ease in and out on real time: the same turn at any frame
 *  rate. */
function advance() {
  if (!turning || document.timeline.currentTime === frame) return; // (the timeline stands still within a frame)
  frame = document.timeline.currentTime;
  const now = performance.now();
  const dt = Math.min(0.05, (now - at) / 1000); // (a stall is not made up for in one step)
  at = now;
  let there = true;
  for (const k of LOOK) {
    const w = way[k];
    if (shown[k] === target[k] && w.t >= w.long) continue;
    w.t += dt;
    shown[k] = w.t < w.long ? placeOf(w, target[k]) : target[k];
    if (w.t < w.long) there = false;
  }
  const root = document.documentElement;
  if (there) {
    // arrived: the classes alone hold the look, as index.html puts them before first paint
    turning = false;
    for (const token of TOKENS) root.style.removeProperty(token);
    root.style.removeProperty('--tooth');
  } else {
    for (const token of TOKENS) root.style.setProperty(token, cssOf(tone(token, c)));
    root.style.setProperty('--tooth', (TOOTH.day + (TOOTH.night - TOOTH.day) * shown.night).toFixed(4));
  }
  root.classList.toggle('night', shown.night > INK.at);
  root.classList.toggle('rain', shown.rain > 0.5);
  root.classList.toggle('snow', shown.snow > 0.5);
}

/** Sends the page to a look. It goes there by itself, whether or not the island is still being drawn. */
function turnTo(night: number, rain: number, snow: number) {
  if (night === target.night && rain === target.rain && snow === target.snow) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const to = { night, rain, snow }, whole = (still ? TURN_REDUCED : TURN) / 0.73; // (5% to 95% is 0.73 of the ease)
  for (const k of LOOK) {
    if (to[k] === target[k]) continue;
    const speed = speedOf(way[k], target[k]), left = to[k] - shown[k], ahead = speed * left > 0;
    // called back on the way: moving off from the new end it takes a little longer to come round, so it is never faster
    // than a plain turn; already moving toward it, it takes no longer than it can without running past
    const long = ahead ? Math.min(whole, (3 * left) / speed) : whole + (Math.abs(speed) * whole * whole) / 6;
    way[k] = { from: shown[k], speed, t: 0, long };
    target[k] = to[k];
  }
  if (turning) return;
  turning = true;
  at = performance.now();
  const run = () => {
    advance();
    if (turning) requestAnimationFrame(run);
  };
  requestAnimationFrame(run);
}

/** The page's own colour, as the screen shows it now: what the island's sheet fades into (dock.ts) and the pencil's
 *  paper (table.ts). It is the page's to say, not the island's, so the look passed in is not used. */
export function pageColour(_night: number, _rain: number, _snow: number, out: Color) {
  advance();
  return tone('--paper', out).convertLinearToSRGB();
}

/** The look the page is showing now, each 0 to 1: what the island's sky is painted in (island/sky.ts). To be read only. */
export function pageLook(): Readonly<typeof shown> {
  advance();
  return shown;
}

// on past 0.6, off under 0.4, and in between as it was
const flip = (was: number, x: number) => (x > 0.6 ? 1 : x < 0.4 ? 0 : was);
/** between rain and snow the island is clear for a moment (1.2 seconds, measured): the page waits this long, seconds,
 *  before it believes the weather has cleared, so it goes from one tint to the other in one turn */
const CLEARS = 1.4;
let clearSince = 0;
/** The island's look, every frame: which look the page should be in. */
export function themeTo(night: number, rain: number, snow: number) {
  let wet = flip(target.rain, rain), white = flip(target.snow, snow);
  if (wet && white) rain > snow ? (white = 0) : (wet = 0);
  const now = performance.now();
  if (wet || white || !(target.rain || target.snow)) clearSince = now;
  else if (now - clearSince < CLEARS * 1000) {
    wet = target.rain;
    white = target.snow;
  }
  turnTo(flip(target.night, night), wet, white);
}

/** Back to the visitor's own choice (what they clicked, not what the scroll did), at the same pace. */
export function themeSettle() {
  const to = start();
  turnTo(to.night, to.rain, to.snow);
}
// the footer's switches ask for it through the bus (Site.tsx)
theme.settle = themeSettle;
