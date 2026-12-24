"""The island's floor, laid as tiles, and the land it grows into at the table.

    node live.mjs run floor_v5.py V5_RUN=build V5_SAVE=1        build, measure, write to out/v5/, save the scene
    node live.mjs run floor_v5.py V5_RUN=measure                build and measure only

The map's grid made solid: square tiles of 0.762 m, two to a map square, their rows parallel to the ruling of the sheet the
island docks on, one of them centred on the fire. Every tile lies on the plane that today's ground has under it, fitted
hardest at the places where something stands or treads, so nothing on the island has to move.

What is where (metres, Z up, the camp's front is -Y):
  turf_grass, turf_court, turf_bed       the tiles, the paving with its stepping slabs, and the bed the joints end on
  fringe_sod, fringe_root                the sod hanging over the rim with the soil under it, and the roots
  crag_wall, crag_rock, boulder_loose    the old masonry, the rock it stands on, and what floats below
The land is new ground only: it stands round the island and mends its rim, and the island stays as it is in the middle.
Each of its tiles carries _RISE (s0, s1, drop) at every point: the land's scale at which it starts up, the one at which
it is there, and how far below its place it waits (under the sheet, which lies a metre down).

Everything is painted: ground_atlas_v5.py makes the pictures first (sh out/v4/py ground_atlas_v5.py), and each face here is laid on a part of
them (a grass tile on one of four, turned and flipped as its cell will have it; a paving stone cut out of the one great slab; a dressed
block on one of four faces). The colours worked out below are what a face should look like as a whole: they go into the file as a tint,
divided by the mean of the painting under them.
V5_KIT=1 puts them on the page as well. V5_TO=<folder in out/v5> writes there instead, and stands the result in the scene as v5_<folder>_island and v5_<folder>_land.
"""
import importlib
import json
import math
import os
import random
import shutil
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector, geometry, noise
from mathutils.bvhtree import BVHTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
RUN, TO = os.environ.get("V5_RUN", ""), os.environ.get("V5_TO", "")
os.environ["V5_RUN"] = os.environ["V5_TO"] = ""
os.environ["GG_RUN"] = ""
import world_make_v4 as wm  # noqa: E402

importlib.reload(wm)
import floor_sides_v5 as fs  # noqa: E402

importlib.reload(fs)
k2, wk = wm.k2, wm.wk
gw, ex, sm, lin = wk.gw, wk.ex, wm.sm, wm.lin
V, TAU = Vector, math.tau
OUT = os.path.join(HERE, "out", "v5", TO)
PAINT = os.path.join(HERE, "out", "v5", "ground")                  # the painted atlas and what is where in it
WAS = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "backup-before", "story-v1", "public", "models", "kit"))
CELL, HALF = 0.762, 0.381
FIRE = (0.3, -0.5)
ORIGIN = (FIRE[0] - HALF, FIRE[1] - HALF)                         # the corner of cell (0, 0), the one under the fire
RIM = 5.1                                                         # the page's rim: a tile at r is reached when s is r / RIM
GAP = 0.016                                                       # the joint the floor was laid with, by which every tile found its height
STONES, LAWN = 0.011, -0.002                                      # and what is left of it: between stones; between tiles of grass, which close over it
SHEET = -1.0
SEED = 17                                                         # how the floor fell out: which stones cracked, which tiles sank
NOTCH = (0.47, 0.75, -4.79)                                        # where the dock's rope goes over the edge (dock.json at.lip) it has worn the lip away: from x, to x, back to y


def worn(p):
    """An outline with the rope's notch cut out of its corner, if it has one there."""
    x0, x1, y1 = NOTCH
    out = []
    p = [np.asarray(q, float) for q in p]
    for q in p:
        if not (x0 < q[0] < x1 and q[1] < y1 - 0.02):
            out.append(q)
        elif min(k[0] for k in p) < x0:                           # its right-hand corner, going round to the left
            out += [np.array((x0, q[1])), np.array((x0, y1)), np.array((q[0], y1))]
        else:
            out += [np.array((q[0], y1)), np.array((x1, y1)), np.array((x1, q[1]))]
    return np.array(out)


def n2(x, y, f, s=0.0):
    return noise.noise(V((x * f + s, y * f - 1.7 * s, 0.3 + s)))


def J(name):
    return json.load(open(os.path.join(WAS, name), encoding="utf8"))


# ---------------------------------------------------------------- today's ground
def zup(p):
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1).astype(float)


def read(name):
    """[(node, triangles (n, 3, 3), colour a triangle)] of a file whose nodes are only moved."""
    j, b = gw.read(os.path.join(WAS, name))
    out = []
    for n in j["nodes"]:
        if "mesh" in n:
            p = j["meshes"][n["mesh"]]["primitives"][0]
            i = ex.values(j, b, p["indices"]).ravel()
            q = ex.values(j, b, p["attributes"]["POSITION"]).astype(float) + np.array(n.get("translation", [0, 0, 0]))
            c = ex.values(j, b, p["attributes"]["COLOR_0"])[:, :3] / 65535
            out.append((n["name"], zup(q[i]).reshape(-1, 3, 3), c[i].reshape(-1, 3, 3).mean(1)))
    return out


class Field:
    """Heights (and what is earth) of triangles, on a square raster; nan where there is no ground."""

    def __init__(self, T, C, half, step):
        self.half, self.step = half, step
        n = self.n = int(round(2 * half / step)) + 1
        self.z, self.dirt = np.full((n, n), np.nan), np.zeros((n, n))
        for t, c in zip(T, C):
            a, b, d = t
            lo = np.maximum(0, np.ceil((t[:, :2].min(0) + half) / step)).astype(int)
            hi = np.minimum(n - 1, np.floor((t[:, :2].max(0) + half) / step)).astype(int)
            if (hi < lo).any():
                continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1) * step - half, np.arange(lo[1], hi[1] + 1) * step - half, indexing="ij")
            k = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
            if abs(k) < 1e-9:
                continue
            u = ((b[1] - d[1]) * (X - d[0]) + (d[0] - b[0]) * (Y - d[1])) / k
            v = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / k
            z = u * a[2] + v * b[2] + (1 - u - v) * d[2]
            s = (slice(lo[0], hi[0] + 1), slice(lo[1], hi[1] + 1))
            on = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & ~(self.z[s] >= z)
            self.z[s] = np.where(on, z, self.z[s])
            self.dirt[s] = np.where(on, float(c[0] > c[1]), self.dirt[s])

    def ij(self, p):
        return tuple(np.clip(np.round((np.asarray(p)[..., k] + self.half) / self.step).astype(int), 0, self.n - 1) for k in (0, 1))

    def at(self, p):
        return self.z[self.ij(p)]


def exact(T, P):
    """The top of triangles T over each of P (n, 2), exactly; nan where there is none."""
    tree = BVHTree.FromPolygons([V(p) for p in T.reshape(-1, 3)], np.arange(len(T) * 3).reshape(-1, 3).tolist())
    out = np.full(len(P), np.nan)
    for i, (x, y) in enumerate(P):
        for e in (0.0, 2e-5):                                     # a ray down a seam may slip between two faces
            h = tree.ray_cast(V((x + e, y + e * 0.7, 9)), V((0, 0, -1)))
            if h[0]:
                out[i] = h[0].z
                break
    return out


def contacts(T):
    """Every place on today's ground where something stands or treads: (n, 2), heights, what it is."""
    P, tag = [], []
    lay, table = J("layout.json"), J("table.json")
    for i in lay["instances"]:
        if i["slot"] not in ("island", "cloud", "d20", "rubble"):
            P.append(i["pos"][:2]), tag.append("piece " + i["slot"])
    for k in ("puddles", "perches"):
        for p in lay["life"][k]:
            P.append(p[:2]), tag.append(k)
    for k, s in table["table"]["squares"].items():
        P.append(s["at"][:2]), tag.append("square " + k)
    done = len(P)

    def walk(o, name):
        if isinstance(o, dict):
            if all(k in o for k in "xyz") and isinstance(o["x"], list) and "cloud" not in name and "look" not in name:
                a = np.stack([np.array(o[k], float) for k in "xyz"], 1)
                g = exact(T, a[:, :2])
                for q, h in zip(a, g):
                    if h == h and (q[2] - h < 0.13 or name.startswith("dock")):
                        P.append(q[:2].tolist()), tag.append(name)
            for k in o:
                walk(o[k], name + " " + k)
        elif isinstance(o, list) and len(o) < 12:
            for i, k in enumerate(o):
                walk(k, f"{name} {i}")
    for n, o in (("dock", J("dock.json")), ("chips", J("chips.json")), ("table", table)):
        walk(o, n)
    P = np.array(P, float)
    _, one = np.unique(P.round(3), axis=0, return_index=True)
    one = np.array(sorted(set(one) | set(range(done))))
    Z = exact(T, P[one])
    ok = Z == Z
    return P[one][ok], Z[ok], [tag[i] for i in one[ok]]


# ---------------------------------------------------------------- plane shapes
def area(p):
    p = np.asarray(p)
    q = np.roll(p, -1, 0)
    return 0.5 * float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def inset(p, w):
    """The outline drawn in by w (a number, or one an edge), counter-clockwise."""
    p = np.asarray(p, float)
    n = len(p)
    w = np.full(n, w) if np.isscalar(w) else np.asarray(w, float)
    d = np.roll(p, -1, 0) - p
    L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    m = np.stack([-d[:, 1], d[:, 0]], 1) / L
    out = np.zeros_like(p)
    for i in range(n):
        a, b = m[i - 1], m[i]
        k = a[0] * b[1] - a[1] * b[0]
        if abs(k) < 0.08:
            out[i] = p[i] + (a * w[i - 1] + b * w[i]) / 2
        else:
            out[i] = p[i] + np.array([w[i - 1] * b[1] - w[i] * a[1], w[i] * a[0] - w[i - 1] * b[0]]) / k
    return out


def inside(p, q):
    """Which of q lie in the outline p."""
    p, q = np.asarray(p), np.atleast_2d(q)
    a, b = p, np.roll(p, -1, 0)
    k = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        c = (y0 > q[:, 1]) != (y1 > q[:, 1])
        k ^= c & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / ((y1 - y0) or 1e-12) + x0)
    return k


def rect(x0, y0, x1, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


def split(p, at, way, r, jag=0.05, gap=0.006, bends=2):
    """The outline in two along a broken line through `at`: (left of the way, right of it)."""
    way = np.array(way, float) / np.linalg.norm(way)
    nor = np.array([-way[1], way[0]])
    s = (np.asarray(p) - at) @ nor
    L, R, cut = [], [], []
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        (L if s[i] >= 0 else R).append(a)
        if (s[i] >= 0) != (s[(i + 1) % len(p)] >= 0):
            c = a + (b - a) * (s[i] / (s[i] - s[(i + 1) % len(p)]))
            cut.append((c, len(L), len(R)))
            L.append(c), R.append(c)
    if len(cut) != 2 or len(L) < 3 or len(R) < 3:
        return None
    a, b = cut[0][0], cut[1][0]
    mid = [a + (b - a) * ((k + 1) / (bends + 1) + r.uniform(-0.08, 0.08)) + nor * r.uniform(0.4, 1) * jag * (1 if (k + r.randint(0, 1)) % 2 else -1) for k in range(bends)]
    res = []
    for poly, i0, i1 in ((L, cut[0][1], cut[1][1]), (R, cut[0][2], cut[1][2])):
        # the cut is the edge between its two ends: put the bends there, in the right order
        q = [np.array(x) for x in poly]
        if i1 == i0 + 1:
            q[i0 + 1:i0 + 1] = mid
        else:
            q += mid[::-1]
        res.append(np.array(q))
    out = []
    for q in res:
        if area(q) < 0.012:
            return None
        out.append(inset(q, gap / 2))
    return out


def chip(p, r, prob, lo, hi):
    """Corners knocked off."""
    p, out = np.asarray(p), []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if r.random() < prob and min(lu, lv) > 0.12:
            out += [b + u / lu * min(lu * 0.4, r.uniform(lo, hi)), b + v / lv * min(lv * 0.4, r.uniform(lo, hi))]
        else:
            out.append(b)
    return np.array(out)


def tess(p):
    """Triangles over an outline that may turn in on itself, counter-clockwise."""
    t = geometry.tessellate_polygon([[V((x, y, 0)) for x, y in p]])
    out = []
    for a, b, c in t:
        k = (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[c][0] - p[a][0]) * (p[b][1] - p[a][1])
        if abs(k) > 1e-7:
            out.append((a, b, c) if k > 0 else (a, c, b))
    return out


class Plane:
    """z = a x + b y + c, about a middle."""

    def __init__(self, mid, a, b, c):
        self.mid, self.a, self.b, self.c = np.array(mid, float), a, b, c

    def __call__(self, p):
        p = np.asarray(p, float)
        return self.a * (p[..., 0] - self.mid[0]) + self.b * (p[..., 1] - self.mid[1]) + self.c

    def moved(self, dz=0.0, da=0.0, db=0.0):
        return Plane(self.mid, self.a + da, self.b + db, self.c + dz)


# ---------------------------------------------------------------- triangles with their colours
ATLAS = json.load(open(os.path.join(PAINT, "atlas.json")))
MEAN = {k: np.array(v) for k, v in ATLAS["mean"].items()}


def spot(region, u, v):
    """A place in a surface's own square (0 to 1, v down from its top) as one in the whole picture (v up from its foot)."""
    x, y, w, h = ATLAS["regions"][region]
    return (x + np.clip(u, 0, 1) * w) / ATLAS["size"], 1 - (y + np.clip(v, 0, 1) * h) / ATLAS["size"]


def luck(*k):
    """Four numbers that belong to a place: what is chosen by them does not disturb how the floor fell out."""
    r = random.Random("%s" % (tuple(round(float(x), 2) + 0.0 for x in k),))
    return r.random(), r.random(), r.random(), r.random()


class Skin:
    """How a surface lies on the painting: at(points (n, 2 or 3)) gives their places in it."""

    def __init__(self, region, fn):
        self.region, self.fn = region, fn

    def at(self, p):
        return np.stack(spot(self.region, *self.fn(np.asarray(p, float))), -1)


def turned(u, v, k):
    """A square turned by quarters and perhaps flipped: k 0 to 7."""
    if k & 4:
        u = 1 - u
    return ((u, v), (v, 1 - u), (1 - u, 1 - v), (1 - v, u))[k & 3]


def lawn(x, y, shift=(0, 0)):
    """The painting for the grass in the cell a place is in."""
    c = np.array(corner(*cell_of(x, y))) + shift
    a, b, _, _ = luck(*cell_of(x, y), 3)
    k = int(b * 8)
    return Skin("grass%d" % int(a * 4), lambda p: turned((p[..., 0] - c[0]) / CELL, (p[..., 1] - c[1]) / CELL, k))


def carve(poly, region="stone"):
    """A stone cut out of the great slab: somewhere, turned as it comes; as large as life."""
    lo, hi = np.asarray(poly).min(0) - 0.01, np.asarray(poly).max(0) + 0.01
    a, b, c, _ = luck(*lo, 7)
    full = ATLAS["regions"][region][2] / ATLAS["ppm"]
    size = max(full, *(hi - lo))
    o = lo - np.array((a, b)) * np.maximum(0, size - (hi - lo))
    k = int(c * 8)
    return Skin(region, lambda p: turned((p[..., 0] - o[0]) / size, (p[..., 1] - o[1]) / size, k))


def boxed(region, P, N, whole=None):
    """Flat on whichever way a face looks, a patch of the painting somewhere in the region; its level lines level. P (n, 3) the points of one plane."""
    N = np.asarray(N, float)
    s = np.array((-N[1], N[0], 0.0)) if abs(N[2]) < 0.85 else np.array((1.0, 0, 0))
    s /= max(np.linalg.norm(s), 1e-9)
    q = np.stack([P @ s, P @ np.cross(N, s)], 1)
    lo, hi = q.min(0), q.max(0)
    _, _, w, h = ATLAS["regions"][region]
    size = np.array((w, h)) / ATLAS["ppm"] * (whole or 1.0)
    k = max(1.0, *((hi - lo) / size))
    a, b, c, _ = luck(*P.mean(0), 5)
    room = 1 - (hi - lo) / size / k
    u = (q - lo) / size / k + np.array((a, b)) * room
    return np.stack(spot(region, 1 - u[:, 0] if c < 0.5 else u[:, 0], 1 - u[:, 1]), 1)


UP = (0.0, 0.0, 1.0)


class Mesh:
    """Triangles with their colours. skin: what the next ones are painted with; a Skin lies on the ground plan, a name alone is laid on
    each face as it stands."""

    def __init__(self):
        self.P, self.C, self.node, self.rise, self.uv, self.nrm = [], [], [], [], [], []
        self.now = (0.0, 0.0, 0.0)
        self.skin = "earth"

    def tri(self, a, b, c, ca, cb, cc, node, uv=None, n=None):
        """uv: (region, three places in the picture) if they are not the skin's own; n: the way each corner faces, if the face is not flat."""
        if n is not None and np.cross(np.subtract(b, a), np.subtract(c, a)) @ np.sum(n, 0) < 0:       # its front is the side its normals say: the page turns the light round on a back
            u = uv or ((self.skin.region, self.skin.at(np.array((a, b, c), float))) if isinstance(self.skin, Skin) else (self.skin, boxed(self.skin, np.array((a, b, c), float), UP)))
            b, c, cb, cc, uv, n = c, b, cc, cb, (u[0], [u[1][0], u[1][2], u[1][1]]), [n[0], n[2], n[1]]
        self.P.append((a, b, c)), self.node.append(node), self.rise.append(self.now)
        s = self.skin
        if uv is None:
            q = np.array((a, b, c), float)
            if isinstance(s, Skin):
                uv = (s.region, s.at(q))
            else:
                uv = (s, boxed(s, q, wk.flat(q[None])[0]))
        self.C.append(np.array((ca, cb, cc)) / MEAN[uv[0]])
        self.uv.append(uv[1]), self.nrm.append(n)

    def quad(self, a, b, c, d, ca, cb, cc, cd, node, uv=None, n=None):
        s = self.skin
        if uv is None:
            q = np.array((a, b, c, d), float)
            uv = (s.region, s.at(q)) if isinstance(s, Skin) else (s, boxed(s, q, wk.flat(q[None, :3])[0]))
        r, u = uv
        n = n or (None,) * 4
        full = lambda *k: None if n[0] is None else [n[i] for i in k]                             # noqa: E731
        self.tri(a, b, c, ca, cb, cc, node, (r, [u[0], u[1], u[2]]), full(0, 1, 2)), self.tri(a, c, d, ca, cc, cd, node, (r, [u[0], u[2], u[3]]), full(0, 2, 3))

    def done(self):
        P, C = np.array(self.P, float), np.array(self.C, float)
        top = C.max((1, 2), keepdims=True)
        print("tints past white, let down whole: %.1f%% of the faces, the most by %.2f" % (100 * (top > 1.001).mean(), top.max()))
        C = np.maximum(C, 0) / np.maximum(top, 1)                 # its hue as it was meant, a breath darker
        k = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 2e-7
        self.kept = np.array(self.rise, float)[k]
        n = int(k.sum())
        N = wk.flat(P)
        own = np.array([[f] * 3 if q is None else q for f, q in zip(N, self.nrm)], float)
        own /= np.linalg.norm(own, axis=2, keepdims=True)
        return dict(idx=np.zeros((n, 3), int), P=P[k], N=N[k], C=np.concatenate([C[k], np.full((n, 3, 1), 0.03)], 2), node=[x for x, q in zip(self.node, k) if q], glow=[""] * n,
                    uv=np.array(self.uv, float)[k], nrm=own[k])


def join(*ms):
    r = wk.join(*ms)
    r["uv"], r["nrm"] = (np.concatenate([m[k] for m in ms]) for k in ("uv", "nrm"))
    return r


def only(m, keep):
    r = wk.only(m, keep)
    r["uv"], r["nrm"] = m["uv"][keep], m["nrm"][keep]
    return r


# ---------------------------------------------------------------- colours
G = {k: lin(v) for k, v in dict(g="#66903a", l="#8cac4a", y="#9cab4c", c="#618c45", d="#36602c", lip="#789c40").items()}
S = {k: lin(v) for k, v in dict(s="#b8ac94", l="#d0c4a8", c="#9c9d9a", d="#8f8779", w="#c2a985", moss="#74893f", moss_d="#566b34", wet="#7a7866", soot="#4a4039", groove="#5d5545").items()}
E_ = {k: lin(v) for k, v in dict(e="#94704f", l="#ae8a64", d="#775840", dd="#4c382b").items()}
mix = lambda a, b, t: a * (1 - t) + b * t                                                         # noqa: E731


def green(x, y, own=0.0):
    """The lawn's drift: four greens in patches a few tiles across, never tile by tile. own (a tile's, small) frays the patches' edges."""
    a, b, c = n2(x, y, 0.27, 1) + own, n2(x, y, 0.38, 7) + own * 0.7, n2(x, y, 0.21, 13)
    col = G["g"]
    col = mix(col, G["c"], 0.95 * sm(0.5 - 4.2 * (a + 0.10)))
    col = mix(col, G["l"], 0.95 * sm(0.5 + 3.8 * (a - 0.08)))
    col = mix(col, G["y"], 0.90 * sm(0.5 + 4.2 * (b - 0.13)) * sm(0.5 + 4.0 * (a + 0.10)))
    col = mix(col, mix(G["g"], G["l"], 0.35), 0.58 * sm((math.hypot(x, y) - 5.6) / 5.0))         # calmer the farther out: seen from above, strong patches of tiles read as a board
    col = col * (1 + 0.16 * c)
    return np.array((max(col[0], 0.58 * col[1]), col[1], min(col[2], 0.24 * col[1])))           # never cold: a green with too little red in it goes teal over the painting


def grey(x, y, r):
    a = n2(x, y, 0.45, 21)
    col = mix(S["s"], S["l"], 0.75 * sm(0.5 + 2.2 * a))
    k = r.random()
    if n2(x, y, 0.55, 77) + r.uniform(-0.12, 0.12) > 0.17:        # where the water stands: darker, a breath of green in it
        return mix(col, S["wet"], 0.80)
    if k < 0.17:
        col = mix(col, S["c"], 0.85)
    elif k < 0.30:
        col = mix(col, S["d"], 0.75)
    elif k < 0.42:
        col = mix(col, S["w"], 0.60)
    return col


# ---------------------------------------------------------------- one tile
def slab(m, poly, z, node, top, edge, wall, w=0.045, drop=0.010, depth=0.06, crown=None, r=None, foot=None, tops=None, jitter=0.035, lip=None, side="moss"):
    """A tile: its flat top, the worn edge that rolls over into its sides, and these down to the bed. top(x, y, k) gives the colour, k 0 at the edge and 1
    in the middle; edge and wall are the edge's lower line and the foot of the side. foot(i) may send one side deeper than the rest. The top lies on
    m.skin as that is; lip is the strip its edge is cut from, if it has one of its own; side what its sides are painted with."""
    r = r or random
    q = inset(poly, w)
    if area(q) < 0.3 * area(poly) or min(np.linalg.norm(q - np.roll(q, -1, 0), axis=1)) < 0.004:
        q = inset(poly, w * 0.45)
    n, zq, zp = len(poly), z(q), z(np.asarray(poly)) - drop
    A = [(*q[i], zq[i]) for i in range(n)]
    B = [(*poly[i], zp[i]) for i in range(n)]
    cA = [top(*q[i], 0.0) for i in range(n)]
    up = np.array((-z.a, -z.b, 1.0))
    up /= np.linalg.norm(up)
    if crown is not None:                                         # (what the floor's hand once shook out for a middle is still drawn, so that every tile after this one lies as it did)
        r.uniform(-0.09, 0.09), r.uniform(-0.09, 0.09)
        for i in range(n):
            r.uniform(-jitter, jitter)
    for a, b, c in tess(q):
        if crown is None:
            r.uniform(-jitter, jitter)
        m.tri(A[a], A[b], A[c], cA[a], cA[b], cA[c], node, n=(up, up, up))
    skin, run = m.skin, luck(*np.mean(poly, 0), 9)[0]
    for i in range(n):
        a = (i + 1) % n
        k = 1 + r.uniform(-jitter, jitter)
        d = d_ = poly[a] - poly[i]
        L = math.hypot(*d)
        if foot is None and -d[0] > 0.7 * L:
            deep = 0                                              # a side that faces away from every camera is not made
        else:
            deep = depth
        over = up + np.array((d[1], -d[0], 0.0)) / max(L, 1e-9) * 0.75        # the light rolls over the edge: no crease, no line
        uv = None
        if lip:                                                   # along the strip, as long as the side is
            e = L * ATLAS["ppm"] / ATLAS["regions"][lip][2]
            u = (run + 0.37 * i) % max(1e-6, 1 - e) if e < 1 else 0.0
            t = w * 0.8 / max(L, 0.05) * e
            uv = (lip, np.stack(spot(lip, np.array((u, u + e, u + e - t, u + t)), np.array((1.0, 1.0, 0.0, 0.0))), 1))
        m.quad(B[i], B[a], A[a], A[i], edge * k, edge * k, cA[a], cA[i], node, uv, (over, over, up, up))
        d = foot(i) if foot else deep
        if d <= 0:
            continue
        D0, D1 = (*poly[i], zp[i] - d), (*poly[a], zp[a] - d)
        m.skin = side if d < 0.5 or side == "sod" else "earth"
        uv = None
        if m.skin == "sod":                                       # grass hangs over its own side
            e, t = L * ATLAS["ppm"] / ATLAS["regions"]["sod"][2], min(0.98, d / 0.45 + 0.12)
            u = (run + 0.29 * i) % max(1e-6, 1 - e)
            uv = ("sod", np.stack(spot("sod", np.array((u, u + e, u + e, u)), np.array((t, t, 0.08, 0.08))), 1))
        soft = up * (1.3 if side == "sod" else 0.6) + np.array((d_[1], -d_[0], 0.0)) / max(L, 1e-9)      # lit as the turf round it is, or the step would be a dark line
        m.quad(D0, D1, B[a], B[i], wall, wall, wall if side == "sod" else edge * 0.92, wall if side == "sod" else edge * 0.92, node, uv, (soft,) * 4)
        m.skin = skin


def grass_tile(m, poly, z, r, node="turf_grass", v=None, foot=None, worn=0.0, depth=0.06, wall=None, shift=(0, 0)):
    c = np.asarray(poly).mean(0)
    v = v if v is not None else 1 + r.uniform(-0.08, 0.07)
    v = 1 + (v - 1) * (2.4 if area(poly) > 0.4 else 0.6)                                         # a tile parts from its neighbours by tone, for no line does it
    f = r.uniform(-0.08, 0.08)
    own = mix(green(*c, f), E_["l"], worn) * v

    def top(x, y, k):                                             # the drift runs on through a tile; what is its own is only a shade
        return mix(own, mix(green(x, y, f * 0.5), E_["l"], worn) * v, 0.55)
    m.skin = lawn(*(c - shift), shift)
    poly = inset(poly, (LAWN - GAP) / 2)
    slab(m, poly, z, node, top, own * 0.79, own * 0.84 if wall is None else wall, w=r.uniform(0.045, 0.06) * 0.72, drop=0.006, depth=depth, crown=0.004, r=r, foot=foot,
         side="sod" if wall is None else "earth")


def stone_tile(m, poly, z, r, node="turf_court", moss=0.0, soot=None, col=None, w=None, depth=0.06, foot=None, drop=0.008):
    c = np.asarray(poly).mean(0)
    own = (grey(*c, r) if col is None else col) * (1 + r.uniform(-0.09, 0.09))

    t = r.uniform(0, TAU)
    size = max(math.sqrt(abs(area(poly))), 0.1)
    lean = np.array((math.cos(t), math.sin(t))) * r.uniform(0.10, 0.20) / size

    def top(x, y, k):
        q = own * (1 + float(lean @ (np.array((x, y)) - c)))      # never one value from end to end
        q = mix(q, S["moss"], 0.22 * moss)
        if soot:
            q = mix(q, S["soot"], soot(x, y))
        return q
    edge = mix(own * 0.98, S["moss"], 0.55 * min(1.0, moss * 1.3))
    if soot:
        edge = mix(edge, S["soot"] * 0.9, soot(*c))
    m.skin = carve(poly)
    poly = inset(poly, (STONES - GAP) / 2)
    slab(m, poly, z, node, top, edge, mix(S["groove"], S["moss_d"], min(1.0, moss * 1.5)) * 0.8, w=w or r.uniform(0.026, 0.042), drop=drop, depth=depth, crown=-0.002 if len(poly) < 7 else None, r=r, foot=foot, jitter=0.03, lip="lap" if moss >= 0.3 else "edge")


# ---------------------------------------------------------------- the plan
def cell_of(x, y):
    return int(math.floor((x - ORIGIN[0]) / CELL)), int(math.floor((y - ORIGIN[1]) / CELL))


def corner(i, j):
    return ORIGIN[0] + i * CELL, ORIGIN[1] + j * CELL


def ruin(a):
    """How far gone the rim is at an angle: worst to the right of the path's lip, sound at the back and left."""
    d = abs((a - math.radians(-38) + math.pi) % TAU - math.pi)
    e = abs((a - math.radians(-141) + math.pi) % TAU - math.pi)
    return max(0.10, 1 - d / 0.95, 0.45 * (1 - e / 0.4))


class Plan:
    """What lies in which cell."""

    def __init__(self):
        self.r = random.Random(24)
        isle = read("island__lp.glb")
        self.T = np.concatenate([P for n, P, C in isle if n.startswith("turf")])
        C = np.concatenate([C for n, P, C in isle if n.startswith("turf")])
        self.was = np.concatenate([P for _, P, _ in isle]).reshape(-1, 3)
        self.field = Field(self.T, C, 5.8, 0.04)
        land = read("land__grow.glb")[0]
        up = wk.flat(land[1])[:, 2] > 0.2
        self.far = Field(land[1][up], land[2][up], 36.0, 0.15)
        self.P, self.Z, self.tag = contacts(self.T)
        self.stays = np.array([t not in ("piece grass", "piece flowers") for t in self.tag])     # the tufts and flowers are set anew on this floor
        self.rim()
        self.kinds()

    # the outline, on quarter tiles
    def rim(self):
        lo, hi = self.was.min(0), self.was.max(0)
        self.fine = set()
        for a in range(-16, 17):
            for b in range(-16, 17):
                x, y = ORIGIN[0] + a * HALF, ORIGIN[1] + b * HALF
                q = rect(x, y, x + HALF, y + HALF)
                if np.linalg.norm(q, axis=1).max() > 5.475 or x < lo[0] - 0.06 or x + HALF > hi[0] + 0.02 or y < lo[1] - 0.06 or y + HALF > hi[1] + 0.10:
                    continue
                self.fine.add((a, b))
        o = trace(self.fine, ORIGIN, HALF)
        k = next(i for i in range(len(o)) if o[i][1] == o[(i + 1) % len(o)][1] < -4 and o[i][0] < NOTCH[0] and o[(i + 1) % len(o)][0] > NOTCH[1])
        self.outline = np.insert(o, k + 1, [(NOTCH[0], o[k][1]), (NOTCH[0], NOTCH[2]), (NOTCH[1], NOTCH[2]), (NOTCH[1], o[k][1])], axis=0)
        self.cells = sorted({(a // 2, b // 2) for a, b in self.fine})

    def fit(self, poly, most=0.004, tilt=0.16):
        """The plane under an outline: today's ground all over it, and hardest where something stands. Gives also what it misses by."""
        poly = np.asarray(poly)
        lo, hi = poly.min(0), poly.max(0)
        g = np.stack(np.meshgrid(np.linspace(lo[0], hi[0], 13), np.linspace(lo[1], hi[1], 13)), -1).reshape(-1, 2)
        g = g[inside(poly, g)]
        z = self.field.at(g * np.minimum(1, 4.75 / np.linalg.norm(g, axis=1))[:, None])     # past that today's turf rolls over into its lip
        g, z = g[z == z], z[z == z]
        mid = poly.mean(0)
        c = inside(inset(poly, -0.022), self.P) & self.stays                   # what stands on a joint stands on the tiles either side
        X, Y = np.concatenate([g, self.P[c]]) - mid, np.concatenate([z, self.Z[c]])
        n, k = len(g), int(c.sum())
        w = np.concatenate([np.full(n, 1 / n), np.full(k, 1 / max(k, 1))])
        A = np.c_[X, np.ones(len(X))]
        best = None
        for _ in range(80 if k else 1):
            s = np.sqrt(w)[:, None]
            q = np.linalg.lstsq(np.r_[A * s, np.diag([0.03, 0.03, 0])], np.r_[Y * s[:, 0], 0, 0, 0], rcond=None)[0]
            e = float(abs(A[n:] @ q - Y[n:]).max()) if k else 0.0
            if best is None or e < best[0] - 1e-5 and math.hypot(q[0], q[1]) < 0.24:      # contacts all along one edge would stand it on end
                best = (e, q)
            if e <= most:
                break
            t = abs(A[n:] @ q - Y[n:])
            w[n:] *= 0.6 + 1.6 * t / t.max()
        e, q = best
        h = math.hypot(q[0], q[1])
        if h > tilt and not k:
            q = q * np.array([tilt / h, tilt / h, 1])
        return Plane(mid, *q), e, k

    def kinds(self):
        """grass, court, half (both), step (a slab in the grass) or fire."""
        self.kind = {}
        for c in self.cells:
            x, y = corner(*c)
            g = np.stack(np.meshgrid(np.linspace(x + 0.04, x + CELL - 0.04, 9), np.linspace(y + 0.04, y + CELL - 0.04, 9)), -1).reshape(-1, 2)
            d = self.field.dirt[self.field.ij(g)]
            f = float(d.mean())
            mx, my = x + HALF, y + HALF
            if abs(c[0]) <= 1 and abs(c[1]) <= 1:
                k = "fire"
            elif my < -2.35:
                k = "grass"
            else:
                k = "court" if f > 0.72 else "half" if f > 0.26 else "grass"
            self.kind[c] = k
            if k == "half":
                q = g - (mx, my)
                way = (q * (d - f)[:, None]).sum(0)
                self.kind[c] = k if np.linalg.norm(way) > 0.5 else ("court" if f > 0.5 else "grass")
        # the way down to the lip: worn slabs a stride apart, no two alike (middle, half its width, how it lies), and small stones between
        self.steps = ((0.40, -2.68, 0.35, 0.10), (1.13, -2.95, 0.24, -0.32), (0.60, -3.36, 0.31, 0.24), (0.21, -4.02, 0.25, -0.14), (0.98, -3.98, 0.36, -0.08), (0.50, -4.50, 0.29, 0.15))
        self.chips = ((0.80, -2.42, 0.10), (0.02, -3.18, 0.11), (1.16, -3.42, 0.09), (0.93, -4.58, 0.11), (1.28, -4.44, 0.09), (-0.08, -4.52, 0.08))

    def half_way(self, c):
        x, y = corner(*c)
        g = np.stack(np.meshgrid(np.linspace(x, x + CELL, 11), np.linspace(y, y + CELL, 11)), -1).reshape(-1, 2)
        d = self.field.dirt[self.field.ij(g)]
        f = float(d.mean())
        way = ((g - g.mean(0)) * (d - f)[:, None]).sum(0)
        way /= np.linalg.norm(way)
        s = np.sort((g - g.mean(0)) @ way)
        return way, g.mean(0) + way * s[int((1 - f) * (len(s) - 1))]


def trace(cells, origin, step):
    """The outer outline of a set of squares as corners, counter-clockwise, straight runs joined."""
    nxt = {}
    for a, b in cells:
        for (p, q, o) in (((a, b), (a + 1, b), (a, b - 1)), ((a + 1, b), (a + 1, b + 1), (a + 1, b)), ((a + 1, b + 1), (a, b + 1), (a, b + 1)), ((a, b + 1), (a, b), (a - 1, b))):
            if o not in cells:
                nxt.setdefault(p, []).append(q)
    start = min(nxt)
    path, p, was = [start], nxt[start].pop(), start
    while p != start and len(path) < 4000:
        path.append(p)
        way = nxt[p]
        if len(way) > 1:                                          # two squares meeting at a corner: keep to the right
            d = (p[0] - was[0], p[1] - was[1])
            way.sort(key=lambda q: d[0] * (q[1] - p[1]) - d[1] * (q[0] - p[0]))
        was, p = p, way.pop(0)
    out = [path[i] for i in range(len(path)) if (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) != (path[(i + 1) % len(path)][0] - path[i][0], path[(i + 1) % len(path)][1] - path[i][1])]
    return np.array([(origin[0] + x * step, origin[1] + y * step) for x, y in out])


# ---------------------------------------------------------------- the island's floor
def floor(pl):
    """The tiles. Returns the mesh, and for the rim what each piece on it became: [(outline, plane as laid, plane as it was, state)]."""
    m, r = Mesh(), random.Random(SEED)
    worst, rims, bed, beds = [], [], {}, {}
    on_rim = {(a, b) for a, b in pl.fine if any((a + u, b + v) not in pl.fine for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    g = GAP / 2

    def lay(poly, free=0.0):
        z, e, k = pl.fit(poly)
        worst.append(e)
        if not k:                                                 # nothing stands here: as the layer's hand left it
            z = z.moved(r.uniform(-0.011, 0.009) - (0.020 if r.random() < 0.10 else 0), r.uniform(-0.022, 0.022), r.uniform(-0.022, 0.022))
        return z, k

    # slabs that take more than a cell
    court = [c for c in pl.cells if pl.kind[c] == "court"]
    taken, plates = set(), []
    order = court[:]
    r.shuffle(order)
    big = 0
    for c in order:
        if c in taken:
            continue
        sizes = [(1, 1)]
        if big < 3:
            sizes.insert(0, (2, 2))
        if r.random() < 0.42:
            sizes.insert(-1, r.choice(((2, 1), (1, 2))))
        for w, h in sizes:
            q = [(c[0] + a, c[1] + b) for a in range(w) for b in range(h)]
            if any(x in taken or pl.kind.get(x) != "court" for x in q):
                continue
            x, y = corner(*c)
            if (w, h) != (1, 1) and pl.fit(rect(x, y, x + w * CELL, y + h * CELL))[1] > 0.012:
                continue
            big += (w, h) == (2, 2)
            taken |= set(q)
            plates.append((c, w, h))
            break
    grassy = [np.array(corner(*c)) + HALF for c in pl.cells if pl.kind[c] in ("grass", "half")]
    edge = lambda p: min(np.abs(np.asarray(p) - q).max() for q in grassy)                         # noqa: E731
    mossy = lambda p: 0.85 * sm((1.75 - edge(p)) / 1.1)                                           # noqa: E731
    cracks = 0
    for c, w, h in plates:
        x, y = corner(*c)
        p = rect(x + g, y + g, x + w * CELL - g, y + h * CELL - g)
        p = p + np.array([(r.uniform(0, 0.012) * a, r.uniform(0, 0.012) * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
        p = chip(p, r, 0.45, 0.04, 0.13)
        mid = p.mean(0)
        bits = [p]
        if w * h == 1 and r.random() < 0.28:                      # smaller stones fitted into one place
            a = r.choice((0, math.pi / 2)) + r.uniform(-0.10, 0.10)
            bits = split(p, mid + np.array([r.uniform(-0.09, 0.09), r.uniform(-0.09, 0.09)]), (math.cos(a), math.sin(a)), r, 0.012, GAP, 1) or bits
            if len(bits) == 2 and r.random() < 0.6:
                a += math.pi / 2
                k = r.randrange(2)
                c_ = bits[k].mean(0)
                bits[k:k + 1] = split(bits[k], c_ + np.array([r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08)]), (math.cos(a), math.sin(a)), r, 0.012, GAP, 1) or [bits[k]]
            for q in bits:
                stone_tile(m, q, lay(q)[0], r, moss=mossy(mid))
            continue
        want = (w * h > 1 and r.random() < 0.6) or r.random() < 0.14
        if want and cracks < 6:
            a = r.uniform(0, math.pi)
            bits = split(p, mid + np.array([r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1)]), (math.cos(a), math.sin(a)), r, 0.05, 0.012, 2) or bits
            cracks += len(bits) > 1
        col = grey(*mid, r)
        if len(bits) == 1 and r.random() < 1.1 * mossy(mid):      # a corner the grass has taken back
            to = min(grassy, key=lambda q: np.linalg.norm(q - mid)) - mid
            to = np.sign(to + 1e-6 * r.choice((-1, 1))) * (w, h)
            k = np.array([x + (to[0] > 0) * w * CELL, y + (to[1] > 0) * h * CELL])
            s = r.uniform(0.15, 0.27)
            cut = split(p, k - np.sign(to) * s, (np.sign(to[1]) * r.uniform(0.7, 1.3), -np.sign(to[0])), r, 0.025, 0.012, 1)
            if cut:
                cut.sort(key=area)
                z, _ = lay(cut[0])
                grass_tile(m, cut[0], z, r)
                bits = cut[1:]
        for q in bits:
            z, _ = lay(q)
            stone_tile(m, q, z, r, moss=mossy(mid), col=col)
    # where court meets grass
    for c in pl.cells:
        if pl.kind[c] != "half":
            continue
        x, y = corner(*c)
        p = rect(x + g, y + g, x + CELL - g, y + CELL - g)
        way, at = pl.half_way(c)
        two = split(p, at, (way[1], -way[0]), r, 0.055, 0.014, 2)
        if two is None:
            z, _ = lay(p)
            (stone_tile if ((np.array(at) - p.mean(0)) @ way) < 0 else grass_tile)(m, p, z, r)
            continue
        z0, _ = lay(two[0])
        z1, _ = lay(two[1])
        stone_tile(m, chip(two[0], r, 0.25, 0.03, 0.08), z0, r, moss=0.8)
        grass_tile(m, two[1], z1, r)
    # moss swelling out of the joints, most of it toward the grass
    n = 0
    whose = {(c[0] + a, c[1] + b): c for c, w, h in plates for a in range(w) for b in range(h)}
    spots = [(c, d, r.uniform(0.15, 0.85)) for c in court + [c for c in pl.cells if pl.kind[c] == "half"] for d in (0, 1) for _ in (0, 1)]
    r.shuffle(spots)
    for c, d, s in spots:
        x, y = corner(*c)
        x, y = (x, y + s * CELL) if d else (x + s * CELL, y)
        far = (c[0] - 1, c[1]) if d else (c[0], c[1] - 1)
        if n < 30 and pl.kind.get(far) in ("court", "half", "fire") and (c not in whose or whose[c] != whose.get(far)) and r.random() < 0.25 + mossy((x, y)) and np.linalg.norm(pl.P[pl.stays] - (x, y), axis=1).min() > 0.04:
            clump(m, x, y, (0, 1) if d else (1, 0), pl.fit(rect(x - 0.2, y - 0.2, x + 0.2, y + 0.2))[0], r)
            n += 1
    # the hearth: a kerb of eight stones round a scorched floor, squared off by the corners
    f = np.array(FIRE)
    oct_ = lambda R: [f + R * np.array((math.cos(math.radians(22.5 + 45 * k)), math.sin(math.radians(22.5 + 45 * k)))) for k in range(8)]          # noqa: E731
    soot = lambda x, y: 0.92 * sm((1.02 - math.hypot(x - f[0], y - f[1]) + 0.12 * n2(x, y, 3, 5)) / 0.42)                                          # noqa: E731
    a, b, d = oct_(0.76), oct_(0.785), oct_(1.045)
    z, _ = lay(np.array(a))
    stone_tile(m, np.array(a), z, r, soot=lambda x, y: 0.95, col=S["d"])
    for k in range(8):
        q = np.array([b[k], d[k], d[(k + 1) % 8], b[(k + 1) % 8]])
        q = inset(q, 0.007)
        z, _ = lay(q)
        stone_tile(m, q, z.moved(0.007 + r.uniform(-0.003, 0.002)), r, soot=lambda x, y: 0.55 * soot(x, y), col=mix(S["l"], S["w"], 0.35 * (k % 2)), w=0.034)
    H = 1.5 * CELL - g
    for k in range(4):                                            # corner fills, and the thin stones along the four sides
        s = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)][k])
        q = [f + s * np.array(v) for v in ((H, H), (0.415, H), (0.415, 0.975), (0.975, 0.415), (H, 0.415))]
        q = np.array(q)
        q = q if area(q) > 0 else q[::-1]
        z, _ = lay(q)
        stone_tile(m, q, z, r, moss=0.12)
    for k in range(4):
        t = [np.array(v) for v in ((-0.40, 0.985), (0.40, 0.985), (0.40, H), (-0.40, H))]
        c_, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        q = np.array([f + np.array((c_ * v[0] - s_ * v[1], s_ * v[0] + c_ * v[1])) for v in t])
        z, _ = lay(q)
        stone_tile(m, q, z, r, moss=0.1)
    # stepping slabs, sunk into the grass: a dark seam round each, two of them cracked, grass lapping over an edge
    slabs = [paver(x, y, r, s, a) for x, y, s, a in pl.steps]
    for i, q in enumerate(slabs):
        pave(m, r, q, lambda p: lay(p)[0], pl.fit, "turf_court", crack=i in (2, 4))
    for x, y, s in pl.chips:
        q = paver(x, y, r, s, r.uniform(-0.6, 0.6))
        pave(m, r, q, lambda p: pl.fit(p)[0], pl.fit, "turf_court", laps=0)
    # grass, whole and broken
    for c in pl.cells:
        if pl.kind[c] != "grass":
            continue
        x, y = corner(*c)
        four = [(2 * c[0] + a, 2 * c[1] + b) for a in (0, 1) for b in (0, 1)]
        have = [q for q in four if q in pl.fine]
        rimmed = any(q in on_rim for q in have)
        groups = [have]
        if len(have) == 2 and have[0][0] != have[1][0] and have[0][1] != have[1][1]:
            groups = [[have[0]], [have[1]]]
        elif len(have) == 4 and rimmed and r.random() < 0.25 + 0.6 * ruin(math.atan2(y + HALF, x + HALF)):
            # a whole tile at the edge, broken: the part toward the rim goes its own way
            out = max(range(4), key=lambda k: math.hypot(*(np.array(four[k]) + 0.5 - (0.5, 0.5))))
            o = four[out]
            groups = [[o], [q for q in four if q != o]]
        for q in groups:
            slid = (0.0, 0.0)
            p = trace(set(q), ORIGIN, HALF)
            whole = len(q) == 4
            p = worn(inset(p, g))
            p = p + np.array([(r.uniform(-0.004, 0.004), r.uniform(-0.004, 0.004)) for _ in p])
            touch = [k for k in q if k in on_rim]
            c0 = p.mean(0)
            a = math.atan2(c0[1], c0[0])
            step = min([np.linalg.norm(s.mean(0) - c0) for s in slabs] + [9])
            if whole:
                p = chip(p, r, 0.09, 0.03, 0.07)
            z0, e, k = pl.fit(p)
            z, state = z0, "whole"
            if k:
                worst.append(e)
            elif touch and step > 0.6:
                d = r.random() / max(ruin(a), 0.05)
                out = c0 / np.linalg.norm(c0)
                if d < 0.30 and len(q) < 4:
                    state = "gone"
                elif d < 0.95:
                    state, t = "sunk", r.uniform(0.03, 0.10)
                    t *= 0.65 + 0.35 * ruin(a)
                    tip = r.uniform(0.0, 0.10)
                    z = z0.moved(-t, -out[0] * tip, -out[1] * tip)
                elif d < 1.7:
                    state = "tilted"
                    tip = r.uniform(0.04, 0.12)
                    z = z0.moved(-0.02 - tip * 0.2, -out[0] * tip, -out[1] * tip)
                elif d < 2.6 and len(q) > 1 and c0[1] < 1.5:
                    state = "over"                                # slid out over the edge
                    way = np.array((round(out[0]), 0) if abs(out[0]) > abs(out[1]) else (0, round(out[1])), float)
                    way = way * (0 if 4.8 < (c0 + way * HALF / 2) @ way < 4.95 else 1)
                    slid = way * max(0.0, min(0.085, 5.485 - np.linalg.norm(p + way * 0.0, axis=1).max()))
                    p = p + slid
                    z = z0.moved(-0.022, -out[0] * 0.03, -out[1] * 0.03)
            elif not touch:
                z = z0.moved(r.uniform(-0.011, 0.009) - (0.022 if r.random() < 0.12 else 0), r.uniform(-0.025, 0.025), r.uniform(-0.025, 0.025))
            for f_ in q:
                bed[f_] = (z, state)
            if touch:
                rims.append((p, z, z0, state, touch))
            if state == "gone":
                gone(m, p, z0, r)
            else:
                # under a stepping slab the grass lies a little lower
                over = any(inside(inset(p, -0.02), s).any() or inside(s, p).any() for s in slabs)
                grass_tile(m, p, z.moved(-0.010) if over else z, r, worn=0.05 if over else 0.0, depth=0.17 if state == "over" else 0.06, wall=E_["e"] if state == "over" else None, shift=np.array(slid))
    # where someone treads, or something stands, right on a joint, it is packed up level
    n = 0
    F = np.array(m.P, float)
    now = exact(F, pl.P)
    done = []
    for k in np.argsort(now - pl.Z):
        x, y = pl.P[k]
        if now[k] - pl.Z[k] > -0.008 or not pl.stays[k] or any(inside(k, (x, y))[0] for k in done):
            continue
        u, v = (x - ORIGIN[0]) / CELL, (y - ORIGIN[1]) / CELL
        lawn_ = pl.kind.get(cell_of(x, y)) == "grass" and min(abs(u - round(u)), abs(v - round(v))) * CELL > 0.045
        if lawn_ and now[k] - pl.Z[k] > -0.0148:                   # on a tile let down a little for a slab: near enough
            continue
        z, _, _ = pl.fit(rect(x - 0.08, y - 0.08, x + 0.08, y + 0.08))
        on, turf = any(inside(s, (x, y))[0] for s in slabs), pl.kind.get(cell_of(x, y)) == "grass"
        own = S["s"] * 0.9 if on else green(x, y) if turf else S["moss_d"] * r.uniform(0.80, 0.95) if edge((x, y)) < 1.6 else S["groove"] * 1.2
        way = np.array((0, 1.0)) if abs(u - round(u)) < abs(v - round(v)) else np.array((1.0, 0))      # along its joint, thick in the middle, no two alike
        off = np.array((way[1], -way[0]))
        q = [np.array((x, y)) + way * a + off * b for a, b in ((-r.uniform(0.045, 0.10), r.uniform(-0.008, 0.008)), (r.uniform(-0.03, 0.02), r.uniform(0.018, 0.034)), (r.uniform(0.045, 0.10), r.uniform(-0.008, 0.008)), (r.uniform(-0.02, 0.03), -r.uniform(0.018, 0.034)))]
        q = np.array(q if area(q) > 0 else q[::-1])
        done.append(inset(q, 0.004))
        h = [(*u, float(z(u)) + float(pl.Z[k] - z((x, y))) - 0.004) for u in q]
        m.skin = carve(q) if on else lawn(x, y) if turf else "moss"
        h = np.array(h)
        h = np.stack([h * 0.75 + np.roll(h, -1, 0) * 0.25, h * 0.25 + np.roll(h, -1, 0) * 0.75], 1).reshape(-1, 3)        # its corners rounded off
        for i in range(8):
            m.tri(h.mean(0), h[i], h[(i + 1) % 8], own, own * 0.92, own * 0.92, "turf_court", n=(UP, UP, UP))
        n += 1
    print("joints packed up:", n)
    # the bed the joints end on: one sheet, its corners shared, so that no line of sight slips between two of its pieces
    under = {}
    for f_ in pl.fine:
        c = (f_[0] // 2, f_[1] // 2)
        z, st = bed.get(f_) or (beds.setdefault(c, pl.fit(rect(*corner(*c), corner(*c)[0] + CELL, corner(*c)[1] + CELL))[0]), "")
        under[f_] = (z, 0.150 if st == "gone" else 0.055, pl.kind[c] in ("court", "fire", "half"))
    whole = {c for c in pl.cells if all((2 * c[0] + a, 2 * c[1] + b) in pl.fine and bed.get((2 * c[0] + a, 2 * c[1] + b), (0, ""))[1] != "gone" for a in (0, 1) for b in (0, 1))}
    memo = {}

    def low(a, b):
        """The bed's height and colour at a corner of the quarter grid."""
        if (a, b) not in memo:
            ends = None
            if a % 2 and not b % 2 and ((a // 2, b // 2) in whole or (a // 2, b // 2 - 1) in whole):
                ends = low(a - 1, b), low(a + 1, b)
            elif b % 2 and not a % 2 and ((a // 2, b // 2) in whole or (a // 2 - 1, b // 2) in whole):
                ends = low(a, b - 1), low(a, b + 1)
            if ends:                                              # half way along a whole cell's side
                memo[a, b] = (ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2
            else:
                u = (ORIGIN[0] + a * HALF, ORIGIN[1] + b * HALF)
                by = [under[q] for q in ((a, b), (a - 1, b), (a, b - 1), (a - 1, b - 1)) if q in under]
                k = mossy(u) if any(q[2] for q in by) else 0.0
                memo[a, b] = min(float(z(u)) - d for z, d, _ in by) + 0.030 * k, mix(S["groove"] * 0.8, S["moss_d"], 0.95 * k) if any(q[2] for q in by) else green(*u) * 0.84
        return memo[a, b]
    m.skin = "moss"
    for c in pl.cells:
        a, b = 2 * c[0], 2 * c[1]
        for x, y, s in ([(a, b, 2)] if c in whole else [(x, y, 1) for x in (a, a + 1) for y in (b, b + 1) if (x, y) in pl.fine]):
            q = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
            p = rect(*(ORIGIN[k] + q[0][k] * HALF for k in (0, 1)), *(ORIGIN[k] + q[2][k] * HALF for k in (0, 1)))
            n = worn(p)
            if len(n) > 4:                                        # the rope's notch goes through the bed too
                h = [low(u, v)[0] for u, v in q]

                def at(t):
                    u, v = (t - p[0]) / HALF
                    return (*t, (h[0] * (1 - u) + h[1] * u) * (1 - v) + (h[3] * (1 - u) + h[2] * u) * v)
                for i, j, k in tess(n):
                    m.tri(at(n[i]), at(n[j]), at(n[k]), *[low(*q[0])[1]] * 3, "turf_bed")
                continue
            m.quad(*[(ORIGIN[0] + u * HALF, ORIGIN[1] + v * HALF, low(u, v)[0]) for u, v in q], *[low(u, v)[1] for u, v in q], "turf_bed")
    return m, rims, max(worst), slabs


def paver(x, y, r, s, turn):
    """A worn slab about 2 s across: longer one way, a corner or two broken off, no side quite straight."""
    w, h = s * r.uniform(0.94, 1.12), s * r.uniform(0.72, 0.98)
    j = 0.13 * s
    q = np.array([(sx * w + r.uniform(-j, j) * 1.6, sy * h + r.uniform(-j, j) * 1.6) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    q = q @ np.array(((math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn)))) + (x, y)
    return chip(q, r, 0.55, 0.22 * s, 0.62 * s)


def pave(m, r, q, lay, fit, node, crack=False, laps=1):
    """A slab let into the grass: the seam and the stone."""
    c = q.mean(0)
    z = fit(q)[0]
    two = [q]
    if crack:
        tries = [split(q, c, (math.cos(a), math.sin(a)), r, 0.04, 0.016, 2) for a in np.arange(12) / 12 * math.pi]
        two = min((k for k in tries if k), key=lambda k: max(fit(p)[1] for p in k))
    col = mix(S["l"], S["d"], r.uniform(0.05, 0.75))
    for i, p in enumerate(two):
        ring, own = inset(p, -0.012), lay(p)
        m.skin = "moss"
        for a, b, d in tess(ring):
            m.tri(*[(*ring[k], float(own(ring[k])) - 0.007) for k in (a, b, d)], *[green(*c) * 0.62] * 3, node)
        stone_tile(m, p, own.moved(0.003 - 0.002 * i), r, node=node, moss=0.30, w=0.024, drop=0.015, col=col * (1 - 0.07 * i), depth=0)
    for _ in range(laps):                                         # (where a lap of turf once lay over its edge; the painted lip has the grass on it now)
        r.randrange(len(q)), [r.random() for _ in range(6)]


def clump(m, x, y, way, z, r):
    """Moss swelling out of a joint: long, low, in flat facets."""
    L, W, n, a0 = r.uniform(0.10, 0.22), r.uniform(0.036, 0.062), 6, r.uniform(0, 1)
    side = luck(x, y, 4)
    u = np.array(way, float)
    v = np.array((-u[1], u[0]))
    q = [np.array((x, y)) + u * L * r.uniform(0.75, 1.15) * math.cos((k + a0) / n * TAU) + v * W * r.uniform(0.7, 1.4) * math.sin((k + a0) / n * TAU) for k in range(n)]
    own = mix(S["moss"], G["g"], r.uniform(0.0, 0.7))
    m.skin = Skin("moss", lambda p: ((p[..., 0] - x) / 0.565 + 0.5, (p[..., 1] - y) / 0.565 + 0.5))
    [r.uniform(-0.14, 0.14) for _ in range(n)]
    c, n = own * 0.92, 10                                         # rounder than it was first cut
    q = [np.array((x, y)) + u * L * 0.95 * (1 + 0.16 * math.sin(3 * t + 6 * side[0])) * math.cos(t) + v * W * (1 + 0.22 * math.sin(2 * t + 6 * side[1])) * math.sin(t) for t in np.arange(n) / n * TAU]
    for k in range(n):
        a, b = q[k], q[(k + 1) % n]
        m.tri((*a, float(z(a)) - 0.011), (*b, float(z(b)) - 0.011), (x, y, float(z((x, y))) + 0.012), c * 0.94, c * 0.94, c * 1.05, "turf_court", n=[(*(p - (x, y)) / np.linalg.norm(p - (x, y)) * 0.8, 1.0) for p in (a, b)] + [UP])


def gone(m, p, z, r):
    """Where a tile has fallen away: the earth it lay on, broken, with a stone or two left in it."""
    q = inset(p, 0.03)
    c = q.mean(0)
    m.skin = "earth"
    n = len(q)
    for i in range(n):
        a = (i + 1) % n
        k = 1 + r.uniform(-0.12, 0.12)
        h = [float(z(u)) - 0.085 - r.uniform(0, 0.02) for u in (p[i], p[a])]
        m.tri((*p[i], h[0]), (*p[a], h[1]), (*c, float(z(c)) - 0.115), E_["d"] * k, E_["e"] * k, E_["l"] * k, "turf_bed")
    m.skin = "stone"
    for _ in range(2):
        u = q[r.randrange(n)] * 0.45 + c * 0.55
        s = r.uniform(0.035, 0.06)
        k = [(*(u + s * np.array((math.cos(t), math.sin(t)))), float(z(u)) - 0.10) for t in (0.3, 2.4, 4.4)]
        tip = (*u, float(z(u)) - 0.10 + s * 0.9)
        for i in range(3):
            m.tri(k[i], k[(i + 1) % 3], tip, S["d"], S["d"], S["l"], "turf_bed")


def fringe(pl, rims, m):
    """The sod over the edge and the soil under it, all along the stepped outline."""
    r = random.Random(5)
    own = {}
    for p, z, z0, state, touch in rims:
        for f_ in touch:
            own[f_] = (z, state)
    tufts = []
    wave = lambda k, n: n - abs(k % (2 * n) - n)                  # there and back again: the strip runs on round the rim without a break
    m.skin = "earth"
    for a, b in sorted(pl.fine):
        for (u, v), (p, q) in (((0, -1), ((0, 0), (1, 0))), ((1, 0), ((1, 0), (1, 1))), ((0, 1), ((1, 1), (0, 1))), ((-1, 0), ((0, 1), (0, 0)))):
            if (a + u, b + v) in pl.fine:
                continue
            P, Q = (np.array((ORIGIN[0] + (a + k[0]) * HALF, ORIGIN[1] + (b + k[1]) * HALF)) for k in (p, q))
            n = np.array((u, v), float)
            cut = v == -1 and P[0] < NOTCH[1] and Q[0] > NOTCH[0] and P[1] < NOTCH[2]
            if cut:                                               # stop short of the rope's notch
                P, Q = (P, np.array((NOTCH[0], Q[1]))) if P[0] < NOTCH[0] else (np.array((NOTCH[1], P[1])), Q)
            z, state = own.get((a, b)) or (pl.fit(rect(ORIGIN[0] + a * HALF, ORIGIN[1] + b * HALF, ORIGIN[0] + (a + 1) * HALF, ORIGIN[1] + (b + 1) * HALF))[0], "whole")
            mid = (P + Q) / 2
            seen = mid[1] < 1.2                                   # the back of the island is never seen from below
            along = (Q - P) / HALF
            run = [((e[0] - ORIGIN[0]) if v else (e[1] - ORIGIN[1])) / HALF for e in (P, Q)]     # how far along the outline's grid its two ends are
            if cut and P[0] < NOTCH[0]:                           # and earth down the notch's three sides
                y0, (x0, x1, y1) = P[1], NOTCH
                for a_, b_ in (((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0))):
                    h = [float(z(e)) for e in (a_, b_)]
                    m.quad((*b_, -0.52), (*a_, -0.52), (*a_, h[0] - 0.03), (*b_, h[1] - 0.03), E_["d"], E_["d"], E_["e"], E_["e"], "fringe_sod")
            # the soil: down and in, in two steps
            deep = [(0.0, -0.05, E_["d"]), (-0.04, -0.22, E_["e"]), (-0.22, -0.46, E_["d"] * 0.9)] if seen else [(0.0, -0.05, E_["d"]), (-0.2, -0.46, E_["d"] * 0.8)]
            if 4.8 < mid @ n < 4.95 and state in ("gone", "over"):  # the flattest side of the outline keeps its reach
                deep.insert(1, (max(0.01, min(4.97 - mid @ n, 5.47 - max(np.linalg.norm(P), np.linalg.norm(Q)))), -0.07, E_["e"]))
            for (i0, h0, c0), (i1, h1, c1) in zip(deep, deep[1:]):
                k = 1 + r.uniform(-0.13, 0.13)
                w = [n2(*e, 1.6, 3) * 0.05 for e in (P, Q)]
                A = [(*(e + n * (i0 + (0 if h0 > -0.1 else o))), float(z(mid)) * 0 + h0 + (float(z(e)) if h0 > -0.1 else 0)) for e, o in zip((P, Q), w)]
                B = [(*(e + n * (i1 + o)), h1 + o) for e, o in zip((P, Q), w)]
                u = [wave(e, 2) * 0.39 for e in run]
                m.quad(B[0], B[1], A[1], A[0], c1 * k, c1 * k, c0 * k, c0 * k, "fringe_sod",
                       ("earth", np.stack(spot("earth", np.array((u[0], u[1], u[1], u[0])), -np.array((h1, h1, h0, h0)) / 0.565), 1)))
            if state == "gone":
                continue
            # the sod: rolls over the edge and hangs in tongues
            base = mix(green(*mid), G["lip"], 0.55) * (1 + r.uniform(-0.08, 0.08))
            kind = r.random()
            if state == "over" or seen and kind < 0.10 and not 4.8 < mid @ n < 4.95:           # bare: the soil shows, and the wall's top under it
                if seen and state != "over":
                    tufts.append((mid, n, z, r.randint(3, 5)))
                continue
            thick = 1.0 if state == "whole" else 0.8
            long = r.choice((0.06, 0.10, 0.15, 0.22, 0.34, 0.46))
            peak = r.uniform(0.32, 0.68)
            # a short tuft of sod, or a long one that thins toward its tip by shoulders of its own
            shape = [(0, 0.09), (1, 0.12)] if not seen else [(0, r.uniform(0.03, 0.11)), (peak, long), (1, r.uniform(0.03, 0.11))] if long < 0.2 else \
                [(0, r.uniform(0.04, 0.10)), (peak - r.uniform(0.14, 0.24), long * r.uniform(0.35, 0.70)), (peak, long), (peak + r.uniform(0.12, 0.24), long * r.uniform(0.30, 0.80)), (1, r.uniform(0.04, 0.12))]
            cols = []
            for t, L in shape:
                e = P + along * (t * (HALF + 0.03) - 0.015)
                j = r.uniform
                out = j(0.045, 0.075)
                L *= thick
                h = float(z(e))
                out = max(0.01, min(max(out, 4.99 - e @ n if e @ n > 4.8 else 0), 5.44 - np.linalg.norm(e)))
                cols.append((wave(run[0] + (run[1] - run[0]) * t, 4) * 0.246, 0.58 + 0.85 * L, [(*(e - n * 0.03), h - 0.014), (*(e + n * out), h - 0.030 - j(0, 0.012)), (*(e + n * (out + j(0.005, 0.02))), h - 0.085 - 0.25 * L), (*(e + n * (out * 0.55)), h - 0.075 - L)]))
            shade = [base * 0.97, base * 1.03, base * 0.92, base * 0.74]
            bow = [(*(n * x), z_) for x, z_ in ((0.0, 1.0), (0.6, 0.8), (1.0, 0.25), (1.0, 0.0))]                     # which way it faces as it rolls over
            for (ua, va, A), (ub, vb, B) in zip(cols, cols[1:]):
                k = 1 + r.uniform(-0.07, 0.07)
                D = (0.0, 0.16, 0.45, 1.0)
                for i in range(3 if seen else 2):
                    m.quad(A[i + 1], B[i + 1], B[i], A[i], shade[i + 1] * k, shade[i + 1] * k, shade[i] * k, shade[i] * k, "fringe_sod",
                           ("sod", np.stack(spot("sod", np.array((ua, ub, ub, ua)), np.array((va * D[i + 1], vb * D[i + 1], vb * D[i], va * D[i]))), 1)), (bow[i + 1], bow[i + 1], bow[i], bow[i]))
            if seen and not cut and r.random() < (0.22 if v < 0 else 0.08):
                tufts.append((P + along * r.uniform(0.05, HALF - 0.05), n, z, r.randint(3, 5)))
    blades = [(e + np.array((-n[1], n[0])) * r.gauss(0, 0.055), n, z) for e, n, z, k in tufts for _ in range(k)]
    for e, n, z in blades:                                        # clumps of long thin blades, arching out and down
        side = np.array((-n[1], n[0]))
        lean = side * r.uniform(-0.6, 0.6)
        L, w = r.uniform(0.22, 0.60), r.uniform(0.013, 0.022)
        h = float(z(e)) - 0.016
        a = e - n * r.uniform(0.0, 0.05)
        L = min(L, max(0.10, min(5.44 - np.linalg.norm(e), 5.28 - abs(e[0]) if n[0] else 9)) / 0.42)
        p1, p2 = a + (n + lean) * L * 0.30, a + (n + lean * 1.4) * L * 0.42
        c = mix(G["g"], G["l"], r.random())
        A, B = (*(a - side * w), h), (*(a + side * w), h)
        C, D = (*(p1 - side * w * 0.8), h + 0.012 + L * 0.08), (*(p1 + side * w * 0.8), h + 0.012 + L * 0.08)
        q = np.stack(spot("blade", np.array((0.05, 0.05, 0.5, 0.5, 0.98)), np.array((0.2, 0.8, 0.8, 0.2, 0.5))), 1)
        u, w_ = (*(n * 0.5), 1.0), (*(n * 0.9), 0.5)
        m.quad(A, B, D, C, c * 0.85, c * 0.85, c, c, "fringe_sod", ("blade", q[:4]), (u, u, w_, w_))
        m.tri(C, D, (*p2, h - L * 0.80), c, c, mix(c, G["y"], 0.5), "fringe_sod", ("blade", q[[3, 2, 4]]), (w_, w_, w_))


# ---------------------------------------------------------------- the land
def reach(x, y):
    """Is this far enough out to be in any window's frame? (the camera stands to the front)"""
    return y > -12.5 and abs(x) < 17.4 + 0.46 * max(0.0, y + 6) and math.hypot(x, y) < 33.0 and y < 30.5


def land(pl, rims, slabs):
    m, r = Mesh(), random.Random(31)
    pl.paved = []                                                 # where its slabs lie, for what is planted on it

    def rises(x, y):
        s0 = max(1.012, math.hypot(x, y) / RIM * (1 + r.uniform(-0.035, 0.035)) + r.uniform(-0.02, 0.05))
        m.now = (min(s0, 6.7), min(s0 * 1.10 + 0.05, 7.0), 1.22)        # the page's scale stops at 7

    def plane(p):
        c = np.asarray(p).mean(0)
        R = math.hypot(*c)
        if R < 5.4:
            z = pl.fit(p)[0]
            return z
        q = np.concatenate([p, [c]])
        z = pl.far.at(q)
        z = np.where(z == z, z, 0.0) * 0.85
        A = np.c_[q - c, np.ones(len(q))]
        s = np.linalg.lstsq(A, z, rcond=None)[0]
        k = 0.7
        return Plane(c, s[0] * k + r.uniform(-0.014, 0.014), s[1] * k + r.uniform(-0.014, 0.014), s[2] + r.uniform(-0.012, 0.012))

    way = lambda y: 0.62 + 0.24 * (y + 5) * -0.55 + 0.9 * n2(0, y, 0.16, 3) - 0.9 * n2(0, -5, 0.16, 3)                                        # noqa: E731
    path = lambda x, y: y < -4.6 and abs(x - way(y)) < 0.80                                       # noqa: E731
    # bare earth and old paving show through here and there, thickest in the middle of a patch and frayed at its edge
    bare = lambda x, y: n2(x, y, 0.31, 41) + r.uniform(-0.09, 0.09) > 0.49 and math.hypot(x, y) > 7                                            # noqa: E731
    rock = lambda x, y: n2(x, y, 0.36, 57) + r.uniform(-0.10, 0.10) > 0.56 and math.hypot(x, y) > 6.5                                          # noqa: E731

    def foot(p):
        """Its sides go down past the sheet, for while it comes up; none is made that faces away from every camera."""
        def fn(i):
            d = p[(i + 1) % len(p)] - p[i]
            nor = np.array((d[1], -d[0])) / max(np.linalg.norm(d), 1e-9)
            return 1.12 if nor[1] < 0.5 else 0.0
        return fn
    # the rim mended: a cell that is broken, sunk or gone gets a whole tile, a finger higher than what is left of the old one
    broken = {(a // 2, b // 2) for _, _, _, state, touch in rims if state != "whole" for a, b in touch}
    N = 45
    seen = set()
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = corner(i, j)
            cx, cy = x + HALF, y + HALF
            R = math.hypot(cx, cy)
            four = [(2 * i + a, 2 * j + b) for a in (0, 1) for b in (0, 1)]
            have = [q for q in four if q in pl.fine]
            if len(have) == 4 and (i, j) not in broken or not reach(cx, cy) or (i, j) in seen:
                continue
            g = GAP / 2
            if have:
                p = rect(x + g, y + g, x + CELL - g, y + CELL - g)
                rises(cx * 1.03, cy * 1.03)
                z = plane(p)
                up = max([float((a(q) - z(q)).max()) for q, a, _, _, touch in rims if (i, j) in {(u // 2, v // 2) for u, v in touch}] + [0.0])
                z = z.moved(min(up, 0.09) + 0.006)
                grass_tile(m, p, z, r, node="land", foot=foot(p))
                for s in slabs:                                   # the lip's own slab comes up with it
                    if inside(p, s.mean(0)[None])[0]:
                        pave(m, r, s, lambda q, z=z: z.moved(0.006), lambda q, z=z: (z.moved(0.012), 0.0), "land")
                continue
            if R < 8.8 or path(cx, cy) and R < 16:
                p = rect(x + g, y + g, x + CELL - g, y + CELL - g)
                rises(cx, cy)
                z = plane(p)
                if path(cx, cy):
                    grass_tile(m, p, z.moved(-0.014), r, node="land", foot=foot(p), worn=0.08)
                    k = paver(cx + r.uniform(-0.12, 0.12), cy + r.uniform(-0.10, 0.10), r, r.uniform(0.22, 0.34), r.uniform(-0.3, 0.3))
                    if (i + j) % 2 or r.random() < 0.35:
                        pl.paved.append([*map(float, k.mean(0)), 0.42])
                        pave(m, r, k, lambda q, z=z: z.moved(0.002), lambda q, z=z: (z, 0.0), "land", laps=1)
                elif rock(cx, cy):
                    p = chip(p, r, 0.4, 0.05, 0.12)
                    stone_tile(m, p, z.moved(r.uniform(0, 0.05)), r, node="land", moss=0.8, foot=foot(p))
                else:
                    p = chip(p, r, 0.18, 0.03, 0.06)
                    grass_tile(m, p, z, r, node="land", foot=foot(p), worn=r.uniform(0.18, 0.42) if bare(cx, cy) else 0.0)
                continue
            # farther out four tiles ride on one block: a dark square, and four tops a finger above it
            I, K = i - i % 2, j - j % 2
            block = [(I + a, K + b) for a in (0, 1) for b in (0, 1)]
            X, Y = corner(I, K)
            if any(math.hypot(corner(*q)[0] + HALF, corner(*q)[1] + HALF) < 8.8 or path(corner(*q)[0] + HALF, corner(*q)[1] + HALF) and math.hypot(X, Y) < 17 or not reach(corner(*q)[0] + HALF, corner(*q)[1] + HALF) for q in block):
                block, X, Y, W = [(i, j)], x, y, CELL
            else:
                W = 2 * CELL
            seen |= set(block)
            p = rect(X, Y, X + W, Y + W)
            rises(X + W / 2, Y + W / 2)
            z = plane(p)
            c = p.mean(0)
            dark = green(*c) * 0.74
            m.skin = "moss"
            B = [(*u, float(z(u)) - 0.022) for u in inset(p, -0.022)]          # a little under its neighbours, so that no light comes up between
            m.quad(*B, dark, dark, dark, dark, "land")
            if math.hypot(*c) < 17:
                D = [(p[k][0], p[k][1], B[k][2] - 0.55) for k in (0, 1)]
                m.quad(D[0], D[1], B[1], B[0], E_["dd"], E_["dd"], dark, dark, "land")
            for q in block:
                u = np.array(corner(*q))
                d = 0.005 + r.uniform(0, 0.006)
                t = rect(u[0] + d, u[1] + d, u[0] + CELL - d, u[1] + CELL - d)
                mid = t.mean(0)
                stony = rock(*mid)
                if stony:
                    own = mix(green(*mid), mix(grey(*mid, r), E_["l"], 0.5), 0.6 - 0.6 * r.uniform(0.35, 0.65))             # old paving the grass has long closed over
                elif bare(*mid):
                    own = mix(green(*mid), E_["l"], r.uniform(0.18, 0.42))
                else:
                    own = green(*mid, r.uniform(-0.08, 0.08))
                own = own * (1 + r.uniform(-0.07, 0.07))
                dz = r.uniform(-0.006, 0.010)
                da, db = r.uniform(-0.02, 0.02), r.uniform(-0.02, 0.02)
                T = [(*v, float(z(v)) + dz + da * (v[0] - mid[0]) + db * (v[1] - mid[1])) for v in t]
                k0, k1 = 1 + r.uniform(-0.03, 0.03), 1 + r.uniform(-0.03, 0.03)
                if math.hypot(*mid) < 17.5:                       # (drawn so that the land after it falls out as it did)
                    [r.uniform(-1, 1) for _ in range(6)]
                m.skin = lawn(*mid)
                own = [own if stony else mix(own, green(*v), 0.4) for v in t]      # the drift runs on through it
                m.quad(*T, *own, "land", n=((-z.a, -z.b, 1.0),) * 4)
    return m


# ---------------------------------------------------------------- the files
def painted(o):
    """The page's flat material with the painting on it. The pictures lie beside the file: the island and the land share them."""
    o.j["images"] = [dict(uri="ground__%s.webp" % k, mimeType="image/webp") for k in ("color", "normal")]
    o.j["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    o.j["textures"] = [dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=k))) for k in (0, 1)]
    o.j["extensionsUsed"] = o.j["extensionsRequired"] = ["EXT_texture_webp", "KHR_mesh_quantization"]
    o.j["materials"] = [dict(name="facet", doubleSided=True, normalTexture=dict(index=1), pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=0.85))]


def small_uv(o, uv):
    return o.acc(np.round(np.clip(np.stack([uv[:, 0], 1 - uv[:, 1]], 1), 0, 1) * 65535).astype(np.uint16), True, 34962)


def geometry_of(o, m, keep, rise=None):
    """Some of a mesh's triangles as a primitive: corners that agree in everything are one point."""
    F = np.float32
    P, N, C, U = m["P"][keep].reshape(-1, 3), m["nrm"][keep].reshape(-1, 3), m["C"][keep].reshape(-1, 4)[:, :3], m["uv"][keep].reshape(-1, 2)
    R = [np.repeat(rise[keep], 3, 0)] if rise is not None else []
    rows = np.round(np.concatenate([P, np.round(N * 127), np.round(C, 4), U] + R, 1), 5)
    _, first, back = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    a = dict(POSITION=o.acc(gw.up(P)[first].astype(F), False, 34962, True), NORMAL=wk.small_normal(o, gw.up(N)[first]), COLOR_0=wk.small_colour(o, C[first]), TEXCOORD_0=small_uv(o, U[first]))
    if R:
        a["_RISE"] = o.acc(R[0][first].astype(F), False, 34962)
    return dict(attributes=a, indices=o.acc(back.ravel().astype(np.uint16 if len(first) < 65535 else np.uint32), False, 34963), material=0)


def write_file(name, m, rise=None):
    """The island: a node for each of its parts, a mesh under it. The land: one mesh; _RISE (s0, s1, drop) beside each point."""
    wk.sound(m, name)
    o = gw.Out()
    o.j["asset"]["generator"] = "floor_v5.py"
    if rise is not None:
        o.j["meshes"] = [dict(name="land_grow", primitives=[geometry_of(o, m, np.ones(len(m["P"]), bool), rise)])]
        o.j["nodes"], o.j["scenes"] = [dict(name="land_grow", mesh=0)], [dict(name="Scene", nodes=[0])]
    else:
        nodes, node = [dict(name="island", children=[])], np.array(m["node"], object)
        for n in dict.fromkeys(m["node"]):
            o.j["meshes"].append(dict(name=n + "_paint", primitives=[geometry_of(o, m, node == n)]))
            nodes[0]["children"].append(len(nodes))
            nodes += [dict(name=n, children=[len(nodes) + 1]), dict(name=n + "_paint", mesh=len(o.j["meshes"]) - 1)]
        o.j["nodes"], o.j["scenes"] = nodes, [dict(name="Scene", nodes=[0])]
    painted(o)
    path = os.path.join(OUT, name + ".glb")
    o.save(path)
    lo, hi = m["P"].reshape(-1, 3).min(0), m["P"].reshape(-1, 3).max(0)
    return dict(name=name, tris=len(m["P"]), kb=round(os.path.getsize(path) / 1024), bounds=[round(float(x), 3) for x in (*lo, *hi)])


def paint():
    """The page's material as Blender draws it: the painting times the tint, its relief, no more."""
    mat = bpy.data.materials.get("v5_ground") or bpy.data.materials.new("v5_ground")
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    N.clear()
    out, bs, col, mul, tint, nor, nm = (N.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfPrincipled", "TexImage", "Mix", "VertexColor", "TexImage", "NormalMap"))
    for node, k in ((col, "color"), (nor, "normal")):
        name = "v5_ground_" + k
        i = bpy.data.images.get(name)
        if i:
            bpy.data.images.remove(i)
        i = bpy.data.images.load(os.path.join(PAINT, "ground__%s.webp" % k))
        i.name = name
        i.pack()
        i.colorspace_settings.name = "sRGB" if k == "color" else "Non-Color"
        node.image, node.extension = i, "EXTEND"
    mul.data_type, mul.blend_type, mul.inputs["Factor"].default_value = "RGBA", "MULTIPLY", 1.0
    tint.layer_name, nm.uv_map = "Col", "uv"
    bs.inputs["Roughness"].default_value = 0.85
    c = [s for s in mul.inputs if s.type == "RGBA"]
    L.new(col.outputs[0], c[0]), L.new(tint.outputs[0], c[1])
    L.new(next(s for s in mul.outputs if s.type == "RGBA"), bs.inputs["Base Color"])
    L.new(nor.outputs[0], nm.inputs["Color"]), L.new(nm.outputs[0], bs.inputs["Normal"]), L.new(bs.outputs[0], out.inputs[0])
    return mat


def stand(name, m, rise=None):
    """As an object v5_floor_<name>, in a collection of the same name."""
    wk.sound(m, name)
    name = "v5_%s_" % (TO or "floor") + name
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    n = len(m["P"])
    me = bpy.data.meshes.new(name)
    me.from_pydata(m["P"].reshape(-1, 3).tolist(), [], np.arange(n * 3).reshape(-1, 3).tolist())
    if me.validate(verbose=False):
        raise RuntimeError(name + ": the mesh was not sound")
    me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", m["C"].reshape(-1, 4).astype(np.float32).ravel())
    if rise is not None:
        me.attributes.new("rise", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.repeat(rise, 3, 0).astype(np.float32).ravel())
    me.uv_layers.new(name="uv").data.foreach_set("uv", m["uv"].reshape(-1, 2).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    me.normals_split_custom_set(m["nrm"].reshape(-1, 3).tolist())
    me.materials.append(paint())
    ob = bpy.data.objects.new(name, me)
    ob.location = (520, 0, 0)
    col.objects.link(ob)
    return ob


# ---------------------------------------------------------------- the checks
def measure(pl, m):
    P, node = m["P"], np.array(m["node"])
    F = P[np.char.startswith(node.astype(str), "turf")]
    new = exact(F, pl.P)
    d = np.abs(new - pl.Z)
    # a foot is wider than a joint: the highest floor within a finger of the point
    ring = [(0, 0)] + [(0.02 * math.cos(k), 0.02 * math.sin(k)) for k in np.arange(8) * TAU / 8]
    foot = np.nanmax(np.stack([exact(F, pl.P + np.array(o)) for o in ring]), 0)
    f = np.abs(foot - pl.Z)
    still = pl.stays
    i, k = int(np.nanargmax(np.where(still, d, 0))), int(np.nanargmax(d))
    print("RULE 1, dead on the point, without the tufts and flowers that are set anew: %d places; worst %.1f mm at (%.2f, %.2f), %s; over 15 mm: %d" % (still.sum(), d[i] * 1000, *pl.P[i], pl.tag[i], (d[still] > 0.015).sum()))
    i = int(np.nanargmax(f))
    print("  with them, a foot wide: %d places; worst %.1f mm at (%.2f, %.2f), %s; over 15 mm: %d" % (len(d), f[i] * 1000, *pl.P[i], pl.tag[i], (f > 0.015).sum()))
    print("  with them, dead on the point: worst %.1f mm (%s); over 15 mm: %d, all in joints: %s; no floor: %d" % (d[k] * 1000, pl.tag[k], (d > 0.015).sum(), bool(((d > 0.015) <= (f <= 0.015)).all()), np.isnan(d).sum()))
    sq = [j for j, t in enumerate(pl.tag) if t.startswith("square")]
    print("  the party's squares, mm:", {pl.tag[j][7:]: round(float(new[j] - pl.Z[j]) * 1000, 1) for j in sq})
    # the rim, as the floor and its sod end
    top = P[np.isin(node, ("turf_grass", "turf_bed", "turf_court", "fringe_sod"))]
    A = np.arange(720) / 720 * TAU
    R = np.arange(4.70, 5.75, 0.01)
    X = np.stack([np.outer(np.cos(A), R), np.outer(np.sin(A), R)], -1)
    tree = BVHTree.FromPolygons([V(p) for p in top.reshape(-1, 3)], np.arange(len(top) * 3).reshape(-1, 3).tolist())
    ends = np.array([max((R[k] for k in range(len(R)) if tree.ray_cast(V((*X[a, k], 5)), V((0, 0, -1)))[0]), default=0) for a in range(720)])
    print("RIM: least %.2f at %d deg, greatest %.2f at %d deg" % (ends.min(), ends.argmin() / 2, ends.max(), ends.argmax() / 2))
    lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    print("BOUNDS", np.round(np.r_[lo, hi], 2).tolist(), "against today's", np.round(np.r_[lo - pl.was.min(0), hi - pl.was.max(0)], 2).tolist())
    # holes: rays all over the outline
    g = np.stack(np.meshgrid(np.arange(-5.5, 5.5, 0.0173), np.arange(-5.6, 5.4, 0.0173)), -1).reshape(-1, 2)
    g = g[inside(pl.outline, g)]
    h = exact(F, g)
    print("RULE 2: %d rays inside the rim, %d met nothing; deepest %.3f under today's ground, at (%.2f, %.2f)" % (len(g), int(np.isnan(h).sum()), float(np.nanmax(pl.field.at(g) - h)), *g[np.nanargmax(pl.field.at(g) - h)]))
    k = (node == "turf_grass") & (m["N"][:, 2] > 0.97)
    paint_ = np.array([MEAN["grass%d" % i] for i in range(4)]).mean(0)      # as a whole: the tint over the painting's mean
    Y = (m["C"][k, :, :3].mean(1) * paint_) @ (0.2126, 0.7152, 0.0722)
    print("GRASS lightness, tenth to ninetieth: %.0f to %.0f" % tuple(np.percentile(116 * np.cbrt(Y) - 16, (10, 90))))
    for n in ("turf_grass", "turf_court"):                      # the page lays its snow on what is green and what is not (chips.ts)
        k = (node == n) & (m["N"][:, 2] > 0.97)
        q = m["C"][k, :, :3].mean(1) * (paint_ if n == "turf_grass" else MEAN["stone"])
        print("GREEN by the page's test, %s: %d of %d flat faces" % (n, ((q[:, 1] > q[:, 0]) & (q[:, 1] > q[:, 2])).sum(), k.sum()))
    c = {n: int((node == n).sum()) for n in dict.fromkeys(m["node"])}
    print("TRIANGLES", len(P), c)


SAMPLES = [(1 / 3, 1 / 3, 1 / 3)] + [(a, b, 1 - a - b) for a, b in ((0.94, 0.03), (0.03, 0.94), (0.03, 0.03), (0.48, 0.48), (0.03, 0.48), (0.48, 0.03), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2), (0.72, 0.25), (0.25, 0.72), (0.02, 0.72), (0.02, 0.25), (0.72, 0.03), (0.25, 0.03))]


def seen(m, keep):
    """What some camera of the page can meet: rays from every face toward the front half of the sky. The rest is left out."""
    P = m["P"]
    tree = BVHTree.FromPolygons([V(p) for p in P.reshape(-1, 3)], np.arange(len(P) * 3).reshape(-1, 3).tolist())
    ways = []
    for el in (-12, -5, 2, 9, 16, 24, 32, 44, 58, 74, 88):       # turned by the pointer, near at each chip, over the table in a tall window, from above in the room
        for az in range(-80, 81, 10 if el < 40 else 20):
            a, e = math.radians(az), math.radians(el)
            ways.append(V((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))))
    on = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 2.0                # large faces show in slivers no sample hits
    keep = np.asarray(keep) | on
    for i in range(len(P)):
        if keep[i]:
            on[i] = True
            continue
        a, b, c = (V(p) for p in P[i])
        n = V(m["N"][i])
        for u, v, w in SAMPLES:
            p = a * u + b * v + c * w
            if any(n.dot(d) > 0.02 and tree.ray_cast(p + n * 1e-3, d)[0] is None for d in ways):
                on[i] = True
                break
    print("faces no camera can meet, left out:", int((~on).sum()))
    return only(m, on)


def build():
    wm.paints(wm.NATURE)
    pl = Plan()
    a, rims, worst, slabs = floor(pl)
    pl.rims = rims
    print("worst plane", round(worst * 1000, 1), "mm; cells", len(pl.cells), {k: sum(v == k for v in pl.kind.values()) for k in set(pl.kind.values())}, "rim", {k: sum(q[3] == k for q in rims) for k in ("whole", "sunk", "tilted", "gone")})
    fringe(pl, rims, a)
    side = fs.build(pl, ruin, SimpleNamespace(spot=spot, boxed=boxed, MEAN=MEAN))
    whole = join(a.done(), side)
    whole = seen(whole, [n == "turf_bed" or n.startswith("turf") and up > 0.5 for n, up in zip(whole["node"], whole["N"][:, 2])])
    b = land(pl, rims, slabs)
    lm = b.done()
    # the turf over the rim keeps under the grown land, or its blades would stand up out of the lawn there
    P = whole["P"]
    f = np.array([n == "fringe_sod" for n in whole["node"]])
    q = P[f].reshape(-1, 3)
    top = exact(lm["P"][lm["N"][:, 2] > 0.5], q[:, :2])
    low = (top == top) & (q[:, 2] > top - 0.006) & (q[:, 2] < top + 0.15)
    q[low, 2] = top[low] - 0.006
    P[f] = q.reshape(-1, 3, 3)
    whole["N"] = wk.flat(P)
    print("points of the rim's turf let down under the land:", int(low.sum()), "of", len(q))
    return pl, whole, lm, b.kept, slabs


if RUN:
    os.makedirs(OUT, exist_ok=True)
    pl, isle, lm, rise, slabs = build()
    measure(pl, isle)
    print("LAND triangles", len(lm["P"]), "greatest s1", round(float(rise[:, 1].max()), 2))
    if RUN == "build":
        print(write_file("island__lp", isle))
        print(write_file("land__grow", lm, rise))
        o = stand("island", isle)
        parts = list(dict.fromkeys(isle["node"]))
        o["parts"], o["part"] = json.dumps(parts), [parts.index(n) for n in isle["node"]]          # which mesh of the file each face goes to
        stand("land", lm, rise)
        json.dump(dict(cell=CELL, origin=ORIGIN, cells=[[*c, pl.kind[c]] for c in pl.cells], top=[round(float(pl.fit(rect(*corner(*c), corner(*c)[0] + CELL, corner(*c)[1] + CELL))[0].c), 3) for c in pl.cells], steps=[list(map(float, k[:3])) for k in pl.steps], chips=[list(k) for k in pl.chips], paved=pl.paved, gone=sorted({(a // 2, b // 2) for *_, state, touch in pl.rims if state == "gone" for a, b in touch}), outline=pl.outline.round(3).tolist()), open(os.path.join(OUT, "plan.json"), "w"))
        if os.environ.get("V5_KIT"):                              # and onto the page: the two files, the two pictures they share, the island's entry in the manifest
            for n in ("island__lp.glb", "land__grow.glb"):
                shutil.copyfile(os.path.join(OUT, n), os.path.join(wk.KIT, n))
            for n in ("ground__color.webp", "ground__normal.webp"):
                shutil.copyfile(os.path.join(PAINT, n), os.path.join(wk.KIT, n))
            q = isle["P"].reshape(-1, 3)
            b = [round(float(v), 3) for v in (*q.min(0), *q.max(0))]
            wk.edit("manifest.json", lambda j: j["slots"]["island"]["variants"]["lp"].update(footprint=[round(b[k + 3] - b[k], 3) for k in range(3)], bounds=b, triangles=len(isle["P"])))
            print("on the page")
        if os.environ.get("V5_SAVE"):
            print(wk.save_file())
