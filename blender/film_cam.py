"""The story's camera as one path, u 0 to 13, keyed here over the film's own seconds and written out for the page.

    node live.mjs run film_cam.py GG_STEPS="rig check"          the stand-ins and both cameras, keyed; the path measured
    node live.mjs run film_cam.py GG_STEPS="rig check stills"   and 24 stills through each, into out/film
    node live.mjs run film_cam.py GG_STEPS="rig check export"   and out/kit/story_cam.json, from the F-curves

Pass GG_STEPS every time: the open session remembers the last one. GG_AT="2.77 6.9" takes stills at those u instead of
the 24. Then, for the contact sheets (they need Pillow, which Blender's Python has not got), any montage of
out/film/land_*.png and port_*.png.

Everything it makes is in the collection `film_cam` and is named film_*; run again, it throws that away and builds it
from KEYS. The island is the one already standing in the file: nothing of it is touched but what a still hides while
it is taken, and that is put back.

What is keyed is what the page's camera (story-v1/src/stage/camera.ts, `closer`) takes for a view: the point `at` it is
about (island metres, Z up), the frame `tall` metres high there and never less than `wide` across, `at` placed `to`
(across, down) in the window, `el` degrees added to the tilt and `az` to the turn round the island, and `k`, how far the camera has gone from the framing the
page has of its own (the hero, the docking, then the table's track) to that view. `land` is for a wide window, `port`
for a tall one. Keys are written at places of the story (u) and stand on the frame the film reaches them at: frame =
seconds x 24, from the film's time table, so a new table moves them all by running this again.
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "story-v1", "public", "models", "kit")
DOCS = os.path.join(HERE, "..", "docs", "2026-12-24-story-film")
OUT = os.path.join(HERE, "out", "film")
WRITE = os.path.join(HERE, "out", "kit", "story_cam.json")
STEPS = os.environ.get("GG_STEPS", "rig check").split()
AT = [float(x) for x in os.environ.get("GG_AT", "").split()]
os.environ["GG_AT"] = ""                                 # never remembered

FPS = 24
PER_U = 100
END_U = 13
DEG = math.pi / 180
FOV = 32                                                 # the page's lens, degrees upright (hero.ts HERO_FOV)
TAN = math.tan(FOV / 2 * DEG)
SIZE = 2.6 / 7.2                                         # the stage's units to an island metre (Stage.tsx KIT_SCALE)
WINDOWS = dict(land=(1600, 900), port=(390, 844))
VIEWS = ("at_x", "at_y", "at_z", "tall", "wide", "to_x", "to_y")
CHANNELS = ("k", *VIEWS, "el", "az")


def view(at, tall, wide, to):
    return dict(at_x=at[0], at_y=at[1], at_z=at[2], tall=tall, wide=wide, to_x=to[0], to_y=to[1])


# ---------------------------------------------------------------- the keys
# Each view: the u the camera is on it by, the u it leaves it, and the view. Between leaving one and being on the next it
# travels, eased out of the one and into the other; on it, it stands still, and so through every rest of the film.
# The last view is the framing the page has of its own at 13 (the laptop's screen), so the way out is keyed here too and
# `k` lets go only over its end: the page's own way there runs on u, whose pace changes sharply at 12.92.
# `k` is 0 at u 0 and at 13. `tilt` is the whole tilt, degrees up: what the page has of its own is taken off it to give `el`.
# `turn` is the same of the way round, degrees to the island's left, and gives `az`: the page's own turns through the party's rest.
KEYS = dict(
    land=dict(
        k=[(0, 0), (0.3, 0), (1.12, 1), (12.94, 1), (13, 0)],
        tilt=[(0, 10), (1.96, 10), (2.27, 6), (4.02, 6), (4.42, 5), (6.01, 5), (6.52, 9), (8.38, 9), (9.86, 29), (10.21, 29), (11.18, 40), (12.7, 40), (13, 52)],
        turn=[(0, 0), (8.38, 0), (9.86, 5), (10.21, 5), (11.18, 10), (12.7, 10), (13, 0)],
        views=[
            # the rope at the near edge, the signpost he ties it to, and his way between them
            (0.0, 1.96, view((-0.55, -2.2, 0.9), 4.7, 7.4, (0.46, 0.59))),
            # the fire where he lights the taper, the post he leaps to, and where he drops from it
            (2.27, 4.02, view((1.15, 0.2, 1.45), 5.0, 7.4, (0.56, 0.57))),
            # him on the left of it, the cloud on its line to the right
            (4.42, 6.01, view((2.6, -0.35, 1.75), 4.9, 7.0, (0.52, 0.55))),
            # the sack by the table, dragged to the middle, and where the three stand
            (6.52, 8.38, view((2.55, -1.55, 0.75), 5.0, 7.4, (0.49, 0.54))),
            # the camp opens: his dash to the sack at the front, the party's run in from behind the tree
            (8.98, 10.21, view((0.6, -2.1, 0.8), 6.2, 9.4, (0.48, 0.53))),
            # the party's squares, the die, the sack and the three, from above
            (11.18, 12.7, view((0.95, -2.6, 0.6), 6.0, 9.0, (0.48, 0.51))),
            (13, 13, view((-0.033, 0, 0.047), 11.33, 17, (0.5, 0.5))),
        ],
    ),
    port=dict(
        k=[(0, 0), (0.3, 0), (1.12, 1), (12.94, 1), (13, 0)],
        tilt=[(0, 10), (1.96, 10), (2.27, 6), (4.02, 6), (4.42, 5), (6.01, 5), (6.52, 9), (8.38, 9), (9.86, 42), (10.21, 42), (11.18, 52), (12.7, 52), (13, 54.5)],
        turn=[(0, 0), (9.3, 0), (9.86, 20), (10.21, 20), (11.18, 50), (12.7, 50), (13, 0)],
        views=[
            (0.0, 1.96, view((-0.75, -2.1, 0.9), 6.0, 4.1, (0.5, 0.56))),
            (2.27, 4.02, view((0.75, 0.1, 1.45), 6.0, 4.2, (0.5, 0.55))),
            (4.42, 6.01, view((2.75, -0.35, 1.75), 6.0, 4.0, (0.5, 0.55))),
            (6.52, 8.38, view((2.45, -1.4, 0.85), 6.0, 4.4, (0.5, 0.55))),
            (8.98, 10.21, view((0.1, -1.9, 0.9), 7.0, 5.8, (0.5, 0.56))),
            (11.18, 12.7, view((0.7, -2.4, 0.6), 7.0, 6.2, (0.5, 0.53))),
            (13, 13, view((-0.033, 0, 0.047), 14.82, 10.72, (0.5, 0.5))),
        ],
    ),
)
# the looks the film rests on once they have arrived (island/act.ts HOLDS), as [from, to] in u
RESTS = dict(lit=(3.54, 3.55), dark=(3.93, 4), rain=(5.16, 5.28), snow=(5.66, 5.68), clear=(5.97, 6), out=(7.24, 7.25), lined=(7.91, 8), party=(9.87, 10.2), twenty=(12.4, 12.55))
# the stills: each errand's lead, its point and once it is made (act.ts POINTS), and the travels between
STILLS = [(0.0, "start"), (0.7, "travel-in"), (1.2, "haul-lead"), (1.35, "haul-made"), (1.6, "tie-off"), (2.12, "travel-fire"),
          (2.28, "lantern-lead"), (2.77, "lantern-point"), (3.62, "blow-lead"), (3.78, "blow-made"), (4.2, "travel-cloud"),
          (4.91, "rain-lead"), (5.04, "rain-made"), (5.47, "snow-made"), (5.79, "shoo-made"), (6.15, "travel-sack"),
          (6.88, "tip-lead"), (7.2, "tip-made"), (8.2, "travel-dash"), (9.0, "party-runs"), (9.87, "party-in"),
          (10.6, "travel-die"), (12.2, "shove"), (12.85, "travel-out")]


# ---------------------------------------------------------------- small sums, as the page's ease.ts has them
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(u, a, b):
    return clamp((u - a) / (b - a))


def smooth(t):
    return t * t * (3 - 2 * t)


def smoother(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def lerp(a, b, k):
    return a + (b - a) * k


def read(tr, f):
    f = clamp(f, 0, len(tr) - 1)
    i = min(int(f), len(tr) - 2)
    return lerp(tr[i], tr[i + 1], f - i)


def load(name, folder=KIT):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- the film's time
def time_table():
    """Seconds at every hundredth of u from 0 to 13, and which file they are from."""
    name = "film-time.json"
    if os.path.exists(os.path.join(DOCS, name)):
        t = load(name, DOCS)
        if isinstance(t, dict):                          # the list itself, or under some name
            t = next(v for v in t.values() if isinstance(v, list) and len(v) > END_U * PER_U)
        return [float(s) for s in t[:END_U * PER_U + 1]], name
    name = "acting-seconds.json"
    at, out, j = load(name, DOCS)["at"], [], 0
    for i in range(END_U * PER_U + 1):
        u = i / PER_U
        while j < len(at) - 2 and at[j + 1][0] < u:
            j += 1
        out.append(lerp(at[j][1], at[j + 1][1], seg(u, at[j][0], at[j + 1][0])))
    return out, name


# ---------------------------------------------------------------- the page's own framing at u, for a window
# In the page's units and axes: an island point (x, y, z) is (-x, z, y) x SIZE there. A pose is a look point, the way
# round (az), the tilt (el) and the distance.
def to_page(x, y, z):
    return Vector((-x, z, y)) * SIZE


def to_isle(v):
    return Vector((-v.x, v.z, v.y)) / SIZE


def axes(az, el):
    back = Vector((math.cos(el) * math.sin(az), math.sin(el), -math.cos(el) * math.cos(az)))
    right = Vector((0, 1, 0)).cross(back).normalized()
    return back, right, back.cross(right)


def project(p, pose, aspect):
    """Where p falls in the window, -1 to 1 across and up."""
    look, az, el, d = pose
    back, right, up = axes(az, el)
    r = p - look
    z = d - r.dot(back)
    return r.dot(right) / (z * TAN * aspect), r.dot(up) / (z * TAN)


def hero_look(w, h):
    """hero.ts heroFraming: the look point and the distance the homepage's framing comes to."""
    aspect, port = w / h, w / h < 1
    margin = min(36, max(18, 0.026 * w))
    if port:
        type_bottom = 0.09 * h + min(0.72 * w, 420) * 490 / 800 + 56
        frac = min(0.92 / 1.045, (w - 2 * (margin + 4)) / w / 1.045, (h - type_bottom - 24 - margin - 8) / ((0.45 + 0.465) * w))
        cy = max(0.56, (type_bottom + 24 + 0.45 * frac * w) / h)
        cy, cx = min(cy, (h - margin - 8 - 0.465 * frac * w) / h), 0.5
    else:
        cy = 0.54
        frac = min(0.58, 1040 / w, (h * (1 - cy) - margin - 8) / (0.43 * w))
        cx = min(0.5, 0.46 + 0.58 - frac)
    az, el = 18 * DEG, 33 * DEG
    d = math.hypot(2.6 * math.cos(az), 1.8 * math.sin(az)) / (frac * TAN * aspect)
    look = Vector()
    _, right, up = axes(az, el)
    rim = [Vector((math.cos(a / 48 * math.tau) * 2.6, 0, math.sin(a / 48 * math.tau) * 1.8)) for a in range(48)]
    for _ in range(6):
        xs = [project(p, (look, az, el, d), aspect)[0] for p in rim]
        d *= (max(xs) - min(xs)) / 2 / frac
        x, y = project(Vector(), (look, az, el, d), aspect)
        tall = 2 * d * TAN
        look = look + right * (((x + 1) / 2 - cx) * tall * aspect) - up * (((1 - y) / 2 - cy) * tall)
    return look, d


def dock_pose(aspect):
    """camera.ts frameDock of the kit island's rim."""
    az, el = 0.0, 2 * DEG
    w, h, bottom = (1.04, 0.5, 0.9) if aspect < 1 else (0.92, 0.64, 1.02)
    rim = [Vector((math.cos(a / 48 * math.tau), 0, math.sin(a / 48 * math.tau))) * 5.1 * SIZE for a in range(48)]
    look, d = Vector(), 10.0
    _, right, _ = axes(az, el)

    def box():
        q = [project(p, (look, az, el, d), aspect) for p in rim]
        xs, ys = [(x + 1) / 2 for x, _ in q], [(1 - y) / 2 for _, y in q]
        return min(xs), max(xs), min(ys), max(ys)
    for _ in range(10):
        b = box()
        d *= max((b[1] - b[0]) / w, (b[3] - b[2]) / h)
        b = box()
        tall = 2 * d * TAN
        look = look + right * (((b[0] + b[1]) / 2 - 0.5) * tall * aspect)
        look.y -= (b[3] - bottom) * tall / math.cos(el)
    return look, az, el, d


class Table:
    """The table's own camera (island/table.ts: track, rawCamera, shape, camera), u 8 to 13, for one window."""
    STEP, SPAN, FIT, REACH = 0.005, 8, 0.86, 18

    def __init__(self, file, dock, aspect):
        self.K, self.dock, self.aspect = file["camera"], dock, aspect
        T, die = file["table"], file["scroll"]["die"]
        pts = [(*T["squares"][w]["at"][:2], z) for w in ("fighter", "warlock", "monk", "bard") for z in (0, 1.6)]
        pts += [(x, y, z) for x, y in T["lane"]["steps"] for z in (0, 1.6)]
        pts += [(x, y, z) for x, y in (file["throw"]["rest"]["at"][:2], (die["x"][-1], die["y"][-1])) for z in (0, 1.3)]
        pts.append((*T["sack"]["at"][:2], 0.5))
        if aspect < 1:
            f = (file["cues"]["freeze"]["grey_in"][0] - 8) * PER_U
            pts += [(read(m["x"], f), read(m["y"], f), z) for m in file["scroll"]["monsters"] for z in (0, 1.3)]
        self.pts = [to_page(*p) for p in pts]
        D = self.K["d"]
        i = len(D) - 1
        while i > 0 and D[i - 1] < D[i] - 1e-6:
            i -= 1
        self.out_from = 8 + i / PER_U
        i = 1
        while i < len(D) and D[i] <= D[i - 1] + 1e-6:
            i += 1
        in_until = 8 + (i - 1) / PER_U
        self.at_dock = self.track(8)
        n = round(5 / self.STEP) + 1
        raw = [self.raw(8 + i * self.STEP) for i in range(n)]
        el, d = [p[2] for p in raw], [p[3] for p in raw]
        for i in range(1, n):
            el[i] = max(el[i], el[i - 1])
        end = round((in_until - 8) / self.STEP)
        for i in range(end - 1, -1, -1):
            d[i] = max(d[i], d[i + 1])
        self.el, self.d = self.averaged(el, n - 1), self.averaged(d, end)

    def averaged(self, a, last):
        out = list(a)
        for i in range(last + 1):
            k = min(self.SPAN, i, last - i)
            out[i] = sum(a[i - k:i + k + 1]) / (2 * k + 1)
        return out

    def fit(self, look, az, el, d):
        back, right, up = axes(az, el)
        v = TAN * self.FIT
        for p in self.pts:
            r = p - look
            along = r.dot(back)
            d = max(d, abs(r.dot(right)) / (v * self.aspect) + along, abs(r.dot(up)) / v + along)
        return d

    def track(self, u):
        K, f = self.K, (clamp(u, 8, 13) - 8) * PER_U
        look = to_page(*(read(K["look"][c], f) for c in "xyz"))
        turn = 40 * DEG * smoother(seg(u, 9.4, 10.4)) * (1 - smoother(seg(u, self.out_from, 13))) if self.aspect < 1 else 0
        az, d0 = read(K["az"], f) * DEG + turn, read(K["d"], f) * SIZE
        el = read(K["el"], f) * DEG + 12 * DEG * turn / (40 * DEG)
        if turn > 0:                                     # the look moves to the middle of what must stay in
            baked, d = look.copy(), d0
            back, right, up = axes(az, el)
            for _ in range(4):
                d = self.fit(look, az, el, d)
                q = [project(p, (look, az, el, d), self.aspect) for p in self.pts]
                xs, ys = [x for x, _ in q], [y for _, y in q]
                look = look + right * ((min(xs) + max(xs)) / 2 * TAN * self.aspect * d) + up * ((min(ys) + max(ys)) / 2 * TAN * d)
            look = look.lerp(baked, 1 - turn / (40 * DEG))
        d = self.fit(look, az, el, d0)

        def near(s):
            pitch, h = s - 16 * DEG, look.y + d * math.sin(s)
            return pitch > 0 and h / math.tan(pitch) - d * math.cos(s) <= self.REACH * SIZE
        if not near(el):
            lo, hi = el, el + 40 * DEG
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if near(mid) else (mid, hi)
            el += (hi - el) * smooth(seg(u, 9.4, 10))
            d = self.fit(look, az, el, d0)
        return look, az, el, d

    def raw(self, u):
        look, az, el, d = self.track(u)
        w = 1 - smoother(seg(u, 8, 10))
        a, b = self.dock, self.at_dock
        return look + (a[0] - b[0]) * w, az + (a[1] - b[1]) * w, el + (a[2] - b[2]) * w, d * (a[3] / b[3]) ** w

    def at(self, u):
        look, az, el, d = self.raw(u)
        f = (clamp(u, 8, 13) - 8) / self.STEP
        k = smoother(seg(u, 8, 8.5)) if self.aspect < 1 else 1
        return look, az, lerp(el, read(self.el, f), k), lerp(d, read(self.d, f), k)


def own_framing(w, h):
    """The page's camera before any view, at every hundredth of u, for a window."""
    dock, table = load("dock.json"), load("table.json")
    aspect = w / h
    look, d = hero_look(w, h)
    end = dock_pose(aspect)
    tab = Table(table, end, aspect)
    out = []
    for i in range(END_U * PER_U + 1):
        u = i / PER_U
        if u > 8:
            out.append(tab.at(u))
            continue
        j = min(i, len(dock["turn"]) - 1)
        turn, dolly, glide = dock["turn"][j], dock["dolly"][j], dock["glide"][j]
        out.append((look.lerp(end[0], glide), lerp(3 * DEG, end[1], turn), lerp(23 * DEG, end[2], turn), math.exp(lerp(math.log(d), math.log(end[3]), dolly))))
    return out


def closer(p, v, aspect):
    """camera.ts closer: the page's own framing `p` taken `k` of the way to the view `v`."""
    look, az0, el0, d0 = p
    az, el = az0 + v["az"] * DEG, el0 + v["el"] * DEG
    tall = max(v["tall"], v["wide"] / aspect) * SIZE
    d = tall / (2 * TAN)
    _, right, up = axes(az, el)
    aim = to_page(v["at_x"], v["at_y"], v["at_z"]) + right * ((0.5 - v["to_x"]) * tall * aspect) + up * ((v["to_y"] - 0.5) * tall)
    k = v["k"]
    return look.lerp(aim, k), lerp(az0, az, k), lerp(el0, el, k), math.exp(lerp(math.log(d0), math.log(d), k))


# ---------------------------------------------------------------- Blender
def fcurves(action):
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def own():
    """The collection of ours, empty."""
    for o in [o for o in bpy.data.objects if o.name.startswith("film_")]:
        bpy.data.objects.remove(o, do_unlink=True)
    for kind in (bpy.data.meshes, bpy.data.cameras, bpy.data.actions, bpy.data.materials):
        for b in [b for b in kind if b.name.startswith("film_")]:
            kind.remove(b)
    c = bpy.data.collections.get("film_cam")
    if not c:
        c = bpy.data.collections.new("film_cam")
        bpy.context.scene.collection.children.link(c)
    return c


def add(coll, name, data=None):
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    return o


def baked(o, path, index, frames, values):
    """A curve of `o` with a key on each of `frames`."""
    if not o.animation_data:
        o.animation_data_create()
    if not o.animation_data.action:
        o.animation_data.action = bpy.data.actions.new(o.name)
    c = o.animation_data.action.fcurve_ensure_for_datablock(o, path, index=index)
    n = len(frames)
    c.keyframe_points.add(n)
    co = [0.0] * (2 * n)
    co[0::2], co[1::2] = frames, values
    c.keyframe_points.foreach_set("co", co)
    for p in c.keyframe_points:
        p.interpolation = "BEZIER"
        p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
    c.update()
    return c


def figure(name, parts, colour):
    """A stand-in: boxes and cones, (kind, middle, size), its feet at the origin and its front to -Y."""
    verts, faces = [], []
    for kind, (x, y, z), (a, b, c) in parts:
        n = len(verts)
        if kind == "box":
            verts += [(x + sx * a / 2, y + sy * b / 2, z + sz * c / 2) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            faces += [[n + i for i in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        else:
            ring = 12
            verts += [(x + a / 2 * math.cos(i / ring * math.tau), y + b / 2 * math.sin(i / ring * math.tau), z - c / 2) for i in range(ring)] + [(x, y, z + c / 2)]
            faces += [[n + i, n + (i + 1) % ring, n + ring] for i in range(ring)] + [[n + ring - 1 - i for i in range(ring)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1)
    me.materials.append(mat)
    return me


def person(name, high, wide, colour):
    return figure(name, [("cone", (0, 0, high * 0.35), (wide, wide * 0.8, high * 0.7)), ("box", (0, 0, high * 0.8), (wide * 0.6, wide * 0.55, high * 0.36)),
                         ("cone", (0, -wide * 0.4, high * 0.78), (wide * 0.2, wide * 0.5, high * 0.08))], colour)


def stand_ins(coll, frames):
    """Who and what the acts are about, along their own tracks (dock.json, chips.json, table.json) in the film's time."""
    dock, chips, table = load("dock.json"), load("chips.json")["scroll"], load("table.json")["scroll"]

    def along(name, mesh, start, tracks, yaw=None, shown=None):
        o = add(coll, name, mesh)
        fr = frames[start:start + len(tracks[0])]
        for i, tr in enumerate(tracks):
            baked(o, "location", i, fr, tr)
        if yaw:
            baked(o, "rotation_euler", 2, fr, [a * DEG for a in yaw])
        if shown:
            for i in range(3):
                baked(o, "scale", i, fr, [max(s, 0.0001) for s in shown])
        return o
    join = lambda k: dock["goblin"][k][:200] + chips["goblin"][k][:600] + table["goblin"][k]
    along("film_goblin", person("film_goblin", 1.2, 0.62, (0.1, 0.5, 0.12)), 0, [join(k) for k in "xyz"], join("yaw"), [1] * 800 + table["goblin"]["shown"])
    c = chips["cloud"]
    along("film_cloud", figure("film_cloud", [("box", (0, 0, 0), (1.3, 0.8, 0.5)), ("box", (0.1, 0, 0.3), (0.7, 0.6, 0.35))], (0.3, 0.4, 0.75)), 200, [c[k] for k in "xyz"],
          shown=[1 if x < 9.3 else 0 for x in c["x"]])
    along("film_sack", figure("film_sack", [("box", (0, 0, 0.27), (0.7, 0.8, 0.55))], (0.6, 0.35, 0.1)), 200, [chips["sack"][k][:600] + table["sack"][k] for k in "xyz"])
    for i in range(3):
        a, b = chips["monsters"][i], table["monsters"][i]
        along(f"film_bones_{i}", person(f"film_bones_{i}", 1.3, 0.5, (0.85, 0.85, 0.8)), 200, [a[k][:600] + b[k] for k in "xyz"], shown=a["size"][:600] + b["size"])
    for w, colour in dict(fighter=(0.7, 0.1, 0.1), warlock=(0.4, 0.1, 0.6), monk=(0.8, 0.45, 0.1), bard=(0.1, 0.45, 0.6)).items():
        p = table["party"][w]
        along(f"film_{w}", person(f"film_{w}", 1.6, 0.7, colour), 800, [p[k] for k in "xyz"], p["yaw"], p["shown"])
    d = table["die"]
    along("film_die", figure("film_die", [("box", (0, 0, 0.55), (0.95, 0.95, 1.1))], (0.85, 0.65, 0.1)), 800, [d[k] for k in "xyz"], shown=d["shown"])


def rig(coll, name, frames, framing):
    """One window's subject empty with the keyed values, its aim empty, and its camera, aimed by Track To."""
    w, h = WINDOWS[name]
    at = add(coll, f"film_at_{name}")
    at.empty_display_type, at.empty_display_size = "SPHERE", 0.2
    keys = {c: [] for c in VIEWS}
    keys.update(k=KEYS[name]["k"], tilt=KEYS[name]["tilt"], turn=KEYS[name]["turn"])
    for u0, u1, v in KEYS[name]["views"]:
        for c in VIEWS:
            keys[c] += [(u0, v[c])] if u0 == u1 else [(u0, v[c]), (u1, v[c])]
    curves = {}
    for c in keys:
        path, index = ("location", "xyz".index(c[-1])) if c.startswith("at_") else (f'["{c}"]', 0)
        if path != "location":
            at[c] = float(keys[c][0][1])
        # (what a view shares with the next is one key less to turn)
        ks = [q for i, q in enumerate(keys[c]) if not (0 < i < len(keys[c]) - 1 and keys[c][i - 1][1] == q[1] == keys[c][i + 1][1])]
        curves[c] = baked(at, path, index, [read(frames, u * PER_U) for u, _ in ks], [v for _, v in ks])
    values = [{c: curves[c].evaluate(f) for c in keys} for f in frames]
    for v, p in zip(values, framing):
        v["el"], v["az"] = v["tilt"] - p[2] / DEG, v["turn"] - p[1] / DEG
    # the page lays the view over its own framing every frame; here that is baked onto the aim and the camera
    aim = add(coll, f"film_aim_{name}")
    aim.empty_display_size = 0.3
    data = bpy.data.cameras.new(f"film_cam_{name}")
    data.sensor_fit, data.sensor_height, data.lens = "VERTICAL", 24.0, 12.0 / TAN
    data.clip_end = 500
    cam = add(coll, f"film_cam_{name}", data)
    t = cam.constraints.new("TRACK_TO")
    t.target, t.track_axis, t.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    looks, places = [], []
    for p, v in zip(framing, values):
        look, az, el, d = closer(p, v, w / h)
        looks.append(to_isle(look))
        places.append(to_isle(look + axes(az, el)[0] * d))
    for i in range(3):
        baked(aim, "location", i, frames, [q[i] for q in looks])
        baked(cam, "location", i, frames, [q[i] for q in places])
    return curves, values


# ---------------------------------------------------------------- the path measured
ERRANDS = [(1.2, 1.35), (2.28, 2.85), (3.62, 3.78), (4.91, 5.04), (5.39, 5.47), (5.74, 5.79), (6.88, 7.2)]


def measure(name, secs, values, framing, w, h):
    """The path as the page will show it, 60 frames a second: the camera's speed and its changes, its separate moves, where
    the goblin is in the window and how tall."""
    dock, chips, table = load("dock.json"), load("chips.json")["scroll"], load("table.json")["scroll"]
    aspect, dt = w / h, 1 / 60
    him = {k: dock["goblin"][k][:200] + chips["goblin"][k][:600] + table["goblin"][k] for k in "xyz"}
    shown = [1] * 800 + table["goblin"]["shown"]
    mix = lambda a, b, k: {c: lerp(a[c], b[c], k) for c in CHANNELS}
    rows, last, i = [], None, 0
    for n in range(int(secs[-1] / dt)):
        s = n * dt
        while i < len(secs) - 2 and secs[i + 1] <= s:
            i += 1
        k = clamp((s - secs[i]) / max(secs[i + 1] - secs[i], 1e-9))
        a, b = framing[i], framing[i + 1]
        p = (a[0].lerp(b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3], b[3], k))
        pose = closer(p, mix(values[i], values[i + 1], k), aspect)
        x, y = project(Vector(), pose, aspect)
        x1, y1 = project(Vector((1.5, 0, 0)), pose, aspect)
        zx = math.hypot((x1 - x) * aspect, y1 - y)
        sp = (math.hypot((x - last[0]) * aspect, y - last[1]) / 2 + abs(math.log(zx / last[2]))) / dt if last else 0
        last = (x, y, zx)
        g = [read(him[c], i + k) for c in "xyz"]
        gx, gy = project(to_page(g[0], g[1], g[2] + 0.55), pose, aspect)
        tall = (project(to_page(g[0], g[1], g[2] + 1.2), pose, aspect)[1] - project(to_page(g[0], g[1], g[2] - 0.1), pose, aspect)[1]) / 2
        rows.append(((i + k) / PER_U, s, sp, gx, gy, tall, shown[i] > 0.5))
    sm = [sum(r[2] for r in rows[max(0, i - 2):i + 3]) / len(rows[max(0, i - 2):i + 3]) for i in range(len(rows))]
    peak = max(range(len(sm)), key=lambda i: sm[i])
    acc = max(range(1, len(sm)), key=lambda i: abs(sm[i] - sm[i - 1]))
    surges, top, trough, where = 0, -1, math.inf, []
    for i in range(1, len(sm) - 1):
        trough = min(trough, sm[i])
        if sm[i] > 0.05 and sm[i - 1] <= sm[i] > sm[i + 1]:
            if top < 0 or trough < 0.5 * min(sm[i], top):
                surges, top, trough = surges + 1, sm[i], math.inf
                where.append(f"{rows[i][0]:.2f}:{sm[i]:.2f}")
            else:
                top = max(top, sm[i])
    seen = [r for r in rows if r[6]]
    safe = [abs(r[3]) <= 0.88 and -0.85 <= r[4] <= 0.8 for r in seen]
    lost = [f"{r[0]:.2f}({r[3]:.2f},{r[4]:.2f})" for r, ok in zip(seen, safe) if not ok]
    out = sum(abs(r[3]) > 1 or abs(r[4]) > 1 for r in seen) * dt
    print(f"PATH {name} {w}x{h}: speed {sm[peak]:.3f} at u {rows[peak][0]:.2f}; change {abs(sm[acc] - sm[acc - 1]) / dt:.2f} at u {rows[acc][0]:.2f}; moves {surges}"
          f" [{' '.join(where)}]; him safe {sum(safe) / len(safe):.4f}, out {out:.2f} s {lost[::20][:8]}")
    print("   fastest in each rest:", " ".join(f"{n}:{max(s for s, r in zip(sm, rows) if a <= r[0] <= b):.3f}" for n, (a, b) in RESTS.items()))
    print("   his height at each errand, least:", " ".join(f"{a}:{min(r[5] for r in rows if a <= r[0] <= b):.3f}" for a, b in ERRANDS))


# ---------------------------------------------------------------- the stills
def stills(frames):
    """Pictures through both cameras. What else in the file would stand in for the same people is hidden while they are
    taken; that, the frame, the camera and the render's settings are put back after."""
    os.makedirs(OUT, exist_ok=True)
    scene = bpy.context.scene
    r, sh = scene.render, scene.display.shading
    was = [(o, a, getattr(o, a)) for o, a in [
        (r, "engine"), (r, "resolution_x"), (r, "resolution_y"), (r, "resolution_percentage"), (r, "filepath"), (r, "use_compositing"), (r, "use_sequencer"),
        (r, "film_transparent"), (r.image_settings, "file_format"), (scene, "camera")]]
    hidden = [(o, o.hide_render) for n in ("goblin_at", "sack__a") if n in bpy.data.objects for o in (bpy.data.objects[n], *bpy.data.objects[n].children_recursive)]
    frame, sub = scene.frame_current, scene.frame_subframe
    shots = [(u, "at") for u in AT] or STILLS
    try:
        for a, v in (("engine", "BLENDER_WORKBENCH"), ("resolution_percentage", 100), ("use_compositing", False), ("use_sequencer", False)):
            setattr(r, a, v)
        r.image_settings.file_format = "PNG"
        was += [(sh, a, getattr(sh, a)) for a in ("light", "color_type", "show_shadows", "show_cavity")]
        sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "MATERIAL", True, True
        for o, _ in hidden:
            o.hide_render = True
        for name, (w, h) in WINDOWS.items():
            scene.camera = bpy.data.objects[f"film_cam_{name}"]
            r.resolution_x, r.resolution_y = (960, 540) if w > h else (w, h)
            for i, (u, what) in enumerate(shots):
                f = read(frames, u * PER_U)
                scene.frame_set(int(f), subframe=f - int(f))
                r.filepath = os.path.join(OUT, f"{name}_{i:02d}_u{u:05.2f}_{what}.png")
                bpy.ops.render.render(write_still=True)
    finally:
        for o, v in hidden:
            o.hide_render = v
        for o, a, v in reversed(was):
            setattr(o, a, v)
        scene.frame_set(frame, subframe=sub)
    print("STILLS", len(shots), "each in", OUT)


def run():
    secs, table = time_table()
    frames = [s * FPS for s in secs]
    # (a curve has one key at a frame: a stretch the film passes in no time is given a hair of one)
    for i in range(1, len(frames)):
        frames[i] = max(frames[i], frames[i - 1] + 0.01)
    print(f"TIME {table}: {secs[-1]:.1f} s to u {END_U}")
    coll = own()
    scene = bpy.context.scene
    frame = scene.frame_current
    stand_ins(coll, frames)
    done = {}
    for name, (w, h) in WINDOWS.items():
        done[name] = rig(coll, name, frames, own_framing(w, h))
    scene.frame_set(frame)
    if "check" in STEPS:
        for name, (curves, values) in done.items():
            kinds = {p.interpolation for c in curves.values() for p in c.keyframe_points}
            print("KEYS", name, {c: len(q.keyframe_points) for c, q in curves.items()}, kinds)
            gone = [(a[1], b[0]) for a, b in zip(KEYS[name]["views"], KEYS[name]["views"][1:])] + [(a[0], b[0]) for a, b in zip(KEYS[name]["k"], KEYS[name]["k"][1:]) if a[1] != b[1]]
            print("   moves, seconds:", " ".join(f"{a}-{b}:{read(secs, b * PER_U) - read(secs, a * PER_U):.1f}" for a, b in gone))
            for w, h in [(1600, 900), (1440, 780), (2300, 1000)] if name == "land" else [(390, 844), (820, 1100)]:
                measure(name, secs, values, own_framing(w, h), w, h)
    if "stills" in STEPS:
        stills(frames)
    if "export" in STEPS:
        out = dict(per_u=PER_U)
        for name, (_, values) in done.items():
            col = lambda c: [round(v[c], 5) for v in values]
            out[name] = dict(k=col("k"), at=dict(x=col("at_x"), y=col("at_y"), z=col("at_z")), tall=col("tall"), wide=col("wide"), to=dict(x=col("to_x"), y=col("to_y")), el=col("el"), az=col("az"))
        with open(WRITE, "w") as f:
            json.dump(out, f, separators=(",", ":"))
        print("WROTE", WRITE, len(out["land"]["k"]), "samples")


run()
