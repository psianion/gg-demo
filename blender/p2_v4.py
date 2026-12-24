"""The monk's player. A young man, dark-skinned, black curls cut short and faded at the sides and the nape; a saffron
sweatshirt with a navy band across the chest and round the sleeves, navy ribbing. A long face: broad cheekbones, a strong
jaw, a wide nose, full lips that rest in half a smile.

What he is made to do: sit tall with both hands round a mug, drink from it, raise it as a toast and knock on the table, get up
off his seat to see, turn aside and say something to the bard's player.

Measures (the party's size, gm_seat_v4.U to the room's metre; a head is 0.474): eye 1.829, chin 1.59, shoulder joint 1.443 and
0.205 out, elbow 1.379 and 0.396 out, wrist 0.59 in front; shoulders 0.62 wide. Hand 0.26, 0.55 of a head: the rig's own bones.
Worn from the skin out: sweatshirt (heavy jersey, 0.013), its crew collar.
"""
import numpy as np

import gm_seat_v4 as gs
import hair_v4 as hr
import hand_v3 as hv
import head_v4 as hd
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

WHO = "p2"
H, U = 0.474, gs.U
BODY = gs.Sitter(WHO, wide=0.96, deep=0.97, limb=0.98)
NECK = ((0, 0.075, -0.20), (0, 0.130, -0.90))
HEAD = gs.Head(
    pads=(((0.190, -0.130, -0.182), (0.086, 0.156, 0.126), 0.10), ((0.156, -0.312, -0.096), (0.104, 0.070, 0.062), 0.10)),
    skull=((0, 0.045, 0.165), (0.318, 0.430, 0.335)), forehead=((0, -0.108, 0.176), (0.258, 0.292, 0.232)),
    glabella=(-0.366, 0.056), brow=((0.055, -0.368, 0.076), (0.130, -0.352, 0.100), (0.212, -0.290, 0.092), (0.262, -0.200, 0.048)), brow_r=(0.026, 0.030, 0.027, 0.023),
    maxilla=((0, -0.145, -0.130), (0.250, 0.236, 0.262)), malar=((0.164, -0.264, -0.112), (0.220, -0.206, -0.096), (0.266, -0.100, -0.068), (0.284, 0.010, -0.052)), malar_r=(0.040, 0.036, 0.019, 0.011), cheek_fat=0.050,
    jaw=((0.228, 0.050, -0.150), (0.216, 0.018, -0.312), (0.150, -0.150, -0.418), (0.058, -0.272, -0.468)), jaw_r=(0.034, 0.038, 0.038, 0.040), mandible=((0, -0.074, -0.268), (0.236, 0.250, 0.206)),
    chin=((0, -0.298, -0.452), (0.068, 0.054, 0.054)), muzzle=((0, -0.250, -0.288), (0.142, 0.142, 0.124)), socket=((0.150, -0.424, 0.006), (0.100, 0.080, 0.054)),
    ridge=((0.040, -0.362), (0.005, -0.366), (-0.050, -0.400), (-0.112, -0.436), (-0.156, -0.458), (-0.178, -0.450), (-0.198, -0.420)), nose_w=((0.040, 0.024, 0.080), (0.000, 0.019, 0.066), (-0.050, 0.025, 0.066), (-0.112, 0.029, 0.072), (-0.156, 0.037, 0.070), (-0.198, 0.026, 0.060)), nose_z=-0.194,
    tip=((0, -0.440, -0.154), (0.042, 0.033, 0.032)), wing=((0.060, -0.394, -0.166), (0.027, 0.044, 0.029)), hole=((0.0300, -0.424, -0.194), (0.0135, 0.025, 0.013)),
    eye=(0.1420, -0.302, 0.0), r=0.0775, wide=58, up=18.6, low=27.0, tilt=2.5, turn=7.0,
    mouth=dict(w=0.136, z=-0.296, smile=0.036, bow=0.008, up=0.038, low=0.045, fat_up=0.0150, fat_low=0.0185),
    neck=NECK, neck_r=(0.182, 0.194), neck_net=gs.neck_net(NECK), under=gs.bib(BODY, H, (0.1420, -0.302, 0.0)), sterno=0.034, adam=0.016, fold_deep=0.005, ear=(0.290, 0.052, -0.072))
COL = dict(skin=("#34190f", "#7a4a2e", "#b57e58"), warm="#8f4630", lash="#0c0706", rim="#6e3c2e", gap="#2a100d", hole="#200c08", hair=("#080606", "#231a18", "#5c473e"), palm="#b98b6c", line="#8a5a42")
hr.SEC = np.radians([-104, -46, 0, 46, 104])                                                       # a curl is small: four faces across
HANDS = hv.make(long=(0.88, 0.99, 0.91, 0.70), bone=0.8)
HZ = ((0, 24, 42, 54, 62, 70, 78, 90, 100, 120, 145, 180), (0.250, 0.246, 0.226, 0.170, 0.060, 0.050, -0.040, 0.020, -0.080, -0.210, -0.262, -0.275))


def body(L):
    """Short all round, a finger high on top, faded to nothing at the sides and the nape."""
    z = L[:, 2]
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    return 0.004 + (0.022 * s.step(-0.26, -0.12, z) * s.step(85, 115, az) + 0.016 * s.step(-0.20, 0.10, z) + 0.056 * s.step(0.02, 0.36, z + 0.10 * np.clip(-L[:, 1], 0, 0.4))) * gs.fade(L, HZ, 0.07)


def curls(P, f, seed=0):
    """Cells through space, one curl to each: how deep a point lies in its curl, and the line that winds in it."""
    q = P * f + seed * 7.7
    i = np.floor(q)
    best, c2 = np.full(len(P), 9.0, F), np.zeros((len(P), 3), F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + np.array([dx, dy, dz])
                c = j + 0.5 + 0.6 * (np.stack([s._hash(j + k * 31) for k in (1, 2, 3)], -1) - 0.5)
                r = s.norm(q - c)
                k = r < best
                best, c2 = np.where(k, r, best), np.where(k[:, None], c, c2)
    v = q - c2
    return np.clip(1 - best / 0.82, 0, 1), np.sin(np.arctan2(v[:, 0] + 0.4 * v[:, 1], v[:, 2] - 0.4 * v[:, 1]) + best * 9.0)


def mass(L):
    k, w = curls(L, 11.5)
    k2, w2 = curls(L, 24.0, 3)
    t = body(L)
    hi = s.step(0.006, 0.032, t)
    h = t * (0.55 + 0.55 * np.sqrt(k) * (0.35 + 0.65 * hi)) + (0.004 + 0.006 * hi) * np.sqrt(k2) + 0.0030 * w * hi
    return h, 0.22 + 0.32 * k * hi + 0.22 * k2 + 0.14 * (0.5 + 0.5 * w) * hi


ME = gs.Person(WHO, BODY, HEAD, H, COL, HANDS, HZ, mass, ("#efe5d8", "#5a3620", "#1a0d07", "#9a6638", 30.0, 13.0), lashes=0.8, nail="#c79c80", lips=("#6e3a2c", "#b87662"), under="#8e583a", blush=0.24, young=0.6, scalp=0.90, edge=0.014, nape=0.10, gloss=0.80)
AT, world, HAND, BONES = ME.AT, ME.world, ME.HAND, gs.BONES


# ---------------------------------------------------------------- the sweatshirt
def hang(P):
    return s.ell(P, (0, 0.004, 1.02), (0.182, 0.136, 0.235))


FOLD_F = [((0.195, 1.350), (0.150, 1.285), (0.085, 1.235)), ((0.205, 1.300), (0.172, 1.200), (0.110, 1.115)), ((0.195, 1.420), (0.140, 1.392), (0.085, 1.385)), ((0.200, 1.080), (0.130, 1.030), (0.040, 1.045))]
FOLD_B = [((0.215, 1.350), (0.165, 1.250), (0.125, 1.115)), ((0.215, 1.290), (0.195, 1.180), (0.175, 1.060)), ((0.205, 1.050), (0.130, 0.995), (0.045, 1.010))]
q = 0.05
CROOK = [((4.4 * q, 0.150), (3.7 * q, 0.070), (2.8 * q, 0.000)), ((4.5 * q, 0.160), (4.6 * q, 0.070), (4.7 * q, -0.030)), ((4.6 * q, 0.170), (5.5 * q, 0.085), (6.2 * q, 0.030)), ((4.4 * q, 0.175), (3.5 * q, 0.235), (2.7 * q, 0.290)), ((4.6 * q, 0.180), (5.4 * q, 0.240), (6.1 * q, 0.285))]
DRAPE = [((0.4 * q, 0.060), (1.3 * q, 0.030), (2.4 * q, 0.045)), ((0.5 * q, 0.240), (1.4 * q, 0.270), (2.6 * q, 0.262)), ((0.5 * q, -0.040), (1.5 * q, -0.085), (2.7 * q, -0.070)), ((5.8 * q, -0.200), (6.7 * q, -0.170), (7.8 * q, -0.190)), ((6.3 * q, 0.110), (7.2 * q, 0.090), (8.3 * q, 0.120))]
FULL = lambda r: np.interp(r, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12), (0.003, 0.008, 0.012, 0.015, 0.012, 0.011, 0.014, 0.018, 0.025, 0.023, 0.0)).astype(F)                      # noqa: E731
TOP = gs.Top(BODY, 0.018, 0.013, hang, FOLD_F, FOLD_B, CROOK, DRAPE, FULL, neck=(1.452, 1.512), side=0.108, loose=0.012, ribs=20, hem=50)


def collar():
    sec = [(0.96, -0.014, 1.0, -0.016), (0.90, -0.012, 1.0, 0.010), (0.82, -0.012, 1.0, 0.030), (0.80, -0.004, 1.0, 0.037), (0.84, 0.006, 1.0, 0.030), (0.92, 0.011, 1.0, 0.012), (0.98, 0.010, 1.0, -0.004), (1.0, -0.004, 1.0, -0.014)]
    return gs.neck_band(ME, TOP, sec, "collar", 1.56, 0.050, 34, 0.0034, 11)


def crop():
    """Single curls standing out of the rest, so the outline is made of curls and not of a cap."""
    L = hr.Locks("hair", 4)
    f = HEAD.bone
    rng = np.random.default_rng(12)
    n, k = 0, 0
    brow = [(az, z) for az, z in zip((-62, -47, -33, -20, -7, 6, 19, 32, 46, 60), (0.150, 0.235, 0.268, 0.282, 0.275, 0.286, 0.278, 0.272, 0.240, 0.160))] + [(az, 0.345) for az in (-40, -24, -8, 9, 26, 41)]
    while n < 146 and k < 1600:
        if k < len(brow):                                                                       # over the brow first, so the hairline is made of them
            P, _ = hr.over(f, [brow[k][0] + float(rng.normal(0, 2))], [brow[k][1] + float(rng.normal(0, 0.006))], [0.0])
        else:                                                                                   # then spread evenly over the top, not in rows
            u, el = (k * 0.6180339) % 1.0, -0.52 + 1.52 * ((k * 0.7548777) % 1.0)
            a = 2 * np.pi * u
            way = s.unit(A(np.cos(a) * np.sqrt(1 - el * el), np.sin(a) * np.sqrt(1 - el * el), el))
            o = A(0, 0.03, 0.10)
            P = (o + way * b_reach(f, o, way))[None]
        k += 1
        if k > len(brow) and P[0, 1] < -0.26 and P[0, 2] < 0.38 or P[0, 2] < (0.150 if P[0, 1] < 0.09 else -0.19) or gs.fade(P, HZ, 0.09)[0] < 0.22:
            continue
        N = s.unit(s.grad(f, P, 0.01))[0]
        T = s.unit(np.cross(N, rng.normal(size=3)))
        S = np.cross(N, T)
        g = (1.25 + float(rng.normal(0, 0.18))) * (0.74 + 0.26 * float(s.step(0.00, 0.30, P[0, 2])))
        P0 = P[0] + N * (float(body(P)[0]) * 0.55 - 0.005)
        c = [P0 - T * 0.030 * g, P0 + N * 0.026 * g - T * 0.012 * g + S * 0.010, P0 + N * 0.032 * g + T * 0.022 * g, P0 + N * 0.010 * g + T * 0.042 * g - S * 0.012, P0 - N * 0.012 + T * 0.030 * g - S * 0.020]
        out = [s.unit(N - T * 1.2), s.unit(N - T * 0.4), s.unit(N + T * 0.5), s.unit(N * 0.3 + T), s.unit(T - N * 0.8)]
        L.add(c, out, 0.036 * g, 0.019, 2 if P[0, 1] > 0.12 else 3, tone=float(rng.normal(0.02, 0.04)), root=0.9, point=0.75)
        n += 1
    return L


def b_reach(f, o, way):
    import base_v4 as b
    return float(b.reach(f, o[None], way[None], 0.9)[0])


BROWS = ((0.046, 0.122, 0.088, 0.110, 0.0135), (0.095, 0.180, 0.102, 0.122, 0.0135), (0.148, 0.232, 0.116, 0.100, 0.0105))
PARTS = dict(
    head=(ME.head, "whole", 3, dict(dense=3.0, full=True)), ear=(ME.ear, "mirror", 2, dict(dense=2.2)), lid=(ME.lid, "mirror", 2, dict(dense=2.8)), eye=(ME.eye, "mirror", 2, dict(dense=3.0)), teeth=(ME.teeth, "one", 2, dict(dense=1.0)),
    hand=(ME.hand, "mirror", 3, dict(dense=2.3)), top=(TOP.trunk, "whole", 3, dict(dense=1.15, calm=6)), sleeve=(TOP.sleeve, "mirror", 3, dict(dense=1.4, calm=6)), collar=(collar, "mirror", 3, dict(dense=1.4)),
    hair=(ME.locks(crop), "one", 2, dict(dense=1.5, strips=4, strip=(0.034, 0.075), group="soft")), brow=(ME.eyebrows(BROWS), "one", 1, dict(dense=1.6, strips=1, strip=(0.034, 0.10), group="soft")))

# ---------------------------------------------------------------- paint
SAFF, NAVY, PALE = ("#80500c", "#dca32a", "#fbdc82"), ("#10162c", "#2f3b62", "#6b7bae"), "#fbeec6"


def paint(name, P, N, at):
    if name in ("head", "ear", "lid", "eye", "hand", "teeth"):
        return ME.paint_skin(name, P, N, at)
    if name == "hair":
        c, rough, metal, bump = ME.paint_hair(name, P, N, at, (0.0, 0.05, 0.10, 0.15))
        return c, rough + 0.16, metal, bump
    if name == "brow":
        return ME.paint_hair(name, P, N, at, (-0.10,))
    k = pt.Look(P, N, at)
    if name == "collar":
        a = np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 0.034))
        _, rough, metal, bump = gs.cloth(k, NAVY, 4, 10)
        return ribbed(k, np.cos(a * 30)), rough, metal, bump
    c, rough, metal, bump = gs.cloth(k, SAFF, 2, 7, 0.08)
    navy = k.three(NAVY, 9, 0.07, 0.10, 0.45, 0.62, 0.55, 6)
    c = c * (0.965 + 0.07 * s.noise(P, 90, 7))[:, None]
    if name == "top":
        z, al = P[:, 2], np.arctan2(P[:, 0], -P[:, 1])
        d = np.abs(z - 1.212)
        c = pt.mix(c, navy, s.step(0.0400, 0.0365, d))
        c = pt.over(c, PALE, 0.92 * s.step(0.0072, 0.0046, np.abs(d - 0.0510)))
        c = pt.mix(c, ribbed(k, np.cos(al * TOP.hem)), (1 - s.step(0.862, 0.880, z)) * (at["in"] < 0.5))
        c = pt.over(c, SAFF[0], 0.30 * pt.line(at["rim"] - 0.66, 0.030) * pt.dashes(z * 34, 1.0))
    if name == "sleeve":
        r, t = at["row"], np.arctan2(at["sa"], at["ca"])
        d = np.abs(r - 2.30)
        c = pt.mix(c, navy, s.step(0.46, 0.42, d))
        c = pt.over(c, PALE, 0.92 * s.step(0.085, 0.055, np.abs(d - 0.58)))
        c = pt.mix(c, ribbed(k, np.cos(t * TOP.ribs)), s.step(9.6, 9.9, r) * (at["in"] < 0.5))
    return c, rough, metal, bump


def ribbed(k, w):
    return pt.over(k.three(NAVY, 14, 0.08, 0.10, 0.45, 0.6, 0.55, 5), NAVY[0], 0.5 * s.step(0.1, -0.9, w))


density, cut, spread = ME.density, ME.cut, ME.spread


def weights(name, P, p):
    if name == "top":
        return TOP.bones(P)
    if name == "sleeve":
        return TOP.arm_bones(P, p.at["row"])
    if name == "collar":
        k = 0.35 * s.step(1.450, 1.520, P[:, 2])
        return {"chest": 1 - k, "neck": k}
    return ME.weights(name, P, p)


FILE, NAME, IRIS = "folk__p2.glb", "p2", 30.0
REST = dict(l=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6), r=dict(f=(18, 26, 16), more=(0, 4, 8, 12), close=0.45, t=(6, 8, 10), across=6))
