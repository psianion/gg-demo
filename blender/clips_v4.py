"""Motion for the story's figures: the table's five, hands that hold, faces, the goblin's resting clips.

    node live.mjs run clips_v4.py GG_RUN=clips GG_STEPS="room rest" GG_WHO="gm p1 p2 p3 p4" GG_PICS=

Steps: room (the table, for the pictures), rest (the five loops), act (their short acts), look (quick pictures).
Every step replaces its own things and may be run again. Nothing that was in the file is changed.
"""
import importlib
import json
import math
import os
import sys

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import clip_core_v4 as c4  # noqa: E402

importlib.reload(c4)
import clip_rolls_v4 as cr  # noqa: E402
import clip_check_v4 as cc  # noqa: E402

importlib.reload(cr)
import clip_seated_v4 as sd  # noqa: E402

importlib.reload(sd)
import clip_table_v4 as tb  # noqa: E402
import clip_hands_v4 as ch  # noqa: E402

importlib.reload(ch)
import clip_show_v4 as sw  # noqa: E402

importlib.reload(sw)
import clip_faces_v4 as fc  # noqa: E402

importlib.reload(fc)

V = Vector
E = os.environ
# the frames that show a hand reaching, closing, holding and letting go
STRIP = dict(goblin=dict(take_rope=(0, 11, 14, 18, 24, 30), haul_rope=(0, 6, 12, 16, 20, 23), tie_off=(0, 5, 9, 20, 36, 44), throw_rope=(0, 5, 9, 20, 25, 36, 42), draw_taper=(0, 4, 8, 12, 18, 24),
                         dip_taper=(0, 9, 16, 20, 26, 30), light_lantern=(0, 5, 14, 33, 46, 53, 57, 66), drag_sack=(0, 5, 9, 14), tip_sack=(0, 5, 9, 20, 40, 46, 50, 64), pick_up=(0, 15, 20, 24, 37, 54), shove=(0, 4, 7, 12, 16, 24),
                         haul_cloud=(0, 3, 6, 8, 10, 12), shake_cloud=(0, 6, 10, 13, 22, 40),
                         yawn=(0, 12, 20, 28, 36, 48, 58, 70), scratch=(0, 8, 14, 18, 21, 30, 50, 58), warm_hands=(0, 10, 20, 32, 42, 46, 62, 80), tap_foot=(0, 10, 17, 20, 25, 28, 50, 66), sniff=(0, 8, 12, 18, 30, 40, 50, 60)),
             **{w: dict(idle=(0, 5, 14, 24, 36), run=(0, 4, 7, 11), pull_up=(0, 7, 13, 17, 22), ready=(0, 4, 7, 12, 20), look_up=(0, 6, 12), dismay=(0, 5, 9, 14), cheer=(0, 8, 14, 22, 30), step=(0, 10, 20, 30), strike=(0, 4, 7, 11, 18, 24)) for w in c4.PARTY})
STAND = dict(goblin=(-1.6, 6), bard=(0.0, 6), fighter=(1.6, 6), monk=(3.2, 6), warlock=(4.8, 6))




def seated(who):
    return c4.bring(who, Matrix.Translation(c4.BASE) @ tb.seat(who))


def standing(who):
    k = bpy.data.objects[f"v3_{who}_rig"].matrix_world.to_scale().x
    x, y = STAND[who]
    return c4.bring(who, Matrix.Translation(c4.BASE + V((x, y, 0))) @ Matrix.Scale(k, 4))


def goblin(clips=None):
    standing("goblin")
    R, thick = c4.Rest(bpy.data.objects["v3_goblin_rig"]), ch.girth("goblin")
    at = (0.050, -0.005, -0.067)                             # his palm's hollow, where the taper and the cords lie
    stick, a = ch.wrap(R, "r", at, (0, 1, 0), 0.034, thick)
    cord, b = ch.wrap(R, "r", (at[0], at[1], -0.079), (0, 1, 0), ROPES["line"], thick)
    fit = {k: ch.wrap(R, "r", (x, 0, -r - 0.032), (0, 1, 0), r, thick, oppose=235) for (k, r), x in zip(ROPES.items(), (-0.040, -0.040, -0.035))}
    print("WRAP taper", a, "cord at the socket", b)
    for k, (g, gap) in fit.items():
        print("WRAP", k, "radius", ROPES[k], gap, [round(float(x)) for x in g])
    import goblin_anim as ga
    table = ch.goblin_hands(stick, cord, fit["dock"][0], fit["coil"][0], fit["line"][0])
    r, l = ch.climbing(ga.HANDS)
    table["climb"] = (r, l, [])
    for clip in clips or ch.clips_of("goblin"):
        r, l, holds = table[clip]
        C, act, _, was = ch.add_fingers("goblin", clip, r, l, 0.45 if clip in ("haul_cloud", "scurry") else 1.0)
        print("HANDS", act.name, C.n, "old curves", was, "differ", ch.same_as_today("goblin", clip)[0])
    import goblin_anim as ga_
    dock = lambda f, s: (ga_.ROPE_FROM, ga_.ROPE_ALONG)                                        # noqa: E731
    ropes = dict(shake_cloud=lambda f, s: (V((ga_.W_PARK.x, ga_.W_PARK.y, 1.0)), V((0, 0, 1))), haul_rope=dock, take_rope=dock, haul_cloud=lambda f, s: (ga_.ROPE_FROM, ga_.W_AIM), throw_rope=lambda f, s: (ga_.ROPE_FROM, ga_.W_AIM))
    for clip, line in ropes.items():
        if clips and clip not in clips:
            continue
        r = ROPES["dock" if clip in ("haul_rope", "take_rope") else "line"]
        bands = [(s, a, b, w) for s, a, b, w in table[clip][2] if w in ("rope", "line", "cord")]
        if clip == "take_rope":
            bands = [("l", 25, 30, "rope"), ("r", 26, 30, "rope")]
        print("REGRIP", clip, ch.regrip("goblin", clip, None, r, line, bands, at=(-0.040, 0, -r - 0.032))[1:])
    for clip, (ways, spread) in ch.turned_wrists().items():
        if not clips or clip in clips:
            print("TURNED", clip, ch.turn_wrists(clip, ways, spread)[1:])
    smooth_out("goblin", table, clips)
    for a in [a for a in bpy.data.actions if a.name.startswith("v4_goblin__") and a.name.split("__")[1] in (clips or table)]:
        got = ch.shut_lids("goblin", a, 40, fc.MEASURED["goblin"])
        if got:
            print("LIDS", a.name, *got)
        still_ = ch.turns_alone(a)
        if still_:
            print("LIDS SHIFT", a.name, still_)
    for clip, line in ropes.items():
        if not clips or clip in clips:
            r = ROPES["dock" if clip in ("haul_rope", "take_rope") else "line"]
            bands = [("l", 25, 30, 0), ("r", 26, 30, 0)] if clip == "take_rope" else [h for h in table[clip][2] if h[3] in ("rope", "line", "cord")]
            for h in bands:
                ch.hold_on("goblin", bpy.data.actions[f"v4_goblin__{clip}__regrip"], h[0], lambda C, f, s=h[0]: line(f, s), (-0.040, 0, -r - 0.032), h[1:3])
            print("HELD", clip, "off the rope by", max(ch.off_line("goblin", bpy.data.actions[f"v4_goblin__{clip}__regrip"], h[0], lambda C, f, s=h[0]: line(f, s), (-0.040, 0, -r - 0.032), h[1:3]) for h in bands))
    return table


GEAR = dict(fighter=((0.006, 0.028, -0.074), (-0.036, 0.936, 0.350), 0.026), warlock=((0.005, -0.001, -0.075), (-0.447, 0.894, -0.036), 0.021))


# the ropes he holds, radius in the rig's units (0.5021 m): the dock rope is world_assets.ROPE_R, 0.03 m, the same in rope__a.glb;
# the weather's line is the cylinder of 0.024 m in chips.ts; a strand of his belt coil is goblin_v3.coil, 0.0205 + 0.0028 units
ROPES = dict(dock=0.0598, line=0.0478, coil=0.0233)


def smooth_out(who, table, clips=None):
    """Jumps and wrung limbs mended in every copy: a limb solved again on its own joints, or left as today's clip has it."""
    for a in sorted((a for a in bpy.data.actions if a.name.startswith(f"v4_{who}__")), key=lambda a: a.name):
        clip = a.name.split("__")[1]
        if clip not in table or (clips and clip not in clips):
            continue
        again = a.name.endswith("__regrip")
        got = ch.mend(who, a, {"l", "r"} - {h[0] for h in table[clip][2]}, far=0.25 if again else 0.015,
                      bands=[h[:3] for h in table[clip][2]] + ([("l", 25, 30), ("r", 26, 30)] if clip == "take_rope" else []) if again else None)
        for k, v in got.items():
            print("MENDED", a.name, k, *v)
        got, left = ch.soften(who, a)
        if got or left:
            print("SOFTENED", a.name, got, "LEFT", left)


def party(who, clips=None):
    standing(who)
    R, thick = c4.Rest(bpy.data.objects[f"v3_{who}_rig"]), ch.girth(who)
    grip = ch.HILT
    if who in GEAR:
        at, way, r = GEAR[who]
        grip, gap = ch.wrap(R, "r", at, way, r, thick)
        print("WRAP", who, gap, [round(float(x)) for x in grip])
    strum = ch.STRUM
    if who == "bard":                                        # his fingers over the strings, not in the board
        C = ch.Clip("bard", "idle")
        lute, rig = bpy.data.objects["v3_bard_lute"], bpy.data.objects["v3_bard_rig"]
        D = C.moved(0, "chest") @ rig.matrix_world.inverted() @ lute.matrix_world
        tree = BVHTree.FromPolygons([D @ v.co for v in lute.data.vertices], [tuple(p.vertices) for p in lute.data.polygons])
        strum, room = ch.clear_of(R, "r", ch.STRUM, C.moved(0, "hand.r"), tree, thick, 0.004)
        print("STRUM clear of the board by", room)
    table = ch.party_hands(who, grip, strum)
    for clip in clips or ch.clips_of(who):
        r, l, holds = table[clip]
        C, act, _, was = ch.add_fingers(who, clip, r, l, 0.5 if clip == "run" else 1.0)
        print("HANDS", act.name, C.n, "old curves", was, "differ", ch.same_as_today(who, clip)[0])
    if who == "fighter":                                     # today's left hand meets the haft with its back: turned round to hold it
        at, way, r = GEAR[who]
        c, F, T, U = ch.frame_of(R, "r")
        p0, d0 = c + F * at[0] + T * at[1] + U * at[2], (F * way[0] + T * way[1] + U * way[2]).normalized()
        axe, rig = bpy.data.objects["v3_fighter_axe"], bpy.data.objects["v3_fighter_rig"]
        M = rig.matrix_world.inverted() @ axe.matrix_world
        along = [((M @ v.co) - p0).dot(d0) for v in axe.data.vertices]
        if sum(along) < 0:
            d0, along = -d0, [-x for x in along]             # toward the axe's head, where both thumbs point
        butt = min(along) + 0.10
        print("HAFT from", round(min(along), 2), "to", round(max(along), 2))
        haft = lambda C, f: (C.moved(f, "hand.r") @ p0, C.moved(f, "hand.r").to_3x3() @ d0)     # noqa: E731
        if not clips or "strike" in clips:
            print("BIND strike", ch.bind(who, "strike", "l", haft, (0.17, 0.75), at, land=11)[1:])
        for clip, band in dict(ready=(7, 20), run=(0, 14), pull_up=(0, 13)).items():
            if not clips or clip in clips:
                spans = [(butt, -0.17), (0.17, 0.75)]        # below his right hand, or above it: where his arm reaches better
                miss = [ch.regrip(who, clip, None, r, haft, [("l", *band, "axe")], "l", at, x)[1] for x in spans]
                best = spans[miss.index(min(miss))]
                print("REGRIP", clip, miss, best, ch.regrip(who, clip, None, r, haft, [("l", *band, "axe")], "l", at, best)[1:])
    if who == "monk":                                        # today his palm is in the hilt: the hand moved out to lie on it
        sword, rig = bpy.data.objects["v3_monk_sword"], bpy.data.objects["v3_monk_rig"]
        C0 = ch.Clip("monk", "idle")
        c, F, T, U = ch.frame_of(R, "l")
        M = C0.moved(0, "hips") @ rig.matrix_world.inverted() @ sword.matrix_world
        by = C0.moved(0, "hand.l") @ c
        near = np.array([M @ v.co for v in sword.data.vertices if (M @ v.co - by).length < 0.17])
        mid = near.mean(0)
        way = np.linalg.svd(near - mid)[2][0]
        r = float(np.percentile(np.linalg.norm((near - mid) - np.outer((near - mid) @ way, way), axis=1), 60))
        T0 = C0.moved(0, "hand.l").to_3x3() @ T
        way = V(way) if V(way).dot(T0) > 0 else -V(way)
        B = C0.moved(0, "hips").inverted()
        p0, d0 = B @ V(mid), B.to_3x3() @ way
        hilt, gap = ch.wrap(R, "l", (-0.010, 0, -r - 0.034), (0, 1, 0), r, thick, oppose=235)
        print("HILT radius", round(r, 3), gap)
        line = lambda C, f: (C.moved(f, "hips") @ p0, C.moved(f, "hips").to_3x3() @ d0)          # noqa: E731
        for clip in clips or ch.clips_of(who):
            C, act, _, _ = ch.add_fingers(who, clip, table[clip][0], [(0, hilt)], 0.5 if clip == "run" else 1.0)
            if clip == "cheer":                              # up past his head, by the outside
                print("FIST", ch.raise_fist("monk", act, "r", (0.10, 0.12, 0.645)))
            print("REGRIP", clip, ch.regrip(who, clip, None, r, line, [("l", 0, C.n, "hilt")], "l", (-0.010, 0, -r - 0.034))[1:])
    if who == "fighter" and (not clips or "cheer" in clips):   # at the top of it the blade hung before his face
        print("FACE", ch.show_face("fighter", "cheer", "r", "v3_fighter_axe", (9, 21), fade=9, seen_from=[(-7.04, -2.85, 4.0), (-6.0, -4.0, 4.0)],
                                   shift=[(-0.08, 0.28, 0.02), (-0.14, 0.24, 0.02), (-0.18, 0.32, 0.0), (-0.24, 0.30, -0.06), (-0.24, 0.40, -0.08)]))
    smooth_out(who, table, clips)
    if who == "fighter":
        if not clips or "strike" in clips:
            ch.hold_on(who, bpy.data.actions["v4_fighter__strike__regrip"], "l", haft, at, (0, 24))
        for clip, band in dict(ready=(7, 20), run=(0, 14), pull_up=(0, 13), strike=(0, 24)).items():
            if not clips or clip in clips:
                print("HELD", clip, "off the haft by", ch.off_line(who, bpy.data.actions[f"v4_fighter__{clip}__regrip"], "l", haft, at, band))
    return table


def make(who, clip, act, first=None):
    frames = act.solve()
    if first:
        tb.seal(first, frames)
    rig = seated(who)
    a = c4.write(rig, f"v4_{who}__{clip}", frames, act.loop)
    print("CLIP", a.name, act.n, "loop" if act.loop else "", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in act.fault.items()}, "CLASH", tb.clash(act), "STEP", tb.steps(act))
    return frames


def room_view(cam, which="R1"):
    """The story's camera at the room's two framings (room.json, a wide window)."""
    S = V((-0.1, -0.12688, 0.87006))
    d, look, k = {"R1": ((-0.31827, -0.93609, 0.14977), (-0.1, 0.33312, 0.85006), 1.5309), "R2": ((-0.41964, -0.89629, 0.14341), (-0.07, 0.33312, 0.85006), 1.4544),
                  "P1": ((-0.44141, -0.80257, 0.40129), (-0.1, 0.27312, 0.62006), 3.2518), "P2": ((-0.53041, -0.75824, 0.37912), (-0.07, 0.27312, 0.62006), 3.0892)}[which]
    c4.look_from(cam, c4.BASE + S + V(d) * k, c4.BASE + V(look), 32)


def stage(who, props=True):
    objs = [o for w in who for o in c4.body(w)]
    if props:
        theirs = {"v4_act_room_" + p for w, (p, _) in sd.CARRY.items() if w not in who}
        objs += [o for o in bpy.data.objects if o.name.startswith("v4_act_room_") and o.name not in theirs | {"v4_act_room_crisp"}]
    return objs


def hand_view(cam, who, s, az, el, dist=0.62, fov=24):
    """Close on a hand, where it is now; az round from the person's own front."""
    rig = bpy.data.objects[f"v4_act_{who}_rig"]
    k = rig.matrix_world.to_scale().x
    at = rig.matrix_world @ rig.pose.bones[f"middle.1.{s}"].head
    a, e = math.radians(az), math.radians(el)
    way = rig.matrix_world.to_3x3().normalized() @ V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    c4.look_from(cam, at + way * dist * (k if k < 0.99 else 1), at, fov)


def seat_view(cam, who, az, el, at=(0, -0.13, 0.90), dist=1.55, fov=30):
    M = Matrix.Translation(c4.BASE) @ tb.seat(who)
    a, e = math.radians(az), math.radians(el)
    way = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    c4.look_from(cam, M @ (V(at) + way * dist), M @ V(at), fov)


def shots(who, clip, frames, views, size, path, props=True, others=()):
    """Rows of pictures, one row a view: views are functions that aim the camera."""
    import review as rv
    s = bpy.context.scene
    was = s.frame_current
    act = bpy.data.actions[f"v4_{who}__{clip}"]
    rig = bpy.data.objects[f"v4_act_{who}_rig"]
    rows = [[] for _ in views]
    try:
        with c4.studio(stage([who] + list(others), props), 8) as cam:
            crisp = bpy.data.objects["v4_act_room_crisp"]
            for f in frames:
                c4.play(rig, act, f)
                crisp.hide_render = not (clip == "snack" and sd.CRISP_AT[0] <= f <= sd.CRISP_AT[1])
                for r, v in zip(rows, views):
                    v(cam)
                    r.append(c4.label(rv.shoot(None, size, "#6b6058"), f"{f}"))
    finally:
        s.frame_set(was)
    c4.sheet(rows, path)


STORY_FROM = (-0.1, -0.12688, 0.87006)                     # the screen's centre where room_v2 has it: the story's cameras are measured from it
STORY = V((-0.1, -0.12688, 0.87006)) + V((-0.31827, -0.93609, 0.14977)) * 1.5309      # where the page's camera stands for the room, a wide window


def person_strip(who, clip, frames, path, size=(300, 300)):
    """Across a clip: from the story's camera, closed in on the person, and from their own front with the lamp and laptop away."""
    import review as rv
    s = bpy.context.scene
    was = s.frame_current
    act, rig = bpy.data.actions[f"v4_{who}__{clip}"], bpy.data.objects[f"v4_act_{who}_rig"]
    lamp, lap, crisp = (bpy.data.objects["v4_act_room_" + k] for k in ("lamp", "laptop", "crisp"))
    rows = [[], [], []]
    at = Matrix.Translation(c4.BASE) @ tb.seat(who) @ V((0.03, -0.14, 0.93) if who != "gm" else (-0.02, -0.34, 0.90))
    try:
        with c4.studio(stage([who]) + [crisp], 8) as cam:
            for f in frames:
                c4.play(rig, act, f)
                crisp.hide_render = not (clip == "snack" and sd.CRISP_AT[0] <= f <= sd.CRISP_AT[1])
                lamp.hide_render = lap.hide_render = False
                c4.look_from(cam, c4.BASE + STORY, at, 24 if who != "gm" else 42)
                rows[0].append(c4.label(rv.shoot(None, size, "#4a3f39"), f"{f}"))
                lamp.hide_render = lap.hide_render = who != "gm"
                seat_view(cam, who, 0, 12, dist=1.6)
                rows[1].append(c4.label(rv.shoot(None, size, "#6b6058"), f"{f}"))
                seat_view(cam, who, 65, 18, dist=1.6)
                rows[2].append(c4.label(rv.shoot(None, size, "#6b6058"), f"{f}"))
    finally:
        lamp.hide_render = lap.hide_render = False
        s.frame_set(was)
    c4.sheet(rows, path)


def face_sheet(who, path, size=(230, 230)):
    """Each face clip at its extreme, close, from the front and from the side a little."""
    import review as rv
    s = bpy.context.scene
    was, rig = s.frame_current, bpy.data.objects[f"v4_act_{who}_rig"]
    k = rig.matrix_world.to_scale().x * rig.data.bones["head"].length
    rows = [[], []]
    try:
        with c4.studio(c4.body(who), 8) as cam:
            for clip, f in [("blink", 0)] + [(c, x[2]) for c, x in fc.faces().items()]:
                c4.play(rig, bpy.data.actions[f"v4_{who}__{clip}"], f)
                e = [rig.matrix_world @ rig.pose.bones["eye." + q].head for q in "lr"]
                at = (e[0] + e[1]) / 2 - V((0, 0, k * 0.16))
                front = rig.matrix_world.to_3x3().normalized() @ V((0, -1, 0))
                for r, az in zip(rows, (0, -35)):
                    c4.look_from(cam, at + Matrix.Rotation(math.radians(az), 3, "Z") @ front * k * (5.2 if who in c4.TABLE else 4.3) + V((0, 0, k * 0.1)), at, 16)
                    r.append(c4.label(rv.shoot(None, size, "#8d8579"), "rest" if (clip, f) == ("blink", 0) else clip, 13))
    finally:
        s.frame_set(was)
    c4.sheet(rows, path)


def all_in(frames, path, size=(960, 460), which=("R1",), clips=None):
    import review as rv
    s = bpy.context.scene
    was = s.frame_current
    rows = []
    try:
        with c4.studio(stage(c4.TABLE), 12) as cam:
            for f in frames:
                for w in c4.TABLE:
                    a = bpy.data.actions[f"v4_{w}__" + (clips or {}).get(w, "rest")]
                    c4.play(bpy.data.objects[f"v4_act_{w}_rig"], a, None)
                s.frame_set(f)
                r = []
                for k in which:
                    room_view(cam, k)
                    r.append(c4.label(rv.shoot(None, size, "#4a3f39"), f"{k} {f}"))
                rows.append(r)
    finally:
        s.frame_set(was)
    c4.sheet(rows, path)


def book():
    """actions.json: every clip made here, who it is for and what the page and the exporters need to know about it."""
    import goblin_anim as ga
    out = dict(fps=24, made_by="blender/clips_v4.py", figures={}, notes=NOTES, room=room_book())
    said, _ = {}, None
    said["goblin"] = {k: v[2] for k, v in ch.goblin_hands(ch.ROPE, ch.ROPE).items()}
    on, off = ga.HANDS
    said["goblin"]["climb"] = [("l", round(on * 24) % 24, round(off * 24) % 24, "peg"), ("r", round((on - 0.5) * 24) % 24, round((off - 0.5) * 24) % 24, "peg")]
    for w in c4.PARTY:
        said[w] = {k: v[2] for k, v in ch.party_hands(w, ch.G()).items()}
    for w in ("goblin",) + c4.PARTY + c4.TABLE:
        clips = {}
        for a in sorted((a for a in bpy.data.actions if a.name.startswith(f"v4_{w}__")), key=lambda a: a.name):
            clip = a.name.split("__", 1)[1]
            plain, n = clip.replace("__regrip", ""), int(a.frame_end)
            e = dict(action=a.name, frames=n, seconds=round(n / 24, 3), loop=bool(a.use_cyclic))
            if plain in fc.faces():
                e.update(kind="face", extreme=fc.faces()[plain][2], use=fc.faces()[plain][3])
            elif w in c4.TABLE:
                e.update(kind="table", use=REST_USE[w] if clip == "rest" else sd.ACTS[(w, clip)][1])
            elif plain in fc.RESTS:
                e.update(kind="resting", use=fc.RESTS[plain][1])
            else:
                e.update(kind="today's clip with hands" if clip == plain else "today's clip, arms solved again to hold", copy_of=ch.today(w, plain).name)
                h = said[w].get(plain, [])
                if h:
                    e["holds"] = [dict(hand=s, closed=int(x), opens=int(y), what=t) for s, x, y, t in h]
            carried = [o for o in bpy.data.objects if o.name.startswith("v4_act_room_") and o.parent and o.parent.name == f"v4_act_{w}_rig"]
            for o in carried:
                thing = o.name[12:]
                if e["kind"] == "face" or (thing == "crisp") != (clip == "snack"):
                    continue
                e["carries"] = dict(thing=thing, bone=o.parent_bone, place=[[round(x, 5) for x in r] for r in o.matrix_basis])
                if thing == "crisp":
                    e["carries"]["frames"] = list(sd.CRISP_AT)
            clips[clip] = e
        for clip in [c for c in clips if c.endswith("__regrip")]:         # the one to use goes under the clip's name, the plain copy beside it
            e, name = clips.pop(clip), clip.replace("__regrip", "")
            clips[name] = dict(e, plain=clips[name]["action"])
        for e in clips.values():
            fast = {b: v[0] for b, v in cc.turns(bpy.data.actions[e["action"]]).items() if v[0] > cc.LIMIT}
            if fast:
                e["over_30_degrees_a_frame"] = fast
            moved = set()
            for f in ch.bag_of(bpy.data.actions[e["action"]]).fcurves:
                b = f.data_path.split('"')[1].split(".")[0]
                if b in ("lid", "lid_low", "eye") and np.ptp([k.co.y for k in f.keyframe_points]) > 1e-4:
                    moved.add("eyes" if b == "eye" else "lids")
            e["moves"] = sorted(moved)
        out["figures"][w] = dict(rig=f"v3_{w}_rig", bones=len(bpy.data.objects[f"v4_act_{w}_rig"].data.bones), lid_shuts_at=fc.lids(w)[0], lid_measured="on the v4 head" if w in fc.MEASURED else "NOT YET MEASURED: the v3 head's angle, not final", clips=clips)
    R = c4.Rest(bpy.data.objects["v3_goblin_rig"])
    c, F, T, U = ch.frame_of(R, "l")
    p = R.m["hand.l"].inverted() @ (c + F * 0.050 - T * 0.005 - U * 0.067)
    out["figures"]["goblin"]["hollow_of_left_hand"] = dict(bone="hand.l", at=[round(x, 4) for x in p], note="the bone's own axes, rig units: where a line lies in his left palm, as grip.r is for his right")
    path = os.path.join(c4.OUT, "actions.json")
    json.dump(out, open(path, "w", encoding="utf8"), indent=1)
    print("BOOK", {w: len(f["clips"]) for w, f in out["figures"].items()}, os.path.getsize(path))


REST_USE = dict(gm="Right hand at work on the trackpad, left drumming by his mug, then at his beard; looks from the screen to one player and another.",
                p1="Cheek on her fist, elbow on the table; a die turning in her other fingers, once held up to be looked at.",
                p2="Sits tall, both hands about a mug; one drink from it, the other hand flat on the table.",
                p3="The pencil at her chin; writes two lines; tucks her hair back while the pencil wags; thinks again.",
                p4="Sat back behind one forearm, rattling dice in his fist, now by his ear; opens the hand for a look.")
def room_book():
    """Where everything in the room stands for these clips, as room_v2.py's own coordinates and what has to move from there."""
    rows = lambda m: [[round(x, 5) for x in r] for r in m]                                     # noqa: E731
    vec = lambda v: [round(x, 5) for x in v]                                                   # noqa: E731
    move = lambda a, b: rows(Matrix.Translation((b[0] - a[0], b[1] - a[1], 0)))                # noqa: E731
    lap = tb.LAP_M @ Matrix.Translation((-tb.LAP_WAS[0], -tb.LAP_WAS[1], 0))
    lamp = tb.lamp_place()
    was = json.load(open(os.path.join(os.path.dirname(c4.OUT), "kit", "room.json"), encoding="utf8"))
    corners, normal = [V(c) for c in was["screen"]["corners"]], V(was["screen"]["normal"])
    c0 = V(STORY_FROM)
    poses = {}
    for k, q in was["camera"]["poses"].items():
        if k == "F":
            poses[k] = dict(measured_from=vec(lap @ c0), dir=vec(lap.to_3x3() @ normal), look=vec(lap @ c0), distance="cover")
        else:
            poses[k] = dict(measured_from=vec(c0), dir=q["dir"], look=q["look"], distance_by_aspect=q["distance_by_aspect"], places=[[a, vec(c0 + V(q["dir"]) * d)] for a, d in q["distance_by_aspect"]])
    top = tb.the_crisp()
    own = dict(mug=Matrix.Rotation(math.radians(-100), 4, "Z") @ Matrix.Translation((0.33, -0.20, -tb.TOP)), pencil=Matrix.Rotation(math.radians(-64), 4, "Z") @ Matrix.Translation((-0.10, -0.475, -tb.TOP - 0.0052)),
               die=Matrix.Translation((0.30, -0.46, -tb.TOP - 0.014)), crisp=Matrix.Translation(-top))
    whose = dict(mug=("v2_room_snacks", "p2", "the yellow mug at (-0.33, 0.20)", ["all of p2's clips"]), pencil=("v2_room_sheets", "p3", "the pencil at (0.10, 0.475) on her sheet", ["all of p3's clips"]),
                 die=("v2_room_sheets", "p1", "the eight-sided die at (-0.30, 0.46)", ["all of p1's clips"]), crisp=("v2_room_snacks", "p4", "the crisp at (%.3f, %.3f, %.3f), on his side of the bowl" % tuple(top), ["snack, frames %d to %d; in the bowl otherwise" % sd.CRISP_AT]))
    held = {}
    for k, m in own.items():
        o = bpy.data.objects["v4_act_room_" + k]
        held[k] = dict(cut_from=whose[k][0], piece=whose[k][2], person=whose[k][1], when=whose[k][3], room_to_own=rows(m), bone=o.parent_bone, own_to_bone=rows(o.matrix_basis))
    light = V(was["lamp"]["light_at"])
    return dict(
        axes="room metres as in room_v2.py and room.json: x right as the GM sits, y away from him, z up, the floor under the table's middle at the origin. Every matrix is given as rows, column vectors, and is applied to points in these coordinates.",
        table=dict(top_z=tb.TOP, radius=0.60, moved=False),
        laptop=dict(objects=["v2_room_laptop", "the screen's face with it"], base_middle_was=[*tb.LAP_WAS, tb.TOP], base_middle=[*tb.LAPTOP["at"], tb.TOP], yaw_degrees=tb.LAPTOP["yaw"], matrix=rows(lap),
                    trackpad_top_middle=vec(sd.pad(0, 0)), why="his right elbow bends and his wrist lies by the table's edge; the lid clears every face from R1 and R2"),
        screen=dict(centre=vec(lap @ c0), normal=vec(lap.to_3x3() @ normal), corners=[vec(lap @ c) for c in corners], corner_order=was["screen"]["corner_order"], size=was["screen"]["size"]),
        camera=dict(fov_vertical=was["camera"]["fov_vertical"], poses=poses,
                    note="room.json measures every pose from the screen's centre, which has moved. R1, R2 and their portrait ones stay where they stand in the room today: measure them from the old centre (measured_from), or use places ([aspect, point]). Only F, which looks into the screen, goes with the laptop."),
        lamp=dict(objects=["v2_room_lamp", "its bulb and its light with it"], foot_was=[*tb.LAMP_WAS, tb.TOP], foot=[*tb.LAMP["at"], tb.TOP], turned_degrees=tb.LAMP["turn"], scale=tb.LAMP["scale"], matrix=rows(lamp), light_at_was=vec(light), light_at=vec(lamp @ light),
                  why="crosses no face from R1, R2, half way between them, or their portrait ones, at any aspect in room.json from 0.46 to 1.6, in any rest or act"),
        mugs_moved=dict(red=dict(was=list(tb.MOVED[0]), at=list(tb.MOVED[1]), matrix=move(*tb.MOVED), why="p1 leans where it stands today"),
                        green=dict(was=list(tb.GREEN[0]), at=list(tb.GREEN[1]), matrix=move(*tb.GREEN), why="the laptop stands there now")),
        stays=["the teal mug at (0.375, 0.400)", "the purple mug at (0.505, 0.195)", "the bowl at (0.30, 0.10)", "the sheets, the plate and the loose dice, less the pieces under held"],
        held=held, held_note="Take the piece out of its mesh, apply room_to_own to it, and make it a child of the bone with own_to_bone, which is in the bone's own axes at its head, in metres (in Blender a bone's child hangs from its tail: move it back by the bone's length). At frame 0 of the rest it is in the hand; it rides there through every clip of that person.",
        seats={w: dict(at=[*tb.SEAT[w][0], 0], faces=[*tb.SEAT[w][1], 0], matrix=rows(tb.seat(w))) for w in c4.TABLE},
        seats_note="The matrix is the rig object's: feet on the floor, a person's own -y toward what they face. Where somebody is off the middle of their seat, it is in the keys of the root bone.")


NOTES = [
    "A clip's name is the part after the double underscore. Every frame is a key on the bones made here; what does not move has two.",
    "action is the one to use: the __regrip one wherever there is one (the arms solved again so that the hands hold), and then plain names the copy without that.",
    "A copy of today's clip has today's body and finger curves more. Where a limb jumped or was wrung it is solved again on its own joints: hands and feet stay within 3 cm of today's at every frame, no forearm rolls past 90 degrees. A jump that could not go without harm is today's own and is listed under over_30_degrees_a_frame.",
    "The fighter's strike: body, legs and head are today's at every frame, and the blow lands on frame 11 as today; only the arms differ. His cheer lifts the axe up and back from his shoulder, his hand out beside his head, so that hand, arm and haft leave his face clear from the front and from the story's camera; the monk's takes the fist up by the outside, past his head. Those two hands are moved from today's on purpose.",
    "lid_shuts_at is where the upper lid shuts; lid_measured says whether it was read on the v4 head. Every full blink of the goblin's clips closes to his.",
    "The goblin's holds are fitted to the dock rope (0.03 m in radius: world_assets.ROPE_R, and the ring of rope__a.glb), the weather's line (0.024 m: the cylinder in chips.ts) and a strand of his belt coil (0.0117 m: goblin_v3.coil).",
    "A table act starts and ends in frame 0 of that person's rest. A face clip keys only face bones and starts and ends at their rest, so it can be added on top.",
    "moves lists eyes and lids where a clip turns them. blink, slow_blink and the glances turn only lids and eyes, about their own middles, and shift nothing. Laid over a clip that moves the lids too, at full weight, the two are averaged and the eye half closes: there the blink has to be added to what the clip does. That is so for every rest and act of the table (their lids follow the eyes; they never blink) and for nearly all of the goblin's clips (which blink by themselves). The party's clips touch neither eyes nor lids.",
    "room.held says how the thing is cut out and hung; carries.place is a matrix (rows) in the axes of the carrying bone at its head, in metres; the thing's own middle is: mug, its foot; pencil, 0.0 between point (+x) and end; die and crisp, their middle.",
    "p2's aside and p3's aside are one exchange: start both together.",
]


def keep():
    """Saves the file, unless somebody's working meshes are in it; then only what is ours goes to clips.blend."""
    bpy.context.scene.frame_set(0)
    if not any(o.name.startswith("v4_tmp_") for o in bpy.data.objects):
        bpy.ops.wm.save_mainfile()
        print("SAVED", bpy.data.filepath)
        return
    ours = {a for a in bpy.data.actions if a.name.startswith("v4_") and "__" in a.name} | {bpy.data.collections[c4.COL]}
    bpy.data.libraries.write(os.path.join(c4.OUT, "clips.blend"), ours, fake_user=True)
    print("WRITTEN clips.blend", len(ours))


def main():
    steps, who = E.get("GG_STEPS", "").split(), (E.get("GG_WHO") or " ".join(c4.TABLE)).split()
    if "room" in steps:
        for w in c4.TABLE:
            seated(w)
        tb.room()
    if "rest" in steps:
        for w in who:
            act = sd.RESTS[w]()
            make(w, "rest", act)
            if w in sd.CARRY:
                p, bone, M = sd.hold(w, act)
                tb.hang(bpy.data.objects["v4_act_room_" + p], bpy.data.objects[f"v4_act_{w}_rig"], bone, M)
    if "act" in steps:
        firsts = {}
        for (w, clip), (fn, _) in sd.ACTS.items():
            if w in who and clip in (E.get("GG_CLIPS") or clip).split():
                if w not in firsts:
                    first = sd.RESTS[w]().solve()
                    firsts[w] = {b: ms[0].copy() for b, ms in first.items()}
                act = fn()
                make(w, clip, act, firsts[w])
                if clip == "snack":
                    p, bone, M = sd.hold(w, act, "crisp", "l", 36)
                    tb.hang(bpy.data.objects["v4_act_room_crisp"], bpy.data.objects[f"v4_act_{w}_rig"], bone, M)
    if "goblin" in steps:
        goblin((E.get("GG_CLIPS") or "").split() or None)
    if "look" in steps:
        out = E["GG_OUT"]
        for w in who:
            clip = E.get("GG_CLIP") or "rest"
            fr = [int(x) for x in E["GG_FRAMES"].split(",")]
            views = [lambda cam, a=a, w=w: seat_view(cam, w, *a) for a in [tuple(float(x) for x in v.split(",")) for v in E.get("GG_VIEWS", "0,8 -50,20").split()]]
            if E.get("GG_HAND"):
                views = [lambda cam, a=a, w=w: hand_view(cam, w, *a) for a in [(v.split(",")[0], *[float(x) for x in v.split(",")[1:]]) for v in E["GG_HAND"].split()]]
            shots(w, clip, fr, views, tuple(int(x) for x in (E.get("GG_SIZE") or "300,300").split(",")), os.path.join(out, f"{w}_{clip}.jpg"))
    if "party" in steps:
        for w in who if E.get("GG_WHO") else c4.PARTY:
            party(w, (E.get("GG_CLIPS") or "").split() or None)
    if "face" in steps:
        for w in who if E.get("GG_WHO") else fc.WHO:
            rig = seated(w) if w in c4.TABLE else standing(w)
            print("FACE", w, [a.name for a in fc.make_faces(w, rig)], "lid shuts at", fc.lids(w)[0])
    if "still" in steps:
        rig, first = standing("goblin"), fc.start_pose()
        for clip, (fn, _) in fc.RESTS.items():
            if clip in (E.get("GG_CLIPS") or clip).split():
                act = fn()
                frames = act.solve()
                tb.seal(first, frames, 6, 10)
                a = c4.write(rig, f"v4_goblin__{clip}", frames)
                print("STILL", a.name, act.n, act.fault, tb.steps(act))
    if "strip" in steps:
        w = who[0]
        for clip in E["GG_CLIPS"].split():
            fr = (STRIP.get(w, {}).get(clip.replace("__regrip", "")) or [0]) if not E.get("GG_AT") else [int(x) for x in E["GG_AT"].split(",")]
            rows = sw.whole(w, clip, fr, None, size=(260, 260)) + sw.hands(w, clip, fr, None, size=(260, 200))
            c4.sheet(rows, os.path.join(E["GG_OUT"], f"{w}_{clip}.jpg"))
    if "hands" in steps or "whole" in steps:
        w, clip, fr = who[0], E["GG_CLIP"], [int(x) for x in E["GG_FRAMES"].split(",")]
        if "hands" in steps:
            sw.hands(w, clip, fr, os.path.join(E["GG_OUT"], f"hands_{w}_{clip}.jpg"), sides=E.get("GG_HAND") or "rl")
        if "whole" in steps:
            sw.whole(w, clip, fr, os.path.join(E["GG_OUT"], f"whole_{w}_{clip}.jpg"))
    if "book" in steps:
        book()
    if "keep" in steps:
        keep()
    if "people" in steps:
        for w in who:
            for clip in ["rest"] + [c for (x, c) in sd.ACTS if x == w]:
                n = int(bpy.data.actions[f"v4_{w}__{clip}"].frame_range[1])
                k = 9 if clip == "rest" else 8
                fr = [round(n * i / k) for i in range(k)] if clip == "rest" else [round(n * (0.02 + 0.92 * (i / (k - 1)) ** 1.15)) for i in range(k)]
                person_strip(w, clip, fr, os.path.join(E["GG_OUT"], f"{w}_{clip}.jpg"))
    if "faces" in steps:
        for w in who if E.get("GG_WHO") else fc.WHO:
            face_sheet(w, os.path.join(E["GG_OUT"], f"face_{w}.jpg"))
    if "all" in steps:
        all_in([int(x) for x in E["GG_FRAMES"].split(",")], os.path.join(E["GG_OUT"], "all.jpg"), which=(E.get("GG_VIEWS") or "R1").split(), size=tuple(int(x) for x in (E.get("GG_SIZE") or "960,460").split(",")),
               clips={w: E["GG_CLIP"] for w in c4.TABLE if E.get("GG_CLIP") and f"v4_{w}__{E['GG_CLIP']}" in bpy.data.actions})


if __name__ == "__main__" or E.get("GG_RUN") == "clips":
    E["GG_RUN"] = ""
    main()
