import * as THREE from 'three';
import { clock } from '../stage/clock';

// THE PERFORMANCE'S CLOCK (the whole story, u 0 to 13).
//
// Everything acted in the story is keyed along the scroll (dock.json, chips.json, table.json) and used to be read at
// the scroll's own u: a visitor's wheel ran forty seconds of acting in three, and stopped him mid-stride when it
// stopped. Now the scroll cues and time plays. The camera, the words, the sheet and the land still follow u. What is
// acted (the goblin, the rope in his hands, the lantern and the night, the cloud and its weather, the skeletons, the
// party, the die he shoves) follows `p`, a playhead of its own along the same tracks, which goes after the scroll at
// the pace the acting was keyed at:
//
//   - every sample of track is worth so many seconds of playing (each module says how many: its `secs`), and p
//     covers a second of it a second, a little more when it has fallen behind (HURRY), and never so fast that a limb or
//     a figure would jump from one frame to the next (its `least`: pace.ts);
//   - p rests only in a HOLD, a place where the story waits for the scroll. Cued past one, it plays on to the next
//     whether or not the scroll stays: an errand begun is finished;
//   - every errand has a point (POINTS: the lantern catches, the rain starts), and what the page is talking about is to
//     be on it within a few seconds (SOON) and by his hand. When the scroll is past one and playing on to it would take
//     longer, or another waits behind it, nothing is run through at speed: p goes straight to the start of the gesture
//     that makes it, the looks ease there (chips.ts) and the goblin bounds over (the `leap` clip carried along an arc:
//     settle). Points are made in their order; one the scroll has left far behind (LATE) is passed over. Back up the
//     page nothing is performed either: p goes to where the scroll's stretch leaves the story, the same way;
//   - from u 8 there are four more figures. There p only hurries on (FAST); when the scroll has gone back, or has left
//     the table for the room with p hopelessly behind, p is put where it should be, he bounds and the rest hop over
//     (table.ts). Going back past RETREAT the party is sent off while its ground is still there.
//
// Under reduced motion, and off the story, p is u.

/** samples to a unit of scroll: the three files' own */
const PER = 100;
/** where the story waits for the scroll, [from, to] in u: he stands at the fire; the haul (which is the scroll's own,
 *  so all of it); the middle of the camp; the lantern lit; out; raining; snowing; cleared; the skeletons out; lined
 *  up; the party arrived; the die waiting to be thrown; the die on 20, the page still pencil; the end */
const HOLDS: [number, number][] = [
  [0, 0.03], [0.41, 1.35], [2, 2], [3.54, 3.55], [3.93, 4], [5.16, 5.28], [5.67, 5.67], [5.97, 6], [7.24, 7.25], [7.91, 8],
  [9.87, 10.2], [11.3, 11.5], [12.4, 12.55], [13, 13],
];
/** what each errand is for, in u. `at`: where along the scroll its point is made (the lantern catches, the rain starts):
 *  a scroll that is past it should be shown it. `lead`: where he is put to make it when he would not get there soon by
 *  playing, the start of the gesture that does it. `made`: the point is made and has been seen. `must`: it is made in
 *  its turn; the others only take him somewhere, and give way to whatever comes after them */
const POINTS: { at: number; lead: number; made: number; must: boolean }[] = [
  { at: 0.41, lead: 0.41, made: 0.41, must: false }, //  to the rope
  { at: 1.35, lead: 1.2, made: 1.35, must: false }, //   the haul, from its last heave
  { at: 2, lead: 2, made: 2, must: false }, //           back to the middle of camp
  { at: 2.77, lead: 2.28, made: 2.85, must: true }, //   the lantern lit: always from the fire, the taper drawn and dipped
  { at: 3.75, lead: 3.62, made: 3.78, must: true }, //     blown out
  { at: 4.99, lead: 4.91, made: 5.04, must: true }, //   the rain: the cloud is in, he claps the dust off and calls it
  { at: 5.44, lead: 5.39, made: 5.47, must: true }, //   the snow, from his second shake
  { at: 5.76, lead: 5.74, made: 5.79, must: true }, //    the cloud shooed off
  { at: 6.95, lead: 6.88, made: 7.2, must: true }, //    the skeletons tipped out: nothing leaves that half done
  { at: 8, lead: 8, made: 8, must: false }, //           lined up, and all of it ready for the party
];
/** a point should be made within this many seconds of the scroll passing it; with another already waiting behind it he
 *  dawdles over nothing longer than `next`. A bound is worth it past `bound` seconds of playing saved */
const SOON = { by: 4.5, next: 0.6, bound: 1 };
/** a point the scroll is this far past is passed over for the next */
const LATE = 2.6;
/** going back up the page from the table, the party leaves as the scroll passes this */
const RETREAT = 9;
const TABLE = 8;
const HAUL = HOLDS[1];
/** behind by more than `from` seconds he plays faster, up to `most` times at `from + over` */
const HURRY = { from: 1, over: 2, most: 1.25 };
/** the same at the table; `lost` seconds behind with the scroll gone on into the room (GONE past the table's end), p
 *  goes straight to the end. While the scroll is at the table nothing of it is left out: the
 *  roll and what it comes to are what the beat is for */
const FAST = { from: 1.5, over: 5, most: 2, lost: 9 };
const GONE = 0.05;
/** hauling he keeps up with the scroll as far as this many times his own pace: it is the visitor's pull */
const HAUL_MOST = 3;
/** seconds the looks take to ease to where a skip has put the story */
const EASE = 0.8;
/** seconds a sample is worth where nothing is acted (a stand, a look changing by itself) */
const REST = 0.03;
/** the bound: nearer than `near` metres he only settles into the new pose, over `settle` seconds; else he is in the
 *  air `air` seconds (base, a metre, least, most) and `high` metres up at the top of it (the same); his turn to the
 *  way he goes takes the crouch (whose first pose is held `wait` seconds). He comes into the bound's clip over `fade`
 *  seconds, and out of it, from `stick` seconds after he lands, over `turn`, as he turns to face as he should */
const BOUND = { near: 0.3, settle: 0.34, wait: 0.05, air: [0.3, 0.11, 0.42, 0.85], high: [0.2, 0.2, 0.3, 1.3], fade: 0.24, stick: 0.05, turn: 0.32 };
/** seconds everyone else takes to come out of the pose a skip found them in */
const COME = 0.5;

/** no bone of a figure turns faster than this, degrees a second, whatever its clips and their fades ask: two poses
 *  far apart can fade through a flip in a frame, and a keyed gesture can outrun the frame rate. Past it the limb
 *  trails its mark for a frame or two instead of snapping to it (25 degrees a frame at 60) */
const SLEW = 1500;

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (t: number) => {
  const c = clamp(t);
  return c * c * (3 - 2 * c);
};
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** a module's part of the clock: from u `from`, the seconds of playing each sample is worth (one every 1 / PER), and the
 *  least it may be gone through in however far behind he is (pace.ts) */
export interface Stretch { from: number; secs: ArrayLike<number>; least: ArrayLike<number> }

/** seconds a sample is worth at least while a figure is between two clips: the fades were keyed a sample or two wide
 *  for the scroll's pace, and played at the acting's own they would be a snap */
const FADE = 0.11;

/** What each sample of one figure's clips is worth in seconds of playing, added into `secs` (the most of what is
 *  there and this): the most any clip that weighs moves on over it, times `pace(name)` (0 for a clip that keeps its
 *  own clock, an idle), and no less than FADE where two clips share the figure. `skip` marks samples already settled */
export function worth(clips: Record<string, { w: number[]; t: number[] }>, secs: Float32Array, pace: (name: string) => number, skip?: Uint8Array): void {
  const all = Object.entries(clips);
  for (let i = 0; i < secs.length; i++) {
    if (skip?.[i]) continue;
    let s = secs[i], shared = 0;
    for (const [name, c] of all) {
      const a = c.w[i], b = c.w[i + 1];
      if (Math.max(a, b) > 0.05 && Math.min(a, b) < 0.95) shared++;
      const k = pace(name);
      if (k > 0 && c.t && Math.min(a, b) > 0.05) s = Math.max(s, Math.abs(c.t[i + 1] - c.t[i]) * k);
    }
    secs[i] = shared > 1 ? Math.max(s, FADE) : s;
  }
}

export interface ActGoblin {
  node: THREE.Object3D;
  /** every action of his, whoever steps it */
  acts: THREE.AnimationAction[];
  /** the bound: its action, and the seconds into it his feet leave the ground and meet it again (goblin_anim LEAP) */
  leap: { action: THREE.AnimationAction; off: number; on: number } | null;
}

export interface Act {
  /** the performance's u this frame. `on`: the story is playing (else p is u). `gate`: p may not pass this yet (the
   *  die is still to be thrown). `passed`: stretches the story does not play (a clicked chip's: the visitor's) */
  at(u: number, dt: number, on: boolean, gate: number, passed: [number, number][]): number;
  /** after every module has posed him for p: the bound that carries him over what a skip left out */
  settle(dt: number, on: boolean): void;
  /** a figure whose bones are kept to SLEW (the goblin is watched from the start) */
  watch(root: THREE.Object3D): void;
  /** after the mixers have run: whoever a skip or a bound has given a new pose comes to it out of the one he was in */
  come(dt: number, on: boolean): void;
  /** and last, every watched figure's bones held to SLEW */
  calm(dt: number, on: boolean): void;
  /** a module's part has changed (the party is in: table.ts) */
  lay(): void;
  p: number;
  /** how far the looks have eased to where the last skip put the story, 0 to 1 */
  eased: number;
  /** a skip began this frame: the looks ease from what is on screen */
  skipped: boolean;
  /** p was put where it is (the page opened there): everything is simply as it is, nothing eases */
  jumped: boolean;
  /** he is on a bound */
  bounding: boolean;
  /** his feet leave the ground, or meet it (where) */
  step: ((at: THREE.Vector3, landing: boolean) => void) | null;
}

export function createAct(stretches: Stretch[], goblin: ActGoblin): Act {
  const last = HOLDS[HOLDS.length - 1][1], n = Math.round(last * PER) + 1;
  const sec = new Float64Array(n), each = new Float64Array(n - 1), least = new Float64Array(n - 1);
  const lay = () => {
    each.fill(REST);
    least.fill(0);
    for (const s of stretches)
      for (let j = 0; j < s.secs.length; j++) {
        const i = Math.round(s.from * PER) + j;
        if (i < 0 || i >= n - 1) continue;
        least[i] = s.least[j];
        each[i] = Math.max(s.secs[j], least[i], REST);
      }
    for (let i = 1; i < n; i++) sec[i] = sec[i - 1] + each[i - 1];
  };
  lay();
  const secAt = (u: number) => {
    const f = clamp(u, 0, last) * PER, i = Math.min(Math.floor(f), n - 2);
    return sec[i] + (sec[i + 1] - sec[i]) * (f - i);
  };
  /** where `dt` seconds of playing at `pace` take p on the way to `to` */
  const play = (p: number, to: number, dt: number, pace: number) => {
    const on = to > p, end = to * PER;
    let f = p * PER;
    for (;;) {
      const i = on ? Math.min(Math.floor(f + 1e-7), n - 2) : Math.max(Math.ceil(f - 1e-7) - 1, 0);
      const edge = on ? Math.min(i + 1, end) : Math.max(i, end), worth = Math.max(each[i] / pace, least[i]);
      const cost = Math.abs(edge - f) * worth;
      if (cost >= dt) return (f + ((on ? 1 : -1) * dt) / worth) / PER;
      dt -= cost;
      f = edge;
      if (edge === end) return to;
    }
  };
  /** where p is bound for with the scroll at u: u itself in a hold, else the next hold's start */
  const target = (u: number) => {
    for (const [a, b] of HOLDS) if (u <= b) return Math.max(a, u);
    return last;
  };
  const hauling = (x: number) => x >= HAUL[0] && x <= HAUL[1];

  // ---- the bound
  const { node, acts, leap } = goblin;
  const NA = acts.length, leapAt = leap ? acts.indexOf(leap.action) : -1;
  const from = new THREE.Vector3(), to = new THREE.Vector3(), shown = new THREE.Vector3(), v = new THREE.Vector3();
  let fromYaw = 0, shownYaw = 0;
  let bound: null | { t: number; hop: boolean; air: number; high: number; heading: number; dest: THREE.Vector3; landed: boolean; again: boolean } = null;
  let begin = false;

  /** `shown`: as each bone was last on screen, before SLEW. `keyed`: as its clips had it. `off`: how far that was from the pose it was then sent to, a
   *  fixed turn, step and stretch that dies away over `over` seconds (`t` of them gone). Two moving poses blended by weight go the short
   *  way round between them, and where they pass half a turn apart the limb flips; this cannot */
  interface Bone { q: THREE.Quaternion; at: THREE.Vector3; size: THREE.Vector3 }
  interface Figure { root: THREE.Object3D; bones: THREE.Object3D[]; was: THREE.Quaternion[]; free: boolean; shown: Bone[]; keyed: Bone[]; off: Bone[]; t: number; over: number; start: number; unseen: boolean }
  const figures: Figure[] = [];
  const bone = (o: THREE.Object3D): Bone => ({ q: o.quaternion.clone(), at: o.position.clone(), size: o.scale.clone() });
  const none = new THREE.Quaternion(), turn = new THREE.Quaternion();
  const send = (f: Figure | undefined, over: number) => { if (f) f.start = over; };
  const shows = (o: THREE.Object3D | null): boolean => !o || (o.visible && shows(o.parent));

  let fresh = true, seen = -1, uWas = 0, low = Infinity;
  /** seconds since the scroll passed each point, till it is made */
  const waited = POINTS.map(() => 0);
  const act: Act = {
    lay,
    p: 0, eased: 1, skipped: false, jumped: false, bounding: false, step: null,

    watch(root) {
      if (figures.some((f) => f.root === root)) return;
      const bones: THREE.Object3D[] = [];
      root.traverse((o) => {
        if ((o as THREE.Bone).isBone) bones.push(o);
      });
      figures.push({ root, bones, was: bones.map((b) => b.quaternion.clone()), free: true, shown: bones.map(bone), keyed: bones.map(bone), off: bones.map(bone), t: 1, over: 1, start: 0, unseen: true });
    },

    come(dt, on) {
      for (const f of figures) {
        const seen = shows(f.root);
        if (!on || !seen || f.unseen || act.jumped) [f.start, f.t] = [0, f.over];
        f.unseen = !seen || !on;
        const starts = f.start > 0;
        if (starts) [f.t, f.over, f.start] = [0, f.start, 0];
        else f.t = Math.min(f.over, f.t + dt);
        const left = 1 - smooth(f.t / f.over);
        for (let i = 0; i < f.bones.length; i++) {
          const b = f.bones[i], s = f.shown[i], o = f.off[i], k = f.keyed[i];
          // (a mixer writes only what has changed: a bone still as it was left here goes back to what is keyed)
          if (b.quaternion.equals(s.q) || b.quaternion.equals(f.was[i])) b.quaternion.copy(k.q);
          else k.q.copy(b.quaternion);
          if (b.position.equals(s.at)) b.position.copy(k.at);
          else k.at.copy(b.position);
          if (b.scale.equals(s.size)) b.scale.copy(k.size);
          else k.size.copy(b.scale);
          if (starts) {
            o.q.copy(b.quaternion).invert().premultiply(s.q);
            o.at.subVectors(s.at, b.position);
            o.size.subVectors(s.size, b.scale);
          }
          if (left > 0) {
            b.quaternion.premultiply(turn.slerpQuaternions(none, o.q, left));
            b.position.addScaledVector(o.at, left);
            b.scale.addScaledVector(o.size, left);
          }
          s.q.copy(b.quaternion);
          s.at.copy(b.position);
          s.size.copy(b.scale);
        }
      }
    },

    calm(dt, on) {
      const most = (SLEW * Math.PI * dt) / 180;
      for (const f of figures) {
        // put somewhere at a stroke, or only now on screen: it is simply as it is
        const seen = shows(f.root);
        const free = f.free || !on || !seen || act.jumped || dt <= 0 || dt > 0.1;
        f.free = !seen;
        for (let i = 0; i < f.bones.length; i++) {
          const q = f.bones[i].quaternion, was = f.was[i];
          if (free || was.angleTo(q) <= most) was.copy(q);
          else q.copy(was.rotateTowards(q, most));
        }
      }
    },

    at(u, dt, on, gate, passed) {
      act.skipped = act.jumped = false;
      if (!on) {
        fresh = true;
        act.eased = 1;
        begin = false;
        return (act.p = clamp(u, 0, last));
      }
      const go = (where: number, quiet: boolean) => {
        act.p = where;
        if (quiet) act.jumped = true;
        else {
          act.skipped = begin = true;
          for (const f of figures) if (f.root !== node) send(f, COME);
        }
        act.eased = quiet ? 1 : 0;
        return where;
      };
      // going back past RETREAT the table is cleared, and stays so till the scroll comes on again
      if (u < RETREAT && u < uWas - 1e-5 && act.p > TABLE) low = u;
      if (u > low + 0.06 || u < TABLE) low = Infinity;
      low = Math.min(low, low < Infinity ? u : Infinity);
      uWas = u;
      const want = Math.min(target(u), Math.max(gate, 0), low < Infinity ? TABLE : Infinity);
      if (fresh || seen !== clock.jumps) {
        fresh = false;
        seen = clock.jumps;
        bound = null;
        low = Infinity;
        waited.fill(0);
        return go(Math.min(target(u), Math.max(gate, 0)), true);
      }
      // (with only a step to go he is there sooner, and so is all the rest)
      act.eased = Math.min(1, act.eased + dt / (bound?.hop ? BOUND.settle : EASE));
      let p = act.p;
      // a clicked chip's stretch is the visitor's: the story plays nothing there, and is through it at once
      for (const [a, b] of passed) if (p >= a && p < b && want > p) p = act.p = Math.min(want, b);
      const ps = secAt(p), ws = secAt(want);
      POINTS.forEach((k, j) => (waited[j] = u >= k.at && p < k.made ? waited[j] + dt : 0));
      if (want > p + 1e-6) {
        // how far ahead the scroll itself is, in seconds of playing (an errand's own length is not a lag)
        const ahead = clamp(u, p, want), lag = secAt(ahead) - ps;
        if (bound || begin || act.eased < 1) return p;
        if (lag > FAST.lost && u > last + GONE) return go(ahead, false);
        if (p < TABLE) {
          // the point to be made now: the first that is waiting, but for those that only lead to it or are long past
          let next = -1, more = 0;
          POINTS.forEach((k, j) => {
            if (!waited[j]) return;
            more++;
            if (next < 0 || !POINTS[next].must || u - POINTS[next].at > LATE) [next, more] = [j, 0];
          });
          if (next >= 0) {
            const { at, lead } = POINTS[next], to = Math.min(lead, want), far = secAt(to) - ps;
            if (to > p && far > SOON.bound && (more ? far > SOON.next : secAt(at) - ps > SOON.by - waited[next])) return go(to, false);
          }
        }
        const haul = hauling(p) && hauling(want), { from: f0, over, most } = p >= TABLE ? FAST : HURRY;
        // (at the errand the scroll is at, he takes his time: he hurries only once it has gone on to another)
        const pace = haul ? clamp(lag / 0.25, 1, HAUL_MOST) : want <= HOLDS.find(([, b]) => p + 1e-6 <= b)![1] ? 1 : 1 + (most - 1) * smooth((lag - f0) / over);
        act.p = play(p, want, dt, pace);
      } else if (want < p - 1e-6) {
        // back up the page: the haul is paid out as it was taken in; anything else is simply as that stretch leaves it
        if (hauling(p) && hauling(want) && ps - ws < 1.5) {
          if (!bound && !begin) act.p = play(p, want, dt, clamp((ps - ws) / 0.25, 1, HAUL_MOST));
        } else return go(want, false);
      }
      return act.p;
    },

    settle(dt, on) {
      to.copy(node.position);
      const toYaw = node.rotation.y;
      if (!on) bound = null;
      const moved = begin && on && !!bound && !bound.hop;
      if (begin && on && (!bound || bound.hop)) {
        // from what was last on screen to what the modules have just made of him
        from.copy(shown);
        fromYaw = shownYaw;
        const d = Math.hypot(to.x - from.x, to.z - from.z);
        const hop = !leap || leapAt < 0 || (d < BOUND.near && Math.abs(to.y - from.y) < 0.25);
        bound = {
          t: 0, hop, landed: false, again: false, dest: to.clone(),
          air: clamp(BOUND.air[0] + BOUND.air[1] * d, BOUND.air[2], BOUND.air[3]),
          high: clamp(BOUND.high[0] + BOUND.high[1] * d, BOUND.high[2], BOUND.high[3]),
          heading: d > 0.05 ? Math.atan2(to.x - from.x, to.z - from.z) : fromYaw,
        };
        send(figures[0], hop ? BOUND.settle : BOUND.fade);
      }
      // called on while he is on a bound: he comes down and springs again, or if it is no distance only changes his pose
      if (moved && to.distanceTo(bound!.dest) > 0.3) bound!.again = true;
      else if (moved && bound!.landed) send(figures[0], COME);
      begin = false;
      act.bounding = !!bound;
      if (!bound) {
        shown.copy(to);
        shownYaw = toYaw;
        return;
      }
      const b = bound;
      const was = b.t;
      b.t += dt;
      if (!b.again) b.dest.lerp(to, 1 - Math.exp(-dt / 0.1)); // (sent somewhere else in the air, he comes down, and springs again)
      let lt = -1, yaw: number; // (`lt`: seconds into the bound's clip, while it is that he is in)
      if (b.hop) {
        // too near to bound: he settles from the one pose into the other
        const k = smooth(b.t / BOUND.settle);
        node.position.lerpVectors(from, b.dest, k);
        yaw = fromYaw + wrap(toYaw - fromYaw) * k;
        if (b.t >= BOUND.settle) bound = null;
      } else {
        const L = leap!;
        const now = Math.max(0, b.t - BOUND.wait), before = Math.max(0, was - BOUND.wait);
        const k = clamp((now - L.off) / b.air), down = now - L.off - b.air;
        // the clip: its crouch and spring at its own pace, its time in the air spread over his, its landing at its own
        lt = now < L.off ? now : k < 1 ? L.off + k * (L.on - L.off) : L.on + down;
        node.position.lerpVectors(from, b.dest, k);
        node.position.y += 4 * b.high * k * (1 - k);
        yaw = fromYaw + wrap(b.heading - fromYaw) * smooth(now / (L.off * 0.9));
        if (down > 0 && !b.again) yaw += wrap(toYaw - yaw) * smooth(down / BOUND.turn);
        if (down >= BOUND.stick && !b.again) {
          lt = -1;
          if (was - BOUND.wait - L.off - b.air < BOUND.stick) send(figures[0], BOUND.turn);
        }
        if (before < L.off && now >= L.off) act.step?.(v.copy(from), false);
        if (!b.landed && down >= 0) {
          b.landed = true;
          act.step?.(v.copy(b.dest), true);
        }
        if (b.again && down >= 0.14) {
          bound = null;
          begin = true;
        } else if (down >= BOUND.stick + BOUND.turn) bound = null;
      }
      node.rotation.y = yaw;
      if (lt >= 0)
        for (let i = 0; i < NA; i++) {
          acts[i].setEffectiveWeight(i === leapAt ? 1 : 0);
          if (i === leapAt) acts[i].time = lt;
        }
      shown.copy(node.position);
      shownYaw = yaw;
    },
  };
  act.watch(node);
  return act;
}
