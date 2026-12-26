import * as THREE from 'three';
import { clamp, lerp, seg, smooth } from '../stage/ease';

// THE ROPE IN HIS HAND (Beat 1, u 0.317 to 1.677). Its file has three shapes (blender/world_assets.py rope_paths): hanging over
// the edge, hauled on, made fast to the post. Between them somebody has to carry it, and that is done here: from the
// moment he reaches for it till he has let go of the knot, its line is drawn anew at each frame, from where the
// performance is and where his left hand is there, and from nothing that went before. So it is the same however the
// film came to be at that place.
//
// The line is two runs from his fist. One goes to the island's edge: taut while he hauls, along the ground behind him
// while he walks, taut again from the post; then over the lip and down. The other is what is over beyond his fist: it
// falls at his side, a short end while he walks, and is the turns round the post once he winds it. The rope is laid along
// them ring by ring at its own length, so what he takes with him comes up over the lip and what he pays out goes down.
//
// Kit space throughout (Y up, metres). Nothing is allocated once it is set up.

/** where along the beat, by his clips (blender/dock.py): he reaches for it; his left hand is shut on it; he is up and hauls */
export const REACH = 0.317;
const SHUT = 0.333, UP = 0.405;
/** he leaves off hauling; the end is paid out through his fist; he comes to the post; he winds; it is tight, his hands
 *  open; and they are off it */
const TURN = 1.342, PAID = 1.41, POST = [1.516, 1.547], WIND = [1.5455, 1.639], OPENS = 1.6652, OFF = 1.677;

const RINGS = 104, SIDES = 6;
/** which ring is in his fist: as it hangs and while he hauls, on the way to the post, and with every turn on it; and the
 *  first of the turns beyond it */
const HELD = { haul: 14.3, walk: 4, tied: 30 }, ROUND = 28;
/** his fist's place on the line while he hauls hand over hand (the line itself does not go to and fro) */
const FIST = [0.565, 0.65, 3.344];
/** from there the end goes over, round his left side, clear of his arm and his hip, and down to lie behind him: a curve's
 *  points after its first two */
const BESIDE = [[0.724, 0.769, 3.083], [0.86, 0.487, 3.021], [0.8, 0.17, 2.985], [0.914, 0.16, 2.626]];
/** the edge: where the line leaves the ground, and how wide it goes round */
const LIP = { x: 0.55, y: 0.06, z: 4.805, round: 0.18 };
/** how high its middle lies over the ground, and the way it takes to come up from there to his fist */
const LIE = 0.042, LEAST = 0.03, RISE = 1.15;
/** the most it bends from one ring to the next, but in the knot (the cosine: 27 degrees) */
const BEND = 0.891;

/** the ground it lies on, a height every STEP from (X0, Z0), learnt so many triangles a frame */
const PIECE = 400, STEP = 0.05, X0 = -2.8, Z0 = 0.2, NX = 84, NZ = 96;

export interface Rope {
  /** the rope's shape at the performance's place `p`, after he has been posed for the frame */
  hold(p: number): void;
}

/** `mesh` is the rope, `root` the island, `him` and `hand` the goblin and the grip of his left hand; `hauled` is how far the
 *  file has the rope out of its hang where he reaches for it */
export function createRope(mesh: THREE.Mesh, root: THREE.Object3D, him: THREE.Object3D, hand: THREE.Object3D, hauled: number): Rope {
  const position = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
  const out = position.array as Float32Array, count = position.count;
  let ready = false, known = false, read = 0, mine = false;

  // ---- what the file has: each vertex's ring and its place in the ring's own frame, the three lines and their lengths
  const file = new Float32Array(count * 3);
  let toHaul: ArrayLike<number>, toTied: ArrayLike<number>, haulAt = 0, tiedAt = 0;
  const ring = new Uint8Array(count), inRing = new Float32Array(count * 3);
  const line = () => new Float32Array(RINGS * 3);
  const start = line(), haul = line(), tied = line();
  const startLong = new Float32Array(RINGS), haulLong = new Float32Array(RINGS), tiedLong = new Float32Array(RINGS), long = new Float32Array(RINGS);
  const ground = new Float32Array(NX * NZ), bare = new Float32Array(NX * NZ), lands: THREE.BufferGeometry[] = [];

  // ---- the line being made: its rings, their frames, and the two runs from his fist
  const at = line(), side = line(), up = line(), along = line();
  const MOST = 128;
  const run = new Float32Array(MOST * 3), tail = new Float32Array(MOST * 3), other = new Float32Array(MOST * 3);
  const runsOf = [run, tail];
  let runs = 0, tails = 0, others = 0;
  const fist = new THREE.Vector3(), back = new THREE.Matrix4();

  const lengths = (l: Float32Array, to: Float32Array) => {
    for (let i = 0; i < RINGS - 1; i++) to[i] = Math.hypot(l[i * 3 + 3] - l[i * 3], l[i * 3 + 4] - l[i * 3 + 1], l[i * 3 + 5] - l[i * 3 + 2]);
  };

  /** every ring's frame, carried along the line as the file's was (blender/kit_v2.py tube) */
  const frames = (l: Float32Array) => {
    let ux = 0, uy = 1, uz = 0;
    for (let i = 0; i < RINGS; i++) {
      const a = Math.max(i - 1, 0) * 3, b = Math.min(i + 1, RINGS - 1) * 3, o = i * 3;
      let dx = l[b] - l[a], dy = l[b + 1] - l[a + 1], dz = l[b + 2] - l[a + 2];
      let n = 1 / (Math.hypot(dx, dy, dz) || 1);
      dx *= n; dy *= n; dz *= n;
      let sx = dy * uz - dz * uy, sy = dz * ux - dx * uz, sz = dx * uy - dy * ux;
      n = 1 / (Math.hypot(sx, sy, sz) || 1);
      sx *= n; sy *= n; sz *= n;
      ux = sy * dz - sz * dy; uy = sz * dx - sx * dz; uz = sx * dy - sy * dx;
      along[o] = dx; along[o + 1] = dy; along[o + 2] = dz;
      side[o] = sx; side[o + 1] = sy; side[o + 2] = sz;
      up[o] = ux; up[o + 1] = uy; up[o + 2] = uz;
    }
  };

  /** done once, in the film's first frame, and the ground in the frames after it (survey): he is two seconds on his way to the edge */
  const learn = () => {
    ready = true;
    file.set(out);
    const names = mesh.morphTargetDictionary!, morphs = mesh.geometry.morphAttributes.position!;
    [haulAt, tiedAt] = [names.haul, names.tied];
    [toHaul, toTied] = [morphs[haulAt].array, morphs[tiedAt].array];
    // the facets' corners that are one point, and which points are joined
    const point = new Uint16Array(count), found = new Map<number, number>(), first: number[] = [];
    for (let i = 0; i < count; i++) {
      const key = file[i * 3] * 7919 + file[i * 3 + 1] * 104729 + file[i * 3 + 2] * 1299709;
      let k = found.get(key);
      if (k === undefined) {
        found.set(key, (k = first.length));
        first.push(i);
      }
      point[i] = k;
    }
    const joined: number[][] = first.map(() => []);
    const index = mesh.geometry.index!;
    for (let i = 0; i < index.count; i += 3)
      for (let k = 0; k < 3; k++) {
        const a = point[index.getX(i + k)], b = point[index.getX(i + ((k + 1) % 3))];
        joined[a].push(b);
        joined[b].push(a);
      }
    // the last ring is the six lowest while it is hauled on; each ring is joined to the next and to no other. (The yarns
    // of its frayed end are joined to nothing, and go with the first)
    const low = (k: number) => file[first[k] * 3 + 1] + toHaul[first[k] * 3 + 1];
    let these = first.map((_, k) => k).sort((a, b) => low(a) - low(b)).slice(0, SIDES);
    const of = new Int16Array(first.length).fill(-1);
    for (let r = RINGS - 1; r >= 0; r--) {
      const next: number[] = [];
      for (const k of these) of[k] = r;
      for (const k of these) for (const n of joined[k]) if (of[n] < 0 && !next.includes(n)) next.push(n);
      for (const k of these) {
        const i = first[k] * 3, o = r * 3;
        for (let c = 0; c < 3; c++) {
          start[o + c] += (file[i + c] + hauled * toHaul[i + c]) / SIDES;
          haul[o + c] += (file[i + c] + toHaul[i + c]) / SIDES;
          tied[o + c] += (file[i + c] + toTied[i + c]) / SIDES;
        }
      }
      these = next;
    }
    lengths(start, startLong);
    lengths(haul, haulLong);
    lengths(tied, tiedLong);
    bare.fill(-1);
    root.traverse((o) => {
      const { isMesh, geometry, material } = o as THREE.Mesh;
      if (isMesh && (material as THREE.Material).userData.ground && geometry.getAttribute('anchor') && !geometry.index) lands.push(geometry);
    });
    frames(tied);
    for (let i = 0; i < count; i++) {
      const r = (ring[i] = Math.max(0, of[point[i]])), o = r * 3, j = i * 3;
      const x = file[j] + toTied[j] - tied[o], y = file[j + 1] + toTied[j + 1] - tied[o + 1], z = file[j + 2] + toTied[j + 2] - tied[o + 2];
      inRing[j] = x * side[o] + y * side[o + 1] + z * side[o + 2];
      inRing[j + 1] = x * up[o] + y * up[o + 1] + z * up[o + 2];
      inRing[j + 2] = x * along[o] + y * along[o + 1] + z * along[o + 2];
    }
  };

  /** the ground's height at each of the grid's places, off the island's own triangles (merged in kit.ts: its material is marked,
   *  and it has 0 in its anchor's w), `most` of them at a time */
  const survey = (most: number) => {
    let before = 0;
    for (const g of lands) {
      const P = g.getAttribute('position').array, A = g.getAttribute('anchor').array, all = P.length / 9;
      const from = clamp(read - before, 0, all), to = clamp(read + most - before, 0, all);
      before += all;
      for (let t = from; t < to; t++) {
        const i = t * 9;
        if (A[t * 12 + 3] !== 0) continue;
        const ax = P[i], az = P[i + 2], bx = P[i + 3], bz = P[i + 5], cx = P[i + 6], cz = P[i + 8];
        const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
        if (Math.abs(d) < 1e-9) continue;
        const i0 = Math.max(0, Math.ceil((Math.min(ax, bx, cx) - X0) / STEP)), i1 = Math.min(NX - 1, Math.floor((Math.max(ax, bx, cx) - X0) / STEP));
        const j0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - Z0) / STEP)), j1 = Math.min(NZ - 1, Math.floor((Math.max(az, bz, cz) - Z0) / STEP));
        for (let j = j0; j <= j1; j++)
          for (let k = i0; k <= i1; k++) {
            const x = X0 + k * STEP - cx, z = Z0 + j * STEP - cz;
            const u = ((bz - cz) * x + (cx - bx) * z) / d, v = ((cz - az) * x + (ax - cx) * z) / d;
            if (u < -1e-6 || v < -1e-6 || u + v > 1 + 1e-6) continue;
            const y = u * P[i + 1] + v * P[i + 4] + (1 - u - v) * P[i + 7];
            if (y > bare[j * NX + k]) bare[j * NX + k] = y;
          }
      }
    }
    read += most;
    if (read < before) return;
    known = true;
    // beside a tile that stands higher it lies up against its edge
    for (let i = 0; i < ground.length; i++) ground[i] = Math.max(bare[i], Math.max(bare[i - 1] ?? -1, bare[i + 1] ?? -1, bare[i - NX] ?? -1, bare[i + NX] ?? -1) - 0.015);
  };
  const turf = (x: number, z: number) => {
    const fx = clamp((x - X0) / STEP, 0, NX - 1.001), fz = clamp((z - Z0) / STEP, 0, NZ - 1.001);
    const i = Math.floor(fx), j = Math.floor(fz), kx = fx - i, kz = fz - j, o = j * NX + i;
    return lerp(lerp(ground[o], ground[o + 1], kx), lerp(ground[o + NX], ground[o + NX + 1], kx), kz);
  };

  /** lay the rope from his fist (both runs begin there) with ring `held` in it, each ring its own length from the last */
  const lay = (held: number) => {
    // where the line turns sharply in his fist the two rings either side of it stand off a little, not to crowd each other;
    // and what goes from the one to the other cuts the corner, so the corner is put out by most of that
    const i = Math.min(Math.floor(held), RINGS - 2), f = held - i, l = long[i], o = i * 3;
    const x = run[0], y = run[1], z = run[2];
    let off = l;
    for (let pass = 0; pass < 14; pass++) {
      const all = pass === 13 ? RINGS : 1;
      walk(run, runs, held, 1, (1 - f) * off, all);
      walk(tail, tails, held, -1, f * off, all);
      let apart = 0;
      for (let c = 0; c < 3; c++) apart += (at[o + 3 + c] - at[o + c]) ** 2;
      if (pass < 13) for (let c = 0; c < 3; c++) run[c] = tail[c] = (c ? (c > 1 ? z : y) : x) + (run[c] - lerp(at[o + c], at[o + 3 + c], f)) * 0.7;
      off = Math.min(3.5 * l, off * Math.max(1, (0.93 * l) / Math.sqrt(apart || 1)));
    }
  };
  /** its sharpest bends let out, a ring at a time, from ring `from` as far down as it is not hanging straight; then laid again */
  const soften = (from: number, held: number, hx: number, hy: number, hz: number) => {
    for (let pass = 0; pass < 16; pass++)
      for (let o = from * 3; o < RINGS * 3 - 3 && at[o + 1] > -0.6; o += 3) {
        const ax = at[o] - at[o - 3], ay = at[o + 1] - at[o - 2], az = at[o + 2] - at[o - 1];
        const bx = at[o + 3] - at[o], by = at[o + 4] - at[o + 1], bz = at[o + 5] - at[o + 2];
        const straight = (ax * bx + ay * by + az * bz) / (Math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz)) || 1);
        if (straight >= BEND) continue;
        const k = Math.min(0.5, (BEND - straight) * 4);
        at[o] += ((bx - ax) / 2) * k;
        at[o + 1] += ((by - ay) / 2) * k;
        at[o + 2] += ((bz - az) / 2) * k;
      }
    onGround(at, RINGS);
    again(held);
    // (at the post the line's corner is in his fist, and stays there)
    if (from > 1) for (const r of runsOf) put(r, 0, hx, hy, hz);
    lay(held);
  };
  /** `all` rings along a run, one `way` or the other from the one in his fist, the first of them `first` from it */
  const walk = (r: Float32Array, n: number, held: number, way: 1 | -1, first: number, all: number) => {
    let x = r[0], y = r[1], z = r[2], k = 0;
    let i = way > 0 ? Math.ceil(held) : Math.floor(held);
    if (way > 0 && i === held) i++; // (the ring in his fist is the other run's)
    for (; i >= 0 && i < RINGS && all > 0; i += way, all--) {
      const l = first >= 0 ? first : long[way > 0 ? i - 1 : i];
      first = -1;
      if (l > 1e-6) {
        while (k < n - 2 && Math.hypot(r[k * 3 + 3] - x, r[k * 3 + 4] - y, r[k * 3 + 5] - z) < l) k++;
        // where the stretch from k to k + 1 is `l` from the last ring (past the run's end it goes straight on)
        const o = k * 3, px = r[o] - x, py = r[o + 1] - y, pz = r[o + 2] - z;
        const dx = r[o + 3] - r[o], dy = r[o + 4] - r[o + 1], dz = r[o + 5] - r[o + 2];
        const a = dx * dx + dy * dy + dz * dz || 1e-12, b = px * dx + py * dy + pz * dz, c = px * px + py * py + pz * pz - l * l;
        const t = (-b + Math.sqrt(Math.max(0, b * b - a * c))) / a;
        x = r[o] + dx * t;
        y = r[o + 1] + dy * t;
        z = r[o + 2] + dz * t;
      }
      at[i * 3] = x;
      at[i * 3 + 1] = y;
      at[i * 3 + 2] = z;
    }
  };
  /** and none of it under the ground */
  const onGround = (l: Float32Array, n: number) => {
    for (let i = 0; i < n * 3; i += 3) if (l[i + 2] < LIP.z - 0.03) l[i + 1] = Math.max(l[i + 1], turf(l[i], l[i + 2]) + LEAST);
  };
  /** a ring's place, out of the ground and out of the round of the edge, `r` wide */
  const overEdge = (o: number, r: number) => {
    if (at[o + 2] < LIP.z - 0.03) at[o + 1] = Math.max(at[o + 1], turf(at[o], at[o + 2]) + LEAST);
    const y = at[o + 1] - (LIP.y - 0.02 - r), z = at[o + 2] - (LIP.z - 0.02), d = Math.hypot(y, z);
    if (z < 0 || y < 0 || d >= r || d < 1e-6) return;
    at[o + 1] += y * (r / d - 1);
    at[o + 2] += z * (r / d - 1);
  };
  /** the rings as they are, drawn `k` of the way to another line's, and laid again to their own length from ring `held` */
  const toward = (l: Float32Array, k: number, held: number, ease = 0, edge = 0) => {
    for (let i = 0; i < at.length; i++) at[i] += (l[i] - at[i]) * k;
    onGround(at, RINGS);
    // (between two lines that go over the edge at different places it would be bent there: it is eased, and kept off the ground)
    for (let pass = 0; pass < 16 && ease > 0; pass++)
      for (let j = Math.floor(held) + 8; j < RINGS - 1; j++) {
        const o = j * 3;
        for (let c = o; c < o + 3; c++) at[c] += ((at[c - 3] + at[c + 3]) / 2 - at[c]) * ease;
        overEdge(o, edge);
      }
    again(held);
    lay(held);
  };
  /** the two runs, from the rings as they are */
  const again = (held: number) => {
    const i = Math.floor(held), f = held - i;
    for (let c = 0; c < 3; c++) run[c] = tail[c] = lerp(at[i * 3 + c], at[i * 3 + 3 + c], f);
    runs = tails = 1;
    for (let j = i + 1; j < RINGS; j++, runs++) for (let c = 0; c < 3; c++) run[runs * 3 + c] = at[j * 3 + c];
    for (let j = i; j >= 0; j--, tails++) for (let c = 0; c < 3; c++) tail[tails * 3 + c] = at[j * 3 + c];
  };

  /** the run from his fist to the edge and down. `taut`: from the ground (0) to a straight line (1); `wound`:
   *  how far he has come to the post */
  const toEdge = (hx: number, hy: number, hz: number, yaw: number, taut: number, wound: number) => {
    const ex = LIP.x - hx, ez = LIP.z - hz, far = Math.hypot(ex, ez), tx = ex / far, tz = ez / far;
    // he faces (sin, cos): it leaves his fist straight behind him, once he has turned from the edge
    const fx = Math.sin(yaw), fz = Math.cos(yaw), turned = smooth(clamp(-(fx * tx + fz * tz) * 1.4)) * (1 - wound);
    const lx = fz, lz = -fx; // his left
    let ox = lerp(tx, -fx, turned), oz = lerp(tz, -fz, turned);
    // and at the post it goes round his left side
    ox += 1.8 * wound * lx; oz += 1.8 * wound * lz;
    const n = Math.hypot(ox, oz), reach = lerp(0.3 * far, 0.9, wound);
    const ax = hx + (ox / n) * reach, az = hz + (oz / n) * reach;
    const bx = LIP.x - tx * 0.15 * far, bz = LIP.z - lerp(tz, 1, 0.4) * 0.3 * far;
    const M = 48;
    let gone = 0, px = hx, pz = hz;
    const lift = hy - turf(hx, hz) - LIE, rise = Math.min(RISE, far * 0.8);
    runs = 0;
    for (let i = 0; i <= M; i++) {
      const t = i / M, s = 1 - t, a = s * s * s, b = 3 * s * s * t, c = 3 * s * t * t, d = t * t * t;
      const x = a * hx + b * ax + c * bx + d * LIP.x, z = a * hz + b * az + c * bz + d * LIP.z;
      gone += Math.hypot(x - px, z - pz);
      px = x; pz = z;
      const low = lerp(turf(x, z) + LIE, LIP.y, smooth(seg(z, LIP.z - 0.35, LIP.z)));
      const lying = low + lift * (1 - clamp(gone / rise)) ** 2, straight = lerp(hy, LIP.y, clamp(gone / (far * 1.02)));
      put(run, runs++, x, i ? Math.max(low, lerp(lying, straight, taut)) : hy, z);
    }
    for (let i = 1; i <= 8; i++) {
      const a = (i / 8) * (Math.PI / 2);
      put(run, runs++, LIP.x, LIP.y - LIP.round * (1 - Math.cos(a)), LIP.z + LIP.round * Math.sin(a));
    }
    put(run, runs++, LIP.x, LIP.y - 12, LIP.z + LIP.round);
  };
  const put = (r: Float32Array, i: number, x: number, y: number, z: number) => {
    r[i * 3] = x;
    r[i * 3 + 1] = y;
    r[i * 3 + 2] = z;
  };

  /** the end beyond his fist while he hauls: over, round his left side and down to lie behind him */
  const atHisSide = (hx: number, hy: number, hz: number) => {
    const dx = hx - run[9], dy = hy - run[10], dz = hz - run[11], n = 0.08 / (Math.hypot(dx, dy, dz) || 1);
    // (while he is down at it, it is as low as his fist is)
    const high = clamp((hy - 0.12) / (FIST[1] - 0.12), 0, 1.1);
    const [b, c, d, f] = BESIDE;
    tails = 0;
    for (let i = 0; i <= 24; i++) {
      const t = i / 24, e = 1 - t;
      const k0 = e ** 5, k1 = 5 * e ** 4 * t, k2 = 10 * e ** 3 * t * t, k3 = 10 * e * e * t ** 3, k4 = 5 * e * t ** 4, k5 = t ** 5;
      const x = k0 * hx + k1 * (hx + dx * n) + k2 * b[0] + k3 * c[0] + k4 * d[0] + k5 * f[0] + 0.3 * (1 - high) * (k2 + k3 + k4); // (and wider of his knee)
      const z = k0 * hz + k1 * (hz + dz * n) + k2 * b[2] + k3 * c[2] + k4 * d[2] + k5 * f[2];
      const y = k0 * hy + k1 * (hy + dy * n) + 0.12 * (k2 + k3 + k4 + k5) + high * (k2 * (b[1] - 0.12) + k3 * (c[1] - 0.12) + k4 * (d[1] - 0.12) + k5 * (f[1] - 0.12));
      put(tail, tails++, x, i ? Math.max(y, turf(x, z) + LIE) : y, z);
    }
    put(tail, tails++, 0.96, turf(0.96, 2.35) + LIE, 2.35);
  };
  /** while he walks: a short end that stands out of his fist and droops */
  const short = (hx: number, hy: number, hz: number) => {
    const dx = hx - run[9], dy = hy - run[10], dz = hz - run[11], n = Math.hypot(dx, dz) || 1, slope = dy / n;
    others = 0;
    for (let i = 0; i <= 16; i++) {
      const s = i * 0.03;
      const x = hx + (dx / n) * s, z = hz + (dz / n) * s;
      put(other, others++, x, Math.max(hy + slope * s - 1.9 * s * s, turf(x, z) + LIE), z);
    }
  };
  /** at the post: round it, up the turns the file has, from the one next his fist */
  const turns = (hx: number, hy: number, hz: number) => {
    others = 0;
    put(other, others++, hx, hy, hz);
    for (let i = ROUND; i >= 0; i--) put(other, others++, tied[i * 3], tied[i * 3 + 1], tied[i * 3 + 2]);
  };
  const gap = (r: Float32Array, i: number) => Math.hypot(r[i * 3 + 3] - r[i * 3], r[i * 3 + 4] - r[i * 3 + 1], r[i * 3 + 5] - r[i * 3 + 2]);
  const mixed = new Float32Array(25 * 3);
  /** the end beyond his fist, `k` of the way from what it is to `other`, step for step along both */
  const mixTail = (k: number) => {
    if (k <= 0) return;
    if (k >= 1) {
      tail.set(other);
      tails = others;
      return;
    }
    const n = 24, step = 0.06;
    let i = 0, j = 0, gi = 0, gj = 0;
    for (let m = 0; m <= n; m++) {
      const s = m * step;
      let li = 0, lj = 0;
      while (i < tails - 2 && gi + (li = gap(tail, i)) < s) { gi += li; i++; }
      while (j < others - 2 && gj + (lj = gap(other, j)) < s) { gj += lj; j++; }
      const fi = (s - gi) / (gap(tail, i) || 1), fj = (s - gj) / (gap(other, j) || 1);
      for (let c = 0; c < 3; c++)
        mixed[m * 3 + c] = lerp(lerp(tail[i * 3 + c], tail[i * 3 + 3 + c], fi), lerp(other[j * 3 + c], other[j * 3 + 3 + c], fj), k);
    }
    tail.set(mixed);
    tails = n + 1;
  };
  const shape = (p: number) => {
    // his fist, or its place on the line while his hands go to and fro on it
    const own = Math.max(1 - smooth(seg(p, UP - 0.01, UP + 0.02)), smooth(seg(p, TURN - 0.008, TURN)));
    const hx = lerp(FIST[0], fist.x, own), hy = lerp(FIST[1], fist.y, own), hz = lerp(FIST[2], fist.z, own);
    const wind = smooth(seg(p, WIND[0], WIND[1])), come = smooth(seg(p, POST[0], POST[1]));
    const paid = smooth(seg(p, TURN, PAID));
    const held = lerp(lerp(HELD.haul, HELD.walk, paid), HELD.tied, wind);
    const taut = Math.max(1 - smooth(seg(p, TURN, TURN + 0.04)), wind);
    toEdge(hx, hy, hz, him.rotation.y, taut, come);
    atHisSide(hx, hy, hz);
    if (paid > 0) {
      short(hx, hy, hz);
      mixTail(smooth(seg(p, TURN, TURN + 0.05)));
    }
    if (come > 0) {
      turns(hx, hy, hz);
      mixTail(come);
    }
    const taken = smooth(seg(p, REACH, UP));
    for (let i = 0; i < RINGS; i++) long[i] = p < TURN ? lerp(startLong[i], haulLong[i], taken) : lerp(haulLong[i], tiedLong[i], smooth(seg(p, TURN, WIND[1])));
    onGround(tail, tails);
    lay(held);
    if (p < UP) {
      // out of its hang and into his hands: the piece he takes hold of comes to his fist as it shuts, the rest after it
      const ease = Math.min(0.5, 6 * taken * (1 - taken)), edge = (LIP.round - 0.01) * Math.sqrt(taken);
      toward(start, 1 - taken, held, ease, edge);
      const i = Math.floor(held), f = held - i, k = smooth(seg(p, REACH, SHUT));
      const x = (hx - lerp(at[i * 3], at[i * 3 + 3], f)) * k, y = (hy - lerp(at[i * 3 + 1], at[i * 3 + 4], f)) * k, z = (hz - lerp(at[i * 3 + 2], at[i * 3 + 5], f)) * k;
      for (let j = 0; j < RINGS; j++) {
        const w = clamp(1 - Math.abs(j - held) / 13), s = w * w * (3 - 2 * w), o = j * 3;
        at[o] += x * s;
        at[o + 1] += y * s;
        at[o + 2] += z * s;
      }
      toward(at, 0, held, ease, edge);
    }
    if (p < OPENS) soften(come > 0 ? Math.ceil(held) + 2 : 1, held, hx, hy, hz);
    if (p > OPENS) toward(tied, smooth(seg(p, OPENS, OFF)), held);
  };

  return {
    hold(p) {
      if (p <= 0 && !mine) return;
      if (!ready) learn();
      else if (!known) survey(PIECE);
      if (p <= REACH || p >= OFF) {
        if (mine) {
          out.set(file);
          position.needsUpdate = true;
          mine = false;
        }
        return;
      }
      mine = true;
      if (!known) survey(Infinity);
      hand.updateWorldMatrix(true, false);
      mesh.updateWorldMatrix(true, false);
      fist.setFromMatrixPosition(hand.matrixWorld).applyMatrix4(back.copy(mesh.matrixWorld).invert());
      fist.y = Math.max(fist.y, turf(fist.x, fist.z) + LEAST); // (he takes it up off the turf with his knuckles in it)
      shape(p);
      frames(at);
      // the file's shapes keep their weights (the quiver goes by them: camp.ts), so what they add is taken off here
      const h = mesh.morphTargetInfluences![haulAt], t = mesh.morphTargetInfluences![tiedAt];
      for (let i = 0, j = 0; i < count; i++, j += 3) {
        const o = ring[i] * 3, a = inRing[j], b = inRing[j + 1], c = inRing[j + 2];
        out[j] = at[o] + a * side[o] + b * up[o] + c * along[o] - h * toHaul[j] - t * toTied[j];
        out[j + 1] = at[o + 1] + a * side[o + 1] + b * up[o + 1] + c * along[o + 1] - h * toHaul[j + 1] - t * toTied[j + 1];
        out[j + 2] = at[o + 2] + a * side[o + 2] + b * up[o + 2] + c * along[o + 2] - h * toHaul[j + 2] - t * toTied[j + 2];
      }
      position.needsUpdate = true;
    },
  };
}
