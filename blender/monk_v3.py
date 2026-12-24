"""The monk, smooth and painted: an elf, dark brown skin, long swept ears, black hair drawn up into a knot, a line of
beard along the jaw and a small tuft, a yellow robe crossed over at the chest with deep sleeves, a navy sash, bare feet,
and the sword through the sash at the left hip, as today."""
import numpy as np

import folk_v3 as fo
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

NAME, SLOT = "monk", "party__monk"
HEAD_AT, HEAD = A(0, -0.012, 2.185), 0.90
WRIST, HAND = A(0.966, 0.0, 1.815), 0.158
HAIR = ("#08070a", "#201b20", "#5a4d55")
lk.SKIN["monk"], lk.WARM["monk"], lk.NAIL["monk"] = ("#3a2116", "#7a5038", "#ab7a57"), "#9a5a40", ("#5e3a2c", "#c39a82", "#efd8c6")
lk.HANDS["monk"] = hv.make(long=(0.92, 1.03, 0.94, 0.72), meat=0.94, bone=0.9, fat=((0.124, 0.110, 0.096, 0.078), (0.127, 0.113, 0.099, 0.080), (0.121, 0.107, 0.093, 0.076), (0.105, 0.092, 0.080, 0.066)))
lk.CLOTH.update(robe=("#8a5c0c", "#e0ad2c", "#fbdd78"), robe_lo=("#6a4408", "#b98a1e", "#e2bb50"), sash=("#121830", "#2f3a5c", "#6474a0"), sheath=("#0c0e18", "#22263a", "#5a6288"), grip_n=("#141a30", "#33406a", "#7384b4"))
KNOT = A(0, 0.070, 0.318)


def hair(P):
    """All of it drawn up to the knot; the knot is wound, and tied with a band."""
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.166 - 0.112 * s.step(0.090, 0.148, ax) - 0.020 * np.exp(-(ax / 0.022) ** 2), 0.054 - 0.140 * s.step(0.020, 0.085, y) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, y))
    d = fo.crop(P, [((0, 0.036, 0.094), (0.176, 0.208, 0.188)), ((0, 0.062, 0.232), (0.092, 0.100, 0.060)), ((0, 0.100, -0.010), (0.112, 0.082, 0.080))])
    d, part = fo.combed(P, d, (0, 0.036, 0.085), (0, 0.135, 0.99), 30, 0.0080, 1.2, 0.0, 0.93, 6, 5)
    cap = s.ell(P, (0, 0.036, 0.086), (0.169, 0.206, 0.186))
    d = fo.tight(P, np.minimum(d, cap), cap, line)
    d = s.smax(d, line - z, 0.010)
    q = P - KNOT
    t = np.arctan2(q[:, 0], q[:, 1])
    w = np.sin(t * 2 + q[:, 2] * 62 + 1.2 * s.noise(P, 9))
    bun = s.ell(q, (0, 0.004, 0.030), (0.064, 0.066, 0.056)) - 0.0050 * np.abs(w)
    tip, _ = s.tube(P, [KNOT + A(0, 0.010, 0.070), KNOT + A(0.006, 0.050, 0.098), KNOT + A(0.010, 0.086, 0.088)], [0.030, 0.021, 0.004], 12)
    bun = s.smin(bun, tip, 0.02)
    tie = s.torus(P, KNOT + A(0, -0.004, -0.030), 0.041, 0.0125, s.rot((1, 0, 0), 8), 1.5)
    part = np.where(bun < d, s.step(0.35, 0.05, np.abs(w)) * 0.8, part)
    return dict(hair=np.minimum(d, bun), sash=tie, _part=0.8 * part)


def paint_hair(P, N, L, f):
    import face_v3 as fc
    c = fc.paint_hair(P, N, L, f, HAIR, (90, 90, 18))
    return np.where((L["sash"] < L["hair"])[:, None], lk.body(lk.CLOTH["sash"], P, N, s.occlusion(f, P, N, 0.04), s.bend(f, P, 0.006), 20, 0.1), c)


def _beard():
    out = []
    for a in np.linspace(0.05, 1, 8):
        g = np.radians(6 + 84 * a)
        x, y, z = 0.108 * np.sin(g), -0.036 - 0.130 * np.cos(g), -0.182 + 0.090 * a ** 1.4
        out.append([(x * 0.96, y + 0.012, z + 0.010, 0.006), (x, y + 0.002, z - 0.012, 0.0085), (x * 0.97, y + 0.002, z - 0.030, 0.0030)])
    out.append([(0.014, -0.150, -0.186, 0.018), (0.012, -0.160, -0.216, 0.0195), (0.003, -0.158, -0.262, 0.0060)])
    return out


HD = fo.head(
    "monk", skull=((0, 0.036, 0.086), (0.160, 0.198, 0.178)), face=((0, -0.054, -0.024), (0.128, 0.146, 0.164)), jaw=((0, -0.050, -0.136), (0.104, 0.116, 0.080)), forehead=((0, -0.062, 0.114), (0.106, 0.116, 0.080)),
    angle=(0.108, 0.006, -0.116), side=(0.114, 0.022, -0.044), chin=((0, -0.150, -0.200), (0.038, 0.040, 0.038)), line=0.021, cheek=((0.096, -0.124, -0.024), (0.044, 0.045, 0.026)), cheek_k=0.034, hollow=1.0, neck=(0.078, 0.092),
    nose=dict(pts=((0, -0.158, 0.056), (0, -0.180, 0.016), (0, -0.206, -0.026), (0, -0.216, -0.054)), r=(0.0150, 0.0175, 0.0215, 0.0255), wing=((0.0305, -0.190, -0.058), (0.0195, 0.0240, 0.0180)), hole=((0.0185, -0.206, -0.0785), (0.0074, 0.0110, 0.0062))),
    eye=((0.066, -0.140, 0.020), 0.0385), lids=(17, 19), tall=0.80, tilt=-6.0, mouth=dict(wide=0.062, z=-0.124, smile=0.016, gap=0.0026, deep=0.10, tall=0.026, power=2.2), lips=(0.0125, 0.0155, 0.0105), fold=(((0.036, -0.066), (0.058, -0.082), (0.074, -0.104)), 0.0012),
    ear=dict(line=((0.104, 0.012, -0.030), (0.176, 0.046, 0.006), (0.262, 0.088, 0.048), (0.350, 0.128, 0.096)), up=(-0.42, 0.0, 0.90), wa=(0.034, 0.044, 0.038, 0.026, 0.008), wb=(0.036, 0.046, 0.034, 0.020, 0.008), cup=0.018, thick=0.0100, rim=0.0052, root=0.018, point=True, box=((0.08, -0.05, -0.09), (0.39, 0.19, 0.16))),
    brow=((7, 0.080, 0.0050), (17, 0.090, 0.0070), (31, 0.094, 0.0060), (46, 0.080, 0.0024)), brow_tone=("#0c0a0c", "#3a3036"), iris=("#f6eee2", "#7a5228", "#2c1a0c", "#c08a4c", 34, 15), lash=("#0e0a0a", 5.5), rim="#4a2a20",
    lipcol=("#5e3226", "#9a6250"), blush=0.30, pink=("#8e5a40", "#4a2a1e"), lined=0.8, tone=HAIR, hair=hair, paint_hair=paint_hair, hair_box=((-0.24, -0.26, -0.18), (0.24, 0.30, 0.44)), beard=_beard(), beard_deep=0.0065,
    cheeks=((0.070, -0.018), (0.020, -0.020), (-0.050, -0.026), (-0.100, -0.050), (-0.134, -0.090), (-0.158, -0.150), (-0.176, -0.300), (-0.300, -0.400)))
EYE, MOUTH, HEADS = HD.EYE, HD.MOUTH, HD.HEADS


# ---------------------------------------------------------------- the body (the rig's own units)
def trunk(P):
    X = s.mirror(P)
    d = s.ell(X, (0, 0.0, 1.690), (0.218, 0.142, 0.200))
    d = s.smin(d, s.ell(X, (0, 0.0, 1.400), (0.186, 0.134, 0.200)), 0.12)
    d = s.smin(d, s.ell(X, (0, 0.004, 1.140), (0.208, 0.154, 0.130)), 0.10)
    d = s.smin(d, s.ell(X, (0.214, 0.0, 1.802), (0.080, 0.078, 0.076)), 0.06)
    return s.smin(d, s.cone(X, (0, 0.012, 1.84), (0, 0.010, 1.98), 0.092, 0.080), 0.05)


def _cross(P):
    """Where the left side of the robe lies over the right: above 0 on top."""
    x, z = P[:, 0], P[:, 2]
    return x + 0.115 - (1.880 - z) * 0.300 * 1.18                                               # the edge that is seen runs from his left shoulder to the right hip


def skirt(P):
    X = s.mirror(P)
    z = P[:, 2]
    a = np.arctan2(P[:, 0], -P[:, 1])
    t = np.clip((1.24 - z) / 0.84, 0, 1)
    rx, ry = 0.236 + 0.046 * t ** 0.8, 0.176 + 0.074 * t ** 0.8
    n = s.noise(np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6, z * 0.8], 1), 1.0, 5)
    e = (np.sqrt((P[:, 0] / rx) ** 2 + ((P[:, 1] - 0.008) / ry) ** 2 + 1e-9) - 1) * (0.200 + 0.040 * t)
    return e - 0.0125 * t ** 0.7 * np.sin(a * 9 + 5.0 * n) - 0.0045 * np.sin(a * 21 + 7 * n) * t, a, t


def robe(P):
    X = s.mirror(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    t = trunk(P) - 0.030
    a = np.arctan2(x, -y)
    t = t - 0.0060 * np.sin(z * 44 - np.abs(x) * 30 + 2.5 * s.noise(P, 6)) * s.step(0.05, 0.14, np.abs(x)) * s.step(1.34, 1.46, z)
    c = _cross(P)
    over = y < 0.0
    t = t - 0.0110 * s.step(-0.004, 0.004, c) * over                                               # the upper side stands proud of the lower
    sk, sa, st = skirt(P)
    d = s.smin(np.maximum(t, 1.18 - z), np.maximum(sk, z - 1.26), 0.030)
    # sleeves: wide, hanging to a corner
    ax = X[:, 0]
    dr = 0.115 * s.step(0.44, 0.76, ax)
    q = np.stack([ax, y, z - 1.808 + np.where(z < 1.80, 0, 0)], 1)
    h = np.where(q[:, 2] > 0, 0.092 + 0.010 * s.step(0.4, 0.75, ax), 0.092 + 0.022 * s.step(0.35, 0.6, ax) + dr)
    w = 0.094 + 0.010 * s.step(0.4, 0.75, ax) - 0.030 * np.clip(-q[:, 2] / 0.22, 0, 1)
    al = np.arctan2(y, q[:, 2])
    sl = (np.sqrt((y / w) ** 2 + (q[:, 2] / h) ** 2 + 1e-9) - 1) * 0.088
    sl = sl - 0.0065 * np.sin(al * 5 + ax * 16 + 2.6 * s.noise(P, 6)) * s.step(0.30, 0.55, ax)
    ins = -(sl + 0.026)
    sleeve = s.smax(sl, np.maximum(ax - 0.780, 0.16 - ax), 0.008)
    sleeve = s.smax(sleeve, -np.maximum(-ins, 0.560 - ax), 0.006)                                  # hollow at the end
    d = s.smin(d, sleeve, 0.045)
    hem = z - 0.375 - 0.012 * np.cos(sa * 3 + 1)
    d = s.smax(d, -hem, 0.010)
    d = s.smax(d, -np.maximum(sk + 0.036, z - 0.50), 0.006)
    # the opening at the neck, crossed
    v = np.abs(x) - 0.016 - 0.215 * np.clip(z - 1.615, 0, 1)
    d = s.smax(d, -np.maximum(np.maximum(v, y - 0.03), 1.62 - z), 0.012)
    d = s.smax(d, z - 1.925 + 0.12 * y, 0.010)
    return dict(robe=d, _c=np.where(over, c, F(1)), _hem=hem, _v=np.where((y < 0.03) & (z > 1.55), v, F(1)), _ax=ax, _sl=sl, _al=al, _a=sa, _z=z, _neck=1.925 - 0.12 * y - z)


def chest(P):
    return dict(skin=np.maximum(trunk(P) - 0.004, np.maximum(np.abs(P[:, 0]) - 0.13, np.maximum(1.55 - P[:, 2], P[:, 2] - 1.985))))


def arm(P):
    X = s.mirror(P)
    d, _ = s.tube(X, [(0.50, 0.010, 1.815), (0.599, 0.014, 1.815), (0.690, 0.006, 1.815), (0.860, 0.0, 1.815)], [0.066, 0.060, 0.066, 0.046], 14)
    return dict(skin=np.maximum(d, X[:, 0] - 0.866))


def sash(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = np.arctan2(x, -y)
    d, e = fo.ring_(P, (0, 0.006), (0.246, 0.184), 1.268, 0.066, 0.017)
    d = d - 0.0040 * np.sin((z - 1.268) * 105 + 1.6 * np.sin(a * 2 + 1)) + 0.0
    k = s.ell(P, (0.070, -0.206, 1.262), (0.036, 0.028, 0.034)) - 0.0028 * np.sin((P[:, 0] + P[:, 2]) * 150)
    t = None
    for x0, l, w in ((0.050, 0.330, -0.05), (0.094, 0.265, 0.07)):
        q = np.stack([x - x0 - w * (1.250 - z) - 0.010 * np.sin(z * 24), y + 0.222 + 0.115 * np.clip(1.250 - z, 0, 1), z - 1.250 + l / 2], 1)
        e_ = s.box(q, (0, 0, 0), (0.0270, 0.0065, l / 2), 0.005) - 0.0020 * np.sin(q[:, 0] * 190)
        t = e_ if t is None else np.minimum(t, e_)
    return dict(sash=np.minimum(s.smin(d, k, 0.010), t), _z=z - 1.268, _a=a, _tail=t)


TOES = ((-0.050, 0.0265, 0.066), (-0.016, 0.0200, 0.070), (0.013, 0.0190, 0.063), (0.040, 0.0180, 0.054), (0.064, 0.0165, 0.042))


def foot(P):
    X = s.mirror(P)
    x0 = 0.136
    d, _ = s.tube(X, [(x0, 0.0, 0.62), (x0, 0.022, 0.46), (x0, 0.026, 0.30), (x0, 0.024, 0.115)], [0.076, 0.082, 0.058, 0.045], 14)
    d = s.smin(d, s.ell(X, (x0, 0.054, 0.028), (0.045, 0.050, 0.043)), 0.04)
    d = s.smin(d, s.ell(X, (x0, -0.055, 0.052), (0.052, 0.125, 0.042), s.rot((1, 0, 0), 15)), 0.05)
    d = s.smin(d, s.ell(X, (x0 + 0.006, -0.160, 0.020), (0.074, 0.052, 0.028)), 0.04)
    for sx in (-0.042, 0.042):
        d = s.smin(d, s.ell(X, (x0 + sx, 0.024, 0.090 + sx * 0.12), (0.014, 0.018, 0.018)), 0.018)
    nail = np.full(len(X), 9.0, F)
    for x, r, l in TOES:
        a = A(x0 + 0.006 + x, -0.188 + 0.75 * max(0, x) * 0.6, 0.010)
        u = s.unit(A(x * 0.45, -1, 0))
        e = a + u * l
        t, _ = s.tube(X, [a - u * 0.03, a + A(0, 0, 0.006), a + u * l * 0.55 + A(0, 0, 0.009), e], [r * 0.95, r * 0.95, r, r * 0.92], 12)
        d = s.smin(d, t, 0.012)
        q = s.norm((X - (e + A(0, 0, r * 0.62) - u * r * 0.1)) / A(r * 0.66, r * 0.72, r * 0.42))
        nail = np.minimum(nail, q)
    d = np.maximum(d, -0.020 - X[:, 2])
    return dict(skin=d, _nail=nail)


H0, H1 = A(0.1937, -0.3113, 1.1242), s.unit(A(0.1007, 0.9265, -0.3625))
SW = s.frame(H1, (0, 0, 1))


def sword(P):
    """Lacquered sheath with brass fittings, a round guard, a grip wound in cord."""
    line = [(0.196, -0.300, 1.120), (0.232, 0.060, 0.975), (0.268, 0.400, 0.812), (0.304, 0.650, 0.664)]
    c = s.curve(np.array(line, F), 14)
    best, u = np.full(len(P), 9.0, F), np.zeros(len(P), F)
    for i in range(13):
        q = P - c[i]
        fr = s.frame(c[i + 1] - c[i], (0, 0, 1))
        L = s.norm(c[i + 1] - c[i])
        v = q @ fr.T
        t = np.clip(v[:, 0], 0, L)
        d = np.sqrt((v[:, 0] - t) ** 2 + (v[:, 1] / 0.62) ** 2 + v[:, 2] ** 2) - 0.0265 + 0.0070 * (i + t / L) / 13
        k = d < best
        best, u = np.where(k, d, best), np.where(k, (i + t / L) / 13, u)
    sh = best * 0.75
    q = (P - H0) @ SW.T
    x, rho = q[:, 0], np.hypot(q[:, 1], q[:, 2])
    al = np.arctan2(q[:, 2], q[:, 1])
    g = s.smax(rho - 0.0460 - 0.0030 * np.cos(al * 4), np.abs(x + 0.004) - 0.0070, 0.004)
    fit = np.minimum(s.smax(np.abs(best) - 0.0060, np.abs(u - 0.030) - 0.026, 0.003), s.smax(best - 0.0040, 0.945 - u, 0.004))
    fit = np.minimum(fit, s.smax(np.abs(best) - 0.0050, np.abs(u - 0.330) - 0.012, 0.003))
    h = s.smax(np.sqrt((q[:, 1] / 0.80) ** 2 + q[:, 2] ** 2 + 1e-9) - 0.0205, np.maximum(x + 0.010, -0.268 - x), 0.004)
    dia = np.abs(np.sin(x * 78 + al)) * np.abs(np.sin(x * 78 - al))
    h = h - 0.0016 * s.step(0.10, 0.30, dia)
    pm = s.smax(np.sqrt((q[:, 1] / 0.85) ** 2 + q[:, 2] ** 2 + 1e-9) - 0.0245, np.abs(x + 0.276) - 0.0150, 0.006)
    return dict(sheath=sh, brass=np.minimum(np.minimum(g, fit), pm), grip_n=h, _dia=dia, _u=u, _x=x)


def one(k, p, n, o, b, g):
    z = p[:, 2]
    if k == "robe":
        q = gb.cloth(p, n, o, b, "robe", 8, 520, 2, 0.12)
        dark = lk.body(lk.CLOTH["robe_lo"], p, n, o, b, 8, 0.10, up=0.14)
        trim = lk.body(lk.CLOTH["sash"], p, n, o, b, 9, 0.10, up=0.14)
        q = lk.mix(q, dark, s.step(0.0, -0.006, g("_sl") + 0.010) * (g("_ax") > 0.55))                         # inside the sleeve
        for e, w in ((g("_hem"), 0.036), (np.where(g("_ax") > 0.5, 0.780 - g("_ax"), F(1)), 0.030), (np.where(g("_c") < 0, F(1), g("_c")), 0.026), (g("_v"), 0.026), (np.where(np.abs(p[:, 0]) < 0.115, g("_neck"), F(1)), 0.020)):
            q = lk.mix(q, trim, s.step(w + 0.0025, w - 0.0025, e) * (e > -0.02))
            q = lk.over(q, "#f6e3a2", 0.80 * np.exp(-((e - w - 0.009) / 0.0030) ** 2) * gb.dashes(p[:, 0] + p[:, 1] + z, 24))
        return lk.glaze(q, "#7a5a1c", 0.55 * np.exp(-((g("_c") + 0.004) / 0.004) ** 2) * (z > 1.3))
    if k == "sash":
        q = gb.cloth(p, n, o, b, "sash", 9, 700, 4)
        try:
            t = g("_tail") < 0.004
            q = lk.over(q, "#c9a24a", 0.85 * t * s.step(0.012, 0.008, np.abs(np.mod(z, 0.0001) + np.minimum(np.abs(z - 0.955), np.abs(z - 1.015)))))
        except KeyError:
            pass
        return q
    if k == "skin":
        q = lk.body(lk.SKIN["monk"], p, n, o, b, 7, 0.09, up=0.10)
        try:
            m = g("_nail")
            q = lk.over(q, lk.SKIN["monk"][2], 0.25 * s.step(0.2, -0.6, n[:, 2]) * (z < 0.1))
            q = lk.mix(q, np.zeros((len(p), 3), F) + lk.hexa(lk.NAIL["monk"][1]), s.step(1.06, 0.94, m) * (n[:, 2] > 0.1))
        except KeyError:
            pass
        return q
    if k == "sheath":
        q = lk.body(lk.CLOTH["sheath"], p, n, o, b, 9, 0.08, up=0.18)
        q = lk.over(q, "#8a96c4", 0.55 * s.step(0.55, 0.80, n[:, 2]) * s.step(0.98, 0.86, n[:, 2]))
        u = g("_u")
        return lk.over(q, "#c9a24a", 0.8 * s.step(0.0045, 0.0025, np.abs(np.minimum(np.abs(u - 0.355), np.abs(u - 0.305)))))
    if k == "grip_n":
        q = lk.body(lk.CLOTH["grip_n"], p, n, o, b, 20, 0.1, up=0.15)
        return lk.over(q, "#efe2c4", 0.90 * s.step(0.22, 0.10, g("_dia")))
    if k == "brass":
        return gb.metal(p, n, o, b, "brass")
    return lk.body(lk.CLOTH[k], p, n, o, b, 20, 0.1, up=0.15)


WORLD = lambda P: np.minimum.reduce([s.least(f(P)) for f in (robe, chest, arm, sash, foot)]).astype(F)          # noqa: E731
paint_worn = lambda P, N, L, f: fo.painted(WORLD, None, P, N, L, f, 0.12, 0.012, one)          # noqa: E731
paint_gear = lambda P, N, L, f: fo.painted(f, None, P, N, L, f, 0.05, 0.006, one)              # noqa: E731
WORN = dict(
    robe=(robe, paint_worn, (-0.82, -0.32, 0.34), (0.82, 0.32, 1.97), 0.0082), chest=(chest, paint_worn, (-0.14, -0.20, 1.52), (0.14, 0.02, 1.99), 0.0090), arm=(arm, paint_worn, (0.50, -0.08, 1.73), (0.88, 0.09, 1.90), 0.0065),
    sash=(sash, paint_worn, (-0.30, -0.33, 0.88), (0.30, 0.24, 1.36), 0.0058), foot=(foot, paint_worn, (0.03, -0.30, -0.03), (0.26, 0.13, 0.56), 0.0052), sword=(sword, paint_gear, (0.12, -0.64, 0.60), (0.36, 0.72, 1.28), 0.0044))
MIRRORED = HD.MIRRORED + ("hand", "arm", "foot")
LIGHT = dict(skull=(2300, 2.2), lid_up=(110, 2.2), lid_low=(90, 2.2), eye=(160, 3.2), brow=(100, 1.8), teeth_up=(180, 1.3), teeth_low=(220, 1.3), ear=(300, 1.5), hair=(1350, 1.2), beard=(560, 1.5), hand=(1550, 1.9),
             robe=(3000, 0.95), chest=(110, 1.0), arm=(130, 0.9), sash=(700, 1.0), foot=(700, 1.1), sword=(900, 1.0))
OPEN = ("hair", "robe", "sash", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "beard", "sword", "chest", "foot")
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, sword=0.35)
SOFT, APART = ("hair", "brow"), ("sword",)


def unseen(k, P):
    h = fo.head_unseen(HD, k, P)
    if h is not None:
        return h
    z = P[:, 2]
    if k == "chest":
        return (P[:, 1] > 0.02) & (z < 1.86)
    if k == "foot":
        return z > 0.52
    if k == "arm":
        return np.abs(P[:, 0]) < 0.56
    return np.zeros(len(P), bool)


def weights(k, P, near):
    w = fo.head_weights(HD, k, P, "chest")
    if w:
        return w
    one_ = np.ones(len(P), F)
    if k == "chest":
        return {"chest": one_}
    if k == "sword":
        return {"hips": one_}
    if k == "sash":
        a = 0.45 * s.step(1.18, 0.95, P[:, 2])
        return {"hips": 1 - a, "upperleg.l": a}
    if k == "arm":
        a = s.step(0.54, 0.66, P[:, 0])
        return {"upperarm.l": 1 - a, "lowerarm.l": a}
    if k == "robe":
        return fo.shoulders(P, 0.253, 0.599, near, 1.34)
    return near(P)


def new_bones():
    return fo.bones("monk", HD, HEAD, HEAD_AT, WRIST, HAND)
