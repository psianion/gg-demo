// THE 404's PLAYER. The goblin's performance is baked: sprite frames of him, and numbers for the die
// (public/art/404/manifest.json, made by mockups/404/bake). This plays both back on a flat page. He is drawn to a 2D
// canvas, the die is 20 flat triangles in an SVG, so there is no WebGL and no model to download.
// A page built on it owns everything else (the 4s, the camp, the copy, the buttons) and styles what this draws:
//   .n1-ground  svg   the two soft shadows on the paper: ellipse.n1-shade-die, ellipse.n1-shade-goblin
//   .n1-goblin  canvas
//   .n1-die     svg   g.n1-face[data-n] > polygon + text.n1-num, then polygon.n1-rim (the outline)
// Each face carries --k (0 to 1, how squarely the light meets it) and --up (0 to 1, how far it faces the sky); the face
// with the rolled number has [data-top]. Colour is the page's: fill a face from those two.

import { kept } from '../../../kept';

export type Theme = 'day' | 'night';
type V3 = [number, number, number];
type Quat = [number, number, number, number];

interface Face {
  n: number;
  v: [number, number, number];
  up: V3;
  size: number; // the numeral's height, in edge lengths
  at?: V3; // the numeral's middle, where it is not the face's
  stretch?: number; // how much of that height is only lengthening (the 1 and the 20 are drawn long)
}
interface Track {
  hz: number;
  pos: V3[];
  quat: Quat[];
}
type Line = [at: number, heading: string, sentence: string];
interface Act {
  duration: number;
  fps: number;
  frames?: number[];
  root?: [number, number][];
  goblin?: string; // another act whose frames and root this one plays
  sheets?: number[];
  die: Track;
  cues: Record<string, number | [number, number][]>;
  says?: Line[];
  says2?: Line[];
  endsIdleAt: number;
  value: number;
}
export interface Manifest {
  version: number;
  el: number;
  ppm: number;
  die: { verts: V3[]; faces: Face[]; restY: number };
  sheets: Record<Theme, string[]>;
  stills?: Partial<Record<Theme, { one?: string; twenty?: string }>>;
  frames: number[][]; // [sheet, x, y, w, h, ox, oy]
  idle: { fps: number; frames: number[]; root: [number, number]; duration: number };
  acts: Record<string, Act>;
}

export interface Events {
  /** the headline and the sentence change */
  says: { heading: string; sentence: string; value: number; rolls: number };
  /** the die meets the paper: where (stage px) and how hard (0 to 1) */
  impact: { x: number; y: number; strength: number };
  /** a named moment of the act goes by (land, settled, punch, contact, release) */
  cue: { name: string; act: string; t: number };
  /** an act starts or ends; while one runs, roll() does nothing */
  busy: { busy: boolean; act: string };
  /** every drawn frame of an act: the die's middle and its place on the paper, and his feet, in stage px */
  frame: { act: string; t: number; die: { x: number; y: number; gx: number; gy: number; lift: number }; goblin: { x: number; y: number } };
}

export interface Options {
  /** a positioned box; the three layers are appended to it and fill it */
  stage: HTMLElement;
  /** where the manifest and the sheets are */
  base?: string;
  theme: Theme;
  /** nothing moves: every act is shown at its punchline */
  still?: boolean;
  /** css px to a metre of the scene (the die is about 1.16 m across, he is about 1.4 m tall) */
  unit: () => number;
  /** where on the stage the die's place on the paper is, in css px */
  origin: () => { x: number; y: number };
  /** where the light comes from, by theme (scene space: x right, y up, z toward us) */
  light?: Partial<Record<Theme, V3>>;
  /** the display face's digit height in ems, to centre the numerals */
  digit?: number;
  /**
   * Called each time a picture of him has been drawn, with his canvas, the box he fills and where his feet are, in stage
   * px. A look can work over him here: with globalCompositeOperation 'source-atop' whatever it draws keeps to his shape.
   * The box changes with every move of an ear or an arm, so anything that should sit still on him is placed from his feet.
   */
  over?: (ctx: CanvasRenderingContext2D, box: { x: number; y: number; w: number; h: number }, feet: { x: number; y: number }) => void;
}

export interface Player {
  readonly ground: SVGSVGElement;
  readonly goblin: HTMLCanvasElement;
  readonly die: SVGSVGElement;
  readonly manifest: Manifest;
  readonly busy: boolean;
  readonly value: number;
  /** play the opening */
  start(): void;
  /** the next act: a reroll, a second, then the one where he turns it over. False while he is busy */
  roll(): boolean;
  /** hold an act at a time, for stills */
  seek(act: string, t: number): void;
  /** settles once every picture asked for so far is on the stage */
  readonly drawn: Promise<void>;
  /** call when the stage changes size */
  layout(): void;
  setTheme(theme: Theme): Promise<void>;
  /** scene metres to stage px */
  place(x: number, y: number, z: number): { x: number; y: number };
  on<K extends keyof Events>(name: K, fn: (e: Events[K]) => void): () => void;
  destroy(): void;
}

const SVG = 'http://www.w3.org/2000/svg';
const DEG = Math.PI / 180;
const LIGHT: Record<Theme, V3> = { day: [-1.7, 8.2, 6.2], night: [-5, 3.2, 2.6] };

const norm = (v: V3): V3 => {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
};
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** v turned by the unit quaternion q */
function turn(q: Quat, v: V3): V3 {
  const [x, y, z, w] = q;
  const tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
}

export async function natural1(o: Options): Promise<Player> {
  const base = o.base ?? '/art/404/';
  const m: Manifest = await (await fetch(kept(base + 'manifest.json'))).json();
  const sinE = Math.sin(m.el * DEG), cosE = Math.cos(m.el * DEG);
  const toUs: V3 = [0, sinE, cosE];
  const digit = o.digit ?? 0.7;
  let theme = o.theme;
  let light = norm(o.light?.[theme] ?? LIGHT[theme]);
  let u = 1, ox = 0, oy = 0, dpr = 1;
  const place = (x: number, y: number, z: number) => ({ x: ox + x * u, y: oy - (y * cosE - z * sinE) * u });

  // ---- the three layers
  const layer = <T extends Element>(el: T, name: string) => {
    el.setAttribute('class', name);
    el.setAttribute('aria-hidden', 'true');
    (el as unknown as HTMLElement).style.cssText = 'position:absolute;inset:0;width:100%;height:100%;overflow:visible;pointer-events:none';
    o.stage.append(el);
    return el;
  };
  const ground = layer(document.createElementNS(SVG, 'svg'), 'n1-ground');
  const canvas = layer(document.createElement('canvas'), 'n1-goblin');
  const dieSvg = layer(document.createElementNS(SVG, 'svg'), 'n1-die');
  const ctx = canvas.getContext('2d')!;
  const shade = (name: string) => {
    const e = document.createElementNS(SVG, 'ellipse');
    e.setAttribute('class', name);
    ground.append(e);
    return e;
  };
  const shadeDie = shade('n1-shade-die'), shadeGoblin = shade('n1-shade-goblin');

  // ---- the die: its faces' own middles and outward normals, once
  const D = m.die;
  const faces = D.faces.map((f) => {
    const [a, b, c] = f.v.map((i) => D.verts[i]);
    const mid: V3 = [(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3];
    let n = norm(cross([b[0] - a[0], b[1] - a[1], b[2] - a[2]], [c[0] - a[0], c[1] - a[1], c[2] - a[2]]));
    if (dot(n, mid) < 0) n = [-n[0], -n[1], -n[2]]; // whichever way the corners were listed, out is away from the middle
    const edge = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    const g = document.createElementNS(SVG, 'g');
    g.setAttribute('class', 'n1-face');
    g.dataset.n = String(f.n);
    const poly = document.createElementNS(SVG, 'polygon');
    const num = document.createElementNS(SVG, 'text');
    num.setAttribute('class', 'n1-num');
    num.setAttribute('text-anchor', 'middle');
    num.setAttribute('font-size', '100');
    num.setAttribute('y', String(digit * 50));
    num.textContent = f.n === 6 || f.n === 9 ? f.n + '.' : String(f.n); // a 6 and a 9 need telling apart
    g.append(poly, num);
    dieSvg.append(g);
    return { ...f, mid: f.at ?? mid, normal: n, up: norm(f.up), edge, wide: 1 / (f.stretch ?? 1), g, poly, num };
  });
  const rim = document.createElementNS(SVG, 'polygon');
  rim.setAttribute('class', 'n1-rim');
  rim.setAttribute('fill', 'none');
  dieSvg.append(rim);
  const across = Math.max(...D.verts.map((v) => Math.hypot(v[0], v[1], v[2]))); // middle to a corner

  /** the outline of the 12 corners as they fall on the page */
  function hull(p: { x: number; y: number }[]) {
    const s = [...p].sort((a, b) => a.x - b.x || a.y - b.y);
    const side = (a: typeof s) => {
      const h: typeof s = [];
      for (const q of a) {
        while (h.length > 1 && (h[h.length - 1].x - h[h.length - 2].x) * (q.y - h[h.length - 2].y) - (h[h.length - 1].y - h[h.length - 2].y) * (q.x - h[h.length - 2].x) <= 0) h.pop();
        h.push(q);
      }
      h.pop();
      return h;
    };
    return [...side(s), ...side(s.reverse())];
  }

  let dieAt: { pos: V3; quat: Quat } | null = null;
  function drawDie(pos: V3, quat: Quat) {
    dieAt = { pos, quat };
    const corners = D.verts.map((v) => {
      const w = turn(quat, v);
      return place(w[0] + pos[0], w[1] + pos[1], w[2] + pos[2]);
    });
    let top = faces[0], most = -2;
    for (const f of faces) {
      const n = turn(quat, f.normal);
      if (n[1] > most) (most = n[1]), (top = f);
      if (dot(n, toUs) <= 0.002) {
        f.g.setAttribute('visibility', 'hidden');
        continue;
      }
      f.g.removeAttribute('visibility');
      f.poly.setAttribute('points', f.v.map((i) => corners[i].x.toFixed(2) + ',' + corners[i].y.toFixed(2)).join(' '));
      f.g.style.setProperty('--k', Math.max(0, dot(n, light)).toFixed(3));
      f.g.style.setProperty('--up', Math.max(0, n[1]).toFixed(3));
      // the numeral lies in the face: its right and its up, as they fall on the page
      const up = turn(quat, f.up), right = cross(up, n), c = turn(quat, f.mid);
      const at = place(c[0] + pos[0], c[1] + pos[1], c[2] + pos[2]);
      const s = (f.size * f.edge * u) / (digit * 100), w = s * f.wide;
      matrix(f.num, right[0] * w, -(right[1] * cosE - right[2] * sinE) * w, -up[0] * s, (up[1] * cosE - up[2] * sinE) * s, at.x, at.y);
    }
    for (const f of faces) f.g.toggleAttribute('data-top', f === top);
    rim.setAttribute('points', hull(corners).map((p) => p.x.toFixed(2) + ',' + p.y.toFixed(2)).join(' '));
    // its shadow: straight under it, smaller and fainter the higher it is
    const lift = Math.max(0, pos[1] - D.restY), g = place(pos[0], 0, pos[2]), r = across * u * 0.86 * Math.max(0.5, 1 - lift * 0.3);
    shadeDie.setAttribute('cx', g.x.toFixed(1));
    shadeDie.setAttribute('cy', g.y.toFixed(1));
    shadeDie.setAttribute('rx', r.toFixed(1));
    shadeDie.setAttribute('ry', (r * sinE).toFixed(1));
    shadeDie.style.setProperty('--lift', lift.toFixed(3));
    shadeDie.style.opacity = String(Math.max(0.25, 1 - lift * 0.55));
    return { lift, g };
  }
  const matrix = (t: SVGTextElement, a: number, b: number, c: number, d: number, e: number, f: number) =>
    t.setAttribute('transform', `matrix(${a.toFixed(4)} ${b.toFixed(4)} ${c.toFixed(4)} ${d.toFixed(4)} ${e.toFixed(2)} ${f.toFixed(2)})`);

  // ---- the goblin: one crop of one sheet at a time
  const sheets: Record<Theme, (HTMLImageElement | undefined)[]> = { day: [], night: [] };
  const loading = new Map<string, Promise<void>>();
  // a browser that cannot read the sheets gets a still picture of him: one for the 1, one for the 20
  const flats: { one?: HTMLImageElement; twenty?: HTMLImageElement } = {};
  let flat: HTMLImageElement | null = null;
  function sheet(th: Theme, i: number) {
    const key = th + i;
    if (!loading.has(key))
      loading.set(
        key,
        (async () => {
          const img = new Image();
          img.decoding = 'async';
          img.src = kept(base + m.sheets[th][i]);
          await img.decode();
          sheets[th][i] = img;
        })(),
      );
    return loading.get(key)!;
  }
  const sheetsOf = (frames: number[]) => [...new Set(frames.map((f) => m.frames[f][0]))];
  const framesOf = (name: string) => m.acts[m.acts[name].goblin ?? name];
  const sheetsFor = (name: string) => (name === 'idle' ? sheetsOf(m.idle.frames) : (framesOf(name).sheets ?? sheetsOf(framesOf(name).frames!)));
  const need = (th: Theme, name: string) => Promise.all(sheetsFor(name).map((i) => sheet(th, i)));
  /** an act's sheets fetched but not opened, so its first frame is not kept waiting on the network */
  const warm = (name: string) => sheetsFor(name).forEach((i) => sheets[theme][i] || void fetch(kept(base + m.sheets[theme][i])).catch(() => {}));
  /** opened sheets are large in memory: keep the idle loop's and these acts', let the rest go (they come back from the cache) */
  function keepOnly(names: string[]) {
    const wanted = new Set(['idle', ...names].flatMap(sheetsFor));
    for (const th of ['day', 'night'] as const)
      sheets[th].forEach((img, i) => {
        if (!img || (th === theme && wanted.has(i))) return;
        sheets[th][i] = undefined;
        loading.delete(th + i);
      });
  }

  let inked: [number, number, number, number] | null = null;
  let last: { frame: number; root: [number, number] } | null = null;
  function drawGoblin(frame: number, root: [number, number]) {
    last = { frame, root };
    const f = m.frames[frame], k = u / m.ppm, p = place(root[0], 0, root[1]);
    const img = flat ?? sheets[theme][f[0]];
    if (inked) ctx.clearRect(...inked);
    if (!img) return (inked = null);
    const x = p.x + f[5] * k, y = p.y + f[6] * k, w = f[3] * k, h = f[4] * k;
    if (flat) ctx.drawImage(flat, x, y, w, h);
    else ctx.drawImage(img, f[1], f[2], f[3], f[4], x, y, w, h);
    if (o.over) {
      ctx.save();
      o.over(ctx, { x, y, w, h }, { x: p.x, y: p.y });
      ctx.restore();
    }
    inked = [Math.floor(x) - 2, Math.floor(y) - 2, Math.ceil(w) + 4, Math.ceil(h) + 4];
    const r = 0.42 * u;
    shadeGoblin.setAttribute('cx', p.x.toFixed(1));
    shadeGoblin.setAttribute('cy', p.y.toFixed(1));
    shadeGoblin.setAttribute('rx', r.toFixed(1));
    shadeGoblin.setAttribute('ry', (r * sinE).toFixed(1));
    return p;
  }

  // ---- the play
  const listeners = new Map<string, Set<(e: never) => void>>();
  const emit = <K extends keyof Events>(name: K, e: Events[K]) => listeners.get(name)?.forEach((fn) => (fn as (e: Events[K]) => void)(e));
  type Mode = 'wait' | 'act' | 'idle' | 'held';
  let mode: Mode = 'wait';
  let name = 'opening', t = 0, was = -1, idleAt = 0, rolls = 0, value = 1, busy = false, raf = 0, before = 0, lines: Line[] = [];
  let drawn: Promise<void> = Promise.resolve();
  /** show a held moment once its frames are in; held moments keep their order */
  const show = (act: string, at: number) => (drawn = drawn.then(() => need(theme, act).then(() => hold(act, at), () => hold(act, at))));

  function dieAtTime(a: Act, at: number): { pos: V3; quat: Quat } {
    const tr = a.die, i = Math.min(Math.max(at, 0) * tr.hz, tr.pos.length - 1), i0 = Math.floor(i), i1 = Math.min(i0 + 1, tr.pos.length - 1), f = i - i0;
    const p0 = tr.pos[i0], p1 = tr.pos[i1], q0 = tr.quat[i0], q1 = tr.quat[i1];
    const s = q0[0] * q1[0] + q0[1] * q1[1] + q0[2] * q1[2] + q0[3] * q1[3] < 0 ? -1 : 1; // the short way round
    const q: Quat = [q0[0] + (s * q1[0] - q0[0]) * f, q0[1] + (s * q1[1] - q0[1]) * f, q0[2] + (s * q1[2] - q0[2]) * f, q0[3] + (s * q1[3] - q0[3]) * f];
    const l = Math.hypot(...q) || 1;
    return { pos: [p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f, p0[2] + (p1[2] - p0[2]) * f], quat: [q[0] / l, q[1] / l, q[2] / l, q[3] / l] };
  }

  /** everything as it is `at` seconds into the act */
  function pose(act: string, at: number) {
    const a = m.acts[act], g = framesOf(act), d = dieAtTime(a, at);
    // he is drawn on fewer frames than the screen shows; his place on the paper moves on every one, so his way in is smooth
    const s = Math.max(at, 0) * g.fps, step = Math.min(Math.floor(s + 1e-4), g.frames!.length - 1), part = Math.min(Math.max(s - step, 0), 1);
    const r0 = g.root![step], r1 = g.root![Math.min(step + 1, g.root!.length - 1)];
    const feet = drawGoblin(g.frames![step], [r0[0] + (r1[0] - r0[0]) * part, r0[1] + (r1[1] - r0[1]) * part]);
    const { lift, g: on } = drawDie(d.pos, d.quat);
    const mid = place(...d.pos);
    emit('frame', { act, t: at, die: { x: mid.x, y: mid.y, gx: on.x, gy: on.y, lift }, goblin: feet ?? { x: 0, y: 0 } });
  }

  const say = (l: Line) => emit('says', { heading: l[1], sentence: l[2], value: l[1].endsWith('20') ? 20 : 1, rolls });
  /** what the act has to tell between two of its times */
  function tell(act: string, from: number, to: number) {
    const a = m.acts[act];
    for (const l of lines) if (l[0] > from && l[0] <= to) say(l);
    for (const [cue, v] of Object.entries(a.cues)) {
      if (typeof v === 'number') {
        if (v > from && v <= to) emit('cue', { name: cue, act, t: v });
      } else if (cue === 'impacts')
        for (const [at, strength] of v)
          if (at > from && at <= to) {
            const d = dieAtTime(a, at);
            emit('impact', { ...place(d.pos[0], 0, d.pos[2]), strength });
          }
    }
  }

  function begin(act: string) {
    name = act;
    const a = m.acts[act];
    lines = (rolls === 2 && a.says2) || a.says || [];
    t = 0;
    was = -1;
    busy = true;
    mode = 'act';
    warm(upcoming(rolls, a.value));
    emit('busy', { busy, act });
  }
  function rest() {
    const a = m.acts[name];
    value = a.value;
    idleAt = a.endsIdleAt;
    mode = 'idle';
    busy = false;
    const d = dieAtTime(a, a.duration);
    drawDie(d.pos, d.quat);
    const then = upcoming();
    keepOnly([then]);
    void need(theme, then).catch(() => {});
    emit('busy', { busy, act: name });
  }
  function tick(now: number) {
    raf = requestAnimationFrame(tick);
    // a tab that was away picks up where it left, not ahead; and the first frame's clock can read a moment before ours
    const dt = Math.min(Math.max((now - before) / 1000, 0), 0.1);
    before = now;
    if (mode === 'act') {
      const a = m.acts[name];
      t = Math.min(t + dt, a.duration);
      pose(name, t);
      tell(name, was, t);
      was = t;
      if (t >= a.duration) rest();
    } else if (mode === 'idle') {
      idleAt = (idleAt + dt) % m.idle.duration;
      const f = m.idle.frames[Math.floor(idleAt * m.idle.fps) % m.idle.frames.length];
      if (!last || last.frame !== f) drawGoblin(f, m.idle.root);
    }
  }

  /** an act shown at one moment, with the copy that moment has */
  function hold(act: string, at: number) {
    name = act;
    const a = m.acts[act];
    lines = (rolls === 2 && a.says2) || a.says || [];
    t = Math.min(at, a.duration);
    if (flat) flat = (a.value === 20 && flats.twenty) || flats.one || flat;
    pose(act, t);
    const said = lines.filter((l) => l[0] <= t).pop();
    if (said) say(said);
    if (t >= punch(act)) value = a.value;
  }
  const punch = (act: string) => (m.acts[act].cues.punch as number | undefined) ?? m.acts[act].duration;

  /** the act the next press plays. Presses run in threes: a reroll, a second, then the one where he turns it over */
  function upcoming(after = rolls, shows = value) {
    const n = (after % 3) + 1;
    if (n === 3) return 'twenty';
    if (shows === 20 && m.acts.reroll20) return 'reroll20';
    return n === 2 && m.acts.reroll2 ? 'reroll2' : 'reroll';
  }
  function next() {
    const act = upcoming();
    rolls = (rolls % 3) + 1;
    return act;
  }

  function layout() {
    const w = o.stage.clientWidth, h = o.stage.clientHeight;
    dpr = Math.min(devicePixelRatio || 1, 2);
    u = o.unit();
    ({ x: ox, y: oy } = o.origin());
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingQuality = 'high';
    inked = null;
    for (const s of [ground, dieSvg]) s.setAttribute('viewBox', `0 0 ${w} ${h}`);
    if (last) drawGoblin(last.frame, last.root);
    if (dieAt) drawDie(dieAt.pos, dieAt.quat);
  }

  // what the first picture needs, and no more; the rest comes while the opening plays
  try {
    await Promise.all([need(theme, 'opening'), need(theme, 'idle')]);
  } catch {
    for (const which of ['one', 'twenty'] as const) {
      const src = m.stills?.[theme]?.[which];
      if (!src) continue;
      const img = new Image();
      img.src = base + src;
      await img.decode().then(() => (flats[which] = img), () => {});
    }
    flat = flats.one ?? null;
  }
  layout();
  for (const s of [dieSvg, canvas, ground]) s.dataset.theme = theme;

  const player: Player = {
    ground,
    goblin: canvas,
    die: dieSvg,
    manifest: m,
    get busy() {
      return busy;
    },
    get value() {
      return value;
    },
    get drawn() {
      return drawn;
    },
    start() {
      if (o.still || flat) return (mode = 'held'), void show('opening', punch('opening'));
      begin('opening');
      before = performance.now();
      raf = requestAnimationFrame(tick);
    },
    roll() {
      if (busy) return false;
      const act = next();
      if (o.still || flat) return (value = m.acts[act].value), void show(act, punch(act)), true;
      busy = true; // held from the press, though his frames may still be on their way
      emit('busy', { busy, act });
      void need(theme, act).then(
        () => begin(act),
        () => rest(),
      );
      return true;
    },
    seek(act, at) {
      cancelAnimationFrame(raf);
      mode = 'held';
      void show(act, at);
    },
    layout,
    async setTheme(th) {
      if (th === theme) return;
      await Promise.all([need(th, 'idle'), need(th, name)]).catch(() => {});
      theme = th;
      light = norm(o.light?.[theme] ?? LIGHT[theme]);
      for (const s of [dieSvg, canvas, ground]) s.dataset.theme = theme;
      keepOnly([name, upcoming()]);
      layout();
      void need(theme, upcoming()).catch(() => {});
    },
    place,
    on(event, fn) {
      if (!listeners.has(event)) listeners.set(event, new Set());
      listeners.get(event)!.add(fn as (e: never) => void);
      return () => void listeners.get(event)!.delete(fn as (e: never) => void);
    },
    destroy() {
      cancelAnimationFrame(raf);
      ground.remove();
      canvas.remove();
      dieSvg.remove();
    },
  };
  return player;
}
