"""The goblin, smooth and painted: the same stagehand on the same skeleton (green, orange eyes, long nose, big ears, hood).

Head pieces are shaped in the head's own space (goblin_lp.PLACE: scale 1.24, middle at 0, -0.105, 1.8648 of the rig),
the rest in the rig's own units at rest (arms out, palms down).
"""
import numpy as np

import face_v3 as fc
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

HEAD_AT, HEAD = A(0, -0.105, 1.8648), 1.24
EYE = fc.Eye((0.112, -0.196, 0.018), 0.060, up=25, low=20, wide=1.04, tall=0.82, tilt=0, turn=12, back=0.35)


# ---------------------------------------------------------------- the head: gaunt, long in the nose, all grin
def _form(P):
    """The skull and the flesh on it, without eyes or mouth."""
    d = s.ell(P, (0, 0.045, 0.065), (0.224, 0.250, 0.196))
    d = s.smin(d, s.ell(P, (0, -0.085, -0.045), (0.160, 0.158, 0.160)), 0.08)
    d = s.smin(d, s.ell(P, (0, -0.080, -0.180), (0.132, 0.132, 0.086)), 0.07)
    d = s.smin(d, s.ell(P, (0.148, -0.150, -0.050), (0.050, 0.056, 0.027), s.rot((0, 1, 0), 18)), 0.036)      # a sharp cheekbone
    d = s.smin(d, s.ell(P, (0, -0.172, -0.176), (0.143, 0.094, 0.064)), 0.050)                               # the jaws push forward
    d = s.smin(d, s.ell(P, (0, -0.244, -0.268), (0.052, 0.058, 0.044), s.rot((1, 0, 0), -14)), 0.075)        # a knob of a chin
    d = s.smin(d, s.cone(P, (0, 0.05, -0.16), (0, 0.05, -0.44), 0.098, 0.100), 0.07)
    d = s.smax(d, -s.ell(P, (0.180, -0.180, -0.104), (0.040, 0.066, 0.028), s.rot((0, 1, 0), 20)), 0.045)     # and a hollow under it
    b, _ = s.tube(P, [(0.0, -0.222, 0.076), (0.050, -0.239, 0.089), (0.112, -0.229, 0.086), (0.160, -0.170, 0.062)], [0.026, 0.034, 0.032, 0.020], 16)
    return s.smin(d, b, 0.060)                                                                              # the heavy brow


def _nose(P):
    n, _ = s.tube(P, [(0, -0.226, 0.048), (0, -0.284, 0.018), (0, -0.336, -0.032), (0, -0.371, -0.092), (0, -0.368, -0.152)], [0.020, 0.028, 0.0345, 0.0315, 0.0100], 32)
    n = s.smin(n, s.ell(P, (0, -0.298, 0.004), (0.023, 0.030, 0.019)), 0.02)                                # the old break in it
    n = s.smin(n, s.ell(P, (0, -0.284, -0.080), (0.037, 0.080, 0.032), s.rot((1, 0, 0), -14)), 0.03)
    w = s.ell(P, (0.038, -0.307, -0.088), (0.026, 0.042, 0.0225), s.rot((1, 0, 0), -20))
    return s.smin(n, w, 0.018)


_front = lambda P: s.smin(_form(P), _nose(P), 0.030)          # noqa: E731
MOUTH = fc.Mouth(_form, 0.131, -0.198, 0.057, gap=0.0050, deep=0.14, tall=0.040, power=2.0, broad=0.62, open_mid=0.0125)
FOLD = ((0.050, -0.086), (0.094, -0.104), (0.138, -0.110))
WARTS = [(x, z, q) for x, z, q in ((0.022, -0.028, 0.0085), (-0.150, -0.070, 0.0085), (-0.128, -0.058, 0.0055), (0.085, -0.262, 0.0075), (0.012, 0.030, 0.0070), (-0.034, -0.288, 0.0065), (0.150, -0.088, 0.0060))]
WARTS = [(A(x, float(fc.surface(_front, [(abs(x), z)])[0]), z), q) for x, z, q in WARTS]


def skull(P0):
    P = s.mirror(P0)
    d = EYE.mound(_form(P), P, 0.022, 1.20, 0.86)
    d = s.smin(d, _nose(P), 0.030)
    lines = np.zeros(len(P), F)
    for y, z, w in ((-0.262, 0.036, 0.0060), (-0.300, 0.006, 0.0060), (-0.340, -0.030, 0.0065)):         # wrinkles over the bridge
        lines = np.maximum(lines, 0.40 * np.exp(-((P[:, 2] - z - 0.25 * P[:, 0]) / w) ** 2) * s.step(0.050, 0.022, P[:, 0]) * (np.abs(P[:, 1] - y) < 0.05))
    for x0 in (0.013,):                                                                                    # two furrows between the brows
        lines = np.maximum(lines, 0.15 * np.exp(-((P[:, 0] - x0 - 0.10 * (P[:, 2] - 0.06)) / 0.0045) ** 2) * s.step(0.030, 0.050, P[:, 2]) * s.step(0.105, 0.080, P[:, 2]) * (P[:, 1] < -0.15))
    front = s.step(-0.100, -0.140, P[:, 1])
    for k, pts in enumerate((((0.060, -0.052), (0.110, -0.062), (0.160, -0.030)), ((0.066, -0.068), (0.116, -0.078), (0.158, -0.052)))):       # pouches under the eyes
        lines = np.maximum(lines, (0.9 - 0.25 * k) * fc.stroke(P, pts, 0.0052) * front)
    d = d + 0.0050 * lines
    n = s.ell(P, (0.0275, -0.334, -0.115), (0.0105, 0.019, 0.0100), s.rot((0, 0, 1), 18))
    d = s.smax(d, -n, 0.010)
    fold = fc.stroke(P, FOLD, 0.011) * s.step(-0.130, -0.175, P[:, 1])
    d = d + 0.006 * fold
    d, up, low = MOUTH.lips(d, P, 0.0115, 0.0140, 0.018, 0.0225, 0.001)
    under = fc.stroke(P, ((0.0, -0.246), (0.040, -0.240)), 0.012) * (P[:, 1] < -0.1)
    d = d + 0.006 * under
    for c, q in WARTS:
        d = s.smin(d, s.norm(P0 - c) - q, 0.006)
    d = d + 0.0016 * (s.noise(P0, 34, 3) - 0.5) + 0.0010 * (s.noise(P0, 80, 4) - 0.5)                       # hide, not rubber
    d, room = MOUTH.cut(d, P)
    d = EYE.hole(d, P, 0.008)
    return dict(skin=d, _room=room, _up=up, _low=low, _fold=np.maximum(np.maximum(fold, 0.85 * lines), 0.6 * under), _nostril=n)


def paint_skull(P0, N, L, f):
    P = s.mirror(P0)
    ao, bd = s.occlusion(f, P0, N, 0.12), s.bend(f, P0, 0.012)
    deep = s.occlusion(HOODED, P0, N, 0.30)                                                              # the shade of the hood lies on him
    c = lk.body(lk.SKIN["goblin"], P0, N, ao, bd * 1.2, 7.0, 0.16, up=0.10)
    c = lk.over(c, "#c08c3c", 0.70 * np.exp(-(s.norm((P - A(0, -0.371, -0.100)) / A(0.056, 0.080, 0.075))) ** 2))
    c = lk.over(c, "#dcae58", 0.40 * np.exp(-(s.norm((P - A(0.0, -0.345, -0.036)) / A(0.012, 0.05, 0.050))) ** 2))
    c = lk.over(c, "#a8713a", 0.34 * np.exp(-(s.norm((P - A(0.152, -0.200, -0.045)) / A(0.040, 0.08, 0.020))) ** 2))
    c = lk.over(c, "#2f4419", 0.55 * np.exp(-(s.norm((P - EYE.c) / A(1.55, 2.2, 1.35) / EYE.r)) ** 6) * (P[:, 1] < -0.1))                  # sunk eyes
    c = lk.over(c, "#3a5220", 0.55 * np.exp(-(s.norm((P - A(0.160, -0.20, -0.112)) / A(0.040, 0.09, 0.034))) ** 2))                        # the hollow
    c = lk.over(c, "#5e4a2c", 0.30 * np.exp(-(s.norm((P - A(0.110, -0.24, -0.056)) / A(0.050, 0.09, 0.014))) ** 2))
    lip = s.step(0.008, 0.0, np.minimum(L["_up"], L["_low"])) * (P[:, 1] < -0.12) * s.step(1.0, 0.86, P[:, 0] / MOUTH.w)
    c = lk.over(c, "#6e5532", 0.55 * lip)
    c = lk.glaze(c, "#4a4c28", 0.62 * L["_fold"])
    crack = s.step(0.045, 0.0, np.abs(s.noise(P0, 24, 7) - 0.5)) * s.step(0.40, 0.60, s.noise(P0, 7, 9))                                  # fine cracks in the leather of his skin
    c = lk.glaze(c, "#6a7038", 0.20 * crack)
    c = lk.glaze(c, "#6f7a3a", 0.45 * s.spots(P0, 20, 0.25, 4))
    c = lk.over(c, lk.SKIN["goblin"][2], 0.22 * s.step(0.62, 0.8, s.noise(P0, 40, 11)) * ao)
    for w, q in WARTS:
        c = lk.over(c, "#9a7a3e", 0.65 * s.step(q * 1.5, q * 0.8, s.norm(P0 - w)))
    ridge = fc.stroke(P, ((0.044, 0.100, 0.8), (0.110, 0.108, 1.0), (0.172, 0.096, 0.5)), 0.013) * (P[:, 1] < -0.12)
    c = lk.over(c, "#2a2a14", 0.62 * ridge * (0.6 + 0.8 * s.noise(P0, (150, 40, 60), 13)))                  # a thin dark brow, more shade than hair
    c = lk.over(c, "#1c0e0c", s.step(0.004, -0.004, L["_nostril"]) * 0.9)
    c = c * (0.66 + 0.34 * s.step(0.10, 0.70, deep))[:, None]
    y = np.interp(P[:, 0], MOUTH.pts[:, 0], MOUTH.pts[:, 1]).astype(F)
    return lk.over(c, "#2a0f12", s.step(0.0035, 0.0012, L["_room"]) * s.step(0.003, 0.009, P[:, 1] - y) * s.step(1.10, 1.03, P[:, 0] / MOUTH.w))


def lid_up(P):
    return dict(skin=EYE.upper(P))


def lid_low(P):
    return dict(skin=EYE.lower(P))


def paint_lid(P, N, L, f, E=EYE, who="goblin", upper=True, rim="#4a2a1c", lash="#17130c", line=5.0):
    d, b, l = (lk.hexa(x) for x in lk.SKIN[who])
    q = s.local(P, E.c, E.R)
    a = np.degrees(np.arctan2(q[:, 2], -q[:, 1]))                                       # how far up round the eye
    e = (a - E.up) if upper else (-E.low - a)
    g = who == "goblin"
    c = lk.mix(np.zeros((len(P), 3), F) + (lk.mix(d, b, F(0.45)) if g else b), l, (0.22 if g else 0.55) * np.exp(-((e - 13) / 10) ** 2) if upper else (0.18 if g else 0.35) * np.exp(-((e - 9) / 8) ** 2))
    c = lk.mix(c, d, 0.75 * s.step(24, 46, e))
    c = lk.over(c, lk.WARM[who], (0.18 if g else 0.35) * s.step(16, 2, e))
    c = lk.over(c, lash if upper else rim, (0.85 if upper else 0.55) * s.step(line, line * 0.2, e))
    inner = s.norm(q) < E.r * 1.05
    return np.where(inner[:, None], lk.hexa(rim), c)


def ball(P):
    return dict(eye=EYE.ball(P))


def paint_eye(P, N, L, f):
    """Amber all over, with a tall dark pupil, and light enough to show from inside the hood."""
    a, q = EYE.look(P)
    ang = np.arctan2(q[:, 2], q[:, 0])
    c = lk.mix(np.zeros((len(P), 3), F) + lk.hexa("#f6bd34"), lk.hexa("#c8751a"), s.step(30, 62, a))
    fib = 0.5 + 0.5 * np.sin(ang * 21 + 3 * np.sin(ang * 6))
    i = lk.mix(np.zeros((len(P), 3), F) + lk.hexa("#ee8a14"), lk.hexa("#ffd257"), np.clip(0.60 * s.step(0.25, -0.35, q[:, 2]) + 0.30 * fib * s.step(9, 26, a), 0, 1))
    i = lk.mix(i, lk.hexa("#8a3a08"), 0.80 * s.step(24, 30, a))
    c = lk.mix(c, i, s.step(32, 30, a))
    c = c * (0.72 + 0.28 * s.step(0.40, 0.05, q[:, 2]))[:, None]
    pu = np.hypot(q[:, 0] / 0.125, q[:, 2] / 0.235)
    c = lk.mix(c, lk.hexa("#120906"), s.step(1.05, 0.92, pu) * (q[:, 1] < 0))
    for x, z, r_, k in ((-0.17, 0.15, 0.085, 1.0), (0.16, -0.17, 0.045, 0.45)):
        c = lk.mix(c, lk.hexa("#fffbe8"), k * s.step(r_, r_ * 0.7, np.hypot(q[:, 0] - x, q[:, 2] - z)) * (q[:, 1] < 0))
    return c


# ---------------------------------------------------------------- teeth, tongue
def _tooth(P, x, z, y, r, long, lean=0.0, curl=0.0):
    a = A(x, y, z)
    b = a + A(lean * long, -0.006, long)
    d, u = s.tube(P, [a, (a + b) / 2 + A(-lean * long * 0.2, curl, 0), b], [r, r * 0.86, r * 0.20], 12)
    return d, u


def _arc(u):
    """Where the front of the gums runs, inside the lips."""
    x = np.abs(u) * MOUTH.w
    return float(np.interp(x, MOUTH.pts[:, 0], MOUTH.pts[:, 1])) + 0.030, float(MOUTH.line(np.array([x]))[0])


def _fang(P, u, long, r, out=0.0, lean=0.0, top=True, chip=False):
    """One tooth at u along the grin (below 0: his right), from its gum to the point."""
    y, z = _arc(u)
    sg = 1 if u >= 0 else -1
    x = u * MOUTH.w
    if top:
        a, b = A(x, y + 0.004 - out, z + 0.030), A(x + sg * lean * long, y - 0.006 - out, z + 0.030 - long)
    else:
        a, b = A(x, y + 0.006 - out, z - 0.034), A(x + sg * lean * long, y - 0.008 - out, z - 0.034 + long)
    m = (a + b) / 2 + A(sg * abs(lean) * 0.10 * long, -0.004, 0)
    return s.tube(P, [a, m, b], [r, r * 0.82, r * (0.42 if chip else 0.12)], 12)


UP = ((-0.78, 0.040, 0.0090), (-0.64, 0.054, 0.0125), (-0.46, 0.046, 0.0115), (-0.27, 0.038, 0.0105), (-0.09, 0.047, 0.0120), (0.11, 0.040, 0.0115), (0.29, 0.049, 0.0110), (0.47, 0.037, 0.0110), (0.63, 0.056, 0.0125), (0.78, 0.038, 0.0090))
DOWN = ((-0.40, 0.032, 0.0100), (-0.22, 0.027, 0.0095), (-0.05, 0.034, 0.0105), (0.14, 0.028, 0.0095), (0.33, 0.035, 0.0105))


def _set(P, rows_, top):
    d, U = None, None
    for i, (u, l, q) in enumerate(rows_):
        e, t = _fang(P, u, l, q, lean=0.10 * (-1) ** i, top=top)
        U = t if d is None else np.where(e < d, t, U)
        d = e if d is None else np.minimum(d, e)
    return d, U


def teeth_up(P0):
    """Uneven and sharp, no two alike."""
    P = s.mirror(P0)
    d, U = _set(P0, UP, True)
    pts = [(u * MOUTH.w, _arc(u)[0] + 0.020, _arc(u)[1] + 0.036) for u in (0, 0.25, 0.5, 0.70)]
    gum, _ = s.tube(P, pts, 0.0125, 9)
    return dict(tooth=d, gum=gum, _u=U)


def teeth_low(P0):
    """The lower row, and the two tusks that stand up over the lip, one of them chipped."""
    P = s.mirror(P0)
    d, U = _set(P0, DOWN, False)
    for u, l, chip in ((-0.68, 0.076, False), (0.68, 0.066, True)):
        y, z = _arc(u)
        sg = 1 if u > 0 else -1
        a, b = A(u * MOUTH.w, y - 0.004, z - 0.022), A(u * MOUTH.w + sg * 0.013, y - 0.038, z - 0.034 + l)      # rooted behind the lip, out over it
        e, t = s.tube(P0, [a, A(u * MOUTH.w + sg * 0.004, y - 0.030, z + 0.004), b], [0.0150, 0.0175, 0.0080 if chip else 0.0022], 16)
        U = np.where(e < d, t, U)
        d = np.minimum(d, e)
    pts = [(u * MOUTH.w, _arc(u)[0] + 0.026, _arc(u)[1] - 0.038) for u in (0, 0.2, 0.4, 0.58)]
    gum, _ = s.tube(P, pts, 0.0115, 9)
    tg = s.ell(P, (0, MOUTH.pts[0, 1] + 0.080, MOUTH.z - 0.030), (0.062, 0.066, 0.015))
    tg = tg + 0.005 * np.exp(-(P[:, 0] / 0.007) ** 2) * (P[:, 2] > MOUTH.z - 0.030)
    return dict(tooth=d, gum=gum, tongue=tg, _u=U)


def paint_teeth(P, N, L, f):
    c = np.zeros((len(P), 3), F) + lk.hexa("#b5564f")
    c = lk.over(c, "#e08a7c", 0.6 * np.clip(N[:, 2], 0, 1))
    if "tongue" in L:
        g = L["tongue"] < np.minimum(L["tooth"], L["gum"])
        c = np.where(g[:, None], lk.over(np.zeros((len(P), 3), F) + lk.hexa("#cf6660"), "#8e3440", np.exp(-(P[:, 0] / 0.010) ** 2) * 0.6), c)
    t = L["tooth"] < np.minimum(L["gum"], L.get("tongue", L["gum"]))
    u = L["_u"]
    i = lk.mix(np.zeros((len(P), 3), F) + lk.hexa("#a57f3e"), lk.hexa("#f3e6bd"), s.step(0.02, 0.70, u))
    i = i * (0.86 + 0.14 * np.clip(N[:, 2] * 0.5 - N[:, 1], 0, 1))[:, None]
    return np.where(t[:, None], i, c)


# ---------------------------------------------------------------- ears (the left one)
EAR = (A(0.170, 0.050, 0.005), A(0.330, 0.045, 0.085), A(0.500, 0.105, 0.200), A(0.690, 0.185, 0.368))
EAR_UP = A(-0.45, 0.10, 0.88)


def ear(P):
    c = s.curve(EAR, 22)
    best, u = np.full(len(P), 9.0, F), np.zeros(len(P), F)
    X, Y, Z = np.zeros(len(P), F), np.zeros(len(P), F), np.zeros(len(P), F)
    for i in range(21):
        t, d = s.along(P, c[i], c[i + 1])
        k = d < best
        fr = s.frame(c[i + 1] - c[i], EAR_UP)
        q = P - c[i]
        X, Y, Z = np.where(k, q @ fr[0], X), np.where(k, q @ fr[1], Y), np.where(k, q @ fr[2], Z)
        u = np.where(k, (i + t) / 21, u)
        best = np.where(k, d, best)
    over = np.where(u > 0.999, X - s.norm(c[21] - c[20]), F(-1))
    wa = s.prof(u, (0, 0.10, 0.28, 0.45, 0.65, 0.85, 1.0), (0.045, 0.076, 0.112, 0.114, 0.086, 0.046, 0.008))    # above the middle line
    wb = s.prof(u, (0, 0.10, 0.28, 0.45, 0.65, 0.85, 1.0), (0.050, 0.092, 0.120, 0.106, 0.073, 0.038, 0.008))    # and below it
    wb = wb - 0.024 * np.exp(-((u - 0.62) / 0.030) ** 2)                                      # the old bite
    v = np.where(Z > 0, Z / wa, Z / wb)
    w = np.where(Z > 0, wa, wb)
    front = Y                                                                                   # above 0 toward the front
    face = 1 if s.frame(c[10] - c[9], EAR_UP)[1][1] < 0 else -1
    front = Y * face
    n0 = 0.050 * (np.minimum(v * v, 1.3) - 0.25) * s.step(0, 0.25, u) * s.step(1.05, 0.7, u)                      # cupped: the edges come forward
    n0 = n0 + 0.013 * np.exp(-((v - 0.34 - 0.25 * (1 - u)) / 0.13) ** 2) * s.step(0.05, 0.2, u) * s.step(0.85, 0.6, u)       # the inner fold
    thick = 0.0140 - 0.0075 * s.step(0.35, 1.0, u) + 0.0065 * s.step(0.74, 0.93, np.abs(v)) * s.step(1.0, 0.7, u) + 0.030 * s.step(0.20, 0.0, u)
    d = np.abs(front - n0) - thick
    d = s.smax(d * 0.85, (np.abs(v) - 1) * w * 0.8, 0.012)
    d = np.maximum(d, over)
    return dict(skin=d, _u=u, _v=v, _in=front - n0)


def paint_ear(P, N, L, f):
    ao, bd = s.occlusion(f, P, N, 0.08), s.bend(f, P, 0.012)
    u, v = L["_u"], L["_v"]
    c = lk.body(lk.SKIN["goblin"], P, N, ao, bd, 7, 0.10, up=0.08)
    ins = s.step(-0.002, 0.004, L["_in"]) * s.step(0.88, 0.74, np.abs(v)) * s.step(0.02, 0.14, u)
    pink = lk.mix(np.zeros((len(P), 3), F) + lk.hexa("#bd7a62"), lk.hexa("#74402f"), np.clip(1.3 * (1 - ao) + 0.65 * s.step(0.35, 0.0, u) + 0.35 * np.exp(-((v - 0.12) / 0.16) ** 2), 0, 1))
    for k, (a0, sl) in enumerate(((0.10, 0.55), (-0.02, -0.55), (0.22, 1.1), (0.30, -0.95), (0.45, 0.7))):       # veins
        t = np.clip((u - a0) / 0.45, 0, 1)
        pink = lk.glaze(pink, "#a0604c", 0.45 * np.exp(-((v - 0.05 - sl * t ** 0.8) / 0.030) ** 2) * (u > a0) * s.step(0.46, 0.2, u - a0))
    c = lk.mix(c, pink, ins)
    c = lk.over(c, lk.SKIN["goblin"][0], 0.35 * s.step(0.72, 1.0, u))
    c = lk.over(c, "#d6e07c", 0.5 * s.step(0.86, 0.97, np.abs(v)) * s.step(0.05, 0.2, u) * ao)
    return c


def ring(P):
    """The brass ring in the left ear's lower edge."""
    c = s.curve(EAR, 22)
    i = 9
    fr = s.frame(c[i + 1] - c[i], EAR_UP)
    at = c[i] - fr[2] * 0.112
    return dict(brass=s.torus(P, at - A(0, 0, 0.022), 0.034, 0.0075, s.frame(fr[0], (0.2, 1, 0.0)) @ np.eye(3, dtype=F) if False else np.stack([A(0, 0, 1), s.unit(np.cross(fr[0], A(0, 0, 1))), fr[0]])))


HEADS = dict(skull=(skull, paint_skull, (-0.33, -0.50, -0.46), (0.33, 0.36, 0.33), 0.0038), lid_up=(lid_up, paint_lid, (0.0, -0.30, -0.10), (0.22, -0.08, 0.13), 0.0030),
             lid_low=(lid_low, lambda *a: paint_lid(*a, upper=False), (0.0, -0.30, -0.10), (0.22, -0.08, 0.13), 0.0030), eye=(ball, paint_eye, (0.03, -0.28, -0.07), (0.19, -0.11, 0.10), 0.0040),
             teeth_up=(teeth_up, paint_teeth, (-0.17, -0.36, -0.28), (0.17, -0.05, -0.05), 0.0026),
             teeth_low=(teeth_low, paint_teeth, (-0.17, -0.36, -0.30), (0.17, -0.05, -0.04), 0.0026), ear=(ear, paint_ear, (0.10, -0.08, -0.20), (0.80, 0.32, 0.50), 0.0042))
MIRRORED = ("lid_up", "lid_low", "eye", "ear", "hand", "arm", "foot", "wrap", "bracer")


# ---------------------------------------------------------------- the hood (head's own space)
def _hood_out(P):
    """Today's hood: a round heavy cap, a thick brim pulled down over the brow, cheeks closed in, a stub of a peak."""
    X = s.mirror(P)
    d = s.ell(X, (0, 0.055, 0.078), (0.288, 0.292, 0.262))
    d = s.smin(d, s.ell(X, (0, 0.035, -0.190), (0.262, 0.240, 0.205)), 0.10)
    d = s.smin(d, s.ell(X, (0.150, -0.130, -0.110), (0.108, 0.156, 0.190)), 0.08)                                 # the cowl comes forward beside the face
    d = s.smin(d, s.ell(X, (0, -0.180, 0.150), (0.262, 0.206, 0.076), s.rot((1, 0, 0), -8)), 0.085)                # the brim
    k, _ = s.tube(P, [(0, 0.060, 0.300), (0.004, 0.090, 0.372), (0.012, 0.130, 0.408)], [0.070, 0.044, 0.016], 20)
    d = s.smin(d, k, 0.055)
    a = np.arctan2(P[:, 0], -(P[:, 1] + 0.02))
    low, side = s.step(0.02, -0.16, P[:, 2]), s.step(0.08, 0.22, X[:, 0])
    n = s.noise(P, 5.0, 2)
    d = d - 0.0150 * np.sin(24 * (P[:, 2] + 0.35 * P[:, 1]) + 4.0 * n) * side * (1 - low) * s.step(-0.22, -0.06, P[:, 1])     # heavy folds back from the brim
    d = d - 0.0160 * np.sin(30 * P[:, 2] + 2.4 * np.cos(a) + 3.5 * n) * low * s.step(-0.20, -0.02, P[:, 1])                    # and rolls of it at the neck
    d = d - 0.0060 * np.sin(a * 8 + 2.5 * s.noise(P, 6)) * low
    seam = np.exp(-(P[:, 0] / 0.0060) ** 2) * (P[:, 2] > -0.05) * (P[:, 1] > -0.20)
    return d + 0.0040 * seam, seam


def _mouth_of_hood(P):
    """Below 0 inside the opening round the face, seen from the front: low under the brim, narrow at the cheeks."""
    x, z = np.abs(P[:, 0]), P[:, 2] + 0.080
    b = np.where(z > 0, 0.178, 0.262)
    n = np.where(z > 0, 3.0, 2.2)
    return (((x / 0.186) ** n + (np.abs(z) / b) ** n + 1e-9) ** (1 / n) - 1) * 0.186


def hood(P):
    o, seam = _hood_out(P)
    e = _mouth_of_hood(P)
    e = np.where(P[:, 1] > 0.0, np.maximum(e, P[:, 1]), e)
    shell = s.smax(o, -(o + 0.026), 0.006)
    shell = s.smax(shell, -e, 0.012)
    roll = 0.0020 * np.sin(np.arctan2(P[:, 0], P[:, 2] + 0.08) * 11 + 3 * s.noise(P, 7))
    hem = np.hypot(o + 0.010, e - 0.004) - 0.0165 - roll
    hem = np.where(P[:, 1] < 0.02, hem, F(1))
    foot = -0.375 - P[:, 2]
    return dict(hood=s.smax(shell, foot, 0.01), trim=np.maximum(hem, foot), _seam=seam, _in=o + 0.013, _e=e)


HOODED = lambda P: np.minimum(s.least(hood(P)), s.least(skull(P))).astype(F)          # noqa: E731


def cloth(P, N, ao, bd, mat, f=9.0, weave=0.0, seed=0, wander=0.13, scale=1.0):
    """Woven stuff: soft values, pale worn edges, a faint weave."""
    c = lk.body(lk.CLOTH[mat], P, N, ao, bd * 1.2, f, wander, up=0.15, seed=seed)
    if weave:
        k = np.sin(P[:, 0] * weave + P[:, 1] * weave * 0.7) * np.sin(P[:, 2] * weave + P[:, 1] * weave * 0.5)
        c = c * (1 + 0.030 * k)[:, None]
    c = lk.over(c, lk.CLOTH[mat][2], 0.45 * np.clip(bd * 5 - 0.35, 0, 1) * s.noise(P, 30 / scale, seed + 1))              # worn where it bends
    return c


def dashes(t, n):
    return s.step(0.25, 0.45, np.abs(np.mod(t * n, 1.0) - 0.5) * 2 * 0.9)


HOOD = "hood"


def paint_hood(P, N, L, f):
    ao, bd = s.occlusion(f, P, N, 0.13), s.bend(f, P, 0.014)
    c = cloth(P, N, ao, bd, HOOD, 7, 480, 0, 0.18)
    c = lk.over(c, lk.CLOTH[HOOD][0], 0.30 * s.step(-0.10, -0.36, P[:, 2]))
    c = lk.over(c, lk.CLOTH[HOOD][0], 0.35 * s.step(0.55, 0.75, s.noise(P, 9, 12)))                          # old stains
    X = s.mirror(P)
    c = lk.glaze(c, "#3a2a20", 0.65 * np.exp(-(np.maximum(s.least(ear(X)), 0) / 0.022) ** 2) * (X[:, 0] > 0.17))        # dark where the ear comes through
    ins = s.step(0.004, -0.004, L["_in"])
    c = lk.mix(c, lk.body(lk.CLOTH["lining"], P, N, ao, bd, 9, 0.1), ins)
    c = lk.glaze(c, "#5a4334", 0.8 * L["_seam"] * (1 - ins))
    st = np.exp(-(((np.abs(P[:, 0]) - 0.0125) / 0.0028) ** 2)) * dashes(P[:, 1] + P[:, 2], 24) * (P[:, 2] > 0.0) * (P[:, 1] > -0.20) * (1 - ins)
    c = lk.over(c, "#a08560", 0.60 * st)
    h = L["trim"] < L["hood"]
    tr = cloth(P, N, ao, bd, "trim", 16, 0, 3)
    a = np.arctan2(P[:, 0], P[:, 2] + 0.08)
    tr = lk.glaze(tr, "#5a4030", 0.7 * np.exp(-((L["_e"] + 0.002) / 0.0030) ** 2) * dashes(a, 9.0))
    return np.where(h[:, None], tr, c)


# ---------------------------------------------------------------- the body and what he wears (the rig's own units)
WRIST, HAND = A(0.876, -0.059, 1.362), 0.186


def _round(P, c, k=(1, 1)):
    """The angle round the trunk, 0 at the front, and the distance from its middle."""
    x, y = P[:, 0] - c[0], P[:, 1] - c[1]
    return np.arctan2(x, -y), np.hypot(x / k[0], y / k[1])


def _trunk(P):
    X = s.mirror(P)
    d = s.ell(X, (0, -0.050, 0.955), (0.262, 0.232, 0.225))
    d = s.smin(d, s.ell(X, (0, -0.040, 1.225), (0.222, 0.165, 0.200)), 0.10)
    d = s.smin(d, s.ell(X, (0, 0.0, 0.720), (0.235, 0.185, 0.140)), 0.08)
    d = s.smin(d, s.cone(X, (0, -0.055, 1.38), (0, -0.075, 1.52), 0.115, 0.105), 0.06)
    return s.smin(d, s.ell(X, (0.225, -0.055, 1.355), (0.105, 0.098, 0.098)), 0.06)


def _arm(X):
    d = s.chain(X, [(0.200, -0.057, 1.363), (0.360, -0.050, 1.363), (0.507, -0.045, 1.363)], [0.088, 0.074, 0.064], 0.03)
    d = s.smin(d, s.ell(X, (0.350, -0.052, 1.385), (0.110, 0.066, 0.064)), 0.04)                            # biceps
    f_, _ = s.tube(X, [(0.507, -0.045, 1.363), (0.590, -0.052, 1.363), (0.720, -0.058, 1.362), (0.860, -0.059, 1.362)], [0.064, 0.078, 0.058, 0.040], 14)
    d = s.smin(d, f_, 0.03)
    d = s.smin(d, s.ell(X, (0.505, 0.012, 1.358), (0.034, 0.030, 0.030)), 0.03)
    return np.maximum(d, X[:, 0] - 0.775)                          # elbow


TOES = ((-0.062, 0.0370, 0.100), (0.004, 0.0360, 0.114), (0.066, 0.0325, 0.094))


def _foot(X):
    d = s.cone(X, (0.171, -0.004, 0.40), (0.171, 0.016, 0.110), 0.074, 0.054)
    d = s.smin(d, s.ell(X, (0.171, 0.045, 0.290), (0.056, 0.050, 0.090)), 0.04)                             # calf
    d = s.smin(d, s.ell(X, (0.171, 0.042, 0.052), (0.057, 0.062, 0.053)), 0.05)                              # heel
    d = s.smin(d, s.ell(X, (0.171, -0.060, 0.070), (0.066, 0.125, 0.052), s.rot((1, 0, 0), 14)), 0.05)       # instep
    d = s.smin(d, s.ell(X, (0.181, -0.150, 0.042), (0.098, 0.062, 0.038)), 0.05)                             # ball
    for sx in (-0.052, 0.052):
        d = s.smin(d, s.ell(X, (0.171 + sx, 0.018, 0.118), (0.020, 0.024, 0.024)), 0.02)                     # ankle bones
    claw, crease = None, np.zeros(len(X), F)
    for x, r, l in TOES:
        a = A(0.176 + x * 0.92, -0.168 + 0.10 * abs(x + 0.02), 0.038)
        u = s.unit(A(x * 0.55, -1, 0))
        m, e = a + u * l * 0.52 + A(0, 0, 0.012), a + u * l + A(0, 0, -0.010)
        t, _ = s.tube(X, [a - u * 0.03, a, m, e], [r * 0.95, r, r * 1.02, r * 0.86], 12)
        c0 = e + A(0, 0, r * 0.42) - u * r * 0.2
        k, _ = s.tube(X, [c0, c0 + u * r * 1.0 + A(0, 0, r * 0.15), c0 + u * r * 1.9 - A(0, 0, r * 0.55)], [r * 0.56, r * 0.50, r * 0.06], 8)
        t = s.smax(t, -(k - 0.0022), 0.005)
        crease = np.maximum(crease, np.exp(-(((X - m) @ u) / 0.006) ** 2) * (X[:, 2] > m[2]) * (np.abs(X[:, 0] - m[0]) < r))
        d = s.smin(d, t, 0.020)
        claw = k if claw is None else np.minimum(claw, k)
    d = np.maximum(d, 0.003 - X[:, 2])
    return d, claw, crease


def body(P):
    X = s.mirror(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    L = {}
    tr = _trunk(P)
    arm = _arm(X)
    leg, claw, toe = _foot(X)
    skin = s.smin(tr, arm, 0.05)
    nav = s.ell(P, (0, -0.292, 0.905), (0.016, 0.030, 0.012))
    skin = s.smax(skin, -nav, 0.015)
    skin = np.minimum(skin, leg)
    skin = np.where((z < 0.78) & (z > 0.33), F(0.05) + np.maximum(skin, 0), skin)            # nothing under the breeches
    L["skin"] = skin
    L["claw"] = claw
    # ---- jerkin: a sleeveless coat of leather, open down the belly and laced
    a, _ = _round(P, (0, -0.03))
    o = s.smin(tr, s.ell(X, (0, 0.0, 0.70), (0.275, 0.215, 0.150)), 0.06) - 0.022
    o = o - 0.0055 * np.sin(a * 7 + 9 * z + 2 * s.noise(P, 5)) * s.step(0.92, 0.80, z) - 0.0040 * np.sin(z * 60 + a * 3 + 2 * s.noise(P, 6, 3)) * s.step(0.7, 1.5, np.abs(a)) * s.step(1.25, 1.05, z)
    gape = 0.036 + 0.052 * np.exp(-((z - 0.955) / 0.13) ** 2) + 0.05 * s.step(0.78, 0.64, z)
    front = y < 0
    open_ = np.where(front, gape - np.abs(x), F(-1))
    jk = s.smax(np.abs(o + 0.004) - 0.013, open_, 0.008)
    jk = s.smax(jk, np.maximum(0.655 + 0.012 * np.sin(a * 6) - z, z - 1.46), 0.010)
    hole = s.norm((X - A(0.330, -0.055, 1.335)) / A(1.5, 1, 1.05)) - 0.115
    jk = s.smax(jk, -hole, 0.012)
    L["jerkin"], L["_o"] = jk, o
    L["_edge"] = np.where(front, np.abs(x) - gape, F(1))
    lace = None
    for i in range(4):
        z0 = 0.885 + i * 0.062
        g = 0.036 + 0.052 * np.exp(-((z0 - 0.955) / 0.13) ** 2) + 0.024
        for q in (1, -1):
            yy = -0.302 + 0.55 * (z0 - 0.93) ** 2 * 3.0 + 0.10 * max(z0 - 0.98, 0)
            e, _ = s.tube(P, [(-g * q, yy + 0.012, z0 - 0.004), (0, yy - 0.012, z0 + 0.026), (g * q, yy + 0.014, z0 + 0.056)], 0.0068, 7)
            lace = e if lace is None else np.minimum(lace, e)
    L["lace"] = lace
    # ---- breeches: full, gathered under the knee
    b = s.ell(X, (0, 0.0, 0.690), (0.262, 0.200, 0.135))
    leg_, u = s.tube(X, [(0.120, 0.0, 0.680), (0.172, -0.012, 0.540), (0.184, -0.008, 0.405), (0.172, 0.004, 0.325), (0.171, 0.006, 0.292)], [0.158, 0.156, 0.146, 0.104, 0.092], 18)
    b = s.smin(b, leg_, 0.05)
    al = np.arctan2(X[:, 0] - 0.171, -(y - 0.0))
    b = b - 0.0075 * np.sin(al * 8 + 2.2 * s.noise(P, 6)) * s.step(0.47, 0.35, z) - 0.0055 * np.sin(44 * z + 2.4 * al + 3 * s.noise(P, 5, 1)) * s.step(0.36, 0.44, z) * s.step(0.68, 0.58, z)
    b = np.maximum(b, 0.292 - z)
    L["breeches"] = b
    # ---- cloth wound round the shins
    r = 0.080 + 0.010 * np.cos((z - 0.235) / 0.055 * 1.2) + 0.0065 * np.abs(np.sin((z + 0.012 * np.sin(al + 1)) * 105 + 0.5 * al))
    w = np.hypot(X[:, 0] - 0.171, y - 0.010) - r
    L["wrap"] = s.smax(w, np.abs(z - 0.232 - 0.008 * np.sin(al)) - 0.058, 0.012)
    # ---- belt and buckle
    ry = np.where(y < -0.035, 0.298, 0.272)
    e = (np.sqrt((x / 0.300) ** 2 + ((y + 0.035) / ry) ** 2 + 1e-9) - 1) * 0.29
    bz = z - 0.792 - 0.012 * np.cos(a)
    L["belt"] = s.smax(np.abs(e) - 0.017, np.abs(bz) - 0.044, 0.010) - 0.0015
    R = s.rot((1, 0, 0), 4)
    q = s.local(P, (0, -0.349, 0.806), R)
    fr = s.box(q, (0, 0, 0), (0.060, 0.013, 0.054), 0.008)
    fr = s.smax(fr, -s.box(q, (0, 0, 0), (0.035, 0.05, 0.030), 0.005), 0.006)
    fr = np.minimum(fr, s.cone(q, (-0.044, -0.012, 0), (0.046, -0.016, 0), 0.0085, 0.0070))
    L["brass"] = fr
    lp, _ = s.tube(P, [(-0.140, 0.185, 0.825), (-0.146, 0.285, 0.858), (-0.215, 0.315, 0.866), (-0.268, 0.245, 0.858), (-0.236, 0.115, 0.825)], 0.0135, 14)
    L["belt"] = np.minimum(L["belt"], lp)
    # ---- bracers
    ax = np.hypot(y + 0.058, z - 1.362)
    rr = np.interp(X[:, 0], (0.59, 0.70, 0.81), (0.092, 0.077, 0.059)).astype(F)
    al2 = np.arctan2(y + 0.058, z - 1.362)
    br = np.abs(ax - rr) - 0.0115
    br = s.smax(br, np.abs(X[:, 0] - 0.698) - 0.106, 0.010)
    for x0 in (0.602, 0.794):
        br = s.smin(br, np.hypot(ax - np.interp(x0, (0.59, 0.70, 0.81), (0.092, 0.077, 0.059)) - 0.004, X[:, 0] - x0) - 0.0135, 0.008)
    L["bracer"] = br
    for x0 in (0.652, 0.742):
        rb = float(np.interp(x0, (0.59, 0.70, 0.81), (0.092, 0.077, 0.059))) + 0.013
        st = s.box(np.stack([X[:, 0] - x0, ax - rb, np.zeros(len(P), F)], 1), (0, 0, 0), (0.0145, 0.0062, 1), 0.004)
        L["strap"] = st if "strap" not in L else np.minimum(L["strap"], st)
        q = X - A(x0, -0.058 - (rb + 0.008) * 0.80, 1.362 + (rb + 0.008) * 0.60)
        q = q @ s.frame((1, 0, 0), (0, -0.80, 0.60)).T
        bk = s.smax(s.box(q, (0, 0, 0), (0.022, 0.020, 0.0060), 0.003), -s.box(q, (0, 0, 0), (0.0125, 0.0105, 0.05), 0.002), 0.003)
        L["brass"] = np.minimum(L["brass"], bk)
    # ---- mantle: a cowl of cloth over the shoulders, cut in points
    am, _ = _round(P, (0, -0.030))
    m = s.ell(P, (0, -0.030, 1.300), (0.392, 0.282, 0.232))
    m = s.smin(m, s.ell(X, (0.26, -0.050, 1.360), (0.150, 0.150, 0.135)), 0.08)
    m = m - 0.0130 * np.sin(am * 6 + 4.0 * s.noise(P, 4, 7) + 14 * z) * s.step(1.46, 1.36, z)
    saw = np.abs(np.mod(am / np.pi * 7 + 0.5, 1.0) - 0.5) * 2
    hem = 1.150 + 0.020 * saw * s.noise(np.stack([am * 3, am * 0, am * 0], 1), 1.0, 8) + 0.030 * np.abs(np.sin(am)) + 0.036 * s.noise(np.stack([am * 2, am * 0, am * 0], 1), 1.0, 4)
    sh = s.smax(np.abs(m) - 0.0125, hem - z, 0.012)
    L["mantle"] = s.smax(sh, z - 1.50, 0.01)
    L["_hem"], L["_m"] = z - hem, m
    q = P - A(0, -0.050 , 1.478 )
    q[:, 2] = q[:, 2] - 0.26 * q[:, 1] + 0.012
    ro = np.hypot(q[:, 0] / 1.12, q[:, 1])
    rp = 0.012 * np.sin(am * 5 + 20 * q[:, 2] + 2 * s.noise(P, 6, 9))
    c1 = np.hypot(ro - 0.182, (q[:, 2] + 0.030) / 0.78) - 0.062 - rp
    c2 = np.hypot(ro - 0.160, (q[:, 2] - 0.034) / 0.80) - 0.052 - rp * 0.8
    L["cowl"] = s.smin(c1, c2, 0.020)
    L["_crease"] = np.maximum(toe, 0)
    L["_nav"] = nav
    return L


def paint_body(P, N, L, f):
    ao, bd = s.occlusion(WORLD, P, N, 0.15), s.bend(f, P, 0.014)
    names = [k for k in L if k[0] != "_"]
    who = np.stack([L[k] for k in names], 1).argmin(1)
    c = np.zeros((len(P), 3), F)
    a, _ = _round(P, (0, -0.03))
    for i, k in enumerate(names):
        m = who == i
        if not m.any():
            continue
        p, n, o, b = P[m], N[m], ao[m], bd[m]
        x, z = np.abs(p[:, 0]), p[:, 2]
        if k == "skin":
            q = lk.body(lk.SKIN["goblin"], p, n, o, b, 6.0, 0.12, up=0.12)
            belly = np.exp(-(s.norm((p - A(0, -0.28, 0.98)) / A(0.12, 0.12, 0.20))) ** 2)
            q = lk.over(q, "#d6dc92", 0.60 * belly)
            q = lk.over(q, "#cf8a4c", 0.40 * np.exp(-(s.norm((np.abs(p) - A(0.505, 0.02, 1.36)) / 0.05)) ** 2))
            q = lk.over(q, "#cf8a4c", 0.40 * np.exp(-(s.norm((np.abs(p) - A(0.180, 0.24, 0.035)) / A(0.12, 0.06, 0.03))) ** 2))
            q = lk.glaze(q, "#5d5a2c", 0.6 * L["_crease"][m])
            q = lk.glaze(q, "#5d5a2c", 0.8 * s.step(0.006, -0.006, L["_nav"][m]))
            q = lk.glaze(q, "#8fa858", 0.45 * s.spots(p, 11, 0.26, 3) * (n[:, 2] > -0.2))
        elif k == "claw":
            q = lk.mix(np.zeros((len(p), 3), F) + lk.hexa("#5c4a40"), lk.hexa("#241a17"), s.step(-0.22, -0.30, p[:, 1]))
            q = lk.over(q, "#a89484", 0.6 * np.clip(n[:, 2], 0, 1) ** 2)
        elif k == "jerkin":
            q = lk.body(lk.CLOTH["jerkin"], p, n, o, b * 1.5, 10, 0.16, up=0.14, seed=2)
            q = lk.over(q, lk.CLOTH["jerkin"][2], 0.5 * np.clip(b * 6 - 0.4, 0, 1))
            scuff = s.step(0.66, 0.80, s.noise(p, (60, 60, 22), 6))
            q = lk.over(q, lk.CLOTH["jerkin"][2], 0.22 * scuff)
            e = L["_edge"][m]
            q = lk.over(q, "#c9955c", 0.75 * s.step(0.010, 0.004, e))
            q = lk.over(q, "#e6c48a", 0.9 * np.exp(-((e - 0.022) / 0.0042) ** 2) * dashes(z, 27))
            q = lk.over(q, "#e6c48a", 0.8 * np.exp(-((np.abs(a[m]) - 1.72) / 0.012) ** 2) * dashes(z, 27) * (z > 0.86))
            for i_ in range(5):
                z0 = 0.881 + i_ * 0.062
                g = 0.036 + 0.052 * np.exp(-((z0 - 0.955) / 0.13) ** 2) + 0.024
                h = np.hypot(x - g, z - z0) + (p[:, 1] > -0.1)
                q = lk.over(q, "#d9a441", s.step(0.0125, 0.0105, h))
                q = lk.over(q, "#2a1510", s.step(0.0065, 0.0050, h))
        elif k in ("breeches", "wrap"):
            q = cloth(p, n, o, b, k, 9, 460 if k == "breeches" else 300, 4)
            if k == "breeches":
                q = lk.over(q, lk.CLOTH[k][0], 0.35 * s.step(0.62, 0.74, z))
                r = np.stack([p[:, 0] - 0.190, p[:, 2] - 0.492], 1) @ np.array([[0.98, 0.17], [-0.17, 0.98]], F)
                d = np.maximum(np.abs(r[:, 0]) - 0.052, np.abs(r[:, 1]) - 0.047)
                fr = p[:, 1] < -0.03
                q = lk.mix(q, cloth(p, n, o, b, "patch", 14, 520, 5), s.step(0.002, -0.002, d) * fr)
                q = lk.glaze(q, "#5a4030", 0.8 * np.exp(-(d / 0.005) ** 2) * fr)
                q = lk.over(q, "#efd9a4", 0.95 * np.exp(-(d / 0.0085) ** 2) * fr * s.step(0.35, 0.7, np.cos((r[:, 0] + r[:, 1]) * 300)))
                seam = np.exp(-((a[m] * 0 + np.arctan2(p[:, 1], x - 0.171) - 0.1) / 0.03) ** 2) * (x > 0.17)
                q = lk.glaze(q, "#5a4a50", 0.6 * seam)
            else:
                q = lk.glaze(q, "#8a7350", 0.75 * s.step(0.30, 0.04, np.abs(np.sin((z + 0.012 * np.sin(np.arctan2(x - 0.171, -p[:, 1]) + 1)) * 105 + 0.5 * np.arctan2(x - 0.171, -p[:, 1])))))
        elif k in ("belt", "strap", "bracer"):
            q = lk.body(lk.CLOTH[k], p, n, o, b * 1.5, 12, 0.13, up=0.14, seed=7)
            q = lk.over(q, lk.CLOTH[k][2], 0.6 * np.clip(b * 6 - 0.4, 0, 1))
            if k == "belt":
                zz = np.abs(z - 0.792 - 0.012 * np.cos(a[m]))
                q = lk.over(q, "#d8b27a", 0.75 * np.exp(-((zz - 0.032) / 0.0035) ** 2) * dashes(a[m], 9))
                for h in (0.42, 0.56, 0.70):
                    q = lk.over(q, "#160c08", s.step(0.009, 0.006, np.hypot((a[m] - h) * 0.3, z - 0.802)) * (p[:, 1] < 0))
            if k == "bracer":
                xx = np.abs(x - 0.698)
                q = lk.over(q, "#c9a06a", 0.7 * np.exp(-((xx - 0.082) / 0.0034) ** 2) * dashes(np.arctan2(p[:, 1] + 0.058, z - 1.362), 4.2))
                q = lk.over(q, lk.CLOTH[k][2], 0.25 * s.step(0.62, 0.8, s.noise(p, (25, 70, 70), 6)))
        elif k in ("mantle", "cowl"):
            q = cloth(p, n, o, b, HOOD, 8, 420, 6)
            if k == "mantle":
                h = L["_hem"][m]
                q = lk.over(q, lk.CLOTH[HOOD][0], 0.30 * s.step(1.40, 1.30, z) * s.step(1.2, 1.3, z))
                q = lk.over(q, lk.CLOTH[HOOD][2], 0.35 * s.step(0.012, 0.004, h))
                q = lk.over(q, "#a08560", 0.45 * np.exp(-((h - 0.026) / 0.0036) ** 2) * dashes(a[m], 9))
        elif k == "brass":
            q = metal(p, n, o, b, "brass")
        elif k == "lace":
            q = lk.body(lk.CLOTH["lace"], p, n, o, b, 20, 0.1, up=0.2)
        c[m] = q
    return c


def metal(P, N, ao, bd, mat):
    """Hard shine painted on: a dark band, a bright one, bright edges."""
    d, b, l = (lk.hexa(x) for x in lk.CLOTH[mat])
    h = N[:, 2] * 0.75 - N[:, 1] * 0.35 + 0.10 * (s.noise(P, 14) - 0.5)
    c = np.zeros((len(P), 3), F) + b
    c = lk.mix(c, d, 0.85 * s.step(0.15, -0.45, h))
    c = lk.mix(c, l, 0.90 * s.step(0.35, 0.72, h) * s.step(1.05, 0.80, h) + 0.0)
    c = lk.mix(c, d, 0.70 * (1 - ao))
    return lk.mix(c, l, 0.7 * np.clip(bd * 5 - 0.3, 0, 1))


# ---------------------------------------------------------------- what hangs: pouch, coil
def pouch(P):
    q = (P - A(0.246, -0.182, 0.700)) @ s.rot((0, 0, 1), 36).T
    k = 0.006 * np.sin(q[:, 0] * 70 + 2 * s.noise(P, 9))
    bag = s.box(q, (0, 0, 0), (0.078, 0.048, 0.072), 0.038) - k * s.step(0.03, -0.04, q[:, 2])
    flap = s.box(q, (0, -0.012, 0.030), (0.085, 0.054, 0.046), 0.030)
    flap = s.smax(np.abs(flap) - 0.006, -(q[:, 2] - 0.000 - 0.026 * (q[:, 0] / 0.085) ** 2 + 0.012), 0.006)
    flap = s.smax(flap, q[:, 1] - 0.045, 0.01)
    st = s.box(q, (0, -0.068, 0.012), (0.012, 0.0075, 0.042), 0.004)
    tog = s.cone(q, (-0.022, -0.080, -0.010), (0.022, -0.080, -0.010), 0.0095, 0.0095)
    return dict(pouch=bag, flap=flap, strap=st, bone=tog, _q=q[:, 2] - 0.026 * (q[:, 0] / 0.085) ** 2, _x=q[:, 0])


def paint_pouch(P, N, L, f):
    ao, bd = s.occlusion(f, P, N, 0.06), s.bend(f, P, 0.010)
    c = lk.body(lk.CLOTH["pouch"], P, N, ao, bd * 1.5, 14, 0.15, up=0.15)
    fl = lk.body(lk.CLOTH["flap"], P, N, ao, bd * 1.5, 14, 0.13, up=0.15)
    fl = lk.over(fl, "#efd2a0", 0.85 * np.exp(-((L["_q"] - 0.002) / 0.0032) ** 2) * dashes(L["_x"], 48))
    names = ["pouch", "flap", "strap", "bone"]
    w = np.stack([L[k] for k in names], 1).argmin(1)
    c = np.where((w == 1)[:, None], fl, c)
    c = np.where((w == 2)[:, None], lk.body(lk.CLOTH["belt"], P, N, ao, bd, 14, 0.1), c)
    return np.where((w == 3)[:, None], lk.body(("#a8895a", "#e6d3a4", "#fff6da"), P, N, ao, bd, 14, 0.1), c)


def coil(P):
    d, tw = None, np.zeros(len(P), F)
    q = P - A(-0.372, 0.020, 0.655)
    th = np.arctan2(q[:, 1], q[:, 2])
    for i, (x, R) in enumerate(((0.034, 0.100), (0.0, 0.107), (-0.034, 0.101))):
        ro = np.hypot(q[:, 1], q[:, 2]) - R
        xx = q[:, 0] - x - 0.006 * np.sin(th + i * 2)
        ph = np.arctan2(ro, xx)
        e = np.hypot(ro, xx) - 0.0205 - 0.0028 * np.cos(3 * (ph + th * 7))
        tw = np.where(e < (9 if d is None else d), np.cos(3 * (ph + th * 7)), tw)
        d = e if d is None else np.minimum(d, e)
    b = np.maximum(np.abs(q[:, 1] * 1.0) - 0.022, np.hypot(np.maximum(np.abs(q[:, 0]) - 0.030, 0), q[:, 2] - 0.105) - 0.032)
    return dict(rope=d, strap=b, _tw=tw)


def paint_coil(P, N, L, f):
    ao, bd = s.occlusion(f, P, N, 0.05), s.bend(f, P, 0.008)
    c = lk.body(lk.CLOTH["rope"], P, N, ao, bd, 20, 0.12, up=0.15)
    c = lk.glaze(c, "#8a6536", 0.75 * s.step(-0.2, -0.95, L["_tw"]))
    c = lk.over(c, "#f3dfae", 0.35 * s.step(0.4, 1.0, L["_tw"]))
    return np.where((L["strap"] < L["rope"])[:, None], lk.body(lk.CLOTH["belt"], P, N, ao, bd, 14, 0.1, up=0.15), c)


def ring(P):
    c = s.curve(EAR, 22)
    fr = s.frame(c[10] - c[9], EAR_UP)
    at = c[9] - fr[2] * 0.112 - A(0, 0, 0.024)
    return dict(brass=s.torus(P, at, 0.034, 0.0080, np.stack([A(0, 0, 1), s.unit(np.cross(A(0, 0, 1), fr[0])), fr[0]])))


def paint_ring(P, N, L, f):
    return metal(P, N, s.occlusion(f, P, N, 0.03), s.bend(f, P, 0.006), "brass")


HEADS["hood"] = (hood, paint_hood, (-0.36, -0.46, -0.44), (0.36, 0.42, 0.50), 0.0066)
HEADS["ring"] = (ring, paint_ring, (0.30, -0.10, -0.12), (0.50, 0.16, 0.12), 0.0035)


def part(*names, own=lambda P: True):
    """Some of the body's pieces as a form of their own (each garment is thinned and laid out by itself)."""
    def fn(P):
        L = body(P)
        return {k: (np.where(own(P), v, np.maximum(v, F(0.02))) if k[0] != "_" else v) for k, v in L.items() if k in names or k[0] == "_"}
    return fn


WORLD = s.solid(body)
trunk_only = lambda P: (np.abs(P[:, 0]) < 0.30) & (P[:, 2] > 0.60)             # noqa: E731
WORN = dict(
    belly=(part("skin", own=lambda P: (np.abs(P[:, 0]) < 0.21) & (P[:, 2] > 0.60)), paint_body, (-0.24, -0.33, 0.74), (0.24, 0.10, 1.56), 0.0080),
    arm=(part("skin", own=lambda P: P[:, 0] > 0.21), paint_body, (0.18, -0.17, 1.22), (0.80, 0.08, 1.50), 0.0070),
    foot=(part("skin", "claw", own=lambda P: P[:, 2] < 0.345), paint_body, (0.05, -0.34, -0.01), (0.30, 0.15, 0.37), 0.0050),
    jerkin=(part("jerkin"), paint_body, (-0.36, -0.36, 0.62), (0.36, 0.30, 1.49), 0.0070),
    lace=(part("lace"), paint_body, (-0.15, -0.37, 0.85), (0.15, -0.18, 1.17), 0.0045),
    breeches=(part("breeches"), paint_body, (-0.38, -0.24, 0.27), (0.38, 0.24, 0.85), 0.0085),
    wrap=(part("wrap"), paint_body, (0.05, -0.12, 0.16), (0.30, 0.14, 0.31), 0.0050),
    belt=(part("belt"), paint_body, (-0.34, -0.36, 0.72), (0.34, 0.36, 0.90), 0.0060),
    buckle=(part("brass", own=lambda P: np.abs(P[:, 0]) < 0.2), paint_body, (-0.08, -0.40, 0.73), (0.08, -0.31, 0.88), 0.0035),
    bracer=(part("bracer", "strap", "brass", own=lambda P: P[:, 0] > 0.4), paint_body, (0.57, -0.19, 1.23), (0.83, 0.08, 1.50), 0.0045),
    mantle=(part("mantle", "cowl"), paint_body, (-0.46, -0.36, 1.12), (0.46, 0.30, 1.62), 0.0070), pouch=(pouch, paint_pouch, (0.10, -0.32, 0.58), (0.38, -0.05, 0.82), 0.0045),
            coil=(coil, paint_coil, (-0.45, -0.13, 0.50), (-0.29, 0.17, 0.81), 0.0045))


# ---------------------------------------------------------------- for the light model (light_v3.py, bake_v3.py)
SLOT, NAME = "goblin__lp", "goblin"
#           triangles, how fine its texture is
LIGHT = dict(skull=(3800, 2.1), lid_up=(130, 2.2), lid_low=(110, 2.2), eye=(200, 3.2), teeth_up=(280, 1.2), teeth_low=(440, 1.2), ear=(520, 1.15), hood=(2150, 1.05), ring=(120, 0.8),
             belly=(300, 1.1), arm=(180, 0.9), foot=(620, 1.0), jerkin=(900, 1.0), lace=(240, 0.7), breeches=(900, 0.9), wrap=(130, 0.8), belt=(320, 0.9), buckle=(130, 1.0), bracer=(330, 1.0), mantle=(850, 0.95),
             pouch=(310, 1.2), coil=(460, 0.9), hand=(2000, 2.1))
OPEN = ("skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "hand", "ear")        # never thinned out for being out of sight
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, ring=0.35)


def unseen(k, P):
    """What the hood and the mantle always cover."""
    if k == "skull":
        return ((_hood_out(P)[0] < -0.030) & (_mouth_of_hood(P) > 0.030) & (P[:, 2] > -0.34)) | (P[:, 2] < -0.40)
    if k == "eye":
        return EYE.look(P)[0] > 95
    if k == "hood":
        return (_hood_out(P)[0] < -0.012) & (_mouth_of_hood(P) > 0.10)
    if k in ("belly", "jerkin", "mantle", "breeches"):
        L = body(P)
        if k == "belly":
            return (L["_edge"] > 0.035) | (P[:, 1] > 0.0) & (P[:, 2] < 1.44)
        if k == "jerkin":
            return (L["_o"] < -0.007) & (L["_edge"] > 0.03) & (P[:, 2] > 0.70) | (P[:, 2] > 1.36)
        if k == "mantle":
            return (L["_m"] < -0.003) & (L["_hem"] > 0.035) & (P[:, 2] < 1.40)
        return P[:, 2] > 0.80
    return np.zeros(len(P), bool)


def jaw(P):
    x = np.abs(P[:, 0]) / MOUTH.w
    o = MOUTH.off(P)
    sharp, soft = s.step(0.0015, -0.0015, o), s.step(0.020, -0.060, o)
    low = sharp + (soft - sharp) * s.step(0.97, 1.35, x)
    return low * s.step(0.03, -0.11, P[:, 1]) * s.step(-0.42, -0.32, P[:, 2])


def weights(k, P, near):
    """Bones of a piece's points: a dict of name to weight. near(P, rig units) is the shipped skin's own."""
    one = np.ones(len(P), F)
    if k == "skull":
        j = jaw(P)
        n = 0.7 * s.step(-0.24, -0.40, P[:, 2]) * s.step(-0.20, -0.02, P[:, 1])
        X = np.abs(P[:, 0])
        b = 0.85 * s.step(0.034, 0.060, P[:, 2]) * s.step(0.150, 0.110, P[:, 2]) * s.step(-0.16, -0.21, P[:, 1]) * s.step(0.010, 0.050, X) * s.step(0.215, 0.170, X)      # the brow is flesh: it moves with its bone
        left = P[:, 0] > 0
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n) * (1 - b), "chest": n, "brow.l": b * left, "brow.r": b * ~left}
    if k == "teeth_low":
        return {"jaw": one}
    if k in ("teeth_up",):
        return {"head": one}
    if k == "lid_up":
        return {"lid.l": one}
    if k in ("eye", "lid_low"):
        return {k + ".l": one}
    if k in ("ear", "ring"):
        t = np.maximum(0, (np.abs(P[:, 0]) - 0.205) / 0.50) if k == "ear" else one * 0.22
        a, c = s.step(0, 0.16, t), s.step(0.40, 0.60, t)
        return {"head": 1 - a, "ear.l.1": a * (1 - c), "ear.l.2": a * c}
    if k == "hood":
        b = s.step(-0.10, -0.20, P[:, 1]) * s.step(0.06, 0.14, P[:, 2])
        n = 0.75 * s.step(-0.22, -0.40, P[:, 2])
        return {"hood_brim": b, "head": (1 - b) * (1 - n), "chest": (1 - b) * n}
    if k == "mantle":                                          # it lies on the chest and only gives a little to the arms
        a = 0.50 * s.step(0.20, 0.38, np.abs(P[:, 0])) * s.step(1.50, 1.40, P[:, 2])
        return {"chest": 1 - a, "upperarm.l": a * (P[:, 0] > 0), "upperarm.r": a * (P[:, 0] <= 0)}
    if k == "pouch":
        return {"pouch.1": one}
    if k == "coil":
        return {"rope": one}
    return near(P)


def new_bones():
    """name: (parent, head, tail, up), in the rig's own units; the left side, mirrored by light_v3."""
    H = lambda p: tuple(A(*p) * HEAD + HEAD_AT)                                                # noqa: E731
    e = EYE.c
    out = {"jaw": ("head", H((0, 0.010, -0.110)), H((0, -0.20, -0.24)), (0, 0, 1)),
           "eye.l": ("head", H(e), H(e + A(0, -0.10, 0)), (0, 0, 1)), "lid_low.l": ("head", H(e), H(e + A(0, -0.12, -0.02)), (0, 0, 1)),
           "brow.l": ("head", H((0.060, -0.255, 0.066)), H((0.180, -0.175, 0.096)), (0, 0, 1))}
    for n, (J, U) in hv.bones(lk.HANDS[NAME]).items():
        for k in range(3):
            out[f"{n}.{k + 1}.l"] = ("hand.l" if k == 0 else f"{n}.{k}.l", tuple(J[k] * HAND + WRIST), tuple(J[k + 1] * HAND + WRIST), tuple(U[k]))
    return out
