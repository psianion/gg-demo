"""Heads and ordinary clothes for the rest of the figures: the bard, the monk, the warlock and the four players.

A person is a dictionary of measures. There is no head they share: skull, face, jaw, chin, cheeks, nose, lips, eyes and
ears are all each one's own (bard_v3, monk_v3, warlock_v3, players_v3). This file only knows how such measures become
forms and paint, in the same way the fighter and the GM were made.
"""
import importlib
from types import SimpleNamespace

import numpy as np

import face_v3 as fc
import fighter_v3 as fi
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F


def find(who):
    """The module (or the player) that describes a figure."""
    if who in ("p1", "p2", "p3", "p4"):
        return importlib.import_module("players_v3").person(who)
    return importlib.import_module(who + "_v3")


BASE = dict(
    skull=((0, 0.035, 0.085), (0.168, 0.202, 0.180)), face=((0, -0.052, -0.020), (0.140, 0.145, 0.156)), jaw=((0, -0.045, -0.130), (0.124, 0.122, 0.080)),
    angle=(0.122, 0.010, -0.116), side=(0.122, 0.022, -0.050), chin=((0, -0.150, -0.188), (0.046, 0.043, 0.038)), line=0.024,                      # the jaw's corner, where it starts under the ear, how strong its edge is
    cheek=((0.090, -0.128, -0.042), (0.048, 0.047, 0.036)), cheek_k=0.045, muzzle=((0, -0.146, -0.110), (0.070, 0.054, 0.050)), forehead=None,
    neck=(0.086, 0.100), ridge=(0.0, 0.014), hollow=0.0,
    nose=dict(pts=((0, -0.160, 0.056), (0, -0.184, 0.018), (0, -0.212, -0.024), (0, -0.226, -0.056)), r=(0.0140, 0.0165, 0.0210, 0.0250), wing=((0.0265, -0.199, -0.061), (0.0175, 0.0250, 0.0170)), hole=((0.0155, -0.216, -0.0815), (0.0068, 0.0120, 0.0062))),
    eye=((0.069, -0.141, 0.022), 0.0405), lids=(26, 22), tall=0.84, tilt=2.0, mound=1.22,
    mouth=dict(wide=0.070, z=-0.121, smile=0.024, gap=0.0036, deep=0.10, tall=0.028, power=2.1), lips=(0.0100, 0.0128, 0.0085), fold=(((0.034, -0.064), (0.060, -0.074), (0.086, -0.088)), 0.0018),
    ear=dict(line=((0.128, 0.010, -0.066), (0.142, 0.020, -0.028), (0.150, 0.030, 0.012), (0.152, 0.036, 0.052)), up=(0.46, 0.88, 0.10), wa=(0.028, 0.042, 0.057, 0.060, 0.038), wb=(0.016, 0.022, 0.024, 0.024, 0.016), cup=0.008, fold=0.0070, thick=0.0085, rim=0.0060, root=0.008),
    brow=((7, 0.089, 0.0070), (17, 0.093, 0.0092), (31, 0.091, 0.0080), (46, 0.071, 0.0030)), brow_thick=0.0042, brow_tone=("#3a2217", "#75503a"),
    iris=("#fdf6ea", "#5d8f62", "#24402c", "#a6cf8e", 33, 15), lash=("#3a2018", 5.0), rim="#a35a48", lipcol=("#b0604e", "#e39a80"), blush=0.42, freckles=None, lined=1.0, stubble=0.0,
)


def head(who, **kw):
    """All the pieces of a head from its measures."""
    M = dict(BASE, **kw)
    N, E0 = M["nose"], M["eye"]
    EYE = fc.Eye(E0[0], E0[1], up=M["lids"][0], low=M["lids"][1], wide=1.02, tall=M["tall"], tilt=M["tilt"], turn=26, back=0.50)

    def form(P):
        d = s.ell(P, *M["skull"])
        d = s.smin(d, s.ell(P, *M["face"]), 0.07)
        d = s.smin(d, s.ell(P, *M["jaw"]), 0.065)
        if M["forehead"]:
            d = s.smin(d, s.ell(P, *M["forehead"]), 0.06)
        c, r = M["chin"]
        a, b = A(*M["side"]), A(*M["angle"])
        k = M["line"]
        front = A(0, c[1] - 0.006, c[2] - 0.002)
        j, _ = s.tube(P, [a, b, b + (front - b) * A(0.30, 0.52, 0.62), b + (front - b) * A(0.66, 0.90, 0.92), front], [k * 0.85, k, k, k * 1.12, k * 1.25], 20)
        d = s.smin(d, j, 0.036)
        d = s.smin(d, s.ell(P, c, r), 0.045)
        d = s.smin(d, s.ell(P, M["cheek"][0], M["cheek"][1], s.rot((0, 1, 0), 22)), M["cheek_k"])
        d = s.smin(d, s.ell(P, *M["muzzle"]), 0.045)
        d = s.smin(d, s.cone(P, (0, 0.042, -0.11), (0, 0.026, -0.46), *M["neck"]), 0.055)
        y, r = M["ridge"]
        x = E0[0][0]
        b_, _ = s.tube(P, [(0, -0.166 + y, 0.062), (x * 0.70, -0.174 + y, 0.072), (x * 1.36, -0.146 + y, 0.072), (x * 1.88, -0.078, 0.052)], [r, r * 1.2, r * 1.1, r * 0.7], 14)
        d = s.smin(d, b_, 0.050)
        if M["hollow"]:
            d = s.smax(d, -s.ell(P, (0.140, -0.160, -0.100), (0.030, 0.060, 0.034)), 0.050)
        return s.smax(d, -s.ell(P, (E0[0][0] + 0.098, -0.110, 0.018), (0.040, 0.058, 0.034)), 0.045)

    def nose(P):
        n, _ = s.tube(P, N["pts"], N["r"], 20)
        e = A(*N["pts"][-1])
        n = s.smin(n, s.ell(P, e + A(0, 0.032, 0.002), (N["r"][-1] * 0.98, 0.044, N["r"][-1] * 0.80)), 0.018)
        return s.smin(n, s.ell(P, *N["wing"]), 0.013)

    MO = fc.Mouth(form, **dict(M["mouth"], gap=max(0.0040, M["mouth"]["gap"])))

    def skin(P):
        return EYE.mound(form(P), P, 0.026, M["mound"], 0.98)

    def skull(P0):
        P = s.mirror(P0)
        d = s.smin(skin(P), nose(P), 0.022)
        n = s.ell(P, N["hole"][0], N["hole"][1], s.rot((0, 0, 1), 18))
        d = s.smax(d, -n, 0.006)
        fold = fc.stroke(P, M["fold"][0], 0.0075) * s.step(-0.09, -0.13, P[:, 1])
        d = d + M["fold"][1] * fold
        z0, zn = MO.z, N["pts"][-1][2] - 0.022
        phil = np.exp(-(P[:, 0] / 0.006) ** 2) * s.step(z0 + 0.012, z0 + 0.020, P[:, 2]) * s.step(zn + 0.004, zn - 0.006, P[:, 2]) * (P[:, 1] < -0.1)
        d = d + 0.0032 * phil
        up, low, lift = M["lips"]
        d, a, b = MO.lips(d, P, up, low, 0.014, lift, 0.0015)
        under = fc.stroke(P, ((0.0, z0 - 0.034), (0.026, z0 - 0.031)), 0.009) * (P[:, 1] < -0.1)
        d = d + 0.0042 * under
        d, room = MO.cut(d, P)
        d = EYE.hole(d, P, 0.007)
        return dict(skin=d, _room=room, _up=a, _low=b, _fold=np.maximum(fold, 0.6 * under), _nostril=n)

    hair, beard = M.get("hair"), M.get("beard")
    tone = M.get("tone")

    def paint_skull(P0, Nn, L, f):
        P = s.mirror(P0)
        ao, bd = s.occlusion(f, P0, Nn, 0.10), s.bend(f, P0, 0.011)
        sk = lk.SKIN[who]
        c = lk.body(sk, P0, Nn, ao, bd, 9.0, 0.08, up=0.10)
        c = lk.over(c, sk[2], 0.35 * np.exp(-(s.norm((P - A(0, -0.17, 0.115)) / A(0.12, 0.08, 0.035))) ** 2))
        t = A(*N["pts"][-1])
        c = lk.over(c, lk.WARM[who], 0.42 * np.exp(-(s.norm(P - t - A(0, -0.012, 0)) / 0.034) ** 2))
        m = A(*N["pts"][2])
        c = lk.over(c, sk[2], 0.55 * np.exp(-(s.norm((P - m - A(0, -0.018, 0.012)) / A(0.0075, 0.06, 0.030))) ** 2))
        q = A(*M["cheek"][0]) + A(0.006, -0.032, 0.002)
        c = lk.over(c, lk.WARM[who], M["blush"] * np.exp(-(s.norm((P - q) / A(0.040, 0.06, 0.028))) ** 2))
        c = lk.over(c, sk[0], 0.26 * np.exp(-(s.norm((P - EYE.c) / A(1.25, 2.2, 1.15) / EYE.r)) ** 3) * (P[:, 1] < -0.08))
        if M.get("shadow"):                                                                # colour on the lids and round them
            c = lk.over(c, M["shadow"], 0.45 * np.exp(-(s.norm((P - EYE.c - A(0.012, 0, 0.022)) / A(1.45, 2.2, 0.80) / EYE.r)) ** 4) * (P[:, 1] < -0.08))
        lip = s.step(0.005, 0.0, np.minimum(L["_up"], L["_low"])) * (P[:, 1] < -0.09) * s.step(1.02, 0.88, P[:, 0] / MO.w)
        c = lk.over(c, M["lipcol"][0], 0.80 * lip)
        c = lk.over(c, M["lipcol"][1], 0.55 * lip * (L["_low"] < L["_up"]) * s.step(0.2, 0.8, Nn[:, 2] - Nn[:, 1] - 0.4))
        c = lk.glaze(c, sk[0], 0.28 * M["lined"] * L["_fold"])
        if M["freckles"]:
            fr = s.spots(P0, 78, 0.30, 4) * np.exp(-(s.norm((P - A(0.055, -0.19, M["freckles"][1])) / A(0.080, 0.10, 0.030))) ** 2)
            c = lk.glaze(c, M["freckles"][0], 0.75 * fr)
        if M["stubble"]:
            k = s.step(-0.075, -0.125, P[:, 2] - 0.25 * P[:, 0]) * s.step(0.02, -0.06, P[:, 1]) * s.step(-0.27, -0.22, P[:, 2]) * (1 - lip)
            c = lk.over(c, tone[0], M["stubble"] * k * (0.6 + 0.8 * s.noise(P0, 190, 6)))
        if M.get("cheeks"):                                                                # where a beard grows, the skin under it
            c = lk.over(c, tone[1], 0.50 * fc.whiskers(P, M["cheeks"], jaw=M.get("throat", fc.THROAT)))
        if hair:                                                                           # and at the roots of the hair
            c = lk.over(c, tone[1], 0.55 * s.step(0.012, -0.002, s.least(hair(P0))) * (P[:, 2] > -0.02))
        c = lk.over(c, "#24100e", 0.85 * s.step(0.003, -0.003, L["_nostril"]))
        y = np.interp(P[:, 0], MO.pts[:, 0], MO.pts[:, 1]).astype(F)
        return lk.over(c, "#3a1417", s.step(0.0028, 0.0010, L["_room"]) * s.step(0.002, 0.007, P[:, 1] - y) * s.step(1.10, 1.03, P[:, 0] / MO.w))

    def lids(upper):
        return lambda P, Nn, L, f: gb.paint_lid(P, Nn, L, f, EYE, who, upper, M["rim"], M["lash"][0], M["lash"][1])

    def paint_brow(P, Nn, L, f):
        return fc.paint_eyebrow(P, L, Nn, *M["brow_tone"])

    e = M["ear"]
    ear = lambda P: fc.leaf(P, e["line"], e["up"], e["wa"], e["wb"], **{k: v for k, v in e.items() if k not in ("line", "up", "wa", "wb", "box")})         # noqa: E731
    pink = M.get("pink", ("#d98a6c", "#8a4634"))
    w = MO.w
    H = dict(
        skull=(skull, paint_skull, (-0.21, -0.32, -0.48), (0.21, 0.27, 0.30), 0.0033), lid_up=(lambda P: dict(skin=EYE.upper(P)), lids(True), (0.0, -0.23, -0.05), (0.16, -0.05, 0.11), 0.0020),
        lid_low=(lambda P: dict(skin=EYE.lower(P)), lids(False), (0.0, -0.23, -0.05), (0.16, -0.05, 0.11), 0.0020), eye=(lambda P: dict(eye=EYE.ball(P)), lambda P, Nn, L, f: fc.goggle(P, EYE, *M["iris"]), (0.01, -0.21, -0.04), (0.14, -0.07, 0.09), 0.0028),
        brow=(lambda P: fc.eyebrow(P, skin(P), M["brow"], M["brow_thick"]), paint_brow, (0.0, -0.24, 0.04), (0.17, -0.05, 0.15), 0.0018), teeth_up=(lambda P: fi.teeth_up(P, MO), fc.paint_rows, (-0.09, -0.25, MO.z - 0.03), (0.09, -0.07, MO.z + 0.08), 0.0014),
        teeth_low=(lambda P: fi.teeth_low(P, MO, False), fc.paint_rows, (-0.09, -0.25, MO.z - 0.06), (0.09, -0.05, MO.z + 0.06), 0.0014),
        ear=(ear, lambda P, Nn, L, f: fc.paint_leaf(P, Nn, L, f, who, *pink), *e.get("box", ((0.09, -0.05, -0.10), (0.23, 0.12, 0.10))), 0.0024))
    if hair:
        H["hair"] = (hair, M.get("paint_hair") or (lambda P, Nn, L, f: fc.paint_hair(P, Nn, L, f, tone, (90, 90, 18))), *M.get("hair_box", ((-0.26, -0.29, -0.20), (0.26, 0.32, 0.37))), M.get("hair_h", 0.0045))
    if beard:
        lines, kk = M["beard"], M.get("beard_strands", 9)

        def beard_(P0):
            P = s.mirror(P0)
            d, near, u, i = fc.locks(P, lines, 0.012)
            k = fc.whiskers(P, M["cheeks"], jaw=M.get("throat", fc.THROAT))
            fine = np.sin((P[:, 1] - P[:, 2] * 0.25) * 400 + 2.0 * s.noise(P0, 14))
            o = form(P)
            pelt = np.maximum(s.smax(o - M.get("beard_deep", 0.0125) * k - 0.0005 * fine, 0.35 * (0.10 - k) * 0.1, 0.002), -(o + 0.006))
            st = np.where(pelt < near, fine, fc.strands(P, u, i, kk))
            d = s.smin(d - 0.0006 * st, pelt, 0.022)
            keep = s.ell(P, (0, MO.pts[0, 1] - 0.01, MO.z - 0.002), (w * 1.05, 0.080, 0.032))
            return dict(hair=s.smax(d, -keep, 0.010), _part=s.step(-0.1, -0.9, st) * 0.14, _grow=np.where(near < pelt - 0.002, F(1), k))

        def paint_beard(P, Nn, L, f):
            return fc.paint_hair(P, Nn, dict(L, _skin=lk.mix(lk.hexa(lk.SKIN[who][1]), lk.hexa(tone[1]), F(0.40))), f, tone, (110, 110, 22))
        H["beard"] = (beard_, paint_beard, (-0.20, -0.27, -0.40), (0.20, 0.10, 0.14), 0.0036)
    if M.get("tash"):
        def tash(P0):
            P = s.mirror(P0)
            d, near, u, i = fc.locks(P, M["tash"], 0.010)
            st = fc.strands(P, u, i, 6)
            return dict(hair=d - 0.0006 * st, _part=s.step(-0.1, -0.9, st) * 0.18)
        H["tash"] = (tash, lambda P, Nn, L, f: fc.paint_hair(P, Nn, L, f, tone, (110, 110, 22)), (-0.16, -0.28, -0.24), (0.16, -0.12, -0.05), 0.0022)
    mirrored = ("lid_up", "lid_low", "eye", "brow", "ear")
    return SimpleNamespace(M=M, EYE=EYE, MOUTH=MO, form=form, skin=skin, HEADS=H, MIRRORED=mirrored)


def head_unseen(h, k, P, hair_in=-0.010, floor=-0.40):
    hr = h.M.get("hair")
    if k == "skull":
        out = P[:, 2] < floor
        return out | ((s.solid(hr)(P) < hair_in) & (P[:, 2] > 0.0)) if hr else out
    if k in ("hair", "beard"):
        return s.solid(h.HEADS["skull"][0])(P) < -0.008
    if k == "eye":
        return h.EYE.look(P)[0] > 118
    return None


def head_weights(h, k, P, neck="neck", long_=None):
    one = np.ones(len(P), F)
    if k == "skull":
        j, n = fi.jaw(P, h.MOUTH), s.step(-0.17, -0.32, P[:, 2]) * s.step(-0.17, -0.06, P[:, 1])
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), neck: n}
    if k == "beard":
        j = s.step(-0.045, -0.125, P[:, 2]) * s.step(0.03, -0.05, P[:, 1])
        return {"jaw": j, "head": 1 - j}
    if k == "teeth_low":
        return {"jaw": one}
    if k == "hair" and long_:                                                             # what hangs below the shoulders rests on them
        n = s.step(long_[0], long_[1], P[:, 2])
        return {"head": 1 - n, "chest": n}
    if k in ("teeth_up", "hair", "tash", "ear", "glasses", "horn", "stud"):
        return {"head": one}
    if k in ("lid_up", "eye", "lid_low", "brow"):
        return {("lid" if k == "lid_up" else k) + ".l": one}
    return None


def finger_bones(who, wrist, hand, R=None):
    R = np.eye(3, dtype=F) if R is None else R
    W = lambda q: tuple(np.asarray(q, F) * hand @ R + wrist)                                  # noqa: E731
    out = {}
    for n, (J, U) in hv.bones(lk.HANDS[who]).items():
        for k in range(3):
            out[f"{n}.{k + 1}.l"] = ("hand.l" if k == 0 else f"{n}.{k}.l", W(J[k]), W(J[k + 1]), tuple(U[k] @ R))
    return out


def bones(who, h, scale, at, wrist, hand, R=None):
    H = lambda p: tuple(A(*p) * scale + at)                                                    # noqa: E731
    b = h.M["brow"]
    y = lambda deg: (0.185 * np.sin(np.radians(deg)), -0.185 * np.cos(np.radians(deg)))        # noqa: E731
    p, q = y(b[1][0]), y(b[3][0])
    out = fi.head_bones(h.EYE, H, (p[0], p[1], b[1][1]), (q[0], q[1], b[3][1]), (0, 0.005, -0.075), (0, h.M["chin"][0][1], h.M["chin"][0][2]))
    out.update(finger_bones(who, wrist, hand, R))
    return out


def shoulders(P, sh, elbow, near=None, low=1.30):
    """Weights of a sleeved garment on the party's skeleton: the shoulder rounds over as the arm comes down."""
    ax, z, l = np.abs(P[:, 0]), P[:, 2], P[:, 0] > 0
    a = np.maximum(s.step(sh + 0.05, sh + 0.13, ax), s.step(sh - 0.095, sh + 0.045, ax) * s.step(1.62, 1.73, z))
    b = s.step(elbow - 0.075, elbow + 0.075, ax)
    h, c = s.step(1.18, 1.32, z), s.step(1.42, 1.62, z)
    t = 1 - a
    out = {"hips": t * (1 - h), "spine": t * h * (1 - c), "chest": t * h * c}
    for q, k in (("l", l), ("r", ~l)):
        out["upperarm." + q], out["lowerarm." + q] = a * (1 - b) * k, a * b * k
    if near is not None:
        w = near(P)
        m = s.step(low - 0.10, low, z)
        out = {k: out.get(k, 0) * m + w.get(k, 0) * (1 - m) for k in set(out) | set(w)}
    return out


# ---------------------------------------------------------------- hair
def crop(P, base, k=0.012):
    """Hair laid over the skull: base is (ellipsoids) and a line under which there is none."""
    d = None
    for c, r in base:
        e = s.ell(P, c, r)
        d = e if d is None else s.smin(d, e, 0.05)
    return d


def laid(P, base, line, mop, melt=0.013, edge=0.022, many=13, relief=0.0007, part=0.30):
    """Locks lying in a body of hair that stops at a hairline."""
    b = s.smax(crop(P, base), line - P[:, 2], edge)
    d, near, u, i = fc.locks(P, mop, melt, n=12)
    st = fc.strands(P, u, i, many)
    d = s.smin(d - relief * st, b, 0.014)
    return dict(hair=d, _part=s.step(-0.2, -0.95, st) * 0.14 + part * np.exp(-(np.maximum(0.93 - np.abs(u), 0) / 0.10) ** 2) * s.step(0.012, 0.0, near))


def tight(P, d, cap, line, deep=0.060):
    """Hair that is drawn back lies flat where it leaves the skin: it thins out to the hairline."""
    w = s.step(-0.004, deep, P[:, 2] - line)
    w = np.where(P[:, 1] < 0.04, w, 1.0).astype(F)
    return d * w + cap * (1 - w)


def combed(P, d, middle, pole, many, deep=0.011, warp=1.3, twist=0.0, fade=0.90, seed=0, strand=6):
    """Combs a body of hair: locks run from one pole of it to the other (a parting, a crown, a knot), each a rounded ridge
    with a deep line beside it, uneven in width, flattening out where they meet."""
    v = s.unit(P - A(*middle))
    ax = s.unit(A(*pole))
    e1 = s.unit(np.cross(ax, A(0.31, 0.95, 0.05)))
    e2 = np.cross(ax, e1)
    c = v @ ax
    f = np.arctan2(v @ e2, v @ e1)
    w = f * many / 2 + warp * 2 * (s.noise(P, 5.0, seed) - 0.5) + twist * c
    r = np.abs(np.sin(w))
    k = s.step(0.985, fade, np.abs(c))
    line = s.step(0.55, 1.0, 1 - r) * k
    fine = (1 - np.abs(np.sin(2 * w + 1.1))) ** 3 * k
    st = np.sin(w * strand + 2.0 * s.noise(P, 9, seed + 2))
    return d + deep * (1.2 * line + 0.28 * fine - 0.75 * r * k) - 0.0005 * st * k, np.maximum(line, 0.25 * s.step(-0.2, -0.95, st) * k)


# ---------------------------------------------------------------- clothes, party (the rig's own units)
def painted(world, names, P, N, L, f, reach, size, one):
    """Shared by every painter of clothes: finds the material of each point and hands it to one(name, ...)."""
    ao, bd = s.occlusion(world, P, N, reach), s.bend(f, P, size)
    ks = [k for k in L if k[0] != "_"]
    who = np.stack([L[k] for k in ks], 1).argmin(1)
    c = np.zeros((len(P), 3), F)
    for i, k in enumerate(ks):
        m = who == i
        if m.any():
            c[m] = one(k, P[m], N[m], ao[m], bd[m], lambda key: L[key][m])                     # noqa: B023
    return c


def leather(p, n, o, b, mat, seed=2, scuff=0.22, f=10):
    q = lk.body(lk.CLOTH[mat], p, n, o, b * 1.5, f, 0.15, up=0.14, seed=seed)
    q = lk.over(q, lk.CLOTH[mat][2], 0.5 * np.clip(b * 6 - 0.4, 0, 1))
    return lk.over(q, lk.CLOTH[mat][2], scuff * s.step(0.66, 0.80, s.noise(p, (60, 60, 22), 6)))


def seam(q, e, t, n, at=0.0, wide=0.0042, col="#e6c48a", k=0.85):
    """A line of stitches at distance `at` from an edge e, counted along t."""
    return lk.over(q, col, k * np.exp(-((e - at) / wide) ** 2) * gb.dashes(t, n))


def ring_(P, c, r, z, half, thick=0.02, k=0.29):
    """A band round the body: an ellipse r about c, between two heights."""
    e = (np.sqrt(((P[:, 0] - c[0]) / r[0]) ** 2 + ((P[:, 1] - c[1]) / r[1]) ** 2 + 1e-9) - 1) * k
    return s.smax(np.abs(e) - thick, np.abs(P[:, 2] - z) - half, 0.010), e


def lower(P, hip, knee, ankle, r, back=0.0):
    """A leg from hip to ankle: r at the hip, over the knee, at it, on the calf, at the ankle."""
    x = hip
    d, u = s.tube(P, [(x * 0.86, 0.0, 1.10), (x, -0.006, 0.88), (x, -0.008, 0.645), (x, 0.022 + back, 0.47), (x, 0.030, 0.30), (x, 0.025, 0.12)], r, 20)
    return d


def shoe(P, x, long=0.200, wide=0.088, tall=0.085, sole=0.012):
    """A soft boot's foot on the ground: heel, instep, toe, and a sole under it."""
    d = s.ell(P, (x, -0.090, 0.028), (wide * 1.02, long * 0.98, tall))
    d = s.smin(d, s.ell(P, (x, 0.068, 0.030), (wide * 0.82, 0.082, tall * 0.98)), 0.05)
    d = s.smin(d, s.ell(P, (x, -0.004, 0.090), (wide * 0.86, 0.095, tall)), 0.05)
    d = np.maximum(d, -0.028 - P[:, 2])
    so = s.smax(s.smax(d - 0.009, P[:, 2] + 0.006, 0.005), -0.040 - P[:, 2], 0.006)
    return d, so


# ---------------------------------------------------------------- clothes, at the table (a seat's space, metres)
SLEEVE = [(0.120, 0.004, 0.822, 0.066), (0.196, -0.040, 0.796, 0.062), (0.232, -0.118, 0.786, 0.057), (0.206, -0.212, 0.792, 0.049), (0.146, -0.318, 0.787, 0.0325)]


def seated(k=1.0, wide=1.0, deep=1.0, bust=0.0, neck=(0.066, 0.066, 0.062)):
    """A trunk that ends under the table. k: how thick the arms are; wide, deep: the body; bust."""
    line = [(x * (0.55 + 0.45 * wide), y, z, r * k) for x, y, z, r in SLEEVE]
    line[4] = SLEEVE[4][:3] + (SLEEVE[4][3] * (0.6 + 0.4 * k),)

    def trunk(P, folds=1.0):
        X = s.mirror(P)
        z = P[:, 2]
        d = s.ell(X, (0, 0.014, 0.570), (0.170 * wide, 0.126 * deep, 0.170))
        d = s.smin(d, s.ell(X, (0, 0.004, 0.720), (0.166 * wide, 0.114 * deep, 0.150)), 0.08)
        d = s.smin(d, s.ell(X, (0.110 * wide, 0.004, 0.822), (0.078, 0.070, 0.058)), 0.06)
        d = s.smin(d, s.cone(X, (0, 0.002, 0.838), (0, -0.002, 0.874), 0.080, 0.062), 0.03)
        if bust:
            d = s.smin(d, s.ell(X, (0.058, -0.082, 0.716), (0.064, 0.050 * bust, 0.058)), 0.075)
        d = d - folds * 0.0040 * np.sin(z * 80 + 45 * np.abs(P[:, 0]) + 2.5 * s.noise(P, 9)) * s.step(0.70, 0.60, z)
        d = d - folds * 0.0032 * np.sin(np.abs(P[:, 0]) * 60 - z * 40 + 2 * s.noise(P, 8, 3)) * np.exp(-((z - 0.735) / 0.06) ** 2) * s.step(0.05, 0.12, np.abs(P[:, 0]))
        d = s.smax(d, -s.ell(P, (0, -0.010, 0.925), neck), 0.008)
        return np.maximum(d, 0.455 - z)

    def sleeve(P, cuff=0.021, soft=1.0):
        X = s.mirror(P)
        p = np.asarray(line, F)
        d, u = s.tube(X, p[:, :3], p[:, 3], 24)
        amp = np.exp(-((u - 0.50) / 0.10) ** 2) + 0.75 * np.exp(-((u - 0.86) / 0.07) ** 2) + 0.25
        d = d - soft * 0.0034 * amp * np.sin(u * 40 + 50 * (X[:, 2] - 0.79) + 30 * (X[:, 0] - 0.2) + 3.0 * s.noise(P, 10))
        d = s.smin(d, s.ell(X, p[2, :3] + A(0.004, -0.022, -0.018), A(0.042, 0.055, 0.030) * F(k)), 0.02)
        e, w = p[4, :3], s.unit(p[4, :3] - p[3, :3])
        t = (X - e) @ w
        d = s.smax(d, t + 0.012, 0.006)
        r = s.norm((X - e) - t[:, None] * w)
        rib = np.arctan2((X - e) @ A(0, 0, 1), (X - e) @ np.cross(w, A(0, 0, 1)))
        cf = s.smax(np.abs(r - 0.0275 * (0.55 + 0.45 * k)) - 0.0065 - 0.0012 * np.sin(rib * 26), np.abs(t - 0.024 + cuff) - cuff, 0.006)
        return d, cf, u, np.sin(rib * 26), t
    return trunk, sleeve, line


def seat_rig(line, wrist, hand, R):
    """The skeleton of someone at the table. The head turns where today's does."""
    p = [tuple(float(q) for q in x[:3]) for x in line]
    d, w = A(*R[0]), A(*wrist)
    out = {"root": (None, (0, 0, 0.45), (0, 0, 0.50)), "spine": ("root", (0, 0.01, 0.50), (0, 0.01, 0.66)), "chest": ("spine", (0, 0.01, 0.66), (0, 0.0, 0.85)), "neck": ("chest", (0, 0.0, 0.85), (0, -0.005, 0.95)),
           "head": ("neck", (0, -0.005, 0.95), (0, -0.005, 1.12))}
    for s_, sg in (("l", 1), ("r", -1)):
        m = lambda q: (sg * float(q[0]), float(q[1]), float(q[2]))                              # noqa: E731,B023
        out["upperarm." + s_] = ("chest", m(p[0]), m(p[2]))
        out["lowerarm." + s_] = ("upperarm." + s_, m(p[2]), m(w))
        out["wrist." + s_] = ("lowerarm." + s_, m(w), m(w + d * 0.02))
        out["hand." + s_] = ("wrist." + s_, m(w + d * 0.012), m(w + d * hand))
    return out


def sleeve_weights(u):
    a, b = s.step(0.02, 0.24, u), s.step(0.44, 0.60, u)
    t = s.step(0.90, 1.0, u) * 0.4
    return {"chest": 1 - a, "upperarm.l": a * (1 - b), "lowerarm.l": a * b * (1 - t), "wrist.l": a * b * t}


def trunk_weights(P):
    a = s.step(0.60, 0.74, P[:, 2])
    return {"spine": 1 - a, "chest": a}
