"""What every clip of this pass is made with: a rig's rest, hands that close, arms that reach, springs, keys, pictures.

Nothing here runs on its own; clips_v4.py is the entry. Only objects named v4_act*, the collection review_v4_act and
actions named v4_<figure>__<clip> are ever made or replaced.
"""
import contextlib
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import review as rv  # noqa: E402

V, TAU = Vector, math.tau
FPS = 24
OUT = os.path.join(HERE, "out", "v4")
PICS = os.path.normpath(os.path.join(HERE, "..", "docs", "2026-12-23-story-models-v4", "clips"))
COL = "review_v4_act"
BASE = V((200, 60, 0))                                       # the table stands here, clear of everything else in the scene
FINGERS = ("index", "middle", "ring", "little")
FANS = (-11, -3, 5.5, 15)
TABLE = ("gm", "p1", "p2", "p3", "p4")
PARTY = ("bard", "fighter", "monk", "warlock")


# ---------------------------------------------------------------- curves
def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def track(keys, n, loop=False):
    """Values at frames 0 to n, eased in and out of every key. A loop comes back to its first key."""
    ks = [(f, np.atleast_1d(np.asarray(v, float))) for f, v in keys]
    if loop:
        ks = [k for k in ks if k[0] < n]
        if ks[0][0] > 0:
            ks = [(ks[-1][0] - n, ks[-1][1])] + ks
        ks = ks + [(ks[0][0] + n if ks[0][0] >= 0 else ks[1][0] + n, ks[0][1] if ks[0][0] >= 0 else ks[1][1])]
    t = np.arange(n + 1, dtype=float)
    out = np.repeat(ks[0][1][None], n + 1, 0)
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        m = (t >= a) & (t <= b)
        out[m] = va + (vb - va) * smooth((t[m] - a) / max(1e-6, b - a))[:, None]
    out[t > ks[-1][0]] = ks[-1][1]
    return out


def spring(x, hz=1.6, z=0.8, loop=False):
    """What follows x with weight: it starts late, runs on a little (z under 1) and settles."""
    x = np.asarray(x, float)
    n = len(x) - 1
    w, sub = TAU * hz, 6
    dt = 1 / FPS / sub
    p, v = x[0].copy(), np.zeros_like(x[0])
    out = np.empty_like(x)
    for go in range(4 if loop else 1):
        for i in range(n + 1):
            if i:
                for k in range(sub):
                    a = x[i - 1] + (x[i] - x[i - 1]) * (k + 1) / sub
                    v = v + dt * (w * w * (a - p) - 2 * z * w * v)
                    p = p + dt * v
            out[i] = p
        if loop:                                             # frame n is frame 0 again
            out[0] = out[n]
    return out


def wave(n, cycles, phase=0.0):
    return np.sin(np.arange(n + 1) / n * TAU * cycles + phase)


def bell(f, c, h):
    return float(smooth(1 - abs(f - c) / h))


# ---------------------------------------------------------------- turning things
def R3(pitch=0.0, roll=0.0, yaw=0.0):
    """Pitch bows forward (toward -Y), roll leans to the figure's left, yaw turns to its left. Degrees."""
    return Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(roll), 3, "Y") @ Matrix.Rotation(math.radians(pitch), 3, "X")


def about(m, R):
    """Turn a bone's matrix about its own head."""
    out = (R @ m.to_3x3()).to_4x4()
    out.translation = m.translation
    return out


def aimed(m, along):
    q = (m.to_3x3() @ V((0, 1, 0))).normalized().rotation_difference(V(along).normalized())
    return about(m, q.to_matrix())


def axes(d, u):
    """A hand's frame from the way its fingers point and the way its back faces."""
    y = V(d).normalized()
    x = y.cross(V(u)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


# ---------------------------------------------------------------- a hand's shape: 12 bends, 4 spreads, the thumb's 3 bends, its swing under
# the palm, its drop away from the fingers and its roll about its own length
def G(f=(14, 24, 14), more=(0, 5, 10, 15), close=0.45, t=(4, 10, 14), across=10, each=None):
    g = np.zeros(22)
    for i in range(4):
        for k in range(3):
            g[i * 3 + k] = f[k] + more[i] * (0.5 if k == 2 else 1)
        g[12 + i] = FANS[i] * close
    g[16:19], g[19] = t, across
    for i, abc in (each or {}).items():                      # one finger on its own
        g[i * 3:i * 3 + 3] = abc
    return g


GRIP = dict(
    open=G((0, 0, 0), (0, 0, 0, 0), 0.0, (0, 0, 0), 0),
    flat=G((-4, 8, 10), (0, 0, 1, 2), 0.25, (0, 4, 6), 0),
    relaxed=G(),
    loose=G((24, 34, 20), (0, 4, 9, 14), 0.55, (6, 14, 16), 16),
    fist=G((74, 88, 52), (0, 0, 1, 2), 0.95, (22, 34, 42), 46),
    reach=G((-8, 14, 12), (0, 2, 4, 6), 0.05, (-6, 2, 6), 4),
)


def fingers(rest, s, g):
    """The basis turn of each finger bone of one hand, from its shape."""
    out = {}
    hand = rest[f"middle.1.{s}"].to_3x3()
    F, U = (hand @ V((0, 1, 0))).normalized(), V(rest[f"hand.{s}"].to_3x3() @ V((0, 0, 1))).normalized()
    sg = 1 if s == "l" else -1
    T = F.cross(U) * sg                                      # the thumb's side
    def put(b, R):
        m = rest[b].to_3x3()
        out[b] = (m.inverted() @ R @ m).to_quaternion()
    for i, n in enumerate(FINGERS):
        for k in range(3):
            m = rest[f"{n}.{k + 1}.{s}"].to_3x3()
            along, up = m @ V((0, 1, 0)), m @ V((0, 0, 1))
            R = Matrix.Rotation(math.radians(g[i * 3 + k]), 3, up.cross(along))
            if k == 0:
                R = R @ Matrix.Rotation(math.radians(-g[12 + i] * sg), 3, up)
            put(f"{n}.{k + 1}.{s}", R)
    for k in range(3):
        m = rest[f"thumb.{k + 1}.{s}"].to_3x3()
        along, up = m @ V((0, 1, 0)), m @ V((0, 0, 1))
        R = Matrix.Rotation(math.radians(g[16 + k]), 3, up.cross(along))
        if k == 0:
            R = Matrix.Rotation(math.radians(g[21] * sg), 3, along) @ R
            R = Matrix.Rotation(math.radians(g[20]), 3, U.cross(F)) @ Matrix.Rotation(math.radians(g[19] * sg), 3, F + T * 0.12 + U * 0.10) @ R
        put(f"thumb.{k + 1}.{s}", R)
    return out


def held(a, most, loop=False, pin=True):
    """The run of angles nearest a that never moves more than `most` a step; its ends stay put."""
    a = np.asarray(a, float)
    n = len(a) - 1
    if np.abs(np.diff(a)).max(initial=0) <= most:
        return a
    x = a
    if loop:
        lap = a[n] - a[0]
        x = np.concatenate([a[:n] - lap, a[:n], a[:n] + lap, [a[n] + lap]])
    i = np.arange(len(x))
    gap = most * np.abs(i[:, None] - i[None])
    y = ((x[None] + gap).min(1) + (x[None] - gap).max(1)) / 2
    if loop:
        return y[n:2 * n + 1]
    if pin:
        k = np.arange(n + 1)
        y = np.minimum(np.maximum(y, np.maximum(a[0] - most * k, a[n] - most * (n - k))), np.minimum(a[0] + most * k, a[n] + most * (n - k)))
    return y


def finger_track(keys, n, loop=False, lag=1.0):
    """A hand's shape over time; the little finger leads a closing hand and the thumb comes last."""
    base = [(f, GRIP[g] if isinstance(g, str) else g) for f, g in keys]
    out = np.empty((n + 1, 22))
    for j, cols in enumerate(((9, 10, 11, 15), (6, 7, 8, 14), (3, 4, 5, 13), (0, 1, 2, 12), (16, 17, 18, 19, 20, 21))):
        a = track([(f + (lag * 0.7 * j if 0 < f < n else 0), g[list(cols)]) for f, g in base], n, loop)
        for i, k in enumerate(cols):                         # no joint snaps: at most this much a frame
            out[:, k] = held(a[:, i], 11 if k > 18 else 14 if k > 15 else 24, loop)
    return out


# ---------------------------------------------------------------- a rig at rest
class Rest:
    def __init__(self, rig):
        self.bones = [b.name for b in rig.data.bones]
        self.m = {b.name: b.matrix_local.copy() for b in rig.data.bones}
        self.up = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
        self.len = {b.name: b.length for b in rig.data.bones}
        self.rel = {n: self.m[p].inverted() @ self.m[n] if p else self.m[n].copy() for n, p in self.up.items()}
        m = self.m
        self.arm = {s: ((m[f"lowerarm.{s}"].translation - m[f"upperarm.{s}"].translation).length, (m[f"wrist.{s}"].translation - m[f"lowerarm.{s}"].translation).length) for s in "lr"}
        self.hand = {}
        for s in "lr":
            d = (m[f"middle.1.{s}"].translation - m[f"wrist.{s}"].translation)
            u = m[f"hand.{s}"].to_3x3() @ V((0, 0, 1))
            self.hand[s] = axes(d, u)

    def inherit(self, pose, b):
        p = self.up[b]
        return pose[p] @ self.rel[b] if p else self.m[b].copy()

    def basis(self, pose, b):
        return self.inherit(pose, b).inverted() @ pose[b]

    def spots(self, s, g):
        """Points of a hand of shape g, from the wrist, in the wrist's own rest frame: finger ends, joints, palm."""
        q = fingers(self.m, s, g)
        w = f"wrist.{s}"
        pose = {w: self.m[w].copy()}
        pose[f"hand.{s}"] = self.inherit(pose, f"hand.{s}")
        out = {}
        o = self.m[w].translation
        for n in FINGERS + ("thumb",):
            for k in (1, 2, 3):
                b = f"{n}.{k}.{s}"
                pose[b] = self.inherit(pose, b) @ q[b].to_matrix().to_4x4()
                out[f"{n}.{k}"] = pose[b].translation - o
            out[n] = pose[b] @ V((0, self.len[b], 0)) - o
        out["pinch"] = (out["thumb"] + out["index"]) / 2
        out["palm"] = (out["middle.1"] * 0.8)
        out["wrist"] = V((0, 0, 0))
        return out


def twist_of(q, axis=1):
    """How far a turn goes round one of its own axes."""
    a = 2 * math.atan2(q[axis + 1], q[0])
    return (a + math.pi) % TAU - math.pi


def elbow_at(start, wrist, a, b, pole, z=None, zk=0.0):
    """Where an elbow goes. z, zk: the height it rests at, and how much that counts against the way it would rather bend."""
    v = wrist - start
    d = max(abs(a - b) + 1e-4, min(a + b - 1e-4, v.length))
    u = v.normalized()
    x = (a * a - b * b + d * d) / (2 * d)
    r = math.sqrt(max(0.0, a * a - x * x))
    e1 = V(pole) - u * V(pole).dot(u)
    e1 = e1.normalized() if e1.length > 1e-6 else u.orthogonal().normalized()
    e2 = u.cross(e1)
    c = start + u * x
    phi = 0.0
    if z is not None and zk > 0 and r > 1e-5:
        A_, B_ = r * e1.z, r * e2.z                          # c.z + A cos + B sin = z
        h = math.hypot(A_, B_)
        k = max(-1.0, min(1.0, (z - c.z) / max(h, 1e-6)))
        mid, half = math.atan2(B_, A_), math.acos(k)
        phi = min((((mid + s * half) + math.pi) % TAU - math.pi for s in (-1, 1)), key=abs) * zk
    return c + (e1 * math.cos(phi) + e2 * math.sin(phi)) * r, start + u * d


# ---------------------------------------------------------------- keys
def write(rig, name, frames, loop=False, note=""):
    """An action from {bone: [basis matrix or None at each frame]}. Every frame is a key; what never moves gets two."""
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    slot = act.slots.new("OBJECT", "rig")
    bag = act.layers.new("clip").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
    for b, ms in frames.items():
        n = len(ms)
        q = np.array([m.to_quaternion() for m in ms])
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        t = np.array([m.translation for m in ms])
        put(bag, f'pose.bones["{b}"].rotation_quaternion', q, b)
        if np.abs(t).max() > 1e-5:
            put(bag, f'pose.bones["{b}"].location', t, b)
    finish(act, len(next(iter(frames.values()))) - 1, loop)
    return act


def put(bag, path, vals, group, start=0):
    vals = np.asarray(vals, float)
    n = len(vals)
    still = np.ptp(vals, axis=0).max() < 1e-6
    t = np.array([start, start + n - 1.0]) if still else np.arange(start, start + n, dtype=float)
    for i in range(vals.shape[1]):
        f = bag.fcurves.new(path, index=i, group_name=group)
        f.keyframe_points.add(len(t))
        co = np.stack([t, vals[[0, -1], i] if still else vals[:, i]], 1)
        f.keyframe_points.foreach_set("co", co.ravel())
        f.keyframe_points.foreach_set("interpolation", np.ones(len(t), int))         # linear: every frame is there
        f.update()


def finish(act, last, loop):
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, last
    act.use_cyclic = loop


def play(rig, act, frame):
    ad = rig.animation_data or rig.animation_data_create()
    if ad.action != act:
        ad.action = None
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.matrix_basis = Matrix.Identity(4)
        ad.action = act
        ad.action_slot = act.slots[0]
    if frame is not None:
        bpy.context.scene.frame_set(int(frame))


# ---------------------------------------------------------------- previews
def coll():
    return rv.coll(COL)


def drop(prefix):
    assert prefix.startswith("v4_act")
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix)]:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0 and d.name.startswith("v4_act"):
            (bpy.data.armatures if isinstance(d, bpy.types.Armature) else bpy.data.meshes).remove(d)


def bring(who, place):
    """A copy of a figure's rig, and its smooth body on that copy, standing at `place` (a matrix)."""
    rig0 = bpy.data.objects[f"v3_{who}_rig"]
    name = f"v4_act_{who}_rig"
    rig = bpy.data.objects.get(name)
    if rig is None:
        rig = rig0.copy()
        rig.data = rig0.data.copy()
        rig.name = rig.data.name = name
        rig.animation_data_clear()
        coll().objects.link(rig)
        rig.hide_viewport = False
        for o in [o for o in bpy.data.objects if o.name == f"v3_{who}" or o.name.startswith(f"v3_{who}_")]:
            if o.type != "MESH":
                continue
            c = o.copy()
            c.name = o.name.replace(f"v3_{who}", f"v4_act_{who}_body")
            coll().objects.link(c)
            c.parent = rig
            c.matrix_parent_inverse = Matrix.Identity(4)
            c.matrix_basis = rig0.matrix_world.inverted() @ o.matrix_world
            c.hide_viewport = False
            for m in c.modifiers:
                if m.type == "ARMATURE":
                    m.object = rig
    rig.parent = None
    rig.matrix_world = place
    bpy.context.view_layer.update()
    return rig


def body(who):
    return [o for o in bpy.data.objects if o.name.startswith(f"v4_act_{who}_body")]


@contextlib.contextmanager
def studio(objs, samples=12):
    """The review studio with nothing but objs in it. Every hidden flag goes back after."""
    import stage_v3 as st3
    hid = {o.name: o.hide_render for o in bpy.data.objects}
    try:
        with st3.studio(samples) as cam:
            on = set(objs)
            for o in bpy.data.objects:
                if o.type in ("MESH", "CURVE", "FONT", "SURFACE", "META", "VOLUME", "CURVES", "GREASEPENCIL"):
                    if o.hide_render != (o not in on):
                        o.hide_render = o not in on
            cam.data.shift_x = cam.data.shift_y = 0
            yield cam
    finally:
        for k, h in hid.items():
            o = bpy.data.objects.get(k)
            if o and o.hide_render != h:
                o.hide_render = h


def look_from(cam, eye, at, fov):
    eye, at = V(eye), V(at)
    cam.data.sensor_fit = "VERTICAL"
    cam.matrix_world = Matrix.Translation(eye) @ (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.data.angle_y = math.radians(fov)


def label(a, text, size=15):
    rv.write(a, text, 6, a.shape[0] - size - 8, size, (0.15, 0.12, 0.1))
    return a


def sheet(rows, path, gap=4, quality=86):
    H, W = [max(a.shape[0] for a in r) for r in rows], max(sum(a.shape[1] + gap for a in r) - gap for r in rows)
    out = np.ones((sum(H) + gap * (len(rows) - 1), W, 3), np.float32)
    y = out.shape[0]
    for r, h in zip(rows, H):
        y -= h
        x = 0
        for a in r:
            out[y:y + a.shape[0], x:x + a.shape[1]] = a[..., :3]
            x += a.shape[1] + gap
        y -= gap
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rv.save(out, path, quality)
