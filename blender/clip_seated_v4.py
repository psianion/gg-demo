"""What the five do at the table, one after the other (clip_table_v4.py turns it into keys).

GM: right hand on the trackpad, left drumming by his mug. p1: leans on her elbow, cheek on her fist, a die turning in
her other fingers. p2: sits tall, both hands about a mug, and drinks. p3: writes, stops, thinks with the pencil at her
chin, tucks her hair back. p4: sits back behind one forearm and rattles dice in his fist.
"""
import importlib
import math

import numpy as np
from mathutils import Matrix

import clip_table_v4 as tb

importlib.reload(tb)
from clip_core_v4 import G, V, axes, bell, smooth  # noqa: E402
from clip_table_v4 import PAD, TOP, Act  # noqa: E402

S = math.sin


def pad(x, y):
    """A place on the trackpad, from its middle, in the laptop's own ways."""
    return tuple(tb.LAP_M @ V((x, y - 0.070, PAD)))


def mirrored(h):
    m = dict(h)
    for k in ("at", "d", "u", "pole"):
        if k in m:
            m[k] = (-m[k][0],) + tuple(m[k][1:])
    return m


def alt(h, **kw):
    return dict(h, **kw)


# ---------------------------------------------------------------- hands on things
POINT = G((17, 22, 14), (0, 1, 3, 5), 0.4, (4, 10, 12), 10, each={0: (20, 28, 18)})        # one finger down on the pad
TAP = G((17, 22, 14), (0, 1, 3, 5), 0.4, (4, 10, 12), 10, each={0: (-2, 26, 17)})
TWO = G((17, 22, 14), (0, 1, 3, 5), 0.4, (4, 10, 12), 10, each={0: (19, 26, 17), 1: (19, 24, 15)})
REST = G((12, 22, 14), (0, 3, 6, 9), 0.4, (2, 8, 10), 6)
KNUCKLES = G((66, 84, 46), (0, 0, 2, 4), 0.9, (16, 28, 34), 34)
PINCH = G((44, 44, 22), (0, 8, 18, 26), 0.6, (6, 18, 16), 30)
DIEFIST = G((44, 44, 22), (0, 30, 32, 32), 0.8, (6, 18, 16), 30)
PEN = G((40, 44, 20), (0, 10, 20, 26), 0.8, (8, 20, 16), 30)
MUG = G((34, 40, 26), (0, 0, 2, 4), 0.7, (0, 14, 18), 24)
MUG2 = G((26, 34, 22), (0, 2, 4, 8), 0.5, (0, 10, 14), 16)
RATTLE = G((58, 70, 40), (0, 0, 2, 4), 0.85, (12, 26, 30), 40)
PEEK = G((26, 40, 26), (0, 4, 8, 12), 0.5, (0, 8, 10), 8)
FIST = G((74, 88, 52), (0, 0, 1, 2), 0.95, (22, 34, 42), 46)
SPREAD = G((-6, 6, 6), (0, 2, 4, 6), -0.15, (-8, 0, 4), -4)
CRISP = G((40, 38, 18), (0, 6, 22, 30), 0.7, (6, 16, 14), 30)


# ---------------------------------------------------------------- how each one sits
def sits(who):
    """The pose a person's loop starts from and every act of theirs leaves and comes back to."""
    if who == "gm":
        return dict(
            body=dict(root=(0.160, -0.120, 0, 4, 3, -4), spine=(4, 2, -1), chest=(4, 1, 1), tilt=(2, 4, 0), shrug=(0.004, 0, 0, 0)), look="screen",
            r=dict(space="room", at=pad(-0.012, -0.008), d=(0.52, 0.84, 0.14), u=(-0.08, -0.12, 1), by="index", zk=0.9, z=TOP + 0.046, pole=(-0.9, 0.2, -0.2)), rg=POINT,
            l=dict(at=(0.215, -0.455, TOP + 0.014), d=(-0.42, -0.90, 0), u=(0.12, 0, 1), table=1.0, zk=0.8, pole=(0.8, 0.1, -0.3)), lg=REST)
    if who == "p1":
        return dict(
            body=dict(root=(0.008, -0.140, 0.022, 7, 4, -6), spine=(5, 3, -6), chest=(3, 2, -8), tilt=(0, 11, -10), shrug=(0.006, 0.034, 0, 0)), look="screen",
            l=dict(space="head", at=(0.082, -0.050, 1.036), d=(-0.42, 0.26, 0.86), u=(0.76, -0.60, 0.30), by="middle.1", plant=(0.100, -0.500, TOP + 0.043), pole=(0.6, -0.6, 0)), lg=KNUCKLES,
            r=dict(at=(-0.186, -0.405, TOP + 0.050), d=(0.22, -0.92, -0.30), u=(-0.45, -0.20, 0.86), by="pinch", zk=0.8, pole=(-0.8, 0.1, -0.4)), rg=PINCH)
    if who == "p2":
        return dict(
            body=dict(root=(0.030, 0.020, 0, 3, 3, -2), spine=(1, 2, 0), chest=(2, 0, -3), tilt=(0, 3, 0), shrug=(0, 0, 0, 0)), look="gm",
            r=dict(at=(-0.014, -0.325, TOP + 0.040), d=(0.42, -0.90, 0.04), u=(-0.90, -0.42, 0.10), by="palm", zk=0.9, pole=(-0.8, 0.2, -0.4)), rg=MUG,
            l=dict(at=(0.112, -0.344, TOP + 0.036), d=(-0.62, -0.78, 0.0), u=(0.76, -0.60, 0.24), by="palm", zk=0.9, pole=(0.8, 0.0, -0.4)), lg=MUG2)
    if who == "p3":
        return dict(
            body=dict(root=(0.055, -0.035, 0, 7, 1, 0), spine=(5, -2, 4), chest=(5, -2, 4), tilt=(1, -5, 0), shrug=(0, 0, 0.004, 0)), look="us",
            r=dict(space="head", at=(-0.040, -0.150, 0.935), d=(0.42, 0.34, 0.84), u=(-0.50, -0.80, 0.35), by="pinch", zk=0.9, pole=(-0.5, -0.5, -0.6)), rg=PEN,
            l=dict(at=(0.085, -0.385, TOP + 0.012), d=(-0.62, -0.78, 0), u=(0.06, 0, 1), table=1.0, zk=1.0, pole=(0.8, 0.1, -0.3)), lg=REST)
    return dict(
        body=dict(root=(0.110, 0.020, 0, -7, -1, 0), spine=(-3, -3, 4), chest=(-1, -2, 6), tilt=(1, 5, 0), shrug=(0, 0.010, 0.006, 0)), look="screen",
        l=dict(at=(0.110, -0.350, TOP + 0.014), d=(-0.20, -0.98, 0), u=(0.05, -0.05, 1), table=1.0, zk=1.0, pole=(0.8, -0.2, -0.2)), lg=REST,
        r=dict(at=(-0.075, -0.290, 0.905), d=(0.45, -0.62, 0.62), u=(-0.62, -0.62, 0.20), by="palm", pole=(-0.35, 0.5, -0.8)), rg=RATTLE)


def _keys(b, moves):
    """{channel: keys} from the sitting pose and what each move adds to it: [(frame, {channel: (added...)})]."""
    out = {}
    for k in set(b) | {k for _, m in moves for k in m}:
        base = np.array(b.get(k, (0,) * Act.WIDTH[k]), float)
        ks = [(0, base)]
        for f, m in moves:
            if k in m:
                ks.append((f, base + np.array(m[k], float)))
        out[k] = ks
    return out


def shake(f, f0, f1, amp, hz):
    """A hand's rattle between two frames."""
    e = float(smooth((f - f0) / 4)) * float(smooth((f1 - f) / 5))
    p = (f - f0) / 24 * math.tau * hz
    return (V((0.35 * S(p * 0.5 + 0.4), 0.25 * S(p + 1.0), S(p))) * amp * e, (9 * S(p + 0.7) * e, 7 * S(p * 0.5) * e, 0))


def plus(*xs):
    o, r = V(), np.zeros(3)
    for x in xs:
        o, r = o + x[0], r + np.array(x[1])
    return o, tuple(r)


# ---------------------------------------------------------------- the resting loops
def rest_gm():
    s = sits("gm")
    b, R, L = s["body"], s["r"], s["l"]
    on = lambda x, y, **k: alt(R, at=pad(x - 0.012, y - 0.008), arc=(0, 0, 0), **k)                  # noqa: E731
    n = 384
    right = [(0, R, POINT), (40, R, POINT), (52, on(0.022, 0.012), POINT), (74, on(0.030, 0.004), POINT), (88, on(0.004, -0.010), POINT), (120, on(0.004, -0.010), POINT),
             (124, on(0.004, -0.010), TAP), (128, on(0.004, -0.010), POINT), (190, on(0.004, -0.010), TWO), (196, on(0.006, 0.014), TWO), (206, on(0.006, 0.014), TWO), (214, on(0.004, -0.012), TWO),
             (222, on(0.006, 0.012), TWO), (262, on(0.006, 0.012), POINT), (276, on(-0.012, 0.006), POINT), (330, on(-0.012, 0.006), POINT), (350, R, POINT)]
    away = alt(L, at=(0.245, -0.450, TOP + 0.014), d=(-0.30, -0.95, 0))
    beard = dict(space="head", at=(0.018, -0.150, 0.905), d=(-0.55, 0.10, 0.80), u=(0.35, -0.90, 0.25), by="index", zk=0.7, pole=(0.6, -0.5, -0.6))
    STROKE = G((30, 34, 18), (0, 6, 12, 18), 0.6, (0, 10, 12), 8)
    left = [(0, L, REST), (150, L, REST), (174, beard, STROKE), (184, alt(beard, at=(0.012, -0.158, 0.885)), STROKE), (194, beard, STROKE), (208, alt(beard, at=(0.012, -0.158, 0.882)), STROKE), (232, alt(beard, at=(0.014, -0.150, 0.900)), STROKE),
            (256, away, REST), (320, away, REST), (346, L, REST)]

    def drum(f, side):                                       # little finger to index, twice, and again later
        g = np.zeros(22)
        if side == "l":
            for start in (60, 74, 88, 282, 295):
                for i in range(4):
                    k = bell(f, start + (3 - i) * 2.6, 3.4)
                    g[i * 3] -= 20 * k
                    g[i * 3 + 1] += 6 * k
        return g
    moves = [(30, {}), (60, dict(tilt=(3, -2, 0))), (96, dict(tilt=(0, 2, 0), chest=(-1, 1, 0))), (150, dict(spine=(0, 0, 0), root=(0,) * 6)), (178, dict(root=(0.004, -0.004, 0, -1, 1, 0), spine=(0, 0, 0), tilt=(-2, 4, 0), shrug=(0.012, 0, 0, 0))),
             (236, dict(root=(0.004, -0.004, 0, -1, 1, 0), spine=(0, 0, 0), tilt=(-1, 4, 0), shrug=(0.012, 0, 0, 0))), (270, dict(root=(0, -0.004, 0, 1, 0, 0), spine=(0, 0, 0), tilt=(3, 0, 0), shrug=(0, 0, 0, 0))), (330, dict(root=(0, -0.004, 0, 1, 0, 0), tilt=(2, -2, 0), chest=(1, 0, 0)))]
    look = [(0, "screen"), (100, "p3"), (142, "screen"), (176, "p4"), (222, "screen"), (300, "p2"), (328, "screen")]
    return Act("gm", n, True, _keys(b, moves), look, dict(l=left, r=right), None, breaths=4, seed=1, head=0.8, curl=drum)


def rest_p1():
    s = sits("p1")
    b, R, L = s["body"], s["r"], s["l"]
    n = 432
    low = alt(R, at=(-0.182, -0.422, TOP + 0.030))
    look_at = alt(R, at=(-0.150, -0.340, 0.865), d=(0.40, -0.74, 0.54), u=(-0.80, -0.50, -0.10), zk=0.5)
    right = [(0, R, PINCH), (110, R, PINCH), (126, low, PINCH), (180, low, PINCH), (200, look_at, PINCH), (262, look_at, PINCH), (284, R, PINCH), (360, alt(R, at=(-0.190, -0.420, TOP + 0.052)), PINCH), (404, R, PINCH)]

    def roll(f, side):                                       # the die goes round under her thumb
        g = np.zeros(22)
        if side == "r":
            e = sum(bell(f, c, h) for c, h in ((52, 34), (150, 22), (232, 26), (330, 30)))
            p = f / 24 * math.tau * 0.9
            g[0:3] = np.array((7, -9, 4)) * S(p) * e
            g[3:6] = np.array((7, -9, 4)) * S(p + 2.0) * e
            g[16:19] = np.array((4, 9, 7)) * S(p + 3.6) * e
        return g

    def more(f):
        e = sum(bell(f, c, h) for c, h in ((52, 34), (150, 22), (232, 26), (330, 30)))
        p = f / 24 * math.tau * 0.45
        return dict(r=(V((0.003 * S(p), 0, 0.002 * S(2 * p))) * e, (5 * S(p) * e, 6 * S(p + 1) * e, 0)))
    moves = [(90, {}), (126, dict(tilt=(1.5, 0, 0), root=(0, 0, 0, 0.5, 0, 0))), (184, dict(tilt=(1.5, 0, 0), root=(0, 0, 0, 0.5, 0, 0))), (208, dict(tilt=(-1, 1, 0), root=(0.004, 0.004, 0, -1, 1, 0), chest=(-1, 1, 1))), (270, dict(tilt=(0, 1, 0), root=(0.004, 0.004, 0, -1, 1, 0), chest=(-1, 1, 1))),
             (310, dict(root=(0, 0, 0, 0, 0, 0), tilt=(0, 0, 0), chest=(0, 0, 0))), (360, dict(shrug=(-0.004, 0, 0.006, 0), tilt=(1, -2, 0))), (404, dict(shrug=(0, 0, 0, 0), tilt=(0, 0, 0)))]
    look = [(0, "screen"), (84, "gm"), (128, "own"), (176, "screen"), (212, "own2"), (256, "us"), (318, "p4"), (352, "screen")]
    return Act("p1", n, True, _keys(b, moves), look, dict(l=[(0, L, KNUCKLES)], r=right), more, breaths=5, seed=2, head=0.30, curl=roll, lively=0.35)

SIP = dict(space="head", at=(-0.058, -0.180, 0.915), d=(0.62, -0.62, 0.42), u=(-0.80, -0.52, 0.18), by="palm", pole=(-0.8, -0.1, -0.5), zk=0.0)


def rest_p2():
    s = sits("p2")
    b, R, L = s["body"], s["r"], s["l"]
    n = 480
    blow = alt(R, at=(-0.012, -0.280, TOP + 0.120), zk=0.4)
    drink = alt(SIP, at=(-0.056, -0.168, 0.944), d=(0.62, -0.42, 0.66), u=(-0.80, -0.36, 0.42))
    right = [(0, R, MUG), (150, R, MUG), (176, blow, MUG), (196, blow, MUG), (214, SIP, MUG), (224, drink, MUG), (244, drink, MUG), (258, SIP, MUG), (290, R, MUG)]
    flat = alt(L, at=(0.105, -0.345, TOP + 0.014), d=(-0.72, -0.70, 0), u=(0.05, 0, 1), table=1.0)
    left = [(0, L, MUG2), (158, L, MUG2), (188, flat, REST), (300, flat, REST), (326, L, MUG2)]

    def tap(f, side):
        g = np.zeros(22)
        if side == "l":
            for c in (60, 72, 366, 378, 390):
                g[0:3] += np.array((-16, 4, 0)) * bell(f, c, 5)
        else:
            g[16:19] += np.array((0, -8, -8)) * (bell(f, 104, 16) + bell(f, 420, 18))
        return g
    moves = [(60, dict(tilt=(2, -4, 0))), (120, dict(tilt=(-1, -2, 0), root=(0, 0, 0, 0, -2, 0))), (168, dict(root=(0, 0, 0, 0, 0, 0), chest=(0, 0, 0))), (200, dict(tilt=(5, -2, 0), chest=(2, 0, 0))), (226, dict(tilt=(-9, -2, 0), chest=(-2, 0, 0))), (244, dict(tilt=(-10, -2, 0), chest=(-2, 0, 0))),
             (270, dict(tilt=(3, -1, 0), chest=(0, 0, 0))), (330, dict(tilt=(-2, 3, 0), root=(0.004, 0, 0, -1, 3, 0), shrug=(0, 0, 0, 0))), (400, dict(tilt=(0, 2, 0), root=(0.004, 0, 0, -1, 3, 0))), (446, dict(tilt=(0, 0, 0), root=(0,) * 6))]
    look = [(0, "gm"), (70, "screen"), (112, "mid"), (160, "mug"), (212, "us"), (268, "gm"), (340, "p1"), (384, "screen"), (440, "gm")]
    return Act("p2", n, True, _keys(b, moves), look, dict(l=left, r=right), None, breaths=5, seed=3, head=0.7, curl=tap, lively=0.7)

NIB = dict(at=(-0.045, -0.402, TOP + 0.030), d=(0.28, -0.92, -0.26), u=(-0.62, -0.10, 0.78), by="pinch", zk=1.0, pole=(-0.8, 0.1, -0.4))


def rest_p3():
    s = sits("p3")
    b, R, L = s["body"], s["r"], s["l"]
    n = 408
    out = alt(R, at=(-0.056, -0.172, 0.930))
    end = alt(NIB, at=(0.012, -0.402, TOP + 0.030), arc=(0, 0, 0))
    right = [(0, R, PEN), (24, R, PEN), (30, out, PEN), (36, R, PEN), (42, out, PEN), (48, R, PEN), (96, R, PEN), (122, NIB, PEN), (170, end, PEN), (180, alt(NIB, at=(-0.045, -0.418, TOP + 0.030)), PEN), (216, alt(end, at=(-0.006, -0.418, TOP + 0.030)), PEN),
             (236, alt(NIB, at=(-0.020, -0.350, TOP + 0.085), d=(0.30, -0.85, 0.35)), PEN), (330, alt(NIB, at=(-0.020, -0.350, TOP + 0.085), d=(0.30, -0.85, 0.35)), PEN), (360, R, PEN)]
    ear = dict(space="head", at=(0.108, -0.055, 1.045), d=(-0.42, 0.40, 0.80), u=(0.80, -0.50, 0.30), by="index", pole=(-0.25, -1.0, -0.5))
    side = dict(at=(0.172, -0.345, 0.945), d=(-0.35, -0.30, 0.88), u=(0.75, -0.62, 0.25), by="palm", pole=(0, -0.5, -0.85))                # up past her cheek, not through it
    back = alt(ear, at=(0.112, 0.012, 1.020), d=(-0.30, 0.66, 0.66))
    left = [(0, L, REST), (100, L, REST), (130, alt(L, at=(0.070, -0.420, TOP + 0.012)), REST), (230, alt(L, at=(0.070, -0.420, TOP + 0.012)), REST), (252, side, REST), (270, ear, REST), (283, back, REST), (291, back, REST), (308, side, REST), (328, L, REST)]

    def more(f):                                             # small letters while she writes
        e = float(smooth((f - 122) / 6)) * float(smooth((170 - f) / 4)) + float(smooth((f - 181) / 4)) * float(smooth((216 - f) / 4))
        p = f / 24 * math.tau
        tw = bell(f, 280, 40)                                # the pencil wags while her other hand is at her hair
        return dict(r=(V((0.0018 * S(p * 2.3), 0.0030 * S(p * 3.1 + 1), 0)) * e, (10 * S(p * 1.6) * tw, 14 * S(p * 1.6 + 0.6) * tw, 0)))
    moves = [(60, dict(tilt=(-3, 2, 0))), (96, dict(tilt=(0, 0, 0), chest=(0, 0, 0), root=(0,) * 6)), (126, dict(tilt=(-4, -3, 0), chest=(1, 0, -2), root=(0, 0, 0.016, 0, 1, 0))), (218, dict(tilt=(-4, -2, 0), chest=(1, 0, -2), root=(0, 0, 0.016, 0, 1, 0))),
             (264, dict(tilt=(-3, 2, 0), chest=(-2, 2, 2), root=(0, 0.006, 0, -2, 3, 0))), (296, dict(tilt=(-4, 7, 0), chest=(-2, 2, 2), root=(0, 0.006, 0, -2, 3, 0))), (350, dict(tilt=(0, 0, 0), chest=(0, 0, 0), root=(0,) * 6))]
    look = [(0, "us"), (56, "gm"), (110, "sheet"), (156, "screen"), (174, "sheet"), (222, "p4"), (272, "gm"), (324, "screen"), (372, "us")]
    return Act("p3", n, True, _keys(b, moves), look, dict(l=left, r=right), more, breaths=5, seed=4, head=0.6)


def rest_p4():
    s = sits("p4")
    b, R, L = s["body"], s["r"], s["l"]
    n = 360
    up = alt(R, at=(-0.045, -0.265, 0.965))
    show = alt(R, at=(-0.040, -0.310, 0.880), d=(0.55, -0.80, 0.22), u=(-0.45, -0.20, -0.87))
    right = [(0, R, RATTLE), (62, R, RATTLE), (74, up, RATTLE), (108, up, RATTLE), (134, show, PEEK), (176, show, PEEK), (190, show, RATTLE), (212, R, RATTLE)]
    left = [(0, L, REST), (196, L, REST), (216, alt(L, at=(0.125, -0.345, TOP + 0.014), d=(-0.10, -0.99, 0)), REST), (318, alt(L, at=(0.125, -0.345, TOP + 0.014), d=(-0.10, -0.99, 0)), REST), (342, L, REST)]

    def more(f):
        return dict(r=plus(shake(f, 14, 44, 0.012, 3.4), shake(f, 74, 108, 0.018, 4.0), shake(f, 236, 262, 0.010, 3.2), shake(f, 300, 322, 0.012, 3.6)))

    def pat(f, side):
        g = np.zeros(22)
        if side == "l":
            for c in (120, 131, 142):
                for i in range(4):
                    g[i * 3] -= 13 * bell(f, c + i * 0.6, 5)
        return g
    moves = [(60, dict(tilt=(-2, -3, 0))), (92, dict(tilt=(-3, -5, 0), chest=(-2, 0, 2), root=(0, 0, 0, -2, -1, 0))), (140, dict(tilt=(5, -4, 0), chest=(3, 0, 0), root=(0, -0.010, 0, 3, 0, 0))), (180, dict(tilt=(4, -4, 0), chest=(3, 0, 0), root=(0, -0.010, 0, 3, 0, 0))),
             (222, dict(tilt=(-2, 2, 0), chest=(-1, 0, 0), root=(0.006, 0.004, 0, -1, 4, 0))), (300, dict(tilt=(0, -2, 0), chest=(-1, 0, 0), root=(0.006, 0.004, 0, -1, 4, 0))), (342, dict(tilt=(0, 0, 0), chest=(0, 0, 0), root=(0,) * 6))]
    look = [(0, "screen"), (70, "gm"), (128, "palm4"), (184, "p1"), (240, "screen"), (290, "p3"), (326, "screen")]
    return Act("p4", n, True, _keys(b, moves), look, dict(l=left, r=right), more, breaths=4, breath=1.3, seed=5, head=0.6, curl=pat)


def _own(who, p):
    return tuple(tb.seat(who) @ V(p))

tb.PLACES.update(own=_own("p1", (-0.05, -0.45, 0.76)), own2=_own("p1", (-0.11, -0.36, 0.87)), sheet=_own("p3", (-0.02, -0.50, 0.80)), palm4=_own("p4", (-0.12, -0.32, 0.87)))
# p2 looks down into his mug
tb.PLACES.update(mug=_own("p2", (0.0, -0.40, 0.84)), mid=(-0.02, 0.10, 1.0))

RESTS = dict(gm=rest_gm, p1=rest_p1, p2=rest_p2, p3=rest_p3, p4=rest_p4)

# what each holds all through its clips: the bone, and the thing's place against the hand (see hold())
CARRY = dict(p1=("die", "r"), p2=("mug", "r"), p3=("pencil", "r"))
CRISP_AT = (30, 62)                                          # the frames of p4's snack between which the crisp is in his fingers


def hold(who, act, prop=None, s=None, f=0):
    """The place of what a person holds, in the axes of the hand bone that carries it, from the first pose of the loop."""
    R = act.R
    if prop is None:
        prop, s = CARRY[who]
    first, g = act.poses[f], act.shapes[s][f]
    H = first[f"hand.{s}"]
    sp = R.spots(s, g)
    w = first[f"wrist.{s}"]
    turn = w.to_3x3() @ R.m[f"wrist.{s}"].to_3x3().inverted()
    at = {k: w.translation + turn @ p for k, p in sp.items()}
    if prop in ("die", "crisp"):
        M = Matrix.Translation(at["pinch"])
    elif prop == "mug":                                      # upright in the pose at rest, against the palm
        out = turn @ (R.hand[s] @ V((0, 0, -1)))
        c = at["palm"] + V((out.x, out.y, 0)).normalized() * (0.0375 + 0.012)
        M = Matrix.Translation((c.x, c.y, TOP + 0.001)) @ Matrix.Rotation(math.radians(68), 4, "Z")
    else:                                                    # along the index finger's side, its point past the pinch
        a = at["pinch"]
        back = (at["index.1"] + turn @ (R.hand[s] @ V((0, 0, 0.012))) - a).normalized()
        x = -back
        y = V((0, 0, 1)).cross(x).normalized()
        M = Matrix((x, y, x.cross(y))).transposed().to_4x4()
        M.translation = a + back * 0.046
    return prop, f"hand.{s}", H.inverted() @ M


# ---------------------------------------------------------------- the short acts: each leaves the resting pose and comes back to it
def act_of(who, n, moves, look, l, r, more=None, curl=None, breaths=2, head=0.75, seed=20):
    s = sits(who)
    end = lambda ks, h, g: [(0, s[h], s[g])] + ks + [(n, s[h], s[g])]                          # noqa: E731
    b = _keys(s["body"], moves + [(n, {k: (0,) * Act.WIDTH[k] for k in set().union(*[m.keys() for _, m in moves])})])
    return Act(who, n, False, b, [(0, s["look"])] + look + [(n - 14, s["look"])], dict(l=end(l, "l", "lg"), r=end(r, "r", "rg")), more, breaths=breaths, seed=seed, head=head, curl=curl, lively=0.6)


def jolt(f, at, amp=0.010, hz=5.0, n=16):
    """A hand's shake after it stops."""
    if f < at:
        return V((0, 0, 0)), (0, 0, 0)
    t = (f - at) / 24
    e = math.exp(-5 * t)
    return V((0, 0, amp * S(t * hz * math.tau) * e)), (amp * 700 * S(t * hz * math.tau + 0.5) * e, 0, 0)


def laugh(f, f0, f1, hz=4.2):
    return S((f - f0) / 24 * math.tau * hz) * float(smooth((f - f0) / 6)) * float(smooth((f1 - f) / 10))


def talk(n, f0, f1, amp, seed):
    """The jaw while somebody speaks."""
    r = np.random.default_rng(seed)
    out, f = [(f0, 0.0)], f0 + 2
    while f < f1 - 4:
        out.append((f, amp * r.uniform(0.45, 1.0)))
        out.append((f + 3, amp * r.uniform(0.05, 0.3)))
        f += int(r.integers(5, 8))
    return out + [(f1, 0.0)]


def _jaw(act, keys):
    act.body["jaw"] = [(0, (0,))] + [(f, (a,)) for f, a in keys] + [(act.n, (0,))]
    return act


def gm_trackpad():
    s = sits("gm")
    R = s["r"]
    on = lambda x, y: alt(R, at=pad(x - 0.012, y - 0.008), arc=(0, 0, 0))                           # noqa: E731
    r = [(6, on(-0.008, -0.012), TWO), (15, on(0.012, 0.020), TWO), (19, on(0.012, 0.020), TWO), (26, on(-0.008, -0.010), TWO), (35, on(0.014, 0.022), TWO), (42, on(0.020, 0.006), POINT), (46, on(0.020, 0.006), TAP), (48, on(0.020, 0.006), POINT), (51, on(0.020, 0.006), TAP), (53, on(0.020, 0.006), POINT)]
    moves = [(16, dict(root=(0, -0.006, 0, 2, 0, 0), tilt=(3, 2, 0), brow=(0, 0))), (46, dict(root=(0, -0.006, 0, 2, 0, 0), tilt=(3, 1, 0), brow=(4, 7)))]
    return act_of("gm", 66, moves, [], [], r, head=0.85)


def gm_tell():
    s = sits("gm")
    open_ = dict(at=(0.320, -0.430, 0.920), d=(-0.10, -0.90, 0.42), u=(0.40, 0.45, -0.80), by="palm", pole=(0.8, 0.2, -0.6))
    wide = alt(open_, at=(0.450, -0.330, 0.960), d=(0.45, -0.78, 0.42), u=(0.45, 0.70, -0.55))
    ask = alt(open_, at=(0.300, -0.460, 0.895), d=(-0.25, -0.93, 0.25), u=(0.30, 0.20, -0.93))
    OPEN = G((4, 12, 10), (0, 3, 7, 12), 0.1, (-6, 2, 6), 0)
    l = [(16, open_, OPEN), (24, open_, OPEN), (44, wide, OPEN), (60, wide, OPEN), (74, ask, OPEN), (84, ask, OPEN)]
    moves = [(18, dict(root=(0, 0.010, 0, -3, 1, 3), tilt=(-2, 2, 0), brow=(5, 5), shrug=(0.010, 0, 0, 0))), (44, dict(root=(0, 0.006, 0, -2, 2, 5), tilt=(-3, 4, 0), brow=(7, 3), shrug=(0.004, 0, 0, 0))),
             (62, dict(root=(0, 0.006, 0, -2, 2, 5), tilt=(-1, 0, 0), brow=(2, 2), shrug=(0.004, 0, 0, 0))), (78, dict(root=(0, 0, 0, 0, 0, 2), tilt=(0, -4, 0), brow=(8, 8), shrug=(0.016, 0, 0, 0))), (90, dict(brow=(4, 4)))]
    return _jaw(act_of("gm", 110, moves, [(8, "p1"), (30, "p2"), (48, "p3"), (66, "p4")], l, [], head=0.75, seed=21), talk(110, 10, 88, 9, 3))


def gm_cheer():
    # he sits nearest the story's cameras: the far arm goes up and out past p1, the near one stays down by the laptop
    s = sits("gm")
    up = lambda x, y, z, g=0.30: dict(at=(x, y, z), d=(0.22, -g, 0.92), u=(0.10, 0.95, 0.28), by="palm", pole=(0.9, 0.2, -0.4))          # noqa: E731
    top, low = up(0.440, -0.310, 1.200), up(0.445, -0.320, 1.110, 0.40)          # over his own head as they see it, inside the frame
    l = [(8, alt(up(0.360, -0.380, 0.90), d=(0.1, -0.8, 0.5)), FIST), (17, top, FIST), (25, low, FIST), (32, top, FIST), (40, low, FIST), (48, top, SPREAD), (54, top, SPREAD), (66, alt(up(0.350, -0.360, 0.87), d=(0.1, -0.8, 0.5)), REST)]
    down, rise = dict(root=(0.046, -0.010, -0.030, 4, 4, 1), chest=(0, 3, 2), tilt=(-5, 5, 0), shrug=(0.022, 0, 0, 0)), dict(root=(0.050, -0.004, -0.014, 2, 5, 2), chest=(-2, 4, 3), tilt=(-9, 5, 0), shrug=(0.028, 0, 0, 0))
    moves = [(6, dict(root=(0, 0, -0.010, 3, 0, 0), brow=(8, 8))), (17, dict(rise, brow=(9, 9))), (25, down), (32, rise), (40, down), (50, dict(rise, brow=(5, 5)))]

    def more(f):
        return dict(l=(V((0, 0, 0.007 * laugh(f, 44, 60))), (3 * laugh(f, 44, 60), 0, 0)))
    return _jaw(act_of("gm", 78, moves, [(4, "p3"), (34, "p4")], l, [(12, s["r"], POINT), (20, s["r"], REST), (56, s["r"], REST), (66, s["r"], POINT)], more, head=0.7, seed=22), [(5, 2), (16, 17), (24, 12), (30, 16), (36, 11), (42, 14), (50, 7), (60, 0)])

FLATL = dict(at=(0.105, -0.400, TOP + 0.014), d=(-0.35, -0.93, 0), u=(0.08, 0, 1), table=1.0, zk=0.9, pole=(0.8, 0.1, -0.3))

OFF = dict(at=(0.165, -0.500, 0.930), d=(-0.25, -0.50, 0.80), u=(0.70, -0.66, 0.25), by="middle.1", pole=(0.4, 0.2, -0.85))         # her fist on its way from her cheek to the table, clear of her chin


def p1_lean():
    s = sits("p1")
    l = [(7, OFF, KNUCKLES), (18, alt(FLATL, at=(0.110, -0.510, TOP + 0.014), pole=(0.35, 0.3, -0.85), zk=0), REST), (60, alt(FLATL, at=(0.110, -0.510, TOP + 0.014), pole=(0.35, 0.3, -0.85), zk=0), REST), (74, OFF, KNUCKLES)]
    r = [(20, alt(s["r"], at=(-0.182, -0.436, TOP + 0.045)), PINCH), (62, alt(s["r"], at=(-0.182, -0.436, TOP + 0.045)), PINCH)]
    moves = [(4, dict(root=(0, 0, 0, -1, 0, 0), brow=(0, 0))), (20, dict(root=(0, -0.035, 0.006, 6, -5, 2), spine=(3, -3, 2), chest=(0, -4, 2), tilt=(-4, -9, 0), shrug=(-0.010, 0, 0.004, 0), brow=(7, 9))), (60, dict(root=(0, -0.038, 0.006, 7, -4, 2), spine=(3, -3, 2), chest=(0, -4, 2), tilt=(-3, -5, 0), shrug=(-0.010, 0, 0.004, 0), brow=(4, 6)))]
    return act_of("p1", 88, moves, [(3, "dice"), (40, "gm"), (56, "dice")], l, r, seed=23)


def p1_cheer():
    fist = dict(at=(-0.215, -0.185, 1.040), d=(0.15, 0.10, 0.98), u=(-0.30, -0.94, 0.12), by="palm", pole=(-0.6, -0.1, -0.8))
    down = alt(fist, at=(-0.195, -0.215, 0.905), d=(0.20, -0.30, 0.93))
    slap = alt(FLATL, at=(0.110, -0.450, TOP + 0.014), pole=(0.35, 0.3, -0.85), zk=0)
    r = [(11, fist, DIEFIST), (15, fist, DIEFIST), (21, down, DIEFIST), (30, alt(fist, at=(-0.212, -0.190, 1.000)), DIEFIST), (36, down, DIEFIST), (48, alt(down, at=(-0.195, -0.230, 0.890)), DIEFIST)]
    l = [(8, alt(OFF, d=(-0.30, -0.45, 0.83)), KNUCKLES), (15, alt(FLATL, at=(0.130, -0.450, 0.850), pole=(0.35, 0.3, -0.85), zk=0), SPREAD), (20, slap, REST), (52, slap, REST), (67, OFF, KNUCKLES)]
    moves = [(4, dict(root=(0, -0.01, 0, 3, 0, 0), brow=(4, 4))), (12, dict(root=(-0.010, 0.030, 0.012, -9, -5, -6), chest=(-5, -4, -4), tilt=(-5, -9, 0), shrug=(-0.016, 0, 0.018, 0), brow=(6, 9))), (22, dict(root=(-0.010, 0.030, 0.0, -5, -7, 4), chest=(4, -4, 4), tilt=(2, -4, 0), shrug=(-0.016, 0, 0, 0), brow=(-2, 1))),
             (30, dict(root=(-0.010, 0.030, 0.006, -7, -5, -2), chest=(-2, -4, -2), tilt=(-2, -7, 0), shrug=(-0.016, 0, 0.010, 0), brow=(4, 6))), (38, dict(root=(-0.010, 0.028, 0.0, -5, -7, 3), chest=(4, -4, 3), tilt=(1, -5, 0), shrug=(-0.016, 0, 0, 0), brow=(1, 4))), (52, dict(root=(-0.006, 0.018, 0, -4, -5, 1), chest=(1, -3, 1), tilt=(-1, -6, 0), shrug=(-0.016, 0, 0, 0), brow=(3, 6)))]
    return _jaw(act_of("p1", 80, moves, [(3, "dice"), (18, "gm")], l, r, head=0.7, seed=24), [(8, 3), (14, 8), (22, 4), (30, 8), (38, 3), (50, 0)])


def p2_lean():
    s = sits("p2")
    r = [(24, alt(s["r"], at=(-0.075, -0.365, TOP + 0.040)), MUG), (62, alt(s["r"], at=(-0.075, -0.365, TOP + 0.040)), MUG)]
    l = [(18, alt(FLATL, at=(0.110, -0.350, TOP + 0.014), d=(-0.60, -0.80, 0)), REST), (62, alt(FLATL, at=(0.110, -0.350, TOP + 0.014), d=(-0.60, -0.80, 0)), REST)]
    moves = [(5, dict(root=(0, 0, 0, -1, 0, 0), brow=(0, 0))), (24, dict(root=(-0.010, -0.040, 0.020, 7, 1, 0), spine=(3, 2, 0), chest=(1, 1, 3), tilt=(-6, -5, 0), brow=(8, 6), shrug=(0.012, 0, 0, 0))), (60, dict(root=(-0.010, -0.044, 0.020, 8, 1, 0), spine=(3, 2, 0), chest=(1, 1, 3), tilt=(-5, 0, 0), brow=(4, 4), shrug=(0.012, 0, 0, 0)))]
    return act_of("p2", 92, moves, [(4, "dice"), (46, "gm")], l, r, seed=25)


def p2_cheer():
    high = dict(at=(-0.150, -0.225, 1.215), d=(0.62, -0.76, 0.16), u=(-0.78, -0.60, 0.05), by="palm", pole=(-0.25, -0.1, -0.95))
    r = [(8, alt(high, at=(-0.095, -0.350, 0.880)), MUG), (20, high, MUG), (30, alt(high, at=(-0.150, -0.250, 1.180)), MUG), (38, high, MUG), (52, alt(high, at=(-0.146, -0.240, 1.190)), MUG)]
    knock = lambda z: dict(at=(0.140, -0.350, z), d=(-0.42, -0.90, -0.10), u=(0.10, -0.10, 1), by="palm", zk=0.6, pole=(0.8, 0.1, -0.3))         # noqa: E731
    l = [(14, knock(0.835), FIST), (18, knock(0.790), FIST), (24, knock(0.840), FIST), (28, knock(0.790), FIST), (34, knock(0.832), FIST), (38, knock(0.790), FIST), (54, knock(0.790), FIST)]
    moves = [(5, dict(root=(0, 0, 0, 2, 0, 0), brow=(5, 5))), (20, dict(root=(0, 0.012, 0.016, -5, 4, 5), chest=(-4, 3, 6), tilt=(-6, 2, 0), shrug=(0, 0, 0.020, 0), brow=(8, 8))), (52, dict(root=(0, 0.012, 0.012, -4, 3, 4), chest=(-3, 3, 5), tilt=(-3, 4, 0), shrug=(0, 0, 0.016, 0), brow=(4, 4)))]
    return _jaw(act_of("p2", 84, moves, [(3, "dice"), (16, "gm"), (40, "p4")], l, r, head=0.55, seed=26), [(8, 3), (18, 13), (30, 9), (40, 12), (52, 4), (62, 0)])


def p2_aside():
    offer = dict(at=(0.120, -0.300, 0.880), d=(0.10, -0.92, 0.35), u=(0.45, 0.25, -0.85), by="palm", pole=(0.3, 0.4, -0.85))
    OPEN = G((6, 14, 10), (0, 3, 7, 12), 0.1, (-6, 2, 6), 0)
    l = [(18, offer, OPEN), (30, alt(offer, at=(0.130, -0.290, 0.900)), OPEN), (44, alt(offer, at=(0.120, -0.305, 0.870)), OPEN), (56, alt(offer, at=(0.135, -0.290, 0.895), d=(0.25, -0.90, 0.35)), OPEN), (68, alt(offer, at=(0.120, -0.300, 0.875)), OPEN)]
    moves = [(20, dict(root=(-0.010, 0, 0, 1, 1, 6), chest=(1, 3, 8), tilt=(-1, 5, 0), brow=(6, 3), shrug=(0.012, 0, 0, 0))), (48, dict(root=(-0.010, 0, 0, 2, 1, 6), chest=(1, 3, 8), tilt=(2, 2, 0), brow=(1, 5), shrug=(0.016, 0, 0, 0))), (74, dict(root=(-0.010, 0, 0, 1, 1, 5), chest=(1, 2, 6), tilt=(-2, 6, 0), brow=(5, 5), shrug=(0.004, 0, 0, 0)))]
    return _jaw(act_of("p2", 100, moves, [(4, "p3"), (78, "screen")], l, [], head=0.55, seed=27), talk(100, 14, 72, 8, 8))


def p3_lean():
    s = sits("p3")
    l = [(16, alt(FLATL, at=(0.120, -0.420, TOP + 0.014)), REST), (64, alt(FLATL, at=(0.120, -0.420, TOP + 0.014)), REST)]
    r = [(22, alt(s["r"], at=(-0.022, -0.160, 0.940)), PEN), (62, alt(s["r"], at=(-0.022, -0.160, 0.940)), PEN)]
    moves = [(4, dict(root=(0, 0.006, 0, -2, 0, 0), brow=(4, 4))), (20, dict(root=(0, -0.026, 0.024, 4, 2, -2), spine=(3, 1, 0), tilt=(-11, 9, 0), shrug=(0.012, 0, 0.012, 0), brow=(10, 10))), (62, dict(root=(0, -0.030, 0.024, 5, 1, -2), spine=(3, 1, 0), tilt=(-11, 4, 0), shrug=(0.014, 0, 0.014, 0), brow=(8, 8)))]
    return act_of("p3", 90, moves, [(3, "dice"), (38, "p4"), (52, "dice")], l, r, seed=28)


def p3_cheer():
    up = lambda s, x, y, z, a: dict(at=(s * x, y, z), d=(-s * a, -0.12, 0.96), u=(s * 0.30, -0.92, -0.10) if s > 0 else (-0.50, -0.85, 0.05), by="palm", pole=(s * 0.22, -0.50, -0.85))      # noqa: E731
    l = [(10, alt(up(1, 0.10, -0.32, 0.90, 0.2), u=(0.5, -0.75, 0.4)), REST), (19, up(1, 0.165, -0.120, 1.175, 0.10), SPREAD), (50, up(1, 0.150, -0.140, 1.165, 0.06), SPREAD), (64, alt(up(1, 0.085, -0.34, 0.90, 0.2), u=(0.5, -0.75, 0.4)), REST)]
    r = [(13, alt(up(-1, 0.10, -0.26, 0.95, 0.3)), PEN), (23, up(-1, 0.150, -0.140, 1.150, 0.15), PEN), (48, up(-1, 0.160, -0.150, 1.140, 0.08), PEN)]

    def more(f):                                             # her hands wave out of step
        e = float(smooth((f - 18) / 6)) * float(smooth((56 - f) / 10))
        p = (f - 18) / 24 * math.tau
        return dict(l=(V((0.022 * S(p * 2.1), 0, 0.012 * S(p * 4.2))) * e, (0, 14 * S(p * 2.1 - 0.7) * e, 0)), r=(V((0.018 * S(p * 2.1 + 1.9), 0, 0.014 * S(p * 4.2 + 1.0))) * e, (0, 12 * S(p * 2.1 + 1.2) * e, 0)))
    moves = [(4, dict(root=(0, -0.006, -0.006, 3, 0, 0), brow=(8, 8))), (16, dict(root=(0, 0.020, 0.024, -8, 4, -5), spine=(-3, 2, -3), chest=(-5, 2, -4), tilt=(-6, 8, 0), shrug=(0.022, 0, 0.022, 0), brow=(10, 10))), (30, dict(root=(0, 0.018, 0.016, -7, -1, -5), spine=(-3, 1, -3), chest=(-4, 1, -4), tilt=(-4, 0, 0), shrug=(0.022, 0, 0.022, 0), brow=(8, 8))),
             (44, dict(root=(0, 0.018, 0.020, -7, 4, -5), spine=(-3, 2, -3), chest=(-4, 2, -4), tilt=(-5, 8, 0), shrug=(0.020, 0, 0.020, 0), brow=(8, 8))), (58, dict(root=(0, 0.010, 0, -3, 1, -2), chest=(-2, 0, -2), tilt=(-2, 3, 0), shrug=(0, 0, 0, 0), brow=(5, 5)))]
    return _jaw(act_of("p3", 82, moves, [(3, "dice"), (14, "gm"), (44, "p2")], l, r, more, head=0.5, seed=29), [(6, 4), (16, 18), (26, 13), (36, 17), (48, 9), (62, 0)])


def p3_aside():
    s = sits("p3")
    r = [(26, alt(NIB, at=(-0.020, -0.375, 0.840), d=(0.10, -0.90, 0.30), u=(-0.75, -0.20, 0.60), zk=0), PEN), (84, alt(NIB, at=(-0.026, -0.375, 0.835), d=(0.10, -0.90, 0.30), u=(-0.75, -0.20, 0.60), zk=0), PEN)]
    hush = dict(space="head", at=(0.045, -0.150, 0.955), d=(-0.72, -0.05, 0.62), u=(0.42, -0.86, 0.30), by="index.2", pole=(0.6, -0.4, -0.6), zk=0.6)
    l = [(40, s["l"], REST), (56, hush, REST), (76, hush, REST), (92, s["l"], REST)]

    def more(f):
        k = float(smooth((f - 24) / 6)) * float(smooth((58 - f) / 8))
        return dict(r=(V((0, 0, 0.006 * S(f / 24 * math.tau * 2.2))) * k, (12 * S(f / 24 * math.tau * 2.2 + 0.6) * k, 0, 0)))
    moves = [(20, dict(root=(0.055, 0, 0, 1, 0, -8), chest=(1, -2, -9), tilt=(1, -4, 0), brow=(5, 7))), (52, dict(root=(0.055, 0, 0, 2, 0, -8), chest=(2, -2, -9), tilt=(3, -6, 0), brow=(3, 3), shrug=(0, 0, 0, 0))), (62, dict(root=(0.055, 0.004, 0, -1, 0, -7), chest=(-1, -1, -8), tilt=(-4, -1, 0), brow=(8, 8), shrug=(0.012, 0, 0.012, 0))),
             (80, dict(root=(0.030, 0, 0, 1, 0, -4), chest=(1, -1, -5), tilt=(2, -4, 0), brow=(4, 4), shrug=(0.006, 0, 0.006, 0)))]
    a = act_of("p3", 104, moves, [(10, "p2"), (84, "screen")], l, r, more, head=0.55, seed=30)
    a.body["shrug"] = a.body["shrug"][:1] + sorted(a.body["shrug"][1:] + [(f, np.array(sits("p3")["body"]["shrug"]) + (0.010 if i % 2 else 0.002) * np.array((1, 0, 1, 0))) for i, f in enumerate(range(64, 79, 3))], key=lambda k: k[0])
    return _jaw(a, talk(104, 26, 54, 7, 9) + [(60, 9), (64, 5), (67, 9), (71, 4), (74, 7), (82, 0)])


def p4_lean():
    s = sits("p4")
    l = [(20, alt(s["l"], at=(0.100, -0.400, TOP + 0.014), d=(-0.25, -0.97, 0), pole=(0.50, 0.2, -0.80), zk=0), REST), (66, alt(s["l"], at=(0.100, -0.400, TOP + 0.014), d=(-0.25, -0.97, 0), pole=(0.50, 0.2, -0.80), zk=0), REST)]
    kn = dict(at=(-0.050, -0.350, TOP + 0.150), d=(0.35, -0.90, 0.20), u=(-0.70, -0.20, 0.68), by="palm", pole=(-0.30, 0.0, -0.95))
    r = [(8, alt(s["r"], at=(-0.045, -0.290, 0.930)), RATTLE), (24, kn, RATTLE), (66, kn, RATTLE)]
    moves = [(6, dict(root=(0, 0.008, 0, -2, 0, 0), brow=(2, 2))), (24, dict(root=(0.030, -0.075, 0, 16, 5, 0), spine=(8, 2, -4), chest=(4, 2, -6), tilt=(-8, -4, 0), shrug=(0.010, 0, 0.004, 0), brow=(6, 9))), (64, dict(root=(0.030, -0.080, 0, 18, 4, 0), spine=(8, 2, -4), chest=(4, 2, -6), tilt=(-6, -9, 0), shrug=(0.014, 0, 0.008, 0), brow=(-2, 5)))]
    return act_of("p4", 100, moves, [(4, "dice"), (50, "gm"), (66, "dice")], l, r, seed=31)


def p4_cheer():
    s = sits("p4")
    up = dict(at=(-0.140, -0.080, 1.195), d=(0.10, 0.00, 0.99), u=(-0.35, -0.93, 0.05), by="palm", pole=(-0.35, -0.5, -0.75))
    r = [(6, alt(s["r"], at=(-0.080, -0.280, 0.850)), FIST), (15, up, FIST), (54, up, FIST)]
    flat = alt(FLATL, at=(0.135, -0.360, TOP + 0.014))
    l = [(10, alt(flat, at=(0.150, -0.320, 0.880)), SPREAD), (15, flat, REST), (22, alt(flat, at=(0.140, -0.350, 0.835)), SPREAD), (26, flat, REST), (60, flat, REST)]
    moves = [(5, dict(root=(0, -0.012, -0.004, 7, 0, 0), brow=(5, 5))), (15, dict(root=(0.006, -0.020, 0.030, 2, 6, -9), spine=(-2, 3, -4), chest=(-6, 5, -10), tilt=(-9, 5, 0), shrug=(-0.004, 0, 0.034, 0), brow=(-4, -4))), (54, dict(root=(0.006, -0.020, 0.020, 3, 5, -8), spine=(-2, 3, -4), chest=(-4, 4, -8), tilt=(-6, 1, 0), shrug=(-0.004, 0, 0.026, 0), brow=(5, 5)))]
    return _jaw(act_of("p4", 84, moves, [(3, "dice"), (14, "gm"), (40, "p1")], l, r, lambda f: dict(r=plus(jolt(f, 15, 0.022, 3.6), shake(f, 28, 50, 0.020, 2.8))), head=0.6, seed=32), [(6, 3), (15, 20), (28, 15), (38, 18), (50, 8), (64, 0)])

BOWL = _own("p4", (0, 0, 0))                                 # (set below: the bowl in his own space)


def p4_snack():
    s = sits("p4")
    b = tb.seat("p4").inverted() @ (tb.the_crisp() + V((0.003, 0.022, 0.012)))
    # low and from his own side: the forearm stays under his chin as the story's cameras see him
    dip = dict(at=(b.x, b.y, b.z), d=(0.50, -0.972, -0.236), u=(0.25, -0.36, 0.78), by="pinch", pole=(0.772, 0.243, -0.312), arc=(0, 0, 0.004))
    over = alt(dip, at=(b.x, b.y + 0.010, b.z + 0.030))
    bite = dict(space="head", at=(0.010, -0.139, 0.958), d=(-0.60, 0.30, 0.74), u=(0.55, -0.80, 0.25), by="pinch", pole=(0.7, -0.3, -0.6), arc=(0, 0, -0.03))
    WIDE = G((20, 26, 14), (0, 6, 14, 22), 0.2, (-4, 6, 8), 8)
    l = [(18, over, WIDE), (25, dip, WIDE), (30, dip, CRISP), (38, over, CRISP), (58, bite, CRISP), (64, bite, CRISP), (70, alt(bite, at=(0.030, -0.185, 0.945)), WIDE), (84, alt(s["l"], at=(0.150, -0.270, 0.860), table=0), REST), (96, alt(s["l"], at=(0.125, -0.345, TOP + 0.014)), REST), (100, alt(s["l"], at=(0.125, -0.345, TOP + 0.014)), REST)]
    r = [(16, alt(s["r"], at=(-0.060, -0.295, 0.850)), RATTLE), (70, alt(s["r"], at=(-0.060, -0.295, 0.850)), RATTLE)]
    in_ = dict(root=(-0.004, -0.068, 0.030, -1.6, -1.6, -10), spine=(1, 3, -4), chest=(-1.4, 3, -8), tilt=(-10.7, -6, 0), shrug=(0, 0.026, 0, 0))
    moves = [(15, in_), (34, dict(in_, brow=(0, 0))),
             (58, dict(root=(0, -0.020, 0, 4, 2, 0), spine=(1, 0, 0), chest=(2, 0, 0), tilt=(2, 6, 0), shrug=(0, 0, 0, 0), brow=(4, 4))), (80, dict(root=(0, -0.006, 0, 1, 0, 0), tilt=(-2, 0, 0), brow=(6, 4))), (110, dict(brow=(0, 0)))]
    chew = [(50, 0), (58, 13), (63, 13), (67, 2)] + [(67 + 4 * i, 5 if i % 2 else 1) for i in range(1, 11)] + [(112, 0)]
    return _jaw(act_of("p4", 120, moves, [(4, "bowl"), (38, "screen"), (86, "p3")], l, r, head=0.75, seed=33), chew)

ACTS = {
    ("gm", "trackpad"): (gm_trackpad, "Two swipes with two fingers and a double tap, brows up at the second."),
    ("gm", "tell"): (gm_tell, "Tells them what they see: his free hand opens, sweeps wide and asks; he looks round all four."),
    ("gm", "cheer"): (gm_cheer, "His far fist up over the table and pumped twice, then the hand open; the near one stays by the laptop, clear of the screen."),
    ("p1", "lean_in"): (p1_lean, "Off her elbow and in over the dice."),
    ("p1", "cheer"): (p1_cheer, "A slap on the table, a fist pulled down twice."),
    ("p2", "lean_in"): (p2_lean, "Up off his seat a little to see, one hand still about the mug."),
    ("p2", "cheer"): (p2_cheer, "The mug up like a toast, his other fist knocking the table."),
    ("p2", "aside"): (p2_aside, "Turns to the bard's player and says something, a hand open. Plays with p3's aside."),
    ("p3", "lean_in"): (p3_lean, "In over the dice, the pencil at her lips."),
    ("p3", "cheer"): (p3_cheer, "Both arms up, waving out of step."),
    ("p3", "aside"): (p3_aside, "Turns to the monk's player, a word with the pencil, then a laugh behind her hand."),
    ("p4", "lean_in"): (p4_lean, "Comes forward out of his chair's back, both forearms down, over the dice."),
    ("p4", "cheer"): (p4_cheer, "A fist straight up, shaken, his other hand slapping the table twice."),
    ("p4", "snack"): (p4_snack, "Reaches for the bowl, takes a crisp, eats it."),
}
