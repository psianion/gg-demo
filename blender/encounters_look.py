"""Beat 4, Encounters, stop 1 (plan 4c): the staging stills, nothing keyed. The island stands at the dock framing
(chips.Stage, the Light chip done, day, the weather clear, as at u 6), the goblin is posed by hand (goblin_anim.Body),
the kit's sack is moved as one rigid piece, and copies of the skeleton (skeleton_lp.py, out/lib/skeleton_lp.blend)
stand, curl or tumble where a still has them.

    node live.mjs run encounters_look.py GG_STEPS=measure GG_STILLS="1 2 3 4 5" GG_CLOSE=0
    node live.mjs run encounters_look.py GG_STEPS=stills GG_STILLS="1 2" GG_CLOSE=1
    node live.mjs run encounters_look.py GG_STEPS=stills GG_STILLS=6 GG_CLOSE=only      the night frame: still 4, close, sockets lit

    GG_STEPS    measure   for each still: where everyone is on the dock camera's screen, how much of each the camera
                          sees (rays from the camera; what stands in front counts against it), how near he and the
                          skeletons come to the fire's stones, the log, the post, the chest, the table, the sack and each
                          other; and once, how much of the sack at its layout spot the camera sees
                stills    out/look/encounters/still_<n>_<name>.png, and with GG_CLOSE=1 the part round the action at three
                          times the size, _close.png (GG_CLOSE=only: that alone)
    A small JPEG is written beside every PNG. Pass every GG_ value each time: the open session remembers the last ones.

Where everything stands is STAGE, island metres and degrees; yaw 0 faces the camera (-Y), 90 faces +X.
"""
import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "measure").split()
STILLS = [int(s) for s in os.environ.get("GG_STILLS", "").split()]
CLOSE = os.environ.get("GG_CLOSE", "0")
for key, value in (("GG_STEPS", ""), ("GG_U", "3.89"), ("GG_VIEW", "wide"), ("GG_FROM", "0"), ("GG_TO", "0")):
    os.environ[key] = value                              # chips.py and dock.py run their own steps when read: none
import chips  # noqa: E402

importlib.reload(chips)
import skeleton_lp  # noqa: E402

importlib.reload(skeleton_lp)

U_STAND = 3.89                                           # as weather_look: the Light chip done, day; at u 6 the weather is clear again

# He comes from (1.80, -0.29) at u 6, takes the sack's neck on its -X side, drags it backward along -X onto the dirt
# right of the fire (in profile, his right side to the camera), swings it round and holds its bottom up so the mouth
# hangs toward +X; the bundles fall out in front of him, rise, and are waved into a row further along +X, in front of
# the table. He hops back toward the fire; for the nudge he steps up to the nearest and prods it with his right foot.
# His yaw is 62 to 70 throughout, not 80 to 90: right of the camera's axis the line of sight already turns him away by
# 10 to 20 degrees, and at 84 the stills showed the back of his hood. The sack's length runs along +X whichever way he faces.
STAGE = dict(
    grab=(3.00, -0.86), grab_yaw=68.0,                   # at the sack: its neck up in both hands, about to pull. Its own spot is
                                                         # behind the flowers and grass, unseen from the dock; this lifts it into view
    drag=(2.35, -0.95), drag_yaw=68.0,                   # mid drag, walking backward along -X, turned a little to the camera
    held=(0.0, -0.42, 0.95),                             # the neck in his hands while he drags: his own space (rig units)
    tip=(1.60, -1.05), tip_yaw=66.0,                     # the tip: the sack's bottom held up, the mouth toward +X
    held_ahead=0.30, held_up=0.90,                       # the sack's bottom in his hands at the tip
    bundle=0.55,                                         # a bundle's size against a risen skeleton (the plan's size track)
    hop=(1.40, -1.25), hop_yaw=62.0,                     # hopped back, in the air: back and toward the camera, clear of the stones
    nudge_gap=0.40, nudge_yaw=66.0,                      # how far short of the nearest skeleton he stands for the nudge
    row=[(2.20, -1.30, -45.0), (2.90, -1.22, -38.0), (3.60, -1.40, -32.0)],      # each skeleton's spot and yaw
    empty=(2.00, -0.60),                                 # where the empty sack lies, flat, the mouth toward +X
)
ALONG = Vector((1, 0, 0))                                # the way the sack's length runs from his hands
SHOTS = {
    1: dict(name="at_sack", what="he is at the sack"),
    2: dict(name="drag", what="mid drag, backward, in profile"),
    3: dict(name="tip", what="the tip, a bundle of bones in the air"),
    4: dict(name="risen", what="three risen in their row, he has hopped back"),
    5: dict(name="nudge", what="the nudge, his foot at the nearest"),
    6: dict(name="night", what="still 4 at night, the sockets lit", base=4, night=1.0),
}


def out_dir():
    import kit
    return os.path.join(kit.OUT, "look", "encounters")


def ga():
    import goblin_anim
    return goblin_anim


def ground(x, y):
    import world_assets as wa
    return wa.ground(x, y)


def forward(yaw):
    a = math.radians(yaw)
    return Vector((math.sin(a), -math.cos(a), 0))


# ---------------------------------------------------------------- who is where
class Cast:
    def __init__(self):
        self.at = bpy.data.objects["goblin_at"]
        self.rig = next(o for o in self.at.children_recursive if o.type == "ARMATURE")
        self.sack = next(o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection
                         and o.instance_collection.name.startswith("sack"))
        self.sack_home = self.sack.matrix_world.copy()
        pts = [c.matrix_world @ v.co for c in self.sack.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]
        self.sack_lo = Vector([min(p[i] for p in pts) for i in range(3)])
        self.sack_hi = Vector([max(p[i] for p in pts) for i in range(3)])
        mid = (self.sack_lo + self.sack_hi) / 2         # it lies on its side, its length along its own Y, tied at the +Y end
        self.bottom, self.neck = Vector((mid.x, self.sack_lo.y + 0.05, mid.z)), Vector((mid.x, self.sack_hi.y - 0.05, mid.z))
        self.half = (self.sack_hi.z - self.sack_lo.z) / 2
        self.skel = []
        for i in range(3):                               # bounded: three copies
            name = f"skel_{i + 1}"
            self.skel.append(skeleton_lp.load(name) if name not in bpy.data.objects else
                             (bpy.data.objects[name], next(o for o in bpy.data.objects[name].children_recursive if o.type == "ARMATURE")))
        self.skel_scale = self.skel[0][0].scale.x         # as built: 1.25 m (Cast is made once a run, on a fresh island)

    # him
    def place(self, xy, yaw):
        self.at.location, self.at.rotation_euler = (xy[0], xy[1], ground(*xy)), (0, 0, math.radians(yaw))
        bpy.context.view_layer.update()

    def local(self, p):
        return self.rig.matrix_world.inverted() @ Vector(p)

    # the sack: its bottom centre and the way from bottom to neck, island space; None puts it home
    def sack_to(self, bottom=None, axis=None, roll=0.0):
        if bottom is None:
            self.sack.matrix_world = self.sack_home
        else:
            q = Vector((0, 1, 0)).rotation_difference(Vector(axis).normalized()) @ Quaternion((0, 1, 0), math.radians(roll))
            s = self.sack_home.to_scale()
            r = q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
            self.sack.matrix_world = Matrix.Translation(Vector(bottom) - r.to_3x3() @ self.bottom) @ r
        bpy.context.view_layer.update()

    def sack_point(self, local_point):
        return self.sack.matrix_world @ local_point

    @property
    def sack_len(self):
        return (self.neck - self.bottom).length * self.sack_home.to_scale().y

    # the skeletons
    def show(self, n):
        for i, (top, rig) in enumerate(self.skel):
            for o in [top] + list(top.children_recursive):
                o.hide_render = o.hide_viewport = i >= n

    def stand_skel(self, i, x, y, yaw, c):
        top, rig = self.skel[i]
        top.location, top.rotation_euler, top.scale = (x, y, ground(x, y)), (0, 0, math.radians(yaw)), (self.skel_scale,) * 3
        skeleton_lp.pose(rig, c)

    def curl_skel(self, i, centre, tumble, size, land=False):
        """A bundle: the skeleton curled up, tumbled and at `size` of its height, its middle at `centre` (with `land`, its
        lowest bone on the turf there instead)."""
        top, rig = self.skel[i]
        skeleton_lp.pose(rig, bundle())
        top.rotation_euler = tuple(math.radians(a) for a in tumble)
        top.scale = (self.skel_scale * size,) * 3
        top.location = (0, 0, 0)
        bpy.context.view_layer.update()
        pts = skin_of(rig)
        mid = (Vector([min(p[k] for p in pts) for k in range(3)]) + Vector([max(p[k] for p in pts) for k in range(3)])) / 2
        top.location = Vector(centre) - mid
        if land:
            top.location.z += ground(centre[0], centre[1]) + 0.01 - (min(p.z for p in pts) - mid.z + centre[2])
        bpy.context.view_layer.update()


def bundle():
    """The skeleton curled into a heap of bones: knees to the chest, arms round them, the skull tucked."""
    c = ga().stand()
    c["hip"], c["hip_rot"] = Vector((0, 0.02, -0.08)), (38, 0, 0)
    c["spine"], c["chest"], c["head"] = (30, 0, 6), (32, 0, -4), (30, 8, 0)
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"] = {"off": Vector((side * 0.03, -0.16, 0.24)), "pitch": 30.0, "yaw": 0.0, "pole": (side * 0.25, -1, 0.3)}
        c[f"arm_{s}"] = {"off": Vector((side * 0.02, -0.30, -0.22)), "pole": Vector((side * 0.8, 0.2, -0.3)), "hand": (20, 0, 0)}
    return c


def risen(k):
    """Each risen skeleton a little apart from the others: k = 0, 1, 2."""
    c = skeleton_lp.stood()
    tilt = ((-4, 7, 5), (2, -6, -3), (-2, 9, -6))[k]
    c["head"] = tilt
    c["chest"] = (6, (-2, 3, -1)[k], (3, -2, 4)[k])
    return c


def prodded():
    c = skeleton_lp.stood()
    c["hip"], c["hip_rot"] = Vector((0, 0.04, -0.03)), (-4, 6, 0)
    c["chest"], c["head"] = (-6, 6, 0), (-12, -14, 18)               # rocked back, the skull turned down at the foot
    return c


# ---------------------------------------------------------------- his poses
def drag(cast, neck):
    g = ga()
    c = g.haul_rope(0.30)
    n = cast.local(neck)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": n + Vector((side * 0.07, 0.0, 0)), "pole": Vector((side * 0.7, 0.3, -1.0)), "space": "world", "twist": -50, "hand": (0, 0, 0)}
    c["head"] = (6, 0, -12)                              # up off his hands, turned a little to the camera
    return c


def tip(cast, bottom):
    g = ga()
    c = g.stand()
    c["hip"], c["hip_rot"] = Vector((0, 0.06, -0.05)), (-6, 0, 0)
    c["spine"], c["chest"], c["head"] = (-4, 0, 0), (-10, 0, -4), (-14, 0, -10)
    b = cast.local(bottom)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": b + Vector((side * 0.09, 0.03, 0)), "pole": Vector((side * 0.8, 0.4, -0.5)), "space": "world", "twist": -30, "hand": (-20, 0, 0)}
    c["foot_l"] = {"off": Vector((0.06, -0.10, 0.0)), "yaw": 12.0}
    c["foot_r"] = {"off": Vector((-0.06, 0.12, 0.0)), "yaw": 16.0}
    return c


def hop(_cast):
    g = ga()
    c = g.stand()
    c["hip"], c["hip_rot"] = Vector((0, 0.10, 0.22)), (-10, 0, 0)
    c["chest"], c["head"] = (-8, 0, 0), (-12, 0, -10)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.22, -0.10, 0.18)), "pole": Vector((side * 0.8, 0.5, -0.3)), "hand": (-30, 0, 0)}
        c[f"foot_{s}"] = {"off": Vector((side * 0.03, 0.06, 0.24)), "pitch": 24.0, "toe": 24.0, "yaw": 10.0}
    c["squash"] = (0.96, 1.05)
    return c


def nudge(_cast):
    g = ga()
    c = g.stand()
    c["hip"], c["hip_rot"] = Vector((0, 0.10, -0.03)), (-6, 0, 0)
    c["chest"], c["head"] = (-4, 0, 0), (8, 0, -12)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.28, -0.04, -0.32)), "pole": Vector((side * 0.8, 0.6, 0.0)), "hand": (0, 0, 0)}
    c["foot_r"] = {"off": Vector((-0.03, -0.46, 0.14)), "pitch": -18.0, "yaw": 6.0, "pole": (-0.18, -1, 0.3)}
    c["foot_l"] = {"off": Vector((0.03, 0.06, 0.0)), "yaw": 10.0}
    return c


# ---------------------------------------------------------------- the stills
def stage(cast, n):
    """Everyone as still n has them. Returns notes on what was set."""
    S = STAGE
    note = {}
    cast.show(0)
    if n in (1, 2):
        spot, yaw = (S["grab"], S["grab_yaw"]) if n == 1 else (S["drag"], S["drag_yaw"])
        cast.place(spot, yaw)
        g = ground(*spot)
        neck = cast.rig.matrix_world @ Vector(S["held"])
        run = math.sqrt(max(cast.sack_len ** 2 - (neck.z - g - cast.half) ** 2, 0.01))
        bottom = neck + ALONG * run
        bottom.z = ground(bottom.x, bottom.y) + cast.half      # its far end on its belly on the turf
        cast.sack_to(bottom, neck - bottom)
        skeleton_lp.pose(cast.rig, drag(cast, neck))
        note.update(neck=neck, bottom=bottom)
    elif n == 3:
        cast.place(S["tip"], S["tip_yaw"])
        f = forward(S["tip_yaw"])
        g = ground(*S["tip"])
        bottom = Vector((S["tip"][0], S["tip"][1], g)) + f * S["held_ahead"] + Vector((0, 0, S["held_up"]))
        axis = (ALONG * 0.6 + Vector((0, 0, -1))).normalized()
        cast.sack_to(bottom, axis)
        mouth = bottom + axis * cast.sack_len
        skeleton_lp.pose(cast.rig, tip(cast, bottom))
        cast.show(2)
        cast.curl_skel(0, mouth + ALONG * 0.12 + Vector((0, 0, -0.14)), (60, 25, S["tip_yaw"] + 40), S["bundle"])     # tumbling out of the mouth
        landed = mouth + ALONG * 0.55 + Vector((0, -0.05, 0))
        cast.curl_skel(1, (landed.x, landed.y, 0.0), (95, 0, -30), S["bundle"], land=True)                      # the first, landed
        note.update(bottom=bottom, mouth=mouth)
    elif n in (4, 5):
        x, y = S["empty"]
        cast.sack_to(Vector((x, y, ground(x, y) + cast.half)), (1, 0.15, 0.0))
        cast.show(3)
        for k, (sx, sy, yaw) in enumerate(S["row"]):
            cast.stand_skel(k, sx, sy, yaw, prodded() if (n == 5 and k == 0) else risen(k))
        if n == 4:
            cast.place(S["hop"], S["hop_yaw"])
            skeleton_lp.pose(cast.rig, hop(cast))
        else:
            sx, sy, _ = S["row"][0]
            f = forward(S["nudge_yaw"])                  # the nearest one straight ahead of him
            spot = (sx - f.x * S["nudge_gap"], sy - f.y * S["nudge_gap"])
            cast.place(spot, S["nudge_yaw"])
            skeleton_lp.pose(cast.rig, nudge(cast))
            note["spot"] = spot
    bpy.context.view_layer.update()
    return note


# ---------------------------------------------------------------- measuring
def skin_of(rig):
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in rig.children_recursive:
        if o.type == "MESH" and not o.hide_render:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            pts += [o.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
    return pts


def solid(objs):
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o, mw in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


def pieces(prefix):
    """The meshes of the instanced kit pieces whose object name starts so, with their matrices."""
    out = []
    for o in bpy.data.objects:
        if o.instance_type == "COLLECTION" and o.instance_collection and o.name.startswith(prefix):
            out += [(c, o.matrix_world @ c.matrix_world) for c in o.instance_collection.all_objects if c.type == "MESH"]
    return out


def screen(cam, pts):
    from bpy_extras.object_utils import world_to_camera_view
    xy = [world_to_camera_view(bpy.context.scene, cam, p) for p in pts]
    return [round(min(v.x for v in xy), 3), round(max(v.x for v in xy), 3), round(min(v.y for v in xy), 3), round(max(v.y for v in xy), 3)]


def seen(cam, pts, own, step=4):
    """The share of the points the camera sees: a ray from it to each point first meets one of `own`'s meshes."""
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    o = cam.matrix_world.translation
    pts = pts[::step][:400]
    hit = 0
    for p in pts:                                        # bounded: at most 400 rays
        d = p - o
        ok, loc, _, _, obj, _ = scene.ray_cast(deps, o, d.normalized(), distance=d.length + 0.02)
        if not ok or obj.original.name in own or (loc - o).length >= d.length - 0.01:
            hit += 1
    return round(hit / max(len(pts), 1), 2)


def nearest(tree, pts):
    return round(min((tree.find_nearest(p, 3.0)[3] or 9.0) for p in pts), 3) if tree else None


def measure():
    st = chips.Stage()
    st.set(U_STAND)
    import night
    night.apply(st.scene, 0.0)
    skeleton_lp.sockets(0.0)
    cam = st.scene.camera
    cast = Cast()
    fire = pieces("campfire")
    fire_names = {m.name for m, _ in fire}
    things = {
        "fire stones": solid([(m, mw) for m, mw in fire if "rock" in m.name.lower()]),
        "seat log": solid(pieces("seat_log")), "lantern post": solid(pieces("lantern_post")),
        "chest": solid(pieces("chest")), "table": solid(pieces("table")),
    }
    fire_pts = [mw @ v.co for m, mw in fire for v in m.data.vertices]
    stones = [mw @ v.co for m, mw in fire if "rock" in m.name.lower() for v in m.data.vertices]
    print("MEASURE fire stones reach", round(max(math.hypot(p.x - 0.3, p.y + 0.5) for p in stones), 3) if stones else None,
          "fire dock", screen(cam, fire_pts))
    for prefix in ("table", "chest", "seat_log", "lantern_post"):
        pts = [mw @ v.co for m, mw in pieces(prefix) for v in m.data.vertices]
        if pts:
            print("MEASURE", prefix, "x", round(min(p.x for p in pts), 2), round(max(p.x for p in pts), 2), "y", round(min(p.y for p in pts), 2), round(max(p.y for p in pts), 2))
    cast.show(0)
    cast.sack_to(None)
    cast.place((-3.5, 2.5), 0)                           # him out of the way while the sack at home is looked at
    sack_names = {c.name for c in cast.sack.instance_collection.all_objects}
    sp = [cast.sack.matrix_world @ c.matrix_world @ v.co for c in cast.sack.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]
    print("MEASURE sack home", [round(v, 3) for v in cast.sack_home.translation], "size", [round(v, 3) for v in (cast.sack_hi - cast.sack_lo) * cast.sack_home.to_scale().x],
          "length", round(cast.sack_len, 3), "dock", screen(cam, sp), "seen", seen(cam, sp, sack_names, step=1))
    gob_names = {o.name for o in cast.rig.children_recursive if o.type == "MESH"}
    for n in STILLS:                                     # bounded: the stills asked for
        if n not in (1, 2, 3, 4, 5):
            continue
        note = stage(cast, n)
        g = skin_of(cast.rig)
        row = {"note": {k: [round(v, 3) for v in p] if hasattr(p, "x") else p for k, p in note.items()},
               "him dock": screen(cam, g), "him seen": seen(cam, g, gob_names),
               "him near": {k: nearest(t, g[::3]) for k, t in things.items()},
               "feet": round(min(p.z for p in g) - ground(cast.at.location.x, cast.at.location.y), 3)}
        sp = [cast.sack.matrix_world @ c.matrix_world @ v.co for c in cast.sack.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]
        row["sack dock"], row["sack seen"] = screen(cam, sp), seen(cam, sp, sack_names, step=1)
        row["sack under turf"] = round(min(p.z - ground(p.x, p.y) for p in sp), 3)
        sack_tree = solid([(c, cast.sack.matrix_world @ c.matrix_world) for c in cast.sack.instance_collection.all_objects if c.type == "MESH"])
        row["him to sack"] = nearest(sack_tree, g[::3])
        if "neck" in note:
            hd = [cast.rig.matrix_world @ cast.rig.pose.bones[f"hand.{s}"].head for s in "lr"]
            row["hands to neck"] = [round((h - note["neck"]).length, 3) for h in hd]
        if "bottom" in note and n == 3:
            hd = [cast.rig.matrix_world @ cast.rig.pose.bones[f"hand.{s}"].head for s in "lr"]
            row["hands to bottom"] = [round((h - note["bottom"]).length, 3) for h in hd]
        row["fire seen"] = seen(cam, fire_pts, fire_names, step=2)
        skel_trees = []
        for i, (top, rig) in enumerate(cast.skel):
            if top.hide_render:
                continue
            k = skin_of(rig)
            names = {o.name for o in rig.children_recursive if o.type == "MESH"}
            skel_trees.append((i, k))
            row[f"skel{i + 1}"] = {"dock": screen(cam, k), "seen": seen(cam, k, names), "low": round(min(p.z - ground(p.x, p.y) for p in k), 3),
                                   "fire stones": nearest(things["fire stones"], k[::3]), "table": nearest(things["table"], k[::3]),
                                   "sack": nearest(sack_tree, k[::3]), "him": round(min((a - b).length for a in k[::9] for b in g[::9]), 3)}
        for (i, a), (j, b) in [(p, q) for x, p in enumerate(skel_trees) for q in skel_trees[x + 1:]]:
            row[f"skel{i + 1}-skel{j + 1}"] = round(min((p - q).length for p in a[::9] for q in b[::9]), 3)
        if n == 5:
            foot = cast.rig.matrix_world @ cast.rig.pose.bones["toes.r"].tail
            k = skin_of(cast.skel[0][1])
            row["toe to skel1"] = round(min((foot - p).length for p in k), 3)
        print("MEASURE", n, SHOTS[n]["name"], json.dumps(row))


# ---------------------------------------------------------------- rendering
def still(n, st, cast):
    shot = SHOTS[n]
    base = shot.get("base", n)
    import night
    night.apply(st.scene, shot.get("night", 0.0))
    skeleton_lp.sockets(shot.get("night", 0.0))
    stage(cast, base)
    name = f"still_{n}_{shot['name']}"
    if CLOSE != "only":
        chips.render(0, folder=out_dir(), name=name + ".png")
    if CLOSE in ("1", "only"):
        if base in (4, 5):                               # the row and him: centred between them, a little wider
            xs = [s[0] for s in STAGE["row"]] + [cast.at.location.x]
            centre = Vector(((min(xs) + max(xs)) / 2, -1.05, ground(2.2, -1.05) + 0.6))
            chips.crop_on(centre, half=0.14)
        else:
            chips.crop_on(cast.at.matrix_world.translation + Vector((0.35, 0, 0.6)))
        chips.render(0, folder=out_dir(), name=name + "_close.png")
        chips.crop_off()
    print("STILL", n, shot["name"])


def run():
    if "measure" in STEPS:
        measure()
    if "stills" in STEPS and STILLS:
        st = chips.Stage()
        st.set(U_STAND)
        cast = Cast()
        for n in STILLS:                                 # bounded: the stills asked for
            still(n, st, cast)
    space = bpy.context.area.spaces.active
    space.shading.type = "SOLID"
    space.region_3d.view_perspective = "CAMERA"


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
