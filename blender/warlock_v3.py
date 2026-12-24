"""The warlock, smooth and painted: a red-skinned tiefling woman with yellow eyes, ram's horns and long dark wine hair, in
a laced black bodice with crimson edging, long black gloves open at the fingers, hose and tall boots, a split coat behind,
her tail, and the staff with the glowing stone in her right hand, where it stands today."""
import numpy as np

import face_v3 as fc
import folk_v3 as fo
import goblin_v3 as gb
import hand_v3 as hv
import looks_v3 as lk
import sdf_v3 as s
from sdf_v3 import A, F

NAME, SLOT = "warlock", "party__warlock"
HEAD_AT, HEAD = A(0, -0.012, 2.185), 0.90
WRIST, HAND = A(0.937, 0.0, 1.815), 0.148
HAIR = ("#1c070f", "#54182a", "#a03c50")
lk.SKIN["warlock"], lk.WARM["warlock"], lk.NAIL["warlock"] = ("#7c1f22", "#c94a40", "#ee8168"), "#e0584a", ("#1a0d12", "#3a1a24", "#8a5060")
lk.HANDS["warlock"] = hv.make(long=(0.94, 1.05, 0.96, 0.74), meat=0.88, bone=0.4, arm=(0.62, 0.200), fat=((0.116, 0.102, 0.088, 0.069), (0.119, 0.105, 0.091, 0.071), (0.113, 0.099, 0.086, 0.067), (0.098, 0.086, 0.074, 0.058)), tfat=(0.168, 0.138, 0.120, 0.088))
lk.CLOTH.update(black=("#0f0c13", "#322b3a", "#6b6078"), coat=("#100d14", "#2c2633", "#5f5669"), red=("#4e0f14", "#a8262c", "#e25a50"), horn=("#2a0f12", "#6e2f2e", "#c08068"), staff=("#171017", "#3f3344", "#7e6c84"))


def _long():
    """Parted a little off the middle; down the back in heavy locks, and one fall over each shoulder."""
    out = []
    for sg in (-1, 1):
        out += [[(sg * 0.020 + 0.018, -0.120, 0.250, 0.022), (sg * 0.100, -0.142, 0.196, 0.032), (sg * 0.158, -0.090, 0.070, 0.038), (sg * 0.176, -0.052, -0.110, 0.044), (sg * 0.176, -0.066, -0.300, 0.046), (sg * 0.150, -0.106, -0.470, 0.034), (sg * 0.138, -0.112, -0.590, 0.008)],
                [(sg * 0.030 + 0.012, -0.060, 0.274, 0.026), (sg * 0.140, -0.066, 0.196, 0.040), (sg * 0.184, -0.010, 0.040, 0.044), (sg * 0.196, 0.014, -0.150, 0.048), (sg * 0.206, -0.020, -0.340, 0.044), (sg * 0.186, -0.060, -0.500, 0.028), (sg * 0.170, -0.070, -0.600, 0.007)],
                [(sg * 0.030, 0.020, 0.280, 0.030), (sg * 0.140, 0.044, 0.206, 0.046), (sg * 0.182, 0.078, 0.030, 0.050), (sg * 0.170, 0.100, -0.180, 0.052), (sg * 0.176, 0.092, -0.380, 0.044), (sg * 0.150, 0.096, -0.560, 0.010)],
                [(sg * 0.024, 0.080, 0.268, 0.034), (sg * 0.098, 0.150, 0.190, 0.050), (sg * 0.122, 0.196, 0.010, 0.054), (sg * 0.112, 0.196, -0.210, 0.056), (sg * 0.122, 0.180, -0.430, 0.048), (sg * 0.100, 0.176, -0.620, 0.010)]]
    out.append([(0.000, 0.110, 0.258, 0.034), (0.030, 0.206, 0.160, 0.050), (0.026, 0.232, -0.020, 0.056), (0.040, 0.222, -0.250, 0.058), (0.022, 0.204, -0.480, 0.048), (0.034, 0.196, -0.680, 0.010)])
    out.append([(0.000, 0.110, 0.258, 0.030), (-0.034, 0.206, 0.160, 0.046), (-0.046, 0.230, -0.040, 0.052), (-0.036, 0.224, -0.260, 0.054), (-0.052, 0.204, -0.470, 0.044), (-0.040, 0.198, -0.640, 0.010)])
    return out


MOP = _long()


def hair(P):
    low = s.step(0.02, -0.25, P[:, 2])
    P = P + np.stack([0.013 * low * np.sin(P[:, 2] * 21 + 1.1 * np.sign(P[:, 0]) + 5 * P[:, 1]), 0.010 * low * np.cos(P[:, 2] * 19 + 6 * P[:, 0]), 0 * low], 1).astype(F)      # it falls in waves
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.where(y < -0.030, 0.176 - 0.150 * s.step(0.070, 0.150, ax), 0.050 - 0.24 * s.step(0.020, 0.085, y))
    b = fo.crop(P, [((0, 0.040, 0.092), (0.178, 0.208, 0.188)), ((0, 0.110, -0.050), (0.128, 0.098, 0.130))])
    b = np.minimum(s.smax(b, line - z, 0.030), 9)
    d, near, u, i = fc.locks(P, MOP, 0.046, n=16)
    st = fc.strands(P, u, i, 13)
    big = np.sin(u * 4.4 + i * 1.7 + 0.8 * s.noise(P, 6))
    d = s.smin(d - 0.0042 * big - 0.0008 * st, b, 0.020)
    return dict(hair=d, _part=s.step(-0.2, -0.95, st) * 0.14 + 0.45 * s.step(-0.45, -1.0, big))


HORN = [(0.088, -0.070, 0.196), (0.142, -0.052, 0.292), (0.214, 0.020, 0.336), (0.276, 0.110, 0.300), (0.304, 0.176, 0.196), (0.304, 0.170, 0.088), (0.304, 0.100, 0.028), (0.316, 0.022, 0.046)]


def horn(P):
    X = s.mirror(P)
    d, u = s.tube(X, HORN, [0.040, 0.042, 0.039, 0.034, 0.029, 0.023, 0.016, 0.0030], 40)
    r = np.abs(np.sin(u * 46))
    return dict(horn=d - 0.0028 * r * s.step(1.0, 0.8, u), _u=u, _r=r)


def paint_horn(P, N, L, f):
    ao, bd = s.occlusion(f, P, N, 0.05), s.bend(f, P, 0.008)
    c = lk.body(lk.CLOTH["horn"], P, N, ao, bd, 14, 0.14, up=0.14)
    c = lk.glaze(c, "#4a2020", 0.60 * s.step(0.30, 0.02, L["_r"]))
    c = lk.over(c, lk.CLOTH["horn"][2], 0.40 * s.step(0.65, 0.95, L["_r"]) * s.step(0.35, 0.8, L["_u"]))
    return lk.over(c, "#1a0a0c", 0.45 * s.step(0.85, 1.0, L["_u"]) + 0.55 * s.step(0.10, 0.0, L["_u"]))


HD = fo.head(
    "warlock", skull=((0, 0.036, 0.086), (0.158, 0.196, 0.176)), face=((0, -0.054, -0.012), (0.130, 0.142, 0.144)), jaw=((0, -0.058, -0.122), (0.082, 0.106, 0.070)), forehead=((0, -0.064, 0.110), (0.112, 0.114, 0.076)),
    angle=(0.088, 0.000, -0.098), side=(0.104, 0.022, -0.036), chin=((0, -0.154, -0.190), (0.028, 0.034, 0.034)), line=0.018, cheek=((0.090, -0.126, -0.038), (0.047, 0.046, 0.040)), cheek_k=0.060, muzzle=((0, -0.146, -0.110), (0.058, 0.050, 0.046)), neck=(0.064, 0.076), ridge=(0.006, 0.011),
    nose=dict(pts=((0, -0.156, 0.052), (0, -0.178, 0.014), (0, -0.202, -0.024), (0, -0.216, -0.050)), r=(0.0110, 0.0125, 0.0150, 0.0175), wing=((0.0190, -0.190, -0.055), (0.0125, 0.0200, 0.0130)), hole=((0.0118, -0.205, -0.0705), (0.0050, 0.0095, 0.0048))),
    eye=((0.067, -0.138, 0.020), 0.0445), lids=(25, 18), mound=1.17, tall=0.78, tilt=-9.0, mouth=dict(wide=0.054, z=-0.114, smile=0.021, gap=0.0024, deep=0.10, tall=0.026, power=2.0), lips=(0.0105, 0.0138, 0.0092), fold=(((0.032, -0.064), (0.052, -0.076), (0.070, -0.094)), 0.0004),
    ear=dict(line=((0.100, 0.012, -0.026), (0.162, 0.052, 0.006), (0.236, 0.096, 0.046), (0.312, 0.140, 0.092)), up=(-0.42, 0.0, 0.90), wa=(0.030, 0.040, 0.035, 0.024, 0.008), wb=(0.032, 0.041, 0.031, 0.018, 0.008), cup=0.017, thick=0.0092, rim=0.0048, root=0.016, point=True, box=((0.08, -0.05, -0.09), (0.36, 0.20, 0.16))),
    brow=((8, 0.084, 0.0036), (18, 0.099, 0.0052), (32, 0.107, 0.0044), (47, 0.089, 0.0018)), brow_thick=0.0032, brow_tone=("#2a0a12", "#6e2432"), iris=("#fdf3da", "#f2c21e", "#7a4a06", "#fff08a", 34, 13), lash=("#14060a", 9.0), rim="#5a1418", shadow="#5e1420",
    lipcol=("#6e1822", "#c04a48"), blush=0.36, pink=("#e07a62", "#7a2422"), lined=0.4, tone=HAIR, hair=hair, hair_box=((-0.30, -0.26, -0.74), (0.30, 0.34, 0.36)), hair_h=0.0056)
EYE, MOUTH, HEADS = HD.EYE, HD.MOUTH, HD.HEADS
HEADS["horn"] = (horn, paint_horn, (0.03, -0.14, -0.02), (0.38, 0.24, 0.40), 0.0036)


# ---------------------------------------------------------------- the body (the rig's own units)
def trunk(P):
    X = s.mirror(P)
    d = s.ell(X, (0, 0.004, 1.700), (0.190, 0.122, 0.170))
    d = s.smin(d, s.ell(X, (0, 0.0, 1.385), (0.142, 0.106, 0.170)), 0.11)
    d = s.smin(d, s.ell(X, (0, 0.006, 1.130), (0.204, 0.146, 0.120)), 0.10)
    d = s.smin(d, s.ell(X, (0.084, -0.092, 1.622), (0.078, 0.066, 0.074)), 0.035)
    d = s.smin(d, s.ell(X, (0.196, 0.0, 1.800), (0.066, 0.064, 0.062)), 0.06)
    d = s.smin(d, s.cone(X, (0, 0.012, 1.82), (0, 0.012, 1.98), 0.078, 0.068), 0.055)
    b, _ = s.tube(X, [(0.012, -0.108, 1.812), (0.090, -0.094, 1.832), (0.176, -0.036, 1.846)], [0.010, 0.011, 0.012], 10)          # collar bones
    return s.smin(d, b, 0.022)


def arm_(X):
    d, _ = s.tube(X, [(0.190, 0.0, 1.808), (0.340, 0.006, 1.812), (0.470, 0.012, 1.815), (0.576, 0.014, 1.815), (0.670, 0.008, 1.815), (0.840, 0.0, 1.815)], [0.060, 0.058, 0.052, 0.045, 0.051, 0.034], 22)
    return d


def bare(P):
    """What the bodice and the gloves leave: neck, shoulders, upper arms."""
    X = s.mirror(P)
    d = s.smin(trunk(P), arm_(X), 0.040)
    return dict(skin=np.maximum(np.maximum(d, 1.66 - P[:, 2]), X[:, 0] - 0.44))


def bodice(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)
    o = trunk(P) - 0.012
    top = 1.722 + 0.034 * np.cos((ax - 0.086) * 24) * (y < 0) * (ax < 0.17) - 0.050 * s.step(-0.02, 0.10, y) - 0.030 * s.step(0.15, 0.22, ax)
    bot = 1.196 - 0.050 * np.exp(-(x / 0.050) ** 2) * (y < 0)
    a = np.arctan2(x, -y)
    bone = np.exp(-((np.abs(np.mod(a / 0.42 + 0.5, 1.0) - 0.5) * 0.42 * 0.15) / 0.0048) ** 2) * (ax > 0.05)
    o = o - 0.0030 * bone
    d = s.smax(np.abs(o + 0.004) - 0.0105, np.maximum(z - top, bot - z), 0.007)
    e = np.where(y < 0, ax - 0.020 - 0.012 * s.step(1.35, 1.65, z), F(1))
    d = s.smax(d, -np.maximum(e, y), 0.004)
    pan = s.smax(np.abs(trunk(P) - 0.006) - 0.006, np.maximum(np.maximum(ax - 0.040, y), np.maximum(z - top + 0.004, bot - z)), 0.004)
    lc = None
    for i in range(8):
        z0 = 1.225 + i * 0.056
        yf = float(np.interp(z0, FZ, FY)) - 0.022
        for q in (1, -1):
            c, _ = s.tube(P, [(-0.040 * q, yf + 0.004, z0), (0, yf - 0.004, z0 + 0.024), (0.040 * q, yf + 0.004, z0 + 0.048)], 0.0048, 6)
            lc = c if lc is None else np.minimum(lc, c)
    return dict(black=d, red=pan, lace_r=lc, _top=top - z, _bot=z - bot, _e=e, _bone=bone, _o=o, _a=a)


def _front():
    z = np.linspace(1.15, 1.75, 25)
    y = fc.surface(lambda Q: trunk(Q[:, [0, 1, 2]]), [(0.030, float(q)) for q in z], -0.40, 0.10)
    return z, y


FZ, FY = _front()


def belt(P):
    d, e = fo.ring_(P, (0, 0.006), (0.206, 0.150), 1.205, 0.033, 0.013)
    q = s.local(P, (0, -0.158, 1.205))
    b = s.smax(s.ell(q, (0, 0, 0), (0.038, 0.014, 0.040)), -s.ell(q, (0, -0.02, 0), (0.022, 0.030, 0.024)), 0.004)
    gem = s.ell(q, (0, -0.004, 0), (0.018, 0.014, 0.020))
    return dict(red=d, brass=b, gem=gem, _bz=np.abs(P[:, 2] - 1.205), _ba=np.arctan2(P[:, 0], -P[:, 1]))


def hose(P):
    X = s.mirror(P)
    d = s.smin(s.ell(X, (0, 0.008, 1.115), (0.212, 0.156, 0.122)), fo.lower(X, 0.139, 0, 0, [0.132, 0.112, 0.082, 0.088, 0.066, 0.056]), 0.05)
    return dict(black=np.maximum(np.maximum(d, P[:, 2] - 1.215), 0.68 - P[:, 2]), _h=np.zeros(len(P), F))


def boot(P):
    X = s.mirror(P)
    z = P[:, 2]
    leg = fo.lower(X, 0.139, 0, 0, [0.138, 0.112, 0.094, 0.100, 0.074, 0.064])
    al = np.arctan2(X[:, 0] - 0.139, -P[:, 1])
    leg = leg - 0.0045 * np.sin(z * 66 + 1.4 * al + 2.4 * s.noise(P, 6)) * (np.exp(-((z - 0.190) / 0.06) ** 2) + 0.6 * np.exp(-((z - 0.62) / 0.05) ** 2))
    top = 0.735 + 0.030 * np.cos(al)
    ft, so = fo.shoe(X, 0.139, 0.190, 0.072, 0.074)
    d = s.smin(np.maximum(leg, z - top), ft, 0.04)
    edge = np.hypot(leg, z - top) - 0.0105
    k = None
    for i, z0 in enumerate((0.300, 0.420, 0.540)):
        st = s.smax(np.abs(leg - 0.005) - 0.0055, np.abs(z - z0) - 0.0125, 0.004)
        k = st if k is None else np.minimum(k, st)
    bk = None
    for z0, r in ((0.300, 0.076), (0.420, 0.093), (0.540, 0.099)):
        q = s.box(X, (0.139 + r * 0.72 + 0.006, 0.018 - r * 0.72, z0), (0.017, 0.007, 0.018), 0.003, s.rot((0, 0, 1), -45))
        bk = q if bk is None else np.minimum(bk, q)
    return dict(coat=d, red=edge, black=k, brass=bk, sole=so, _h=np.ones(len(P), F))


def glove(P):
    X = s.mirror(P)
    x = X[:, 0]
    al = np.arctan2(P[:, 1], P[:, 2] - 1.815)
    d = arm_(X) - 0.0075 - 0.0030 * np.sin(x * 88 + 1.5 * np.sin(al) + 3 * s.noise(P, 7)) * (np.exp(-((x - 0.59) / 0.05) ** 2) + np.exp(-((x - 0.80) / 0.05) ** 2) + 0.2)
    top = 0.420 + 0.026 * np.cos(al)
    g = np.maximum(d, np.maximum(top - x, x - 0.860))
    return dict(black=g, red=np.hypot(d, x - top) - 0.0095, _h=np.ones(len(P), F) * 2)


def coat(P):
    """The skirts of a long coat behind her legs, split up the middle, red inside."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    t = np.clip((1.30 - z) / 1.06, 0, 1)
    a = np.arctan2(x, y + 0.010)                                                              # 0 straight behind
    rx, ry = 0.206 + 0.150 * t, 0.150 + 0.135 * t
    e = (np.sqrt((x / rx) ** 2 + ((y - 0.004) / ry) ** 2 + 1e-9) - 1) * (0.175 + 0.08 * t)
    e = e - 0.0150 * t * np.sin(a * 8 + 2.5 * s.noise(np.stack([a, z * 0.7, a * 0], 1), 1.6, 3))
    span = 1.62 - 0.35 * t
    split = 0.020 + 0.150 * t ** 1.5
    side = np.maximum((np.abs(a) - span) * 0.20, (split - np.abs(a)) * 0.22)
    hem = 0.235 + 0.10 * s.step(0.6, 1.5, np.abs(a)) + 0.045 * np.abs(np.abs(a) - 0.8)
    ed = np.maximum(np.maximum(side, hem - z), z - 1.262)
    d = s.smax(np.abs(e) - 0.0105, ed, 0.007)
    return dict(coat=d, _in=e, _ed=-np.maximum(side, hem - z), _h=np.ones(len(P), F) * 3)


TAIL = [(0.020, 0.140, 1.160), (0.106, 0.325, 0.920), (0.262, 0.362, 0.540), (0.400, 0.250, 0.320), (0.470, 0.060, 0.380), (0.440, -0.090, 0.560)]


def tail(P):
    d, u = s.tube(P, TAIL, [0.042, 0.035, 0.028, 0.022, 0.0165, 0.0130], 40)
    tip = A(*TAIL[-1])
    w = s.unit(A(-0.020, -0.070, 0.090))
    R = s.frame(w, (1, 0, 0.2))
    q = (P - tip) @ R.T
    x = q[:, 0]
    prof = np.where(x < 0.030, 0.012 + 0.036 * np.clip((x + 0.012) / 0.042, 0, 1), 0.048 * np.clip((0.118 - x) / 0.088, 0, 1))
    sp = s.smax((np.sqrt((q[:, 2]) ** 2 + 1e-9) - prof) * 0.75, np.abs(q[:, 1]) - 0.0120 * np.clip((0.125 - x) / 0.06, 0.15, 1), 0.008)
    sp = np.maximum(sp, np.maximum(-0.014 - x, x - 0.120))
    return dict(skin=d, horn=sp, _u=u, _ring=np.sin(u * 120))


ST_C, ST_D = A(-1.1091, 0.1072, 1.8219), s.unit(A(0.5155, -0.8553, -0.0522))
_t0 = float((A(-1.082, 0.0, 1.742) - ST_C) @ ST_D)
ST_AT = A(-1.082, 0.0, 1.742)                                                                 # today it runs through the palm; it now runs under it
ST_R = s.frame(ST_D, (0, 0, 1))
ORB = 1.174 - _t0 + 0.135


def staff(P):
    """x along it, 0 in her fist: a twisted dark shaft, three claws and the stone's setting."""
    q = (P - ST_AT) @ ST_R.T
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    al = np.arctan2(z, y)
    r = np.interp(x, (-1.40, -0.3, 0.10, 0.95, ORB - 0.13), (0.0150, 0.0185, 0.0185, 0.0225, 0.0280)).astype(F)
    tw = 0.0040 * np.sin(2 * al + x * 21) * s.step(0.16, 0.30, x)
    sh = s.smax(np.hypot(y, z) - r - tw, np.maximum(-1.355 - x, x - ORB + 0.110), 0.010)
    grip = s.smax(np.hypot(y, z) - 0.0205, np.abs(x) - 0.140, 0.003)
    fe = s.smax(np.hypot(y, z) - 0.0205, np.abs(x + 1.325) - 0.036, 0.006)
    col = np.minimum(s.torus(q, (ORB - 0.118, 0, 0), 0.026, 0.0110, np.array(((0, 1, 0), (0, 0, 1), (1, 0, 0)), F)), s.torus(q, (0.175, 0, 0), 0.0205, 0.0070, np.array(((0, 1, 0), (0, 0, 1), (1, 0, 0)), F)))
    cl = None
    for k in range(3):
        g = np.radians(120 * k + 30)
        u = A(0, np.cos(g), np.sin(g))
        c, _ = s.tube(q, [A(ORB - 0.125, 0, 0) + u * 0.016, A(ORB - 0.070, 0, 0) + u * 0.086, A(ORB + 0.020, 0, 0) + u * 0.108, A(ORB + 0.110, 0, 0) + u * 0.052], [0.0170, 0.0150, 0.0110, 0.0020], 16)
        cl = c if cl is None else np.minimum(cl, c)
    return dict(staff=np.minimum(sh, cl), grip=grip, brass=np.minimum(fe, col), _x=x, _al=al, _tw=np.sin(2 * al + x * 21))


def orb(P):
    q = (P - ST_AT) @ ST_R.T - A(ORB, 0, 0)
    return dict(orb=s.norm(q) - 0.0800, _q=q[:, 0])


def paint_orb(P, N, L, f):
    n = s.noise(P, 22, 4) * 0.6 + s.noise(P, 50, 6) * 0.4
    c = lk.mix(np.zeros((len(P), 3), F) + lk.hexa("#ff4a1e"), lk.hexa("#ffc25a"), s.step(0.42, 0.72, n))
    return lk.over(c, "#c81e10", 0.6 * s.step(0.42, 0.28, n))


def one(k, p, n, o, b, g):
    z = p[:, 2]
    if k == "skin":
        q = lk.body(lk.SKIN["warlock"], p, n, o, b, 7, 0.08, up=0.10)
        try:
            q = lk.glaze(q, "#8a2a2a", 0.35 * s.step(0.3, 0.9, g("_ring")))
            return lk.over(q, lk.SKIN["warlock"][0], 0.55 * s.step(0.45, 1.0, g("_u")))
        except KeyError:
            q = lk.over(q, lk.WARM["warlock"], 0.22 * np.exp(-(s.norm((np.abs(p) - A(0.215, 0.0, 1.85)) / 0.07)) ** 2))
            return q
    if k == "black":
        q = fo.leather(p, n, o, b, "black", 3, 0.16)
        try:
            e = np.minimum(np.minimum(g("_top"), g("_bot")), np.where(g("_e") > 0, g("_e"), F(1)))
            red = lk.body(lk.CLOTH["red"], p, n, o, b, 12, 0.10, up=0.14)
            q = lk.mix(q, red, s.step(0.0125, 0.0095, e))
            q = lk.glaze(q, "#3a2a40", 0.6 * np.exp(-((e - 0.014) / 0.003) ** 2))
            q = lk.over(q, "#8a7c98", 0.40 * s.step(0.4, 0.9, g("_bone")))
            return lk.over(q, "#b04a4a", 0.55 * np.exp(-((e - 0.022) / 0.0030) ** 2) * gb.dashes(p[:, 0] + p[:, 1] + z, 34))
        except KeyError:
            return q
    if k == "coat":
        q = fo.leather(p, n, o, b, "coat", 5, 0.14)
        try:
            ins = s.step(-0.001, -0.005, g("_in"))
            lin = gb.cloth(p, n, o, b, "red", 9, 480, 3)
            q = lk.mix(q, lin, ins)
            e = g("_ed")
            q = lk.mix(q, lk.body(lk.CLOTH["red"], p, n, o, b, 12, 0.10, up=0.14), s.step(0.0165, 0.0135, e) * (1 - ins))
            return lk.over(q, "#b04a4a", 0.6 * np.exp(-((e - 0.026) / 0.0034) ** 2) * gb.dashes(p[:, 0] + z, 28) * (1 - ins))
        except KeyError:
            return q
    if k == "red":
        return lk.body(lk.CLOTH["red"], p, n, o, b * 1.3, 11, 0.12, up=0.14)
    if k == "lace_r":
        return lk.body(("#5a1418", "#d2453e", "#ff9a84"), p, n, o, b, 30, 0.1, up=0.18)
    if k == "gem":
        q = np.zeros((len(p), 3), F) + lk.hexa("#e8481e")
        return lk.over(q, "#ffd08a", 0.9 * s.step(0.35, 0.7, n[:, 2] - n[:, 1] * 0.4))
    if k == "horn":
        return lk.body(lk.CLOTH["horn"], p, n, o, b * 1.4, 14, 0.14, up=0.14)
    if k == "staff":
        q = lk.body(lk.CLOTH["staff"], p, n, o, b * 1.4, 10, 0.14, up=0.15)
        q = lk.over(q, lk.CLOTH["staff"][0], 0.55 * s.step(-0.3, -0.95, g("_tw")) * (g("_x") > 0.18))
        return lk.over(q, "#e0482a", 0.50 * s.step(ORB - 0.16, ORB + 0.02, g("_x")) * s.step(0.0, 0.4, 1 - o))
    if k == "grip":
        q = lk.body(lk.CLOTH["red"], p, n, o, b, 20, 0.1, up=0.15)
        return lk.glaze(q, "#5a1a1a", 0.7 * s.step(0.6, 0.98, np.cos((g("_x") + 0.010 * g("_al") / np.pi) * 2 * np.pi / 0.024)))
    if k == "sole":
        return lk.body(("#0c090e", "#221c28", "#453c50"), p, n, o, b, 12, 0.1)
    if k == "brass":
        return gb.metal(p, n, o, b, "brass")
    return lk.body(lk.CLOTH[k], p, n, o, b, 20, 0.1, up=0.15)


def paint_gloved(P, N, field, who, L=None):
    """The hand in a glove cut off at the middle of the fingers, with a seam round each and stitches on the back."""
    L = L or s.parts(field, P)
    skin = PLAIN(P, N, field, who, L)
    f = s.solid(field)
    H = lk.HANDS[who]
    ao, bd = s.occlusion(f, P, N, 0.20), s.bend(f, P, 0.03)
    gl = lk.body(lk.CLOTH["black"], P, N, ao, bd * 1.3, 5, 0.12, up=0.14)
    gl = lk.glaze(gl, "#1c1622", 0.6 * L["_crease"])
    own = L["_digit"]
    cut = np.full(len(P), -9.0, F)
    for i, (nm, J, U, fat) in enumerate(hv.digits(H)):
        j = 1
        u = s.unit(J[j + 1] - J[j])
        m = J[j] + (J[j + 1] - J[j]) * F(0.55 if nm != "thumb" else 0.42)
        k = (own == i) & (L["_near"] < 0.05)
        cut = np.where(k, (P - m) @ u, cut)
    c = lk.mix(gl, skin, s.step(-0.006, 0.006, cut))
    c = lk.over(c, lk.CLOTH["red"][1], 0.95 * s.step(0.030, 0.022, np.abs(cut + 0.030)))
    for (x, y, z) in H["base"][:4]:                                                            # three pale lines of stitching on the back
        c = lk.over(c, "#8a7c98", 0.55 * np.exp(-((P[:, 1] - y * (0.45 + 0.55 * P[:, 0])) / 0.012) ** 2) * gb.dashes(P[:, 0], 13) * s.step(0.25, 0.35, P[:, 0]) * s.step(0.82, 0.72, P[:, 0]) * (N[:, 2] > 0.4))
    return c


PLAIN = lk.paint_hand
_all = (bare, bodice, belt, hose, boot, glove, coat)
WORLD = lambda P: np.minimum.reduce([s.least(f(P)) for f in _all]).astype(F)                   # noqa: E731
paint_worn = lambda P, N, L, f: fo.painted(WORLD, None, P, N, L, f, 0.11, 0.011, one)          # noqa: E731
paint_gear = lambda P, N, L, f: fo.painted(f, None, P, N, L, f, 0.05, 0.007, one)              # noqa: E731
WORN = dict(
    bare=(bare, paint_worn, (-0.47, -0.19, 1.62), (0.47, 0.16, 1.99), 0.0085), bodice=(bodice, paint_worn, (-0.24, -0.24, 1.13), (0.24, 0.17, 1.80), 0.0056), belt=(belt, paint_worn, (-0.25, -0.20, 1.15), (0.25, 0.19, 1.26), 0.0050),
    hose=(hose, paint_worn, (-0.27, -0.18, 0.66), (0.27, 0.20, 1.24), 0.0095), boot=(boot, paint_worn, (0.03, -0.31, -0.05), (0.27, 0.17, 0.79), 0.0062), glove=(glove, paint_worn, (0.38, -0.08, 1.73), (0.88, 0.09, 1.90), 0.0060),
    coat=(coat, paint_worn, (-0.40, -0.10, 0.20), (0.40, 0.34, 1.28), 0.0070), tail=(tail, paint_gear, (-0.04, -0.22, 0.26), (0.54, 0.42, 1.22), 0.0056), staff=(staff, paint_gear, (-1.92, -1.32, 1.56), (-0.28, 1.24, 1.92), 0.0056),
    orb=(orb, paint_orb, (-0.64, -1.24, 1.54), (-0.26, -0.80, 1.80), 0.0070))
MIRRORED = ("lid_up", "lid_low", "eye", "brow", "ear", "hand", "horn", "boot", "glove")
LIGHT = dict(skull=(2100, 2.2), lid_up=(110, 2.4), lid_low=(90, 2.4), eye=(160, 3.2), brow=(90, 1.8), teeth_up=(160, 1.3), teeth_low=(200, 1.3), ear=(280, 1.5), hair=(2000, 1.1), horn=(520, 1.2), hand=(1450, 1.9),
             bare=(620, 1.0), bodice=(1250, 1.05), belt=(260, 1.0), hose=(380, 0.7), boot=(540, 0.9), glove=(200, 0.9), coat=(640, 0.85), tail=(360, 0.9), staff=(900, 0.8), orb=(120, 0.8))
OPEN = ("hair", "bodice", "boot", "glove", "skull", "teeth_up", "teeth_low", "eye", "lid_up", "lid_low", "brow", "hand", "ear", "horn", "staff", "orb", "tail", "coat", "bare")
SHINE = dict(eye=0.12, teeth_up=0.35, teeth_low=0.35)
SOFT, APART, GLOW = ("hair", "brow"), ("staff", "orb"), ("orb",)
PAINT_HAND = paint_gloved


def unseen(k, P):
    h = fo.head_unseen(HD, k, P)
    if h is not None:
        return h
    z = P[:, 2]
    if k == "bare":
        L = bodice(P)
        return (s.least({"b": L["black"], "r": L["red"]}) < 0.004) & (L["_top"] > 0.02) | (s.least(glove(P)) < -0.003)
    if k == "bodice":
        L = bodice(P)
        return (L["_o"] < -0.009) & (L["_top"] > 0.03) & (L["_bot"] > 0.0)
    if k == "hose":
        return z > 1.20
    if k == "boot":
        return (z > 0.72) & (np.hypot(np.abs(P[:, 0]) - 0.139, P[:, 1]) < 0.075)
    return np.zeros(len(P), bool)


def weights(k, P, near):
    w = fo.head_weights(HD, k, P, "chest", (-0.16, -0.42))
    if w:
        return w
    one_ = np.ones(len(P), F)
    if k in ("staff", "orb"):
        return {"hand.r": one_}
    if k == "belt":
        return {"hips": one_}
    if k == "tail":
        return {"hips": one_}
    if k == "coat":
        t = s.step(1.10, 0.55, P[:, 2])
        a = np.abs(np.arctan2(P[:, 0], P[:, 1]))
        g = 0.55 * t * s.step(0.7, 1.4, a)
        l = P[:, 0] > 0
        return {"hips": 1 - g, "upperleg.l": g * l, "upperleg.r": g * ~l}
    if k == "bodice":
        a, b = s.step(1.18, 1.32, P[:, 2]), s.step(1.40, 1.58, P[:, 2])
        return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}
    if k == "bare":
        a = s.step(0.17, 0.30, np.abs(P[:, 0])) * s.step(1.98, 1.90, P[:, 2])
        l = P[:, 0] > 0
        return {"chest": 1 - a, "upperarm.l": a * l, "upperarm.r": a * ~l}
    if k == "glove":
        a = s.step(0.515, 0.640, P[:, 0])
        return {"upperarm.l": 1 - a, "lowerarm.l": a}
    return near(P)


def new_bones():
    return fo.bones("warlock", HD, HEAD, HEAD_AT, WRIST, HAND)
