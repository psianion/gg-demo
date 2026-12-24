"""The four players at the table, smooth and painted. They are the party's players, so each wears their character's
colours in everyday clothes, and each stays the person they are today:

    p1  the warlock's player: a tan woman, black hair pinned up in a bun; a crimson jumper with a black roll neck
    p2  the monk's player: a dark-skinned young man, short black curls; a saffron sweatshirt banded in navy
    p3  the bard's player: a fair, freckled woman, long ginger hair; a brown cardigan over a cream shirt, a blue scarf
    p4  the fighter's player: a big brown-skinned man, short dark hair; a purple jacket edged in gold over a grey shirt

Built in their own seats' space, like the GM (gm_v3): the table's top is at 0.75, the head turns on (0, -0.005, 0.95).
"""
from types import SimpleNamespace

import numpy as np

import face_v3 as fc
import folk_v3 as fo
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

HEAD_AT, HEAD = A(0, -0.012, 1.030), 0.555
HAND_R = s.frame((-0.26, -0.96, 0.0), (0, 0, 1))
lk.SKIN.update(p1=("#925036", "#cf9568", "#f2c89c"), p2=("#351d14", "#75492f", "#ad7a54"), p3=("#c07a60", "#f3c6a6", "#fff0e0"), p4=("#5e3421", "#a26a44", "#d49c70"))
lk.WARM.update(p1="#d0694e", p2="#94503a", p3="#ea8a72", p4="#b05c40")
lk.NAIL.update(p1=("#5e1018", "#a8262c", "#e87a70"), p2=("#5a3426", "#c49a80", "#f0d8c6"), p3=("#cf9480", "#f8d0c0", "#fff6ee"), p4=("#8a5842", "#dcab8e", "#f8e2d0"))
lk.HANDS.update(
    p1=hv.make(long=(0.90, 1.01, 0.92, 0.71), meat=0.90, bone=0.35, arm=(0.62, 0.205), fat=((0.120, 0.106, 0.092, 0.073), (0.123, 0.109, 0.094, 0.075), (0.117, 0.103, 0.089, 0.071), (0.102, 0.089, 0.077, 0.061)), tfat=(0.172, 0.143, 0.125, 0.092)),
    p2=hv.make(long=(0.88, 0.99, 0.91, 0.70), bone=0.8), p3=hv.make(long=(0.86, 0.96, 0.88, 0.67), meat=0.92, bone=0.30, arm=(0.62, 0.205), fat=((0.122, 0.109, 0.095, 0.076), (0.125, 0.112, 0.098, 0.078), (0.119, 0.106, 0.092, 0.074), (0.104, 0.091, 0.080, 0.064)), tfat=(0.174, 0.146, 0.128, 0.095)),
    p4=hv.make(long=(0.78, 0.87, 0.80, 0.62), meat=1.12, bone=0.7, arm=(0.62, 0.250), fat=((0.148, 0.134, 0.119, 0.099), (0.151, 0.137, 0.122, 0.101), (0.144, 0.130, 0.115, 0.096), (0.127, 0.114, 0.101, 0.084)), tfat=(0.202, 0.172, 0.153, 0.116)))
lk.CLOTH.update(
    crim=("#56141a", "#a32c30", "#dc6a5a"), crim_r=("#4a1016", "#8c2428", "#c4574c"), inkc=("#100d14", "#2e2834", "#62586c"), saff=("#8a5a10", "#dba52e", "#f8d878"), navy=("#121830", "#2f3a5c", "#6878a6"), card=("#3a1f11", "#7d4a2c", "#b88358"), card_r=("#331a0e", "#6b3d23", "#a06f48"),
    cream=("#968668", "#ebdfc6", "#fffaf0"), blue=("#1c2c50", "#44629c", "#8cabd8"), purp=("#2c1f47", "#64508f", "#a290cc"), purp_d=("#20163a", "#47366e", "#8070ac"), grey=("#4a4c56", "#9a9dab", "#d4d7e0"), gold=("#6e4a16", "#d0a040", "#ffe8a4"))


# ---------------------------------------------------------------- p1, the warlock's player
H1 = ("#0a080b", "#262026", "#6a5a62")
BUN = A(0.0, 0.105, 0.262)


def hair1(P):
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.166 - 0.110 * s.step(0.085, 0.146, ax), 0.056 - 0.140 * s.step(0.020, 0.085, y) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, y))
    d = fo.crop(P, [((0, 0.036, 0.094), (0.178, 0.208, 0.190)), ((0, 0.080, 0.196), (0.112, 0.100, 0.070)), ((0, 0.098, -0.010), (0.112, 0.082, 0.078))])
    d, part = fo.combed(P, d, (0, 0.030, 0.080), (0, 0.38, 0.92), 28, 0.0080, 1.5, 0.0, 0.94, 11, 5)
    cap = s.ell(P, (0, 0.036, 0.088), (0.172, 0.206, 0.188))
    d = fo.tight(P, np.minimum(d, cap), cap, line)
    d = s.smax(d, line - z, 0.010)
    q = P - BUN
    ax_ = s.unit(A(0, 0.55, 0.83))
    e1, e2 = A(1, 0, 0), np.cross(ax_, A(1, 0, 0))
    h, a = q @ ax_, np.arctan2(q @ e2, q @ e1)
    r = np.hypot(q @ e2, q @ e1)
    coil = np.sin(a * 1 + r * 128 + h * 40 + 0.8 * s.noise(P, 8))
    bun = s.ell(np.stack([q @ e1, q @ e2, h - 0.034], 1), (0, 0, 0), (0.080, 0.080, 0.058)) - 0.0065 * np.abs(coil) + 0.003
    pin = np.minimum(s.cone(P, BUN + A(-0.110, 0.010, 0.070), BUN + A(0.104, 0.046, 0.026), 0.0062, 0.0050), s.norm(P - BUN - A(-0.114, 0.0095, 0.071)) - 0.0145)
    lo, near, u, i = fc.locks(P, [[(0.080, -0.146, 0.176, 0.010), (0.122, -0.144, 0.120, 0.013), (0.146, -0.118, 0.040, 0.0105), (0.150, -0.112, -0.040, 0.0075), (0.142, -0.124, -0.096, 0.0025)], [(-0.096, -0.138, 0.172, 0.009), (-0.134, -0.130, 0.110, 0.011), (-0.152, -0.108, 0.030, 0.008), (-0.150, -0.106, -0.036, 0.0025)]], 0.006)
    part = np.where(bun < d, s.step(0.35, 0.04, np.abs(coil)) * 0.8, np.where(lo < d, 0.0, part))
    return dict(hair=np.minimum(np.minimum(d, bun), lo), crim=pin, _part=0.8 * part)


def paint_h1(P, N, L, f):
    c = fc.paint_hair(P, N, L, f, H1, (90, 90, 18))
    return np.where((L["crim"] < L["hair"])[:, None], lk.body(lk.CLOTH["crim"], P, N, s.occlusion(f, P, N, 0.04), s.bend(f, P, 0.006), 20, 0.1), c)


HEAD1 = dict(
    skull=((0, 0.034, 0.086), (0.164, 0.198, 0.178)), face=((0, -0.054, -0.016), (0.140, 0.142, 0.146)), jaw=((0, -0.054, -0.124), (0.106, 0.112, 0.072)), forehead=((0, -0.060, 0.108), (0.112, 0.114, 0.074)),
    angle=(0.108, 0.002, -0.100), side=(0.114, 0.022, -0.040), chin=((0, -0.146, -0.180), (0.036, 0.036, 0.032)), line=0.019, cheek=((0.092, -0.128, -0.050), (0.050, 0.047, 0.040)), cheek_k=0.055, muzzle=((0, -0.142, -0.106), (0.062, 0.050, 0.046)), neck=(0.070, 0.082), ridge=(0.006, 0.010),
    nose=dict(pts=((0, -0.154, 0.050), (0, -0.172, 0.012), (0, -0.194, -0.022), (0, -0.208, -0.046)), r=(0.0115, 0.0135, 0.0170, 0.0205), wing=((0.0225, -0.183, -0.052), (0.0145, 0.0205, 0.0140)), hole=((0.0135, -0.198, -0.0685), (0.0054, 0.0098, 0.0050))),
    eye=((0.067, -0.137, 0.022), 0.0430), lids=(26, 20), mound=1.17, tall=0.79, tilt=-5.0, mouth=dict(wide=0.057, z=-0.112, smile=0.019, gap=0.0030, deep=0.10, tall=0.026, power=1.9), lips=(0.0092, 0.0122, 0.0082), fold=(((0.034, -0.062), (0.054, -0.074), (0.072, -0.090)), 0.0004),
    ear=dict(fo.BASE["ear"], line=((0.120, 0.010, -0.058), (0.134, 0.020, -0.024), (0.142, 0.030, 0.012), (0.144, 0.036, 0.046)), wa=(0.024, 0.036, 0.049, 0.052, 0.032)),
    brow=((7, 0.090, 0.0044), (18, 0.103, 0.0062), (32, 0.107, 0.0052), (47, 0.087, 0.0020)), brow_thick=0.0034, brow_tone=("#120c0e", "#4a3a3c"), iris=("#fdf6ea", "#6e4526", "#2a170c", "#b07a44", 34, 15), lash=("#100a0c", 8.5), rim="#8a4638",
    lipcol=("#a8544a", "#d98a76"), blush=0.46, lined=0.4, tone=H1, hair=hair1, paint_hair=paint_h1, hair_box=((-0.24, -0.26, -0.18), (0.24, 0.32, 0.42)), hair_h=0.0043)


def studs(P):
    X = s.mirror(P)
    return dict(gold=np.minimum(s.torus(X, (0.140, -0.006, -0.090), 0.0150, 0.0040, np.array(((0, 1, 0), (0, 0, 1), (1, 0, 0)), F)), s.norm(X - A(0.139, -0.004, -0.072)) - 0.0062))


# ---------------------------------------------------------------- p2, the monk's player
H2 = ("#0a0808", "#241c1a", "#5e4a42")


def hair2(P):
    """Short tight curls, faded at the sides and the nape."""
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.158 - 0.105 * s.step(0.118, 0.140, ax), 0.052 - 0.120 * s.step(0.020, 0.085, y) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, y))
    top = s.step(0.06, 0.20, z)
    d = fo.crop(P, [((0, 0.036, 0.092), (0.171, 0.205, 0.186)), ((0, 0.010, 0.190), (0.148, 0.168, 0.106)), ((0, 0.100, -0.010), (0.108, 0.080, 0.076))])
    f = 27.0
    q = P * f
    i = np.floor(q)
    best, c2 = np.full(len(P), 9.0, F), np.zeros((len(P), 3), F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + np.array([dx, dy, dz])
                c = j + 0.5 + 0.55 * (np.stack([s._hash(j + k * 31) for k in (1, 2, 3)], -1) - 0.5)
                r = s.norm(q - c)
                k = r < best
                best, c2 = np.where(k, r, best), np.where(k[:, None], c, c2)
    v = (q - c2)
    curl = np.sin(np.arctan2(v[:, 0] + 0.4 * v[:, 1], v[:, 2] - 0.4 * v[:, 1]) + best * 9.5)
    lump = np.clip(1 - best / 0.80, 0, 1)
    d = d - (0.0030 + 0.0120 * top) * np.sqrt(lump) - 0.0012 * curl * (0.4 + 0.6 * top)
    d = np.minimum(d, s.ell(P, (0, 0.036, 0.086), (0.1675, 0.2015, 0.1825)))
    d = s.smax(d, line - z, 0.022)
    return dict(hair=d, _part=np.clip(0.75 * s.step(0.30, 0.0, lump) + 0.35 * s.step(0.0, -0.9, curl), 0, 1) * (0.35 + 0.65 * top), _fade=s.step(0.10, -0.01, z - 0.1 * (y < 0)))


def paint_h2(P, N, L, f):
    c = fc.paint_hair(P, N, L, f, H2, (120, 120, 120))
    return lk.over(c, lk.mix(lk.hexa(lk.SKIN["p2"][1]), lk.hexa(H2[1]), F(0.62)), 0.75 * L["_fade"])


HEAD2 = dict(
    skull=((0, 0.036, 0.086), (0.162, 0.198, 0.178)), face=((0, -0.052, -0.022), (0.138, 0.144, 0.156)), jaw=((0, -0.048, -0.134), (0.118, 0.118, 0.078)), forehead=((0, -0.060, 0.112), (0.110, 0.116, 0.078)),
    angle=(0.116, 0.008, -0.112), side=(0.118, 0.022, -0.046), chin=((0, -0.148, -0.192), (0.044, 0.040, 0.034)), line=0.022, cheek=((0.092, -0.128, -0.040), (0.048, 0.047, 0.036)), cheek_k=0.045, muzzle=((0, -0.150, -0.112), (0.076, 0.054, 0.052)), neck=(0.082, 0.094), ridge=(0.002, 0.013),
    nose=dict(pts=((0, -0.156, 0.052), (0, -0.174, 0.014), (0, -0.200, -0.024), (0, -0.214, -0.050)), r=(0.0155, 0.0180, 0.0235, 0.0285), wing=((0.0350, -0.186, -0.055), (0.0215, 0.0240, 0.0185)), hole=((0.0205, -0.204, -0.0770), (0.0080, 0.0110, 0.0062))),
    eye=((0.069, -0.140, 0.022), 0.0415), lids=(27, 21), tilt=0.0, mouth=dict(wide=0.072, z=-0.124, smile=0.024, gap=0.0040, deep=0.10, tall=0.030, power=2.0), lips=(0.0135, 0.0165, 0.0110), fold=(((0.042, -0.064), (0.068, -0.078), (0.090, -0.096)), 0.0014),
    brow=((7, 0.087, 0.0066), (17, 0.096, 0.0088), (31, 0.096, 0.0076), (46, 0.074, 0.0030)), brow_tone=("#100b0a", "#3c2e28"), iris=("#f8f0e4", "#5a3620", "#1c0f08", "#9a6638", 35, 16), lash=("#0e0808", 5.5), rim="#4e2a20",
    lipcol=("#74402f", "#b87860"), blush=0.30, pink=("#9a5e42", "#4c2a1c"), lined=0.6, tone=H2, hair=hair2, paint_hair=paint_h2, hair_box=((-0.24, -0.26, -0.16), (0.24, 0.28, 0.35)), hair_h=0.0038)


# ---------------------------------------------------------------- p3, the bard's player
H3 = ("#7a2e0e", "#d0662a", "#f8ac62")


def _falls():
    out = []
    for sg in (-1, 1):
        out += [[(sg * 0.016 - 0.030, -0.130, 0.238, 0.020), (sg * 0.090 - 0.010, -0.150, 0.194, 0.030), (sg * 0.156, -0.104, 0.072, 0.034), (sg * 0.168, -0.080, -0.090, 0.040), (sg * 0.182, -0.096, -0.250, 0.044), (sg * 0.160, -0.128, -0.400, 0.034), (sg * 0.146, -0.140, -0.500, 0.009)],
                [(sg * 0.026 - 0.024, -0.060, 0.268, 0.026), (sg * 0.136, -0.066, 0.196, 0.040), (sg * 0.184, -0.020, 0.040, 0.044), (sg * 0.196, 0.010, -0.140, 0.050), (sg * 0.214, -0.010, -0.310, 0.046), (sg * 0.196, -0.040, -0.450, 0.012)],
                [(sg * 0.030, 0.030, 0.276, 0.030), (sg * 0.138, 0.050, 0.204, 0.046), (sg * 0.180, 0.084, 0.030, 0.050), (sg * 0.174, 0.110, -0.170, 0.054), (sg * 0.186, 0.110, -0.340, 0.046), (sg * 0.164, 0.110, -0.480, 0.012)],
                [(sg * 0.024, 0.090, 0.262, 0.034), (sg * 0.092, 0.154, 0.186, 0.050), (sg * 0.108, 0.200, 0.010, 0.056), (sg * 0.102, 0.206, -0.190, 0.058), (sg * 0.112, 0.196, -0.370, 0.050), (sg * 0.092, 0.190, -0.520, 0.012)]]
    out.append([(0.000, 0.110, 0.254, 0.036), (0.010, 0.208, 0.160, 0.054), (0.002, 0.234, -0.020, 0.060), (0.012, 0.228, -0.230, 0.062), (0.000, 0.212, -0.420, 0.050), (0.010, 0.206, -0.560, 0.012)])
    return out


MOP3 = _falls()


def hair3(P):
    low = s.step(0.06, -0.20, P[:, 2])
    P = P + np.stack([0.018 * low * np.sin(P[:, 2] * 26 + 0.9 * np.sign(P[:, 0]) + 7 * P[:, 1]), 0.013 * low * np.cos(P[:, 2] * 24 + 8 * P[:, 0]), 0 * low], 1).astype(F)
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.174 - 0.150 * s.step(0.074, 0.150, ax), 0.050 - 0.24 * s.step(0.020, 0.085, y))
    b = fo.crop(P, [((0, 0.040, 0.092), (0.180, 0.208, 0.188)), ((0, 0.110, -0.050), (0.128, 0.098, 0.130))])
    b = s.smax(b, line - z, 0.030)
    d, near, u, i = fc.locks(P, MOP3, 0.044, n=16)
    st = fc.strands(P, u, i, 13)
    big = np.sin(u * 4.6 + i * 1.7 + 0.9 * s.noise(P, 6))
    d = s.smin(d - 0.0046 * big - 0.0008 * st, b, 0.020)
    return dict(hair=d, _part=s.step(-0.2, -0.95, st) * 0.14 + 0.42 * s.step(-0.45, -1.0, big))


HEAD3 = dict(
    skull=((0, 0.034, 0.088), (0.166, 0.198, 0.178)), face=((0, -0.054, -0.010), (0.144, 0.142, 0.140)), jaw=((0, -0.056, -0.118), (0.108, 0.110, 0.070)), forehead=((0, -0.062, 0.110), (0.114, 0.114, 0.076)),
    angle=(0.106, 0.000, -0.090), side=(0.116, 0.022, -0.036), chin=((0, -0.146, -0.172), (0.034, 0.035, 0.032)), line=0.018, cheek=((0.096, -0.128, -0.046), (0.051, 0.048, 0.041)), cheek_k=0.058, muzzle=((0, -0.142, -0.102), (0.062, 0.049, 0.045)), neck=(0.068, 0.080), ridge=(0.006, 0.010),
    nose=dict(pts=((0, -0.152, 0.048), (0, -0.168, 0.012), (0, -0.192, -0.020), (0, -0.212, -0.036)), r=(0.0110, 0.0125, 0.0160, 0.0190), wing=((0.0205, -0.184, -0.045), (0.0135, 0.0200, 0.0130)), hole=((0.0125, -0.203, -0.0570), (0.0054, 0.0092, 0.0050))),
    eye=((0.069, -0.137, 0.022), 0.0440), lids=(29, 20), mound=1.17, tall=0.80, tilt=2.0, mouth=dict(wide=0.062, z=-0.108, smile=0.030, gap=0.0036, deep=0.10, tall=0.027, power=1.8), lips=(0.0086, 0.0114, 0.0080), fold=(((0.034, -0.058), (0.056, -0.070), (0.076, -0.086)), 0.0006),
    ear=dict(fo.BASE["ear"], line=((0.120, 0.010, -0.056), (0.134, 0.020, -0.022), (0.142, 0.030, 0.014), (0.144, 0.036, 0.048)), wa=(0.024, 0.036, 0.049, 0.052, 0.032)),
    brow=((8, 0.094, 0.0046), (18, 0.104, 0.0062), (32, 0.104, 0.0052), (46, 0.084, 0.0020)), brow_thick=0.0034, brow_tone=("#9a4a1c", "#e08c4a"), iris=("#fdf8f0", "#4a8a7a", "#1e4a44", "#a4d8b8", 34, 15), lash=("#4a2210", 7.0), rim="#c07864",
    lipcol=("#c8605a", "#f2a496"), blush=0.62, freckles=("#cc8458", -0.034), pink=("#eea08a", "#b0604c"), lined=0.4, tone=H3, hair=hair3, hair_box=((-0.30, -0.28, -0.62), (0.30, 0.34, 0.36)), hair_h=0.0056)


# ---------------------------------------------------------------- p4, the fighter's player
H4 = ("#140d0a", "#3a281e", "#7a5a44")
CROP = [[(x0 * 0.7 + 0.03, 0.020, 0.262, 0.024), (x0, -0.090, 0.250, 0.030), (x0 * 1.06 - 0.018, -0.160, 0.214 - 0.7 * x0 * x0, 0.022), (x0 * 1.04 - 0.040, -0.182, 0.172 - 0.6 * x0 * x0, 0.006)] for x0 in (-0.104, -0.062, -0.020, 0.024, 0.068, 0.108)]


def hair4(P):
    """A short thick crop pushed forward and a little to one side, close at the sides."""
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.166 - 0.112 * s.step(0.118, 0.146, ax), 0.054 - 0.130 * s.step(0.020, 0.085, y) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, y))
    d = fo.crop(P, [((0, 0.036, 0.094), (0.181, 0.207, 0.188)), ((0.004, -0.020, 0.196), (0.140, 0.150, 0.092)), ((0, 0.100, -0.006), (0.116, 0.080, 0.080))])
    d, part = fo.combed(P, d, (0, 0.040, 0.060), (-0.10, 0.44, 0.88), 44, 0.0056, 2.8, 1.0, 0.985, 21, 4)
    d = np.minimum(d, s.ell(P, (0, 0.036, 0.088), (0.1765, 0.2045, 0.1855)))
    d = s.smax(d, line - z, 0.024)
    c, near, u, i = fc.locks(P, CROP, 0.012, n=12)
    st = fc.strands(P, u, i, 9)
    part = np.where(near < d, s.step(-0.2, -0.95, st) * 0.25 + 0.4 * np.exp(-(np.maximum(0.93 - np.abs(u), 0) / 0.10) ** 2), part)
    return dict(hair=s.smin(d, c - 0.0007 * st, 0.012), _part=0.7 * part)


HEAD4 = dict(
    skull=((0, 0.034, 0.084), (0.172, 0.200, 0.178)), face=((0, -0.050, -0.026), (0.152, 0.146, 0.158)), jaw=((0, -0.044, -0.138), (0.140, 0.124, 0.084)), forehead=((0, -0.060, 0.108), (0.118, 0.116, 0.074)),
    angle=(0.140, 0.012, -0.122), side=(0.134, 0.024, -0.046), chin=((0, -0.150, -0.198), (0.056, 0.044, 0.038)), line=0.029, cheek=((0.100, -0.126, -0.046), (0.052, 0.049, 0.040)), cheek_k=0.050, muzzle=((0, -0.146, -0.114), (0.078, 0.054, 0.052)), neck=(0.112, 0.124), ridge=(0.0, 0.016),
    nose=dict(pts=((0, -0.160, 0.052), (0, -0.186, 0.012), (0, -0.212, -0.030), (0, -0.224, -0.058)), r=(0.0170, 0.0210, 0.0255, 0.0300), wing=((0.0335, -0.196, -0.063), (0.0215, 0.0265, 0.0195)), hole=((0.0200, -0.214, -0.0865), (0.0080, 0.0120, 0.0066))),
    eye=((0.072, -0.140, 0.022), 0.0390), lids=(24, 21), tilt=3.0, mouth=dict(wide=0.078, z=-0.128, smile=0.026, gap=0.0036, deep=0.10, tall=0.030, power=2.0), lips=(0.0108, 0.0138, 0.0090), fold=(((0.042, -0.068), (0.070, -0.084), (0.094, -0.104)), 0.0022),
    ear=dict(fo.BASE["ear"], line=((0.140, 0.010, -0.066), (0.154, 0.020, -0.028), (0.161, 0.030, 0.012), (0.162, 0.036, 0.052)), box=((0.10, -0.05, -0.10), (0.25, 0.12, 0.10))),
    brow=((6, 0.085, 0.0084), (17, 0.094, 0.0112), (31, 0.094, 0.0098), (46, 0.074, 0.0038)), brow_thick=0.0048, brow_tone=("#1a100c", "#54382a"), iris=("#faf2e6", "#7a4c28", "#2e1a0c", "#c08c50", 34, 15), lash=("#1c100c", 4.5), rim="#7a4430",
    lipcol=("#94543f", "#cc8a70"), blush=0.38, pink=("#c07a58", "#6e3c28"), lined=1.0, stubble=0.42, tone=H4, hair=hair4, hair_box=((-0.25, -0.26, -0.17), (0.25, 0.29, 0.35)), hair_h=0.0043)


# ---------------------------------------------------------------- what they wear
def dress(who):
    k, wide, deep, bust, neck = dict(p1=(0.86, 0.88, 0.92, 1.0, (0.050, 0.050, 0.030)), p2=(0.94, 0.94, 0.94, 0.0, (0.072, 0.070, 0.056)), p3=(0.86, 0.90, 0.94, 1.05, (0.066, 0.066, 0.062)), p4=(1.18, 1.16, 1.14, 0.0, (0.082, 0.078, 0.060)))[who]
    trunk, sleeve_, line = fo.seated(k, wide, deep, bust, neck)
    top, rib = dict(p1=("crim", "crim_r"), p2=("saff", "navy"), p3=("card", "card_r"), p4=("purp", "purp_d"))[who]
    yf = fc.surface(lambda Q: trunk(Q, 0.0), [(0.0, z) for z in np.linspace(0.46, 0.86, 41)], -0.30, 0.10)
    front = lambda z: np.interp(z, np.linspace(0.46, 0.86, 41), yf).astype(F)                  # noqa: E731

    def body(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ax, a = np.abs(x), np.arctan2(x, -y)
        d = trunk(P)
        L = {}
        if who == "p1":                                                                       # a fitted knit with a soft black roll neck
            L[top] = d
            r1 = np.hypot(np.hypot(x / 1.0, (y + 0.004) / 0.96) - 0.0560, (z - 0.884 - 0.10 * y) / 1.25) - 0.0160
            r2 = np.hypot(np.hypot(x / 1.0, (y + 0.004) / 0.96) - 0.0500, (z - 0.908 - 0.10 * y) / 1.10) - 0.0125
            L["inkc"] = s.smin(r1, r2, 0.006) - 0.0011 * np.sin(a * 30)
        if who == "p2":
            L[top] = d
            c = np.hypot(np.hypot(x / 1.04, (y + 0.010) / 1.0) - 0.0710, (z - 0.866 - 0.24 * y) / 1.1) - 0.0115
            L[rib] = c - 0.0009 * np.sin(a * 34)
        if who == "p3":
            e = np.where(y < 0, ax - 0.026 - 0.052 * s.step(0.62, 0.84, z), F(1))
            ca = s.smax(d - 0.0085, -e, 0.005)
            L[top] = s.smax(ca, -(d + 0.002), 0.003)
            pl = np.hypot(np.where(y < 0, e - 0.004, F(1)), np.maximum(np.abs(d - 0.0075) - 0.004, 0)) - 0.0085          # the knitted band down its front
            L[rib] = np.maximum(pl, 0.460 - z)
            L["cream"] = np.maximum(d, np.where(y < 0.0, ax - 0.095, F(1)))
            sc, u = s.tube(P, [(0.010, 0.074, 0.884), (0.066, 0.046, 0.892), (0.084, -0.012, 0.884), (0.052, -0.070, 0.862), (-0.010, -0.092, 0.846), (-0.066, -0.058, 0.862), (-0.084, 0.004, 0.888), (-0.052, 0.058, 0.896), (0.010, 0.074, 0.890)], [0.027] * 9, 34)
            kn = s.ell(P, (0.022, -0.108, 0.830), (0.027, 0.022, 0.026))
            t1 = s.box(np.stack([x - 0.034 - 0.06 * (0.80 - z), y - front(z) + 0.019, z - 0.755], 1), (0, 0, 0), (0.0215, 0.0065, 0.070), 0.006)
            t2 = s.box(np.stack([x + 0.004 + 0.10 * (0.80 - z), y - front(z) + 0.017, z - 0.772], 1), (0, 0, 0), (0.0200, 0.0060, 0.054), 0.006)
            fo_ = 0.0026 * np.sin(a * 15 + z * 120)
            fr = np.minimum(t1, t2) - 0.0012 * np.sin(x * 460) * s.step(0.715, 0.695, z)
            L["blue"] = np.minimum(np.minimum(s.smin(sc - fo_, kn - fo_, 0.012), fr), 9)
            L["_fr"] = z
            bt = None
            for i in range(4):
                z0 = 0.500 + i * 0.062
                q = s.norm((P - A(-0.030 - 0.052 * float(s.step(0.62, 0.84, np.array([z0], F))[0]), float(front(z0)) - 0.0150, z0)) / A(1, 0.5, 1)) - 0.0066
                bt = q if bt is None else np.minimum(bt, q)
            L["gold"] = bt
        if who == "p4":
            e = np.where(y < 0, ax - 0.018 - 0.040 * s.step(0.70, 0.86, z), F(1))
            ja = s.smax(d - 0.0100, -e, 0.006)
            L[top] = ja                                          # solid down to the body: no second wall inside
            L["grey"] = np.maximum(d, np.where(y < 0.0, ax - 0.080, F(1)))
            co = np.hypot(np.hypot(x / 1.10, (y - 0.004) / 1.02) - 0.0860, (z - 0.872 - 0.20 * y) / 1.75) - 0.0135
            co = np.maximum(co, np.where(y < 0, 0.030 - ax, F(-1)))
            L[rib] = co - 0.0010 * np.sin(a * 36)
            zp = np.where(y < 0, np.hypot(e - 0.003, np.maximum(np.abs(d - 0.0100) - 0.002, 0)) - 0.0038, F(1))
            L["gold"] = np.maximum(np.maximum(zp, 0.460 - z), z - 0.850) - 0.0006 * np.sin(z * 700)
            pk = s.box(np.stack([ax - 0.110, y - front(z) * 0 + 0.0, z - 0.560], 1), (0, 0, 0), (0.0045, 1.0, 0.030), 0.002)
            L["_pocket"] = np.where(y < 0, pk + 0.0, F(1))
        L["_e"] = np.where(y < 0, ax, F(1))
        return L

    def arm(P):
        d, cf, u, rb, t = sleeve_(P)
        return {top: d, rib: cf, "_u": u, "_rib": rb}

    world = lambda P: np.minimum(s.least(body(P)), s.least(arm(P))).astype(F)                  # noqa: E731

    def one(kn, p, n, o, b, g):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        if kn == "gold":
            return gb.metal(p, n, o, b, "gold")
        q = gb.cloth(p, n, o, b, kn, 16, 1500, 2, 0.11, 0.5)
        try:
            u = g("_u")
        except KeyError:
            u = None
        if kn == rib and u is not None:
            q = lk.glaze(q, lk.CLOTH[rib][0], 0.35 * s.step(0.0, -0.8, g("_rib")))
        if kn in ("crim", "card"):                                                             # knitted: rows of small stitches
            v = np.abs(np.mod(z * 95 + 0.5 * np.abs(np.mod((x if u is None else u * 0.55) * 70, 1.0) - 0.5), 1.0) - 0.5) * 2
            q = lk.over(q, lk.CLOTH[kn][0], 0.22 * s.step(0.35, 0.0, v))
            q = lk.over(q, lk.CLOTH[kn][2], 0.10 * s.step(0.7, 1.0, v))
        if who == "p2" and kn == "saff":
            band = z if u is None else None
            navy = lk.body(lk.CLOTH["navy"], p, n, o, b, 16, 0.10, up=0.14)
            if u is None:
                q = lk.mix(q, navy, s.step(0.0230, 0.0215, np.abs(z - 0.738)))
                q = lk.over(q, "#fbeec4", 0.92 * s.step(0.0042, 0.0030, np.abs(np.abs(z - 0.738) - 0.0285)))
            else:
                q = lk.mix(q, navy, s.step(0.030, 0.027, np.abs(u - 0.30)))
                q = lk.over(q, "#fbeec4", 0.92 * s.step(0.0062, 0.0045, np.abs(np.abs(u - 0.30) - 0.0385)))
            del band
        if who == "p1" and kn == "crim" and u is None:                                         # a row of small black horns' points round the yoke
            a = np.arctan2(x, -y)
            t = np.abs(np.mod(a * 5.0 + 0.5, 1.0) - 0.5) * 2
            q = lk.over(q, "#2a2230", 0.90 * s.step(0.0014, -0.0010, np.abs(z - 0.806) - 0.0110 * (1 - t)) * (np.abs(x) < 0.16))
            q = lk.over(q, "#f0c0a0", 0.75 * s.step(0.0020, 0.0012, np.abs(z - 0.788)) * s.step(0.35, 0.6, t))
        if who == "p1" and kn == "crim" and u is not None:
            q = lk.over(q, "#2a2230", 0.90 * s.step(0.0130, 0.0110, np.abs(u - 0.845)))
        if kn == "blue":
            c = np.sin((x + z) * 150) * np.sin((x - z) * 150)
            q = lk.over(q, "#e8dcc0", 0.45 * s.step(0.72, 0.85, np.abs(np.sin((x * 0.7 + z) * 105))))
            q = lk.over(q, lk.CLOTH["blue"][0], 0.22 * s.step(0.2, 0.8, c))
        if kn == "cream" and u is None:
            q = lk.glaze(q, "#b8a88a", 0.7 * s.step(0.0012, 0.0004, np.abs(np.abs(x) - 0.0095)))
            for i in range(5):
                q = lk.over(q, "#a89470", 0.9 * s.step(0.0046, 0.0036, np.hypot(x, z - 0.510 - i * 0.062)))
        if who == "p4" and kn == "purp":
            if u is None:
                e = g("_pocket")
                q = lk.over(q, "#c79a3c", 0.9 * s.step(0.0022, 0.0010, np.abs(e)) * (y < -0.02))
                v = np.stack([x - 0.098, z - 0.742], 1)                                       # a small axe sewn on the breast, in gold thread
                hf = np.maximum(np.abs(v @ A(0.94, -0.34)) - 0.0020, np.abs(v @ A(0.34, 0.94)) - 0.024)
                w = np.stack([v @ A(0.94, -0.34), v @ A(0.34, 0.94) - 0.014], 1)
                bl = np.maximum(np.abs(w[:, 1]) - 0.0035 - 0.45 * np.abs(w[:, 0]), np.hypot(w[:, 0], w[:, 1]) - 0.0165)
                q = lk.over(q, "#f0c45c", 0.95 * s.step(0.0008, -0.0008, np.minimum(hf, bl)) * (y < -0.04))
            else:
                q = lk.over(q, "#c79a3c", 0.9 * s.step(0.0060, 0.0040, np.abs(np.abs(u - 0.78) - 0.016)))
        return q

    paint = lambda P, N, L, f: fo.painted(world, None, P, N, L, f, 0.075, 0.007, one)          # noqa: E731
    return trunk, body, arm, line, paint


TITLE = dict(p1="The warlock's player", p2="The monk's player", p3="The bard's player", p4="The fighter's player")
DONE = {}


def person(who):
    if who in DONE:
        return DONE[who]
    hd = fo.head(who, **dict(p1=HEAD1, p2=HEAD2, p3=HEAD3, p4=HEAD4)[who])
    trunk, body, arm, line, paint = dress(who)
    HANDS = dict(p1=0.068, p2=0.073, p3=0.067, p4=0.078)[who]
    wrist = A(line[4][0] * 0.90, -0.338, 0.784 + (0.002 if who == "p4" else 0))
    heads = dict(hd.HEADS)
    if who == "p1":
        heads["stud"] = (studs, lambda P, N, L, f: gb.metal(P, N, s.occlusion(f, P, N, 0.02), s.bend(f, P, 0.004), "gold"), (-0.17, -0.04, -0.12), (0.17, 0.03, -0.05), 0.0026)
    light = dict(skull=(2400, 2.5), lid_up=(90, 2.6), lid_low=(80, 2.6), eye=(130, 3.6), brow=(80, 2.2), teeth_up=(150, 1.6), teeth_low=(180, 1.6), ear=(170, 1.8), hair=(1500, 1.5), hand=(1180, 2.6), torso=(1150, 1.0), sleeve=(480, 1.0), stud=(120, 1.2))
    if who == "p3":
        light.update(hair=(1650, 1.3), torso=(1500, 1.0), hand=(1100, 2.6), skull=(2300, 2.5), ear=(110, 1.4))
    if who == "p2":
        light.update(hair=(1900, 1.3), torso=(900, 1.0))
    if who == "p4":
        light.update(torso=(1400, 1.0), hair=(1400, 1.5))

    def unseen(k, P):
        h = fo.head_unseen(hd, k, P, -0.012, -0.33)
        if h is not None:
            return h
        if k == "sleeve":
            return s.solid(body)(P) < -0.012
        if k == "torso":
            q = (P[:, 2] < 0.458) | (s.solid(arm)(P) < -0.014)
            if who == "p3":
                L = body(P)
                q = q | ((L["blue"] < -0.004) | (np.minimum(L["card"], L["card_r"]) < -0.004))
            return q
        return np.zeros(len(P), bool)

    def weights(k, P, near):
        w = fo.head_weights(hd, k, P, "neck", (-0.16, -0.36) if who == "p3" else None)
        if w:
            return w
        if k == "torso":
            return fo.trunk_weights(P)
        return fo.sleeve_weights(arm(P)["_u"])

    W = dict(p1=1.0, p2=1.0, p3=1.0, p4=1.12)[who]
    DONE[who] = SimpleNamespace(
        NAME=who, SLOT=None, HEAD_AT=HEAD_AT, HEAD=HEAD, WRIST=wrist, HAND=HANDS, HAND_R=HAND_R, EYE=hd.EYE, MOUTH=hd.MOUTH, HEADS=heads, HOOD=None,
        WORN=dict(torso=(body, paint, (-0.27 * W, -0.21 * W, 0.43), (0.27 * W, 0.20 * W, 0.95), 0.0040), sleeve=(arm, paint, (0.03, -0.37, 0.68), (0.34, 0.11, 0.92), 0.0036)),
        MIRRORED=hd.MIRRORED + ("hand", "sleeve"), LIGHT=light, OPEN=("hair", "torso", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "sleeve", "stud"),
        SHINE=dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, stud=0.35), SOFT=("hair", "brow"), SOFTEN=dict(hair=0.009) if who in ("p1", "p3") else {}, unseen=unseen, weights=weights,
        rig_bones=lambda: fo.seat_rig(line, wrist, HANDS, HAND_R), new_bones=lambda: fo.bones(who, hd, HEAD, HEAD_AT, wrist, HANDS, HAND_R))
    return DONE[who]
