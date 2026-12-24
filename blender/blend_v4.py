"""Puts a built figure into the open scene: its meshes with their pictures, on a copy of the extended rig, in the collection
review_v4 (v4_<name>...). Safe to run again: it replaces its own things by name and touches nothing else.

    node live.mjs run blend_v4.py GG_WHO=goblin [GG_SAVE=1]
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out", "v4")


def coll():
    c = bpy.data.collections.get("review_v4")
    if c is None:
        c = bpy.data.collections.new("review_v4")
        bpy.context.scene.collection.children.link(c)
    return c


def sound(P, T):
    """No mesh reaches Blender unless every face is a real one."""
    assert np.isfinite(P).all() and T.min() >= 0 and T.max() < len(P), "a face names a point that is not there"
    assert (T[:, 0] != T[:, 1]).all() and (T[:, 1] != T[:, 2]).all() and (T[:, 0] != T[:, 2]).all(), "a face names a point twice"
    a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
    assert (a > 1e-10).all(), "a face without area"
    k = np.sort(T, 1)
    assert len(np.unique(k, axis=0)) == len(k), "the same face twice"


def picture(name, file, data):
    old = bpy.data.images.get(name)
    if old:
        old.filepath = file
        old.reload()
        return old
    im = bpy.data.images.load(file)
    im.name = name
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


def material(who, soft):
    name = f"v4_{who}" + ("_soft" if soft else "")
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, p, c, o, nm, sep, tan = (n.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfPrincipled", "TexImage", "TexImage", "TexImage", "SeparateColor", "NormalMap"))
    c.image, nm.image, o.image = (picture(f"v4_{who}_{k}", os.path.join(OUT, f"{who}_{k}.jpg"), d) for k, d in (("color", False), ("normal", True), ("orm", True)))
    l.new(c.outputs[0], p.inputs["Base Color"]), l.new(o.outputs[0], sep.inputs[0]), l.new(sep.outputs[1], p.inputs["Roughness"]), l.new(sep.outputs[2], p.inputs["Metallic"])
    l.new(nm.outputs[0], tan.inputs["Color"]), l.new(tan.outputs[0], p.inputs["Normal"]), l.new(p.outputs[0], out.inputs[0])
    return m


def put(who):
    c = coll()
    for o in [o for o in bpy.data.objects if o.name == f"v4_{who}" or o.name.startswith(f"v4_{who}_")]:
        d = o.data
        assert c in o.users_collection, o.name
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            (bpy.data.armatures if isinstance(d, bpy.types.Armature) else bpy.data.meshes).remove(d)
    src = bpy.data.objects[f"v3_{who}_rig"]
    rig = src.copy()
    rig.data = src.data.copy()
    rig.name = rig.data.name = f"v4_{who}_rig"
    rig.animation_data_clear()
    rig["figure"] = who
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    c.objects.link(rig)
    d = np.load(os.path.join(OUT, who + ".npz"))
    bones = [str(b) for b in d["bones"]]
    tot = 0
    for g in sorted({k.split("/")[0] for k in d.files if "/" in k}):
        P, U, J, W, T = (d[f"{g}/{k}"] for k in "PUJWT")
        # points that are one in space are one here; the layout is kept a corner
        _, i, inv = np.unique(np.round(np.hstack([P * 2e4, d[f"{g}/N"] * 50]), 0).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        F, uv = inv.ravel()[T], U[T].reshape(-1, 2)
        ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
        k = np.sort(F, 1)
        _, first = np.unique(k, axis=0, return_index=True)
        keep = np.zeros(len(F), bool)
        keep[first] = True
        ok &= keep
        F, uv = F[ok], U[T[ok]].reshape(-1, 2)
        P, J, W = P[i], J[i], W[i]
        sound(P, F)
        name = f"v4_{who}" + ("" if g == "skin" else "_" + g)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(P))
        me.vertices.foreach_set("co", P.astype(np.float32).ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32))
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
        me.update(calc_edges=True)
        n0 = (len(me.vertices), len(me.polygons))
        if me.validate(verbose=False) or n0 != (len(me.vertices), len(me.polygons)):
            bpy.data.meshes.remove(me)
            raise RuntimeError(name + ": the mesh was not sound")
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.materials.append(material(who, g == "soft"))
        o = bpy.data.objects.new(name, me)
        c.objects.link(o)
        for bi, b in enumerate(bones):
            w = np.where(J == bi, W, 0).sum(1)
            at = np.flatnonzero(w > 0.002)
            if len(at):
                vg = o.vertex_groups.new(name=b)
                for q in np.unique(np.round(w[at], 3)):
                    vg.add(at[np.round(w[at], 3) == q].tolist(), float(q), "REPLACE")
        o.parent = rig
        md = o.modifiers.new("rig", "ARMATURE")
        md.object = rig
        tot += len(F)
        print(name, "triangles", len(F), "points", len(P), "groups", len(o.vertex_groups))
    print("v4", who, "triangles", tot, "bones", len(rig.data.bones))


put(os.environ["GG_WHO"])
if os.environ.get("GG_SAVE"):
    left = [o.name for o in bpy.data.objects if o.name.startswith("v4_tmp_")] + [m.name for m in bpy.data.meshes if m.name.startswith("v4_tmp_")]
    if left:
        coll_ = coll()
        bpy.data.libraries.write(os.path.join(OUT, "figures.blend"), {coll_}, fake_user=True)
        print("someone's working meshes are in the scene, so written to figures.blend instead", left[:4])
    else:
        bpy.ops.wm.save_mainfile()
        print("saved", bpy.data.filepath)
os.environ["GG_SAVE"] = ""
