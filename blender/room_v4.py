"""The room with rigged people in it. Today's room (room.py) stays as it is but for this: its five busts leave; the laptop,
the lamp (at 0.7 of its size) and its light stand where the seated performances were keyed (actions.json, `room`); the GM's
green mug comes to the table; and what somebody holds is there as a piece of its own, to be hung on a hand by the page. The
furniture is room_v2.py's, standing where actions.json has it, less the pieces somebody holds.

    node live.mjs run room_v4.py GG_RUN=pieces       reads the mugs, the pencil, the die and the crisp out of the scene
    node live.mjs run room_v4.py GG_RUN=furniture    reads the proposed table, laptop, lamp, sheets, bowl and mugs (room_v2.py) out of the scene
    python room_v4.py                                writes the kit's room__a.glb and room.json, and the room's manifest entry
    node live.mjs run room_v4.py GG_RUN=scene        lays the result out in the scene, as v4_room_* in review_v4_room

A held piece (held_<who>_<thing>) is written in the axes of the bone that carries it, at the bone's head, so it needs no
place of its own there: the page makes it the bone's child and that is all.
"""
import json
import os
import sys

import numpy as np

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out", "v4")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
OLD = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-backup-before-v4"))
PIECES = os.path.join(OUT, "room_pieces.npz")
FURNITURE = os.path.join(OUT, "room_furniture.npz")
PHONE = dict(R1_portrait=(-0.08, 1.42), R2_portrait=(-0.05, 1.52))                                   # on a phone the fourth player stood outside the frame: further off now
TURN = 1.0                                                                                        # how much of the phone's way round from R1 to R2 is left out: further round, p1 stands before p2
ASIDE = dict(p2=0.030, p3=0.015)                                                                  # and those two sit so much further to the right, as far as their elbows let them
# the purple mug and the teal one: from where p4's sleeve went into them as he reaches for the bowl, to where nobody's does, and turned so far (degrees)
CLEAR = (((0.505, 0.195), (0.530, 0.070), 0), ((0.375, 0.400), (0.360, 0.380), 170))
NAMES = dict(mug="v4_act_room_mug", pencil="v4_act_room_pencil", die="v4_act_room_die", crisp="v4_act_room_crisp", green="v4_act_room_green")


def pieces():
    """Each piece in its own axes: its triangles' corners and their colours. Only reads."""
    import bpy
    out = {}
    for k, n in NAMES.items():
        me = bpy.data.objects[n].data
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        L = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T), me.loop_triangles.foreach_get("loops", L)
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        col = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Col"].data.foreach_get("color", col)
        out[k + "/P"], out[k + "/C"] = V.reshape(-1, 3)[T], col.reshape(-1, 4)[L][:, :3]
        print(k, len(T) // 3, "triangles", V.reshape(-1, 3).min(0).round(3), V.reshape(-1, 3).max(0).round(3))
    np.savez(PIECES, **out)


def furniture():
    """The furniture as triangles in the room's own metres, named by the piece each belongs to. Only reads."""
    import bpy
    R = json.load(open(os.path.join(OUT, "actions.json"), encoding="utf8"))["room"]

    def soup(name):
        me = bpy.data.objects[name].data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        T, L, M = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
        me.loop_triangles.foreach_get("vertices", T), me.loop_triangles.foreach_get("loops", L), me.loop_triangles.foreach_get("material_index", M)
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        col = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Col"].data.foreach_get("color", col)
        lit = np.array([m is not None and m.name.startswith("rv2_glow") for m in me.materials])[M]
        return V.reshape(-1, 3)[T].reshape(-1, 3, 3).astype(float), col.reshape(-1, 4)[L][:, :3].reshape(-1, 3, 3), lit
    turn = lambda P, m: P @ np.array(m)[:3, :3].T + np.array(m)[:3, 3]                                   # noqa: E731
    out, near = {}, lambda P, at, r: np.linalg.norm(P.mean(1)[:, :2] - np.array(at), axis=1) < r

    def add(name, P, c):
        assert len(P), name
        out[name + "/P"], out[name + "/C"] = P.reshape(-1, 3).astype(np.float32), c.reshape(-1, 3)
        print(name, len(P), "triangles", P.reshape(-1, 3).min(0).round(3), P.reshape(-1, 3).max(0).round(3))
    add("table_whole", *soup("v2_room_table")[:2])
    P, c, _ = soup("v2_room_laptop")
    P = turn(P, R["laptop"]["matrix"])
    q = np.array(R["screen"]["corners"])
    glass = (np.linalg.norm(P[:, :, None] - q[None, None], axis=3).min(2) < 0.002).all(1)                # the screen's own face: the page's picture lies there
    assert glass.sum() == 2, glass.sum()
    lens = (np.linalg.norm(P.mean(1) - ((q[2] + q[3]) / 2 + (q[2] - q[1]) / np.linalg.norm(q[2] - q[1]) * 0.010), axis=1) < 0.014) & (np.ptp(P, axis=1).max(1) < 0.006)           # its camera: a pale dot over the picture's middle, close up
    print("camera", lens.sum())
    add("laptop_body", P[~glass & ~lens], c[~glass & ~lens])
    P, c, lit = soup("v2_room_lamp")
    P = turn(P, R["lamp"]["matrix"])
    add("lamp_bulb", P[lit], c[lit]), add("lamp_body", P[~lit], c[~lit])
    # what somebody holds, and the GM's mug, are pieces of their own already
    held = set()
    for k, n in NAMES.items():
        if k in ("crisp", "green"):
            continue                                                                             # his crisp is one of twenty: the bowl keeps them all
        V = np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices])
        held |= {tuple(x) for x in np.round(turn(V, np.linalg.inv(np.array(R["held"][k]["room_to_own"]))), 3).tolist()}
    P, c, _ = soup("v2_room_sheets")
    taken = np.array([all(tuple(x) in held for x in t) for t in np.round(P, 3).tolist()])
    print("held, out of the sheets", taken.sum())
    P, c = P[~taken], c[~taken]
    left = np.ones(len(P), bool)
    for name, at in (("p1", (-0.3504, 0.3132)), ("p2", (-0.1250, 0.4531)), ("p3", (0.1250, 0.4531)), ("p4", (0.3504, 0.3132))):
        q = near(P, at, 0.125) & (P[..., 2].max(1) < 0.7600) & left & (P[..., 2].min(1) < 0.7588)
        add(name + "_sheet", P[q], c[q])
        left &= ~q
    add("pencil_dice", P[left], c[left])
    P, c, _ = soup("v2_room_snacks")
    taken = np.array([all(tuple(x) in held for x in t) for t in np.round(P, 3).tolist()])
    print("held, out of the mugs", taken.sum())
    taken |= near(P, R["mugs_moved"]["green"]["was"], 0.085)                                         # the GM's is mug_gm already
    P, c = P[~taken], c[~taken]
    red = near(P, R["mugs_moved"]["red"]["was"], 0.085)
    P[red] = turn(P[red], R["mugs_moved"]["red"]["matrix"])
    bowl = near(P, (0.30, 0.10), 0.1)
    add("bowl", P[bowl], c[bowl]), add("mug_plate", P[~bowl], c[~bowl])
    np.savez(FURNITURE, **out)


C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])


def find(name):
    for d, _, fs in os.walk(OLD):
        if name in fs:
            return os.path.join(d, name)
    raise FileNotFoundError(name)


def trs(M):
    import export_v4 as ex
    s = np.linalg.norm(M[:3, :3], axis=0)
    return dict(translation=M[:3, 3].round(6).tolist(), rotation=ex.quat(np.vstack([np.hstack([M[:3, :3] / s, np.zeros((3, 1))]), [0, 0, 0, 1]])).round(7).tolist(), scale=s.round(6).tolist())


def write():
    import export_v4 as ex
    import glb_v4 as gw
    R = json.load(open(os.path.join(OUT, "actions.json"), encoding="utf8"))["room"]
    j, blob = gw.read(find("room__a.glb"))
    d = np.load(PIECES)
    gone = set()

    def leave(i):
        gone.add(i)
        for c in j["nodes"][i].get("children", []):
            leave(c)
    for i in j["scenes"][0]["nodes"]:
        n = j["nodes"][i]
        if n["name"] in ("dm", "p1", "p2", "p3", "p4", "lamp", "bowl", "pencil", "p1_sheet", "p2_sheet", "p3_sheet", "p4_sheet") or n["name"].startswith("table_"):
            leave(i)
        if n["name"] == "laptop":                                                                # its screen stays, the picture's own quad
            for c in n["children"]:
                if j["nodes"][c]["name"] != "laptop_screen":
                    leave(c)
    o = gw.Out()
    o.j["asset"]["generator"] = "room_v4.py"
    o.j["materials"] = j["materials"]
    keep = [i for i in range(len(j["nodes"])) if i not in gone]
    to = {a: b for b, a in enumerate(keep)}
    acc, views = {}, {}

    def take(i):
        if i not in acc:
            a = dict(j["accessors"][i])
            v = a["bufferView"]
            if v not in views:
                w = j["bufferViews"][v]
                at = w.get("byteOffset", 0)
                views[v] = o.view(blob[at:at + w["byteLength"]], w.get("target"), w.get("byteStride"))
            a["bufferView"] = views[v]
            o.j["accessors"].append(a)
            acc[i] = len(o.j["accessors"]) - 1
        return acc[i]
    tri = 0
    for i in keep:
        n = {k: v for k, v in j["nodes"][i].items() if k != "children"}
        ch = [to[c] for c in j["nodes"][i].get("children", []) if c in to]
        if ch:
            n["children"] = ch
        if "mesh" in n:
            me = json.loads(json.dumps(j["meshes"][n["mesh"]]))
            for p in me["primitives"]:
                p["attributes"] = {k: take(v) for k, v in p["attributes"].items()}
                p["indices"] = take(p["indices"])
                tri += j["accessors"][j["meshes"][n["mesh"]]["primitives"][0]["indices"]]["count"] // 3
            o.j["meshes"].append(me)
            n["mesh"] = len(o.j["meshes"]) - 1
        if n["name"] in ("laptop", "lamp"):
            L = np.eye(4)
            q = n.get("rotation", [0, 0, 0, 1])
            x, y, z, w = q
            L[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            L[:3, :3] = L[:3, :3] * np.array(n.get("scale", [1, 1, 1]))
            L[:3, 3] = n.get("translation", [0, 0, 0])
            n = {k: v for k, v in n.items() if k not in ("translation", "rotation", "scale")}
            n.update(trs(C @ np.array(R[n["name"]]["matrix"]) @ np.linalg.inv(C) @ L))
        o.j["nodes"].append(n)
    top = [to[c] for c in j["scenes"][0]["nodes"] if c in to]

    def piece(name, P, col, turned):
        """turned: written Y-up like the rest; else in a bone's own axes, as they are."""
        nonlocal tri
        T = P.reshape(-1, 3, 3)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        ok = np.linalg.norm(n, axis=1) > 1e-10
        T, n, c = T[ok], n[ok], col.reshape(-1, 3, 3)[ok]
        n = np.repeat(n / np.linalg.norm(n, axis=1, keepdims=True), 3, 0)
        P = T.reshape(-1, 3)
        if turned:
            P, n = gw.up(P), gw.up(n)
        rgba = np.hstack([np.clip(c.reshape(-1, 3), 0, 1), np.ones((len(P), 1))])
        a = dict(POSITION=o.acc(P.astype(np.float32), False, 34962, True), NORMAL=o.acc(n.astype(np.float32), False, 34962), COLOR_0=o.acc(np.round(rgba * 65535).astype(np.uint16), True, 34962))
        o.j["meshes"].append(dict(name=name, primitives=[dict(attributes=a, indices=o.acc(np.arange(len(P), dtype=np.uint16), False, 34963), material=0)]))
        o.j["nodes"].append(dict(name=name, mesh=len(o.j["meshes"]) - 1))
        top.append(len(o.j["nodes"]) - 1)
        tri += len(P) // 3
    M = np.array(R["mugs_moved"]["green"]["matrix"])
    g = d["green/P"]
    if abs(g[:, 0].mean() - R["mugs_moved"]["green"]["was"][0]) < 0.03 and abs(g[:, 1].mean() - R["mugs_moved"]["green"]["was"][1]) < 0.03:
        g = g @ M[:3, :3].T + M[:3, 3]
    piece("mug_gm", g, d["green/C"], True)
    held = []
    fur = np.load(FURNITURE)
    for k in fur.files:
        if k.endswith("/P"):
            P = fur[k].astype(float).reshape(-1, 3, 3)
            for was, at, turn in CLEAR if k == "mug_plate/P" else ():
                m = np.linalg.norm(P.mean(1)[:, :2] - np.array(was), axis=1) < 0.075
                a, b = np.cos(np.radians(turn)), np.sin(np.radians(turn))
                P[m] = (P[m] - [*was, 0]) @ np.array([[a, b, 0], [-b, a, 0], [0, 0, 1]]) + [*at, 0]
            piece(k[:-2], P.reshape(-1, 3), fur[k[:-2] + "/C"], True)
    for thing, h in R["held"].items():
        m = np.array(h["own_to_bone"])
        name = f"held_{h['person']}_{thing}"
        piece(name, d[thing + "/P"] @ m[:3, :3].T + m[:3, 3], d[thing + "/C"], False)
        held.append(dict(node=name, who=h["person"], bone=h["bone"], **(dict(clip="snack", frames=[30, 62]) if thing == "crisp" else {})))
    o.j["scenes"] = [dict(name="room", nodes=top)]
    path = os.path.join(KIT, "room__a.glb")
    o.save(path)
    print("wrote", path, os.path.getsize(path), "triangles", tri, "nodes", len(o.j["nodes"]))

    # ---- room.json: today's, with what moved
    raw = open(find("room.json"), encoding="utf8").read()
    r = json.loads(raw)
    was = r["screen"]["centre"]
    r["screen"].update(centre=R["screen"]["centre"], normal=R["screen"]["normal"], corners=R["screen"]["corners"])
    for k, p in r["camera"]["poses"].items():
        if k == "F":
            p.update(dir=R["screen"]["normal"], look=R["screen"]["centre"])
        else:
            if k in PHONE:
                p["look"][0] = PHONE[k][0]
                p["distance_by_aspect"] = [[a, round(d * PHONE[k][1], 4) if a < 0.75 else d] for a, d in p["distance_by_aspect"]]
            if k == "R2_portrait":
                a, c = np.array(p["dir"]), np.array(r["camera"]["poses"]["R1_portrait"]["dir"])
                v = a + (c - a) * TURN
                p["dir"] = (v / np.linalg.norm(v)).round(5).tolist()
            p["from"] = was                                                                      # R1 and R2 stand where they stood, measured from where the screen's centre was
    r["lamp"]["light_at"] = R["lamp"]["light_at"]
    r["lamp"]["blender_watts"] = round(r["lamp"]["blender_watts"] * R["lamp"]["scale"] ** 3, 3)         # smaller, and so much nearer the table: any stronger and the middle of its pool is flat yellow
    g = r["reveal"]["pencil"]["groups"]["rest"]
    r["reveal"]["pencil"]["groups"]["rest"] = [x if x != "dm*" else "gm*" for x in g] + ["mug_*", "held_*"]
    del r["busts"]
    folk = []
    for who in ("gm", "p1", "p2", "p3", "p4"):
        s = R["seats"][who]
        m = np.array(s["matrix"])
        folk.append(dict(name=who, file=f"folk__{who}.glb", at=[round(s["at"][0] + ASIDE.get(who, 0), 4)] + s["at"][1:], yaw=round(float(np.degrees(np.arctan2(m[1, 0], m[0, 0]))), 4)))
    r["folk"], r["held"] = folk, held
    path = os.path.join(KIT, "room.json")
    ind = 1 if raw.startswith("{\n \"") else 2 if raw.startswith("{\n  \"") else None
    with open(path + ".new", "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(r, indent=ind, separators=None if ind else (",", ":")))
    os.replace(path + ".new", path)
    print("wrote", path, os.path.getsize(path))

    # ---- the room's own entry in the manifest
    path = os.path.join(KIT, "manifest.json")
    raw = open(path, encoding="utf8").read()
    man = json.loads(raw)
    v = man["slots"]["room"]["variants"]["a"]
    v.update(bytes=os.path.getsize(os.path.join(KIT, "room__a.glb")), triangles=tri, nodes="table_*, laptop (laptop_screen: the quad for the island picture), laptop_body, lamp_body, lamp_bulb, pencil_dice, bowl, p1..p4_sheet, mug_plate, mug_gm, held_<who>_<thing> (in the axes of the bone that carries it)", note="Beat 4; cues, camera, seats and what is held in room.json; the people are folk__*.glb")
    ind = 1 if raw.startswith("{\n \"") else 2 if raw.startswith("{\n  \"") else None
    with open(path + ".room", "w", encoding="utf8", newline="\r\n" if b"\r\n" in open(path, "rb").read() else "\n") as f:
        f.write(json.dumps(man, indent=ind, ensure_ascii="\\u" in raw, separators=None if ind else (",", ":")) + ("\n" if raw.endswith("\n") else ""))
    os.replace(path + ".room", path)


def scene():
    """The room as the page has it, for the record: one mesh a top node, beside the other v4 things."""
    import bpy

    import export_v4 as ex
    import glb_v4 as gw
    import stage_v4 as sg
    j, blob = gw.read(os.path.join(KIT, "room__a.glb"))
    name = "review_v4_room"
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        me = o.data
        assert o.name.startswith("v4_room"), o.name
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    mat = bpy.data.materials.get("v4_room") or bpy.data.materials.new("v4_room")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    a, p, q = n.new("ShaderNodeVertexColor"), n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeOutputMaterial")
    a.layer_name = "Col"
    p.inputs["Roughness"].default_value = 0.85
    l.new(a.outputs[0], p.inputs["Base Color"]), l.new(p.outputs[0], q.inputs[0])

    def local(x):
        L = np.eye(4)
        X, Y, Z, W = x.get("rotation", [0, 0, 0, 1])
        L[:3, :3] = np.array([[1 - 2 * (Y * Y + Z * Z), 2 * (X * Y - Z * W), 2 * (X * Z + Y * W)], [2 * (X * Y + Z * W), 1 - 2 * (X * X + Z * Z), 2 * (Y * Z - X * W)], [2 * (X * Z - Y * W), 2 * (Y * Z + X * W), 1 - 2 * (X * X + Y * Y)]]) * np.array(x.get("scale", [1, 1, 1]))
        L[:3, 3] = x.get("translation", [0, 0, 0])
        return L
    made = 0
    for t in j["scenes"][0]["nodes"]:
        P, Cc = [], []

        def walk(i, M):
            x = j["nodes"][i]
            M = M @ local(x)
            if "mesh" in x:
                for pr in j["meshes"][x["mesh"]]["primitives"]:
                    I = ex.values(j, blob, pr["indices"]).ravel()
                    v = ex.values(j, blob, pr["attributes"]["POSITION"]).astype(float)[I]
                    P.append(v @ M[:3, :3].T + M[:3, 3])
                    if "COLOR_0" in pr["attributes"]:
                        c = ex.values(j, blob, pr["attributes"]["COLOR_0"])
                        c = c.astype(float) / (np.iinfo(c.dtype).max if c.dtype.kind == "u" else 1)
                        Cc.append(c[I][:, :3])
                    else:
                        Cc.append(np.full((len(I), 3), 0.2))
            for c in x.get("children", []):
                walk(c, M)
        walk(t, np.eye(4))
        if not P:
            continue
        nm = j["nodes"][t]["name"]
        P, Cc = np.concatenate(P), np.concatenate(Cc)
        if not nm.startswith("held_"):
            P = P @ C[:3, :3]                                                                    # back to z up
        T = np.arange(len(P)).reshape(-1, 3)
        ok = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-10
        P, Cc = P[T[ok]].reshape(-1, 3), Cc[T[ok]].reshape(-1, 3)
        T = np.arange(len(P)).reshape(-1, 3)
        ob = sg.mesh("v4_room_" + nm, P.astype(np.float32), np.hstack([T, T[:, 2:]]), col, mat, None, False, Cc)
        assert not ob.data.validate(verbose=False), nm
        ob.location = (212 + (0.4 * made if nm.startswith("held_") else 0), 60 + (3 if nm.startswith("held_") else 0), 0)
        made += 1
    print("v4_room objects", made)


run = os.environ.get("GG_RUN", "") if "bpy" in sys.modules else ""
if run in ("pieces", "furniture", "scene"):
    dict(pieces=pieces, furniture=furniture, scene=scene)[run]()
elif __name__ == "__main__":
    write()
