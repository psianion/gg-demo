"""Where the meadow grows, on the island and on the land it grows into.

    sh out/v4/py plants_place_v5.py          after plants_v5.py; writes out/v5/plants/placed.json and prints the counts
    sh out/v4/py plants_place_v5.py kit      and into the page's kit: plants__a.glb, the slots `grass` and `flowers` of the manifest, `meadow` of
                                             layout.json and of table.json's land, and which of them the land clears

floor_place_v5.py runs it for the folder it writes. A clump is a line of `meadow`: its model, x, y, z, turn, size, its tint (three numbers), and on
the land its `pop` (two); kit.ts makes a piece of each.

Grass follows two slow waves of chance some three to six tiles across: where they are high it stands along every joint and in drifts over the
tiles, where they are low the painted tile is bare. It thickens round rocks, trunks and props and toward the rim, where the tall grass is.
A figure's lane carries short tufts at most, the places where they stand none. Flowers grow in drifts of one kind, thick in the middle and
thin at the edge, with a stray or two of another; none in a lane, a standing place or the die's way. The tools and the rules about the floor
(where its joints, slabs and lanes are) are floor_place_v5.py's own.
"""
import json
import math
import os
import random
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import floor_place_v5 as fp  # noqa: E402
import glb_v4 as gw  # noqa: E402

OUT = os.path.join(HERE, "out", "v5", "plants")
SHOWN = (0.97, 0.98, 0.97)                                        # the tint of a clump on a tile of the lawn's middle green


def coloured(path, want=""):
    """A file's triangles (Z up), the colour of each, and its _RISE."""
    j, b = gw.read(path)
    P, C, R = [], [], []
    for n in j["nodes"]:
        if "mesh" in n and n["name"].startswith(want):
            a = j["meshes"][n["mesh"]]["primitives"][0]
            i = ex.values(j, b, a["indices"]).ravel()
            q = ex.values(j, b, a["attributes"]["POSITION"]).astype(float)[i] * np.array(n.get("scale", [1, 1, 1])) + np.array(n.get("translation", [0, 0, 0]))
            P.append(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).reshape(-1, 3, 3))
            c = ex.values(j, b, a["attributes"]["COLOR_0"])
            c = c[:, :3] / (np.iinfo(c.dtype).max if c.dtype.kind in "ui" else 1)
            C.append(c[i].reshape(-1, 3, 3).mean(1))
            if "_RISE" in a["attributes"]:
                R.append(ex.values(j, b, a["attributes"]["_RISE"])[i][::3])
    return np.concatenate(P), np.concatenate(C), np.concatenate(R) if R else None


def wave(x, y, size, seed):
    """Slow chance, 0 to 1, some `size` metres across."""
    def at(i, j):
        s = math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return s - math.floor(s)
    u, v = x / size, y / size
    i, j = math.floor(u), math.floor(v)
    f, g = u - i, v - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))        # noqa: E731
lush = lambda x, y: step(0.34, 0.66, 0.66 * wave(x + 40, y + 40, 1.9, 5) + 0.34 * wave(x + 40, y + 40, 0.8, 9))                  # noqa: E731

# drifts of one kind: where, how far along and across, turned, how many plants
DRIFTS = (
    ("daisy", -3.05, -2.05, 0.80, 0.32, 25, 26), ("daisy", 4.05, -1.75, 0.40, 0.25, 60, 11), ("daisy", 0.75, 2.45, 0.50, 0.25, 10, 8),
    ("poppy", 4.15, -2.40, 0.45, 0.25, 60, 10), ("poppy", -4.35, -0.35, 0.38, 0.22, 80, 6),
    ("buttercup", 2.05, -4.45, 0.48, 0.22, 25, 13), ("buttercup", -2.55, -3.95, 0.52, 0.25, -25, 14), ("buttercup", -3.0, 1.75, 0.35, 0.22, 0, 5),
    ("harebell", -3.95, -2.35, 0.42, 0.22, -30, 12), ("harebell", 2.05, 2.35, 0.38, 0.20, 20, 6), ("harebell", -0.65, -4.55, 0.38, 0.18, -5, 6),
    ("clover", -2.35, -2.95, 0.45, 0.32, 20, 11), ("clover", 3.35, -1.45, 0.36, 0.25, 0, 6), ("poppy", -0.35, -3.95, 0.34, 0.20, 10, 7),
)
KINDS = dict(daisy=("daisy_a", "daisy_a", "daisy_b", "daisy_b", "daisy_c"), buttercup=("buttercup_a", "buttercup_a", "buttercup_b"), poppy=("poppy_a", "poppy_b"), harebell=("harebell_a", "harebell_b"), clover=("clover_a", "clover_a", "clover_b"))


class Meadow:
    def __init__(self, plan, lay, floor, seed):
        self.t, self.r, self.floor, self.out = fp.Tiles(plan), random.Random(seed), floor, []
        self.solid = [(i["pos"][0], i["pos"][1], fp.SOLID[i["slot"]] * i["scale"]) for i in lay if i["slot"] in fp.SOLID]

    def firm(self, x, y, a=0.07):
        return min((self.floor(x + u, y + v)[0] or -9) for u, v in ((a, 0), (-a, 0), (0, a), (0, -a), (0, 0)))

    def near(self, x, y):
        return min((math.hypot(x - a, y - b) - c for a, b, c in self.solid), default=9)

    def crowd(self, x, y, d, kinds=("",)):
        return any(abs(x - o["at"][0]) < d and math.hypot(x - o["at"][0], y - o["at"][1]) < d and o["name"].startswith(kinds) for o in self.out)

    def put(self, name, x, y, scale, yaw=None):
        self.out.append(dict(name=name, at=[round(x, 3), round(y, 3)], yaw=round(self.r.uniform(0, 360) if yaw is None else yaw, 1), scale=round(scale, 3)))


def island(plan, lay, pools, floor, paths, squares, die):
    m = Meadow(plan, lay, floor, 21)
    t, r = m.t, m.r
    slabs = [(x, y, s) for x, y, s in plan["steps"] + plan["chips"]]
    stones = [i["pos"] for i in lay if i["slot"] == "pebbles"]
    lane = lambda x, y: float(np.hypot(paths[:, 0] - x, paths[:, 1] - y).min())                   # noqa: E731
    roll = lambda x, y: min(float(np.hypot(die[:, 0] - x, die[:, 1] - y).min()), min(math.hypot(x - a, y - b) for a, b in fp.ROLL))          # noqa: E731
    foot = lambda x, y: min(math.hypot(x - q[0], y - q[1]) for q in squares)                      # noqa: E731
    wet = lambda x, y: min(math.hypot(x - p[0], y - p[1]) - 0.62 * p[4] for p in pools)           # noqa: E731
    slab = lambda x, y: min(max(abs(x - a), abs(y - b)) - s for a, b, s in slabs)                 # noqa: E731
    stone = lambda x, y: min(math.hypot(x - q[0], y - q[1]) for q in stones)                      # noqa: E731
    kind = lambda x, y: t.kind.get(t.cell(x, y))                                                  # noqa: E731

    # ---- the flowers first: the grass closes in round them
    for k, cx, cy, a, b, turn, n in DRIFTS:
        got, w = 0, math.radians(turn)
        for _ in range(4000):
            if got == n:
                break
            u, v = r.gauss(0, 0.52) * a, r.gauss(0, 0.52) * b
            x, y = cx + u * math.cos(w) - v * math.sin(w), cy + u * math.sin(w) + v * math.cos(w)
            if kind(x, y) not in ("grass", "half") or m.firm(x, y) < -0.40 or lane(x, y) < 0.24 or foot(x, y) < 0.42 or roll(x, y) < 0.50 or wet(x, y) < 0.06 or slab(x, y) < 0.05 or stone(x, y) < 0.2 \
                    or m.near(x, y) < 0.05 or m.crowd(x, y, 0.075 if k in ("daisy", "clover") else 0.09):
                continue
            far = math.hypot(u / a, v / b)
            name = r.choice(KINDS[k][:-1] if far < 0.7 else KINDS[k][-2:])
            m.put(name, x, y, r.uniform(0.84, 1.03) * (1.0 if far < 0.8 else 0.9))
            got += 1
        if got < n:
            print("  a drift of", k, "at", (cx, cy), "has room for", got, "of", n)
    beds = [o for o in m.out]
    strays = 0
    for _ in range(4000):                                         # strays, each a pace or so from a drift of another kind
        if strays == 9:
            break
        o = r.choice(beds)
        a, d = r.uniform(0, math.tau), r.uniform(0.35, 0.9)
        x, y, k = o["at"][0] + math.cos(a) * d, o["at"][1] + math.sin(a) * d, r.choice(("daisy_c", "poppy_b", "buttercup_b", "harebell_b", "daisy_c"))
        if k[:4] == o["name"][:4] or kind(x, y) != "grass" or m.firm(x, y) < -0.40 or lane(x, y) < 0.24 or foot(x, y) < 0.42 or roll(x, y) < 0.50 or slab(x, y) < 0.05 or m.near(x, y) < 0.05 or m.crowd(x, y, 0.28):
            continue
        m.put(k, x, y, r.uniform(0.85, 1.0))
        strays += 1
    bloom = lambda x, y: min(math.hypot(x - o["at"][0], y - o["at"][1]) for o in beds)            # noqa: E731

    # ---- the grass. How much of it a place wants
    def want(x, y):
        near, R = m.near(x, y), math.hypot(x, y)
        return min(1.0, 0.92 * lush(x, y) + 0.75 * max(0, 1 - max(0, near) / 0.24) + 0.65 * step(4.35, 4.95, R) + 0.45 * step(0.45, 0.10, bloom(x, y)))

    def may(x, y, high=False):
        if m.firm(x, y) < -0.40 or foot(x, y) < 0.26 or wet(x, y) < 0.03 or slab(x, y) < (0.05 if high else 0.015) or stone(x, y) < 0.13 or m.near(x, y) < -0.02:
            return False
        return lane(x, y) > 0.30 and roll(x, y) > 0.5 if high else True

    # tall grass: against things and at the rim, in twos and threes
    spots = [(a + math.cos(w) * (c + 0.07), b + math.sin(w) * (c + 0.07)) for a, b, c in m.solid for w in np.arange(0, math.tau, 0.16 / max(c, 0.2))]
    spots += [(R * math.cos(w), R * math.sin(w)) for w in np.arange(0, math.tau, 0.035) for R in (4.62, 4.85, 5.05)]
    r.shuffle(spots)
    for x, y in spots:
        x, y = x + r.gauss(0, 0.04), y + r.gauss(0, 0.04)
        if kind(x, y) != "grass" or not may(x, y, True) or m.crowd(x, y, 0.13) or m.crowd(x, y, 0.17, ("tall",)):
            continue
        front = -y / 5 if y < 0 else 0                            # lower toward the camera, so that the camp is seen over it
        if r.random() < (step(0.50, 0.75, wave(x + 9, y + 9, 0.75, 3)) * 0.62 + 0.03) * (1 - 0.30 * front):
            m.put(r.choice(("tall_a", "tall_b", "tall_c")), x, y, r.uniform(0.78, 1.05) * (1 - 0.20 * front))
    # along the joints
    seams = []
    for (a, b), k in t.kind.items():
        for u, v in ((1, 0), (0, 1)):
            q = t.kind.get((a - u, b - v))
            if q is None or {k, q} <= {"court", "fire"}:
                continue
            for s in (0.25, 0.74):
                s += r.uniform(-0.07, 0.07)
                seams.append((t.o[0] + (a + (0 if u else s)) * t.s, t.o[1] + (b + (s if u else 0)) * t.s, 90 if u else 0, {k, q} & {"court", "half", "fire"}))
    r.shuffle(seams)
    for x, y, turn, edge in seams:
        w = want(x, y)
        if not may(x, y) or m.crowd(x, y, 0.15, ("low", "tall", "seam")) or r.random() > 0.03 + 0.80 * w * (0.75 if edge else 1):
            continue
        trod = lane(x, y) < 0.14
        if trod and r.random() < 0.55:
            continue
        m.put(r.choice(("seam_a", "seam_b")), x + r.uniform(-0.012, 0.012), y + r.uniform(-0.012, 0.012), r.uniform(0.70, 1.02) * (0.68 if trod or roll(x, y) < 0.4 else 0.78 + 0.22 * w), turn + r.choice((0, 180)) + r.uniform(-7, 7))
    # over the tiles, in drifts
    for _ in range(9000):
        x, y = r.uniform(-5.3, 5.3), r.uniform(-5.5, 5.3)
        if kind(x, y) not in ("grass", "half") or not may(x, y):
            continue
        w = want(x, y)
        if r.random() > max(0, w - 0.12) ** 1.4 * 0.8 or m.crowd(x, y, 0.135 + 0.10 * (1 - w), ("low", "seam", "tall", "tuft")):
            continue
        trod = lane(x, y) < 0.16 or roll(x, y) < 0.42
        if trod and r.random() < 0.65:
            continue
        name = r.choice(("tuft_a", "tuft_b")) if trod or w < 0.45 or kind(x, y) == "half" else r.choice(("low_a", "low_b", "low_c"))
        m.put(name, x, y, r.uniform(0.75, 1.1) * (0.75 + 0.30 * w))
    # a few short tufts in the court's joints, nearer its edge than its fire
    for (a, b), k in t.kind.items():
        if k != "court":
            continue
        for s in (0.2, 0.5, 0.8):
            for u in (0, 1):
                x, y = t.o[0] + (a + (0 if u else s)) * t.s, t.o[1] + (b + (s if u else 0)) * t.s
                if math.hypot(x - 0.3, y + 0.5) > 1.25 and lane(x, y) > 0.10 and may(x, y) and not m.crowd(x, y, 0.2) and r.random() < 0.20:
                    m.put(r.choice(("tuft_a", "tuft_b")), x, y, r.uniform(0.45, 0.70))
    return m


def land(plan, lay, was, floor):
    """The land's own: round each place where a tuft stood, a drift of two to four; where a flower stood, a few of one kind."""
    m = Meadow(plan, lay, floor, 34)
    r = m.r
    paved = lambda x, y: any(math.hypot(x - a, y - b) < s + 0.06 for a, b, s in plan["paved"])    # noqa: E731
    trees = [(p["at"][0], p["at"][1], fp.SOLID[p["slot"]] * p["scale"] * 0.8) for p in was if p["slot"] in fp.SOLID]
    m.solid = trees
    for p in was:
        if p["slot"] not in ("grass", "flowers"):
            continue
        x0, y0 = p["at"][:2]
        if p["slot"] == "flowers":
            k = ("daisy", "buttercup", "poppy", "daisy", "harebell")[int(5 * wave(x0 + 50, y0 + 50, 3.0, 12)) % 5]
            names, n, d = KINDS[k], 2, 0.12
        else:
            names, n, d = None, r.choice((1, 2, 2, 3, 3)), 0.34
        for _ in range(60):
            if n == 0:
                break
            x, y = x0 + r.gauss(0, d), y0 + r.gauss(0, d)
            yaw = None
            name = r.choice(names) if names else r.choice(("low_a", "low_b", "low_c", "seam_a", "seam_b", "seam_a", "tall_b" if m.near(x, y) < 0.4 else "low_b"))
            if name.startswith("seam"):
                u, v = (x - m.t.o[0]) / m.t.s, (y - m.t.o[1]) / m.t.s
                if abs(u - round(u)) < abs(v - round(v)):
                    x, yaw = m.t.o[0] + round(u) * m.t.s, 90 + r.uniform(-7, 7)
                else:
                    y, yaw = m.t.o[1] + round(v) * m.t.s, r.uniform(-7, 7)
            if m.floor(x, y)[0] is None or paved(x, y) or m.near(x, y) < 0 or m.crowd(x, y, 0.08 if names else 0.14):
                continue
            m.put(name, x, y, r.uniform(0.80, 1.15), yaw)
            n -= 1
    return m


def pop(top, rise, x, y, r):
    """The land's scales a piece grows between: from when the last tile under it, as far round as it reaches, is up. None: too late to be up at all."""
    s = 1.05
    for q in (0, 0.25, 0.5, 0.75, 1):
        for w in np.arange(32 if q else 1) / 32 * math.tau:
            z, i = top(x + r * q * math.cos(w), y + r * q * math.sin(w))
            if z is not None:
                s = max(s, float(rise[i][1]))
    s = math.ceil(s * 1000) / 1000
    return [s, round(min(7.0, s * 1.04 + 0.08), 4)] if s < 6.9 else None


def sow(KIT, write=False):
    """For the island and the land that lie in a kit folder; written into it, if asked."""
    plan = fp.J(fp.V5, "plan.json")
    lay, tab = fp.J(KIT, "layout.json"), fp.J(KIT, "table.json")
    T, C, _ = coloured(os.path.join(KIT, "island__lp.glb"), "turf")
    L, LC, rise = coloured(os.path.join(KIT, "land__grow.glb"))
    floor, top = fp.Top(T), fp.Top(L)
    squares = [s["at"] for s in tab["table"]["squares"].values()]
    die = fp.rolled()
    isle = island(plan, lay["instances"], lay["life"]["puddles"], floor, fp.trodden(), squares, die)
    both = lambda x, y: max((q for q in (floor(x, y), top(x, y)) if q[0] is not None), key=lambda q: q[0], default=(None, -1))        # noqa: E731
    far = land(plan, lay["instances"], fp.J(fp.WAS, "table.json")["table"]["land"]["pieces"], both)

    # each clump takes its tile's green: how that stands to the lawn's middle one
    def shade(x, y):
        a, b = t.cell(x, y)
        if t.kind.get((a, b), "grass") != "grass":                # half court, half grass: the lawn's middle green
            return None
        cx, cy = t.o[0] + (a + 0.5) * t.s, t.o[1] + (b + 0.5) * t.s
        got = []
        for u in (-0.2, 0, 0.2):
            for v in (-0.2, 0, 0.2):
                (z0, i0), (z1, i1) = floor(cx + u, cy + v), top(cx + u, cy + v)
                if z0 is not None and (z1 is None or z0 >= z1):
                    got.append(C[i0])
                elif z1 is not None:
                    got.append(LC[i1])
        return np.median(got, 0) if got else None
    t = isle.t
    for m in (isle, far):
        for o in m.out:
            o["shade"] = shade(*o["at"])
    middle = np.median([o["shade"] for o in isle.out if o["shade"] is not None], 0)
    out, late = dict(island=[], land=[], cleared=[]), 0
    reach = {k: max(math.hypot(a, b) for a in v["bounds"][0:4:3] for b in v["bounds"][1:5:3]) * 0.75 for k, v in json.load(open(os.path.join(OUT, "models.json"))).items()}
    for key, m in (("island", isle), ("land", far)):
        for o in m.out:
            x, y = o["at"]
            under = floor if key == "island" else both
            z = under(x, y)[0]
            if z is None or o["name"].startswith("seam"):         # its joint is a groove: it stands as high as the tiles beside it
                z = max(q for q in (under(x + a, y + b)[0] for a, b in ((0.04, 0), (-0.04, 0), (0, 0.04), (0, -0.04), (0, 0))) if q is not None) - 0.006
            k = np.clip(o["shade"] / middle, 0.74, 1.30) if o["shade"] is not None else np.ones(3)
            k = np.clip(np.array(SHOWN) * k * (0.93 + 0.14 * wave(x + 70, y + 70, 0.5, 2)), 0.4, 1.0)
            e = dict(name=o["name"], at=[x, y, round(z - 0.003, 3)], yaw=o["yaw"], scale=o["scale"], tint=[round(float(v), 3) for v in k])
            if key == "land":
                e["pop"] = pop(top, rise, x, y, reach[o["name"]] * o["scale"])
                if e["pop"] is None:                              # its last tile is only there as the land stops growing
                    late += 1
                    continue
            else:
                # what the land clears round the die and the sack: the flowers and the tall grass of the old rule, the low grass only where the die itself goes
                far_ = min(float(np.hypot(die[:, 0] - x, die[:, 1] - y).min()), min(math.hypot(x - a, y - b) for a, b in fp.ROLL))
                small = o["name"].startswith(("low", "seam", "tuft"))
                if far_ < (0.40 if small else 0.72) or not small and any(math.hypot(x - a, y - b) < c for a, b, c in fp.CLEAR):
                    out["cleared"].append(len(out["island"]))
            out[key].append(e)
    json.dump(out, open(os.path.join(OUT, "placed.json"), "w"), separators=(",", ":"))
    tri = {k: v["triangles"] for k, v in json.load(open(os.path.join(OUT, "models.json"))).items()}
    for key in ("island", "land"):
        c = {}
        for e in out[key]:
            c[e["name"]] = c.get(e["name"], 0) + 1
        grass = {k: n for k, n in c.items() if k.startswith(("low", "seam", "tall", "tuft"))}
        kinds = {}
        for k, n in c.items():
            if k not in grass:
                kinds[k.split("_")[0]] = kinds.get(k.split("_")[0], 0) + n
        print(key.upper(), "triangles", sum(tri[k] * n for k, n in c.items()), "; grass", sum(grass.values()), "clumps,", sum(tri[k] * n for k, n in grass.items()), "triangles", dict(sorted(grass.items())), "; flowers", sum(kinds.values()), kinds)
    if write:
        keep(KIT, out, lambda p: pop(top, rise, *p["at"][:2], (0.7 if p["slot"] == "bush" else fp.SOLID[p["slot"]]) * p["scale"]))
    print("left out of the land, their tiles come too late:", late)
    print("cleared for the die and the sack:", len(out["cleared"]), "; placed.json", os.path.getsize(os.path.join(OUT, "placed.json")), "bytes; the lawn's middle green (linear)", np.round(middle, 3).tolist())


def keep(KIT, out, when):
    """Our own entries of the kit's files, and when each other piece of the land comes up; what else they hold stays as it is."""
    fp.TO = KIT
    line = lambda e: " ".join([e["name"], *("%g" % v for v in (*e["at"], e["yaw"], e["scale"], *e["tint"], *e.get("pop", ())))])                  # noqa: E731
    slot = lambda n: "grass" if n.startswith(("low", "seam", "tuft", "tall")) else "flowers"      # noqa: E731
    shutil.copyfile(os.path.join(OUT, "plants__a.glb"), os.path.join(KIT, "plants__a.glb"))
    man = fp.J(KIT, "manifest.json")
    m = json.load(open(os.path.join(OUT, "models.json")))
    for s, first in (("grass", "low_a"), ("flowers", "daisy_a")):
        man["slots"][s] = dict(default=first, variants={k: dict(glb="plants__a.glb", node=k, footprint=[round(v["bounds"][i + 3] - v["bounds"][i], 3) for i in range(3)], bounds=v["bounds"], triangles=v["triangles"], source="blender/plants_v5.py")
                                                         for k, v in m.items() if slot(k) == s})
    fp.save("manifest.json", man)
    lay = fp.J(KIT, "layout.json")
    lay["instances"] = [i for i in lay["instances"] if i["slot"] not in ("grass", "flowers")]
    lay["meadow"] = [line(e) for e in out["island"]]
    fp.save("layout.json", lay)
    tab = fp.J(KIT, "table.json")
    land = tab["table"]["land"]
    land["pieces"] = [p for p in land["pieces"] if p["slot"] not in ("grass", "flowers")]
    for p in land["pieces"]:
        p["pop"] = when(p) or p["pop"]
    land["meadow"] = [line(e) for e in out["land"]]
    land["cleared"] = [c for c in land["cleared"] if c["slot"] not in ("grass", "flowers")] + [dict(slot=slot(e["name"]), variant=e["name"], at=e["at"]) for e in (out["island"][i] for i in out["cleared"])]
    fp.save("table.json", tab)


if __name__ == "__main__":
    sow(fp.KIT, "kit" in sys.argv[1:])
