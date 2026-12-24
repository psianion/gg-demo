"""The island's sides under the new floor (floor_v5.py runs this): a course of old fitted masonry round the front, with a
buttress and a broken arch, crumbling into the rock the island tapers down in, its roots, and what floats below.

Only what the page's cameras can see is made with care: they stand in front and never pass behind."""
import math
import os
import random

import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import kit_v2 as k2
import world_kit_v4 as wk

V, TAU, T = Vector, math.tau, k2.T
STONE = ("#bcab88", "#d0c09c", "#a99b80", "#b0a798", "#c8b388")
ROCK = ("#a48b70", "#b5a084", "#97826b", "#bca98c")                # umber and warm earth, well on the way to stone,
GREY = ("#8f8b8c", "#9d9792")                                     # with cooler strata among it
KEEL = float(os.environ.get("V5_KEEL") or -3.4)                   # how deep the rock is drawn under the front; its last mass ends a hand lower, at -3.50.
#                                                                   No deeper: the homepage (Home.tsx, ISLE) leaves the island no more room below than the old one took
keeled = lambda z: z if z > -1.7 else -1.7 + (z + 1.7) * (KEEL + 1.7) / -3.32                       # noqa: E731    a depth as drawn for -5.02, for this keel
FRONT, INNER = 5.0, 4.62                                          # the wall stands on an octagon: its corners, and the middle of its sides


def frame(at, out):
    """x along the wall, y into it, z up; `at` on its face."""
    out = V((out[0], out[1], 0)).normalized()
    x = V((-out.y, out.x, 0))
    m = Matrix((x, -out, V((0, 0, 1)))).transposed().to_4x4()
    m.translation = V(at)
    return m


def block(b, M, size, r, paint, bev=0.035, wob=0.014, back=False):
    """A dressed block, its face bevelled and a little out of true: length, height, depth, the middle of its face at M."""
    L, H, D = size
    j = lambda k=1.0: r.uniform(-wob, wob) * k                                                    # noqa: E731
    o = [(-L / 2 + j(), 0.0, -H / 2 + j()), (L / 2 + j(), 0.0, -H / 2 + j()), (L / 2 + j(), 0.0, H / 2 + j()), (-L / 2 + j(), 0.0, H / 2 + j())]
    if r.random() < 0.35:                                         # a corner gone
        k = r.randrange(4)
        c = V(o[k])
        o[k] = tuple(c * r.uniform(0.80, 0.90) + V((0, 0.03, 0)))
    f = [(x * (1 - 2 * bev / L), -bev + j(0.8), z * (1 - 2 * bev / H)) for x, _, z in o]
    k = [(x * 0.97, D, z * 0.97) for x, _, z in o]
    v = f + o + k
    q, e = [[0, 1, 2, 3]], [0.0]
    for i in range(4):
        a = (i + 1) % 4
        q.append([4 + i, 4 + a, a, i]), e.append(0.75)
        q.append([8 + i, 8 + a, 4 + a, 4 + i]), e.append(0.0)
    if back:
        q.append([11, 10, 9, 8]), e.append(0.0)
    at = b.raw(v, q, paint, e, M)
    faced(b, at, [(x / L + 0.5, 0.5 - z / H) for x, _, z in f + o])


def faced(b, at, uv):
    """The front of a stone, eight points of it (its face, then its edge), lies on one whole painted block; its sides fold the painting back."""
    k = random.Random(at)                                         # its own luck: the wall's is not to be disturbed
    name, turn = "block%d" % k.randrange(4), k.random() < 0.5
    for i, (u, v) in enumerate(uv + [(0.5 + (u - 0.5) * 0.45, 0.5 + (v - 0.5) * 0.45) for u, v in uv[4:]]):
        b.uv[at + i] = (name, 1 - u if turn else u, v)


def chunk(b, M, size, r, paint, taper=0.88):
    """A squared mass of rock, its corners broken away."""
    x, y, z = (s / 2 for s in size)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k = taper if sz < 0 else 1.0
                c = V((sx * x * k, sy * y * k, sz * z))
                if r.random() < 0.38:                             # broken: three points where there was one
                    q = [r.uniform(0.12, 0.42) for _ in range(3)]
                    pts += [c - V((sx * x * q[0], 0, 0)), c - V((0, sy * y * q[1], 0)), c - V((0, 0, sz * z * q[2]))]
                else:
                    pts.append(c * r.uniform(0.93, 1.05))
    b.hull([M @ p for p in pts], paint, flat=0.10)


def crag(b, a, R, top, foot, w, r, drift=0.16):
    """The rock under a stretch of rim, down to `foot`: squared masses, each stepping in a little under the last."""
    n = max(1, round((top - foot) / 0.72))
    h = (top - foot) / n
    z = top
    for k in range(n):
        s = w * (1 - 0.13 * k) * r.uniform(0.88, 1.10)
        q = R - drift * k + r.uniform(-0.12, 0.10)
        t = a + r.uniform(-0.05, 0.05)
        e = h * (r.uniform(0.88, 1.12) if k < n - 1 else 1)
        M = Matrix.Translation((math.cos(t) * q, math.sin(t) * q, z - e / 2)) @ Matrix.Rotation(t + r.uniform(-0.28, 0.28), 4, "Z") @ Matrix.Rotation(r.uniform(-0.10, 0.10), 4, "X") @ Matrix.Rotation(r.uniform(-0.10, 0.10), 4, "Y")
        chunk(b, M, (s * 0.95, s, e * 1.10), r, r.choice(GREY if (k + int(a * 7)) % 3 == 1 else ROCK), 0.74 if k == n - 1 else 0.90)
        z = z - e if k < n - 2 else foot + h


def root(b, p, L, w, r, out):
    """A root: thick where it leaves the soil, bending as it goes, with a side root."""
    p, pts, first = V(p), [], len(b.f)
    sway = V((-out[1], out[0], 0)) * r.uniform(-0.3, 0.3)
    n = 5
    for k in range(n):
        t = k / (n - 1)
        pts.append(p + V((out[0], out[1], 0)) * (0.10 * math.sin(t * 2.4)) + sway * L * t * t + V((r.uniform(-0.035, 0.035), r.uniform(-0.035, 0.035), 0)) * (k > 0) + V((0, 0, -L * t)))
    b.tube(pts, [w, w * 0.95, w * 0.72, w * 0.45, 0.0], 4, ["bark_l", "bark_l", "bark", "bark"])
    k = r.choice((1, 2))
    s = pts[k] + (sway.normalized() if sway.length > 1e-4 else V((1, 0, 0))) * -0.16 * L + V((0, 0, -0.16 * L))
    b.tube([pts[k], s, s + V((0, 0, -0.17 * L))], [w * 0.55, w * 0.38, 0.0], 3, "bark")
    b.f[first:] = [f[::-1] for f in b.f[first:]]                  # a tube's faces come turned inward


def tilt(r, much=1.0):
    return Matrix.Rotation(r.uniform(-0.5, 0.5) * much, 4, "X") @ Matrix.Rotation(r.uniform(-0.5, 0.5) * much, 4, "Y") @ Matrix.Rotation(r.uniform(0, TAU), 4, "Z")


def build(pl, ruin, painting):
    b = k2.Build("sides", 9)
    b.uv = {}                                                     # point: (which painting, its place in it), for the dressed stones
    r = random.Random(17)
    corner = lambda k: (FRONT * math.cos(math.radians(22.5 + 45 * k)), FRONT * math.sin(math.radians(22.5 + 45 * k)))                          # noqa: E731
    # ---- the masonry: the octagon's sides from the left round the front to the right
    ARCH = (-1.02, 0.60)                                          # its middle along the front, and its span's half
    spans = {"left": (3, 0.42, 1.0), "front_left": (4, 0.0, 1.0), "front": (5, 0.0, 1.0), "front_right": (6, 0.0, 0.62)}
    courses = [(-0.38, 0.33), (-0.72, 0.36), (-1.09, 0.32), (-1.42, 0.34)]
    b.at(bone="crag_wall")
    for name, (k, lo, hi) in spans.items():
        A, B = V((*corner(k), 0)), V((*corner(k + 1), 0))
        L, way = (B - A).length, (B - A).normalized()
        out = V((way.y, -way.x, 0))
        for c, (top, h) in enumerate(courses):
            s = r.uniform(-0.3, 0.0)
            while s < L:
                w = r.uniform(0.46, 0.80)
                mid = s + w / 2
                t = mid / L
                s += w
                if mid - w / 2 < -0.05 or mid + w / 2 > L + 0.05:
                    w = max(0.22, min(mid + w / 2, L) - max(mid - w / 2, 0))
                    mid = max(0, min(L, mid))
                at = A + way * mid
                a = math.atan2(at.y, at.x)
                # how deep the wall still goes here: least where the rim is most broken
                deep = {"left": 0.5 + 1.9 * t, "front_left": 2.5 + 1.0 * t, "front": 3.9 - 1.3 * t, "front_right": 2.4 - 3.0 * t}[name]
                if not lo <= t <= hi or c + r.uniform(0, 0.7) > deep:
                    continue
                if name == "front" and abs(at.x - ARCH[0]) < ARCH[1] + 0.32 + w * 0.4 and c < 5:
                    continue                                      # the arch has its own stones
                push = r.uniform(-0.02, 0.05) + (0.06 if r.random() < 0.12 else 0)
                loose = ruin(a) * (1 if c > 0 else 0.4)
                M = frame(at + out * push + V((0, 0, top - h / 2)), out) @ Matrix.Rotation(r.uniform(-0.05, 0.05) * (0.3 + 1.6 * loose), 4, "Y") @ Matrix.Rotation(r.uniform(-0.05, 0.05) * loose, 4, "Z")
                block(b, M, (w - 0.022, h - 0.020, 0.36), r, r.choice(STONE))
    # the arch, in the front: nine stones, the right haunch fallen out, and its piers
    y0 = -INNER - 0.13
    cx, R0, R1, spring = ARCH[0], ARCH[1], ARCH[1] + 0.30, -1.46
    n = 9
    for k in range(n):
        if k in (6, 7):
            continue
        a0, a1 = math.pi * (1 - k / n) - 0.012, math.pi * (1 - (k + 1) / n) + 0.012
        key = 0.07 if k == 4 else 0.0
        p = [(cx + q * math.cos(a), spring + q * math.sin(a)) for q, a in ((R0 - key * 0.4, a0), (R0 - key * 0.4, a1), (R1 + key, a1), (R1 + key, a0))]
        slip = -0.05 if k == 5 else 0.0
        c = V((sum(x for x, _ in p) / 4, sum(z for _, z in p) / 4, 0))
        o = [(x, y0 - key, z + slip) for x, z in p]
        f = [(c.x + (x - c.x) * 0.86, y0 - key - 0.035, slip + c.y + (z - c.y) * 0.86) for x, z in p]
        q = [(x, y0 + 0.62, z + slip) for x, z in p]
        fs, e = [[0, 1, 2, 3]], [0.0]
        for i in range(4):
            j = (i + 1) % 4
            fs.append([4 + i, 4 + j, j, i]), e.append(0.75)
            fs.append([8 + i, 8 + j, 4 + j, 4 + i]), e.append(0.0)
        at = b.raw([V(p) for p in f] + o + q, fs, STONE[(k * 2 + 1) % 5] if k != 4 else "#c2b18f", e)
        faced(b, at, [(0.08, 0.92), (0.92, 0.92), (0.92, 0.08), (0.08, 0.08), (0, 1), (1, 1), (1, 0), (0, 0)])
    for side, rows in ((-1, 2), (1, 1)):
        for k in range(rows):
            h = 0.31
            x = cx + side * (R0 + 0.16 + 0.02 * (k % 2))
            block(b, frame((x, y0 + r.uniform(-0.02, 0.02), spring - 0.02 - h * (k + 0.5)), (0, -1)) @ Matrix.Rotation(r.uniform(-0.03, 0.03) * (1 + k), 4, "Y"), (0.40 - 0.05 * k * (side > 0), h - 0.02, 0.6), r, r.choice(STONE))
    for side in (-1, 1):                                          # the wall's filling over its shoulders
        for h, w, z in ((0.33, 0.42, -0.55), (0.32, 0.24, -0.89)):
            x = cx + side * (R1 + 0.13 + (0.0 if h > 0.25 else 0.06))
            block(b, frame((x, -INNER, z), (0, -1)), (w, h, 0.4), r, r.choice(STONE))
    # inside it: an old back wall, a step up to it, roots come through
    back = y0 + 0.72
    b.raw([(cx - R1, back + 0.05, -2.1), (cx + R1, back + 0.05, -2.1), (cx + R1, back + 0.05, -0.4), (cx - R1, back + 0.05, -0.4)], [[0, 1, 2, 3]], "#8a6f55")
    for c, z in enumerate((-0.86, -1.18, -1.50)):
        for k in range(2):
            x = cx + (k - 0.5) * 0.66 + (0.16 if c % 2 else -0.10)
            block(b, frame((x, back + r.uniform(-0.03, 0.02), z), (0, -1)), (0.62, 0.29, 0.2), r, r.choice(STONE))
    for y, z, w in ((back - 0.30, -1.80, 1.3), (back - 0.56, -2.02, 1.4)):
        b.box((w, 0.34, 0.24), T(cx, y, z), "#94866f")
    for x, L in ((-0.22, 0.62), (0.16, 0.42)):
        root(b, (cx + x, y0 + 0.42, -0.72), L, 0.030, r, (0.2, -1))
    # a buttress where the front turns to the right
    bx = V((*corner(6), 0)) * 0.985
    out = V((math.cos(math.radians(-67.5)), math.sin(math.radians(-67.5)), 0))
    for k, (z, h, w, d) in enumerate(((-0.49, 0.20, 0.62, 0.20), (-0.78, 0.36, 0.60, 0.30), (-1.16, 0.38, 0.68, 0.38), (-1.56, 0.40, 0.56, 0.40))):
        M = frame(bx + out * (d * 0.62) + V((0, 0, z)), out) @ Matrix.Rotation(r.uniform(-0.03, 0.03), 4, "Y")
        block(b, M, (w, h - 0.02, 0.7), r, STONE[(k + 1) % 5], bev=0.045)
    b.__exit__()
    # ---- the rock: broad masses under the rim, then narrower ones, to a point
    b.at(bone="crag_rock")
    # the front goes down in a keel, a little right of the middle; the flanks rise from it. (degrees, how far out, foot, breadth)
    for deg, R, foot, w in ((-172, 3.60, -2.10, 1.7), (-152, 3.62, -2.65, 1.7), (-133, 3.70, -3.35, 1.65), (-116, 3.78, -4.05, 1.6), (-99, 3.90, -4.78, 1.75), (-82, 3.95, -5.02, 1.8), (-66, 3.88, -4.30, 1.6), (-49, 3.82, -3.45, 1.65), (-31, 3.92, -2.70, 1.7), (-10, 3.98, -2.10, 1.8), (12, 4.0, -1.6, 1.9)):
        walled = deg < -40
        crag(b, math.radians(deg), R, (-2.02 if deg == -99 else -1.32) if walled else -0.42, keeled(foot), w, r, 0.14)
    for deg in (42, 74, 106, 138, 168):                           # the back, which only its own edge shows
        crag(b, math.radians(deg), 3.70, -0.42, -1.5, 1.95, r, 0.3)
    for x, y, foot, w in ((-1.9, -2.0, -3.5, 1.6), (0.3, -2.4, -4.40, 1.7), (2.0, -1.7, -3.3, 1.6), (0.0, -0.4, -3.4, 1.9)):
        crag(b, math.atan2(y, x), math.hypot(x, y), -1.8, min(-2.3, keeled(foot)), w, r, 0.1)
    for x, z, q in ((-2.9, -1.75, 0.50), (-1.75, -2.45, 0.55), (-0.35, -2.75, 0.48), (1.15, -2.55, 0.60), (2.9, -1.70, 0.5), (0.75, -3.35, 0.46), (-0.55, -3.75, 0.40)):      # smaller pieces lodged between the masses
        z = keeled(z)
        y = -math.sqrt(max(0.0, 4.62 ** 2 - x * x)) + 0.10 + (-1.7 - z) * 0.12
        chunk(b, Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(-0.5, 0.5), 4, "Z") @ Matrix.Rotation(r.uniform(-0.25, 0.25), 4, "X"), (q * 1.25, q, q * 0.8), r, r.choice(ROCK + GREY + STONE[:1]))
    b.hull([V((math.cos(i / 10 * TAU) * q, math.sin(i / 10 * TAU) * q, z)) for i in range(10) for q, z in ((4.15, -0.42), (3.4, -1.5), (1.6, max(-2.9, keeled(-3.9))))], "#6b5543", flat=0.3)
    for k in range(3, 7):                                         # the wall's dark heart, behind its joints
        p, q = (V((*corner(i), 0)) * 0.95 for i in (k, k + 1))
        if k == 5:                                                # not across the arch
            p = p.lerp(q, (cx + R1 - p.x) / (q.x - p.x))
        b.raw([p + V((0, 0, -1.75)), q + V((0, 0, -1.75)), q + V((0, 0, -0.30)), p + V((0, 0, -0.30))], [[0, 1, 2, 3]], "#5a4a40")
    # stones let into the soil where there is no wall
    for k in range(3):
        a = math.radians(r.uniform(-170, -10))
        q = r.uniform(0.05, 0.10)
        b.hull([V((math.cos(a) * 4.93, math.sin(a) * 4.93, r.uniform(-0.36, -0.24))) + V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.8))).normalized() * q for _ in range(8)], r.choice(STONE), flat=0.25)
    for k in range(5):
        a = math.radians(r.uniform(-32, 30) if k < 4 else r.uniform(150, 172))
        q = r.uniform(0.16, 0.30)
        b.hull([V((math.cos(a) * 4.62, math.sin(a) * 4.62, r.uniform(-0.75, -0.42))) + V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.8))).normalized() * q for _ in range(12)], r.choice(ROCK), flat=0.25)
    b.__exit__()
    # ---- roots, from the soil and over the stones
    b.at(bone="fringe_root")
    for k, deg in enumerate((-168, -150, -130, -76, -66, -52, -34, -10)):
        a = math.radians(deg + r.uniform(-3, 3))
        d = (math.cos(a), math.sin(a))
        L = r.uniform(0.8, 1.3) if k % 3 else r.uniform(1.6, 2.1)
        R = 5.06 if -160 < deg < -40 else 4.90
        root(b, (d[0] * R, d[1] * R, -0.20), L, r.uniform(0.050, 0.075), r, d)
    b.__exit__()
    # ---- adrift
    b.at(bone="boulder_loose")
    for x, y, z, kind, s in ((-3.45, -4.05, -1.75, "block", 0.40), (-2.75, -4.15, -3.35, "rock", 0.30), (3.55, -3.55, -1.95, "tile", 0.62), (4.35, -2.75, -2.55, "block", 0.36), (2.95, -4.0, -3.15, "block", 0.30), (4.80, -1.2, -1.85, "rock", 0.24), (-4.75, -1.9, -2.15, "tile", 0.46), (1.95, -3.9, -4.15, "rock", 0.22)):
        z = keeled(z)
        M = Matrix.Translation((x, y, z)) @ tilt(r)
        if kind == "block":
            chunk(b, M, (s * 1.35, s * 0.95, s * 0.85), r, r.choice(STONE), 0.95)
        elif kind == "rock":
            b.hull([V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * s for _ in range(13)], r.choice(ROCK), M, flat=0.25)
        else:                                                     # a tile, its turf still on it
            M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(-0.3, 0.3), 4, "X") @ Matrix.Rotation(r.uniform(-0.35, 0.35), 4, "Y") @ Matrix.Rotation(r.uniform(0, TAU), 4, "Z")
            h = s / 2
            top = [(-h, -h, 0), (h * 0.7, -h, 0), (h, -h * 0.5, 0), (h, h, 0), (-h * 0.6, h * 0.9, 0)]
            b.raw([(q * 0.88, w * 0.88, 0.05) for q, w, _ in top] + [(q, w, 0.0) for q, w, _ in top] + [(q * 1.0, w * 1.0, -0.07) for q, w, _ in top] + [(q * 0.45, w * 0.45, -0.32 * s / 0.6) for q, w, _ in top],
                  [[0, 1, 2, 3, 4]] + [[5 * k + 5 + i, 5 * k + 5 + (i + 1) % 5, 5 * k + (i + 1) % 5, 5 * k + i] for k in range(3) for i in range(5)] + [[19, 18, 17, 16, 15]],
                  ["#86ad38"] + ["#6a9a2e"] * 5 + ["#5b8429"] * 5 + ["#6b4632"] * 5 + ["#4c3029"], [0.0] + [0.5] * 5 + [0.0] * 11, M)
    b.__exit__()

    def post(o):
        """Darker the deeper it goes, cooler toward the point; the rock's own drift of clay and grey; moss on what looks up."""
        P, N, C = o["P"], o["N"], o["C"]
        moss = np.array(k2.lin("#6f9238"))
        for i in range(len(P)):
            nd = o["node"][i]
            if nd == "boulder_loose" or nd == "fringe_root":
                continue
            c = P[i].mean(0)
            g = noise.noise(V(c * 0.8)) * 0.5
            if nd == "crag_rock":
                warm = np.array((1.10, 0.99, 0.88)) if g > 0 else np.array((0.98, 1.0, 1.04))
                C[i, :, :3] *= 1 + (warm - 1) * min(1, abs(g) * 3.2)
                if math.sin(c[2] * 7.5 + 1.8 * noise.noise(V((c[0] * 0.6, c[1] * 0.6, 3)))) > 0.86 and N[i, 2] < 0.5:
                    C[i, :, :3] = C[i, :, :3] * 0.45 + np.array(k2.lin("#a5a09c")) * 0.60       # a paler, cooler stratum
            for k in range(3):
                z = P[i, k, 2]
                t = max(0.0, min(1.0, (z + 4.8) / 3.6))
                C[i, k, :3] *= 0.86 + 0.14 * t
                if abs(P[i, k, 0] - cx) < R0 + 0.02 and y0 + 0.08 < c[1] < y0 + 0.9 and z < -0.5:
                    C[i, k, :3] *= 0.80                           # in the arch's shade, but never lost in it
            if N[i, 2] > 0.45 and c[2] > -1.9 and noise.noise(V(c * 1.7) + V((9, 2, 4))) > -0.05:
                C[i, :, :3] = C[i, :, :3] * 0.4 + moss * 0.6
            if nd.startswith("crag"):                             # no stone so dark that the rain turns it black
                Y = C[i, :, :3] @ np.array((0.2126, 0.7152, 0.0722))
                C[i, :, :3] *= np.maximum(1.0, 0.27 / np.maximum(Y, 1e-3))[:, None]
    m = wk.bake(b, ao=0.24, reach=0.42, edge=0.55, rise=0.0, post=post, gain=1.08)
    m["uv"], m["nrm"] = on_the_painting(b, m, painting), np.repeat(m["N"][:, None], 3, 1)
    return m


def on_the_painting(b, m, fv):
    """Where each corner lies in the atlas; and the colours become tints over it. A dressed stone has its own face; the rest is laid on plane by plane,
    level lines level, so that the beds of the rock lie flat all round the island."""
    P, N, C, node = m["P"], m["N"], m["C"], m["node"]
    uv, name = np.zeros((len(P), 3, 2)), [None] * len(P)
    todo = []
    for i in range(len(P)):
        k = [b.uv.get(int(j)) for j in m["idx"][i]]
        if all(k):
            uv[i], name[i] = [fv.spot(*q) for q in k], k[0][0]
            continue
        c = C[i, :, :3].mean(0)
        green = c[1] > c[0] * 1.02
        name[i] = "moss" if green else "bark" if node[i] == "fringe_root" else "earth" if node[i] == "boulder_loose" and c[0] < 0.17 else "rock"
        todo.append(i)
    planes = {}
    for i in todo:                                                # triangles of one name that lie in one plane, near each other, are laid on together
        d = float(N[i] @ P[i].mean(0))
        for q in planes.setdefault(name[i], []):
            if q[0] @ N[i] > 0.9995 and abs(q[1] - d) < 0.003 and np.linalg.norm(q[2] - P[i].mean(0)) < 1.6:
                q[3].append(i)
                break
        else:
            planes[name[i]].append((N[i], d, P[i].mean(0), [i]))
    for region, qs in planes.items():
        for n, _, _, I in qs:
            uv[I] = fv.boxed(region, P[I].reshape(-1, 3), n).reshape(-1, 3, 2)
    over = 0
    for i in range(len(P)):
        t = np.maximum(C[i, :, :3], 0) / fv.MEAN[name[i]]
        over += t.max() > 1.001
        C[i, :, :3] = t / max(1.0, t.max())                       # its hue as it was meant
    print("sides: planes", {k: len(v) for k, v in planes.items()}, "; tints past white, let down whole: %.1f%%" % (100 * over / len(P)))
    return uv
