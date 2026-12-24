"""The proof pack of the three smooth figures: docs/2026-12-23-story-characters-proof-2/ (round 2).

    node live.mjs run proof_v3.py GG_RUN=proof GG_WHO=goblin GG_STEPS="whole face hands"
    node live.mjs run proof_v3.py GG_RUN=proof GG_WHO=goblin GG_STEPS=frame         (F2, F9 or F10)
    node live.mjs run proof_v3.py GG_RUN=proof GG_WHO= GG_STEPS=page

Today's model stands beside the new one: same camera, lights and paper. Today's is a copy too, so the shipped figures in
the scene are not posed or changed.
"""
import html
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
import pose_v3 as ps  # noqa: E402
import review as rv  # noqa: E402
import stage_v3 as st  # noqa: E402

for _m in (ps, st):
    importlib.reload(_m)
V = Vector
PACK, NOTES = st.PACK + "-2", os.path.join(st.OUT, "proof2.json")
ONE = st.PACK                                                 # round 1, only read
SLOT = dict(goblin="goblin__lp", fighter="party__fighter", gm=None)
STAND = dict(goblin=("idle_alive", 20), fighter=("idle", 12))
FRAME = dict(goblin="F2", fighter="F9", gm="F10")
N = 460


def folk():
    import folk_v3
    return folk_v3


def notes():
    return json.load(open(NOTES, encoding="utf8")) if os.path.exists(NOTES) else {}


def note(who, key, val):
    d = notes()
    d.setdefault(who, {})[key] = val
    json.dump(d, open(NOTES, "w", encoding="utf8"), indent=1)


# ---------------------------------------------------------------- today's figures, copied
def today(who):
    col = st.clear("v3_now")
    if who == "gm":
        import room_v2 as rm
        sp = rm.PEOPLE["dm"]
        back = rm.seat(sp["at"], sp["look_at"]).inverted()
        src = [o for o in rv.shipped("room__a") if o.type == "MESH" and (o.get("part") or "").startswith("dm_")]
        out = []
        for o in src:
            c = o.copy()
            c.parent = None
            col.objects.link(c)
            c.matrix_world = Matrix.Translation(rv.HOME) @ back @ Matrix.Translation(-V(rv.HOME)) @ o.matrix_world
            out.append(c)
        return out, None
    src = [o for o in rv.shipped(SLOT[who]) if o.type in ("ARMATURE", "MESH")]
    new = {}
    for o in src:
        c = o.copy()
        c.animation_data_clear()
        col.objects.link(c)
        new[o] = c
    for o, c in new.items():
        if o.parent in new:
            c.parent, c.parent_type, c.parent_bone = new[o.parent], o.parent_type, o.parent_bone
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        for md in c.modifiers:
            if md.type == "ARMATURE":
                md.object = new.get(md.object, md.object)
    rig = next(c for c in new.values() if c.type == "ARMATURE")
    ps.rest(rig)
    bpy.context.view_layer.update()
    return [c for c in new.values() if c.type == "MESH"], rig


# ---------------------------------------------------------------- things to hold
def rope(length, r):
    """Three strands laid together, straight, along x."""
    import looks_v3 as lk
    n, m = 90, 18
    a = np.arange(m) / m * 2 * np.pi
    co, col = [], []
    for i in range(n):
        x = (i / (n - 1) - 0.5) * length
        tw = np.cos(3 * (a + x / r * 0.75))
        q = r * (0.90 + 0.14 * tw)
        co.append(np.stack([np.full(m, x), np.cos(a) * q, np.sin(a) * q], 1))
        c = np.stack([lk.hexa("#8a6a3c")] * m) + (lk.hexa("#e6cf98") - lk.hexa("#8a6a3c")) * ((tw + 1) / 2)[:, None]
        col.append(c)
    f = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)]
    c = np.concatenate(col)
    return np.concatenate(co), np.array(f)[:, ::-1], np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def bar(length, r, colour="#8c5429", seg=20):
    a = np.arange(seg) / seg * 2 * np.pi
    co = np.concatenate([np.stack([np.full(seg, x), np.cos(a) * r, np.sin(a) * r], 1) for x in (-length / 2, length / 2)] + [np.array([[-length / 2, 0, 0], [length / 2, 0, 0]])])
    f = [[j, (j + 1) % seg, seg + (j + 1) % seg, seg + j] for j in range(seg)]
    f += [[2 * seg, (j + 1) % seg, j, j] for j in range(seg)] + [[2 * seg + 1, seg + j, seg + (j + 1) % seg, seg + (j + 1) % seg] for j in range(seg)]
    return co, np.array(f[:seg])[:, ::-1], np.tile(np.array(rv.lin(colour)), (len(co), 1))


def mug(r, tall):
    """The table's green mug, faceted like the rest of the world. Its axis is x here."""
    seg = 12
    a = (np.arange(seg) + 0.5) / seg * 2 * np.pi
    prof = [(0, 0.0), (0, 0.90), (0.10, 1.0), (0.26, 1.0), (0.40, 1.0), (0.94, 1.0), (1.0, 0.97), (1.0, 0.86), (0.80, 0.84), (0.80, 0.0)]
    cols = ["#3d6a45", "#4f8a55", "#4f8a55", "#e9dcc0", "#e9dcc0", "#4f8a55", "#7db07a", "#7db07a", "#4a2a18", "#5a3420"]
    co, f, c = [], [], []
    for i in range(len(prof) - 1):
        k = len(co)
        for x, q in prof[i:i + 2]:
            co += [((x - 0.5) * tall, math.cos(t) * r * q, math.sin(t) * r * q) for t in a]
        f += [[k + j, k + (j + 1) % seg, k + seg + (j + 1) % seg, k + seg + j] for j in range(seg)]
        c += [rv.lin(cols[i])] * (2 * seg)
    return np.array(co), np.array(f)[:, ::-1], np.array(c)


def prop(name, parts, M, flat=False):
    co, f, rgb = parts
    o = st.solid("v3_prop_" + name, co, f, None, rgb, st.coll("v3_props"), st.material("rv3_prop", 0.7, 0.2))
    if flat:
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool))
    o.matrix_world = M
    return o


def in_fist(rig, s, out=0.0):
    """The middle of a closed hand, the line through it (from the little finger to the thumb's side), and out of the palm."""
    J = lambda n, t=False: rig.matrix_world @ (rig.pose.bones[n + "." + s].tail if t else rig.pose.bones[n + "." + s].head)            # noqa: E731
    ring = [J("index.1"), J("little.1"), J("index.2"), J("little.2"), J("index.3"), J("little.3"), J("index.3", True), J("little.3", True)]
    c = sum(ring, V()) / 8
    x = ((J("index.1") - J("little.1")).normalized() + (J("index.2") - J("little.2")).normalized() * 1.5).normalized()
    z = (J("middle.2") - c)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    return Matrix.Translation(c + z * out) @ R.to_4x4()


# ---------------------------------------------------------------- pictures
cube = lambda c, r: np.array([np.array(c) + r * np.array(k) for k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])          # noqa: E731


def snap(cam, objs, pts, az, el, path, fill=0.93, size=None):
    bpy.context.view_layer.update()
    st.show(objs)
    size = size or (N, N)
    rv.frame(cam, pts, az=az, el=el, fov=20, fill=fill, aspect=size[0] / size[1])
    return rv.shoot(os.path.join(PACK, path), size, quality=91)


def figure(who):
    """The figure and its rig; what he carries is found by gear()."""
    return bpy.data.objects["v3_" + who], bpy.data.objects[f"v3_{who}_rig"]


def gear(who):
    return [bpy.data.objects["v3_fighter_axe"]] if who == "fighter" else []


def person(who):
    """The figure with everything that belongs to it (hair, glasses), without what he carries."""
    return [x for x in bpy.data.collections["v3_" + who].objects if x.type == "MESH" and not x.name.endswith("_axe")]


def stand(who, rig, rig0):
    if who in STAND:
        ps.strike([r for r in (rig, rig0) if r], STAND[who][0], SLOT[who], STAND[who][1])
        ps.grip(rig, "relaxed")
        if who == "fighter":
            ps.grip(rig, HOLD["fighter"], "r")
    else:
        ps.rest(rig)
        ps.grip(rig, "relaxed")
    bpy.context.view_layer.update()


HOLD = dict(goblin=dict(f=(60, 78, 44), more=(0, 1, 2, 4), close=0.75, t=(14, 26, 34), across=46), fighter=dict(f=(56, 72, 44), more=(0, 1, 2, 4), close=0.75, t=(10, 24, 30), across=48),
            gm=dict(f=(42, 30, 24), more=(0, 0, 1, 2), close=0.80, t=(0, 0, 0), across=0))


def whole(who, cam):
    o, rig = figure(who)
    now, rig0 = today(who)
    stand(who, rig, rig0)
    if rig0:
        for x in now:                                          # the rope he has only when he hauls is not part of him
            x.hide_render = False
    new = person(who) + gear(who)
    pts = np.concatenate([rv.points(new), rv.points(now)])
    rows = []
    for lab, az, el in (("front", 0, 5), ("three-quarter", -35, 7), ("side", -90, 4), ("back", 180, 7), ("from above", -30, 48)):
        r = {"label": lab}
        for side, objs in (("today", now), ("new", new)):
            f = f"pictures/{who}_whole_{lab.replace(' ', '_')}_{side}.jpg"
            snap(cam, objs, pts, az, el, f, 0.95, (N, 560) if who != "gm" else (N, N))
            r[side] = f
        rows.append(r)
    note(who, "whole", rows)
    note(who, "tris", [rv.tris(now), rv.tris(new)])
    ps.rest(rig)


FACE = dict(goblin=((0, -0.06, 0.180), 0.185), fighter=((0, -0.030, 0.118), 0.150), gm=((0, -0.035, 0.082), 0.135))
OPEN = dict(goblin=17, fighter=19, gm=17)
SHUT = dict(goblin=40, fighter=47, gm=48)                    # where the upper lid meets the lower one, in degrees


def face(who, cam):
    o, rig = figure(who)
    now, rig0 = today(who)
    ps.rest(rig)
    bpy.context.view_layer.update()
    h = np.array(rig.matrix_world @ rig.pose.bones["head"].head) + np.array(FACE[who][0])
    p = cube(h, FACE[who][1])
    rows = []
    for lab, kw in (("at rest", {}), ("blinking", dict(blink=1)), ("mouth open", dict(jaw=OPEN[who], brow=5))):
        ps.face(rig, shut=SHUT[who], axis=tuple(float(q) for q in folk().find(who).EYE.R[0]), **kw)
        for vn, az, el in (("front", 0, 3), ("three-quarter", -35, 3), ("profile", -90, 3)) + ((("back", 180, 5), ("from above", -25, 50)) if lab == "at rest" else ()):
            r = {"label": f"{lab}, {vn}"}
            f = f"pictures/{who}_face_{lab.replace(' ', '_')}_{vn.replace(' ', '_')}"
            if lab == "at rest":
                r["today"] = f + "_today.jpg"
                snap(cam, now, p if vn not in ("back", "from above") else cube(h, FACE[who][1] * 1.55), az, el, r["today"])
            r["new"] = f + "_new.jpg"
            snap(cam, person(who), p if vn not in ("back", "from above") else cube(h, FACE[who][1] * 1.55), az, el, r["new"])
            rows.append(r)
    ps.rest(rig)
    note(who, "face", rows)


def turned(objs, deg):
    """Turn whole objects over about the line through the studio's middle, so the light falls on a palm."""
    M = Matrix.Translation(rv.HOME) @ Matrix.Rotation(math.radians(deg), 4, "Y" if deg else "X") @ Matrix.Translation(-V(rv.HOME))
    for x in objs:
        x.matrix_world = M @ x.matrix_world
    bpy.context.view_layer.update()


def hands(who, cam):
    st.clear("v3_props")
    o, rig = figure(who)
    now, rig0 = today(who)
    k = {"goblin": 0.112, "fighter": 0.150, "gm": 0.088}[who]
    rows = []
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps.rest(rig)
        bpy.context.view_layer.update()
        W = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n + "." + s].head)            # noqa: E731,B023
        c = (W("middle.1") * 1.2 + W("hand") * 0.3 + W("middle.3") * 0.5) / 2.0
        old = c
        if who == "gm":                                          # today's hand is a ball at the arm's end: frame that
            a = rv.points([x for x in now if "hand" in (x.get("part") or "")])
            old = a[a[:, 0] * sg > rv.HOME.x * sg].mean(0)
        side = "left" if s == "l" else "right"
        look = {"goblin": 0, "fighter": 0, "gm": 0}[who]
        for lab, g, az, el, over in (("back", "open", look, 78, 0), ("palm", "open", look, 78, 180), ("relaxed", "relaxed", -28 * sg if who != "gm" else 35 * sg, 24, 0), ("from the fingertips", "relaxed", 82 * sg if who != "gm" else 0, 12, 0)):
            ps.grip(rig, g)
            r = {"label": f"{side}, {lab}"}
            f = f"pictures/{who}_hand_{side}_{lab.replace(' ', '_')}"
            R = Matrix.Translation(rv.HOME) @ Matrix.Rotation(math.radians(over), 4, "Y") @ Matrix.Translation(-V(rv.HOME))
            if over:
                rig.matrix_world, o.matrix_world = R @ rig.matrix_world, R @ o.matrix_world
                t0 = [(x, x.matrix_world.copy()) for x in now + ([rig0] if rig0 else [])]
                for x, m in t0:
                    if x.parent is None or x.parent not in [y for y, _ in t0]:
                        x.matrix_world = R @ m
            for kind, objs, mid in (("today", now, old), ("new", [o], c)):
                r[kind] = f"{f}_{kind}.jpg"
                snap(cam, objs, cube(np.array(R @ V(mid)), k), az, el, r[kind])
            if over:
                Ri = R.inverted()
                rig.matrix_world, o.matrix_world = Ri @ rig.matrix_world, Ri @ o.matrix_world
                for x, m in t0:
                    if x.parent is None or x.parent not in [y for y, _ in t0]:
                        x.matrix_world = m
            rows.append(r)
        # ---- closed on something
        ps.grip(rig, HOLD[who], s)
        bpy.context.view_layer.update()
        objs = person(who)
        if who == "goblin":
            objs.append(prop("rope_" + s, rope(0.42, 0.0150), in_fist(rig, s)))
        elif who == "fighter" and s == "l":
            objs.append(prop("haft_" + s, bar(0.52, 0.0185), in_fist(rig, s)))
        elif who == "fighter":
            objs += gear(who)
        elif who == "gm":
            import gm_v3
            ax = tuple(gm_v3.HAND_R[0] * np.array((sg, 1, 1)))
            for b, d in (("lowerarm.", 20), ("wrist.", 24), ("hand.", 26)):
                ps.turn(rig, b + s, ax, -d * sg)
            bpy.context.view_layer.update()
            # round a mug: the thumb goes down the near side of it, the fingers round the far one
            ps.aim(rig, [f"thumb.{k_}.{s}" for k_ in (1, 2, 3)], ((0.12, -0.14, -0.36), (0.13, -0.03, -0.30), (0.26, 0.02, -0.16)), gm_v3.HAND_R, sg < 0)
            bpy.context.view_layer.update()
            pb = rig.pose.bones["hand." + s]
            D = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
            X = lambda q: V(np.asarray(q) @ gm_v3.HAND_R * np.array((sg, 1, 1)))                # noqa: E731,B023
            at = V(np.asarray(gm_v3.WRIST) * np.array((sg, 1, 1))) + X((0.845, -0.01, -0.520)) * gm_v3.HAND
            up = (D.to_3x3() @ X((0, -1, 0))).normalized()
            side_ = (D.to_3x3() @ X((1, 0, 0))).normalized()
            M = Matrix.Translation(D @ at) @ Matrix((up, side_, up.cross(side_))).transposed().to_4x4()
            objs.append(prop("mug_" + s, mug(0.0262, 0.074), M, True))
        bpy.context.view_layer.update()
        c2 = np.array(in_fist(rig, s).translation) if who != "gm" else np.array(M.translation)
        for lab, az, el in (("closed on it, from the thumb", -20 * sg if who != "gm" else 50 * sg, 12), ("closed on it, from the fingers", 62 * sg if who != "gm" else -12 * sg, 16)):
            f = f"pictures/{who}_hand_{side}_{'thumb' if 'thumb' in lab else 'fingers'}_new.jpg"
            snap(cam, objs, cube(c2, k * 0.95), az, el, f)
            rows.append({"label": f"{side}, {lab}", "new": f})
        for b in ("lowerarm.", "wrist.", "hand."):
            rig.pose.bones[b + s].matrix_basis = Matrix.Identity(4)
    ps.rest(rig)
    note(who, "hands", rows)


# ---------------------------------------------------------------- at story size
def frames(who, cam, looks):
    """The earlier pass's own staging (frames_v2) with our figure in it. The other people in the picture are today's."""
    import frames_v2 as fr
    fid = FRAME[who]
    o, rig = figure(who)
    keep = {k: getattr(fr, k) for k in ("figures", "room", "OUT")}
    fr.OUT = os.path.join(PACK, "pictures")

    def skins(stage, d, f):
        if not stage.new:
            return keep["figures"](stage, d, f)
        n = 0
        for x in d["skins"]:
            ch = x["chain"]
            if "goblin" in ch:
                if who == "goblin":
                    r, _ = fr.stand_rig(stage, [rig] + person(who), "goblin__lp", x)
                    ps.grip(r, "relaxed")
                    ps.face(r, brow=4)
                else:
                    _, os_ = fr.stand_rig(stage, list(rv.shipped("goblin__lp")), "goblin__lp", x)
            elif "skeleton" in ch:
                kind = ("guard", "tall", "small")[n % 3]
                n += 1
                fr.stand_rig(stage, [fr.ours(f"skeleton_{kind}_rig"), fr.ours("skeleton_" + kind)], "skeleton__a", x)
            elif "party__" in ch:
                w = next(w for w in ("bard", "fighter", "monk", "warlock") if "party__" + w in ch)
                if w == who:
                    r, _ = fr.stand_rig(stage, [rig] + person(who) + gear(who), "party__" + w, x)
                    ps.grip(r, "relaxed", "l")
                    ps.grip(r, HOLD["fighter"], "r")
                else:
                    fr.stand_rig(stage, rv.shipped("party__" + w), "party__" + w, x)

    def table(stage, d, f):
        keep["room"](stage, d, f)
        if not stage.new:
            return
        import room_v2 as rm
        parts = {fr.norm(x.name.replace("now_room_", "")): x for x in rv.shipped("room__a") if x.type == "MESH"}
        for x in list(stage.c.objects):
            if x.name.startswith(tuple("v2_room_" + p for p in ("dm", "p1", "p2", "p3", "p4"))):
                bpy.data.objects.remove(x, do_unlink=True)
        for m in d["meshes"]:
            if m["name"][:3] in ("p1_", "p2_", "p3_", "p4_") and "sheet" not in m["name"]:
                x = parts.get(fr.norm(m["name"]))
                if x is not None:
                    c = stage.put(x, Matrix.Identity(4), wx=False)
                    c.matrix_world = fr.AT @ fr.mat(m["m"])
        sp = rm.PEOPLE["dm"]
        S = rm.seat(sp["at"], sp["look_at"])
        rest = Matrix.Translation(V((sp["at"][0], sp["at"][1], 0))) @ fr.Quaternion((0.47788530588150024, 0, 0, 0.8784222602844238)).to_matrix().to_4x4()
        find = lambda key, head: next((m for m in d["meshes"] if key in m["chain"] and (head or "headpivot" not in m["chain"]) and m["name"] == ""), None)            # noqa: E731
        eb, eh = find("/dm/Line", False), find("dm_headpivot/", True)
        Mb = fr.mat(eb["m"]) @ rest.inverted() if eb else Matrix.Identity(4)
        Mh = fr.mat(eh["m"]) @ (rest @ Matrix.Translation(V((0, -0.005, 0.95)))).inverted() if eh else Mb
        r, gs = rig.copy(), [x.copy() for x in person(who)]
        for x in [r] + gs:
            x.animation_data_clear()
            stage.c.objects.link(x)
            x.parent = None
            x.hide_render = False
        for g in gs:
            for md in g.modifiers:
                md.object = r
        ps.rest(r)
        for x in [r] + gs:
            x.matrix_world = fr.AT @ Mb @ S
        bpy.context.view_layer.update()
        D = (Mb @ S).inverted() @ Mh @ S
        r.pose.bones["head"].matrix = D @ r.data.bones["head"].matrix_local
        ps.grip(r, "flat")
        ps.grip(r, "relaxed", "r", f=(8, 16, 10))
        bpy.context.view_layer.update()

    try:
        fr.figures, fr.room = skins, table
        out = notes().get(who, {}).get("frames", {})
        fr.shot(fid, "now", 1600)
        out["today"] = f"pictures/{fid}_now.jpg"
        for l in looks:
            was = [x.material for x in o.material_slots]
            if l:
                for i, x in enumerate(("", "_wet", "_gloss")):
                    o.data.materials[i] = bpy.data.materials[f"rv3_{who}_{l}{x}"]
            fr.shot(fid, "new", 1600)
            for i, m in enumerate(was):
                o.data.materials[i] = m
            f = f"pictures/{fid}_{l or 'smooth'}.jpg"
            os.replace(os.path.join(PACK, "pictures", fid + "_new.jpg"), os.path.join(PACK, f))
            out[l or "new"] = f
    finally:
        for k, v in keep.items():
            setattr(fr, k, v)
    note(who, "frames", out)


CROP = dict(goblin=(0.35, 0.50, 0.21, 0.30), fighter=(0.43, 0.10, 0.24, 0.50), gm=(0.0, 0.0, 0.42, 0.92))       # left, from the top, wide, tall


def crops(who):
    d = notes()[who]["frames"]
    out = {}
    for k, f in d.items():
        a = rv.load(os.path.join(PACK, f))[..., :3]
        h, w = a.shape[:2]
        x, y, cw, ch = CROP[who]
        b = a[int(h * (1 - y - ch)):int(h * (1 - y)), int(w * x):int(w * (x + cw))]
        out[k] = f.replace(".jpg", "_close.jpg")
        rv.save(b, os.path.join(PACK, out[k]), 93)
    note(who, "crops", out)


def sheets(who):
    d = notes()[who]
    c = 172

    def tile(f):
        if f is None:
            a = np.ones((c, c, 3), np.float32) * rv.srgb(rv.PAPER)
            rv.write(a, "none today", 40, c // 2, 13, (0.5, 0.5, 0.5))
            return a
        a = rv.load(os.path.join(PACK, f))[..., :3]
        h, w = a.shape[:2]
        z = c / max(h, w)
        a = rv.shrink(a, int(h * 0 + w * z), int(h * z))
        b = np.ones((c, c, 3), np.float32) * rv.srgb(rv.PAPER)
        y, x = (c - a.shape[0]) // 2, (c - a.shape[1]) // 2
        b[y:y + a.shape[0], x:x + a.shape[1]] = a
        return b

    rows = []
    for key, per in (("whole", 5), ("face", 5), ("hands", 6)):
        its = d.get(key, [])
        cut = [its[i:i + per] for i in range(0, len(its), per)] if key != "face" else [its[:5], its[5:]]
        for some in cut:
            r = []
            for e in some:
                p = [tile(e["today"])] if "today" in e else []
                p.append(tile(e["new"]))
                b = np.concatenate([q if j == 0 else np.concatenate([np.ones((c, 3, 3), np.float32), q], 1) for j, q in enumerate(p)], 1)
                cap = np.ones((22, b.shape[1], 3), np.float32)
                rv.write(cap, e["label"] + (": today, new" if "today" in e else ": new"), 2, 6, 11)
                r.append(np.concatenate([b, cap], 0))
            rows.append(r)
    st.sheet(rows, os.path.join(PACK, "sheets", who + ".jpg"), 10, 87)


def frame_sheet():
    d = notes()
    rows = []
    for who in ("goblin", "fighter", "gm"):
        if "crops" not in d.get(who, {}):
            continue
        for key in ("frames", "crops"):
            r = []
            ks = [k for k in ("today", "new", "rust") if k in d[who][key]]
            for k in ks:
                a = rv.load(os.path.join(PACK, d[who][key][k]))[..., :3]
                w = 640
                h = int(a.shape[0] * w / a.shape[1])
                a = rv.shrink(a, w, h) if a.shape[1] > w else a
                cap = np.ones((24, a.shape[1], 3), np.float32)
                rv.write(cap, {"goblin": "F2", "fighter": "F9", "gm": "F10"}[who] + " " + {"today": "today", "new": "the new figure", "rust": "the rust hood"}[k] + ("" if key == "frames" else ", close, not enlarged"), 2, 7, 15)
                r.append(np.concatenate([a, cap], 0))
            rows.append(r)
    st.sheet(rows, os.path.join(PACK, "sheets", "frames.jpg"), 10, 88)


FAULTS = (                                                   # what the full check found in round 1, view by view
    ("Goblin: hood and face", [("goblin", "whole_front"), ("goblin", "face_at_rest_front"), ("goblin", "face_at_rest_three-quarter"), ("goblin", "face_at_rest_profile"), ("goblin", "face_mouth_open_front")]),
    ("Goblin: ears, cuffs, feet; fighter: the whole side", [("goblin", "whole_side"), ("goblin", "whole_three-quarter"), ("goblin", "hand_left_fingers"), ("fighter", "whole_front"), ("fighter", "whole_side")]),
    ("Fighter: profile, jaw, neck, ears", [("fighter", "face_at_rest_profile"), ("fighter", "face_blinking_profile"), ("fighter", "face_mouth_open_profile"), ("fighter", "face_at_rest_three-quarter"), ("fighter", "face_mouth_open_front")]),
    ("Fighter: cuffs, the hand on the haft, creases", [("fighter", "hand_left_fingers"), ("fighter", "hand_right_fingers"), ("fighter", "hand_right_thumb"), ("fighter", "hand_left_palm"), ("fighter", "hand_left_back")]),
    ("GM: profile, sideburn, teeth, shadow patches", [("gm", "face_at_rest_profile"), ("gm", "face_blinking_profile"), ("gm", "face_at_rest_front"), ("gm", "face_mouth_open_front"), ("gm", "face_mouth_open_three-quarter")]),
    ("GM: from behind, creases, nails", [("gm", "whole_back"), ("gm", "hand_left_back"), ("gm", "hand_left_palm"), ("gm", "hand_left_fingers"), ("gm", "hand_right_relaxed")]))


def rounds():
    """Round 1 beside round 2, same view, for everything that was at fault."""
    rows, c = [], 184
    def fit(p):
        a = rv.load(p)[..., :3]
        h, w = a.shape[:2]
        z = c / max(h, w)
        a = rv.shrink(a, int(w * z), int(h * z))
        b = np.ones((c, c, 3), np.float32) * rv.srgb(rv.PAPER)
        y, x = (c - a.shape[0]) // 2, (c - a.shape[1]) // 2
        b[y:y + a.shape[0], x:x + a.shape[1]] = a
        return b
    listed = []
    for title, its in FAULTS:
        head = np.ones((26, 1900, 3), np.float32)
        rv.write(head, title + "  (round 1, round 2)", 2, 7, 15)
        rows.append([head])
        r = []
        for who, v in its:
            f = f"pictures/{who}_{v}_new.jpg"
            r.append(np.concatenate([fit(os.path.join(ONE, f)), np.ones((c, 3, 3), np.float32), fit(os.path.join(PACK, f))], 1))
            listed.append([title, who, v, f])
        rows.append(r)
    a, b = (rv.load(os.path.join(p, "pictures", "F10_smooth_close.jpg"))[..., :3] for p in (ONE, PACK))
    head = np.ones((26, 1900, 3), np.float32)
    rv.write(head, "GM: as F10 shows him  (round 1, round 2)", 2, 7, 15)
    rows += [[head], [rv.shrink(x, 560, int(x.shape[0] * 560 / x.shape[1])) for x in (a, b)]]
    st.sheet(rows, os.path.join(PACK, "sheets", "round1_round2.jpg"), 8, 87)
    note("rounds", "list", listed)


TITLE = dict(goblin="The goblin", fighter="The fighter", gm="The GM")
BUDGET = dict(goblin=20000, fighter=16000, gm=10000)


def page():
    d = notes()
    say = json.load(open(os.path.join(st.OUT, "say.json"), encoding="utf8")) if os.path.exists(os.path.join(st.OUT, "say.json")) else {}
    e_ = html.escape
    css = """body{margin:0;background:#fff;color:#222;font:16px/1.5 system-ui,sans-serif}main{max-width:1400px;margin:0 auto;padding:28px 24px 80px}h1{font-size:30px;margin:0 0 6px}
h2{font-size:25px;margin:56px 0 6px;padding-top:14px;border-top:1px solid #ddd}h3{font-size:18px;margin:28px 0 6px}p{margin:4px 0 10px;max-width:86ch}nav a{margin-right:16px;color:#1f5a34}
.row{display:flex;gap:10px 18px;flex-wrap:wrap}.pair{display:flex;gap:4px}figure{margin:0 0 8px}figure img{display:block;max-width:100%;height:auto}figcaption{font-size:13px;color:#555;padding:3px 0}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:10px}table{border-collapse:collapse;margin:8px 0 14px}td,th{border:1px solid #ddd;padding:5px 12px;text-align:left}li{margin:3px 0;max-width:86ch}"""
    o = [f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Characters, smooth and painted: round 2</title><style>{css}</style><main>",
         "<h1>Characters, smooth and painted: round 2</h1><p>The goblin with his old hood and his old face, and the fighter and the GM with the faults of round 1 worked on. In each pair today's model is on the left and the new one on the right, with the same camera, lights and paper. Nothing here is on the website.</p><nav><a href=#rounds>Round 1 beside round 2</a>",
         *[f"<a href=#{w}>{TITLE[w]}</a>" for w in TITLE if w in d], "</nav>"]
    if say.get("top"):
        o.append(f"<p>{e_(say['top'])}</p>")
    img = lambda f, a, w: f"<a href='{f}'><img loading=lazy src='{f}' alt='{e_(a)}' width={w}></a>"                    # noqa: E731
    if "rounds" in d:
        o.append("<h2 id=rounds>Round 1 beside round 2</h2><p>Every view that was at fault. Left round 1, right round 2.</p>")
        last = None
        for title, w, v, f in d["rounds"]["list"]:
            if title != last:
                o.append(("</div>" if last else "") + f"<h3>{e_(title)}</h3><div class=row>")
                last = title
            o.append(f"<figure><div class=pair>{img('../2026-12-23-story-characters-proof/' + f, 'round 1 ' + v, 240)}{img(f, 'round 2 ' + v, 240)}</div><figcaption>{e_(TITLE[w] + ', ' + v.replace('_', ' '))}</figcaption></figure>")
        o.append("</div>")
    if os.path.exists(os.path.join(PACK, "sheets", "texture_512.jpg")):
        o.append(f"<h2>Textures: 1024 beside 512</h2><p>{e_(say.get('texture', ''))}</p>" + img("sheets/texture_512.jpg", "1024 and 512", 1300))
    for w in TITLE:
        if w not in d:
            continue
        x = d[w]
        o.append(f"<h2 id={w}>{TITLE[w]}</h2>")
        if say.get(w):
            o.append(f"<p><b>Honestly:</b> {e_(say[w])}</p>")
        if "tris" in x:
            z = x.get("size", {})
            o.append(f"<table><tr><th></th><th>Today</th><th>New</th><th>Budget</th></tr><tr><td>Triangles</td><td>{x['tris'][0]:,}</td><td>{x['tris'][1]:,}</td><td>{BUDGET[w]:,}</td></tr><tr><td>Colour texture</td><td>none</td><td>{z.get('px', '')} px in these pictures</td><td>1024 px</td></tr>"
                     f"<tr><td>File, as round 1 weighed it</td><td>{z.get('old', '')}</td><td>{z.get('glb', '')} KB</td><td></td></tr><tr><td>File, small numbers, 1024 px</td><td></td><td>{z.get('q1024', '')} KB</td><td></td></tr><tr><td>File, small numbers, 512 px</td><td></td><td>{z.get('q512', '')} KB</td><td></td></tr><tr><td>Bones</td><td>{z.get('b0', '')}</td><td>{z.get('b1', '')}</td><td></td></tr></table>")
        if "crops" in x:
            o.append(f"<h3>At story size: {FRAME[w]}</h3><div class=two>")
            for key, t in (("frames", ""), ("crops", ", the same picture cut close, not enlarged")):
                for k, n in (("today", "today"), ("new", "the new figure"), ("rust", "the other choice: a rust hood and mantle")):
                    if k in x[key]:
                        o.append(f"<figure>{img(x[key][k], w + ' ' + n, 660 if key == 'frames' else 420)}<figcaption>{n}{t}</figcaption></figure>")
            o.append("</div>")
        for key, t in (("whole", "Whole figure"), ("face", "The face"), ("hands", "The hands")):
            if key not in x:
                continue
            o.append(f"<h3>{t}</h3><div class=row>")
            for e in x[key]:
                p = "".join(img(e[k], f"{w} {e['label']} {k}", 300) for k in ("today", "new") if k in e)
                o.append(f"<figure><div class=pair>{p}</div><figcaption>{e_(e['label'])}{': today, new' if 'today' in e else ': new'}</figcaption></figure>")
            o.append("</div>")
        if say.get(w + "_list"):
            o.append("<h3>The two checklists</h3><ul>" + "".join(f"<li>{e_(i)}</li>" for i in say[w + "_list"]) + "</ul>")
    o.append("</main></html>")
    os.makedirs(PACK, exist_ok=True)
    open(os.path.join(PACK, "index.html"), "w", encoding="utf8").write("\n".join(o))
    print("PAGE", list(d))


def tex(who, cam):
    """The face and a hand with the texture at 1024 and at 512."""
    o, rig = figure(who)
    ps.rest(rig)
    ps.grip(rig, "relaxed")
    bpy.context.view_layer.update()
    h = np.array(rig.matrix_world @ rig.pose.bones["head"].head) + np.array(FACE[who][0])
    c = np.array(rig.matrix_world @ rig.pose.bones["middle.1.l"].head)
    for px in ("", "_512"):
        for n in bpy.data.materials:
            if n.name.startswith(f"rv3_{who}") and n.node_tree:
                for x in n.node_tree.nodes:
                    if x.type == "TEX_IMAGE":
                        x.image = bpy.data.images[f"v3_{who}{px}"]
        snap(cam, person(who), cube(h, FACE[who][1]), -20, 3, f"pictures/{who}_tex{px or '_1024'}_face.jpg", size=(620, 620))
        snap(cam, person(who), cube(c, 0.11 if who != "gm" else 0.075), 0 if who != "gm" else 20, 50, f"pictures/{who}_tex{px or '_1024'}_hand.jpg", size=(620, 620))
    for n in bpy.data.materials:
        if n.name.startswith(f"rv3_{who}") and n.node_tree:
            for x in n.node_tree.nodes:
                if x.type == "TEX_IMAGE":
                    x.image = bpy.data.images[f"v3_{who}" + ("_512" if USE == "512" else "")]
    ps.rest(rig)


USE = "1024"


def texsheet():
    rows = []
    for w in ("goblin", "fighter", "gm"):
        r = []
        for v in ("face", "hand"):
            for px in ("1024", "512"):
                a = rv.load(os.path.join(PACK, "pictures", f"{w}_tex_{px}_{v}.jpg"))[..., :3]
                a = rv.shrink(a, 480, 480)
                rv.write(a, px, 8, 10, 16)
                r.append(a)
        rows.append(r)
    st.sheet(rows, os.path.join(PACK, "sheets", "texture_512.jpg"), 6, 90)


def weigh(who):
    """The figure as one file, the way it would ship (texture as JPEG), to read its weight. Written in out/, not in the kit."""
    o, rig = figure(who)
    ps.rest(rig)
    sel = list(bpy.context.selected_objects)
    act = bpy.context.view_layer.objects.active
    for x in sel:
        x.select_set(False)
    every = person(who) + [rig] + gear(who)
    for x in every:
        x.select_set(True)
    p = os.path.join(st.OUT, who + "_proof.glb")
    bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_animations=False, export_image_format="JPEG", export_jpeg_quality=85, export_yup=True)
    for x in every:
        x.select_set(False)
    for x in sel:
        x.select_set(True)
    bpy.context.view_layer.objects.active = act
    old = {"goblin": ("goblin__lp", "with 40 clips"), "fighter": ("party__fighter", "with its clips"), "gm": ("room__a", "the whole room")}[who]
    im = bpy.data.images["v3_" + who]
    src = [x for x in rv.shipped(old[0]) if x.type == "ARMATURE"]
    note(who, "size", dict(px=im.size[0], jpg=os.path.getsize(os.path.join(st.OUT, who + ".jpg")) // 1024, glb=os.path.getsize(p) // 1024, old=f"{os.path.getsize(os.path.join(rv.KIT, old[0] + '.glb')) // 1024} KB, {old[1]}",
                         b0=len(src[0].data.bones) if src else "no rig", b1=len(rig.data.bones)))


if os.environ.get("GG_RUN") == "proof":
    os.environ["GG_RUN"] = ""
    who, steps = os.environ.get("GG_WHO", ""), os.environ["GG_STEPS"].split()
    os.makedirs(os.path.join(PACK, "pictures"), exist_ok=True)
    try:
        with st.studio(24) as cam:
            for x in steps:
                if x in ("whole", "face", "hands"):
                    {"whole": whole, "face": face, "hands": hands}[x](who, cam)
                if x == "tex":
                    tex(who, cam)
                if x == "frame":
                    frames(who, cam, ("",))
                    crops(who)
        if "weigh" in steps:
            weigh(who)
        if "sheet" in steps:
            sheets(who)
        if "rounds" in steps:
            rounds()
        if "texsheet" in steps:
            texsheet()
        if "framesheet" in steps:
            frame_sheet()
        page()
    finally:
        st.clear("v3_now")
        if "keep" not in steps:
            st.clear("v3_props")
    print("PROOF", who, steps)
