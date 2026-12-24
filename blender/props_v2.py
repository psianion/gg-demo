"""The proposed props: what the story leans on (rope, fire, lantern, sack, clouds, taper, die) and the camp's own pieces.

    node live.mjs run props_v2.py GG_IDS="H1 H2" GG_SHEET=props     build those items, photograph each beside today's model

Every maker returns a Build in the metres and at the place of the piece it stands in for, so it can take its slot.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit_v2 as k2  # noqa: E402
import review as rv  # noqa: E402
from kit_v2 import T, TAU, Build, along, curve, mixp  # noqa: E402

V = Vector


# ---------------------------------------------------------------- small shared pieces
def nail(b, at, way=(0, -1, 0), r=0.016, paint="iron_l"):
    b.lathe([(r, 0), (r * 0.75, r * 0.7), (0, r * 0.95)], 5, paint, along(at, V(at) + V(way)))


def plank(b, size, M, paint="wood", end="end", r=None, crack=True, axis=0):
    """A board with chamfered edges, end grain, and a split or two let into it as a dark sliver."""
    r = r or b.r
    tone = mixp(paint, r.choice(("wood_l", "wood_d", "wood_red")), r.uniform(0.0, 0.30))
    b.box(size, M, tone, ch=min(size) * 0.20, wob=min(size) * 0.07, ends=end, axis=axis)
    if crack:
        L, W, H = size
        for _ in range(2):
            x, s = r.uniform(-0.3, 0.3) * L, r.choice((-1, 1))
            l, w, y = L * r.uniform(0.10, 0.22), min(W, H) * 0.05, r.uniform(-0.25, 0.25) * W
            z = H / 2 * 1.005
            b.raw([(x - l, y, z), (x, y - w, z + 0.0004), (x + l, y + w * 0.4, z), (x, y + w, z + 0.0004)], [[0, 1, 2, 3]], mixp(tone, "bark_d", 0.55), 0, M)


def flame(b, foot, tall, wide, lean=(0, 0), turn=0.0, sides=5, bands=("fire_w", "fire_y", "fire_o", "fire_r"), n=6):
    """One tongue of fire: full near its foot, drawn to a point, curling as it goes up. Whiter low, redder high."""
    prof = (0.55, 0.95, 1.0, 0.74, 0.42, 0.18, 0.0)
    rs = []
    for i in range(n + 1):
        t = i / n
        r = prof[round(t * 6)] * wide
        a = turn + t * 1.5
        mid = V(foot) + V((lean[0] * t * t + 0.10 * wide * math.sin(t * 5 + turn), lean[1] * t * t + 0.10 * wide * math.cos(t * 4 + turn), tall * t))
        if r < 1e-6:
            rs.append([mid])
            continue
        q = []
        for k in range(sides):
            f = 1.18 if k % 2 else 0.84
            q.append(mid + V((math.cos(a + k / sides * TAU) * r * f, math.sin(a + k / sides * TAU) * r * f, (0.05 if k % 2 else -0.03) * tall * (t > 0.1))))
        rs.append(q)
    def pick(i, k):
        t = min(0.999, (i + 0.5 * (k % 2)) / n)
        return bands[int(t * len(bands))]
    b.rings(rs, pick, (True, True))


# ---------------------------------------------------------------- H1 rope
ROPE_R = 0.036


def frayed(b, at, way, r=ROPE_R, long=0.13, n=7):
    """The end of a rope come undone: a whipping of thread, then its yarns spreading."""
    at, way = V(at), V(way).normalized()
    b.tube([at - way * 0.055, at - way * 0.015], r * 1.15, 6, "thread")
    M = along(at, at + way)
    for k in range(n):
        a = k / n * TAU
        out = V((math.cos(a), math.sin(a), 0))
        l = long * b.r.uniform(0.7, 1.15)
        pts = [M @ (out * r * 0.45 + V((0, 0, -0.02))), M @ (out * r * 0.9 + V((0, 0, l * 0.5))), M @ (out * r * b.r.uniform(1.5, 2.6) + V((0, 0, l)))]
        b.tube(pts, [r * 0.34, r * 0.28, 0], 3, "rope_l" if k % 2 else "rope")


def rope_line(b, pts, r=ROPE_R, n=None):
    b.cord(pts, r, n=n)


def rope_taut():
    b = Build("rope_taut")
    rope_line(b, [(-0.8, 0, 0.10), (0, 0, 0.075), (0.62, 0, 0.10)])
    frayed(b, (0.62, 0, 0.10), (1, 0, 0.05))
    return b


def rope_slack():
    b = Build("rope_slack")
    pts = [(-0.75, 0, 0.36), (-0.52, 0.02, 0.15), (-0.28, 0.02, 0.05), (0.0, -0.10, 0.04), (0.22, 0.03, 0.04), (0.42, 0.12, 0.07), (0.62, 0.02, 0.17)]
    rope_line(b, pts)
    frayed(b, pts[-1], (0.8, -0.35, 0.4))
    return b


def coil_pts(turns=4, r0=0.27, dz=0.058, seg=12):
    pts = []
    for k in range(int(turns * seg) + 1):
        a = k / seg * TAU
        r = r0 * (1 - 0.05 * (k / seg)) + 0.012 * math.sin(k * 1.7)
        pts.append(V((math.cos(a) * r, math.sin(a) * r, 0.036 + dz * k / seg + 0.008 * math.sin(k * 2.3))))
    return pts


def rope_coil():
    b = Build("rope_coil")
    pts = coil_pts()
    end = pts[-1]
    pts += [end + V((0.02, 0.16, 0.0)), end + V((-0.12, 0.30, -0.12)), end + V((-0.30, 0.32, -0.20))]
    rope_line(b, pts, n=len(pts) * 2)
    frayed(b, pts[-1], (-1, 0.05, -0.05))
    return b


def rope_paths():
    """The three lines the shipped rope runs along (its shape keys), as centre lines."""
    o = next(o for o in rv.shipped("rope__a") if o.type == "MESH")
    basis = o.data.shape_keys.key_blocks
    out = {}
    for k in basis:
        name = "hang" if k.name == "Basis" else k.name
        # the exporter split the flat-shaded corners: points are found again by place, ring by ring along the line
        a = np.array([o.matrix_world @ p.co for p in k.data]) - np.array(rv.HOME)
        out[name] = a
    faces = [tuple(p.vertices) for p in o.data.polygons]
    return out, faces


def rope_tied_line():
    """The tied line's centre points, from world_assets' own numbers when it can be read."""
    import world_assets as wa
    return {k: [p.copy() for p in v] for k, v in wa.rope_paths().items()}


def rope_keyed(which="tied"):
    """The whole rope along one of the shipped shapes. Every shape gives the same points and faces, so Stage 2 can
    key hang, haul and tied as they are keyed today."""
    b = Build("rope_" + which)
    pts = rope_tied_line()[which]
    b.cord(curve(pts, 150), ROPE_R, turns=10.0, n=150)
    frayed(b, pts[0], pts[0] - pts[1], long=0.16)
    if which == "tied":                                      # the hitch: a turn over the standing part, and its tail
        i = 6
        p, d = pts[i], (pts[i + 1] - pts[i - 1]).normalized()
        b.at(Matrix.Translation(p))
        b.M = Matrix.Translation(p)
        q = [V((math.cos(a) * 0.055, math.sin(a) * 0.05, 0.012 * a)) for a in [k / 8 * TAU for k in range(10)]]
        b.tube([along((0, 0, 0), d) @ x for x in q], ROPE_R * 0.95, 6, "rope", shape=lambda k: 1.12 if k % 2 else 0.85)
        b.__exit__()
    return b


# ---------------------------------------------------------------- H2 campfire
def campfire(state="day", seed=4):
    b = Build("campfire_" + state, seed)
    r = b.r
    wet, snow = state == "rain", state == "snow"
    tones = [("stone", "stone_l", "stone_d"), ("stone_w", "stone_l", "stone_d"), ("rock", "rock_l", "rock_d")]
    # ash and scorched ground, a shallow dish with a ragged rim
    b.lathe([(0.0, 0.055), (0.17, 0.05), (0.33, 0.030), (0.47, 0.0)], 13, ["soot", "char", "char"], wob=0.10, close=(False, False))
    n = 10
    for k in range(n):
        a = k / n * TAU + r.uniform(-0.09, 0.09)
        rad = 0.545 + r.uniform(-0.02, 0.03)
        s = V((r.uniform(0.150, 0.195), r.uniform(0.130, 0.165), r.uniform(0.150, 0.215)))
        q = tones[r.randrange(3)]
        if wet:
            q = tuple((mixp(c, "#2c2f40", 0.42)[0], 0.62) for c in q)
        b.stone((0, 0, 0), s, *q, n=20, floor=-0.03, M=T(math.cos(a) * rad, math.sin(a) * rad, s.z * 0.55, rz=math.degrees(a) + r.uniform(-20, 20)))
        if snow and k % 3 != 1:
            b.lathe([(0.0, 0.075), (0.09, 0.055), (0.145, 0.0)], 8, "snow", T(math.cos(a) * rad, math.sin(a) * rad, s.z * 1.30), wob=0.16)
    for k in range(7):                                       # chips and pebbles between them
        a, rad = r.uniform(0, TAU), r.uniform(0.74, 0.82)
        b.stone((math.cos(a) * rad, math.sin(a) * rad, 0.02), r.uniform(0.025, 0.045), n=10)
    # logs: a leaning ring and two across, bark at the foot, charred and glowing where they meet
    for k in range(6):
        a = k / 6 * TAU + 0.35 + r.uniform(-0.12, 0.12)
        foot, top = V((math.cos(a) * 0.33, math.sin(a) * 0.33, 0.045)), V((-math.cos(a) * 0.045, -math.sin(a) * 0.045, 0.50 + r.uniform(-0.05, 0.10)))
        pts = [foot.lerp(top, t) + V((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.012 for t in (0, 0.35, 0.62, 0.82, 1.0)]
        rr = r.uniform(0.046, 0.058)
        hot = "ember" if wet or snow else "ember_hot"
        b.tube(pts, [rr, rr * 1.03, rr * 0.95, rr * 0.86, rr * 0.62], 6, [mixp("bark", "wood_red", 0.4), "bark", "char", hot if k % 2 else "char"], caps=("end", "char"), shape=lambda q: 1.08 if q % 2 else 0.94)
    for a, z in ((0.5, 0.075), (2.4, 0.12)):
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * -0.31 + V((0, 0, z)), V((0, 0, z + 0.01)), d * 0.30 + V((0, 0, z))], [0.050, 0.054, 0.046], 6, ["bark", "char"], caps=("end", "end_d"))
    for k in range(12):                                      # embers in the bed
        a, rad = r.uniform(0, TAU), r.uniform(0.05, 0.27)
        b.stone((math.cos(a) * rad, math.sin(a) * rad, 0.065), r.uniform(0.022, 0.040), *(("ember_hot",) * 3 if r.random() < 0.7 else ("char", "soot", "char")), n=8)
    if state in ("day", "night"):
        flame(b, (0, 0, 0.10), 0.98, 0.150, (0.06, -0.02), 0.3, 6, ("fire_y", "fire_y", "fire_o", "fire_o", "fire_r"))
        for k, (a, h, w, rad) in enumerate(((0.2, 0.70, 0.105, 0.12), (1.35, 0.52, 0.090, 0.14), (2.5, 0.78, 0.100, 0.11), (3.6, 0.48, 0.085, 0.15), (4.6, 0.62, 0.095, 0.12), (5.6, 0.42, 0.080, 0.16))):
            flame(b, (math.cos(a) * rad, math.sin(a) * rad, 0.10), h, w, (math.cos(a) * 0.05, math.sin(a) * 0.05), a, 5, ("fire_y", "fire_o", "fire_o", "fire_r"))
        flame(b, (0.01, -0.13, 0.11), 0.42, 0.080, (0.0, 0.03), 1.0, 5, ("fire_w", "fire_w", "fire_y"))
        flame(b, (-0.08, -0.10, 0.11), 0.30, 0.055, (0.0, 0.03), 2.0, 5, ("fire_w", "fire_y"))
        sparks = 9
    elif wet:
        for a, h, w in ((0.4, 0.46, 0.095), (2.5, 0.36, 0.080), (4.5, 0.50, 0.095)):
            flame(b, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.09), h, w, (0.07, 0.0), a, 5, ("fire_y", "fire_o", "fire_r"))
        sparks = 2
    else:
        for a, h, w in ((0.9, 0.17, 0.050), (3.0, 0.14, 0.045), (5.0, 0.20, 0.050)):
            flame(b, (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.08), h, w, (0.02, 0.0), a, 5, ("fire_y", "fire_o"))
        sparks = 4
    for k in range(sparks):
        a, h = r.uniform(0, TAU), r.uniform(0.62, 1.25)
        b.ball((math.cos(a) * 0.17, math.sin(a) * 0.17, h * (1 if sparks > 4 else 0.6)), r.uniform(0.010, 0.017), 0 or 1, "fire_o")
    return b


# ---------------------------------------------------------------- H3 lantern post
def lantern(b, lit=True, door=0.0, at=(0.78, 0.005)):
    """The lantern itself, hanging at `at`: iron frame, peaked roof with a chimney, a candle, four panes of two."""
    x0, y0 = at
    with b.at(T(x0, y0, 0)):
        b.lathe([(0.200, 1.800), (0.205, 1.822), (0.170, 1.850)], 4, "iron", phase=0.5)
        b.lathe([(0.185, 1.786), (0.185, 1.806)], 4, "iron_d", phase=0.5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((0.030, 0.030, 0.30), T(sx * 0.108, sy * 0.108, 1.985), "iron", ch=0.007)
                b.ball((sx * 0.112, sy * 0.112, 1.778), 0.020, 1, "iron_l")
        for k in range(4):                                   # each side: a pane, its cross bar, its frame
            a = k * 90
            if k == 3 and door:
                with b.at(T(-0.095, -0.115, 0, rz=-door)):
                    _side(b, lit, T(0.095, 0, 1.985))
                    b.ball((0.175, -0.018, 1.985), 0.014, 1, "brass")
                continue
            _side(b, lit, T(0, 0, 1.985, rz=a + 90) @ T(0, -0.112, 0))
        b.lathe([(0.215, 2.122), (0.232, 2.138), (0.205, 2.160), (0.110, 2.240), (0.060, 2.264)], 4, ["iron_d", "iron_l", "iron", "iron"], phase=0.5, fn=lambda a, i: 1.0)
        b.lathe([(0.050, 2.26), (0.050, 2.29), (0.068, 2.295), (0.030, 2.325)], 6, ["iron_d", "iron", "iron_l"])
        b.lathe([(0.038, 1.85), (0.040, 1.93), (0.030, 1.945)], 7, "wax")
        if lit:
            flame(b, (0, 0, 1.945), 0.125, 0.034, (0.01, 0), 0.5, 5, ("lamp_hot", "lamp_hot", "fire_y"), 6)
        else:
            b.tube([(0, 0, 1.94), (0.006, 0, 1.965)], [0.006, 0.004], 4, "ink")
        # ring and chain up to the hook
        ring = [V((0, math.cos(t) * 0.036, 2.355 + math.sin(t) * 0.036)) for t in [k / 8 * TAU for k in range(9)]]
        b.tube(ring, 0.010, 4, "iron_l")
        for k in range(2):
            ln = [V((math.cos(t) * 0.018 * (k % 2 == 0), math.cos(t) * 0.018 * (k % 2), 2.405 + 0.040 * k + math.sin(t) * 0.028)) for t in [q / 6 * TAU for q in range(7)]]
            b.tube(ln, 0.007, 4, "iron_l")


def _side(b, lit, M):
    glass = "lamp" if lit else ("#8c8064", 0.55)
    with b.at(M):
        b.box((0.172, 0.008, 0.262), T(0, 0.004, 0), glass, ch=0.002)
        b.box((0.196, 0.022, 0.018), T(0, 0, 0.134), "iron", ch=0.004)
        b.box((0.196, 0.022, 0.018), T(0, 0, -0.134), "iron", ch=0.004)
        b.box((0.012, 0.016, 0.262), T(0, -0.003, 0), "iron_l", ch=0.003)
        b.box((0.180, 0.016, 0.012), T(0, -0.003, 0.035), "iron_l", ch=0.003)


def lantern_post(lit=True, door=0.0, lamp=True):
    b = Build("lantern_post", 6)
    r = b.r
    # the post: squared by hand, wider at its foot, with worn corners; a stone or two holding it
    zs, ws = (0.0, 0.35, 0.95, 1.6, 2.2, 2.58), (0.118, 0.103, 0.098, 0.095, 0.091, 0.092)
    rs = []
    for z, w in zip(zs, ws):
        q, c = [], w * 0.34
        jx, jy = r.uniform(-0.008, 0.008), r.uniform(-0.008, 0.008)
        for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
            p1, p2 = V((sx * w, sy * (w - c), 0)), V((sx * (w - c), sy * w, 0))
            q += ([p1, p2] if sx * sy > 0 else [p2, p1])
        rs.append([p + V((jx, jy, z + r.uniform(-0.01, 0.01))) for p in q])
    b.rings(rs, lambda i, k: mixp("wood", "wood_l", 0.35) if k % 2 == 0 else mixp("wood", "wood_red", 0.25 + 0.12 * ((i + k) % 3)), edge=0.0, caps=("wood_d", "end"))
    b.lathe([(0.150, 2.56), (0.150, 2.60), (0.0, 2.69)], 4, ["wood_d", "wood"], phase=0.5, wob=0.02)
    for z in (0.22, 2.28):
        b.lathe([(0.150, z), (0.152, z + 0.055)], 8, "iron", phase=0.5, wob=0.01)
        for a in (0, 90, 180, 270):
            p = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            nail(b, p * 0.136 + V((0, 0, z + 0.028)), p, 0.016)
    for a, d, s in ((20, 0.17, 0.085), (140, 0.18, 0.075), (215, 0.17, 0.095), (300, 0.19, 0.065)):
        b.stone((math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d, 0.02), s, floor=-0.02, moss=0.6)
    # the arm, let through the post, its brace, an iron strap and the hook
    b.beam((-0.20, 0, 2.485), (0.95, 0, 2.50), 0.115, 0.100, mixp("wood", "wood_l", 0.25), ch=0.018, wob=0.006, ends="end")
    b.beam((0.075, 0, 1.90), (0.585, 0, 2.445), 0.072, 0.066, "wood_d", ch=0.012, wob=0.004)
    b.box((0.060, 0.128, 0.135), T(0.78, 0, 2.492), "iron", ch=0.010)
    b.box((0.050, 0.112, 0.120), T(0.16, 0, 2.487), "iron", ch=0.010)
    for x in (0.16, 0.78):
        nail(b, (x, -0.062, 2.49))
    b.tube([(0.78, 0, 2.43), (0.78, 0, 2.40)], 0.012, 5, "iron_l")
    # the pegs he climbs by: the same places as today's
    for x, y, z, w in PEGS:
        d = V((x, y, 0)).normalized()
        b.tube([d * 0.07 + V((0, 0, z)), d * 0.23 + V((0, 0, z + 0.012)), d * 0.265 + V((0, 0, z + 0.022))], [0.030, 0.027, 0.032], 6, ["wood_l", "wood_l"], caps=("wood_d", "end"))
        b.tube([d * 0.096 + V((0, 0, z)), d * 0.118 + V((0, 0, z))], 0.042, 6, "rope")
    if lamp:
        lantern(b, lit, door)
    return b


def _pegs():
    """Where today's pegs stand: the middle of each separate piece of the shipped 'pegs' mesh."""
    o = next(o for o in rv.shipped("lantern_post__a") if o["part"] == "pegs")
    pts = [o.matrix_world @ v.co - rv.HOME for v in o.data.vertices]
    out = []
    for p in sorted(pts, key=lambda p: p.z):
        for g in out:
            if abs(g[0].z - p.z) < 0.09:
                g.append(p)
                break
        else:
            out.append([p])
    res = []
    for g in out:
        m = sum(g, V()) / len(g)
        far = max(g, key=lambda p: p.xy.length)
        res.append((far.x, far.y, m.z, 0.03))
    return res


PEGS = []


# ---------------------------------------------------------------- H4 sack
def sack(state="full", seed=3):
    """Lying on its side with its neck toward -Y (the way the shipped one lies): lumpy cloth, folds drawn to the neck, a
    laced tie, a patch, a seam. bulging: bones pushing at it from inside. empty: slumped flat, its mouth open."""
    b = Build("sack_" + state, seed)
    flat = state == "empty"
    n = 16
    prof = ((0.43, 0.06, 0.35), (0.40, 0.30, 0.33), (0.27, 0.46, 0.31), (0.06, 0.50, 0.30), (-0.14, 0.44, 0.30), (-0.27, 0.32, 0.32), (-0.355, 0.19, 0.335), (-0.40, 0.105, 0.340))
    bones = ((0.10, 1.05, 0.105), (-0.02, 2.2, 0.090), (0.22, 0.35, 0.085), (0.16, 2.9, 0.08)) if state == "bulging" else ()
    rs = []
    for i, (y, rad, z) in enumerate(prof):
        q = []
        for k in range(n):
            a = k / n * TAU
            fold = 1 + (0.045 + 0.13 * max(0, (i - 3) / 4)) * (1 if k % 2 else -1) * (i > 1)
            lump = 1 + 0.07 * math.sin(a * 3 + i * 1.3) + 0.05 * math.sin(a * 2 - i)
            rx = rad * lump * fold
            zz = rad * 0.72 * lump * fold * math.sin(a)
            for by, ba, bh in bones:                         # a knob of bone under the cloth
                d = math.hypot(y - by, 0.35 * (((a - ba + math.pi) % TAU) - math.pi))
                rx += bh * max(0, 1 - d / 0.20) * abs(math.cos(ba)) * 1.2
                zz += bh * max(0, 1 - d / 0.20) * math.sin(ba) * 1.3
            if flat:
                zz = zz * 0.26 + 0.02 * math.sin(k * 2.1 + i)
                rx *= 1.10
            p = V((math.cos(a) * rx, y, (z if not flat else 0.10) + zz))
            p.z = max(p.z, -0.005 + 0.012 * (k % 2))
            q.append(p)
        rs.append(q)
    def tone(i, k):
        if i >= 5:
            return "sackcloth_d" if k % 2 else "sackcloth"
        return ("sackcloth", "sackcloth_l", mixp("sackcloth", "sackcloth_d", 0.35))[(i * 5 + k * 3) % 3]
    rs[0] = [sum(rs[0], V()) / n]
    neck = rs[-1]
    c = sum(neck, V()) / n
    b.rings(rs, tone, (False, False))
    # beyond the tie the cloth flares again; its mouth is dark inside, open when he is empty
    wide = 1.55 if not flat else 1.9
    lip, inner, deep = [], [], []
    for k, p in enumerate(neck):
        d = p - c
        w = wide * (1.05 if k % 2 else 0.94)
        lip.append(c + V((d.x * w, -0.125 + 0.03 * (k % 2), d.z * w * (1.5 if flat else 1.05))))
        inner.append(c + V((d.x * w * 0.84, -0.118 + 0.03 * (k % 2), d.z * w * 0.86)))
        deep.append(c + V((d.x * 0.7, 0.01, d.z * 0.7)))
    b.rings([neck, lip, inner, deep], ["sackcloth", "sackcloth_l", "#3a2a1e"], (False, True), edge=[0, 0.8, 0], caps=("#2a1e17", "#2a1e17"))
    # the tie: a cord wound twice, a bow of two loops, two frayed ends
    rx, rz = 0.125, 0.092 if not flat else 0.05
    for dy in (0.0, 0.032):
        ring = [c + V((math.cos(t) * rx, dy + 0.012 * math.sin(t), math.sin(t) * rz)) for t in [k / 12 * TAU for k in range(13)]]
        b.cord(ring, 0.017, n=13, turns=6)
    if not flat:
        kn = c + V((-0.02, -0.01, rz + 0.012))
        b.ball(kn, 0.026, 1, "rope")
        for s in (-1, 1):
            lp = [kn, kn + V((s * 0.06, -0.02, 0.05)), kn + V((s * 0.11, -0.03, 0.02)), kn + V((s * 0.06, -0.03, -0.012)), kn]
            b.tube(curve(lp, 9), 0.012, 5, "rope")
            b.tube(curve([kn, kn + V((s * 0.05, -0.05, 0.0)), kn + V((s * 0.075, -0.09, -0.07))], 5), [0.012, 0.012, 0.012, 0.011, 0.006], 5, "rope_l")
    # a sewn patch and a seam down the side
    tree_z = lambda x, y: 0.0                                                                  # noqa: E731
    def on(y, a, out=0.006):
        i = max(j for j in range(len(prof)) if prof[j][0] >= y) if y <= prof[0][0] else 0
        i = min(i, len(prof) - 2)
        t = (prof[i][0] - y) / (prof[i][0] - prof[i + 1][0])
        k = a / TAU * n
        k0, f = int(k) % n, k - int(k)
        def pt(ii):
            r_ = rs[ii]
            return r_[0] if len(r_) == 1 else r_[k0].lerp(r_[(k0 + 1) % n], f)
        p = pt(i).lerp(pt(i + 1), t)
        mid = V((0, y, prof[i][2] if not flat else 0.05))
        return p + (p - mid).normalized() * out
    pa = 2.15
    grid = [[on(0.20 - 0.10 * u, pa + 0.17 * v, 0.010) for v in range(4)] for u in range(3)]
    vs = [p for row in grid for p in row]
    fs = [[u * 4 + v, u * 4 + v + 1, (u + 1) * 4 + v + 1, (u + 1) * 4 + v] for u in range(2) for v in range(3)]
    b.raw(vs, fs, mixp("red", "sackcloth", 0.35))
    b.raw(vs, [f[::-1] for f in fs], mixp("red", "sackcloth", 0.35))
    rim = [grid[0][v] for v in range(4)] + [grid[1][3]] + [grid[2][v] for v in (3, 2, 1, 0)] + [grid[1][0]]
    for i, p in enumerate(rim):
        q = rim[(i + 1) % len(rim)]
        m = p.lerp(q, 0.5)
        out = (m - V((0, m.y, 0.2))).normalized()
        d = (m - vs[5]).normalized()
        b.tube([m - d * 0.024 + out * 0.004, m + out * 0.012, m + d * 0.022 + out * 0.004], 0.0055, 3, "thread")
    for k in range(9):
        y = 0.33 - k * 0.072
        p, q = on(y, 0.62, 0.003), on(y - 0.028, 0.78, 0.003)
        b.tube([p, p.lerp(q, 0.5) + (p - V((0, y, 0.3))).normalized() * 0.008, q], 0.006, 3, "thread")
    return b


# ---------------------------------------------------------------- H5 clouds
def cloud(kind="a"):
    b = Build("cloud_" + kind, 12 if kind == "a" else 21)
    r = b.r
    puffs = {"a": ((-0.60, 0.02, 0.20, 0.23), (-0.30, -0.10, 0.27, 0.27), (0.02, 0.02, 0.37, 0.30), (0.33, -0.06, 0.28, 0.27), (0.63, 0.04, 0.21, 0.23), (-0.12, 0.20, 0.27, 0.25), (0.22, 0.19, 0.24, 0.24), (-0.44, 0.13, 0.17, 0.20), (0.05, -0.27, 0.17, 0.19), (0.76, -0.05, 0.13, 0.13), (-0.74, -0.06, 0.13, 0.13)),
             "b": ((-0.46, 0.0, 0.17, 0.19), (-0.18, -0.04, 0.24, 0.24), (0.14, 0.02, 0.27, 0.25), (0.45, -0.02, 0.18, 0.20), (0.02, -0.20, 0.15, 0.15), (0.64, 0.03, 0.12, 0.11), (-0.60, 0.05, 0.12, 0.10)),
             "storm": ((-0.62, 0.02, 0.24, 0.27), (-0.33, -0.10, 0.36, 0.31), (0.02, 0.02, 0.47, 0.36), (0.35, -0.06, 0.38, 0.31), (0.66, 0.04, 0.25, 0.26), (-0.12, 0.22, 0.36, 0.30), (0.24, 0.21, 0.32, 0.28), (-0.46, 0.15, 0.22, 0.25), (0.05, -0.30, 0.24, 0.25), (0.40, -0.28, 0.20, 0.20), (-0.32, -0.30, 0.21, 0.21), (0.80, -0.04, 0.18, 0.16), (-0.79, -0.05, 0.18, 0.16))}[kind]
    top, mid, low = (("#ffffff", 0.0), ("#fbf1e6", 0.0), ("#d5cbe0", 0.0)) if kind != "storm" else (("#98a0b8", 0.0), ("#6f7693", 0.0), ("#434866", 0.0))
    for x, y, z, rad in puffs:
        def fn(n):
            return top if n.z > 0.45 else mid if n.z > -0.12 else low
        dirs, bm_pts = [], []
        m = 24
        for i in range(m):
            w = 1 - 2 * (i + 0.5) / m
            a = i * 2.39996 + r.uniform(-0.2, 0.2)
            q = math.sqrt(1 - w * w)
            p = V((x, y, z)) + V((math.cos(a) * q, math.sin(a) * q, w * 0.88)) * rad * r.uniform(0.94, 1.05)
            p.z = max(p.z, 0.055 + 0.02 * math.sin(x * 9))
            bm_pts.append(p)
        b.hull(bm_pts, mid, None, lambda n, c: fn(n), flat=0.05)
    if kind == "storm":                                      # its belly sags and drips
        for k in range(6):
            x, y = r.uniform(-0.5, 0.5), r.uniform(-0.15, 0.15)
            b.hull([V((x + math.cos(a) * 0.12, y + math.sin(a) * 0.10, 0.10)) for a in [q / 7 * TAU for q in range(7)]] + [V((x, y, -0.02))], low, None, lambda n, c: ("#353a55", 0.0) if n.z < -0.3 else low)
    return b


# ---------------------------------------------------------------- H6 taper
def taper(lit=True):
    b = Build("taper", 2)
    b.tube([(0, 0, -0.10), (0.002, 0, 0.0), (-0.002, 0.001, 0.12), (0, 0, 0.255)], [0.016, 0.015, 0.0145, 0.0155], 7, ["wood_d", "wood", "wood_l"], caps=("end", "wood_d"))
    b.cord([V((math.cos(a) * 0.0165, math.sin(a) * 0.0165, -0.045 + 0.011 * a / TAU * 1.0)) for a in [k / 9 * TAU for k in range(37)]], 0.0062, n=37, turns=6)       # a cord grip
    b.tube([(0, 0, 0.232), (0, 0, 0.246)], 0.0205, 8, "brass")
    b.lathe([(0.018, 0.240), (0.028, 0.252), (0.0265, 0.290), (0.022, 0.318), (0.010, 0.326)], 8, ["wax_d", "wax", "wax", "wax"], wob=0.05)
    for a, l in ((-1.2, 0.052), (3.0, 0.035)):
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * 0.022 + V((0, 0, 0.312)), d * 0.027 + V((0, 0, 0.27)), d * 0.0235 + V((0, 0, 0.262 - l * 0.6)), d * 0.022 + V((0, 0, 0.250 - l))], [0.005, 0.006, 0.0055, 0.008], 5, "wax")
    b.tube([(0, 0, 0.32), (0.003, 0, 0.342)], [0.004, 0.003], 4, "ink")
    if lit:
        flame(b, (0.002, 0, 0.332), 0.125, 0.030, (0.008, 0), 0.4, 6, ("lamp_hot", "fire_y", "fire_o"), 6)
        flame(b, (0.002, -0.012, 0.337), 0.060, 0.016, (0.002, 0), 1.0, 5, ("lamp_hot", "lamp_hot"), 6)
    return b


# ---------------------------------------------------------------- H7 the die
def d20():
    """The shipped die's own body and numerals, taken in part by part. Its flat faces get a marbled swirl and its bevels a
    worn brass edge; the numerals are inlaid gold. Its points stay where they are, so its throw still lands."""
    b = Build("d20", 5)
    R = b.r
    for o in rv.shipped("d20__c"):
        if o.type != "MESH":
            continue
        M = Matrix.Translation(-rv.HOME) @ o.matrix_world
        c = V((0, 0, 0.31))
        ink = "ink" in (o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else "") or "num" in o["part"]
        areas = sorted((p.area for p in o.data.polygons), reverse=True)
        big = areas[min(19, len(areas) - 1)] * 0.5
        flat = {}
        for p in o.data.polygons:
            flat[tuple(round(x, 3) for x in (M @ p.center))] = p.area > big
        def fn(co, no, name, own):
            if "ink" in name or ink:
                return ("#ffdf8e", 0.85)
            if flat.get(tuple(round(x, 3) for x in co)):
                return mixp("#a31f22", "#c9372b", 0.5 + 0.5 * math.sin(co.x * 17 + co.z * 11 + co.y * 7))[0], 0.7
            return ("#cf4434", 0.8)
        b.take(o, fn, M)
    return b


# ---------------------------------------------------------------- the camp
def anvil():
    b = Build("anvil", 8)
    r = b.r
    n = 11
    rs = [[V((math.cos(k / n * TAU) * rad * (1 + 0.05 * (k % 2)) + 0, math.sin(k / n * TAU) * rad * (1 + 0.05 * (k % 2)), z + r.uniform(-0.008, 0.008))) for k in range(n)] for rad, z in ((0.335, 0.0), (0.285, 0.10), (0.262, 0.25), (0.268, 0.325), (0.245, 0.342))]
    b.rings(rs, lambda i, k: "end_d" if i == 3 else "bark" if (k + i) % 3 else "bark_d", caps=("bark_d", "end"))
    for rad in (0.17, 0.09):                                 # growth rings, let in as thin dark bands
        q = [V((math.cos(k / n * TAU) * rad, math.sin(k / n * TAU) * rad, 0.3435)) for k in range(n)]
        b.rings([q, [p * 0.90 + V((0, 0, 0.0346)) for p in q]], "end_d", (False, False))
    b.lathe([(0.285, 0.255), (0.287, 0.300)], n, "iron", phase=0.0)
    for k in range(4):
        a = k / 4 * TAU + 0.3
        nail(b, (math.cos(a) * 0.283, math.sin(a) * 0.283, 0.278), (math.cos(a), math.sin(a), 0), 0.018)
    # the anvil: footed, waisted, a face with a hardy hole, a step, a horn, a heel
    b.box((0.38, 0.235, 0.050), T(0, 0, 0.368), "iron", ch=0.014, taper=(0.90, 0.88))
    b.lathe([(0.160, 0.392), (0.128, 0.425), (0.112, 0.465), (0.135, 0.505), (0.205, 0.535)], 8, ["iron", "iron_d", "iron_d", "iron"], squash=0.62, phase=0.5)
    b.box((0.40, 0.205, 0.105), T(-0.035, 0, 0.585), "iron", ch=0.016)
    b.box((0.392, 0.198, 0.014), T(-0.035, 0, 0.640), "steel", ch=0.005)
    b.box((0.075, 0.150, 0.080), T(0.195, 0, 0.585), "iron_l", ch=0.012)
    b.tube([(0.225, 0, 0.592), (0.31, 0, 0.598), (0.39, 0, 0.612), (0.455, 0, 0.634)], [0.066, 0.056, 0.036, 0.0], 8, ["iron", "iron_l", "steel"], flat=0.85)
    b.box((0.032, 0.032, 0.004), T(-0.185, 0.02, 0.6485), "ink", ch=0.001)
    for x, l in ((-0.10, 0.10), (0.02, 0.06)):               # hammer scars
        b.raw([(x, -0.05, 0.6475), (x + l, -0.02, 0.648), (x + l * 0.6, -0.055, 0.648)], [[0, 1, 2]], "steel_d")
    return b


def axe():
    """The axe leaning by the stump, where the shipped one leans."""
    b = Build("camp_axe", 3)
    a, c = V((0.46, -0.12, 0.0)), V((0.27, -0.24, 0.47))
    b.tube(curve([a, a.lerp(c, 0.5) + V((0.012, 0.01, 0)), c], 5), [0.021, 0.018, 0.017, 0.018, 0.020], 6, "wood_l", caps=("end", "end"))
    d = (c - a).normalized()
    M = along(a.lerp(c, 0.88), c, (0, 1, 0))
    b.prism([(-0.035, -0.05), (0.03, -0.045), (0.13, -0.10), (0.165, -0.01), (0.14, 0.085), (0.03, 0.042), (-0.035, 0.05)], 0.036, M @ T(rx=0), "iron", ch=0.010)
    b.prism([(0.125, -0.10), (0.165, -0.01), (0.135, 0.085), (0.185, 0.095), (0.205, -0.01), (0.175, -0.112)], 0.018, M, "steel", ch=0.007)
    for t in (0.10, 0.16, 0.22):
        p = a.lerp(c, t)
        b.tube([p, p + d * 0.022], 0.025, 6, "leather")
    return b


def tools():
    """X4: tongs, a hammer, a horseshoe and a water bucket by the anvil."""
    b = Build("anvil_tools", 5)
    b.tube([(-0.42, -0.30, 0.02), (-0.30, -0.42, 0.02)], [0.019, 0.017], 6, "wood_l", caps=("end", "end"))
    b.box((0.062, 0.150, 0.062), T(-0.285, -0.435, 0.032, rz=45), "iron", ch=0.012)
    b.box((0.064, 0.020, 0.064), T(-0.340, -0.490, 0.032, rz=45), "steel", ch=0.006)
    for s in (-1, 1):
        b.tube(curve([(0.02, -0.52, 0.012), (0.12, -0.46 + 0.012 * s, 0.014), (0.26, -0.415 + 0.05 * s, 0.014), (0.33, -0.40 + 0.055 * s, 0.014)], 6), 0.010, 5, "iron_l")
        b.tube(curve([(0.02, -0.52, 0.016), (-0.03, -0.545 + 0.035 * s, 0.016), (-0.09, -0.565 + 0.006 * s, 0.016)], 4), [0.012, 0.013, 0.013, 0.010], 5, "iron")
    b.ball((0.02, -0.52, 0.02), 0.018, 1, "steel")
    hs = [V((0.62 + math.cos(a) * 0.070, -0.42 + math.sin(a) * 0.080, 0.012)) for a in [math.radians(x) for x in range(-55, 236, 32)]]
    b.tube(hs, 0.016, 4, "rust", flat=0.6)
    with b.at(T(-0.50, 0.22, 0)):
        n = 10
        b.lathe([(0.115, 0.0), (0.130, 0.10), (0.145, 0.215)], n, lambda i, k: "wood" if k % 2 else "wood_l", close=(True, False))
        b.lathe([(0.128, 0.205), (0.145, 0.217)], n, "end", close=(False, False))
        b.lathe([(0.0, 0.17), (0.130, 0.17)], n, ("#5c9db8", 0.9), close=(False, False))
        for z, q in ((0.035, 0.124), (0.165, 0.143)):
            b.lathe([(q, z), (q + 0.004, z + 0.026)], n, "iron")
        b.tube(curve([(-0.145, 0, 0.21), (-0.10, 0.05, 0.31), (0.10, 0.05, 0.31), (0.145, 0, 0.21)], 9), 0.009, 4, "iron_l")
    return b


def banner():
    b = Build("banner", 9)
    b.tube([(0, 0, 0), (0.006, 0, 0.8), (-0.004, 0, 1.7), (0, 0, 2.40)], [0.060, 0.052, 0.048, 0.044], 8, ["wood_d", "wood", "wood_l"], shape=lambda k: 1.05 if k % 2 else 0.97)
    for a, d, s in ((40, 0.12, 0.075), (170, 0.12, 0.085), (290, 0.12, 0.065)):
        b.stone((math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d, 0.02), s, floor=-0.02, moss=0.5)
    b.beam((-0.44, -0.012, 2.235), (0.44, -0.012, 2.235), 0.066, 0.060, "wood", ch=0.014, wob=0.004, ends="end")
    b.cord([V((math.cos(t) * 0.062, math.sin(t) * 0.062 - 0.006, 2.195 + 0.026 * t / TAU)) for t in [k / 8 * TAU for k in range(25)]], 0.014, n=25, turns=6)
    b.lathe([(0.050, 2.385), (0.062, 2.40), (0.052, 2.420), (0.030, 2.43), (0.060, 2.468), (0.048, 2.505), (0.0, 2.555)], 6, ["brass_d", "brass", "brass_d", "brass", "gold", "gold"])
    # the cloth: a hanging fold, hemmed in gold, its foot cut to two points, a die for its device
    nx, nz, top, foot = 8, 11, 2.195, 0.70
    def P(u, v, off=0.0):
        x = (u - 0.5) * 0.52 * (1 + 0.03 * math.sin(v * 6))
        cut = 0.22 * (1 - abs(2 * u - 1)) * max(0, (v - 0.82) / 0.18)
        z = top - (top - foot) * v + cut
        y = -0.100 - 0.040 * v * math.sin(u * 9.4 + v * 3.0) - 0.030 * math.sin(v * 7.5) - off
        return V((x, y, z))
    vs, fs, ps = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            vs.append(P(i / nx, j / nz))
    for j in range(nz):
        for i in range(nx):
            q = j * (nx + 1) + i
            hem = i in (0, nx - 1) or j >= nz - 1
            fs.append([q, q + nx + 1, q + nx + 2, q + 1])
            ps.append(mixp("gold", "red", 0.25) if hem else mixp("red", "red_l" if math.cos((i + 0.5) / nx * 9.4 + j / nz * 3.0) > 0 else "red_d", 0.12 + 0.33 * abs(math.cos((i + 0.5) / nx * 9.4 + j / nz * 3.0))))
    b.raw(vs, fs, ps)
    b.raw([v + V((0, 0.012, 0)) for v in vs], [f[::-1] for f in fs], ["red_d"] * len(fs))
    cx, cz = 0.5, 0.40                                       # a twenty-sided die, drawn in thread
    hx = [(cx + math.sin(k / 6 * TAU) * 0.27, cz + math.cos(k / 6 * TAU) * 0.105) for k in range(6)]
    tri = [(cx, cz + 0.055), (cx + 0.14, cz - 0.028), (cx - 0.14, cz - 0.028)]
    def line(p, q):
        m = [P(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, 0.007) for t in (0, 0.34, 0.67, 1)]
        b.tube(m, 0.0085, 4, "thread")
    for k in range(6):
        line(hx[k], hx[(k + 1) % 6])
    for k in range(3):
        line(tri[k], tri[(k + 1) % 3])
    for p, ks in ((tri[0], (0, 1, 5)), (tri[1], (1, 2, 3)), (tri[2], (3, 4, 5))):
        for k in ks[:2]:
            line(p, hx[(k if k else 0)])
    for u in (0.08, 0.30, 0.70, 0.92):                       # cloth loops over the bar
        x = (u - 0.5) * 0.52
        b.tube([V((x, -0.055, 2.18)), V((x, -0.058, 2.25)), V((x, -0.012, 2.282)), V((x, 0.034, 2.25)), V((x, 0.034, 2.20))], 0.020, 4, "red_d", flat=0.45, ref=(1, 0, 0))
    return b


def barrel():
    b = Build("barrel", 10)
    r = b.r
    n = 14
    R = lambda z: 0.246 + 0.078 * math.sin(math.pi * (0.10 + 0.80 * z / 0.70))                 # noqa: E731
    zs = (0.0, 0.12, 0.27, 0.43, 0.58, 0.70)
    for k in range(n):                                       # stave by stave, each its own tone, a gap between
        a0, a1 = (k + 0.035) / n * TAU, (k + 0.965) / n * TAU
        tone = mixp("wood", r.choice(("wood_l", "wood_red", "wood_d")), r.uniform(0.05, 0.45))
        lift = r.uniform(-0.006, 0.010)
        rs = []
        for z in zs:
            o, i = R(z), R(z) - 0.035
            zz = z + (lift if z > 0.6 else 0)
            am = (a0 + a1) / 2
            rs.append([V((math.cos(a0) * o, math.sin(a0) * o, zz)), V((math.cos(am) * (o + 0.006), math.sin(am) * (o + 0.006), zz)), V((math.cos(a1) * o, math.sin(a1) * o, zz)), V((math.cos(a1) * i, math.sin(a1) * i, zz)), V((math.cos(a0) * i, math.sin(a0) * i, zz))])
        b.rings(rs, tone, caps=("end_d", "end"))
    b.lathe([(R(0.35) - 0.034, 0.06), (R(0.35) - 0.034, 0.60)], n, "ink", close=(False, False))
    b.lathe([(R(0.65) - 0.032, 0.640), (R(0.65) - 0.034, 0.664)], n, "wood_d")
    for k, x in enumerate((-0.155, -0.052, 0.052, 0.155)):   # lid boards and a bung
        w = math.sqrt(max(0.01, 0.228 ** 2 - x * x)) * 2
        b.box((0.096, w * 0.96, 0.018), T(x, 0, 0.672), mixp("wood", "wood_l", 0.2 + 0.15 * (k % 2)), ch=0.005)
    b.lathe([(0.030, 0.68), (0.026, 0.712)], 7, "end", T(0.06, -0.10, 0))
    for z0, z1 in ((0.045, 0.100), (0.205, 0.255), (0.455, 0.505), (0.610, 0.665)):
        b.lathe([(R(z0) + 0.004, z0), (R(z0) + 0.014, z0 + 0.006), (R(z1) + 0.014, z1 - 0.006), (R(z1) + 0.004, z1)], n, ["iron_l", "iron", "iron_l"], phase=0.5)
        for a in (-1.3, -1.12):
            q = R((z0 + z1) / 2) + 0.014
            nail(b, (math.cos(a) * q, math.sin(a) * q, (z0 + z1) / 2), (math.cos(a), math.sin(a), 0), 0.012)
    b.lathe([(0.022, 0), (0.020, 0.05), (0.030, 0.055), (0.024, 0.08)], 6, "brass", along((0.0, -0.30, 0.15), (0, -0.40, 0.145)))
    b.box((0.016, 0.022, 0.060), T(0, -0.362, 0.182), "brass_d", ch=0.004)
    return b


def bench():
    b = Build("bench", 11)
    for y, s in ((-0.086, 0), (0.086, 1)):
        plank(b, (1.36, 0.152, 0.056), T(0, y, 0.412, rz=0.4 * (-1) ** s), "wood_l")
    for x in (-0.50, 0.50):                                  # splayed legs under a cross piece, pegged through the seat
        b.box((0.075, 0.300, 0.050), T(x, 0, 0.360), "wood_d", ch=0.010)
        for y in (-1, 1):
            b.beam((x * 1.07, y * 0.135, 0.0), (x, y * 0.088, 0.345), 0.100, 0.090, "wood", ch=0.013, taper=(1.12, 1.12), wob=0.004)
            b.lathe([(0.020, 0.436), (0.017, 0.450)], 6, "end", T(x, y * 0.086, 0))
    b.beam((-0.545, 0, 0.170), (0.545, 0, 0.170), 0.058, 0.044, "wood_red", ch=0.010, wob=0.004, ends="end")
    for x in (-0.50, 0.50):
        b.beam((x * 1.035, -0.125, 0.170), (x * 1.035, 0.125, 0.170), 0.048, 0.042, "wood_d", ch=0.009)
    return b


def chest(lid=0.0):
    b = Build("chest", 12)
    r = b.r
    for k in range(3):                                       # boarded walls
        z = 0.050 + k * 0.086
        for y in (-0.315, 0.315):
            plank(b, (0.80, 0.036, 0.082), T(0, y, z), "wood_red", crack=False)
        for x in (-0.39, 0.39):
            plank(b, (0.62, 0.036, 0.082), T(x, 0, z, rz=90), "wood_red", crack=False)
    b.box((0.76, 0.60, 0.030), T(0, 0, 0.02), "wood_d", ch=0.005)
    b.box((0.74, 0.58, 0.20), T(0, 0, 0.12), "ink", ch=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((0.080, 0.080, 0.285), T(sx * 0.392, sy * 0.318, 0.143), "iron", ch=0.012)
            b.box((0.100, 0.100, 0.030), T(sx * 0.392, sy * 0.318, 0.015), "iron_d", ch=0.008)
    with b.at(T(0, 0.33, 0.285, rx=-lid) @ T(0, -0.33, -0.285)):
        m = 7
        rim = [(math.cos(math.pi * k / m) * 0.345, 0.290 + math.sin(math.pi * k / m) * 0.255) for k in range(m + 1)]
        for k in range(m):                                   # the round lid, a board a facet
            (y0, z0), (y1, z1) = rim[k], rim[k + 1]
            mid = V((0, (y0 + y1) / 2, (z0 + z1) / 2))
            a = math.degrees(math.atan2(z1 - z0, y1 - y0))
            L = math.hypot(y1 - y0, z1 - z0)
            b.box((0.80, L * 0.985, 0.034), T(0, mid.y, mid.z, rx=a), mixp("wood_red", r.choice(("wood_l", "wood_d")), r.uniform(0.05, 0.35)), ch=0.008, wob=0.002)
        for x in (-0.385, 0.385):
            b.prism([(p[0] * 0.96, p[1]) for p in rim], 0.034, T(x, 0, 0, rz=90), "wood_d", ch=0.004)
        for x in (-0.24, 0.24, -0.405, 0.405):               # straps over it
            w = 0.070 if abs(x) < 0.3 else 0.050
            for k in range(m):
                (y0, z0), (y1, z1) = [(c * 1.075, 0.290 + (z - 0.290) * 1.095) for c, z in (rim[k], rim[k + 1])]
                b.box((w, math.hypot(y1 - y0, z1 - z0) * 1.02, 0.020), T(x, (y0 + y1) / 2, (z0 + z1) / 2, rx=math.degrees(math.atan2(z1 - z0, y1 - y0))), "iron", ch=0.005)
                if k in (1, 3, 5) and abs(x) < 0.3:
                    a = math.pi * (k + 0.5) / m
                    nail(b, (x, math.cos(a) * 0.374, 0.290 + math.sin(a) * 0.282), (0, math.cos(a), math.sin(a)), 0.018, "steel")
        b.box((0.84, 0.030, 0.050), T(0, -0.352, 0.300), "iron", ch=0.008)
    for x in (-0.24, 0.24):
        b.box((0.070, 0.022, 0.245), T(x, -0.340, 0.135), "iron", ch=0.006)
        for z in (0.05, 0.20):
            nail(b, (x, -0.351, z), r=0.018, paint="steel")
    b.prism([(-0.075, 0.075), (0.075, 0.075), (0.082, -0.02), (0.0, -0.095), (-0.082, -0.02)], 0.034, T(0, -0.372, 0.262), "brass", ch=0.010)
    b.lathe([(0.018, 0), (0.018, 0.006)], 6, "ink", along((0, -0.389, 0.272), (0, -1, 0.272)))
    b.box((0.013, 0.006, 0.040), T(0, -0.391, 0.246), "ink", ch=0.001)
    for s in (-1, 1):                                        # ring handles at the ends
        b.tube([V((s * (0.425 + 0.012 * math.sin(t)), math.cos(t) * 0.062, 0.165 - abs(math.sin(t)) * 0.055)) for t in [k / 6 * math.pi for k in range(7)]], 0.011, 5, "iron_l")
    return b


def crate():
    b = Build("crate", 13)
    r = b.r
    s, h = 0.345, 0.575
    b.box((0.60, 0.60, 0.50), T(0, 0, 0.29), "ink", ch=0.01)
    for f in range(4):                                       # boards behind a frame, one brace a side
        with b.at(T(rz=90 * f)):
            for k in range(4):
                plank(b, (0.56, 0.024, 0.114), T(0, -s + 0.030, 0.118 + k * 0.120, ry=r.uniform(-0.8, 0.8)), "wood_l", crack=False)
            for z in (0.045, h - 0.045):
                b.box((0.690, 0.046, 0.082), T(0, -s + 0.004, z), mixp("wood", "wood_d", 0.2), ch=0.011, wob=0.003, ends="end")
            for x in (-0.304, 0.304):
                b.box((0.076, 0.050, 0.44), T(x, -s + 0.002, h / 2), "wood", ch=0.011, wob=0.003)
            a = 52 if f % 2 else -52
            b.box((0.60, 0.030, 0.062), T(0, -s + 0.008, h / 2, ry=a * 0.72), "wood_red", ch=0.008)
            for x in (-0.304, 0.304):
                for z in (0.045, h - 0.045):
                    nail(b, (x, -s - 0.022, z), r=0.014)
    for k in range(5):
        plank(b, (0.62, 0.118, 0.026), T(0, -0.248 + k * 0.124, h - 0.022, rz=r.uniform(-0.8, 0.8)), "wood_l")
    b.box((0.10, 0.62, 0.024), T(0.0, 0, h - 0.002, rz=0), "wood", ch=0.006)
    return b


def seat_log(mushrooms=False):
    b = Build("seat_log", 14)
    r = b.r
    a, c = V((-0.60, 0.305, 0.245)), V((0.585, -0.325, 0.238))
    M = along(a, c)
    L, n = (c - a).length, 12
    rad = [0.236, 0.220, 0.212, 0.222, 0.215, 0.226]
    rs = []
    for i, q in enumerate(rad):
        rs.append([V((math.cos(k / n * TAU) * q * (1.05 if k % 2 else 0.955) * (1 + r.uniform(-0.02, 0.02)), math.sin(k / n * TAU) * q * (1.05 if k % 2 else 0.955), L * i / 5 + r.uniform(-0.012, 0.012) * (0 < i < 5))) for k in range(n)])
    b.rings(rs, lambda i, k: ("bark", mixp("bark", "bark_d", 0.35), mixp("bark", "bark_l", 0.45))[(k * 5) % 3], (False, False), M=M)
    for z, s in ((0.0, -1), (L, 1)):                         # sawn ends: bark lip, pale wood, rings, a split
        base = rs[0] if s < 0 else rs[-1]
        rings = [[p * q + V((0, 0, z + s * d - p.z * q)) for p in base] for q, d in ((1.0, 0.0), (0.93, 0.010), (0.70, 0.004), (0.62, 0.004), (0.40, 0.004), (0.32, 0.004), (0.12, 0.003))]
        paints = ["bark_d", "end", "end_d", "end", "end_d", "end"]
        b.rings(rings if s > 0 else [q for q in rings], paints, (False, True), M=M, caps=("end_d", "end_d")) if s > 0 else b.rings([list(reversed(q)) for q in rings], paints, (False, True), M=M, caps=("end_d", "end_d"))
        b.raw([M @ V((0.01, 0.0, z + s * 0.012)), M @ V((0.10, 0.155, z + s * 0.013)), M @ V((0.075, 0.165, z + s * 0.013))], [[0, 1, 2], [2, 1, 0]], "bark_d")
    b.tube([(0.14, -0.13, 0.40), (0.155, -0.20, 0.475), (0.15, -0.24, 0.535)], [0.062, 0.052, 0.046], 7, "bark", caps=("bark", "end"))
    b.tube([(-0.25, 0.28, 0.40), (-0.28, 0.33, 0.47)], [0.048, 0.034], 6, "bark_l", caps=("bark", "end"))
    d = (c - a).normalized()
    up = V((0, 0, 1))
    side = d.cross(up).normalized()
    for t, w, l in ((0.16, 0.10, 0.15), (0.40, 0.075, 0.12), (0.72, 0.115, 0.16)):        # moss along the top, hugging the round
        m = a + (c - a) * t
        rr = 0.232
        g = []
        for i in range(5):
            for j in range(4):
                an = math.pi / 2 + (j - 1.5) * w * 3.6 * (1 - 0.45 * abs(i - 2) / 2) + r.uniform(-0.07, 0.07)
                q = rr * (0.87 if i in (0, 4) or j in (0, 3) else 1.05)
                g.append(m + d * (i - 2) * l * 0.55 + (side * math.cos(an) + up * math.sin(an)) * q)
        fs = [[i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4] for i in range(4) for j in range(3)]
        flip = (g[1] - g[0]).cross(g[4] - g[0]).dot(up) < 0
        b.raw(g, [f[::-1] for f in fs] if flip else fs, [("moss", "moss_l")[(i * 3 + 1) % 2 if i % 4 else 0] for i in range(len(fs))])
    if mushrooms:
        for t, an, s in ((0.62, 0.35, 1.0), (0.66, 0.05, 0.75), (0.57, 0.12, 0.65), (0.30, 2.8, 0.9)):
            p = a + (c - a) * t + (side * math.cos(an) + up * math.sin(an)) * 0.215
            out = (side * math.cos(an) + up * math.sin(an))
            shelf_cap(b, p, out, 0.075 * s)
    return b


def shelf_cap(b, p, out, r):
    """A bracket mushroom growing out of the bark."""
    flat = V((out.x, out.y, 0)).normalized()
    M = Matrix.Translation(V(p) + flat * r * 0.35)
    b.lathe([(r * 0.35, -r * 0.30), (r * 1.0, -0.04 * r), (r * 0.98, r * 0.14), (r * 0.55, r * 0.46), (0, r * 0.52)], 8, ["linen_l", "#f3d9a4", "#e08a3a", "#c45f28"], M, squash=0.95, wob=0.05)


def board(b, M, L, tall, thick, way, tone, seed):
    """One finger board: a pointed plank, its edge chipped, held by two iron bolts."""
    r = random.Random(seed)
    h = tall / 2
    x0, x1 = -0.155, L
    o = [(x0, -h), (x0 * 0.4, -h * 0.97), (L * 0.42, -h * 1.02), (L * 0.80, -h), (L * 0.80 + 0.012, -h * 1.16), (x1, 0.0), (L * 0.80 + 0.006, h * 1.16), (L * 0.80, h), (L * 0.55, h * 0.98), (L * 0.52, h * 0.84), (L * 0.47, h * 1.0), (x0, h * 0.96), (x0 + 0.022, h * 0.3), (x0 - 0.008, -h * 0.2)]
    if way < 0:
        o = [(-x, z) for x, z in o]
    b.prism(o, thick, M, tone, ch=0.013, side="end_d")
    y = -thick / 2 - 0.0008
    for q in (0.42, -0.10, -0.52):                           # grain: long thin dark slivers
        s, e = r.uniform(0.02, 0.18) * L, r.uniform(0.45, 0.78) * L
        z = q * h
        pts = [(s, y, z), ((s + e) / 2, y, z - 0.0065), (e, y, z + 0.004), ((s + e) / 2, y, z + 0.0045)]
        if way < 0:
            pts = [(-a, bb, c) for a, bb, c in pts]
        b.raw(pts, [[0, 1, 2, 3]], mixp(tone, "bark_d", 0.55), 0, M)


BOARDS = ((0.03, -0.095, 2.02, 0.98, 0.245, 1, -8.0, "wood_l", 0.0), (0.0, 0.115, 1.66, 0.88, 0.235, -1, 7.0, "wood", 0.0), (0.0, -0.10, 1.295, 0.80, 0.245, 1, -30.0, "wood_l", 0.0))


def signpost():
    b = Build("signpost", 15)
    r = b.r
    zs, ws = (0.0, 0.3, 0.8, 1.4, 2.0, 2.36), (0.112, 0.097, 0.090, 0.088, 0.084, 0.082)
    rs = []
    for z, w in zip(zs, ws):
        q = [V((math.cos(math.radians(a)) * w * k, math.sin(math.radians(a)) * w * k, z)) for a, k in ((-60, 1.08), (-30, 1.08), (30, 1.08), (60, 1.08), (120, 1.08), (150, 1.08), (210, 1.08), (240, 1.08))]
        jx, jy = r.uniform(-0.007, 0.007), r.uniform(-0.007, 0.007)
        rs.append([p + V((jx, jy, 0)) for p in q])
    b.rings(rs, lambda i, k: mixp("wood", ("wood_l", "wood_d", "wood_red", "wood")[(i + k * 3) % 4], 0.35), caps=("wood_d", "end"))
    b.lathe([(0.128, 2.335), (0.132, 2.375), (0.0, 2.475)], 4, ["wood_d", "wood_l"], phase=0.5, wob=0.03)
    for x, y, z, L, tall, way, yaw, tone, roll in BOARDS:
        M = T(x, y, z, rz=yaw, ry=(1.6, -1.8, 2.4)[int(z * 3) % 3])
        board(b, M, L, tall, 0.060, way, tone, int(z * 10))
        for dz in (-0.060, 0.060):
            p = M @ V((0, -0.030, dz))
            nail(b, p, M.to_3x3() @ V((0, -1, 0)), 0.021, "iron_l")
    for z, n in ((1.47, 3), (0.50, 0)):                      # a turn of cord where two boards meet
        if n:
            b.cord([V((math.cos(t) * 0.104, math.sin(t) * 0.104, z + 0.030 * t / TAU)) for t in [k / 10 * TAU for k in range(10 * n + 1)]], 0.0155, n=10 * n + 1, turns=6)
    for a, d, s in ((-20, 0.15, 0.085), (70, 0.16, 0.10), (190, 0.16, 0.09), (255, 0.15, 0.07)):
        b.stone((math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d, 0.015), s, floor=-0.03, moss=0.7)
    b.box((0.012, 0.005, 0.24), T(0.018, -0.0875, 0.82, ry=3), "bark_d", ch=0.001)
    return b


def camp_table():
    b = Build("camp_table", 16)
    r = b.r
    for k in range(5):
        plank(b, (1.10, 0.212, 0.080), T(r.uniform(-0.012, 0.012), -0.436 + k * 0.218, 0.505, rz=r.uniform(-0.6, 0.6)), "wood", axis=0)
    for x in (-0.36, 0.36):
        b.box((0.085, 0.96, 0.060), T(x, 0, 0.458), "wood_d", ch=0.012, ends="end_d", axis=1)
        for y in (-1, 1):
            b.beam((x * 1.10, y * 0.43, 0.0), (x, y * 0.33, 0.43), 0.150, 0.130, "wood_red", ch=0.018, taper=(1.12, 1.12), wob=0.005)
        b.beam((x * 1.05, -0.44, 0.165), (x * 1.05, 0.44, 0.165), 0.065, 0.055, "wood_d", ch=0.010, ends="end")
        for y in (-0.436, 0.0, 0.436):
            nail(b, (x, y, 0.545), (0, 0, 1), 0.016)
    b.beam((-0.42, 0, 0.165), (0.42, 0, 0.165), 0.060, 0.050, "wood", ch=0.010, ends="end")
    # on it: a map half unrolled and weighted, a book with a ribbon, a mug, a candle stub, two dice
    b.box((0.40, 0.27, 0.006), T(0.09, -0.36, 0.549, rz=-9), "linen_l", ch=0.001)
    for s in (-1, 1):
        b.tube([V((0.09, -0.36, 0.566)) + T(rz=-9) @ V((s * 0.205, -0.14, 0)), V((0.09, -0.36, 0.566)) + T(rz=-9) @ V((s * 0.205, 0.14, 0))], 0.024, 8, "linen", caps=("linen_d", "linen_d"))
    with b.at(T(0.09, -0.36, 0.5525, rz=-9)):
        q = [(-0.14, -0.06), (-0.08, 0.03), (0.0, -0.01), (0.06, 0.07), (0.12, 0.04)]
        for p, w in zip(q, q[1:]):
            b.beam((*p, 0), (*V(p).lerp(V(w), 0.62), 0), 0.010, 0.002, "red_d", ch=0.0004)
        for a in (45, -45):
            b.box((0.045, 0.010, 0.002), T(0.12, 0.04, 0.001, rz=a), "red", ch=0.0004)
    with b.at(T(0.14, 0.12, 0.545, rz=18)):
        b.box((0.215, 0.165, 0.012), T(0, 0, 0.008), "#5b2a56", ch=0.003)
        b.box((0.200, 0.150, 0.042), T(0.004, 0, 0.034), "linen_l", ch=0.003)
        b.box((0.215, 0.165, 0.012), T(0, 0, 0.060), "#743a6d", ch=0.003)
        b.box((0.018, 0.165, 0.060), T(-0.106, 0, 0.034), "#5b2a56", ch=0.005)
        for x in (-0.09, 0.09):
            for y in (-0.066, 0.066):
                b.box((0.028, 0.028, 0.006), T(x, y, 0.067), "brass", ch=0.002)
        b.ball((0, 0, 0.066), (0.026, 0.026, 0.012), 1, "brass")
        b.box((0.012, 0.05, 0.003), T(0.05, -0.10, 0.030, rx=20), "red", ch=0.001)
    with b.at(T(-0.24, -0.16, 0.545)):
        b.lathe([(0.052, 0), (0.056, 0.05), (0.052, 0.105)], 8, lambda i, k: "wood_l" if k % 2 else "wood", close=(True, False))
        b.lathe([(0.052, 0.105), (0.041, 0.104), (0.040, 0.088)], 8, ["end", "wood_d"], close=(False, False))
        b.lathe([(0.0, 0.112), (0.040, 0.098)], 8, "linen_l", close=(False, False), wob=0.10)
        for z in (0.016, 0.082):
            b.lathe([(0.058, z), (0.058, z + 0.013)], 8, "iron_l")
        b.tube(curve([(-0.050, 0, 0.085), (-0.092, 0, 0.072), (-0.092, 0, 0.030), (-0.050, 0, 0.018)], 6), 0.010, 5, "wood")
    with b.at(T(-0.33, 0.20, 0.545)):
        b.lathe([(0.055, 0), (0.060, 0.012), (0.030, 0.016)], 8, "brass_d")
        b.lathe([(0.026, 0.012), (0.027, 0.070), (0.014, 0.076)], 7, "wax", wob=0.05)
        b.tube([(0.024, 0, 0.066), (0.030, 0, 0.035)], [0.007, 0.009], 5, "wax")
        b.tube([(0, 0, 0.07), (0.002, 0, 0.088)], [0.003, 0.002], 4, "ink")
    for x, y, c, s in ((-0.06, 0.02, "red", 14), (-0.02, 0.085, "#3f7d8c", 50)):
        b.box((0.034, 0.034, 0.034), T(x, y, 0.563, rz=s), (c if c[0] == "#" else k2.PAINTS[c][0], 0.6), ch=0.005)
    return b


def toadstool(b, M, tall, wide, lean=0.0, red=("#d2331f", "#ea5230", "#9d2318"), sides=10):
    """A red cap with raised white scales, gills under it and a ring on its stem."""
    with b.at(M):
        b.tube([(0, 0, -0.01), (lean * 0.3, 0, tall * 0.35), (lean, 0, tall * 0.80)], [wide * 0.36, wide * 0.26, wide * 0.22], 7, ["linen_l", "petal"], close=(True, False))
        c = T(lean, 0, tall * 0.60, ry=lean * 200)
        with b.at(c):
            b.lathe([(wide * 0.30, tall * 0.02), (wide * 0.34, -tall * 0.05), (wide * 0.22, tall * 0.05)], 7, "petal", close=(False, False))
            z = tall * 0.13
            b.rings([[V((math.cos(k / sides * TAU) * q, math.sin(k / sides * TAU) * q, z + h)) for k in range(sides)] for q, h in ((wide * 0.24, 0.018), (wide * 0.98, 0.0))], lambda i, k: "petal_s" if k % 2 else "linen", (False, False))
            prof = [(wide * 0.98, z), (wide * 1.02, z + wide * 0.14), (wide * 0.86, z + wide * 0.46), (wide * 0.50, z + wide * 0.74), (0.0, z + wide * 0.86)]
            b.lathe(prof, sides, lambda i, k: (red[2], red[0], red[0] if k % 2 else red[1], red[1])[i], wob=0.03, close=(False, False))
            for k in range(8):
                a, q = k * 2.4, (0.30, 0.62, 0.80)[k % 3]
                h = z + wide * (0.86 - 0.62 * q ** 2.2)
                n = V((math.cos(a) * q, math.sin(a) * q, 0.9)).normalized()
                p = V((math.cos(a) * wide * q, math.sin(a) * wide * q, h))
                s = wide * (0.13 if k % 2 else 0.095)
                b.lathe([(s, -s * 0.2), (s * 0.7, s * 0.45), (0, s * 0.55)], 5, "petal", along(p, p + n), wob=0.12)


def mushroom():
    b = Build("mushroom", 17)
    toadstool(b, T(0, 0, 0), 0.20, 0.135)
    toadstool(b, T(0.155, -0.055, 0, ry=8), 0.125, 0.082, 0.010)
    toadstool(b, T(-0.105, -0.075, 0, ry=-10), 0.075, 0.045, 0.0)
    return b


def path_stones():
    b = Build("path_stones", 18)
    r = b.r
    prof = []
    n = 18
    rim = [V((math.cos(k / n * TAU) * 1.20 * r.uniform(0.88, 1.03), math.sin(k / n * TAU) * 0.50 * r.uniform(0.82, 1.05), 0)) for k in range(n)]
    b.rings([[p + V((0, 0, -0.10)) for p in rim], [p * 0.93 + V((0, 0, 0.012)) for p in rim], [p * 0.55 + V((0, 0, 0.024 + r.uniform(-0.006, 0.006))) for p in rim]], ["path", "path_l"], (False, True), caps=("path", "path_l"))
    for x, y, w, d, yaw in ((-0.72, 0.05, 0.30, 0.22, 10), (-0.20, -0.16, 0.25, 0.19, -20), (0.14, 0.18, 0.20, 0.16, 40), (0.55, -0.02, 0.29, 0.21, 5), (0.93, 0.13, 0.15, 0.12, 70)):
        m = 7                                                # flagstones: a worn flat top, a bevelled lip
        out = [V((math.cos(k / m * TAU) * w * r.uniform(0.82, 1.08), math.sin(k / m * TAU) * d * r.uniform(0.82, 1.08), 0)) for k in range(m)]
        h = r.uniform(0.085, 0.115)
        with b.at(T(x, y, 0, rz=yaw, rx=r.uniform(-3, 3), ry=r.uniform(-3, 3))):
            b.rings([[p * 1.03 + V((0, 0, -0.04)) for p in out], [p + V((0, 0, h * 0.62)) for p in out], [p * 0.86 + V((0, 0, h)) for p in out]], ["stone_d", "stone_l"], (False, True), edge=[0, 1.0], caps=("stone", r.choice(("stone", "stone_w"))))
            b.raw([(-w * 0.5, 0.01, h + 0.001), (0.0, -0.016, h + 0.001), (w * 0.42, d * 0.3, h + 0.001), (0.01, 0.004, h + 0.001)], [[0, 1, 2, 3]], "stone_d")
    for k in range(9):
        a, q = r.uniform(0, TAU), r.uniform(0.5, 0.95)
        b.stone((math.cos(a) * 1.05 * q, math.sin(a) * 0.42 * q, 0.03), r.uniform(0.025, 0.045), n=9)
    for k in range(7):
        a = r.uniform(0, TAU)
        b.blade((math.cos(a) * 1.08, math.sin(a) * 0.45, 0.0), (math.cos(a), math.sin(a), 0), 0.5, r.uniform(0.09, 0.15), 0.016, seg=2)
    return b


def rubble():
    b = Build("rubble", 19)
    r = b.r
    pts = []
    for i in range(26):
        w = 1 - 2 * (i + 0.5) / 26
        a = i * 2.39996 + r.uniform(-0.3, 0.3)
        q = math.sqrt(1 - w * w)
        k = r.uniform(0.80, 1.05)
        pts.append(V((math.cos(a) * q * 0.38, math.sin(a) * q * 0.42, w * (0.40 if w < 0 else 0.33) - 0.02)) * k)
    top = 0.17
    pts = [V((p.x, p.y, min(p.z, top + 0.02 * math.sin(p.x * 20)))) for p in pts]
    b.hull(pts, "rock", None, lambda n, c: "earth" if n.z > 0.75 else "earth_d" if n.z > 0.45 else ("rock_d", mixp("rock_d", "earth_d", 0.5))[r.randrange(2)] if n.z < -0.3 else ("rock", "rock_l", mixp("rock", "earth", 0.5))[r.randrange(3)], flat=0.20)
    for k in range(4):                                       # broken corners, and moss that came away with it
        a = r.uniform(0, TAU)
        b.stone((math.cos(a) * 0.30, math.sin(a) * 0.32, r.uniform(-0.12, 0.10)), r.uniform(0.09, 0.13), "rock", "rock_l", "rock_d", n=12)
    b.hull([V((math.cos(t) * 0.17 + 0.04, math.sin(t) * 0.15, top + 0.004 - 0.02 * (k % 2))) for k, t in enumerate([q / 7 * TAU for q in range(7)])] + [V((0.04, 0, top + 0.045))], "moss", None, lambda n, c: "moss_l" if n.x > 0 else "moss")
    b.stone((0.34, 0.14, -0.40), 0.055, "earth", "rock", "earth_d", n=10)
    return b


# ---------------------------------------------------------------- the items
OPT = dict(rope=dict(ao=0.30, edge=0.40), glow=dict(ao=0.62, reach=0.18, rise=0.10))


def stand(maker, key, **kw):
    b = maker
    c = rv.coll("v2_props", rv.coll("review_v2"))
    old = bpy.data.objects.get("v2_" + key)
    if old:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    o = b.finish(c, name="v2_" + key, **kw)
    o["tris"] = b.tris()
    rv.settle([o])
    return o


def tube_now(name, pts, r=0.030):
    """Today's rope along another line: its five plain sides, its one brown."""
    b = Build(name)
    b.tube(curve(pts, 30), r, 5, "#ce9a5a")
    return stand(b, "now_" + name, ao=0, edge=0, rise=0, jitter=0.05)


def now(slot, *skip):
    return [o for o in rv.shipped(slot) if o.type == "MESH" and not any(o["part"].startswith(s) for s in skip)]


def box_of(lo, hi, n=2):
    """Corner points of a box in the studio: something to frame."""
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float) + np.array(rv.HOME)


def H1():
    pts = rope_tied_line()
    t, s, c, k = stand(rope_taut(), "rope_taut", **OPT["rope"]), stand(rope_slack(), "rope_slack", **OPT["rope"]), stand(rope_coil(), "rope_coil", **OPT["rope"]), stand(rope_keyed("tied"), "rope_tied", reach=0.12, **OPT["rope"])
    n1 = tube_now("taut", [(-0.8, 0, 0.10), (0, 0, 0.075), (0.72, 0, 0.10)])
    n2 = tube_now("slack", [(-0.75, 0, 0.36), (-0.52, 0.02, 0.15), (-0.28, 0.02, 0.05), (0.0, -0.10, 0.04), (0.22, 0.03, 0.04), (0.42, 0.12, 0.07), (0.72, 0.0, 0.22)])
    b = Build("coil")
    b.tube(coil_pts(), 0.030, 5, "#ce9a5a")
    n3 = stand(b, "now_coil", ao=0, edge=0, rise=0, jitter=0.05)
    text = "A laid rope of three strands with a dark groove between them, a fifth thicker, a thread whipping and a frayed end. The hitch at the signpost is a real turn over the line with its tail. It runs along the same three lines as today's, so it can be keyed the same way."
    rv.pair("H1", "Rope: taut", text, [n1], [t], (("taut", dict(az=-15, el=22, size=(640, 300), focus=box_of((0.0, -0.05, 0.02), (0.78, 0.05, 0.16)))),), group="H")
    rv.pair("H1", "Rope", text, [n2], [s], (("slack", dict(az=-15, el=28, size=(640, 380))),), fresh=False)
    rv.pair("H1", "Rope", text, [n3], [c], (("coil", dict(az=-15, el=34)),), fresh=False)
    post = bpy.data.objects.get("v2_signpost") or stand(signpost(), "signpost")
    rope_now = now("rope__a")
    keys = rope_now[0].data.shape_keys.key_blocks
    was = [k_.value for k_ in keys]
    keys["haul"].value, keys["tied"].value = 0, 1
    old = post.location.copy()
    for o in now("signpost__a"):
        pass
    top = [o for o in rv.shipped("signpost__a") if o.parent == bpy.data.objects["rv_home"]]
    at = V((-2.4, -0.3, 0.126))
    save_ = [o.location.copy() for o in top]
    for o in top:
        o.location = o.location + at
    post.location = at
    bpy.context.view_layer.update()
    rv.pair("H1", "Rope", text, now("signpost__a") + rope_now, [post, k], (("tied at the signpost", dict(az=20, el=18, focus=box_of((-2.75, -0.75, 0.45), (-1.95, -0.05, 1.12)))),),
            fresh=False, tb=716, ta=rv.tris([k]))
    for o, l in zip(top, save_):
        o.location = l
    post.location = old
    for k_, w in zip(keys, was):
        k_.value = w
    bpy.context.view_layer.update()


def H2():
    a = {s: stand(campfire(s), "campfire_" + s, **OPT["glow"]) for s in ("day", "rain", "snow")}
    text = "Eleven chipped stones with soot and pebbles between them, eight logs charred and glowing where they meet, an ember bed, and nine layered tongues of flame that go from white at the foot to red at the tip. In rain it sinks to low flames with steam and wet stones, in snow to embers with snow on the ring."
    n = now("campfire__a")
    rv.pair("H2", "Campfire", text, n, [a["day"]], (("day", dict(az=-25, el=20)),), group="H", story=False)
    night(True)
    rv.pair("H2", "Campfire", text, n, [a["day"]], (("night (the light on the ground is the page's, not shown)", dict(az=-25, el=20)),), fresh=False)
    night(False)
    fl = [o for o in n if o["part"].startswith("flame")]
    keep = [(o, o.scale.copy()) for o in fl]
    for o in fl:
        o.scale = o.scale * 0.55
    bpy.context.view_layer.update()
    rv.pair("H2", "Campfire", text, n, [a["rain"]], (("in rain (today the flames only shrink)", dict(az=-25, el=20)),), fresh=False)
    rv.pair("H2", "Campfire", text, n, [a["snow"]], (("embers in snow", dict(az=-25, el=20)),), fresh=False, ta=rv.tris([a["day"]]))
    for o, s in keep:
        o.scale = s
    bpy.context.view_layer.update()


def night(on):
    k, f = bpy.data.objects["rv_key"].data, bpy.data.objects["rv_fill"].data
    if on:
        rv.sky(("#3f5a9c", "#1d222d", 1.30))
        k.color, k.energy = rv.lin("#a9c2ff"), 0.656
    else:
        rv.sky(rv.HEMI)
        k.color, k.energy = rv.lin(rv.SUNS[0][1]), rv.SUNS[0][2]
    f.energy = 0.6


def H3():
    global PEGS
    PEGS = _pegs()
    o = {n: stand(lantern_post(lit, door), "lantern_" + n, reach=0.30, ao=0.5) for n, lit, door in (("unlit", False, 0), ("lit", True, 0), ("open", True, 105))}
    text = "The post is hewn, with worn corners, iron bands, a pointed cap and stones at its foot; the pegs are lashed on where he climbs today. The lantern has a real frame, a tin roof with a chimney, panes with cross bars, a candle inside and a chain."
    n = now("lantern_post__a")
    pane = [x for x in n if x["part"] == "lantern_pane"]
    rv.pair("H3", "Lantern post", text, n, [o["unlit"]], (("whole", dict(az=-28, el=8)),), group="H")
    close = box_of((0.55, -0.22, 1.76), (1.0, 0.22, 2.56))
    rv.pair("H3", "Lantern post", text, n, [o["lit"]], (("lit", dict(az=-28, el=6, focus=close)),), fresh=False)
    rv.pair("H3", "Lantern post", text, n, [o["open"]], (("door open (new)", dict(az=-28, el=6, focus=close)),), fresh=False)


def H4():
    o = {s: stand(sack(s), "sack_" + s, ao=0.55) for s in ("full", "bulging", "empty")}
    text = "Lumpy cloth with folds drawn into the neck, a sewn patch and seam, a cord wound twice and tied in a bow, a dark open mouth. Bulging shows bones pushing from inside just before they come out; empty is slumped flat."
    n = now("sack__a")
    v = dict(az=-28, el=20)
    rv.pair("H4", "Sack", text, n, [o["full"]], (("full", v), ("neck", dict(az=35, el=12))), group="H")
    rv.pair("H4", "Sack", text, n, [o["bulging"]], (("bulging (new)", v),), fresh=False)
    keep = [(x, x.scale.copy()) for x in n]
    rv.pair("H4", "Sack", text, n, [o["empty"]], (("empty (today it keeps its shape)", v),), fresh=False, ta=rv.tris([o["full"]]))


def H5():
    o = {k: stand(cloud(k), "cloud_" + k, ao=0.26, edge=0.10, rise=0.03, jitter=0.02, cool=(0.80, 0.80, 1.0), lit=True) for k in ("a", "b", "storm")}
    text = "More and smaller puffs with a flat belly, white on top and lilac beneath instead of one beige, with a little light of their own (the page can do this with an emissive). The storm cloud is its own model, taller, blue-grey, its belly sagging where the rain leaves it."
    v = (("", dict(az=-12, el=8, size=(640, 400))),)
    rv.pair("H5", "Clouds", text, now("cloud__a"), [o["a"]], (("a", v[0][1]),), group="H", ta=rv.tris([o["a"]]))
    rv.pair("H5", "Clouds", text, now("cloud__b"), [o["b"]], (("b", v[0][1]),), fresh=False)
    n = now("cloud__a")
    grey = bpy.data.materials.get("rv1_storm") or bpy.data.materials.new("rv1_storm")
    grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rv.lin("#6d7183"), 1)
    keep = [(s, s.material) for x in n for s in x.material_slots]
    for s, _ in keep:
        s.material = grey
    rv.pair("H5", "Clouds", text, n, [o["storm"]], (("storm (today: cloud a in grey)", v[0][1]),), fresh=False, tb=156 + 94, ta=sum(rv.tris([x]) for x in o.values()))
    for s, m in keep:
        s.material = m


def H6():
    rv.pair("H6", "Taper", "A turned stick with a cord grip and a brass collar, wax that has run down in drips, and a two-part flame.", now("taper__a"), [stand(taper(), "taper", ao=0.45)],
            (("", dict(az=-25, el=10)), ("tip", dict(az=-25, el=10, focus=box_of((-0.05, -0.05, 0.20), (0.05, 0.05, 0.46))))), group="H")


def H7():
    rv.pair("H7", "The d20", "Same body, same numerals, same resting points, so the throw is untouched. The faces vary in red, the bevels catch the light in copper, and the numerals are bright inlaid gold. This one is paint, not new shape.", now("d20__c"), [stand(d20(), "d20", ao=0.10, edge=0.0, rise=0.10, jitter=0.03)],
            (("", dict(az=-20, el=22)),), group="H", size=(560, 560))


CAMP = dict(
    C1=("Anvil", "anvil__a", lambda: anvil(), "A footed, waisted anvil with a steel face, step, horn and hammer scars, on a flared stump with an iron hoop and growth rings. The axe beside it has a bright edge and a leather grip.", dict(az=-28, el=20), axe),
    C2=("Banner", "banner__a", banner, "Cloth with real folds, a gold hem, loops over the bar and a stitched die for its device; a turned brass finial and stones at the foot.", dict(az=-20, el=6), None),
    C3=("Barrel", "barrel__a", barrel, "Built stave by stave with gaps and different tones, four riveted hoops, a boarded lid with a bung, and a brass tap.", dict(az=-28, el=26), None),
    C4=("Bench", "bench__a", bench, "Split boards with end grain, splayed legs pegged through the seat, cross pieces and a stretcher.", dict(az=-28, el=22), None),
    C5=("Chest", "chest__a", chest, "Boarded walls, a round lid with a board to each facet, iron straps with steel rivets, a brass lock plate and ring handles.", dict(az=-30, el=22), None),
    C6=("Crate", "crate__a", crate, "Today's reads as grey stone. This is all wood: boards behind a nailed frame, a brace each side, a slatted top.", dict(az=-30, el=24), None),
    C7=("Seat log", "seat_log__a", seat_log, "Ridged bark, sawn ends with rings and a split, two cut branches and moss along the top.", dict(az=28, el=20), None),
    C8=("Signpost", "signpost__a", signpost, "Boards with chipped edges, end grain and dark grain lines, iron bolts, a turn of cord, mossy stones at the foot. No lettering.", dict(az=-14, el=6), None),
    C9=("Camp table", "table__a", camp_table, "Five split boards on a pegged trestle. On it a map with a route and a cross, a clasped book, a mug of ale, a candle stub and two dice.", dict(az=-28, el=26), None),
    C10=("Mushrooms", "mushroom__a", mushroom, "Caps with raised scales, gills and a ring on the stem, and a third small one.", dict(az=-20, el=14), None),
    C11=("Path stones", "path_stones__a", path_stones, "Flagstones with worn tops, bevelled lips and cracks, pebbles and grass at the edge of the trodden earth.", dict(az=-10, el=30, size=(640, 400)), None),
    C12=("Rubble", "rubble__a", rubble, "The floating chunks were 16 triangles of one brown. Now split rock and earth with broken corners, a patch of moss and a chip that hangs beside it.", dict(az=-20, el=10), None),
)


def camp(i):
    title, slot, make, text, view, more = CAMP[i]
    objs = [stand(make(), slot.split("__")[0], ao=0.30 if i == "C10" else 0.50)]
    if more:
        objs.append(stand(more(), slot.split("__")[0] + "_2", ao=0.5))
    rv.pair(i, title, text, now(slot), objs, (("", view),), group="C")


if __name__ == "__main__" or os.environ.get("GG_RUN") == "props":
    os.environ["GG_RUN"] = ""
    import importlib
    importlib.reload(k2)
    importlib.reload(rv)
    for name in ("T", "TAU", "Build", "along", "curve", "mixp"):
        globals()[name] = getattr(k2, name)
    ids = os.environ.get("GG_IDS", "").split()
    with rv.studio():
        for i in ids:
            globals()[i]() if i[0] == "H" else camp(i)
    rv.look_sheet(ids, os.path.join(rv.WORK, os.environ.get("GG_SHEET", "props") + ".jpg"), cell=int(os.environ.get("GG_CELL", "300")), cols=3, max_views=6)
