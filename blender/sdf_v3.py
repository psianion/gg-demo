"""Smooth forms from distance functions, in plain numpy: the clay the smooth figures are made of.

A piece is a function field(P) that takes points (N, 3) and gives a dict of named distances (negative inside), one a
material. The piece's surface is where the smallest of them is zero. The same function that shapes a piece also paints
it, so a lip, a nail or a seam is where the shape says it is, to the last pixel of the texture.

    mesh(field, lo, hi, h)     the surface as a mesh of h-sized cells, with its normals
    bake(...)                  the paint of a light mesh's texture, texel by texel, taken from the exact surface

Runs in Blender's own Python with numpy alone, inside the open session or as a plain script beside it.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

F = np.float32
POOL = ThreadPoolExecutor(14)


def A(*v):
    return np.array(v, F)


def norm(v, ax=-1):
    return np.sqrt((v * v).sum(ax))


def unit(v):
    v = np.asarray(v, F)
    return v / (np.sqrt((v * v).sum(-1, keepdims=True)) + 1e-12)


def frame(x, z=(0, 0, 1)):
    """Three axes (rows): x along, z as near the one given as it can be."""
    x = unit(x)
    z = np.asarray(z, F)
    z = unit(z - x * (x @ z))
    return np.stack([x, np.cross(z, x), z]).astype(F)


def rot(axis, deg):
    """Rows are the turned axes: local = (P - c) @ rot.T"""
    a = np.radians(deg)
    x, y, z = unit(axis)
    c, s, t = np.cos(a), np.sin(a), 1 - np.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]], F).T


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- forms
def local(P, c, R=None):
    q = P - np.asarray(c, F)
    return q if R is None else q @ R.T


def ell(P, c, r, R=None):
    q = local(P, c, R)
    r = np.broadcast_to(np.asarray(r, F), (3,))
    k0 = norm(q / r)
    k1 = norm(q / (r * r))
    return np.where(k0 < 0.02, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9)).astype(F)


def along(P, a, b):
    """How far along a to b (0 to 1), and how far from it."""
    a, b = np.asarray(a, F), np.asarray(b, F)
    ab = b - a
    q = P - a
    t = np.clip(q @ ab / (ab @ ab), 0, 1)
    return t, norm(q - t[:, None] * ab)


def cone(P, a, b, ra, rb):
    t, d = along(P, a, b)
    return d - (ra + (rb - ra) * t)


def chain(P, pts, rs, k=0.0):
    d = None
    for i in range(len(pts) - 1):
        e = cone(P, pts[i], pts[i + 1], rs[i], rs[i + 1])
        d = e if d is None else (smin(d, e, k) if k else np.minimum(d, e))
    return d


def curve(pts, n):
    """A smooth line through the points."""
    p = np.asarray(pts, np.float64)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    m = len(p) - 1
    for u in np.linspace(0, m, n):
        i = min(int(u), m - 1)
        t = u - i
        a, b, c, d = q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out, F)


def prof(u, xs, ys):
    """A smooth profile through (xs, ys): no corners where the numbers are."""
    c = curve(np.stack([xs, ys], 1), 160)
    return np.interp(u, np.maximum.accumulate(c[:, 0]), c[:, 1]).astype(F)


def tube(P, pts, r, n=16):
    """A smooth tube along a line; r is one number or one a point. Gives the distance and how far along (0 to 1)."""
    r = np.broadcast_to(np.asarray(r, F), (len(pts),))
    c = curve(np.hstack([np.asarray(pts, F), r[:, None]]), n)
    best, at = None, None
    for i in range(n - 1):
        t, d = along(P, c[i, :3], c[i + 1, :3])
        d = d - (c[i, 3] + (c[i + 1, 3] - c[i, 3]) * t)
        u = (i + t) / (n - 1)
        if best is None:
            best, at = d, u
        else:
            k = d < best
            best, at = np.where(k, d, best), np.where(k, u, at)
    return best, at


def box(P, c, h, r=0.0, R=None):
    q = np.abs(local(P, c, R)) - (np.asarray(h, F) - r)
    return norm(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def torus(P, c, R0, r, R=None, squash=1.0):
    """A ring round the local z."""
    q = local(P, c, R)
    return np.hypot(np.hypot(q[:, 0], q[:, 1]) - R0, q[:, 2] / squash) - r


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def mirror(P):
    Q = P.copy()
    Q[:, 0] = np.abs(Q[:, 0])
    return Q


# ---------------------------------------------------------------- noise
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
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out = out + w * _hash(i + np.array([dx, dy, dz]))
    return out.astype(F)


def spots(P, f, size, seed=0):
    """Round spots scattered through space: 1 in the middle of one, 0 outside."""
    q = P * f + seed * 9.7
    i = np.floor(q)
    best = np.full(len(P), 9.0, F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + np.array([dx, dy, dz])
                c = j + 0.5 + 0.7 * (np.stack([_hash(j + k * 31) for k in (1, 2, 3)], -1) - 0.5)
                best = np.minimum(best, norm(q - c) / (0.5 + _hash(j + 5)))
    return 1 - step(size * 0.6, size, best)


# ---------------------------------------------------------------- the mesh of a field
def parts(fn, P, n=120000):
    """fn over many points, in threads."""
    if len(P) <= n:
        return fn(P)
    got = list(POOL.map(fn, [P[i:i + n] for i in range(0, len(P), n)]))
    if isinstance(got[0], dict):
        return {k: np.concatenate([g[k] for g in got]) for k in got[0]}
    return np.concatenate(got)


def least(L):
    d = None
    for k, v in L.items():
        if k[0] != "_":
            d = v if d is None else np.minimum(d, v)
    return d


def solid(field):
    return lambda P: least(field(P)).astype(F)


def grad(f, P, e):
    D = np.zeros((len(P), 3), F)
    for i in range(3):
        o = np.zeros(3, F)
        o[i] = e
        D[:, i] = parts(f, P + o) - parts(f, P - o)
    return D / (2 * e)


def mesh(field, lo, hi, h, slack=1.7):
    f = solid(field)
    lo, hi = np.asarray(lo, F), np.asarray(hi, F)
    B = 8
    nb = np.maximum(np.ceil((hi - lo) / h / B).astype(int), 1)
    n = nb * B
    g = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing="ij"), -1).reshape(-1, 3)
    c = parts(f, lo + (g * B + (B - 1) / 2).astype(F) * h)
    on = np.abs(c) < B * h * 0.87 * slack
    D = np.repeat(np.repeat(np.repeat(np.where(c.reshape(nb) < 0, F(-1), F(1)), B, 0), B, 1), B, 2)
    cell = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), -1).reshape(-1, 3)
    ga = g[on]
    pts = (ga[:, None, :] * B + cell[None]).reshape(-1, 3)
    D[pts[:, 0], pts[:, 1], pts[:, 2]] = parts(f, lo + pts.astype(F) * h)
    # six tetrahedra a cell: every edge of the surface has exactly two faces, however thin the form is
    S = D < 0
    cnt = np.zeros(n - 1, np.int8)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                cnt += S[dx:n[0] - 1 + dx, dy:n[1] - 1 + dy, dz:n[2] - 1 + dz]
    act = np.argwhere((cnt > 0) & (cnt < 8))
    st = np.array([n[1] * n[2], n[2], 1], np.int64)
    base = act @ st
    d_, s_ = D.ravel(), S.ravel()
    tris = []
    for p in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
        c0 = base
        c1 = c0 + st[p[0]]
        c2 = c1 + st[p[1]]
        T = np.stack([c0, c1, c2, base + st.sum()], 1)
        even = p in ((0, 1, 2), (1, 2, 0), (2, 0, 1))
        code = (s_[T] * np.array([1, 2, 4, 8])).sum(1)
        for bits in range(1, 15):
            r = T[code == bits]
            if not len(r):
                continue
            ins, out = [i for i in range(4) if bits >> i & 1], [i for i in range(4) if not bits >> i & 1]
            e = lambda i, j: np.stack([np.minimum(r[:, i], r[:, j]), np.maximum(r[:, i], r[:, j])], 1)          # noqa: E731,B023
            if len(ins) == 1:
                F_ = [(e(ins[0], out[0]), e(ins[0], out[1]), e(ins[0], out[2]))]
                perm = ins + out
            elif len(out) == 1:
                F_ = [(e(ins[0], out[0]), e(ins[2], out[0]), e(ins[1], out[0]))]
                perm = out + ins
                perm = [perm[0], perm[1], perm[2], perm[3]]
            else:
                q = [e(ins[0], out[0]), e(ins[0], out[1]), e(ins[1], out[1]), e(ins[1], out[0])]
                F_ = [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
                perm = ins + out
            sign = np.linalg.det(np.eye(4)[perm]) * (1 if even else -1)
            for f3 in F_:
                f3 = f3 if sign > 0 else f3[::-1]
                tris.append(np.stack(f3, 1))
    tris = np.concatenate(tris)                                # triangles, corners, the edge's two nodes
    key = tris[..., 0] * int(n[0] * n[1] * n[2]) + tris[..., 1]
    u, inv = np.unique(key.ravel(), return_inverse=True)
    q = inv.reshape(-1, 3)
    na, nb_ = u // int(n[0] * n[1] * n[2]), u % int(n[0] * n[1] * n[2])
    da, db = d_[na], d_[nb_]
    w = np.clip(da / (da - db), 0.04, 0.96)[:, None]
    at = lambda i: np.stack([i // st[0], i // st[1] % n[1], i % n[2]], 1).astype(F)                              # noqa: E731
    co = (lo + (at(na) * (1 - w) + at(nb_) * w) * h).astype(F)
    for _ in range(3):
        d = parts(f, co)
        g_ = grad(f, co, h * 0.5)
        m = (g_ * g_).sum(1)
        co = co - g_ * np.clip(d / np.maximum(m, 0.2), -h * 0.6, h * 0.6)[:, None]
    return co, q, unit(grad(f, co, h * 0.6))


def occlusion(f, P, N, reach, steps=6):
    """How open the surface is to the air round it, 1 open, 0 buried."""
    o, w, tot = 0, 1.0, 0
    for i in range(1, steps + 1):
        s = reach * (i / steps) ** 1.5
        o = o + w * np.clip((s - parts(f, P + N * F(s))) / s, 0, 1.4)
        tot += w
        w *= 0.82
    return np.clip(1 - o / tot, 0, 1)


def bend(f, P, e):
    """How the surface curves at the size e: above 0 on edges, below 0 in creases."""
    s = 0
    for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        s = s + parts(f, P + A(*v) * F(e))
    return s / 6 / e - parts(f, P) / e


# ---------------------------------------------------------------- the texture
def texels(uv, size):
    """Every texel that a triangle of the layout covers: rows, columns, triangle, and its place in the triangle."""
    out = []
    p = uv * size - 0.5
    lo, hi = np.floor(p.min(1)).astype(int), np.ceil(p.max(1)).astype(int)
    lo, hi = np.clip(lo, 0, size - 1), np.clip(hi, 0, size - 1)
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    pad = 0.75
    edge = np.stack([norm(c - b), norm(a - c), norm(b - a)], 1)
    for i in np.flatnonzero(np.abs(den) > 1e-9):
        xs, ys = np.arange(lo[i, 0], hi[i, 0] + 1), np.arange(lo[i, 1], hi[i, 1] + 1)
        x, y = np.meshgrid(xs, ys)
        x, y = x.ravel(), y.ravel()
        u = ((b[i, 1] - c[i, 1]) * (x - c[i, 0]) + (c[i, 0] - b[i, 0]) * (y - c[i, 1])) / den[i]
        v = ((c[i, 1] - a[i, 1]) * (x - c[i, 0]) + (a[i, 0] - c[i, 0]) * (y - c[i, 1])) / den[i]
        w = 1 - u - v
        e = pad * edge[i] / abs(den[i])
        k = (u > -e[0]) & (v > -e[1]) & (w > -e[2])
        if k.any():
            out.append((y[k], x[k], np.full(k.sum(), i), u[k], v[k], w[k]))
    y, x, t, u, v, w = (np.concatenate(z) for z in zip(*out))
    inside = np.minimum(np.minimum(u, v), w)
    o = np.argsort(inside, kind="stable")                      # a texel two triangles claim goes to the one it is in
    y, x, t, u, v, w = (z[o] for z in (y, x, t, u, v, w))
    own = np.full((size, size), -1, np.int64)
    own[y, x] = np.arange(len(y))
    k = own[own >= 0]
    return y[k], x[k], t[k], np.clip(np.stack([u[k], v[k], w[k]], 1), -0.2, 1.2).astype(F)


def spread(img, have, n=10):
    """Carry the colours out over the empty texels, so a small picture of the texture has no seams."""
    img, have = img.copy(), have.copy()
    for _ in range(n):
        s, c = np.zeros_like(img), np.zeros(have.shape, F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            r = np.roll(np.roll(have, dy, 0), dx, 1)
            s += np.roll(np.roll(img, dy, 0), dx, 1) * r[..., None]
            c += r
        new = ~have & (c > 0)
        img[new] = s[new] / c[new][:, None]
        have |= new
    return img, have
