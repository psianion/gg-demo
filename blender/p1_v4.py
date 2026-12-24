"""The warlock's player. A woman of about thirty, tan, black hair drawn back tight and pinned up in a bun with a red pin, small
gold hoops, her character's crimson as a patterned jumper with a black roll neck, her nails the same red. A narrow face:
high cheekbones, a small pointed chin, long eyes that turn up a little, arched brows; amused.

What she is made to do: sit with her cheek on her left fist and turn a die in her right hand, lean in over the dice, slap the
table and pull her fist down in triumph.

Measures (the party's size, gm_seat_v4.U to the room's metre; a head is 0.452): eye 1.829, chin 1.61, shoulder joint 1.443 and
0.199 out, elbow 1.379 and 0.385 out, wrist 0.59 in front; shoulders 0.58 wide. Hand 0.24, 0.53 of a head: the rig's own bones.
Worn from the skin out: jumper (wool, 0.012), its roll neck / pin, hoops.
"""
import numpy as np

import base_v4 as b
import gm_seat_v4 as gs
import hair_v4 as hr
import hand_v3 as hv
import head_v4 as hd
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

WHO = "p1"
H, U = 0.452, gs.U
BODY = gs.Sitter(WHO, wide=0.88, deep=0.92, limb=0.86, bust=1.0)
NECK = ((0, 0.075, -0.20), (0, 0.130, -0.90))
HEAD = gs.Head(
    pads=(((0.184, -0.140, -0.160), (0.084, 0.152, 0.120), 0.10), ((0.156, -0.312, -0.092), (0.104, 0.070, 0.062), 0.10)),
    skull=((0, 0.045, 0.165), (0.322, 0.420, 0.335)), forehead=((0, -0.118, 0.172), (0.254, 0.288, 0.236)),
    glabella=(-0.362, 0.050), brow=((0.055, -0.358, 0.074), (0.128, -0.340, 0.104), (0.208, -0.282, 0.098), (0.258, -0.196, 0.050)), brow_r=(0.021, 0.024, 0.024, 0.022),
    maxilla=((0, -0.145, -0.110), (0.246, 0.234, 0.240)), malar=((0.168, -0.264, -0.088), (0.224, -0.206, -0.076), (0.266, -0.100, -0.058), (0.282, 0.010, -0.050)), malar_r=(0.040, 0.034, 0.018, 0.010),
    jaw=((0.236, 0.050, -0.150), (0.202, 0.016, -0.272), (0.128, -0.150, -0.396), (0.040, -0.262, -0.450)), jaw_r=(0.030, 0.032, 0.032, 0.034), mandible=((0, -0.074, -0.240), (0.234, 0.246, 0.196)),
    chin=((0, -0.284, -0.434), (0.056, 0.048, 0.050)), muzzle=((0, -0.244, -0.272), (0.124, 0.134, 0.114)), socket=((0.150, -0.420, 0.006), (0.100, 0.080, 0.054)),
    ridge=((0.040, -0.356), (0.005, -0.360), (-0.050, -0.392), (-0.105, -0.426), (-0.142, -0.446), (-0.162, -0.440), (-0.180, -0.412)), nose_w=((0.040, 0.018, 0.072), (0.000, 0.0125, 0.054), (-0.050, 0.0155, 0.052), (-0.105, 0.018, 0.056), (-0.142, 0.023, 0.052), (-0.180, 0.016, 0.044)), nose_z=-0.174,
    tip=((0, -0.432, -0.140), (0.028, 0.028, 0.027)), wing=((0.049, -0.388, -0.150), (0.019, 0.038, 0.024)), hole=((0.0205, -0.420, -0.174), (0.0092, 0.022, 0.012)),
    eye=(0.1447, -0.300, 0.0), r=0.080, wide=58, up=18.4, low=26.0, tilt=6.0, turn=8.0, fold=6.0,
    mouth=dict(w=0.118, z=-0.274, smile=0.036, bow=0.012, up=0.030, low=0.038, fat_up=0.0100, fat_low=0.0135),
    neck=NECK, neck_r=(0.158, 0.170), neck_net=gs.neck_net(NECK), under=gs.bib(BODY, H, (0.1447, -0.300, 0.0)), sterno=0.0, adam=0.0, fold_deep=0.003, cheek_fat=0.052, ear=(0.290, 0.052, -0.066))
COL = dict(skin=("#83452f", "#c98a5e", "#eebd90"), warm="#bf5a40", lash="#150c0c", rim="#a9604c", gap="#4a1a18", hole="#3f1812", hair=("#0b080c", "#2a2229", "#6a5963"), palm="#e6b48e", line="#ab6f50", polish=True)
HANDS = hv.make(long=(0.90, 1.01, 0.92, 0.71), meat=0.90, bone=0.35, arm=(0.62, 0.205), fat=((0.120, 0.106, 0.092, 0.073), (0.123, 0.109, 0.094, 0.075), (0.117, 0.103, 0.089, 0.071), (0.102, 0.089, 0.077, 0.061)), tfat=(0.172, 0.143, 0.125, 0.092))
HZ = ((0, 14, 30, 46, 58, 68, 78, 90, 100, 120, 145, 180), (0.258, 0.280, 0.266, 0.196, 0.096, 0.010, -0.050, 0.020, -0.090, -0.215, -0.268, -0.285))
BUN = A(0.0, 0.250, 0.470)
WAY = s.unit(A(0, 0.62, 0.78))                                                                    # the way the bun stands off the head


def body(L):
    """Drawn tight: thin at the hairline, a little more where it is gathered."""
    d = s.norm(L - BUN)
    return (0.016 + 0.024 * s.step(-0.20, 0.20, L[:, 2]) + 0.016 * s.step(0.45, 0.18, d)) * (0.10 + 0.90 * gs.fade(L, HZ, 0.13))


def mass(L):
    r, fine, lift, c = gs.swirl(L, (0, 0.04, 0.09), tuple(WAY), 30, 1.1, 0.5, 11)
    h = body(L) * (0.62 + 0.30 * r + 0.08 * lift) + 0.0030 * (fine - 0.5) * gs.fade(L, HZ, 0.08)
    return h, 0.16 + 0.30 * r + 0.22 * fine + 0.10 * lift


ME = gs.Person(WHO, BODY, HEAD, H, COL, HANDS, HZ, mass, ("#f3e8da", "#6e4526", "#26140b", "#b57e46", 30.0, 12.5), lashes=1.6, nail="#a8262c", lips=("#a34e44", "#d98774"), under="#e2a576", blush=0.34, young=0.6, scalp=0.80, edge=0.018, nape=0.05)
AT, world, HAND, BONES = ME.AT, ME.world, ME.HAND, gs.BONES


# ---------------------------------------------------------------- the jumper
def hang(P):
    """Wool from the chest to the ribbing, easy at the waist."""
    return s.ell(P, (0, 0.004, 1.02), (0.160, 0.122, 0.235))


FOLD_F = [((0.185, 1.270), (0.165, 1.200), (0.120, 1.140)), ((0.175, 1.120), (0.120, 1.080), (0.040, 1.090))]
FOLD_B = [((0.195, 1.350), (0.150, 1.260), (0.110, 1.130)), ((0.195, 1.290), (0.175, 1.190), (0.160, 1.070)), ((0.185, 1.060), (0.110, 1.015), (0.030, 1.025))]
q = 0.05
CROOK = [((4.4 * q, 0.150), (3.7 * q, 0.070), (2.8 * q, 0.000)), ((4.5 * q, 0.160), (4.6 * q, 0.070), (4.7 * q, -0.030)), ((4.6 * q, 0.170), (5.5 * q, 0.085), (6.2 * q, 0.030)), ((4.4 * q, 0.175), (3.5 * q, 0.235), (2.7 * q, 0.290)), ((4.6 * q, 0.180), (5.4 * q, 0.240), (6.1 * q, 0.285))]
DRAPE = [((0.4 * q, 0.060), (1.3 * q, 0.030), (2.4 * q, 0.045)), ((0.5 * q, 0.240), (1.4 * q, 0.270), (2.6 * q, 0.262)), ((6.3 * q, 0.110), (7.2 * q, 0.090), (8.3 * q, 0.120)), ((6.4 * q, -0.060), (7.4 * q, -0.090), (8.5 * q, -0.060))]
FULL = lambda r: np.interp(r, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12), (0.002, 0.005, 0.008, 0.010, 0.008, 0.008, 0.010, 0.013, 0.019, 0.018, 0.0)).astype(F)                      # noqa: E731
TOP = gs.Top(BODY, 0.015, 0.012, hang, FOLD_F, FOLD_B, CROOK, DRAPE, FULL, neck=(1.462, 1.515), side=0.100, loose=0.010, ribs=18, hem=48, cuff=-0.006)


def roll():
    sec = [(0.9, -0.012, 0.9, -0.012), (0.35, 0.004, 0.55, 0.0), (0.0, 0.006, 0.10, 0.0), (0.0, 0.014, 0.0, 0.0), (0.04, 0.027, 0.04, 0.0), (0.22, 0.036, 0.30, 0.0), (0.48, 0.038, 0.62, 0.0), (0.72, 0.030, 0.92, 0.0), (0.95, -0.004, 1.0, -0.012)]
    slump = lambda i, a: -0.0050 * np.exp(-((i - 5.5 - 0.5 * np.sin(a * 2.3 + 0.6)) / 0.36) ** 2) + 0.004 * np.sin(a * 3 + i)       # noqa: E731
    return gs.neck_band(ME, TOP, sec, "roll", 1.578, 0.030, 26, 0.0042, 11, slump)


# ---------------------------------------------------------------- hair
def strands_():
    L = hr.Locks("hair", 5)
    f = HEAD.bone
    rng = np.random.default_rng(9)
    j = lambda k: float(rng.normal(0, k))                                                         # noqa: E731
    B = BUN

    def back(az, z, w, thick, tone, up=1.0):
        """From the hairline to the bun, over the skull."""
        o = A(0, 0.03, 0.08)
        a = np.radians(az)
        p0 = A(0.36 * np.sin(a), -0.40 * np.cos(a), z)
        t = np.linspace(0, 1, 6)[:, None]
        way = s.unit(s.unit(p0 - o) * (1 - t) + s.unit(B - A(0, 0.02, 0.03) - o) * t)
        P = o + way * b.reach(f, np.tile(o, (6, 1)), way, 0.9)[:, None]
        N = s.unit(s.grad(f, P, 0.01))
        L.add(gs.lie(f, P, N, body, np.array([-0.9, 0.62, 0.84, 0.90, 0.90, 0.84]) * up), N, w, thick, 8, tone=tone, root=0.5, point=0.5)
    for sg in (-1, 1):
        for az, z, w, tn in ((12, 0.276, 0.052, 0.05), (34, 0.246, 0.056, -0.02), (56, 0.122, 0.052, 0.04), (76, -0.030, 0.044, -0.04), (112, -0.150, 0.050, 0.02), (146, -0.250, 0.052, -0.03)):
            back((az + j(2.5)) * sg, z, w + j(0.004), 0.017, tn + j(0.03), 1.0 + j(0.08))
    # what has come loose: a strand before each ear, not alike, and wisps at the nape
    for sg, pts in ((1, ((40, 0.205), (54, 0.120), (64, 0.000), (69, -0.130), (66, -0.250), (60, -0.315))), (-1, ((48, 0.170), (60, 0.080), (68, -0.030), (72, -0.150), (70, -0.215)))):
        p = np.array(pts, F)
        P, N = hr.over(f, p[:, 0] * sg, p[:, 1], np.interp(np.linspace(0, 1, len(p)), (0, 0.2, 0.7, 1), (-0.012, 0.026, 0.026, 0.030)))
        L.add(P, N, 0.021, 0.013, 6, tone=0.05, root=0.30, point=0.05)
    for az, d in ((168, -7), (-158, 6), (-176, 4)):
        P, N = hr.over(f, (az, az + d * 0.3, az + d * 0.8, az + d * 1.6), (-0.255, -0.310, -0.355, -0.390), (0.004, 0.016, 0.012, 0.022))
        L.add(P, N, 0.018, 0.009, 3, tone=0.0, root=0.7, point=0.05)
    return L


def bun():
    """The hair wound round on itself: one thick strand going round and in, its edges deep."""
    rows, m = 9, 20
    M = s.frame(WAY, (0, -1, 0))
    i, j = np.meshgrid(np.arange(rows), np.arange(m), indexing="ij")
    i, j = i.ravel().astype(F), j.ravel().astype(F)
    a = 2 * np.pi * j / m
    Q = b.sheet(rows, m, True).tolist() + [[(rows - 1) * m + k, (rows - 1) * m + (k + 1) % m, rows * m, rows * m] for k in range(m)]
    i, a = np.append(i, rows), np.append(a, 0)
    ca, sa = np.cos(a), np.sin(a)
    ca[-1] = sa[-1] = 0
    p = b.Piece("bun", np.zeros((len(i), 3)), np.ones((len(i), 3)), Q, at=dict(i=i, ca=ca, sa=sa))
    p.seams = {(k * m, (k + 1) * m) for k in range(rows - 1)} | {((rows - 1) * m, rows * m)}

    def put(p):
        a = np.arctan2(p.at["sa"], p.at["ca"])
        t = p.at["i"] / rows
        g = np.radians(-48 + 138 * t)
        r0 = 0.172 * np.cos(g)
        h0 = 0.128 * np.sin(g)
        w = (a / (2 * np.pi) + t * 2.35) % 1.0                                                    # where across the strand: it goes round a little over twice
        e = np.minimum(w, 1 - w)
        rel = 0.026 * np.sqrt(np.clip(e / 0.5, 0, 1)) - 0.012
        rel = rel + 0.0040 * np.sin(w * 2 * np.pi * 4 + a) + 0.012 * np.sin(a * 2 + 0.7) * np.cos(g)
        rel = rel * s.step(1.0, 0.90, t) + 0.006 * s.step(0.9, 1.0, t)
        n = np.stack([np.sin(g), np.cos(g) * np.cos(a), np.cos(g) * np.sin(a)], 1)
        P = np.stack([h0, r0 * np.cos(a), r0 * np.sin(a)], 1) + n * rel[:, None]
        p.at["w"] = e.astype(F)
        p.at["st"] = (0.5 + 0.5 * np.sin(w * 2 * np.pi * 5 + a * 2 + 2 * s.noise(P, 14, 2))).astype(F)
        c = BUN + WAY * 0.040
        p.O, p.D = world((c + (P * 0.2) @ M).astype(F)), (n @ M).astype(F)
        p.P = world((c + P @ M).astype(F))
        return p
    return p, put


def pin():
    c = BUN + WAY * 0.045
    pts = [c + A(-0.262, -0.010, 0.120), c + A(-0.246, -0.008, 0.113), c + A(-0.228, -0.006, 0.105), c + A(-0.205, -0.004, 0.096), c + A(0.0, 0.010, 0.010), c + A(0.215, 0.022, -0.085)]
    p, put = gs.sweep(pts, [0.004, 0.030, 0.026, 0.0125, 0.0110, 0.0060], 6, 8, "pin")

    def out(p):
        put(p)
        p.O, p.P = world(p.O), world(p.P)
        return p
    return p, out


def hoops():
    ps = []
    for sg in (1, -1):
        c = A(sg * 0.318, 0.016, -0.235)
        t = 2 * np.pi * np.arange(10) / 10
        r = b.ringed(c + np.stack([t * 0 + 0.008 * sg * np.cos(t), np.sin(t) * 0.040, np.cos(t) * 0.040], 1), 4, 0.0085, name="ring")
        ps.append(r)
    p = b.join(ps, "ring")
    return p, ME.moved


BROWS = ((0.054, 0.122, 0.112, 0.128, 0.0095), (0.092, 0.172, 0.122, 0.140, 0.0100), (0.142, 0.226, 0.137, 0.130, 0.0088), (0.196, 0.256, 0.135, 0.104, 0.0066))
PARTS = dict(
    head=(ME.head, "whole", 3, dict(dense=3.0, full=True)), ear=(ME.ear, "mirror", 2, dict(dense=2.2)), lid=(ME.lid, "mirror", 2, dict(dense=2.8)), eye=(ME.eye, "mirror", 2, dict(dense=3.0)), teeth=(ME.teeth, "one", 2, dict(dense=1.0)),
    hand=(ME.hand, "mirror", 3, dict(dense=2.3)), top=(TOP.trunk, "whole", 3, dict(dense=1.25, calm=6)), sleeve=(TOP.sleeve, "mirror", 3, dict(dense=1.5, calm=6)), roll=(roll, "mirror", 3, dict(dense=1.5)),
    hair=(ME.locks(strands_), "one", 2, dict(dense=1.6, strips=5, strip=(0.056, 0.26), group="soft")), bun=(bun, "one", 3, dict(dense=1.6, group="soft")), pin=(pin, "one", 1, dict(dense=1.0, group="soft")), ring=(hoops, "one", 1, dict(dense=0.8, group="soft", sees=False)),
    brow=(ME.eyebrows(BROWS, 0.0065), "one", 1, dict(dense=1.6, strips=1, strip=(0.030, 0.10), group="soft")))

# ---------------------------------------------------------------- paint
CRIM, DARK, INK = ("#4a1015", "#a32b2f", "#de6d5c"), ("#3c0c11", "#84222a", "#c0524c"), ("#0d0a11", "#2c2632", "#6b6074")
CREAM = "#f0d8b4"


def yoke(P):
    """How far down from the neck, over the shoulders: the pattern goes round in rings; and the way round."""
    X = P - A(0, 0.030, 1.545)
    return s.norm(X * A(1, 1.10, 1.0)), np.arctan2(X[:, 0], -X[:, 1])


def knit(c, P, a=None, z=None):
    """The pattern: two dark lines with a row of diamonds between, cream dots under them, points running down."""
    d, w = yoke(P)
    n = 26
    x = np.abs(np.mod(w / (2 * np.pi) * n, 1.0) - 0.5) * 2                                        # 1 between two diamonds, 0 in the middle of one
    front = s.step(1.20, 1.24, P[:, 2])
    k = lambda m: np.clip(m, 0, 1) * front                                                       # noqa: E731
    c = pt.over(c, INK[1], 0.94 * k(s.step(0.0050, 0.0030, np.abs(d - 0.158))))
    c = pt.over(c, INK[1], 0.94 * k(s.step(0.0050, 0.0030, np.abs(d - 0.232))))
    c = pt.over(c, INK[1], 0.94 * k(s.step(0.0025, -0.0025, np.abs(d - 0.195) / 0.029 * 0.03 - 0.03 * (1 - x) * 0.92)))
    c = pt.over(c, CREAM, 0.90 * k(s.step(0.0020, -0.0020, np.abs(d - 0.195) / 0.029 * 0.03 - 0.03 * (0.36 - x))))
    c = pt.over(c, CREAM, 0.85 * k(s.step(0.0052, 0.0036, np.hypot(d - 0.251, (1 - x) * 0.030))))
    return pt.over(c, INK[1], 0.90 * k(s.step(0.0020, -0.0020, (d - 0.262) - 0.034 * (0.72 - x))) * (d > 0.262))


def paint(name, P, N, at):
    if name in ("head", "ear", "lid", "eye", "hand", "teeth"):
        return ME.paint_skin(name, P, N, at)
    if name == "hair":
        return ME.paint_hair(name, P, N, at, (-0.10, -0.03, 0.03, 0.08, 0.14))
    if name == "brow":
        return ME.paint_hair(name, P, N, at, (-0.10,))
    n = len(P)
    k = pt.Look(P, N, at)
    if name == "bun":
        t = np.clip(0.10 + 0.42 * np.sqrt(np.clip(at["w"] / 0.5, 0, 1)) + 0.26 * at["st"] + 0.25 * k.mid, 0, 1)
        d, m, l = (pt.hexa(x) for x in COL["hair"])
        c = np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1)) * (0.60 + 0.40 * np.clip(k.ao * 1.1, 0, 1))[:, None]
        return c, 0.50 - 0.08 * at["st"], np.zeros(n, F), None
    if name == "pin":
        return k.three(("#5a0e12", "#b3282e", "#f08074"), 24, 0.08), np.full(n, 0.26), np.zeros(n, F), None
    if name == "ring":
        return k.three(("#6a4412", "#d3a040", "#ffeaa8"), 24, 0.08), np.full(n, 0.26), np.full(n, 0.9, F), None
    if name == "roll":
        a = np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 0.034))
        c, rough, metal, bump = gs.cloth(k, INK, 4, 10)
        return pt.over(c, INK[0], 0.5 * s.step(0.1, -0.9, np.cos(a * 26))), rough, metal, bump
    c, rough, metal, bump = gs.cloth(k, CRIM, 2, 7, 0.11)
    c = knit(c, P)
    if name == "top":
        z, al = P[:, 2], np.arctan2(P[:, 0], -P[:, 1])
        c = gs.knitted(c, P, N, CRIM, al * 0.17, z, 0.26, 0.019)
        rb = (1 - s.step(0.862, 0.880, z)) * (at["in"] < 0.5)
        c = pt.mix(c, ribbed(k, np.cos(al * TOP.hem)), rb)
    if name == "sleeve":
        r, t = at["row"], np.arctan2(at["sa"], at["ca"])
        c = gs.knitted(c, P, N, CRIM, t * 0.08, r * 0.045, 0.26, 0.019)
        x = np.abs(np.mod(t / (2 * np.pi) * 11, 1.0) - 0.5) * 2
        c = pt.over(c, INK[1], 0.94 * np.maximum(s.step(0.085, 0.05, np.abs(r - 8.55)), s.step(0.085, 0.05, np.abs(r - 7.55))) * 1.0)
        c = pt.over(c, INK[1], 0.94 * s.step(0.04, -0.04, np.abs(r - 8.05) - 0.36 * (1 - x) * 0.95))
        c = pt.over(c, CREAM, 0.90 * s.step(0.04, -0.04, np.abs(r - 8.05) - 0.36 * (0.36 - x)))
        c = pt.mix(c, ribbed(k, np.cos(t * TOP.ribs)), s.step(9.6, 9.9, r) * (at["in"] < 0.5))
    return c, rough, metal, bump


def ribbed(k, w):
    return pt.over(k.three(DARK, 14, 0.08, 0.10, 0.45, 0.6, 0.55, 5), DARK[0], 0.5 * s.step(0.1, -0.9, w))


density, cut, spread = ME.density, ME.cut, ME.spread


def weights(name, P, p):
    if name == "top":
        return TOP.bones(P)
    if name == "sleeve":
        return TOP.arm_bones(P, p.at["row"])
    if name == "roll":
        k = 0.75 * s.step(1.455, 1.560, P[:, 2])
        return {"chest": 1 - k, "neck": k}
    return ME.weights(name, P, p)


FILE, NAME, IRIS = "folk__p1.glb", "p1", 30.0
REST = dict(l=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6), r=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6))
