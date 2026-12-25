"""The Light chip's two takes, cut to play in real time. In the story the scroll no longer scrubs this beat: it cues
these and the page plays them at their own speed (story-v1/src/island/chips.ts).

chips.py's takes are its scrubbed beat read at an even pace, every walk at its clip's own careful stride: 24 seconds
from the dock to the lit lantern, which the page then ran at two to four and a half times speed. These are the same
route, the same clips and the same cues, timed in seconds instead. He scurries where he walked, an acted clip runs at
no more than MOST times its own speed, each row fades into the next over a stated part of a second, and the whole is
sampled RATE times a second, so the page blends between samples a frame apart.

    node live.mjs run light_take.py GG_STEPS=write                     out/kit/chips.json: takes.light_on and takes.light_off replaced, and their two quick ones; all else as it was
    node live.mjs run light_take.py GG_STEPS="stand render" GG_TAKE=light_on GG_T="2.9 5.0 9.9"
                                                                       the island at those seconds of a take, out/look/light_take/light_on_t2.9.png

Pass every GG_ value each time: the open session remembers the last ones. Run after chips.py, weather_chip.py and
encounters_chip.py have written chips.json (this only replaces its own four takes in it), then copy chips.json to the site.

From the fire he leaps to the lantern's arm with the lit taper in his hand (goblin_anim `leap`, its frames in the air
spread over AIR), lights it, slides down the post and drops.

light_on_quick and light_off_quick are the same two for the homepage at rest, where nobody has scrolled to see him work:
cut, not hurried. He is by the post already, where either take leaves him: the taper comes out of his belt alight, he
springs for the arm from where he stands, hops down off it as soon as the taper is out, and there is no slide down the
post, no hood to straighten and no long stand. (Their `slide` cue is that hop.)
Each ends exactly as its long one does. If he stands elsewhere the page has him spring from there (`bow`, chips.ts).

Each take also carries `cues`, in seconds: when the taper catches, when the lantern is lit, when he is off the ground,
when he lands. The page hangs its sparks, its flare and its dust on what the tracks do; the cues tell it when he can
be called away (he drops from the post first).
"""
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

STEPS = os.environ.get("GG_STEPS", "write").split()
AT_TS = [float(t) for t in os.environ.get("GG_T", "0").split()]
TAKE = os.environ.get("GG_TAKE", "light_on")
os.environ["GG_STEPS"] = ""                              # chips.py and dock.py run their steps when they are read: none
import chips  # noqa: E402

importlib.reload(chips)
import dock  # noqa: E402
from dock import clamp, heading, seg, smooth, turn_to  # noqa: E402

RATE = 30                                                # samples a second
MOST = 1.5                                               # nothing plays faster than this many times its own speed
PACE = dict(draw_taper=1.25, dip_taper=1.3, leap=1.0, light_lantern=1.25, land=1.15, fix_hood=1.15, blow_out=1.15)
DRAW = 0.50                                              # seconds of draw_taper played: the reach and the pull. The look he gives it is cut
AIR = 0.80                                               # seconds he is in the air, from the fire to the lantern's arm
BOW = 0.55                                               # metres that leap is bowed out toward the camera, to pass in front of the lantern
JOIN = 20                                                # the frame of light_lantern he lands in: hooked over the arm, the taper in his hand
SCURRY = 1.3                                             # his scurry at its briskest, times its own speed: about 1.2 m/s
EASE = 0.18                                              # the part of a leg he gets up to speed over, and the part he slows over
ARRIVE = 0.22                                            # seconds, the last of a scurry, over which he settles into the first pose of what he does next
NIGHT, DAY = 2.2, 1.6                                    # seconds night takes to fall once the lantern is lit, and the day to come back once it is out
SETTLE = 0.45                                            # seconds over which his feet come up onto the turf from Beat 1's height
# the quick takes' own: each clip's pace, the seconds he is in the air, the night's fall and the day's return
QUICK = dict(draw_taper=1.4, leap=1.15, light_lantern=1.4, blow_out=1.4)
QUICK_AIR, QUICK_NIGHT, QUICK_DAY = 0.70, 1.2, 1.05
HOP = 0.52                                               # and from the arm down to the turf: he hops off it where the long take slides down the post
REACH = 0.20                                             # draw_taper's own second it is taken up at: his hand all but at his belt
DRAWN = 0.56                                             # draw_taper's own second at which the taper is up, and alight
PINCHED = 48                                             # the frame of light_lantern by which the taper is out: down he goes, and it is back in his belt
AWAY = 0.17                                              # this many seconds after he lands, as his hand comes down past it
BREATH = 0.72                                            # blow_out's own second it is taken up at: the breath half drawn
ASIDE = 0.38                                             # metres his spring is bowed out toward the camera, for each metre further off he starts
SPANS = dict(light_on=(2.00, 3.53), light_off=(3.55, 3.92))     # where on the scroll each starts and ends: a click holds him at the end's u
IDLE_AT = 1.0                                            # idle_alive's own time while he stands in a take: the page runs it on from there
OUT = "light_take"                                       # out/look/<OUT>: where this pass's pictures go
SPANS.update(light_on_quick=SPANS["light_on"], light_off_quick=SPANS["light_off"])
GROUND = ("rest", "scurry", "draw_taper", "dip_taper", "idle_alive", "blow_out")     # the rows where the walker has him


def ga():
    import goblin_anim
    return goblin_anim


def long(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def secs(clip):
    """How long a clip lasts at its pace here."""
    return ga().CLIPS[clip][1] / ga().FPS / PACE.get(clip, 1.0)


def leg(pts, x, before, end, turn_in, turn_out):
    """x of the way through a leg: where he is, which way he faces and how far he has gone (chips.walker's rule)."""
    total = long(pts)
    s = total * chips.glide(x, EASE)
    at, yaw = pts[0], before
    if s > 0:
        at = dock.along(pts, s)[0]
        way, corner = heading(pts[0], pts[1]), 0.0
        for a, b, c in zip(pts, pts[1:], pts[2:]):       # a corner is turned over a metre of the way
            corner += math.dist(a, b)
            way = turn_to(way, heading(b, c), smooth((s - corner) / 1.0 + 0.5))
        way = turn_to(before, way, smooth(clamp(x) / turn_in))
        yaw = way if end is None else turn_to(way, end, smooth((clamp(x) - 1 + turn_out) / turn_out))
    return at, yaw, s


# ---------------------------------------------------------------- light_on
def plan_on():
    """When each thing starts, in seconds, and the leg he scurries."""
    g, sp = ga(), chips.spots()
    middle = sp["start"][0]
    speed = g.SCURRY_SPEED * SCURRY
    legs = dict(a=[middle, sp["fire"]])
    t = dict(go=0.10)                                    # a breath, then he is off
    t["fire"] = t["go"] + long(legs["a"]) / (speed * (1 - EASE))
    t["draw"] = t["fire"] - 0.02                         # he pulls up, and then his hand goes to his belt
    t["dip"] = t["draw"] + DRAW
    t["catch"] = t["dip"] + g.CUES["dip_taper"]["catch"] / g.FPS / PACE["dip_taper"]
    t["crouch"] = t["catch"] + 0.38                      # the flame has taken: down he goes for the spring
    t["off"] = t["crouch"] + g.LEAP[0] / g.FPS / PACE["leap"]
    t["on"] = t["off"] + AIR                             # onto the lantern's arm
    t["light"] = t["on"] - JOIN / g.FPS / PACE["light_lantern"]      # light_lantern's own start, were it played from its first frame
    t["slide"] = t["light"] + secs("light_lantern")
    t["land"] = t["slide"] + secs("slide_down")
    t["hood"] = t["land"] + secs("land")
    t["stand"] = t["hood"] + secs("fix_hood")
    t["end"] = round((t["stand"] + 0.4) * RATE) / RATE
    t["lit"] = t["light"] + g.CUES["light_lantern"]["lit"] / g.FPS / PACE["light_lantern"]
    # the take table: the row, from when, and the fade into it (where it is centred, how wide). Out of a scurry he
    # fades into a clip's first pose before it starts (ARRIVE): faded while its hand is already turning to the taper,
    # the two poses of that arm are too far apart to blend, and the blend flips from one way round to the other
    rows = [
        ("rest", 0.0, None, None),                       # as dock.py leaves him
        ("scurry", t["go"], t["go"] + 0.10, 0.26),
        ("draw_taper", t["draw"], t["draw"] - ARRIVE / 2, ARRIVE),
        ("dip_taper", t["dip"], t["dip"], 0.20),         # the taper catches at CUES catch
        # from his squat at the fire, the taper up out of it: the spring, and the air. Not before the taper is up: as it
        # comes his wrist passes half a turn from the leap's, and a blend there flips from one way round to the other
        ("leap", t["crouch"], t["crouch"] + 0.02, 0.24),
        ("light_lantern", t["on"] - 0.12, t["on"] - 0.03, 0.18),     # he comes down onto the arm already hooked over it
        ("slide_down", t["slide"], t["slide"], 0.12),
        ("land", t["land"], t["land"], 0.10),
        ("fix_hood", t["hood"], t["hood"], 0.14),
        ("idle_alive", t["stand"], t["stand"] + 0.10, 0.36),
    ]
    return t, rows, legs


def shot_on(now):
    """Everything of light_on, `now` seconds in: what chips.beat gives for a u."""
    import world_assets as wa
    g, sp = ga(), chips.spots()
    t, rows, legs = plan_on()
    now = clamp(now, 0.0, t["end"])
    middle, turned, far = sp["start"]

    # where the walker has him, and how far he has scurried
    at, yaw, gone = middle, turned, dict(a=0.0)
    if now > t["go"]:
        at, yaw, gone["a"] = leg(legs["a"], seg(now, t["go"], t["fire"]), turned, sp["fire_yaw"], 0.6, 0.5)
    if now >= t["hood"]:
        at, yaw = sp["stood"], sp["face"]

    def once(clip, start):                               # a clip played once through from `start`, at its pace
        return clamp((now - start) * PACE.get(clip, 1.0), 0.0, g.CLIPS[clip][1] / g.FPS)
    flown = seg(now, t["off"], t["on"])                  # how far through the air he is
    times = {
        "rest": (2.0 - 1.96) * 2.0 + now,                # idle_alive stepped, as dock.py has it from 1.96, run on
        "scurry": gone["a"] / g.SCURRY_SPEED,
        # the leap's crouch and spring at its pace; its frames in the air are spread over however long he is up there
        "leap": min(once("leap", t["crouch"]), g.LEAP[0] / g.FPS) + flown * (g.LEAP[1] - g.LEAP[0]) / g.FPS,
        "light_lantern": max(once("light_lantern", t["light"]), JOIN / g.FPS),      # nothing of it before the frame he lands in
        "idle_alive": IDLE_AT,
    }
    for name, start, c, f in rows:
        if name not in times:
            times[name] = once(name, start)
    frame = {clip: s * g.FPS for clip, s in times.items()}

    here = max(i for i, row in enumerate(rows) if row[1] <= now)
    clip = rows[here][0]
    faded = [1.0] + [smooth((now - c) / f + 0.5) for name, start, c, f in rows[1:]] + [0.0]
    raw = {}
    for i, row in enumerate(rows):
        raw[row[0]] = raw.get(row[0], 0.0) + faded[i] * (1 - faded[i + 1])
    total = sum(raw.values()) or 1.0

    def ground(p):
        return wa.ground(*p) - sp["g0"] * (1 - smooth(seg(now, 0.0, SETTLE)))
    top = g.TOP_T * g.CLIMB_RISE
    high = {"light_lantern": top, "slide_down": chips.lerp(top, g.DROP, smooth((frame["slide_down"] - 2) / 10))}
    # the leap: thrown from his squat at the fire to his place on the arm, as a thrown thing goes (he gets there as he
    # stops rising), and bowed out toward the camera, round the lantern that hangs between
    fire, there = sp["fire"], (*sp["line"], sp["foot"] + top)
    rise = there[2] - ground(fire)
    up = (rise + 4.9 * AIR * AIR) / AIR * (flown * AIR) - 4.9 * (flown * AIR) ** 2
    bow = BOW * math.sin(math.pi * flown)
    flight = (chips.lerp(fire[0], there[0], flown) - g.ARM.y * bow, chips.lerp(fire[1], there[1], flown) + g.ARM.x * bow,
              ground(fire) + up, turn_to(sp["fire_yaw"], g.POST_YAW, smooth(flown / 0.75)))
    k = clamp(frame["land"] / g.LAND_AT)
    line, land = sp["line"], sp["land"]
    drop = (chips.lerp(line[0], land[0], smooth(k)), chips.lerp(line[1], land[1], smooth(k)),
            chips.lerp(sp["foot"], ground(land), smooth(k)) + g.DROP * (1 - k * k), turn_to(g.POST_YAW, sp["face"], smooth(k)))

    def root(name):
        if name == "leap":
            return flight
        if name in high:
            return (*line, sp["foot"] + high[name], g.POST_YAW)
        if name == "land":
            return drop
        if name == "fix_hood":
            return (*land, ground(land), sp["face"])
        return (*at, ground(at), yaw)
    x, y, z = (sum(w / total * root(name)[axis] for name, w in raw.items()) for axis in range(3))

    # the taper rides as the clip that carries it has it; through the leap it is in his hand, alight
    socket, burns = ("grip.r", True) if clip == "leap" else g.taper_at(clip, math.floor(frame[clip] + 1e-6))
    drift = smooth(seg(now, t["off"], t["on"])) * (1 - smooth(seg(now, t["slide"], t["hood"] + 0.5)))
    clips = {name: (w / total, times[name]) for name, w in raw.items()}

    def brim_of(name, s):
        return g.CLIPS[name][0](s).get("brim", 0.0) if name in g.CLIPS else 0.0
    return dict(
        goblin=dict(x=x, y=y, z=z, yaw=root(clip)[3]),
        clips=clips,
        taper=dict(socket=chips.SOCKETS.index(socket), lit=int(burns)),
        lantern=float(now >= t["lit"]),
        night=smooth((now - t["lit"]) / NIGHT),
        brim=sum(w * brim_of(name, s) for name, (w, s) in clips.items() if w > 0),
        camera=dict(up=chips.DRIFT["up"] * drift, into=chips.DRIFT["into"] * drift),
    )


def cues_on():
    g = ga()
    t = plan_on()[0]
    return dict(
        catch=t["catch"],
        lit=t["lit"],
        pinch=t["light"] + g.CUES["light_lantern"]["pinch"] / g.FPS / PACE["light_lantern"],
        air=[t["off"], t["on"]],                         # in the air: he cannot be called away till he is on the arm
        # on the post from then till his feet meet the turf; the slide and the drop are what the page plays from
        # wherever he is on it when he is called away
        post=[t["on"], t["land"] + g.CUES["land"]["contact"] / g.FPS / PACE["land"]],
        slide=[t["slide"], t["land"]],
        contact=t["land"] + g.CUES["land"]["contact"] / g.FPS / PACE["land"],
        landed=t["hood"],
    )


# ---------------------------------------------------------------- light_off
def plan_off():
    g = ga()
    t = dict(blow=0.12)
    t["stand"] = t["blow"] + secs("blow_out")
    t["puff"] = t["blow"] + g.CUES["blow_out"]["puff"] / g.FPS / PACE["blow_out"]
    t["out"] = t["blow"] + g.CUES["blow_out"]["out"] / g.FPS / PACE["blow_out"]
    t["end"] = round((max(t["stand"] + 0.35, t["out"] + DAY)) * RATE) / RATE
    rows = [("idle_alive", 0.0, None, None), ("blow_out", t["blow"], t["blow"] + 0.10, 0.24), ("idle_alive", t["stand"], t["stand"] + 0.10, 0.36)]
    return t, rows


def shot_off(now):
    """Everything of light_off, `now` seconds in: he blows the lantern out from where light_on leaves him."""
    import world_assets as wa
    g, sp = ga(), chips.spots()
    t, rows = plan_off()
    now = clamp(now, 0.0, t["end"])
    times = {"idle_alive": IDLE_AT, "blow_out": clamp((now - t["blow"]) * PACE["blow_out"], 0.0, g.CLIPS["blow_out"][1] / g.FPS)}
    faded = [1.0] + [smooth((now - c) / f + 0.5) for name, start, c, f in rows[1:]] + [0.0]
    raw = {}
    for i, row in enumerate(rows):
        raw[row[0]] = raw.get(row[0], 0.0) + faded[i] * (1 - faded[i + 1])
    total = sum(raw.values()) or 1.0
    f = times["blow_out"] * g.FPS
    since = f - g.CUES["blow_out"]["puff"]               # the first puff: the flame leans and comes back. The second puts it out
    lantern = 0.0 if now >= t["out"] else 1 - (1 - chips.DIP) * smooth(1 - abs(since) / 4)
    at = sp["stood"]
    return dict(
        goblin=dict(x=at[0], y=at[1], z=wa.ground(*at), yaw=sp["face"]),
        clips={name: (w / total, times[name]) for name, w in raw.items()},
        taper=dict(socket=0, lit=0),
        lantern=lantern,
        night=1 - smooth((now - t["out"]) / DAY),
        brim=sum(w / total * g.CLIPS[name][0](times[name]).get("brim", 0.0) for name, w in raw.items() if w > 0),
        camera=dict(up=0.0, into=0.0),
    )


def cues_off():
    t = plan_off()[0]
    return dict(puff=t["puff"], out=t["out"])


# ---------------------------------------------------------------- the quick two
def fade(rows, now):
    """How much each clip weighs, `now` seconds in, off a take table."""
    faded = [1.0] + [smooth((now - c) / f + 0.5) for name, start, c, f in rows[1:]] + [0.0]
    raw = {}
    for i, row in enumerate(rows):
        raw[row[0]] = raw.get(row[0], 0.0) + faded[i] * (1 - faded[i + 1])
    total = sum(raw.values()) or 1.0
    return {name: w / total for name, w in raw.items()}


def plan_on_quick():
    g = ga()

    def at(clip, frame):                                 # the seconds a clip takes to a frame of it
        return frame / g.FPS / QUICK[clip]
    t = dict(draw=0.03)
    t["catch"] = t["draw"] + (DRAWN - REACH) / QUICK["draw_taper"]
    t["crouch"] = t["catch"]                             # the taper is up: down he goes for the spring
    t["off"] = t["crouch"] + at("leap", g.LEAP[0])
    t["on"] = t["off"] + QUICK_AIR
    t["light"] = t["on"] - at("light_lantern", JOIN)
    t["lit"] = t["light"] + at("light_lantern", g.CUES["light_lantern"]["lit"])
    t["pinch"] = t["light"] + at("light_lantern", g.CUES["light_lantern"]["pinch"])
    t["hop"] = t["light"] + at("light_lantern", PINCHED)
    t["contact"] = t["hop"] + HOP
    t["stand"] = t["contact"] + 0.12                     # up out of the squash into his stand
    t["end"] = math.ceil(max(t["stand"] + 0.28, t["lit"] + QUICK_NIGHT) * RATE) / RATE
    rows = [
        ("idle_alive", 0.0, None, None),
        ("draw_taper", t["draw"], t["draw"] + 0.07, 0.18),
        ("leap", t["crouch"], t["crouch"] + 0.05, 0.22),
        ("light_lantern", t["on"] - 0.12, t["on"] - 0.05, 0.22),
        ("leap", t["hop"], t["hop"] + 0.06, 0.20),       # its frames in the air again, on the way down
        ("idle_alive", t["stand"], t["stand"] + 0.12, 0.30),
    ]
    return t, rows


def shot_on_quick(now):
    """Everything of light_on_quick, `now` seconds in: from where a take leaves him, up to the arm and down again."""
    import world_assets as wa
    g, sp = ga(), chips.spots()
    t, rows = plan_on_quick()
    now = clamp(now, 0.0, t["end"])

    def once(clip, start):
        return clamp((now - start) * QUICK[clip], 0.0, g.CLIPS[clip][1] / g.FPS)
    down = now >= t["lit"]                               # the leap he is on is the one down off the arm
    flown = seg(now, t["hop"], t["contact"]) if down else seg(now, t["off"], t["on"])
    times = {
        "idle_alive": IDLE_AT,
        "draw_taper": REACH + once("draw_taper", t["draw"]),
        "leap": (g.LEAP[0] / g.FPS if down else min(once("leap", t["crouch"]), g.LEAP[0] / g.FPS)) + flown * (g.LEAP[1] - g.LEAP[0]) / g.FPS
        + (once("leap", t["contact"]) if down else 0.0),
        "light_lantern": max(once("light_lantern", t["light"]), JOIN / g.FPS),
    }
    frame = {clip: s * g.FPS for clip, s in times.items()}
    clip = rows[max(i for i, row in enumerate(rows) if row[1] <= now)][0]
    weights = fade(rows, now)

    top, line, stood, face = g.TOP_T * g.CLIMB_RISE, sp["line"], sp["stood"], sp["face"]
    turf = wa.ground(*stood)
    # the spring, as light_on's leap: a thrown thing, at the arm as it stops rising
    rise, s = sp["foot"] + top - turf, flown * QUICK_AIR
    flight = (chips.lerp(stood[0], line[0], flown), chips.lerp(stood[1], line[1], flown),
              turf + (rise + 4.9 * QUICK_AIR ** 2) / QUICK_AIR * s - 4.9 * s * s, turn_to(face, g.POST_YAW, smooth(flown / 0.75)))
    # and the hop down, straight to where he will stand: off the arm a hand's breadth up, then he falls
    drop = (chips.lerp(line[0], stood[0], flown), chips.lerp(line[1], stood[1], flown),
            chips.lerp(sp["foot"] + top, turf, flown) + 4.9 * HOP * HOP * flown * (1 - flown), turn_to(g.POST_YAW, face, smooth(flown)))
    root = {"leap": drop if down else flight, "light_lantern": (*line, sp["foot"] + top, g.POST_YAW)}
    stand_ = (*stood, turf, face)
    x, y, z = (sum(w * root.get(name, stand_)[axis] for name, w in weights.items()) for axis in range(3))
    if clip == "leap":
        socket, burns = "grip.r" if now < t["contact"] + AWAY else "belt_loop", not down
    else:
        socket, burns = g.taper_at(clip, math.floor(frame[clip] + 1e-6))
        burns = burns or (clip == "draw_taper" and now >= t["catch"])
    return dict(
        goblin=dict(x=x, y=y, z=z, yaw=root.get(clip, stand_)[3]),
        clips={name: (w, times[name]) for name, w in weights.items()},
        taper=dict(socket=chips.SOCKETS.index(socket), lit=int(burns)),
        lantern=float(now >= t["lit"]),
        night=smooth((now - t["lit"]) / QUICK_NIGHT),
        brim=sum(w * g.CLIPS[name][0](times[name]).get("brim", 0.0) for name, w in weights.items() if w > 0),
        camera=dict(up=0.0, into=0.0),                   # the homepage's framing holds still
    )


def cues_on_quick():
    t = plan_on_quick()[0]
    return dict(catch=t["catch"], lit=t["lit"], pinch=t["pinch"], air=[t["off"], t["on"]], post=[t["on"], t["hop"]],
                slide=[t["hop"], t["contact"]], contact=t["contact"], landed=t["stand"])


def plan_off_quick():
    g = ga()

    def at(frame):
        return t["blow"] + (frame / g.FPS - BREATH) / QUICK["blow_out"]
    t = dict(blow=0.03)
    t["puff"], t["out"] = at(g.CUES["blow_out"]["puff"]), at(g.CUES["blow_out"]["out"])
    t["stand"] = at(g.CLIPS["blow_out"][1])
    t["end"] = math.ceil(max(t["stand"] + 0.28, t["out"] + QUICK_DAY) * RATE) / RATE
    rows = [("idle_alive", 0.0, None, None), ("blow_out", t["blow"], t["blow"] + 0.08, 0.20), ("idle_alive", t["stand"], t["stand"] + 0.10, 0.30)]
    return t, rows


def shot_off_quick(now):
    """Everything of light_off_quick, `now` seconds in: light_off from the breath already half drawn."""
    import world_assets as wa
    g, sp = ga(), chips.spots()
    t, rows = plan_off_quick()
    now = clamp(now, 0.0, t["end"])
    times = {"idle_alive": IDLE_AT, "blow_out": clamp(BREATH + (now - t["blow"]) * QUICK["blow_out"], BREATH, g.CLIPS["blow_out"][1] / g.FPS)}
    weights = fade(rows, now)
    since = times["blow_out"] * g.FPS - g.CUES["blow_out"]["puff"]
    at = sp["stood"]
    return dict(
        goblin=dict(x=at[0], y=at[1], z=wa.ground(*at), yaw=sp["face"]),
        clips={name: (w, times[name]) for name, w in weights.items()},
        taper=dict(socket=0, lit=0),
        lantern=0.0 if now >= t["out"] else 1 - (1 - chips.DIP) * smooth(1 - abs(since) / 4),
        night=1 - smooth((now - t["out"]) / QUICK_DAY),
        brim=sum(w * g.CLIPS[name][0](times[name]).get("brim", 0.0) for name, w in weights.items() if w > 0),
        camera=dict(up=0.0, into=0.0),
    )


def cues_off_quick():
    t = plan_off_quick()[0]
    return dict(puff=t["puff"], out=t["out"])


SHOTS = dict(light_on=(shot_on, plan_on, cues_on), light_off=(shot_off, plan_off, cues_off),
             light_on_quick=(shot_on_quick, plan_on_quick, cues_on_quick), light_off_quick=(shot_off_quick, plan_off_quick, cues_off_quick))


# ---------------------------------------------------------------- the takes, as the page reads them
def take(name, last_yaw=None):
    shot, plan, cues = SHOTS[name]
    end = plan()[0]["end"]
    n = round(end * RATE)
    out = dict(goblin=dict(x=[], y=[], z=[], yaw=[]), clips={}, taper=dict(socket=[], lit=[]), lantern=[], night=[], brim=[], camera=dict(up=[], into=[]))
    frames = [shot(k / RATE) for k in range(n + 1)]
    names = sorted({c for b in frames for c, (w, s) in b["clips"].items() if w > 1e-4})
    for b in frames:
        g = b["goblin"]
        last_yaw = g["yaw"] if last_yaw is None else turn_to(last_yaw, g["yaw"], 1.0)      # no jumps of a turn round
        for k in ("x", "y", "z"):
            out["goblin"][k].append(round(g[k], 4))
        out["goblin"]["yaw"].append(round(last_yaw, 3))
        for c in names:
            w, s = b["clips"].get(c, (0.0, 0.0))
            out["clips"].setdefault(c, dict(w=[], t=[]))
            out["clips"][c]["w"].append(round(w, 4))
            out["clips"][c]["t"].append(round(s, 4))
        for k in ("socket", "lit"):
            out["taper"][k].append(b["taper"][k])
        for k in ("lantern", "night", "brim"):
            out[k].append(round(b[k], 4))
        out["camera"]["up"].append(round(b["camera"]["up"], 4))
        out["camera"]["into"].append(round(b["camera"]["into"], 5))
    u0, u1 = SPANS[name]
    g = out["goblin"]
    return dict(span=[u0, u1], seconds=round(n / RATE, 4), rate=RATE, entry=dict(x=g["x"][0], y=g["y"][0], z=g["z"][0], yaw=g["yaw"][0]),
                u=[round(chips.lerp(u0, u1, k / n), 4) for k in range(n + 1)],
                cues={k: ([round(x, 3) for x in v] if isinstance(v, list) else round(v, 3)) for k, v in cues().items()}, **out)


def report(name, tk):
    """What the page will play: how fast each clip runs while it weighs anything, how fast he moves and turns, and
    whether the weights on a bone add up to one."""
    g, n = tk["goblin"], len(tk["u"])
    fastest = {}
    for c, tr in tk["clips"].items():
        rate = max((abs(tr["t"][i] - tr["t"][i - 1]) * RATE for i in range(1, n) if min(tr["w"][i], tr["w"][i - 1]) > 0.05), default=0.0)
        fastest[c] = round(rate, 2)
    move = max(math.dist((g["x"][i], g["y"][i]), (g["x"][i - 1], g["y"][i - 1])) * RATE for i in range(1, n))
    fall = max(abs(g["z"][i] - g["z"][i - 1]) * RATE for i in range(1, n))
    turn = max(abs(g["yaw"][i] - g["yaw"][i - 1]) * RATE for i in range(1, n))
    all_of = [sum(tr["w"][i] for tr in tk["clips"].values()) for i in range(n)]
    print("TAKE", name, tk["seconds"], "s,", n, "samples; entry", tk["entry"], "; ends", {k: g[k][-1] for k in g})
    print("TAKE", name, "clip speeds (times their own):", fastest)
    print("TAKE", name, f"fastest: {move:.2f} m/s along the ground, {fall:.2f} m/s up or down, {turn:.0f} deg/s of turn;",
          f"weights {min(all_of):.3f} to {max(all_of):.3f}")
    print("TAKE", name, "cues", tk["cues"])


def lay(scroll, tk, until):
    """A take laid evenly along the scroll over its span, and held from its end to `until`: the scroll's own beat is
    then the take, which the page plays in its own time when the scroll cues it (story-v1/src/island/act.ts). A clip
    the take does not play weighs nothing there."""
    u0, u1 = tk["span"]
    n = len(tk["u"]) - 1
    i0, i1, i2 = (round((u - chips.FIRST) * chips.PER_U) for u in (u0, u1, until))
    total = len(scroll["lantern"])

    def put(into, track, whole=False):
        for i in range(i0, i2 + 1):
            f = clamp((i - i0) / (i1 - i0)) * n
            k = min(int(f), n - 1)
            into[i] = track[round(f)] if whole else round(track[k] + (track[k + 1] - track[k]) * (f - k), 4)

    for k in ("x", "y", "z", "yaw"):
        put(scroll["goblin"][k], tk["goblin"][k])
    for name in set(scroll["clips"]) | set(tk["clips"]):
        c = scroll["clips"].setdefault(name, dict(w=[0.0] * total, t=[0.0] * total))
        if name in tk["clips"]:
            put(c["w"], tk["clips"][name]["w"])
            put(c["t"], tk["clips"][name]["t"])
        else:
            c["w"][i0:i2 + 1] = [0.0] * (i2 + 1 - i0)
    for k in ("socket", "lit"):
        put(scroll["taper"][k], tk["taper"][k], True)
    for k in ("lantern", "night", "brim"):
        put(scroll[k], tk[k])
    for k in ("up", "into"):
        put(scroll["camera"][k], tk["camera"][k])


def write():
    kit, wa, assemble = chips.fresh()
    path = os.path.join(wa.KIT, "chips.json")
    with open(path) as fh:
        was = json.load(fh)
    scroll = was["scroll"]
    start = scroll["goblin"]["yaw"][0]                   # his turn where the dock leaves him, so the take's goes on from it
    on = take("light_on", start)
    off = take("light_off", on["goblin"]["yaw"][-1])
    on_quick = take("light_on_quick", on["goblin"]["yaw"][-1])
    off_quick = take("light_off_quick", on["goblin"]["yaw"][-1])
    # the page has him spring from wherever he stands: which way that is bowed, and how far for each metre
    g = ga()
    on_quick["bow"] = [round(-g.ARM.y * ASIDE, 4), round(g.ARM.x * ASIDE, 4)]
    for name, tk in (("light_on", on), ("light_off", off), ("light_on_quick", on_quick), ("light_off_quick", off_quick)):
        report(name, tk)
    # the scroll's own Light is these two takes, lit from one's end to the other's start; what chips.py keyed there
    # (the walk, the pegs) is gone from it, and his turn runs on unbroken into the weather's
    lay(scroll, on, SPANS["light_off"][0])
    lay(scroll, off, SPANS["light_off"][1])
    scroll["clips"] = {name: c for name, c in scroll["clips"].items() if any(c["w"])}
    yaw = scroll["goblin"]["yaw"]
    for i in range(1, len(yaw)):
        yaw[i] = round(turn_to(yaw[i - 1], yaw[i], 1.0), 3)
    i = round((SPANS["light_off"][1] - chips.FIRST) * chips.PER_U)
    print("CHECK the scroll after light_off:", {k: scroll[k][i + 1] for k in ("lantern", "night")}, "goblin",
          {k: (scroll["goblin"][k][i], scroll["goblin"][k][i + 1]) for k in "x y yaw".split()}, "clips", sorted(scroll["clips"]))
    # the take must take him up where the dock leaves him, and hand him on where the scroll has him at each span's end
    i0 = 0
    ours = {k: on["goblin"][k][0] for k in "x y z yaw".split()}
    theirs = {k: scroll["goblin"][k][i0] for k in "x y z yaw".split()}
    print("CHECK light_on starts", ours, "the scroll at 2.0 has", theirs, "SAME" if ours == theirs else "DIFFERENT")
    for name, tk in (("light_on", on), ("light_off", off)):
        i = round((SPANS[name][1] - chips.FIRST) * chips.PER_U)
        ends = {k: tk["goblin"][k][-1] for k in "x y z".split()}
        there = {k: scroll["goblin"][k][i] for k in "x y z".split()}
        print("CHECK", name, "ends", ends, "the scroll at", SPANS[name][1], "has", there, f"{math.dist(tuple(ends.values()), tuple(there.values())):.4f} m apart")
    print("CHECK light_off starts", {k: off["goblin"][k][0] for k in "x y z yaw".split()}, "light_on ends", {k: on["goblin"][k][-1] for k in "x y z yaw".split()})
    was["takes"].update(light_on=on, light_off=off, light_on_quick=on_quick, light_off_quick=off_quick)
    with open(path, "w") as fh:
        json.dump(was, fh, separators=(",", ":"))
    print("WROTE", path, os.path.getsize(path), "bytes")


# ---------------------------------------------------------------- the island at a second of a take, for looking at
def pose(rig, clips):
    """Each bone is the weighted mean of what the clips that key it have it do."""
    g = ga()
    sums = {}
    for name, (w, s) in clips.items():
        if w <= 1e-4:
            continue
        clip = "idle_alive" if name == "rest" else name
        frames, loops = g.CLIPS[clip][1], g.CLIPS[clip][2]
        f = s * g.FPS % frames if loops else min(max(s * g.FPS, 0.0), frames)
        for (bone, prop), curves in rig.curves[clip].items():
            v = [curves[i].evaluate(f) if i in curves else 0.0 for i in range(max(curves) + 1)]
            sums.setdefault((bone, prop), []).append((w, v))
    for pb in rig.rig.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    for (bone, prop), parts in sums.items():
        pb = rig.rig.pose.bones.get(bone)
        if pb is None:
            continue
        total = sum(w for w, _ in parts)
        if prop == "rotation_quaternion":
            first, acc = Quaternion(parts[0][1]), Quaternion((0, 0, 0, 0))
            for w, v in parts:
                q = Quaternion(v)
                if q.dot(first) < 0:
                    q.negate()
                acc = Quaternion([a + b * w / total for a, b in zip(acc, q)])
            acc.normalize()
            pb.rotation_quaternion = acc
        else:
            setattr(pb, prop, [sum(w * v[i] for w, v in parts) / total for i in range(len(parts[0][1]))])


def stand(name, now, stage=None):
    import assemble
    import night
    import world_assets as wa
    stage = stage or chips.Stage()
    scene, b = stage.scene, SHOTS[name][0](now)
    cam = stage.cam
    cam.location = stage.base + Vector((0, 0, b["camera"]["up"])) + (dock.END["look"] - stage.base).normalized() * dock.END["d"] * b["camera"]["into"]
    scene.world.mist_settings.start = wa.DOCK["fade"][0] - cam.location.y
    g = b["goblin"]
    stage.at.location, stage.at.rotation_euler = (g["x"], g["y"], g["z"]), (0, 0, math.radians(g["yaw"]))
    pose(stage.rig, b["clips"])
    assemble.ride_taper(scene, stage.rig.rig, chips.SOCKETS[b["taper"]["socket"]], float(b["taper"]["lit"]))
    night.apply(scene, b["night"], lantern=b["lantern"])
    bpy.context.view_layer.update()
    print("TAKE", name, "t", now, "clips", {k: (round(w, 3), round(s, 3)) for k, (w, s) in b["clips"].items() if w > 1e-3},
          "goblin", [round(v, 3) for v in (g["x"], g["y"], g["z"], g["yaw"])], "taper", chips.SOCKETS[b["taper"]["socket"]],
          "lit" if b["taper"]["lit"] else "out", "lantern", round(b["lantern"], 3), "night", round(b["night"], 3))
    return stage


def run():
    if "write" in STEPS:
        write()
    stage = None
    for now in AT_TS if "stand" in STEPS else ():         # bounded: the seconds asked for
        stage = stand(TAKE, now, stage)
        if "render" in STEPS:
            import kit
            chips.render(now, folder=os.path.join(kit.OUT, "look", OUT), name=f"{TAKE}_t{now:g}.png")
        if "close" in STEPS:
            import kit
            chips.crop_on(bpy.data.objects["goblin_at"].matrix_world.translation + Vector((0, 0, 0.7)))
            chips.render(now, folder=os.path.join(kit.OUT, "look", OUT), name=f"{TAKE}_t{now:g}_close.png")
            chips.crop_off()


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
    run()
