"""The goblin: the stagehand of the island. Green, gaunt, long in the nose and the ears, amber eyes under a heavy brow, a
wide grin of uneven teeth with two tusks, a deep brown hood; barefoot, three toes, four fingers and a thumb, all clawed.

What he does on the page: hauls a rope, ties off, climbs a post, lights a lantern, drags and tips a sack, shoves,
scurries, leaps, claps, looks about. Shoulders, elbows, hips and knees go to their ends; the hands hold; the ears flick;
the brim drops over his eyes when he lands; he blinks (his lid turns 40 degrees).

Measures (rig units; 2.35 to the hood's peak, 3.3 heads of 0.71): chin 1.48, shoulder 1.363, elbow 0.507 out, wrist
0.824 out, crotch 0.56, knee 0.385, ankle 0.145; hand 0.40 from wrist to the middle claw's root, large on purpose; the
nose is wider than the gap between the eyes, the eyes a little under one apart: by design, he is a goblin.
Worn from the skin out: breeches (wool) / shin cloths / jerkin (leather, laced over a bare belly) / belt, pouch, coil of
rope / mantle and cowl (heavy wool) / hood (the same, with a rolled hem) / bracers.
His design is the one approved in goblin_v3; its forms are where these start.
"""
from types import SimpleNamespace

import numpy as np

import base_v4 as b
import cloth_v4 as cl
import goblin_v3 as gb
import hand_v3 as hv
import hand_v4 as hn
import head_v4 as hd
import looks_v3 as lk
import paint_v4 as pt
import sdf_v3 as s
from gear_v4 import around, frame_, hoop, rod, slab
from sdf_v3 import A, F

G, K = 0.57, 0.57 * 1.24                                                                          # the head's own measure to goblin_v3's, and to the rig's
AT = gb.HEAD_AT + A(0, 0, 0.018 * 1.24)
deg = np.radians


def old(P):
    """A point of the head in goblin_v3's measure."""
    return P * F(G) + A(0, 0, 0.018)


def new(p):
    p = np.asarray(p, F)
    return (p - A(0, 0, 0.018)) / F(G)


def world(P):
    return P * F(K) + AT


# ---------------------------------------------------------------- the head
_front = (0.262, 0.250, 0.235, 0.210, 0.172, 0.135, 0.105, 0.062, 0.018, -0.022, -0.058, -0.085, -0.105, -0.122, -0.142, -0.168, -0.198, -0.226, -0.254, -0.286, -0.318)
_side = (0.262, 0.250, 0.235, 0.210, 0.172, 0.135, 0.100, 0.060, 0.020, -0.018, -0.046, -0.060, -0.072, -0.084, -0.096, -0.114, -0.134, -0.160, -0.192, -0.226, -0.258)
_ear = (0.262, 0.250, 0.235, 0.205, 0.160, 0.115, 0.080, 0.045, 0.010, -0.022, -0.050, -0.068, -0.084, -0.100, -0.116, -0.134, -0.152, -0.172, -0.194, -0.218, -0.244)
_back = (0.262, 0.250, 0.225, 0.170, 0.110, 0.050, 0.000, -0.040, -0.070, -0.095, -0.115, -0.130, -0.145, -0.160, -0.175, -0.190, -0.205, -0.220, -0.236, -0.254, -0.272)
ROWS = [tuple((z - 0.018) / G for z in r) for r in zip(_front, _side, _ear, [(x + y) / 2 for x, y in zip(_ear, _back)], _back)]
_g = lambda *x: tuple(v / G for v in x)                                                           # noqa: E731
FACE = {6: _g(0, .022, .040, .066, .094, .124, .155, .184), 7: _g(0, .020, .036, 0, 0, 0, 0, .187), 8: _g(0, .020, .034, 0, 0, 0, 0, .188), 9: _g(0, .022, .037, 0, 0, 0, 0, .185),
        10: _g(0, .028, .047, .073, .100, .128, .155, .180), 11: _g(0, .030, .066, .090, .113, .136, .157, .176), 12: _g(0, .020, .060, .086, .111, .134, .154, .170), 13: _g(0, .014, .050, .080, .108, .132, .152, .167),
        14: _g(0, .014, .044, .078, .114, .144, .155, .165), 15: _g(0, 0, 0, 0, 0, .148, .156, .163), 16: _g(0, 0, 0, 0, 0, .149, .156, .162), 17: _g(0, 0, 0, 0, 0, .142, .150, .156),
        18: _g(0, .028, .056, .084, .110, .130, .140, .147), 19: _g(0, .022, .044, .066, .086, .104, .118, .130), 20: _g(0, .018, .036, .054, .071, .086, .100, .112)}
_in = (0, -.090, .005)                                                                            # the nose's foot is seen from inside the head, the rest of it from inside itself
NOSE = {8: (((0, -.240, .012), (0, -.225, .012), _in), ((0, -.300, .046), (.022, -.285, .032), (.044, -.225, .008))), 9: (((0, -.300, -.010), (0, -.285, -.010), _in), ((0, -.362, -.012), (.034, -.340, -.030), (.050, -.225, -.036))),
        10: (((0, -.335, -.058), (0, -.325, -.058), (0, -.200, -.040)), ((0, -.402, -.082), (.033, -.372, -.090), (.058, -.312, -.070))), 11: ((0, -.352, -.095), ((0, -.392, -.152), (.018, -.376, -.150), (.066, -.316, -.094))),
        12: ((0, -.330, -.088), ((0, -.352, -.138), (.018, -.342, -.128), (.054, -.322, -.114))), 13: ((0, -.285, -.080), ((0, -.300, -.122), (.013, -.300, -.118), (.040, -.285, -.120)))}
_neck = []
for _i, (_zf, _zb, _r, _y) in enumerate(((-0.335, -0.300, 0.120, 0.02), (-0.375, -0.350, 0.135, 0.045), (-0.430, -0.430, 0.160, 0.05))):
    _a = np.radians(hd.ROUND)
    _z = b.lerp(_zf, _zb, (1 - np.cos(_a)) / 2)
    _o = np.stack([_a * 0, _a * 0 + (0.0 if _i == 0 else 0.05), _z * 0 + (-0.22 if _i == 0 else 0) + _z * (_i > 0)], 1)
    _q = np.stack([_r * np.sin(_a), _y - _r * np.cos(_a) * (1.6 if _i == 0 else 1), _z], 1)
    _neck.append((new(_o), new(_q)))


class Goblin(hd.Head):
    def bone(self, P0):
        g = old(b.mirror(P0))
        d = gb._form(g)
        d = s.smin(d, s.ell(g, (0.128, -0.128, -0.128), (0.060, 0.080, 0.070)), 0.040)              # the muscle of the jaw, over the grin's corner
        d = s.smin(d, s.cone(g, (0, 0.05, -0.33), (0, 0.05, -0.44), 0.125, 0.215), 0.050)            # the neck spreads into the shoulders, under the cowl
        return d / F(G)

    def nose(self, P0):
        g = old(b.mirror(P0))
        n = gb._nose(g)
        w = s.norm((g - A(0.038, -0.307, -0.088)) / (A(0.026, 0.042, 0.0225) * 1.2))
        crease = b.ridge(w - 1, 0.16) * s.step(0.026, 0.040, g[:, 0]) * s.step(-0.29, -0.31, g[:, 1] - 0.02)
        return n / F(G), crease

    def form(self, P0):
        g0, g = old(P0), old(b.mirror(P0))
        d = self.bone(P0)
        n, crease = self.nose(P0)
        d = s.smin(d, n, 0.085) + 0.010 * crease
        L = np.zeros(len(P0), F)
        fr = g[:, 1] < -0.13
        X = g[:, [0, 2]]
        for y, z, w in ((-0.262, 0.036, 0.0060), (-0.300, 0.006, 0.0060), (-0.340, -0.030, 0.0065), (-0.365, -0.062, 0.006)):       # wrinkles over the bridge
            L = np.maximum(L, 0.45 * b.ridge(g[:, 2] - z - 0.25 * g[:, 0], w) * s.step(0.050, 0.022, g[:, 0]) * (np.abs(g[:, 1] - y) < 0.05))
        L = np.maximum(L, 0.55 * b.ridge(g[:, 0] - 0.014 - 0.10 * (g[:, 2] - 0.06), 0.0050) * s.step(0.030, 0.050, g[:, 2]) * s.step(0.115, 0.085, g[:, 2]) * (g[:, 1] < -0.15))
        for pts, k in ((((0.060, -0.052), (0.110, -0.062), (0.160, -0.030)), 0.9), (((0.066, -0.068), (0.116, -0.078), (0.158, -0.052)), 0.6),        # pouches under the eyes
                       (((0.168, 0.030), (0.186, 0.040)), 0.7), (((0.170, 0.012), (0.190, 0.012)), 0.7), (((0.168, -0.006), (0.186, -0.016)), 0.6),     # crow's feet
                       (((0.0, 0.122), (0.060, 0.132), (0.120, 0.122)), 0.55), (((0.0, 0.146), (0.070, 0.155), (0.130, 0.143)), 0.45),                 # the brow's lines
                       (((0.150, -0.110), (0.166, -0.140), (0.160, -0.175)), 0.8), (((0.060, -0.262), (0.092, -0.248), (0.116, -0.222)), 0.5)):        # beside the grin, and under it
            q, t = b.near(X, pts)
            L = np.maximum(L, k * b.ridge(q, 0.0056) * b.taper(t, 0.2, 0.3) * fr)
        d = d + 0.0095 * L
        q, t = b.near(X, gb.FOLD)
        d = d + 0.015 * b.ridge(q, 0.011) * b.taper(t, 0.15, 0.3) * fr
        lp, _ = self.lips(P0)
        d = s.smin(d, lp, 0.016)
        d = d + 0.012 * b.ridge(b.near(X, ((0.0, -0.246), (0.040, -0.240), (0.075, -0.222)))[0], 0.012) * fr
        for c, r in gb.WARTS:
            d = s.smin(d, (s.norm(g0 - c) - r) / F(G), 0.010)
        d = d + 0.0030 * (s.noise(g0, 34, 3) - 0.5) + 0.0018 * (s.noise(g0, 80, 4) - 0.5)            # hide, not rubber
        d = s.smax(d, -s.ell(g, (0.0275, -0.330, -0.119), (0.0100, 0.022, 0.0100), s.rot((0, 0, 1), 18)) / F(G), 0.012)
        ball = s.norm((P0 * A(1, 1, 1) + (b.mirror(P0) - P0)) - self.c) - self.r * 1.075
        return s.smin(d, np.maximum(ball, P0[:, 1] - self.c[1] - 0.030), 0.055)


HEAD = Goblin(rows=ROWS, face=FACE, nose_net={r: (new(o), new(q)) for r, (o, q) in NOSE.items()}, neck_net=_neck,
              eye=tuple(new(gb.EYE.c)), r=0.067 / G, wide=57, up=21, low=20, tilt=7.0, turn=12.0, fold=5.0, mouth=dict(w=0.131 / G, z=(-0.198 - 0.018) / G, smile=0.057 / G, bow=0.004, up=0.024, low=0.030, fat_up=0.016, fat_low=0.020, open=0.026, bag=(0.60, 0.40)))


def head():
    p = HEAD.net()
    n = hd.C
    r = np.where(np.arange(len(p.O)) < n * (len(p.O) // n), np.arange(len(p.O)) // n, 99)
    grid = p.at["ring"][:, 0] == 0
    row = np.where(grid, r, 99)
    p.at["row0"] = np.where(grid & (np.arange(len(p.O)) < n * (len(p.O) // n)), r, -1).astype(F)
    p.at["az"] = hd.ROUND[np.arange(len(p.O)) % n].astype(F)
    b.keep(p, row[p.Q].min(1) >= 4)                                                              # the crown is never seen: the hood is on it

    def put(p):
        HEAD.place(p)
        kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
        g = old(p.P)                                                                             # beside the nose the net is stretched thin: evened out on the form
        by = (np.exp(-s.norm((np.abs(g) * A(1, 0, 0) + g * A(0, 1, 1) - A(0.062, -0.265, -0.085)) / A(0.066, 0.100, 0.078)) ** 4) > 0.4) & (kind < 0.5)
        b.settle(p, HEAD.form, by, 170, 0.008)
        p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
        p.L = p.P
        p.P = world(p.P)
        return p
    return p, put


def lid():
    return hd.lid(HEAD), moved


def moved(p):
    p.L = p.P
    p.P = world(p.P)
    return p


GAZE = s.rot((0, 1, 0), 7.0) @ s.rot((0, 0, 1), -1.5)                                                 # the opening faces 12 degrees outward; the eye in it looks ahead, a touch inward


def eye():
    def put(p):
        p.P = HEAD.c + s.unit(p.P - HEAD.c) * HEAD.r
        return moved(p)
    return hd.ball(SimpleNamespace(c=HEAD.c, r=HEAD.r, T=GAZE)), put


def inold(p):
    """A piece given in goblin_v3's head measure."""
    p.L = new(p.P)
    p.O, p.P = p.O * F(1.24) + gb.HEAD_AT, (p.P * F(1.24) + gb.HEAD_AT).astype(F)
    p.D = p.P - p.O + 1e-7
    return p


def gum(x):
    """Where the teeth stand (y) behind the lips, at x, in goblin_v3's measure; and the mouth's line there."""
    l = new(A(x, 0, 0))
    y = np.interp(abs(l[0]), HEAD.mx, HEAD.my)
    return float(y * G) + 0.022, float(HEAD.zm(np.array([l[0]], F))[0] * G + 0.018)


def teeth():
    """Uneven and sharp, no two alike; the two tusks stand up over the lip, one of them chipped. Gums and a tongue behind."""
    ps = []
    w = 0.131
    for i, (u, l, r) in enumerate(gb.UP):
        y, z = gum(u * w)
        ps.append(b.horn([(u * w, y + 0.004, z + 0.034), (u * w, y - 0.002, z + 0.034 - l * 0.55), (u * w + 0.10 * (-1) ** i * l, y - 0.004, z + 0.034 - l)], (r * 1.05, r * 0.92, r * 0.10), (0, -1, 0), 6, 3))
    for i, (u, l, r) in enumerate(gb.DOWN):
        y, z = gum(u * w)
        ps.append(b.horn([(u * w, y + 0.022, z - 0.036), (u * w, y + 0.012, z - 0.036 + l * 0.55), (u * w + 0.10 * (-1) ** i * l, y + 0.008, z - 0.034 + l)], (r * 1.05, r * 0.92, r * 0.10), (0, -1, 0), 6, 3))
    low = [0.0] * len(gb.UP) + [1.0] * len(gb.DOWN)
    for u, l, chip in ((-0.70, 0.076, False), (0.70, 0.066, True)):
        y, z = gum(u * w)
        sg = 1 if u > 0 else -1
        ps.append(b.horn([(u * w, y + 0.004, z - 0.026), (u * w + sg * 0.004, y - 0.036, z + 0.004), (u * w + sg * 0.013, y - 0.044, z - 0.034 + l)], (0.0155, 0.0175, 0.0075 if chip else 0.0015), (0, -1, 0), 7, 5))
        low.append(1.0)
    kind = [0.0] * len(ps)
    for up in (True, False):
        a = np.linspace(-0.66, 0.66, 9) * (1.0 if up else 0.70)
        g = [gum(x * w) for x in a]
        sg = 1 if up else -1
        P = np.concatenate([[(x * w, y + dy, z + sg * dz) for x, (y, z) in zip(a, g)] for dy, dz in ((0.030, 0.014), (0.012, 0.018), (0.014, 0.034 if up else 0.028))]).astype(F)
        p = b.Piece("gum", P + A(0, 0.03, 0), np.tile(A(0, -1, 0), (27, 1)), b.sheet(3, 9), at=dict(u=np.zeros(27, F)))
        p.P = P
        ps.append(cl.outward(p)), low.append(0.0 if up else 1.0), kind.append(1.0)
    y0, z0 = gum(0.0)
    P = np.array([(0.060 * x * (1 - 0.2 * v), y0 + 0.014 + 0.090 * (1 - v), z0 - 0.024 - 0.008 * x * x - 0.006 * (1 - abs(x)) + 0.004 * v) for v in (0.0, 0.5, 1.0) for x in np.linspace(-1, 1, 5)], F)
    p = b.Piece("tongue", P - A(0, 0, 0.05), np.tile(A(0, 0, 1), (15, 1)), b.sheet(3, 5), at=dict(u=np.zeros(15, F)))
    p.P = P
    ps.append(cl.outward(p)), low.append(1.0), kind.append(2.0)
    p = b.join(ps, "teeth")
    p.at["low"] = np.concatenate([np.full(len(x.O), v, F) for x, v in zip(ps, low)])
    p.at["part"] = np.concatenate([np.full(len(x.O), v, F) for x, v in zip(ps, kind)])
    return p, inold


# ---------------------------------------------------------------- the ears
_EC = s.curve(gb.EAR, 22)
_EF = np.array([s.frame(_EC[min(i + 1, 21)] - _EC[max(i - 1, 0)], gb.EAR_UP) for i in range(22)])
_FACE = 1 if _EF[9][1][1] < 0 else -1


def ear():
    """Long and leathery: one skin round a thin blade, cupped, its rim rolled, a fold down the hollow, a bite out of the edge."""
    u = np.array([0.0, 0.08, 0.18, 0.30, 0.42, 0.54, 0.62, 0.70, 0.82, 0.92, 1.0], F)
    v = np.array([-1.0, -0.86, -0.55, -0.15, 0.30, 0.66, 0.88, 1.0, 0.72, 0.20, -0.30, -0.75], F)
    side = np.array([0.0, 1, 1, 1, 1, 1, 1, 0.0, -1, -1, -1, -1], F)
    n, m = len(u), len(v)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    p = b.Piece("ear", np.zeros((n * m, 3)), np.ones((n * m, 3)), b.sheet(n, m, True), at=dict(u=u[i.ravel()], v=v[j.ravel()], sd=side[j.ravel()]))
    p.seams = {(r * m, (r + 1) * m) for r in range(n - 1)} | {(r * m + 7, (r + 1) * m + 7) for r in range(n - 1)}

    def put(p):
        u, v, sd = p.at["u"], p.at["v"], p.at["sd"]
        t = np.linspace(0, 1, 22)
        g = lambda q: np.stack([np.interp(u, t, q[:, k]) for k in range(3)], 1).astype(F)       # noqa: E731
        c, ax, n_, up = g(_EC), s.unit(g(_EF[:, 0])), s.unit(g(_EF[:, 1])) * _FACE, s.unit(g(_EF[:, 2]))
        xs = (0, 0.10, 0.28, 0.45, 0.65, 0.85, 1.0)
        wa = s.prof(u, xs, (0.045, 0.076, 0.112, 0.114, 0.086, 0.046, 0.006))
        wb = s.prof(u, xs, (0.050, 0.092, 0.120, 0.106, 0.073, 0.038, 0.006)) - 0.026 * np.exp(-((u - 0.62) / 0.032) ** 2)
        z = np.where(v > 0, v * wa, v * wb)
        cup = 0.050 * (np.minimum(v * v, 1.0) - 0.25) * s.step(0, 0.25, u) * s.step(1.05, 0.7, u)
        fr = np.clip(sd, 0, 1)
        f = 0.014 * b.ridge(v - 0.34 - 0.25 * (1 - u), 0.13) * s.step(0.05, 0.2, u) * s.step(0.85, 0.6, u)
        f = f + 0.010 * b.ridge(v + 0.30 + 0.10 * np.sin(u * 5), 0.09) * s.step(0.06, 0.18, u) * s.step(0.62, 0.38, u)
        rim = 0.010 * b.ridge(np.abs(v) - 0.90, 0.075) * s.step(1.0, 0.75, u) * s.step(0.0, 0.10, u)
        hol = -0.020 * np.exp(-((u - 0.10) / 0.09) ** 2 - ((v + 0.05) / 0.35) ** 2)
        vein = np.zeros(len(u), F)
        for a0, sl in ((0.10, 0.55), (-0.02, -0.55), (0.22, 1.1), (0.30, -0.95), (0.45, 0.7), (0.36, 0.25)):
            q = np.clip((u - a0) / 0.45, 0, 1)
            vein = np.maximum(vein, b.ridge(v - 0.05 - sl * q ** 0.8, 0.028) * (u > a0) * s.step(0.46, 0.2, u - a0))
        thick = 0.0125 - 0.0060 * s.step(0.35, 1.0, u) + 0.030 * s.step(0.20, 0.0, u)
        crease = 0.0035 * np.sin(u * 60 + 8 * v) * s.step(0.30, 0.10, u) * s.step(0.3, 0.8, np.abs(v))
        h = cup + np.where(sd >= 0, f + rim + hol + 0.0030 * vein + crease, -0.0022 * vein + crease) * np.abs(sd) + thick * sd * np.sqrt(np.clip(1.02 - v ** 4, 0, 1))
        lean = 0.006 * np.sin(u * 13 + 1) * s.step(0.3, 0.9, u)
        p.P = (c + up * (z + lean)[:, None] + n_ * h[:, None]).astype(F)
        p.O = (c + n_ * cup[:, None]).astype(F)
        p.at["vein"], p.at["fr"] = vein, fr
        return inold(p)
    return p, put


def ring_():
    c = _EC
    fr = s.frame(c[10] - c[9], gb.EAR_UP)
    at = c[9] - fr[2] * 0.112 - A(0, 0, 0.024)
    e1, e2 = A(0, 0, 1), s.unit(np.cross(A(0, 0, 1), fr[0]))
    a = 2 * np.pi * np.arange(12) / 12
    p = b.ringed(at + 0.034 * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2), 5, 0.0080)
    return p, inold


# ---------------------------------------------------------------- the hood
def cap(P):
    """The hood's own shape, before its folds: a heavy round cap, a brim pulled down over the brow, cheeks closed in, a stub of a peak."""
    X = b.mirror(P)
    d = s.ell(X, (0, 0.055, 0.078), (0.288, 0.292, 0.262))
    d = s.smin(d, s.ell(X, (0, 0.035, -0.190), (0.262, 0.240, 0.205)), 0.10)
    d = s.smin(d, s.ell(X, (0.150, -0.130, -0.110), (0.108, 0.156, 0.190)), 0.08)
    d = s.smin(d, s.ell(X, (0, -0.180, 0.150), (0.262, 0.206, 0.076), s.rot((1, 0, 0), -8)), 0.085)
    k, _ = s.tube(P, [(0, 0.045, 0.200), (0, 0.062, 0.290), (0, 0.092, 0.362), (0, 0.140, 0.415)], [0.170, 0.108, 0.056, 0.018], 24)
    return s.smin(d, k, 0.110)


HOOD_AZ = np.array([0, 11, 22, 33, 45, 57, 72, 90, 110, 132, 156, 180], F)
MOUTH_X = np.array([0, .058, .112, .152, .177, .187, .188, .186, .180, .168, .150], F)             # the opening's edge, from its top round and down
MOUTH_Z = np.array([.100, .097, .088, .066, .026, -.026, -.086, -.150, -.215, -.285, -.350], F)
# folds as lines on the hood: (way round in degrees, height), width, depth
HOOD_FOLDS = [([(34, 0.175), (62, 0.120), (95, 0.110), (128, 0.150)], .020, .017), ([(46, 0.110), (72, 0.040), (104, 0.010), (140, 0.040)], .019, .017), ([(52, 0.030), (80, -0.045), (112, -0.080), (150, -0.060)], .018, .015),
              ([(56, -0.050), (84, -0.130), (120, -0.165), (165, -0.150)], .018, .015), ([(58, -0.140), (90, -0.215), (130, -0.245), (178, -0.225)], .018, .016), ([(60, -0.230), (96, -0.290), (140, -0.315), (180, -0.300)], .017, .013),
              ([(20, 0.240), (52, 0.245), (90, 0.215), (120, 0.235)], .018, .011), ([(150, 0.100), (166, 0.020), (176, -0.050)], .018, .010), ([(120, 0.080), (150, -0.010), (178, -0.110)], .016, .010), ([(70, 0.170), (100, 0.165), (118, 0.190)], .013, .008)]


def hood():
    C = len(HOOD_AZ)
    O, T, idx, q = [], [], {}, []
    a = np.radians(HOOD_AZ)

    def add(k, o, t):
        idx[k] = len(O)
        O.append(o), T.append(t)
    add("top", (0, 0.05, 0.12), (0.0, 0.138, 0.425))
    for r, (e0, e1, e2, back) in enumerate(((84, 84, 80, 0.075), (58, 62, 64, 0.060), (42, 48, 50, 0.040), (28, 44, 46, 0.030), (10, 24, 30, 0.020))):
        for c in range(C):
            e = np.radians(np.interp(HOOD_AZ[c], (0, 90, 180), (e0, e1, e2)))
            o = A(0, back + 0.02, 0.09 if r < 3 else 0.08)
            if r == 0:
                e, o = np.radians(48), A(0.0, 0.088, 0.330)                                    # round the stub of the peak
            add((r, c), o, o + 0.4 * A(np.sin(a[c]) * np.cos(e), -np.cos(a[c]) * np.cos(e), np.sin(e)))
    R0 = 5
    zs = (0.045, -0.020, -0.086, -0.150, -0.215, -0.285, -0.350)
    for r, z in enumerate(zs):
        for c in range(4, C):
            if c == 4:
                x, zz = MOUTH_X[4 + r], MOUTH_Z[4 + r]
                add((R0 + r, c), (x * 0.86, -0.10, zz), (x * 1.0, -0.42, zz))
            else:
                k = (c - 4) / (C - 5)
                zz = z + 0.035 * k * (r < 3)
                add((R0 + r, c), (0, 0.035, zz), (0.3 * np.sin(a[c]), 0.035 - 0.3 * np.cos(a[c]), zz))
    for c in range(4):
        add((R0, c), (MOUTH_X[c] * 0.86, -0.12, MOUTH_Z[c] + 0.022), (MOUTH_X[c], -0.45, MOUTH_Z[c]))
    for c in range(C - 1):
        q.append([idx["top"], idx[(0, c)], idx[(0, c + 1)], idx[(0, c + 1)]])
        for r in range(4):
            q.append([idx[(r, c)], idx[(r + 1, c)], idx[(r + 1, c + 1)], idx[(r, c + 1)]])
        q.append([idx[(4, c)], idx[(R0, c)], idx[(R0, c + 1)], idx[(4, c + 1)]])
        if c >= 4:
            for r in range(len(zs) - 1):
                q.append([idx[(R0 + r, c)], idx[(R0 + r + 1, c)], idx[(R0 + r + 1, c + 1)], idx[(R0 + r, c + 1)]])
    edge = [idx[(R0, c)] for c in range(5)] + [idx[(R0 + r, 4)] for r in range(1, len(zs))]
    O, T = np.array(O, F), np.array(T, F)
    rim = np.zeros(len(O), F)
    rim[edge] = 1
    p = b.Piece("hood", O, T - O, q, at=dict(rim=rim, on=np.cumsum(np.isin(np.arange(len(O)), edge)).astype(F) * 0))
    b.aim(p, cap, 0.62)
    p = cl.hemmed(p, [edge], 0.030, 0.12)
    p.seams = p.seams | b.between(p.Q, p.at["back"][p.Q].max(1) > 0.5)                            # the lining is laid out apart

    def put(p):
        b.cast(p, cap, 0.62)
        P = p.P
        az = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - 0.03)))
        n = s.unit(p.D)
        r, inn, bk = p.at["rim"], p.at["in"], p.at["back"]
        X = np.stack([az * 0.0044, P[:, 2]], 1)
        L = [([(x * 0.0044, z) for x, z in ln], w, h) for ln, w, h in HOOD_FOLDS]
        h = cl.drawn(X, L, 0.018, 0.014) * s.step(0.95, 0.45, r)
        h = h + 0.010 * (s.noise(P, 5.0, 2) - 0.5) - 0.006 * b.ridge(P[:, 0], 0.0060) * (P[:, 2] > -0.05) * (P[:, 1] > -0.20)
        roll = 0.017 * np.sqrt(np.clip(1 - ((r - 0.86) / 0.17) ** 2, 0, 1)) - 0.008 * b.ridge(r - 0.62, 0.07)
        ang = np.arctan2(P[:, 0], P[:, 2] + 0.08)
        roll = roll + 0.0030 * np.sin(ang * 11 + 3 * s.noise(P, 7)) * s.step(0.6, 0.8, r)
        h = (h + roll) * (1 - inn)
        P = P + n * h[:, None]
        # turned in: the hem's own thickness, then a lining that runs back to the head
        fw = A(0, 1, 0)
        c = A(0, 0, -0.10) - P
        P = P + inn[:, None] * (fw * 0.020 + s.unit(c * A(1, 0, 1)) * 0.012) + bk[:, None] * (fw * 0.120 + s.unit(c * A(1, 0, 1)) * 0.020)
        p.P = P.astype(F)
        return inold(p)
    return p, put


def shade():
    """The hood's inside, all round behind his head: seen only through the gaps beside his chin, where there was nothing."""
    az = np.radians(np.array([62, 92, 122, 151, 180], F))
    zs = (0.16, -0.06, -0.24, -0.44)
    O = np.array([(0, 0.04, z) for z in zs for _ in az], F)
    D = np.array([(np.sin(a), -np.cos(a), 0) for _ in zs for a in az], F)
    p = b.Piece("shade", O, D, b.sheet(len(zs), len(az)))

    def put(p):
        b.cast(p, lambda P: cap(P) + 0.045, 0.62)
        p.O, p.D = (p.P + s.unit(p.D) * 0.2).astype(F), -p.D                                      # it is looked at from within
        return inold(p)
    return p, put


# ---------------------------------------------------------------- cowl and mantle
def swing(p, n):
    """The way round a full turn from the points' own numbers, whole again after cutting finer."""
    return (np.arctan2(p.at["sj"], p.at["cj"]) / (2 * np.pi)) % 1.0 * n


def turn(p, n):
    p.at["cj"], p.at["sj"] = np.cos(2 * np.pi * p.at["j"] / n), np.sin(2 * np.pi * p.at["j"] / n)
    return p


def cowl():
    """Two heavy rolls of cloth round the neck."""
    n = 20
    t = np.radians(np.array([-165, -125, -85, -52, -26, 0, 26, 52, 85, 125, 160], F))

    def f(i, j):
        a = 2 * np.pi * j / n + np.pi
        q = np.interp(i, np.arange(len(t)), t)
        c = np.cos(q)
        ro = 0.212 + 0.076 * np.sign(c) * np.abs(c) ** 0.65 - 0.024 * np.exp(-(np.sin(q) / 0.26) ** 2) * (c > 0) + 0.010 * (np.sin(q) < 0)
        zz = 0.092 * np.sin(q)
        return a, ro, zz, q
    p = turn(cl.loft("cowl", lambda i, j: (np.zeros((len(i), 3), F), np.ones((len(i), 3), F)), len(t), n, True), n)
    p.seams = {(r * n, (r + 1) * n) for r in range(len(t) - 1)}

    def put(p):
        a, ro, zz, q = f(p.at["i"], swing(p, n))
        up = np.sin(q) > 0
        wv = 0.0100 * cl.pipe(a * 11 / (2 * np.pi) + 0.35 * np.sin(2 * a + 1) + 9 * zz) * np.clip(np.cos(q) + 0.3, 0, 1)
        sag = 0.016 * np.sin(3 * a + 0.7) + 0.010 * np.sin(5 * a + 2)
        big = 0.0100 * np.sin(4 * a + 2 * up)
        r = ro + (wv + big) * (0.4 + 0.6 * np.clip(np.cos(q), 0, 1))
        z0 = 1.478 + zz * (1 + 0.10 * np.sin(2 * a)) + sag * np.clip(np.cos(q), 0, 1) * 0.6
        x, y = r * 1.12 * np.sin(a), -r * np.cos(a)
        p.P = np.stack([x, -0.050 + y, z0 + 0.26 * y], 1).astype(F)
        p.O = np.stack([0.212 * 1.12 * np.sin(a), -0.05 - 0.212 * np.cos(a), 1.478 - 0.26 * 0.212 * np.cos(a)], 1).astype(F)
        p.D = p.P - p.O
        return p
    return p, put


def cape(P):
    d = s.ell(P, (0, -0.030, 1.285), (0.385, 0.285, 0.225))
    return s.smin(d, s.ell(b.mirror(P), (0.235, -0.050, 1.320), (0.155, 0.150, 0.125)), 0.08)


def mantle():
    """Heavy cloth over the shoulders, cut in points, its folds falling from the neck."""
    n = 28
    rng = np.random.default_rng(4)
    low = np.array([(1.128 if j % 2 else 1.190) + rng.normal(0, 0.012) + 0.030 * abs(np.sin(2 * np.pi * j / n)) for j in range(n)], F)
    top = np.array([1.470, 1.425, 1.375, 1.325, 1.250], F)
    el = np.radians(np.array([64, 44, 24, 6, 0], F))
    fan = rng.uniform(0.6, 1.3, 16)

    def f(i, j):
        a = 2 * np.pi * j / n + np.pi
        lo = np.interp(j, np.arange(n + 1), np.append(low, low[0]))
        z = np.where(i <= 4, np.interp(i, np.arange(5), top), b.lerp(top[4], lo, np.clip(i - 4, 0, 1)))
        e = np.interp(i, np.arange(5), el)                                                       # the upper rows come over the shoulders to the neck
        o = np.stack([a * 0, a * 0 - 0.03, np.where(i < 4, np.interp(i, (0, 3, 4), (1.300, 1.310, top[4])), z)], 1)
        return o.astype(F), (o + np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1) * 0.3).astype(F), a
    p = turn(cl.loft("mantle", lambda i, j: f(i, j)[:2], 6, n, True), n)
    p.seams = {(r * n, (r + 1) * n) for r in range(5)}
    p = cl.hemmed(p, [[5 * n + j for j in range(n)] + [5 * n]], 0.024, 0.02)

    def put(p):
        i, j = p.at["i"], swing(p, n)
        O, T, a = f(i, j)
        p.O, p.D = O, T - O
        b.cast(p, cape, 0.62)
        k = 16
        ph = a / (2 * np.pi) * k + 0.30 * np.sin(3 * a) + 0.12 * i
        amp = np.interp(np.floor(ph) % k, np.arange(k), fan)
        fall = s.step(0.4, 4.0, i)
        h = 0.0150 * cl.pipe(ph) * (0.25 + 0.75 * fall) * amp * s.step(5.4, 4.4, i) + 0.0110 * cl.pipe(ph) * s.step(4.2, 5.0, i)
        h = h + 0.012 * (s.noise(p.P, 6, 7) - 0.5) + 0.010 * fall - 0.0040 * b.ridge(i - 4.62, 0.10) + 0.0040 * b.ridge(i - 4.88, 0.10)
        p.P = (p.P + s.unit(p.D) * (h - 0.020 * p.at["in"])[:, None]).astype(F)
        p.P[:, 2] += p.at["back"] * 0.035
        return p
    return p, put


# ---------------------------------------------------------------- the body: belly, arms
def trunk(P):
    d = gb._trunk(P)
    X = b.mirror(P)
    d = d + 0.010 * b.ridge(b.near(X[:, [0, 2]], ((0.03, 1.070), (0.10, 1.060), (0.17, 1.010)))[0], 0.016) * (P[:, 1] < -0.1)      # the ribs' arch over the belly
    d = s.smax(d, -s.ell(P, (0, -0.292, 0.905), (0.016, 0.034, 0.012)), 0.018)
    return d + 0.0050 * b.ridge(P[:, 0], 0.012) * s.step(0.93, 1.02, P[:, 2]) * (P[:, 1] < 0)


def belly():
    z = np.linspace(0.660, 1.230, 9).astype(F)

    def f(i, j):
        zz = np.interp(i, np.arange(9), z).astype(F)
        x = j / 4 * 0.155
        o = np.stack([x * 0.6, x * 0 - 0.02, zz], 1)
        return o.astype(F), np.stack([x, x * 0 - 0.35, zz], 1).astype(F)
    p = cl.loft("belly", f, 9, 5)
    return p, lambda p: b.cast(p, trunk, 0.45)


def limb(X):
    """Thin and corded: the shoulder's cap, a small hard biceps, the elbow's point, a forearm all sinew."""
    d, _ = s.tube(X, [(0.190, -0.057, 1.363), (0.330, -0.050, 1.363), (0.440, -0.046, 1.363), (0.507, -0.045, 1.363), (0.575, -0.050, 1.363), (0.700, -0.057, 1.362), (0.860, -0.059, 1.362)], (0.078, 0.060, 0.050, 0.050, 0.058, 0.050, 0.038), 26)
    d = s.smin(d, s.ell(X, (0.265, -0.055, 1.385), (0.090, 0.076, 0.062)), 0.030)
    d = s.smin(d, s.ell(X, (0.385, -0.084, 1.368), (0.085, 0.038, 0.044)), 0.026)
    d = s.smin(d, s.ell(X, (0.365, -0.012, 1.356), (0.090, 0.036, 0.042)), 0.026)
    d = s.smin(d, s.ell(X, (0.512, 0.004, 1.360), (0.030, 0.022, 0.024)), 0.022)
    d = s.smin(d, s.ell(X, (0.590, -0.075, 1.385), (0.090, 0.040, 0.032)), 0.024)
    return s.smin(d, s.ell(X, (0.600, -0.030, 1.342), (0.095, 0.036, 0.032)), 0.024)


def arm():
    x = np.array([0.215, 0.270, 0.330, 0.395, 0.450, 0.485, 0.510, 0.535, 0.575, 0.625, 0.670], F)
    line, fr = cl.pathway([(0.20, -0.057, 1.363), (0.35, -0.050, 1.363), (0.507, -0.045, 1.363), (0.68, -0.056, 1.362)])
    u = np.interp(x, line(np.linspace(0, 1, 200))[:, 0], np.linspace(0, 1, 200))
    p, *_ = cl.ring(line, lambda q: -fr(q), u, 12, "arm")
    return p, lambda p: b.cast(p, limb, 0.2)


HANDS, WRIST, HAND = lk.HANDS["goblin"], gb.WRIST, gb.HAND


def handy(p):
    p.L = p.P
    p.O, p.P = p.O * F(HAND) + WRIST, (p.P * F(HAND) + WRIST).astype(F)
    return p


def hand():
    p, put = hn.hand(HANDS, -0.56)
    return p, lambda p: handy(put(p))


def claw():
    p = hn.claws(HANDS, None)

    def put(p):
        p = handy(p)
        p.D = p.P - p.O
        return p
    return p, put


# ---------------------------------------------------------------- jerkin, lacing
def gapes(z):
    return 0.036 + 0.052 * np.exp(-((z - 0.955) / 0.13) ** 2) + 0.05 * s.step(0.78, 0.64, z)


def coat(P):
    return s.smin(gb._trunk(P), s.ell(b.mirror(P), (0, 0.0, 0.70), (0.275, 0.215, 0.150)), 0.06) - 0.022


JERK = [((0.16, 0.875), (0.40, 0.905), (0.62, 0.895)), ((0.14, 0.965), (0.34, 0.985), (0.52, 0.965)), ((0.30, 1.13), (0.44, 1.07), (0.52, 0.99)), ((0.20, 0.835), (0.42, 0.845), (0.66, 0.835)), ((0.62, 1.10), (0.66, 1.00), (0.80, 0.93)), ((0.12, 1.06), (0.26, 1.075), (0.38, 1.05))]


def jerkin():
    z = np.array([0.650, 0.715, 0.785, 0.850, 0.915, 0.985, 1.060, 1.140, 1.230, 1.320], F)
    m = 11

    def f(i, j):
        zz = np.interp(i, np.arange(len(z)), z).astype(F)
        g = np.arcsin(np.clip(gapes(zz) / 0.27, 0, 0.9))
        a = g + (np.pi - g) * (j / (m - 1)) ** 1.05
        zz = zz + 0.010 * np.sin(a * 6) * (i < 0.01)
        o = np.stack([a * 0, a * 0 - 0.03, zz], 1)
        return o.astype(F), (o + np.stack([np.sin(a), -np.cos(a), a * 0], 1) * 0.3).astype(F)
    p = cl.loft("jerkin", f, len(z), m)
    n = len(z)
    p.at["rim"] = ((p.at["i"] == 0) | (p.at["j"] == 0)).astype(F)
    p = cl.hemmed(p, [[j for j in range(m - 1, -1, -1)] + [r * m for r in range(1, n)]], 0.018, 0.03)

    def put(p):
        cl.lay(p, coat, 0.5)
        P = p.P
        a = np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + 0.03))
        h = cl.drawn(np.stack([a * 0.26, P[:, 2]], 1), JERK, 0.015, 0.0105) + 0.0090 * cl.pipe(a * 2.6 + 2 * P[:, 2]) * s.step(0.790, 0.655, P[:, 2])
        r = p.at["rim"]
        h = h + 0.0050 * b.ridge(r - 0.82, 0.16) - 0.0045 * b.ridge(r - 0.44, 0.10) + 0.008 * (s.noise(P, 7, 5) - 0.5)
        p.P = (P + s.unit(p.D) * (h * (1 - p.at["in"]))[:, None]).astype(F)
        k = p.at["back"]
        p.P += (k * 0.03)[:, None] * np.where((P[:, 2:3] < 0.70), A(0, 0, 1), np.sign(P[:, 0:1]) * A(1, 0, 0))
        return p
    return p, put


def lacing():
    """A cord through five pairs of holes, crossed, tied at the top with its ends hanging."""
    ps = []
    f = lambda x, z: float(b.reach(coat, A(0, -0.03, z)[None], A(x, -0.34, 0)[None], 0.5)[0])       # noqa: E731

    def on(x, z, off):
        d = s.unit(A(x, -0.34 + 0.03, 0))
        return A(0, -0.03, z) + d * (float(b.reach(coat, A(0, -0.03, z)[None], d[None], 0.5)[0]) + off)
    g = lambda z: float(gapes(np.array([z], F))[0]) + 0.022                                        # noqa: E731
    line = []
    for i in range(4):
        z0, z1 = 0.885 + i * 0.062, 0.885 + (i + 1) * 0.062
        for q in (1, -1):
            c = np.array([on(-g(z0) * q, z0, 0.004), on(-g(z0) * q * 0.45, z0 + 0.016, 0.006 + 0.003 * q), on(g(z1) * q * 0.45, z1 - 0.016, 0.006 + 0.003 * q), on(g(z1) * q, z1, 0.004)])
            line.append((c, 0.0068))
    zt = 0.885 + 4 * 0.062
    for q in (1, -1):
        line.append((np.array([on(g(zt) * q, zt, 0.005), on(0.012 * q, zt - 0.004, 0.016), on(0.026 * q, zt - 0.050, 0.014), on(0.034 * q, zt - 0.100 - 0.012 * q, 0.008)]), 0.0062))
        line.append((np.array([on(0.0, zt - 0.004, 0.018), on(0.034 * q, zt + 0.014, 0.022), on(0.050 * q, zt - 0.012, 0.018), on(0.006 * q, zt - 0.006, 0.020)]), 0.0058))
    for c, r in line:
        c = s.curve(c, 5)
        n = 4
        t = s.unit(np.gradient(c, axis=0))
        M = [s.frame(t[i], (0, -1, 0)) for i in range(5)]
        a = 2 * np.pi * np.arange(n) / n
        P = np.concatenate([c[i] + (np.cos(a)[:, None] * M[i][2] + np.sin(a)[:, None] * M[i][1]) * r for i in range(5)])
        p = b.Piece("lace", np.repeat(c, n, 0), P - np.repeat(c, n, 0), b.sheet(5, n, True), at=dict(u=np.repeat(np.linspace(0, 1, 5), n)))
        p.P = P.astype(F)
        ps.append(p)
    return b.join(ps, "lace"), lambda p: p


# ---------------------------------------------------------------- belt and what hangs on it
def over(P):
    return coat(P) - 0.014


def belt():
    pts, d = hoop(over, 0.792, 0.012, 28, -0.03)
    return cl.band("belt", pts, d, 0.043, 0.020), lambda p: p


def buckle():
    pts, d = hoop(over, 0.792, 0.012, 28, -0.03)
    c, n = pts[0] + d[0] * 0.018, d[0]
    M = np.stack([A(1, 0, 0), s.unit(np.cross(n, A(1, 0, 0))), n])
    f = frame_("buckle", 0.040, 0.034, 0.0098, 0.018, c, M)
    t = rod("tongue", c + A(-0.040, -0.012, 0), c + A(0.046, -0.016, 0), 0.0080, 0.0064)
    return b.join([f, t], "buckle"), lambda p: p


def loop():
    """The loop at the back of his belt where the taper rides."""
    c = s.curve([(-0.140, 0.185, 0.825), (-0.146, 0.285, 0.858), (-0.215, 0.315, 0.866), (-0.268, 0.245, 0.858), (-0.236, 0.115, 0.825)], 9)
    n = 5
    t = s.unit(np.gradient(c, axis=0))
    a = 2 * np.pi * np.arange(n) / n
    P = np.concatenate([c[i] + (np.cos(a)[:, None] * s.frame(t[i])[2] * 1.5 + np.sin(a)[:, None] * s.frame(t[i])[1] * 0.7) * 0.0135 for i in range(9)])
    p = b.Piece("loop", np.repeat(c, n, 0), P - np.repeat(c, n, 0), b.sheet(9, n, True))
    p.P = P.astype(F)
    return p, lambda p: p


PQ = s.rot((0, 0, 1), 36)
P_AT = A(0.246, -0.182, 0.700)


def bag(q):
    d = s.box(q, (0, 0, 0), (0.078, 0.048, 0.072), 0.038)
    return d - 0.006 * np.sin(q[:, 0] * 60 + 1) * s.step(0.03, -0.04, q[:, 2]) - 0.004 * s.step(-0.02, -0.06, q[:, 2])


def purse(p):
    p.L = p.P
    p.O, p.P = p.O @ PQ + P_AT, (p.P @ PQ + P_AT).astype(F)
    p.D = p.D @ PQ
    return p


def pouch():
    """A fat little bag with a flap, a strap and a bone toggle."""
    n = 12
    el = np.radians(np.array([-90, -62, -34, -8, 20, 48, 90], F))
    O, D = [], []
    for e in el[1:-1]:
        a = 2 * np.pi * np.arange(n) / n
        D.append(np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e) * 0.7, a * 0 + np.sin(e)], 1))
    D = np.concatenate(D + [[(0, 0, -1), (0, 0, 1)]])
    q = b.sheet(5, n, True).tolist() + [[i, (i + 1) % n, 5 * n, 5 * n] for i in range(n)] + [[4 * n + (i + 1) % n, 4 * n + i, 5 * n + 1, 5 * n + 1] for i in range(n)]
    p = b.Piece("pouch", np.zeros((len(D), 3)), D, q)
    p.seams = {(r * n + n // 2, (r + 1) * n + n // 2) for r in range(4)} | {(4 * n + i, 4 * n + (i + 1) % n) if i < n - 1 else (4 * n, 4 * n + n - 1) for i in range(n)}

    def put(p):
        b.cast(p, bag, 0.2)
        return purse(p)
    return p, put


def flap():
    x = np.linspace(-1, 1, 7)
    t = np.array([0.0, 0.35, 0.62, 0.82, 1.0], F)

    def f(i, j):
        u = np.interp(j, np.arange(7), x)
        k = np.interp(i, np.arange(5), t)
        a = np.radians(b.lerp(170, -12 - 20 * (1 - u * u), k))                                      # from behind, over the top, down the front
        o = np.stack([u * 0.055, a * 0, a * 0 + 0.012], 1)
        return o.astype(F), (o + np.stack([u * 0.03, -np.cos(a), np.sin(a)], 1) * 0.2).astype(F)
    p = cl.loft("flap", f, 5, 7)
    p.at["rim"] = ((p.at["i"] == 4) | (p.at["j"] == 0) | (p.at["j"] == 6)).astype(F)
    p = cl.hemmed(p, [[r * 7 for r in range(5)] + [28 + c for c in range(1, 7)] + [r * 7 + 6 for r in (3, 2, 1, 0)]], 0.009, 0.01)

    def put(p):
        p.O, T = f(p.at["i"], p.at["j"])
        p.D = T - p.O
        b.cast(p, bag, 0.2)
        r = p.at["rim"]
        p.P = (p.P + s.unit(p.D) * (0.0105 + 0.003 * b.ridge(r - 0.85, 0.15) - 0.0095 * p.at["in"])[:, None]).astype(F)
        return purse(p)
    return p, put


def toggle():
    ps = [rod("bone", (-0.024, -0.071, -0.012), (0.024, -0.071, -0.012), 0.0095, 0.0085, 6), slab((0, -0.062, 0.010), (0.034, 0.011, 0.0055), np.stack([A(0, 0, 1), A(1, 0, 0), A(0, 1, 0)]))]
    p = b.join(ps, "toggle")
    p.at["bone"] = np.concatenate([np.full(len(x.O), float(x.name == "bone"), F) for x in ps])
    return p, purse


def rope():
    """His coil: three turns of three-strand rope and the strap that ties them, on the hip. It has a mesh of its own: the
    page puts it away while he throws it."""
    ps = []
    c0 = A(-0.372, 0.020, 0.655)
    for i, (x, R) in enumerate(((0.034, 0.100), (0.0, 0.107), (-0.034, 0.101))):
        a = 2 * np.pi * np.arange(16) / 16
        ps.append(b.ringed(c0 + np.stack([x + 0.006 * np.sin(a + i * 2), R * np.sin(a), R * np.cos(a)], 1), 6, 0.0205))
    p = b.join(ps, "rope")

    def put(p):
        th, ph = np.arctan2(p.at["sn"], p.at["cs"]), np.arctan2(p.at["sa"], p.at["ca"])
        tw = np.abs(np.cos(1.5 * (ph + th * 5)))
        d = p.P - p.O
        p.P = (p.O + s.unit(d) * (0.0170 + 0.0065 * tw ** 0.7)[:, None]).astype(F) if hasattr(p, "fine") or len(p.P) > 400 else p.P
        p.at["tw"] = tw.astype(F)
        return p
    return p, put


def tie():
    p = cl.band("tie", A(-0.372, 0.020, 0.655) + np.array([(0.058, 0, 0.105), (0.040, 0, 0.140), (0.0, 0, 0.150), (-0.040, 0, 0.140), (-0.058, 0, 0.105), (-0.044, 0, 0.076), (0, 0, 0.070), (0.044, 0, 0.076)], F) * A(1, 1, 1),
                np.array([(1, 0, 0), (0.6, 0, 0.8), (0, 0, 1), (-0.6, 0, 0.8), (-1, 0, 0), (-0.6, 0, -0.8), (0, 0, -1), (0.6, 0, -0.8)], F), 0.020, 0.007, rows=(0,))
    return p, lambda p: p


# ---------------------------------------------------------------- breeches, shin cloths, feet
def wool(P):
    X = b.mirror(P)
    d = s.ell(X, (0, 0.0, 0.690), (0.262, 0.200, 0.135))
    l, _ = s.tube(X, [(0.120, 0.0, 0.680), (0.172, -0.012, 0.540), (0.184, -0.008, 0.405), (0.172, 0.004, 0.325), (0.171, 0.006, 0.285)], [0.158, 0.150, 0.138, 0.100, 0.086], 22)
    return s.smin(d, l, 0.05)


def breeches():
    ax = lambda z: (float(np.interp(z, (0.29, 0.40, 0.54, 0.68), (0.171, 0.180, 0.172, 0.140))), float(np.interp(z, (0.29, 0.40, 0.54), (0.006, -0.006, -0.010))))     # noqa: E731
    p, cast, end = cl.trousers(wool, (0.800, 0.735, 0.665), (0.590, 0.535, 0.480, 0.430, 0.385, 0.345, 0.310, 0.286), 0.560, ax, 10)
    p = cl.hemmed(p, [end + end[:1]], 0.016, 0.02)

    def put(p):
        cast(p)
        P = p.P
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        al = np.arctan2(x - 0.175, -(y + 0.002))
        X = np.stack([al * 0.13, z], 1)
        L = [((-0.38, 0.585), (-0.24, 0.550), (-0.10, 0.540)), ((-0.40, 0.545), (-0.26, 0.495), (-0.10, 0.478)), ((0.40, 0.575), (0.28, 0.520), (0.14, 0.505)), ((0.40, 0.520), (0.27, 0.465), (0.10, 0.450)), ((-0.20, 0.435), (-0.06, 0.412), (0.08, 0.418)),
             ((0.06, 0.560), (0.18, 0.575), (0.30, 0.555)), ((-0.34, 0.460), (-0.22, 0.425), (-0.12, 0.415)), ((0.36, 0.440), (0.24, 0.405), (0.10, 0.395)), ((-0.05, 0.470), (0.04, 0.462), (0.13, 0.474))]
        h = sum(cl.drawn(X + A(k * 0.13 * 2 * np.pi, 0), L, 0.018, 0.0140) for k in (-1, 0, 1))
        pl = cl.pipe(al * 13 / (2 * np.pi) + 0.6 * s.noise(P, 5, 3))
        h = h + 0.0165 * pl * s.step(0.445, 0.335, z) * s.step(0.275, 0.300, z) + 0.0085 * pl * s.step(0.660, 0.760, z)
        h = h + 0.010 * (s.noise(P, 6, 6) - 0.5)
        h = h * (1 - p.at["in"]) - 0.014 * p.at["in"]
        p.P = (P + s.unit(p.D) * h[:, None]).astype(F)
        p.P[:, 0] = np.maximum(p.P[:, 0], 0)
        p.P[:, 2] += 0.02 * p.at["back"]
        return p
    return p, put


def wrap():
    """A strip of linen wound round the shin, over and over itself."""
    n = 12
    z = np.array([0.305, 0.282, 0.262, 0.240, 0.218, 0.196, 0.176, 0.166], F)

    def f(i, j):
        a = 2 * np.pi * j / n + np.pi
        zz = np.interp(i, np.arange(8), z) + 0.008 * np.sin(a)
        o = np.stack([a * 0 + 0.171, a * 0 + 0.012, zz], 1).astype(F)
        return o, o + np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * 0.1, a
    p = turn(cl.loft("wrap", lambda i, j: f(i, j)[:2], 8, n, True), n)
    p.seams = {(r * n, (r + 1) * n) for r in range(7)}
    p = cl.hemmed(p, [[7 * n + j for j in range(n)] + [7 * n]], 0.010, 0.01)

    def put(p):
        O, T, a = f(p.at["i"], swing(p, n))
        p.O, p.D = O, T - O
        t = (O[:, 2] + 0.0062 * a + 0.006 * np.sin(a + 1)) / 0.0345
        w = t - np.floor(t)
        r = 0.0795 + 0.010 * np.cos((O[:, 2] - 0.235) / 0.055 * 1.2) + 0.0085 * (1 - w) ** 0.6 + 0.0012 * np.sin(w * 22) + 0.003 * (s.noise(T, 20, 2) - 0.5)
        p.at["w"] = w.astype(F)
        p.P = (O + s.unit(p.D) * (r - 0.010 * p.at["in"])[:, None]).astype(F)
        return p
    return p, put


def sole_(P):
    return gb._foot(P)[0]


def foot():
    """Bare: a narrow heel, ankle bones, an instep, and three long toes with a claw on each."""
    mid = np.array([(0.012, 0.215), (0.014, 0.165), (0.014, 0.118), (0.000, 0.084), (-0.030, 0.068), (-0.068, 0.058), (-0.106, 0.050), (-0.140, 0.044)], F)
    tilt = np.radians(np.array([0, 4, 22, 48, 68, 80, 86, 90], F))
    x0 = 0.176
    tx = [(x0 + x * 0.92, -0.168 + 0.10 * abs(x + 0.02), 0.038, x, r, l) for x, r, l in gb.TOES]
    O, D, far, q, over_ = [], [], [], [], []

    def add(o, d, w=0.3):
        O.append(A(*o)), D.append(s.unit(A(*d))), far.append(w)
        return len(O) - 1
    top = np.radians(np.array([-62, -42, -21, 0, 21, 42, 62]))
    ang = np.concatenate([top, [np.pi / 2], np.pi - top[::-1], [-np.pi / 2]])                       # over from the inner side to the outer, the outer side, back under, the inner side
    rows = []
    for (y, z), t in zip(mid, tilt):
        f = A(0, -np.cos(t), np.sin(t))
        x = 0.171 + 0.010 * s.step(-0.06, -0.14, np.array([y], F))[0]
        w = 0.35 * s.step(-0.08, -0.14, np.array([y], F))[0]
        rows.append([add((x + w * 0.09 * np.sin(a), y, z), np.cos(a) * f + np.sin(a) * A(1, 0, 0)) for a in ang])
    m = 16
    for r in range(len(rows) - 1):
        for i in range(m):
            q.append([rows[r][i], rows[r][(i + 1) % m], rows[r + 1][(i + 1) % m], rows[r + 1][i]]), over_.append(i < 7 or i == 15)
    J = []
    for x, y, z, sx, r, l in tx:
        u = s.unit(A(sx * 0.55, -1, 0))
        a = A(x, y, z)
        J.append((a, a + u * l * 0.52 + A(0, 0, 0.012), a + u * l + A(0, 0, -0.010), u, r))
    wt, wb, wm, ct, cb = [], [], [], [], []
    for i in range(4):
        if 0 < i < 3:
            o = (J[i - 1][0] + J[i][0]) / 2 + A(0, 0.015, 0)
            wt.append(add(o, (0, -0.55, 1), 0.10)), wb.append(add(o, (0, -0.9, -1), 0.10)), wm.append(add(o, (0, -1, 0), 0.06))
        else:
            a, e, _, u, r = J[0 if i == 0 else 2]
            sg = -1 if i == 0 else 1
            wt.append(add(a, (sg, 0, 1), 0.08)), wb.append(add(a, (sg, 0, -1), 0.08)), wm.append(add(a, (sg, 0, 0), 0.08))
    for a, e, _, u, r in J:
        ct.append(add(a, (0, 0, 1), 0.08)), cb.append(add(a, (0, 0, -1), 0.08))
    fr = [wt[0], ct[0], wt[1], ct[1], wt[2], ct[2], wt[3], wm[3], wb[3], cb[2], wb[2], cb[1], wb[1], cb[0], wb[0], wm[0]]
    for i in range(m):
        q.append([rows[-1][i], rows[-1][(i + 1) % m], fr[(i + 1) % m], fr[i]]), over_.append(i < 7 or i == 15)
    R8 = np.radians([0, 45, 90, 135, 180, 225, 270, 315])
    for t, (a, e, g, u, r) in enumerate(J):
        prev = [ct[t], wt[t + 1], wm[t + 1], wb[t + 1], cb[t], wb[t], wm[t], wt[t]]
        for o, tt in ((b.lerp(a, e, 0.45), u), (b.lerp(a, e, 0.80), u), (e, u), (b.lerp(e, g, 0.25), u), (b.lerp(e, g, 0.72), s.unit(g - e))):
            sd = s.unit(np.cross(tt, A(0, 0, 1)))
            sd = sd * np.sign(sd[0])
            v = np.cross(sd, tt)
            v = v * np.sign(v[2])
            rg = [add(o, v * np.cos(k) + sd * np.sin(k), r * 1.5) for k in R8]
            q += [[prev[i], prev[(i + 1) % 8], rg[(i + 1) % 8], rg[i]] for i in range(8)]
            over_.extend([np.cos(k + 0.39) > 0 for k in R8])
            prev = rg
        rg = [add(g - tt * 0.004, tt * 1.2 + (v * np.cos(k) + sd * np.sin(k)) * 0.85, r * 1.4) for k in R8]
        q += [[prev[i], prev[(i + 1) % 8], rg[(i + 1) % 8], rg[i]] for i in range(8)]
        q += [[rg[0], rg[1], rg[2], rg[3]], [rg[0], rg[3], rg[4], rg[7]], [rg[4], rg[5], rg[6], rg[7]]]
        over_.extend([np.cos(k + 0.39) > 0 for k in R8] + [True, False, False])
    n = len(O)
    p = b.Piece("foot", O, D, q)
    p.seams = b.between(p.Q, np.array(over_)) | {(rows[r][15], rows[r + 1][15]) for r in range(3)}
    b.cast(p, sole_, np.array(far, F))
    loose = np.zeros(n, bool)
    loose[wt + wb + wm + ct + cb + rows[-1]] = True
    b.settle(p, sole_, loose, 8, 0.002)

    def put(p):
        p.P = b.press(p.P, sole_, 0.0015, 4, 0.02)
        return p
    return p, put


def toenails():
    ps = []
    for x, r, l in gb.TOES:
        a = A(0.176 + x * 0.92, -0.168 + 0.10 * abs(x + 0.02), 0.038)
        u = s.unit(A(x * 0.55, -1, 0))
        e = a + u * l + A(0, 0, -0.010)
        c0 = e + A(0, 0, r * 0.42) - u * r * 0.2
        ps.append(b.horn([c0 - u * r * 0.35, c0 + u * r * 0.9 + A(0, 0, r * 0.15), c0 + u * r * 1.9 - A(0, 0, r * 0.55)], (r * 0.60, r * 0.54, r * 0.04), (0, 0, 1), 6, 4))
    return b.join(ps, "toenail"), lambda p: p


# ---------------------------------------------------------------- bracers
def bracer():
    n = 14
    X = np.array([0.594, 0.598, 0.612, 0.635, 0.665, 0.698, 0.735, 0.770, 0.788, 0.800, 0.803], F)
    R = np.array([0.074, 0.088, 0.0915, 0.0850, 0.0805, 0.0760, 0.0710, 0.0660, 0.0665, 0.0640, 0.0530], F)

    def f(i, j):
        a = 2 * np.pi * j / n
        x, r = np.interp(i, np.arange(11), X), np.interp(i, np.arange(11), R)
        c = np.stack([x, x * 0 - 0.058, x * 0 + 1.362], 1).astype(F)
        d = np.stack([a * 0, np.sin(a), -np.cos(a) * 0.94], 1).astype(F)
        return c, c + d * r[:, None].astype(F), a, x
    p = turn(cl.loft("bracer", lambda i, j: f(i, j)[:2], 11, n, True), n)
    p.seams = {(r * n, (r + 1) * n) for r in range(10)}

    def put(p):
        O, T, a, x = f(p.at["i"], swing(p, n))
        d = s.unit(T - O)
        h = 0.0045 * (b.ridge(x - 0.612, 0.007) + b.ridge(x - 0.789, 0.007)) - 0.0035 * (b.ridge(x - 0.627, 0.005) + b.ridge(x - 0.775, 0.005))
        h = h + 0.0050 * (s.noise(T, 13, 1) - 0.5) - 0.0030 * (b.ridge(x - 0.652, 0.019) + b.ridge(x - 0.742, 0.019))
        p.O, p.D, p.P = O, T - O, (T + d * h[:, None]).astype(F)
        return p
    return p, put


def straps():
    """Two straps round each bracer, each with a buckle on the outer side."""
    ps = []
    for x0 in (0.652, 0.742):
        r = float(np.interp(x0, (0.635, 0.665, 0.698, 0.735, 0.770), (0.0850, 0.0805, 0.0760, 0.0710, 0.0660))) - 0.0005
        n = 14
        a = 2 * np.pi * np.arange(n) / n
        d = np.stack([a * 0, np.sin(a), -np.cos(a) * 0.94], 1).astype(F)
        ps.append(cl.band("strap", A(x0, -0.058, 1.362) + d * r, d, 0.0145, 0.0070, rows=(0,)))
    p = b.join(ps, "strap")
    return p, lambda p: p


def tacks():
    ps = []
    for x0 in (0.652, 0.742):
        r = float(np.interp(x0, (0.635, 0.698, 0.770), (0.0850, 0.0760, 0.0660))) + 0.006
        n = s.unit(A(0, -0.80, 0.60))
        M = np.stack([A(1, 0, 0), np.cross(n, A(1, 0, 0)), n])
        ps.append(frame_("tack", 0.0165, 0.0135, 0.0045, 0.0075, A(x0, -0.058, 1.362) + n * r, M))
    return b.join(ps, "tack"), lambda p: p


PARTS = dict(
    head=(head, "whole", 2, dict(dense=2.6, full=True, game=1)), lid=(lid, "mirror", 2, dict(dense=2.2)), eye=(eye, "mirror", 2, dict(dense=2.4)), teeth=(teeth, "one", 1, dict(dense=1.4)), ear=(ear, "mirror", 3, dict(dense=1.45)), ring=(ring_, "one", 1, dict(dense=1.0)),
    hood=(hood, "whole", 3, dict(dense=1.2, calm=6)), shade=(shade, "whole", 1, dict(dense=0.25, sees=False)), cowl=(cowl, "one", 3, dict(dense=0.75, calm=5)), mantle=(mantle, "one", 3, dict(dense=1.0, calm=4)),
    belly=(belly, "whole", 2, dict(dense=1.0)), arm=(arm, "mirror", 3, dict(dense=1.1)), hand=(hand, "mirror", 3, dict(dense=1.8)), claw=(claw, "mirror", 1, dict(dense=1.2)),
    jerkin=(jerkin, "whole", 3, dict(dense=1.0, calm=6)), lace=(lacing, "one", 0, dict(dense=0.7)), belt=(belt, "one", 2, dict(dense=1.0)), buckle=(buckle, "one", 0, dict(dense=1.6, hard=True)), loop=(loop, "one", 1, dict(dense=0.7)),
    pouch=(pouch, "one", 2, dict(dense=1.2)), flap=(flap, "one", 2, dict(dense=1.3)), toggle=(toggle, "one", 0, dict(dense=1.2, hard=True)),
    breeches=(breeches, "whole", 3, dict(dense=0.95, calm=8)), wrap=(wrap, "mirror", 3, dict(dense=1.0, calm=4)), foot=(foot, "mirror", 2, dict(dense=1.4)), toenail=(toenails, "mirror", 1, dict(dense=1.3)),
    bracer=(bracer, "mirror", 3, dict(dense=1.1)), strap=(straps, "mirror", 1, dict(dense=1.0)), tack=(tacks, "mirror", 0, dict(dense=1.4, hard=True)),
    rope=(rope, "one", 2, dict(dense=0.7, group="rope")), tie=(tie, "one", 1, dict(dense=0.7, group="rope")),
)

# ---------------------------------------------------------------- paint
SKIN, WARM = ("#3f5722", "#7f9f3c", "#bccd66"), "#b5863c"
HOOD, TRIM, LINING = ("#2a1c14", "#5e4330", "#957358"), ("#35241a", "#725439", "#a88a68"), ("#0f0a08", "#1f1511", "#35261f")
JERKIN, STRAP, BRACER, BELT = ("#3a1a0e", "#7c3f22", "#bd7844"), ("#1b100b", "#38231a", "#6e4a32"), ("#2b160e", "#5b3520", "#9a663f"), ("#1c100b", "#41281a", "#80593a")
BREECH, LINEN, POUCH, FLAP = ("#2a2430", "#594d60", "#8b7b8d"), ("#7d6642", "#cdb887", "#f3e6c4"), ("#56300f", "#a8682f", "#e0a562"), ("#46260f", "#8a5026", "#c4854a")
BRASS, ROPE, LACE = ("#5a370f", "#c08c34", "#ffe7a2"), ("#7a5c30", "#c4a262", "#eedaa4"), ("#75552e", "#cba56a", "#f5e0b0")
CLAW, BONE, TOOTH = ("#1c1310", "#4a382e", "#a3907c"), ("#8f7448", "#dcc794", "#fff4d4"), ("#97722f", "#e2cb92", "#fbf1d2")


def hide(k, mat, wear=0.5, seed=0, f=9, rough=0.62):
    c = k.three(mat, f, 0.18, 0.10, 0.60, 0.80, 0.70, seed)
    rub = np.clip(k.edge * 1.5 - 0.25, 0, 1) * s.step(0.25, 0.65, s.noise(k.P, 22, seed + 7))
    c = pt.over(c, mat[2], wear * rub)
    c = pt.over(c, mat[2], 0.16 * s.step(0.62, 0.80, s.noise(k.P, (45, 45, 20), seed + 2)))
    return c, rough - 0.20 * rub + 0.10 * k.dent + 0.05 * pt.wander(k.P, 30, 4), k.grain(1, 0.06)


def cloth(k, mat, seed=0, f=8, weave=0.12):
    c = k.three(mat, f, 0.15, 0.13, 0.50, 0.75, 0.66, seed, 0.24)
    c = pt.over(c, mat[2], 0.30 * np.clip(k.edge * 1.6 - 0.3, 0, 1) * s.step(0.3, 0.7, s.noise(k.P, 24, seed + 1)))              # rubbed where it stands up
    return c, 0.90 + 0.04 * pt.wander(k.P, 40, 3), k.grain(1, weave)


def flesh(k, seed=0):
    """Green, thicker and yellower where the sun gets it, brown-red where the blood is near, cracked and freckled."""
    P = k.P
    c = pt.skin(k, SKIN, WARM, 5.0, seed, 0.50)
    c = pt.over(c, "#5f7f34", 0.35 * np.clip(-k.N[:, 2], 0, 1))
    crack = s.step(0.045, 0.0, np.abs(s.noise(P, 19, 7) - 0.5)) * s.step(0.40, 0.60, s.noise(P, 5.6, 9))
    c = pt.glaze(c, "#747c40", 0.24 * crack)
    c = pt.glaze(c, "#77834a", 0.50 * s.spots(P, 13, 0.25, 4))
    return c


def paint(name, P, N, at):
    n = len(P)
    zero, one = np.zeros(n, F), np.ones(n, F)
    if name == "eye":
        q = s.unit(P - world(HEAD.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ GAZE.T
        g, x, z = at["gaze"], q[:, 0], q[:, 2]
        c = pt.mix(zero[:, None] + pt.hexa("#ffb52a"), pt.hexa("#e07a18"), s.step(34, 66, g))
        t = np.arctan2(z, x)
        i = pt.mix(zero[:, None] + pt.hexa("#ff8c10"), pt.hexa("#ffd34a"), np.clip(0.62 * s.step(0.25, -0.35, z) + 0.30 * (0.5 + 0.5 * np.sin(t * 21 + 3 * np.sin(t * 6))) * s.step(9, 26, g), 0, 1))
        i = pt.over(i, "#a84808", 0.70 * s.step(24, 30, g))
        c = pt.mix(c, i, s.step(32, 30, g))
        c = c * (1 - 0.22 * s.step(0.14, 0.44, z))[:, None]
        c = pt.over(c, "#120906", s.step(1.06, 0.92, np.hypot(x / 0.105, z / 0.215)))
        c = pt.over(c, "#fffbe8", s.step(0.090, 0.060, np.hypot(x + 0.17, z - 0.13)))
        return c, np.full(n, 0.10, F), zero, None
    k = pt.Look(P, N, at, 45.0)
    if name == "head":
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        g0 = old(L)
        g = g0 * A(1, 1, 1)
        g[:, 0] = np.abs(g[:, 0])
        sp = lambda c, r, p=2.0: np.exp(-s.norm((g - A(*c)) / A(*r)) ** p)                       # noqa: E731
        k.ao = np.clip(0.26 + 0.74 * k.ao, 0, 1)                                                 # the hood's own shade comes from the page's light: painted in as well, the face went black by day
        c = flesh(k)
        c = pt.over(c, SKIN[2], 0.16)
        c = pt.over(c, "#c79340", 0.66 * sp((0, -0.371, -0.100), (0.060, 0.085, 0.078)))          # the nose, ripe at its tip
        c = pt.over(c, "#c4632f", 0.26 * sp((0, -0.385, -0.140), (0.030, 0.040, 0.034)))
        c = pt.over(c, "#e3ba66", 0.42 * sp((0, -0.345, -0.036), (0.013, 0.05, 0.050)))
        c = pt.over(c, "#ad763b", 0.40 * sp((0.150, -0.200, -0.050), (0.042, 0.08, 0.022)))
        c = pt.over(c, SKIN[2], 0.35 * sp((0.110, -0.235, 0.092), (0.060, 0.05, 0.014)))
        c = pt.over(c, "#33491c", 0.42 * sp(gb.EYE.c, (0.092, 0.13, 0.080), 6))                    # sunk eyes
        c = pt.over(c, "#3c5421", 0.45 * sp((0.160, -0.20, -0.112), (0.034, 0.09, 0.030)))
        _, red = HEAD.lips(L)
        y = np.interp(np.abs(L[:, 0]), HEAD.mx, HEAD.my)
        lip = s.step(-0.010, 0.010, red) * (L[:, 1] < y + 0.07) * (np.abs(L[:, 0]) < HEAD.mo["w"] * 1.03)
        c = pt.over(c, "#76603a", 0.62 * lip)
        c = pt.over(c, "#a08a52", 0.35 * lip * np.clip(N[:, 2], 0, 1))
        c = pt.over(c, "#6b2a26", s.step(3.2, 4.0, at["mr"]))
        c = pt.over(c, "#2b0d0e", s.step(4.5, 5.4, at["mr"]))
        c = pt.over(c, "#8a5a38", 0.6 * s.step(2.2, 3.0, at["er"]) * (L[:, 2] < 0.0))
        for w, r in gb.WARTS:
            c = pt.over(c, "#a07c3e", 0.65 * s.step(r * 1.5, r * 0.8, s.norm(g0 - w)))
        br, t = b.near(g[:, [0, 2]], ((0.044, 0.094), (0.110, 0.110), (0.176, 0.098)))
        c = pt.over(c, "#26260f", 0.80 * b.ridge(br, 0.013) * b.taper(t, 0.2, 0.4) * (g[:, 1] < -0.12) * np.clip(0.5 + s.noise(g0, (150, 40, 60), 13), 0, 1))
        c = pt.over(c, "#1f100c", 0.9 * s.step(0.003, -0.004, s.ell(g, (0.0275, -0.330, -0.119), (0.0100, 0.022, 0.0100), s.rot((0, 0, 1), 18))))
        return c, 0.50 + 0.06 * pt.wander(P, 24, 2) - 0.12 * lip, zero, k.grain(1, 0.05)
    if name == "lid":
        c = pt.over(pt.lid(k, at, SKIN, WARM, "#1d150d"), "#46602a", 0.16)                         # as dark as the socket it shuts
        return c, np.full(n, 0.5, F), zero, None
    if name == "ear":
        u, v, fr = at["u"], at["v"], at["fr"]
        c = flesh(k, 3)
        ins = s.step(0.45, 0.75, fr) * s.step(0.90, 0.76, np.abs(v)) * s.step(0.02, 0.14, u)
        pk = pt.mix(zero[:, None] + pt.hexa("#c5836a"), pt.hexa("#74402f"), np.clip(1.25 * (1 - k.ao) + 0.60 * s.step(0.30, 0.0, u) + 0.35 * k.dent, 0, 1))
        pk = pt.over(pk, "#e6ae90", 0.40 * np.clip(k.edge * 1.4, 0, 1))
        pk = pt.glaze(pk, "#a0584a", 0.60 * at["vein"])
        c = pt.mix(c, pk, ins)
        c = pt.over(c, SKIN[0], 0.35 * s.step(0.75, 1.0, u))
        c = pt.over(c, "#dce585", 0.45 * s.step(0.84, 0.97, np.abs(v)) * s.step(0.05, 0.2, u) * k.ao)
        return c, 0.52 + 0.05 * pt.wander(P, 24, 2), zero, k.grain(1, 0.04)
    if name == "teeth":
        u, pa = at["u"], at["part"]
        c = pt.mix(zero[:, None] + pt.hexa(TOOTH[0]), pt.hexa(TOOTH[2]), s.step(0.05, 0.70, u))
        c = pt.over(c, "#7a5626", 0.35 * s.step(0.55, 0.75, s.noise(P, (90, 90, 22), 3)) * s.step(0.8, 0.3, u))
        c = pt.over(c, "#a94c46", s.step(0.4, 0.6, pa))
        c = pt.over(c, "#c65f58", s.step(1.4, 1.6, pa))
        return c * (0.45 + 0.55 * np.clip(k.ao * 1.6, 0, 1))[:, None], np.full(n, 0.28, F), zero, None
    if name in ("belly", "arm", "hand", "foot"):
        c = flesh(k, 5)
        X = P.copy()
        X[:, 0] = np.abs(X[:, 0])
        rough = 0.54 + 0.05 * pt.wander(P, 24, 2)
        if name == "belly":
            c = pt.over(c, "#d9dd96", 0.62 * np.exp(-s.norm((X - A(0, -0.28, 0.96)) / A(0.12, 0.14, 0.17)) ** 2))
            c = pt.over(c, "#4a5a26", 0.7 * np.exp(-s.norm((X - A(0, -0.29, 0.905)) / A(0.015, 0.06, 0.012)) ** 2))
        if name == "arm":
            c = pt.over(c, "#cf8a4c", 0.45 * np.exp(-(s.norm((X - A(0.512, 0.010, 1.36)) / 0.042)) ** 2))
        if name == "foot":
            c = pt.over(c, "#cf8a4c", 0.40 * np.exp(-s.norm((X - A(0.180, 0.08, 0.030)) / A(0.10, 0.05, 0.03)) ** 2))
            c = pt.over(c, "#c08a48", 0.34 * s.step(-0.20, -0.27, P[:, 1]))
            c = pt.over(c, "#5b4a34", 0.55 * s.step(0.045, 0.004, P[:, 2]) * s.step(0.25, 0.7, s.noise(P, 14, 2) + 0.25 * (N[:, 2] < -0.4)))       # he goes barefoot
        if name == "hand":
            L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
            f = s.parts(lambda Q: np.stack([(lambda d: v * 1.0)(0) for d in (hv.field(Q, HANDS),) for v in (d["_knuckle"], d["_crease"], d["_bed"])], 1), L)
            pale = s.step(0.05, -0.12, L[:, 2]) * s.step(1.5, 0.9, L[:, 0])
            c = pt.over(c, "#d3d893", 0.66 * pale * (0.35 + 0.65 * k.ao))
            c = pt.over(c, "#c08a48", 0.24 * f[:, 0] * (1 - pale))
            c = pt.glaze(c, "#6d6a34", 0.32 * f[:, 1])
            c = pt.over(c, "#a8763c", 0.34 * np.exp(-(np.maximum(f[:, 2], 0) / 0.16) ** 2))
            c = pt.glaze(c, "#4c4a28", 0.55 * s.step(0.030, 0.0, f[:, 2]))
        return c, rough, zero, k.grain(1, 0.05)
    if name in ("claw", "toenail"):
        u = at["u"]
        c = pt.mix(zero[:, None] + pt.hexa(CLAW[1]), pt.hexa(CLAW[0]), s.step(0.25, 0.9, u))
        c = pt.over(c, CLAW[2], 0.55 * s.step(0.25, 0.0, u) + 0.40 * np.clip(N[:, 2], 0, 1) ** 3 * s.step(0.9, 0.4, u))
        c = pt.over(c, CLAW[2], 0.22 * s.step(0.6, 0.8, s.noise(P, 60, 4)))
        return c, np.full(n, 0.30, F), zero, None
    if name == "shade":
        return zero[:, None] + pt.hexa("#1d130d"), np.full(n, 0.95, F), zero, None
    if name in ("hood", "cowl", "mantle"):
        c, rough, bump = cloth(k, HOOD, dict(hood=1, cowl=2, mantle=3)[name])
        c = pt.over(c, HOOD[0], 0.32 * s.step(0.58, 0.76, s.noise(P, 7, 12)))                      # old stains
        c = pt.over(c, "#7a5a3c", 0.20 * s.step(0.60, 0.78, s.noise(P, 5, 14)))                     # and the sun's fading
        if name == "hood":
            r, inn, bk = at["rim"], at["in"], at["back"]
            g = old(np.stack([at["L0"], at["L1"], at["L2"]], 1))
            t = s.step(0.60, 0.72, r) * (inn < 0.6)
            tr, _, _ = cloth(k, TRIM, 6, 12)
            c = pt.mix(c, tr, t)
            a = np.arctan2(g[:, 0], g[:, 2] + 0.08)
            c = pt.glaze(c, "#4a3224", 0.75 * pt.line(r - 0.63, 0.035))
            c = pt.over(c, "#c9a876", 0.70 * pt.line(r - 0.68, 0.022) * pt.dashes(a, 13) * (inn < 0.3))
            sm = (g[:, 2] > -0.02) * (g[:, 1] > -0.22) * (r < 0.4)
            c = pt.glaze(c, "#4f3a2c", 0.8 * pt.line(g[:, 0], 0.0050) * sm)
            c = pt.over(c, "#b08e64", 0.60 * pt.line(np.abs(g[:, 0]) - 0.0145, 0.0026) * pt.dashes(g[:, 1] + g[:, 2], 26) * sm)
            c = pt.over(c, LINING[1], s.step(0.4, 0.9, inn) * s.step(0.0, 0.25, bk + inn - 0.8))
            c = pt.over(c, LINING[0], 0.8 * s.step(0.15, 0.6, bk))
        if name == "mantle":
            i = at["i"]
            c = pt.over(c, HOOD[2], 0.45 * s.step(4.86, 4.97, i) * (at["in"] < 0.4))
            c = pt.over(c, "#b08e64", 0.62 * pt.line(i - 4.74, 0.035) * pt.dashes(np.arctan2(P[:, 0], P[:, 1] + 0.03) / 6.283, 70) * (at["in"] < 0.4))
            c = pt.over(c, HOOD[0], 0.35 * s.step(1.2, 0.2, i))
        return c, rough, zero, bump
    if name == "jerkin":
        c, rough, bump = hide(k, JERKIN, 0.55, 2, 7)
        r, on = at["rim"], at["in"] < 0.4
        z, a = P[:, 2], np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + 0.03))
        c = pt.over(c, JERKIN[2], 0.45 * s.step(0.80, 1.0, r) * on)
        c = pt.over(c, "#e6c48a", 0.85 * pt.line(r - 0.58, 0.040) * pt.dashes(z + a * 0.25, 40) * on)
        c = pt.glaze(c, "#5c3a28", 0.7 * pt.line(a - 1.70, 0.012))
        c = pt.over(c, "#e6c48a", 0.70 * pt.line(np.abs(a - 1.70) - 0.045, 0.011) * pt.dashes(z, 40))
        for i in range(5):
            z0 = 0.885 + i * 0.062
            h = np.hypot(np.abs(P[:, 0]) - float(gapes(np.array([z0], F))[0]) - 0.022, z - z0) + (P[:, 1] > -0.1)
            c = pt.over(c, "#d9a441", s.step(0.0135, 0.0110, h))
            c = pt.over(c, "#1d0f0a", s.step(0.0072, 0.0056, h))
        return c, rough, zero, bump
    if name in ("belt", "strap", "bracer", "loop", "pouch", "flap", "tie"):
        mat = dict(belt=BELT, strap=STRAP, bracer=BRACER, loop=BELT, pouch=POUCH, flap=FLAP, tie=STRAP)[name]
        c, rough, bump = hide(k, mat, 0.62, dict(belt=7, strap=8, bracer=9, loop=10, pouch=11, flap=12, tie=13)[name], 10)
        if name == "belt":
            a = np.arctan2(P[:, 0], -(P[:, 1] + 0.03))
            c = pt.over(c, "#d8b27a", 0.75 * pt.line(np.abs(at["across"]) - 0.74, 0.060) * pt.dashes(a / 6.283, 76) * (at["h"] > 0.8))
            for h in (0.30, 0.44, 0.58):
                c = pt.over(c, "#120a07", s.step(0.0095, 0.0070, np.hypot((a - h) * 0.29, at["across"] * 0.043)) * (at["h"] > 0.8))
        if name == "bracer":
            x = np.abs(P[:, 0])
            a = np.arctan2(P[:, 1] + 0.058, P[:, 2] - 1.362) / 6.283
            c = pt.over(c, "#d8b27a", 0.75 * (pt.line(x - 0.6345, 0.0030) + pt.line(x - 0.7680, 0.0030)) * pt.dashes(a, 30))
            c = pt.glaze(c, "#5a3a2a", 0.5 * (pt.line(x - 0.652, 0.022) + pt.line(x - 0.742, 0.022)))
        if name == "flap":
            r = at["rim"]
            c = pt.over(c, "#f0d3a0", 0.80 * pt.line(r - 0.55, 0.07) * pt.dashes(at["L0"] + at["L2"], 95) * (at["in"] < 0.4))
        return c, rough, zero, bump
    if name in ("buckle", "tack", "ring"):
        c = k.three(BRASS, 20, 0.12, 0.18, 0.7, 0.8, 0.8, 3)
        return c, 0.32 + 0.14 * k.dent + 0.05 * pt.wander(P, 40, 2), np.full(n, 0.88, F), None
    if name == "lace":
        c = k.three(LACE, 30, 0.10, 0.2)
        return pt.glaze(c, "#7a5a34", 0.4 * s.step(0.0, -0.8, np.sin(at["u"] * 60))), np.full(n, 0.7, F), zero, None
    if name == "toggle":
        c = k.three(BONE, 30, 0.12, 0.15)
        return pt.mix(k.three(BELT, 20, 0.12), c, s.step(0.4, 0.6, at["bone"])), np.full(n, 0.5, F), zero, None
    if name == "rope":
        c = k.three(ROPE, 14, 0.12, 0.14, 0.5, 0.8, 0.6)
        c = pt.glaze(c, "#7a5830", 0.70 * s.step(0.45, 0.05, at["tw"]))
        return pt.over(c, ROPE[2], 0.40 * s.step(0.6, 1.0, at["tw"])), np.full(n, 0.88, F), zero, k.grain(1, 0.12)
    if name == "wrap":
        c, rough, bump = cloth(k, LINEN, 4, 10)
        w = at["w"]
        c = pt.over(c, "#6b5636", 0.70 * s.step(0.90, 1.0, w) + 0.45 * s.step(0.10, 0.0, w))
        c = pt.over(c, "#8a7046", 0.35 * s.step(0.55, 0.75, s.noise(P, 12, 5)))
        return c, rough, zero, bump
    if name == "breeches":
        c, rough, bump = cloth(k, BREECH, 5, 8, 0.15)
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        c = pt.over(c, "#8a7a6a", 0.22 * b.ridge(z - 0.40, 0.05) * (y < -0.03) * s.step(0.4, 0.7, s.noise(P, 20, 3)))
        r = np.stack([x - 0.190, z - 0.492], 1) @ np.array([[0.98, 0.17], [-0.17, 0.98]], F)          # the patch on his left thigh
        d = np.maximum(np.abs(r[:, 0]) - 0.055, np.abs(r[:, 1]) - 0.050)
        fr = (y < -0.02) * 1.0
        pa, _, _ = cloth(k, ("#5f4a2c", "#a88b54", "#d8c288"), 8, 14)
        c = pt.mix(c, pa, s.step(0.0025, -0.0025, d) * fr)
        c = pt.glaze(c, "#4f3a30", 0.75 * pt.line(d, 0.0045) * fr)
        c = pt.over(c, "#f0dcaa", 0.95 * pt.line(d + 0.001, 0.0085) * fr * s.step(0.35, 0.7, np.cos((r[:, 0] + r[:, 1]) * 300)))
        c = pt.glaze(c, "#57474d", 0.6 * pt.line(np.arctan2(y + 0.01, np.abs(x) - 0.171) - 0.1, 0.030) * (np.abs(x) > 0.17))
        return c, rough, zero, bump
    raise KeyError(name)


# ---------------------------------------------------------------- the layout's own needs
def density(name, p):
    if name == "head":
        z, r = p.L[:, 2], p.at["ring"]
        w = 1 - 0.45 * s.step(-0.62, -0.74, z)
        w = w * (1 - 0.35 * s.step(-0.12, 0.05, p.L[:, 1]))
        return np.where(r[:, 0] > 1.5, w * np.where(r[:, 1] > 3.5, 0.5, 1.2), w).astype(F)
    if name == "hood":
        return (1 - 0.55 * p.at["back"] - 0.25 * s.step(0.10, 0.30, p.L[:, 1])).astype(F)
    return None


def spread(name, p):
    return opened(p)


def opened(p):
    """The face opened out like a map. The net has lost its crown, so the rows are found by where the points lie."""
    L = p.L
    q = np.stack([np.arctan2(L[:, 0], -(L[:, 1] - 0.05)) * 0.40, L[:, 2] * 1.0], 1).astype(np.float64)
    grid = p.at["row0"]
    q[:, 0] = np.where(grid >= 0, np.radians(p.at["az"]) * 0.40, q[:, 0])
    q[:, 1] = np.where(grid >= 0, -grid * 0.052, q[:, 1])
    free = grid < 0
    a = np.concatenate([p.Q[:, k] for k in range(4)] + [p.Q[:, (k + 1) % 4] for k in range(4)])
    c = np.concatenate([p.Q[:, (k + 1) % 4] for k in range(4)] + [p.Q[:, k] for k in range(4)])
    m = len(q)
    cnt = np.bincount(a, minlength=m).clip(1)[:, None]
    mid = (np.abs(L[:, 0]) < 1e-3) & free
    q[free] = q[~free].mean(0)
    for _ in range(1500):
        w = np.stack([np.bincount(a, q[c, i], m) for i in range(2)], 1) / cnt
        q[free] = w[free]
        q[mid, 0] = 0
    return q


# ---------------------------------------------------------------- weights
BONES = ["hips", "spine", "chest", "head", "jaw", "hood_brim", "rope", "pouch.1", "belt_loop"] + [f"ear.{x}.{k}" for x in "lr" for k in (1, 2)] + [f"{n}.{x}" for x in "lr" for n in ("eye", "lid", "upperarm", "lowerarm", "wrist", "hand", "upperleg", "lowerleg", "foot", "toes")] + \
        [f"{f}.{k}.{x}" for x in "lr" for f in ("index", "middle", "ring", "little", "thumb") for k in (1, 2, 3)]


def torso(P):
    z = P[:, 2]
    h, c = s.step(0.74, 0.92, z), s.step(1.06, 1.26, z)
    return {"hips": 1 - h, "spine": h * (1 - c), "chest": h * c}


def legs(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = s.step(0.745, 0.600, z - 0.20 * np.clip(np.abs(x) - 0.17, 0, 0.1))
    n = s.step(0.455, 0.315, z)
    d = z - 0.55 * np.clip(-y - 0.02, 0, 0.12)
    f = s.step(0.185, 0.090, d)
    t = s.step(-0.075, -0.150, y) * f
    out = {"hips": 1 - a}
    l = s.step(-0.045, 0.045, x)
    for q, k in (("l", l), ("r", 1 - l)):
        out["upperleg." + q], out["lowerleg." + q], out["foot." + q], out["toes." + q] = a * (1 - n) * k, a * n * (1 - f) * k, a * n * f * (1 - t) * k, a * n * f * t * k
    return out


def jaw(L, r, mk):
    x, y, z = np.abs(L[:, 0]), L[:, 1], L[:, 2]
    w = HEAD.mo["w"]
    zl = np.where(x < w, HEAD.zm(x), np.interp(y, (-0.30, 0.05), (float(HEAD.zm(np.array([w], F))[0]), -0.18)))
    j = s.step(0.4, -1.0, (z - zl) / np.where(x < w * 1.05, 0.018, 0.07)) * s.step(0.06, -0.18, y) * s.step(-0.80, -0.62, z)
    return np.where(r > 0.5, np.where(mk < 0.48, 0.0, np.where(mk > 0.52, 1.0, 0.5)), j)


def weights(name, P, p):
    one = np.ones(len(P), F)
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    if name == "head":
        kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
        j = jaw(p.L, np.where(kind > 1.5, r - 0.5, 0), np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi)
        n = s.step(-0.62, -0.78, p.L[:, 2])
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "chest": n}
    if name == "teeth":
        return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
    if name in ("eye", "lid"):
        return {name + ".l": one}
    if name in ("ear", "ring"):
        g = old(p.L)
        t = np.maximum(0, (np.abs(g[:, 0]) - 0.205) / 0.50) if name == "ear" else one * 0.22
        a, c = s.step(0, 0.18, t), s.step(0.24, 0.78, t)
        return {"head": 1 - a, "ear.l.1": a * (1 - c), "ear.l.2": a * c}
    if name in ("hood", "shade"):
        g = old(p.L)
        k = s.step(-0.12, -0.26, g[:, 1]) * s.step(0.02, 0.10, g[:, 2])
        n = 0.75 * s.step(-0.22, -0.40, g[:, 2])
        return {"hood_brim": k, "head": (1 - k) * (1 - n), "chest": (1 - k) * n}
    if name == "cowl":
        a = 0.35 * s.step(1.47, 1.58, z)
        return {"chest": 1 - a, "head": a}
    if name == "mantle":
        a = 0.50 * s.step(0.20, 0.40, x) * s.step(1.50, 1.40, z)
        return {"chest": 1 - a, "upperarm.l": a * (P[:, 0] > 0), "upperarm.r": a * (P[:, 0] <= 0)}
    if name in ("belly", "jerkin", "lace"):
        return torso(P)
    if name == "arm":
        a, e = s.step(0.170, 0.290, x), s.step(0.440, 0.575, x)
        return {"chest": 1 - a, "upperarm.l": a * (1 - e), "lowerarm.l": a * e}
    if name in ("bracer", "strap", "tack"):
        return {"lowerarm.l": one}
    if name in ("hand", "claw"):
        nm, W = hv.weights(p.L, HANDS)
        if name == "claw":
            tip = [i for i, q in enumerate(nm) if q.endswith(".3")]
            own = np.stack([s.norm(p.L - J[3]) for _, J, _, _ in hv.digits(HANDS)], 1).argmin(1)
            W = np.zeros_like(W)
            W[np.arange(len(W)), np.array(tip)[own]] = 1
        k = s.step(0.02, -0.26, p.L[:, 0])
        out = {f"{q}.l": W[:, i] * (1 - k) for i, q in enumerate(nm)}
        out["lowerarm.l"] = k
        return out
    if name in ("belt", "buckle", "loop"):
        return {"hips": one}
    if name in ("pouch", "flap", "toggle"):
        return {"pouch.1": one}
    if name in ("rope", "tie"):
        return {"rope": one}
    if name in ("breeches", "wrap", "foot", "toenail"):
        return legs(P)
    raise KeyError(name)


# ---------------------------------------------------------------- the file
FILE, NAME = "goblin__lp.glb", "goblin"
_ease = dict(f=(26, 38, 24), more=(0, 4, 8, 12), close=0.50, t=(8, 14, 16), across=20)              # half closed: a hand that is always about to take hold of something
REST = dict(l=_ease, r=_ease)
CROWN, CHIN, IRIS, NOSE_W = (0.262 - 0.018) / G, (-0.312 - 0.018) / G, 29.0, 0.064 / G
