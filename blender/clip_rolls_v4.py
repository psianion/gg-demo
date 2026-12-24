"""Takes the jumps out of a limb: a bone's roll about its own length, which moves no joint, is eased so that no bone
turns more than the limit between two frames. Shoulders, elbows, wrists (hips, knees, ankles) stay where they were at
every frame, and so does the turn of the hand or foot; only how the skin of the limb is wound between them changes.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clip_core_v4 as c4

V, held = Vector, c4.held
CHAINS = [(f"upperarm.{s}", f"lowerarm.{s}", f"wrist.{s}") for s in "lr"] + [(f"upperleg.{s}", f"lowerleg.{s}", f"foot.{s}") for s in "lr"]


def about_length(m, ref):
    x = ref.inverted() @ m
    return math.atan2(x[0][2], x[0][0])


def step(qs):
    q = np.array([tuple(x) for x in qs])
    return 2 * np.degrees(np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))


def ease_chain(R, poses, chain, loop, limit=30.0, free=False):
    """New basis turns {bone: [quaternion]} for one limb, or None where its rolls are not what is fast.
    free: the hand holds nothing and turns with the forearm."""
    top, mid, end = chain
    old = {b: [R.basis(p, b).to_quaternion() for p in poses] for b in chain}
    before = max(step(q).max() for q in old.values())
    if before <= limit - 0.5:
        return None
    n = len(poses) - 1
    raw = {}
    for b in (top, mid):                                     # its roll against a frame carried along with no roll at all
        ref = was = None
        a, refs = [], []
        for p in poses:
            m = p[b].to_3x3().normalized()
            way = (m @ V((0, 1, 0))).normalized()
            ref = m.copy() if ref is None else was.rotation_difference(way).to_matrix() @ ref
            was = way
            a.append(about_length(m, ref))
            refs.append(ref.copy())
        raw[b] = (np.unwrap(a), refs)
    best = (before, old, None)
    for u in (4, 8, 13, 18, 24):
        for w in (4, 8, 13, 18, 24):
            world = {}
            for b, most in ((top, u), (mid, w)):
                a, refs = raw[b]
                x = held(a, math.radians(most), loop)
                world[b] = [r @ Matrix.Rotation(t, 3, "Y") for r, t in zip(refs, x)]
            got = {b: [] for b in chain}
            for f, p in enumerate(poses):
                T, M = world[top][f], world[mid][f]
                up = (p[R.up[top]] @ R.rel[top]).to_3x3().normalized()
                got[top].append((up.inverted() @ T).to_quaternion())
                got[mid].append(((T @ R.rel[mid].to_3x3()).inverted() @ M).to_quaternion())
                got[end].append(old[end][f] if free else ((M @ R.rel[end].to_3x3()).inverted() @ p[end].to_3x3().normalized()).to_quaternion())
            most = max(step(q).max() for q in got.values())
            if most < best[0] - 0.3:
                best = (most, got, (u, w))
    return None if best[2] is None else (before, best[0], best[1])


def ease_quats(qs, limit, loop=False, rounds=60, pin=()):
    """A run of turns with its fastest moments spread over the frames round them. The first and last stay, and the frames of `pin`."""
    q = np.array([tuple(x) for x in qs])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] *= -1
    n = len(q) - 1
    for _ in range(rounds):
        d = 2 * np.degrees(np.arccos(np.clip((q[1:] * q[:-1]).sum(1), -1, 1)))
        if d.max() <= limit:
            break
        w = np.zeros(n + 1)
        for i in np.where(d > limit * 0.97)[0]:
            for j in range(-2, 4):
                k = i + j
                k = k % n if loop else k
                if 0 <= k <= n:
                    w[k] = max(w[k], 0.5 if j in (-1, 0, 1, 2) else 0.25)
        if not loop:
            w[0] = w[n] = 0
        w[np.array(list(pin), int)] = 0
        prev = np.vstack([q[n - 1:n] if loop else q[:1], q[:-1]])
        nxt = np.vstack([q[1:], q[1:2] if loop else q[-1:]])
        if loop:                                             # signs across the seam
            prev[0] *= np.sign(prev[0] @ q[0]) or 1
            nxt[-1] *= np.sign(nxt[-1] @ q[-1]) or 1
        q = q * (1 - w[:, None]) + (prev + nxt) / 2 * w[:, None]
        if loop:
            q[n] = q[0] * (np.sign(q[0] @ q[n]) or 1)
        q /= np.linalg.norm(q, axis=1, keepdims=True)
    return [Quaternion(x) for x in q]


# ---------------------------------------------------------------- a limb solved again on the same joints
def turn_of(q):
    """A joint's roll about its bone's length, -180 to 180."""
    return (math.degrees(2 * math.atan2(q.y, q.w)) + 180) % 360 - 180


def rolls_of(qs):
    return np.array([turn_of(q) for q in qs])


def mats(ms):
    return np.array([[list(r) for r in m] for m in ms])


def quats(M):
    """Turn matrices (..., 3, 3) as quaternions, w first."""
    m = M.reshape(-1, 3, 3)
    w = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2])) / 2
    x = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2
    z = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2
    q = np.stack([w, x, y, z], 1)
    k = q.argmax(1)
    s = lambda a: np.where(a < 0, -1.0, 1.0)                                                   # noqa: E731
    a, b, c = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]
    d, e, g = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    one = np.ones(len(m))
    sign = np.select([(k == i)[:, None] for i in range(4)], [np.stack([one, s(a), s(b), s(c)], 1), np.stack([s(a), one, s(d), s(e)], 1), np.stack([s(b), s(d), one, s(g)], 1), np.stack([s(c), s(e), s(g), one], 1)])
    q = q * sign
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).reshape(M.shape[:-2] + (4,))


def round_y(a):
    a = np.asarray(a, float)
    c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([c, o, s], -1), np.stack([o, i, o], -1), np.stack([-s, o, c], -1)], -2)


def one_side(S, E, W):
    """Elbows that stay on one side: the same shoulders and wrists, the swing of the elbow round the line between them chosen
    for the whole clip at once, as near as may be to where it was."""
    n = len(S)
    grid = np.radians(np.arange(-180, 180, 6.0))
    P = []
    for s, e, w in zip(S, E, W):
        u = (w - s) / (np.linalg.norm(w - s) + 1e-9)
        m = s + u * ((e - s) @ u)
        r = e - m
        P.append(m + r * np.cos(grid)[:, None] + np.cross(u, r) * np.sin(grid)[:, None])
    arm = np.linalg.norm(E[0] - S[0])
    far = np.minimum((np.abs(np.degrees(grid)) / 40) ** 2, 9.0) * 0.25
    best, back = far.copy(), []
    for f in range(1, n):
        d = np.linalg.norm(P[f - 1][:, None] - S[f - 1] - (P[f][None] - S[f]), axis=2) / arm
        t = best[:, None] + (d / 0.35) ** 2 + 12 * np.maximum(0, d - 0.55)
        back.append(t.argmin(0))
        best = t.min(0) + far
    run = [int(best.argmin())]
    for b in reversed(back):
        run.append(int(b[run[-1]]))
    run.reverse()
    a = np.unwrap(grid[run])
    k = np.array([1, 2, 1]) / 4
    a = np.concatenate([a[:1], np.convolve(a, k, "valid"), a[-1:]])
    out = []
    for f, (s, e, w) in enumerate(zip(S, E, W)):
        u = (w - s) / (np.linalg.norm(w - s) + 1e-9)
        m = s + u * ((e - s) @ u)
        r = e - m
        out.append(m + r * math.cos(a[f]) + np.cross(u, r) * math.sin(a[f]))
    return np.array(out), np.degrees(a)


def pointed(M, way):
    """Turn matrices swung, the shortest way, until their second axis lies along `way`."""
    out = []
    for m, w in zip(M, way):
        m = Matrix(m.tolist())
        out.append(m.col[1].rotation_difference(V(w)).to_matrix() @ m)
    return mats(out)


def solve(R, poses, chain, loop=False, lo=-180.0, hi=180.0, most=88.0, rides=False, side=False, soft=0.8, shoulder=15.0, ends=None):
    """One limb solved again. Its end joint (wrist, ankle) stays where it is at every frame, and so does the middle one unless
    `side`; the hand's turn stays too unless it `rides` on the forearm. What is chosen, for the whole clip at once, is how
    the limb's roll is shared between shoulder, elbow and wrist: the elbow's kept inside `most` and inside lo to hi, no joint fast.
    Returns {bone: quaternions}, the fastest step, the elbow's rolls, the wrist's rolls, how far the elbow swung."""
    top, mid, end = chain
    n = len(poses)
    up = mats([(p[R.up[top]] @ R.rel[top]).to_3x3().normalized() for p in poses])
    T0, M0, H = (mats([p[b].to_3x3().normalized() for p in poses]) for b in chain)
    b_end = np.einsum("fji,fjk->fik", np.einsum("fij,jk->fik", M0, mats([R.rel[end].to_3x3().normalized()])[0]), H)
    swung = np.zeros(n)
    if side:
        S, E, W = (np.array([tuple(p[b].translation) for p in poses]) for b in chain)
        E, swung = one_side(S, E, W)
        nrm = lambda x: x / np.linalg.norm(x, axis=1, keepdims=True)                           # noqa: E731
        T0, M0 = pointed(up, nrm(E - S)), pointed(M0, nrm(W - E))
    # rolls are counted from frames carried along the bones with no roll of their own: an even roll there is an even roll here
    ref_t, ref_m = [T0[0]], [M0[0]]
    for f in range(1, n):
        ref_t.append(pointed(ref_t[-1][None], T0[f, :, 1][None])[0])
        ref_m.append(pointed(ref_m[-1][None], M0[f, :, 1][None])[0])
    ref_t, ref_m = np.array(ref_t), np.array(ref_m)
    rm, re = mats([R.rel[mid].to_3x3().normalized()])[0], mats([R.rel[end].to_3x3().normalized()])[0]
    was_t = np.array([math.atan2(*(lambda x: (x[0, 2], x[0, 0]))(a.T @ b)) for a, b in zip(ref_t, T0)])
    was_m = np.array([math.atan2(*(lambda x: (x[0, 2], x[0, 0]))(a.T @ b)) for a, b in zip(ref_m, M0)])
    if ends:                                                 # the first and last frame: as the limb is in these poses, roll and all
        was_t, was_m = was_t.copy(), was_m.copy()
        for f, p in ((0, ends[0]), (n - 1, ends[1])):
            for b, ref, to in ((top, ref_t, was_t), (mid, ref_m, was_m)):
                m = np.array([list(x) for x in p[b].to_3x3().normalized()])
                x = ref[f].T @ m
                to[f] = math.atan2(x[0, 2], x[0, 0])
    grid = np.radians(np.arange(-180, 180, 12.0))
    A, B = [x.ravel() for x in np.meshgrid(grid, grid, indexing="ij")]
    RA, RB = round_y(A), round_y(B)

    def local(f, RA, RB):
        T, M = ref_t[f] @ RA, ref_m[f] @ RB
        q1 = quats(np.einsum("ji,njk->nik", up[f], T))
        q2 = quats(np.einsum("nji,njk->nik", T @ rm, M))
        q3 = np.broadcast_to(quats(b_end[f][None]), q1.shape) if rides else quats(np.einsum("nji,jk->nik", M @ re, H[f]))
        return np.stack([q1, q2, q3], 1)
    ang = lambda q: (np.degrees(2 * np.arctan2(q[..., 2], q[..., 0])) + 180) % 360 - 180       # noqa: E731
    was_w = max(80.0, float(np.abs(ang(quats(b_end))).max()) if rides else 80.0)
    Q, cost = [], []
    for f in range(n):
        q = local(f, RA, RB)
        t, w, s = ang(q[:, 1]), ang(q[:, 2]), ang(q[:, 0])
        c = 3 * np.maximum(0, np.abs(t) - most + 8) ** 2 + 3 * (np.maximum(0, t - hi) + np.maximum(0, lo - t)) ** 2 * 4
        c += 2 * np.maximum(0, np.abs(w) - was_w) ** 2 / 15 + np.maximum(0, np.abs(s) - 85) ** 2 / shoulder
        c += 0.10 * (t / 45) ** 2 + 0.10 * (w / 45) ** 2 + 0.15 * (((np.degrees(A - was_t[f]) + 180) % 360 - 180) / 45) ** 2
        if rides:                                            # the hand turns as little as it can from how it was
            h = np.einsum("nij,nij->n", ref_m[f] @ RB, np.broadcast_to(M0[f], RB.shape)) if not side else np.full(len(A), 3.0)
            c = c + 0.15 * (np.degrees(np.arccos(np.clip((h - 1) / 2, -1, 1))) / 45) ** 2
        if ends and f in (0, n - 1):
            off_ = [np.abs((np.degrees(x - y[f]) + 180) % 360 - 180) for x, y in ((A, was_t), (B, was_m))]
            c = c + 5 * (np.maximum(0, off_[0] - 6) + np.maximum(0, off_[1] - 6))
        Q.append(q)
        cost.append(c)
    best, back = cost[0], []
    if loop:                                                 # a loop is run twice through and the second time kept
        order = list(range(n)) + list(range(1, n))
    else:
        order = list(range(n))
    for a, f in zip(order, order[1:]):
        d = np.zeros((len(A), len(A)), np.float32)
        for j in range(3):
            x = 2 * np.degrees(np.arccos(np.clip(np.abs(Q[a][:, j].astype(np.float32) @ Q[f][:, j].astype(np.float32).T), 0, 1)))
            d += (np.maximum(0, x - 14) / 6) ** 2 + 0.004 * x
        t = best[:, None] + d
        back.append(t.argmin(0))
        best = t.min(0) + cost[f]
    run = [int(best.argmin())]
    for b in reversed(back):
        run.append(int(b[run[-1]]))
    run.reverse()
    a, b = np.unwrap(A[run]), np.unwrap(B[run])
    k = np.exp(-0.5 * (np.arange(-3, 4) / soft) ** 2)
    a, b = (np.convolve(np.pad(x, 3, mode="edge"), k / k.sum(), "valid") for x in (a, b))
    if ends:                                                 # and exactly so
        near_ = lambda x, y: (y - x + math.pi) % math.tau - math.pi                            # noqa: E731
        fall = np.maximum(0, 1 - np.arange(n) / 4)
        for x, y in ((a, was_t), (b, was_m)):
            x += near_(x[0], y[0]) * fall + near_(x[-1], y[-1]) * fall[::-1]
    if loop:
        a, b = a[n - 1:], b[n - 1:]
        for x in (a, b):                                     # shut the seam
            gap = (x[-1] - x[0] + math.pi) % math.tau - math.pi
            x -= gap * np.linspace(0, 1, n) if abs(gap) < 0.6 else 0
    at = lambda: np.stack([local(f, round_y(a[f:f + 1]), round_y(b[f:f + 1]))[0] for f in range(n)])          # noqa: E731
    t = ang(at()[:, 1])                                      # what the evening out pushed past the elbow's limit is put back on it
    b = b + np.radians(np.clip(t, max(lo, 2 - most), min(hi, most - 2)) - t)
    qs = at()
    out = {c: [Quaternion(x) for x in qs[:, i]] for i, c in enumerate(chain)}
    if loop:
        for c in out:
            out[c][-1] = out[c][0].copy()
    return out, max(float(step(x).max()) for x in out.values()), rolls_of(out[mid]), rolls_of(out[end]), swung
