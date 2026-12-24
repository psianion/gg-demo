"""The warlock. A tiefling woman, red skinned, amber eyes, ram's horns and long dark wine hair that falls over her shoulders: a
black boned bodice laced in red over a red panel, long gloves cut off at the fingers, hose, tall strapped boots, the skirts
of a coat behind her with a red lining, her tail, and the staff with the glowing stone in her right hand.

What she is made to do on the page: run in with the staff, skid to a stop, stand leaning on it a little, look up, cheer, be
dismayed. Shoulders and upper arms are bare, so the shoulder has to round over by itself.

Measures (rig units; the figure is 2.42 tall without the horns, 5.4 heads of 0.442): chin 1.990, shoulder 1.815, elbow 0.576
out, wrist 0.896 out, crotch 1.035, knee 0.645, ankle 0.155; shoulders 0.52 wide, waist 0.24, hips 0.36; hand 0.32 (0.73 of
a head), foot 0.38. Worn from the skin out: panel (cloth, 0.005) / bodice (leather, 0.011) / hose (0.009) / boots and gloves
(leather, 0.006 to 0.018) / belt / coat.
By choice: the ears are a tiefling's, drawn out to a point; the eyes' whites are warm.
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
import warlock_boots_v4 as wb
from gear_v4 import around, frame_, hoop, slab
from monk_person_v4 import BONES, lathe  # noqa: F401
from sdf_v3 import A, F

deg = np.radians
H, AT = 0.442, A(0, 0.002, 2.203)
IRIS = 30.0


class Lady(mp.Body):
    def trunk(self, P0, neck=True):
        P = b.mirror(P0)
        e = lambda c, r: s.ell(P, c, r)                                                            # noqa: E731
        d = e((0, 0.006, 1.655), (0.166, 0.124, 0.205))                                        # ribs
        d = s.smin(d, e((0.076, -0.082, 1.628), (0.073, 0.066, 0.070)), 0.040)                    # bust
        d = s.smin(d, e((0.040, -0.052, 1.735), (0.110, 0.060, 0.085)), 0.060)                    # the slope above it
        d = s.smin(d, e((0.080, 0.070, 1.735), (0.080, 0.058, 0.100)), 0.060)                     # shoulder blade
        d = s.smin(d, e((0, 0.002, 1.400), (0.126, 0.100, 0.175)), 0.110)                         # waist
        d = s.smin(d, e((0, 0.010, 1.125), (0.184, 0.132, 0.150)), 0.110)                         # pelvis
        d = s.smin(d, e((0.086, 0.080, 1.085), (0.096, 0.088, 0.102)), 0.060)                     # seat
        d = s.smin(d, s.cone(P, (0.040, 0.036, 1.885), (0.188, 0.010, 1.832), 0.042, 0.033), 0.060)       # neck to shoulder
        d = s.smin(d, s.cone(P, (0.030, -0.070, 1.842), (0.190, -0.030, 1.848), 0.0100, 0.0125), 0.048)    # collarbone
        d = s.smin(d, e((0.218, 0.002, 1.807), (0.064, 0.064, 0.066)), 0.055)                     # shoulder cap
        d = d + 0.008 * np.exp(-(P[:, 0] / 0.020) ** 2) * s.step(0.02, 0.10, P[:, 1]) * s.step(1.20, 1.35, P[:, 2])
        return s.smin(d, s.cone(P, (0, 0.040, 1.820), (0, 0.036, 2.000), 0.076, 0.070), 0.045) if neck else d


B = Lady(0.235, 0.576, 0.896, 0.139, limb=0.84)
toH = lambda P: (np.asarray(P, F) - AT) / F(H)                                                    # noqa: E731


class Skull(hd.Head):
    """The head is cast without the shoulders, or a line that leaves the jaw steeply would end on them; the neck's last rings
    are laid on both."""
    alone = False

    def bone(self, P0):
        """Under the ear and the corner of the jaw the big neck muscle fills the hollow."""
        P = b.mirror(P0)
        d = s.smin(hd.Head.bone(self, P0), s.cone(P, (0.078, 0.060, -0.170), (0.052, 0.066, -0.560), 0.146, 0.098), 0.060)
        return s.smin(d, s.ell(P, (0.190, -0.055, -0.170), (0.060, 0.130, 0.105)), 0.080)              # and flesh the cheek before the ear

    def nose(self, P0):
        n, crease = hd.Head.nose(self, P0)
        return n, crease * F(0.45)

    def net(self):
        """The net's last rows on the face run along the edge of her jaw, column by column, wherever it is."""
        Skull.alone = True
        p = hd.Head.net(self)
        C, zs = hd.C, np.arange(-0.330, -0.53, -0.003, dtype=F)
        x20 = np.array(hd.FACE[20], F)
        edge = []
        for x in x20:
            y = hd.front(self.form, np.stack([np.full(len(zs), x), zs], 1))
            k = np.flatnonzero(y[4:] - y[:-4] > 0.055)                                                # the front falls away to the neck
            edge.append(zs[k[0] + 1] if len(k) else -0.40)
        edge = np.array(edge, F)
        edge[1:-1] = (edge[:-2] + 2 * edge[1:-1] + edge[2:]) / 4
        T18 = p.O[18 * C:18 * C + 8] + s.unit(p.D[18 * C:18 * C + 8]) * b.reach(self.form, p.O[18 * C:18 * C + 8], p.D[18 * C:18 * C + 8], 0.95)[:, None]
        for r, f, up in ((20, 1.0, 0.017), (19, 0.56, 0.010)):
            z = b.lerp(T18[:, 2], edge, f) + F(up)
            xx = b.lerp(T18[:, 0], x20, f)
            T = np.stack([xx, hd.front(self.form, np.stack([xx, z], 1)), z], 1)
            p.D[r * C:r * C + 8] = (T - p.O[r * C:r * C + 8]).astype(F)
        for r in (19, 20):                                                                         # and from there back to the ear without a step
            a = r * C + 7
            z0, z1 = p.D[a, 2], p.D[a + 4, 2]
            for q in (1, 2, 3):
                p.D[a + q, 2] = b.lerp(z0, z1, q / 4)
        Skull.alone = False
        return p

    def place(self, p):
        O, D = p.O.copy(), p.D.copy()
        w = s.step(-0.645, -0.725, O[:, 2])
        Skull.alone = True
        hd.Head.place(self, p)
        Skull.alone = False
        on = w > 0
        d = s.unit(D[on])
        Q = O[on] + d * b.reach(self.form, O[on], d, 0.45)[:, None]
        p.P[on] = b.lerp(p.P[on], Q, w[on][:, None]).astype(F)
        on = O[:, 2] < -0.34
        p.P[on] = b.press(p.P[on], self.form, 0.004, 8, 0.04)
        return p


def body(P):
    """The trunk and the arms, in the head's measure: what the neck stands on."""
    if Skull.alone:
        return np.full(len(P), 9.0, F)
    Q = P * F(H) + AT
    return (s.smin(B.trunk(Q, False), B.arm(Q), 0.045) / F(H)).astype(F)


def necks():
    """Rings down the neck to where it meets the shoulders; the last one is shared with the skin of the shoulders."""
    a = deg(hd.ROUND)
    out = []
    for i, (zf, zs, zb, w) in enumerate(((-0.490, -0.500, -0.605, 0.25), (-0.535, -0.525, -0.628, 0.62), (-0.592, -0.552, -0.650, 0.90))):
        z = np.interp(hd.ROUND, (0, 45, 90, 135, 180), (zf, b.lerp(zf, zs, 0.6), zs, b.lerp(zb, zs, 0.5), zb)).astype(F)
        o = np.stack([a * 0, a * 0 + 0.082, z], 1).astype(F)
        p = o + np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * 0.22
        if i == 0:
            fr = np.exp(-(a / 0.75) ** 2)[:, None]
            p = p * (1 - fr) + np.stack([0.17 * np.sin(a), -0.205 + a * 0, z * 0 - 0.470], 1) * fr
        out.append((b.lerp(np.tile(hd.O_HEAD, (len(a), 1)), o, w).astype(F), p.astype(F)))
    for zf, xs, zs, zb in ((1.902, 0.084, 1.950, 1.892), (1.872, 0.112, 1.941, 1.858)):
        x, y = xs * np.sin(a), 0.02 - 0.13 * np.cos(a)
        z = np.interp(hd.ROUND, (0, 30, 60, 85, 110, 145, 180), (zf, b.lerp(zf, zs, 0.18), b.lerp(zf, zs, 0.72), zs, b.lerp(zb, zs, 0.72), b.lerp(zb, zs, 0.18), zb))
        out.append((toH(np.stack([x * 0.35, y * 0 + 0.026, z * 0.35 + 0.65 * 1.835], 1)), toH(np.stack([x, y, z], 1))))
    return out


HEAD = Skull(
    under=body, skull=((0, 0.050, 0.165), (0.304, 0.420, 0.335)), forehead=((0, -0.122, 0.168), (0.250, 0.290, 0.232)), maxilla=((0, -0.140, -0.115), (0.232, 0.232, 0.245)), nape=((0, 0.21, -0.02), (0.222, 0.205, 0.200)),
    glabella=(-0.358, 0.055), brow=((0.055, -0.360, 0.072), (0.125, -0.342, 0.096), (0.200, -0.284, 0.092), (0.248, -0.200, 0.054)), brow_r=(0.020, 0.024, 0.023, 0.020),
    malar=((0.146, -0.272, -0.100), (0.198, -0.216, -0.084), (0.244, -0.105, -0.062), (0.268, 0.010, -0.050)), malar_r=(0.048, 0.046, 0.032, 0.022),
    jaw=((0.206, 0.045, -0.145), (0.184, 0.004, -0.272), (0.118, -0.166, -0.384), (0.040, -0.268, -0.430)), jaw_r=(0.030, 0.031, 0.031, 0.034), mandible=((0, -0.078, -0.240), (0.200, 0.240, 0.190)),
    chin=((0, -0.292, -0.422), (0.050, 0.046, 0.046)), muzzle=((0, -0.246, -0.264), (0.120, 0.134, 0.112)), socket=((0.140, -0.422, 0.004), (0.092, 0.080, 0.056)), mastoid=((0.186, 0.085, -0.120), (0.078, 0.100, 0.120)),
    ridge=((0.040, -0.358), (0.005, -0.366), (-0.050, -0.396), (-0.100, -0.430), (-0.140, -0.450), (-0.160, -0.444), (-0.178, -0.416)), nose_w=((0.040, 0.016, 0.064), (0.000, 0.0125, 0.050), (-0.050, 0.0150, 0.050), (-0.100, 0.0175, 0.055), (-0.140, 0.0220, 0.055), (-0.178, 0.017, 0.045)), nose_top=0.042, nose_z=-0.172,
    tip=((0, -0.438, -0.138), (0.0275, 0.028, 0.026)), wing=((0.0400, -0.392, -0.148), (0.0192, 0.038, 0.024)), hole=((0.0200, -0.422, -0.172), (0.0095, 0.024, 0.0135)),
    eye=(0.126, -0.312, 0.0), r=0.0675, wide=60, up=19, low=26.2, tilt=8.0, turn=7.0, fold=7.0,
    mouth=dict(w=0.106, z=-0.262, smile=0.021, bow=0.011, up=0.032, low=0.039, fat_up=0.0135, fat_low=0.0165),
    neck=((0, 0.072, -0.20), (0, 0.085, -0.88)), neck_r=(0.152, 0.158), sterno=0.026, adam=0, fold_deep=0.0035, cheek_fat=0.055, ear=(0.262, 0.052, -0.066), neck_net=necks())

HANDS = hv.make(long=(0.92, 1.02, 0.94, 0.72), meat=0.88, bone=0.45, arm=(0.62, 0.200), fat=((0.118, 0.104, 0.090, 0.071), (0.121, 0.107, 0.093, 0.073), (0.115, 0.101, 0.088, 0.069), (0.100, 0.088, 0.076, 0.060)), tfat=(0.170, 0.140, 0.122, 0.090))
WRIST, HAND = A(0.937, 0.0, 1.815), 0.148

SKIN, WARM = ("#7e2022", "#c6473d", "#ee8a72"), "#dd4c42"
HAIR = ("#1a070d", "#4c1626", "#a33d52")
BLACK, COAT, RED = ("#0f0c13", "#332c3c", "#776b86"), ("#0f0c13", "#2b2532", "#665b72"), ("#4e0f14", "#ac282d", "#ea6456")
BRASS, HORN, STAFF, LACE = ("#5a370f", "#c08c34", "#ffe7a2"), ("#2a0f12", "#713230", "#cc8f76"), ("#171017", "#42364a", "#8a7694"), ("#5a1418", "#d2453e", "#ff9a84")

HZ = (0, 12, 28, 44, 56, 66, 78, 90, 104, 130, 180), (0.258, 0.268, 0.268, 0.225, 0.130, 0.050, 0.010, 0.030, -0.030, -0.160, -0.230)


def grown(L):
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    w = 0.008 * (s.noise(L, 30, 3) - 0.5) + 0.010 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    return s.step(-0.008, 0.012, L[:, 2] - np.interp(az, *HZ) + w).astype(F), np.zeros(len(L), F)


ME = mp.Person(HEAD, H, AT, HANDS, WRIST, HAND, B, SKIN, WARM, ("#8e1f2a", "#d8625c", "#4c0f15"), ("#33161f", "#6e3a48"), ("#f4e4cc", "#dda51e", "#6e3a06", "#ffe27c", 30.0, 12.0), grown, HAIR,
               dict(tall=0.235, out=42, lean=16, way=(0.76, 0.52, 0.42), long=0.27, bow=0.04, narrow=4.0), blood=0.8, palm=("#f0a088", 0.80, "#a8443c"), lash="#14060a", scalp=0.70, deep=0.24)
world = ME.world


# ---------------------------------------------------------------- the bare shoulders
SK, SK5, SK10 = 4, 5, 10


O_LAST = float(HEAD.M["neck_net"][-1][0][:, 2].min())


def bare():
    """The skin between the neck, the bodice and the gloves. Its first ring is the last of the neck's."""
    o0, q0 = HEAD.M["neck_net"][-1]
    O, T, q, idx = [], [], [], {}

    def add(key, o, t, head=False):
        idx[key] = len(O)
        O.append(A(*o) if head else toH(o)), T.append(A(*t) if head else toH(t))
    n = len(hd.ROUND)
    for c in range(n):
        add((0, c), o0[c], q0[c], True)
    fx, bx = np.linspace(0, 1, 6), np.linspace(1, 0, 5)
    top = ((0.150, -0.075, 1.812), (0.170, -0.050, 1.880), (0.180, -0.018, 1.920), (0.182, 0.016, 1.925), (0.176, 0.050, 1.895), (0.156, 0.085, 1.835))
    for c in range(6):
        add((1, c), (0.150 * fx[c] * 0.75, 0.0, 1.790), (0.150 * fx[c], -0.15, b.lerp(1.792, 1.800, fx[c]))) if c < 5 else None
    for i, t in enumerate(top):
        add((1, 5 + i), (t[0] * 0.80, 0.004, 1.800), t)
    for i, c in enumerate(range(10, 15)):
        if c > 10:
            add((1, c), (0.156 * bx[i] * 0.75, 0.02, 1.815), (0.156 * bx[i], 0.17, 1.835 - 0.004 * i))
    for k, (zf, zb, xf, xb) in enumerate(((1.740, 1.775, 0.156, 0.160), (1.690, 1.715, 0.158, 0.162), (1.640, 1.655, 0.157, 0.160))):
        for c in range(6):
            add((k + 2, c), (xf * fx[c] * 0.75, 0.0, zf), (xf * fx[c], -0.15, zf))
        for i, c in enumerate(range(10, 15)):
            add((k + 2, c), (xb * bx[i] * 0.75, 0.02, zb), (xb * bx[i], 0.17, zb))
    ang = deg(np.array([0, 12, 25, 38, 50, 63, 75, 86, 97, 108, 120, 135, 150, 165, 180]))
    for k, z in ((5, 1.590), (6, 1.540)):
        for c in range(n):
            add((k, c), (0, 0.004, z), (0.2 * np.sin(ang[c]), 0.004 - 0.17 * np.cos(ang[c]), z))
    f = lambda *k: q.append([idx[i] for i in k])                                                   # noqa: E731
    for c in range(n - 1):
        f((0, c + 1), (0, c), (1, c), (1, c + 1))
        f((5, c + 1), (5, c), (6, c), (6, c + 1))
    for k in (1, 2, 3, 4):
        for c in list(range(5)) + list(range(10, 14)):
            f((k, c + 1), (k, c), (k + 1, c), (k + 1, c + 1))
    hole = [(5, c) for c in range(5, 11)] + [(k, 10) for k in (4, 3, 2)] + [(1, c) for c in range(10, 4, -1)] + [(k, 5) for k in (2, 3, 4)]
    m = len(hole)
    hp = np.array([T[idx[k]] for k in hole]) * F(H) + AT
    th = np.unwrap(np.arctan2(hp[:, 1], hp[:, 2] - 1.80))
    even = th.mean() + (np.arange(m) - (m - 1) / 2) * np.sign(th[-1] - th[0]) * 2 * np.pi / m
    prev = hole
    seams = set()
    for r, x in enumerate((0.238, 0.285, 0.345, 0.405, 0.450)):
        w = min(1.0, 0.45 + 0.28 * r)
        g = th * (1 - w) + even * w
        for i in range(m):
            add(("s", r, i), (x, 0.004, 1.812), (x, 0.004 + 0.2 * np.sin(g[i]), 1.812 + 0.2 * np.cos(g[i])))
        row = [("s", r, i) for i in range(m)]
        for i in range(m):
            f(prev[i], prev[(i + 1) % m], row[(i + 1) % m], row[i])
        seams.add((idx[prev[2]], idx[row[2]]))
        prev = row
    seams |= {(idx[(1, c)], idx[(1, c + 1)]) for c in range(5, 10)} | {(idx[(1, 7)], idx[(0, 7)])}
    seams |= {(idx[hole[i]], idx[hole[(i + 1) % m]]) for i in range(m)}
    p = b.Piece("bare", np.array(O, F), np.array(T, F) - np.array(O, F), q)
    p.seams = {tuple(sorted(e)) for e in seams}

    def put(p):
        d = s.unit(p.D)
        p.P = b.press(p.O + d * b.reach(HEAD.form, p.O, d, 0.45)[:, None], HEAD.form, 0.004, 6, 0.03)
        k = (s.norm(p.O - toH((0, 0, 1.80))) < 0.6) * (p.O[:, 2] < O_LAST - 0.004) * 1.0                 # evened out, but for the ring it shares with the neck
        for _ in range(3):
            x0 = np.abs(p.P[:, 0]) < 1e-4
            p.P = mp.smoothed(p.P, p.Q, k.astype(F), 5)
            p.P[x0, 0] = 0
            on = k > 0
            p.P[on] = b.press(p.P[on], HEAD.form, 0.006, 3, 0.03)
        p.L = p.P
        Q = world(p.P)
        und = np.maximum(s.step(-0.004, -0.030, Q[:, 2] - top_at(np.arctan2(np.abs(Q[:, 0]), -Q[:, 1]))) * (np.abs(Q[:, 0]) < 0.20), 0)          # it draws in under the bodice
        und = np.maximum(und, s.step(0.415, 0.440, np.abs(Q[:, 0])))
        p.P = (Q - s.unit(p.D) * (0.012 * und)[:, None]).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- the bodice
def top_at(a):
    return np.interp(np.degrees(a), (0, 8, 18, 30, 44, 60, 85, 120, 180), (1.660, 1.672, 1.696, 1.728, 1.740, 1.722, 1.678, 1.668, 1.690)).astype(F)


def bot_at(a):
    return 1.196 - 0.052 * np.exp(-(a / 0.42) ** 2) - 0.010 * np.cos(2 * a) + 0.0


def gape(z):
    return 0.024 + 0.026 * s.step(1.34, 1.68, z)


def corset(P):
    return B.trunk(P) - 0.013


BONE = deg(np.array([23, 41, 60, 82, 106, 130, 155]))


def bodice():
    n, m = 9, 12

    def f(i, j):
        v = i / (n - 1)
        k = j / (m - 1)
        a = k * np.pi
        for _ in range(3):
            z = b.lerp(bot_at(a), top_at(a), v)
            a0 = np.arcsin(np.clip(gape(z) / 0.145, 0, 0.9))
            a = a0 + (np.pi - a0) * k ** 0.92
        O = np.stack([0.02 * np.sin(a), a * 0 + 0.004, z], 1)
        return O.astype(F), (O + np.stack([np.sin(a), -np.cos(a), a * 0], 1) * 0.2).astype(F)
    p = cl.loft("bodice", f, n, m)
    line = [j for j in range(m - 1, -1, -1)] + [i * m for i in range(1, n)] + [(n - 1) * m + j for j in range(1, m)]
    p.at["rim"] = np.isin(np.arange(n * m), line).astype(F)
    p = cl.hemmed(p, [line], 0.011, 0.02)

    def put(p):
        i, j = p.at["i"], p.at["j"]
        O, T = f(i, j)
        p.O, p.D = O, T - O
        cl.lay(p, corset)
        a = np.arctan2(np.abs(p.P[:, 0]), -p.P[:, 1])
        z, N, on = p.P[:, 2], s.unit(p.D), 1 - p.at["in"]
        bone = np.max([b.ridge((a - g - 0.10 * np.sin((z - 1.2) * 5) * (g < 1.5)) * 0.13, 0.0050) for g in BONE], 0)
        pull = sum(b.ridge(z - (1.225 + 0.060 * k) - 0.10 * (np.abs(p.P[:, 0]) - 0.03), 0.010) for k in range(8)) * s.step(0.085, 0.035, np.abs(p.P[:, 0])) * (p.P[:, 1] < 0)          # drawn by the laces
        crease = np.sin(z * 120 + 6 * a) * s.step(1.46, 1.40, z) * s.step(1.29, 1.34, z) * s.step(0.6, 1.2, a)
        h = 0.0035 * bone + 0.0030 * pull + 0.0014 * crease * (1 - bone) + 0.0030 * b.ridge(p.at["rim"] - 0.85, 0.20) - 0.0022 * b.ridge(p.at["rim"] - 0.42, 0.10)
        p.P = p.P + N * (h * on)[:, None]
        bk = p.at["back"]
        p.P[:, 2] += bk * np.where(i < 0.5, 0.016, np.where(i > n - 1.5, -0.016, 0))
        p.P[:, 0] += bk * np.where((j < 0.5) & (i > 0.5) & (i < n - 1.5), 0.014, 0) * np.sign(p.P[:, 0] + 1e-9)
        p.P = (p.P - N * (bk * 0.002)[:, None]).astype(F)
        p.at["bone"], p.at["an"] = bone.astype(F), a.astype(F)
        return p
    return p, put


def panel():
    """Red cloth behind the lacing."""
    z = np.linspace(1.150, 1.668, 8)

    def f(i, j):
        zz = np.interp(i, np.arange(8), z)
        x = j / 3 * (gape(zz) + 0.022)
        O = np.stack([x * 0.8, x * 0, zz], 1)
        return O.astype(F), (O + A(0, -0.2, 0) + np.stack([x * 0.2, x * 0, x * 0], 1)).astype(F)
    p = cl.loft("panel", f, 8, 4)
    p = cl.hemmed(p, [[7 * 4 + j for j in range(4)]], 0.006, 0.01)

    def put(p):
        cl.lay(p, lambda P: B.trunk(P) - 0.0045)
        p.P[:, 2] -= p.at["back"] * 0.012
        g = 0.0016 * np.sin(p.P[:, 2] * 105 + 30 * np.abs(p.P[:, 0]))
        p.P[:, 1] -= (g * (1 - p.at["in"])).astype(F)
        return p
    return p, put


LZ = 1.232 + 0.0575 * np.arange(8)


def laces():
    ps = []
    front = lambda x, z, h: A(x, float(hd.front(corset, [(x, z)], -0.4, 0.1)[0]) - h, z)              # noqa: E731
    for i in range(7):
        g0, g1 = float(gape(LZ[i])) + 0.012, float(gape(LZ[i + 1])) + 0.012
        for sg, h in ((1, 0.0035), (-1, 0.0075)):
            pts = [front(-sg * g0, LZ[i], 0.001), front(-sg * g0 * 0.45, b.lerp(LZ[i], LZ[i + 1], 0.27), h), front(sg * g1 * 0.45, b.lerp(LZ[i], LZ[i + 1], 0.73), h), front(sg * g1, LZ[i + 1], 0.001)]
            ps.append(lathe("lace", pts, (0.0048,) * 4, 4, 0.75, (0, 0, 1), (False, False)))
    # tied at the top: two loops and two ends
    c = front(0.0, float(LZ[7]) + 0.004, 0.010)
    for sg in (-1, 1):
        ps.append(lathe("lace", [front(sg * (float(gape(LZ[7])) + 0.012), LZ[7], 0.001), c], (0.0048, 0.0055), 4, 0.8, (0, 0, 1), (False, False)))
        ps.append(lathe("lace", [c, c + A(sg * 0.020, -0.012, 0.014), c + A(sg * 0.042, -0.008, 0.004), c + A(sg * 0.026, -0.010, -0.012), c + A(sg * 0.002, -0.004, -0.003)], (0.0040, 0.0052, 0.0056, 0.0050, 0.0040), 4, 1.0, (0, 1, 0), (False, False)))
        ps.append(lathe("lace", [c, c + A(sg * 0.012, -0.012, -0.030), front(sg * 0.022, c[2] - 0.075, 0.014)], (0.0042, 0.0046, 0.0052), 4, 0.8, (0, 1, 0), (False, True)))
    ps.append(mp.opened_slab(slab(c + A(0, -0.004, 0), (0.0070, 0.0065, 0.0080))))
    for x in ps:
        x.at = dict(side=x.at["side"])
    return b.join(ps, "lace"), lambda p: p


# ---------------------------------------------------------------- hose, belt
def hoseF(P):
    return s.smin(B.trunk(P), B.leg(P), 0.050) - 0.009


def hose():
    p, put0, _ = cl.trousers(hoseF, (1.206, 1.165, 1.105), (0.995, 0.930, 0.855, 0.780, 0.720, 0.672), 1.030, lambda z: (0.139, float(np.interp(z, (0.645, 0.95), (-0.008, 0.0)))), 10, "hose")

    def put(p):
        put0(p)
        P = p.P
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        fan = [((0.02, 1.045), (0.080, 1.082), (0.170, 1.120)), ((0.02, 1.030), (0.095, 1.040), (0.190, 1.060)), ((0.03, 1.008), (0.095, 0.990), (0.185, 0.980)), ((0.04, 0.985), (0.090, 0.935), (0.150, 0.885))]
        h = cl.drawn(np.stack([x, z], 1), fan, 0.0130, 0.0065)
        al = np.arctan2(x - 0.139, -y)
        h += cl.drawn(np.stack([al * 0.09, z], 1), [((0.27, 0.800), (0.15, 0.782), (0.02, 0.790)), ((-0.26, 0.815), (-0.12, 0.796), (0.02, 0.806)), ((0.10, 0.765), (-0.02, 0.752), (-0.14, 0.764))], 0.0120, 0.0065)      # crowded above the boot
        h += 0.004 * (s.noise(P, 9, 6) - 0.5)
        seam = -0.0022 * b.ridge((al - 1.57) * 0.09, 0.0035) * (z < 1.05)
        p.P = (P + s.unit(p.D) * ((h * s.step(1.235, 1.15, z)) + seam)[:, None]).astype(F)
        p.at["al"] = al.astype(F)
        return p
    return p, put


def over(P):
    return s.smin(corset(P) - 0.002, hoseF(P), 0.02)


BZ = 1.196


def belt():
    n = 22
    sec = ((-0.029, 0.000), (-0.029, 0.0090), (-0.015, 0.0125), (0.000, 0.0130), (0.015, 0.0125), (0.029, 0.0095), (0.030, 0.0010), (0.020, -0.0040))          # laid on her row by row, so it stands off nowhere
    a = 2 * np.pi * np.arange(n) / n
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
    P, O = [], []
    for dz, h in sec:
        o = np.stack([a * 0, a * 0 + 0.004, BZ + dz - 0.008 * np.cos(a)], 1).astype(F)
        P.append(o + d * (b.reach(over, o, d, 0.4) + h + 0.012 * s.step(-0.35, 0.45, -np.cos(a)))[:, None]), O.append(o)          # behind, it lies over the coat
    P, O = np.concatenate(P).astype(F), np.concatenate(O).astype(F)
    p = b.Piece("belt", O, P - O, b.sheet(len(sec), n, True), at=dict(across=np.repeat([-1.2, -1, -0.5, 0, 0.5, 1, 1.2, 1.5], n), h=np.repeat([0, 1, 1, 1, 1, 1, 0, 0], n)))
    p.P = P
    p.seams = {(r * n + 11, (r + 1) * n + 11) for r in range(len(sec) - 1)}
    return p, lambda q: q


def buckle():
    pts, d = hoop(over, BZ, 0.008, 22)
    c, n = pts[0] + d[0] * 0.012, d[0]
    R = np.stack([A(1, 0, 0), A(0, 0, 1), n])
    f = frame_("buckle", 0.021, 0.025, 0.0085, 0.010, c, R)
    z = np.array([-0.002, 0.005, 0.0105, 0.0125], F)
    g = lathe("gem", [c + n * k for k in z], (0.0215, 0.0190, 0.0105, 0.0020), 8, 0.86, (0, 0, 1), (False, True))
    f.at, g.at = dict(gem=np.zeros(len(f.O), F), side=f.at["side"]), dict(gem=np.ones(len(g.O), F), side=g.at["side"])
    return b.join([f, g], "buckle"), lambda q: q


# ---------------------------------------------------------------- gloves
def digit_cut(L):
    """How far past the glove's end each spot of a finger is."""
    D = s.parts(lambda P: np.stack([v for v in (lambda d: (d["_digit"], d["_near"]))(hv.field(P, HANDS))], 1), L)
    cut = np.full(len(L), -9.0, F)
    for i, (nm, J, U, fat) in enumerate(hv.digits(HANDS)):
        u = s.unit(J[2] - J[1])
        m = J[1] + (J[2] - J[1]) * F(0.50 if nm != "thumb" else 0.40)
        k = (D[:, 0] == i) & (D[:, 1] < 0.05)
        cut = np.where(k, (L - m) @ u, cut)
    return cut


GF = [((0.545, 0.05), (0.562, 0.155), (0.548, 0.25)), ((0.588, 0.06), (0.582, 0.16), (0.592, 0.24)), ((0.625, 0.05), (0.606, 0.15), (0.622, 0.23)), ((0.845, -0.25), (0.852, -0.08), (0.842, 0.10)), ((0.868, 0.02), (0.862, 0.16), (0.870, 0.28)), ((0.822, 0.08), (0.830, 0.20), (0.820, 0.30)), ((0.470, -0.28), (0.480, -0.12), (0.468, 0.02))]


def worn(L, P):
    cut = digit_cut(L)
    on = s.step(0.006, -0.010, cut)
    x = P[:, 0]
    t = (np.arctan2(-P[:, 1], P[:, 2] - 1.815) / (2 * np.pi) + 0.5) % 1.0
    f = around(t, x, GF, 0.0085, 0.0042) * s.step(-0.05, -0.20, L[:, 0])
    out = on * (0.030 + 0.014 * s.step(-0.05, -0.5, L[:, 0]) + 0.012 * b.ridge(cut + 0.024, 0.024)) + f / HAND
    back = s.step(0.02, 0.10, L[:, 2]) * s.step(0.16, 0.30, L[:, 0]) * s.step(0.92, 0.78, L[:, 0])
    for bx, by, _ in HANDS["base"]:                                                                # three raised seams on the back
        out = out + 0.012 * b.ridge(L[:, 1] - by * (0.45 + 0.55 * L[:, 0]), 0.016) * back
    return on.astype(F), out.astype(F)


GLOVE_TOP = 0.418


def gloveband():
    """The glove's red edge, and its thickness."""
    n = 12
    sec = np.array([(-0.005, -0.0050), (-0.002, 0.0115), (0.007, 0.0155), (0.018, 0.0140), (0.022, 0.0070)], F)
    i, j = np.meshgrid(np.arange(5), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a = 2 * np.pi * j / n
    x = GLOVE_TOP + sec[i, 0] + 0.016 * np.cos(a)
    O = np.stack([x, a * 0 + 0.004, a * 0 + 1.815], 1).astype(F)
    D = np.stack([a * 0, np.sin(a), np.cos(a)], 1).astype(F)
    P = O + D * (b.reach(B.arm, O, D, 0.2) + sec[i, 1])[:, None]
    p = b.Piece("gloveband", O, P - O, b.sheet(5, n, True), at=dict(i=i.astype(F)))
    p.P = P.astype(F)
    p.seams = {(r * n + 6, (r + 1) * n + 6) for r in range(4)}
    return p, lambda q: q


# ---------------------------------------------------------------- the coat's skirts
CZ = np.array([1.212, 1.170, 1.090, 0.970, 0.830, 0.680, 0.520, 0.370, 0.250], F)


def coat():
    """One of the two; the other is its mirror image. Down the outside and up the lining."""
    n, m = len(CZ), 9
    rows = [(v, 0.0) for v in range(n)] + [(n - 1, 1.0), (n - 2, 1.0), (n - 4, 1.0), (n - 6, 1.0), (n - 8, 1.0)]
    i, j = np.meshgrid(np.arange(len(rows)), np.arange(m + 2), indexing="ij")                    # the first and the last column are the edges turned in
    i, j = i.ravel(), j.ravel()
    v, lin = np.array([r[0] for r in rows], F)[i], np.array([r[1] for r in rows], F)[i]
    k = np.clip((j - 1) / (m - 1), 0, 1)
    tuck = ((j == 0) | (j == m + 1)) * 1.0
    M = m + 2
    p = b.Piece("coat", np.zeros((len(i), 3)) + A(0, 0, 0.7), np.ones((len(i), 3)), b.sheet(len(rows), M), at=dict(v=v / (n - 1), k=k, lin=lin, tuck=tuck))
    p.seams = {((n - 1) * M + c, (n - 1) * M + c + 1) for c in range(M - 1)} | {(n * M + c, n * M + c + 1) for c in range(M - 1)}

    def put(p):
        v, k, lin, tuck = p.at["v"], p.at["k"], p.at["lin"], p.at["tuck"]
        t = np.clip(v, 0, 1)
        z0 = np.interp(v * (n - 1), np.arange(n), CZ)
        tt = np.clip((1.24 - z0) / 0.99, 0, 1)
        a = b.lerp(0.035 + 0.190 * tt ** 1.4, 1.72 - 0.42 * tt, k)                                # 0 straight behind
        rx, ry = 0.206 + 0.155 * tt, 0.150 + 0.140 * tt
        r = 1 / np.sqrt((np.sin(a) / rx) ** 2 + (np.cos(a) / ry) ** 2)
        o_ = np.stack([a * 0, a * 0 + 0.004, np.maximum(z0, 1.075)], 1).astype(F)
        d_ = np.stack([np.sin(a), np.cos(a), a * 0], 1).astype(F)
        r = s.smax(r - 0.030 * s.step(0.16, 0.0, tt), b.reach(over, o_, d_, 0.4) + 0.0070 + 0.0195 * s.step(0.03, 0.12, tt) * (1 - 0.85 * s.step(0.55, 1.0, k)), 0.020)          # it lies on the hips and falls from the seat
        h = np.zeros(len(a), F)
        X = np.stack([a * 0.26, z0], 1)
        for g, z1, wd, hi, dr in ((0.42, 1.20, 0.026, 0.020, 0.10), (0.78, 1.16, 0.028, 0.023, 0.04), (1.12, 1.22, 0.025, 0.020, -0.08), (0.18, 1.05, 0.022, 0.013, 0.10), (1.42, 1.12, 0.022, 0.014, -0.22), (0.60, 0.80, 0.022, 0.013, 0.06), (0.96, 0.75, 0.022, 0.012, -0.02)):
            d, u = b.near(X, ((g * 0.26, z1 + 0.05), ((g + dr * 0.4) * 0.26, z1 - 0.30), ((g + dr) * 0.26, 0.45), ((g + dr * 1.3) * 0.26, 0.10)))
            h = h + hi * cl.fold(d, wd * (0.55 + 0.60 * u)) * s.step(0.02, 0.40, u)
        h = h * (0.10 + 0.35 * s.step(0.02, 0.15, tt) + 0.75 * tt)
        hem = s.step(0.55, 1.0, t)
        z = z0 + hem * (0.055 * np.abs(k - 0.50) * 2 + 0.35 * h - 0.012)
        r = r + h - 0.012 * lin * (1 - tuck) - 0.008 * tuck + 0.0035 * b.ridge(k * 1.0 - 0.03, 0.03) * (1 - lin) + 0.004 * (s.noise(np.stack([a * 0.3, z, a * 0], 1), 8, 3) - 0.5)
        r = r + 0.012 * s.step(0.10, 0.0, tt) * 0
        a = a + 0.012 * tuck * np.where(k < 0.5, 1, -1) * (1 - 0)
        p.O = np.stack([a * 0, a * 0 + 0.004, z], 1).astype(F)
        p.D = np.stack([np.sin(a), np.cos(a), a * 0], 1).astype(F) * np.where(lin > 0.5, 1, 1)[:, None]
        p.P = np.stack([r * np.sin(a), 0.004 + r * np.cos(a), z], 1).astype(F)
        p.at["h"], p.at["ed"] = h.astype(F), np.minimum(np.minimum(k, 1 - k) * (0.30 + 0.10 * tt), (z0 - 0.250)).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- horns, tail
def frames(c, up):
    """Two ways across a line at every point, carried along it without turning."""
    t = s.unit(np.gradient(c, axis=0))
    e = s.unit(np.asarray(up, F) - t[0] * (t[0] @ np.asarray(up, F)))
    E = [e]
    for i in range(1, len(c)):
        e = E[-1] - t[i] * (E[-1] @ t[i])
        E.append(e / np.linalg.norm(e))
    E = np.array(E, F)
    return t, E, np.cross(t, E).astype(F)


def bent(name, pts, rs, up, rows, n, shape=None, tip=True):
    """A tapering tube along a smooth line, laid exactly at any fineness. shape(u, a) gives what stands off it, in radii."""
    N = 160
    c = s.curve(np.hstack([np.asarray(pts, F), np.asarray(rs, F)[:, None]]), N)
    _, E, G = frames(c[:, :3], up)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c[:, :3], axis=0), axis=1))])
    L /= L[-1]
    u = np.asarray(rows, F)
    U, J = np.repeat(u, n), np.tile(np.arange(n), len(u))
    q = b.sheet(len(u), n, True)
    p = b.Piece(name, np.zeros((len(U), 3)), np.ones((len(U), 3)), q, at=dict(u=U, ca=np.cos(2 * np.pi * J / n), sa=np.sin(2 * np.pi * J / n)))
    p.seams = {(i * n, (i + 1) * n) for i in range(len(u) - 1)}

    def put(p):
        u = p.at["u"]
        a = np.arctan2(p.at["sa"], p.at["ca"])
        at = lambda v: np.stack([np.interp(u, L, v[:, k]) for k in range(v.shape[1])], 1).astype(F)          # noqa: E731
        C, e, g = at(c), s.unit(at(E)), s.unit(at(G))
        r = C[:, 3] * (1 + (shape(u, a) if shape else 0))
        p.O = C[:, :3].astype(F)
        p.D = np.cos(a)[:, None] * e + np.sin(a)[:, None] * g
        p.P = (p.O + p.D * r[:, None]).astype(F)
        p.at["an"] = a.astype(F)
        return p
    return p, put


HORN_L = np.array([(0.084, -0.052, 0.170), (0.104, -0.060, 0.232), (0.150, -0.040, 0.296), (0.216, 0.026, 0.330), (0.276, 0.112, 0.292), (0.302, 0.176, 0.192), (0.300, 0.168, 0.086), (0.304, 0.098, 0.030), (0.308, 0.026, 0.036)], F) * 0.90 + A(0, -0.012, 2.185)


def ringsof(u):
    """The horn's ridges: close at the root, wider apart to the tip, each with a sharp upper lip."""
    x = 25 * np.clip(u, 0, 1) ** 0.86
    f = np.mod(x, 1.0)
    return (1 - f) ** 0.7 * s.step(0, 0.10, f) * s.step(0.90, 0.72, u) * s.step(0.03, 0.09, u)


def horn():
    shape = lambda u, a: 0.105 * ringsof(u) + 0.10 * np.cos(a) - 0.05 * np.cos(2 * a + 0.6) + 0.03 * np.sin(u * 40 + 2 * a)          # noqa: E731    # flatter on the inside
    return bent("horn", HORN_L, (0.040, 0.0385, 0.0375, 0.0345, 0.0300, 0.0245, 0.0185, 0.0115, 0.0022), (0, -1, 0.3), np.array([0, 0.07, 0.15, 0.23, 0.31, 0.385, 0.46, 0.535, 0.61, 0.69, 0.77, 0.86, 0.94, 1.0]), 8, shape)


TAIL = [(0.010, 0.118, 1.165), (0.060, 0.235, 1.080), (0.112, 0.322, 0.900), (0.200, 0.372, 0.690), (0.300, 0.350, 0.480), (0.404, 0.245, 0.336), (0.472, 0.062, 0.384), (0.442, -0.088, 0.560)]


def tail():
    p, put = bent("tail", TAIL, (0.044, 0.037, 0.0315, 0.0275, 0.0235, 0.0195, 0.0155, 0.0120), (0, 0, 1), np.array([0, 0.08, 0.17, 0.26, 0.35, 0.44, 0.53, 0.62, 0.70, 0.78, 0.86, 0.94, 1.0]), 7, lambda u, a: 0.05 * np.abs(np.sin(u * 95)) + 0.05 * np.cos(2 * a))
    tip, w = A(*TAIL[-1]), s.unit(A(-0.020, -0.070, 0.090))
    x = np.array([-0.010, 0.006, 0.024, 0.034, 0.060, 0.092, 0.122], F)
    sp = lathe("spade", [tip + w * k for k in x], (0.0120, 0.0135, 0.0440, 0.0465, 0.0330, 0.0160, 0.0015), 8, 0.24, s.unit(A(0.95, 0, 0.3)), (True, False))
    n0 = len(p.O)
    keys = ("u", "ca", "sa")
    q = b.Piece("tail", np.vstack([p.O, sp.O]), np.vstack([p.D, sp.D]), np.vstack([p.Q, sp.Q + n0]), at={**{k: np.concatenate([p.at[k], sp.at[k]]) for k in keys}, "spade": np.concatenate([np.zeros(n0), np.ones(len(sp.O))])})
    q.seams = p.seams | {(a + n0, c + n0) for a, c in sp.seams}
    q.P = np.vstack([p.O, sp.P]).astype(F)

    def out(p):
        on = p.at["spade"] > 0.5
        keep, O, D = p.P.copy(), p.O.copy(), p.D.copy()
        put(p)
        mid = s.unit(np.cross(w, A(0.95, 0, 0.3)))
        q_ = keep - tip
        rib = 0.0030 * np.exp(-((q_ @ s.unit(np.cross(mid, w))) / 0.006) ** 2) * s.step(0.115, 0.05, q_ @ w)
        keep = keep + mid * (np.sign(q_ @ mid) * rib)[:, None]
        p.P = np.where(on[:, None], keep, p.P).astype(F)
        p.O, p.D = np.where(on[:, None], O, p.O).astype(F), np.where(on[:, None], D, p.D).astype(F)
        return p
    return q, out


# ---------------------------------------------------------------- the staff, where the clips' right hand holds it
ST_C, ST_D = A(-1.1091, 0.1072, 1.8219), s.unit(A(0.5155, -0.8553, -0.0522))
ST_AT = A(-1.082, 0.0, 1.742)
ST_R = s.frame(ST_D, (0, 0, 1))
ORB = 1.174 - float((ST_AT - ST_C) @ ST_D) + 0.135


def rod_(name, x, r, n, caps=(False, False), sq=1.0):
    return lathe(name, [ST_AT + ST_D * F(v) for v in x], r, n, sq, (0, 0, 1), caps)


def staff():
    ps, kind = [], []

    def put_(p, k):
        ps.append(p), kind.append(np.full(len(p.O), k, F))
    x = np.concatenate([[0.140], np.linspace(0.20, ORB - 0.118, 8)])
    put_(rod_("staff", x, np.interp(x, (0.14, 0.95, ORB - 0.12), (0.0185, 0.0225, 0.0270)), 8), 0)
    put_(rod_("staff", np.linspace(-1.320, -0.140, 5), (0.0150, 0.0165, 0.0180, 0.0190, 0.0185), 8), 0)
    put_(rod_("staff", (-0.142, -0.138, 0.138, 0.142), (0.0170, 0.0212, 0.0212, 0.0170), 8), 1)
    put_(rod_("staff", (-1.366, -1.360, -1.300, -1.288), (0.0060, 0.0190, 0.0215, 0.0170), 8, (True, False)), 2)
    for c, r, w in ((0.158, 0.0270, 0.011), (ORB - 0.120, 0.0375, 0.013)):
        put_(rod_("staff", (c - w, c - w * 0.6, c + w * 0.6, c + w), (r * 0.70, r, r, r * 0.70), 8), 2)
    for k in range(3):
        g = deg(120 * k + 30)
        u = A(0, np.cos(g), np.sin(g)) @ ST_R
        at = lambda d, h: ST_AT + ST_D * F(ORB + d) + u * F(h)                                    # noqa: E731,B023
        line = s.curve(np.array([at(-0.128, 0.014), at(-0.080, 0.078), at(0.005, 0.110), at(0.075, 0.092), at(0.128, 0.044)], F), 7)
        put_(lathe("staff", line, (0.0165, 0.0165, 0.0155, 0.0135, 0.0105, 0.0065, 0.0012), 5, 0.80, ST_D, (False, False)), 3)
    p = b.join(ps, "staff")
    p.at["kd"] = np.concatenate(kind)

    def put(p):
        q = (p.P - ST_AT) @ ST_R.T
        al = np.arctan2(q[:, 2], q[:, 1])
        k = p.at["kd"]
        tw = np.sin(2 * al + q[:, 0] * 21)
        cord = np.cos((q[:, 0] + 0.010 * al / np.pi) * 2 * np.pi / 0.024)
        n_ = s.unit(p.D)
        r = np.hypot(q[:, 1], q[:, 2])
        line = np.interp(q[:, 0], np.linspace(0.14, ORB - 0.118, 2), (0.0185, 0.0265))
        flat = (k < 0.5) * (r / np.maximum(line, 0.01) > 0.5)
        h = 0.0032 * tw * flat * s.step(0.16, 0.24, q[:, 0]) + 0.0009 * np.sin(q[:, 0] * 160 + 3 * al) * (k < 0.5) + 0.0014 * cord * (np.abs(k - 1) < 0.5)
        p.P = (p.P + n_ * h[:, None]).astype(F)
        p.at["tw"], p.at["x"], p.at["cord"] = tw.astype(F), q[:, 0].astype(F), cord.astype(F)
        return p
    return p, put


def orb():
    """The stone: a ball that gives off its own light (warlock_glow_v4.py)."""
    n, r = 10, 0.0790
    c = ST_AT + ST_D * F(ORB)
    a = np.linspace(-1, 1, 8) * np.pi / 2 * 0.985
    p = lathe("orb", [c + ST_D * F(r * np.sin(t)) for t in a], [max(r * np.cos(t), 0.001) for t in a], n, 1.0, (0, 0, 1), (False, False))

    def put(p):
        d = s.unit(p.P - c)
        p.O, p.D, p.P = np.tile(c, (len(d), 1)).astype(F), d, (c + d * F(r)).astype(F)
        return p
    return p, put


# ---------------------------------------------------------------- hair: parted a little off the middle, long and loose
def hang(P, h):
    """Points kept clear of the head, the neck, the shoulders and the breast."""
    P = np.asarray(P, F).copy()
    f = HEAD.bone
    for _ in range(6):
        d = f(P)
        g = s.unit(s.grad(f, P, 0.012) * A(1, 1, 0.25))
        P = P + g * np.clip(h - d, 0, 0.05)[:, None]
    return P.astype(F)


def fall(sg, th, az, z1, out, wave, seed, lift=1.0, sway=0.0):
    """One lock: from the parting over the side of the head by the shortest way, then down. az: where round the head it hangs;
    z1: where it ends; sway: how far it bows back on its way over."""
    f = HEAD.bone
    c = A(0, 0.03, 0.10)
    P0, _ = hr.top(f, [5.0 * sg + 2.0], [th], [0.0])
    zt = -0.020 - 0.30 * sway
    P1, _ = hr.over(f, [az * sg], [zt], [0.0])
    d0, d1 = s.unit(P0[0] - c), s.unit(P1[0] - c)
    w = np.arccos(np.clip(d0 @ d1, -1, 1))
    q = np.array([0.0, 0.16, 0.42, 0.72, 1.0], F)
    d = (np.sin((1 - q) * w)[:, None] * d0 + np.sin(q * w)[:, None] * d1) / np.sin(w)
    d = s.unit(d + A(0, 1, 0.35) * (sway * np.sin(np.pi * q))[:, None]).astype(F)
    o = np.tile(c, (5, 1))
    U = o + d * b.reach(f, o, d, 0.9)[:, None]
    n = s.unit(s.grad(f, U, 0.01))
    U = U + n * (np.array([-0.004, 0.030, 0.044, 0.050, 0.052]) * lift)[:, None]
    z = np.linspace(zt - 0.19, z1, 5)
    r = deg(az)
    u = (z - zt) / (z1 - zt)
    x = sg * (0.318 + out * u) * np.sin(r) + 0.030 * np.sin(u * 7.5 + seed) * wave * u ** 0.5
    y = 0.050 - (0.395 - 0.06 * u) * np.cos(r) + 0.024 * np.cos(u * 6.5 + seed * 1.7) * wave * u ** 0.5
    V = hang(np.stack([x, y, z], 1), 0.038 * lift)
    P = np.vstack([U, V]).astype(F)
    N = np.vstack([n, s.unit(V * A(1, 1, 0) - A(0, 0.03, 0) + A(0, 0, 0.04))])
    return P, N


def mane():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(31)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    for sg in (-1, 1):
        # the lower layer first, shorter and darker, then the long ones over it
        for az, z1, w, tn in ((100, -0.92, 0.086, -0.16), (128, -1.05, 0.092, -0.20), (158, -1.24, 0.100, -0.18)):
            f = HEAD.bone
            A1, _ = hr.over(f, np.array([az, az]) * sg, [0.120, -0.040], [0.006, 0.024])
            z = np.linspace(-0.22, z1, 4)
            r = deg(az)
            P = np.vstack([A1, np.stack([sg * 0.29 * np.sin(r) + 0 * z, 0.05 - 0.34 * np.cos(r) + 0 * z, z], 1)]).astype(F)
            P[2:] = hang(P[2:], 0.020)
            L.add(P, s.unit(P * A(1, 1, 0) - A(0, 0.03, 0)), w, 0.034, 5, tone=tn, root=0.8, point=0.25)
        for th, az, z1, out, w, tk, sw in ((23, 65, -1.00, 0.045, 0.054, 0.032, 0.30), (31, 77, -1.20, 0.065, 0.066, 0.038, 0.32), (42, 91, -1.06, 0.060, 0.070, 0.042, 0.24), (56, 107, -1.30, 0.045, 0.074, 0.040, 0.14), (72, 123, -1.18, 0.030, 0.078, 0.046, 0.06),
                                           (90, 138, -1.44, 0.020, 0.078, 0.042, 0.0), (108, 153, -1.30, 0.015, 0.080, 0.048, 0.0), (126, 168, -1.50, 0.010, 0.076, 0.044, 0.0)):
            P, N = fall(sg, th + j(1.5), az + j(1.5), z1 + j(0.05), out, 1.0, rng.uniform(0, 6), 1.0 + j(0.10), sw)
            L.add(P, N, w * (1 + j(0.08)), tk, 9, tone=0.02 + j(0.06), root=0.75, twist=0.22 * rng.uniform(-1, 1), point=0.10)
        for th, az, z1, w, sw in ((27, 68, -0.84, 0.026, 0.36), (64, 114, -1.26, 0.030, 0.12), (100, 147, -1.10, 0.032, 0.02)):          # thin ones that fall across
            P, N = fall(sg, th, az, z1, 0.055, 1.8, rng.uniform(0, 6), 1.55, sw)
            L.add(P, N, w, 0.018, 8, tone=0.18, root=0.30, point=0.08)
    P, N = fall(1, 142, 180, -1.40, 0.0, 1.0, 2.0, 1.10, 0.0)
    L.add(P, N, 0.074, 0.044, 8, tone=0.06, root=0.65, point=0.10)
    return L


BROWS = ((0.044, 0.112, 0.086, 0.112, 0.0085, 0.0062), (0.078, 0.158, 0.100, 0.130, 0.0088, 0.0062), (0.122, 0.202, 0.121, 0.122, 0.0074, 0.0055), (0.158, 0.232, 0.127, 0.094, 0.0054, 0.0042))

PARTS = dict(
    head=(ME.head, "whole", 3, dict(dense=3.0, full=True)), ear=(ME.ear, "mirror", 2, dict(dense=1.3)), lid=(ME.lid, "mirror", 2, dict(dense=2.6)), eye=(ME.eye, "mirror", 2, dict(dense=3.0)), teeth=(ME.teeth, "one", 2, dict(dense=1.2)),
    hand=(lambda: ME.hand(0.421, 4, worn), "mirror", 3, dict(dense=2.0)), bare=(bare, "whole", 3, dict(dense=1.15)), bodice=(bodice, "whole", 3, dict(dense=1.35, calm=3)), panel=(panel, "whole", 2, dict(dense=1.0)), lace=(laces, "one", 1, dict(dense=0.9)),
    hose=(hose, "whole", 3, dict(dense=0.80, calm=6)), belt=(belt, "one", 2, dict(dense=1.0)), buckle=(buckle, "one", 1, dict(dense=1.6, hard=True)), gloveband=(gloveband, "mirror", 2, dict(dense=0.9)),
    coat=(coat, "mirror", 3, dict(dense=0.80, calm=4)), tail=(tail, "one", 2, dict(dense=1.0)), horn=(horn, "mirror", 3, dict(dense=1.35)), staff=(staff, "one", 2, dict(dense=0.9)), orb=(orb, "one", 2, dict(dense=0.8, group="orb", sees=False)),
    boot=(wb.boot, "mirror", 3, dict(dense=1.0, calm=5)), sole=(wb.sole, "mirror", 1, dict(dense=0.5, hard=True)), bootband=(wb.edge, "mirror", 2, dict(dense=0.9)), strap=(wb.straps, "mirror", 1, dict(dense=1.0)),
    hair=(ME.tufts(mane), "one", 2, dict(dense=1.25, strips=5, strip=(0.085, 0.46), group="soft")), brow=(ME.tufts(lambda: ME.brows(BROWS)), "one", 2, dict(dense=1.8, strips=1, strip=(0.034, 0.10), group="soft")),
)


# ---------------------------------------------------------------- paint
def hide(k, mat, wear=0.5, seed=0, f=9):
    """Leather: a slow mottle, darker where it folds, rubbed pale and smooth on what sticks out."""
    c = k.three(mat, f, 0.14, 0.12, 0.62, 0.72, 0.62, seed)
    rub = np.clip(k.edge * 1.6 - 0.22, 0, 1) * s.step(0.22, 0.60, s.noise(k.P, 26, seed + 7))
    c = pt.over(c, mat[2], wear * rub)
    c = pt.over(c, mat[2], 0.10 * s.step(0.62, 0.80, s.noise(k.P, (55, 55, 24), seed + 2)))
    return c, 0.50 - 0.18 * rub + 0.12 * k.dent + 0.05 * pt.wander(k.P, 30, 4)


def crimson(k, seed=1, f=11):
    c = k.three(RED, f, 0.09, 0.12, 0.60, 0.62, 0.55, seed)
    return pt.over(c, RED[2], 0.25 * k.edge)


def paint(name, P, N, at):
    n = len(P)
    if name == "eye":
        return ME.paint_eye(P, at)
    k = pt.Look(P, N, at)
    metal = np.zeros(n, F)
    if name in ("head", "ear", "lid"):
        c, rough = ME.paint_skin(name, k, at)
        return c, rough, metal, k.grain(170, 0.028)
    if name == "teeth":
        return ME.paint_teeth(k, at)
    if name in ("hair", "brow"):
        return ME.paint_hair(name, at, k, {"hair": (-0.10, -0.02, 0.05, 0.11, 0.18), "brow": (-0.05,)}[name], 0.04)
    if name == "bare":
        c = pt.skin(k, SKIN, WARM, deep=0.5)
        c = pt.over(c, WARM, 0.22 * np.exp(-(s.norm((np.abs(P) * A(1, 0, 1) + P * A(0, 1, 0) - A(0.235, 0.0, 1.875)) / 0.07)) ** 2))
        c = pt.over(c, SKIN[2], 0.22 * k.edge)
        return c, 0.55 + 0.05 * pt.wander(P, 30, 2), metal, k.grain(170, 0.028)
    if name == "hand":
        c, rough = ME.paint_skin(name, k, at)
        c, rough = ME.palm(k, c, rough, at)
        g, gr = hide(k, BLACK, 0.55, 3, 10)
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        cut = digit_cut(L)
        g = pt.mix(g, crimson(k), s.step(0.030, 0.022, np.abs(cut + 0.022)))
        for bx, by, _ in HANDS["base"]:
            g = pt.over(g, "#9a6070", 0.65 * pt.line(L[:, 1] - by * (0.45 + 0.55 * L[:, 0]), 0.011) * pt.dashes(L[:, 0], 13) * s.step(0.18, 0.28, L[:, 0]) * s.step(0.90, 0.78, L[:, 0]) * (N[:, 2] > 0.4))
        t = np.arctan2(P[:, 1], P[:, 2] - 1.815)
        g = pt.glaze(g, "#6a5a70", 0.7 * pt.line((np.abs(t) - np.pi) * 0.05, 0.0018) * (L[:, 0] < -0.1))                     # the seam under the arm
        w = np.clip(at["worn"], 0, 1)
        return pt.mix(c, g, w), rough + (gr - rough) * w, metal, k.grain(170, 0.030)
    if name == "bodice":
        c, rough = hide(k, BLACK, 0.55, 5, 9)
        r, on = at["rim"], at["in"] < 0.5
        c = pt.over(c, BLACK[2], 0.30 * at["bone"])
        a, z = at["an"], P[:, 2]
        for g in BONE:                                                                             # a row of stitches either side of each bone
            d = (a - g - 0.10 * np.sin((z - 1.2) * 5) * (g < 1.5)) * 0.13
            c = pt.over(c, "#94606e", 0.60 * pt.line(np.abs(d) - 0.0085, 0.0014) * pt.dashes(z, 95) * on)
        e = np.where(at["i"] > 4, top_at(a) - z, 9.0)
        fr = np.abs(P[:, 0]) - gape(z)
        e = np.minimum(e, np.where((P[:, 1] < 0) & (np.abs(P[:, 0]) < 0.09), fr, 9.0))
        band = s.step(0.0105, 0.0085, e)
        c = pt.mix(c, crimson(k), np.maximum(band, at["in"] * (at["i"] > 0.5)))
        ey = np.min(np.hypot(np.abs(P[:, 0])[:, None] - gape(LZ)[None] - 0.012, (z[:, None] - LZ[None])), 1)                 # brass eyelets
        ey = np.where(P[:, 1] < 0, ey, 9)
        br = s.step(0.0092, 0.0078, ey)
        c = pt.over(c, "#d9a848", br)
        c = pt.over(c, "#1a0c08", s.step(0.0050, 0.0036, ey))
        return c, rough - 0.12 * br, 0.8 * br * (ey > 0.0045), k.grain(150, 0.045)
    if name == "panel":
        c = crimson(k, 3, 9)
        c = pt.over(c, RED[0], 0.35 * s.step(0.3, 0.9, np.sin(P[:, 2] * 105 + 30 * np.abs(P[:, 0]) + 2.2)))
        return c, np.full(n, 0.82), metal, k.grain(280, 0.10)
    if name == "lace":
        c = k.three(LACE, 30, 0.10, 0.20, 0.6, 0.6, 0.6, 2)
        c = pt.glaze(c, "#a04038", 0.45 * s.step(0.2, 0.9, np.sin((P[:, 0] + P[:, 2]) * 900)))
        return c, np.full(n, 0.60), metal, None
    if name == "hose":
        c = k.three(("#100d15", "#2c2735", "#5d5468"), 9, 0.09, 0.12, 0.45, 0.60, 0.55, 4, 0.22)
        c = pt.over(c, "#8c2f36", 0.60 * pt.line((at["al"] - 1.57) * 0.09, 0.0016) * pt.dashes(P[:, 2], 80) * (P[:, 2] < 1.06))                       # a red seam down the outside
        return c, 0.84 + 0.05 * pt.wander(P, 40, 3), metal, k.grain(260, 0.11)
    if name in ("belt", "gloveband", "bootband"):
        c = crimson(k, 7)
        if name == "belt":
            c = pt.over(c, "#f0a070", 0.70 * pt.line(np.abs(at["across"]) - 0.74, 0.055) * pt.dashes(np.arctan2(P[:, 0], P[:, 1]) / 6.283, 84) * (at["h"] > 0.8))
        return c, 0.48 + 0.10 * k.dent, metal, k.grain(150, 0.045)
    if name == "buckle":
        br = k.three(BRASS, 20, 0.10, 0.18, 0.6, 0.7, 0.8, 3)
        g = at["gem"] > 0.5
        gm = pt.over(np.zeros((n, 3), F) + pt.hexa("#d8401a"), "#ffc27a", 0.9 * s.step(0.30, 0.70, N[:, 2] - 0.5 * N[:, 1] - 0.2))
        return np.where(g[:, None], gm, br), np.where(g, 0.14, 0.32 + 0.12 * k.dent), np.where(g, 0.0, 0.85).astype(F), None
    if name == "coat":
        c, rough = hide(k, COAT, 0.45, 9, 7)
        h = at["h"]
        c = pt.over(c, COAT[0], 0.60 * s.step(-0.001, -0.010, h))
        c = pt.over(c, COAT[2], 0.24 * s.step(0.006, 0.020, h))
        out = at["lin"] < 0.5
        e = at["ed"]
        c = pt.mix(c, crimson(k, 9), s.step(0.0170, 0.0150, e) * out)
        c = pt.over(c, "#a8505a", 0.75 * pt.line(e - 0.0255, 0.0020) * pt.dashes(P[:, 2] + np.arctan2(P[:, 0], P[:, 1]) * 0.25, 34) * out)
        lin = k.three(RED, 8, 0.09, 0.10, 0.5, 0.6, 0.55, 3)
        lin = pt.over(lin, RED[0], 0.55 * s.step(0.001, 0.012, h) + 0.25)                             # the lining lies in the coat's own shade
        t = s.step(0.6, 0.95, at["lin"])
        return pt.mix(c, lin, t), rough + (0.80 - rough) * t, metal, k.grain(150, 0.05)
    if name == "tail":
        c = pt.skin(k, SKIN, WARM, deep=0.5)
        u, sp = at["u"], at["spade"]
        c = pt.over(c, SKIN[0], 0.45 * s.step(0.55, 1.0, u) * (1 - sp))
        c = pt.glaze(c, "#a03030", 0.45 * s.step(0.25, 0.0, np.abs(np.sin(u * 95))) * (1 - sp))
        c = pt.over(c, SKIN[2], 0.30 * s.step(0.2, 0.9, N[:, 1]) * (1 - sp))
        hn = k.three(HORN, 14, 0.12, 0.14, 0.7, 0.6, 0.6)
        return pt.mix(c, hn, s.step(0.3, 0.7, sp)), 0.52 - 0.10 * sp, metal, None
    if name == "horn":
        u, r = at["u"], ringsof(at["u"])
        c = k.three(HORN, 14, 0.12, 0.14, 0.75, 0.75, 0.6, 2)
        c = pt.over(c, HORN[2], 0.45 * s.step(0.45, 0.95, r))
        c = pt.over(c, HORN[0], 0.60 * s.step(0.22, 0.02, r) * s.step(0.92, 0.75, u) * (u > 0.05))
        c = pt.over(c, "#1c0a0c", 0.60 * s.step(0.74, 1.0, u))
        c = pt.over(c, SKIN[0], 0.70 * s.step(0.085, 0.045, u))                                     # skin runs up round its root
        c = pt.glaze(c, "#a06a5c", 0.35 * s.step(0.5, 0.8, s.noise(np.stack([u * 6, np.sin(at["an"]), np.cos(at["an"])], 1), 7, 3)))
        return c, 0.42 - 0.10 * r + 0.10 * k.dent, metal, None
    if name == "staff":
        kd = np.round(at["kd"]).astype(int)
        w = k.three(STAFF, 10, 0.12, 0.15, 0.7, 0.7, 0.6, 3)
        w = pt.over(w, STAFF[0], 0.60 * s.step(-0.3, -0.95, at["tw"]) * (at["x"] > 0.20) * (kd == 0))
        w = pt.glaze(w, "#7a6078", 0.45 * s.step(0.5, 0.75, s.noise((P - ST_AT) @ ST_R.T * A(0.12, 1, 1), 95, 3)))
        q = (P - ST_AT - ST_D * F(ORB))
        lit = np.exp(-(s.norm(q) / 0.135) ** 2) * np.clip(-(s.unit(q) * N).sum(1) + 0.15, 0, 1)
        w = pt.over(w, "#ff6a30", 0.80 * lit)                                                      # the stone's light on what holds it
        gp = pt.glaze(crimson(k, 4, 20), "#5a1a1a", 0.6 * s.step(-0.4, -0.95, at["cord"]))
        br = k.three(BRASS, 20, 0.10, 0.18, 0.6, 0.7, 0.8, 3)
        c = np.where((kd == 2)[:, None], br, np.where((kd == 1)[:, None], gp, w))
        return c, np.where(kd == 2, 0.32, np.where(kd == 1, 0.66, 0.46)).astype(F), np.where(kd == 2, 0.85, 0).astype(F), None
    if name == "orb":
        g = s.noise(P, 26, 4) * 0.6 + s.noise(P, 60, 6) * 0.4
        c = pt.mix(np.zeros((n, 3), F) + pt.hexa("#f0441a"), pt.hexa("#ffcf6a"), s.step(0.40, 0.72, g))
        c = pt.over(c, "#c4200c", 0.65 * s.step(0.44, 0.28, g))
        return c, np.full(n, 0.22), metal, None
    if name in ("boot", "strap", "sole"):
        return wb.paint(name, k, P, N, at, hide, COAT, BLACK, BRASS)
    raise KeyError(name)


# ---------------------------------------------------------------- weights
def weights(name, P, p):
    one = np.ones(len(P), F)
    w = ME.weights(name, P, p)
    if w is not None:
        return w
    if name == "bare":
        w = ME.torso(P)
        n = 1 - s.step(0.0, 0.05, s.norm(P - AT) * 0 + 0.05)
        return w
    if name in ("bodice", "panel", "lace"):
        Q = P * A(0.55, 1, 1)
        Q[:, 2] -= 0.055 * s.step(1.46, 1.27, P[:, 2])                                              # its lower edge stays with the belt
        return ME.torso(Q)
    if name in ("belt", "buckle", "tail"):
        return {"hips": one}
    if name in ("hose", "boot", "sole", "bootband", "strap"):
        return ME.legs(P)
    if name == "gloveband":
        return {"upperarm.l": one}
    if name == "coat":
        t = s.step(1.12, 0.60, P[:, 2])
        a = np.abs(np.arctan2(P[:, 0], P[:, 1]))
        g = 0.95 * t * s.step(0.0, 0.50, a)
        lo = 0.78 * s.step(0.74, 0.42, P[:, 2]) * s.step(-0.02, 0.14, P[:, 1])                     # the calf takes it along
        return {"hips": 1 - g, "upperleg.l": g * (1 - lo), "lowerleg.l": g * lo}
    if name in ("staff", "orb"):
        return {"hand.r": one}
    if name in ("ear", "brow", "horn"):
        return {"head": one}
    if name == "hair":
        z = (P[:, 2] - AT[2]) / F(H)
        c = 0.85 * s.step(-0.48, -1.05, z)                                                         # past the shoulders it lies on her, not on the head
        return {"head": 1 - c, "chest": c}
    raise KeyError(name)


density, cut = ME.density, ME.cut


def spread(name, p):
    return hd.opened(p)


FILE, NAME = "party__warlock.glb", "warlock"
REST = dict(l=dict(f=(20, 28, 18), more=(0, 4, 8, 12), close=0.45, t=(6, 9, 10), across=8), r=dict(f=(58, 70, 40), more=(0, 2, 4, 6), close=0.7, t=(10, 18, 22), across=30))
