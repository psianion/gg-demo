// THE WIND. One for the whole site: the page's rain and snow (site/fall.ts) and the island's (island/chips.ts createFall)
// go by it toward the screen's right, as the fire's smoke and the trees do on the homepage. What it gives is the lean as
// it is seen on the screen, whatever the island and its camera are at: a tangent, sideways for each unit down.
//
// It shifts slowly, and a gust comes by every nine seconds or so. The time is the page's own clock, so two that ask in one
// frame are told the same; held at a time, it stays as it was then.

const smooth = (x: number) => ((x = Math.min(1, Math.max(0, x))), x * x * (3 - 2 * x));
const hash = (i: number) => {
  const s = Math.sin(i * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};
const tan = (degrees: number) => Math.tan((degrees * Math.PI) / 180);

/** the least and the most it leans them, degrees from upright */
const RAIN = [5.4, 10.6], SNOW = [7, 11.4];

/** how hard it blows at a time (seconds), 0 to 1 */
function blows(t: number) {
  const slow = 0.24 + 0.15 * Math.sin(t * 0.41 + 1) + 0.08 * Math.sin(t * 0.93 + 4);
  const i = Math.floor(t / 9), at = t - i * 9 - 3.5 * hash(i);
  return Math.min(1, slow + (0.25 + 0.3 * hash(i + 50)) * smooth(at / 0.9) * (1 - smooth((at - 1.7) / 2.6)));
}

let held: number | null = null;
const now = () => held ?? performance.now() / 1000;
const lean = ([least, most]: number[]) => (t = now()) => tan(least + (most - least) * blows(t));

export const wind = {
  /** the lean of the rain, and of the snow, now or at a time of your own */
  rain: lean(RAIN),
  snow: lean(SNOW),
  /** half way between the least and the most: where all stands under reduced motion */
  still: { rain: tan((RAIN[0] + RAIN[1]) / 2), snow: tan((SNOW[0] + SNOW[1]) / 2) },
  /** stops it at a time, or at the least or the most there is of it; null lets it go on */
  hold(t: number | 'least' | 'most' | null) {
    if (typeof t !== 'string') return void (held = t);
    const way = t === 'most' ? 1 : -1;
    held = 0;
    for (let s = 0; s < 600; s += 0.05) if (way * (blows(s) - blows(held)) > 0) held = s;
  },
};
