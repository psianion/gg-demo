"""The ground the camp stands on: the island, the land it grows into and the map sheet, repainted face by face on today's own
shapes, with rock and roots hung on the island's side. Written to the kit under today's names.

    node live.mjs run world_ground_v4.py GG_RUN=ground GG_IDS="I1 I2 I3"

What must hold, and is checked here: every face of today's ground stays where it was (feet, props and the entrance's edge
lie on it) and stays grass or earth as it was, so the clearing and the path keep their outline; the land's first shape is
the island's ground to the point and to the colour, so that one gives way to the other unseen; the land keeps its four shapes.
"""
import importlib
import math
import os
import random
import sys

import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
RUN = os.environ.get("GG_RUN", "")
os.environ["GG_RUN"] = ""
import world_make_v4 as wm  # noqa: E402

importlib.reload(wm)
k2, na, wk = wm.k2, wm.na, wm.wk
gw, ex = wk.gw, wk.ex
V, T, TAU = Vector, k2.T, math.tau
sm, lin = na.sm, wm.lin
NEW = "boulder_new", "fringe_new"                                # the page hides these with the island's own ground (table.ts GROUND)
KEYS = ("s1", "s1.6", "s2.6", "s4.2")


# ---------------------------------------------------------------- today's files
def acc(j, blob, i):
    a = j["accessors"][i]
    if "sparse" not in a:
        return ex.values(j, blob, i)
    s = a["sparse"]
    out = np.zeros((a["count"], ex.K[a["type"]]), ex.NP[a["componentType"]])

    def part(d, t, k):
        return np.frombuffer(blob, ex.NP[t], s["count"] * k, j["bufferViews"][d["bufferView"]].get("byteOffset", 0) + d.get("byteOffset", 0)).reshape(s["count"], k)
    out[part(s["indices"], s["indices"]["componentType"], 1).ravel()] = part(s["values"], a["componentType"], out.shape[1])
    return out


zup = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1).astype(float)                    # noqa: E731


def read(name):
    """A file's triangles, each with its node's name: P (n, 3, 3), C (n, 3), and its shapes if it has any."""
    j, blob = gw.read(os.path.join(wk.OLD, name + ".glb"))
    P, C, N, S = [], [], [], {}

    def walk(i, M):
        n = j["nodes"][i]
        L = np.eye(4)
        x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        L[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1, 1, 1]))
        L[:3, 3] = n.get("translation", [0, 0, 0])
        M = M @ L
        if "mesh" in n:
            me = j["meshes"][n["mesh"]]
            p = me["primitives"][0]
            I = acc(j, blob, p["indices"]).ravel()
            q = acc(j, blob, p["attributes"]["POSITION"]).astype(float)
            P.append(zup((q @ M[:3, :3].T + M[:3, 3])[I]).reshape(-1, 3, 3))
            C.append(acc(j, blob, p["attributes"]["COLOR_0"])[I][:, :3].reshape(-1, 3, 3)[:, 0].astype(float))
            N.extend([n["name"].split(".")[0]] * len(P[-1]))
            for k, t in zip(me.get("extras", {}).get("targetNames", []), p.get("targets", [])):
                S[k] = zup(((q + acc(j, blob, t["POSITION"])) @ M[:3, :3].T + M[:3, 3])[I]).reshape(-1, 3, 3)
        for c in n.get("children", []):
            walk(c, M)
    for r in j["scenes"][0]["nodes"]:
        walk(r, np.eye(4))
    return np.concatenate(P), np.concatenate(C), np.array(N), S


def mesh(P, C, node, gloss=0.03):
    n = len(P)
    return dict(idx=np.zeros((n, 3), int), P=P, N=wk.flat(P), C=np.concatenate([np.clip(C, 0, 1), np.full((n, 3, 1), gloss)], 2), node=list(node), glow=[""] * n)


# ---------------------------------------------------------------- the paint of the ground
def painter(P, own, scale=1.0, rim=None):
    """fn(corner, normal, earth) -> colour, earth 0 to 1: today's ground has faces between the two along the path, and they stay between. The grass drifts warm and cool and darkens a little where it meets bare earth; the earth is
    pale where it is walked and keeps its colour right up to its edge, so the path reads as wide as it is."""
    dirt = np.clip((own[:, 0] / np.maximum(own[:, 1], 1e-6) - 0.55) / 1.15, 0, 1)
    dirt = np.where(dirt < 0.12, 0.0, np.where(dirt > 0.88, 1.0, dirt))
    N = wk.flat(P)
    kd = {}
    for k in (True, False):
        c = P[(dirt == float(k)) & (N[:, 2] > 0.4)].mean(1)
        t = KDTree(max(1, len(c)))
        for i, q in enumerate(c):
            t.insert(V(q), i)
        t.balance()
        kd[k] = t if len(c) else None
    G, Gl, Gd, Gy, Gc = (lin(q) for q in ("#649b2b", "#93c038", "#4a852b", "#b0c243", "#418a40"))
    D, Dl, Dd = (lin(q) for q in ("#bd8155", "#d9a872", "#a06a45"))
    n2 = lambda p, f, s: noise.noise(V((p[0] * f + s, p[1] * f - s, 0.3 + s)))                    # noqa: E731

    def fn(p, n, earth):
        if 0 < earth < 1:
            return one(p, n, False) * (1 - earth) + one(p, n, True) * earth
        return one(p, n, earth == 1)

    def one(p, n, earth):
        if n[2] < 0.25 and not earth:                            # the lip, going under
            t = sm((p[2] + 0.55) / 0.6)
            return Gd * (0.62 + 0.38 * t) * (1 - t) + Gl * t
        d = min(9.0, kd[not earth].find(V(p))[2]) if kd[not earth] else 9.0
        if earth:
            t = sm(d / 0.40)
            col = Dd * (1 - t) + D * t
            q = sm(0.5 + 1.1 * n2(p, 0.9, 4)) * t
            return col * (1 - 0.55 * q) + Dl * 0.55 * q
        a, w = n2(p, 0.28 / scale, 1), n2(p, 0.85 / scale, 7)
        col = G
        for t, c in ((0.55 * sm(0.5 + 1.3 * a), Gl), (0.55 * sm(-0.1 - 1.5 * a), Gc), (0.38 * sm(1.6 * w - 0.25), Gy), (0.40 * sm(1 - d / 0.35), Gd)):
            col = col * (1 - t) + c * t
        if rim:
            t = 0.5 * sm((math.hypot(p[0], p[1]) - rim) / 0.55)
            col = col * (1 - t) + Gl * t
        return col
    return fn, dirt


def rock_colour(p, n, c, own, stone):
    S, Sl, Sd, C_, Cl, Cd, E = (lin(q) for q in ("rk", "rk_l", "rk_d", "clay", "clay_l", "clay_d", "soil"))
    n2 = lambda p, f, s: noise.noise(V((p[0] * f + s, p[1] * f - s, 0.3 + s)))                    # noqa: E731
    t = sm((p[2] + 2.6) / 2.1)
    if stone or own[2] > own[0] * 0.80:
        u = 0.5 + 0.5 * n[2]
        return (Sd * (1 - u) + Sl * u) * (0.74 + 0.26 * t)
    band = 0.5 + 0.5 * math.sin(p[2] * 9.0 + 1.6 * n2(p, 0.55, 2))
    col = Cd * (1 - band) + C_ * band
    g = 0.6 * sm(0.45 + 1.5 * n2(c, 0.75, 9))
    col = col * (1 - g) + (Sd * 0.4 + S * 0.6) * g
    if n[2] > 0.15:
        col = col * 0.5 + Cl * 0.5
    return (col * t + (E * 0.6 + Cd * 0.4) * (1 - t)) * (0.86 + 0.28 * t)


GAIN = 1.12


def island():
    P, own, part, _ = read("island__lp")
    N = wk.flat(P)
    top = np.array([p in ("turf", "fringe") for p in part])
    fn, dirt = painter(P[top], own[top], rim=4.35)
    C = np.zeros((len(P), 3, 3))
    r = random.Random(3)
    at = np.cumsum(top) - 1
    for i in range(len(P)):
        k = GAIN * (1 + (0.10 if top[i] else 0.07) * r.uniform(-1, 1))
        for c in range(3):
            C[i, c] = (fn(P[i, c], N[i], dirt[at[i]]) if top[i] else rock_colour(P[i, c], N[i], P[i].mean(0), own[i], "stone" in part[i])) * k
    m = mesh(P, C, part)
    return m, P, part


def hung(P):
    """What is new on the island's side: stones let into it, and roots. Each its own clump, so that the land can carry it out."""
    b = k2.Build("island_new", 61)
    r = random.Random(12)
    tree = BVHTree.FromPolygons([V(p) for p in P.reshape(-1, 3)], np.arange(len(P) * 3).reshape(-1, 3).tolist())
    clump, kind = {}, {}

    def wall(a, z):
        d = V((math.cos(a), math.sin(a), 0))
        hit = tree.ray_cast(d * 9 + V((0, 0, z)), -d)
        return (hit[0] if hit[0] else d * 3.5 + V((0, 0, z))), d

    def put(k, node, fn):
        was = b.parts
        b.at(bone=node)
        fn()
        b.__exit__()
        for q in range(was, b.parts):
            clump[q] = k
    n = 0
    for k in range(24):
        a = k / 24 * TAU + r.uniform(-0.09, 0.09)
        z = r.choice((-0.62, -0.95, -1.30, -1.60))
        p, d = wall(a, z)
        q = r.uniform(0.17, 0.34) * (1.15 if z > -1.1 else 0.9)
        pa = ("clay", "clay_l", "clay_d") if k % 3 == 0 else ("rk", "rk_l", "rk_d")
        put(n, NEW[0], lambda: b.stone(p - d * q * 0.35, (q * 1.12, q, q * 0.82), *pa, n=14))
        n += 1
    for k in range(7):                                           # the keel: points of rock under the middle
        a, e = k * 2.4, 0.42 * math.sqrt(k) * 1.6
        q, L = 0.62 - 0.035 * k, 0.95 - 0.09 * k
        put(n, NEW[0], lambda: b.lathe([(q, 0.10), (q * 0.86, -0.18), (q * 0.45, -L * 0.62), (0.0, -L)], 7, ["clay_d", "clay_d" if k % 2 else "rk_d", "rk_d"], Matrix.Translation((math.cos(a) * e, math.sin(a) * e, -1.72 - 0.05 * (k % 3))) @ T(rx=r.uniform(-8, 8), rz=k * 40), wob=0.12))
        n += 1
    for k in range(13):
        a = k / 13 * TAU + 0.3 + r.uniform(-0.1, 0.1)
        p, d = wall(a, -0.50)
        put(n, NEW[1], lambda: na.root_hang(b, p + d * 0.03, r.uniform(0.55, 1.10), r.uniform(0.030, 0.050), k + 20, d * 0.10))
        n += 1
    m = wk.bake(b, ao=0.38, reach=0.30, edge=0.40, rise=0.05)
    face = {}                                                    # which clump a triangle is of, by its corners
    for f, q in zip(b.f, b.part):
        for i in f:
            face[i] = clump[q]
    return m, np.array([face[i] for i in m["idx"][:, 0]])


def write_shapes(name, m, S):
    """A single mesh with its shapes, what does not move left out of each (sparse), as today's file has it."""
    wk.sound(m, name)
    o = gw.Out()
    o.j["asset"]["generator"] = "world_ground_v4.py"
    o.j["materials"] = [wk.FACET]
    rows = np.concatenate([m["P"].reshape(-1, 3), np.repeat(m["N"], 3, 0), m["C"].reshape(-1, 4)[:, :3]] + [(S[k] - m["P"]).reshape(-1, 3) for k in KEYS] + [np.repeat(wk.flat(S[k]) - m["N"], 3, 0) for k in KEYS], 1)
    rows = np.unique(np.round(rows, 5), axis=0, return_index=True, return_inverse=True)
    first, back = rows[1], rows[2].ravel()
    F = np.float32
    up = lambda x: gw.up(x.reshape(-1, 3))[first].astype(F)                                      # noqa: E731
    a = dict(POSITION=o.acc(up(m["P"]), False, 34962, True), NORMAL=wk.small_normal(o, up(np.repeat(m["N"], 3, 0))), COLOR_0=wk.small_colour(o, m["C"].reshape(-1, 4)[first][:, :3]))

    def sparse(d, bounds):
        k = np.where(np.abs(d).max(1) > 1e-6)[0]
        e = dict(componentType=5126, count=len(d), type="VEC3", sparse=dict(count=len(k), indices=dict(bufferView=o.view(k.astype(np.uint16).tobytes()), componentType=5123), values=dict(bufferView=o.view(d[k].tobytes()))))
        if bounds:
            e["min"], e["max"] = d.min(0).tolist(), d.max(0).tolist()
        o.j["accessors"].append(e)
        return len(o.j["accessors"]) - 1
    assert len(first) < 65535
    targets = [dict(POSITION=sparse(up(S[k]) - up(m["P"]), True), NORMAL=sparse(up(np.repeat(wk.flat(S[k]), 3, 0)) - up(np.repeat(m["N"], 3, 0)), False)) for k in KEYS]
    o.j["meshes"] = [dict(name="land_grow", primitives=[dict(attributes=a, indices=o.acc(back.astype(np.uint16), False, 34963), material=0, targets=targets)], weights=[0.0] * 4, extras=dict(targetNames=list(KEYS)))]
    o.j["nodes"], o.j["scenes"] = [dict(name="land_grow", mesh=0)], [dict(name="Scene", nodes=[0])]
    path = os.path.join(wk.KIT, name + ".glb")
    o.save(path + ".new")
    os.replace(path + ".new", path)
    lo, hi = m["P"].reshape(-1, 3).min(0), m["P"].reshape(-1, 3).max(0)
    return dict(name=name, tris=len(m["P"]), kb=round(os.path.getsize(path) / 1024), bounds=[round(float(x), 3) for x in (*lo, *hi)])


def land(isle, new, clump):
    """The grown land: where its first shape is the island, the island's own colours; past that, the same paint in wider drifts. What hangs on
    the island's side above the sheet comes with it, each clump going out with the edge it hangs from."""
    P, own, _, S = read("land__grow")
    N, Q = wk.flat(P), S["s1"]
    fn, dirt = painter(P, own, scale=2.2)
    kd = KDTree(len(isle["P"]))
    for i, c in enumerate(isle["P"].mean(1)):
        kd.insert(V(c), i)
    kd.balance()
    C, r, same = np.zeros((len(P), 3, 3)), random.Random(5), 0
    for i in range(len(P)):
        _, j, d = kd.find(V(Q[i].mean(0)))
        if d < 2e-3:
            for c in range(3):
                k = int(np.linalg.norm(isle["P"][j] - Q[i, c], axis=1).argmin())
                C[i, c] = isle["C"][j, k, :3]
            same += 1
            continue
        k = GAIN * (1 + 0.10 * r.uniform(-1, 1))
        green = own[i, 1] > own[i, 0]
        for c in range(3):
            C[i, c] = (fn(P[i, c], N[i], dirt[i]) if (green or N[i, 2] > 0.5) else rock_colour(P[i, c], N[i], P[i].mean(0), own[i], False)) * k
    assert same == 3184, same                                      # turf, lip, crag and boulders, every face
    m = mesh(P, C, [""] * len(P))
    # the clumps that show over the sheet, which lies a metre under the turf
    show = [k for k in np.unique(clump) if new["P"][clump == k][..., 2].max() > -0.95]
    keep = np.isin(clump, show)
    add = wk.only(new, keep)
    ck = clump[keep]
    pts = Q.reshape(-1, 3)
    # only the moving edge may carry them
    rim = np.where(np.linalg.norm((P - Q).reshape(-1, 3), axis=1) > 0.5)[0]
    kd = KDTree(len(rim))
    for i in rim:
        kd.insert(V(pts[i]), int(i))
    kd.balance()
    base, shapes, far = add["P"].copy(), {k: add["P"].copy() for k in KEYS}, 0.0
    for k in show:
        q = ck == k
        c = V(add["P"][q].reshape(-1, 3)[add["P"][q].reshape(-1, 3)[:, 2].argmax()])
        _, i, d = kd.find(c)
        far = max(far, d)
        base[q] += P.reshape(-1, 3)[i] - pts[i]
        for s in KEYS[1:]:
            shapes[s][q] += S[s].reshape(-1, 3)[i] - pts[i]
    print("clumps the land carries", len(show), "triangles", int(keep.sum()), "farthest from its edge", round(far, 3))
    add["P"], add["N"], add["node"] = base, wk.flat(base), [""] * len(base)
    m = wk.join(m, add)
    return m, {k: np.concatenate([S[k], shapes[k]]) for k in KEYS}


def map_sheet():
    P, own, part, _ = read("map_sheet__wide")
    A, Al, Ad, Ink = (lin(q) for q in ("#e3c591", "#f0dab0", "#c69d68", "#5f4433"))
    n2 = lambda p, f, s: noise.noise(V((p[0] * f + s, p[1] * f - s, 0.3 + s)))                    # noqa: E731
    C, r = np.zeros((len(P), 3, 3)), random.Random(3)
    for i in range(len(P)):
        c, k = P[i].mean(0), 1 + 0.025 * r.uniform(-1, 1)
        ink = own[i].mean() < 0.44
        cell = 0.955 + 0.075 * (math.sin(math.floor(c[0]) * 12.9898 + math.floor(c[1]) * 78.233) * 0.5 + 0.5)
        for q in range(3):
            p = P[i, q]
            if ink:
                t = 0.35 * sm(0.5 + 1.4 * n2(p, 0.35, 11))
                C[i, q] = (Ink * (1 - t) + Ad * t) * k
                continue
            t = sm(0.5 + 1.4 * n2(p, 0.12, 5))
            col = A * (1 - t) + Al * t
            t = 0.55 * sm((max(abs(p[0]) / 29.8, abs(p[1]) / 25.3) - 0.80) / 0.20)
            col = col * (1 - t) + Ad * t
            for e in (abs(p[0] - 9.9), abs(p[0] + 9.9), abs(p[1] - 8.4), abs(p[1] + 8.4)):        # where it was folded
                t = 0.22 * sm(1 - e / 0.55)
                col = col * (1 - t) + Ad * t
            C[i, q] = col * cell * k
    return mesh(P, C, ["sheet"] * len(P), 0.0)


def run(ids):
    wm.paints(wm.NATURE)
    done = []
    isle, P, part = island()
    new, clump = hung(P)
    whole = wk.join(isle, new)
    if "I1" in ids:
        nodes = {n: (None, (0, 0, 0)) for n in dict.fromkeys(whole["node"])}
        done.append(("island", "lp", wk.write("island__lp", whole, "island", nodes), {}))
        wk.stand("island", whole, (300, 40, 0))
    if "I2" in ids:
        m, S = land(isle, new, clump)
        r = write_shapes("land__grow", m, S)
        print("I2", r)
        wk.stand("land_grow", m, (360, 40, 0))
    if "I3" in ids:
        m = map_sheet()
        done.append(("map_sheet", "wide", wk.write("map_sheet__wide", m, "map_sheet", dict(sheet=(None, (0, 0, 0)))), {}))
        wk.stand("map_sheet", m, (440, 40, 0))
    for d in done:
        print(d[0], d[2])
        d[3]["source"] = "blender/world_ground_v4.py"
    wk.listed(done)


if RUN == "ground":
    run(os.environ.get("GG_IDS", "").split() or ["I1", "I2", "I3"])
    if os.environ.get("GG_SAVE"):
        print(wk.save_file())
