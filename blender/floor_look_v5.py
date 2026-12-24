"""Stills of the new floor in the open scene, with the camp standing on it, from the page's own views.

    node live.mjs run floor_look_v5.py V5_LOOK="hero dock table"        (V5_OUT=folder, V5_NOW=1 for the ground before this one, V5_WET=1 with the puddles)

The pieces come from the kit's files, where floor_place_v5.py has set them (out/v5/kit/); the figures are left out. The land's stills use table.json's camera and
the land's scale at that u. Everything the pictures change in the scene is put back after them.
"""
import importlib
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
LOOK, FOLDER, NOW = os.environ.get("V5_LOOK", ""), os.environ.get("V5_OUT", ""), os.environ.get("V5_NOW", "")
ONLY, WET = os.environ.get("V5_BARE", ""), os.environ.get("V5_WET", "")
os.environ["V5_LOOK"] = os.environ["V5_NOW"] = os.environ["V5_BARE"] = os.environ["V5_WET"] = os.environ["V5_OUT"] = ""
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402
import review as rv  # noqa: E402

V = Vector
AT = V((520, 0, 0))
KIT = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "backup-before", "story-v1", "public", "models", "kit"))
GATE = FOLDER or os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "F", "gate1"))
SCALE = 2.6 / 7.2                                                 # the kit's size in the page's world (Stage.tsx KIT_SCALE)
J = lambda n: json.load(open(os.path.join(KIT, n), encoding="utf8"))                              # noqa: E731
C = lambda n: json.load(open(os.path.join(HERE, "out", "v5", "kit", n), encoding="utf8"))       # noqa: E731
D = math.radians


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------- the kit's pieces
def material(d):
    name = "v5_" + d["name"]
    if d["name"] == "facet":
        return bpy.data.materials["v4_world"]
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = d.get("pbrMetallicRoughness", {}).get("baseColorFactor", (0.8, 0.8, 0.8, 1))
        e = d.get("emissiveFactor")
        if e:
            p.inputs["Emission Color"].default_value = (*e, 1)
            p.inputs["Emission Strength"].default_value = d.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0)
    return m


def piece(name):
    """A kit file as one mesh."""
    me = bpy.data.meshes.get("v5_kit_" + name)
    if me is not None:
        return me
    new = os.path.join(HERE, "out", "v5", "kit", name)
    j, b = gw.read(new if name == "puddle__a.glb" and os.path.exists(new) else os.path.join(KIT, name))
    P, C, M, mats = [], [], [], []

    def walk(i, W):
        n = j["nodes"][i]
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        L = Matrix.LocRotScale(V(n.get("translation", (0, 0, 0))), __import__("mathutils").Quaternion((w, x, y, z)), V(n.get("scale", (1, 1, 1))))
        W = W @ L
        if "mesh" in n:
            for p in j["meshes"][n["mesh"]]["primitives"]:
                k = ex.values(j, b, p["indices"]).ravel()
                q = ex.values(j, b, p["attributes"]["POSITION"]).astype(float)
                a = np.array(W)
                q = (q @ a[:3, :3].T + a[:3, 3])[k]
                P.append(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1))
                if "COLOR_0" in p["attributes"]:
                    c = ex.values(j, b, p["attributes"]["COLOR_0"])
                    c = c[:, :3] / (np.iinfo(c.dtype).max if c.dtype.kind in "ui" else 1)
                    C.append(c[k])
                else:
                    C.append(np.ones((len(k), 3)))
                d = j["materials"][p["material"]]
                if d["name"] not in mats:
                    mats.append(d["name"]), done.materials.append(material(d))
                M.append(np.full(len(k) // 3, mats.index(d["name"])))
        for c in n.get("children", []):
            walk(c, W)
    done = bpy.data.meshes.new("v5_kit_" + name)
    for i in j["scenes"][0]["nodes"]:
        walk(i, Matrix.Identity(4))
    P, C, M = np.concatenate(P), np.concatenate(C), np.concatenate(M)
    done.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist())
    done.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    done.polygons.foreach_set("material_index", M.astype(np.int32))
    done.update()
    return done


def put(col, slot, variant, at, yaw, scale, slots):
    s = slots[slot]
    o = bpy.data.objects.new("v5_p_" + slot, piece(s["variants"][variant or s["default"]]["glb"]))
    o.location, o.rotation_euler, o.scale = AT + V(at), (0, 0, D(yaw)), (scale,) * 3
    col.objects.link(o)
    return o


def empty(name):
    c = coll(name)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return c


def camp(table=False):
    """The camp's pieces as floor_place_v5.py has set them down; for the table, less what the land clears."""
    col = empty("v5_floor_props")
    slots, lay = J("manifest.json")["slots"], J("layout.json") if NOW else C("layout.json")
    gone = [(c["slot"], *c["at"][:2]) for c in (J if NOW else C)("table.json")["table"]["land"]["cleared"]] if table else []
    for i in lay["instances"]:
        s, p = i["slot"], i["pos"]
        if s not in ("island", "d20") and (s, p[0], p[1]) not in gone:
            put(col, s, i.get("variant"), p, i["yaw"], i["scale"], slots)
    if WET:
        for x, y, z, yaw, size in lay["life"]["puddles"]:
            put(col, "puddle", None, (x, y, z), yaw, size, slots)


def outside(s):
    """The land's own pieces, at the land's scale s."""
    col, slots = empty("v5_floor_trees"), J("manifest.json")["slots"]
    for p in C("table.json")["table"]["land"]["pieces"]:
        k = min(1, max(0, (s - p["pop"][0]) / (p["pop"][1] - p["pop"][0])))
        k = k * k * (3 - 2 * k) * p["scale"]
        if k > 0:
            put(col, p["slot"], p["variant"], p["at"], p["yaw"], k, slots)


def grown(s):
    """The land as far as its scale s: a copy of the mesh with each tile where it is by then."""
    name = "v5_floor_land_at"
    old = bpy.data.objects.get(name)
    if old:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        bpy.data.meshes.remove(me)
    src = bpy.data.objects["v5_floor_land"].data
    me = src.copy()
    n = len(me.vertices)
    P, R = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", P), me.attributes["rise"].data.foreach_get("vector", R)
    P, R = P.reshape(-1, 3), R.reshape(-1, 3)
    t = np.clip((s - R[:, 0]) / (R[:, 1] - R[:, 0]), 0, 1)
    P[:, 2] -= R[:, 2] * (1 - t * t * (3 - 2 * t))
    me.vertices.foreach_set("co", P.ravel())
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = AT
    coll("v5_floor_land").objects.link(o)
    return o


def sheet():
    o = bpy.data.objects.get("v5_floor_sheet")
    if o is None:
        o = bpy.data.objects.new("v5_floor_sheet", piece("map_sheet__wide.glb"))
        coll("v5_floor_sheet").objects.link(o)
    o.location = AT + V((0, 10, -1))
    return o


# ---------------------------------------------------------------- the page's cameras, in the island's metres
def pose(cam, look, d, el, az, fov=32.0):
    """camera.ts's pose: degrees up, and round to the island's left."""
    e, a = D(el), D(az)
    way = V((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = AT + V(look) + way * d
    cam.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    cam.data.angle_y = D(fov)
    cam.data.shift_x = cam.data.shift_y = 0


class Lens:
    def __init__(self, look, d, el, az, aspect, fov=32.0):
        e, a = D(el), D(az)
        self.back = np.array((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        self.right = np.cross((0, 0, 1), self.back)
        self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.back, self.right)
        self.eye, self.t, self.aspect = np.array(look) + self.back * d, math.tan(D(fov) / 2), aspect

    def __call__(self, P):
        q = np.asarray(P, float) - self.eye
        z = -(q @ self.back)
        return np.stack([(q @ self.right / (z * self.t * self.aspect) + 1) / 2, (1 - q @ self.up / (z * self.t)) / 2], -1)


def hero(w, h):
    """hero.ts heroFraming for a landscape window (its rim is an ellipse of 2.6 by 1.8 in the page's world), seen from Stage.tsx's KIT_VIEW."""
    margin = min(36, max(18, 0.026 * w))
    frac = min(0.58, 1040 / w, (h * (1 - 0.54) - margin - 8) / (0.43 * w))
    cx, cy = min(0.5, 0.46 + 0.58 - frac), 0.54
    rim = np.array([(-math.cos(t) * 2.6 / SCALE, math.sin(t) * 1.8 / SCALE, 0) for t in np.arange(48) / 48 * math.tau])
    look, d = np.zeros(3), 30.0
    for _ in range(8):
        x = Lens(look, d, 33, 18, w / h)(rim)[:, 0]
        d *= (x.max() - x.min()) / frac
        L = Lens(look, d, 33, 18, w / h)
        c, H = L(np.zeros((1, 3)))[0], 2 * d * L.t
        look = look + L.right * (c[0] - cx) * H * w / h - L.up * (c[1] - cy) * H
    return look, d, 23, 3


def dock(w, h, glide=1.0):
    """camera.ts frameDock: two degrees up, the rim 0.92 of the window wide or 0.64 high, its foot at 1.02."""
    rim = np.array([(math.cos(t) * 5.1, math.sin(t) * 5.1, 0) for t in np.arange(48) / 48 * math.tau])
    look, d = np.zeros(3), 30.0
    for _ in range(12):
        q = Lens(look, d, 2, 0, w / h)(rim)
        d *= max((q[:, 0].max() - q[:, 0].min()) / 0.92, (q[:, 1].max() - q[:, 1].min()) / 0.64)
        L = Lens(look, d, 2, 0, w / h)
        q = L(rim)
        H = 2 * d * L.t
        look = look + L.right * ((q[:, 0].max() + q[:, 0].min()) / 2 - 0.5) * H * w / h
        look[2] -= (q[:, 1].max() - 1.02) * H / math.cos(D(2))
    return look, d, 2, 0


def closer(p, act, k, aspect):
    """camera.ts closer: eased k of the way into an act's own view."""
    at, tall, wide, to, up = act
    look, d, el, az = p
    e = el + up
    tall = max(tall, wide / aspect)
    L = Lens((0, 0, 0), 1, e, az, aspect)
    aim = np.array(at) + L.right * (0.5 - to[0]) * tall * aspect + L.up * (to[1] - 0.5) * tall
    return np.array(look) * (1 - k) + aim * k, math.exp(math.log(d) * (1 - k) + math.log(tall / (2 * L.t)) * k), el + (e - el) * k, az


HAUL = ((0.3, -2.9, 0.7), 3.2, 4.6, (0.5, 0.62), 3)
smoother = lambda t: t * t * t * (t * (6 * t - 15) + 10)                                          # noqa: E731


def table(u, w, h):
    """table.json's camera at u, tilted up as table.ts does till the frame's top ray lands within 18 m."""
    T = J("table.json")
    i = int(round((u - 8) * 100))
    c = T["camera"]
    look, d, el, az = [c["look"][k][i] for k in "xyz"], c["d"][i], c["el"][i], c["az"][i]
    need = el
    while need < el + 40 and not (need > 16.01 and (look[2] + d * math.sin(D(need))) / math.tan(D(need - 16)) - d * math.cos(D(need)) <= 18):
        need += 0.1
    t = min(1, max(0, (u - 9.4) / 0.6))
    return (look, d, el + (need - el) * t * t * (3 - 2 * t), az), T["scroll"]["land"]["s"][i]


# ---------------------------------------------------------------- the pictures
LAMPS = (("v5_fire", (0.3, -0.5, 0.55), "#ff9a4a", 1.1), ("v5_lantern", (1.04, 0.37, 1.95), "#ffb964", 0.85))        # by night, and the page's strengths for them


def lamps(on):
    """The night's own lights (chips.ts): the fill from the camera's side, the fire's and the lantern's lamps. A lamp of strength I in the page,
    whose metre is SCALE of ours, is one of 4 pi I / SCALE^2 watts here."""
    out = []
    for n in ("v5_moonfill", "v5_fire", "v5_lantern"):
        o = bpy.data.objects.get(n)
        if o:
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.lights.remove(d)
    if on:
        L = J("chips.json")
        d = bpy.data.lights.new("v5_moonfill", "SUN")
        d.color, d.energy, d.use_shadow = rv.lin(L["night"]["fill"]["color"]), L["looks"]["night"]["clear"]["back"], False
        o = bpy.data.objects.new("v5_moonfill", d)
        o.rotation_euler = (-V(L["night"]["fill"]["way"])).to_track_quat("Z", "Y").to_euler()
        out.append(o)
        for n, at, c, k in LAMPS:
            d = bpy.data.lights.new(n, "POINT")
            d.color, d.energy, d.shadow_soft_size, d.use_shadow = rv.lin(c), 4 * math.pi * k / SCALE ** 2, 0.1, False
            o = bpy.data.objects.new(n, d)
            o.location = AT + V(at)
            out.append(o)
        for o in out:
            coll("v5_floor_props").objects.link(o)
    return out


def shoot(name, size, view, objs, back=("#ffffff", "#ffffff"), fov=32.0, quality=88, samples=32, night=False):
    more = lamps(night)
    if night:
        back = ("#2b2b2e", "#2b2b2e")
    keep = [(o, o.hide_render) for o in bpy.data.objects]
    on = set(objs)
    try:
        for o, _ in keep:
            if o.type != "CAMERA" and not (o.type == "LIGHT" and o.name in ("rv_key", "rv_fill")):
                h = o not in on
                if o.hide_render != h:
                    o.hide_render = h
        with rv.studio(samples) as cam:
            for n, col, power in (("rv_key", "#ffd7a0", 1.9), ("rv_fill", "#ccdeff", 0.6)):
                bpy.data.objects[n].data.color, bpy.data.objects[n].data.energy = rv.lin(col), power
                bpy.data.objects[n].hide_render = False
            rv.sky(("#e6eeff", "#8a6f4e", 1.12))
            if night:
                x = J("chips.json")["looks"]["night"]["clear"]
                rv.sky((x["world"]["color"], x["world"]["ground"], x["world"]["strength"]))
                bpy.data.objects["rv_key"].data.color, bpy.data.objects["rv_key"].data.energy = rv.lin(x["key"]["color"]), x["key"]["strength"]
                for o in more:
                    o.hide_render = False
            pose(cam, *view, fov)
            w, h = size
            t = np.linspace(0, 1, h)[:, None, None]
            paper = rv.srgb(back[0]) * (1 - t) + rv.srgb(back[1]) * t
            rv.shoot(os.path.join(GATE, name + ".jpg"), size, paper=np.broadcast_to(paper, (h, w, 3)), quality=quality)
    finally:
        for o, h in keep:
            if o.hide_render != h:
                o.hide_render = h
    print(name, "look", np.round(view[0], 2).tolist(), "d %.2f el %.1f az %.1f" % tuple(view[1:]))


def hang(name, view, w, h):
    """How far the rock hangs below the sod in the hero's picture, over the island's breadth there; and how light its faces are."""
    from mathutils.bvhtree import BVHTree
    o = isle()[0]
    n = len(o.data.vertices)
    P = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3, 3).astype(float)
    if NOW:
        names = np.concatenate([[q["name"]] * (j["accessors"][j["meshes"][q["mesh"]]["primitives"][0]["indices"]]["count"] // 3) for j in [gw.read(os.path.join(KIT, "island__lp.glb"))[0]] for q in j["nodes"] if "mesh" in q])
        sod, rock = np.char.startswith(names, "turf") | np.char.startswith(names, "fringe_paint"), np.char.startswith(names, "crag") | np.char.startswith(names, "boulder")
    else:
        names = np.array(json.loads(o["parts"]))[np.array(o["part"])]
        sod, rock = names == "fringe_sod", np.char.startswith(names.astype(str), "crag")
    L = Lens(*view, w / h)
    px = lambda q: L(q) * (w, h)                                                                  # noqa: E731
    top = px(P[sod | np.char.startswith(names.astype(str), "turf")].reshape(-1, 3))
    broad = top[:, 0].max() - top[:, 0].min()
    s, k = px(P[sod].reshape(-1, 3)), px(P[rock].reshape(-1, 3))
    low = k[k[:, 1].argmax()]
    cols = [s[np.abs(s[:, 0] - x) < 0.02 * broad] for x in np.linspace(low[0] - 0.12 * broad, low[0] + 0.12 * broad, 13)]
    ends = [c[:, 1].max() for c in cols if len(c)]                # the sod's lower end, column by column over the keel
    print("HANG %s: island %.0f px wide; the rock ends %.0f px (%.3f of that) below the sod's lower edge, as it runs over the keel; %.0f px (%.3f) below the longest tongue there"
          % (name, broad, low[1] - np.median(ends), (low[1] - np.median(ends)) / broad, low[1] - max(ends), (low[1] - max(ends)) / broad))
    if NOW:
        return
    a = rv.load(os.path.join(GATE, name + ".jpg"))[::-1, :, :3]
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    Y = lin @ (0.2126, 0.7152, 0.0722)
    lum = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    tree = BVHTree.FromPolygons([V(p) for p in P.reshape(-1, 3)], np.arange(n).reshape(-1, 3).tolist())
    for part in ("crag_rock", "crag_wall"):
        got = []
        for q in P[names == part]:
            c = q.mean(0)
            d = L.eye - c
            nor = np.cross(q[1] - q[0], q[2] - q[0])
            size = np.linalg.norm(nor) / 2
            nor /= np.linalg.norm(nor)
            if nor @ d <= 0 or tree.ray_cast(V(c + nor * 2e-3), V(d).normalized())[0] is not None:
                continue
            x, y = px(c[None])[0]
            if 1 < x < w - 2 and 1 < y < h - 2:
                got.append((lum[int(y), int(x)], size, *c))
        got = np.array(sorted(got))
        print("  %s: %d faces seen; lightness least %.0f at (%.1f, %.1f, %.1f), tenth %.0f, middle %.0f, ninetieth %.0f; under 22: %d" % (part, len(got), got[0, 0], *got[0, 2:5], *np.percentile(got[:, 0], (10, 50, 90)), (got[:, 0] < 22).sum()))


def isle():
    if NOW:
        o = bpy.data.objects.get("v5_floor_now") or bpy.data.objects.new("v5_floor_now", piece("island__lp.glb"))
        if not o.users_collection:
            coll("v5_floor_now").objects.link(o)
        o.location = AT
        return [o]
    return [bpy.data.objects["v5_floor_island"]]


def props(clouds=True):
    c = coll("v5_floor_props").objects
    return [o for o in c if clouds or "cloud" not in o.name]


def run(names):
    W, H = 1280, 720
    if "table" not in names or len(names) > 1:
        camp()
    small = {n for n in names if n in ("hero", "hero_night", "dock", "rim", "under", "court", "top", "haul", "hero_big")}
    stuff = [] if ONLY else props()
    for n in names:
        if n in ("hero", "hero_night"):
            shoot(n, (W, 800), hero(W, 800), isle() + stuff, night=n == "hero_night")
            hang(n, hero(W, 800), W, 800)
        elif n == "hero_big":
            v = hero(W, 800)
            shoot(n, (W, 800), (np.array((0.0, 0, -0.55)), v[1] * 0.52, 23, 3), isle() + stuff)
        elif n in ("dock", "haul"):                               # u 1.6 is on its way out of the haul's own view: 0.42 of it is left
            v = dock(W, 607)
            shoot(n, (W, 607), closer(v, HAUL, 1 - smoother((1.6 - 1.35) / 0.6) if n == "dock" else 1.0, W / 607), isle() + stuff + [sheet()])
        elif n == "rim":
            shoot(n, (W, H), ((1.7, -4.3, -0.55), 6.6, 20, 12), isle() + stuff, fov=28)
        elif n == "under":
            shoot(n, (W, H), ((-0.7, -3.4, -1.45), 9.6, 4, 9), isle() + stuff, fov=28)
        elif n == "court":
            shoot(n, (W, H), ((0.35, -0.75, 0.1), 7.4, 38, 6), isle() + stuff, fov=30)
        elif n == "top":
            shoot(n, (1100, 1100), ((0, 0, 0), 21, 89, 0), isle() + stuff, fov=32)
    del small
    for n in names:
        if n.startswith("table") or n.startswith("grow"):
            u = {"table": 10.6, "grow_1": 8.9, "grow_2": 9.15, "grow_3": 9.45, "table_13": 13.0}[n]
            v, s = table(u, W, 607)
            camp(u > 9.7)
            outside(s)
            o = grown(s)
            extra = [] if ONLY else props(False) + list(coll("v5_floor_trees").objects)
            shoot(n, (W, 607), v, isle() + extra + [o, sheet()])
            print("  s", round(s, 2))


def refs():
    """The hero and the table beside the pictures they are held against."""
    here = os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "refs")
    h, gap = 420, 12
    rows = []
    for mine, ref, (x0, x1, y0, y1) in (("hero.jpg", "ref3_floating_island_closest.png", (0.20, 0.72, 0.10, 0.92)), ("table.jpg", "ref2_tiled_grass.png", (0.08, 0.98, 0.0, 1.0))):
        row = []
        for p, cut in ((os.path.join(GATE, mine), (x0, x1, y0, y1)), (os.path.join(here, ref), (0, 1, 0, 1))):
            a = rv.load(os.path.normpath(p))[..., :3]
            H, W = a.shape[:2]
            a = a[int(cut[2] * H):int(cut[3] * H), int(cut[0] * W):int(cut[1] * W)]
            row.append(rv.shrink(a, int(a.shape[1] * h / a.shape[0]), h))
        rows.append(row)
    W = max(sum(a.shape[1] for a in row) + gap for row in rows)
    out = np.ones((2 * h + gap, W, 3), np.float32)
    for i, row in enumerate(rows):
        x = 0
        for a in row:
            y = (1 - i) * (h + gap)
            out[y:y + h, x:x + a.shape[1]] = a
            x += a.shape[1] + gap
    rv.save(out, os.path.join(GATE, "refs.jpg"), 88)


if LOOK:
    run([n for n in LOOK.split() if n != "refs"])
    if "refs" in LOOK.split():
        refs()
