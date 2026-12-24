"""Where the new small things stand on the island: the bucket and the tools by the anvil, pebbles along the path and at the
feet of the props; and, under `life`, where the page (story-v1/src/island/camp.ts) lays the puddles once it rains and where the
bird sits. Written into layout.json after what is there; run again, it replaces its own.

    sh out/v4/py world_place_v4.py
"""
import json
import math
import os
import sys

import numpy as np

HERE = r"D:\dev\gg-demo\blender"
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402

KIT = os.environ.get("GG_KIT") or os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))    # (floor_place_v5.py runs it on a folder of candidates)
OURS = ("bucket", "tools", "pebbles")
ANVIL = (-3.4, 1.0, 35.0)


def turf():
    j, b = gw.read(os.path.join(KIT, "island__lp.glb"))
    out = []
    for n in j["nodes"]:
        if n["name"].startswith("turf") and "mesh" in n:
            p = j["meshes"][n["mesh"]]["primitives"][0]
            q = ex.values(j, b, p["attributes"]["POSITION"]).astype(float)[ex.values(j, b, p["indices"]).ravel()]
            out.append(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).reshape(-1, 3, 3))
    return np.concatenate(out)


def ground(T, x, y):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
    v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    return float((u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[k].max())


T = turf()
x, y, yaw = ANVIL
c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
at = lambda u, v: (x + c * u - s * v, y + s * u + c * v)                                          # noqa: E731
want = [("bucket", *at(-0.50, 0.22), yaw, 1.0), ("tools", x, y, yaw, 1.0)]
want += [("pebbles", *p) for p in ((1.25, -2.22, 20, 0.9), (-0.25, -2.75, 140, 0.8), (1.62, -3.72, 250, 1.0), (-0.30, -4.35, 70, 0.9), (2.55, 0.35, 200, 0.8), (-0.72, 0.80, 310, 0.8), (1.75, 0.60, 100, 0.7))]
path = os.path.join(KIT, "layout.json")
raw = open(path, "rb").read()
j = json.loads(raw)
j["instances"] = [i for i in j["instances"] if i["slot"] not in OURS]
for slot, px, py, yaw_, scale in want:
    lift = 0.0
    j["instances"].append(dict(slot=slot, pos=[round(px, 3), round(py, 3), round(ground(T, px, py) + lift, 3)], yaw=yaw_, scale=scale))
# a puddle is level, so it lies a little over the middle of its hollow and the ground comes up through its edge: x, y, turn, size, how much over.
# In the court, where its slabs lie lowest and over their joints
PUDDLES = ((-2.30, -1.55, 6, 0.60, 0.010), (0.55, -1.85, 174, 0.50, 0.011), (2.05, -1.55, 82, 0.50, 0.006), (2.65, -0.20, 8, 0.45, 0.006), (-0.65, -1.70, 4, 0.45, 0.007), (2.50, 0.85, 170, 0.60, 0.007))
# the bird's: on the ground by the way he takes to the rope first, then on the barrel, the anvil and the table. Up: how high its top is over where it stands
PERCHES = ((-0.05, -1.6, 0.0, 150, None), (4.35, 0.95, 0.703, 200, "barrel"), (-3.35, 1.0, 0.652, 120, "anvil"), (3.15, 0.05, 0.631, 230, "table"))
foot = lambda x, y, slot: min((math.hypot(i["pos"][0] - x, i["pos"][1] - y), i["pos"][2]) for i in j["instances"] if i["slot"] == slot)[1]          # noqa: E731
j["life"] = dict(puddles=[[x, y, round(ground(T, x, y) + up, 3), a, s] for x, y, a, s, up in PUDDLES],
                 perches=[[x, y, round((foot(x, y, on) if on else ground(T, x, y)) + up, 3), a] for x, y, up, a, on in PERCHES])
text = json.dumps(j, indent=1) + ("\n" if raw.endswith(b"\n") else "")
with open(path + ".world", "w", encoding="utf8", newline="\r\n" if b"\r\n" in raw else "\n") as f:
    f.write(text)
os.replace(path + ".world", path)
print(json.dumps(j["instances"][-len(want):]), json.dumps(j["life"]))
