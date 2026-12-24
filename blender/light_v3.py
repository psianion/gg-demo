"""The light models in the open scene: the dense pieces thinned, laid out flat, and (after bake_v3.py) put on a copy of
the rig with their paint.

    node live.mjs run light_v3.py GG_RUN=thin GG_WHO=goblin
    node live.mjs run light_v3.py GG_RUN=dress GG_WHO=goblin
"""
import importlib
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import review as rv  # noqa: E402
import sdf_v3, hand_v3, looks_v3, face_v3  # noqa: E402,E401
import stage_v3 as st  # noqa: E402

for _m in (sdf_v3, hand_v3, looks_v3, face_v3, st):
    importlib.reload(_m)
V = Vector
OUT = st.OUT


def folk():
    import folk_v3
    return folk_v3


def model(who):
    for n in ("goblin_v3", "fighter_v3", "folk_v3", "players_v3" if who in ("p1", "p2", "p3", "p4") else who + "_v3"):
        importlib.reload(importlib.import_module(n))
    return folk().find(who)


def source(who, m):
    """The shipped figure: its rig, and its skins' weights written down for bake_v3."""
    if m.SLOT is None:
        return None
    src = rv.shipped(m.SLOT)
    rig = next(o for o in src if o.type == "ARMATURE")
    s = rig.matrix_world.to_scale().x
    co, rows, names = [], [], [b.name for b in rig.data.bones]
    at = {n: i for i, n in enumerate(names)}
    for o in src:
        if o.type != "MESH":
            continue
        gs = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            w = np.zeros(len(names), np.float32)
            if o.parent_type == "BONE":
                if o.parent_bone.startswith(("pouch", "rope")):
                    continue
                w[at[o.parent_bone]] = 1
            for g in v.groups:
                if gs.get(g.group) in at:
                    w[at[gs[g.group]]] = g.weight
            if w.sum() < 0.2:
                continue
            co.append((o.matrix_world @ v.co - rv.HOME) / s)
            rows.append(w / w.sum())
    np.savez(os.path.join(OUT, f"skin_{who}.npz"), co=np.array(co, np.float32), w=np.array(rows, np.float32), names=np.array(names))
    return rig


def decimate(me, target):
    """Collapse to a number of triangles, and keep it all triangles."""
    for _ in range(5):                                         # one pass stops early on a closed-up form
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        if n <= target * 1.02:
            break
        me = _collapse(me, target)
    return me


def _collapse(me, target):
    o = bpy.data.objects.new("v3_tmp", me)
    st.coll("v3_clay").objects.link(o)
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    md = o.modifiers.new("d", "DECIMATE")
    md.ratio = min(1.0, target / n)
    md.use_collapse_triangulate = True
    out = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def sight(meshes, free):
    """Take away what can never be seen: points that no ray from outside reaches (nor their neighbours')."""
    vs, fs, n = [], [], 0
    for me in meshes.values():
        vs += [v.co.copy() for v in me.vertices]
        fs += [[i + n for i in p.vertices] for p in me.polygons]
        n = len(vs)
    tree = BVHTree.FromPolygons(vs, fs)
    dirs = []
    for i in range(48):
        z = 1 - 2 * (i + 0.5) / 48
        a = i * 2.39996
        r = math.sqrt(1 - z * z)
        dirs.append(V((r * math.cos(a), r * math.sin(a), z)))
    for k, me in meshes.items():
        if k in free:
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.normal_update()
        seen = set()
        for v in bm.verts:
            p = v.co + v.normal * 0.004
            if any(d.dot(v.normal) > 0.05 and tree.ray_cast(p, d)[0] is None for d in dirs):
                seen.add(v)
        for _ in range(6):
            seen |= {e.other_vert(v) for v in list(seen) for e in v.link_edges}
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in seen], context="VERTS")
        n0 = len(me.polygons)
        bm.to_mesh(me)
        bm.free()
        print(k, "out of sight", n0 - len(me.polygons), "of", n0)


def charts(me, wide=52.0, limit=80.0):
    """Cut a piece into few flat-lying patches: grown from the broadest faces while they still face the patch's way,
    then the slivers given to the neighbour that suits them best. Each is laid flat along the way it faces."""
    import heapq
    n = len(me.polygons)
    no, ar = np.empty(n * 3, np.float32), np.empty(n, np.float32)
    me.polygons.foreach_get("normal", no)
    me.polygons.foreach_get("area", ar)
    no = no.reshape(-1, 3)
    edges, near = {}, [[] for _ in range(n)]
    for p in me.polygons:
        for e in p.edge_keys:
            edges.setdefault(e, []).append(p.index)
    for fs in edges.values():
        if len(fs) == 2:
            near[fs[0]].append(fs[1])
            near[fs[1]].append(fs[0])
    own, way = np.full(n, -1), []
    for f0 in np.argsort(-ar):
        if own[f0] >= 0:
            continue
        c = len(way)
        s0 = no[f0] * ar[f0]
        for g in near[f0]:
            if own[g] < 0:
                s0 = s0 + no[g] * ar[g]
        axis = s0 / (np.linalg.norm(s0) + 1e-12)
        tot = no[f0] * ar[f0]
        heap, own[f0] = [(0.0, int(g)) for g in near[f0]], c
        while heap:
            _, g = heapq.heappop(heap)
            if own[g] >= 0:
                continue
            k = float(no[g] @ axis)
            if k < math.cos(math.radians(wide)):
                continue
            own[g] = c
            tot = tot + no[g] * ar[g]
            axis = tot / (np.linalg.norm(tot) + 1e-12)
            for q in near[g]:
                if own[q] < 0:
                    heapq.heappush(heap, (1 - float(no[q] @ axis), int(q)))
        way.append(tot)
    way = np.array(way)
    whole = ar.sum()
    for _ in range(12):                                        # slivers go to a neighbour
        size = np.bincount(own, ar, len(way))
        moved = 0
        for c in np.argsort(size):
            if size[c] == 0 or size[c] > whole * 0.012:
                continue
            fs = np.flatnonzero(own == c)
            touch = {}
            for f in fs:
                for g in near[f]:
                    if own[g] != c:
                        touch[own[g]] = touch.get(own[g], 0) + 1
            best = None
            for d in touch:
                ax = way[d] / (np.linalg.norm(way[d]) + 1e-12)
                worst = float((no[fs] @ ax).min())
                if worst > math.cos(math.radians(limit)) and (best is None or worst > best[0]):
                    best = (worst, d)
            if best:
                own[fs] = best[1]
                way[best[1]] += way[c]
                size[best[1]] += size[c]
                size[c] = 0
                moved += 1
        if not moved:
            break
    return own, way


def layers(q):
    """Triangles of one patch laid flat: which layer each belongs to, so that no layer lies on top of itself (a lip
    curled in front of the cheek behind it)."""
    n = len(q)
    e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    den = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    cell = math.sqrt(max(np.median(np.abs(den)) / 2, 1e-12)) / 7
    cell = max(cell, float((q.max((0, 1)) - q.min((0, 1))).max()) / 1500, 1e-9)
    out, taken = np.zeros(n, int), [set()]
    for i in np.argsort(-np.abs(den)):
        if abs(den[i]) < 1e-14:
            continue
        lo, hi = np.floor(q[i].min(0) / cell).astype(int), np.ceil(q[i].max(0) / cell).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        x, y = x.ravel(), y.ravel()
        d = np.stack([x, y], 1) * cell - q[i, 0]
        u, v = (d[:, 0] * e2[i, 1] - d[:, 1] * e2[i, 0]) / den[i], (e1[i, 0] * d[:, 1] - e1[i, 1] * d[:, 0]) / den[i]
        k = (u > 0.02) & (v > 0.02) & (u + v < 0.98)
        mine = set(zip(x[k].tolist(), y[k].tolist()))
        for j in range(12):
            if j == len(taken):
                taken.append(set())
            if len(mine & taken[j]) <= 0.03 * len(mine):
                taken[j] |= mine
                out[i] = j
                break
    return out


def flat(o):
    """Lay one piece out: every patch seen from its own front, side by side (packed later)."""
    me = o.data
    own, way = charts(me)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    li = li.reshape(-1, 3)
    uv = np.zeros((len(li), 3, 2), np.float32)
    x, n = 0.0, 0
    for c in np.unique(own):
        fs = own == c
        ax = V(way[c]).normalized()
        up = V((0, 0, 1)) if abs(ax.z) < 0.9 else V((0, 1, 0))
        r = up.cross(ax).normalized()
        u = ax.cross(r)
        p = co[li[fs]]
        q = np.stack([p @ np.array(r), p @ np.array(u)], -1)
        ly = layers(q)
        for j in np.unique(ly):
            z = q[ly == j]
            z = z - z.min((0, 1))
            z[..., 0] += x
            x = z[..., 0].max() + 0.05
            uv[np.flatnonzero(fs)[ly == j]] = z
            n += 1
    me.uv_layers[0].data.foreach_set("uv", uv.ravel())
    return n


def thin(who):
    m = model(who)
    source(who, m)
    d = np.load(os.path.join(OUT, f"dense_{who}.npz"))
    names = [k[:-3] for k in d.files if k.endswith("/co")]
    st.clear("v3_clay")
    meshes = {}
    for k in names:
        me = bpy.data.meshes.new("v3_" + k)
        co, q = d[k + "/co"], d[k + "/q"]
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.ravel())
        me.loops.add(q.size)
        me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(len(q))
        me.polygons.foreach_set("loop_start", np.arange(0, q.size, q.shape[1], dtype=np.int32))
        me.update(calc_edges=True)
        meshes[k] = decimate(me, m.LIGHT[k][0] * 2.2)
    sight(meshes, m.OPEN)
    objs, cuts = [], {}
    for k in names:
        me = decimate(meshes[k], m.LIGHT[k][0])
        me.uv_layers.new(name="UVMap")
        o = bpy.data.objects.new("v3_" + k, me)
        st.coll("v3_clay").objects.link(o)
        cuts[k] = flat(o)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", uv)
        t = uv.reshape(-1, 3, 2)
        area = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum() / 2
        real = sum(p.area for p in me.polygons)
        uv *= math.sqrt(real / max(area, 1e-12)) * m.LIGHT[k][1]
        me.uv_layers[0].data.foreach_set("uv", uv)
        objs.append(o)
    # all in one square
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0022, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    out, total = {}, 0
    for k, o in zip(names, objs):
        me = o.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        tri = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", tri)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", uv)
        out[k + "/co"], out[k + "/tri"], out[k + "/uv"] = co.reshape(-1, 3), tri.reshape(-1, 3), uv.reshape(-1, 3, 2)
        total += len(tri) // 3 * (2 if k in m.MIRRORED else 1)
    np.savez(os.path.join(OUT, f"light_{who}.npz"), **out)
    st.clear("v3_clay")
    print("THIN", who, "triangles", total, {k: (len(out[k + "/tri"]), cuts[k]) for k in names})


def picture(name, a):
    """The texture as an image, written as a file and packed with the model's material."""
    p = os.path.join(OUT, name + ".png")
    im = bpy.data.images.get("v3_" + name)
    if im:
        bpy.data.images.remove(im)
    h, w = a.shape[:2]
    im = bpy.data.images.new("v3_" + name, w, h, alpha=False)
    b = np.ones((h, w, 4), np.float32)
    b[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(b.ravel())
    im.filepath_raw, im.file_format = p, "PNG"
    im.save()
    im.pack()
    rv.save(a, os.path.join(OUT, name + ".jpg"), 88)
    return im


def rig_with(who, m, col, rig0):
    """A copy of the shipped rig with the new bones."""
    import goblin_v2 as g2
    s = rig0.matrix_world.to_scale().x
    W = lambda p: V(p) * s + rv.HOME                                                          # noqa: E731
    new = {}
    for n, (par, h, t, up) in m.new_bones().items():
        new[n] = (par, W(h), W(t), up)
        if n.endswith(".l"):
            f = lambda p: (-p[0], p[1], p[2])                                                  # noqa: E731
            new[n[:-1] + "r"] = (par[:-1] + "r" if par.endswith(".l") else par, W(f(h)), W(f(t)), f(up))
    was = rig0.data.pose_position
    r = g2.rig_copy(rig0, f"v3_{who}_rig", col, new)
    rig0.data.pose_position = was
    r.data.pose_position = "POSE"
    for pb in r.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    r["figure"] = who
    return r


def glowing(who, mats):
    """What gives light itself (the staff's stone)."""
    im = next(n for n in mats[0].node_tree.nodes if n.type == "TEX_IMAGE").image
    x = st.material(f"rv3_{who}_glow", 0.4, 0.3, im)
    b = next(n for n in x.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    x.node_tree.links.new(next(n for n in x.node_tree.nodes if n.type == "TEX_IMAGE").outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.9
    return [x, x, x]


def lenses(who, m, s, col, rig):
    """Two thin glasses: almost nothing but a slanting light across each."""
    (x, y, z), r, turn = m.LENS
    co, tri, rgba = [], [], []
    for sg in (1, -1):
        R = np.array(((math.cos(turn), math.sin(turn), 0), (0, 0, 1)))                         # across, up
        n = len(co)
        ring = [(math.cos(t) * r, math.sin(t) * r) for t in np.arange(18) / 18 * 2 * math.pi]
        pts = [(0, 0)] + ring
        co += [np.array((x, y, z)) + a * R[0] + b * R[1] for a, b in pts]
        rgba += [(1, 1, 1, 0.015)] * len(pts)
        tri += [(n, n + 1 + i, n + 1 + (i + 1) % 18) for i in range(18)]
        for c0, w in ((-0.30, 0.13), (-0.02, 0.05)):                                           # the light: two slanting bars, the same way on both
            k, a = len(co), math.radians(58)
            u, v = np.array((math.cos(a), math.sin(a))), np.array((math.sin(a), -math.cos(a)))
            quad = [u * e * r * 0.86 * math.sqrt(max(0.05, 1 - (c * 1.02) ** 2)) + v * c * r for c in (c0 - w, c0 + w) for e in (-1, 1)]
            if sg < 0:
                quad = [np.array((-q[0], q[1])) for q in quad]
            co += [np.array((x, y - 0.0012, z)) + q[0] * R[0] + q[1] * R[1] for q in quad]
            rgba += [(1, 1, 1, 0.07)] * 4
            tri += [(k, k + 1, k + 3), (k, k + 3, k + 2)]
        for i in range(n, len(co)):
            co[i] = co[i] * np.array((sg, 1, 1))
    co = np.array(co, np.float32) * m.HEAD + m.HEAD_AT
    mt = bpy.data.materials.get(f"rv3_{who}_lens") or bpy.data.materials.new(f"rv3_{who}_lens")
    nt = mt.node_tree
    nt.nodes.clear()
    out, b, a = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfPrincipled", "VertexColor"))
    nt.links.new(a.outputs[0], b.inputs["Base Color"])
    nt.links.new(a.outputs[1], b.inputs["Alpha"])
    nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value = 0.08
    mt.surface_render_method = "BLENDED"
    o = st.solid(f"v3_{who}_lens", co * s, np.array(tri), None, None, col, mt)
    c = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.array(rgba, np.float32).ravel())
    o.visible_shadow = False
    g = o.vertex_groups.new(name="head")
    g.add(list(range(len(co))), 1.0, "REPLACE")
    rv.settle([o])
    o.modifiers.new("rig", "ARMATURE").object = rig
    return o


def rig_new(who, m, col):
    """A skeleton for a figure that has none."""
    a = bpy.data.armatures.new("v3_tmp_rig")
    r = bpy.data.objects.new("v3_tmp_rig", a)
    r.location = rv.HOME
    col.objects.link(r)
    bpy.context.view_layer.update()
    for x in bpy.context.selected_objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = r
    r.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (par, h, t) in m.rig_bones().items():
        e = a.edit_bones.new(n)
        e.head, e.tail = V(h), V(t)
        if par:
            e.parent = a.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    r.select_set(False)
    return r


def flip(n):
    return n.replace(".l", ".r") if ".l" in n else n


def stitch(name, names, m, d, L, s, col, rig, mats):
    """One object out of a figure's pieces, skinned to its rig."""
    co, tri, uv, no, mat, wt, n = [], [], [], [], [], {}, 0
    for k in names:
        for side in ((1, -1) if k in m.MIRRORED else (1,)):
            X = np.array((side, 1, 1), np.float32)
            t, u, nn = L[k + "/tri"], L[k + "/uv"], d[k + "/no"]
            if side < 0:
                t, u, nn = t[:, ::-1], u[:, ::-1], nn[:, ::-1]
            co.append(L[k + "/co"] * X)
            tri.append(t + n)
            uv.append(u)
            no.append(nn * X)
            mat += [{0.12: 1, 0.35: 2}.get(m.SHINE.get(k), 0)] * len(t)
            for i, b in enumerate(d[k + "/wn"]):
                b = str(b) if side > 0 else flip(str(b))
                w = d[k + "/w"][:, i]
                j = np.flatnonzero(w > 0.004)
                wt.setdefault(b, []).append((j + n, w[j]))
            n += len(co[-1])
    co, tri, uv, no = (np.concatenate(z) for z in (co, tri, uv, no))
    o = st.solid("v3_" + name, co * s, tri, None, None, col, mats[0])
    me = o.data
    lay = me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.normals_split_custom_set(no.reshape(-1, 3))
    me.materials.clear()
    for x in mats:
        me.materials.append(x)
    me.polygons.foreach_set("material_index", np.array(mat, np.int32))
    for b, rows in wt.items():
        g = o.vertex_groups.new(name=b)
        assert b in rig.data.bones, b
        for j, w in rows:
            for q in np.unique(np.round(w, 3)):
                g.add([int(z) for z in j[np.round(w, 3) == q]], float(q), "REPLACE")
    rv.settle([o])
    md = o.modifiers.new("rig", "ARMATURE")
    md.object = rig
    return o


def dress(who):
    m = model(who)
    col = st.clear("v3_" + who)
    d, L = np.load(os.path.join(OUT, f"paint_{who}.npz")), np.load(os.path.join(OUT, f"light_{who}.npz"))
    rig0 = next(o for o in rv.shipped(m.SLOT) if o.type == "ARMATURE") if m.SLOT else rig_new(who, m, col)
    s = rig0.matrix_world.to_scale().x
    rig = rig_with(who, m, col, rig0)
    if not m.SLOT:
        a = rig0.data
        bpy.data.objects.remove(rig0, do_unlink=True)
        bpy.data.armatures.remove(a)
    names = [k[:-3] for k in L.files if k.endswith("/co")]
    looks = [k for k in d.files if k.startswith("tex")]
    for l in looks:
        a_ = d[l]
        im = picture(who + l[3:], a_)
        mats = [st.material(f"rv3_{who}{l[3:]}{x}", r, sp, im) for x, r, sp in (("", 0.70, 0.22), ("_wet", 0.10, 0.5), ("_gloss", 0.34, 0.4))]
        if l == "tex":
            own = mats
    soft = getattr(m, "SOFT", ())
    apart = getattr(m, "APART", ())                            # what he carries is a thing of its own on the same rig
    objs = [stitch(who, [k for k in names if k not in apart and k not in soft], m, d, L, s, col, rig, own)] + [stitch(who + "_" + k, [k], m, d, L, s, col, rig, glowing(who, own) if k in getattr(m, "GLOW", ()) else own) for k in apart]
    if soft:
        o = stitch(who + "_soft", list(soft), m, d, L, s, col, rig, own)
        o.visible_shadow = False
        objs.append(o)
    if hasattr(m, "LENS"):
        objs.append(lenses(who, m, s, col, rig))
    sizes = {l: os.path.getsize(os.path.join(OUT, who + l[3:] + ".jpg")) // 1024 for l in looks}
    print("DRESSED", who, rv.tris(objs), "triangles", sum(len(o.data.vertices) for o in objs), "points", len(rig.data.bones), "bones; texture KB", sizes)


if os.environ.get("GG_RUN") in ("thin", "dress"):
    do, os.environ["GG_RUN"] = os.environ["GG_RUN"], ""
    {"thin": thin, "dress": dress}[do](os.environ["GG_WHO"])
