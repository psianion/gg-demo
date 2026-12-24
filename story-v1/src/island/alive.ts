import * as THREE from 'three';

// WHAT A FIGURE DOES WHEN IT IS DOING NOTHING.
//
// The clips have everyone act; between two acts they stood as still as statues. This lays a little life over whatever
// the clips have made of a figure: it blinks, looks at what the beat is about (the eyes first, then the head), breathes,
// goes from one leg to the other, and what hangs on it swings. The goblin's ears have their own mind, the skeletons
// clack their jaws, and out in the snow they shiver.
//
// It runs after the mixers (and after act.ts `come`, before its `calm`, for those on the island) and is taken off again
// before they next write (`undo`), so nothing of it piles up. Every bone is turned from where its clip has it: a
// blink closes the lid the rest of the way from wherever that is, for a clip that moves the lids too would halve one
// mixed in with it.
//
// Nothing here is random: each figure draws from its own row of numbers, started again from its name and the beat's `key` (where
// the performance is and what the visitor has chosen), so no two are in step and the same visit looks the same twice.
//
// A figure faces +Z in its own space, its left hand to +X, and so do its hips, spine, chest, head and jaw (their files);
// an eye looks along its own +Y, its +Z up.

const DEG = Math.PI / 180;

/** degrees at which each one's upper lid meets the lower (measured on the heads: actions.json `lid_shuts_at`) */
const SHUT: Record<string, number> = { goblin: 39, bard: 46, fighter: 45, monk: 47, warlock: 47 };
const SHUT_FOLK = 48;
/** a blink, in seconds: down, shut, up; the next one after `gap[0]` to `gap[1]` more, or, one in `twice`, at once */
const BLINK = { down: 0.085, shut: 0.05, up: 0.15, gap: [2.2, 5.6], twice: 0.17, slow: 0.14 };
/** how far the eyes go in their sockets, degrees (yaw, up or down), and what lies further round than `behind` is not looked at */
const EYES = { yaw: 26, pitch: 18, behind: 105 };
/** the shoulders come round after the head: their part of a look, and the most they turn, degrees */
const SHOULDERS = { part: 0.3, most: 17 };
/** what is looked at is held for so many seconds, and then for so many the clip has the head to itself */
const LOOK = { hold: [1.3, 3.4], rest: [0.7, 2] };
/** breaths a second, resting and winded, how far the chest rises (metres) and leans (degrees); and the seconds it takes to
 *  be winded and to get over it */
const BREATH = { slow: 0.27, fast: 0.85, rise: 0.007, lean: 1.8, tire: 3, recover: 5 };
/** from one leg to the other: seconds between, metres the hips go over, degrees they and the shoulders tip and turn */
const SWAY = { gap: [2.4, 5.6], over: 0.028, tip: 3.8, turn: 6, speed: 3.4 };

/** the kinds of figure: how much of a look the head takes, and the most it turns (yaw, pitch); whether its feet are held where they
 *  stand (feet.ts), so that its hips may go over them; how much of the breath's rise it has (hands lie on the table) */
const KINDS = {
  goblin: { head: 0.6, most: [36, 24], stands: true, rise: 1 },
  party: { head: 0.55, most: [34, 14], stands: true, rise: 1.25 },
  bones: { head: 1, most: [44, 18], stands: false, rise: 0 },
  seated: { head: 0.35, most: [13, 7], stands: false, rise: 0.4 },
  /** her cheek is on her fist */
  propped: { head: 0.1, most: [4, 2], stands: false, rise: 0.15 },
};
export type Kind = keyof typeof KINDS;

/** what hangs loose, by its bone: metres to its tip, how fast it swings (a second), how soon it stops, the most it turns */
const HANGS: Record<string, [long: number, swings: number, damped: number, most: number]> = {
  earl2: [0.11, 4.6, 0.26, 26], earr2: [0.11, 4.2, 0.26, 26], pouch1: [0.09, 2.7, 0.2, 24], rope: [0.12, 2.2, 0.24, 20],
};

/** something to look at: a thing, or a place in the space the figure stands in */
export type Spot = THREE.Object3D | THREE.Vector3;
/** what the beat says of a figure this frame */
export interface Beat {
  /** where the performance is and what has been chosen, in a word: another key starts another row of numbers */
  key: string;
  /** 1 while it only stands (or sits) there, 0 while its clip has it do something */
  loose: number;
  looks: Spot[];
  /** the first of `looks` is what it is all about: nobody looks away for long */
  must?: boolean;
  /** hard at work, or running */
  work?: number;
  /** a light has flared in its face */
  flare?: number;
  rain?: number;
  snow?: number;
  /** the goblin's ears pricked up */
  up?: number;
}

export interface Alive {
  /** the figure as its clips left it: before the mixers run */
  undo(): void;
  /** and this over it, after they have */
  at(dt: number, beat: Beat): void;
  /** put somewhere at a stroke: it starts over */
  reset(): void;
  head: THREE.Object3D;
}

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (t: number) => {
  const c = clamp(t);
  return c * c * (3 - 2 * c);
};
const seedOf = (s: string) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
};
/** a number of its own, 0 to 1, for a name: a phase or a pace that nobody shares */
export const own = (name: string) => {
  let h = seedOf(name);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
};

/** eased toward a mark without passing it */
class Ease {
  x = 0;
  v = 0;
  constructor(private speed: number) {}
  to(mark: number, dt: number) {
    const w = this.speed, e = Math.exp(-w * dt), a = this.x - mark, b = this.v + w * a;
    this.x = mark + (a + b * dt) * e;
    this.v = (this.v - w * b * dt) * e;
    return this.x;
  }
  set(x: number) {
    this.x = x;
    this.v = 0;
  }
}

/** when somebody last began a blink, by the space they stand in: a thing they all turn to has them blink on the way, and two that
 *  shut their eyes together look like a machine */
const lastBlink = new WeakMap<THREE.Object3D, number>();
const APART = 150; // milliseconds

const q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), none = new THREE.Quaternion();
const v = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), s3 = new THREE.Vector3();
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const m4 = new THREE.Matrix4();

/** `name`: who it is (its lids, its row of numbers). `root`: the node that is moved about. `clips`: its file's, for how its lids shut
 *  and its brows lift */
export function createAlive(name: string, kind: Kind, root: THREE.Object3D, clips: THREE.AnimationClip[]): Alive {
  const K = KINDS[kind];
  const by = new Map<string, THREE.Object3D>();
  root.traverse((o) => {
    if ((o as THREE.Bone).isBone) by.set(o.name.replace(/\W/g, ''), o);
  });
  const bone = (n: string) => by.get(n);
  const head = bone('head')!, chest = bone('chest')!, hips = bone('hips'), jaw = bone('jaw');
  const neck = head.parent === chest ? head : head.parent!; // (the five at the table have one)
  const arms = [bone('upperarml'), bone('upperarmr')].filter((b) => !!b);
  const legs = [bone('upperlegl'), bone('upperlegr')].filter((b) => !!b);
  const ears = [bone('earl1'), bone('earr1')];
  // a metre in the rig's own units
  let unit = 1;
  for (let p = chest.parent; p && p !== root; p = p.parent) unit /= p.scale.y;

  /** a bone's turn at rest, and from there where a clip takes it at most */
  const reach = (clip: string, b: THREE.Object3D | undefined) => {
    const track = b && clips.find((c) => c.name === clip)?.tracks.find((t) => t.name.replace(/\W/g, '') === `${b.name.replace(/\W/g, '')}quaternion`);
    if (!track) return null;
    const rest = new THREE.Quaternion().fromArray(track.values, 0), at = new THREE.Quaternion(), most = rest.clone();
    for (let i = 4; i < track.values.length; i += 4) if (rest.angleTo(at.fromArray(track.values, i)) > rest.angleTo(most)) most.copy(at);
    return { rest, turn: rest.clone().invert().multiply(most).normalize() };
  };
  const lids = ['lidl', 'lidr', 'lid_lowl', 'lid_lowr'].flatMap((n) => {
    const b = bone(n), r = reach('blink', b);
    if (!b || !r) return [];
    // (the upper two to where this head's lids meet, whatever the clip says)
    if (!n.includes('low')) {
      if (r.turn.w < 0) r.turn.set(-r.turn.x, -r.turn.y, -r.turn.z, -r.turn.w);
      r.turn.setFromAxisAngle(v.set(r.turn.x, r.turn.y, r.turn.z).normalize(), (SHUT[name] ?? SHUT_FOLK) * DEG);
    }
    return [{ b, shut: r.rest.multiply(r.turn) }];
  });
  const eyes = ['eyel', 'eyer'].flatMap((n) => {
    const b = bone(n), r = reach('glance_left', b);
    return b && r ? [{ b, rest: r.rest }] : [];
  });
  const brows = ['browl', 'browr'].flatMap((n) => {
    const b = bone(n), r = reach('brow_lift', b);
    return b && r ? [{ b, turn: r.turn }] : [];
  });
  const hangs = Object.entries(HANGS).flatMap(([n, [long, swings, damped, most]]) => {
    const b = bone(n);
    return b ? [{ b, long, w: swings * Math.PI * 2, damped, most: most * DEG, at: new THREE.Vector3(), v: new THREE.Vector3(), fresh: true }] : [];
  });
  const touched = [hips, chest, neck, head, jaw, ...arms, ...legs, ...ears, ...lids.map((l) => l.b), ...eyes.map((e) => e.b), ...brows.map((b) => b.b), ...hangs.map((h) => h.b)]
    .filter((b, i, all): b is THREE.Object3D => !!b && all.indexOf(b) === i)
    .map((b) => ({ b, q: new THREE.Quaternion(), p: new THREE.Vector3() }));
  let laid = false;

  /** a bone's own matrix in the space the figure stands in */
  const placeOf = (b: THREE.Object3D, out: THREE.Matrix4) => {
    b.updateMatrix();
    out.copy(b.matrix);
    for (let p = b.parent; p && p !== root.parent; p = p.parent) {
      p.updateMatrix();
      out.premultiply(p.matrix);
    }
    return out;
  };
  /** what hangs on a bone kept as it stood (`by` is the turn the bone was given in its parent's space, `was` its own before) */
  const keep = (list: THREE.Object3D[], by: THREE.Quaternion, was: THREE.Quaternion, k = 1) => {
    q2.copy(was).invert().multiply(k < 1 ? s4.slerpQuaternions(none, by, k).invert() : s4.copy(by).invert()).multiply(was);
    for (const b of list) b.quaternion.premultiply(q2);
  };
  const s4 = new THREE.Quaternion(), was = new THREE.Quaternion(), turn = new THREE.Quaternion();

  // ---- its row of numbers, and where it is in each thing it does
  let row = 0, key = '';
  const next = () => {
    row = (row + 0x6d2b79f5) >>> 0;
    let t = Math.imul(row ^ (row >>> 15), 1 | row);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const among = ([a, b]: number[]) => a + (b - a) * next();
  let fresh = true;
  let blinkIn = 1, blinkT = -1, blinkLong = 1, again = false;
  let lookIn = 1, spot: Spot | null = null, lastSpot = -1;
  let dartIn = 1, dartX = 0, dartY = 0;
  let swayIn = 1, side = 1, swayTo = 0, turnTo = 0, tiltTo = 0;
  let breath = 0, winded = 0, looseK = 0;
  let twitchIn = 1, twitchT = -1, twitchEar = 0, clackIn = 1, clackT = -1, clacks = 2, shiverIn = 1, shiverT = -1;
  let browT = -1;
  const labour = new Ease(5), headYaw = new Ease(7), headPitch = new Ease(7), eyeYaw = new Ease(38), eyePitch = new Ease(38), gaze = new Ease(16);
  const over = new Ease(SWAY.speed), round = new Ease(SWAY.speed), tilt = new Ease(3), shoulders = new Ease(4), squint = new Ease(14), up = new Ease(11), wet = new Ease(2);
  const all = [labour, headYaw, headPitch, eyeYaw, eyePitch, gaze, over, round, tilt, shoulders, squint, up, wet];
  const blink = () => {
    blinkT = 0;
    blinkLong = next() < BLINK.slow ? 1.9 : 1;
  };

  return {
    head,

    reset() {
      fresh = true;
    },

    undo() {
      if (!laid) return;
      laid = false;
      for (const t of touched) {
        t.b.quaternion.copy(t.q);
        t.b.position.copy(t.p);
      }
    },

    at(dt, beat) {
      if (root.scale.y < 0.05) return; // (not there yet: it grows as the paint, or the party, comes in)
      for (const t of touched) {
        t.q.copy(t.b.quaternion);
        t.p.copy(t.b.position);
      }
      laid = true;

      // ---- another beat, another row; put here at a stroke, everything starts over
      if (fresh || beat.key !== key) {
        key = beat.key;
        row = seedOf(`${name}|${key}`);
        lookIn = Math.min(lookIn, 0.05 + 0.5 * next());
      }
      if (fresh) {
        fresh = false;
        for (const e of all) e.set(0);
        breath = next();
        winded = 0;
        looseK = beat.loose;
        blinkT = twitchT = clackT = shiverT = browT = -1;
        blinkIn = 0.4 + 3 * next();
        [spot, lastSpot, again] = [null, -1, false];
        lookIn = 0.05 + 0.6 * next();
        [dartX, dartY, tiltTo] = [0, 0, 0];
        swayIn = among(SWAY.gap) * 0.5;
        side = next() < 0.5 ? 1 : -1;
        swayTo = side * (0.5 + 0.5 * next());
        turnTo = 2 * next() - 1;
        over.set(swayTo);
        round.set(turnTo);
        dartIn = next();
        [twitchIn, clackIn, shiverIn] = [1 + 4 * next(), 1 + 3 * next(), 0.5 + 3 * next()];
        for (const h of hangs) h.fresh = true;
      }
      looseK += (beat.loose - looseK) * (1 - Math.exp(-dt / 0.22));
      const loose = looseK, snow = beat.snow ?? 0, rain = beat.rain ?? 0;

      // ---- from one leg to the other: the hips go over the leg it stands on and tip up on that side, the shoulders the
      // other way, and it stands a little turned
      if ((swayIn -= dt) <= 0) {
        swayIn = among(SWAY.gap);
        side = -side;
        swayTo = side * (0.45 + 0.55 * next());
        turnTo = 2 * next() - 1;
      }
      const sx = over.to(swayTo, dt) * loose, st = round.to(turnTo, dt) * loose;
      if (K.stands && hips) {
        hips.position.x += sx * SWAY.over * unit;
        was.copy(hips.quaternion);
        turn.setFromAxisAngle(Z, sx * SWAY.tip * DEG).multiply(q.setFromAxisAngle(Y, st * SWAY.turn * 0.4 * DEG));
        hips.quaternion.premultiply(turn);
        keep(legs, turn, was);
      }

      // ---- the breath: the chest rises and leans back, the head and the hands staying where they are. And the shoulders' part of
      // the stance above, and the shiver in the snow
      const work = beat.work ?? 0;
      winded = clamp(winded + (work > 0.4 ? dt / BREATH.tire : -dt / BREATH.recover));
      breath += dt * (BREATH.slow * (0.9 + 0.2 * own(name)) + (BREATH.fast - BREATH.slow) * winded);
      const air = 0.5 - 0.5 * Math.cos(breath * Math.PI * 2), deep = (1 + 1.3 * winded) * (1 - 0.5 * labour.to(work, dt));
      if (K.rise) {
        chest.position.y += air * deep * BREATH.rise * K.rise * unit;
        was.copy(chest.quaternion);
        turn.setFromAxisAngle(X, -air * deep * BREATH.lean * Math.min(1, K.rise) * DEG);
        chest.quaternion.premultiply(turn);
        keep([neck], turn, was, 0.75);
        keep(arms, turn, was);
      }
      if (kind !== 'seated' && kind !== 'propped') {
        turn.setFromAxisAngle(Z, -sx * SWAY.tip * 1.35 * DEG).multiply(q.setFromAxisAngle(Y, (st * SWAY.turn + shoulders.x) * DEG));
        if ((shiverIn -= dt) <= 0 && shiverT < 0) {
          shiverT = 0;
          shiverIn = 2.6 + 3.6 * next();
        }
        if (shiverT >= 0) {
          shiverT += dt;
          const k = Math.sin(Math.min(1, shiverT / 0.9) * Math.PI) * snow * loose;
          turn.multiply(q.setFromAxisAngle(Y, k * 2.1 * DEG * Math.sin(shiverT * 58)));
          if (shiverT > 0.9) shiverT = -1;
        }
        chest.quaternion.premultiply(turn);
      }

      // ---- where it looks: at one of the beat's things for a while, then for a moment nowhere but where its clip has it. The eyes
      // go first, then the head, then the shoulders
      if ((lookIn -= dt) <= 0) {
        const n = beat.looks.length, before = spot;
        if (n && (beat.must || !spot || next() < 0.55)) {
          let i = beat.must && (lastSpot !== 0 || n < 2 || next() < 0.7) ? 0 : Math.floor(next() * n);
          if (i === lastSpot && n > 1 && !beat.must) i = (i + 1) % n;
          [spot, lastSpot] = [beat.looks[i], i];
        } else spot = null;
        lookIn = among(spot ? LOOK.hold : LOOK.rest);
        tiltTo = (2 * next() - 1) * (kind === 'bones' ? 11 : kind === 'propped' ? 1 : 4);
        if (spot && spot !== before && next() < 0.45) browT = 0;
      }
      if (spot && !beat.looks.includes(spot)) lookIn = Math.min(lookIn, 0.25);
      let yaw = 0, pitch = 0, seen = 0;
      if (spot) {
        placeOf(head, m4).decompose(v2, q, s3);
        if (eyes.length) v2.setFromMatrixPosition(eyes[0].b.matrix.compose(eyes[0].b.position, eyes[0].b.quaternion, eyes[0].b.scale)).setX(0).applyMatrix4(m4);
        if ((spot as THREE.Object3D).isObject3D) root.parent!.worldToLocal((spot as THREE.Object3D).getWorldPosition(v));
        else v.copy(spot as THREE.Vector3);
        v.sub(v2).applyQuaternion(q.invert()).normalize();
        yaw = Math.atan2(v.x, v.z) / DEG;
        pitch = Math.asin(clamp(v.y, -1, 1)) / DEG;
        seen = Math.abs(yaw) > EYES.behind ? 0 : 1;
      }
      // (measured with the shoulders already where they have got to)
      shoulders.to(seen * loose * clamp((yaw + shoulders.x) * SHOULDERS.part, -SHOULDERS.most, SHOULDERS.most), dt);
      const share = K.head * (kind === 'bones' ? loose : 0.15 + 0.85 * loose), had = headYaw.v, from = eyeYaw.x + headYaw.x;
      const hy = headYaw.to(seen * clamp(yaw * share, -K.most[0], K.most[0]), dt), hp = headPitch.to(seen * clamp(pitch * share, -K.most[1], K.most[1]), dt);
      if (Math.abs(headYaw.v) > 55 && Math.abs(had) <= 55 && blinkT < 0) blinkIn = Math.min(blinkIn, 0.02); // (a quick turn of the head)
      head.quaternion.multiply(q.setFromAxisAngle(Y, hy * DEG)).multiply(q.setFromAxisAngle(X, -hp * DEG));
      head.quaternion.multiply(q.setFromAxisAngle(Z, tilt.to(tiltTo * loose, dt) * DEG));
      // the eyes get there first, and as the head comes round after them they come back; they are never quite still
      if ((dartIn -= dt) <= 0) {
        dartIn = 0.5 + 1.7 * next();
        [dartX, dartY] = [(2 * next() - 1) * (spot ? 2.5 : 7), (2 * next() - 1) * (spot ? 1.5 : 3)];
      }
      const g = gaze.to(seen, dt);
      const ey = eyeYaw.to(seen * clamp(yaw - hy, -EYES.yaw, EYES.yaw), dt), ep = eyePitch.to(seen * clamp(pitch - hp, -EYES.pitch, EYES.pitch), dt);
      if (seen && Math.abs(yaw - from) > 30 && lookIn > 1.2 && blinkT < 0 && Math.abs(eyeYaw.v) > 250) blinkIn = Math.min(blinkIn, 0.02);
      for (const e of eyes) {
        q.copy(e.rest).multiply(q2.setFromAxisAngle(Z, ey * DEG)).multiply(q2.setFromAxisAngle(X, ep * DEG));
        e.b.quaternion.slerp(q, g).multiply(q.setFromAxisAngle(Z, dartX * DEG)).multiply(q.setFromAxisAngle(X, dartY * DEG));
      }

      // ---- the lids: a blink, the lid that goes down with the eye, and a light in its face
      if (blinkT < 0 && (blinkIn -= dt) <= 0 && lids.length) {
        const now = performance.now();
        if (now - (lastBlink.get(root.parent!) ?? -1e6) < APART) blinkIn = 0.05 + 0.15 * own(name);
        else {
          lastBlink.set(root.parent!, now);
          blink();
          again = !again && next() < BLINK.twice;
          blinkIn = again ? 0.07 : among(BLINK.gap);
        }
      }
      let shut = Math.max(0, -ep * g) / 60;
      shut = Math.max(shut, 0.62 * squint.to(clamp((beat.flare ?? 0) * 1.6), dt));
      if (blinkT >= 0) {
        blinkT += dt;
        const { down, shut: held, up: open } = BLINK, t = blinkT / blinkLong;
        shut = Math.max(shut, t < down ? smooth(t / down) : t < down + held ? 1 : 1 - smooth((t - down - held) / open));
        if (t > down + held + open) blinkT = -1;
      }
      if (shut > 0) for (const l of lids) l.b.quaternion.slerp(l.shut, shut);
      if (browT >= 0) {
        browT += dt;
        const k = Math.min(smooth(browT / 0.14), 1 - smooth((browT - 0.6) / 0.4));
        for (const b of brows) b.b.quaternion.multiply(q.slerpQuaternions(none, b.turn, k));
        if (browT > 1) browT = -1;
      }

      // ---- the jaw: a skeleton's clacks, twice or three times; anybody else's hangs a little when out of breath
      if (jaw) {
        let open = kind === 'bones' ? 0 : 7 * winded * (0.4 + 0.6 * air) * (1 - work);
        if (kind === 'bones') {
          if ((clackIn -= dt) <= 0 && clackT < 0) {
            [clackT, clacks] = [0, 2 + Math.floor(2 * next())];
            clackIn = 1.8 + 3.6 * next();
          }
          if (clackT >= 0) {
            clackT += dt;
            open = 15 * Math.abs(Math.sin((clackT / 0.17) * Math.PI)) * loose;
            if (clackT >= clacks * 0.17) [clackT, open] = [-1, 0];
          }
        }
        if (open > 0) jaw.quaternion.premultiply(q.setFromAxisAngle(X, open * DEG));
      }

      // ---- the goblin's ears: they droop in the rain, prick up at the die, and one twitches (when he starts, his clip lays them flat)
      if (ears[0] && ears[1]) {
        const lift = 17 * up.to(beat.up ?? 0, dt) - 32 * wet.to(rain, dt) * (1 - (beat.up ?? 0));
        if ((twitchIn -= dt) <= 0 && twitchT < 0) {
          [twitchT, twitchEar] = [0, next() < 0.5 ? 0 : 1];
          twitchIn = 1.8 + 4.5 * next();
        }
        if (twitchT >= 0) twitchT += dt;
        const flick = twitchT >= 0 ? Math.sin(Math.min(1, twitchT / 0.3) * Math.PI * 2) * (1 - twitchT / 0.3) : 0;
        if (twitchT > 0.3) twitchT = -1;
        ears.forEach((e, i) => {
          const s = i ? -1 : 1, f = i === twitchEar ? flick : 0;
          e!.quaternion.premultiply(q.setFromAxisAngle(Z, s * (lift + 13 * f) * DEG)).premultiply(q.setFromAxisAngle(Y, s * 15 * f * DEG));
        });
      }

      // ---- what hangs loose: its tip goes after where the bone has it, on a spring, and the bone is turned to the tip
      for (const h of hangs) {
        placeOf(h.b, m4).decompose(v2, q, s3);
        v.copy(Y).applyQuaternion(q).multiplyScalar(h.long); // (from the bone's head to its tip)
        const tip = v3.copy(v2).add(v);
        if (h.fresh || h.at.distanceTo(tip) > 4 * h.long) {
          h.at.copy(tip);
          h.v.set(0, 0, 0);
          h.fresh = false;
        }
        const n = Math.ceil(dt * 240 - 1e-6), d = n ? dt / n : 0;
        for (let i = 0; i < n; i++) {
          h.v.addScaledVector(s3.subVectors(tip, h.at), h.w * h.w * d).multiplyScalar(Math.max(0, 1 - 2 * h.damped * h.w * d));
          h.at.addScaledVector(h.v, d);
        }
        // (the turn, held to the most it may be, then put into the space of the bone it is on)
        turn.setFromUnitVectors(v.normalize(), s3.subVectors(h.at, v2).normalize());
        const angle = none.angleTo(turn);
        if (angle > h.most) {
          turn.slerpQuaternions(none, q2.copy(turn), h.most / angle);
          h.at.copy(v).applyQuaternion(turn).multiplyScalar(h.long).add(v2); // (and goes no further by itself)
          h.v.multiplyScalar(0.6);
        }
        placeOf(h.b.parent!, m4).decompose(v2, q, s3);
        h.b.quaternion.premultiply(q).premultiply(turn).premultiply(q.invert()).normalize();
      }
    },
  };
}

/** THE GOBLIN'S PASTIMES. Left standing for some seconds he yawns, scratches, warms his hands, taps his foot or sniffs the
 *  air: never the same twice running. */
const PASTIME = { first: [3.6, 6], after: [4, 8], fade: 0.35, go: 0.22 };
export interface Pastimes {
  /** `idle`: he has nothing to do; `may`: which of them suit where he is. The clip he is in, seconds into it and its weight */
  at(dt: number, idle: boolean, key: string, may: (name: string) => boolean): { name: string; t: number; w: number };
  /** put somewhere at a stroke */
  reset(): void;
}
export function createPastimes(clips: THREE.AnimationClip[]): Pastimes {
  const list = ['yawn', 'scratch', 'warm_hands', 'tap_foot', 'sniff'].flatMap((n) => clips.filter((c) => c.name === n));
  const out = { name: '', t: 0, w: 0 };
  let wait = -1, last = '', count = 0, key = '';
  return {
    reset() {
      Object.assign(out, { name: '', t: 0, w: 0 });
      [wait, last, count] = [-1, '', 0];
    },
    at(dt, idle, k, may) {
      const among = ([a, b]: number[]) => a + (b - a) * own(`${key}|${count}|wait`);
      if (k !== key) [key, count] = [k, 0];
      if (!idle) wait = -1;
      else if (wait < 0) wait = among(PASTIME.first);
      const clip = list.find((c) => c.name === out.name);
      if (clip) {
        out.t += dt;
        // (called away in the middle of one, he drops it)
        const left = clip.duration - out.t;
        out.w = idle ? Math.min(1, out.w + dt / PASTIME.fade, Math.max(0, left / PASTIME.fade)) : Math.max(0, out.w - dt / PASTIME.go);
        if (left <= 0 || out.w <= 0) Object.assign(out, { name: '', t: 0, w: 0 });
      } else if (idle && (wait -= dt) <= 0) {
        const some = list.filter((c) => c.name !== last && may(c.name));
        count++;
        wait = among(PASTIME.after);
        if (some.length) out.name = last = some[Math.floor(own(`${key}|${count}`) * some.length)].name;
        out.t = 0;
        out.w = 1e-3;
      }
      return out;
    },
  };
}
