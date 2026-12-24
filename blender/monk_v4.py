"""The monk. An elf past his youth, dark brown skin, a long narrow face with high cheekbones, black hair drawn up into a
knot, a thin line of beard along the jaw and a tuft on the chin: a yellow robe crossed left over right and held by a wound
navy sash, wide sleeves, bare forearms and bare feet, and the sword through the sash at his left hip.

What he is made to do on the page: run in, skid to a stop, stand with his left hand on the hilt, look up, cheer, put a hand to
his head. The arms lift the robe from the shoulder; the skirt opens over the running legs.

Measures (rig units; the figure is 2.43 tall without the knot, 5.4 heads of 0.452): chin 1.973, shoulder 1.815, elbow 0.599
out, wrist 0.919 out, crotch 1.035, knee 0.645, ankle 0.155; shoulders 0.57 wide, hips 0.34; hand 0.33 (0.73 of a head), foot
0.39. Worn from the skin out: robe (heavy cotton, 0.013, two layers where it crosses) / sash (0.024 wound) / sword.
By choice: the ears are an elf's, drawn out to a point well above the brow line.
"""
import numpy as np

import base_v4 as b
import cloth_v4 as cl
import hair_v4 as hr
import hand_v3 as hv
import head_v4 as hd
import monk_person_v4 as mp
import paint_v4 as pt
import sdf_v3 as s
from gear_v4 import around
from monk_person_v4 import BONES, lathe  # noqa: F401
from sdf_v3 import A, F

deg = np.radians
H, AT = 0.452, A(0, 0.002, 2.203)
B = mp.Body(0.253, 0.599, 0.919, 0.136, wide=0.93, deep=0.95, limb=0.93)
IRIS = 30.0


def chest(P):
    """The front of the trunk, for the skin an open robe shows."""
    return s.smax(s.smax(B.trunk(P * H + AT) / F(H), P[:, 1] + 0.10, 0.06), np.abs(P[:, 0]) - 0.24, 0.06)


HEAD = hd.Head(
    under=chest, skull=((0, 0.050, 0.165), (0.308, 0.428, 0.335)), forehead=((0, -0.115, 0.170), (0.246, 0.290, 0.235)), maxilla=((0, -0.145, -0.120), (0.232, 0.232, 0.255)),
    malar=((0.150, -0.272, -0.082), (0.206, -0.212, -0.070), (0.250, -0.100, -0.056), (0.274, 0.010, -0.050)), malar_r=(0.040, 0.040, 0.025, 0.016),
    jaw=((0.214, 0.050, -0.150), (0.196, 0.016, -0.285), (0.132, -0.160, -0.408), (0.044, -0.276, -0.462)), jaw_r=(0.032, 0.036, 0.034, 0.036), mandible=((0, -0.070, -0.255), (0.212, 0.245, 0.205)),
    chin=((0, -0.300, -0.446), (0.058, 0.050, 0.054)), muzzle=((0, -0.250, -0.280), (0.126, 0.136, 0.118)), socket=((0.140, -0.424, 0.002), (0.090, 0.080, 0.056)),
    brow=((0.055, -0.368, 0.070), (0.125, -0.350, 0.096), (0.200, -0.288, 0.092), (0.250, -0.200, 0.054)), brow_r=(0.027, 0.031, 0.028, 0.023),
    ridge=((0.040, -0.368), (0.005, -0.380), (-0.050, -0.414), (-0.110, -0.446), (-0.158, -0.462), (-0.182, -0.452), (-0.202, -0.424)), nose_w=((0.040, 0.020, 0.072), (0.000, 0.0165, 0.056), (-0.050, 0.021, 0.058), (-0.110, 0.026, 0.066), (-0.158, 0.034, 0.066), (-0.202, 0.026, 0.056)), nose_z=-0.196,
    tip=((0, -0.446, -0.160), (0.038, 0.034, 0.031)), wing=((0.0480, -0.400, -0.170), (0.0235, 0.044, 0.028)), hole=((0.0250, -0.432, -0.196), (0.0125, 0.026, 0.015)),
    eye=(0.127, -0.314, 0.0), r=0.0680, wide=60, up=19, low=26.2, tilt=6.0, turn=7.0,
    mouth=dict(w=0.114, z=-0.296, smile=0.026, bow=0.009, up=0.031, low=0.037, fat_up=0.0120, fat_low=0.0140),
    bib=((-0.99, -0.93, -0.91, 0.19, -0.18), (-1.12, -0.97, -0.94, 0.21, -0.25), (-1.27, -1.01, -0.97, 0.22, -0.30)), neck=((0, 0.075, -0.20), (0, 0.100, -1.15)), neck_r=(0.180, 0.190), adam=0.020, ear=(0.256, 0.050, -0.070))

HANDS = hv.make(long=(0.90, 1.00, 0.92, 0.70), meat=0.94, bone=0.9, fat=((0.126, 0.113, 0.099, 0.080), (0.129, 0.116, 0.102, 0.082), (0.123, 0.110, 0.096, 0.078), (0.107, 0.095, 0.083, 0.068)))
WRIST, HAND = A(0.966, 0.0, 1.815), 0.158

SKIN, WARM = ("#3f2417", "#80543a", "#b98a64"), "#a0553a"
HAIR = ("#08070a", "#1c181b", "#594b4e")
ROBE, NAVY = ("#8f5a0a", "#e2ab28", "#ffe184"), ("#121a36", "#2f3e6c", "#7488bd")
BRASS, LACQ, CORD = ("#5a370f", "#c08c34", "#ffe7a2"), ("#0b0d18", "#20263c", "#5e6a94"), ("#141a30", "#33406a", "#7f90c0")


# ---------------------------------------------------------------- where hair grows on his skin
HZ = (0, 10, 24, 38, 50, 58, 66, 74, 81, 92, 104, 130, 180), (0.244, 0.256, 0.280, 0.276, 0.205, 0.120, 0.060, -0.020, -0.090, 0.030, -0.040, -0.170, -0.225)


def grown(L):
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    w = 0.008 * (s.noise(L, 30, 3) - 0.5) + 0.010 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    sc = s.step(-0.008, 0.012, L[:, 2] - np.interp(az, *HZ) + w)
    # a line along the edge of the jaw, thin before the ear, and the ground of the tuft
    mid = np.interp(az, (0, 12, 26, 42, 58, 70, 82), (-0.462, -0.450, -0.420, -0.366, -0.290, -0.190, -0.080))
    hw = np.interp(az, (0, 12, 26, 42, 58, 70, 82), (0.050, 0.046, 0.032, 0.029, 0.029, 0.028, 0.024))
    bd = s.step(0.010, -0.008, np.abs(L[:, 2] - mid) - hw + w) * s.step(86, 80, az) * (L[:, 1] < 0.03)
    return sc.astype(F), bd.astype(F)


ME = mp.Person(HEAD, H, AT, HANDS, WRIST, HAND, B, SKIN, WARM, ("#7c4132", "#b87866", "#2c120d"), ("#b98a74", "#ecd2bd"), ("#f1e6d8", "#8a5a28", "#2a170b", "#d29a52", 30.0, 12.0), grown, HAIR,
               dict(tall=0.250, out=40, lean=16, way=(0.80, 0.42, 0.46), long=0.36, bow=0.04, narrow=4.4), blood=0.75, palm=("#cc9a7c", 0.90, "#8a5a44"), lash="#120a08")
world = ME.world


# ---------------------------------------------------------------- the robe: body and sleeves cut in one
def cross(z):
    """Where the front edge runs (x): from the side of the neck, over the breastbone, to the other hip."""
    return (z - 1.655) * 0.42


def slope(P, up=0.0):
    return (P[:, 2] - (1.958 + up - 0.50 * np.abs(P[:, 0]))) * 0.88


def coat(P):
    d = B.trunk(P) - 0.030
    X = b.mirror(P)
    d = s.smin(d, s.ell(X, (0, -0.030, 1.690), (0.190, 0.142, 0.190)), 0.08)                        # it lies over the chest and the shoulder blades, not in between them
    d = s.smin(d, s.ell(X, (0, 0.040, 1.690), (0.190, 0.148, 0.200)), 0.08)
    d = s.smin(d, s.ell(X, (0.040, -0.048, 1.410), (0.172, 0.128, 0.135)) - 0.006, 0.07)            # it is drawn up a little over the sash, and falls
    return s.smin(d, s.ell(X, (0.040, 0.042, 1.415), (0.170, 0.124, 0.130)) - 0.006, 0.07)


SX = np.array([0.10, 0.20, 0.30, 0.42, 0.55, 0.68, 0.80], F)


def tube(P):
    """The sleeve, a wide flat bag on the arm: close over the top, hanging below."""
    x, y, z = np.abs(P[:, 0]), P[:, 1] - 0.004, P[:, 2] - 1.815
    up = s.prof(x, SX, (0.082, 0.082, 0.084, 0.082, 0.082, 0.082, 0.088))
    lo = s.prof(x, SX, (0.105, 0.112, 0.112, 0.114, 0.126, 0.156, 0.190))
    w = s.prof(x, SX, (0.088, 0.090, 0.092, 0.088, 0.084, 0.086, 0.090))
    h = np.where(z > 0, up, lo)
    return s.smax((np.sqrt((y / w) ** 2 + (z / h) ** 2 + 1e-9) - 1) * 0.086, 0.150 - x, 0.02)


def robe_(P):
    return s.smin(np.maximum(coat(P), slope(P, 0.028)), tube(P), 0.055).astype(F)


LOW = np.array([1.185, 1.255, 1.325, 1.400, 1.480, 1.560, 1.630], F)
RINGS = np.array([0.290, 0.345, 0.405, 0.465, 0.520, 0.558, 0.584, 0.614, 0.640, 0.685, 0.735, 0.770, 0.782], F)
LINING = ((0.784, 0.4), (0.774, 1.0), (0.700, 1.0), (0.600, 1.6))
ELBOW = [((0.556, 0.045), (0.578, 0.150), (0.562, 0.245)), ((0.606, 0.060), (0.602, 0.160), (0.612, 0.235)), ((0.652, 0.050), (0.630, 0.145), (0.646, 0.225)), ((0.500, 0.080), (0.535, 0.150), (0.520, 0.200)), ((0.690, 0.120), (0.665, 0.170), (0.680, 0.215))]
PIT = [((0.245, 0.275), (0.305, 0.205), (0.390, 0.160), (0.480, 0.140)), ((0.245, -0.275), (0.310, -0.195), (0.395, -0.140), (0.470, -0.115)), ((0.255, 0.305), (0.340, 0.275), (0.450, 0.255), (0.560, 0.262)), ((0.250, -0.305), (0.335, -0.262), (0.440, -0.232))]
DROP = [((0.640, -0.17), (0.700, -0.195), (0.780, -0.21)), ((0.630, 0.21), (0.700, 0.225), (0.782, 0.235)), ((0.655, 0.05), (0.720, 0.06), (0.782, 0.055)), ((0.660, -0.06), (0.720, -0.075), (0.782, -0.085)), ((0.36, 0.03), (0.44, 0.045), (0.52, 0.09)), ((0.690, 0.135), (0.740, 0.140), (0.782, 0.145))]
FRONT = [((0.155, 1.820), (0.128, 1.680), (0.066, 1.520), (-0.010, 1.360), (-0.050, 1.280)), ((0.190, 1.730), (0.172, 1.590), (0.128, 1.440), (0.078, 1.300)), ((0.200, 1.620), (0.190, 1.480), (0.160, 1.320)), ((0.110, 1.800), (0.075, 1.690), (0.015, 1.560)), ((0.175, 1.660), (0.150, 1.540), (0.105, 1.400)),
         ((0.110, 1.300), (0.105, 1.355), (0.120, 1.400)), ((0.055, 1.290), (0.045, 1.330), (0.050, 1.375)), ((-0.020, 1.290), (-0.030, 1.325), (-0.020, 1.360))]
REAR = [((0.200, 1.700), (0.165, 1.580), (0.120, 1.440), (0.095, 1.290)), ((0.200, 1.610), (0.185, 1.470), (0.160, 1.300)), ((0.165, 1.800), (0.115, 1.660), (0.075, 1.500), (0.060, 1.330)), ((0.035, 1.290), (0.030, 1.360), (0.045, 1.430)), ((0.095, 1.290), (0.090, 1.350), (0.105, 1.410)), ((0.150, 1.295), (0.150, 1.340), (0.165, 1.385))]


def robe():
    ang = deg(np.array([0, 0, 0, 61, 73, 85, 97, 109, 121, 138, 152, 166, 180], F))
    O, T, q, idx, at = [], [], [], {}, dict(sg=[], sl=[], lin=[], ax=[], edge=[])

    def add(key, o, t, sg, sl=0.0, lin=0.0, ax=0.0, edge=0.0):
        if key in idx:
            return
        idx[key] = len(O)
        O.append(A(*o) * A(sg, 1, 1)), T.append(A(*t) * A(sg, 1, 1))
        for k, v in dict(sg=sg, sl=sl, lin=lin, ax=ax, edge=edge).items():
            at[k].append(v)
    n = len(LOW)
    fz, bz = (1.690, 1.745, 1.800, 1.850), (1.695, 1.762, 1.830, 1.890)
    out_f, out_b = (0.190, 0.194, 0.200, 0.210), (0.196, 0.198, 0.203, 0.212)
    seams = set()
    for sg in (1, -1):
        nm = lambda *k: ("m",) + k if k[-1] == 12 and k[0] != "s" else (sg,) + k                   # noqa: E731,B023    # the middle of the back belongs to both

        def f(*k):
            i = [idx[nm(*x)] for x in k]
            q.append(i if sg > 0 else [i[1], i[0], i[3], i[2]])                                    # noqa: B023
        for r, z in enumerate(LOW):
            e = float(cross(z)) if sg > 0 else max(float(cross(z)), -0.075)
            p0 = np.arcsin(np.clip(e / 0.19, -1, 1))
            a = ang.copy()
            a[:3] = p0 + (ang[3] - p0) * np.array((0, 0.30, 0.66))
            for c in range(13):
                add(nm(r, c), (0, 0.004, z), (0.2 * np.sin(a[c]), 0.004 - 0.17 * np.cos(a[c]), z), sg if c < 12 else 0, edge=float(c == 0))
        for k in range(4):
            g = float(cross(fz[k]))
            for c in range(4):
                x = g + (out_f[k] - g) * (0, 0.32, 0.66, 1)[c]
                add(nm("f", k, c), (x * 0.78, 0.0, min(fz[k], 1.80) - 0.01), (x, -0.15, fz[k] + (0.018 if k == 3 else 0) * (c < 3)), sg, edge=float(c == 0))
            for c, x in zip((8, 9, 10, 11, 12), (out_b[k], out_b[k] * 0.77, out_b[k] * 0.55, 0.055 + 0.028 * k / 3, 0.0)):
                zz = bz[k] + 0.030 * (k == 3) * (c > 9)
                add(nm("b", k, c), (x * 0.78, 0.02, min(zz, 1.82) - 0.01), (x, 0.17, zz + 0.012 * (k == 3) * (c > 8)), sg if c < 12 else 0, edge=float(k == 3 and c > 10))
        for c, x in enumerate((0.094, 0.130, 0.172, 0.222)):
            add(nm("t", c), (x * 0.94, 0.014, 1.78), (x, 0.016, 1.95), sg, edge=float(c == 0))
        for r in range(n - 1):
            for c in range(12):
                f((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
        for k in range(4):
            for c in range(3):
                lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("f", k - 1, c), ("f", k - 1, c + 1)]
                f(lo[0], lo[1], ("f", k, c + 1), ("f", k, c))
            for c in (8, 9, 10, 11):
                lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("b", k - 1, c), ("b", k - 1, c + 1)]
                f(lo[0], lo[1], ("b", k, c + 1), ("b", k, c))
        for c in range(3):
            f(("f", 3, c), ("f", 3, c + 1), ("t", c + 1), ("t", c))
            f(("t", c), ("t", c + 1), ("b", 3, 10 - c), ("b", 3, 11 - c))
        # the sleeve goes on from the armhole's fifteen points
        hole = [(n - 1, c) for c in range(3, 9)] + [("b", k, 8) for k in range(4)] + [("t", 3)] + [("f", k, 3) for k in (3, 2, 1, 0)]
        m = len(hole)
        hp = np.array([T[idx[nm(*k)]] for k in hole]) * A(sg, 1, 1)
        th = np.unwrap(np.arctan2(hp[:, 1], hp[:, 2] - 1.80))                                      # 0 on top, a quarter on behind
        even = th.mean() + (np.arange(m) - (m - 1) / 2) * np.sign(th[-1] - th[0]) * 2 * np.pi / m
        prev = hole
        for r, (x, lin) in enumerate([(x, 0.0) for x in RINGS] + list(LINING)):
            w = min(1.0, 0.45 + 0.28 * r)
            g = th * (1 - w) + even * w
            for i in range(m):
                add((sg, "s", r, i), (x, 0.004, 1.812 - 0.01 * min(r, 4)), (x, 0.004 + 0.2 * np.sin(g[i]), 1.80 + 0.2 * np.cos(g[i])), sg, 1.0, lin, x)
            row = [("s", r, i) for i in range(m)]
            for i in range(m):
                f(prev[i], prev[(i + 1) % m], row[(i + 1) % m], row[i])
            if r:
                seams.add((idx[(sg, "s", r - 1, 2)], idx[(sg, "s", r, 2)]))
            else:
                seams.add((idx[nm(*hole[2])], idx[(sg, "s", 0, 2)]))
                ring0 = [idx[nm(*k)] for k in hole]
                seams |= {(ring0[i], ring0[(i + 1) % m]) for i in range(m)}
            prev = row
        r = len(RINGS)
        seams |= {(idx[(sg, "s", r, i)], idx[(sg, "s", r, (i + 1) % m)]) for i in range(m)}            # the lining lies apart
        seams |= {(idx[nm("t", c)], idx[nm("t", c + 1)]) for c in range(3)}
        idx[(sg, "edgeline")] = [idx[nm(r, 0)] for r in range(n)] + [idx[nm("f", k, 0)] for k in range(4)] + [idx[nm("t", 0)], idx[nm("b", 3, 11)], idx[nm("b", 3, 12)]]
    O, T = np.array(O, F), np.array(T, F)
    p = b.Piece("robe", O, T - O, q, at={k: np.array(v, F) for k, v in at.items()})
    p.seams = {tuple(sorted(e)) for e in seams}

    def put(p):
        b.cast(p, robe_, 0.34)
        N = s.unit(p.D)
        P, sg, lin, sl = p.P, p.at["sg"], np.clip(p.at["lin"], 0, 1), p.at["sl"]
        ax = np.abs(P[:, 0])
        X = np.stack([P[:, 0] * np.where(sg < 0, -1, 1), P[:, 2]], 1)
        fr = s.step(0.05, -0.05, P[:, 1])
        body = s.step(0.29, 0.20, ax)
        h = (cl.drawn(X, FRONT, 0.022, 0.0105) * fr + cl.drawn(np.stack([ax, P[:, 2]], 1), REAR, 0.024, 0.0095) * (1 - fr)) * body
        t = (np.arctan2(-P[:, 1], P[:, 2] - 1.80) / (2 * np.pi) + 0.5) % 1.0                         # round the arm: a half is on top
        hs = around(t, ax, ELBOW, 0.0150, 0.0105) + around(t, ax, PIT, 0.019, 0.0125) + around(t, ax, DROP, 0.020, 0.0105)
        h = h + hs * s.step(0.20, 0.30, ax)
        h = h + 0.005 * (s.noise(P, 8, 2) - 0.5)
        h = h + 0.0045 * b.ridge(ax - 0.768, 0.012) * sl                                          # the turned-up hem
        close = np.clip(p.at["lin"] - 1, 0, 1) / 0.6                                              # inside, the lining draws in to the arm
        h = h * (1 - 0.5 * lin) - 0.013 * lin - close * 0.026
        # the under side of the crossing lies beneath the upper
        und = (sg < -0.01) * fr * s.step(0.10, 0.03, X[:, 0])
        h = h + 0.006 * (sg > 0.01) * fr * s.step(0.10, -0.02, X[:, 0]) - 0.011 * und
        h = h * s.step(-0.02, 0.05, P[:, 2] - 1.185) + 0
        p.P = (P + N * h[:, None]).astype(F)
        p.at["h"] = (h * (1 - lin)).astype(F)
        p.at["und"], p.at["tt"] = und.astype(F), t.astype(F)
        return p
    robe.lines = {sg: idx[(sg, "edgeline")] for sg in (1, -1)}
    return p, put


def collar():
    """The navy band sewn along the crossing edge: up the front, round the neck, down the other side and under."""
    zs = np.array([1.200, 1.270, 1.340, 1.410, 1.480, 1.550, 1.620, 1.690, 1.750, 1.805], F)
    O = [(cross(z) * 0.6, 0.0, z) for z in zs] + [(0.072, -0.01, 1.810), (0.086, 0.014, 1.815), (0.070, 0.05, 1.825), (0.040, 0.05, 1.830)]
    T = [(cross(z), -0.2, z) for z in zs] + [(0.090, -0.075, 1.915), (0.104, 0.012, 1.990), (0.090, 0.105, 1.960), (0.050, 0.190, 1.930)]
    O, T = np.array(O, F), np.array(T, F)
    down = slice(8, None)                                                                          # the other side, as far as it is seen
    k = np.arange(len(O))[::-1]
    k = k[k >= 6]
    O = np.concatenate([O, [(0, 0.05, 1.832)], O[k] * A(-1, 1, 1)]).astype(F)
    T = np.concatenate([T, [(0, 0.205, 1.928)], T[k] * A(-1, 1, 1)]).astype(F)
    f = lambda P: np.maximum(coat(P), slope(P, 0.028))                                            # noqa: E731
    d = s.unit(T - O)
    P = O + d * b.reach(f, O, d, 0.4)[:, None]
    N = s.unit(s.grad(f, P, 0.012))
    side = np.concatenate([np.ones(14), [0.0], -np.ones(len(k))])
    # it stands away from the neck and leans out
    z = P[:, 2]
    N = s.unit(N + (np.stack([np.sign(P[:, 0]) * 0.75, P[:, 1] * 6, z * 0 + 0.1], 1)) * s.step(1.84, 1.90, z)[:, None]).astype(F)
    c = s.curve(np.hstack([P, N, side[:, None]]), 34)
    P, N, side = c[:, :3], s.unit(c[:, 3:6]), c[:, 6]
    t = s.unit(np.gradient(P, axis=0))
    sd = s.unit(np.cross(t, N))
    sd = sd * np.where((sd[:, 2:3] < 0) & (np.abs(P[:, 2:3]) > 1.89), 1, 1)
    neck = s.step(1.84, 1.92, P[:, 2])[:, None]
    lift = (-0.022 * (side < -0.2) * s.step(1.72, 1.635, P[:, 2]))[:, None]
    sec = [(-1, -0.6), (-1.02, 0.55), (-0.88, 1.0), (0.0, 1.12), (0.88, 1.0), (1.02, 0.55), (1, -0.6)]
    n = len(P)
    hw = 0.0245
    skin = lambda Q: (HEAD.bone((Q - AT) / F(H)) * F(H) + 0.004).astype(F)                          # noqa: E731    # a facing goes from its inner edge down to the skin
    e0 = P - sd * hw + N * lift
    face = b.press((e0 - N * 0.010 + A(0, 0, -0.012)).astype(F), skin, 0.006, 8, 0.03)
    V = np.concatenate([P + sd * (a * hw) + N * (h * 0.0125 + 0.003) + N * lift + A(0, 0, 0.012) * neck for a, h in sec])
    V = np.concatenate([face, V]).astype(F)
    sec = [(-1.4, -2.0)] + sec
    m = np.concatenate([face * 2 - V[n:2 * n]] + [P - N * 0.03] * (len(sec) - 1)).astype(F)
    p = b.Piece("collar", m, V - m, b.sheet(len(sec), n), at=dict(ac=np.repeat([a for a, _ in sec], n), h=np.repeat([h for _, h in sec], n), al=np.tile(np.arange(n), len(sec)), sg=np.tile(side, len(sec))))
    p.P = V

    def put(p):
        p.P = (p.P + s.unit(p.D) * (0.0022 * (s.noise(p.P, 16, 4) - 0.5) + 0.0018 * b.ridge(np.abs(p.at["ac"]) - 0.78, 0.10))[:, None]).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- the skirt
def skirt_r(a, z):
    """How far out it hangs at an angle (0 in front, his left positive) and a height, before its folds."""
    t = np.clip((1.24 - z) / 0.86, 0, 1)
    rx = np.interp(t, (0, 0.10, 0.22, 0.45, 0.75, 1), (0.188, 0.206, 0.222, 0.236, 0.250, 0.266))
    rf = np.interp(t, (0, 0.10, 0.22, 0.45, 0.75, 1), (0.146, 0.156, 0.166, 0.182, 0.194, 0.206))
    rb = np.interp(t, (0, 0.10, 0.22, 0.45, 0.75, 1), (0.148, 0.170, 0.190, 0.196, 0.204, 0.216))
    c, sn = np.cos(a), np.sin(a)
    ry = np.where(c > 0, rf, rb)
    r = 1 / np.sqrt((sn / rx) ** 2 + (c / ry) ** 2)
    w = (a + np.pi) % (2 * np.pi) - np.pi
    r = r + 0.016 * np.exp(-((np.abs(w) - 0.62) / 0.30) ** 2) * s.step(1.16, 0.95, z) * s.step(0.50, 0.72, z)          # the thighs under it
    r = r - 0.014 * np.exp(-(w / 0.24) ** 2) * s.step(1.05, 0.85, z)                                # and the hollow between them
    return r


PLEATS = [(-172, 1.18, 0.034, 0.018, 4), (-150, 1.12, 0.026, 0.014, -3), (-131, 1.19, 0.036, 0.020, -6), (-108, 1.05, 0.026, 0.013, -4), (-90, 1.17, 0.032, 0.017, 3), (-66, 1.18, 0.030, 0.015, -5), (-46, 0.95, 0.034, 0.016, 5), (-28, 1.17, 0.024, 0.011, 6), (0, 1.18, 0.026, 0.014, 8), (18, 1.00, 0.030, 0.015, 6), (37, 1.18, 0.032, 0.017, 2), (58, 1.08, 0.028, 0.014, 5), (78, 1.19, 0.034, 0.018, -3),
          (100, 1.10, 0.028, 0.014, 5), (121, 1.18, 0.036, 0.020, 4), (143, 1.04, 0.028, 0.014, 6), (163, 1.19, 0.032, 0.017, 2)]
SA0, SA1 = -24.0, 372.0
SZ = np.array([1.232, 1.180, 1.110, 1.020, 0.920, 0.810, 0.700, 0.590, 0.490, 0.415, 0.378], F)


def skirt():
    n, m = len(SZ), 39
    rows = [(z, 0.0) for z in SZ] + [(SZ[-1], 1.0), (0.430, 1.0), (0.560, 1.0), (0.760, 2.0)]
    R = len(rows)
    i, j = np.meshgrid(np.arange(R), np.arange(m), indexing="ij")
    i, j = i.ravel(), j.ravel()
    z, lin = np.array([r[0] for r in rows], F)[i], np.array([r[1] for r in rows], F)[i]
    a = deg(SA0 + (SA1 - SA0) * np.maximum(j - 1, 0) / (m - 2)).astype(F)
    q = b.sheet(R, m).tolist()
    tuck = (j == 0) * 1.0                                                                          # the front edge is turned in, as thick as the cloth
    p = b.Piece("skirt", np.stack([a * 0, a * 0, z], 1), np.stack([np.sin(a), -np.cos(a), a * 0], 1), q, at=dict(a=a, z=z, lin=lin, tuck=tuck))
    p.seams = {(n * m + c, n * m + c + 1) for c in range(m - 1)} | {(r * m + 19, (r + 1) * m + 19) for r in range(n)}

    def put(p):
        a, z, lin = p.at["a"], p.at["z"], p.at["lin"]
        w = np.degrees(a)
        t = np.clip((1.24 - z) / 0.86, 0, 1)
        r = skirt_r(a, z)
        X = np.stack([a * 0.235, z], 1)
        L = []
        for g, z0, wd, hi, dr in PLEATS:
            for k in (0, 360):
                if SA0 - 25 < g + k < SA1 + 25:
                    q_ = lambda f_: float(deg(g + k + dr * f_) * 0.235)                             # noqa: E731,B023
                    L.append(((((q_(0), z0 + 0.10), (q_(0.35), z0 - 0.18), (q_(0.7), 0.62), (q_(1.0), 0.37), (q_(1.25), 0.12))), wd, hi))
        h = np.zeros(len(a), F)
        for pts, wd, hi in L:
            d, u = b.near(X, pts)
            g_ = s.step(0.02, 0.45, u)
            h = h + 1.75 * hi * cl.fold(d, wd * (0.42 + 0.56 * u)) * g_ * (0.55 + 0.55 * t)
        gather = cl.pipe(w / 9.5 + 0.6 * s.noise(np.stack([a * 5, z * 0, z * 0], 1), 1.0, 3)) * 0.0085 * s.step(0.98, 1.15, z)      # it is gathered under the sash
        h = h + gather + 0.004 * (s.noise(np.stack([np.sin(a) * 0.25, np.cos(a) * 0.25, z], 1), 9, 4) - 0.5)
        h = h + 0.0045 * b.ridge(z - 0.392, 0.012) * (lin < 0.5)
        over = s.step(20, -14, w) * (w < 90)                                                       # the upper end stands off, the under end lies beneath
        und = s.step(322, 336, w)
        r = r + h + 0.013 * over - 0.004 * und - 0.012 * np.clip(lin, 0, 1) - 0.036 * p.at["tuck"] * (lin < 0.5)
        far = np.clip(lin - 1, 0, 1)
        r = r * (1 - 0.994 * far ** 1.2)
        zz = z + (0.010 * np.sin(3 * a + 1.0) + 0.45 * h) * s.step(0.62, 0.38, z) * (1 - far) + 0.012 * over * s.step(0.60, 0.38, z)
        p.P = np.stack([r * np.sin(a), 0.006 - r * np.cos(a), zz], 1).astype(F)
        p.O = np.stack([a * 0, a * 0 + 0.006, z], 1).astype(F)
        p.D = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * np.where(lin > 0.5, 1, 1)[:, None]
        p.at["h"], p.at["w"] = h.astype(F), w.astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- the sash
def round_(P):
    """What the sash is wound on."""
    a = np.arctan2(P[:, 0], -(P[:, 1] - 0.006))
    r = np.hypot(P[:, 0], P[:, 1] - 0.006)
    return np.minimum(coat(P), (r - skirt_r(a, P[:, 2])) * 0.95).astype(F)


SASH = np.array([(1.176, -0.004), (1.174, 0.012), (1.186, 0.021), (1.212, 0.024), (1.240, 0.023), (1.268, 0.025), (1.296, 0.023), (1.322, 0.020), (1.336, 0.011), (1.334, -0.006)], F)
SASH_N = 22


def sash():
    n = SASH_N

    def f(i, j):
        a = 2 * np.pi * j / n
        z = np.interp(i, np.arange(len(SASH)), SASH[:, 0]) + 0.010 * np.cos(a) * -1 + 0.004 * np.sin(2 * a + 1)
        o = np.stack([a * 0, a * 0 + 0.006, z], 1).astype(F)
        return o, o + np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * 0.2
    p = cl.loft("sash", f, len(SASH), n, True)
    p.at["cj"], p.at["sj"] = np.cos(2 * np.pi * p.at["j"] / n), np.sin(2 * np.pi * p.at["j"] / n)
    p.seams = {(r * n + 11, (r + 1) * n + 11) for r in range(len(SASH) - 1)}

    def put(p):
        a = np.arctan2(p.at["sj"], p.at["cj"])
        j = (a / (2 * np.pi)) % 1.0 * n
        O, T = f(p.at["i"], j)
        d = s.unit(T - O)
        i = p.at["i"]
        # one height all round for the ground, so it is drawn tight and does not copy every fold under it
        r = b.reach(round_, O, d, 0.4)
        r0 = np.interp((a / (2 * np.pi)) % 1.0, np.arange(65) / 64, _ground())
        r = np.maximum(r * 0.25 + r0 * 0.75, r - 0.004)
        o = np.interp(i, np.arange(len(SASH)), SASH[:, 1])
        v = np.clip((i - 1) / 7, 0, 1)
        on = s.step(0.0, 0.12, v) * s.step(1.0, 0.88, v)
        wrap = v * 3.4 + 0.32 * np.sin(a + 0.5) + 0.22 * np.sin(2 * a + 2.0) + 0.3 * s.noise(np.stack([np.sin(a), np.cos(a), v * 2], 1), 1.5, 3)
        edge = np.mod(wrap, 1.0)
        h = 0.0065 * (1 - edge) ** 1.4 - 0.0020                                                    # each turn laps over the one below it
        h = h + 0.0022 * np.sin(wrap * 2 * np.pi * 3 + 2 * np.sin(a * 3))
        kn = np.exp(-((a - 0.30) / 0.20) ** 2)                                                     # drawn in to the knot
        h = h + 0.004 * kn * np.sin(v * 24)
        p.O, p.D = O, T - O
        p.P = (O + d * (r + o + h * on)[:, None]).astype(F)
        p.at["edge"] = edge.astype(F)
        return p
    return p, put


def _ground():
    if not hasattr(_ground, "r"):
        a = 2 * np.pi * np.arange(64) / 64
        d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
        R = np.max([b.reach(round_, np.tile(A(0, 0.006, z), (64, 1)), d, 0.4) for z in (1.20, 1.25, 1.30)], 0)
        for _ in range(3):
            R = (R + np.roll(R, 1) + np.roll(R, -1)) / 3
        _ground.r = np.append(R, R[0])
    return _ground.r


KNOT = A(0.062, -0.196, 1.252)


def strip(name, pts, ups, half, thick, **at):
    """A length of cloth, closed all round and at its end."""
    pts, ups, half = np.asarray(pts, F), s.unit(np.asarray(ups, F)), np.broadcast_to(np.asarray(half, F), (len(pts),))
    n = len(pts)
    t = s.unit(np.gradient(pts, axis=0))
    sd = s.unit(np.cross(t, ups))
    sec = [(-1, 0.0), (-0.90, 1.0), (0.0, 1.0), (0.90, 1.0), (1, 0.0), (0, -1.0)]
    m = len(sec)
    V = np.stack([pts + sd * (a * half)[:, None] + ups * (h * thick) for a, h in sec], 1).reshape(-1, 3)
    q = b.sheet(n, m, True).tolist()
    e = (n - 1) * m
    q += [[e + 0, e + 1, e + 2, e + 5], [e + 2, e + 3, e + 4, e + 5], [2, 1, 0, 5], [4, 3, 2, 5]]
    O = np.repeat(pts, m, 0)
    p = b.Piece(name, O, V - O, q, at=dict(al=np.repeat(np.linspace(0, 1, n), m), ac=np.tile([a for a, _ in sec], n), hh=np.tile([h for _, h in sec], n), **{k: np.full(n * m, v, F) for k, v in at.items()}))
    p.P = V.astype(F)
    p.seams = {(r * m, (r + 1) * m) for r in range(n - 1)} | {(r * m + 4, (r + 1) * m + 4) for r in range(n - 1)}
    p.seams |= {tuple(sorted((k + i, k + (i + 1) % m))) for k in (0, e) for i in range(m)}
    return cl.outward(p)


def tails():
    """The knot, and the sash's two ends hanging from it."""
    ps = []
    for x0, l, dx, tw, w in ((0.050, 0.330, -0.030, 0.10, 0.0285), (0.082, 0.250, 0.060, -0.14, 0.0270)):
        u = np.linspace(0, 1, 7)
        z = KNOT[2] - 0.012 - l * u
        x = x0 + dx * u ** 1.2 + 0.006 * np.sin(u * 6)
        a = np.arctan2(x, 0.19)
        r = skirt_r(a.astype(F), z.astype(F)) + 0.026 + 0.010 * u - 0.006 * np.sin(u * 5)
        P = np.stack([r * np.sin(a), 0.006 - r * np.cos(a), z], 1)
        N = np.stack([np.sin(a) + tw * np.sin(u * 4), -np.cos(a), a * 0 + 0.12], 1)
        ps.append(strip("tail", P, N, w * np.array((0.55, 0.80, 0.95, 1.0, 1.02, 1.05, 1.08)), 0.0055, kn=0))
    # the knot: a turn of cloth across, and a loop either side
    c = KNOT + A(0, -0.004, 0)
    for sg, l, dz in ((-1, 0.052, -0.012), (1, 0.048, 0.010)):
        u = np.linspace(0, 1, 5)
        P = np.stack([c[0] + sg * l * u, c[1] + 0.004 - 0.012 * np.sin(np.pi * u) + 0.020 * u ** 2, c[2] + dz * u], 1)
        ps.append(strip("tail", P, np.tile(A(0.25 * sg, -1, 0.1), (5, 1)), np.array((0.013, 0.022, 0.026, 0.021, 0.010)), 0.011, kn=1))
    u = np.linspace(-1, 1, 5)
    P = np.stack([c[0] + 0.004 * u, c[1] - 0.012 + 0.012 * u ** 2, c[2] + 0.026 * u], 1)
    ps.append(strip("tail", P, np.stack([u * 0, u * 0 - 1, u * 0.9], 1), np.array((0.012, 0.0165, 0.018, 0.0165, 0.012)), 0.012, kn=2))
    p = b.join(ps, "tail")
    p.at["one"] = np.concatenate([np.full(len(x.O), i, F) for i, x in enumerate(ps)])

    def put(p):
        ac, al = p.at["ac"], p.at["al"]
        on = (p.at["hh"] > 0.3)
        g = 0.0024 * np.cos(ac * 9 + 3 * al + p.at["one"] * 2) * (1 - 0.5 * al) * on
        p.P = (p.P + s.unit(A(0.1, -1, 0)) * g[:, None]).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- bare feet
X0 = 0.136
TOES = ((-0.053, -0.198, 0.0225, 0.082), (-0.013, -0.206, 0.0152, 0.080), (0.018, -0.200, 0.0142, 0.072), (0.047, -0.186, 0.0134, 0.062), (0.073, -0.166, 0.0128, 0.052))
TURN = s.rot((0, 0, 1), -7)


def toes_():
    out = []
    for x, y, r, l in TOES:
        a = A(x, y, r * 0.92 + 0.004)
        u = s.unit(A(x * 0.55 + (0.12 if x < -0.04 else 0.0), -1, 0))
        out.append((a, a + u * l * 0.52 + A(0, 0, r * 0.32), a + u * l + A(0, 0, -r * 0.10), u, r))
    return out


def sole_(P0):
    """Heel, arch, ball and toes, and the leg that stands on them. In his own place, not the foot's."""
    X = b.mirror(P0)
    q = (X - A(X0, 0.0, 0)) @ TURN.T
    d = s.ell(q, (0.000, 0.062, 0.042), (0.041, 0.047, 0.050))                                     # heel
    d = s.smin(d, s.cone(q, (0.000, 0.040, 0.120), (0.004, -0.120, 0.046), 0.040, 0.034), 0.035)    # instep
    d = s.smin(d, s.cone(q, (-0.020, 0.010, 0.080), (-0.034, -0.150, 0.036), 0.032, 0.028), 0.030)   # its inner side, high
    d = s.smin(d, s.cone(q, (0.022, 0.040, 0.034), (0.044, -0.128, 0.026), 0.030, 0.024), 0.030)     # the outer edge, on the ground
    d = s.smin(d, s.ell(q, (-0.036, -0.168, 0.031), (0.034, 0.042, 0.029)), 0.030)                  # ball
    d = s.smin(d, s.ell(q, (0.020, -0.160, 0.025), (0.046, 0.044, 0.023)), 0.030)
    d = s.smin(d, s.cone(q, (0.000, 0.066, 0.075), (0.000, 0.050, 0.230), 0.018, 0.020), 0.030)      # the cord above the heel
    for i, (a, e, g, u, r) in enumerate(toes_()):
        t, _ = s.tube(q, [a + A(0, 0.034, 0.006), a, e, g], [r * 1.02, r * 0.98, r * 0.92, r * 0.86], 12)
        t = s.smin(t, s.ell(q, g - A(0, 0, r * 0.12), (r * 1.02, r * 1.02, r * 0.88)), 0.008)
        d = s.smin(d, t, 0.004)
    leg = np.maximum(B.leg(P0), 0.120 - P0[:, 2])
    d = s.smin(d, leg, 0.075)
    return s.smax(d, 0.001 - q[:, 2], 0.010).astype(F)


def place(o, d):
    return (A(*o) @ TURN) + A(X0, 0, 0), A(*d) @ TURN


def foot():
    mid = np.array([(0.024, 0.205), (0.024, 0.160), (0.016, 0.118), (0.000, 0.084), (-0.030, 0.062), (-0.070, 0.046), (-0.115, 0.036), (-0.150, 0.030)], F)
    tilt = deg(np.array([0, 4, 22, 46, 68, 80, 87, 90], F))
    O, D, far, q, over_ = [], [], [], [], []

    def add(o, d, w=0.3, turned=True):
        o, d = place(o, d) if turned else (A(*o), A(*d))
        O.append(o), D.append(s.unit(d)), far.append(w)
        return len(O) - 1
    T = 5
    top = deg(np.linspace(-66, 66, 2 * T + 1))
    k = len(top)
    ang = np.concatenate([top, [np.pi / 2], np.pi - top[::-1], [-np.pi / 2]])
    m = len(ang)
    rows = []
    for (y, z), t in zip(mid, tilt):
        f = A(0, -np.cos(t), np.sin(t))
        w = 0.55 * s.step(-0.05, -0.14, np.array([y], F))[0]
        rows.append([add((w * 0.095 * np.sin(a), y + 0.02 * w * abs(np.sin(a)), z), np.cos(a) * f + np.sin(a) * A(1, 0, 0) * (1 + 0.0 * w)) for a in ang])
    for r in range(len(rows) - 1):
        for i in range(m):
            q.append([rows[r][i], rows[r][(i + 1) % m], rows[r + 1][(i + 1) % m], rows[r + 1][i]]), over_.append(i < k or i == m - 1)
    J = toes_()
    wt, wb, wm, ct, cb = [], [], [], [], []
    for i in range(T + 1):
        if 0 < i < T:
            o = (J[i - 1][0] + J[i][0]) / 2 + A(0, 0.010, 0)
            wt.append(add(o, (0, -0.55, 1), 0.07)), wb.append(add(o, (0, -0.9, -1), 0.07)), wm.append(add(o, (0, -1, 0), 0.045))
        else:
            a, e, _, u, r = J[0 if i == 0 else T - 1]
            sg = -1 if i == 0 else 1
            wt.append(add(a, (sg, 0, 1), 0.06)), wb.append(add(a, (sg, 0, -1), 0.06)), wm.append(add(a, (sg, 0, 0), 0.06))
    for a, e, _, u, r in J:
        ct.append(add(a, (0, 0, 1), 0.06)), cb.append(add(a, (0, 0, -1), 0.06))
    fr = []
    for i in range(T):
        fr += [wt[i], ct[i]]
    fr += [wt[T], wm[T]]
    for i in range(T - 1, -1, -1):
        fr += [wb[i + 1], cb[i]]
    fr += [wb[0], wm[0]]
    for i in range(m):
        q.append([rows[-1][i], rows[-1][(i + 1) % m], fr[(i + 1) % m], fr[i]]), over_.append(i < k or i == m - 1)
    R8 = deg(np.array([0, 45, 90, 135, 180, 225, 270, 315]))
    for t, (a, e, g, u, r) in enumerate(J):
        prev = [ct[t], wt[t + 1], wm[t + 1], wb[t + 1], cb[t], wb[t], wm[t], wt[t]]
        for o, tt in ((b.lerp(a, e, 0.85), u), (b.lerp(e, g, 0.70), s.unit(g - e))):
            sd = s.unit(np.cross(tt, A(0, 0, 1)))
            sd = sd * np.sign(sd[0])
            v = np.cross(sd, tt)
            v = v * np.sign(v[2])
            rg = [add(o, v * np.cos(c) + sd * np.sin(c), r * 1.18) for c in R8]
            q += [[prev[i], prev[(i + 1) % 8], rg[(i + 1) % 8], rg[i]] for i in range(8)]
            over_.extend([np.cos(c + 0.39) > 0 for c in R8])
            prev = rg
        rg = [add(g - tt * 0.004, tt * 1.2 + (v * np.cos(c) + sd * np.sin(c)) * 0.85, r * 1.7) for c in R8]
        q += [[prev[i], prev[(i + 1) % 8], rg[(i + 1) % 8], rg[i]] for i in range(8)]
        q += [[rg[0], rg[1], rg[2], rg[3]], [rg[0], rg[3], rg[4], rg[7]], [rg[4], rg[5], rg[6], rg[7]]]
        over_.extend([np.cos(c + 0.39) > 0 for c in R8] + [True, False, False])
    # up the leg: twenty-four round the ankle become twelve
    n1 = len(q)
    prev = rows[0]
    more = set()
    for r, z in enumerate((0.275, 0.360, 0.450, 0.540, 0.605, 0.645, 0.690, 0.770)):
        y = np.interp(z, (0.155, 0.45, 0.645, 0.95), (0.024, 0.018, -0.008, 0.0))
        row = [add((X0, y, z), (np.sin(c), -np.cos(c), 0), 0.2, False) for c in 2 * np.pi * np.arange(12) / 12]
        if r == 0:                                                                                 # which of the ring's points stand by which: by angle
            base_a = np.arange(12)
            pa = [np.arctan2(D[i][0], -D[i][1]) % (2 * np.pi) for i in prev]
            st = min(range(24), key=lambda i: min(pa[i], 2 * np.pi - pa[i]))
            pr = [prev[(st + i) % 24] for i in range(24)]
            for j in range(12):
                a0, a1, a2 = pr[2 * j], pr[2 * j + 1], pr[(2 * j + 2) % 24]
                q.append([a1, a0, row[j], row[j]]), q.append([a2, a1, row[j], row[(j + 1) % 12]])
            more.add((pr[12], row[6]))
        else:
            q += [[prev[(j + 1) % 12], prev[j], row[j], row[(j + 1) % 12]] for j in range(12)]
            more.add((prev[6], row[6]))
        prev = row
    over_ += [2] * (len(q) - n1)
    web = np.zeros(len(O), F)
    web[wt + wb + wm] = 1
    web[ct + cb + rows[-1]] = 0.5
    p = b.Piece("foot", O, D, q, at=dict(web=web))
    ov = np.array([int(x) for x in over_])
    p.seams = b.between(p.Q, ov == 0) | {tuple(sorted(e)) for e in more}
    far = np.array(far, F)
    b.cast(p, sole_, far)
    loose = np.zeros(len(O), bool)
    loose[wt + wb + wm + ct + cb + rows[-1]] = True
    b.settle(p, sole_, loose, 8, 0.0015)

    def put(p):
        p.P = b.press(p.P, sole_, 0.0020, 4, 0.02)
        b.settle(p, sole_, p.at["web"] > 0.2, 40, 0.0030)
        return p
    return p, put


def toenail(P):
    """How far a spot is from a toenail's middle, 1 at its border."""
    q = (b.mirror(P) - A(X0, 0, 0)) @ TURN.T
    out = np.full(len(P), 9.0, F)
    for a, e, g, u, r in toes_():
        c = g + A(0, 0, r * 0.80) + u * r * 0.18
        d = q - c
        out = np.minimum(out, ((np.abs(d @ u) / (r * 0.62)) ** 3 + (np.abs(d @ np.cross(u, A(0, 0, 1))) / (r * 0.60)) ** 3 + (np.abs(d[:, 2]) / (r * 0.6)) ** 3) ** (1 / 3))
    return out


# ---------------------------------------------------------------- the sword, where the clips' hands look for it
H0, H1 = A(0.1937, -0.3113, 1.1242), s.unit(A(0.1007, 0.9265, -0.3625))


def sword():
    line = s.curve(np.array([(0.196, -0.300, 1.120), (0.234, 0.060, 0.975), (0.272, 0.400, 0.812), (0.306, 0.650, 0.664)], F), 60)
    pick = lambda u: np.stack([np.interp(u, np.linspace(0, 1, 60), line[:, k]) for k in range(3)], 1)            # noqa: E731
    up = (0.98, -0.1, 0)
    ps, kind = [], []

    def put_(p, k):
        ps.append(p), kind.append(np.full(len(p.O), k, F))
    u = np.array([0.0, 0.10, 0.22, 0.36, 0.52, 0.68, 0.84, 0.955], F)
    put_(lathe("sheath", pick(u), 0.0255 - 0.0060 * u, 8, 0.60, up, (False, False)), 0)
    put_(lathe("sheath", pick(np.array([0.0, 0.004, 0.044, 0.050])), (0.0275, 0.0305, 0.0300, 0.0262), 8, 0.62, up, (True, False)), 1)               # the mouth's fitting
    put_(lathe("sheath", pick(np.array([0.930, 0.936, 0.985, 1.0])), (0.0195, 0.0235, 0.0215, 0.0120), 8, 0.62, up, (False, True)), 1)               # the end's
    put_(lathe("sheath", pick(np.array([0.316, 0.320, 0.344, 0.348])), (0.0245, 0.0275, 0.0272, 0.0243), 8, 0.62, up, (False, False)), 1)
    at = lambda x: H0 + H1 * F(x)                                                                 # noqa: E731
    g = np.array([(-0.012, 0.030), (-0.012, 0.044), (-0.0085, 0.0495), (0.0005, 0.0495), (0.004, 0.044), (0.004, 0.030)], F)
    put_(lathe("sheath", [at(x) for x in g[:, 0]], g[:, 1], 12, 1.0, up), 1)                       # the guard
    # the grip runs back from the guard: seen from its own end
    x = np.linspace(-0.012, -0.262, 6)
    put_(lathe("sheath", [at(v) for v in x], (0.0205, 0.0200, 0.0185, 0.0185, 0.0195, 0.0205), 8, 0.80, up, (False, False)), 2)
    put_(lathe("sheath", [at(v) for v in (-0.256, -0.260, -0.282, -0.292)], (0.0215, 0.0245, 0.0240, 0.0160), 8, 0.85, up, (False, True)), 1)
    p = b.join(ps, "sword")
    p.at["kd"] = np.concatenate(kind)

    def put(p):
        q = p.P - H0
        x = q @ H1
        M = s.frame(H1, up)
        al = np.arctan2(q @ M[2], q @ M[1])
        n_ = s.unit(p.D)
        grip = (p.at["kd"] > 1.5)
        dia = np.abs(np.sin(x * 58 + al)) * np.abs(np.sin(x * 58 - al))
        p.at["dia"], p.at["x"] = dia.astype(F), x.astype(F)
        p.P = (p.P - n_ * (0.0020 * s.step(0.30, 0.12, dia) * grip)[:, None]).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- hair: drawn up tight to the knot
TIE = A(0, 0.128, 0.515)
C0 = A(0, 0.03, 0.10)


def drawn_up(az, z0, off, hs, n=6, sway=0.0):
    """A line from the hairline to where the knot is tied."""
    f = HEAD.bone
    P0, _ = hr.over(f, [az], [z0], [0.0])
    d0, d1 = s.unit(P0[0] - C0), s.unit(TIE + A(*off) - C0)
    w = np.arccos(np.clip(d0 @ d1, -1, 1))
    u = np.linspace(0, 1, n)
    d = (np.sin((1 - u) * w)[:, None] * d0 + np.sin(u * w)[:, None] * d1) / np.sin(w)
    sd = s.unit(np.cross(d1, d0))
    d = s.unit(d + sd * (sway * np.sin(np.pi * u))[:, None]).astype(F)
    o = np.tile(C0, (n, 1))
    P = o + d * b.reach(f, o, d, 0.9)[:, None]
    N = s.unit(s.grad(f, P, 0.01))
    return (P + N * np.interp(u, np.linspace(0, 1, len(hs)), hs)[:, None]).astype(F), N


def mane():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(23)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    line = lambda az: float(np.interp(abs(az), *HZ))                                              # noqa: E731
    # broad ones first, all the way round, no two alike; the ends go under the tie
    az = [4, 27, 47, 64, 84, 104, 122, 143, 164, -176, -157, -133, -113, -96, -74, -55, -38, -17]
    wd = [0.066, 0.078, 0.058, 0.066, 0.050, 0.060, 0.076, 0.082, 0.070, 0.080, 0.064, 0.088, 0.060, 0.056, 0.056, 0.068, 0.060, 0.074]
    for i, (a, w) in enumerate(zip(az, wd)):
        z0 = line(a) + (0.026 if abs(a) < 60 else 0.010) + (0.060 if 72 < abs(a) < 90 else 0)
        r = deg(a)
        off = (0.055 * np.sin(r), -0.055 * np.cos(r), 0)
        P, N = drawn_up(a, z0, off, np.array((-0.005, 0.016, 0.024, 0.026, 0.030)) * (1 + 0.25 * (i % 3 == 1)), 6, 0.06 * (-1) ** i + j(0.03))
        L.add(P, N, w * 1.02, 0.024, 5, tone=-0.06 + 0.05 * (i % 3), root=0.86, point=0.30)
    for a, w, sw, dz in ((15, 0.030, 0.12, 0.0), (-28, 0.034, -0.14, 0.0), (74, 0.030, -0.12, 0.05), (-66, 0.028, 0.10, 0.03), (133, 0.038, 0.20, 0.02), (-145, 0.034, -0.22, 0.04), (176, 0.032, 0.16, 0.05), (112, 0.026, -0.16, 0.05), (-104, 0.030, 0.18, 0.06), (154, 0.024, -0.2, 0.09)):      # thinner ones laid across them
        P, N = drawn_up(a, line(a) + 0.024 + dz, (0.05 * np.sin(deg(a)), -0.05 * np.cos(deg(a)), 0), (0.010, 0.040, 0.044, 0.042, 0.036), 6, sw)
        L.add(P, N, w, 0.017, 5, tone=0.14, root=0.35, point=0.25)
    # wisps that got away: before the ears and at the nape
    f = HEAD.bone
    for a, z0, l, w in ((75, 0.030, 0.150, 0.019), (-76, 0.030, 0.130, 0.018), (164, -0.150, 0.150, 0.022), (-152, -0.130, 0.140, 0.020), (178, -0.170, 0.110, 0.018)):
        P, N = hr.over(f, np.array([a, a * 1.01, a * 1.0, a * 0.985]), (z0, z0 - l * 0.35, z0 - l * 0.7, z0 - l), (0.004, 0.013, 0.014, 0.010))
        L.add(P, N, w, 0.009, 4, tone=0.0, root=0.8)
    # the knot: turns of hair wound over one another
    c = TIE + A(0, 0.012, 0.098)
    for k, (t0, turn, rz0, rz1, r, w) in enumerate(((0.3, 1.05, -0.050, 0.010, 0.112, 0.052), (2.3, 1.05, -0.045, 0.030, 0.116, 0.050), (4.4, 1.0, -0.040, 0.040, 0.112, 0.050), (1.2, 0.95, 0.020, 0.080, 0.088, 0.046), (3.6, 0.90, 0.030, 0.092, 0.080, 0.044), (5.4, 0.7, 0.066, 0.104, 0.046, 0.040))):
        u = np.linspace(0, 1, 7)
        t = t0 + turn * u * 2.6
        z = rz0 + (rz1 - rz0) * u
        rr = r * np.sqrt(np.clip(1 - (z / 0.118) ** 2, 0.05, 1)) + 0.010
        P = c + np.stack([rr * np.cos(t), rr * np.sin(t), z], 1)
        N = s.unit((P - c) * A(1, 1, 1.1))
        L.add(P, N, w, 0.034, 6, tone=0.02 + 0.05 * (k % 3), root=0.35, point=0.20)
    for dx, l, w in ((0.012, 0.100, 0.026), (-0.022, 0.070, 0.020)):                               # its loose end
        P = np.array([c + A(dx, 0.030, 0.085), c + A(dx * 1.4, 0.075, 0.120), c + A(dx * 2.2, 0.075 + l * 0.6, 0.110), c + A(dx * 3.2, 0.075 + l, 0.070)], F)
        L.add(P, np.array([(0, 0.2, 1), (0, 0.3, 1), (0, 0.7, 0.7), (0, 1, 0.3)], F), w, 0.018, 4, tone=0.12)
    return L


def beard():
    L = hr.Locks("beard")
    f = HEAD.bone
    y = float(hd.front(f, [(0, -0.43)])[0])
    for x, w, lo, dy, tn in ((-0.046, 0.034, -0.535, 0.016, 0.0), (0.048, 0.034, -0.540, 0.016, 0.0), (0.002, 0.040, -0.585, 0.0, 0.08), (-0.024, 0.022, -0.566, -0.008, 0.14), (0.027, 0.021, -0.556, -0.008, 0.12)):
        P = np.array([(x, y + dy + 0.014, -0.412), (x * 1.05, y + dy - 0.012, -0.462), (x * 0.85, y + dy - 0.012, -0.518), (x * 0.45, y + 0.012, lo)], F)
        L.add(P, s.unit(np.stack([P[:, 0] * 2, P[:, 0] * 0 - 1, P[:, 0] * 0 - 0.1], 1)), w, 0.018, 4, tone=tn)
    return L


BROWS = ((0.046, 0.118, 0.082, 0.108, 0.0120, 0.0085), (0.082, 0.162, 0.096, 0.122, 0.0125, 0.0085), (0.126, 0.206, 0.112, 0.112, 0.0105, 0.0075), (0.160, 0.232, 0.115, 0.086, 0.0080, 0.0060))


def knot():
    """What the turns are wound on, and the navy tie."""
    c = TIE + A(0, 0.012, 0.098)
    z = np.array([-0.085, -0.055, 0.0, 0.055, 0.092], F)
    r = 0.100 * np.sqrt(np.clip(1 - (z / 0.112) ** 2, 0.05, 1))
    core = lathe("knot", [c + A(0, 0, k) for k in z], r, 8, 1.0, (0, 1, 0), (False, True))
    a = 2 * np.pi * np.arange(14) / 14
    tie = b.ringed([TIE + A(0.078 * np.cos(t), 0.082 * np.sin(t), 0.018 + 0.012 * np.sin(t)) for t in a], 6, 0.026)
    core.at = dict(kd=np.zeros(len(core.O), F), a=core.at["u"], side=core.at["side"])
    tie.at = dict(kd=np.ones(len(tie.O), F), a=np.arctan2(tie.at["sn"], tie.at["cs"]), side=tie.at["side"])
    p = b.join([core, tie], "knot")

    def put(p):
        t = np.arctan2(p.P[:, 1] - TIE[1], p.P[:, 0])
        p.P = p.P + s.unit(p.D) * (0.003 * np.sin(p.P[:, 2] * 260 + 2 * np.sin(t * 2)) * p.at["kd"])[:, None]
        p.L = p.P.copy()
        return ME.moved(p)
    return p, put


ARM_TO = 0.545
PARTS = dict(
    head=(ME.head, "whole", 3, dict(dense=3.0, full=True)), ear=(ME.ear, "mirror", 2, dict(dense=1.7)), lid=(ME.lid, "mirror", 2, dict(dense=2.6)), eye=(ME.eye, "mirror", 2, dict(dense=3.0)), teeth=(ME.teeth, "one", 2, dict(dense=1.2)),
    hand=(lambda: ME.hand(ARM_TO, 3), "mirror", 3, dict(dense=2.2)), robe=(robe, "one", 3, dict(dense=0.92, calm=8)), collar=(collar, "one", 2, dict(dense=1.2)), skirt=(skirt, "one", 2, dict(dense=0.92, calm=3)),
    sash=(sash, "one", 3, dict(dense=1.0, calm=4)), tail=(tails, "one", 2, dict(dense=1.2)), foot=(foot, "mirror", 3, dict(dense=1.15)), sword=(sword, "one", 2, dict(dense=1.1)), knot=(knot, "one", 2, dict(dense=0.7)),
    hair=(ME.tufts(mane), "one", 2, dict(dense=1.6, strips=5, strip=(0.075, 0.26), group="soft")), beard=(ME.tufts(beard), "one", 2, dict(dense=1.6, strips=3, strip=(0.036, 0.09), group="soft")), brow=(ME.tufts(lambda: ME.brows(BROWS)), "one", 2, dict(dense=1.8, strips=1, strip=(0.034, 0.10), group="soft")),
)


# ---------------------------------------------------------------- paint
def cotton(k, seed=2, f=7, h=None, e=0.010):
    c = k.three(ROBE, f, 0.07, 0.10, 0.50, 0.70, 0.62, seed, 0.24)
    if h is not None:                                                                             # the big folds' own shadow and light
        c = pt.over(c, "#a8650c", 0.62 * s.step(-0.05 * e, -0.75 * e, h))
        c = pt.over(c, ROBE[2], 0.34 * s.step(0.45 * e, 1.6 * e, h))
    c = pt.over(c, "#bd7410", 0.55 * np.clip(k.dent * 1.3, 0, 1))                                  # a fold's shadow is warmer, not greyer
    return pt.over(c, ROBE[2], 0.36 * np.clip(k.edge - 0.10, 0, 1))


def navy(k, seed=4, f=9):
    c = k.three(NAVY, f, 0.09, 0.12, 0.55, 0.62, 0.55, seed, 0.20)
    return pt.over(c, NAVY[2], 0.22 * np.clip(k.edge - 0.1, 0, 1))


def trim(c, k, e, w, along, n, on=1.0):
    """A navy border w wide along an edge (e: how far from it), and a line of pale stitches beside it."""
    c = pt.mix(c, navy(k), s.step(w + 0.0018, w - 0.0018, e) * on)
    return pt.over(c, "#fbe9b4", 0.85 * pt.line(e - w - 0.0085, 0.0022) * pt.dashes(along, n) * on)


def paint(name, P, N, at):
    n = len(P)
    if name == "eye":
        return ME.paint_eye(P, at)
    k = pt.Look(P, N, at)
    metal = np.zeros(n, F)
    if name in ("head", "ear", "lid", "hand"):
        c, rough = ME.paint_skin(name, k, at)
        if name == "hand":
            c, rough = ME.palm(k, c, rough, at)
            c = pt.over(c, SKIN[2], 0.18 * k.spot((-0.90, 0, 0), (0.9, 9, 9)) * np.clip(N[:, 2], 0, 1))
        return c, rough, metal, k.grain(170, 0.030)
    if name == "teeth":
        return ME.paint_teeth(k, at)
    if name in ("hair", "beard", "brow"):
        return ME.paint_hair(name, at, k, {"hair": (-0.14, -0.05, 0.02, 0.09, 0.16), "beard": (-0.08, 0.0, 0.08), "brow": (-0.12,)}[name])
    if name == "robe":
        c = cotton(k, 2, 7, at["h"], 0.0085)
        ax, lin = np.abs(P[:, 0]), at["lin"]
        c = trim(c, k, 0.785 - ax, 0.030, at["tt"], 34, (ax > 0.5) * (lin < 0.5))
        c = pt.glaze(c, "#b57a1c", 0.42 * pt.line(ax - np.interp(P[:, 2], (1.63, 1.85), (0.196, 0.216)), 0.0030) * s.step(1.70, 1.76, P[:, 2]) * (at["sl"] < 0.6))        # where the sleeve is sewn in
        ins = s.step(0.42, 0.8, lin)
        c = pt.mix(c, pt.mix(navy(k, 6), pt.hexa(NAVY[0]), F(0.35)), ins)
        return c, 0.86 + 0.05 * pt.wander(P, 40, 3), metal, k.grain(300, 0.11)
    if name == "skirt":
        c = cotton(k, 5, 7, at["h"], 0.0140)
        lin, w, z = at["lin"], at["w"], at["z"]
        c = trim(c, k, z - 0.372, 0.034, w / 360, 78, lin < 0.9)
        c = trim(c, k, (w - SA0) * 0.0042, 0.024, z, 26, (w < 60) * (lin < 0.9) * (z > 0.40))
        c = pt.over(c, "#8a6a34", 0.22 * s.step(0.50, 0.38, z) * s.step(0.35, 0.7, s.noise(P, 13, 5)) * (lin < 0.4))                              # the road's dust
        ins = s.step(0.80, 0.99, lin)
        c = pt.mix(c, pt.mix(cotton(k, 5), pt.hexa(ROBE[0]) * 0.55, F(0.72)), ins)
        return c, 0.88 + 0.05 * pt.wander(P, 40, 3), metal, k.grain(300, 0.11)
    if name == "collar":
        c = navy(k, 7)
        c = pt.over(c, NAVY[0], 0.75 * s.step(-1.03, -1.20, at["ac"]))
        c = pt.over(c, "#fbe9b4", 0.80 * pt.line(np.abs(at["ac"]) - 0.66, 0.07) * pt.dashes(at["al"], 1.35) * (at["h"] > 0.7))
        return c, 0.80 + 0.05 * pt.wander(P, 40, 3), metal, k.grain(280, 0.09)
    if name in ("sash", "tail"):
        c = navy(k, 9, 11)
        if name == "sash":
            c = pt.over(c, NAVY[0], 0.55 * s.step(0.82, 0.98, at["edge"]))
            c = pt.over(c, NAVY[2], 0.30 * s.step(0.14, 0.03, at["edge"]))
        else:
            u = at["al"]
            on = (at["kn"] < 0.5) * 1.0
            c = pt.over(c, "#e6b545", 0.9 * (pt.line(u - 0.885, 0.013) + pt.line(u - 0.935, 0.008)) * on)
        return c, 0.72 + 0.06 * pt.wander(P, 40, 3), metal, k.grain(260, 0.09)
    if name == "foot":
        c = pt.skin(k, SKIN, WARM, deep=0.5)
        z = P[:, 2]
        c = pt.over(c, "#c79476", 0.55 * s.step(-0.30, -0.80, N[:, 2]) * s.step(0.05, 0.01, z))
        c = pt.over(c, WARM, 0.16 * s.step(0.09, 0.02, z))
        c = pt.over(c, "#94765a", 0.26 * s.step(0.10, 0.01, z) * s.step(0.35, 0.7, s.noise(P, 18, 2)))                                             # dust
        e = toenail(P)
        c = pt.glaze(c, "#7a4a38", 0.5 * b.ridge(e - 1.06, 0.10) * (N[:, 2] > -0.1))
        nl = s.step(1.03, 0.95, e) * (N[:, 2] > 0.0)
        c = pt.mix(c, np.zeros((n, 3), F) + pt.hexa("#c39a82"), nl)
        return c, 0.60 - 0.20 * nl + 0.05 * pt.wander(P, 30, 2), metal, k.grain(170, 0.03)
    if name == "sword":
        kd = np.round(at["kd"]).astype(int)
        lac = k.three(LACQ, 9, 0.08, 0.16, 0.7, 0.5, 0.5, 3)
        lac = pt.over(lac, LACQ[2], 0.35 * k.edge)
        br = k.three(BRASS, 20, 0.10, 0.18, 0.7, 0.8, 0.8, 3)
        gr = k.three(CORD, 20, 0.10, 0.14, 0.5, 0.6, 0.5, 5)
        gr = pt.over(gr, "#efe2c4", 0.9 * s.step(0.24, 0.12, at["dia"]))                             # the pale skin under the cord shows in diamonds
        c = np.where((kd == 1)[:, None], br, np.where((kd == 2)[:, None], gr, lac))
        return c, np.choose(np.clip(kd, 0, 2), (np.full(n, 0.26), 0.32 + 0.14 * k.dent, np.full(n, 0.72))), np.where(kd == 1, 0.85, 0).astype(F), None
    if name == "knot":
        c = np.where((at["kd"] > 0.5)[:, None], navy(k, 12, 30), np.zeros((n, 3), F) + pt.hexa(HAIR[0]) * 1.3)
        return c, np.full(n, 0.66), metal, None
    raise KeyError(name)


# ---------------------------------------------------------------- weights
def skirt_w(P, a=None):
    """The thighs lift it, the shins carry its lower half along a little; between the legs it is shared, so it never tears."""
    x, z = P[:, 0], P[:, 2]
    g = 0.90 * s.step(1.13, 0.86, z)
    lo = s.step(0.74, 0.44, z) * (0.24 + 0.62 * s.step(-0.12, 0.14, P[:, 1]))                       # behind, the calf takes it along; in front it hangs from the knee
    l = s.step(-0.150, 0.150, x)
    out = {"hips": 1 - g}
    for q, k in (("l", l), ("r", 1 - l)):
        out["upperleg." + q], out["lowerleg." + q] = g * (1 - lo) * k, g * lo * k
    return out


def weights(name, P, p):
    one = np.ones(len(P), F)
    w = ME.weights(name, P, p)
    if w is not None:
        return w
    if name == "robe":
        return ME.torso(P, 0.026)                                                                  # the raised arm wrings its sleeve: kept to one short stretch at the elbow
    if name == "collar":
        return ME.torso(P * A(0.62, 1, 1))
    if name == "sash":
        a = 0.55 * s.step(1.20, 1.33, P[:, 2])
        return {"hips": 1 - a, "spine": a}
    if name == "tail":
        g = 0.75 * s.step(1.16, 0.92, P[:, 2])
        return {"hips": 1 - g, "upperleg.l": g * 0.72, "upperleg.r": g * 0.28}
    if name == "skirt":
        return skirt_w(P)
    if name == "foot":
        return ME.legs(P)
    if name == "sword":
        return {"hips": one}
    if name in ("ear", "brow", "hair", "knot"):
        return {"head": one}
    if name == "beard":
        j = ME.jaw((P - AT) / F(H))
        return {"jaw": j, "head": 1 - j}
    raise KeyError(name)


density, cut = ME.density, ME.cut


def spread(name, p):
    return hd.opened(p)


FILE, NAME = "party__monk.glb", "monk"
REST = dict(l=dict(f=(58, 70, 40), more=(0, 2, 4, 6), close=0.7, t=(10, 18, 22), across=30), r=dict(f=(20, 28, 18), more=(0, 4, 8, 12), close=0.45, t=(6, 9, 10), across=8))
