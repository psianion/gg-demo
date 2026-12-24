"""The skeletons' ground: how a bone's form is written down (distance functions), how a net of points is laid over it,
how the nets are laid flat on one picture, and what the form is under every texel of that picture.

A bone's form is exact: a function that says how far any point is from its surface, cracks and pits included. The net the
page gets is laid on that surface by hand-chosen rings, and the picture (normals, hollows, ridges) is read straight off
the form, so there is no dense mesh to keep anywhere.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

F = np.float32
POOL = ThreadPoolExecutor(12)


def A(*v):
    return np.array(v, F)


def norm(v):
    return np.sqrt((v * v).sum(-1))


def unit(v):
    v = np.asarray(v, np.float64)
    return (v / (np.sqrt((v * v).sum(-1, keepdims=True)) + 1e-15)).astype(F)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def rot(axis, deg):
    """Rows are the turned axes: local = (P - c) @ rot.T"""
    a = np.radians(deg)
    x, y, z = unit(np.array(axis, float))
    c, s, t = np.cos(a), np.sin(a), 1 - np.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]], F).T


def curve(pts, n):
    """A smooth line through the points (any number of columns)."""
    p = np.asarray(pts, np.float64)
    if len(p) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return (p[0] * (1 - t) + p[1] * t).astype(F)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    u = np.linspace(0, len(p) - 1, n)
    i = np.minimum(u.astype(int), len(p) - 2)
    t = (u - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return (0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)).astype(F)


# ---------------------------------------------------------------- forms
def ell(P, c, r, R=None):
    q = P - A(*c)
    if R is not None:
        q = q @ R.T
    r = np.broadcast_to(np.asarray(r, F), (3,))
    k0, k1 = norm(q / r), norm(q / (r * r))
    return np.where(k0 < 0.02, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9)).astype(F)


def box(P, c, h, r=0.0, R=None):
    q = P - A(*c)
    if R is not None:
        q = q @ R.T
    q = np.abs(q) - (np.asarray(h, F) - r)
    return norm(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


class Line:
    """A bone's middle: a smooth line with its two half-widths, one across (rn) and one along `ref` (rb; ref may change
    from point to point)."""

    def __init__(self, pts, rn, rb=None, ref=(0, 0, 1), n=22):
        m = len(pts)
        rn = np.broadcast_to(np.asarray(rn, float), (m,))
        rb = rn if rb is None else np.broadcast_to(np.asarray(rb, float), (m,))
        c = curve(np.hstack([np.asarray(pts, float), rn[:, None], rb[:, None]]), n)
        self.c, self.r, self.n = c[:, :3], np.maximum(c[:, 3:], 1e-4), n
        t = unit(np.gradient(self.c, axis=0))
        ref = np.asarray(ref, F)
        ref = np.tile(ref, (n, 1)) if ref.ndim == 1 else curve(ref, n)
        b = unit(ref - t * (t * ref).sum(1)[:, None])
        self.t, self.b, self.s = t, b, np.cross(b, t).astype(F)
        self.len = float(norm(np.diff(self.c, axis=0)).sum())

    def at(self, u):
        x = np.clip(np.asarray(u, F), 0, 1) * (self.n - 1)
        i = np.minimum(x.astype(int), self.n - 2)
        f = (x - i)[..., None]
        return [v[i] * (1 - f) + v[i + 1] * f for v in (self.c, self.s, self.b, self.t, self.r)]

    def near(self, P):
        best, at = np.full(len(P), 9e9, F), np.zeros(len(P), F)
        for i in range(self.n - 1):
            a, ab = self.c[i], self.c[i + 1] - self.c[i]
            q = P - a
            t = np.clip(q @ ab / (ab @ ab), 0, 1)
            d = ((q - t[:, None] * ab) ** 2).sum(1)
            k = d < best
            best, at = np.where(k, d, best), np.where(k, (i + t) / (self.n - 1), at)
        return at

    def round(self, P, end=0.6):
        """The distance to the line's round (or oval) body."""
        u = self.near(P)
        c, s, b, t, r = self.at(u)
        q = P - c
        q = np.stack([(q * s).sum(1), (q * b).sum(1), (q * t).sum(1)], 1)
        r = np.concatenate([r, r.min(1, keepdims=True) * end], 1)
        k0, k1 = norm(q / r), norm(q / (r * r))
        return np.where(k0 < 0.02, -r.min(1), k0 * (k0 - 1) / np.maximum(k1, 1e-9)).astype(F), u


def poly(x, y, V):
    """Signed distance to a closed outline in a plane."""
    V = np.asarray(V, F)
    d, s = np.full(len(x), 9e9, F), np.ones(len(x), F)
    for i in range(len(V)):
        a, b = V[i], V[i - 1]
        ex, ey = b - a
        wx, wy = x - a[0], y - a[1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = y >= a[1], y < b[1], ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


# ---------------------------------------------------------------- roughness of things
def _hash(i):
    i = i.astype(np.int64)
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF).astype(F) / 65535


def noise(P, f=1.0, seed=0):
    """Smooth noise, 0 to 1."""
    q = P * np.asarray(f, F) + seed * 17.31
    i = np.floor(q)
    t = q - i
    t = t * t * (3 - 2 * t)
    out = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2])
        out = out + np.prod(np.where(d, t, 1 - t), 1) * _hash(i + d)
    return out.astype(F)


def spots(P, f, size, seed=0):
    """Round spots scattered through space: 1 in the middle of one, 0 outside."""
    q = P * np.asarray(f, F) + seed * 9.7
    i = np.floor(q)
    best = np.full(len(P), 9.0, F)
    for k in range(27):
        j = i + np.array([k % 3 - 1, k // 3 % 3 - 1, k // 9 - 1])
        c = j + 0.5 + 0.7 * (np.stack([_hash(j + m * 31) for m in (1, 2, 3)], -1) - 0.5)
        best = np.minimum(best, norm(q - c) / (0.5 + _hash(j + 5)))
    return 1 - step(size * 0.55, size, best)


def seam(P, pts, w, wob=0.0, f=60.0, seed=0, n=None):
    """How near a drawn line: 1 on it, 0 beyond w; wob shakes it as a crack or a suture runs."""
    c = curve(pts, n or 6 * len(pts))
    if wob:
        P = P + wob * (np.stack([noise(P, f, seed + k) for k in (1, 2, 3)], 1) - 0.5) * 2
    best = np.full(len(P), 9e9, F)
    for a, b in zip(c[:-1], c[1:]):
        ab = b - a
        q = P - a
        t = np.clip(q @ ab / (ab @ ab), 0, 1)
        best = np.minimum(best, ((q - t[:, None] * ab) ** 2).sum(1))
    return np.exp(-best / (w * w))


# ---------------------------------------------------------------- asking a form
def ask(f, P, n=60000):
    if len(P) <= n:
        return f(P)
    return np.concatenate(list(POOL.map(f, [P[i:i + n] for i in range(0, len(P), n)])))


def grad(f, P, e):
    D = np.zeros((len(P), 3), F)
    for i in range(3):
        o = np.zeros(3, F)
        o[i] = e
        D[:, i] = ask(f, P + o) - ask(f, P - o)
    return D / (2 * e)


def cast(f, O, D, far, last=False):
    """From a spot inside the form out along D to where it first ends (or, last, to where it ends for good)."""
    O, D = np.asarray(O, F), unit(D)
    ts = np.linspace(0, far, 90 if last else 48).astype(F)
    if last:
        lo = np.zeros(len(O), F)
        for t in ts:
            lo = np.where(f(O + D * t) <= 0, t, lo)
        hi = lo + ts[1]
        ts = ()
    else:
        lo, hi, done = np.zeros(len(O), F), np.full(len(O), far, F), np.zeros(len(O), bool)
    for t in ts:
        out = f(O + D * t) > 0
        hi = np.where(out & ~done, t, hi)
        done |= out
        lo = np.where(done, lo, t)
    for _ in range(12):
        m = (lo + hi) / 2
        out = f(O + D * m[:, None]) > 0
        lo, hi = np.where(out, lo, m), np.where(out, m, hi)
    return O + D * ((lo + hi) / 2)[:, None]


# ---------------------------------------------------------------- nets
class Net:
    """Quads (a triangle repeats its last point), and where each corner lies on its islands (in the bone's own measure)."""

    def __init__(self, P, Q, uv, isl):
        self.P, self.Q = np.asarray(P, F), np.asarray(Q, np.int64).reshape(-1, 4)
        self.uv, self.isl = np.asarray(uv, F).reshape(-1, 4, 2), np.asarray(isl, int)

    def flip(self):
        """On the other side of x = 0."""
        tri = self.Q[:, 3] == self.Q[:, 2]
        q, u = self.Q[:, ::-1].copy(), self.uv[:, ::-1].copy()
        q[tri], u[tri] = self.Q[tri][:, (1, 0, 2, 2)], self.uv[tri][:, (1, 0, 2, 2)]
        return Net(self.P * A(-1, 1, 1), q, u * A(-1, 1), self.isl)


def tris(Q):
    """Quads to triangles, and which quad corner each corner is."""
    two = np.flatnonzero(Q[:, 3] != Q[:, 2])
    f = np.concatenate([np.arange(len(Q)), two])
    k = np.concatenate([np.tile([0, 1, 2], (len(Q), 1)), np.tile([0, 2, 3], (len(two), 1))])
    return Q[f[:, None], k], f, k


def join(nets):
    n = i = 0
    P, Q, uv, isl = [], [], [], []
    for a in nets:
        P.append(a.P), Q.append(a.Q + n), uv.append(a.uv), isl.append(a.isl + i)
        n, i = n + len(a.P), i + a.isl.max() + 1
    return Net(np.concatenate(P), np.concatenate(Q), np.concatenate(uv), np.concatenate(isl))


def strip(rows, poles=(None, None), turn=False):
    """Rings of points (R, n, 3) and a point at either end (or None: open) as a tube, laid flat as one strip with its seam
    at angle 0."""
    rows = np.asarray(rows, F)
    R, n = rows.shape[:2]
    P = [rows.reshape(-1, 3)]
    w = norm(np.roll(rows, -1, 1) - rows)
    wide = float(w.sum(1).max())
    x = np.arange(n + 1) / n * wide
    mid = rows.mean(1)
    y = np.concatenate([[0], np.cumsum(norm(np.diff(rows, axis=0)).mean(1))])
    Q, uv = [], []
    for i in range(R - 1):
        for j in range(n):
            k = (j + 1) % n
            Q.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
            uv.append([[x[j], y[i]], [x[j + 1], y[i]], [x[j + 1], y[i + 1]], [x[j], y[i + 1]]])
    m = R * n
    for e, p in enumerate(poles):
        if p is None:
            continue
        P.append(np.asarray(p, F)[None])
        i = (R - 1) * n if e else 0
        h = float(norm(rows[-1 if e else 0] - np.asarray(p, F)).mean()) * 0.9
        y0 = y[-1] if e else 0
        for j in range(n):
            k = (j + 1) % n
            xm = (x[j] + x[j + 1]) / 2
            if e:
                Q.append([i + j, i + k, m, m]), uv.append([[x[j], y0], [x[j + 1], y0], [xm, y0 + h], [xm, y0 + h]])
            else:
                Q.append([i + k, i + j, m, m]), uv.append([[x[j + 1], y0], [x[j], y0], [xm, y0 - h], [xm, y0 - h]])
        m += 1
    a = Net(np.concatenate(P), Q, uv, np.zeros(len(Q), int))
    # faces must look outward
    c, t = a.P[a.Q[:, 0]], np.cross(a.P[a.Q[:, 1]] - a.P[a.Q[:, 0]], a.P[a.Q[:, 2]] - a.P[a.Q[:, 0]])
    m0 = mid[np.minimum(np.where(a.Q[:, 0] < R * n, a.Q[:, 0] // n, 0), R - 1)]
    if (((c - m0) * t).sum(1) < 0).mean() > 0.5:
        tri = a.Q[:, 3] == a.Q[:, 2]
        q, u = a.Q[:, ::-1].copy(), a.uv[:, ::-1].copy()
        q[tri], u[tri] = a.Q[tri][:, (1, 0, 2, 2)], a.uv[tri][:, (1, 0, 2, 2)]
        a.Q, a.uv = q, u
    return a


def tube(f, line, us, n, caps=(1, 1), phase=0.0, far=None, over=0.0):
    """Rings round a bone's line, each point sent out to the form. caps: 1 closed to a point, 0 left open."""
    c, s, b, t, r = line.at(np.asarray(us, F))
    a = (np.arange(n) / n + phase) * 2 * np.pi
    D = np.cos(a)[None, :, None] * s[:, None] * r[:, None, :1] + np.sin(a)[None, :, None] * b[:, None] * r[:, None, 1:]
    far = far or float(line.r.max()) * 3.5
    rows = cast(f, np.repeat(c, n, 0), D.reshape(-1, 3), far).reshape(len(us), n, 3)
    poles = [cast(f, c[i:i + 1], g * t[i:i + 1], far + line.len * abs(us[i] - e))[0] if k else None for k, i, g, e in ((caps[0], 0, -1, 0), (caps[1], len(c) - 1, 1, 1))]
    return strip(rows, poles)


def disc(f, c, X, Y, rim, rings=(0.6,), mid=None, far=0.3, back=True):
    """A plate or a lump: an outline (points a, b in the plane X, Y about c), rings inside it on both faces, a point in the
    middle of each. mid(a, b) lifts the middle of the plate out of its plane. Two islands, front and back."""
    c, X, Y = A(*c), unit(np.array(X, float)), None if Y is None else unit(np.array(Y, float))
    Z = unit(np.cross(X, Y))
    rim = np.asarray(rim, F)
    n = len(rim)
    lift = mid or (lambda a, b: a * 0)
    at = lambda ab: c + ab[:, :1] * X + ab[:, 1:] * Y + lift(ab[:, 0], ab[:, 1])[:, None] * Z                  # noqa: E731
    cen = rim.mean(0)
    o = at(cen + (rim - cen) * 0.5)
    P = [cast(f, o, at(rim) - o, far)]
    Q, uv, isl = [], [], []
    m = n
    for side in ((1, -1) if back else (1,)):
        prev, ru, idx = P[0], None, np.arange(n)
        flat = np.stack([(prev - c) @ X, (prev - c) @ Y], 1)
        ru = flat * A(side, 1)
        for g in rings:
            q = cast(f, at(cen + (rim - cen) * g), np.repeat(side * Z[None], n, 0), far)
            P.append(q)
            new = np.arange(m, m + n)
            m += n
            d = norm(q - prev)[:, None]
            cu = ru.mean(0)
            nu = ru + (cu - ru) / (norm(cu - ru)[:, None] + 1e-9) * np.minimum(d, 0.92 * norm(cu - ru)[:, None])
            for j in range(n):
                k = (j + 1) % n
                Q.append([idx[j], idx[k], new[k], new[j]][::side]), uv.append(np.array([ru[j], ru[k], nu[k], nu[j]])[::side]), isl.append(0 if side > 0 else 1)
            prev, idx, ru = q, new, nu
        q = cast(f, at(cen[None]), side * Z[None], far)
        P.append(q)
        cu = ru.mean(0)
        for j in range(n):
            k = (j + 1) % n
            a = [idx[j], idx[k]][::side]
            u = [ru[j], ru[k]][::side]
            Q.append([a[0], a[1], m, m]), uv.append([u[0], u[1], cu, cu]), isl.append(0 if side > 0 else 1)
        m += 1
    return Net(np.concatenate(P), Q, uv, isl)


def hull(D):
    """The net over directions scattered on a ball: the shell of their points (which is the best triangulation of them)."""
    D = unit(D).astype(np.float64)
    n = len(D)
    i0 = 0
    i1 = int(np.argmin(D @ D[i0]))
    i2 = int(np.argmax(np.linalg.norm(np.cross(D - D[i0], D[i1] - D[i0]), axis=1)))
    nn = np.cross(D[i1] - D[i0], D[i2] - D[i0])
    i3 = int(np.argmax(np.abs((D - D[i0]) @ nn)))
    T = [(i0, i1, i2), (i0, i1, i3), (i0, i2, i3), (i1, i2, i3)]
    c = D[[i0, i1, i2, i3]].mean(0)
    f = []
    for a, b, d in T:
        if np.cross(D[b] - D[a], D[d] - D[a]) @ (D[a] - c) < 0:
            b, d = d, b
        f.append((a, b, d))
    f = np.array(f)
    for p in range(n):
        if p in (i0, i1, i2, i3):
            continue
        N = np.cross(D[f[:, 1]] - D[f[:, 0]], D[f[:, 2]] - D[f[:, 0]])
        see = ((D[p] - D[f[:, 0]]) * N).sum(1) > 1e-13
        if not see.any():
            continue
        v = f[see]
        e = {(int(a), int(b)) for t in v for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
        rim = [(a, b) for a, b in e if (b, a) not in e]
        f = np.concatenate([f[~see], np.array([(a, b, p) for a, b in rim])])
    return f


def flatten(P, T, turns=30):
    """Lays triangles flat with as little stretch as can be: a net pinned to a circle first, then as rigid as it will go."""
    n = len(P)
    d = {}
    for t in T:
        for i in range(3):
            a, c = int(t[i]), int(t[(i + 1) % 3])
            if (c, a) in d:
                del d[(c, a)]
            else:
                d[(a, c)] = 1
    nxt = dict(d.keys())
    a = next(iter(nxt))
    rim = [a]
    while nxt[rim[-1]] != a:
        rim.append(nxt[rim[-1]])
    e = P[T].astype(np.float64)
    l0, l1, l2 = (np.linalg.norm(e[:, i] - e[:, j], axis=1) + 1e-9 for i, j in ((1, 2), (2, 0), (0, 1)))
    x2 = (l2 ** 2 + l1 ** 2 - l0 ** 2) / (2 * l2)
    y2 = np.sqrt(np.maximum(l1 ** 2 - x2 ** 2, 1e-12))
    X = np.stack([np.stack([l2 * 0, l2 * 0], 1), np.stack([l2, l2 * 0], 1), np.stack([x2, y2], 1)], 1)
    ar = np.maximum(l2 * y2 / 2, 1e-12)
    M, U, cot = np.zeros((n, n)), np.zeros((n, n)), []
    for i in range(3):
        p, q = X[:, (i + 1) % 3] - X[:, i], X[:, (i + 2) % 3] - X[:, i]
        cot.append(np.clip((p * q).sum(1) / (2 * ar), 0.05, 10))
    for i in range(3):
        for p, q in ((T[:, (i + 1) % 3], T[:, (i + 2) % 3]), (T[:, (i + 2) % 3], T[:, (i + 1) % 3])):
            np.add.at(M, (p, q), -cot[i]), np.add.at(M, (p, p), cot[i])
            np.add.at(U, (p, q), -1.0), np.add.at(U, (p, p), 1.0)
    s = np.array([0] + [np.linalg.norm(P[a] - P[c]) for a, c in zip(rim, rim[1:] + rim[:1])])
    t = np.cumsum(s)[:-1] / s.sum() * 2 * np.pi
    q = np.zeros((n, 2))
    q[rim] = np.stack([np.cos(t), np.sin(t)], 1) * np.sqrt(ar.sum() / np.pi)
    free = np.setdiff1d(np.arange(n), rim)
    q[free] = np.linalg.solve(U[np.ix_(free, free)], -U[np.ix_(free, rim)] @ q[rim])
    K = M.copy()
    K[0, 0] += 1
    inv = np.linalg.inv(K + np.eye(n) * 1e-9)
    for _ in range(turns):
        a = q[T]
        S = sum(cot[i][:, None, None] * np.einsum("ni,nj->nij", a[:, (i + 1) % 3] - a[:, (i + 2) % 3], X[:, (i + 1) % 3] - X[:, (i + 2) % 3]) for i in range(3))
        c, sn = S[:, 0, 0] + S[:, 1, 1], S[:, 1, 0] - S[:, 0, 1]
        h = np.hypot(c, sn) + 1e-12
        c, sn = c / h, sn / h
        r = np.zeros((n, 2))
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            v = X[:, j] - X[:, k]
            g = cot[i][:, None] * np.stack([c * v[:, 0] - sn * v[:, 1], sn * v[:, 0] + c * v[:, 1]], 1)
            np.add.at(r, T[:, j], g), np.add.at(r, T[:, k], -g)
        r[0] += q[0]
        q = inv @ r
    return q


# ---------------------------------------------------------------- the picture's layout
def texels(uv, size, pad=0.0):
    """Which texel lies in which triangle: (row, column, triangle, place in it)."""
    p = np.asarray(uv, np.float64) * size - 0.5
    lo, hi = np.floor(p.min(1)).astype(int), np.ceil(p.max(1)).astype(int)
    span = (hi - lo + 1).max(1)
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(den) > 1e-10
    out = []
    done = np.zeros(len(p), bool)
    for k in (2, 3, 4, 6, 9, 14, 24, 48, 96, 200, 420, 900, 2100):
        sel = np.flatnonzero(ok & ~done & (span <= k))
        done[sel] = True
        st = max(1, int(3e6 // (k * k)))
        gx, gy = np.meshgrid(np.arange(k), np.arange(k))
        gx, gy = gx.ravel(), gy.ravel()
        for j in range(0, len(sel), st):
            i = sel[j:j + st]
            x, y = lo[i, 0:1] + gx, lo[i, 1:2] + gy
            dn = den[i][:, None]
            u = ((b[i, 1] - c[i, 1])[:, None] * (x - c[i, 0:1]) + (c[i, 0] - b[i, 0])[:, None] * (y - c[i, 1:2])) / dn
            v = ((c[i, 1] - a[i, 1])[:, None] * (x - c[i, 0:1]) + (a[i, 0] - c[i, 0])[:, None] * (y - c[i, 1:2])) / dn
            w = 1 - u - v
            m = (u >= -1e-6 - pad) & (v >= -1e-6 - pad) & (w >= -1e-6 - pad) & (x >= 0) & (y >= 0) & (x < size) & (y < size)
            r, q = np.nonzero(m)
            out.append((y[r, q], x[r, q], i[r], np.stack([u[r, q], v[r, q], w[r, q]], 1)))
    y, x, t, w = (np.concatenate(z) for z in zip(*out))
    return y, x, t, w.astype(F)


def pack(uv, isl, weight, size, pad=3):
    """Every island into one square, as large as they can all be, tallest first on a skyline."""
    ids = np.unique(isl)
    boxes, base = [], {}
    for i in ids:
        f = isl == i
        q = uv[f].reshape(-1, 2).astype(np.float64) * weight[i]
        a = np.linspace(0, np.pi / 2, 31)[:-1]
        a = min(a, key=lambda x: np.ptp(q @ [np.cos(x), np.sin(x)]) * np.ptp(q @ [-np.sin(x), np.cos(x)]))
        q = np.stack([q @ [np.cos(a), np.sin(a)], q @ [-np.sin(a), np.cos(a)]], 1)
        if np.ptp(q[:, 0]) < np.ptp(q[:, 1]):
            q = np.stack([q[:, 1], -q[:, 0]], 1)
        q -= q.min(0)
        base[i] = (f, q)
        boxes.append((i, *q.max(0)))
    boxes.sort(key=lambda b: -b[2])
    lo, hi = 0.0, size / max(max(b[1:]) for b in boxes)
    area = sum(b[1] * b[2] for b in boxes)
    hi = min(hi, size / np.sqrt(area) * 1.05)

    def lay(g):
        sky = np.zeros(size, int)
        put = {}
        for i, w, h in boxes:
            w, h = int(np.ceil(w * g)) + 2 * pad, int(np.ceil(h * g)) + 2 * pad
            best = None
            for ww, hh, turn in ((w, h, 0), (h, w, 1)):
                if ww > size:
                    continue
                win = np.lib.stride_tricks.sliding_window_view(sky, ww).max(1)
                x = int(np.argmin(win))
                y = int(win[x])
                if y + hh <= size and (best is None or y + hh < best[0]):
                    best = (y + hh, x, y, ww, hh, turn)
            if best is None:
                return None
            t, x, y, ww, hh, turn = best
            sky[x:x + ww] = t
            put[i] = (x, y, turn)
        return put
    for _ in range(18):
        g = (lo + hi) / 2
        lo, hi = (g, hi) if lay(g) else (lo, g)
    put = lay(lo)
    out = np.zeros_like(uv, dtype=np.float64)
    for i in ids:
        f, q = base[i]
        x, y, turn = put[i]
        q = q * lo + pad
        if turn:
            q = np.stack([q[:, 1], (q[:, 0].max() + pad) - q[:, 0]], 1)
        out[f] = ((q + [x, y]) / size).reshape(-1, 4, 2)
    return out, lo


def bleed(img, own, n=10):
    """Carries the colour at the edge of every patch out into the gap beside it."""
    own, img = own.copy(), img.copy()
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


def normals(P, Q):
    """Smooth normals, each face weighing by its corner's angle, as Blender and most others do it."""
    T, _, _ = tris(Q)
    N = np.zeros((len(P), 3))
    e = P[T].astype(np.float64)
    fn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-15
    for k in range(3):
        a, b = e[:, (k + 1) % 3] - e[:, k], e[:, (k + 2) % 3] - e[:, k]
        c = (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-15)
        np.add.at(N, T[:, k], fn * np.arccos(np.clip(c, -1, 1))[:, None])
    return unit(N)


def ways(P, T, uv3):
    """How the layout runs over each triangle, as the page's shader works it out: the slope of u, of v, in space."""
    q0, q1 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    s0, s1 = uv3[:, 1] - uv3[:, 0], uv3[:, 2] - uv3[:, 0]
    return q0.astype(np.float64), q1.astype(np.float64), s0.astype(np.float64), s1.astype(np.float64)


def written(n, N, w):
    """The normal n as the picture has to say it, where the net's own smooth normal is N and w is ways() at the texel."""
    q0, q1, s0, s1 = w
    a, b = np.cross(q1, N), np.cross(N, q0)
    T = a * s0[:, :1] + b * s1[:, :1]
    B = a * s0[:, 1:] + b * s1[:, 1:]
    k = 1 / np.sqrt(np.maximum((T * T).sum(1), (B * B).sum(1)) + 1e-30)[:, None]
    face = np.sign((np.cross(q0, q1) * N).sum(1))[:, None]
    M = np.stack([T * k * face, B * k * face, N.astype(np.float64)], 2)
    M += np.eye(3) * 1e-9
    m = np.linalg.solve(M, n.astype(np.float64)[..., None])[..., 0]
    m[:, 2] = np.maximum(m[:, 2], 0.08)
    return unit(m)


def openness(P, N, cloud, n=64, px=0.008, bias=0.011, up=0.35):
    """How much of the sky each point sees past everything in the cloud, from many sides."""
    k = np.arange(n) + 0.5
    z = 1 - 2 * k / n
    a = np.pi * (1 + 5 ** 0.5) * k
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1).astype(F)

    def one(d):
        r = A(0, 0, 1) if abs(d[2]) < 0.9 else A(1, 0, 0)
        X = unit(np.cross(r, d))
        M = np.stack([d, X, np.cross(d, X)]).astype(F)
        q, r = cloud @ M.T, P @ M.T
        lo = q[:, 1:].min(0)
        w = np.floor((q[:, 1:] - lo) / px).astype(np.int32) + 2
        shp = w.max(0) + 4
        dep = np.full(shp, -9e9, F)
        o = np.argsort(q[:, 0], kind="stable")
        dep[w[o, 0], w[o, 1]] = q[o, 0]
        g = (r[:, 1:] - lo) / px + 1.5
        i = np.clip(np.floor(g).astype(np.int32), 0, shp - 2)
        t = np.clip(g - i, 0, 1)
        v = 0
        c = np.clip(N @ d, 0, 1)
        for dy in (0, 1):
            for dx in (0, 1):
                v = v + np.where(dy, t[:, 0], 1 - t[:, 0]) * np.where(dx, t[:, 1], 1 - t[:, 1]) * (dep[i[:, 0] + dy, i[:, 1] + dx] - r[:, 0] < bias + 0.012 * (1 - c))
        c = c * (1 + up * d[2])
        return c, c * v
    tot = got = 0
    for c, v in POOL.map(one, D):
        tot, got = tot + c, got + v
    return got / np.maximum(tot, 1e-6)
