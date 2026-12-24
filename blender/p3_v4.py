"""The bard's player. Fair, freckled, in her twenties, long red hair parted off the middle and tucked behind her left ear; a
brown knitted cardigan open over a cream shirt, a blue striped scarf wound once round and knotted. She writes, thinks
with the pencil at her chin, and tucks her hair back.

What she is made to do: sit with one forearm down and the pencil hand up, write, turn to her left, throw both arms up. Her
elbows bend past a right angle, her wrists nearly to one; her neck turns 28 degrees and her hair must come with it.

Measures (metres in the seat's space; the table's top is at 0.75): head 0.252, chin 0.921, crown 1.168, shoulder 0.822 and
0.115 out, elbow 0.786, wrist 0.784 and 0.338 forward; shoulders 0.33 wide; hand 0.13 from wrist to fingertip, 0.52 of a head: the
skeleton's own, less than the 0.62 the plan asks, and kept because every clip's grip is measured on it.
Worn from the skin out: shirt (cotton, 0.004) / cardigan (wool, 0.008, ribbed at its edge and cuffs) / scarf (wool, two
turns of cloth, fringed).
"""
import numpy as np

import base_v4 as b
import body_v4 as bd
import cloth_v4 as cl
import hair_v4 as hr
import hand_v3 as hv
import head_v4 as hd
import p34_v4 as pp
import paint_v4 as pt
import sdf_v3 as s
from p34_v4 import BONES, U, m  # noqa: F401
from sdf_v3 import A, F

NECK = ((0, 0.075, -0.20), (0, 0.150, -0.95))
ROWS = hd.ROWS.copy()                                                                              # a shorter chin than the net was drawn for
ROWS[18:, 0] = (-0.390, -0.444, -0.471)
ROWS[18:, 1] = (-0.350, -0.392, -0.420)
ROWS[18:, 2] = (-0.300, -0.318, -0.350)


def under_jaw(P):
    """The soft skin from the chin's underside back to the throat."""
    d = s.ell(P, (0, -0.050, -0.372), (0.138, 0.190, 0.098), s.rot((1, 0, 0), -17))
    return s.smin(d, s.ell(b.mirror(P), (0.134, 0.085, -0.340), (0.066, 0.090, 0.150)), 0.08)              # and below the ear, where the jaw's corner meets the neck


HEAD = pp.Face(
    rows=ROWS, under=under_jaw,
    neck=NECK, neck_r=(0.146, 0.158), sterno=0.018, adam=0.0, neck_net=pp.neck_rings(NECK, ((-0.520, -0.625), (-0.625, -0.700), (-0.780, -0.820), (-0.950, -0.960))),
    forehead=((0, -0.115, 0.170), (0.250, 0.290, 0.230)), glabella=(-0.362, 0.050), brow=((0.055, -0.358, 0.072), (0.125, -0.340, 0.098), (0.200, -0.284, 0.092), (0.250, -0.200, 0.050)), brow_r=(0.020, 0.022, 0.022, 0.018),
    maxilla=((0, -0.145, -0.112), (0.240, 0.234, 0.246)), malar=((0.138, -0.306, -0.082), (0.208, -0.226, -0.078), (0.254, -0.100, -0.058), (0.278, 0.010, -0.048)), malar_r=(0.050, 0.047, 0.027, 0.016), cheek_fat=0.070,
    jaw=((0.214, 0.045, -0.148), (0.194, 0.010, -0.272), (0.128, -0.158, -0.392), (0.040, -0.264, -0.444)), jaw_r=(0.030, 0.032, 0.032, 0.034), mandible=((0, -0.072, -0.245), (0.212, 0.244, 0.196)),
    chin=((0, -0.290, -0.424), (0.054, 0.048, 0.050)), muzzle=((0, -0.240, -0.268), (0.130, 0.136, 0.114)), mastoid=((0.186, 0.085, -0.120), (0.080, 0.105, 0.125)),
    socket=((0.138, -0.424, 0.010), (0.092, 0.078, 0.050)), ridge=((0.040, -0.358), (0.005, -0.362), (-0.050, -0.394), (-0.100, -0.424), (-0.134, -0.444), (-0.154, -0.440), (-0.176, -0.412)),
    nose_w=((0.040, 0.019, 0.072), (0.000, 0.014, 0.054), (-0.050, 0.016, 0.052), (-0.100, 0.019, 0.056), (-0.140, 0.024, 0.054), (-0.176, 0.018, 0.046)), nose_z=-0.172,
    tip=((0, -0.432, -0.137), (0.031, 0.030, 0.029)), wing=((0.040, -0.390, -0.147), (0.019, 0.041, 0.026)), hole=((0.0205, -0.421, -0.171), (0.0092, 0.0235, 0.0130)),
    eye=(0.130, -0.312, 0.0), r=0.072, wide=59, up=20.5, low=27.5, tilt=4.0, fold=6.0, fold_deep=0.0035, mouth=dict(w=0.114, z=-0.268, smile=0.026, bow=0.011, up=0.031, low=0.041, fat_up=0.0115, fat_low=0.0150), ear=(0.288, 0.052, -0.062))
H = 0.465
HANDS = hv.make(long=(0.86, 0.96, 0.88, 0.67), meat=0.92, bone=0.30, arm=(0.62, 0.205), fat=((0.122, 0.109, 0.095, 0.076), (0.125, 0.112, 0.098, 0.078), (0.119, 0.106, 0.092, 0.074), (0.104, 0.091, 0.080, 0.064)), tfat=(0.174, 0.146, 0.128, 0.095))
RED = ("#64200a", "#b8481a", "#ee8c48")
K = pp.Folk(HEAD, H, HANDS, 0.067, (0.1146, 0.004, 0.822), (0.2216, -0.118, 0.786), (0.1314, -0.338, 0.784), bd.Human(wide=0.88, deep=0.90, limb=0.86), ("#bd7458", "#f0bf9f", "#ffe6d2"), "#dc7562", RED,
            ("#f8efe4", "#3f8f7c", "#153f38", "#9fdcc0", 30.0, 12.5), lip="#c4605a", lip_hi="#f0a596", under="#f3c4a8", freckle="#cf8a60", blush=0.42, palm="#fbdcc8", nail=("#f3c4b2", "#fff5ee"), lash="#4a2010", low_lash=0.12, ear_n=13, ear_tall=0.225, brow_tone=-0.02)
AT, HAND, world = K.AT, K.HAND, K.world

HZ_AZ, HZ = (0, 14, 28, 42, 56, 66, 74, 82, 92, 100, 130, 180), (0.335, 0.325, 0.295, 0.235, 0.160, 0.085, 0.020, -0.020, 0.010, -0.080, -0.260, -0.330)


def grown(L):
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    w = 0.010 * (s.noise(L, 30, 3) - 0.5) + 0.008 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    return s.step(-0.008, 0.012, L[:, 2] - np.interp(az, HZ_AZ, HZ) + w).astype(F), np.zeros(len(L), F)


K.grown = grown


# ---------------------------------------------------------------- what she wears
def bust(P):
    return s.smin(K.trunk(P), s.ell(b.mirror(P), (0.098, -0.118, 1.345), (0.102, 0.068, 0.094)), 0.090)


def slope(P, up=0.0):
    return (P[:, 2] - (1.672 + up - 0.50 * np.abs(P[:, 0]))) * 0.88


def wool(P):
    return np.maximum(bust(P) - 0.030, slope(P, 0.030))


def gap(z):
    return 0.052 + 0.062 * s.step(1.05, 1.56, z)


FRONT = [((0.245, 1.400), (0.185, 1.330), (0.120, 1.275)), ((0.250, 1.340), (0.190, 1.220), (0.125, 1.130)), ((0.215, 1.090), (0.150, 1.060), (0.080, 1.070)), ((0.220, 0.990), (0.150, 0.955), (0.085, 0.975)), ((0.130, 1.555), (0.150, 1.480), (0.145, 1.400)), ((0.215, 0.900), (0.140, 0.885), (0.075, 0.900))]
BACK = [((0.235, 1.400), (0.170, 1.330), (0.080, 1.300)), ((0.225, 1.120), (0.130, 1.080), (0.030, 1.095)), ((0.220, 1.020), (0.140, 0.985), (0.050, 0.990)), ((0.205, 1.300), (0.150, 1.210), (0.120, 1.110)), ((0.215, 0.920), (0.120, 0.895), (0.020, 0.905))]
COLS = (0, 0.085, 0.20, 0.34, 0.50, 0.66, 0.83, 1.0)


def cardigan():
    return K.coat("coat", wool, gap, (0.458, 0.520, 0.585, 0.645, 0.700, 0.750, 0.792), (0.30, 0.62, 0.86, 1.0), COLS, 0.225, (0.118, 0.105), dict(front=FRONT, back=BACK), 0.024, 0.0095, bust, 0.015, 0.0095)


def shirt():
    f = lambda P: bust(P) - 0.004                                                                # noqa: E731
    return K.front("shirt", f, (0.458, 0.53, 0.60, 0.67, 0.74, 0.80, 0.845), lambda z: np.minimum(gap(z) + 0.125, 0.205), m_=5, fold=[((0.02, 1.13), (0.07, 1.20), (0.13, 1.26)), ((0.015, 1.02), (0.06, 1.05), (0.12, 1.09)), ((0.02, 1.32), (0.05, 1.41), (0.09, 1.48))])


def sleeve():
    return K.sleeve((-0.36, -0.06, 0.16, 0.42, 0.68, 0.86, 1.0, 1.10, 1.26, 1.50, 1.73, 1.89), ((-0.36, 0.026), (-0.10, 0.052), (0.0, 0.055), (0.30, 0.0510), (0.68, 0.0470), (1.0, 0.0470), (1.2, 0.0460), (1.45, 0.0430), (1.70, 0.0395), (1.82, 0.0325), (1.90, 0.0240)), 1.0, 0.0085, 11)


def cuff():
    return K.cuff(-0.034, 0.010, 0.0262, 0.0238, 22)


# the scarf: once round, lying on the collar, its folds running with it; a knot, and two ends down the front
LOOP = np.array([(0.004, 0.086, 0.884), (0.050, 0.070, 0.890), (0.079, 0.026, 0.890), (0.082, -0.028, 0.878), (0.052, -0.072, 0.860), (0.006, -0.088, 0.848), (-0.044, -0.076, 0.858), (-0.079, -0.034, 0.876), (-0.080, 0.022, 0.890), (-0.050, 0.068, 0.891)], F) * F(U)


def ringline(t):
    """A smooth closed line through LOOP, t from 0 to 1 round it."""
    n = len(LOOP)
    c = s.curve(np.vstack([LOOP, LOOP, LOOP]), 721)
    u = (np.asarray(t) % 1.0 + 1.0) * n / (3 * n - 1) * 720
    return np.stack([np.interp(u, np.arange(721), c[:, k]) for k in range(3)], -1).astype(F)


def loop():
    n, ar = 18, 10
    p = b.ringed(ringline(np.arange(n) / n), ar, 0.04, name="scarf")

    def put(p):
        t = (np.arctan2(p.at["sn"], p.at["cs"]) / (2 * np.pi)) % 1.0
        a = np.arctan2(p.at["sa"], p.at["ca"])                                                  # 0 on the side away from the neck
        c = ringline(t)
        d = s.unit(ringline(t + 0.004) - ringline(t - 0.004))
        e = s.unit(c * A(1, 1, 0) - A(0, 0.0, 0) - d * ((c * A(1, 1, 0)) * d).sum(1, keepdims=True))
        f = np.cross(d, e)
        f = f * np.sign(f[:, 2:3])
        lean = 0.50 + 0.12 * np.cos(2 * np.pi * t)                                                # it lies back on the shoulders: its upper edge nearer the neck
        e, f = e * np.cos(lean)[:, None] + f * np.sin(lean)[:, None], f * np.cos(lean)[:, None] - e * np.sin(lean)[:, None]
        tw = a + 0.9 * np.sin(2 * np.pi * t + 0.6)
        fat = 1 + 0.10 * np.sin(4 * np.pi * t + 1.0)
        fold_ = cl.pipe(tw * 5 / (2 * np.pi) + 0.30 * np.sin(6 * np.pi * t) + 0.35 * s.noise(np.stack([np.cos(2 * np.pi * t) * 2, np.sin(2 * np.pi * t) * 2, np.cos(a)], 1), 1.4, 3))
        ra, rb = 0.0300 * fat + 0.0110 * fold_, 0.0600 * fat + 0.0060 * fold_                       # wider up and down than it is deep
        p.P = (c + e * (np.cos(a) * ra)[:, None] + f * (np.sin(a) * rb)[:, None]).astype(F)
        p.O, p.D = c, p.P - c
        p.at["way"], p.at["tw"] = t, (np.sin(tw)).astype(F)
        return p
    return p, put


KNOT = m(0.018, -0.104, 0.838)


def knot():
    """The turn of cloth the ends come through."""
    n, ar = 10, 8
    i, j = np.meshgrid(np.arange(5), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    v, a = np.radians(np.array([-74, -40, 0, 40, 74]))[i], 2 * np.pi * j / n
    D = np.stack([np.sin(v), np.cos(v) * np.sin(a), np.cos(v) * np.cos(a)], 1).astype(F)
    p = b.Piece("knot", np.tile(KNOT, (len(D), 1)), D, b.sheet(5, n, True))
    p.seams = {(r * n, (r + 1) * n) for r in range(4)}

    def put(p):
        d = s.unit(p.D)
        R = s.rot((0, 1, 0), 24)
        q = d @ R.T
        a = np.arctan2(q[:, 1], q[:, 2])
        r = 1 / s.norm(q / (m(0.0260, 0.0200, 0.0290)))
        p.P = (p.O + d * (r + 0.0065 * cl.pipe(a * 7 / (2 * np.pi) + 0.6 * q[:, 0]) * s.step(1.0, 0.5, np.abs(q[:, 0])))[:, None]).astype(F)
        p.at["way"], p.at["tw"] = (q[:, 0] * 0.12).astype(F), np.sin(a).astype(F)
        return p
    del ar
    return p, put


TAILS = (((0.030, 0.826), (0.040, 0.782), (0.049, 0.726), (0.050, 0.676), 0.0235, 0.020), ((0.010, 0.822), (-0.004, 0.786), (-0.015, 0.744), (-0.018, 0.712), 0.0215, 0.011))


def over_all(P):
    """What the scarf's ends lie on: the shirt, and the cardigan's edges."""
    return np.minimum(bust(P) - 0.012, np.maximum(wool(P) - 0.010, gap(P[:, 2]) - np.abs(P[:, 0])))


def tail(k):
    pts = np.array(TAILS[k][:4], F) * F(U)
    half, lift = TAILS[k][4] * U, TAILS[k][5] * 1.0
    rows, sec = 6, np.array([(-1, 0.0), (-1, 1.0), (-0.36, 1.35), (0.36, 1.35), (1, 1.0), (1, 0.0)], F)

    def f(i, j):
        t = np.asarray(i, F) / (rows - 1)
        c = s.curve(pts, 60)
        x0, z = np.interp(t, np.linspace(0, 1, 60), c[:, 0]), np.interp(t, np.linspace(0, 1, 60), c[:, 1])
        a = np.interp(j, np.arange(len(sec)), sec[:, 0])
        w = half * (0.62 + 0.38 * s.step(0, 0.45, t))
        x = x0 + a * w
        return np.stack([x * 0.5, x * 0 + 0.02, z], 1).astype(F), np.stack([x, x * 0 - 0.24, z + 0.004 * a], 1).astype(F), t, a
    p = cl.loft("tail", lambda i, j: f(i, j)[:2], rows, len(sec))

    def put(p):
        O, T, t, a = f(p.at["i"], p.at["j"])
        h = np.interp(p.at["j"], np.arange(len(sec)), sec[:, 1])
        p.O, p.D = O, T - O
        far = b.reach(over_all, O, p.D, 0.6)
        d = s.unit(p.D)
        fold_ = 0.0060 * cl.pipe(a * 1.6 + 0.5 + 0.4 * t) * s.step(1.02, 0.5, t) + 0.004 * np.sin(t * 7 + a * 1.5 + 2 * k)
        p.P = (O + d * (far + lift * 0.4 * s.step(0.0, 0.5, t) + 0.030 * s.step(0.35, 0.0, t) - 0.004 + h * (0.0105 + fold_))[:, None]).astype(F)
        p.at["way"], p.at["tw"] = (0.35 + 0.42 * t * (1 if k == 0 else 0.7) + 0.02 * a).astype(F), a.astype(F)
        p.at["end"] = t.astype(F)
        return p
    return p, put


def ends():
    """The two ends and their fringe."""
    made = [tail(k) for k in (0, 1)]
    for k, (p, put) in enumerate(made):
        q = put(p.copy())
        if float((b.normals(q.P, q.Q)[:, 1]).mean()) > 0:                                        # they face forward, whichever way the sheet was numbered
            b.turned(p)
    fr = []
    for k, (p, put) in enumerate(made):
        q = put(p.copy())
        n = 6
        low, up = q.P[5 * n:6 * n], q.P[4 * n:5 * n]
        d = s.unit((low - up).mean(0))
        for i in range(6):
            c = b.lerp((low[0] + low[1]) / 2, (low[4] + low[5]) / 2, 0.06 + 0.88 * i / 5) + A(0, -0.002, 0.004)
            sway = A(0.010 * np.sin(i * 2.1 + k), -0.003, 0)
            fr.append((c, c + d * (0.030 + 0.006 * np.sin(i * 3.3 + k)) + sway))
    from gear_v4 import rod
    rods = [rod("fringe", a, c, 0.0058, 0.0030, 3, False) for a, c in fr]
    n0 = len(made[0][0].O), len(made[1][0].O)
    p0, p1 = made[0][0], made[1][0]
    p0.P, p1.P = p0.O, p1.O
    for r in rods:
        r.at = dict(i=np.full(6, 5.0, F), j=np.full(6, 2.5, F), side=np.ones(6, F))
    one = b.join([p0, p1] + rods, "ends")
    one.at["which"] = np.concatenate([np.zeros(n0[0]), np.ones(n0[1]), np.full(6 * len(rods), 2)]).astype(F)
    one.P = None
    RP = np.concatenate([r.P for r in rods])
    one.at.update({f"r{c}": np.concatenate([np.zeros(n0[0] + n0[1]), RP[:, c]]).astype(F) for c in range(3)})
    one.at.update({f"o{c}": np.concatenate([np.zeros(n0[0] + n0[1]), np.concatenate([r.O for r in rods])[:, c]]).astype(F) for c in range(3)})

    def put(p):
        w = np.round(p.at["which"]).astype(int)
        P, D, O = np.zeros((len(w), 3), F), np.zeros((len(w), 3), F), np.zeros((len(w), 3), F)
        way, tw, end = np.zeros(len(w), F), np.zeros(len(w), F), np.full(len(w), 1.2, F)
        for k in (0, 1):
            i = w == k
            q = b.Piece("t", np.zeros((i.sum(), 3)), np.ones((i.sum(), 3)), [[0, 1, 2, 2]], at=dict(i=p.at["i"][i], j=p.at["j"][i]))
            q = made[k][1](q)
            P[i], O[i], D[i], way[i], tw[i], end[i] = q.P, q.O, q.D, q.at["way"], q.at["tw"], q.at["end"]
        i = w == 2
        P[i] = np.stack([p.at[f"r{c}"][i] for c in range(3)], 1)
        O[i] = np.stack([p.at[f"o{c}"][i] for c in range(3)], 1)
        D[i] = P[i] - O[i] + 1e-6
        p.P, p.O, p.D = P, O, D
        p.at["way"], p.at["tw"], p.at["end"] = way, tw, end
        return p
    return one, put


def buttons():
    """Three left undone on the cardigan's edge."""
    ps = []
    for z in (0.505, 0.575, 0.645):
        zz = z * U
        o, d = A(gap(np.array([zz], F))[0] + 0.012, 0.0, zz), A(0.05, -1, 0)
        P = o + s.unit(d) * (b.reach(wool, o[None], d[None], 0.5)[0] + 0.0095)
        n = s.unit(s.grad(wool, P[None], 0.01))[0]
        M = s.frame(n)
        t = 2 * np.pi * np.arange(6) / 6
        rg = lambda r, h: P + n * h + (np.cos(t)[:, None] * M[1] + np.sin(t)[:, None] * M[2]) * r        # noqa: E731,B023
        V = np.concatenate([rg(0.0125, -0.002), rg(0.0120, 0.0055), [P + n * 0.0062]]).astype(F)
        q = b.sheet(2, 6, True).tolist() + [[6 + k, 6 + (k + 1) % 6, 12, 12] for k in range(6)]
        p = b.Piece("button", np.tile(P - n * 0.01, (13, 1)), V - P + n * 0.01, q)
        p.P = V
        ps.append(p)
    return b.join(ps, "button"), lambda p: p


# ---------------------------------------------------------------- hair: parted a little to her left, long, one side behind the ear
PX = 0.055
EAR = 1                                                                                           # the side that is tucked back


def off_body(P):
    """The clothes the hair lies on."""
    d = s.smin(wool(P), np.maximum(s.ell(b.mirror(P), m(0.150, -0.010, 0.822), m(0.062, 0.060, 0.056)), -9.0), 0.04)
    c = s.ell(P, m(0, -0.002, 0.872), m(0.115, 0.123, 0.042))                                    # and the scarf
    return np.minimum(d, c).astype(F)


def fall(L, pts, w, t, tone, rows=6, root=0.5, wave=1.0, ph=0.0, gap_=0.020, point=0.10):
    """A lock from its points (each with its height off the skull): laid along the skull above, hanging free and clear of
    the clothes below."""
    c = s.curve(np.array(pts, F), 161)[(np.linspace(0, 1, 17) ** 1.3 * 160).round().astype(int)]        # closer together over the crown, where it bends most
    P, h = c[:, :3], np.maximum(c[:, 3], 0)
    f = HEAD.bone
    z = P[:, 2]
    low = s.step(-0.05, -0.45, z)[:, None]
    Q = b.press(P.copy(), f, 0.01, 8, 0.10)
    N = s.unit(s.grad(f, Q, 0.01))
    R = s.unit(P * A(1, 1, 0) - A(0, 0.08, 0))
    N = s.unit(N * (1 - low) + R * low)
    Q = (Q + N * h[:, None]) * (1 - low) + P * low
    side = s.unit(np.cross(N, A(0, 0, 1)))
    k = low[:, 0] * wave
    Q = Q + side * (0.034 * k * np.sin(z * 9.5 + ph))[:, None] + N * (0.020 * k * np.cos(z * 9.0 + ph * 1.3))[:, None]
    Q = K.free(Q.astype(F), off_body, gap_ + t * 0.3)
    L.add(Q, N, w, t, rows, tone=tone, root=root, point=point)


def falls():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(23)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    # from the back forward, each lying over the edge of the one behind it
    back = [(0.020, 0.150, 0.505, -0.02), (-0.105, 0.125, 0.485, -0.10), (0.165, 0.140, 0.470, 0.12), (-0.205, 0.115, 0.440, -0.20), (0.085, 0.085, 0.505, 0.05), (0.262, 0.105, 0.410, 0.23), (-0.285, 0.095, 0.375, -0.27), (-0.040, 0.070, 0.520, -0.06)]
    for i, (x, w, y, x1) in enumerate(back):
        lo = -1.10 - 0.08 * np.cos(x * 5) + (0.10, -0.05, 0.02, 0.13, -0.09, 0.04, 0.06, -0.02)[i]
        k = 0.012 if i in (4, 7) else 0.004 * (i % 3)
        fall(L, [(PX + 0.22 * (x - PX), 0.10 + 0.08 * abs(x), 0.47, -0.022 + 0.3 * k), (x * 0.70 + 0.01, 0.30, 0.38, 0.022 + k), (x * 1.0, 0.43, 0.18, 0.030 + k), (x * 1.08, y - 0.03, -0.06, 0.036 + k), (x * 1.12 + x1 * 0.1, y - 0.01, -0.36, 0.03), (x * 1.10 + x1 * 0.2, y - 0.005 + 0.012 * (i % 2), -0.76, 0), (x * 0.95 + x1 * 0.2 + j(0.03), y - 0.03, lo, 0)], w, 0.040, -0.06 + j(0.10), 7, wave=1.25, ph=i * 1.9, point=(0.3, 0.1, 0.22, 0.12)[i % 4])
    for sg in (-1, 1):
        for i, (y0, xm, ym, xl, yl, lo, w) in enumerate(((0.060, 0.325, 0.280, 0.300, 0.370, -0.93, 0.112), (-0.030, 0.355, 0.150, 0.360, 0.240, -0.92, 0.118), (-0.130, 0.360, 0.030, 0.395, 0.010, -0.98, 0.105))):
            if sg == EAR and i == 2:
                continue
            fall(L, [(PX + sg * 0.012, y0, 0.470, -0.020), (sg * 0.170, y0 + 0.05, 0.42, 0.024), (sg * 0.290, (y0 + ym) / 2 + 0.03, 0.27, 0.034), (sg * xm, ym, 0.050, 0.040), (sg * xl * 0.99, ym * 0.9, -0.33, 0.03), (sg * xl * 1.02, yl, -0.70, 0), (sg * (xl - 0.05) + j(0.01), yl - 0.02, lo + j(0.03), 0)], w, 0.042, 0.02 + 0.05 * i + j(0.06), 8, wave=1, ph=2.2 * i + sg)
    # the front of her right side: sweeps from the parting over the temple and falls before the shoulder
    fall(L, [(PX, -0.200, 0.440, -0.014), (-0.110, -0.200, 0.410, 0.028), (-0.245, -0.150, 0.270, 0.040), (-0.330, -0.070, 0.060, 0.050), (-0.375, -0.040, -0.240, 0.04), (-0.405, -0.075, -0.600, 0), (-0.365, -0.150, -0.980, 0)], 0.102, 0.044, 0.08, 8, root=0.45, ph=1.6)
    fall(L, [(PX - 0.002, -0.300, 0.345, 0.004), (-0.050, -0.310, 0.345, 0.024), (-0.180, -0.270, 0.270, 0.036), (-0.275, -0.180, 0.110, 0.044), (-0.330, -0.115, -0.120, 0.050), (-0.365, -0.130, -0.480, 0), (-0.345, -0.200, -0.800, 0), (-0.285, -0.240, -1.090, 0)], 0.092, 0.044, 0.17, 9, root=0.40, ph=0.5)
    fall(L, [(PX - 0.010, -0.270, 0.385, 0.018), (-0.080, -0.270, 0.375, 0.050), (-0.215, -0.220, 0.250, 0.070), (-0.300, -0.140, 0.060, 0.082), (-0.350, -0.125, -0.230, 0.07), (-0.352, -0.185, -0.560, 0), (-0.310, -0.235, -0.860, 0)], 0.036, 0.024, 0.28, 6, root=0.4, ph=3.0)
    # the tucked side: back over the ear, then forward again over the shoulder
    fall(L, [(PX + 0.004, -0.190, 0.440, -0.014), (0.165, -0.150, 0.400, 0.030), (0.275, -0.030, 0.270, 0.040), (0.330, 0.110, 0.080, 0.050), (0.375, 0.170, -0.220, 0.05), (0.405, 0.110, -0.560, 0), (0.375, 0.020, -0.860, 0)], 0.096, 0.042, 0.06, 8, root=0.45, ph=2.0)
    fall(L, [(PX + 0.002, -0.300, 0.345, 0.004), (0.120, -0.285, 0.325, 0.024), (0.225, -0.185, 0.235, 0.034), (0.285, -0.030, 0.130, 0.042), (0.310, 0.105, 0.030, 0.052), (0.345, 0.175, -0.150, 0.055), (0.392, 0.130, -0.460, 0), (0.385, 0.000, -0.790, 0), (0.315, -0.120, -1.060, 0)], 0.082, 0.040, 0.15, 9, root=0.40, ph=0.3)
    fall(L, [(PX + 0.012, -0.270, 0.385, 0.018), (0.150, -0.225, 0.350, 0.050), (0.255, -0.095, 0.230, 0.064), (0.312, 0.060, 0.080, 0.074), (0.360, 0.150, -0.180, 0.07), (0.385, 0.090, -0.560, 0)], 0.032, 0.022, 0.28, 6, root=0.4, ph=4.0)
    # a few that go their own way
    fall(L, [(PX + 0.010, -0.305, 0.335, 0.004), (0.130, -0.300, 0.290, 0.022), (0.215, -0.235, 0.160, 0.030), (0.252, -0.200, -0.010, 0.030), (0.250, -0.205, -0.180, 0.034)], 0.016, 0.011, 0.26, 6, root=0.4, wave=0, ph=1.0)
    fall(L, [(-0.030, 0.10, 0.475, 0.018), (-0.130, 0.250, 0.400, 0.046), (-0.215, 0.370, 0.180, 0.062), (-0.225, 0.420, -0.120, 0.066), (-0.215, 0.480, -0.450, 0), (-0.190, 0.485, -0.900, 0)], 0.036, 0.022, 0.26, 6, root=0.3, ph=0.8)
    fall(L, [(0.080, 0.12, 0.470, 0.018), (0.130, 0.280, 0.385, 0.046), (0.150, 0.420, 0.150, 0.062), (0.130, 0.460, -0.150, 0.066), (0.120, 0.500, -0.480, 0), (0.135, 0.505, -0.960, 0)], 0.036, 0.022, 0.24, 6, root=0.3, ph=2.8)
    return L


def under():
    """What lies beneath the locks: a fall of hair with no gaps, so that nothing dark shows between them."""
    zs = np.array([0.40, 0.24, 0.05, -0.16, -0.42, -0.70, -0.96], F)
    cols = 8

    def f(i, j, sg=1):
        z = np.interp(i, np.arange(len(zs)), zs).astype(F)
        a0 = np.radians(np.interp(z, (-0.9, -0.3, 0.05, 0.40), (72, 78, 88, 70)))
        a = a0 + (np.pi - a0) * np.asarray(j, F) / (cols - 1)
        rx = np.interp(z, (-1.0, -0.6, -0.2, 0.05), (0.345, 0.360, 0.335, 0.300))
        ry = np.interp(z, (-1.0, -0.6, -0.2, 0.05), (0.400, 0.420, 0.405, 0.400))
        T = np.stack([rx * np.sin(a), 0.045 - ry * np.cos(a), z], 1).astype(F)
        N = s.unit(T * A(1, 1, 0) - A(0, 0.045, 0))
        return T, N, a, z
    i, j = np.meshgrid(np.arange(len(zs)), np.arange(cols), indexing="ij")
    p = b.Piece("under", *(lambda T, N, *_: (K.place(T - N * 0.1), N))(*f(i.ravel(), j.ravel())), b.sheet(len(zs), cols), at=dict(i=i.ravel(), j=j.ravel()))

    def put(p):
        T, N, a, z = f(p.at["i"], p.at["j"])
        low = s.step(0.02, -0.25, z)[:, None]
        Q = b.press(T.copy(), HEAD.bone, 0.01, 8, 0.2) + N * 0.022
        up = z > 0.1
        N2 = N.copy()
        N2[up] = s.unit(s.grad(HEAD.bone, Q[up], 0.01))
        T = Q * (1 - low) + T * low
        v = a * 3.2 + 0.25 * np.sin(z * 7)
        st = np.maximum.reduce([hr.strands(np.mod(v, 1.0), 0.5 + 0 * z, 2)])
        T = T + N2 * (0.016 * st + 0.012 * np.sin(v * 6.283))[:, None]
        T = K.free(T.astype(F), off_body, 0.010, 6)
        p.P = K.place(T)
        p.O, p.D = K.place(T - N2 * 0.1), (N2 * 0.1).astype(F)
        p.at["st"] = st.astype(F)
        p.at["z"] = z
        return p
    return p, put


BROWS = ((0.052, 0.120, 0.097, 0.114, 0.0088), (0.088, 0.168, 0.106, 0.123, 0.0092), (0.130, 0.206, 0.116, 0.112, 0.0078), (0.168, 0.236, 0.118, 0.090, 0.0060))
PARTS = dict(
    head=(K.head, "whole", 3, dict(dense=3.0, full=True)), ear=(K.ear, "mirror", 2, dict(dense=1.6)), lid=(K.lid, "mirror", 2, dict(dense=2.6)), eye=(K.eye, "mirror", 2, dict(dense=3.0)), teeth=(K.teeth, "one", 2, dict(dense=1.2)),
    hand=(K.hand, "mirror", 3, dict(dense=2.0)), shirt=(shirt, "whole", 3, dict(dense=0.95, calm=8)), coat=(cardigan, "whole", 3, dict(dense=0.85, calm=8)), sleeve=(sleeve, "mirror", 3, dict(dense=0.95, calm=7)), cuff=(cuff, "mirror", 3, dict(dense=1.1)),
    button=(buttons, "one", 0, dict(dense=1.0, hard=True)), scarf=(loop, "one", 3, dict(dense=1.15, calm=6)), knot=(knot, "one", 3, dict(dense=1.2, calm=4)), ends=(ends, "one", 2, dict(dense=1.15)),
    under=(under, "whole", 3, dict(dense=0.55, calm=10, group="soft")), hair=(K.tufts(falls), "one", 2, dict(dense=1.45, strips=5, strip=(0.095, 0.40), group="soft")), brow=(K.brows(BROWS), "one", 2, dict(dense=1.8, strips=1, strip=(0.034, 0.10), group="soft")),
)

WOOL, RIB, CREAM = ("#40200f", "#834b2a", "#c08a5c"), ("#371b0d", "#704022", "#a87448"), ("#cdb48e", "#f1e6cf", "#fffaf0")
BLUE, PALE_BLUE, BONE = ("#1d3260", "#3f66ac", "#86aee2"), "#dfe7ee", ("#6b4a2a", "#c9a070", "#f0d8b0")


def paint(name, P, N, at):
    got = K.paint(name, P, N, at)
    if got:
        return got
    n = len(P)
    k = pt.Look(P, N, at)
    zero = np.zeros(n, F)
    if name == "under":
        st = np.clip(0.5 + 0.5 * at["st"], 0, 1)
        return K.strand(np.clip(0.16 + 0.42 * st, 0, 1)), np.full(n, 0.60, F), zero, None
    if name == "shirt":
        k.ao = np.clip(k.ao + 0.25, 0, 1)                                                        # light cloth in a shadow stays warm and clean
        c = k.three(CREAM, 8, 0.04, 0.08, 0.35, 0.40, 0.28, 2, 0.12)
        x = np.abs(P[:, 0])
        c = pt.over(c, "#c6a97c", 0.55 * pt.line(x - 0.021, 0.0018))
        c = pt.over(c, "#c6a97c", 0.50 * pt.line(x - 0.016, 0.0016) * pt.dashes(P[:, 2], 48))
        for i in range(5):
            r = np.hypot(P[:, 0], P[:, 2] - 0.93 - i * 0.115)
            c = pt.over(c, "#b89868", 0.85 * s.step(0.0098, 0.0082, r))
            c = pt.over(c, "#e9d6b2", 0.85 * s.step(0.0074, 0.0060, r))
        return c, 0.86 + 0.04 * pt.wander(P, 40, 3), zero, k.grain(300, 0.06)
    if name in ("coat", "sleeve"):
        along = None
        if name == "sleeve":
            along = at["u"] * K.long
        c = pp.knit(k, P, WOOL, 62, 4, along)
        if name == "coat":
            e = s.step(0.094, 0.080, at["t"])
            v = np.abs(np.mod(P[:, 2] * 46, 1.0) - 0.5) * 2
            r = k.three(RIB, 8, 0.08, 0.12, 0.5, 0.6, 0.5, 6)
            r = pt.over(r, RIB[0], 0.55 * s.step(0.45, 0.05, v))
            c = pt.mix(c, r, e)
            c = pt.over(c, RIB[0], 0.55 * pt.line(at["t"] - 0.094, 0.008))
            h = s.step(0.905, 0.890, P[:, 2])                                                    # the ribbed hem
            c = pt.over(c, RIB[1], 0.6 * h)
            c = pt.over(c, RIB[0], 0.5 * at["in"])
        return c, 0.90 + 0.04 * pt.wander(P, 40, 3), zero, k.grain(260, 0.14)
    if name == "cuff":
        c = k.three(RIB, 9, 0.08, 0.12, 0.5, 0.6, 0.5, 6)
        c = pt.over(c, RIB[0], 0.50 * s.step(0.0, -0.9, at["rib"]))
        c = pt.over(c, RIB[2], 0.18 * s.step(0.4, 1.0, at["rib"]))
        return c, np.full(n, 0.90, F), zero, k.grain(260, 0.10)
    if name in ("scarf", "knot", "ends"):
        c = k.three(BLUE, 9, 0.10, 0.12, 0.45, 0.60, 0.50, 5, 0.20)
        way = at["way"] * (15 if name == "scarf" else 12) + 0.35 * at["tw"]                      # stripes across it, a little aslant where it is twisted
        v = np.abs(np.mod(way, 1.0) - 0.5) * 2
        lt = np.zeros((n, 3), F) + pt.hexa(PALE_BLUE)
        lt = lt * (1 - 0.32 * np.clip(k.dent + (1 - k.ao) * 0.8, 0, 1)[:, None] * A(1.0, 0.75, 0.45))
        c = pt.mix(c, lt, 0.92 * s.step(0.66, 0.74, v))
        c = pt.over(c, BLUE[0], 0.55 * s.step(0.10, 0.03, v))
        if name == "ends":
            fr = s.step(1.05, 1.15, at["end"])
            c = pt.mix(c, k.three(BLUE, 40, 0.25, 0.10), fr)
        return c, 0.92 + 0.03 * pt.wander(P, 40, 3), zero, k.grain(240, 0.14)
    if name == "button":
        return k.three(BONE, 20, 0.12, 0.15, 0.6, 0.6, 0.6, 3), np.full(n, 0.42, F), zero, None
    raise KeyError(name)


density, cut, spread = K.density, K.cut, K.spread


def weights(name, P, p):
    L = K.local(P)
    if name in ("hair", "under"):                                                                # what hangs below the chin comes to rest on the shoulders
        z = L[:, 2]
        h, c = s.step(-0.80, -0.34, z), s.step(-0.62, -1.05, z)
        nk = np.maximum(1 - h - c, 0)
        t = h + c + nk
        return {"head": h / t, "neck": nk / t, "chest": c / t}
    if name == "scarf":
        z = np.clip((P[:, 2] / U - 0.835) / 0.07, 0, 1)
        return {"neck": 0.25 * z, "chest": 1 - 0.25 * z}
    if name in ("knot", "ends"):
        c = s.step(1.107, 1.30, P[:, 2])
        return {"chest": c, "spine": 1 - c}
    return K.weights(name, P, p)


# ---------------------------------------------------------------- the file
FILE, NAME = "folk__p3.glb", "p3"
REST = dict(l=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6), r=dict(f=(30, 42, 26), more=(0, 6, 12, 16), close=0.6, t=(10, 14, 14), across=22))
