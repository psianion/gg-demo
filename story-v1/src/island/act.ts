import * as THREE from 'three';
import { clock, layFilm } from '../stage/clock';

// THE PERFORMANCE (the whole story, u 0 to 13).
//
// Everything acted in the story is keyed along u (dock.json, chips.json, table.json), and every sample of those tracks is
// worth so many seconds of playing: each module says how many (its `secs`), and the least it can be gone through in so
// that no limb jumps from one frame to the next (its `least`: pace.ts). Laid end to end here they are what the film's own
// table is made from (stage/clock.ts, which says how much faster each stretch is played), so the camera, the words, the land and what is acted all go by the one clock: `p`, where the
// performance is, is u itself, in every frame.
//
// The film is played or it is put somewhere, under paper (a chapter mark); nothing is ever run through in between. Put
// somewhere (`jumped`), everything is simply as it is there. What is left to do here is to keep every figure's bones from
// outrunning the frame.

/** samples to a unit of u: the three files' own */
const PER = 100;
/** what is acted ends here */
const LAST = 13;
/** seconds a sample is worth where nothing is acted (a stand, a look changing by itself) */
const REST = 0.03;

/** no bone of a figure turns faster than this, degrees a second, whatever its clips and their fades ask: two poses
 *  far apart can fade through a flip in a frame, and a keyed gesture can outrun the frame rate. Past it the limb
 *  trails its mark for a frame or two instead of snapping to it (25 degrees a frame at 60) */
const SLEW = 1500;

/** a module's part of the film: from u `from`, the seconds of playing each sample is worth (one every 1 / PER), and the
 *  least it may be gone through in (pace.ts) */
export interface Stretch { from: number; secs: ArrayLike<number>; least: ArrayLike<number> }

/** seconds a sample is worth at least while a figure is between two clips: the fades were keyed a sample or two wide,
 *  and played at the acting's own pace they would be a snap */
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
  /** the performance's place this frame: u. `on`: the story is being played (not the homepage's, not a run of stills) */
  at(u: number, on: boolean): number;
  /** a figure whose bones are kept to SLEW (the goblin is watched from the start) */
  watch(root: THREE.Object3D): void;
  /** after the mixers have run: every watched bone back to what its clips have it do */
  come(dt: number, on: boolean): void;
  /** and last, every watched figure's bones held to SLEW */
  calm(dt: number, on: boolean): void;
  /** a module's part has changed (the party is in: table.ts) */
  lay(): void;
  p: number;
  /** the film was put where it is (a chapter mark, or the page opened there): everything is simply as it is */
  jumped: boolean;

  // Nothing is skipped over and nobody bounds after the film any more. The island's modules and the stage still ask
  // (chips.ts, table.ts, dock.ts, Stage.tsx), and these are the answers: never
  readonly eased: number;
  readonly skipped: boolean;
  readonly bounding: boolean;
  settle(dt: number, on: boolean): void;
  step: ((at: THREE.Vector3, landing: boolean) => void) | null;
}

export function createAct(stretches: Stretch[], goblin: ActGoblin): Act {
  const lay = () => {
    const each = new Float64Array(LAST * PER).fill(REST), least = new Float64Array(LAST * PER);
    for (const s of stretches)
      for (let j = 0; j < s.secs.length; j++) {
        const i = Math.round(s.from * PER) + j;
        if (i >= each.length) continue;
        least[i] = s.least[j];
        each[i] = Math.max(s.secs[j], least[i], REST);
      }
    layFilm(each, least);
  };
  lay();

  /** `was`: each bone as it was last on screen; `keyed`: as its clips had it, before SLEW */
  interface Figure { root: THREE.Object3D; bones: THREE.Object3D[]; was: THREE.Quaternion[]; keyed: THREE.Quaternion[]; free: boolean }
  const figures: Figure[] = [];
  const shows = (o: THREE.Object3D | null): boolean => !o || (o.visible && shows(o.parent));

  let seen = -1;
  const act: Act = {
    lay,
    p: 0, jumped: false, eased: 1, skipped: false, bounding: false, step: null,
    settle() {},

    watch(root) {
      if (figures.some((f) => f.root === root)) return;
      const bones: THREE.Object3D[] = [];
      root.traverse((o) => {
        if ((o as THREE.Bone).isBone) bones.push(o);
      });
      const turns = () => bones.map((b) => b.quaternion.clone());
      figures.push({ root, bones, was: turns(), keyed: turns(), free: true });
    },

    come() {
      // (a mixer writes only what has changed: a bone still as it was left here goes back to what is keyed)
      for (const f of figures)
        f.bones.forEach((b, i) => {
          if (b.quaternion.equals(f.was[i])) b.quaternion.copy(f.keyed[i]);
          else f.keyed[i].copy(b.quaternion);
        });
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

    at(u, on) {
      act.jumped = on && seen !== clock.jumps;
      seen = on ? clock.jumps : -1;
      return (act.p = Math.min(u, LAST));
    },
  };
  act.watch(goblin.node);
  return act;
}
