"""What the world's builders share: the paint of kit_v2, worked out without making a Blender mesh first, and the kit file
written from it under the names the page looks for.

A model is a kit_v2 Build. Its parts go to a node of the file by the name they were put on with `at(bone=...)` ("" is the
piece itself); a part painted with a glow (kit_v2 GLOW) goes to the material of that name in the file.

Blender is Z-up and the files Y-up: (x, y, z) there is (x, z, -y) here.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402
import kit_v2 as k2  # noqa: E402

KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
OLD = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-backup-before-v4", "story-v1", "public", "models", "kit"))
COL = "review_v4_world"
V = Vector
F = np.float32


# ---------------------------------------------------------------- paint
def bake(b, ao=0.46, reach=None, edge=0.50, rise=0.13, jitter=0.07, sharp=28.0, rays=12, cool=(0.72, 0.74, 0.95), warm=(1.0, 0.93, 0.80), ground=None, post=None, gain=None):
    """kit_v2 finish(), giving triangles instead of a mesh: a dict of idx (n, 3: which of b.v each corner is), P (n, 3, 3), N (n, 3), C (n, 3, 4: linear
    colour, gloss), node and glow (a name a triangle, glow '' for paint). post(P, N, C) may paint over the result."""
    gain = k2.GAIN if gain is None else gain
    bm = bmesh.new()
    try:
        at, tag = bm.verts.layers.int.new("at"), bm.faces.layers.int.new("src")
        verts = [bm.verts.new(p) for p in b.v]
        for i, v in enumerate(verts):
            v[at] = i
        for i, f in enumerate(b.f):
            if len(set(f)) < len(f):
                f = [k for n, k in enumerate(f) if k not in f[:n]]
                if len(f) < 3:
                    continue
            try:
                bm.faces.new([verts[k] for k in f])[tag] = i
            except ValueError:
                pass
        bmesh.ops.triangulate(bm, faces=bm.faces[:], ngon_method="EAR_CLIP")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-9], context="FACES_ONLY")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.verts.index_update(), bm.faces.index_update()
        bm.normal_update()
        faces = bm.faces[:]
        src = [f[tag] for f in faces]
        co = [v.co.copy() for v in bm.verts]
        lo, hi = V([min(c[i] for c in co) for i in range(3)]), V([max(c[i] for c in co) for i in range(3)])
        size = max(hi - lo)
        reach = reach or size * 0.22
        tree = BVHTree.FromPolygons(co, [[v.index for v in f.verts] for f in faces])
        key = lambda c: (round(c.x, 4), round(c.y, 4), round(c.z, 4))                             # noqa: E731
        bend = {}
        for ed in bm.edges:
            if len(ed.link_faces) != 2:
                continue
            a, c = ed.link_faces
            ang = a.normal.angle(c.normal, 0.0)
            if ang > math.radians(sharp):
                mid = (a.calc_center_median() + c.calc_center_median()) / 2
                if (mid - ed.verts[0].co).dot(a.normal + c.normal) < 0:
                    for v in ed.verts:
                        bend[key(v.co)] = max(bend.get(key(v.co), 0), min(1.0, ang - math.radians(sharp)))
        dirs = [(math.sqrt((i + 0.5) / rays) * math.cos(i * 2.39996), math.sqrt((i + 0.5) / rays) * math.sin(i * 2.39996), math.sqrt(1 - (i + 0.5) / rays)) for i in range(rays)]
        rng, shade = random.Random(7), {}
        n = len(faces)
        out = dict(idx=np.zeros((n, 3), int), P=np.zeros((n, 3, 3)), N=np.zeros((n, 3)), C=np.ones((n, 3, 4)), node=[], glow=[])
        for fi, f in enumerate(faces):
            s = src[fi]
            rgb, gloss, glow = k2.paint_of(b.p[s])
            out["idx"][fi] = [v[at] for v in f.verts]
            out["P"][fi] = [v.co for v in f.verts]
            out["N"][fi] = f.normal
            out["node"].append(b.b[s])
            out["glow"].append(b.p[s] if glow else "")
            if glow:
                out["C"][fi, :, :3] = rgb
                continue
            if s not in shade:
                shade[s] = 1 + rng.uniform(-jitter, jitter)
            j = gain * shade[s] * (1 + rng.uniform(-jitter, jitter) * 0.35)
            x = f.normal.orthogonal().normalized()
            y = f.normal.cross(x)
            mid = f.calc_center_median()
            for k, v in enumerate(f.verts):
                p = v.co.lerp(mid, 0.18) + f.normal * size * 0.0015
                hit = 0.0
                for dx, dy, dz in dirs:
                    d = x * dx + y * dy + f.normal * dz
                    t = tree.ray_cast(p, d, reach)
                    if t[0] is not None:
                        hit += 1 - 0.55 * (t[3] / reach)
                    elif ground is not None and d.z < -1e-4 and (p.z - ground) / -d.z < reach:
                        hit += 1 - 0.55 * ((p.z - ground) / -d.z / reach)
                o = min(1.0, hit / rays * 1.35) * ao
                e = max(b.e[s], bend.get(key(v.co), 0) * 0.62) * edge * (1 - o)
                g = j * (1 - rise + 1.5 * rise * (v.co.z - lo.z) / max(1e-6, hi.z - lo.z))
                for c in range(3):
                    q = rgb[c] * g * (1 - o * (1.35 - 0.6 * cool[c] / 0.95 * 0.75))
                    q = q + (warm[c] * 0.9 - q) * e * 0.28 + q * e * 0.75
                    out["C"][fi, k, c] = max(0.0, min(1.0, q))
                out["C"][fi, k, 3] = gloss
    finally:
        bm.free()
    if post:
        post(out)
        out["C"] = np.clip(out["C"], 0, 1)
    return out


def join(*ms):
    r = {k: np.concatenate([m[k] for m in ms]) for k in ("idx", "P", "N", "C")}
    r["node"], r["glow"] = sum((m["node"] for m in ms), []), sum((m["glow"] for m in ms), [])
    return r


def only(m, keep):
    keep = np.asarray(keep, bool)
    r = {k: m[k][keep] for k in ("idx", "P", "N", "C")}
    r["node"], r["glow"] = [x for x, k in zip(m["node"], keep) if k], [x for x, k in zip(m["glow"], keep) if k]
    return r


def flat(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def sound(m, name):
    """No triangle without area, nothing that is not a number: checked before anything is made of it."""
    P = m["P"]
    assert len(P) and np.isfinite(P).all() and np.isfinite(m["C"]).all(), name
    a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    assert a.min() > 1e-10, (name, "a face without area", float(a.min()))


# ---------------------------------------------------------------- the file
FACET = dict(doubleSided=True, name="facet", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.85))


def small_normal(o, n):
    """In a byte a number (KHR_mesh_quantization, which the page's loader reads as it is); a colour below in two, dark ones keep their steps."""
    o.j["extensionsUsed"] = sorted(set(o.j.get("extensionsUsed", [])) | {"KHR_mesh_quantization"})
    o.j["extensionsRequired"] = ["KHR_mesh_quantization"]
    return o.acc(np.round(n * 127).astype(np.int8), True, 34962)


def small_colour(o, c):
    return o.acc(np.round(np.hstack([np.clip(c, 0, 1), np.ones((len(c), 1))]) * 65535).astype(np.uint16), True, 34962)


def glow_mat(name, colour, strength, base=(0, 0, 0, 1)):
    return dict(doubleSided=True, name=name, emissiveFactor=list(colour), extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=strength)),
                pbrMetallicRoughness=dict(baseColorFactor=list(base), metallicFactor=0, roughnessFactor=0.5))


def write(name, m, root=None, nodes=None, glows=None, lights=(), like=None, folder=None, shapes=None):
    """One kit file, in the kit unless another folder is given. root: the top node. nodes: {name: (parent or None, pivot)}, the pivots in the piece's space. glows: {glow paint: material}.
    lights: nodes of today's file to bring over as they are, [(name, parent)]. shapes: {shape: P} for the root's mesh."""
    sound(m, name)
    root = root or name.split("__")[0]
    nodes = {"": (None, (0, 0, 0)), **(nodes or {})}
    o = gw.Out()
    o.j["asset"]["generator"] = "world_kit_v4.py"
    mats = {}

    def mat(d):
        k = json.dumps(d, sort_keys=True)
        if k not in mats:
            mats[k] = len(o.j["materials"])
            o.j["materials"].append(d)
            if "extensions" in d:
                o.j["extensionsUsed"] = sorted(set(o.j.get("extensionsUsed", [])) | set(d["extensions"]))
        return mats[k]
    index, node_of, glow_of = {}, np.array(m["node"], object), np.array(m["glow"], object)
    assert set(m["node"]) <= set(nodes), (name, set(m["node"]) - set(nodes))
    for n, (parent, pivot) in nodes.items():                     # a node of its own for each, then its meshes under it
        index[n] = len(o.j["nodes"])
        d = dict(name=n or root)
        q = np.array(pivot, float) - np.array(nodes[parent or ""][1] if n else (0, 0, 0), float)
        if np.abs(q).max() > 1e-9:
            d["translation"] = [float(x) for x in gw.up(q[None])[0]]
        o.j["nodes"].append(d)
    child = {n: [] for n in nodes}
    for n, (parent, _) in nodes.items():
        if n:
            child[parent or ""].append(index[n])
    for n, (parent, pivot) in nodes.items():
        kinds = {}
        for i in np.where(node_of == n)[0]:
            kinds.setdefault((glows or {}).get(glow_of[i], {}).get("name", "facet") if glow_of[i] else "facet", []).append(i)
            if glow_of[i]:
                kinds[(glows or {})[glow_of[i]]["name"]] = kinds[(glows or {})[glow_of[i]]["name"]]
        for kind, I in kinds.items():
            I = np.array(I)
            g = next((d for d in (glows or {}).values() if d["name"] == kind), None)
            P = m["P"][I] - np.array(pivot)
            c = m["C"][I].reshape(-1, 4)[:, :3] if g is None or g.get("painted") else None
            moves = [(gw.up((Q[I] - P).reshape(-1, 3)), np.repeat(gw.up(flat(Q[I]) - flat(P)), 3, 0)) for Q in shapes.values()] if shapes and not n else []
            p, u = gw.up(P.reshape(-1, 3)), np.repeat(gw.up(flat(P)), 3, 0)
            rows = np.concatenate([p, u] + ([c] if c is not None else []) + [x for mv in moves for x in mv], 1)       # corners that agree in everything are one point
            _, first, back = np.unique(np.round(rows, 5), axis=0, return_index=True, return_inverse=True)
            a = dict(POSITION=o.acc(p[first].astype(F), False, 34962, True), NORMAL=small_normal(o, u[first]))
            if c is not None:
                a["COLOR_0"] = small_colour(o, c[first])
            pr = dict(attributes=a, indices=o.acc(back.ravel().astype(np.uint16 if len(first) < 65535 else np.uint32), False, 34963),
                      material=mat({k: v for k, v in g.items() if k != "painted"} if g else FACET))
            nm = f"{n or root}_{kind}" if (n or child[n] or len(kinds) > 1) else root + "_mesh"
            nm = {"facet": (n or root) + "_paint"}.get(kind, nm)
            me = dict(name=nm, primitives=[pr])
            if shapes and not n:
                pr["targets"] = [dict(POSITION=o.acc(q[first].astype(F), False, None, True), NORMAL=o.acc(w[first].astype(F))) for q, w in moves]
                me["extras"], me["weights"] = dict(targetNames=list(shapes)), [1.0] * len(shapes)
            o.j["meshes"].append(me)
            o.j["nodes"].append(dict(name=nm, mesh=len(o.j["meshes"]) - 1))
            child[n].append(len(o.j["nodes"]) - 1)
    if lights:
        j, _ = gw.read(os.path.join(OLD, (like or name) + ".glb"))
        o.j["extensions"] = dict(KHR_lights_punctual=j["extensions"]["KHR_lights_punctual"])
        o.j["extensionsUsed"] = sorted(set(o.j.get("extensionsUsed", [])) | {"KHR_lights_punctual"})
        for n, parent in lights:
            d = next(x for x in j["nodes"] if x["name"] == n)
            o.j["nodes"].append({k: v for k, v in d.items() if k != "children"})
            child[parent].append(len(o.j["nodes"]) - 1)
    for n, c in child.items():
        if c:
            o.j["nodes"][index[n]]["children"] = c
    o.j["scenes"] = [dict(name="Scene", nodes=[index[""]])]
    path = os.path.join(folder or KIT, name + ".glb")
    o.save(path + ".new")
    os.replace(path + ".new", path)
    lo, hi = m["P"].reshape(-1, 3).min(0), m["P"].reshape(-1, 3).max(0)
    return dict(name=name, tris=len(m["P"]), kb=round(os.path.getsize(path) / 1024), bounds=[round(float(x), 3) for x in (*lo, *hi)])


# ---------------------------------------------------------------- the lists beside the files
def edit(file, fn):
    """Read a list of the kit fresh, change it, write it back in one step, in the hand it is written in."""
    path = os.path.join(KIT, file)
    raw = open(path, "rb").read()
    text = raw.decode("utf8")
    j = json.loads(text)
    fn(j)
    t = json.dumps(j, indent=1, ensure_ascii="\\u" in text) + ("\n" if text.endswith("\n") else "")
    with open(path + ".world", "w", encoding="utf8", newline="\r\n" if b"\r\n" in raw else "\n") as f:
        f.write(t)
    os.replace(path + ".world", path)


def listed(done):
    """done: [(slot, variant, what write() gave, {more})]: their entries of manifest.json."""
    def fn(j):
        for slot, variant, r, more in done:
            s = j["slots"].setdefault(slot, dict(default=variant, variants={}))
            v = s["variants"].setdefault(variant, dict(glb=r["name"] + ".glb", source=more.pop("source", "blender/world_make_v4.py"), parts=[], clips=[]))
            b = r["bounds"]
            v["footprint"], v["bounds"] = [round(b[i + 3] - b[i], 3) for i in range(3)], b
            v["triangles"] = r["tris"]
            v.update(more)
    edit("manifest.json", fn)


# ---------------------------------------------------------------- in Blender, for the record
def stand(name, m, at=(0, 0, 0)):
    """The same triangles as an object v4_world_<name> in review_v4_world."""
    sound(m, name)
    col = bpy.data.collections.get(COL)
    if col is None:
        col = bpy.data.collections.new(COL)
        bpy.context.scene.collection.children.link(col)
    name = "v4_world_" + name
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
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    a.data.foreach_set("color", m["C"].reshape(-1, 4).astype(F).ravel())
    mat = bpy.data.materials.get("v4_world") or bpy.data.materials.new("v4_world")
    if not mat.get("made"):
        mat.use_nodes = True
        N, L = mat.node_tree.nodes, mat.node_tree.links
        N.clear()
        c, p, q = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
        c.layer_name = "Col"
        p.inputs["Roughness"].default_value = 0.85
        L.new(c.outputs[0], p.inputs["Base Color"]), L.new(p.outputs[0], q.inputs[0])
        mat["made"] = 1
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    col.objects.link(ob)
    return ob


def save_file():
    busy = [o.name for o in bpy.data.objects if o.name.startswith("v4_tmp")]
    if busy:
        return "not saved: " + ", ".join(busy[:4])
    bpy.ops.wm.save_mainfile()
    return "saved " + bpy.data.filepath
