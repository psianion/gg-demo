"""What the three still wear and carry: an iron cap and a belt with a torn tabard; a torn cowl and a rope; a sackcloth
kilt, a bandage and the arrow that did for the third. Each is its own piece, laid outside the bones, with a thickness
at every edge."""
import numpy as np

import skel_net_v4 as k
from skel_form_v4 import Part, shaft
from skel_net_v4 import A, F, Line, box, ell, noise, seam, smax, smin, spots, step, unit

TAU = 2 * np.pi


def sheet(name, bone, S, cols, rows, colour, thick=0.011, around=True, dense=0.8, inner=0.45, **more):
    """Cloth: S(u, v) gives its outer face, u round it, v from the top (0) to the hem (1). Its back is the same face
    moved in by its thickness; the hem between them is a face of its own."""
    e = 0.004

    def frame(u, v):
        p = S(u, v)
        du, dv = S(u + e, v) - S(u - e, v), S(u, v + e) - S(u, v - e)
        n = unit(np.cross(dv, du))
        return p, n
    sg = 1.0
    g = np.linspace(0, 1, 9)
    U, V = np.meshgrid(g[:-1], np.linspace(0.1, 0.9, 5))
    p, n = frame(U.ravel().astype(F), V.ravel().astype(F))
    c = p.mean(0)
    way = more.pop("out", None)
    if ((n * (A(*way) if way else (p - c) * A(1, 1, 0.2))).sum(1)).mean() < 0:
        sg = -1.0

    def face(par, side):
        """Where the cloth is at (u, v) on its outer (0) or inner (1) face or its hem (2), and which way it faces."""
        u, v = par[:, 0], np.clip(par[:, 1], 0, 1)
        p, n = frame(u, v)
        n = n * sg
        w = par[:, 2:3]
        p = p - n * thick * np.where(side == 1, 1.0, np.where(side == 2, w[:, 0], 0.0))[:, None]
        dv = unit(S(u, v + e) - S(u, v - e))
        n = np.where((side == 1)[:, None], -n, np.where((side == 2)[:, None], dv, n))
        return p, unit(n)
    us = np.arange(cols + 1) / cols
    nc = cols if around else cols + 1
    P, Q, uv, isl, par, sid = [], [], [], [], [], []
    base = 0

    def grid(vs, side, w=None):
        nonlocal base
        w = np.zeros(len(vs)) if w is None else w
        pr = np.array([[u, v, x] for v, x in zip(vs, w) for u in us], F)
        q, _ = face(pr, np.full(len(pr), side))
        q = q.reshape(len(vs), cols + 1, 3)
        wide = np.concatenate([[0], np.cumsum(k.norm(np.diff(q, axis=1)).max(0))])
        tall = np.concatenate([[0], np.cumsum(k.norm(np.diff(q, axis=0)).mean(1))])
        P.append(q[:, :nc].reshape(-1, 3))
        for i in range(len(vs) - 1):
            for j in range(cols):
                a, b = j, (j + 1) % nc
                f = [base + i * nc + a, base + i * nc + b, base + (i + 1) * nc + b, base + (i + 1) * nc + a]
                t = [[wide[j], tall[i]], [wide[j + 1], tall[i]], [wide[j + 1], tall[i + 1]], [wide[j], tall[i + 1]]]
                r = [[us[j], vs[i], w[i]], [us[j + 1], vs[i], w[i]], [us[j + 1], vs[i + 1], w[i + 1]], [us[j], vs[i + 1], w[i + 1]]]
                fn = np.cross(q[i, j + 1] - q[i, j], q[i + 1, j] - q[i, j])
                nn = face(np.array([r[0]], F) * 0.5 + np.array([r[2]], F) * 0.5, np.array([side]))[1][0]
                d = 1 if fn @ nn > 0 else -1
                Q.append(f[::d]), uv.append(t[::d]), par.append(r[::d]), isl.append(side), sid.append(side)
        base += len(vs) * nc
    vs = np.linspace(0, 1, rows + 1)
    grid(vs, 0)
    grid(np.array([1 - inner, 1.0]) if inner < 0.99 else np.linspace(0, 1, 3), 1)
    grid(np.array([1.0, 1.0]), 2, np.array([0.0, 1.0]))
    net = k.Net(np.concatenate(P), Q, uv, isl)
    p = Part(name, bone, None, net, "cloth", (), dense, 0.01, face=face, par=np.array(par, F), side=np.array(sid), colour=colour, **more)
    return p


def loop(pts, r, rb=None, ref=(0, 0, 1), n=60):
    """A closed line."""
    c = k.curve(np.array(pts + pts[:3], float), 40 * (len(pts) + 2) + 1)[40 * 0:]
    m = len(pts)
    seg = 40 * (m + 2) / (m + 2)
    a, b = int(seg * 1), int(seg * (m + 1))
    q = c[a:b + 1]
    i = np.linspace(0, len(q) - 1, n).round().astype(int)
    return Line(q[i], r, rb, ref, n)


def hoop(name, bone, pts, r, rb, f_more, sides, segs, stuff, colour=None, ref=(0, 0, 1), dense=0.8, phase=0.125, **more):
    L = loop(pts, r, rb, ref)

    def f(P):
        d, u = L.round(P)
        return f_more(P, d, u, L)
    net = k.tube(f, L, np.linspace(0, 1, segs + 1), sides, (0, 0), phase, 0.05)
    return Part(name, bone, f, net, stuff, (), dense, 0.012, colour=colour, line=L, **more)


def ring(rx, ry, cy, z, m=12, dip=0.0):
    return [(rx * np.sin(a), cy - ry * np.cos(a), z - dip * np.cos(a)) for a in np.arange(m) / m * TAU]


def rope(name, bone, pts, r, segs=14, twists=52, **more):
    def twist(P, d, u, L):
        c, s, b, t, _ = L.at(u)
        q = P - c
        a = np.arctan2((q * b).sum(1), (q * s).sum(1))
        w = np.cos(a * 2 + u * twists * TAU / 2 * 2)
        return d + r * 0.20 * (0.5 - 0.5 * w) ** 2 + 0.001 * (noise(P, 130, 4) - 0.5)
    return hoop(name, bone, pts, r, r, twist, 5, segs, "rope", "#8f7748", dense=0.9, **more)


# ---------------------------------------------------------------- the guard
def cap():
    """An iron cap, too big for him now, pushed back off the brow: a banded rim, a ridge over the crown, a dent and a cut."""
    R = (k.rot((1, 0, 0), -12) @ k.rot((0, 1, 0), -5)).astype(F)                                        # tipped back and a little to one side
    C = A(0, 0.046, 1.712)
    rad = A(0.302, 0.360, 0.262)
    low = -0.030
    cutl = [(0.12, -0.235, 0.115), (0.19, -0.165, 0.145), (0.245, -0.07, 0.120)]

    def f(P):
        q = (P - C) @ R.T
        d = ell(q, (0, 0, 0), rad)
        d = d + 0.022 * np.exp(-(((q[:, 0] + 0.17) / 0.055) ** 2 + ((q[:, 1] + 0.17) / 0.06) ** 2 + ((q[:, 2] - 0.125) / 0.055) ** 2))      # the dent
        h = q[:, 2] - low
        d = d - 0.011 * step(0.058, 0.052, h)                                                         # the band
        d = d - 0.008 * step(0.022, 0.017, np.abs(q[:, 0])) * step(0.05, 0.06, h)                     # the ridge
        a = np.arctan2(q[:, 0], -q[:, 1])
        for s in np.arange(12) / 12 * TAU + 0.26:
            c = np.array([np.sin(s) * rad[0], -np.cos(s) * rad[1], low + 0.028]) * 1.0
            g = k.norm(q - np.array([c[0] * 1.032, c[1] * 1.032, c[2]], F))
            d = d - 0.008 * step(0.0145, 0.006, g)
        for s in (-1, 1):
            for y in (-0.22, -0.10, 0.05, 0.19):
                z = rad[2] * np.sqrt(max(0.0, 1 - (y / rad[1]) ** 2))
                d = d - 0.004 * step(0.008, 0.003, k.norm(q - A(s * 0.011, y * 1.02, z * 1.03)))
        d = d + 0.008 * seam(q, cutl, 0.0045, 0.002, 40, 2) - 0.003 * seam(q, cutl, 0.013, 0.002, 40, 2)
        d = d + 0.0035 * (noise(P, 17, 5) - 0.5) + 0.0016 * spots(P, 55, 0.45, 3) * step(0.45, 0.6, noise(P, 9, 6))
        inner = ell(q, (0, 0, 0), rad - 0.020)
        bite = 0.006 * noise(P, 38, 9) * step(0.55, 0.75, noise(P, 9, 12))
        d = smax(d, low + bite - q[:, 2], 0.004)
        return smax(d, -inner, 0.004) if False else d
    n = 14
    a = np.arange(n) / n * TAU
    rows = []
    for z, g in ((low + 0.004, 0.86), (low + 0.0015, 0.985), (low + 0.005, 1.03), (low + 0.052, 1.03), (low + 0.060, 1.0), (0.125, 1.0), (0.195, 1.0)):
        s = np.sqrt(max(0.05, 1 - (z / rad[2]) ** 2)) * g
        p = np.stack([np.sin(a) * rad[0] * s, -np.cos(a) * rad[1] * s, np.full(n, z)], 1).astype(F)
        if g >= 1.0:
            o = np.stack([p[:, 0] * 0.3, p[:, 1] * 0.3, p[:, 2] * (0.98 if z > 0.1 else 1)], 1)
            p = (k.cast(f, o @ R + C, (p - o) @ R, 0.4, True) - C) @ R.T
        rows.append(p @ R + C)
    top = k.cast(f, C[None], (A(0, 0, 1) @ R)[None], 0.4, True)[0]
    net = k.strip(rows, (None, top))
    # laid flat from above, so the crown is not pinched
    q = (net.P - C) @ R.T
    pol = np.arccos(np.clip(unit(q / rad)[:, 2], -1, 1))
    idx = np.arange(len(net.P))
    row = np.where(idx < len(rows) * n, idx // n, len(rows))
    dist = np.concatenate([np.cumsum([0] + [float(k.norm(rows[i + 1] - rows[i]).mean()) for i in range(len(rows) - 1)][::-1])[::-1] + 0.20, [0]])
    an = np.arctan2(q[:, 0], -q[:, 1])
    flat = np.stack([np.sin(an) * dist[row] * 1.0, np.cos(an) * dist[row]], 1)
    del pol
    band = (net.Q < 5 * n).all(1) & ((net.Q // n).max(1) <= 4)                                          # rim and band keep their strip
    net.uv = np.where(band[:, None, None], net.uv, flat[net.Q]).astype(F)
    net.isl = np.where(band, 0, 1)
    return Part("cap", "head", f, net, "iron", (), 1.0, 0.018, colour="#6d7076", inside=lambda P: step(0.0, 0.02, low + 0.002 - ((P - C) @ R.T)[:, 2]) * 0)


def belt(K):
    pts = ring(0.218 * K["hips"], 0.150, 0.032, 0.592, dip=0.016)

    def f(P, d, u, L):
        c, s, b, t, _ = L.at(u)
        v = ((P - c) * b).sum(1)
        d = d + 0.0022 * np.exp(-((np.abs(v) - 0.0165) / 0.0020) ** 2) + 0.0018 * np.exp(-((np.abs(v) - 0.0125) / 0.0014) ** 2) * (0.5 + 0.5 * np.cos(u * 150 * TAU))
        d = d + 0.003 * (noise(P, 40, 3) - 0.5) + 0.0035 * seam(P, [(0.19, -0.06, 0.575), (0.205, -0.03, 0.60)], 0.003, 0.004, 80, 2)
        return d
    b = hoop("belt", "hips", pts, 0.0075, 0.0235, f, 4, 16, "leather", "#5d3b26", dense=1.0)
    M = A(0.0, 0.032 - 0.150 - 0.012, 0.592 - 0.016)

    def fb(P):
        q = P - M
        d = box(q, (0, 0, 0), (0.036, 0.0075, 0.031), 0.005)
        d = smax(d, -box(q, (0.003, 0, 0), (0.0225, 0.05, 0.0185), 0.004), 0.003)
        d = np.minimum(d, box(q, (0, -0.004, 0.0), (0.031, 0.0045, 0.0045), 0.003))
        return d + 0.0014 * (noise(P, 60, 4) - 0.5)
    rim = [(-0.036, -0.026), (-0.031, -0.031), (0.031, -0.031), (0.036, -0.026), (0.036, 0.026), (0.031, 0.031), (-0.031, 0.031), (-0.036, 0.026)]
    # a plain block: the opening is in the pictures
    fk = lambda P: box(P - M, (0, 0, 0), (0.036, 0.0075, 0.031), 0.005)                                # noqa: E731
    net = k.disc(fk, M, (1, 0, 0), (0, 0, 1), rim, (0.93,), None, 0.05, True)
    hole = lambda P: step(0.002, -0.003, box(P - M, (0.003, 0, 0), (0.0225, 0.05, 0.0185), 0.004)) * step(-0.002, 0.004, (P - M)[:, 1] * 1 + 0.0065 + 0.0)     # noqa: E731
    del hole
    fb2 = lambda P: smin(fb(P), smax(fk(P), -(P - M)[:, 1] - 0.0015, 0.002), 0.001)                    # noqa: E731
    return [b, Part("buckle", "hips", fb2, net, "iron", (), 1.5, 0.010, colour="#8a7a55")]


def panel(name, K, front, colour, wide, long, seed, tails=3, x0=0.0):
    """A torn strip of cloth hung over a belt, before or behind."""
    s = -1.0 if front else 1.0
    y0 = 0.032 + s * (0.150 + 0.002)
    r = np.random.default_rng(seed)
    cut = r.uniform(0.55, 1.0, 9)
    cut[r.integers(0, 9)] = 0.42

    def S(u, v):
        x = (u - 0.5) * 2
        L = np.interp(u, np.linspace(0, 1, 9), cut) * long
        w = wide * (1 - 0.10 * v + 0.05 * np.sin(v * 5 + seed))
        z = 0.606 - (0.016 if front else -0.016) - v * L
        fold = 0.011 * np.sin(u * TAU * 1.6 + seed + v * 1.2) * step(0.02, 0.5, v) + 0.006 * np.sin(u * TAU * 3.4 + seed * 2) * step(0.1, 0.9, v)
        bow = 0.055 * x * x * wide / 0.1
        y = y0 - s * bow + s * (0.012 + 0.030 * step(0.0, 0.35, v) - 0.012 * v) + s * fold
        return np.stack([x0 + x * w, y, z], 1).astype(F)
    return sheet(name, "hips", S, 9, 4, colour, 0.008, False, inner=1.0, out=(0, s, 0), torn=True)


# ---------------------------------------------------------------- the tall one
def cowl(K):
    """A hood that has slipped back and lies round the neck, its hem in rags over the collarbones."""
    r = np.random.default_rng(12)
    rag = np.concatenate([r.uniform(-1, 1, 22)])
    rag = np.append(rag, rag[0])

    def S(u, v):
        u = u % 1.0
        a = u * TAU                                                                                    # 0 ahead, a quarter his left
        s, c = np.sin(a), np.cos(a)
        ry = np.where(c > 0, 0.200, 0.168)
        prof_r = np.interp(v, [0, 0.12, 0.30, 0.62, 1.0], [0.52, 0.60, 0.78, 1.05, 1.17])
        prof_z = np.interp(v, [0, 0.12, 0.30, 0.62, 1.0], [1.180, 1.222, 1.226, 1.186, 1.110])
        side = np.abs(s) ** 3
        hang = (0.055 + 0.085 * np.maximum(-c, 0) ** 2 + 0.020 * np.maximum(c, 0) ** 2) * (1 - side) - 0.012 * side
        z = prof_z - hang * step(0.55, 1.0, v) - 0.050 * np.maximum(c, 0) * step(0.32, 0.08, v)
        z = z + 0.030 * np.interp(u, np.linspace(0, 1, 23), rag) * step(0.7, 1.0, v) * (1 - 0.6 * side)
        fold = 0.012 * np.sin(a * 5 + 1.0 + 3.5 * v) * step(0.05, 0.4, v) + 0.007 * np.sin(a * 11 + 2.0 - 2 * v) * step(0.3, 0.9, v)
        roll = 0.010 * np.sin(v * 16 + np.sin(a * 2) * 1.6) * step(0.5, 0.25, v)
        R = prof_r + (fold + roll) / 0.2
        return np.stack([0.247 * R * s, 0.036 - ry * R * c - 0.010 * np.maximum(c, 0), z], 1).astype(F)
    return sheet("cowl", "chest", S, 18, 5, "#5c6e80", 0.013, True, inner=0.55, torn=True)


# ---------------------------------------------------------------- the small one
SHOT = (np.array([0.135, -0.055, 1.882]), unit(np.array([0.60, 0.12, 0.79])))


def arrow():
    e, w = SHOT
    a, b = e - w * 0.06, e + w * 0.275
    X = unit(np.cross(w, (0, 0, 1)))
    sh = shaft("arrow", "head", [a, (a + b) / 2, b], 0.0085, us=(0.0, 0.98), n=5, caps=(0, 1), ref=X, grain=1.6, stuff="wood", joints=(), seed=5)
    sh.more["colour"] = "#7d5a38"
    out = [sh]
    for i in range(3):
        t = i / 3 * TAU + 0.5
        n = np.cos(t) * X + np.sin(t) * np.cross(w, X)
        nx = np.cross(w, n)

        def S(u, v, n=n, i=i):
            nick = 0.004 * np.sin(u * 23 + i) * v + 0.012 * step(0.10, 0.0, np.abs(u - 0.62 + 0.2 * i)) * step(0.6, 1, v)
            h = (0.030 * step(-0.15, 0.45, u) * step(1.10, 0.92, u) - nick) * v
            return (b - w * 0.115 + u[:, None] * w * 0.105 + n * (0.006 + h)[:, None] + w * 0.012 * v[:, None]).astype(F)
        p = sheet(f"feather{i}", "head", S, 3, 1, ("#b9ab92", "#b9ab92", "#8c4436")[i], 0.003, False, dense=1.0, inner=1.0, out=tuple(nx))
        p.stuff = "feather"
        out.append(p)
    return out


def kilt(K):
    """Sackcloth wound round the hips and tied with a rope, worn through in places."""
    r = np.random.default_rng(31)
    m = 20
    rag = r.uniform(0.62, 1.05, m)
    rag[4], rag[13] = 0.40, 0.48
    rag = np.append(rag, rag[0])
    h = K["hips"]

    def S(u, v):
        u = u % 1.0
        a = u * TAU
        s, c = np.sin(a), np.cos(a)
        L = np.interp(u, np.linspace(0, 1, m + 1), rag) * 0.215
        flare = 1 + 0.42 * step(0.12, 0.6, v) + 0.06 * v - 0.05 * step(0.04, 0.13, v) * step(0.26, 0.15, v)
        fold = (0.014 * np.sin(a * 6 + 0.7 + v) + 0.008 * np.sin(a * 13 + 2.2)) * step(0.05, 0.7, v)
        z = 0.632 - L * v - 0.014 * c
        return np.stack([(0.206 * h * flare * (1 - 0.06 * step(0.1, 0.8, v)) + fold) * s, 0.032 - (0.143 * flare + fold) * c, z], 1).astype(F)

    def bone(P):
        side = step(0.10, 0.20, np.abs(P[:, 0])) * step(0.575, 0.44, P[:, 2]) * 0.45
        return {"hips": 1 - side, "upperleg.l": side * (P[:, 0] > 0), "upperleg.r": side * (P[:, 0] <= 0)}
    return sheet("kilt", bone, S, 20, 4, "#8b7350", 0.011, True, inner=0.6, torn=True, weave=0.55)


def bandage(K):
    """Wound round the right forearm: both bones in one wrap."""
    L = Line([(-0.560, 0.004, 1.107), (-0.605, 0.002, 1.107), (-0.655, 0.002, 1.108)], [0.043, 0.042, 0.044], [0.025, 0.024, 0.026], (0, 0, 1), 12)

    def f(P):
        d, u = L.round(P, 0.2)
        c, s, b, t, _ = L.at(u)
        q = P - c
        a = np.arctan2((q * b).sum(1), (q * s).sum(1)) / TAU
        w = (u * 5.0 + a + 0.08 * np.sin(a * TAU * 2)) % 1.0
        d = d - 0.0045 * w + 0.002 * (noise(P * A(1, 1, 1), 70, 3) - 0.5)
        x = np.abs((P[:, 0] + 0.6075)) - 0.046 - 0.006 * (noise(P, 60, 8) - 0.5)
        return smax(d, x, 0.003)
    return Part("bandage", "lowerarm.r", f, k.tube(f, L, (0.02, 0.5, 0.98), 8, (0, 0), 0.0, 0.08), "cloth", (), 1.0, 0.010, colour="#b7a680", wrap=True)


def eyes(K):
    """A cold spark deep in each socket: out by day."""
    from skel_form_v4 import EYE, _w
    out = []
    for s in (1, -1):
        c = (EYE - _w.astype(F) * 0.072) * A(s, 1, 1)
        f = lambda P, c=c: ell(P, c, (0.026, 0.020, 0.024))                                             # noqa: E731
        rim = [(0.026 * np.cos(t), 0.024 * np.sin(t)) for t in np.arange(6) / 6 * TAU]
        w = _w * np.array([s, 1, 1])
        X = unit(np.cross([0, 0, 1], w))
        out.append(Part(f"eye{'l' if s > 0 else 'r'}", "head", f, k.disc(f, c, X, np.cross(w, X), rim, (0.6,), None, 0.05, False), "spark", (), 0.3, 0.01))
    return out


def worn(kind, K):
    """(what goes with the head and is stretched with it, the rest)"""
    if kind == "a":
        return [cap()], [*belt(K), panel("tabard", K, True, "#74382f", 0.098, 0.235, 5), panel("tail", K, False, "#74382f", 0.105, 0.205, 8)]
    if kind == "b":
        return [], [cowl(K), rope("rope", "hips", ring(0.214 * K["hips"], 0.148, 0.032, 0.592, dip=0.016), 0.0115), panel("rag", K, True, "#5c6e80", 0.060, 0.215, 3, x0=0.055), panel("tail", K, False, "#5c6e80", 0.080, 0.165, 9, x0=-0.04)]
    return arrow(), [kilt(K), rope("rope", "hips", ring(0.212 * K["hips"], 0.151, 0.032, 0.604, dip=0.014), 0.0140), bandage(K)]
