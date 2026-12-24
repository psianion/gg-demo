"""The GM, smooth and painted: a person at the table, seen large: messy brown hair, a trimmed beard, round glasses, a
green hoodie. Upper body only, as today's is.

Built in his own seat's space, in metres (room_v2.seat turns and places it): he faces -y, the table's top is at 0.75.
Today's figure has no rig, only a head that turns on a pivot at (0, -0.005, 0.95); that pivot is kept as the head bone
and the rest of a skeleton is added under it.
"""
import numpy as np

import face_v3 as fc
import fighter_v3 as fi
import folk_v3 as fo
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

NAME, SLOT = "gm", None
HEAD_AT, HEAD = A(0, -0.012, 1.030), 0.555
WRIST, HAND = A(0.131, -0.338, 0.784), 0.073
HAND_R = s.frame((-0.26, -0.96, 0.0), (0, 0, 1))                                            # the hand's own axes, in the seat's space
EYE = fc.Eye((0.069, -0.141, 0.022), 0.0405, up=26, low=22, wide=1.02, tall=0.84, tilt=2, turn=26, back=0.50)
HAIR = ("#25150f", "#5a3826", "#a3714c")
lk.CLOTH.update(hoodie=("#1d3a2a", "#3d7350", "#79ae7c"), rib=("#17301f", "#315f42", "#639a6c"), cord=("#8f8266", "#e3d8bc", "#fffaf0"), frame=("#3b2412", "#8a5a2c", "#e2b36c"), tee=("#8d8674", "#d9d2bf", "#f8f3e6"))


# ---------------------------------------------------------------- the head
def _form(P):
    d = s.ell(P, (0, 0.035, 0.085), (0.166, 0.200, 0.178))
    d = s.smin(d, s.ell(P, (0, -0.062, 0.114), (0.112, 0.118, 0.074)), 0.06)
    d = s.smin(d, s.ell(P, (0, -0.050, -0.020), (0.139, 0.145, 0.158)), 0.07)
    d = s.smin(d, s.ell(P, (0, -0.045, -0.132), (0.126, 0.125, 0.082)), 0.07)
    d = s.smin(d, s.ell(P, (0, -0.150, -0.188), (0.050, 0.044, 0.038)), 0.05)
    d = s.smin(d, s.ell(P, (0.090, -0.128, -0.042), (0.048, 0.047, 0.036), s.rot((0, 1, 0), 22)), 0.045)
    d = s.smin(d, s.ell(P, (0, -0.146, -0.110), (0.072, 0.054, 0.050)), 0.045)
    d = s.smin(d, s.cone(P, (0, 0.040, -0.11), (0, 0.024, -0.44), 0.088, 0.102), 0.06)
    b, _ = s.tube(P, [(0, -0.162, 0.062), (0.048, -0.169, 0.072), (0.094, -0.143, 0.072), (0.130, -0.078, 0.052)], [0.015, 0.018, 0.016, 0.010], 14)
    d = s.smin(d, b, 0.045)
    jawline, _ = s.tube(P, [(0.124, 0.020, -0.050), (0.124, 0.006, -0.118), (0.092, -0.076, -0.162), (0.046, -0.138, -0.186), (0.0, -0.156, -0.190)], [0.020, 0.024, 0.025, 0.028, 0.032], 20)
    d = s.smin(d, jawline, 0.035)
    return s.smax(d, -s.ell(P, (0.166, -0.110, 0.018), (0.040, 0.058, 0.034)), 0.045)


def _nose(P):
    n, _ = s.tube(P, [(0, -0.160, 0.056), (0, -0.184, 0.018), (0, -0.212, -0.024), (0, -0.226, -0.056)], [0.0145, 0.0170, 0.0215, 0.0255], 18)
    n = s.smin(n, s.ell(P, (0, -0.196, -0.056), (0.025, 0.044, 0.020)), 0.018)
    return s.smin(n, s.ell(P, (0.0265, -0.199, -0.061), (0.0175, 0.0250, 0.0170)), 0.013)


MOUTH = fc.Mouth(_form, 0.070, -0.121, 0.023, gap=0.0036, deep=0.10, tall=0.028, power=2.1)
FOLD = ((0.034, -0.064), (0.060, -0.074), (0.086, -0.088))


def skull(P0):
    P = s.mirror(P0)
    d = EYE.mound(_form(P), P, 0.026, 1.22, 0.98)
    d = s.smin(d, _nose(P), 0.022)
    n = s.ell(P, (0.0155, -0.216, -0.0815), (0.0068, 0.0120, 0.0062), s.rot((0, 0, 1), 18))
    d = s.smax(d, -n, 0.006)
    fold = fc.stroke(P, FOLD, 0.0075) * s.step(-0.09, -0.13, P[:, 1])
    d = d + 0.0022 * fold
    phil = np.exp(-(P[:, 0] / 0.006) ** 2) * s.step(-0.108, -0.099, P[:, 2]) * s.step(-0.078, -0.088, P[:, 2]) * (P[:, 1] < -0.1)
    d = d + 0.0032 * phil
    d, up, low = MOUTH.lips(d, P, 0.0100, 0.0128, 0.014, 0.0085, 0.0015)
    under = fc.stroke(P, ((0.0, -0.155), (0.026, -0.152)), 0.009) * (P[:, 1] < -0.1)
    d = d + 0.0042 * under
    d, room = MOUTH.cut(d, P)
    d = EYE.hole(d, P, 0.007)
    return dict(skin=d, _room=room, _up=up, _low=low, _fold=np.maximum(fold, 0.6 * under), _nostril=n)


def paint_skull(P0, N, L, f):
    c, P = fi.face_paint(P0, N, L, f, "gm", EYE, MOUTH, "#b0604e", "#e39a80", (0, -0.236, -0.056), (0.096, -0.16, -0.042))
    fr = s.spots(P0, 44, 0.24, 4) * np.exp(-(s.norm((P - A(0.055, -0.20, -0.030)) / A(0.070, 0.09, 0.028))) ** 2)
    c = lk.glaze(c, "#b0764f", 0.65 * fr)                                                       # freckles over the nose
    return lk.over(c, HAIR[1], 0.50 * fc.whiskers(P, CHEEK))


def brow(P):
    return fc.eyebrow(P, EYE.mound(_form(P), P, 0.026, 1.22, 0.98), [(7, 0.089, 0.0070), (17, 0.091, 0.0092), (31, 0.091, 0.0080), (46, 0.071, 0.0030)], 0.0042)


def paint_brow(P, N, L, f):
    return fc.paint_eyebrow(P, L, N, "#3a2217", "#75503a")


def ear(P):
    return fc.leaf(P, [(0.128, 0.010, -0.066), (0.142, 0.020, -0.028), (0.150, 0.030, 0.012), (0.152, 0.036, 0.052)], (0.46, 0.88, 0.10), (0.028, 0.042, 0.057, 0.060, 0.038), (0.016, 0.022, 0.024, 0.024, 0.016), cup=0.008, fold=0.0070, thick=0.0085, rim=0.0060, root=0.008)


def paint_ear(P, N, L, f):
    return fc.paint_leaf(P, N, L, f, "gm", "#d98a6c", "#8a4634")


_mop = [                                                                                      # locks thrown over from a parting on his left, lying in the hair
    [(0.054, -0.070, 0.244, 0.026), (0.018, -0.150, 0.250, 0.038), (-0.040, -0.186, 0.216, 0.034), (-0.092, -0.176, 0.160, 0.013)],
    [(0.046, -0.040, 0.254, 0.028), (-0.030, -0.104, 0.264, 0.040), (-0.100, -0.132, 0.214, 0.036), (-0.146, -0.108, 0.140, 0.013)],
    [(0.058, -0.090, 0.236, 0.024), (0.046, -0.158, 0.232, 0.032), (0.012, -0.196, 0.200, 0.028), (-0.024, -0.198, 0.160, 0.011)],
    [(0.030, 0.000, 0.262, 0.032), (-0.070, -0.040, 0.264, 0.040), (-0.146, -0.056, 0.200, 0.036), (-0.176, -0.040, 0.110, 0.014)],
    [(0.062, -0.080, 0.236, 0.026), (0.100, -0.134, 0.212, 0.032), (0.134, -0.126, 0.166, 0.026), (0.150, -0.096, 0.104, 0.011)],
    [(0.060, -0.030, 0.246, 0.028), (0.126, -0.066, 0.222, 0.036), (0.164, -0.056, 0.156, 0.030), (0.172, -0.034, 0.084, 0.012)],
    [(0.030, 0.050, 0.264, 0.034), (-0.050, 0.090, 0.262, 0.040), (-0.126, 0.100, 0.200, 0.036), (-0.166, 0.086, 0.090, 0.014)],
    [(0.050, 0.030, 0.256, 0.032), (0.122, 0.060, 0.222, 0.038), (0.166, 0.068, 0.150, 0.032), (0.170, 0.062, 0.060, 0.013)],
]
for _i, (_x, _z) in enumerate(((-0.128, -0.052), (-0.086, -0.082), (0.086, -0.082), (0.128, -0.052))):      # the back: overlapping locks that lie down to the nape
    _w = 0.010 * (-1) ** _i
    _mop.append([(_x * 0.35, 0.110, 0.262, 0.030), (_x * 0.95, 0.196, 0.172, 0.038), (_x * 1.05 + _w, 0.206, 0.050, 0.036), (_x * 0.96 + _w, 0.158, _z + 0.056, 0.026), (_x * 0.90, 0.130, _z + 0.016, 0.016)])


def hair(P):
    P = (P - A(0, 0.03, 0.06)) / F(0.955) + A(0, 0.03, 0.06)                                    # kept close: in the room's shot he sits right by the camera
    ax = np.abs(P[:, 0])
    base = s.ell(P, (0, 0.040, 0.096), (0.185, 0.213, 0.195))
    base = s.smin(base, s.ell(P, (0, -0.080, 0.196), (0.128, 0.104, 0.062)), 0.05)              # the fringe has a body of its own
    base = s.smin(base, s.ell(P, (0, 0.112, -0.030), (0.122, 0.082, 0.086)), 0.06)              # and so has the nape
    line = np.where(P[:, 1] < -0.030, 0.166 - 0.110 * s.step(0.100, 0.150, ax), 0.058 - 0.168 * s.step(0.020, 0.085, P[:, 1]) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, P[:, 1]))
    line = np.where(P[:, 1] < -0.030, line, np.where(P[:, 1] < 0.0, line, line))
    line = line + 0.006 * np.cos(P[:, 0] * 95) * (P[:, 1] > 0.04)
    base, comb = fo.combed(P, base, (0, 0.040, 0.060), (0.10, 0.36, 0.92), 26, 0.0120, 1.5, 1.2, 0.95, 5)      # locks run down from the crown
    base = np.minimum(base, s.ell(P, (0, 0.038, 0.090), (0.181, 0.217, 0.194)))
    base = s.smax(base, line - P[:, 2], 0.024)
    d, near, u, who = fc.locks(P, _mop, 0.013, n=12)
    st = fc.strands(P, u, who, 13)
    d = s.smin(d - 0.0006 * st, base, 0.016)
    return dict(hair=d, _part=np.where(near < base, s.step(-0.2, -0.95, st) * 0.12, 0.55 * comb) + 0.34 * (near < base) * np.exp(-(np.maximum(0.93 - np.abs(u), 0) / 0.10) ** 2) * s.step(0.012, 0.0, near))


def paint_hair(P, N, L, f):
    return fc.paint_hair(P, N, L, f, HAIR, (90, 90, 18))


CHEEK = ((0.110, -0.046), (0.040, -0.054), (-0.030, -0.066), (-0.075, -0.094), (-0.105, -0.138), (-0.130, -0.190), (-0.165, -0.300), (-0.300, -0.400))


def _beard_lines():
    out = []
    for i, a in enumerate(np.linspace(0, 1, 9)):
        ang = np.radians(5 + 88 * a)
        x, y = 0.118 * np.sin(ang), -0.030 - 0.136 * np.cos(ang)
        z = -0.170 + 0.075 * a ** 1.5
        dr = 0.074 - 0.034 * a
        out.append([(x * 0.96, y + 0.010, z + 0.020, 0.0130), (x * 1.02, y - 0.006, z - dr * 0.40, 0.0205), (x * 0.86, y - 0.006, z - dr, 0.0060)])
    for a in (0.05, 0.30, 0.55):
        ang = np.radians(90 * a)
        out.append([(0.094 * np.sin(ang), -0.035 - 0.100 * np.cos(ang), -0.180, 0.030), (0.084 * np.sin(ang), -0.040 - 0.100 * np.cos(ang), -0.214, 0.020)])
    return out


BEARD = _beard_lines()
TASH = [[(0.005, -0.211, -0.0900, 0.0070), (0.030, -0.210, -0.0965, 0.0105), (0.064, -0.188, -0.1005, 0.0135), (0.096, -0.168, -0.110, 0.0030)]]


def beard(P0):
    P = s.mirror(P0)
    d, near, u, who = fc.locks(P, BEARD, 0.012)
    k = fc.whiskers(P, CHEEK)
    fine = np.sin((P[:, 1] * 1.0 - P[:, 2] * 0.25) * 400 + 2.0 * s.noise(P0, 14))
    o = _form(P)
    pelt = np.maximum(s.smax(o - 0.0125 * k - 0.0005 * fine, 0.35 * (0.10 - k) * 0.1, 0.002), -(o + 0.006))
    st = np.where(pelt < near, fine, fc.strands(P, u, who, 9))
    d = s.smin(d - 0.0006 * st, pelt, 0.022)
    keep = s.ell(P, (0, MOUTH.pts[0, 1] - 0.01, MOUTH.z - 0.002), (MOUTH.w * 1.05, 0.080, 0.032))
    return dict(hair=s.smax(d, -keep, 0.010), _part=s.step(-0.1, -0.9, st) * 0.14, _grow=np.where(near < pelt - 0.002, F(1), k))


def tash(P0):
    P = s.mirror(P0)
    d, near, u, who = fc.locks(P, TASH, 0.008)
    st = fc.strands(P, u, who, 6)
    return dict(hair=d - 0.0008 * st, _part=s.step(-0.1, -0.9, st) * 0.18)


def paint_beard(P, N, L, f):
    if "_grow" in L:
        L = dict(L, _skin=lk.mix(lk.hexa(lk.SKIN["gm"][1]), lk.hexa(HAIR[1]), F(0.40)))
    return fc.paint_hair(P, N, L, f, HAIR, (110, 110, 22))


def glasses(P0):
    """Round frames, a bridge on the nose, arms over the ears. No lens is drawn: it would only grey the eyes."""
    P = s.mirror(P0)
    R = s.frame((0.985, 0.17, 0), (0, 0, 1))
    R = np.stack([R[0], R[2], R[1]])                                                          # the ring's axis looks forward, turned a little out
    rim = s.torus(P, (0.069, -0.2040, 0.016), 0.0500, 0.0050, R)
    br, _ = s.tube(P, [(0.0, -0.2220, 0.034), (0.010, -0.2200, 0.0325), (0.0215, -0.2110, 0.026)], 0.0046, 8)
    arm, _ = s.tube(P, [(0.1180, -0.1950, 0.026), (0.1460, -0.150, 0.030), (0.1660, -0.040, 0.034), (0.1660, 0.028, 0.034), (0.1590, 0.056, 0.004)], [0.0052, 0.0050, 0.0046, 0.0046, 0.0042], 18)
    hinge = s.box(P, (0.1200, -0.1930, 0.026), (0.0070, 0.0085, 0.0080), 0.003)
    return dict(frame=np.minimum(np.minimum(rim, br), np.minimum(arm, hinge)))


def paint_glasses(P, N, L, f):
    c = gb.metal(P, N, s.occlusion(f, P, N, 0.02), s.bend(f, P, 0.004), "frame")
    return lk.over(c, "#3a2010", 0.55 * s.step(0.55, 0.75, s.noise(P, 34, 2)))                 # tortoiseshell


lids = lambda upper: (lambda P, N, L, f: gb.paint_lid(P, N, L, f, EYE, "gm", upper, "#a35a48", "#3a2018"))        # noqa: E731
HEADS = dict(
    skull=(skull, paint_skull, (-0.21, -0.29, -0.46), (0.21, 0.26, 0.29), 0.0033), lid_up=(lambda P: dict(skin=EYE.upper(P)), lids(True), (0.0, -0.21, -0.05), (0.15, -0.06, 0.11), 0.0019),
    lid_low=(lambda P: dict(skin=EYE.lower(P)), lids(False), (0.0, -0.21, -0.05), (0.15, -0.06, 0.11), 0.0019), eye=(lambda P: dict(eye=EYE.ball(P)), lambda P, N, L, f: fc.goggle(P, EYE, "#fdf6ea", "#5d8f62", "#24402c", "#a6cf8e", 33, 15), (0.01, -0.20, -0.04), (0.13, -0.08, 0.09), 0.0026),
    brow=(brow, paint_brow, (0.0, -0.23, 0.05), (0.16, -0.06, 0.13), 0.0018), teeth_up=(lambda P: fi.teeth_up(P, MOUTH), fc.paint_rows, (-0.08, -0.23, -0.14), (0.08, -0.07, -0.05), 0.0013),
    teeth_low=(lambda P: fi.teeth_low(P, MOUTH, False), fc.paint_rows, (-0.08, -0.23, -0.17), (0.08, -0.05, -0.05), 0.0013), ear=(ear, paint_ear, (0.09, -0.05, -0.10), (0.23, 0.12, 0.10), 0.0022),
    hair=(hair, paint_hair, (-0.25, -0.27, -0.18), (0.25, 0.30, 0.35), 0.0042), beard=(beard, paint_beard, (-0.18, -0.24, -0.29), (0.18, 0.08, 0.14), 0.0032), tash=(tash, paint_beard, (-0.12, -0.24, -0.17), (0.12, -0.13, -0.06), 0.0022),
    glasses=(glasses, paint_glasses, (-0.18, -0.25, -0.05), (0.18, 0.08, 0.08), 0.0026))


# ---------------------------------------------------------------- the hoodie (his seat's space, metres)
SLEEVE = [(0.120, 0.004, 0.822, 0.066), (0.196, -0.040, 0.796, 0.062), (0.232, -0.118, 0.786, 0.057), (0.206, -0.212, 0.792, 0.049), (0.146, -0.318, 0.787, 0.0325)]


def torso(P):
    X = s.mirror(P)
    z = P[:, 2]
    a, _ = gb._round(P, (0, 0))
    d = s.ell(X, (0, 0.014, 0.570), (0.178, 0.130, 0.170))
    d = s.smin(d, s.ell(X, (0, 0.004, 0.720), (0.172, 0.120, 0.150)), 0.08)
    d = s.smin(d, s.ell(X, (0.110, 0.004, 0.822), (0.082, 0.074, 0.062)), 0.06)
    d = s.smin(d, s.cone(X, (0, 0.002, 0.840), (0, -0.002, 0.880), 0.085, 0.066), 0.03)
    d = d - 0.0040 * np.sin(z * 80 + 5 * np.abs(P[:, 0]) * 9 + 2.5 * s.noise(P, 9)) * s.step(0.72, 0.60, z)
    d = d - 0.0045 * np.sin(np.abs(P[:, 0]) * 60 - z * 40 + 2 * s.noise(P, 8, 3)) * np.exp(-((z - 0.735) / 0.06) ** 2) * s.step(0.05, 0.12, np.abs(P[:, 0]))
    neck = s.ell(P, (0, -0.012, 0.925), (0.066, 0.066, 0.062))
    d = s.smax(d, -neck, 0.008)
    d = np.maximum(d, 0.455 - z)
    # the hood lying on his shoulders: a thick soft collar that meets in front, and the bag of it behind
    h, u = s.tube(X, [(0.0, 0.112, 0.868), (0.062, 0.088, 0.884), (0.094, 0.020, 0.892), (0.066, -0.060, 0.872), (0.012, -0.100, 0.822)], [0.040, 0.038, 0.032, 0.027, 0.017], 22)
    bag = s.ell(X, (0, 0.118, 0.800), (0.098, 0.044, 0.086))
    h = s.smin(h, bag, 0.04) - 0.0030 * np.sin(np.abs(P[:, 0]) * 70 + z * 60 + 2 * s.noise(P, 10, 5))
    lip = s.torus(X, (0, 0.062, 0.898), 0.052, 0.008, s.frame((1, 0, 0), (0, -0.35, 0.94)))
    # pocket
    pk = s.box(P, (0, -0.128, 0.560), (0.092, 0.030, 0.056), 0.02)
    pk = np.maximum(pk, d - 0.0075)
    cd = None
    for x0, l in ((0.030, 0.118), (0.026, 0.100)):
        sg = 1 if cd is None else -1
        y0 = -0.112
        e, _ = s.tube(P, [(sg * 0.020, y0 - 0.002, 0.838), (sg * x0, y0 - 0.0165, 0.800), (sg * (x0 + 0.004), y0 - 0.0155, 0.838 - l)], 0.0036, 10)
        e = np.minimum(e, s.cone(P, (sg * (x0 + 0.004), y0 - 0.0155, 0.838 - l), (sg * (x0 + 0.004), y0 - 0.0155, 0.824 - l), 0.0050, 0.0046))
        cd = e if cd is None else np.minimum(cd, e)
    return dict(hoodie=np.minimum(s.smin(d, pk, 0.004), 9), hood=np.minimum(h, lip * 1.0 + 0.5), cord=cd, _pocket=pk, _in=neck)


def sleeve(P):
    X = s.mirror(P)
    p = np.asarray(SLEEVE, F)
    d, u = s.tube(X, p[:, :3], p[:, 3], 24)
    amp = np.exp(-((u - 0.50) / 0.10) ** 2) + 0.75 * np.exp(-((u - 0.86) / 0.07) ** 2) + 0.30
    d = d - 0.0036 * amp * np.sin(u * 40 + 50 * (X[:, 2] - 0.79) + 30 * (X[:, 0] - 0.2) + 3.0 * s.noise(P, 10))
    d = s.smin(d, s.ell(X, (0.236, -0.140, 0.768), (0.042, 0.055, 0.030)), 0.02)                 # it bunches under the elbow
    e, w = p[4, :3], s.unit(p[4, :3] - p[3, :3])
    t = (X - e) @ w
    d = s.smax(d, t + 0.012, 0.006)
    r = s.norm((X - e) - t[:, None] * w)
    rib = np.arctan2((X - e) @ A(0, 0, 1), (X - e) @ np.cross(w, A(0, 0, 1)))
    cf = s.smax(np.abs(r - 0.0275) - 0.0065 - 0.0012 * np.sin(rib * 26), np.abs(t - 0.003) - 0.021, 0.006)
    return dict(hoodie=d, rib=cf, _u=u, _rib=np.sin(rib * 26))


def paint_worn(P, N, L, f):
    ao, bd = s.occlusion(WORLD, P, N, 0.075), s.bend(f, P, 0.007)
    names = [k for k in L if k[0] != "_"]
    who = np.stack([L[k] for k in names], 1).argmin(1)
    c = np.zeros((len(P), 3), F)
    for i, k in enumerate(names):
        m = who == i
        if not m.any():
            continue
        p, n, o, b = P[m], N[m], ao[m], bd[m]
        if k == "cord":
            c[m] = lk.body(lk.CLOTH["cord"], p, n, o, b, 40, 0.08, up=0.15)
            continue
        mat = "rib" if k == "rib" else "hoodie"
        q = gb.cloth(p, n, o, b, mat, 16, 1500, 2, 0.11, 0.5)
        pile = s.noise(p, 220, 7)
        q = q * (0.965 + 0.07 * pile)[:, None]
        if k == "hood":
            q = lk.over(q, lk.CLOTH["hoodie"][0], 0.35 * s.step(0.0, -0.6, n[:, 2]))
        if k == "rib":
            q = lk.glaze(q, "#4a6a52", 0.6 * s.step(0.0, -0.8, L["_rib"][m]))
        if "_pocket" in L and k == "hoodie":
            q = lk.over(q, "#a9d3a4", 0.55 * np.exp(-((s.box(p, (0, -0.128, 0.560), (0.084, 1.0, 0.049), 0.016)) / 0.0011) ** 2) * (p[:, 1] < -0.07) * gb.dashes(p[:, 0] + p[:, 2], 130))
            q = lk.glaze(q, "#2c4a38", 0.7 * np.exp(-(s.box(p, (0, -0.128, 0.560), (0.092, 1.0, 0.056), 0.02) / 0.0022) ** 2) * (p[:, 1] < -0.07))
            # a printed d20 on the breast: lines only
            v = np.stack([p[:, 0], p[:, 2] - 0.712], 1)
            hexa_ = [A(np.sin(t), np.cos(t)) * 0.034 for t in np.radians(np.arange(6) * 60)]
            tri = [A(np.sin(t), np.cos(t)) * 0.0185 for t in np.radians((0, 120, 240))]
            seg = [(hexa_[j], hexa_[(j + 1) % 6]) for j in range(6)] + [(tri[j], tri[(j + 1) % 3]) for j in range(3)] + [(tri[j], hexa_[(2 * j + q_) % 6]) for j in range(3) for q_ in (-1, 0, 1)]
            dd = np.min([s.along(v, a_, b_)[1] for a_, b_ in seg], 0)
            q = lk.over(q, "#efe6c9", 0.88 * s.step(0.0021, 0.0012, dd) * (p[:, 1] < -0.05) * s.step(0.30, 0.42, s.noise(p, 150, 3) + 0.25))
        c[m] = q
    return c


WORLD = lambda P: np.minimum(s.least(torso(P)), s.least(sleeve(P))).astype(F)                      # noqa: E731
WORN = dict(torso=(torso, paint_worn, (-0.24, -0.18, 0.43), (0.24, 0.19, 0.95), 0.0042), sleeve=(sleeve, paint_worn, (0.04, -0.36, 0.70), (0.32, 0.10, 0.91), 0.0036))
MIRRORED = ("lid_up", "lid_low", "eye", "brow", "ear", "hand", "sleeve")
LIGHT = dict(skull=(1900, 2.5), lid_up=(90, 2.6), lid_low=(80, 2.6), eye=(130, 3.6), brow=(80, 2.2), teeth_up=(150, 1.6), teeth_low=(220, 1.6), ear=(170, 1.8), hair=(1000, 1.6), beard=(560, 1.7), tash=(110, 2.0), glasses=(760, 1.4),
             hand=(1080, 2.6), torso=(930, 1.0), sleeve=(450, 1.0))
SOFTEN = dict(hair=0.008)
OPEN = ("hair", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "tash", "beard", "glasses", "sleeve")
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, glasses=0.35)
SOFT = ("hair", "glasses", "tash", "brow")                                                    # pieces that throw no shadow of their own on him: the paint has it, softly
LENS = ((0.069, -0.2040, 0.016), 0.0480, 0.17)                                               # where a glass sits, how big, how far it turns out


def unseen(k, P):
    if k == "skull":
        return (P[:, 2] < -0.33) | (s.solid(hair)(P) < -0.012) & (P[:, 2] > 0.0)
    if k in ("hair", "beard"):
        return s.solid(skull)(P) < -0.008
    if k == "eye":
        return EYE.look(P)[0] > 95
    if k == "sleeve":
        return s.solid(torso)(P) < -0.012
    if k == "torso":
        return (P[:, 2] < 0.458) | (s.solid(sleeve)(P) < -0.014)
    return np.zeros(len(P), bool)


def weights(k, P, near):
    one = np.ones(len(P), F)
    if k == "skull":
        j, n = fi.jaw(P, MOUTH), s.step(-0.17, -0.30, P[:, 2]) * s.step(-0.17, -0.06, P[:, 1])
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "neck": n}
    if k == "beard":
        j = s.step(-0.045, -0.120, P[:, 2]) * s.step(0.03, -0.05, P[:, 1])
        return {"jaw": j, "head": 1 - j}
    if k == "teeth_low":
        return {"jaw": one}
    if k in ("lid_up", "eye", "lid_low", "brow"):
        return {("lid" if k == "lid_up" else k) + ".l": one}
    if k == "torso":
        a = s.step(0.60, 0.74, P[:, 2])
        return {"spine": 1 - a, "chest": a}
    if k == "sleeve":
        u = sleeve(P)["_u"]
        a, b = s.step(0.02, 0.24, u), s.step(0.44, 0.60, u)
        t = s.step(0.90, 1.0, u) * 0.4
        return {"chest": 1 - a, "upperarm.l": a * (1 - b), "lowerarm.l": a * b * (1 - t), "wrist.l": a * b * t}
    return {"head": one}


def rig_bones():
    """The skeleton he never had: name: (parent, head, tail). The head turns where today's does."""
    p = [tuple(x[:3]) for x in SLEEVE]
    d = tuple(HAND_R[0])
    w = tuple(WRIST)
    out = {"root": (None, (0, 0, 0.45), (0, 0, 0.50)), "spine": ("root", (0, 0.01, 0.50), (0, 0.01, 0.66)), "chest": ("spine", (0, 0.01, 0.66), (0, 0.0, 0.85)), "neck": ("chest", (0, 0.0, 0.85), (0, -0.005, 0.95)),
           "head": ("neck", (0, -0.005, 0.95), (0, -0.005, 1.12))}
    for s_, sg in (("l", 1), ("r", -1)):
        m = lambda q: (sg * q[0], q[1], q[2])                                                  # noqa: E731,B023
        el = tuple((A(*p[2])).tolist())
        out["upperarm." + s_] = ("chest", m(p[0]), m(el))
        out["lowerarm." + s_] = ("upperarm." + s_, m(el), m(w))
        out["wrist." + s_] = ("lowerarm." + s_, m(w), m(tuple(A(*w) + A(*d) * 0.02)))
        out["hand." + s_] = ("wrist." + s_, m(tuple(A(*w) + A(*d) * 0.012)), m(tuple(A(*w) + A(*d) * HAND)))
    return out


def new_bones():
    H = lambda p: tuple(A(*p) * HEAD + HEAD_AT)                                                # noqa: E731
    out = fi.head_bones(EYE, H, (0.056, -0.185, 0.098), (0.120, -0.14, 0.090), (0, 0.005, -0.075), (0, -0.15, -0.18))
    W = lambda q: tuple(np.asarray(q, F) * HAND @ HAND_R + WRIST)                              # noqa: E731
    for n, (J, U) in hv.bones(lk.HANDS[NAME]).items():
        for k in range(3):
            out[f"{n}.{k + 1}.l"] = ("hand.l" if k == 0 else f"{n}.{k}.l", W(J[k]), W(J[k + 1]), tuple(U[k] @ HAND_R))
    return out
