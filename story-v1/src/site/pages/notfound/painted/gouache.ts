import type { Player } from '../natural1';
import { kept } from '../../../../kept';

// The two that move, in the painting's own hand. The die: the player's faces, repainted on a small canvas that follows
// it, so a roll costs a few pictures a frame and no filter. The goblin: brushwork, the scene's light and a lit edge laid
// over each of his frames, inside his shape. The brushwork itself is baked (mockups/404/paint).

type P2 = [number, number];
type RGB = [number, number, number];

const picture = (src: string) => {
  const img = new Image();
  img.src = kept(src);
  return img;
};
const die = picture('/art/404/painted/die.webp'), coat = picture('/art/404/painted/coat.webp');
const up = (img: HTMLImageElement) => img.complete && img.naturalWidth > 0;
const night = () => document.documentElement.classList.contains('night');

const clamp = (v: number) => Math.min(1, Math.max(0, v));
const mix = (a: RGB, b: RGB, t: number) => a.map((v, i) => v + (b[i] - v) * t) as RGB;
const hex = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)) as RGB;
const css = (c: RGB, a = 1) => `rgb(${c.map(Math.round).join(' ')} / ${a})`;
const ramp = (stops: RGB[], v: number) => {
  const p = clamp(v) * (stops.length - 1), i = Math.min(Math.floor(p), stops.length - 2);
  return mix(stops[i], stops[i + 1], p - i);
};

// ---- the die
// madder in the shade to a hot vermilion in the light; grass throws green up at the faces that look down
const RED = {
  day: { body: ['#4e1229', '#8a2632', '#cb4b34', '#f07a45', '#ffb171'].map(hex), bounce: hex('#7d8f35') },
  night: { body: ['#2a1029', '#5d1c38', '#aa3a33', '#ec7a3a', '#ffbe6a'].map(hex), bounce: hex('#1f5350') },
};
const GOLD = hex('#ffcf5e');
// the baked sheet: 120 px to an em, numerals five to a row in cells of 1.7 by 1.1, then three triangles of brushwork
const EM = 120, NW = 1.7 * EM, NH = 1.1 * EM, TRI = 1.6 * EM;
// how far each edge of each face strays from the ruler: the same every frame, so the die keeps its own hand
const STEPS = 9;
const stray = Array.from({ length: 60 }, (_, e) =>
  Array.from({ length: STEPS }, (_, i) => Math.sin(e * 12.9 + i * 2.1) * 0.011 + Math.sin(e * 7.3 + i * 5.7) * 0.011),
);

export function brushDie(p: Player, root: HTMLElement) {
  const canvas = root.querySelector<HTMLCanvasElement>('.n1p-die')!, g = canvas.getContext('2d')!;
  const shadow = root.querySelector<HTMLElement>('.n1p-shadow.die')!, his = root.querySelector<HTMLElement>('.n1p-shadow.goblin')!;
  const rim = p.die.querySelector('.n1-rim')!;
  const faces = [...p.die.querySelectorAll<SVGGElement>('.n1-face')].map((el) => ({ el, n: +el.dataset.n!, poly: el.querySelector('polygon')!, num: el.querySelector('text')! }));
  const points = (el: Element) => (el.getAttribute('points') ?? '').split(' ').map((s) => s.split(',').map(Number) as P2);
  let gold = 0, raf = 0;

  function draw() {
    const hull = points(rim);
    if (hull.length < 3) return;
    const o = p.place(0, 0, 0), u = p.place(1, 0, 0).x - o.x, k = Math.min(devicePixelRatio || 1, 2);
    const xs = hull.map((q) => q[0]), ys = hull.map((q) => q[1]);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, r = (Math.max(...ys) - Math.min(...ys)) / 2;
    const size = Math.round(1.6 * u * k);
    if (canvas.width !== size) canvas.width = canvas.height = size;
    canvas.style.setProperty('--gx', ((cx - o.x) / u).toFixed(4));
    canvas.style.setProperty('--gy', ((cy - o.y) / u).toFixed(4));
    const base = () => g.setTransform(k, 0, 0, k, (0.8 * u - cx) * k, (0.8 * u - cy) * k);
    const tone = RED[night() ? 'night' : 'day'];
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, size, size);
    base();
    g.lineJoin = 'round';

    // the ground coat shows in the breaks between one face's paint and the next
    g.beginPath();
    for (const [x, y] of hull) g.lineTo(cx + (x - cx) * 0.975, cy + (y - cy) * 0.975);
    g.closePath();
    g.fillStyle = g.strokeStyle = css(ramp(tone.body, 0.3));
    g.lineWidth = 0.02 * u;
    g.fill();
    g.stroke();

    const top = faces.find((f) => f.el.hasAttribute('data-top'))?.n;
    faces.forEach(({ el, n, poly, num }, f) => {
      if (el.getAttribute('visibility') === 'hidden') return;
      const v = points(poly);
      if (v.length < 3) return;
      const mx = (v[0][0] + v[1][0] + v[2][0]) / 3, my = (v[0][1] + v[1][1] + v[2][1]) / 3;
      const lit = +el.style.getPropertyValue('--k'), sky = +el.style.getPropertyValue('--up');
      const t = lit * 1.12 - 0.12 + sky * 0.1, low = clamp((my - cy) / r) * (1 - sky);
      let c = mix(ramp(tone.body, t), tone.bounce, 0.42 * low);
      if (n === 20 && gold) c = mix(c, GOLD, gold);

      g.beginPath();
      for (let e = 0; e < 3; e++) {
        const a = v[e], b = v[(e + 1) % 3], dx = b[0] - a[0], dy = b[1] - a[1];
        for (let i = 0; i < STEPS; i++) {
          const s = 0.03 + (0.94 * i) / (STEPS - 1), off = stray[f * 3 + e][i];
          g.lineTo(a[0] + dx * s - dy * off, a[1] + dy * s + dx * off);
        }
      }
      g.closePath();
      g.fillStyle = css(c);
      g.fill();
      if (up(die)) {
        // the face's own brushwork, turned with it
        const [a, b, d] = [v[f % 3], v[(f + 1) % 3], v[(f + 2) % 3]];
        g.save();
        g.transform((b[0] - a[0]) / TRI, (b[1] - a[1]) / TRI, (d[0] - a[0]) / TRI, (d[1] - a[1]) / TRI, a[0], a[1]);
        g.globalAlpha = n === top ? 0.5 : 0.35 + 0.6 * clamp(t); // bright hairs belong on the lit faces, and the rolled number stays clear
        g.drawImage(die, (f % 3) * 1.7 * EM, NH * 4, TRI, TRI, 0, 0, TRI, TRI);
        g.restore();
      }
      // the edges turned to the light catch a thicker touch of paint
      g.fillStyle = css(mix(c, ramp(tone.body, t + 0.34), 0.85), 0.8);
      for (let e = 0; e < 3; e++) {
        const a = v[e], b = v[(e + 1) % 3], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
        let nx = dy / l, ny = -dx / l;
        if (nx * (a[0] - mx) + ny * (a[1] - my) < 0) (nx = -nx), (ny = -ny);
        const catchs = -nx * 0.75 - ny * 0.65;
        if (catchs < 0.35 || lit < 0.25) continue;
        g.beginPath();
        const s0 = 0.08 + 0.1 * Math.abs(Math.sin(f + e)), s1 = 0.72 + 0.2 * Math.abs(Math.sin(f * 3 + e));
        for (const [s, inn] of [[s0, 0.008], [(s0 + s1) / 2, 0.004], [s1, 0.012], [s1 - 0.12, 0.034], [(s0 + s1) / 2, 0.047], [s0 + 0.05, 0.036]])
          g.lineTo(a[0] + dx * s - nx * inn * u, a[1] + dy * s - ny * inn * u);
        g.fill();
      }
      const m = /matrix\(([^)]+)\)/.exec(num.getAttribute('transform') ?? '')?.[1].split(' ').map(Number);
      if (m && up(die)) {
        g.save();
        g.transform(m[0], m[1], m[2], m[3], m[4], m[5]);
        const z = 100 / EM; // the player's numerals are set 100 to the em
        g.drawImage(die, ((n - 1) % 5) * NW, Math.floor((n - 1) / 5) * NH, NW, NH, (-NW * z) / 2, (-NH * z) / 2, NW * z, NH * z);
        g.restore();
      }
    });

    // the whole of it turns away from the light, down and to the right
    g.globalCompositeOperation = 'source-atop';
    const fall = g.createLinearGradient(cx - r * 0.6, cy - r * 0.7, cx + r * 0.7, cy + r);
    fall.addColorStop(0, night() ? 'rgb(255 205 120 / 0.2)' : 'rgb(255 232 170 / 0.2)');
    fall.addColorStop(0.45, 'rgb(90 20 50 / 0)');
    fall.addColorStop(1, night() ? 'rgb(14 12 36 / 0.55)' : 'rgb(52 14 48 / 0.4)');
    g.fillStyle = fall;
    g.fillRect(cx - u, cy - u, 2 * u, 2 * u);
    g.globalCompositeOperation = 'source-over';
  }

  const watch = new MutationObserver(draw);
  watch.observe(rim, { attributes: true, attributeFilter: ['points'] });
  // the 20 warms once it can be read (the root says so), and cools when he rolls again
  const warm = () => {
    cancelAnimationFrame(raf);
    const to = root.dataset.value === '20' ? 1 : 0;
    if (root.dataset.still !== undefined) return void ((gold = to), draw());
    const step = () => {
      gold += Math.sign(to - gold) * Math.min(0.03, Math.abs(to - gold));
      draw();
      if (gold !== to) raf = requestAnimationFrame(step);
    };
    if (gold !== to) step();
  };
  const state = new MutationObserver(warm);
  state.observe(root, { attributes: true, attributeFilter: ['data-value', 'data-still'] });
  const light = new MutationObserver(draw);
  light.observe(p.die, { attributes: true, attributeFilter: ['data-theme'] });
  void die.decode().then(draw, () => {});
  // his frames drawn before the brushwork was in are drawn again with it
  let gone = false;
  if (!up(coat)) void coat.decode().then(() => gone || p.layout(), () => {});
  // a shadow needs ground to fall on: none on the bare paper before the painting starts
  const onPaint = (x: number) => clamp((x + 3.8) / 0.8);
  const off = p.on('frame', ({ die: d, goblin }) => {
    const o = p.place(0, 0, 0), u = p.place(1, 0, 0).x - o.x;
    const x = (d.gx - o.x) / u, y = (d.gy - o.y) / u;
    shadow.style.setProperty('--gx', x.toFixed(4));
    shadow.style.setProperty('--gy', y.toFixed(4));
    shadow.style.opacity = String(Math.max(0.3, 1 - d.lift * 0.55) * onPaint(x));
    const gx = (goblin.x - o.x) / u;
    his.style.opacity = String(onPaint(gx));
    his.style.setProperty('--gx', gx.toFixed(4));
    his.style.setProperty('--gy', ((goblin.y - o.y) / u).toFixed(4));
    root.toggleAttribute('data-rest', d.lift < 0.03 && Math.hypot(x, y) < 0.05);
  });
  return () => {
    gone = true;
    cancelAnimationFrame(raf);
    watch.disconnect();
    state.disconnect();
    light.disconnect();
    off();
  };
}

// ---- the goblin
const sheet = () => {
  const c = document.createElement('canvas');
  return { c, g: c.getContext('2d')! };
};
const work = sheet(), edge = sheet();

/** over one frame of him: ctx is his canvas, box where he is on it, feet where he stands, u the px to a scene unit */
export function brushGoblin(
  ctx: CanvasRenderingContext2D,
  box: { x: number; y: number; w: number; h: number },
  feet: { x: number; y: number },
  u: number,
) {
  if (!up(coat)) return;
  const k = ctx.getTransform().a, x = Math.max(0, Math.floor(box.x * k)), y = Math.max(0, Math.floor(box.y * k));
  const w = Math.min(ctx.canvas.width - x, Math.ceil(box.w * k)), h = Math.min(ctx.canvas.height - y, Math.ceil(box.h * k));
  if (w < 2 || h < 2) return;
  const dark = night(), U = u * k;
  // The light and the brushwork are placed from his feet, to the whole pixel, and not from the frame's box: the box
  // changes size with every move of an ear or an arm, which made the paint crawl over him as he stood.
  const fx = Math.round(feet.x * k) - x, fy = Math.round(feet.y * k) - y;
  const coatX = Math.round(fx - 0.78 * U), coatY = Math.round(fy - 1.18 * U);
  for (const s of [work, edge]) {
    if (s.c.width < w || s.c.height < h) (s.c.width = Math.max(s.c.width, w)), (s.c.height = Math.max(s.c.height, h));
    s.g.globalCompositeOperation = 'source-over';
    s.g.globalAlpha = 1;
    s.g.clearRect(0, 0, s.c.width, s.c.height);
    s.g.drawImage(ctx.canvas, x, y, w, h, 0, 0, w, h);
  }
  const g = work.g, e = edge.g;

  // the scene's light: warm from the upper left, cool where he turns from it
  g.globalCompositeOperation = 'overlay';
  const fall = g.createLinearGradient(fx - 0.51 * U, fy - 1.05 * U, fx + 0.5 * U, fy - 0.19 * U);
  fall.addColorStop(0, dark ? 'rgb(255 206 130 / 0.45)' : 'rgb(255 236 190 / 0.45)');
  fall.addColorStop(0.45, dark ? 'rgb(150 120 110 / 0.1)' : 'rgb(200 180 130 / 0.12)');
  fall.addColorStop(1, dark ? 'rgb(8 24 60 / 0.7)' : 'rgb(20 44 84 / 0.55)');
  g.fillStyle = fall;
  g.fillRect(0, 0, w, h);
  // his hood takes the most of it
  const hood = g.createRadialGradient(fx - 0.07 * U, fy - 0.92 * U, 0, fx - 0.02 * U, fy - 0.86 * U, U * 0.36);
  hood.addColorStop(0, dark ? 'rgb(255 200 130 / 0.4)' : 'rgb(255 214 160 / 0.55)');
  hood.addColorStop(1, 'rgb(255 200 140 / 0)');
  g.fillStyle = hood;
  g.fillRect(0, 0, w, h);
  // brushwork over the facets
  g.globalCompositeOperation = 'soft-light';
  g.globalAlpha = 0.6;
  g.drawImage(coat, coatX, coatY, 1.6 * U, 1.8 * U);
  g.globalCompositeOperation = 'source-over';
  g.globalAlpha = 0.07;
  g.drawImage(coat, coatX, coatY, 1.6 * U, 1.8 * U);
  g.globalAlpha = 1;

  // the edge that faces the light: his shape, less his shape moved away from it, broken by the brush
  const dx = Math.max(1, U * 0.02), dy = dark ? dx * 0.35 : dx * 0.8;
  e.globalCompositeOperation = 'destination-out';
  e.drawImage(ctx.canvas, x, y, w, h, dx, dy, w, h);
  e.globalAlpha = 0.7;
  e.drawImage(coat, coatX, coatY - Math.round(0.1 * U), 1.6 * U, 1.8 * U);
  e.globalAlpha = 1;
  e.globalCompositeOperation = 'source-in';
  e.fillStyle = dark ? '#ffce7a' : '#ffe9ad';
  e.fillRect(0, 0, w, h);

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalCompositeOperation = 'source-atop';
  ctx.drawImage(work.c, 0, 0, w, h, x, y, w, h);
  ctx.globalAlpha = 0.85;
  ctx.drawImage(edge.c, 0, 0, w, h, x, y, w, h);
}
