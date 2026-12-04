"""Beat 3, Weather, stop 1 (plan 4b): the staging stills and the look frames, nothing keyed. weather.py is the look;
this stands the island up at the dock framing (chips.Stage) or at the hero's rest view (as night_look.py does), puts
the goblin where a still has him in a pose solved by hand (goblin_anim.Body, from a clip's controls or written here),
hangs the weather cloud and a stand-in line, and renders.

    node live.mjs run weather_look.py GG_STEPS=measure GG_STILLS="1 2 3 4 5 6 7" GG_FRAMES=dock GG_TAKES= GG_CLOSE=0
    node live.mjs run weather_look.py GG_STEPS=stills GG_STILLS="1 2" GG_FRAMES=dock GG_TAKES= GG_CLOSE=1
    node live.mjs run weather_look.py GG_STEPS=look GG_STILLS= GG_FRAMES=dock GG_TAKES="day_clear day_rain" GG_CLOSE=0

    GG_STEPS    measure   for each still: how near he comes to the fire's stones, the seat log, the lantern post,
                          the chest and the table; where his hands are against the line; where the cloud is in the
                          dock frame and in the rest frame and how near it comes to the lantern post and the big pine
                stills    the stills asked for (GG_STILLS), out/look/weather/still_<n>_<name>.png, and with GG_CLOSE=1
                          the part round him at three times the size, _close.png (GG_CLOSE=only: that alone)
                look      the look frames asked for (GG_TAKES, each <day|night>_<clear|rain|snow>) at GG_FRAMES:
                          dock (the dock framing) or hero (the rest framing), look_<frame>_<take>.png
    A small JPEG is written beside every PNG. Pass every GG_ value each time: the open session remembers the last ones.

Where he stands, where the cloud goes and how the line runs are this file's STAGE; the look's numbers and the parked
cloud are weather.py's WEATHER.
"""
import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "measure").split()
STILLS = [int(s) for s in os.environ.get("GG_STILLS", "").split()]
FRAMES = os.environ.get("GG_FRAMES", "dock").split()
TAKES = os.environ.get("GG_TAKES", "").split()
CLOSE = os.environ.get("GG_CLOSE", "0")                 # 1: the close crop as well, only: the close crop alone
for key, value in (("GG_STEPS", ""), ("GG_U", "3.89"), ("GG_VIEW", "wide"), ("GG_FROM", "0"), ("GG_TO", "0")):
    os.environ[key] = value                              # chips.py and dock.py run their own steps when read: none
import chips  # noqa: E402

importlib.reload(chips)
import weather  # noqa: E402

importlib.reload(weather)

U_STAND = 3.89                                           # chips' scroll at which the island is stood up: the Light chip done
HERO_SIZE, HERO_SAMPLES = (1760, 1400), 96               # as night_look.py renders the hero
LOOSE = 0.25                                             # the hanging cord's loose end, metres above the turf

# Where things are, island metres. He walks from where he blew the lantern out (chips: (2.08, 0.43), yaw -83) to the
# dirt right of the fire and turns to face +X: in profile, the table ahead of him, the fire behind, the post to his
# left; everything he does with the line then reads to the right of the lantern post on the dock camera's screen.
STAGE = dict(
    spot=(1.90, -0.30), yaw=82.0,                        # facing +X, a little toward the camera
    reach=0.28,                                          # how far in front of him the cord hangs: both hands on it (still 6)
    # the cloud's middle (x, y) and belly height at each still: it comes in at the frame's top right in front of the
    # big pine, is caught right of the pine, hauled down and across to hang over his end of the camp, and shooed off
    # up and to the right
    cloud=dict(enter=(6.20, 1.00, 3.35), catch=(4.90, 0.70, 3.25), haul=(4.08, 0.14, 3.05), leave=(5.90, 0.80, 3.40)),
)

# Each still: the pose, where the cloud is, how the line runs, the weather, and what it shows.
SHOTS = {
    1: dict(name="sees", pose="sees", cloud="enter", line=None, rain=0.0, snow=0.0, what="he sees the cloud"),
    2: dict(name="throw", pose="throw", cloud="catch", line="throw", rain=0.0, snow=0.0, what="the throw's release"),
    3: dict(name="haul", pose="haul", cloud="haul", line="haul", rain=0.0, snow=0.0, what="mid haul, the line taut"),
    4: dict(name="parked", pose="parked", cloud="park", line="hang", rain=0.0, snow=0.0, what="parked, the cord hanging beside him"),
    5: dict(name="rain", pose="rain", cloud="park", line="hang", rain=1.0, snow=0.0, what="the brim down in the rain"),
    6: dict(name="snow", pose="snow", cloud="park", line="held", rain=0.0, snow=1.0, what="both hands on the cord in the snow"),
    7: dict(name="shoo", pose="shoo", cloud="leave", line=None, rain=0.0, snow=0.5, what="the shoo, the cloud leaving"),
}
# The look frames: which still's staging stands in each (none: he stands idle and there is no weather cloud).
LOOKS = dict(clear=None, rain=5, snow=6)


def out_dir():
    import kit
    return os.path.join(kit.OUT, "look", "weather")


# ---------------------------------------------------------------- him
def ga():
    import goblin_anim
    return goblin_anim


def rig():
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def ground(x, y):
    import world_assets as wa
    return wa.ground(x, y)


def place():
    """He stands at the spot, turned to face +X."""
    at = bpy.data.objects["goblin_at"]
    x, y = STAGE["spot"]
    at.location, at.rotation_euler = (x, y, ground(x, y)), (0, 0, math.radians(STAGE["yaw"]))
    bpy.context.view_layer.update()


def local(p):
    """A point of the island in his rig's own space (its units, -Y ahead, +X his left, up from his feet)."""
    return rig().matrix_world.inverted() @ Vector(p)


def world(p):
    return rig().matrix_world @ Vector(p)


def attach():
    """Where the cord hangs from the parked cloud's belly: STAGE['reach'] in front of his chest."""
    x, y = STAGE["spot"]
    yaw = math.radians(STAGE["yaw"])
    return Vector((x + math.sin(yaw) * STAGE["reach"], y - math.cos(yaw) * STAGE["reach"], weather.WEATHER["cloud"]["park"][2]))


def cloud_at(which):
    return Vector(weather.WEATHER["cloud"]["park"] if which == "park" else STAGE["cloud"][which])


def puff_at(centre):
    """The loop puff's foot on the belly, for a cloud whose middle and belly are `centre`."""
    cl = weather.WEATHER["cloud"]
    return Vector((centre[0] + cl["puff"][0] * cl["scale"], centre[1] + cl["puff"][1] * cl["scale"], centre[2]))


def look_at(c, target, share=(0.15, 0.25, 0.6), most=40.0, turn=-15.0):
    """Spine, chest and head pitched up to look at an island point, shared between them. They are not turned toward
    it: the cloud is off in depth, and turning that way would show the camera the back of his hood. They turn `turn`
    degrees toward the camera instead (his right), so his face reads."""
    d = local(target) - Vector((0, -0.1, 1.5))
    up = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    for part, k in zip(("spine", "chest", "head"), share):
        p, r, y = c[part]
        c[part] = (p - min(most, up) * k * 1.2, r, y + turn * k)
    return c


def sees(_):
    c = ga().ready()
    c["hip"] = Vector((0, 0.04, -0.02))
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"].update(grip=Vector((side * 0.34, -0.14, 0.62)))
    c["arm_r"].update(grip=Vector((-0.30, -0.30, 0.95)), stick=Vector((0, -1, 0.6)))     # a hand coming up off the belt
    return look_at(c, cloud_at("enter"))


def throw(shot):
    g = ga()
    c = g.stand()
    target = local(puff_at(cloud_at(shot["cloud"])) + Vector((0, 0, 0.5)))
    c["hip"], c["hip_rot"] = Vector((0, -0.05, -0.03)), (8, 0, 0)
    c["spine"], c["chest"] = (0, 0, 0), (-6, 0, 4)      # hardly turned: his right side stays to the camera
    c["arm_r"] = {"off": target, "pole": Vector((-0.7, 0.3, -0.5)), "space": "world", "twist": -40, "hand": (-20, 0, 0)}
    c["arm_l"] = {"off": Vector((0.45, 0.35, 0.55)), "pole": Vector((0.7, 0.4, -0.4)), "space": "world", "twist": 0.0, "hand": (0, 0, 0)}
    c["foot_l"] = {"off": Vector((0.04, -0.16, 0.0)), "yaw": 8.0}
    c["foot_r"] = {"off": Vector((-0.06, 0.16, 0.09)), "pitch": 22.0, "toe": 22.0, "yaw": 14.0}
    return look_at(c, puff_at(cloud_at(shot["cloud"])), share=(0.1, 0.2, 0.7))


def haul(shot, t=0.30):
    """haul_rope's controls, the line of his hands aimed up at the cloud rather than down over the island's edge."""
    g = ga()
    c = g.haul_rope(t)
    along = (local(puff_at(cloud_at(shot["cloud"]))) - g.ROPE_FROM).normalized()
    big = 1.0 if t % 2.0 < 1.0 else 1.3
    f = t % 1.0
    lean = 0.035 * (0.5 + 0.5 * math.sin(math.tau * 2 * f - 1.3)) * big
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        p = (f + lead) % 1.0
        if p < 0.6:
            k, up = g.lerp(0.37, 0.05, g.smooth(p / 0.6)), 0.0
        else:
            u = (p - 0.6) / 0.4
            k, up = g.lerp(0.05, 0.37, g.smooth(u)), 0.08 * math.sin(math.pi * u)
        c[f"arm_{s}"]["off"] = g.ROPE_FROM + along * k + Vector((side * 0.025, lean, up))
    c["head"] = (c["head"][0] - 25, 0, c["head"][2] - 12)     # up at the cloud, not down at the edge, the face to the camera
    return c


def parked(_):
    return ga().dust_hands(0.55)


def rain(_):
    c = ga().blind()
    c["hip"], c["spine"], c["chest"], c["head"] = Vector((0, 0.03, -0.05)), (6, 0, 0), (12, 0, 0), (8, 0, 0)
    c["arm_r"].update(grip=Vector((-0.08, -0.66, 1.66)), stick=Vector((-1, 0, 0.2)), pole=Vector((-0.8, 0.2, -0.6)))    # holding the brim down
    c["arm_l"].update(grip=Vector((0.06, -0.40, 1.02)), stick=Vector((-1, 0, 0)), pole=Vector((0.9, 0.3, -0.5)))       # hugging himself
    return c


def snow(_):
    c = ga().ready()
    c["hip"], c["hip_rot"] = Vector((0, 0.06, -0.03)), (-4, 0, 0)
    a = attach()
    g = ground(*STAGE["spot"])
    for s, side, h in (("r", -1, 0.95), ("l", 1, 0.76)):         # as high as he reaches, a hand's width apart
        c[f"arm_{s}"].update(grip=local((a.x, a.y, g + h)), stick=Vector((0, 0, 1)), pole=Vector((side * 0.8, 0.4, -0.5)))
    return look_at(c, a + Vector((0, 0, 0.3)))


def shoo(shot):
    g = ga()
    c = g.stand()
    sky = cloud_at(shot["cloud"])
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": local(sky + Vector((0, side * 0.9, 0.6))), "pole": Vector((side * 0.8, 0.5, -0.3)), "space": "world", "twist": -30,
                         "hand": (-30, 0, 0)}
        c[f"foot_{s}"] = {"off": Vector((side * 0.03, 0.02 * side, 0.22)), "pitch": 24.0, "toe": 24.0, "yaw": 10.0}
    c["hip"], c["hip_rot"] = Vector((0, 0.02, 0.20)), (-6, 0, 0)        # in the air, the top of the hop
    c["squash"] = (0.96, 1.05)
    return look_at(c, sky)


def idle(_):
    return ga().idle_alive(0.3)


POSES = dict(sees=sees, throw=throw, haul=haul, parked=parked, rain=rain, snow=snow, shoo=shoo, idle=idle)


def pose(c):
    """Solve the controls to the rig and set it there: every bone the solve names, the rest at rest."""
    g = ga()
    r = rig()
    body = g.Body(r)
    p = body.solve(c)
    for pb in r.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = Matrix.Identity(4)
    for bone in p:
        if bone == "root":
            continue
        loc, q, _ = body.basis(p, bone).decompose()
        pb = r.pose.bones[bone]
        pb.rotation_quaternion = q
        if bone == "hips":
            pb.location = loc
    wide, tall = c.get("squash", (1.0, 1.0))
    r.pose.bones["root"].scale = (wide, tall, wide)
    bpy.context.view_layer.update()
    return body


def hands(body):
    """The hollow of each hand, island metres."""
    r = rig()
    out = {}
    for s in "lr":
        off = body.grip[s][0]
        rest = body.rest[f"wrist.{s}"]
        out[s] = r.matrix_world @ (r.pose.bones[f"wrist.{s}"].matrix @ (rest.inverted() @ (rest.translation + off)))
    return out


# ---------------------------------------------------------------- the cloud and the line
def cloud(centre):
    """The weather cloud: cloud__a at WEATHER's scale, its middle and belly at `centre`; None hides it."""
    cl = weather.WEATHER["cloud"]
    o = bpy.data.objects.get("weather_cloud")
    if o is None:
        o = bpy.data.objects.new("weather_cloud", None)
        o.instance_type = "COLLECTION"
        o.instance_collection = bpy.data.collections[f"cloud__{cl['variant']}"]
        bpy.context.scene.collection.objects.link(o)
    o.hide_render = o.hide_viewport = centre is None
    if centre is not None:
        o.location, o.scale = centre, (cl["scale"],) * 3
    return o


def sag(a, b, drop, n=16):
    """n points from a to b, dropping `drop` metres at the middle."""
    return [a.lerp(b, i / (n - 1)) - Vector((0, 0, drop * 4 * (i / (n - 1)) * (1 - i / (n - 1)))) for i in range(n)]


def line_points(shot, body):
    kind = shot["line"]
    if kind is None:
        return []
    h = hands(body)
    g = ground(*STAGE["spot"])
    if kind == "throw":                                  # in flight from his hand, the loop falling over the puff
        p = puff_at(cloud_at(shot["cloud"]))
        over = p + Vector((0.15, 0.05, 0.55))
        return sag(h["r"], over, -0.25, 20) + [p + Vector((0.45, 0, 0.25)), p + Vector((0.3, 0, 0.0))]
    if kind == "haul":                                   # taut from the puff through both hands, the slack behind him
        p = puff_at(cloud_at(shot["cloud"]))
        front, back = sorted((h["l"], h["r"]), key=lambda v: -(v - p).length)[::-1]
        tail = [world(Vector((0.04, 0.30, 0.55))), world(Vector((0.08, 0.60, 0.12)))]
        tail += [Vector((t.x, t.y, max(t.z, g + 0.03))) for t in (world(Vector((0.05, 0.85, 0.0))), world(Vector((-0.2, 1.0, 0.0))), world(Vector((-0.35, 0.8, 0.0))))]
        return [p, front, back] + tail
    a = attach()
    foot = Vector((a.x, a.y, g + LOOSE))
    if kind == "hang":                                   # straight down from the belly beside him
        return [a, foot]
    if kind == "held":                                   # down through his hands, the rest hanging below them
        top, low = sorted((h["l"], h["r"]), key=lambda v: -v.z)
        return [a, top, low, Vector((low.x, low.y, g + LOOSE))]
    return []


def line(points):
    """The stand-in line: a plain tube through the points; none hides it."""
    import world_assets as wa
    o = bpy.data.objects.get("weather_line")
    if o is not None:
        bpy.data.objects.remove(o, do_unlink=True)
    if len(points) < 2:
        return None
    cu = bpy.data.curves.new("weather_line", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", wa.ROPE_R * 0.8, 1
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (q.x, q.y, q.z, 1)
    m = bpy.data.materials.get("weather_line") or bpy.data.materials.new("weather_line")
    m.use_nodes, m["wx_own"] = True, True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.40, 0.19, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    cu.materials.append(m)
    o = bpy.data.objects.new("weather_line", cu)
    bpy.context.scene.collection.objects.link(o)
    return o


def length(points):
    return sum((b - a).length for a, b in zip(points, points[1:]))


def stage(shot):
    """He, the cloud and the line as the still has them."""
    place()
    body = pose(POSES[shot["pose"]](shot))
    cloud(None if shot["cloud"] is None else cloud_at(shot["cloud"]))
    pts = line_points(shot, body)
    line(pts)
    bpy.context.view_layer.update()
    return body, pts


# ---------------------------------------------------------------- measuring
def solids(match):
    """A BVH of the scene's instanced pieces whose slot and object names match, island space."""
    from mathutils.bvhtree import BVHTree
    verts, polys = [], []
    for o in bpy.data.objects:
        if o.instance_type != "COLLECTION" or not o.instance_collection or o.name == "weather_cloud":
            continue
        for c in o.instance_collection.all_objects:
            if c.type != "MESH" or not match(o.name, c.name):
                continue
            mw = o.matrix_world @ c.matrix_world
            base = len(verts)
            verts += [mw @ v.co for v in c.data.vertices]
            polys += [[base + i for i in p.vertices] for p in c.data.polygons]
    return BVHTree.FromPolygons(verts, polys) if polys else None


def skin():
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is not None and o.parent.type == "ARMATURE" and not o.hide_render:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            pts += [o.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
    return pts


def cloud_points():
    o = bpy.data.objects["weather_cloud"]
    pts = []
    for c in o.instance_collection.all_objects:
        if c.type == "MESH":
            mw = o.matrix_world @ c.matrix_world
            pts += [mw @ v.co for v in c.data.vertices]
    return pts


def screen(cam, pts, size):
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    r = scene.render
    was = (r.resolution_x, r.resolution_y)
    r.resolution_x, r.resolution_y = size
    xy = [world_to_camera_view(scene, cam, p) for p in pts]
    r.resolution_x, r.resolution_y = was
    return [round(min(v.x for v in xy), 3), round(max(v.x for v in xy), 3), round(min(v.y for v in xy), 3), round(max(v.y for v in xy), 3)]


def rest_camera():
    """A camera at the homepage's rest framing (dock.REST), as dock.camera_rig has it at its start."""
    import dock
    REST = dock.REST
    cam = bpy.data.objects.get("weather_rest_cam") or bpy.data.objects.new("weather_rest_cam", bpy.data.cameras.new("weather_rest_cam"))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 24.0
    cam.data.lens = 12.0 / math.tan(dock.FOV / 2 * dock.DEG)
    e, az = REST["el"], REST["az"]
    off = Matrix.Rotation(-az, 4, "Z") @ Vector((0, -REST["d"] * math.cos(e), REST["d"] * math.sin(e)))
    cam.location = REST["look"] + off
    cam.rotation_euler = (REST["look"] - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return cam


def measure():
    st = chips.Stage()
    st.set(U_STAND)
    scene = bpy.context.scene
    import night
    night.apply(scene, 0.0)
    cam = scene.camera
    things = {
        "fire stones": solids(lambda o, c: o.startswith("campfire") and "rock" in c.lower()),
        "seat log": solids(lambda o, c: o.startswith("seat_log")),
        "lantern post": solids(lambda o, c: o.startswith("lantern_post")),
        "chest": solids(lambda o, c: o.startswith("chest")),
        "table": solids(lambda o, c: o.startswith("table")),
    }
    pine = solids(lambda o, c: o == "pine__lp")
    post = things["lantern post"]
    rest = rest_camera()
    report = {}
    for n in STILLS:
        shot = SHOTS[n]
        body, pts = stage(shot)
        sk = skin()[::3]
        near = {}
        for name, tree in things.items():
            near[name] = round(min((tree.find_nearest(p, 3.0)[3] or 9.0) for p in sk), 3) if tree else None
        hd = hands(body)
        row = dict(near=near, hands={s: [round(v, 3) for v in hd[s]] for s in "lr"}, feet=round(min(p.z for p in sk) - ground(*STAGE["spot"]), 3))
        if shot["cloud"]:
            cp = cloud_points()
            row["cloud dock"] = screen(cam, cp, chips.SIZE)
            row["cloud rest 1600x760"] = screen(rest, cp, chips.SIZE)
            row["cloud rest 1760x1400"] = screen(rest, cp, HERO_SIZE)
            row["cloud to post"] = round(min(post.find_nearest(p, 9.0)[3] or 9.0 for p in cp), 3)
            row["cloud to pine"] = round(min(pine.find_nearest(p, 9.0)[3] or 9.0 for p in cp), 3) if pine else None
        if pts:
            dense = [a.lerp(b, k / 8) for a, b in zip(pts, pts[1:]) for k in range(8)]
            row["line length"] = round(length(pts), 3)
            row["line to pine"] = round(min(pine.find_nearest(p, 9.0)[3] or 9.0 for p in dense), 3) if pine else None
            row["line to post"] = round(min(post.find_nearest(p, 9.0)[3] or 9.0 for p in dense), 3)
            row["line dock"] = screen(cam, dense, chips.SIZE)
            row["line ends"] = [[round(v, 3) for v in pts[0]], [round(v, 3) for v in pts[-1]]]
        if shot["line"] == "held":
            a = attach()
            row["hands off the cord"] = {s: round(math.hypot(hd[s].x - a.x, hd[s].y - a.y), 3) for s in "lr"}
        report[n] = row
        print("MEASURE", n, shot["name"], json.dumps(row))
    lantern = chips.lamp_of_lantern()
    print("MEASURE lantern pane", [round(v, 3) for v in lantern], "dock", screen(cam, [lantern, lantern + Vector((0, 0, 0.75))], chips.SIZE))
    print("MEASURE attach", [round(v, 3) for v in attach()], "park", weather.WEATHER["cloud"]["park"], "spot", STAGE["spot"], "ground", round(ground(*STAGE["spot"]), 3))
    print("MEASURE rest cam", [round(v, 3) for v in rest.location])
    bpy.data.objects.remove(rest, do_unlink=True)


# ---------------------------------------------------------------- rendering
def still(n, st):
    shot = SHOTS[n]
    import night
    night.apply(st.scene, 0.0)
    body, pts = stage(shot)
    weather.apply(st.scene, shot["rain"], shot["snow"])
    name = f"still_{n}_{shot['name']}"
    if CLOSE != "only":
        chips.render(0, folder=out_dir(), name=name + ".png")
    if CLOSE in ("1", "only"):
        chips.crop_on(bpy.data.objects["goblin_at"].matrix_world.translation + Vector((0, 0, 0.75)))
        chips.render(0, folder=out_dir(), name=name + "_close.png")
        chips.crop_off()
    print("STILL", n, shot["name"], "line", round(length(pts), 3) if pts else None)


def hero_stage():
    import dock
    import night
    importlib.reload(dock)
    dock.empty_scene()
    kit, wa, assemble = dock.fresh()
    importlib.reload(night)
    scene = bpy.context.scene
    with open(os.path.join(assemble.KIT, "manifest.json")) as f:
        manifest = json.load(f)
    with open(os.path.join(assemble.KIT, "layout.json")) as f:
        layout = json.load(f)
    kit.setup_cycles(scene, samples=HERO_SAMPLES, width=HERO_SIZE[0], height=HERO_SIZE[1])
    os.environ["GG_STAGE"], os.environ["GG_VIEW"], os.environ["GG_NIGHT"] = "night", "hero", "0"
    assemble.assemble(scene, manifest, layout, skip=("d20",))
    assemble.dress(scene, layout)
    os.environ["GG_STAGE"] = "sky"                       # as every other script leaves it
    rg = rig()
    if rg.animation_data:
        rg.animation_data.action = None
    return scene


def looks(frame):
    import night
    if frame == "dock":
        st = chips.Stage()
        st.set(U_STAND)
        scene = st.scene
    else:
        scene = hero_stage()
    importlib.reload(night)
    for take in TAKES:                                   # bounded: the takes asked for
        when, sky = take.split("_")
        night.apply(scene, 1.0 if when == "night" else 0.0)
        n = LOOKS[sky]
        shot = dict(SHOTS[n]) if n else dict(name="clear", pose="idle", cloud=None, line=None, rain=0.0, snow=0.0)
        stage(shot)
        weather.apply(scene, shot["rain"], shot["snow"])
        chips.render(0, folder=out_dir(), name=f"look_{frame}_{take}.png")


def run():
    if "measure" in STEPS:
        measure()
    if "stills" in STEPS and STILLS:
        st = chips.Stage()
        st.set(U_STAND)
        for n in STILLS:                                 # bounded: the stills asked for
            still(n, st)
    if "look" in STEPS:
        for frame in FRAMES:
            looks(frame)
    space = bpy.context.area.spaces.active
    space.shading.type = "SOLID"
    space.region_3d.view_perspective = "CAMERA"


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
