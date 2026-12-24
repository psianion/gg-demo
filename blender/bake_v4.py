"""The layout and the bake: unwraps every piece, packs one picture for the figure, then writes down texel by texel what
the high model has there (where it is, which way it faces, how buried, how it bends), for the normal map and the paint."""
import numpy as np

import base_v4 as b
import sdf_v3 as s
from sdf_v3 import A, F


# ---------------------------------------------------------------- unwrapping
def charts(Q, seams):
    """Faces that hang together without crossing a seam."""
    n = len(Q)
    e, inv = b.edges(Q)
    cut = set(tuple(sorted((int(a), int(c)))) for a, c in seams)
    iscut = np.array([(int(a), int(c)) in cut for a, c in e])
    own = np.arange(n)
    f = np.repeat(np.arange(n), 4)
    k = inv.ravel()
    ok = (k >= 0)
    f, k = f[ok], k[ok]
    ok = ~iscut[k]
    f, k = f[ok], k[ok]
    o = np.argsort(k, kind="stable")
    f, k = f[o], k[o]
    m = k[1:] == k[:-1]
    A1, B1 = f[1:][m], f[:-1][m]
    for _ in range(4000):
        q = own.copy()
        np.minimum.at(q, A1, own[B1])
        np.minimum.at(q, B1, own[A1])
        q = q[q]
        if (q == own).all():
            break
        own = q
    return own


def split(Q, seams):
    """Corners grouped into layout points: a point on a seam has one for each side of it. Returns Q in layout points and
    where each comes from."""
    n = len(Q)
    cut = set(tuple(sorted((int(a), int(c)))) for a, c in seams)
    par = np.arange(n * 4)

    def root(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    at = {}
    for f in range(n):
        for i in range(4):
            a, c = int(Q[f, i]), int(Q[f, (i + 1) % 4])
            if a == c:
                par[root(f * 4 + i)] = root(f * 4 + (i + 1) % 4)
                continue
            key = (a, c) if a < c else (c, a)
            if key in cut:
                continue
            i0, i1 = (f * 4 + i, f * 4 + (i + 1) % 4) if a < c else (f * 4 + (i + 1) % 4, f * 4 + i)
            if key in at:
                par[root(at[key][0])] = root(i0)
                par[root(at[key][1])] = root(i1)
            else:
                at[key] = (i0, i1)
    r = np.array([root(x) for x in range(n * 4)])
    u, inv = np.unique(r, return_inverse=True)
    return inv.reshape(-1, 4), Q.ravel()[u]


def loops(T):
    """The open edges of triangles, as closed lines of points."""
    d = {}
    for t in T:
        for i in range(3):
            a, c = int(t[i]), int(t[(i + 1) % 3])
            if (c, a) in d:
                del d[(c, a)]
            else:
                d[(a, c)] = 1
    nxt = {}
    for a, c in d:
        nxt.setdefault(a, []).append(c)
    out = []
    while nxt:
        a = next(iter(nxt))
        line = [a]
        while True:
            c = nxt[line[-1]].pop()
            if not nxt[line[-1]]:
                del nxt[line[-1]]
            if c == line[0] or c not in nxt:
                break
            line.append(c)
        out.append(line)
    return out


def flatten(P, T, turns=40, w=None, start=None):
    """Lays triangles flat with as little stretch as can be: first a net pinned to a circle, then as rigid as possible."""
    n = n0 = len(P)
    bl = loops(T)
    if start is not None and len(bl) > 1:                                                        # holes are filled for the while, so their edges cannot cross
        size = [np.linalg.norm(np.diff(P[x + x[:1]], axis=0), axis=1).sum() for x in bl]
        P, start, T = np.asarray(P), np.asarray(start, np.float64), np.asarray(T)
        for i, x in enumerate(bl):
            if i == int(np.argmax(size)):
                continue
            P, start = np.vstack([P, P[x].mean(0)]), np.vstack([start, start[x].mean(0)])
            w = None if w is None else np.append(w, w[x].mean())
            T = np.vstack([T, [(x[(k + 1) % len(x)], x[k], len(P) - 1) for k in range(len(x))]])
        n = len(P)
        bl = [bl[int(np.argmax(size))]]
    if not bl:
        raise ValueError("a closed piece has no edge to open at")
    L = [sum(np.linalg.norm(P[a] - P[c]) for a, c in zip(x, x[1:] + x[:1])) for x in bl]
    rim = bl[int(np.argmax(L))]
    e = P[T]
    l0, l1, l2 = (np.linalg.norm(e[:, i] - e[:, j], axis=1) + 1e-9 for i, j in ((1, 2), (2, 0), (0, 1)))
    if w is not None:                                                                            # how large each point's surroundings are wanted
        g = w[T].mean(1)
        l0, l1, l2 = l0 * g, l1 * g, l2 * g
    # each triangle laid flat by itself
    x2 = (l2 ** 2 + l1 ** 2 - l0 ** 2) / (2 * l2)
    y2 = np.sqrt(np.maximum(l1 ** 2 - x2 ** 2, 1e-12))
    X = np.stack([np.stack([l2 * 0, l2 * 0], 1), np.stack([l2, l2 * 0], 1), np.stack([x2, y2], 1)], 1)
    ar = np.maximum(l2 * y2 / 2, 1e-12)
    cot = []
    for i in range(3):
        a, c = X[:, (i + 1) % 3] - X[:, i], X[:, (i + 2) % 3] - X[:, i]
        cot.append(np.clip((a * c).sum(1) / (2 * ar), 0.04, 12))
    M = np.zeros((n, n))
    U = np.zeros((n, n))
    for i in range(3):
        a, c, w = T[:, (i + 1) % 3], T[:, (i + 2) % 3], cot[i]
        for p, q in ((a, c), (c, a)):
            np.add.at(M, (p, q), -w), np.add.at(M, (p, p), w)
            np.add.at(U, (p, q), -1.0), np.add.at(U, (p, p), 1.0)
    # the net
    d = np.array([0] + [np.linalg.norm(P[a] - P[c]) for a, c in zip(rim, rim[1:] + rim[:1])])
    t = np.cumsum(d)[:-1] / d.sum() * 2 * np.pi
    pin = np.array(rim)
    q = np.zeros((n, 2))
    R = np.sqrt(ar.sum() / np.pi)
    q[pin] = np.stack([np.cos(t), np.sin(t)], 1) * R
    free = np.setdiff1d(np.arange(n), pin)
    if len(free):
        q[free] = np.linalg.solve(U[np.ix_(free, free)], -U[np.ix_(free, pin)] @ q[pin])
    a = q[T]
    if np.median((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])) < 0:
        q[:, 0] *= -1
    if start is not None:
        q = np.asarray(start, np.float64).copy()
        a = q[T]
        if np.median((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])) < 0:
            q[:, 0] *= -1
    K = M + np.eye(n) * 1e-9 * np.trace(M) / n
    K[0, 0] += M[0, 0]
    inv = np.linalg.inv(K)
    for _ in range(turns):
        a = q[T]
        S = np.zeros((len(T), 2, 2))
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            S += cot[i][:, None, None] * np.einsum("ni,nj->nij", a[:, j] - a[:, k], X[:, j] - X[:, k])
        # the turn nearest to S (never a flip)
        c, sn = S[:, 0, 0] + S[:, 1, 1], S[:, 1, 0] - S[:, 0, 1]
        h = np.hypot(c, sn) + 1e-12
        c, sn = c / h, sn / h
        r = np.zeros((n, 2))
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            v = X[:, j] - X[:, k]
            g = cot[i][:, None] * np.stack([c * v[:, 0] - sn * v[:, 1], sn * v[:, 0] + c * v[:, 1]], 1)
            np.add.at(r, T[:, j], g), np.add.at(r, T[:, k], -g)
        r[0] += M[0, 0] * q[0]
        if start is None:
            q = inv @ r
            continue
        new = inv @ r                                                                             # opened out by hand: it may ease, never fold
        for k in (1.0, 0.5, 0.25, 0.1, 0.04):
            c_ = q + k * (new - q)
            if flips(c_, T) <= flips(q, T):
                q = c_
                break
        else:
            break
    return q[:n0]


def flips(q, T):
    t = q[T]
    x = (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])
    return int(min((x <= 1e-9).sum(), (x >= -1e-9).sum()))


def untangle(q, T, turns=160):
    """Where a layout still folds over itself, its points there go between their neighbours until it lies flat."""
    n = len(q)
    a = np.concatenate([T[:, i] for i in (0, 1, 2, 0, 1, 2)])
    c = np.concatenate([T[:, i] for i in (1, 2, 0, 2, 0, 1)])
    cnt = np.bincount(a, minlength=n).clip(1)[:, None]
    rim = np.zeros(n, bool)
    for l in loops(T):
        rim[l] = True

    def bad():
        t = q[T]
        x = (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])
        x = x * np.sign(np.median(x))
        return x < 0.02 * np.median(x)
    for k in range(turns):
        f = bad()
        if not f.any() or f.sum() > len(T) * 0.3:
            break
        m = np.zeros(n, bool)
        m[T[f]] = True
        for _ in range(1 + (40 < k < 80)):
            m[T[m[T].any(1)]] = True
        av = np.stack([np.bincount(a, q[c, i], n) for i in range(2)], 1) / cnt
        m &= ~rim if k < 80 else True
        q[m] += 0.6 * (av[m] - q[m])
    return q


def boxed(P, Q):
    """Small hard pieces: every side seen from its own front."""
    e = P[Q]
    n = np.cross(e[:, 2] - e[:, 0], e[:, 3] - e[:, 1])
    tri = Q[:, 3] == Q[:, 2]
    n[tri] = np.cross(e[tri, 1] - e[tri, 0], e[tri, 2] - e[tri, 0])
    ax = np.abs(n).argmax(1)
    sg = np.sign(n[np.arange(len(n)), ax])
    side = ax * 2 + (sg > 0)
    i, j = np.array([1, 0, 0])[ax], np.array([2, 2, 1])[ax]
    k = np.arange(len(Q))[:, None]
    m = np.arange(4)[None]
    uv = np.stack([e[k, m, i[:, None]], e[k, m, j[:, None]]], -1)
    return uv, side


def unwrap(p, hard=False, w=None, start=None):
    """The piece's layout in its own measure (metres of cloth to one), and which island each face is in."""
    P, Q = p.P.astype(np.float64), p.Q
    if hard:
        uv, side = boxed(P, Q)
        e, inv = b.edges(Q)
        own = np.zeros(len(Q), int)
        seams = []
        near = {}
        for f in range(len(Q)):
            for i in range(4):
                if inv[f, i] >= 0:
                    near.setdefault(int(inv[f, i]), []).append(f)
        for k, fs in near.items():
            if len(fs) == 2 and side[fs[0]] != side[fs[1]]:
                seams.append(tuple(e[k]))
        return uv, charts(Q, seams)
    own = charts(Q, p.seams)
    uv = np.zeros((len(Q), 4, 2))
    for c in np.unique(own):
        f = np.flatnonzero(own == c)
        q, src = split(Q[f], p.seams)
        T = b.tris(q)
        good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        flat = flatten(P[src], T[good], 40 if w is None else 400, None if w is None else w[src], None if start is None else first(q, start[f]))
        uv[f] = (untangle(flat, T[good]) if start is None else flat)[q]
    return uv, own


def first(q, v):
    """A value for each layout point from the corners it is made of."""
    out = np.zeros((int(q.max()) + 1, v.shape[-1]))
    out[q.ravel()] = v.reshape(-1, v.shape[-1])
    return out


def folded(uv, Q):
    """How many triangles of a layout lie the wrong way up."""
    t = b.tris(Q, uv)[1]
    d, e = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    a = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    return int(min((a < -1e-12).sum(), (a > 1e-12).sum()))


def pack(isl, size=1024, pad=5, grid=256):
    """Islands (lists of layout triangles with a weight) into one square: each laid down where it first fits, as large
    as they all can be. Returns scale, and turn and place for each."""
    ar = []
    base = []
    for t in isl:
        q = t.reshape(-1, 2)
        a = np.linspace(0, np.pi / 2, 31)[:-1]
        w = [np.ptp(q @ np.array([np.cos(x), np.sin(x)])) * np.ptp(q @ np.array([-np.sin(x), np.cos(x)])) for x in a]
        x = a[int(np.argmin(w))]
        R = np.array([[np.cos(x), -np.sin(x)], [np.sin(x), np.cos(x)]])
        z = t @ R
        z = z - z.reshape(-1, 2).min(0)
        base.append((R, t @ R, z))
        ar.append(b.area2(t).sum() / 2)
    order = np.argsort(-np.array([np.prod(np.ptp(z.reshape(-1, 2), axis=0)) for _, _, z in base]))
    top = np.sqrt(1 / sum(ar))
    pd = pad / size
    for k in np.concatenate([np.linspace(0.93, 0.55, 39), [0.5, 0.45, 0.4]]):
        g = top * k
        full = np.zeros((grid, grid), bool)
        put = {}
        for i in order:
            z = base[i][2] * g
            best = None
            for turn in (0, 1):
                y = np.stack([-z[..., 1], z[..., 0]], -1) if turn else z
                y = y - y.reshape(-1, 2).min(0) + pd
                w = np.ceil((y.reshape(-1, 2).max(0) + pd) * grid).astype(int)
                if (w > grid).any():
                    continue
                m = np.zeros((w[1], w[0]), bool)
                r, c, _, _ = b.texels(y, grid)
                k_ = (r < w[1]) & (c < w[0])
                m[r[k_], c[k_]] = True
                for v in y.reshape(-1, 2)[:: max(1, len(y) // 400)]:
                    m[min(int(v[1] * grid), w[1] - 1), min(int(v[0] * grid), w[0] - 1)] = True
                n = int(np.ceil(pd * grid)) + 1
                mm = m.copy()
                for dy in range(-n, n + 1):
                    for dx in range(-n, n + 1):
                        if dx * dx + dy * dy <= n * n + 1:
                            mm |= np.roll(m, (dy, dx), (0, 1))
                fa = np.fft.rfft2(full.astype(np.float32))
                fb = np.fft.rfft2(mm.astype(np.float32), (grid, grid))
                hit = np.fft.irfft2(fa * np.conj(fb), (grid, grid)) > 0.5
                hit[grid - w[1] + 1:], hit[:, grid - w[0] + 1:] = True, True
                free = np.argwhere(~hit)
                if len(free):
                    q = free[np.argmin(free[:, 0] * 1.0 + free[:, 1] * 0.35)]
                    sc = q[0] + w[1] + 0.35 * q[1]
                    if best is None or sc < best[0]:
                        best = (sc, turn, q, mm, y)
            if best is None:
                break
            _, turn, q, mm, y = best
            full[q[0]:q[0] + mm.shape[0], q[1]:q[1] + mm.shape[1]] |= mm
            put[i] = y + np.array([q[1], q[0]]) / grid
        if len(put) == len(isl):
            return g, [put[i] for i in range(len(isl))]
    raise ValueError("no room")


# ---------------------------------------------------------------- light and bend
def openness(P, N, cloud, Nc, box, n=72, px=0.0062, bias=0.007, up=0.0):
    """How much of the sky each point sees, by looking at the whole figure from many sides (a depth picture of each).
    up: how much more the sky above counts."""
    k = np.arange(n) + 0.5
    z = 1 - 2 * k / n
    a = np.pi * (1 + 5 ** 0.5) * k
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1).astype(F)
    tot, got = np.zeros(len(P), F), np.zeros(len(P), F)

    def one(d):
        M = s.frame(d)
        q = cloud @ M.T
        w = np.floor((q[:, 1:] - q[:, 1:].min(0)) / px).astype(np.int32) + 2
        shp = w.max(0) + 4
        key = w[:, 0] * shp[1] + w[:, 1]
        dep = np.full(int(shp[0] * shp[1]), -9e9, F)
        o = np.argsort(q[:, 0], kind="stable")
        dep[key[o]] = q[o, 0]                                                                 # the last written is the nearest to the light
        dep = dep.reshape(shp[0], shp[1])
        r = P @ M.T
        g = (r[:, 1:] - q[:, 1:].min(0)) / px + 2 - 0.5
        i = np.floor(g).astype(np.int32)
        t = g - i
        i = np.clip(i, 0, shp - 2)
        v = 0
        for dy in (0, 1):
            for dx in (0, 1):
                e = dep[i[:, 0] + dy, i[:, 1] + dx]
                v = v + (np.where(dy, t[:, 0], 1 - t[:, 0]) * np.where(dx, t[:, 1], 1 - t[:, 1])) * (e - r[:, 0] < bias + 0.004 * (1 - np.clip(N @ d, 0, 1)) * 3)
        c = np.clip(N @ d, 0, 1) * (1 + up * d[2])
        return c, c * v
    for c, v in s.POOL.map(one, D):
        tot += c
        got += v
    return got / np.maximum(tot, 1e-6)


def bends(P, Q, N, steps=(1, 5, 18)):
    """How the surface turns at each point, at three sizes: above 0 on ridges, below 0 in creases, about -1 to 1."""
    a = np.concatenate([Q[:, k] for k in range(4)] + [Q[:, (k + 1) % 4] for k in range(4)])
    c = np.concatenate([Q[:, (k + 1) % 4] for k in range(4)] + [Q[:, k] for k in range(4)])
    m = a != c
    a, c = a[m], c[m]
    n = len(P)
    cnt = np.bincount(a, minlength=n).clip(1).astype(F)
    av = lambda v: (np.bincount(a, v[c], n) / cnt).astype(F)                                     # noqa: E731
    d = P[c] - P[a]
    l = np.sqrt((d * d).sum(1)) + 1e-9
    h = -(np.bincount(a, (d * N[a]).sum(1) / l ** 2, n) / cnt).astype(F)                        # one over the radius, half
    out = []
    v, done = np.clip(h, -400, 400), 0
    e, inv = b.edges(Q)
    one = np.bincount(inv[inv >= 0].ravel(), minlength=len(e)) == 1                              # an open edge says nothing about the form
    rim = np.zeros(n, bool)
    rim[e[one].ravel()] = True
    ok = (~rim).astype(F)
    w = np.bincount(a, ok[c], n)
    v = np.where(rim, np.bincount(a, v[c] * ok[c], n) / np.maximum(w, 1), v).astype(F)
    for st in steps:
        while done < st:
            v = 0.5 * v + 0.5 * av(v)
            done += 1
        out.append(v.copy())
    return np.stack(out, 1)
