"""Beat 2, Light: its props (plan step L1). The lantern post with its climbing pegs and a lantern that is out by day,
the taper the goblin lights it with, and the mushrooms with spots that can glow. world_assets.py builds them; this
exports those three pieces into the kit and renders the frames they are judged by.

    node live.mjs run light_props.py GG_STEPS=kit GG_FRAMES="post taper mushroom"     the three pieces, into out/kit and its manifest
    node live.mjs run light_props.py GG_STEPS=look GG_FRAMES="post taper mushroom"    out/look/light/*.png, a small JPEG beside each
    node live.mjs run live_island.py GG_STEPS="stand render" GG_NAME=light/island_hero GG_STAGE=sky GG_VIEW=hero

Pass every GG_ value each time: the open session remembers the last ones. GG_FRAMES picks which frames `look` renders.

What is lit and what is out in a render is world_assets.glow(): see the head of that file.
"""
import importlib
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "look").split()
FRAMES = os.environ.get("GG_FRAMES", "post taper mushroom").split()
PIECES = ("mushroom", "lantern_post", "taper")
SAMPLES = 64
# where the dock camera stands at the end of Beat 1 (dock.py END: 10.437 m from (0, 0, 1.3578), 2 degrees up, square on)
DOCK_CAM = (0.0, -10.4306, 1.7221)


def empty_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    bpy.context.scene.compositing_node_group = None
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)


def fresh():
    import camp, gameart, kit, paint, tabletop, world_assets, assemble      # noqa: E401
    for m in (kit, paint, gameart, tabletop, camp, world_assets, assemble):
        importlib.reload(m)
    return kit, world_assets, assemble


def read_kit(assemble):
    with open(os.path.join(assemble.KIT, "manifest.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(assemble.KIT, "layout.json")) as f:
        layout = json.load(f)
    return manifest, layout


# ---------------------------------------------------------------- the pieces
def export_pieces():
    """Export the three pieces and put them in the kit's manifest, leaving every other entry as it is. The mushroom's
    spots are shaped by the kit's shared rng, so what a whole build makes before the mushroom is built here too and
    thrown away, to leave the rng where a whole build has it. The post and the taper draw nothing from it."""
    kit, wa, assemble = fresh()
    for lib in list(bpy.data.libraries):                 # a file this session has read from cannot be written over
        if os.path.basename(lib.filepath) in [f"{slot}__a.blend" for slot in PIECES]:
            bpy.data.libraries.remove(lib)
    path = os.path.join(wa.KIT, "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    order = list(wa.MODULES)
    for slot in order:
        for variant, build in wa.MODULES[slot].items():
            if slot in PIECES:
                entry = wa.export(build())
                manifest["slots"].setdefault(slot, dict(default=variant, variants={}))["variants"][variant] = entry
                print("MODULE", slot, variant, entry["bounds"], [p["name"] for p in entry["parts"]])
            elif order.index(slot) < order.index("mushroom"):
                for o in build().objects():
                    bpy.data.objects.remove(o, do_unlink=True)
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    print("WROTE", path)
    for peg in wa.lantern_pegs():
        print("PEG", peg["height"], peg["side"], "foot", [round(v, 3) for v in peg["foot"]], "end", [round(v, 3) for v in peg["end"]])


# ---------------------------------------------------------------- the frames
def render(name, size):
    import kit
    scene = bpy.context.scene
    out = os.path.join(kit.OUT, "look", "light", name + ".png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    small = bpy.data.images.load(out)
    small.scale(min(size[0], 1100), round(min(size[0], 1100) * size[1] / size[0]))
    small.file_format = "JPEG"
    small.filepath_raw = out[:-4] + "_small.jpg"
    small.save()
    bpy.data.images.remove(small)
    print("WROTE", out)


def post_frames():
    """The post where it stands in the camp, out and lit: as the dock camera sees it (from where that camera stands,
    turned to the post with a long lens) and three-quarter."""
    empty_scene()
    kit, wa, assemble = fresh()
    scene = bpy.context.scene
    manifest, layout = read_kit(assemble)
    kit.setup_cycles(scene, samples=SAMPLES)
    os.environ["GG_STAGE"], os.environ["GG_VIEW"] = "sky", "hero"
    assemble.assemble(scene, manifest, layout, skip=("d20",))
    assemble.dress(scene, layout)
    x, y = wa.LANTERN_AT
    z = wa.ground(x, y)
    views = (("dock", DOCK_CAM, (x - 0.2, y, z + 1.4), 120), ("34", (x + 3.3, y - 4.5, z + 2.9), (x - 0.25, y, z + 1.45), 62))
    for view, at, look, lens in views:
        kit.add_camera(scene, at, look, lens=lens)
        for state, k in (("dark", 0.0), ("lit", 1.0)):
            wa.glow(lantern=k)
            render(f"post_{view}_{state}", (800, 1100))
    wa.glow(lantern=0.0)


def small_stage():
    """A patch of turf under the sky stage's light, for looking at one piece."""
    empty_scene()
    kit, wa, assemble = fresh()
    scene = bpy.context.scene
    kit.setup_cycles(scene, samples=SAMPLES)
    assemble.sky_stage(scene)
    me = bpy.data.meshes.new("turf")
    ring = [(math.cos(k / 24 * math.tau) * 4.0, math.sin(k / 24 * math.tau) * 4.0, 0.0) for k in range(24)]
    me.from_pydata(ring, [], [list(range(24))])
    me.materials.append(assemble.camp_flat("turf", wa.C["turf"], 0.9))
    scene.collection.objects.link(bpy.data.objects.new("turf", me))
    return kit, wa, assemble, scene


def taper_frames():
    """The taper lit and out, stood on its butt beside the goblin for scale, and close."""
    kit, wa, assemble, scene = small_stage()
    manifest, _ = read_kit(assemble)
    with bpy.data.libraries.load(os.path.join(kit.OUT, "lib", "goblin_lp.blend"), link=False) as (src, dst):      # as assemble.dress loads him
        dst.collections = [c for c in src.collections if c == "goblin"]
    scene.collection.children.link(dst.collections[0])
    stand = kit.group("goblin_at", [o for o in dst.collections[0].all_objects if o.parent is None])
    stand.rotation_euler = (0, 0, math.radians(62))       # turned toward the taper, not the camera
    col = assemble.load(manifest, "taper", "a", {})
    scene.collection.children.link(col)                  # linked whole, as a held thing will be
    root = next(o for o in col.all_objects if o.parent is None)
    root.location = (0.55, -0.25, -wa.TAPER["butt"])
    views = (("taper", (0.35, -3.3, 0.72), (0.2, 0.0, 0.56), 70, (1100, 900)), ("taper_close", (1.05, -1.75, 0.38), (0.55, -0.25, 0.28), 85, (700, 1000)))
    for name, at, look, lens, size in views:
        kit.add_camera(scene, at, look, lens=lens)
        for state, k in (("out", 0.0), ("lit", 1.0)):
            wa.glow(taper=k)
            render(f"{name}_{state}", size)
    wa.glow(taper=0.0)


def mushroom_frames():
    """A mushroom with its spots out, as by day, and glowing."""
    kit, wa, assemble, scene = small_stage()
    manifest, _ = read_kit(assemble)
    o = bpy.data.objects.new("mushroom__a", None)
    o.instance_type = "COLLECTION"
    o.instance_collection = assemble.load(manifest, "mushroom", "a", {})
    scene.collection.objects.link(o)
    kit.add_camera(scene, (0.42, -0.95, 0.42), (0.06, -0.02, 0.11), lens=60)
    for state, k in (("off", 0.0), ("on", 1.0)):
        wa.glow(spots=k)
        render(f"mushroom_{state}", (1000, 800))
    wa.glow(spots=0.0)


def run():
    if "kit" in STEPS:
        empty_scene()
        export_pieces()
        empty_scene()
    if "look" in STEPS:
        for name, frames in (("post", post_frames), ("taper", taper_frames), ("mushroom", mushroom_frames)):
            if name in FRAMES:
                frames()
        space = bpy.context.area.spaces.active           # leave the viewport looking through the last camera, lit
        space.shading.type = "RENDERED"
        space.region_3d.view_perspective = "CAMERA"


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
