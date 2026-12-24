"""The proposed goblin: the same figure on the same skeleton, remodelled part by part.

    node live.mjs run goblin_v2.py GG_RUN=goblin GG_STEPS="build shots"

He is built in the rig's own units (about 2.2 tall) at rest and scaled to metres at the end. The round forms (head,
trunk, hood, mantle) come from goblin_lp's own way of fusing balls and cutting them down, with more forms and more
facets; everything crisp is built by hand here. The rig is a copy of the shipped one with bones added to it:

    fingers.l/.r  fingertips.l/.r  thumb.l/.r      the grip
    eye.l/.r  brow.l/.r                            the look
    hood_tail.1/.2  mantle.l  mantle.r  mantle.b   what swings
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import goblin_lp as gl  # noqa: E402
import kit_v2 as k2  # noqa: E402
import review as rv  # noqa: E402

gm = gl.gm
V = Vector
TAU = math.tau
SCALE = 0.5021

k2.PAINTS.update({
    "g_skin": ("#8db23a", 0.12), "g_hi": ("#bfd65c", 0.14), "g_lo": ("#5b8230", 0.08), "g_deep": ("#3d5a26", 0.05), "g_warm": ("#d18d4c", 0.14), "g_lip": ("#6d7f36", 0.12), "g_socket": ("#37491f", 0.0), "g_mouth": ("#3a151a", 0.1), "g_gum": ("#9b4a48", 0.2),
    "g_ear": ("#d98f74", 0.08), "g_ear_d": ("#a35d4d", 0.05), "tooth": ("#f6ecc9", 0.35), "claw": ("#3a2c26", 0.35), "g_brow": ("#2e2a1c", 0.0),
    "eye_w": ("#fff0a6", 0.6), "iris": ("#f08a17", 0.6), "pupil": ("#140d0a", 0.7), "glint": ("#ffffff", 0.6),
    "hood": ("#b9532b", 0.02), "hood_l": ("#d97e45", 0.02), "hood_d": ("#7c3520", 0.0), "trim": ("#ecc27a", 0.02), "lining": ("#3e2320", 0.0),
    "jerkin": ("#5f3b27", 0.32), "jerkin_l": ("#7d5236", 0.34), "jerkin_d": ("#402619", 0.28), "breeches": ("#b19a6c", 0.0), "breeches_d": ("#83704c", 0.0), "breeches_l": ("#c9b487", 0.0),
    "wrap": ("#efdcab", 0.0), "wrap_d": ("#bfa877", 0.0), "bracer": ("#8a5230", 0.34), "belt": ("#3b241a", 0.42),
})
HP = dict(skin="g_skin", socket="g_socket", mouth="g_mouth", hood="hood", lining="lining")


class Temp:
    """What goblin_lp's helpers leave in the scene while they work is taken away again at the end."""
    def __enter__(self):
        self.had = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        for o in [o for o in bpy.data.objects if o not in self.had]:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if isinstance(me, bpy.types.Mesh) and me.users == 0:
                bpy.data.meshes.remove(me)


def tree_of(o):
    me = o.data
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def round_at(tree, c, a, z, far=1.2):
    """Where a surface is, seen from outside along the direction a round the axis c at height z. (point, normal)"""
    d = V((math.sin(a), -math.cos(a), 0))
    o = V((c[0], c[1], z)) + d * far
    for up in (0, 0.03, 0.06, 0.09, -0.03, -0.06):         # past a cut edge: take the form just above or below it
        p, n, _, _ = tree.ray_cast(o + V((0, 0, up)), -d, far)
        if p is not None:
            return p - V((0, 0, up)), n
    return V((c[0], c[1], z)) + d * 0.12, d


def girdle(b, tree, z0, z1, n, out, paint, c=(0, 0), a0=0.0, a1=TAU, thick=0.014, edge=0.8, lift=None, far=1.2):
    """A strap round a form between two heights, standing `out` off it, with its own thickness."""
    m = n if a1 - a0 > TAU - 0.01 else n + 1
    rows = []
    for zz in (z0, z1):
        row = []
        for k in range(m):
            a = a0 + (a1 - a0) * k / n
            z = zz + (lift(a) if lift else 0)
            p, _ = round_at(tree, c, a, z, far)
            d = V((math.sin(a), -math.cos(a), 0))
            row.append((p + d * out, p + d * (out - thick)))
        rows.append(row)
    lo, hi = rows
    vs = [q for row in (lo, hi) for pt in row for q in pt]
    L = lambda k, j: (k % m) * 2 + j                                                          # noqa: E731
    H = lambda k, j: 2 * m + (k % m) * 2 + j                                                  # noqa: E731
    fs, es = [], []
    for k in range(n):
        fs += [[L(k, 0), L(k + 1, 0), H(k + 1, 0), H(k, 0)], [H(k, 0), H(k + 1, 0), H(k + 1, 1), H(k, 1)], [L(k, 1), L(k + 1, 1), L(k + 1, 0), L(k, 0)]]
        es += [0, edge, edge * 0.4]
    b.raw(vs, fs, paint if not callable(paint) else [paint(k // 3) for k in range(len(fs))], es)


def buckle(b, M, w=0.115, h=0.105, paint="brass", tongue=True):
    t = w * 0.17
    b.box((w, 0.026, t), M @ k2.T(0, 0, h / 2 - t / 2), paint, ch=0.006)
    b.box((w, 0.026, t), M @ k2.T(0, 0, -h / 2 + t / 2), paint, ch=0.006)
    for s in (-1, 1):
        b.box((t, 0.024, h - t), M @ k2.T(s * (w / 2 - t / 2), 0, 0), paint, ch=0.006)
    if tongue:
        b.box((w * 0.62, 0.016, t * 0.6), M @ k2.T(w * 0.10, -0.014, 0, rz=-5), "gold", ch=0.004)


def facing(p, n):
    """A matrix at p whose -Y looks along n and whose Z is up as near as can be."""
    y = -V(n).normalized()
    z = V((0, 0, 1)) - y * y.z
    z = z.normalized() if z.length > 1e-3 else V((0, 1, 0))
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = p
    return m


# ---------------------------------------------------------------- the head, in its own units
def head(b):
    PL = gl.PLACE
    EY, ER = V((0.114, -0.200, 0.020)), 0.074
    tilt = Matrix.Rotation(math.radians(16), 3, "X")
    bm = bmesh.new()
    B_ = lambda at, r, t=None, seg=16: gm._ball(bm, at, r, t, seg=seg) if t else gm._ball(bm, at, r, seg=seg)       # noqa: E731
    B_((0, 0.045, 0.065), (0.245, 0.265, 0.195), tilt, 28)
    B_((0, -0.10, -0.04), (0.188, 0.168, 0.168), None, 24)
    B_((0, -0.075, -0.180), (0.180, 0.160, 0.100), None, 24)
    B_((0, -0.160, -0.160), (0.135, 0.100, 0.075), None, 20)
    B_((0, -0.236, -0.268), (0.066, 0.066, 0.052), None, 16)                       # chin, jutting
    B_((0, -0.250, -0.238), (0.094, 0.030, 0.020), None, 14)                       # lower lip
    B_((0, 0.03, -0.27), (0.100, 0.100, 0.140), None, 16)
    for s in (-1, 1):
        B_((s * 0.158, 0.0, -0.152), 0.074)
        B_((s * 0.166, -0.168, -0.052), (0.070, 0.056, 0.042))                     # cheekbone, higher and sharper
        B_((s * 0.120, -0.222, -0.118), (0.036, 0.034, 0.052), Matrix.Rotation(math.radians(s * 28), 3, "Y"), 12)      # the fold from nose to mouth
        brow = Matrix.Rotation(math.radians(-s * 14), 3, "Y")
        B_((s * 0.108, -0.240, 0.104), (0.116, 0.056, 0.034), brow, 18)
        B_((s * 0.178, -0.196, 0.078), (0.048, 0.044, 0.032), None, 12)
        B_((s * 0.066, -0.300, -0.092), (0.047, 0.050, 0.036), None, 14)
        B_((s * 0.215, 0.03, 0.03), (0.050, 0.060, 0.075), None, 12)
        B_((s * 0.112, -0.246, -0.052), (0.060, 0.026, 0.016), Matrix.Rotation(math.radians(s * 12), 3, "Y"), 12)      # the bag under the eye
    B_((0, -0.250, 0.076), 0.040, None, 14)
    B_((0.030, -0.268, 0.128), (0.012, 0.018, 0.034), None, 8)                     # two furrows between the brows
    B_((-0.030, -0.268, 0.128), (0.012, 0.018, 0.034), None, 8)
    gl.chain(bm, [((0, -0.258, 0.026), 0.048), ((0, -0.318, -0.030), 0.054), ((0, -0.352, -0.056), 0.060), ((0, -0.384, -0.092), 0.050), ((0, -0.408, -0.138), 0.027)])
    skull = gl.lowpoly("v2_skull", bm, 1240, voxel=0.0080, soften=2)
    for s in (-1, 1):
        gl.carve(skull, gl.ball("cut", (s * EY.x, EY.y - 0.040, EY.z), ER + 0.012, 2), "socket")
    us = [-1 + i / 6 for i in range(13)]
    verts, faces = [], []
    for u in us:
        p, h = gl.mouth_line(u)
        h *= 1.15
        out = V((p.x * 0.12, -1, 0)).normalized()
        verts += [p + out * 0.07 + V((0, 0, h)), p + out * 0.07 - V((0, 0, h)), p - out * 0.075 - V((0, 0, h * 1.6)), p - out * 0.075 + V((0, 0, h * 1.6))]
    for i in range(len(us) - 1):
        a, c = i * 4, i * 4 + 4
        faces += [[a + k, a + (k + 1) % 4, c + (k + 1) % 4, c + k] for k in range(4)]
    faces += [[0, 1, 2, 3][::-1], [len(verts) - 4 + k for k in range(4)]]
    gl.carve(skull, gl.mesh("cut", verts, faces, ["mouth"] * len(faces)), "mouth")

    spots = [((0, -0.41, -0.10), 0.13, "g_warm", 0.80), ((0.17, -0.18, -0.06), 0.085, "g_warm", 0.40), ((-0.17, -0.18, -0.06), 0.085, "g_warm", 0.40), ((0, 0.0, 0.26), 0.30, "g_hi", 0.5),
             ((0, -0.27, -0.27), 0.09, "g_hi", 0.45), ((0, -0.20, -0.20), 0.10, "g_lip", 0.5), ((0, 0.05, -0.36), 0.20, "g_lo", 0.8), ((0.11, -0.25, -0.04), 0.05, "g_lo", 0.65), ((-0.11, -0.25, -0.04), 0.05, "g_lo", 0.65), ((0, -0.27, 0.12), 0.05, "g_lo", 0.5)]
    r = random.Random(3)
    freckle = [V((s * r.uniform(0.06, 0.19), -0.25, r.uniform(-0.09, -0.02))) for s in (-1, 1) for _ in range(5)]

    def tone(c, n, name, own):
        nm = name.replace("lp_", "")
        if nm in ("socket", "mouth"):
            return HP[nm]
        q = "g_skin"
        for at, rad, col, k in spots:
            t = k * gl.smooth(1 - (c - V(at)).length / rad)
            if t > 0.02:
                q = k2.mixp(q if isinstance(q, (str, tuple)) else q, col, t)
        if n.z < -0.45:
            q = k2.mixp(q, "g_lo", 0.55)
        return q
    b.at(PL, "head")
    b.take(skull, tone, Matrix.Identity(4))
    for at, rr in (((0.036, -0.395, -0.060), 0.011), ((-0.160, -0.215, -0.095), 0.013), ((-0.142, -0.226, -0.112), 0.008), ((0.075, -0.283, -0.262), 0.010)):     # warts
        b.ball(at, rr, 1, "g_warm")
    # ears: goblin_lp's leaf, repainted in three values, with a tuft at the root
    for s, side in ((1, "l"), (-1, "r")):
        e = gl.ear(s)
        ear_paint = {"skin": "g_skin", "skin_lo": "g_lo", "ear_in": "g_ear", "ear_lo": "g_ear_d"}
        b.take(e, lambda c, n, name, own: k2.mixp(ear_paint[name.replace("lp_", "")], "g_hi" if name.endswith("skin") else "g_ear_d", min(1.0, max(0.0, (abs(c.x) - 0.42) / 0.30)) * 0.6), Matrix.Identity(4), bone="EAR" + side)
        for k in range(3):                                   # veins, let into the cup as dark slivers
            t0, t1 = 0.10 + 0.12 * k, 0.34 + 0.13 * k
            (m0, a0, k0), (m1, a1, k1) = gl.ear_frame(s, t0), gl.ear_frame(s, t1)
            up = 0.20 - 0.22 * k
            p0, p1 = m0 + k0 * (0.004 + 0.050 * (1 - t0) - 0.006), m1 + a1 * gl.ear_half(t1) * up * 1.6 + k1 * (0.004 + 0.050 * (1 - t1)) * 0.55
            b.bone = "EAR" + side
            b.tube([p0, p0.lerp(p1, 0.5) - k0 * 0.004, p1 - k1 * 0.004], [0.006, 0.005, 0], 3, "g_ear_d")
            b.bone = "head"
    # a brass ring and a bone stud through the bitten ear, a ring in the other
    for s, t, big in ((1, 0.36, 0.040), (1, 0.50, 0.026), (-1, 0.24, 0.030)):
        mid, across, back = gl.ear_frame(s, t)
        c = mid - across * gl.ear_half(t) * 1.02 + back * 0.012
        o = gl.ring("ring", c, (0.3 * s, 1, 0.1), big, 0.010, "brass", n=9, sides=5)
        b.take(o, "gold", Matrix.Identity(4), bone="EAR" + ("l" if s > 0 else "r"))
    mid, across, back = gl.ear_frame(1, 0.70)
    b.bone = "EARl"
    b.tube([mid - back * 0.035, mid + back * 0.045], [0.011, 0.007], 5, "tooth")
    b.bone = "head"
    # eyes: big and pale, an orange ring, a large pupil, a glint on the lit side
    for s, side in ((1, "l"), (-1, "r")):
        c = V((s * EY.x, EY.y, EY.z))
        gaze = V((-s * 0.06, -1, -0.03)).normalized()
        q = V((0, 0, 1)).rotation_difference(gaze).to_matrix().to_4x4()
        b.bone = "eye." + side
        rings = []
        for ang, prot in ((0, 1.0), (22, 1.0), (24, 1.012), (37, 1.0), (60, 1.0), (90, 1.0), (125, 1.0)):
            a = math.radians(ang)
            rings.append([V((0, 0, ER))] if ang == 0 else [V((math.cos(k / 10 * TAU) * math.sin(a), math.sin(k / 10 * TAU) * math.sin(a), math.cos(a))) * ER * prot for k in range(10)])
        b.rings([r_ for r_ in reversed(rings)], ["eye_w", "eye_w", "eye_w", "iris", "iris", "pupil"], (False, False), M=Matrix.Translation(c) @ q)
        g = (gaze + V((-0.24, 0, 0.30))).normalized()
        b.lathe([(ER * 0.20, 0), (0, ER * 0.05)], 5, "glint", k2.along(c + g * ER * 1.0, c + g * 2))
        # the lid: a heavy cap that turns about the eye, a crease along its edge, and a smaller lower lid
        b.bone = "lid." + side
        over = V((s * 0.26, 0.10, 1)).normalized()
        R = V((0, 0, 1)).rotation_difference(over).to_matrix().to_4x4()
        rs = [[V((math.cos(k / 12 * TAU) * math.sin(a), math.sin(k / 12 * TAU) * math.sin(a), math.cos(a))) * (ER + o) for k in range(12)] for a, o in ((math.radians(66), 0.006), (math.radians(63), 0.015), (math.radians(40), 0.013), (math.radians(16), 0.012))]
        b.rings(rs, ["g_deep", "g_lo", "g_skin"], (False, True), M=Matrix.Translation(c) @ R, caps=("g_lo", "g_skin"))
        b.bone = "brow." + side                              # a bushy brow in four tufts, dropping toward the nose
        for k in range(5):
            t = k / 4
            f = V((s * (0.036 + 0.150 * t), -0.312 + 0.066 * t * t, 0.106 + 0.040 * t - 0.018 * t * t))
            tip = f + V((s * (0.050 + 0.02 * t), 0.004, 0.024 + 0.012 * t))
            b.tube([f - V((s * 0.022, -0.006, 0.006)), f, tip], [0.012, 0.025 - 0.005 * t, 0], 5, "g_brow", flat=0.75)
        b.bone = "head"
        p, h = gl.mouth_line(s * 0.56)                       # tusks, ringed at the gum, one chipped
        tall = 0.066 if s > 0 else 0.050
        b.tube([p + V((0, 0.012, -h - 0.014)), p + V((s * 0.005, -0.012, 0.008)), p + V((s * 0.010, -0.026, tall))], [0.024, 0.019, 0.0 if s > 0 else 0.009], 6, ["g_gum" if False else "tooth", "tooth"], close=(True, True))
    for u, w in ((-0.74, 0.016), (-0.50, 0.015), (-0.30, 0.018), (-0.10, 0.020), (0.12, 0.019), (0.33, 0.015), (0.72, 0.016)):
        p, h = gl.mouth_line(u)
        long = 0.034 + 0.014 * math.cos(u * 9.0)
        b.tube([p + V((0, 0.020, h + 0.010)), p + V((0, 0.006, h - long * 0.45)), p + V((0.002, 0.002, h - long))], [w, w * 0.85, 0.002], 4, "tooth")
    for u in (-0.36, -0.16, 0.06, 0.30):                     # lower teeth, short
        p, h = gl.mouth_line(u)
        b.tube([p + V((0, 0.016, -h - 0.010)), p + V((0, 0.006, -h + 0.020))], [0.015, 0.003], 4, "tooth")
    b.ball(gl.mouth_line(0)[0] + V((0, 0.030, -0.030)), (0.060, 0.055, 0.016), 1, "g_gum")           # a tongue
    b.__exit__()
    return EY


def hood(b):
    PL = gl.PLACE
    o = None
    tilt = Matrix.Rotation(math.radians(16), 3, "X")
    bm = bmesh.new()
    gm._ball(bm, (0, 0.050, 0.070), (0.285, 0.305, 0.240), tilt, seg=28)
    gm._ball(bm, (0, -0.190, 0.158), (0.262, 0.230, 0.104), seg=22)
    gm._ball(bm, (0, 0.110, -0.100), (0.250, 0.220, 0.220), seg=20)
    gm._ball(bm, (0, 0.020, -0.270), (0.225, 0.225, 0.130), seg=18)
    for s in (-1, 1):
        gm._ball(bm, (s * 0.100, -0.090, -0.090), (0.175, 0.170, 0.200), seg=16)
        gm._ball(bm, (s * 0.170, -0.170, -0.010), (0.095, 0.130, 0.190), seg=14)
        gl.chain(bm, [((s * 0.150, 0.000, 0.235), 0.030), ((s * 0.245, 0.110, 0.060), 0.034), ((s * 0.215, 0.180, -0.140), 0.030)], seg=8)      # a fold each side
    gl.chain(bm, [((0, -0.300, 0.225), 0.024), ((0, -0.150, 0.268), 0.028), ((0, 0.060, 0.310), 0.030)], seg=8)       # the seam over the top
    gl.chain(bm, [((0, -0.040, 0.200), 0.130), ((0, 0.040, 0.310), 0.080), ((0, 0.110, 0.380), 0.050)])
    o = gl.lowpoly("v2_hood", bm, 760, voxel=0.010, soften=9)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z += 0.15 * (1 - abs(v.co.x)) * v.co.z
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, -0.400, -0.142)) @ Matrix.Diagonal((0.292, 0.360, 0.282, 1.0)), verts=bm.verts[:])
    o.data.materials.append(gl.mat("hood"))
    gl.carve(o, gm._object("cut", bm, smooth_shade=False), "lining")
    # the rim of the opening: where cloth meets lining. A rolled hem runs along it, whipped with thread
    bm = bmesh.new()
    bm.from_mesh(o.data)
    names = [m.name for m in o.data.materials]
    lin_i = {i for i, n in enumerate(names) if "lining" in n}
    rim = {}
    for e in bm.edges:
        if len(e.link_faces) == 2 and (e.link_faces[0].material_index in lin_i) != (e.link_faces[1].material_index in lin_i):
            a, c = e.verts
            rim.setdefault(a.index, []).append(c.index)
            rim.setdefault(c.index, []).append(a.index)
    co = [v.co.copy() for v in bm.verts]
    bm.free()
    loops, left = [], set(rim)
    while left:
        i = left.pop()
        lp = [i]
        while True:
            nx = [j for j in rim[lp[-1]] if j in left]
            if not nx:
                break
            left.discard(nx[0])
            lp.append(nx[0])
        loops.append(lp)
    lp = [co[i] for i in max(loops, key=len)]
    # spread evenly
    L = [0]
    for p, q in zip(lp, lp[1:] + lp[:1]):
        L.append(L[-1] + (q - p).length)
    n, line, j = 34, [], 0
    ring = lp + lp[:1]
    for i in range(n):
        s = L[-1] * i / n
        while L[j + 1] < s:
            j += 1
        line.append(ring[j].lerp(ring[j + 1], (s - L[j]) / max(1e-6, L[j + 1] - L[j])))
    line = [(line[i - 1] + line[i] * 2 + line[(i + 1) % n]) / 4 for i in range(n)]
    b.at(PL, "head")
    def tone(c, nn, name, own):
        if "lining" in name:
            return "lining"
        if c.z < -0.24 or nn.z < -0.35:
            return "hood_d"
        return k2.mixp("hood", "hood_l", 0.45 * gl.smooth((c.z + 0.10) / 0.42))
    b.take(o, tone, Matrix.Identity(4))
    b.tube(line + line[:1], 0.0175, 5, lambda i, k: "trim" if i % 2 else k2.mixp("trim", "hood", 0.22), close=(False, False))
    # stitches over the crown seam, and a square patch on the lit side
    t = tree_of(o)
    for k in range(7):
        y = -0.25 + k * 0.058
        p, nn, _, _ = t.ray_cast(V((0, y, 1)), V((0, 0, -1)))
        if p:
            b.tube([p + V((-0.026, 0.010, 0.000)), p + V((0, 0, 0.013)), p + V((0.026, -0.010, 0.000))], 0.0065, 3, "trim")
    p, nn, _, _ = t.ray_cast(V((-1, 0.03, 0.17)), V((1, 0, 0)))
    if p:
        M = facing(p + nn * 0.006, nn)
        b.box((0.115, 0.014, 0.105), M @ k2.T(ry=12), "trim", ch=0.004)
        for k in range(8):
            a = k / 8 * TAU + 0.2
            q = M @ V((math.cos(a) * 0.062, -0.008, math.sin(a) * 0.058))
            b.tube([q - (M.to_3x3() @ V((math.cos(a), 0, math.sin(a)))) * 0.013, q + (M.to_3x3() @ V((math.cos(a), 0, math.sin(a)))) * 0.015], 0.005, 3, "hood_d")
    # the tail: the hood's point drawn out long, hanging back over the shoulder, knotted, a bead and a tuft at its end
    pts = k2.curve([V((0, 0.060, 0.325)), V((0.0, 0.190, 0.352)), V((-0.030, 0.315, 0.285)), V((-0.060, 0.385, 0.130)), V((-0.075, 0.392, -0.030))], 11)
    rad = [0.074, 0.070, 0.063, 0.056, 0.050, 0.045, 0.040, 0.036, 0.032, 0.029, 0.026]
    b.bone = "TAIL"
    b.tube(pts, rad, 7, lambda i, k: "hood_l" if k in (1, 2) else "hood_d" if k in (4, 5) else "hood", shape=lambda k: 1.08 if k % 2 else 0.94)
    end = pts[-1]
    b.tube([end + V((0, 0, 0.022)), end + V((0, 0, -0.008))], 0.036, 7, "trim")
    b.ball(end + V((0, 0, -0.030)), 0.027, 1, "brass")
    for k in range(5):
        a = k / 5 * TAU
        b.tube([end + V((math.cos(a) * 0.008, math.sin(a) * 0.008, -0.045)), end + V((math.cos(a) * 0.024, math.sin(a) * 0.024, -0.085)), end + V((math.cos(a) * 0.018, math.sin(a) * 0.018, -0.130))], [0.011, 0.012, 0], 4, "trim")
    b.__exit__()
    return pts


# ---------------------------------------------------------------- the body and what he wears
def body(b, B):
    bm = bmesh.new()
    gl.torso_forms(bm, B)
    for s in (-1, 1):
        gl.arm_forms(bm, B, s)
        gl.leg_forms(bm, B, s)
    o = gl.lowpoly("v2_body", bm, 1350, voxel=0.011, soften=3)
    hd = B["hand.l"][0]
    pel = B["hips"][0]
    o_t = o

    def tone(c, n, name, own):
        q = "g_skin"
        for at, rad, col, k in (((0, -0.27, 0.95), 0.28, "g_hi", 0.75), ((hd.x, hd.y, hd.z), 0.26, "g_lo", 0.45), ((-hd.x, hd.y, hd.z), 0.26, "g_lo", 0.45), ((0.17, -0.06, 0.02), 0.26, "g_lo", 0.55), ((-0.17, -0.06, 0.02), 0.26, "g_lo", 0.55)):
            t = k * gl.smooth(1 - (c - V(at)).length / rad)
            if t > 0.02:
                q = k2.mixp(q, col, t)
        return k2.mixp(q, "g_lo", 0.6) if n.z < -0.5 else q
    return o_t, tone


def clothes(b, B):
    """Everything worn. Returns the garments that hide skin, as meshes."""
    pel, sp, ch, nk = B["hips"][0], B["spine"][0], B["chest"][0], B["head"][0]
    sh, el, wr = (B[f"{n}.l"][0] for n in ("upperarm", "lowerarm", "wrist"))
    kn, an = B["lowerleg.l"][0], B["foot.l"][0]
    covers = []
    r = random.Random(8)

    # ---- the jerkin: open down the front, laced, edged, a seam each side
    bm = bmesh.new()
    gl.torso_forms(bm, B, g=0.044)
    gm._ball(bm, (0, -0.02, pel.z + 0.16), (0.300, 0.255, 0.120), seg=20)
    o = gl.lowpoly("v2_jerkin", bm, 760, voxel=0.012, soften=3)
    hem = pel.z + 0.10
    gl.cut(o, (0, 0, hem), (0.0, 0.10, -1))
    gl.cut(o, (0, 0, ch.z + 0.205), (0, -0.45, 1))
    for s in (-1, 1):
        gl.cut(o, (s * (sh.x + 0.085), 0, sh.z), (s, 0, 0.25))
    whole = tree_of(o)
    gl.carve(o, gl.block("cut", (0, -0.34, hem + 0.33), (0.30, 0.56, 0.74), "jerkin_lo", taper=0.30), "jerkin_lo")
    covers.append(o)
    b.take(o, lambda c, n, name, own: "jerkin_d" if "jerkin_lo" in name else k2.mixp("jerkin", "jerkin_l", 0.8 * gl.smooth(n.z + 0.35 - 0.5 * abs(c.x))), Matrix.Identity(4))
    # edging and lacing down the gap
    gap = lambda z: 0.150 + (0.045 - 0.150) * (z - (hem - 0.04)) / 0.74                        # noqa: E731
    zs = [hem + 0.015 + 0.049 * k for k in range(9)]
    edges = {}
    for s in (-1, 1):
        line = []
        for z in zs:
            p, n, _, _ = whole.ray_cast(V((s * (gap(z) + 0.008), -1.2, z)), V((0, 1, 0)))
            if p:
                line.append(p + V((0, -0.006, 0)))
        edges[s] = line
        b.tube(line, 0.0155, 5, "leather_l")
        for p in line[1::2]:
            b.lathe([(0.013, 0), (0.009, 0.010)], 6, "brass", facing(p + V((s * 0.026, -0.006, 0)), (s * 0.3, -1, 0)) @ k2.T(rx=90))
    for i in range(1, min(len(edges[1]), len(edges[-1])) - 1, 1):
        a, c = edges[1][i], edges[-1][i + 1 if i % 2 else i]
        mid = (a + c) / 2 + V((0, -0.030, 0))
        b.tube([a + V((0.012, -0.012, 0)), mid, c + V((-0.012, -0.012, 0))], 0.0080, 4, "trim")
    # leather tabs under the belt, each its own length, a stud on each
    n_tabs = 13
    for k in range(n_tabs):
        a = 0.40 + (TAU - 0.80) * k / (n_tabs - 1)
        p, n = round_at(whole, (0, -0.02), a, hem + 0.05)
        long = 0.150 + 0.028 * (k % 2) + r.uniform(-0.01, 0.01)
        M = facing(p + n * 0.014, V((n.x, n.y, 0.16)))
        w = 0.058
        b.at(None, "TABS")
        b.prism([(-w, 0.03), (w, 0.03), (w * 1.04, -long * 0.8), (0, -long), (-w * 1.04, -long * 0.8)], 0.018, M, ("jerkin", "jerkin_l", "jerkin_d")[k % 3], ch=0)
        b.lathe([(0.012, 0), (0.008, 0.009)], 6, "brass", M @ k2.T(0, -0.009, -long * 0.72, rx=90))
        b.__exit__()

    # ---- breeches: pale linen, rolled at the knee, folds pinched in, a stitched patch
    bm = bmesh.new()
    gm._ball(bm, (0, 0.0, pel.z + 0.10), (0.250, 0.200, 0.180), seg=20)
    bow = V((0.025, 0, 0))
    for s in (-1, 1):
        gl.leg_forms(bm, B, s, g=0.040, foot=False)
        hip = B["upperleg.l"][0]
        for z, yaw in ((0.62, 0.5), (0.45, -0.4), (0.28, 0.3)):                               # folds across the thigh
            c = hip.lerp(kn, 1 - z) + bow * (1 - z)
            c = V((s * c.x, c.y, c.z))
            q = [c + V((math.cos(t) * 0.128 * (1.06 - 0.25 * (1 - z)), math.sin(t) * 0.128 * (1.02 - 0.25 * (1 - z)), 0.03 * math.sin(t + yaw * s))) for t in [k / 8 * TAU for k in range(6)]]
            gl.chain(bm, [(p, 0.016) for p in q], seg=6)
    o = gl.lowpoly("v2_breeches", bm, 740, voxel=0.011, soften=2)
    gl.cut(o, (0, 0, pel.z + 0.20), (0, 0, 1))
    for s in (-1, 1):
        gl.cut(o, (s * 0.17, 0, kn.z - 0.060), (s * 0.22, 0, -1))
    covers.append(o)
    br = tree_of(o)
    b.take(o, lambda c, n, name, own: k2.mixp("breeches", "breeches_l" if n.z > 0 else "breeches_d", min(1, abs(n.z) * 1.1)), Matrix.Identity(4))
    for s in (-1, 1):
        c = V((s * (kn.x + 0.020), kn.y + 0.004, 0))
        with b.at(None):
            girdle(b, br, kn.z - 0.075, kn.z - 0.010, 11, 0.022, "breeches_l", c=(c.x, c.y), thick=0.030, lift=lambda a: 0.012 * math.sin(a * 3 + s), far=0.15)
            girdle(b, br, kn.z + 0.005, kn.z + 0.024, 11, 0.010, "belt", c=(c.x, c.y), thick=0.010, far=0.15)
    p, n, _, _ = br.ray_cast(V((kn.x + 0.03, -1, kn.z + 0.085)), V((0, 1, 0)))
    M = facing(p + n * 0.005, n) @ k2.T(ry=-9)
    b.at(None, "upperleg.l")
    b.box((0.120, 0.016, 0.110), M, "hood_d", ch=0.004)
    for k in range(10):
        a = k / 10 * TAU
        q = V((max(-0.058, min(0.058, math.cos(a) * 0.075)), -0.010, max(-0.053, min(0.053, math.sin(a) * 0.075))))
        d = V((math.cos(a), 0, math.sin(a)))
        b.tube([M @ (q - d * 0.013), M @ (q + d * 0.014 + V((0, 0.004, 0)))], 0.0055, 3, "trim")
    b.__exit__()

    # ---- the belt, buckle and what hangs from it
    bm = bmesh.new()
    gl.torso_forms(bm, B, g=0.058)
    gm._ball(bm, (0, -0.02, pel.z + 0.16), (0.316, 0.272, 0.120), seg=20)
    o = gl.lowpoly("v2_beltform", bm, 700, voxel=0.012, soften=4)
    bt = tree_of(o)
    bz = pel.z + 0.22
    b.at(None, "hips")
    girdle(b, bt, bz - 0.042, bz + 0.042, 20, 0.012, "belt", c=(0, -0.02), thick=0.026)
    for d in (0.031,):
        girdle(b, bt, bz + d - 0.005, bz + d + 0.005, 20, 0.018, "leather_l", c=(0, -0.02), thick=0.008, edge=0.2)
    p, n = round_at(bt, (0, -0.02), 0.0, bz)
    buckle(b, facing(p + n * 0.026, n), 0.135, 0.120)
    p, n = round_at(bt, (0, -0.02), 0.36, bz - 0.004)          # the tail of the belt, tucked and hanging
    b.box((0.026, 0.018, 0.100), facing(p + n * 0.022, n), "leather_l", ch=0.005)
    M = facing(p + n * 0.026, n)
    b.prism([(0.02, 0.028), (0.075, 0.020), (0.095, -0.130), (0.060, -0.155), (0.030, -0.125)], 0.014, M, "belt", ch=0.004)
    # the pouch: a fat little bag with a flap, a strap over it, a toggle; a smaller one behind it
    b.bone = "pouch.1"
    p, n = round_at(bt, (0, -0.02), 0.92, bz)
    M = facing(p + n * 0.070, V((n.x, n.y, 0.05)))
    b.lathe([(0.030, -0.180), (0.070, -0.168), (0.088, -0.115), (0.082, -0.050), (0.066, -0.010)], 9, ["leather", "leather", "leather_l", "leather"], M, squash=0.72, wob=0.03)
    b.prism([(-0.078, 0.022), (0.078, 0.022), (0.084, -0.045), (0.045, -0.092), (-0.045, -0.092), (-0.084, -0.045)], 0.022, M @ k2.T(0, -0.060, 0, rx=-9), "leather_d", ch=0.007)
    b.box((0.155, 0.110, 0.022), M @ k2.T(0, -0.006, 0.020), "leather_d", ch=0.007)
    b.box((0.022, 0.012, 0.115), M @ k2.T(0, -0.076, -0.045, rx=-9), "leather_l", ch=0.003)
    b.tube([M @ V((-0.022, -0.088, -0.080)), M @ V((0.022, -0.088, -0.080))], [0.010, 0.010], 6, "tooth")
    for s in (-1, 1):
        b.box((0.020, 0.020, 0.075), M @ k2.T(s * 0.050, 0.020, 0.050), "belt", ch=0.004)
    p, n = round_at(bt, (0, -0.02), 1.42, bz)
    M = facing(p + n * 0.045, n)
    b.box((0.090, 0.060, 0.100), M @ k2.T(0, 0, -0.060), "leather_l", ch=0.014, taper=(0.86, 0.86))
    b.box((0.100, 0.068, 0.036), M @ k2.T(0, -0.003, -0.018), "leather_d", ch=0.009)
    b.lathe([(0.011, 0), (0.007, 0.008)], 6, "brass", M @ k2.T(0, -0.038, -0.024, rx=90))
    # the coil at his right hip: real rope, bound with a strap
    b.bone = "rope"
    side = round_at(bt, (0, -0.02), -math.pi / 2, bz)[0]
    c = side + V((-0.052, 0.02, -0.135))
    pts = []
    for k in range(3 * 8 + 1):
        a = k / 8 * TAU + 1.2
        pts.append(c + V((-0.026 * (k / 8 - 1) + 0.010 * math.sin(k * 1.9), math.cos(a) * 0.098 * (1 + 0.05 * math.sin(k)), math.sin(a) * 0.112)))
    b.cord(pts, 0.0245, n=len(pts), turns=9)
    b.tube([c + V((0.045, 0.0, 0.135)), c + V((0.052, 0, 0.085)), c + V((0, 0, 0.066)), c + V((-0.062, 0, 0.095)), c + V((-0.050, 0, 0.140)), c + V((0.0, 0, 0.158)), c + V((0.045, 0, 0.135))], 0.017, 4, "belt", flat=1.0, close=(False, False))
    b.tube([pts[-1], pts[-1] + V((-0.012, 0.03, -0.060)), pts[-1] + V((-0.010, 0.05, -0.135))], [0.021, 0.021, 0.018], 6, "rope")
    for k in range(4):
        a = k / 4 * TAU
        q = pts[-1] + V((-0.010, 0.05, -0.130))
        b.tube([q, q + V((math.cos(a) * 0.022, math.sin(a) * 0.022, -0.045))], [0.009, 0], 3, "rope_l")
    # the loop for the taper, where it is today (the belt_loop socket)
    b.bone = "hips"
    M = k2.along(gl.BELT_LOOP + gl.BELT_ALONG * 0.045, gl.BELT_LOOP + gl.BELT_ALONG)
    b.tube([M @ V((math.cos(t) * 0.050, math.sin(t) * 0.050, 0)) for t in [k / 8 * TAU for k in range(9)]], 0.017, 5, "leather_l", close=(False, False))
    kit(b, bt, bz)
    b.__exit__()

    # ---- bracers, strapped twice; strips of cloth wound round the shins and insteps
    for s, side in ((1, "l"), (-1, "r")):
        x = lambda t: el.x + 0.075 + (wr.x - 0.012 - el.x - 0.075) * t                       # noqa: E731
        def ring(t, out, n=10):
            q = 0.112 - 0.030 * t ** 1.4 + out
            c = el.lerp(wr, 0.3 + 0.7 * t)
            return [V((s * x(t), c.y + math.cos(k / n * TAU) * q * 0.94, c.z + math.sin(k / n * TAU) * q)) for k in range(n)]
        flip = lambda rs: [list(reversed(r_)) for r_ in rs] if s > 0 else rs                   # noqa: E731
        with b.at(None, "lowerarm." + side):
            rs = [ring(0.0, -0.016), ring(0.0, 0.010), ring(0.07, 0.014), ring(0.12, 0.002), ring(0.5, 0.004), ring(0.88, 0.002), ring(0.93, 0.012), ring(1.0, 0.010), ring(1.0, -0.014)]
            b.rings(flip(rs), ["leather_d", "leather_l", "leather_l", "bracer", "bracer", "leather_l", "leather_l", "leather_d"], (False, False), edge=[0, 0.5, 0, 0, 0, 0, 0.5, 0])
            for t in (0.32, 0.68):
                b.rings(flip([ring(t - 0.055, 0.0), ring(t - 0.045, 0.016), ring(t + 0.045, 0.016), ring(t + 0.055, 0.0)]), "belt", (False, False), edge=[0.6, 0, 0.6])
                q = 0.112 - 0.030 * t ** 1.4 + 0.020
                c = el.lerp(wr, 0.3 + 0.7 * t)
                buckle(b, facing(V((s * x(t), c.y - q * 0.94, c.z)), (0, -1, 0)) @ k2.T(ry=90), 0.052, 0.050, tongue=False)
            c = el.lerp(wr, 0.65)                            # a stitched plate on the back of the arm
            b.prism([(-0.060, -0.030), (0.045, -0.024), (0.070, 0), (0.045, 0.024), (-0.060, 0.030)], 0.016, k2.T(s * (c.x), c.y, c.z + 0.106, rx=-90, rz=0 if s > 0 else 180), "jerkin_l", ch=0.005)
        kx = s * an.x
        for k in range(4):
            t = k / 3
            z = an.z + 0.045 + (kn.z - 0.115 - an.z - 0.045) * t
            c = an.lerp(kn, (z - an.z) / (kn.z - an.z)) + V((0.010, 0.022, 0)) * math.sin(math.pi * min(1, t + 0.15))
            q = 0.078 + 0.030 * math.sin(math.pi * min(1, 0.15 + t * 0.85))
            tilt = 0.022 * (-1) ** k
            rs = [[V((s * c.x + math.cos(j / 10 * TAU) * (q + o_), c.y + math.sin(j / 10 * TAU) * (q + o_), z + h * 1.25 + tilt * math.cos(j / 10 * TAU + 0.6))) for j in range(10)] for o_, h in ((0.0, -0.030), (0.012, -0.022), (0.011, 0.022), (0.0, 0.032))]
            b.at(None, "lowerleg." + side)
            b.rings(rs, ["wrap_d", "wrap" if k % 2 else k2.mixp("wrap", "wrap_d", 0.25), "wrap"], (False, False), edge=[0.3, 0, 0.3])
            b.__exit__()
        b.at(None, "foot." + side)                           # two strips over the instep
        for k, y in enumerate((-0.055, -0.115)):
            q = [V((kx + math.cos(t) * (0.108 - 0.004 * k), y + 0.030 * math.cos(t) * s * (-1) ** k, 0.050 + math.sin(t) * (0.075 - 0.012 * k))) for t in [math.pi * j / 7 for j in range(8)]]
            b.tube(q, 0.024, 4, "wrap" if k else "wrap_d", flat=0.42, ref=(0, 0, 1))
        b.__exit__()

    # ---- the mantle: a cape of cut points over a second layer, a rolled collar, a brass die for a brooch
    bm = bmesh.new()
    gl.torso_forms(bm, B, g=0.068)
    for s in (-1, 1):
        gm._ball(bm, (s * (sh.x + 0.050), sh.y, sh.z - 0.030), (0.148, 0.138, 0.133), seg=14)
        gl.chain(bm, [((s * 0.10, -0.150, ch.z + 0.20), 0.030), ((s * 0.21, -0.165, ch.z + 0.06), 0.028)], seg=8)      # folds from the throat
        gl.chain(bm, [((s * 0.12, 0.120, ch.z + 0.22), 0.032), ((s * 0.24, 0.115, ch.z + 0.05), 0.030)], seg=8)
    o = gl.lowpoly("v2_mantle", bm, 620, voxel=0.012, soften=9)
    hem = ch.z + 0.015
    gl.cut(o, (0, 0, hem), (0, 0.22, -1))
    gl.cut(o, (0, 0, nk.z + 0.075), (0, 0, 1))
    covers.append(o)
    mt = tree_of(o)
    b.take(o, lambda c, n, name, own: "hood_d" if n.z < -0.4 else k2.mixp("hood", "hood_l", 0.4 * gl.smooth((n.z + 0.1) / 1.0)), Matrix.Identity(4))
    n_dag = 11
    for layer, (drop, out, w, paint) in enumerate(((0.185, 0.006, 0.112, "hood_d"), (0.135, 0.022, 0.104, "hood"))):
        for k in range(n_dag):
            a = (k + 0.5 * layer) / n_dag * TAU
            z = hem + 0.030 + 0.22 * 0.0
            p, n = round_at(mt, (0, 0.0), a, hem + 0.045)
            hz = hem + 0.22 * p.y
            d = V((math.sin(a), -math.cos(a), 0))
            p = V((p.x, p.y, 0)) + d * out + V((0, 0, hz + 0.022))
            M = facing(p, V((d.x, d.y, 0.10)))
            ww = w * (1.25 if abs(math.sin(a)) < 0.75 else 0.95) * 0.92
            l = drop * (1.0 + 0.16 * math.sin(k * 2.4 + layer))
            b.at(None, "DAG")
            vs = [(-ww, 0, 0.03), (0, -0.012, 0.034), (ww, 0, 0.03), (-ww * 0.92, -0.004, -l * 0.45), (0, -0.026, -l * 0.5), (ww * 0.92, -0.004, -l * 0.45), (0, -0.010, -l), (0, 0.012, -l * 0.4)]
            c1, c2 = (paint, k2.mixp(paint, "hood_l", 0.35)) if layer else ("hood_d", k2.mixp("hood_d", "hood", 0.3))
            b.raw([M @ V(q) for q in vs], [[0, 3, 4, 1], [1, 4, 5, 2], [3, 6, 4], [4, 6, 5], [0, 7, 3], [3, 7, 6], [6, 7, 5], [5, 7, 2], [0, 1, 2, 7]], [c1, c2, c1, c2] + ["hood_d"] * 5)
            if layer:                                        # a pale hem along the cut
                e = [M @ V((-ww * 0.92, -0.008, -l * 0.45)), M @ V((0, -0.014, -l)), M @ V((ww * 0.92, -0.008, -l * 0.45))]
                b.tube(e, 0.0095, 4, "trim")
            b.__exit__()
    girdle(b, mt, nk.z + 0.012, nk.z + 0.060, 15, 0.020, "hood_l", c=(0, nk.y - 0.02), thick=0.030, lift=lambda a: 0.020 * math.cos(a) * -1)
    p, n = round_at(mt, (0, nk.y), 0.0, ch.z + 0.150)
    M = facing(p + n * 0.012, n)
    b.at(None, "chest")
    b.lathe([(0.046, 0), (0.046, 0.012), (0.030, 0.026)], 6, ["brass_d", "brass"], M @ k2.T(rx=90))
    b.lathe([(0.020, 0.024), (0.0, 0.034)], 3, "gold", M @ k2.T(rx=90))
    for s in (-1, 1):
        b.tube([M @ V((s * 0.035, 0.0, 0.005)), M @ V((s * 0.095, 0.004, 0.030)), M @ V((s * 0.150, 0.035, 0.055))], 0.010, 4, "trim")
    b.__exit__()
    return covers


def kit(b, bt, bz):
    """G15, his stagehand's kit, along the back of the belt: a small mallet in a loop, two spare tapers, a stick of chalk."""
    p, n = round_at(bt, (0, -0.02), 2.35, bz)
    M = facing(p + n * 0.055, n)
    b.box((0.050, 0.030, 0.060), M @ k2.T(0, 0.020, 0), "leather_l", ch=0.008)
    b.tube([M @ V((0.010, 0, 0.115)), M @ V((0, 0, -0.02)), M @ V((-0.016, 0.0, -0.215))], [0.017, 0.015, 0.018], 6, "wood_l", caps=("end", "end"))
    b.box((0.150, 0.080, 0.078), M @ k2.T(0.012, 0, 0.135, ry=-4), "wood", ch=0.014, ends="end", axis=0)
    for s in (-1, 1):
        b.box((0.016, 0.086, 0.084), M @ k2.T(0.012 + s * 0.050, 0, 0.135 - s * 0.0035, ry=-4), "iron", ch=0.005)
    p, n = round_at(bt, (0, -0.02), 1.98, bz)
    M = facing(p + n * 0.032, n)
    b.box((0.095, 0.044, 0.120), M @ k2.T(0, 0, -0.030), "leather", ch=0.012)
    b.box((0.103, 0.050, 0.020), M @ k2.T(0, 0, 0.022), "leather_d", ch=0.005)
    for k, (x, l) in enumerate(((-0.026, 0.150), (0.002, 0.120))):
        b.tube([M @ V((x, 0, 0.0)), M @ V((x * 1.1, 0.002, l - 0.045))], 0.0125, 6, "wood_l")
        b.tube([M @ V((x * 1.1, 0.002, l - 0.05)), M @ V((x * 1.15, 0.002, l))], [0.0175, 0.014], 6, "wax")
        b.tube([M @ V((x * 1.15, 0.002, l)), M @ V((x * 1.15, 0.002, l + 0.018))], [0.004, 0.003], 4, "ink")
    b.box((0.022, 0.022, 0.110), M @ k2.T(0.031, 0, 0.050, ry=6), ("#fbfaf2", 0.0), ch=0.005)


def hands(b, B):
    """A palm with a heel and knuckles, three jointed fingers and a thumb, each on bones that can close."""
    hd, tip = B["hand.l"]
    palm = hd.lerp(tip, 0.35)
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "hand." + side):
            c = palm
            rs = []
            for x, wy, wz, dz in ((-0.105, 0.046, 0.040, 0.0), (-0.055, 0.074, 0.050, 0.002), (0.005, 0.090, 0.050, 0.0), (0.060, 0.088, 0.042, -0.002), (0.082, 0.078, 0.030, -0.004)):
                rs.append([c + V((x, math.cos(t) * wy, dz + math.sin(t) * wz)) for t in [(k + 0.5) / 8 * TAU for k in range(8)]])
            b.rings([list(reversed(q)) for q in rs], lambda i, k: "g_lo" if k in (1, 2) and False else "g_skin", caps=("g_skin", "g_skin"))
            b.lathe([(0.034, 0), (0.022, 0.014)], 6, "g_hi", k2.along(c + V((-0.03, -0.055, -0.040)), c + V((-0.03, -0.07, -0.08))))     # the ball of the thumb
            for j, (y, long) in enumerate(((-0.056, 0.92), (0.002, 1.04), (0.058, 0.88))):
                a = c + V((0.072, y, 0.004))
                k1 = a + V((0.068 * long, y * 0.16, -0.002))
                k2_ = k1 + V((0.054 * long, y * 0.08, -0.014))
                e = k2_ + V((0.038 * long, 0, -0.016))
                b.ball(a + V((0.004, 0, 0.022)), (0.024, 0.024, 0.013), 1, k2.mixp("g_skin", "g_hi", 0.4))
                b.bone = "fingers." + side
                b.tube([a - V((0.016, 0, 0)), a.lerp(k1, 0.5), k1], [0.029, 0.026, 0.028], 6, ["g_skin", "g_skin"], ref=(0, 1, 0))
                b.ball(k1 + V((0, 0, 0.010)), (0.022, 0.024, 0.013), 1, k2.mixp("g_skin", "g_hi", 0.4))
                b.bone = "fingertips." + side
                b.tube([k1, k2_, e], [0.027, 0.024, 0.017], 6, ["g_skin", "g_lo"], ref=(0, 1, 0))
                b.tube([e - V((0.012, 0, -0.004)), e + V((0.020, 0, -0.006)), e + V((0.046, 0, -0.028))], [0.015, 0.013, 0], 5, "claw", ref=(0, 1, 0))
                b.bone = "hand." + side
            t0 = c + V((-0.034, -0.062, -0.006))
            t1, t2 = t0 + V((0.050, -0.056, -0.010)), t0 + V((0.094, -0.082, -0.026))
            b.bone = "thumb." + side
            b.tube([t0 - V((0.02, -0.02, 0)), t0, t1, t2], [0.030, 0.034, 0.029, 0.021], 6, ["g_skin", "g_skin", "g_lo"])
            b.tube([t2 - V((0.010, -0.006, 0)), t2 + V((0.018, -0.008, -0.004)), t2 + V((0.040, -0.018, -0.022))], [0.017, 0.014, 0], 5, "claw")


def feet(b, B):
    an = B["foot.l"][0]
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "toes." + side):
            for x, long, w in ((-0.066, 0.95, 0.040), (0.0, 1.12, 0.037), (0.062, 0.90, 0.034)):
                a = V((an.x + 0.005 + x, -0.180, 0.040))
                m, e = a + V((x * 0.16, -0.070 * long, 0.004)), a + V((x * 0.28, -0.118 * long, -0.010))
                b.tube([a + V((0, 0.03, 0)), a, m, e], [w * 0.9, w, w * 0.98, w * 0.66], 7, ["g_skin", "g_skin", "g_lo"], ref=(1, 0, 0))
                b.ball(m + V((0, 0.006, w * 0.62)), (w * 0.62, w * 0.7, w * 0.30), 1, k2.mixp("g_skin", "g_hi", 0.4))
                b.tube([e + V((0, 0.014, 0.008)), e + V((x * 0.05, -0.024, 0.004)), e + V((x * 0.10, -0.062, -0.026))], [w * 0.52, w * 0.46, 0], 5, "claw", ref=(1, 0, 0))
            b.bone = "foot." + side
            b.ball((an.x + 0.050, -0.005, 0.110), (0.030, 0.032, 0.030), 1, "g_hi")      # the ankle bone


# ---------------------------------------------------------------- the rig, and the whole
NEW = {}


def rig_copy(rig, name, col, new):
    """A copy of a shipped rig with bones added: new is name: (parent, head, tail, roll axis or None), in the world."""
    r = rig.copy()
    r.data = rig.data.copy()
    r.name = r.data.name = name
    r.animation_data_clear()
    col.objects.link(r)
    bpy.context.view_layer.update()
    old = {b.name: (b.head_local.copy(), b.matrix_local.copy()) for b in r.data.bones}
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = r
    r.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    inv = r.matrix_world.inverted()
    eb = r.data.edit_bones
    for n, (parent, h, t, up) in new.items():
        e = eb.new(n)
        e.head, e.tail = inv @ V(h), inv @ V(t)
        if up is not None:
            e.align_roll(inv.to_3x3() @ V(up))
        e.parent = eb[parent]
        e.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    r.select_set(False)
    worst = max((r.data.bones[n].matrix_local.translation - m[1].translation).length for n, m in old.items())
    print("RIG", name, len(old), "bones kept (moved at most %.6f)" % worst, "+", len(new))
    return r


def tidy(col, *names):
    """Take away what an earlier run left under these names."""
    rv.clear(col.name)


def build():
    col = rv.clear("v2_goblin")
    src = rv.shipped("goblin__lp")
    rig0 = next(o for o in src if o.type == "ARMATURE")
    live = bpy.data.objects["f01_Rig"]
    B = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in live.data.bones}
    # do the two rests agree? (rig units times SCALE against the shipped file)
    bad = max(((rig0.matrix_world @ rig0.data.bones[n].head_local) - rv.HOME - B[n][0] * SCALE).length for n in ("hand.l", "head", "foot.r", "chest"))
    print("REST differs by %.4f m" % bad)
    b = k2.Build("v2_goblin", 7)
    b.at(k2.T(s=SCALE))
    with Temp():
        trunk, skin_tone = body(b, B)
        covers = clothes(b, B)
        print("clothes", b.tris())
        gl.strip_under(trunk, covers)
        b.take(trunk, skin_tone, Matrix.Identity(4))
        print("+ skin", b.tris())
        EY = head(b)
        print("+ head", b.tris())
        tail = hood(b)
        print("+ hood", b.tris())
        hands(b, B)
        print("+ hands", b.tris())
        feet(b, B)
    # ---- bones
    W = lambda p: V(p) * SCALE + rv.HOME                                                       # noqa: E731
    PL = gl.PLACE
    hd, tip = B["hand.l"]
    palm = hd.lerp(tip, 0.35)
    new = {}
    ch = B["chest"][0]
    for s, side in ((1, "l"), (-1, "r")):
        m = lambda p: W((s * p[0], p[1], p[2]))                                               # noqa: E731
        k0 = palm + V((0.066, 0, 0.004))
        k1, k2_ = k0 + V((0.074, 0, -0.002)), k0 + V((0.17, 0, -0.03))
        new["fingers." + side] = ("hand." + side, m(k0), m(k1), (0, 0, 1))
        new["fingertips." + side] = ("fingers." + side, m(k1), m(k2_), (0, 0, 1))
        t0 = palm + V((-0.034, -0.062, -0.006))
        new["thumb." + side] = ("hand." + side, m(t0), m(t0 + V((0.094, -0.082, -0.026))), (0, 0, 1))
        e = PL @ V((s * EY.x, EY.y, EY.z))
        new["eye." + side] = ("head", W(e), W(e + V((0, -0.10, 0))), (0, 0, 1))
        q = PL @ V((s * 0.11, -0.28, 0.13))
        new["brow." + side] = ("head", W(q), W(q + V((s * 0.09, 0, 0.02))), (0, 0, 1))
        new["mantle." + side] = ("chest", W((s * 0.20, -0.10, ch.z + 0.05)), W((s * 0.22, -0.12, ch.z - 0.12)), (0, 1, 0))
    new["mantle.b"] = ("chest", W((0, 0.20, ch.z + 0.05)), W((0, 0.23, ch.z - 0.12)), (0, 1, 0))
    new["hood_tail.1"] = ("head", W(PL @ tail[1]), W(PL @ tail[5]), None)
    new["hood_tail.2"] = ("hood_tail.1", W(PL @ tail[5]), W(PL @ tail[10]), None)
    rig = rig_copy(rig0, "v2_goblin_rig", col, new)
    rig["figure"] = "goblin"
    o = b.finish(col, ao=0.42, reach=0.085, edge=0.42, rise=0.10, jitter=0.05, sharp=30, rays=14)
    rv.settle([o])
    # ---- weights
    skins = [x for x in src if x.type == "MESH" and x.vertex_groups]
    at = lambda p: (p - rv.HOME) / SCALE                                                       # noqa: E731
    mid_tail = at(rig.matrix_world @ rig.data.bones["hood_tail.2"].head_local)

    def extra(p, w, part):
        q = at(p)
        if part.startswith("EAR"):                           # the two ear bones, by how far out along the ear
            s = part[3]
            x = (PL.inverted() @ q)
            t = max(0.0, (abs(x.x) - 0.205) / 0.50)
            a, c = gl.smooth(t / 0.16), gl.smooth((t - 0.40) / 0.20)
            return {"head": 1 - a, f"ear.{s}.1": a * (1 - c), f"ear.{s}.2": a * c}
        if part == "TAIL":
            x = PL.inverted() @ q
            i = min(range(11), key=lambda k: (tail[k] - x).length) / 10
            a, c = gl.smooth(i / 0.18), gl.smooth((i - 0.40) / 0.25)
            return {"head": 1 - a, "hood_tail.1": a * (1 - c), "hood_tail.2": a * c}
        if part in ("DAG", "TABS"):
            own = near(p)
            if part == "TABS":                               # they go with the hips, and a little with the thighs
                k = 0.45 * gl.smooth((B["hips"][0].z + 0.12 - q.z) / 0.14)
                return {"hips": 1 - k, "upperleg.l" if q.x > 0 else "upperleg.r": k}
            k = 0.85 * gl.smooth((ch.z + 0.05 - q.z) / 0.12)
            back, left = max(0.0, q.y / 0.25), q.x / 0.35
            ws = {"mantle.b": max(0.0, back), "mantle.l": max(0.0, 0.5 + left) * (1 - min(1, back)), "mantle.r": max(0.0, 0.5 - left) * (1 - min(1, back))}
            t = sum(ws.values())
            out = {n: x * (1 - k) for n, x in own.items()}
            for n, x in ws.items():
                out[n] = out.get(n, 0) + k * x / t
            return out
        return w
    from mathutils.kdtree import KDTree
    pts, wss = [], []
    for sk in skins:
        nm = {g.index: g.name for g in sk.vertex_groups}
        for v in sk.data.vertices:
            pts.append(sk.matrix_world @ v.co)
            wss.append({nm[g.group]: g.weight for g in v.groups if g.weight > 0.01})
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()

    def near(p):
        w, tot = {}, 0
        for _, i, d in kd.find_n(p, 6):
            k = 1 / (d + 0.004) ** 2
            tot += k
            for n, x in wss[i].items():
                w[n] = w.get(n, 0) + x * k / 1
        return {n: x / tot for n, x in w.items()}
    k2.skin(o, rig, b, skins, extra)
    print("GOBLIN", rv.tris([o]), "triangles;", len(rig.data.bones), "bones")
    return o, rig


# ---------------------------------------------------------------- poses
def clip(rig, name, frame, slot="goblin__lp"):
    """Put a shipped clip on a rig (ours or the shipped one) and go to a frame of it."""
    act = next((a for a in bpy.data.actions if a.get("from") == slot and a.name.split(".")[0] == name), None)
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    for pb in rig.pose.bones:
        if pb.name not in {f.data_path.split('"')[1] for f in ()}:
            pass
    return act


GRIP = {"open": {}, "closed": {"fingers": 82, "fingertips": 88, "thumb": 46}, "loose": {"fingers": 32, "fingertips": 38, "thumb": 14}}


def hold(rig, kind, sides="lr"):
    """The grip: how far the fingers curl. Positive closes toward the palm."""
    for s in sides:
        for n in ("fingers", "fingertips", "thumb"):
            pb = rig.pose.bones[f"{n}.{s}"]
            pb.rotation_mode = "QUATERNION"
            a = math.radians(GRIP[kind].get(n, 0))
            # curl about the axis across the knuckles (the rig's own Y at rest), so the tips come down to the palm
            axis = pb.bone.matrix_local.to_3x3().inverted() @ (V((0, 1, 0)) if n != "thumb" else V((0.55, 0.75, 0.0) if s == "l" else (0.55, -0.75, 0.0)).normalized())
            pb.rotation_quaternion = Quaternion(axis, a * (1 if s == "l" else -1) if n != "thumb" else a * (1 if s == "l" else -1))


def face(rig, blink=0.0, brow=0.0, look=(0, 0), ears=0.0, tail=0.0):
    """The face's bones: blink 0 to 1, brow up (+) or down (-) in degrees, look (degrees left, up), ears up (+) or down (-)."""
    R = rig.data.bones
    for s, sg in (("l", 1), ("r", -1)):
        def turn(name, axis, deg):
            pb = rig.pose.bones[name]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion(R[name].matrix_local.to_3x3().inverted() @ V(axis).normalized(), math.radians(deg))
        turn("lid." + s, (1, 0, 0), 62 * blink)
        turn("brow." + s, (0, 1, 0), -brow * sg)
        pb = rig.pose.bones["brow." + s]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ V((0, -0.0004 * abs(brow), 0.0011 * brow))
        q = Quaternion((0, 0, 1), math.radians(look[0])) @ Quaternion((1, 0, 0), math.radians(-look[1]))
        m = R["eye." + s].matrix_local.to_3x3()
        pb = rig.pose.bones["eye." + s]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
        turn(f"ear.{s}.1", (0, 1, 0), -ears * sg)
        turn(f"ear.{s}.2", (0, 1, 0), -ears * 0.7 * sg)


def freeze(rig):
    """Keep the pose a clip has put the rig in, and let go of the clip, so single bones can be turned by hand."""
    bpy.context.view_layer.update()
    m = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = m[pb.name]


def rest(*rigs):
    for r in rigs:
        if r.animation_data:
            r.animation_data.action = None
        for pb in r.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)


def at_frame(f):
    bpy.context.scene.frame_set(int(f))
    bpy.context.view_layer.update()


def near_points(objs, centre, r):
    a = rv.points(objs)
    k = ((a - (rv.np.array(centre) + rv.np.array(rv.HOME))) ** 2).sum(1) < r * r
    return a[k]


def ball_points(c, r):
    c = V(c) + rv.HOME
    return rv.np.array([[c.x + x * r, c.y + y * r, c.z + z * r] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * 1.0


def shots(only=None):
    new = bpy.data.objects["v2_goblin"]
    rig = bpy.data.objects["v2_goblin_rig"]
    src = rv.shipped("goblin__lp")
    now = [o for o in src if o.type == "MESH"]
    rig0 = next(o for o in src if o.type == "ARMATURE")
    want = lambda i: not only or i in only                                                    # noqa: E731
    S = SCALE
    # a standing pose, the same clip and frame on both
    clip(rig0, "idle_alive", 1)
    clip(rig, "idle_alive", 1)
    at_frame(20)
    hold(rig, "loose")
    bpy.context.view_layer.update()
    if want("G0"):
        rv.pair("G0", "The whole goblin", "Same skeleton, same proportions, 40 clips untouched. The one brown is now five clear values: russet hood and mantle with pale hems, dark laced jerkin, pale breeches, cream wraps, brass. Larger pale eyes and brows so the face reads small.",
                now, [new], (("three-quarter", dict(az=-30, el=8)), ("front", dict(az=0, el=6)), ("back", dict(az=155, el=10))), group="G", story=True)
        clip(rig0, "haul_rope", 1)
        clip(rig, "haul_rope", 1)
        at_frame(14)
        hold(rig, "closed")
        bpy.context.view_layer.update()
        rv.pair("G0", "The whole goblin", None, now, [new], (("hauling", dict(az=-60, el=10)), ("hauling, from behind", dict(az=150, el=14))), fresh=False)
    clip(rig0, "idle_alive", 1)
    clip(rig, "idle_alive", 1)
    at_frame(20)
    hold(rig, "loose")
    face(rig)
    bpy.context.view_layer.update()
    joint = lambda n: V(rig.matrix_world @ rig.pose.bones[n].head) - rv.HOME                  # noqa: E731
    hd = joint("head")
    H = lambda dx=0, dy=0, dz=0: (hd.x + dx, hd.y + dy, hd.z + dz)                            # noqa: E731
    P = lambda n, d=(0, 0, 0): tuple(joint(n) + V(d))                                         # noqa: E731
    items = (
        ("G1", "Head and face", "Sharper cheekbones, folds from nose to mouth, bags under the eyes, a jutting chin and lip, warts; the nose and cheeks are warmer, the hollows darker.", (("", dict(az=-22, el=4)),), H(0, -0.03, 0.19), 0.24, None),
        ("G2", "Eyes and lids", "A fifth larger, pale instead of orange, a wide dark pupil and one glint. Heavy lids with a crease, bushy brows on their own bones.", (("", dict(az=0, el=2)),), H(0, -0.12, 0.215), 0.115, None),
        ("G3", "Ears and earring", "Same leaf shape and bites. Veins in the cup, darker toward the tip, a tuft at the root, two rings and a bone stud.", (("", dict(az=12, el=4)),), H(0.24, 0, 0.25), 0.18, None),
        ("G4", "Teeth and tusks", "Uneven upper teeth, a lower row, thicker tusks with one chipped, a tongue.", (("", dict(az=-12, el=0)),), H(0, -0.13, 0.10), 0.10, None),
        ("G5", "Hood", "Russet cloth with folds and a stitched crown seam, a rolled pale hem round the face, a sewn patch, and a long tail with a bead that can swing.", (("", dict(az=-120, el=14)), ("front", dict(az=-25, el=12))), H(0, 0.03, 0.22), 0.29, None),
        ("G6", "Mantle", "Two layers of cut points with a pale hem instead of one torn edge, folds from the throat, a rolled collar and a brass brooch. Three bones move the hem.", (("", dict(az=-20, el=8)), ("back", dict(az=165, el=10))), P("chest", (0, 0, 0.05)), 0.26, None),
        ("G7", "Jerkin", "Dark leather, edged and laced across the belly, with studded tabs under the belt.", (("", dict(az=-15, el=2)),), P("spine", (0, -0.02, 0.04)), 0.21, None),
        ("G8", "Belt, buckle and loop", "Edge stitching, a real buckle with a tongue, the belt's tail tucked through a keeper. The loop for the taper sits where it does today.", (("", dict(az=8, el=6)), ("loop", dict(az=205, el=10))), P("hips", (0, -0.02, 0.10)), 0.17, None),
        ("G9", "Pouch", "A round bag with a flap, a strap and a bone toggle, and a second small one behind it.", (("", dict(az=50, el=6)),), P("pouch.1", (0.0, -0.01, -0.03)), 0.13, None),
        ("G10", "Rope coil", "Laid rope in three turns, bound with a strap, a loose frayed end.", (("", dict(az=-80, el=6)),), P("rope", (0, 0, -0.06)), 0.13, None),
        ("G11", "Bracers and wraps", "Bracers with rolled ends, two buckled straps and a back plate; shins wound in strips of cloth.", (("arm", dict(az=-60, el=6)),), P("lowerarm.r", (0, 0, -0.06)), 0.13, None),
        ("G12", "Hands", "A palm with knuckles, three jointed fingers and a thumb with claws, on bones that close. Today's hand is a fixed mitt.", (("", dict(az=-55, el=10)),), P("hand.r", (0, 0, -0.035)), 0.10, None),
        ("G13", "Breeches and patch", "Pale linen with pinched folds, rolled and tied at the knee, a stitched russet patch.", (("", dict(az=10, el=4)),), P("lowerleg.l", (-0.08, 0, 0.08)), 0.20, None),
        ("G14", "Feet", "Jointed toes with knuckles and longer claws, cloth strips over the instep.", (("", dict(az=-25, el=16)),), P("foot.l", (-0.08, -0.05, 0.03)), 0.18, None),
    )
    for i, title, text, views, c, r, _ in items:
        if want(i):
            f = ball_points(c, r * 0.62)
            rv.pair(i, title, text, now, [new], tuple((l, dict(v, focus=f)) for l, v in views), group="G", size=(520, 520))
            if i == "G11":
                rv.pair(i, title, text, now, [new], (("shin", dict(az=-20, el=8, focus=ball_points(P("foot.l", (0, 0, 0.07)), 0.085))),), fresh=False, size=(520, 520))
    if want("G15"):
        f = ball_points(P("hips", (0.05, 0.12, 0.10)), 0.13)
        rv.pair("G15", "Stagehand's kit", "New: a small mallet in a loop, a case with two spare tapers and a stick of chalk, along the back of the belt. No lettering.", now, [new], (("", dict(az=150, el=12, focus=f)),), group="G", size=(520, 520))
    if want("G16"):
        poses(new, rig, now)
    rest(rig, rig0)


def poses(new, rig, now):
    """G16: the new bones, one picture a pose."""
    title, text = "What the new bones do", "Not animation yet: the poses the new bones allow. The grip closes round a rope, the lids shut, the brows and eyes move apart from the head, the ears rise, droop and flatten, the hood's tail swings."
    freeze(rig)
    joint = lambda n: V(rig.matrix_world @ rig.pose.bones[n].head) - rv.HOME                  # noqa: E731
    sz = (360, 360)
    first = True
    def one(label, foc, r, **v):
        nonlocal first
        bpy.context.view_layer.update()
        rv.pair("G16", title, text, [], [new], ((label, dict(v, focus=ball_points(foc, r))),), group="G", size=sz, fresh=first, tb=0)
        first = False
    hp = tuple(joint("hand.r") + V((0, 0, -0.035)))
    for k in ("open", "loose", "closed"):
        hold(rig, k)
        one("grip " + k, hp, 0.062, az=-55, el=8)
    hold(rig, "loose")
    h = joint("head")
    fc = (h.x, h.y - 0.06, h.z + 0.19)
    for label, kw in (("rest", {}), ("blink", dict(blink=1)), ("half lids", dict(blink=0.5)), ("brows up", dict(brow=16)), ("brows down", dict(brow=-14, blink=0.25)), ("eyes left", dict(look=(26, 0))), ("eyes right", dict(look=(-26, 0)))):
        face(rig, **kw)
        one(label, fc, 0.13, az=0, el=2)
    for label, kw in (("ears up", dict(ears=24)), ("ears drooped", dict(ears=-38, blink=0.4)), ("ears flat", dict(ears=-62, brow=-10))):
        face(rig, **kw)
        one(label, (h.x, h.y, h.z + 0.18), 0.235, az=0, el=4)
    face(rig)
    for s, d in (("hood_tail.1", 24), ("hood_tail.2", 30)):
        rig.pose.bones[s].rotation_mode = "XYZ"
        rig.pose.bones[s].rotation_euler = (0, 0, math.radians(d))
    one("tail swung", (h.x, h.y + 0.05, h.z + 0.18), 0.20, az=150, el=8)
    for s in ("hood_tail.1", "hood_tail.2"):
        rig.pose.bones[s].rotation_euler = (0, 0, 0)


if __name__ == "__main__" or os.environ.get("GG_RUN") == "goblin":
    os.environ["GG_RUN"] = ""
    import importlib
    keep = {k: v for k, v in k2.PAINTS.items()}
    importlib.reload(k2)
    k2.PAINTS.update({k: v for k, v in keep.items() if k not in k2.PAINTS})
    importlib.reload(rv)
    steps = os.environ.get("GG_STEPS", "build shots").split()
    if "build" in steps:
        build()
    if "shots" in steps:
        with rv.studio():
            shots(os.environ.get("GG_IDS", "").split() or None)
        rv.look_sheet(os.environ.get("GG_IDS", "").split() or [f"G{i}" for i in range(17)], os.path.join(rv.WORK, "goblin.jpg"), cell=int(os.environ.get("GG_CELL", "300")), cols=3, stories=True, max_views=16)
