"""The fighter. Orc-blooded and broad, green, two tusks up from the lower jaw, dark hair drawn back to a tie, a full beard;
purple enamelled plate edged in brass over mail, a wide belt, and the great axe in his right hand.

What he is made to do on the page: run in with the others, stop, stand with the axe on his shoulder, ready it, strike, look
up, cheer, be dismayed. Plate does not bend: every plate goes whole with one bone, or is shared between two so that it
swings; what bends is the mail, the arm and the leather between the plates.

Measures (rig units): shoulder 0.403 out at 1.815, elbow 0.785, wrist 1.145, hip 0.176 out at 1.138, knee 0.645, ankle
0.155; head 0.465, chin 1.99.
Worn from the skin out: mail (collar, coat, sleeves, hose) / greaves, cuirass, bands of the waist, tassets / shoulder
plates, vambraces / belt, straps, rivets.
A plate here is a sheet 0.014 thick with a rim 0.006 wide taken off its edge: the light finds that rim, and it reads as hard.
"""
import numpy as np

import bard_v4 as bv
import base_v4 as b
import body_v4 as bd
import cloth_v4 as cl
from gear_v4 import around, frame_, hoop, rod, slab
import hair_v4 as hr
import hand_v3 as hv
import hand_v4 as hn
import head_v4 as hd
import looks_v3 as lk
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

H, AT = 0.465, A(0, 0.0015, 2.215)
deg = np.radians


class Orc(bd.Human):
    SH, EL, WR = 0.403, 0.785, 1.145


B = Orc(wide=1.30, deep=1.20, limb=1.62)
LEG = 0.176


# ================================================================ the forms the armour lies on
def chest(P):
    X = b.mirror(P)
    d = s.ell(X, (0, 0.0, 1.700), (0.372, 0.222, 0.228))
    d = s.smin(d, s.ell(X, (0.150, -0.100, 1.720), (0.180, 0.130, 0.130)), 0.05)
    d = s.smin(d, s.ell(X, (0.130, 0.080, 1.735), (0.190, 0.130, 0.150)), 0.06)
    d = s.smin(d, girth(P) + np.maximum(P[:, 2] - 1.60, 0) * 1.5, 0.07)
    keel = np.clip(1 - X[:, 0] / 0.140, 0, 1) * (P[:, 1] < 0) * s.step(1.90, 1.74, P[:, 2])           # the breast is drawn out to an edge down its middle
    return d - 0.060 * keel


GZ = (0.88, 1.00, 1.12, 1.24, 1.34, 1.45, 1.55)
GX, GY = (0.414, 0.394, 0.368, 0.335, 0.304, 0.300, 0.328), (0.276, 0.262, 0.246, 0.222, 0.198, 0.190, 0.200)


def girth(P):
    rx, ry = np.interp(P[:, 2], GZ, GX).astype(F), np.interp(P[:, 2], GZ, GY).astype(F)
    return (np.sqrt((P[:, 0] / rx) ** 2 + (P[:, 1] / ry) ** 2 + 1e-9) - 1) * 0.27


def shoulder(P):
    return s.ell(b.mirror(P), (0.462, 0.0, 1.822), (0.212, 0.202, 0.186))


def forearm(P):
    X = b.mirror(P)
    r = np.interp(X[:, 0], (0.82, 0.88, 0.96, 1.06, 1.16), (0.116, 0.110, 0.105, 0.090, 0.076)).astype(F)
    al = np.arctan2(X[:, 1], X[:, 2] - 1.815)
    return np.hypot(X[:, 1] - 0.004, X[:, 2] - 1.815) - r - 0.010 * np.clip(1 - np.abs(al) / 0.55, 0, 1)      # drawn up to an edge along the back of the arm


def shin(P):
    X = b.mirror(P)
    z, x = P[:, 2], X[:, 0] - LEG
    d, _ = s.tube(X, [(LEG, -0.012, 0.820), (LEG, -0.008, 0.680), (LEG + 0.003, 0.022, 0.510), (LEG + 0.002, 0.026, 0.340), (LEG, 0.020, 0.195), (LEG, 0.018, 0.090)], [0.126, 0.114, 0.128, 0.100, 0.078, 0.086], 24)
    return d - 0.018 * np.clip(1 - np.abs(x) / 0.070, 0, 1) * (P[:, 1] < 0) * s.step(0.10, 0.25, z)


def knee(P):
    X = b.mirror(P)
    d = s.ell(X, (LEG, -0.060, 0.662), (0.108, 0.100, 0.112))
    return d - 0.014 * np.clip(1 - np.abs(X[:, 0] - LEG) / 0.06, 0, 1) * (P[:, 1] < 0)


def foot(P):
    X = b.mirror(P)
    d = s.ell(X, (LEG + 0.004, -0.095, 0.020), (0.098, 0.205, 0.100))
    d = s.smin(d, s.ell(X, (LEG, 0.060, 0.030), (0.080, 0.090, 0.090)), 0.05)
    return s.smin(d, s.ell(X, (LEG, -0.005, 0.105), (0.088, 0.105, 0.085)), 0.05)


# ================================================================ plates
THICK, RIM = 0.014, 0.006


class Plate:
    """A sheet of plate. f(a, b): the inside spot and the target of each place on it, a across and b along; ga, gb: where the
    net's lines lie, first and last at the rim; rims: which of its four sides are rims (a, A: first and last across; b, B:
    along); d: the rim's width in a and b; up: how far off the form its underside stands; more(P, a, b, e): what is beaten into
    it (e: how far from a rim)."""

    def __init__(self, f, form, ga, gb, d, rims="aAbB", up=0.0, more=None, mid=(0, 0, 0), far=0.6, thick=THICK):
        self.f, self.form, self.up, self.more, self.mid, self.far, self.d, self.rims, self.t = f, form, up, more, mid, far, d, rims, thick
        self.ga, self.gb = np.asarray(ga, float), np.asarray(gb, float)

    def lines(self, g, d, lo, hi):
        x, k = list(g), [0] * len(g)
        if lo:
            x, k = [g[0] - d, g[0] - d] + x, [2, 1] + k
        if hi:
            x, k = x + [g[-1] + d, g[-1] + d], k + [1, 2]
        return np.array(x), np.array(k)

    def net(self):
        xa, ka = self.lines(self.ga, self.d[0], "a" in self.rims, "A" in self.rims)
        xb, kb = self.lines(self.gb, self.d[1], "b" in self.rims, "B" in self.rims)
        n, m = len(xb), len(xa)
        R, C = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
        k = np.maximum(kb[R], ka[C]).ravel()
        h = np.array([self.t, self.t - RIM, 0.0])[k]
        q = b.sheet(n, m).reshape(-1, 4)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
        out = (np.maximum(kb[i], kb[i + 1]) == 2) & (np.maximum(ka[j], ka[j + 1]) == 2)            # where two undersides meet at a corner there is nothing between them
        q = q[~out.ravel()]
        used = np.unique(q)
        new = np.full(n * m, -1)
        new[used] = np.arange(len(used))
        return new[q], xa[C].ravel()[used].astype(F), xb[R].ravel()[used].astype(F), h[used].astype(F)

    def rim(self, a, c):
        e = np.full(len(a), 9.0, F)
        for ch, v in (("a", (a - self.ga[0]) / self.d[0]), ("A", (self.ga[-1] - a) / self.d[0]), ("b", (c - self.gb[0]) / self.d[1]), ("B", (self.gb[-1] - c) / self.d[1])):
            if ch in self.rims:
                e = np.minimum(e, (v + 1) * RIM)
        return e.astype(F)

    def spot(self, a, c, h=None):
        """Places on its face, and the way off it."""
        a, c = np.atleast_1d(np.asarray(a, F)), np.atleast_1d(np.asarray(c, F))
        O, T = self.f(a, c)
        O, T = O.astype(F), T.astype(F)
        D = s.unit(T - O)
        P = O + D * b.reach(self.form, O, D, self.far)[:, None]
        N = s.unit(s.grad(self.form, P, 0.004)).astype(F)
        h = np.full(len(a), self.t, F) if h is None else h
        e = self.rim(a, c)
        k = h + (self.up(a, c) if callable(self.up) else self.up)
        if self.more is not None:
            k = k + self.more(P, a, c, e) * np.clip(h / self.t, 0, 1)
        return (P + N * k[:, None]).astype(F), N, e


def armour(name, plates):
    """Several plates as one piece."""
    Q, a, c, h, k, n = [], [], [], [], [], 0
    for i, p in enumerate(plates):
        q, x, y, z = p.net()
        P, N, _ = p.spot(x, y, z)
        if (b.normals(P, q) * N).sum() < 0:                                                      # each plate faces out by itself
            q = q[:, ::-1]
        Q.append(q + n), a.append(x), c.append(y), h.append(z), k.append(np.full(len(x), i, F))
        n += len(x)
    a, c, h, k = (np.concatenate(v) for v in (a, c, h, k))

    def lay(p):
        i = np.round(p.at["k"]).astype(int)
        P, N, e, m = np.zeros((len(i), 3), F), np.zeros((len(i), 3), F), np.zeros(len(i), F), np.zeros((len(i), 3), F)
        for j, pl in enumerate(plates):
            w = i == j
            P[w], N[w], e[w] = pl.spot(p.at["a"][w], p.at["b"][w], p.at["h"][w])
            m[w] = pl.mid
        p.P, p.O, p.D = P, P - N * 0.05, N
        p.at["e"], p.at["mx"], p.at["my"], p.at["mz"] = e, m[:, 0], m[:, 1], m[:, 2]
        return p
    p = b.Piece(name, np.zeros((n, 3)), np.tile(A(0, 0, 1), (n, 1)), np.concatenate(Q), at=dict(a=a, b=c, h=h, k=k))
    p.O, p.D = lay(p.copy()).O, lay(p.copy()).D
    return p, lay


def rolled(P, a, c, e):
    """A rim turned up under a brass edge."""
    return 0.0045 * s.step(0.0250, 0.0190, e)


# ---------------------------------------------------------------- cuirass
def breast_f(a, c):
    z1 = np.interp(a, (0, 0.25, 0.5, 0.8, 1.02), (1.838, 1.850, 1.892, 1.924, 1.924))
    z0 = 1.462 - 0.030 * (1 - np.abs(a)) ** 2
    z = z0 + (z1 - z0) * c
    fi = deg(a * np.interp(z, (1.45, 1.60, 1.68, 1.76, 1.84, 1.93), (86, 80, 62, 51, 49, 55)))
    O = np.stack([a * 0, a * 0, 1.62 + (z - 1.62) * 0.45], 1)
    return O, np.stack([0.40 * np.sin(fi), -0.24 * np.cos(fi), z], 1)


def back_f(a, c):
    z1 = np.interp(a, (0, 0.4, 0.8, 1.02), (1.900, 1.910, 1.926, 1.926))
    z = 1.462 + (z1 - 1.462) * c
    fi = deg(a * np.interp(z, (1.45, 1.60, 1.68, 1.76, 1.84, 1.93), (88, 84, 66, 54, 51, 55)))
    O = np.stack([a * 0, a * 0, 1.62 + (z - 1.62) * 0.45], 1)
    return O, np.stack([0.40 * np.sin(fi), 0.24 * np.cos(fi), z], 1)


BREAST = Plate(breast_f, chest, (0, 0.28, 0.56, 0.80, 1.0), (0, 0.18, 0.38, 0.56, 0.72, 0.87, 1.0), (0.020, 0.014), "AbB", lambda a, c: (0.017 + 0.012 * a) * s.step(0.34, 0.0, c), rolled)
BACK = Plate(back_f, chest, (0, 0.34, 0.68, 1.0), (0, 0.22, 0.45, 0.64, 0.82, 1.0), (0.020, 0.014), "AbB", lambda a, c: (0.015 + 0.010 * a) * s.step(0.34, 0.0, c), rolled)


def cuirass():
    return armour("cuirass", [BREAST, BACK])


def waist_f(back, z0, z1):
    def f(a, c):
        z = z1 + (z0 - z1) * c
        fi = deg(a * 90)
        return np.stack([a * 0, a * 0, z], 1), np.stack([0.4 * np.sin(fi), (0.26 if back else -0.26) * np.cos(fi), z], 1)
    return f


def bands():
    """Three bands round the waist, each lying over the next one down, so that he can bow."""
    ps = []
    for i, (z1, z0) in enumerate(((1.482, 1.392), (1.412, 1.324), (1.344, 1.250))):
        for back in (False, True):
            up = lambda a, c, i=i, back=back: 0.005 * (2 - i) + 0.012 * c - (0.004 if back else 0) - 0.004             # noqa: E731
            ps.append(Plate(waist_f(back, z0, z1), girth, (0, 0.25, 0.5, 0.75, 1.0), (0, 1.0), (0.012, 0.075), "AB", up, None, (0, 0, (z0 + z1) / 2)))
    return armour("bands", ps)


# ---------------------------------------------------------------- the skirt of plates
def tasset(az, low):
    c0, w = deg(az), deg(24.5)
    z1, z0 = (1.090, 0.900) if low else (1.236, 1.062)

    def f(a, c):
        fi = c0 + a * w * (1 - 0.06 * (1 - c))
        foot = z0 + (0.040 if low else 0.012) * np.abs(a) ** 2.4
        z = z1 + (foot - z1) * c
        return np.stack([a * 0, a * 0, z], 1), np.stack([0.5 * np.sin(fi), -0.33 * np.cos(fi), z], 1)
    odd = int(round(az / 45)) % 2
    up = lambda a, c: (0.0 if low else 0.002 + 0.018 * c) + 0.008 * odd + 0.003                                    # noqa: E731
    more = lambda P, a, c, e: rolled(P, a, c, e) + 0.006 * (1 - np.abs(a)) ** 1.0                       # noqa: E731
    r = A(0.40 * np.sin(c0), -0.26 * np.cos(c0), (z0 + z1) / 2)
    return Plate(f, girth, (-1, 0, 1), (0, 0.5, 1.0), (0.044, 0.036), "aAB", up, more, tuple(float(v) for v in r))


TASSETS = {(az, low): tasset(az, low) for az in (0, 45, 90, 135, 180) for low in (False, True)}


def tassets_mid():
    return armour("tasset_mid", [TASSETS[az, low] for az in (0, 180) for low in (False, True)])


def tassets():
    return armour("tasset", [TASSETS[az, low] for az in (45, 90, 135) for low in (False, True)])


# ---------------------------------------------------------------- shoulders, arms
def shoulder_f(a, c):
    """a: round the arm, front to back over the top; c: degrees outward from straight up."""
    th, ps = deg(a), deg(c)
    d = np.stack([np.sin(ps), np.cos(ps) * np.sin(th), np.cos(ps) * np.cos(th)], 1)
    O = np.tile(A(0.462, 0.0, 1.822), (len(a), 1))
    return O, O + d * 0.4


PAULDRON = [Plate(shoulder_f, shoulder, (-88, -58, -29, 0, 29, 58, 88), (-76, -44, -12, 21), (2.0, 1.8), "aAbB", 0.026, rolled),
            Plate(shoulder_f, shoulder, (-96, -64, -32, 0, 32, 64, 96), (14, 43), (2.0, 1.9), "aAB", 0.012, None),
            Plate(shoulder_f, shoulder, (-100, -67, -33, 0, 33, 67, 100), (36, 64), (2.0, 1.9), "aAB", -0.003, rolled)]


def pauldron():
    return armour("pauldron", PAULDRON)


def top_form(P):
    X = b.mirror(P)
    r = np.interp(X[:, 0], (0.20, 0.29, 0.36, 0.42), (0.142, 0.156, 0.152, 0.136)).astype(F)
    return np.hypot(X[:, 1], X[:, 2] - 1.806) - r


def top_f(a, c):
    th = deg(a)
    x = 0.262 + (0.402 - 0.262) * c
    O = np.stack([x, x * 0, x * 0 + 1.806], 1)
    return O, O + np.stack([x * 0, np.sin(th), np.cos(th)], 1) * 0.3


TOP = Plate(top_f, top_form, (-78, -39, 0, 39, 78), (0, 1.0), (2.2, 0.036), "aAB", 0.002, rolled)


def shoulder_top():
    """A plate over the top of the shoulder, fast to the breastplate: what the shoulder plate uncovers when the arm hangs."""
    return armour("top", [TOP])


def spikes():
    ps = []
    for a, c in ((0, 0), (42, 27), (-42, 27)):
        P, N, _ = PAULDRON[0 if c < 20 else 1].spot(A(a), A(c))
        p, n = P[0], N[0]
        up = A(1, 0, 0) if abs(n[0]) < 0.8 else A(0, 0, 1)
        ps.append(b.horn([p - n * 0.006, p + n * 0.040, p + n * 0.098], [0.0300, 0.0190, 0.0010], up, 7, 2, name="spike"))
        r = rod("seat", p - n * 0.006, p + n * 0.012, 0.0400, 0.0340, 7, False, up=up)
        r.at["u"] = np.full(len(r.O), -1.0, F)
        ps.append(r)
    p = b.join(ps, "spike")
    return p, lambda q: q


def sleeve():
    """Mail from the coat over the shoulder to half way down the upper arm."""
    line, fr = cl.pathway([(0.20, 0.0, 1.800), (0.36, 0.0, 1.812), (0.50, 0.004, 1.815), (0.665, 0.010, 1.815)])
    p, a0, a1 = cl.ring(line, lambda q: -fr(q), np.array([0, 0.34, 0.62, 0.86, 1.0]), 12, "sleeve")
    p = cl.hemmed(p, [a1], 0.014, 0.03)

    def put(p):
        x = p.O[:, 0]
        r = np.interp(x, (0.20, 0.36, 0.50, 0.665), (0.120, 0.146, 0.142, 0.132)).astype(F)
        a = b.angle(p)
        r = r + 0.006 * cl.pipe(a * 9 + 2 * s.noise(np.stack([x * 5, a * 5, x * 0], 1), 1.0, 3)) - 0.014 * p.at["in"] - 0.004 * p.at["back"]
        p.P = (p.O + s.unit(p.D) * r[:, None]).astype(F)
        p.P[:, 0] -= p.at["back"] * 0.03
        return p
    return p, put


def arm():
    line, fr = cl.pathway([(0.56, 0.004, 1.815), (0.785, 0.014, 1.815), (0.93, 0.006, 1.815), (1.16, 0.0, 1.815)])
    p, *_ = cl.ring(line, lambda q: -fr(q), np.array([0, 0.12, 0.24, 0.335, 0.375, 0.42, 0.52, 0.72, 1.0]), 14, "arm")
    return p, lambda p: b.cast(p, B.arm, 0.30)


def fore_f(a, c):
    th = deg(a)
    x = 0.842 + (1.146 - 0.842) * c
    O = np.stack([x, x * 0 + 0.004, x * 0 + 1.815], 1)
    return O, O + np.stack([x * 0, np.sin(th), np.cos(th)], 1) * 0.3


def under_f(a, c):
    return fore_f(a + 180, 0.035 + 0.93 * c)


VAMBRACE = [Plate(fore_f, forearm, (-92, -55, -20, 0, 20, 55, 92), (0, 0.10, 0.5, 0.90, 1.0), (3.2, 0.020), "aAbB", 0.010, rolled), Plate(under_f, forearm, (-96, -48, 0, 48, 96), (0, 0.5, 1.0), (3.2, 0.020), "aAbB", -0.002, None)]


def vambrace():
    return armour("vambrace", VAMBRACE)


def armstraps():
    ps = []
    for x in (0.905, 1.062):
        a = deg(np.array([84, 116, 148, 180, 212, 244, 276], F))
        c = np.full(7, (x - 0.842) / (1.146 - 0.842), F)
        P, N, _ = VAMBRACE[1].spot(np.degrees(a) - 180, (c - 0.035) / 0.93, np.full(7, 0.010, F))
        ends = np.array([0, 6])
        P[ends] = VAMBRACE[0].spot(A(80, -80), c[:2], np.full(2, 0.014, F))[0]
        ps.append(cl.band("armstrap", P, N, 0.0155, 0.0085, (0,), closed=False))
    p = b.join(ps, "armstrap")
    return p, lambda q: q


# ---------------------------------------------------------------- legs
def shin_f(a, c):
    z = 0.672 + (0.150 - 0.672) * c
    y = np.interp(z, (0.15, 0.34, 0.51, 0.68), (0.018, 0.026, 0.022, -0.008))
    th = deg(a)
    O = np.stack([z * 0 + LEG, y, z], 1)
    return O, O + np.stack([np.sin(th), -np.cos(th), z * 0], 1) * 0.3


def calf_f(a, c):
    return shin_f(a + 180, 0.10 + 0.86 * c)


GREAVE = [Plate(shin_f, shin, (-94, -58, -24, 0, 24, 58, 94), (0, 0.25, 0.5, 0.75, 1.0), (3.2, 0.012), "aAbB", 0.010, rolled), Plate(calf_f, shin, (-94, -47, 0, 47, 94), (0, 0.36, 0.70, 1.0), (3.2, 0.014), "aAbB", -0.002, None)]


def greave():
    return armour("greave", GREAVE)


def knee_f(a, c):
    x, z = deg(a), deg(c)
    d = np.stack([np.sin(x) * np.cos(z), -np.cos(x) * np.cos(z), np.sin(z)], 1)
    O = np.tile(A(LEG, -0.060, 0.662), (len(a), 1))
    return O, O + d * 0.3


KNEE = Plate(knee_f, knee, (-84, -44, 0, 44, 84), (62, 24, -14, -50), (3.4, -3.4), "aAbB", 0.010, rolled)


def kneecap():
    return armour("knee", [KNEE])


def toe_f(y0, y1):
    def f(a, c):
        y = y0 + (y1 - y0) * c
        th = deg(a)
        O = np.stack([y * 0 + LEG + 0.004, y, y * 0 + 0.022], 1)
        return O, O + np.stack([np.sin(th), y * 0, np.cos(th)], 1) * 0.3
    return f


def cap_f(a, c):
    th, t = deg(a), deg(c)
    O = np.tile(A(LEG + 0.004, -0.150, 0.020), (len(a), 1))
    return O, O + np.stack([np.sin(th) * np.cos(t), -np.sin(t), np.cos(th) * np.cos(t)], 1) * 0.3


def heel_f(a, c):
    th = deg(a)
    z = 0.014 + (0.112 - 0.014) * c
    O = np.stack([z * 0 + LEG, z * 0 + 0.030, z], 1)
    return O, O + np.stack([np.sin(th), np.cos(th), z * 0], 1) * 0.3


FOOT = [Plate(toe_f(y0, y1), foot, (-108, -54, 0, 54, 108), (0, 1.0), (4.5, 0.10), "aAB", 0.014 - 0.004 * i, None) for i, (y0, y1) in enumerate(((0.006, -0.066), (-0.050, -0.112), (-0.096, -0.158)))] + \
       [Plate(cap_f, foot, (-108, -54, 0, 54, 108), (0, 38, 78), (4.5, 4.0), "aAB", 0.002, None), Plate(heel_f, foot, (-96, -48, 0, 48, 96), (0, 1.0), (4.5, 0.08), "aAB", 0.004, None)]


def sabaton():
    return armour("sabaton", FOOT)


def boot():
    """The leather under the plates of the foot, up to the greave."""
    n = 10
    line = np.array([(0.020, 0.215), (0.018, 0.150), (0.004, 0.100), (-0.060, 0.050), (-0.150, 0.030), (-0.235, 0.022)], F)
    tilt = deg(np.array([0, 8, 40, 80, 90, 90], F))
    O, D = [], []
    for (y, z), t in zip(line, tilt):
        f = A(0, -np.cos(t), np.sin(t))
        for i in range(n):
            a = 2 * np.pi * i / n + np.pi
            O.append((LEG + 0.002, y, z)), D.append(np.cos(a) * f + np.sin(a) * A(1, 0, 0))
    q = b.sheet(len(line), n, True).tolist()
    O.append((LEG + 0.003, -0.235, 0.022)), D.append((0.0, -1, 0.0))
    e = (len(line) - 1) * n
    q += [[e + i, e + (i + 1) % n, len(O) - 1, len(O) - 1] for i in range(n)]
    p = b.Piece("boot", O, D, q)
    p.seams = {(r * n, (r + 1) * n) for r in range(len(line) - 1)}
    f = lambda P: np.minimum(shin(P) + 0.010, foot(P) + 0.004)                                     # noqa: E731
    return p, lambda p: b.cast(p, f, 0.30)


def sole():
    p, put = bv.sole()
    k = A(1.12, 1.02, 1.30)

    def out(p):
        put(p)
        m = A(bv.FX, -0.06, 0)
        p.P = (p.P - m) * k + A(LEG + 0.003, -0.072, -0.006)
        return p
    return p, out


def hose():
    """Mail down to the knee."""
    form = lambda P: s.smin(s.tube(b.mirror(P), [(0.150, 0.004, 1.16), (0.170, 0.0, 1.00), (LEG, -0.006, 0.84), (LEG, -0.010, 0.64)], [0.160, 0.158, 0.132, 0.108], 14)[0], s.ell(P, (0, 0.0, 1.17), (0.300, 0.190, 0.130)), 0.05)     # noqa: E731
    p, put, _ = cl.trousers(form, (1.215, 1.130), (0.980, 0.860, 0.750, 0.680, 0.610), 1.000, lambda z: (LEG if z < 0.9 else 0.168, -0.004), 7, "hose")

    def out(p):
        put(p)
        P = p.P
        h = 0.007 * (s.noise(P * A(1, 1, 0.5), 16, 5) - 0.5) + cl.drawn(np.stack([np.arctan2(P[:, 0] - LEG, -P[:, 1]) * 0.12, P[:, 2]], 1), [((-0.2, 0.75), (0.0, 0.735), (0.2, 0.75)), ((-0.2, 0.80), (0.0, 0.785), (0.2, 0.80))], 0.016, 0.008)
        p.P = P + s.unit(p.D) * h[:, None]
        return p
    return p, out


# ---------------------------------------------------------------- mail, belt, straps, rivets
def coat():
    def f(i, j):
        z = np.interp(i, np.arange(6), (1.180, 1.330, 1.480, 1.640, 1.780, 1.900))
        fi = np.pi * j / 6
        O = np.stack([z * 0, z * 0, np.minimum(z, 1.72)], 1)
        return O.astype(F), np.stack([0.4 * np.sin(fi), -0.26 * np.cos(fi), z], 1).astype(F)
    p = cl.loft("coat", f, 6, 7)
    return p, lambda p: b.cast(p, lambda P: chest(P) + 0.018 + 0.030 * s.step(1.56, 1.46, P[:, 2]), 0.6)


def collar():
    """A standing collar of mail, folded over at the top."""
    n = 14
    a = 2 * np.pi * np.arange(n) / n
    sec = ((0.216, 1.838), (0.156, 1.912), (0.134, 1.966), (0.122, 1.978), (0.108, 1.962), (0.104, 1.900))
    P = np.array([(r * np.sin(t) * 1.02, 0.016 - r * np.cos(t) * 0.94, z - 0.018 * np.cos(t) * (z > 1.9) + 0.040 * (1 - np.cos(t)) / 2 * (z < 1.85)) for r, z in sec for t in a], F)
    O = np.array([(0, 0.016, 1.88) for _ in range(len(P))], F)
    p = b.Piece("collar", O, P - O, b.sheet(len(sec), n, True))
    p.seams = {((r * n + n // 2), ((r + 1) * n + n // 2)) for r in range(len(sec) - 1)}
    p.P = P
    return p, lambda q: q


def over(P):
    return girth(P) - 0.036


def belt():
    pts, d = hoop(over, 1.252, 0.0, 22, 0.0)
    return cl.band("belt", pts, d, 0.046, 0.015, (0,)), lambda q: q


def buckle():
    pts, d = hoop(over, 1.252, 0.0, 22, 0.0)
    c, n = pts[0] + d[0] * 0.012, d[0]
    R = np.stack([A(1, 0, 0), A(0, 0, 1), n])
    ps = [frame_("buckle", 0.043, 0.041, 0.0105, 0.018, c, R), rod("tongue", c + A(-0.046, -0.012, 0), c + A(0.048, -0.017, 0), 0.0080, 0.0062)]
    return b.join(ps, "buckle"), lambda q: q


def straps():
    """What holds breast to back: a strap over each shoulder and two down the side."""
    ps = []
    P0, N0, _ = BREAST.spot(A(0.60), A(0.84))
    P1, N1, _ = BACK.spot(A(0.62), A(0.84))
    top = np.array([P0[0], P0[0] + A(0.004, 0.030, 0.052), (P0[0] + P1[0]) / 2 + A(0.010, 0, 0.090), P1[0] + A(0.004, -0.030, 0.056), P1[0]], F)
    up = np.array([N0[0], (N0[0] + A(0.1, 0, 1)) / 2, A(0.15, 0, 1), (N1[0] + A(0.1, 0, 1)) / 2, N1[0]], F)
    ps.append(cl.band("strap", top, up, 0.024, 0.009, (0,), closed=False))
    for z in (1.525, 1.612):
        a = np.array([66, 80, 93, 106, 119], F)
        O = np.stack([a * 0, a * 0, a * 0 + z], 1).astype(F)
        D = np.stack([np.sin(deg(a)), -np.cos(deg(a)) * 0.62, a * 0], 1).astype(F)
        r = b.reach(chest, O, s.unit(D), 0.6)
        P = O + s.unit(D) * r[:, None]
        N = s.unit(s.grad(chest, P, 0.004))
        ps.append(cl.band("strap", P + N * np.array([0.0145, 0.010, 0.006, 0.010, 0.0145], F)[:, None], N, 0.0165, 0.0085, (0,), closed=False))
    p = b.join(ps, "strap")
    return p, lambda q: q


def calfstraps():
    ps = []
    for z in (0.560, 0.330):
        a = np.array([80, 113, 146, 180, 214, 247, 280], F)
        c = np.full(7, (0.672 - z) / (0.672 - 0.150), F)
        P, N, _ = GREAVE[1].spot(a - 180, (c - 0.10) / 0.86, np.full(7, 0.013, F))
        P[[0, 6]] = GREAVE[0].spot(A(80, -80), c[:2], np.full(2, 0.016, F))[0]
        ps.append(cl.band("calfstrap", P, N, 0.0165, 0.0085, (0,), closed=False))
    p = b.join(ps, "calfstrap")
    return p, lambda q: q


def dome(c, n, r, k=6):
    """A rivet's head."""
    M = s.frame(n, (0.3, 0.2, 1))
    t = 2 * np.pi * np.arange(k) / k
    rg = lambda q, z: c + (np.cos(t)[:, None] * M[1] + np.sin(t)[:, None] * M[2]) * r * q + n * r * z               # noqa: E731
    P = np.concatenate([rg(1.0, -0.15), rg(0.80, 0.42), [c + n * r * 0.66]]).astype(F)
    q = b.sheet(2, k, True).tolist() + [[k + i, k + (i + 1) % k, 2 * k, 2 * k] for i in range(k)]
    p = b.Piece("rivet", np.tile(c - n * r, (len(P), 1)), P - (c - n * r), q)
    p.P = P
    return cl.outward(p)


def rivets_of(kind):
    """Where plates and straps are riveted. kind: the bone they go with."""
    L = []

    def on(pl, a, c, r=0.0085, h=None):
        P, N, _ = pl.spot(A(*np.atleast_1d(a)), A(*np.atleast_1d(c)), h)
        L.extend((p, n, r) for p, n in zip(P, N))
    if kind == "chest":
        on(BREAST, 0.60, 0.84, 0.0095, A(THICK + 0.008)), on(BACK, 0.62, 0.84, 0.0095, A(THICK + 0.008))
        for z in (1.525, 1.612):
            for f, a in ((BREAST, 70), (BACK, 65)):
                D = s.unit(A(np.sin(deg(a)), (-1 if f is BREAST else 1) * np.cos(deg(a)) * 0.62, 0))
                O = A(0, 0, z)
                q = O + D * b.reach(chest, O[None], D[None], 0.6)[0]
                n = s.unit(s.grad(chest, q[None], 0.004))[0]
                L.append((q + n * 0.0215, n, 0.0075))
    if kind == "upperarm":
        on(PAULDRON[1], (-84, 84), (37, 37)), on(PAULDRON[2], (-88, 88), (57, 57))
    if kind == "lowerarm":
        for x in (0.905, 1.062):
            on(VAMBRACE[0], (80, -80), [(x - 0.842) / (1.146 - 0.842)] * 2, 0.0080, A(0.0225, 0.0225))
    if kind == "lowerleg":
        for z in (0.560, 0.330):
            on(GREAVE[0], (80, -80), [(0.672 - z) / (0.672 - 0.150)] * 2, 0.0085, A(0.0245, 0.0245))
    return L


def rivets(name, kind):
    def f():
        p = b.join([dome(c, n, r) for c, n, r in rivets_of(kind)], name)
        return p, lambda q: q
    return f


# ================================================================ the head
HEAD = hd.Head(
    neck=((0, 0.075, -0.20), (0, 0.110, -0.95)), neck_r=(0.232, 0.262), sterno=0.044, adam=0.018,
    skull=((0, 0.045, 0.150), (0.330, 0.415, 0.318)), forehead=((0, -0.105, 0.140), (0.268, 0.285, 0.215)),
    glabella=(-0.386, 0.054), brow=((0.055, -0.386, 0.066), (0.130, -0.372, 0.080), (0.210, -0.306, 0.078), (0.266, -0.206, 0.042)), brow_r=(0.036, 0.040, 0.037, 0.030),
    malar=((0.164, -0.276, -0.100), (0.220, -0.214, -0.088), (0.268, -0.102, -0.066), (0.292, 0.010, -0.052)), malar_r=(0.044, 0.042, 0.028, 0.018),
    jaw=((0.244, 0.050, -0.150), (0.244, 0.012, -0.290), (0.186, -0.150, -0.404), (0.078, -0.276, -0.456)), jaw_r=(0.040, 0.047, 0.048, 0.050), mandible=((0, -0.070, -0.255), (0.256, 0.255, 0.204)),
    chin=((0, -0.300, -0.432), (0.096, 0.064, 0.062)), muzzle=((0, -0.250, -0.280), (0.156, 0.146, 0.128)), socket=((0.146, -0.432, 0.002), (0.090, 0.082, 0.050)),
    ridge=((0.040, -0.384), (0.005, -0.386), (-0.050, -0.424), (-0.110, -0.446), (-0.150, -0.460), (-0.172, -0.454), (-0.192, -0.428)),
    nose_w=((0.040, 0.026, 0.080), (0.000, 0.022, 0.064), (-0.050, 0.027, 0.066), (-0.110, 0.030, 0.072), (-0.150, 0.036, 0.068), (-0.192, 0.026, 0.056)),
    tip=((0, -0.446, -0.150), (0.042, 0.036, 0.034)), wing=((0.052, -0.400, -0.158), (0.026, 0.046, 0.032)), hole=((0.0270, -0.434, -0.187), (0.0125, 0.026, 0.0155)),
    eye=(0.134, -0.318, 0.0), r=0.074, wide=57, up=18.2, low=25, tilt=4.0, turn=8.0, fold=6.0, fold_deep=0.009,
    mouth=dict(w=0.134, z=-0.288, smile=0.004, bow=0.006, up=0.026, low=0.036, fat_up=0.0085, fat_low=0.0160), ear=(0.304, 0.055, -0.066))
HANDS = hv.make(meat=1.10, bone=0.95, base=((0.92, -0.345, 0.010), (0.99, -0.115, 0.045), (0.94, 0.120, 0.030), (0.84, 0.335, -0.020)), long=(0.86, 0.96, 0.88, 0.68),
                fat=((0.150, 0.138, 0.124, 0.104), (0.154, 0.142, 0.127, 0.106), (0.147, 0.135, 0.121, 0.101), (0.130, 0.119, 0.106, 0.089)), tfat=(0.205, 0.178, 0.160, 0.122))
WRIST, HAND = A(1.205, 0.0, 1.815), 0.184


def world(P):
    return P * H + AT


def moved(p):
    p.P = world(p.P)
    return p


def hand():
    p, put = hn.hand(HANDS)

    def out(p):
        put(p)
        p.L = p.P
        p.P = p.P * HAND + WRIST
        return p
    return p, out


HZ_AZ, HZ = (0, 24, 42, 56, 66, 74, 80, 92, 100, 130, 180), (0.236, 0.240, 0.214, 0.150, 0.060, -0.030, -0.040, 0.010, -0.060, -0.190, -0.255)
BZ = (0, 9, 16, 24, 32, 42, 55, 68, 80, 88), (-0.362, -0.358, -0.338, -0.270, -0.226, -0.200, -0.165, -0.105, -0.020, 0.030)


def grown(L):
    """Where hair grows on the head's own skin: the scalp behind the hairline, and the beard's ground."""
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -(L[:, 1] - 0.0)))
    w = 0.010 * (s.noise(L, 30, 3) - 0.5) + 0.010 * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
    peak = 0.040 * np.exp(-(az / 10) ** 2)                                                        # drawn back it comes to a point over the brow
    sc = s.step(-0.008, 0.012, L[:, 2] - np.interp(az, HZ_AZ, HZ) + peak + w)
    bd_ = s.step(0.008, -0.016, L[:, 2] - np.interp(az, *BZ) + w) * s.step(90, 82, az) * s.step(-0.03, 0.03, L[:, 2] - np.interp(L[:, 1], (-0.33, -0.20, -0.08, 0.06), (-0.62, -0.52, -0.39, -0.24)) + w)
    return sc.astype(F), bd_.astype(F)


def head():
    p = HEAD.net()

    def put(p):
        HEAD.place(p)
        sc, bd_ = grown(p.P)
        kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
        bd_ = bd_ * s.step(-0.004, -0.014, HEAD.lips(p.P)[1])
        n = b.normals(p.P, p.Q)
        n = n * np.sign((n * p.D).sum(1).mean())
        az = np.arctan2(p.P[:, 0], -p.P[:, 1])
        st = hr.strands(np.mod(az * 5.0, 1.0), p.P[:, 2] * 3, 1)
        X = np.stack([np.abs(p.P[:, 0]), p.P[:, 2]], 1)
        fr = p.P[:, 1] < -0.2
        ln = np.zeros(len(X), F)
        for pts, k in ((((0.000, 0.128), (0.060, 0.140), (0.130, 0.132)), 0.6), (((0.0, 0.158), (0.070, 0.170), (0.140, 0.158)), 0.5), (((0.012, 0.030), (0.020, 0.066), (0.030, 0.094)), 0.45)):      # a brow that has frowned at weather
            q, t = b.near(X, pts)
            ln = np.maximum(ln, k * b.ridge(q, 0.0065) * b.taper(t, 0.2, 0.3) * fr)
        p.P = (p.P + n * (sc * (0.014 + 0.005 * st) + bd_ * (0.018 + 0.0050 * st) - 0.0060 * ln * (1 - sc))[:, None]).astype(F)
        p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
        p.L = p.P
        return moved(p)
    return p, put


def ear():
    """A man's ear drawn out to a point, up and back."""
    p = hd.ear(HEAD, 13, 0.235, 30, 14)
    set_ = p.set
    c = A(*HEAD.M["ear"])

    def put(p):
        set_(p)
        q = p.P - c
        t = np.clip((q[:, 2] + 0.35 * q[:, 1] + 0.010) / 0.13, 0, 1.3)
        p.P = (c + q * np.stack([1 - 0.0 * t, 1 - 0.38 * t ** 1.5, 1 - 0.0 * t], 1) + A(0.140, 0.095, 0.100) * (t ** 1.9)[:, None]).astype(F)
        p.P, p.D = world(p.P), np.tile(A(0.6, 0, 0), (len(p.P), 1))
        return p
    return p, put


def lid():
    return hd.lid(HEAD), moved


def eye():
    def put(p):
        p.P = HEAD.c + s.unit(p.P - HEAD.c) * HEAD.r
        return moved(p)
    return hd.ball(HEAD, 14), put


def teeth():
    """Two rows on their gums, the tongue, and the tusks that stand up out of the lower jaw over the lip."""
    ps = []
    for up in (True, False):
        a = np.linspace(-1, 1, 9)
        x = 0.098 * np.sin(a * 1.25) / np.sin(1.25)
        y = np.interp(np.abs(x), HEAD.mx, HEAD.my) + 0.032 + 0.05 * (a ** 2) * 0.6
        z = HEAD.mo["z"] + (-0.013 if up else -0.012)
        sg = 1 if up else -1
        rows = [(0.012, 0.0), (0.0, 0.0), (-0.002, 0.030), (0.010, 0.045)]
        P = np.concatenate([np.stack([x, y + dy, z + sg * dz + 0 * x], 1) for dy, dz in rows]).astype(F)
        p = b.Piece("teeth", P + A(0, 0.05, 0), np.tile(A(0, -1, 0), (len(P), 1)), b.sheet(4, 9), at=dict(row=np.repeat(np.arange(4.0), 9), a=np.tile(a, 4), low=np.full(36, float(not up), F)))
        p.P = P
        ps.append(cl.outward(p))
    a = np.linspace(-1, 1, 5)
    P = np.array([(0.060 * u * (1 - 0.25 * v), -0.300 + 0.05 * v ** 2 + 0.16 * (1 - v), HEAD.mo["z"] - 0.018 - 0.012 * u * u + 0.004 * v) for v in (0.0, 0.5, 1.0) for u in a], F)
    p = b.Piece("tongue", P - A(0, 0, 0.05), np.tile(A(0, 0, 1), (len(P), 1)), b.sheet(3, 5), at=dict(row=np.full(15, 9.0, F), a=np.tile(a, 3), low=np.ones(15, F)))
    p.P = P
    ps.append(cl.outward(p))
    for sg in (-1, 1):
        x = 0.099
        y = float(np.interp(x, HEAD.mx, HEAD.my))
        z = HEAD.mo["z"]
        h = b.horn([(sg * x, y + 0.012, z - 0.030), (sg * x * 1.04, y - 0.034, z + 0.002), (sg * x * 1.14, y - 0.050, z + 0.050), (sg * x * 1.16, y - 0.040, z + 0.104)], [0.0210, 0.0235, 0.0180, 0.0012], (0, -1, 0), 7, 4)
        h.at = dict(row=np.full(len(h.O), 20.0, F) + h.at["u"], a=np.zeros(len(h.O), F), low=np.ones(len(h.O), F), side=np.ones(len(h.O), F))
        ps.append(h)
    p = b.join(ps, "teeth")

    def put(p):
        r, a = p.at["row"], p.at["a"]
        k = np.abs(np.mod(a * 4.0, 1.0) - 0.5)
        p.L = p.P.copy()
        p.P = world(p.P + A(0, 1, 0) * (0.004 * s.step(0.40, 0.5, k) * (r < 2.2))[:, None])
        return p
    return p, put


# ---------------------------------------------------------------- hair drawn back to a tie, and the beard
TIE, TIE_WAY = A(0, 0.448, 0.300), s.unit(A(0, 0.80, 0.60))


def drawn_back(L, start, wide, thick, tone, h, rows=5, lift=0.0, bow=0.0):
    """One lock from a spot on the scalp (a way out of the head) over it to the tie."""
    o = A(0, 0.03, 0.10)
    d0, d1 = s.unit(A(*start)), s.unit(TIE - o)
    w = np.arccos(np.clip(d0 @ d1, -1, 1))
    t = np.linspace(0, 0.94, 6)
    d = (np.sin((1 - t) * w)[:, None] * d0 + np.sin(t * w)[:, None] * d1) / np.sin(w)
    d = s.unit(d + np.cross(d0, d1) * (bow * np.sin(np.pi * t))[:, None]).astype(F)
    O = np.tile(o, (6, 1))
    P = O + d * b.reach(HEAD.bone, O, d, 0.9)[:, None]
    N = s.unit(s.grad(HEAD.bone, P, 0.01))
    k = np.interp(t, (0, 0.18, 0.6, 0.94), (0.004, 0.026 + lift, 0.030 + lift * 0.6, 0.036)) + h
    L.add(P + N * k[:, None].astype(F), N, wide, thick, rows, tone=tone, root=0.80, point=0.30)


def mane():
    L = hr.Locks("hair", 5)
    rng = np.random.default_rng(23)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731

    def way(az, z):
        a = deg(az)
        return (np.sin(a) * 0.9, -np.cos(a), z)
    for sg in (-1, 1):                                                                            # up from the nape and from behind the ears
        for az, z, w in ((112, -0.42, 0.058), (134, -0.72, 0.066), (156, -0.86, 0.060)):
            drawn_back(L, way((az + j(2)) * sg, z), w, 0.024, -0.12 + j(0.05), 0.0, 4)
        for az, z, w, bow in ((76, -0.16, 0.050, -0.03), (70, 0.16, 0.060, -0.04), (58, 0.42, 0.070, -0.03)):       # the temples and the sides
            drawn_back(L, way((az + j(2)) * sg, z), w + j(0.005), 0.026, -0.02 + j(0.05), 0.004, 5, 0.006, bow * sg)
    for az, z, w, up in ((-37, 0.50, 0.078, 0.010), (-13, 0.47, 0.066, 0.016), (9, 0.46, 0.082, 0.020), (34, 0.50, 0.070, 0.008)):      # off the forehead
        drawn_back(L, way(az, z), w, 0.030, 0.10 + j(0.05), 0.0, 6, up * 0.7, j(0.03))
    for az, z, bow in ((-24, 0.62, 0.05), (22, 0.70, -0.06)):                                     # two thin ones over them
        drawn_back(L, way(az, z), 0.030, 0.018, 0.08, 0.034, 5, 0.012, bow)
    for k, (x, w, ln, out) in enumerate(((0.0, 0.066, 0.50, 0.085), (-0.042, 0.046, 0.43, 0.060), (0.045, 0.048, 0.46, 0.066), (-0.016, 0.040, 0.36, 0.110), (0.022, 0.036, 0.40, 0.116))):      # the tail
        a = TIE + TIE_WAY * 0.010 + A(x * 0.4, 0, 0)
        P = np.array([a, a + TIE_WAY * out + A(x * 0.6, 0, 0.012), a + A(x * 1.0, out * 1.25, -ln * 0.36), a + A(x * 0.9 + j(0.008), out * 0.90, -ln * 0.74), a + A(x * 0.4 + j(0.01), out * 0.55, -ln)], F)
        T = s.unit(np.gradient(P, axis=0))
        N = s.unit(np.cross(np.tile(A(1, 0, 0), (5, 1)), T))
        N = N * np.where(N[:, 1:2] < 0, -1, 1)
        L.add(P, N + A(x * 3, 0, 0), w, 0.030, 5, tone=0.05 + j(0.08), root=0.42)
    return L


def tie():
    M = s.frame(TIE_WAY, (1, 0, 0))
    a = 2 * np.pi * np.arange(10) / 10
    p = b.ringed(TIE + TIE_WAY * 0.012 + (np.cos(a)[:, None] * M[1] * 1.15 + np.sin(a)[:, None] * M[2]) * 0.056, 5, 0.019, name="tie")

    def put(p):
        p.O = world(p.O)
        return moved(p)
    p.O, p.D = p.O, p.D
    return p, put


def beard():
    """Full, down on the collar, drawn to a point; the moustache falls over the corners of the mouth, behind the tusks."""
    L = hr.Locks("beard")
    rng = np.random.default_rng(9)
    f = HEAD.bone
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    Q = lambda pts: np.array(pts, F)                                                              # noqa: E731
    for sg in (-1, 1):
        for az, z0, z1, w, out in ((80, -0.095, -0.340, 0.056, 0.026), (68, -0.170, -0.450, 0.066, 0.032), (54, -0.225, -0.540, 0.070, 0.036), (39, -0.275, -0.610, 0.068, 0.036)):
            q = Q([(az * sg, z0), ((az - 1) * sg, b.lerp(z0, z1, 0.4)), ((az - 5) * sg, b.lerp(z0, z1, 0.72)), ((az - 13 + j(2)) * sg, min(z1, -0.44))])
            P, N = hr.over(f, q[:, 0], q[:, 1], (0.006, out, out + 0.008, 0.030))
            P[3] = P[2] * A(0.80, 0.92, 1) + A(0, -0.006, 0) + A(0, 0, z1 - P[2][2])
            L.add(P, N, w, 0.026, 5, tone=-0.06 + j(0.05))
    for i, (x, y, w, lo) in enumerate(((-0.112, -0.262, 0.056, -0.72), (0.112, -0.262, 0.056, -0.70), (-0.066, -0.306, 0.056, -0.80), (0.068, -0.306, 0.054, -0.82), (0.0, -0.330, 0.058, -0.86), (-0.034, -0.348, 0.036, -0.74), (0.038, -0.346, 0.034, -0.77))):
        P = Q([(x, y + 0.010, -0.380), (x * 1.06, y - 0.034, -0.450), (x * 0.92, y - 0.036, -0.575), (x * 0.42 + j(0.008), y - 0.004 + 0.012 * (i > 4), lo + j(0.01))])
        N = s.unit(np.stack([P[:, 0] * 2.0, P[:, 0] * 0 - 1, P[:, 0] * 0 - 0.10], 1))
        L.add(P, N, w, 0.030, 5, tone=0.04 + 0.12 * (i > 4) + j(0.03))
    for sg in (-1, 1):
        for k, (dz, w, l) in enumerate(((0.000, 0.0230, 1.0), (0.015, 0.0180, 0.78))):
            x = A(0.006, 0.054, 0.108, 0.150) * F(l)
            z = A(-0.226, -0.238, -0.262, -0.330 + 0.050 * k) + F(dz)
            y = np.interp(x, HEAD.mx, HEAD.my) - A(0.022, 0.034, 0.030, 0.016)
            P = np.stack([x * sg, y, z], 1)
            N = s.unit(np.stack([x * 1.6 * sg, x * 0 - 1, x * 0 + 0.20], 1))
            L.add(P, N, w, 0.018, 5, tone=0.12, root=0.8)
    return L


def brows():
    L = hr.Locks("brow", 1)
    f = HEAD.bone
    for sg in (-1, 1):
        for x0, x1, z0, z1, w in ((0.042, 0.118, 0.082, 0.098, 0.0165), (0.080, 0.170, 0.090, 0.110, 0.0165), (0.130, 0.214, 0.096, 0.104, 0.0140), (0.170, 0.246, 0.104, 0.074, 0.0105)):
            x = np.linspace(x0, x1, 4)
            z = b.lerp(z0, z1, np.linspace(0, 1, 4)) + 0.004 * np.sin(np.linspace(0, np.pi, 4))
            y = hd.front(f, np.stack([x, z], 1))
            P = np.stack([x * sg, y - 0.003, z], 1).astype(F)
            L.add(P, s.unit(s.grad(f, P, 0.008)), w, 0.0115, 3, tone=0.0, root=0.7)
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


# ================================================================ the axe: along the hand's own socket
AXE_AT, AXE_X = A(-1.391, 0.0, 1.735), s.unit(A(0.125, -0.930, 0.345))
_b = A(0.876, 0.358, 0.321)
AXE_Y = s.unit(_b - AXE_X * (_b @ AXE_X))
AXE_R = np.stack([AXE_X, AXE_Y, np.cross(AXE_X, AXE_Y)]).astype(F)                              # rows: along the haft (0 in the fist), out along the blades, through them
HEAD_X = 1.14


def axed(p):
    """A piece given in the axe's own measure."""
    p.L = p.P.copy()
    p.P = (p.P @ AXE_R + AXE_AT).astype(F)
    p.O, p.D = (p.O @ AXE_R + AXE_AT).astype(F), (p.D @ AXE_R).astype(F)
    return p


def haft():
    ps = [rod("haft", (-0.52, 0, 0), (1.10, 0, 0), 0.0225, 0.0225, 8, False, up=(0, 1, 0)), rod("grip", (-0.180, 0, 0), (0.215, 0, 0), 0.0268, 0.0268, 8, False, up=(0, 1, 0)),
          rod("butt", (-0.565, 0, 0), (-0.500, 0, 0), 0.0300, 0.0370, 8, True, up=(0, 1, 0)), rod("collar", (0.985, 0, 0), (1.030, 0, 0), 0.0330, 0.0330, 8, True, up=(0, 1, 0))]
    for i, q in enumerate(ps):
        q.at["part"] = np.full(len(q.O), i, F)
    p = b.join(ps, "haft")
    n, sm = 0, set()
    for i, q in enumerate(ps):                                                                    # each unrolled along one line, its ends apart
        sm.add((n, n + 8))
        if i >= 2:
            sm |= {(n + r * 8 + k, n + r * 8 + (k + 1) % 8) for r in (0, 1) for k in range(8)}
        n += len(q.O)
    p.seams = {tuple(sorted(e)) for e in sm}
    return p, axed


def blade_net(sg):
    """One blade: two cheeks that thin toward the edge, the ground edge itself apart, and the ends."""
    be = np.linspace(-1, 1, 8)
    fa = (0.0, 0.42, 0.80, 1.0)
    th = (0.0270, 0.0235, 0.0175, 0.0012)

    def spot(a, c):
        root = np.stack([c * 0.082, c * 0 + 0.040], 1)
        an = deg(c * 58)
        edge = np.stack([0.372 * np.sin(an), 0.012 + 0.350 * np.cos(an)], 1)
        q = root + (edge - root) * a[:, None]
        q[:, 0] *= 1 - 0.34 * np.sin(np.pi * np.clip(a, 0, 1)) * np.abs(c) ** 1.5
        return q
    ps = []
    for side in (-1, 1):
        for i0, i1 in ((0, 3), (2, 4)):                                                           # cheek, edge
            a = np.repeat(np.array(fa[i0:i1]), len(be))
            c = np.tile(be, i1 - i0)
            t = np.repeat(np.array(th[i0:i1]), len(be))
            q = spot(a, c)
            P = np.stack([HEAD_X + q[:, 0], sg * q[:, 1], side * t], 1).astype(F)
            p = b.Piece("blade", P - A(0, 0, side * 0.02), np.tile(A(0, 0, side), (len(P), 1)), b.sheet(i1 - i0, len(be)), at=dict(part=np.full(len(P), float(i0 > 0), F), a=a, c=c))
            p.P = P
            ps.append(cl.outward(p))
    for c in (-1.0, 1.0):
        a = np.array(fa)
        q = spot(a, a * 0 + c)
        P = np.concatenate([np.stack([HEAD_X + q[:, 0], sg * q[:, 1], sd * np.array(th)], 1) for sd in (-1, 1)]).astype(F)
        p = b.Piece("blade", P - A(c * 0.02, 0, 0), np.tile(A(c, 0, 0), (len(P), 1)), b.sheet(2, 4), at=dict(part=np.full(8, 2.0, F), a=np.tile(a, 2), c=np.full(8, c, F)))
        p.P = P
        ps.append(cl.outward(p))
    return ps


def blades():
    return b.join(blade_net(1) + blade_net(-1), "blade"), axed


def axehead():
    eye_ = slab((HEAD_X, 0, 0), (0.108, 0.052, 0.046), None, 0.24)
    cap = b.horn([(HEAD_X + 0.100, 0, 0), (HEAD_X + 0.150, 0, 0), (HEAD_X + 0.262, 0, 0)], [0.038, 0.026, 0.0012], (0, 1, 0), 6, 2)
    ps = [eye_, cap] + [dome(A(HEAD_X + x, 0, z * 0.046), A(0, 0, z), 0.012) for x in (-0.055, 0.055) for z in (-1.0, 1.0)]
    for i, q in enumerate(ps):
        q.at = dict(side=np.ones(len(q.O), F), part=np.full(len(q.O), min(i, 2), F))
    return b.join(ps, "axehead"), axed


# ================================================================ the list
PARTS = dict(
    head=(head, "whole", 3, dict(dense=2.9, full=True)), ear=(ear, "mirror", 2, dict(dense=1.7)), lid=(lid, "mirror", 2, dict(dense=2.4)), eye=(eye, "mirror", 2, dict(dense=2.8)), teeth=(teeth, "one", 2, dict(dense=1.4)),
    hand=(hand, "mirror", 3, dict(dense=2.0)), arm=(arm, "mirror", 3, dict(dense=1.0)),
    cuirass=(cuirass, "whole", 3, dict(dense=1.10)), bands=(bands, "whole", 3, dict(dense=0.85)), tasset_mid=(tassets_mid, "one", 3, dict(dense=0.90)), tasset=(tassets, "mirror", 3, dict(dense=0.95)),
    pauldron=(pauldron, "mirror", 3, dict(dense=1.05)), top=(shoulder_top, "mirror", 3, dict(dense=0.95)), spike=(spikes, "mirror", 0, dict(dense=0.9, hard=True)), vambrace=(vambrace, "mirror", 3, dict(dense=1.05)), greave=(greave, "mirror", 3, dict(dense=0.95)), knee=(kneecap, "mirror", 3, dict(dense=1.0)), sabaton=(sabaton, "mirror", 3, dict(dense=0.85)),
    boot=(boot, "mirror", 2, dict(dense=0.5)), sole=(sole, "mirror", 1, dict(dense=0.45, hard=True)), hose=(hose, "whole", 3, dict(dense=0.70)), coat=(coat, "whole", 2, dict(dense=0.55)), collar=(collar, "one", 2, dict(dense=0.9)), sleeve=(sleeve, "mirror", 3, dict(dense=0.8)),
    belt=(belt, "one", 2, dict(dense=0.9)), buckle=(buckle, "one", 0, dict(dense=1.6, hard=True)), strap=(straps, "mirror", 2, dict(dense=0.9)), armstrap=(armstraps, "mirror", 2, dict(dense=0.9)), calfstrap=(calfstraps, "mirror", 2, dict(dense=0.8)),
    rivet=(rivets("rivet", "chest"), "mirror", 1, dict(dense=0.8)), rivet_a=(rivets("rivet_a", "upperarm"), "mirror", 1, dict(dense=0.8)), rivet_f=(rivets("rivet_f", "lowerarm"), "mirror", 1, dict(dense=0.8)), rivet_l=(rivets("rivet_l", "lowerleg"), "mirror", 1, dict(dense=0.8)),
    haft=(haft, "one", 3, dict(dense=0.8)), blade=(blades, "one", 2, dict(dense=0.95, hard=True)), axehead=(axehead, "one", 0, dict(dense=1.0, hard=True)), tie=(tie, "one", 1, dict(dense=0.8)),
    hair=(tufts(mane), "one", 2, dict(dense=1.5, strips=5, strip=(0.070, 0.26), group="soft")), beard=(tufts(beard), "one", 2, dict(dense=1.6, strips=3, strip=(0.048, 0.16), group="soft")), brow=(tufts(brows), "one", 2, dict(dense=1.8, strips=1, strip=(0.034, 0.10), group="soft")),
)

# ================================================================ paint
SKIN, WARM = ("#335226", "#6f9c45", "#abc96d"), "#b9844a"
HAIR = ("#130e0c", "#33251f", "#74574a")
PLATE, TRIM, STEEL, MAIL = ("#24193c", "#5d4790", "#a893d8"), ("#4d3414", "#c0973f", "#ffe9a8"), ("#3f4350", "#9aa0b2", "#f2f5fb"), ("#17171c", "#4a4c58", "#9a9dae")
LEATHER, GRIP, WOOD = ("#29150e", "#653a21", "#a86d3e"), ("#24140e", "#553222", "#8d5c3c"), ("#40210f", "#85502a", "#c08850")
IVORY = ("#8a7448", "#e6d7ae", "#fffaea")
PLATED = ("top", "cuirass", "bands", "tasset", "tasset_mid", "pauldron", "vambrace", "greave", "knee", "sabaton")
BRASSED = {"top": (0,), "cuirass": (0, 1), "tasset": range(6), "tasset_mid": range(4), "pauldron": (0, 2), "vambrace": (0,), "greave": (0,), "knee": (0,)}


def mail(k, P, u, v):
    """Rings through rings: the pattern in the paint, the light on it in the bump."""
    c = k.three(MAIL, 9, 0.10, 0.16, 0.5, 0.7, 0.75, 6)
    f = 34.0
    x, y = u * f, v * f
    y = y + 0.5 * (np.floor(x) % 2)
    p, q = np.mod(x, 1) - 0.5, np.mod(y, 1) - 0.5
    r = np.hypot(p, q)
    ring = np.exp(-((r - 0.33) / 0.10) ** 2)
    c = pt.over(c, MAIL[2], 0.55 * ring * k.ao)
    c = pt.over(c, "#0e0e13", 0.75 * s.step(0.24, 0.08, r) + 0.45 * s.step(0.46, 0.60, r))
    bump = np.stack([p, q], 1) / np.maximum(r, 0.05)[:, None] * ((r - 0.33) / 0.10 * ring * 0.55)[:, None]
    return c, 0.42 + 0.30 * (1 - ring), 0.75 * ring + 0.15, bump.astype(F)


def enamel(k, P, N, at, brass, seed=0, studs=False):
    """Purple enamel on steel: hard, clean and smooth, rubbed to the metal on its rims, scratched, edged in brass."""
    n = len(P)
    e, h = at["e"], at["h"] / THICK
    c = k.three(PLATE, 4, 0.08, 0.17, 0.30, 0.45, 0.62, seed, 0.20)
    rough = 0.33 + 0.07 * pt.wander(P, 9, seed + 2) + 0.12 * k.dent
    metal = np.full(n, 0.42, F)
    scr = s.step(0.80, 0.86, s.noise(P @ s.rot((0.3, 1, 0.2), 35).T, (90, 9, 24), seed + 6)) * s.step(0.42, 0.62, s.noise(P, 6, seed + 8))
    c = pt.over(c, "#c4b5ea", 0.24 * scr)
    rough = rough + 0.15 * scr
    grime = s.step(0.45, 0.75, s.noise(P, 8, seed + 11)) * np.clip(1.25 * (1 - k.ao), 0, 1)
    c = pt.over(c, "#1c1626", 0.45 * grime)
    rough = rough + 0.22 * grime
    wear = s.step(0.0105, 0.0040, e) * (0.45 + 0.75 * s.noise(P, 30, seed + 3))
    c = pt.over(c, "#d6d2e6", np.clip(0.80 * wear, 0, 1))
    metal = metal + 0.45 * np.clip(wear, 0, 1)
    if brass.any():
        t = s.step(0.0215, 0.0190, e) * brass
        q = k.three(TRIM, 14, 0.12, 0.20, 0.7, 0.7, 0.8, seed + 1)
        q = pt.over(q, TRIM[2], 0.55 * s.step(0.0080, 0.0045, e))
        c = pt.mix(c, q, t)
        rough = rough + (0.30 - rough) * t
        metal = metal + (0.92 - metal) * t
        c = pt.over(c, "#150d22", 0.75 * pt.line(e - 0.0238, 0.0022) * brass)                       # where the brass is let in
    if studs:                                                                                     # a brass stud in the middle of each plate of the skirt: painted, for as solid heads the freeze drew them as black dots
        low = at["mz"] < 1.05
        u, v = at["a"] * 0.155, (at["b"] - np.where(low, 0.62, 0.58)) * np.where(low, 0.175, 0.170)
        d = np.hypot(u, v)
        q = k.three(TRIM, 14, 0.05, 0.10, 0.3, 0.3, 0.5, 3)
        q = pt.over(pt.over(q, TRIM[0], 0.55 * s.step(0.000, 0.010, v)), TRIM[2], 0.85 * s.step(0.0075, 0.0020, np.hypot(u + 0.002, v + 0.0045)))
        t = s.step(0.0140, 0.0118, d)
        c = pt.over(c, "#1d1430", 0.55 * s.step(0.0195, 0.0140, np.hypot(u, v - 0.003)))
        c, rough, metal = pt.mix(c, q, t), rough + (0.32 - rough) * t, metal + (0.88 - metal) * t
    side = s.step(0.60, 0.30, h)                                                                   # the edge and the underside are bare dark steel
    c = pt.over(c, "#3a3548", 0.75 * side)
    return c, np.clip(rough, 0.18, 0.95), np.clip(metal, 0, 1), k.grain(1, 0.018)


def paint(name, P, N, at):
    n = len(P)
    zero = np.zeros(n, F)
    if name == "eye":
        g = s.unit(P - world(HEAD.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ HEAD.T.T
        c = pt.iris(dict(gaze=at["gaze"], ex=g[:, 0], ez=g[:, 2]), ("#f1e6cf", "#d6921c", "#5d2f08", "#ffd65c", 30.0, 12.0))
        return c, np.full(n, 0.10, F), zero, None
    k = pt.Look(P, N, at)
    if name in PLATED:
        i = np.round(at["k"]).astype(int)
        return enamel(k, P, N, at, np.isin(i, list(BRASSED.get(name, ()))).astype(F), dict(cuirass=1, bands=2, tasset=3, tasset_mid=4, pauldron=5, vambrace=6, greave=7, knee=8, sabaton=9, top=10)[name], studs=name.startswith("tasset"))
    if name in ("coat", "collar", "sleeve", "hose"):
        a = np.arctan2(P[:, 0] - (np.sign(P[:, 0]) * LEG if name == "hose" else 0), P[:, 1])
        u, v = {"coat": (a * 0.30, P[:, 2]), "collar": (a * 0.15, P[:, 2] + 0.6 * np.hypot(P[:, 0], P[:, 1])), "hose": (a * 0.13, P[:, 2]), "sleeve": (np.arctan2(P[:, 1], P[:, 2] - 1.815) * 0.14, np.abs(P[:, 0]))}[name]
        return mail(k, P, u, v)
    if name in ("belt", "strap", "armstrap", "calfstrap", "boot"):
        c, rough, bump = bv.hide(k, LEATHER if name != "boot" else ("#170d09", "#38241a", "#6e4c36"), 0.6, dict(belt=1, strap=2, armstrap=3, calfstrap=4, boot=5)[name], 11)
        if "across" in at:
            x = {"belt": np.arctan2(P[:, 0], P[:, 1]) / 6.283 * 90, "strap": P[:, 1] * 60, "armstrap": np.arctan2(P[:, 1], P[:, 2] - 1.815) * 7, "calfstrap": np.arctan2(np.abs(P[:, 0]) - LEG, P[:, 1]) * 7}[name]
            c = pt.over(c, "#d6ab72", 0.72 * pt.line(np.abs(at["across"]) - 0.70, 0.075) * pt.dashes(x, 1.0) * (at["h"] > 0.8))
        return c, rough, zero, bump
    if name == "sole":
        return k.three(("#120b08", "#2c1e17", "#54402f"), 14, 0.14), np.full(n, 0.80, F), zero, None
    if name in ("rivet", "rivet_a", "rivet_f", "rivet_l", "tie"):
        c = k.three(TRIM, 20, 0.08, 0.22, 0.6, 0.6, 0.7, 3)
        return c, np.full(n, 0.30, F), np.full(n, 0.92, F), None
    if name in ("buckle", "spike"):
        c = k.three(STEEL, 16, 0.12, 0.20, 0.6, 0.7, 0.7, 4)
        if name == "spike":
            c = pt.over(c, STEEL[2], 0.45 * s.step(0.55, 1.0, at["u"]))
            c = pt.mix(c, k.three(TRIM, 14, 0.10, 0.2, 0.6, 0.6, 0.7, 2), (at["u"] < -0.5).astype(F))
        return c, np.full(n, 0.30, F) + 0.10 * k.dent, np.full(n, 0.92, F), None
    if name == "haft":
        q = np.round(at["part"]).astype(int)
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        w = k.three(WOOD, 8, 0.12, 0.14, 0.4, 0.5, 0.6, 5)
        w = pt.over(w, WOOD[0], 0.50 * s.step(0.52, 0.74, s.noise(L, (6, 80, 80), 4)))
        w = pt.over(w, WOOD[2], 0.25 * s.step(0.60, 0.80, s.noise(L, (9, 60, 60), 8)))
        t = np.mod(L[:, 0] / 0.0265 + np.arctan2(L[:, 2], L[:, 1]) / 6.283, 1.0)
        g = k.three(GRIP, 16, 0.14, 0.14, 0.5, 0.5, 0.6, 7)
        g = pt.glaze(g, "#3a2418", 0.85 * s.step(0.16, 0.02, np.minimum(t, 1 - t)))
        m = k.three(TRIM, 18, 0.10, 0.2, 0.7, 0.6, 0.7, 2)
        c = np.where((q == 1)[:, None], g, np.where((q >= 2)[:, None], m, w))
        return c, np.where(q >= 2, 0.32, np.where(q == 1, 0.72, 0.55)).astype(F), np.where(q >= 2, 0.92, 0.0).astype(F), None
    if name == "blade":
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        q = np.round(at["part"]).astype(int)
        c = k.three(("#474c5a", "#868c9e", "#c8cdda"), 7, 0.16, 0.16, 0.5, 0.5, 0.5, 2)
        c = pt.over(c, "#585d6d", 0.55 * s.step(0.50, 0.75, s.noise(L, (14, 14, 14), 3)) * (q == 0))
        c = pt.over(c, "#eef1f8", 0.92 * (q == 1))
        c = pt.over(c, "#aab0c0", 0.45 * s.step(0.62, 0.72, s.noise(L, (60, 12, 30), 5)) * (q == 1))
        r = np.hypot(L[:, 0] - HEAD_X, np.abs(L[:, 1]) - 0.158)
        c = pt.over(c, TRIM[1], 0.95 * s.step(0.0095, 0.0070, np.abs(r - 0.040)) * (q == 0))         # an inlaid ring on each blade
        c = pt.over(c, "#5b2a78", 0.90 * s.step(0.022, 0.018, r) * (q == 0))
        c = pt.over(c, "#2b2e38", 0.65 * pt.line(at["a"] - 0.775, 0.010) * (q == 0))
        return c, np.where(q == 1, 0.20, 0.36 + 0.10 * s.noise(L, 20, 6)).astype(F), np.full(n, 0.95, F), None
    if name == "axehead":
        q = np.round(at["part"]).astype(int)
        c = np.where((q == 0)[:, None], k.three(PLATE, 9, 0.12, 0.2, 0.7, 0.6, 0.6, 3), k.three(TRIM, 14, 0.10, 0.2, 0.6, 0.6, 0.7, 2))
        return c, np.full(n, 0.32, F), np.where(q == 0, 0.5, 0.92).astype(F), None
    if name == "teeth":
        r, a = at["row"], at["a"]
        c = np.zeros((n, 3), F) + pt.hexa("#e6d6ae")
        c = pt.over(c, "#a88456", 0.55 * s.step(0.40, 0.5, np.abs(np.mod(a * 4.0, 1.0) - 0.5)))
        c = pt.over(c, "#a3514b", s.step(1.55, 1.95, r))
        c = pt.over(c, "#b2544f", (r > 5) * 1.0) * (0.35 + 0.65 * k.ao[:, None])
        u = np.clip(r - 20, 0, 1)
        t = pt.mix(zero[:, None] + pt.hexa("#a78a58"), pt.hexa("#fbf3dc"), s.step(0.10, 0.60, u))
        t = pt.over(t, "#8f7040", 0.35 * s.step(0.55, 0.75, s.noise(P, (90, 90, 20), 3)) * s.step(0.8, 0.3, u))
        c = np.where((r > 19.5)[:, None], t, c)
        return c, np.where(r > 19.5, 0.34, 0.25).astype(F), zero, None
    if name in ("hair", "beard", "brow"):
        u, v, kd = at["u"], at["v"], at["kind"]
        st = np.clip(0.62 + 0.55 * hr.strands(v, u, kd) + 0.25 * k.mid, 0, 1)
        tone = {"hair": np.array([-0.14, -0.05, 0.04, 0.12, 0.20], F), "beard": np.array([-0.06, 0.05, 0.14], F), "brow": np.array([-0.12], F)}[name][np.round(kd).astype(int)]
        t = np.clip(st * 0.70 + tone + 0.22 * s.step(0.25, 0.75, u) - 0.18 * s.step(0.22, 0.0, u) + 0.10 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)), 0, 1)
        d, m, l = (pt.hexa(x) for x in HAIR)
        return np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1)), 0.48 - 0.10 * st, zero, None
    # ---- skin
    if name == "lid":
        return pt.over(pt.lid(k, at, SKIN, WARM, "#1a120c"), SKIN[0], 0.18), np.full(n, 0.52, F), zero, None
    c = pt.skin(k, SKIN, WARM, 6.0, 2, 0.45)
    c = pt.glaze(c, "#87a058", 0.50 * s.spots(P, 15, 0.24, 8))
    rough, bump = 0.54 + 0.05 * pt.wander(P, 26, 2), k.grain(1, 0.045)
    if name == "ear":
        c = pt.over(c, "#c08a66", 0.42 * s.step(0.85, 0.35, at["t"]) * (at["bk"] < 0.5))
        c = pt.over(c, SKIN[0], 0.35 * np.clip(1 - k.ao, 0, 1))
    if name == "arm":
        c = pt.over(c, WARM, 0.34 * np.exp(-(s.norm((np.abs(P) - A(0.785, 0.09, 1.81)) / 0.06)) ** 2))
        X = np.stack([np.abs(P[:, 0]), P[:, 1]], 1)
        sc = b.ridge(b.near(X, ((0.690, -0.090), (0.735, -0.040), (0.765, 0.030)))[0], 0.0055) * (P[:, 2] > 1.815) * (at["sd"] > 0)
        c = pt.over(c, "#c6d09a", 0.80 * sc)
    if name == "hand":
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        f = s.parts(lambda Q: np.stack([(lambda d: (d["_knuckle"], d["_crease"]))(hv.field(Q, HANDS))[i] for i in (0, 1)], 1), L)
        pale = s.step(0.05, -0.12, L[:, 2]) * s.step(1.4, 0.9, L[:, 0])
        pale = pale * s.step(0.15, -0.65, N[:, 2]) * s.step(-0.26, 0.34, L[:, 0])                  # gone before the wrist, so that no edge shows there
        c = pt.over(c, "#a9c678", 0.46 * pale * (0.35 + 0.65 * k.ao))                              # the palm, lighter than the back
        c = pt.over(c, WARM, 0.24 * f[:, 0] * (1 - pale))
        c = pt.glaze(c, "#6d7a44", 0.24 * f[:, 1])
        kk, tip = nails(L)
        pl = s.step(1.02, 0.95, kk[0]) * kk[2]
        q = pt.over(zero[:, None] + pt.hexa("#94855c"), "#d8cb9c", 0.8 * s.step(0.55, 0.80, kk[1]))
        c = pt.glaze(c, "#5a6236", 0.55 * b.ridge(kk[0] - 1.05, 0.09) * kk[2])
        c = pt.mix(c, q, pl)
        rough = rough - 0.20 * pl
    if name == "head":
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        X = np.abs(L[:, 0])
        tip = A(*HEAD.M["tip"][0])
        c = pt.over(c, WARM, 0.42 * k.spot(tip + A(0, -0.02, 0), (0.062, 0.07, 0.046)))
        c = pt.over(c, SKIN[2], 0.45 * k.spot((0, -0.42, -0.070), (0.018, 0.09, 0.070)))
        c = pt.over(c, WARM, 0.30 * k.spot((0.190, -0.29, -0.115), (0.080, 0.13, 0.055)))
        c = pt.over(c, SKIN[2], 0.32 * k.spot((0, -0.36, 0.17), (0.17, 0.12, 0.060)))
        c = pt.over(c, SKIN[0], 0.26 * k.spot((0.140, -0.35, 0.020), (0.095, 0.09, 0.055)))
        q, t = b.near(L[:, [0, 2]], ((0.176, 0.176), (0.160, 0.095), (0.172, -0.020), (0.156, -0.120)))
        sc_ = b.ridge(q, 0.0062) * b.taper(t, 0.15, 0.2) * (L[:, 1] < -0.10) * (np.abs(L[:, 2] - 0.0) > 0.045) * (at["sd"] > 0)
        c = pt.over(c, "#cbd29f", 0.85 * sc_)                                                      # an old scar through the left brow, healed pale
        _, red = HEAD.lips(L)
        y = np.interp(X, HEAD.mx, HEAD.my)
        lip = s.step(-0.004, 0.004, red) * (L[:, 1] < y + 0.035) * (X < HEAD.mo["w"] * 1.03)
        low = L[:, 2] < HEAD.zm(X)
        c = pt.over(c, "#7c5a42", 0.74 * lip)
        c = pt.over(c, "#b98d68", 0.42 * lip * low * np.clip(k.N[:, 2] * 1.4 - 0.1, 0, 1))
        rough = rough - 0.14 * lip
        gap = b.ridge(L[:, 2] - HEAD.zm(X), 0.0055) * s.step(1.12, 1.0, X / HEAD.mo["w"]) * (L[:, 1] < y + 0.05)
        c = pt.over(c, "#2a1812", 0.80 * gap)
        c = pt.over(c, "#5a231f", s.step(3.0, 3.8, at["mr"]))
        c = pt.over(c, "#2e0d0e", s.step(4.6, 5.6, at["mr"]))
        rim = at["er"]
        c = pt.over(c, "#8a6a48", 0.60 * s.step(2.2, 3.0, rim) * (L[:, 2] < 0.004))
        c = pt.over(c, "#22180f", 0.45 * b.ridge(rim - 2.0, 0.28) * (L[:, 2] < 0.004))
        nos = s.ell(np.stack([X, L[:, 1], L[:, 2]], 1), HEAD.M["hole"][0], A(*HEAD.M["hole"][1]) * 1.05, s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14))
        c = pt.over(c, "#1d120d", 0.85 * s.step(0.0015, -0.003, nos))
        sc, bd_ = grown(L)
        st = np.clip(0.5 + 0.5 * hr.strands(np.mod(np.arctan2(L[:, 0], -L[:, 1]) * 5.0, 1.0), L[:, 2] * 3, 1), 0, 1)
        fur = pt.mix(pt.hexa(HAIR[0]), pt.hexa(HAIR[1]), 0.25 + 0.65 * st)
        w = np.clip(np.maximum(sc, bd_ * 0.94), 0, 1)
        c = pt.mix(c, fur, w)
        rough = rough + (0.58 - rough) * w
    return c, rough, zero, bump


def nails(L):
    e, x, on = np.full(len(L), 9.0, F), np.zeros(len(L), F), np.zeros(len(L), F)
    for nm, J, U, fat in hv.digits(HANDS):
        u, r = s.unit(J[3] - J[2]), fat[3]
        q = L - J[3]
        a, c = q @ u / r / 0.98 + 0.05, q @ np.cross(U[2], u) / r / (0.86 if nm == "thumb" else 0.78)
        d = (np.abs(a) ** 3 + np.abs(c) ** 3 + 1e-9) ** (1 / 3)
        t = s.step(0.10, 0.32, q @ U[2] / r) * (s.norm(q) < 2.4 * r)
        k = (t > 0) & (d < e)
        e, x, on = np.where(k, d, e), np.where(k, a, x), np.where(k, t, on)
    return (e, x, on), None


# ================================================================ layout and weights
def density(name, p):
    if name != "head":
        return None
    L = p.L
    sc, _ = grown(L)
    w = np.where(sc > 0.6, 0.34, 1.0)
    w = w * (1 - 0.42 * s.step(-0.46, -0.74, L[:, 2])) * (1 - 0.25 * s.step(-0.05, 0.12, L[:, 1]))
    return np.where(p.at["ring"][:, 0] > 1.5, w * np.where(p.at["ring"][:, 1] > 3.5, 0.5, 1.25), w).astype(F)


def cut(name, p):
    if name != "head":
        return set()
    sc, _ = grown(p.L)
    return b.between(p.Q, sc[p.Q].min(1) > 0.6)


def spread(name, p):
    return hd.opened(p)


BONES = bv.BONES


def trunk(z):
    h, c = s.step(1.20, 1.38, z), s.step(1.46, 1.62, z)
    return {"hips": 1 - h, "spine": h * (1 - c), "chest": h * c}


def legs(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = s.step(1.120, 0.950, z - 0.25 * np.clip(np.abs(x) - LEG, 0, 0.1))
    n = s.step(0.725, 0.565, z)
    d = z - 0.55 * np.clip(-y - 0.02, 0, 0.12)
    f = s.step(0.215, 0.100, d)
    t = s.step(-0.110, -0.170, y) * f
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
        j = np.where(mr > 0.5, np.where(mk < 0.48, 0.0, np.where(mk > 0.52, 1.0, 0.5)), j)
    return j


def weights(name, P, p):
    one = np.ones(len(P), F)
    x, z = np.abs(P[:, 0]), P[:, 2]
    if name in ("cuirass", "strap", "rivet", "top"):                                                      # plate does not bend
        return {"chest": one}
    if name == "collar":
        k = 0.35 * s.step(1.93, 1.98, z)
        return {"chest": 1 - k, "head": k}
    if name == "bands":
        return trunk(p.at["mz"])
    if name == "coat":
        return trunk(z)
    if name in ("belt", "buckle"):
        return {"hips": one}
    if name in ("tasset", "tasset_mid"):                                       # each hangs from the belt and swings whole with the thigh under it
        m = p.at
        front = s.step(0.10, -0.18, m["my"])
        a = (0.30 + 0.34 * front) * np.where(m["mz"] < 1.05, 1.0, 0.72)
        l = s.step(-0.14, 0.14, m["mx"])
        return {"hips": 1 - a, "upperleg.l": a * l, "upperleg.r": a * (1 - l)}
    if name in ("pauldron", "spike", "rivet_a"):
        return {"upperarm.l": 0.80 * one, "chest": 0.20 * one}
    if name == "sleeve":
        a = s.step(0.300, 0.450, x)
        return {"chest": 1 - a, "upperarm.l": a}
    if name == "arm":
        e = s.step(0.705, 0.865, x)
        return {"upperarm.l": 1 - e, "lowerarm.l": e}
    if name in ("vambrace", "armstrap", "rivet_f"):
        return {"lowerarm.l": one}
    if name in ("greave", "calfstrap", "rivet_l"):
        return {"lowerleg.l": one}
    if name == "knee":
        return {"lowerleg.l": 0.55 * one, "upperleg.l": 0.45 * one}
    if name in ("hose", "boot", "sole", "sabaton"):
        return legs(P)
    if name in ("haft", "blade", "axehead"):
        return {"hand.r": one}
    if name == "hand":
        L = p.L
        nm, W = hv.weights(L, HANDS)
        k = s.step(-0.02, -0.26, L[:, 0])
        out = {f"{n}.l": W[:, i] * (1 - k) for i, n in enumerate(nm)}
        out["lowerarm.l"] = k
        return out
    if name in ("eye", "lid"):
        return {name + ".l": one}
    if name in ("ear", "brow", "hair", "tie"):
        return {"head": one}
    if name == "teeth":
        return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
    L = (P - AT) / H
    if name == "beard":
        j = jaw(L)
        j = np.where(L[:, 2] > -0.305, j * (np.abs(L[:, 0]) > 0.19), j)
        return {"jaw": j, "head": 1 - j}
    kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
    mk = np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi
    j = jaw(L, np.where(kind > 1.5, r - 0.5, 0), mk)
    n = s.step(-0.52, -0.84, L[:, 2])
    return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "chest": n}


# ================================================================ the file
FILE, NAME = "party__fighter.glb", "fighter"
BOTH_SIDES = True                                                                                # plates are seen from inside where they stand open: at the wrist, the elbow, the knee
# how the fingers rest until a clip moves them: the left hand hangs half open, the right one is shut round the haft
REST = dict(l=dict(f=(20, 30, 18), more=(0, 4, 8, 12), close=0.5, t=(8, 16, 18), across=18), r=dict(f=(62, 74, 44), more=(0, 1, 2, 3), close=0.90, t=(20, 30, 36), across=44))
