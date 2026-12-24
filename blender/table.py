"""Beat 3, the table (plan step 5, part 5a), stop 1 re-blocked (the arrival rewritten, 2026-12-04): the size sheet and
five staging stills, nothing keyed.

ORDER: this writes table.json whole, with the land and its pieces as they were before the tiled floor. After any run that
writes it, run `sh out/v4/py floor_place_v5.py kit`, or the page's land (table.ts) has the wrong pieces.

The island stands as the Encounters chip leaves it at u 8 (encounters_chip.Stage: the Light chip done, day, the three
skeletons idle in their row). He hears the party, startles and dives into the sack the skeletons came out of, and stays
in it until the freeze. The four (party_lp.py's, kept for this beat in out/lib/party_lp.blend) run in at 0.85 of built
size from behind the big tree by the signpost, the fighter first, and pull up in a loose group left of the fire, facing
the skeletons, who turn to them. The camera pushes in to the die; in the freeze he is out of the sack, at the die,
looking at us. Everyone is posed by hand through goblin_anim.Body.

    node live.mjs run table.py GG_STEPS=party GG_STILLS=                     the four built once into out/lib/party_lp.blend
    node live.mjs run table.py GG_STEPS=sheet GG_STILLS=                     out/look/table/size_sheet.jpg, heights printed
    node live.mjs run table.py GG_STEPS="measure stills" GG_STILLS="dive runin arrived push freeze"
                                                                             out/look/table/stage_<name>.jpg (PNG in out/work/table)
    GG_STEPS may also hold `close`: a check crop round the action of each still, out/work/table only.

Pass every GG_ value each time: the open session remembers the last ones.

Where things are: island metres and degrees; yaw 0 faces the dock camera (-Y), 90 faces +X (screen right). The old film
(story-v1/src/stage/choreo.ts, camera.ts) is in hero units with +x on screen LEFT; the new island has the monsters on
screen right, so its x maps to +X here (the screen is mirrored, the world is not) and its z to +Y. Its distances are
taken at OLD metres a unit: the push's 3.0 out becomes 8.3 m (the figures' scale; the island itself grew less).
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "measure").split()
STILLS = os.environ.get("GG_STILLS", "").split()
FILM = (int(os.environ.get("GG_FROM", "0")), int(os.environ.get("GG_TO", "0")))     # film frames first..last-1
for key, value in (("GG_STEPS", ""), ("GG_U", "6"), ("GG_VIEW", "wide"), ("GG_FROM", "0"), ("GG_TO", "0"), ("GG_CLIPS", ""), ("GG_CLOSE", "0")):
    os.environ[key] = value                              # the modules below run their own steps when read: none
import encounters_chip as ec  # noqa: E402

importlib.reload(ec)
import chips  # noqa: E402
import dock  # noqa: E402
import encounters_look as el  # noqa: E402
import skeleton_lp  # noqa: E402

os.environ["GG_STILLS"] = " ".join(STILLS)               # encounters_look cleared it for itself

DEG = math.pi / 180
U = 8.0                                                  # the island as Encounters leaves it

# ---------------------------------------------------------------- sizes
FULL = 0.85                                              # the party's one size against as built: their heights kept against each other
RUN_ORDER = ("fighter", "warlock", "monk", "bard")       # who comes round the tree first; the fighter leads and takes the crit
SHEET_ORDER = ("warlock", "fighter", "monk", "bard")     # party_lp's own sheet order

# ---------------------------------------------------------------- where things are
OLD = 2.77                                               # island metres to the old film's unit (camera.ts push d 3.0 -> 8.3 m)
# The ground left of the fire is tight: the bench (x -1.76 to -1.24, y -1.2 to 0.2), the fire's stones (0.89 m round
# (0.3, -0.5)) and Beat 1's rope (lying from the signpost's foot (-2.43, -0.5) to the path at (-0.03, -4.0)). So the
# group stands front-left of the fire in a loose diamond astride the rope (each 0.4 m or more clear of it), the fighter
# at its front right, nearest the skeletons, each about 1 m from the next and spread across the frame so none hides
# another from the mid-push and push cameras, all clear of the fire's sightline from them.
GROUP = dict(fighter=(-0.30, -2.25, 82.0), warlock=(-0.85, -1.40, 78.0), monk=(-2.05, -1.75, 75.0), bard=(-1.47, -2.80, 72.0))       # the bard 0.12 m west of the stills, his lute and feet clear of the rope
LEAD_STEPS = ((-0.30, -2.25), (1.02, -1.98))              # the open lane for the leader's three steps (5b): 0.45 m a cell, toward the first skeleton
# The run: from behind the big tree's trunk (the dock camera's line to it hides them), round its left side, down past
# the signpost, then along +X in profile across the rope to the group.
ROUTE = [(-2.45, 3.05), (-3.15, 2.10), (-3.15, 0.20), (-2.75, -1.30), (-1.35, -1.70)]
RUNIN = dict(fighter=None,                               # pulled up on his spot
             warlock=dict(at=(-1.15, -1.80), yaw=100.0, phase=0.0),   # the last leg, in profile, just over the rope onto the dirt
             monk=dict(at=(-3.15, -0.10), yaw=20.0, phase=0.5),       # coming down past the signpost
             bard=dict(at=(-2.70, 3.30), yaw=-40.0, phase=0.0))       # just out from behind the trunk
SKEL_TURN = [(-68.0, -16.0), (-72.0, -14.0), (-75.0, -12.0)]     # each skeleton's yaw once turned to the party, and its skull's turn further on
DIE = (0.50, -3.15, 30.0)                               # camera.ts DIE_SPOT: in front of the party, on the path, right of the fighter's sightline; x, y, yaw
DIE_R = 0.68                                             # metres: what fills a quarter of the push frame's height (the old film's 0.16 x OLD = 0.44 fills a sixth)
SACK = ec.LAND                                 # the sack stood up on its bottom, mouth up, on the open path in front of the die: nothing
                                                         # between it and the dock camera, and the die lands behind it
NECK_TO = ec.NECK_TO                                     # the way its neck points (the stills had (0.6, -0.8); turned so he dives in from the island's side)
SACK_FILL = (1.25, 1.7, 2.4)                           # the empty sack (0.85 x 0.3 x 0.23 m, flat) filled out round him: length, width, height
DIVE = dict(pitch=90.0, out=0.14, up=0.10)              # head first into the neck, flat out, legs kicking: his hips this far out of the neck and up
FREEZE = dict(at=(1.45, -3.55), yaw=-8.0, head=(-4, 0, 6))       # out of the sack, at the die's right front, looking at us

# Each comes alive at full size: added to its stance. head and chest (pitch, roll, yaw: + to its left), hip shift (rig units).
LOOSE = dict(
    bard=dict(head=(4, -6, -12), chest=(0, 0, -6), hip=(0.02, 0, -0.01)),
    monk=dict(head=(-4, 4, 8), chest=(2, 0, 6), hip=(-0.015, 0, 0)),
    warlock=dict(head=(6, 5, -6), chest=(-2, 3, 4), hip=(0.02, 0, -0.01)),
    fighter=dict(head=(-6, -3, -8), chest=(-3, 0, 6), hip=(0, 0.01, -0.02)),
)

# ---------------------------------------------------------------- camera poses (dock.py's rig: look, d, el, az + to the island's left)
DOCK_POSE = dict(look=tuple(dock.END["look"]), d=dock.END["d"], el=dock.END["el"], az=dock.END["az"])


def push_pose():
    """camera.ts push: 40 degrees up, 10 round toward the party's side, 3.0 out, the look at the die's middle height, a
    little past it toward the monsters."""
    import world_assets as wa
    x, y, _ = DIE
    return dict(look=(x + 0.12 * OLD, y + 0.12 * OLD, wa.ground(x, y) + DIE_R), d=3.0 * OLD, el=40 * DEG, az=10 * DEG)


def mix(a, b, k):
    """camera.ts mixPose: the look and angles straight, the distance in log space."""
    return dict(look=tuple(p + (q - p) * k for p, q in zip(a["look"], b["look"])), d=math.exp(math.log(a["d"]) + (math.log(b["d"]) - math.log(a["d"])) * k),
                el=a["el"] + (b["el"] - a["el"]) * k, az=a["az"] + (b["az"] - a["az"]) * k)


def pose_of(name):
    return dict(dive=DOCK_POSE, runin=DOCK_POSE, arrived=mix(DOCK_POSE, push_pose(), 0.5), push=push_pose(), freeze=push_pose())[name]


# ---------------------------------------------------------------- helpers
def ga():
    import goblin_anim
    return goblin_anim


def ground(x, y):
    import world_assets as wa
    return wa.ground(x, y)


def lib():
    import kit
    return os.path.join(kit.OUT, "lib", "party_lp.blend")


def folders():
    import kit
    look, work = os.path.join(kit.OUT, "look", "table"), os.path.join(kit.OUT, "work", "table")
    os.makedirs(look, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    return look, work


def jpeg(name, wide=1200):
    """Render the scene's camera to out/work/table/<name>.png and a small JPEG to out/look/table/<name>.jpg."""
    look, work = folders()
    png = os.path.join(work, name + ".png")
    chips.render(0, folder=work, name=name + ".png", jpeg=False)
    chips.small(png, wide=wide)
    os.replace(png[:-4] + "_small.jpg", os.path.join(look, name + ".jpg"))
    print("JPEG", os.path.join(look, name + ".jpg"))


def tall(top, objs=None):
    """Height of a figure's skin above its handle (or, with objs, above the floor), metres."""
    objs = objs if objs is not None else [top] + list(top.children_recursive)
    pts = [p for o in objs if o.type == "ARMATURE" for p in el.skin_of(o)]
    return max(p.z for p in pts) - (0.0 if top is None else top.matrix_world.translation.z)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


# ---------------------------------------------------------------- the party's file
def build_party():
    """The four as party_lp builds them, each in a collection of its own, written to out/lib/party_lp.blend."""
    import figures
    import goblin_lp as gl
    import goblin_mini as gm
    import kit
    import paint
    import party_lp
    import world_assets as wa
    gl.empty_scene()
    for m in (kit, paint, figures, gm, wa, gl, ga(), party_lp):
        importlib.reload(m)
    party_lp.colours()
    cols = []
    for k, who in enumerate(SHEET_ORDER):                # bounded: four
        top, rig = party_lp.figure(who, 1.2 * k)
        col = bpy.data.collections.new("party_" + who)
        for o in [top] + list(top.children_recursive):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
        cols.append(col)
        print("PARTY", who, "scale", round(top.scale.x, 4), "objects", len(col.objects))
    for lb in list(bpy.data.libraries):                  # a file this session has read from cannot be written over
        if os.path.basename(lb.filepath) == "party_lp.blend":
            bpy.data.libraries.remove(lb)
    bpy.data.libraries.write(lib(), set(cols), fake_user=True)
    print("WROTE", lib(), os.path.getsize(lib()), "bytes")


def load_party(who):
    """One copy of a figure from the party's file: (handle, rig), in its built pose."""
    with bpy.data.libraries.load(lib(), link=False) as (src, dst):
        dst.collections = ["party_" + who]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    top = next(o for o in col.all_objects if o.parent is None)
    rig = next(o for o in col.all_objects if o.type == "ARMATURE")
    return top, rig


def stance(who):
    import party_lp
    spec = party_lp.WHO[who]()
    return spec["stance"](spec["S"])


def loose(who):
    c = stance(who)
    d = LOOSE[who]
    c["head"], c["chest"] = add(c["head"], d["head"]), add(c["chest"], d["chest"])
    c["hip"] = Vector(c["hip"]) + Vector(d["hip"])
    return c


def running(who, phase):
    """Mid stride at a run: the stance's arms (they hold the weapons), the legs apart, one foot kicked up, leaning in.
    phase 0 or 0.5 says which leg leads."""
    c = stance(who)
    lead, trail = ("l", "r") if phase < 0.5 else ("r", "l")
    c["hip"], c["hip_rot"] = Vector(c["hip"]) + Vector((0, 0, -0.05)), (6, 0, 0)
    c["spine"], c["chest"], c["head"] = add(c["spine"], (4, 0, 0)), add(c["chest"], (5, 0, 0)), add(c["head"], (-8, 0, 0))
    for s, side in (("l", 1), ("r", -1)):
        foot = dict(c[f"foot_{s}"])
        if s == lead:                                    # reaching forward, heel first
            foot.update(off=Vector((side * 0.05, -0.30, 0.05)), pitch=-12.0)
        else:                                            # pushed off behind, the knee down, not forward
            foot.update(off=Vector((side * 0.04, 0.32, 0.20)), pitch=40.0, toe=12.0, pole=(side * 0.1, -0.3, -1.0))
        c[f"foot_{s}"] = foot
    return c


# ---------------------------------------------------------------- the size sheet
def sheet():
    """Front view, flat light on the cream floor: the goblin, a skeleton, the four as built, the four at FULL."""
    import goblin_lp as gl
    import kit
    import party_lp
    gl.empty_scene()
    scene = bpy.context.scene
    gl.stage(scene)
    kit.setup_cycles(scene, samples=48, width=2400, height=760)
    scene.compositing_node_group = None
    row = []
    party_lp.goblin_beside(0.0)
    gob = next(c for c in bpy.data.collections if c.name.startswith("goblin"))
    heights = {"goblin": round(tall(None, list(gob.all_objects)), 3)}
    stop, srig = skeleton_lp.load("skel_sheet")
    stop.location = (1.15, 0, 0)
    skeleton_lp.pose(srig, skeleton_lp.stood())
    row.append(("skeleton", stop))
    xs = [2.50, 3.70, 4.85, 5.95, 7.45, 8.50, 9.50, 10.45]
    for k, who in enumerate(SHEET_ORDER * 2):            # bounded: eight
        top, rig = load_party(who)
        s0 = top.scale.x
        party_lp.pose(rig, stance(who))
        top.location, top.rotation_euler = (xs[k], 0, 0), (0, 0, 0)
        top.scale = (s0 * (1.0 if k < 4 else FULL),) * 3
        row.append((who + (" as built" if k < 4 else f" at {FULL}"), top))
    bpy.context.view_layer.update()
    heights.update({name: round(tall(top), 3) for name, top in row})
    print("HEIGHTS m", heights)
    cam = kit.add_camera(scene, (5.0, -40.0, 1.15), (5.0, 0.0, 1.15))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 12.2
    jpeg("size_sheet")
    bpy.data.objects.remove(cam, do_unlink=True)


# ---------------------------------------------------------------- the island and who is on it
class Table:
    """The island at u 8 with the party loaded, the sack and the die in reach and the story camera free to move."""

    def __init__(self):
        import assemble
        import json
        self.st = ec.Stage()
        self.beat8 = self.st.set(U)
        self.scene, self.at, self.rig = self.st.scene, self.st.at, self.st.rig.rig
        self.cam = self.st.cam                           # dock.stand's held camera: free, no keys
        held = self.cam.matrix_world.copy()
        self.aim(DOCK_POSE)
        print("CAMERA dock pose against the held camera: moved", round((self.cam.matrix_world.translation - held.translation).length, 4), "m, turned",
              round(math.degrees(self.cam.matrix_world.to_quaternion().rotation_difference(held.to_quaternion()).angle), 3), "deg")
        self.sack = self.st.sack
        self.sack_left = self.sack.matrix_world.copy()   # where Encounters leaves it
        self.skel_home = [top.matrix_world.copy() for top, _ in self.st.skel]
        self.party = {}
        for who in RUN_ORDER:                            # bounded: four
            top, rig = load_party(who)
            rig.animation_data_clear()                   # its baked clips ride NLA tracks in the file; here it is posed by hand
            self.party[who] = (top, rig, top.scale.x)
        with open(os.path.join(assemble.KIT, "manifest.json")) as f:
            manifest = json.load(f)
        self.die = bpy.data.objects.new("table_d20", None)
        self.die.instance_type = "COLLECTION"
        self.die.instance_collection = assemble.load(manifest, "d20", DIE_VARIANT if DIE_VARIANT in manifest["slots"]["d20"]["variants"] else "a", {})
        self.scene.collection.objects.link(self.die)

    # the camera
    def aim(self, p):
        """The camera at a pose as dock.camera_rig places it: d out from the look point, el up, az round to the island's left."""
        import kit
        import world_assets as wa
        look = Vector(p["look"])
        self.cam.location = look + Vector((-math.sin(p["az"]) * math.cos(p["el"]), -math.cos(p["az"]) * math.cos(p["el"]), math.sin(p["el"]))) * p["d"]
        kit.look_at(self.cam, look)
        bpy.context.view_layer.update()
        self.scene.world.mist_settings.start = wa.DOCK["fade"][0] - self.cam.location.y

    # him
    def show_him(self, on):
        for o in [self.at] + list(self.at.children_recursive):
            o.hide_render = o.hide_viewport = not on

    def place(self, xy, yaw, pitch=0.0):
        self.at.location, self.at.rotation_euler = (xy[0], xy[1], ground(*xy)), (math.radians(pitch), 0, math.radians(yaw))
        bpy.context.view_layer.update()

    # the sack: lying as it lay in the camp, its neck turned to NECK_TO, filled out to SACK_FILL with him in it, at SACK
    def sack_up(self):
        sg = ec.sack_geom()
        self.sack.matrix_world = sg["home"]
        bpy.context.view_layer.update()
        parts = [c for c in self.sack.instance_collection.all_objects if c.type == "MESH"]
        world = lambda c: [self.sack.matrix_world @ c.matrix_world @ v.co for v in c.data.vertices]   # noqa: E731
        neck = [p for c in parts if c.name.startswith(("sack_neck", "sack_tie")) for p in world(c)]
        body = [p for c in parts if not c.name.startswith(("sack_neck", "sack_tie")) for p in world(c)]
        mid = sum(body, Vector()) / len(body)
        n = sum(neck, Vector()) / len(neck) if neck else mid + Vector((1, 0, 0))
        a = Vector((n.x - mid.x, n.y - mid.y, 0)).normalized()
        d = Vector((*NECK_TO, 0)).normalized()
        turn = Matrix.Rotation(math.atan2(d.y, d.x) - math.atan2(a.y, a.x), 4, "Z")
        frame = Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        fill = frame @ Matrix.Diagonal((*SACK_FILL, 1)) @ frame.inverted()
        m = Matrix.Translation((SACK[0], SACK[1], 0)) @ fill @ turn @ Matrix.Translation(-mid) @ sg["home"]
        self.sack.matrix_world = m
        bpy.context.view_layer.update()
        low = min(p.z - ground(p.x, p.y) for p in self.sack_pts())
        self.sack.matrix_world = Matrix.Translation((0, 0, -low)) @ m
        bpy.context.view_layer.update()
        nk = [self.sack.matrix_world @ c.matrix_world @ v.co for c in parts if c.name.startswith(("sack_neck", "sack_tie")) for v in c.data.vertices]
        return sum(nk, Vector()) / len(nk) if nk else self.sack.matrix_world.translation

    def sack_pts(self):
        return [self.sack.matrix_world @ c.matrix_world @ v.co for c in self.sack.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]

    # the skeletons
    def skeletons(self, turned):
        for i, (top, rig) in enumerate(self.st.skel):
            top.matrix_world = self.skel_home[i]
            self.st.pose_skel(rig, self.beat8["monsters"][i]["clips"])   # as Encounters leaves them: idle, out of step
            if turned:
                yaw, look = SKEL_TURN[i]
                loc, _, sc = self.skel_home[i].decompose()
                top.matrix_world = Matrix.LocRotScale(loc, Matrix.Rotation(math.radians(yaw), 3, "Z").to_quaternion(), sc)
                c = el.risen(i)
                c["head"] = add(c["head"], (0, 0, look))
                skeleton_lp.pose(rig, c)
        bpy.context.view_layer.update()

    # the party
    def show(self, who, on):
        top = self.party[who][0]
        for o in [top] + list(top.children_recursive):
            o.hide_render = o.hide_viewport = not on

    def stand(self, who, x, y, yaw, c):
        """A figure at FULL size on the turf at (x, y), turned yaw, posed c, its soles on the turf as it lies under them."""
        import party_lp
        top, rig, s0 = self.party[who]
        self.show(who, True)
        top.location, top.rotation_euler, top.scale = (x, y, ground(x, y)), (0, 0, math.radians(yaw)), (s0 * FULL,) * 3
        party_lp.pose(rig, c)
        pts = sorted(el.skin_of(rig), key=lambda q: q.z)
        top.location.z -= min(q.z - ground(q.x, q.y) for q in pts[: max(8, len(pts) // 50)])
        bpy.context.view_layer.update()

    def set_die(self, on):
        self.die.hide_render = self.die.hide_viewport = not on
        if not on:
            return
        x, y, yaw = DIE
        own = [c.matrix_world @ v.co for c in self.die.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]
        mid = sum(own, Vector()) / len(own)
        k = DIE_R / max((p - mid).length for p in own)  # its own size as the kit file has it, to DIE_R
        self.die.location, self.die.rotation_euler, self.die.scale = (x, y, 0), (0, 0, math.radians(yaw)), (k,) * 3
        bpy.context.view_layer.update()
        pts = self.die_pts()
        low = min(p.z - ground(p.x, p.y) for p in pts)
        self.die.location.z -= low + 0.02                 # its lowest point a little into the turf
        bpy.context.view_layer.update()

    def die_pts(self):
        return [self.die.matrix_world @ c.matrix_world @ v.co for c in self.die.instance_collection.all_objects if c.type == "MESH" for v in c.data.vertices]


# ---------------------------------------------------------------- his poses
def diving():
    """Flat out, arms and head ahead into the sack, legs kicking behind (his own +Y is up while he lies prone)."""
    c = ga().stand()
    c["hip"], c["hip_rot"] = Vector((0, 0, 0)), (6, 0, 0)
    c["spine"], c["chest"], c["head"] = (6, 0, 0), (6, 0, 0), (10, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.10, -0.10, 0.50)), "pole": Vector((side * 0.6, 0.6, 0.0)), "hand": (0, 0, 0)}
    c["foot_l"] = {"off": Vector((0.06, 0.50, 0.26)), "pitch": 60.0, "yaw": 10.0, "pole": (0.2, -1, -0.2)}
    c["foot_r"] = {"off": Vector((-0.12, 0.32, 0.08)), "pitch": 40.0, "yaw": 14.0, "pole": (-0.2, -1, -0.2)}
    return c


def looking_at_us(head):
    c = ga().stand()
    c["head"] = add(c["head"], head)
    for s, side in (("l", 1), ("r", -1)):              # hands on his hips
        c[f"arm_{s}"] = {"off": Vector((side * 0.30, 0.02, -0.30)), "pole": Vector((side * 1.0, 0.4, 0.0)), "hand": (0, 0, side * -20)}
    return c


# ---------------------------------------------------------------- the stills
SHOTS = {
    "dive": "dock: he dives head first into the sack, legs out; the skeletons in their row; no party yet",
    "runin": "dock: the fighter pulled up, two strung out on the run, the fourth coming round the tree; the skeletons turned",
    "arrived": "mid push: all four in their group; the fire and the lane to the skeletons clear",
    "push": "push: the group, the die at a quarter of the frame, the sack in frame",
    "freeze": "push: he is out of the sack at the die, looking at us; everyone else still",
}


def stage(tab, name):
    """Everyone as still `name` has them, and the camera. Returns notes on what was set."""
    note = {}
    tab.aim(pose_of(name))
    mouth = tab.sack_up()
    tab.skeletons(name != "dive")
    tab.set_die(name in ("push", "freeze"))
    for who in RUN_ORDER:
        tab.show(who, False)
    if name == "dive":
        tab.show_him(True)
        d = Vector((*NECK_TO, 0)).normalized()
        yaw = math.degrees(math.atan2(-d.x, d.y))         # facing back along the neck, into the sack
        tab.place((0, 0), yaw, DIVE["pitch"])
        skeleton_lp.pose(tab.rig, diving())
        hips = tab.rig.matrix_world @ tab.rig.pose.bones["hips"].head
        want = mouth + d * DIVE["out"] + Vector((0, 0, DIVE["up"]))      # mid dive: head and shoulders in, rump and legs out
        tab.at.location += want - hips
        bpy.context.view_layer.update()
        note["mouth"] = mouth
        sp = tab.sack_pts()
        note["sack size"] = Vector([max(p[i] for p in sp) - min(p[i] for p in sp) for i in range(3)])
        sg = ec.sack_geom()
        note["sack axis"] = (tab.sack.matrix_world.to_3x3() @ (sg["mouth"] - sg["held"]))
        note["sack scale"] = tab.sack.matrix_world.to_scale()
    elif name == "runin":
        tab.show_him(False)
        for who in RUN_ORDER:
            r = RUNIN[who]
            if r is None:
                x, y, yaw = GROUP[who]
                tab.stand(who, x, y, yaw, loose(who))
            else:
                tab.stand(who, *r["at"], r["yaw"], running(who, r["phase"]))
    else:
        for who in RUN_ORDER:
            x, y, yaw = GROUP[who]
            tab.stand(who, x, y, yaw, loose(who))
        tab.show_him(name == "freeze")
        if name == "freeze":
            tab.place(FREEZE["at"], FREEZE["yaw"])
            skeleton_lp.pose(tab.rig, looking_at_us(FREEZE["head"]))
    bpy.context.view_layer.update()
    return note


# ---------------------------------------------------------------- measuring
def face_off(rig, eye):
    """Degrees the head's front is turned from the camera, seen from above (0 faces it, 90 is profile)."""
    hb = rig.pose.bones["head"]
    rest = rig.data.bones["head"].matrix_local.to_3x3()
    fwd = rig.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ rest.inverted() @ Vector((0, -1, 0)))
    at = rig.matrix_world @ hb.head
    to_cam = eye - at
    f2, c2 = Vector((fwd.x, fwd.y)).normalized(), Vector((to_cam.x, to_cam.y)).normalized()
    return round(math.degrees(math.acos(max(-1.0, min(1.0, f2.dot(c2))))), 1)


def measure(tab, name):
    from mathutils.kdtree import KDTree
    cam = tab.cam
    eye = cam.matrix_world.translation
    actors = {}
    if not tab.at.hide_render:
        actors["goblin"] = tab.rig
    actors.update({who: tab.party[who][1] for who in RUN_ORDER if not tab.party[who][0].hide_render})
    actors.update({f"skel{i + 1}": rig for i, (top, rig) in enumerate(tab.st.skel) if not top.hide_render})
    pts = {k: el.skin_of(r) for k, r in actors.items()}
    row = {}
    for k, p in pts.items():
        lowest = sorted(p, key=lambda q: q.z)[: max(8, len(p) // 50)]
        row[k] = dict(box=el.screen(cam, p), sink=round(min(q.z - ground(q.x, q.y) for q in lowest), 3),
                      face=face_off(actors[k], eye) if k == "goblin" or k in RUN_ORDER else None,
                      seen=el.seen(cam, p, {o.name for o in actors[k].children_recursive if o.type == "MESH"}))
    sack = tab.sack_pts()
    sack_names = {c.name for c in tab.sack.instance_collection.all_objects}
    row["sack"] = dict(box=el.screen(cam, sack), seen=el.seen(cam, sack, sack_names | ({o.name for o in tab.rig.children_recursive} if name == "dive" else set()), step=1),
                       at=[round(v, 2) for v in tab.sack.matrix_world.translation],
                       moved=round((tab.sack.matrix_world.translation - tab.sack_left.translation).length, 2))
    fire = el.pieces("campfire")
    fire_pts = [mw @ v.co for m, mw in fire if "flame" in m.name for v in m.data.vertices]
    row["flames seen"] = el.seen(cam, fire_pts, {m.name for m, _ in fire}, step=1)
    trees = {}
    for k, p in pts.items():
        t = KDTree(len(p[::3]))
        for i, q in enumerate(p[::3]):
            t.insert(q, i)
        t.balance()
        trees[k] = t
    keys = list(pts)
    near = {}
    for i, a in enumerate(keys):                         # bounded: every pair once
        for b in keys[i + 1:]:
            if a.startswith("skel") and b.startswith("skel"):
                continue
            d = min(trees[b].find(q)[2] for q in pts[a][::6])
            if d < 1.2:
                near[f"{a}-{b}"] = round(d, 3)
    row["gaps<1.2"] = near
    things = {"stones": el.solid([(m, mw) for m, mw in fire if "rock" in m.name.lower() or "stone" in m.name.lower()] or fire),
              "bench": el.solid(el.pieces("bench")), "signpost": el.solid(el.pieces("signpost")), "tree": el.solid(el.pieces("hero_tree")),
              "sack": el.solid([(c, tab.sack.matrix_world @ c.matrix_world) for c in tab.sack.instance_collection.all_objects if c.type == "MESH"])}
    rope = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("rope")]
    if rope:
        things["rope"] = el.solid([(o, o.matrix_world) for o in rope])
    if not tab.die.hide_render:
        things["die"] = el.solid([(c, tab.die.matrix_world @ c.matrix_world) for c in tab.die.instance_collection.all_objects if c.type == "MESH"])
        box = el.screen(cam, tab.die_pts())
        row["die"] = dict(box=box, frame_tall=round(box[3] - box[2], 3), frame_wide=round(box[1] - box[0], 3))
    row["near things<0.4"] = {f"{k}-{t}": d for k, p in pts.items() for t, tree in things.items()
                              if (d := el.nearest(tree, p[::3])) is not None and d < 0.4 and not (k == "goblin" and t == "sack" and name == "dive")}
    (ax, ay), (bx, by) = LEAD_STEPS                      # the lane: how much ground is left round the leader's path, flat distance
    lane = [Vector((ax + (bx - ax) * k / 10, ay + (by - ay) * k / 10, 0)) for k in range(11)]
    clear = {}
    for k, p in list(pts.items()) + [("sack", sack)] + ([("die", tab.die_pts())] if not tab.die.hide_render else []):
        if k == "fighter":
            continue
        clear[k] = round(min((Vector((q.x, q.y, 0)) - c).length for q in p[::4] for c in lane), 2)
    row["lane clear (m)"] = clear
    print("MEASURE", name, row)


# ================================================================ stop 2: the keyed beat, u 8 to 10 (camera to 13)
# The party's four clips (one shared run), baked per figure and exported as skeleton_lp's are; the goblin's startle and
# dive_in live in goblin_anim.CLIPS; the sack's "full" shape key in world_assets.sack(); the Encounters fling lands
# the sack at encounters_chip.LAND. One function of u (`beat`) says where everything is; `write_path` samples it into
# out/kit/table.json (a scroll at 100 a unit, the camera to u 13, and the beat as a take along its own seconds).
FPS = 24
TAU = math.tau
FIRST, LAST, CAM_LAST = 8.0, 10.0, 13.0
DIVE_U = 8.4                                             # the goblin's part ends here; the party's run-in fills the rest
RUN_LOOP = 14                                            # frames of the shared run cycle (two strides)
RUN = dict(stride=0.80, lift=0.22, stance=0.38, drop=0.10)    # rig units: a foot's travel on the turf, its lift, the share of the cycle it is down, the hips' drop
FREE_ARM = dict(fighter=None, warlock="l", monk="r", bard=None)  # the arm that pumps as they run; the other holds what it holds
PARTY_CLIPS = dict(                                      # name: (frames, loops, what it is)
    run=(RUN_LOOP, True, "The shared run: leaning in, a flight phase, heels kicked up, the free arm pumping; stepped by distance (run_speed)."),
    pull_up=(22, False, "Skids to a stop off the run: the lead heel dug in, leaning back, then up into the loose stance."),
    idle=(48, True, "The loose stance, breathing, the head moving a little."),
    ready=(20, False, "Weapon readied off the idle, knees bent, weight forward; held at the end."),
    look_up=(12, False, "Head and chest up after the thrown die; held at the end."),
    dismay=(14, False, "Shoulders drop, head down at the die (the monk's hand to his head); held at the end."),
    cheer=(30, False, "A pump with the free arm up (the fighter's axe up), a bounce, head up; ends back in the stance."),
    step=(40, True, "The fighter's walk step in place, two steps a loop; stepped by distance (STEP_LEN a step)."),
    strike=(24, False, "The fighter's blow: the axe up and back, the lunge, both hands bringing the blade down onto the skull (impact at frame 11), held."),
)
FIGHTER_ONLY = ("step", "strike")                        # baked for the fighter alone
STEP_LEN = 0.45                                          # metres a step along the lane (three cells, LEAD_STEPS)
STRIKE_FROM = 1.05                                       # metres from the struck skeleton's middle to the fighter's root at the blow
STRIKE_SKULL = 1.20                                      # metres up: the top of a standing skeleton's skull, where the blade lands
READY = dict(                                            # each one's readied arms (chest space, as party_lp's stances)
    fighter=dict(arm_r=dict(off=Vector((-0.05, -0.42, -0.06)), pole=Vector((-1, 0.3, -0.6)), hand=(-35, 0, 0))),     # the axe forward, the left hand to its haft (HAFT)
    warlock=dict(arm_r=dict(off=Vector((-0.12, -0.36, -0.20)), pole=Vector((-1, 0.6, -0.2)), hand=(20, 0, 0)),
                 arm_l=dict(off=Vector((0.16, -0.44, 0.05)), pole=Vector((1, 0.5, -0.4)), hand=(-40, 0, 0))),
    monk=dict(arm_r=dict(off=Vector((-0.10, -0.40, -0.06)), pole=Vector((-1, 0.6, -0.4)), hand=(-15, 0, 0))),
    bard=dict(),                                         # the lute rides his chest: his hands stay on it, the strumming hand lifts
)
HAFT = 0.12                                              # the fighter's left hand takes the haft this share up from its butt
STARTS = dict(fighter=0.0, monk=0.7, bard=1.4, warlock=2.1)   # seconds after u 8.4 each comes past the tree: the warlock last, its square
                                                         # being at the mouth of the gap the others come out of
# Each runner's line: from beside the tree straight down through the gap between the bench and the fire (x about -0.92),
# then to its square. The monk and the bard bear west only once clear of the bench's corner, over the rope.
GAP = ((-0.92, 0.35), (-0.92, -0.95))
VIA = dict(fighter=GAP, warlock=((-0.92, 0.35), (-0.90, -0.90)), monk=GAP + ((-1.10, -1.80), (-1.55, -2.05)), bard=GAP + ((-1.05, -1.60),))
START = (-0.60, 2.60)                                    # behind the big tree's trunk from the dock camera: where they come from
SPRINT = 1.6                                             # m/s, his dash to the sack (the scurry clip stepped by distance, so its legs keep up)
FADE = 0.12                                              # seconds a clip fades into the next
SKID = 0.55                                              # seconds of the pull-up over which the root slows to a stop
SKID_OF = dict(monk=0.30, bard=0.30)                     # shorter for these two: their squares are 0.4 to 0.5 m past the rope, so a long skid would start on it
SKEL_TURN_TIME = (0.3, 0.9)                              # seconds after each one's rattle starts that its turn runs


def turf_under(p, yaw):
    """The highest turf under where a figure's feet can be (0.25 m ahead and behind, 0.12 m either side): its handle
    stands there, so on a bump no foot goes into it; in a dip one floats a little."""
    a = math.radians(yaw)
    f, s = Vector((math.sin(a), -math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
    return max(ground(*(p + d)[:2]) for d in (Vector(), f * 0.25, -f * 0.25, s * 0.12, -s * 0.12))


def ga2():
    import goblin_anim
    return goblin_anim


def segk(x, a, b):
    return 0.0 if x <= a else 1.0 if x >= b else (x - a) / (b - a)


def smoothk(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def smoother(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def full_controls(c):
    """Every arm and foot control spelled out, so two sets blend key for key."""
    for s, side in (("l", 1), ("r", -1)):
        a = dict(c[f"arm_{s}"])
        a.setdefault("hand", (0, 0, 0))
        a.setdefault("twist", 0.0)
        a.setdefault("space", "chest")
        a["off"], a["pole"] = Vector(a["off"]), Vector(a["pole"])
        c[f"arm_{s}"] = a
        f = dict(c[f"foot_{s}"])
        f.setdefault("pitch", 0.0)
        f.setdefault("toe", 0.0)
        f.setdefault("yaw", 9.0)
        f["pole"] = Vector(f.get("pole", (side * 0.18, -1, 0.05)))
        f["off"] = Vector(f["off"])
        c[f"foot_{s}"] = f
    c["hip"] = Vector(c["hip"])
    c.setdefault("squash", (1.0, 1.0))
    c.setdefault("blink", 0.0)
    return c


def blend(a, b, k):
    if isinstance(a, dict):
        return {key: blend(a.get(key, b.get(key)), b.get(key, a.get(key)), k) for key in set(a) | set(b)}
    if isinstance(a, str):
        return b if k > 0.5 else a
    if isinstance(a, (int, float)):
        return a + (b - a) * k
    out = Vector(a).lerp(Vector(b), k)
    return out if isinstance(a, Vector) else tuple(out)


def run_step(p):
    """One foot through the run cycle, p = 0 at heel strike in front: its offset, pitch and toe bend."""
    L, q = RUN["stride"], RUN["stance"]
    if p < q:
        u = p / q
        pitch = -8 + 33 * smoothk(u)
        return Vector((0, -L / 2 + L * u, 0.10 * math.sin(math.radians(abs(pitch))))), pitch, 25 * smoothk((u - 0.6) / 0.4)     # heel or ball, it stays on the turf
    u = (p - q) / (1 - q)
    kick = 0.20 * math.sin(math.pi * min(1.0, u * 1.6)) if u < 0.62 else 0.0
    return Vector((0, L / 2 - L * smoothk(u), RUN["lift"] * math.sin(math.pi * u) ** 0.8 + kick)), 35 - 45 * smoothk(u), 0.0


def run_c(who, t):
    c = full_controls(stance(who))
    f = (t * FPS / RUN_LOOP) % 1.0
    a = TAU * f
    c["hip"] = c["hip"] + Vector((0, 0, -RUN["drop"] - 0.03 * math.cos(2 * a)))
    c["hip_rot"] = (10, 0, -6 * math.cos(a))
    c["spine"], c["chest"] = add(c["spine"], (4, 0, 3 * math.cos(a))), add(c["chest"], (5, 0, 7 * math.cos(a)))
    c["head"] = add(c["head"], (-10, 0, -4 * math.cos(a)))
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        off, pitch, toe = run_step((f + lead) % 1.0)
        c[f"foot_{s}"].update(off=Vector((side * 0.03, 0, 0)) + off, pitch=pitch, toe=toe)
        if FREE_ARM[who] == s:
            swing = math.cos(a - TAU * (lead + 0.5))     # the arm opposite the leading leg comes forward
            c[f"arm_{s}"].update(off=Vector((side * 0.15, -0.06 - 0.22 * swing, -0.36 + 0.10 * max(0.0, swing))), pole=Vector((side * 0.35, 1, -0.2)), hand=(20, 0, 0))
    port_arms(who, c)
    return c


def port_arms(who, c):
    """The fighter runs with his axe upright in front of him, both hands on the haft (his left joins it in
    party_solve), so it takes no room to his side; at the pull-up it goes back over his shoulder."""
    if who == "fighter":
        v = READY["fighter"]["arm_r"]
        c["arm_r"].update(off=Vector(v["off"]), pole=Vector(v["pole"]), hand=v["hand"])
    return c


def two_hands(who, clip, t):
    """How far the fighter's left hand is on the haft: all through the run and the skid, letting go as he straightens."""
    if who != "fighter":
        return 0.0
    fr = t * FPS
    return dict(run=1.0, pull_up=1.0 - smoothk((fr - 8) / 14), ready=smoothk(fr / 14), strike=1.0).get(clip, 0.0)


def idle_c(who, t):
    c = full_controls(loose(who))
    b = math.sin(TAU * t / 2.0)
    c["chest"] = add(c["chest"], (1.5 * b, 0, 0))
    c["hip"] = c["hip"] + Vector((0, 0, -0.006 * b))
    c["head"] = add(c["head"], (0, 0, 4 * math.sin(TAU * (t - 0.4) / 4.0)))
    return c


def skid_c(who):
    c = full_controls(loose(who))
    c["hip"] = c["hip"] + Vector((0, 0.06, -0.12))
    c["hip_rot"], c["spine"], c["chest"] = (-12, 0, 0), add(c["spine"], (-4, 0, 0)), add(c["chest"], (-4, 0, 0))
    c["head"] = add(c["head"], (8, 0, 0))
    c["foot_l"].update(off=Vector((0.07, -0.30, 0.09)), pitch=-22.0, toe=0.0)     # the heel dug in: the ankle up so the heel stays on the turf
    c["foot_r"].update(off=Vector((-0.06, 0.26, 0.08)), pitch=25.0, toe=15.0)
    if FREE_ARM[who]:
        s = FREE_ARM[who]
        side = 1 if s == "l" else -1
        c[f"arm_{s}"].update(off=Vector((side * 0.34, -0.20, -0.20)), pole=Vector((side * 0.6, 0.6, -0.4)))
    return port_arms(who, c)


def pull_up_c(who, t):
    fr = t * FPS
    if fr < 5:
        return blend(run_c(who, 0.0), skid_c(who), smoothk(fr / 5))
    return blend(skid_c(who), idle_c(who, 0.0), smoothk((fr - 8) / 14))


def ready_target(who):
    c = idle_c(who, 0.0)
    c["hip"] = c["hip"] + Vector((0, -0.02, -0.07))
    c["hip_rot"], c["chest"] = add(c["hip_rot"], (6, 0, 0)), add(c["chest"], (4, 0, 0))
    c["foot_l"].update(off=c["foot_l"]["off"] + Vector((0.05, -0.12, 0)))
    c["foot_r"].update(off=c["foot_r"]["off"] + Vector((-0.05, 0.10, 0)))
    for arm, v in READY[who].items():
        c[arm].update(off=Vector(v["off"]), pole=Vector(v["pole"]), hand=v["hand"])
    if who == "bard":
        c["arm_r"].update(off=c["arm_r"]["off"] + Vector((0, -0.02, 0.05)))
    return c


def ready_c(who, t):
    return blend(idle_c(who, 0.0), ready_target(who), smoothk(t * FPS / 14))


def look_up_c(who, t):
    c1 = full_controls(loose(who))
    c1["chest"], c1["head"] = add(c1["chest"], (-4, 0, 0)), add(c1["head"], (-24, 0, 0))
    return blend(idle_c(who, 0.0), c1, smoothk(t * FPS / 8))


def dismay_c(who, t):
    return blend(idle_c(who, 0.0), full_controls(dismay(who)), smoothk(t * FPS / 10))


def cheer_c(who, t):
    fr = t * FPS
    c = idle_c(who, 0.0)
    up = smoothk(fr / 6) * (1 - smoothk((fr - 22) / 8))
    pump = math.sin(TAU * fr / 12) * up
    c["hip"] = c["hip"] + Vector((0, 0, 0.04 * abs(pump)))
    c["head"] = add(c["head"], (-14 * up, 0, 0))
    raised = []
    if who == "fighter":
        raised = [("r", dict(off=Vector((-0.10, -0.10, 0.60 + 0.05 * pump)), hand=(-60.0, 0, 0))), ("l", dict(off=Vector((0.18, -0.05, 0.62 + 0.06 * pump)), hand=(0, 0, 0)))]
    elif FREE_ARM[who]:
        s = FREE_ARM[who]
        raised = [(s, dict(off=Vector(((0.18 if s == "l" else -0.18), -0.05, 0.62 + 0.06 * pump)), hand=(0, 0, 0)))]
    for s, v in raised:
        side = 1 if s == "l" else -1
        a = c[f"arm_{s}"]
        a.update(off=a["off"].lerp(v["off"], up), pole=Vector((side, 0.3, -0.5)), hand=tuple(x * up for x in v["hand"]))
    return c


def step_c(who, t):
    """Two steps a loop: each foot swings forward lifted, then is planted and slides back under him as the root moves on."""
    c = idle_c(who, 0.0)
    p = (t * FPS % PARTY_CLIPS["step"][0]) / PARTY_CLIPS["step"][0]
    upm = 1.0 / (0.8327 * FULL)                          # the fighter's rig units a metre
    amp = STEP_LEN * upm / 2
    for s, off in (("l", 0.0), ("r", 0.5)):
        ph = (p + off) % 1.0
        f = c[f"foot_{s}"]
        f["off"] = f["off"] + Vector((0, amp * math.cos(TAU * ph), 0.10 * max(0.0, math.sin(TAU * ph))))
        f["pitch"] = 15 * math.sin(TAU * ph)
    c["hip"] = c["hip"] + Vector((0, 0, -0.02 * abs(math.cos(TAU * p * 2))))
    return c


STRIKE_AIM = {}


def strike_c(who, t):
    fr = t * FPS
    rest = idle_c(who, 0.0)
    wind = full_controls(loose(who))
    wind["arm_r"].update(off=Vector((-0.06, 0.12, 0.62)), pole=Vector((-1, 0.3, -0.4)), hand=(60.0, 0, 0))
    wind["chest"], wind["hip_rot"] = add(wind["chest"], (-6, 0, 0)), (-4, 0, 0)
    hit = striking()
    if STRIKE_AIM:
        hit["arm_r"].update(off=Vector(STRIKE_AIM["off"]), hand=STRIKE_AIM["hand"])
    c = blend(blend(rest, wind, smoothk(fr / 7)), hit, smoothk((fr - 7) / 4))
    return blend(c, rest, 0.3 * smoothk((fr - 16) / 8))


def strike_aim(rig, body):
    """The axe arm at the blow: a search over the arm and the hand's turn (the body solve only, nothing drawn) for the
    blade's edge on the top of the skull STRIKE_FROM ahead and STRIKE_SKULL up, its flat square to his side (so the
    camera, beside him, sees the blade face on)."""
    top = rig.parent if rig.parent is not None else rig
    inv = rig.matrix_world.inverted()
    k = 1.0 / (top.scale.x * FULL)                       # top-local units a metre at the party's size
    want = inv @ (top.matrix_world @ Vector((0, -STRIKE_FROM * k, STRIKE_SKULL * k)))
    hand0 = rig.pose.bones["hand.r"].matrix.inverted()
    haft = next(o for o in rig.children_recursive if o.type == "MESH" and o.name.startswith("pl_axe_haft"))
    pts = [inv @ (haft.matrix_world @ v.co) for v in haft.data.vertices]
    a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: (pq[0] - pq[1]).length)
    hand_at = rig.pose.bones["hand.r"].matrix.translation
    butt, end = (a, b) if (a - hand_at).length < (b - hand_at).length else (b, a)
    blade = next(o for o in rig.children_recursive if o.type == "MESH" and o.name.startswith("pl_axe_blade"))
    bv = [inv @ (blade.matrix_world @ v.co) for v in blade.data.vertices[:3]]
    n_h = (hand0.to_3x3() @ (bv[1] - bv[0]).cross(bv[2] - bv[0])).normalized()
    edge_h = hand0 @ (end + (end - butt).normalized() * 0.05)
    c = full_controls(striking())
    best = (9e9, None, 0.0)
    for oy in (-0.35, -0.50, -0.65):                     # bounded: 3 x 5 x 18 x 5 x 4 solves
        for oz in (0.0, 0.15, 0.30, 0.45, 0.60):
            for hp in range(-180, 180, 20):
                for hr in (-60, -30, 0, 30, 60):
                    for hy in (-30, 0, 30, 60):
                        c["arm_r"].update(off=Vector((-0.03, oy, oz)), hand=(hp, hr, hy))
                        m = body.solve(c)["hand.r"]
                        miss = (m @ edge_h - want).length
                        face = abs((m.to_3x3() @ n_h).normalized().x)
                        score = miss + 0.25 * (1 - face)
                        if score < best[0]:
                            best = (score, ((-0.03, oy, oz), (hp, hr, hy)), miss, face)
    STRIKE_AIM.update(off=best[1][0], hand=best[1][1])
    print("STRIKE aim", STRIKE_AIM, "miss", round(best[2] / (1.0 / (0.8327 * FULL)), 3), "m; blade face to the side", round(best[3], 3))


PARTY_FN = dict(run=run_c, pull_up=pull_up_c, idle=idle_c, ready=ready_c, look_up=look_up_c, dismay=dismay_c, cheer=cheer_c, step=step_c, strike=strike_c)


def party_solve(body, who, clip, c, t, hold):
    """body.solve, and for the fighter, his left hand carried from where it hangs onto the axe's haft (two_hands)."""
    p = body.solve(c)
    k = two_hands(who, clip, t)
    if k > 0 and hold is not None:
        hang = body.solve(idle_c(who, 0.0))[f"wrist.l"].translation
        grip = p["hand.r"] @ hold
        c2 = dict(c)
        c2["arm_l"] = {"off": hang.lerp(grip, k), "pole": Vector((1, 0.3, -0.6)), "space": "world", "twist": 0.0, "hand": (0, 0, 0)}
        p = body.solve(c2)
    return p


def haft_hold(rig):
    """Where the fighter's left hand takes the haft, in the space of his right hand's bone (it carries the axe)."""
    inv = rig.matrix_world.inverted()
    haft = next(o for o in rig.children_recursive if o.type == "MESH" and o.name.startswith("pl_axe_haft"))
    pts = [inv @ (haft.matrix_world @ v.co) for v in haft.data.vertices]
    a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: (pq[0] - pq[1]).length)
    hand = rig.pose.bones["hand.r"].matrix
    butt, end = (a, b) if (a - hand.translation).length < (b - hand.translation).length else (b, a)
    return hand.inverted() @ (butt + (end - butt) * HAFT + Vector((0, 0.05, -0.02)))


def party_bake(rig, body, who, clip, hold):
    n, loops, _ = PARTY_CLIPS[clip]
    act = bpy.data.actions.new(f"{who}_{clip}")
    act.use_fake_user = True
    act["party"] = who
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if hasattr(act, "slots") and not len(act.slots):
        ad.action_slot = act.slots.new(id_type="OBJECT", name=rig.name)
    last = {}
    for f in range(n + 1):                               # frame n repeats frame 0 for loops, holds the end for one-shots
        t = (f % n if loops else f) / FPS
        p = party_solve(body, who, clip, PARTY_FN[clip](who, t), t, hold)
        for bone in p:
            if bone == "root":
                continue
            pb = rig.pose.bones[bone]
            pb.rotation_mode = "QUATERNION"
            loc, q, _ = body.basis(p, bone).decompose()
            if bone in last and last[bone].dot(q) < 0:
                q.negate()
            last[bone] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if bone == "hips":
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
    ad.action = None
    track = ad.nla_tracks.new()                          # the exporter writes each NLA track of the figure as one clip, by the track's name
    track.name = clip
    track.strips.new(clip, 0, act)
    return act


def run_speed(mpu):
    """Metres a second of the run at a figure's metres to a rig unit: a foot's travel over the time it is down."""
    return RUN["stride"] * mpu / (RUN["stance"] * RUN_LOOP / FPS)


def party_clips():
    """The four figures from the party's file, their four clips baked, each exported at FULL to out/kit/party__<who>.glb
    with its manifest entry, and the library file written again with the clips in it."""
    import json
    import goblin_lp as gl
    import kit
    gl.empty_scene()
    importlib.reload(ga2())
    for a in list(bpy.data.actions):
        if a.get("party"):
            bpy.data.actions.remove(a)
    cols, made, entries = [], [], {}
    loaded = {who: load_party(who) for who in SHEET_ORDER}
    for top, rig in loaded.values():                     # the file's earlier clips come in on the rigs' NLA tracks: off with them
        rig.animation_data_clear()
    for a in list(bpy.data.actions):
        if a.get("party"):
            bpy.data.actions.remove(a)
    for who in SHEET_ORDER:                              # bounded: four
        top, rig = loaded[who]
        cols.append(bpy.data.collections["party_" + who])
        party_pose = __import__("party_lp").pose
        party_pose(rig, stance(who))
        body = ga2().Body(rig)
        hold = haft_hold(rig) if who == "fighter" else None
        rig.animation_data_create()
        if who == "fighter":
            strike_aim(rig, body)
        mine = [c for c in PARTY_CLIPS if who == "fighter" or c not in FIGHTER_ONLY]
        acts = [party_bake(rig, body, who, clip, hold) for clip in mine]
        made += acts
        party_pose(rig, stance(who))
        s0, x0 = top.scale.x, top.location.copy()
        top.scale = (s0 * FULL,) * 3
        top.location = (0, 0, 0)                         # (cleanup pass) at the origin, not at its place in the line-up
        bpy.context.view_layer.update()
        mpu = s0 * FULL
        bpy.ops.object.select_all(action="DESELECT")
        objs = [top] + list(top.children_recursive)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        glb = os.path.join(kit.OUT, "kit", f"party__{who}.glb")
        want = dict(filepath=glb, export_format="GLB", use_selection=True, export_apply=True, export_animations=True, export_animation_mode="NLA_TRACKS",
                    export_force_sampling=True, export_frame_range=False, export_skins=True, export_yup=True, export_vertex_color="MATERIAL",
                    export_cameras=False, export_lights=False, export_texcoords=False,
                    export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=True)   # (cleanup pass) every clip keys every
                                                         # bone, a still one with its one value kept (it used to be dropped, leaving the bone at the T-pose)
        known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
        bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})
        bpy.ops.object.select_all(action="DESELECT")
        top.scale, top.location = (s0,) * 3, x0
        rest_as(glb, "idle")                             # (cleanup pass) its joints' resting pose is the stance it stands idle in
        tris = sum(len(p.vertices) - 2 for o in objs if o.type == "MESH" for p in o.data.polygons)
        tall_m = tall(top) * FULL
        entries[who] = dict(glb=f"party__{who}.glb", collection="party_" + who, size=FULL, height=round(tall_m, 3), origin="between the feet, on the ground",
                            faces="-Y in Blender, +Z in glTF", fps=FPS, triangles=tris, units_per_metre=round(1 / mpu, 4), run_speed=round(run_speed(mpu), 4),
                            clips=[dict(name=n, first=0, last=PARTY_CLIPS[n][0], seconds=round(PARTY_CLIPS[n][0] / FPS, 3), loop=PARTY_CLIPS[n][1], use=PARTY_CLIPS[n][2])
                                   for n in mine])
        print("PARTY", who, "glb bytes", os.path.getsize(glb), "triangles", tris, "run m/s", round(run_speed(mpu), 3), "height", round(tall_m, 3))
    path = os.path.join(kit.OUT, "kit", "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    for who, e in entries.items():
        manifest["slots"]["party_" + who] = dict(default="a", variants=dict(a=e))
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    for lb in list(bpy.data.libraries):
        if os.path.basename(lb.filepath) == "party_lp.blend":
            bpy.data.libraries.remove(lb)
    bpy.data.libraries.write(lib(), set(cols) | set(made), fake_user=True)
    print("WROTE", lib(), os.path.getsize(lib()), "bytes, clips", [a.name for a in made])


def rest_as(path, clip):
    """(cleanup pass) A .glb's joints given, as their own resting values, the first frame of one of its clips: what the
    page's mixer falls back to wherever its clips' weights add up to less than one is then that pose, not the T-pose the
    skin was bound in (the skin itself is untouched). Rewrites the file's JSON chunk only."""
    import json
    import struct
    with open(path, "rb") as fh:
        data = fh.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + jlen])
    tail = data[20 + jlen:]                              # the BIN chunk, header and all
    blen = struct.unpack_from("<I", tail, 0)[0]
    binb = tail[8:8 + blen]
    anim = next(a for a in j["animations"] if a["name"] == clip)
    joints = set(j["skins"][0]["joints"])
    done = 0
    for ch in anim["channels"]:
        node, prop = ch["target"].get("node"), ch["target"]["path"]
        if node not in joints or prop not in ("translation", "rotation", "scale"):
            continue
        a = j["accessors"][anim["samplers"][ch["sampler"]]["output"]]
        bv = j["bufferViews"][a["bufferView"]]
        n = {"VEC3": 3, "VEC4": 4}[a["type"]]
        v = struct.unpack_from(f"<{n}f", binb, bv.get("byteOffset", 0) + a.get("byteOffset", 0))
        j["nodes"][node][prop] = [round(x, 7) for x in v]
        done += 1
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 20 + len(js) + len(tail)) + struct.pack("<II", len(js), 0x4E4F534A) + js + tail)
    print("REST", os.path.basename(path), "joints set from", clip, "frame 0:", done, "channels")


def party_actions():
    """{who: {clip: action}} from the party's file, loaded fresh into the open session (any older copies dropped)."""
    for a in list(bpy.data.actions):
        if a.get("party") and a.users <= (1 if a.use_fake_user else 0):
            bpy.data.actions.remove(a)
    have = {a.name: a for a in bpy.data.actions if a.get("party")}
    want = [f"{w}_{c}" for w in RUN_ORDER for c in PARTY_CLIPS if f"{w}_{c}" not in have]
    if want:
        with bpy.data.libraries.load(lib(), link=False) as (src, dst):
            dst.actions = [n for n in want if n in src.actions]
        for a in dst.actions:
            have[a.name.split(".")[0]] = a
    return {w: {c: have[f"{w}_{c}"] for c in PARTY_CLIPS if f"{w}_{c}" in have} for w in RUN_ORDER}


def pose_by(rig, curves, table_, clips):
    """A rig in the weighted mean of its clips at their times (the page's mixer), from baked curves."""
    sums = {}
    for name, (w, t) in clips.items():
        if w <= 1e-4 or name not in curves:
            continue
        frames, loops = table_[name]
        f = t * FPS % frames if loops else min(max(t * FPS, 0.0), frames)
        for (bone, prop), cv in curves[name].items():
            sums.setdefault((bone, prop), []).append((w, [cv[i].evaluate(f) if i in cv else 0.0 for i in range(max(cv) + 1)]))
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    for (bone, prop), parts in sums.items():
        pb = rig.pose.bones.get(bone)
        if pb is None:
            continue
        total = sum(w for w, _ in parts)
        if prop == "rotation_quaternion":
            first = Quaternion(parts[0][1])
            acc = Quaternion((0, 0, 0, 0))
            for w, v in parts:
                q = Quaternion(v)
                if q.dot(first) < 0:
                    q.negate()
                acc = Quaternion([a + b * w / total for a, b in zip(acc, q)])
            acc.normalize()
            pb.rotation_quaternion = acc
        else:
            setattr(pb, prop, [sum(w * v[i] for w, v in parts) / total for i in range(len(parts[0][1]))])


# ---------------------------------------------------------------- routes round the island's furniture
_ROUTES = {}


def solid_points():
    """(x, y) of everything solid a runner could hit below 1.7 m (no grass, flowers, bushes, path stones, rope), and the rope's."""
    skip = ("grass", "flowers", "bush", "island", "cloud", "rubble", "map_sheet", "path_stones", "d20", "rope", "sack")
    pts, rope = [], []
    for o in bpy.data.objects:
        if o.instance_type == "COLLECTION" and o.instance_collection and not o.instance_collection.name.startswith(skip):
            for c in o.instance_collection.all_objects:
                if c.type == "MESH":
                    mw = o.matrix_world @ c.matrix_world
                    pts += [(p.x, p.y) for p in (mw @ v.co for v in c.data.vertices) if p.z < 1.7]
    deps = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("rope"):
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            rope += [(p.x, p.y, p.z - ground(p.x, p.y)) for p in (o.matrix_world @ v.co for v in me.vertices)]     # with its height off the turf
            ev.to_mesh_clear()
    return pts, rope


class Clearance:
    """How far a figure standing at (x, y) is from anything solid: the least distance to the furniture's surfaces from
    its feet, middle and head height (exact, from the faces, not their corners)."""
    HEIGHTS = (0.12, 0.7, 1.3, 1.9)                      # feet, middle, head, the fighter's axe head (the signpost's arms)

    def __init__(self):
        skip = ("grass", "flowers", "bush", "island", "cloud", "rubble", "map_sheet", "path_stones", "d20", "rope", "sack")
        objs = []
        for o in bpy.data.objects:
            if o.instance_type == "COLLECTION" and o.instance_collection and not o.instance_collection.name.startswith(skip):
                objs += [(c, o.matrix_world @ c.matrix_world) for c in o.instance_collection.all_objects if c.type == "MESH"]
        self.tree = el.solid(objs)

    def __call__(self, x, y):
        g = ground(x, y)
        return min((self.tree.find_nearest(Vector((x, y, g + h)), 3.0)[3] or 3.0) for h in self.HEIGHTS)


def kd2(pts):
    pts = [p[:2] for p in pts]
    from mathutils.kdtree import KDTree
    t = KDTree(len(pts))
    for i, (x, y) in enumerate(pts):
        t.insert((x, y, 0.0), i)
    t.balance()
    return t


def line_route(points):
    """A run along hand-placed points, corners rounded (Chaikin, the ends kept), resampled every 0.05 m."""
    pts = [Vector((x, y, 0)) for x, y in points]
    for _ in range(4):
        pts = [pts[0]] + [q for a, b in zip(pts, pts[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [pts[-1]]
    out, acc = [pts[0]], 0.0
    for a, b in zip(pts, pts[1:]):                       # resampled at 0.05 m
        acc += (b - a).length
        while acc >= 0.05:
            acc -= 0.05
            out.append(b - (b - a).normalized() * acc)
    if (out[-1] - pts[-1]).length > 0.01:
        out.append(pts[-1])
    return out


def routes():
    if not _ROUTES:
        _, rope = solid_points()
        _ROUTES["kd"] = (None, kd2(rope))
        _ROUTES["rope"] = rope
        for who in RUN_ORDER:
            _ROUTES[who] = line_route([START] + list(VIA[who]) + [GROUP[who][:2]])
    return _ROUTES


def along(route, s):
    """The point at arc length s on a route (0.05 m samples), and the way it heads there (degrees, yaw)."""
    i = min(max(s / 0.05, 0.0), len(route) - 1.001)
    k = int(i)
    p = route[k].lerp(route[k + 1], i - k)
    a, b = route[max(0, k - 6)], route[min(len(route) - 1, k + 7)]
    d = b - a
    return p, math.degrees(math.atan2(d.x, -d.y))


def length_of(route):
    return 0.05 * (len(route) - 1)


# ---------------------------------------------------------------- the beat
_B = {}


def basics():
    """Numbers the beat stands on, worked out once: the goblin's start (Encounters at u 8), his dash and dive, the
    party's speeds, route lengths and arrival times, and the clocks of the two halves."""
    if _B:
        return _B
    g = ga2()
    e8 = ec.beat(FIRST)
    d = Vector((*ec.NECK_TO, 0)).normalized()
    land = Vector((*ec.LAND, 0))
    dive_at = land + d * (0.25 + g.DIVE_REACH * __import__("world_assets").GOBLIN_SCALE)     # his hips end 0.25 m in from the middle, toward the neck
    p0 = Vector((e8["goblin"]["x"], e8["goblin"]["y"], 0))
    dash = (dive_at - p0).length
    t_startle = g.CLIPS["startle"][1] / FPS
    t_dash0 = t_startle - 0.15
    t_dive0 = t_dash0 + dash / SPRINT
    t_dive1 = t_dive0 + g.CLIPS["dive_in"][1] / FPS
    _B.update(e8=e8, d=d, dive_at=dive_at, p0=p0, dash=dash, t_dash0=t_dash0, t_dive0=t_dive0, t_dive1=t_dive1,
              dive_yaw=math.degrees(math.atan2(-d.x, d.y)), dash_yaw=math.degrees(math.atan2((dive_at - p0).x, -(dive_at - p0).y)))
    _B["g_rate"] = t_dive1 / (DIVE_U - FIRST)            # seconds a unit of scroll in his half
    sp, arrive = {}, {}
    mpu = dict(bard=0.7404 * FULL, fighter=0.8327 * FULL, monk=0.6769 * FULL, warlock=0.7107 * FULL)
    for who in RUN_ORDER:
        sp[who] = run_speed(mpu[who])
    _B["mpu"], _B["speed"] = mpu, sp
    return _B


HOP = dict(seconds=0.5, over=0.10)                      # a leap over the rope where a route crosses it: how long it lasts and how far
                                                         # above the rope the figure's low edge (feet, a hem) passes at its middle


def rope_hop(route, v):
    """Where a route crosses the rope (arc length), and the leap that takes it over: (s, length, height) or None. At a
    quarter of the leap's length either side of its middle the lift is still three quarters of its height."""
    kr = routes()["kd"][1]
    rope = routes()["rope"]
    d, k = min((kr.find((p.x, p.y, 0))[2], k) for k, p in enumerate(route))
    if d > 0.1:
        return None
    p = route[k]
    h = max(z for x, y, z in rope if math.dist((x, y), (p.x, p.y)) < 0.15)
    w = v * HOP["seconds"]
    return (k * 0.05, w, (h + HOP["over"]) / 0.75)


def leap(hop, dist):
    if hop is None:
        return 0.0
    s, w, h = hop
    k = (dist - (s - w / 2)) / w
    return h * 4 * k * (1 - k) if 0 < k < 1 else 0.0


def party_times():
    """Per runner: start, the time the skid starts, the stop, the route's length (needs the routes)."""
    b = basics()
    if "party" in b:
        return b["party"]
    r = routes()
    out = {}
    for who in RUN_ORDER:
        L, v = length_of(r[who]), b["speed"][who]
        sk = SKID_OF.get(who, SKID)
        skid_d = v * sk / 2
        t0 = STARTS[who]
        t_skid = t0 + (L - skid_d) / v
        out[who] = dict(hop=rope_hop(r[who], v), t0=t0, t_skid=t_skid, t_stop=t_skid + sk, sk=sk, t_idle=t_skid + PARTY_CLIPS["pull_up"][0] / FPS, L=L, v=v, skid=skid_d)
    b["party"] = out
    last = max(o["t_idle"] for o in out.values())
    b["p_rate"] = (last + 0.5) / (LAST - DIVE_U)
    b["phase"] = {who: 0.0 for who in RUN_ORDER}
    return out


def clock(u):
    """Seconds since u 8 at clip speed: his half at its own rate, the party's at theirs."""
    b = basics()
    party_times()
    if u <= DIVE_U:
        return (u - FIRST) * b["g_rate"]
    return (DIVE_U - FIRST) * b["g_rate"] + (u - DIVE_U) * b["p_rate"]


def fades(rows, s):
    """rows: [(start second, clip, clip time at start, rate)], each fading in over FADE: {clip: (w, t)}."""
    w, out = {}, {}
    for k, (t0, name, tt0, rate) in enumerate(rows):
        if s < t0:
            break
        a = smoothk((s - t0) / FADE) if k else 1.0
        for n in w:
            w[n] *= 1 - a
        w[name] = w.get(name, 0.0) + a
        out[name] = tt0 + (s - t0) * rate
    total = sum(w.values()) or 1.0
    return {n: (w[n] / total, out[n]) for n in w}


def goblin_at(u):
    b = basics()
    g = ga2()
    s = (min(u, DIVE_U) - FIRST) * b["g_rate"]
    e8 = b["e8"]
    idle_t = dict(e8["clips"]).get("idle_alive", (0, 0.0))[1]
    rows = [(0.0, "idle_alive", idle_t, 1.0), (0.02, "startle", 0.0, 1.0), (b["t_dash0"], "scurry", 0.0, SPRINT / g.SCURRY_SPEED),
            (b["t_dive0"], "dive_in", 0.0, 1.0)]
    clips = fades(rows, s)
    k = smoothk(segk(s, b["t_dash0"], b["t_dive0"]))
    lin = segk(s, b["t_dash0"], b["t_dive0"])
    p = b["p0"].lerp(b["dive_at"], lin)
    yaw0 = e8["goblin"]["yaw"]
    turn1 = smoothk(segk(s, max(0.05, b["t_dash0"] - 0.75), b["t_dash0"] + 0.3))     # not before u 8: he starts as Encounters left him
    turn2 = smoothk(segk(s, b["t_dive0"] - 0.35, b["t_dive0"]))
    yaw = yaw0 + ((b["dash_yaw"] - yaw0 + 180) % 360 - 180) * turn1
    yaw = yaw + ((b["dive_yaw"] - yaw + 180) % 360 - 180) * turn2
    shown = 0.0 if u >= DIVE_U - 1e-6 else 1.0
    full = smoothk(segk(s, b["t_dive0"] + 13 / FPS, b["t_dive0"] + 22 / FPS))
    return dict(x=p.x, y=p.y, z=ground(p.x, p.y), yaw=yaw, shown=shown, clips=clips, full=full, dash=k)


def party_at(who, u):
    b = basics()
    pt = party_times()[who]
    r = routes()[who]
    s = clock(u) - (DIVE_U - FIRST) * b["g_rate"]
    v, t0 = pt["v"], pt["t0"]
    if s < t0:
        dist = 0.0
    elif s < pt["t_skid"]:
        dist = v * (s - t0)
    elif s < pt["t_stop"]:
        tau = s - pt["t_skid"]
        dist = v * (pt["t_skid"] - t0) + v * tau - v * tau * tau / (2 * pt["sk"])
    else:
        dist = pt["L"]
    p, head = along(r, dist)
    x, y, yaw_end = GROUP[who]
    turn = smoothk(segk(s, pt["t_skid"] - 0.25, pt["t_idle"] + 0.5))
    yaw = head + ((yaw_end - head + 180) % 360 - 180) * turn
    run_t = dist / v + b["phase"][who]
    rows = [(-99.0, "run", run_t, 0.0), (pt["t_skid"], "pull_up", 0.0, 1.0), (pt["t_idle"], "idle", 0.0, 1.0)]
    clips = fades(rows, s)
    if "run" in clips:
        clips["run"] = (clips["run"][0], run_t)
    return dict(x=p.x, y=p.y, z=turf_under(p, yaw) + b.get("sole", {}).get(who, 0.0) + leap(pt["hop"], dist), yaw=yaw, shown=1.0 if s >= t0 else 0.0, clips=clips, dist=dist, running=t0 <= s < pt["t_idle"])


def monster_at(i, u):
    b = basics()
    m8 = b["e8"]["monsters"][i]
    pt = party_times()["fighter"]
    s = clock(u) - (DIVE_U - FIRST) * b["g_rate"]
    t_r = pt["t_skid"] + 0.15 * i                        # each rattles as the fighter pulls up, one after another
    idle_t0 = m8["clips"]["idle"][1] + clock(u)
    clips = {n: (0.0, 0.0) for n in skeleton_lp.SK_CLIPS}
    since = s - t_r
    rl = skeleton_lp.SK_CLIPS["rattle"][1] / skeleton_lp.FPS
    rw = smoothk(since / 0.08) * (1 - smoothk((since - rl) / 0.2)) if since > 0 else 0.0
    clips["idle"], clips["rattle"] = (1 - rw, idle_t0), (rw, min(max(since, 0.0), rl))
    loc, q, _ = m8["m"].decompose()
    yaw0 = math.degrees(q.to_euler().z)
    yaw = yaw0 + (SKEL_TURN[i][0] - yaw0) * smoothk(segk(since, *SKEL_TURN_TIME))
    flare = math.exp(-((since - 0.35) / 0.4) ** 2) if since > 0 else 0.0
    return dict(m=Matrix.LocRotScale(loc, Matrix.Rotation(math.radians(yaw), 3, "Z").to_quaternion(), Vector((1, 1, 1))), yaw=yaw, size=1.0, sockets=flare, clips=clips)


def camera_at(u):
    k = smoother(segk(u, FIRST, 11.6))
    return mix(DOCK_POSE, push_pose(), k)


def beat(u):
    return dict(goblin=goblin_at(u), party={w: party_at(w, u) for w in RUN_ORDER}, monsters=[monster_at(i, u) for i in range(3)], camera=camera_at(u))


# ---------------------------------------------------------------- the file
def pick_phases():
    """Each runner's run-clip phase, so that no foot on the turf lands on the rope (among 12 tried): the stance feet
    worked out from the clip's own numbers along the route."""
    b = basics()
    pt = party_times()
    ks, kr = routes()["kd"]
    ank = 0.141
    for who in RUN_ORDER:
        best = (-1.0, 0.0)
        for k in range(24):                              # bounded: 24 phases
            ph = k / 24 * RUN_LOOP / FPS
            worst = 9.0
            o = pt[who]
            n = int((o["t_skid"] - o["t0"]) * 48)
            for j in range(n + 1):                       # bounded: 48 a second of its run
                dist = o["v"] * j / 48
                p, head = along(routes()[who], dist)
                f = ((dist / o["v"] + ph) * FPS / RUN_LOOP) % 1.0
                for side, lead in ((1, 0.0), (-1, 0.5)):
                    pp = (f + lead) % 1.0
                    off, _, _ = run_step(pp)
                    if off.z > 0.30:                     # a foot well up in its swing clears the rope; one down or skimming low counts
                        continue
                    a = math.radians(head)
                    lx, ly = side * ank, 0.025 + off.y
                    wx = p.x + (lx * math.cos(a) - ly * math.sin(a)) * b["mpu"][who]
                    wy = p.y + (lx * math.sin(a) + ly * math.cos(a)) * b["mpu"][who]
                    for dy in (-0.09, 0.09):             # the heel and the ball of the foot
                        hx, hy = wx - math.sin(a) * dy, wy + math.cos(a) * dy
                        worst = min(worst, kr.find((hx, hy, 0))[2])
            best = max(best, (worst, ph))
        b["phase"][who] = best[1]
        b.setdefault("rope_gap", {})[who] = round(best[0], 3)


def soles(tab):
    """How far each figure's lowest point (its soles, its shoes' heels) sits below its handle in the idle: the beat
    lifts it by that much, so its feet stand on the turf and not in it."""
    import party_lp
    b = basics()
    out = {}
    for who in RUN_ORDER:
        top, rig, s0 = tab.party[who]
        top.location, top.rotation_euler, top.scale = (0, 0, 0), (0, 0, 0), (s0 * FULL,) * 3
        party_lp.pose(rig, idle_c(who, 0.0))
        out[who] = round(-min(p.z for p in el.skin_of(rig)), 4)
    b["sole"] = out
    print("SOLE lift (m)", out)


def mat_q(m):
    loc, q, _ = m.decompose()
    return dict(x=loc.x, y=loc.y, z=loc.z, qw=q.w, qx=q.x, qy=q.y, qz=q.z)


def sample(us, names_g, names_p):
    """Tracks of the beat at each u: the scroll's shape (as chips.json's)."""
    out = dict(goblin=dict(x=[], y=[], z=[], yaw=[], shown=[]), clips={n: dict(w=[], t=[]) for n in names_g},
               sack=dict(full=[]), party={w: dict(x=[], y=[], z=[], yaw=[], shown=[], clips={c: dict(w=[], t=[]) for c in PARTY_CLIPS}) for w in RUN_ORDER},
               monsters=[dict(x=[], y=[], z=[], qw=[], qx=[], qy=[], qz=[], size=[], sockets=[], clips={c: dict(w=[], t=[]) for c in skeleton_lp.SK_CLIPS}) for _ in range(3)])
    for u in us:
        bt = beat(u)
        g = bt["goblin"]
        for k in ("x", "y", "z", "yaw", "shown"):
            out["goblin"][k].append(round(g[k], 4))
        for n in names_g:
            w, t = g["clips"].get(n, (0.0, 0.0))
            out["clips"][n]["w"].append(round(w, 4))
            out["clips"][n]["t"].append(round(t, 4))
        out["sack"]["full"].append(round(g["full"], 4))
        for who, p in bt["party"].items():
            o = out["party"][who]
            for k in ("x", "y", "z", "yaw", "shown"):
                o[k].append(round(p[k], 4))
            for c in PARTY_CLIPS:
                w, t = p["clips"].get(c, (0.0, 0.0))
                o["clips"][c]["w"].append(round(w, 4))
                o["clips"][c]["t"].append(round(t, 4))
        for mo, mb in zip(out["monsters"], bt["monsters"]):
            for k, v in mat_q(mb["m"]).items():
                mo[k].append(round(v, 5))
            mo["size"].append(1.0)
            mo["sockets"].append(round(mb["sockets"], 4))
            for c, (w, t) in mb["clips"].items():
                mo["clips"][c]["w"].append(round(w, 4))
                mo["clips"][c]["t"].append(round(t, 4))
    return out


def write_path():
    import json
    import kit
    b = basics()
    party_times()
    pick_phases()
    names_g = ["idle_alive", "startle", "scurry", "dive_in"]
    us = [round(FIRST + i / 100, 4) for i in range(round((LAST - FIRST) * 100) + 1)]
    scroll = sample(us, names_g, None)
    sack = mat_q(ec.empty_sack())
    scroll["sack"].update({k: [round(v, 5)] * len(us) for k, v in sack.items()})
    cams = [round(FIRST + i / 100, 4) for i in range(round((CAM_LAST - FIRST) * 100) + 1)]
    cam = dict(u=cams, look=dict(x=[], y=[], z=[]), d=[], el=[], az=[])
    for u in cams:
        p = camera_at(u)
        for k, v in zip("xyz", p["look"]):
            cam["look"][k].append(round(v, 4))
        cam["d"].append(round(p["d"], 4))
        cam["el"].append(round(math.degrees(p["el"]), 4))
        cam["az"].append(round(math.degrees(p["az"]), 4))
    secs = clock(LAST)                                   # the beat as a take: sampled along its own seconds, 12 a second
    count = round(secs * 12)
    tu = []
    for k in range(count + 1):                           # bounded: invert the clock by bisection
        want, lo, hi = secs * k / count, FIRST, LAST
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if clock(mid) < want else (lo, mid)
        tu.append(round(hi, 5))
    take = sample(tu, names_g, None)
    take["sack"].update({k: [round(v, 5)] * len(tu) for k, v in sack.items()})
    g0 = take["goblin"]
    pt = party_times()
    out = dict(
        per_u=100, span=[FIRST, LAST], camera_span=[FIRST, CAM_LAST],
        files=dict(goblin="goblin__lp.glb", sack="sack__a.glb", skeleton="skeleton__a.glb", party={w: f"party__{w}.glb" for w in RUN_ORDER}),
        clock=dict(goblin=round(b["g_rate"], 4), party=round(b["p_rate"], 4), note="seconds of clip a unit of scroll: his half (u 8 to 8.4), then the party's"),
        scroll=scroll,
        camera=dict(cam, note="camera.ts's pose: the look point (island metres), the distance, degrees up and round to the island's left (positive moves the camera to -X); "
                    "dock at 8, eased (smoother) to the push by 11.6, held to 13 (the hand-over to the laptop framing after 12.5 is the page's)"),
        takes=dict(arrival=dict(span=[FIRST, LAST], seconds=round(secs, 3), rate=12, entry=dict(x=g0["x"][0], y=g0["y"][0], z=g0["z"][0], yaw=g0["yaw"][0]),
                                u=tu, **take)),
        table=dict(
            squares={w: dict(at=[GROUP[w][0], GROUP[w][1], round(ground(GROUP[w][0], GROUP[w][1]), 3)], yaw=GROUP[w][2]) for w in RUN_ORDER},
            lane=dict(steps=[list(p) for p in LEAD_STEPS], cells=3),
            die=dict(at=[DIE[0], DIE[1], round(ground(DIE[0], DIE[1]), 3)], yaw=DIE[2], radius=DIE_R),
            push=dict(look=[round(v, 4) for v in push_pose()["look"]], d=round(push_pose()["d"], 4), el=40.0, az=10.0),
            sack=dict(at=list(ec.LAND), neck_to=list(ec.NECK_TO), shape_key="full", fill=list(SACK_FILL), note="`scroll.sack.full` is the shape key's weight"),
            goblin=dict(dive_at=[round(v, 4) for v in b["dive_at"]][:2], dive_yaw=round(b["dive_yaw"], 3), hidden_from=DIVE_U,
                        note="`goblin.shown` 0: in the sack, not drawn"),
            party={w: dict(start=list(START), route=[[round(p.x, 3), round(p.y, 3)] for p in routes()[w][::4]], run_speed=round(pt[w]["v"], 4), sole=b.get("sole", {}).get(w, 0.0),
                           phase=round(b["phase"][w], 4), arrives=round(pt[w]["t_idle"], 3)) for w in RUN_ORDER},
            cues=dict(dive_in=round(FIRST + b["t_dive0"] / b["g_rate"], 4), party_from=DIVE_U, rattle=round(DIVE_U + pt["fighter"]["t_skid"] / b["p_rate"], 4)),
        ),
    )
    path = os.path.join(kit.OUT, "kit", "table.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes; clock", round(b["g_rate"], 3), round(b["p_rate"], 3), "s/u; take", round(secs, 2), "s")
    print("ROUTES", {w: round(pt[w]["L"], 2) for w in RUN_ORDER}, "speeds", {w: round(pt[w]["v"], 2) for w in RUN_ORDER},
          "arrive s", {w: round(pt[w]["t_idle"], 2) for w in RUN_ORDER}, "phases", b["phase"], "rope gap (m, planted feet)", b.get("rope_gap"))
    print("GOBLIN dash", round(b["dash"], 2), "m from", [round(v, 2) for v in b["p0"][:2]], "to", [round(v, 2) for v in b["dive_at"][:2]], "dive yaw", round(b["dive_yaw"], 1),
          "dive at u", round(FIRST + b["t_dive0"] / b["g_rate"], 3))
    steps_report(scroll, us)


def steps_report(sc, us):
    """The largest root move and turn a sample, outside the runs (his dash, the party's run and skid)."""
    def worst(xs, ys, yaws, flags):
        m, t = (0.0, None), (0.0, None)
        for i in range(1, len(xs)):
            if flags[i] or flags[i - 1]:
                continue
            m = max(m, (math.dist((xs[i], ys[i]), (xs[i - 1], ys[i - 1])), us[i]), key=lambda w: w[0])
            t = max(t, (abs((yaws[i] - yaws[i - 1] + 180) % 360 - 180), us[i]), key=lambda w: w[0])
        return round(m[0], 4), m[1], round(t[0], 3), t[1]
    g = sc["goblin"]
    gflag = [sc["clips"]["scurry"]["w"][i] > 0.01 for i in range(len(us))]
    print("STEP goblin outside the dash: m, u, deg, u", worst(g["x"], g["y"], g["yaw"], gflag))
    for w in RUN_ORDER:
        p = sc["party"][w]
        flags = [p["clips"]["run"]["w"][i] > 0.01 or p["shown"][i] < 0.5 for i in range(len(us))]
        skid = [p["clips"]["pull_up"]["w"][i] > 0.01 and p["clips"]["idle"]["w"][i] < 0.5 for i in range(len(us))]
        print("STEP", w, "outside run and skid", worst(p["x"], p["y"], p["yaw"], [a or b for a, b in zip(flags, skid)]),
              "; in the skid", worst(p["x"], p["y"], p["yaw"], [not s for s in skid]))
    for i, mo in enumerate(sc["monsters"]):
        yaws = [math.degrees(2 * math.atan2(mo["qz"][k], mo["qw"][k])) for k in range(len(us))]
        print("STEP skeleton", i + 1, worst(mo["x"], mo["y"], yaws, [False] * len(us)))


# ---------------------------------------------------------------- the beat on the island, from the file
class Beat(Table):
    """The staging's island with the beat's clips loaded: `show(u)` sets everyone from table.json at u."""

    def __init__(self):
        import json
        import kit
        super().__init__()
        with open(os.path.join(kit.OUT, "kit", "table.json")) as fh:
            self.file = json.load(fh)
        self.acts = party_actions()
        self.pcurves = {w: {c: chips.channels(a) for c, a in acts.items()} for w, acts in self.acts.items()}
        self.ptable = {c: (PARTY_CLIPS[c][0], PARTY_CLIPS[c][1]) for c in PARTY_CLIPS}
        self.sack_meshes = [c for c in self.sack.instance_collection.all_objects if c.type == "MESH" and c.data.shape_keys and "full" in c.data.shape_keys.key_blocks]
        self.sack.matrix_world = ec.empty_sack()
        self.set_die(False)
        for top, rig in self.st.skel:
            for pb in rig.pose.bones:
                pb.rotation_mode = "QUATERNION"

    def val_at(self, track, u):
        """A sampled value at u, straight between samples."""
        i = (u - FIRST) * 100
        k = min(max(int(i), 0), len(track) - 2)
        f = min(max(i - k, 0.0), 1.0)
        return track[k] + (track[k + 1] - track[k]) * f

    def pose_u(self, u):
        sc = self.file["scroll"]
        g = sc["goblin"]
        val = lambda tr: self.val_at(tr, u)       # noqa: E731
        self.at.location = (val(g["x"]), val(g["y"]), val(g["z"]))
        self.at.rotation_euler = (0, 0, math.radians(val(g["yaw"])))
        clips = {n: (val(v["w"]), val(v["t"])) for n, v in sc["clips"].items()}
        self.st.rig.pose(clips)
        self.show_him(val(g["shown"]) > 0.5)
        if "die" in sc:                                  # Run 2: die b from the file
            d = sc["die"]
            self.die.hide_render = self.die.hide_viewport = val(d["shown"]) < 0.5
            q = Quaternion((val(d["qw"]), val(d["qx"]), val(d["qy"]), val(d["qz"])))
            q.normalize()
            self.die.matrix_world = Matrix.LocRotScale(Vector((val(d["x"]), val(d["y"]), val(d["z"]))), q, Vector((val(d["scale"]),) * 3))
        for m in self.sack_meshes:
            m.data.shape_keys.key_blocks["full"].value = val(sc["sack"]["full"])
        for who in RUN_ORDER:
            p = sc["party"][who]
            top, rig, s0 = self.party[who]
            self.show(who, val(p["shown"]) > 0.5)
            top.location = (val(p["x"]), val(p["y"]), val(p["z"]))
            top.rotation_euler = (0, 0, math.radians(val(p["yaw"])))
            top.scale = (s0 * FULL,) * 3
            pose_by(rig, self.pcurves[who], self.ptable, {c: (val(v["w"]), val(v["t"])) for c, v in p["clips"].items()})
        for (top, rig), mo in zip(self.st.skel, sc["monsters"]):
            q = Quaternion((val(mo["qw"]), val(mo["qx"]), val(mo["qy"]), val(mo["qz"])))
            q.normalize()
            top.matrix_world = Matrix.LocRotScale(Vector((val(mo["x"]), val(mo["y"]), val(mo["z"]))), q, Vector((self.st.s0,) * 3))
            self.st.pose_skel(rig, {c: (val(v["w"]), val(v["t"])) for c, v in mo["clips"].items()})
        cam = self.file["camera"]
        self.aim(dict(look=tuple(self.val_at(cam["look"][k], u) for k in "xyz"), d=self.val_at(cam["d"], u), el=math.radians(self.val_at(cam["el"], u)),
                      az=math.radians(self.val_at(cam["az"], u))))
        bpy.context.view_layer.update()


def checks():
    """Along the beat every 0.02 of u: feet against the turf, distances between figures and to the rope, bench, fire
    stones, tree and signpost, and how far each runner's face turns from the camera while it runs."""
    from mathutils.kdtree import KDTree
    bt = Beat()
    sc = bt.file["scroll"]
    things = {"rope": el.solid([(o, o.matrix_world) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("rope")]),
              "bench": el.solid(el.pieces("bench")), "stones": el.solid([(m, mw) for m, mw in el.pieces("campfire") if "rock" in m.name.lower() or "stone" in m.name.lower()]),
              "tree": el.solid(el.pieces("hero_tree")), "signpost": el.solid(el.pieces("signpost")), "anvil": el.solid(el.pieces("anvil")),
              "sack": el.solid([(c, bt.sack.matrix_world @ c.matrix_world) for c in bt.sack.instance_collection.all_objects if c.type == "MESH"])}
    feet, near, pair, rope_feet, faces, worst_at = {}, {}, {}, {}, {w: [0, 0] for w in RUN_ORDER}, {}
    for k in range(101):                                 # bounded: 101 samples
        u = FIRST + k * 0.02
        bt.pose_u(u)
        eye = bt.cam.matrix_world.translation
        figs = {}
        if not bt.at.hide_render:
            figs["goblin"] = bt.rig
        for w in RUN_ORDER:
            if not bt.party[w][0].hide_render:
                figs[w] = bt.party[w][1]
        for i, (top, rig) in enumerate(bt.st.skel):
            figs[f"skel{i + 1}"] = rig
        pts = {n: el.skin_of(r) for n, r in figs.items()}
        for n, p in pts.items():
            if n.startswith("skel") or (n == "goblin" and sc["clips"]["dive_in"]["w"][k * 2] > 0.3):
                continue
            low = min(q.z - ground(q.x, q.y) for q in p)
            standing = sc["clips"]["idle_alive"]["w"][k * 2] > 0.9 if n == "goblin" else sc["party"][n]["clips"]["idle"]["w"][k * 2] > 0.9
            lo, hi = feet.get(n, (9.0, -9.0))
            feet[n] = (min(lo, low), max(hi, low) if standing else hi)
            if low < lo:
                worst_at[n] = round(u, 2)
        trees = {}
        for n, p in pts.items():
            t = KDTree(len(p[::3]))
            for i, q in enumerate(p[::3]):
                t.insert(q, i)
            t.balance()
            trees[n] = t
        names = list(pts)
        for i, a in enumerate(names):
            for b2 in names[i + 1:]:
                if a.startswith("skel") and b2.startswith("skel"):
                    continue
                d = min(trees[b2].find(q)[2] for q in pts[a][::6])
                key = f"{a}-{b2}"
                pair[key] = min(pair.get(key, (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
            if a.startswith("skel"):
                continue
            for t, tree in things.items():
                if tree is None or (a == "goblin" and t == "sack"):
                    continue
                d = el.nearest(tree, pts[a][::3])
                key = f"{a}-{t}"
                near[key] = min(near.get(key, (9.0, None)), (d, round(u, 2)), key=lambda x: x[0])
        for w in RUN_ORDER:
            if w not in figs:
                continue
            rig = figs[w]
            for bone in ("foot.l", "foot.r", "toes.l", "toes.r"):
                q = rig.matrix_world @ rig.pose.bones[bone].head
                if q.z - ground(q.x, q.y) < 0.06 and things["rope"]:
                    d = things["rope"].find_nearest(q)[3]
                    rope_feet[w] = min(rope_feet.get(w, (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
            if bt.file["scroll"]["party"][w]["clips"]["run"]["w"][k * 2] > 0.5:
                faces[w][1] += 1
                if face_off(rig, eye) <= 80:
                    faces[w][0] += 1
    print("CHECK feet: lowest skin against the turf (most sunk, most above while standing), m:", {n: (round(a, 3), round(b, 3)) for n, (a, b) in feet.items()}, "at u", worst_at)
    print("CHECK figures, least skin gap (m, u):", {k: v for k, v in pair.items() if v[0] < 0.5})
    print("CHECK things, least gap (m, u):", {k: (round(v[0], 3), v[1]) for k, v in near.items() if v[0] < 0.6})
    print("CHECK feet on the turf near the rope (ankle/toe to rope, m, u):", rope_feet)
    print("CHECK faces within 80 deg of the camera while running (samples):", {w: f"{a}/{b}" for w, (a, b) in faces.items()})


def film(first, last, frames=288, size=(960, 456), samples=20):
    """Frames first..last-1 of the beat at an even pace (u 8 to 10 over frames), from the story camera on its track."""
    import kit
    bt = Beat()
    scene = bt.scene
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.cycles.samples = samples
    out = os.path.join(kit.OUT, "work", "table_film")
    os.makedirs(out, exist_ok=True)
    for i in range(max(0, first), min(last, frames)):    # bounded: one run renders at most last - first frames
        u = FIRST + (LAST - FIRST) * i / (frames - 1)
        bt.pose_u(u)
        chips.render(u, folder=out, name=f"f_{i:04d}.png", jpeg=False)
    print("FILM", first, "to", min(last, frames) - 1, "in", out)


def targets(us):
    bt = Beat()
    for u in us:                                         # bounded: the u's asked for
        bt.pose_u(u)
        jpeg(f"table_u{u:g}")


def ready_check():
    """All four in `ready` at its end, from the mid-push framing: a check picture into out/work/table only."""
    bt = Beat()
    bt.pose_u(LAST)
    for who in RUN_ORDER:
        top, rig, s0 = bt.party[who]
        pose_by(rig, bt.pcurves[who], bt.ptable, {"ready": (1.0, PARTY_CLIPS["ready"][0] / FPS)})
    bt.aim(mix(DOCK_POSE, push_pose(), 0.5))
    chips.crop_on(Vector((-1.0, -1.9, 0.9)), half=0.16, scale=150)
    chips.render(0, folder=folders()[1], name="ready_check.png", jpeg=False)
    chips.crop_off()


# ================================================================ Run 1 of u 10 to 13 (plan 2026-12-05): staging stills, nothing keyed
# Re-blocked the same day ("The land grows, and the visitor rolls the die"): no fog; from u 8.4 to 10 the island
# itself grows (`Land`): its outline scales out from today's rim (GROW) and what it uncovers is more of the same
# island, built by the island's own rules, until ground fills every frame from u 10 on; the die is thrown
# from the page's turn pill (composited, `pill`) and lands in the clear. grow and grown are the keyed arrival
# (table.json through `Beat`) with the land added; the rest are posed by hand. The die is turned by hand to show 1 or
# 20, its numeral turned to read upright from the camera (the renumbering is the keyed run's). In the freeze
# everything but him and the die is flat grey, the fire's light out. The strike lands on the first skeleton, which
# folds (its `rise` held part way, to be played backward). `screen` is the crit from the laptop's framing (camera.ts
# screen: 52 degrees up, the rim fitted to 70 % of a 16:10 frame's height) for room.py's screen texture; `peek` is his
# head and hands over a card's edge for Beat 5. Nothing here walks a dense mesh (the live link is fragile): figures
# stand on the turf by their keyed sole offsets, the die by its own numbers.
#     node live.mjs run table.py GG_STEPS="pill" GG_STILLS="roll"        (one of roll, one, twenty: the pill sprites)
#     node live.mjs run table.py GG_STEPS="run1" GG_STILLS="grown"      (one still a run)
RUN1 = dict(grow=9.2, grown=10.0, steps=10.9, throw=11.5, landed=11.7, look=11.98, tipped=12.3, crit=12.6, push116=11.6)
PILL_OF = dict(throw="roll", landed="one", look="one", tipped="twenty", crit="twenty")   # from u 11.2 the turn pill is on the page
GROW = dict(span=(8.4, 10.0), scale=7.0, power=2.2)     # the island's outline scale runs from 1 (today's rim, camp.edge) to
                                                         # `scale` over the span (rim about 34 m out: past every frame from u 10 to 13)
TOP_RINGS = (0.10, 0.22, 0.36, 0.50, 0.64, 0.76, 0.86, 0.94, 1.0, 1.06, 1.14, 1.24, 1.36, 1.52, 1.72, 1.98, 2.3, 2.75, 3.3, 4.0, 4.9, 6.0, 7.4)
# the top's rings as shares of today's outline: the island's own nine (world_assets.island), then on out, their spacing
# growing with the distance so the facets stay about the island's size near the action
SEG = 64                                                 # the island's own count round
PATH_ON = (1.6, -16.0)                                   # the path runs on from its end at the rim (camp.PATH[0]) toward the camera
SCATTER = dict(grass=(400, 2.6), flowers=(16, 4.0), bush=(14, 5.0), mushroom=(8, 3.0), rock=(12, 6.0))          # trees: Land.trees, placed in frame
# per kind on the uncovered ground: candidates (the island's density next to the rim) and how far out, in metres past
# the rim, that density falls to a third
CLEAR = (((DIE[0], DIE[1]), 1.30), ((ec.LAND[0], ec.LAND[1]), 1.25))      # open dirt: the island's dressing hidden round the die and the sack
DIE_SPAN = (0.37, 0.307)                                 # the kit d20's corner radius and its middle's height at rest, kit units (built / UNIT)
THROW = dict(screen=(0.61, 0.67), height=1.5, turn=(28.0, 47.0, 12.0))    # the thrown die: where on screen, how high, its tumble
STEPPED = 2 / 3                                          # the leader two of his three cells along the lane at u 10.9
STRIKE_AT = (1.30, -1.50)                                # his lunge off the lane's end, north of the first skeleton (2.46, -1.68) so his face turns to us
STRIKE = dict(off=(-0.03, -0.50, 0.10), pole=(-1, 0.3, -0.5), hand=(-80, 0, 0))   # the axe arm, chest space, as READY's; aim_axe sets the turn
STRIKE_OVER = 0.10                                       # metres above the skull the axe's edge is, mid strike
FOLD = 0.28                                              # the struck skeleton: this share of `rise` (held, to play backward)
KNOCK = 18.0                                             # degrees the struck skeleton is tipped back, about its feet, away from the blow
TUCK = dict(out=-0.10, up=-0.18)                         # tipped: his hips this far out of the neck (in, below 0), head and arms out at the mouth
LOOK_AT = (3.25, -2.85)                                  # the look at the die and at us: beside the die's right, far enough that his shrug clears it
WALK_CTRL = (3.30, -3.60)                                # his walk from the sack's neck to LOOK_AT bows right through here, round the die's front
APPROACH_CTRL = (3.36, -2.66)                            # (Run 3's approach, kept for its stills)
# Cleanup pass (2026-12-06): he shoves from the die's right flank, a little toward the camera, so the story camera sees
# him beside it, not behind it: his root SHOVE_REACH from the die's middle on the bearing SHOVE_BEARING (degrees, 0 = +X),
# facing it, stepping SHOVE_STEP in with the heave so his palms meet its face at the shove's contact frame (staged
# outside Blender on clean_dump's numbers, then checked on the baked clip as the page poses it: palms within a few
# millimetres of its face at the contact frame, his head 12 cm clear, nothing of him behind it).
SHOVE_REACH = 1.212
SHOVE_BEARING = -15.0
SHOVE_STEP = 0.10
TURN_TO_DIE = (12.085, 12.195)                           # u over which he turns from us to the die (75 degrees: through the shrug, his steps and the
TURN_FAST = 12.0                                         # shove's set), at up to this many degrees a sample (7.5 elsewhere)
# Run 3, the real die, routed outside Blender (die_dump, then a search over runs of tips, turns and spots on its numbers):
# the die lands in the open ground right of the path, 0.9 m up from the sack's neck, and he shoves it from its right; six
# tips carry it left between the fighter and the sack (empty while he is out) to rest left of the old spot, the 20 up.
DIE_SPOT = (2.075, -3.0)                                 # the throw's rest (DIE stays the old spot: the land's trees and clear zones keep to it)
ROLL = dict(seq=(1, 1, 0, 2, 0, 0), turn=33.0)          # each tip's edge of the face on the turf (die_plan's numbering); the roll's start turn, degrees
REST_TURN = 25.2                                         # the throw's rest turn (cleanup pass): its 1 upright on the story camera's frame. No run of
TWIST = 0.35                                             # tips from it brings the 20 within 4 degrees too, so the die turns from REST_TURN to the
                                                         # roll's turn about its own vertical while the shove rocks it (this share of the first tip)
THROW_HITS = ((0.45, 0.92), (0.70, 0.97), (0.87, 0.99))  # (seconds, share of the way): the first touch past the sack, two short bounces
ROLL_CLEAR = (                                           # the island's pieces under the roll, the bounces and his steps round the die (they shrink away
    ("bush", 2.6, -3.9), ("bush", 3.3, -2.3), ("flowers", 2.363, -2.966), ("flowers", 2.467, -3.12), ("flowers", 2.654, -2.637),   # with the
    ("flowers", 2.732, -2.861), ("flowers", 2.783, -3.252), ("grass", 1.806, -2.765), ("grass", 2.024, -2.536), ("grass", 2.141, -2.882),   # land's
    ("grass", 2.196, -2.554), ("grass", 2.35, -2.671), ("grass", 2.499, -3.105), ("grass", 2.579, -3.057), ("grass", 2.786, -2.826),   # growth;
    ("grass", 2.901, -2.734),                            # he walks through grass, so only the bushes and flowers on his steps go;
    ("rock_medium", 3.5, -3.3))                          # and the rock right of the die, so he can stand clear of it for his shrug)
STRIKE_ROOT = (1.424, -1.497)                            # the fighter's root at the blow and his yaw: the baked blow's lower bit then lies on the struck
STRIKE_YAW = 60.7                                        # skull's upper front (0.02 m off it), its flat turned to the camera (routed on strike_dump's numbers)
WHERE = dict(screen=12.6)
_R1 = {}


def yaw_to(a, b):
    """The yaw that faces from a to b (0 faces -Y, 90 faces +X)."""
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))


def story_pose(u):
    """The camera at u along table.json's track."""
    import json
    import kit
    if "cam" not in _R1:
        with open(os.path.join(kit.OUT, "kit", "table.json")) as fh:
            _R1["cam"] = json.load(fh)["camera"]
    cam = _R1["cam"]
    i = (u - FIRST) * 100
    k = min(max(int(i), 0), len(cam["d"]) - 2)
    f = min(max(i - k, 0.0), 1.0)
    v = lambda arr: arr[k] + (arr[k + 1] - arr[k]) * f   # noqa: E731
    return dict(look=tuple(v(cam["look"][a]) for a in "xyz"), d=v(cam["d"]), el=math.radians(v(cam["el"])), az=math.radians(v(cam["az"])))


def stepping(who):
    """Mid step at a walk: the left foot forward, heel down; the right pushing off behind."""
    c = loose(who)
    c["hip"] = Vector(c["hip"]) + Vector((0, -0.02, -0.03))
    c["foot_l"] = dict(c["foot_l"], off=Vector((0.07, -0.20, 0.0)), pitch=-10.0)
    c["foot_r"] = dict(c["foot_r"], off=Vector((-0.07, 0.20, 0.06)), pitch=25.0, toe=15.0)
    c["head"] = add(c["head"], (4, 0, -18))              # his eyes on the ground ahead, turned toward the camera
    return c


def dismay(who):
    """At the 1: shoulders down, the head down at the die; the monk's free hand to his head."""
    c = loose(who)
    c["chest"], c["head"] = add(c["chest"], (6, 0, 0)), add(c["head"], (14, 0, 0))
    if who == "monk":
        c["arm_r"] = {"off": Vector((-0.08, -0.16, 0.30)), "pole": Vector((-1, 0.2, -0.3)), "hand": (0, 0, 0)}
    return c


def striking():
    """Mid strike: lunging on the left foot, chest over it, both hands on the haft, the axe down onto the skull."""
    c = full_controls(loose("fighter"))
    c["hip"] = c["hip"] + Vector((0, -0.06, -0.08))
    c["hip_rot"] = (10, 0, 0)
    c["spine"], c["chest"], c["head"] = add(c["spine"], (6, 0, 0)), add(c["chest"], (10, 0, 0)), add(c["head"], (-12, 0, 0))
    c["foot_l"].update(off=Vector((0.09, -0.30, 0.0)), pitch=-6.0)
    c["foot_r"].update(off=Vector((-0.08, 0.28, 0.05)), pitch=30.0, toe=20.0)
    c["arm_r"].update(off=Vector(STRIKE["off"]), pole=Vector(STRIKE["pole"]), hand=STRIKE["hand"])
    return c


def peeking():
    """Over a card's edge: chin on his hands, the hands over the edge, looking at us."""
    c = ga().stand()
    c["head"] = add(c["head"], (-6, 0, 0))
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.10, -0.40, 0.04)), "pole": Vector((side * 1.0, 0.0, -1.0)), "hand": (60, 0, 0)}
    return c


def tucking():
    """Tipped: lying in the sack's neck, legs and hips in, propped on his forearms on the turf, chest up, looking round
    at us (his own +Y is up while he lies prone, as in `diving`)."""
    c = diving()
    c["spine"], c["chest"], c["head"] = (-14, 0, 0), (-22, 0, 0), (-30, 0, -40)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.14, -0.30, 0.12)), "pole": Vector((side * 0.6, 0.4, -0.4)), "hand": (0, 0, 0)}
    return c


def aim_axe(tab, c, target):
    """Turn the axe hand (and raise the arm a little) until the axe's head comes nearest `target` (world): a search
    over the hand's turn, solved without drawing. Sets c's arm_r and returns the miss in metres."""
    rig = tab.party["fighter"][1]
    body = ga().Body(rig)
    inv = rig.matrix_world.inverted()
    haft = next(o for o in rig.children_recursive if o.type == "MESH" and o.name.startswith("pl_axe_haft"))
    pts = [inv @ (haft.matrix_world @ v.co) for v in haft.data.vertices]
    a, b = max(((p, q) for p in pts for q in pts), key=lambda pq: (pq[0] - pq[1]).length)
    hand = rig.pose.bones["hand.r"].matrix
    butt, end = (a, b) if (a - hand.translation).length < (b - hand.translation).length else (b, a)
    end_h = hand.inverted() @ (end + (end - butt).normalized() * 0.05)
    want = inv @ Vector(target)
    best = (9e9, None)
    arm = c["arm_r"]
    for oy in (-0.35, -0.50):                            # bounded: 2 x 4 x 18 x 3 x 3 solves (the last aims sat in this range)
        for oz in (0.0, 0.15, 0.30, 0.45):
            for hp in range(-180, 180, 20):
                for hr in (-30, 0, 30):
                    for hy in (0, 30, 60):
                        arm.update(off=Vector((STRIKE["off"][0], oy, oz)), hand=(hp, hr, hy))
                        p = body.solve(c)
                        miss = (p["hand.r"] @ end_h - want).length
                        if miss < best[0]:
                            best = (miss, (oy, oz, hp, hr, hy))
    oy, oz, hp, hr, hy = best[1]
    arm.update(off=Vector((STRIKE["off"][0], oy, oz)), hand=(hp, hr, hy))
    print("AXE aimed: arm", (oy, oz), "hand", (hp, hr, hy), "miss", round(best[0] * rig.matrix_world.to_scale().x, 3), "m")
    return best[0]


def two_handed(tab, c):
    """The fighter posed by c with his left hand on the haft (party_solve's hold), his stand kept."""
    rig = tab.party["fighter"][1]
    body = ga().Body(rig)
    p = party_solve(body, "fighter", "run", c, 0.0, haft_hold(rig))
    for bone in p:
        if bone == "root":
            continue
        loc, q, _ = body.basis(p, bone).decompose()
        pb = rig.pose.bones[bone]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q
        if bone == "hips":
            pb.location = loc
    bpy.context.view_layer.update()


def sack_keyed(tab):
    """The sack as the keyed arrival leaves it (encounters_chip.LAND, its `full` shape key on); returns its neck."""
    tab.sack.matrix_world = ec.empty_sack()
    neck = []
    for c in tab.sack.instance_collection.all_objects:
        if c.type != "MESH":
            continue
        kb = c.data.shape_keys.key_blocks.get("full") if c.data.shape_keys else None
        if kb is not None:
            kb.value = 1.0
        if c.name.startswith(("sack_neck", "sack_tie")):
            neck += [tab.sack.matrix_world @ c.matrix_world @ d.co for d in (kb.data if kb is not None else c.data.vertices)]
    bpy.context.view_layer.update()
    return sum(neck, Vector()) / len(neck)


def die_turn(n):
    """The turn that brings face n of the kit d20 up (its own numbering: face i carries (7 i mod 20) + 1, 20 up as
    built), and the way its numeral's top then points, both in the die's own space. From the icosahedron's numbers
    alone, as world_assets.die builds it."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bm.faces.ensure_lookup_table()
    nrm = [f.normal.copy() for f in bm.faces]
    bm.free()
    settle = nrm[17].rotation_difference(Vector((0, 0, 1)))
    face = next(i for i in range(20) if (i * 7) % 20 + 1 == n)
    up = settle @ (nrm[face].to_track_quat("Z", "Y") @ Vector((0, 1, 0)))
    q = (settle @ nrm[face]).rotation_difference(Vector((0, 0, 1)))
    return q, q @ up


def die_facing(n, f):
    """The die resting on a face with face n on the upper face turned to the camera (looking along f): from the push's
    40 degrees the top face is foreshortened to a sliver, while a face beside the top (its normal 48 degrees up) is seen
    nearly square on. Of the three faces that could be on top, the one that leaves n's numeral most upright on screen."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bm.faces.ensure_lookup_table()
    nrm = [f_.normal.copy() for f_ in bm.faces]
    bm.free()
    settle = nrm[17].rotation_difference(Vector((0, 0, 1)))
    nrm_s = [settle @ v for v in nrm]
    i = next(i for i in range(20) if (i * 7) % 20 + 1 == n)
    up_i = settle @ (nrm[i].to_track_quat("Z", "Y") @ Vector((0, 1, 0)))
    toward = Vector((-f.x, -f.y, 0)).normalized()        # from the die toward the camera, level
    best = None
    for t, nt in enumerate(nrm_s):                       # bounded: twenty faces; the three beside face i qualify
        if abs(math.degrees(nt.angle(nrm_s[i])) - 41.8) > 2.0:
            continue
        q = nt.rotation_difference(Vector((0, 0, 1)))
        ni = q @ nrm_s[i]
        yaw = math.atan2(toward.y, toward.x) - math.atan2(ni.y, ni.x)
        r = Matrix.Rotation(yaw, 3, "Z") @ q.to_matrix()
        score = (r @ up_i).z                             # the numeral's top up the screen
        if best is None or score > best[0]:
            best = (score, r)
    return best[1].to_4x4()


def die_pose(tab, at, n=None, turn=None, height=None):
    """The die (DIE_R across its corners) with face n up and its numeral reading upright from the camera, resting on
    the turf at `at`; or, with `turn` (degrees) and `height`, tumbling in the air. No mesh is read."""
    tab.die.hide_render = tab.die.hide_viewport = False
    k = DIE_R / DIE_SPAN[0]
    mid = Vector((0, 0, DIE_SPAN[1]))
    x, y = at
    if n is not None:
        rot = die_facing(n, tab.cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        z = ground(x, y) + DIE_SPAN[1] * k - 0.02
    else:
        rot = Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()
        z = ground(x, y) + height
    tab.die.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Scale(k, 4) @ rot @ Matrix.Translation(-mid)
    bpy.context.view_layer.update()


def throw_spot(tab):
    """Where the thrown die hangs at u 11.5: on the camera's ray through THROW's screen point, THROW's height above the
    turf there (two passes, the turf being nearly level)."""
    cam = tab.cam
    sx, sy = THROW["screen"]
    th = math.tan(16 * DEG)
    aspect = tab.scene.render.resolution_x / tab.scene.render.resolution_y
    d = (cam.matrix_world.to_3x3() @ Vector(((sx - 0.5) * 2 * th * aspect, (sy - 0.5) * 2 * th, -1.0))).normalized()
    o = cam.matrix_world.translation
    h = 0.0
    for _ in range(2):                                   # bounded: two passes
        t = (h + THROW["height"] - o.z) / d.z
        p = o + d * t
        h = ground(p.x, p.y)
    return (p.x, p.y)


def grey_on(tab):
    """Every material but his and the die's swapped for one flat grey, and the fire's light out; returns what to put
    back."""
    keep = {o.data for o in tab.at.children_recursive if o.type == "MESH"} | {c.data for c in tab.die.instance_collection.all_objects if c.type == "MESH"}
    g = bpy.data.materials.get("freeze_grey")
    if g is None:
        g = bpy.data.materials.new("freeze_grey")
        g.use_nodes = True
        b = g.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.56, 0.56, 0.55, 1)
        b.inputs["Roughness"].default_value = 1.0
    saved = []
    for me in bpy.data.meshes:
        if me in keep or not me.users:
            continue
        saved.append((me, list(me.materials)))
        for i in range(len(me.materials)):
            me.materials[i] = g
    slots = []
    for o in bpy.data.objects:
        if o.data in keep:
            continue
        for s in o.material_slots:
            if s.link == "OBJECT":
                slots.append((s, s.material))
                s.material = g
    lights = []
    for o in bpy.data.objects:                           # the fire's lamp (inside the campfire's collection): its flicker is keyed, so park that too
        if o.type == "LIGHT" and o.name.startswith("fire"):
            ad = o.data.animation_data
            lights.append((o, o.data.energy, ad.action if ad else None, o.hide_render))
            if ad:
                ad.action = None
            o.data.energy, o.hide_render = 0.0, True
    print("GREY fire lights out:", [o.name for o, *_ in lights])
    return saved, slots, lights


def grey_off(back):
    saved, slots, lights = back
    for me, mats in saved:
        for i, m in enumerate(mats):
            me.materials[i] = m
    for s, m in slots:
        s.material = m
    for o, e, act, hid in lights:
        o.data.energy, o.hide_render = e, hid
        if act is not None:
            o.data.animation_data.action = act


def soles():
    """Each figure's handle above the turf under its feet, as the keyed arrival has it (table.json)."""
    import json
    import kit
    if "sole" not in _R1:
        with open(os.path.join(kit.OUT, "kit", "table.json")) as fh:
            _R1["sole"] = {w: v["sole"] for w, v in json.load(fh)["table"]["party"].items()}
    return _R1["sole"]


def stand2(tab, who, x, y, yaw, c):
    """A figure at FULL size at (x, y), turned yaw, posed c, standing on the turf by its keyed sole offset (no skin read)."""
    import party_lp
    top, rig, s0 = tab.party[who]
    tab.show(who, True)
    top.location = (x, y, turf_under(Vector((x, y, 0)), yaw) + soles()[who])
    top.rotation_euler, top.scale = (0, 0, math.radians(yaw)), (s0 * FULL,) * 3
    party_lp.pose(rig, c)


def looking_up(who, at, spot):
    """Following the thrown die: the head up toward it (it is about two metres up), the chest with it."""
    c = loose(who)
    c["chest"], c["head"] = add(c["chest"], (-4, 0, 0)), add(c["head"], (-24, 0, 0))
    return c


def skull_of(rig):
    """The top of a skeleton's skull, from its head bone (no skin read)."""
    pb = next(b for b in rig.pose.bones if "head" in b.name.lower())
    return rig.matrix_world @ (pb.tail + (pb.tail - pb.head) * 0.4)


def stage_run1(tab, name):
    """Everyone as Run 1's still `name` has them (from u 10.9), the camera on the story track (or the screen's framing)."""
    u = RUN1.get(name, WHERE.get(name, 12.6))
    tab.aim(story_pose(u))
    mouth = sack_keyed(tab)
    tab.skeletons(True)
    tab.show_him(False)
    die = DIE[:2]
    if name == "steps":
        tab.die.hide_render = tab.die.hide_viewport = True
    elif name == "throw":
        air = throw_spot(tab)
        die_pose(tab, air, turn=THROW["turn"], height=THROW["height"])
    else:
        die_pose(tab, die, n=1 if name in ("landed", "look") else 20)
    (ax, ay), (bx, by) = LEAD_STEPS
    lane_end = (bx, by)
    skel1 = tuple(tab.skel_home[0].translation)[:2]
    if name == "steps":
        at = (ax + (bx - ax) * STEPPED, ay + (by - ay) * STEPPED)
        lead = (*at, yaw_to(at, lane_end) - 14.0, stepping("fighter"))     # a little toward us, his head more (stepping)
    elif name in ("crit", "screen"):
        lead = (*STRIKE_AT, yaw_to(STRIKE_AT, skel1), striking())
    elif name == "throw":
        lead = (*lane_end, yaw_to(lane_end, air), looking_up("fighter", lane_end, air))
    else:
        lead = (*lane_end, yaw_to(lane_end, die), dismay("fighter"))
    if name in ("crit", "screen"):                       # the first skeleton folds back toward its bundle, knocked back from the blow
        top, rig = tab.st.skel[0]
        tab.st.pose_skel(rig, {"rise": (1.0, FOLD * skeleton_lp.SK_CLIPS["rise"][1] / skeleton_lp.FPS)})
        foot = top.matrix_world.translation.copy()
        away = Vector((foot.x - STRIKE_AT[0], foot.y - STRIKE_AT[1], 0)).normalized()
        top.matrix_world = Matrix.Translation(foot) @ Matrix.Rotation(math.radians(KNOCK), 4, Vector((0, 0, 1)).cross(away)) @ Matrix.Translation(-foot) @ top.matrix_world
        bpy.context.view_layer.update()
    stand2(tab, "fighter", *lead)
    if name in ("crit", "screen"):
        sk = skull_of(tab.st.skel[0][1])
        near = Vector((STRIKE_AT[0] - sk.x, STRIKE_AT[1] - sk.y - 0.25, 0)).normalized()     # the near top of the skull, on his side and ours
        aim_axe(tab, lead[3], sk + near * 0.0 + Vector((0, 0, STRIKE_OVER)))
        two_handed(tab, lead[3])
    for who in RUN_ORDER[1:]:
        x, y, yaw = GROUP[who]
        if name == "steps":
            stand2(tab, who, x, y, yaw_to((x, y), lead[:2]), loose(who))
        elif name in ("crit", "screen"):
            stand2(tab, who, x, y, yaw_to((x, y), skel1), loose(who))
        elif name == "throw":
            stand2(tab, who, x, y, yaw_to((x, y), air), looking_up(who, (x, y), air))
        else:
            stand2(tab, who, x, y, yaw_to((x, y), die), dismay(who))
    if name == "look":
        tab.show_him(True)
        tab.place(LOOK_AT, FREEZE["yaw"])
        skeleton_lp.pose(tab.rig, looking_at_us(FREEZE["head"]))
    elif name == "tipped":
        tab.show_him(True)
        d = Vector((*NECK_TO, 0)).normalized()
        tab.place((0, 0), math.degrees(math.atan2(d.x, -d.y)) - 55.0, DIVE["pitch"])     # his head out of the neck, turned toward us
        skeleton_lp.pose(tab.rig, tucking())
        hips = tab.rig.matrix_world @ tab.rig.pose.bones["hips"].head
        tab.at.location += mouth + d * TUCK["out"] + Vector((0, 0, TUCK["up"])) - hips
    bpy.context.view_layer.update()
    gap = math.dist(lead[:2], skel1)
    print("ROOM", name, "fighter to the first skeleton", round(gap, 2), "m between middles, about", round(gap - 0.62, 2), "m clear (0.31 m a body, estimated);",
          "die to sack", round(math.dist(die, ec.LAND), 2), "m between middles, radius", DIE_R)


def screen_pose(tab, aspect=1.6):
    """camera.ts's screen framing: 52 degrees up, az 0, the island's rim fitted to 80 % of the frame's width or 70 % of
    its height, its middle at 56 % down."""
    import camp
    from bpy_extras.object_utils import world_to_camera_view as w2c
    rim = [Vector((math.cos(a) * camp.edge(a), math.sin(a) * camp.edge(a), 0.0)) for a in (k / 48 * TAU for k in range(48))]
    p = dict(look=(0.0, 0.0, 0.0), d=20.0, el=52 * DEG, az=0.0)
    view_h = 2 * math.tan(16 * DEG)
    for _ in range(10):                                  # bounded: ten fits, as frameIsland
        for _k in range(2):
            tab.aim(p)
            sp = [w2c(tab.scene, tab.cam, q) for q in rim]
            x0, x1, y0, y1 = min(s.x for s in sp), max(s.x for s in sp), 1 - max(s.y for s in sp), 1 - min(s.y for s in sp)
            if _k == 0:
                p["d"] *= max((x1 - x0) / 0.8, (y1 - y0) / 0.7)
        ex, ey = (x0 + x1) / 2 - 0.5, (y0 + y1) / 2 - 0.56
        right = tab.cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        look = Vector(p["look"]) + right * ex * view_h * p["d"] * aspect
        look.z -= ey * view_h * p["d"] / math.cos(p["el"])
        p["look"] = tuple(look)
    tab.aim(p)
    return p


def render_to(folder, name, size=None, jpeg_wide=None):
    """Render the scene camera to folder/name.png (at size, if given), and a small JPEG beside it if asked."""
    r = tab_scene().render
    keep = (r.resolution_x, r.resolution_y)
    if size:
        r.resolution_x, r.resolution_y = size
    os.makedirs(folder, exist_ok=True)
    chips.render(0, folder=folder, name=name + ".png", jpeg=False)
    r.resolution_x, r.resolution_y = keep
    png = os.path.join(folder, name + ".png")
    if jpeg_wide:
        chips.small(png, wide=jpeg_wide)
        print("JPEG", png[:-4] + "_small.jpg")
    return png


def tab_scene():
    return bpy.context.scene


def peek(tab):
    """His head and hands over a card's edge, on a clear background: out/look/room/peek_head.png, and where the edge
    lies in it (out/work/room/peek.json)."""
    import json
    import kit
    from bpy_extras.object_utils import world_to_camera_view as w2c
    scene = tab.scene
    mine = {tab.at} | set(tab.at.children_recursive)
    hidden = [(o, o.hide_render) for o in scene.objects if o not in mine and o.type not in ("LIGHT", "CAMERA")]
    for o, _ in hidden:
        o.hide_render = True
    tab.show_him(True)
    tab.place(FREEZE["at"], 0.0)
    skeleton_lp.pose(tab.rig, peeking())
    rig = tab.rig
    head = rig.matrix_world @ rig.pose.bones["head"].head
    hands = [rig.matrix_world @ rig.pose.bones[f"hand.{s}"].tail for s in "lr"]
    edge_z = min(h.z for h in hands) - 0.015
    below = [p for p in el.skin_of(rig) if p.z < edge_z - 0.03 and min((p - h).length for h in hands) > 0.10]
    front = min(p.y for p in below) - 0.01                # just in front of all of him below the edge
    me = bpy.data.meshes.new("peek_card")
    me.from_pydata([(head.x - 0.6, front, edge_z - 0.8), (head.x + 0.6, front, edge_z - 0.8), (head.x + 0.6, front, edge_z), (head.x - 0.6, front, edge_z)], [], [(0, 1, 2, 3)])
    card = bpy.data.objects.new("peek_card", me)
    hold = bpy.data.materials.get("peek_holdout") or bpy.data.materials.new("peek_holdout")
    hold.use_nodes = True
    nt = hold.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], out.inputs["Surface"])
    me.materials.append(hold)
    scene.collection.objects.link(card)
    cam = tab.cam
    keep_m, keep_t, keep_c = cam.matrix_world.copy(), scene.render.film_transparent, scene.render.image_settings.color_mode
    keep_comp = scene.render.use_compositing
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_compositing = False                 # the island's haze pass paints the page over the clear background
    aim = Vector((head.x, head.y, (head.z + edge_z) / 2 + 0.06))
    cam.location = aim + Vector((0, -1.55, 0.0))
    kit.look_at(cam, aim)
    scene.render.film_transparent = True
    bpy.context.view_layer.update()
    e = w2c(scene, cam, Vector((head.x, front, edge_z)))
    hx = [w2c(scene, cam, h).x for h in hands]
    look, work = os.path.join(kit.OUT, "look", "room"), os.path.join(kit.OUT, "work", "room")
    os.makedirs(work, exist_ok=True)
    rims = []                                            # Beat 5's sprite: a cool rim from behind and above parts the dark hood from a dimmed page
    for name, at, power, col in (("peek_rim", head + Vector((0.35, 0.9, 0.9)), 70.0, (0.80, 0.88, 1.0)), ("peek_fill", head + Vector((-0.6, -1.2, 0.3)), 12.0, (1.0, 0.92, 0.82))):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = power, 0.8, col
        lo = bpy.data.objects.new(name, ld)
        lo.location = at
        scene.collection.objects.link(lo)
        kit.look_at(lo, head)
        rims.append(lo)
    bpy.context.view_layer.update()
    png = render_to(os.path.join(kit.OUT, "kit"), "peek_head@2x", size=(1024, 1024))
    img = bpy.data.images.load(png, check_existing=False)
    img.scale(512, 512)
    img.filepath_raw = os.path.join(kit.OUT, "kit", "peek_head.png")
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    for lo in rims:
        ld = lo.data
        bpy.data.objects.remove(lo, do_unlink=True)
        bpy.data.lights.remove(ld)
    with open(os.path.join(work, "peek.json"), "w") as fh:
        json.dump(dict(edge_down=round(1 - e.y, 4), hands_x=[round(v, 4) for v in hx], size=[1024, 1024]), fh)
    print("PEEK edge at", round(1 - e.y, 3), "of the height from the top; hands at x", [round(v, 3) for v in hx])
    bpy.data.objects.remove(card, do_unlink=True)
    bpy.data.meshes.remove(me)
    cam.matrix_world = keep_m
    scene.render.film_transparent = keep_t
    scene.render.image_settings.color_mode = keep_c
    scene.render.use_compositing = keep_comp
    for o, h in hidden:
        o.hide_render = h
    bpy.context.view_layer.update()


def smooth01(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Land:
    """The island growing: its outline (camp.edge) scaled out by s(u), and everything inside built by the island's own
    rules (world_assets.island): the top as rings of SEG round with the same jitter, the turf height ground(), the
    colours of its `soil` (two greens by the same noise, worn to earth where camp.dirt says, here with the path run on
    toward the camera), the same facet pass; at the moving rim the same lip, rock side, boulders and hanging grass. The
    old island's own top and rim pieces are hidden, so no line is left where its rim was. Its dressing on the uncovered
    ground follows camp_layout's rules (grass where it is not trodden, flowers in clusters, bushes, mushrooms, rocks,
    the odd tree), thinning with the distance past today's rim, each popping up as the rim passes it."""

    def __init__(self, tab):
        self.tab = tab
        self.parts, self.pieces = [], []
        self.tris = 0

    # the outline and the ground
    @staticmethod
    def edge(a):
        import camp
        return camp.edge(a)

    def s(self, u):
        g0, g1 = GROW["span"]
        return 1.0 + (GROW["scale"] - 1.0) * smooth01((u - g0) / (g1 - g0)) ** GROW["power"] if u > g0 else 1.0

    front = s                                            # run1's name for it: the outline's scale at u

    @staticmethod
    def dirt(x, y):
        import camp
        a, b = Vector(camp.PATH[0]), Vector(PATH_ON)
        p = Vector((x, y))
        t = min(max((p - a).dot(b - a) / (b - a).length_squared, 0.0), 1.0)
        on = camp.fade(1.2, 0.45, (p - (a + (b - a) * t)).length)
        return max(camp.dirt(x, y), on)

    def soil(self, sc):
        """world_assets.island's soil, in metres, its lip beyond the scaled rim."""
        import world_assets as wa
        from mathutils import noise
        C = wa.C

        def fn(c, n):
            x, y = c.x, c.y
            if math.hypot(x, y) > self.edge(math.atan2(y, x)) * sc + 0.03:
                return wa.ramp((c.z - wa.ground(x, y) + 0.5) / 0.5, C["lip_lo"], C["lip"], C["lip"])
            d = self.dirt(x, y)
            grass = wa.ramp(0.5 + 0.9 * noise.noise(Vector((x * 0.55, y * 0.55, 2.0))), C["meadow"], C["meadow_hi"])
            t = min(1.0, max(0.0, (d - 0.30) / 0.30))
            return tuple(a + (b - a) * t * t * (3 - 2 * t) for a, b in zip(grass, wa.ramp(d, C["path_lo"], C["path"], C["path"])))
        return fn

    # building
    def clear(self):
        for o in [o for o in bpy.data.objects if o.name.startswith("land_")]:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and not me.users:
                bpy.data.meshes.remove(me)
        self.parts, self.pieces, self.tris = [], [], 0

    def old_island(self, show):
        """The island's own top, rock, boulders and hanging grass: hidden while the grown one stands in for them."""
        for o in self.tab.scene.objects:
            c = o.instance_collection
            if o.instance_type == "COLLECTION" and c is not None and c.name.startswith("island"):
                for p in c.all_objects:
                    if p.type == "MESH" and not p.name.startswith("edge_stones"):
                        p.hide_render = p.hide_viewport = not show

    def build(self, u):
        import bmesh
        import camp
        import random
        import world_assets as wa
        self.clear()
        sc = self.s(u)
        rng = random.Random(8)
        g = wa.ground
        angles = [k / SEG * math.tau for k in range(SEG)]
        rings = [f for f in TOP_RINGS if f < sc - 0.02] + [sc]
        bm = bmesh.new()
        centre = bm.verts.new((0, 0, g(0, 0)))
        rows = []
        for f in rings:                                  # bounded: the rings
            last = f == rings[-1]
            row = []
            for a in angles:
                aa = a + (0.0 if last else rng.uniform(-0.3, 0.3) * math.tau / SEG)
                r = self.edge(aa) * f * (1.0 if last else rng.uniform(0.96, 1.04))
                x, y = math.cos(aa) * r, math.sin(aa) * r
                row.append(bm.verts.new((x, y, g(x, y))))
            rows.append(row)
        for k in range(SEG):
            bm.faces.new((centre, rows[0][k], rows[0][(k + 1) % SEG]))
        for i, (inner, outer) in enumerate(zip(rows, rows[1:])):
            for k in range(SEG):
                j = (k + 1) % SEG
                for tri in (((inner[k], outer[k], outer[j]), (inner[k], outer[j], inner[j])) if (k + i) % 2 else ((inner[k], outer[k], inner[j]), (inner[j], outer[k], outer[j]))):
                    bm.faces.new(tri)
        lip = []
        for dr, dz, scallop in ((0.17, -0.03, 0.0), (0.26, -0.30, 0.22), (-0.02, -0.48, 0.0)):    # the island's lp lip: out, down in scallops, tucked under
            row = []
            for k, a in enumerate(angles):
                e = self.edge(a) * sc
                r = e + dr + (0.05 if k % 2 and scallop else 0.0)
                row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, g(math.cos(a) * e, math.sin(a) * e) + dz - scallop * (k % 2))))
            lip.append(row)
        for upper, lower in zip([rows[-1]] + lip, lip):
            for k in range(SEG):
                bm.faces.new((upper[k], lower[k], lower[(k + 1) % SEG], upper[(k + 1) % SEG]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        top = camp.mesh_object("land_top", bm, None)
        wa.tint(top, self.soil(sc))
        parts = [top]
        # the rock side under the rim: the island's rows, kept the same depth under the lip however far out the rim is
        m = 22
        bearings = [k / m * math.tau for k in range(m)]
        rock = bmesh.new()
        prev, cut = None, []
        for depth, f in ((-0.24, 1.0), (-0.9, 0.99), (-1.6, 0.93), (-2.3, 0.80), (-2.9, 0.58), (-3.3, 0.30)):
            row = []
            for a in bearings:
                e = self.edge(a)
                jit = 1.0 if depth > -0.3 else rng.uniform(0.84, 1.13)
                r = e * sc - e * (1 - f * jit) - 0.05
                aa = a if depth > -0.3 else a + rng.uniform(-0.25, 0.25) * math.tau / m
                row.append(rock.verts.new((math.cos(aa) * r, math.sin(aa) * r, depth + (0.0 if depth > -0.3 else rng.uniform(-0.16, 0.16)))))
            if prev:
                for k in range(m):
                    j = (k + 1) % m
                    for tri in ((prev[k], row[k], row[j]), (prev[k], row[j], prev[j])) if k % 2 else ((prev[k], row[k], prev[j]), (prev[j], row[k], row[j])):
                        rock.faces.new(tri)
            prev = row
        rock.faces.new(prev[::-1])                       # closed underneath (the island's point is far below at this size)
        bmesh.ops.recalc_face_normals(rock, faces=rock.faces[:])
        crag = camp.mesh_object("land_crag", rock, None)

        def cliff(c, n, keys=("cliff_lo", "cliff", "cliff_hi")):
            return wa.ramp(max(0.0, (c.z + 3.5) / 3.3) ** 1.5 + 0.10 * n.z, *(wa.C[k] for k in keys))

        def grey(c, n):
            return cliff(c, n, ("stone_lo", "stone_lo", "stone"))
        wa.tint(crag, cliff)
        parts.append(crag)
        for depth, f, count, size in ((-0.85, 1.0, 12, 1.0), (-1.7, 0.92, 10, 1.0), (-2.5, 0.72, 7, 0.95)):   # boulders break the side up
            n = count
            for k in range(n):
                a = (k + rng.uniform(0.2, 0.8)) / n * math.tau
                e = self.edge(a)
                r = e * sc - e * (1 - f) - 0.1
                b = wa.hull("land_boulder", (math.cos(a) * r, math.sin(a) * r, depth + rng.uniform(-0.15, 0.15)), size * rng.uniform(0.75, 1.15) * 0.62, points=12)
                wa.tint(b, grey if rng.random() < 0.3 else cliff)
                parts.append(b)
        fringe = bmesh.new()                             # grass hangs off the lip
        for _ in range(120):
            a = rng.random() * math.tau
            e = self.edge(a) * sc
            foot = Vector((math.cos(a) * (e + rng.uniform(0.10, 0.22)), math.sin(a) * (e + rng.uniform(0.10, 0.22)),
                           g(math.cos(a) * e, math.sin(a) * e) - rng.uniform(0.24, 0.38)))
            wa.spike(fringe, foot, a + rng.uniform(-0.5, 0.5), -rng.uniform(0.25, 0.75) * 0.6, 0.08 / wa.UNIT, rng.uniform(0.10, 0.17) / wa.UNIT)
        bmesh.ops.recalc_face_normals(fringe, faces=fringe.faces[:])
        fr = camp.mesh_object("land_fringe", fringe, None)
        wa.leafy(fr, "leaf_lo", "lip_lo", "lip")
        parts.append(fr)
        wa.facet(parts, 5)
        self.parts = parts
        self.tris = sum(len(p.data.polygons) for p in parts)
        self.old_island(False)
        self.scatter(u, sc)
        self.trees(u, sc)
        self.prune()
        bpy.context.view_layer.update()

    def scatter(self, u, sc):
        """camp_layout's dressing on the uncovered ground (between today's rim and the scaled one): candidates drawn the
        same way every time (so every still has the same pieces), thinning past the rim; kept where the island would keep
        them, and none tall between the camera and the island."""
        import random
        import world_assets as wa
        rng = random.Random(2105)
        kinds = dict(grass=("grass__lp",), flowers=("flowers__lp",), bush=("bush__lp",), mushroom=("mushroom__a",),
                     rock=("rock_small__lp", "rock_medium__lp", "rock_large__lp"), tree=("pine__lp", "pine__lp", "hero_tree__lp"))
        scales = dict(grass=(0.7, 1.5), flowers=(0.9, 1.25), bush=(0.6, 1.05), mushroom=(0.85, 1.3), rock=(0.75, 1.1), tree=(0.8, 1.6))
        tall = ("bush", "tree", "rock")
        self.count = {}
        for kind, (n, fall) in SCATTER.items():          # bounded: the candidates
            for i in range(n):
                th = rng.uniform(0, math.tau)
                past = -fall / math.log(3.0) * math.log(1.0 - rng.random() * 0.999)     # a third as dense every `fall` metres
                if kind == "tree":
                    th = rng.uniform(math.radians(35), math.radians(145))               # the far side, behind the island's own trees
                    past = 5.0 + past
                e = self.edge(th)
                r = e + past
                x, y = math.cos(th) * r, math.sin(th) * r
                group = [(x, y)]
                if kind == "flowers":
                    group = [(x + rng.gauss(0, 0.4), y + rng.gauss(0, 0.4)) for _ in range(3)]
                col = bpy.data.collections.get(kinds[kind][i % len(kinds[kind])])
                yaw, s0 = rng.uniform(0, math.tau), rng.uniform(*scales[kind])
                keep = rng.random()
                for x, y in group:
                    rr, a = math.hypot(x, y), math.atan2(y, x)
                    rim = self.edge(a) * sc
                    if col is None or rr <= self.edge(a) + 0.05 or rr > rim - 0.15:
                        continue
                    if kind in ("grass", "flowers", "mushroom") and (self.dirt(x, y) > 0.25 or keep > (1 - self.dirt(x, y)) ** 2):
                        continue
                    if kind not in ("grass", "flowers", "mushroom") and self.dirt(x, y) > 0.4:
                        continue
                    if any(math.dist((x, y), c) < rad for c, rad in CLEAR) or (kind in tall and y < -2.0) or (y < -8.0 and abs(x) < 3.5):
                        continue
                    o = bpy.data.objects.new("land_" + kind, None)
                    o.instance_type, o.instance_collection = "COLLECTION", col
                    o.location = (x, y, wa.ground(x, y))
                    o.rotation_euler = (0, 0, yaw)
                    pop = smooth01((rim - rr) / 0.8)
                    o.scale = (s0 * max(pop, 0.02),) * 3
                    o.hide_render = o.hide_viewport = pop < 0.02
                    o["full"], o["pop"] = s0, [round((rr + 0.15) / self.edge(a), 4), round((rr + 0.95) / self.edge(a), 4)]
                    self.tab.scene.collection.objects.link(o)
                    self.pieces.append(o)
                    self.count[kind] = self.count.get(kind, 0) + 1

    # trees in frame, and nothing kept that no camera sees
    def poses(self):
        """The story camera's poses the land must dress (u 9.2 to 12.5) and the laptop's framing (u 13 on): (pose, aspect)."""
        if "frame_poses" not in _R1:
            keep = self.tab.cam.matrix_world.copy()
            r = self.tab.scene.render
            res = (r.resolution_x, r.resolution_y)
            r.resolution_x, r.resolution_y = 1280, 800
            scr = screen_pose(self.tab)
            r.resolution_x, r.resolution_y = res
            self.tab.cam.matrix_world = keep
            bpy.context.view_layer.update()
            _R1["frame_poses"] = [(story_pose(u), SIZE_ASPECT) for u in (9.2, 10.0, 10.9, 11.6, 12.5)] + [(scr, 1.6)]
            _R1["screen_pose"] = scr
        return _R1["frame_poses"]

    def trees(self, u, sc):
        """Pines and the odd broadleaf on the uncovered ground, placed where the story camera sees them at u 10 and at
        the push (11.6): along the top and the two sides of the frame, framing the clearing, clear of the party, the
        skeletons, the die, the sack, the fire and the die's throw down the middle of the frame."""
        import random
        import world_assets as wa
        rng = random.Random(77)
        p10, p116 = story_pose(10.0), story_pose(11.6)
        guard = [(*GROUP[w][:2], 0.9) for w in RUN_ORDER] + [(*tuple(m.translation)[:2], 0.9) for m in self.tab.skel_home] + \
                [(*DIE[:2], 0.9), (*ec.LAND, 0.6), (0.3, -0.5, 0.6), (*LEAD_STEPS[1], 0.9)]
        known = [(-2.0, 2.6), (3.3, 2.7), (-0.9, 4.25), (2.55, 4.05), (0.7, 4.1)]      # the island's own trees (camp_layout)
        picked = []
        cands = []
        for k in range(120):                             # bounded: every 3 degrees
            a = k / 120 * math.tau
            for past in (0.6, 1.4, 2.3, 3.3, 4.5, 6.0, 8.0, 10.5):
                cands.append((past + rng.uniform(-0.3, 0.3), a + rng.uniform(-0.02, 0.02)))
        cands.sort()
        for past, a in cands:
            if len(picked) >= 18:
                break
            r = self.edge(a) + past
            x, y = math.cos(a) * r, math.sin(a) * r
            if any(math.dist((x, y), q) < 1.6 for q in known + [p[:2] for p in picked]):
                continue
            hero = len(picked) % 3 == 2                  # every third a broadleaf: wide, so it is tested by its whole crown
            h, rc = (3.3, 1.5) if hero else (3.6, 1.0)
            ok, framed = True, 0
            zones = []
            for pose in (p10, p116):                     # in frame at one or both; where it is in frame, at the edges and clear of the action
                base, crown = project(pose, (x, y, wa.ground(x, y))), project(pose, (x, y, wa.ground(x, y) + h * 0.6))
                inside = crown is not None and 0.0 < crown[0] < 1.0 and 0.0 < crown[1] < 1.08
                side = inside and (crown[0] < 0.26 or crown[0] > 0.74)
                top = inside and crown[1] > 0.66 and not 0.36 < crown[0] < 0.64
                if inside and not (side or top):
                    ok = False
                    break
                zb = wa.ground(x, y)
                crown_pts = [project(pose, q) for q in ((x, y, zb), (x, y, zb + h), (x + rc, y, zb + 0.6 * h), (x - rc, y, zb + 0.6 * h), (x, y + rc, zb + 0.6 * h), (x, y - rc, zb + 0.6 * h))]
                crown_pts = [q for q in crown_pts if q is not None] or [(9.0, 9.0)]
                x0, x1 = min(q[0] for q in crown_pts) - 0.03, max(q[0] for q in crown_pts) + 0.03
                y0, y1 = min(q[1] for q in crown_pts) - 0.03, max(q[1] for q in crown_pts) + 0.03
                for gx, gy, gr in guard:                 # nothing of the action under its crown or trunk, from either camera
                    for gz in (0.3, 1.2):
                        g = project(pose, (gx, gy, wa.ground(gx, gy) + gz))
                        if g is not None and x0 < g[0] < x1 and y0 < g[1] < y1:
                            ok = False
                if inside:
                    framed += 1
                    zones.append("side" if side else "top")
            if ok and framed:
                picked.append((x, y, a, past, "hero" if hero else "pine"))
        cols = [bpy.data.collections.get(n) for n in ("pine__lp", "pine__lp", "hero_tree__lp")]
        for i, (x, y, a, past, zone) in enumerate(picked):
            col = cols[2 if zone == "hero" else 0]
            rim = self.edge(a) * sc
            rr = math.hypot(x, y)
            if col is None or rr > rim - 0.15:
                continue
            o = bpy.data.objects.new("land_tree", None)
            o.instance_type, o.instance_collection = "COLLECTION", col
            o.location, o.rotation_euler = (x, y, wa.ground(x, y)), (0, 0, rng.uniform(0, math.tau))
            s0 = rng.uniform(1.1, 1.6) if col.name.startswith("pine") else rng.uniform(0.9, 1.15)
            pop = smooth01((rim - rr) / 0.8)
            o.scale = (s0 * max(pop, 0.02),) * 3
            o.hide_render = o.hide_viewport = pop < 0.02
            o["full"], o["pop"] = s0, [round((rr + 0.15) / self.edge(a), 4), round((rr + 0.95) / self.edge(a), 4)]
            self.tab.scene.collection.objects.link(o)
            self.pieces.append(o)
            self.count["tree"] = self.count.get("tree", 0) + 1
        seen = {}
        for name, pose in (("u10", p10), ("u11.6", p116)):
            seen[name] = sum(1 for o in self.pieces if o.name.startswith("land_tree") and not o.hide_render and
                             (lambda c: c is not None and 0 < c[0] < 1 and 0 < c[1] < 1)(project(pose, tuple(o.location) and (o.location.x, o.location.y, o.location.z + 2.0))))
        print("TREES placed", len(picked), "in frame (crown) at", seen)

    def prune(self):
        """Drop every piece no camera from u 9.2 to 13 can see (its foot and a point above it both out of every frame)."""
        gone = 0
        for o in list(self.pieces):
            h = 3.0 if o.name.startswith("land_tree") else 0.6
            seen = False
            for pose, aspect in self.poses():
                for z in (0.0, h):
                    c = project(pose, (o.location.x, o.location.y, o.location.z + z), aspect)
                    if c is not None and -0.08 < c[0] < 1.08 and -0.08 < c[1] < 1.08:
                        seen = True
                        break
                if seen:
                    break
            if not seen:
                self.pieces.remove(o)
                kind = o.name[5:].split(".")[0]
                self.count[kind] = self.count.get(kind, 0) - 1
                bpy.data.objects.remove(o, do_unlink=True)
                gone += 1
        print("PRUNED", gone, "pieces no camera sees; kept", len(self.pieces))

    def set(self, u):
        self.build(u)
        return self.s(u)

    def report(self):
        tri = {}
        for o in self.pieces:
            c = o.instance_collection
            if c.name not in tri:
                n = 0
                for m in c.all_objects:
                    if m.type == "MESH":
                        m.data.calc_loop_triangles()
                        n += len(m.data.loop_triangles)
                tri[c.name] = n
        island = {}
        for o in self.tab.scene.objects:
            c = o.instance_collection
            if o.instance_type == "COLLECTION" and c is not None and not o.name.startswith("land_") and c.name.split("__")[0] in ("grass", "flowers", "bush", "mushroom", "rock_small", "rock_medium", "rock_large", "pine", "hero_tree"):
                island[c.name.split("__")[0]] = island.get(c.name.split("__")[0], 0) + 1
        print("LAND faces (top, rock, boulders, hanging grass)", self.tris, "| grown-land pieces", len(self.pieces), self.count,
              "| their triangles", sum(tri[o.instance_collection.name] for o in self.pieces), "| the island's own pieces", island)


def clear_zones(tab, on):
    """Open dirt where the action is: the island's small dressing hidden round the die and the sack (CLEAR)."""
    n = 0
    for o in tab.scene.objects:
        c = o.instance_collection
        if o.instance_type != "COLLECTION" or c is None or o.name.startswith("land_"):
            continue
        p = o.matrix_world.translation
        if not c.name.startswith(("grass", "flowers", "rubble", "mushroom", "bush")) and not any(math.dist((p.x, p.y), q) < 0.05 for q in die_plan()["clear_pieces"]):
            continue                                     # (a bigger piece goes only when the roll's list names it)
        if any(math.dist((p.x, p.y), cc) < rad for cc, rad in CLEAR) or any(math.dist((p.x, p.y), q) < 0.05 for q in die_plan()["clear_pieces"]):   # and those under the die's roll
            o.hide_render = o.hide_viewport = on
            n += 1
    return n


def grid_share(tab, land_front):
    """The share of the frame that would see the table (or the page) rather than ground: a 24 by 12 grid of rays from the
    camera met with the turf's level, counted beyond the land's front or above the horizon. Rays stopped by trees count
    as table (conservative). Pure arithmetic: nothing in the scene is cast against."""
    cam = tab.cam
    th = math.tan(16 * DEG)
    aspect = tab.scene.render.resolution_x / tab.scene.render.resolution_y
    m = cam.matrix_world.to_3x3()
    o = cam.matrix_world.translation
    out = n = 0
    for j in range(12):                                  # bounded: 288 rays
        for i in range(24):
            d = m @ Vector((((i + 0.5) / 24 * 2 - 1) * th * aspect, ((j + 0.5) / 12 * 2 - 1) * th, -1.0))
            n += 1
            if d.z > -1e-4:
                out += 1
                continue
            t = (0.1 - o.z) / d.z
            x, y = o.x + d.x * t, o.y + d.y * t
            if math.hypot(x, y) > Land.edge(math.atan2(y, x)) * land_front:
                out += 1
    return out / n


# ---------------------------------------------------------------- the turn pill (a placeholder for the page's)
# The turn pill was drawn here once (Workbench, in a scene of its own) for the staging stills; the page draws it itself, and
# its sprites stay in out/work/table/pill_*.png. Gone with the second scene it needed.


def img_pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return np.flipud(a.reshape(h, w, 4)).copy()


def img_save(arr, path, wide=1200):
    import numpy as np
    h, w = arr.shape[:2]
    img = bpy.data.images.new("table_out", w, h, alpha=True)
    img.pixels.foreach_set(np.flipud(arr).astype(np.float32).ravel())
    if w > wide:
        img.scale(wide, round(wide * h / w))
    img.file_format = "JPEG"
    img.filepath_raw = path
    img.save()
    bpy.data.images.remove(img)
    print("JPEG", path)


def still(name, pill_variant=None):
    """Render the scene camera to out/work/table/stage_<name>.png; the pill at top centre if asked; a 1200-wide JPEG."""
    look, work = folders()
    chips.render(0, folder=work, name=f"stage_{name}.png", jpeg=False)
    img = img_pixels(os.path.join(work, f"stage_{name}.png"))
    if pill_variant:
        p = img_pixels(os.path.join(work, f"pill_{pill_variant}.png"))
        ph, pw = p.shape[:2]
        x0, y0 = (img.shape[1] - pw) // 2, 24
        region = img[y0:y0 + ph, x0:x0 + pw]
        a = p[..., 3:4]
        region[..., :3] = p[..., :3] * a + region[..., :3] * (1 - a)
    img[..., 3] = 1.0
    img_save(img, os.path.join(look, f"stage_{name}.jpg"))


def run1(names):
    """One still a run (the first name; the rest are ignored, the live link being fragile)."""
    import kit
    name = names[0]
    if name == "peek":                                  # Beat 5's sprite: his head and hands over a card's edge, into out/kit
        peek(Table())
        return
    u = RUN1.get(name, WHERE.get(name, 12.6))
    if name in ("grow", "grown"):
        tab = Beat()
        tab.pose_u(u)
    else:
        tab = Table()
        stage_run1(tab, name)
    land = Land(tab)
    f = land.set(u)
    hidden = clear_zones(tab, u >= 10.0)
    land.report()
    print("GROWN outline scale", round(f, 2), "(rim about", round(4.8 * f, 1), "m out) at u", u, "| island dressing hidden in the clear zones:", hidden)
    print("GRID share at this still's camera:", round(grid_share(tab, f), 3))
    if name == "grown":                                  # the figures asked for: the table's share of the frame at 10, 11.6, 13 and the screen
        for uu in (10.0, 11.6, 13.0):
            tab.aim(story_pose(uu))
            print("GRID share at u", uu, round(grid_share(tab, land.front(13.0)), 3))
        keep = (tab.scene.render.resolution_x, tab.scene.render.resolution_y)
        tab.scene.render.resolution_x, tab.scene.render.resolution_y = 1280, 800
        screen_pose(tab)
        print("GRID share at the screen framing", round(grid_share(tab, land.front(13.0)), 3))
        tab.scene.render.resolution_x, tab.scene.render.resolution_y = keep
        tab.aim(story_pose(u))
    if name == "screen":
        screen_pose(tab)
        render_to(os.path.join(kit.OUT, "work", "room"), "screen_island", size=(1280, 800), jpeg_wide=640)
        return
    if name == "look":
        back = grey_on(tab)
        try:
            still(name, PILL_OF.get(name))
        finally:
            grey_off(back)
    else:
        still(name, PILL_OF.get(name))


# ================================================================ Run 2: Beat 3 keyed, u 8.4 to 13 (the land, the moves, the roll, the freeze)
# Everything here is a function of u (written to out/kit/table.json, 100 samples a unit) but the throw, which the page
# plays in real time (seconds) when the visitor clicks Roll or passes u 11.5. Nothing before u 10 in the file changes
# but the added tracks (the land's scale, zero weights for the new clips, the die hidden).
#     node live.mjs run table.py GG_STEPS="dieb"       die b into the kit (out/kit/d20__b.glb, manifest)
#     node live.mjs run table.py GG_STEPS="partyclips" the party's clips (look_up, dismay, cheer; the fighter's step, strike)
#     node live.mjs run table.py GG_STEPS="keyed"      the land's file (out/kit/land__grow.glb) and table.json to u 13
#     node live.mjs run table.py GG_STEPS="kchecks"    the checks, as figures
DIE_VARIANT = "c"
SIZE_ASPECT = 1600 / 760
END = 13.0
KU = dict(steps=(10.2, 11.3), turn=(11.3, 11.45), look_up=(11.45, 11.6), dismay=(11.6, 11.7), climb=(11.74, 11.84), walk=(11.84, 11.94),
          look_die=(11.94, 11.98), look_us=(11.98, 12.08), shrug=(12.08, 12.13), approach=(12.12, 12.16), shove=(12.16, 12.24),
          roll=(12.205, 12.45), back=(12.24, 12.32), duck=(12.32, 12.40),       # the roll starts as his hands meet the die (the shove's contact, 12.21)
          lunge=(12.55, 12.63), strike=(12.55, 12.73), fold=(12.66, 12.80), cheer=(12.78, 12.90), cam=(12.75, 13.0))
# (Run 3, the real die: the die rolls over from the shove to 12.45, the 20 settles then; the colour is back by 12.55;
# the strike, the number and the cheer follow, all done by 12.9; the camera eases to the laptop's framing from 12.75)
FREEZE_U = (11.64, 11.74, 12.40, 12.55)                  # grey comes in, is full, starts to go, is gone (he is in the sack by 12.40)
THROW_S = 1.1                                            # seconds the throw takes, the pill to rest
LAND_KEYS = (1.0, 1.6, 2.6, 4.2, 7.0)                    # the land file's shapes: the outline's scale at each (the last is the mesh itself)
CUT = 0.012                                              # u over which one clip crosses into the next


def project(pose, p, aspect=SIZE_ASPECT):
    """A world point on the frame of a camera pose (dock.py's rig, FOV 32 vertical): (x, y) from 0 to 1, y up; None behind."""
    look, el, az, d = Vector(pose["look"]), pose["el"], pose["az"], pose["d"]
    cam = look + Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d
    f = (look - cam).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    up = r.cross(f)
    v = Vector(p) - cam
    z = v.dot(f)
    if z < 0.05:
        return None
    th = math.tan(16 * DEG)
    return (0.5 + v.dot(r) / z / (th * aspect) / 2, 0.5 + v.dot(up) / z / th / 2)


def cam_eye(pose):
    look, el, az, d = Vector(pose["look"]), pose["el"], pose["az"], pose["d"]
    return look + Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d


# ---------------------------------------------------------------- the die: rest, tip and throw
def die_faces_kit():
    """Die c's faces as built, in its root's space (kit metres, root at the bottom face's middle): [(centre, normal,
    corners, number, numeral up)]: face 0 (the 1) on top, its numeral's up +Y; every other numeral's up toward its
    face's highest corner (world_assets.d20c_parts), the bottom face's toward +Y."""
    import world_assets as wa
    nums = wa.d20c_numbers()
    out = []
    inner = None
    for (c, n, corners), num in zip(wa.d20c_faces(), nums):
        c, corners = c / wa.UNIT, [p / wa.UNIT for p in corners]
        top = max(corners, key=lambda p: p.y) if abs(n.z) > 0.999 else max(corners, key=lambda p: p.z)
        up = (top - c - n * (top - c).dot(n)).normalized()
        out.append([c, n, corners, num, up])
        if inner is None:
            inner = c.length
    for f in out:                                        # into the root's space: the bottom face on z = 0
        f[0] = f[0] + Vector((0, 0, inner))
        f[2] = [p + Vector((0, 0, inner)) for p in f[2]]
    return out, inner


def die_plan():
    """Die c's rest after the throw (the 1 on top) and its roll-over to the 20 by u: a run of tips, each a turn of
    41.81 degrees about an edge of the face on the turf, from the 1 up to the 20 up (five at the least, the two being
    opposite). The run (ROLL: each tip's edge, the rest's turn) and its spot (DIE_SPOT) were routed outside Blender on
    die_dump's numbers: the 20 upright to the story camera, the 1 near it, clear of everyone by 0.05 m on the die's
    bevelled body, resting well inside the frame. Returns the rest root matrix (lifted so its lowest point touches
    the turf), the tips (pivot, axis, angle) in the world, and figures."""
    if "die" in _R1:
        return _R1["die"]
    faces, inner = die_faces_kit()
    k = DIE_R / DIE_SPAN[0]
    pose = story_pose(12.3)
    eye = cam_eye(pose)
    x0, y0 = DIE_SPOT
    fwd = Vector((x0 - eye.x, y0 - eye.y, 0)).normalized()          # level, away from the camera: a numeral's up should point here
    ang_of = lambda v: math.atan2(v.y, v.x)              # noqa: E731
    theta = math.radians(180 - 138.19)
    n = len(faces)
    edges_of = []
    for i, (c, nn, corners, num, up) in enumerate(faces):
        edges_of.append([(corners[a], corners[(a + 1) % 3]) for a in range(3)])

    def bottom(R):
        return min(range(n), key=lambda i: (R @ faces[i][1]).z)

    def tip(R, C, i_edge, root_m):
        """One tip over edge i_edge of the face now on the turf: the new R (3x3), centre, root matrix, pivot, axis, angle."""
        b = bottom(R)
        a_, b_ = edges_of[b][i_edge]
        pa, pb = root_m @ a_, root_m @ b_
        piv = (pa + pb) / 2
        axis = (pb - pa).normalized()
        out = Vector((piv.x - C.x, piv.y - C.y, 0)).normalized()
        ang = theta
        if (Matrix.Rotation(ang, 3, axis) @ (C - piv)).dot(out) < (C - piv).dot(out):
            ang = -ang
        T = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-piv)
        return T.to_3x3() @ R, T @ C, T @ root_m, piv, axis, ang
    base_root = Matrix.Translation((x0, y0, ground(x0, y0))) @ Matrix.Scale(k, 4)
    C0 = base_root @ Vector((0, 0, inner))
    seq, psi = list(ROLL["seq"]), math.radians(ROLL["turn"])
    rest = Matrix.Translation(C0) @ Matrix.Rotation(psi, 4, "Z") @ Matrix.Translation(-C0) @ base_root
    R, C, M = rest.to_3x3().normalized(), C0.copy(), rest.copy()
    tips = []
    for e in seq:                                        # bounded: the run's tips
        R, C, M, piv, axis, ang = tip(R, C, e, M)
        tips.append(dict(pivot=piv, axis=axis, angle=ang, centre=C.copy()))
    end_top = faces[bottom(R)][3]
    if end_top != 1:
        raise RuntimeError(f"die_plan: ROLL ends with the {21 - end_top} up, not the 20")
    body = die_body_kit(inner)

    def screen_err(m, face_i):
        """Degrees a face's numeral leans off upright on the story camera's frame (+ leans right)."""
        c = m @ faces[face_i][0]
        up = (m.to_3x3() @ faces[face_i][4]).normalized()
        a, b = project(pose, c), project(pose, c + up * 0.1)
        return math.degrees(math.atan2((b[0] - a[0]) * SIZE_ASPECT, b[1] - a[1]))
    i1 = next(i for i, f in enumerate(faces) if f[3] == 1)
    i20 = next(i for i, f in enumerate(faces) if f[3] == 20)
    roll0 = rest                                         # the roll starts from the roll's turn; the throw rests at REST_TURN and the
    rest = Matrix.Translation(C0) @ Matrix.Rotation(math.radians(REST_TURN), 4, "Z") @ Matrix.Translation(-C0) @ base_root   # shove turns it
    up1 = rest.to_3x3() @ faces[i1][4]
    up20 = M.to_3x3() @ faces[i20][4]
    err = lambda u: math.degrees(abs((ang_of(Vector((u.x, u.y, 0))) - ang_of(fwd) + math.pi) % math.tau - math.pi))   # noqa: E731
    lift0 = contact_lift(rest, body)
    p = dict(rest=Matrix.Translation((0, 0, lift0)) @ rest, rest0=rest, roll0=roll0, lift0=lift0, centre=C0 + Vector((0, 0, lift0)), k=k, inner=inner, tips=tips, end=M,
             end_centre=C, top_rest=21 - faces[bottom(rest.to_3x3())][3], top_end=21 - end_top, C0=C0,
             err1=err(up1), err20=err(up20), screen1=screen_err(rest, i1), screen1_roll=screen_err(roll0, i1), screen20=screen_err(M, i20), faces=faces, body=body,
             clear_pieces=[(x, y) for _, x, y in ROLL_CLEAR])
    _R1["die"] = p
    print("DIE plan:", len(tips), "tips, from", [round(v, 3) for v in C0.xy], "to", [round(v, 3) for v in C.xy], "; top after the throw", p["top_rest"],
          "after the roll", p["top_end"], "; numerals off upright on the frame: the 1", round(p["screen1"], 1), "deg, the 20", round(p["screen20"], 1),
          "deg; the rest lifted", round(lift0, 4), "m to touch the turf")
    return p


def die_body_kit(inner):
    """Die c's bevelled body as built (out/kit/d20__c.blend's d20c_body), in its root's space (kit units, the root at
    the middle of the bottom face as built): its points, for the turf contact."""
    import numpy as np
    import world_assets as wa
    col = bpy.data.collections.get("d20__c") or d20c_load()
    o = next(m for m in col.all_objects if m.type == "MESH" and m.name.startswith("d20c_body"))
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) / wa.UNIT
    return [Vector((x, y, z + inner)) for x, y, z in co.tolist()]


def contact_lift(m, body):
    """How far to raise the die posed by root matrix m so its lowest body point just touches the turf."""
    pts = [m @ b for b in body]
    return -min(q.z - ground(q.x, q.y) for q in pts)


ROLL_SHAPE = None                                        # (set by die_at) each tip's share of the roll's u span


def die_at(u):
    """Die c's root at u: at rest from the throw (it shows from u 11.5) to the shove, then the roll-over: the first tip
    rocks up and back before it goes, the middle ones gather pace, the last is slow to its balance point (half the
    turn) and just goes over; then at rest with the 20 up. Held on the turf: each tip pivots on an edge, and the whole
    is raised or lowered so the lowest point of its bevelled body just touches the turf."""
    p = die_plan()
    tips = p["tips"]
    n = len(tips)
    bounds = roll_bounds(n)
    M = p["roll0"].copy()
    for i, t in enumerate(tips):                         # bounded: the tips
        a, b = bounds[i], bounds[i + 1]
        if u <= a:
            break
        x = min(max((u - a) / (b - a), 0.0), 1.0)
        if i == 0:                                       # rocks up a quarter and settles back, then goes over; while it rocks the
            tw = math.radians(REST_TURN - ROLL["turn"]) * (1 - smoother(x / TWIST))     # shove turns it from the rest's turn to the roll's
            M = Matrix.Translation(p["C0"]) @ Matrix.Rotation(tw, 4, "Z") @ Matrix.Translation(-p["C0"]) @ M
            f = 0.25 * math.sin(math.pi * x / 0.35) if x < 0.35 else smoother((x - 0.35) / 0.65)
        elif i == n - 1:                                 # carried on by the last fall, slowing to the balance point, then over (Run 3:
            f = 0.5 * (1 - (1 - x / 0.8) ** 2) if x < 0.8 else 0.5 + 0.5 * ((x - 0.8) / 0.2) ** 2   # off the sack before it fills)
        else:
            f = smoother(x)
        M = Matrix.Translation(t["pivot"]) @ Matrix.Rotation(t["angle"] * f, 4, t["axis"]) @ Matrix.Translation(-t["pivot"]) @ M
        if x < 1.0:
            break
    if u <= bounds[0]:
        return p["rest"].copy(), (1.0 if u >= 11.5 else 0.0)
    return Matrix.Translation((0, 0, contact_lift(M, p["body"]))) @ M, (1.0 if u >= 11.5 else 0.0)


def roll_bounds(n):
    """The u at which each of n tips starts (and the last ends): the first a share of 0.24 (it rocks first), the last
    0.46 (slow to its balance), the middle ones 0.30 between them."""
    u0, u1 = KU["roll"]
    shares = [0.24] + [0.30 / max(1, n - 2)] * (n - 2) + [0.46] if n > 1 else [1.0]
    total = sum(shares)
    bounds = [u0]
    for s in shares:
        bounds.append(bounds[-1] + (u1 - u0) * s / total)
    return bounds


def goblin_late(u, f):
    """His part after u 10: in the sack until the freeze is full; out (the sack empties), along an arc to the die (he
    arrives already turning to us); the look at the die, the look at us, the shrug; a few steps to the side of the die
    away from its first tip and the shove; back to the sack and in (it fills) before the colour is back."""
    import goblin_anim as gan
    tb = f["table"]["goblin"]
    dive_at, dive_yaw = Vector((*tb["dive_at"], 0)), tb["dive_yaw"]
    p = die_plan()
    die_c = p["centre"]
    side = Vector((math.cos(math.radians(SHOVE_BEARING)), math.sin(math.radians(SHOVE_BEARING)), 0))   # from the die's middle out to him
    shove_at = Vector((die_c.x, die_c.y, 0)) + side * SHOVE_REACH
    planted = shove_at - side * SHOVE_STEP               # where the heave's step leaves him, his palms on its face
    look_at = Vector((*LOOK_AT, 0))
    walk_c = Vector((*WALK_CTRL, 0))
    eye = cam_eye(story_pose(11.6))
    dur = {n: gan.CLIPS[n][1] / FPS for n in gan.CLIPS}
    # (cleanup pass) each scurry eased in and out along its own length, his legs stepped by the metres gone
    paths = dict(walk=[bez(dive_at, walk_c, look_at, j / 40)[0] for j in range(41)], approach=[look_at, shove_at], back=[planted, dive_at])
    trot = {n: (lambda uu, n=n: glide(uu, *KU[n], paths[n])[2] / gan.SCURRY_SPEED) for n in paths}
    rows = [(*KU["climb"], "climb_out", 0.0, dur["climb_out"], False),
            (*KU["walk"], "scurry", trot["walk"], None, False),
            (*KU["look_die"], "look_die", 0.0, dur["look_die"], False),
            (*KU["look_us"], "look_us", 0.0, dur["look_us"], False),
            (*KU["shrug"], "shrug", 0.0, dur["shrug"], False),
            (*KU["approach"], "scurry", trot["approach"], None, False),
            (*KU["shove"], "shove", 0.0, dur["shove"], False),
            (*KU["back"], "scurry", trot["back"], None, False),
            (*KU["duck"], "dive_in", 0.0, dur["dive_in"], True)]
    clips = seg_clips(u, rows, ("dive_in", dur["dive_in"]) if u < KU["climb"][0] else ("idle_alive", 0.0))
    y0, y1 = yaw_to(look_at, eye), yaw_to(shove_at, die_c)
    face = y0 + ((y1 - y0 + 180) % 360 - 180) * smoothk(segk(u, *TURN_TO_DIE))     # from us round to the die: through the shrug, the steps, the set
    if u < KU["walk"][0]:
        at, yaw = dive_at, dive_yaw
    elif u < KU["look_die"][0]:
        at, tan, _s, _L = glide(u, *KU["walk"], paths["walk"])     # an arc bowed toward the camera, round the cleared bush
        yaw = yaw_to((0, 0), tan.xy)
    elif u < KU["approach"][0]:
        at, yaw = look_at, face                          # square to us from the look at the die on (his head turns to the die)
    elif u < KU["shove"][0]:
        at, _tan, _s, _L = glide(u, *KU["approach"], paths["approach"])   # a few steps toward us, round to the die's flank
        yaw = face
    elif u < KU["back"][0]:
        at, yaw = shove_at - side * SHOVE_STEP * smoothk(segk(u, KU["shove"][0], KU["shove"][0] + 0.04)), face   # his step in with the heave
    elif u < KU["duck"][0]:
        at, _tan, _s, _L = glide(u, *KU["back"], paths["back"])
        yaw = yaw_to(planted, dive_at)
    else:
        at, yaw = dive_at, dive_yaw
    turn_in = smoothk(segk(u, KU["back"][1] - 0.01, KU["duck"][0] + 0.005))
    if KU["back"][0] <= u:
        yaw = yaw + ((dive_yaw - yaw + 180) % 360 - 180) * turn_in
    shown = 1.0 if KU["climb"][0] <= u < KU["duck"][1] else 0.0
    out_k = smoothk(segk(u, KU["climb"][0], KU["climb"][0] + 0.06))
    in_k = smoothk(segk(u, KU["duck"][0] + 13 / 54 * (KU["duck"][1] - KU["duck"][0]), KU["duck"][0] + 22 / 54 * (KU["duck"][1] - KU["duck"][0])))
    full = 1.0 - out_k + in_k if u >= KU["climb"][0] else 1.0
    return dict(x=at.x, y=at.y, z=ground(at.x, at.y), yaw=yaw, shown=shown, clips=clips, full=min(max(full, 0.0), 1.0))


_EASE = {}


def eased(x, n):
    """0 to 1 eased in and out over a span of n samples, its speed running 1 - a cos(2 pi x), with a as large as keeps
    every sample's step within 1.45 times its neighbour's (the first and last steps are the slowest, not zero)."""
    if n not in _EASE:
        lo, hi = 0.0, 0.95
        for _ in range(30):                              # bounded: bisection
            mid = (lo + hi) / 2
            e = [i / n - mid * math.sin(math.tau * i / n) / math.tau for i in range(n + 1)]
            steps = [b - a for a, b in zip(e, e[1:])]
            ok = all(max(s1, s2) / min(s1, s2) <= 1.45 for s1, s2 in zip(steps, steps[1:]))
            lo, hi = (mid, hi) if ok else (lo, mid)
        _EASE[n] = lo
    x = min(max(x, 0.0), 1.0)
    return x - _EASE[n] * math.sin(math.tau * x) / math.tau


def glide(u, u0, u1, pts):
    """Along a path of points at u, eased in and out by its length over u0 to u1: (point, heading, metres gone, length)."""
    lens = [0.0]
    for a, b in zip(pts, pts[1:]):
        lens.append(lens[-1] + (b - a).length)
    L = lens[-1]
    s = L * eased(segk(u, u0, u1), max(1, round((u1 - u0) * 100)))
    i = len(pts) - 2 if s >= L else max(j for j in range(len(pts) - 1) if lens[j] <= s)
    k = min(max((s - lens[i]) / max(lens[i + 1] - lens[i], 1e-9), 0.0), 1.0)
    return pts[i].lerp(pts[i + 1], k), pts[i + 1] - pts[i], s, L


def bez(a, c, b, k):
    """A point on the quadratic curve from a through control c to b at k, and its direction there."""
    return a * (1 - k) ** 2 + c * 2 * k * (1 - k) + b * k * k, (c - a) * (1 - k) + (b - c) * k


def bez_len(a, c, b):
    pts = [bez(a, c, b, i / 20)[0] for i in range(21)]
    return sum((q - p).length for p, q in zip(pts, pts[1:]))


def throw_track():
    """The throw, in seconds (24 a second): out of the Roll pill (the push camera's ray through the top centre of the
    frame, 3 m out, a tenth of its size), down in an arc onto the open ground short of the spot, two bounces and a roll,
    tumbling less and less, to rest exactly at die_plan's rest. Returns [(seconds, matrix, scale share)]."""
    p = die_plan()
    pose = story_pose(11.6)
    eye = cam_eye(pose)
    look = Vector(pose["look"])
    f = (look - eye).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    up = r.cross(f)
    th = math.tan(16 * DEG)
    ray = (f + up * (0.86 * th)).normalized()           # the pill: top centre, 7 % down from the top edge
    p0 = eye + ray * 3.0
    centre = p["centre"]
    k = p["k"]
    contact = DIE_SPAN[0] * 0.9 * k                      # the centre's height over the turf at a corner's touch
    g0 = Vector((p0.x, p0.y, 0))
    s = Vector((centre.x, centre.y, 0))
    hits = list(THROW_HITS)                              # (seconds, share of the way from below the pill to the spot)
    out = []
    n = round(THROW_S * 24)
    rest_q = p["rest"].to_quaternion()
    travel = (s - g0).normalized()
    spin_axis = Vector((0, 0, 1)).cross(travel).normalized()
    for i in range(n + 1):                               # bounded: the throw's frames
        t = THROW_S * i / n
        legs = [(0.0, 0.0)] + hits + [(THROW_S, 1.0)]
        j = max(q for q in range(len(legs) - 1) if legs[q][0] <= t) if t < THROW_S else len(legs) - 2
        (t0, w0), (t1, w1) = legs[j], legs[j + 1]
        kk = (t - t0) / (t1 - t0)
        xy = g0.lerp(s, w0 + (w1 - w0) * kk)
        base = ground(xy.x, xy.y)
        if j == 0:
            z = p0.z + (base + contact - p0.z) * kk * kk
        elif j < len(hits):
            z = base + contact + (0.45, 0.14)[j - 1] * 4 * kk * (1 - kk)
        else:
            z = base + contact + (centre.z - base - contact) * smoother(kk)
        spin = 3.2 * math.pi * (1 - t / THROW_S) ** 2
        q = Quaternion(spin_axis, spin) @ rest_q
        pos = Vector((xy.x, xy.y, z))
        if i == n:
            pos, q = centre.copy(), rest_q
        m = Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((0, 0, p["inner"])))
        share = 0.1 + 0.9 * smoother(t / 0.35)
        out.append([t, m, share])
    # (cleanup pass) never below the turf: the page plays these frames straight between (the place lerped, the turn
    # slerped), so each span is tried at quarter steps and its frames raised by what its bevelled body sinks there (the
    # last frame stays the rest: only the one before it rises)
    body = p["body"]

    def between(m0, m1, s):
        l0, q0, s0 = m0.decompose()
        l1, q1, _ = m1.decompose()
        return Matrix.LocRotScale(l0.lerp(l1, s), q0.slerp(q1, s), s0)
    for _ in range(4):                                   # bounded: four passes
        raised = 0.0
        for i in range(len(out) - 1):
            for s in (0.0, 0.25, 0.5, 0.75):
                sink = contact_lift(between(out[i][1], out[i + 1][1], s), body)
                if sink > 1e-5:
                    last = i + 1 == len(out) - 1
                    up = sink / (1 - s) + 1e-4 if last else sink + 1e-4
                    out[i][1] = Matrix.Translation((0, 0, up)) @ out[i][1]
                    if not last:
                        out[i + 1][1] = Matrix.Translation((0, 0, up)) @ out[i + 1][1]
                    raised = max(raised, up)
        if raised == 0.0:
            break
    return [tuple(f) for f in out]


# ---------------------------------------------------------------- the beat after u 10
def seg_clips(u, rows, background=None):
    """rows: [(u0, u1, clip, t0, t1, hold)]: each clip plays t0 to t1 over its span, crossing in over CUT (held at t1
    after it if `hold`); `background` (clip, t) takes what is left. {clip: (w, t)}, weights summing to 1. A t0 that is
    a function gives the clip's time at u (within the span) itself."""
    out, left = {}, 1.0
    for u0, u1, clip, t0, t1, hold in reversed(rows):    # the later wins
        if u < u0 - CUT:
            continue
        if u > u1 + CUT and not hold:
            continue
        w = smoothk((u - (u0 - CUT)) / CUT) if u < u0 else 1.0
        if not hold and u > u1:
            w *= 1 - smoothk((u - u1) / CUT)
        w *= left
        t = t0(min(max(u, u0), u1)) if callable(t0) else t0 + (t1 - t0) * min(max((u - u0) / (u1 - u0), 0.0), 1.0)
        if w > 1e-4:
            out[clip] = (out.get(clip, (0.0, t))[0] + w, t)
        left -= w
        if left <= 1e-4:
            break
    if background and left > 1e-4:
        out[background[0]] = (out.get(background[0], (0.0, background[1]))[0] + left, background[1])
    return out


def last_of(track):
    return track[-1] if isinstance(track, list) else track


def grey_at(u):
    """How far into the freeze's pencil the world is at u (0 to 1): in over grey_in, out over grey_out."""
    return smoothk(segk(u, FREEZE_U[0], FREEZE_U[1])) * (1 - smoothk(segk(u, FREEZE_U[2], FREEZE_U[3])))


_CALM = []
SKEL_IDLE_SHIFT = 0.649      # seconds of idle the skeletons' clock gains between u 10 and the freeze, so each skeleton's idle stands at
                             # the blow (u 12.6325) in the phase the strike was routed against (Run 3's strike_dump): the blade on the skull





def calm(u):
    """Units of u since u 10 that the world's clock has run at u: it slows to a stop as the grey comes in and starts
    again as it goes (the idle clips of the party and the skeletons hold still in the freeze)."""
    if not _CALM:
        acc, step = 0.0, 0.0005
        for i in range(round((END - LAST) / step) + 1):   # bounded: a table every 0.0005 of u
            _CALM.append(acc)
            v = LAST + i * step
            acc += step * (1 - (grey_at(v) + grey_at(v + step)) / 2)
    i = (u - LAST) / 0.0005
    k = min(max(int(i), 0), len(_CALM) - 2)
    return _CALM[k] + (_CALM[k + 1] - _CALM[k]) * min(max(i - k, 0.0), 1.0)


def party_late(who, u, f):
    """The party after u 10: idle (its clock running on, held in the freeze), the fighter's three steps, all look up at
    the throw and drop at the 1 (held so to the colour's return), back to idle as the colour returns; the fighter's
    lunge and blow (his turn to the skeleton in the lunge, after the colour is back); all cheer."""
    tr = f["scroll"]["party"][who]
    x, y, yaw0 = last_of(tr["x"]), last_of(tr["y"]), last_of(tr["yaw"])
    at10 = round((LAST - FIRST) * 100)
    idle_t = tr["clips"]["idle"]["t"][at10] + calm(u) * f["clock"]["party"]    # (cleanup pass: from u 10's value, not the last sample's)
    dur = {c: PARTY_CLIPS[c][0] / FPS for c in PARTY_CLIPS}
    rows = [(*KU["look_up"], "look_up", 0.0, dur["look_up"], True),
            (KU["dismay"][0], FREEZE_U[2], "dismay", lambda uu: dur["dismay"] * segk(uu, *KU["dismay"]), None, False),   # played by 11.7, held
            (*KU["cheer"], "cheer", 0.0, dur["cheer"], False)]
    yaw = yaw0
    die_c = die_plan()["centre"]
    if who == "fighter":
        (ax, ay), (bx, by) = LEAD_STEPS
        strike_at = Vector(STRIKE_ROOT)                  # Run 3: placed on strike_dump's numbers (the blade on the skull, its flat to us)
        lane = math.dist((ax, ay), (bx, by))
        k = segk(u, *KU["steps"])
        x, y = ax + (bx - ax) * k, ay + (by - ay) * k
        step_t = lane * k / STEP_LEN * (PARTY_CLIPS["step"][0] / 2) / FPS
        rows = [(*KU["steps"], "step", 0.0, lane / STEP_LEN * (PARTY_CLIPS["step"][0] / 2) / FPS, False)] + rows[:2] + \
               [(*KU["strike"], "strike", 0.0, dur["strike"], True), (*KU["cheer"], "cheer", 0.0, dur["cheer"], True)]
        lk = smoothk(segk(u, *KU["lunge"]))
        x, y = x + (strike_at.x - bx) * lk, y + (strike_at.y - by) * lk
        lane_yaw = yaw_to((ax, ay), (bx, by))
        yaw = yaw0 + ((lane_yaw - yaw0 + 180) % 360 - 180) * smoothk(segk(u, KU["steps"][0] - 0.05, KU["steps"][0] + 0.05))
        to_die = yaw_to((bx, by), die_c.xy)
        yaw = yaw + ((to_die - yaw + 180) % 360 - 180) * smoothk(segk(u, *KU["turn"]))
        to_skel = STRIKE_YAW
        yaw = yaw + ((to_skel - yaw + 180) % 360 - 180) * smoothk(segk(u, *KU["lunge"]))     # (cleanup pass) turned in the lunge, not in the freeze
        del step_t
    clips = seg_clips(u, rows, ("idle", idle_t))
    p = Vector((x, y, 0))
    return dict(x=x, y=y, z=turf_under(p, yaw) + soles()[who], yaw=yaw, shown=1.0, clips=clips, idle_t=idle_t)


def monster_late(i, u, f):
    """The skeletons after u 10: idle on; at the blow the first rattles and folds back into its bundle (rise played
    backward), the other two rattle where they stand."""
    mo = f["scroll"]["monsters"][i]
    impact = KU["strike"][0] + 11 / 24 * (KU["strike"][1] - KU["strike"][0])
    idle_t = mo["clips"]["idle"]["t"][round((LAST - FIRST) * 100)] + calm(u) * f["clock"]["party"] + \
        SKEL_IDLE_SHIFT * smoothk(segk(u, LAST, FREEZE_U[0]))     # (cleanup pass) held in the freeze, eased to the blow's phase before it
    rl = skeleton_lp.SK_CLIPS["rattle"][1] / skeleton_lp.FPS
    since = (u - impact) * f["clock"]["party"]
    clips = {n: (0.0, 0.0) for n in skeleton_lp.SK_CLIPS}
    if i == 0:
        rise = skeleton_lp.SK_CLIPS["rise"][1] / skeleton_lp.FPS
        k = smoothk(segk(u, *KU["fold"]))
        rw = smoothk(since / 0.05) * (1 - smoothk((u - KU["fold"][0]) / 0.02)) if since > 0 else 0.0
        fold_w = smoothk((u - KU["fold"][0] + 0.01) / 0.02) if u > KU["fold"][0] - 0.01 else 0.0
        clips["rise"] = (fold_w * (1 - rw), rise * (1 - k))
        clips["rattle"] = (rw, min(max(since, 0.0), rl))
        clips["idle"] = (max(0.0, 1 - fold_w - rw), idle_t)
    else:
        rw = smoothk(since / 0.08) * (1 - smoothk((since - rl) / 0.2)) if since > 0 else 0.0
        clips["rattle"] = (rw, min(max(since, 0.0), rl))
        clips["idle"] = (1 - rw, idle_t)
    flare = math.exp(-((since - 0.2) / 0.3) ** 2) if since > 0 else 0.0
    keep = {k: last_of(mo[k]) for k in ("x", "y", "z", "qw", "qx", "qy", "qz")}
    return dict(keep, size=1.0, sockets=flare if i == 0 else 0.4 * flare, clips=clips)


def screen_track_pose():
    return _R1["screen_pose"]


# ---------------------------------------------------------------- the land's file
def sparse_normals(path):
    """(cleanup pass) A .glb's morph targets' NORMAL deltas stored sparse, as their POSITION deltas already are (only
    the points whose normal a shape changes), and the binary chunk packed again. Same data, a smaller file."""
    import json
    import struct
    import numpy as np
    with open(path, "rb") as fh:
        data = fh.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20:20 + jlen])
    tail = data[20 + jlen:]
    blen = struct.unpack_from("<I", tail, 0)[0]
    binb = bytearray(tail[8:8 + blen])
    views, accs = j["bufferViews"], j["accessors"]
    extra = []                                           # new views: (bytes)
    for mesh in j["meshes"]:
        for prim in mesh["primitives"]:
            for t in prim.get("targets", []):
                a = accs[t.get("NORMAL", -1)] if "NORMAL" in t else None
                if a is None or "sparse" in a or "bufferView" not in a:
                    continue
                bv = views[a["bufferView"]]
                off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
                d = np.frombuffer(bytes(binb[off:off + a["count"] * 12]), dtype="<f4").reshape(-1, 3)
                rows = np.nonzero(np.abs(d).max(axis=1) > 1e-3)[0]      # a normal turned by less than 0.06 degrees is left as it is
                big = a["count"] > 65535
                ib = rows.astype("<u4" if big else "<u2").tobytes()
                vb = d[rows].astype("<f4").tobytes()
                extra.append(ib)
                extra.append(vb)
                a.pop("bufferView")
                a.pop("byteOffset", None)
                a["sparse"] = dict(count=int(len(rows)), indices=dict(bufferView=len(views) + len(extra) - 2, componentType=5125 if big else 5123),
                                   values=dict(bufferView=len(views) + len(extra) - 1))
    for b in extra:
        views.append(dict(buffer=0, byteLength=len(b), _new=b))
    used = set()
    for a in accs:
        if "bufferView" in a:
            used.add(a["bufferView"])
        if "sparse" in a:
            used.update((a["sparse"]["indices"]["bufferView"], a["sparse"]["values"]["bufferView"]))
    for im in j.get("images", []):
        if "bufferView" in im:
            used.add(im["bufferView"])
    order = sorted(used)
    remap, out = {}, bytearray()
    new_views = []
    for i in order:                                      # bounded: the file's views
        v = views[i]
        chunk = v.pop("_new") if "_new" in v else bytes(binb[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
        out += b"\0" * ((4 - len(out) % 4) % 4)
        v = {k: x for k, x in v.items() if k != "byteStride" or x}
        v["byteOffset"] = len(out)
        out += chunk
        remap[i] = len(new_views)
        new_views.append(v)
    out += b"\0" * ((4 - len(out) % 4) % 4)
    for a in accs:
        if "bufferView" in a:
            a["bufferView"] = remap[a["bufferView"]]
        if "sparse" in a:
            a["sparse"]["indices"]["bufferView"] = remap[a["sparse"]["indices"]["bufferView"]]
            a["sparse"]["values"]["bufferView"] = remap[a["sparse"]["values"]["bufferView"]]
    for im in j.get("images", []):
        if "bufferView" in im:
            im["bufferView"] = remap[im["bufferView"]]
    j["bufferViews"] = new_views
    j["buffers"][0]["byteLength"] = len(out)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack("<II", len(js), 0x4E4F534A) + js +
                 struct.pack("<II", len(out), 0x004E4942) + bytes(out))


def island_ground(tab):
    """(cleanup pass) The island's own ground as the kit has it, in island metres: its turf's points in the order it
    made them (the centre, nine rings of SEG, the lip's three rows) and one colour a face; its crag's points (six rows of
    22, then the point under it) and colours; its boulders and its hanging grass as pieces (each boulder, each blade),
    each with its points, faces, colours and the bearing of its middle. Numpy reads, no walk over a dense mesh."""
    import numpy as np
    found = {}
    for o in tab.scene.objects:
        c = o.instance_collection
        if o.instance_type != "COLLECTION" or c is None or not c.name.startswith("island"):
            continue
        for p in c.all_objects:
            if p.type == "MESH" and p.name.split(".")[0] in ("turf", "crag", "boulder", "fringe"):
                found.setdefault(p.name.split(".")[0], []).append((p, np.array(o.matrix_world @ p.matrix_world)))

    def read(p, mw):
        me = p.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        starts = np.empty(len(me.polygons), dtype=np.int64)
        totals = np.empty(len(me.polygons), dtype=np.int64)
        me.polygons.foreach_get("loop_start", starts)
        me.polygons.foreach_get("loop_total", totals)
        lv = np.empty(len(me.loops), dtype=np.int64)
        me.loops.foreach_get("vertex_index", lv)
        cols = np.empty(len(me.loops) * 4, dtype=np.float32)
        me.color_attributes["Col"].data.foreach_get("color", cols)
        cols = cols.reshape(-1, 4)
        faces = [lv[s:s + t].tolist() for s, t in zip(starts, totals)]
        return co, faces, [tuple(float(x) for x in cols[s, :3]) for s in starts]
    turf, tf, tc = read(*found["turf"][0])
    crag, cf, cc = read(*found["crag"][0])
    if len(turf) != 1 + 12 * SEG or len(tf) != SEG + 8 * 2 * SEG + 3 * SEG or len(crag) != 6 * 22 + 1 or len(cf) != 5 * 22 * 2 + 22:
        raise RuntimeError(f"island_ground: the island's turf or crag is not as world_assets.island makes it ({len(turf)}, {len(tf)}, {len(crag)}, {len(cf)})")
    pieces = []
    for p, mw in found.get("boulder", []):
        co, fs, cs = read(p, mw)
        mid = co.mean(axis=0)
        pieces.append(dict(verts=[tuple(v) for v in co.tolist()], faces=fs, cols=cs, bearing=math.atan2(mid[1], mid[0])))
    for p, mw in found.get("fringe", []):                # its blades: the mesh's pieces that share no point
        co, fs, cs = read(p, mw)
        parent = list(range(len(co)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for f_ in fs:
            for a in f_[1:]:
                ra, rb = root(f_[0]), root(a)
                if ra != rb:
                    parent[rb] = ra
        groups = {}
        for fi, f_ in enumerate(fs):
            groups.setdefault(root(f_[0]), []).append(fi)
        for fis in groups.values():
            vids = sorted({v for fi in fis for v in fs[fi]})
            local = {v: i for i, v in enumerate(vids)}
            vv = co[vids]
            mid = vv.mean(axis=0)
            pieces.append(dict(verts=[tuple(v) for v in vv.tolist()], faces=[[local[v] for v in fs[fi]] for fi in fis], cols=[cs[fi] for fi in fis],
                               bearing=math.atan2(mid[1], mid[0])))
    print("ISLAND ground: turf", len(turf), "points,", len(tf), "faces; crag", len(crag), len(cf), "; pieces", len(pieces),
          "(boulders", len(found.get("boulder", [])), ")")
    return dict(turf=[tuple(v) for v in turf.tolist()], turf_cols=tc, crag=[tuple(v) for v in crag.tolist()], crag_cols=cc, pieces=pieces)


def land_export(tab):
    """out/kit/land__grow.glb: the grown island's top (with its lip) and its rock side as one mesh of the island's own
    facet colours, at the outline's full scale (LAND_KEYS[-1]), with a morph target at each smaller scale in LAND_KEYS:
    rings outside the rim lie folded onto it, the lip and the rock side ride with it. The page blends the two targets
    either side of s(u) (the full mesh is the last). Built the way Land.build builds it, its jitter drawn once."""
    import bmesh
    import camp
    import random
    import world_assets as wa
    land = Land(tab)
    land.clear()
    rng = random.Random(8)
    g = wa.ground
    full = LAND_KEYS[-1]
    angles = [k / SEG * math.tau for k in range(SEG)]
    rings = [fr for fr in TOP_RINGS if fr < full - 0.02] + [full]
    jit = [[(rng.uniform(-0.3, 0.3) * math.tau / SEG, rng.uniform(0.96, 1.04)) if fr != full else (0.0, 1.0) for _ in angles] for fr in rings]
    m = 22
    bearings = [k / m * math.tau for k in range(m)]
    rows_rock = ((-0.24, 1.0), (-0.9, 0.99), (-1.6, 0.93), (-2.3, 0.80), (-2.9, 0.58), (-3.3, 0.30))
    rjit = [[(1.0, 0.0, 0.0) if depth > -0.3 else (rng.uniform(0.84, 1.13), rng.uniform(-0.25, 0.25) * math.tau / m, rng.uniform(-0.16, 0.16)) for _ in bearings]
            for depth, _f in rows_rock]

    # (cleanup pass) at s = 1 the file is the island's own ground, so the swap at u 8 cannot show: the centre and the
    # island's nine rings are its turf's own points (they stay put as the land grows), its faces split the same way and
    # take its colours; the lip as before (the same formula as the island's); the rock side is its crag, each point
    # carried out with the rim (edge x (s - 1) along its own bearing), the point under it kept; its boulders and its
    # hanging grass ride the rim the same way, each piece whole
    isl = island_ground(tab)
    own = 9                                              # the island's rings: TOP_RINGS[:9]
    if tuple(rings[:own]) != (0.10, 0.22, 0.36, 0.50, 0.64, 0.76, 0.86, 0.94, 1.0):
        raise RuntimeError("land_export: TOP_RINGS no longer starts with the island's own nine rings")

    def carried(p, a, s):
        """p carried out with the rim from s = 1 to s along bearing a."""
        e = Land.edge(a) * (s - 1)
        return (p[0] + math.cos(a) * e, p[1] + math.sin(a) * e, p[2])

    def points(s):
        pts = [tuple(isl["turf"][0])]
        for ri, fr in enumerate(rings):
            if ri < own:
                pts += [tuple(isl["turf"][1 + ri * SEG + k]) for k in range(SEG)]
                continue
            fe = min(fr, s)
            j = smooth01((s - fr) / 0.15) if fr < s else 0.0
            for k, a in enumerate(angles):
                ja, jr = jit[ri][k]
                aa = a + ja * j
                r = Land.edge(aa) * fe * (1 + (jr - 1) * j)
                x, y = math.cos(aa) * r, math.sin(aa) * r
                pts.append((x, y, g(x, y)))
        for dr, dz, scallop in ((0.17, -0.03, 0.0), (0.26, -0.30, 0.22), (-0.02, -0.48, 0.0)):
            for k, a in enumerate(angles):
                e = Land.edge(a) * s
                r = e + dr + (0.05 if k % 2 and scallop else 0.0)
                pts.append((math.cos(a) * r, math.sin(a) * r, g(math.cos(a) * e, math.sin(a) * e) + dz - scallop * (k % 2)))
        for ri in range(len(rows_rock)):
            for k, a in enumerate(bearings):
                p = isl["crag"][ri * m + k]
                pts.append(carried(p, math.atan2(p[1], p[0]), s) if s != 1 else tuple(p))
        pts.append(tuple(isl["crag"][len(rows_rock) * m]))   # the point under it
        for piece in isl["pieces"]:                       # boulders, then the hanging grass, blade by blade
            pts += [carried(p, piece["bearing"], s) for p in piece["verts"]]
        return pts

    base = points(full)
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in base]
    nr = len(rings)
    ring = lambda ri, k: vs[1 + ri * SEG + k % SEG]                  # noqa: E731
    lipv = lambda li, k: vs[1 + nr * SEG + li * SEG + k % SEG]       # noqa: E731
    rockv = lambda ri, k: vs[1 + nr * SEG + 3 * SEG + ri * m + k % m]   # noqa: E731
    tipv = vs[1 + nr * SEG + 3 * SEG + len(rows_rock) * m]
    for k in range(SEG):
        bm.faces.new((vs[0], ring(0, k), ring(0, k + 1)))
    for i in range(nr - 1):
        for k in range(SEG):
            a, b, c, d = ring(i, k), ring(i + 1, k), ring(i + 1, k + 1), ring(i, k + 1)
            for tri in (((a, b, c), (a, c, d)) if ((k % 2) if i < own - 1 else (k + i) % 2) else ((a, b, d), (d, b, c))):   # inside the rim split as the island's
                bm.faces.new(tri)
    for li in range(3):
        for k in range(SEG):
            up = ring(nr - 1, k) if li == 0 else lipv(li - 1, k)
            up2 = ring(nr - 1, k + 1) if li == 0 else lipv(li - 1, k + 1)
            bm.faces.new((up, lipv(li, k), lipv(li, k + 1), up2))
    for ri in range(len(rows_rock) - 1):
        for k in range(m):
            a, b, c, d = rockv(ri, k), rockv(ri + 1, k), rockv(ri + 1, k + 1), rockv(ri, k + 1)
            for tri in (((a, b, c), (a, c, d)) if k % 2 else ((a, b, d), (d, b, c))):
                bm.faces.new(tri)
    for k in range(m):                                   # down to the point, as the island's crag
        bm.faces.new((rockv(len(rows_rock) - 1, k), tipv, rockv(len(rows_rock) - 1, k + 1)))
    ours = list(bm.faces)
    at = 1 + nr * SEG + 3 * SEG + len(rows_rock) * m + 1
    for piece in isl["pieces"]:
        for f_ in piece["faces"]:
            bm.faces.new([vs[at + i] for i in f_])
        at += len(piece["verts"])
    bmesh.ops.recalc_face_normals(bm, faces=ours)     # the island's pieces keep their own winding
    o = camp.mesh_object("land_grow", bm, None)
    soil = land.soil(full)

    def colour(c, n):
        if c.z < -0.2 and math.hypot(c.x, c.y) < Land.edge(math.atan2(c.y, c.x)) * full - 0.02:   # the rock side
            return wa.ramp(max(0.0, (c.z + 3.5) / 3.3) ** 1.5 + 0.10 * n.z, wa.C["cliff_lo"], wa.C["cliff"], wa.C["cliff_hi"])
        return soil(c, n)
    wa.tint(o, colour)
    wa.facet([o], 5)
    import numpy as np
    me = o.data
    cols = np.empty(len(me.loops) * 4, dtype=np.float32)
    me.color_attributes["Col"].data.foreach_get("color", cols)
    cols = cols.reshape(-1, 4)
    starts = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_start", starts)
    totals = np.empty(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_total", totals)
    lip0 = SEG + (nr - 1) * 2 * SEG
    given = [(range(0, SEG + (own - 1) * 2 * SEG), isl["turf_cols"], 0),                 # the island's fan and the gaps between its rings
             (range(lip0, lip0 + 3 * SEG), isl["turf_cols"], SEG + (own - 1) * 2 * SEG),   # its lip
             (range(lip0 + 3 * SEG, lip0 + 3 * SEG + len(isl["crag_cols"])), isl["crag_cols"], 0)]   # its crag
    pf = lip0 + 3 * SEG + len(isl["crag_cols"])
    for piece in isl["pieces"]:
        given.append((range(pf, pf + len(piece["faces"])), piece["cols"], 0))
        pf += len(piece["faces"])
    for span, src, off in given:
        for fi in span:
            cols[starts[fi]:starts[fi] + totals[fi], :3] = src[fi - span.start + off]
    me.color_attributes["Col"].data.foreach_set("color", cols.ravel())
    o.shape_key_add(name="Basis")
    for s in LAND_KEYS[:-1]:                             # bounded: the shapes
        kb = o.shape_key_add(name=f"s{s:g}")
        flat = [c for p in points(s) for c in p]
        kb.data.foreach_set("co", flat)
    bpy.context.view_layer.update()
    import kit
    glb = os.path.join(kit.OUT, "kit", "land__grow.glb")
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    want = dict(filepath=glb, export_format="GLB", use_selection=True, export_apply=False, export_morph=True, export_morph_normal=True, export_yup=True,
                export_animations=False, export_cameras=False, export_lights=False, export_texcoords=False)   # (cleanup pass) each shape's own facet normals
    known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})
    sparse_normals(glb)
    print("LAND file", glb, os.path.getsize(glb), "bytes;", len(o.data.polygons), "faces,", len(o.data.vertices), "vertices, shapes", [f"{s:g}" for s in LAND_KEYS])
    bpy.data.objects.remove(o, do_unlink=True)
    return dict(glb="land__grow.glb", bytes=os.path.getsize(glb), keys=list(LAND_KEYS), faces=len(base))


def land_pieces(tab):
    """The dressing on the grown ground (the land at full scale, pruned to what a camera sees), and the island's own
    pieces cleared round the die and the sack: placements for the page."""
    land = Land(tab)
    land.build(END)
    pieces = []
    for o in land.pieces:
        c = o.instance_collection
        slot, var = c.name.split("__")
        pieces.append(dict(slot=slot, variant=var, at=[round(v, 3) for v in o.location], yaw=round(math.degrees(o.rotation_euler.z), 1),
                           scale=round(o["full"], 3), pop=list(o["pop"])))
    cleared = []
    for o in tab.scene.objects:
        c = o.instance_collection
        if o.instance_type != "COLLECTION" or c is None or o.name.startswith("land_"):
            continue
        p = o.matrix_world.translation
        if not c.name.startswith(("grass", "flowers", "rubble", "mushroom", "bush")) and not any(math.dist((p.x, p.y), q) < 0.05 for q in die_plan()["clear_pieces"]):
            continue                                     # (a bigger piece goes only when the roll's list names it)
        if any(math.dist((p.x, p.y), cc) < rad for cc, rad in CLEAR) or any(math.dist((p.x, p.y), q) < 0.05 for q in die_plan()["clear_pieces"]):   # and those under the die's roll
            cleared.append(dict(slot=c.name.split("__")[0], variant=c.name.split("__")[1], at=[round(v, 3) for v in p]))
    land.report()
    land.clear()
    land.old_island(True)
    return pieces, cleared


# ---------------------------------------------------------------- the file
def write_keyed():
    """table.json to u 13: the arrival's samples kept as they are; the late beat appended; the new tracks added (the
    land's scale, the die, zero weights for the new clips before u 10); the camera after 12.5 eased to the laptop's
    framing; the throw (seconds); the cues; the land's file and placements."""
    import json
    import shutil
    import goblin_anim as gan
    import kit
    path = os.path.join(kit.OUT, "kit", "table.json")
    keep = os.path.join(kit.OUT, "kit_before_keyed")
    os.makedirs(keep, exist_ok=True)
    if not os.path.exists(os.path.join(keep, "table.json")):
        shutil.copy(path, os.path.join(keep, "table.json"))
    with open(os.path.join(keep, "table.json")) as fh:
        f = json.load(fh)
    tab = Table()
    land = Land(tab)
    land.poses()                                         # the screen framing, measured on this island
    n0 = len(f["scroll"]["goblin"]["x"])                 # u 8.00 to 10.00
    us = [round(LAST + i / 100, 4) for i in range(1, round((END - LAST) * 100) + 1)]
    sc = f["scroll"]
    new_g = [n for n in ("climb_out", "look_die", "look_us", "shrug", "shove", "idle_alive") if n not in sc["clips"]]   # Run 3: shove in place of tip
    for n in new_g:
        sc["clips"][n] = dict(w=[0.0] * n0, t=[0.0] * n0)
    for who in RUN_ORDER:
        for c in PARTY_CLIPS:
            if c not in sc["party"][who]["clips"] and (who == "fighter" or c not in FIGHTER_ONLY):
                sc["party"][who]["clips"][c] = dict(w=[0.0] * n0, t=[0.0] * n0)
    for u in us:                                         # bounded: 300 samples
        g = goblin_late(u, f)
        for k in ("x", "y", "z", "yaw", "shown"):
            sc["goblin"][k].append(round(g[k], 4))
        for n, tr in sc["clips"].items():
            w, t = g["clips"].get(n, (0.0, 0.0))
            tr["w"].append(round(w, 4))
            tr["t"].append(round(t, 4))
        sc["sack"]["full"].append(round(g["full"], 4))
        for k in ("x", "y", "z", "qw", "qx", "qy", "qz"):
            sc["sack"][k].append(sc["sack"][k][-1])
        for who in RUN_ORDER:
            p = party_late(who, u, f)
            o = sc["party"][who]
            for k in ("x", "y", "z", "yaw", "shown"):
                o[k].append(round(p[k], 4))
            for c, tr in o["clips"].items():
                w, t = p["clips"].get(c, (0.0, p["idle_t"] if c == "idle" else 0.0))     # (cleanup pass) idle's clock written even at no weight
                tr["w"].append(round(w, 4))
                tr["t"].append(round(t, 4))
        for i, mo in enumerate(sc["monsters"]):
            m = monster_late(i, u, f)
            for k in ("x", "y", "z", "qw", "qx", "qy", "qz", "size", "sockets"):
                mo[k].append(round(m[k], 5))
            for c, tr in mo["clips"].items():
                w, t = m["clips"].get(c, (0.0, 0.0))
                tr["w"].append(round(w, 4))
                tr["t"].append(round(t, 4))
    all_u = [round(FIRST + i / 100, 4) for i in range(n0 + len(us))]
    scur = lambda u: KU["walk"][0] <= u <= KU["walk"][1] or KU["approach"][0] <= u <= KU["approach"][1] or KU["back"][0] <= u <= KU["back"][1] or not (KU["climb"][0] <= u < KU["duck"][1])   # noqa: E731
    limit(sc["goblin"], all_u, n0 - 1, scur, max_yaw=lambda u: TURN_FAST if TURN_TO_DIE[0] <= u <= TURN_TO_DIE[1] + 0.005 else 7.5, z_of=lambda x, y, yaw: ground(x, y))
    fmove = lambda u: KU["steps"][0] <= u <= KU["steps"][1] or KU["lunge"][0] <= u <= KU["lunge"][1]   # noqa: E731
    limit(sc["party"]["fighter"], all_u, n0 - 1, fmove, z_of=lambda x, y, yaw: turf_under(Vector((x, y, 0)), yaw) + soles()["fighter"])
    sc["land"] = dict(s=[round(land.s(u), 4) for u in all_u])
    die = dict(x=[], y=[], z=[], qw=[], qx=[], qy=[], qz=[], scale=[], shown=[])
    for u in all_u:
        m, shown = die_at(u)
        loc, q, s = m.decompose()
        for k, v in zip(("x", "y", "z", "qw", "qx", "qy", "qz"), (*loc, *q)):
            die[k].append(round(v, 5))
        die["scale"].append(round(s.x, 5))
        die["shown"].append(shown)
    sc["die"] = die
    cam = f["camera"]
    scr = screen_track_pose()
    for i, u in enumerate(cam["u"]):
        if u <= KU["cam"][0]:
            continue
        k = smoother(segk(u, *KU["cam"]))
        a = dict(look=tuple(cam["look"][c][i] for c in "xyz"), d=cam["d"][i], el=math.radians(cam["el"][i]), az=math.radians(cam["az"][i]))
        p = mix(a, scr, k)
        for c, v in zip("xyz", p["look"]):
            cam["look"][c][i] = round(v, 4)
        cam["d"][i], cam["el"][i], cam["az"][i] = round(p["d"], 4), round(math.degrees(p["el"]), 4), round(math.degrees(p["az"]), 4)
    cam["note"] = cam["note"].split("; dock at 8")[0] + "; dock at 8, eased (smoother) to the push by 11.6, held to 12.5, eased (smoother, the distance in log space) to the laptop-screen framing (52 degrees up, as room_F) by 13"
    thr = throw_track()
    tq = []
    for t, m, share in thr:
        loc, q, s = m.decompose()
        tq.append(dict(t=round(t, 4), at=[round(v, 4) for v in loc], q=[round(v, 5) for v in q], scale=round(s.x * share, 5)))
    plan = die_plan()
    rl, rq, rs = plan["rest"].decompose()
    impact = KU["strike"][0] + 11 / 24 * (KU["strike"][1] - KU["strike"][0])
    skel = (sc["monsters"][0]["x"][-1], sc["monsters"][0]["y"][-1], sc["monsters"][0]["z"][-1])
    pieces, cleared = land_pieces(tab)
    lf = land_export(tab)
    f["span"] = [FIRST, END]
    f["files"].update(die="d20__c.glb", land="land__grow.glb")
    f["throw"] = dict(fps=24, seconds=THROW_S, frames=tq, rest=dict(at=[round(v, 4) for v in rl], q=[round(v, 5) for v in rq], scale=round(rs.x, 5)),
                      note="seconds, not u: the die's root (d20__c.glb's origin, the middle of its bottom face as built: the 20's face) in island metres "
                           "(Blender: x right, y away from the dock camera, z up), its turn as w x y z in the same frame, its scale. Frame 0 is at the Roll pill "
                           "(top centre at the push camera) at a tenth of its size; the last is `rest`, the pose scroll.die holds from u 11.5 to the roll.")
    f["cues"] = dict(
        freeze=dict(grey_in=list(FREEZE_U[:2]), grey_out=list(FREEZE_U[2:]), colour=["goblin", "die"], fire_light="off while grey",
                    note="grey ramps 0 to 1 over grey_in and 1 to 0 over grey_out; everything but the goblin and the die is drawn grey. The file holds "
                         "the party in dismay and the party's and the skeletons' idle clocks still (they slow to a stop over grey_in and start again over "
                         "grey_out): nothing but the goblin, the sack he climbs from and the die changes from grey_in[1] to grey_out[0]. The fire's "
                         "flicker is the page's to hold"),
        pill=dict(appear=11.2, throw=11.5, shows_1="at the end of the throw", shows_20=KU["roll"][1], critical=KU["roll"][1], spent_after="the throw",
                  reset_below=11.2, note="the throw plays on click from 11.2 and the story waits at 11.5 for it; scrolling back above 11.2 resets it"),
        damage=dict(show=[round(impact, 3), 12.9], text="20", anchor=[round(skel[0], 3), round(skel[1], 3), round(skel[2] + 1.9, 3)]),
        captions=[dict(text="Your players sit down. The table’s already set.", show=[DIVE_U, 10.1]),      # (cleanup pass) the run-in's caption
                  dict(text="Critical hit!", show=[KU["roll"][1], KU["cam"][0]]), dict(text="You're welcome.", show=[KU["cam"][0], END])],
        goblin=dict(out=KU["climb"][0], look_us=list(KU["look_us"]), shove=list(KU["shove"]), roll=list(KU["roll"]), gone=KU["duck"][1]),
        strike=dict(impact=round(impact, 3), fold=list(KU["fold"])))
    f["table"]["land"] = dict(file=lf["glb"], keys=lf["keys"], track="scroll.land.s (the outline's scale; 1 at today's rim)",
                              hide="island__lp's turf, crag, boulders and fringe from u 8 (edge_stones stay): the land file at s = 1 stands in for them",
                              pieces=pieces, cleared=cleared, cleared_shrink=[9.4, 10.0],
                              note="each piece scales by smoothstep(pop[0], pop[1], s(u)) times its scale; each cleared one by 1 - smoothstep over cleared_shrink")
    bounds = roll_bounds(len(plan["tips"]))
    dense = []
    for i in range(round((KU["roll"][1] - KU["roll"][0]) / 0.002) + 1):      # bounded: the roll every 0.002 of u
        u = round(KU["roll"][0] + i * 0.002, 4)
        loc, q, _ = die_at(u)[0].decompose()
        dense.append(dict(u=u, at=[round(v, 4) for v in loc], q=[round(v, 5) for v in q]))
    f["table"]["die"].update(variant="c", at=[round(v, 3) for v in plan["rest"].translation], yaw=REST_TURN, radius=DIE_R,
                             root="the middle of d20__c's bottom face as built (the 20's face); the 1 is on top as built",
                             rest=f["throw"]["rest"], numbers="manifest slots.d20.variants.c.numbers (opposite faces sum to 21)",
                             roll=dict(span=list(KU["roll"]), starts=[round(b, 4) for b in bounds], turn=ROLL["turn"],
                                       twist=dict(degrees=round(ROLL["turn"] - REST_TURN, 3), about=[round(v, 4) for v in plan["C0"]], over=[bounds[0], round(bounds[0] + TWIST * (bounds[1] - bounds[0]), 4)],
                                                  note="while the shove rocks it, the die turns about the vertical through `about` from the rest's turn (yaw) to the "
                                                       "roll's (turn), smoother-eased; the tips are about edges of the die at the roll's turn"),
                                       tips=[dict(pivot=[round(v, 4) for v in t["pivot"]], axis=[round(v, 5) for v in t["axis"]],
                                                  degrees=round(math.degrees(t["angle"]), 3)) for t in plan["tips"]],
                                       samples=dense,
                                       note="scroll.die carries the result by u (100 a unit); `samples` the same every 0.002 of u through the roll, for a smooth "
                                            "tumble (between two, straight on the position and slerp on the turn). Each tip turns the die about its axis through "
                                            "its pivot (both in the world, before the lift), one after another from `starts`, the first rocking a quarter up and back "
                                            "before it goes, the last slow to its balance and over; the whole is then raised so its bevelled body's lowest point "
                                            "touches the turf"),
                             top=dict(after_throw=plan["top_rest"], after_roll=plan["top_end"]),
                             numeral_off_upright=dict(one=round(plan["screen1"], 1), twenty=round(plan["screen20"], 1),
                                                      note="degrees off upright on the story camera's frame (1600 x 760), + leaning right"))
    f["table"]["die"].pop("tip", None)
    f["table"]["die"].pop("faces_off_camera", None)
    clocks = [sc["party"][w]["clips"]["idle"]["t"] for w in RUN_ORDER] + [mo["clips"]["idle"]["t"] for mo in sc["monsters"]]
    fresh = [list(c) for c in clocks]
    keep_before(f, os.path.join(kit.OUT, "kit_before_die", "table.json"), 11.2)
    for c, fr in zip(clocks, fresh):                     # (cleanup pass) the idle clocks from u 10 are the new ones, before 11.2 too
        c[n0:] = fr[n0:]
    for who, (u0, u1, way) in EVEN_TURNS.items():       # (cleanup pass) the monk's and the bard's turns as they pull up, made even and one way
        print("EVEN turn", who, u0, u1, "largest step before, after (deg):", even_turn(sc["party"][who]["yaw"], u0, u1, way))
    f["takes"]["arrival"]["note"] = "u 8 to 10 as before the cleanup pass (the scroll's monk and bard turns were made even after it; the page plays the scroll)"
    with open(path, "w") as fh:
        json.dump(f, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes; samples", len(all_u), "; land pieces", len(pieces), "cleared", len(cleared))
    keyed_steps(sc, all_u)


def limit(tr, us, lo, free=lambda u: False, max_d=0.045, max_yaw=7.5, z_of=None):
    """At most max_d metres and max_yaw degrees a sample from index lo on, outside the `free` stretches (steps, scurries,
    the lunge), where the root keeps its own pace; the turn is limited everywhere."""
    xs, ys, yaws = tr["x"], tr["y"], tr["yaw"]
    for i in range(lo + 1, len(xs)):                     # bounded: the samples
        dy = (yaws[i] - yaws[i - 1] + 180) % 360 - 180
        most = max_yaw(us[i]) if callable(max_yaw) else max_yaw
        if abs(dy) > most:
            yaws[i] = round(yaws[i - 1] + math.copysign(most, dy), 4)
        if not free(us[i]):
            d = math.dist((xs[i], ys[i]), (xs[i - 1], ys[i - 1]))
            if d > max_d:
                k = max_d / d
                xs[i], ys[i] = round(xs[i - 1] + (xs[i] - xs[i - 1]) * k, 4), round(ys[i - 1] + (ys[i] - ys[i - 1]) * k, 4)
        if z_of:
            tr["z"][i] = round(z_of(xs[i], ys[i], yaws[i]), 4)


EVEN_TURNS = dict(monk=(9.07, 9.60, -1), bard=(9.10, 9.75, 1))     # (cleanup pass) u span and way of each turn made even


def even_turn(yaws, u0, u1, way, sigma=4.0):
    """A yaw track's turn over u0 to u1 made one way and even (in place): its samples held from turning back (a
    running max or min), the turn a sample then blurred (gaussian, sigma samples, the samples outside as they are),
    kept to the one way, and scaled so the turn over the span is what it was. Returns the largest step before and after."""
    i0, i1 = round((u0 - FIRST) * 100), round((u1 - FIRST) * 100)
    y = list(yaws)
    for i in range(1, len(y)):                           # unwrapped
        y[i] = y[i - 1] + (y[i] - y[i - 1] + 180) % 360 - 180
    m = list(y)
    for i in range(i0 + 1, i1 + 1):
        m[i] = max(m[i - 1], y[i]) if way > 0 else min(m[i - 1], y[i])
    m[i1] = y[i1]
    r = [0.0] + [m[i] - m[i - 1] for i in range(1, len(m))]
    k = math.ceil(3 * sigma)
    rr = list(r)
    for i in range(i0 + 1, i1 + 1):
        ws = [(math.exp(-j * j / (2 * sigma * sigma)), r[min(max(i + j, 1), len(r) - 1)]) for j in range(-k, k + 1)]
        v = sum(w * x for w, x in ws) / sum(w for w, _ in ws)
        rr[i] = max(v, 0.0) if way > 0 else min(v, 0.0)
    total, now = sum(r[i0 + 1:i1 + 1]), sum(rr[i0 + 1:i1 + 1])
    before = max(abs(r2) for r2 in [y[i] - y[i - 1] for i in range(i0 + 1, i1 + 1)])
    out = list(y)
    for i in range(i0 + 1, i1 + 1):
        out[i] = out[i - 1] + rr[i] * (total / now if now else 1.0)
    for i in range(i0 + 1, i1 + 1):
        yaws[i] = round(out[i] + (yaws[i] - y[i]), 4)   # in the track's own unwrapping (it runs on past 180 where it turns)
    after = max(abs(((yaws[i] - yaws[i - 1]) + 180) % 360 - 180) for i in range(i0 + 1, i1 + 2))
    return round(before, 2), round(after, 2)


def keep_before(f, prev_path, u_cut):
    """Every sampled track in f (the scroll and the camera) set back to the previous file's values before u_cut, where
    both have it: nothing the page plays before the cut can change."""
    import json
    with open(prev_path) as fh:
        prev = json.load(fh)
    cut = round((u_cut - FIRST) * 100)

    def walk(a, b):
        if isinstance(a, dict):
            for key in a:
                if key in b:
                    walk(a[key], b[key])
        elif isinstance(a, list) and a and not isinstance(a[0], (dict, list)) and isinstance(b, list) and len(b) >= cut:
            a[:cut] = b[:cut]
        elif isinstance(a, list) and a and isinstance(a[0], dict) and isinstance(b, list):
            for x, y in zip(a, b):
                walk(x, y)
    walk(f["scroll"], prev["scroll"])
    walk(f["camera"], prev["camera"])


def keyed_steps(sc, us):
    """The largest root move and turn a sample after u 10, outside the fighter's steps and lunge and his scurries."""
    lo = round((LAST - FIRST) * 100)

    def worst(xs, ys, yaws, skip):
        m, t = (0.0, None), (0.0, None)
        for i in range(lo + 1, len(xs)):
            if skip(us[i]) or skip(us[i - 1]):
                continue
            m = max(m, (math.dist((xs[i], ys[i]), (xs[i - 1], ys[i - 1])), us[i]), key=lambda w: w[0])
            t = max(t, (abs((yaws[i] - yaws[i - 1] + 180) % 360 - 180), us[i]), key=lambda w: w[0])
        return round(m[0], 4), m[1], round(t[0], 3), t[1]
    g = sc["goblin"]
    hidden = lambda u: not (KU["climb"][0] <= u < KU["duck"][1]) or KU["walk"][0] <= u <= KU["walk"][1] or KU["approach"][0] <= u <= KU["approach"][1] or KU["back"][0] <= u <= KU["back"][1]   # noqa: E731
    print("STEP goblin (shown, outside his scurries and the move to the tip):", worst(g["x"], g["y"], g["yaw"], hidden))
    for w in RUN_ORDER:
        p = sc["party"][w]
        moving = (lambda u: KU["steps"][0] <= u <= KU["steps"][1] or KU["lunge"][0] <= u <= KU["lunge"][1]) if w == "fighter" else (lambda u: False)
        print("STEP", w, "outside the steps and lunge:", worst(p["x"], p["y"], p["yaw"], moving))


def keyed_checks():
    """Along u 10 to 13 every 0.05: feet (the foot and toe bones) against the turf while standing, the nearest any bone
    of one figure comes to another's, to the die, the sack and the fire's stones; his face against the camera in
    look_us; the die's rest against the tip's start."""
    bt = Beat()
    f = bt.file
    sc = f["scroll"]
    feet, near, faces = {}, {}, []
    fire = Vector((0.3, -0.5))
    for k in range(61):                                  # bounded: 61 samples
        u = LAST + k * 0.05
        bt.pose_u(u)
        figs = {w: bt.party[w][1] for w in RUN_ORDER}
        if not bt.at.hide_render:
            figs["goblin"] = bt.rig
        for i, (top, rig) in enumerate(bt.st.skel):
            figs[f"skel{i + 1}"] = rig
        heads = {n: [r.matrix_world @ b.head for b in r.pose.bones if not b.name.startswith(("IK", "control", "kneeIK", "elbowIK", "handIK", "heelIK"))] for n, r in figs.items()}
        for n, r in figs.items():
            if n.startswith("skel"):
                continue
            for bone in ("foot.l", "foot.r", "toes.l", "toes.r"):
                q = r.matrix_world @ r.pose.bones[bone].head
                d = q.z - ground(q.x, q.y)
                lo_, hi_ = feet.get(n, (9.0, -9.0))
                feet[n] = (min(lo_, d), max(hi_, d) if bone.startswith("toes") else hi_)
        names = list(heads)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if a.startswith("skel") and b.startswith("skel"):
                    continue
                d = min((p - q).length for p in heads[a][::2] for q in heads[b][::2])
                key = f"{a}-{b}"
                near[key] = min(near.get(key, (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
            if not bt.die.hide_render:
                c = bt.die.matrix_world @ Vector((0, 0, DIE_SPAN[1]))
                d = min((p - c).length for p in heads[a]) - DIE_R * 0.85
                near[f"{a}-die"] = min(near.get(f"{a}-die", (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
            sack = bt.sack.matrix_world.translation
            if a != "goblin":
                d = min((Vector((p.x, p.y)) - sack.xy).length for p in heads[a]) - 0.45
                near[f"{a}-sack"] = min(near.get(f"{a}-sack", (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
            d = min((Vector((p.x, p.y)) - fire).length for p in heads[a] if p.z < 0.4) - 0.89 if any(p.z < 0.4 for p in heads[a]) else 9.0
            near[f"{a}-fire"] = min(near.get(f"{a}-fire", (9.0, None)), (round(d, 3), round(u, 2)), key=lambda x: x[0])
        if KU["look_us"][0] + 0.02 <= u <= KU["look_us"][1] - 0.02 and not bt.at.hide_render:
            faces.append((round(u, 2), face_off(bt.rig, bt.cam.matrix_world.translation)))
    impact = KU["strike"][0] + 11 / 24 * (KU["strike"][1] - KU["strike"][0])
    bt.pose_u(impact)
    import numpy as np
    rig = bt.party["fighter"][1]
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()

    def mesh_pts(objs):
        acc = []
        for o in objs:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            m = np.array(o.matrix_world)
            acc.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            ev.to_mesh_clear()
        return np.concatenate(acc)
    blade = mesh_pts([o for o in rig.children_recursive if o.type == "MESH" and o.name.startswith("pl_axe_blade")])
    stop = bt.st.skel[0][0]
    skel = mesh_pts([o for o in [stop] + list(stop.children_recursive) if o.type == "MESH"])
    skull = skel[skel[:, 2] > skel[:, 2].max() - 0.25]   # the skull: the top 0.25 m of the struck skeleton, fitted with a sphere
    A_ = np.c_[2 * skull, np.ones(len(skull))]
    sol = np.linalg.lstsq(A_, (skull ** 2).sum(1), rcond=None)[0]
    sc_, sr = sol[:3], math.sqrt(sol[3] + (sol[:3] ** 2).sum())
    gap = np.linalg.norm(blade - sc_, axis=1) - sr
    nearest = float(np.min(np.linalg.norm(blade[:, None, :] - skull[None, ::3, :], axis=2)))
    eye = bt.cam.matrix_world.translation
    bv = blade - blade.mean(0)
    normal = np.linalg.svd(bv)[2][2]                     # the blade's flat: its least spread direction
    face = abs(float(np.dot(normal, (np.array(eye) - blade.mean(0)) / np.linalg.norm(np.array(eye) - blade.mean(0)))))
    print("CHECK at the blow (u", round(impact, 4), "): the blade off the skull's surface (sphere fit, r", round(sr, 3), "m)", round(float(gap.min()), 3),
          "m (below 0 is inside); nearest blade to skull mesh point", round(nearest, 3), "m; the blade's flat to the camera (1 = face on)", round(face, 2),
          "; fighter", [round(v, 3) for v in bt.party["fighter"][0].location], "yaw", round(math.degrees(bt.party["fighter"][0].rotation_euler.z), 1))
    plan = die_plan()
    m0, _ = die_at(KU["roll"][0] - 0.001)
    diff = max(abs(a - b) for ra, rb in zip(m0, plan["rest"]) for a, b in zip(ra, rb))
    last = round(bt.file["throw"]["frames"][-1]["at"][2] - plan["rest"].translation.z, 6)
    corners = plan["body"]                               # the bevelled body's points (not the sharp corners)
    gaps, clear = [], {}
    sc_ = bt.file["scroll"]
    for k in range(round((KU["roll"][1] - KU["roll"][0]) / 0.002) + 1):       # bounded: the roll every 0.002 of u
        u = KU["roll"][0] + k * 0.002
        m, _ = die_at(u)
        pts = [m @ p for p in corners]
        gaps.append(min(p.z - ground(p.x, p.y) for p in pts))
        c = m @ Vector((0, 0, plan["inner"]))
        figs = {w: (bt.val_at(sc_["party"][w]["x"], u), bt.val_at(sc_["party"][w]["y"], u)) for w in RUN_ORDER}
        if bt.val_at(sc_["goblin"]["shown"], u) > 0.5:
            figs["goblin"] = (bt.val_at(sc_["goblin"]["x"], u), bt.val_at(sc_["goblin"]["y"], u))
        figs.update({f"skel{i + 1}": (bt.val_at(mo["x"], u), bt.val_at(mo["y"], u)) for i, mo in enumerate(sc_["monsters"])})
        figs.update(sack=tuple(ec.LAND), fire=(0.3, -0.5))
        for name, q in figs.items():
            r = {"fire": 0.89, "sack": 0.45, "goblin": 0.20}.get(name, 0.30)
            d = math.dist(c.xy, q) - r - DIE_R * 0.9
            clear[name] = min(clear.get(name, 9.0), round(d, 3))
    m_end, _ = die_at(KU["roll"][1] + 0.01)
    c_end = m_end @ Vector((0, 0, plan["inner"]))
    ends = [project(story_pose(12.5), m_end @ b) for b in plan["body"]]
    print("CHECK die c: top after the throw", plan["top_rest"], "after the roll", plan["top_end"], "; numerals off upright on the frame (deg): the 1",
          round(plan["screen1"], 1), "the 20", round(plan["screen20"], 1), "; tips", len(plan["tips"]), "; from", [round(v, 3) for v in plan["centre"].xy], "to",
          [round(v, 3) for v in c_end.xy], "; at rest its middle at", [round(v, 3) for v in project(story_pose(12.5), c_end)], "of the frame (x from the left, y from the bottom), "
          "its body from x", round(min(e[0] for e in ends), 3), "to", round(max(e[0] for e in ends), 3), "y", round(min(e[1] for e in ends), 3), "to", round(max(e[1] for e in ends), 3))
    print("CHECK die on the turf through the roll: the bevelled body's lowest point from", round(min(gaps), 4), "to", round(max(gaps), 4), "m over the turf (0 is touching)")
    print("CHECK die clearance along the roll (m, bodies as 0.3 m discs):", clear)
    print("CHECK the throw's last frame against the rest (height):", last, "; the rest against the roll's start, largest matrix difference", round(diff, 6))
    print("CHECK feet over the turf (lowest, highest of the toes) m:", {n: (round(a, 3), round(b, 3)) for n, (a, b) in feet.items()})
    print("CHECK nearest, bone to bone or to the die/sack/fire (m, u):", {k: v for k, v in near.items() if v[0] < 0.35})
    print("CHECK his face off the camera in look_us (deg):", faces)


def die_kit():
    """Die b into the kit: out/kit/d20__b.glb (+ .blend) and its manifest entry (d20 a stays the default)."""
    import json
    import kit
    import world_assets as wa
    dock.empty_scene()
    importlib.reload(wa)
    path = os.path.join(wa.KIT, "manifest.json")
    with open(path) as fh:
        manifest = json.load(fh)
    entry = wa.export(wa.MODULES["d20"]["b"]())
    entry.update(numbers=wa.die_numbers(), note="the 1 shares an edge with the 20; no clip (table.json: throw and tip)")
    manifest["slots"]["d20"]["variants"]["b"] = entry
    with open(path, "w") as fh:
        json.dump(manifest, fh, indent=1)
    print("DIE b", os.path.join(kit.OUT, "kit", "d20__b.glb"), os.path.getsize(os.path.join(kit.OUT, "kit", "d20__b.glb")), "bytes; numbers", wa.die_numbers())


# ---------------------------------------------------------------- d20 c, the hero die (stills only; nothing keyed)
#     node live.mjs run table.py GG_STEPS="d20c"        out/kit/d20__c.glb and .blend (no manifest entry yet)
#     node live.mjs run table.py GG_STEPS="d20csheet"   out/look/table/d20c_sheet.jpg: four views on a plain ground
#     node live.mjs run table.py GG_STEPS="d20cpush"    out/look/table/d20c_push.jpg: at rest on its spot, the 1 on top
def d20c_kit():
    import kit
    import world_assets as wa
    dock.empty_scene()
    importlib.reload(wa)
    entry = wa.export(wa.MODULES["d20"]["c"]())
    glb = os.path.join(kit.OUT, "kit", "d20__c.glb")
    _R1["d20c"] = entry
    tris = 0
    with bpy.data.libraries.load(os.path.join(kit.OUT, "kit", "d20__c.blend"), link=False) as (src, dst):
        dst.collections = ["d20__c"]
    for o in dst.collections[0].all_objects:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    print("D20C", glb, os.path.getsize(glb), "bytes;", tris, "triangles; numbers", entry.get("numbers"))
    dock.empty_scene()


def d20c_load():
    import kit
    with bpy.data.libraries.load(os.path.join(kit.OUT, "kit", "d20__c.blend"), link=False) as (src, dst):
        dst.collections = ["d20__c"]
    return dst.collections[0]


def d20c_rest(col, at, k, cam_forward):
    """The root matrix of d20 c at rest on the turf at `at`, scale k: the 1 on top (as built), turned about the
    vertical so its numeral's top (+Y as built) points away from the camera."""
    yaw = math.atan2(cam_forward.y, cam_forward.x) - math.pi / 2
    x, y = at
    return Matrix.Translation((x, y, ground(x, y) - 0.01)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(k, 4)


def d20c_sheet():
    """Four views of d20 c on a pale ground: three-quarter, from above, the push camera's angle, and close on a
    bevelled edge and a numeral; one 2 by 2 sheet."""
    import kit
    import numpy as np
    dock.empty_scene()
    scene = bpy.context.scene
    kit.setup_cycles(scene, samples=48, width=640, height=480)
    scene.compositing_node_group = None
    scene.render.film_transparent = False
    w = bpy.data.worlds.get("d20c_sheet") or bpy.data.worlds.new("d20c_sheet")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.80, 0.78, 0.74, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    scene.world = w
    col = d20c_load()
    die = bpy.data.objects.new("d20c", None)
    die.instance_type, die.instance_collection = "COLLECTION", col
    scene.collection.objects.link(die)
    me = bpy.data.meshes.new("d20c_ground")
    me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.materials.new("d20c_ground")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.38, 0.32, 1)
    me.materials.append(g)
    scene.collection.objects.link(bpy.data.objects.new("d20c_ground", me))
    for name, at, power in (("d20c_key", (-1.4, -1.2, 2.2), 70.0), ("d20c_fill", (1.6, -0.6, 1.0), 14.0), ("d20c_rim", (0.4, 1.8, 1.6), 30.0)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size = power, 1.2
        lo = bpy.data.objects.new(name, ld)
        lo.location = at
        scene.collection.objects.link(lo)
        kit.look_at(lo, (0, 0, 0.3))
    cam = bpy.data.objects.new("d20c_cam", bpy.data.cameras.new("d20c_cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    c = Vector((0, 0, 0.31))
    el, az = math.radians(40), math.radians(10)
    shots = [("three_quarter", c + Vector((0.95, -1.15, 0.85)), c, 45),
             ("top", c + Vector((0.0, -0.02, 1.7)), c, 45),
             ("push", c + Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * 1.7, c, 42),
             ("close", Vector((0, -0.12, 0.62)) + Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * 0.75, Vector((0, -0.12, 0.62)), 70)]
    work = folders()[1]
    tiles = []
    for name, at, look, lens in shots:                   # bounded: four views
        cam.location = at
        kit.look_at(cam, look)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        chips.render(0, folder=work, name=f"d20c_{name}.png", jpeg=False)
        tiles.append(img_pixels(os.path.join(work, f"d20c_{name}.png")))
    sheet = np.concatenate([np.concatenate(tiles[:2], axis=1), np.concatenate(tiles[2:], axis=1)], axis=0)
    sheet[..., 3] = 1.0
    img_save(sheet, os.path.join(folders()[0], "d20c_sheet.jpg"), wide=1280)
    dock.empty_scene()


def d20c_push():
    """The Beat 3 scene at u 11.7 from the push camera, the grown land, d20 c at rest on its spot with the 1 on top."""
    bt = Beat()
    bt.pose_u(11.7)
    Land(bt).set(11.7)
    clear_zones(bt, True)
    col = d20c_load()
    bt.die.instance_collection = col
    bt.die.hide_render = bt.die.hide_viewport = False
    f = bt.cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    bt.die.matrix_world = die_plan()["rest"]             # as the keyed rest after the throw
    bpy.context.view_layer.update()
    jpeg("d20c_push")


def keyed_still(name, u):
    """The keyed beat at u from the story camera, with the grown land and its cleared pieces: out/look/table/<name>.jpg."""
    bt = Beat()
    bt.pose_u(u)
    Land(bt).set(u)
    clear_zones(bt, True)
    bt.pose_u(u)
    jpeg(name)


def die_dump():
    """Numbers for routing the roll-over outside Blender: out/work/table/die_dump.json. Die c's faces (root space, kit
    units) and its bevelled body's points, the turf's height on a 0.1 m grid round the camp's front, and each figure's,
    the sack's and the rope's points (0.02 m cells) at a few u of the roll; the dressing near the front with each piece's
    own reach. Numpy throughout; one Beat, three poses."""
    import json
    import numpy as np
    faces, inner = die_faces_kit()
    out = dict(k=DIE_R / DIE_SPAN[0], inner=inner, faces=[dict(c=list(c), n=list(n), corners=[list(p) for p in cs], num=num, up=list(up)) for c, n, cs, num, up in faces])
    bt = Beat()

    def pts_of(objs, deps, step=0.02):
        acc = []
        for o in objs:
            if o.type != "MESH" or o.hide_viewport:
                continue
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            n = len(me.vertices)
            if n:
                co = np.empty(n * 3, dtype=np.float64)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                m = np.array(o.matrix_world)
                acc.append(co @ m[:3, :3].T + m[:3, 3])
            ev.to_mesh_clear()
        if not acc:
            return []
        a = np.unique(np.round(np.concatenate(acc) / step).astype(np.int64), axis=0) * step
        return np.round(a, 3).tolist()
    col = bt.die.instance_collection
    deps = bpy.context.evaluated_depsgraph_get()
    body = []
    for o in col.all_objects:
        if o.type == "MESH" and "numeral" not in o.name:
            n = len(o.data.vertices)
            co = np.empty(n * 3)
            o.data.vertices.foreach_get("co", co)
            m = np.array(o.matrix_world)
            body.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    out["body"] = np.round(np.unique(np.round(np.concatenate(body), 4), axis=0), 4).tolist()
    out["ground"] = dict(x0=-3.5, y0=-7.0, step=0.1, nx=91, ny=71, z=[[round(ground(-3.5 + i * 0.1, -7.0 + j * 0.1), 4) for i in range(91)] for j in range(71)])
    out["figures"] = {}
    for u in (12.20, 12.32, 12.45, 12.55):               # bounded: four poses
        bt.pose_u(u)
        deps = bpy.context.evaluated_depsgraph_get()
        deps.update()
        figs = {w: [bt.party[w][0]] + list(bt.party[w][0].children_recursive) for w in RUN_ORDER}
        for i, (top, rig) in enumerate(bt.st.skel):
            figs[f"skel{i + 1}"] = [top] + list(top.children_recursive)
        out["figures"][f"{u:.2f}"] = {n: pts_of(objs, deps, 0.03) for n, objs in figs.items()}
    sack = [c for c in bt.sack.instance_collection.all_objects if c.type == "MESH"]
    sp = []
    for c in sack:
        kb = c.data.shape_keys.key_blocks.get("full") if c.data.shape_keys else None
        src = kb.data if kb is not None else c.data.vertices
        n = len(src)
        co = np.empty(n * 3)
        src.foreach_get("co", co)
        m = np.array(bt.sack.matrix_world @ c.matrix_world)
        sp.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    out["sack"] = np.round(np.unique(np.round(np.concatenate(sp) / 0.03).astype(np.int64), axis=0) * 0.03, 3).tolist()
    rope = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("rope") and not o.hide_render]
    out["rope"] = pts_of(rope, bpy.context.evaluated_depsgraph_get(), 0.05)
    reach = {}
    dressing = []
    for o in bt.scene.objects:
        c = o.instance_collection
        if o.instance_type != "COLLECTION" or c is None or o.name.startswith("land_"):
            continue
        p = o.matrix_world.translation
        if not (-3.5 < p.x < 5.5 and -7.0 < p.y < -0.3):
            continue
        if c.name not in reach:
            vs = []
            for m in c.all_objects:
                if m.type == "MESH" and len(m.data.vertices):
                    co = np.empty(len(m.data.vertices) * 3)
                    m.data.vertices.foreach_get("co", co)
                    mm = np.array(m.matrix_world)
                    vs.append(co.reshape(-1, 3) @ mm[:3, :3].T + mm[:3, 3])
            if vs:
                a = np.concatenate(vs)
                reach[c.name] = [round(float(np.max(np.hypot(a[:, 0], a[:, 1]))), 3), round(float(np.max(a[:, 2])), 3)]
        dressing.append(dict(name=o.name, col=c.name, at=[round(v, 3) for v in p], scale=round(o.matrix_world.to_scale().x, 3), hidden=o.hide_render))
    for name in ("grass__lp", "flowers__lp", "bush__lp", "mushroom__a", "rock_small__lp", "rock_medium__lp", "rock_large__lp", "pine__lp", "hero_tree__lp"):
        c = bpy.data.collections.get(name)
        if c is not None and name not in reach:
            vs = []
            for m in c.all_objects:
                if m.type == "MESH" and len(m.data.vertices):
                    co = np.empty(len(m.data.vertices) * 3)
                    m.data.vertices.foreach_get("co", co)
                    mm = np.array(m.matrix_world)
                    vs.append(co.reshape(-1, 3) @ mm[:3, :3].T + mm[:3, 3])
            if vs:
                a = np.concatenate(vs)
                reach[name] = [round(float(np.max(np.hypot(a[:, 0], a[:, 1]))), 3), round(float(np.max(a[:, 2])), 3)]
    out["dressing"], out["reach"] = dressing, reach
    path = os.path.join(folders()[1], "die_dump.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("DUMP", path, os.path.getsize(path), "bytes; body points", len(out["body"]), "; figures", {u: {n: len(p) for n, p in f.items()} for u, f in out["figures"].items()},
          "; sack", len(out["sack"]), "; rope", len(out["rope"]), "; dressing", len(dressing), "; reach", len(reach))


def clean_dump(us):
    """Numbers for the cleanup pass, measured outside Blender: out/work/table/clean_<first u>.json. At each u asked for
    (GG_STILLS, at most 12): every party figure's mesh points by piece (0.02 m cells) and its hips, chest and head
    bones (world head and the bone's forward, -Y of its own frame in the figure's terms); the goblin's points when
    shown. With GG_STILLS "goblin": his points in his root's own space (0.01 m cells) and his hands' bones through
    `shove` (every frame) and one loop of `scurry`, each clip alone at full weight."""
    import json
    import numpy as np
    bt = Beat()

    def pts_of(objs, deps, step):
        acc = {}
        for o in objs:
            if o.type != "MESH" or o.hide_viewport:
                continue
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            n = len(me.vertices)
            if n:
                co = np.empty(n * 3, dtype=np.float64)
                me.vertices.foreach_get("co", co)
                m = np.array(o.matrix_world)
                acc.setdefault(o.name.split(".")[0], []).append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            ev.to_mesh_clear()
        return {k: (np.unique(np.round(np.concatenate(v) / step).astype(np.int64), axis=0) * step).round(3).tolist() for k, v in acc.items()}
    out = {}
    if us == ["goblin"]:
        bt.show_him(True)
        bt.at.location, bt.at.rotation_euler = (0, 0, 0), (0, 0, 0)
        bpy.context.view_layer.update()
        import goblin_anim as gan
        inv = np.array(bt.at.matrix_world.inverted())
        for clip, frames in (("shove", range(0, gan.CLIPS["shove"][1] + 1)), ("scurry", range(0, gan.CLIPS["scurry"][1], 2))):   # bounded: 25 + 6 poses
            for fr in frames:
                bt.st.rig.pose({clip: (1.0, fr / FPS)})
                bpy.context.view_layer.update()
                deps = bpy.context.evaluated_depsgraph_get()
                deps.update()
                p = pts_of([o for o in bt.at.children_recursive], deps, 0.01)
                hands = {b: list(bt.rig.matrix_world @ bt.rig.pose.bones[b].head) for b in ("hand.l", "hand.r", "wrist.l", "wrist.r", "head") if b in bt.rig.pose.bones}
                out[f"{clip}:{fr}"] = dict(pts={k: (np.array(v) @ inv[:3, :3].T + inv[:3, 3]).round(3).tolist() for k, v in p.items()}, hands=hands)
        name = "clean_goblin.json"
    else:
        for u in [float(x) for x in us[:12]]:            # bounded: twelve poses
            bt.pose_u(u)
            deps = bpy.context.evaluated_depsgraph_get()
            deps.update()
            at = {}
            for who in RUN_ORDER:
                top, rig, _ = bt.party[who]
                bones = {}
                for b in ("hips", "chest", "head", "hand.l", "hand.r"):
                    pb = rig.pose.bones.get(b)
                    if pb is not None:
                        m = rig.matrix_world @ pb.matrix
                        bones[b] = dict(at=[round(v, 4) for v in m.translation], y=[round(v, 4) for v in m.to_3x3().col[1].normalized()], z=[round(v, 4) for v in m.to_3x3().col[2].normalized()])
                at[who] = dict(root=[round(v, 4) for v in top.location], yaw=round(math.degrees(top.rotation_euler.z), 3), bones=bones,
                               pts=pts_of([o for o in rig.children_recursive], deps, 0.02) if who in ("monk", "warlock") else {})
            if not bt.at.hide_render:
                at["goblin"] = dict(pts=pts_of([o for o in bt.at.children_recursive], deps, 0.02))
            out[f"{u:.3f}"] = at
        name = f"clean_{us[0]}.json"
    path = os.path.join(folders()[1], name)
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("CLEAN dump", path, os.path.getsize(path), "bytes;", len(out), "poses")


def run():
    if "cleandump" in STEPS:                             # the cleanup pass's numbers (GG_STILLS: u's, or "goblin")
        clean_dump(STILLS)
    if "diedump" in STEPS:                               # numbers for routing the roll-over outside Blender
        die_dump()
    if "dieplan" in STEPS:                               # the plan alone, as figures (nothing built)
        p = die_plan()
        for t in p["tips"]:
            print("TIP pivot", [round(v, 3) for v in t["pivot"]], "deg", round(math.degrees(t["angle"]), 2), "to", [round(v, 3) for v in t["centre"].xy])
        for u in (11.6, 12.19, 12.25, 12.3, 12.45, 12.6):
            m, s = die_at(u)
            print("AT", u, [round(v, 4) for v in m.translation], "lift", round(contact_lift(m, p["body"]), 5))
    if "shovedump" in STEPS:                             # his skin through the shove, and the die's pose, for measuring outside Blender
        import json
        import numpy as np
        bt = Beat()
        out = {}
        for u in (11.94, 11.98, 12.04, 12.09, 12.10, 12.11, 12.12, 12.15, 12.17, 12.19, 12.20, 12.21, 12.22, 12.24):     # bounded: fourteen poses
            bt.pose_u(u)
            deps = bpy.context.evaluated_depsgraph_get()
            deps.update()
            acc = []
            for o in [o for o in bt.at.children_recursive if o.type == "MESH" and not o.hide_viewport]:
                ev = o.evaluated_get(deps)
                me = ev.to_mesh()
                co = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", co)
                m = np.array(o.matrix_world)
                acc.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
                ev.to_mesh_clear()
            pts = np.unique(np.round(np.concatenate(acc) / 0.02).astype(np.int64), axis=0) * 0.02
            out[f"{u:.2f}"] = dict(pts=np.round(pts, 3).tolist(), die=[list(r) for r in bt.die.matrix_world], root=list(bt.at.location))
        path = os.path.join(folders()[1], "shove_dump.json")
        with open(path, "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        print("SHOVE dump", path, {u: len(v["pts"]) for u, v in out.items()})
    if "strikedump" in STEPS:                            # the blow's numbers for placing the fighter outside Blender
        import json
        import numpy as np
        bt = Beat()
        impact = KU["strike"][0] + 11 / 24 * (KU["strike"][1] - KU["strike"][0])
        bt.pose_u(impact)
        deps = bpy.context.evaluated_depsgraph_get()
        deps.update()

        def pts(objs):
            acc = []
            for o in objs:
                ev = o.evaluated_get(deps)
                me = ev.to_mesh()
                n = len(me.vertices)
                co = np.empty(n * 3)
                me.vertices.foreach_get("co", co)
                m = np.array(o.matrix_world)
                acc.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
                ev.to_mesh_clear()
            return np.concatenate(acc)
        top, rig, _ = bt.party["fighter"]
        meshes = [o for o in rig.children_recursive if o.type == "MESH"]
        blade = pts([o for o in meshes if o.name.startswith("pl_axe_blade")])
        haft = pts([o for o in meshes if o.name.startswith("pl_axe_haft")])
        stop, srig = bt.st.skel[0]
        sk = skull_of(srig)
        skel = pts([o for o in [stop] + list(stop.children_recursive) if o.type == "MESH"])
        head = skel[np.linalg.norm(skel - np.array(sk), axis=1) < 0.40]
        out = dict(u=impact, root=[*top.location], yaw=math.degrees(top.rotation_euler.z), blade=np.round(blade, 4).tolist(), haft=np.round(haft[::4], 4).tolist(),
                   skull_top=list(sk), head=np.round(head, 4).tolist(), eye=list(bt.cam.matrix_world.translation), skel_root=[*stop.matrix_world.translation])
        path = os.path.join(folders()[1], "strike_dump.json")
        with open(path, "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        print("STRIKE dump", path, "u", round(impact, 4), "root", [round(v, 3) for v in top.location], "yaw", round(out["yaw"], 2), "blade", len(blade), "head", len(head), "skull top", [round(v, 3) for v in sk])
    if "sackdump" in STEPS:                              # the sack's points as it lies empty (he is out) and full, by its `full` key
        import json
        import numpy as np
        bt = Beat()
        out = {}
        for name, w in (("empty", 0.0), ("full", 1.0)):
            sp = []
            for c in bt.sack_meshes + [c for c in bt.sack.instance_collection.all_objects if c.type == "MESH" and c not in bt.sack_meshes]:
                kb = c.data.shape_keys.key_blocks if c.data.shape_keys else None
                n = len(c.data.vertices)
                co = np.empty(n * 3)
                c.data.vertices.foreach_get("co", co)
                if kb is not None and "full" in kb:
                    full = np.empty(n * 3)
                    kb["full"].data.foreach_get("co", full)
                    co = co + (full - co) * w
                m = np.array(bt.sack.matrix_world @ c.matrix_world)
                sp.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            out[name] = np.round(np.unique(np.round(np.concatenate(sp) / 0.03).astype(np.int64), axis=0) * 0.03, 3).tolist()
        path = os.path.join(folders()[1], "sack_dump.json")
        with open(path, "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        print("SACK", path, {k: len(v) for k, v in out.items()}, {k: [round(min(p[2] for p in v), 2), round(max(p[2] for p in v), 2)] for k, v in out.items()})
    if "kstill" in STEPS:                                # a keyed check still: GG_STILLS="<name> <u>"
        keyed_still(STILLS[0], float(STILLS[1]))
    for step, fn in (("d20c", d20c_kit), ("d20csheet", d20c_sheet), ("d20cpush", d20c_push)):
        if step in STEPS:
            fn()
    if "dieb" in STEPS:
        die_kit()
    if "keyed" in STEPS:
        write_keyed()
    if "kchecks" in STEPS:
        keyed_checks()
    if "run1" in STEPS:
        run1(STILLS)
    if "party" in STEPS:
        build_party()
    if "sheet" in STEPS:
        sheet()
    if ("measure" in STEPS or "stills" in STEPS or "close" in STEPS) and STILLS:
        tab = Table()
        for name in STILLS:                              # bounded: the stills asked for
            note = stage(tab, name)
            if note:
                print("NOTE", name, {k: [round(v, 3) for v in p] if hasattr(p, "x") else round(p, 3) for k, p in note.items()})
            if "measure" in STEPS:
                measure(tab, name)
            if "stills" in STEPS:
                jpeg("stage_" + name)
            if "close" in STEPS:                         # a check crop round the action, into out/work/table only
                focus = Vector((SACK[0], SACK[1], 0.5)) if name == "dive" else Vector((-1.9, -0.6, 0.9)) if name == "runin" else \
                    Vector((*FREEZE["at"], 0.6)) if name == "freeze" else Vector((-0.9, -1.8, 0.9))
                chips.crop_on(focus, half=0.14, scale=200)
                chips.render(0, folder=folders()[1], name=f"stage_{name}_close.png", jpeg=False)
                chips.crop_off()
    if "sack" in STEPS:                                  # the sack with its "full" shape key into the kit (encounters_chip's own export)
        ec.export_sack()
    if "partyclips" in STEPS:
        party_clips()
    if "path" in STEPS:
        soles(Table())                                   # the island, for the routes round its furniture, and the party, for their soles
        write_path()
    if "checks" in STEPS:
        checks()
    if "targets" in STEPS:
        targets([float(u) for u in STILLS] if STILLS else [8.2, 8.6, 9.0, 9.4, 9.8, 10.0])
    if "film" in STEPS:
        film(*FILM)
    if "ready" in STEPS:
        ready_check()
    if "ropedebug" in STEPS:                             # which piece of the monk and the bard comes nearest the rope, and where
        bt = Beat()
        rope = el.solid([(o, o.matrix_world) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("rope")])
        deps = bpy.context.evaluated_depsgraph_get()
        for who, us in (("monk", (9.26, 9.28, 9.30, 9.32)), ("bard", (9.46, 9.48, 9.50, 9.52))):
            for u in us:
                bt.pose_u(u)
                deps.update()
                best = []
                for o in bt.party[who][1].children_recursive:
                    if o.type != "MESH":
                        continue
                    ev = o.evaluated_get(deps)
                    me = ev.to_mesh()
                    d, p = min(((rope.find_nearest(o.matrix_world @ v.co)[3] or 9.0), o.matrix_world @ v.co) for v in me.vertices)
                    ev.to_mesh_clear()
                    best.append((round(d, 3), o.name.split(".")[0], [round(x, 2) for x in p]))
                print("ROPE", who, u, sorted(best)[:2])
    if "clearmap" in STEPS:                              # the clearance the routes see, a digit a 0.2 m cell (tenths of a metre, 9 for more)
        Table()
        _, rope = solid_points()
        ks, kr = Clearance(), kd2(rope)
        for j in range(22, -19, -1):                     # bounded: y 4.4 down to -3.6
            y = j * 0.2
            row = "".join("r" if kr.find((x * 0.2, y, 0))[2] < 0.1 else str(min(9, int(ks(x * 0.2, y) * 10))) for x in range(-21, 9))
            print(f"CLR {y:5.1f} {row}")
    space = bpy.context.area.spaces.active
    space.shading.type = "SOLID"
    space.region_3d.view_perspective = "CAMERA"


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
