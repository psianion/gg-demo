"""The fighter's player. A big brown-skinned man in his thirties with a short dark crop brushed forward and a full trimmed
beard; a purple jacket with a ribbed collar, hem and cuffs, open on a gold zip over a grey T-shirt, a small axe in gold
thread on the breast.

What he is made to do: sit back behind one forearm and rattle dice in his other fist by his ear, lean in over both
forearms, reach across for a crisp and eat it, throw a fist up. His shoulders swing the furthest of the four.

Measures (metres in the seat's space; the table's top is at 0.75): head 0.268, chin 0.905, crown 1.176, shoulder 0.822 and
0.129 out, elbow 0.786, wrist 0.786 and 0.338 forward; shoulders 0.42 wide; hand 0.14 from wrist to fingertip, 0.53 of a head: the
skeleton's own, less than the 0.62 the plan asks, and kept because every clip's grip is measured on it.
Worn from the skin out: T-shirt (cotton, 0.004) / jacket (heavy cloth, lined, 0.010).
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

NECK = ((0, 0.070, -0.20), (0, 0.120, -0.90))
ROWS = hd.ROWS.copy()
ROWS[18:, 0] = (-0.392, -0.458, -0.500)
ROWS[18:, 1] = (-0.362, -0.412, -0.446)
ROWS[18:, 2] = (-0.318, -0.342, -0.374)


def under_jaw(P):
    d = s.ell(P, (0, -0.035, -0.405), (0.175, 0.195, 0.095), s.rot((1, 0, 0), -14))
    return s.smin(d, s.ell(b.mirror(P), (0.186, 0.045, -0.350), (0.080, 0.105, 0.150)), 0.08)


HEAD = pp.Face(
    rows=ROWS, under=under_jaw, neck=NECK, neck_r=(0.218, 0.232), sterno=0.034, adam=0.012, neck_net=pp.neck_rings(NECK, ((-0.530, -0.625), (-0.620, -0.690), (-0.690, -0.715), (-0.780, -0.765))),
    skull=((0, 0.045, 0.160), (0.334, 0.425, 0.330)), forehead=((0, -0.120, 0.150), (0.276, 0.292, 0.225)), glabella=(-0.380, 0.056), brow=((0.055, -0.384, 0.072), (0.128, -0.362, 0.090), (0.212, -0.294, 0.080), (0.266, -0.200, 0.042)), brow_r=(0.032, 0.036, 0.032, 0.026),
    maxilla=((0, -0.142, -0.125), (0.264, 0.238, 0.262)), malar=((0.146, -0.312, -0.086), (0.222, -0.222, -0.088), (0.274, -0.100, -0.066), (0.298, 0.010, -0.054)), malar_r=(0.050, 0.047, 0.030, 0.018),
    jaw=((0.248, 0.052, -0.150), (0.244, 0.024, -0.306), (0.184, -0.146, -0.412), (0.074, -0.270, -0.462)), jaw_r=(0.042, 0.048, 0.046, 0.046), mandible=((0, -0.066, -0.262), (0.262, 0.252, 0.206)), mastoid=((0.210, 0.085, -0.120), (0.092, 0.115, 0.135)),
    chin=((0, -0.296, -0.446), (0.088, 0.058, 0.058)), muzzle=((0, -0.248, -0.282), (0.150, 0.140, 0.124)), socket=((0.136, -0.434, 0.006), (0.094, 0.080, 0.050)),
    ridge=((0.042, -0.376), (0.005, -0.386), (-0.050, -0.426), (-0.110, -0.462), (-0.152, -0.478), (-0.176, -0.468), (-0.198, -0.434)), nose_w=((0.042, 0.026, 0.080), (0.000, 0.021, 0.064), (-0.050, 0.025, 0.066), (-0.110, 0.030, 0.074), (-0.152, 0.036, 0.070), (-0.198, 0.026, 0.058)), nose_z=-0.192,
    tip=((0, -0.460, -0.154), (0.041, 0.036, 0.034)), wing=((0.053, -0.406, -0.164), (0.025, 0.046, 0.030)), hole=((0.0275, -0.443, -0.192), (0.0120, 0.0270, 0.0150)),
    eye=(0.127, -0.324, 0.0), r=0.069, wide=59, up=20, low=28, tilt=1.5, fold=6.0, fold_deep=0.0050, mouth=dict(w=0.130, z=-0.292, smile=0.038, bow=0.007, up=0.030, low=0.040, fat_up=0.0110, fat_low=0.0140), ear=(0.314, 0.055, -0.072))
H = 0.4945
HANDS = hv.make(long=(0.78, 0.87, 0.80, 0.62), meat=1.12, bone=0.7, arm=(0.62, 0.250), fat=((0.148, 0.134, 0.119, 0.099), (0.151, 0.137, 0.122, 0.101), (0.144, 0.130, 0.115, 0.096), (0.127, 0.114, 0.101, 0.084)), tfat=(0.202, 0.172, 0.153, 0.116))
DARK = ("#150d0a", "#35231a", "#6e4f3c")
K = pp.Folk(HEAD, H, HANDS, 0.078, (0.1286, 0.004, 0.822), (0.2487, -0.118, 0.786), (0.1314, -0.338, 0.786), bd.Human(wide=1.13, deep=1.16, limb=1.15, belly=0.028), ("#6e3f27", "#a86e49", "#d9a47c"), "#b45a3c", DARK,
            ("#f6ecdf", "#7d4c26", "#2c180b", "#cf9c5c", 30.0, 12.0), lip="#94503f", lip_hi="#cc8a74", under="#b47a54", blush=0.26, palm="#e0ab86", nail=("#dcab8e", "#f8e6d6"), lash="#1c100c", low_lash=0.18, ear_n=14, ear_tall=0.245, brow_tone=-0.10, wet="#a86a56", pelt=(0.020, 0.018), bristle=0.96)
AT, HAND, world = K.AT, K.HAND, K.world

HZ_AZ, HZ = (0, 24, 42, 54, 64, 72, 78, 92, 100, 130, 180), (0.292, 0.282, 0.248, 0.170, 0.070, -0.050, -0.070, 0.010, -0.060, -0.210, -0.265)
BZ = (0, 8, 15, 24, 34, 46, 58, 70, 80, 88), (-0.368, -0.362, -0.340, -0.268, -0.236, -0.216, -0.182, -0.110, -0.010, 0.030)


def grown(L):
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    w = 0.010 * (s.noise(L, 30, 3) - 0.5) + 0.010 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    sc = s.step(-0.008, 0.012, L[:, 2] - np.interp(az, HZ_AZ, HZ) + w)
    bd_ = s.step(0.008, -0.016, L[:, 2] - np.interp(az, *BZ) + w) * s.step(90, 82, az) * s.step(-0.03, 0.03, L[:, 2] - np.interp(L[:, 1], (-0.33, -0.20, -0.08, 0.06), (-0.60, -0.52, -0.40, -0.24)) + w)
    d, t = b.near(np.stack([np.abs(L[:, 0]), L[:, 2]], 1), ((0.0, -0.226), (0.055, -0.226), (0.115, -0.250), (0.158, -0.300), (0.168, -0.370)))        # the moustache, down into the beard
    tash = s.step(0.026, 0.014, d + w) * (L[:, 1] < -0.15) * (1 - 0.8 * np.exp(-(L[:, 0] / 0.012) ** 2))
    return sc.astype(F), np.maximum(bd_, tash).astype(F)


K.grown = grown


# ---------------------------------------------------------------- what he wears
def slope(P, up=0.0):
    return (P[:, 2] - (1.700 + up - 0.46 * np.abs(P[:, 0]))) * 0.90


def cloth(P):
    """The jacket hangs from the shoulders and is drawn in by the rib at its hem."""
    return np.maximum(K.trunk(P) - 0.036 + 0.014 * s.step(0.965, 0.915, P[:, 2]), slope(P, 0.026))


def gap(z):
    return 0.040 + 0.078 * s.step(1.18, 1.58, z)


FRONT = [((0.330, 1.390), (0.240, 1.310), (0.150, 1.260)), ((0.330, 1.330), (0.240, 1.190), (0.140, 1.110)), ((0.300, 1.060), (0.200, 1.010), (0.080, 1.020)), ((0.300, 0.980), (0.210, 0.955), (0.120, 0.965)), ((0.170, 1.590), (0.205, 1.500), (0.200, 1.400)), ((0.130, 1.230), (0.110, 1.120), (0.120, 1.020))]
BACK = [((0.310, 1.400), (0.220, 1.320), (0.090, 1.290)), ((0.300, 1.110), (0.180, 1.060), (0.040, 1.080)), ((0.290, 1.010), (0.180, 0.980), (0.050, 0.990)), ((0.270, 1.300), (0.200, 1.200), (0.160, 1.090)), ((0.120, 1.560), (0.150, 1.460), (0.130, 1.360))]
COLS = (0, 0.045, 0.16, 0.30, 0.46, 0.63, 0.81, 1.0)


def jacket():
    return K.coat("coat", cloth, gap, (0.458, 0.505, 0.565, 0.630, 0.690, 0.745, 0.792), (0.30, 0.62, 0.86, 1.0), COLS, 0.270, (0.140, 0.128), dict(front=FRONT, back=BACK), 0.029, 0.0120, K.trunk, 0.018, 0.0070)


def shirt():
    f = lambda P: np.maximum(K.trunk(P) - 0.005, slope(P, -0.022))                               # noqa: E731
    return K.front("shirt", f, (0.458, 0.54, 0.62, 0.69, 0.76, 0.815, 0.862, 0.884), lambda z: np.minimum(gap(z) + 0.130, 0.215), top=lambda x: 0.10 * x, m_=5, fold=[((0.0, 1.30), (0.06, 1.36), (0.13, 1.45)), ((0.0, 1.12), (0.05, 1.16), (0.10, 1.24)), ((0.0, 1.01), (0.05, 1.03), (0.09, 1.07))], thick=0.012)


def collar():
    """The ribbed collar, standing, open over the T-shirt."""
    fi = np.radians(np.array([26, 40, 58, 80, 105, 132, 157, 180], F))
    sec = np.array([(-0.002, -0.034), (0.010, 0.000), (0.013, 0.036), (0.008, 0.070), (-0.002, 0.079), (-0.013, 0.064), (-0.018, -0.050)], F)
    n = len(fi)

    def f(i, j):
        a = np.interp(j, np.arange(n), fi).astype(F)
        o, u = (np.interp(i, np.arange(7), sec[:, c]).astype(F) for c in range(2))
        k = s.step(np.radians(20), np.radians(120), a)
        r = b.lerp(0.156, 0.146, k) + o + 0.010 * (1 - k) * u / 0.07                            # it falls open toward the front
        z = b.lerp(1.590, 1.652, k) + u * b.lerp(0.72, 1.0, k)
        return np.stack([0.02 * np.sin(a), 0.030 - 0.02 * np.cos(a), z], 1).astype(F), np.stack([r * np.sin(a), 0.030 - r * 0.94 * np.cos(a), z], 1).astype(F), a
    p = cl.loft("collar", lambda i, j: f(i, j)[:2], 7, n)

    def put(p):
        O, T, a = f(p.at["i"], p.at["j"])
        d = s.unit((T - O) * A(1, 1, 0))
        i = p.at["i"]
        k = s.step(0.6, 1.4, i) * s.step(5.2, 4.2, i)
        p.at["rib"] = np.cos(a * 46).astype(F)
        p.O, p.P = O, (T + d * (0.0032 * p.at["rib"] * k + 0.005 * np.sin(a * 5 + 1.0) * k)[:, None]).astype(F)
        p.D = d * np.where(i > 4.4, -1.0, 1.0)[:, None].astype(F)
        return p
    return p, put


def sleeve():
    return K.sleeve((-0.36, -0.06, 0.16, 0.42, 0.68, 0.86, 1.0, 1.10, 1.26, 1.50, 1.73, 1.89), ((-0.36, 0.034), (-0.10, 0.066), (0.0, 0.070), (0.30, 0.0650), (0.68, 0.0590), (1.0, 0.0580), (1.2, 0.0570), (1.45, 0.0530), (1.70, 0.0480), (1.82, 0.0410), (1.90, 0.0290)), 1.25, 0.0100, 9, seed=3)


def cuff():
    return K.cuff(-0.036, 0.008, 0.0322, 0.0296, 24)


# ---------------------------------------------------------------- hair: a thick crop, brushed forward and a little to his left
def crop():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(41)
    f = HEAD.bone
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    for sg in (-1, 1):
        for az, z0, z1, w in ((158, 0.05, -0.245, 0.092), (133, 0.08, -0.170, 0.094), (108, 0.12, -0.050, 0.076), (84, 0.19, -0.015, 0.066), (68, 0.21, 0.050, 0.050)):        # close behind and at the sides, combed down
            z = np.linspace(z0 + j(0.01), z1 + j(0.012), 4)
            P, N = hr.over(f, (az + np.linspace(3, -5, 4) + j(2)) * sg, z, (0.010, 0.022, 0.020, 0.008))
            L.add(P, N, w, 0.020, 3, tone=-0.06 + j(0.03), root=0.85, point=0.35)
    for az, z0, z1, w in ((176, 0.02, -0.285, 0.090), (-150, 0.10, -0.215, 0.050), (166, 0.09, -0.225, 0.044)):         # and over the middle of the nape, so that no line is left between the sides
        P, N = hr.over(f, az + np.linspace(2, -3, 4), np.linspace(z0, z1, 4), (0.020, 0.036, 0.032, 0.008))
        L.add(P, N, w, 0.022, 3, tone=0.02, root=0.85, point=0.25)
    for i, lat in enumerate((-66, 66, -44, 44, -22, 22, 0)):                                      # the back of the crown, down from a whorl; each over the edge of the last
        P, N = hr.top(f, [lat * 0.8, lat, lat * 1.03, lat + j(3)], (112, 134, 158, 186 + j(5) + (6, -8, -4, 9, 5, -9, 12)[i]), (0.014, 0.036, 0.036, 0.018))
        L.add(P, N, 0.104, 0.026, 4, tone=-0.02 + j(0.04), root=0.7, point=0.30)
    for i, lat in enumerate((-60, 60, -40, 40, -20, 20, 0)):                                      # the middle of the top, forward
        q = lat + j(2)
        P, N = hr.top(f, [q, q + 2, q + 4, q + 6], (124 + j(3), 98, 74, 50 + j(4)), (0.014, 0.044, 0.050, 0.030))
        L.add(P, N, 0.092 + j(0.006), 0.028, 4, tone=0.03 + j(0.04), root=0.6, point=0.2)
    for lat, w in ((-30, 0.100), (-10, 0.104), (12, 0.104), (32, 0.100)):                         # under the forelock, broad and flat, so that no scalp looks through it
        P, N = hr.top(f, [lat, lat + 1, lat + 3, lat + 4], (84, 62, 42, 24), (0.014, 0.034, 0.034, 0.014))
        L.add(P, N, w, 0.022, 3, tone=0.0, root=0.85, point=0.30)
    for i, (lat, t1, up, wd) in enumerate(((-56, 20, 0.80, 0.062), (52, 21, 0.80, 0.060), (-38, 13, 0.96, 0.072), (37, 14, 0.98, 0.070), (-20, 11, 1.06, 0.074), (21, 11, 1.10, 0.074), (4, 9, 1.16, 0.088))):       # the front: out over the brow, tips to his left
        q = lat + j(1.5)
        P, N = hr.top(f, [q - 6, q - 2, q + 3, q + 9 + j(2)], (76 + j(3), 52, 30, t1 + 5 + j(2)), np.array((0.030, 0.062, 0.062, 0.030)) * up)
        L.add(P, N, wd, 0.034, 5, tone=0.10 + j(0.05), root=0.6, point=0.12)
    for q, t0, w in ((-30, 66, 20), (2, 72, 17), (26, 60, 14), (-52, 58, 12)):                    # thin ones across the others
        P, N = hr.top(f, [q, q + 0.4 * w, q + 0.8 * w, q + w], (t0, t0 - 18, t0 - 38, t0 - 54), (0.060, 0.088, 0.086, 0.040))
        L.add(P, N, 0.026, 0.014, 4, tone=0.20, root=0.35)
    return L


def beard():
    L = hr.Locks("beard", 3)
    rng = np.random.default_rng(9)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    for sg in (-1, 1):
        x = A(0.010, 0.058, 0.112, 0.150)                                                         # the moustache, combed out and down
        z = A(-0.222, -0.224, -0.247, -0.292)
        P = np.stack([x * sg, np.interp(x, HEAD.mx, HEAD.my) - A(0.020, 0.028, 0.022, 0.006), z], 1)
        L.add(P, s.unit(np.stack([x * 1.6 * sg, x * 0 - 1, x * 0 + 0.20], 1)), 0.023, 0.013, 5, tone=0.05, root=0.85)
    for x, y, w, lo in ((-0.112, -0.268, 0.056, -0.515), (0.112, -0.268, 0.056, -0.510), (-0.062, -0.312, 0.058, -0.555), (0.064, -0.312, 0.058, -0.550), (0.0, -0.334, 0.062, -0.572)):
        P = np.array([(x, y + 0.012, -0.372), (x * 1.03, y - 0.016, -0.430), (x * 0.92, y - 0.012, -0.492), (x * 0.74 + j(0.004), y + 0.030, lo)], F)
        N = s.unit(np.stack([P[:, 0] * 2.0, P[:, 0] * 0 - 1, P[:, 0] * 0 - 0.12], 1))
        L.add(P, N, w, 0.026, 4, tone=0.0 + j(0.04), root=0.8, point=0.25)
    return L


BROWS = ((0.044, 0.116, 0.082, 0.098, 0.0150), (0.084, 0.170, 0.092, 0.108, 0.0155), (0.134, 0.216, 0.102, 0.096, 0.0130), (0.176, 0.250, 0.100, 0.070, 0.0095))
PARTS = dict(
    head=(K.head, "whole", 3, dict(dense=3.0, full=True)), ear=(K.ear, "mirror", 2, dict(dense=1.8)), lid=(K.lid, "mirror", 2, dict(dense=2.6)), eye=(K.eye, "mirror", 2, dict(dense=3.0)), teeth=(K.teeth, "one", 2, dict(dense=1.2)),
    hand=(K.hand, "mirror", 3, dict(dense=1.9)), shirt=(shirt, "whole", 3, dict(dense=0.9, calm=8)), coat=(jacket, "whole", 3, dict(dense=0.80, calm=8)), collar=(collar, "whole", 3, dict(dense=1.0)), sleeve=(sleeve, "mirror", 3, dict(dense=0.85, calm=7)), cuff=(cuff, "mirror", 3, dict(dense=1.0)),
    hair=(K.tufts(crop), "one", 2, dict(dense=1.5, strips=5, strip=(0.070, 0.17), group="soft")), beard=(K.tufts(beard), "one", 2, dict(dense=1.6, strips=3, strip=(0.045, 0.11), group="soft")), brow=(K.brows(BROWS), "one", 2, dict(dense=1.8, strips=1, strip=(0.036, 0.10), group="soft")),
)

PURPLE, RIB, GREY = ("#2d1f4c", "#694f9c", "#ab96d8"), ("#22183e", "#4a3878", "#8471b4"), ("#6f7078", "#a9abb6", "#dcdee4")
GOLD, THREAD = ("#6e4a16", "#d6a43e", "#ffe9a8"), "#e8b84e"


def axe(P):
    """How far a point of the breast is from the little axe sewn there."""
    v = np.stack([P[:, 0] - 0.200, P[:, 2] - 1.305], 1) / U / 1.45
    hf = np.maximum(np.abs(v @ A(0.94, -0.34)) - 0.0024, np.abs(v @ A(0.34, 0.94)) - 0.027)
    w = np.stack([v @ A(0.94, -0.34), v @ A(0.34, 0.94) - 0.015], 1)
    bl = np.maximum(np.abs(w[:, 1]) - 0.0045 - 0.45 * np.abs(w[:, 0]), np.hypot(w[:, 0], w[:, 1]) - 0.0190)
    return np.minimum(hf, bl)


def paint(name, P, N, at):
    got = K.paint(name, P, N, at)
    if got:
        return got
    n = len(P)
    k = pt.Look(P, N, at)
    zero = np.zeros(n, F)
    if name == "shirt":
        k.ao = np.clip(k.ao + 0.20, 0, 1)
        c = k.three(GREY, 8, 0.05, 0.08, 0.38, 0.45, 0.32, 2, 0.14)
        i = at["i"]
        c = pt.over(c, GREY[0], 0.55 * pt.line(i - 6.35, 0.09))
        c = pt.over(c, GREY[2], 0.22 * s.step(6.45, 6.7, i))
        return c, 0.86 + 0.04 * pt.wander(P, 40, 3), zero, k.grain(300, 0.05)
    if name in ("coat", "sleeve"):
        c = k.three(PURPLE, 7, 0.09, 0.12, 0.48, 0.62, 0.55, 4, 0.20)
        metal, rough = zero, 0.66 + 0.05 * pt.wander(P, 40, 3) - 0.08 * k.edge
        bump = k.grain(240, 0.07)
        if name == "coat":
            fr = P[:, 1] < -0.02
            t = at["t"]
            hem = s.step(0.938, 0.930, P[:, 2])
            a = np.arctan2(P[:, 0], -P[:, 1])
            r = k.three(RIB, 9, 0.08, 0.12, 0.5, 0.6, 0.5, 6)
            r = pt.over(r, RIB[0], 0.50 * s.step(0.0, -0.8, np.cos(a * 70)))
            c = pt.mix(c, r, hem)
            c = pt.over(c, RIB[0], 0.7 * pt.line(P[:, 2] - 0.940, 0.004))
            z = s.step(0.034, 0.028, t) * (at["in"] < 0.5) * (1 - hem)                               # the zip: a tape, and its teeth
            c = pt.mix(c, k.three(RIB, 9, 0.05), s.step(0.054, 0.046, t) * (1 - hem))
            g = k.three(GOLD, 20, 0.10, 0.18, 0.6, 0.7, 0.8, 3)
            g = pt.over(g, GOLD[0], 0.75 * (1 - pt.dashes(P[:, 2], 58, 0.60)))
            c = pt.mix(c, g, z)
            metal = 0.8 * z
            rough = pt.mix(rough[:, None], np.full((n, 1), 0.34, F), z)[:, 0]
            c = pt.over(c, RIB[0], 0.6 * at["in"])
            x = np.abs(P[:, 0])
            q = (np.abs(a) - 0.98 + 1.6 * (P[:, 2] - 1.045)) * 0.24                                   # a slanted pocket: its dark mouth, the welt stitched beside it
            up = s.step(0.066, 0.060, np.abs(P[:, 2] - 1.045))
            c = pt.over(c, RIB[0], 0.85 * pt.line(q, 0.0050) * up)
            c = pt.over(c, PURPLE[2], 0.30 * pt.line(q - 0.013, 0.0060) * up)
            c = pt.over(c, THREAD, 0.70 * pt.line(q - 0.024, 0.0026) * pt.dashes(P[:, 2], 60) * up)
            c = pt.over(c, THREAD, 0.96 * s.step(0.0009, -0.0007, axe(P)) * fr * (P[:, 0] > 0))
            c = pt.over(c, RIB[0], 0.45 * pt.line(P[:, 2] - 1.475 - 0.10 * (0.2 - x), 0.0030) * (~fr))             # the yoke's seam behind
        else:
            x = (at["u"] * K.long - K.s0) / U
            w = (K.sw - K.s0) / U
            c = pt.over(c, THREAD, 0.90 * (s.step(0.0026, 0.0018, np.abs(x - w + 0.082)) + s.step(0.0026, 0.0018, np.abs(x - w + 0.070))))
        return c, rough, metal, bump
    if name in ("cuff", "collar"):
        c = k.three(RIB, 9, 0.08, 0.12, 0.5, 0.6, 0.5, 6)
        c = pt.over(c, RIB[0], 0.50 * s.step(0.0, -0.9, at["rib"]))
        c = pt.over(c, RIB[2], 0.18 * s.step(0.4, 1.0, at["rib"]))
        return c, np.full(n, 0.86, F), zero, k.grain(260, 0.10)
    raise KeyError(name)


density, cut, spread = K.density, K.cut, K.spread


def weights(name, P, p):
    if name == "collar":
        return {"chest": np.full(len(P), 0.85, F), "neck": np.full(len(P), 0.15, F)}
    return K.weights(name, P, p)


# ---------------------------------------------------------------- the file
FILE, NAME = "folk__p4.glb", "p4"
REST = dict(l=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6), r=dict(f=(52, 66, 40), more=(0, 3, 6, 10), close=0.75, t=(16, 20, 22), across=30))
