"""Beat 2, Light: the frames the night look is judged by (plan step L2). night.py is the night; this stands the island
up at the dock framing or at the hero's rest view and renders it by day and by night.

    node live.mjs run night_look.py GG_FRAMES=dock GG_TAKES="day half night" GG_CHECK=0 GG_KEEP=0

    GG_FRAMES   dock    the island as dock.stand(2) has it, on its sheet: out/look/light2/night_dock_<take>.png
                hero    the island at the hero's rest view, under assemble.py's night stage: night_hero_<take>.png
    GG_TAKES    which to render: day (night amount 0), half (0.5), night (1), or any night amount (0.15). Once a framing's day and night are both
                on disk they are also put in one sheet: night_dock.png (day above night), night_hero.png (day beside night)
    GG_CHECK=1  also says how far night amount 0 is from the day stage: the dock view is rendered once more before
                night.apply() has touched it, and the hero's day is held against out/look/light2/island_hero.png
                (live_island.py, GG_STAGE=sky). It needs the day take.
    GG_KEEP=1   does not stand the island up again: the framing the last run left is lit anew from night.py as it now
                reads, for trying numbers. One framing only.

A small JPEG is written beside every PNG. Pass every GG_ value each time: the open session remembers the last ones.
One framing a run keeps a run short.
"""
import importlib
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

FRAMES = os.environ.get("GG_FRAMES", "dock hero").split()
TAKES = os.environ.get("GG_TAKES", "day half night").split()
CHECK = os.environ.get("GG_CHECK", "0") == "1"
KEEP = os.environ.get("GG_KEEP", "0") == "1"
AMOUNT = dict(day=0.0, half=0.5, night=1.0)
HERO_SIZE, HERO_SAMPLES = (1760, 1400), 96               # as live_island.py renders the hero


def path(name):
    import kit
    return os.path.join(kit.OUT, "look", "light2", name + ".png")


def small(out, wide=1100):
    img = bpy.data.images.load(out)
    w, h = img.size
    img.scale(min(w, wide), round(min(w, wide) * h / w))
    img.file_format = "JPEG"
    img.filepath_raw = out[:-4] + "_small.jpg"
    img.save()
    bpy.data.images.remove(img)


def render(name):
    scene, out = bpy.context.scene, path(name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    small(out)
    print("WROTE", out)


def pixels(name):
    import numpy as np
    img = bpy.data.images.load(path(name))
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def pair(name, first, second, down=False):
    """Two frames in one sheet: the first to the left of the second, or above it."""
    import numpy as np
    a, b = pixels(first), pixels(second)
    both = np.concatenate((b, a), axis=0) if down else np.concatenate((a, b), axis=1)        # rows run from the foot up
    img = bpy.data.images.new(name, both.shape[1], both.shape[0], alpha=False)
    img.pixels.foreach_set(both.ravel())
    img.file_format = "PNG"
    img.filepath_raw = path(name)
    img.save()
    bpy.data.images.remove(img)
    small(path(name), wide=1100 if down else 1800)
    print("WROTE", path(name))


def differ(label, a, b):
    import numpy as np
    d = np.abs(pixels(a)[..., :3] - pixels(b)[..., :3]).max(axis=2) * 255
    print("CHECK", label, "largest step", round(float(d.max()), 1), "of 255, mean", round(float(d.mean()), 3),
          "pixels more than 2 apart", f"{float((d > 2).mean()) * 100:.3f} %")


def night_again(scene, frame):
    """night.py as it now reads, over a scene that may have had the night on it before: its fireflies and stars are
    built again."""
    import night
    importlib.reload(night)
    for name in ("night_fireflies", "night_stars"):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    scene["night_look"] = frame
    print("NIGHT", len(night.fireflies()), "fireflies,", len(night.stars()["dots"]), "stars")
    return night


def takes(scene, night, frame, down):
    for name in TAKES:                                   # a take is day, half or night, or a night amount (the dusk strip)
        night.apply(scene, AMOUNT[name] if name in AMOUNT else float(name))
        render(f"night_{frame}_{name}")
    if all(os.path.exists(path(f"night_{frame}_{name}")) for name in ("day", "night")):
        pair(f"night_{frame}", f"night_{frame}_day", f"night_{frame}_night", down=down)


def dock_frames():
    scene = bpy.context.scene
    if not (KEEP and scene.get("night_look") == "dock"):
        os.environ["GG_STEPS"] = ""                      # dock.py runs its steps when it is read: none
        import dock
        importlib.reload(dock)
        dock.stand(2.0)
        if CHECK:
            render("night_dock_untouched")
    night = night_again(scene, "dock")
    takes(scene, night, "dock", True)
    if CHECK and "day" in TAKES:
        differ("dock, night 0 against the stand untouched:", "night_dock_day", "night_dock_untouched")


def hero_frames():
    scene = bpy.context.scene
    if KEEP and scene.get("night_look") == "hero":
        night = night_again(scene, "hero")
    else:
        os.environ["GG_STEPS"] = ""
        import dock
        importlib.reload(dock)
        dock.empty_scene()
        kit, wa, assemble = dock.fresh()
        night = night_again(scene, "hero")               # before the stage is dressed: assemble's night stage is this module
        with open(os.path.join(assemble.KIT, "manifest.json")) as f:
            manifest = json.load(f)
        with open(os.path.join(assemble.KIT, "layout.json")) as f:
            layout = json.load(f)
        kit.setup_cycles(scene, samples=HERO_SAMPLES, width=HERO_SIZE[0], height=HERO_SIZE[1])
        os.environ["GG_STAGE"], os.environ["GG_VIEW"], os.environ["GG_NIGHT"] = "night", "hero", "0"
        assemble.assemble(scene, manifest, layout, skip=("d20",))
        assemble.dress(scene, layout)
        os.environ["GG_STAGE"] = "sky"                   # as every other script leaves it
    takes(scene, night, "hero", False)
    if CHECK and "day" in TAKES:
        differ("hero, night 0 against island_hero.png:", "night_hero_day", "island_hero")


def run():
    for name, frames in (("dock", dock_frames), ("hero", hero_frames)):
        if name in FRAMES:
            frames()
    space = bpy.context.area.spaces.active               # leave the viewport looking through the last camera, lit
    space.shading.type = "RENDERED"
    space.region_3d.view_perspective = "CAMERA"


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
