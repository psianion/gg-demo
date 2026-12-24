import * as THREE from 'three';

// A FOOT THAT IS DOWN STAYS WHERE IT WAS PUT.
//
// A stride is keyed for a straight run at one speed. Turning into a run, pulling up out of one, or fading from one clip
// to the next, the body goes round or on while the clip still has the foot on the ground, and the foot is dragged
// along. So a foot is held to the spot it came down on, the leg bent to reach it (hip, knee and ankle, the foot's own
// turn kept), till the clip lifts it; what it was held back by dies away while it is in the air.
//
// Runs last, over the finished pose, and is taken off again before the mixers next write (a mixer writes only what has
// changed). The spot is kept in the space the figure stands in, which on the island bobs.

/** a toe this near its lowest (metres) has come down, and past `up` has left the ground. Its lowest is learnt as he goes, for
 *  each figure's sole and each beat's turf lie a little differently: `first` till then, forgotten at `creep` metres a second, and
 *  never above `most`. `under` his own level it is not on the ground at all (he hangs, or is on his way into the sack) */
const SOLE = { down: 0.016, up: 0.022, first: 0.02, creep: 0.015, most: 0.1, under: -0.04 };
/** the furthest a foot is held back, as a part of the leg: past it he takes a step, `STEP` of the leg high, and puts it down
 *  where it should be */
const HOLD = 0.4, STEP = 0.16;
/** seconds over which what a foot was held back by dies away once it is up */
const LET_GO = 0.15;
/** and no bone of a leg turns faster than this, degrees a second (as act.ts SLEW, which runs before this) */
const SLEW = 1380;

interface Leg { hip: THREE.Object3D; knee: THREE.Object3D; ankle: THREE.Object3D; toe: THREE.Object3D; on: boolean; /** seconds since it was let go, and whether to take a step */ since: number; steps: boolean; was: THREE.Vector3; spot: THREE.Vector3; off: THREE.Vector3; long: number }
interface Figure { root: THREE.Object3D; low: number; legs: Leg[]; keyed: THREE.Quaternion[]; last: THREE.Quaternion[]; bent: boolean; fresh: boolean }

export interface Feet {
  /** a figure whose feet are held */
  watch(root: THREE.Object3D): void;
  /** the legs as they were posed, before the mixers run */
  undo(): void;
  /** hold the feet. `quiet`: a figure put somewhere at a stroke (nothing is held); `free`: one in the air (his are let go) */
  plant(dt: number, quiet: boolean, free: (root: THREE.Object3D) => boolean): void;
}

export function createFeet(): Feet {
  const figures: Figure[] = [];
  const H = new THREE.Vector3(), K = new THREE.Vector3(), A = new THREE.Vector3(), T = new THREE.Vector3(), toe = new THREE.Vector3();
  const u = new THREE.Vector3(), v = new THREE.Vector3(), axis = new THREE.Vector3(), root = new THREE.Vector3();
  const q = new THREE.Quaternion(), pq = new THREE.Quaternion(), foot = new THREE.Quaternion();
  const shows = (o: THREE.Object3D | null): boolean => !o || (o.visible && shows(o.parent));
  /** turn a bone by a turn given in the world */
  const turn = (b: THREE.Object3D, by: THREE.Quaternion) => {
    b.parent!.getWorldQuaternion(pq);
    b.quaternion.premultiply(pq).premultiply(by).premultiply(pq.invert()).normalize();
    b.updateWorldMatrix(false, true);
  };
  const bend = (l: Leg) => {
    H.setFromMatrixPosition(l.hip.matrixWorld);
    K.setFromMatrixPosition(l.knee.matrixWorld);
    A.setFromMatrixPosition(l.ankle.matrixWorld);
    T.copy(A).add(l.off);
    l.ankle.getWorldQuaternion(foot);
    const a = u.subVectors(K, H).length(), b = v.subVectors(A, K).length();
    const d = Math.min(Math.max(T.distanceTo(H), Math.abs(a - b) * 1.05), (a + b) * 0.998);
    // the knee first, about the way it is bent already, then the whole leg onto the spot
    axis.crossVectors(u, v);
    if (axis.lengthSq() > 1e-12) {
      const to = Math.acos(Math.min(1, Math.max(-1, (d * d - a * a - b * b) / (2 * a * b))));
      turn(l.knee, q.setFromAxisAngle(axis.normalize(), to - u.angleTo(v)));
      A.setFromMatrixPosition(l.ankle.matrixWorld);
    }
    turn(l.hip, q.setFromUnitVectors(u.subVectors(A, H).normalize(), v.subVectors(T, H).normalize()));
    l.ankle.parent!.getWorldQuaternion(pq);
    l.ankle.quaternion.copy(pq.invert()).multiply(foot).normalize();
    l.ankle.updateWorldMatrix(false, true);
  };
  return {
    watch(node) {
      if (figures.some((f) => f.root === node)) return;
      const by = new Map<string, THREE.Object3D>();
      node.traverse((o) => {
        if ((o as THREE.Bone).isBone) by.set(o.name.replace(/\W/g, ''), o);
      });
      const legs = ['l', 'r'].flatMap((s) => {
        const [hip, knee, ankle, end] = ['upperleg', 'lowerleg', 'foot', 'toes'].map((n) => by.get(n + s));
        return hip && knee && ankle && end ? [{ hip, knee, ankle, toe: end, on: false, since: LET_GO, steps: false, was: new THREE.Vector3(), spot: new THREE.Vector3(), off: new THREE.Vector3(), long: 0 }] : [];
      });
      figures.push({ root: node, low: SOLE.first, legs, keyed: legs.flatMap(() => [new THREE.Quaternion(), new THREE.Quaternion(), new THREE.Quaternion()]), last: legs.flatMap(() => [new THREE.Quaternion(), new THREE.Quaternion(), new THREE.Quaternion()]), bent: false, fresh: true });
    },

    undo() {
      for (const f of figures) {
        if (!f.bent) continue;
        f.bent = false;
        f.legs.forEach((l, i) => [l.hip, l.knee, l.ankle].forEach((b, j) => b.quaternion.copy(f.keyed[i * 3 + j])));
      }
    },

    plant(dt, quiet, free) {
      for (const f of figures) {
        if (!f.legs.length) continue;
        if (quiet || !shows(f.root)) {
          f.fresh = true;
          continue;
        }
        const space = f.root.parent!;
        f.root.updateWorldMatrix(true, true);
        root.setFromMatrixPosition(f.root.matrixWorld);
        const size = space.getWorldScale(v).y;
        const up = free(f.root);
        const height = (l: Leg) => (toe.setFromMatrixPosition(l.toe.matrixWorld).y - root.y) / size;
        f.low = Math.min(SOLE.most, f.low + SOLE.creep * dt);
        for (const l of f.legs) if (height(l) > SOLE.under) f.low = Math.min(f.low, height(l));
        f.legs.forEach((l, i) => [l.hip, l.knee, l.ankle].forEach((b, j) => f.keyed[i * 3 + j].copy(b.quaternion)));
        f.bent = true;
        f.legs.forEach((l) => {
          if (f.fresh) {
            l.on = l.steps = false;
            l.off.set(0, 0, 0);
            l.since = LET_GO;
          }
          {
            l.long = (u.setFromMatrixPosition(l.hip.matrixWorld).distanceTo(K.setFromMatrixPosition(l.knee.matrixWorld)) + K.distanceTo(A.setFromMatrixPosition(l.ankle.matrixWorld)));
          }
          const high = height(l), was = l.on;
          l.on = !up && !l.steps && high > SOLE.under && high < f.low + (was ? SOLE.up : SOLE.down);
          if (l.on) {
            if (!was) l.spot.copy(space.worldToLocal(u.copy(toe).add(l.off)));
            l.off.subVectors(space.localToWorld(u.copy(l.spot)), toe).setY(0);
            const most = HOLD * l.long;
            if (l.off.length() > most) {
              l.off.setLength(most);
              l.on = false;
              l.steps = true;
            }
          }
          if (l.on) l.since = 0;
          else {
            if (was) {
              l.was.copy(l.off);
              l.since = 0;
            }
            l.since = Math.min(LET_GO, l.since + dt);
            const k = l.since / LET_GO;
            l.off.copy(l.was).multiplyScalar(1 - k * k * (3 - 2 * k));
            if (l.steps) l.off.y = STEP * l.long * 4 * k * (1 - k);
            if (k >= 1) l.steps = false;
          }
          if (l.off.length() < 1e-3 * l.long) return;
          bend(l);
        });
        const most = (SLEW * Math.PI * dt) / 180;
        f.legs.forEach((l, i) =>
          [l.hip, l.knee, l.ankle].forEach((b, j) => {
            const last = f.last[i * 3 + j];
            if (!f.fresh && dt > 0 && dt < 0.1 && last.angleTo(b.quaternion) > most) b.quaternion.copy(last.rotateTowards(b.quaternion, most));
            last.copy(b.quaternion);
          }),
        );
        f.fresh = false;
      }
    },
  };
}
