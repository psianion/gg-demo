"""Beat 4, the Encounters chip (u 6 to 8, plan 4c, stop 2): the goblin trots to the sack by the table, takes it by its
bottom and drags it backward onto the dirt right of the fire, heaves it up so three bundles of bones tumble out of its
mouth, flings it aside and hops back as they rise; he waves them into line and prods the nearest with his foot, and it
rattles apart and together again. One function of u (`beat`) says where everything is, on the island as
weather_chip.py leaves it at 6; the page plays what this writes. The second click (`monsters_off`) is not on the
scroll: he claps twice, they fold back into bundles and hop into the sack, and he stands it up where it lay.

    node live.mjs run encounters_chip.py GG_STEPS=sack GG_U=6 GG_VIEW=wide GG_FROM=0 GG_TO=0          the sack's neck: out/kit/sack__a.glb and its manifest entry
    node live.mjs run encounters_chip.py GG_STEPS=strips GG_CLIPS="scurry drag_sack" ...              a strip of each of his clips named, out/look/encounters
    node live.mjs run encounters_chip.py GG_STEPS=clips ...                                          the 25 clips that were there before, new file against old
    node live.mjs run encounters_chip.py GG_STEPS=path ...                                           out/kit/chips.json, and its checks
    node live.mjs run encounters_chip.py GG_STEPS=checks ...                                         feet, face, clearances and skull gaps along the beat
    node live.mjs run encounters_chip.py GG_STEPS="stand render close" GG_U="6.15 6.45" ...          out/look/encounters/chip_u6.15.png (and _close)
    node live.mjs run encounters_chip.py GG_STEPS=off GG_U=0.5 ...                                   monsters_off at that share of its length, wide and close
    node live.mjs run encounters_chip.py GG_STEPS=film GG_VIEW=wide GG_FROM=0 GG_TO=48 GG_U=6        frames of a film of u 6 to 8 at an even pace,
                                                                                                     out/work/encounters_film/<view>/f_0000.png

Pass every GG_ value each time: the open session remembers the last ones. Run after goblin_lp.py GG_STEPS=kit (his 31
clips), skeleton_lp.py GG_STEPS="build clips kit" and this file's `sack`.

chips.json then holds three beats. `scroll` runs from 2 to 8 at 100 samples a unit: up to 6.00 exactly as the file
before it (out/kit_before_encounters), every track the earlier beats have held at its u 6 value after it, and this
beat from 6.01. New tracks: `sack` (the kit sack's origin, x y z, and its turn as a quaternion qw qx qy qz, island
axes as everything else) and `monsters`, three of them, each with the same place and turn, `size` (0 is not there:
in the sack), `sockets` (0 to 1, the eyes' flare) and `clips` as the goblin's (w, t: weight and seconds into the
skeleton's own clip). `takes` has the five before and monsters_on (6.00 to 7.25, along its own progress like the
others) and monsters_off (its own progress only: `u` is null). `encounters` holds the rest: the monsters' spots for
the page's rings and nameplates, the row, the sack's geometry. `night.sockets` is the eyes' glow at full night.
"""
import bisect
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

STEPS = os.environ.get("GG_STEPS", "path").split()
AT_US = [float(u) for u in os.environ.get("GG_U", "6").split()]
VIEW = os.environ.get("GG_VIEW", "wide")
FROM, TO = int(os.environ.get("GG_FROM", "0")), int(os.environ.get("GG_TO", "0"))
CLIPS_ASKED = os.environ.get("GG_CLIPS", "").split()
for key, value in (("GG_STEPS", ""), ("GG_U", "3.89"), ("GG_VIEW", "wide"), ("GG_FROM", "0"), ("GG_TO", "0"), ("GG_STILLS", ""), ("GG_CLOSE", "0")):
    os.environ[key] = value                              # chips.py and encounters_look.py run their own steps when read: none
import chips  # noqa: E402

importlib.reload(chips)
import skeleton_lp  # noqa: E402

importlib.reload(skeleton_lp)
import encounters_look as el  # noqa: E402

from dock import clamp, heading, seg, smooth, turn_to  # noqa: E402

FIRST, LAST = 6.00, 8.00
PER_U = chips.PER_U
TAKES = dict(monsters_on=(6.00, 7.25))
OUT = "encounters"
FILM_FRAMES, FILM_FPS = 336, 24
S0 = None                                                # the skeleton's metres to a rig unit at full size (read from its file)

# Where things are, island metres and degrees (yaw 0 faces the camera, 90 faces +X). He stays at yaw 62 to 70 while he
# works: right of the camera's axis his line of sight is already turned 10 to 18 degrees further away.
G = (3.00, -0.86)                                        # at the sack, its -X side
T = (1.60, -1.05)                                        # the tip
H = (1.40, -1.25)                                        # hopped back from the tip
YAW = dict(G=68.0, T=66.0, H=62.0, N=68.0, B=55.0)      # B: idle_alive's look round would take his face past profile at 68
NUDGE_WALK, NUDGE_GAP, NUDGE_BACK = 0.50, 0.64, 0.30 # his walk up from H along his facing; how far short of the nearest he stops; his hop back


def ahead(p, yaw, d):
    a = math.radians(yaw)
    return (p[0] + math.sin(a) * d, p[1] - math.cos(a) * d)


N = ahead(H, YAW["N"], NUDGE_WALK)                       # where he prods from
B = ahead(N, YAW["N"], -NUDGE_BACK)                      # where the nudge's hop leaves him
# The row: the first straight ahead of him at the nudge, far enough that its skull clears his hood; the three 0.95 m
# apart across the screen and nearly level in depth, so their skulls clear each other by more than 0.12 m as the dock
# camera sees them, through the sway and the rattle (checks); the last is past the table's end
_R1 = ahead(N, YAW["N"], NUDGE_GAP)
ROW = [(_R1[0], _R1[1], -25.0), (_R1[0] + 0.95, _R1[1] + 0.05, -38.0), (_R1[0] + 1.90, _R1[1] + 0.10, -32.0)]     # the first more to the camera: its skull's face clears his hood
RISE = [(2.30, -1.45, 10.0), (3.15, -1.30, -20.0), (4.05, -1.35, 15.0)]     # where each bundle lands and rises, facing about the camera
EMPTY = (1.95, -0.50, 90.0, 60.0)                        # the flung sack: its middle, yaw (mouth toward +X) and how far it lies rolled on its side
IDLE_PHASE = (0.0, 0.7, 1.3)                             # seconds: the three idles out of step
FLIGHT = 0.40                                            # seconds a bundle tumbles from the mouth to the turf
BUNDLE = 0.55                                            # a bundle's size; it grows to 1 as it rises

# The rows: from which u, the clip, the fade into it (centre, width). A row runs to the next one's start.
ROWS = [
    (6.00, "idle_alive", None, None),                    # weather_chip's last row goes on; his ears go up and he turns to the sack
    (6.03, "scurry", 6.04, 0.03),                        # P0 to G
    (6.37, "pick_up", 6.375, 0.02),                      # played from PICK[0] to PICK[1] seconds: down, the grab, up with it
    (6.47, "drag_sack", 6.475, 0.02),                    # G to T, backward
    (6.82, "tip_sack", 6.825, 0.02),                     # the hop back to H in its frames TIP_HOP
    (7.14, "idle_alive", 7.145, 0.02),                   # watching them rise
    (7.25, "line_up", 7.255, 0.02),                      # they shuffle from RISE to ROW
    (7.42, "walk", 7.425, 0.02),                         # H to N
    (7.54, "nudge", 7.545, 0.02),                        # the hop back to B in its frames NUDGE_HOP
    (7.78, "dust_hands", 7.785, 0.02),
    (7.90, "idle_alive", 7.905, 0.03),
]
PICK = (0.20, 1.46)                                      # the part of pick_up played: from the look down to the find held at his chest
GRAB = (0.90, 1.35)                                      # pick_up seconds over which the sack comes into his hands
LINE_UP = (7.25, 7.42)


def lerp(a, b, k):
    return a + (b - a) * k


def vlerp(a, b, k):
    return tuple(lerp(x, y, k) for x, y in zip(a, b))


def ga():
    import goblin_anim
    return goblin_anim


def ground(x, y):
    import world_assets as wa
    return wa.ground(x, y)


def table():
    return [(a, b, clip, c, f) for (a, clip, c, f), b in zip(ROWS, [r[0] for r in ROWS[1:]] + [LAST])]


def row(clip, nth=0):
    """(a, b) of the nth row playing that clip."""
    return [(a, b) for a, b, name, c, f in table() if name == clip][nth]


def u_of(clip, frame, nth=0):
    """The u at which a frame of a one-shot row comes."""
    a, b = row(clip, nth)
    return a + (b - a) * frame / ga().CLIPS[clip][1]


# ---------------------------------------------------------------- where the earlier beats leave things
_before = {}


def before():
    """The file before this beat (out/kit_before_encounters/chips.json), read once a run."""
    if not _before:
        import kit
        with open(os.path.join(kit.OUT, "kit_before_encounters", "chips.json")) as fh:
            _before["file"] = json.load(fh)
        s = _before["file"]["scroll"]
        g = s["goblin"]
        _before["goblin"] = dict(x=g["x"][-1], y=g["y"][-1], z=g["z"][-1], yaw=g["yaw"][-1])
        _before["times"] = {name: c["t"][-1] for name, c in s["clips"].items()}
    return _before


# ---------------------------------------------------------------- where he goes
def p0():
    g = before()["goblin"]
    return (g["x"], g["y"]), g["yaw"]


def walker(u):
    """His spot and turn at u, and whether a named hop is moving him."""
    a0, yaw0 = p0()
    sc, dr, tp, wk, nd = row("scurry"), row("drag_sack"), row("tip_sack"), row("walk"), row("nudge")
    toward = heading(a0, G)
    hop = None
    if u < sc[1]:
        k = chips.glide(seg(u, *sc))
        at = vlerp(a0, G, k)
        yaw = turn_to(turn_to(yaw0, toward, chips.glide(seg(u, FIRST, FIRST + 0.06), 0.3)), YAW["G"], chips.glide(seg(u, sc[1] - 0.05, sc[1]), 0.3))
    elif u < dr[0]:
        at, yaw = G, YAW["G"]
    elif u < tp[0]:
        k = chips.glide(seg(u, *dr))
        at, yaw = vlerp(G, T, k), lerp(YAW["G"], YAW["T"], k)
    elif u < wk[0]:
        h0, h1 = u_of("tip_sack", ga().TIP_HOP[0]), u_of("tip_sack", ga().TIP_HOP[1])
        k = smooth(seg(u, h0, h1))
        at, yaw = vlerp(T, H, k), lerp(YAW["T"], YAW["H"], k)
        hop = "tip_sack" if h0 <= u <= h1 + 0.01 else None
    elif u < nd[0]:
        k = chips.glide(seg(u, *wk))
        at, yaw = vlerp(H, N, k), lerp(YAW["H"], YAW["N"], smooth(seg(u, wk[0], wk[0] + 0.06)))
    else:
        h0, h1 = u_of("nudge", ga().NUDGE_HOP[0]), u_of("nudge", ga().NUDGE_HOP[1])
        k = smooth(seg(u, h0, h1))
        dh = row("dust_hands")
        at, yaw = vlerp(N, B, k), lerp(YAW["N"], YAW["B"], smooth(seg(u, dh[0], dh[0] + 0.08)))
        hop = "nudge" if h0 <= u <= h1 + 0.01 else None
    return at, yaw, under(at, yaw), hop


def under(at, yaw):
    """The turf under him: its highest point under his feet, so neither foot goes into a rise of the ground."""
    a = math.radians(yaw)
    f, s = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
    return max(ground(at[0] + f[0] * df + s[0] * ds, at[1] + f[1] * df + s[1] * ds) for df in (-0.10, 0.0, 0.12) for ds in (-0.08, 0.08))


def distance(u, clip):
    """Metres walked in the row playing a stepped clip by u."""
    a0, _ = p0()
    if clip == "scurry":
        return math.dist(a0, G) * chips.glide(seg(u, *row("scurry")))
    if clip == "drag_sack":
        return math.dist(G, T) * chips.glide(seg(u, *row("drag_sack")))
    return math.dist(H, N) * chips.glide(seg(u, *row("walk")))


def times(u):
    """Each of his clips' own time at u, seconds: the earlier beats' as they left them, idle_alive and walk going on."""
    import dock
    g = ga()
    base = before()["times"]
    out = dict(base)
    out["idle_alive"] = base["idle_alive"] + chips.STAND_PACE * sum(clamp(u, a, b) - a for a, b, clip, c, f in table() if clip == "idle_alive")
    out["walk"] = base.get("walk", 0.0) + distance(u, "walk") / dock.WALK_SPEED
    out["scurry"] = distance(u, "scurry") / g.SCURRY_SPEED
    out["drag_sack"] = distance(u, "drag_sack") / g.DRAG_SPEED
    out["pick_up"] = PICK[0] + (PICK[1] - PICK[0]) * seg(u, *row("pick_up")) if u >= row("pick_up")[0] else base.get("pick_up", 0.0)
    for a, b, clip, c, f in table():
        if clip in ("idle_alive", "walk", "scurry", "drag_sack", "pick_up"):
            continue
        if u >= a or clip not in out:
            out[clip] = seg(u, a, b) * g.CLIPS[clip][1] / g.FPS
    return out


def clock(u):
    """Seconds into the beat at u with every clip at its own speed."""
    import dock
    g = ga()
    total = chips.STAND_PACE * sum(clamp(u, a, b) - a for a, b, clip, c, f in table() if clip == "idle_alive")
    total += distance(u, "scurry") / g.SCURRY_SPEED + distance(u, "drag_sack") / g.DRAG_SPEED + distance(u, "walk") / dock.WALK_SPEED
    total += (PICK[1] - PICK[0]) * seg(u, *row("pick_up"))
    for a, b, clip, c, f in table():
        if clip not in ("idle_alive", "walk", "scurry", "drag_sack", "pick_up"):
            total += seg(u, a, b) * g.CLIPS[clip][1] / g.FPS
    return total


def weights(u):
    rows = table()
    faded = [1.0] + [smooth((u - c) / f + 0.5) for a, b, name, c, f in rows[1:]] + [0.0]
    w = [faded[i] * (1 - faded[i + 1]) for i in range(len(rows))]
    total = sum(w) or 1.0
    out = {}
    for (a, b, name, c, f), x in zip(rows, w):
        out[name] = out.get(name, 0.0) + x / total
    return out


# ---------------------------------------------------------------- the sack
_sack = {}


def sack_geom():
    """The kit sack's own numbers, from out/kit/sack__a.blend: its bottom end (held), its mouth, its middle, half its
    thickness and its corners, in its own space; and its home matrix from the layout."""
    if not _sack:
        import kit
        import world_assets as wa
        path = os.path.join(wa.KIT, "sack__a.blend")
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.collections = ["sack__a"]
        col = dst.collections[0]
        body = [o for o in col.all_objects if o.type == "MESH" and not o.name.startswith("sack_neck") and not o.name.startswith("sack_tie")]
        neck = [o for o in col.all_objects if o.type == "MESH" and o.name.startswith("sack_neck")]
        pts = [o.matrix_world @ v.co for o in body for v in o.data.vertices]
        allp = pts + [o.matrix_world @ v.co for o in neck for v in o.data.vertices]
        lo = Vector([min(p[i] for p in allp) for i in range(3)])
        hi = Vector([max(p[i] for p in allp) for i in range(3)])
        blo = Vector([min(p[i] for p in pts) for i in range(3)])
        bhi = Vector([max(p[i] for p in pts) for i in range(3)])
        mid = (blo + bhi) / 2
        npts = [o.matrix_world @ v.co for o in neck for v in o.data.vertices]
        mouth = Vector((sum(p.x for p in npts) / len(npts), lo.y, sum(p.z for p in npts) / len(npts))) if npts else Vector((mid.x, lo.y, mid.z))
        with open(os.path.join(wa.KIT, "layout.json")) as fh:
            home = next(i for i in json.load(fh)["instances"] if i["slot"] == "sack")
        _sack.update(held=Vector((mid.x, bhi.y - 0.05, mid.z)), mouth=mouth, mid=mid, half=(bhi.z - blo.z) / 2,
                     corners=[Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)],
                     home=Matrix.Translation(home["pos"]) @ Matrix.Rotation(math.radians(home["yaw"]), 4, "Z") @ Matrix.Scale(home.get("scale", 1.0), 4),
                     size=[round(v, 3) for v in (hi - lo)])
        for o in list(col.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(col)
    return _sack


def sack_by(held, mouth_dir, roll=0.0):
    """The sack's matrix with its bottom end at `held` and its length running from there along `mouth_dir`."""
    sg = sack_geom()
    own = (sg["mouth"] - sg["held"]).normalized()
    q = own.rotation_difference(Vector(mouth_dir).normalized())
    q = Quaternion(Vector(mouth_dir).normalized(), math.radians(roll)) @ q
    r = q.to_matrix().to_4x4()
    return Matrix.Translation(Vector(held) - r.to_3x3() @ sg["held"]) @ r


def rest_on_turf(m):
    """The same matrix let down or lifted so its lowest corner is on the turf under its middle."""
    sg = sack_geom()
    low = min((m @ c).z for c in sg["corners"])
    mid = m @ sg["mid"]
    return Matrix.Translation((0, 0, ground(mid.x, mid.y) - low)) @ m


def empty_sack(roll=None):
    x, y, yaw, rolled = EMPTY
    sg = sack_geom()
    a = math.radians(yaw)
    along = Vector((math.sin(a), -math.cos(a), 0))
    m = sack_by(Vector((x, y, 0.3)) - along * (sg["mouth"] - sg["held"]).length / 2, along, rolled if roll is None else roll)
    return rest_on_turf(m)


def blend_m(a, b, k):
    la, qa, sa = a.decompose()
    lb, qb, sb = b.decompose()
    return Matrix.LocRotScale(la.lerp(lb, k), qa.slerp(qb, k), sa.lerp(sb, k))


def to_world(at, yaw, z, v):
    """A point of his own space (rig units) at his root, island metres."""
    import world_assets as wa
    return Vector((at[0], at[1], z)) + Matrix.Rotation(math.radians(yaw), 3, "Z") @ (Vector(v) * wa.GOBLIN_SCALE)


def hands_of(clip, t):
    """The middle of his two hand targets in a clip at t, his own space (both are led in it, 'world')."""
    c = ga().CLIPS[clip][0](t)
    return (Vector(c["arm_l"]["off"]) + Vector(c["arm_r"]["off"])) / 2


def trailing(held):
    """The sack with its bottom in his hands and its mouth end on the turf behind, along +X."""
    sg = sack_geom()
    length, half = (sg["mouth"] - sg["held"]).length, sg["half"]
    drop = max(0.0, held.z - ground(held.x, held.y) - half)
    run = math.sqrt(max(length ** 2 - drop ** 2, 0.01))
    end = held + Vector((run, 0, 0))
    end.z = ground(end.x, end.y) + half
    return sack_by(held, end - held)


def sack_at(u):
    """The sack's matrix at u: home; coming into his hands as he lifts it; trailing from his hands as he drags it;
    heaved up mouth down and shaken; flung aside onto the turf."""
    sg = sack_geom()
    g = ga()
    pk, tp = row("pick_up"), row("tip_sack")
    if u < pk[0]:
        return sg["home"]
    fr = times(u)["tip_sack"] * g.FPS if u >= tp[0] else 0.0
    if fr >= g.TIP_FLING:                                # flung aside: up and over onto the turf
        k = smooth((fr - g.TIP_FLING) / 10)
        start = sack_at(tp[0] + (tp[1] - tp[0]) * (g.TIP_FLING - 0.01) / g.CLIPS["tip_sack"][1])
        m = blend_m(start, empty_sack(), k)
        return Matrix.Translation((0, 0, 0.45 * 4 * k * (1 - k))) @ m
    at, yaw, z, _ = walker(u)
    w, t = weights(u), times(u)
    holders = [(w.get("pick_up", 0.0), hands_of("pick_up", t["pick_up"])), (w.get("drag_sack", 0.0), hands_of("drag_sack", t["drag_sack"])),
               (w.get("tip_sack", 0.0), hands_of("tip_sack", t["tip_sack"] if u >= tp[0] else 0.0))]
    total = sum(x for x, _ in holders) or 1.0
    held = to_world(at, yaw, z, sum((v * (x / total) for x, v in holders), Vector())) + Matrix.Rotation(math.radians(yaw), 3, "Z") @ Vector((0, -0.03, 0))
    m = trailing(held)
    if u < pk[1]:
        return blend_m(sg["home"], m, smooth((t["pick_up"] - GRAB[0]) / (GRAB[1] - GRAB[0])))
    if u >= tp[0]:                                       # heaved up and shaken, mouth down toward +X
        wob = math.sin(g.TAU * (fr - 22) / 8) * g.K(fr, [(20, 0), (23, 1), (42, 1), (45, 0)])
        m = blend_m(m, sack_by(held, Vector((1.0 + 0.2 * wob, 0, -1))), smooth((fr - 6) / 14))
    return m


def largest(a, b, path=""):
    """The largest difference between two JSON values of the same shape, and where (as weather_chip.py's)."""
    if isinstance(a, dict):
        worst = (0.0, path)
        for k in a:
            if k not in b:
                return (float("inf"), f"{path}/{k} missing")
            worst = max(worst, largest(a[k], b[k], f"{path}/{k}"), key=lambda w: w[0])
        return worst
    if isinstance(a, list):
        if len(a) != len(b):
            return (float("inf"), f"{path} length {len(a)} against {len(b)}")
        worst = (0.0, path)
        for i, (x, y) in enumerate(zip(a, b)):
            worst = max(worst, largest(x, y, f"{path}[{i}]"), key=lambda w: w[0])
        return worst
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return (abs(a - b), path)
    return (0.0, path) if a == b else (float("inf"), f"{path}: {a!r} against {b!r}")


# ---------------------------------------------------------------- the monsters
def skel_scale():
    global S0
    if S0 is None:
        import kit
        with open(os.path.join(kit.OUT, "kit", "manifest.json")) as fh:
            S0 = 1 / json.load(fh)["slots"]["skeleton"]["variants"]["a"]["units_per_metre"]
    return S0


def drops():
    """The u at which each bundle leaves the sack's mouth."""
    return [u_of("tip_sack", f) for f in ga().TIP_SHAKES]


def mouth_at(u):
    sg = sack_geom()
    return sack_at(u) @ sg["mouth"]


def u_after(u0, seconds):
    """The u that comes `seconds` of clock after u0 (bounded search along the scroll)."""
    c0 = clock(u0) + seconds
    lo, hi = u0, LAST
    for _ in range(40):                                  # bounded bisection
        mid = (lo + hi) / 2
        if clock(mid) < c0:
            lo = mid
        else:
            hi = mid
    return hi


_events = {}


def events():
    """Each monster's moments, in u: out of the mouth, on the turf, risen (rise's end); the prod."""
    if not _events:
        g = ga()
        out = []
        for i, d in enumerate(drops()):
            land = u_after(d, FLIGHT)
            rise = u_after(land, 0.10)
            out.append(dict(drop=d, land=land, rise=rise, up=u_after(rise, skeleton_lp.SK_CLIPS["rise"][1] / skeleton_lp.FPS)))
        _events["each"] = out
        _events["prod"] = u_of("nudge", g.NUDGE_PROD)
    return _events


def monster(i, u):
    """Monster i at u: matrix of its handle (feet origin), size, sockets and its clips {name: (w, t)}."""
    e = events()["each"][i]
    S = skel_scale()
    sk = skeleton_lp.SK_CLIPS
    clips = {n: (0.0, 0.0) for n in sk}
    rx, ry, ryaw = RISE[i]
    fx, fy, fyaw = ROW[i]
    if u < e["drop"]:
        return Matrix.Identity(4), 0.0, 0.0, dict(clips, bundle=(1.0, 0.0))
    if u < e["land"]:                                     # tumbling from the mouth to its spot
        k = (clock(u) - clock(e["drop"])) / FLIGHT
        start = mouth_at(e["drop"]) + Vector((0.16, 0, -0.10))           # out past the mouth, clear of his raised arms
        ball = Matrix.Rotation(math.radians(ryaw), 3, "Z") @ (Vector(skeleton_lp.BALL) * S * BUNDLE)
        end = Vector((rx, ry, ground(rx, ry))) + ball
        centre = start.lerp(end, k) + Vector((0, 0, (0.15 + 0.20 * (end - start).length) * 4 * k * (1 - k)))     # high enough to clear one already down
        way = (end - start)
        axis = Vector((-way.y, way.x, 0)).normalized() if way.length > 0.01 else Vector((1, 0, 0))
        turns = max(1, round(way.length / 0.55))
        spin = Matrix.Rotation(-math.tau * turns * (1 - (1 - k) ** 2), 4, axis)
        r = spin @ Matrix.Rotation(math.radians(ryaw), 4, "Z")
        m = Matrix.Translation(centre - r.to_3x3() @ (Vector(skeleton_lp.BALL) * S * BUNDLE)) @ r
        return m, BUNDLE, 0.0, dict(clips, bundle=(1.0, clock(u) - clock(e["drop"])))
    # on the turf: bundle, rise, idle; shuffling from RISE to ROW in line_up; the first rattles at the prod
    k = smooth(seg(u, *LINE_UP))
    x, y, yaw = lerp(rx, fx, k), lerp(ry, fy, k), turn_to(ryaw, fyaw, k)
    m = Matrix.Translation((x, y, ground(x, y))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    since_rise = clock(u) - clock(e["rise"])
    rise_len = sk["rise"][1] / skeleton_lp.FPS
    size = BUNDLE + (1 - BUNDLE) * smooth(since_rise / (0.8 * rise_len))
    flare = 0.0
    if u < e["rise"]:
        clips["bundle"] = (1.0, clock(u) - clock(e["drop"]))
        return m, size, flare, clips
    up = clamp(since_rise / 0.12)                        # the bundle hands over to the rise over a few frames
    clips["bundle"] = (1 - up, clock(u) - clock(e["drop"]))
    rise_w = up * (1 - clamp((since_rise - rise_len) / 0.15))
    clips["rise"] = (rise_w, min(since_rise, rise_len))
    flare = math.exp(-((since_rise - 0.55) / 0.35) ** 2)
    rest = 1 - clips["bundle"][0] - rise_w
    idle_t = max(0.0, since_rise - rise_len) + IDLE_PHASE[i]
    shuffle = math.sin(math.pi * seg(u, *LINE_UP)) if LINE_UP[0] <= u <= LINE_UP[1] else 0.0
    shuffle = min(1.0, 2.2 * shuffle)
    clips["idle"] = (rest * (1 - shuffle), idle_t)
    clips["shuffle"] = (rest * shuffle, clock(u) - clock(LINE_UP[0]) if u >= LINE_UP[0] else 0.0)
    if i == 0 and u >= events()["prod"]:
        since = clock(u) - clock(events()["prod"])
        rl = sk["rattle"][1] / skeleton_lp.FPS
        rw = clamp(since / 0.08) * (1 - clamp((since - rl) / 0.2))
        clips = {n: (w * (1 - rw), t) for n, (w, t) in clips.items()}
        clips["rattle"] = (rw, min(since, rl))
        flare = max(flare, math.exp(-((since - 0.35) / 0.4) ** 2))
    return m, size, flare, clips


# ---------------------------------------------------------------- the beat
def beat(u):
    """Everything of the Encounters chip at u, as the page plays it."""
    u = clamp(u, FIRST, LAST)
    at, yaw, z, hop = walker(u)
    w, t = weights(u), times(u)
    names = set(t) | set(w)
    mons = []
    for i in range(3):
        m, size, flare, clips = monster(i, u)
        mons.append(dict(m=m, size=size, sockets=flare, clips=clips))
    return dict(goblin=dict(x=at[0], y=at[1], z=z, yaw=yaw), hop=hop, clips={n: (w.get(n, 0.0), t.get(n, 0.0)) for n in names},
                sack=sack_at(u), monsters=mons)


def mat_out(m, size=1.0):
    loc, q, _ = m.decompose()
    return dict(x=loc.x, y=loc.y, z=loc.z, qw=q.w, qx=q.x, qy=q.y, qz=q.z)


def track(samples, state, last=None):
    """A list of states (from `state(sample)`) as lists: the goblin, his clips, the sack and the three monsters."""
    out = dict(goblin=dict(x=[], y=[], z=[], yaw=[]), clips={}, sack={k: [] for k in ("x", "y", "z", "qw", "qx", "qy", "qz")},
               monsters=[dict(clips={}, size=[], sockets=[], **{k: [] for k in ("x", "y", "z", "qw", "qx", "qy", "qz")}) for _ in range(3)])
    n = 0
    for s in samples:
        b = state(s)
        g = b["goblin"]
        last = g["yaw"] if last is None else turn_to(last, g["yaw"], 1.0)
        for k in ("x", "y", "z"):
            out["goblin"][k].append(round(g[k], 4))
        out["goblin"]["yaw"].append(round(last, 3))
        for name, (w, tt) in b["clips"].items():
            c = out["clips"].setdefault(name, dict(w=[0.0] * n, t=[0.0] * n))
            c["w"].append(round(w, 4))
            c["t"].append(round(tt, 4))
        for name, c in out["clips"].items():
            if len(c["w"]) < n + 1:
                c["w"].append(0.0)
                c["t"].append(c["t"][-1] if c["t"] else 0.0)
        for k, v in mat_out(b["sack"]).items():
            out["sack"][k].append(round(v, 4))
        for mo, mb in zip(out["monsters"], b["monsters"]):
            for k, v in mat_out(mb["m"]).items():
                mo[k].append(round(v, 4))
            mo["size"].append(round(mb["size"], 4))
            mo["sockets"].append(round(mb["sockets"], 4))
            for name, (w, tt) in mb["clips"].items():
                c = mo["clips"].setdefault(name, dict(w=[0.0] * n, t=[0.0] * n))
                c["w"].append(round(w, 4))
                c["t"].append(round(tt, 4))
        n += 1
    return out


# ---------------------------------------------------------------- the second click
def off_parts():
    """monsters_off's moments, seconds from the click."""
    import dock
    g = ga()
    clap_len = g.CLIPS["clap"][1] / g.FPS
    fold_len = skeleton_lp.SK_CLIPS["rise"][1] / skeleton_lp.FPS
    folds = [0.50 + 0.35 * i for i in range(3)]
    hop_len = 0.45
    walk_from = max(clap_len, folds[-1] + fold_len + hop_len) + 0.05
    beside = off_spot()
    walk_len = math.dist(B, beside) / g.SCURRY_SPEED     # he trots over: the walk would take 3 s
    pick_from = walk_from + walk_len
    end = pick_from + (PICK[1] - PICK[0]) + 0.2
    return dict(clap=(0.0, clap_len), folds=folds, fold_len=fold_len, hop_len=hop_len, walk=(walk_from, pick_from), pick=(pick_from, pick_from + PICK[1] - PICK[0]), end=end)


def off_spot():
    """Where he stands to set the sack upright: at its -X end, as he stood at the tip."""
    x, y, _, _ = EMPTY
    return ahead((x, y), YAW["T"], -0.45)


def off_state(s):
    """Everything at s seconds after the second click (from the scroll's state at u 8)."""
    p = off_parts()
    if "end" not in _events:
        _events["end"] = beat(LAST)
    end = _events["end"]
    t0 = times(LAST)
    clips, w = {n: (0.0, tt) for n, (_, tt) in end["clips"].items()}, {}
    at, yaw = B, YAW["B"]
    beside = off_spot()
    if s < p["clap"][1]:
        w["clap"] = 1.0
    elif s < p["walk"][0]:
        w["idle_alive"] = 1.0
    elif s < p["walk"][1]:
        k = chips.glide(seg(s, *p["walk"]))
        at, yaw = vlerp(B, beside, k), turn_to(YAW["B"], heading(B, beside), smooth(seg(s, p["walk"][0], p["walk"][0] + 0.3)))
        w["scurry"] = 1.0
    else:
        at, yaw = beside, turn_to(heading(B, beside), YAW["T"], smooth(seg(s, p["pick"][0], p["pick"][0] + 0.3)))
        w["pick_up" if s < p["pick"][1] else "idle_alive"] = 1.0
    for n in w:
        if n == "clap":
            tt = s
        elif n == "scurry":
            tt = t0["scurry"] + math.dist(B, at) / ga().SCURRY_SPEED
        elif n == "pick_up":
            tt = PICK[0] + (s - p["pick"][0])
        else:
            tt = t0["idle_alive"] + s
        clips[n] = (w[n], tt)
    # the sack: lying rolled where it was flung, set upright where it lay as he lifts it
    lying = empty_sack()
    upright = empty_sack(roll=0.0)
    k = smooth(((s - p["pick"][0]) + PICK[0] - GRAB[0]) / (GRAB[1] - GRAB[0])) if s >= p["pick"][0] else 0.0
    sack = blend_m(lying, upright, k)
    sg = sack_geom()
    mouth = lying @ sg["mouth"]
    mons = []
    S = skel_scale()
    for i in range(3):
        m0 = end["monsters"][i]
        fold0, fl, hl = p["folds"][i], p["fold_len"], p["hop_len"]
        cl = {n: (0.0, 0.0) for n in skeleton_lp.SK_CLIPS}
        idle_t = m0["clips"]["idle"][1] + s
        if s < fold0:
            cl["idle"] = (1.0, idle_t)
            mons.append(dict(m=m0["m"], size=1.0, sockets=0.0, clips=cl))
            continue
        if s < fold0 + fl:                               # rise played backward: it folds
            k = (s - fold0) / fl
            cl["rise"] = (1.0, fl * (1 - k))
            mons.append(dict(m=m0["m"], size=1.0 - (1 - BUNDLE) * smooth(k), sockets=0.8 * math.sin(math.pi * k), clips=cl))
            continue
        if s < fold0 + fl + hl:                          # a hop into the sack's mouth, shrinking into it
            k = (s - fold0 - fl) / hl
            loc, q, _ = m0["m"].decompose()
            yaw0 = q.to_euler().z
            ball = Matrix.Rotation(yaw0, 3, "Z") @ (Vector(skeleton_lp.BALL) * S * BUNDLE)
            start = loc + ball
            centre = start.lerp(mouth, k) + Vector((0, 0, 0.45 * 4 * k * (1 - k)))
            size = BUNDLE * (1 - 0.7 * smooth(k))
            r = Matrix.Rotation(-math.tau * smooth(k), 4, Vector((0, 1, 0))) @ Matrix.Rotation(yaw0, 4, "Z")
            m = Matrix.Translation(centre - r.to_3x3() @ (Vector(skeleton_lp.BALL) * S * size)) @ r
            cl["bundle"] = (1.0, s - fold0 - fl)
            mons.append(dict(m=m, size=size, sockets=0.0, clips=cl))
            continue
        cl["bundle"] = (1.0, 0.0)
        mons.append(dict(m=Matrix.Translation(mouth), size=0.0, sockets=0.0, clips=cl))
    return dict(goblin=dict(x=at[0], y=at[1], z=ground(*at), yaw=yaw), clips=clips, sack=sack, monsters=mons)


# ---------------------------------------------------------------- the takes and the file
def take_on(scroll_yaw):
    u0, u1 = TAKES["monsters_on"]
    n = round((u1 - u0) * 2000)
    us = [lerp(u0, u1, i / n) for i in range(n + 1)]
    secs = [clock(u) for u in us]
    long = secs[-1] - secs[0]
    count = round(long * chips.RATE)
    at = []
    for k in range(count + 1):
        want = secs[0] + long * k / count
        j = min(max(bisect.bisect_left(secs, want), 1), n)
        gap = secs[j] - secs[j - 1]
        at.append(lerp(us[j - 1], us[j], (want - secs[j - 1]) / gap if gap > 0 else 0.0))
    out = track(at, beat, scroll_yaw)
    out["clips"] = {c: v for c, v in out["clips"].items() if any(v["w"])}
    g = out["goblin"]
    to_sack = clock(row("pick_up")[0]) - clock(u0)
    return dict(span=[u0, u1], seconds=round(long, 3), to_sack=round(to_sack, 3), rate=chips.RATE,
                entry=dict(x=g["x"][0], y=g["y"][0], z=g["z"][0], yaw=g["yaw"][0]), u=[round(u, 4) for u in at], **out)


def take_off(scroll_yaw):
    p = off_parts()
    count = round(p["end"] * chips.RATE)
    ss = [p["end"] * k / count for k in range(count + 1)]
    out = track(ss, off_state, scroll_yaw)
    out["clips"] = {c: v for c, v in out["clips"].items() if any(v["w"])}
    g = out["goblin"]
    return dict(span=None, seconds=round(p["end"], 3), rate=chips.RATE, entry=dict(x=g["x"][0], y=g["y"][0], z=g["z"][0], yaw=g["yaw"][0]),
                u=None, progress=[round(s / p["end"], 4) for s in ss], cues=dict(claps=[round(f / ga().FPS, 3) for f in ga().CLAPS],
                folds=[round(f, 3) for f in p["folds"]], walk=[round(v, 3) for v in p["walk"]], pick=[round(v, 3) for v in p["pick"]]), **out)


def write_path():
    import kit
    import world_assets as wa
    was = before()["file"]
    old = was["scroll"]
    n0 = len(old["lantern"])
    us = [FIRST + i / PER_U for i in range(1, round((LAST - FIRST) * PER_U) + 1)]
    ours = track(us, beat, old["goblin"]["yaw"][-1])
    scroll = {}
    for key, v in old.items():                           # the earlier beats' tracks, held at their u 6 value from 6.01
        if key in ("goblin", "clips"):
            continue
        scroll[key] = {k: x + [x[-1]] * len(us) for k, x in v.items()} if isinstance(v, dict) else v + [v[-1]] * len(us)
    scroll["goblin"] = {k: old["goblin"][k] + ours["goblin"][k] for k in old["goblin"]}
    scroll["clips"] = {}
    for name in set(old["clips"]) | set(ours["clips"]):
        a, b = old["clips"].get(name), ours["clips"].get(name)
        scroll["clips"][name] = dict(w=(a["w"] if a else [0.0] * n0) + (b["w"] if b else [0.0] * len(us)),
                                     t=(a["t"] if a else [0.0] * n0) + (b["t"] if b else [a["t"][-1]] * len(us)))
    home = mat_out(sack_geom()["home"])
    scroll["sack"] = {k: [round(home[k], 4)] * n0 + ours["sack"][k] for k in ours["sack"]}
    scroll["monsters"] = []
    for mo in ours["monsters"]:
        first = {k: mo[k][0] for k in ("x", "y", "z", "qw", "qx", "qy", "qz")}
        entry = {k: [first[k]] * n0 + mo[k] for k in first}
        entry["size"] = [0.0] * n0 + mo["size"]
        entry["sockets"] = [0.0] * n0 + mo["sockets"]
        entry["clips"] = {c: dict(w=[0.0] * n0 + v["w"], t=[0.0] * n0 + v["t"]) for c, v in mo["clips"].items()}
        scroll["monsters"].append(entry)
    takes = dict(was["takes"])
    takes["monsters_on"] = take_on(scroll["goblin"]["yaw"][n0 - 1])
    takes["monsters_off"] = take_off(scroll["goblin"]["yaw"][-1])
    out = dict(was)
    out["span"] = [was["span"][0], LAST]
    out["scroll"], out["takes"] = scroll, takes
    out["files"] = dict(was["files"], sack="sack__a.glb", skeleton="skeleton__a.glb")
    night = dict(was["night"])
    night["sockets"] = dict(color=list(skeleton_lp.SOCKETS["color"]), strength=1.6,
                            note="the eyes' emission strength at full night; the page adds `monsters[i].sockets` x 4.0 (the flare) on top")
    out["night"] = night
    sg = sack_geom()
    out["encounters"] = dict(
        row=[dict(at=[round(x, 3), round(y, 3), round(ground(x, y), 3)], yaw=yaw) for x, y, yaw in ROW],
        spots=[dict(ring=[round(x, 3), round(y, 3), round(ground(x, y) + 0.01, 3)], ring_radius=0.36, plate=[round(x, 3), round(y, 3), round(ground(x, y) + 1.45, 3)])
               for x, y, _ in ROW],
        sack=dict(slot="sack", file="sack__a.glb", held=[round(v, 4) for v in sg["held"]], mouth=[round(v, 4) for v in sg["mouth"]],
                  note="the sack's own space: its bottom end (in his hands) and its mouth; `scroll.sack` moves its origin"),
        skeleton=dict(file="skeleton__a.glb", copies=3, ball=list(skeleton_lp.BALL), units_per_metre=round(1 / skel_scale(), 4),
                      note="each monster's handle is its feet; `size` scales it about them (0: not there); rotations are quaternions in island axes"),
        cues=dict(drops=[round(u, 4) for u in drops()], lands=[round(e["land"], 4) for e in events()["each"]], risen=[round(e["up"], 4) for e in events()["each"]],
                  prod=round(events()["prod"], 4), line_up=list(LINE_UP)))
    path = os.path.join(wa.KIT, "chips.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes;", len(scroll["lantern"]), "scroll samples")
    # checks: everything to u 6 and the five takes as they were; the takes' lengths; the steps
    cut = lambda v: {k: cut(x) for k, x in v.items()} if isinstance(v, dict) else v[:n0]        # noqa: E731
    worst = largest(cut({k: old[k] for k in old}), cut({k: scroll[k] for k in old}))
    print("CHECK scroll 2.00 to 6.00 against the file before: largest difference", worst[0], "at", worst[1])
    for name in was["takes"]:
        worst = largest(was["takes"][name], takes[name])
        print("CHECK take", name, "against the file before: largest difference", worst[0], "at", worst[1])
    for name in ("monsters_on", "monsters_off"):
        t = takes[name]
        print("TAKE", name, "seconds", t["seconds"], "to the sack", t.get("to_sack"), "samples", len(t["goblin"]["x"]), "clips", sorted(t["clips"]))
    g = scroll["goblin"]
    hops = [(u_of("tip_sack", ga().TIP_HOP[0]) - 0.005, u_of("tip_sack", ga().TIP_HOP[1]) + 0.015), (u_of("nudge", ga().NUDGE_HOP[0]) - 0.005, u_of("nudge", ga().NUDGE_HOP[1]) + 0.015)]
    worst_m, worst_t, hop_m = (0.0, None), (0.0, None), 0.0
    for i in range(n0, len(g["x"])):
        u = chips.FIRST + i / PER_U
        d = math.dist((g["x"][i], g["y"][i], g["z"][i]), (g["x"][i - 1], g["y"][i - 1], g["z"][i - 1]))
        a = abs(g["yaw"][i] - g["yaw"][i - 1])
        if any(h0 <= u <= h1 for h0, h1 in hops):
            hop_m = max(hop_m, d)
            continue
        worst_m, worst_t = max(worst_m, (d, round(u, 2)), key=lambda w: w[0]), max(worst_t, (a, round(u, 2)), key=lambda w: w[0])
    print("STEP 6.00 to 8.00 outside the hops: largest move", round(worst_m[0], 4), "m at u", worst_m[1], "; largest turn", round(worst_t[0], 3), "deg at u", worst_t[1],
          "; in the named hops", round(hop_m, 4), "m")
    for i, mo in enumerate(scroll["monsters"]):
        lu = [j for j in range(len(mo["x"])) if LINE_UP[0] <= chips.FIRST + j / PER_U <= LINE_UP[1] + 0.01]
        d = max(math.dist((mo["x"][j], mo["y"][j]), (mo["x"][j - 1], mo["y"][j - 1])) for j in lu)
        print("STEP monster", i + 1, "largest shuffle step", round(d, 4), "m")
    print("ROW", [[round(v, 3) for v in r] for r in ROW], "N", [round(v, 3) for v in N], "B", [round(v, 3) for v in B], "EMPTY", EMPTY,
          "events", [{k: round(v, 3) for k, v in e.items()} for e in events()["each"]], "prod", round(events()["prod"], 3))


# ---------------------------------------------------------------- the 25 clips that were there before
def clips_check():
    import goblin_anim as g
    import kit
    old, new = {}, {}
    for path, into, tag in ((os.path.join(kit.OUT, "lib", "goblin_lp_before_encounters.blend"), old, "old"), (os.path.join(kit.OUT, "lib", "goblin_lp.blend"), new, "new")):
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.actions = [a for a in src.actions if a in g.CLIPS]
        for a in dst.actions:
            into[a.name.split(".")[0]] = a
            a.name = f"cmp_{tag}_{a.name.split('.')[0]}"
    worst, per = (0.0, None), {}
    for name, a in old.items():
        b = new.get(name)
        ca, cb = chips.channels(a), chips.channels(b) if b else {}
        d = 0.0
        for key, curves in ca.items():
            for i, fc in curves.items():
                other = cb.get(key, {}).get(i)
                if other is None:
                    d = float("inf")
                    continue
                for f in range(g.CLIPS[name][1] + 1):            # bounded: every frame of the clip
                    d = max(d, abs(fc.evaluate(f) - other.evaluate(f)))
        per[name] = d
        worst = max(worst, (d, name), key=lambda w: w[0])
    print("CLIPS old", len(old), "new", len(new), "new names", sorted(set(new) - set(old)))
    print("CLIPS largest difference over the old clips:", worst[0], "in", worst[1], "; any over 1e-6:", {k: v for k, v in per.items() if v > 1e-6})
    for a in list(old.values()) + list(new.values()):
        bpy.data.actions.remove(a)


# ---------------------------------------------------------------- the sack's neck into the kit
def export_sack():
    kit_, wa, assemble = chips.fresh()
    chips.dock.empty_scene()
    kit_, wa, assemble = chips.fresh()
    for lib in list(bpy.data.libraries):
        if os.path.basename(lib.filepath) == "sack__a.blend":
            bpy.data.libraries.remove(lib)
    path = os.path.join(wa.KIT, "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    old = manifest["slots"]["sack"]["variants"]["a"]
    entry = wa.export(wa.MODULES["sack"]["a"]())
    manifest["slots"]["sack"]["variants"]["a"] = entry
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    import kit
    print("SACK bounds before", old.get("bounds"), "after", entry["bounds"], "footprint before", old.get("footprint"), "after", entry["footprint"],
          "bytes before", os.path.getsize(os.path.join(kit.OUT, "kit_before_encounters", "sack__a.glb")), "after", os.path.getsize(os.path.join(wa.KIT, "sack__a.glb")))


def sack_compare():
    """The sack before and after its neck, side by side, as it lies by the table: one picture."""
    import kit
    import world_assets as wa
    chips.dock.empty_scene()
    scene = bpy.context.scene
    import assemble
    kit.setup_cycles(scene, samples=48, width=1200, height=560)
    assemble.sky_stage(scene)
    for path, x in ((os.path.join(kit.OUT, "kit_before_encounters", "sack__a.blend"), -0.42), (os.path.join(wa.KIT, "sack__a.blend"), 0.42)):
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.collections = ["sack__a"]
        col = dst.collections[0]
        col.name = f"sack_{'before' if x < 0 else 'after'}"
        o = bpy.data.objects.new(col.name, None)
        o.instance_type, o.instance_collection = "COLLECTION", col
        o.location, o.rotation_euler = (x, 0, 0), (0, 0, math.radians(40))
        scene.collection.objects.link(o)
    kit.add_camera(scene, (0.55, -2.6, 1.35), (0, 0, 0.08), lens=50)
    chips.render(0, folder=folder(), name="sack_before_after.png")


# ---------------------------------------------------------------- his clips, one strip each
def strips(names):
    import goblin_anim as g
    import goblin_lp
    import kit
    import figures
    import goblin_mini as gm
    import paint
    import world_assets as wa
    chips.dock.empty_scene()
    os.environ["GG_GOBLIN_LIVE"] = "0"
    for m in (kit, paint, figures, gm, wa, goblin_lp, g):
        importlib.reload(m)
    g._strips_live(folder(), 24, names, (320, 440), goblin_lp, per=4)


# ---------------------------------------------------------------- the island at u
class Stage(chips.Stage):
    """chips.Stage's island, with this beat's goblin, sack and three skeletons set to any u."""

    def __init__(self):
        super().__init__()
        self.sack = next(o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("sack"))
        self.skel = []
        acts = skeleton_lp.actions()
        self.curves = {n: chips.channels(a) for n, a in acts.items()}
        for i in range(3):                               # bounded: three copies
            top, rig = skeleton_lp.load(f"skel_{i + 1}")
            for o in rig.children:                       # each its own eyes, so each can flare on its own
                if o.type == "MESH" and o.name.split(".")[0].endswith("Eyes"):
                    o.data = o.data.copy()
                    o.data.materials[0] = o.data.materials[0].copy()
            for pb in rig.pose.bones:
                pb.rotation_mode = "QUATERNION"
            self.skel.append((top, rig))
        self.s0 = self.skel[0][0].scale.x

    def pose_skel(self, rig, clips):
        sums = {}
        for name, (w, t) in clips.items():
            if w <= 1e-4:
                continue
            frames, loops = skeleton_lp.SK_CLIPS[name][1], skeleton_lp.SK_CLIPS[name][2]
            f = t * skeleton_lp.FPS % frames if loops else min(max(t * skeleton_lp.FPS, 0.0), frames)
            for (bone, prop), curves in self.curves[name].items():
                v = [curves[i].evaluate(f) if i in curves else 0.0 for i in range(max(curves) + 1)]
                sums.setdefault((bone, prop), []).append((w, v))
        for pb in rig.pose.bones:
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

    def apply(self, b):
        import night
        scene = self.scene
        self.cam.location = self.base
        g = b["goblin"]
        self.at.location, self.at.rotation_euler = (g["x"], g["y"], g["z"]), (0, 0, math.radians(g["yaw"]))
        self.rig.pose(b["clips"])
        import assemble
        assemble.ride_taper(scene, self.rig.rig, "belt_loop", 0.0)
        self.sack.matrix_world = b["sack"]
        for (top, rig), mb in zip(self.skel, b["monsters"]):
            shown = mb["size"] > 1e-3
            for o in [top] + list(top.children_recursive):
                o.hide_render = o.hide_viewport = not shown
            loc, q, _ = mb["m"].decompose()
            top.matrix_world = Matrix.LocRotScale(loc, q, Vector((self.s0 * max(mb["size"], 1e-3),) * 3))
            self.pose_skel(rig, mb["clips"])
            for o in rig.children:
                if o.type == "MESH" and o.name.split(".")[0].endswith("Eyes"):
                    m = o.data.materials[0]
                    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = m["lit"] * mb["sockets"]
        night.apply(scene, 0.0, lantern=0.0)
        bpy.context.view_layer.update()
        return b

    def set(self, u):
        return self.apply(beat(u))


def folder():
    import kit
    return os.path.join(kit.OUT, "look", OUT)


def stand(u, stage=None):
    stage = stage or Stage()
    b = stage.set(u)
    g = b["goblin"]
    playing = {k: (round(w, 3), round(t, 3)) for k, (w, t) in b["clips"].items() if w > 1e-3}
    mons = [dict(size=round(m["size"], 2), sockets=round(m["sockets"], 2), clips={k: (round(w, 2), round(t, 2)) for k, (w, t) in m["clips"].items() if w > 1e-3})
            for m in b["monsters"]]
    print("CHIP u", u, "clips", playing, "goblin", [round(v, 3) for v in (g["x"], g["y"], g["z"], g["yaw"])], "sack", [round(v, 3) for v in b["sack"].translation], "monsters", mons)
    return stage


def follow(u):
    """Where the close view looks at u: his middle; once the bundles are out, the middle of him and them, eased."""
    pts = []
    for k in range(-6, 7):                               # a bounded window either side
        uu = clamp(u + k * 0.01, FIRST, LAST)
        g = walker(uu)
        me = Vector((g[0][0], g[0][1], g[2] + 0.7))
        out = [e for e in events()["each"] if uu >= e["drop"]]
        if out:
            xs = [ROW[i][0] if uu >= LINE_UP[0] else RISE[i][0] for i in range(len(out))]
            ys = [ROW[i][1] if uu >= LINE_UP[0] else RISE[i][1] for i in range(len(out))]
            share = min(1.0, len(out) / 3)
            them = Vector((sum(xs) / len(xs), sum(ys) / len(ys), me.z))
            me = me.lerp((me + them) / 2 if share < 1 else Vector(((min(xs + [me.x]) + max(xs + [me.x])) / 2, (me.y + them.y) / 2, me.z)), smooth(share))
        pts.append((math.exp(-(k / 4) ** 2), me))
    total = sum(w for w, _ in pts)
    return sum((p * (w / total) for w, p in pts), Vector())


def close_half(u):
    """The close view's half width: 0.11 of the frame on him alone, opening to take in the row."""
    e = events()["each"]
    return lerp(0.11, 0.17, smooth(seg(u, e[0]["drop"], e[2]["land"])))


def film(view, first, last):
    import kit
    stage = Stage()
    out = os.path.join(kit.OUT, "work", "encounters_film", view)
    os.makedirs(out, exist_ok=True)
    stage.scene.cycles.samples = 40
    for i in range(max(0, first), min(last, FILM_FRAMES)):     # bounded: at most last - first frames a run
        u = FIRST + (LAST - FIRST) * i / (FILM_FRAMES - 1)
        stage.set(u)
        if view == "close":
            chips.crop_on(follow(u), half=close_half(u), scale=200)
        chips.render(u, folder=out, name=f"f_{i:04d}.png", jpeg=False)
        chips.crop_off()
    print("FILM", view, first, "to", min(last, FILM_FRAMES) - 1, "in", out)


# ---------------------------------------------------------------- checks on the posed scene
def checks():
    """Along the beat every 0.02 of u: how far his skin goes under the turf; how far round from the camera his face
    turns (0 faces it, 90 is profile); how near the skeletons come to each other, him, the sack and the fire's stones;
    and once they stand in the row, how far apart their skulls are as the dock camera sees them, in metres at their depth."""
    from bpy_extras.object_utils import world_to_camera_view
    stage = Stage()
    scene, cam = stage.scene, stage.cam
    deps = bpy.context.evaluated_depsgraph_get()
    fire = el.solid([(m, mw) for m, mw in el.pieces("campfire") if "rock" in m.name.lower()])
    eye = cam.matrix_world.translation
    gskin = [o for o in stage.rig.rig.children_recursive if o.type == "MESH"]

    def pts_of(objs, step=1):
        out = []
        for o in objs:
            if o.hide_render:
                continue
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            out += [o.matrix_world @ v.co for v in me.vertices][::step]
            ev.to_mesh_clear()
        return out
    feet, face, near, skulls = {}, {}, dict(each=(9.0, None), him=(9.0, None), sack=(9.0, None), stones=(9.0, None)), (9.0, None)
    sack_objs = [(c, None) for c in stage.sack.instance_collection.all_objects if c.type == "MESH"]
    width = 12.6 / 10.437                                 # the dock frame's width a metre of depth (12.6 m at the island's middle)
    for i in range(round((LAST - FIRST) * 50) + 1):       # bounded: 101 samples
        u = FIRST + i / 50
        b = stage.set(u)
        deps.update()
        g = b["goblin"]
        me = pts_of(gskin, 2)
        low = min(p.z for p in me) - ground(g["x"], g["y"])
        clip = max(b["clips"].items(), key=lambda kv: kv[1][0])[0]
        feet[clip] = min(feet.get(clip, 9.0), low)
        hb = stage.rig.rig.pose.bones["head"]
        rest = stage.rig.rig.data.bones["head"].matrix_local.to_3x3()
        fwd = stage.rig.rig.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ rest.inverted() @ Vector((0, -1, 0)))
        to_cam = eye - Vector((g["x"], g["y"], g["z"] + 0.9))
        f2, c2 = Vector((fwd.x, fwd.y)).normalized(), Vector((to_cam.x, to_cam.y)).normalized()
        ang = math.degrees(math.acos(max(-1.0, min(1.0, f2.dot(c2)))))
        face[clip] = max(face.get(clip, (0.0, None)), (round(ang, 1), round(u, 2)), key=lambda w: w[0])
        sack_tree = el.solid([(c, stage.sack.matrix_world @ c.matrix_world) for c, _ in sack_objs])
        him_tree = el.solid([(o, o.matrix_world) for o in gskin])
        sk, trees = [], []
        for (top, rig), mb in zip(stage.skel, b["monsters"]):
            if mb["size"] <= 1e-3:
                sk.append(None)
                trees.append(None)
                continue
            parts = [o for o in rig.children if o.type == "MESH"]
            sk.append(pts_of(parts, 3))
            trees.append(el.solid([(o, o.matrix_world) for o in parts]))
        for a in range(3):
            if sk[a] is None:
                continue
            for c in range(a + 1, 3):
                if sk[c] is not None:
                    d = min((trees[c].find_nearest(p, 2.0)[3] or 9.0) for p in sk[a][::2])
                    near["each"] = min(near["each"], (round(d, 3), round(u, 2), a + 1, c + 1), key=lambda w: w[0])
            d = min((him_tree.find_nearest(p, 2.0)[3] or 9.0) for p in sk[a][::2])
            prod = events()["prod"]
            key = "prod" if (a == 0 and prod - 0.03 <= u <= prod + 0.03) else "him"      # the toe at the shin is meant to touch
            near[key] = min(near.get(key, (9.0, None)), (round(d, 3), round(u, 2), a + 1), key=lambda w: w[0])
            e = events()["each"][a]
            if u > e["drop"] + 0.02:                     # a bundle comes out of the mouth touching it
                d = min((sack_tree.find_nearest(p, 2.0)[3] or 9.0) for p in sk[a][::2])
                near["sack"] = min(near["sack"], (round(d, 3), round(u, 2), a + 1), key=lambda w: w[0])
            d = min((fire.find_nearest(p, 3.0)[3] or 9.0) for p in sk[a][::2])
            near["stones"] = min(near["stones"], (round(d, 3), round(u, 2), a + 1), key=lambda w: w[0])
        if u >= LINE_UP[1] and all(s is not None for s in sk):     # in their row: at rest, in the sway, in the rattle
            spans = []
            for top, rig in stage.skel:
                head = pts_of([o for o in rig.children if o.type == "MESH" and o.name.split(".")[0].endswith("Head")])
                xy = [world_to_camera_view(scene, cam, p) for p in head]
                depth = sum(v.z for v in xy) / len(xy)
                spans.append((min(v.x for v in xy), max(v.x for v in xy), depth))
            spans.sort()
            for (a0, a1, da), (b0, b1, db) in zip(spans, spans[1:]):
                gap = (b0 - a1) * width * (da + db) / 2
                skulls = min(skulls, (round(gap, 3), round(u, 2)), key=lambda w: w[0])
    print("FEET lowest skin against the turf under him, by clip:", {k: round(v, 4) for k, v in feet.items()})
    print("FACE the most his face turns from the camera, by clip (90 is profile):", face)
    print("NEAR least distances (m, u, which):", near)
    print("SKULLS the least gap between neighbouring skulls on the dock camera's screen, metres at their depth (u):", skulls)


def run():
    if "sack" in STEPS:
        export_sack()
        sack_compare()
    if "strips" in STEPS:
        strips(CLIPS_ASKED or ["scurry", "drag_sack", "tip_sack", "line_up", "nudge", "clap"])
    if "clips" in STEPS:
        clips_check()
    if "path" in STEPS:
        write_path()
    if "checks" in STEPS:
        checks()
    if "film" in STEPS:
        film(VIEW, FROM, TO)
    stage = None
    for u in AT_US if "stand" in STEPS else ():           # bounded: the u's asked for
        stage = stand(u, stage)
        if "render" in STEPS:
            chips.render(u, folder=folder(), name=f"chip_u{u:g}.png")
        if "close" in STEPS:
            chips.crop_on(follow(u), half=close_half(u))
            chips.render(u, folder=folder(), name=f"chip_u{u:g}_close.png")
            chips.crop_off()
    if "off" in STEPS:
        stage = stage or Stage()
        p = off_parts()
        for k in AT_US:                                  # bounded: the shares asked for
            stage.apply(off_state(k * p["end"]))
            chips.render(0, folder=folder(), name=f"off_{k:g}.png")
            chips.crop_on(Vector(((B[0] + ROW[2][0]) / 2, -1.2, ground(2.5, -1.2) + 0.6)), half=0.17)
            chips.render(0, folder=folder(), name=f"off_{k:g}_close.png")
            chips.crop_off()


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
