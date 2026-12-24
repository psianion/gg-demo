"""The near clouds: the few that hang about the island in front of the painted sky (story-v1/src/island/sky.ts paints the far
ones). Three sizes, each a flat-based heap of puffs with its tallest off the middle, faceted as the world is, light above
and shaded below; and where they hang.

    node live.mjs run sky_v5.py V5_SKY=write      cloud__a (the large one), cloud__b and cloud__c.glb in the kit, their entries of
                                                  manifest.json, and the clouds of layout.json

ORDER: any time after assemble.py, which writes layout.json whole with the old clouds in it. Of layout.json it changes the
clouds and nothing else, and floor_place_v5.py leaves them as they are, so those two may run in either order. Run again, it
gives the same. The weather's own cloud (world_make_v4.py H5s) is not one of these.
"""
import importlib
import math
import os
import random
import sys

import bmesh
import numpy as np
from mathutils import Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
RUN = os.environ.get("V5_SKY", "")
os.environ["V5_SKY"] = os.environ["GG_RUN"] = ""
import kit_v2 as k2  # noqa: E402
import world_kit_v4 as wk  # noqa: E402

importlib.reload(wk)

# each puff: x, y, z of its middle, how big round it is. The sun is to the left, so the tallest stands left of the middle and they tail off to the right
PUFFS = dict(
    a=((-0.96, 0.02, 0.13, 0.21), (-0.64, 0.05, 0.25, 0.33), (-0.22, 0.02, 0.38, 0.46), (-0.10, 0.10, 0.78, 0.33), (0.27, -0.02, 0.33, 0.40), (0.40, 0.10, 0.60, 0.25),
       (0.72, 0.02, 0.20, 0.30), (1.06, -0.02, 0.11, 0.20), (-0.42, -0.27, 0.15, 0.25), (0.12, -0.30, 0.14, 0.26), (-0.55, 0.04, 0.55, 0.21)),
    b=((-0.60, 0.0, 0.11, 0.19), (-0.26, 0.02, 0.27, 0.34), (-0.05, 0.05, 0.52, 0.23), (0.20, -0.02, 0.22, 0.30), (0.55, 0.0, 0.12, 0.20), (0.0, -0.21, 0.11, 0.19)),
    c=((-0.32, 0.0, 0.09, 0.15), (-0.04, 0.0, 0.19, 0.24), (0.26, 0.02, 0.10, 0.17)),
)
# where they hang, in the layout's axes: in two groups, the large one low on the right with a small one off its shoulder, two
# to the left; and one alone, high. None is before the moon, and none reaches further to the left than the old ones did (the homepage's words)
HANG = (("a", (5.9, -1.4, -2.0), -8, 1.6), ("c", (7.4, -0.4, -0.3), 12, 1.2), ("b", (-5.5, 1.6, 1.3), 10, 1.4),
        ("c", (-5.6, -0.4, -0.9), -14, 1.2), ("b", (-3.6, -2.4, -3.6), 6, 1.35), ("c", (5.6, 5.2, 4.3), -6, 1.5))
SHADE, BODY, LIT = np.array((0.42, 0.50, 0.70)), np.array((0.80, 0.84, 0.92)), np.array((1.0, 0.985, 0.95))         # linear


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(kind):
    puffs, r = PUFFS[kind], random.Random(31)
    b = k2.Build("cloud_" + kind, 5)
    inside = lambda p, i: any(j != i and p.z > 0.012 and (p - Vector(q[:3])).length < q[3] * 0.94 for j, q in enumerate(puffs))     # noqa: E731
    for i, (x, y, z, size) in enumerate(puffs):
        bm = bmesh.new()
        try:
            bmesh.ops.create_icosphere(bm, subdivisions=3 if size >= 0.32 else 2, radius=1.0)
            turn = r.uniform(0, math.tau)
            pts = []
            for v in bm.verts:
                c, s = math.cos(turn), math.sin(turn)
                p = Vector((v.co.x * c - v.co.y * s, v.co.x * s + v.co.y * c, v.co.z)) * size * r.uniform(0.965, 1.035)
                p += Vector((x, y, z))
                p.z = max(p.z, 0.003 * i)                               # the base is flat, a hair apart from puff to puff
                pts.append(p)
            faces = [[v.index for v in f.verts] for f in bm.faces]
        finally:
            bm.free()
        # what lies within another puff is never seen, nor the base: they are looked down on, and lift away before the camera comes under them
        faces = [f for f in faces if not all(inside(pts[k], i) for k in f) and max(pts[k].z for k in f) > 0.003 * i + 1e-6 and (pts[f[1]] - pts[f[0]]).cross(pts[f[2]] - pts[f[0]]).length > 2e-7]
        used = sorted({k for f in faces for k in f})
        at = {k: n for n, k in enumerate(used)}
        b.raw([pts[k] for k in used], [[at[k] for k in f] for f in faces], "snow")
    high = max(z + s for _, _, z, s in puffs)

    def paint(m):
        """Lit from above and a little from the left, in three tones that run into one another; darkest along the base."""
        light = np.array((-0.38, -0.12, 0.92))
        f = (m["N"] @ (light / np.linalg.norm(light)))[:, None] * 0.5 + 0.5
        h = np.clip(m["P"][:, :, 2] / high, 0, 1)
        t = 0.62 * f + 0.46 * h
        w0, w1 = smooth(0.18, 0.50, t)[..., None], smooth(0.52, 0.86, t)[..., None]
        c = (SHADE * (1 - w0) + BODY * w0) * (1 - w1) + LIT * w1
        near = m["C"][:, :, :3].mean(2, keepdims=True)                   # how open it lies: the creases between the puffs a little darker
        m["C"][:, :, :3] = c * (0.78 + 0.22 * np.clip(near / near.max(), 0, 1))
        m["C"][:, :, 3] = 1

    m = wk.bake(b, ao=0.5, edge=0.0, rise=0.0, jitter=0.02, post=paint)
    return wk.write("cloud__" + kind, m), m


def hang(lay):
    first = next(i for i, o in enumerate(lay["instances"]) if o["slot"] == "cloud")
    rest = [o for o in lay["instances"] if o["slot"] != "cloud"]
    lay["instances"] = rest[:first] + [dict(slot="cloud", pos=list(at), yaw=yaw, scale=size, variant=v) for v, at, yaw, size in HANG] + rest[first:]


def write():
    was, wk.COL = wk.COL, "v5_sky_clouds"
    tris = {}
    try:
        for i, kind in enumerate(PUFFS):
            r, m = cloud(kind)
            wk.stand("cloud_v5_" + kind, m, (300 + 3.5 * i, -8, 0))
            wk.listed([("cloud", kind, r, {})])
            tris[kind] = r["tris"]
            print(r["name"], r["tris"], "tris", r["kb"], "KB", r["bounds"])
    finally:
        wk.COL = was
    wk.edit("manifest.json", lambda j: [j["slots"]["cloud"]["variants"][k].update(source="blender/sky_v5.py") for k in PUFFS])
    wk.edit("layout.json", hang)
    print("clouds as they hang:", len(HANG), "of", sum(tris[v] for v, *_ in HANG), "triangles")


if RUN == "write":
    write()
