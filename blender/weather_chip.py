"""Beat 3, the Weather chip (u 3.9 to 6, plan 4b, stop 2): a cloud drifts in, the goblin lassoes it from the dirt right
of the fire and hauls it down over his end of the camp; it rains; he shakes it and it snows; he slips the loop and
shoos it off. One function of u (`beat`) says where everything is, on the island as chips.py leaves it at 3.9, and
the page plays what this writes, as it does chips.py's.

    node live.mjs run weather_chip.py GG_STEPS=clips GG_U=4 GG_VIEW=wide GG_FROM=0 GG_TO=0    the 19 clips that were there before, new file against old
    node live.mjs run weather_chip.py GG_STEPS=kit ...          the signpost's snow cap into out/kit and its manifest
    node live.mjs run weather_chip.py GG_STEPS=path ...         out/kit/chips.json: the Light chip as chips.py has it and this beat after
                                                                it, the five takes, the weather's numbers; with its checks
    node live.mjs run weather_chip.py GG_STEPS=feet ...         how far his skin goes under the turf along the beat
    node live.mjs run weather_chip.py GG_STEPS="stand render close" GG_U="4.06 4.26" ...     out/look/weather/chip_u4.06.png (and _close)
    node live.mjs run weather_chip.py GG_STEPS=film GG_VIEW=wide GG_FROM=0 GG_TO=48 GG_U=4    frames of a film of u 3.9 to 6 at an even pace,
                                                                out/work/weather_film/<view>/f_0000.png (GG_VIEW=close follows him)

Pass every GG_ value each time: the open session remembers the last ones. Run after goblin_lp.py GG_STEPS=kit (his 25
clips) and dock.py; `path` after chips.py's own numbers are as they should be, since it takes the Light chip from it.

chips.json then holds both beats. `scroll` runs from 2 to 6 at 100 samples a unit: up to 3.9 exactly as chips.py writes
it, from 3.91 this beat. Its weather tracks: `cloud` (the weather cloud's middle and belly height, and its squash:
`sx` across, `sz` up, about its belly), `grey` (how far the clouds have gone grey), `rain`, `snow`, `hush` (how far the
fireflies and stars are put out by the weather) and `line` (see LINE: `coil` 1 while the rope is on his belt, `reach`
how far the thrown loop has flown from his hand to the cloud, `held` how far the line runs through his hands rather
than hanging free, `sway` how far its loose end swings across, metres). `takes` has chips.py's two and this beat's
three: rain_on, snow_on and clear.
"""
import bisect
import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEPS = os.environ.get("GG_STEPS", "path").split()
AT_US = [float(u) for u in os.environ.get("GG_U", "4").split()]
VIEW = os.environ.get("GG_VIEW", "wide")
FROM, TO = int(os.environ.get("GG_FROM", "0")), int(os.environ.get("GG_TO", "0"))
for key, value in (("GG_STEPS", ""), ("GG_U", "3.89"), ("GG_VIEW", "wide"), ("GG_FROM", "0"), ("GG_TO", "0"), ("GG_STILLS", ""), ("GG_TAKES", ""),
                   ("GG_FRAMES", "dock"), ("GG_CLOSE", "0")):
    os.environ[key] = value                              # chips.py, dock.py and weather_look.py run their own steps when read: none
import chips  # noqa: E402

importlib.reload(chips)
import weather  # noqa: E402
import weather_look  # noqa: E402

importlib.reload(weather)
importlib.reload(weather_look)
from dock import clamp, heading, seg, smooth, turn_to  # noqa: E402

FIRST, LAST = 3.90, 6.00
PER_U = chips.PER_U
TAKES = dict(rain_on=(4.00, 5.15), snow_on=(5.28, 5.68), clear=(5.68, 5.96))
SPOT, YAW = weather_look.STAGE["spot"], weather_look.STAGE["yaw"]
CLOUD = dict(off=(8.9, 1.1, 3.35), catch=weather_look.STAGE["cloud"]["catch"], park=weather.WEATHER["cloud"]["park"],
             out=(9.4, 1.5, 3.7))                        # where it comes in from and goes out to: just out of the dock frame's right edge
SQUASH = 0.14                                            # the cloud's squash at a yank: this much wider, 0.8 of it less tall, about its belly
JERK = (-0.12, -0.05, -0.08)                             # how far the caught cloud is yanked toward him as the line snaps taut
WALK = (4.00, 4.24)                                      # his walk from where he blew the lantern out to his spot
TURNS = ((4.00, 4.13), (4.12, 4.32))                     # his turn to the way he walks, then to face +X (by scroll, eased, so no sample turns him over 8 degrees)
HAUL = (4.34, 4.78)                                      # the cloud comes down to its park as he hauls
LEAVE = (5.70, 5.90)                                     # it lifts away up and to the right, out of the frame by 5.9
GREY, RAIN, SNOW = ((4.80, 4.95), (5.72, 5.93)), ((4.95, 5.15), (5.30, 5.42)), ((5.40, 5.60), (5.72, 5.93))
HUSH = weather.HUSH                                      # night.py's fireflies and stars are drawn at night amount x (1 - hush x this)
# The line, one rule (see line_points): the loop puff on the cloud's belly; the right hand's hollow (the grip.r bone's
# head) and the left hand (the hand.l bone's tail); the spot on the turf behind him the slack runs to; the hanging cord's
# length below the puff; the throw's arc and the loop's radius; how many points a line is drawn with.
LINE = dict(puff=list(weather.WEATHER["cloud"]["puff"]), scale=weather.WEATHER["cloud"]["scale"], right="grip.r", left="hand.l", behind=0.45,
            length=2.49, arc=0.6, ring=0.15, points=24, sway=dict(swing=0.25, period=0.38, decay=0.15))
# The rows: from which u, the clip, the fade into it (centre, width). A row runs to the next one's start.
ROWS = [
    (3.90, "idle_alive", None, None),                    # chips.py's last row goes on: he stands where he blew the lantern out
    (WALK[0], "walk", 4.01, 0.02),                       # a shadow comes over the camp; he walks to his spot
    (4.24, "throw_rope", 4.245, 0.02),                   # the loop leaves his hand at 4.30, drops over the puff at 4.31
    (HAUL[0], "haul_cloud", HAUL[0], 0.02),
    (4.80, "dust_hands", 4.80, 0.02),                    # lets the line go; it swings to hang beside him
    (4.95, "rain_start", 4.95, 0.02),
    (5.15, "idle_alive", 5.15, 0.02),                    # hunched in the rain, the brim down
    (5.28, "shake_cloud", 5.28, 0.02),
    (5.52, "catch_flake", 5.52, 0.02),
    (5.68, "shoo", 5.68, 0.02),                          # the loop slips at 5.70, the rope is on his belt at 5.72
    (5.84, "fix_hood", 5.84, 0.02),
    (5.96, "idle_alive", 5.96, 0.04),                    # where fix_hood's step back leaves him: over 4 samples, so no step is over 0.05 m
]
BRIM_DOWN = 6                                            # the row whose stand keeps the brim down
FILM_FRAMES, FILM_FPS = 336, 24
OUT = "weather"


def lerp(a, b, k):
    return a + (b - a) * k


def vlerp(a, b, k):
    return tuple(lerp(x, y, k) for x, y in zip(a, b))


def table():
    return [(a, b, clip, c, f) for (a, clip, c, f), b in zip(ROWS, [r[0] for r in ROWS[1:]] + [LAST])]


def row_at(clip, frame):
    """The u at which a frame of the row playing that clip (the first one) comes."""
    import goblin_anim as ga
    for a, b, name, c, f in table():
        if name == clip:
            return a + (b - a) * frame / ga.CLIPS[clip][1]


# ---------------------------------------------------------------- the cloud and the line
def puff(cloud):
    """The loop puff's foot on the belly of a cloud at (x, y, z, sx, sz)."""
    x, y, z, sx = cloud[:4]
    return Vector((x + LINE["puff"][0] * LINE["scale"] * sx, y + LINE["puff"][1] * LINE["scale"] * sx, z))


def hands_at():
    """Where his hands about are as he hauls: what the line taken in is counted from."""
    import world_assets as wa
    return Vector((SPOT[0], SPOT[1], wa.ground(*SPOT) + 0.95))


def cloud_at(u):
    """The weather cloud at u: (x, y, belly z, squash across, squash up)."""
    import goblin_anim as ga
    catch, release = row_at("throw_rope", ga.THROW[1]), row_at("throw_rope", ga.THROW[0])
    off, c, p, out = (Vector(v) for v in (CLOUD["off"], CLOUD["catch"], CLOUD["park"], CLOUD["out"]))
    if u < WALK[0]:
        at = off
    elif u < catch:                                       # comes in fast and slows: still drifting as the loop lands
        k = seg(u, WALK[0], catch)
        at = off.lerp(c, 1 - (1 - k) ** 1.6)
    elif u < HAUL[1]:
        jerk = Vector(JERK) * (smooth(seg(u, catch, catch + 0.006)) * (1 - smooth(seg(u, catch + 0.006, catch + 0.03))))
        at = c.lerp(p, chips.glide(seg(u, *HAUL))) + jerk
    elif u < LEAVE[0]:
        at = p
    else:
        k = seg(u, *LEAVE)
        lift = Vector(weather_look.STAGE["cloud"]["leave"])
        at = p.lerp(lift, smooth(min(1.0, k * 2))) if k < 0.5 else lift.lerp(out, ((k - 0.5) * 2) ** 1.5)
    yanks = 0.0
    for f in ga.SHAKES:                                   # the squash at each yank: wider, flatter, never taller
        yanks = max(yanks, smooth(1 - abs(u - row_at("shake_cloud", f)) / 0.012))
    sx, sz = 1 + SQUASH * yanks, 1 - 0.8 * SQUASH * yanks
    return (at.x, at.y, at.z - 0.06 * yanks, sx, sz)


def rope_in(u):
    """Metres of line hauled in at u, from the catch: how far the puff has come toward his hands."""
    h = hands_at()
    c, now = cloud_at(HAUL[0]), cloud_at(clamp(u, HAUL[0], HAUL[1]))
    return max(0.0, (puff(c) - h).length - (puff(now) - h).length)


def line_state(u):
    """coil, reach, held and sway at u (see the module's docstring)."""
    import goblin_anim as ga
    off_belt, release, catch = row_at("throw_rope", 6), row_at("throw_rope", ga.THROW[0]), row_at("throw_rope", ga.THROW[1])
    let_go, grab, let_go2 = (4.80, 4.815), (5.28, 5.32), (5.52, 5.538)
    slips, belted = row_at("shoo", ga.SLIPS), row_at("shoo", ga.BELTED)
    coil = 0.0 if off_belt <= u < belted else 1.0
    reach = smooth(seg(u, release, catch)) * (1 - smooth(seg(u, slips, slips + 0.012)))
    held = 1.0 if u < let_go[1] else 0.0
    held *= 1 - smooth(seg(u, *let_go))
    held = max(held, smooth(seg(u, *grab)) * (1 - smooth(seg(u, *let_go2))), smooth(seg(u, 5.683, 5.69)) * float(u < slips + 0.012))
    sw = LINE["sway"]
    sway = 0.0
    if let_go[0] <= u < grab[0]:
        since = u - let_go[0]
        sway = sw["swing"] * math.exp(-since / sw["decay"]) * math.cos(math.tau * since / sw["period"])
    elif let_go2[0] <= u < 5.683:
        since = u - let_go2[0]
        sway = 0.5 * sw["swing"] * math.exp(-since / sw["decay"]) * math.cos(math.tau * since / sw["period"])
    return dict(coil=coil, reach=reach, held=held, sway=sway)


def line_points(b, right, left):
    """The line at a beat sample, as points: nothing while the rope is on his belt; the loop in his hand and in flight
    while `reach` is under 1; else from the puff through his hands (nearer one first) to the turf behind him, `held`
    of the way from hanging straight down beside him by LINE['length'] with its loose end swung `sway` across."""
    import world_assets as wa
    L, n = b["line"], LINE["points"]
    if L["coil"] >= 0.5:
        return []
    g = b["goblin"]
    a = puff((b["cloud"]["x"], b["cloud"]["y"], b["cloud"]["z"], b["cloud"]["sx"]))
    if L["reach"] < 1.0:
        k = L["reach"]
        tip = right.lerp(a, k) + Vector((0, 0, LINE["arc"] * 4 * k * (1 - k)))
        pts = [right.lerp(tip, i / (n - 1)) for i in range(n)] if (tip - right).length > 0.05 else [right]
        r = LINE["ring"]                                 # the loop, hanging from the tip in the camera's plane
        return pts + [tip + Vector((math.sin(t / 8 * math.tau) * r, 0, -r + math.cos(t / 8 * math.tau) * r)) for t in range(1, 9)]
    yaw = math.radians(g["yaw"])
    back = Vector((-math.sin(yaw), math.cos(yaw), 0)) * LINE["behind"]
    turf = Vector((g["x"] + back.x, g["y"] + back.y, wa.ground(g["x"] + back.x, g["y"] + back.y) + 0.03))
    near, far = sorted((right, left), key=lambda p: (p - a).length)
    held = wa.resample([a, near, far, turf], n)
    hang = wa.resample([a, a - Vector((-L["sway"], 0, LINE["length"]))], n)
    return [h.lerp(f, L["held"]) for h, f in zip(hang, held)]


# ---------------------------------------------------------------- where he goes
_light = {}


def light_end():
    """chips.py's clip times and goblin at 3.9, worked out once a run."""
    if not _light:
        _light.update(times=chips.played(FIRST, False)[0], goblin=chips.beat(FIRST, False)["goblin"])
    return _light


def walker(u):
    """His spot and turn on the ground: where chips.py leaves him, walked to SPOT, turned to face it on the way and
    then to face +X; after fix_hood, its step back."""
    import world_assets as wa
    start = light_end()["goblin"]
    a = (start["x"], start["y"])
    k = chips.glide(seg(u, *WALK))
    at = (lerp(a[0], SPOT[0], k), lerp(a[1], SPOT[1], k))
    way = heading(a, SPOT)
    yaw = turn_to(turn_to(start["yaw"], way, chips.glide(seg(u, *TURNS[0]), 0.3)), YAW, chips.glide(seg(u, *TURNS[1]), 0.3))
    return at, yaw, wa.ground(*at)


def stepped_back():
    import goblin_anim as ga
    y = math.radians(YAW)
    d = ga.STEP_BACK / ga.M
    return (SPOT[0] - math.sin(y) * d, SPOT[1] + math.cos(y) * d)


def times(u):
    """Each clip's own time at u, seconds: the Light chip's as it left them at 3.9, idle_alive and walk going on."""
    import goblin_anim as ga
    base = light_end()["times"]
    out = dict(base)
    out["rest"] = (u - 1.96) * 2.0
    out["idle_alive"] = base["idle_alive"] + chips.STAND_PACE * sum(clamp(u, a, b) - a for a, b, clip, c, f in table() if clip == "idle_alive")
    start = light_end()["goblin"]
    out["walk"] = base["walk"] + math.dist((start["x"], start["y"]), SPOT) * chips.glide(seg(u, *WALK)) / chips.dock.WALK_SPEED
    for a, b, clip, c, f in table():
        if clip in ("idle_alive", "walk"):
            continue
        if clip == "haul_cloud":
            out[clip] = rope_in(u) / ga.HAUL_SPEED
        elif u >= a or clip not in out:
            out[clip] = seg(u, a, b) * ga.CLIPS[clip][1] / ga.FPS
    return out


def clock(u):
    """Seconds into the beat at u with every clip at its own speed."""
    import goblin_anim as ga
    t = times(u)
    total = chips.STAND_PACE * sum(clamp(u, a, b) - a for a, b, clip, c, f in table() if clip == "idle_alive")
    total += t["walk"] - times(FIRST)["walk"]
    for a, b, clip, c, f in table():
        if clip == "haul_cloud":
            total += t[clip]
        elif clip not in ("idle_alive", "walk"):
            total += seg(u, a, b) * ga.CLIPS[clip][1] / ga.FPS
    return total


def beat(u):
    """Everything of the Weather chip at u, as the page plays it."""
    import goblin_anim as ga
    u = clamp(u, FIRST, LAST)
    rows, t = table(), times(u)
    faded = [1.0] + [smooth((u - c) / f + 0.5) for a, b, name, c, f in rows[1:]] + [0.0]
    weights = [faded[i] * (1 - faded[i + 1]) for i in range(len(rows))]
    total = sum(weights) or 1.0
    at, yaw, g = walker(u)
    import world_assets as wa

    def root(i):
        if i == len(rows) - 1:                          # after fix_hood, where its step back leaves him
            p = stepped_back()
            return (p[0], p[1], wa.ground(*p))
        return (at[0], at[1], g)
    x, y, z = (sum(w / total * root(i)[k] for i, w in enumerate(weights)) for k in range(3))
    clips = {}
    for (a, b, name, c, f), w in zip(rows, weights):
        clips[name] = clips.get(name, 0.0) + w / total
    brim = sum(w / total * (1.0 if i == BRIM_DOWN else ga.CLIPS[rows[i][2]][0](t[rows[i][2]]).get("brim", 0.0)) for i, w in enumerate(weights) if w > 0)
    cx, cy, cz, sx, sz = cloud_at(u)
    rain = smooth(seg(u, *RAIN[0])) * (1 - smooth(seg(u, *RAIN[1])))
    snow = smooth(seg(u, *SNOW[0])) * (1 - smooth(seg(u, *SNOW[1])))
    return dict(
        goblin=dict(x=x, y=y, z=z, yaw=yaw),
        clips={name: (clips.get(name, 0.0), t[name]) for name in set(t) | set(clips)},
        taper=dict(socket=0, lit=0), lantern=0.0,
        night=smooth(seg(u, *chips.NIGHT_FALLS)) * (1 - smooth(seg(u, *chips.DAY_BACK))),
        brim=brim, camera=dict(up=0.0, into=0.0),
        cloud=dict(x=cx, y=cy, z=cz, sx=sx, sz=sz),
        grey=smooth(seg(u, *GREY[0])) * (1 - smooth(seg(u, *GREY[1]))), rain=rain, snow=snow, hush=max(rain, snow),
        line=line_state(u),
    )


QUIET = dict(cloud=dict(x=CLOUD["off"][0], y=CLOUD["off"][1], z=CLOUD["off"][2], sx=1.0, sz=1.0), grey=0.0, rain=0.0, snow=0.0, hush=0.0,
             line=dict(coil=1.0, reach=0.0, held=0.0, sway=0.0))


def track(us, last=None):
    """This beat at each of those u, as lists in chips.py's shape with the weather's beside them."""
    out = dict(goblin=dict(x=[], y=[], z=[], yaw=[]), clips={}, taper=dict(socket=[], lit=[]), lantern=[], night=[], brim=[], camera=dict(up=[], into=[]),
               cloud=dict(x=[], y=[], z=[], sx=[], sz=[]), grey=[], rain=[], snow=[], hush=[], line=dict(coil=[], reach=[], held=[], sway=[]))
    for u in us:
        b = beat(u)
        g = b["goblin"]
        last = g["yaw"] if last is None else turn_to(last, g["yaw"], 1.0)
        for k in ("x", "y", "z"):
            out["goblin"][k].append(round(g[k], 4))
        out["goblin"]["yaw"].append(round(last, 3))
        for name, (w, t) in b["clips"].items():
            out["clips"].setdefault(name, dict(w=[], t=[]))
            out["clips"][name]["w"].append(round(w, 4))
            out["clips"][name]["t"].append(round(t, 4))
        out["taper"]["socket"].append(0)
        out["taper"]["lit"].append(0)
        for k in ("lantern", "night", "brim", "grey", "rain", "snow", "hush"):
            out[k].append(round(b[k], 4))
        out["camera"]["up"].append(0.0)
        out["camera"]["into"].append(0.0)
        for k in ("x", "y", "z", "sx", "sz"):
            out["cloud"][k].append(round(b["cloud"][k], 4))
        for k in ("coil", "reach", "held", "sway"):
            out["line"][k].append(round(b["line"][k], 4))
    return out


def joined(light, ours):
    """chips.py's scroll up to 3.9 and this beat's after it, in one: what either lacks is padded (a clip not playing
    keeps its time and has no weight; the weather is quiet before 3.9)."""
    n0, n1 = len(light["lantern"]), len(ours["lantern"])
    out = {}
    for key in set(light) | set(ours):
        a, b = light.get(key), ours.get(key)
        if key == "clips":
            out[key] = {}
            for name in set(a) | set(b):
                ca, cb = a.get(name), b.get(name)
                out[key][name] = dict(w=(ca["w"] if ca else [0.0] * n0) + (cb["w"] if cb else [0.0] * n1),
                                      t=(ca["t"] if ca else [0.0] * n0) + (cb["t"] if cb else [ca["t"][-1]] * n1))
        elif isinstance(b, dict):
            out[key] = {k: (a[k] if a else [QUIET[key][k]] * n0) + b[k] for k in b}
        else:
            out[key] = (a if a is not None else [QUIET[key]] * n0) + b
    return out


def take(name, scroll):
    """One of this beat's actions sampled along its own progress, as chips.take does the Light chip's."""
    u0, u1 = TAKES[name]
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
    out = track(at, scroll["goblin"]["yaw"][round((u0 - chips.FIRST) * PER_U)])
    out["clips"] = {clip: c for clip, c in out["clips"].items() if any(c["w"])}
    g = out["goblin"]
    walking = times(u1)["walk"] - times(u0)["walk"]
    return dict(span=[u0, u1], seconds=round(long, 3), walking=round(walking, 3), rate=chips.RATE,
                entry=dict(x=g["x"][0], y=g["y"][0], z=g["z"][0], yaw=g["yaw"][0]), u=[round(u, 4) for u in at], **out)


def largest(a, b, path=""):
    """The largest difference between two JSON values of the same shape, and where."""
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


def write_path():
    kit, wa, assemble = chips.fresh()
    import goblin_anim as ga
    import night
    light_us = [chips.FIRST + i / PER_U for i in range(round((FIRST - chips.FIRST) * PER_U) + 1)]
    light = chips.track(light_us)
    ours = track([FIRST + i / PER_U for i in range(1, round((LAST - FIRST) * PER_U) + 1)], light["goblin"]["yaw"][-1])
    scroll = joined(light, ours)
    takes = {name: chips.take(name, light) for name in chips.TAKES}
    takes.update({name: take(name, scroll) for name in TAKES})
    with open(os.path.join(wa.KIT, "layout.json")) as fh:
        signpost = next(i for i in json.load(fh)["instances"] if i["slot"] == "signpost")
    out = dict(per_u=PER_U, span=[chips.FIRST, LAST], sockets=list(chips.SOCKETS),
               files=dict(taper="taper__a.glb", cloud="cloud__a.glb", snow_cap="snow_cap__signpost.glb"), scroll=scroll, takes=takes,
               night=night.NIGHT, fireflies=night.fireflies(), stars=night.stars(),
               weather=dict(look=weather.WEATHER, streaks=weather.streaks(), flakes=weather.flakes(), hush=HUSH, line=LINE,
                            squash=dict(across=SQUASH, up=-0.8 * SQUASH, about="belly"),
                            snow_cap=dict(at=signpost["pos"], yaw=signpost["yaw"], grows="each piece up from its own foot, by snow"),
                            gl_rope="his belt coil is drawn only while line.coil is 1", brim_row=[ROWS[BRIM_DOWN][0], ROWS[BRIM_DOWN + 1][0]]))
    path = os.path.join(wa.KIT, "chips.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes;", len(scroll["lantern"]), "scroll samples")
    # checks: the Light chip as it was, the takes' lengths, the steps, the staging's numbers in the clips
    with open(os.path.join(kit.OUT, "kit_before_weather", "chips.json")) as fh:
        was = json.load(fh)
    n = len(light_us)
    cut = lambda v: {k: cut(x) for k, x in v.items()} if isinstance(v, dict) else v[:n]        # noqa: E731
    worst = largest(cut({k: was["scroll"][k] for k in was["scroll"]}), cut({k: scroll[k] for k in was["scroll"]}))
    print("CHECK scroll 2.00 to 3.90 against the file before: largest difference", worst[0], "at", worst[1])
    for name in chips.TAKES:
        worst = largest(was["takes"][name], takes[name])
        print("CHECK take", name, "against the file before: largest difference", worst[0], "at", worst[1])
    for name in TAKES:
        t = takes[name]
        print("TAKE", name, "seconds", t["seconds"], "walking", t["walking"], "samples", len(t["u"]), "entry", t["entry"], "clips", sorted(t["clips"]))
    g = scroll["goblin"]
    i0 = n - 1
    move = max((math.dist((g["x"][i], g["y"][i], g["z"][i]), (g["x"][i - 1], g["y"][i - 1], g["z"][i - 1])), chips.FIRST + i / PER_U) for i in range(i0 + 1, len(g["x"])))
    turn = max((abs(g["yaw"][i] - g["yaw"][i - 1]), chips.FIRST + i / PER_U) for i in range(i0 + 1, len(g["x"])))
    print("STEP 3.90 to 6.00: largest move", round(move[0], 4), "m at u", round(move[1], 2), "; largest turn", round(turn[0], 3), "deg at u", round(turn[1], 2))
    import world_assets as wa2
    rig_of = lambda p: Vector((p[0] - SPOT[0], p[1] - SPOT[1], p[2] - wa2.ground(*SPOT)))                 # noqa: E731
    y = math.radians(YAW)

    def own(p):                                          # island metres from his feet to his own space, rig units
        v = rig_of(p)
        return Vector((v.x * math.cos(y) + v.y * math.sin(y), -(v.x * math.sin(y) - v.y * math.cos(y)), v.z)) * ga.M
    print("CHECK staging in the clips: catch puff", [round(v, 3) for v in own(puff(cloud_at(row_at("throw_rope", ga.THROW[1]) + 0.0005)))], "W_CATCH",
          [round(v, 3) for v in ga.W_CATCH], "; park puff", [round(v, 3) for v in own(puff(cloud_at(5.0)))], "W_PARK", [round(v, 3) for v in ga.W_PARK])
    cue = {k: round(v, 4) for k, v in dict(off_belt=row_at("throw_rope", 6), release=row_at("throw_rope", ga.THROW[0]), catch=row_at("throw_rope", ga.THROW[1]),
                                           slips=row_at("shoo", ga.SLIPS), belted=row_at("shoo", ga.BELTED)).items()}
    print("CUES", cue, "shakes", [round(row_at("shake_cloud", f), 4) for f in ga.SHAKES], "hauled in", round(rope_in(HAUL[1]), 3), "m")


# ---------------------------------------------------------------- the 19 clips that were there before
def clips_check():
    """Every clip the old library file has, frame by frame, against the new one: the largest difference in any
    channel (rotations as quaternion components, locations in rig units)."""
    import goblin_anim as ga
    import kit
    old, new = {}, {}
    for path, into, tag in ((os.path.join(kit.OUT, "lib", "goblin_lp_before_weather.blend"), old, "old"), (os.path.join(kit.OUT, "lib", "goblin_lp.blend"), new, "new")):
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.actions = [a for a in src.actions if a in ga.CLIPS]
        for a in dst.actions:
            into[a.name.split(".")[0]] = a
            a.name = f"cmp_{tag}_{a.name.split('.')[0]}"
    worst, per = (0.0, None), {}
    for name, a in old.items():
        b = new.get(name)
        ca, cb = chips.channels(a), chips.channels(b)
        d = 0.0
        for key, curves in ca.items():
            for i, fc in curves.items():
                other = cb.get(key, {}).get(i)
                if other is None:
                    d = float("inf")
                    continue
                for f in range(ga.CLIPS[name][1] + 1):          # bounded: every frame of the clip
                    d = max(d, abs(fc.evaluate(f) - other.evaluate(f)))
        per[name] = d
        worst = max(worst, (d, name), key=lambda w: w[0])
    print("CLIPS old", len(old), "new", len(new), "new names", sorted(set(new) - set(old)))
    print("CLIPS largest difference over the old clips:", worst[0], "in", worst[1], "; any over 1e-6:", {k: v for k, v in per.items() if v > 1e-6})
    for a in list(old.values()) + list(new.values()):
        bpy.data.actions.remove(a)


def export_cap():
    """The signpost's snow cap into the kit, and its entry into the manifest; nothing else is written again."""
    kit, wa, assemble = chips.fresh()
    chips.dock.empty_scene()
    kit, wa, assemble = chips.fresh()
    for lib in list(bpy.data.libraries):
        if os.path.basename(lib.filepath) == "snow_cap__signpost.blend":
            bpy.data.libraries.remove(lib)
    path = os.path.join(wa.KIT, "manifest.json")
    with open(path) as f:
        manifest = json.load(f)
    entry = wa.export(wa.MODULES["snow_cap"]["signpost"]())
    manifest["slots"]["snow_cap"] = dict(default="signpost", variants=dict(signpost=entry))
    with open(path, "w") as f:
        json.dump(manifest, f, indent=1)
    print("MODULE snow_cap signpost", entry["bounds"], "WROTE", path, os.path.getsize(os.path.join(wa.KIT, entry["glb"])), "bytes")


# ---------------------------------------------------------------- the island at u
class Stage(chips.Stage):
    """chips.Stage's island, with this beat's goblin, cloud, line and weather set to any u."""

    def __init__(self):
        super().__init__()
        import goblin_anim as ga
        chips.Stage.set(self, FIRST)
        self.body = ga.Body(self.rig.rig)
        self.coil = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == self.rig.rig and o.name.startswith("gl_rope")]

    def set(self, u):
        import goblin_anim as ga
        import night
        scene, b = self.scene, beat(u)
        cam = self.cam
        cam.location = self.base
        g = b["goblin"]
        self.at.location, self.at.rotation_euler = (g["x"], g["y"], g["z"]), (0, 0, math.radians(g["yaw"]))
        self.rig.pose(b["clips"])
        brim = self.rig.rig.pose.bones["hood_brim"]
        brim.rotation_mode = "QUATERNION"
        brim.rotation_quaternion = Quaternion(self.body.brim, math.radians(ga.BRIM_DROP * b["brim"]))
        import assemble
        assemble.ride_taper(scene, self.rig.rig, "belt_loop", 0.0)
        c = b["cloud"]
        o = weather_look.cloud((c["x"], c["y"], c["z"]))
        s = weather.WEATHER["cloud"]["scale"]
        o.scale = (s * c["sx"], s * c["sx"], s * c["sz"])
        for p in self.coil:
            p.hide_render = p.hide_viewport = b["line"]["coil"] < 0.5
        night.apply(scene, b["night"], lantern=0.0)
        weather.apply(scene, b["rain"], b["snow"], cloud=b["grey"])
        bpy.context.view_layer.update()
        r = self.rig.rig
        right = r.matrix_world @ r.pose.bones[LINE["right"]].head
        left = r.matrix_world @ r.pose.bones[LINE["left"]].tail
        weather_look.line(line_points(b, right, left))
        bpy.context.view_layer.update()
        return b


def stand(u, stage=None):
    stage = stage or Stage()
    b = stage.set(u)
    g = b["goblin"]
    playing = {k: (round(w, 3), round(t, 3)) for k, (w, t) in b["clips"].items() if w > 1e-3}
    print("CHIP u", u, "clips", playing, "goblin", [round(v, 3) for v in (g["x"], g["y"], g["z"], g["yaw"])], "cloud", {k: round(v, 3) for k, v in b["cloud"].items()},
          "rain", round(b["rain"], 3), "snow", round(b["snow"], 3), "grey", round(b["grey"], 3), "brim", round(b["brim"], 3), "line", {k: round(v, 3) for k, v in b["line"].items()})
    return stage


def folder():
    import kit
    return os.path.join(kit.OUT, "look", OUT)


def follow(u):
    """Where the close film looks at u: his middle, eased."""
    pts = []
    for k in range(-6, 7):                               # a bounded window either side
        g = beat(clamp(u + k * 0.01, FIRST, LAST))["goblin"]
        pts.append((math.exp(-(k / 4) ** 2), Vector((g["x"], g["y"], g["z"] + 0.7))))
    total = sum(w for w, _ in pts)
    return sum((p * (w / total) for w, p in pts), Vector())


def film(view, first, last):
    import kit
    stage = Stage()
    out = os.path.join(kit.OUT, "work", "weather_film", view)
    os.makedirs(out, exist_ok=True)
    stage.scene.cycles.samples = 40
    for i in range(max(0, first), min(last, FILM_FRAMES)):     # bounded: at most last - first frames a run
        u = FIRST + (LAST - FIRST) * i / (FILM_FRAMES - 1)
        stage.set(u)
        if view == "close":
            chips.crop_on(follow(u), scale=200)
        chips.render(u, folder=out, name=f"f_{i:04d}.png", jpeg=False)
        chips.crop_off()
    print("FILM", view, first, "to", min(last, FILM_FRAMES) - 1, "in", out)


def feet():
    """How far below the turf under his root his skin goes along the beat, every 0.02 of u, and where."""
    import world_assets as wa
    stage = Stage()
    deps = bpy.context.evaluated_depsgraph_get()
    skin = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == stage.rig.rig]
    worst, per = (0.0, None), {}
    for i in range(0, round((LAST - FIRST) * 50) + 1):     # bounded
        u = FIRST + i / 50
        b = stage.set(u)
        deps.update()
        g = b["goblin"]
        low, turf = 9.0, wa.ground(g["x"], g["y"])
        for o in skin:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            low = min(low, min((o.matrix_world @ v.co).z for v in me.vertices) - turf)
            ev.to_mesh_clear()
        clip = max(b["clips"].items(), key=lambda kv: kv[1][0])[0]
        per[clip] = min(per.get(clip, 9.0), low)
        worst = min(worst, (low, round(u, 2)), key=lambda w: w[0])
    print("FEET lowest skin against the turf under it:", round(worst[0], 4), "m at u", worst[1], "; by clip", {k: round(v, 4) for k, v in per.items()})


def run():
    if "clips" in STEPS:
        clips_check()
    if "kit" in STEPS:
        export_cap()
    if "path" in STEPS:
        write_path()
    if "feet" in STEPS:
        feet()
    if "film" in STEPS:
        film(VIEW, FROM, TO)
    stage = None
    for u in AT_US if "stand" in STEPS else ():           # bounded: the u's asked for
        stage = stand(u, stage)
        if "render" in STEPS:
            chips.render(u, folder=folder(), name=f"chip_u{u:g}.png")
        if "close" in STEPS:
            chips.crop_on(follow(u))
            chips.render(u, folder=folder(), name=f"chip_u{u:g}_close.png")
            chips.crop_off()


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
