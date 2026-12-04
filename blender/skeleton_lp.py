"""The Encounters monster (plan 4c): one undead skeleton in the low-poly look of the island, about 1.25 m (the goblin is
1.1 m), no base, on the KayKit skeleton rig the goblin and the party stand on, so goblin_anim.Body poses it.

    node live.mjs run skeleton_lp.py GG_STEPS="build glb sheet" GG_NAME=skeleton_lp GG_CLIPS=
    node live.mjs run skeleton_lp.py GG_STEPS="build clips kit" GG_NAME=skeleton_lp GG_CLIPS=
    node live.mjs run skeleton_lp.py GG_STEPS=strip GG_NAME=skeleton_lp GG_CLIPS="rise rattle"      (after build clips, same session)

    GG_STEPS    build   the figure from the KayKit Skeletons pack (Skeleton_Minion, CC0), cut down and put through the
                        kit's facet() look, into out/lib/skeleton_lp.blend (collection "skeleton")
                measure the numbers the clips stand on (SINK, BALL, JAW_AXIS, the skull's width)
                clips   its five clips (SK_CLIPS), baked onto it and written into the library file with it
                kit     out/kit/skeleton__a.glb with the clips, and its entry in out/kit/manifest.json
                strip   a strip of eight frames of each clip named (GG_CLIPS, all if empty), out/look/encounters/strip_<clip>.png
                glb     out/work/skeleton__a.glb, the figure alone and no clips, for its size
                sheet   it beside the goblin, three-quarter, front and side, by day: out/look/encounters/<name>.png
    Pass every GG_ value each time: the open session remembers the last ones.

The pack's own figure keeps its shapes and its rig; what changes: each part is cut down (RATIO), every face takes one
flat colour (dull bone, darker at the joints and in the recesses, its belt and cloak as faded rags), and the pack's
glowing eyes become a light that is out by day, as the mushrooms' spots are: switch "sockets" (sockets(k) turns it
up). The jaw is given a bone of its own ("jaw", under "head") for the clack in its idle.
"""
import importlib
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import figures  # noqa: E402
import goblin_lp as gl  # noqa: E402
import goblin_mini as gm  # noqa: E402
import kit  # noqa: E402
import world_assets as wa  # noqa: E402

TALL = 1.25                                              # metres, the top of the skull
SOURCE = "Skeleton_Minion"
# how each part is cut down: faces nearly in one plane merged (degrees), then, where it says less than 1, collapsed to
# that share of what is left; the glowing eyes are kept as they are. The pack's cape is left off: it hid the ribs.
FLAT = 6.0
RATIO = dict(Body=0.30, ArmLeft=0.35, ArmRight=0.35, LegLeft=0.35, LegRight=0.35, Head=0.75, Jaw=1.0)
DROP = {"Cloak"}
COLOURS = dict(bone_hi="#d6cdb3", bone="#bcae8b", bone_lo="#978866", joint="#6d5f4b", ink="#231b1b",
               rag="#62544a", rag_lo="#44392f")
JOINTS = ("upperarm", "lowerarm", "wrist", "upperleg", "lowerleg", "foot", "head")      # darker round these, both sides
JOINT_R = 0.085                                          # rig units (the pack figure is 2.17 of them tall)
SOCKETS = dict(color=(0.55, 0.92, 1.0), strength=4.0)    # a cold light, apart from the mushrooms' green
LIB = os.path.join(kit.OUT, "lib", "skeleton_lp.blend")
GLB = os.path.join(kit.OUT, "work", "skeleton__a.glb")
LOOK = os.path.join(kit.OUT, "look", "encounters")


def C(name):
    return gm.rgb(COLOURS[name])


def sockets(k):
    """The eyes' light: 0 out (the dark of the sockets), 1 lit."""
    for m in bpy.data.materials:
        if m.get("glow") == "sockets":
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = m["lit"] * k


# ---------------------------------------------------------------- the figure
def part_of(o):
    return o.name.split("_")[-1].split(".")[0]


def colour_faces(o, joints, rng):
    """Each face its colour, from the pack texture under it and where it lies: into the "Base" layer facet() reads."""
    me = o.data
    m = me.materials[0] if me.materials else None
    tex = next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), None) if m and m.use_nodes else None
    uv = me.uv_layers.active
    base = me.color_attributes.new("Base", "FLOAT_COLOR", "CORNER")
    cloak = part_of(o) == "Cloak"
    counts = dict(bone=0, joint=0, ink=0, rag=0)
    for p in me.polygons:
        if tex is not None and uv is not None:
            at = [uv.data[i].uv for i in p.loop_indices]
            t = wa.texel(tex.image, sum(q.x for q in at) / len(at), sum(q.y for q in at) / len(at))
        else:
            t = (0.7, 0.5, 0.3)
        r, g, b = (float(x) for x in t)
        if cloak or (r > 0.25 and g < 0.2):              # the pack's dark red cloth: belt, loincloth, cloak
            c, kind = (C("rag_lo") if rng.random() < 0.35 else C("rag")), "rag"
        elif max(r, g, b) < 0.15:                        # sockets, the nose, between the ribs
            c, kind = C("ink"), "ink"
        else:
            k = min(1.0, max(0.0, (g - 0.36) / (0.68 - 0.36)))
            c = wa.ramp(k, C("bone_lo"), C("bone"), C("bone_hi"))
            centre = o.matrix_world @ p.center
            near = min((centre - j).length for j in joints)
            dark = 0.65 * gl.smooth(1 - near / JOINT_R)
            c, kind = gl.mix(c, C("joint"), dark), ("joint" if dark > 0.3 else "bone")
        counts[kind] += 1
        for i in p.loop_indices:
            base.data[i].color = (*c, 1.0)
    return counts


def jaw_bone(rig, jaw):
    """A bone of its own for the jaw, hinged at the back of its top, and the jaw's skin on it alone."""
    zs = [(jaw.matrix_world @ v.co) for v in jaw.data.vertices]
    top, back = max(v.z for v in zs), max(v.y for v in zs)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones.new("jaw")
    eb.head, eb.tail = (0, back - 0.06, top - 0.04), (0, back - 0.26, top - 0.10)
    eb.parent = rig.data.edit_bones["head"]
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    for vg in list(jaw.vertex_groups):
        jaw.vertex_groups.remove(vg)
    jaw.vertex_groups.new(name="jaw").add(list(range(len(jaw.data.vertices))), 1.0, "REPLACE")


def build():
    gl.empty_scene()
    for m in (kit, figures, gm, wa, gl):
        importlib.reload(m)
    path = os.path.join(kit.KAY_SKEL, "Characters", "gltf", SOURCE + ".glb")
    new, roots, rig, actions = figures._load(path)
    for a in actions:
        bpy.data.actions.remove(a)
    rig.animation_data_clear()
    rig.data.pose_position = "REST"
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    joints = [rig.matrix_world @ rig.data.bones[f"{j}.{s}" if j != "head" else j].head_local for j in JOINTS for s in "lr"]
    meshes = [o for o in new if o.type == "MESH"]
    before = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    for o in [o for o in meshes if part_of(o) in DROP]:
        meshes.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    rng = random.Random(41)
    for o in meshes:                                     # cut down in the rest pose; the skin goes back on after
        for md in list(o.modifiers):
            o.modifiers.remove(md)
        if part_of(o) in RATIO:
            d = o.modifiers.new("flat", "DECIMATE")
            d.decimate_type, d.angle_limit = "DISSOLVE", math.radians(FLAT)
            if RATIO[part_of(o)] < 1.0:
                d = o.modifiers.new("cut", "DECIMATE")
                d.ratio, d.use_collapse_triangulate = RATIO[part_of(o)], True
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            o.data = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
            o.modifiers.clear()
    counts = {}
    eyes = None
    for o in meshes:
        if part_of(o) == "Eyes":
            eyes = o
            o.data.materials.clear()
            o.data.materials.append(wa.light_material("skeleton_sockets", SOCKETS["color"], SOCKETS["strength"], base=C("ink"), faceted=True, switch="sockets"))
            continue
        for kind, n in colour_faces(o, joints, rng).items():
            counts[kind] = counts.get(kind, 0) + n
    wa.facet(meshes, seed=37, jitter=0.06)
    eyes.data.materials[0]["lit"] = SOCKETS["strength"]  # facet's light keeps its own strength, not the flame's 0.55 of it
    for o in meshes:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        md = o.modifiers.new("skin", "ARMATURE")
        md.object = rig
    jaw_bone(rig, next(o for o in meshes if part_of(o) == "Jaw"))
    rig.data.pose_position = "POSE"
    top = bpy.data.objects.new("skeleton", None)
    col = bpy.data.collections.new("skeleton")
    bpy.context.scene.collection.children.link(col)
    for o in [top, rig] + meshes:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    rig.parent = top
    bpy.context.view_layer.update()
    tall = max((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    top.scale = (TALL / tall,) * 3
    for o in [top, rig] + meshes:
        o.name = o.name.split("_", 1)[1] if o.name.startswith("f0") or o.name.startswith("f1") else o.name
    bpy.context.view_layer.update()
    after = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    os.makedirs(os.path.dirname(LIB), exist_ok=True)
    bpy.data.libraries.write(LIB, {col}, fake_user=True)
    print("BUILT skeleton", SOURCE, "triangles", before, "->", after, "faces by kind", counts, "scale", round(TALL / tall, 4),
          "rig units a metre", round(tall / TALL, 4), "lib bytes", os.path.getsize(LIB),
          "parts", {part_of(o): sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes})
    return top, rig


def export():
    col = bpy.data.collections["skeleton"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.all_objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    want = dict(filepath=GLB, export_format="GLB", use_selection=True, export_apply=True, export_animations=False, export_skins=True, export_yup=True,
                export_vertex_color="MATERIAL", export_cameras=False, export_lights=False, export_texcoords=False)
    known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})
    bpy.ops.object.select_all(action="DESELECT")
    tris = sum(len(p.vertices) - 2 for o in col.all_objects if o.type == "MESH" for p in o.data.polygons)
    print("GLB", GLB, "bytes", os.path.getsize(GLB), "triangles", tris)


# ---------------------------------------------------------------- posing (either figure)
def pose(rig, c):
    """goblin_anim's controls solved to a rig and set there: every bone the solve names, the rest at rest."""
    import goblin_anim as ga
    body = ga.Body(rig)
    p = body.solve(c)
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = Matrix.Identity(4)
    for bone in p:
        if bone == "root":
            continue
        loc, q, _ = body.basis(p, bone).decompose()
        pb = rig.pose.bones[bone]
        pb.rotation_quaternion = q
        if bone == "hips":
            pb.location = loc
    wide, tall = c.get("squash", (1.0, 1.0))
    rig.pose.bones["root"].scale = (wide, tall, wide)
    bpy.context.view_layer.update()
    return body


def stood():
    """The skeleton's own stance: goblin_anim's, a little slack, the head cocked."""
    import goblin_anim as ga
    c = ga.stand()
    c["hip"] = Vector((0, 0, -0.03))
    c["spine"], c["chest"], c["head"] = (4, 2, 0), (6, -2, 3), (-4, 6, 4)
    for s, side in (("l", 1), ("r", -1)):              # arms hung clear of the ribs, elbows out
        c[f"arm_{s}"].update(off=Vector((side * 0.20, -0.05, -0.44)), pole=Vector((side * 0.7, 1, 0)))
    return c


# ---------------------------------------------------------------- the clips
# All in the rig's own units (1.7263 to a metre at full size), -Y ahead. Every pose names the same controls, so any two
# blend (goblin_anim.mixc): goblin_anim's body controls, and `jaw` (degrees open) and `loose` (how far each chain of
# bones is shaken off the body, rig units, for the rattle).
FPS = 24
CHAINS = dict(arm_l=("upperarm.l", "lowerarm.l", "wrist.l", "hand.l", "handslot.l"), arm_r=("upperarm.r", "lowerarm.r", "wrist.r", "hand.r", "handslot.r"),
              leg_l=("upperleg.l", "lowerleg.l", "foot.l", "toes.l"), leg_r=("upperleg.r", "lowerleg.r", "foot.r", "toes.r"), skull=("head", "jaw"))
SINK = 0.0             # rig units the curled bundle is let down further so its lowest bone rests on the turf (GG_STEPS=measure)
BALL = (0.0, -0.42, 0.80)                               # the curled bundle's middle, rig units: what it tumbles about
JAW_AXIS = 1.0          # the jaw opens about its bone's X this way round (GG_STEPS=measure: its tip goes down)


def base():
    """stood() with every control spelled out."""
    c = stood()
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.20, -0.05, -0.44)), "pole": Vector((side * 0.7, 1, 0)), "hand": (0.0, 0.0, 0.0)}
        c[f"foot_{s}"] = {"off": Vector((side * 0.02, 0, 0)), "pitch": 0.0, "yaw": 10.0, "toe": 0.0, "pole": (side * 0.18, -1, 0.05)}
    c.update(jaw=0.0, loose={k: Vector() for k in CHAINS}, squash=(1.0, 1.0), blink=0.0)
    return c


def curl():
    """The bundle: knees to the chest, arms round them, the skull tucked, let down onto the turf."""
    c = base()
    c["hip"], c["hip_rot"] = Vector((0, 0.04, -0.30 - SINK)), (10, 0, 0)
    c["spine"], c["chest"], c["head"] = (10, 0, 4), (15, 0, -4), (22, 8, 0)
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"] = {"off": Vector((side * 0.04, -0.14, 0.0)), "pitch": 0.0, "yaw": 6.0, "toe": 0.0, "pole": (side * 0.25, -1, 0.6)}
        c[f"arm_{s}"] = {"off": Vector((side * 0.06, -0.28, -0.30)), "pole": Vector((side * 0.8, 0.2, -0.3)), "hand": (20.0, 0.0, 0.0)}
    return c


def sk_bundle(t):
    """Held curled up, the bones settling with a small rattle. A loop."""
    import goblin_anim as ga
    c = curl()
    a = ga.TAU * t
    c["hip_rot"] = (38 + 1.5 * math.sin(2 * a), 1.5 * math.sin(3 * a), 0.0)
    c["head"] = (30 + 2 * math.sin(2 * a + 1), 8.0, 2 * math.sin(a))
    c["jaw"] = 4 + 4 * max(0.0, math.sin(3 * a))
    return c


def sk_rise(t):
    """The bundle shivers, unfolds and stands with an overshoot, the skull popping up last with a gasp of the jaw.
    Played backward it folds."""
    import goblin_anim as ga
    k = ga.settle(t, 0.22, 0.95)
    c = ga.mixc(curl(), base(), k)
    shiver = (1 - ga.smooth(t / 0.3)) * math.sin(ga.TAU * t * 11)
    p, r, y = c["head"]
    c["head"] = (p - 14 * ga.bell(t, 0.62, 0.25), r + 4 * shiver, y)
    c["hip_rot"] = (c["hip_rot"][0], c["hip_rot"][1] + 3 * shiver, c["hip_rot"][2])
    c["jaw"] = 22 * ga.bell(t, 0.64, 0.16)
    return c


def sk_idle(t):
    """Standing: a slow sway, the arms hanging after it, and two clacks of the jaw. A loop, played out of step by the three."""
    import goblin_anim as ga
    c = base()
    a = ga.TAU * t / 2.0
    c["hip"] = Vector((0.025 * math.sin(a), 0, -0.03 + 0.008 * math.sin(2 * a)))
    c["hip_rot"] = (2.0, 3 * math.sin(a), 2 * math.sin(a - 0.5))
    c["spine"], c["chest"] = (4.0, -2 * math.sin(a - 0.3), 0.0), (6.0, -4 * math.sin(a - 0.6), 3 * math.sin(a - 0.2))
    c["head"] = (-4 + 3 * math.sin(2 * a), 6 * math.sin(a - 1.0), 5 * math.sin(a - 0.8))
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"]["off"] = Vector((side * 0.20 + 0.03 * math.sin(a - 1.2), -0.05 + 0.04 * math.sin(a - 1.4), -0.44))
    c["jaw"] = 16 * max(ga.bell(t, 0.55, 0.07), ga.bell(t, 0.75, 0.07))
    return c


def sk_shuffle(t):
    """Shuffling across into line: the step is carried in the hips, the ribs and the skull, so it reads from the hips up. A loop."""
    import goblin_anim as ga
    c = base()
    a = ga.TAU * t / 0.5
    c["hip"] = Vector((0.03 * math.sin(a), 0, -0.03 - 0.035 * abs(math.sin(a))))
    c["hip_rot"] = (4.0, 5 * math.sin(a), 6 * math.cos(a))
    c["chest"] = (6.0, -6 * math.sin(a), -5 * math.cos(a))
    c["head"] = (-2 + 4 * abs(math.cos(a)), 6 * math.sin(a - 0.5), 4 * math.cos(a))
    for s, side, lead in (("l", 1, 0.0), ("r", -1, math.pi)):
        lift = max(0.0, math.sin(a + lead))
        c[f"foot_{s}"]["off"] = Vector((side * 0.02, -0.05 * math.cos(a + lead), 0.05 * lift))
        c[f"arm_{s}"]["off"] = Vector((side * 0.22, -0.05 - 0.07 * math.sin(a + lead), -0.43))
    c["jaw"] = 6 * abs(math.sin(a))
    return c


def sk_rattle(t):
    """Prodded: a jolt, the skull spins right round, the frame shakes loose and pulls itself together."""
    import goblin_anim as ga
    c = base()
    jolt = ga.bell(t, 0.06, 0.06)
    out = ga.K(t, [(0.08, 0.0), (0.30, 1.0), (0.62, 1.0), (0.95, 0.0)])
    shake = math.sin(ga.TAU * t * 9) * out
    after = math.exp(-6 * max(0.0, t - 0.95)) * math.sin(ga.TAU * t * 5) * float(t > 0.95)
    c["loose"] = {"arm_l": Vector((0.17 * out, 0.03 * shake, 0.07 * out + 0.03 * shake)), "arm_r": Vector((-0.17 * out, -0.03 * shake, 0.06 * out - 0.03 * shake)),
                  "leg_l": Vector((0.08 * out, 0.02 * shake, 0.03 * out)), "leg_r": Vector((-0.08 * out, -0.02 * shake, 0.03 * out)),
                  "skull": Vector((0.015 * shake, 0.0, 0.17 * out))}
    c["head"] = (-4 + 10 * jolt, 3 * shake + 3 * after, 360 * ga.smooth((t - 0.12) / 0.5))       # the shake kept small across: the row stands close
    c["hip"] = Vector((0.012 * shake, 0.04 * jolt, -0.03 - 0.05 * jolt))
    c["hip_rot"] = (2 - 6 * jolt, 2 * shake + 2 * after, 0.0)
    c["chest"] = (6 - 8 * jolt, 3 * shake, 0.0)
    c["jaw"] = 20 * out * (0.5 + 0.5 * math.sin(ga.TAU * t * 7))
    c["squash"] = (1 + 0.04 * jolt, 1 - 0.06 * jolt)
    return c


SK_CLIPS = {        # name: (function, frames, loops, what it is for)
    "bundle": (sk_bundle, 24, True, "Curled into a heap of bones, settling with a small rattle; it tumbles out of the sack like this."),
    "rise": (sk_rise, 30, False, "The bundle shivers, unfolds and stands with an overshoot, the skull last with a gasp. Backward, it folds."),
    "idle": (sk_idle, 48, True, "A slow sway, arms hanging after it, two clacks of the jaw. The three play it out of step."),
    "shuffle": (sk_shuffle, 12, True, "Shuffling into line, carried in the hips, ribs and skull."),
    "rattle": (sk_rattle, 36, False, "Prodded: a jolt, the skull spins right round, the frame shakes loose and pulls itself together."),
}


def solve(body, c):
    """goblin_anim's solve, then the jaw and the chains shaken loose."""
    p = body.solve(c)
    p["jaw"] = body.inherit(p, "jaw") @ Matrix.Rotation(math.radians(c.get("jaw", 0.0)) * JAW_AXIS, 4, "X")
    for chain, off in c.get("loose", {}).items():
        if off.length > 0:
            for b in CHAINS[chain]:
                if b in p:
                    p[b] = Matrix.Translation(off) @ p[b]
    return p


def set_pose(rig, body, c):
    p = solve(body, c)
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = Matrix.Identity(4)
    for bone in p:
        if bone == "root":
            continue
        loc, q, _ = body.basis(p, bone).decompose()
        pb = rig.pose.bones[bone]
        pb.rotation_quaternion, pb.location = q, loc
    wide, tall = c.get("squash", (1.0, 1.0))
    rig.pose.bones["root"].scale = (wide, tall, wide)
    bpy.context.view_layer.update()


def bake(rig, body, name):
    fn, n, loops, _ = SK_CLIPS[name]
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    act["skeleton"] = True
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if hasattr(act, "slots") and not len(act.slots):
        ad.action_slot = act.slots.new(id_type="OBJECT", name=rig.name)
    last = {}
    for f in range(n + 1):                               # frame n repeats frame 0 for loops, holds the end for one-shots
        c = fn((f % n if loops else f) / FPS)
        p = solve(body, c)
        for bone in p:
            if bone == "root":
                continue
            pb = rig.pose.bones[bone]
            loc, q, _ = body.basis(p, bone).decompose()
            if bone in last and last[bone].dot(q) < 0:
                q.negate()
            last[bone] = q
            pb.rotation_quaternion, pb.location = q, loc
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if bone == "hips" or (name == "rattle" and any(bone in ch for ch in CHAINS.values())):     # only these ever move off their joints
                pb.keyframe_insert("location", frame=f)
        root = rig.pose.bones["root"]
        wide, tall = c["squash"]
        root.scale = (wide, tall, wide)
        root.keyframe_insert("scale", frame=f)
    ad.action = None
    return act


def bake_all():
    """The clips on the skeleton built in this session, into its library file with them."""
    import goblin_anim as ga
    importlib.reload(ga)
    for a in list(bpy.data.actions):
        if a.name.split(".")[0] in SK_CLIPS:
            bpy.data.actions.remove(a)
    col = bpy.data.collections["skeleton"]
    rig = next(o for o in col.all_objects if o.type == "ARMATURE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    body = ga.Body(rig)
    made = [bake(rig, body, name) for name in SK_CLIPS]
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.data.libraries.write(LIB, {col, *made}, fake_user=True)
    print("CLIPS skeleton", {a.name: SK_CLIPS[a.name][1] for a in made}, "lib bytes", os.path.getsize(LIB))
    return rig, made


def export_kit():
    """skeleton__a.glb with its clips into out/kit, and its entry in the kit's manifest."""
    import json
    col = bpy.data.collections["skeleton"]
    for a in list(bpy.data.actions):                     # the exporter takes every action that fits the rig: only these
        if a.name not in SK_CLIPS:
            bpy.data.actions.remove(a)
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.all_objects:
        o.select_set(True)
    glb = os.path.join(kit.OUT, "kit", "skeleton__a.glb")
    want = dict(filepath=glb, export_format="GLB", use_selection=True, export_apply=True, export_animations=True, export_animation_mode="ACTIONS",
                export_force_sampling=True, export_frame_range=False, export_skins=True, export_yup=True, export_vertex_color="MATERIAL",
                export_cameras=False, export_lights=False, export_texcoords=False)
    known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})
    bpy.ops.object.select_all(action="DESELECT")
    tris = sum(len(p.vertices) - 2 for o in col.all_objects if o.type == "MESH" for p in o.data.polygons)
    path = os.path.join(kit.OUT, "kit", "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    top = bpy.data.objects["skeleton"]
    manifest["slots"]["skeleton"] = dict(default="a", variants=dict(a=dict(
        glb="skeleton__a.glb", collection="skeleton", source="KayKit Character Pack: Skeletons, Skeleton_Minion (CC0), cut down, flat colour a face",
        height=TALL, origin="between the feet, on the ground", faces="-Y in Blender, +Z in glTF", fps=FPS, triangles=tris,
        units_per_metre=round(1 / top.scale.x, 4),
        clips=[dict(name=n, first=0, last=SK_CLIPS[n][1], seconds=round(SK_CLIPS[n][1] / FPS, 3), loop=SK_CLIPS[n][2], use=SK_CLIPS[n][3]) for n in SK_CLIPS],
        sockets=dict(material="skeleton_sockets", color=list(SOCKETS["color"]), strength=SOCKETS["strength"],
                     note="the eyes' light, 0 by day: chips.json gives each monster a `sockets` track (0 to 1) and night.sockets the glow at full night"),
        ball=list(BALL), copies=3)))
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    print("KIT", glb, "bytes", os.path.getsize(glb), "triangles", tris, "clips", list(SK_CLIPS))


def actions():
    """The skeleton's clips, loaded once into the open session from its library file: {name: action}."""
    have = {a.name: a for a in bpy.data.actions if a.get("skeleton")}
    want = [n for n in SK_CLIPS if n not in have]
    if want:
        with bpy.data.libraries.load(LIB, link=False) as (src, dst):
            dst.actions = [n for n in want if n in src.actions]
        for a in dst.actions:
            a["skeleton"] = True
            have[a.name] = a
    return {n: have[n] for n in SK_CLIPS if n in have}


def load(name="skeleton"):
    """A copy of the built skeleton from its library file: (handle, rig)."""
    with bpy.data.libraries.load(LIB, link=False) as (src, dst):
        dst.collections = ["skeleton"]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    top = next(o for o in col.all_objects if o.parent is None)
    top.name = name
    rig = next(o for o in col.all_objects if o.type == "ARMATURE")
    if rig.animation_data:
        rig.animation_data.action = None
    return top, rig


def measure():
    """The numbers the clips stand on: how far the curl must be let down, its middle, which way the jaw opens, the skull's width."""
    import goblin_anim as ga
    importlib.reload(ga)
    rig = next(o for o in bpy.data.collections["skeleton"].all_objects if o.type == "ARMATURE")
    top = bpy.data.objects["skeleton"]
    s = top.scale.x
    body = ga.Body(rig)
    deps = bpy.context.evaluated_depsgraph_get()

    def skin(part=None):
        deps.update()
        pts = []
        for o in rig.children:
            if o.type == "MESH" and (part is None or part_of(o) == part):
                ev = o.evaluated_get(deps)
                me = ev.to_mesh()
                pts += [top.matrix_world.inverted() @ (o.matrix_world @ v.co) for v in me.vertices]
                ev.to_mesh_clear()
        return pts
    set_pose(rig, body, curl())
    pts = skin()
    lo = [min(p[k] for p in pts) for k in range(3)]
    hi = [max(p[k] for p in pts) for k in range(3)]
    print("MEASURE curl lowest", round(lo[2], 4), "rig units (SINK now", SINK, ") middle", [round((a + b) / 2, 3) for a, b in zip(lo, hi)], "size", [round(b - a, 3) for a, b in zip(lo, hi)])
    for k in (0.0, 20.0):
        c = base()
        c["jaw"] = k
        set_pose(rig, body, c)
        print("MEASURE jaw", k, "tip z", round((rig.pose.bones["jaw"].tail).z, 4))
    set_pose(rig, body, base())
    head = skin("Head")
    print("MEASURE skull width x", round(max(p.x for p in head) - min(p.x for p in head), 3), "depth y", round(max(p.y for p in head) - min(p.y for p in head), 3),
          "rig units; metres", round((max(p.x for p in head) - min(p.x for p in head)) * s, 3))
    for name, fn in (("rise end", lambda: sk_rise(1.25)), ("rattle peak", lambda: sk_rattle(0.45))):
        set_pose(rig, body, fn())
        pts = skin()
        print("MEASURE", name, "lowest", round(min(p.z for p in pts), 4), "highest", round(max(p.z for p in pts), 4))


def strip(names):
    """Each clip in a row of eight frames, seen from where the dock camera stands relative to the row, turned as the
    middle skeleton stands: out/look/encounters/strip_<clip>.png."""
    import assemble
    import goblin_anim as ga
    scene = bpy.context.scene
    col = bpy.data.collections["skeleton"]
    rig = next(o for o in col.all_objects if o.type == "ARMATURE")
    top = bpy.data.objects["skeleton"]
    top.rotation_euler = (0, 0, math.radians(-38))
    cell = (300, 420)
    kit.setup_cycles(scene, samples=24, width=cell[0], height=cell[1])
    assemble.sky_stage(scene)
    if "turf" not in bpy.data.objects:
        turf = bpy.data.meshes.new("turf")
        turf.from_pydata([(math.cos(k / 24 * ga.TAU) * 7.0, math.sin(k / 24 * ga.TAU) * 7.0, 0.0) for k in range(24)], [], [list(range(24))])
        turf.materials.append(assemble.camp_flat("turf", wa.C["turf"], 0.9))
        scene.collection.objects.link(bpy.data.objects.new("turf", turf))
    way = Vector((-3.1, -9.2, 1.7)).normalized()
    look = Vector((0, 0, 0.62))
    cam = kit.add_camera(scene, tuple(look + way * 4.3), tuple(look), lens=72)
    made = actions()
    os.makedirs(LOOK, exist_ok=True)
    for name in names:                                   # bounded: the clips named
        n = SK_CLIPS[name][1]
        picks = [round(i * n / 8) for i in range(8)] if SK_CLIPS[name][2] else [round(i * n / 7) for i in range(8)]
        cells = []
        for f in picks:
            ga.play(rig, made[name], f)
            scene.render.filepath = os.path.join(kit.OUT, "work", f"sk_strip_{name}_{f:03d}.png")
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(scene.render.filepath)
            a = np.empty(cell[0] * cell[1] * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            cells.append(a.reshape(cell[1], cell[0], 4))
            bpy.data.images.remove(img)
            os.remove(scene.render.filepath)
        full = np.concatenate(cells, axis=1)
        img = bpy.data.images.new("strip", full.shape[1], full.shape[0], alpha=False)
        img.pixels.foreach_set(full.ravel())
        out = os.path.join(LOOK, f"strip_{name}.png")
        img.filepath_raw, img.file_format = out, "PNG"
        img.save()
        img.scale(1600, round(1600 * full.shape[0] / full.shape[1]))
        img.filepath_raw, img.file_format = out[:-4] + "_small.jpg", "JPEG"
        img.save()
        bpy.data.images.remove(img)
        print("WROTE", out, "frames", picks)
    rig.animation_data.action = None
    bpy.data.objects.remove(cam, do_unlink=True)


def goblin():
    """The goblin from his library file, at the island's scale: (handle, rig)."""
    with bpy.data.libraries.load(os.path.join(kit.OUT, "lib", "goblin_lp.blend"), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "goblin"]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    top = kit.group("sheet_goblin", [o for o in col.all_objects if o.parent is None])
    rig = next(o for o in col.all_objects if o.type == "ARMATURE")
    if rig.animation_data:
        rig.animation_data.action = None
    return top, rig


# ---------------------------------------------------------------- the sheet
VIEWS = dict(three=-38.0, front=0.0, side=-90.0)         # each figure turned this far about its feet, the camera in front


def sheet(name):
    import goblin_anim as ga
    importlib.reload(ga)
    scene = bpy.context.scene
    gl.stage(scene)
    sk, sk_rig = bpy.data.objects["skeleton"], next(o for o in bpy.data.collections["skeleton"].all_objects if o.type == "ARMATURE")
    gob, gob_rig = goblin()
    pose(sk_rig, stood())
    pose(gob_rig, ga.stand())
    sk.location, gob.location = (0.42, 0, 0), (-0.42, 0, 0)
    heights = {}
    for label, rig in (("skeleton", sk_rig), ("goblin", gob_rig)):
        heights[label] = round(max((o.matrix_world @ v.co).z for o in rig.children if o.type == "MESH" for v in o.data.vertices), 3)
    print("HEIGHTS", heights)
    size = (760, 1000)
    kit.setup_cycles(scene, samples=48, width=size[0], height=size[1])
    scene.compositing_node_group = None
    os.makedirs(LOOK, exist_ok=True)
    aim = Vector((0, 0, 0.62))
    cam = kit.add_camera(scene, aim + Vector((0, -math.cos(0.10), math.sin(0.10))) * 6.2, aim, lens=70)
    cells = []
    for v, turn in VIEWS.items():                        # bounded: three views
        for o in (sk, gob):
            o.rotation_euler = (0, 0, math.radians(turn))
        bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(LOOK, f"{name}_{v}.png")
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(scene.render.filepath)
        a = np.empty(size[0] * size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        cells.append(a.reshape(size[1], size[0], 4))
        bpy.data.images.remove(img)
        os.remove(scene.render.filepath)
    bpy.data.objects.remove(cam, do_unlink=True)
    full = np.concatenate(cells, axis=1)
    img = bpy.data.images.new("sheet", full.shape[1], full.shape[0], alpha=False)
    img.pixels.foreach_set(full.ravel())
    out = os.path.join(LOOK, f"{name}.png")
    img.filepath_raw, img.file_format = out, "PNG"
    img.save()
    w, h = img.size
    img.scale(1400, round(1400 * h / w))
    img.filepath_raw, img.file_format = out[:-4] + "_small.jpg", "JPEG"
    img.save()
    bpy.data.images.remove(img)
    print("WROTE", out)


def live():
    steps = os.environ.get("GG_STEPS", "build sheet").split()
    name = os.environ.get("GG_NAME", "skeleton_lp")
    if "build" in steps:
        build()
    if "measure" in steps:
        measure()
    if "clips" in steps:
        bake_all()
    if "kit" in steps:
        export_kit()
    if "glb" in steps:
        export()
    if "strip" in steps:
        strip(os.environ.get("GG_CLIPS", "").split() or list(SK_CLIPS))
    if "sheet" in steps:
        sheet(name)


if __name__ != "skeleton_lp":
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
    with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
        live()
