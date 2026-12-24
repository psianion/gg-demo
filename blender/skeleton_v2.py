"""The proposed skeletons: three of them, each bone modelled, on today's skeleton rig and clips.

    node live.mjs run skeleton_v2.py GG_RUN=skeleton GG_STEPS="build shots"

guard  a dented helmet, a broken round shield, a rusty sword
tall   stooped and taller, a torn hood and cloak, two ribs gone, a notched cleaver
small  short, a cracked skull, one forearm missing, a bone club, a rag at the hips

Every piece rides one bone, so rattle, rise and bundle still pull him apart cleanly. No bone is added: the jaw has one.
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
import review as rv  # noqa: E402

for _m in (k2, g2):                                          # paints fresh from the scripts, whatever ran before
    importlib.reload(_m)

V, TAU, T, mix = Vector, math.tau, k2.T, k2.mixp
gm = gl.gm
k2.PAINTS.update({
    "bone": ("#d9c69a", 0.02), "bone_l": ("#f3e6c2", 0.03), "bone_d": ("#9c8259", 0.0), "bone_dd": ("#5e4a34", 0.0), "pit": ("#1d1418", 0.0), "marrow": ("#7a3f33", 0.0), "tooth_o": ("#efe0b0", 0.3),
    "rust": ("#a4562c", 0.12), "rust_l": ("#cc7b3e", 0.15), "rust_d": ("#6b3520", 0.05), "oldsteel": ("#7d8288", 0.45), "oldsteel_l": ("#adb3b6", 0.5), "oldsteel_d": ("#4b4d55", 0.35),
    "rag": ("#5d6b74", 0.0), "rag_l": ("#84949a", 0.0), "rag_d": ("#39434c", 0.0), "shroud": ("#5b4a6b", 0.0), "shroud_l": ("#80698f", 0.0), "shroud_d": ("#372c45", 0.0), "sock_red": ("#8a3a34", 0.0), "sock_red_d": ("#59221f", 0.0),
    "moss_b": ("#7e8f45", 0.0),
})
for q_ in ("pit", "bone_dd", "shroud_d"):                    # names the carving helper must know
    gl.C.setdefault(q_, tuple(k2.paint_of(q_)[0]))
k2.GLOW["soul"] = ("#7fe6ff", 1.0)
KINDS = dict(guard=dict(scale=1.0), tall=dict(scale=1.13), small=dict(scale=0.86))


def long_bone(b, a, c, r, sides=6, knob=1.7, paint=("bone", "bone_l", "bone_d")):
    """A shaft with a knuckled end each side."""
    a, c = V(a), V(c)
    d = (c - a)
    L = d.length
    d.normalize()
    side = d.orthogonal().normalized()
    b.tube([a, a + d * L * 0.16, a.lerp(c, 0.5), c - d * L * 0.16, c], [r * knob, r * 1.05, r * 0.86, r * 1.05, r * knob], sides, [paint[1], paint[0], paint[0], paint[1]], caps=(paint[2], paint[2]))
    for p, s in ((a, 1), (c, -1)):
        b.ball(p + side * s * r * 0.95, r * 1.05, 1, paint[1])


def skull(b, kind):
    bm = bmesh.new()
    B_ = lambda at, r, t=None, seg=18: gm._ball(bm, at, r, t, seg=seg) if t else gm._ball(bm, at, r, seg=seg)        # noqa: E731
    B_((0, 0.060, 1.790), (0.405, 0.400, 0.350), None, 28)
    B_((0, -0.100, 1.660), (0.315, 0.290, 0.260), None, 24)
    B_((0, -0.230, 1.520), (0.175, 0.150, 0.110), None, 18)                       # the upper jaw
    for s in (-1, 1):
        B_((s * 0.285, -0.190, 1.555), (0.080, 0.130, 0.060), None, 14)           # cheekbone
        B_((s * 0.175, -0.330, 1.790), (0.150, 0.070, 0.055), Matrix.Rotation(math.radians(s * 14), 3, "Y"), 14)      # brow, angry
        B_((s * 0.350, 0.020, 1.600), (0.050, 0.150, 0.090), None, 12)
    o = gl.lowpoly("v2_skull", bm, 640, voxel=0.020, soften=2)
    for s in (-1, 1):
        gl.carve(o, gl.ball("cut", (s * 0.165, -0.365, 1.665), 0.112, 2), "pit")
        gl.carve(o, gl.ball("cut", (s * 0.420, -0.120, 1.690), 0.080, 1), "bone_dd")            # the hollow of the temple
    gl.carve(o, gl.block("cut", (0, -0.400, 1.545), (0.075, 0.18, 0.105), "pit", taper=0.3), "pit")
    if kind == "small":
        gl.carve(o, gl.block("cut", (0.20, -0.02, 2.13), (0.20, 0.26, 0.16), "pit", taper=1.8), "pit")

    def tone(c, n, name, own):
        nm = name.replace("lp_", "")
        if nm in ("pit", "bone_dd"):
            return nm
        if c.z < 1.56 and n.z < 0.1:
            return "bone_d"
        return mix("bone", "bone_l", 0.8 * max(0.0, n.z)) if n.z > 0 else mix("bone", "bone_d", -0.8 * n.z)
    with b.at(None, "head"):
        b.take(o, tone, Matrix.Identity(4))
        for s in (-1, 1):                                    # the light in the sockets
            if kind == "small" and s > 0:
                continue
            c = V((s * 0.160, -0.335, 1.660))
            b.lathe([(0.0, 0.050), (0.044, 0.018), (0.036, -0.030), (0, -0.045)], 6, "soul", k2.along(c, c + V((0, -1, -0.05))))
        r = random.Random(3 + len(kind))
        for k in range(8):                                   # upper teeth, a gap or two
            if k in {"guard": (2,), "tall": (5, 6), "small": (1, 4)}[kind]:
                continue
            a = (k - 3.5) * 0.235
            p = V((math.sin(a) * 0.180, -0.235 - math.cos(a) * 0.135, 1.445))
            b.box((0.040, 0.034, 0.062 + r.uniform(-0.012, 0.012)), Matrix.Translation(p) @ T(rz=math.degrees(a)), "tooth_o", ch=0, taper=(0.80, 0.85))
        crack = {"guard": [(-0.16, -0.330, 1.93), (-0.10, -0.300, 2.00), (-0.15, -0.20, 2.075), (-0.08, -0.08, 2.125)], "tall": [(0.20, -0.300, 1.90), (0.26, -0.230, 1.97), (0.20, -0.15, 2.04)], "small": [(-0.05, -0.345, 1.95), (0.02, -0.29, 2.02), (0.08, -0.16, 2.095)]}[kind]
        t = g2.tree_of(o)
        ps = [t.find_nearest(V(q))[0] for q in crack]
        b.tube([p + (p - V((0, 0, 1.75))).normalized() * 0.003 for p in ps], [0.014, 0.011, 0.009, 0.005][:len(ps)], 4, "bone_dd")
    with b.at(None, "jaw"):
        for s in (-1, 1):
            b.box((0.056, 0.110, 0.185), T(s * 0.215, -0.010, 1.420, rx=-14), "bone_d", ch=0)
            b.box((0.046, 0.230, 0.080), T(s * 0.180, -0.150, 1.330, rx=-4, rz=s * 14), "bone", ch=0.014)
        b.box((0.235, 0.085, 0.085), T(0, -0.270, 1.318), "bone", ch=0.018, taper=(0.86, 1.0))
        for k in range(6):
            if k == (4 if kind != "tall" else 1):
                continue
            a = (k - 2.5) * 0.270
            b.box((0.036, 0.030, 0.050), Matrix.Translation((math.sin(a) * 0.160, -0.165 - math.cos(a) * 0.130, 1.380)) @ T(rz=math.degrees(a)), "tooth_o", ch=0)


def body(b, kind):
    r = random.Random(len(kind))
    # spine: a vertebra at a time, each with its spur
    zs = [(0.56, "hips"), (0.635, "spine"), (0.71, "spine"), (0.785, "spine"), (0.86, "spine"), (0.935, "spine"), (1.01, "chest"), (1.085, "chest"), (1.16, "chest"), (1.235, "head"), (1.30, "head")]
    for k, (z, bone) in enumerate(zs):
        with b.at(None, bone):
            y = 0.075 - 0.03 * math.sin(k * 0.55)
            w = 0.128 - 0.005 * k
            b.box((w, 0.098, 0.063), T(0, y, z, rz=r.uniform(-7, 7), ry=r.uniform(-5, 5)), "bone_l" if k % 2 else "bone", ch=0.014)
            b.tube([V((0, y + 0.03, z)), V((0, y + 0.095, z - 0.028))], [0.020, 0.0], 4, "bone_d")
    # ribs, with the breastbone
    gone = {"guard": (), "tall": ((1, 2), (-1, 3)), "small": ((-1, 1),)}[kind]
    for k, (z, w, d) in enumerate(((1.125, 0.205, 0.150), (1.055, 0.250, 0.190), (0.980, 0.275, 0.210), (0.905, 0.270, 0.205), (0.835, 0.240, 0.180))):
        bone = "chest" if z > 0.97 else "spine"
        for s in (-1, 1):
            with b.at(None, bone):
                pts = [V((s * w * math.sin(t), 0.070 - 0.02 + d * -math.cos(math.pi - t) if False else 0.02 + math.cos(t) * d * (0.55 if t < 1.5 else 1.0), z + 0.030 * math.cos(t) - 0.035 * (t / 2.7))) for t in (0.30, 0.95, 1.55, 2.15, 2.72)]
                rad = [0.028, 0.034, 0.034, 0.031, 0.024]
                if (s, k) in gone:
                    b.tube(pts[:3], [0.028, 0.030, 0.014], 4, ["bone", "bone_l"], flat=1.2, caps=("bone_d", "marrow"))
                else:
                    b.tube(pts if k < 4 else pts[:4], rad if k < 4 else rad[:3] + [0.012], 4, ["bone_d", "bone", "bone_l", "bone"], flat=1.2, caps=("bone_d", "bone_d"))
    with b.at(None, "chest"):
        b.prism([(-0.040, 0.10), (0.040, 0.10), (0.034, -0.10), (0.0, -0.17), (-0.034, -0.10)], 0.036, T(0, -0.182, 1.055, rx=3), "bone_l", ch=0.009)
        for s in (-1, 1):
            b.tube([V((s * 0.030, -0.165, 1.160)), V((s * 0.120, -0.110, 1.185)), V((s * 0.205, 0.0, 1.135))], [0.026, 0.021, 0.028], 5, "bone_l")      # collarbone
            b.prism([(-0.075, 0.09), (0.080, 0.075), (0.02, -0.120)], 0.026, T(s * 0.150, 0.165, 1.070, rz=180 + s * 14), "bone", ch=0.008)       # shoulder blade
    with b.at(None, "hips"):                                 # pelvis: two wings and a bowl
        for s in (-1, 1):
            b.prism([(0.02, -0.03), (0.150, 0.115), (0.215, 0.070), (0.200, -0.030), (0.120, -0.090), (0.03, -0.085)][::s], 0.055, Matrix.Diagonal((s, 1, 1, 1)) @ T(0, 0.015, 0.500, rz=-16), "bone", ch=0.014)
            b.ball((s * 0.165, 0, 0.500), 0.052, 1, "bone_l")
        b.box((0.120, 0.110, 0.100), T(0, 0.060, 0.480), "bone_d", ch=0.022, taper=(0.6, 0.6), low="bone_dd")
        b.box((0.110, 0.045, 0.045), T(0, -0.055, 0.420), "bone_l", ch=0.012)


def limbs(b, kind):
    for s, side in ((1, "l"), (-1, "r")):
        lost = kind == "small" and side == "l"
        m = lambda x, y, z: V((s * x, y, z))                                                   # noqa: E731
        with b.at(None, "upperarm." + side):
            long_bone(b, m(0.235, 0, 1.107), m(0.430, 0.012, 1.107), 0.040)
        with b.at(None, "lowerarm." + side):
            if lost:                                         # snapped off short
                b.tube([m(0.462, 0.012, 1.107), m(0.520, 0.010, 1.107), m(0.565, 0.006, 1.120)], [0.040, 0.024, 0.008], 5, ["bone_l", "bone"], caps=("bone_d", "marrow"))
                continue
            b.tube([m(0.462, 0.012, 1.120), m(0.500, 0.012, 1.128), m(0.650, -0.004, 1.128), m(0.716, 0, 1.114)], [0.050, 0.032, 0.026, 0.040], 5, ["bone_l", "bone", "bone"], caps=("bone_d", "bone_d"))
            b.tube([m(0.480, 0.020, 1.092), m(0.590, 0.012, 1.078), m(0.708, 0, 1.092)], [0.024, 0.021, 0.026], 5, "bone_d")
        with b.at(None, "wrist." + side):
            b.box((0.066, 0.104, 0.066), T(s * 0.758, 0, 1.107), "bone", ch=0.014)
        with b.at(None, "hand." + side):
            for y in (-0.044, 0.0, 0.044):
                b.tube([m(0.785, y * 0.8, 1.112), m(0.868, y, 1.114)], [0.022, 0.026], 4, "bone_l")
                b.tube([m(0.872, y, 1.110), m(0.925, y, 1.090), m(0.930, y, 1.042)], [0.027, 0.025, 0.021], 5, ["bone", "bone_l"])
                b.tube([m(0.930, y, 1.042), m(0.895, y, 1.008)], [0.021, 0.005], 4, "bone_d")
            b.tube([m(0.800, -0.045, 1.100), m(0.858, -0.088, 1.080), m(0.893, -0.085, 1.040)], [0.025, 0.024, 0.008], 5, ["bone", "bone_l"])
        with b.at(None, "upperleg." + side):
            long_bone(b, m(0.171, 0, 0.495), m(0.171, -0.006, 0.318), 0.044)
        with b.at(None, "lowerleg." + side):
            b.ball(m(0.171, -0.050, 0.300), (0.030, 0.022, 0.030), 1, "bone_l")
            b.tube([m(0.171, -0.012, 0.282), m(0.171, 0.0, 0.225), m(0.171, 0.016, 0.155)], [0.060, 0.038, 0.050], 6, ["bone_l", "bone"], caps=("bone_d", "bone_d"))
            b.tube([m(0.205, 0.010, 0.262), m(0.212, 0.018, 0.155)], [0.020, 0.022], 5, "bone_d")
        with b.at(None, "foot." + side):
            b.box((0.085, 0.120, 0.070), T(s * 0.171, 0.055, 0.050), "bone", ch=0.020)
            b.ball(m(0.171, -0.005, 0.098), (0.046, 0.050, 0.040), 1, "bone_l")
            for x in (-0.052, 0.0, 0.050):
                b.tube([m(0.171 + x * 0.6, -0.010, 0.066), m(0.171 + x, -0.115, 0.036)], [0.028, 0.032], 4, "bone_l" if x else "bone")
        with b.at(None, "toes." + side):
            for x in (-0.052, 0.0, 0.050):
                L = 1.0 if x else 1.2
                b.tube([m(0.171 + x, -0.120, 0.034), m(0.171 + x * 1.15, -0.120 - 0.070 * L, 0.036), m(0.171 + x * 1.25, -0.120 - 0.135 * L, 0.012)], [0.032, 0.030, 0.006], 4, ["bone", "bone_l"])


def rag(b, bone, pts, long, paints, n=9, out=0.0, seed=2, y0=0.0):
    """Torn cloth hanging from a closed or open line of points."""
    r = random.Random(seed)
    c0, l0, d0 = paints
    with b.at(None, bone):
        m = len(pts)
        cx = sum(pts, V()) / m
        low = []
        for k, p in enumerate(pts):
            d = (p - cx)
            d.z = 0
            low.append(p + d.normalized() * out * r.uniform(0.6, 1.2) - V((0, 0, long * r.uniform(0.45, 1.05))))
        for k in range(m - 1):
            p, q, a, c = pts[k], pts[k + 1], low[k], low[k + 1]
            q0 = (l0, c0, d0)[k % 3]
            inw = ((p + q) / 2 - cx).normalized() * 0.014
            mid = (a + c) / 2 + V((0, 0, long * r.uniform(0.05, 0.28)))
            b.raw([p, q, c, mid, a, p - inw, q - inw, c - inw, mid - inw, a - inw], [[0, 4, 3, 2, 1], [5, 6, 7, 8, 9], [4, 9, 8, 3], [3, 8, 7, 2]], [q0, d0, d0, d0], 0.2)


def gear(b, kind, slot):
    """slot: a matrix at the right hand's grip, Z the way a blade points, X its edge."""
    if kind == "guard":
        with b.at(T(0, 0.02, 1.875, rx=-9, rz=0), "head"):   # a kettle helmet with a dent
            n = 11
            f = lambda r_, z: [V((math.sin(k / n * TAU) * r_ * (0.80 if k == 2 and r_ > 0.12 else 1.0), -math.cos(k / n * TAU) * r_ * (0.86 if k == 2 and r_ > 0.12 else 1.02), z)) for k in range(n)]               # noqa: E731
            b.rings([list(q) for q in (f(0.555, -0.075), f(0.560, -0.052), f(0.445, 0.030), f(0.425, 0.080), f(0.395, 0.180), f(0.270, 0.300), f(0.085, 0.365))],
                    lambda i, k: ["oldsteel_l", "oldsteel", "rust", "oldsteel_l", "oldsteel", "oldsteel_l"][i] if (k * 7 + i) % 9 else "rust_l", caps=("pit", "oldsteel"), edge=[0.6, 0, 0.5, 0.5, 0, 0])
            for k in range(0, n, 2):
                a = (k + 0.5) / n * TAU
                p = V((math.sin(a) * 0.440, -math.cos(a) * 0.448, 0.055))
                b.lathe([(0.022, 0), (0.012, 0.018)], 5, "oldsteel_l", k2.along(p, p + V((math.sin(a), -math.cos(a), 0))))
            b.lathe([(0.045, 0.360), (0.030, 0.400), (0, 0.415)], 6, "rust_l")
            b.prism([(-0.09, 0.05), (0.02, 0.09), (0.085, 0.02), (0.02, -0.06), (-0.07, -0.05)], 0.012, T(-0.300, -0.300, 0.160, rz=-45, rx=-22), "rust_d", ch=0)
        S = T(0.640, -0.055, 1.107) @ T(rx=0)
        with b.at(S, "lowerarm.l"):                          # a round shield, a third of it gone, on the forearm
            n = 12
            R = [0.335] * n
            for k, q in ((1, 0.27), (2, 0.15), (3, 0.19), (4, 0.30)):
                R[k] = q
            rim = [V((math.sin(k / n * TAU) * R[k], -0.045, math.cos(k / n * TAU) * R[k])) for k in range(n)]
            for k in range(-3, 4):                           # planks
                x0, x1 = k * 0.092 - 0.046, k * 0.092 + 0.044
                def h(x, sg):
                    q = max(-0.999, min(0.999, x / 0.325))
                    z = math.sqrt(1 - q * q) * 0.325
                    if sg > 0 and x > 0.03:
                        z = min(z, 0.075 + 0.05 * (k % 2) + 0.03 * k)
                    return sg * z
                b.prism([(x0, h(x0, 1)), (x1, h(x1, 1) + (0.03 if k == 1 else 0)), (x1, h(x1, -1)), (x0, h(x0, -1))], 0.034, T(0, -0.045, 0), ("wood_d", "wood", "wood_l")[k % 3], ch=0.005)
            arc = [rim[k] * 1.0 for k in list(range(5, 12)) + [0]]
            b.tube(arc, 0.026, 5, lambda i, k: "rust" if (i + k) % 3 else "oldsteel", caps=("rust_d", "rust_d"))
            b.lathe([(0.100, 0.0), (0.092, 0.030), (0.052, 0.068), (0.0, 0.080)], 8, ["rust", "oldsteel_l", "oldsteel"], T(-0.02, -0.058, -0.02, rx=90))
            b.box((0.58, 0.016, 0.045), T(-0.01, -0.068, -0.135), "rust", ch=0.005)
        with b.at(slot, "hand.r"):                           # a rusty sword with a notch and a snapped tip
            blade(b, [(-0.040, 0.05), (-0.042, 0.30), (-0.022, 0.335), (-0.040, 0.37), (-0.034, 0.60), (0.010, 0.655), (0.038, 0.56), (0.042, 0.05)], 0.026)
            b.box((0.210, 0.046, 0.040), T(0, 0, 0.030), "oldsteel_d", ch=0.010)
            b.tube([V((0, 0, 0.02)), V((0, 0, -0.135))], 0.021, 6, "leather_d")
            b.ball((0, 0, -0.150), 0.032, 1, "rust_l")
        rag(b, "hips", ring(0.225, 0.185, 0.515, 10), 0.20, ("rag", "rag_l", "rag_d"), out=0.05, seed=5)
        b.at(None, "hips")
        b.tube(ring(0.232, 0.190, 0.525, 12), 0.022, 5, "leather", close=(False, False))
        b.box((0.075, 0.022, 0.065), T(0, -0.215, 0.525), "rust_l", ch=0.008)
        b.__exit__()
    if kind == "tall":
        rows = ring(0.235, 0.190, 1.215, 12, drop=0.03)
        rag(b, "chest", rows, 0.330, ("shroud", "shroud_l", "shroud_d"), out=0.16, seed=9)
        b.at(None, "chest")
        b.tube(ring(0.225, 0.180, 1.215, 12), 0.040, 5, lambda i, k: "shroud_l" if i % 2 else "shroud", close=(False, False))
        b.ball((0.06, -0.225, 1.200), 0.030, 1, "gold")
        b.__exit__()
        # the hood, thrown over the skull and torn at the back
        with b.at(None, "head"):
            bm = bmesh.new()
            gm._ball(bm, (0, 0.075, 1.790), (0.462, 0.455, 0.412), seg=24)
            gm._ball(bm, (0, 0.160, 1.500), (0.360, 0.330, 0.260), seg=18)
            gl.chain(bm, [((0, 0.20, 2.08), 0.16), ((0, 0.40, 2.13), 0.07)])
            o = gl.lowpoly("v2_shroud", bm, 380, voxel=0.024, soften=5)
            gl.carve(o, gl.ball("cut", (0, -0.330, 1.640), 0.420, 2), "shroud_d")
            gl.cut(o, (0, 0, 1.330), (0, 0.15, -1))
            gl.carve(o, gl.block("cut", (-0.26, 0.42, 1.40), (0.14, 0.3, 0.34), "shroud_d", taper=0.2), "shroud_d")
            b.take(o, lambda c, n, name, own: "shroud_d" if "shroud_d" in name else mix("shroud", "shroud_l", max(0, n.z)) if n.z > 0 else mix("shroud", "shroud_d", -n.z), Matrix.Identity(4), keep=lambda c, n: (V((c.x, c.y, c.z)) - V((0, 0.075, 1.79))).dot(n) > 0 or c.z < 1.6)
        with b.at(slot, "hand.r"):                           # a cleaver, notched
            blade(b, [(-0.030, 0.06), (-0.034, 0.52), (0.060, 0.540), (0.135, 0.470), (0.118, 0.400), (0.142, 0.370), (0.128, 0.180), (0.100, 0.155), (0.118, 0.115), (0.090, 0.07), (0.020, 0.06)], 0.030)
            b.tube([V((-0.005, 0, 0.08)), V((-0.005, 0, -0.150))], 0.026, 6, "wood_d")
            for z in (0.045, -0.03, -0.11):
                b.tube([V((-0.005, 0, z)), V((-0.005, 0, z + 0.022))], 0.031, 6, "rust")
        rag(b, "hips", ring(0.215, 0.175, 0.500, 10), 0.24, ("shroud_d", "shroud", "shroud_d"), out=0.03, seed=8)
        b.at(None, "hips")
        b.tube(ring(0.222, 0.182, 0.508, 12), 0.018, 5, "rope", close=(False, False))
        b.__exit__()
    if kind == "small":
        rag(b, "hips", ring(0.235, 0.190, 0.525, 10), 0.24, ("sock_red", "sock_red", "sock_red_d"), out=0.07, seed=3)
        b.at(None, "hips")
        b.tube(ring(0.238, 0.194, 0.530, 12), 0.022, 5, "rope_d", close=(False, False))
        b.ball((-0.08, -0.215, 0.525), 0.034, 1, "rope")
        b.__exit__()
        with b.at(None, "head"):                             # an old bandage across the lost eye
            b.tube([V((math.sin(a) * 0.392, 0.02 - math.cos(a) * 0.405, 1.690 + 0.130 * math.sin(a))) for a in [k / 14 * TAU for k in range(15)]], 0.040, 4, lambda i, k: "wrap_o" if i % 3 else "wrap_od", flat=0.45, ref=(0, 0, 1), close=(False, False))
        with b.at(slot, "hand.r"):                           # somebody's thigh bone
            b.tube([V((0, 0, -0.14)), V((0, 0, 0.0)), V((0.01, 0, 0.26)), V((0, 0, 0.40))], [0.036, 0.024, 0.030, 0.050], 7, ["bone_d", "bone", "bone_l"])
            for s in (-1, 1):
                b.ball((s * 0.040, 0, 0.425), (0.056, 0.050, 0.060), 1, "bone_l")
                b.ball((s * 0.022, 0, -0.150), 0.033, 1, "bone")
            for z in (0.055, 0.085):
                b.tube([V((0, 0, z)), V((0, 0, z + 0.022))], 0.036, 6, "sock_red")


k2.PAINTS.update({"wrap_o": ("#d8c9a0", 0.0), "wrap_od": ("#a8976c", 0.0)})


def ring(rx, ry, z, n, drop=0.0):
    return [V((math.sin(k / n * TAU) * rx, 0.01 - math.cos(k / n * TAU) * ry, z - drop * math.cos(k / n * TAU))) for k in range(n + 1)]


def blade(b, out, thick):
    """A blade from its outline: a flat of old steel with rust eaten in from the edges."""
    n = len(out)
    c = V((sum(x for x, _ in out) / n, 0, sum(z for _, z in out) / n))
    rim = [V((x, 0, z)) for x, z in out]
    inn = [p + (V((c.x, 0, p.z)) - p) * 0.42 + V((0, 0, (c.z - p.z) * 0.08)) for p in rim]
    vs = rim + [p + V((0, -thick / 2, 0)) for p in inn] + [p + V((0, thick / 2, 0)) for p in inn]
    fs, ps = [], []
    r = random.Random(n)
    area = sum(p.x * q.z - q.x * p.z for p, q in zip(rim, rim[1:] + rim[:1]))
    for k in range(n):
        j = (k + 1) % n
        q = r.choice(("rust", "rust_l", "oldsteel_l", "oldsteel_l"))
        f, g = [k, j, n + j, n + k], [j, k, 2 * n + k, 2 * n + j]
        fs += [f if area > 0 else f[::-1], g if area > 0 else g[::-1]]
        ps += [q, q]
    f, g = list(range(n, 2 * n)), list(range(2 * n, 3 * n))[::-1]
    fs += [f if area > 0 else f[::-1], g if area > 0 else g[::-1]]
    ps += ["oldsteel", "oldsteel"]
    b.raw(vs, fs, ps, 0.35)


def build(kind):
    col = rv.clear("v2_skeleton_" + kind)
    src = rv.shipped("skeleton__a")
    rig0 = next(o for o in src if o.type == "ARMATURE")
    if rig0.animation_data:
        rig0.animation_data.action = None
    sc = rig0.matrix_world.to_scale().x
    b = k2.Build("v2_skeleton_" + kind, 11)
    b.at(T(s=sc))
    hs = rig0.data.bones["handslot.r"].head_local
    slot = Matrix.Translation(V((hs.x, 0, hs.z + 0.008))) @ T(rx=90, rz=0) @ T(rz=90)          # a weapon points forward of the fist
    with g2.Temp():
        skull(b, kind)
        body(b, kind)
        limbs(b, kind)
        gear(b, kind, slot)
    b.__exit__()
    rig = g2.rig_copy(rig0, f"v2_skeleton_{kind}_rig", col, {})
    rig["figure"] = "skeleton " + kind
    o = b.finish(col, ao=0.55, reach=0.06, edge=0.45, rise=0.12, jitter=0.07, sharp=30, rays=12)
    rv.settle([o])
    k2.skin(o, rig, b, [x for x in src if x.type == "MESH" and x.vertex_groups])
    print("SKELETON", kind, rv.tris([o]), "triangles, stands at", KINDS[kind]["scale"])
    return o, rig


STANCE = dict(guard=dict(chest=(4, 0, -10), head=(4, 0, 12)), tall=dict(spine=(14, 0, 0), chest=(16, 0, 6), head=(-22, 8, -6)), small=dict(chest=(-4, 6, 8), head=(0, -14, 6)))


def stance(rig, kind):
    """A lean of his own, laid over whatever clip plays."""
    from mathutils import Euler
    for n, (x, y, z) in STANCE[kind].items():
        pb = rig.pose.bones[n]
        R = pb.bone.matrix_local.to_3x3()
        q = (R.inverted() @ Euler([math.radians(a) for a in (x, y, z)]).to_matrix() @ R)
        pb.matrix_basis = pb.matrix_basis @ q.to_4x4()


def shots(only=None):
    src = rv.shipped("skeleton__a")
    now = [o for o in src if o.type == "MESH"]
    rig0 = next(o for o in src if o.type == "ARMATURE")
    F = {k: (bpy.data.objects["v2_skeleton_" + k], bpy.data.objects[f"v2_skeleton_{k}_rig"]) for k in KINDS}
    want = lambda i: not only or i in only                                                    # noqa: E731
    g2.clip(rig0, "idle", 1, "skeleton__a")
    for k, (o, rig) in F.items():
        g2.clip(rig, "idle", 1, "skeleton__a")
    g2.at_frame(10)
    for k, (o, rig) in F.items():
        g2.freeze(rig)
        stance(rig, k)
        rig.scale = V(rig0.scale) * KINDS[k]["scale"]
    bpy.context.view_layer.update()
    three = dict(az=-28, el=8)
    if want("S0"):
        rv.pair("S0", "Today's skeleton", "The one model the story uses three times over, on the left; the guard, the closest of the new three, on the right.", now, [F["guard"][0]], (("three-quarter", three), ("back", dict(az=155, el=10))), group="S", story=True)
    for i, k, title, text in (("S1", "guard", "The guard", "Dented kettle helmet, a round shield with a third broken off, a rusty sword with a notch. Middle height, square on."),
                              ("S2", "tall", "The tall one", "An eighth taller and stooped, a torn hood and cloak, two ribs snapped, a notched cleaver."),
                              ("S3", "small", "The small one", "A seventh shorter, a hole in the skull and a bandage over the dead eye, the left forearm gone, a thigh bone for a club.")):
        if want(i):
            rv.pair(i, title, text, now, [F[k][0]], (("three-quarter", three), ("front", dict(az=0, el=5)), ("back", dict(az=155, el=10))), group="S", story=True)
    J = lambda k, n, d=(0, 0, 0): tuple(V(F[k][1].matrix_world @ F[k][1].pose.bones[n].head) - rv.HOME + V(d))          # noqa: E731
    o = F["guard"][0]
    for i, title, text, views in (
            ("S4", "Skull and jaw", "Deep sockets under an angry brow, cheekbones, a nose hole, a row of separate teeth with gaps, a crack. The jaw is its own piece on today's jaw bone.", (("tall", "tall", J("tall", "head", (0, -0.08, 0.17)), 0.32, -20, 4), ("small", "small", J("small", "head", (0, -0.04, 0.18)), 0.30, 15, 6))),
            ("S5", "Ribs and limbs", "Each vertebra, five pairs of ribs on a breastbone, collarbones and shoulder blades, two bones in the forearm and shin, finger and toe bones.", (("chest", "small", J("small", "chest", (0, -0.02, -0.02)), 0.17, -25, 6), ("arm and leg", "tall", J("tall", "hips", (0, 0, 0.02)), 0.24, -50, 6))),
            ("S6", "Gear", "Helmet, shield, sword, cleaver, bone club. Rust sits in patches at the edges and rivets catch the light.", (("shield", "guard", J("guard", "lowerarm.l", (0.05, -0.06, -0.06)), 0.18, 40, 6), ("sword", "guard", J("guard", "hand.r", (0, -0.12, 0.0)), 0.20, -60, 10), ("cleaver", "tall", J("tall", "hand.r", (0, -0.10, 0)), 0.18, -60, 10)))):
        if want(i):
            for n, (label, k, c, r, az, el) in enumerate(views):
                rv.pair(i, title, text, now, [F[k][0]], ((label, dict(az=az, el=el, focus=g2.ball_points(c, r * 0.72))),), group="S", size=(520, 520), fresh=n == 0)
    if want("S7"):
        rv.pair("S7", "Eye glow", "A cut light in each socket, lit when they are up, out in the bundle. The soft halo around it is the page's own work.", now, [F["guard"][0]], (("", dict(az=0, el=2, focus=g2.ball_points(J("guard", "head", (0, -0.12, 0.17)), 0.10))),), group="S", size=(520, 520))
    g2.rest(rig0, *[r for _, r in F.values()])


if __name__ == "__main__" or os.environ.get("GG_RUN") == "skeleton":
    os.environ["GG_RUN"] = ""
    steps = os.environ.get("GG_STEPS", "build shots").split()
    ids = os.environ.get("GG_IDS", "").split()
    if "build" in steps:
        for k_ in KINDS:
            build(k_)
    if "shots" in steps:
        with rv.studio():
            shots(ids or None)
        rv.look_sheet(ids or [f"S{i}" for i in range(8)], os.path.join(rv.WORK, "skeleton.jpg"), cell=int(os.environ.get("GG_CELL", "260")), cols=3, stories=True, max_views=5)
