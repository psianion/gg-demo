"""The review's studio: the shipped models and the proposed ones under the page's own lights, one camera for both,
and the pack that shows them side by side (docs/2026-12-23-story-models-review/index.html).

    node live.mjs run review.py GG_DO=import      the shipped files into the collection review_now, far off to one side
    node live.mjs run review.py GG_DO=page        write index.html from out/v2/items.json and frames.json (pack_v2.py writes the rest)

The other *_v2.py scripts import this one and call pair(). Nothing that was in the scene is touched: what a render has
to change (engine, size, camera, world, the scene's own lights) is put back at the end of each run.
"""
import contextlib
import html
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)

KIT = os.path.join(HERE, "..", "story-v1", "public", "models", "kit")
WORK = os.path.join(HERE, "out", "v2")
PACK = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-models-review"))
ITEMS = os.path.join(WORK, "items.json")
HOME = Vector((200, 0, 0))                               # the studio's middle: clear of the island that stands in the scene
PAPER = "#f7f5f0"
V = Vector


def lin(h):
    h = h.lstrip("#")
    s = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in s)


def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


# ---------------------------------------------------------------- collections
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def home():
    e = bpy.data.objects.get("rv_home")
    if e is None:
        e = bpy.data.objects.new("rv_home", None)
        coll("review_studio").objects.link(e)
        e.location = HOME
        bpy.context.view_layer.update()
    return e


def ours():
    out, todo = [], [bpy.data.collections.get(n) for n in ("review_now", "review_v2", "review_studio")]
    while todo:
        c = todo.pop()
        if c:
            out += [o for o in c.objects if o]
            todo += list(c.children)
    return out


def clear(name, parent="review_v2"):
    """An empty collection of ours called name: what an earlier run of the same script left in it is taken away."""
    assert parent.startswith("review_")
    c = coll(name, coll(parent))
    arms, mes = set(), set()
    for o in list(c.objects):
        (arms if o.type == "ARMATURE" else mes if o.type == "MESH" else set()).add(o.data)
        bpy.data.objects.remove(o, do_unlink=True)
    for m in mes:
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for a in arms:
        if a.users == 0:
            bpy.data.armatures.remove(a)
    return c


def settle(objs):
    """Stand new pieces in the studio."""
    h = home()
    for o in objs:
        if o.parent is None:
            o.parent = h
    bpy.context.view_layer.update()
    return objs


# ---------------------------------------------------------------- the shipped models
def shipped(slot):
    """The objects of a shipped file, imported once: shipped('anvil__a')."""
    c = bpy.data.collections.get("now_" + slot)
    if c and len(c.objects):
        return list(c.objects)
    s = bpy.context.scene
    keep = (s.frame_start, s.frame_end, s.render.fps, s.frame_current)
    before = set(bpy.data.objects)
    cols = set(bpy.data.collections)
    acts = {a.name for a in bpy.data.actions}
    bpy.ops.import_scene.gltf(filepath=os.path.normpath(os.path.join(KIT, slot + ".glb")))
    new = [o for o in bpy.data.objects if o not in before]
    c = coll("now_" + slot, coll("review_now"))
    for o in new:
        for k in list(o.users_collection):
            k.objects.unlink(o)
        if o.type == "MESH" and o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        c.objects.link(o)
        o["part"] = o.name.split(".")[0]
        o.name = "now_" + slot.split("__")[0] + "_" + o.name
        if o.type == "LIGHT":
            o.hide_render = True
        if o.type == "MESH":
            for sl in o.material_slots:
                sl.material = plain(sl.material)
        if o.type == "ARMATURE":
            for t in (o.animation_data.nla_tracks if o.animation_data else []):
                t.mute = True
    for k in [k for k in bpy.data.collections if k not in cols and k != c and k.name != "review_now"]:
        if not len(k.objects) and not len(k.children):
            bpy.data.collections.remove(k)
    for a in bpy.data.actions:
        if a.name not in acts:
            a["from"] = slot
            a.use_fake_user = True
    s.frame_start, s.frame_end, s.render.fps = keep[:3]
    s.frame_set(keep[3])
    settle([o for o in c.objects])
    return list(c.objects)


def plain(m):
    """The page's flat material for a shipped mesh: its vertex colour at roughness 0.85. What glows keeps its own."""
    if m is None:
        return m
    nm = m.name.split(".")[0]
    if nm == "facet":
        p = bpy.data.materials.get("rv1_facet")
        if p is None:
            p = bpy.data.materials.new("rv1_facet")
            nt = p.node_tree
            nt.nodes.clear()
            out, b, a = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfPrincipled", "VertexColor"))
            nt.links.new(a.outputs[0], b.inputs["Base Color"])
            nt.links.new(b.outputs[0], out.inputs[0])
            b.inputs["Roughness"].default_value = 0.85
            b.inputs["Specular IOR Level"].default_value = 0.25
        return p
    return m


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")


# ---------------------------------------------------------------- the studio
SUNS = (("rv_key", "#ffd9a8", 1.75, (-0.52, -0.42, 0.74)), ("rv_fill", "#ccdeff", 0.6, (27, -23, 18)))
HEMI = ("#e6ecff", "#7a6650", 1.15)


def rig_up():
    """The page's key, fill and sky (stage/Stage.tsx) and the camera. Returns the camera."""
    c = coll("review_studio")
    for name, col, power, way in SUNS:
        o = bpy.data.objects.get(name)
        if o is None:
            o = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
            c.objects.link(o)
        o.data.energy, o.data.color, o.data.angle = power, lin(col), math.radians(2.0)
        o.rotation_euler = V(way).to_track_quat("Z", "Y").to_euler()
        o.data.use_shadow = name == "rv_key"
    w = bpy.data.worlds.get("rv_world")
    if w is None:
        w = bpy.data.worlds.new("rv_world")
        nt = w.node_tree
        nt.nodes.clear()
        out, bg, geo, sep, gt, mix = (nt.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexCoord", "SeparateXYZ", "Math", "MixRGB"))
        gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.0
        nt.links.new(geo.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs[0])
        nt.links.new(mix.outputs[0], bg.inputs[0])
        nt.links.new(bg.outputs[0], out.inputs[0])
        mix.name, bg.name = "hemi", "bg"
    sky(HEMI)
    cam = bpy.data.objects.get("rv_cam")
    if cam is None:
        cam = bpy.data.objects.new("rv_cam", bpy.data.cameras.new("rv_cam"))
        c.objects.link(cam)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start, cam.data.clip_end = 0.05, 400
    return cam


def sky(hemi):
    n = bpy.data.worlds["rv_world"].node_tree.nodes
    n["hemi"].inputs[1].default_value = (*lin(hemi[1]), 1)
    n["hemi"].inputs[2].default_value = (*lin(hemi[0]), 1)
    n["bg"].inputs[1].default_value = hemi[2] / math.pi


@contextlib.contextmanager
def studio(samples=32):
    """Everything a render needs, put back after."""
    s = bpy.context.scene
    r = s.render
    names = ("engine", "resolution_x", "resolution_y", "resolution_percentage", "film_transparent", "use_compositing", "filepath", "use_freestyle")
    old = {n: getattr(r, n) for n in names}
    fmt = (r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth)
    cam0, world0, frame0 = s.camera, s.world, s.frame_current
    view = (s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure, s.view_settings.gamma)
    mine = set(ours())
    lamps = [(o, o.hide_render) for o in bpy.data.objects if o.type == "LIGHT" and o not in mine]
    screens = [a.spaces.active.shading for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == "VIEW_3D"]
    shades = [x.type for x in screens]
    eev = {n: getattr(s.eevee, n) for n in ("taa_render_samples", "use_raytracing", "use_shadows") if hasattr(s.eevee, n)}
    try:
        for x in screens:                                # the viewport need not render along
            x.type = "SOLID"
        cam = rig_up()
        for o, _ in lamps:
            o.hide_render = True
        s.camera, s.world = cam, bpy.data.worlds["rv_world"]
        r.engine = "BLENDER_EEVEE"
        r.film_transparent, r.use_compositing, r.use_freestyle, r.resolution_percentage = True, False, False, 100
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGBA", "8"
        s.view_settings.view_transform = "Standard"
        s.view_settings.look, s.view_settings.exposure, s.view_settings.gamma = "None", 0, 1
        s.eevee.taa_render_samples = samples
        s.eevee.use_raytracing = False
        s.eevee.use_shadows = True
        yield cam
    finally:
        for o, h in lamps:
            o.hide_render = h
        s.camera, s.world = cam0, world0
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = fmt
        for n, x in old.items():
            setattr(r, n, x)
        for n, x in eev.items():
            setattr(s.eevee, n, x)
        s.view_settings.view_transform = view[0]
        s.view_settings.look, s.view_settings.exposure, s.view_settings.gamma = view[1:]
        if s.frame_current != frame0:
            s.frame_set(frame0)
        for x, t in zip(screens, shades):
            x.type = t


def show(objs):
    on = set(objs)
    for o in ours():
        if o.type in ("MESH", "CURVE"):
            o.hide_render = o not in on
        elif o.type == "LIGHT":
            o.hide_render = not (o.name in ("rv_key", "rv_fill") or o in on)


def points(objs, keep=None):
    deps = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        a = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", a)
        ev.to_mesh_clear()
        m = np.array(o.matrix_world)
        out.append(a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    a = np.concatenate(out) if out else np.zeros((1, 3))
    return a


def frame(cam, pts, az=-28, el=14, aspect=1.0, fov=24, fill=0.9):
    """Aim the camera so the points just fill the picture: az round from the front (-Y), el up."""
    a, e = math.radians(az), math.radians(el)
    way = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    q = way.to_track_quat("Z", "Y")
    R = np.array(q.to_matrix())
    loc = pts @ R
    t = math.tan(math.radians(fov) / 2)
    cx, cy = (loc[:, 0].min() + loc[:, 0].max()) / 2, (loc[:, 1].min() + loc[:, 1].max()) / 2
    d = 1.0
    for _ in range(6):
        d = max((np.abs(loc[:, 0] - cx) / (t * aspect * fill) + loc[:, 2]).max(), (np.abs(loc[:, 1] - cy) / (t * fill) + loc[:, 2]).max())
        x, y, z = loc[:, 0] - cx, loc[:, 1] - cy, d - loc[:, 2]
        cx += ((x / z).max() + (x / z).min()) / 2 * z.mean()
        cy += ((y / z).max() + (y / z).min()) / 2 * z.mean()
    cam.location = V(R @ np.array([cx, cy, d]))
    cam.rotation_euler = q.to_euler()
    cam.data.angle_y = math.radians(fov)
    cam.data.shift_x = cam.data.shift_y = 0


def shoot(path, size, paper=PAPER, quality=90, grade=None):
    """Render what is shown and lay it on the paper. Returns the picture as an array, rows from the bottom."""
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = size
    tmp = os.path.join(WORK, "_shot.png")
    s.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    a = load(tmp)
    back = srgb(paper) if isinstance(paper, str) else paper
    k = a[..., 3:4]
    rgb = a[..., :3] * k + back * (1 - k)
    if grade:
        rgb = grade(rgb, k)
    if path:
        save(rgb, path, quality)
    return rgb


def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def save(rgb, path, quality=90):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w = rgb.shape[:2]
    img = bpy.data.images.new("rv_out", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(rgb[..., :3], 0, 1)
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = path
    img.file_format = "JPEG"
    img.save(quality=quality)
    bpy.data.images.remove(img)


def shrink(a, w, h):
    """Resize by area (down) or nearest (up)."""
    H, W = a.shape[:2]
    ys, xs = np.linspace(0, H, h + 1), np.linspace(0, W, w + 1)
    if h >= H or w >= W:
        return a[np.clip(((np.arange(h) + 0.5) * H / h).astype(int), 0, H - 1)][:, np.clip(((np.arange(w) + 0.5) * W / w).astype(int), 0, W - 1)]
    c = np.pad(a.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0)))
    y, x = ys.round().astype(int), xs.round().astype(int)
    s = c[y[1:]][:, x[1:]] - c[y[:-1]][:, x[1:]] - c[y[1:]][:, x[:-1]] + c[y[:-1]][:, x[:-1]]
    return (s / ((y[1:] - y[:-1])[:, None, None] * (x[1:] - x[:-1])[None, :, None])).astype(np.float32)


def write(a, text, x, y, size=20, colour=(0.13, 0.13, 0.13)):
    """Letters onto an array (rows from the bottom), y the base line from the bottom."""
    import blf
    import imbuf
    h, w = a.shape[:2]
    bw = min(w - x, int(size * 0.62 * len(text)) + 20)
    if bw <= 4:
        return
    buf = imbuf.new((bw, int(size * 1.6)))
    blf.size(0, size)
    blf.position(0, 2, int(size * 0.4), 0)
    blf.color(0, 1, 1, 1, 1)
    with blf.bind_imbuf(0, buf):
        blf.draw_buffer(0, text)
    p = os.path.join(WORK, "_text.png")
    imbuf.write(buf, filepath=p)
    t = load(p)
    k = np.maximum(t[..., 0:1], 0) * t[..., 3:4]
    y0 = max(0, y - int(size * 0.4))
    th = min(k.shape[0], h - y0)
    k = k[:th]
    a[y0:y0 + th, x:x + bw] = a[y0:y0 + th, x:x + bw] * (1 - k) + np.array(colour, np.float32) * k


# ---------------------------------------------------------------- items
def items():
    return json.load(open(ITEMS, encoding="utf8")) if os.path.exists(ITEMS) else {}


def note(id, **kw):
    d = items()
    e = d.setdefault(id, {"shots": []})
    e.update({k: v for k, v in kw.items() if v is not None})
    os.makedirs(WORK, exist_ok=True)
    json.dump(d, open(ITEMS, "w", encoding="utf8"), indent=1, ensure_ascii=False)


SIZE = (640, 640)


def pair(id, title, text, before, after, views=(("", {}),), focus=None, tb=None, ta=None, group=None, size=SIZE, story=False, fresh=True, pose=None, both=True):
    """Before and after from the same camera. views: (label, camera options). focus: the objects or points to frame
    (else both models). story: also at the size they have in the story, 180 px tall. Call inside studio()."""
    cam = bpy.data.objects["rv_cam"]
    before, after = [o for o in before or []], [o for o in after or []]
    shots = []
    skip = 0 if fresh else len(items().get(id, {"shots": []})["shots"])
    pts = focus if isinstance(focus, np.ndarray) else points(focus if focus else (before if both else []) + after)
    for i, (label, opt) in enumerate(views):
        opt = dict(opt)
        sz = opt.pop("size", size)
        p = opt.pop("focus", None)
        frame(cam, pts if p is None else p, aspect=sz[0] / sz[1], **opt)
        row = {"label": label, "size": sz}
        for side, objs in (("before", before), ("after", after)):
            if not objs:
                continue
            show(objs)
            f = f"items/{id}_{i + skip}_{side}.jpg"
            shoot(os.path.join(PACK, f), sz)
            row[side] = f
        shots.append(row)
    if story:
        sz = (300, 220)
        frame(cam, points(before or after), az=-28, el=12, aspect=sz[0] / sz[1], fov=24, fill=180 / 220)
        row = {"label": "at story size", "size": sz, "story": True}
        for side, objs in (("before", before), ("after", after)):
            if objs:
                show(objs)
                f = f"items/{id}_story_{side}.jpg"
                shoot(os.path.join(PACK, f), sz, quality=94)
                row[side] = f
        shots.append(row)
    d = items().get(id, {"shots": []})
    note(id, title=title, note=text, group=group, tb=tris(before) if tb is None else tb, ta=tris(after) if ta is None else ta,
         shots=shots if fresh else d["shots"] + shots)
    print("PAIR", id, "tris", items()[id]["tb"], "->", items()[id]["ta"], len(shots), "views")


def points_in(objs, lo, hi):
    """Points of objs inside a box, in the studio's own space: what a close view frames."""
    a = points(objs) - np.array(HOME)
    k = np.all((a >= np.array(lo)) & (a <= np.array(hi)), axis=1)
    return a[k] + np.array(HOME)


def look_sheet(ids, path, cell=300, cols=3, stories=False, max_views=3):
    """Pairs of several items in one picture, for checking and for the pack."""
    d = items()
    tiles = []
    for i in ids:
        if i not in d:
            continue
        for sh in d[i]["shots"][:max_views]:
            if sh.get("story") and not stories:
                continue
            tiles.append((i, d[i], sh))
    gap, cap = 14, 30
    rows = math.ceil(len(tiles) / cols)
    W, H = cols * (cell * 2 + 4 + gap) + gap, rows * (cell + cap + gap) + gap
    out = np.ones((H, W, 3), np.float32) * np.array((1, 1, 1), np.float32)
    for n, (i, e, sh) in enumerate(tiles):
        x0, y0 = gap + (n % cols) * (cell * 2 + 4 + gap), H - (n // cols + 1) * (cell + cap + gap)
        for k, side in enumerate(("before", "after")):
            if side not in sh:
                write(out, "none today", x0 + k * (cell + 4) + 10, y0 + cell // 2, 15, (0.5, 0.5, 0.5))
                continue
            a = load(os.path.join(PACK, sh[side]))[..., :3]
            h, w = a.shape[:2]
            z = min(cell / w, cell / h)
            if sh.get("story"):
                z = min(1, z)
            a = shrink(a, int(w * z), int(h * z))
            hh, ww = a.shape[:2]
            cell_bg = np.ones((cell, cell, 3), np.float32) * srgb(PAPER)
            oy, ox = (cell - hh) // 2, (cell - ww) // 2
            cell_bg[oy:oy + hh, ox:ox + ww] = a
            out[y0:y0 + cell, x0 + k * (cell + 4):x0 + k * (cell + 4) + cell] = cell_bg
        write(out, f"{i}  {e['title']}{'  ' + sh['label'] if sh['label'] else ''}   {e.get('tb') or 0} to {e.get('ta') or 0}", x0, y0 + cell + 9, 15)
    save(out, path, 88)
    print("SHEET", path, W, H)


# ---------------------------------------------------------------- the page
GROUPS = (("G", "Goblin"), ("P", "Party"), ("S", "Skeletons"), ("H", "Hero props"), ("C", "Camp props"), ("N", "Nature"), ("I", "Island"), ("R", "Room"), ("X", "New pieces"))


def order(i):
    head = i[0]
    who = {"B": 0, "F": 1, "M": 2, "W": 3}
    rest = i[1:]
    a = who.get(rest[:1], 0)
    num = "".join(ch for ch in rest if ch.isdigit())
    return ([g for g, _ in GROUPS].index(head) if head in dict(GROUPS) else 99, a, int(num or 0), i)


def page():
    d = items()
    css = """body{margin:0;background:#fff;color:#222;font:16px/1.5 system-ui,sans-serif}main{max-width:1360px;margin:0 auto;padding:28px 24px 80px}
h1{font-size:30px;margin:0 0 6px}h2{font-size:24px;margin:56px 0 6px;padding-top:14px;border-top:1px solid #ddd}h3{font-size:18px;margin:30px 0 2px}p{margin:4px 0 10px;max-width:86ch}
nav{position:sticky;top:0;background:#fff;padding:10px 0;border-bottom:1px solid #ddd;z-index:2}nav a{margin-right:16px;color:#1f5a34}
.row{display:flex;gap:6px 18px;flex-wrap:wrap}.pair{display:flex;gap:4px;flex-wrap:wrap}figure{margin:0 0 10px}figure img{display:block;max-width:100%;height:auto;background:#f7f5f0}
figcaption{font-size:13px;color:#555;padding:3px 0}.t{color:#555;font-size:14px}.f3{display:grid;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:8px}.sw{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 12px}.sw span{font-size:12px;width:104px}.sw i{display:block;height:34px;border:1px solid #ccc}"""
    esc = html.escape
    o = ["<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Story models: before and after</title><style>" + css + "</style><main>",
         "<h1>Story models: before and after</h1><p>Left is what the site ships today, right is the proposal. Same camera, same lights (the page's own), same paper. Answer by id: in, change (how), or out. Nothing here is on the website.</p>",
         "<p class=t>Not in the page yet, only imitated here: the glow on what burns, the rim of light on figures, the soft contact shadow under them. Where a picture has any of these it says so.</p><nav>"]
    have = [(g, n) for g, n in GROUPS if any(i[0] == g for i in d)]
    extra = os.path.join(WORK, "frames.json")
    fr = json.load(open(extra, encoding="utf8")) if os.path.exists(extra) else {}
    if fr:
        o.append("<a href=#frames>Frames</a><a href=#looks>Looks</a><a href=#palettes>Page colours</a>")
    o += [f"<a href=#{g}>{n}</a>" for g, n in have] + ["</nav>"]
    for key, head in (("frames", "Overall frames"), ("looks", "The six looks"), ("palettes", "Page colours, on the real page")):
        fs = {k: v for k, v in fr.items() if key == ("frames" if k[0] == "F" else "palettes" if k[-1] == "p" else "looks")}
        if not fs:
            continue
        o.append(f"<h2 id={key}>{head}</h2>")
        for k in sorted(fs, key=lambda x: int(x[1:].rstrip('p'))):
            e = fs[k]
            o.append(f"<h3 id={k}>{k} {esc(e['title'])}</h3><p>{esc(e['note'])}</p><div class=f3>")
            for lab, f in e["pics"]:
                o.append(f"<figure><a href='{f}'><img loading=lazy src='{f}' alt='{k} {esc(lab)}'></a><figcaption>{esc(lab)}</figcaption></figure>")
            o.append("</div>")
            for lab, sw in e.get("swatches", []):
                o.append(f"<p class=t>{esc(lab)}</p><div class=sw>" + "".join(f"<span><i style='background:{c}'></i>{esc(n)}<br>{c}</span>" for n, c in sw) + "</div>")
    for g, n in have:
        o.append(f"<h2 id={g}>{n}</h2>")
        for i in sorted((i for i in d if i[0] == g), key=order):
            e = d[i]
            o.append(f"<h3 id={i}>{i} {esc(e['title'])} <span class=t>{e.get('tb') or 0:,} to {e.get('ta') or 0:,} triangles</span></h3><p>{esc(e['note'])}</p><div class=row>")
            for sh in e["shots"]:
                w, h = sh["size"]
                z = 1 if sh.get("story") else min(1, 420 / w)
                o.append("<figure><div class=pair>")
                for side in ("before", "after"):
                    if side in sh:
                        o.append(f"<a href='{sh[side]}'><img loading=lazy width={int(w * z)} height={int(h * z)} src='{sh[side]}' alt='{i} {side}'></a>")
                cap = "before, after" if "before" in sh and "after" in sh else "new" if "after" in sh else "today"
                o.append(f"</div><figcaption>{esc(sh['label'] + ': ' if sh['label'] else '')}{cap}</figcaption></figure>")
            o.append("</div>")
    o.append("</main></html>")
    open(os.path.join(PACK, "index.html"), "w", encoding="utf8").write("\n".join(o))
    print("PAGE", {n: sum(1 for i in d if i[0] == g) for g, n in have}, "frames", sorted(fr))


if __name__ == "__main__" or os.environ.get("GG_DO") in ("import", "page", "sheet"):
    do = os.environ.get("GG_DO", "")
    os.environ["GG_DO"] = ""
    if do == "import":
        got = {}
        for f in sorted(os.listdir(KIT)):
            if f.endswith(".glb") and f[:-4] not in ("d20__a",):
                got[f[:-4]] = tris(shipped(f[:-4]))
        print(got)
    elif do == "page":
        page()
    elif do == "sheet":
        look_sheet(os.environ["GG_IDS"].split(), os.path.join(WORK, os.environ.get("GG_NAME", "check") + ".jpg"), cell=int(os.environ.get("GG_CELL", "300")), cols=int(os.environ.get("GG_COLS", "3")),
                   stories=bool(os.environ.get("GG_STORIES")), max_views=int(os.environ.get("GG_VIEWS", "9")))
