"""The GM, p1 and p2 in the open scene, on copies of their extended rigs, and their pictures at the table.

    node live.mjs run gm_blend_v4.py GG_DO=put GG_WHO=gm                  builds review_v4_gm anew (its own things only)
    node live.mjs run gm_blend_v4.py GG_DO=room GG_WHO=gm GG_SHOT="rest:0 cheer:20"     seated, from the room's cameras
    node live.mjs run gm_blend_v4.py GG_DO=together GG_SHOT="0 90 170"    the three at rest, R1 and R2
    node live.mjs run gm_blend_v4.py GG_DO=save                           the file, or table_one.blend while someone is at work

Reads the room's pieces that the clips were staged with (v4_act_room_*); what is carried is copied for the picture and
taken away after it.
"""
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
OUT = os.path.join(HERE, "out", "v4")
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-models-v4"))
V, MINE = Vector, ("gm", "p1", "p2")


def env(k, d=""):
    return os.environ.get(k) or d


def build(who):
    assert who in MINE
    code = open(os.path.join(HERE, "blend_v4.py"), encoding="utf-8").read().split('\nput(os.environ["GG_WHO"])')[0]
    code = code.replace('"review_v4"', f'"review_v4_{who}"').replace("bpy.context.scene.collection.children.link(c)", '(bpy.data.collections.get("review_v4") or bpy.context.scene.collection).children.link(c)')
    ns = {"__name__": "v4_put"}
    exec(compile(code, "blend_v4.py", "exec"), ns)
    ns["put"](who)
    lens = bpy.data.objects.get(f"v4_{who}_lens")
    if lens:
        m = bpy.data.materials.get(f"v4_{who}_lens") or bpy.data.materials.new(f"v4_{who}_lens")
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value, p.inputs["Alpha"].default_value, p.inputs["Roughness"].default_value = (0.86, 0.94, 0.95, 1), 0.16, 0.08
        m.surface_render_method = "BLENDED"
        lens.data.materials.clear()
        lens.data.materials.append(m)
        lens.visible_shadow = False
    soft = bpy.data.objects.get(f"v4_{who}_soft")
    if soft:
        soft.visible_shadow = False


def body(who):
    return [o for o in bpy.data.objects if o.type == "MESH" and (o.name == f"v4_{who}" or o.name in (f"v4_{who}_soft", f"v4_{who}_lens"))]


class Seated:
    """The three on their seats for as long as the pictures take."""

    def __init__(self, who):
        import clip_core_v4 as c4
        self.c4, self.who, self.J = c4, who, json.load(open(os.path.join(OUT, "actions.json")))
        self.made, self.was = [], {}

    def __enter__(self):
        for w in self.who:
            r = bpy.data.objects[f"v4_{w}_rig"]
            self.was[w] = (r.matrix_world.copy(), r.hide_viewport)
            r.hide_viewport = False
            r.matrix_world = Matrix.Translation(self.c4.BASE) @ Matrix(self.J["room"]["seats"][w]["matrix"])
        for w, k in (("p1", "die"), ("p2", "mug")):
            if w in self.who:
                o = bpy.data.objects.new(f"v4_{w}_shown", bpy.data.objects["v4_act_room_" + k].data)
                bpy.data.collections[f"review_v4_{w}"].objects.link(o)
                r = bpy.data.objects[f"v4_{w}_rig"]
                o.parent, o.parent_type, o.parent_bone = r, "BONE", "hand.r"
                o.matrix_parent_inverse = Matrix.Translation((0, -r.data.bones["hand.r"].length, 0))
                o.matrix_basis = Matrix(self.J["figures"][w]["clips"]["rest"]["carries"]["place"])
                self.made.append(o)
        away = {"v4_act_room_mug" if "p2" in self.who else "", "v4_act_room_die" if "p1" in self.who else "", "v4_act_room_crisp", "v4_act_room_pencil"}
        self.objs = [o for w in self.who for o in body(w)] + self.made + [o for o in bpy.data.objects if o.name.startswith("v4_act_room_") and o.name not in away]
        bpy.context.view_layer.update()
        return self

    def play(self, w, clip, f):
        self.c4.play(bpy.data.objects[f"v4_{w}_rig"], bpy.data.actions[self.J["figures"][w]["clips"][clip]["action"]], f)

    def __exit__(self, *_):
        for o in self.made:
            bpy.data.objects.remove(o, do_unlink=True)
        for w, (m, h) in self.was.items():
            r = bpy.data.objects[f"v4_{w}_rig"]
            r.animation_data_clear()
            for pb in r.pose.bones:
                pb.matrix_basis.identity()
            r.matrix_world, r.hide_viewport = m, h
        bpy.context.view_layer.update()


def aim(c4, cam, J, which):
    p = J["room"]["camera"]["poses"][which]
    at = min(p["places"], key=lambda q: abs(q[0] - 1.78))[1]
    c4.look_from(cam, c4.BASE + V(at), c4.BASE + V(p["look"]), 32)


def seated(who, shots, path, size=(480, 270)):
    import review as rv
    s = bpy.context.scene
    was = s.frame_current
    rows = [[], [], [], []]
    try:
        with Seated([who]) as T:
            M = Matrix.Translation(T.c4.BASE) @ Matrix(T.J["room"]["seats"][who]["matrix"])
            with T.c4.studio(T.objs, 12) as cam:
                for q in shots:
                    clip, f = q.split(":")
                    T.play(who, clip, int(f))
                    for r, k in zip(rows, ("R1", "R2")):
                        aim(T.c4, cam, T.J, k)
                        r.append(T.c4.label(rv.shoot(None, size, "#4a3f39"), f"{k} {clip} {f}"))
                    for r, (az, el) in zip(rows[2:], ((0, 12), (145 if who == "gm" else 55, 16))):
                        a, e = math.radians(az), math.radians(el)
                        way = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                        T.c4.look_from(cam, M @ (V((0, -0.13, 0.93)) + way * 1.45), M @ V((0, -0.13, 0.93)), 34)
                        r.append(T.c4.label(rv.shoot(None, size, "#6b6058"), f"{clip} {f}"))
                T.c4.sheet(rows, path)
    finally:
        s.frame_set(was)
    print("wrote", path)


def together(frames, path, size=(960, 540)):
    import review as rv
    s = bpy.context.scene
    was = s.frame_current
    rows = []
    try:
        with Seated(MINE) as T, T.c4.studio(T.objs, 16) as cam:
            for q in frames:
                clip, f = q.split(":") if ":" in q else ("rest", q)
                for w in MINE:
                    T.play(w, clip if clip in T.J["figures"][w]["clips"] else "rest", None)
                s.frame_set(int(f))
                r = []
                for k in ("R1", "R2"):
                    aim(T.c4, cam, T.J, k)
                    r.append(T.c4.label(rv.shoot(None, size, "#4a3f39"), f"{k} {clip} {f}"))
                rows.append(r)
            T.c4.sheet(rows, path)
    finally:
        s.frame_set(was)
    print("wrote", path)


def save():
    left = [o.name for o in bpy.data.objects if o.name.startswith("v4_tmp_")] + [m.name for m in bpy.data.meshes if m.name.startswith("v4_tmp_")]
    if left:
        bpy.data.libraries.write(os.path.join(OUT, "table_one.blend"), {bpy.data.collections[f"review_v4_{w}"] for w in MINE}, fake_user=True)
        print("written to table_one.blend: someone's working meshes are in the scene", left[:3])
    else:
        bpy.ops.wm.save_mainfile()
        print("saved", bpy.data.filepath)


do, who = env("GG_DO"), env("GG_WHO")
if do == "put":
    build(who)
elif do == "room":
    seated(who, env("GG_SHOT").split(), os.path.join(PACK, who + "_seated.jpg"))
elif do == "together":
    together(env("GG_SHOT").split(), os.path.join(PACK, "table_one_together.jpg"))
elif do == "save":
    save()
