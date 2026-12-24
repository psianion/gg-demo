"""Hands that hold: today's clips with every old key kept, and the fingers keyed on top.

What a hand holds is a line in the figure's own space (a rope, a stick, a haft) with a thickness. wrap() closes each
finger about that line until it touches, joint by joint from the knuckle out, and brings the thumb round the other side.
"""
import importlib
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import clip_core_v4 as c4

importlib.reload(c4)
from clip_core_v4 import FINGERS, G, GRIP, V, fingers, smooth  # noqa: E402

SLOT = dict(goblin="goblin__lp", bard="party__bard", fighter="party__fighter", monk="party__monk", warlock="party__warlock")


def today(who, clip):
    return next(a for a in bpy.data.actions if a.get("from") == SLOT[who] and a.name.split(".")[0] == clip)


def clips_of(who):
    return sorted({a.name.split(".")[0] for a in bpy.data.actions if a.get("from") == SLOT[who]})


def bag_of(act):
    return act.layers[0].strips[0].channelbags[0]


class Clip:
    """The poses a clip of today's has on the longer rig, read from its keys."""

    def __init__(self, who, clip, act=None):
        self.R = c4.Rest(bpy.data.objects[f"v3_{who}_rig"])
        self.act = act or today(who, clip)
        self.n = int(round(self.act.frame_range[1]))
        self.fc = {}
        for f in bag_of(self.act).fcurves:
            if '"' in f.data_path:
                self.fc.setdefault(f.data_path.split('"')[1], {}).setdefault(f.data_path.split(".")[-1], {})[f.array_index] = f
        self.cache = {}

    def pose(self, f):
        """Every bone's matrix in the rig's space at a frame; bones the clip does not key ride along."""
        if f in self.cache:
            return self.cache[f]
        out = {}
        for b in self.R.bones:
            ch = self.fc.get(b, {})
            get = lambda k, d: [ch[k][i].evaluate(f) if k in ch and i in ch[k] else d[i] for i in range(len(d))]            # noqa: E731,B023
            m = Matrix.LocRotScale(V(get("location", (0, 0, 0))), Matrix.Identity(3).to_quaternion() if "rotation_quaternion" not in ch else __import__("mathutils").Quaternion(get("rotation_quaternion", (1, 0, 0, 0))).normalized(), V(get("scale", (1, 1, 1))))
            out[b] = self.R.inherit(out, b) @ m
        self.cache[f] = out
        return out

    def moved(self, f, b):
        """How a point fixed to a bone at rest has moved."""
        return self.pose(f)[b] @ self.R.m[b].inverted()


def frame_of(R, s):
    """A hand at rest: the hollow of the palm, and the ways of the fingers, the thumb's side, the back."""
    m = R.m
    h = R.hand[s]
    k = [m[f"{n}.1.{s}"].translation for n in FINGERS]
    F, U = h @ V((0, 1, 0)), h @ V((0, 0, 1))
    T = (k[0] - k[3])
    T = (T - F * T.dot(F) - U * T.dot(U)).normalized()
    return sum(k, V()) / 4, F, T, U


# ---------------------------------------------------------------- closing on a thing
def girth(who):
    """How thick each finger is, joint by joint: {(finger, joint, side): metres in the rig's own units}, from the smooth body."""
    o = bpy.data.objects[f"v3_{who}"]
    rig = bpy.data.objects[f"v3_{who}_rig"]
    M = rig.matrix_world.inverted() @ o.matrix_world
    names = {g.index: g.name for g in o.vertex_groups}
    want, out = {}, {}
    for v in o.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda q: q.weight)
            n = names[g.group]
            if g.weight > 0.6 and n.split(".")[0] in FINGERS + ("thumb",):
                want.setdefault(n, []).append(M @ v.co)
    for n, ps in want.items():
        b = rig.data.bones[n]
        h, y = b.head_local, (b.tail_local - b.head_local).normalized()
        f, k, s = n.split(".")
        out[f, int(k), s] = float(np.median([((p - h) - y * (p - h).dot(y)).length for p in ps]))
    return out


def apart(a, b, p, d):
    """How near the segment a to b comes to the line through p along d."""
    n = 9
    return min((q - d * q.dot(d)).length for q in (a.lerp(b, i / (n - 1)) - p for i in range(n)))


def near(a, b, c, d):
    n = 7
    A, B = [a.lerp(b, i / (n - 1)) for i in range(n)], [c.lerp(d, i / (n - 1)) for i in range(n)]
    return min((x - y).length for x in A for y in B)


LIMIT = (82, 98, 62)


def wrap(R, s, at, way, r, thick, close=0.85, spare=0.0, oppose=None):
    """The shape of a hand closed about the line through `at` along `way` (from the knuckles' middle, in the hand's
    own ways: fingers, thumb's side, back), a thing of radius r. oppose: how far round the thing, in degrees from the
    palm the way the fingers go, the thumb's end is wanted: past 180 it comes round the other side to meet them. Returns the shape and how well each finger touches."""
    c, F, T, U = frame_of(R, s)
    o = R.m[f"wrist.{s}"].translation
    P = c - o + F * at[0] + T * at[1] + U * at[2]
    D = (F * way[0] + T * way[1] + U * way[2]).normalized()
    g = G((0, 0, 0), (0, 0, 0, 0), close, (0, 0, 0), 0)
    gap = {}
    for i, n in enumerate(FINGERS):
        rr = [thick[n, k, s] for k in (1, 2, 3)]
        def clear(q):                                        # the least room left between the finger and the thing
            sp = R.spots(s, q)
            pts = [sp[f"{n}.1"], sp[f"{n}.2"], sp[f"{n}.3"], sp[n]]
            return [apart(pts[k], pts[k + 1], P, D) - r - rr[k] * 0.92 for k in range(3)]
        for k in range(3):
            best = 0.0
            for a in np.arange(0, LIMIT[k] + 0.1, 2.0):
                q = g.copy()
                q[i * 3 + k] = a
                # the joints beyond go along half bent, so the first does not swing the whole finger past the thing
                for j in range(k + 1, 3):
                    q[i * 3 + j] = min(LIMIT[j], a * (0.9, 0.7)[j - 1])
                v = clear(q)
                if v[k] < spare or (k < 2 and min(v[k + 1:]) < -0.6 * rr[2]):
                    break
                best = a
            g[i * 3 + k] = best
        gap[n] = round(min(clear(g)), 3)
    rt = [thick["thumb", k, s] for k in (1, 2, 3)]
    fs = [[R.spots(s, g)[k] for k in (f"{n}.1", f"{n}.2", f"{n}.3", n)] for n in ("index", "middle")]

    def judge(q):
        sp = R.spots(s, q)
        t = [sp["thumb.1"], sp["thumb.2"], sp["thumb.3"], sp["thumb"]]
        d = [apart(t[k], t[k + 1], P, D) - r - rt[k] * 0.92 for k in range(3)]
        hit = 0.0
        for n, w in zip(("index", "middle"), fs):
            for k in range(3):
                for j in (1, 2):
                    hit += max(0.0, thick[n, k + 1, s] + rt[j] * 0.95 - near(w[k], w[k + 1], t[j], t[j + 1]))
        # over the index and middle fingers' ends, or along the thing: near it, through nothing
        score = 9 * sum(max(0.0, -x) for x in d) + 9 * hit + abs(d[2]) + 0.4 * abs(d[1]) + 0.0002 * (abs(q[16]) + abs(q[19] - 24) * 0.4)
        if oppose:
            e = sp["thumb"] - P
            e = e - D * e.dot(D)
            w = math.degrees(math.atan2(e.dot(F), e.dot(U))) % 360
            score += 0.0012 * abs((w - oppose + 180) % 360 - 180) + 0.0002 * abs(q[20]) + 0.0003 * abs(q[21])
        return score, [round(x, 3) for x in d], round(hit, 3)
    grid = [(x, a, b, e, 0, 0) for x in range(-6, 67, 6) for a in range(-12, 31, 6) for b in range(0, 49, 8) for e in range(0, 57, 14)]
    if oppose:
        grid = [(x, a, b, e, p, o) for x in range(0, 151, 25) for a in (-20, 0, 20) for b in (0, 22, 44) for e in (0, 25, 50) for p in (0, 25, 50, 75) for o in (-40, 0, 40)]
    best = (1e9, None)

    def shape(v):
        q = g.copy()
        q[19], q[16], q[17], q[18], q[20], q[21] = v
        return q
    for v in grid:
        j = judge(shape(v))
        if j[0] < best[0]:
            best = (j[0], v, *j[1:])
    for step in (10, 5, 2.5) if oppose else ():              # then finer, one bend at a time
        for _ in range(3):
            for i in range(6):
                for x in (-step, step):
                    v = list(best[1])
                    v[i] += x
                    if not (-6 <= v[0] <= 150 and -26 <= v[1] <= 40 and 0 <= v[2] <= 60 and 0 <= v[3] <= 70 and 0 <= v[4] <= 80 and abs(v[5]) <= 50):
                        continue
                    j = judge(shape(v))
                    if j[0] < best[0]:
                        best = (j[0], tuple(v), *j[1:])
    best = (best[0], shape(best[1]), *best[2:])
    gap["thumb"] = best[2:]
    return best[1], gap


# ---------------------------------------------------------------- what each hand does, clip by clip
UN = 0.5021                                                  # metres to one of the goblin's units
OPEN = G((4, 14, 12), (0, 2, 5, 9), 0.0, (-8, 2, 6), 0)
SPREAD = G((-8, 5, 6), (0, 1, 2, 3), -0.35, (-12, -2, 4), -6)
FLAT = G((0, 6, 6), (0, 0, 1, 2), 0.15, (-6, 2, 6), 0)
EASE = G((16, 26, 16), (0, 5, 10, 15), 0.45, (4, 12, 14), 12)
CURL = G((26, 38, 24), (0, 4, 8, 12), 0.55, (8, 16, 18), 18)
FIST = G((72, 86, 50), (0, 0, 1, 2), 0.95, (20, 32, 40), 44)
ROPE = G((56, 66, 36), (0, 2, 3, 5), 0.85, (12, 24, 30), 40)
SACK = G((64, 74, 40), (0, 1, 3, 5), 0.7, (12, 26, 30), 38)
PEG = G((44, 56, 34), (0, 0, 2, 4), 0.7, (8, 20, 24), 32)
PINCH = G((46, 46, 24), (0, 8, 18, 26), 0.6, (6, 20, 18), 32)
CUP = G((22, 26, 18), (0, 2, 4, 6), 0.6, (0, 10, 12), 26)
KNEE = G((20, 34, 22), (0, 2, 4, 6), 0.2, (0, 8, 10), 6)
PALM = G((6, 12, 10), (0, 2, 5, 9), 0.05, (-10, 0, 6), 4)
POINT = G((62, 76, 44), (0, 2, 4, 6), 0.8, (14, 26, 30), 34, each={0: (2, 8, 6)})
HIP = G((30, 24, 14), (0, 2, 5, 8), 0.4, (-6, 6, 8), -4)
PUSH = G((-14, 8, 8), (0, 0, 1, 2), -0.10, (-10, 0, 4), -4)


def haul(first, period, hold, n, shape):
    """Hand over hand: closed for its pull, loose as it goes out for the next."""
    ks = []
    for k in range(-1, int(n / period) + 1):
        a = first + k * period
        ks += [(a, shape), (a + hold, shape), (a + hold + 0.13 * period, OPEN), (a + 0.86 * period, OPEN)]
    return [k for k in ks if 0 <= k[0] < n]


def bands(first, period, hold, n):
    out = []
    for k in range(-1, int(n / period) + 1):
        a, b = first + k * period, first + k * period + hold
        if b > 0 and a < n:
            out.append([max(0, round(a)), min(n, round(b))])
    return out


def goblin_hands(stick, cord, rope=ROPE, coil=FIST, line=None):
    """{clip: (right keys, left keys, [(side, closed from, to, what)])}; a clip that loops is marked in LOOPS."""
    E, C, O = EASE, CURL, OPEN
    line = cord if line is None else line
    t = {
        "take_rope": ([(0, E), (8, O), (12, O), (16, rope), (30, rope)], [(0, E), (7, O), (10.5, O), (14.5, rope), (30, rope)], [("l", 14, 30, "rope"), ("r", 16, 30, "rope")]),
        "haul_rope": (haul(12, 24, 14.4, 48, rope), haul(0, 24, 14.4, 48, rope), [("l", a, b, "rope") for a, b in bands(0, 24, 14.4, 48)] + [("r", a, b, "rope") for a, b in bands(12, 24, 14.4, 48)]),
        "tie_off": ([(0, C), (3, O), (5, O), (8, rope), (40, rope), (43, O), (48, E)], [(0, C), (4, O), (6, O), (9.5, rope), (41, rope), (44.5, O), (48, E)], [("r", 8, 40, "rope"), ("l", 9, 41, "rope")]),
        "throw_rope": ([(0, E), (3, O), (5, O), (8, coil), (22.5, coil), (25, SPREAD), (31, O), (37, O), (40, line), (42, line)], [(0, E), (12, C), (22, C), (27, O), (35, O), (38.5, line), (42, line)],
                       [("r", 8, 23, "coil"), ("l", 38, 42, "line"), ("r", 40, 42, "line")]),
        "draw_taper": ([(0, E), (3, O), (5, O), (7.5, stick), (24, stick)], [(0, E), (8, C), (18, E)], [("r", 7, 24, "taper")]),
        "dip_taper": ([(0, stick), (30, stick)], [(0, E), (5, O), (9, KNEE), (17, KNEE), (22, O), (27, CUP), (30, CUP)], [("r", 0, 30, "taper")]),
        "walk_shield": ([(0, stick)], [(0, CUP)], [("r", 0, 18, "taper")]),
        "light_lantern": ([(0, PEG), (2, PEG), (5, O), (10, O), (14, stick), (43, stick), (45, stick), (54, stick), (57, O), (62, PALM), (66, PALM)],
                          [(0, PEG), (3, PEG), (6, O), (11, C), (32, C), (36, E), (40, O), (44.5, PINCH), (48, PINCH), (52, O), (60, PALM), (66, PALM)],
                          [("r", 0, 2, "peg"), ("l", 0, 3, "peg"), ("r", 14, 54, "taper"), ("l", 45, 48, "wick")]),
        "drag_sack": ([(0, SACK)], [(0, SACK)], [("r", 0, 18, "sack"), ("l", 0, 18, "sack")]),
        "tip_sack": ([(0, SACK), (2, SACK), (4.5, O), (7.5, SACK), (45, SACK), (48.5, SPREAD), (56, SPREAD), (64, E)], [(0, SACK), (4, SACK), (6, O), (9, SACK), (46, SACK), (49, SPREAD), (57, SPREAD), (64, C)],
                     [("r", 0, 45, "sack"), ("l", 0, 46, "sack")]),
        "pick_up": ([(0, E), (10, E), (15, O), (20, O), (23, SACK), (54, SACK)], [(0, E), (12, O), (17, KNEE), (25, KNEE), (31, O), (37, CUP), (54, CUP)], [("r", 23, 54, "sack"), ("l", 37, 54, "sack")]),
        "shove": ([(0, E), (3, PUSH), (17, PUSH), (24, E)], [(0, E), (4, PUSH), (18, PUSH), (24, C)], [("r", 6, 17, "die, flat palm"), ("l", 7, 18, "die, flat palm")]),
        "haul_cloud": (haul(6, 12, 7.2, 48, line), haul(0, 12, 7.2, 48, line), [("l", a, b, "line") for a, b in bands(0, 12, 7.2, 48)] + [("r", a, b, "line") for a, b in bands(6, 12, 7.2, 48)]),
        "shake_cloud": ([(0, E), (4, O), (7, O), (10.5, line), (60, line)], [(0, E), (5, O), (8.5, O), (12, line), (60, line)], [("r", 10, 60, "cord"), ("l", 12, 60, "cord")]),
        # his other clips: hands that would otherwise lie flat open
        "mount": ([(0, stick), (8, stick), (10, O), (13, O), (15.5, PEG), (24, PEG)], [(0, CUP), (5, O), (9, O), (12, PEG), (24, PEG)], [("r", 0, 8, "taper"), ("l", 12, 24, "peg"), ("r", 15, 24, "peg")]),
        "climb": (None, None, []),
        "slide_down": ([(0, PALM), (12, PALM)], [(0, PALM), (12, PALM)], []),
        "land": ([(0, PALM), (4, SPREAD), (9, SPREAD), (15, O), (24, E)], [(0, PALM), (3, SPREAD), (10, SPREAD), (17, O), (24, C)], []),
        "fix_hood": ([(0, E), (5, O), (12, PALM), (17, HIP), (34, HIP), (42, E)], [(0, C), (12, O), (20, HIP), (35, HIP), (42, E)], []),
        "blow_out": ([(0, E), (10, C), (20, C), (30, E), (44, C), (50, FIST), (60, C), (72, E)], [(0, E), (12, C), (21, C), (31, E), (45, C), (52, FIST), (62, C), (72, E)], []),
        "rain_start": ([(0, E), (7, O), (11, PALM), (20, PALM), (23, O), (26, PINCH), (44, PINCH)], [(0, C), (22, E), (30, O), (36, SACK), (44, SACK)], [("r", 26, 44, "brim")]),
        "catch_flake": ([(0, cord), (4, O), (10, PALM), (25, PALM), (31, O), (37, SACK), (54, SACK)], [(0, cord), (5, O), (12, E), (29, O), (36, SACK), (54, SACK)], [("r", 0, 1, "cord"), ("l", 0, 2, "cord")]),
        "shoo": ([(0, SACK), (3, O), (5, cord), (8, cord), (14, cord), (17, O), (22, PALM), (26, FLAT), (46, FLAT), (54, O), (60, E)], [(0, SACK), (4, O), (12, E), (21, PALM), (27, FLAT), (47, FLAT), (55, O), (60, C)], [("r", 5, 14, "cord")]),
        "idle_alive": ([(0, E), (28, C), (50, E), (74, G((10, 20, 12), (0, 5, 9, 13), 0.35, (2, 9, 12), 8))], [(0, C), (20, E), (44, C), (66, E), (84, C)], []),
        "greet": ([(0, E), (18, C), (40, E), (48, E)], [(0, E), (7, O), (11, SPREAD), (34, SPREAD), (40, O), (48, E)], []),
        "walk": ([(0, C), (12, E)], [(0, E), (12, C)], []),
        "scurry": ([(0, CURL), (6, EASE)], [(0, EASE), (6, CURL)], []),
        "leap": ([(0, E), (5, FIST), (10, SPREAD), (15, SPREAD), (20, C), (28, E)], [(0, E), (6, FIST), (11, SPREAD), (16, SPREAD), (21, C), (28, E)], []),
        "cheer": ([(0, E), (6, FIST), (24, FIST), (38, C), (48, E)], [(0, C), (7, FIST), (25, FIST), (36, FIST), (44, C), (48, E)], []),
        "dust_hands": ([(0, E), (4, FLAT), (24, FLAT), (30, E)], [(0, E), (4, FLAT), (24, FLAT), (30, E)], []),
        "clap": ([(0, E), (6, FLAT), (26, FLAT), (36, E)], [(0, E), (5, FLAT), (27, FLAT), (36, C)], []),
        "line_up": ([(0, E), (5, FLAT), (31, FLAT), (36, O), (40, E)], [(0, E), (6, HIP), (33, HIP), (40, E)], []),
        "nudge": ([(0, E), (12, C), (16, C), (21, SPREAD), (40, SPREAD), (48, E)], [(0, E), (13, C), (17, C), (22, SPREAD), (41, SPREAD), (48, C)], []),
        "startle": ([(0, E), (4, SPREAD), (12, SPREAD), (17, C), (20, C)], [(0, E), (5, SPREAD), (11, SPREAD), (18, C), (20, C)], []),
        "dive_in": ([(0, E), (5, FIST), (9, FLAT), (16, FLAT), (22, C), (54, C)], [(0, E), (5, FIST), (9, FLAT), (16, FLAT), (22, C), (54, C)], []),
        "climb_out": ([(0, C), (22, C), (27, O), (36, E)], [(0, C), (23, C), (28, O), (36, E)], []),
        "look_die": ([(0, E), (6, HIP), (18, HIP)], [(0, E), (7, HIP), (18, HIP)], []),
        "look_us": ([(0, HIP), (24, HIP)], [(0, HIP), (24, HIP)], []),
        "shrug": ([(0, E), (6, PALM), (16, PALM)], [(0, E), (7, PALM), (16, PALM)], []),
        "tip": ([(0, E), (3, O), (5.5, KNEE), (10, KNEE), (13, SPREAD), (20, C)], [(0, E), (3.5, O), (6, KNEE), (11, KNEE), (14, SPREAD), (20, C)], [("r", 5, 10, "die's edge"), ("l", 6, 11, "die's edge")]),
    }
    return t


LOOPS = {"idle_alive", "walk", "haul_rope", "walk_shield", "climb", "haul_cloud", "scurry", "drag_sack", "idle", "run"}
ASKED = ("take_rope", "haul_rope", "tie_off", "throw_rope", "draw_taper", "dip_taper", "light_lantern", "drag_sack", "tip_sack", "pick_up", "shove", "haul_cloud", "shake_cloud")


def climbing(HANDS, n=24):
    """climb's hands: on a peg from HANDS[0] to HANDS[1] of its side's loop, the right half a loop behind."""
    out = []
    for lead in (0.5, 0.0):
        on, off = ((HANDS[0] - lead) % 1.0) * n, ((HANDS[1] - lead) % 1.0) * n
        ks = [(on % n, PEG), (off % n, PEG), ((off + 0.10 * n) % n, OPEN), ((on - 0.10 * n) % n, OPEN)]
        out.append(sorted(ks, key=lambda k: k[0]))
    return out


def add_fingers(who, clip, right, left, lag=1.0):
    """Today's clip copied with every key it has, and the finger bones keyed on it."""
    C = Clip(who, clip)
    name = f"v4_{who}__{clip}"
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = C.act.copy()
    act.name = name
    for k in list(act.keys()):
        del act[k]
    act.use_fake_user = True
    loop, was = clip in LOOPS, len(bag_of(act).fcurves)
    shapes = key_fingers(act, C, loop, right, left, lag)
    c4.finish(act, C.n, loop)
    return C, act, shapes, was


def key_fingers(act, C, loop, right, left, lag=1.0):
    bag, shapes = bag_of(act), {}
    for s, ks in (("r", right), ("l", left)):
        tr = c4.finger_track(ks, C.n, loop, lag) if len(ks) > 1 else np.repeat(np.asarray(ks[0][1])[None], C.n + 1, 0)
        shapes[s] = tr
        seq = [fingers(C.R.m, s, g) for g in tr]
        for b in seq[0]:
            q = np.array([x[b] for x in seq])
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0:
                    q[i] *= -1
            path = f'pose.bones["{b}"].rotation_quaternion'
            for f in [f for f in bag.fcurves if f.data_path == path]:
                bag.fcurves.remove(f)
            c4.put(bag, path, q, b)
    return shapes


def same_as_today(who, clip):
    """The most any key of today's clip differs in the copy (it must be nought), and how many curves were compared."""
    a, b = bag_of(today(who, clip)), bag_of(bpy.data.actions[f"v4_{who}__{clip}"])
    mine = {(f.data_path, f.array_index): f for f in b.fcurves}
    worst = 0.0
    for f in a.fcurves:
        g = mine.get((f.data_path, f.array_index))
        if g is None or len(g.keyframe_points) != len(f.keyframe_points):
            return 9.0, len(a.fcurves)
        worst = max([worst] + [max(abs(p.co.x - q.co.x), abs(p.co.y - q.co.y)) for p, q in zip(f.keyframe_points, g.keyframe_points)])
    return worst, len(a.fcurves)


# ---------------------------------------------------------------- the rope clips held properly: offered beside the plain copies, never in place of them
def regrip(who, clip, held, r, lines, bands_, sides="lr", at=None, span=None):
    """A second copy of a rope clip in which the arms are solved again so that the rope lies across the palms.
    lines(f, side): where the rope runs at a frame (a point and its way toward the far end); bands_: the closed frames.
    Everything but the arms keeps today's keys. Between the bands the hands are where today's clip has them."""
    import goblin_anim as ga
    C = Clip(who, clip)
    body = ga.Body(bpy.data.objects[f"v3_{who}_rig"])
    R, loop = C.R, clip in LOOPS
    n, out, miss = C.n, {}, 0.0
    frames = {b: [None] * (n + 1) for s in sides for b in (f"upperarm.{s}", f"lowerarm.{s}", f"wrist.{s}")}
    for s in sides:
        c, F, T, U = frame_of(R, s)
        w0 = R.m[f"wrist.{s}"].translation
        a_ = at or (0.045, 0, -r - 0.030)
        off = c + F * a_[0] + T * a_[1] + U * a_[2] - w0
        side = 1 if s == "l" else -1
        # `thumb`: at rest the thumb's side; the rope's far end is on that side of a hand that hauls
        body.grip[s] = (off, T.copy(), (R.m[f"wrist.{s}"].to_3x3() @ V((0, 1, 0))).normalized(), R.m[f"lowerarm.{s}"].to_3x3().inverted() @ T)
        on = np.zeros(n + 1)
        for k, a, b, _ in bands_:
            if k == s:
                f = np.arange(n + 1)
                ends = (a > 0, b < n)
                w = np.ones(n + 1)
                lead = 3 if clip == "haul_cloud" else 5 if clip == "haul_rope" else 10
                w = np.minimum(smooth((f - a + lead) / lead) if ends[0] else 1.0, smooth((b + lead - f) / lead) if ends[1] else 1.0)
                on = np.maximum(on, w * np.ones(n + 1))
        body.near, held_pose = {}, {}
        for go in range(2 if loop else 1):
            for f in (range(n + 1) if loop else range(n, -1, -1)):         # a one-shot ends on the rope: followed back from there
                P = C.pose(f)
                now = C.moved(f, f"hand.{s}") @ (w0 + off)
                p, d = lines(f, s) if who == "goblin" else lines(C, f)
                d = d.normalized()
                goal = p + d * (now - p).dot(d)
                goal = now.lerp(goal, on[f])
                pose = {b: P[b] for b in ("root", "hips", "spine", "chest", "head")}
                kept = dict(body.near)
                if span and on[f] > 0:                       # a haft: the place on it his arm reaches best, near the last one
                    def put_at(x):
                        arm = {"grip": p + d * x, "stick": d, "pole": V((side * 0.75, 0.25, -0.75))}
                        body.near = dict(kept)
                        body.hold(pose, s, arm, R.inherit(pose, f"upperarm.{s}"))
                        if s in kept:                        # the hand does not swap over on the haft: it turns a little at a time
                            go_ = (body.near[s] - kept[s] + math.pi) % math.tau - math.pi
                            if abs(go_) > 0.35:
                                body.hold(pose, s, dict(arm, turn=kept[s] + math.copysign(0.35, go_)), R.inherit(pose, f"upperarm.{s}"))
                        return (pose[f"wrist.{s}"] @ R.m[f"wrist.{s}"].inverted() @ (w0 + off) - (p + d * x)).length
                    x0 = held_pose.get("x", (now - p).dot(d))
                    tries = np.arange(span[0], span[1], 0.03) if "x" not in held_pose else x0 + np.arange(-0.06, 0.061, 0.02)
                    x = min((min(max(float(t), span[0]), span[1]) for t in tries), key=lambda t: put_at(t) * 6 + abs(t - x0) * 0.4)
                    held_pose["x"], goal = x, p + d * x
                    put_at(x)
                for _ in range(0 if span and on[f] > 0 else 14):                          # nearer in along the rope until his arm reaches it
                    body.near = dict(kept)
                    body.hold(pose, s, {"grip": goal, "stick": d, "pole": V((side * 0.75, 0.25, -0.75))}, R.inherit(pose, f"upperarm.{s}"))
                    short = (pose[f"wrist.{s}"] @ R.m[f"wrist.{s}"].inverted() @ (w0 + off) - goal).length
                    if short < 0.004 or on[f] < 0.05:
                        break
                    goal = goal - d * short * 0.9 * on[f]
                if go == (1 if loop else 0):
                    for b in (f"upperarm.{s}", f"lowerarm.{s}", f"wrist.{s}"):
                        was, new = R.basis(P, b).to_quaternion(), (R.inherit(pose, b).inverted() @ pose[b]).to_quaternion()
                        if new.dot(was) < 0:
                            new = -new
                        if not loop and on[f] < 0.999:       # on his way to the rope: toward the pose he takes it in
                            new = held_pose.get(b, new)
                            new = new if new.dot(was) >= 0 else -new
                        else:
                            held_pose[b] = new
                        frames[b][f] = was.slerp(new, 1.0 if loop else on[f])
                    if on[f] > 0.99:
                        miss = max(miss, (pose[f"wrist.{s}"] @ R.m[f"wrist.{s}"].inverted() @ (w0 + off) - goal).length)
    src = bpy.data.actions[f"v4_{who}__{clip}"]
    name = f"v4_{who}__{clip}__regrip"
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = src.copy()
    act.name, act.use_fake_user = name, True
    bag, turn = bag_of(act), (0.0,)
    for b, qs in frames.items():
        q = np.array([tuple(x) for x in qs])
        for i in range(1, n + 1):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        t = 2 * np.degrees(np.arccos(np.minimum(1.0, np.abs((q[1:] * q[:-1]).sum(1)))))
        o = np.array([tuple(R.basis(C.pose(f), b).to_quaternion()) for f in range(n + 1)])
        o = 2 * np.degrees(np.arccos(np.minimum(1.0, np.abs((o[1:] * o[:-1]).sum(1)))))
        turn = max(turn, (round(float(t.max()), 1), b, int(t.argmax()) + 1, "today", round(float(o.max()), 1)))
        path = f'pose.bones["{b}"].rotation_quaternion'
        for f in [f for f in bag.fcurves if f.data_path == path]:
            bag.fcurves.remove(f)
        c4.put(bag, path, q, b)
    if held is not None:                                     # fingers that fit this rope where the plain copy has a plain fist
        swap = lambda ks: [(f, held if g is ROPE else g) for f, g in ks]                       # noqa: E731
        right, left, _ = goblin_hands(held, held)[clip]
        key_fingers(act, C, loop, swap(right), swap(left))
    c4.finish(act, n, loop)
    return act, round(miss, 3), turn


def turn_wrists(clip, ways, spread=0.0):
    """A second copy of a clip in which the hands are turned to face what they hold, the arms left where they are.
    ways: {side: [(frame, weight, fingers' way, back's way)]}, in the figure's own axes; spread: units each wrist is
    moved out from the middle at full weight (the elbow gives)."""
    C = Clip("goblin", clip)
    R, n, loop = C.R, C.n, clip in LOOPS
    name = f"v4_goblin__{clip}__regrip"
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions[f"v4_goblin__{clip}"].copy()
    act.name, act.use_fake_user = name, True
    bag, bend, step = bag_of(act), 0.0, 0.0
    for s, ks in ways.items():
        w = c4.track([(f, k) for f, k, _, _ in ks], n, loop)[:, 0]
        F = c4.track([(f, d) for f, _, d, _ in ks], n, loop)
        U = c4.track([(f, u) for f, _, _, u in ks], n, loop)
        side, out, tw0 = 1 if s == "l" else -1, {b: [] for b in ("upperarm", "lowerarm", "wrist")}, None
        for f in range(n + 1):
            P = C.pose(f)
            up, lo, wr = (P[f"{b}.{s}"].copy() for b in out)
            if spread and w[f] > 0:
                a, b = R.arm[s]
                at = wr.translation + V((side * spread * w[f], 0, 0))
                e, h = c4.elbow_at(up.translation, at, a, b, lo.translation - up.translation)
                up1 = c4.aimed(up, e - up.translation)
                lo1 = up1 @ up.inverted() @ lo
                lo1 = c4.aimed(lo1, h - lo1.translation)
                wr = lo1 @ lo.inverted() @ wr
                up, lo = up1, lo1
            want = (c4.axes(F[f], U[f]) @ R.hand[s].inverted() @ R.m[f"wrist.{s}"].to_3x3()).to_quaternion()
            now = wr.to_quaternion()
            want = want if want.dot(now) >= 0 else -want
            q = now.slerp(want, float(w[f])).to_matrix()
            tw = c4.twist_of(((wr.to_3x3().normalized()).inverted() @ q).to_quaternion())
            if tw0 is not None:
                tw += math.tau * round((tw0 - tw) / math.tau)
            tw0 = tw
            lo = lo @ Matrix.Rotation(0.6 * tw, 4, "Y")
            m = q.to_4x4()
            m.translation = wr.translation
            bend = max(bend, w[f] * math.degrees((lo.to_3x3() @ V((0, 1, 0))).angle(q @ V((0, 1, 0)))))
            up0 = R.inherit(P, f"upperarm.{s}")
            out["upperarm"].append((up0.inverted() @ up).to_quaternion())
            out["lowerarm"].append(((up @ R.rel[f"lowerarm.{s}"]).inverted() @ lo).to_quaternion())
            out["wrist"].append(((lo @ R.rel[f"wrist.{s}"]).inverted() @ m).to_quaternion())
        for b, qs in out.items():
            q = np.array([tuple(x) for x in qs])
            for i in range(1, n + 1):
                if q[i] @ q[i - 1] < 0:
                    q[i] *= -1
            d = 2 * np.degrees(np.arccos(np.minimum(1.0, (q[1:] * q[:-1]).sum(1))))
            o = np.array([tuple(R.basis(C.pose(f), f"{b}.{s}").to_quaternion()) for f in range(n + 1)])
            o = 2 * np.degrees(np.arccos(np.minimum(1.0, np.abs((o[1:] * o[:-1]).sum(1)))))
            step = max(step or (0,), (round(float(d.max()), 1), f"{b}.{s}", int(d.argmax()) + 1, "today", round(float(o.max()), 1)))
            path = f'pose.bones["{b}.{s}"].rotation_quaternion'
            for f in [f for f in bag.fcurves if f.data_path == path]:
                bag.fcurves.remove(f)
            c4.put(bag, path, q, f"{b}.{s}")
    c4.finish(act, n, loop)
    return act, round(float(bend), 1), step


def turned_wrists():
    """The clips whose hands face away from what they hold: {clip: (ways, spread)}."""
    both = lambda f: {s: f(1 if s == "l" else -1) for s in "lr"}                               # noqa: E731
    return dict(
        shove=(both(lambda x: [(0, 0, (x * 0.15, -0.25, 1), (0, 1, 0.3)), (7, 1, (x * 0.15, -0.25, 1), (0, 1, 0.25)), (17, 1, (x * 0.15, -0.25, 1), (0, 1, 0.25)), (24, 1, (x * 0.1, -0.85, -0.35), (x * 0.25, -0.3, 0.9))]), 0.03),
        drag_sack=(both(lambda x: [(0, 1, (x * 0.05, -1, -0.12), (x, 0, 0.15))]), 0.06),
        tip_sack=(both(lambda x: [(0, 1, (x * 0.05, -1, -0.12), (x, 0, 0.15)), (8, 1, (x * 0.05, -0.8, -0.5), (x, 0, 0.1)), (22, 1, (x * 0.05, -0.55, 0.8), (x * 0.9, 0.35, 0.25)), (44, 1, (x * 0.05, -0.55, 0.8), (x * 0.9, 0.35, 0.25)),
                                  (57, 0, (x * 0.1, -0.4, 0.9), (x * 0.5, 0.8, 0.3)), (64, 0, (x * 0.1, -0.4, 0.9), (x * 0.5, 0.8, 0.3))]), 0.06),
        pick_up=(both(lambda x: [(0, 0, (0, -1, -0.12), (x, 0, 0.15)), (23, 0, (0, -1, -0.12), (x, 0, 0.15)), (40, 1, (x * 0.05, -1, -0.12), (x, 0, 0.15)), (54, 1, (x * 0.05, -1, -0.12), (x, 0, 0.15))]), 0.06),
    )


# ---------------------------------------------------------------- the party and their own gear
NECK = G((46, 58, 36), (0, 3, 4, 2), 0.55, (6, 14, 20), 34)
STRUM = G((26, 40, 26), (0, 3, 6, 9), 0.55, (-8, 6, 8), 6)
HILT = G((52, 62, 40), (0, 1, 2, 4), 0.8, (10, 24, 28), 40)


def plucks(n, every, seed, STRUM=STRUM):
    """A strumming hand: thumb, then two fingers, never quite the same twice."""
    r = np.random.default_rng(seed)
    out, f = [(0, STRUM)], every * 0.5
    while f < n - every * 0.6:
        g = STRUM.copy()
        k = int(r.integers(0, 3))
        g[k * 3] -= 16
        g[k * 3 + 1] += 18
        if r.random() < 0.6:
            g[16:19] += (-6, 10, 8)
        out += [(f - 2.5, STRUM), (f, g), (f + 2.5, STRUM)]
        f += every * r.uniform(0.8, 1.25)
    return out


def frets(n, seed):
    """The other hand on the neck: a finger lifts and comes down on another place, slowly."""
    r = np.random.default_rng(seed)
    out, f = [(0, NECK)], 9.0
    while f < n - 9:
        g = NECK.copy()
        for k in r.choice(4, 2, replace=False):
            g[k * 3] -= r.uniform(12, 22)
            g[k * 3 + 1] += r.uniform(-14, 8)
        out += [(f, g), (f + 5, g)]
        f += r.uniform(11, 15)
    return out


def party_hands(who, grip, strum_=STRUM):
    """{clip: (right keys, left keys, holds)} for one of the party. grip: the shape that fits what they carry."""
    E, C, O = EASE, CURL, OPEN
    free = dict(idle=[(0, E), (24, C)], run=[(0, FIST)], pull_up=[(0, FIST), (8, O), (16, C), (22, E)], ready=[(0, E), (6, O), (12, C), (20, C)], look_up=[(0, E), (6, O), (12, O)],
                dismay=[(0, E), (4, O), (8, SPREAD), (14, O)], cheer=[(0, E), (5, C), (9, FIST), (22, FIST), (30, E)], step=[(0, C), (20, E), (40, C)], strike=[(0, C), (24, C)])
    last = dict(idle=48, run=14, pull_up=22, ready=20, look_up=12, dismay=14, cheer=30, step=40, strike=24)
    out = {}
    for clip in clips_of(who):
        n = last[clip]
        if who == "bard":
            strum = plucks(n, 9, 4, strum_) if clip == "idle" else [(0, strum_), (n * 0.35, C), (n * 0.7, strum_)] if clip in ("cheer", "dismay", "ready") else [(0, strum_)]
            out[clip] = (strum, frets(n, 5) if clip == "idle" else [(0, NECK)], [("l", 0, n, "lute's neck")])
        elif who == "monk":
            out[clip] = (free[clip], [(0, grip)], [("l", 0, n, "sword's hilt")])
        else:
            left = free[clip]
            if who == "fighter" and clip in ("ready", "run", "pull_up", "strike"):
                left = dict(ready=[(0, E), (2, O), (4, O), (7, grip), (20, grip)], run=[(0, grip)], pull_up=[(0, grip), (13, grip), (16, O), (22, E)], strike=[(0, grip), (24, grip)])[clip]
            out[clip] = ([(0, grip)], left, [("r", 0, n, "axe" if who == "fighter" else "staff")] + ([("l", dict(ready=7).get(clip, 0), dict(pull_up=13).get(clip, n), "axe")] if left[-1][1] is grip or (who == "fighter" and clip == "pull_up") else []))
    return out


def rekey(act, b, qs):
    """The turns of one bone keyed afresh, a key a frame."""
    bag = bag_of(act)
    path = f'pose.bones["{b}"].rotation_quaternion'
    for f in [f for f in bag.fcurves if f.data_path == path]:
        bag.fcurves.remove(f)
    q = np.array([tuple(x) for x in qs])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] *= -1
    c4.put(bag, path, q, b)


def unwind(who, act, holds=(), mine=()):
    """Eases the rolls of the limbs of one of our actions, where that takes a real jump out. holds: the hands that hold
    something, whose turn must stay; mine: bones solved in this pass, which may be eased outright. Returns {limb: (before, after)}."""
    import clip_rolls_v4 as cr
    clip = act.name.split("__")[1]
    C, loop = Clip(who, clip, act), clip in LOOPS
    poses, out = [C.pose(f) for f in range(C.n + 1)], {}
    for chain in cr.CHAINS:
        got = [cr.ease_chain(C.R, poses, chain, loop)]
        if chain[0].startswith("upperarm") and chain[0][-1] not in holds:
            got.append(cr.ease_chain(C.R, poses, chain, loop, free=True))
        got = min([g for g in got if g], key=lambda g: g[1], default=None)
        if got and (got[1] <= 30 or got[0] - got[1] > 20):
            for b, qs in got[2].items():
                rekey(act, b, qs)
            out[chain[0]] = (round(float(got[0]), 1), round(float(got[1]), 1))
    pops = [b for limb, v in out.items() if v[0] > 100 and v[1] > 30 and limb[-1] not in holds for b in (limb, limb.replace("upper", "lower"))]
    mine = tuple(mine) + tuple(b for b in pops if b not in mine)    # half a turn in one frame is no move of anybody's
    if mine:
        C = Clip(who, clip, act)
        for b in mine:
            qs = [C.R.basis(C.pose(f), b).to_quaternion() for f in range(C.n + 1)]
            was = cr.step(qs).max()
            if was > 30:
                qs = cr.ease_quats(qs, 29.0, loop)
                rekey(act, b, qs)
                out[b] = (round(float(was), 1), round(float(cr.step(qs).max()), 1))
    return out


def clear_of(R, s, g, hand, tree, thick, room=0.004, floor=0.0):
    """A shape opened, finger by finger and the thumb last, until nothing of it touches a surface: hand carries the hand's
    rest to where it is, tree is the surface there. Returns the shape and the least room each finger is left with."""
    w0, turn = hand @ R.m[f"wrist.{s}"].translation, hand.to_3x3()

    def least(q, n):
        sp, out = R.spots(s, q), 9.0
        pts = [sp[f"{n}.1"], sp[f"{n}.2"], sp[f"{n}.3"], sp[n]]
        for k in range(1, 3) if n == "thumb" else range(3):
            for i in range(5):
                p = w0 + turn @ pts[k].lerp(pts[k + 1], i / 4)
                at, nor, _, d = tree.find_nearest(p)
                out = min(out, (d if (p - at).dot(nor) >= 0 else -d) - thick[n, k + 1, s] * 0.92)
        return out
    g, room_left = g.copy(), {}
    for i, n in enumerate(FINGERS):
        base = g[i * 3:i * 3 + 3].copy()
        for a in np.arange(0, 46, 2):
            g[i * 3:i * 3 + 3] = base + np.array((-a, 0.25 * a, 0.1 * a))
            if least(g, n) >= room:
                break
        room_left[n] = round(least(g, n), 3)
    base = g[16:20].copy()
    for a in np.arange(0, 41, 4):
        g[16:20] = base + np.array((-0.6 * a, 0, 0, -a))
        if least(g, "thumb") >= room:
            break
    room_left["thumb"] = round(least(g, "thumb"), 3)
    return g, room_left


def even_out(who, act, bone, end, only, floor=22.0):
    """The time of an action's first `end` frames shared out so that a bone which has far to go gets more of it: every pose
    on the way is the one it was, and the first and the last of them stay on their frames."""
    C = Clip(who, act.name.split("__")[1], act)
    q = [C.moved(f, bone).to_quaternion() for f in range(end + 1)]
    v = [floor + math.degrees(2 * math.acos(min(1.0, abs(a.dot(b))))) for a, b in zip(q, q[1:])]
    T = np.concatenate([[0.0], np.cumsum(v)])
    at = np.interp(np.linspace(0, T[-1], end + 1), T, np.arange(end + 1))
    rows = {}
    for f in bag_of(act).fcurves:
        if f.data_path.split('"')[1] not in only:
            continue
        y = [f.evaluate(k) for k in range(end + 1)]
        rows.setdefault(f.data_path, {})[f.array_index] = (f, y)
    for path, cs in rows.items():
        Y = np.array([cs[i][1] for i in sorted(cs)])
        if path.endswith("quaternion"):
            for k in range(1, end + 1):
                if Y[:, k] @ Y[:, k - 1] < 0:
                    Y[:, k] *= -1
        N = np.stack([np.interp(at, np.arange(end + 1), y) for y in Y])
        if path.endswith("quaternion"):
            N /= np.linalg.norm(N, axis=0)
            N[:, end] *= np.sign(N[:, end] @ np.array([cs[i][1][end] for i in sorted(cs)]))
        for i, n_ in zip(sorted(cs), N):
            for kp in cs[i][0].keyframe_points:
                k = int(round(kp.co.x))
                if k <= end:
                    kp.co.y = n_[k]
            cs[i][0].update()
    return [round(float(x), 1) for x in at]


def bind(who, clip, s, line, span, at, give=0.10, soft=0.6, land=None, flip=False):
    """A regrip for a clip whose held thing swings fast: of all the places along it and all the turns round it a hand could
    have at every frame, the run that keeps the arm in reach and no bone turning fast. What reach is still missing the
    shoulder gives, up to `give` of the rig's units. Returns the action, what is still missed, and the most the shoulder gave."""
    import clip_rolls_v4 as cr
    import goblin_anim as ga
    name = f"v4_{who}__{clip}__regrip"
    if bpy.data.actions.get(name):
        bpy.data.actions.remove(bpy.data.actions[name])
    act = bpy.data.actions[f"v4_{who}__{clip}"].copy()
    act.name, act.use_fake_user = name, True
    o = "r" if s == "l" else "l"                              # the arm that swings the thing goes first, its fastest frames spread out
    if land:
        print("TIMES", even_out(who, act, f"hand.{o}", land, [f"{b}.{o}" for b in ("upperarm", "lowerarm", "wrist", "hand")]))
    print("SWING", mend(who, act, arms_only=True, far=0.10))
    C = Clip(who, clip, act)
    body, R, n = ga.Body(bpy.data.objects[f"v3_{who}_rig"]), C.R, C.n
    c, F, T, U = frame_of(R, s)
    w0, side = R.m[f"wrist.{s}"].translation, 1 if s == "l" else -1
    off = c + F * at[0] + T * at[1] + U * at[2] - w0
    body.grip[s] = (off, T.copy(), (R.m[f"wrist.{s}"].to_3x3() @ V((0, 1, 0))).normalized(), R.m[f"lowerarm.{s}"].to_3x3().inverted() @ T)
    bones = [f"{b}.{s}" for b in ("upperarm", "lowerarm", "wrist")]
    poles = [V((side * 0.75, 0.25, -0.75)), V((side * 0.95, -0.2, 0.1))]
    states = [(x, k * math.tau / 36, p) for x in np.linspace(*span, 7) for k in range(36) for p in poles]
    if flip:                                                 # the thumb to the other end of the thing
        T = -T
        body.grip[s] = (off, T.copy(), body.grip[s][2], R.m[f"lowerarm.{s}"].to_3x3().inverted() @ T)
    thumb = T.normalized()
    e0 = thumb.orthogonal().normalized()
    d0 = line(C, 0)[1].normalized()
    k0 = C.moved(0, f"hand.{o}").to_3x3().inverted() @ d0.orthogonal().normalized()

    def zero(f, d):                                          # turns round the thing are counted from a mark on the thing itself
        a, b = thumb.rotation_difference(d).to_matrix() @ e0, C.moved(f, f"hand.{o}").to_3x3() @ k0
        b = (b - d * b.dot(d)).normalized()
        return math.atan2(d.dot(a.cross(b)), a.dot(b))
    cost, turns, kept = [], [], []
    for f in range(n + 1):
        P = C.pose(f)
        p, d = line(C, f)
        d = d.normalized()
        mark = zero(f, d)
        cs, qs, ps = [], [], []
        for x, phi, pole in states:
            pose = {b: P[b] for b in ("root", "hips", "spine", "chest", "head")}
            goal = p + d * x
            body.hold(pose, s, {"grip": goal, "stick": d, "pole": pole, "turn": phi + mark}, R.inherit(pose, bones[0]))
            want = goal - (pose[bones[2]].to_3x3() @ R.m[bones[2]].to_3x3().inverted()) @ off
            miss = (pose[bones[2]].translation - want).length
            bent = math.degrees((pose[bones[1]].to_3x3() @ V((0, 1, 0))).angle(pose[bones[2]].to_3x3() @ V((0, 1, 0))))
            q3 = [(R.inherit(pose, b).inverted() @ pose[b]).to_quaternion() for b in bones]
            wound = abs(sum(cr.turn_of(q) for q in q3))       # shoulder, elbow and wrist together: more than this wrings the arm somewhere
            cs.append(900 * max(0.0, miss - 0.03) + 30 * miss + (max(0.0, bent - 45) / 18) ** 2 + (max(0.0, wound - 100) / 12) ** 2)
            qs.append([tuple(q) for q in q3])
            ps.append((pose, want))
        cost.append(np.array(cs))
        turns.append(np.array(qs))
        kept.append(ps)
    cost[0] += np.array([15 * (x - span[0]) for x, _, _ in states])          # he starts with his hands together, as `ready` leaves them
    best, back = cost[0], []
    for f in range(1, n + 1):
        a = 2 * np.degrees(np.arccos(np.clip(np.abs(np.einsum("ikq,jkq->ijk", turns[f - 1], turns[f])), 0, 1))).max(2)
        t = best[:, None] + (np.maximum(0, a - 20) / 6) ** 2 + 4.0 * np.maximum(0, a - 27) + 0.05 * a
        back.append(t.argmin(0))
        best = t.min(0) + cost[f]
    i = int(best.argmin())
    run = [i]
    for b in reversed(back):
        run.append(int(b[run[-1]]))
    run.reverse()
    # the run's steps made one flowing path: where along it, how far round it, and which way the elbow points
    ways = np.array([[states[i][0], states[i][1], *states[i][2]] for i in run])
    ways[:, 1] = np.unwrap(ways[:, 1])
    k = np.exp(-0.5 * (np.arange(-4, 5) / soft) ** 2)
    ways = np.stack([np.convolve(np.pad(ways[:, j], 4, mode="edge"), k / k.sum(), "valid") for j in range(5)], 1)
    for f, (x, phi, *pole) in enumerate(ways):
        P = C.pose(f)
        p, d = line(C, f)
        d = d.normalized()
        pose, goal = {b: P[b] for b in ("root", "hips", "spine", "chest", "head")}, p + d * x
        body.hold(pose, s, {"grip": goal, "stick": d, "pole": V(pole), "turn": phi + zero(f, d)}, R.inherit(pose, bones[0]))
        kept[f] = (pose, goal - (pose[bones[2]].to_3x3() @ R.m[bones[2]].to_3x3().inverted()) @ off)
    lent, missed, slid = 0.0, 0.0, []
    a, b_ = R.arm[s]
    for f, i in enumerate(run):
        pose, want = kept[f]
        up = R.inherit(pose, bones[0])
        S = up.translation.copy()
        gap = (want - S).length - (a + b_) * 0.985
        move = (want - S).normalized() * min(give, max(0.0, gap))
        lent = max(lent, move.length)
        slid.append(move)
        kept[f] = (pose, want, move)
    slid = np.array([tuple(m) for m in slid])                # the shoulder eases into it
    for _ in range(3):
        slid = np.maximum(np.abs(slid), np.abs(np.vstack([slid[:1], (slid[:-2] + slid[1:-1] * 2 + slid[2:]) / 4, slid[-1:]]))) * np.sign(slid + 1e-12)
    rows, places, last = {b: [] for b in bones}, [], None
    for f, i in enumerate(run):
        pose, want, _ = kept[f]
        pole = V(ways[f][2:])
        up = R.inherit(pose, bones[0])
        base = up.copy()
        up.translation += V(slid[f])
        S = up.translation.copy()
        elbow, wrist = ga.two_bone(S, want, a, b_, pole)
        A = ga.aimed(up, elbow - S)
        L = ga.aimed(A @ R.rel[bones[1]], wrist - elbow)
        W = pose[bones[2]].to_3x3()
        tw = c4.twist_of(((L.to_3x3() @ R.rel[bones[2]].to_3x3()).inverted() @ W).to_quaternion())
        tw += math.tau * round((last - tw) / math.tau) if last is not None else 0.0
        last = tw
        L = L @ Matrix.Rotation(0.6 * tw, 4, "Y")
        missed = max(missed, (wrist - want).length)
        m = base.inverted() @ A
        rows[bones[0]].append(m.to_quaternion())
        places.append(tuple(m.translation))
        rows[bones[1]].append((A @ R.rel[bones[1]]).inverted().to_quaternion() @ L.to_quaternion())
        rows[bones[2]].append((L @ R.rel[bones[2]]).inverted().to_quaternion() @ W.to_quaternion())
    import clip_rolls_v4 as cr
    # what is still too fast is spread out, and what the hand then misses by goes to the shoulder; but a shoulder out of its
    # place is worse than a fast arm: no more is spread than the shoulder can give
    solved, first = rows, list(places)
    for limit in (29.0, 33.0, 38.0, 44.0, 52.0, 62.0, 75.0, 90.0, 999.0):
        rows, moved = {b: cr.ease_quats(solved[b], limit) for b in bones}, list(first)
        for f in range(n + 1):
            pose = kept[f][0]
            p, d = line(C, f)
            base = R.inherit(pose, bones[0])
            base.translation = base @ V(first[f])
            A = base @ rows[bones[0]][f].to_matrix().to_4x4()
            L = A @ R.rel[bones[1]] @ rows[bones[1]][f].to_matrix().to_4x4()
            W = L @ R.rel[bones[2]] @ rows[bones[2]][f].to_matrix().to_4x4()
            d.normalize()
            v = p - W @ (R.m[bones[2]].inverted() @ (w0 + off))
            v -= d * v.dot(d)
            moved[f] = tuple(V(first[f]) + base.to_3x3().inverted() @ v)
        if max(V(x).length for x in moved) <= max(give, max(V(x).length for x in first) + 0.002):
            break
    places = moved
    for b in bones:
        rekey(act, b, rows[b])
    bag, path = bag_of(act), f'pose.bones["{bones[0]}"].location'
    for f in [f for f in bag.fcurves if f.data_path == path]:
        bag.fcurves.remove(f)
    c4.put(bag, path, places, bones[0])
    c4.finish(act, n, clip in LOOPS)
    print("SPEED", {b: [int(x) for x in cr.step(rows[b])] for b in bones}, "GIVE", [round(V(x).length, 3) for x in places])
    return act, round(missed, 3), round(lent, 3)


def off_line(who, act, s, line, at, frames):
    """How far the hollow of a hand is from the line it holds, over some frames of an action as it now is: (most, frame)."""
    C = Clip(who, act.name.split("__")[1], act)
    c, F, T, U = frame_of(C.R, s)
    q, worst = c + F * at[0] + T * at[1] + U * at[2], (0.0, 0)
    for f in range(int(frames[0]), int(frames[1]) + 1):
        p, d = line(C, f)
        v = C.moved(f, f"hand.{s}") @ q - p
        worst = max(worst, (round((v - d.normalized() * v.dot(d.normalized())).length, 3), f))
    return worst


def hold_on(who, act, s, line, at, frames, most=0.07, fade=4):
    """What easing an arm took its hand off the thing by, given back by the shoulder over the frames it holds. Returns the most."""
    C = Clip(who, act.name.split("__")[1], act)
    R, up = C.R, f"upperarm.{s}"
    c, F, T, U = frame_of(R, s)
    q, gone = c + F * at[0] + T * at[1] + U * at[2], []
    for f in range(C.n + 1):
        k = 1.0 - min(1.0, max(frames[0] - f, f - frames[1], 0) / fade)
        v = V()
        if k > 0:
            p, d = line(C, f)
            d = d.normalized()
            v = p - C.moved(f, f"hand.{s}") @ q
            v = (v - d * v.dot(d)) * k if v.length < 1.0 else V()
            v *= min(1.0, most / max(v.length, 1e-9))
        gone.append(v)
    if max(v.length for v in gone[int(frames[0]):int(frames[1]) + 1]) < 0.004:
        return 0.0
    places = []
    for f, v in enumerate(gone):
        P = C.pose(f)
        base = R.inherit(P, up)
        places.append(tuple(base.inverted() @ (P[up].translation + v)))
    bag, path = bag_of(act), f'pose.bones["{up}"].location'
    for fc in [x for x in bag.fcurves if x.data_path == path]:
        bag.fcurves.remove(fc)
    c4.put(bag, path, places, up)
    c4.finish(act, C.n, act.name.split("__")[1] in LOOPS)
    return round(max(v.length for v in gone), 3)


def soften(who, act, slow=8.0, near=6.0):
    """The bones that still turn too fast in a clip of today's, eased one by one: kept only where every pose the bone rests in
    (a frame it passes slower than `slow` degrees) is within `near` degrees of what it was."""
    import clip_rolls_v4 as cr
    clip = act.name.split("__")[1]
    C, loop, got, left = Clip(who, clip, act), clip in LOOPS, {}, {}
    for b in C.R.bones:
        if b.split(".")[0] not in ("ear", "brow", "jaw", "eye"):
            continue                                         # a limb is mend()'s, a blink is as fast as it is; anything else would move the hands or the head
        qs = [C.R.basis(C.pose(f), b).to_quaternion() for f in range(C.n + 1)]
        v = cr.step(qs)
        if v.max() <= 30:
            continue
        new = cr.ease_quats(qs, 29.0, loop)
        off = np.array([math.degrees(2 * math.acos(min(1.0, abs(a.dot(c))))) for a, c in zip(qs, new)])
        w = np.minimum(np.concatenate([v[:1], v]), np.concatenate([v, v[-1:]]))
        moved = off[w < slow].max(initial=0.0)
        if cr.step(new).max() > 30 or moved > near:
            left[b] = round(float(moved), 1)
            continue
        rekey(act, b, new)
        got[b] = (round(float(v.max())), round(float(moved), 1))
    return got, left


# ---------------------------------------------------------------- jumps mended at their cause
def ends_of(R, pose, chain):
    """The joints a limb has to bring where today's clip has them: the hand and what it grips, or the foot."""
    s, arm = chain[0][-1], chain[0].startswith("upperarm")
    return [b for b in ((f"hand.{s}", f"grip.{s}") if arm else (f"foot.{s}", f"toes.{s}")) if b in R.m]


def limb_with(R, pose, chain, qs, locs, f):
    """A pose with one limb's turns and shifts changed."""
    out = dict(pose)
    for b in chain:
        out[b] = R.inherit(out, b) @ Matrix.LocRotScale(locs[b][f], qs[b][f], R.basis(pose, b).to_scale())
    for b in ends_of(R, pose, chain):
        if b not in chain:
            out[b] = out[R.up[b]] @ (pose[R.up[b]].inverted() @ pose[b])
    return out


def shifts(R, P, chain, qs=None):
    """The limb's own shifts: as they are, or, for new turns, those that leave every joint of it where it was."""
    if qs is None:
        return {b: [R.basis(p, b).translation.copy() for p in P] for b in chain}
    out = {b: [] for b in chain}
    for f, p in enumerate(P):
        now = dict(p)
        for b in chain:
            up = R.inherit(now, b)
            v = up.inverted() @ p[b].translation
            now[b] = up @ Matrix.LocRotScale(v, qs[b][f], R.basis(p, b).to_scale())
            out[b].append(v)
    return out


def mend(who, act, free=(), arms_only=False, far=0.015, bands=None):
    """Every limb of one of our clips that jumps or is wrung, solved again on the joints it has. Accepted only where the elbow
    or knee keeps in its limits, no hand or foot is moved by more than `far` metres, and it is better than it was; else the
    limb stays as it is. free: the hands that hold nothing: such a hand may turn over with its forearm. bands: for arms of our own, [(side, from, to)] where
    a hand must keep its place; outside them it may be moved by `far`.
    Returns {limb: (what was done, fastest before and after, the elbow's rolls)}."""
    import clip_check_v4 as cc
    import clip_rolls_v4 as cr
    clip = act.name.split("__")[1]
    C, T, loop, done = Clip(who, clip, act), Clip(who, clip), clip in LOOPS, {}
    R, scale = C.R, bpy.data.objects[f"v3_{who}_rig"].matrix_world.to_scale().x
    P = [C.pose(f) for f in range(C.n + 1)]
    for chain in cr.CHAINS:
        s, arm = chain[0][-1], chain[0].startswith("upperarm")
        if arms_only and not arm:
            continue
        old = {b: [R.basis(p, b).to_quaternion() for p in P] for b in chain}
        fast, t0 = max(float(cr.step(q).max()) for q in old.values()), cr.rolls_of(old[chain[1]])
        lo, hi = cc.kept_range(cr.rolls_of([R.basis(T.pose(f), chain[1]).to_quaternion() for f in range(C.n + 1)]))
        limit = cc.FORE if arm else cc.SHIN
        lo, hi = max(-limit, min(limit, lo)), max(-limit, min(limit, hi))
        wrung = lambda t: float(max(np.abs(t).max() - limit, (t - hi).max() - cc.BEYOND, (lo - t).max() - cc.BEYOND))          # noqa: E731,B023
        if fast <= cc.LIMIT and wrung(t0) <= 0:
            continue
        tries, still = [], shifts(R, P, chain)
        ours = bands is not None and any(k == s for k, _, _ in bands)     # an arm that was not solved afresh stays where today's is
        reach = far if ours or bands is None else 0.015
        inside = [f for f in range(C.n + 1) if not ours or any(k == s and a <= f <= z for k, a, z in bands)]

        pin = inside if ours and arm else ()

        def judge(what, qs, locs, bias=0.0):
            t, w, u = (cr.rolls_of(qs[chain[k]]) for k in (1, 2, 0))
            new = max(float(cr.step(q).max()) for q in qs.values())
            offs = [max((limb_with(R, P[f], chain, qs, locs, f)[b].translation - P[f][b].translation).length for b in ends_of(R, P[f], chain)) * scale for f in range(C.n + 1)]
            off = max(offs)
            if wrung(t) > 0 or off > (max(reach, 0.028) if arm and wrung(t0) > 0 else reach if arm else 0.015) or max((offs[f] for f in inside), default=0.0) > (0.028 if wrung(t0) > 0 else 0.02):
                return
            joints = sum(max(0.0, float(np.abs(x).max()) - 100) for x in (w, u)) if arm else 0.0
            tries.append((3 * max(0.0, new - max(30.0, fast)) + max(0.0, new - 29.9) + joints + 60 * off + bias, new, what, qs, t, off, joints, locs))
        way = [(R.inherit(p, chain[1]).to_3x3().inverted() @ (p[chain[1]].to_3x3() @ V((0, 1, 0)))).normalized() for p in P]
        flips = max(math.degrees(a.angle(b)) for a, b in zip(way, way[1:]))
        rigid = arm and s in free and max(float((q.inverted() @ old[chain[2]][0]).angle) % math.pi for q in old[chain[2]]) < 0.15
        for shoulder in (15.0, 200.0):
            for soft in (0.5, 0.9):
                for rides, side in ((0, 0),) + (((1, 0),) if rigid else ()) + (((1, 1), (0, 1)) if arm and s in free and flips > 80 else ()):
                    got = cr.solve(R, P, chain, loop, lo - cc.BEYOND + 4, hi + cc.BEYOND - 4, limit - 2.0, rides, side, soft, shoulder,
                                   (T.pose(0), T.pose(C.n)) if who != "goblin" and arm and not loop and s in free else None)
                    judge("elbow kept on one side" if side else "hand turned over with the arm" if rides else "roll shared out", got[0], still if side else shifts(R, P, chain, got[0]), 4.0 * rides)
        if fast > cc.LIMIT:                                  # a little over: spread over its neighbours, if nothing moves for it
            judge("eased", {b: cr.ease_quats(q, 29.0, loop, pin=pin) if cr.step(q).max() > cc.LIMIT else q for b, q in old.items()}, still, 1.0)
        for x in sorted(tries, key=lambda x: x[0])[:2]:      # and the two together
            judge(x[2] + ", eased", {b: cr.ease_quats(q, 29.0, loop, pin=pin) if cr.step(q).max() > cc.LIMIT else q for b, q in x[3].items()}, x[7], 0.5)
        best = min(tries, key=lambda x: x[0], default=None)
        was = [cr.rolls_of(old[chain[k]]) for k in (0, 2)]
        if best is None or (wrung(t0) <= 0 and not (best[1] <= cc.LIMIT or fast - best[1] > 20) or (wrung(t0) <= 0 and best[6] > 0 and best[6] > sum(max(0.0, float(np.abs(x).max()) - 100) for x in was))):
            done[chain[1]] = ("left as it is", round(fast), f"{t0.min():.0f} to {t0.max():.0f}")
            continue
        for b in chain:
            rekey(act, b, best[3][b])
            if max((x - y).length for x, y in zip(best[7][b], still[b])) > 1e-5:
                bag, path = bag_of(act), f'pose.bones["{b}"].location'
                for x in [x for x in bag.fcurves if x.data_path == path]:
                    bag.fcurves.remove(x)
                c4.put(bag, path, [tuple(v) for v in best[7][b]], b)
        c4.finish(act, C.n, loop)
        P = [limb_with(R, p, chain, best[3], best[7], f) for f, p in enumerate(P)]
        done[chain[1]] = (best[2], round(fast), round(best[1]), f"{t0.min():.0f} to {t0.max():.0f} now {best[4].min():.0f} to {best[4].max():.0f}", f"{best[5] * 100:.1f} cm")
    return done


def show_face(who, clip, s, thing, band, fade=5, seen_from=(), shift=((0, 0, 0),)):
    """What a raised hand holds, turned about that hand until it hides nothing of the face from the front: of all the turns that
    do, the one that lifts its heavy end best and bends the wrist least. The hand stays where it is; the arm is solved again under it.
    band: the frames it is held so; seen_from: ways toward more cameras, in his own axes, from which neither the thing nor his arm
    may cross his face; shift: places the hand may move to for that, tried in this order."""
    import clip_rolls_v4 as cr
    from mathutils.bvhtree import BVHTree
    act = bpy.data.actions[f"v4_{who}__{clip}"]
    C, rig, o = Clip(who, clip), bpy.data.objects[f"v3_{who}_rig"], bpy.data.objects[thing]
    R, n, chain = C.R, C.n, [f"{b}.{s}" for b in ("upperarm", "lowerarm", "wrist")]
    M = rig.matrix_world.inverted() @ o.matrix_world
    verts, polys = [M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
    top = R.m["head"].translation
    b = bpy.data.objects[f"v3_{who}"]
    B, g = rig.matrix_world.inverted() @ b.matrix_world, b.vertex_groups["head"].index
    skull = [B @ v.co for v in b.data.vertices if any(q.group == g and q.weight > 0.6 for q in v.groups)]
    front = [p for p in skull if p.y < top.y - 0.06][::6]
    lo_, hi_ = min(p.z for p in skull), max(p.z for p in skull)
    views = [V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) for a in np.radians((-35, -18, 0, 18, 35)) for e in np.radians((0, 12))]
    F = [int(x) for x in np.linspace(band[0], band[1], 5)]
    far_views = [V(v).normalized() for v in seen_from]

    def under(f, T, d):                                      # the arm under a hand turned and moved
        import goblin_anim as ga
        p = C.pose(f)
        h, S_, t = p[f"hand.{s}"].translation, p[chain[0]].translation, T.to_matrix()
        W = h + V(d) + t @ (p[chain[2]].translation - h)
        e, w = ga.two_bone(S_, W, *R.arm[s], p[chain[1]].translation - S_ + V((0, 0.15, 0)))
        return S_, e, w, h + V(d)
    seen = {}
    far_ = sorted(verts, key=lambda q: -(q - R.m[f"hand.{s}"].translation).length)[:len(verts) // 3]
    heavy = sum(far_, V()) / len(far_)                       # its far, heavy end goes up and away from him if it can

    def hides(T, frames, d=(0, 0, 0)):
        out = 0
        for f in frames:
            h, H = C.pose(f)[f"hand.{s}"].translation, C.moved(f, f"hand.{s}")
            K = Matrix.Translation(h + V(d)) @ T.to_matrix().to_4x4() @ Matrix.Translation(-h) @ H
            tree = BVHTree.FromPolygons([K @ v for v in verts], polys)
            D = C.moved(f, "head")
            pts = [D @ p for p in front]
            out += sum(1 for p in pts for v in views if tree.ray_cast(p + v * 0.01, v)[0])
            if far_views:
                S_, e, w, h1 = under(f, T, d)
                balls = [(e.lerp(w, i / 5), 0.095) for i in range(6)] + [(h1, 0.10), (h1 + (h1 - w).normalized() * 0.09, 0.10)]
                for p in pts:
                    for v in far_views:
                        out += bool(tree.ray_cast(p + v * 0.01, v)[0]) or any((q - p).dot(v) > 0 and ((q - p) - v * (q - p).dot(v)).length < z for q, z in balls)
            out += 50 * sum(1 for p in pts[::3] if (tree.find_nearest(p)[3] or 9) < 0.06)
            out += 50 * sum(1 for p in skull[::14] if (tree.find_nearest(D @ p)[3] or 9) < 0.13)          # nor may it be in his hair
        return out
    now = hides(Matrix.Identity(3).to_quaternion(), F)
    best = None
    for a in range(-150, 151, 15):
        for e in range(-75, 76, 15):
            for k in range(-45, 46, 15):
                T = (Matrix.Rotation(math.radians(a), 3, "Z") @ Matrix.Rotation(math.radians(e), 3, "X") @ Matrix.Rotation(math.radians(k), 3, "Y")).to_quaternion()
                bend = 0.0
                for f in F[::2]:
                    p = C.pose(f)
                    y = T.to_matrix() @ (p[chain[2]].to_3x3() @ V((0, 1, 0)))
                    bend = max(bend, math.degrees(y.angle(p[chain[1]].to_3x3() @ V((0, 1, 0)))))
                way = T @ (C.moved(F[2], f"hand.{s}") @ heavy - C.pose(F[2])[f"hand.{s}"].translation).normalized()
                turned_ = ((T.to_matrix() @ C.pose(F[2])[chain[2]].to_3x3()).to_quaternion().rotation_difference(C.pose(0)[chain[2]].to_quaternion())).angle
                turned_ = min(turned_, math.tau - turned_)       # from how he carries it to how he raises it: by the short way
                cost = 3 * max(0.0, bend - 50) + 0.3 * bend + 90 * max(0.0, 0.55 - way.z) + 40 * max(0.0, way.x * (1 if s == "r" else -1)) + 0.5 * math.degrees(turned_)
                seen[a, e, k] = (cost, T, bend)
    least = (10 ** 9,)
    for d in shift:
        for key in sorted(seen, key=lambda q: seen[q][0])[:260]:
            cost, T, bend = seen[key]
            n1 = hides(T, F[2:3], d)
            if n1 * 5 >= least[0]:
                continue
            n1 = hides(T, F, d)
            if n1 < least[0]:
                least, best = (n1,), (key, T, bend, d)
            if n1 == 0:
                break
        if least[0] == 0:
            break
    if best is None:
        return "nothing found", now
    T, P, a_, b_ = best[1], [], *R.arm[s]
    rest = [C.pose(f)[chain[2]].to_quaternion() for f in (0, n)]
    full = (T.to_matrix() @ C.pose(F[2])[chain[2]].to_3x3()).to_quaternion()
    box = np.array([tuple(q) for q in skull])
    mid, half = (box.min(0) + box.max(0)) / 2, (box.max(0) - box.min(0)) / 2 + 0.035
    held_ = np.array([(*(R.m[f"hand.{s}"].inverted() @ v), 1.0) for v in verts])

    def way(f, out, lag):                                    # the hand and its turn at a frame, on a path that swings wide by `out`
        k = float(smooth((f - band[0] + fade) / fade)) * float(smooth((band[1] + fade - f) / fade))
        kt = float(smooth(np.clip((k - lag) / (1 - lag), 0, 1))) if lag else k
        q0 = rest[0] if f < F[2] else rest[1]                # it turns straight from the carry to the raise and back, not by today's swing
        K = q0.slerp(full if full.dot(q0) >= 0 else -full, kt).to_matrix()
        return k, K, C.pose(f)[f"hand.{s}"].translation + V(best[3]) * k + V(out) * math.sin(math.pi * k)

    def through(out, lag):                                   # how far the thing goes into his head on the way: over 1 is clear
        least_ = 9.0
        for f in range(n + 1):
            k, K, h = way(f, out, lag)
            if 0 < k < 1:
                M_ = (K @ (R.m[chain[2]].to_3x3().transposed() @ R.m[f"hand.{s}"].to_3x3())).to_4x4()
                M_.translation = h
                X = (held_ @ np.array(C.moved(f, "head").inverted() @ M_).T)[:, :3]
                short = (h - C.pose(f)[chain[0]].translation).length / (a_ + b_)       # and no further than he can reach
                least_ = min(least_, 1.0 - 4 * max(0.0, short - 1.0), float(np.sqrt((((X - mid) / half) ** 2).sum(1)).min()))
        return least_
    tries = [((x, y, z), lag) for x in (0, -0.08, -0.16, -0.24, -0.32) for y in (0, -0.12, 0.12) for z in (0, 0.1, 0.2, 0.3) for lag in (0, 0.35)]
    score = {c: min(through(*c), 1.0) * 3 - 0.6 * V(c[0]).length - 0.05 * bool(c[1]) for c in tries}
    out, lag = max(score, key=score.get)
    clear_ = through(out, lag)
    for f in range(n + 1):
        p = dict(C.pose(f))
        k, K, H1 = way(f, out, lag)
        t = K @ p[chain[2]].to_3x3().normalized().transposed()
        h, S_ = p[f"hand.{s}"].translation.copy(), p[chain[0]].translation
        W = H1 + t @ (p[chain[2]].translation - h)
        import goblin_anim as ga
        elbow, wrist = ga.two_bone(S_, W, a_, b_, p[chain[1]].translation - S_ + V((0, 0.15, 0)) * k * bool(seen_from))
        up = ga.aimed(p[chain[0]], elbow - S_)
        fore = up @ p[chain[0]].inverted() @ p[chain[1]]
        fore = ga.aimed(fore, wrist - elbow)
        m = (t @ p[chain[2]].to_3x3()).to_4x4()
        m.translation = wrist
        p.update({chain[0]: up, chain[1]: fore, chain[2]: m})
        P.append(p)
    got = min((cr.solve(R, P, chain, False, -26, 26, 88, False, False, soft, sh, (C.pose(0), C.pose(n))) for soft in (0.6, 1.0) for sh in (4.0, 15.0)), key=lambda x: x[1] + 0.5 * max(0.0, float(np.abs(cr.rolls_of(x[0][chain[0]])).max()) - 90))
    for c in chain:
        rekey(act, c, got[0][c])
    c4.finish(act, n, clip in LOOPS)
    return best[0], "moved", best[3], "swings out", out, lag, "past his head", round(clear_, 2), f"hid {now} rays, now {hides(T, F, best[3])}", "wrist bent", round(best[2]), "fastest", round(got[1]), "wrist rolls", round(got[3].min()), round(got[3].max())


# ---------------------------------------------------------------- lids
def shut_lids(who, act, was, to):
    """The blinks of a clip of today's, whose lids stop short of the new head's: every full blink closes to `to` degrees, and a
    lid part way down keeps its share. was: the angle today's clip shuts to."""
    clip = act.name.split("__")[1]
    C, loop, out = Clip(who, clip, act), clip in LOOPS, []
    for s in "lr":
        b = f"lid.{s}"
        if b not in C.fc or "rotation_quaternion" not in C.fc[b]:
            continue
        qs = [C.R.basis(C.pose(f), b).to_quaternion() for f in range(C.n + 1)]
        vs = [q.to_axis_angle() for q in qs]
        a = np.array([math.degrees(t if t < math.pi else t - math.tau) * (1 if (C.R.m[b].to_3x3() @ v).x > 0 else -1) for v, t in vs])
        k, down, f = np.ones(C.n + 1), a > 2.0, 0
        while f <= C.n:
            if down[f]:
                e = f
                while e < C.n and down[e + 1]:
                    e += 1
                top = a[f:e + 1].max()
                if loop and (f == 0 or e == C.n) and down[0] and down[C.n]:
                    top = max(top, a[:np.argmin(down)].max() if not down.all() else top, a[C.n - np.argmin(down[::-1]) + 1:].max() if not down.all() else top)
                k[f:e + 1] = to / top if top > 0.7 * was else to / was
                f = e
            f += 1
        if np.abs(k - 1).max() < 1e-4:
            continue
        new = []
        for (v, t), kk in zip(vs, k):
            t = t if t < math.pi else t - math.tau
            new.append(Matrix.Rotation(t * kk, 3, v).to_quaternion() if abs(t) > 1e-6 else Matrix.Identity(3).to_quaternion())
        rekey(act, b, new)
        out.append((round(float(a.max()), 1), round(float((a * k).max()), 1)))
    return out[:1]


def raise_fist(who, act, s, top, up=8, down=22):
    """A cheer whose hand went up through the shoulder, the elbow folded shut, taken round the outside: the arm swings up at his side
    nearly straight and down the same way, the elbow never changing sides. top: where the wrist is at the height of it, from
    the shoulder, in the rig's units; the shoulder lifts with it. The pumps of today's clip are kept."""
    import goblin_anim as ga
    import clip_rolls_v4 as cr
    clip = act.name.split("__")[1]
    C, side = Clip(who, clip), 1 if s == "l" else -1
    R, n, chain = C.R, C.n, [f"{b}.{s}" for b in ("upperarm", "lowerarm", "wrist")]
    a, b = R.arm[s]
    high = max(range(n + 1), key=lambda f: C.pose(f)[chain[2]].translation.z)
    zmax = C.pose(high)[chain[2]].translation.z - C.pose(high)[chain[0]].translation.z
    P, lifts = [], []
    for f in range(n + 1):
        p = dict(C.pose(f))
        k = float(smooth(f / up)) * float(smooth((n - f) / (n - down)))
        S0, W0 = p[chain[0]].translation.copy(), C.pose(0 if f < n / 2 else n)
        rel0 = W0[chain[2]].translation - W0[chain[0]].translation
        lift = V((0, 0, 0.075 * k))
        S_ = S0 + lift
        th0, th1 = math.atan2(side * rel0.x, -rel0.z), math.atan2(side * top[0], -top[2]) % math.tau
        th, y = th0 + (th1 - th0) * k, rel0.y + (top[1] - rel0.y) * k
        r = math.hypot(rel0.x, rel0.z) * (1 - k) + math.hypot(top[0], top[2]) * k
        dip = min(0.10, max(0.0, zmax - (p[chain[2]].translation.z - S0.z))) * float(smooth((k - 0.9) / 0.1))        # today's pumps
        W = S_ + V((side * math.sin(th) * r, y, -math.cos(th) * r - dip))
        elbow, wrist = ga.two_bone(S_, W, a, b, V((side * 1.0, 0.35, -0.10)))
        A = ga.aimed(p[chain[0]], elbow - S0 - lift)
        A.translation = S_
        L = ga.aimed(A @ R.rel[chain[1]], wrist - elbow)
        p[chain[0]], p[chain[1]] = A, L
        p[chain[2]] = L @ R.rel[chain[2]] @ R.basis(C.pose(f), chain[2])
        P.append(p)
    got = min((cr.solve(R, P, chain, False, -26, 26, 88, True, False, soft, sh, (C.pose(0), C.pose(n))) for soft in (0.6, 1.0) for sh in (15.0, 200.0)), key=lambda x: x[1])
    locs = shifts(R, P, chain, got[0])
    for c in chain:
        rekey(act, c, got[0][c])
        bag, path = bag_of(act), f'pose.bones["{c}"].location'
        for x in [x for x in bag.fcurves if x.data_path == path]:
            bag.fcurves.remove(x)
        if max(v.length for v in locs[c]) > 1e-5:
            c4.put(bag, path, [tuple(v) for v in locs[c]], c)
    c4.finish(act, n, clip in LOOPS)
    return "fastest", [round(float(cr.step(q).max())) for q in got[0].values()], "elbow rolls", round(got[2].min()), round(got[2].max()), "top", [round(x, 2) for x in P[high][chain[2]].translation]


def turns_alone(act):
    """Lids and eyes only turn: a shift or a size keyed for them that never leaves rest is dropped. Returns what was not at rest."""
    bag, moved = bag_of(act), []
    for f in [f for f in bag.fcurves if '"' in f.data_path and f.data_path.split('"')[1].split(".")[0] in ("lid", "lid_low", "eye") and not f.data_path.endswith("rotation_quaternion")]:
        rest = 1.0 if f.data_path.endswith("scale") else 0.0
        if max(abs(k.co.y - rest) for k in f.keyframe_points) > 1e-4:
            moved.append(f.data_path)
        else:
            bag.fcurves.remove(f)
    return moved
