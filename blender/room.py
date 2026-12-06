"""Beat 4, the room (plan 2026-12-05, Run 1): staging stills only, nothing keyed.

The DM's table, blocked in the island's low-poly style in a scene of its own ("room"), so the island's scene is left
as it is: a round wooden table, an open laptop with the island on its screen, a desk lamp, two dice, a pencil, four
character sheets, a snack bowl, and five unrigged low-poly busts (the DM on our side of the laptop, four players
round the far side). The screen shows out/work/room/screen_island.png, the crit (u 12.6) from the laptop's framing,
made by `table.py GG_STEPS=run1 GG_STILLS=screen`.

Where things are comes from the old film (story-v1/src/stage/world.ts): its room is in units of a tenth of a metre
(table radius 6, top 7.5, screen 2.9 by 2.9/1.6), three.js axes. Here +Y runs away from our side of the table (the old
-z), +X to the right (the old +x), Z up. The camera poses are camera.ts / Stage.tsx's: F the screen filling the frame
along its normal (u 13), R1 over the DM's shoulder (14.5), R2 a slight drift (16), back to F by 16.9; between them the
direction is mixed straight and normalised, the distance in log space, the look point straight (Stage.tsx).

The room arrives in pencil, then is painted (the user's call): `pencil` renders everything as flat paper with dark
Freestyle outlines (the laptop and its screen stay in colour); `colour` is the lamp-lit room; a still between the two is
a sweep composited from both.

    node live.mjs run room.py GG_STEPS="build stills" GG_STILLS="F mid R1 R2 R1_phone peek"
    GG_STEPS may also hold `sizes` (triangles a piece and a rough GLB size).
Pass every GG_ value each time: the open session remembers the last ones.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "build stills").split()
STILLS = os.environ.get("GG_STILLS", "F mid R1 R2 R1_phone peek").split()
PASS = os.environ.get("GG_PASS", "both")                 # for a swept still: colour, pencil or both
SAMPLES_ASKED = int(os.environ.get("GG_SAMPLES", "64"))

DEG = math.pi / 180
FOV = 32.0                                               # camera.ts HERO_FOV, vertical, never tweened
SIZE = (1600, 760)                                       # the island stills' frame
PHONE = (600, 1100)
SAMPLES = SAMPLES_ASKED

# ---------------------------------------------------------------- where things are (metres; the old film's units x 0.1)
TOP = 0.75                                               # world.ts TOP 7.5
TABLE = dict(r=0.60, thick=0.045, sides=20)              # world.ts discStandIn(6, 7.5)
LAPTOP = dict(at=(-0.10, -0.26), base=(0.32, 0.22, 0.016), lid=(0.31, 0.205, 0.008), tilt=15.0, screen=(0.29, 0.29 / 1.6))
# world.ts has the laptop at the table's middle with the DM's card 0.65 m off; it is moved 0.27 m toward the DM so
# he could reach it; its screen (2.9 wide, 1.2 above the top, 1.1 behind the base's middle) keeps those sizes.
LAMP = dict(at=(-0.39, 0.16), yaw=28.6)                  # world.ts (-3.9, TOP, -1.6), turned 0.5 rad
PEOPLE = dict(                                           # world.ts cardDefs (x, z) -> (x, -z); the DM moved back off the table's edge
    dm=dict(at=(-0.78, -0.70), shirt="#3f6b4a", skin="#e0b48c", hair="#3a2a20", style="beard"),
    p1=dict(at=(-0.66, 0.59), shirt="#b5532f", skin="#c68a5e", hair="#1c1410", style="bun"),
    p2=dict(at=(-0.24, 0.87), shirt="#d9a441", skin="#8d5a3b", hair="#1c1410", style="cap"),
    p3=dict(at=(0.24, 0.87), shirt="#3d5a8a", skin="#f0c8a0", hair="#b0642c", style="long"),
    p4=dict(at=(0.66, 0.59), shirt="#7a4a6e", skin="#a8714a", hair="#5a4030", style="cap"),
)
DICE = (((0.20, 0.30), "#d8402b"), ((0.27, 0.36), "#3d7a8a"))
BOWL = (0.30, 0.10)
PENCIL = dict(at=(-0.38, 0.38), yaw=-30.0)
SHEET = (0.14, 0.20)
HEAD_PIVOT = (0.0, -0.005, 0.95)                       # a bust's head turns about this point, the top of its neck (its own space)

# ---------------------------------------------------------------- the camera (camera.ts / Stage.tsx)
POSE_U = dict(F=13.0, mid=13.75, R1=14.5, R2=16.0, R1_phone=14.5)
R1_DIR = dict(up=0.16, right=-0.34)                      # Stage.tsx: n + 0.16 up - 0.34 right
R1_LOOK = (0.0, 0.46, -0.02)                             # Stage.tsx: C + (0, -0.2, -4.6) old units
R2_DIR = dict(right=-0.12)                               # Stage.tsx: R1's direction - 0.12 right, 0.95 of its distance, the look 0.3 units right
R2_D, R2_LOOK = 0.95, (0.03, 0.0, 0.0)
FIT = (0.9, 0.86)                                        # Stage.tsx fitRoom: every fit point inside these NDC
SWEEP = dict(R1=0.5, R1_phone=0.5)                       # how far the paint has swept across, left to right


def hexc(h):
    """'#rrggbb' to linear RGB."""
    h = h.lstrip("#")
    s = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in s)


def out_dirs():
    import kit
    look, work = os.path.join(kit.OUT, "look", "room"), os.path.join(kit.OUT, "work", "room")
    os.makedirs(look, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    return look, work


# ---------------------------------------------------------------- the scene
_KEEP = {}


def clear_file():
    """Every object and collection out of the file, as table.py's runs start (dock.empty_scene, not imported: dock
    runs its own steps when read)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    bpy.context.scene.compositing_node_group = None
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)


def room_scene():
    """The window's own scene, cleared and set up for the room. Never a second scene: every crash of the live session
    came with one in the file. What the room changes on the scene (its world, Freestyle, the look) is kept to put back
    in drop_room, so the next table.py run finds the scene as it left it."""
    import kit
    sc = bpy.context.scene
    if sc.world is not None and sc.world.name != "room_world":
        sc["island_world"] = sc.world.name                # remembered on the scene, so a run that fails before drop_room cannot lose it
    _KEEP.update(world=sc.world, fs=sc.render.use_freestyle, vfs=sc.view_layers[0].use_freestyle, look=sc.view_settings.look,
                 vt=sc.view_settings.view_transform, film=sc.render.film_transparent)
    clear_file()
    kit.setup_cycles(sc, samples=SAMPLES, width=SIZE[0], height=SIZE[1])
    sc.view_settings.look = "None"
    sc.render.film_transparent = False
    if sc.world is not None:
        sc.world.use_fake_user = True                    # the island's world, unused while the room has the scene: kept, not purged
    sc.world = bpy.data.worlds.get("room_world") or bpy.data.worlds.new("room_world")
    sc.world.use_nodes = True
    return sc


_MATS = {}


def mat(name, colour, rough=0.8, emit=0.0):
    key = (name, colour, rough, emit)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.get("room_" + name) or bpy.data.materials.new("room_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c = hexc(colour) if isinstance(colour, str) else colour
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    m["colour"] = list(c)
    _MATS[key] = m
    return m


def obj(sc, name, bm, material, parent=None, part="room"):
    """A flat-shaded object from a bmesh."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    o["part"] = part
    sc.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def lathe(profile, sides, squash=1.0):
    """A turned solid: profile [(radius, z)], bottom to top, capped."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(k / sides * math.tau), squash * r * math.sin(k / sides * math.tau), z)) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if profile[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def box(size, at=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    return bm


def ball(r, at=(0, 0, 0), sub=1, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    return bm


def tube(a, b, r, sides=6):
    """A capped prism from a to b."""
    a, b = Vector(a), Vector(b)
    bm = lathe([(r, 0.0), (r, (b - a).length)], sides)
    q = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=q.to_matrix())
    bmesh.ops.translate(bm, vec=a, verts=bm.verts)
    return bm


def empty(sc, name, at, yaw=0.0, part="room"):
    e = bpy.data.objects.new(name, None)
    e.location, e.rotation_euler = at, (0, 0, math.radians(yaw))
    e["part"] = part
    sc.collection.objects.link(e)
    return e


def facing(frm, to):
    """The yaw that turns a piece's front (-Y) from frm toward to."""
    return math.degrees(math.atan2(to[0] - frm[0], -(to[1] - frm[1])))


# ---------------------------------------------------------------- the pieces
def table(sc):
    r, t = TABLE["r"], TABLE["thick"]
    obj(sc, "table_top", lathe([(r, TOP - t), (r, TOP)], TABLE["sides"]), mat("wood_hi", "#b98248"), part="table")
    obj(sc, "table_apron", lathe([(r * 0.86, TOP - t - 0.07), (r * 0.86, TOP - t)], TABLE["sides"]), mat("wood", "#8f5a34"), part="table")
    obj(sc, "table_post", lathe([(0.30, 0.0), (0.30, 0.04), (0.08, 0.07), (0.06, 0.40), (0.08, TOP - t - 0.07)], 8), mat("wood_lo", "#6e4226"), part="table")


def laptop(sc, image):
    """Base, keys, lid at LAPTOP tilt back from upright, and the screen: the island as an emitting picture. Returns the
    screen's middle and its normal."""
    x, y = LAPTOP["at"]
    root = empty(sc, "laptop", (x, y, TOP), part="laptop")
    bw, bd, bh = LAPTOP["base"]
    obj(sc, "laptop_base", box((bw, bd, bh), (0, 0, bh / 2)), mat("alu", "#8d8c9b", 0.45), root, "laptop")
    obj(sc, "laptop_keys", box((bw * 0.86, bd * 0.48, 0.002), (0, 0.025, bh + 0.001)), mat("keys", "#2a2a30", 0.6), root, "laptop")
    obj(sc, "laptop_pad", box((bw * 0.30, bd * 0.24, 0.0015), (0, -0.07, bh + 0.0008)), mat("pad", "#6f6e7a", 0.5), root, "laptop")
    lw, lh, lt = LAPTOP["lid"]
    tilt = math.radians(LAPTOP["tilt"])
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    nrm = Vector((0, -math.cos(tilt), math.sin(tilt)))
    hinge = Vector((0, bd / 2, bh))
    lid_mid = hinge + up * (lh / 2)
    bm = box((lw, lt, lh))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Vector((0, 0, 1)).rotation_difference(up).to_matrix())
    bmesh.ops.translate(bm, vec=lid_mid - nrm * 0.0, verts=bm.verts)
    obj(sc, "laptop_lid", bm, mat("alu", "#8d8c9b", 0.45), root, "laptop")
    sw, sh = LAPTOP["screen"]
    smid = lid_mid + up * 0.004 + nrm * (lt / 2 + 0.0006)
    bm = bmesh.new()
    vs = [bm.verts.new(smid + Vector((sx * sw / 2, 0, 0)) + up * (sy * sh / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    bezel = obj(sc, "laptop_bezel", box((sw + 0.012, 0.001, sh + 0.016)), mat("bezel", "#1e1e24", 0.5), root, "laptop")
    bezel.data.transform(__import__("mathutils").Matrix.Translation(smid - nrm * 0.0015) @ Vector((0, 1, 0)).rotation_difference(-nrm).to_matrix().to_4x4())
    m = bpy.data.materials.get("room_screen") or bpy.data.materials.new("room_screen")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = image
    tx.interpolation = "Linear"
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["colour"] = [0.5, 0.5, 0.5]
    screen = obj(sc, "laptop_screen", bm, m, root, "laptop")
    sc.view_layers[0].update()
    C = root.matrix_world @ smid
    return C, nrm.copy(), screen


def lamp(sc):
    """A banker's desk lamp: brass foot and stem, a green shade tipped toward the table, a warm bulb and its light."""
    x, y = LAMP["at"]
    root = empty(sc, "lamp", (x, y, TOP), LAMP["yaw"], part="lamp")
    brass = mat("brass", "#d9a441", 0.4)
    obj(sc, "lamp_foot", lathe([(0.07, 0.0), (0.07, 0.012), (0.05, 0.022), (0.012, 0.03)], 10), brass, root, "lamp")
    obj(sc, "lamp_stem", tube((0, 0, 0.02), (0, 0, 0.30), 0.008), brass, root, "lamp")
    obj(sc, "lamp_arm", tube((0, 0, 0.30), (0, -0.10, 0.32), 0.007), brass, root, "lamp")
    bm = lathe([(0.10, 0.0), (0.085, 0.03), (0.035, 0.075), (0.02, 0.085)], 10, squash=0.6)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.radians(-14), 3, "X"))
    bmesh.ops.translate(bm, vec=(0, -0.13, 0.25), verts=bm.verts)
    obj(sc, "lamp_shade", bm, mat("shade", "#2d6e2b", 0.5), root, "lamp")
    bulb = obj(sc, "lamp_bulb", ball(0.022, (0, -0.13, 0.255), 1), mat("bulb", "#ffe2a8", 0.5, emit=6.0), root, "lamp")
    light = bpy.data.lights.new("lamp_light", "POINT")
    light.energy, light.color, light.shadow_soft_size = 14.0, (1.0, 0.78, 0.50), 0.03
    lo = bpy.data.objects.new("lamp_light", light)
    lo.location = (0, -0.13, 0.235)
    lo.parent = root
    lo["part"] = "lamp"
    sc.collection.objects.link(lo)
    return bulb, lo


def person(sc, name, spec, look_at):
    """A seated bust: torso, arms down to the table, neck, head, eyes and hair, its front toward look_at."""
    x, y = spec["at"]
    root = empty(sc, name, (x, y, 0), facing((x, y), look_at), part="people")
    shirt, skin, hair = mat("shirt_" + name, spec["shirt"]), mat("skin_" + name, spec["skin"], 0.7), mat("hair_" + name, spec["hair"], 0.9)
    obj(sc, name + "_torso", lathe([(0.13, 0.45), (0.15, 0.60), (0.18, 0.78), (0.15, 0.85), (0.06, 0.88)], 8, squash=0.62), shirt, root, "people")
    for s in (1, -1):
        obj(sc, name + "_upperarm", tube((s * 0.17, -0.01, 0.80), (s * 0.20, -0.17, 0.765), 0.045), shirt, root, "people")
        obj(sc, name + "_forearm", tube((s * 0.20, -0.17, 0.765), (s * 0.11, -0.36, 0.775), 0.038), shirt, root, "people")
        obj(sc, name + "_hand", ball(0.033, (s * 0.10, -0.40, 0.775), 1, (0.9, 1.2, 0.6)), skin, root, "people")
    obj(sc, name + "_neck", tube((0, 0, 0.84), (0, -0.005, 0.95), 0.045), skin, root, "people")
    hp = empty(sc, name + "_headpivot", HEAD_PIVOT, part="people")       # the head turns about the top of the neck (room.json tracks)
    hp.parent = root
    obj(sc, name + "_head", ball(0.10, (0, -0.01, 1.03), 2, (0.92, 1.0, 1.12)), skin, hp, "people")
    for s in (1, -1):
        obj(sc, name + "_eye", ball(0.012, (s * 0.034, -0.099, 1.05), 1), mat("eye", "#1c1410", 0.4), hp, "people")
    obj(sc, name + "_nose", ball(0.018, (0, -0.108, 1.02), 1, (0.8, 1.0, 1.3)), skin, hp, "people")
    style = spec["style"]
    cap = ball(0.106, (0, 0.006, 1.05), 2, (0.95, 1.02, 1.0))
    bmesh.ops.delete(cap, geom=[v for v in cap.verts if v.co.z < 1.045 - (0.0 if style != "long" else 0.0) or (v.co.y < -0.06 and v.co.z < 1.10)], context="VERTS")
    obj(sc, name + "_hair", cap, hair, hp, "people")
    if style == "bun":
        obj(sc, name + "_bun", ball(0.05, (0, 0.08, 1.14), 1), hair, hp, "people")
    elif style == "long":
        obj(sc, name + "_long", box((0.19, 0.05, 0.22), (0, 0.07, 0.95)), hair, hp, "people")
    elif style == "beard":
        obj(sc, name + "_beard", ball(0.07, (0, -0.07, 0.97), 1, (1.0, 0.7, 1.0)), hair, hp, "people")
    for o in hp.children:                            # head parts in the pivot's own space
        o.data.transform(Matrix.Translation(-Vector(HEAD_PIVOT)))
    return root


def clutter(sc):
    """Two dice, the pencil, a sheet in front of each player, the snack bowl."""
    for k, ((x, y), c) in enumerate(DICE):
        obj(sc, f"die_{k}", ball(0.017, (x, y, TOP + 0.014), 1), mat(f"die{k}", c, 0.35), part="clutter")
    paper, ink = mat("paper", "#fbf6e6", 0.9), mat("ink", "#4a3c34", 0.9)
    for name, spec in PEOPLE.items():
        if name == "dm":
            continue
        px, py = spec["at"]
        k = 0.47 / math.hypot(px, py)
        e = empty(sc, name + "_sheet", (px * k, py * k, TOP), facing((px * k, py * k), (px, py)) + 180 + (8 if px > 0 else -8), part="clutter")
        obj(sc, name + "_sheet_paper", box((SHEET[0], SHEET[1], 0.002), (0, 0, 0.001)), paper, e, "clutter")
        for j in range(5):
            w = SHEET[0] * (0.75 if j else 0.45)
            obj(sc, name + "_sheet_line", box((w, 0.005, 0.0006), (-(SHEET[0] * 0.75 - w) / 2, SHEET[1] * 0.36 - j * 0.03, 0.0023)), ink, e, "clutter")
    e = empty(sc, "pencil", (*PENCIL["at"], TOP + 0.0045), PENCIL["yaw"], part="clutter")
    obj(sc, "pencil_body", tube((-0.075, 0, 0), (0.065, 0, 0), 0.0045), mat("pencil", "#f6c531", 0.6), e, "clutter")
    bm = lathe([(0.0045, 0.0), (0.0, 0.022)], 6)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.radians(90), 3, "Y"))
    bmesh.ops.translate(bm, vec=(0.065, 0, 0), verts=bm.verts)
    obj(sc, "pencil_tip", bm, mat("pencil_wood", "#dba968", 0.7), e, "clutter")
    bx, by = BOWL
    e = empty(sc, "bowl", (bx, by, TOP), part="clutter")
    obj(sc, "bowl_body", lathe([(0.04, 0.0), (0.075, 0.04), (0.08, 0.05)], 12), mat("bowl", "#3d5a8a", 0.35), e, "clutter")
    for k in range(14):                                  # bounded: fourteen crisps heaped on top
        a, r = k * 2.4, 0.06 * math.sqrt((k + 0.5) / 14)
        z = 0.05 + 0.025 * (1 - r / 0.06) + 0.006 * noise.noise(Vector((k, 0.3, 0.1)))
        obj(sc, "bowl_crisp", ball(0.016, (r * math.cos(a), r * math.sin(a), z), 1, (1.0, 0.8, 0.35)), mat("crisp", "#f6c531", 0.6) if k % 3 else mat("crisp_dark", "#ee6a22", 0.6), e, "clutter")


def walls(sc):
    """The room round the table, for the painted look only: a floor and a far wall, dim and warm."""
    obj(sc, "room_floor", lathe([(8.0, -0.01), (8.0, 0.0)], 12), mat("floor", "#5a3a28", 0.9), part="walls")
    bm = lathe([(6.0, 0.0), (6.0, 3.2)], 16)             # wide enough that the phone's pulled-back camera stays inside
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.5], context="FACES_ONLY")
    obj(sc, "room_wall", bm, mat("wall", "#7d6a5a", 0.95), part="walls")


def build(image):
    sc = room_scene()
    image = bpy.data.images.load(os.path.join(out_dirs()[1], "screen_island.png"), check_existing=True)   # after the clear, which purges a loose picture
    table(sc)
    C, nrm, screen = laptop(sc, image)
    lamp(sc)
    for name, spec in PEOPLE.items():
        person(sc, name, spec, LAPTOP["at"] if name == "dm" else (0.0, 0.1))
    clutter(sc)
    walls(sc)
    cam = bpy.data.objects.new("room_cam", bpy.data.cameras.new("room_cam"))
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    cam.data.lens = 12.0 / math.tan(FOV / 2 * DEG)
    cam.data.clip_start = 0.02
    sc.collection.objects.link(cam)
    sc.camera = cam
    fill = bpy.data.lights.new("room_fill", "AREA")
    fill.energy, fill.size, fill.color = 70.0, 2.0, (1.0, 0.88, 0.74)
    fo = bpy.data.objects.new("room_fill", fill)
    fo.location = (-0.6, -1.4, 2.4)
    fo["part"] = "light"
    sc.collection.objects.link(fo)
    import kit
    kit.look_at(fo, (0, 0.2, TOP))
    sc.view_layers[0].update()
    return sc, C, nrm


# ---------------------------------------------------------------- the camera
def smoother(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (x * 6 - 15) + 10)


def fit_points(portrait=False):
    """Stage.tsx roomFitPoints: the laptop's corners and its top, the players' heads and the table in front of them.
    Portrait (the plan's "portrait distance for phone"): the two middle players only, so the laptop stays readable."""
    lx, ly = LAPTOP["at"]
    pts = [Vector((lx - 0.16, ly - 0.11, TOP)), Vector((lx + 0.16, ly + 0.11, TOP)), Vector((lx, ly + 0.12, TOP + 0.22))]
    for name, spec in PEOPLE.items():
        if name == "dm" or (portrait and name in ("p1", "p4")):
            continue
        x, y = spec["at"]
        pts += [Vector((x, y, 1.15)), Vector((x * 0.7, y * 0.7, TOP))]
    return pts


def place(sc, cam, at, look):
    cam.location = at
    import kit
    kit.look_at(cam, look)
    sc.view_layers[0].update()


def fit(sc, cam, d_dir, look, pts):
    """Stage.tsx fitRoom: the distance along d_dir from look at which every point sits inside FIT."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    d = 2.0
    for _ in range(12):                                  # bounded: twelve steps, as fitRoom
        place(sc, cam, look + d_dir * d, look)
        m = 0.0
        for p in pts:
            v = w2c(sc, cam, p)
            m = max(m, abs(2 * v.x - 1) / FIT[0], abs(2 * v.y - 1) / FIT[1])
        d *= 0.35 + 0.65 * m
    return d


def poses(sc, cam, C, nrm, aspect):
    """F, R1 and R2 as Stage.tsx solves them for this frame's aspect. F looks along the screen's own normal; R1's
    direction is built on the level normal, as the old screen faced straight out (world.ts)."""
    sw, sh = LAPTOP["screen"]
    t16 = math.tan(FOV / 2 * DEG)
    dF = sh / 2 / t16 if aspect >= 1.6 else sw / 2 / (t16 * aspect)
    F = dict(dir=nrm.normalized(), d=dF, look=C.copy())
    n = Vector((nrm.x, nrm.y, 0)).normalized()
    up = Vector((0, 0, 1))
    right = n.cross(up).normalized() * -1.0              # three.js right = up x n; here, with Z up, that is -(n x up)
    r1dir = (n + up * R1_DIR["up"] + right * R1_DIR["right"]).normalized()
    r1look = C + Vector(R1_LOOK)
    R1 = dict(dir=r1dir, d=fit(sc, cam, r1dir, r1look, fit_points(aspect < 1)), look=r1look)
    r2dir = (r1dir + right * R2_DIR["right"]).normalized()
    R2 = dict(dir=r2dir, d=R1["d"] * R2_D, look=r1look + Vector(R2_LOOK))
    return dict(F=F, R1=R1, R2=R2, right=right)


def pose_at(P, u):
    if u < 14.5:
        a, b, t = P["F"], P["R1"], smoother((u - 13.0) / 1.5)
    elif u < 16.0:
        a, b, t = P["R1"], P["R2"], smoother((u - 14.5) / 1.5)
    else:
        a, b, t = P["R2"], P["F"], smoother((u - 16.0) / 0.9)
    d_dir = a["dir"].lerp(b["dir"], t).normalized()
    d = math.exp(math.log(a["d"]) + (math.log(b["d"]) - math.log(a["d"])) * t)
    return d_dir, d, a["look"].lerp(b["look"], t)


# ---------------------------------------------------------------- the two looks
def looks(sc, mode, keep=("laptop",)):
    """`colour`: as built, walls in, the lamp lit. `pencil`: every piece but `keep` as flat paper with dark outlines,
    no walls, the paper page behind."""
    paper = bpy.data.materials.get("room_pencil") or bpy.data.materials.new("room_pencil")
    paper.use_nodes = True
    nt = paper.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.86, 0.84, 0.80, 1)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    pencil = mode == "pencil"
    for o in sc.objects:
        part = o.get("part")
        if o.type == "MESH":
            if "own" not in o:
                o["own"] = o.data.materials[0].name
            o.data.materials[0] = paper if pencil and part not in keep else bpy.data.materials[o["own"]]
            o.hide_render = pencil and part == "walls"
        elif o.type == "LIGHT":
            o.hide_render = pencil
    w = sc.world.node_tree
    bg = next(n for n in w.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.93, 0.91, 0.87, 1) if pencil else (0.10, 0.08, 0.065, 1)
    bg.inputs["Strength"].default_value = 1.0 if pencil else 0.6
    sc.render.use_freestyle = pencil
    vl = sc.view_layers[0]
    vl.use_freestyle = pencil
    if pencil:
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.6
        fs = vl.freestyle_settings
        fs.crease_angle = math.radians(140)
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("pencil")
        ls.select_silhouette = ls.select_crease = ls.select_border = True
        ls.select_by_collection = False
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("pencil")
        ls.linestyle.color = (0.10, 0.08, 0.07)
        ls.linestyle.thickness = 1.6


def dof(sc, cam, focus):
    cam.data.dof.use_dof = focus is not None
    if focus is not None:
        cam.data.dof.focus_distance = focus
        cam.data.dof.aperture_fstop = 1.2


# ---------------------------------------------------------------- pictures
def render(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)              # the window's own scene (sc is it)
    print("WROTE", path)
    return path


def pixels(path, size=None):
    """An image's pixels as a top-down (h, w, 4) array, scaled to size if given."""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    if size and tuple(img.size) != tuple(size):
        img.scale(*size)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return np.flipud(a.reshape(h, w, 4)).copy()


def save(arr, path, wide=1200):
    """A top-down (h, w, 4) array to a JPEG `wide` pixels across (or a PNG, at its size, for .png)."""
    import numpy as np
    h, w = arr.shape[:2]
    img = bpy.data.images.new("room_out", w, h, alpha=True)
    img.pixels.foreach_set(np.flipud(arr).astype(np.float32).ravel())
    if path.endswith(".jpg") and w > wide:
        img.scale(wide, round(wide * h / w))
    img.file_format = "JPEG" if path.endswith(".jpg") else "PNG"
    img.filepath_raw = path
    img.save()
    bpy.data.images.remove(img)
    print("JPEG" if path.endswith(".jpg") else "PNG", path)


def sweep(colour, pencil, k):
    """The paint's sweep: colour left of a soft, ragged line a share k across (leaning with the height), pencil right."""
    import numpy as np
    h, w = colour.shape[:2]
    xs = np.linspace(0, 1, w)[None, :]
    ys = np.linspace(0, 1, h)[:, None]
    rag = 0.025 * np.sin(ys * 23.0) + 0.015 * np.sin(ys * 61.0 + 1.3)
    m = np.clip((k + 0.18 * (ys - 0.5) + rag - xs) / 0.07 + 0.5, 0, 1)
    m = m * m * (3 - 2 * m)
    return colour * m[..., None] + pencil * (1 - m[..., None])


def still(sc, cam, P, name, size):
    look, work = out_dirs()
    sc.render.resolution_x, sc.render.resolution_y = size
    d_dir, d, at = pose_at(P, POSE_U[name])
    C = P["F"]["look"]
    place(sc, cam, C + d_dir * d, at)
    print("POSE", name, "u", POSE_U[name], "camera", [round(v, 3) for v in cam.location], "look", [round(v, 3) for v in at], "d", round(d, 3),
          "up", round(math.degrees(math.asin(d_dir.z)), 1), "deg")
    if name in ("F", "mid"):
        looks(sc, "pencil")
        dof(sc, cam, None)
        save(pixels(render(sc, os.path.join(work, f"room_{name}.png"))), os.path.join(look, f"room_{name}.jpg"))
    elif name == "R2":
        looks(sc, "colour")
        dof(sc, cam, (cam.location - C).length)
        save(pixels(render(sc, os.path.join(work, "room_R2.png"))), os.path.join(look, "room_R2.jpg"))
    else:                                                # the sweep: GG_PASS colour, pencil or both (one render a run, then the composite)
        dof(sc, cam, None)
        col_png, pen_png = os.path.join(work, f"room_{name}_colour.png"), os.path.join(work, f"room_{name}_pencil.png")
        if PASS in ("both", "colour"):
            looks(sc, "colour")
            render(sc, col_png)
        if PASS in ("both", "pencil"):
            looks(sc, "pencil")
            render(sc, pen_png)
        if PASS in ("both", "pencil") and os.path.exists(col_png):
            save(sweep(pixels(col_png), pixels(pen_png), SWEEP[name]), os.path.join(look, f"room_{name}.jpg"), wide=1200 if name == "R1" else 600)
    looks(sc, "colour")


def card_peek():
    """Beat 5 at u 17.9, a composite: the island (the screen picture) filling the frame under a dimmed layer, a plain
    rounded card, and his head and hands (table.py's peek) over its top edge."""
    import json
    import numpy as np
    look, work = out_dirs()
    W, H = SIZE
    zoom = 1.35                                          # the island, not the sheet round it, fills the frame
    isl = pixels(os.path.join(work, "screen_island.png"), (round(W * zoom), round(W * zoom / 1.6)))
    top, left = (isl.shape[0] - H) // 2, (isl.shape[1] - W) // 2
    img = isl[top:top + H, left:left + W].copy()
    img[..., :3] = img[..., :3] * 0.40 + 0.03
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def rounded(cx, cy, w, h, r, soft=1.0):
        dx = np.maximum(np.abs(xx - cx) - (w / 2 - r), 0)
        dy = np.maximum(np.abs(yy - cy) - (h / 2 - r), 0)
        return np.clip((r - np.sqrt(dx * dx + dy * dy)) / soft + 0.5, 0, 1)

    def over(mask, rgb, alpha=1.0):
        a = (mask * alpha)[..., None]
        img[..., :3] = img[..., :3] * (1 - a) + np.array(rgb, dtype=np.float32) * a

    cx, cy, cw, ch = W / 2, H * 0.60, 620, 400
    over(rounded(cx, cy + 10, cw, ch, 28, 22), (0, 0, 0), 0.35)            # its shadow
    over(rounded(cx, cy, cw, ch, 26), (0.975, 0.965, 0.945))
    left, ctop = cx - cw / 2 + 44, cy - ch / 2 + 60
    over(rounded(left + 130, ctop, 260, 22, 11), (0.30, 0.28, 0.26))        # a title bar, three lines, a button: no words
    for k, wl in enumerate((500, 460, 380)):
        over(rounded(left + wl / 2, ctop + 58 + k * 34, wl, 12, 6), (0.80, 0.78, 0.75))
    over(rounded(cx, cy + ch / 2 - 64, 200, 48, 24), (0.18, 0.40, 0.25))
    with open(os.path.join(work, "peek.json")) as fh:
        pk = json.load(fh)
    ph = 330
    peek = pixels(os.path.join(look, "peek_head.png"), (ph, ph))
    edge = round(pk["edge_down"] * ph)
    y0, x0 = round(cy - ch / 2) - edge, round(cx + 120 - ph / 2)
    region = img[y0:y0 + ph, x0:x0 + ph]
    a = peek[..., 3:4]
    region[..., :3] = peek[..., :3] * a + region[..., :3] * (1 - a)
    img[..., 3] = 1.0
    save(img, os.path.join(look, "card_peek.jpg"))


def sizes(sc):
    """Triangles a part, and a rough GLB size: flat shading splits every corner, so about 3 corners a triangle at 24
    bytes (position, normal) plus 6 bytes of index, 16 more if a colour rides on each corner."""
    parts = {}
    for o in sc.objects:
        if o.type != "MESH":
            continue
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        parts[o.get("part", "?")] = parts.get(o.get("part", "?"), 0) + tris
    for k, t in sorted(parts.items()):
        print("SIZE", k, t, "triangles, about", round(t * 3 * 30 / 1024), "to", round(t * 3 * 46 / 1024), "KB")
    t = sum(v for k, v in parts.items() if k != "walls")
    print("SIZE all but walls", t, "triangles, about", round(t * 3 * 30 / 1024), "to", round(t * 3 * 46 / 1024), "KB")


def run():
    look, work = out_dirs()
    for step, fn in (("kit", lambda: room_kit()), ("json", lambda: room_json()), ("checks", lambda: room_checks()), ("phone", lambda: phone_check())):
        if step in STEPS:
            fn()
            return
    if "stills" in STEPS and STILLS == ["peek"] and "sizes" not in STEPS:     # a composite only: no room to build
        card_peek()
        return
    path = os.path.join(work, "screen_island.png")
    image = bpy.data.images.get("screen_island.png")
    if image is None:
        image = bpy.data.images.load(path)
    else:
        image.reload()
    sc, C, nrm = build(image)
    print("BUILT room", len(sc.objects), "objects")
    cam = sc.camera
    try:
        if "sizes" in STEPS:
            sizes(sc)
        if "stills" in STEPS:
            for name in STILLS:                          # bounded: the stills asked for
                if name == "peek":
                    card_peek()
                    continue
                size = PHONE if name.endswith("phone") else SIZE
                sc.render.resolution_x, sc.render.resolution_y = size
                P = poses(sc, cam, C, nrm, size[0] / size[1])
                still(sc, cam, P, name, size)
    finally:                                             # the room out of the file and the scene's settings put back
        drop_room()


# ================================================================ Beats 4 and 5 keyed: the room's kit and out/kit/room.json
#     node live.mjs run room.py GG_STEPS="kit" GG_STILLS=""       out/kit/room__a.glb (vertex-coloured, the screen a named quad)
#     node live.mjs run room.py GG_STEPS="json" GG_STILLS=""      out/kit/room.json (camera rules, reveal, sweep, life, cues)
#     node live.mjs run room.py GG_STEPS="checks" GG_STILLS=""    the check figures
#     node live.mjs run room.py GG_STEPS="phone" GG_STILLS=""     a check still of the phone's u 14.5, out/work/room only
# Room space is Blender's: metres, x to the right as the DM sits, y away from him across the table, z up, the floor
# under the table's middle at the origin. The page converts it as it converts the island's.
ROOM_U = dict(bezel=(13.0, 13.45), table=(13.35, 14.3), rest=(13.9, 14.5), sweep=(14.5, 15.7), lamp=(14.6, 15.3), dof=(14.5, 16.0))
CAM_SEGS = ((13.0, 14.5, "F", "R1"), (14.5, 16.0, "R1", "R2"), (16.0, 16.9, "R2", "F"), (16.9, 18.0, "F", "F"))
ASPECTS = (0.46, 0.56, 0.75, 1.0, 1.33, 1.6, 1.78, 2.11, 2.4)
PORTRAIT = dict(up=0.50, right=-0.55, look=(0.0, 0.40, -0.25))     # the phone's R1: higher, further round to the DM's side, looking nearer
# (cleanup pass, 2026-12-06: was up 0.30, right -0.46, look (0, 0.28, -0.06), which left the top quarter of a phone's frame bare
# wall. Searched outside Blender on room__a.glb's points: the room's highest point now stands at 0.87 of the frame's height
# at worst (0.74 before) for 390 x 844 and aspect 0.56 at R1 and R2, the screen 0.355 of the frame's width (0.345), the DM's
# head wholly in frame (0.79 of it at R1 before))
BEAT5 = dict(chrome=(16.85, 17.25), dim=(17.25, 17.7), card=(17.3, 17.85), peek=(17.62, 17.98), peek_rise=(17.62, 17.80), peek_look=(17.80, 17.98))
SWEEP_SOFT = 0.06                                        # metres either side of the paint's edge over which pencil turns to colour
LAMP_W = 14.0                                            # the lamp's point light, Blender watts
CAPTIONS = (("Runs on the DM’s machine. Nothing for players to install.", 13.5, 15.05), ("They never see me. That’s the job.", 15.1, 16.15))


def cover_distance(sw, sh, aspect):
    """How far along its normal the camera stands for the screen to cover the whole frame (no bezel): the nearer of
    filling the height and filling the width."""
    t = math.tan(FOV / 2 * DEG)
    return min(sh / 2 / t, sw / 2 / (t * aspect))


def cam_rules(sc, cam, C, nrm):
    """The camera as the page can solve it for any window: named poses relative to the screen (a direction from its
    middle, a look point, a distance: F's by cover_distance, R1's and R2's from a table of fitted distances by aspect),
    each portrait one framed for a phone, and the segments of u between them."""
    sw, sh = LAPTOP["screen"]
    n = Vector((nrm.x, nrm.y, 0)).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(n).normalized()
    out = dict(F=dict(dir=list(nrm.normalized()), look=list(C), distance="cover"))
    for tag, U_, R_, LK, pts in (("", R1_DIR["up"], R1_DIR["right"], R1_LOOK, False), ("_portrait", PORTRAIT["up"], PORTRAIT["right"], PORTRAIT["look"], True)):
        r1 = (n + up * U_ + right * R_).normalized()
        look = C + Vector(LK)
        r2 = (r1 + right * R2_DIR["right"]).normalized()
        fit_pts = fit_points(pts)
        if pts:                                          # the DM's head and shoulder in frame too, so he is more than a shoulder
            dx, dy = PEOPLE["dm"]["at"]
            fit_pts = fit_pts + [Vector((dx, dy, 1.18)), Vector((dx, dy, 0.80))]
        table_ = []
        for a in ASPECTS:                                # bounded: nine shapes
            sc.render.resolution_x, sc.render.resolution_y = round(1000 * a), 1000
            table_.append([a, round(fit(sc, cam, r1, look, fit_pts), 4)])
        out["R1" + tag] = dict(dir=list(r1), look=list(look), distance_by_aspect=table_)
        out["R2" + tag] = dict(dir=list(r2), look=list(look + Vector(R2_LOOK)), distance_by_aspect=[[a, round(d * R2_D, 4)] for a, d in table_])
    sc.render.resolution_x, sc.render.resolution_y = SIZE
    return out


def table_at(tab, aspect):
    xs = [a for a, _ in tab]
    if aspect <= xs[0]:
        return tab[0][1]
    if aspect >= xs[-1]:
        return tab[-1][1]
    i = max(k for k in range(len(xs)) if xs[k] <= aspect)
    a0, d0 = tab[i]
    a1, d1 = tab[i + 1]
    return d0 + (d1 - d0) * (aspect - a0) / (a1 - a0)


def solve(rules, C, u, aspect):
    """What the page does: the camera's place and look point at u for a window of this shape."""
    sw, sh = LAPTOP["screen"]
    tag = "_portrait" if aspect < 1 else ""

    def pose(name):
        p = rules[name if name == "F" else name + tag]
        d = cover_distance(sw, sh, aspect) if p.get("distance") == "cover" else table_at(p["distance_by_aspect"], aspect)
        return Vector(p["dir"]), Vector(p["look"]), d
    seg_ = next((s for s in CAM_SEGS if s[0] <= u <= s[1]), CAM_SEGS[-1])
    t = smoother((u - seg_[0]) / (seg_[1] - seg_[0]))
    (da, la, ka), (db, lb, kb) = pose(seg_[2]), pose(seg_[3])
    d_dir = da.lerp(db, t).normalized()
    d = math.exp(math.log(ka) + (math.log(kb) - math.log(ka)) * t)
    return C + d_dir * d, la.lerp(lb, t)


def screen_corners(C, nrm):
    sw, sh = LAPTOP["screen"]
    tilt = math.radians(LAPTOP["tilt"])
    up = Vector((0, math.sin(tilt), math.cos(tilt)))
    x = Vector((1, 0, 0))
    return [C + x * (sx * sw / 2) + up * (sy * sh / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def frame_of(pos, look, p, aspect):
    f = (look - pos).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    up = r.cross(f)
    v = p - pos
    z = v.dot(f)
    th = math.tan(FOV / 2 * DEG)
    return (0.5 + v.dot(r) / z / (th * aspect) / 2, 0.5 + v.dot(up) / z / th / 2)


def life(u):
    """The busts' small life: {name: (head yaw, head pitch, lean)} in degrees (yaw + to its own left, pitch + down,
    lean + forward): a slow sway each, two of them turning to each other, one leaning in, the DM nodding at his screen."""
    out = {}
    for k, name in enumerate(PEOPLE):
        ph = k * 1.3
        yaw = 5.0 * math.sin(math.tau * (u - 13) / 1.9 + ph)
        pitch = 3.0 * math.sin(math.tau * (u - 13) / 2.6 + ph * 0.7)
        lean = 0.0
        if name == "p2":                                 # turns to the player on her left
            yaw += 28 * smoother((u - 14.8) / 0.3) * (1 - smoother((u - 15.5) / 0.3))
        if name == "p3":                                 # and he answers
            yaw -= 22 * smoother((u - 14.95) / 0.3) * (1 - smoother((u - 15.55) / 0.3))
        if name == "p4":                                 # leans in over the table
            lean += 9 * smoother((u - 15.0) / 0.5) * (1 - smoother((u - 16.3) / 0.4))
        if name == "dm":                                 # nods along with what he sees on the screen
            pitch += 6 + 4 * math.sin(math.tau * (u - 13) / 0.8)
        out[name] = (round(yaw, 3), round(pitch, 3), round(lean, 3))
    return out


def room_colours(objs, seed=13):
    """world_assets.facet's look without its depsgraph: one colour a face, from the part's own base colour, nudged per
    face and lit a little from above, in a "Col" corner colour, with the island's facet material."""
    import random
    import numpy as np
    import world_assets as wa
    r = random.Random(seed)
    fm = wa.facet_material()
    for o in objs:                                       # bounded: the room's own small meshes
        me = o.data
        m = me.materials[0] if len(me.materials) else None
        c = tuple(m["plain"]) if m is not None and "plain" in m else (0.5, 0.5, 0.5)
        rot = o.matrix_world.to_3x3()
        cols = np.ones((len(me.loops), 4), dtype=np.float32)
        for p in me.polygons:
            up = (rot @ p.normal).normalized().z
            k = (1 + 0.07 * r.uniform(-1, 1)) * (0.88 + 0.16 * (up * 0.5 + 0.5))
            cols[p.loop_start:p.loop_start + p.loop_total, :3] = (c[0] * k * (1 + 0.035 * up), c[1] * k, c[2] * k * (1 - 0.05 * up))
        while len(me.color_attributes):
            me.color_attributes.remove(me.color_attributes[0])
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        col.data.foreach_set("color", cols.ravel())
        me.materials.clear()
        me.materials.append(fm)


def room_kit():
    """out/kit/room__a.glb: the table, the laptop (its screen a separate quad named laptop_screen, its own plain material
    for the page to map the island's picture onto), the lamp (its bulb named lamp_bulb), the pencil, the sheets, the
    bowl and the five busts (each a node with a head node turning about HEAD_PIVOT), the island's facet colours in
    vertex colour. Not the walls, the dice (the page places two d20__c, room.json) or the lights."""
    import kit
    import world_assets as wa
    image = bpy.data.images.get("screen_island.png") or bpy.data.images.load(os.path.join(out_dirs()[1], "screen_island.png"))
    sc, C, nrm = build(image)
    try:
        keep = [o for o in sc.objects if o.type == "MESH" and o.get("part") not in ("walls",) and not o.name.startswith("die_")]
        screen = next(o for o in keep if o.name.startswith("laptop_screen"))
        plain = bpy.data.materials.get("room_screen_plain") or bpy.data.materials.new("room_screen_plain")
        plain.diffuse_color = (0.02, 0.02, 0.025, 1)
        screen.data.materials[0] = plain
        for o in keep:
            o.data["plain"] = True
            m = o.data.materials[0] if o.data.materials else None
            if m is not None and m.node_tree and "Principled BSDF" in m.node_tree.nodes:
                m["plain"] = list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
        sc.view_layers[0].update()
        room_colours([o for o in keep if o is not screen])   # the island's facet look, written here: no depsgraph call (the last one crashed Blender)
        screen.name = "laptop_screen"
        for o in sc.objects:
            if o.name.startswith("lamp_bulb"):
                o.name = "lamp_bulb"
        nodes = set(keep) | {o.parent for o in keep if o.parent} | {o.parent.parent for o in keep if o.parent and o.parent.parent}
        vl = sc.view_layers[0]
        for o in sc.objects:
            o.select_set(o in nodes, view_layer=vl)
        glb = os.path.join(kit.OUT, "kit", "room__a.glb")
        want = dict(filepath=glb, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_cameras=False,
                    export_lights=False, export_texcoords=True)
        known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
        bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})      # the window's own scene (sc is it)
        tris = 0
        for o in keep:
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
        print("ROOM kit", glb, os.path.getsize(glb), "bytes;", len(keep), "meshes,", tris, "triangles")
    finally:
        drop_room()


def drop_room():
    """The room out of the file and the scene's settings as room_scene found them (its world, Freestyle off, the look),
    so the next table.py run starts clean."""
    sc = bpy.context.scene
    world = bpy.data.worlds.get(sc.get("island_world", "")) or _KEEP.get("world")
    if world is not None:
        sc.world = world
    if _KEEP:
        sc.render.use_freestyle, sc.view_layers[0].use_freestyle = _KEEP["fs"], _KEEP["vfs"]
        sc.view_settings.view_transform, sc.view_settings.look = _KEEP["vt"], _KEEP["look"]
        sc.render.film_transparent = _KEEP["film"]
    else:
        sc.render.use_freestyle = sc.view_layers[0].use_freestyle = False
    print("DROPPED the room; the scene's settings put back")
    clear_file()


def room_json():
    """out/kit/room.json: everything the page needs for u 13 to 18 (see the report and each entry's note)."""
    import json
    import kit
    image = bpy.data.images.get("screen_island.png") or bpy.data.images.load(os.path.join(out_dirs()[1], "screen_island.png"))
    sc, C, nrm = build(image)
    try:
        cam = sc.camera
        rules = cam_rules(sc, cam, C, nrm)
        us = [round(13 + i / 100, 4) for i in range(501)]
        # the paint's edge: a plane across the room moving along the R1 camera's right, from the room's far left to its far right
        r1 = Vector(rules["R1"]["dir"])
        d = Vector((-r1.y, r1.x, 0)).normalized()        # the camera's right, level (it looks along -r1)
        objs = [o for o in sc.objects if o.type == "MESH" and o.get("part") != "walls"]
        ext = [(o.matrix_world @ Vector(c)).dot(d) for o in objs for c in o.bound_box]
        lo, hi = min(ext) - SWEEP_SOFT * 2, max(ext) + SWEEP_SOFT * 2
        sweep = [round(lo + (hi - lo) * smoother((u - ROOM_U["sweep"][0]) / (ROOM_U["sweep"][1] - ROOM_U["sweep"][0])), 4) for u in us]
        bulb = next(o for o in sc.objects if o.name.startswith("lamp_light")).matrix_world.translation
        lamp_on = [round(smoother((u - ROOM_U["lamp"][0]) / (ROOM_U["lamp"][1] - ROOM_U["lamp"][0])), 4) for u in us]
        fstop = []
        for u in us:                                     # 0: no blur; else the f-number at FOV 32 and the 24 mm frame
            k = smoother((u - ROOM_U["dof"][0]) / 0.8) * (1 - smoother((u - 16.0) / 0.9))
            fstop.append(round(8.0 / (1 + 5.7 * k), 3) if k > 0.01 else 0)
        busts = {name: dict(yaw=[], pitch=[], lean=[]) for name in PEOPLE}
        for u in us:
            for name, (yw, pt, ln) in life(u).items():
                busts[name]["yaw"].append(yw)
                busts[name]["pitch"].append(pt)
                busts[name]["lean"].append(ln)
        with open(os.path.join(out_dirs()[1], "peek.json")) as fh:
            pk = json.load(fh)
        k_die = 0.017 / 0.37
        out = dict(
            per_u=100, span=[13.0, 18.0], frame="room metres, Blender axes: x right as the DM sits, y away from him across the table, z up; the floor under "
                                              "the table's middle at the origin. Degrees, linear RGB.",
            files=dict(room="room__a.glb", die="d20__c.glb", sprite=["peek_head.png", "peek_head@2x.png"]),
            screen=dict(node="laptop_screen", centre=[round(v, 4) for v in C], normal=[round(v, 5) for v in nrm.normalized()], size=list(LAPTOP["screen"]),
                        corners=[[round(v, 4) for v in p] for p in screen_corners(C, nrm)], corner_order="bottom left, bottom right, top right, top left (as the DM sees it)",
                        picture="the island from table.json's camera at u 13 (the laptop framing), 16:10, mapped corner to corner"),
            camera=dict(fov_vertical=FOV, poses={k: {kk: ([round(x, 5) for x in vv] if isinstance(vv, list) and vv and not isinstance(vv[0], list) else vv) for kk, vv in v.items()} for k, v in rules.items()},
                        segments=[list(s) for s in CAM_SEGS], ease="smoother: t*t*t*(t*(t*6-15)+10) over each segment",
                        rule="pose X: dir (unit, from the screen's centre), look (a point), distance: 'cover' = min(h/2/tan(fov/2), w/2/(tan(fov/2)*aspect)) "
                             "with the screen's w, h, so the screen covers the frame; else interpolated in distance_by_aspect. Windows narrower than tall "
                             "(aspect < 1) use R1_portrait and R2_portrait for R1 and R2. Between A and B at eased t: position = screen centre + "
                             "normalize(lerp(dirA, dirB, t)) * exp(lerp(ln dA, ln dB, t)); look at lerp(lookA, lookB, t); world up +z."),
            reveal=dict(pencil=dict(laptop=list(ROOM_U["bezel"]), table=list(ROOM_U["table"]), rest=list(ROOM_U["rest"]),
                                    groups=dict(laptop=["laptop*"], table=["table_*"], rest=["lamp*", "pencil*", "bowl*", "p*_sheet*", "dm*", "p1*", "p2*", "p3*", "p4*"]),
                                    note="each group drawn on in pencil (dark line on paper, flat pale fill) from 0 to 1 over its span; the laptop's screen is in colour "
                                         "throughout"),
                        paint=dict(origin=[0.0, 0.0, 0.0], direction=[round(v, 5) for v in d], offset=sweep, softness=SWEEP_SOFT,
                                   note="a point P is painted (in its own colours) where dot(P - origin, direction) < offset(u) - softness, pencil where it is "
                                        "> offset + softness, mixed between; offset runs across the whole room over 14.5 to 15.7"),
                        background=dict(pencil=[0.93, 0.91, 0.87], painted=[0.06, 0.048, 0.039], mix="the paint's share of the frame's width: background is "
                                        "painted where the sweep has passed, seen from the camera")),
            lamp=dict(node="lamp_bulb", light_at=[round(v, 4) for v in bulb], colour=[1.0, 0.78, 0.50], blender_watts=LAMP_W, radius=0.03, on=lamp_on,
                      note="strength = on(u) times blender_watts (a point light); its bulb glows with it"),
            dof=dict(focus="the distance from the camera to the screen's centre", fstop=fstop, sensor_height_mm=24.0,
                     note="0 is no blur; the f-number, with the lens of a 32 degree vertical view on a 24 mm frame (41.85 mm)"),
            busts=dict(head_pivot=list(HEAD_PIVOT), nodes={n: dict(root=n, head=n + "_headpivot") for n in PEOPLE}, tracks=busts,
                       note="yaw turns the head about its pivot's z (+ to its own left), pitch about x (+ down), lean tips the whole bust about its base's x (+ forward)"),
            dice=[dict(file="d20__c.glb", at=[x, y, TOP], yaw=20.0 + 50 * i, scale=round(k_die, 4),   # (cleanup pass) the story's die, not the old b
                       note="d20__c's root is the middle of its bottom face (the 20's): at the table top it rests on that face, the 1 up")
                  for i, ((x, y), _) in enumerate(DICE)],
            captions=[dict(text=t, show=[a, b]) for t, a, b in CAPTIONS],
            beat5=dict(chrome=list(BEAT5["chrome"]), dim=list(BEAT5["dim"]), card=list(BEAT5["card"]), peek=list(BEAT5["peek"]),
                       peek_rise=list(BEAT5["peek_rise"]), peek_look=list(BEAT5["peek_look"]),
                       sprite=dict(edge_down=pk["edge_down"], hands_x=pk["hands_x"], width_of_card=0.53, centre_from_card_centre=0.19,
                                   note="the sprite is drawn behind the card's top edge (its rows below edge_down are clear already): width = 0.53 of the card's "
                                        "width, its middle 0.19 of the card's width right of the card's middle, its edge_down row on the card's top edge at rest; "
                                        "it rises from fully below the edge over peek_rise and holds over peek_look")))
        with open(os.path.join(kit.OUT, "kit", "room.json"), "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        print("ROOM json", os.path.join(kit.OUT, "kit", "room.json"), os.path.getsize(os.path.join(kit.OUT, "kit", "room.json")), "bytes")
    finally:
        drop_room()


def room_checks():
    """At u 13 the screen covers 1920 by 911 and 390 by 844 frames; the screen's middle stays in frame at every u for
    both; the room's parts kept apart (their boxes, and the busts' hands over the table)."""
    image = bpy.data.images.get("screen_island.png") or bpy.data.images.load(os.path.join(out_dirs()[1], "screen_island.png"))
    sc, C, nrm = build(image)
    try:
        rules = cam_rules(sc, sc.camera, C, nrm)
        corners = screen_corners(C, nrm)
        for w, h in ((1920, 911), (390, 844)):
            a = w / h
            pos, look = solve(rules, C, 13.0, a)
            pts = [frame_of(pos, look, p, a) for p in corners]
            covered = min(-min(p[0] for p in pts), max(p[0] for p in pts) - 1, -min(p[1] for p in pts), max(p[1] for p in pts) - 1)
            worst = 9.0
            for i in range(501):                         # bounded: every sample
                u = 13 + i / 100
                pos, look = solve(rules, C, u, a)
                c = frame_of(pos, look, C, a)
                worst = min(worst, c[0], 1 - c[0], c[1], 1 - c[1])
            print(f"CHECK {w}x{h}: at u 13 the screen overhangs the frame by at least {round(covered, 4)} of it (>= 0: no bezel); "
                  f"its middle stays inside with a margin of {round(worst, 3)} of the frame at worst over u 13 to 18")
        groups = {}
        for o in sc.objects:
            if o.type != "MESH" or o.get("part") == "walls":
                continue
            top = o
            while top.parent is not None:
                top = top.parent
            key = top.name if top.get("part") in ("people", "lamp", "laptop", "clutter") else o.name
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo, hi = groups.get(key, (Vector((9, 9, 9)), Vector((-9, -9, -9))))
            groups[key] = (Vector([min(lo[i], *(p[i] for p in pts)) for i in range(3)]), Vector([max(hi[i], *(p[i] for p in pts)) for i in range(3)]))
        names = sorted(groups)
        hits = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                (alo, ahi), (blo, bhi) = groups[a], groups[b]
                over = [min(ahi[k], bhi[k]) - max(alo[k], blo[k]) for k in range(3)]
                if min(over) > 0.005 and not (a.startswith("table_") and b.startswith("table_")):
                    hits.append(f"{a}/{b} {round(min(over), 3)}")
        low = {}
        for o in sc.objects:
            if o.name.split(".")[0].endswith("_hand"):
                z = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
                low[o.parent.name] = round(min(low.get(o.parent.name, 9), z - TOP), 4)
        print("CHECK boxes that overlap (pairs, depth m; a bust's box always takes in the table's edge where its arms rest):", hits)
        print("CHECK the busts' hands over the table top (m, >= 0 is clear):", low)
    finally:
        drop_room()


def phone_check():
    """The phone's u 14.5, painted, at 390 by 844: out/work/room/phone_check.jpg (a check, not for the page)."""
    image = bpy.data.images.get("screen_island.png") or bpy.data.images.load(os.path.join(out_dirs()[1], "screen_island.png"))
    sc, C, nrm = build(image)
    try:
        cam = sc.camera
        rules = cam_rules(sc, cam, C, nrm)
        sc.render.resolution_x, sc.render.resolution_y = 390, 844
        pos, look = solve(rules, C, 14.5, 390 / 844)
        place(sc, cam, pos, look)
        looks(sc, "colour")
        dof(sc, cam, None)
        look_dir, work = out_dirs()
        save(pixels(render(sc, os.path.join(work, "phone_check.png"))), os.path.join(work, "phone_check.jpg"), wide=390)
    finally:
        drop_room()


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
