"""The proposed nature, island and new pieces.

    node live.mjs run nature_v2.py GG_RUN=nature GG_IDS="N1 N2 ... I1 I2 I3 X1 ... X10" GG_SHEET=nature

The island's walking surface, the grown land and the map keep today's meshes point for point (feet, the entrance's
drawing and the land's four shapes stand on them); they are repainted corner by corner. The island's underside gets new
rock, roots and floating chunks hung on it.
"""
import importlib
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit_v2 as k2  # noqa: E402
import props_v2 as pr  # noqa: E402
import review as rv  # noqa: E402

for _m in (k2, rv, pr):                                      # paints fresh from the scripts, whatever ran before
    importlib.reload(_m)

V, TAU, T, mix = Vector, math.tau, k2.T, k2.mixp
k2.PAINTS.update({
    "leaf": ("#6fa52c", 0.03), "leaf_l": ("#b4d440", 0.05), "leaf_d": ("#3f7424", 0.0), "leaf_dd": ("#264f20", 0.0), "leaf_y": ("#d9dc4e", 0.05),
    "pine": ("#2f7a45", 0.03), "pine_l": ("#58a557", 0.05), "pine_d": ("#1d5638", 0.0), "pine_dd": ("#123c2c", 0.0),
    "bark": ("#7d4c2c", 0.0), "bark_l": ("#a86f41", 0.0), "bark_d": ("#4b2b1d", 0.0),
    "rk": ("#8d8794", 0.08), "rk_l": ("#b9b2b4", 0.1), "rk_d": ("#5b5668", 0.04), "clay": ("#a8653a", 0.0), "clay_l": ("#cf8c50", 0.0), "clay_d": ("#6f3d28", 0.0), "soil": ("#4d2d22", 0.0),
    "petal": ("#fdf4dc", 0.05), "petal_d": ("#e3c9a4", 0.0), "eye": ("#f2ae22", 0.1), "bell": ("#7d6bd0", 0.05), "bell_l": ("#a898ea", 0.05), "poppy": ("#e2553a", 0.05), "poppy_l": ("#f58158", 0.05), "stem": ("#4f8a2e", 0.0), "berry": ("#d23f38", 0.5),
    "snow": ("#f4f8fd", 0.25), "snow_l": ("#ffffff", 0.35), "snow_d": ("#bccde6", 0.15), "water": ("#6f9db4", 0.95), "water_l": ("#b7d6de", 0.95), "water_d": ("#3f6a80", 0.95), "mud": ("#5d3a28", 0.35),
    "wing": ("#f29a2e", 0.05), "wing_l": ("#ffd15c", 0.05), "wing_d": ("#5a2a1a", 0.0), "moth": ("#d8c6a2", 0.0), "moth_l": ("#f5ead0", 0.0), "moth_d": ("#8d7352", 0.0), "robin": ("#d8582c", 0.0), "feather": ("#7a6550", 0.0), "feather_l": ("#a68f70", 0.0), "feather_d": ("#4a3a30", 0.0), "beak": ("#e6a62e", 0.3),
})


# ---------------------------------------------------------------- the plants and rocks
def leafmass(b, c, r, seed, squash=0.88, sub=2, rows=((0.62, 6), (0.12, 9)), others=()):
    """A round lump of leaves, faceted, with rows of leaf points lying over it like shingles."""
    q = random.Random(seed)
    c = V(c)
    b.ball(c, (r, r, r * squash), sub, "leaf", 0.05, None, lambda n: mix("leaf", "leaf_l", min(1, 0.15 + 1.0 * n.z + q.uniform(-0.12, 0.12))) if n.z > 0.05 else mix("leaf", "leaf_d", min(1, 0.35 - 1.1 * n.z)) if n.z > -0.55 else "leaf_dd")
    def on(a, z, k):
        s = math.sqrt(max(0, 1 - z * z))
        return c + V((math.cos(a) * s * r, math.sin(a) * s * r, z * r * squash)) * k
    for z, n in rows:
        for k in range(n):
            a = (k + q.uniform(-0.25, 0.25)) / n * TAU + z * 3
            w = TAU / n * 0.40
            z1 = z - q.uniform(0.34, 0.46)
            pts = [c + (on(a + s * w, z + u, 1.0) - c) * f for s, u, f in ((-1, 0.0, 1.00), (0, 0.10, 1.02), (1, 0.0, 1.00))] + [c + (on(a, z1, 1.0) - c) * 1.13]
            mid = c + (on(a, z - 0.12, 1.0) - c) * 1.09
            if any((pts[3] - V(c2)).length < r2 * 0.93 for c2, r2 in others):
                continue
            hi = "leaf_y" if z > 0.4 and k % 3 == 0 else "leaf_l"
            b.raw(pts + [mid], [[0, 3, 4], [4, 3, 2], [0, 4, 1], [1, 4, 2], [3, 0, 2]], [mix("leaf", "leaf_l", 0.55 if z > 0.4 else 0.25), mix("leaf", "leaf_d", 0.15), hi, hi, "leaf_dd"])


def hero_tree():
    b = k2.Build("tree", 21)
    r = random.Random(4)
    pts = k2.curve([V((0, 0, -0.02)), V((0.03, 0.0, 0.45)), V((-0.05, 0.03, 0.95)), V((0.05, -0.02, 1.45)), V((0.02, 0.0, 1.95))], 9)
    rad = [0.300, 0.215, 0.178, 0.160, 0.150, 0.146, 0.142, 0.130, 0.105]
    b.tube(pts, rad, 12, lambda i, k: "bark_l" if (k + i // 2) % 4 == 0 else "bark_d" if (k + i // 2) % 4 == 2 else "bark", shape=lambda k: 1.13 if k % 2 == 0 else 0.88)
    for k in range(6):                                       # roots, gripping the ground
        a = k / 6 * TAU + 0.35 + r.uniform(-0.2, 0.2)
        d, L = V((math.cos(a), math.sin(a), 0)), r.uniform(0.42, 0.62)
        s = V((-d.y, d.x, 0)) * r.uniform(-0.12, 0.12)
        b.tube([d * 0.13 + V((0, 0, 0.34)), d * 0.26 + V((0, 0, 0.135)), d * L * 0.75 + s + V((0, 0, 0.060)), d * L + s * 2 + V((0, 0, -0.03))], [0.070, 0.088, 0.058, 0.0], 5, ["bark", "bark_l", "bark"])
    b.lathe([(0.075, 0), (0.060, 0.02), (0.0, 0.012)], 7, ["bark_l", "soil"], T(-0.055, -0.168, 0.98, rx=84, rz=-12))      # a knothole
    limbs = [((0.02, 0, 1.40), (0.62, 0.05, 1.72)), ((-0.02, 0, 1.30), (-0.62, 0.12, 1.66)), ((0.0, 0, 1.55), (0.10, -0.55, 1.90)), ((0, 0, 1.62), (0.05, 0.60, 2.02)), ((0, 0, 1.85), (-0.12, 0.0, 2.45))]
    for p, q in limbs:
        p, q = V(p), V(q)
        b.tube([p, p.lerp(q, 0.55) + V((0, 0, -0.05)), q], [0.085, 0.062, 0.035], 6, ["bark", "bark_l"])
    ms = [((0.12, 0.05, 2.58), 0.70), ((-0.66, 0.02, 1.98), 0.60), ((0.86, -0.06, 2.04), 0.62), ((0.10, -0.60, 2.02), 0.56), ((0.08, 0.66, 2.10), 0.60), ((-0.40, 0.18, 2.52), 0.46)]
    for k, (c, q) in enumerate(ms):
        leafmass(b, c, q, k + 3, others=[m for m in ms if m[0] != c])
    return b


def pine():
    b = k2.Build("pine", 22)
    r = random.Random(2)
    b.tube([V((0, 0, -0.02)), V((0.01, 0, 0.30)), V((0, 0, 0.95))], [0.135, 0.095, 0.060], 7, lambda i, k: "bark_l" if k % 3 == 0 else "bark_d" if k % 3 == 1 else "bark", shape=lambda k: 1.12 if k % 2 else 0.92)
    for k in range(3):
        a = k * 2.1 + 0.3
        b.tube([V((math.cos(a) * 0.06, math.sin(a) * 0.06, 0.12)), V((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.03)), V((math.cos(a) * 0.25, math.sin(a) * 0.25, -0.03))], [0.050, 0.042, 0.0], 4, "bark")
    tiers = 6
    for t in range(tiers):                                   # each tier a skirt of drooping boughs, every other bough longer
        u = t / (tiers - 1)
        z0, R = 0.40 + 1.78 * u ** 0.94, 0.70 * (1 - u) ** 0.86 + 0.115
        n = 9 if t < 4 else 7
        top = V((0.02 * math.sin(t * 2), 0.02 * math.cos(t * 2), z0 + 0.44 + 0.02 * t))
        off = t * 0.35
        mid, tips, dips = [], [], []
        for k in range(n):
            a = off + k / n * TAU
            q = R * (r.uniform(0.92, 1.08))
            mid.append(top + V((math.cos(a) * q * 0.55, math.sin(a) * q * 0.55, -0.225)))
            tips.append(V((math.cos(a) * q, math.sin(a) * q, z0 - 0.055 - 0.05 * (1 - u) + r.uniform(-0.03, 0.03))))
            a2 = a + 0.5 / n * TAU
            dips.append(V((math.cos(a2) * q * 0.70, math.sin(a2) * q * 0.70, z0 + 0.055)))
        vs = [top] + mid + tips + dips + [V((0, 0, z0 + 0.16))]
        M, P_, D, c = (lambda k: 1 + k % n), (lambda k: 1 + n + k % n), (lambda k: 1 + 2 * n + k % n), 3 * n + 1
        fs, ps = [], []
        for k in range(n):
            lit = "pine_l" if k % 3 == 0 else mix("pine", "pine_l", 0.25 + 0.4 * u)
            fs += [[0, M(k), M(k + 1)], [M(k), P_(k), D(k)], [M(k), D(k), M(k + 1)], [M(k + 1), D(k), P_(k + 1)], [P_(k), c, D(k)], [D(k), c, P_(k + 1)]]
            ps += ["pine" if k % 2 else mix("pine", "pine_d", 0.4), lit, "pine", mix(lit, "pine_d", 0.35), "pine_dd", "pine_d"]
        b.raw(vs, fs, ps)
    b.lathe([(0.035, 2.52), (0.0, 2.64)], 5, "pine_l")
    return b


def bush():
    b = k2.Build("bush", 23)
    r = random.Random(7)
    ms = [((0, 0.05, 0.30), 0.38, 2), ((-0.36, 0.04, 0.20), 0.29, 2), ((0.40, -0.02, 0.21), 0.30, 2), ((0.12, -0.32, 0.14), 0.21, 1), ((-0.12, 0.32, 0.20), 0.26, 1)]
    for k, (c, q, sub) in enumerate(ms):
        leafmass(b, c, q, k + 11, 0.92, sub, ((0.35, 6),) if sub > 1 else ((0.35, 4),), [m[:2] for m in ms if m[0] != c])
    for k in range(6):
        c, q, _ = ms[(k * 2) % 5]
        a = k * 1.9 - 1.6
        b.lathe([(0.0, -0.022), (0.024, 0.0), (0.0, 0.022)], 4, "berry", Matrix.Translation(V(c) + V((math.cos(a) * 0.8, math.sin(a) * 0.8, 0.52)).normalized() * q * 1.02))
    return b


def grass():
    b = k2.Build("grass", 24)
    r = random.Random(5)
    for k in range(9):
        a = k * 2.4
        d = V((math.cos(a), math.sin(a), 0))
        big = k % 3 == 0
        b.blade(d * r.uniform(0.02, 0.075), d, r.uniform(0.25, 0.75), (0.40 if big else 0.27) * r.uniform(0.88, 1.08), 0.034 if big else 0.028, ("leaf_d", "leaf", "leaf_l") if k % 4 else ("leaf_d", "leaf_l", "leaf_y"), seg=3)
    return b


def flowers():
    b = k2.Build("flowers", 25)
    r = random.Random(9)
    def head(p, n, R, petals, c0, c1, cup=0.25):
        n = V(n).normalized()
        s = n.orthogonal().normalized()
        t = n.cross(s)
        for k in range(petals):
            a = k / petals * TAU
            d, e = s * math.cos(a) + t * math.sin(a), s * -math.sin(a) + t * math.cos(a)
            q = [p + d * R * 0.18, p + d * R * 0.70 + e * R * 0.24 + n * R * cup * 0.7, p + d * R + n * R * cup, p + d * R * 0.70 - e * R * 0.24 + n * R * cup * 0.7]
            b.raw(q + [p - n * 0.006 + d * R * 0.5], [[0, 3, 2, 1], [1, 2, 4], [2, 3, 4], [0, 1, 4], [3, 0, 4]] if False else [[0, 3, 2, 1], [0, 1, 2, 3]], [c0 if k % 2 else c1, c1])
        b.lathe([(R * 0.30, 0.0), (R * 0.24, R * 0.16), (0, R * 0.24)], 6, "eye", k2.along(p - n * 0.002, p + n))
    st = lambda p0, p1, w=0.010: b.tube([V(p0), (V(p0) + V(p1)) / 2 + V((0, 0, 0.02)), V(p1)], [w * 1.2, w, w * 0.8], 3, "stem", close=(False, False))        # noqa: E731
    st((0, 0, 0), (0.06, 0.0, 0.435))
    head(V((0.06, 0, 0.440)), (0.12, -0.45, 1), 0.118, 7, "petal", "petal_d")
    st((-0.06, 0.03, 0), (-0.235, 0.05, 0.320))
    head(V((-0.235, 0.05, 0.325)), (-0.5, -0.25, 1), 0.105, 7, "petal", "petal_d")
    st((0.08, -0.03, 0), (0.235, -0.05, 0.275))
    head(V((0.235, -0.05, 0.278)), (0.45, -0.5, 1), 0.098, 5, "poppy", "poppy_l", 0.55)
    st((0.02, 0.09, 0), (0.06, 0.20, 0.31))
    for z, q in ((0.19, 0.030), (0.235, 0.028), (0.28, 0.024), (0.315, 0.018)):
        b.lathe([(q, -0.022), (q * 0.4, 0.014)], 4, ["bell"], T(0.02 + 0.13 * z, 0.09 + 0.36 * z, z + 0.005), caps=("bell_l", "bell"))
    for k in range(5):
        a = k * 2.4 + 0.6
        b.blade(V((math.cos(a) * 0.03, math.sin(a) * 0.03, 0)), (math.cos(a), math.sin(a), 0), 0.75, 0.16, 0.026, ("leaf_d", "leaf", "leaf_l"), seg=2)
    return b


def moss_on(b, p, n, r, seed=0):
    """A cushion of moss lying on a surface."""
    q = random.Random(seed)
    M = k2.along(p, p + V(n))
    m = 8
    rim = [V((math.cos(k / m * TAU) * r * q.uniform(0.8, 1.15), math.sin(k / m * TAU) * r * q.uniform(0.8, 1.15), -0.02 * r)) for k in range(m)]
    inn = [V((v.x * 0.62, v.y * 0.62, r * q.uniform(0.18, 0.26))) for v in rim]
    b.rings([rim, inn], lambda i, k: "moss" if k % 3 else "leaf_d", close=(False, True), caps=("moss", "moss_l"), M=M)


def rock(which):
    b = k2.Build("rock_" + which, dict(large=31, medium=32, small=33)[which])
    pa = dict(paint="rk", light="rk_l", dark="rk_d")
    if which == "large":
        b.stone((0.0, 0.05, 0.225), (0.47, 0.47, 0.37), n=34, floor=-0.04, moss=0.35, **pa)
        b.stone((-0.17, -0.20, 0.135), (0.27, 0.23, 0.20), n=22, floor=-0.03, **pa)
        b.stone((0.44, -0.16, 0.085), (0.20, 0.20, 0.145), n=18, floor=-0.03, moss=0.2, **pa)
        b.stone((0.28, 0.42, 0.05), (0.13, 0.12, 0.09), n=12, floor=-0.02, **pa)
        moss_on(b, V((-0.06, 0.10, 0.530)), (0.1, 0.0, 1), 0.20, 1)
        moss_on(b, V((-0.20, -0.22, 0.325)), (-0.1, -0.3, 1), 0.10, 2)
    elif which == "medium":
        b.stone((0.0, 0.0, 0.165), (0.345, 0.35, 0.27), n=28, floor=-0.03, moss=0.3, **pa)
        b.stone((0.31, -0.10, 0.065), (0.155, 0.16, 0.115), n=16, floor=-0.02, **pa)
        b.stone((-0.24, -0.20, 0.045), (0.12, 0.10, 0.085), n=12, floor=-0.02, **pa)
        moss_on(b, V((-0.04, 0.04, 0.382)), (0, 0.1, 1), 0.15, 3)
    else:
        b.stone((0.02, 0.03, 0.110), (0.250, 0.270, 0.180), n=24, floor=-0.02, moss=0.2, **pa)
        b.stone((0.24, -0.07, 0.045), (0.110, 0.105, 0.085), n=14, floor=-0.015, **pa)
        b.stone((-0.17, -0.17, 0.030), (0.075, 0.07, 0.055), n=10, floor=-0.01, **pa)
    return b


# ---------------------------------------------------------------- new pieces
def root_hang(b, p, L, r=0.03, seed=0, way=(0, 0, 0)):
    q = random.Random(seed)
    p = V(p)
    pts = [p]
    for k in range(5):
        pts.append(pts[-1] + V((q.uniform(-0.10, 0.10) * L, q.uniform(-0.10, 0.10) * L, -L / 5)) + V(way) * L / 5)
    b.tube(pts, [r, r * 0.92, r * 0.75, r * 0.55, r * 0.35, 0.0], 5, ["bark", "bark_l", "bark", "bark_l", "bark"])
    for k in (2, 3):
        d = V((q.uniform(-1, 1), q.uniform(-1, 1), -0.8)).normalized()
        b.tube([pts[k], pts[k] + d * L * 0.13, pts[k] + d * L * 0.24 + V((0, 0, -0.04 * L))], [r * 0.45, r * 0.32, 0.0], 4, "bark")


def roots():
    b = k2.Build("roots", 41)
    for k, (x, L) in enumerate(((-0.28, 0.75), (-0.08, 1.05), (0.14, 0.62), (0.32, 0.88))):
        root_hang(b, (x, 0.04 * (k % 2), 0.0), L, 0.045 - 0.006 * (k % 2), k)
    b.stone((0, 0.03, 0.06), (0.48, 0.24, 0.13), "clay", "clay_l", "soil", 22)
    return b


def moss_patch():
    b = k2.Build("moss", 42)
    for k, (x, y, r) in enumerate(((0, 0, 0.17), (0.20, 0.06, 0.11), (-0.17, 0.09, 0.12), (0.05, -0.17, 0.08))):
        moss_on(b, V((x, y, 0.0)), (0, 0, 1), r, k)
    for k in range(5):
        a = k * 1.3
        p = V((math.cos(a) * 0.09, math.sin(a) * 0.07, 0.035))
        b.tube([p, p + V((0.01, 0, 0.060))], 0.0045, 3, "leaf_l")
        b.lathe([(0.011, -0.004), (0.0, 0.018)], 4, "clay_l", Matrix.Translation(p + V((0.01, 0, 0.058))))
    return b


def pebbles():
    b = k2.Build("pebbles", 43)
    r = random.Random(3)
    for k in range(9):
        a, d = k * 2.4, 0.09 * math.sqrt(k) * 1.05
        q = r.uniform(0.026, 0.060)
        c = ("rk", "rk_l", "rk_d") if k % 3 else ("clay", "clay_l", "clay_d")
        b.stone((math.cos(a) * d, math.sin(a) * d, q * 0.35), (q * 1.25, q, q * 0.62), *c, n=9, floor=-0.008)
    return b


def butterfly():
    b = k2.Build("butterfly", 44)
    b.tube([V((0, 0.045, 0.004)), V((0, 0.0, 0.0)), V((0, -0.030, 0.004)), V((0, -0.044, 0.008))], [0.003, 0.0075, 0.0085, 0.004], 5, ["wing_d", "ink", "wing_d"])
    for s in (-1, 1):
        b.tube([V((s * 0.003, -0.044, 0.010)), V((s * 0.014, -0.066, 0.026))], [0.0016, 0.0024], 3, "ink")
        up = lambda x, y, z=0.0: V((s * x * 0.86, y, 0.006 + x * 0.52 + z))                   # noqa: E731
        fore = [(0.004, -0.024), (0.050, -0.070), (0.100, -0.078), (0.104, -0.040), (0.072, -0.004), (0.004, 0.0)]
        hind = [(0.004, 0.002), (0.066, 0.004), (0.082, 0.036), (0.052, 0.066), (0.020, 0.044)]
        for out, c0, spot in ((fore, "wing", (0.066, -0.045, 0.014)), (hind, "wing_l", (0.050, 0.030, 0.012))):
            n = len(out)
            cx = V((sum(p[0] for p in out) / n, sum(p[1] for p in out) / n))
            inn = [cx + (V(p) - cx) * 0.76 for p in out]
            vs = [up(*p) for p in out] + [up(p.x, p.y, 0.0014) for p in inn] + [up(p.x, p.y, -0.0014) for p in inn]
            fs, ps = [], []
            for k in range(n):
                j = (k + 1) % n
                f, g = [k, j, n + j, n + k], [j, k, 2 * n + k, 2 * n + j]
                fs += [f if s > 0 else f[::-1], g if s > 0 else g[::-1]]
                ps += ["wing_d", "wing_d"]
            f, g = [n + k for k in range(n)], [2 * n + k for k in range(n)][::-1]
            fs += [f if s > 0 else f[::-1], g if s > 0 else g[::-1]]
            ps += [c0, c0]
            b.raw(vs, fs, ps)
            x, y, q = spot
            dot = [up(x + math.cos(a) * q, y + math.sin(a) * q, 0.0026) for a in [j / 6 * TAU for j in range(6)]]
            b.raw(dot, [list(range(6)) if s > 0 else list(range(6))[::-1]], "wing_l" if c0 == "wing" else "poppy")
    return b


def bird():
    """A robin, standing."""
    b = k2.Build("bird", 45)
    def tone(n):
        p = V((n.x * 0.043, n.y * 0.056, 0.082 + n.z * 0.044))
        if p.y < -0.028 and p.z > 0.050 and p.z < 0.115:
            return "robin"
        return "feather_l" if n.z < -0.3 else mix("feather", "feather_l", max(0, n.z) * 0.6)
    b.ball((0, 0.0, 0.082), (0.043, 0.056, 0.044), 2, "feather", 0.0, None, tone)
    b.ball((0, -0.034, 0.135), (0.031, 0.033, 0.030), 2, "feather", 0.0, None, lambda n: "robin" if n.y < -0.3 and n.z < 0.36 else "feather" if n.z < 0.5 else "feather_d")
    b.lathe([(0.008, 0), (0.0, 0.022)], 4, "beak", k2.along(V((0, -0.062, 0.132)), V((0, -0.090, 0.129))))
    for s in (-1, 1):
        b.ball((s * 0.021, -0.053, 0.143), 0.0052, 1, "ink")
        b.prism([(-0.034, 0.018), (0.012, 0.026), (0.062, -0.004), (0.022, -0.020), (-0.028, -0.014)], 0.010, T(s * 0.041, 0.004, 0.088, rz=90 if s > 0 else 90, rx=0) @ T(ry=14), "feather_d", ch=0.002)
        b.tube([V((s * 0.015, 0.004, 0.044)), V((s * 0.016, -0.002, 0.022)), V((s * 0.016, 0.002, 0.004))], 0.0028, 4, "beak")
        for d in (-0.4, 0, 0.4):
            b.tube([V((s * 0.016, 0.002, 0.004)), V((s * 0.016 + d * 0.016, -0.018, 0.002))], [0.0028, 0.0010], 3, "beak")
    b.prism([(-0.014, 0.0), (0.014, 0.0), (0.019, 0.070), (-0.019, 0.070)], 0.007, T(0, 0.046, 0.090, rx=-68), "feather_d", ch=0.002)
    return b


def moth():
    b = k2.Build("moth", 46)
    b.tube([V((0, 0.040, 0)), V((0, 0.006, 0)), V((0, -0.024, 0.002))], [0.004, 0.010, 0.008], 6, ["moth", "moth_l"])
    for s in (-1, 1):
        b.tube([V((s * 0.004, -0.026, 0.004)), V((s * 0.020, -0.046, 0.012))], [0.0030, 0.0008], 3, "moth_d")
        for out, z, c in (([(0.003, -0.018), (0.062, -0.052), (0.080, -0.020), (0.046, 0.020), (0.003, 0.008)], 0.004, "moth"), ([(0.003, 0.004), (0.046, 0.014), (0.052, 0.044), (0.022, 0.050)], 0.001, "moth_l")):
            vs = [V((s * x, y, z + x * 0.22)) for x, y in out]
            n = len(vs)
            c_ = sum(vs, V()) / n
            vs += [c_ + V((0, 0, 0.003)), c_ - V((0, 0, 0.002))]
            fs, ps = [], []
            for k in range(n):
                f, g = [k, (k + 1) % n, n], [(k + 1) % n, k, n + 1]
                fs += [f if s > 0 else f[::-1], g if s > 0 else g[::-1]]
                ps += [c if k % 2 else mix(c, "moth_d", 0.45), "moth_d"]
            b.raw(vs, fs, ps)
    return b


def puddle():
    b = k2.Build("puddle", 47)
    r = random.Random(8)
    n = 14
    k_ = [r.uniform(0.84, 1.14) for _ in range(n)]
    ring = lambda q, z, w=1.0: [V((math.cos(k / n * TAU) * 0.55 * k_[k] * q, math.sin(k / n * TAU) * 0.36 * k_[k] * q, z)) for k in range(n)]          # noqa: E731
    b.rings([ring(1.16, -0.004), ring(1.05, 0.014), ring(0.96, 0.006)], lambda i, k: "mud" if i else "clay_d", (False, False))
    b.rings([ring(0.97, 0.006), ring(0.60, 0.0065)], lambda i, k: "water" if k % 4 else "water_l", close=(False, True), caps=("water", "water_l"))
    b.rings([ring(0.62, 0.0075), ring(0.58, 0.0100), ring(0.54, 0.0075)], "water_l", (False, False))         # a drop's ring
    b.rings([ring(0.30, 0.0075), ring(0.27, 0.0100), ring(0.24, 0.0075)], "water_l", (False, False))
    for k in range(5):
        a = k * 1.37 + 0.4
        b.stone((math.cos(a) * 0.60, math.sin(a) * 0.40, 0.006), (0.040, 0.034, 0.022), "rk", "rk_l", "rk_d", n=8, floor=-0.004)
    return b


def snow_on(o, name, thick=0.045, slope=0.50, keep=None, least=0.0):
    """A cap of snow over every top of an object that the sky can see: its own faces, lifted, thinned at their edges."""
    me = o.data
    M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(vs, polys)
    n3 = M.to_3x3().inverted().transposed()
    key = {}
    weld = []
    def idx(v):
        k = tuple(round(x, 3) for x in v)
        if k not in key:
            key[k] = len(weld)
            weld.append(V(v))
        return key[k]
    tops = []
    for p in me.polygons:
        n = (n3 @ p.normal).normalized()
        c = M @ p.center
        if n.z < slope or p.area < least or (keep and not keep(c - rv.HOME, n)):
            continue
        if tree.ray_cast(c + V((0, 0, 0.01)), V((0, 0, 1)), 3.0)[0] is not None and (tree.ray_cast(c + V((0, 0, 0.01)), V((0, 0, 1)), 3.0)[0].z - c.z) > 0.02:
            continue
        f = []
        for v in p.vertices:
            i = idx(vs[v])
            if i not in f:
                f.append(i)
        if len(f) > 2:
            tops.append(f)
    use = {}
    for f in tops:
        for a, c in zip(f, f[1:] + f[:1]):
            use[(a, c)] = use.get((a, c), 0) + 1
    border = [(a, c) for (a, c) in use if (c, a) not in use]
    edge = {i for e in border for i in e}
    r = random.Random(1)
    co = [p - rv.HOME for p in weld]
    b = k2.Build(name, 51)
    up = [p + V((0, 0, thick * (0.42 if i in edge else 1.0) * r.uniform(0.85, 1.2))) for i, p in enumerate(co)]
    m = len(co)
    drop = [p - V((0, 0, thick * 0.28)) for p in co]
    for f in tops:
        b.raw([up[i] for i in f], [list(range(len(f)))], "snow_l" if r.random() < 0.35 else "snow")
    for a, c in border:
        b.raw([up[a], drop[a], drop[c], up[c]], [[0, 1, 2, 3]], "snow_d" if r.random() < 0.5 else "snow")
    return b


# ---------------------------------------------------------------- the ground, repainted point for point
L_ = lambda p: np.array(k2.paint_of(p)[0])                                                    # noqa: E731


def repaint(o, name, fn, gloss=0.03, jitter=0.05, seed=3):
    """A copy of a shipped mesh with new paint. fn(corner point, face centre, normal, own colour, face index) -> linear."""
    c = o.copy()
    c.data = o.data.copy()
    c.name = name
    rv.coll("v2_nature", rv.coll("review_v2")).objects.link(c)
    c.parent = None
    c.matrix_world = Matrix.Translation(-V(rv.HOME)) @ o.matrix_world
    me = c.data
    src = me.color_attributes[0]
    own = np.empty(len(src.data) * 4, dtype=np.float32)
    src.data.foreach_get("color", own)
    own = own.reshape(-1, 4)[:, :3]
    out = np.ones((len(me.loops), 4), dtype=np.float32)
    r = random.Random(seed)
    M = c.matrix_world
    N = M.to_3x3().inverted().transposed()
    vs = [M @ v.co for v in me.vertices]
    for p in me.polygons:
        k = 1 + jitter * r.uniform(-1, 1)
        n = (N @ p.normal).normalized()
        ctr = M @ p.center
        col = own[p.loop_start if src.domain == "CORNER" else p.vertices[0]]
        for li in p.loop_indices:
            out[li, :3] = np.clip(fn(vs[me.loops[li].vertex_index], ctr, n, col, p.index) * k, 0, 1)
        out[p.loop_start:p.loop_start + p.loop_total, 3] = gloss
    while len(me.color_attributes):
        me.color_attributes.remove(me.color_attributes[0])
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    a.data.foreach_set("color", out.ravel())
    me.color_attributes.active_color = a
    me.materials.clear()
    me.materials.append(k2.facet_material())
    return c


def n2(p, f, s=0.0):
    return noise.noise(V((p.x * f + s, p.y * f - s, 0.3 + s)))


def sm(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def is_dirt(c):
    return c[0] > c[1] * 1.15


def ground_paint(o, name, rim=None, scale=1.0):
    """Grass in warm and cool drifts with a lighter crest and a dark lip where it meets bare earth; earth paler where it
    is walked, darker and stained toward the grass."""
    me = o.data
    src = me.color_attributes[0]
    M = Matrix.Translation(-V(rv.HOME)) @ o.matrix_world
    pts = {True: [], False: []}
    for p in me.polygons:
        if p.normal.z > 0.4:
            c = src.data[p.loop_start if src.domain == "CORNER" else p.vertices[0]].color
            pts[is_dirt(c)].append(M @ p.center)
    kd = {}
    for k, ps in pts.items():
        t = KDTree(max(1, len(ps)))
        for i, q in enumerate(ps):
            t.insert(q, i)
        t.balance()
        kd[k] = t if ps else None
    G, Gl, Gd, Gy, Gc = (L_(q) for q in ("#649b2b", "#93c038", "#3a7327", "#b5c544", "#3b8440"))
    D, Dl, Dd = (L_(q) for q in ("#b9794a", "#dba46a", "#7f4a2e"))

    def fn(p, c, n, own, i):
        dirt = is_dirt(own)
        if n.z < 0.25 and not dirt:
            t = sm((p.z + 0.55) / 0.6)
            return Gd * (0.55 + 0.45 * t) * (1 - t) + Gl * t
        other = kd[not dirt]
        d = min(9.0, other.find(p)[2]) if other else 9.0
        if dirt:
            t = sm(d / 0.75)
            col = Dd * (1 - t) + D * t
            q = sm(0.5 + 1.1 * n2(p, 0.9, 4)) * t
            col = col * (1 - 0.65 * q) + Dl * 0.65 * q
            return col
        a, w = n2(p, 0.28 / scale, 1), n2(p, 0.85 / scale, 7)
        col = G * 1.0
        t = sm(0.5 + 1.3 * a)
        col = col * (1 - 0.55 * t) + Gl * 0.55 * t
        t = sm(-0.1 - 1.5 * a)
        col = col * (1 - 0.6 * t) + Gc * 0.6 * t
        t = sm(1.6 * w - 0.25)
        col = col * (1 - 0.45 * t) + Gy * 0.45 * t
        t = sm(1 - d / 0.45)
        col = col * (1 - 0.62 * t) + Gd * 0.62 * t
        if rim:
            t = sm((V((p.x, p.y)).length - rim) / 0.55)
            col = col * (1 - 0.5 * t) + Gl * 0.5 * t
        return col
    return fn


def island():
    src = [o for o in rv.shipped("island__lp") if o.type == "MESH"]
    out = []
    S, Sl, Sd, C_, Cl, Cd, E = (L_(q) for q in ("rk", "rk_l", "rk_d", "clay", "clay_l", "clay_d", "soil"))
    for o in src:
        part = o.get("part") or o.name
        if "turf" in part or "fringe" in part:
            out.append(repaint(o, "v2_" + part.split(".")[0], ground_paint(o, "", rim=4.35), jitter=0.13))
            continue

        def fn(p, c, n, own, i, stone=("stone" in part or "rock" in part)):
            grey = own[2] > own[0] * 0.80
            t = sm((p.z + 1.95) / 1.7)
            if stone or grey:
                col = Sd * (1 - 0.5 - 0.5 * n.z) + Sl * (0.5 + 0.5 * n.z) if n.z > -0.2 else Sd
                return col * (0.72 + 0.28 * t)
            band = 0.5 + 0.5 * math.sin(p.z * 9.0 + 1.6 * n2(p, 0.55, 2))                    # beds of clay and dark earth
            col = Cd * (1 - band) + C_ * band
            g = sm(0.55 + 1.5 * n2(c, 0.75, 9))                                                       # rock showing through it
            col = col * (1 - 0.75 * g) + (Sd * 0.5 + S * 0.5) * 0.75 * g
            if n.z > 0.15:
                col = col * 0.45 + Cl * 0.55
            return (col * t + E * (1 - t)) * (0.80 + 0.35 * t)
        out.append(repaint(o, "v2_" + part.split(".")[0], fn))
    # what is new: rock and roots under the lip, tufts over it, floating chunks
    b = k2.Build("island_new", 61)
    r = random.Random(12)
    body = next(o for o in src if "turf" not in (o.get("part") or o.name) and "fringe" not in (o.get("part") or o.name))
    allv = [M_ for o in src if o not in (None,) for M_ in [(Matrix.Translation(-V(rv.HOME)) @ o.matrix_world, o)]]
    vs, fs = [], []
    for M, o in allv:
        k = len(vs)
        vs += [M @ v.co for v in o.data.vertices]
        fs += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
    tree = BVHTree.FromPolygons(vs, fs)

    def wall(a, z):
        d = V((math.cos(a), math.sin(a), 0))
        hit = tree.ray_cast(d * 9 + V((0, 0, z)), -d)
        return (hit[0], d) if hit[0] else (d * 3.5 + V((0, 0, z)), d)
    for k in range(26):                                      # boulders let into the side, big ones under the front
        a = k / 26 * TAU + r.uniform(-0.09, 0.09)
        z = r.choice((-0.62, -0.95, -1.30, -1.60))
        p, d = wall(a, z)
        q = r.uniform(0.17, 0.36) * (1.15 if z > -1.1 else 0.9)
        if k % 3 == 0:
            b.stone(p - d * q * 0.35, (q * 1.15, q, q * 0.80), "clay", "clay_l", "clay_d", n=15)
        else:
            b.stone(p - d * q * 0.35, (q * 1.1, q, q * 0.85), "rk", "rk_l", "rk_d", n=15, moss=0.5 if z > -0.9 else 0.0)
    for k in range(9):                                       # the keel: hanging points of rock under the middle
        a, d = k * 2.4, 0.42 * math.sqrt(k) * 1.6
        c = V((math.cos(a) * d, math.sin(a) * d, -1.72 - 0.05 * (k % 3)))
        q = 0.62 - 0.030 * k
        L = 0.95 - 0.075 * k
        b.lathe([(q, 0.10), (q * 0.86, -0.18), (q * 0.45, -L * 0.62), (0.0, -L)], 7, ["clay_d", "soil" if k % 2 else "rk_d", "rk_d"], Matrix.Translation(c) @ T(rx=r.uniform(-8, 8), rz=k * 40), wob=0.12)
    for k in range(13):
        a = k / 13 * TAU + 0.3 + r.uniform(-0.1, 0.1)
        p, d = wall(a, -0.50)
        root_hang(b, p + d * 0.03, r.uniform(0.55, 1.15), r.uniform(0.030, 0.052), k + 20, d * 0.10)
    for k in range(30):                                      # grass spilling over the lip
        a = k / 30 * TAU + r.uniform(-0.06, 0.06)
        p, d = wall(a, -0.02)
        for j in range(2):
            s = V((-d.y, d.x, 0)) * (j - 0.5) * 0.16
            top = p + s + d * 0.015 + V((0, 0, -0.06))
            q = V((-d.y, d.x, 0)) * 0.060
            L = r.uniform(0.22, 0.42)
            b.raw([top - q, top + q, top + d * 0.10 + q * 0.7 + V((0, 0, -L * 0.45)), top + d * 0.10 - q * 0.7 + V((0, 0, -L * 0.45)), top + d * 0.07 + V((0, 0, -L)), top + d * 0.135 + V((0, 0, -L * 0.42))], [[0, 5, 1], [0, 3, 5], [1, 5, 2], [3, 4, 5], [5, 4, 2]], ["leaf_l", "leaf", "leaf", "leaf_d", "leaf_d"])
    for k, (a, d, z, q) in enumerate(((-1.95, 5.35, -1.30, 0.30), (-1.05, 5.55, -1.75, 0.22), (0.20, 5.45, -1.10, 0.26), (2.70, 5.50, -1.45, 0.34), (3.60, 5.30, -2.05, 0.20), (1.45, 5.40, -1.70, 0.25))):
        c = V((math.cos(a) * d, math.sin(a) * d, z))         # chunks that broke away and still float, turf on top
        b.stone(c - V((0, 0, q * 0.35)), (q, q * 0.9, q * 0.85), *(("rk", "rk_l", "rk_d") if k in (1, 2, 4) else ("clay", "clay_l", "soil")), n=18)
        m = 9
        if k in (1, 2, 4):
            continue
        rim = [c + V((math.cos(j / m * TAU) * q * 0.98, math.sin(j / m * TAU) * q * 0.90, 0.16 * q - (0.30 * q if j % 2 else 0.05 * q))) for j in range(m)]
        top = [c + V((math.cos(j / m * TAU) * q * 0.84, math.sin(j / m * TAU) * q * 0.76, 0.42 * q)) for j in range(m)]
        b.rings([rim, top], lambda i, j: "leaf_l" if j % 2 else "leaf", caps=("soil", "leaf"))
    new = pr.stand(b, "island_new", ao=0.45, reach=0.30, edge=0.40, rise=0.05)
    rv.settle(out)
    return out + [new]


def land():
    o = next(o for o in rv.shipped("land__grow") if o.type == "MESH")
    c = repaint(o, "v2_land_grow", ground_paint(o, "", scale=2.6), jitter=0.12)
    return rv.settle([c])


def map_sheet():
    o = next(o for o in rv.shipped("map_sheet__wide") if o.type == "MESH")
    A, Al, Ad, Ink, Gr, Bl = (L_(q) for q in ("#e2c390", "#f1dcb0", "#b98a55", "#54382a", "#aebb78", "#9fbdb8"))

    def fn(p, c, n, own, i):
        lum = own.mean()
        if lum < 0.44:                                       # the grid's ink: browner, thinner where it has worn
            t = sm(0.5 + 1.4 * n2(p, 0.35, 11))
            return Ink * (1 - 0.30 * t) + Ad * 0.30 * t
        a = n2(p, 0.12, 5)
        t = sm(0.5 + 1.4 * a)
        col = A * (1 - t) + Al * t
        cell = 0.96 + 0.08 * (math.sin(math.floor(c.x) * 12.9898 + math.floor(c.y) * 78.233) * 0.5 + 0.5)
        ex = max(abs(p.x) / 29.8, abs(p.y) / 25.3)
        t = sm((ex - 0.80) / 0.20)                           # burnt toward the sheet's edges
        col = col * (1 - 0.65 * t) + Ad * 0.65 * t
        for q in (abs(p.x - 9.9), abs(p.x + 9.9), abs(p.y - 8.4), abs(p.y + 8.4)):               # where it was folded
            t = sm(1 - q / 0.55)
            col = col * (1 - 0.30 * t) + Ad * 0.30 * t
        far = sm((V((p.x, p.y)).length - 7.0) / 4.0)         # washes of old paint, woods and water, away from the camp
        t = sm(2.2 * n2(p, 0.10, 21) - 0.25) * far
        col = col * (1 - 0.55 * t) + Gr * 0.55 * t
        t = sm(1 - abs(n2(p, 0.055, 33)) / 0.055) * far
        col = col * (1 - 0.55 * t) + Bl * 0.55 * t
        return col * cell
    c = repaint(o, "v2_map_sheet", fn, gloss=0.0, jitter=0.03)
    return rv.settle([c])


# ---------------------------------------------------------------- the pictures
PLANTS = {
    "N1": ("hero_tree", hero_tree, "Hero tree", "The crown is six round lumps, as in the reference, with rows of leaf points lying over them, lit above and deep below. A ridged trunk with a knothole, six roots that grip, five limbs. Same height and spread.", dict(ao=0.55, reach=0.45, rise=0.10, edge=0.30)),
    "N2": ("pine", pine, "Pine", "Six skirts of drooping boughs instead of four plain cones, a paler tip to each bough, dark undersides, ridged bark.", dict(ao=0.55, reach=0.30, rise=0.12, edge=0.30)),
    "N3": ("bush", bush, "Bush", "Round lumps with leaf points over them and a few red berries.", dict(ao=0.55, reach=0.20, rise=0.12, edge=0.30)),
    "N4": ("grass", grass, "Grass", "Nine folded blades that bend over at the tip, two of them turning yellow. Kept small because there are 640 of them.", dict(ao=0.35, reach=0.08, rise=0.30, edge=0.0)),
    "N5": ("flowers", flowers, "Flowers", "Daisies with separate petals, a poppy and a blue bell-flower in one clump, with leaves.", dict(ao=0.35, reach=0.06, rise=0.15, edge=0.0)),
    "N6": ("rock_large", lambda: rock("large"), "Large rock", "A cluster of four with chipped planes, pale tops and cushions of moss.", dict(ao=0.55, reach=0.18)),
    "N7": ("rock_medium", lambda: rock("medium"), "Medium rock", "Three stones and one cushion of moss.", dict(ao=0.55, reach=0.14)),
    "N8": ("rock_small", lambda: rock("small"), "Small rock", "Three stones.", dict(ao=0.55, reach=0.10)),
    "X1": ("roots", roots, "Hanging roots", "New. They hang from under the lip all round the island (shown here on a piece of its earth). They can sway.", dict(ao=0.5, reach=0.12)),
    "X2": ("moss", moss_patch, "Moss", "New. Cushions for rocks, the log and the tree's roots.", dict(ao=0.4, reach=0.06)),
    "X3": ("pebbles", pebbles, "Pebbles", "New. A scatter for path edges and the foot of the props.", dict(ao=0.5, reach=0.05)),
    "X6": ("butterfly", butterfly, "Butterfly", "New. Four wings, folded about the body; each pair is its own part so they can beat.", dict(ao=0.2, reach=0.02)),
    "X7": ("bird", bird, "Robin", "New. Stands on the signpost or the table and leaves when the skeletons come up.", dict(ao=0.4, reach=0.03)),
    "X8": ("moth", moth, "Moth", "New. For the lantern at night.", dict(ao=0.2, reach=0.02)),
    "X9": ("puddle", puddle, "Puddle", "New. A muddy rim, glossy water and two rings from a drop. The mirror shine is the page's own work.", dict(ao=0.3, reach=0.04)),
}
CAPS = (("hero_tree", 0.075, 0.45), ("pine", 0.050, 0.35), ("bush", 0.055, 0.45), ("rock_large", 0.055, 0.5), ("rock_medium", 0.045, 0.5), ("rock_small", 0.035, 0.5),
        ("anvil", 0.035, 0.7), ("barrel", 0.035, 0.7), ("bench", 0.035, 0.8), ("chest", 0.035, 0.6), ("crate", 0.040, 0.8), ("seat_log", 0.040, 0.45), ("signpost", 0.030, 0.6), ("table", 0.035, 0.8), ("mushroom", 0.030, 0.35), ("lantern_lit", 0.030, 0.6), ("sack_full", 0.035, 0.6), ("banner", 0.030, 0.7))

CLEAN = ("v2_hero_tree", "v2_pine", "v2_bush", "v2_rock_large", "v2_rock_medium", "v2_rock_small")        # no small parts to skip


def find(key):
    """The proposed object for a cap: ours by its short name."""
    for n in ("v2_" + key,):
        if n in bpy.data.objects:
            return bpy.data.objects[n]
    return None


def lay(objs, gap=0.35):
    """Stand things in a row for one picture. Returns their old places."""
    old, x = [], 0.0
    for group in objs:
        pts = rv.points(group)
        lo, hi = pts[:, 0].min(), pts[:, 0].max()
        for o in group:
            old.append((o, o.location.copy()))
            o.location.x += x - (lo - rv.HOME[0])
        x += hi - lo + gap
    bpy.context.view_layer.update()
    return old


def run(ids):
    for i in ids:
        if i in PLANTS:
            key, make, title, text, kw = PLANTS[i]
            o = pr.stand(make(), key, **kw)
            slot = {"N1": "hero_tree__lp", "N2": "pine__lp", "N3": "bush__lp", "N4": "grass__lp", "N5": "flowers__lp", "N6": "rock_large__lp", "N7": "rock_medium__lp", "N8": "rock_small__lp"}.get(i)
            now = [x for x in rv.shipped(slot) if x.type == "MESH"] if slot else []
            views = (("", dict(az=-30, el=14 if i not in ("X6", "X8", "X9", "X3", "X2") else 40)),)
            rv.pair(i, title, text, now, [o], views, group=i[0], story=bool(slot), **({} if slot else dict(tb=0)))
        elif i == "I1":
            new = island()
            now = [x for x in rv.shipped("island__lp") if x.type == "MESH"]
            rv.pair(i, "Island", "The walking surface is today's, point for point, repainted: warm and cool drifts in the grass, a dark lip where it meets the earth, paler earth where it is walked. New under it: beds of clay, set-in boulders, a keel of hanging rock, roots, grass spilling over the lip and six floating chunks, three of them with turf. For Stage 2: keep the turf mesh and its heights (feet, props and the entrance's drawing stand on them); the new pieces are a separate mesh and need their own lines or a late fade in the entrance.",
                    now, new, (("", dict(az=-20, el=24)), ("from below", dict(az=-20, el=-7)), ("the top", dict(az=0, el=58))), group="I", story=True)
        elif i == "I2":
            new = land()
            now = [x for x in rv.shipped("land__grow") if x.type == "MESH"]
            f = lambda c, r: np.array([[200 + c[0] + x * r, c[1] + y * r, c[2] + z * r * .3] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])               # noqa: E731
            for o in now + new:
                if o.data.shape_keys:
                    for k in o.data.shape_keys.key_blocks[1:]:
                        k.value = 1.0 if k.name == "s2.6" else 0.0
            rv.pair(i, "Grown land", "Paint only. Broad drifts of warm and cool green, dark lips along the paths, paler walked earth. For Stage 2: the mesh, its point order and its four shapes (s1, s1.6, s2.6, s4.2) must stay exactly as they are, and they do here.", now, new, (("", dict(az=-20, el=32, focus=f((0, 0, 0), 13))), ("nearer", dict(az=-20, el=22, focus=f((0, -9, 0), 5)))), group="I")
            for o in now + new:
                if o.data.shape_keys:
                    for k in o.data.shape_keys.key_blocks[1:]:
                        k.value = 0.0
        elif i == "I3":
            new = map_sheet()
            now = [x for x in rv.shipped("map_sheet__wide") if x.type == "MESH"]
            f = lambda c, r: np.array([[200 + c[0] + x * r, c[1] + y * r, c[2] + z * r * .3] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])               # noqa: E731
            rv.pair(i, "Map sheet", "Paint only. Browner ink that wears thin, parchment that burns toward its edges, fold lines, and faint washes of green and blue where old woods and rivers were painted. For Stage 2: the mesh is unchanged, so the pencil grid the entrance draws still lies on it.", now, new, (("", dict(az=-20, el=38, focus=f((0, 0, 0), 20))), ("nearer", dict(az=-20, el=30, focus=f((9, -6, 0), 5)))), group="I")
        elif i == "X10":
            made = {}
            for key, thick, slope in CAPS:
                o = find(key)
                if o is None:
                    print("NO OBJECT for a cap:", key)
                    continue
                keep = (lambda c, n: c.z > 0.9) if key == "pine" else None
                b = snow_on(o, "snow_" + key, thick, slope, keep, 0.0 if o.name in CLEAN else 0.0022)
                made[key] = (o, pr.stand(b, "snow_" + key, ao=0.25, reach=0.10, edge=0.10, rise=0.05, jitter=0.02))
                print("CAP", key, rv.tris([made[key][1]]))
            caps = sum(rv.tris([c]) for _, c in made.values())
            for n, (label, keys) in enumerate((("trees and rocks", ("hero_tree", "pine", "bush", "rock_large", "rock_medium", "rock_small")), ("the camp", ("table", "chest", "barrel", "crate", "signpost", "anvil")), ("and the rest", ("lantern_lit", "seat_log", "bench", "mushroom", "sack_full", "banner")))):
                g = [list(made[k]) for k in keys if k in made]
                old = lay(g)
                rv.pair(i, "Snow caps", "New. A cap for every top, laid on the model's own upward faces, thick in the middle and thin at the edge. Today only the signpost has one. Each fades in on its own, so snow can gather piece by piece.", [x[0] for x in g], [y for x in g for y in x], ((label, dict(az=-20, el=16)),), group="X", size=(900, 520), fresh=n == 0, tb=272, ta=caps)
                for o, loc in old:
                    o.location = loc
                bpy.context.view_layer.update()
        elif i == "X4":
            o = pr.stand(pr.tools(), "tools", ao=0.5)
            rv.pair(i, "Tools by the anvil", "New. A quenching bucket, a hammer, tongs and a horseshoe left where they were last used.", [], [o], (("", dict(az=-30, el=20)),), group="X", tb=0)
        elif i == "X5":
            o = pr.stand(pr.seat_log(mushrooms=True), "log_mushrooms", ao=0.5)
            now = [x for x in rv.shipped("seat_log__a") if x.type == "MESH"]
            rv.pair(i, "Mushrooms on the log", "New. Shelf mushrooms up one side of the seat log.", now, [o], (("", dict(az=-30, el=16)),), group="X")


if __name__ == "__main__" or os.environ.get("GG_RUN") == "nature":
    os.environ["GG_RUN"] = ""
    ids = os.environ.get("GG_IDS", "").split() or list(PLANTS) + ["I1", "I2", "I3", "X4", "X5", "X10"]
    with rv.studio():
        run(ids)
    rv.look_sheet(ids, os.path.join(rv.WORK, os.environ.get("GG_SHEET", "nature") + ".jpg"), cell=int(os.environ.get("GG_CELL", "260")), cols=3, stories=False, max_views=3)
