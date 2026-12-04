"""Beat 2, the Light chip (u 2 to 4): from the middle of the camp the goblin goes to the fire, draws the taper from his
belt and lights it, carries it across the camp to the lantern post, climbs it from its free side, lights the lantern
and slides down as night falls; then he blows the lantern out from the ground and the day comes back. One function of
u (`beat`) says where everything is, on the island as dock.py leaves it at u 2; the page plays what this writes, and
the target frames and the films are rendered from the same function.

    node live.mjs run chips.py GG_STEPS=path GG_U=2 GG_VIEW=wide GG_FROM=0 GG_TO=0          out/kit/chips.json, and the checks
    node live.mjs run chips.py GG_STEPS="stand render" GG_U=2.7 GG_VIEW=wide GG_FROM=0 GG_TO=0    the island at that u, out/look/light2/chip_u2.7.png
    node live.mjs run chips.py GG_STEPS="stand render close" GG_U=2.7 ...                    and the part round him at three times the size, chip_u2.7_close.png
    node live.mjs run chips.py GG_STEPS=clear GG_U=2 ...                                    how close he comes to the seat log, the fire's stones and the lowest peg
    node live.mjs run chips.py GG_STEPS=film GG_VIEW=wide GG_FROM=0 GG_TO=24 GG_U=2         frames 0 to 23 of a film of u 2 to 4 (FILM_FRAMES at an even pace),
                                                                                            out/work/light_film/wide/f_0000.png; GG_VIEW=close follows him

Pass every GG_ value each time: the open session remembers the last ones. Run after goblin_lp.py GG_STEPS=kit (his
clips and the taper's sockets), light_props.py GG_STEPS=kit (the post's pegs, the taper) and dock.py (the docked island).
A film is rendered a few dozen frames a run and put together with ffmpeg afterwards.

chips.json holds the beat twice over. `scroll` is it sampled along u, 100 to a unit, as dock.json is. `takes` are the
two actions a click plays, light_on and light_off, each sampled along its own progress from 0 to 1: progress is time
with every clip at its own speed (RATE samples a second, `seconds` long), and `u` says where on the scroll each sample
is. Both hold the same things: the goblin's spot and turn, each clip's weight and time, the taper (the socket that
carries it, and whether it burns), how far the lantern is lit, how far night has fallen, the hood's brim, and the
camera's drift from the dock framing. The night's numbers, its fireflies and its stars (night.py) are in the same file.

The target frames show the clips blended as the page blends them: each bone is the weighted mean of what each clip
playing has it do (pose_blend), not only the strongest clip.
"""
import bisect
import functools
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
AT_US = [float(u) for u in os.environ.get("GG_U", "2").split()]     # one u, or several to stand at in turn
AT_U = AT_US[0]
VIEW = os.environ.get("GG_VIEW", "wide")
FROM, TO = int(os.environ.get("GG_FROM", "0")), int(os.environ.get("GG_TO", "0"))
os.environ["GG_STEPS"] = ""                              # dock.py runs its steps when it is read: none
os.environ["GG_U"] = str(AT_U)                           # and reads one u
import dock  # noqa: E402

importlib.reload(dock)
from dock import clamp, heading, seg, smooth, turn_to  # noqa: E402

FIRST, LAST = 2.0, 4.0                                   # the beat, in units of scroll
PER_U = dock.PER_U
RATE = 12                                                # samples a second along a take: every other frame of the clips
TAKES = dict(light_on=(2.00, 3.45), light_off=(3.55, 3.92))
LEAVES = 3.90                                            # from here he is off to the far edge, for the Weather chip: the scroll's, in neither take
SOCKETS = ("belt_loop", "grip.r", "bite")                # where the taper rides (goblin_lp.sockets); the tracks name one by its place here
DRIFT = dict(up=0.25, into=0.04)                         # the most the camera's look point rises (metres) and the most it closes in (part of its distance)
DIP = 0.35                                               # how far the lantern is lit at the bottom of the first puff
STAND_PACE = 10.0                                        # seconds a unit of scroll is worth where he only stands, for a take's length
SIZE = dock.SIZE
OUT = "light2"                                           # out/look/<OUT>: where this pass's pictures go
FILM_FRAMES, FILM_FPS = 336, 24                          # a film of u 2 to 4 at an even pace: 14 seconds
CLOSE_HALF = 0.11                                        # a close frame is this part of the frame's width either way of him, at three times the size

# The plan's take table, row by row: from which u, the clip, and the fade into it (where it is centred, how wide). A
# row runs to the next one's start; a clip that is not a walk, the climb or a stand plays once through over its row.
# A walk fades in as he sets off and out as he arrives; the clips made end to end (goblin_anim.py) meet where they join.
# The lantern row starts where its lit cue lands on 2.95.
ROWS = [
    (2.00, "rest", None, None),                          # as dock.py leaves him: idle_alive, stepped
    (2.00, "walk", 2.01, 0.02),                          # to the near side of the fire
    (2.14, "draw_taper", 2.13, 0.02),
    (2.22, "dip_taper", 2.22, 0.01),                     # the taper catches at 2.30
    (2.36, "walk_shield", 2.37, 0.02),                   # across the camp to the post
    (2.56, "mount", 2.55, 0.02),
    (2.62, "climb", 2.62, 0.01),
    (2.87, "light_lantern", 2.87, 0.01),                 # the lantern is lit at 2.95
    (3.03, "slide_down", 3.03, 0.01),
    (3.12, "land", 3.12, 0.01),
    (3.20, "fix_hood", 3.20, 0.01),
    (3.45, "idle_alive", 3.45, 0.02),
    (3.55, "blow_out", 3.55, 0.02),                      # the first puff at 3.64, out at 3.76
    (3.84, "idle_alive", 3.84, 0.02),
    (LEAVES, "walk", 3.91, 0.02),                        # toward the far edge
]
STOOD = ("rest", "idle_alive")                           # the rows where he only stands
NIGHT_FALLS, DAY_BACK = (2.95, 3.25), (3.76, 3.92)
CAMERA = ((2.60, 2.86), (3.02, 3.30))                    # it drifts up and in as he climbs, and is back by 3.3
SETTLE = (2.00, 2.06)                                    # his feet come up onto the turf from Beat 1's height as he sets off


def lerp(a, b, k):
    return a + (b - a) * k


# ---------------------------------------------------------------- where he goes
@functools.lru_cache(maxsize=None)
def spots():
    """The places of the beat, in the island's metres."""
    import camp
    import goblin_anim as ga
    import world_assets as wa
    with open(os.path.join(wa.KIT, "layout.json")) as f:
        post = next(i for i in json.load(f)["instances"] if i["slot"] == "lantern_post")
    px, py, foot = post["pos"]
    fx, fy = camp.FIRE

    def by_fire(bearing, far):
        return fx + math.cos(math.radians(bearing)) * far, fy + math.sin(math.radians(bearing)) * far

    def island(v):                                       # his own space on the post (rig units) to the island's axes (metres)
        a = math.radians(ga.POST_YAW)
        return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a))) / ga.M
    # he dips the taper from the fire's near left, in profile to the camera, his right side and the hand that holds it toward it
    fire = by_fire(-165, ga.FIRE / ga.M)
    line = (px + ga.POST_OFF, py)                        # his root while he is on the post: beside it on its free side, the island's +X
    mount = tuple(Vector(line) + island(ga.MOUNT_FROM))
    under = (px + ga.ARM.x * ga.LANTERN[0], py + ga.ARM.y * ga.LANTERN[0])
    land = (px + ga.LAND_SPOT.x, py + ga.LAND_SPOT.y)    # where he drops to: toward the camera, clear of the post, the log and the lowest peg
    face = heading(land, under)
    back = Vector((-math.sin(math.radians(face)), math.cos(math.radians(face)))) * (ga.STEP_BACK / ga.M)     # fix_hood's step back
    stood = (land[0] + back.x, land[1] + back.y)
    return dict(start=dock.walker(FIRST), fire=fire, fire_yaw=heading(fire, camp.FIRE), post=(px, py), foot=foot, line=line, mount=mount,
                # across the camp in profile below the fire, round it, and up to the post late
                across=[by_fire(-140, 1.18), by_fire(-110, 1.22), by_fire(-80, 1.22), (1.45, -1.15)],
                land=land, face=face, stood=stood, under=under,
                far=[(2.75, 1.0), (2.7, 2.6), (3.1, 3.7)], g0=wa.ground(*dock.START["at"]))


@functools.lru_cache(maxsize=None)
def legs():
    import goblin_anim as ga
    sp = spots()
    middle, turned, far = sp["start"]
    return [  # the ground spot is his from this u; he walks from u, to u; the clip; waypoints; the way he faces before, and once
        # there; the part of the leg he turns to the way he goes over at its start, and to the way he will stand over at its end
        (2.00, 2.00, 2.14, "walk", [middle, sp["fire"]], turned, sp["fire_yaw"], 0.6, 0.5),
        (2.36, 2.36, 2.56, "walk_shield", [sp["fire"], *sp["across"], sp["mount"]], sp["fire_yaw"], ga.POST_YAW, 0.35, 0.5),
        (3.20, LEAVES, 4.14, "walk", [sp["stood"], *sp["far"]], sp["face"], None, 0.6, 0.5),
    ]


def walker(u, leaves=True):
    """Where he stands on the ground, which way he faces, and how far he has walked in each of his walks (metres; the
    plain walk counts on from Beat 1). He walks each leg at an even pace, easing in and out over its first and last
    tenth, and turns a corner over a metre of the way."""
    at, yaw, far = spots()["start"]
    walked = {"walk": far, "walk_shield": 0.0}
    for since, u0, u1, clip, pts, before, end, turn_in, turn_out in legs():
        if u < since:
            break
        at, yaw = pts[0], before
        total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        x = seg(u, u0, u1) if leaves or u0 < LEAVES else 0.0
        s = total * glide(x)
        if s > 0:
            at = dock.along(pts, s)[0]
            way, corner = heading(pts[0], pts[1]), 0.0
            for a, b, c in zip(pts, pts[1:], pts[2:]):       # a corner is turned over a metre of the way
                corner += math.dist(a, b)
                way = turn_to(way, heading(b, c), smooth((s - corner) / 1.0 + 0.5))
            # turn to the way he goes, and to the way he will stand, over parts of the leg by scroll, not by distance,
            # so a turn is never quicker than that
            way = turn_to(yaw, way, smooth(x / turn_in))
            yaw = way if end is None else turn_to(way, end, smooth((x - 1 + turn_out) / turn_out))
        walked[clip] += s
        if u >= u1 and end is not None:
            yaw = end
    return at, yaw, walked


def glide(x, ease=0.12):
    """0 to 1 at an even pace, easing in and out over `ease` of the way at each end: a walk's progress."""
    x = clamp(x)
    top = 1 / (1 - ease)
    if x < ease:
        return top * x * x / (2 * ease)
    if x > 1 - ease:
        return 1 - top * (1 - x) ** 2 / (2 * ease)
    return top * (x - ease / 2)


# ---------------------------------------------------------------- the beat
def table(leaves=True):
    """The rows with where each ends: from u, to u, clip, fade centre, fade width."""
    rows = [r for r in ROWS if leaves or r[0] < LEAVES]
    return [(a, b, clip, c, f) for (a, clip, c, f), b in zip(rows, [r[0] for r in rows[1:]] + [LAST])]


def played(u, leaves=True):
    """Each clip's own time at u, in seconds, and where the walks have him. The walks are stepped by the distance
    walked and the climb by the height climbed, so feet and hands stay where they are put."""
    import goblin_anim as ga
    at, yaw, walked = walker(u, leaves)
    times = {"rest": (u - 1.96) * 2.0,                   # idle_alive stepped, as dock.py has it from 1.96
             "idle_alive": STAND_PACE * sum(clamp(u, a, b) - a for a, b, clip, c, f in table(leaves) if clip == "idle_alive"),
             "walk": walked["walk"] / dock.WALK_SPEED,
             "walk_shield": walked["walk_shield"] / ga.SHIELD_SPEED}
    for a, b, clip, c, f in table(leaves):
        if clip == "climb":
            times[clip] = lerp(ga.MOUNT_T, ga.TOP_T, glide(seg(u, a, b), 0.2))
        elif clip not in times:
            times[clip] = seg(u, a, b) * ga.CLIPS[clip][1] / ga.FPS
    return times, at, yaw


def clock(u, leaves=True):
    """Seconds into the beat at u with every clip at its own speed: what a take's progress is counted in."""
    import goblin_anim as ga
    times = played(u, leaves)[0]
    stood = sum(clamp(u, a, b) - a for a, b, clip, c, f in table(leaves) if clip in STOOD)
    return sum(t for clip, t in times.items() if clip not in STOOD) - spots()["start"][2] / dock.WALK_SPEED - ga.MOUNT_T + STAND_PACE * stood


def beat(u, leaves=True):
    """Everything of the Light chip at u, as the page plays it. Without `leaves` he stays where he blew the lantern
    out instead of setting off for the far edge at 3.9: that is how the takes end."""
    import goblin_anim as ga
    import world_assets as wa
    sp, rows = spots(), table(leaves)
    u = clamp(u, FIRST, LAST)
    times, at, yaw = played(u, leaves)
    frame = {clip: t * ga.FPS for clip, t in times.items()}
    here = max(i for i, row in enumerate(rows) if row[0] <= u)
    clip = rows[here][2]
    # each row fades in over the one before it
    faded = [1.0] + [smooth((u - c) / f + 0.5) for a, b, name, c, f in rows[1:]] + [0.0]
    raw = {}
    for i, row in enumerate(rows):
        raw[row[2]] = raw.get(row[2], 0.0) + faded[i] * (1 - faded[i + 1])
    total = sum(raw.values()) or 1.0

    # his root: on the ground where the walks have him, his feet on the turf (from Beat 1's height at 2.0); on the post,
    # on his line beside it and as high above its foot as the clip is keyed for; in the drop, from the one to the other
    # by the frame his feet land at; after fix_hood's step back, there
    def ground(p):
        return wa.ground(*p) - sp["g0"] * (1 - smooth(seg(u, *SETTLE)))
    top = ga.TOP_T * ga.CLIMB_RISE
    high = {"mount": ga.MOUNT_T * ga.CLIMB_RISE, "climb": ga.CLIMB_RISE * times["climb"], "light_lantern": top,
            "slide_down": lerp(top, ga.DROP, smooth((frame["slide_down"] - 2) / 10))}
    k = clamp(frame["land"] / ga.LAND_AT)
    line, land = sp["line"], sp["land"]
    drop = (lerp(line[0], land[0], smooth(k)), lerp(line[1], land[1], smooth(k)),
            lerp(sp["foot"], ground(land), smooth(k)) + ga.DROP * (1 - k * k), turn_to(ga.POST_YAW, sp["face"], smooth(k)))

    def root(name):                                      # from 3.2 the walker has him where fix_hood's step back leaves him
        if name == "mount":                              # from where he stood at the foot of the post onto it (goblin_anim.mount_shift)
            m, k = sp["mount"], ga.mount_shift(times["mount"])
            return (lerp(m[0], line[0], k), lerp(m[1], line[1], k), lerp(ground(m), sp["foot"] + high["mount"], k), ga.POST_YAW)
        if name in high:
            return (*line, sp["foot"] + high[name], ga.POST_YAW)
        if name == "land":
            return drop
        if name == "fix_hood":
            return (*land, ground(land), sp["face"])
        return (*at, ground(at), yaw)
    x, y, z = (sum(w / total * root(name)[axis] for name, w in raw.items()) for axis in range(3))

    socket, burns = ga.taper_at(clip, math.floor(frame[clip] + 1e-6))
    names = [row[2] for row in rows]
    lights, blows = names.index("light_lantern"), names.index("blow_out")
    if here == lights:
        lantern = float(frame[clip] >= ga.CUES[clip]["lit"])
    elif here == blows:                                  # the first puff: the flame leans and comes back. The second puts it out
        since = frame[clip] - ga.CUES[clip]["puff"]
        lantern = 0.0 if frame[clip] >= ga.CUES[clip]["out"] else 1 - (1 - DIP) * smooth(1 - abs(since) / 4)
    else:
        lantern = float(lights < here < blows)
    drift = smooth(seg(u, *CAMERA[0])) * (1 - smooth(seg(u, *CAMERA[1])))
    return dict(
        goblin=dict(x=x, y=y, z=z, yaw=root(clip)[3]),
        clips={name: (raw[name] / total, times[name]) for name in raw},
        taper=dict(socket=SOCKETS.index(socket), lit=int(burns)),
        lantern=lantern,
        night=smooth(seg(u, *NIGHT_FALLS)) * (1 - smooth(seg(u, *DAY_BACK))),
        # the hood's brim as the clips key it (goblin_anim BRIM_DROP degrees at 1): down from the landing until he pushes it back
        brim=sum(w / total * ga.CLIPS[name][0](times[name]).get("brim", 0.0) for name, w in raw.items() if w > 0 and name in ga.CLIPS),
        camera=dict(up=DRIFT["up"] * drift, into=DRIFT["into"] * drift),
    )


# ---------------------------------------------------------------- steps
def fresh():
    """dock.py's modules as they now read, and this beat's."""
    import goblin_anim
    import night
    kit, wa, assemble = dock.fresh()
    for m in (goblin_anim, night):
        importlib.reload(m)
    spots.cache_clear()
    legs.cache_clear()
    return kit, wa, assemble


def track(us, leaves=True, last=None):
    """The beat at each of those u, as lists. `last`: the turn he had before the first, so his yaw goes on from it."""
    out = dict(goblin=dict(x=[], y=[], z=[], yaw=[]), clips={}, taper=dict(socket=[], lit=[]), lantern=[], night=[], brim=[], camera=dict(up=[], into=[]))
    for u in us:
        b = beat(u, leaves)
        g = b["goblin"]
        last = g["yaw"] if last is None else turn_to(last, g["yaw"], 1.0)        # no jumps of a turn round
        for k in ("x", "y", "z"):
            out["goblin"][k].append(round(g[k], 4))
        out["goblin"]["yaw"].append(round(last, 3))
        for name, (w, t) in b["clips"].items():
            out["clips"].setdefault(name, dict(w=[], t=[]))
            out["clips"][name]["w"].append(round(w, 4))
            out["clips"][name]["t"].append(round(t, 4))
        for k in ("socket", "lit"):
            out["taper"][k].append(b["taper"][k])
        for k in ("lantern", "night", "brim"):
            out[k].append(round(b[k], 4))
        out["camera"]["up"].append(round(b["camera"]["up"], 4))
        out["camera"]["into"].append(round(b["camera"]["into"], 5))
    return out


def take(name, scroll):
    """One action, sampled along its own progress: where a click starts him, how long it lasts with every clip at its
    own speed, and the beat at RATE samples a second of that."""
    u0, u1 = TAKES[name]
    n = round((u1 - u0) * 2000)                          # the clock is read every 0.0005 of a unit, and turned round
    us = [lerp(u0, u1, i / n) for i in range(n + 1)]
    secs = [clock(u, False) for u in us]
    long = secs[-1] - secs[0]
    count = round(long * RATE)
    at = []
    for k in range(count + 1):
        want = secs[0] + long * k / count
        j = min(max(bisect.bisect_left(secs, want), 1), n)
        gap = secs[j] - secs[j - 1]
        at.append(lerp(us[j - 1], us[j], (want - secs[j - 1]) / gap if gap > 0 else 0.0))
    out = track(at, False, scroll["goblin"]["yaw"][round((u0 - FIRST) * PER_U)])
    out["clips"] = {clip: c for clip, c in out["clips"].items() if any(c["w"])}        # only the clips it plays
    g = out["goblin"]
    return dict(span=[u0, u1], seconds=round(long, 3), rate=RATE, entry=dict(x=g["x"][0], y=g["y"][0], z=g["z"][0], yaw=g["yaw"][0]),
                u=[round(u, 4) for u in at], **out)


def steps_report(scroll):
    """The largest step from one scroll sample to the next, in his spot and his turn: overall, and outside the walks,
    the slide and the drop (named), which go as fast as the take table has them go."""
    g, worst, quiet = scroll["goblin"], {}, (0.0, 0.0, None)
    moving = ("walk", "walk_shield", "slide_down", "land")
    for i in range(1, len(g["x"])):
        u = FIRST + i / PER_U
        d = math.dist((g["x"][i], g["y"][i], g["z"][i]), (g["x"][i - 1], g["y"][i - 1], g["z"][i - 1]))
        turn = abs(g["yaw"][i] - g["yaw"][i - 1])
        clip = max(beat(u)["clips"].items(), key=lambda kv: kv[1][0])[0]
        w = worst.setdefault(clip, [0.0, 0.0, 0.0, 0.0])
        w[0], w[1] = max(w[0], d), u if d > w[0] else w[1]
        w[2], w[3] = max(w[2], turn), u if turn > w[2] else w[3]
        if clip not in moving and (d > quiet[0] or turn > quiet[1]):
            quiet = (max(quiet[0], d), max(quiet[1], turn), u)
    for clip, (d, du, t, tu) in worst.items():
        print(f"STEP {clip:13s} largest move {d:.4f} m at u {du:.2f}, largest turn {t:.2f} deg at u {tu:.2f}")
    print(f"STEP outside the walks, the slide and the drop: largest move {quiet[0]:.4f} m, largest turn {quiet[1]:.2f} deg")


def write_path():
    kit, wa, assemble = fresh()
    import night
    scroll = track([FIRST + i / PER_U for i in range(round((LAST - FIRST) * PER_U) + 1)])
    out = dict(per_u=PER_U, span=[FIRST, LAST], sockets=list(SOCKETS), files=dict(taper="taper__a.glb"), scroll=scroll,
               takes={name: take(name, scroll) for name in TAKES}, night=night.NIGHT, fireflies=night.fireflies(), stars=night.stars())
    path = os.path.join(wa.KIT, "chips.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes;", len(scroll["lantern"]), "scroll samples;",
          {name: (t["seconds"], len(t["u"]), t["entry"]) for name, t in out["takes"].items()})
    lamp = scroll["lantern"]
    lit = next(i for i, v in enumerate(lamp) if v > 0.5)
    out_at = next(i for i in range(lit, len(lamp)) if lamp[i] == 0.0)
    dip = min(range(lit, out_at), key=lambda i: lamp[i])
    print("CHECK lantern lit at u", FIRST + lit / PER_U, "; dips to", lamp[dip], "at u", FIRST + dip / PER_U, "; out at u", FIRST + out_at / PER_U)
    steps_report(scroll)
    sp = spots()
    print("SPOTS", {k: [round(v, 3) for v in sp[k]] if isinstance(sp[k], (tuple, list)) and not isinstance(sp[k][0], (tuple, list)) else sp[k]
                    for k in ("fire", "fire_yaw", "line", "mount", "land", "face", "stood")})
    print("SINK Beat 1's rule has his root", round(sp["g0"], 4), "m under the turf: wa.ground(START) =", round(wa.ground(*dock.START["at"]), 4))
    # the goblin where this beat takes him up must be the goblin where dock.py leaves him
    with open(os.path.join(wa.KIT, "dock.json")) as fh:
        was = json.load(fh)
    end = len(was["goblin"]["x"]) - 1
    ours, theirs = {k: scroll["goblin"][k][0] for k in "x y z yaw".split()}, {k: was["goblin"][k][end] for k in "x y z yaw".split()}
    ours_w = {k: (c["w"][0], c["t"][0]) for k, c in scroll["clips"].items() if c["w"][0] or k in was["clips"]}
    theirs_w = {k: (c["w"][end], c["t"][end]) for k, c in was["clips"].items() if c["w"][end] or k in scroll["clips"]}
    print("CHECK at 2.0: chips goblin", ours, "clips (w, t)", ours_w)
    print("CHECK at 2.0: dock  goblin", theirs, "clips (w, t)", theirs_w)
    print("CHECK at 2.0:", "SAME" if ours == theirs and ours_w == theirs_w else "DIFFERENT")


# ---------------------------------------------------------------- posing him as the page does
def channels(act):
    """An action's curves, as {(bone, property): [curves by index]}."""
    curves = getattr(act, "fcurves", None)
    if not curves:
        from bpy_extras import anim_utils
        bag = anim_utils.action_get_channelbag_for_slot(act, act.slots[0])
        curves = bag.fcurves if bag else []
    out = {}
    for fc in curves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bone, prop = fc.data_path[len('pose.bones["'):].split('"].')
        out.setdefault((bone, prop), {})[fc.array_index] = fc
    return out


class Rig:
    """The goblin as the page plays him: his clips loaded once, and a pose that is the weighted mean of theirs."""

    def __init__(self):
        import goblin_anim as ga
        import kit
        self.rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        ad = self.rig.animation_data or self.rig.animation_data_create()
        ad.action = None
        names = [n for n in ga.CLIPS]
        have = {a.name: a for a in bpy.data.actions if a.get("chips")}
        want = [n for n in names if n not in have]
        if want:
            with bpy.data.libraries.load(os.path.join(kit.OUT, "lib", "goblin_lp.blend"), link=False) as (src, dst):
                dst.actions = [n for n in want if n in src.actions]
            for a in dst.actions:
                a["chips"] = True
                have[a.name.split(".")[0]] = a
        self.curves = {n: channels(a) for n, a in have.items() if n in ga.CLIPS}

    def pose(self, clips):
        """clips: {name: (weight, seconds)}, as beat() gives them ('rest' is idle_alive)."""
        import goblin_anim as ga
        sums = {}
        for name, (w, t) in clips.items():
            if w <= 1e-4:
                continue
            clip = "idle_alive" if name == "rest" else name
            frames, loops = ga.CLIPS[clip][1], ga.CLIPS[clip][2]
            f = t * ga.FPS % frames if loops else min(max(t * ga.FPS, 0.0), frames)
            for (bone, prop), curves in self.curves[clip].items():
                v = [curves[i].evaluate(f) if i in curves else 0.0 for i in range(max(curves) + 1)]
                slot = sums.setdefault((bone, prop), [])
                slot.append((w, v))
        for pb in self.rig.pose.bones:                   # what no clip keys stays at rest
            pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
        for (bone, prop), parts in sums.items():
            pb = self.rig.pose.bones.get(bone)
            if pb is None:
                continue
            total = sum(w for w, _ in parts)
            if prop == "rotation_quaternion":            # the page's mixer: a weighted sum, each turned the near way round, made unit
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


def lamp_of_lantern():
    """Where the lantern's pane hangs in the island: the lamp inside it, through its post's instance."""
    for o in bpy.data.objects:
        if o.instance_type == "COLLECTION" and o.instance_collection and o.instance_collection.name.startswith("lantern_post"):
            for c in o.instance_collection.all_objects:
                if c.type == "LIGHT" and c.data.get("glow") == "lantern":
                    return o.matrix_world @ c.matrix_world.translation
    return None


class Stage:
    """dock.py's island at 2, with the Light chip's goblin, taper, lantern, night and camera set to any u."""

    def __init__(self):
        dock.stand(FIRST)
        import assemble
        import goblin_anim as ga
        import night
        for m in (ga, night):
            importlib.reload(m)
        self.scene = bpy.context.scene
        self.rig = Rig()
        self.taper, self.flame = assemble.ride_taper(self.scene, self.rig.rig, "belt_loop")
        self.cam = self.scene.camera
        self.base = self.cam.location.copy()
        self.at = bpy.data.objects["goblin_at"]

    def set(self, u):
        import assemble
        import night
        import world_assets as wa
        scene, b = self.scene, beat(u)
        cam = self.cam                                   # the drift: the look point up, the camera with it, and in along its line of sight
        cam.location = self.base + Vector((0, 0, b["camera"]["up"])) + (dock.END["look"] - self.base).normalized() * dock.END["d"] * b["camera"]["into"]
        scene.world.mist_settings.start = wa.DOCK["fade"][0] - cam.location.y
        g = b["goblin"]
        self.at.location, self.at.rotation_euler = (g["x"], g["y"], g["z"]), (0, 0, math.radians(g["yaw"]))
        self.rig.pose(b["clips"])
        assemble.ride_taper(scene, self.rig.rig, SOCKETS[b["taper"]["socket"]], float(b["taper"]["lit"]))
        night.apply(scene, b["night"], lantern=b["lantern"])
        bpy.context.view_layer.update()
        return b


def stand(u, stage=None):
    """The island as the page shows it at u, the goblin posed in the blend of the clips playing there."""
    stage = stage or Stage()
    b = stage.set(u)
    g = b["goblin"]
    playing = {k: (round(w, 3), round(t, 3)) for k, (w, t) in b["clips"].items() if w > 1e-3}
    print("CHIP u", u, "clips", playing, "goblin", [round(v, 3) for v in (g["x"], g["y"], g["z"], g["yaw"])],
          "taper", SOCKETS[b["taper"]["socket"]], "lit" if b["taper"]["lit"] else "out", "lantern", round(b["lantern"], 3), "night", round(b["night"], 3),
          "brim", round(b["brim"], 3), "camera", {k: round(v, 4) for k, v in b["camera"].items()})
    return stage


def small(out, wide=1100):
    img = bpy.data.images.load(out)
    w, h = img.size
    img.scale(min(w, wide), round(min(w, wide) * h / w))
    img.file_format = "JPEG"
    img.filepath_raw = out[:-4] + "_small.jpg"
    img.save()
    bpy.data.images.remove(img)


def render(u, part="", folder=None, name=None, jpeg=True):
    import kit
    out = os.path.join(folder or os.path.join(kit.OUT, "look", OUT), name or f"chip_u{u:g}{part}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    if jpeg:
        small(out)
    print("WROTE", out)


def crop_on(point, half=CLOSE_HALF, scale=300):
    """Render only the square round a point of the island, at `scale` percent."""
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    r = scene.render
    c = world_to_camera_view(scene, scene.camera, point)
    tall = half * SIZE[0] / SIZE[1]
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = c.x - half, c.x + half
    r.border_min_y, r.border_max_y = c.y - tall, c.y + tall
    r.resolution_percentage = scale


def crop_off():
    r = bpy.context.scene.render
    r.use_border = r.use_crop_to_border = False
    r.resolution_percentage = 100


def close(u):
    """The same frame, only the part round the goblin, at three times the size: for looking at hands, feet and the taper."""
    crop_on(bpy.data.objects["goblin_at"].matrix_world.translation + Vector((0, 0, 0.7)))
    render(u, "_close")
    crop_off()


def follow(u):
    """Where the close film looks at u: his middle, eased so the frame glides rather than jerks with each step."""
    pts = []
    for k in range(-6, 7):                               # a bounded window of the path either side
        g = beat(clamp(u + k * 0.01, FIRST, LAST))["goblin"]
        pts.append((math.exp(-(k / 4) ** 2), Vector((g["x"], g["y"], g["z"] + 0.65))))
    total = sum(w for w, _ in pts)
    return sum((p * (w / total) for w, p in pts), Vector())


def film(view, first, last):
    """Frames first to last - 1 of a film of the whole beat at an even pace, numbered so the runs join."""
    import kit
    stage = Stage()
    folder = os.path.join(kit.OUT, "work", "light_film", view)
    os.makedirs(folder, exist_ok=True)
    scene = stage.scene
    scene.cycles.samples = 40
    for i in range(max(0, first), min(last, FILM_FRAMES)):     # bounded: one run renders at most last - first frames
        u = FIRST + (LAST - FIRST) * i / (FILM_FRAMES - 1)
        stage.set(u)
        if view == "close":
            crop_on(follow(u), scale=200)
        render(u, folder=folder, name=f"f_{i:04d}.png", jpeg=False)
        crop_off()
    print("FILM", view, first, "to", min(last, FILM_FRAMES) - 1, "in", folder)


# ---------------------------------------------------------------- how near he comes to things
def clearances():
    """The least distance from his skin to the seat log, the fire's stones and the lowest peg's tip, along u (the peg
    while he is off the post: on it, his hands and feet hold the pegs)."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    stage = Stage()
    deps = bpy.context.evaluated_depsgraph_get()

    def solid(match, keep=None):
        """A BVH of the island's instanced pieces whose objects match, in island space."""
        verts, polys = [], []
        for o in bpy.data.objects:
            if o.instance_type != "COLLECTION" or not o.instance_collection:
                continue
            for c in o.instance_collection.all_objects:
                if c.type != "MESH" or not match(o.instance_collection.name, c.name):
                    continue
                mw = o.matrix_world @ c.matrix_world
                me = c.data
                base = len(verts)
                pts = [mw @ v.co for v in me.vertices]
                verts += pts
                polys += [[base + i for i in p.vertices] for p in me.polygons if keep is None or keep([pts[i] for i in p.vertices])]
        return BVHTree.FromPolygons(verts, polys) if polys else None
    import world_assets as wa
    foot = wa.ground(*wa.LANTERN_AT)
    targets = {
        "seat log": solid(lambda col, name: col.startswith("seat_log")),
        "fire stones": solid(lambda col, name: col.startswith("campfire") and "rock" in name.lower()),
        "lowest peg": solid(lambda col, name: col.startswith("lantern_post") and name.split(".")[0] == "pegs",
                            keep=lambda pts: max(p.z for p in pts) < foot + wa.PEGS[0][0] + 0.12),
    }
    print("CLEAR targets", {k: v is not None for k, v in targets.items()})
    skin = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == stage.rig.rig]      # his own pieces, not the taper
    best = {k: (9.0, None) for k in targets}
    post = solid(lambda col, name: col.startswith("lantern_post") and name.split(".")[0] in ("lantern_post", "pegs", "lantern_arm", "lantern_brace"))
    worst_in = (0, None)
    for i in range(0, 201, 2):                           # bounded: every 0.02 of u
        u = FIRST + i / 100
        stage.set(u)
        deps.update()
        pts = []
        for o in skin:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            mw = o.matrix_world
            pts += [mw @ v.co for v in me.vertices]
            ev.to_mesh_clear()
        for name, tree in targets.items():
            if tree is None or (name == "lowest peg" and 2.55 <= u <= 3.12):      # on the post his hands and feet are meant to be on the pegs
                continue
            near = min(tree.find_nearest(p, 2.0)[3] or 9.0 for p in pts[::2])
            if near < best[name][0]:
                best[name] = (near, u)
        if post is not None and 2.54 <= u <= 3.14:       # on the post: how much of him is inside it or its pegs, deeper than 5 mm
            inside = 0
            for p in pts:
                at, normal, _, d = post.find_nearest(p, 0.3)
                if at is not None and d > 0.005 and (p - at).dot(normal) < 0:
                    inside += 1
            worst_in = max(worst_in, (inside, u), key=lambda w: w[0])
    for name, (d, u) in best.items():
        print(f"CLEAR {name}: {d:.3f} m at u {u}" if u is not None else f"CLEAR {name}: none")
    print(f"CLEAR on the post, most of his points inside the post or its pegs at once: {worst_in[0]} at u {worst_in[1]}")


def run():
    if "path" in STEPS:
        write_path()
    if "clear" in STEPS:
        clearances()
    if "film" in STEPS:
        film(VIEW, FROM, TO)
    stage = None
    for u in AT_US if "stand" in STEPS else ():           # bounded: the u's asked for
        stage = stand(u, stage)
        if "render" in STEPS:
            render(u)
        if "close" in STEPS:
            close(u)


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
