"""The bard, smooth and painted: fair and freckled, ginger hair swept up off the forehead and a trimmed ginger beard, green
eyes, a cream shirt with full sleeves, a brown leather vest, brown hose and turned-down boots; the lute in front of him
and the quiver on his back, both where they hang today."""
import numpy as np

import face_v3 as fc
import folk_v3 as fo
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

NAME, SLOT = "bard", "party__bard"
HEAD_AT, HEAD = A(0, -0.012, 2.189), 0.92
WRIST, HAND = A(1.015, 0.0, 1.815), 0.166
HAIR = ("#6b2409", "#c9551d", "#f39a4c")
lk.SKIN["bard"], lk.WARM["bard"], lk.NAIL["bard"] = ("#d58d6c", "#f0bf9c", "#ffe8d4"), "#e07a5e", ("#cf9480", "#f6ccb8", "#fff4ea")
lk.HANDS["bard"] = hv.make(long=(0.88, 0.98, 0.90, 0.69), fat=((0.130, 0.117, 0.102, 0.083), (0.133, 0.120, 0.105, 0.085), (0.127, 0.114, 0.099, 0.081), (0.110, 0.098, 0.086, 0.071)))
lk.CLOTH.update(shirt=("#8f7f62", "#e6dabf", "#fffaf0"), vest=("#35190c", "#7a4526", "#b97a47"), hose=("#38241a", "#6d4b34", "#9c7352"), boot=("#22140d", "#4f3322", "#8a6040"), lute=("#6b3a16", "#c98a45", "#f3c582"),
                lute_d=("#341a0c", "#744425", "#a96e3f"), string=("#a89c80", "#efe6cf", "#ffffff"), fletch=("#6e200c", "#b9461a", "#e98048"), arrow=("#7a5a34", "#caa36a", "#f0d6a4"))


CURL = [[(-0.052, -0.140, 0.212, 0.018), (-0.030, -0.196, 0.226, 0.024), (0.004, -0.206, 0.192, 0.018), (0.018, -0.196, 0.166, 0.006)],                       # two that will not stay back
        [(0.040, -0.140, 0.216, 0.018), (0.062, -0.186, 0.224, 0.022), (0.090, -0.180, 0.190, 0.014), (0.096, -0.168, 0.168, 0.005)]]


def hair(P):
    """Swept up off the forehead and back over the ears, full on top, short at the nape."""
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.158 - 0.106 * s.step(0.100, 0.150, ax) - 0.010 * np.cos(P[:, 0] * 40), 0.056 - 0.154 * s.step(0.020, 0.085, y) + 0.045 * s.step(0.05, 0.13, ax) * s.step(0.03, 0.09, y))
    d = fo.crop(P, [((0, 0.040, 0.098), (0.188, 0.212, 0.198)), ((0.012, -0.076, 0.226), (0.126, 0.112, 0.074)), ((0.004, 0.030, 0.258), (0.130, 0.130, 0.052)), ((0, 0.112, -0.022), (0.118, 0.080, 0.080))])
    d, part = fo.combed(P, d, (0, 0.0, 0.0375), (0.02, 0.330, -0.255), 24, 0.0130, 1.5, 0.9, 0.95, 2)
    d = np.minimum(d, s.ell(P, (0, 0.036, 0.088), (0.173, 0.211, 0.189)))                     # never down to the skin
    d = s.smax(d, line - z, 0.020)
    c, near, u, i = fc.locks(P, CURL, 0.010)
    st = fc.strands(P, u, i, 8)
    part = np.where(near < d, s.step(-0.2, -0.95, st) * 0.3, part)
    return dict(hair=s.smin(d, c - 0.0007 * st, 0.012), _part=0.75 * part)


def _beard():
    out = []
    for a in np.linspace(0, 1, 9):
        g = np.radians(5 + 86 * a)
        x, y, z, d = 0.114 * np.sin(g), -0.034 - 0.136 * np.cos(g), -0.166 + 0.074 * a ** 1.5, 0.112 * (1 - a) ** 1.3 + 0.030
        out.append([(x * 0.96, y + 0.010, z + 0.016, 0.012), (x * 1.00, y - 0.010, z - d * 0.40, 0.0200), (x * 0.70, y - 0.010 * (1 - a), z - d, 0.0080)])
    out.append([(0.030, -0.128, -0.180, 0.026), (0.020, -0.142, -0.226, 0.022), (0.006, -0.152, -0.256, 0.010)])
    return out


HD = fo.head(
    "bard", skull=((0, 0.035, 0.085), (0.166, 0.204, 0.182)), face=((0, -0.052, -0.026), (0.134, 0.146, 0.162)), jaw=((0, -0.048, -0.138), (0.114, 0.120, 0.080)), forehead=((0, -0.060, 0.112), (0.110, 0.118, 0.074)),
    angle=(0.116, 0.008, -0.122), side=(0.120, 0.022, -0.050), chin=((0, -0.156, -0.200), (0.044, 0.042, 0.040)), line=0.023, cheek=((0.092, -0.128, -0.030), (0.046, 0.047, 0.032)), cheek_k=0.045,
    nose=dict(pts=((0, -0.164, 0.054), (0, -0.196, 0.016), (0, -0.226, -0.028), (0, -0.236, -0.058)), r=(0.0140, 0.0165, 0.0190, 0.0215), wing=((0.0225, -0.204, -0.063), (0.0155, 0.0240, 0.0155)), hole=((0.0140, -0.222, -0.0805), (0.0060, 0.0115, 0.0058))),
    eye=((0.068, -0.142, 0.022), 0.0400), lids=(27, 19), tilt=4.0, mouth=dict(wide=0.074, z=-0.124, smile=0.034, gap=0.0040, deep=0.10, tall=0.028, power=1.9), lips=(0.0090, 0.0120, 0.0085),
    brow=((7, 0.090, 0.0062), (17, 0.099, 0.0085), (31, 0.099, 0.0074), (46, 0.077, 0.0028)), brow_tone=("#8a3a12", "#e0823c"), iris=("#fdf6ea", "#3f8a55", "#1c4a2c", "#8fcf86", 33, 15), lash=("#4a2412", 4.5), rim="#b86a52",
    lipcol=("#c4705c", "#efa88e"), blush=0.50, freckles=("#c08058", -0.034), tone=HAIR, hair=hair, hair_box=((-0.25, -0.28, -0.18), (0.25, 0.30, 0.37)), beard=_beard(), cheeks=((0.110, -0.046), (0.040, -0.052), (-0.030, -0.062), (-0.078, -0.090), (-0.108, -0.134), (-0.132, -0.190), (-0.165, -0.300), (-0.300, -0.400)),
    tash=[[(0.005, -0.218, -0.0930, 0.0070), (0.030, -0.216, -0.0980, 0.0115), (0.062, -0.194, -0.1000, 0.0115), (0.092, -0.172, -0.0960, 0.0065), (0.106, -0.166, -0.0800, 0.0020)]])
EYE, MOUTH, HEADS = HD.EYE, HD.MOUTH, HD.HEADS

# ---------------------------------------------------------------- the body (the rig's own units)
LUTE_A, LUTE_N = s.unit(A(0.7235, -0.0127, 0.6902)), A(-0.02, -0.995, 0.02)
LUTE_N = s.unit(LUTE_N - LUTE_A * (LUTE_N @ LUTE_A))
LUTE_R = np.stack([LUTE_A, np.cross(LUTE_N, LUTE_A), LUTE_N]).astype(F)                        # along the neck, across, out of the face
ROSE = A(-0.0207, -0.3828, 1.2530)
Q_AT, Q_WAY = A(-0.1172, 0.172, 1.5973), s.unit(A(0.4747, 0.1489, 0.8675))


def trunk(P):
    X = s.mirror(P)
    d = s.ell(X, (0, 0.0, 1.690), (0.240, 0.152, 0.205))
    d = s.smin(d, s.ell(X, (0.110, -0.060, 1.690), (0.110, 0.092, 0.095)), 0.05)
    d = s.smin(d, s.ell(X, (0, 0.0, 1.400), (0.202, 0.140, 0.200)), 0.12)
    d = s.smin(d, s.ell(X, (0, 0.004, 1.140), (0.218, 0.158, 0.130)), 0.10)
    d = s.smin(d, s.ell(X, (0.236, 0.0, 1.802), (0.086, 0.082, 0.078)), 0.06)
    return s.smin(d, s.cone(X, (0, 0.012, 1.86), (0, 0.010, 1.98), 0.105, 0.088), 0.05)


def shirt(P):
    """Cream linen: open at the throat, full in the sleeve and gathered into the cuff."""
    X = s.mirror(P)
    x, z = X[:, 0], P[:, 2]
    a = np.arctan2(P[:, 0], -P[:, 1])
    t = trunk(P) - 0.016 - 0.0045 * np.sin(a * 11 + 6 * z + 2.5 * s.noise(P, 6)) * s.step(1.75, 1.55, z)
    sl, u = s.tube(X, [(0.225, 0.0, 1.812), (0.400, 0.004, 1.806), (0.560, 0.010, 1.796), (0.690, 0.012, 1.788), (0.785, 0.004, 1.800), (0.842, 0.0, 1.814), (0.885, 0.0, 1.815)], [0.092, 0.100, 0.102, 0.112, 0.106, 0.070, 0.050], 28)
    al = np.arctan2(P[:, 1], z - 1.81)
    sl = sl - 0.0075 * np.sin(al * 7 + 2.6 * s.noise(P, 7)) * (s.step(0.66, 0.78, x) * s.step(0.850, 0.815, x) + 0.4 * s.step(0.42, 0.28, x)) - 0.0060 * np.sin(x * 62 + 2.0 * np.sin(al) + 3 * s.noise(P, 6)) * np.exp(-((x - 0.63) / 0.10) ** 2)
    d = s.smin(t, sl, 0.045)
    v = np.maximum(P[:, 1] - 0.02, np.abs(P[:, 0]) - 0.050 * s.step(1.64, 1.90, z) - 0.002)              # the slit of the neck
    d = s.smax(d, -np.maximum(v, 1.660 - z), 0.012)
    d = s.smax(d, z - 1.925 + 0.10 * P[:, 1], 0.010)
    ax = np.abs(P[:, 0])
    co = s.box(np.stack([(ax - 0.092) * 0.86 + (z - 1.905) * 0.34, P[:, 1] + 0.098 - 0.30 * (ax - 0.06), (z - 1.905) * 0.94 - (ax - 0.092) * 0.25], 1), (0, 0, 0), (0.052, 0.0095, 0.034), 0.008)          # a soft collar, open
    nb = s.torus(P, (0, 0.010, 1.918), 0.104, 0.0190, s.rot((1, 0, 0), 8), 1.5)
    nb = np.maximum(nb, 0.045 - ax * (P[:, 1] < 0))
    d = np.minimum(np.minimum(d, co), nb)
    return dict(shirt=np.maximum(np.maximum(d, 1.13 - z), x - 0.880), _v=v, _z=z)


def skin_(P):
    """What the open shirt shows, and the forearm between sleeve and cuff."""
    n = np.maximum(trunk(P) - 0.004, np.maximum(np.abs(P[:, 0]) - 0.13, np.maximum(1.62 - P[:, 2], P[:, 2] - 1.985)))
    return dict(skin=n)


def vest(P):
    X = s.mirror(P)
    ax, z = X[:, 0], P[:, 2]
    o = trunk(P) - 0.036
    gape = 0.030 + 0.125 * s.step(1.36, 1.78, z)
    e = np.where(P[:, 1] < 0.03, ax - gape, F(1))
    hole = s.norm((X - A(0.300, 0.0, 1.800)) / A(0.80, 1, 1.12)) - 0.105
    neck = s.norm((P - A(0, 0.0, 1.965)) / A(1.0, 1.0, 0.72)) - 0.158
    hem = z - 1.148 - 0.020 * np.cos(P[:, 0] * 14) * (P[:, 1] < 0)
    d = s.smax(np.abs(o + 0.006) - 0.012, np.maximum(np.maximum(-e, -hole), np.maximum(-neck, -hem)), 0.007)
    k = None
    for i in range(4):                                                                         # four buttons on his left side
        zz = 1.222 + i * 0.052
        bx = 0.030 + 0.125 * float(s.step(1.36, 1.78, np.array([zz], F))[0]) + 0.022
        q = np.sqrt((P[:, 0] - bx) ** 2 + (z - zz) ** 2 + ((o - 0.006) / 0.6) ** 2 + 1e-9) - 0.0150 + np.where(P[:, 1] < 0, 0, F(1))      # sewn to the cloth, wherever it runs
        k = q if k is None else np.minimum(k, q)
    sw = Q_WAY                                                                               # the quiver's strap, over his right shoulder
    n = s.unit(np.cross(sw, A(0, 1, 0)))
    st = s.smax(np.abs(trunk(P) - 0.052) - 0.008, np.abs((P - A(0.02, 0, 1.60)) @ s.unit(A(0.80, 0, 0.60))) - 0.026, 0.005)
    st = np.maximum(st, np.maximum(1.27 - z, -(P[:, 0] + 0.225)))
    return dict(vest=d, brass=k, strap=st, _e=e, _hole=hole, _hem=hem, _z=z, _n=(P - A(0.02, 0, 1.60)) @ s.unit(A(0.80, 0, 0.60)), _l=P @ s.unit(A(-0.60, 0, 0.80)), _o=o)


def belt(P):
    d, e = fo.ring_(P, (0, 0.004), (0.262, 0.202), 1.200, 0.034, 0.015)
    q = s.local(P, (0, -0.216, 1.200))
    b = s.smax(s.box(q, (0, 0, 0), (0.044, 0.011, 0.039), 0.008), -s.box(q, (0, 0, 0), (0.027, 0.05, 0.022), 0.005), 0.004)
    b = np.minimum(b, s.cone(q, (-0.032, -0.009, 0), (0.034, -0.012, 0), 0.0065, 0.0055))
    return dict(boot=d, brass=b, _z=P[:, 2] - 1.200, _a=np.arctan2(P[:, 0], -P[:, 1]))


def hose(P):
    X = s.mirror(P)
    d = s.smin(s.ell(X, (0, 0.006, 1.120), (0.226, 0.170, 0.130)), fo.lower(X, 0.141, 0, 0, [0.140, 0.122, 0.094, 0.100, 0.080, 0.070]), 0.05)
    al = np.arctan2(X[:, 0] - 0.141, -P[:, 1])
    z = P[:, 2]
    d = d - 0.0040 * np.sin(z * 70 + 2 * np.sin(al) + 3 * s.noise(P, 6)) * (np.exp(-((z - 0.66) / 0.07) ** 2) + 0.8 * np.exp(-((z - 1.02) / 0.06) ** 2) + 0.15)
    return dict(hose=np.maximum(np.maximum(d, z - 1.215), 0.50 - z), _al=al)


def boot(P):
    X = s.mirror(P)
    z = P[:, 2]
    leg = fo.lower(X, 0.141, 0, 0, [0.140, 0.120, 0.112, 0.117, 0.088, 0.080]) - 0.004
    al = np.arctan2(X[:, 0] - 0.141, -P[:, 1])
    leg = leg - 0.0060 * np.sin(z * 62 + 1.4 * al + 2.4 * s.noise(P, 6)) * np.exp(-((z - 0.200) / 0.075) ** 2)       # they sag at the ankle
    ft, so = fo.shoe(X, 0.141, 0.200, 0.086, 0.082)
    d = s.smin(np.maximum(leg, z - 0.535), ft, 0.04)
    t = s.smax(np.abs(leg - 0.016 - 0.012 * s.step(0.46, 0.54, z)) - 0.012, np.abs(z - 0.505) - 0.048 - 0.008 * np.cos(al), 0.010)       # turned down at the top
    st = s.smax(np.abs(leg - 0.006) - 0.006, np.abs(z - 0.155 - 0.02 * np.cos(al)) - 0.015, 0.005)
    return dict(boot=d, vest=t, strap=st, sole=so, _t=z - 0.459 + 0.008 * np.cos(al), _al=al)


def cuff(P):
    X = s.mirror(P)
    x = X[:, 0]
    rho, al = np.hypot(P[:, 1], P[:, 2] - 1.815), np.arctan2(P[:, 1], P[:, 2] - 1.815)
    r = np.interp(x, (0.85, 0.90, 0.985), (0.072, 0.064, 0.052)).astype(F)
    o = rho - r
    d = s.smax(np.abs(o) - 0.0095, np.abs(x - 0.918) - 0.066, 0.008)
    for x0 in (0.856, 0.980):
        d = s.smin(d, np.hypot(o - 0.004, x - x0) - 0.0095, 0.006)
    return dict(vest=d, _x=np.abs(x - 0.918), _al2=al)


def lute(P):
    """A small lute: a ribbed bowl, a pale face with a cut rose, five strings, a neck with frets and a bent peg box."""
    q = (P - ROSE) @ LUTE_R.T
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    pear = s.smin(s.ell(q, (-0.045, 0, -0.004), (0.176, 0.150, 0.110)), s.ell(q, (0.120, 0, -0.004), (0.110, 0.080, 0.075)), 0.09)
    rib = np.arctan2(y, -(z - 0.02))
    bowl = s.smax(pear - 0.0020 * np.abs(np.sin(rib * 5.5)), z + 0.002, 0.004)
    face_ = s.smax(pear - 0.004, np.abs(z - 0.001) - 0.0055, 0.003)
    rose = s.smax(np.hypot(x, y) - 0.037, np.abs(z - 0.006) - 0.004, 0.002)
    brg = s.box(q, (-0.128, 0, 0.011), (0.009, 0.052, 0.007), 0.003)
    neck = s.smax(s.box(q, (0.385, 0, -0.006), (0.190, 0.0225, 0.016), 0.010), z - 0.0065, 0.003)
    pg = np.array(((0.80, 0, -0.60), (0, 1, 0), (0.60, 0, 0.80)), F)
    h = s.local(q, (0.602, 0, -0.045), pg)
    head_ = s.box(h, (0, 0, 0), (0.062, 0.0240, 0.013), 0.007)
    pegs = None
    for i in range(3):
        for sg in (-1, 1):
            e = s.cone(h, (-0.032 + i * 0.030, sg * 0.018, 0), (-0.032 + i * 0.030, sg * 0.050, 0), 0.0045, 0.0085)
            pegs = e if pegs is None else np.minimum(pegs, e)
    st = None
    for i in range(5):
        u = (i - 2)
        e = s.cone(q, (-0.128, u * 0.0165, 0.0185), (0.565, u * 0.0070, 0.0120), 0.0022, 0.0018)
        st = e if st is None else np.minimum(st, e)
    return dict(lute=face_, lute_d=np.minimum(np.minimum(bowl, head_), np.minimum(neck, brg)), ink=rose, string=st, boot=pegs, _x=x, _y=y, _r=np.hypot(x, y), _rib=np.abs(np.sin(rib * 5.5)), _z=z)


def quiver(P):
    fr = s.frame(Q_WAY, (0, 1, 0))
    q = (P - Q_AT) @ fr.T
    x, rho, al = q[:, 0], np.hypot(q[:, 1], q[:, 2]), np.arctan2(q[:, 2], q[:, 1])
    r = 0.050 + 0.024 * (x + 0.25)
    d = s.smax(np.abs(rho - r) - 0.0075, np.abs(x) - 0.250, 0.006)
    d = np.minimum(d, s.ell(q, (-0.246, 0, 0), (0.024, 0.050, 0.050)))
    for x0 in (-0.215, 0.225):
        d = s.smin(d, np.hypot(rho - r - 0.003, x - x0) - 0.0115, 0.006)
    sh, fl = None, None
    for i, (a, b, l) in enumerate(((0.020, 0.010, 0.395), (-0.022, 0.012, 0.425), (0.002, -0.024, 0.455))):
        e = s.cone(q, (-0.05, a, b), (l, a, b), 0.0055, 0.0050)
        sh = e if sh is None else np.minimum(sh, e)
        t = (x - l + 0.105) / 0.095
        for k in range(3):
            g = np.radians(120 * k + 40 * i)
            w = A(0, np.cos(g), np.sin(g))
            v = q - A(0, a, b)
            up = v @ w
            side = v @ A(0, -np.sin(g), np.cos(g))
            vane = np.maximum(np.maximum(np.abs(side) - 0.0032, np.abs(up - 0.012) - 0.0125 * np.sqrt(np.clip(1 - (2 * np.clip(t, 0, 1) - 0.8) ** 2 * 0.65, 0, 1))), np.abs(x - l + 0.055) - 0.048)
            fl = vane if fl is None else np.minimum(fl, vane)
    return dict(vest=d, arrow=sh, fletch=fl, _x=x, _al=al)


def one(k, p, n, o, b, g):
    z = p[:, 2]
    if k == "skin":
        q = lk.body(lk.SKIN["bard"], p, n, o, b, 7, 0.08, up=0.10)
        return lk.over(q, lk.WARM["bard"], 0.18 * s.step(1.66, 1.86, z))
    if k == "shirt":
        q = gb.cloth(p, n, o, b, "shirt", 9, 620, 2, 0.10)
        q = lk.over(q, "#b9a888", 0.55 * s.step(0.006, 0.0, np.abs(np.abs(p[:, 0]) - 0.062)) * 0)
        return lk.glaze(q, "#9b8a6a", 0.5 * np.exp(-((np.abs(p[:, 0]) - 0.225 - 0.05 * np.abs(z - 1.81)) / 0.0042) ** 2) * s.step(1.70, 1.76, z))
    if k in ("vest", "strap", "boot"):
        q = fo.leather(p, n, o, b, "vest" if k == "strap" else k, 2 if k == "vest" else 7)
        try:
            e = g("_e")
            if k == "vest":
                m = np.minimum(np.minimum(e, g("_hole")), g("_hem"))
                q = lk.over(q, lk.CLOTH["vest"][2], 0.55 * s.step(0.010, 0.003, m))
                q = fo.seam(q, m, z + p[:, 1], 30, 0.020)
            else:
                q = fo.seam(q, np.abs(g("_n")), g("_l"), 30, 0.019, 0.0034, "#d8b27a", 0.7)
        except KeyError:
            pass
        for key, at, nn in (("_t", 0.013, 7), ("_x", 0.052, 5)):
            try:
                v = g(key)
                t = g("_al" if key == "_t" else "_al2")
                q = fo.seam(q, v, t, nn, at, 0.0036, "#d8b27a", 0.7) if k == "vest" else q
            except KeyError:
                pass
        try:
            v = np.abs(g("_z")) if k == "boot" else None
            if v is not None and np.abs(z - 1.2).max() < 0.08:
                q = fo.seam(q, v, g("_a"), 9, 0.025, 0.0032, "#d8b27a", 0.7)
        except KeyError:
            pass
        return q
    if k == "sole":
        return lk.body(("#1a100b", "#38241a", "#5c4030"), p, n, o, b, 12, 0.1)
    if k == "hose":
        q = gb.cloth(p, n, o, b, "hose", 9, 560, 4)
        return lk.glaze(q, "#4a3426", 0.55 * np.exp(-((np.abs(g("_al")) - 1.62) / 0.028) ** 2))
    if k == "brass":
        return gb.metal(p, n, o, b, "brass")
    if k == "lute":
        q = lk.body(lk.CLOTH["lute"], p, n, o, b, 9, 0.10, up=0.10)
        q = lk.over(q, lk.CLOTH["lute"][0], 0.35 * s.step(0.52, 0.74, s.noise(np.stack([g("_x") * 0.2, g("_y"), g("_z")], 1), 80, 3)))
        r = g("_r")
        q = lk.over(q, "#4a260f", 0.9 * np.exp(-((r - 0.0455) / 0.0028) ** 2))
        q = lk.over(q, "#f3dca8", 0.9 * np.exp(-((r - 0.0515) / 0.0022) ** 2))
        return lk.over(q, "#5a3216", 0.75 * s.step(0.0065, 0.0035, np.abs(np.abs(g("_y")) - np.interp(g("_x"), (-0.21, -0.12, -0.04, 0.06, 0.16, 0.22), (0.02, 0.120, 0.141, 0.116, 0.068, 0.040)))) * (g("_z") > 0))
    if k == "ink":
        r, t = g("_r"), np.arctan2(g("_y"), g("_x"))
        q = np.zeros((len(p), 3), F) + lk.hexa("#1e120c")
        w = np.minimum(np.abs(np.sin(t * 3)) * r, np.abs(r - 0.020))
        return lk.over(q, "#c08a48", 0.95 * s.step(0.0042, 0.0022, w))
    if k == "lute_d":
        q = lk.body(lk.CLOTH["lute_d"], p, n, o, b, 9, 0.10, up=0.14)
        q = lk.over(q, "#d09a5a", 0.6 * s.step(0.16, 0.04, g("_rib")) * (g("_z") < -0.004) * (g("_x") < 0.19))
        x = g("_x")
        fret = np.abs(np.mod(x - 0.205, 0.046) - 0.023)
        return lk.over(q, "#ead9b0", 0.85 * s.step(0.0185, 0.0205, fret) * (x > 0.205) * (x < 0.55) * (g("_z") > 0.002))
    if k == "fletch":
        q = lk.body(lk.CLOTH["fletch"], p, n, o, b, 20, 0.1)
        return lk.glaze(q, "#7a3018", 0.5 * s.step(0.3, 0.9, np.sin((g("_x") * 1.0) * 420)))
    return lk.body(lk.CLOTH[k], p, n, o, b, 20, 0.1, up=0.15)


_all = (shirt, vest, belt, hose, boot, cuff)
WORLD = lambda P: np.minimum.reduce([s.least(f(P)) for f in _all]).astype(F)                   # noqa: E731
paint_worn = lambda P, N, L, f: fo.painted(WORLD, None, P, N, L, f, 0.12, 0.012, one)          # noqa: E731
paint_gear = lambda P, N, L, f: fo.painted(f, None, P, N, L, f, 0.05, 0.007, one)              # noqa: E731
WORN = dict(
    shirt=(shirt, paint_worn, (-0.92, -0.25, 1.11), (0.92, 0.24, 1.99), 0.0085), throat=(skin_, paint_worn, (-0.14, -0.20, 1.58), (0.14, 0.02, 1.99), 0.0090), vest=(vest, paint_worn, (-0.34, -0.26, 1.10), (0.34, 0.26, 1.96), 0.0070),
    belt=(belt, paint_worn, (-0.31, -0.26, 1.14), (0.31, 0.24, 1.26), 0.0055), hose=(hose, paint_worn, (-0.30, -0.20, 0.48), (0.30, 0.22, 1.24), 0.0095), boot=(boot, paint_worn, (0.02, -0.32, -0.05), (0.29, 0.19, 0.58), 0.0070),
    cuff=(cuff, paint_worn, (0.83, -0.10, 1.71), (1.01, 0.10, 1.92), 0.0050), lute=(lute, paint_gear, (-0.26, -0.52, 1.02), (0.50, -0.27, 1.78), 0.0046), quiver=(quiver, paint_gear, (-0.34, 0.04, 1.30), (0.20, 0.32, 2.06), 0.0050))
MIRRORED = HD.MIRRORED + ("hand", "boot", "cuff")
LIGHT = dict(skull=(2300, 2.2), lid_up=(110, 2.2), lid_low=(90, 2.2), eye=(160, 3.2), brow=(110, 1.8), teeth_up=(180, 1.3), teeth_low=(220, 1.3), ear=(200, 1.6), hair=(1250, 1.3), beard=(700, 1.5), tash=(170, 1.7), hand=(1500, 1.9),
             shirt=(1150, 0.95), throat=(110, 1.0), vest=(720, 1.0), belt=(320, 0.9), hose=(560, 0.8), boot=(620, 0.9), cuff=(200, 0.9), lute=(1150, 1.3), quiver=(620, 0.9))
SOFTEN = dict(hair=0.011, boot=0.007)
OPEN = ("shirt", "belt", "hose", "hair", "vest", "cuff", "boot", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "tash", "beard", "lute", "throat")
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35, lute=0.35)
SOFT, APART = ("hair", "tash", "brow"), ("lute", "quiver")


def unseen(k, P):
    h = fo.head_unseen(HD, k, P)
    if h is not None:
        return h
    z = P[:, 2]
    if k == "shirt":
        L = vest(P)
        return ((s.least({"vest": L["vest"]}) < 0.0) & (z < 1.7)) | ((L["_o"] < -0.012) & (L["_e"] > 0.03) & (L["_hole"] > 0.03) & (z < 1.72) & (np.abs(P[:, 0]) < 0.24))
    if k == "vest":
        L = vest(P)
        return (L["_o"] < -0.010) & (L["_e"] > 0.02) & (L["_hole"] > 0.02) & (L["_hem"] > 0.03)
    if k == "throat":
        return P[:, 1] > 0.0
    if k == "hose":
        return z > 1.19
    if k == "boot":
        return (z > 0.52) & (np.hypot(np.abs(P[:, 0]) - 0.141, P[:, 1]) < 0.095)
    return np.zeros(len(P), bool)


def weights(k, P, near):
    w = fo.head_weights(HD, k, P, "chest")
    if w:
        return w
    one_ = np.ones(len(P), F)
    if k == "vest":
        return {q: v for q, v in fo.shoulders(P * A(0.90, 1, 1), 0.278, 0.639).items()}
    if k in ("lute", "quiver", "throat"):
        return {"chest": one_}
    if k == "belt":
        return {"hips": one_}
    if k == "cuff":
        return {"lowerarm.l": one_}
    if k == "vest":
        a, b = s.step(1.18, 1.32, P[:, 2]), s.step(1.42, 1.62, P[:, 2])
        return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}
    if k == "shirt":
        return fo.shoulders(P, 0.278, 0.639)
    return near(P)


def new_bones():
    return fo.bones("bard", HD, HEAD, HEAD_AT, WRIST, HAND)
