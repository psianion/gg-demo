"""Posing the smooth figures: the hands, the faces, and a clip put on a figure without touching the clip."""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

V = Vector
FINGERS = ("index", "middle", "ring", "little")

# degrees toward the palm at each joint; close: how much of the fingers' spread is taken out; thumb: bend at the three
# joints, then across the palm (the first joint swings the whole thumb under the fingers)
GRIPS = dict(
    open=dict(f=(0, 0, 0), more=(0, 0, 0, 0), close=0.0, t=(0, 0, 0), across=0),
    relaxed=dict(f=(14, 24, 14), more=(0, 5, 10, 15), close=0.45, t=(4, 10, 14), across=10),
    hold=dict(f=(62, 74, 40), more=(0, 2, 4, 8), close=0.80, t=(16, 26, 34), across=42),
    flat=dict(f=(-4, 8, 10), more=(0, 0, 1, 2), close=0.25, t=(0, 4, 6), across=0),
)


def basis(pb, R):
    """Turn a bone by R given in the armature's own axes at rest."""
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ R @ m).to_quaternion()


def turn(rig, name, axis, deg):
    pb = rig.pose.bones[name]
    basis(pb, Matrix.Rotation(math.radians(deg), 3, V(axis).normalized()))


def grip(rig, kind, sides="lr", fans=(-11, -3, 5.5, 15), **kw):
    """A hand's shape. Every finger bends about the line across it, in its own plane."""
    g = dict(GRIPS[kind] if isinstance(kind, str) else kind, **kw)
    for s in sides:
        sg = 1 if s == "l" else -1
        for i, n in enumerate(FINGERS):
            for k in range(3):
                pb = rig.pose.bones[f"{n}.{k + 1}.{s}"]
                m = pb.bone.matrix_local.to_3x3()
                along, up = m @ V((0, 1, 0)), m @ V((0, 0, 1))
                a = g["f"][k] + g["more"][i] * (0.5 if k == 2 else 1)
                R = Matrix.Rotation(math.radians(a), 3, up.cross(along))
                if k == 0:
                    R = R @ Matrix.Rotation(math.radians(-fans[i] * g["close"] * sg), 3, up)
                basis(pb, R)
        for k in range(3):
            pb = rig.pose.bones[f"thumb.{k + 1}.{s}"]
            m = pb.bone.matrix_local.to_3x3()
            along, up = m @ V((0, 1, 0)), m @ V((0, 0, 1))
            R = Matrix.Rotation(math.radians(g["t"][k]), 3, up.cross(along))
            if k == 0:
                R = Matrix.Rotation(math.radians(g["across"] * sg), 3, V((1, -0.12 * sg, 0.10 * sg))) @ R
            basis(pb, R)


def aim(rig, names, ways, H, mirrored):
    """Point a chain of bones along ways given in the hand's own axes at rest (rows of H), each bone keeping its roll as
    nearly as it can."""
    done = Matrix.Identity(3)
    for n, w in zip(names, ways):
        d = V((0, 0, 0))
        for i in range(3):
            d += V(H[i]) * w[i]
        if mirrored:
            d.x = -d.x
        pb = rig.pose.bones[n]
        q = (pb.bone.matrix_local.to_3x3() @ V((0, 1, 0))).rotation_difference(d.normalized()).to_matrix()
        basis(pb, done.inverted() @ q)
        done = q


def face(rig, blink=0.0, brow=0.0, jaw=0.0, look=(0, 0), squint=0.0, shut=60, axis=(1, 0, 0)):
    """blink 0 to 1; brow up or down in degrees; jaw open in degrees; look (left, up) in degrees."""
    for s, sg in (("l", 1), ("r", -1)):
        a = (axis[0], axis[1] * sg, axis[2] * sg)                 # the line from corner to corner of the eye
        turn(rig, "lid." + s, a, shut * blink)
        turn(rig, "lid_low." + s, a, -10 * squint - 3 * blink)
        turn(rig, "brow." + s, (0, 1, 0), -brow * sg * 0.6)
        pb = rig.pose.bones["brow." + s]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ V((0, 0, 0.0009 * brow - 0.0012 * blink))
        pb = rig.pose.bones["eye." + s]
        basis(pb, (Quaternion((0, 0, 1), math.radians(look[0])) @ Quaternion((1, 0, 0), math.radians(-look[1]))).to_matrix())
    turn(rig, "jaw", (1, 0, 0), jaw)


def rest(*rigs):
    for r in rigs:
        if r.animation_data:
            r.animation_data.action = None
        for pb in r.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)


def clip(rig, name, slot):
    act = next(a for a in bpy.data.actions if a.get("from") == slot and a.name.split(".")[0] == name)
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]


def strike(rigs, name, slot, frame):
    """The pose a clip has at a frame, kept on the rigs; the clip itself is let go again."""
    s = bpy.context.scene
    was = s.frame_current
    for r in rigs:
        rest(r)
        clip(r, name, slot)
    s.frame_set(int(frame))
    bpy.context.view_layer.update()
    for r in rigs:
        m = {pb.name: pb.matrix_basis.copy() for pb in r.pose.bones}
        r.animation_data.action = None
        for pb in r.pose.bones:
            pb.matrix_basis = m[pb.name]
    s.frame_set(was)
    bpy.context.view_layer.update()
