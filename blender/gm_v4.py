"""The GM. A man of about forty who runs the game most weeks: brown hair that wants cutting, thrown over from his left, a full
trimmed beard, round wire glasses, a green hoodie washed soft. Square in the jaw, long in the nose, laugh lines.

What he is made to do: sit at the laptop with one hand on the trackpad, drum the fingers of the other, stroke his beard,
throw himself back laughing with a hand to his head, sweep a hand wide as he tells them what they see. He is the nearest
figure in the room and is seen from behind and from his right, so the back of the head, the ear, the hood and the sleeve
get the care a face usually gets.

Measures (drawn at the party's size, U to the room's metre; a head is 0.470): eye 1.829, chin 1.60, shoulder joint 1.443,
elbow 1.379 and 0.41 out, wrist 1.376 and 0.59 in front; upper arm 0.297, forearm 0.425; shoulders 0.66 wide over the
hoodie. Hand 0.26, which is 0.55 of a head and not 0.75: the rig's finger bones say so and may not be moved.
Worn from the skin out: hoodie (heavy fleece, 0.014) with its pocket, ribbing at wrists and hem, the hood down on his
back, cords / glasses.
"""
import numpy as np

import base_v4 as b
import cloth_v4 as cl
import gm_seat_v4 as gs
import hair_v4 as hr
import hand_v3 as hv
import head_v4 as hd
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

WHO = "gm"
H = 0.470
U = gs.U
BODY = gs.Sitter(WHO, wide=1.03, deep=1.06, limb=1.06, belly=0.018)
NECK = ((0, 0.075, -0.20), (0, 0.135, -0.90))
HEAD = hd.Head(
    skull=((0, 0.045, 0.165), (0.330, 0.425, 0.335)), forehead=((0, -0.112, 0.170), (0.272, 0.290, 0.232)),
    glabella=(-0.366, 0.060), brow=((0.055, -0.372, 0.080), (0.130, -0.362, 0.106), (0.215, -0.296, 0.096), (0.268, -0.200, 0.050)), brow_r=(0.028, 0.034, 0.030, 0.024),
    maxilla=((0, -0.145, -0.125), (0.256, 0.234, 0.255)), malar=((0.166, -0.262, -0.106), (0.222, -0.205, -0.090), (0.268, -0.100, -0.066), (0.290, 0.010, -0.052)),
    jaw=((0.244, 0.050, -0.150), (0.238, 0.020, -0.306), (0.170, -0.152, -0.408), (0.066, -0.276, -0.456)), jaw_r=(0.036, 0.042, 0.042, 0.044), mandible=((0, -0.070, -0.258), (0.254, 0.254, 0.204)),
    chin=((0, -0.300, -0.436), (0.082, 0.056, 0.056)), muzzle=((0, -0.246, -0.278), (0.142, 0.138, 0.120)), socket=((0.151, -0.424, 0.005), (0.101, 0.081, 0.055)),
    ridge=((0.044, -0.364), (0.005, -0.378), (-0.050, -0.430), (-0.115, -0.468), (-0.165, -0.486), (-0.190, -0.474), (-0.210, -0.440)), nose_w=((0.044, 0.024, 0.078), (0.000, 0.019, 0.062), (-0.050, 0.024, 0.062), (-0.120, 0.024, 0.068), (-0.165, 0.031, 0.064), (-0.210, 0.022, 0.054)), nose_z=-0.204,
    tip=((0, -0.468, -0.166), (0.037, 0.034, 0.033)), wing=((0.049, -0.412, -0.176), (0.023, 0.046, 0.030)), hole=((0.0245, -0.450, -0.204), (0.0115, 0.027, 0.015)),
    eye=(0.1430, -0.304, 0.0), r=0.078, wide=59, up=18.2, low=27.5, tilt=1.0, turn=7.0,
    mouth=dict(w=0.130, z=-0.302, smile=0.034, up=0.026, low=0.036, fat_up=0.0090, fat_low=0.0115),
    neck=NECK, neck_r=(0.198, 0.212), neck_net=gs.neck_net(NECK), under=gs.bib(BODY, H, (0.1430, -0.304, 0.0)), ear=(0.303, 0.052, -0.076))
COL = dict(skin=("#9c5a3e", "#dd9f78", "#fbd0ab"), warm="#c9583f", lash="#2c1710", rim="#b9705a", gap="#551f17", hole="#4a1c13", hair=("#20110b", "#5b3622", "#a87247"), palm="#f3c3a2", line="#bd8266")
hr.SEC = np.radians([-100, -36, 36, 100])                                                          # his locks are many and narrow: three faces across, the strands are in the map
HANDS = hv.make()                                                                                 # the bones of his fingers were made for this hand
HZ = ((0, 24, 42, 56, 66, 74, 80, 92, 100, 118, 140, 180), (0.262, 0.256, 0.226, 0.150, 0.060, -0.020, -0.030, 0.020, -0.050, -0.190, -0.268, -0.290))
BZ = ((0, 9, 16, 24, 32, 42, 55, 68, 80, 88), (-0.368, -0.364, -0.348, -0.280, -0.236, -0.214, -0.180, -0.115, -0.020, 0.030))


def body(L):
    """How thick the hair is: full on top and behind, short at the nape and by the ears."""
    z = L[:, 2]
    k = 0.032 + 0.048 * s.step(-0.12, 0.16, z) + 0.016 * s.step(0.0, 0.3, L[:, 1])
    return k * (0.35 + 0.65 * s.step(-0.30, -0.08, z)) * (0.35 + 0.65 * gs.fade(L, HZ, 0.08))


CROWN_ = (0.05, 0.42, 0.90)                                                                       # where his hair grows from, a little to his left


def mass(L):
    """That hair, combed out from the crown in fine locks: what shows between the locks laid over it."""
    r, fine, lift, c = gs.swirl(L, (0, 0.05, 0.10), CROWN_, 34, 1.6, 0.9, 5)
    h = body(L) * (0.56 + 0.22 * r + 0.06 * lift) + 0.0030 * (fine - 0.5) * s.step(0.1, 0.4, r)
    return h, 0.30 + 0.26 * r + 0.14 * fine + 0.10 * lift - 0.26 * s.step(0.90, 0.97, c)          # the whorl itself lies in the shade of what grows round it


ME = gs.Person(WHO, BODY, HEAD, H, COL, HANDS, HZ, mass, ("#f1e6d8", "#5b8a5a", "#1c3420", "#a5cc88", 30.0, 12.5), beard=BZ, freckles=0.40, lashes=0.8, nail="#e6ae92", lips=("#b05a48", "#dc917a"), under="#dba07c", scalp=0.95, edge=0.022, nape=0.16, bmass=0.028)
AT, world, HAND, BONES = ME.AT, ME.world, ME.HAND, gs.BONES


# ---------------------------------------------------------------- the hoodie
def hang(P):
    """Fleece falls from the chest and the shoulder blades; the belly is felt, the waist is not."""
    return s.ell(P, (0, 0.006, 1.02), (0.196, 0.150, 0.235))


FOLD_F = [((0.205, 1.350), (0.160, 1.285), (0.085, 1.240)), ((0.215, 1.300), (0.180, 1.200), (0.115, 1.110)), ((0.205, 1.420), (0.140, 1.390), (0.080, 1.385)), ((0.215, 1.120), (0.150, 1.060), (0.060, 1.075))]
FOLD_B = [((0.225, 1.350), (0.175, 1.250), (0.135, 1.110)), ((0.225, 1.290), (0.205, 1.180), (0.185, 1.050)), ((0.215, 1.060), (0.140, 1.000), (0.050, 1.015)), ((0.130, 1.330), (0.085, 1.230), (0.060, 1.120))]
q = 0.05                                                                                         # a row of the sleeve, in the folds' own measure
CROOK = [((4.4 * q, 0.150), (3.7 * q, 0.070), (2.8 * q, 0.000)), ((4.5 * q, 0.160), (4.6 * q, 0.070), (4.7 * q, -0.030)), ((4.6 * q, 0.170), (5.5 * q, 0.085), (6.2 * q, 0.030)), ((4.4 * q, 0.175), (3.5 * q, 0.235), (2.7 * q, 0.290)), ((4.6 * q, 0.180), (5.4 * q, 0.240), (6.1 * q, 0.285))]
DRAPE = [((0.4 * q, 0.060), (1.3 * q, 0.030), (2.4 * q, 0.045)), ((0.5 * q, 0.240), (1.4 * q, 0.270), (2.6 * q, 0.262)), ((0.5 * q, -0.040), (1.5 * q, -0.085), (2.7 * q, -0.070)), ((5.8 * q, -0.200), (6.7 * q, -0.170), (7.8 * q, -0.190)), ((6.3 * q, 0.110), (7.2 * q, 0.090), (8.3 * q, 0.120)), ((6.4 * q, -0.060), (7.4 * q, -0.090), (8.5 * q, -0.060))]
FULL = lambda r: np.interp(r, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12), (0.004, 0.010, 0.016, 0.020, 0.016, 0.014, 0.017, 0.022, 0.030, 0.026, 0.0)).astype(F)                      # noqa: E731
TOP = gs.Top(BODY, 0.022, 0.014, hang, FOLD_F, FOLD_B, CROOK, DRAPE, FULL, neck=(1.440, 1.500), side=0.132, loose=0.014, cuff=0.003)

# the hood, lying down: a section at five places round the neck, front (12) to back (180): off the middle line, height
HOOD_A = np.array([9, 45, 90, 132, 180], F)
HOOD = np.array([
    [(0.092, 1.440), (0.100, 1.462), (0.112, 1.490), (0.127, 1.503), (0.146, 1.496), (0.160, 1.468), (0.160, 1.430), (0.140, 1.400)],
    [(0.100, 1.470), (0.106, 1.500), (0.118, 1.535), (0.136, 1.552), (0.160, 1.546), (0.182, 1.512), (0.186, 1.470), (0.160, 1.440)],
    [(0.098, 1.500), (0.108, 1.512), (0.124, 1.560), (0.147, 1.588), (0.178, 1.584), (0.205, 1.552), (0.214, 1.514), (0.196, 1.480)],
    [(0.096, 1.510), (0.122, 1.490), (0.156, 1.532), (0.190, 1.572), (0.228, 1.560), (0.252, 1.490), (0.246, 1.400), (0.196, 1.345)],
    [(0.092, 1.515), (0.128, 1.470), (0.176, 1.505), (0.214, 1.556), (0.254, 1.540), (0.284, 1.440), (0.270, 1.320), (0.178, 1.250)]], F)
HM = 13


def hood():
    ang = np.array([6, 18, 32, 47, 62, 77, 92, 107, 122, 136, 150, 165, 180], F)
    rows = HOOD.shape[1]
    from_ = [[lambda a, c=HOOD[:, r, k]: s.prof(a, HOOD_A, c) for k in (0, 1)] for r in range(rows)]

    def at(i, a):
        """A place on the hood by its row and the way round (degrees)."""
        v = np.stack([np.stack([from_[r][k](a) for k in (0, 1)], -1) for r in range(rows)], 0)          # rows, points, 2
        out = np.zeros((len(a), 2), F)
        c = np.concatenate([2 * v[:1] - v[1:2], v, 2 * v[-1:] - v[-2:-1]])
        i0 = np.clip(np.floor(i).astype(int), 0, rows - 2)
        t = (i - i0)[:, None]
        n = np.arange(len(a))
        p0, p1, p2, p3 = (c[i0 + k, n] for k in range(4))
        out = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
        return out.astype(F)

    def spot(i, j):
        a = np.interp(j, np.arange(HM), ang).astype(F)
        v = at(i, a)
        g = np.radians(a)
        y0 = 0.034
        return np.stack([v[:, 0] * np.sin(g) * 0.98, y0 - v[:, 0] * np.cos(g), v[:, 1]], 1).astype(F), a
    p = cl.loft("hood", lambda i, j: (spot(i, j)[0] * 0 + 0.0, spot(i, j)[0]), rows, HM)
    P0, _ = spot(p.at["i"], p.at["j"])
    p.O = P0.copy()

    def put(p):
        i, j = p.at["i"], p.at["j"]
        P, a = spot(i, j)
        e = 0.05
        di = spot(np.clip(i + e, 0, rows - 1), j)[0] - spot(np.clip(i - e, 0, rows - 1), j)[0]
        dj = spot(i, np.clip(j + e, 0, HM - 1))[0] - spot(i, np.clip(j - e, 0, HM - 1))[0]
        N = s.unit(np.cross(dj, di))
        N = N * np.sign((N * (P - A(0, 0.034, 0) * 1.0) * A(1, 1, 0)).sum(1)[i > 4].mean())
        k = s.step(60, 120, a)
        X = np.stack([(a - 180) / 180 * 0.60, i * 0.045], 1)
        bag = [((-0.30, 0.170), (-0.20, 0.215), (-0.09, 0.240), (0.0, 0.246)), ((-0.33, 0.205), (-0.22, 0.262), (-0.10, 0.290), (0.0, 0.296)), ((-0.24, 0.175), (-0.17, 0.190), (-0.08, 0.200)), ((-0.12, 0.030), (-0.07, 0.065), (-0.03, 0.120)), ((-0.42, 0.200), (-0.36, 0.250), (-0.30, 0.300))]
        h = cl.drawn(X, bag, 0.021, 0.0130) * (0.35 + 0.65 * k)
        h += 0.008 * (s.noise(P, 9, 8) - 0.5) * k
        h += 0.0040 * b.ridge(i - 3.0, 0.32) - 0.0035 * b.ridge(i - 3.62, 0.11) - 0.0030 * b.ridge(i - 2.45, 0.11)      # the hem that holds the cord
        h -= 0.0055 * b.ridge(P[:, 0], 0.0075) * s.step(3.4, 4.0, i) * k                               # the seam down its middle
        h += 0.0032 * b.ridge(P[:, 0] - 0.014, 0.010) * s.step(3.4, 4.0, i) * k
        p.P = (P + N * h[:, None]).astype(F)
        p.P[:, 0] = np.where(j > HM - 1.001, 0, np.maximum(p.P[:, 0], 0))
        p.O, p.D = P - N * 0.03, N
        return p
    return p, put


def pocket():
    """The pouch in front: a sheet with its own thickness, open at the slanted sides."""
    cols, rows = 4, 5

    def f(i, j):
        z = np.interp(i, np.arange(rows), (0.885, 0.925, 0.965, 1.010, 1.050)).astype(F)
        w = np.interp(i, np.arange(rows), (0.170, 0.170, 0.158, 0.128, 0.104)).astype(F)
        x = w * j / (cols - 1)
        return np.stack([x * 0.72, x * 0, z], 1).astype(F), np.stack([x, x * 0 - 0.2, z], 1).astype(F)
    p = cl.loft("pocket", f, rows, cols)
    n = cols
    p = cl.hemmed(p, [[(rows - 1) * n + j for j in range(n)] + [(rows - 1 - i) * n + n - 1 for i in range(1, rows)] + [j for j in range(n - 2, -1, -1)]], 0.012, 0.02)

    def put(p):
        i, j = p.at["i"], p.at["j"]
        side = b.ridge(j - 3, 0.7) * s.step(0.4, 1.4, i) * s.step(3.9, 3.0, i)
        cl.lay(p, lambda P: TOP.cover(P) - 0.018, 0.45)
        h = 0.012 * side + 0.006 * np.sin(p.P[:, 0] * 34 + p.P[:, 2] * 22) * s.step(0, 1, i) * s.step(4, 3, i)
        ed = np.minimum(np.minimum(3 - j, i + 4 * (i < -1)), 4 - i)
        h += 0.0028 * b.ridge(ed - 0.18, 0.14) - 0.0030 * b.ridge(ed - 0.46, 0.09)
        p.P = (p.P + s.unit(p.D) * (h * (1 - p.at["in"]) - 0.030 * p.at["back"])[:, None]).astype(F)
        return p
    return p, put


def cords():
    """Two cords out of the hem of the hood, a knot and a frayed end on each; one hangs lower."""
    ps = []
    front = lambda x, z: float(-b.reach(TOP.cover, A(x * 0.8, 0, z)[None], A(x * 0.2, -0.2, 0)[None], 0.45)[0])                    # noqa: E731
    for sg, z1 in ((1, 1.205), (-1, 1.245)):
        x0 = 0.026
        line = [(sg * x0, -0.118, 1.478), (sg * 0.034, -0.158, 1.462)] + [(sg * x, front(x, z) - 0.012, z) for x, z in ((0.042, 1.405), (0.047, 1.340), (0.044, z1 + 0.030), (0.043, z1))]
        c = b.horn(line, [0.0068] * 5 + [0.0078], (0, -1, 0), 5, 6, name="cord")
        c.at["tip"] = s.step(0.80, 0.86, c.at["u"])
        ps.append(c)
    return b.join(ps, "cord"), lambda p: p


# ---------------------------------------------------------------- hair, beard, brows
def mane():
    """Many narrow locks, every one lying the way hair grows: out from the crown, down the back into the nape, down the sides
    over the ears, forward and across to his right on top. Behind they are long and lie side by side, a few thin ones over them."""
    L = hr.Locks("hair", 5)
    f = HEAD.bone
    rng = np.random.default_rng(4)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731

    def lay(phi, a, c, turn, k, w, rows, tone, lift=0.0, point=0.05, root=0.45):
        """From a to c of the way to the hairline; turn: how far it goes round on the way."""
        end = gs.grows_to(f, CROWN_, phi + turn * 0.6, HZ)
        u = np.linspace(0, 1, 5)
        for _ in range(12):                                                                      # down the neck a little is much: no tip hangs further than this below the hairline
            P, N = gs.growing(f, CROWN_, phi + turn * u ** 1.3, end * (a + (c - a) * u))
            if P[-1, 2] > np.interp(np.degrees(np.arctan2(abs(P[-1, 0]), -P[-1, 1])), *HZ) - 0.065:
                break
            c = c - 0.03
        L.add(gs.lie(f, P, N, body, k, lift), N, w, 0.0155, rows, tone=tone, root=root, point=point)
    turned = lambda phi: 9 * np.sin(np.radians(phi)) + j(4)                                       # at the sides it lies back a little, behind it falls straight    # noqa: E731
    for i in range(24):                                                                          # behind and at the sides, side by side: each runs unbroken from the crown over the ear or into the nape
        phi = 48 + 264 * (i + 0.5) / 24 + j(1.6)
        lay(phi, 0.01 + 0.035 * (i % 3), 1.05 + j(0.045), turned(phi), np.array((0.52, 0.98, 1.04, 1.00, 1.02)) * (1 + 0.07 * (-1) ** i + j(0.03)), 0.056 * (1 + j(0.13)), 7, 0.02 + j(0.035), lift=0.004, root=0.30, point=0.04)
    for i in range(13):                                                                          # thinner ones over them, ending where they like
        phi, a = 52 + 256 * ((i * 0.6180340 + 0.2) % 1.0), 0.05 + 0.24 * ((i * 0.7548777 + 0.3) % 1.0)
        a = -0.13 if i % 3 == 0 else a                                                           # some start beyond the crown and cross it
        lay(phi, a, min(a + 0.62 + j(0.10), 1.02), turned(phi) + (-1) ** i * 6, np.array((0.60, 1.06, 1.13, 1.10, 1.02)), 0.032 * (1 + j(0.18)), 5, 0.05 + j(0.03), lift=0.003, root=0.25, point=0.03)
    for i, phi in enumerate((-50, -37, -25, -13, 0, 13, 26, 39, 50)):                              # on top: forward, swept over to his right, two layers
        lay(phi + 8 + j(2), 0.06 + j(0.02), 0.66 + j(0.05), -16 + j(4), np.array([0.35, 0.98, 1.12, 0.96, 0.25]), 0.056 * (1 + j(0.12)), 4, 0.03 + j(0.03))
        lay(phi + 11 + j(2), 0.48 + j(0.03), 1.00 + j(0.06), -20 + j(5), np.array([0.45, 1.05, 1.18, 1.05, 0.70]), 0.054 * (1 + j(0.12)), 4, 0.05 + j(0.03), lift=0.006)
    for q0, t0, w, wd in ((-40, 36, -8, 0.030), (-26, 29, -12, 0.036), (-9, 25, -13, 0.036), (6, 25, -14, 0.034), (22, 29, 7, 0.030)):       # and what falls over the brow
        P, N = hr.top(f, [q0, q0 + w * 0.5, q0 + w, q0 + w * 1.5], [t0 + 26, t0 + 10, t0 - 3, t0 - 13 + j(2)], (0.060, 0.078, 0.052, 0.020))
        L.add(P, N, wd, 0.016, 4, tone=0.06 + j(0.03), root=0.5)
    return L


def beard():
    """Full but trimmed: its body lies on the skin (Person.head); the locks are its lower edge and its moustache."""
    L = hr.Locks("beard")
    rng = np.random.default_rng(5)
    f = HEAD.bone
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    for sg in (-1, 1):
        for az, z0, z1, w in ((76, -0.200, -0.375, 0.040), (62, -0.270, -0.445, 0.044), (48, -0.325, -0.490, 0.044), (34, -0.360, -0.530, 0.042)):
            P, N = hr.over(f, np.array([az, az - 1, az - 4, az - 9 + j(2)]) * sg, (z0, b.lerp(z0, z1, 0.4), b.lerp(z0, z1, 0.75), z1), (0.006, 0.022, 0.026, 0.012))
            L.add(P, N, w, 0.016, 3, tone=-0.06 + j(0.03), root=0.6)
    y0 = float(HEAD.my[0])
    for i, (x, w) in enumerate(((-0.066, 0.040), (0.068, 0.040), (0.026, 0.040), (-0.026, 0.040))):
        lo = -0.548 + 0.40 * abs(x) + j(0.008)
        P = np.array([(x, y0 + 0.040, -0.405), (x * 1.04, y0 + 0.004, -0.445), (x * 0.92, y0 + 0.018, -0.500), (x * 0.66 + j(0.006), y0 + 0.070, lo)], F)
        L.add(P, s.unit(np.stack([P[:, 0] * 2.0, P[:, 0] * 0 - 1, P[:, 0] * 0 - 0.12], 1)), w, 0.020, 4, tone=0.0 + j(0.03), root=0.6)
    for sg in (-1, 1):
        x = A(0.004, 0.052, 0.106, 0.158)
        z = A(-0.238, -0.250, -0.272, -0.300)
        y = np.interp(x, HEAD.mx, HEAD.my) - A(0.022, 0.034, 0.034, 0.014)
        P = np.stack([x * sg, y, z], 1).astype(F)
        L.add(P, s.unit(np.stack([x * 1.6 * sg, x * 0 - 1, x * 0 + 0.20], 1)), 0.024, 0.017, 5, tone=0.06, root=0.8)
    return L


BROWS = ((0.046, 0.124, 0.094, 0.116, 0.0145), (0.095, 0.182, 0.106, 0.126, 0.0150), (0.150, 0.232, 0.120, 0.104, 0.0120))

# ---------------------------------------------------------------- the glasses
GC, GR = A(0.143, -0.452, -0.012), 0.100                                                          # where a glass sits, how large its ring is
GW = s.unit(A(0.150, -1, -0.10))                                                                   # the way it looks


def ringat(sg, r, n):
    w = GW * A(sg, 1, 1)
    e = s.unit(np.cross(w, A(0, 0, 1)))
    f = np.cross(e, w)
    t = 2 * np.pi * np.arange(n) / n
    f = f if f[2] > 0 else -f
    return GC * A(sg, 1, 1) + (np.cos(t)[:, None] * e + np.sin(t)[:, None] * f * 0.94) * r


def bent(name, pts, r, n=4, rows=5):
    return b.horn(pts, r, (0, 0, 1), n, rows, name=name)


def glasses():
    ps = []
    for sg in (1, -1):
        r = b.ringed(ringat(sg, GR, 14), 4, 0.0085, name="frame")
        ps.append(b.Piece("frame", r.O, r.D, r.Q, at=dict(u=np.zeros(len(r.O), F))))
        ps[-1].seams, ps[-1].P = r.seams, r.P
        arm = bent("arm", [(sg * 0.241, -0.424, 0.020), (sg * 0.292, -0.330, 0.030), (sg * 0.334, -0.100, 0.040), (sg * 0.338, 0.050, 0.030), (sg * 0.330, 0.125, -0.050)], [0.0085, 0.0080, 0.0075, 0.0072, 0.0060], 4, 6)
        ps.append(arm)
    br = bent("bridge", [(-0.050, -0.470, 0.020), (-0.022, -0.486, 0.036), (0.022, -0.486, 0.036), (0.050, -0.470, 0.020)], [0.0078] * 4, 4, 5)
    ps.append(br)
    p = b.join(ps, "glasses")

    def put(p):
        p.P = world(p.P)
        return p
    return p, put


def lens():
    ps = []
    for sg in (1, -1):
        rim = ringat(sg, GR * 0.985, 10)
        c = GC * A(sg, 1, 1)
        w = GW * A(sg, 1, 1)
        P = np.vstack([rim, c + (rim - c) * 0.55 + w * 0.006, [c + w * 0.009]]).astype(F)
        q = b.sheet(2, 10, True).tolist() + [[10 + k, 10 + (k + 1) % 10, 20, 20] for k in range(10)]
        p = b.Piece("lens", P - w * 0.05, np.tile(w, (len(P), 1)), q)
        p.P = P
        ps.append(cl.outward(p))
    p = b.join(ps, "lens")

    def put(p):
        p.P = world(p.P)
        return p
    return p, put


PARTS = dict(
    head=(ME.head, "whole", 3, dict(dense=3.2, full=True)), ear=(ME.ear, "mirror", 2, dict(dense=2.6)), lid=(ME.lid, "mirror", 2, dict(dense=2.4)), eye=(ME.eye, "mirror", 2, dict(dense=2.6)), teeth=(ME.teeth, "one", 2, dict(dense=0.9)),
    hand=(ME.hand, "mirror", 3, dict(dense=2.5)), top=(TOP.trunk, "whole", 3, dict(dense=1.0, calm=6)), sleeve=(TOP.sleeve, "mirror", 3, dict(dense=1.4, calm=6)), hood=(hood, "whole", 3, dict(dense=1.45, calm=5)),
    pocket=(pocket, "whole", 2, dict(dense=0.5)), cord=(cords, "one", 1, dict(dense=0.9)),
    hair=(ME.locks(mane), "one", 2, dict(dense=2.0, strips=5, strip=(0.080, 0.27), group="soft")), beard=(ME.locks(beard), "one", 2, dict(dense=1.6, strips=3, strip=(0.045, 0.11), group="soft")), brow=(ME.eyebrows(BROWS), "one", 1, dict(dense=1.6, strips=1, strip=(0.034, 0.10), group="soft")),
    glasses=(glasses, "one", 1, dict(dense=1.0, group="soft", sees=False)), lens=(lens, "one", 0, dict(dense=0.15, hard=True, group="lens", sees=False)))

# ---------------------------------------------------------------- paint
FLEECE, RIB = ("#123021", "#2f6b48", "#6dac80"), ("#0f281b", "#275a3c", "#5a9770")
CORD, WIRE = ("#8c7f64", "#e2d7bc", "#fffaf0"), ("#4a2d10", "#a8752e", "#f2cd80")


def paint(name, P, N, at):
    if name in ("head", "ear", "lid", "eye", "hand", "teeth"):
        return ME.paint_skin(name, P, N, at)
    if name == "hair":
        return ME.paint_hair(name, P, N, at, (-0.14, -0.04, 0.05, 0.12, 0.20))
    if name == "beard":
        return ME.paint_hair(name, P, N, at, (-0.06, 0.02, 0.08))
    if name == "brow":
        return ME.paint_hair(name, P, N, at, (-0.24,))
    n = len(P)
    k = pt.Look(P, N, at)
    if name == "glasses":
        c = k.three(WIRE, 24, 0.12, 0.20, 0.6, 0.6, 0.6, 3)
        c = pt.over(c, "#5a3216", 0.45 * s.step(0.52, 0.72, s.noise(P, 40, 2)))
        return c, np.full(n, 0.30), np.full(n, 0.80, F), None
    if name == "lens":
        return np.zeros((n, 3), F) + pt.hexa("#eaf4f2"), np.full(n, 0.06), np.zeros(n, F), None
    if name == "cord":
        c = k.three(CORD, 30, 0.10)
        c = pt.over(c, "#a08e6a", 0.5 * s.step(0.55, 0.8, np.abs(np.sin(at["u"] * 90 + np.arctan2(N[:, 0], N[:, 1])))))
        c = pt.over(c, "#7a5c36", 0.85 * b.ridge(at["u"] - 0.84, 0.020))
        return c, np.full(n, 0.80), np.zeros(n, F), None
    c, rough, metal, bump = gs.cloth(k, FLEECE, 2, 7)
    pile = s.noise(P, 90, 7)
    c = c * (0.955 + 0.09 * pile)[:, None]
    if name == "top":
        z, al = P[:, 2], np.arctan2(P[:, 0], -P[:, 1])
        rb = (1 - s.step(0.862, 0.880, z)) * (at["in"] < 0.5)
        c = pt.mix(c, ribbed(k, np.cos(al * TOP.hem)), rb)
        # a d20 printed on the breast, worn
        v = np.stack([P[:, 0], z - 1.205], 1)
        six = [A(np.sin(t), np.cos(t)) * 0.066 for t in np.radians(np.arange(6) * 60)]
        tri = [A(np.sin(t), np.cos(t)) * 0.036 for t in np.radians((0, 120, 240))]
        seg = [(six[i], six[(i + 1) % 6]) for i in range(6)] + [(tri[i], tri[(i + 1) % 3]) for i in range(3)] + [(tri[i], six[(2 * i + w) % 6]) for i in range(3) for w in (-1, 0, 1)]
        d = np.min([s.along(v, a, c_)[1] for a, c_ in seg], 0)
        c = pt.over(c, "#eee4c4", 0.80 * s.step(0.0046, 0.0026, d) * (P[:, 1] < -0.05) * s.step(0.22, 0.40, s.noise(P, 70, 3)))
        c = stitched(c, np.abs(at["rim"] - 0.70), 0.05, z * 40)
    if name == "sleeve":
        r = at["row"]
        t = np.arctan2(at["sa"], at["ca"])
        c = pt.mix(c, ribbed(k, np.cos(t * TOP.ribs)), s.step(9.6, 9.9, r) * (at["in"] < 0.5))
        c = pt.glaze(c, "#8fae98", 0.35 * pt.line(r - 9.62, 0.10))
    if name == "hood":
        i = at["i"]
        c = stitched(c, np.abs(i - 3.80), 0.07, at["j"] * 9)
        c = stitched(c, np.abs(i - 2.28), 0.07, at["j"] * 9)
        c = pt.glaze(c, "#7fa08a", 0.35 * s.step(1.9, 0.6, i))
        c = stitched(c, np.abs(np.abs(P[:, 0]) - 0.017) * (i > 3.9) + 9 * (i <= 3.9), 0.0028, P[:, 2] * 80 + P[:, 1] * 80)
    if name == "pocket":
        i, j = at["i"], at["j"]
        c = stitched(c, np.abs(np.minimum(3 - j, 4 - i) - 0.46), 0.07, (j + i) * 9)
    return c, rough, metal, bump


def ribbed(k, w):
    c = k.three(RIB, 14, 0.08, 0.10, 0.45, 0.6, 0.55, 5)
    return pt.over(c, RIB[0], 0.45 * s.step(0.1, -0.9, w))


def stitched(c, d, w, t):
    return pt.over(c, "#8cc49a", 0.50 * pt.line(d, w) * pt.dashes(t, 1.0))


def density(name, p):
    return ME.density(name, p)


cut, spread = ME.cut, ME.spread


def weights(name, P, p):
    if name in ("top", "pocket"):
        w = TOP.bones(P)
        return w
    if name == "sleeve":
        return TOP.arm_bones(P, p.at["row"])
    if name == "hood":
        w = TOP.bones(P * A(0.80, 1, 1))
        k = 0.45 * s.step(0.17, 0.11, s.norm(P[:, :2] - A(0, 0.034))) * s.step(1.46, 1.52, P[:, 2])
        w = {n: v * (1 - k) for n, v in w.items()}
        w["neck"] = k
        return w
    if name == "cord":
        return {"chest": np.ones(len(P), F)}
    return ME.weights(name, P, p)


FILE, NAME, IRIS = "folk__gm.glb", "gm", 30.0
# the fingers until a clip moves them: resting on the table's edge
REST = dict(l=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6), r=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6))
