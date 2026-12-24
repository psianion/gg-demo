"""The proposed room: the GM and the four players rebuilt in the party's family, and everything on the table.

    node live.mjs run room_v2.py GG_RUN=room GG_STEPS="build shots" GG_IDS=

Same places and sizes as room.py (metres): the table's top at 0.75, the laptop, its screen and its tilt, the lamp, the
bowl, and every person's seat and head pivot, so the camera moves and head turns on the page still hold. A person is
two pieces, body and head. The players wear their characters' colours: p1 the warlock's, p2 the monk's, p3 the
bard's, p4 the fighter's; the GM has the goblin's green and a pair of ears on his hood.
"""
import importlib
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import goblin_lp as gl  # noqa: E402
import goblin_v2 as g2  # noqa: E402
import kit_v2 as k2  # noqa: E402
import party_lp as pl  # noqa: E402
import party_v2 as pv  # noqa: E402
import review as rv  # noqa: E402

for _m in (k2, g2, pv):                                      # paints fresh from the scripts, whatever ran before
    importlib.reload(_m)

V, TAU, T, mix = Vector, math.tau, k2.T, k2.mixp
gm = gl.gm
TOP = 0.75
HEAD = V((0, -0.005, 0.95))
P = k2.PAINTS
P.update({
    "s1": ("#d9a27a", 0.1), "s1d": ("#a86f4f", 0.05), "s1l": ("#c9725c", 0.12), "s2": ("#c08457", 0.1), "s2d": ("#8a5836", 0.05), "s2l": ("#a65c46", 0.12), "s3": ("#8a5939", 0.12), "s3d": ("#5a3722", 0.06), "s3l": ("#7a4032", 0.12),
    "s4": ("#f0c29c", 0.1), "s4d": ("#c58c68", 0.05), "s4l": ("#d97f6a", 0.12), "s5": ("#a8714a", 0.1), "s5d": ("#74492d", 0.05), "s5l": ("#8f4f3c", 0.12),
    "h_dark": ("#33241d", 0.12), "h_darkl": ("#5b4233", 0.12), "h_darkd": ("#1c1310", 0.05), "h_blk": ("#241d22", 0.15), "h_blkl": ("#4a3d48", 0.15), "h_blkd": ("#120e11", 0.06),
    "gm_g": ("#4f8a45", 0.0), "gm_gl": ("#78b45c", 0.0), "gm_gd": ("#2f5a33", 0.0), "tee": ("#efe5cf", 0.0), "tee_d": ("#c4b593", 0.0), "blk": ("#2f2a38", 0.0), "blk_l": ("#4f475d", 0.0), "blk_d": ("#1b1822", 0.0),
    "alu": ("#9fa3b3", 0.6), "alu_l": ("#d3d6de", 0.65), "alu_d": ("#666a7a", 0.5), "keys": ("#2b2b35", 0.3), "keys_l": ("#4b4c5b", 0.35), "bezel": ("#17171d", 0.6), "screen": ("#2a4d56", 0.7),
    "glass": ("#2f8a4a", 0.7), "glass_l": ("#63bf6e", 0.75), "glass_d": ("#1c5932", 0.6), "sheet": ("#fbf3dc", 0.0), "sheet_d": ("#d9caa4", 0.0), "pen_y": ("#f4bc2c", 0.3), "pen_r": ("#d2503f", 0.25),
    "bowl_b": ("#3f63a0", 0.6), "bowl_l": ("#7a9fd6", 0.6), "crisp": ("#f3b732", 0.05), "crisp_o": ("#e2762a", 0.05), "crisp_l": ("#fbd975", 0.05), "mug_r": ("#b9402f", 0.6), "mug_g": ("#4f8a55", 0.6), "mug_y": ("#dfa52f", 0.6), "mug_p": ("#765a9c", 0.6), "mug_t": ("#2f7a7a", 0.6), "tea": ("#6e3a1c", 0.6), "cocoa": ("#4f2b1b", 0.5),
    "biscuit": ("#c98a45", 0.0), "biscuit_d": ("#7a4522", 0.05), "china": ("#efe9dc", 0.6),
})
k2.GLOW["bulb"] = ("#ffe2a2", 1.0)

PEOPLE = dict(
    dm=dict(at=(-0.78, -0.70), look_at=(-0.10, -0.26), skin=("s1", "s1d", "s1l"), hair=("h_dark", "h_darkl", "h_darkd"), iris="b_iris", top=("gm_g", "gm_gl", "gm_gd"), bulk=1.10, title="The GM", id="R1",
            F=dict(skin="b_skin", lo="b_lo", lip="b_lip", hair="b_hair", iris="b_iris", jaw=1.05, brow=1.25, brow_tilt=2, smile=0.020, open=0.008, mouth_w=0.062, nose_wide=1.15),
            text="A green hoodie with goblin ears on the hood, round glasses, a full beard and a grin. Hands at the keys."),
    p1=dict(at=(-0.66, 0.59), skin=("s2", "s2d", "s2l"), hair=("h_blk", "h_blkl", "h_blkd"), iris="t_iris", top=("blk", "blk_l", "blk_d"), bulk=0.90, title="The warlock's player", id="R2",
            F=dict(skin="t_skin", lo="t_lo", lip="t_lip", hair="t_hair", iris="t_iris", jaw=0.88, brow=0.75, brow_tilt=7, smile=0.012, mouth_w=0.052, nose_wide=0.85, neck=0.85, eye=0.035),
            text="Charcoal hoodie with a crimson lining, long black hair, and a headband with small horns."),
    p2=dict(at=(-0.24, 0.87), skin=("s3", "s3d", "s3l"), hair=("h_blk", "h_blkl", "h_blkd"), iris="e_iris", top=("robe", "robe_l", "robe_d"), bulk=0.96, title="The monk's player", id="R3",
            F=dict(skin="e_skin", lo="e_lo", lip="e_lip", hair="e_hair", iris="e_iris", jaw=0.98, brow=1.0, brow_tilt=2, smile=0.018, open=0.006, mouth_w=0.058, nose_wide=1.2),
            text="A saffron jumper with a blue band, a top-knot, a string of wooden beads."),
    p3=dict(at=(0.24, 0.87), skin=("s4", "s4d", "s4l"), hair=("b_hair", "b_hair_l", "b_hair_d"), iris="b_iris", top=("teal", "teal_l", "teal_d"), bulk=0.92, title="The bard's player", id="R4",
            F=dict(skin="b_skin", lo="b_lo", lip="b_lip", hair="b_hair", iris="b_iris", jaw=0.92, brow=0.8, brow_tilt=0, smile=0.030, open=0.010, mouth_w=0.064, nose_wide=0.95, eye=0.035),
            text="A teal cardigan over a cream shirt, a wine scarf, long ginger hair and freckles."),
    p4=dict(at=(0.66, 0.59), skin=("s5", "s5d", "s5l"), hair=("h_dark", "h_darkl", "h_darkd"), iris="o_iris", top=("plate", "plate_l", "plate_d"), bulk=1.24, title="The fighter's player", id="R5",
            F=dict(skin="o_skin", lo="o_lo", lip="o_lip", hair="o_hair", iris="o_iris", jaw=1.18, chin=0.008, brow=1.25, brow_tilt=3, nose_wide=1.3, smile=0.010, mouth_w=0.066, neck=1.35),
            text="Big shoulders in a purple jacket with crimson sleeves and pale cuffs, a backward cap, a short beard."),
)


def seat(at, look):
    d = V((look[0] - at[0], look[1] - at[1], 0))
    return Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(math.atan2(d.x, -d.y), 4, "Z")


# ---------------------------------------------------------------- a person
def hand(b, s, skin, light, dark, pose="flat"):
    """A hand resting on the table: back, knuckles, four fingers in two joints, a thumb."""
    c = V((s * 0.105, -0.372, 0.778))
    b.box((0.066, 0.074, 0.030), T(c.x, c.y, c.z, rz=s * 14, rx=4), skin, ch=0.010, taper=(0.92, 0.9))
    for k in range(4):
        x = (k - 1.5) * 0.0165
        L = (0.042, 0.050, 0.047, 0.036)[k if s > 0 else 3 - k]
        a = c + V((x + s * 0.010, -0.034, 0.004))
        curl = pose == "curl"
        m = a + V((x * 0.2 + s * -0.004, -L * (0.55 if curl else 0.75), 0.010 if curl else 0.002))
        e = m + V((s * -0.006, -L * (0.15 if curl else 0.62), -0.030 if curl else -0.014))
        b.ball(a + V((0, 0.004, 0.008)), 0.0092, 1, light)
        b.tube([a + V((0, 0.010, 0)), m, e], [0.0098, 0.0094, 0.0062], 5, [skin, dark], ref=(1, 0, 0))
    a = c + V((-s * 0.028, 0.008, -0.002))
    b.tube([a + V((s * 0.012, 0.012, 0)), a + V((-s * 0.014, -0.022, 0.002)), a + V((-s * 0.013, -0.052, -0.008))], [0.0125, 0.0115, 0.0068], 5, [skin, dark])


def body_of(b, name, spec):
    c0, l0, d0 = spec["top"]
    k = spec["bulk"]
    skin, dark, lip = spec["skin"]
    bm = bmesh.new()
    gm._ball(bm, (0, 0.010, 0.560), (0.155 * k, 0.112 * k, 0.150), seg=18)
    gm._ball(bm, (0, 0.006, 0.645), (0.150 * k, 0.110 * k, 0.130), seg=18)
    gm._ball(bm, (0, 0.000, 0.730), (0.158 * k, 0.108 * k, 0.130), seg=20)
    for s in (-1, 1):
        gm._ball(bm, (s * 0.135 * k, 0.0, 0.815), 0.062 * k, seg=14)
        gl.chain(bm, [((s * 0.145 * k, -0.005, 0.812), 0.056 * k), ((s * 0.195 * k, -0.080, 0.780), 0.050 * k), ((s * 0.205, -0.165, 0.790), 0.049 * k), ((s * 0.160, -0.265, 0.796), 0.043 * k), ((s * 0.120, -0.335, 0.790), 0.036 * k)])
        gm._ball(bm, (s * 0.165, -0.215, 0.778), (0.050, 0.045, 0.034), seg=10)              # the sleeve bunching at the elbow
        gl.chain(bm, [((s * 0.055, -0.095, 0.835), 0.016), ((s * 0.100, -0.105, 0.740), 0.018), ((s * 0.070, -0.110, 0.640), 0.014)], seg=8)      # folds
    gl.chain(bm, [((0, 0.0, 0.845), 0.075 * k), ((0, -0.004, 0.885), 0.052)])
    o = gl.lowpoly("v2_seated", bm, 760, voxel=0.0085, soften=3)
    gl.cut(o, (0, 0, 0.440), (0, 0, -1))
    sleeve = ("crimson", "crimson_l", "crimson_d") if name == "p4" else (c0, l0, d0)

    def tone(c, n, nm, own):
        x = sleeve if abs(c.x) > 0.135 * k and c.y < 0.03 and c.z > 0.70 else (c0, l0, d0)
        return mix(x[0], x[1], 0.9 * n.z) if n.z > 0 else mix(x[0], x[2], -0.9 * n.z)
    b.take(o, tone, Matrix.Identity(4))
    t = g2.tree_of(o)
    front = lambda x, z: t.ray_cast(V((x, -0.60 if abs(x) < 0.09 else -0.130, z)), V((0, 1, 0)))[0] or V((x, -0.11, z))    # noqa: E731
    b.tube([V((0, 0.0, 0.850)), V((0, -0.006, 0.955))], [0.050 * k ** 0.5, 0.044 * k ** 0.5], 9, skin)
    for s in (-1, 1):
        hand(b, s, skin, mix(skin, "white", 0.2), dark, "curl" if (name in ("p1", "p4") and s > 0) else "flat")
        w = V((s * 0.119, -0.338, 0.789))
        d = V((-s * 0.045, -0.070, -0.004)).normalized()
        cuff = {"dm": l0, "p1": "crimson", "p2": "sash", "p3": "shirt", "p4": "tee"}[name]
        b.tube([w - d * 0.016, w + d * 0.012], [0.041 * k ** 0.6, 0.038 * k ** 0.6], 8, cuff, caps=("ink", "ink"))
    if name == "dm":
        for s in (-1, 1):                                    # drawstrings, a pocket, the hood thrown back with its ears
            p = front(s * 0.024, 0.845)
            b.tube([p + V((0, -0.004, 0.012)), front(s * 0.028, 0.790) + V((0, -0.008, 0)), front(s * 0.030, 0.730) + V((0, -0.008, 0))], 0.0040, 4, "tee")
            b.tube([front(s * 0.030, 0.730) + V((0, -0.008, 0)), front(s * 0.030, 0.712) + V((0, -0.008, 0))], 0.0062, 5, "brass")
            e = V((s * 0.082, 0.062, 0.895))
            b.tube([e, e + V((s * 0.060, 0.012, 0.030)), e + V((s * 0.130, 0.018, 0.070))], [0.034, 0.030, 0.0], 4, [l0, c0], flat=0.42, ref=(0, 1, 0))
            b.tube([e + V((s * 0.015, -0.012, 0.0)), e + V((s * 0.060, -0.004, 0.028)), e + V((s * 0.110, 0.004, 0.058))], [0.018, 0.016, 0.0], 4, "g_ear", flat=0.4, ref=(0, 1, 0))
        hood(b, (c0, l0, d0), "gm_gd")
        b.prism([(-0.085, 0.030), (0.085, 0.030), (0.105, -0.050), (-0.105, -0.050)], 0.012, T(0, front(0, 0.60).y - 0.004, 0.600, rx=-4), l0, ch=0.004)
        M = g2.facing(front(-0.075, 0.770) + V((0, -0.004, 0)), V((-0.35, -1, 0.1)))         # a badge: a d20, a picture not a word
        d20_badge(b, M, 0.021, "gold", "crimson")
    if name == "p1":
        hood(b, (c0, l0, d0), "crimson")
        for s in (-1, 1):
            b.tube([front(s * 0.022, 0.845) + V((0, -0.004, 0.010)), front(s * 0.024, 0.770) + V((0, -0.008, 0))], 0.0038, 4, "crimson_l")
        p = front(0, 0.745)
        flame = [(0, 0.052), (0.016, 0.024), (0.030, 0.030), (0.028, -0.010), (0.012, -0.036), (-0.012, -0.036), (-0.028, -0.010), (-0.024, 0.016), (-0.010, 0.012)]
        b.prism(flame, 0.006, T(0, p.y - 0.005, 0.745, rx=-4), "crimson_l", ch=0)
        b.prism([(0, 0.016), (0.012, -0.008), (0, -0.026), (-0.012, -0.008)], 0.009, T(0, p.y - 0.005, 0.745, rx=-4), "gold", ch=0)
    if name == "p2":
        g2.girdle(b, t, 0.690, 0.735, 16, 0.004, "sash", c=(0, 0), thick=0.01, far=0.135, edge=0.3)
        g2.girdle(b, t, 0.742, 0.750, 16, 0.003, "tee", c=(0, 0), thick=0.01, far=0.135, edge=0.3)
        b.tube([V((math.sin(a) * 0.062, -0.004 - math.cos(a) * 0.058, 0.868)) for a in [j / 12 * TAU for j in range(13)]], 0.014, 5, "robe_l", close=(False, False))
        for j in range(15):
            a = j / 15 * TAU
            z = 0.868 - 0.060 * max(0, math.cos(a)) ** 1.4
            p = V((math.sin(a) * 0.080, -math.cos(a) * 0.074, z))
            if math.cos(a) > 0.3:
                p.y = min(p.y, front(p.x, z).y - 0.006)
            b.ball(p, 0.0105 if j else 0.0145, 1, "jade" if j == 0 else "bead_l" if j % 3 == 0 else "bead")
    if name == "p3":
        b.prism([(-0.040, 0.085), (0.040, 0.085), (0.030, -0.200), (-0.030, -0.200)], 0.014, T(0, front(0, 0.72).y + 0.001, 0.755, rx=-5), "shirt", ch=0.002)
        for s in (-1, 1):
            ps = [front(s * (0.046 - 0.010 * j / 4), 0.840 - 0.075 * j) + V((0, -0.005, 0)) for j in range(5)]
            b.tube(ps, 0.0085, 4, l0)
        for j in range(4):
            q = front(0.040 - 0.003 * j, 0.790 - 0.065 * j)
            b.lathe([(0.0075, 0), (0.005, 0.005)], 6, "brass", T(q.x, q.y - 0.013, q.z, rx=90))
        b.tube([V((math.sin(a) * 0.070, -0.004 - math.cos(a) * 0.066, 0.878 - 0.016 * math.cos(a))) for a in [j / 11 * TAU for j in range(12)]], 0.024, 6, lambda i, k_: "wine_l" if i % 3 else "wine", close=(False, False))
        for dx, L in ((0.018, 0.130), (0.046, 0.095)):
            b.box((0.032, 0.014, L), T(dx, -0.118, 0.862 - L / 2, rx=2, ry=-dx * 120), "wine" if dx > 0.03 else "wine_l", ch=0.003)
            for j in range(3):
                b.tube([V((dx + (j - 1) * 0.010, -0.118, 0.862 - L)), V((dx + (j - 1) * 0.011, -0.118, 0.846 - L))], [0.004, 0.001], 4, "gold")
    if name == "p4":
        b.tube([front(0, z) + V((0, -0.002, 0)) for z in (0.86, 0.79, 0.72, 0.65, 0.58, 0.50)], 0.006, 4, "brass")
        b.tube([V((math.sin(a) * 0.070, 0.0 - math.cos(a) * 0.066, 0.872 - 0.012 * math.cos(a))) for a in [j / 11 * TAU for j in range(12)]], 0.020, 6, "tee", close=(False, False))
        g2.girdle(b, t, 0.462, 0.512, 16, 0.005, "tee", c=(0, 0.01), thick=0.02, far=0.3, edge=0.4)
        M = g2.facing(front(0.082, 0.760) + V((0, -0.004, 0)), V((0.25, -1, 0.1)))           # an axe on the chest, a picture
        b.box((0.005, 0.006, 0.062), M @ T(0, 0, 0, ry=20), "wood_l", ch=0)
        b.prism([(0.002, 0.012), (0.026, 0.024), (0.026, -0.018), (0.002, -0.006)], 0.007, M @ T(0.006, 0, 0.018, ry=20), "steel_l", ch=0)


def hood(b, cols, lining):
    """A hood lying on the back of the neck."""
    c0, l0, d0 = cols
    n = 10
    rows = []
    for (r, y, z) in ((0.066, 0.004, 0.872), (0.098, 0.014, 0.915), (0.112, 0.030, 0.890), (0.108, 0.040, 0.820)):
        rows.append([V((math.sin(a) * r * 1.02, y - math.cos(a) * r * (1.0 if math.cos(a) < 0 else 0.86), z - 0.055 * max(0, math.cos(a)) - (0.012 if j % 2 else 0))) for j, a in enumerate([j / n * TAU for j in range(n)])])
    b.rings(rows, lambda i, k: lining if i == 0 else (l0 if (k % 3 == 0) else c0) if i == 1 else d0 if k % 4 == 1 else c0, (False, False), edge=[0, 0.7, 0])


def d20_badge(b, M, r, light, dark):
    b.prism([(math.sin(k / 6 * TAU) * r, math.cos(k / 6 * TAU) * r) for k in range(6)], 0.006, M, dark, ch=0)
    b.prism([(math.sin(k / 3 * TAU) * r * 0.62, math.cos(k / 3 * TAU) * r * 0.62) for k in range(3)], 0.009, M, light, ch=0)


def head_of(b, name, spec):
    F = spec["F"]
    hair = spec["hair"]

    def face(F_):
        parts = pl.head(dict(F_, faces=620))
        h, lo = F_["hair"], F_["hair"]
        cut = [((0, -0.115, 0.150), (0, -1, -0.50))]
        if name == "p2":
            parts.append(pl.cap("pl_hair", (0.196, 0.224, 0.196), (0, 0.040, 0.095), 220, cut, h, soften=3, extra=lambda bm: gl.chain(bm, [((0, 0.060, 0.270), 0.050), ((0, 0.080, 0.345), 0.082)])))
        elif name == "p1":
            def long_(bm):
                for s in (-1, 1):
                    gl.chain(bm, [((s * 0.150, 0.020, 0.020), 0.080), ((s * 0.185, 0.010, -0.180), 0.074), ((s * 0.170, -0.020, -0.330), 0.045)])
                gl.chain(bm, [((0, 0.160, 0.0), 0.130), ((0, 0.180, -0.230), 0.125), ((0, 0.160, -0.390), 0.070)])
                gm._ball(bm, (0.05, -0.135, 0.200), (0.130, 0.085, 0.055), seg=12)
            parts.append(pl.cap("pl_hair", (0.206, 0.236, 0.206), (0, 0.045, 0.100), 380, [((0, -0.150, 0.110), (0, -1, -0.25))], h, extra=long_, soften=7))
        elif name == "p3":
            def waves(bm):
                for s in (-1, 1):
                    gl.chain(bm, [((s * 0.150, 0.010, 0.050), 0.085), ((s * 0.195, 0.0, -0.110), 0.090), ((s * 0.170, 0.020, -0.270), 0.075), ((s * 0.200, 0.0, -0.360), 0.040)])
                gl.chain(bm, [((0, 0.150, 0.02), 0.140), ((0, 0.180, -0.200), 0.140), ((0, 0.170, -0.360), 0.090)])
                gl.chain(bm, [((0.09, -0.120, 0.235), 0.070), ((-0.06, -0.165, 0.200), 0.060), ((-0.15, -0.110, 0.110), 0.045)])
            parts.append(pl.cap("pl_hair", (0.210, 0.240, 0.210), (0, 0.045, 0.100), 420, [((0, -0.165, 0.130), (0, -1, -0.40))], h, extra=waves, soften=5))
        else:
            parts.append(pl.cap("pl_hair", (0.200, 0.230, 0.200), (0, 0.045, 0.100), 230, cut, h, soften=4, extra=(lambda bm: [gm._ball(bm, (x, -0.110 + 0.02 * abs(x) * 10, 0.225 - 0.2 * abs(x)), (0.060, 0.075, 0.050), seg=10) for x in (-0.09, 0.0, 0.09)]) if name == "dm" else None))
        if name in ("dm", "p4"):
            parts.append(pl.beard("pl_beard", h, h, size=1.05 if name == "dm" else 0.80, drop=0.03 if name == "dm" else 0.0, faces=170))
        return parts
    PL = Matrix.Translation((0, -0.012, 1.030)) @ Matrix.Scale(0.555, 4)
    pv.head(b, "room_" + name, dict(F=F, face=face), PL, dict(skin=spec["skin"], hair=hair, iris=spec["iris"]))
    with b.at(PL, "head"):
        if name == "dm":                                     # round glasses
            for s in (-1, 1):
                c = V((s * 0.074, -0.212, 0.022))
                b.tube([c + V((math.cos(a) * 0.052, 0.012 * abs(math.cos(a)) * (1 if math.cos(a) * s > 0 else 0), math.sin(a) * 0.050)) for a in [j / 10 * TAU for j in range(11)]], 0.0070, 4, "brass", close=(False, False))
                b.tube([c + V((s * 0.052, 0.010, 0.008)), V((s * 0.176, -0.060, 0.030)), V((s * 0.186, 0.030, 0.020))], 0.0065, 4, "brass")
            b.tube([V((-0.024, -0.214, 0.030)), V((0, -0.226, 0.038)), V((0.024, -0.214, 0.030))], 0.0065, 4, "brass")
        if name == "p1":                                     # a headband with horns
            b.tube([V((math.cos(a) * 0.212, 0.035 - 0.02 * math.sin(a), 0.105 + math.sin(a) * 0.212)) for a in [math.pi * j / 8 for j in range(9)]], 0.013, 5, "ink")
            for s in (-1, 1):
                b.tube([V((s * 0.110, 0.015, 0.280)), V((s * 0.165, 0.0, 0.355)), V((s * 0.150, -0.030, 0.430))], [0.036, 0.026, 0.0], 6, ["crimson", "crimson_l"])
        if name == "p2":
            b.tube([V((0, 0.066, 0.292)), V((0, 0.070, 0.314))], 0.062, 8, "sash_l")
            for s in (-1, 1):
                b.tube([V((s * 0.205, 0.040, -0.030)), V((s * 0.205, 0.040, -0.060))], [0.010, 0.010], 5, "gold")
        if name == "p3":
            r = random.Random(4)
            for j in range(9):
                s = -1 if j % 2 else 1
                b.prism([(0, 0.006), (0.006, 0), (0, -0.006), (-0.006, 0)], 0.003, T(s * r.uniform(0.055, 0.115), -0.1935 + 0.0 * j - 0.004 * (j % 3), r.uniform(-0.060, -0.025)), "s4d", ch=0)
            b.tube([V((0.186, -0.030, 0.150)), V((0.205, -0.050, 0.120))], [0.030, 0.026], 6, "gold")
        if name == "p4":                                     # a cap, worn backward
            n = 10
            f = lambda r_, z: [V((math.sin(j / n * TAU) * r_ * 0.98, 0.045 - math.cos(j / n * TAU) * r_ * 1.10, z)) for j in range(n)]          # noqa: E731
            b.rings([f(0.212, 0.140), f(0.216, 0.165), f(0.202, 0.235), f(0.150, 0.300), f(0.030, 0.325)], lambda i, k: "crimson_d" if i == 0 else "crimson" if k % 2 else "crimson_l", caps=("crimson_d", "crimson_l"), edge=[0.3, 0, 0, 0])
            b.ball((0, 0.045, 0.328), 0.016, 1, "gold")
            b.prism([(-0.110, 0.0), (0.110, 0.0), (0.080, 0.110), (0.0, 0.135), (-0.080, 0.110)], 0.016, T(0, 0.255, 0.150, rx=-104), "crimson_d", ch=0.004)
            b.prism([(math.sin(a) * 0.030, math.cos(a) * 0.030) for a in [j / 6 * TAU for j in range(6)]], 0.010, T(0, -0.170, 0.205, rx=-24), "steel_l", ch=0)


# ---------------------------------------------------------------- the things
def laptop(b):
    with b.at(T(-0.10, -0.26, TOP)):
        w, d, h = 0.32, 0.22, 0.016
        b.box((w, d, h), T(0, 0, h / 2 + 0.002), "alu", ch=0.004)
        b.box((w - 0.014, 0.004, 0.005), T(0, -d / 2 + 0.001, h * 0.45), "alu_d", ch=0)
        for s in (-1, 1):
            for y in (-0.085, 0.085):
                b.box((0.022, 0.014, 0.004), T(s * 0.13, y, 0.002), "ink", ch=0)
        b.box((w * 0.88, d * 0.50, 0.002), T(0, 0.025, h + 0.0022), "keys", ch=0)
        for j in range(5):
            n = 12 if j < 4 else 7
            x = -0.134
            for k in range(n):
                kw = 0.0205 if j < 4 else (0.0205, 0.0205, 0.0205, 0.112, 0.0205, 0.0205, 0.0205)[k]
                b.box((kw - 0.003, 0.0165, 0.005), T(x + kw / 2, 0.069 - j * 0.0215, h + 0.0056), "crimson" if (j, k) == (0, 0) else "keys_l" if (j + k) % 5 else "alu_d", ch=0, taper=(0.86, 0.84))
                x += kw + 0.0019
        b.box((0.098, 0.052, 0.002), T(0, -0.070, h + 0.0022), "alu_l", ch=0)
        tilt = math.radians(15)
        up, nrm = V((0, math.sin(tilt), math.cos(tilt))), V((0, -math.cos(tilt), math.sin(tilt)))
        L = Matrix((V((1, 0, 0)), -nrm, up)).transposed().to_4x4()
        L.translation = V((0, d / 2, h))
        lw, lh, lt = 0.31, 0.205, 0.008
        for s in (-1, 1):
            b.tube([L @ V((s * 0.085, 0, 0.002)), L @ V((s * 0.125, 0, 0.002))], 0.0075, 7, "alu_d")
        b.box((lw, lt, lh), L @ T(0, 0, lh / 2), "alu", ch=0.0035)
        sw, sh = 0.29, 0.29 / 1.6
        mid = L @ V((0, 0, lh / 2 + 0.004))
        front = lt / 2 + 0.0006
        b.box((sw + 0.012, 0.0022, sh + 0.016), L @ T(0, -front + 0.0012, lh / 2 + 0.004), "bezel", ch=0)
        q = [L @ V((sx * sw / 2, -front - 0.0004, lh / 2 + 0.004 + sz * sh / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        b.raw(q, [[0, 1, 2, 3]], "screen", 0)
        b.ball(L @ V((0, -front, lh - 0.006)), 0.0025, 1, "alu_l")
        # stickers on the lid: pictures, never words
        S = L @ T(0, lt / 2 + 0.0004, lh / 2) @ T(rz=180)
        d20_badge(b, S @ T(-0.085, 0, 0.035, ry=12), 0.030, "gold", "crimson")
        at = S @ T(0.015, 0, 0.005, ry=-6)                   # the goblin
        b.prism([(math.sin(a) * 0.036, math.cos(a) * 0.030) for a in [j / 8 * TAU for j in range(8)]], 0.003, at, "g_skin", ch=0)
        for s in (-1, 1):
            b.prism([(s * 0.028, 0.012), (s * 0.075, 0.030), (s * 0.032, -0.010)][::s], 0.003, at, "g_hi", ch=0)
            b.prism([(s * 0.013 + math.sin(a) * 0.0085, 0.004 + math.cos(a) * 0.0085) for a in [j / 6 * TAU for j in range(6)]], 0.0045, at, "eye_w", ch=0)
            b.prism([(s * 0.013 + math.sin(a) * 0.004, 0.003 + math.cos(a) * 0.004) for a in [j / 5 * TAU for j in range(5)]], 0.006, at, "ink", ch=0)
        b.prism([(-0.016, -0.012), (0.016, -0.012), (0.008, -0.020), (-0.008, -0.020)], 0.0045, at, "g_mouth", ch=0)
        at = S @ T(0.100, 0, 0.040, ry=8)                    # a pine
        for z, w_ in ((-0.016, 0.026), (0.002, 0.021), (0.018, 0.014)):
            b.prism([(0, z + 0.022), (w_, z), (-w_, z)], 0.003 + z * 0.02, at, "gm_gl" if z > 0 else "gm_g", ch=0)
        at = S @ T(-0.095, 0, -0.052, ry=-10)                # a mushroom
        b.prism([(-0.008, -0.020), (0.008, -0.020), (0.006, 0.004), (-0.006, 0.004)], 0.003, at, "tee", ch=0)
        b.prism([(-0.024, 0.0), (0.024, 0.0), (0.014, 0.018), (-0.014, 0.018)], 0.0045, at, "crimson_l", ch=0)
        at = S @ T(0.102, 0, -0.048, ry=6)                   # a flame
        b.prism([(0, 0.026), (0.015, 0.0), (0.008, -0.020), (-0.008, -0.020), (-0.015, 0.0)], 0.003, at, "crisp_o", ch=0)
        b.prism([(0, 0.010), (0.007, -0.006), (0, -0.016), (-0.007, -0.006)], 0.0045, at, "crisp_l", ch=0)


def lamp(b):
    with b.at(T(-0.39, 0.16, TOP, rz=28.6)):
        b.lathe([(0.072, 0.0), (0.074, 0.008), (0.066, 0.016), (0.050, 0.020), (0.040, 0.030), (0.016, 0.036), (0.012, 0.050)], 12, ["brass_d", "brass", "gold", "brass", "gold", "brass"])
        b.lathe([(0.0085, 0.045), (0.0085, 0.120), (0.0150, 0.128), (0.0150, 0.140), (0.0085, 0.148), (0.0085, 0.290), (0.0160, 0.298), (0.0100, 0.314)], 8, ["brass", "gold", "gold", "brass_d", "brass", "gold", "gold"])
        b.tube(k2.curve([V((0, 0, 0.300)), V((0, -0.040, 0.338)), V((0, -0.090, 0.338)), V((0, -0.122, 0.318))], 6), 0.0070, 6, "brass")
        M = T(0, -0.13, 0.25, rx=-14)
        n = 12
        prof = [(0.104, -0.004), (0.104, 0.006), (0.094, 0.032), (0.064, 0.062), (0.034, 0.080), (0.022, 0.090)]
        rows = [[V((math.cos(j / n * TAU) * r * 1.15, math.sin(j / n * TAU) * r * 0.70, z)) for j in range(n)] for r, z in prof]
        b.rings(rows, lambda i, k: "gold" if i == 0 else ("glass_l" if (k + i) % 4 == 0 else "glass" if k % 2 else "glass_d") if i < 4 else "gold", (False, True), M=M, caps=("glass_l", "gold"), edge=[0.4, 0, 0, 0, 0])
        b.rings([[p * 0.93 + V((0, 0, 0.002)) for p in r] for r in rows[:4]][::-1], "lamp_in", (True, False), M=M, caps=("lamp_in", "lamp_in"))
        b.lathe([(0.0, -0.020), (0.018, -0.012), (0.022, 0.004), (0.012, 0.022)], 7, "bulb", M @ T(0, 0, 0.014))
        b.tube([M @ V((0.060, 0.0, 0.0)), M @ V((0.060, 0.0, -0.055))], 0.0016, 3, "gold")
        b.ball(M @ V((0.060, 0.0, -0.060)), 0.0060, 1, "gold")


P["lamp_in"] = ("#fff0c4", 0.1)


def table(b):
    """Planks across a round top, a bevelled rim with iron corners, an apron, a turned post on four clawed feet."""
    R, t = 0.60, 0.045
    n = 7
    ws = 2 * R / n
    r = random.Random(5)
    for k in range(n):
        x0, x1 = -R + k * ws, -R + (k + 1) * ws
        g = 0.0014
        edge = lambda x, s: s * math.sqrt(max(0.0, (R - 0.035) ** 2 - min(abs(x), R - 0.036) ** 2))                    # noqa: E731
        xs = [x0 + g + (x1 - x0 - 2 * g) * j / 3 for j in range(4)]
        xs = [max(-(R - 0.036), min(R - 0.036, x)) for x in xs]
        out = [(x, edge(x, -1)) for x in xs] + [(x, edge(x, 1)) for x in reversed(xs)]
        b.prism([(x, -y) for x, y in reversed(out)], t * 0.9, T(0, 0, TOP - t * 0.45 - r.uniform(0, 0.0008), rx=90), ("wood", "wood_l", mix("wood", "wood_l", 0.5), "wood")[k % 4], ch=0.002)
    m = 24
    ring = lambda q, z: [V((math.cos(j / m * TAU) * q, math.sin(j / m * TAU) * q, z)) for j in range(m)]                 # noqa: E731
    b.rings([ring(R - 0.036, TOP - t), ring(R - 0.010, TOP - t), ring(R, TOP - t + 0.010), ring(R, TOP - 0.010), ring(R - 0.008, TOP), ring(R - 0.036, TOP)], lambda i, k: "wood_d" if i < 2 else "wood_l" if i == 3 else "wood", (False, False), edge=[0, 0.4, 0, 0.6, 0.2])
    for k in range(4):
        a = k / 4 * TAU + TAU / 8
        with b.at(T(rz=math.degrees(a))):
            b.box((0.010, 0.090, t + 0.008), T(R + 0.002, 0, TOP - t / 2 - 0.001), "iron", ch=0.003)
            for y in (-0.028, 0.028):
                b.ball((R + 0.008, y, TOP - t / 2), 0.007, 1, "iron_l")
    ap = [V((math.cos(j / 16 * TAU) * 0.515, math.sin(j / 16 * TAU) * 0.515, 0)) for j in range(16)]
    b.rings([[p + V((0, 0, TOP - t - 0.075 + (0.018 if j % 2 else 0))) for j, p in enumerate(ap)], [p + V((0, 0, TOP - t)) for p in ap]], lambda i, k: "wood_d" if k % 2 else "wood", (False, False), edge=0.4)
    b.lathe([(0.085, 0.150), (0.100, 0.185), (0.070, 0.225), (0.058, 0.300), (0.078, 0.360), (0.090, 0.400), (0.060, 0.450), (0.056, 0.560), (0.090, 0.620), (0.130, TOP - t - 0.06)], 10, ["wood_d", "wood", "wood_d", "wood", "wood_l", "wood", "wood_d", "wood", "wood_l"])
    for k in range(4):
        a = k / 4 * TAU + 0.4
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * 0.05 + V((0, 0, 0.260)), d * 0.150 + V((0, 0, 0.200)), d * 0.260 + V((0, 0, 0.085)), d * 0.320 + V((0, 0, 0.032))], [0.042, 0.044, 0.036, 0.032], 6, ["wood", "wood_l", "wood"])
        for j in (-1, 0, 1):
            q = V((-d.y, d.x, 0)) * j * 0.026
            b.tube([d * 0.320 + q + V((0, 0, 0.030)), d * 0.372 + q * 1.5 + V((0, 0, 0.012))], [0.021, 0.010], 5, "wood_d")


SHEET = (0.14, 0.20)


def sheets(b):
    """A character sheet in front of each player (boxes, bars, a picture of who they play; no words), pencils, dice."""
    for name, spec in PEOPLE.items():
        if name == "dm":
            continue
        px, py = spec["at"]
        k = 0.47 / math.hypot(px, py)
        d = V((px, py, 0))
        yaw = math.degrees(math.atan2(d.x, -d.y)) + 180 + (8 if px > 0 else -8)
        M = T(px * k, py * k, TOP, rz=yaw)
        c0, l0, d0 = {"p1": ("crimson", "crimson_l", "blk"), "p2": ("robe", "robe_l", "sash"), "p3": ("teal", "teal_l", "wine"), "p4": ("plate", "plate_l", "crimson")}[name]
        w, h = SHEET
        with b.at(M):
            b.box((w, h, 0.0022), T(0.004, -0.004, 0.0011, rz=-5), "sheet_d", ch=0)
            q = [V((-w / 2, -h / 2, 0.0036)), V((w / 2 - 0.018, -h / 2, 0.0036)), V((w / 2, -h / 2 + 0.018, 0.0085)), V((w / 2, h / 2, 0.0036)), V((-w / 2, h / 2, 0.0036))]
            b.raw(q + [p - V((0, 0, 0.0014)) for p in q], [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]] + [[j, j + 5, (j + 1) % 5 + 5, (j + 1) % 5] for j in range(5)], "sheet", 0.2)
            z = 0.0046
            b.box((0.046, 0.056, 0.0016), T(-0.040, 0.062, z), d0, ch=0)
            b.box((0.040, 0.050, 0.0020), T(-0.040, 0.062, z), l0, ch=0)
            b.ball((-0.040, 0.066, z + 0.0006), (0.0095, 0.0115, 0.0012), 1, spec["skin"][0])
            b.prism([(-0.015, -0.012), (0.015, -0.012), (0.009, 0.004), (-0.009, 0.004)], 0.002, T(-0.040, 0.050, z + 0.001, rx=-90), c0, ch=0)
            for j in range(3):
                b.box((0.066, 0.006, 0.0012), T(0.026, 0.084 - 0.017 * j, z), "ink" if j == 0 else "sheet_d", ch=0)
                b.box((0.066 * (0.8, 0.55, 0.35)[j], 0.006, 0.0018), T(0.026 - 0.033 * (1 - (0.8, 0.55, 0.35)[j]), 0.084 - 0.017 * j, z), (d0, c0, l0)[j], ch=0)
            for j in range(6):
                b.prism([(math.sin(a) * 0.0105, math.cos(a) * 0.0105) for a in [i / 6 * TAU for i in range(6)]], 0.0014, T(-0.052 + 0.021 * j, 0.016, z, rx=-90), c0 if j % 2 else d0, ch=0)
            for j in range(5):
                b.box((0.105 - 0.015 * (j % 3), 0.0030, 0.0010), T(-0.0075 * (j % 3), -0.012 - 0.015 * j, z), "keys_l", ch=0)
    for (x, y), yaw, paint in (((-0.38, 0.38), -30, "pen_y"), ((0.10, 0.475), 64, "pen_r"), ((0.455, 0.215), 100, "pen_y")):
        with b.at(T(x, y, TOP + 0.0052, rz=yaw)):
            b.tube([V((-0.075, 0, 0)), V((0.060, 0, 0))], 0.0052, 6, paint)
            b.tube([V((0.060, 0, 0)), V((0.080, 0, 0))], [0.0052, 0.0012], 6, "wood_l")
            b.tube([V((0.078, 0, 0)), V((0.084, 0, 0))], [0.0016, 0.0], 5, "ink")
            b.tube([V((-0.084, 0, 0)), V((-0.075, 0, 0))], 0.0056, 6, "steel_l")
            b.tube([V((-0.094, 0, 0)), V((-0.084, 0, 0))], [0.0048, 0.0052], 6, "g_ear")
    # dice: the two twenties stay the page's own; a small set beside them
    for (x, y), kind, paint, rz in (((0.17, 0.375), 6, "crimson_l", 20), ((0.225, 0.415), 8, "teal_l", 40), ((0.335, 0.300), 4, "mug_p", 10), ((-0.12, 0.42), 6, "mug_y", 65), ((-0.30, 0.46), 8, "mug_g", 0), ((-0.055, 0.365), 12, "mug_p", 15)):
        with b.at(T(x, y, TOP, rz=rz)):
            if kind == 6:
                b.box((0.021, 0.021, 0.021), T(0, 0, 0.0105), paint, ch=0.0025)
                for u, v in ((-1, -1), (1, 1), (0, 0)):
                    b.prism([(math.sin(a) * 0.0022, math.cos(a) * 0.0022) for a in [i / 5 * TAU for i in range(5)]], 0.0008, T(u * 0.0055, v * 0.0055, 0.0213, rx=-90), "white", ch=0)
            elif kind == 4:
                b.lathe([(0.017, 0.0), (0.0, 0.024)], 3, paint)
            elif kind == 8:
                b.lathe([(0.0, 0.0), (0.016, 0.013), (0.0, 0.028)], 4, paint)
            else:
                b.ball((0, 0, 0.012), 0.0145, 1, paint)
    b.box((0.034, 0.016, 0.011), T(-0.325, 0.325, TOP + 0.0055, rz=24), "g_ear", ch=0.003)


def snacks(b):
    with b.at(T(0.30, 0.10, TOP)):
        b.lathe([(0.0, 0.010), (0.038, 0.004), (0.044, 0.0), (0.046, 0.006), (0.066, 0.024), (0.080, 0.050), (0.083, 0.054), (0.078, 0.056), (0.062, 0.032), (0.0, 0.026)], 12, ["bowl_b", "bowl_b", "bowl_b", "bowl_b", lambda i, k: "bowl_l", "bowl_l", "bowl_l", "bowl_b", "bowl_b"] if False else ["bowl_b", "bowl_b", "bowl_b", "bowl_b", "bowl_l", "bowl_l", "bowl_l", "bowl_b", "bowl_b"])
        r = random.Random(3)
        for k in range(20):                                  # crisps: folded triangles
            a, q = k * 2.4, 0.066 * math.sqrt((k + 0.5) / 20)
            z = 0.046 + 0.030 * (1 - q / 0.066)
            M = T(q * math.cos(a), q * math.sin(a), z, rx=r.uniform(-38, 38), ry=r.uniform(-38, 38), rz=r.uniform(0, 360), s=1.05)
            p = [M @ V(v) for v in ((0, 0.022, 0.003), (-0.019, -0.012, 0.003), (0.019, -0.012, 0.003), (0, -0.004, -0.004), (0, 0.022, 0.000), (-0.019, -0.012, 0.000), (0.019, -0.012, 0.000), (0, -0.004, -0.007))]
            c = ("crisp", "crisp_l", "crisp_o")[k % 3]
            b.raw(p, [[0, 1, 3], [1, 2, 3], [2, 0, 3], [5, 4, 7], [6, 5, 7], [4, 6, 7], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 4, 0]], c, 0.4)
    for (x, y), paint, rz, drink in (((-0.475, 0.335), "mug_r", 200, "tea"), ((-0.33, 0.20), "mug_y", 100, "cocoa"), ((0.375, 0.400), "mug_t", 40, "tea"), ((0.505, 0.195), "mug_p", -20, "cocoa"), ((-0.400, -0.300), "mug_g", 150, "tea")):
        with b.at(T(x, y, TOP, rz=rz)):
            b.lathe([(0.030, 0.0), (0.034, 0.004), (0.036, 0.040), (0.037, 0.072), (0.038, 0.078), (0.033, 0.078), (0.032, 0.064), (0.0, 0.0638)], 10, [paint, paint, mix(paint, "white", 0.35), "china", "china", paint, drink], squash=1.0)
            b.lathe([(0.0365, 0.030), (0.0378, 0.034), (0.0378, 0.044), (0.0365, 0.048)], 10, mix(paint, "white", 0.75))
            b.tube(k2.curve([V((0.034, 0, 0.062)), V((0.060, 0, 0.060)), V((0.060, 0, 0.026)), V((0.034, 0, 0.018))], 6), 0.0060, 5, paint, caps=(paint, paint))
    with b.at(T(0.115, 0.205, TOP)):                         # a plate of biscuits
        b.lathe([(0.0, 0.004), (0.030, 0.0), (0.046, 0.006), (0.060, 0.010), (0.058, 0.013), (0.040, 0.008), (0.0, 0.008)], 12, "china")
        for k, (x, y, z) in enumerate(((0.016, 0.004, 0.012), (-0.018, 0.012, 0.012), (0.0, -0.020, 0.012), (0.002, 0.002, 0.023))):
            b.lathe([(0.0, -0.005), (0.020, -0.004), (0.021, 0.002), (0.0, 0.005)], 8, "biscuit", T(x, y, z, rx=6 * (k == 3), rz=k * 30))
            for j in range(4):
                a = j * 1.7 + k
                b.box((0.006, 0.006, 0.005), T(x + math.cos(a) * 0.011, y + math.sin(a) * 0.011, z + 0.005, rz=j * 40), "biscuit_d", ch=0)


THINGS = dict(laptop=laptop, lamp=lamp, table=table, sheets=sheets, snacks=snacks)


def build(only=None):
    col = bpy.data.collections.get("v2_room") or rv.clear("v2_room")
    if col.name not in rv.coll("review_v2").children:
        rv.coll("review_v2").children.link(col)
    names = [n for n in list(PEOPLE) + list(THINGS) if not only or n in only]
    for o in [o for o in col.objects if any(o.name in ("v2_room_" + n, "v2_room_" + n + "_head") for n in names)]:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    pl.colours()
    for n in names:
        if n in THINGS:
            b = k2.Build("v2_room_" + n, 3)
            THINGS[n](b)
            o = b.finish(col, ao=0.45, reach=0.05, edge=0.45, rise=0.08, jitter=0.05, rays=12)
            rv.settle([o])
            print("ROOM", n, rv.tris([o]))
            continue
        spec = PEOPLE[n]
        M = seat(spec["at"], spec.get("look_at", (0.0, 0.1)))
        out = []
        with g2.Temp():
            for part, fn in (("", body_of), ("_head", head_of)):
                b = k2.Build("v2_room_" + n + part, 9)
                b.at(M)
                fn(b, n, spec)
                b.__exit__()
                out.append(b)
        out = [b.finish(col, ao=0.42, reach=0.045, edge=0.42, rise=0.08, jitter=0.05, sharp=30, rays=12) for b in out]
        rv.settle(out)
        print("ROOM", n, rv.tris(out), "triangles (body, head)", [rv.tris([o]) for o in out])


def shots(only=None):
    want = lambda i: not only or i in only                                                    # noqa: E731
    src = [o for o in rv.shipped("room__a") if o.type == "MESH"]
    nm = lambda o: (o.get("part") or o.name)                                                  # noqa: E731
    was = lambda *pre: [o for o in src if nm(o).startswith(pre)]                              # noqa: E731
    new = lambda *n: [bpy.data.objects["v2_room_" + x] for x in n]                            # noqa: E731
    for n, spec in PEOPLE.items():
        if want(spec["id"]):
            M = seat(spec["at"], spec.get("look_at", (0.0, 0.1)))
            yaw = math.degrees(M.to_euler().z)
            f = lambda p, r: g2.ball_points(tuple(M @ V(p)), r)                                # noqa: E731,B023
            rv.pair(spec["id"], spec["title"], spec["text"] + " Same seat, height and head pivot. The body stops at the hips under the table, as today's does.", was(n + "_") and [o for o in was(n + "_") if "sheet" not in nm(o)], new(n, n + "_head"),
                    (("whole", dict(az=yaw - 28, el=10)), ("face", dict(az=yaw - 18, el=4, focus=f((0, -0.05, 1.045), 0.080))), ("hands", dict(az=yaw - 15, el=32, focus=f((0, -0.37, 0.78), 0.095)))), group="R", story=True)
    for i, n, pre, title, text, views in (
            ("R6", "laptop", ("laptop",), "Laptop", "Rows of real keys, a trackpad, hinges, feet and a bezel; five picture stickers on the lid. The screen quad keeps its place and size.", (("", dict(az=-30, el=24)), ("lid", dict(az=155, el=14)))),
            ("R7", "lamp", ("lamp",), "Lamp", "Turned brass stem, a ribbed green glass shade with a brass rim and a pale inside, a pull chain.", (("", dict(az=-35, el=8)),)),
            ("R8", "table", ("table",), "Table", "Planks with gaps, a bevelled rim with iron straps, a turned post on four clawed feet. Same radius and top height.", (("", dict(az=-25, el=24)), ("low", dict(az=-25, el=3)))),
            ("R9", "sheets", ("p1_sheet", "p2_sheet", "p3_sheet", "p4_sheet", "pencil", "die"), "Dice, sheets and pencils", "Each sheet carries a small picture of the character in their colours, bars and boxes and no words; a turned-up corner, three pencils, a rubber, six small dice. The two twenties the page rolls are untouched.", (("", dict(az=170, el=40)), ("close", dict(az=170, el=45, focus=g2.ball_points((-0.13, 0.44, TOP), 0.12))))),
            ("R10", "snacks", ("bowl",), "Snack bowl and mugs", "Folded corn crisps in a glazed bowl, five mugs and a plate of biscuits.", (("", dict(az=-20, el=34)), ("bowl", dict(az=-20, el=30, focus=g2.ball_points((0.28, 0.12, TOP + 0.03), 0.080)))))):
        if want(i):
            rv.pair(i, title, text, was(*pre), new(n), views, group="R", story=i in ("R6", "R7"))


if __name__ == "__main__" or os.environ.get("GG_RUN") == "room":
    os.environ["GG_RUN"] = ""
    steps = os.environ.get("GG_STEPS", "build shots").split()
    ids = os.environ.get("GG_IDS", "").split()
    who = {s["id"]: n for n, s in PEOPLE.items()} | dict(R6="laptop", R7="lamp", R8="table", R9="sheets", R10="snacks")
    if "build" in steps:
        build([who[i] for i in ids] or None)
    if "shots" in steps:
        with rv.studio():
            shots(ids or None)
        rv.look_sheet(ids or [f"R{i}" for i in range(1, 11)], os.path.join(rv.WORK, "room.jpg"), cell=int(os.environ.get("GG_CELL", "240")), cols=4, stories=False, max_views=4)
