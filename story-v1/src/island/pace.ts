import * as THREE from 'three';

// WHAT A TRACK CAN BE PLAYED AT. The acting is keyed a hundred samples to a unit of scroll (dock.json, chips.json,
// table.json): where a figure stands, and the weight and time of each of his clips. A sample says nothing of how long
// it should take, and what was keyed for a scroll does not all bear being played in time: a clip hands over to the next
// in a sample or two whether their poses are a nod apart or half a turn, and a gesture that was a flick of the wheel is
// a snap. So each file is read through once as it loads: its slips are mended (`mend`), he is turned to where he is
// going (`face`), and every sample is given the least time its poses and its path can be gone through in (`strain`,
// `travel`), which nothing hurries past (act.ts).

export type Track = number[];
export type Clips = Record<string, { w: Track; t: Track }>;
/** the clip a track's name plays, and how much of it a second of the track's time is (a walk stepped as a scurry) */
export type Of = (name: string) => { clip: THREE.AnimationClip; rate: number } | undefined;

/** the fastest a bone is asked to turn, degrees a second: 21 a frame at 60 (act.ts SLEW, the net under this, is 25) */
const TURN = 1250;
/** the fastest a figure goes over the ground, and through the air on a leap keyed in the track, metres a second */
const GO = 2.8, LEAP = 7.5;
/** and a thing that is thrown or shaken out: slow enough to be seen on its way */
export const THROWN = 8;
/** the fastest he turns as he goes, degrees a second: his feet have to go round with him */
const SPIN = 400;
/** the ground over which he turns to the way he is going, and from it to how he is to stand, metres */
const ROUND = 0.26;

const wrapDeg = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;
const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};

/** A clip that is out has its time set back for its next turn on the sample after its last (or on to it on the sample
 *  before its first; or while it is still coming in): read between the two, it would run through itself whole as it
 *  fades. It is held instead */
export function mend(clips: Clips): void {
  for (const { w, t } of Object.values(clips))
    for (let i = 0; i < w.length - 1; i++) {
      if (Math.abs(t[i + 1] - t[i]) < 0.16) continue;
      if (w[i] > 0.02 && w[i + 1] <= 0.02) t[i + 1] = t[i];
      else if (w[i] <= 0.02 && w[i + 1] > 0.02) t[i] = t[i + 1];
      else if (w[i] < 0.3 && w[i] < w[i + 1] && t[i] > t[i + 1]) t[i] = t[i + 1];
    }
}

/** While he is at one of `gaits` he faces the way he goes, or his feet slide: he turns to it as he sets off, and to how
 *  the track has him stand as he comes in */
export function face(g: { x: Track; y: Track; yaw: Track }, clips: Clips, gaits: string[]): void {
  const n = g.x.length, on = (i: number) => gaits.some((name) => clips[name]?.w[i] > 0.5);
  for (let a = 0; a < n; a++) {
    if (!on(a)) continue;
    let b = a;
    while (b < n - 1 && on(b + 1)) b++;
    const gone = [0];
    for (let i = a + 1; i <= b; i++) gone.push(gone[i - a - 1] + Math.hypot(g.x[i] - g.x[i - 1], g.y[i] - g.y[i - 1]));
    const all = gone[b - a], round = Math.min(ROUND, all / 2);
    if (all > 0.1) {
      const heads: number[] = [];
      for (let i = a; i <= b; i++) {
        const p = Math.max(a, i - 1), q = Math.min(b, i + 1), dx = g.x[q] - g.x[p], dy = g.y[q] - g.y[p];
        // (yaw 0 faces -Y, island axes)
        heads.push(Math.hypot(dx, dy) > 1e-4 ? (Math.atan2(dx, -dy) * 180) / Math.PI : (heads.at(-1) ?? g.yaw[i]));
      }
      const first = wrapDeg(g.yaw[a] - heads[0]), last = wrapDeg(g.yaw[b] - heads[b - a]);
      const end = g.yaw[b];
      for (let i = a; i <= b; i++) {
        const k = i - a;
        g.yaw[i] = heads[k] + first * (1 - smooth(gone[k] / round)) + last * smooth((gone[k] - all + round) / round);
      }
      // each a whole turn or none from the one before, so that reading between two never goes the long way round
      for (let i = Math.max(a, 1); i <= b; i++) g.yaw[i] = g.yaw[i - 1] + wrapDeg(g.yaw[i] - g.yaw[i - 1]);
      const over = g.yaw[b] - end;
      if (Math.abs(over) > 1) for (let i = b + 1; i < n; i++) g.yaw[i] += over;
    }
    a = b;
  }
}

// ---- how fast a clip turns its fastest bone, degrees a second, by thirtieths of a second of it
const BIN = 1 / 30;
const turning = new WeakMap<THREE.AnimationClip, Float32Array>();
const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
function turns(clip: THREE.AnimationClip): Float32Array {
  let most = turning.get(clip);
  if (most) return most;
  most = new Float32Array(Math.ceil(clip.duration / BIN) + 1);
  for (const { name, times, values } of clip.tracks) {
    if (!name.endsWith('.quaternion')) continue;
    for (let k = 0; k < times.length - 1; k++) {
      const s = times[k + 1] - times[k];
      if (s <= 0) continue;
      const rate = (qa.fromArray(values, k * 4).angleTo(qb.fromArray(values, k * 4 + 4)) * 180) / Math.PI / s;
      for (let i = Math.floor(times[k] / BIN); i <= Math.min(most.length - 1, Math.floor((times[k + 1] - 1e-5) / BIN)); i++) most[i] = Math.max(most[i], rate);
    }
  }
  turning.set(clip, most);
  return most;
}
/** the most a clip turns a bone by between two of its times */
function turned(clip: THREE.AnimationClip, t0: number, t1: number): number {
  const most = turns(clip), long = clip.duration, lo = Math.min(t0, t1), hi = Math.max(t0, t1);
  let rate = 0;
  for (let t = lo; ; t += BIN) {
    const at = Math.min(t, hi);
    rate = Math.max(rate, most[Math.min(most.length - 1, Math.floor((((at % long) + long) % long) / BIN))]);
    if (t >= hi) break;
  }
  return rate * (hi - lo);
}

type Bone = { read: { evaluate(t: number): ArrayLike<number> } };
const reading = new WeakMap<THREE.AnimationClip, Map<string, Bone>>();
function bones(clip: THREE.AnimationClip): Map<string, Bone> {
  let m = reading.get(clip);
  if (m) return m;
  m = new Map();
  for (const t of clip.tracks)
    if (t.name.endsWith('.quaternion')) m.set(t.name, { read: (t as unknown as { createInterpolant(r?: Float32Array): Bone['read'] }).createInterpolant(new Float32Array(4)) });
  reading.set(clip, m);
  return m;
}
/** degrees between two clips' poses, the furthest bone's */
function apart(a: THREE.AnimationClip, ta: number, b: THREE.AnimationClip, tb: number): number {
  const A = bones(a), B = bones(b), at = (t: number, long: number) => (t >= long && t < long + 0.05 ? long - 1e-4 : ((t % long) + long) % long);
  let most = 0;
  for (const [name, x] of A) {
    const y = B.get(name);
    if (!y) continue;
    qa.fromArray(x.read.evaluate(at(ta, a.duration)) as number[]);
    qb.fromArray(y.read.evaluate(at(tb, b.duration)) as number[]);
    most = Math.max(most, qa.angleTo(qb));
  }
  return (most * 180) / Math.PI;
}

/** What each sample of a figure's clips must take at least, in seconds, into `least` (the most of what is there and
 *  this): what his clips turn over it, and how far apart the poses are that it takes him between */
export function strain(clips: Clips, of: Of, least: Float32Array): void {
  const all = Object.entries(clips).flatMap(([name, c]) => {
    const o = of(name);
    return o ? [{ ...c, ...o }] : [];
  });
  for (let i = 0; i < least.length; i++) {
    let deg = 0, out: (typeof all)[number] | null = null, into: (typeof all)[number] | null = null, lost = -0.02, won = 0.02;
    for (const c of all) {
      const a = c.w[i], b = c.w[i + 1];
      if (Math.max(a, b) <= 0.02) continue;
      deg += Math.max(a, b) * turned(c.clip, c.t[i] * c.rate, c.t[i + 1] * c.rate);
      if (b - a < lost) [lost, out] = [b - a, c];
      if (b - a > won) [won, into] = [b - a, c];
    }
    if (out && into) deg += Math.min(won, -lost) * apart(out.clip, out.t[i] * out.rate, into.clip, into.t[i + 1] * into.rate);
    least[i] = Math.max(least[i], deg / TURN);
  }
}

/** And what a path must take: no faster than he can go (or `most`), or on a leap keyed in it (`leaps`) than he can fly */
export function travel(g: { x: Track; y: Track; z: Track; yaw?: Track }, least: Float32Array, leaps?: Track, most = GO): void {
  for (let i = 0; i < least.length; i++) {
    const d = Math.hypot(g.x[i + 1] - g.x[i], g.y[i + 1] - g.y[i], g.z[i + 1] - g.z[i]);
    least[i] = Math.max(least[i], d / (leaps && Math.max(leaps[i], leaps[i + 1]) > 0.02 ? LEAP : most));
    if (g.yaw && !(leaps && Math.max(leaps[i], leaps[i + 1]) > 0.02)) least[i] = Math.max(least[i], Math.abs(g.yaw[i + 1] - g.yaw[i]) / SPIN);
  }
}

/** where a clip of the track gets to `t` seconds into itself, as a place along the track (samples), or NaN; `from`: the
 *  first sample looked at */
export function reaches(c: { w: Track; t: Track } | undefined, t: number, from = 0): number {
  if (!c) return NaN;
  for (let i = from; i < c.w.length - 1; i++)
    if (Math.max(c.w[i], c.w[i + 1]) > 0.3 && c.t[i] <= t && c.t[i + 1] > t) return i + (t - c.t[i]) / (c.t[i + 1] - c.t[i]);
  return NaN;
}
