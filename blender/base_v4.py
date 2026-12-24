"""The ground the v4 figures stand on: quad meshes drawn by hand at the density the page gets, and the ways to work them.

A Piece is a mesh of quads (a few triangles at poles) whose points each know where they are seen from: a spot inside the
form (O) and a way out of it (D). shape() sends every point out along its own way until it meets the form, so the same
piece can be cut finer as often as needed and always lies on the same surface. The finest cut is the high model; its
first points are the game mesh's points, and both share one layout, so what the high model has and the game mesh lacks
can be written down texel by texel without a cage.
"""
import numpy as np

import sdf_v3 as s
from sdf_v3 import A, F


def lerp(a, b, t):
    return a + (b - a) * t


class Piece:
    def __init__(self, name, O, D, Q, uv=None, at=None, seams=()):
        self.name = name
        self.O, self.D = np.asarray(O, F), np.asarray(D, F)
        self.Q = np.asarray(Q, np.int64).reshape(-1, 4)          # a triangle repeats its last point
        self.uv = np.zeros((len(self.Q), 4, 2), F) if uv is None else np.asarray(uv, F)
        for k in range(3):                                       # a quad with two corners in one point is turned until they come last
            t = self.Q[:, k] == self.Q[:, (k + 1) % 4]
            t &= self.Q[:, 2] != self.Q[:, 3]
            self.Q[t], self.uv[t] = np.roll(self.Q[t], 2 - k, 1), np.roll(self.uv[t], 2 - k, 1)
        t = (self.Q[:, 3] == self.Q[:, 0]) & (self.Q[:, 2] != self.Q[:, 3])
        self.Q[t], self.uv[t] = np.roll(self.Q[t], -1, 1), np.roll(self.uv[t], -1, 1)
        self.at = {k: np.asarray(v, F) for k, v in (at or {}).items()}
        self.at.setdefault("side", np.ones(len(self.O), F))
        self.seams = set(tuple(sorted(e)) for e in seams)
        self.P = None

    def copy(self):
        p = Piece(self.name, self.O.copy(), self.D.copy(), self.Q.copy(), self.uv.copy(), {k: v.copy() for k, v in self.at.items()})
        p.seams = set(self.seams)
        p.P = None if self.P is None else self.P.copy()
        return p


def edges(Q):
    """Every edge once (two points, lower first), and for each face which edge its four sides are (-1: none)."""
    a, b = Q, np.roll(Q, -1, 1)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo * (Q.max() + 1) + hi
    u, inv = np.unique(key.ravel(), return_inverse=True)
    e = np.stack([u // (Q.max() + 1), u % (Q.max() + 1)], 1)
    inv = inv.reshape(-1, 4)
    good = e[:, 0] != e[:, 1]
    inv = np.where(good[inv], inv, -1)
    return e, inv


def finer(p):
    """Each quad into four. The old points keep their numbers."""
    Q, n = p.Q, len(p.O)
    tri = Q[:, 3] == Q[:, 2]
    e, inv = edges(Q)
    used = e[:, 0] != e[:, 1]
    at = np.cumsum(used) - 1 + n
    e2 = e[used]
    ne = len(e2)
    mid = lambda v: (v[e2[:, 0]] + v[e2[:, 1]]) / 2                                               # noqa: E731

    def cen(v):
        c = v[Q].sum(1) / 4
        c[tri] = v[Q[tri][:, :3]].sum(1) / 3
        return c
    al = lambda v: np.concatenate([v, mid(v), cen(v)]).astype(F)                                # noqa: E731
    fc = n + ne + np.arange(len(Q))
    E = np.where(inv >= 0, at[np.maximum(inv, 0)], -1)
    out, uv = [], []
    U = p.uv
    uc = U.mean(1)
    uc[tri] = U[tri][:, :3].mean(1)
    um = (U + np.roll(U, -1, 1)) / 2
    q = ~tri
    for k in range(4):
        out.append(np.stack([Q[q, k], E[q, k], fc[q], E[q, k - 1]], 1))
        uv.append(np.stack([U[q, k], um[q, k], uc[q], um[q, k - 1]], 1))
    if tri.any():
        T, UT, ET = Q[tri][:, :3], U[tri][:, :3], E[tri][:, (0, 1, 3)]                            # sides 0-1, 1-2, 2-0 (side 2 is empty)
        ut = (UT + np.roll(UT, -1, 1)) / 2
        for k in range(3):
            out.append(np.stack([T[:, k], ET[:, k], fc[tri], ET[:, k - 1]], 1))
            uv.append(np.stack([UT[:, k], ut[:, k], uc[tri], ut[:, k - 1]], 1))
    r = Piece(p.name, al(p.O), al(p.D), np.concatenate(out), np.concatenate(uv), {k: al(v) for k, v in p.at.items()})
    if p.P is not None:
        r.P = al(p.P)
    for k in ("thick", "deep"):
        if hasattr(p, k):
            setattr(r, k, getattr(p, k))
    return r


def reach(f, O, D, far, n=26):
    """How far out along D from O the form ends: the first time f is zero from inside."""
    D = s.unit(D)
    t = np.zeros(len(O), F)
    far = np.broadcast_to(np.asarray(far, F), (len(O),))         # a number, or one a point: no further than this even if still inside
    lo, hi = np.zeros(len(O), F), far.copy()
    off = np.flatnonzero(s.parts(f, O) > 0)                     # a spot that lies outside goes back along its way until it is in
    if len(off):
        o, d = O[off], D[off]
        back, found = np.zeros(len(off), F), np.zeros(len(off), bool)
        for k in np.linspace(0.02, 1, 40) ** 1.5 * float(far.max()) * 0.6:
            m = ~found
            m[m] = s.parts(f, o[m] - d[m] * F(k)) < 0
            back[m], found = k, found | m
        lo[off] = t[off] = np.where(found, -back, 0)
        hi[off] = np.where(found, 0, hi[off])
    for i in range(n):
        d = s.parts(f, O + D * t[:, None])
        out = d > 0
        hi = np.where(out, np.minimum(hi, t), hi)
        lo = np.where(out, lo, np.maximum(lo, t))
        go = t + np.where(out, 0, np.maximum(-d * 0.92, far * 0.0008))
        t = np.where(out, (lo + hi) / 2, np.minimum(go, np.where(hi < far, (t + hi) / 2 + (hi - t) * 0.45, far)))
    for _ in range(7):
        m = (lo + hi) / 2
        out = s.parts(f, O + D * m[:, None]) > 0
        lo, hi = np.where(out, lo, m), np.where(out, m, hi)
    return (lo + hi) / 2


def cast(p, f, far=0.6):
    """Every point of the piece out to the form."""
    D = s.unit(p.D)
    p.P = p.O + D * reach(f, p.O, D, far)[:, None]
    return p


def aim(p, f, far=0.6):
    """Before a net is cut finer: every way made as long as it really is, so what lies between two points is sent between
    where they land. Needed wherever neighbouring points are seen from different spots."""
    p.D = cast(p.copy(), f, far).P - p.O + 1e-7
    p.P = None
    return p


def press(P, f, e=0.004, n=4, most=0.05):
    """Points onto the form by the shortest way."""
    for _ in range(n):
        g = s.grad(f, P, e)
        P = P - g * np.clip(s.parts(f, P) / np.maximum((g * g).sum(1), 0.25), -most, most)[:, None]
    return P.astype(F)


def settle(p, f, on, n=12, e=0.004):
    """Evens out the marked points among their neighbours, keeping them on the form."""
    a = np.concatenate([p.Q[:, k] for k in range(4)] + [p.Q[:, (k + 1) % 4] for k in range(4)])
    c = np.concatenate([p.Q[:, (k + 1) % 4] for k in range(4)] + [p.Q[:, k] for k in range(4)])
    k = a != c
    a, c = a[k], c[k]
    cnt = np.bincount(a, minlength=len(p.P)).clip(1).astype(F)
    for _ in range(n):
        m = np.stack([np.bincount(a, p.P[c, i], len(p.P)) for i in range(3)], 1) / cnt[:, None]
        p.P = np.where(on[:, None], p.P + 0.55 * (m - p.P), p.P).astype(F)
        p.P[on] = press(p.P[on], f, e, 2)
    return p


def normals(P, Q):
    """Smooth normals, each face weighing by its area (the quads' own diagonal cross)."""
    a = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]])
    tri = Q[:, 3] == Q[:, 2]
    a[tri] = np.cross(P[Q[tri, 1]] - P[Q[tri, 0]], P[Q[tri, 2]] - P[Q[tri, 0]])
    N = np.zeros_like(P, np.float64)
    for k in range(4):
        w = a if k < 3 else np.where(tri[:, None], 0, a)
        for i in range(3):
            N[:, i] += np.bincount(Q[:, k], w[:, i], len(P))
    return s.unit(N).astype(F)


def join(ps, name=None):
    """Pieces into one (points are not welded)."""
    n, O, D, Q, uv, P, seams = 0, [], [], [], [], [], set()
    keys = set.intersection(*[set(p.at) for p in ps])
    for p in ps:
        O.append(p.O), D.append(p.D), Q.append(p.Q + n), uv.append(p.uv)
        if p.P is not None:
            P.append(p.P)
        seams |= {(a + n, b + n) for a, b in p.seams}
        n += len(p.O)
    r = Piece(name or ps[0].name, np.concatenate(O), np.concatenate(D), np.concatenate(Q), np.concatenate(uv), {k: np.concatenate([p.at[k] for p in ps]) for k in keys})
    r.seams = seams
    r.P = np.concatenate(P) if len(P) == len(ps) else None
    return r


def flip(p, name=None):
    """The piece on the other side of x = 0."""
    r = p.copy()
    m = A(-1, 1, 1)
    r.O, r.D = r.O * m, r.D * m
    if r.P is not None:
        r.P = r.P * m
    tri = r.Q[:, 3] == r.Q[:, 2]
    q, u = r.Q[:, ::-1].copy(), r.uv[:, ::-1].copy()
    q[tri] = np.stack([r.Q[tri, 1], r.Q[tri, 0], r.Q[tri, 2], r.Q[tri, 2]], 1)
    u[tri] = np.stack([r.uv[tri, 1], r.uv[tri, 0], r.uv[tri, 2], r.uv[tri, 2]], 1)
    r.Q, r.uv = q, u
    r.name = name or p.name
    if "side" in r.at:
        r.at["side"] = -r.at["side"]
    return r


def between(Q, mark):
    """The edges where marked faces meet unmarked ones: a seam round them."""
    e, inv = edges(Q)
    n = np.zeros((len(e), 2), int)
    for k in range(4):
        ok = inv[:, k] >= 0
        np.add.at(n, (inv[ok, k], np.asarray(mark, int)[ok]), 1)
    return {(int(a), int(c)) for a, c in e[(n[:, 0] > 0) & (n[:, 1] > 0)]}


def turned(p):
    """The same piece facing the other way."""
    tri = p.Q[:, 3] == p.Q[:, 2]
    q, u = p.Q[:, ::-1].copy(), p.uv[:, ::-1].copy()
    q[tri], u[tri] = p.Q[tri][:, (1, 0, 2, 2)], p.uv[tri][:, (1, 0, 2, 2)]
    p.Q, p.uv = q, u
    return p


def weld(p, tol=1e-5, key=None):
    """Points at the same place (by O and D, or by key) become one."""
    k = np.hstack([p.O, s.unit(p.D)]) if key is None else key
    q = np.round(k / tol).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    f = first[order]
    p.O, p.D = p.O[f], p.D[f]
    p.at = {a: v[f] for a, v in p.at.items()}
    if p.P is not None:
        p.P = p.P[f]
    p.Q = rank[inv[p.Q]]
    p.seams = {tuple(sorted((int(rank[inv[a]]), int(rank[inv[b]])))) for a, b in p.seams}
    return p


def keep(p, on):
    """Only the faces marked."""
    p.Q, p.uv = p.Q[on], p.uv[on]
    u, inv = np.unique(p.Q.ravel(), return_inverse=True)
    m = np.full(len(p.O), -1)
    m[u] = np.arange(len(u))
    p.O, p.D, p.Q = p.O[u], p.D[u], inv.reshape(-1, 4)
    p.at = {k: v[u] for k, v in p.at.items()}
    if p.P is not None:
        p.P = p.P[u]
    p.seams = {(int(m[a]), int(m[b])) for a, b in p.seams if m[a] >= 0 and m[b] >= 0}
    return p


# ---------------------------------------------------------------- sheets of quads
def sheet(rows, cols, around=False, start=0, turn=False):
    """The faces of a net of points numbered row by row; around: the last column joins the first."""
    c = cols if around else cols - 1
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(c), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % cols
    q = np.stack([i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j], 1) + start
    return q[:, ::-1] if turn else q


def tube(name, line, R, u, around, r=1.0, lo=0.0, at=None):
    """A tube of rings: `line(u)` gives the middle, R(u) the two ways across it (row 0 at angle 0, row 1 a quarter on).
    Points carry u (along) and a (round it, 0 to 1, starting where the seam is)."""
    u = np.asarray(u, F)
    a = np.arange(around + 1) / around
    U, T = np.repeat(u, around + 1), np.tile(a, len(u))
    O = line(U)
    M = R(U)
    D = np.cos(2 * np.pi * T)[:, None] * M[:, 0] + np.sin(2 * np.pi * T)[:, None] * M[:, 1]
    Q = sheet(len(u), around + 1)
    uv = np.stack([T, U], 1).astype(F)[Q]
    p = Piece(name, O, D, Q, uv, dict(u=U, a=T, **(at or {})))
    n = around + 1
    seam = [(i * n, (i + 1) * n) for i in range(len(u) - 1)]
    # the seam's two sides are the same points: one for the shape, two in the layout
    m = np.arange(len(O))
    for i in range(len(u)):
        m[i * n + around] = i * n
    p.Q = m[p.Q]
    p.seams = {tuple(sorted(e)) for e in seam}
    b = p.at["a"]
    p.at["ca"], p.at["sa"] = np.cos(2 * np.pi * b), np.sin(2 * np.pi * b)
    return keep(p, np.ones(len(p.Q), bool))


def angle(p):
    """Round a tube, 0 to 1, whole again after cutting finer."""
    return (np.arctan2(p.at["sa"], p.at["ca"]) / (2 * np.pi)) % 1.0


# ---------------------------------------------------------------- lines drawn on a form
def near(P, pts, n=None):
    """Distance from points to a smooth line, how far along it (0 to 1), and which side (a signed distance needs a normal)."""
    c = s.curve(pts, n or 5 * len(pts)) if len(pts) > 2 or n else np.asarray(pts, F)
    best, at = np.full(len(P), 9e9, F), np.zeros(len(P), F)
    m = len(c) - 1
    for i in range(m):
        t, d = s.along(P, c[i], c[i + 1])
        k = d < best
        best, at = np.where(k, d, best), np.where(k, (i + t) / m, at)
    return best, at


def ridge(d, w):
    """A soft round ridge, 1 on the line."""
    return np.exp(-(d / w) ** 2)


def taper(t, a=0.25, b=0.25):
    """Fades a line in at its start and out at its end."""
    return s.step(0, a, t) * s.step(1, 1 - b, t)


# ---------------------------------------------------------------- the layout and what is written on it
def texels(uv, size, pad=0.0):
    """Which texel lies in which triangle: (row, column, triangle, place in it). Quick for many small triangles."""
    p = np.asarray(uv, np.float64) * size - 0.5
    lo = np.floor(p.min(1)).astype(int)
    hi = np.ceil(p.max(1)).astype(int)
    span = (hi - lo + 1).max(1)
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(den) > 1e-10
    Y, X, T, W = [], [], [], []
    done = np.zeros(len(p), bool)
    for k in (2, 3, 4, 6, 9, 14, 24, 48, 96, 200, 420, 900, 2100, 4200):
        sel = np.flatnonzero(ok & ~done & (span <= k))
        done[sel] = True
        step = max(1, int(3e6 // (k * k)))
        gx, gy = np.meshgrid(np.arange(k), np.arange(k))
        gx, gy = gx.ravel(), gy.ravel()
        for j in range(0, len(sel), step):
            i = sel[j:j + step]
            x, y = lo[i, 0:1] + gx, lo[i, 1:2] + gy
            dn = den[i][:, None]
            u = ((b[i, 1] - c[i, 1])[:, None] * (x - c[i, 0:1]) + (c[i, 0] - b[i, 0])[:, None] * (y - c[i, 1:2])) / dn
            v = ((c[i, 1] - a[i, 1])[:, None] * (x - c[i, 0:1]) + (a[i, 0] - c[i, 0])[:, None] * (y - c[i, 1:2])) / dn
            w = 1 - u - v
            m = (u >= -1e-6 - pad) & (v >= -1e-6 - pad) & (w >= -1e-6 - pad) & (x >= 0) & (y >= 0) & (x < size) & (y < size)
            r, q = np.nonzero(m)
            Y.append(y[r, q]), X.append(x[r, q]), T.append(i[r]), W.append(np.stack([u[r, q], v[r, q], w[r, q]], 1))
    if not Y:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3), F)
    return np.concatenate(Y), np.concatenate(X), np.concatenate(T), np.concatenate(W).astype(F)


def tris(Q, uv=None):
    """Quads to triangles, along the same diagonal everywhere; the uv likewise."""
    tri = Q[:, 3] == Q[:, 2]
    t = np.concatenate([Q[:, (0, 1, 2)], Q[~tri][:, (0, 2, 3)]])
    if uv is None:
        return t
    return t, np.concatenate([uv[:, (0, 1, 2)], uv[~tri][:, (0, 2, 3)]])


def write(uv3, vals, size, img=None, own=None):
    """Values at the corners of small triangles (T, 3, k) laid into a picture. own: a mask that is marked."""
    y, x, t, w = texels(uv3, size)
    v = (vals[t] * w[:, :, None]).sum(1)
    if img is None:
        img = np.zeros((size, size, vals.shape[-1]), F)
    img[y, x] = v
    if own is not None:
        own[y, x] = True
    return img


def bleed(img, own, n=12):
    """Carries the colour at the edge of every patch out into the gap beside it."""
    own = own.copy()
    img = img.copy()
    for _ in range(n):
        tot, cnt = np.zeros_like(img), np.zeros(own.shape, F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            o = np.roll(own, (dy, dx), (0, 1))
            tot += np.roll(img, (dy, dx), (0, 1)) * o[..., None]
            cnt += o
        k = ~own & (cnt > 0)
        img[k] = tot[k] / cnt[k][:, None]
        own |= k
    return img


def halve(img, n=2):
    h, w = img.shape[:2]
    return img.reshape(h // n, n, w // n, n, -1).mean((1, 3))


def tangents(P, N, tri, uv3):
    """The way u grows across each triangle, and whether the layout is mirrored there. The page's own shader works from
    the slope of the layout in each triangle, so the map is written against the same."""
    e1, e2 = P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]
    d1, d2 = uv3[:, 1] - uv3[:, 0], uv3[:, 2] - uv3[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-14, 1e-14, r)
    return ((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]).astype(F), ((e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]).astype(F)


def area2(t):
    """Twice the area of flat triangles."""
    d, e = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0])


def mirror(P, e=0.012):
    """One half stands for both, without a crease where they meet."""
    Q = P.copy()
    x = np.abs(P[:, 0])
    Q[:, 0] = x + (np.sqrt(x * x + e * e) - e - x) * np.exp(-(x / (5 * e)) ** 2)
    return Q


def horn(pts, rs, up, n=6, rows=4, flat=1.0, name="horn"):
    """A tapering bent tube that ends in a point: a tooth, a claw, a tusk. at: u along it."""
    c = s.curve(np.hstack([np.asarray(pts, F), np.asarray(rs, F)[:, None]]), 33)
    t = s.unit(np.gradient(c[:, :3], axis=0))
    k = np.linspace(0, 32, rows + 1).astype(int)
    a = 2 * np.pi * np.arange(n) / n
    P, O, u = [], [], []
    for i in k[:-1]:
        e = s.unit(np.asarray(up, F) - t[i] * (t[i] @ np.asarray(up, F)))
        f = np.cross(t[i], e)
        P.append(c[i, :3] + (np.cos(a)[:, None] * e * flat + np.sin(a)[:, None] * f) * c[i, 3]), O.append(np.tile(c[i, :3], (n, 1)))
        u += [i / 32] * n
    P.append(c[-1:, :3]), O.append(c[-3:-2, :3]), u.append(1.0)
    P, O = np.concatenate(P).astype(F), np.concatenate(O).astype(F)
    q = sheet(rows, n, True).tolist() + [[(rows - 1) * n + i, (rows - 1) * n + (i + 1) % n, rows * n, rows * n] for i in range(n)]
    p = Piece(name, O, P - O, q, at=dict(u=np.array(u, F)))
    p.seams = {(r * n, (r + 1) * n) for r in range(rows - 1)} | {((rows - 1) * n, rows * n)}
    p.P = P
    return p


def ringed(line, around, r, up=(0, 0, 1), name="ring"):
    """A closed tube round a closed line of points: a ring, a coil of rope, a buckle of wire."""
    c = np.asarray(line, F)
    n = len(c)
    t = s.unit(np.roll(c, -1, 0) - np.roll(c, 1, 0))
    mid = c.mean(0)
    e = s.unit(c - mid - t * ((c - mid) * t).sum(1, keepdims=True))
    f = np.cross(t, e)
    a = 2 * np.pi * np.arange(around) / around
    P = (c[:, None] + (np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * f[:, None]) * r).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(around), indexing="ij")
    k = lambda x, y: (x % n) * around + y % around                                               # noqa: E731
    i, j = i.ravel(), j.ravel()
    q = np.stack([k(i, j), k(i, j + 1), k(i + 1, j + 1), k(i + 1, j)], 1)
    p = Piece(name, np.repeat(c, around, 0), P - np.repeat(c, around, 0), q, at=dict(cs=np.cos(2 * np.pi * i / n), sn=np.sin(2 * np.pi * i / n), ca=np.cos(a)[j], sa=np.sin(a)[j]))
    p.seams = {tuple(sorted((k(x, 0), k(x + 1, 0)))) for x in range(n)} | {tuple(sorted((k(0, y), k(0, y + 1)))) for y in range(around)}
    p.P = P.astype(F)
    return p
