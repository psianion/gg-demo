"""Stills of the meadow in the open scene, set out on the floor of the page's own kit, from the page's own views (floor_look_v5.py's cameras).

    node live.mjs run plants_look_v5.py PL_DO=webp                              the picture as the page has it: out/v5/plants/atlas.webp
    node live.mjs run plants_look_v5.py PL_DO="hero dock table close above"     PL_OUT=folder, PL_FLOOR=folder in out/v5 with another floor's island and land
    node live.mjs run plants_look_v5.py PL_DO="flowers grass"                   each model beside the goblin's hand and foot

Everything it makes is in the collections v5_plants_*; what a picture changes in the scene is put back after it.
"""
import importlib
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
DO, FOLDER, FLOOR = (os.environ.get(k, "") for k in ("PL_DO", "PL_OUT", "PL_FLOOR"))
for k in ("PL_DO", "PL_OUT", "PL_FLOOR", "V5_LOOK"):
    os.environ[k] = ""
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402
import review as rv  # noqa: E402
import floor_look_v5 as fl  # noqa: E402

V, AT = Vector, Vector((520, 0, 0))
OUT = os.path.join(HERE, "out", "v5", "plants")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
GATE = FOLDER or os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-24-floor-sky", "G", "plants", "gate1"))
J = lambda n: json.load(open(os.path.join(KIT, n), encoding="utf8"))                              # noqa: E731


def coll(name, empty=True):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    if empty:
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0 and me.name.startswith("v5_plants_"):
                bpy.data.meshes.remove(me)
    return c


# ---------------------------------------------------------------- materials and meshes
def painted(name, path, cut):
    """A material of a painted picture; cut: a plant's, its tint, its own turns and its cut edge."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new = lambda k: nt.nodes.new("ShaderNode" + k)                                                # noqa: E731
    out, b, tex = new("OutputMaterial"), new("BsdfPrincipled"), new("TexImage")
    im = next((i for i in bpy.data.images if i.name == name), None)
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.load(path, check_existing=False)
    im.name, tex.image = name, im
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.85, 0.25
    nt.links.new(b.outputs[0], out.inputs[0])
    if not cut:
        nt.links.new(tex.outputs[0], b.inputs["Base Color"])
        return m
    mix, col, nor, gt = new("MixRGB"), new("Attribute"), new("Attribute"), new("Math")
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", 1
    col.attribute_name, nor.attribute_name = "tint", "way"
    gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.5
    nt.links.new(tex.outputs[0], mix.inputs[1]), nt.links.new(col.outputs[0], mix.inputs[2]), nt.links.new(mix.outputs[0], b.inputs["Base Color"])
    nt.links.new(tex.outputs[1], gt.inputs[0]), nt.links.new(gt.outputs[0], b.inputs["Alpha"]), nt.links.new(nor.outputs["Vector"], b.inputs["Normal"])
    m.surface_render_method = "DITHERED"
    m.use_transparent_shadow = True
    return m


def mesh(name, P, T, mat, U=None, C=None, N=None, smooth=False):
    old = bpy.data.meshes.get(name)
    if old and old.users == 0:
        bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], T.tolist())
    k = T.ravel()
    if U is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[k].astype(np.float32).ravel())
    if C is not None:
        me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    if N is not None:
        me.attributes.new("way", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", N.astype(np.float32).ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.materials.append(mat)
    me.update()
    return me


def stand(c, name, me, at=(0, 0, 0)):
    o = bpy.data.objects.new(name, me)
    o.location = AT + V(at)
    c.objects.link(o)
    return o


# ---------------------------------------------------------------- the meadow
def load():
    z = np.load(os.path.join(OUT, "models.npz"))
    m = {}
    for k in z.files:
        n, q = k.split("|")
        m.setdefault(n, {})[q] = z[k]
    return m


def planted(col, name, items, models):
    """All of them as one mesh, as the page will have it."""
    P, N, U, C, T, o = [], [], [], [], [], 0
    for e in items:
        a = models[e["name"]]
        w = math.radians(e["yaw"])
        R = np.array(((math.cos(w), -math.sin(w), 0), (math.sin(w), math.cos(w), 0), (0, 0, 1)))
        P.append(a["P"] * e["scale"] @ R.T + e["at"]), N.append(a["N"] @ R.T), U.append(a["U"]), T.append(a["T"] + o)
        tint = np.where(a["B"][:, 1:] > 0.5, 1.0, np.array(e.get("tint", (0.86, 0.9, 0.86))))
        C.append(a["C"][:, None] * tint)
        o += len(a["P"])
    return stand(col, name, mesh(name, np.concatenate(P), np.concatenate(T), painted("v5_plants_meadow", os.path.join(OUT, "atlas.webp"), True), np.concatenate(U), np.concatenate(C), np.concatenate(N)))


def sow(col, name, items, models):
    """Two meshes: the low grass takes shadows and throws none, or a lawn would lie in its own dark; the tall grass and the flowers throw theirs."""
    short = lambda e: e["name"].startswith(("low", "seam", "tuft"))                               # noqa: E731
    a, b = planted(col, name + "_low", [e for e in items if short(e)], models), planted(col, name + "_high", [e for e in items if not short(e)], models)
    a.visible_shadow = False
    return a, b


# ---------------------------------------------------------------- the ground, the camp, the figures
def ground(col, file, s=None):
    j, b = gw.read(os.path.join(HERE, "out", "v5", FLOOR, file) if FLOOR else os.path.join(KIT, file))
    P, C, U = [], [], []
    for n in j["nodes"]:
        if "mesh" not in n:
            continue
        a = j["meshes"][n["mesh"]]["primitives"][0]
        i = ex.values(j, b, a["indices"]).ravel()
        q = ex.values(j, b, a["attributes"]["POSITION"]).astype(float)[i] * np.array(n.get("scale", [1, 1, 1])) + np.array(n.get("translation", [0, 0, 0]))
        q = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
        if s is not None:
            R = ex.values(j, b, a["attributes"]["_RISE"])[i]
            t = np.clip((s - R[:, 0]) / (R[:, 1] - R[:, 0]), 0, 1)
            q[:, 2] -= R[:, 2] * (1 - t * t * (3 - 2 * t))
        c = ex.values(j, b, a["attributes"]["COLOR_0"])
        if "TEXCOORD_0" in a["attributes"]:
            u = ex.values(j, b, a["attributes"]["TEXCOORD_0"]).astype(float)
            U.append((u / 65535 if u.max() > 2 else u)[i])
        P.append(q), C.append((c[:, :3] / (np.iinfo(c.dtype).max if c.dtype.kind in "ui" else 1))[i])
    P, C = np.concatenate(P), np.concatenate(C)
    me = bpy.data.meshes.new("v5_plants_" + file)
    me.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist())
    me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    if U:                                                         # a floor with painted surfaces: its picture times its tint
        u = np.concatenate(U)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.c_[u[:, 0], 1 - u[:, 1]].astype(np.float32).ravel())
        m = painted("v5_plants_floor", os.path.join(HERE, "out", "v5", FLOOR, "ground__color.png"), False)
        nt = m.node_tree
        tex, hue, mix = next(n for n in nt.nodes if n.type == "TEX_IMAGE"), nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMixRGB")
        hue.attribute_name, mix.blend_type, mix.inputs[0].default_value = "Col", "MULTIPLY", 1
        nt.links.new(tex.outputs[0], mix.inputs[1]), nt.links.new(hue.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        me.materials.append(m)
    else:
        me.materials.append(bpy.data.materials["v4_world"])
    me.update()
    return stand(col, "v5_plants_ground_" + file, me)


def raw_kit(path, name):
    """A faceted kit file as it lies in a folder."""
    j, b = gw.read(path)
    P, C = [], []
    for m in j["meshes"]:
        for p in m["primitives"]:
            i = ex.values(j, b, p["indices"]).ravel()
            q = ex.values(j, b, p["attributes"]["POSITION"]).astype(float)[i]
            P.append(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)), C.append(ex.values(j, b, p["attributes"]["COLOR_0"])[i][:, :3] / 65535)
    P, C = np.concatenate(P), np.concatenate(C)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist())
    me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
    me.materials.append(bpy.data.materials["v4_world"])
    me.update()
    return me


def camp(col, clear=False):
    slots, tab = J("manifest.json")["slots"], J("table.json")
    gone = [(c["slot"], *c["at"][:2]) for c in tab["table"]["land"]["cleared"]] if clear else []
    for i in J("layout.json")["instances"]:
        s, p = i["slot"], i["pos"]
        if s not in ("island", "d20", "grass", "flowers") and (s, p[0], p[1]) not in gone and s != "cloud":
            fl.put(col, s, i.get("variant"), p, i["yaw"], i["scale"], slots)


def around(col, s):
    slots = J("manifest.json")["slots"]
    for p in J("table.json")["table"]["land"]["pieces"]:
        if p["slot"] not in ("grass", "flowers"):
            k = min(1, max(0, (s - p["pop"][0]) / (p["pop"][1] - p["pop"][0])))
            if k > 0:
                fl.put(col, p["slot"], p["variant"], p["at"], p["yaw"], k * k * (3 - 2 * k) * p["scale"], slots)


def figure(col, file, clip, at, yaw, when=0.0, only=None):
    """One of the figures in a moment of one of its clips. only: the joints whose part of the body is wanted (then in their own place, at 0)."""
    j, b = gw.read(os.path.join(KIT, file + ".glb"))
    nodes = [dict(n) for n in j["nodes"]]
    for a in j.get("animations", []):
        if a["name"] == clip:
            for c in a["channels"]:
                s = a["samplers"][c["sampler"]]
                t, v = ex.values(j, b, s["input"]).ravel(), ex.values(j, b, s["output"]).astype(float)
                if v.dtype.kind == "f" and np.abs(v).max() > 100:
                    v = v / 32767
                i = int(np.searchsorted(t, when).clip(0, len(t) - 1))
                nodes[c["target"]["node"]][c["target"]["path"]] = v.reshape(len(t), -1)[i].tolist()
    par = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}

    def world(i):
        n = nodes[i]
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        L = Matrix.LocRotScale(V(n.get("translation", (0, 0, 0))), Quaternion((w, x, y, z)).normalized(), V(n.get("scale", (1, 1, 1))))
        return world(par[i]) @ L if i in par else L
    done = []
    for n in nodes:
        if "mesh" not in n or "skin" not in n:
            continue
        sk = j["skins"][n["skin"]]
        ib = ex.values(j, b, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        M = np.array([np.array(world(q)) @ ib[k] for k, q in enumerate(sk["joints"])])
        for p in j["meshes"][n["mesh"]]["primitives"]:
            a = p["attributes"]
            P = ex.values(j, b, a["POSITION"]).astype(float)
            if j["accessors"][a["POSITION"]].get("normalized"):
                P = P / 32767 if np.abs(P).max() > 2 else P
            W, Q = ex.values(j, b, a["WEIGHTS_0"]).astype(float), ex.values(j, b, a["JOINTS_0"]).astype(int)
            W /= W.sum(1, keepdims=True)
            q = np.einsum("vk,vkab,vb->va", W, M[Q], np.c_[P, np.ones(len(P))])[:, :3]
            q = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
            u = ex.values(j, b, a["TEXCOORD_0"]).astype(float)
            u = u / 65535 if u.max() > 2 else u
            T = ex.values(j, b, p["indices"]).ravel().reshape(-1, 3).astype(int)
            if only:
                names = np.array([nodes[k]["name"] for k in sk["joints"]])[Q[np.arange(len(Q)), W.argmax(1)]]
                on = np.isin(names, only) if not callable(only) else np.array([only(x) for x in names])
                T = T[on[T].all(1)]
                if not len(T):
                    continue
                q = q - (q[np.unique(T)].min(0) + q[np.unique(T)].max(0)) / 2
            mt = j["materials"][p["material"]]
            t = mt.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            if t is None:
                continue
            im = j["images"][j["textures"][t["index"]]["source"]]
            v = j["bufferViews"][im["bufferView"]]
            path = os.path.join(OUT, f"fig_{file}_{t['index']}.jpg")
            if not os.path.exists(path):
                open(path, "wb").write(b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
            o = stand(col, f"v5_plants_{file}", mesh(f"v5_plants_{file}_{n['name']}", q, T, painted(f"v5_plants_{file}_{t['index']}", path, False), np.c_[u[:, 0], 1 - u[:, 1]], smooth=True), at)
            o.rotation_euler = (0, 0, math.radians(yaw)) if not isinstance(yaw, tuple) else tuple(math.radians(x) for x in yaw)
            done.append(o)
    return done


# ---------------------------------------------------------------- the pictures
def shoot(name, size, view, objs, fov=32.0, samples=48, back="#ffffff"):
    keep = [(o, o.hide_render) for o in bpy.data.objects]
    on = set(objs)
    try:
        for o, h in keep:
            if o.type != "CAMERA" and not (o.type == "LIGHT" and o.name in ("rv_key", "rv_fill")) and h != (o not in on):
                o.hide_render = o not in on
        with rv.studio(samples) as cam:
            for n, col, power in (("rv_key", "#ffd7a0", 1.9), ("rv_fill", "#ccdeff", 0.6)):
                bpy.data.objects[n].data.color, bpy.data.objects[n].data.energy = rv.lin(col), power
                bpy.data.objects[n].hide_render = False
            rv.sky(("#e6eeff", "#8a6f4e", 1.12))
            fl.pose(cam, *view, fov)
            a = rv.shoot(os.path.join(GATE, name + ".jpg") if name else None, size, paper=back, quality=90)
    finally:
        for o, h in keep:
            if o.hide_render != h:
                o.hide_render = h
    print(name, "d %.2f el %.1f az %.1f" % tuple(view[1:]))
    return a


def plain(col, size, colour="#7d8a5a"):
    m = bpy.data.materials.get("v5_plants_plain") or bpy.data.materials.new("v5_plants_plain")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rv.lin(colour), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    P = np.array([(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], float)
    return stand(col, "v5_plants_plain", mesh("v5_plants_plain", P, np.array([(0, 1, 2, 3)]), m))


HAND = lambda n: n.endswith(".l") and n.split(".")[0] in ("hand", "thumb", "index", "middle", "ring", "little")            # noqa: E731
FOOT = ["foot.l", "toes.l"]


def sheet(names, models, gap, high):
    """Models in a row beside the goblin's hand and foot, from the front and from above, with their names."""
    c = coll("v5_plants_sheet")
    objs = [plain(c, 40)]
    x = x0 = 0.0
    objs += figure(c, "goblin__lp", "", (x, 0, 0.085), 0, only=HAND)
    x += gap * 0.9
    objs += figure(c, "goblin__lp", "", (x, 0, 0.048), 0, only=FOOT)
    x += gap
    items, marks = [], [("goblin's hand", x0), ("and foot", x0 + gap * 0.9)]
    for n in names:
        items.append(dict(name=n, at=(x, 0, 0), yaw=20, scale=1.0))
        marks.append((n, x))
        x += gap
    objs.append(planted(c, "v5_plants_row", items, models))
    mid = (x0 + x - gap) / 2
    W, H1, H2 = 1600, 400 if gap < 0.3 else 330, 330
    d = (x - gap - x0 + 0.32) / (2 * math.tan(math.radians(12)) * W / H1)
    a = shoot("", (W, H1), ((mid, 0, high), d, 9, 0), objs, fov=24, back="#767a50")
    d2 = (x - gap - x0 + 0.32) / (2 * math.tan(math.radians(12)) * W / H2)
    b = shoot("", (W, H2), ((mid, 0, 0.05), d2, 89, 0), objs, fov=24)
    for n, at in marks:
        rv.write(a, n, int(W / 2 + (at - mid) / (x - gap - x0 + 0.32) * W - 5 * len(n)), 14, 20, (1, 1, 1))
    return np.concatenate([b, np.ones((6, W, 3), np.float32), a], 0)


def run(names):
    W = 1280
    if "webp" in names:
        px = rv.load(os.path.join(OUT, "atlas.png"))
        for i in [i for i in bpy.data.images if i.name.startswith(("atlas.png", "v5_plants_save"))]:
            bpy.data.images.remove(i)
        im = bpy.data.images.new("v5_plants_save", px.shape[1], px.shape[0], alpha=True)
        im.colorspace_settings.name = "Non-Color"
        im.alpha_mode = "STRAIGHT"
        im.pixels.foreach_set(px.ravel())
        im.filepath_raw, im.file_format = os.path.join(OUT, "atlas.webp"), "WEBP"
        im.save(quality=int(os.environ.get("PL_Q") or 84))
        bpy.data.images.remove(im)
        a, b = rv.load(os.path.join(OUT, "atlas.png")), rv.load(os.path.join(OUT, "atlas.webp"))
        print("atlas.webp", os.path.getsize(os.path.join(OUT, "atlas.webp")), "bytes; mean difference of colour and of alpha", np.abs(a - b)[..., :3].mean(), np.abs(a - b)[..., 3].mean(), "; alpha least", b[..., 3].min())
        return
    if "bushes" in names:                                         # as they were, and as bush_mushroom_v5.py has them
        c, rows = coll("v5_plants_sheet"), []
        for where in (fl.KIT, OUT):
            objs = []
            for k, (file, x, y, s, w) in enumerate((("bush__lp", -1.25, 0, 0.9, 20), ("bush__lp", 0.15, 0.35, 0.8, 140), ("mushroom__a", 1.15, 0, 1.2, 0), ("mushroom__a", 1.75, 0.15, 1.0, 120))):
                me = raw_kit(os.path.join(where, file + ".glb"), f"v5_plants_b{len(rows)}{k}")
                o = stand(c, me.name, me, (x, y, 0))
                o.scale, o.rotation_euler = (s,) * 3, (0, 0, math.radians(w))
                objs.append(o)
            objs.append(plain(c, 40, "#5f7a35"))
            rows.append(shoot("", (800, 460), ((0.2, 0, 0.25), 6.2, 18, 0), objs, fov=22, back="#5f7a35"))
            rv.write(rows[-1], ("before", "after")[len(rows) - 1], 16, 14, 24, (1, 1, 1))
        rv.save(np.concatenate([rows[0], np.ones((460, 6, 3), np.float32), rows[1]], 1), os.path.join(GATE, "bushes_before_after.jpg"), 92)
        coll("v5_plants_sheet")
        return
    models = load()
    if "flowers" in names:
        a = sheet(("daisy_a", "daisy_b", "buttercup_a", "poppy_a", "harebell_a", "clover_a"), models, 0.27, 0.135)
        rv.save(a, os.path.join(GATE, "flowers.jpg"), 90)
    if "grass" in names:
        a = sheet(("low_a", "low_c", "tuft_a", "seam_a", "tall_a", "tall_c"), models, 0.38, 0.15)
        c = coll("v5_plants_props")
        items = json.load(open(os.path.join(OUT, "placed.json")))["island"]
        objs = [ground(c, "island__lp.glb"), *sow(c, "v5_plants_island", items, models)]
        x, y = LAWN
        b = shoot("", (797, 640), ((x, y, 0.02), 3.1, 14, 20), objs, fov=24)
        d = shoot("", (797, 640), ((x, y, 0.0), 1.0 / math.tan(math.radians(12)) / 1.6, 89.5, 0), objs, fov=24)
        rv.save(np.concatenate([np.concatenate([b, np.ones((640, 6, 3), np.float32), d], 1), np.ones((6, 1600, 3), np.float32), a], 0), os.path.join(GATE, "grass.jpg"), 90)
        coll("v5_plants_props")
    todo = [n for n in names if n not in ("flowers", "grass")]
    if not todo:
        coll("v5_plants_sheet")
        return
    placed = json.load(open(os.path.join(OUT, "placed.json")))
    c = coll("v5_plants_props")
    isle = ground(c, "island__lp.glb")
    sow(c, "v5_plants_island", placed["island"], models)
    camp(c)
    slab = stand(c, "v5_plants_map", fl.piece("map_sheet__wide.glb"), (0, 10, -1))
    gob = figure(c, "goblin__lp", "idle_alive", (-0.9, -1.55, isle_z(isle, -0.9, -1.55)), 10)
    sq = J("table.json")["table"]["squares"]
    fig = figure(c, "party__fighter", "idle", (-1.75, -2.55, isle_z(isle, -1.75, -2.55)), 12)
    stuff = [o for o in c.objects if o not in (slab,)]
    for n in todo:
        if n == "hero":
            shoot(n, (W, 800), fl.hero(W, 800), stuff)
        elif n == "dock":
            shoot(n, (W, 607), fl.closer(fl.dock(W, 607), fl.HAUL, 1 - fl.smoother((1.6 - 1.35) / 0.6), W / 607), stuff + [slab])
        elif n == "close":
            shoot(n, (W, 800), ((-2.0, -2.45, 0.28), 3.9, 17, 8), stuff + [slab], fov=30)
        elif n == "close2":
            shoot(n, (W, 800), ((3.7, -2.2, 0.15), 3.6, 24, -14), stuff + [slab], fov=30)
        elif n == "above":
            x, y = LAWN
            shoot(n, (1000, 1000), ((x, y, 0.0), math.sqrt(2) / 2 / math.tan(math.radians(12)), 89.5, 0), stuff, fov=24)
        elif n == "top":
            shoot(n, (1100, 1100), ((0, 0, 0), 21, 89, 0), stuff)
    if "table" in todo:
        v, s = fl.table(10.6, W, 607)
        c = coll("v5_plants_props")
        isle = ground(c, "island__lp.glb")
        gone = set(placed["cleared"])
        ground(c, "land__grow.glb", s)
        sow(c, "v5_plants_island", [e for i, e in enumerate(placed["island"]) if i not in gone], models)
        far = []
        for e in placed["land"]:
            k = min(1, max(0, (s - e["pop"][0]) / (e["pop"][1] - e["pop"][0])))
            if k > 0:
                far.append({**e, "scale": e["scale"] * k * k * (3 - 2 * k)})
        sow(c, "v5_plants_land", far, models)
        camp(c, True), around(c, s)
        slab = stand(c, "v5_plants_map", fl.piece("map_sheet__wide.glb"), (0, 10, -1))
        for file, who in (("party__fighter", "fighter"), ("party__bard", "bard")):
            figure(c, file, "idle", sq[who]["at"], sq[who]["yaw"])
        shoot("table", (W, 607), v, list(c.objects))
    coll("v5_plants_props")
    coll("v5_plants_sheet")


LAWN = (-3.0, -2.35)


def isle_z(o, x, y):
    hit = o.ray_cast(V((x, y, 3)), V((0, 0, -1)))
    return hit[1].z if hit[0] else 0.0


if DO:
    run(DO.split())
