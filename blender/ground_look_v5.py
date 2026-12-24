"""Stills of the painted ground in the open scene, bare of plants, with the camp, the goblin and the fighter standing on it.

    node live.mjs run ground_look_v5.py V5_LOOK="hero dock table close_feet hero_night"        (V5_OUT=folder)

The cameras, the lights and the kit's pieces are floor_look_v5.py's; the ground is what floor_v5.py stands in the scene with V5_TO=ground.
Everything the pictures change in the scene is put back after them, and the figures are taken away again.
"""
import importlib
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
LOOK, FOLDER = os.environ.get("V5_LOOK", ""), os.environ.get("V5_OUT", "")
for k in ("V5_LOOK", "V5_OUT", "V5_NOW", "V5_BARE", "V5_WET"):
    os.environ[k] = ""
import floor_look_v5 as fl  # noqa: E402

importlib.reload(fl)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402
import review as rv  # noqa: E402

V = Vector
DOCS = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky"))
fl.GATE = GATE = FOLDER or os.path.join(DOCS, "G", "surfaces", "gate1")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
PLANTS = ("grass", "flowers", "bush")                             # what is handed in apart, and what would hide the floor
TAG = "v5_tmp_G1_"


# ---------------------------------------------------------------- a figure, in one pose of one of its clips
def turn(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def values(j, b, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    t, k = ex.NP[a["componentType"]], ex.K[a["type"]]
    n = np.dtype(t).itemsize * k
    raw = np.frombuffer(b, np.uint8, v["byteLength"], v.get("byteOffset", 0))[a.get("byteOffset", 0):]
    out = np.ascontiguousarray(np.lib.stride_tricks.as_strided(raw, (a["count"], n), (v.get("byteStride") or n, 1))).view(t).reshape(a["count"], k)
    return out.astype(float) / (np.iinfo(t).max if a.get("normalized") else 1)


def picture(j, b, k, name, colour):
    t = j["textures"][k]
    im = j["images"][t.get("source", 0)]
    v = j["bufferViews"][im["bufferView"]]
    f = os.path.join(bpy.app.tempdir, name + ".jpg")
    open(f, "wb").write(b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    i = bpy.data.images.load(f)
    i.name = name
    i.pack()
    i.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    return i


def paint(j, b, i, who):
    d = j["materials"][i]
    m = bpy.data.materials.new(f"{TAG}{who}_{i}")
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    p = d.get("pbrMetallicRoughness", {})
    bs.inputs["Base Color"].default_value = p.get("baseColorFactor", (1, 1, 1, 1))
    bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = p.get("roughnessFactor", 1), p.get("metallicFactor", 1) if "metallicRoughnessTexture" in p else 0
    if "baseColorTexture" in p:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = picture(j, b, p["baseColorTexture"]["index"], f"{TAG}{who}_{i}_c", True)
        nt.links.new(t.outputs[0], bs.inputs["Base Color"])
    if "metallicRoughnessTexture" in p:
        t, s = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeSeparateColor")
        t.image = picture(j, b, p["metallicRoughnessTexture"]["index"], f"{TAG}{who}_{i}_m", False)
        nt.links.new(t.outputs[0], s.inputs[0]), nt.links.new(s.outputs[1], bs.inputs["Roughness"]), nt.links.new(s.outputs[2], bs.inputs["Metallic"])
    if "normalTexture" in d:
        t, n = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        t.image = picture(j, b, d["normalTexture"]["index"], f"{TAG}{who}_{i}_n", False)
        nt.links.new(t.outputs[0], n.inputs["Color"]), nt.links.new(n.outputs[0], bs.inputs["Normal"])
    return m


def figure(who, clip, at, yaw, when=0.0):
    """A kit figure as the page shows it: its own skeleton turned by its own clip, stood at a place (the island's metres), turned by yaw."""
    j, b = gw.read(os.path.join(KIT, who + ".glb"))
    nodes = j["nodes"]
    T = {i: [np.array(n.get("translation", (0, 0, 0)), float), np.array(n.get("rotation", (0, 0, 0, 1)), float), np.array(n.get("scale", (1, 1, 1)), float)] for i, n in enumerate(nodes)}
    act = next((a for a in j["animations"] if a["name"] == clip), None)
    if act is None:
        raise RuntimeError((who, "has no", clip, [a["name"] for a in j["animations"]]))
    for c in act["channels"]:
        s = act["samplers"][c["sampler"]]
        t, o = values(j, b, s["input"]).ravel(), values(j, b, s["output"])
        k = int(np.clip(np.searchsorted(t, when), 0, len(t) - 1))
        T[c["target"]["node"]][("translation", "rotation", "scale").index(c["target"]["path"])] = o[k]
    up, world = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}, {}

    def W(i):
        if i not in world:
            L = np.eye(4)
            L[:3, :3], L[:3, 3] = turn(T[i][1]) * T[i][2], T[i][0]
            world[i] = W(up[i]) @ L if i in up else L
        return world[i]
    sk = j["skins"][0]
    J = np.stack([W(i) for i in sk["joints"]]) @ values(j, b, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    out, mats = [], {}
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        for p in j["meshes"][n["mesh"]]["primitives"]:
            a = p["attributes"]
            co, tri = values(j, b, a["POSITION"]), values(j, b, p["indices"]).reshape(-1, 3).astype(int)
            co = np.c_[co, np.ones(len(co))]
            if "JOINTS_0" in a:
                w = values(j, b, a["WEIGHTS_0"])
                q = np.einsum("vi,vijk,vk->vj", w / w.sum(1, keepdims=True), J[values(j, b, a["JOINTS_0"]).astype(int)], co)[:, :3]
            else:
                q = (co @ W(i).T)[:, :3]
            me = bpy.data.meshes.new(TAG + who)
            me.from_pydata(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1).tolist(), [], tri.tolist())
            if "TEXCOORD_0" in a:
                uv = values(j, b, a["TEXCOORD_0"])[tri.ravel()]
                me.uv_layers.new(name="uv").data.foreach_set("uv", np.stack([uv[:, 0], 1 - uv[:, 1]], 1).ravel())
            me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
            k = p["material"]
            mats[k] = mats.get(k) or paint(j, b, k, who)
            me.materials.append(mats[k])
            o = bpy.data.objects.new(TAG + who, me)
            o.location, o.rotation_euler = fl.AT + V(at), (0, 0, math.radians(yaw))
            fl.coll("v5_ground_figures").objects.link(o)
            out.append(o)
    return out


def away():
    for o in [o for o in bpy.data.objects if o.name.startswith(TAG)]:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    for kind in (bpy.data.materials, bpy.data.images):
        for x in [x for x in kind if x.name.startswith(TAG)]:
            kind.remove(x)


# ---------------------------------------------------------------- the pictures
def floor_z(x, y):
    o = bpy.data.objects["v5_ground_island"]
    return o.ray_cast(V((x, y, 3)), V((0, 0, -1)))[1].z


def grown(s):
    """floor_look_v5's grown(), for this ground: each tile where it is at the land's scale s."""
    me = bpy.data.objects["v5_ground_land"].data.copy()
    me.name = TAG + "land"
    n = len(me.vertices)
    P, R = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", P), me.attributes["rise"].data.foreach_get("vector", R)
    P, R = P.reshape(-1, 3), R.reshape(-1, 3)
    t = np.clip((s - R[:, 0]) / (R[:, 1] - R[:, 0]), 0, 1)
    P[:, 2] -= R[:, 2] * (1 - t * t * (3 - 2 * t))
    me.vertices.foreach_set("co", P.ravel())
    me.update()
    o = bpy.data.objects.new(TAG + "land", me)
    o.location = fl.AT
    fl.coll("v5_ground_figures").objects.link(o)
    return o


def bare(objs):
    return [o for o in objs if o.name.split(".")[0][5:] not in PLANTS]


def run(names):
    W, H = 1280, 720
    away()
    try:
        isle = [bpy.data.objects["v5_ground_island"]]
        sq = fl.J("table.json")["table"]["squares"]
        gob = figure("goblin__lp", "idle_alive", (-0.9, -1.75, floor_z(-0.9, -1.75)), 8)
        x, y = sq["fighter"]["at"][:2]
        fig = figure("party__fighter", next(c for c in ("idle_alive", "idle", "idle_ready") if c in CLIPS), (x, y, floor_z(x, y)), -14)
        men = gob + fig
        fl.camp()
        bpy.context.view_layer.update()
        stuff = bare(fl.props())
        for n in names:
            if n in ("hero", "hero_night"):
                fl.shoot(n, (W, 800), fl.hero(W, 800), isle + stuff + men, night=n == "hero_night", samples=48)
            elif n == "dock":
                v = fl.dock(W, 607)
                fl.shoot(n, (W, 607), fl.closer(v, fl.HAUL, 1 - fl.smoother((1.6 - 1.35) / 0.6), W / 607), isle + stuff + men + [fl.sheet()], samples=48)
            elif n == "close_feet":
                fl.shoot(n, (W, H), ((0.1, -1.75, 0.35), 5.2, 24, 4), isle + stuff + men, fov=26, samples=48)
            elif n in ("tile_grass_300", "tile_stone_300"):       # one tile each, bare, from half above
                x, y = (-2.75, -2.75) if "grass" in n else (0.40, -2.70)
                fl.shoot(n, (1000, 760), ((x, y, floor_z(x, y)), 5.0, 52, 6), isle, fov=11.5 if "grass" in n else 10.5, samples=48)
            elif n == "sides":
                fl.shoot(n, (W, H), ((0.1, -4.3, -0.9), 9.0, 14, 9), isle + stuff + men, fov=28)
        if "table" in names:
            v, s = fl.table(10.6, W, 607)
            fl.camp(True)
            fl.outside(s)
            land = grown(s)
            bpy.context.view_layer.update()
            fl.shoot("table", (W, 607), v, isle + bare(fl.props(False)) + bare(fl.coll("v5_floor_trees").objects) + [land, fl.sheet()] + men, samples=48)
    finally:
        away()


def atlas():
    """The painting itself, flat: its colours, and beside it the relief."""
    for k, n in (("color", "atlas"), ("normal", "atlas_relief")):
        rv.save(rv.load(os.path.join(HERE, "out", "v5", "ground", "ground__%s.png" % k))[..., :3], os.path.join(GATE, n + ".jpg"), 92)


def beside():
    """The dock still, the page as it was, and the second reference."""
    h, row = 420, []
    for p, cut in ((os.path.join(GATE, "dock.jpg"), 1), (os.path.join(DOCS, "F", "u_1.6.jpg"), 1), (os.path.join(DOCS, "refs", "ref2_tiled_grass.png"), 1)):
        a = rv.load(p)[..., :3]
        row.append(rv.shrink(a, int(a.shape[1] * h / a.shape[0]), h))
    out = np.ones((h, sum(a.shape[1] for a in row) + 24, 3), np.float32)
    x = 0
    for a in row:
        out[:, x:x + a.shape[1]] = a
        x += a.shape[1] + 12
    rv.save(out, os.path.join(GATE, "beside.jpg"), 90)


if LOOK:
    CLIPS = [a["name"] for a in gw.read(os.path.join(KIT, "party__fighter.glb"))[0]["animations"]]
    print("the fighter's clips", CLIPS)
    if "atlas" in LOOK.split():
        atlas()
    run([n for n in LOOK.split() if n not in ("beside", "atlas")])
    if "beside" in LOOK.split():
        beside()
