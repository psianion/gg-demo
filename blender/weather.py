"""The weather, in one place (plan 4b). Rain and snow are numbers over the same kit, not new bakes, as the night is
(night.py): wet is a darker, cooler, slightly glossier tint with a dimmed, cooled key and a greyer world, the fire
guttering and low-poly streaks falling under the weather cloud and out over the camp; snow whitens each facet by how
far it faces up, the light goes pale and soft, the fire burns warm, flakes hang over the camp and the signpost wears
its snow cap (world_assets.snow_cap, the one new piece).

    WEATHER                    the look's numbers, and the weather cloud's. The page is given the same ones.
    apply(scene, rain, snow)   the assembled scene at rain amount and snow amount, 0 to 1 each: 0 and 0 is the scene
                               exactly as it stood before. It also puts night.py's fireflies and stars out while it
                               rains or snows (HUSH), and takes how grey the clouds are if that is not the larger amount
    streaks()                  where the rain streaks hang, island metres
    flakes()                   where the snowflakes hang, island metres
    cloud_spot(attach, belly)  where the weather cloud's middle is when its loop puff is over `attach`

It works on the assembled scene only (dock.stand, or assemble's stages), at render time: the scene's materials are
copied once (`<name>~wx`) and the copies carry the weather, so the materials world_assets exports never change.
Call it after night.apply(scene, k), and again whenever either amount changes; it keeps what night.apply last set as
the value under the weather, so the two compose in either order of calls.

Colours are sRGB hex, as the page writes them; a light's strength is in Blender's units.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

WEATHER = dict(
    # the weather cloud: cloud__a at this scale (1.81 x 0.97 x 0.59 m at scale 1), its loop puff (the left one, which
    # faces the goblin) in its own metres at scale 1, and where it hangs over the camp: its middle and its flat belly
    cloud=dict(variant="a", scale=2.0, puff=(-0.523, 0.045), park=(3.22, -0.43, 2.85)),
    # wet: every facet multiplied by `tint` and made glossier (roughness times `rough`); the key dimmed to `key` of
    # itself, turned `key_turn` of the way to `key_color` and softened (its angle, radians); the light from all round
    # likewise; the fire's watts times `fire` and its flames squashed (across, up); the clouds multiplied by `cloud`
    wet=dict(tint="#afb9c9", rough=0.55, key=0.50, key_color="#c3cee0", key_turn=0.7, soft=0.85,
             world=0.90, world_color="#aab5c4", world_turn=0.75, fire=0.40, flames=(0.80, 0.50), cloud="#9aa3b0"),
    # snow: each facet goes `turn` of the way to `color` as its normal's height goes over `cover` (flat shaded, so a facet
    # at a time); the key, the light from all round and the fire as for wet; the clouds a paler grey
    snow=dict(color="#eef3f8", cover=(0.40, 0.85), turn=0.92, key=0.75, key_color="#eef2ff", key_turn=0.6, soft=0.70,
              world=1.20, world_color="#dde6f2", world_turn=0.7, fire=1.15, cloud="#c2c8d1"),
    # rain streaks: how many under the cloud and over the rest of the camp, their lengths and width (metres), how far a
    # streak leans across (its foot this many metres to -X a metre of fall), the colour, its glow and how solid; the
    # highest a streak away from the cloud starts
    rain=dict(seed=5, under=190, over=120, length=(0.24, 0.40), width=0.013, slant=0.08, color="#6f8bab", glow=0.35,
              alpha=0.85, top=3.0, edge=0.6),
    # flakes: how many, their radius, colour, glow, the highest they hang, how far in from the island's edge
    flakes=dict(seed=9, count=170, size=(0.022, 0.036), color="#f4f7fb", glow=0.25, top=3.6, edge=0.5),
)


def lerp(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def hexed(c):
    import paint
    return tuple(paint.hex_rgb(c))


# ---------------------------------------------------------------- where things are
def cloud_spot(attach, belly):
    """The cloud's middle (x, y) and belly height when its loop puff hangs over the point `attach` (x, y)."""
    cl = WEATHER["cloud"]
    px, py = cl["puff"]
    return (attach[0] - px * cl["scale"], attach[1] - py * cl["scale"], belly)


def footprint():
    """The parked cloud's outline from above: its middle and half sizes, island metres."""
    cl = WEATHER["cloud"]
    x, y, _ = cl["park"]
    return x, y, 0.905 * cl["scale"], 0.485 * cl["scale"]


def streaks():
    """About 300 streaks, the same every time: most under the parked cloud, from its belly down, the rest over the
    camp; all on the island. Each is dict(x, y, z, len): the top of the streak and how long it is, island metres."""
    import camp
    import world_assets as wa
    rn, r = WEATHER["rain"], random.Random(WEATHER["rain"]["seed"])
    cx, cy, hx, hy = footprint()
    belly = WEATHER["cloud"]["park"][2]
    out = []
    for _ in range(6000):                                # a bounded number of tries: it runs in the open session
        if len(out) >= rn["under"]:
            break
        x, y = cx + r.uniform(-1, 1) * hx * 0.95, cy + r.uniform(-1, 1) * hy * 0.95
        if math.hypot(x, y) > camp.edge(math.atan2(y, x)) - rn["edge"]:
            continue
        g = wa.ground(x, y)
        out.append(dict(x=round(x, 3), y=round(y, 3), z=round(r.uniform(g + 0.3, belly - 0.05), 3), len=round(r.uniform(*rn["length"]), 3)))
    full = len(out) + rn["over"]
    for _ in range(6000):
        if len(out) >= full:
            break
        a, d = r.uniform(0, math.tau), math.sqrt(r.uniform(0.0, 1.0))
        reach = (camp.edge(a) - rn["edge"]) * d
        x, y = math.cos(a) * reach, math.sin(a) * reach
        if abs(x - cx) < hx and abs(y - cy) < hy:
            continue
        g = wa.ground(x, y)
        out.append(dict(x=round(x, 3), y=round(y, 3), z=round(r.uniform(g + 0.3, rn["top"]), 3), len=round(r.uniform(*rn["length"]), 3)))
    return out


def flakes():
    """About 170 flakes over the camp, the same every time. Each is dict(x, y, z, r), island metres."""
    import camp
    import world_assets as wa
    fl, r = WEATHER["flakes"], random.Random(WEATHER["flakes"]["seed"])
    out = []
    for _ in range(6000):
        if len(out) >= fl["count"]:
            break
        a, d = r.uniform(0, math.tau), math.sqrt(r.uniform(0.0, 1.0))
        reach = (camp.edge(a) - fl["edge"]) * d
        x, y = math.cos(a) * reach, math.sin(a) * reach
        g = wa.ground(x, y)
        out.append(dict(x=round(x, 3), y=round(y, 3), z=round(r.uniform(g + 0.15, fl["top"]), 3), r=round(r.uniform(*fl["size"]), 4)))
    return out


# ---------------------------------------------------------------- the scene under the weather
def based(idb, key, now):
    """The value under the weather: what was there before apply() set it, unless something else (night.apply) has set
    it since, in which case that is the new value under it."""
    now = list(now) if hasattr(now, "__len__") else [now]
    was = idb.get("wx_set_" + key)
    if was is not None and len(was) == len(now) and all(abs(a - b) < 1e-5 for a, b in zip(was, now)):
        return list(idb["wx_base_" + key])
    idb["wx_base_" + key] = now
    return now


def put(idb, key, value):
    value = list(value) if hasattr(value, "__len__") else [value]
    idb["wx_set_" + key] = value
    return value if len(value) > 1 else value[0]


def meshes(scene):
    """Every mesh the scene draws, with the name of what it belongs to: (object, owner)."""
    seen = []

    def walk(objs, owner, depth):
        for o in objs:
            if o.type == "MESH":
                seen.append((o, owner))
            if o.instance_type == "COLLECTION" and o.instance_collection and depth < 4:     # bounded: instances inside instances
                walk(o.instance_collection.all_objects, o.name.split("__")[0], depth + 1)
    walk(scene.objects, "", 0)
    return seen


def role(o, owner, m):
    """How the weather treats a material: 'land' takes wet and snow, 'goblin' only wet (he moves: snow on him would
    flicker facet by facet), 'cloud' greys; None is left alone (flames, the lit pane, the sheet, the weather's own)."""
    if not m or not m.use_nodes or "Principled BSDF" not in m.node_tree.nodes or m.get("wx_own"):
        return None
    if m.get("glow") or m.name.startswith(("flame", "sheet", "night_")) or not m.get("vcol"):
        return None
    if owner == "cloud" or o.name.startswith("puff"):
        return "cloud"
    if o.name.startswith(("gl_", "taper")) or (o.parent and o.parent.type == "ARMATURE"):
        return "goblin"
    if o.name.split(".")[0] == "sheet" or owner == "map_sheet":
        return None
    return "land"


def weather_copy(m, kind):
    """The material's weather copy: its base colour through a wet multiply and a snow cover, made once."""
    w = bpy.data.materials.get(m.name + "~wx")
    if w is not None:
        return w
    w = m.copy()
    w.name, w["wx"], w["wx_own"] = m.name + "~wx", kind, True
    nt = w.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = bsdf.inputs["Base Color"]
    src = base.links[0].from_socket if base.links else None
    wet = nt.nodes.new("ShaderNodeMix")
    wet.name, wet.data_type, wet.blend_type = "wx_wet", "RGBA", "MULTIPLY"
    wet.inputs[0].default_value = 0.0
    if src is not None:
        nt.links.new(src, wet.inputs[6])
    else:
        wet.inputs[6].default_value = base.default_value
    cover = nt.nodes.new("ShaderNodeMix")
    cover.name, cover.data_type = "wx_snow", "RGBA"
    geo, up, reach, amount = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMath")
    reach.name, amount.name, amount.operation = "wx_cover", "wx_amount", "MULTIPLY"
    nt.links.new(geo.outputs["Normal"], up.inputs[0])
    nt.links.new(up.outputs["Z"], reach.inputs["Value"])
    nt.links.new(reach.outputs[0], amount.inputs[0])
    amount.inputs[1].default_value = 0.0
    nt.links.new(amount.outputs[0], cover.inputs[0])
    nt.links.new(wet.outputs[2], cover.inputs[6])
    nt.links.new(cover.outputs[2], base)
    w["wx_rough"] = bsdf.inputs["Roughness"].default_value
    return w


def materials(scene, rain, snow, cloud=None):
    """Every material the weather treats swapped for its copy, and the copies set to these amounts. `cloud` is how
    grey the clouds are, where that is not the larger of the two (the cloud's belly greys before the rain)."""
    wt, sn = WEATHER["wet"], WEATHER["snow"]
    copies = set()
    for o, owner in meshes(scene):
        for i, slot in enumerate(o.material_slots):
            m = slot.material
            if m is None:
                continue
            if m.get("wx_own"):
                copies.add(m)
                continue
            kind = role(o, owner, m)
            if kind is None:
                continue
            w = weather_copy(m, kind)
            if slot.link == "OBJECT":
                slot.material = w
            else:
                o.data.materials[i] = w
            copies.add(w)
    for w in copies:
        if not w.get("wx"):
            continue
        nt, kind = w.node_tree, w["wx"]
        wet, amount, reach = nt.nodes["wx_wet"], nt.nodes["wx_amount"], nt.nodes["wx_cover"]
        if kind == "cloud":                              # the clouds go grey: a rain grey, a paler snow grey
            grey = blend(hexed(sn["cloud"]), hexed(wt["cloud"]), rain / (rain + snow)) if rain + snow > 0 else hexed(wt["cloud"])
            wet.inputs[0].default_value, wet.inputs[7].default_value = max(rain, snow) if cloud is None else cloud, (*grey, 1)
            amount.inputs[1].default_value = 0.0
            continue
        wet.inputs[0].default_value, wet.inputs[7].default_value = rain, (*hexed(wt["tint"]), 1)
        reach.inputs["From Min"].default_value, reach.inputs["From Max"].default_value = sn["cover"]
        nt.nodes["wx_snow"].inputs[7].default_value = (*hexed(sn["color"]), 1)
        amount.inputs[1].default_value = snow * sn["turn"] if kind == "land" else 0.0
        nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = w["wx_rough"] * lerp(1.0, wt["rough"], rain)
    return len(copies)


def lights(scene, rain, snow):
    """The key, the light from all round and the fire, from what night.apply (or the stage) last set."""
    wt, sn = WEATHER["wet"], WEATHER["snow"]
    for o in scene.objects:                              # the key: the sun by day, the moon by night
        if o.type == "LIGHT" and o.data.type == "SUN" and o.name != "night_fill":
            li = o.data
            e, c, a = based(li, "energy", li.energy)[0], based(li, "color", li.color), based(li, "angle", li.angle)[0]
            c = blend(blend(c, hexed(wt["key_color"]), wt["key_turn"] * rain), hexed(sn["key_color"]), sn["key_turn"] * snow)
            li.energy = put(li, "energy", e * lerp(1.0, wt["key"], rain) * lerp(1.0, sn["key"], snow))
            li.color = put(li, "color", c)
            li.angle = put(li, "angle", max(a, lerp(a, wt["soft"], rain), lerp(a, sn["soft"], snow)))
    world = scene.world
    around = world.node_tree.nodes["Background"]
    s = based(world, "strength", around.inputs["Strength"].default_value)[0]
    c = based(world, "color", around.inputs["Color"].default_value[:3])
    c = blend(blend(c, hexed(wt["world_color"]), wt["world_turn"] * rain), hexed(sn["world_color"]), sn["world_turn"] * snow)
    around.inputs["Strength"].default_value = put(world, "strength", s * lerp(1.0, wt["world"], rain) * lerp(1.0, sn["world"], snow))
    around.inputs["Color"].default_value = (*put(world, "color", c), 1)
    k = lerp(1.0, wt["fire"], rain) * lerp(1.0, sn["fire"], snow)
    for li in bpy.data.lights:                           # the fire: its flicker is a driver on its watts
        if li.name.split(".")[0] != "fire_lamp":
            continue
        for curve in (li.animation_data.drivers if li.animation_data else ()):
            if curve.data_path == "energy":
                head, tail = curve.driver.expression.split("*", 1)
                watts = based(li, "watts", float(head))[0]
                curve.driver.expression = f"{put(li, 'watts', round(watts * k, 4))}*" + tail
        li.energy = put(li, "energy", based(li, "energy", li.energy)[0] * k)
    across, up = blend((1.0, 1.0), wt["flames"], rain)
    for o, owner in meshes(scene):                       # the flames gutter down toward their roots
        if owner == "campfire" and o.name.startswith("flame"):
            was = o.get("wx_scale") or list(o.scale)
            o["wx_scale"] = was
            o.scale = (was[0] * across, was[1] * across, was[2] * up)


def points(scene, name, amount, color, glow, alpha, build):
    """A mesh of streaks or flakes on the island, faded in by `amount`. `build` fills its bmesh, once."""
    import bmesh
    o = bpy.data.objects.get(name)
    if o is None:
        if amount <= 0:
            return
        bm = bmesh.new()
        build(bm)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        m = bpy.data.materials.new(name)
        m.use_nodes, m["wx_own"] = True, True
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        scene.collection.objects.link(o)
        o.visible_shadow = o.visible_diffuse = False
    b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexed(color), 1)
    b.inputs["Emission Color"].default_value = (*hexed(color), 1)
    b.inputs["Emission Strength"].default_value = glow
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Alpha"].default_value = alpha * amount
    o.hide_render = o.hide_viewport = amount <= 0


def streak_marks(bm):
    """Each streak a thin three-sided prism, leaning a little to -X as it falls."""
    rn = WEATHER["rain"]
    for s in streaks():
        top, foot = Vector((s["x"], s["y"], s["z"])), Vector((s["x"] - rn["slant"] * s["len"], s["y"], s["z"] - s["len"]))
        rings = [[bm.verts.new(p + Vector((math.cos(a), math.sin(a), 0)) * rn["width"] / 2) for a in (0.3, 0.3 + math.tau / 3, 0.3 + 2 * math.tau / 3)] for p in (top, foot)]
        for k in range(3):
            m = (k + 1) % 3
            bm.faces.new((rings[0][k], rings[0][m], rings[1][m], rings[1][k]))
        bm.faces.new(rings[0])
        bm.faces.new(rings[1][::-1])


def flake_marks(bm):
    """Each flake a small octahedron, turned at random, so it catches the light a facet at a time."""
    import bmesh
    r = random.Random(WEATHER["flakes"]["seed"] + 1)
    for f in flakes():
        turn = Matrix.Rotation(r.uniform(0, math.pi), 4, Vector((r.uniform(-1, 1), r.uniform(-1, 1), 1)).normalized())
        bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=f["r"], radius2=0.0, depth=f["r"] * 1.4,
                              matrix=Matrix.Translation((f["x"], f["y"], f["z"] + f["r"] * 0.7)) @ turn)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.0, radius2=f["r"], depth=f["r"] * 1.4,
                              matrix=Matrix.Translation((f["x"], f["y"], f["z"] - f["r"] * 0.7)) @ turn)


def snow_cap(scene, snow):
    """The signpost's snow (world_assets.snow_cap), built once into the scene on the signpost, each piece grown up
    from its foot by `snow`."""
    import world_assets as wa
    post = next((o for o in scene.objects if o.name.startswith("signpost__") and o.instance_type == "COLLECTION"), None)
    root = bpy.data.objects.get("weather_snow_cap")
    if root is None:
        if snow <= 0 or post is None:
            return
        mod = wa.MODULES["snow_cap"]["signpost"]()
        root = mod.root
        root.name = "weather_snow_cap"
        root.matrix_world = post.matrix_world.copy()
    for c in root.children_recursive:
        if c.type != "MESH":
            continue
        was = c.get("wx_scale") or list(c.scale)
        c["wx_scale"] = was
        grow = max(0.02, snow)
        c.scale = (was[0] * lerp(0.7, 1.0, grow), was[1] * lerp(0.7, 1.0, grow), was[2] * grow)
        c.hide_render = c.hide_viewport = snow <= 0


def hush(scene, amount):
    """night.py's fireflies and stars put out by the weather: drawn at what night.apply set them to, times
    1 - amount x HUSH."""
    for name, k in HUSH.items():
        o = bpy.data.objects.get(f"night_{name}")
        if o is None:
            continue
        mix = o.data.materials[0].node_tree.nodes["night"]
        night = based(mix, "fade", mix.inputs[0].default_value)[0]
        mix.inputs[0].default_value = put(mix, "fade", night * (1 - amount * k))
        o.hide_render = o.hide_viewport = night * (1 - amount * k) <= 0


HUSH = dict(fireflies=1.0, stars=1.0)                    # how far rain or snow puts out night.py's fireflies and stars


def apply(scene, rain, snow, cloud=None):
    """Set the assembled scene to these amounts of rain and snow (0 to 1 each; 0 and 0 is the scene as it stood).
    `cloud`: how grey the clouds are, if not the larger of the two. Call it after night.apply(); it can be called
    again with other values."""
    rain, snow = max(0.0, min(1.0, rain)), max(0.0, min(1.0, snow))
    snow_cap(scene, snow)                                # first, so its own material is treated with the rest
    n = materials(scene, rain, snow, cloud)
    hush(scene, max(rain, snow))
    lights(scene, rain, snow)
    rn, fl = WEATHER["rain"], WEATHER["flakes"]
    points(scene, "weather_rain", rain, rn["color"], rn["glow"], rn["alpha"], streak_marks)
    points(scene, "weather_snow", snow, fl["color"], fl["glow"], 1.0, flake_marks)
    return n
