"""All ten figures: their pictures and the pack docs/2026-12-23-story-characters-all/.

    node live.mjs run roster_v3.py GG_RUN=roster GG_WHO="bard monk" GG_STEPS="whole face hands weigh sheet"
    node live.mjs run roster_v3.py GG_RUN=roster GG_WHO= GG_STEPS="F2 F3 F7 F9 F10 framesheet changes page"

It uses proof_v3's camera, lights and copies of today's models; only the list of people, their poses and the frames with
everyone in place are its own.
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
import sdf_v3, hand_v3, looks_v3, face_v3, goblin_v3, fighter_v3, folk_v3, players_v3  # noqa: E402,E401
import pose_v3 as ps  # noqa: E402
import proof_v3 as pf  # noqa: E402
import review as rv  # noqa: E402
import stage_v3 as st  # noqa: E402

for _m in (sdf_v3, hand_v3, looks_v3, face_v3, goblin_v3, fighter_v3, folk_v3, players_v3, ps, st, pf):
    importlib.reload(_m)
V = Vector
TWO = pf.PACK                                                 # round 2, only read
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-characters-all"))
pf.PACK, pf.NOTES = PACK, os.path.join(st.OUT, "all.json")
ALL = ("goblin", "bard", "fighter", "monk", "warlock", "gm", "p1", "p2", "p3", "p4")
PARTY, TABLE = ("bard", "fighter", "monk", "warlock"), ("gm", "p1", "p2", "p3", "p4")
TITLE = dict(goblin="The goblin", bard="The bard", fighter="The fighter", monk="The monk", warlock="The warlock", gm="The GM", p1="The warlock's player", p2="The monk's player", p3="The bard's player", p4="The fighter's player")
SEAT = dict(gm="dm", p1="p1", p2="p2", p3="p3", p4="p4")
BUDGET = dict({k: 16000 for k in PARTY}, goblin=20000, **{k: 10000 for k in TABLE})
SLOT = dict({k: "party__" + k for k in PARTY}, goblin="goblin__lp", **{k: None for k in TABLE})
FACE = dict(goblin=((0, -0.06, 0.180), 0.185), bard=((0, -0.028, 0.120), 0.150), fighter=((0, -0.030, 0.118), 0.150), monk=((0, -0.026, 0.112), 0.140), warlock=((0, -0.026, 0.112), 0.145), gm=((0, -0.035, 0.082), 0.135), p1=((0, -0.035, 0.085), 0.135), p2=((0, -0.035, 0.082), 0.135), p3=((0, -0.035, 0.080), 0.140), p4=((0, -0.035, 0.080), 0.138))
JAW = dict(goblin=17, fighter=19)
REACH = dict(goblin=0.112, bard=0.124, fighter=0.150, monk=0.108, warlock=0.106)
CLOSED = dict(goblin=dict(f=(60, 78, 44), more=(0, 1, 2, 4), close=0.75, t=(14, 26, 34), across=46), staff=dict(f=(56, 74, 46), more=(0, 1, 2, 4), close=0.75, t=(10, 24, 32), across=48),
              fighter=dict(f=(56, 72, 44), more=(0, 1, 2, 4), close=0.75, t=(10, 24, 30), across=48), mug=dict(f=(42, 30, 24), more=(0, 0, 1, 2), close=0.80, t=(0, 0, 0), across=0),
              neck=dict(f=(46, 58, 36), more=(0, 3, 4, 2), close=0.55, t=(6, 14, 20), across=34), strum=dict(f=(26, 40, 26), more=(0, 3, 6, 9), close=0.55, t=(8, 14, 16), across=22))


def mod(who):
    return folk_v3.find(who)


def model(who):
    return bpy.data.objects["v3_" + who], bpy.data.objects[f"v3_{who}_rig"]


def gear(who):
    return [bpy.data.objects[f"v3_{who}_{k}"] for k in getattr(mod(who), "APART", ())]


def person(who):
    g = {o.name for o in gear(who)}
    return [x for x in bpy.data.collections["v3_" + who].objects if x.type == "MESH" and x.name not in g]


def shut(who):
    E = mod(who).EYE
    return dict(shut=E.up + E.low - (3 if who == "goblin" else 0), axis=tuple(float(q) for q in E.R[0]))


def today(who):
    if who not in TABLE:
        pf.SLOT[who] = SLOT[who]
        return pf.today(who)
    import room_v2 as rm
    col = st.clear("v3_now")
    n = SEAT[who]
    sp = rm.PEOPLE[n]
    back = rm.seat(sp["at"], sp.get("look_at", (0.0, 0.1))).inverted()
    out = []
    for o in rv.shipped("room__a"):
        if o.type == "MESH" and (o.get("part") or "").startswith(n + "_") and "sheet" not in o["part"]:
            c = o.copy()
            c.parent = None
            col.objects.link(c)
            c.matrix_world = Matrix.Translation(rv.HOME) @ back @ Matrix.Translation(-V(rv.HOME)) @ o.matrix_world
            out.append(c)
    return out, None


def carry(who, rig, sides="lr"):
    """How each one's hands are, at ease and holding what they carry."""
    if who in TABLE:
        ps.grip(rig, "relaxed", sides)
        return
    ps.grip(rig, "relaxed", sides)
    if who in ("fighter", "warlock") and "r" in sides:
        ps.grip(rig, CLOSED["fighter" if who == "fighter" else "staff"], "r")
    if who == "bard":
        ps.grip(rig, CLOSED["neck"], "l")
        ps.grip(rig, CLOSED["strum"], "r")


def stand(who, rig, rig0):
    if who in TABLE:
        ps.rest(rig)
    else:
        c, f = ("idle_alive", 20) if who == "goblin" else ("idle", 12)
        ps.strike([r for r in (rig, rig0) if r], c, SLOT[who], f)
    carry(who, rig)
    bpy.context.view_layer.update()


def whole(who, cam):
    o, rig = model(who)
    now, rig0 = today(who)
    stand(who, rig, rig0)
    new = person(who) + gear(who)
    pts = np.concatenate([rv.points(new), rv.points(now)])
    rows = []
    for lab, az, el in (("front", 0, 5), ("three-quarter", -35, 7), ("side", -90, 4), ("back", 180, 7), ("from above", -30, 48)):
        r = {"label": lab}
        for side, objs in (("today", now), ("new", new)):
            r[side] = f"pictures/{who}_whole_{lab.replace(' ', '_')}_{side}.jpg"
            pf.snap(cam, objs, pts, az, el, r[side], 0.95, (pf.N, 560) if who not in TABLE else (pf.N, pf.N))
        rows.append(r)
    pf.note(who, "whole", rows)
    pf.note(who, "tris", [rv.tris(now), rv.tris(new)])
    ps.rest(rig)


def face(who, cam):
    o, rig = model(who)
    now, rig0 = today(who)
    ps.rest(rig)
    bpy.context.view_layer.update()
    h = np.array(rig.matrix_world @ rig.pose.bones["head"].head) + np.array(FACE[who][0])
    p, wide = pf.cube(h, FACE[who][1]), pf.cube(h, FACE[who][1] * 1.55)
    objs = [x for x in person(who)]
    rows = []
    for lab, kw, views in (("at rest", {}, (("front", 0, 3), ("three-quarter", -35, 3), ("profile", -90, 3), ("back", 180, 5), ("from above", -25, 50))), ("blinking", dict(blink=1), (("front", 0, 3),)),
                           ("mouth open", dict(jaw=JAW.get(who, 17), brow=5), (("front", 0, 3), ("three-quarter", -35, 3)))):
        ps.face(rig, **shut(who), **kw)
        for vn, az, el in views:
            r = {"label": f"{lab}, {vn}"}
            f = f"pictures/{who}_face_{lab.replace(' ', '_')}_{vn.replace(' ', '_')}"
            q = wide if vn in ("back", "from above") else p
            if lab == "at rest":
                r["today"] = f + "_today.jpg"
                pf.snap(cam, now, q, az, el, r["today"])
            r["new"] = f + "_new.jpg"
            pf.snap(cam, objs, q, az, el, r["new"])
            rows.append(r)
    ps.rest(rig)
    pf.note(who, "face", rows)


def held(who, rig, s, sg):
    """Closes a hand on what it holds, and gives what to show with it and where to look."""
    m = mod(who)
    if who in TABLE:
        R = np.asarray(m.HAND_R)
        ps.grip(rig, CLOSED["mug"], s)
        ax = tuple(float(q) for q in R[0] * np.array((sg, 1, 1)))
        for b, d in (("lowerarm.", 20), ("wrist.", 24), ("hand.", 26)):
            ps.turn(rig, b + s, ax, -d * sg)
        bpy.context.view_layer.update()
        ps.aim(rig, [f"thumb.{k}.{s}" for k in (1, 2, 3)], ((0.12, -0.14, -0.36), (0.13, -0.03, -0.30), (0.26, 0.02, -0.16)), R, sg < 0)
        bpy.context.view_layer.update()
        pb = rig.pose.bones["hand." + s]
        D = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
        X = lambda q: V((np.asarray(q) @ R * np.array((sg, 1, 1))).tolist())                    # noqa: E731
        at = V((np.asarray(m.WRIST) * np.array((sg, 1, 1))).tolist()) + X((0.845, -0.01, -0.520)) * m.HAND
        up, side = (D.to_3x3() @ X((0, -1, 0))).normalized(), (D.to_3x3() @ X((1, 0, 0))).normalized()
        M = Matrix.Translation(D @ at) @ Matrix((up, side, up.cross(side))).transposed().to_4x4()
        k = m.HAND / 0.073
        return [pf.prop("mug_" + s, pf.mug(0.0262 * k, 0.074 * k), M, True)], np.array(M.translation)
    if who == "bard":                                          # the lute's own neck, in the pose he plays in
        stand(who, rig, None)
        c = np.array(pf.in_fist(rig, s).translation)
        return gear(who)[:1], c
    ps.grip(rig, CLOSED[{"goblin": "goblin", "fighter": "fighter"}.get(who, "staff")], s)
    bpy.context.view_layer.update()
    M = pf.in_fist(rig, s)
    c = np.array(M.translation)
    if who == "goblin":
        return [pf.prop("rope_" + s, pf.rope(0.42, 0.0150), M)], c
    if who == "monk":
        return [pf.prop("hilt_" + s, pf.bar(0.30, 0.0130, "#33406a"), M)], c
    return gear(who), c


def hands(who, cam):
    st.clear("v3_props")
    o, rig = model(who)
    now, rig0 = today(who)
    m = mod(who)
    seated = who in TABLE
    k = 0.088 * m.HAND / 0.073 if seated else REACH[who]
    rows = []
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps.rest(rig)
        bpy.context.view_layer.update()
        W = lambda n: np.array(rig.matrix_world @ rig.pose.bones[n + "." + s].head)             # noqa: E731,B023
        c = (W("middle.1") * 1.2 + W("hand") * 0.3 + W("middle.3") * 0.5) / 2.0
        old = c
        if seated:
            a = rv.points([x for x in now if "hand" in (x.get("part") or "")])
            old = a[a[:, 0] * sg > rv.HOME.x * sg].mean(0)
        side = "left" if s == "l" else "right"
        for lab, g, az, el, over in (("back", "open", 0, 78, 0), ("palm", "open", 0, 78, 180), ("relaxed", "relaxed", 35 * sg if seated else -28 * sg, 24, 0), ("from the fingertips", "relaxed", 0 if seated else 82 * sg, 12, 0)):
            ps.grip(rig, g)
            r = {"label": f"{side}, {lab}"}
            f = f"pictures/{who}_hand_{side}_{lab.replace(' ', '_')}"
            R = Matrix.Translation(rv.HOME) @ Matrix.Rotation(math.radians(over), 4, "Y") @ Matrix.Translation(-V(rv.HOME))
            t0 = []
            if over:
                t0 = [(x, x.matrix_world.copy()) for x in now + ([rig0] if rig0 else []) + [rig, o]]
                for x, mw in t0:
                    if x.parent is None or x.parent not in [y for y, _ in t0]:
                        x.matrix_world = R @ mw
            for kind, objs, mid in (("today", now, old), ("new", [o], c)):
                r[kind] = f"{f}_{kind}.jpg"
                pf.snap(cam, objs, pf.cube(np.array(R @ V(mid.tolist())), k), az, el, r[kind])
            for x, mw in t0:
                if x.parent is None or x.parent not in [y for y, _ in t0]:
                    x.matrix_world = mw
            rows.append(r)
    s = "r" if who in ("fighter", "warlock") else "l"
    sg = 1 if s == "l" else -1
    ps.rest(rig)
    extra, c2 = held(who, rig, s, sg)
    bpy.context.view_layer.update()
    views = (("one side", 50 * sg, 12), ("the other", -12 * sg, 16)) if seated else (("one side", -30, 20), ("the other", 60, 25)) if who == "bard" else (("one side", -20 * sg, 12), ("the other", 62 * sg, 16))
    for lab, az, el in views:
        f = f"pictures/{who}_hand_closed_{lab.replace(' ', '_')}_new.jpg"
        pf.snap(cam, person(who) + extra, pf.cube(c2, k * 0.95), az, el, f)
        rows.append({"label": f"{'left' if s == 'l' else 'right'}, closed on it, {lab}", "new": f})
    ps.rest(rig)
    pf.note(who, "hands", rows)


# ---------------------------------------------------------------- everyone in place
REST = {"gm": (0.8784222602844238, 0.47788530588150024), "p1": (0.4493884742259979, 0.8933364748954773), "p2": (0.15049861371517181, 0.9886103272438049), "p3": (-0.15049861371517181, 0.9886103272438049), "p4": (-0.4493884742259979, 0.8933364748954773)}


def frame(fid):
    import frames_v2 as fr
    import room_v2 as rm
    keep = {k: getattr(fr, k) for k in ("figures", "room", "OUT", "camera")}
    fr.OUT = os.path.join(PACK, "pictures")

    def skins(stage, d, f):
        if not stage.new:
            return keep["figures"](stage, d, f)
        n = 0
        for x in d["skins"]:
            ch = x["chain"]
            if "skeleton" in ch and "goblin" not in ch:
                kind = ("guard", "tall", "small")[n % 3]
                n += 1
                fr.stand_rig(stage, [fr.ours(f"skeleton_{kind}_rig"), fr.ours("skeleton_" + kind)], "skeleton__a", x)
                continue
            who = "goblin" if "goblin" in ch else next((w for w in PARTY if "party__" + w in ch), None)
            if who is None:
                continue
            r, _ = fr.stand_rig(stage, [model(who)[1]] + person(who) + gear(who), SLOT[who], x)
            carry(who, r)
            if who == "goblin":
                if fid == "F3":
                    ps.grip(r, "hold" if fr.page_mesh(d, "taper_stick") else "relaxed", "r")
                tm = fr.page_mesh(d, "taper_stick")
                if tm:
                    a = fr.by_part("taper__a", "taper_stick")
                    stage.put(fr.ours("taper"), fr.mat(tm["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted(), wx=False)
        bpy.context.view_layer.update()

    def table(stage, d, f):
        keep["room"](stage, d, f)
        if not stage.new:
            return
        for x in list(stage.c.objects):
            if x.name.startswith(tuple("v2_room_" + p for p in SEAT.values())):
                bpy.data.objects.remove(x, do_unlink=True)
        find = lambda key, head: next((q for q in d["meshes"] if key in q["chain"] and (head or "headpivot" not in q["chain"]) and q["name"] == ""), None)            # noqa: E731
        for who in TABLE:
            n = SEAT[who]
            sp = rm.PEOPLE[n]
            S = rm.seat(sp["at"], sp.get("look_at", (0.0, 0.1)))
            z, w = REST[who]
            B = Matrix.Translation(V((sp["at"][0], sp["at"][1], 0))) @ fr.Quaternion((w, 0, 0, z)).to_matrix().to_4x4()
            eb, eh = find(f"/{n}/Line", False), find(f"{n}_headpivot/", True)
            Mb = fr.mat(eb["m"]) @ B.inverted() if eb else Matrix.Identity(4)
            Mh = fr.mat(eh["m"]) @ (B @ Matrix.Translation(V((0, -0.005, 0.95)))).inverted() if eh else Mb
            _, rig = model(who)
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
            r.pose.bones["head"].matrix = (Mb @ S).inverted() @ Mh @ S @ r.data.bones["head"].matrix_local
            ps.grip(r, "flat")
            ps.grip(r, "relaxed", "r", f=(8, 16, 10))
        bpy.context.view_layer.update()

    try:
        fr.figures, fr.room = skins, table
        fr.shot(fid, "now", 1600)
        fr.shot(fid, "new", 1600)
        if fid == "F3":                                        # the same night, seen from in front of him: do eyes and teeth read inside the hood?
            def before(cam, d, near=None):
                x = next(q for q in bpy.data.collections["rv_frame"].objects if q.type == "ARMATURE" and q.name.startswith("v3_goblin"))
                h = x.matrix_world @ x.pose.bones["head"].matrix
                at = h @ V((0, 0.10, 0))
                way = ((x.matrix_world @ x.pose.bones["eye.l"].matrix).to_3x3() @ V((0, 1, 0))).normalized()
                way = (Matrix.Rotation(math.radians(24), 3, "Z") @ V((way.x, way.y, 0))).normalized()
                p = at + way * 2.6 + V((0, 0, 0.45))
                cam.matrix_world = Matrix.Translation(p) @ (p - at + V((0, 0, 0.18))).to_track_quat("Z", "Y").to_matrix().to_4x4()
                cam.data.sensor_fit = "VERTICAL"
                cam.data.angle_y, cam.data.shift_x, cam.data.shift_y = math.radians(24), 0, 0
                bpy.context.view_layer.update()
                return 1.5
            fr.camera = before
            fr.shot(fid, "near", 720)
    finally:
        for k, v in keep.items():
            setattr(fr, k, v)
    out = {"now": f"pictures/{fid}_now.jpg", "new": f"pictures/{fid}_new.jpg", "close": []}
    for i, (x, y, w, h) in enumerate(CROP[fid]):
        pair = []
        for kind in ("now", "new"):
            a = rv.load(os.path.join(PACK, out[kind]))[..., :3]
            H, W = a.shape[:2]
            f = f"pictures/{fid}_{kind}_close{i + 1}.jpg"
            rv.save(a[int(H * (1 - y - h)):int(H * (1 - y)), int(W * x):int(W * (x + w))], os.path.join(PACK, f), 93)
            pair.append(f)
        out["close"].append(pair)
    if fid == "F3":
        out["front"] = "pictures/F3_near.jpg"
    pf.note("frames", fid, out)


CROP = dict(F2=((0.35, 0.50, 0.21, 0.30),), F3=((0.52, 0.42, 0.21, 0.36),), F7=((0.24, 0.34, 0.27, 0.46),), F9=((0.14, 0.18, 0.21, 0.52), (0.43, 0.10, 0.21, 0.50)), F10=((0.0, 0.0, 0.42, 0.92), (0.22, 0.18, 0.52, 0.34)))
FTITLE = dict(F2="The island at rest", F3="Night, the lantern lit", F7="The party arrived", F9="The critical hit", F10="The room")


def tile(f, c, note_=True):
    if f is None:
        a = np.ones((c, c, 3), np.float32) * rv.srgb(rv.PAPER)
        rv.write(a, "none", 40, c // 2, 13, (0.5, 0.5, 0.5))
        return a
    a = rv.load(f)[..., :3]
    h, w = a.shape[:2]
    z = c / max(h, w)
    a = rv.shrink(a, int(w * z), int(h * z))
    b = np.ones((c, c, 3), np.float32) * rv.srgb(rv.PAPER)
    y, x = (c - a.shape[0]) // 2, (c - a.shape[1]) // 2
    b[y:y + a.shape[0], x:x + a.shape[1]] = a
    return b


def sheet(who):
    d = pf.notes()[who]
    c = 172
    rows = []
    fc = d.get("face", [])
    h = d.get("hands", [])
    for some in (d.get("whole", []), fc[:5], fc[5:], h[:4], h[4:8], h[8:]):
        if not some:
            continue
        r = []
        for e in some:
            p = [tile(os.path.join(PACK, e["today"]), c)] if "today" in e else []
            p.append(tile(os.path.join(PACK, e["new"]), c))
            b = np.concatenate([q if j == 0 else np.concatenate([np.ones((c, 3, 3), np.float32), q], 1) for j, q in enumerate(p)], 1)
            cap = np.ones((22, b.shape[1], 3), np.float32)
            rv.write(cap, e["label"] + (": today, new" if "today" in e else ""), 2, 6, 11)
            r.append(np.concatenate([b, cap], 0))
        rows.append(r)
    st.sheet(rows, os.path.join(PACK, "sheets", who + ".jpg"), 10, 88)


def framesheet():
    d = pf.notes().get("frames", {})
    rows = []
    for fid in ("F2", "F3", "F7", "F9", "F10"):
        if fid not in d:
            continue
        for pair, t in [((d[fid]["now"], d[fid]["new"]), "")] + [(p, ", close, not enlarged") for p in d[fid]["close"]]:
            r = []
            for f, n in zip(pair, ("today", "all ten new")):
                a = rv.load(os.path.join(PACK, f))[..., :3]
                w = min(860, a.shape[1])
                a = rv.shrink(a, w, int(a.shape[0] * w / a.shape[1])) if a.shape[1] > w else a
                cap = np.ones((24, a.shape[1], 3), np.float32)
                rv.write(cap, f"{fid} {n}{t}", 2, 7, 15)
                r.append(np.concatenate([a, cap], 0))
            rows.append(r)
        if "front" in d[fid]:
            a = rv.load(os.path.join(PACK, d[fid]["front"]))[..., :3]
            cap = np.ones((24, a.shape[1], 3), np.float32)
            rv.write(cap, "F3 the same night from in front of him (not a camera of the story)", 2, 7, 15)
            rows[-1].append(np.concatenate([a, cap], 0))
    st.sheet(rows, os.path.join(PACK, "sheets", "frames.jpg"), 10, 88)


CHANGES = (("The goblin: a little less nose, a little less scowl", "goblin", ("face_at_rest_front", "face_at_rest_three-quarter", "face_mouth_open_front", "whole_front")),
           ("The fighter: brow, ear, moustache, the back of his hair", "fighter", ("face_at_rest_profile", "face_at_rest_three-quarter", "face_at_rest_front", "face_at_rest_back")),
           ("The GM: brow, sideburn, hair from behind, lenses, rims", "gm", ("face_at_rest_profile", "face_at_rest_three-quarter", "face_at_rest_front", "face_at_rest_back")))


def changes():
    rows, c, listed = [], 232, []
    for title, who, views in CHANGES:
        head = np.ones((28, 1900, 3), np.float32)
        rv.write(head, title + "   (round 2, now)", 2, 8, 16)
        r = []
        for v in views:
            f = f"pictures/{who}_{v}_new.jpg"
            r.append(np.concatenate([tile(os.path.join(TWO, f), c), np.ones((c, 3, 3), np.float32), tile(os.path.join(PACK, f), c)], 1))
            listed.append([title, who, v, f])
        rows += [[head], r]
    st.sheet(rows, os.path.join(PACK, "sheets", "changes.jpg"), 8, 88)
    pf.note("changes", "list", listed)


def everyone(cam):
    """All ten side by side, at the sizes they have beside each other."""
    objs, x, got = [], rv.HOME[0], []                          # out where the studio is, clear of the island
    for who in ALL:
        o, rig = model(who)
        stand(who, rig, None)
        its = person(who) + gear(who)
        a = rv.points(its)
        if who == "warlock":
            a = rv.points(person(who))
        w = a[:, 0].max() - a[:, 0].min()
        z = 0.45 if who in TABLE else 0
        got.append((rig, its, x - a[:, 0].min(), 0.30 - z if who in TABLE else 0))
        x += w + 0.10
        objs += its
    was = []
    for rig, its, dx, dz in got:
        for q in [rig] + its:
            was.append((q, q.matrix_world.copy()))
            q.matrix_world = Matrix.Translation((dx, 0, dz)) @ q.matrix_world
    bpy.context.view_layer.update()
    pf.snap(cam, objs, rv.points(objs), 0, 6, "pictures/everyone.jpg", 0.96, (1960, 620))
    for q, m in was:
        q.matrix_world = m
    for rig, *_ in got:
        ps.rest(rig)


def weigh(who):
    o, rig = model(who)
    ps.rest(rig)
    sel, act = list(bpy.context.selected_objects), bpy.context.view_layer.objects.active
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
    old = [x for x in rv.shipped(SLOT[who]) if x.type == "ARMATURE"] if SLOT[who] else []
    pf.note(who, "size", dict(pf.notes().get(who, {}).get("size", {}), px=bpy.data.images["v3_" + who].size[0], jpg=os.path.getsize(os.path.join(st.OUT, who + ".jpg")) // 1024, glb=os.path.getsize(p) // 1024, b0=len(old[0].data.bones) if old else "no rig", b1=len(rig.data.bones)))


def page():
    d = pf.notes()
    p = os.path.join(st.OUT, "say_all.json")
    say = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
    e_ = html.escape
    css = """body{margin:0;background:#fff;color:#222;font:16px/1.5 system-ui,sans-serif}main{max-width:1400px;margin:0 auto;padding:28px 24px 80px}h1{font-size:30px;margin:0 0 6px}
h2{font-size:25px;margin:56px 0 6px;padding-top:14px;border-top:1px solid #ddd}h3{font-size:18px;margin:28px 0 6px}p{margin:4px 0 10px;max-width:86ch}nav a{margin-right:16px;color:#1f5a34}
.row{display:flex;gap:10px 18px;flex-wrap:wrap}.pair{display:flex;gap:4px}figure{margin:0 0 8px}figure img{display:block;max-width:100%;height:auto}figcaption{font-size:13px;color:#555;padding:3px 0}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:10px}table{border-collapse:collapse;margin:8px 0 14px}td,th{border:1px solid #ddd;padding:5px 12px;text-align:left}li{margin:3px 0;max-width:86ch}"""
    img = lambda f, a, w: f"<a href='{f}'><img loading=lazy src='{f}' alt='{e_(a)}' width={w}></a>"                    # noqa: E731
    who_ = [w for w in ALL if w in d]
    o = [f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>All ten characters</title><style>{css}</style><main><h1>All ten characters, smooth and painted</h1>",
         f"<p>{e_(say.get('top', ''))}</p><nav>", "<a href=#frames>In the story</a><a href=#changes>Changed since round 2</a>", *[f"<a href=#{w}>{TITLE[w]}</a>" for w in who_], "</nav>"]
    if os.path.exists(os.path.join(PACK, "pictures", "everyone.jpg")):
        o.append("<figure style='margin-top:18px'>" + img("pictures/everyone.jpg", "all ten", 1352) + "<figcaption>Side by side, at the size they have beside each other. The five at the table are lifted.</figcaption></figure>")
    o.append("<table><tr><th></th><th>Triangles, today</th><th>New</th><th>Budget</th><th>Bones, today</th><th>New</th><th>File at 512 px, no clips</th></tr>")
    tot = [0, 0, 0]
    for w in who_:
        t, z = d[w].get("tris", [0, 0]), d[w].get("size", {})
        tot = [tot[0] + t[0], tot[1] + t[1], tot[2] + (z.get("q512") or 0)]
        o.append(f"<tr><td>{TITLE[w]}</td><td>{t[0]:,}</td><td>{t[1]:,}</td><td>{BUDGET[w]:,}</td><td>{z.get('b0', '')}</td><td>{z.get('b1', '')}</td><td>{z.get('q512', '')} KB</td></tr>")
    o.append(f"<tr><th>Together</th><th>{tot[0]:,}</th><th>{tot[1]:,}</th><th></th><th></th><th></th><th>{tot[2] / 1024:.1f} MB</th></tr></table>")
    if "frames" in d:
        o.append(f"<h2 id=frames>In the story</h2><p>{e_(say.get('frames', ''))}</p>")
        for fid in ("F2", "F3", "F7", "F9", "F10"):
            if fid in d["frames"]:
                x = d["frames"][fid]
                o.append(f"<h3>{fid} {FTITLE[fid]}</h3><div class=two>" + "".join(f"<figure>{img(x[k], fid + ' ' + n, 660)}<figcaption>{n}</figcaption></figure>" for k, n in (("now", "today"), ("new", "all ten new"))) + "</div>")
                for pr in x["close"]:
                    o.append("<div class=two>" + "".join(f"<figure>{img(f, fid + ' close ' + n, 'auto')}<figcaption>{n}, close, not enlarged</figcaption></figure>" for f, n in zip(pr, ("today", "new"))) + "</div>")
                if "front" in x:
                    o.append(f"<figure>{img(x['front'], 'F3 from the front', 660)}<figcaption>the same night from in front of him; the story has no such camera</figcaption></figure>")
                if say.get(fid):
                    o.append(f"<p>{e_(say[fid])}</p>")
    if "changes" in d:
        o.append("<h2 id=changes>Changed since round 2</h2><p>Left round 2, right now.</p>")
        last = None
        for title, w, v, f in d["changes"]["list"]:
            if title != last:
                o.append(("</div>" if last else "") + f"<h3>{e_(title)}</h3><div class=row>")
                last = title
            o.append(f"<figure><div class=pair>{img('../2026-12-23-story-characters-proof-2/' + f, 'round 2 ' + v, 300)}{img(f, 'now ' + v, 300)}</div><figcaption>{e_(v.replace('_', ' '))}</figcaption></figure>")
        o.append("</div>")
    for w in who_:
        x = d[w]
        o.append(f"<h2 id={w}>{TITLE[w]}</h2>")
        for t in say.get(w, []):
            o.append(f"<p>{e_(t)}</p>")
        for key, t in (("whole", "Whole figure"), ("face", "The face"), ("hands", "The hands")):
            if key in x:
                o.append(f"<h3>{t}</h3><div class=row>")
                for e in x[key]:
                    ims = "".join(img(e[k], f"{w} {e['label']} {k}", 290) for k in ("today", "new") if k in e)
                    o.append(f"<figure><div class=pair>{ims}</div><figcaption>{e_(e['label'])}{': today, new' if 'today' in e else ''}</figcaption></figure>")
                o.append("</div>")
        if say.get(w + "_views"):
            o.append("<h3>View by view</h3><ul>" + "".join(f"<li>{e_(i)}</li>" for i in say[w + "_views"]) + "</ul>")
    o.append("</main></html>")
    os.makedirs(PACK, exist_ok=True)
    open(os.path.join(PACK, "index.html"), "w", encoding="utf8").write("\n".join(o))
    print("PAGE", who_, tot)


def check(who, cam):
    """One sheet of everything of one figure, for looking at while working. Written in out/, not in the pack."""
    o, rig = model(who)
    objs = person(who)
    n = int(os.environ.get("GG_SIZE") or 340)
    stand(who, rig, None)
    p = rv.points(objs + gear(who))
    q = lambda pts, az, el, its, size=(n, n): (bpy.context.view_layer.update(), st.show(its), rv.frame(cam, pts, az=az, el=el, fov=20, fill=0.95, aspect=size[0] / size[1]), rv.shoot(None, size))[-1]          # noqa: E731
    rows = [[q(p, a, e, objs + gear(who)) for a, e in ((0, 5), (-35, 7), (-90, 4), (180, 7), (145, 12), (-30, 48))]]
    if who == "bard":
        c = np.array(pf.in_fist(rig, "l").translation)
        c1 = np.array(pf.in_fist(rig, "r").translation)
        rows.append([q(pf.cube(c, 0.12), a, e, objs + gear(who)) for a, e in ((-30, 20), (60, 25), (0, 60))] + [q(pf.cube(c1, 0.14), a, e, objs + gear(who)) for a, e in ((0, 10), (-50, 25), (0, 60))])
    ps.rest(rig)
    bpy.context.view_layer.update()
    h = np.array(rig.matrix_world @ rig.pose.bones["head"].head) + np.array(FACE[who][0])
    r = FACE[who][1]
    f = [q(pf.cube(h, r), a, 3, objs) for a in (0, -35, -90)]
    ps.face(rig, blink=1, **shut(who))
    f.append(q(pf.cube(h, r), 0, 3, objs))
    ps.face(rig, jaw=JAW.get(who, 17), brow=5, **shut(who))
    f += [q(pf.cube(h, r), a, 3, objs) for a in (0, -35)]
    rows.append(f)
    ps.rest(rig)
    if "nohands" not in os.environ.get("GG_STEPS", ""):
        bpy.context.view_layer.update()
        W = lambda b: np.array(rig.matrix_world @ rig.pose.bones[b + ".l"].head)                 # noqa: E731
        c = (W("middle.1") * 1.2 + W("hand") * 0.3 + W("middle.3") * 0.5) / 2.0
        k = 0.088 * mod(who).HAND / 0.073 if who in TABLE else REACH[who]
        g = []
        for kind, a, e in (("open", 0, 78), ("relaxed", 35 if who in TABLE else -28, 24), ("relaxed", 0 if who in TABLE else 82, 12)):
            ps.grip(rig, kind)
            g.append(q(pf.cube(c, k), a, e, objs))
        s = "r" if who in ("fighter", "warlock") else "l"
        if who != "bard":
            ps.rest(rig)
            ex, c2 = held(who, rig, s, 1 if s == "l" else -1)
            g += [q(pf.cube(c2, k), a, e, objs + ex) for a, e in (((50, 12), (-12, 16), (0, 70)) if who in TABLE else ((-20 if s == "l" else 20, 12), (62 if s == "l" else -62, 16), (0, -20)))]
        rows.append(g)
    ps.rest(rig)
    st.sheet(rows, os.path.join(st.OUT, f"check_{who}.jpg"))
    st.clear("v3_props")


if os.environ.get("GG_RUN") == "roster":
    os.environ["GG_RUN"] = ""
    steps = os.environ["GG_STEPS"].split()
    os.makedirs(os.path.join(PACK, "pictures"), exist_ok=True)
    try:
        with st.studio(24) as cam:
            for who in os.environ.get("GG_WHO", "").split():
                for x in steps:
                    if x in ("whole", "face", "hands", "check"):
                        {"whole": whole, "face": face, "hands": hands, "check": check}[x](who, cam)
            for x in steps:
                if x in FTITLE:
                    frame(x)
            if "everyone" in steps:
                everyone(cam)
        for who in os.environ.get("GG_WHO", "").split():
            if "weigh" in steps:
                weigh(who)
            if "sheet" in steps:
                sheet(who)
        if "framesheet" in steps:
            framesheet()
        if "changes" in steps:
            changes()
        if "page" in steps:
            page()
    finally:
        st.clear("v3_now")
        st.clear("v3_props")
    print("ROSTER", os.environ.get("GG_WHO", ""), steps)
