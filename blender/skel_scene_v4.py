"""The three skeletons in the open scene, and their pictures.

    node live.mjs run skel_scene_v4.py GG_SKEL="pictures" GG_KINDS="a b c"     the maps written out as JPEG
    node live.mjs run skel_scene_v4.py GG_SKEL="place" GG_KINDS="a b c"        meshes, materials and rigs into review_v4_skel
    node live.mjs run skel_scene_v4.py GG_SKEL="sheet" GG_KINDS="a" GG_ONLY="whole head"
    node live.mjs run skel_scene_v4.py GG_SKEL="save"

skeleton_v4.py has made out/v4/skel/<kind>.npz before this. Only the collection review_v4_skel is written to.
"""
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
import stage_v3 as st  # noqa: E402

SKEL = os.path.join(HERE, "out", "v4", "skel")
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-models-v4", "skeletons"))
SIZE = dict(a=1.09, b=1.19, c=0.98)
NAMES = dict(a="guard", b="tall", c="small")


def col():
    return rv.coll("review_v4_skel")


def tris(Q):
    two = np.flatnonzero(Q[:, 3] != Q[:, 2])
    f = np.concatenate([np.arange(len(Q)), two])
    k = np.concatenate([np.tile([0, 1, 2], (len(Q), 1)), np.tile([0, 2, 3], (len(two), 1))])
    return Q[f[:, None], k], f, k


def image(name, a, colour):
    """A picture from rows that run down."""
    im = bpy.data.images.get(name)
    if im is not None and tuple(im.size) != (a.shape[1], a.shape[0]):
        bpy.data.images.remove(im)
        im = None
    if im is None:
        im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=False)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    p = np.ones((a.shape[0], a.shape[1], 4), np.float32)
    p[..., :3] = a[::-1].astype(np.float32) / 255
    im.pixels.foreach_set(p.ravel())
    im.update()
    return im


def pictures(kind):
    d = np.load(os.path.join(SKEL, kind + ".npz"))
    n = d["normal"].copy()
    n[..., 1] = 255 - n[..., 1]                              # the files' green points up the picture
    h = d["rough"].shape[0] // 2
    r = d["rough"].astype(np.float32).reshape(h, 2, h, 2, 2).mean((1, 3))
    r = np.stack([np.full(r.shape[:2], 255.0), r[..., 0], r[..., 1]], 2).round().astype(np.uint8)
    out = []
    for tag, a, q in (("colour", d["colour"], 90), ("normal", n, 93), ("rough", r, 88)):
        im = image(f"v4_skel_{kind}_{tag}", a, tag == "colour")
        im.file_format = "JPEG"
        path = os.path.join(SKEL, f"{kind}_{tag}.jpg")
        im.save(filepath=path, quality=q, save_copy=True) if "save_copy" in bpy.types.Image.bl_rna.functions["save"].parameters else im.save(filepath=path, quality=q)
        out.append((tag, os.path.getsize(path) // 1024))
        im.pack()
    print("PICTURES", kind, out, "KB")


def material(kind):
    nm = f"v4_skel_{kind}"
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t: nt.nodes.new("ShaderNode" + t)                                                       # noqa: E731
    o, b, c, n, r, nm_, sp = N("OutputMaterial"), N("BsdfPrincipled"), N("TexImage"), N("TexImage"), N("TexImage"), N("NormalMap"), N("SeparateColor")
    c.image, n.image, r.image = (bpy.data.images[f"v4_skel_{kind}_{t}"] for t in ("colour", "normal", "rough"))
    L = nt.links.new
    L(c.outputs[0], b.inputs["Base Color"]), L(n.outputs[0], nm_.inputs["Color"]), L(nm_.outputs[0], b.inputs["Normal"])
    L(r.outputs[0], sp.inputs[0]), L(sp.outputs[1], b.inputs["Roughness"]), L(sp.outputs[2], b.inputs["Metallic"]), L(b.outputs[0], o.inputs[0])
    return m


def spark():
    m = bpy.data.materials.get("v4_skel_sockets") or bpy.data.materials.new("v4_skel_sockets")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rv.lin("#120d0c"), 1)
    p.inputs["Roughness"].default_value = 0.95
    p.inputs["Specular IOR Level"].default_value = 0.1
    return m


def place(kind):
    d = np.load(os.path.join(SKEL, kind + ".npz"))
    rig0 = next(o for o in rv.shipped("skeleton__a") if o.type == "ARMATURE")
    c = col()
    for nm in (f"v4_skel_{kind}", f"v4_skel_{kind}_sockets", f"v4_skel_{kind}_rig"):
        o = bpy.data.objects.get(nm)
        if o:
            q = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if q.users == 0:
                (bpy.data.armatures if isinstance(q, bpy.types.Armature) else bpy.data.meshes).remove(q)
    rig = rig0.copy()
    rig.data = rig0.data.copy()
    rig.name = rig.data.name = f"v4_skel_{kind}_rig"
    rig.animation_data_clear()
    c.objects.link(rig)
    rig.parent = None
    s = rig0.matrix_world.to_scale().x * SIZE[kind]
    rig.matrix_world = Matrix.LocRotScale(rv.HOME, None, Vector((s, s, s)))
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    P = d["P"]
    for tag, m in (("", ~d["spark"]), ("_sockets", d["spark"])):
        Q, uv = d["Q"][m], d["uv"][m]
        use, inv = np.unique(Q, return_inverse=True)
        Q = inv.reshape(-1, 4)
        p = P[use]
        t = Q[:, 3] == Q[:, 2]
        k = np.sort(np.where(t[:, None], np.stack([Q[:, 0], Q[:, 1], Q[:, 2], -1 - np.arange(len(Q))], 1), Q), 1)
        assert (k[:, 1:] != k[:, :-1]).all(), "a face names a point twice"
        T, _, _ = tris(Q)
        ar = np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1)
        assert np.isfinite(p).all() and ar.min() > 1e-9, f"a face without area {ar.min()}"
        f = np.sort(Q, 1)
        assert len(np.unique(f, axis=0)) == len(f), "a face twice over"
        nm = f"v4_skel_{kind}{tag}"
        me = bpy.data.meshes.new(nm)
        size = np.where(t, 3, 4)
        on = np.ones(Q.shape, bool)
        on[t, 3] = False
        me.vertices.add(len(p))
        me.vertices.foreach_set("co", p.astype(np.float32).ravel())
        me.loops.add(int(size.sum()))
        me.loops.foreach_set("vertex_index", Q[on].astype(np.int32))
        me.polygons.add(len(Q))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(size)[:-1]]).astype(np.int32))
        me.update(calc_edges=True)
        if me.validate():
            raise RuntimeError(nm + ": the mesh had to be repaired")
        me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool))
        u = uv[on].astype(np.float32)
        u[:, 1] = 1 - u[:, 1]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", u.ravel())
        me.materials.append(spark() if tag else material(kind))
        o = bpy.data.objects.new(nm, me)
        c.objects.link(o)
        o.parent = rig
        W = d["W"][use]
        for j, b in enumerate(d["names"]):
            g = np.flatnonzero(W[:, j] > 0)
            if len(g):
                vg = o.vertex_groups.new(name=str(b))
                for w in np.unique(W[g, j]):
                    vg.add([int(i) for i in g[W[g, j] == w]], float(w), "REPLACE")
        o.modifiers.new("skin", "ARMATURE").object = rig
        print("PLACED", nm, "points", len(me.vertices), "triangles", rv.tris([o]), "bones", len(rig.data.bones))
    bpy.context.view_layer.update()


def clip(rig, name, f):
    act = next(a for a in bpy.data.actions if a.get("from") == "skeleton__a" and a.name.split(".")[0] == name)
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(f))
    bpy.context.view_layer.update()


def rest(*rigs):
    for r in rigs:
        if r.animation_data:
            r.animation_data.action = None
        for pb in r.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)


def alone(objs):
    """Only these, and the studio's two lamps. What was hidden before is put back at the end of the run."""
    on = set(objs)
    for o in bpy.data.objects:
        h = (o.name not in ("rv_key", "rv_fill")) if o.type == "LIGHT" else o not in on
        if o.type not in ("CAMERA", "ARMATURE", "EMPTY") and o.hide_render != h:
            o.hide_render = h


def cell(cam, objs, az, el, size, box=None, pts=None, fov=20):
    alone(objs)
    if box is not None:
        c, r = np.array(box[:3], float), box[3]
        pts = np.array([c + r * np.array(k) for k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
    rv.frame(cam, pts if pts is not None else rv.points(objs), az=az, el=el, fov=fov, aspect=size[0] / size[1])
    return rv.shoot(None, size)


def sheets(kind, only):
    now = [o for o in rv.shipped("skeleton__a") if o.type == "MESH"]
    rig0 = next(o for o in rv.shipped("skeleton__a") if o.type == "ARMATURE")
    rig = bpy.data.objects[f"v4_skel_{kind}_rig"]
    mine = [bpy.data.objects[f"v4_skel_{kind}{t}"] for t in ("", "_sockets")]
    s = rig.matrix_world.to_scale().x
    H = np.array(rv.HOME)
    at = lambda x, y, z, r: (*(H + s * np.array((x, y, z))), r * s)                                    # noqa: E731
    bone = lambda n, x, y, z, r: (*np.array(rig.matrix_world @ (rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() @ Vector((x, y, z)))), r * s)     # noqa: E731
    want = lambda n: not only or n in only                                                             # noqa: E731
    out = lambda n: os.path.join(PACK, f"{NAMES[kind]}_{n}.jpg")                                       # noqa: E731
    five = ((0, 4), (-35, 8), (90, 4), (180, 8), (-25, 55))
    try:
        with st.studio(24) as cam:
            if want("whole"):
                clip(rig0, "idle", 10), clip(rig, "idle", 10)
                full = (H[0], H[1], H[2] + 0.60, 0.66)
                st.sheet([[cell(cam, now, a, e, (420, 520), full) for a, e in five], [cell(cam, mine, a, e, (420, 520), full) for a, e in five]], out("beside_today"), quality=90)
            if want("head"):
                rest(rig)
                top = at(0, -0.01, 1.56, 0.42)
                v = ((0, 0), (-35, 4), (90, 0), (40, -12))
                rows = [[cell(cam, mine, a, e, (560, 560), top) for a, e in v]]
                clip(rig, "rise", 0)
                rest(rig)
                pb = rig.pose.bones["jaw"]
                pb.rotation_mode = "QUATERNION"
                from mathutils import Quaternion
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(22))
                bpy.context.view_layer.update()
                rows.append([cell(cam, mine, a, e, (560, 560), top) for a, e in v])
                st.sheet(rows, out("skull"), quality=90)
            if want("parts"):
                clip(rig, "idle", 10)
                h, hr, ft = bone("hand.l", 0.86, -0.01, 1.09, 0.19), bone("hand.r", -0.80, -0.01, 1.09, 0.22), bone("foot.l", 0.171, -0.04, 0.06, 0.20)
                ch, pe = bone("chest", 0, 0, 1.0, 0.30), bone("hips", 0, 0.02, 0.52, 0.24)
                st.sheet([[cell(cam, mine, 60, 8, (560, 560), h), cell(cam, mine, -60, 8, (560, 560), h), cell(cam, mine, -70, 8, (560, 560), hr), cell(cam, mine, 30, 25, (560, 560), ft), cell(cam, mine, 100, 10, (560, 560), ft)],
                          [cell(cam, mine, 0, 4, (560, 560), ch), cell(cam, mine, -45, 8, (560, 560), ch), cell(cam, mine, 180, 8, (560, 560), ch), cell(cam, mine, -20, 8, (560, 560), pe), cell(cam, mine, 160, 12, (560, 560), pe)]], out("hand_foot_ribs_pelvis"), quality=90)
            if want("clips"):
                rows = []
                for nm, fr in (("bundle", (0, 6, 12, 18)), ("rise", (4, 10, 15, 24)), ("idle", (0, 12, 26, 36)), ("shuffle", (0, 3, 6, 9)), ("rattle", (1, 6, 11, 20))):
                    row = []
                    for f in fr:
                        clip(rig, nm, f)
                        row.append(cell(cam, mine, -38, 8, (440, 440), (H[0], H[1] - 0.08, H[2] + 0.56, 0.68)))
                    rows.append(row)
                rows = [a + b for a, b in ((rows[0], rows[1]), (rows[2], rows[3]))] + [rows[4] + [cell(cam, mine, a, 10, (440, 440), (H[0], H[1] - 0.2, H[2] + 0.38, 0.56)) for f, a in ((0, 0), (0, 90), (0, 180), (0, -90)) if (clip(rig, "bundle", f) or True)]]
                st.sheet(rows, out("clips"), quality=88)
    finally:
        rest(rig, rig0)
    print("SHEETS", kind, only or "all")


def together():
    """The three in their row as the story has them, at its size and close."""
    H = np.array(rv.HOME)
    rigs = [bpy.data.objects[f"v4_skel_{k}_rig"] for k in "abc"]
    mine = [bpy.data.objects[f"v4_skel_{k}{t}"] for k in "abc" for t in ("", "_sockets")]
    now = [o for o in rv.shipped("skeleton__a") if o.type == "MESH"]
    rig0 = next(o for o in rv.shipped("skeleton__a") if o.type == "ARMATURE")
    was = [r.matrix_world.copy() for r in rigs]
    try:
        with st.studio(24) as cam:
            for r, x, turn, f in zip(rigs, (-0.95, 0, 0.95), (-25, -38, -32), (10, 26, 34)):
                clip(r, "idle", 10)
                r.matrix_world = Matrix.LocRotScale(rv.HOME + Vector((x, 0.05 * x, 0)), Matrix.Rotation(math.radians(turn), 3, "Z").to_quaternion(), r.matrix_world.to_scale())
            bpy.context.view_layer.update()
            box = np.array([H + (x, 0, z) for x in (-1.45, 1.45) for z in (0, 1.35)])
            big = cell(cam, mine, -18, 9, (1500, 760), pts=box)
            small = cell(cam, mine, -18, 9, (420, 213), pts=box)
            clip(rig0, "idle", 10)
            t0 = cell(cam, now, -18 - 32, 9, (213, 213), pts=np.array([H + (x, 0, z) for x in (-0.6, 0.6) for z in (0, 1.35)]))
            pad = np.ones((big.shape[0], 420, 3), np.float32) * rv.srgb(rv.PAPER)
            pad[40:40 + 213, :420] = small
            pad[400:400 + 213, 100:313] = t0
            st.sheet([[np.concatenate([big, pad], 1)]], os.path.join(PACK, "three_together.jpg"), quality=92)
    finally:
        rest(rig0, *rigs)
        for r, m in zip(rigs, was):
            r.matrix_world = m
    print("TOGETHER")


def save():
    tmp = [o.name for o in bpy.data.objects if o.name.startswith("v4_tmp_")] + [m.name for m in bpy.data.meshes if m.name.startswith("v4_tmp_")]
    if not tmp:
        bpy.ops.wm.save_mainfile()
        print("SAVED", bpy.data.filepath)
    else:
        bpy.data.libraries.write(os.path.join(HERE, "out", "v4", "skeletons.blend"), {col()}, fake_user=True)
        print("WROTE skeletons.blend; working meshes about:", tmp[:4])


if os.environ.get("GG_SKEL"):
    todo, kinds, only_ = os.environ["GG_SKEL"].split(), os.environ.get("GG_KINDS", "a b c").split(), os.environ.get("GG_ONLY", "").split()
    os.environ["GG_SKEL"] = os.environ["GG_ONLY"] = ""
    os.makedirs(PACK, exist_ok=True)
    hid = {o.name: (o.hide_render, o.hide_get()) for o in bpy.data.objects}
    try:
        for k_ in kinds:
            if "pictures" in todo:
                pictures(k_)
            if "place" in todo:
                place(k_)
            if "sheet" in todo:
                sheets(k_, only_)
        if "together" in todo:
            together()
        if "save" in todo:
            save()
    finally:
        for n_, (r_, _) in hid.items():
            o_ = bpy.data.objects.get(n_)
            if o_ and o_.hide_render != r_:
                o_.hide_render = r_
