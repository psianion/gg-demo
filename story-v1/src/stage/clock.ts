import { prm, table } from './bus';
import { clamp, smooth } from './ease';
import { actions } from './state';

// THE ONE CLOCK, AND THE FILM THAT RUNS ON IT. The story is a film: while it is open its place, `clock.u` (0 to 18), goes on
// by time and by nothing else, and the camera, the words, the land and everything acted are read at it (island/act.ts
// hands the same number on as `p`). The stage steps it at the head of each of its frames (Stage.tsx).
//
// How long each place of the film takes is one table: what is acted (u 0 to 13) by its KINDS, no shorter than RESTS where a
// look has just arrived, then the room at ROOM; and all of it at PACE.

export const U_MAX = 18;
/** what is acted ends here, and the room begins */
const ACTED = 13;
/** places of the table to a unit of u, and samples of what is acted (act.ts) */
const FINE = 1000, PER = 100;
/** THE WHOLE FILM'S PACE. 1.1 is a tenth faster, captions and rests with the rest; 0.9 a tenth slower */
const PACE = 1;
/** how what is acted is played, stretch by stretch: [to, in u; times the pace it was keyed at, at most]. Getting somewhere
 *  and standing about go at twice the keyed pace, the gesture an errand is for at a third over it, and a reveal, where the
 *  picture is what is looked at, as fast as may be. Nothing is gone through in less than the least time its samples can be
 *  (pace.ts): past that limbs trail and feet slide */
const GOES = 2, GESTURE = 1.35, REVEAL = 4;
const KINDS: [to: number, pace: number][] = [
  [0.41, REVEAL], //                to the rope
  [1.2, GOES], [1.35, GESTURE], //  the haul, and its last heave
  [2, REVEAL], //                   the sheet ruled and painted
  [2.28, GOES], [2.85, GESTURE], // the taper, the leap and the lantern
  [3.62, GOES], [3.78, GESTURE], // blown out
  [4.91, GOES], [5.04, GESTURE], // the rain
  [5.39, GOES], [5.47, GESTURE], // the snow
  [5.74, GOES], [5.79, GESTURE], // the cloud shooed off
  [6.88, GOES], [7.2, GESTURE], //  the skeletons
  [8, GOES],
  [8.4, REVEAL], [8.9, GOES], [9, REVEAL], // into the sack; the party runs in; the land grows
  [11.64, GOES],
  [11.97, REVEAL], [12.07, GOES], [12.16, REVEAL], // the pencil; his look at whoever is watching
  [12.24, GESTURE], [12.4, REVEAL], // the shove, and away
  [12.55, REVEAL], //               the colour back
  [ACTED, GESTURE], //              the blow and the cheer
];
/** the looks the film rests on once they have arrived: [from, to] in u, and the seconds it takes over them at least. The
 *  lantern lit; out again; raining; snowing; cleared; the skeletons out; lined up; the party arrived; the die on its 1; on
 *  its 20, the page still pencil. (Nothing is acted there but the end of what came before) */
const RESTS: [number, number, number][] = [
  [3.54, 3.55, 0.52], [3.93, 4, 0.52], [5.16, 5.28, 0.52], [5.666, 5.674, 0.53], [5.97, 6, 0.52], [7.24, 7.25, 0.52], [7.91, 8, 0.52],
  [9.87, 10.2, 0.52], [11.5, 11.52, 0.2], [12.4, 12.55, 0.52],
];
/** the room's pace, seconds a unit at these places and even between them: each of its reveals is over in a second or less
 *  (the pencil to 14.5, the paint to 15.7); then it all but stands, for the cheer, and goes back in. It is as long as its
 *  two captions take to read. From 16.85 the last frame comes in, and from 17.25 it stands */
const ROOM: [number, number][] = [
  [ACTED, 1.1], [14.45, 1.02], [14.55, 0.82], [15.7, 0.82], [15.95, 8.15], [16.1, 8.15], [16.35, 2.4], [16.85, 1.6],
  [17.25, 1.5], [17.26, 2], [U_MAX, 2],
];
/** the chapter marks: the island, the light, the weather, the encounters, the party, the roll, the room, the last frame */
const CHAPTERS = [0, 2, 4, 6, 8, 10.8, 13, 16.85].map((u) => ({ u }));
/** under reduced motion the film is these stills, each held for its seconds: the reading time of what is on it */
const STILLS: [number, number][] = [
  [0, 0.9], [1.5, 2.7], [3.55, 2.4], [5.28, 0.9], [5.67, 0.9], [7.95, 0.9], [9.87, 3.7], [11.4, 0.6], [12.5, 0.9], [12.95, 2],
  [14.4, 3.4], [16.3, 2.6], [U_MAX, 0],
];
/** seconds the film takes to come to a stand, or up to its pace */
const EASE = 0.35;
/** seconds the picture takes to go under the paper, and again to come back */
const DIP = 0.25;
/** seconds it stays on what a click has just had the goblin do */
const LOOK = 1.2;
/** frames drawn under the paper at a new place before it is shown, once all it needs is in; it waits no longer than CAP
 *  seconds for that */
const SETTLED = 4, CAP = 8;

export const clock = {
  u: 0,
  /** bumped whenever u is put somewhere rather than played there, so whatever watches for a crossing starts afresh */
  jumps: 0,
};

const params = new URLSearchParams(typeof window === 'undefined' ? '' : window.location.search);
/** dev-only: ?hud=1 readout */
export const SHOW_HUD = import.meta.env.DEV && params.get('hud') === '1';

// ---- the time table: `at[i]` is the film's seconds at u i / FINE
const N = U_MAX * FINE;
const at = new Float64Array(N + 1);
/** `acting`: the seconds each sample of what is acted was keyed to take, from u 0, and `least`, the least it can. It is
 *  laid again when the party is in */
export function layFilm(acting: ArrayLike<number>, least: ArrayLike<number>): void {
  const each = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    const u = (i + 0.5) / FINE;
    if (u < ACTED) {
      const j = Math.floor(u * PER), [, pace] = KINDS.find(([to]) => u < to)!;
      each[i] = (Math.max((acting[j] ?? 0.07) / pace, least[j] ?? 0) * PER) / FINE;
    } else {
      const j = ROOM.findIndex(([b]) => u < b), [a, p] = ROOM[j - 1], [b, q] = ROOM[j];
      each[i] = (p + ((q - p) * (u - a)) / (b - a)) / FINE;
    }
  }
  for (const [a, b, secs] of RESTS) {
    const i0 = Math.round(a * FINE), i1 = Math.round(b * FINE);
    let has = 0;
    for (let i = i0; i < i1; i++) has += each[i];
    for (let i = i0; i < i1; i++) each[i] += Math.max(0, secs - has) / (i1 - i0);
  }
  for (let i = 0; i < N; i++) at[i + 1] = at[i] + each[i] / PACE;
}
layFilm([], []);

/** the film's seconds at u */
export function secsAt(u: number): number {
  const f = clamp(u, 0, U_MAX) * FINE, i = Math.min(Math.floor(f), N - 1);
  return at[i] + (at[i + 1] - at[i]) * (f - i);
}
/** and its u at so many seconds */
function placeAt(t: number): number {
  let lo = 0, hi = N;
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (at[m] <= t) lo = m;
    else hi = m;
  }
  return Math.min(U_MAX, (lo + (t - at[lo]) / (at[lo + 1] - at[lo])) / FINE);
}

/** what the film asks of the island (Stage.tsx's KitHero) */
interface Cast {
  chips: { doing(): string; passed(): [number, number][]; settle(): void } | null;
  table: { loaded: boolean; gate(): number } | null;
  room: { loaded: boolean } | null;
}

let open = false; // the story is on the page
let left = false; // the visitor is on the way out of it: nothing plays or cuts it any more
let on = false; // playing, or to be playing as soon as nothing holds it
let run = 0; // how far up to its pace it is, 0 to 1
let to: number | null = null; // where a cut is taking it, till the picture there is ready to be shown
let zeroed = false, drawn = 0, waited = 0; // under the paper: it has been back at u 0; frames drawn there; seconds spent
let veil = 0; // how much of the paper is over the picture
let look = 0; // seconds still to stay on what a click had him do
let hold = 0; // seconds still to hold a still
let offered = false; // the Roll is offered, and it waits for it

const holdOf = (u: number) => STILLS.find(([s]) => Math.abs(s - u) < 0.02)?.[1] ?? 0.9;

function cut(u: number): void {
  to = clamp(u, 0, U_MAX);
  zeroed = false;
  drawn = waited = look = 0;
  offered = false;
}

export const film = {
  chapters: CHAPTERS,
  /** the story is mounted: the film stands at its start, under no paper */
  open(): void {
    film.close();
    open = true;
    hold = holdOf(0);
  },
  /** and gone: the island is the homepage's again */
  close(): void {
    open = left = on = offered = zeroed = false;
    run = veil = look = hold = 0;
    to = null;
    clock.u = 0;
    clock.jumps++;
  },
  /** the visitor leaves: it stands still where it is, or (`home`) goes back to its first picture, and stays there */
  leave(home: boolean): void {
    on = false;
    if (home && (clock.u !== 0 || to !== null)) cut(0);
    left = true;
  },
  play(): void {
    if (!open || left) return;
    if (clock.u >= U_MAX && to === null) cut(0);
    on = true;
  },
  pause(): void {
    on = false;
  },
  /** to a place in the film, by the dip to paper. From the end it plays on from there */
  seek(u: number): void {
    if (!open || left) return;
    if (film.state === 'ended') on = true;
    cut(u);
  },
  get state(): 'playing' | 'paused' | 'waiting' | 'ended' {
    if (on) return offered ? 'waiting' : 'playing';
    return clock.u >= U_MAX && to === null ? 'ended' : 'paused';
  },
  get u() {
    return clock.u;
  },
  /** where it is, or where a cut is taking it */
  get bound() {
    return to ?? clock.u;
  },
  /** a cut is on, and what is there is not to be seen yet */
  get hidden() {
    return to !== null;
  },
  /** how much of the paper is over the picture, 0 to 1 */
  get veil() {
    return smooth(veil);
  },
  /** the film's seconds at every hundredth of u, its rests included */
  times: () => Array.from({ length: U_MAX * PER + 1 }, (_, i) => +at[(i * FINE) / PER].toFixed(4)),
};

/** The film's frame. */
export function stepFilm(dt: number, cast: Cast | null): void {
  if (!open) return;
  const chips = cast?.chips;

  // ---- a cut: under the paper, to u 0 and from there straight to the place, so that the die, the party and the chips
  // are as a page opened there has them; whatever he was on is finished at once
  if (to !== null) {
    run = 0;
    if (veil < 1) {
      veil = Math.min(1, veil + dt / DIP);
      return;
    }
    chips?.settle();
    clock.u = zeroed ? to : 0;
    clock.jumps++;
    waited += dt;
    const ready = !cast || ((to < 8 || !!cast.table?.loaded) && (to < ACTED || !!cast.room?.loaded));
    if (zeroed && ready) drawn++;
    zeroed = true;
    if (drawn <= SETTLED && waited < CAP) return;
    clock.u = to;
    to = null;
    run = on && !prm.reduced ? 1 : 0;
    hold = holdOf(clock.u);
    if (clock.u >= U_MAX) on = false;
    return;
  }
  veil = Math.max(0, veil - dt / DIP);

  // ---- what holds it: the goblin on something clicked (his way there and back too), then a moment to see it; the die
  const { u } = clock, doing = chips?.doing(), gate = cast?.table?.gate() ?? Infinity;
  const busy = !!chips && (actions.queue.length > 0 || doing === 'take' || doing === 'trot');
  if (doing === 'take') look = LOOK;
  else if (on && !busy) look = Math.max(0, look - dt);
  const goes = on && !busy && look === 0;
  const passed = chips?.passed() ?? [];
  // the end of the visitor's own stretches from `x`, if it is in one: the story does not show them what they have done
  const past = (x: number) => {
    for (;;) {
      const s = passed.find(([a, b]) => x >= a && x < b);
      if (!s) return x;
      x = s[1];
    }
  };

  offered = on && table.pill === 'roll';
  if (prm.reduced) {
    if (!goes) return;
    if (offered) hold = holdOf(u);
    hold -= dt;
    if (hold > 0) return;
    const next = STILLS.find(([s]) => s > u + 1e-6 && past(s) === s);
    if (next) cut(next[0]);
    else on = false;
    return;
  }

  if (goes && past(u) > u) return cut(past(u));
  run = clamp(run + (goes ? dt : -dt) / EASE);
  if (run === 0) return;
  // it stops dead only where nothing moves: at the die, at a stretch it will not show, at the end
  const end = Math.min(U_MAX, Math.max(u, gate), ...passed.map(([a]) => a).filter((a) => a > u));
  const t = secsAt(u) + dt * smooth(run);
  if (t < secsAt(end)) clock.u = placeAt(t);
  else {
    clock.u = end;
    run = 0;
    if (end === U_MAX) on = false;
  }
}
