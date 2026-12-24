"""What stands on the new floor and on the land round it, set down on the tiles: the grass and the flowers (plants_place_v5.py), the
loose rubble clear of the keel, the land's own pieces (and which of the island's the land clears), and the floor's plan in the
manifest, from which the page draws the pencil island.

ORDER: after floor_v5.py and plants_v5.py (it plants what that made), and again after any run of table.py that writes table.json (it writes the land's old pieces back).

    node live.mjs run floor_v5.py V5_RUN=build                       first: the island, the land and plan.json in out/v5/
    sh out/v4/py floor_place_v5.py                                   candidates in out/v5/kit/, the page's kit untouched
    sh out/v4/py floor_place_v5.py kit                               the page's kit itself

It runs world_place_v4.py (the bucket, the tools, the pebbles, the puddles, the bird's perches) for the same folder first, and
replaces its own: run again, it gives the same.
"""
import json
import math
import os
import random
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402

V5 = os.path.join(HERE, "out", "v5")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
TO = KIT if "kit" in sys.argv[1:] else os.path.join(V5, "kit")
WAS = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "backup-before", "story-v1", "public", "models", "kit"))
FILES = "layout.json", "table.json", "manifest.json"
RIM = 5.1
# table.py's own rules for what the land clears round the die and the sack (CLEAR), and under the die's roll (ROLL_CLEAR)
CLEAR = ((0.50, -3.15, 1.30), (1.06, -4.30, 1.25))
ROLL = ((2.6, -3.9), (3.3, -2.3), (2.363, -2.966), (2.467, -3.12), (2.654, -2.637), (2.732, -2.861), (2.783, -3.252), (1.806, -2.765), (2.024, -2.536),
        (2.141, -2.882), (2.196, -2.554), (2.35, -2.671), (2.499, -3.105), (2.579, -3.057), (2.786, -2.826), (2.901, -2.734))
BIG = ("bush", 2.6, -3.9), ("bush", 3.3, -2.3), ("rock_medium", 3.5, -3.3)
# of the land's old pieces: a bush at a joint, all but inside a pine. It fell out while the joints there had no ground in them, and stays out
LEFT_OUT = (("bush", 6.099, 3.697),)
# how far round its middle a piece keeps the grass off, a metre of its size
SOLID = dict(hero_tree=0.55, pine=0.42, rock_large=0.62, rock_medium=0.46, rock_small=0.32, signpost=0.22, barrel=0.40, crate=0.45, chest=0.50, anvil=0.45, banner=0.28, table=0.6,
             bush=0.55, mushroom=0.25, sack=0.34, seat_log=0.6, bench=0.45, lantern_post=0.2, campfire=1.1, bucket=0.18)


def J(folder, name):
    return json.load(open(os.path.join(folder, name), encoding="utf8"))


def save(name, j):
    """In the hand the page's file is written in."""
    raw = open(os.path.join(WAS, name), "rb").read()
    if name == "table.json":
        t = json.dumps(j, separators=(",", ":"))
    else:
        t = json.dumps(j, indent=1, ensure_ascii=b"\\u" in raw) + ("\n" if raw.endswith(b"\n") else "")
    p = os.path.join(TO, name)
    with open(p + ".new", "w", encoding="utf8", newline="\r\n" if b"\r\n" in raw else "\n") as f:
        f.write(t)
    os.replace(p + ".new", p)


def triangles(path, want=""):
    """The triangles of a file's meshes whose names start so, Z up; and _RISE's a triangle, if it has them."""
    j, b = gw.read(path)
    P, R = [], []
    for n in j["nodes"]:
        if "mesh" in n and n["name"].startswith(want):
            a = j["meshes"][n["mesh"]]["primitives"][0]
            i = ex.values(j, b, a["indices"]).ravel()
            q = ex.values(j, b, a["attributes"]["POSITION"]).astype(float)[i] + np.array(n.get("translation", [0, 0, 0]))
            P.append(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).reshape(-1, 3, 3))
            if "_RISE" in a["attributes"]:
                R.append(ex.values(j, b, a["attributes"]["_RISE"])[i][::3])
    return np.concatenate(P), np.concatenate(R) if R else None


class Top:
    """The highest of some triangles over a place; and which it is."""

    def __init__(self, T):
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        self.of = np.where(np.abs(d) > 1e-9)[0]
        self.a, self.b, self.c, self.d = a[self.of], b[self.of], c[self.of], d[self.of]
        self.lo, self.hi = T[self.of, :, :2].min(1) - 1e-6, T[self.of, :, :2].max(1) + 1e-6

    def __call__(self, x, y):
        k = np.where((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 1] <= y) & (self.hi[:, 1] >= y))[0]
        a, b, c, d = self.a[k], self.b[k], self.c[k], self.d[k]
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
        v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        on = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        if not on.any():
            return None, -1
        z = (u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[on]
        i = int(z.argmax())
        return float(z[i]), int(self.of[k[on][i]])


class Tiles:
    """The grid, and a place beside a joint: a finger off it, on the tile, so that the foot is on ground and not down the joint."""

    def __init__(self, plan):
        self.o, self.s = plan["origin"], plan["cell"]
        self.kind = {(a, b): k for a, b, k in plan["cells"]}

    def cell(self, x, y):
        return math.floor((x - self.o[0]) / self.s), math.floor((y - self.o[1]) / self.s)

    def beside(self, x, y, off, r):
        u, v = (x - self.o[0]) / self.s, (y - self.o[1]) / self.s
        side = r.choice((-1, 1)) * off
        if abs(u - round(u)) < abs(v - round(v)):
            return self.o[0] + round(u) * self.s + side, y
        return x, self.o[1] + round(v) * self.s + side


def trodden():
    """Where the figures' keyed paths go on the ground, thinned."""
    out = []

    def walk(o, name):
        if isinstance(o, dict):
            if all(k in o for k in "xyz") and isinstance(o["x"], list) and "cloud" not in name and "look" not in name and "sack" not in name and "die" not in name:
                q = np.stack([np.array(o[k], float) for k in "xyz"], 1)
                q = q[(q[:, 2] < 0.35) & (np.hypot(q[:, 0], q[:, 1]) < 5.6)]
                out.extend(map(tuple, np.unique((q[:, :2] / 0.08).round(), axis=0) * 0.08))
            for k in o:
                walk(o[k], name + " " + k)
        elif isinstance(o, list) and len(o) < 12:
            for k in o:
                walk(k, name)
    for n in ("dock.json", "chips.json", "table.json"):
        walk(J(WAS, n), n)
    return np.unique(np.array(out), axis=0)


def rolled():
    """Where the die goes along the ground, from table.json."""
    d = J(WAS, "table.json")["scroll"]["die"]
    q = np.array([[x, y] for x, y, z, on in zip(d["x"], d["y"], d["z"], d["shown"]) if on > 0.5 and z < 0.45])
    return np.unique((q / 0.1).round(), axis=0) * 0.1


def adrift(lay, rock):
    """The loose rubble, each moved straight out from under the island until it hangs clear of the rock, the roots and what else floats, and up
    until it hangs no lower in the homepage's picture than the old island's lowest did, at rest or tipped by the visitor."""
    views = [(math.sin(math.radians(e)), math.cos(math.radians(e))) for e in (15, 23, 31)]
    low = lambda p, s: np.array([a * p[1] + b * (p[2] - 0.35 * s) for a, b in views])             # noqa: E731    how high its foot is on the screen, in metres
    least = np.min([low(i["pos"], i["scale"]) for i in J(WAS, "layout.json")["instances"] if i["slot"] == "rubble"], 0) + 0.18
    P = np.concatenate([(rock * w[None, :, None]).sum(1) for w in np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, 6) for b in np.linspace(0, 1, 6) if a + b <= 1.0001])])
    for i in lay:
        if i["slot"] != "rubble":
            continue
        x, y, z = i["pos"]
        way = np.array((x, y + 1.2))
        way /= np.linalg.norm(way)
        side = np.array((-way[1], way[0]))
        for n in range(3000):
            k, z = n % 60, i["pos"][2] + 0.10 * (n // 60)
            c = np.array((x, y)) + way * 0.08 * k
            if (low((*c, z), i["scale"]) < least).any():
                continue
            d = np.linalg.norm(P - (*c, z), axis=1).min()
            q = P[(np.abs((P[:, :2] - c) @ side) < 0.15) & (np.abs(P[:, 2] - z) < 0.25)]
            if d > 0.42 * i["scale"] + 0.16 and not ((q[:, :2] - c) @ way > 0).any():
                break
        else:
            raise RuntimeError(("no clear air for", i))
        i["pos"] = [round(float(c[0]), 3), round(float(c[1]), 3), round(z, 3)]


def land_pieces(plan, was, floor, top):
    """table.py's pieces for the grown land, on the tiles: trees, bushes and rocks where they were, the small things beside a joint; when each comes up
    is set by plants_place_v5.py. None on a slab of the path, none of LEFT_OUT, and none past the land's edge, where no window looks."""
    t, r, out, lost = Tiles(plan), random.Random(8), [], 0
    for p in was:
        x, y = p["at"][:2]
        if p["slot"] in ("grass", "flowers", "mushroom"):
            if p["slot"] == "grass" and r.random() < 0.25:        # the lawn's tiles stay open
                lost += 1
                continue
            x, y = t.beside(x, y, 0.05, r)
        x, y = round(x, 3), round(y, 3)
        z0, z1 = floor(x, y)[0], top(x, y)[0]
        z = max([z for z in (z0, z1) if z is not None], default=None)
        if z is None or any(math.hypot(x - a, y - b) < s + (0.15 if p["slot"] in ("grass", "flowers", "mushroom") else 0) for a, b, s in plan["paved"]) \
                or (p["slot"], x, y) in LEFT_OUT \
                or any(o["slot"] == p["slot"] and math.hypot(x - o["at"][0], y - o["at"][1]) < 0.16 for o in out):
            lost += 1
            continue
        out.append(dict(slot=p["slot"], variant=p["variant"], at=[x, y, round(z - 0.004, 3)], yaw=p["yaw"], scale=round(p["scale"] * (0.75 if p["slot"] == "grass" else 1), 3), pop=p["pop"]))
    print("the land's pieces", len(out), "of", len(was), "(left out:", lost, ")")
    return [o for o in out if o["slot"] not in ("grass", "flowers")]                              # those are plants_place_v5.py's now


def cleared(lay, manifest):
    """What of the island's the land clears: table.py's rule, and whatever small stands where the die goes."""
    out, die = [], rolled()
    for i in lay:
        s, (x, y, z) = i["slot"], i["pos"]
        small = s in ("grass", "flowers", "rubble", "mushroom", "bush")
        if small and any(math.hypot(x - a, y - b) < c for a, b, c in CLEAR) or s in ("grass", "flowers") and (any(math.hypot(x - a, y - b) < 0.34 for a, b in ROLL) or np.hypot(die[:, 0] - x, die[:, 1] - y).min() < 0.72) \
                or any(s == n and math.hypot(x - a, y - b) < 0.05 for n, a, b in BIG):
            out.append(dict(slot=s, variant=i.get("variant") or manifest["slots"][s]["default"], at=[x, y, z]))
    return out


def under(rock):
    """The rock's outline at a few depths, for the pencil: about its own middle, how far it goes each of 14 ways round."""
    out, n = [], 14
    low = float(rock[..., 2].min())
    for z in (-0.45, -1.25, -2.05, -2.90, -3.75, -4.55):
        if z < low + 0.25:
            break
        a, b = rock.reshape(-1, 3), np.roll(rock, -1, 1).reshape(-1, 3)
        k = (a[:, 2] - z) * (b[:, 2] - z) < 0
        f = ((z - a[k, 2]) / (b[k, 2] - a[k, 2]))[:, None]
        q = (a[k] + (b[k] - a[k]) * f)[:, :2]
        c = (q.min(0) + q.max(0)) / 2
        d = q - c
        way = np.arange(n) / n * math.tau
        far = [float((d @ (math.cos(w), math.sin(w)))[np.abs((np.arctan2(d[:, 1], d[:, 0]) - w + math.pi) % math.tau - math.pi) < 0.24].max(initial=0)) for w in way]
        far = [v if v > 0.05 else (far[i - 1] + far[(i + 1) % n]) / 2 for i, v in enumerate(far)]
        out.append(dict(z=z, at=[round(float(v), 2) for v in c], r=[round(v, 2) for v in far]))
    i = rock.reshape(-1, 3)[rock.reshape(-1, 3)[:, 2].argmin()]
    return dict(rings=out, tip=[round(float(i[0]), 2), round(float(i[1]), 2), round(low, 2)])


def main():
    os.makedirs(TO, exist_ok=True)
    if TO != KIT:
        for n in FILES:
            shutil.copyfile(os.path.join(KIT, n), os.path.join(TO, n))
    for n in ("island__lp.glb", "land__grow.glb"):
        shutil.copyfile(os.path.join(V5, n), os.path.join(TO, n))
    subprocess.run([sys.executable, os.path.join(HERE, "world_place_v4.py")], env={**os.environ, "GG_KIT": TO}, check=True, stdout=subprocess.DEVNULL)
    plan = J(V5, "plan.json")
    isle = os.path.join(TO, "island__lp.glb")
    T, _ = triangles(isle, "turf")
    L, _ = triangles(os.path.join(TO, "land__grow.glb"))
    floor, top = Top(T), Top(L)
    rock = triangles(isle, "crag")[0]
    drift = np.concatenate([rock, triangles(isle, "boulder")[0], triangles(isle, "fringe_root")[0]])
    # ---- layout.json
    lay = J(TO, "layout.json")
    was = lay["instances"]
    lay["instances"] = [i for i in was if i["slot"] not in ("grass", "flowers", "path_stones")]
    home = {(i["yaw"], i["scale"]): i["pos"] for i in J(WAS, "layout.json")["instances"] if i["slot"] == "rubble"}
    for i in lay["instances"]:
        if i["slot"] == "rubble":
            i["pos"] = list(home[(i["yaw"], i["scale"])])
    adrift(lay["instances"], drift)
    save("layout.json", lay)
    # ---- the manifest
    man = J(TO, "manifest.json")
    all_ = triangles(isle)[0]
    b = [round(float(v), 3) for v in (*all_.reshape(-1, 3).min(0), *all_.reshape(-1, 3).max(0))]
    of = lambda *k: [[a, c, h] for (a, c, w), h in zip(plan["cells"], plan["top"]) if w in k]                               # noqa: E731
    floor_plan = dict(note="the floor's tiles: each cell is (i, j, how high its middle lies) and starts at origin + (i, j) * cell, Blender's axes; `half` is part court, part grass; `slab` the stepping slabs (x, y, half a side); "
                           "`missing` cells have lost a tile or a part of one; `rim` is the outline, round to the left; `under` the rock's outline at a few depths",
                      cell=plan["cell"], origin=[round(v, 4) for v in plan["origin"]], grass=of("grass"), court=of("court", "fire"), half=of("half"),
                      slab=plan["steps"], missing=plan["gone"], rim=plan["outline"], under=under(rock))
    v = man["slots"]["island"]["variants"]["lp"]
    v.update(footprint=[round(b[k + 3] - b[k], 3) for k in range(3)], bounds=b, triangles=len(all_), source="blender/floor_v5.py", plan=floor_plan)
    save("manifest.json", man)
    # ---- table.json
    tab = J(TO, "table.json")
    land = tab["table"]["land"]
    land["pieces"] = land_pieces(plan, J(WAS, "table.json")["table"]["land"]["pieces"], floor, top)
    land["cleared"] = cleared(lay["instances"], man)
    land.pop("keys", None), land.pop("hide", None)
    land["track"] = "scroll.land.s: how far out the land has grown, in rims (1 at today's)"
    land["note"] = "the land is tiles that rise into place, each by its own _RISE (s0, s1, drop) in the file; the island stays; each piece scales by smoothstep(pop[0], pop[1], s(u)) times its scale; " \
                   "each cleared one by 1 - smoothstep over cleared_shrink"
    save("table.json", tab)
    import plants_place_v5
    plants_place_v5.sow(TO, True)
    # ---- the check: what is set anew stands on the floor it was set on; what kept its place has today's ground under it still
    old = Top(triangles(os.path.join(WAS, "island__lp.glb"), "turf")[0])
    worst, over, n = {}, 0, 0
    for i in lay["instances"]:
        if i["slot"] in ("island", "cloud", "d20", "rubble"):
            continue
        x, y, z = i["pos"]
        anew = i["slot"] in ("pebbles", "bucket", "tools")
        d = abs(floor(x, y)[0] - (z if anew else old(x, y)[0]))
        n, over = n + 1, over + (d > 0.015)
        worst[i["slot"]] = max(worst.get(i["slot"], 0), round(d * 1000, 1))
    for x, y, z, *_ in lay["life"]["puddles"]:
        d = abs(z - floor(x, y)[0])
        n, over = n + 1, over + (d > 0.0151)
        worst["puddles"] = max(worst.get("puddles", 0), round(d * 1000, 1))
    print("RULE 1, everything the layout stands on the ground:", n, "places; over 15 mm:", over, "; worst a kind, mm:", worst)
    c = {}
    for i in lay["instances"]:
        c[i["slot"]] = c.get(i["slot"], 0) + 1
    was_ = {}
    for i in J(WAS, "layout.json")["instances"]:
        was_[i["slot"]] = was_.get(i["slot"], 0) + 1
    print("changed counts:", {k: (was_.get(k, 0), c.get(k, 0)) for k in {**was_, **c} if was_.get(k, 0) != c.get(k, 0)}, "; cleared", len(land["cleared"]))
    tri = {k: s["variants"][s["default"]].get("triangles") or 0 for k, s in man["slots"].items()}
    grown = {}
    for p in land["pieces"]:
        grown[p["slot"]] = grown.get(p["slot"], 0) + 1
    was_land = {}
    for p in J(WAS, "table.json")["table"]["land"]["pieces"]:
        was_land[p["slot"]] = was_land.get(p["slot"], 0) + 1
    print("triangles of what stands there but the plants, today and now: island", sum(tri[k] * n for k, n in was_.items() if k not in ("island", "d20", "grass", "flowers")), sum(tri[k] * n for k, n in c.items() if k not in ("island", "d20")),
          "; land", sum(tri[k] * n for k, n in was_land.items() if k not in ("grass", "flowers")), sum(tri[k] * n for k, n in grown.items()))
    print("puddles", lay["life"]["puddles"], "\nrubble", [i["pos"] for i in lay["instances"] if i["slot"] == "rubble"])
    print("written:", {n: os.path.getsize(os.path.join(TO, n)) for n in (*FILES, "island__lp.glb", "land__grow.glb")})


if __name__ == "__main__":
    main()
