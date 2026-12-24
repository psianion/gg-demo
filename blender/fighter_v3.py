"""The fighter, smooth and painted: orc-blooded, green, lower tusks, a full beard, purple plate, the great axe.

His head is shaped in the head's own space (party_lp: scale 0.88, middle at 0, -0.012, 2.196), the rest in the rig's own
units at rest (arms out, palms down). The axe sits where his hand can close on it: along the rig's own handslot.
"""
import numpy as np

import face_v3 as fc
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

NAME, SLOT = "fighter", "party__fighter"
HEAD_AT, HEAD = A(0, -0.012, 2.196), 0.88
WRIST, HAND = A(1.205, 0.0, 1.815), 0.190
EYE = fc.Eye((0.074, -0.148, 0.022), 0.044, up=27, low=20, wide=1.02, tall=0.84, tilt=3, turn=26, back=0.50)
HAIR = ("#17110f", "#3a2a26", "#7a5a48")
PLATE = ("#2c1f47", "#64508f", "#a994cf")
lk.CLOTH.update(plate=PLATE, trim_f=("#5c4a2c", "#c7a765", "#fbeec0"), steel=("#4a4d5c", "#a9adbd", "#f4f6fb"), mail=("#23232b", "#4c4d58", "#8b8d9a"), leather=("#2c1710", "#6a3f24", "#a9703f"),
                grip=("#2a1711", "#5d3827", "#94613f"), wood=("#4a2814", "#8c5429", "#c48a4d"))


# ---------------------------------------------------------------- the head
def _form(P):
    d = s.ell(P, (0, 0.035, 0.085), (0.176, 0.208, 0.182))
    d = s.smin(d, s.ell(P, (0, -0.066, 0.118), (0.118, 0.120, 0.076)), 0.06)                                  # the forehead comes out to meet the brow
    d = s.smin(d, s.ell(P, (0, -0.050, -0.020), (0.150, 0.150, 0.150)), 0.07)
    d = s.smin(d, s.ell(P, (0, -0.060, -0.130), (0.132, 0.115, 0.075)), 0.06)
    jawline, _ = s.tube(P, [(0.140, 0.026, -0.050), (0.143, 0.012, -0.125), (0.112, -0.070, -0.172), (0.060, -0.142, -0.196), (0.0, -0.166, -0.202)], [0.026, 0.032, 0.032, 0.035, 0.040], 20)
    d = s.smin(d, jawline, 0.040)
    d = s.smin(d, s.ell(P, (0, -0.160, -0.196), (0.066, 0.046, 0.042)), 0.04)
    d = s.smin(d, s.ell(P, (0.104, -0.124, -0.036), (0.050, 0.048, 0.036), s.rot((0, 1, 0), 22)), 0.05)
    d = s.smin(d, s.ell(P, (0, -0.150, -0.112), (0.088, 0.062, 0.056)), 0.05)
    d = s.smin(d, s.cone(P, (0, 0.052, -0.10), (0, 0.030, -0.46), 0.098, 0.112), 0.045)                     # a neck inside the jaw, not as wide as it
    b, _ = s.tube(P, [(0, -0.170, 0.066), (0.050, -0.179, 0.078), (0.102, -0.150, 0.078), (0.140, -0.080, 0.056)], [0.018, 0.021, 0.019, 0.012], 14)
    d = s.smin(d, b, 0.05)
    return s.smax(d, -s.ell(P, (0.176, -0.118, 0.018), (0.040, 0.060, 0.036)), 0.05)                         # the temple falls away beside the eye


def _nose(P):
    n, _ = s.tube(P, [(0, -0.165, 0.060), (0, -0.196, 0.018), (0, -0.226, -0.026), (0, -0.240, -0.056)], [0.020, 0.024, 0.031, 0.034], 18)
    n = s.smin(n, s.ell(P, (0, -0.200, -0.052), (0.034, 0.050, 0.026)), 0.02)
    return s.smin(n, s.ell(P, (0.035, -0.205, -0.060), (0.024, 0.030, 0.021)), 0.016)


MOUTH = fc.Mouth(_form, 0.080, -0.128, 0.036, gap=0.0040, deep=0.11, tall=0.030, power=2.2)
FOLD = ((0.044, -0.066), (0.074, -0.082), (0.098, -0.108))
SCAR = ((0.118, 0.088), (0.112, 0.040), (0.120, -0.020), (0.112, -0.060))


def skull(P0):
    P = s.mirror(P0)
    d = EYE.mound(_form(P), P, 0.028, 1.24, 0.98)
    d = s.smin(d, _nose(P), 0.024)
    n = s.ell(P, (0.021, -0.226, -0.083), (0.0085, 0.014, 0.0085), s.rot((0, 0, 1), 18))
    d = s.smax(d, -n, 0.008)
    fold = fc.stroke(P, FOLD, 0.009) * s.step(-0.09, -0.13, P[:, 1])
    d = d + 0.006 * fold
    phil = np.exp(-(P[:, 0] / 0.007) ** 2) * s.step(-0.114, -0.104, P[:, 2]) * s.step(-0.080, -0.092, P[:, 2]) * (P[:, 1] < -0.1)
    d = d + 0.0035 * phil
    d, up, low = MOUTH.lips(d, P, 0.0115, 0.0150, 0.016, 0.0095, 0.001)
    under = fc.stroke(P, ((0.0, -0.166), (0.030, -0.163)), 0.010) * (P[:, 1] < -0.1)
    d = d + 0.005 * under
    d, room = MOUTH.cut(d, P)
    d = EYE.hole(d, P, 0.008)
    return dict(skin=d, _room=room, _up=up, _low=low, _fold=np.maximum(fold, 0.6 * under), _nostril=n)


def face_paint(P0, N, L, f, who, E, M, lips, liplight, nose_at, cheek_at, stubble=None, k=1.0):
    """What the fighter's and the people's faces share: bridge, cheeks, sockets, lips, folds, the dark of the mouth."""
    P = s.mirror(P0)
    ao, bd = s.occlusion(f, P0, N, 0.10), s.bend(f, P0, 0.011)
    c = lk.body(lk.SKIN[who], P0, N, ao, bd, 9.0, 0.09, up=0.10)
    c = lk.over(c, lk.SKIN[who][2], 0.35 * np.exp(-(s.norm((P - A(0, -0.17, 0.115)) / A(0.12, 0.08, 0.035))) ** 2))
    c = lk.over(c, lk.WARM[who], 0.50 * np.exp(-(s.norm(P - A(*nose_at)) / 0.042) ** 2))
    c = lk.over(c, lk.SKIN[who][2], 0.55 * np.exp(-(s.norm((P - A(0, -0.225, -0.018)) / A(0.009, 0.06, 0.034))) ** 2))
    c = lk.over(c, lk.WARM[who], 0.42 * np.exp(-(s.norm((P - A(*cheek_at)) / A(0.042, 0.06, 0.030))) ** 2))
    c = lk.over(c, lk.SKIN[who][0], 0.38 * np.exp(-(s.norm((P - E.c) / A(1.7, 2.2, 1.6) / E.r)) ** 6) * (P[:, 1] < -0.08))
    lip = s.step(0.006, 0.0, np.minimum(L["_up"], L["_low"])) * (P[:, 1] < -0.09) * s.step(1.02, 0.88, P[:, 0] / M.w)
    c = lk.over(c, lips, 0.80 * lip)
    c = lk.over(c, liplight, 0.55 * lip * (L["_low"] < L["_up"]) * s.step(0.2, 0.8, N[:, 2] - N[:, 1] - 0.4))
    c = lk.glaze(c, lk.SKIN[who][0], (0.32 if who == "gm" else 0.55) * L["_fold"])
    for ln in (((E.c[0] + 0.060, 0.030), (E.c[0] + 0.078, 0.040)), ((E.c[0] + 0.061, 0.018), (E.c[0] + 0.080, 0.018))):
        c = lk.glaze(c, lk.SKIN[who][1], 0.45 * fc.stroke(P, ln, 0.0028) * s.step(-0.05, -0.08, P[:, 1]))
    c = lk.over(c, "#24100e", 0.9 * s.step(0.003, -0.003, L["_nostril"]))
    y = np.interp(P[:, 0], M.pts[:, 0], M.pts[:, 1]).astype(F)
    return lk.over(c, "#3a1417", s.step(0.0028, 0.0010, L["_room"]) * s.step(0.002, 0.007, P[:, 1] - y) * s.step(1.10, 1.03, P[:, 0] / M.w)), P


def paint_skull(P0, N, L, f):
    c, P = face_paint(P0, N, L, f, "fighter", EYE, MOUTH, "#7c5a42", "#b98d68", (0, -0.250, -0.058), (0.112, -0.16, -0.038))
    c = lk.glaze(c, "#8ba062", 0.45 * s.spots(P0, 17, 0.22, 8) * s.step(0.05, 0.12, P[:, 2]))
    sc = fc.stroke(P0, SCAR, 0.0042) * s.step(-0.05, -0.09, P0[:, 1])                       # an old scar through the left brow, healed pale
    c = lk.over(c, "#c9cf9a", 0.85 * sc)
    c = lk.glaze(c, "#7c6a4a", 0.5 * (fc.stroke(P0, SCAR, 0.0085) - sc).clip(0, 1) * s.step(-0.05, -0.09, P0[:, 1]))
    c = lk.over(c, HAIR[1], 0.55 * fc.whiskers(P, CHEEK))                        # the skin under the beard
    return c


def ball(P):
    return dict(eye=EYE.ball(P))


def brow(P):
    return fc.eyebrow(P, EYE.mound(_form(P), P, 0.028, 1.24, 0.98), [(7, 0.095, 0.0095), (17, 0.099, 0.0125), (31, 0.099, 0.0110), (47, 0.076, 0.0040)], 0.0055)


def paint_brow(P, N, L, f):
    return fc.paint_eyebrow(P, L, N, "#241a18", "#5e443a")


def _gum(u, back, up, M):
    x = u * M.w
    return (x, float(np.interp(x, M.pts[:, 0], M.pts[:, 1])) + back, float(M.line(np.array([x]))[0]) + up)


SEAMS = (0.0, 0.20, 0.38, 0.55, 0.70, 0.84)


def teeth_up(P, M=MOUTH):
    d, u, g, k = fc.rows(P, M, True, M.w * 0.175, 0.017, M.w * 0.110, SEAMS, M.w * 0.015)
    return dict(tooth=d, gum=g, _u=u, _seam=k)


def teeth_low(P0, M=MOUTH, tusk=True):
    P = s.mirror(P0)
    d, u, g, k = fc.rows(P0, M, False, M.w * 0.200, 0.021, M.w * -0.010, (0.0, 0.16, 0.32, 0.48, 0.64, 0.78))
    if tusk:
        a = _gum(0.68, -0.006, -0.010, M)
        e, t = s.tube(P, [a, A(*a) + A(0.004, -0.010, 0.024), A(*a) + A(0.010, -0.008, 0.050)], [0.0125, 0.0112, 0.0022], 14)
        u, k = np.where(e < d, t, u), np.where(e < d, 0, k)
        d = np.minimum(d, e)
    t = s.ell(P, (0, M.pts[0, 1] + 0.060, M.z - 0.016), (M.w * 0.50, 0.046, 0.011))
    return dict(tooth=d, gum=g, tongue=t, _u=u, _seam=k)


def ear(P):
    return fc.leaf(P, [(0.112, 0.018, -0.028), (0.176, 0.050, 0.014), (0.218, 0.092, 0.052), (0.252, 0.142, 0.094)], (-0.50, -0.10, 0.86), (0.036, 0.050, 0.047, 0.032, 0.011), (0.038, 0.050, 0.043, 0.027, 0.011), cup=0.022, thick=0.0115, rim=0.0060, root=0.020, point=True)


def paint_ear(P, N, L, f):
    return fc.paint_leaf(P, N, L, f, "fighter", "#c08a66", "#6d4634")


TAIL = [[(0, 0.190, 0.165, 0.040), (0, 0.250, 0.200, 0.036), (0, 0.310, 0.190, 0.050), (0, 0.335, 0.110, 0.046), (0, 0.325, 0.020, 0.008)],
        [(0.010, 0.240, 0.195, 0.026), (0.040, 0.300, 0.190, 0.034), (0.048, 0.325, 0.100, 0.032), (0.030, 0.312, 0.000, 0.005)], [(-0.010, 0.240, 0.195, 0.026), (-0.042, 0.298, 0.186, 0.034), (-0.050, 0.318, 0.090, 0.030), (-0.026, 0.316, 0.030, 0.005)]]


def hair(P0):
    """Swept back from the forehead in locks, down to the nape and into the sideburns."""
    P = s.mirror(P0)
    o = s.ell(P, (0, 0.040, 0.096), (0.189, 0.221, 0.190))
    o = s.smin(o, s.ell(P, (0, 0.135, -0.070), (0.128, 0.098, 0.110)), 0.07)
    import folk_v3 as fo
    o = s.smin(o, s.ell(P, (0, -0.056, 0.146), (0.132, 0.148, 0.094)), 0.05)                # it stands clear of the forehead
    o, groove = fo.combed(P0, o, (0, 0.030, 0.075), (0, 0.87, 0.49), 26, 0.0130, 1.6, 0.0, 0.93, 3)       # everything runs to the tie
    # the hairline: over the forehead, round the ear, sideburn in front of it
    x = P[:, 0]
    line = 0.150 - 0.030 * s.step(0.05, 0.11, x) + 0.012 * np.cos(x * 60)
    side = s.step(-0.115, -0.055, P[:, 1])
    low = np.where(P[:, 1] < -0.040, line - (line + 0.010) * side * s.step(0.11, 0.150, x), 0.035 - 0.200 * s.step(0.030, 0.090, P[:, 1]))
    o = np.minimum(np.minimum(o, s.ell(P, (0, 0.040, 0.094), (0.183, 0.215, 0.187))), s.ell(P, (0, -0.060, 0.130), (0.124, 0.131, 0.090)))
    up = (P[:, 2] > 0.02) & (P[:, 1] < 0.02) & (np.abs(o) < 0.05)                             # and never thinner than this over the skin itself
    if up.any():
        o = np.asarray(o).copy()
        o[up] = np.minimum(o[up], s.least(skull(P0[up])) - 0.0125)
    d = s.smax(o, low - P[:, 2] + 0.0, 0.014)
    tail, _, ac, wh = fc.locks(P0, TAIL, 0.010)                                               # tied high at the back
    st = fc.strands(P0, ac, wh, 7)
    tie = s.torus(P0, (0, 0.232, 0.190), 0.036, 0.0115, s.frame((1, 0, 0), (0, 0.86, 0.50)))
    groove = np.where(tail < o, s.step(-0.2, -0.95, st), groove)
    return dict(hair=np.minimum(d, tail - 0.002 * st), trim_f=tie, _part=groove)


def paint_hair(P, N, L, f):
    c = fc.paint_hair(P, N, L, f, HAIR, (150, 26, 60))
    return np.where((L["trim_f"] < L["hair"])[:, None], gb.metal(P, N, s.occlusion(f, P, N, 0.04), s.bend(f, P, 0.006), "brass"), c)


CHEEK = ((0.110, -0.052), (0.040, -0.060), (-0.030, -0.072), (-0.080, -0.104), (-0.112, -0.150), (-0.140, -0.205), (-0.175, -0.330), (-0.300, -0.400))


def _beard_lines():
    """The long locks: they leave the whole length of the jaw and run down to a point."""
    out = []
    for i, a in enumerate(np.linspace(0, 1, 9)):
        ang = np.radians(6 + 88 * a)
        x, y = 0.140 * np.sin(ang), -0.030 - 0.146 * np.cos(ang)
        z = -0.176 + 0.070 * a ** 1.4
        dr = 0.225 - 0.105 * a
        out.append([(x * 0.94, y + 0.012, z + 0.022, 0.018), (x * 1.02, y - 0.012, z - dr * 0.34, 0.033 - 0.004 * a), (x * 0.80, y - 0.020 * (1 - a), z - dr * 0.72, 0.024), (x * 0.50 + 0.004 * (-1) ** i, y - 0.008, z - dr, 0.005)])
    for a in (0.08, 0.35, 0.62):                                                             # under them, filling
        ang = np.radians(86 * a)
        x, y = 0.108 * np.sin(ang), -0.030 - 0.100 * np.cos(ang)
        out.append([(x, y, -0.190, 0.040), (x * 0.9, y - 0.010, -0.270, 0.036), (x * 0.45, y - 0.018, -0.370, 0.012)])
    return out


BEARD = _beard_lines()
TASH = [[(0.006, -0.224, -0.094, 0.0090), (0.034, -0.226, -0.103, 0.0150), (0.074, -0.194, -0.119, 0.0140), (0.110, -0.170, -0.126, 0.0105), (0.131, -0.166, -0.096, 0.0025)],
        [(0.010, -0.216, -0.098, 0.0070), (0.048, -0.204, -0.116, 0.0110), (0.088, -0.182, -0.138, 0.0095), (0.112, -0.170, -0.150, 0.0025)]]


def beard(P0):
    P = s.mirror(P0)
    d, near, u, who = fc.locks(P, BEARD, 0.014)
    k = fc.whiskers(P, CHEEK)
    fine = np.sin((P[:, 1] * 1.0 - P[:, 2] * 0.25) * 330 + 2.0 * s.noise(P0, 14))                # short hair on the cheek, combed down and back
    o = _form(P)
    pelt = np.maximum(s.smax(o - 0.0150 * k - 0.0007 * fine, 0.35 * (0.10 - k) * 0.1, 0.002), -(o + 0.006))
    strand = np.where(pelt < near, fine, fc.strands(P, u, who, 8))
    d = s.smin(d - 0.0009 * strand, pelt, 0.028)
    keep = s.ell(P, (0, MOUTH.pts[0, 1] - 0.01, MOUTH.z - 0.004), (MOUTH.w * 1.02, 0.090, 0.040))          # clear of the lips
    d = s.smax(d, -keep, 0.012)
    q = s.local(P, (0, -0.196, -0.374))                                                       # a brass ring round the point
    return dict(hair=d, _part=s.step(-0.1, -0.9, strand) * 0.22, _grow=np.where(near < pelt - 0.002, F(1), k))


def tash(P0):
    P = s.mirror(P0)
    d, near, u, who = fc.locks(P, TASH, 0.008)
    st = fc.strands(P, u, who, 6)
    return dict(hair=d - 0.0005 * st, _part=s.step(-0.1, -0.9, st) * 0.25)


def paint_beard(P, N, L, f):
    if "_grow" in L:
        L = dict(L, _skin=lk.mix(lk.hexa(lk.SKIN["fighter"][1]), lk.hexa(HAIR[1]), F(0.45)))
    return fc.paint_hair(P, N, L, f, HAIR, (110, 110, 22))


def lids(upper):
    return lambda P, N, L, f: gb.paint_lid(P, N, L, f, EYE, "fighter", upper, "#6a3f34", "#241a18")


HEADS = dict(
    skull=(skull, paint_skull, (-0.22, -0.31, -0.48), (0.22, 0.27, 0.30), 0.0033), lid_up=(lambda P: dict(skin=EYE.upper(P)), lids(True), (0.0, -0.22, -0.06), (0.16, -0.06, 0.11), 0.0020),
    lid_low=(lambda P: dict(skin=EYE.lower(P)), lids(False), (0.0, -0.22, -0.06), (0.16, -0.06, 0.11), 0.0020), eye=(ball, lambda P, N, L, f: fc.goggle(P, EYE, "#fbf3e2", "#dca01e", "#6b3c0a", "#ffd95a", 34, 15), (0.01, -0.21, -0.04), (0.14, -0.08, 0.09), 0.0028),
    brow=(brow, paint_brow, (0.0, -0.25, 0.05), (0.17, -0.07, 0.14), 0.0020), teeth_up=(teeth_up, fc.paint_rows, (-0.09, -0.24, -0.15), (0.09, -0.08, -0.05), 0.0014),
    teeth_low=(teeth_low, fc.paint_rows, (-0.09, -0.26, -0.18), (0.09, -0.06, -0.05), 0.0014), ear=(ear, paint_ear, (0.08, -0.04, -0.09), (0.30, 0.20, 0.17), 0.0023),
    hair=(hair, paint_hair, (-0.24, -0.24, -0.24), (0.24, 0.40, 0.33), 0.0050), beard=(beard, paint_beard, (-0.22, -0.30, -0.47), (0.22, 0.10, 0.14), 0.0036), tash=(tash, paint_beard, (-0.15, -0.27, -0.23), (0.15, -0.13, -0.06), 0.0022))


# ---------------------------------------------------------------- plate, mail and leather
def _rim(o, e, r):
    """A rolled edge where a surface o meets a cut e."""
    return np.hypot(o, e) - r


def _chest(P):
    X = s.mirror(P)
    d = s.ell(X, (0, 0.0, 1.715), (0.385, 0.232, 0.225))
    d = s.smin(d, s.ell(X, (0.150, -0.110, 1.725), (0.185, 0.130, 0.135)), 0.05)                # the breast
    d = s.smin(d, s.ell(X, (0, -0.012, 1.415), (0.345, 0.228, 0.180)), 0.12)
    return d


def cuirass(P):
    X = s.mirror(P)
    z = P[:, 2]
    o = _chest(P)
    o = o + 0.010 * np.exp(-(P[:, 0] / 0.020) ** 2) * (P[:, 1] < 0) * s.step(1.92, 1.80, z) * s.step(1.48, 1.56, z)       # the crease down the middle
    t = (1.500 - z) / 0.070
    lame = np.clip(t, 0, 2.999)
    o = o - np.where((t > 0) & (t < 3), 0.017 * (1 - (lame % 1.0)) * s.step(0.0, 0.12, lame % 1.0) * -1 + 0.004, 0)          # three overlapping bands at the waist
    hole = s.norm((X - A(0.470, 0.0, 1.830)) / A(1.0, 0.95, 1.05)) - 0.172
    neck = s.norm((X - A(0, -0.010, 2.02)) / A(1.0, 0.92, 0.90)) - 0.200
    cut = np.maximum(np.maximum(-hole, -neck), 1.292 - z)
    pl = s.smax(o, cut, 0.008)
    pl = s.smax(pl, -(o + 0.035), 0.008)
    tr = np.minimum(np.minimum(_rim(o, hole, 0.0165), _rim(o, neck, 0.0185)), _rim(o + 0.002, z - 1.300, 0.0140))
    # a raised badge on the breast: a simple star-less shield of trim, only a ridge
    return dict(plate=pl, trim_f=tr, mail=s.torus(P, (0, 0.012, 1.900), 0.128, 0.052, None, 1.2), _o=o, _lame=np.where((t > 0) & (t < 3), lame % 1.0, 0.5), _y=P[:, 1], _hole=hole, _neck=neck)


def under(P):
    """Mail and padding where the plates part: round the arms' roots, the waist, the thighs."""
    X = s.mirror(P)
    d = s.ell(X, (0, 0.0, 1.70), (0.350, 0.200, 0.215))
    a = s.cone(X, (0.33, 0, 1.815), (0.66, 0.008, 1.815), 0.128, 0.112)
    return dict(mail=np.maximum(s.smin(d, a, 0.05), 0.300 - X[:, 0]))


def thigh(P):
    X = s.mirror(P)
    d, _ = s.tube(X, [(0.165, 0.0, 1.10), (0.176, -0.006, 0.88), (0.176, -0.006, 0.66)], [0.176, 0.150, 0.106], 10)
    return dict(mail=np.maximum(d, 0.70 - P[:, 2]))


def belt(P):
    a, _ = gb._round(P, (0, 0))
    e = (np.sqrt((P[:, 0] / 0.388) ** 2 + (P[:, 1] / 0.256) ** 2 + 1e-9) - 1) * 0.30
    d = s.smax(np.abs(e) - 0.022, np.abs(P[:, 2] - 1.248) - 0.050, 0.012)
    q = s.local(P, (0, -0.280, 1.248))
    b = s.box(q, (0, 0, 0), (0.070, 0.017, 0.062), 0.010)
    b = s.smax(b, -s.box(q, (0, -0.02, 0), (0.044, 0.016, 0.036), 0.006), 0.005)
    stud = s.ell(q, (0, -0.010, 0), (0.026, 0.016, 0.021))
    fill = s.smax((np.sqrt((P[:, 0] / 0.352) ** 2 + (P[:, 1] / 0.222) ** 2 + 1e-9) - 1) * 0.26, np.abs(P[:, 2] - 1.270) - 0.062, 0.02)
    return dict(leather=d, steel=np.minimum(b, stud), mail=fill, _a=a, _z=P[:, 2] - 1.248)


def tassets(P):
    """The skirt of plates: five in front and behind, each with a rounded foot and a pale edge."""
    X = s.mirror(P)
    a, _ = gb._round(P, (0, 0))
    z = P[:, 2]
    k = 10
    c = np.abs(np.mod(a / (2 * np.pi) * k + 0.5, 1.0) - 0.5) * 2                              # 0 in the middle of a plate, 1 at its edge
    fl = s.step(1.24, 0.90, z)
    rx, ry = 0.372 + 0.052 * fl, 0.232 + 0.040 * fl
    e = (np.sqrt((P[:, 0] / rx) ** 2 + (P[:, 1] / ry) ** 2 + 1e-9) - 1) * (0.28 + 0.02 * fl)
    tier = s.step(1.055, 1.045, z)
    e = e + 0.014 * tier - 0.012 * s.step(1.16, 1.06, z) * (1 - tier)
    o = e + 0.016 * c ** 4
    foot = np.where(tier > 0.5, 0.905 + 0.055 * c ** 2.5, 1.045)
    d = s.smax(np.abs(o) - 0.013, foot - z, 0.008)
    d = s.smax(d, z - 1.262, 0.01)
    d = s.smax(d, 0.010 - (1 - c) * 0.12, 0.010)
    return dict(plate=d, _o=o, _c=c, _tier=z - 1.05, _foot=z - foot)


def pauldron(P):
    X = s.mirror(P)
    q = X - A(0.505, 0.0, 1.842)
    d = s.ell(q, (0, 0, 0), (0.218, 0.212, 0.178))
    a = np.degrees(np.arctan2(np.hypot(q[:, 0] - 0.0, q[:, 1] * 0.55) * np.sign(q[:, 0] + 1e-6), q[:, 2] + 0.03))              # from the top outward
    t = (a - 38) / 24
    lam = np.clip(t, 0, 2.999)
    d = d + np.where((t > 0) & (t < 3), 0.016 * (1 - lam % 1.0) * s.step(0, 0.10, lam % 1.0) - 0.004, 0)
    low = -0.100 - 0.030 * np.cos(q[:, 1] * 9)
    cut = np.maximum(low - q[:, 2], -0.245 - q[:, 0])
    pl = s.smax(s.smax(d, cut, 0.010), -(d + 0.030), 0.008)
    tr = np.where(q[:, 0] > -0.17, _rim(d, q[:, 2] - low - 0.002, 0.0155), F(1))
    sp = None
    for a0, b0 in (((0.474, 0.0, 1.985), (0.480, 0.0, 2.098)), ((0.588, 0.082, 1.955), (0.652, 0.120, 2.045)), ((0.588, -0.082, 1.955), (0.652, -0.120, 2.045))):
        e = s.cone(X, a0, b0, 0.0330, 0.0030)
        sp = e if sp is None else np.minimum(sp, e)
        sp = np.minimum(sp, s.torus(X, A(*a0) + (A(*b0) - A(*a0)) * 0.10, 0.031, 0.0085, s.frame((1, 0, 0), s.unit(A(*b0) - A(*a0)))))
    return dict(plate=pl, trim_f=tr, steel=sp, _lame=np.where((t > 0) & (t < 3), lam % 1.0, 0.5), _o=d)


def arm(P):
    X = s.mirror(P)
    d, _ = s.tube(X, [(0.58, 0.006, 1.815), (0.70, 0.010, 1.818), (0.785, 0.014, 1.815), (0.90, 0.006, 1.815), (1.09, 0.0, 1.815)], [0.104, 0.106, 0.086, 0.092, 0.050], 16)
    d = s.smin(d, s.ell(X, (0.785, 0.082, 1.808), (0.040, 0.034, 0.034)), 0.03)
    return dict(skin=np.maximum(d, X[:, 0] - 1.07))


def vambrace(P):
    X = s.mirror(P)
    x = X[:, 0]
    r = np.interp(x, (0.83, 0.90, 1.02, 1.135), (0.121, 0.113, 0.092, 0.071)).astype(F)
    rho, al = np.hypot(P[:, 1] - 0.004, P[:, 2] - 1.815), np.arctan2(P[:, 1], P[:, 2] - 1.815)
    o = rho - r - 0.006 * np.exp(-(al / 0.22) ** 2)                                            # a ridge along the top
    d = s.smax(np.abs(o + 0.004) - 0.0125, np.abs(x - 0.984) - 0.150, 0.008)
    tr = np.minimum(_rim(o, x - 0.838, 0.0150), _rim(o, x - 1.130, 0.0110))
    st = s.smax(np.abs(o - 0.008) - 0.007, np.abs(x - 0.985) - 0.020, 0.005)
    return dict(plate=d, trim_f=tr, leather=st, _o=o)


def greave(P):
    X = s.mirror(P)
    z, x = P[:, 2], X[:, 0] - 0.176
    leg, _ = s.tube(X, [(0.176, -0.012, 0.790), (0.176, -0.006, 0.660), (0.178, 0.028, 0.500), (0.177, 0.030, 0.330), (0.176, 0.022, 0.185), (0.176, 0.020, 0.110)], [0.124, 0.113, 0.139, 0.104, 0.078, 0.086], 24)
    leg = leg - 0.012 * np.exp(-(x / 0.022) ** 2) * (P[:, 1] < 0) * s.step(0.10, 0.25, z)                                  # the shin's ridge
    leg = np.maximum(leg, z - 0.785)
    knee = s.ell(X, (0.176, -0.105, 0.740), (0.092, 0.070, 0.090))
    knee = knee - 0.010 * np.exp(-(x / 0.020) ** 2) * (P[:, 1] < -0.1)
    ft = s.ell(X, (0.178, -0.075, 0.030), (0.112, 0.205, 0.098))
    ft = s.smin(ft, s.ell(X, (0.176, 0.080, 0.030), (0.092, 0.095, 0.095)), 0.05)
    ft = s.smin(ft, s.ell(X, (0.176, -0.010, 0.105), (0.100, 0.115, 0.090)), 0.05)
    t = (-0.035 - P[:, 1]) / 0.062
    lam = np.clip(t, 0, 2.999)
    ft = ft + np.where((t > 0) & (t < 3) & (z > 0.0), 0.012 * (1 - lam % 1.0) * s.step(0, 0.12, lam % 1.0) - 0.003, 0)
    ft = np.maximum(ft, -0.045 - z)
    sole = s.smax(s.smax(ft - 0.012, z + 0.022, 0.006), -0.066 - z, 0.008)
    d = s.smin(leg, ft, 0.03)
    kt = _rim(knee, leg - 0.004, 0.0120)
    d = np.minimum(d, knee)
    top = _rim(leg, z - 0.778, 0.0160)
    ank = s.smax(leg - 0.006, np.abs(z - 0.175 - 0.02 * np.cos(np.arctan2(x, -P[:, 1]))) - 0.018, 0.006)
    return dict(plate=d, trim_f=np.minimum(top, np.where(P[:, 1] < -0.06, kt, F(1))), leather=np.minimum(sole, ank), _lame=np.where((t > 0) & (t < 3) & (z > 0) & (z < 0.14), lam % 1.0, 0.5), _knee=knee)


# the axe: where it is, and which way it goes, in the rig's units at rest
AXE_AT, AXE_WAY = A(-1.391, 0.0, 1.735), s.unit(A(0.125, -0.930, 0.345))
_b = A(0.876, 0.358, 0.321)
AXE_R = np.stack([AXE_WAY, s.unit(_b - AXE_WAY * (_b @ AXE_WAY)), np.cross(AXE_WAY, s.unit(_b - AXE_WAY * (_b @ AXE_WAY)))]).astype(F)


def axe(P):
    """x along the haft (0 in the fist), y out along the blades, z through them."""
    q = (P - AXE_AT) @ AXE_R.T
    x, y, z = q[:, 0], np.abs(q[:, 1]), np.abs(q[:, 2])
    h, _ = s.tube(q, [(-0.52, 0, 0), (0.0, 0, 0), (0.60, 0, 0), (1.28, 0, 0)], 0.0225, 5)
    butt = s.ell(q, (-0.535, 0, 0), (0.040, 0.036, 0.036))
    turns = np.cos((x + 0.012 * np.arctan2(q[:, 2], q[:, 1]) / np.pi) * 2 * np.pi / 0.026)
    w = np.hypot(q[:, 1], q[:, 2]) - 0.0255 + 0.0008 * turns                                   # bound smooth: the turns are painted
    wrap = s.smax(w, np.abs(x - 0.02) - 0.190, 0.004)
    c = x - 1.14
    top, bot = 0.115 + 0.62 * (y / 0.38) ** 1.7 * 0.24, 0.115 + 0.62 * (y / 0.38) ** 1.7 * 0.24
    edge = np.hypot(c / 1.05, y - 0.020) - 0.345                                                 # the cutting edge: an arc
    prof = np.maximum(np.maximum(np.abs(c) - (0.085 + 0.52 * np.maximum(y - 0.05, 0) ** 1.25 * 1.25), edge), 0.012 - y)
    th = 0.0265 - 0.030 * s.step(-0.075, 0.0, edge) * 0.72
    blade = s.smax(prof * 0.8, z - th, 0.004)
    eye = s.box(q, (1.14, 0, 0), (0.115, 0.052, 0.050), 0.014)
    cap = s.cone(q, (1.24, 0, 0), (1.375, 0, 0), 0.034, 0.003)
    return dict(wood=h, trim_f=np.minimum(butt, cap), grip=wrap, steel=blade, plate=eye, _edge=edge, _x=x, _c=c, _y=y, _turn=turns)


def coat(P, N, ao, bd, mat, seed=0):
    """Painted plate: a broad soft shine, dark under, pale worn edges, a few nicks."""
    d, b, l = (lk.hexa(x) for x in lk.CLOTH[mat])
    h = N[:, 2] * 0.80 - N[:, 1] * 0.30 + 0.16 * (s.noise(P, 5, seed) - 0.5)
    c = lk.mix(np.zeros((len(P), 3), F) + b, d, 0.80 * s.step(0.10, -0.75, h) + 0.0)
    c = lk.mix(c, l, 0.55 * s.step(0.25, 0.85, h))
    c = lk.mix(c, d, np.clip(0.95 * (1 - ao) + 1.0 * np.clip(-bd, 0, 0.5), 0, 0.9))
    wear = np.clip(bd * 5 - 0.30, 0, 1) * (0.45 + 0.75 * s.noise(P, 24, seed + 2))
    c = lk.over(c, l, 0.65 * wear)
    nick = s.step(0.80, 0.86, s.noise(P, (70, 16, 30), 6)) * s.step(0.45, 0.6, s.noise(P, 6, 8))
    return lk.over(c, l, 0.20 * nick)


def paint_worn(P, N, L, f):
    ao, bd = s.occlusion(WORLD, P, N, 0.13), s.bend(f, P, 0.012)
    names = [k for k in L if k[0] != "_"]
    who = np.stack([L[k] for k in names], 1).argmin(1)
    c = np.zeros((len(P), 3), F)
    for i, k in enumerate(names):
        m = who == i
        if not m.any():
            continue
        p, n, o, b = P[m], N[m], ao[m], bd[m]
        g = lambda key: L[key][m]                                                               # noqa: E731,B023
        if k == "plate":
            q = coat(p, n, o, b, "plate", 1)
            if "_lame" in L:
                q = lk.over(q, "#cbb8ea", 0.60 * s.step(0.16, 0.07, g("_lame")) * s.step(0.0, 0.05, g("_lame")))
                q = lk.glaze(q, "#5a4a78", 0.65 * s.step(0.72, 1.0, g("_lame")))
            if "_hole" in L:                                                                    # a fine line of trim, set in from the edges
                e = np.minimum(g("_hole"), g("_neck"))
                q = lk.over(q, lk.CLOTH["trim_f"][1], 0.85 * np.exp(-((e - 0.040) / 0.0045) ** 2) * (np.abs(p[:, 1]) > 0.02))
                q = lk.glaze(q, "#4a3a66", 0.8 * np.exp(-(p[:, 0] / 0.0060) ** 2) * (p[:, 1] < 0) * (p[:, 2] > 1.50))
            if "_tier" in L:
                e = np.where(g("_tier") > 0, F(1), np.minimum(g("_foot"), (1 - g("_c")) * 0.115 + 0.006))
                q = np.where((e < 0.021)[:, None], gb.metal(p, n, o, b, "trim_f"), q)            # the edge of trim round each plate
                q = lk.glaze(q, "#3a2c52", 0.75 * np.exp(-((e - 0.024) / 0.0045) ** 2))
                q = lk.glaze(q, "#4a3a66", 0.8 * s.step(0.80, 0.97, g("_c")) * (g("_tier") > 0))
                q = lk.over(q, "#cbb8ea", 0.55 * np.exp(-((g("_tier")) / 0.007) ** 2))
                r = np.hypot((1 - g("_c")) * 0 + g("_c") * 0.11, p[:, 2] - 1.105)
                q = lk.over(q, lk.CLOTH["trim_f"][1], 0.95 * s.step(0.0155, 0.0125, r))
                q = lk.over(q, "#fff3c8", 0.9 * s.step(0.006, 0.003, np.hypot(g("_c") * 0.11 - 0.002, p[:, 2] - 1.109)))
        elif k in ("trim_f", "steel"):
            q = gb.metal(p, n, o, b, k)
            if "_edge" in L and k == "steel":
                e = g("_edge")
                q = lk.mix(np.zeros((len(p), 3), F) + lk.hexa("#7d8294"), lk.hexa("#a4a9ba"), s.noise(p, (30, 8, 8), 2))
                q = lk.over(q, "#5f6375", 0.7 * s.step(0.12, 0.02, g("_y")))
                q = lk.over(q, "#eef1f8", 0.95 * s.step(-0.060, -0.052, e))
                q = lk.over(q, "#5c6072", 0.8 * np.exp(-((e + 0.062) / 0.004) ** 2))
                q = lk.over(q, "#ffffff", 0.7 * s.step(0.66, 0.74, s.noise(p, 30, 5)) * s.step(-0.040, -0.010, e))
                ring = np.abs(np.hypot(g("_c"), g("_y") - 0.165) - 0.046)                         # an inlaid ring on each blade
                q = lk.over(q, lk.CLOTH["trim_f"][1], 0.95 * s.step(0.0085, 0.0060, ring))
                q = lk.over(q, "#6b2d2a", 0.9 * s.step(0.024, 0.020, np.hypot(g("_c"), g("_y") - 0.165)))
        elif k == "mail":
            q = lk.body(lk.CLOTH["mail"], p, n, o, b, 9, 0.08, up=0.14)
            u, v = (p[:, 2] * 46, p[:, 0] * 46) if np.ptp(p[:, 2]) > np.ptp(p[:, 0]) * 0.9 else (p[:, 0] * 46, p[:, 2] * 46)
            v = v + p[:, 1] * 30
            ringy = np.abs(np.hypot(np.mod(u, 1) - 0.5, np.mod(v + 0.5 * np.floor(u), 1) - 0.5) - 0.34)
            q = lk.over(q, "#9a9dac", 0.65 * s.step(0.15, 0.05, ringy))
            q = lk.over(q, "#17171d", 0.55 * s.step(0.20, 0.32, ringy))
        elif k == "leather" or k == "grip":
            q = lk.body(lk.CLOTH[k], p, n, o, b * 1.5, 12, 0.14, up=0.14, seed=7)
            q = lk.over(q, lk.CLOTH[k][2], 0.6 * np.clip(b * 6 - 0.4, 0, 1))
            if "_turn" in L:
                q = lk.glaze(q, "#5a3a28", 0.6 * s.step(0.55, 0.98, g("_turn")))
            if "_a" in L:
                q = lk.over(q, "#e2bd84", 0.8 * np.exp(-((np.abs(g("_z")) - 0.036) / 0.0040) ** 2) * gb.dashes(g("_a"), 9))
        elif k == "wood":
            q = lk.body(lk.CLOTH["wood"], p, n, o, b, 9, 0.1, up=0.15)
            r = s.noise((p - AXE_AT) @ AXE_R.T, (7, 90, 90), 4)
            q = lk.over(q, lk.CLOTH["wood"][0], 0.5 * s.step(0.55, 0.75, r))
        else:
            q = lk.body(lk.SKIN["fighter"], p, n, o, b, 7, 0.10, up=0.10)
            q = lk.over(q, lk.WARM["fighter"], 0.4 * np.exp(-(s.norm((np.abs(p) - A(0.785, 0.09, 1.81)) / 0.06)) ** 2))
            q = lk.glaze(q, "#8ba062", 0.4 * s.spots(p, 14, 0.24, 3))
        c[m] = q
    return c


_all = (cuirass, under, thigh, belt, tassets, pauldron, arm, vambrace, greave)
WORLD = lambda P: np.minimum.reduce([s.least(f(P)) for f in _all]).astype(F)                        # noqa: E731
WORN = dict(
    cuirass=(cuirass, paint_worn, (-0.48, -0.31, 1.26), (0.48, 0.29, 2.00), 0.0075), under=(under, paint_worn, (0.28, -0.22, 1.62), (0.80, 0.22, 2.00), 0.0090), thigh=(thigh, paint_worn, (-0.02, -0.21, 0.68), (0.38, 0.21, 1.30), 0.0100),
    belt=(belt, paint_worn, (-0.45, -0.34, 1.18), (0.45, 0.31, 1.32), 0.0060), tassets=(tassets, paint_worn, (-0.47, -0.33, 0.87), (0.47, 0.33, 1.28), 0.0065),
    pauldron=(pauldron, paint_worn, (0.24, -0.24, 1.68), (0.76, 0.24, 2.11), 0.0065), arm=(arm, paint_worn, (0.55, -0.12, 1.69), (1.09, 0.13, 1.94), 0.0070), vambrace=(vambrace, paint_worn, (0.80, -0.17, 1.65), (1.16, 0.17, 1.99), 0.0060),
    greave=(greave, paint_worn, (0.03, -0.31, -0.08), (0.34, 0.20, 0.86), 0.0070), axe=(axe, paint_worn, (-1.90, -1.42, 1.48), (-0.85, 0.56, 2.42), 0.0070))
MIRRORED = ("lid_up", "lid_low", "eye", "brow", "ear", "hand", "under", "thigh", "pauldron", "arm", "vambrace", "greave")

LIGHT = dict(skull=(2400, 2.2), lid_up=(120, 2.2), lid_low=(100, 2.2), eye=(170, 3.2), brow=(130, 1.8), teeth_up=(220, 1.3), teeth_low=(320, 1.3), ear=(310, 1.4), hair=(1000, 1.2), beard=(1000, 1.4), tash=(320, 1.6), hand=(1520, 1.9),
             cuirass=(900, 1.0), under=(110, 0.7), thigh=(110, 0.7), belt=(330, 1.0), tassets=(860, 0.95), pauldron=(500, 1.0), arm=(150, 0.9), vambrace=(260, 1.0), greave=(560, 0.95), axe=(540, 0.85))
SOFTEN = dict(hair=0.011)
OPEN = ("hair", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "tash", "axe", "beard")
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, axe=0.35)
APART = ("axe",)
SOFT = ("hair", "tash", "brow")


def unseen(k, P):
    if k == "skull":
        X = s.mirror(P)
        return ((P[:, 2] < -0.43) | (s.least(hair(P)) < -0.010) & (P[:, 2] > 0.0) | (P[:, 2] < -0.235) & (s.least(beard(P)) < -0.012) & False) & (X[:, 0] >= 0)
    if k == "hair":
        return s.solid(skull)(P) < -0.012
    if k == "beard":
        return s.solid(skull)(P) < -0.010
    if k == "eye":
        return EYE.look(P)[0] > 95
    L = {"cuirass": cuirass, "pauldron": pauldron}.get(k)
    if L:
        return L(P)["_o"] < -0.022
    if k == "vambrace":
        return (vambrace(P)["_o"] < -0.010) & (np.abs(P[:, 0] - 0.984) < 0.125)
    if k == "thigh":
        return P[:, 2] > 1.10
    if k == "tassets":
        L = tassets(P)
        return (L["_o"] < -0.006) & (L["_foot"] > 0.05) & (L["_tier"] < -0.01) | (L["_o"] < -0.006) & (L["_tier"] > 0.0)
    return np.zeros(len(P), bool)


def jaw(P, M=MOUTH, neck=(-0.36, -0.26)):
    x = np.abs(P[:, 0]) / M.w
    o = M.off(P)
    sharp, soft = s.step(0.001, -0.001, o), s.step(0.014, -0.045, o)
    return (sharp + (soft - sharp) * s.step(0.97, 1.40, x)) * s.step(0.02, -0.09, P[:, 1]) * s.step(neck[0], neck[1], P[:, 2])


def weights(k, P, near):
    one = np.ones(len(P), F)
    if k == "skull":
        j, n = jaw(P), 0.8 * s.step(-0.20, -0.36, P[:, 2]) * s.step(-0.17, -0.06, P[:, 1])
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "chest": n}
    if k == "beard":
        j = s.step(-0.055, -0.135, P[:, 2]) * s.step(0.03, -0.05, P[:, 1])
        return {"jaw": j, "head": 1 - j}
    if k == "teeth_low":
        return {"jaw": one}
    if k in ("teeth_up", "hair", "tash", "ear"):
        return {"head": one}
    if k in ("lid_up", "eye", "lid_low", "brow"):
        return {("lid" if k == "lid_up" else k) + ".l": one}
    if k in ("cuirass", "belt"):                               # plate does not bend with the arms
        a, b = s.step(1.30, 1.42, P[:, 2]), s.step(1.52, 1.68, P[:, 2])
        return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b} if k == "cuirass" else {"hips": one}
    if k == "tassets":
        a = 0.60 * s.step(1.16, 0.92, P[:, 2])
        l = s.step(-0.10, 0.10, P[:, 0])
        return {"hips": 1 - a, "upperleg.l": a * l, "upperleg.r": a * (1 - l)}
    if k == "axe":
        return {"hand.r": one}
    if k == "pauldron":
        return {"upperarm.l": one}
    if k == "under":
        a = s.step(0.34, 0.50, P[:, 0])
        return {"chest": 1 - a, "upperarm.l": a}
    if k in ("vambrace", "arm"):
        a = s.step(0.71, 0.86, P[:, 0]) if k == "arm" else one
        return {"upperarm.l": 1 - a, "lowerarm.l": a}
    if k == "thigh":
        a = s.step(0.74, 0.60, P[:, 2])
        return {"upperleg.l": 1 - a, "lowerleg.l": a}
    return near(P)


def head_bones(E, H, brow_a, brow_b, jaw_a, jaw_b, lid=True):
    e = E.c
    out = {"jaw": ("head", H(jaw_a), H(jaw_b), (0, 0, 1)), "eye.l": ("head", H(e), H(e + A(0, -0.08, 0)), (0, 0, 1)), "lid_low.l": ("head", H(e), H(e + A(0, -0.09, -0.02)), (0, 0, 1)),
           "brow.l": ("head", H(brow_a), H(brow_b), (0, 0, 1))}
    if lid:
        out["lid.l"] = ("head", H(e), H(e + A(0, -0.09, 0.02)), (0, 0, 1))
    return out


def new_bones():
    H = lambda p: tuple(A(*p) * HEAD + HEAD_AT)                                                # noqa: E731
    out = head_bones(EYE, H, (0.060, -0.200, 0.100), (0.130, -0.15, 0.095), (0, 0.005, -0.075), (0, -0.16, -0.19))
    for n, (J, U) in hv.bones(lk.HANDS[NAME]).items():
        for k in range(3):
            out[f"{n}.{k + 1}.l"] = ("hand.l" if k == 0 else f"{n}.{k}.l", tuple(J[k] * HAND + WRIST), tuple(J[k + 1] * HAND + WRIST), tuple(U[k]))
    return out
