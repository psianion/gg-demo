"""The bard. Fair, freckled and ginger, thirty or so, a man who sleeps in inns: a cream linen shirt open at the throat with
full sleeves caught in leather cuffs, a worn brown vest, wool hose, turned-down boots, a quiver on his back and the lute.

What he is made to do on the page: run in with the others, skid to a stop, stand and play, look up, cheer, be dismayed.
His shoulders, elbows, hips and knees must bend well; his fingers hold the lute's neck and lie on its strings.

Measures (rig units; the figure is 2.43 tall, 5.2 heads of 0.465): chin 1.973, shoulder 1.815, elbow 0.639 out, wrist
0.969 out, crotch 1.035, knee 0.645, ankle 0.155; shoulders 0.62 wide, hips 0.37; hand 0.33 (0.71 of a head), foot 0.40.
Worn from the skin out: shirt (linen, 0.008) / hose (wool, 0.010) / vest (leather, 0.016) / belt, strap, cuffs, boots
(leather, 0.012 to 0.018) / quiver, lute.
"""
import numpy as np

import base_v4 as b
import body_v4 as bd
import cloth_v4 as cl
from gear_v4 import around, frame_, hoop, rod, slab
import hair_v4 as hr
import hand_v3 as hv
import hand_v4 as hn
import paint_v4 as pt
import head_v4 as hd
import sdf_v3 as s
from sdf_v3 import A, F

H, AT = 0.465, A(0, 0.002, 2.209)
B = bd.Human()
deg = np.radians

def chest(P):
    """The front of the trunk, for the skin an open shirt shows; the shoulders are left out of it."""
    return s.smax(s.smax(B.trunk(P * H + AT) / F(H), P[:, 1] + 0.10, 0.06), np.abs(P[:, 0]) - 0.24, 0.06)


HEAD = hd.Head(under=chest, socket=((0.142, -0.424, 0.004), (0.090, 0.080, 0.054)), malar=((0.158, -0.272, -0.094), (0.212, -0.208, -0.086), (0.258, -0.100, -0.064), (0.284, 0.010, -0.052)), bib=((-0.99, -0.93, -0.91, 0.19, -0.18), (-1.12, -0.97, -0.94, 0.21, -0.25), (-1.27, -1.01, -0.97, 0.22, -0.30)), neck=((0, 0.075, -0.20), (0, 0.100, -1.15)), eye=(0.126, -0.314, 0.0), r=0.069, wide=60, up=18.2, mouth=dict(w=0.118, z=-0.280, smile=0.034, fat_up=0.0115, fat_low=0.0095))


# ---------------------------------------------------------------- shirt
def smock(P):
    """The linen over the body, before its folds."""
    d = B.trunk(P) - 0.016
    return s.smin(d, s.ell(b.mirror(P), (0.06, -0.10, 1.42), (0.13, 0.075, 0.18)), 0.08)


SHIRT_FOLDS = [((0.030, 1.62), (0.055, 1.50), (0.050, 1.36)), ((0.085, 1.70), (0.105, 1.55), (0.095, 1.40)), ((0.012, 1.55), (0.018, 1.42), (0.010, 1.30)), ((0.130, 1.74), (0.115, 1.66), (0.075, 1.60)), ((0.062, 1.80), (0.085, 1.70), (0.088, 1.62))]


def slit(z):
    return 0.062 * s.step(1.655, 1.90, z) ** 0.8


def shirt():
    z = np.array([1.24, 1.34, 1.44, 1.54, 1.63, 1.70, 1.77, 1.835, 1.895], F)

    m = 8

    def f(i, j):
        zz = np.interp(i, np.arange(len(z)), z).astype(F)
        a = slit(zz)
        x = a + (0.185 - 0.05 * s.step(1.84, 1.882, zz) - a) * np.minimum(j / 4, 1)
        zz = zz - 0.050 * s.step(1.5, 4.0, j) * s.step(1.80, 1.895, zz)
        T = np.stack([x, -0.16 + 0 * x, zz], 1)
        O = np.stack([x * 0.72, 0.0 * x, zz - 0.02 * s.step(1.75, 1.9, zz)], 1)
        g = deg(np.interp(j, (4, 5, 6, 7), (60, 82, 108, 138)))                                    # on round under the arm to the back
        zs = np.minimum(zz, 1.60 + (zz - 1.60) * 0.45)
        k = (j > 4.001)[:, None]
        T = np.where(k, np.stack([0.21 * np.sin(g), -0.16 * np.cos(g), zs], 1), T)
        O = np.where(k, np.stack([0.02 * np.sin(g), g * 0, zs], 1), O)
        return O.astype(F), T.astype(F)
    p = cl.loft("shirt", f, len(z), m)
    p = cl.hemmed(p, [[i * m for i in range(4, len(z))]], 0.010, 0.03)

    def put(p):
        cl.lay(p, smock)
        X = np.stack([np.abs(p.P[:, 0]), p.P[:, 2]], 1)
        n = s.unit(p.D)
        h = cl.drawn(X, SHIRT_FOLDS, 0.013, 0.0085)
        # where the vest lies over it the linen keeps well under the leather
        x, z = X.T
        h = h * (1 - 0.7 * s.step(0.03, 0.06, x - gape(z)) * s.step(1.62, 1.56, z)) - 0.016 * s.step(0.03, 0.06, x - gape(z)) * s.step(1.62, 1.56, z)
        p.P = p.P + n * h[:, None]
        p.P[:, 0] += p.at["back"] * 0.018
        return p
    return p, put


def collar():
    fi = deg(np.array([30, 41, 54, 70, 90, 112, 136, 158, 180], F))
    sec = np.array([(0.012, -0.030, 0.0), (0.010, 0.000, 0.0), (0.009, 0.028, 0.0), (0.015, 0.040, 0.0), (0.031, 0.030, 0.3), (0.050, -0.012, 1.0)], F)
    neck = lambda P: HEAD.bone((P - AT) / H) * F(H)                                              # noqa: E731       # off the neck, up, and how much the point pulls out

    def f(i, j):
        a = np.interp(j, np.arange(len(fi)), fi).astype(F)
        o, u, k = (np.interp(i, np.arange(6), sec[:, c]).astype(F) for c in range(3))
        u = u + 0.026 * s.step(4.0, 5.0, i) * s.step(deg(40), deg(60), a) * s.step(deg(140), deg(105), a)      # short over the vest's straps, so it lies on them and not in them
        z0 = 1.878 + 0.062 * s.step(0.4, 2.4, a)
        tip = np.exp(-((a - deg(36)) / 0.36) ** 2) * k
        c0 = np.stack([a * 0, a * 0 + 0.044, z0 + 0.015], 1).astype(F)
        d0 = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
        r = np.minimum(b.reach(neck, c0, d0, 0.2), 0.125) + o + 0.016 * tip
        P = np.stack([r * np.sin(a) + 0.006 * tip, 0.044 - r * np.cos(a) - 0.016 * tip, z0 + u - 0.026 * tip], 1)
        O = np.stack([0.02 * np.sin(a), 0.040 - 0.02 * np.cos(a), z0 - 0.02], 1)
        return O.astype(F), P.astype(F)
    p = cl.loft("collar", f, 6, len(fi))
    n = len(fi)
    p = cl.hemmed(p, [[5 * n + n - 1 - j for j in range(n)] + [i * n for i in (4, 3, 2, 1)]], 0.009, 0.02)

    def put(p):
        i, j = p.at["i"], p.at["j"]
        O, T = f(i, j)
        p.P = T
        a = np.interp(j, np.arange(n), fi)
        d = s.unit(np.stack([np.sin(a), -np.cos(a), a * 0], 1)).astype(F)
        p.P = p.P - d * (p.at["in"] * 0.008)[:, None]
        p.P[:, 2] += p.at["back"] * 0.016 * (i > 4)
        p.D = d * np.where(i > 3, 3.0, -0.3)[:, None].astype(F)                                  # what shows is the neck's side of the band and, turned over, the same side of the leaf
        return p
    return p, put


def slope(P, up=0.0):
    """A garment falls straight from the neck to the shoulder; it does not climb the neck."""
    return (P[:, 2] - (1.968 + up - 0.52 * np.abs(P[:, 0]))) * 0.88


def yoke():
    """The linen over the shoulders, from the front of the neck to the back of it: under the vest, seen at its edges."""
    al = deg(np.array([-14, 18, 55, 90, 130, 165, 195], F))

    def f(i, j):
        a = np.interp(i, np.arange(7), al)
        x = np.interp(j, np.arange(4), (0.108, 0.140, 0.180, 0.228))
        o = np.stack([x * 0.95, a * 0 + 0.015, a * 0 + 1.780], 1)
        return o.astype(F), (o + np.stack([a * 0, -np.cos(a) * 0.2, np.sin(a) * 0.2], 1)).astype(F)
    p = cl.loft("yoke", f, 7, 4)
    return p, lambda p: b.cast(p, lambda P: np.maximum(smock(P) + 0.007 + 0.020 * s.step(0.03, -0.03, P[:, 1]), slope(P, -0.012)), 0.30)


# ---------------------------------------------------------------- sleeve
SLEEVE_X = np.array([0.178, 0.236, 0.290, 0.345, 0.415, 0.490, 0.560, 0.605, 0.640, 0.675, 0.725, 0.785, 0.835, 0.866, 0.888], F)
CROOK = [((0.642, 0.157), (0.606, 0.075), (0.590, -0.020), (0.600, -0.090)), ((0.648, 0.150), (0.668, 0.060), (0.700, -0.025)), ((0.636, 0.170), (0.594, 0.235), (0.572, 0.300)), ((0.648, 0.172), (0.688, 0.232), (0.712, 0.300)),
         ((0.622, 0.130), (0.560, 0.070), (0.520, 0.020)), ((0.668, 0.140), (0.735, 0.090), (0.780, 0.050))]
PIT = [((0.235, 0.290), (0.300, 0.215), (0.400, 0.165), (0.480, 0.150)), ((0.235, -0.290), (0.305, -0.210), (0.395, -0.150), (0.470, -0.120)), ((0.250, 0.314), (0.330, 0.285), (0.440, 0.262)), ((0.250, -0.314), (0.330, -0.270), (0.430, -0.230))]
HANG = [((0.700, -0.10), (0.770, -0.13), (0.850, -0.15)), ((0.690, 0.02), (0.760, 0.03), (0.850, 0.02)), ((0.720, 0.20), (0.790, 0.22), (0.855, 0.21)), ((0.420, 0.02), (0.500, 0.05), (0.570, 0.10))]


def sleeve():
    line, fr = cl.pathway([(0.16, 0.0, 1.808), (0.30, 0.002, 1.812), (0.45, 0.008, 1.815), (0.639, 0.014, 1.815), (0.80, 0.007, 1.815), (0.93, 0, 1.815)])
    u = np.interp(SLEEVE_X, line(np.linspace(0, 1, 200))[:, 0], np.linspace(0, 1, 200))
    p, a0, a1 = cl.ring(line, lambda q: -fr(q), u, 16, "sleeve")

    def put(p):
        a, x = b.angle(p), p.O[:, 0]
        base = b.reach(B.all, p.O, p.D, 0.16)
        c, sn = np.cos(2 * np.pi * (a - 0.5)), np.sin(2 * np.pi * (a - 0.5))                  # c: 1 on top; sn: 1 in front
        full = s.prof(x, SLEEVE_X, (0.060, 0.074, 0.088, 0.094, 0.094, 0.090, 0.086, 0.083, 0.083, 0.088, 0.099, 0.111, 0.104, 0.078, 0.054))
        full = full * (1 - 0.10 * c * s.step(0.34, 0.5, x)) + 0.012 * np.exp(-((x - 0.80) / 0.06) ** 2) * (-c)        # the cloth hangs: more of it below
        full = full - 0.026 * s.step(0.262, 0.185, x)                                             # and draws in under the vest
        r = s.smax(full, base + 0.012, 0.012)
        gath = cl.pipe(a * 13 + 0.7 * s.noise(np.stack([a * 0, a * 9, x * 6], 1), 1.0, 3)) * 0.0135 * s.step(0.715, 0.835, x) * (1 - 0.45 * s.step(0.85, 0.89, x))
        gath += cl.pipe(a * 12 + 0.5 * s.noise(np.stack([a * 0, a * 7, x * 6], 1), 1.0, 5)) * 0.0075 * s.step(0.345, 0.225, x) * s.step(-0.2, 0.4, c)
        r = r + gath + around(a, x, CROOK, 0.0165, 0.0135) + around(a, x, PIT, 0.017, 0.0110) + around(a, x, HANG, 0.017, 0.0080)
        r = r + 0.0035 * (s.noise(np.stack([x * 1, c * 0.1, sn * 0.1], 1), 16, 2) - 0.5)
        p.P = (p.O + s.unit(p.D) * r[:, None]).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- vest
def coat(P):
    return s.smin(B.trunk(P) - 0.030, s.ell(b.mirror(P), (0.07, -0.085, 1.42), (0.125, 0.085, 0.20)) - 0.008, 0.08)


def gape(z):
    return 0.026 + 0.112 * s.step(1.30, 1.84, z) ** 0.9


VEST_FOLDS = [((0.20, 1.60), (0.155, 1.50), (0.075, 1.44)), ((0.205, 1.555), (0.17, 1.43), (0.12, 1.33)), ((0.19, 1.29), (0.12, 1.315), (0.05, 1.30))]


def vest():
    low = np.array([1.088, 1.180, 1.275, 1.365, 1.46, 1.56, 1.660], F)
    t = np.array([0, 0.13, 0.29, 0.39, 0.47, 0.55, 0.63, 0.72, 0.81, 0.905, 1.0], F)
    O, T, idx = [], [], {}

    def add(key, o, q):
        idx[key] = len(O)
        O.append(o), T.append(q)
    for r, z in enumerate(low):
        g = float(gape(np.array([z], F))[0])
        p0 = np.arcsin(min(g / 0.19, 1))
        for c, k in enumerate(t):
            a = p0 + (np.pi - p0) * k
            zz = z + (0.0 if r else -0.018 * np.exp(-(k / 0.10) ** 2) - 0.010 * k)
            add((r, c), (0, 0.005, zz), (0.2 * np.sin(a), 0.005 - 0.16 * np.cos(a), zz))
    n = len(low)
    fz, bz = (1.708, 1.755, 1.803, 1.850), (1.718, 1.780, 1.842, 1.896)
    out_f, out_b = (0.206, 0.208, 0.214, 0.222), (0.216, 0.216, 0.219, 0.225)
    for k in range(4):
        g = float(gape(np.array([fz[k]], F))[0])
        for c in range(3):
            x = g + (out_f[k] - g) * c / 2
            add(("f", k, c), (x * 0.80, 0.0, min(fz[k], 1.80) - 0.01), (x, -0.15, fz[k] + (0.015 if k == 3 else 0)))
        for c, x in zip((7, 8, 9, 10), (out_b[k], out_b[k] * 0.70, 0.080 + 0.060 * k / 3, 0.0)):
            zz = bz[k] + (0.012 if c == 9 and k == 3 else 0)
            add(("b", k, c), (x * 0.80, 0.02, min(zz, 1.82) - 0.01), (x, 0.17, zz + (0.02 if k == 3 and c < 10 else 0)))
    for c, x in enumerate((0.152, 0.190, 0.232)):
        add(("t", c), (x * 0.95, 0.012, 1.78), (x, 0.014, 1.95))
    q = []
    f = lambda *k: q.append([idx[i] for i in k])                                                   # noqa: E731
    for r in range(n - 1):
        for c in range(10):
            f((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
    for k in range(4):
        for c in range(2):
            lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("f", k - 1, c), ("f", k - 1, c + 1)]
            f(lo[0], lo[1], ("f", k, c + 1), ("f", k, c))
        for c in (7, 8, 9):
            lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("b", k - 1, c), ("b", k - 1, c + 1)]
            f(lo[0], lo[1], ("b", k, c + 1), ("b", k, c))
    for c in range(2):
        f(("f", 3, c), ("f", 3, c + 1), ("t", c + 1), ("t", c))
        f(("t", c), ("t", c + 1), ("b", 3, 8 - c), ("b", 3, 9 - c))
    edge = [(0, c) for c in range(10, -1, -1)] + [(r, 0) for r in range(1, n)] + [("f", k, 0) for k in range(4)] + [("t", 0), ("b", 3, 9), ("b", 3, 10)]
    hole = [(n - 1, c) for c in range(2, 8)] + [("b", k, 7) for k in range(4)] + [("t", 2)] + [("f", k, 2) for k in (3, 2, 1, 0)] + [(n - 1, 2)]
    O, T = np.array(O, F), np.array(T, F)
    rim = np.zeros(len(O), F)
    rim[[idx[k] for k in edge]] = 1
    rim[[idx[k] for k in hole]] = 1
    p = b.Piece("vest", O, T - O, q, at=dict(rim=rim))
    p.seams = {tuple(sorted((idx[("t", c)], idx[("t", c + 1)]))) for c in range(2)}
    p.seams |= {tuple(sorted((idx[(r, 5)], idx[(r + 1, 5)]))) for r in range(n - 1)}
    p = cl.hemmed(p, [[idx[k] for k in edge], [idx[k] for k in hole]], 0.016, 0.03)

    def put(p):
        cl.lay(p, lambda P: np.maximum(s.smin(coat(P), np.where(P[:, 2] < 1.30, wool(P) - 0.004, 1.0).astype(F), 0.02), slope(P, 0.036)))
        N = s.unit(p.D)
        X = np.stack([np.abs(p.P[:, 0]), p.P[:, 2]], 1)
        fr = p.P[:, 1] < 0.02
        h = cl.drawn(X, VEST_FOLDS, 0.020, 0.0070) * np.where(fr, 1, 0.6)
        h = h + 0.0045 * b.ridge(p.at["rim"] - 0.80, 0.16) * (p.at["in"] < 0.5) - 0.0040 * b.ridge(p.at["rim"] - 0.42, 0.10)                 # a stitched edge stands a little proud
        h = h + 0.006 * (s.noise(p.P, 7, 4) - 0.5)
        a = np.arctan2(p.P[:, 0], -p.P[:, 1])
        h = h + s.step(1.165, 1.085, p.P[:, 2]) * (0.012 + 0.008 * np.sin(np.abs(a) * 6.0 + 0.6)) * (1 - 0.0 * p.at["in"])   # the skirt of it stands off the hips
        p.P = p.P + N * (h * (1 - p.at["in"]))[:, None]
        e = p.at["back"]
        c = s.unit(A(0, 0, 1.55) - p.P)
        p.P = p.P + (np.where((p.P[:, 2] < 1.2)[:, None], A(0, 0, 0.03), np.sign(p.P[:, 0:1]) * A(0.022, 0, 0) * np.where((np.abs(p.P[:, 0]) > 0.165) & (p.P[:, 2] > 1.55), -1, 1)[:, None])) * e[:, None] - N * (e * 0.006)[:, None]
        return p
    return p, put


# ---------------------------------------------------------------- hose
def wool(P):
    return s.smin(B.trunk(P), B.leg(P), 0.050) - 0.012


HOSE_Z = np.array([1.225, 1.170, 1.110], F)
LEG_Z = np.array([1.000, 0.940, 0.860, 0.780, 0.715, 0.675, 0.640, 0.602, 0.550, 0.490], F)


def hose():
    m = 10
    O, T, leg = [], [], []
    a = np.linspace(0, np.pi, m + 1)
    for z in HOSE_Z:
        for i in range(m + 1):
            O.append((0.02 * np.sin(a[i]), 0.005, z)), T.append((0.2 * np.sin(a[i]), 0.005 - 0.16 * np.cos(a[i]), z - (0.02 * abs(np.cos(a[i])) if z < 1.12 else 0)))
            leg.append(0)
    q = b.sheet(3, m + 1).tolist()
    top = [2 * (m + 1) + i for i in range(m + 1)]
    cr = []
    for y in (0.070, 0.005, -0.060):
        O.append((0, y * 0.5, 1.10)), T.append((0, y, 1.03)), leg.append(0.35)
        cr.append(len(O) - 1)
    loop = top + cr
    n = len(loop)
    P0 = np.array([T[i] for i in loop])
    c = np.array((0.128, 0.004))
    ang = np.unwrap(np.arctan2(P0[:, 0] - c[0], -(P0[:, 1] - c[1])))
    even = ang[0] + (ang[-1] + (ang[-1] - ang[-2]) - ang[0]) * np.arange(n) / n
    even = ang[0] + 2 * np.pi * np.arange(n) / n
    prev = loop
    for r, z in enumerate(LEG_Z):
        k = min(1.0, 0.55 + 0.25 * r)
        g = ang * (1 - k) + even * k
        x = np.interp(z, (0.155, 0.30, 0.645, 0.95), (0.141, 0.141, 0.141, 0.132))
        y = np.interp(z, (0.155, 0.45, 0.645, 0.95), (0.024, 0.018, -0.008, 0.0))
        row = []
        for i in range(n):
            O.append((x, y, z)), T.append((x + 0.1 * np.sin(g[i]), y - 0.1 * np.cos(g[i]), z)), leg.append(1)
            row.append(len(O) - 1)
        for i in range(n):
            q.append([prev[i], prev[(i + 1) % n], row[(i + 1) % n], row[i]])
        prev = row
    O, T = np.array(O, F), np.array(T, F)
    p = b.Piece("hose", O, T - O, q, at=dict(leg=np.array(leg, F)))
    f = 3 * (m + 1) + 3
    seam = m + 2                                                                                  # down the inside of the leg
    p.seams = {(f + i * n + seam, f + (i + 1) * n + seam) for i in range(len(LEG_Z) - 1)} | {tuple(sorted((loop[seam], f + seam)))}

    def put(p):
        b.cast(p, lambda P: np.maximum(wool(P), -P[:, 0] - 0.004), 0.35)                            # one half: a leg ends where the other begins
        p.P[:, 0] = np.maximum(p.P[:, 0], 0)
        P = p.P
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        al = np.arctan2(x - 0.14, -(y - 0.0))                                                     # 0 in front, past 1.57 behind
        X = np.stack([al * 0.09, z], 1)
        L = []
        for sg in (-1, 1):
            L += [((sg * 0.28, 0.665), (sg * 0.19, 0.690), (sg * 0.10, 0.725)), ((sg * 0.28, 0.640), (sg * 0.18, 0.640), (sg * 0.09, 0.628)), ((sg * 0.28, 0.612), (sg * 0.20, 0.590), (sg * 0.11, 0.560)), ((sg * 0.28, 0.700), (sg * 0.21, 0.750), (sg * 0.16, 0.800))]
        h = cl.drawn(X, L, 0.0150, 0.0100)
        h += cl.drawn(X, [((0.10, 0.575), (0.0, 0.552), (-0.10, 0.570)), ((0.09, 0.535), (0.01, 0.520), (-0.09, 0.532)), ((-0.12, 0.60), (-0.05, 0.585), (0.02, 0.592))], 0.0130, 0.0080)
        G = np.stack([x, z], 1)
        fan = [((0.02, 1.045), (0.080, 1.085), (0.165, 1.130)), ((0.02, 1.030), (0.095, 1.045), (0.190, 1.070)), ((0.03, 1.010), (0.095, 0.995), (0.180, 0.985)), ((0.04, 0.985), (0.09, 0.940), (0.15, 0.890))]
        h += cl.drawn(G, fan, 0.0140, 0.0090) * np.where(y < 0.03, 1.0, 0.8)
        h += 0.005 * (s.noise(P, 9, 6) - 0.5)
        h *= s.step(1.235, 1.15, z)
        p.P = P + s.unit(p.D) * h[:, None]
        return p
    return p, put


# ---------------------------------------------------------------- boots
FX = 0.141


def outline(k):
    """The sole's outline, k from 0 to 1 round it from the heel, outer side first (x from the foot's middle, y)."""
    pts = np.array([(0.000, 0.108), (0.030, 0.098), (0.045, 0.062), (0.044, 0.005), (0.046, -0.060), (0.061, -0.130), (0.064, -0.185), (0.052, -0.240), (0.024, -0.280), (-0.014, -0.294), (-0.044, -0.276), (-0.056, -0.225), (-0.056, -0.165), (-0.046, -0.095), (-0.036, -0.030), (-0.040, 0.040), (-0.030, 0.094)], F)
    c = s.curve(np.vstack([pts[-1:], pts, pts[:2]]), 600)[:, :2]
    i0, i1 = np.argmin(((c[:100] - pts[0]) ** 2).sum(1)), 400 + np.argmin(((c[400:] - pts[0]) ** 2).sum(1))
    c = c[i0:i1 + 1]
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    k = np.asarray(k) % 1.0
    return np.stack([np.interp(k * L[-1], L, c[:, 0]), np.interp(k * L[-1], L, c[:, 1])], -1).astype(F)


TURN = s.rot((0, 0, 1), -7)[:2, :2]                                                               # the toes turned out a little
_K = outline(np.linspace(0, 1, 200))


def foot(P):
    """The upper: heel cup, instep, a toe box with its own height, flat below."""
    q = P.copy()
    q[:, :2] = (P[:, :2] - A(FX, 0.0)) @ TURN
    y = q[:, 1]
    hw = np.interp(-y, -_K[:101][:, 1], _K[:101][:, 0])
    lw = np.interp(-y, -_K[100:][::-1][:, 1], _K[100:][::-1][:, 0])
    top = s.prof(-y, (-0.12, -0.07, 0.0, 0.06, 0.12, 0.18, 0.24, 0.295), (0.115, 0.165, 0.180, 0.142, 0.110, 0.094, 0.082, 0.052))
    c, w = (hw + lw) / 2, np.maximum((hw - lw) / 2, 0.004) * 0.97
    z = q[:, 2] - 0.018
    e = np.sqrt(((q[:, 0] - c) / w) ** 2 + (np.maximum(z, 0) / np.maximum(top - 0.018, 0.01)) ** 2 + 1e-9)
    d = (e - 1) * np.minimum(w, 0.05) * 0.9
    end = np.maximum(-y - 0.292, y - 0.105)
    d = s.smax(d, end, 0.040)
    return np.maximum(d, 0.020 - P[:, 2])


def leather(P):
    X = b.mirror(P)
    z = P[:, 2]
    sh = s.smax(B.leg(P) - 0.022, z - 0.60, 0.01)
    sh = np.maximum(sh, 0.09 - z)
    return s.smin(sh, foot(X), 0.050)


BOOT_LINE = np.array([(0.030, 0.545), (0.026, 0.480), (0.026, 0.410), (0.026, 0.335), (0.026, 0.270), (0.026, 0.215), (0.024, 0.165), (0.019, 0.124), (0.008, 0.108), (-0.042, 0.078), (-0.098, 0.064), (-0.150, 0.057), (-0.200, 0.052), (-0.245, 0.048), (-0.272, 0.046)], F)
BOOT_TILT = np.radians(np.array([0, 0, 0, 0, 0, 2, 10, 27, 46, 73, 84, 90, 90, 90, 90], F))
SAG = [((-0.27, 0.262), (-0.12, 0.236), (0.02, 0.246), (0.16, 0.228)), ((-0.10, 0.205), (0.03, 0.193), (0.17, 0.206)), ((0.05, 0.285), (0.16, 0.272), (0.27, 0.290)), ((-0.24, 0.312), (-0.12, 0.300), (0.0, 0.318)), ((-0.20, 0.176), (-0.10, 0.164), (0.0, 0.158), (0.10, 0.166)),
       ((0.10, 0.345), (0.2, 0.332), (0.28, 0.340)), ((-0.28, 0.215), (-0.2, 0.202), (-0.13, 0.198))]


def boot():
    n, m = 14, len(BOOT_LINE)
    O, D, u = [], [], []
    for r in range(m):
        y, z = BOOT_LINE[r]
        t = BOOT_TILT[r]
        x = FX + 0.12 * np.clip(-y, 0, 1) * 0.8
        f = A(0, -np.cos(t), np.sin(t))                                                         # what is the front of the shin turns up into the instep
        for i in range(n):
            a = 2 * np.pi * i / n + np.pi
            O.append((x, y, z)), D.append(np.cos(a) * f + np.sin(a) * A(1, 0, 0)), u.append(r)
    q = b.sheet(m, n, True).tolist()
    O.append((FX + 0.024, -0.262, 0.046)), D.append((0.02, -1, -0.05)), u.append(m)
    e = (m - 1) * n
    q += [[e + i, e + (i + 1) % n, len(O) - 1, len(O) - 1] for i in range(n)]
    p = b.Piece("boot", O, D, q, at=dict(row=np.array(u, F)))
    p.seams = {(r * n, (r + 1) * n) for r in range(m - 1)}

    def put(p):
        b.cast(p, leather, 0.30)
        P = p.P
        al = np.arctan2(P[:, 0] - FX, -(P[:, 1] - 0.02))
        X = np.stack([al * 0.09, P[:, 2]], 1)
        k = s.step(9.5, 6.5, p.at["row"])
        h = sum(cl.drawn(X + A(w * 0.09 * 2 * np.pi, 0), SAG, 0.0150, 0.0130) for w in (-1, 0, 1)) * k
        q = (P[:, :2] - A(FX, 0)) @ TURN
        toe = cl.drawn(np.stack([q[:, 0], q[:, 1]], 1), [((-0.05, -0.120), (0.0, -0.133), (0.055, -0.112)), ((-0.045, -0.148), (0.005, -0.158), (0.055, -0.140))], 0.009, 0.0045) * s.step(0.05, 0.075, P[:, 2])
        p.P = P + s.unit(p.D) * (h + toe + 0.004 * (s.noise(P, 10, 3) - 0.5))[:, None]
        return p
    return p, put


def sole():
    n = 20
    k = np.arange(n) / n
    rows = [(0.06, 0.024), (1.07, 0.031), (1.085, 0.022), (1.060, 0.002), (0.60, 0.000)]
    P, at = [], []

    def spot(k, g, z):
        c = outline(k)
        mid = np.stack([c[:, 0] * 0 + 0.004, np.clip(c[:, 1], -0.21, 0.05)], 1)
        w = mid + (c - mid) * np.asarray(g)[:, None]
        heel = s.step(-0.005, 0.012, w[:, 1])
        zz = z + 0.022 * heel * (z > 0.015)                                                       # a counter the heel stands in
        xy = w @ TURN.T + A(FX, 0.0)
        return np.stack([xy[:, 0], xy[:, 1], zz], 1).astype(F)
    for g, z in rows:
        P.append(spot(k, np.full(n, g, F), np.full(n, z, F)))
        at.append(np.stack([np.full(n, g), np.full(n, z), np.cos(2 * np.pi * k), np.sin(2 * np.pi * k)], 1))
    P, at = np.concatenate(P), np.concatenate(at).astype(F)
    q = b.sheet(5, n, True).tolist()
    e = 4 * n                                                                                     # the underside, closed across from side to side
    q += [[e + i, e + i + 1, e + n - i - 1, e + (n - i) % n] for i in range(0, n // 2)]
    p = b.Piece("sole", P * A(1, 1, 0) + A(0, 0, 0.015), P - A(FX, -0.09, 0.015), q, at=dict(g=at))
    p.P = P

    def put(p):
        g = p.at["g"]
        kk = (np.arctan2(g[:, 3], g[:, 2]) / (2 * np.pi)) % 1.0
        E = spot(kk, g[:, 0], g[:, 1])
        ok = np.hypot(g[:, 2], g[:, 3]) > 0.9
        p.P = np.where(ok[:, None], E, p.P)
        return p
    return p, put


def turned():
    """The boot's top, turned down over itself."""
    n = 16
    sec = np.array([(0.004, 0.500), (0.004, 0.545), (0.010, 0.560), (0.022, 0.556), (0.031, 0.530), (0.036, 0.490), (0.041, 0.448)], F)

    def f(i, j):
        a = 2 * np.pi * j / n + np.pi
        o, z = np.interp(i, np.arange(7), sec[:, 0]), np.interp(i, np.arange(7), sec[:, 1])
        z = z - s.step(3.0, 6.0, i) * (0.016 * np.cos(a) + 0.007 * np.sin(2 * a + 0.8))
        c = np.stack([a * 0 + FX, a * 0 + 0.024, z], 1).astype(F)
        d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
        return c, c + d * 0.1, o.astype(F), a
    p = cl.loft("turned", lambda i, j: f(i, j)[:2], 7, n, True)
    p.at["cj"], p.at["sj"] = np.cos(2 * np.pi * p.at["j"] / n), np.sin(2 * np.pi * p.at["j"] / n)
    p.seams = {(r * n, (r + 1) * n) for r in range(6)}
    p = cl.hemmed(p, [[6 * n + j for j in range(n)] + [6 * n]], 0.011, 0.02)

    def put(p):
        j = (np.arctan2(p.at["sj"], p.at["cj"]) / (2 * np.pi)) % 1.0 * n
        i = p.at["i"]
        O, T, o, a = f(i, j)
        p.O, p.D = O, T - O
        r = b.reach(leather, p.O, p.D, 0.25)
        low = s.step(2.5, 6.0, i)
        w = 0.0065 * np.sin(3 * a + 1.0) * low + 0.0045 * np.sin(5 * a + 2.0) * low
        r = r + o + w - 0.012 * p.at["in"]
        p.P = (p.O + s.unit(p.D) * r[:, None]).astype(F)
        p.P[:, 2] += p.at["back"] * 0.022
        return p
    return p, put


# ---------------------------------------------------------------- cuff, belt, strap
def cuff():
    n = 16
    X = np.array([0.846, 0.850, 0.862, 0.885, 0.918, 0.950, 0.972, 0.984, 0.988], F)
    R = np.array([0.053, 0.063, 0.0645, 0.0600, 0.0560, 0.0525, 0.0520, 0.0520, 0.0440], F)

    def f(i, j):
        a = 2 * np.pi * j / n
        x, r = np.interp(i, np.arange(9), X), np.interp(i, np.arange(9), R)
        c = np.stack([x, x * 0, x * 0 + 1.815], 1).astype(F)
        d = np.stack([a * 0, np.sin(a) * 1.0, -np.cos(a) * 0.90], 1).astype(F)
        return c, c + d * np.asarray(r)[:, None].astype(F), a, x
    p = cl.loft("cuff", lambda i, j: f(i, j)[:2], 9, n, True)
    p.at["cj"], p.at["sj"] = np.cos(2 * np.pi * p.at["j"] / n), np.sin(2 * np.pi * p.at["j"] / n)
    p.seams = {(r * n, (r + 1) * n) for r in range(8)}

    def put(p):
        j = (np.arctan2(p.at["sj"], p.at["cj"]) / (2 * np.pi)) % 1.0 * n
        O, T, a, x = f(p.at["i"], j)
        d = s.unit(T - O)
        h = 0.0035 * (b.ridge(x - 0.862, 0.006) + b.ridge(x - 0.974, 0.006)) - 0.0025 * (b.ridge(x - 0.874, 0.004) + b.ridge(x - 0.963, 0.004)) + 0.003 * (s.noise(T, 22, 1) - 0.5)
        lace = np.abs(a - np.pi * 0.0) < 0
        p.O, p.D, p.P = O, T - O, (T + d * h[:, None]).astype(F)
        return p
    return p, put


def over(P):
    return s.smin(coat(P), wool(P), 0.02)


def belt():
    pts, d = hoop(over, 1.196, 0.006, 24)
    p = cl.band("belt", pts + d * 0.001, d, 0.031, 0.013)
    return p, lambda q: q


def buckle():
    pts, d = hoop(over, 1.196, 0.006, 24)
    c, n = pts[0] + d[0] * 0.013, d[0]
    R = np.stack([A(1, 0, 0), A(0, 0, 1), n])
    f = frame_("buckle", 0.029, 0.031, 0.0062, 0.010, c, R)
    t = rod("tongue", c + A(-0.028, -0.007, 0), c + A(0.032, -0.010, 0), 0.0050, 0.0042)
    p = b.join([f, t], "buckle")
    return p, lambda q: q


Q_AT, Q_WAY = A(-0.1172, 0.172, 1.5973), s.unit(A(0.4747, 0.1489, 0.8675))


def strap():
    """The quiver's strap: over his right shoulder, across the chest, under the left arm."""
    w = s.unit(A(0.823, 0, 0.569))                                                               # the plane it lies in
    e1 = s.unit(np.cross(A(0, 1, 0), w))
    n = 24
    a = 2 * np.pi * np.arange(n) / n
    o = np.tile(A(0.02, 0.0, 1.605), (n, 1))
    d = (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * A(0, 1, 0)).astype(F)
    f = lambda P: np.maximum(s.smin(coat(P), s.ell(b.mirror(P), (0.25, 0, 1.812), (0.080, 0.080, 0.080)) - 0.010, 0.05), slope(P, 0.046))          # noqa: E731   # on the vest as it is cut
    r = b.reach(f, o, d, 0.5)
    pts = o + d * (r + 0.002)[:, None]
    g = s.unit(s.grad(f, pts, 0.01))
    p = cl.band("strap", pts, g, 0.022, 0.009)
    return p, lambda q: q


HANDS = hv.make(long=(0.88, 0.98, 0.90, 0.69), fat=((0.130, 0.117, 0.102, 0.083), (0.133, 0.120, 0.105, 0.085), (0.127, 0.114, 0.099, 0.081), (0.110, 0.098, 0.086, 0.071)))
WRIST, HAND = A(1.015, 0.0, 1.815), 0.166


def hand():
    p, put = hn.hand(HANDS)

    def out(p):
        put(p)
        p.L = p.P
        p.P = p.P * HAND + WRIST
        return p
    return p, out


def world(P):
    return P * H + AT


def head():
    p = HEAD.net()

    def put(p):
        HEAD.place(p)
        sc, bd = grown(p.P)
        kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
        bd = bd * s.step(-0.004, -0.014, HEAD.lips(p.P)[1])
        n = b.normals(p.P, p.Q)
        n = n * np.sign((n * p.D).sum(1).mean())
        az = np.arctan2(p.P[:, 0], -p.P[:, 1])
        st = hr.strands(np.mod(az * 5.0, 1.0), p.P[:, 2] * 3, 1)
        p.P = (p.P + n * (sc * (0.016 + 0.006 * st) + bd * (0.017 + 0.0050 * st))[:, None]).astype(F)
        p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
        p.L = p.P
        p.P = world(p.P)
        return p
    return p, put


def ear():
    p = hd.ear(HEAD)
    set_ = p.set

    def put(p):
        set_(p)
        p.P, p.D = world(p.P), np.tile(A(0.6, 0, 0), (len(p.P), 1))
        return p
    return p, put


def lid():
    return hd.lid(HEAD), lambda p: moved(p)


def eye():
    def put(p):
        p.P = HEAD.c + s.unit(p.P - HEAD.c) * HEAD.r
        return moved(p)
    return hd.ball(HEAD), put


def moved(p):
    p.P = world(p.P)
    return p


# ---------------------------------------------------------------- hair: swept up off the brow and back, short behind
def mane():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(11)
    f = HEAD.bone
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    lin = lambda a, c, n=5: np.linspace(a, c, n)                                                  # noqa: E731
    # behind first, then the crown, the sides, and the front over all
    for sg in (-1, 1):
        for az in (118, 136, 154, 172):                                                          # the nape, combed down
            z0 = -0.02 + j(0.01)
            P, N = hr.over(f, np.array([az, az + 1, az + 3, az + 4 + j(2)]) * sg, (z0, z0 - 0.08, z0 - 0.17, z0 - 0.245 - 0.03 * (az > 140) + j(0.012)), (0.006, 0.022, 0.018, 0.010))
            L.add(P, N, 0.060 + j(0.008), 0.026, 3, tone=-0.22)
    # the back of the head: two tiers, the upper lying over the gaps of the lower, all combed a little to his left
    for lat, wd, lean, a1 in ((-60, 0.066, 7, 184), (-40, 0.094, 15, 194), (-17, 0.074, 8, 201), (4, 0.100, 18, 193), (28, 0.070, 5, 200), (52, 0.088, 11, 186)):
        q = lat + j(2)
        P, N = hr.top(f, [q, q + 0.3 * lean, q + 0.7 * lean, q + lean], lin(134 + j(5), a1, 4), (0.012, 0.034, 0.036, 0.010))
        L.add(P, N, wd, 0.026, 4, tone=-0.10 + j(0.05))
    for lat, wd, lean, a0, a1 in ((-50, 0.090, 14, 104, 160), (-27, 0.108, 20, 98, 171), (-2, 0.082, 10, 108, 163), (17, 0.112, 19, 100, 175), (43, 0.084, 8, 106, 158)):
        q = lat + j(2)
        P, N = hr.top(f, [q, q + 0.25 * lean, q + 0.7 * lean, q + lean], lin(a0, a1, 4), (0.026, 0.056, 0.058, 0.022))
        L.add(P, N, wd, 0.030, 4, tone=0.04 + j(0.05))
    for sg in (-1, 1):                                                                            # over the ears and back
        for i, (a0, a1, z0, z1, w) in enumerate(((96, 150, 0.055, -0.120, 0.050), (72, 142, 0.105, -0.050, 0.056), (66, 140, 0.165, 0.030, 0.060), (61, 134, 0.225, 0.110, 0.062))):
            az = lin(a0 + j(2), a1 + j(4))
            z = z0 + (z1 - z0) * lin(0, 1) ** 1.35 + j(0.006)
            P, N = hr.over(f, az * sg, z, (0.006, 0.026 + 0.004 * i, 0.034 + 0.005 * i, 0.032 + 0.004 * i, 0.016))
            L.add(P, N, w, 0.028, 5, tone=-0.10 + 0.05 * i)
        P, N = hr.over(f, np.array([70, 73, 76, 78]) * sg, (0.115, 0.035, -0.050, -0.130), (0.006, 0.018, 0.016, 0.006))                         # before the ear
        L.add(P, N, 0.036, 0.016, 5, tone=-0.15)
    for lat in (-49, -28, -8, 13, 33, 51):                                                      # the top
        q = lat + j(3)
        P, N = hr.top(f, [q, q + 2, q + 3, q + 2, q * 0.96 + j(4)], lin(74 + j(4), 148 + j(6)), (0.020, 0.062, 0.070, 0.056, 0.026))
        L.add(P, N, 0.086 + j(0.012), 0.032, 5, tone=0.08)
    front = (-50, -36, -19, -4, 10, 28, 46)
    for i, (lat, wd, up) in enumerate(zip(front, (0.056, 0.080, 0.100, 0.060, 0.088, 0.096, 0.058), (0.9, 1.0, 1.10, 0.86, 1.14, 0.98, 0.9))):                                                               # off the brow: up, then over
        q = lat + j(1.5)
        t0 = 24 + 0.10 * abs(lat) + (3 if abs(lat) > 40 else 0) + j(1)
        k = 1 - 0.45 * (abs(lat) / 50) ** 2
        w = 5 + j(3)
        P, N = hr.top(f, [q, q + 0.3 * w, q + 1.0 * w, q + 1.5 * w, q + 1.9 * w], [t0, t0 + 14, t0 + 36, t0 + 62, t0 + 84 + j(6)], np.array([0.004, 0.066, 0.108, 0.088, 0.046]) * (0.55 + 0.45 * k) * up)
        N = s.unit(N + A(0, -0.35, 0.25))
        L.add(P, N, wd, 0.026 + 0.10 * wd, 7, tone=0.22, root=0.72)
    for q, t0, w, up in ((-28, 44, 17, 1.0), (-9, 38, -13, 1.08), (19, 42, 15, 1.10), (38, 50, -14, 0.92)):      # thin ones that fall across the others
        P, N = hr.top(f, [q, q + 0.3 * w, q + 0.7 * w, q + w], lin(t0, t0 + 62, 4), np.array([0.070, 0.118, 0.116, 0.060]) * up)
        L.add(P, N, 0.030, 0.018, 4, tone=0.30, root=0.30)
    for q, t0, w in ((-24, 26, -9), (20, 27, 10)):                                               # two that will not stay back
        P, N = hr.top(f, [q, q + w * 0.4, q + w, q + w * 1.6], [t0, t0 + 6, t0 - 1, t0 - 15], (0.010, 0.060, 0.066, 0.030))
        L.add(P, N, 0.026, 0.016, 4, tone=0.30)
    return L


def beard():
    """Trimmed close on the cheeks, a hand's breadth at the chin; a moustache brushed out to the sides."""
    L = hr.Locks("beard")
    rng = np.random.default_rng(5)
    f = HEAD.bone
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    Q = lambda pts: np.array(pts, F)                                                              # noqa: E731

    def drape(line, h):
        """A line given as (way round, height) laid on the face."""
        q = Q(line)
        return hr.over(f, q[:, 0], q[:, 1], h)
    for sg in (-1, 1):
        for az, z0, z1, w in ((80, -0.105, -0.285, 0.056), (70, -0.170, -0.370, 0.062), (57, -0.225, -0.440, 0.066), (43, -0.270, -0.480, 0.064)):         # down the jaw
            P, N = drape([(az * sg, z0), ((az - 1) * sg, b.lerp(z0, z1, 0.4)), ((az - 4) * sg, b.lerp(z0, z1, 0.75)), ((az - 9 + j(2)) * sg, z1)], (0.006, 0.026, 0.034, 0.024))
            P[3] += A(0, -0.004, -0.012)
            L.add(P, N, w, 0.022, 5, tone=-0.1)
    chin = [(-0.095, -0.255, 0.052), (0.095, -0.255, 0.052), (-0.058, -0.300, 0.050), (0.060, -0.300, 0.050), (0.0, -0.322, 0.054), (-0.030, -0.336, 0.034), (0.034, -0.334, 0.034)]
    for i, (x, y, w) in enumerate(chin):                                                          # the chin: hanging, drawn together
        lo = -0.600 + 0.55 * abs(x) + j(0.008)
        P = Q([(x, y + 0.010, -0.375), (x * 1.04, y - 0.026, -0.430), (x * 0.86, y - 0.028, -0.505), (x * 0.45 + j(0.006), y + 0.004 + 0.02 * (i > 4), lo)])
        N = s.unit(np.stack([P[:, 0] * 2.0, P[:, 0] * 0 - 1, P[:, 0] * 0 - 0.12], 1))
        L.add(P, N, w, 0.028, 5, tone=0.05 + 0.10 * (i > 3))
    for sg in (-1, 1):
        for k, (dz, w, l) in enumerate(((0.000, 0.0200, 1.0), (0.013, 0.0170, 0.80))):              # the moustache
            x = A(0.006, 0.050, 0.098, 0.146) * F(l)
            z = A(-0.226, -0.236, -0.252, -0.262 + 0.010 * k) + F(dz)
            y = np.interp(x, HEAD.mx, HEAD.my) - A(0.022, 0.034, 0.030, 0.010)
            P = np.stack([x * sg, y, z], 1)
            N = s.unit(np.stack([x * 1.6 * sg, x * 0 - 1, x * 0 + 0.20], 1))
            L.add(P, N, w, 0.017, 5, tone=0.18, root=0.8)
    return L


def brows():
    L = hr.Locks("brow", 1)
    f = HEAD.bone
    for sg in (-1, 1):
        for x0, x1, z0, z1, w in ((0.050, 0.120, 0.080, 0.100, 0.0125), (0.085, 0.168, 0.090, 0.108, 0.0125), (0.130, 0.208, 0.100, 0.100, 0.0105), (0.165, 0.238, 0.102, 0.076, 0.0085)):
            x = np.linspace(x0, x1, 4)
            z = b.lerp(z0, z1, np.linspace(0, 1, 4)) + 0.004 * np.sin(np.linspace(0, np.pi, 4))
            y = hd.front(f, np.stack([x, z], 1))
            P = np.stack([x * sg, y - 0.002, z], 1).astype(F)
            N = s.unit(s.grad(f, P, 0.008))
            L.add(P, N, w, 0.0085, 3, tone=0.0, root=0.7)
    return L


def tufts(make):
    def f():
        L = make()
        p = L.piece()

        def put(p):
            L.put(p)
            p.O, p.P = world(p.O), world(p.P)
            return p
        return p, put
    return f


# ---------------------------------------------------------------- the lute, the quiver
LUTE_A, LUTE_N = s.unit(A(0.7235, -0.0127, 0.6902)), A(-0.02, -0.995, 0.02)
LUTE_N = s.unit(LUTE_N - LUTE_A * (LUTE_N @ LUTE_A))
LUTE_R = np.stack([LUTE_A, np.cross(LUTE_N, LUTE_A), LUTE_N]).astype(F)                        # along the neck, across, out of the face
ROSE = A(-0.0207, -0.3828, 1.2530)
PEAR_X = np.array([-0.222, -0.214, -0.185, -0.135, -0.070, 0.005, 0.080, 0.150, 0.212], F)
PEAR_W = np.array([0.012, 0.050, 0.098, 0.134, 0.150, 0.142, 0.110, 0.070, 0.034], F)
PEAR_D = np.array([0.006, 0.030, 0.064, 0.092, 0.106, 0.102, 0.080, 0.052, 0.026], F)


def lutely(p):
    """From the lute's own measure (along, across, out) to where it hangs."""
    p.L = p.P
    p.O = (p.O @ LUTE_R + ROSE).astype(F)
    p.P = (p.P @ LUTE_R + ROSE).astype(F)
    p.D = p.P - p.O
    return p


def bowl():
    n, m = len(PEAR_X), 8

    def spot(i, j):
        x, w, d = (s.prof(i, np.arange(n), v) for v in (PEAR_X, PEAR_W, PEAR_D))
        a = np.pi * j / (m - 1)
        r = 1 - 0.030 * np.abs(np.cos(a * 4.5)) ** 6                                             # the ribs meet in fine edges
        return np.stack([x, w * np.cos(a) * r, -d * np.sin(a) * r], 1).astype(F)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    i, j = i.ravel().astype(F), j.ravel().astype(F)
    P = spot(i, j)
    p = b.Piece("bowl", P * A(1, 0, 0) + A(0, 0, 0.0), P * A(0, 1, 1), b.sheet(n, m), at=dict(i=i, j=j))

    def put(p):
        p.P = spot(p.at["i"], p.at["j"])
        return lutely(p)
    return p, put


def face_():
    """The pale front with its rim, the rose cut in it."""
    n, m = len(PEAR_X), 7
    t = np.array([-1.035, -1.035, -0.94, 0, 0.94, 1.035, 1.035], F)
    z = np.array([-0.006, 0.005, 0.0065, 0.0065, 0.0065, 0.005, -0.006], F)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    i, j = i.ravel().astype(F), j.ravel().astype(F)

    def spot(i, j):
        x, w = s.prof(i, np.arange(n), PEAR_X), s.prof(i, np.arange(n), PEAR_W)
        return np.stack([x * 1.015, w * np.interp(j, np.arange(m), t), np.interp(j, np.arange(m), z)], 1).astype(F)
    P = spot(i, j)
    p = b.Piece("face", P * A(1, 1, 0) - A(0, 0, 0.05), P * A(0, 0, 0) + A(0, 0, 1), b.sheet(n, m), at=dict(i=i, j=j))

    def put(p):
        P = spot(p.at["i"], p.at["j"])
        r, a = np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0])
        cut = s.step(0.040, 0.037, r) * (1 - np.maximum(b.ridge(np.abs(np.sin(3 * a)) * r, 0.0050), b.ridge(r - 0.020, 0.0035)))
        P[:, 2] += 0.0018 * b.ridge(r - 0.0445, 0.0030) - 0.0045 * cut
        p.P = P
        p.at["cut"] = cut.astype(F)
        return lutely(p)
    return p, put


def fittings():
    """Neck, peg box, pegs, bridge."""
    pg = np.array(((0.80, 0, -0.60), (0, 1, 0), (0.60, 0, 0.80)), F)
    c = A(0.602, 0, -0.045)
    ps = [slab((0.385, 0, -0.006), (0.190, 0.0225, 0.0135)), slab(c, (0.062, 0.0230, 0.012), pg), slab((-0.128, 0, 0.012), (0.008, 0.050, 0.006))]
    for i in range(3):
        for sg in (-1, 1):
            q = lambda x, y: (A(x, y, 0) @ pg + c)                                              # noqa: E731
            ps.append(rod("peg", q(-0.032 + i * 0.030, sg * 0.020), q(-0.032 + i * 0.030, sg * 0.052), 0.0045, 0.0085, 5))
    p = b.join(ps, "neck")
    return p, lutely


def strings():
    ps = [rod("string", (-0.128, (i - 2) * 0.0165, 0.0185), (0.565, (i - 2) * 0.0070, 0.0105), 0.0021, 0.0018, 3, False) for i in range(5)]
    return b.join(ps, "string"), lutely


QF = s.frame(Q_WAY, (0, 1, 0))


def quiverly(p):
    p.L = p.P
    p.O = (p.O @ QF + Q_AT).astype(F)
    p.P = (p.P @ QF + Q_AT).astype(F)
    p.D = p.P - p.O
    return p


def quiver():
    n = 12
    sec = np.array([(-0.262, 0.010), (-0.258, 0.040), (-0.236, 0.056), (-0.222, 0.056), (-0.214, 0.049), (0.0, 0.056), (0.200, 0.061), (0.208, 0.069), (0.232, 0.071), (0.240, 0.064), (0.236, 0.054), (0.150, 0.048)], F)
    i, j = np.meshgrid(np.arange(len(sec)), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a = 2 * np.pi * j / n
    P = np.stack([sec[i, 0], sec[i, 1] * np.cos(a), sec[i, 1] * np.sin(a) * 0.86], 1).astype(F)
    p = b.Piece("quiver", P * A(1, 0, 0) - A(0, 0, 0) + np.where(i[:, None] > 9, 1, 0) * P * A(0, 2, 2), np.where(i[:, None] > 9, -1, 1) * P * A(0, 1, 1), b.sheet(len(sec), n, True), at=dict(row=i.astype(F)))
    p.P = P
    p.seams = {(r * n, (r + 1) * n) for r in range(len(sec) - 1)}
    return p, quiverly


def arrows():
    ps = []
    for i, (y, z, l) in enumerate(((0.022, 0.010, 0.395), (-0.024, 0.012, 0.425), (0.002, -0.024, 0.455))):
        ps.append(rod("shaft", (0.05, y, z), (l, y, z), 0.0058, 0.0055, 5))
        for k in range(3):
            g = deg(120 * k + 40 * i)
            w, v = A(0, np.cos(g), np.sin(g)), A(0, -np.sin(g), np.cos(g)) * 0.0022
            c = A(0, y, z)
            pts = [(l - 0.110, 0.005), (l - 0.090, 0.024), (l - 0.030, 0.029), (l - 0.010, 0.020), (l - 0.014, 0.005)]
            P = np.array([c + A(x, 0, 0) + w * h + v * sg for sg in (1, -1) for x, h in pts], F)
            q = [[0, 1, 2, 2], [0, 2, 3, 4], [6, 5, 7, 7], [7, 5, 9, 8]]
            p = b.Piece("fletch", np.tile(c + A(l - 0.05, 0, 0) + w * 0.012, (10, 1)), np.repeat([v, -v], 5, 0), q)
            p.P = P
            ps.append(p)
    p = b.join(ps, "arrow")
    p.at["feather"] = np.concatenate([np.full(len(x.O), float(x.name == "fletch"), F) for x in ps])
    return p, quiverly


def buttons():
    """Four on his left side, sewn to the vest's edge."""
    ps = []
    for i in range(4):
        z = 1.255 + i * 0.058
        x = float(gape(A(z))[0]) + 0.021
        o, d = A(x, 0.0, z), A(0.10, -1, 0)
        P = o + s.unit(d) * b.reach(coat, o[None], d[None], 0.4)[0]
        n = s.unit(s.grad(coat, P[None], 0.01))[0]
        M = s.frame(n)
        t = 2 * np.pi * np.arange(8) / 8
        rg = lambda r, h: P + n * h + (np.cos(t)[:, None] * M[1] + np.sin(t)[:, None] * M[2]) * r        # noqa: E731
        V = np.concatenate([rg(0.0125, 0.0), rg(0.0125, 0.006), rg(0.0080, 0.0095), [P + n * 0.0088]]).astype(F)
        q = b.sheet(3, 8, True).tolist() + [[16 + k, 16 + (k + 1) % 8, 24, 24] for k in range(8)]
        p = b.Piece("button", np.tile(P - n * 0.01, (25, 1)), V - P + n * 0.01, q)
        p.P = V
        ps.append(p)
    return b.join(ps, "button"), lambda p: p


def teeth():
    """Two rows on their gums, and the tongue: they show when the jaw drops."""
    ps = []
    for up in (True, False):
        a = np.linspace(-1, 1, 9)
        x = 0.088 * np.sin(a * 1.25) / np.sin(1.25)
        y = np.interp(np.abs(x), HEAD.mx, HEAD.my) + 0.032 + 0.05 * (a ** 2) * 0.6
        z = HEAD.mo["z"] + (-0.013 if up else -0.012)
        sg = 1 if up else -1
        rows = [(0.012, 0.0), (0.0, 0.0), (-0.002, 0.030), (0.010, 0.045)]
        P = np.concatenate([np.stack([x, y + dy, z + sg * dz + 0 * x], 1) for dy, dz in rows]).astype(F)
        p = b.Piece("teeth", P + A(0, 0.05, 0), np.tile(A(0, -1, 0), (len(P), 1)), b.sheet(4, 9), at=dict(row=np.repeat(np.arange(4.0), 9), a=np.tile(a, 4), low=np.full(36, float(not up), F)))
        p.P = P
        ps.append(cl.outward(p))
    a = np.linspace(-1, 1, 5)
    P = np.array([(0.052 * u * (1 - 0.25 * v), -0.300 + 0.05 * v ** 2 - 0.0 + 0.16 * (1 - v), HEAD.mo["z"] - 0.018 - 0.012 * u * u + 0.004 * v) for v in (0.0, 0.5, 1.0) for u in a], F)
    p = b.Piece("tongue", P - A(0, 0, 0.05), np.tile(A(0, 0, 1), (len(P), 1)), b.sheet(3, 5), at=dict(row=np.full(15, 9.0, F), a=np.tile(a, 3), low=np.ones(15, F)))
    p.P = P
    ps.append(cl.outward(p))
    p = b.join(ps, "teeth")

    def put(p):
        r, a = p.at["row"], p.at["a"]
        k = np.abs(np.mod(a * 4.0 + 0.0, 1.0) - 0.5)
        p.L = p.P.copy()
        p.P = world(p.P + A(0, 1, 0) * (0.004 * s.step(0.40, 0.5, k) * (r < 2.2) * (r < 8))[:, None])
        return p
    return p, put


PARTS = dict(
    head=(head, "whole", 3, dict(dense=3.0, full=True)), ear=(ear, "mirror", 2, dict(dense=1.9)), lid=(lid, "mirror", 2, dict(dense=2.6)), eye=(eye, "mirror", 2, dict(dense=3.0)), teeth=(teeth, "one", 2, dict(dense=1.3)),
    hand=(hand, "mirror", 3, dict(dense=2.3)), shirt=(shirt, "whole", 3, dict(dense=1.1, calm=8)), collar=(collar, "whole", 2, dict(dense=1.0)), yoke=(yoke, "whole", 2, dict(dense=0.8)), sleeve=(sleeve, "mirror", 3, dict(dense=1.05, calm=7)), vest=(vest, "whole", 3, dict(dense=1.05, calm=6)),
    button=(buttons, "one", 0, dict(dense=1.0, hard=True)), hose=(hose, "whole", 3, dict(dense=0.75, calm=8)), boot=(boot, "mirror", 3, dict(dense=1.05, calm=5)), sole=(sole, "mirror", 1, dict(dense=0.5, hard=True)), turned=(turned, "mirror", 3, dict(dense=1.0)),
    cuff=(cuff, "mirror", 3, dict(dense=1.2)), belt=(belt, "one", 2, dict(dense=0.9)), buckle=(buckle, "one", 0, dict(dense=1.6, hard=True)), strap=(strap, "one", 2, dict(dense=0.9)),
    bowl=(bowl, "one", 3, dict(dense=0.9)), face=(face_, "one", 4, dict(dense=1.6)), neck=(fittings, "one", 0, dict(dense=1.2, hard=True)), string=(strings, "one", 0, dict(dense=0.4, hard=True)),
    quiver=(quiver, "one", 2, dict(dense=0.8)), arrow=(arrows, "one", 0, dict(dense=1.0, hard=True)),
    hair=(tufts(mane), "one", 2, dict(dense=1.6, strips=5, strip=(0.075, 0.26), group="soft")), beard=(tufts(beard), "one", 2, dict(dense=1.6, strips=3, strip=(0.045, 0.12), group="soft")), brow=(tufts(brows), "one", 2, dict(dense=1.8, strips=1, strip=(0.034, 0.10), group="soft")),
)

# ---------------------------------------------------------------- paint
SKIN = ("#ad664a", "#e9b18e", "#ffdcbd")
WARM, HAIR = "#cf5f47", ("#5f1f0a", "#b64a18", "#ee8d42")
LINEN, VEST, HOSE, BOOT, DARK = ("#93805f", "#e4d6b6", "#fff8e8"), ("#34180c", "#743f22", "#b87a48"), ("#33231a", "#63452f", "#947050"), ("#1f120c", "#4b2f1f", "#8b6242"), ("#1c110b", "#3f291b", "#785439")
BRASS, WOOD, PALE = ("#5a370f", "#c08c34", "#ffe7a2"), ("#3a1a0b", "#7d4a26", "#b67a45"), ("#8a5526", "#d3a05a", "#f4d296")


def hide(k, mat, wear=0.5, seed=0, f=9):
    """Leather: a slow mottle, darker where it folds, rubbed pale and smooth on what sticks out."""
    c = k.three(mat, f, 0.17, 0.10, 0.60, 0.80, 0.70, seed)
    rub = np.clip(k.edge * 1.5 - 0.25, 0, 1) * s.step(0.25, 0.65, s.noise(k.P, 26, seed + 7))
    c = pt.over(c, mat[2], wear * rub)
    c = pt.over(c, mat[2], 0.16 * s.step(0.62, 0.80, s.noise(k.P, (55, 55, 24), seed + 2)))
    return c, 0.62 - 0.20 * rub + 0.10 * k.dent + 0.05 * pt.wander(k.P, 30, 4), k.grain(120, 0.05)


def paint(name, P, N, at):
    n = len(P)
    if name == "eye":
        g = s.unit(P * A(1, 1, 1) - world(HEAD.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ HEAD.T.T
        c = pt.iris(dict(gaze=at["gaze"], ex=g[:, 0], ez=g[:, 2]), ("#f3e9dc", "#4c8a55", "#16331f", "#9fd08a", 30.0, 12.0))
        return c, np.full(n, 0.10), np.zeros(n), None
    k = pt.Look(P, N, at)
    metal = np.zeros(n, F)
    if name in ("head", "ear", "lid", "hand"):
        c = pt.skin(k, SKIN, WARM, deep=0.32 if name in ("head", "lid") else 0.5)
        rough = 0.56 + 0.05 * pt.wander(P, 30, 2)
        bump = k.grain(170, 0.030)
        if name == "ear":
            c = pt.over(c, WARM, 0.34 * s.step(0.35, 0.95, at["t"]) + 0.10)
            c = pt.over(c, SKIN[0], 0.35 * np.clip(1 - k.ao, 0, 1))
        if name == "lid":
            c = pt.lid(k, at, SKIN, WARM, "#3a1a10")
            c = pt.over(c, "#b8705c", 0.7 * s.step(0.6, 0.1, at["row"]))
        if name == "hand":
            c, rough = palm(k, c, rough, at)
        if name == "head":
            L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
            X = np.abs(L[:, 0])
            tip = A(*HEAD.M["tip"][0])
            c = pt.over(c, WARM, 0.46 * k.spot(tip + A(0, -0.02, 0.0), (0.055, 0.07, 0.045)))
            c = pt.over(c, SKIN[2], 0.42 * k.spot((0, -0.43, -0.070), (0.015, 0.09, 0.075)))
            c = pt.over(c, WARM, 0.36 * k.spot((0.185, -0.285, -0.125), (0.085, 0.13, 0.062)))
            c = pt.over(c, SKIN[2], 0.30 * k.spot((0, -0.36, 0.19), (0.17, 0.12, 0.070)))
            c = pt.over(c, "#e3a184", 0.78 * k.spot((0.140, -0.35, -0.062), (0.090, 0.12, 0.036), 3))      # thin skin under the eye: kept clear of the shadow there
            c = pt.over(c, SKIN[0], 0.16 * k.spot((0.140, -0.35, 0.050), (0.085, 0.08, 0.026)))           # the hollow under the brow
            fr = s.spots(L, 46, 0.24, 4) * (k.spot((0.13, -0.33, -0.105), (0.125, 0.14, 0.055)) + 0.35 * k.spot((0.0, -0.36, 0.15), (0.2, 0.2, 0.08)))
            c = pt.glaze(c, "#c07a50", 0.70 * fr)
            _, red = HEAD.lips(L)
            y = np.interp(X, HEAD.mx, HEAD.my)
            lip = s.step(-0.004, 0.004, red) * (L[:, 1] < y + 0.035) * (X < HEAD.mo["w"] * 1.03)
            low = L[:, 2] < HEAD.zm(X)
            c = pt.over(c, "#b9604f", 0.72 * lip)
            c = pt.over(c, "#e39a86", 0.48 * lip * low * np.clip(k.N[:, 2] * 1.4 - 0.1, 0, 1))
            rough = rough - 0.16 * lip
            gap = b.ridge(L[:, 2] - HEAD.zm(X), 0.0055) * s.step(1.12, 1.0, X / HEAD.mo["w"]) * (L[:, 1] < y + 0.05)
            c = pt.over(c, "#5a2219", 0.80 * gap)
            ins = s.step(3.0, 3.8, at["mr"]) if "mr" in at else 0
            c = pt.over(c, "#6a231f", ins)
            c = pt.over(c, "#3c0f10", s.step(4.6, 5.6, at["mr"]))
            rim = at["er"]
            c = pt.over(c, "#c5806c", 0.65 * s.step(2.2, 3.0, rim) * (L[:, 2] < 0.004))                   # the wet edge of the lower lid
            c = pt.over(c, "#5a2f20", 0.40 * b.ridge(rim - 2.0, 0.28) * (L[:, 2] < 0.004))                # the lower lashes
            nos = s.ell(np.stack([X, L[:, 1], L[:, 2]], 1), HEAD.M["hole"][0], A(*HEAD.M["hole"][1]) * 1.05, s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14))
            c = pt.over(c, "#5a2418", 0.85 * s.step(0.0015, -0.003, nos))
            sc, bd = grown(L)
            st = np.clip(0.5 + 0.5 * hr.strands(np.mod(np.arctan2(L[:, 0], -L[:, 1]) * 5.0, 1.0), L[:, 2] * 3, 1), 0, 1)
            fur = pt.mix(pt.hexa(HAIR[0]), pt.hexa(HAIR[1]), 0.25 + 0.65 * st + 0.30 * sc * s.step(-0.05, 0.15, L[:, 1]))
            c = pt.mix(c, fur, np.clip(np.maximum(sc, bd * 0.94), 0, 1))
            rough = pt.mix(rough[:, None], np.full((n, 1), 0.6, F), np.clip(np.maximum(sc, bd), 0, 1))[:, 0]
        return c, rough, metal, bump
    if name == "teeth":
        r, a = at["row"], at["a"]
        c = np.zeros((n, 3), F) + pt.hexa("#f0e4cc")
        c = pt.over(c, "#b98d68", 0.55 * s.step(0.40, 0.5, np.abs(np.mod(a * 4.0, 1.0) - 0.5)))
        c = pt.over(c, "#c26a62", s.step(1.55, 1.95, r))
        c = pt.over(c, "#c65f5a", (r > 5) * 1.0)
        return c * (0.35 + 0.65 * k.ao[:, None]), np.full(n, 0.25), metal, None
    if name in ("hair", "beard", "brow"):
        u, v = at["u"], at["v"]
        kd = at["kind"]
        st = np.clip(0.62 + 0.55 * hr.strands(v, u, kd) + 0.25 * k.mid, 0, 1)
        tone = {"hair": np.array([-0.16, -0.05, 0.05, 0.14, 0.24], F), "beard": np.array([-0.06, 0.05, 0.16], F), "brow": np.array([-0.10], F)}[name][np.round(kd).astype(int)]
        t = np.clip(st * 0.75 + tone + 0.28 * s.step(0.25, 0.75, u) - 0.18 * s.step(0.22, 0.0, u) + 0.10 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)), 0, 1)
        d, m, l = (pt.hexa(x) for x in HAIR)
        c = np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1))
        return c, 0.50 - 0.10 * st, metal, None
    if name in ("shirt", "collar", "sleeve", "yoke"):
        c = k.three(LINEN, 8, 0.07, 0.10, 0.45, 0.62, 0.50, 2, 0.22)
        c = pt.over(c, "#c9b48c", 0.22 * np.clip(k.dent * 1.3, 0, 1))
        if name == "sleeve":
            x = np.abs(P[:, 0])
            c = pt.over(c, "#b79e74", 0.30 * s.step(0.80, 0.88, x))
        if name == "shirt":
            e = np.abs(P[:, 0]) - slit(P[:, 2])
            c = pt.over(c, "#a88f66", 0.75 * pt.line(e - 0.011, 0.0022) * pt.dashes(P[:, 2], 62) * (P[:, 2] > 1.64))
        return c, 0.86 + 0.05 * pt.wander(P, 40, 3), metal, k.grain(300, 0.10)
    if name == "hose":
        c = k.three(HOSE, 9, 0.12, 0.12, 0.45, 0.70, 0.62, 4, 0.22)
        c = pt.over(c, HOSE[2], 0.22 * s.step(0.55, 0.8, s.noise(P, 24, 9)) * b.ridge(P[:, 2] - 0.655, 0.05) * (P[:, 1] < -0.03))   # worn at the knee
        return c, 0.90 + 0.04 * pt.wander(P, 40, 3), metal, k.grain(260, 0.13)
    if name == "vest":
        c, rough, bump = hide(k, VEST, 0.55, 1, 7)
        r = at["rim"]
        on = (at["in"] < 0.5)
        c = pt.over(c, "#e3bd84", 0.85 * pt.line(r - 0.66, 0.036) * pt.dashes(P[:, 2] * 0.8 + np.arctan2(P[:, 0], -P[:, 1]) * 0.10, 64) * on)
        c = pt.over(c, VEST[2], 0.30 * s.step(0.86, 1.0, r) * on)
        c = pt.over(c, VEST[0], 0.55 * at["back"])
        sd = pt.line(np.abs(np.arctan2(np.abs(P[:, 0]), -P[:, 1])) - 1.62, 0.018) * (P[:, 2] < 1.62)                 # the side seam
        c = pt.glaze(c, "#6b4a34", 0.6 * sd)
        return c, rough, metal, bump
    if name in ("boot", "turned", "cuff", "belt", "strap", "quiver"):
        mat = dict(boot=BOOT, turned=VEST, cuff=VEST, belt=DARK, strap=DARK, quiver=VEST)[name]
        c, rough, bump = hide(k, mat, 0.60, dict(boot=3, turned=5, cuff=6, belt=8, strap=9, quiver=10)[name], 10)
        if name == "boot":
            c = pt.over(c, "#7a6a52", 0.32 * s.step(0.10, 0.02, P[:, 2]) * s.step(0.3, 0.7, s.noise(P, 14, 2)))   # the road's dust
            q = (np.stack([np.abs(P[:, 0]), P[:, 1]], 1) - A(FX, 0)) @ TURN
            c = pt.over(c, "#c49a66", 0.7 * pt.line(q[:, 1] + 0.205 - 0.9 * q[:, 0] ** 2 * 8, 0.0030) * pt.dashes(q[:, 0], 60) * (P[:, 2] < 0.15))
            c = pt.glaze(c, "#5a4030", 0.7 * pt.line(q[:, 0], 0.0030) * (P[:, 1] > 0.0) * (P[:, 2] > 0.05))      # the seam up the back
        if name == "turned":
            c = pt.over(c, "#e3bd84", 0.8 * pt.line(at["i"] - 5.35, 0.10) * pt.dashes(np.arctan2(np.abs(P[:, 0]) - FX, P[:, 1]) / 6.283, 34) * (at["in"] < 0.4))
            c = pt.over(c, BOOT[0], 0.5 * s.step(1.6, 0.6, at["i"]))
        if name == "cuff":
            x = np.abs(P[:, 0])
            t = np.arctan2(P[:, 1], P[:, 2] - 1.815) / 6.283
            c = pt.over(c, "#e3bd84", 0.8 * (pt.line(x - 0.880, 0.0022) + pt.line(x - 0.957, 0.0022)) * pt.dashes(t, 22))
            w = np.abs(P[:, 1])
        if name == "belt":
            c = pt.over(c, "#a87c50", 0.75 * pt.line(np.abs(at["across"]) - 0.74, 0.055) * pt.dashes(np.arctan2(P[:, 0], P[:, 1]) / 6.283, 90) * (at["h"] > 0.8))
        if name == "strap":
            c = pt.over(c, "#a87c50", 0.70 * pt.line(np.abs(at["across"]) - 0.70, 0.07) * pt.dashes(P[:, 2], 40) * (at["h"] > 0.8))
        if name == "quiver":
            r, x = at["row"], at["L0"]
            t = np.arctan2(at["L2"], at["L1"]) / 6.283
            c = pt.over(c, "#e3bd84", 0.75 * (pt.line(x + 0.200, 0.0024) + pt.line(x - 0.192, 0.0024)) * pt.dashes(t, 26))
            c = pt.over(c, VEST[2], 0.45 * (pt.line(x - 0.02, 0.012) * pt.line(np.sin(t * 6.283 * 3), 0.5) + pt.line(np.abs(x - 0.02) - 0.034, 0.003)))
            c = pt.over(c, "#120a06", s.step(10.2, 10.9, r))
        return c, rough, metal, bump
    if name == "sole":
        c = k.three(("#160d08", "#33221a", "#5c4332"), 14, 0.14)
        return c, np.full(n, 0.78), metal, None
    if name in ("buckle", "button"):
        c = k.three(BRASS, 20, 0.10, 0.18, 0.6, 0.7, 0.8, 3)
        return c, np.full(n, 0.34) + 0.12 * k.dent, np.full(n, 0.85, F), None
    if name == "bowl":
        a = np.pi * at["j"] / 7
        rib = np.mod(a * 4.5 / np.pi + 0.5, 1.0)
        c = k.three(WOOD, 10, 0.12, 0.12, 0.3, 0.5, 0.6, 2)
        c = pt.over(c, WOOD[2], 0.42 * (np.floor(a * 4.5 / np.pi + 0.5) % 2))                              # ribs of two woods
        c = pt.glaze(c, "#4a2814", 0.8 * s.step(0.06, 0.0, np.minimum(rib, 1 - rib)))
        c = pt.glaze(c, "#a5734a", 0.45 * s.step(0.5, 0.75, s.noise(np.stack([at["L0"] * 0.15, at["L1"], at["L2"]], 1), 90, 3)))
        return c, np.full(n, 0.34), metal, None
    if name == "face":
        x, y = at["L0"], at["L1"]
        r = np.hypot(x, y)
        c = k.three(PALE, 9, 0.10, 0.08, 0.2, 0.4, 0.45, 3)
        c = pt.glaze(c, "#c08a50", 0.45 * s.step(0.52, 0.76, s.noise(np.stack([x * 0.12, y, y * 0], 1), 95, 3)))
        w = np.interp(x, PEAR_X, PEAR_W)
        c = pt.over(c, "#4a2412", 0.85 * s.step(0.0085, 0.0060, w * 1.03 - np.abs(y)))
        c = pt.over(c, "#4a260f", 0.85 * pt.line(r - 0.0475, 0.0025))
        c = pt.over(c, "#1a0d07", at["cut"])
        c = pt.over(c, "#8a5a2c", 0.35 * pt.line(s.norm(np.stack([x + 0.075, y + 0.03], 1)), 0.045))                # rubbed by the hand that plays
        return c, 0.36 + 0.2 * at["cut"], metal, None
    if name == "neck":
        x, y, z = at["L0"], at["L1"], at["L2"]
        c = k.three(WOOD, 12, 0.10, 0.14, 0.5, 0.4, 0.6, 5)
        fret = np.abs(np.mod(x - 0.210, 0.046) - 0.023)
        c = pt.over(c, "#2a140a", 0.75 * (z > 0.004) * (x > 0.19) * (x < 0.57))
        c = pt.over(c, "#efe0b8", 0.9 * s.step(0.0190, 0.0205, fret) * (z > 0.004) * (x > 0.205) * (x < 0.565))
        return c, np.full(n, 0.38), metal, None
    if name == "string":
        return np.zeros((n, 3), F) + pt.hexa("#eadfc2"), np.full(n, 0.4), metal, None
    if name == "arrow":
        c = k.three(("#6d4a26", "#b98f58", "#e2c28c"), 20, 0.10)
        fl = k.three(("#6a1a0c", "#b4401a", "#ec8a50"), 30, 0.12)
        fl = pt.glaze(fl, "#8a3a20", 0.5 * s.step(0.2, 0.9, np.sin(at["L0"] * 620 + np.hypot(at["L1"], at["L2"]) * 300)))
        return pt.mix(c, fl, s.step(0.4, 0.6, at["feather"])), np.full(n, 0.75), metal, None
    raise KeyError(name)


def palm(k, c, rough, at):
    """Knuckles and tips redder, the palm paler, nails set in their beds."""
    L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
    f = s.parts(lambda P: np.stack([v for v in (lambda d: (d["_knuckle"], d["_crease"]))(hv.field(P, HANDS))], 1), L)
    pale = s.step(0.05, -0.12, L[:, 2] - 0.0) * s.step(1.4, 0.9, L[:, 0])
    c = pt.over(c, "#f6cdb6", 0.80 * pale * (0.35 + 0.65 * k.ao))
    c = pt.over(c, WARM, 0.22 * f[:, 0] * (1 - pale))
    c = pt.glaze(c, "#c08a70", (0.24 - 0.10 * pale) * f[:, 1])
    kk, tip = nails(L)
    c = pt.over(c, WARM, 0.26 * tip)
    c = pt.glaze(c, "#a86a54", 0.55 * b.ridge(kk[0] - 1.05, 0.09) * kk[2])
    pl = s.step(1.02, 0.95, kk[0]) * kk[2]
    q = np.zeros_like(c) + pt.hexa("#eebaa4")
    q = pt.over(q, "#fff2e6", 0.9 * s.step(0.70, 0.80, kk[1]))
    q = pt.over(q, "#ffe6d8", 0.5 * s.step(-0.60, -0.85, kk[1]))
    c = pt.mix(c, q, pl)
    return c, rough - 0.24 * pl


def nails(L):
    """How far into a nail (1 at its border), how far along it, and whether the point is on top; and nearness to a tip."""
    e, x, on, tip = np.full(len(L), 9.0, F), np.zeros(len(L), F), np.zeros(len(L), F), np.zeros(len(L), F)
    for nm, J, U, fat in hv.digits(HANDS):
        u, r = s.unit(J[3] - J[2]), fat[3]
        q = L - J[3]
        a = q @ u / r / 0.98 + 0.05
        c = q @ np.cross(U[2], u) / r / (0.86 if nm == "thumb" else 0.78)
        d = (np.abs(a) ** 3 + np.abs(c) ** 3 + 1e-9) ** (1 / 3)
        t = s.step(0.10, 0.32, q @ U[2] / r) * (s.norm(q) < 2.4 * r)
        k = (t > 0) & (d < e)
        e, x, on = np.where(k, d, e), np.where(k, a, x), np.where(k, t, on)
        tip = np.maximum(tip, np.exp(-(s.norm(q) / (1.7 * r)) ** 2))
    return (e, x, on), tip


HZ_AZ, HZ = (0, 24, 42, 56, 66, 74, 80, 92, 100, 130, 180), (0.262, 0.252, 0.222, 0.165, 0.080, -0.030, -0.040, 0.010, -0.060, -0.190, -0.255)
BZ = (0, 9, 16, 24, 32, 42, 55, 68, 80, 88), (-0.352, -0.348, -0.330, -0.262, -0.222, -0.208, -0.180, -0.120, -0.020, 0.030)


def grown(L):
    """Where hair grows on the head's own skin: the scalp behind the hairline, and the beard's ground."""
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -(L[:, 1] - 0.0)))
    w = 0.010 * (s.noise(L, 30, 3) - 0.5) + 0.010 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    sc = s.step(-0.008, 0.012, L[:, 2] - np.interp(az, HZ_AZ, HZ) + w)
    bd = s.step(0.008, -0.016, L[:, 2] - np.interp(az, *BZ) + w) * s.step(90, 82, az) * s.step(-0.03, 0.03, L[:, 2] - np.interp(L[:, 1], (-0.33, -0.20, -0.08, 0.06), (-0.60, -0.50, -0.37, -0.22)) + w)
    return sc.astype(F), bd.astype(F)


# ---------------------------------------------------------------- weights
SIDE = ("control-toe-roll", "control-heel-roll")
BONES = ["hips", "spine", "chest", "head", "jaw"] + [f"{n}.{x}" for x in "lr" for n in ("eye", "lid", "upperarm", "lowerarm", "wrist", "hand", "upperleg", "lowerleg", "foot", "toes")] + [f"{f}.{k}.{x}" for x in "lr" for f in ("index", "middle", "ring", "little", "thumb") for k in (1, 2, 3)]


def torso(P):
    """A garment on the trunk and the arms: the shoulder rounds over as the arm comes down."""
    ax, z, l = np.abs(P[:, 0]), P[:, 2], P[:, 0] >= 0
    a = np.maximum(s.step(0.325, 0.415, ax), s.step(0.180, 0.325, ax) * s.step(1.60, 1.74, z))
    e = s.step(0.560, 0.718, ax)
    h, c = s.step(1.16, 1.33, z), s.step(1.42, 1.64, z)
    t = 1 - a
    out = {"hips": t * (1 - h), "spine": t * h * (1 - c), "chest": t * h * c}
    for x, k in (("l", l), ("r", ~l)):
        out["upperarm." + x], out["lowerarm." + x] = a * (1 - e) * k, a * e * k
    return out


def legs(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = s.step(1.115, 0.960, z - 0.25 * np.clip(np.abs(x) - 0.14, 0, 0.1))
    n = s.step(0.725, 0.565, z)
    d = z - 0.55 * np.clip(-y - 0.02, 0, 0.12)
    f = s.step(0.205, 0.095, d)
    t = s.step(-0.105, -0.165, y) * f
    out = {"hips": 1 - a}
    l = s.step(-0.035, 0.035, x)
    for q, k in (("l", l), ("r", 1 - l)):
        out["upperleg." + q], out["lowerleg." + q], out["foot." + q], out["toes." + q] = a * (1 - n) * k, a * n * (1 - f) * k, a * n * f * (1 - t) * k, a * n * f * t * k
    return out


def jaw(L, mr=None, mk=None):
    x, y, z = np.abs(L[:, 0]), L[:, 1], L[:, 2]
    zl = np.where(x < HEAD.mo["w"], HEAD.zm(x), np.interp(y, (-0.30, 0.02), (HEAD.zm(A(HEAD.mo["w"]))[0], -0.150)))
    w = np.where(x < HEAD.mo["w"] * 1.05, 0.010, 0.045)
    j = s.step(0.4, -1.0, (z - zl) / w) * s.step(0.09, -0.09, y)
    j = j * s.step(-0.66, -0.50, z + 0.25 * np.clip(y + 0.25, 0, 1) * -1)
    if mr is not None:
        up = mk
        j = np.where(mr > 0.5, np.where(up < 0.48, 0.0, np.where(up > 0.52, 1.0, 0.5)), j)
    return j


def density(name, p):
    """Where the picture's room goes: the face first, the scalp and what a collar hides last."""
    if name != "head":
        return None
    L = p.L
    sc, _ = grown(L)
    w = np.where(sc > 0.6, 0.34, 1.0)
    w = w * (1 - 0.42 * s.step(-0.46, -0.74, L[:, 2])) * (1 - 0.25 * s.step(-0.05, 0.12, L[:, 1]))
    return np.where(p.at["ring"][:, 0] > 1.5, w * np.where(p.at["ring"][:, 1] > 3.5, 0.5, 1.25), w).astype(F)


def cut(name, p):
    """More seams, once the piece has its form: the scalp is laid out apart, its edge lies under the hair."""
    if name != "head":
        return set()
    sc, _ = grown(p.L)
    return b.between(p.Q, sc[p.Q].min(1) > 0.6)


def spread(name, p):
    """The head opened out like a map: round it, and up."""
    return hd.opened(p)


def weights(name, P, p):
    one = np.ones(len(P), F)
    if name in ("collar", "yoke"):
        return torso(P * A(0.74, 1, 1))
    if name in ("shirt", "sleeve", "button"):
        return torso(P)
    if name == "strap":
        return torso(P * A(0.6, 1, 1))
    if name == "vest":
        return torso(P * A(0.76, 1, 1))
    if name in ("hose", "boot", "sole", "turned"):
        return legs(P)
    if name in ("belt", "buckle"):
        return {"hips": one}
    if name in ("bowl", "face", "neck", "string", "quiver", "arrow"):
        return {"chest": one}
    if name == "cuff":
        return {"lowerarm.l": one}
    if name == "hand":
        L = p.L
        nm, W = hv.weights(L, HANDS)
        k = s.step(-0.02, -0.26, L[:, 0])
        out = {f"{n}.l": W[:, i] * (1 - k) for i, n in enumerate(nm)}
        out["lowerarm.l"] = k
        return out
    if name in ("eye", "lid"):
        return {name + ".l": one}
    if name in ("ear", "brow", "hair"):
        return {"head": one}
    L = (P - AT) / H
    if name == "teeth":
        return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
    if name == "beard":
        j = jaw(L)
        j = np.where(L[:, 2] > -0.292, j * (np.abs(L[:, 0]) > 0.17), j)
        return {"jaw": j, "head": 1 - j}
    kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
    mk = np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi
    j = jaw(L, np.where(kind > 1.5, r - 0.5, 0), mk)
    n = s.step(-0.52, -0.84, L[:, 2])
    return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "chest": n}

# ---------------------------------------------------------------- the file
FILE, NAME = "party__bard.glb", "bard"
# how the fingers rest until a clip moves them: the left hand round the lute's neck, the right one over its strings
REST = dict(l=dict(f=(46, 58, 36), more=(0, 3, 4, 2), close=0.55, t=(6, 14, 20), across=34), r=dict(f=(26, 40, 26), more=(0, 3, 6, 9), close=0.55, t=(8, 14, 16), across=22))
