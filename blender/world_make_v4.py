"""The world's pieces as they go on the page: the proposed props and plants (props_v2, nature_v2) with the faults of the
review mended, written to the kit under today's names.

    node live.mjs run world_make_v4.py GG_RUN=world GG_IDS="N1 C6"        those (all without GG_IDS), and their manifest entries
                                                                        GG_KIT=<folder>: into a folder of candidates instead (it needs a manifest.json)
"""
import importlib
import json
import math
import os
import random
import sys

import numpy as np
from mathutils import Matrix, Vector, noise

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
RUN = os.environ.get("GG_RUN", "")
os.environ["GG_RUN"] = ""
import kit_v2 as k2  # noqa: E402

importlib.reload(k2)
BASE = dict(k2.PAINTS)
import nature_v2 as na  # noqa: E402
import props_v2 as pr  # noqa: E402

importlib.reload(na)
NATURE = dict(k2.PAINTS)
import world_kit_v4 as wk  # noqa: E402

importlib.reload(wk)
V, T, TAU, mix, Build, along, curve = Vector, k2.T, math.tau, k2.mixp, k2.Build, k2.along, k2.curve
pr.Build, pr.mixp, pr.T, pr.along, pr.curve, na.pr = Build, mix, T, along, curve, pr


def paints(which):
    k2.PAINTS.clear()
    k2.PAINTS.update(which)


sm = na.sm
lin = lambda p: np.array(k2.paint_of(p)[0])                                                       # noqa: E731

# what burns, for the page: (paint of kit_v2, material in the file)
FIRE = dict(fire_w=wk.glow_mat("flame_inner", (1, 0.68, 0.16), 2.1), fire_y=wk.glow_mat("flame_inner", (1, 0.68, 0.16), 2.1),
            fire_o=wk.glow_mat("flame_mid", (1, 0.40, 0.045), 1.7), fire_r=wk.glow_mat("flame_outer", (1, 0.17, 0.02), 1.35), ember_hot=wk.glow_mat("flame_outer", (1, 0.17, 0.02), 1.35))
PANE = dict(lamp=wk.glow_mat("pane", (1, 0.62, 0.22), 1.21, (0.107, 0.080, 0.051, 1)))
TAPER = dict(lamp_hot=wk.glow_mat("taper_flame", (1, 0.72, 0.34), 2.1), fire_y=wk.glow_mat("taper_flame", (1, 0.55, 0.14), 1.7), fire_o=wk.glow_mat("taper_flame", (1, 0.36, 0.05), 1.4))
SPOT = dict(doubleSided=True, name="spot", painted=True, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.85))
k2.GLOW["spot"] = ("#f6ecd6", 1.0)


# ---------------------------------------------------------------- H1 rope
def rope():
    """The laid rope along today's three lines, every shape the same points and faces. Its thickness stays what his hands were keyed to (3 cm)."""
    import world_assets as wa
    was = wa.ROPE_POINTS
    wa.ROPE_POINTS = 104
    try:
        paths = {k: [p.copy() for p in v] for k, v in wa.rope_paths().items()}
    finally:
        wa.ROPE_POINTS = was

    def along_(pts):
        b = Build("rope", 1)
        b.tube(pts, 0.0315, 6, paint=lambda i, k: "rope_l" if k % 2 else "rope", twist=TAU / 6 * 0.55, shape=lambda k: 1.07 if k % 2 else 0.86, caps=("rope_d", "rope_d"))
        pr.frayed(b, pts[0], pts[0] - pts[1], r=0.030, long=0.13, n=6)
        return b
    B = {k: along_(v) for k, v in paths.items()}
    m = wk.bake(B["tied"], ao=0.30, edge=0.35, reach=0.10)          # shaded where it is made fast, which is where it is longest seen
    P = {k: np.array([[tuple(p) for p in b.v]])[0][m["idx"]] for k, b in B.items()}
    m["P"] = P["hang"]
    return wk.write("rope__a", m, "rope", shapes=dict(haul=P["haul"], tied=P["tied"])), dict(points=104, sides=6), m


# ---------------------------------------------------------------- H2 campfire
def campfire():
    b = Build("campfire", 4)
    r = b.r
    tones = [("stone", "stone_l", "stone_d"), ("stone_w", "stone_l", "stone_d"), ("rock", "rock_l", "rock_d")]
    b.lathe([(0.0, 0.055), (0.17, 0.05), (0.36, 0.030), (0.56, -0.005)], 13, ["soot", "char", "char"], wob=0.08, close=(False, False))
    for k in range(10):
        a = k / 10 * TAU + r.uniform(-0.09, 0.09)
        rad, s = 0.60 + r.uniform(-0.02, 0.03), V((r.uniform(0.165, 0.215), r.uniform(0.145, 0.185), r.uniform(0.165, 0.235)))
        b.stone((0, 0, 0), s, *tones[r.randrange(3)], n=17, floor=-0.03, M=T(math.cos(a) * rad, math.sin(a) * rad, s.z * 0.55, rz=math.degrees(a) + r.uniform(-20, 20)))
    for k in range(6):                                           # logs leaning together, charred and glowing where they meet
        a = k / 6 * TAU + 0.35 + r.uniform(-0.12, 0.12)
        foot, top = V((math.cos(a) * 0.36, math.sin(a) * 0.36, 0.045)), V((-math.cos(a) * 0.045, -math.sin(a) * 0.045, 0.50 + r.uniform(-0.05, 0.10)))
        pts = [foot.lerp(top, t) + V((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.012 for t in (0, 0.45, 0.75, 1.0)]
        rr = r.uniform(0.050, 0.062)
        b.tube(pts, [rr, rr * 1.03, rr * 0.9, rr * 0.62], 6, [mix("bark", "wood_red", 0.4), "bark", "char"], caps=("end", "char"), shape=lambda q: 1.08 if q % 2 else 0.94)
    for a, z in ((0.5, 0.075), (2.4, 0.12)):
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * -0.33 + V((0, 0, z)), V((0, 0, z + 0.01)), d * 0.32 + V((0, 0, z))], [0.052, 0.056, 0.048], 6, ["bark", "char"], caps=("end", "end_d"))
    for k in range(9):
        a, rad = r.uniform(0, TAU), r.uniform(0.10, 0.29)
        b.stone((math.cos(a) * rad, math.sin(a) * rad, 0.065), r.uniform(0.024, 0.040), *(("ember_hot",) * 3 if k % 3 else ("char", "soot", "char")), n=6)
    roots = dict(core=(0.0, -0.09, 0.115), tongue_0=(0.0, 0.0, 0.10), tongue_1=(0.12, 0.03, 0.10), tongue_2=(-0.11, 0.06, 0.10), tongue_3=(0.01, -0.13, 0.10), tongue_4=(-0.10, -0.08, 0.10))
    f = Build("flames", 5)
    for n, h, w, lean, turn, sides, bands in (
            ("tongue_0", 0.98, 0.165, (0.06, -0.02), 0.3, 6, ("fire_y", "fire_y", "fire_o", "fire_o", "fire_r")),
            ("tongue_1", 0.72, 0.120, (0.06, 0.01), 0.2, 5, ("fire_y", "fire_o", "fire_o", "fire_r")),
            ("tongue_2", 0.80, 0.115, (-0.05, 0.03), 2.5, 5, ("fire_y", "fire_o", "fire_o", "fire_r")),
            ("tongue_3", 0.52, 0.100, (0.02, -0.03), 3.6, 5, ("fire_y", "fire_y", "fire_o", "fire_r")),
            ("tongue_4", 0.60, 0.100, (-0.05, -0.03), 4.6, 5, ("fire_y", "fire_o", "fire_o", "fire_r"))):
        f.at(bone=n)
        pr.flame(f, roots[n], h, w, lean, turn, sides, bands)
        f.__exit__()
    f.at(bone="core")
    pr.flame(f, (0.01, -0.17, 0.11), 0.42, 0.085, (0.0, 0.03), 1.0, 5, ("fire_w", "fire_w", "fire_y"), n=5)
    f.__exit__()

    def soot(m):                                                 # the ring stands in its own fire's light: blackened toward it, or the light bleaches it
        for i in range(len(m["P"])):
            c = m["P"][i].mean(0)
            d = math.hypot(c[0], c[1])
            if d > 0.42 and not m["glow"][i]:
                inward = max(0.0, -(m["N"][i, 0] * c[0] + m["N"][i, 1] * c[1]) / d)
                m["C"][i, :, :3] *= 0.80 - 0.52 * sm(inward / 0.7)
    m = wk.join(wk.bake(b, ao=0.55, reach=0.18, rise=0.10, post=soot), wk.bake(f))
    nodes = {n: (None, p) for n, p in roots.items()}
    nodes["light"] = (None, (0, 0, 0.6818))
    return wk.write("campfire__a", m, nodes=nodes, glows=FIRE, lights=[("fire_lamp", "light")]), dict(parts=[dict(name=n, pivot=[round(x, 4) for x in p], parent=None) for n, (_, p) in nodes.items()], clips=[]), m


# ---------------------------------------------------------------- H3 lantern post
def lantern_post():
    import world_assets as wa
    b = Build("lantern_post", 6)
    keep = pr.PEGS
    pr.PEGS = []
    try:
        proto = pr.lantern_post(lit=True, lamp=False)            # the post as proposed, less its pegs
    finally:
        pr.PEGS = keep
    b = proto
    for peg in wa.lantern_pegs():                                # and those exactly where his hands and feet are keyed to
        f, e, d = V(peg["foot"]), V(peg["end"]), (V(peg["end"]) - V(peg["foot"])).normalized()
        b.tube([f + d * 0.05, f.lerp(e, 0.6), e], [0.046, 0.042, 0.037], 6, "wood_l", caps=("wood_d", "end"))
        b.tube([f + d * 0.100, f + d * 0.128], 0.053, 6, "rope")
    b.at(bone="lantern")
    x0, y0 = 0.7818, 0.0
    with b.at(T(x0, y0, 0)):
        b.lathe([(0.200, 1.800), (0.205, 1.822), (0.170, 1.850)], 4, "iron", phase=0.5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((0.030, 0.030, 0.30), T(sx * 0.108, sy * 0.108, 1.985), "iron", ch=0.007)
                b.lathe([(0.0, 1.752), (0.022, 1.775), (0.014, 1.80)], 5, "iron_l", T(sx * 0.112, sy * 0.112, 0))
        for k in range(4):                                       # each side: its glass, the cross of the panes, the frame
            with b.at(T(0, 0, 1.985, rz=k * 90) @ T(0, -0.112, 0)):
                b.raw([V((-0.094, 0.004, -0.136)), V((0.094, 0.004, -0.136)), V((0.094, 0.004, 0.136)), V((-0.094, 0.004, 0.136))], [[0, 1, 2, 3]], "lamp")
                for z in (0.134, -0.134):
                    b.box((0.196, 0.022, 0.018), T(0, 0, z), "iron", ch=0)
                b.box((0.012, 0.014, 0.262), T(0, -0.002, 0), "iron_l", ch=0)
                b.box((0.180, 0.014, 0.012), T(0, -0.002, 0.035), "iron_l", ch=0)
        b.lathe([(0.215, 2.122), (0.232, 2.138), (0.205, 2.160), (0.110, 2.240), (0.060, 2.264)], 4, ["iron_d", "iron_l", "iron", "iron"], phase=0.5)
        b.lathe([(0.050, 2.26), (0.050, 2.29), (0.068, 2.295), (0.030, 2.325)], 6, ["iron_d", "iron", "iron_l"])
        b.tube([V((0, math.cos(t) * 0.036, 2.355 + math.sin(t) * 0.036)) for t in [k / 6 * TAU for k in range(7)]], 0.010, 4, "iron_l")
        for k in range(2):
            b.tube([V((math.cos(t) * 0.018 * (k % 2 == 0), math.cos(t) * 0.018 * (k % 2), 2.405 + 0.040 * k + math.sin(t) * 0.028)) for t in [q / 6 * TAU for q in range(7)]], 0.007, 3, "iron_l")
    b.__exit__()
    m = wk.bake(b, reach=0.30, ao=0.5)
    pivot = (0.7818, 0, 2.4773)
    return wk.write("lantern_post__a", m, nodes=dict(lantern=(None, pivot)), glows=PANE, lights=[("lantern_lamp", "lantern")]), dict(parts=[dict(name="lantern", pivot=list(pivot), parent=None)], clips=[]), m


# ---------------------------------------------------------------- H4 sack
def sack_build(empty):
    """Lying on its side, neck toward -Y, inside the box of today's: as it lies when full, or slumped. Same points either way."""
    b = Build("sack", 3)
    n = 14
    full = ((0.425, 0.10, 0.270), (0.395, 0.30, 0.272), (0.265, 0.455, 0.275), (0.06, 0.485, 0.278), (-0.14, 0.430, 0.283), (-0.27, 0.300, 0.300), (-0.365, 0.165, 0.325), (-0.430, 0.108, 0.330))
    slack = ((0.345, 0.06, 0.095), (0.320, 0.18, 0.100), (0.215, 0.275, 0.108), (0.06, 0.290, 0.112), (-0.10, 0.262, 0.112), (-0.20, 0.190, 0.115), (-0.280, 0.108, 0.120), (-0.338, 0.066, 0.122))
    prof = slack if empty else full
    rs = []
    for i, (y, rad, z) in enumerate(prof):
        x = -0.055 * max(0, (i - 3) / 4) * (0.6 if empty else 1)
        q = []
        for k in range(n):
            a = k / n * TAU
            fold = 1 + (0.030 + 0.085 * max(0, (i - 3) / 4)) * (1 if k % 2 else -1) * (i > 1)
            lump = (1 + 0.06 * math.sin(a * 3 + i * 1.3) + 0.045 * math.sin(a * 2 - i)) * fold
            zz = rad * (0.60 if i < 6 else 0.92) * lump * math.sin(a)
            if empty:
                zz = zz * 0.60 + 0.012 * math.sin(k * 2.1 + i)
            q.append(V((x + math.cos(a) * rad * lump, y, max(-0.006 + 0.010 * (k % 2), z + zz))))
        rs.append(q)
    neck = rs[-1]
    c = sum(neck, V()) / n
    rs[0] = [sum(rs[0], V()) / n + V((0, 0.008, 0))]

    def tone(i, k):
        if i >= 5:
            return "sackcloth_d" if k % 2 else "sackcloth"
        return ("sackcloth", "sackcloth_l", mix("sackcloth", "sackcloth_d", 0.35))[(i * 5 + k * 3) % 3]
    b.rings(rs, tone, (False, False))
    # beyond the tie the cloth opens again into a round, softly pleated mouth, rolled at its lip and dark inside
    s = 0.62 if empty else 1.0
    mouth = lambda w, dy, pleat: [c + V((math.cos(k / n * TAU) * 0.135 * s * w * (1 + pleat * (1 if k % 2 else -1)), dy * s, math.sin(k / n * TAU) * 0.150 * s * w * (1 + pleat * (1 if k % 2 else -1)))) for k in range(n)]    # noqa: E731
    b.rings([neck, mouth(1.10, -0.055, 0.055), mouth(1.33, -0.100, 0.03), mouth(1.24, -0.108, 0.02), mouth(0.78, -0.02, 0.05)], ["sackcloth_d", "sackcloth", "sackcloth_l", "#4a3524"], (False, True), edge=[0, 0, 0.6, 0], caps=("#2a1e17", "#2a1e17"))
    for dy in (0.0, 0.030):                                      # a cord wound twice, a bow, two ends
        b.tube([c + V((math.cos(t) * 0.123 * s, (dy + 0.010 * math.sin(t)) * s, math.sin(t) * 0.118 * s)) for t in [k / 12 * TAU for k in range(13)]], 0.017 * s, 5, ["rope" if k % 2 else "rope_l" for k in range(12)], close=(False, False))
    kn = c + V((-0.02, -0.01, 0.130)) * s
    b.lathe([(0.0, -0.024 * s), (0.028 * s, 0.0), (0.0, 0.024 * s)], 6, "rope", Matrix.Translation(kn))
    for q in (-1, 1):
        lp = [kn + V(p) * s for p in ((0, 0, 0), (q * 0.06, -0.02, 0.05), (q * 0.11, -0.03, 0.02), (q * 0.06, -0.03, -0.012), (0, 0, 0))]
        b.tube(curve(lp, 7), 0.012 * s, 4, "rope")
        b.tube([kn, kn + V((q * 0.05, -0.05, 0.0)) * s, kn + V((q * 0.085, -0.075, -0.10)) * s], [0.012 * s, 0.012 * s, 0.007 * s], 4, "rope_l")

    def on(i, k, t, u, out):
        """A point of the cloth between rings i and i + 1, sides k and k + 1, held off it."""
        p = rs[i][k % n].lerp(rs[i][(k + 1) % n], u).lerp(rs[i + 1][k % n].lerp(rs[i + 1][(k + 1) % n], u), t)
        mid = V((0, p.y, prof[i][2]))
        return p + (p - mid).normalized() * out
    ks = (4, 5)                                                  # a sewn patch over two sides of the cloth, up toward the camera
    vs = [on(2, k, t, u, 0.008) for t in (0.12, 0.92) for k, u in ((ks[0], 0.15), (ks[0], 0.98), (ks[1], 0.85))]
    b.raw(vs, [[0, 1, 4, 3], [1, 2, 5, 4]], mix("red", "sackcloth", 0.45))
    for p, q in ((0, 1), (1, 2), (2, 5), (5, 4), (4, 3), (3, 0)):
        for t in (0.3, 0.75):
            w = vs[p].lerp(vs[q], t)
            out = (w - V((0, w.y, prof[2][2]))).normalized()
            d = (w - (vs[1] + vs[4]) / 2).normalized()
            b.tube([w - d * 0.020 + out * 0.003, w + out * 0.012, w + d * 0.020 + out * 0.002], 0.0055, 3, "thread", close=(False, False))
    return b


def sack():
    F_, E_ = sack_build(False), sack_build(True)
    m = wk.bake(F_, ao=0.55)
    P = {k: np.array([tuple(p) for p in b.v])[m["idx"]] for k, b in (("full", F_), ("empty", E_))}
    m["P"] = P["empty"]
    ok = (np.linalg.norm(np.cross(P["empty"][:, 1] - P["empty"][:, 0], P["empty"][:, 2] - P["empty"][:, 0]), axis=1) > 1e-9)
    m = wk.only(m, ok)
    res = wk.write("sack__a", m, shapes=dict(full=P["full"][ok]))
    return res, {}, {**m, "P": P["full"][ok]}


# ---------------------------------------------------------------- H5 clouds
def cloud(kind):
    b = Build("cloud_" + kind, 12 if kind == "a" else 21)
    r = b.r
    puffs = {"a": ((-0.60, 0.02, 0.20, 0.24), (-0.30, -0.10, 0.27, 0.28), (0.02, 0.02, 0.35, 0.31), (0.33, -0.06, 0.28, 0.28), (0.62, 0.04, 0.21, 0.23), (-0.12, 0.20, 0.27, 0.25), (0.22, 0.19, 0.24, 0.24), (0.05, -0.27, 0.17, 0.19), (0.76, -0.05, 0.13, 0.13), (-0.74, -0.06, 0.13, 0.13)),
             "b": ((-0.46, 0.0, 0.17, 0.20), (-0.18, -0.04, 0.24, 0.25), (0.14, 0.02, 0.27, 0.26), (0.45, -0.02, 0.18, 0.20), (0.02, -0.20, 0.15, 0.15), (0.64, 0.03, 0.12, 0.11), (-0.60, 0.05, 0.12, 0.10)),
             "storm": ((-0.62, 0.02, 0.24, 0.27), (-0.33, -0.10, 0.36, 0.31), (0.02, 0.02, 0.45, 0.36), (0.35, -0.06, 0.38, 0.31), (0.66, 0.04, 0.25, 0.26), (-0.12, 0.22, 0.36, 0.30), (0.24, 0.21, 0.32, 0.28), (0.05, -0.30, 0.24, 0.25), (0.40, -0.28, 0.20, 0.20), (-0.32, -0.30, 0.21, 0.21), (0.80, -0.04, 0.18, 0.16), (-0.79, -0.05, 0.18, 0.16))}[kind]
    top, mid, low = (("#ffffff", 0.0), ("#fbf3ea", 0.0), ("#d9d2e2", 0.0)) if kind != "storm" else (("#98a0b8", 0.0), ("#6f7693", 0.0), ("#434866", 0.0))
    for x, y, z, rad in puffs:
        q = 18 if rad > 0.2 else 12
        pts = []
        for i in range(q):
            w = 1 - 2 * (i + 0.5) / q
            a = i * 2.39996 + r.uniform(-0.2, 0.2)
            s = math.sqrt(1 - w * w)
            p = V((x, y, z)) + V((math.cos(a) * s, math.sin(a) * s, w * 0.88)) * rad * r.uniform(0.96, 1.06)
            p.z = max(p.z, 0.02 + 0.02 * math.sin(x * 9))
            pts.append(p)
        b.hull(pts, mid, None, lambda n, c: top if n.z > 0.45 else mid if n.z > -0.12 else low, flat=0.05)
    m = wk.bake(b, ao=0.24, edge=0.10, rise=0.03, jitter=0.02, cool=(0.80, 0.80, 1.0))
    return wk.write("cloud__" + kind, m), dict(parts=[], clips=[]), m


# ---------------------------------------------------------------- H6 taper
def taper():
    b = Build("taper", 2)
    b.tube([(0, 0, -0.10), (0.002, 0, 0.0), (-0.002, 0.001, 0.12), (0, 0, 0.255)], [0.016, 0.0155, 0.0148, 0.0155], 7, ["wood_d", "wood", "wood_l"], caps=("end", "wood_d"))
    b.tube([V((math.cos(a) * 0.0150, math.sin(a) * 0.0150, 0.058 + 0.0085 * a / TAU)) for a in [k / 8 * TAU for k in range(33)]], 0.0050, 4, ["rope" if k % 2 else "rope_l" for k in range(32)])       # a cord above his hand: the grip keeps today's thickness
    b.tube([(0, 0, 0.232), (0, 0, 0.246)], 0.0205, 8, "brass")
    b.lathe([(0.018, 0.240), (0.028, 0.252), (0.0265, 0.290), (0.022, 0.318), (0.010, 0.326)], 8, ["wax_d", "wax", "wax", "wax"], wob=0.05)
    for a, l in ((-1.2, 0.052), (3.0, 0.035)):
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * 0.022 + V((0, 0, 0.312)), d * 0.027 + V((0, 0, 0.27)), d * 0.0235 + V((0, 0, 0.262 - l * 0.6)), d * 0.022 + V((0, 0, 0.250 - l))], [0.005, 0.006, 0.0055, 0.008], 5, "wax")
    b.tube([(0, 0, 0.32), (0.003, 0, 0.342)], [0.004, 0.003], 4, "ink")
    f = Build("taper_flame", 2)
    f.at(bone="flame")
    pr.flame(f, (0.002, 0, 0.332), 0.125, 0.030, (0.008, 0), 0.4, 6, ("lamp_hot", "fire_y", "fire_o"), 6)
    f.__exit__()
    m = wk.join(wk.bake(b, ao=0.45), wk.bake(f))
    return wk.write("taper__a", m, nodes=dict(flame=(None, (0, 0, 0.335))), glows=TAPER, lights=[("taper_lamp", "flame")]), {}, m


# ---------------------------------------------------------------- H7 the die
def d20():
    """Today's die to the point, so its throw still lands: each face its own depth of red, the bevels lighter, the numerals a warmer gold."""
    name = "d20__c"
    j, blob = wk.gw.read(os.path.join(wk.OLD, name + ".glb"))
    blob = bytearray(blob[:j["buffers"][0]["byteLength"]])
    body = next(me for me in j["meshes"] if j["materials"][me["primitives"][0]["material"]]["name"] == "d20c_body")["primitives"][0]
    P = wk.ex.values(j, bytes(blob), body["attributes"]["POSITION"]).astype(float)
    N = wk.ex.values(j, bytes(blob), body["attributes"]["NORMAL"]).astype(float)
    I = wk.ex.values(j, bytes(blob), body["indices"]).ravel().reshape(-1, 3)
    area = np.linalg.norm(np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), axis=1)
    key = [tuple(x) for x in np.round(wk.flat(P[I]), 2)]
    total = {}
    for k, a in zip(key, area):
        total[k] = total.get(k, 0) + a
    big = set(sorted(total, key=lambda k: -total[k])[:20])
    col = np.full((len(P), 4), 65535, np.uint16)
    for t, k in zip(I, key):
        tone = 0.60 + 0.16 * (0.5 + 0.5 * math.sin(k[0] * 7 + k[1] * 5 + k[2] * 3)) if k in big else 1.0
        for v in t:                                              # a point shared by a face and its bevel keeps the face's
            if k in big or col[v, 0] == 65535:
                col[v, :3] = round(tone * 65535)
    while len(blob) % 4:
        blob.append(0)
    j["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=col.nbytes, target=34962))
    j["accessors"].append(dict(bufferView=len(j["bufferViews"]) - 1, componentType=5123, normalized=True, count=len(P), type="VEC4"))
    body["attributes"]["COLOR_0"] = len(j["accessors"]) - 1
    blob += col.tobytes()
    for m in j["materials"]:
        m["pbrMetallicRoughness"]["baseColorFactor"] = [0.44, 0.026, 0.022, 1] if m["name"] == "d20c_body" else [0.95, 0.74, 0.36, 1]
    o = wk.gw.Out()
    j["asset"]["generator"] = "world_make_v4.py"
    o.j, o.b = j, blob
    path = os.path.join(wk.KIT, name + ".glb")
    o.save(path + ".new")
    os.replace(path + ".new", path)
    print("H7", name, "faces", len(big), "points", len(P), round(os.path.getsize(path) / 1024), "KB")
    return []


# ---------------------------------------------------------------- the camp
def anvil():
    a, x = pr.anvil(), pr.axe()
    m = wk.join(wk.bake(a, ao=0.5), wk.bake(x, ao=0.5))
    return wk.write("anvil__a", m), {}, m


def banner():
    src = pr.banner()
    # what hangs goes to the cloth: everything in front of the pole and under the bar but the bar's own parts
    pivot = (0, -0.0636, 2.2)
    cloth = set()
    for i, f in enumerate(src.f):
        c = sum((src.v[k] for k in f), V()) / len(f)
        if c.y < -0.066 and c.z < 2.21 and 0.6 < c.z:
            cloth.add(src.part[i])
    src.b = ["cloth" if p in cloth else "" for p in src.part]
    m = wk.bake(src, ao=0.5)
    return wk.write("banner__a", m, nodes=dict(cloth=(None, pivot))), dict(parts=[dict(name="cloth", pivot=list(pivot), parent=None)], clips=[]), m


def barrel():
    b = Build("barrel", 10)
    r = b.r
    n = 12
    R = lambda z: 0.250 + 0.076 * math.sin(math.pi * (0.10 + 0.80 * z / 0.70))                     # noqa: E731
    zs = (0.0, 0.16, 0.35, 0.54, 0.70)
    for k in range(n):
        a0, a1 = (k + 0.035) / n * TAU, (k + 0.965) / n * TAU
        tone = mix("wood", r.choice(("wood_l", "wood_red", "wood_red")), r.uniform(0.10, 0.50))
        lift = r.uniform(-0.006, 0.010)
        am = (a0 + a1) / 2
        rows = [[V((math.cos(a) * R(z) * q, math.sin(a) * R(z) * q, z + (lift if z > 0.6 else 0))) for a, q in ((a0, 1.0), (am, 1.02), (a1, 1.0))] for z in zs]
        vs = [p for row in rows for p in row]
        fs = [[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(len(zs) - 1) for j in range(2)]
        top = len(vs)
        i_ = R(0.70) - 0.036
        vs += [V((math.cos(a1) * i_, math.sin(a1) * i_, 0.70 + lift)), V((math.cos(a0) * i_, math.sin(a0) * i_, 0.70 + lift)), V((math.cos(a1) * i_, math.sin(a1) * i_, 0.655)), V((math.cos(a0) * i_, math.sin(a0) * i_, 0.655))]
        e = (len(zs) - 1) * 3
        b.raw(vs, fs + [[e, e + 1, e + 2, top, top + 1], [top + 1, top, top + 2, top + 3]], [tone] * len(fs) + ["end", "end_d"], [0.0] * len(fs) + [0.5, 0.0])
    b.lathe([(R(0.02) - 0.012, 0.004), (R(0.35) - 0.014, 0.35), (R(0.68) - 0.014, 0.66)], n, "ink", close=(False, False))
    b.lathe([(R(0.65) - 0.030, 0.658), (0.0, 0.660)], n, "wood_d", close=(False, False))
    for k, x in enumerate((-0.155, -0.052, 0.052, 0.155)):
        w = math.sqrt(max(0.01, 0.232 ** 2 - x * x)) * 2
        b.box((0.096, w * 0.96, 0.018), T(x, 0, 0.672), mix("wood", "wood_l", 0.2 + 0.15 * (k % 2)), ch=0)
    b.lathe([(0.030, 0.68), (0.026, 0.712)], 6, "end", T(0.06, -0.10, 0))
    for z0, z1 in ((0.050, 0.112), (0.205, 0.262), (0.450, 0.507), (0.600, 0.662)):
        b.lathe([(R(z0) + 0.006, z0), (R(z0) + 0.017, z0 + 0.007), (R(z1) + 0.017, z1 - 0.007), (R(z1) + 0.006, z1)], n, ["iron_l", "iron", "iron_l"], phase=0.5)
        q = R((z0 + z1) / 2) + 0.012
        pr.nail(b, (math.cos(-1.2) * q, math.sin(-1.2) * q, (z0 + z1) / 2), (math.cos(-1.2), math.sin(-1.2), 0), 0.013)
    b.lathe([(0.022, 0), (0.020, 0.05), (0.030, 0.055), (0.024, 0.08)], 6, "brass", along((0.0, -0.30, 0.15), (0, -0.40, 0.145)))
    b.box((0.016, 0.022, 0.060), T(0, -0.362, 0.182), "brass_d", ch=0.004)
    m = wk.bake(b, ao=0.5)
    return wk.write("barrel__a", m), {}, m


def bench():
    m = wk.bake(pr.bench(), ao=0.5)
    return wk.write("bench__a", m), {}, m


HINGE = (0.0, 0.330, 0.285)


def chest():
    b = Build("chest", 12)
    r = b.r
    b.at(bone="body")
    for k in range(3):
        z = 0.050 + k * 0.086
        tone = lambda: mix("wood_red", r.choice(("wood_l", "wood_d")), r.uniform(0.0, 0.25))      # noqa: E731
        for y in (-0.315, 0.315):
            b.box((0.80, 0.036, 0.082), T(0, y, z), tone(), ch=0.007 if y < 0 else 0)
        for x in (-0.39, 0.39):
            b.box((0.036, 0.62, 0.082), T(x, 0, z), tone(), ch=0)
    b.box((0.76, 0.60, 0.20), T(0, 0, 0.115), "ink", ch=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((0.080, 0.080, 0.285), T(sx * 0.392, sy * 0.318, 0.143), "iron", ch=0.012)
            b.box((0.100, 0.100, 0.030), T(sx * 0.392, sy * 0.318, 0.015), "iron_d", ch=0)
    for x in (-0.24, 0.24):
        b.box((0.070, 0.022, 0.245), T(x, -0.340, 0.135), "iron", ch=0.006)
        for z in (0.05, 0.20):
            pr.nail(b, (x, -0.351, z), r=0.018, paint="steel")
    for s in (-1, 1):
        b.tube([V((s * (0.425 + 0.012 * math.sin(t)), math.cos(t) * 0.062, 0.165 - abs(math.sin(t)) * 0.055)) for t in [k / 5 * math.pi for k in range(6)]], 0.011, 4, "iron_l")
    b.__exit__()
    b.at(bone="lid")
    q = 7
    rim = [(math.cos(math.pi * k / q) * 0.345, 0.290 + math.sin(math.pi * k / q) * 0.255) for k in range(q + 1)]
    for k in range(q):
        (y0, z0), (y1, z1) = rim[k], rim[k + 1]
        b.box((0.80, math.hypot(y1 - y0, z1 - z0) * 0.985, 0.034), T(0, (y0 + y1) / 2, (z0 + z1) / 2, rx=math.degrees(math.atan2(z1 - z0, y1 - y0))), mix("wood_red", r.choice(("wood_l", "wood_d")), r.uniform(0.05, 0.35)), ch=0.007)
    for x in (-0.385, 0.385):
        b.prism([(p[0] * 0.96, p[1]) for p in rim], 0.034, T(x, 0, 0, rz=90), "wood_d")
    b.box((0.76, 0.62, 0.02), T(0, 0, 0.300), "ink", ch=0)
    for x, w in ((-0.24, 0.070), (0.24, 0.070), (-0.405, 0.050), (0.405, 0.050)):                  # iron bands over it, each one strip
        rows = []
        for y, z in rim:
            o, i = V((x, y * 1.105, 0.290 + (z - 0.290) * 1.130)), V((x, y * 1.045, 0.290 + (z - 0.290) * 1.055))
            h = V((w / 2, 0, 0))
            rows.append([o - h, o + h, i + h, i - h])
        b.rings(rows, lambda i, k: ("iron", "iron_l", "iron_d", "iron_l")[k], caps=("iron_d", "iron_d"), edge=0.1)
        if w > 0.06:
            for k in (1, 3, 5):
                a = math.pi * (k + 0.5) / q
                pr.nail(b, (x, math.cos(a) * 0.372, 0.290 + math.sin(a) * 0.280), (0, math.cos(a), math.sin(a)), 0.018, "steel")
    b.box((0.84, 0.030, 0.050), T(0, -0.352, 0.300), "iron", ch=0.008)
    b.prism([(-0.075, 0.075), (0.075, 0.075), (0.082, -0.02), (0.0, -0.095), (-0.082, -0.02)], 0.034, T(0, -0.372, 0.262), "brass", ch=0.010)
    b.lathe([(0.018, 0), (0.018, 0.006)], 6, "ink", along((0, -0.389, 0.272), (0, -1, 0.272)))
    b.box((0.013, 0.006, 0.040), T(0, -0.391, 0.246), "ink", ch=0)
    b.__exit__()
    m = wk.bake(b, ao=0.5)
    nodes = dict(body=(None, (0, 0, 0)), lid=("body", HINGE))
    return wk.write("chest__a", m, nodes=nodes), dict(parts=[dict(name="body", pivot=[0, 0, 0], parent=None), dict(name="lid", pivot=list(HINGE), parent="body")], clips=[]), m


def crate():
    """Today's crate, better made: a pale iron frame, dark red boards set back in it, open at the top."""
    b = Build("crate", 13)
    r = b.r
    s, h, w = 0.325, 0.580, 0.072
    for x in (-1, 1):
        for y in (-1, 1):
            b.box((w, w, h), T(x * s, y * s, h / 2), "steel_d", ch=0.012, wob=0.002)
    for f in range(4):
        with b.at(T(rz=90 * f)):
            for z in (w / 2 + 0.002, h - w / 2 - 0.002):
                b.box((2 * s - w, w * 0.92, w), T(0, -s, z), mix("steel_d", "iron_l", 0.4), ch=0.011)
            for k in range(3):                                   # boards, each its own tone
                b.box((2 * s - w + 0.01, 0.024, 0.146), T(0, -s + 0.012, 0.145 + k * 0.149, ry=r.uniform(-0.7, 0.7)), mix("wood_red", r.choice(("wood_l", "wood_d")), r.uniform(0.05, 0.35)), ch=0)
            for x in (-s, s):
                pr.nail(b, (x, -s - w / 2, h - 0.040), r=0.015, paint="steel")
    b.box((2 * s - 0.02, 2 * s - 0.02, 0.03), T(0, 0, 0.05), "wood_d", ch=0)
    m = wk.bake(b, ao=0.62, reach=0.30)
    return wk.write("crate__a", m), {}, m


def seat_log():
    m = wk.bake(pr.seat_log(mushrooms=True), ao=0.5)
    return wk.write("seat_log__a", m), {}, m


def signpost():
    src = pr.signpost()
    piv = {"board_0": (0.0015, -0.108, 2.0227), "board_1": (-0.0288, 0.108, 1.6591), "board_2": (-0.0597, -0.0989, 1.2955)}
    # a board and its bolts turn together: the parts in the order they are built, five a board after the post and its cap
    first = 2
    size = 6                                                     # the plank, three lines of grain, two bolts
    src.b = [f"board_{(p - first) // size}" if first <= p < first + 3 * size else "" for p in src.part]
    m = wk.bake(src, ao=0.5)
    for n, p in piv.items():
        z = m["P"][[x == n for x in m["node"]]][..., 2]
        assert abs((z.min() + z.max()) / 2 - p[2]) < 0.09, (n, z.min(), z.max())
    return wk.write("signpost__a", m, nodes={n: (None, p) for n, p in piv.items()}), dict(clips=[]), m


def camp_table():
    m = wk.bake(pr.camp_table(), ao=0.5)
    return wk.write("table__a", m), {}, m


def mushroom():
    b = Build("mushroom", 17)
    red = ("#d2331f", "#ea5230", "#9d2318")

    def one(M, tall, wide, lean, sides, dots):
        with b.at(M):
            b.tube([(0, 0, -0.01), (lean * 0.3, 0, tall * 0.35), (lean, 0, tall * 0.80)], [wide * 0.36, wide * 0.27, wide * 0.23], 5, ["linen_l", "petal"], close=(False, False))
            with b.at(T(lean, 0, tall * 0.60, ry=lean * 200)):
                z = tall * 0.13
                prof = [(0.0, z + wide * 0.10), (wide * 0.98, z), (wide * 0.90, z + wide * 0.40), (wide * 0.52, z + wide * 0.72), (0.0, z + wide * 0.86)]
                b.lathe(prof, sides, lambda i, k: ("petal_s" if k % 2 else "linen", red[0] if k % 2 else red[2], red[0] if k % 2 else red[1], red[1])[i], wob=0.02, close=(False, False))
                for k in range(dots):
                    a, q = k * 2.4 + 0.4, (0.30, 0.66, 0.86)[k % 3]
                    p = V((math.cos(a) * wide * q, math.sin(a) * wide * q, z + wide * (0.86 - 0.62 * q ** 2.2)))
                    s = wide * (0.15 if k % 2 else 0.115)
                    b.lathe([(s, -s * 0.25), (s * 0.55, s * 0.42)], 4, "spot", along(p, p + V((math.cos(a) * q, math.sin(a) * q, 0.9)).normalized()), close=(False, True))
    one(T(0, 0, 0), 0.20, 0.135, 0.0, 8, 6)
    one(T(0.155, -0.055, 0, ry=8), 0.125, 0.082, 0.010, 7, 4)
    one(T(-0.105, -0.075, 0, ry=-10), 0.075, 0.045, 0.0, 6, 2)
    m = wk.bake(b, ao=0.30)
    return wk.write("mushroom__a", m, glows=dict(spot=SPOT)), {}, m


def path_stones():
    m = wk.bake(pr.path_stones(), ao=0.45)
    return wk.write("path_stones__a", m), {}, m


def rubble():
    """A clod of the island's own brown earth, as today's, broken into a few more planes: paler on top, a stone or two in it."""
    b = Build("rubble", 19)
    r = b.r
    pts = []
    for i in range(18):
        w = 1 - 2 * (i + 0.5) / 18
        a = i * 2.39996 + r.uniform(-0.3, 0.3)
        q = math.sqrt(1 - w * w)
        pts.append(V((math.cos(a) * q * 0.40, math.sin(a) * q * 0.42, w * (0.38 if w < 0 else 0.35))) * r.uniform(0.86, 1.05))
    b.hull(pts, "earth", None, lambda n, c: "#a56a48" if n.z > 0.5 else "#8d5638" if n.z > -0.15 else "#5c3626", flat=0.16)
    for a, z, q in ((0.6, 0.06, 0.13), (3.4, -0.10, 0.11)):
        b.stone((math.cos(a) * 0.31, math.sin(a) * 0.33, z), q, "#8a6a5c", "#a98674", "#5c4640", n=9)
    m = wk.bake(b, ao=0.35, edge=0.35)
    return wk.write("rubble__a", m), dict(parts=[], clips=[]), m


# ---------------------------------------------------------------- the plants and the rocks
def hero_tree():
    """The proposed trunk and limbs under a crown as calm as today's: big bright planes, a few leaf points along each lump's lower edge."""
    whole = na.hero_tree()
    b = Build("tree", 21)
    b.v, b.f, b.p, b.e, b.b, b.part = whole.v, [], [], [], [], []
    cut = 13                                                     # the trunk, six roots, a knothole and five limbs; the crown is built after them
    for f, p, e, q in zip(whole.f, whole.p, whole.e, whole.part):
        if q < cut:
            b.f.append(f), b.p.append(p), b.e.append(e), b.b.append(""), b.part.append(q)
    used = sorted({k for f in b.f for k in f})
    to = {k: i for i, k in enumerate(used)}
    b.v, b.f, b.parts = [b.v[k] for k in used], [[to[k] for k in f] for f in b.f], cut
    ms = [((0.10, 0.05, 2.46), 0.78), ((-0.68, 0.02, 2.00), 0.68), ((0.80, -0.06, 2.04), 0.68), ((0.08, -0.62, 1.98), 0.62), ((0.08, 0.66, 2.08), 0.64), ((-0.46, 0.14, 2.52), 0.56)]
    for i, p in enumerate(b.v):                                  # and a trunk as stout as today's
        k = 1 + 0.22 * sm((1.5 - p.z) / 0.5)
        b.v[i] = V((p.x * k, p.y * k, p.z))
    r = random.Random(3)
    for k, (c, q) in enumerate(ms):
        c = V(c)
        pts = []
        for i in range(30):
            w = 1 - 2 * (i + 0.5) / 30
            a = i * 2.39996 + r.uniform(-0.25, 0.25) + k
            s = math.sqrt(1 - w * w)
            pts.append(c + V((math.cos(a) * s, math.sin(a) * s, w * 0.86)) * q * r.uniform(0.95, 1.06))
        b.hull(pts, "leaf", None, lambda n, m: mix("leaf", "leaf_l", min(1, 0.22 + 0.85 * n.z + r.uniform(-0.12, 0.12))) if n.z > 0.0 else mix("leaf", "leaf_d", min(1, 0.25 - 0.95 * n.z)), flat=0.10)
        others = [(V(c2), r2) for c2, r2 in ms if V(c2) != c]
        for j in range(7):                                       # leaf points, in the lump's own colours
            a = (j + r.uniform(-0.2, 0.2)) / 7 * TAU + k
            on = lambda a, z, f: c + V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z * 0.86)) * q * f      # noqa: E731
            z = r.uniform(-0.05, 0.22)
            tri = [on(a - 0.30, z, 1.0), on(a, z + 0.14, 1.03), on(a + 0.30, z, 1.0), on(a, z - 0.36, 1.07)]
            if any((tri[3] - c2).length < r2 for c2, r2 in others):
                continue
            b.raw(tri, [[0, 3, 1], [1, 3, 2], [3, 0, 2]], [mix("leaf", "leaf_l", 0.34), mix("leaf", "leaf_l", 0.16), "leaf_d"])
    m = wk.bake(b, ao=0.42, reach=0.40, rise=0.07, edge=0.24)
    return wk.write("hero_tree__lp", m), dict(parts=[], clips=[]), m


def pine():
    m = wk.bake(na.pine(), ao=0.48, reach=0.28, rise=0.10, edge=0.30)
    return wk.write("pine__lp", m), dict(parts=[], clips=[]), m


def bush():
    b = Build("bush", 23)
    r = random.Random(7)
    ms = [((0, 0.05, 0.27), 0.40), ((-0.38, 0.04, 0.19), 0.31), ((0.42, -0.02, 0.20), 0.31), ((0.12, -0.32, 0.14), 0.24), ((-0.12, 0.32, 0.19), 0.28)]
    for k, (c, q) in enumerate(ms):
        c = V(c)
        n = 22 if q > 0.29 else 16
        pts = []
        for i in range(n):
            w = 1 - 2 * (i + 0.5) / n
            a = i * 2.39996 + r.uniform(-0.25, 0.25) + k
            s = math.sqrt(1 - w * w)
            p = c + V((math.cos(a) * s, math.sin(a) * s, w * 0.92)) * q * r.uniform(0.95, 1.06)
            pts.append(V((p.x, p.y, max(p.z, -0.04))))
        b.hull(pts, "leaf", None, lambda n, m: mix("leaf", "leaf_l", min(1, 0.15 + 0.85 * n.z + r.uniform(-0.12, 0.12))) if n.z > 0 else mix("leaf", "leaf_d", 0.7), flat=0.08)
        others = [(V(c2), r2) for c2, r2 in ms if V(c2) != c]
        for j in range(5):
            a = j / 5 * TAU + k * 1.3
            on = lambda a, z, f: c + V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z * 0.92)) * q * f      # noqa: E731
            tri = [on(a - 0.36, 0.28, 1.0), on(a, 0.46, 1.03), on(a + 0.36, 0.28, 1.0), on(a, -0.12, 1.10)]
            if any((tri[3] - c2).length < r2 for c2, r2 in others):
                continue
            b.raw(tri, [[0, 3, 1], [1, 3, 2], [3, 0, 2]], [mix("leaf", "leaf_l", 0.6), mix("leaf", "leaf_l", 0.3), "leaf_d"])
    for k in range(5):
        c, q = ms[(k * 2) % 5]
        a = k * 1.9 - 1.6
        b.lathe([(0.0, -0.022), (0.024, 0.0), (0.0, 0.022)], 4, "berry", Matrix.Translation(V(c) + V((math.cos(a) * 0.8, math.sin(a) * 0.8, 0.52)).normalized() * q * 1.02))
    m = wk.bake(b, ao=0.45, reach=0.20, rise=0.10, edge=0.24)
    return wk.write("bush__lp", m), dict(parts=[], clips=[]), m


def grass():
    """Twelve blades of two folds in place of nine of three: wider at the foot, so that a tuft covers the ground today's covers."""
    b = Build("grass", 24)
    r = random.Random(5)
    for k in range(12):
        a = k * 2.4
        d = V((math.cos(a), math.sin(a), 0))
        big = k % 3 == 0
        b.blade(d * r.uniform(0.025, 0.115), d, r.uniform(0.20, 0.58), (0.42 if big else 0.31) * r.uniform(0.90, 1.05), 0.050 if big else 0.042, (mix("leaf_d", "leaf", 0.42), mix("leaf", "leaf_l", 0.30)) if k % 4 else (mix("leaf_d", "leaf", 0.55), mix("leaf", "leaf_l", 0.75)), seg=2, droop=1.5)
    m = wk.bake(b, ao=0.24, reach=0.08, rise=0.20, edge=0.0)
    return wk.write("grass__lp", m), dict(parts=[], clips=[]), m


def flowers():
    b = Build("flowers", 25)

    def head(p, n, R, petals, c0, c1, cup=0.25):
        n = V(n).normalized()
        s = n.orthogonal().normalized()
        t = n.cross(s)
        for k in range(petals):
            a = k / petals * TAU
            d, e = s * math.cos(a) + t * math.sin(a), s * -math.sin(a) + t * math.cos(a)
            b.raw([p + d * R * 0.16, p + d * R * 0.70 + e * R * 0.30 + n * R * cup * 0.6, p + d * R + n * R * cup, p + d * R * 0.70 - e * R * 0.30 + n * R * cup * 0.6], [[0, 3, 2, 1]], c0 if k % 2 else c1)
        b.lathe([(R * 0.30, 0.0), (0, R * 0.24)], 6, "eye", along(p - n * 0.002, p + n), close=(False, False))
    st = lambda p0, p1, w=0.011: b.tube([V(p0), (V(p0) + V(p1)) / 2 + V((0, 0, 0.02)), V(p1)], [w * 1.2, w, w * 0.8], 3, "stem", close=(False, False))      # noqa: E731
    st((0, 0, 0), (0.06, 0.0, 0.435))
    head(V((0.06, 0, 0.440)), (0.12, -0.45, 1), 0.122, 7, "petal", "petal_d")
    st((-0.06, 0.03, 0), (-0.235, 0.05, 0.320))
    head(V((-0.235, 0.05, 0.325)), (-0.5, -0.25, 1), 0.110, 7, "petal", "petal_d")
    st((0.08, -0.03, 0), (0.235, -0.05, 0.275))
    head(V((0.235, -0.05, 0.278)), (0.45, -0.5, 1), 0.100, 5, "poppy", "poppy_l", 0.55)
    st((0.02, 0.09, 0), (0.06, 0.20, 0.31))
    for z, q in ((0.20, 0.032), (0.25, 0.028), (0.30, 0.022)):
        b.lathe([(q, -0.026), (0.0, 0.026)], 4, "bell", T(0.02 + 0.13 * z, 0.09 + 0.36 * z, z + 0.005), close=(False, False))
    for k in range(5):
        a = k * 2.4 + 0.6
        b.blade(V((math.cos(a) * 0.03, math.sin(a) * 0.03, 0)), (math.cos(a), math.sin(a), 0), 0.75, 0.17, 0.034, ("leaf_d", mix("leaf", "leaf_l", 0.4)), seg=2)
    m = wk.bake(b, ao=0.30, reach=0.06, rise=0.15, edge=0.0)
    return wk.write("flowers__lp", m), dict(parts=[], clips=[]), m


def rock(which):
    """The proposed stones without their patches: the moss is a stain that comes up out of the rock's own top, thickest on the side away from the sun."""
    b = Build("rock_" + which, dict(large=31, medium=32, small=33)[which])
    pa = dict(paint="rk", light="rk_l", dark="rk_d")
    for at, r, n in dict(
            large=(((0.0, 0.05, 0.225), (0.50, 0.49, 0.38), 30), ((-0.17, -0.20, 0.135), (0.27, 0.23, 0.20), 18), ((0.44, -0.16, 0.085), (0.20, 0.20, 0.145), 14), ((0.28, 0.42, 0.05), (0.13, 0.12, 0.09), 10)),
            medium=(((0.0, 0.0, 0.165), (0.355, 0.36, 0.28), 26), ((0.31, -0.10, 0.065), (0.155, 0.16, 0.115), 13), ((-0.24, -0.20, 0.045), (0.12, 0.10, 0.085), 10)),
            small=(((0.02, 0.03, 0.110), (0.255, 0.275, 0.185), 22), ((0.24, -0.07, 0.045), (0.110, 0.105, 0.085), 12), ((-0.17, -0.17, 0.030), (0.075, 0.07, 0.055), 9)))[which]:
        b.stone(at, r, n=n, floor=-0.035, **pa)
    top = max(p.z for p in b.v)

    def moss(m):
        a, c = lin("#6d8a35") * 1.05, lin("#93a94c") * 1.05
        for i in range(len(m["P"])):
            for k in range(3):
                p = m["P"][i, k]
                t = sm((p[2] / top - 0.52) / 0.42) * sm((m["N"][i, 2] - 0.05) / 0.55) * sm(0.55 + 1.5 * noise.noise(V((p[0] * 4.2 + 3, p[1] * 4.2, p[2] * 3))) + 0.35 * p[1] / 0.4)
                q = a + (c - a) * sm(0.5 + noise.noise(V((p[0] * 9, p[1] * 9, 1.0))))
                m["C"][i, k, :3] = m["C"][i, k, :3] * (1 - 0.72 * t) + q * 0.72 * t
    m = wk.bake(b, ao=0.50, reach=dict(large=0.18, medium=0.14, small=0.10)[which], post=moss)
    return wk.write(f"rock_{which}__lp", m), {}, m


# ---------------------------------------------------------------- new pieces
def tools():
    src = pr.tools()
    mid = V((-0.50, 0.22, 0))
    bucket, rest = Build("bucket", 5), Build("tools", 5)
    for f, p, e in zip(src.f, src.p, src.e):
        c = sum((src.v[k] for k in f), V()) / len(f)
        far = (c.xy - mid.xy).length < 0.2
        (bucket if far else rest).raw([src.v[k] - (mid if far else V()) for k in f], [list(range(len(f)))], p, e)
    out = []
    for b, n in ((bucket, "bucket"), (rest, "tools")):
        m = wk.bake(b, ao=0.5)
        out.append((n, "a", wk.write(n + "__a", m), {}, m))
    return out


def small(name, make, **kw):
    def go():
        m = wk.bake(make(), **kw)
        return wk.write(name + "__a", m), {}, m
    return go


def butterfly():
    """Thin dark edges, a long fore wing and a rounded hind one, the pair of each side on a node of its own so that they can beat."""
    b = Build("butterfly", 44)
    b.tube([V((0, 0.046, 0.003)), V((0, 0.0, 0.0)), V((0, -0.030, 0.003)), V((0, -0.044, 0.006))], [0.002, 0.0055, 0.0065, 0.003], 5, ["wing_d", "ink", "wing_d"])
    for s in (-1, 1):
        b.tube([V((s * 0.003, -0.044, 0.008)), V((s * 0.016, -0.072, 0.024))], [0.0013, 0.0018], 3, "ink")
        b.at(bone="wing_l" if s < 0 else "wing_r")
        up = lambda x, y, z=0.0: V((s * x * 0.86, y, 0.004 + x * 0.52 + z))                       # noqa: E731
        for out, body, tip in (([(0.003, -0.022), (0.040, -0.058), (0.082, -0.080), (0.108, -0.074), (0.106, -0.048), (0.080, -0.018), (0.040, 0.000), (0.003, 0.002)], "wing", "wing_l"),
                               ([(0.003, 0.002), (0.040, 0.002), (0.070, 0.012), (0.082, 0.034), (0.070, 0.058), (0.046, 0.068), (0.022, 0.050)], "wing_l", "wing")):
            c = V((sum(p[0] for p in out) / len(out), sum(p[1] for p in out) / len(out)))
            inn = [c + (V(p) - c) * 0.88 for p in out]
            core = [c + (V(p) - c) * 0.42 for p in out]
            n = len(out)
            vs = [up(*p) for p in out] + [up(p.x, p.y, 0.0006) for p in inn] + [up(p.x, p.y, 0.0012) for p in core]
            fs, ps = [], []
            for k in range(n):
                j = (k + 1) % n
                fs += [[k, j, n + j, n + k], [n + k, n + j, 2 * n + j, 2 * n + k]]
                ps += ["wing_d", body]
            fs.append([2 * n + k for k in range(n)])
            ps.append(tip)
            b.raw(vs, [f if s > 0 else f[::-1] for f in fs], ps)
        b.__exit__()
    m = wk.bake(b, ao=0.0, edge=0.0, rise=0.0)
    return wk.write("butterfly__a", m, nodes=dict(wing_l=(None, (0, 0, 0.004)), wing_r=(None, (0, 0, 0.004)))), dict(parts=[dict(name=n, pivot=[0, 0, 0.004], parent=None) for n in ("wing_l", "wing_r")]), m


def bird():
    """The robin: its wings lie on its flanks, following the body, each on a node of its own."""
    b = Build("bird", 45)

    def tone(n):
        if n.y < -0.30 and n.z < 0.55 and n.z > -0.55:
            return "robin"
        return "feather_l" if n.z < -0.3 else mix("feather", "feather_l", max(0, n.z) * 0.5)
    b.ball((0, 0.004, 0.082), (0.041, 0.060, 0.042), 2, "feather", 0.0, None, tone)
    b.ball((0, -0.036, 0.128), (0.030, 0.032, 0.029), 2, "feather", 0.0, None, lambda n: "robin" if n.y < -0.25 and n.z < 0.40 else "feather" if n.z < 0.5 else "feather_d")
    b.lathe([(0.007, 0), (0.0, 0.020)], 4, "beak", along(V((0, -0.064, 0.126)), V((0, -0.092, 0.123))), close=(False, False))
    for s in (-1, 1):
        b.lathe([(0.0052, -0.001), (0.0, 0.004)], 5, "ink", along(V((s * 0.0225, -0.0535, 0.136)), V((s * 0.045, -0.075, 0.142))), close=(False, False))
        b.at(bone="wing_l" if s < 0 else "wing_r")
        rows = []
        for t, (y, hi, lo) in enumerate(((-0.026, 0.100, 0.080), (-0.006, 0.108, 0.064), (0.022, 0.104, 0.066), (0.052, 0.096, 0.076), (0.082, 0.088, 0.084))):
            row = []
            for z in (hi, (hi + lo) / 2, lo):                    # on the body's own round, a feather's thickness off it, out past the tail
                q = 1 - ((y - 0.004) / 0.060) ** 2 - ((z - 0.082) / 0.042) ** 2
                row.append(V((s * (0.041 * math.sqrt(max(0.16, q)) + 0.0035), y, z)))
            rows.append(row)
        vs = [p for r_ in rows for p in r_]
        fs = [[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(4) for j in range(2)]
        b.raw(vs, fs if s < 0 else [f[::-1] for f in fs], [("feather_d", mix("feather_d", "feather", 0.6))[(i // 2 + i) % 2] for i in range(8)])
        b.__exit__()
        b.tube([V((s * 0.015, 0.004, 0.046)), V((s * 0.016, 0.002, 0.004))], 0.0026, 3, "beak")
        for d in (-0.4, 0, 0.4):
            b.tube([V((s * 0.016, 0.002, 0.004)), V((s * 0.016 + d * 0.016, -0.018, 0.002))], [0.0026, 0.0010], 3, "beak")
    b.prism([(-0.011, 0.0), (0.011, 0.0), (0.017, 0.062), (-0.017, 0.062)], 0.005, T(0, 0.056, 0.086, rx=-76), "feather_d")
    m = wk.bake(b, ao=0.35, reach=0.03)
    P = {n: (0.036 * s, -0.020, 0.098) for n, s in (("wing_l", -1), ("wing_r", 1))}
    return wk.write("bird__a", m, nodes={n: (None, p) for n, p in P.items()}), dict(parts=[dict(name=n, pivot=list(p), parent=None) for n, p in P.items()]), m


def moth():
    src = na.moth()
    src.b = [("wing_l" if sum(src.v[k].x for k in f) < 0 else "wing_r") if max(abs(src.v[k].x) for k in f) > 0.035 else "" for f in src.f]
    m = wk.bake(src, ao=0.1, edge=0.0)
    nodes = {n: (None, (0, 0, 0.003)) for n in ("wing_l", "wing_r")}
    return wk.write("moth__a", m, nodes=nodes), dict(parts=[dict(name=n, pivot=[0, 0, 0.003], parent=None) for n in nodes]), m


def puddle():
    """Water lying flush on the court's stone or the grass beside it: a dark wet edge fading out round it, no rim standing up."""
    b = Build("puddle", 47)
    r = random.Random(8)
    n = 16
    k_ = [r.uniform(0.86, 1.12) for _ in range(n)]
    ring = lambda q, z: [V((math.cos(k / n * TAU) * 0.55 * k_[k] * q, math.sin(k / n * TAU) * 0.36 * k_[k] * q, z)) for k in range(n)]      # noqa: E731
    b.rings([ring(1.22, 0.000), ring(1.00, 0.004)], "#4d5259", (False, False))
    b.rings([ring(1.0, 0.004), ring(0.72, 0.005), ring(0.36, 0.005)], ["water_d", "water"], (False, True), caps=("water", "water_l"))
    for k in range(4):
        a = k * 1.7 + 0.4
        b.stone((math.cos(a) * 0.60, math.sin(a) * 0.40, 0.004), (0.036, 0.030, 0.018), "#77797d", "#93959a", "#5c5f66", n=7, floor=-0.004)

    def damp(m):                                                 # the outer edge pales toward dry stone
        for i in range(len(m["P"])):
            for k in range(3):
                p = m["P"][i, k]
                if p[2] < 0.0015 and m["N"][i, 2] > 0.9:
                    m["C"][i, k, :3] = lin("#7c7f7c") * k2.GAIN
    m = wk.bake(b, ao=0.0, edge=0.0, rise=0.0, jitter=0.03, post=damp)
    return wk.write("puddle__a", m), {}, m


def snow(m, thick, slope, least=0.0008, keep=None):
    """Snow on every top the sky can see: the piece's own upward planes, lifted, thin at their edges, so what lies under it still reads."""
    from mathutils.bvhtree import BVHTree
    P, N = m["P"], m["N"]
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    tree = BVHTree.FromPolygons([V(p) for p in P.reshape(-1, 3)], np.arange(len(P) * 3).reshape(-1, 3).tolist())
    key, weld, tops = {}, [], []
    for i in np.where((N[:, 2] > slope) & (area > least))[0]:
        c = V(P[i].mean(0))
        hit = tree.ray_cast(c + V((0, 0, 0.012)), V((0, 0, 1)), 4.0)[0]
        if (hit is not None and hit.z - c.z > 0.03) or (keep and not keep(c)):
            continue
        f = []
        for p in P[i]:
            k = tuple(np.round(p, 3))
            if k not in key:
                key[k] = len(weld)
                weld.append(V(p))
            f.append(key[k])
        if len(set(f)) == 3:
            tops.append(f)
    use = {(a, c) for f in tops for a, c in zip(f, f[1:] + f[:1])}
    rim = [(a, c) for a, c in use if (c, a) not in use]
    edge = {i for e in rim for i in e}
    r = random.Random(1)
    up = [p + V((0, 0, thick * (0.45 if i in edge else 1.0) * r.uniform(0.85, 1.15))) for i, p in enumerate(weld)]
    b = Build("snow", 51)
    for f in tops:
        b.raw([up[i] for i in f], [[0, 1, 2]], "snow_l" if r.random() < 0.35 else "snow")
    for a, c in sorted(rim):
        b.raw([up[a], weld[a] - V((0, 0, 0.004)), weld[c] - V((0, 0, 0.004)), up[c]], [[0, 1, 2, 3]], "snow_d" if r.random() < 0.4 else "snow")
    return wk.bake(b, ao=0.12, reach=0.10, edge=0.0, rise=0.0, jitter=0.02)


def sign_snow():
    """The signpost's: a cap on its point and a ridge along each board's upper edge, each on a node at its own foot (the page grows them up from there)."""
    b, nodes = Build("snow", 23), {}
    r = b.r
    nodes["snow_cap"] = (None, (0, 0, 2.350))
    b.at(bone="snow_cap")
    b.lathe([(0.150, 2.352), (0.132, 2.395), (0.080, 2.455), (0.030, 2.500), (0.0, 2.512)], 7, "snow", wob=0.06, close=(True, False))
    b.__exit__()
    for i, (x, y, z, L, tall, way, yaw, tone, roll) in enumerate(pr.BOARDS):
        n = f"snow_board_{i}"
        M = T(x, y, z, rz=yaw, ry=(1.6, -1.8, 2.4)[int(z * 3) % 3])
        foot = M @ V((way * L * 0.3, 0, tall / 2 - 0.012))
        nodes[n] = (None, tuple(foot))
        b.at(bone=n)
        rows, k = [], 5
        for j in range(k + 1):
            u = (-0.145 + (L * 0.80 + 0.130) * j / k) * way
            h = 0.016 if j in (0, k) else r.uniform(0.032, 0.050)
            w = 0.034 if j in (0, k) else r.uniform(0.038, 0.046)
            row = [M @ V((u, a, tall / 2 - 0.012 + dz)) for a, dz in ((-w, 0.0), (-w * 0.6, h * 0.8), (0.0, h), (w * 0.6, h * 0.8), (w, 0.0))]
            rows.append(row if way > 0 else row[::-1])
        b.rings(rows, lambda q, side: "snow_l" if side in (1, 2) else "snow_d" if side == 4 else "snow", caps=("snow", "snow"))
        b.__exit__()
    m = wk.bake(b, ao=0.10, edge=0.0, rise=0.0, jitter=0.02)
    # built from rings either way about: every face outward from its own ridge
    for n in nodes:
        q = np.array([x == n for x in m["node"]])
        c = m["P"][q].reshape(-1, 3).mean(0)
        turn = q & (((m["P"].mean(1) - c) * m["N"]).sum(1) < 0)
        if turn.sum() > q.sum() / 2:
            m["P"][q], m["C"][q] = m["P"][q][:, ::-1], m["C"][q][:, ::-1]
    m["N"] = wk.flat(m["P"])
    return wk.write("snow_cap__signpost", m, "snow_cap", nodes), {}, m


# slot: (how thick, how nearly level a plane must be, the smallest plane, which)
CAPS = dict(hero_tree=(0.060, 0.55, 0.004, None), pine=(0.035, 0.42, 0.002, lambda c: c.z > 0.7), bush=(0.045, 0.60, 0.003, None), rock_large=(0.040, 0.62, 0.002, None), rock_medium=(0.034, 0.62, 0.002, None),
            rock_small=(0.028, 0.62, 0.002, None), anvil=(0.022, 0.85, 0.001, None), barrel=(0.026, 0.85, 0.0008, None), bench=(0.020, 0.90, 0.002, None), chest=(0.026, 0.72, 0.001, lambda c: c.z > 0.4),
            crate=(0.026, 0.90, 0.0008, None), seat_log=(0.018, 0.88, 0.002, None), table=(0.018, 0.92, 0.002, None), lantern_post=(0.022, 0.55, 0.0009, lambda c: c.z > 1.9), sack=(0.022, 0.86, 0.002, None), banner=(0.018, 0.80, 0.0009, lambda c: c.z > 2.0), mushroom=(0.012, 0.60, 0.0006, None))


def caps():
    out = [("snow_cap", "signpost", *sign_snow())]
    for slot, (thick, slope, least, keep) in CAPS.items():
        m = snow(LAST[slot], thick, slope, least, keep)
        out.append(("snow_cap", slot, wk.write("snow_cap__" + slot, m, "snow_cap"), {}, m))
    return out


LAST = {}                                                        # the pieces as they were last made in this run: what the snow lies on
JOBS = dict(
    H1=("rope", "a", rope, BASE), H2=("campfire", "a", campfire, BASE), H3=("lantern_post", "a", lantern_post, BASE), H4=("sack", "a", sack, BASE),
    H5a=("cloud", "a", lambda: cloud("a"), BASE), H5b=("cloud", "b", lambda: cloud("b"), BASE), H5s=("cloud", "storm", lambda: cloud("storm"), BASE), H6=("taper", "a", taper, BASE), H7=("d20", "c", d20, BASE),
    C1=("anvil", "a", anvil, BASE), C2=("banner", "a", banner, BASE), C3=("barrel", "a", barrel, BASE), C4=("bench", "a", bench, BASE), C5=("chest", "a", chest, BASE), C6=("crate", "a", crate, BASE),
    C7=("seat_log", "a", seat_log, BASE), C8=("signpost", "a", signpost, BASE), C9=("table", "a", camp_table, BASE), C10=("mushroom", "a", mushroom, BASE), C11=("path_stones", "a", path_stones, BASE), C12=("rubble", "a", rubble, BASE),
    N1=("hero_tree", "lp", hero_tree, NATURE), N2=("pine", "lp", pine, NATURE), N3=("bush", "lp", bush, NATURE), N4=("grass", "lp", grass, NATURE), N5=("flowers", "lp", flowers, NATURE),
    N6=("rock_large", "lp", lambda: rock("large"), NATURE), N7=("rock_medium", "lp", lambda: rock("medium"), NATURE), N8=("rock_small", "lp", lambda: rock("small"), NATURE),
    X3=("pebbles", "a", small("pebbles", na.pebbles, ao=0.45, reach=0.05), NATURE), X4=("tools", "a", tools, BASE), X6=("butterfly", "a", butterfly, NATURE), X7=("bird", "a", bird, NATURE), X8=("moth", "a", moth, NATURE), X9=("puddle", "a", puddle, NATURE),
    X10=("snow_cap", "", caps, NATURE))


def run(ids):
    done, x = [], 0.0
    if "X10" in ids:                                             # the snow lies on what it is made for: all of that is made with it
        ids = [i for i in JOBS if i in ids or JOBS[i][0] in CAPS]
    for i in ids:
        slot, variant, make, which = JOBS[i]
        paints(which)
        got = make()
        if not isinstance(got, list):
            LAST[slot] = got[2]
        for s, v, r, more, m in (got if isinstance(got, list) else [(slot, variant, *got)]):
            done.append((s, v, r, more))
            wk.stand(f"{s}_{v}", m, (300 + 3.0 * (list(JOBS).index(i) % 8), 3.5 * (list(JOBS).index(i) // 8), 0))
            print(i, r["name"], r["tris"], "tris", r["kb"], "KB", r["bounds"])
    paints(NATURE)
    wk.listed(done)


if RUN == "world":
    kit = wk.KIT
    try:
        wk.KIT = os.environ.pop("GG_KIT", "") or kit               # taken out again: the session would remember it
        run(os.environ.get("GG_IDS", "").split() or list(JOBS))
    finally:
        wk.KIT = kit
    if os.environ.get("GG_SAVE"):
        print(wk.save_file())
