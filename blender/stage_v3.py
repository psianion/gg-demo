"""The smooth figures in the open scene: their studio, their pictures, their rigs.

    node live.mjs run stage_v3.py GG_RUN=clay GG_NAMES="hand_goblin" GG_VIEWS="0,70 180,-70 -90,10" GG_OUT=hand GG_BOX=

Only the collection review_v3 is written to. What a picture has to change in the scene is put back after it, the
earlier pass's hidden flags included.
"""
import contextlib
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import review as rv  # noqa: E402

V = Vector
OUT = os.path.join(HERE, "out", "v3")
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-characters-proof"))
TOP = "review_v3"


def ours():
    c = bpy.data.collections.get(TOP)
    return list(c.all_objects) if c else []


def coll(name):
    return rv.coll(name, rv.coll(TOP)) if name != TOP else rv.coll(TOP)


def clear(name):
    assert name.startswith("v3_")
    c = coll(name)
    for o in list(c.objects):
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            {bpy.types.Mesh: bpy.data.meshes, bpy.types.Armature: bpy.data.armatures}.get(type(d), bpy.data.meshes).remove(d)
    return c


@contextlib.contextmanager
def studio(samples=32):
    """review.py's studio, and every hidden flag in the scene put back as well."""
    hid = {o.name: o.hide_render for o in bpy.data.objects}
    sun = {n: (bpy.data.objects[n].data.energy, tuple(bpy.data.objects[n].data.color), bpy.data.objects[n].data.angle, bpy.data.objects[n].rotation_euler.copy()) for n in ("rv_key", "rv_fill") if n in bpy.data.objects}
    cam = bpy.data.objects.get("rv_cam")
    was = (cam.matrix_world.copy(), cam.data.angle_y, cam.data.shift_x, cam.data.shift_y, cam.data.sensor_fit) if cam else None
    sky = None
    w = bpy.data.worlds.get("rv_world")
    if w:
        n = w.node_tree.nodes
        sky = (tuple(n["hemi"].inputs[1].default_value), tuple(n["hemi"].inputs[2].default_value), n["bg"].inputs[1].default_value)
    try:
        with rv.studio(samples) as c:
            yield c
    finally:
        if sky:
            n["hemi"].inputs[1].default_value, n["hemi"].inputs[2].default_value, n["bg"].inputs[1].default_value = sky
        for k, (e, col, a, r) in sun.items():
            o = bpy.data.objects[k]
            o.data.energy, o.data.color, o.data.angle, o.rotation_euler = e, col, a, r
        if was:
            cam.data.sensor_fit = was[4]
            cam.matrix_world, cam.data.angle_y, cam.data.shift_x, cam.data.shift_y = was[:4]
        for k, h in hid.items():
            o = bpy.data.objects.get(k)
            if o and o.hide_render != h:
                o.hide_render = h


def show(objs):
    rv.show(objs)
    on = set(objs)
    for o in ours():
        o.hide_render = o not in on


def material(name, rough=0.62, spec=0.3, image=None, metal=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    if image:
        a = nt.nodes.new("ShaderNodeTexImage")
        a.image = image
    else:
        a = nt.nodes.new("ShaderNodeVertexColor")
    nt.links.new(a.outputs[0], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value, b.inputs["Metallic"].default_value = rough, spec, metal
    return m


def solid(name, co, faces, no=None, rgb=None, col=None, mat=None):
    """A mesh object of ours from arrays."""
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces)
    k = faces.shape[1]
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    if rgb is not None:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.hstack([rgb, np.ones((len(rgb), 1), np.float32)]).astype(np.float32).ravel())
    if no is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(no, np.float32))
    me.materials.append(mat or material("rv3_clay"))
    o = bpy.data.objects.new(name, me)
    (col or coll("v3_clay")).objects.link(o)
    return o


def sheet(rows, path, gap=6, quality=88):
    """Pictures (arrays, rows from the bottom) in rows, the first row on top."""
    hs = [max(a.shape[0] for a in r) for r in rows]
    W = max(sum(a.shape[1] + gap for a in r) - gap for r in rows)
    out = np.ones((sum(hs) + gap * (len(rows) - 1), W, 3), np.float32)
    y = out.shape[0]
    for r, h in zip(rows, hs):
        y -= h
        x = 0
        for a in r:
            out[y:y + a.shape[0], x:x + a.shape[1]] = a[..., :3]
            x += a.shape[1] + gap
        y -= gap
    rv.save(out, path, quality)


def clay():
    names = os.environ["GG_NAMES"].split()
    views = [tuple(float(x) for x in v.split(",")) for v in os.environ["GG_VIEWS"].split()]
    size = int(os.environ.get("GG_SIZE") or 420)
    box = [float(x) for x in os.environ.get("GG_BOX", "").split(",") if x]
    col = clear("v3_clay")
    objs = []
    for n in names:
        d = np.load(os.path.join(OUT, f"clay_{n}.npz"))
        o = solid("v3_clay_" + n, d["co"], d["faces"], d["no"], d["rgb"], col)
        o.location = rv.HOME
        objs.append(o)
    bpy.context.view_layer.update()
    together = os.environ.get("GG_TOGETHER")
    rows = []
    with studio(16) as cam:
        for grp in ([objs] if together else [[o] for o in objs]):
            show(grp)
            pts = rv.points(grp)
            if box:
                c, r = np.array(box[:3]) + np.array(rv.HOME), box[3]
                pts = np.array([c + r * np.array(k) for k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
            row = []
            for az, el, *roll in views:
                for o in grp:                                # a third number turns the thing over (degrees round x)
                    o.rotation_euler = (math.radians(roll[0]) if roll else 0, 0, 0)
                bpy.context.view_layer.update()
                pts = rv.points(grp) if not box else pts
                rv.frame(cam, pts, az=az, el=el, fov=20)
                row.append(rv.shoot(None, (size, size)))
            cols = int(os.environ.get("GG_COLS") or len(row))
            rows += [row[i:i + cols] for i in range(0, len(row), cols)]
    sheet(rows, os.path.join(OUT, os.environ["GG_OUT"] + ".jpg"))
    clear("v3_clay")
    print("CLAY", names, len(rows))


if os.environ.get("GG_RUN") == "clay":
    os.environ["GG_RUN"] = ""
    clay()
