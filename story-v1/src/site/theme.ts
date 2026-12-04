import { Color } from 'three';
import { saved } from '../stage/state';

// THE SITE'S THEME IS THE ISLAND'S LOOK. Two switches, six looks: Light (day, night) and Weather (clear, rain, snow).
// Night is the dark palette; rain a cooler, greyer tint of whichever is on; snow a paler, frost-blue one. The six end
// palettes are the classes in styles.css (:root.night, .rain, .snow), which index.html puts on the root from the
// visitor's saved choice before first paint; the same numbers are here, so the story can blend between them live as
// the island turns (the page by night reached through dusk's colours, as the island's own paper is: blender/night.py).

type Palette = Record<(typeof TOKENS)[number], string>;
const TOKENS = ['--paper', '--paper-2', '--paper-3', '--line', '--quiet', '--pine', '--pine-deep'] as const;

// day and night, each clear, under rain and under snow: the same as styles.css
const LOOKS: Record<'day' | 'night', Record<'clear' | 'rain' | 'snow', Palette>> = {
  day: {
    clear: { '--paper': '#f7f5f0', '--paper-2': '#efece5', '--paper-3': '#e7e3da', '--line': '#222222', '--quiet': '#4a4844', '--pine': '#2f6b3f', '--pine-deep': '#24532f' },
    rain: { '--paper': '#eceef0', '--paper-2': '#e3e6ea', '--paper-3': '#d9dde3', '--line': '#23272d', '--quiet': '#4a4f57', '--pine': '#2f6b3f', '--pine-deep': '#24532f' },
    snow: { '--paper': '#f4f8fc', '--paper-2': '#eaf0f7', '--paper-3': '#dfe7f1', '--line': '#1f2530', '--quiet': '#47505e', '--pine': '#2f6b3f', '--pine-deep': '#24532f' },
  },
  night: {
    clear: { '--paper': '#161b2b', '--paper-2': '#1d2336', '--paper-3': '#252c42', '--line': '#eee8da', '--quiet': '#b9b6c4', '--pine': '#8cc79a', '--pine-deep': '#a9d8b4' },
    rain: { '--paper': '#1a1f28', '--paper-2': '#212732', '--paper-3': '#29303c', '--line': '#e4e6ea', '--quiet': '#b3b7c0', '--pine': '#8cc79a', '--pine-deep': '#a9d8b4' },
    snow: { '--paper': '#1b2234', '--paper-2': '#232b40', '--paper-3': '#2c354c', '--line': '#eef2f8', '--quiet': '#bcc3d2', '--pine': '#8cc79a', '--pine-deep': '#a9d8b4' },
  },
};
// the page's way from day to night (blender/night.py NIGHT.dusk.page): amber, rose, indigo, then the night's
const DUSK: [number, string][] = [[0.3, '#f2b27a'], [0.55, '#c47a8e'], [0.78, '#47407e']];

const c = new Color(), a = new Color(), b = new Color(), d = new Color();
const dusk = DUSK.map(([k, hex]) => [k, new Color(hex)] as const);

/** One token's colour at a look (linear): the weather's tint over day and over night, then day to night. The paper
 *  goes through dusk's colours; the ink turns over the middle of the dusk, so it always reads on the paper. */
function tone(token: Palette extends Record<infer K, string> ? K : never, night: number, rain: number, snow: number, out: Color) {
  const over = (light: 'day' | 'night', to: Color) => {
    const L = LOOKS[light];
    to.set(L.clear[token]).lerp(d.set(L.rain[token]), rain).lerp(d.set(L.snow[token]), snow);
    return to;
  };
  over('day', a);
  over('night', b);
  if (token === '--paper') {
    let k0 = 0;
    let c0 = a;
    for (const [k1, c1] of [...dusk, [1, b] as const]) {
      if (night <= k1) {
        // dusk's own colours carry a little of the weather's tint too
        const tinted = c1 === b ? b : d.copy(c1).lerp(b, 0.12 * Math.max(rain, snow));
        return out.copy(c0).lerp(tinted, (night - k0) / (k1 - k0));
      }
      k0 = k1;
      c0 = c1 === b ? b : c.copy(c1);
    }
    return out.copy(b);
  }
  const k = token === '--line' || token === '--quiet' || token.startsWith('--pine') ? smooth((night - 0.45) / 0.3) : night;
  return out.copy(a).lerp(b, k);
}

const smooth = (t: number) => {
  const x = Math.min(1, Math.max(0, t));
  return x * x * (3 - 2 * x);
};

/** The page's own colour at a look, as the screen shows it: what the island's sheet fades into (dock.ts). */
export function pageColour(night: number, rain: number, snow: number, out: Color) {
  return tone('--paper', night, rain, snow, out).convertLinearToSRGB();
}

let last = '';
/** The site's palette at the island's look, blended, written on the root; its classes once a look is past halfway. */
export function themeTo(night: number, rain: number, snow: number) {
  const key = `${night.toFixed(3)} ${rain.toFixed(3)} ${snow.toFixed(3)}`;
  if (key === last) return;
  last = key;
  const root = document.documentElement;
  for (const token of TOKENS) root.style.setProperty(token, `#${tone(token, night, rain, snow, c).getHexString()}`);
  root.classList.toggle('night', night > 0.5);
  root.classList.toggle('rain', rain > 0.5);
  root.classList.toggle('snow', snow > 0.5);
}

/** Back to the visitor's own choice (what they clicked, not what the scroll did): the classes alone, as index.html
 *  puts them before first paint. */
export function themeSettle() {
  last = '';
  const root = document.documentElement;
  for (const token of TOKENS) root.style.removeProperty(token);
  root.classList.toggle('night', saved.night > 0.5);
  root.classList.toggle('rain', saved.weather === 'rain');
  root.classList.toggle('snow', saved.weather === 'snow');
}
