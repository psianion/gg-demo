"""The night, in one place (plan step L2). Night is a second set of light values over the same kit, not a second bake:
a cool, low moon from the day key's direction, the world down to a deep blue-grey, the lantern and the campfire as
the two warm pools, the sheet as night paper ruled in light ink, the mushrooms' spots glowing, fireflies over the
grass and stars drawn on the night paper behind the island.

    NIGHT             the look's numbers. The page is given the same ones (chips.json, plan step L4).
    apply(scene, k)   the assembled scene at night amount k: 0 is the day stage as it stands, 1 is night
    fireflies()       where the fireflies hang, in island metres
    stars()           the dots and the three constellations in the sky behind the island, in backdrop coordinates

The stars are not on the map sheet: it lies almost edge on to the dock camera, and the hero has no sheet at all. They
are on the paper behind the island, above the horizon, the same at every framing (see COVERED for the coordinates).

apply() works on the sky stage (assemble.sky_stage), and on dock.stand() over it: call it once everything is in the
scene, the camera too (the stars are laid out in its frame), and again with another k whenever that should change.
assemble.py's `night` stage is the sky stage with apply() over it (GG_STAGE=night, GG_NIGHT=0 to 1). night_look.py
renders the frames the look is judged by.

Colours are sRGB hex, as the page writes them; a light's strength is in Blender's units (a sun's strength, a lamp's
watts, the world's strength).
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

NIGHT = dict(
    # the key keeps its direction (style rule 3: tabletop.KEY_DIR); by night it is the moon. By day it is 2.0 of #ffe7c8.
    moon=dict(color="#a9c2ff", strength=0.75),
    world=dict(color="#3f5a9c", strength=0.34),           # the light from all round. By day 0.30 of #d9e0ff.
    lantern=dict(day=0.0, night=90.0, pool=140.0, cone=105.0),     # the lantern's lamp, watts; and the pool it throws on the ground below:
                                                          # a spot straight down from the pane, its watts and cone (degrees)
    fire=dict(day=100.0, night=150.0),                    # the campfire's lamp, watts: half again as bright
    # moonlight from the camera's side, low and cool, no shadow: the fill that keeps the goblin and the island's rock
    # reading at night. A sun from that way, its strength at night (none by day) and its colour
    fill=dict(color="#9aa8ff", strength=1.0, way=(0.0, 1.0, -0.35)),
    # dusk: the way the night's colours are reached, never through grey. Each is (night amount, colour) between the
    # day's colour at 0 and the night's at 1, for the page (and the haze), the light from all round, and the key
    dusk=dict(page=((0.30, "#f2b27a"), (0.55, "#c47a8e"), (0.78, "#47407e")),
              world=((0.30, "#ffc48c"), (0.55, "#e294b4"), (0.78, "#5a5cb0")),
              key=((0.30, "#ffb06a"), (0.55, "#ff8f7a"), (0.78, "#8a92e6"))),
    # what the camera sees where the sky still shows (the hero): the foot, the middle and the top of the frame
    sky=("#2b3158", "#1b2240", "#10162b"),
    page="#161b2b",                                       # the page by night: what the docked sheet fades into
    haze="#1b2240",                                       # distance, where the sky still shows
    # the sheet: its paper and its ink by night, as surface colours under the night's light, and the brightness of the
    # day sheet's own colours (linear) that counts as all ink and as bare paper
    sheet=dict(paper="#3c3c40", ink="#a8a6ac", luma=(0.02, 0.45)),
    spots=dict(color=(0.45, 1.0, 0.78), strength=3.0),    # the mushrooms' spots: the manifest's colour, brighter than its 1.1 to carry
    # fireflies: how many, how far they keep from the fire and from under the lantern, how big a point is
    fireflies=dict(count=14, seed=7, color="#dcff6e", strength=14.0, size=0.022, fire=2.4, lantern=2.0),
    # stars: pencil dots and ruled constellations on the backdrop (see COVERED). How many dots besides the
    # constellations' own, the lowest they come, how far apart they keep; a dot's radius, a constellation star's, a
    # line's width and how far short of a star it stops, all as parts of the frame's width; and how far behind the
    # island's middle the renders draw them, in metres.
    stars=dict(seed=11, count=32, color="#dfe6ff", strength=0.9, low=0.30, apart=0.07, dot=(0.0011, 0.0020), big=0.0028,
               line=0.00105, gap=0.0076, behind=9.5),
)

# The backdrop is the night paper behind the island, in coordinates no framing changes: x across the frame, from -1 at
# its left edge to 1 at its right; y from 0 at the horizon (the height in the frame of the island's middle, the point
# (0, 0, 0)) up to 1 at the top of the frame. Sizes on it are parts of the frame's width.
# COVERED is where the island, what stands on it and its clouds cover the backdrop, at the dock framing and at the
# hero's rest view alike (read off both day frames): left, right, foot, top. The stars keep to the open paper.
COVERED = (
    (-0.60, 0.66, 0.00, 0.72),      # the camp: the signpost, the trunks, the lantern on its post, the banner
    (-0.58, 0.06, 0.72, 1.00),      # the big tree's crown, which leaves the top of the dock frame
    (0.30, 0.58, 0.72, 1.00),       # the tall pine, likewise
    (-0.76, -0.44, 0.50, 0.68),     # the hero's clouds: left, right, and the small one at the top
    (0.52, 0.82, 0.37, 0.55),
    (0.00, 0.20, 0.90, 1.00),
)
# The three constellations, star to star: a ladle high on the left, a zigzag on the right, and a small triangle in
# the gap between the big tree and the tall pine, over the lantern.
CONSTELLATIONS = (
    ((-0.95, 0.95), (-0.89, 0.89), (-0.83, 0.87), (-0.77, 0.82), (-0.76, 0.74), (-0.67, 0.75), (-0.66, 0.84), (-0.77, 0.82)),
    ((0.68, 0.86), (0.75, 0.75), (0.81, 0.85), (0.88, 0.73), (0.95, 0.82)),
    ((0.11, 0.76), (0.17, 0.86), (0.25, 0.78), (0.11, 0.76)),
)


def lerp(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def dusk(day, night, k, way):
    """A colour k of the way from day to night (both linear RGB) through the dusk stops named (NIGHT['dusk']): day at 0
    and night at 1 exactly."""
    import paint
    stops = [(0.0, tuple(day))] + [(at, paint.hex_rgb(c)) for at, c in NIGHT["dusk"][way]] + [(1.0, tuple(night))]
    for (k0, c0), (k1, c1) in zip(stops, stops[1:]):
        if k <= k1:
            return blend(c0, c1, (k - k0) / (k1 - k0)) if k1 > k0 else tuple(c1)
    return tuple(night)


def lantern_pool():
    """The spot on the ground under the lantern: out along the arm, which points from the post at the fire."""
    import camp
    import world_assets as wa
    post, fire = Vector(wa.LANTERN_AT), Vector(camp.FIRE)
    return post + (fire - post).normalized() * 0.78


def fireflies():
    """About 14 points over the grass, the same every time: clear of the trodden earth, of the fire and of the
    lantern's pool, and of each other. Each is dict(x, y, z, drift): island metres, and the radius it wanders in."""
    import camp
    import world_assets as wa
    f, r, pool, out = NIGHT["fireflies"], random.Random(NIGHT["fireflies"]["seed"]), lantern_pool(), []
    for _ in range(20000):                               # a bounded number of tries: it runs in the open session
        if len(out) >= f["count"]:
            break
        a, d = r.uniform(0, math.tau), math.sqrt(r.uniform(0.04, 1))
        tall, drift = r.uniform(0.35, 1.25), r.uniform(0.08, 0.22)
        reach = (camp.edge(a) - 0.7) * d
        x, y = math.cos(a) * reach, math.sin(a) * reach
        if camp.dirt(x, y) > 0.25 or math.dist((x, y), camp.FIRE) < f["fire"] or math.dist((x, y), pool) < f["lantern"]:
            continue
        if any(math.dist((x, y), (p["x"], p["y"])) < 1.0 for p in out):
            continue
        out.append(dict(x=round(x, 3), y=round(y, 3), z=round(wa.ground(x, y) + tall, 3), drift=round(drift, 3)))
    return out


def off(p, a, b):
    """How far the point p is from the stroke a to b."""
    ax, ay, bx, by = *a, *b
    n = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / n)) if n else 0.0
    return math.dist(p, (ax + (bx - ax) * t, ay + (by - ay) * t))


def stars():
    """The stars on the night paper behind the island: pencil dots, and three small constellations as polylines from
    star to star. They are in the backdrop's coordinates (see COVERED), the same at every framing, and keep to the
    open paper: clear of the tree crowns, the lantern and the hero's clouds, of each other and of the ruled lines.
    Returns dict(dots, lines, line, gap): a dot is dict(x, y, r), a line a list of [x, y]; r, `line` (a line's width)
    and `gap` (how far short of a star a line stops) are parts of the frame's width."""
    st, r = NIGHT["stars"], random.Random(NIGHT["stars"]["seed"])
    dots = []
    for line in CONSTELLATIONS:
        for p in line:
            if not any((d["x"], d["y"]) == p for d in dots):
                dots.append(dict(x=p[0], y=p[1], r=st["big"]))
    ruled = [(a, b) for line in CONSTELLATIONS for a, b in zip(line, line[1:])]
    full, pad = len(dots) + st["count"], 0.02
    for _ in range(4000):                                # a bounded number of tries: it runs in the open session
        if len(dots) >= full:
            break
        p = (round(r.uniform(-0.98, 0.98), 4), round(r.uniform(st["low"], 0.98), 4))
        size = round(r.uniform(*st["dot"]), 4)
        if any(left - pad < p[0] < right + pad and foot - pad < p[1] < top + pad for left, right, foot, top in COVERED):
            continue
        if any(math.dist(p, (d["x"], d["y"])) < st["apart"] for d in dots) or any(off(p, a, b) < st["apart"] * 0.6 for a, b in ruled):
            continue
        dots.append(dict(x=p[0], y=p[1], r=size))
    return dict(dots=dots, lines=[[list(p) for p in line] for line in CONSTELLATIONS], line=st["line"], gap=st["gap"])


# ---------------------------------------------------------------- the scene at night
def night_seen(world, k):
    """What the camera sees behind the set: the day's sky, or the page (dock.stand), turned to the night's."""
    import paint
    nt = world.node_tree
    seen = next((n for n in nt.nodes if n.type == "BACKGROUND" and n.inputs["Color"].links), None)
    if seen is None:
        return 1.0
    turn = nt.nodes.get("night")
    if turn is None:
        day = seen.inputs["Color"].links[0].from_socket
        sky = nt.nodes.new("ShaderNodeValToRGB")
        sky.name = "night_sky"
        sky.color_ramp.elements.new(0.5)
        nt.links.new(next(n for n in nt.nodes if n.type == "SEPXYZ").outputs["Y"], sky.inputs[0])
        over = nt.nodes.new("ShaderNodeMix")              # the page, where dock.stand has thinned the sky to it
        over.name, over.data_type = "night_page", "RGBA"
        over.inputs[0].default_value = day.node.inputs[0].default_value if day.node.type == "MIX" else 1.0
        nt.links.new(sky.outputs["Color"], over.inputs[7])
        turn = nt.nodes.new("ShaderNodeMix")
        turn.name, turn.data_type = "night", "RGBA"
        nt.links.new(day, turn.inputs[6])
        nt.links.new(over.outputs[2], turn.inputs[7])
        nt.links.new(turn.outputs[2], seen.inputs["Color"])
    # the camera sees the night's sky and page reached through dusk: the turn to them is made early, and they
    # themselves go from the day's colours through the dusk stops to the night's
    days = nt.get("day_seen")
    if days is None:
        day_sky = next((n for n in nt.nodes if n.type == "VALTORGB" and n.name != "night_sky"), None)
        days = [list(e.color[:3]) for e in day_sky.color_ramp.elements] if day_sky else [list(paint.hex_rgb(c)) for c in NIGHT["sky"]]
        page = turn.inputs[6].links[0].from_node if turn.inputs[6].links else None
        days.append(list(page.inputs[6].default_value[:3]) if page is not None and page.type == "MIX" else list(paint.hex_rgb(NIGHT["page"])))
        nt["day_seen"] = days
    days = [list(d) for d in days]
    for stop, day, color in zip(nt.nodes["night_sky"].color_ramp.elements, days[:-1], NIGHT["sky"]):
        stop.color = (*dusk(day, paint.hex_rgb(color), k, "page"), 1)
    nt.nodes["night_page"].inputs[6].default_value = (*dusk(days[-1], paint.hex_rgb(NIGHT["page"]), k, "page"), 1)
    turn.inputs[0].default_value = min(1.0, k * 6.0)
    return nt.nodes["night_page"].inputs[0].default_value


def night_paper(mesh, k):
    """The sheet's own material, turned to night paper: what was ink goes to light ink, what was paper to night paper."""
    import paint
    m = mesh.materials[0]
    if not m.get("night"):
        m = m.copy()
        m.name, m["night"] = "sheet_night", True
        mesh.materials[0] = m
        nt = m.node_tree
        base = nt.nodes["Principled BSDF"].inputs["Base Color"]
        day = base.links[0].from_socket
        luma, bare = nt.nodes.new("ShaderNodeRGBToBW"), nt.nodes.new("ShaderNodeMapRange")
        bare.name = "night_bare"
        inked, turn = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
        inked.name, inked.data_type, turn.name, turn.data_type = "night_ink", "RGBA", "night", "RGBA"
        nt.links.new(day, luma.inputs[0])
        nt.links.new(luma.outputs[0], bare.inputs["Value"])
        nt.links.new(bare.outputs[0], inked.inputs[0])
        nt.links.new(day, turn.inputs[6])
        nt.links.new(inked.outputs[2], turn.inputs[7])
        nt.links.new(turn.outputs[2], base)
    nt, sheet = m.node_tree, NIGHT["sheet"]
    nt.nodes["night_bare"].inputs["From Min"].default_value, nt.nodes["night_bare"].inputs["From Max"].default_value = sheet["luma"]
    nt.nodes["night_ink"].inputs[6].default_value = (*paint.hex_rgb(sheet["ink"]), 1)
    nt.nodes["night_ink"].inputs[7].default_value = (*paint.hex_rgb(sheet["paper"]), 1)
    nt.nodes["night"].inputs[0].default_value = k


def night_points(scene, name, k, color, strength, build, parent=None):
    """A mesh of points of light that only the camera sees, faded in by k. `build` fills its bmesh, once. With
    `parent` the mesh is in that object's own space."""
    import bmesh
    import paint
    o = bpy.data.objects.get(name)
    if o is None:
        if k <= 0:
            return
        bm = bmesh.new()
        build(bm)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        lit, clear, both = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        both.name = "night"
        nt.links.new(clear.outputs[0], both.inputs[1])
        nt.links.new(lit.outputs[0], both.inputs[2])
        nt.links.new(both.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        scene.collection.objects.link(o)
        o.parent = parent
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    nt = o.data.materials[0].node_tree
    lit = next(n for n in nt.nodes if n.type == "EMISSION")
    lit.inputs["Color"].default_value, lit.inputs["Strength"].default_value = (*paint.hex_rgb(color), 1), strength
    nt.nodes["night"].inputs[0].default_value = k
    o.hide_render = o.hide_viewport = k <= 0


def firefly_points(bm):
    import bmesh
    for p in fireflies():
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=NIGHT["fireflies"]["size"], matrix=Matrix.Translation((p["x"], p["y"], p["z"])))


def star_marks(bm, scene):
    """The stars as the scene's camera sees them: a flat dot each and a ruled line from star to star, on a plane facing
    the camera behind the island, the backdrop laid over its frame. The mesh is in the camera's own space (it looks
    down -Z), so it is the camera's child."""
    from bpy_extras.object_utils import world_to_camera_view
    cam, drawn, middle = scene.camera, stars(), Vector((0, 0, 0))
    bpy.context.view_layer.update()
    deep = -(cam.matrix_world.inverted() @ middle).z + NIGHT["stars"]["behind"]
    frame = [v * (deep / -v.z) for v in cam.data.view_frame(scene=scene)]        # top right, foot right, foot left, top left
    left, right, foot, top = frame[2].x, frame[1].x, frame[1].y, frame[0].y
    horizon, wide = lerp(foot, top, world_to_camera_view(scene, cam, middle).y), right - left

    def at(p):
        return Vector((lerp(left, right, (p[0] + 1) / 2), lerp(horizon, top, p[1]), -deep))
    for d in drawn["dots"]:
        c = at((d["x"], d["y"]))
        bm.faces.new([bm.verts.new(c + Vector((math.cos(a / 8 * math.tau), math.sin(a / 8 * math.tau), 0)) * d["r"] * wide) for a in range(8)])
    for line in drawn["lines"]:
        for a, b in zip(line, line[1:]):
            a, b = at(a), at(b)
            way = (b - a).normalized()
            side = Vector((-way.y, way.x, 0)) * drawn["line"] * wide / 2
            a, b = a + way * drawn["gap"] * wide, b - way * drawn["gap"] * wide
            bm.faces.new([bm.verts.new(p) for p in (a - side, b - side, b + side, a + side)])


def lamp(scene, name, kind):
    """A light of this file's own, made once."""
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
        scene.collection.objects.link(o)
    return o


def pool(scene, lit):
    """The lantern's own pool of light on the ground under it: a spot straight down from its pane, as lit as it is."""
    import paint
    at = None
    for o in scene.objects:                              # the pane, through its post's instance
        if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("lantern_post"):
            for c in o.instance_collection.all_objects:
                if c.type == "LIGHT" and c.data.get("glow") == "lantern":
                    at = o.matrix_world @ c.matrix_world.translation
    if at is None:
        return
    o = lamp(scene, "lantern_pool", "SPOT")
    o.location, o.rotation_euler = at - Vector((0, 0, 0.12)), (0, 0, 0)
    li, n = o.data, NIGHT["lantern"]
    li.energy, li.color = n["pool"] * lit, (1.0, 0.62, 0.22)
    li.spot_size, li.spot_blend, li.shadow_soft_size = math.radians(n["cone"]), 0.45, 0.06
    o.hide_render = lit <= 0


def fill(scene, k):
    """Moonlight from the camera's side: a sun with no shadow, as strong as night has fallen."""
    import paint
    f = NIGHT["fill"]
    o = lamp(scene, "night_fill", "SUN")
    o.rotation_euler = Vector(f["way"]).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color, o.data.angle = f["strength"] * k, paint.hex_rgb(f["color"]), math.radians(20)
    o.data.use_shadow = False
    o.hide_render = k <= 0


def apply(scene, k, lantern=None):
    """Set the assembled scene to night amount k: 0 is the day stage exactly as it stands (the lantern dark), 1 is
    night, anything between is that far from one to the other. `lantern` is how far the lantern is lit, 0 to 1, where
    that is not k (the takes light it before night falls and dip it before day comes back). Call it after the stage is
    dressed and the sheet is in; it can be called again with other values."""
    import paint
    import world_assets as wa
    k = max(0.0, min(1.0, k))
    lit = k if lantern is None else lantern
    for o in scene.objects:                              # the key: the sun by day, the moon by night, from the same place
        if o.type == "LIGHT" and o.data.type == "SUN" and o.name != "night_fill":
            day = list(o.data.get("day") or (o.data.energy, *o.data.color))
            o.data["day"] = day
            o.data.energy = lerp(day[0], NIGHT["moon"]["strength"], k)
            o.data.color = dusk(day[1:], paint.hex_rgb(NIGHT["moon"]["color"]), k, "key")
    world = scene.world                                  # the light from all round, and what the camera sees behind the set
    around = world.node_tree.nodes["Background"]
    day = list(world.get("day") or (around.inputs["Strength"].default_value, *around.inputs["Color"].default_value[:3]))
    world["day"] = day
    around.inputs["Strength"].default_value = lerp(day[0], NIGHT["world"]["strength"], k)
    around.inputs["Color"].default_value = (*dusk(day[1:], paint.hex_rgb(NIGHT["world"]["color"]), k, "world"), 1)
    sky = night_seen(world, k)
    tree = scene.compositing_node_group                  # distance fades into the night's haze, or into the night's page
    fog = next((n for n in tree.nodes if n.type == "MIX"), None) if tree else None
    if fog:
        day = list(tree.get("day_haze") or fog.inputs[7].default_value[:3])
        tree["day_haze"] = day
        far = blend(paint.hex_rgb(NIGHT["page"]), paint.hex_rgb(NIGHT["haze"]), sky)
        fog.inputs[7].default_value = (*dusk(day, far, k, "page"), 1)
    watts = lerp(NIGHT["fire"]["day"], NIGHT["fire"]["night"], k)
    for li in bpy.data.lights:                           # the two warm pools
        if li.name.split(".")[0] == "fire_lamp":
            li.energy = watts
            for curve in (li.animation_data.drivers if li.animation_data else ()):      # its flicker is a driver on the same number
                if curve.data_path == "energy":
                    curve.driver.expression = f"{watts}*" + curve.driver.expression.split("*", 1)[1]
    wa.glow(lantern=lit, spots=k)
    for li in bpy.data.lights:
        if li.get("glow") == "lantern":
            li.energy = lerp(NIGHT["lantern"]["day"], NIGHT["lantern"]["night"], lit)
    pool(scene, lit)
    fill(scene, k)
    for m in bpy.data.materials:
        if m.get("glow") == "spots":
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Color"].default_value = (*NIGHT["spots"]["color"], 1)
            b.inputs["Emission Strength"].default_value = NIGHT["spots"]["strength"] * k
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.split(".")[0] == "sheet":
            night_paper(o.data, k)
    f, st = NIGHT["fireflies"], NIGHT["stars"]
    night_points(scene, "night_fireflies", k, f["color"], f["strength"], firefly_points)
    if scene.camera:                                     # the stars are laid out in the camera's frame: none without one
        night_points(scene, "night_stars", k, st["color"], st["strength"], lambda bm: star_marks(bm, scene), parent=scene.camera)
