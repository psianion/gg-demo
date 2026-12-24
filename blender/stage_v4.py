"""Pictures of v4 pieces and figures in the open scene, under review.py's page lights. Writes only to the collection
review_v4; what a picture has to change is put back after it."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import review as rv  # noqa: E402
import stage_v3 as st  # noqa: E402

V = Vector
OUT = os.path.join(HERE, "out", "v4")
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-models-v4"))
TOP = "review_v4"
studio = st.studio


def coll(name=TOP):
    return rv.coll(TOP) if name == TOP else rv.coll(name, rv.coll(TOP))


def clear(name):
    assert name.startswith("v4_")
    c = coll(name)
    for o in list(c.objects):
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            {bpy.types.Mesh: bpy.data.meshes, bpy.types.Armature: bpy.data.armatures}[type(d)].remove(d)
    return c


def show(objs):
    on = set(objs)
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE", "FONT", "SURFACE", "META"):
            h = o not in on
            if o.hide_render != h:
                o.hide_render = h
        elif o.type == "LIGHT":
            o.hide_render = o.name not in ("rv_key", "rv_fill")


def clay():
    m = bpy.data.materials.get("v4_clay")
    if m is None:
        m = bpy.data.materials.new("v4_clay")
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (0.50, 0.42, 0.36, 1)
        p.inputs["Roughness"].default_value = 0.55
    return m


def sound(Q, n):
    """Faces Blender can take: it goes down on a face that names a point twice, or one that is not there. A quad with
    two neighbouring corners in one point is turned until that pair comes last (a triangle); anything worse is refused."""
    Q = np.array(Q, np.int64).reshape(-1, 4)
    assert len(Q) and Q.min() >= 0 and Q.max() < n, "a face names a point that is not there"
    for _ in range(3):
        turn = (Q != np.roll(Q, -1, 1)).sum(1) == 3
        turn &= Q[:, 3] != Q[:, 2]
        Q[turn] = np.roll(Q[turn], 1, 1)
    k = np.sort(Q, 1)
    twice = (k[:, 1:] == k[:, :-1]).sum(1)
    bad = (twice > 1) | ((twice == 1) & (Q[:, 3] != Q[:, 2]))
    assert not bad.any(), f"{int(bad.sum())} faces are folded onto themselves"
    return Q


def mesh(name, P, Q, col, mat=None, uv=None, smooth=True, rgb=None):
    """Quads (a triangle repeats its last point) as an object."""
    Q = sound(Q, len(P))
    assert np.isfinite(np.asarray(P)).all(), name + ": a point is not a number"
    me = bpy.data.meshes.new(name)
    tri = Q[:, 3] == Q[:, 2]
    size = np.where(tri, 3, 4)
    start = np.concatenate([[0], np.cumsum(size)[:-1]])
    m = np.ones(Q.shape, bool)
    m[tri, 3] = False
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    me.loops.add(int(size.sum()))
    me.loops.foreach_set("vertex_index", Q[m].astype(np.int32))
    me.polygons.add(len(Q))
    me.polygons.foreach_set("loop_start", start.astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(len(Q), smooth))
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, np.float32)[m].ravel())
    if rgb is not None:
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.hstack([rgb, np.ones((len(rgb), 1))]).astype(np.float32).ravel())
    me.materials.append(mat or clay())
    o = bpy.data.objects.new(name, me)
    o.location = rv.HOME
    col.objects.link(o)
    return o


def look(objs, views, path, size=520, box=None, cols=None, samples=12, wire=False, fov=20, quality=88, paper=None):
    """A contact sheet of views (az, el); box: (x, y, z, half) in the figure's space to look at."""
    pts = rv.points(objs)
    if box:
        c, r = np.array(box[:3]) + np.array(rv.HOME), box[3]
        pts = np.array([c + r * np.array(k) for k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
    size = size if isinstance(size, tuple) else (size, size)
    row = []
    with studio(samples) as cam:
        show(objs)
        for az, el in views:
            rv.frame(cam, pts, az=az, el=el, fov=fov, aspect=size[0] / size[1])
            row.append(rv.shoot(None, size, paper or rv.PAPER))
    cols = cols or len(row)
    st.sheet([row[i:i + cols] for i in range(0, len(row), cols)], path, quality=quality)
