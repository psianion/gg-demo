"""Motion for the miniature goblin: secondary bones, six hero clips, and the files other scenes and the site load.

    blender -b --factory-startup --python goblin_anim.py -- build              out/lib/goblin_mini.blend, out/kit/goblin__mini.glb, manifest
    blender -b --factory-startup --python goblin_anim.py -- strip <out.png> [samples] [clips]   every 4th frame, for judging from stills
    blender -b --factory-startup --python goblin_anim.py -- reel <out.mp4> [samples]            the six clips back to back

The hero clips are not stock: each is written as eased curves for a handful of controls (hips, chest, head, hand and
foot targets) and solved to the rig at every frame, so feet stay planted and joints lead and follow each other. On
top of that the loose parts (ears, scarf tail, thrown-back hood, pouches, rope, mallet, sash) swing on damped
springs driven by the body, baked to keys. The 76 pack clips stay in the file as a fallback library.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import camp  # noqa: E402
import goblin_mini as gm  # noqa: E402
import kit  # noqa: E402
import world_assets as wa  # noqa: E402

FPS = 24
KIT = os.path.join(kit.OUT, "kit")
TAU = math.tau


# ---------------------------------------------------------------- curve helpers
def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    if isinstance(a, (int, float)):
        return a + (b - a) * u
    if isinstance(a, Vector):
        return a.lerp(b, u)
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def K(t, pts):
    """Hand-key style: hold the first and last values, ease in and out of every key between."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return lerp(v0, v1, smooth((t - t0) / (t1 - t0)))
    return pts[-1][1]


def bell(t, centre, half):
    return smooth(1 - abs(t - centre) / half)


def settle(t, start, length, a=0.0, b=1.0):
    """From a to b with one overshoot and a settle, the way weight arrives."""
    u = (t - start) / length
    if u <= 0:
        return a
    return a + (b - a) * (1 - math.exp(-5.5 * u) * math.cos(8.5 * u))


# ---------------------------------------------------------------- the solver
def rot(pitch=0.0, roll=0.0, yaw=0.0):
    """Pitch bows forward (toward -Y), roll leans to the figure's left (+X), yaw turns to its left."""
    return Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X")


def turned(m0, pitch=0.0, roll=0.0, yaw=0.0):
    h = m0.translation.copy()
    return Matrix.Translation(h) @ rot(pitch, roll, yaw) @ Matrix.Translation(-h) @ m0


def aimed(m0, along, twist=0.0):
    """Swing a bone to point along a direction with the least twist, then twist it about its own length."""
    h = m0.translation.copy()
    q = (m0.to_3x3() @ Vector((0, 1, 0))).normalized().rotation_difference(Vector(along).normalized())
    m = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m0
    return m @ Matrix.Rotation(math.radians(twist), 4, "Y") if twist else m


def two_bone(start, target, a, b, pole):
    v = target - start
    d = max(abs(a - b) + 1e-3, min(a + b - 1e-3, v.length))
    u = v.normalized()
    x = (a * a - b * b + d * d) / (2 * d)
    h = math.sqrt(max(0.0, a * a - x * x))
    p = pole - u * pole.dot(u)
    p = p.normalized() if p.length > 1e-5 else Vector((0, 1, 0))
    return start + u * x + p * h, start + u * d


BRIM_DROP = 32.0                    # degrees the hood's brim turns down over his eyes at brim = 1 (goblin_lp's hood_brim bone)
EAR_PIN = (42.0, 7.0)               # degrees his ears sweep back and droop at ears = 1
CHEEK_PUFF = (0.30, 0.10, 0.16)     # how much wider, taller and further forward his cheeks swell at cheeks = 1 (goblin_lp's cheeks bone)


class Body:
    """Rest data of the rig and the solve from a few controls to a matrix for every body bone."""

    def __init__(self, rig):
        self.rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
        self.length = {b.name: b.length for b in rig.data.bones}
        r = self.rest
        self.arm = {s: ((r[f"lowerarm.{s}"].translation - r[f"upperarm.{s}"].translation).length,
                        (r[f"wrist.{s}"].translation - r[f"lowerarm.{s}"].translation).length) for s in "lr"}
        self.leg = {s: ((r[f"lowerleg.{s}"].translation - r[f"upperleg.{s}"].translation).length,
                        (r[f"foot.{s}"].translation - r[f"lowerleg.{s}"].translation).length) for s in "lr"}
        self.shoulder = {s: r[f"upperarm.{s}"].translation.copy() for s in "lr"}
        self.ankle = {s: r[f"foot.{s}"].translation.copy() for s in "lr"}
        # the ground under the ball of each foot, from its ankle
        self.ball = {s: Vector((r[f"toes.{s}"].translation.x - self.ankle[s].x, r[f"toes.{s}"].translation.y - self.ankle[s].y, -self.ankle[s].z)) for s in "lr"}
        # the hollow of each hand, where a held thing lies (the right hand's from its grip socket, the left its mirror),
        # at rest: from the wrist to it, the way its thumb side points, the way the fingers point, and the thumb
        # side again as the forearm has it
        self.grip = {}
        if "grip.r" in r:
            at, along = r["grip.r"].translation, r["grip.r"].to_3x3() @ Vector((0, 1, 0))
            for s, flip in (("r", 1), ("l", -1)):
                p, d = Vector((at.x * flip, at.y, at.z)), Vector((along.x * flip, along.y, along.z)).normalized()
                self.grip[s] = (p - r[f"wrist.{s}"].translation, d, (r[f"wrist.{s}"].to_3x3() @ Vector((0, 1, 0))).normalized(), r[f"lowerarm.{s}"].to_3x3().inverted() @ d)
        if "hood_brim" in r:        # the brim turns about the line across the head, wherever the head is turned
            self.brim = r["hood_brim"].to_3x3().inverted() @ Vector((1, 0, 0))
        self.near = None            # {side: turn}: while a clip is solved in order (steady), the turn each holding hand had a frame ago

    def inherit(self, pose, bone):
        p = self.parent[bone]
        return pose[p] @ self.rest[p].inverted() @ self.rest[bone]

    def solve(self, c):
        r, pose = self.rest, {"root": self.rest["root"].copy()}
        if c.get("turn"):           # the whole body turned `turn` degrees to his left: the bends after it are his own, not the rig's
            face = Matrix.Rotation(math.radians(c["turn"]), 4, "Z")
            m0 = Matrix.Translation(c["hip"]) @ self.inherit(pose, "hips")
            h = Matrix.Translation(m0.translation)
            pose["hips"] = h @ face @ rot(*c["hip_rot"]) @ h.inverted() @ m0
            for b in ("spine", "chest", "head"):
                m0 = self.inherit(pose, b)
                h = Matrix.Translation(m0.translation)
                pose[b] = h @ face @ rot(*c[b]) @ face.inverted() @ h.inverted() @ m0
        else:
            pose["hips"] = turned(Matrix.Translation(c["hip"]) @ self.inherit(pose, "hips"), *c["hip_rot"])
            for b in ("spine", "chest", "head"):
                pose[b] = turned(self.inherit(pose, b), *c[b])
        if "hood_brim" in r:
            pose["hood_brim"] = self.inherit(pose, "hood_brim") @ Matrix.Rotation(math.radians(BRIM_DROP * c.get("brim", 0.0)), 4, self.brim)
        if "cheeks" in r:           # it only swells: bake() keys its scale
            pose["cheeks"] = self.inherit(pose, "cheeks")
        chest_turn = pose["chest"].to_3x3() @ r["chest"].to_3x3().inverted()
        for s, side in (("l", 1), ("r", -1)):
            arm = c[f"arm_{s}"]
            up0 = self.inherit(pose, f"upperarm.{s}")
            start = up0.translation.copy()
            if "grip" in arm:
                self.hold(pose, s, arm, up0)
            else:
                if arm.get("space", "chest") == "chest":
                    target, pole = start + chest_turn @ arm["off"], chest_turn @ arm["pole"]
                else:
                    target, pole = arm["off"], arm["pole"]
                elbow, wrist = two_bone(start, target, *self.arm[s], pole)
                pose[f"upperarm.{s}"] = aimed(up0, elbow - start)
                pose[f"lowerarm.{s}"] = aimed(self.inherit(pose, f"lowerarm.{s}"), wrist - elbow, arm.get("twist", 0.0) * side)
                hp, hr, hy = arm.get("hand", (0, 0, 0))
                pose[f"wrist.{s}"] = self.inherit(pose, f"wrist.{s}") @ rot(hp, hr, hy * side)
            pose[f"hand.{s}"] = self.inherit(pose, f"hand.{s}")

            foot = c[f"foot_{s}"]
            hip0 = self.inherit(pose, f"upperleg.{s}")
            joint = hip0.translation.copy()
            if "ball" in foot:      # led by the ground under the ball of the foot, so it stays put as the heel lifts
                at = Vector(foot["ball"]) - rot(foot.get("pitch", 0.0), 0.0, foot.get("yaw", 0.0) * side).to_3x3() @ self.ball[s]
            else:
                at = self.ankle[s] + foot["off"]
            knee, ankle = two_bone(joint, at, *self.leg[s], Vector(foot.get("pole", (side * 0.18, -1, 0.05))))
            pose[f"upperleg.{s}"] = aimed(hip0, knee - joint)
            pose[f"lowerleg.{s}"] = aimed(self.inherit(pose, f"lowerleg.{s}"), ankle - knee)
            pose[f"foot.{s}"] = Matrix.Translation(ankle) @ rot(foot.get("pitch", 0.0), 0.0, foot.get("yaw", 0.0) * side) @ r[f"foot.{s}"].to_3x3().to_4x4()
            pose[f"toes.{s}"] = self.inherit(pose, f"toes.{s}") @ rot(-foot.get("toe", 0.0))
            if f"lid.{s}" in r:
                pose[f"lid.{s}"] = turned(self.inherit(pose, f"lid.{s}"), pitch=40 * c.get("blink", 0.0))
        return pose

    def hold(self, pose, s, arm, up0):
        """An arm led by what its hand holds: the hollow of the hand goes to `grip` and the thumb's side of it points
        along `stick`, both in his own space. That leaves the hand free to turn about the stick: it takes the turn
        that lets the fingers run on from the forearm most nearly, the wrist where the arm can reach it. The forearm
        then twists toward the hand as far as it can. `belt` and `bite` (0 to 1) take the hand to the taper where it
        sits in that socket."""
        goal, along = Vector(arm["grip"]), Vector(arm["stick"]).normalized()
        for name in ("belt_loop", "bite"):
            k = arm.get(name.split("_")[0], 0.0)
            if k > 0 and name in self.rest:
                socket = self.inherit(pose, name)
                goal, along = goal.lerp(socket.translation, k), along.lerp(socket.to_3x3() @ Vector((0, 1, 0)), k).normalized()
        off, thumb, fingers, by_forearm = self.grip[s]
        start, pole = up0.translation.copy(), Vector(arm["pole"])
        lay = thumb.rotation_difference(along).to_matrix()

        def turned_by(phi):         # how well a turn about the stick sits, the hand's turn in all, the elbow and the wrist
            turn = Matrix.Rotation(phi, 3, along) @ lay
            want = goal - turn @ off
            elbow, wrist = two_bone(start, want, *self.arm[s], pole)
            return (wrist - elbow).normalized().dot(turn @ fingers) - 4.0 * (want - wrist).length, turn, elbow, wrist

        near = getattr(self, "near", None)
        if "turn" in arm:           # steady() has looked at the whole clip and says
            phi = arm["turn"]
        else:
            phi, step = max((k / 24 * TAU for k in range(24)), key=lambda p: turned_by(p)[0]), TAU / 48
            for _ in range(5):
                phi, step = max((phi - step, phi, phi + step), key=lambda p: turned_by(p)[0]), step / 2
            if near is not None and s in near:
                # mid-clip: the turn it had a frame ago, followed to where that sits best now, and kept unless the
                # best of all sits clearly better. Two turns that sit about as well no longer swap frame by frame
                at, step = near[s], TAU / 48
                for _ in range(12):
                    best = max((at - step, at, at + step), key=lambda p: turned_by(p)[0])
                    if best == at:
                        step /= 2
                    at = best
                if turned_by(phi)[0] < turned_by(at)[0] + STICK:
                    phi = at
        if near is not None:
            near[s] = phi
        _, turn, elbow, wrist = turned_by(phi)
        pose[f"upperarm.{s}"] = aimed(up0, elbow - start)
        fore = aimed(self.inherit(pose, f"lowerarm.{s}"), wrist - elbow)
        want = fore.to_3x3().inverted() @ along
        twist = math.atan2(by_forearm.z * want.x - by_forearm.x * want.z, by_forearm.x * want.x + by_forearm.z * want.z)
        pose[f"lowerarm.{s}"] = fore @ Matrix.Rotation(twist, 4, "Y")
        pose[f"wrist.{s}"] = Matrix.Translation(wrist) @ (turn @ self.rest[f"wrist.{s}"].to_3x3()).to_4x4()

    def basis(self, pose, bone):
        return self.inherit(pose, bone).inverted() @ pose[bone] if self.parent[bone] else self.rest[bone].inverted() @ pose[bone]


def stand():
    """The relaxed stance every clip starts from and returns to."""
    return {
        "squash": (1.0, 1.0), "hip": Vector((0, 0, -0.02)), "hip_rot": (2, 0, 0), "spine": (2, 0, 0), "chest": (4, 0, 0), "head": (-6, 0, 0),
        "arm_l": {"off": Vector((0.13, -0.03, -0.555)), "pole": Vector((0.35, 1, 0.1)), "hand": (0, 0, 0)},
        "arm_r": {"off": Vector((-0.13, -0.03, -0.555)), "pole": Vector((-0.35, 1, 0.1)), "hand": (0, 0, 0)},
        "foot_l": {"off": Vector((0.02, 0, 0)), "yaw": 10.0}, "foot_r": {"off": Vector((-0.02, 0, 0)), "yaw": 10.0},
        "blink": 0.0,
    }


# ---------------------------------------------------------------- the six clips
def idle_alive(t):
    c = stand()
    breath = math.sin(TAU * t / 2.0)
    shift, late = math.sin(TAU * t / 4.0), math.sin(TAU * (t - 0.22) / 4.0)

    def look(x):
        return K(x % 4.0, [(0, 0), (0.6, 0), (1.15, 26), (1.9, 24), (2.55, -18), (3.2, -16), (3.8, 0), (4, 0)])

    c["hip"] = Vector((0.032 * shift, 0.004 * breath, -0.02 - 0.006 * breath - 0.010 * abs(shift)))
    c["hip_rot"] = (2, -3.0 * shift, 0)
    c["spine"] = (2, 1.5 * late, 0.12 * look(t - 0.16))
    c["chest"] = (4 + 1.4 * breath, 2.2 * late, 0.22 * look(t - 0.10))
    nod = K(t, [(0, -6), (0.6, -6), (1.15, -11), (1.9, -10), (2.55, -1), (3.2, -2), (3.8, -6), (4, -6)])
    c["head"] = (nod + 1.5 * bell(t, 0.9, 0.2), 3.0 * late + 5 * bell(t, 2.75, 0.5), 0.66 * look(t))
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"]["off"] = c[f"arm_{s}"]["off"] + Vector((side * 0.008 * breath, 0.012 * late * side, 0.007 * breath))
        c[f"arm_{s}"]["hand"] = (4 * breath, 0, 3 * late)
    c["blink"] = max(bell(t, 0.62, 0.09), bell(t, 2.02, 0.09), bell(t, 2.20, 0.08), bell(t, 3.45, 0.09))
    return c


def greet(t):
    c = stand()
    notice = K(t, [(0, 0), (0.06, 0), (0.24, 1)])
    dip = bell(t, 0.25, 0.13)
    up = settle(t, 0.30, 0.42) * (1 - K(t, [(1.42, 0), (1.86, 1)]))
    env = K(t, [(0.50, 0), (0.64, 1), (1.30, 1), (1.48, 0)])

    def wave(x):
        return math.sin((x - 0.56) * TAU * 2.7)

    land = bell(t, 1.80, 0.16)
    c["hip"] = Vector((-0.022 * up, 0.01 * dip, -0.02 - 0.040 * dip + 0.020 * up + 0.006 * env * abs(wave(t)) - 0.018 * land))
    c["hip_rot"] = (2 + 3 * dip, 2.5 * up, 3 * up)
    c["spine"] = (2 + 3 * dip, -2 * up, 4 * up)
    c["chest"] = (4 + 7 * dip - 6 * up, -5 * up + 1.6 * env * wave(t - 0.04), 7 * up)
    c["head"] = (-6 - 7 * notice + 4 * K(t, [(1.5, 0), (1.9, 1)]), 8 * up + 3 * env * wave(t - 0.09), 20 * notice * (1 - K(t, [(1.5, 0), (1.95, 1)])))
    hang, high = Vector((0.13, -0.03, -0.555)), Vector((0.35, -0.14, 0.40))
    c["arm_l"]["off"] = hang.lerp(high, up) + Vector((0.12 * wave(t), 0.0, -0.025 * abs(wave(t)))) * env
    c["arm_l"]["pole"] = Vector((0.35, 1, 0.1)).lerp(Vector((0.9, 0.4, -0.7)), min(1.0, up))
    c["arm_l"]["twist"] = -80 * min(1.0, up)
    c["arm_l"]["hand"] = (0, 0, 22 * env * wave(t - 0.08))
    c["arm_r"]["off"] = Vector((-0.13 - 0.05 * up, -0.03 + 0.03 * dip, -0.555 + 0.035 * up))
    c["foot_l"]["pitch"] = 9 * up * (1 - land)
    c["foot_l"]["off"] = Vector((0.02, 0, 0.022 * up * (1 - land)))
    c["blink"] = max(bell(t, 0.12, 0.08), bell(t, 1.62, 0.09))
    return c


def _step(p, stride=0.36, lift=0.14):
    """One foot through a walk cycle. p = 0 is heel strike in front. Returns its offset and pitch (toe down positive)."""
    if p < 0.55:
        u = p / 0.55
        y = -stride / 2 + stride * u
        pitch = lerp(-17, 0, smooth(u / 0.2)) if u < 0.55 else lerp(0, 26, smooth((u - 0.6) / 0.4))
        z = 0.17 * math.sin(math.radians(max(0.0, pitch)))          # the heel peels off round the ball of the foot
    else:
        u = (p - 0.55) / 0.45
        y = stride / 2 - stride * smooth(u)
        pitch = lerp(26, -17, smooth(u * 1.15)) + 12 * math.sin(math.pi * u)
        z = lift * math.sin(math.pi * u) ** 0.8 + 0.075 * (1 - u) ** 2
    return Vector((0, y, z)), pitch


def walk(t):
    c = stand()
    f = t % 1.0
    a = TAU * f
    c["hip"] = Vector((0.030 * math.sin(a - 0.15), 0, -0.032 - 0.024 * math.cos(2 * (a - TAU * 0.10))))
    c["hip_rot"] = (4, -3.5 * math.sin(a), -9 * math.cos(a))
    c["spine"] = (3, 1.5 * math.sin(a - 0.3), 5 * math.cos(a - 0.2))
    c["chest"] = (6, 3.0 * math.sin(a - 0.5), 9 * math.cos(a - 0.35))
    c["head"] = (-7 + 2.2 * math.sin(2 * (a - 1.6)), -1.5 * math.sin(a - 0.8), -4 * math.cos(a - 0.5))
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        off, pitch = _step((f + lead) % 1.0)
        c[f"foot_{s}"] = {"off": Vector((side * 0.02, 0, 0)) + off, "pitch": pitch, "yaw": 8.0, "toe": 20 * smooth((pitch - 8) / 18)}
        swing = math.cos(a - TAU * (lead + 0.5) - 0.35)              # the arm opposite the leading leg comes forward, a beat late
        fwd = max(0.0, swing)
        c[f"arm_{s}"]["off"] = Vector((side * (0.15 + 0.02 * fwd), -0.03 - 0.17 * swing, -0.55 + 0.07 * fwd * fwd + 0.02 * max(0.0, -swing)))
        c[f"arm_{s}"]["pole"] = Vector((side * 0.4, 1, 0.2 - 0.5 * fwd))
        c[f"arm_{s}"]["hand"] = (12 * math.cos(a - TAU * (lead + 0.5) - 1.0), 0, 0)
    return c


# his hands slide along this line: forward and down, the way the rope runs from them over the island's edge (Beat 1)
ROPE_FROM, ROPE_ALONG = Vector((0.02, -0.26, 1.22)), Vector((0.0, -1.0, -0.42)).normalized()


def haul_rope(t):
    c = stand()
    big = 1.0 if t % 2.0 < 1.0 else 1.3               # the second heave of each pair is the harder one
    f = t % 1.0
    surge = 0.5 + 0.5 * math.sin(TAU * 2 * f - 1.3)

    def grip(p, side):
        if p < 0.6:
            s, up = lerp(0.37, 0.05, smooth(p / 0.6)), 0.0
        else:
            u = (p - 0.6) / 0.4
            s, up = lerp(0.05, 0.37, smooth(u)), 0.08 * math.sin(math.pi * u)
        return ROPE_FROM + ROPE_ALONG * s + Vector((side * 0.025, 0, up))

    lean = 0.035 * surge * big
    c["hip"] = Vector((0.01 * math.sin(TAU * f), 0.17 + lean, -0.20 - 0.02 * surge * big))
    c["hip_rot"] = (-15 - 5 * surge * big, 0, 5 * math.sin(TAU * f - 0.4))
    c["spine"] = (-7 - 3 * surge, 0, 4 * math.sin(TAU * f - 0.7))
    c["chest"] = (-9 - 6 * surge * big, 0, 11 * math.sin(TAU * f - 1.0))
    c["head"] = (26 + 5 * surge, 0, -9 * math.sin(TAU * f - 1.2))
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        p = (f + lead) % 1.0
        c[f"arm_{s}"] = {"off": grip(p, side) + Vector((0, lean, 0)), "pole": Vector((side * 0.7, 0.3, -1.0)), "space": "world",
                         "twist": -60, "hand": (0, 0, 0)}
    c["foot_l"] = {"off": Vector((0.05, -0.24, 0.012)), "pitch": -15 - 3 * surge, "yaw": 6.0, "pole": (0.25, -1, 0.1)}
    c["foot_r"] = {"off": Vector((-0.06, 0.17, 0.045)), "pitch": 20 + 4 * surge, "yaw": 24.0, "toe": 22, "pole": (-0.5, -1, 0.0)}
    c["blink"] = bell(t % 2.0, 1.42, 0.12)
    return c


def pick_up(t):
    c = stand()
    down = K(t, [(0.22, 0), (0.74, 1)]) if t < 1.0 else settle(t, 1.0, 0.55, 1.0, 0.0)
    bend = K(t - 0.07, [(0.22, 0), (0.74, 1)]) if t < 1.07 else settle(t, 1.07, 0.55, 1.0, 0.0)       # the back follows the legs
    reach = settle(t, 0.34, 0.50)
    carry = K(t, [(0.98, 0), (1.46, 1)])
    grab = bell(t, 0.90, 0.12)
    proud = bell(t, 1.85, 0.25)
    c["hip"] = Vector((0, 0.04 * down, -0.02 - 0.40 * down - 0.015 * grab + 0.012 * proud))
    c["hip_rot"] = (2 + 7 * down, 0, -4 * down)
    c["spine"] = (2 + 6 * bend, 0, -3 * bend)
    c["chest"] = (4 + 11 * bend - 5 * proud, 0, -6 * bend)
    eyes_down = K(t, [(0.02, 0), (0.22, 1)]) * (1 - K(t, [(0.5, 0), (0.8, 1)]))
    c["head"] = (-6 + 18 * eyes_down - 20 * bend + 12 * bell(t, 0.86, 0.2) + 13 * carry * (1 - bend) - 8 * proud, 6 * proud, 8 * down - 10 * proud)
    ground, chest_high = Vector((-0.12, -0.46, 0.27)), Vector((-0.07, -0.33, 1.06))
    hang_r, hang_l = Vector((-0.34, -0.10, 0.84)), Vector((0.34, -0.10, 0.84))
    c["arm_r"] = {"off": hang_r.lerp(ground, min(1.0, reach)).lerp(chest_high, carry) + Vector((0, 0, 0.03 * max(0.0, reach - 1))),
                  "pole": Vector((-0.8, 0.6, -0.2)), "space": "world", "twist": -40 * carry, "hand": (10 * grab, 0, 0)}
    knee, meet = Vector((0.27, -0.24, 0.50)), Vector((0.09, -0.33, 1.02))
    c["arm_l"] = {"off": hang_l.lerp(knee, min(1.0, down)).lerp(meet, K(t, [(1.10, 0), (1.56, 1)])), "pole": Vector((0.8, 0.6, -0.2)), "space": "world",
                  "twist": -40 * carry, "hand": (0, 0, 0)}
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"] = {"off": Vector((side * (0.02 + 0.02 * down), 0, 0)), "yaw": 10 + 12 * down, "pole": (side * (0.18 + 0.45 * down), -1, 0.05)}
    c["blink"] = max(bell(t, 0.80, 0.08), bell(t, 1.70, 0.10))
    return c


def cheer(t):
    c = stand()
    off_at, on_at, hop = 0.40, 0.84, 0.30
    u = (t - off_at) / (on_at - off_at)
    air = hop * 4 * u * (1 - u) if 0 < u < 1 else 0.0
    body = K(t, [(0, -0.02), (0.26, -0.20), (0.34, -0.18), (0.42, 0.01), (0.60, 0.02), (0.84, -0.03), (0.94, -0.19), (1.14, 0.0), (1.32, -0.04),
                 (1.60, -0.02), (2, -0.02)])

    def arms(x):
        return K(x, [(0, 0), (0.26, -0.30), (0.34, -0.24), (0.50, 1.10), (0.62, 1.0), (0.86, 0.90), (0.98, 0.50), (1.20, 1.04), (1.40, 0.92),
                     (1.78, 0), (2, 0)])

    lean = K(t, [(0, 4), (0.26, 20), (0.34, 15), (0.50, -11), (0.80, -6), (0.92, 15), (1.14, 0), (1.32, 4), (2, 4)])
    c["squash"] = K(t, [(0, (1, 1)), (0.26, (1.05, 0.93)), (0.42, (0.95, 1.08)), (0.70, (1, 1)), (0.86, (1, 1)), (0.94, (1.07, 0.91)), (1.12, (0.98, 1.03)),
                        (1.40, (1, 1)), (2, (1, 1))])
    c["hip"] = Vector((0, -0.02 * bell(t, 0.3, 0.2), body + air))
    c["hip_rot"] = (2 + 0.35 * (lean - 4), 0, 0)
    c["spine"] = (2 + 0.3 * (lean - 4), 0, 0)
    c["chest"] = (lean, 0, 0)
    c["head"] = (-6 - 0.75 * (K(t - 0.05, [(0, 4), (0.26, 20), (0.34, 15), (0.50, -11), (0.80, -6), (0.92, 15), (1.14, 0), (1.32, 4), (2, 4)]) - 4)
                 - 9 * bell(t, 0.62, 0.22), 4 * bell(t, 1.2, 0.3), 0)
    hang, high, back = Vector((0.13, -0.03, -0.555)), Vector((0.25, -0.07, 0.47)), Vector((0.20, 0.17, -0.47))
    for s, side, late in (("l", 1, 0.0), ("r", -1, 0.035)):
        k = arms(t - late)
        off = hang.lerp(high, k) if k >= 0 else hang.lerp(back, min(1.0, -k * 3.3))
        c[f"arm_{s}"]["off"] = Vector((off.x * side, off.y, off.z))
        c[f"arm_{s}"]["pole"] = Vector((side * 0.35, 1, 0.1)).lerp(Vector((side * 1.0, 0.5, -0.5)), max(0.0, min(1.0, k)))
        c[f"arm_{s}"]["twist"] = -70 * max(0.0, min(1.0, k))
        c[f"arm_{s}"]["hand"] = (max(-30, min(30, (arms(t - late) - arms(t - late - 0.08)) * 70)), 0, 0)         # wrists drag behind the arm
        tuck = 0.07 * math.sin(math.pi * u) if 0 < u < 1 else 0.0
        push = bell(t, off_at - 0.02, 0.07)
        c[f"foot_{s}"] = {"off": Vector((side * (0.02 + 0.03 * bell(t, 0.9, 0.3)), 0, air + tuck + 0.05 * push)),
                          "pitch": 26 * push + (34 * math.sin(math.pi * u) ** 0.6 if 0 < u < 1 else 0.0), "yaw": 10 + 6 * bell(t, 0.92, 0.3),
                          "toe": 18 * push, "pole": (side * (0.18 + 0.25 * bell(t, 0.94, 0.2) + 0.25 * bell(t, 0.28, 0.2)), -1, 0.05)}
    c["blink"] = max(bell(t, 0.28, 0.12), bell(t, 0.96, 0.10))
    return c


LEAP = (6, 16)                      # the frames of `leap` at which his feet leave the ground, and at which they are on it again


def leap(t):
    """A bound, in place: a quick deep crouch with his arms thrown back, a spring off both feet that stretches him out,
    knees drawn up under him at the top with his arms reaching ahead, legs let down for the ground, and a landing that
    squashes him and rocks him forward before he straightens. Whoever plays it carries his root along the arc between
    LEAP's two frames. For ground a scurry would take too long over."""
    c = stand()
    off_at, on_at = LEAP[0] / FPS, LEAP[1] / FPS
    u = (t - off_at) / (on_at - off_at)
    air = 0 < u < 1
    body = K(t, [(0, -0.02), (0.16, -0.25), (0.22, -0.20), (off_at + 0.02, 0.02), (off_at + 0.20, -0.05), (on_at - 0.06, 0.0),
                 (on_at + 0.02, -0.06), (on_at + 0.11, -0.27), (on_at + 0.24, -0.10), (on_at + 0.42, -0.02), (2, -0.02)])
    lean = K(t, [(0, 4), (0.16, 26), (0.22, 22), (off_at + 0.04, 14), (off_at + 0.22, 6), (on_at - 0.04, 2), (on_at + 0.11, 24),
                 (on_at + 0.30, 8), (on_at + 0.46, 4), (2, 4)])

    def arms(x):                    # under 0 they are thrown back; at 1 they reach ahead
        return K(x, [(0, 0), (0.16, -0.32), (0.22, -0.28), (off_at + 0.05, 0.95), (off_at + 0.20, 1.0), (on_at - 0.04, 0.70),
                     (on_at + 0.11, 0.25), (on_at + 0.26, 0.10), (on_at + 0.46, 0), (2, 0)])

    c["squash"] = K(t, [(0, (1, 1)), (0.16, (1.06, 0.92)), (off_at + 0.03, (0.94, 1.10)), (off_at + 0.20, (1, 1)), (on_at - 0.02, (0.97, 1.05)),
                        (on_at + 0.10, (1.09, 0.88)), (on_at + 0.26, (0.985, 1.025)), (on_at + 0.44, (1, 1)), (2, (1, 1))])
    c["hip"] = Vector((0, -0.03 * bell(t, 0.19, 0.14) - 0.04 * bell(t, on_at + 0.12, 0.16), body))
    c["hip_rot"] = (2 + 0.4 * (lean - 4), 0, 0)
    c["spine"] = (2 + 0.3 * (lean - 4), 0, 0)
    c["chest"] = (lean, 0, 0)
    c["head"] = (-6 - 0.6 * (lean - 4) - 6 * bell(t, on_at + 0.02, 0.12), 0, 0)         # his eyes stay on where he is going
    hang, ahead, back = Vector((0.13, -0.03, -0.555)), Vector((0.20, -0.44, 0.06)), Vector((0.20, 0.17, -0.47))
    tuck = math.sin(math.pi * u) ** 0.8 if air else 0.0
    push = bell(t, off_at - 0.02, 0.07)
    for s, side, late in (("l", 1, 0.0), ("r", -1, 0.03)):
        k = arms(t - late)
        off = hang.lerp(ahead, k) if k >= 0 else hang.lerp(back, min(1.0, -k * 3.3))
        c[f"arm_{s}"]["off"] = Vector((off.x * side, off.y, off.z))
        c[f"arm_{s}"]["pole"] = Vector((side * 0.35, 1, 0.1)).lerp(Vector((side * 0.9, 0.6, -0.4)), max(0.0, min(1.0, k)))
        c[f"arm_{s}"]["twist"] = -40 * max(0.0, min(1.0, k))
        c[f"arm_{s}"]["hand"] = (max(-30, min(30, (arms(t - late) - arms(t - late - 0.08)) * 60)), 0, 0)         # wrists drag behind the arm
        # his feet trail as they leave the ground, come up under him, and go out ahead for it again
        reach = K(u, [(0, 0.10), (0.5, 0.0), (1, -0.12)]) if air else 0.0
        c[f"foot_{s}"] = {"off": Vector((side * (0.02 + 0.05 * bell(t, on_at + 0.12, 0.2)), reach, 0.20 * tuck + 0.05 * push)),
                          "pitch": 28 * push + 36 * tuck, "yaw": 10 + 8 * bell(t, on_at + 0.12, 0.25),
                          "toe": 18 * push, "pole": (side * (0.18 + 0.28 * bell(t, on_at + 0.12, 0.2) + 0.25 * bell(t, 0.19, 0.16)), -1, 0.05)}
    c["blink"] = bell(t, on_at + 0.08, 0.09)
    return c


# ---------------------------------------------------------------- Beat 1: docking (blender/dock.py says where and when)
HANG_L, HANG_R = Vector((0.34, -0.10, 0.84)), Vector((-0.34, -0.10, 0.84))     # arms hanging, as a target in his own space


def mixc(a, b, k):
    """Two sets of controls, k of the way from a to b. Both must name the same controls."""
    out = {}
    for key, x in a.items():
        y = b[key]
        out[key] = mixc(x, y, k) if isinstance(x, dict) else (y if k > 0.5 else x) if isinstance(x, str) else lerp(x, y, k)
    return out


def hands_free(c):
    """The controls with both arms as targets in his own space, hanging, and every foot control spelled out."""
    for s, side, hang in (("l", 1, HANG_L), ("r", -1, HANG_R)):
        c[f"arm_{s}"] = {"off": hang.copy(), "pole": Vector((side * 0.8, 0.6, -0.2)), "space": "world", "twist": 0.0, "hand": (0, 0, 0)}
        foot = c[f"foot_{s}"]
        c[f"foot_{s}"] = {"off": foot["off"], "pitch": foot.get("pitch", 0.0), "yaw": foot.get("yaw", 0.0), "toe": foot.get("toe", 0.0),
                          "pole": tuple(foot.get("pole", (side * 0.18, -1, 0.05)))}
    return c


def take_rope(t):
    """Squats to the rope lying at his feet, takes it in both hands and straightens up into the haul."""
    low = hands_free(stand())
    low["hip"] = Vector((0, 0.08, -0.30))
    low["hip_rot"], low["spine"], low["chest"], low["head"] = (12, 0, 0), (10, 0, 0), (18, 0, 0), (8, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        low[f"arm_{s}"]["off"] = Vector((side * 0.07, -0.56, 0.16))
        low[f"arm_{s}"]["pole"] = Vector((side * 0.8, 0.3, -0.6))
        low[f"arm_{s}"]["twist"] = -40.0
        low[f"foot_{s}"]["off"] = Vector((side * 0.05, 0, 0))
        low[f"foot_{s}"]["yaw"] = 18.0
        low[f"foot_{s}"]["pole"] = (side * 0.5, -1, 0.05)
    haul = haul_rope(0.0)
    for s in "lr":
        haul[f"foot_{s}"].setdefault("toe", 0.0)
    start = hands_free(stand())
    c = mixc(start, low, smooth(t / 0.55)) if t < 0.68 else mixc(low, haul, smooth((t - 0.68) / 0.57))
    grab = bell(t, 0.62, 0.08)
    c["head"] = (c["head"][0] + 10 * bell(t, 0.2, 0.2) + 6 * grab, c["head"][1], c["head"][2])
    for s in "lr":
        c[f"arm_{s}"]["hand"] = (12 * grab, 0, 0)
    c["blink"] = bell(t, 0.66, 0.08)
    return c


TIE = Vector((0, -0.64, 1.02))      # where the rope goes round the post, in his own space, as he faces it


def tie_off(t):
    """Facing the post: takes the rope round it twice, hauls the turns tight with a lean back, lets go."""
    c = hands_free(stand())
    reach = K(t, [(0, 0), (0.3, 1), (1.4, 1), (1.55, 0.6), (1.75, 0.6), (2.0, 0)])
    tug = settle(t, 1.42, 0.35) * (1 - K(t, [(1.7, 0), (1.95, 1)]))
    c["hip"] = Vector((0, -0.04 * reach + 0.10 * tug, -0.04 * reach - 0.05 * tug))
    c["hip_rot"] = (2 + 6 * reach - 10 * tug, 0, 0)
    c["chest"] = (4 + 12 * reach - 14 * tug, 0, 0)
    c["head"] = (-6 + 22 * reach - 8 * tug, 0, 0)
    a = TAU * 2 * smooth((t - 0.3) / 1.1)                                   # two turns round the post
    round_ = TIE + Vector((-0.2 * math.sin(a), 0.2 * math.cos(a), -0.06 * a / TAU))
    held = TIE + Vector((0.18, 0.24, -0.08))
    pulled = (Vector((0.16, -0.22, 0.98)), Vector((-0.16, -0.22, 0.98)))
    for s, side, hang, live in (("l", 1, HANG_L, held), ("r", -1, HANG_R, round_)):
        to = live.lerp(pulled[0 if side > 0 else 1], min(1.0, tug))
        c[f"arm_{s}"]["off"] = hang.lerp(to, reach)
        c[f"arm_{s}"]["pole"] = Vector((side * 0.9, 0.4, -0.5))
        c[f"arm_{s}"]["twist"] = -50 * reach
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"]["off"] = Vector((side * 0.04, 0.06 * tug * (1 if side > 0 else -1), 0))
    c["blink"] = max(bell(t, 0.25, 0.08), bell(t, 1.45, 0.1))
    return c


def dust_hands(t):
    """Brushes one palm across the other, twice each way, with a pleased little nod, and lets his arms drop."""
    c = hands_free(stand())
    up = K(t, [(0, 0), (0.18, 1), (0.95, 1), (1.2, 0)])
    rub = math.sin(TAU * 2.2 * max(0.0, t - 0.18)) * K(t, [(0.15, 0), (0.25, 1), (0.85, 1), (0.95, 0)])
    pleased = bell(t, 1.02, 0.18)
    c["hip"] = Vector((0, 0, -0.02 + 0.015 * pleased))
    c["chest"] = (4 + 5 * up - 6 * pleased, 0, 3 * rub)
    c["head"] = (-6 + 16 * up - 14 * pleased, 0, 0)
    for s, side, hang in (("l", 1, HANG_L), ("r", -1, HANG_R)):
        palm = Vector((side * 0.05 + (0.07 * rub if side < 0 else -0.03 * rub), -0.30, 0.96 + (0.02 * rub * side)))
        c[f"arm_{s}"]["off"] = hang.lerp(palm, up)
        c[f"arm_{s}"]["pole"] = Vector((side * 0.9, 0.5, -0.4))
        c[f"arm_{s}"]["twist"] = -70 * up
        c[f"arm_{s}"]["hand"] = (0, 0, side * 25 * up)
    c["blink"] = bell(t, 1.0, 0.1)
    return c


# ---------------------------------------------------------------- Beat 2: light (blender/chips.py says where and when)
# He lights the lantern with the taper from his belt, and blows it out again. These clips lead each hand by the hollow
# of its grip and each foot by the ground under its ball (Body.hold, `ball`), and all name the same controls, so any
# two of them blend (mixc). Lengths are in the rig's own units unless they say metres.
#
# They are staged for the dock camera, which looks along the island's +Y from its near edge, low and level. He climbs
# the lantern post on its free side, the island's +X (the seat log lies against its other side and the chest stands
# behind it), so the camera has him in profile on the way up. At the top he swings out in front of the post onto the
# camera's side of the lantern's arm, his back to it and an elbow hooked back over it, and reaches out along it to the
# lantern: the camera has him three-quarter, the taper and the wick between him and the sky. He slides down the same
# side and drops off it toward the camera, where he stands in profile to the lantern.
M = 1 / wa.GOBLIN_SCALE                                 # the rig's units to a metre
TAPER_TIP = wa.TAPER["tip"] * M                         # along the taper from its grip to the top of the wax
TAPER_FLAME = (wa.TAPER["flame"] + 0.05) * M            # and to the middle of its flame
LOOK = (Vector((-0.26, -0.52, 1.02)), Vector((0.10, -0.15, 1.0)))       # the taper held up to be looked over: grip, and the way it points
SHIELD = (Vector((-0.24, -0.50, 0.72)), Vector((0.05, -0.50, 0.866)))   # and carried lit: low and tipped forward, the flame clear of his nose
FIRE = 1.00 * M                                         # the middle of the fire in front of him as he dips the taper: his toes short of its stones
DIP = Vector((0.0, -FIRE + 0.22, 0.80))                 # where the wick goes: into the near flames, 0.4 m up
POST_YAW = -90.0                                        # his turn while he is on the post (chips.py): facing the island's -X, from its +X side
POST_OFF = 0.42                                         # metres from the post's middle to his root while he is on it
POST = POST_OFF * M
CLIMB_RISE = 2 * (wa.PEGS[1][0] - wa.PEGS[0][0])        # metres his root goes up in one loop of the climb: two pegs
MOUNT_T, TOP_T = 0.35, 2.32                             # the climb is played from this second of itself to this one: from the lowest peg to the top one
MOUNT_FROM = Vector((0.12, 0.18, 0))                    # where he stands at the foot of the post: back from his place on it, toward the camera
DROP = 0.36                                             # metres above the post's foot where the slide ends and he lets go
LAND_AT = 7                                             # the frame of `land` at which his feet meet the ground
HANDS, FEET = (0.30, 0.90), (0.31, 0.58)                # the part of a climb loop a hand is on its peg, and a foot
ARM = Vector((camp.FIRE[0] - wa.LANTERN_AT[0], camp.FIRE[1] - wa.LANTERN_AT[1], 0)).normalized()     # the way the lantern's arm points, island axes
CAM_SIDE = Vector((-ARM.y, ARM.x, 0))                   # square to the arm, on the dock camera's side of it
LANTERN = (0.782, 1.982)                                # metres: the middle of the lantern's pane, out along the arm and up (world_assets.lantern)
PANE = 0.109                                            # half the pane's width, metres
BEAM = 2.50                                             # the arm's middle where he hooks his elbow over it, metres above the post's foot
HOOK = 0.24                                             # how far out along the arm that is
HANG = (0.31, 0.16)                                     # where he hangs at the top: out along the arm, and off it toward the camera, metres
STEP_BACK = 0.20                                        # the step back he takes in fix_hood; he stands there after it
LAND_SPOT = Vector((0.48, -0.48))                       # metres from the post's middle where he drops to: toward the camera, clear of the lowest peg


def ready():
    """The stand, with the limbs led the way this beat leads them: the starting point of each of its clips."""
    c = stand()
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"grip": Vector((side * 0.29, -0.09, 0.55)), "stick": Vector((0, -1, 0)), "pole": Vector((side * 0.8, 0.6, -0.2)), "belt": 0.0, "bite": 0.0}
        c[f"foot_{s}"] = {"ball": Vector((side * 0.211, -0.094, 0.0)), "pitch": 0.0, "yaw": 10.0, "toe": 0.0, "pole": (side * 0.18, -1, 0.05)}
    c.update(brim=0.0, ears=0.0, cheeks=0.0, turn=0.0)
    return c


def moved(c, by):
    """The same pose somewhere else in his own space."""
    c["hip"] = c["hip"] + by
    for s in "lr":
        c[f"arm_{s}"]["grip"] = c[f"arm_{s}"]["grip"] + by
        c[f"foot_{s}"]["ball"] = c[f"foot_{s}"]["ball"] + by
    return c


def spin(v, deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z") @ Vector(v)


def heading_of(v):
    """The turn (degrees, to his left) that has him face along v in his own space."""
    return math.degrees(math.atan2(v.x, -v.y))


def own(v):
    """An offset in the island's axes, metres, as he has it while he is on the post (turned POST_YAW): rig units."""
    a = math.radians(-POST_YAW)
    return Vector((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2] if len(v) > 2 else 0.0)) * M


def on_post(out, up, h, side=0.0):
    """A point of the lantern post in his own space while he is on it: `out` metres from its middle along the arm,
    `side` metres off the arm toward the dock camera, `up` metres above its foot; his root h metres above its foot."""
    return Vector((0, -POST, (up - h) * M)) + own(ARM * out + CAM_SIDE * side)


def peg(i, h, part):
    """Peg i of the post (world_assets.PEGS) in his own space, `part` of the way out along it."""
    height, side = wa.PEGS[i]
    return Vector((0, -POST, (height + wa.PEG_RISE * part - h) * M)) + own(wa.peg_way(side) * (wa.PEG_REACH * part))


def taper_up(c, grip, stick, cup=0.0):
    """The taper in his right hand, its grip there and pointing that way; with `cup`, his left hand curled round its flame."""
    stick = Vector(stick).normalized()
    c["arm_r"].update(grip=Vector(grip), stick=stick, pole=Vector((-0.5, 0.5, -1.0)))
    if cup:
        left = c["arm_l"]
        left.update(grip=left["grip"].lerp(Vector(grip) + stick * TAPER_FLAME + Vector((0.13, -0.06, -0.02)), cup),
                    stick=left["stick"].lerp(Vector((-0.3, 0, 1)).normalized(), cup), pole=Vector((0.9, 0.3, -0.6)))
    return c


def shielding():
    """Standing hunched over the lit taper, his left hand round its flame, his eyes on it."""
    c = taper_up(ready(), *SHIELD, cup=1.0)
    c["hip"] = Vector((0, -0.02, -0.04))
    c["hip_rot"], c["spine"], c["chest"], c["head"] = (6, 0, 0), (7, 0, 0), (14, 0, -6), (14, 0, -8)
    return c


def draw_taper(t):
    """A reach back to the belt behind his right hip, a pull that brings the taper up out of its loop and round to the
    front, and a turn of the wrist as he holds it up and looks it over."""
    c = ready()
    reach = K(t, [(0, 0), (0.25, 1), (0.34, 1), (0.52, 0)])            # his hand at the belt: round the taper by frame 7
    pull = K(t, [(0.30, 0), (0.56, 1)])                             # drawn up and out, and round to the front
    turn = math.sin(TAU * smooth((t - 0.56) / 0.36)) * K(t, [(0.54, 0), (0.62, 1), (0.86, 1), (0.95, 0)])     # one turn of the wrist, there and back
    grip, stick = LOOK
    arm = c["arm_r"]
    arm["grip"] = arm["grip"].lerp(grip, pull) + Vector((-0.26, 0.10, 0.30)) * bell(t, 0.43, 0.15)
    arm["stick"] = (arm["stick"].lerp(stick.normalized(), pull) + Vector((0.55, 0, 0)) * turn).normalized()
    arm["pole"] = arm["pole"].lerp(Vector((-0.5, 0.5, -1.0)), pull)
    arm["belt"] = reach
    tug = bell(t, 0.36, 0.08)                                       # the tug that frees it
    c["hip"] = Vector((0.02 * reach, 0, -0.02 - 0.02 * reach - 0.015 * tug))
    c["hip_rot"] = (2, 2 * tug, -8 * reach + 3 * pull)
    c["spine"] = (2, 0, -8 * reach + 2 * pull)
    c["chest"] = (4 - 4 * reach + 3 * pull, -4 * reach, -18 * reach - 3 * pull + 4 * tug)
    c["head"] = (-6 + 12 * reach + 8 * pull - 3 * turn, 6 * turn, -30 * reach - 12 * pull + 8 * turn)
    c["arm_l"]["grip"] = c["arm_l"]["grip"] + Vector((0.05, -0.10, 0.04)) * reach      # the other arm comes forward to balance
    c["blink"] = max(bell(t, 0.30, 0.07), bell(t, 0.80, 0.07))
    return c


def dip_taper(t):
    """Squats at the fire and holds the taper's tip in the flames; it catches at frame 16, he starts back, and rises
    hunched over it with his other hand round the flame."""
    held = taper_up(ready(), *LOOK)
    held["chest"], held["head"] = (7, 0, -3), (2, 0, -12)          # as draw_taper leaves him
    low = ready()
    low["hip"], low["hip_rot"], low["spine"], low["chest"], low["head"] = Vector((0, -0.06, -0.30)), (18, 0, 0), (14, 0, 0), (24, 0, -4), (4, 0, 2)
    into = Vector((0.05, -0.92, -0.38)).normalized()                # down into the flames from a hand held above them
    low["arm_r"].update(grip=DIP - into * TAPER_TIP, stick=into, pole=Vector((-0.8, 0.3, -0.6)))
    low["arm_l"].update(grip=Vector((0.30, -0.34, 0.50)), pole=Vector((0.9, 0.3, -0.3)))             # the other hand on his knee
    for s, side in (("l", 1), ("r", -1)):
        low[f"foot_{s}"].update(ball=Vector((side * 0.25, -0.094, 0.0)), yaw=18.0, pole=(side * 0.5, -1, 0.05))
    caught = 16 / FPS
    c = mixc(held, low, smooth(t / 0.38)) if t < caught + 0.04 else mixc(low, shielding(), smooth((t - caught - 0.04) / 0.52))
    wait = K(t, [(0.36, 0), (0.44, 1), (caught - 0.02, 1), (caught + 0.04, 0)])
    flare = bell(t, caught + 0.03, 0.08)                            # it catches: his hand and head start back
    c["arm_r"]["grip"] = c["arm_r"]["grip"] + Vector((0.012 * math.sin(TAU * 3.1 * t), 0, 0.010 * math.sin(TAU * 2.3 * t))) * wait + Vector((0, 0.12, 0.08)) * flare
    c["head"] = (c["head"][0] - 14 * flare, c["head"][1], c["head"][2])
    c["chest"] = (c["chest"][0] - 7 * flare, c["chest"][1], c["chest"][2])
    c["ears"] = -0.4 * flare
    c["blink"] = max(bell(t, caught + 0.02, 0.07), bell(t, 1.05, 0.08))
    return c


SHIELD_STRIDE, SHIELD_LOOP = 0.46, 18       # a brisk careful walk: a longer stride than the walk's 0.36, a loop of 18 frames
SHIELD_SPEED = SHIELD_STRIDE / 0.55 / M / (SHIELD_LOOP / FPS)       # metres a second


def walk_shield(t):
    """A walk, careful and a little hurried: hunched over the lit taper with his left hand cupped round the flame and his
    eyes on it. His hands ride level while the body steps under them."""
    c = shielding()
    f = (t * FPS / SHIELD_LOOP) % 1.0
    a = TAU * f
    c["hip"] = Vector((0.028 * math.sin(a - 0.15), -0.03, -0.06 - 0.022 * math.cos(2 * (a - TAU * 0.10))))
    c["hip_rot"] = (8, -3.5 * math.sin(a), -9 * math.cos(a))
    c["spine"] = (7, 1.5 * math.sin(a - 0.3), 5 * math.cos(a - 0.2))
    c["chest"] = (14, 2.0 * math.sin(a - 0.5), -6 + 7 * math.cos(a - 0.35))
    c["head"] = (14 + 2.0 * math.sin(2 * (a - 1.6)), -1.2 * math.sin(a - 0.8), -8 - 5 * math.cos(a - 0.5))
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        off, pitch = _step((f + lead) % 1.0, stride=SHIELD_STRIDE, lift=0.12)
        c[f"foot_{s}"] = {"off": Vector((side * 0.02, 0, 0)) + off, "pitch": pitch, "yaw": 8.0, "toe": 20 * smooth((pitch - 8) / 18)}
        c[f"arm_{s}"]["grip"] = c[f"arm_{s}"]["grip"] + Vector((0.010 * math.sin(a - 0.15), 0, -0.010 * math.cos(2 * (a - TAU * 0.10))))
    c["blink"] = bell(f, 0.62, 0.07)
    return c


def _rung(q, on, off, first):
    """A hand or a foot through one loop of the climb, q = 0 where its side's loop starts: how many metres above his
    root its peg is while it is on one (`on` to `off`), or where between two pegs it has got to, and how far it is
    lifted clear (0 to 1). Its pegs are 2 apart, and the root rises past them steadily."""
    if on <= q <= off:
        return first - CLIMB_RISE * q, 0.0
    u = ((q - off) % 1.0) / (1.0 - (off - on))
    return lerp(first - CLIMB_RISE * off, first - CLIMB_RISE * on, smooth(u)), math.sin(math.pi * u)


def held_at(side, up, h, part):
    """Where a hand or foot holds on at `up` metres above his root: on its side's peg there, or, above the top peg, round
    the post's own corner on that side. Returns the point and the way the hand's stick runs."""
    way = own(wa.peg_way(side)).normalized()
    if h + up > wa.PEGS[-1][0] + 0.1:
        return Vector((0, -POST, 0)) + way * 0.10 * M, Vector((0, 0, 1))
    return Vector((0, -POST, 0)) + way * wa.PEG_REACH * part * M, way


def climb(t):
    """Up the lantern post from its free side, a peg to each hand and foot in turn: the left side's go at the start of a
    loop, the right's half a loop later, each hand letting go of a peg before its foot comes up to it; above the top peg
    his hands take the post itself. One loop is two pegs, and his root is CLIMB_RISE * t metres above the post's foot,
    so what holds a peg stays on it. His eyes go to each peg his hand goes for."""
    p = t % 1.0
    h = CLIMB_RISE * t
    lean = math.cos(TAU * (p - 0.455))                  # 1 with his weight on the left foot, -1 on the right
    c = ready()
    c["hip"] = Vector((0.05 * lean, -0.06, -0.03 * math.cos(2 * TAU * (p - 0.31))))
    c["hip_rot"] = (-6, -4 * lean, 5 * math.cos(TAU * (p - 0.38)))
    c["spine"] = (-2, 0, 0)
    c["chest"] = (-3, 3 * lean, -4 * math.cos(TAU * (p - 0.38)))
    goes = math.cos(TAU * (p - 0.10))                   # 1 as the left hand goes for its next peg, -1 the right
    c["head"] = (-22 - 8 * abs(goes), 0, 18 * goes)
    low = wa.PEGS[0][0]
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        q = (p + lead) % 1.0
        up, clear = _rung(q, *HANDS, low + CLIMB_RISE)
        at, stick = held_at(side, up + wa.PEG_RISE * 0.7, h, 0.70)
        c[f"arm_{s}"].update(grip=at + Vector((0, 0.16 * clear, (up + wa.PEG_RISE * 0.7) * M + 0.10 * clear)), stick=stick, pole=Vector((side * 0.9, 0.5, -0.5)))
        up, clear = _rung(q, *FEET, low)
        push = smooth((q - FEET[0]) / (FEET[1] - FEET[0])) if FEET[0] <= q <= FEET[1] else 0.0
        at, _ = held_at(side, up, h, 0.60)
        c[f"foot_{s}"].update(ball=at + Vector((0, 0.20 * clear, (up + wa.PEG_R) * M + 0.02 * clear)), pitch=-8 + 40 * push + 25 * clear, yaw=14.0, pole=(side * 0.9, -0.7, 0.25))
    c["blink"] = bell(p, 0.7, 0.08)
    return c


def mount(t):
    """At the foot of the post: puts the taper between his teeth (frame 8), takes hold of a peg with each hand, gets his
    left foot up on the lowest and pulls himself onto the post, into the climb at MOUNT_T. His root is where the climb
    has it then, on his line beside the post and MOUNT_T * CLIMB_RISE metres up; he starts on the ground MOUNT_FROM of it."""
    h = MOUNT_T * CLIMB_RISE
    a = moved(shielding(), MOUNT_FROM + Vector((0, 0, -h * M)))
    on = moved(ready(), MOUNT_FROM * 0.5 + Vector((0, -0.04, -h * M - 0.03)))                  # a hand on a peg each side, eyes up the post
    on["hip_rot"], on["chest"], on["head"] = (4, 0, 0), (6, 0, 0), (-24, 0, 14)
    on["arm_l"].update(grip=peg(2, h, 0.70), stick=own(wa.peg_way(1)).normalized(), pole=Vector((0.9, 0.5, -0.5)))
    on["arm_r"].update(grip=peg(1, h, 0.70), stick=own(wa.peg_way(-1)).normalized(), pole=Vector((-0.9, 0.5, -0.5)))
    foot = moved(ready(), MOUNT_FROM * 0.25 + Vector((-0.02, -0.06, -h * M + 0.10)))           # the left foot up on the lowest peg
    foot["hip_rot"], foot["chest"], foot["head"] = (-2, -4, 0), (0, -4, 0), (-22, 0, 8)
    foot["arm_l"], foot["arm_r"] = dict(on["arm_l"]), dict(on["arm_r"])
    foot["foot_l"].update(ball=peg(0, h, 0.60) + Vector((0, 0, wa.PEG_R * M)), pitch=-8.0, yaw=14.0, pole=(0.9, -0.7, 0.25))
    foot["foot_r"].update(pitch=24.0)
    c = mixc(a, on, smooth((t - 0.12) / 0.34))
    c["arm_r"] = mixc(a["arm_r"], on["arm_r"], smooth((t - 0.36) / 0.22))                      # the right hand has the taper to see to first
    c["arm_r"]["bite"] = K(t, [(0, 0), (0.26, 1), (0.34, 1), (0.50, 0)])
    c["head"] = (c["head"][0] + 12 * bell(t, 0.28, 0.14), c["head"][1], c["head"][2] + 10 * bell(t, 0.28, 0.14))
    c = mixc(c, foot, smooth((t - 0.44) / 0.22))
    c = mixc(c, climb(MOUNT_T), smooth((t - 0.64) / 0.36))
    c["blink"] = bell(t, 0.32, 0.07)
    # chips.py carries his root from where he stood to his place on the post as he gets up onto it (mount_shift), so
    # it never jumps: the pose is kept where it is in the island by moving it the other way
    return moved(c, -(1 - mount_shift(t)) * (MOUNT_FROM + Vector((0, 0, -h * M))))


def mount_shift(t):
    """How far his root has gone from where he stood at the foot of the post to his place on it, t seconds into mount."""
    return smooth((t - 0.04) / 0.86)


def hanging(h, reach=0.0):
    """At the top of the post, out in front of it on the camera's side of the lantern's arm, his back to the arm: his
    left foot on the top peg, his left elbow hooked back over the arm, his right foot dangling. He faces square off the
    arm, toward the camera's right. With `reach` his right hand goes out along the arm with the taper, to the lantern's
    near corner, and he leans after it with his eyes on the wick. Returns the controls and the wick's place."""
    c = ready()
    turn = heading_of(own(CAM_SIDE))
    fwd, left = spin((0, -1, 0), turn), spin((1, 0, 0), turn)
    body = on_post(HANG[0], 0.0, h, HANG[1])
    sole = peg(4, h, 0.70) + Vector((0, 0, wa.PEG_R * M))
    c["turn"] = turn
    c["hip"] = Vector((body.x, body.y, sole.z - 0.12)) + own(ARM * 0.05) * reach
    c["hip_rot"], c["spine"], c["chest"] = (-6 + 4 * reach, 0, -8 * reach), (2 * reach, 0, -6 * reach), (-6 + 10 * reach, -4 * reach, -10 * reach)
    c["head"] = (12 + 30 * reach, 0, -22 - 22 * reach)
    c["foot_l"].update(ball=sole, pitch=0.0, yaw=turn + 18, pole=tuple(spin((0.5, -1, 0.1), turn)))
    c["foot_r"].update(ball=Vector((body.x, body.y, sole.z - 0.46)) - left * 0.20 + fwd * 0.16, pitch=34.0, toe=10.0, yaw=-turn + 4, pole=tuple(spin((-0.3, -1, 0.2), turn)))
    c["arm_l"].update(grip=on_post(HOOK + 0.12, BEAM + 0.09, h), stick=own(ARM).normalized(), pole=Vector((0, 0, 1)) - fwd * 0.8 + left * 0.3)      # the forearm along the top of the arm
    # the wick goes in at the lantern's corner nearest him, low, from just outside it: the taper comes down to it from
    # his hand above and to the right, so the camera sees stick and flame against the sky beside the pane
    wick = on_post(LANTERN[0] - PANE, LANTERN[1] - 0.10, h, PANE) + own((0.05, 0.0, 0.0))
    aim = own(Vector((-0.62, -0.08, -0.78)).normalized()).normalized()
    shoulder = c["hip"] + Vector((0, 0, 1.36)) - left * 0.22        # his right shoulder, near enough: the rest hips are 0.57 up, the shoulders 1.36
    near = shoulder + fwd * 0.30 - left * 0.06 + Vector((0, 0, -0.34))       # the taper held in front of his chest, as he settles
    c["arm_r"].update(grip=near.lerp(wick - aim * TAPER_TIP, reach), stick=Vector((0, 0, 1)).lerp(aim, reach).normalized(),
                      pole=spin((-0.9, 0.2, -0.6), turn))
    return c, wick, aim


def light_lantern(t):
    """At the top of the post, from the climb at TOP_T: he swings out round the post onto the camera's side of the
    lantern's arm, hooks his left elbow back over it and takes the taper from his teeth (frame 15); reaches out along
    the arm to the lantern's corner, the wick catches at frame 33 and he starts back, and grins. Then the taper is
    pinched out between the fingers of his left hand (frame 46) and tucked into his belt (frame 53), and he swings back
    in to the post, onto his line beside it, wrapped round it for the slide."""
    h = TOP_T * CLIMB_RISE
    top = climb(TOP_T)
    hung, wick, aim = hanging(h)
    reached, _, _ = hanging(h, 1.0)
    bit = mixc(hung, hung, 0.0)                                   # taking the taper from his teeth
    bit["arm_r"].update(bite=1.0, pole=spin((-0.9, 0.2, -0.8), hung["turn"]))
    bit["head"] = (24, 0, 16)                                          # eyes down on his hand, not out of the scene
    pinch = mixc(hung, hung, 0.0)                                  # the taper up by his left shoulder, the left hand round over the arm to it
    fwd, left = spin((0, -1, 0), hung["turn"]), spin((1, 0, 0), hung["turn"])
    by = hung["hip"] + Vector((0, 0, 1.30)) + left * 0.22 + fwd * 0.16
    pinch["arm_l"].update(grip=by + Vector((0.0, 0, 0.18)) - fwd * 0.04, stick=-fwd)
    pinch["arm_r"].update(grip=by - Vector((0, 0, TAPER_TIP + 0.04)) - left * 0.04, stick=Vector((0.15, 0, 1)).normalized())
    pinch["head"] = (26, 0, 34)
    tuck = mixc(hung, hung, 0.0)
    tuck["arm_r"].update(belt=1.0)
    tuck["head"] = (36, 0, 14)
    cling = sliding()                                              # back in on his line, wrapped round the post
    one, two, three = 15 / FPS, 33 / FPS, 46 / FPS
    c = mixc(top, hung, smooth(t / 0.55))
    c["arm_r"] = mixc(top["arm_r"], hung["arm_r"], smooth((t - 0.10) / 0.30))
    c = mixc(c, bit, K(t, [(0.36, 0), (one - 0.02, 1), (one + 0.06, 1), (one + 0.22, 0)]))
    c = mixc(c, reached, smooth((t - one - 0.10) / (two - one - 0.20)))
    c = mixc(c, pinch, smooth((t - two - 0.30) / (three - two - 0.32)))
    c = mixc(c, tuck, smooth((t - three - 0.06) / 0.22))
    c = mixc(c, cling, smooth((t - 2.30) / 0.45))
    c["arm_r"]["bite"] = K(t, [(0.36, 0), (one - 0.02, 1), (one + 0.04, 1), (one + 0.22, 0)])
    c["arm_r"]["belt"] = K(t, [(three + 0.10, 0), (53 / FPS, 1), (55 / FPS, 1), (2.42, 0)])
    caught = bell(t, two + 0.07, 0.09)                             # the wick flares: his hand and his head start back
    glad = K(t, [(two + 0.10, 0), (two + 0.20, 1), (two + 0.40, 1), (two + 0.52, 0)])
    c["arm_r"]["grip"] = c["arm_r"]["grip"] - aim * 0.16 * caught + Vector((0, 0, 0.05)) * caught
    c["head"] = (c["head"][0] - 16 * caught - 8 * glad, c["head"][1] + 10 * glad, c["head"][2] + 6 * caught)
    c["chest"] = (c["chest"][0] - 6 * caught, c["chest"][1], c["chest"][2])
    c["hip"] = c["hip"] + Vector((0, 0, 0.04 * glad))
    c["ears"] = 0.5 * caught - 0.6 * glad
    c["blink"] = max(bell(t, two + 0.05, 0.07), bell(t, 0.40, 0.07), bell(t, three + 0.02, 0.06))
    # as he swings round the post's corner, out to the arm and back to his line, his hips keep clear of it
    away = Vector((c["hip"].x, c["hip"].y + POST, 0))
    if away.length < CLEAR * M:
        c["hip"] = c["hip"] + away.normalized() * (CLEAR * M - away.length)
    return c


CLEAR = 0.40                        # metres his hips keep from the post's middle while he swings round it


def sliding():
    """Wrapped round the post on his line beside it: palms on its face toward him, close together, his soles against it
    lower down, knees out round the pegs, looking down past it at the ground."""
    c = ready()
    face = -POST + 0.086 * M + 0.04                     # the post's face toward him
    c["hip"], c["hip_rot"], c["spine"], c["chest"], c["head"] = Vector((0, -0.10, -0.10)), (-10, 0, 0), (4, 0, 0), (10, 0, 12), (18, 0, 34)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"].update(grip=Vector((side * 0.07, face, 1.26 - 0.12 * (side > 0))), stick=Vector((0, 0, 1)), pole=Vector((side * 0.5, 0.7, -0.8)))
        c[f"foot_{s}"].update(ball=Vector((side * 0.10, face + 0.04, 0.32 + 0.08 * (side > 0))), pitch=40.0, yaw=-6.0, pole=(side * 1.0, -0.5, 0.2))
    c.update(ears=-0.35, brim=-0.25)
    return c


def slide_down(t):
    """Holds the pose he slides in, stepped by height: his root comes down his line beside the post from the top of the
    climb to DROP. The first frames settle it."""
    c = mixc(light_lantern(66 / FPS), sliding(), smooth(t / 0.17))
    c["hip"] = c["hip"] + Vector((0, 0, 0.012 * math.sin(TAU * 2 * t)))
    return c


def blind():
    """Standing with the hood's brim down over his eyes, his arms a little out."""
    c = ready()
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"].update(grip=Vector((side * 0.40, -0.13, 0.60)))
    c["brim"] = 1.0
    return c


def land(t):
    """Lets go of the post and drops, landing with a squash at frame LAND_AT; the hood's brim comes down over his eyes a
    beat after his feet do, and he straightens up blind. chips.py brings his root off the post and down to the ground
    over the first LAND_AT frames."""
    fall = ready()
    for s, side in (("l", 1), ("r", -1)):
        fall[f"arm_{s}"].update(grip=Vector((side * 0.62, -0.20, 1.45)), pole=Vector((side * 0.9, 0.5, -0.3)))
        fall[f"foot_{s}"].update(ball=Vector((side * 0.20, -0.06, 0.06)), pitch=24.0)
    fall["head"] = (12, 0, 0)
    fall["ears"] = -0.4
    down = ready()
    down["hip"], down["hip_rot"], down["spine"], down["chest"], down["head"] = Vector((0, 0.07, -0.40)), (5, 0, 0), (4, 0, 0), (7, 0, 0), (-2, 0, 0)
    down["squash"] = (1.10, 0.86)
    for s, side in (("l", 1), ("r", -1)):
        down[f"arm_{s}"].update(grip=Vector((side * 0.56, -0.22, 0.42)), pole=Vector((side * 0.9, 0.5, -0.1)))
        down[f"foot_{s}"].update(ball=Vector((side * 0.27, -0.094, 0.0)), yaw=22.0, pole=(side * 0.6, -1, 0.05))
    hit = LAND_AT / FPS
    c = mixc(sliding(), fall, smooth(t / (hit - 0.04)))
    c = mixc(c, down, K(t, [(hit - 0.03, 0), (hit + 0.11, 1), (hit + 0.21, 0.9), (hit + 0.52, 0)]))
    c = mixc(c, blind(), smooth((t - hit - 0.18) / 0.40))
    c["brim"] = K(t, [(hit + 0.03, lerp(-0.25, 0.0, smooth(t / hit))), (hit + 0.15, 1.2), (hit + 0.26, 0.92), (hit + 0.38, 1.0)])
    c["head"] = (c["head"][0], c["head"][1], c["head"][2] + K(t, [(0.66, 0), (0.76, 14), (0.86, -9), (0.95, 0)]))    # who put the light out
    return c


LOOK_UP = (-4, -10, -32)            # spine, chest and head when he looks up at the lantern: it is ahead of him and above


def fix_hood(t):
    """Blind under the brim: pushes it back with the heel of his right hand, takes a step back with his weight going
    onto the back foot, looks up at the lantern, hands on his hips, one nod, and lets his arms drop. He ends standing
    STEP_BACK behind where he landed. The lantern is straight ahead of him and up."""
    c = blind()
    push = K(t, [(0.14, 0), (0.34, 1), (0.50, 1), (0.78, 0)])                                   # his hand at the brim
    lift = K(t, [(0.34, 0), (0.48, 1)])
    back_r = K(t, [(0.42, 0), (0.70, 1)])                                                       # the right foot steps back, then the left
    back_l = K(t, [(0.62, 0), (0.88, 1)])
    weight = K(t, [(0.44, 0), (0.66, 1), (0.95, 0.4), (1.30, 0.0)])                             # onto the back foot and settling
    up = K(t, [(0.44, 0), (0.80, 1), (1.36, 1), (1.66, 0)])                                     # looking at the lantern
    hips = K(t, [(0.70, 0), (0.94, 1), (1.36, 1), (1.62, 0)])
    nod = bell(t, 1.18, 0.14)
    c["brim"] = K(t, [(0.34, 1.0), (0.46, -0.15), (0.58, 0.0)])
    step = Vector((0, STEP_BACK, 0))
    c["hip"] = Vector((0.03 * (back_r - back_l), 0.02 * up, -0.02 + 0.01 * up)) + step * lerp(back_r, back_l, 0.5) + Vector((0, 0.05, -0.012)) * weight
    c["hip_rot"] = (2 - 3 * up - 3 * weight, 2 * (back_r - back_l), 0)
    c["spine"] = (2 + (LOOK_UP[0] - 2) * up, 0, 0)
    c["chest"] = (4 + (LOOK_UP[1] - 4) * up + 3 * nod, 0, 0)
    c["head"] = (-6 - 8 * lift * (1 - up) + (LOOK_UP[2] + 6) * up + 13 * nod, 0, K(t, [(0, 0), (0.08, 9), (0.17, -6), (0.25, 0)]))
    for s, side, k in (("l", 1, back_l), ("r", -1, back_r)):
        foot = c[f"foot_{s}"]
        lifted = math.sin(math.pi * k)
        foot.update(ball=foot["ball"] + step * k + Vector((0, 0, 0.07 * lifted)), pitch=14 * lifted)
        arm = c[f"arm_{s}"]
        hang = Vector((side * 0.29, -0.09, 0.55)).lerp(arm["grip"], 1 - smooth((t - 1.36) / 0.30)) + step * lerp(back_r, back_l, 0.5)
        arm.update(grip=hang.lerp(Vector((side * 0.37, 0.0, 0.88)) + step, hips), stick=Vector((0, -1, 0)).lerp(Vector((0, -1, 0.5)), hips),
                   pole=arm["pole"].lerp(Vector((side * 1.0, 0.45, 0.0)), hips))
    brow = Vector((-0.10, -0.66, 1.80 + 0.25 * lift))
    arm = c["arm_r"]
    arm.update(grip=arm["grip"].lerp(brow, push), stick=arm["stick"].lerp(Vector((-1, 0, 0.2)), push), pole=arm["pole"].lerp(Vector((-0.8, 0.2, -0.6)), push))
    c["blink"] = max(bell(t, 0.52, 0.07), bell(t, 0.66, 0.07), bell(t, 1.20, 0.08))
    return c


PUFFS = (22, 52)                    # the frames of `blow_out` at which he blows


def blow_out(t):
    """Looks up at the lantern. A wind-up: a breath in, up and back; then a lunge into the first puff (frame 24), ears
    thrown forward and the brim kicked up, and the flame only leans. A look at it, head on one side. A bigger wind-up,
    up on his toes, arms back, ears pinned flat; and the second puff (frame 54) throws his whole body after it, ears and
    brim flying, and the light goes out; he totters, comes down on his heels and settles. The lantern is straight ahead
    of him and up."""
    c = ready()
    one, two = PUFFS[0] / FPS, PUFFS[1] / FPS
    up = K(t, [(0, 0), (0.25, 1), (2.60, 1), (3.0, 0)])
    wind = K(t, [(0.30, 0), (one - 0.10, 1), (one - 0.02, 1), (one + 0.04, 0)])                # drawn in, rocked back
    blow = bell(t, one + 0.05, 0.14)                                                            # the first lunge
    look = bell(t, 1.50, 0.26)                                                                  # still alight: a look at it, head on one side
    big = K(t, [(1.62, 0), (two - 0.14, 1), (two - 0.02, 1), (two + 0.04, 0)])                 # the bigger wind-up
    burst = bell(t, two + 0.07, 0.20)                                                           # the second lunge, bigger and longer
    toes = K(t, [(1.78, 0), (two - 0.16, 1), (two + 0.10, 1), (two + 0.40, 0)])
    totter = math.sin(TAU * 2.6 * (t - two - 0.1)) * K(t, [(two + 0.1, 0), (two + 0.18, 1), (2.62, 0.5), (2.78, 0)])
    heel = 0.17 * math.sin(math.radians(36 * toes))
    c["squash"] = lerp(lerp(lerp((1.0, 1.0), (0.97, 1.04), wind), (0.95, 1.08), big), (1.08, 0.92), burst)
    c["hip"] = Vector((0, 0.06 * wind - 0.10 * blow + 0.09 * big - 0.20 * burst - 0.03 * totter, -0.02 + 0.012 * wind + 0.55 * heel - 0.02 * blow))
    c["hip_rot"] = (2 - 4 * wind + 9 * blow - 6 * big + 14 * burst + 4 * totter, 0, 0)
    c["spine"] = (2 + (LOOK_UP[0] - 2) * up - 3 * wind + 7 * blow - 5 * big + 10 * burst, 0, 0)
    c["chest"] = (4 + (LOOK_UP[1] - 4) * up - 7 * wind + 16 * blow - 10 * big + 24 * burst + 5 * totter, 3 * look, 0)
    c["head"] = (-6 + (LOOK_UP[2] + 6) * up - 5 * wind + 16 * blow - 6 * big + 18 * burst + 4 * math.sin(TAU * 1.5 * (t - 2.62)) * bell(t, 2.80, 0.18),
                 12 * look, 5 * look)
    for s, side in (("l", 1), ("r", -1)):
        arm = c[f"arm_{s}"]
        back = Vector((side * 0.44, 0.24, 0.78))                                                # fists back, elbows out
        flung = Vector((side * 0.50, 0.30, 0.86))
        grip = arm["grip"].lerp(Vector((side * 0.36, 0.06, 0.64)), wind).lerp(back, big).lerp(flung, burst) + Vector((0, -0.10, 0.04)) * blow
        arm.update(grip=grip + Vector((0, 0.10 * totter * side, 0.08 * abs(totter))), pole=arm["pole"].lerp(Vector((side * 1.0, 0.6, 0.1)), max(big, burst)))
        c[f"foot_{s}"].update(pitch=36 * toes, toe=36 * toes)
    # ears: back as he winds up, thrown forward on each puff and springing back; pinned flat for the big one
    c["ears"] = 0.35 * wind - 0.9 * blow + K(t, [(1.70, 0), (two - 0.14, 1), (two, 1), (two + 0.08, -1.0), (two + 0.30, 0.3), (2.70, 0)]) + 0.3 * look
    c["brim"] = -0.35 * blow - 0.6 * burst                                                       # kicked up by each puff
    c["blink"] = max(bell(t, 0.20, 0.07), bell(t, one + 0.04, 0.09), bell(t, 1.44, 0.07), bell(t, two + 0.05, 0.12))
    return c


# ---------------------------------------------------------------- Beat 3: weather (blender/weather_chip.py says where and when)
# He lassoes a passing cloud from the dirt right of the fire, hauls it down over his end of the camp, is rained on,
# shakes it into snow and shoos it off. He stands facing the island's +X with his right side to the dock camera; every
# one of these clips keeps his head turned a little to his right (W_LOOK), so the camera has his face in profile or
# three-quarter and never only the back of his hood. Points are in his own space, rig units, from between his feet;
# weather_chip.py checks them against the staging (weather_look.STAGE, weather.WEATHER).
W_LOOK = -15.0                                          # degrees his head is turned toward the camera, to his right
W_CATCH = Vector((2.69, -3.55, 6.25))                   # the loop puff as he throws at it
W_PARK = Vector((0.0, -0.557, 5.45))                    # where the cord hangs from on the parked cloud's belly
W_GRIPS = (1.67, 1.31)                                  # how high his right and left hands take the cord (it hangs 0.557 ahead of him)
W_COIL = Vector((-0.36, -0.02, 0.80))                   # the coil on his right hip, where the rope bone hangs it
W_AIM = ((W_CATCH - ROPE_FROM).normalized() + (W_PARK - ROPE_FROM).normalized()).normalized()      # the haul's line of the hands: between the two
HAUL_STROKE = (0.53, 0.08)                              # how far along it a hand takes the line, and lets it go
HAUL_SPEED = (HAUL_STROKE[0] - HAUL_STROKE[1]) / (0.6 * 0.5) / M      # metres of line a second: a hand pulls for 0.6 of its half-second turn
THROW = (25, 30)                                        # throw_rope: the frame the loop leaves his hand, and the frame it drops over the puff
SHAKES = (22, 34, 46)                                   # shake_cloud: the frames of the three yanks; the cloud squashes at each
FLAKE = 18                                              # catch_flake: the frame the flake lands on his palm
SLIPS, BELTED = 7, 15                                   # shoo: the frame the loop slips off the cloud, and the frame the rope is back on his belt
W_SHOULDER_R = Vector((-0.212, -0.059, 1.363))


def mixw(a, b, k):
    """Two sets of controls, k of the way from a to b, whichever controls each names: one missing from either is taken
    from the other."""
    out = {}
    for key in set(a) | set(b):
        if key not in a or key not in b:
            out[key] = a[key] if key in a else b[key]
            continue
        x, y = a[key], b[key]
        out[key] = mixw(x, y, k) if isinstance(x, dict) else (y if k > 0.5 else x) if isinstance(x, str) else lerp(x, y, k)
    return out


def haul_cloud(t):
    """haul_rope's hand over hand at twice its pace with longer pulls, the line of his hands aimed up at the cloud
    (W_AIM) instead of down over the island's edge, his head up at it and his body square to the camera."""
    c = haul_rope(2 * t)
    tt = 2 * t
    big, f = (1.0 if tt % 2.0 < 1.0 else 1.3), tt % 1.0
    lean = 0.035 * (0.5 + 0.5 * math.sin(TAU * 2 * f - 1.3)) * big
    out, home = HAUL_STROKE
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        p = (f + lead) % 1.0
        if p < 0.6:
            k, up = lerp(out, home, smooth(p / 0.6)), 0.0
        else:
            u = (p - 0.6) / 0.4
            k, up = lerp(home, out, smooth(u)), 0.08 * math.sin(math.pi * u)
        c[f"arm_{s}"]["off"] = ROPE_FROM + W_AIM * k + Vector((side * 0.025, lean, up))
    for part in ("hip_rot", "spine", "chest"):          # haul_rope's twist, cut down: it turned his chest away half the time
        p, r, y = c[part]
        c[part] = (p, r, 0.3 * y)
    c["head"] = (c["head"][0] - 50, 0, W_LOOK)            # up at the cloud
    c["foot_l"]["off"] = c["foot_l"]["off"] + Vector((0, 0, 0.05))       # the dug-in heel on the turf, not in it
    c["foot_r"]["off"] = c["foot_r"]["off"] + Vector((0, 0, 0.13))       # and the back foot's toes
    return c


def throw_rope(t):
    """Takes the coil off his right hip, swings the loop twice round over his head and throws it up at the cloud
    ahead of him; the loop drops over a puff, the line snaps taut and pulls him onto his toes, and he gets both hands
    on it, leaning back into the haul."""
    c = hands_free(stand())
    to_coil = K(t, [(0.0, 0), (0.25, 1), (0.36, 1), (0.48, 0)])
    up = K(t, [(0.36, 0), (0.52, 1), (0.96, 1), (1.06, 0)])
    ring = K(t, [(0.46, 0), (0.56, 1), (0.92, 1), (1.00, 0)])
    spin = TAU * 2 * max(0.0, min(1.0, (t - 0.50) / 0.48))
    throw = K(t, [(0.94, 0), (THROW[0] / FPS, 1), (1.28, 1), (1.42, 0.4)])
    taut = bell(t, THROW[1] / FPS + 0.03, 0.14)
    step = K(t, [(0.80, 0), (1.04, 1)])
    look = K(t, [(0.0, 0.3), (0.40, 1)])
    over = Vector((-0.12, -0.10, 2.10)) + Vector((math.cos(spin), math.sin(spin), 0)) * 0.20 * ring
    # thrown high and in the camera's plane: thrown into depth, or level with his face, the arm is lost behind his hood
    at = W_SHOULDER_R + Vector((0, -0.40, 0.92)).normalized() * 0.75
    r = HANG_R.lerp(W_COIL, to_coil).lerp(over, up).lerp(at, throw)
    l = HANG_L.lerp(Vector((0.40, 0.05, 1.00)), up).lerp(Vector((0.36, 0.22, 0.90)), throw)
    c["arm_r"].update(off=r, pole=Vector((-0.8, 0.2, -0.4)), twist=-40 * up)
    c["arm_l"].update(off=l, pole=Vector((0.8, 0.5, -0.3)))
    c["hip"] = Vector((0, -0.05 * throw - 0.10 * taut, -0.02 + 0.05 * taut))
    c["hip_rot"] = (2 + 6 * throw + 6 * taut, 0, 0)
    c["spine"] = (2 - 4 * up - 2 * throw, 0, 0)
    c["chest"] = (4 - 8 * up - 6 * throw, 0, -6 * up)   # turned to his right, toward the camera, as the loop goes round
    c["head"] = (-6 - 24 * look - 8 * throw, 0, W_LOOK)
    on_toes = max(0.5 * step, taut)
    c["foot_l"].update(off=Vector((0.04, -0.12 * step, 0.12 * taut)), pitch=20 * taut, toe=20 * taut)
    c["foot_r"].update(off=Vector((-0.06, 0.14 * step, 0.07 * step + 0.12 * taut)), pitch=22 * on_toes, toe=22 * on_toes)
    c["blink"] = max(bell(t, 0.30, 0.07), bell(t, 1.30, 0.08))
    return mixw(c, haul_cloud(0.0), smooth((t - 1.36) / 0.39))


def rain_start(t):
    """A drop lands on his nose: a flinch, a look up with a palm out; another, and he yanks the brim down over his
    eyes with his right hand and hunches, hugging himself with his left arm."""
    c = ready()
    drop = bell(t, 0.12, 0.10)
    look = K(t, [(0.18, 0), (0.40, 1), (0.95, 1), (1.10, 0)])
    palm = K(t, [(0.25, 0), (0.45, 1), (0.85, 1), (0.98, 0)])
    yank = K(t, [(0.90, 0), (1.05, 1)])
    hunch = K(t, [(1.00, 0), (1.35, 1)])
    c["brim"] = K(t, [(0.95, 0.0), (1.08, 1.2), (1.18, 0.95), (1.28, 1.0)])
    c["head"] = (-6 + 10 * drop - 24 * look + 10 * hunch, 0, W_LOOK - 20 * hunch)
    c["chest"], c["spine"] = (4 - 4 * look + 8 * hunch, 0, 0), (2 + 4 * hunch, 0, 0)
    c["hip"] = Vector((0, 0.03 * hunch, -0.02 - 0.04 * hunch))
    brow = Vector((-0.08, -0.66, 1.66)) + Vector((0, 0.0, -0.06)) * hunch
    arm = c["arm_r"]
    arm.update(grip=arm["grip"].lerp(Vector((-0.22, -0.46, 1.20)), palm).lerp(brow, yank),
               stick=arm["stick"].lerp(Vector((-1, 0, 0.1)), max(palm, yank)), pole=arm["pole"].lerp(Vector((-0.8, 0.2, -0.6)), max(palm, yank)))
    arm = c["arm_l"]
    arm.update(grip=arm["grip"].lerp(Vector((0.06, -0.40, 1.02)), hunch), stick=arm["stick"].lerp(Vector((-1, 0, 0)), hunch),
               pole=arm["pole"].lerp(Vector((0.9, 0.3, -0.5)), hunch))
    c["blink"] = max(bell(t, 0.12, 0.08), bell(t, 1.02, 0.08))
    return c


def on_cord(c, k, drop=0.0):
    """Both hands k of the way from where they are to the hanging cord, `drop` lower than W_GRIPS."""
    for (s, side), h in zip((("r", -1), ("l", 1)), W_GRIPS):
        arm = c[f"arm_{s}"]
        arm.update(grip=arm["grip"].lerp(Vector((W_PARK.x, W_PARK.y, h - drop)), k), stick=arm["stick"].lerp(Vector((0, 0, 1)), k),
                   pole=arm["pole"].lerp(Vector((side * 0.8, 0.4, -0.5)), k))
    return c


def shake_cloud(t):
    """Reaches up, takes the cord in both hands and yanks it down hard three times (SHAKES), dipping with each."""
    c = ready()
    c["brim"] = 1.0
    reach = K(t, [(0.0, 0), (0.42, 1)])
    pull = max(bell(t, f / FPS, 0.13) for f in SHAKES)
    on_cord(c, reach, 0.18 * pull)
    c["head"] = (-6 - 20 * reach + 10 * pull, 0, W_LOOK)
    c["chest"], c["spine"] = (4 - 6 * reach + 8 * pull, 0, 0), (2 + 3 * pull, 0, 0)
    c["hip"] = Vector((0, 0.04 * reach, -0.02 - 0.07 * pull))
    c["hip_rot"] = (2 - 4 * reach + 4 * pull, 0, 0)
    c["squash"] = (1 + 0.04 * pull, 1 - 0.05 * pull)
    c["blink"] = bell(t, 2.2, 0.08)
    return c


def catch_flake(t):
    """Lets go of the cord, holds a palm out; a flake lands on it (FLAKE), he peers at it under the brim, shivers and
    hugs himself."""
    c = on_cord(ready(), 1.0)
    let = K(t, [(0.0, 0), (0.25, 1)])
    palm = K(t, [(0.20, 0), (0.55, 1), (1.05, 1), (1.25, 0)])
    peer = K(t, [(0.70, 0), (0.85, 1), (1.05, 1), (1.20, 0)])
    shiver = K(t, [(1.05, 0), (1.15, 1), (1.55, 1), (1.70, 0)]) * math.sin(TAU * 9 * t)
    hug = K(t, [(1.25, 0), (1.60, 1)])
    c["brim"] = K(t, [(0.0, 1.0), (0.5, 0.75), (1.5, 0.75), (1.9, 1.0)])
    for s, side, hang, folded in (("r", -1, Vector((-0.29, -0.09, 0.55)), (Vector((0.12, -0.34, 1.04)), Vector((1, 0, 0)))),
                                  ("l", 1, Vector((0.29, -0.09, 0.55)), (Vector((-0.12, -0.36, 1.14)), Vector((-1, 0, 0))))):
        arm = c[f"arm_{s}"]
        grip, stick = arm["grip"].lerp(hang, let), arm["stick"].lerp(Vector((0, -1, 0)), let)
        if s == "r":
            grip, stick = grip.lerp(Vector((-0.18, -0.46, 1.02)), palm), stick.lerp(Vector((-1, 0, 0.1)), palm)
        arm.update(grip=grip.lerp(folded[0], hug), stick=stick.lerp(folded[1], hug), pole=arm["pole"].lerp(Vector((side * 0.9, 0.2, -0.6)), hug))
    c["head"] = (-6 + 10 * peer, 3 * shiver, W_LOOK - 20 * max(peer, hug))      # looking down, turned further to the camera so the dock camera, above him, still has his face
    c["chest"], c["spine"] = (4 + 8 * hug, 4 * shiver, 0), (2 + 3 * hug, 3 * shiver, 0)
    c["hip"] = Vector((0.02 * shiver, 0, -0.02 - 0.02 * hug))
    c["squash"] = (1 + 0.02 * abs(shiver), 1.0)
    c["blink"] = max(bell(t, FLAKE / FPS + 0.1, 0.07), bell(t, 1.3, 0.08))
    return c


def shoo(t):
    """Out of the hug, a grab at the cord and a sharp tug that slips the loop off the cloud (SLIPS); the rope back on
    his belt (BELTED); then both arms flapped up at the cloud, twice, with a hop between."""
    hugged = catch_flake(CLIPS["catch_flake"][1] / FPS)
    c = ready()
    for s in "lr":
        c[f"arm_{s}"].update({k: hugged[f"arm_{s}"][k] for k in ("grip", "stick", "pole")})
    c["brim"] = 1.0
    let = K(t, [(0.0, 0), (0.20, 1)])
    grab = K(t, [(0.05, 0), (0.18, 1), (0.34, 1), (0.42, 0)])
    tug = bell(t, (SLIPS - 1) / FPS, 0.07)
    stow = K(t, [(0.38, 0), (BELTED / FPS, 1), (0.70, 1), (0.82, 0)])
    arms_up = K(t, [(0.78, 0), (0.92, 1), (1.95, 1), (2.20, 0)])
    flap = max(bell(t, 1.05, 0.20), bell(t, 1.65, 0.20))
    hop = bell(t, 1.36, 0.17)
    crouch = max(bell(t, 1.18, 0.07), bell(t, 1.54, 0.07))
    for s, side in (("l", 1), ("r", -1)):
        arm = c[f"arm_{s}"]
        grip = arm["grip"].lerp(Vector((side * 0.29, -0.09, 0.55)), let)
        stick = arm["stick"].lerp(Vector((0, -1, 0)), let)
        if s == "r":
            grip = grip.lerp(Vector((W_PARK.x, W_PARK.y, W_GRIPS[0] - 0.25 * tug)), grab).lerp(W_COIL + Vector((0.02, -0.08, 0.05)), stow)
            stick = stick.lerp(Vector((0, 0, 1)), grab)
        high, low = Vector((side * 0.34, -0.30, 2.10)), Vector((side * 0.50, -0.12, 1.50))
        arm.update(grip=grip.lerp(low.lerp(high, flap), arms_up), stick=stick.lerp(Vector((0, -0.3, 1)), arms_up),
                   pole=arm["pole"].lerp(Vector((side * 0.9, 0.4, -0.2)), arms_up))
    c["head"] = (-6 + 8 * tug - 26 * arms_up, 0, W_LOOK)
    c["chest"], c["spine"] = (4 + 6 * tug - 8 * arms_up + 6 * flap, 0, 0), (2 - 3 * arms_up, 0, 0)
    c["hip"] = Vector((0, 0, -0.02 - 0.05 * tug + 0.40 * hop - 0.08 * crouch))
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"].update(ball=c[f"foot_{s}"]["ball"] + Vector((0, 0, 0.30 * hop)), pitch=20 * hop, toe=20 * hop)
    c["squash"] = (1 + 0.06 * crouch - 0.03 * hop, 1 - 0.07 * crouch + 0.05 * hop)
    c["blink"] = max(bell(t, 0.28, 0.06), bell(t, 2.3, 0.08))
    return c


# ---------------------------------------------------------------- Beat 4: encounters (blender/encounters_chip.py says where and when)
# He trots to the sack by the table, takes it by its bottom and drags it backward onto the dirt, heaves it up so three
# bundles of bones tumble out of its mouth, flings it aside and hops back as they rise, waves them into line and prods
# the nearest with his foot. Staged for the dock camera with him at yaw 62 to 70 (facing +X, turned toward the camera);
# the sack trails along the island's +X from his hands. Lengths in rig units unless they say metres.
SCURRY_LOOP, SCURRY_STRIDE = 12, 0.50
SCURRY_SPEED = SCURRY_STRIDE / 0.55 / M / (SCURRY_LOOP / FPS)        # metres a second
DRAG_LOOP, DRAG_STRIDE = 18, 0.45
DRAG_SPEED = DRAG_STRIDE / 0.55 / M / (DRAG_LOOP / FPS)
SACK_HELD = Vector((0.0, -0.42, 0.95))       # the sack's bottom between his hands as he drags it, his own space
TIP_LOW = Vector((0.0, -0.48, 0.70))         # his grip shifted down its bottom before the heave
TIP_UP = Vector((0.0, -0.30, 1.80))          # and held up over his head at the tip: 0.15 m ahead, 0.90 m up
TIP_FLUNG = Vector((0.0, -0.45, 1.95))       # where his hands are as the sack leaves them
TIP_SHAKES = (26, 34, 42)                    # frames of tip_sack at which a bundle drops from the mouth
TIP_FLING, TIP_HOP = 46, (48, 60)            # the sack leaves his hands; his hop back (the root moves in these frames)
NUDGE_PROD, NUDGE_HOP = 14, (24, 38)         # his toe at the shin; his hop back
CLAPS = (10, 20)
E_LOOK = -12.0                               # his head turned this far toward the camera (his right)


def _peeled(pitch):
    """How far the ankle rises as the foot rolls onto its ball by `pitch`, so the toes stay on the turf."""
    return 0.17 * math.sin(math.radians(max(0.0, pitch)))


def scurry(t):
    """A quick eager trot, low and bouncy, arms pumping, ears up. A loop, stepped by distance (SCURRY_SPEED)."""
    c = stand()
    f = (t * FPS / SCURRY_LOOP) % 1.0
    a = TAU * f
    c["hip"] = Vector((0.02 * math.sin(a - 0.15), 0.02, -0.07 - 0.035 * math.cos(2 * (a - TAU * 0.10))))
    c["hip_rot"] = (12, -3 * math.sin(a), -7 * math.cos(a))
    c["spine"] = (6, 1.5 * math.sin(a - 0.3), 4 * math.cos(a - 0.2))
    c["chest"] = (8, 3 * math.sin(a - 0.5), 7 * math.cos(a - 0.35))
    c["head"] = (-14 + 3 * math.sin(2 * (a - 1.6)), -1.5 * math.sin(a - 0.8), -4 * math.cos(a - 0.5) + 0.5 * E_LOOK)
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        off, pitch = _step((f + lead) % 1.0, stride=SCURRY_STRIDE, lift=0.18)
        c[f"foot_{s}"] = {"off": Vector((side * 0.03, 0, 0)) + off, "pitch": pitch, "yaw": 8.0, "toe": 20 * smooth((pitch - 8) / 18)}
        swing = math.cos(a - TAU * (lead + 0.5) - 0.35)
        c[f"arm_{s}"] = {"off": Vector((side * 0.17, -0.10 - 0.16 * swing, -0.40 + 0.06 * max(0.0, swing))), "pole": Vector((side * 0.5, 1, -0.4)), "hand": (25, 0, 0)}
    c["ears"] = -0.35
    c["blink"] = bell(f, 0.7, 0.06)
    return c


def drag_sack(t):
    """Walking backward, sat back on his heels, both hands on the sack's bottom, heaving at each step. A loop, stepped by
    distance (DRAG_SPEED). A walk played backward, so the feet keep the walk's contacts with the turf."""
    c = stand()
    f = (t * FPS / DRAG_LOOP) % 1.0
    a = TAU * f
    heave = 0.5 + 0.5 * math.sin(2 * a - 1.0)
    c["hip"] = Vector((0.015 * math.sin(a), 0.14 + 0.02 * heave, -0.12 - 0.02 * heave))
    c["hip_rot"] = (-12 - 3 * heave, 0, 5 * math.sin(a))
    c["spine"] = (-5, 0, 3 * math.sin(a - 0.3))
    c["chest"] = (-6 - 3 * heave, 0, 6 * math.sin(a - 0.4) - 6)
    c["head"] = (14, 0, E_LOOK)
    for s, side, lead in (("l", 1, 0.0), ("r", -1, 0.5)):
        off, pitch = _step((1.0 - f + lead) % 1.0, stride=DRAG_STRIDE, lift=0.10)
        c[f"foot_{s}"] = {"off": Vector((side * 0.04, 0, 0)) + off, "pitch": 0.8 * pitch, "yaw": 10.0, "toe": 16 * smooth((pitch - 8) / 18)}
        c[f"arm_{s}"] = {"off": SACK_HELD + Vector((side * 0.08, 0.02 * heave, 0.03 * math.sin(2 * a))), "pole": Vector((side * 0.7, 0.3, -1.0)),
                         "space": "world", "twist": -50, "hand": (0, 0, 0)}
    c["blink"] = bell(f, 0.6, 0.05)
    return c


def tip_sack(t):
    """Shifts his grip down the sack's bottom, heaves it up over his head so it hangs mouth down, shakes it three times
    (a bundle drops at each of TIP_SHAKES), flings it aside (TIP_FLING) and hops back, startled (TIP_HOP)."""
    c = stand()
    fr = t * FPS
    grip = K(fr, [(0, 0), (8, 1)])
    heave = K(fr, [(8, 0), (20, 1)])
    shake = math.sin(TAU * (fr - 22) / 8) * K(fr, [(20, 0), (23, 1), (42, 1), (45, 0)])
    fling = K(fr, [(44, 0), (48, 1)])
    hop = bell(fr, 54, 6)
    land = bell(fr, 60, 3)
    startle = K(fr, [(46, 0), (51, 1), (58, 1), (64, 0.4)])
    hands = SACK_HELD.lerp(TIP_LOW, grip).lerp(TIP_UP, heave) + Vector((0, 0, 0.10 * shake))
    hands = hands.lerp(TIP_FLUNG, fling)
    for s, side in (("l", 1), ("r", -1)):
        h = (hands + Vector((side * 0.09, 0, 0))).lerp(Vector((side * 0.40, -0.15, 1.75)), startle)
        c[f"arm_{s}"] = {"off": h, "pole": Vector((side * 0.8, 0.4, -0.5)), "space": "world", "twist": -30, "hand": (-20, 0, 0)}
    bend = grip - heave
    c["hip"] = Vector((0, 0.05 - 0.04 * heave + 0.06 * startle, -0.02 - 0.10 * bend + 0.30 * hop - 0.08 * land))
    c["hip_rot"] = (10 * bend - 6 * heave * (1 - fling), 0, 0)
    c["spine"] = (6 * bend - 4 * heave * (1 - fling), 0, 0)
    c["chest"] = (10 * bend - 10 * heave * (1 - fling) + 3 * shake - 6 * startle, 0, -6)
    c["head"] = (8 * grip - 22 * heave * (1 - fling) - 10 * startle, 0, E_LOOK)
    toes = 12 * heave * (1 - fling) + 24 * hop
    for s, side, at in (("l", 1, Vector((0.06, -0.10, 0.0))), ("r", -1, Vector((-0.06, 0.12, 0.0)))):
        c[f"foot_{s}"] = {"off": at + Vector((0, 0.05 * hop, _peeled(toes) + 0.24 * hop)), "pitch": toes, "yaw": 12.0, "toe": toes}
    c["squash"] = (1 + 0.06 * land - 0.03 * hop, 1 - 0.08 * land + 0.05 * hop)
    c["ears"] = 0.6 * startle
    c["blink"] = bell(fr, 50, 2)
    return c


def line_up(t):
    """A hand on his hip, the other arm sweeping out at the three, twice: into line."""
    c = stand()
    fr = t * FPS
    wave = math.sin(TAU * fr / 20)
    up = K(fr, [(0, 0), (6, 1), (34, 1), (40, 0)])
    point = Vector((-0.40 + 0.30 * wave, -0.70, 1.20 + 0.06 * math.cos(TAU * fr / 10)))
    c["arm_r"] = {"off": Vector((-0.34, -0.10, 0.84)).lerp(point, up), "pole": Vector((-0.8, 0.3, -0.4)), "space": "world", "twist": -20, "hand": (-20 * up, 0, 0)}
    c["arm_l"] = {"off": Vector((0.34, -0.10, 0.84)).lerp(Vector((0.32, 0.02, 0.90)), up), "pole": Vector((0.9, 0.6, 0.0)), "space": "world", "twist": 0, "hand": (0, 0, 0)}
    c["hip"] = Vector((0.0, 0.0, -0.02 - 0.02 * abs(wave) * up))
    c["chest"] = (6 * up, 0, -8 + 6 * wave * up)
    c["head"] = (-4 + 4 * math.sin(TAU * fr / 10) * up, 0, E_LOOK + 4 * wave * up)
    for s, side in (("l", 1), ("r", -1)):
        c[f"foot_{s}"] = {"off": Vector((side * 0.04, 0, 0)), "yaw": 14.0}
    c["blink"] = bell(fr, 28, 2)
    return c


def nudge(t):
    """Leans back and reaches out his right foot to prod the nearest one's shin (NUDGE_PROD); it comes apart and he
    hops back (NUDGE_HOP), arms up."""
    c = stand()
    fr = t * FPS
    lift = K(fr, [(4, 0), (12, 1), (18, 1), (22, 0)])
    tap = bell(fr, NUDGE_PROD, 2)
    hop = bell(fr, 31, 7)
    land = bell(fr, 40, 3)
    startle = K(fr, [(16, 0), (22, 1), (40, 1), (48, 0)])
    c["hip"] = Vector((0, 0.10 * lift + 0.08 * startle, -0.03 - 0.03 * lift + 0.30 * hop - 0.08 * land))
    c["hip_rot"] = (-6 * lift - 6 * startle, 0, 0)
    c["chest"] = (-4 * lift - 6 * startle, 0, -4)
    c["head"] = (10 * lift - 12 * startle, 0, E_LOOK)
    for s, side in (("l", 1), ("r", -1)):
        hang, out, up = Vector((side * 0.34, -0.10, 0.84)), Vector((side * 0.55, -0.05, 1.05)), Vector((side * 0.38, -0.20, 1.85))
        c[f"arm_{s}"] = {"off": hang.lerp(out, lift).lerp(up, startle), "pole": Vector((side * 0.8, 0.6, 0.0)), "space": "world", "twist": 0, "hand": (0, 0, 0)}
    air = Vector((0, 0.06, 0.24)) * hop
    c["foot_r"] = {"off": Vector((-0.03, 0, 0)).lerp(Vector((-0.03, -0.66, 0.14)), lift) + Vector((0, -0.04, 0.02)) * tap + air, "pitch": -18 * lift + 24 * hop,
                   "yaw": 6.0, "toe": 24 * hop, "pole": (-0.18, -1, 0.3)}
    c["foot_l"] = {"off": Vector((0.03, 0.06 * lift, 0)) + air, "pitch": 24 * hop, "yaw": 10.0, "toe": 24 * hop}
    c["squash"] = (1 + 0.06 * land - 0.03 * hop, 1 - 0.08 * land + 0.05 * hop)
    c["ears"] = 0.6 * startle
    c["blink"] = bell(fr, 23, 2)
    return c


def clap(t):
    """Two claps in front of his chest (CLAPS): pack up."""
    c = stand()
    fr = t * FPS
    up = K(fr, [(0, 0), (6, 1), (26, 1), (34, 0)])
    meet = max(bell(fr, CLAPS[0], 2.5), bell(fr, CLAPS[1], 2.5))
    for s, side in (("l", 1), ("r", -1)):
        apart, together, hang = Vector((side * 0.26, -0.42, 1.12)), Vector((side * 0.035, -0.46, 1.12)), Vector((side * 0.34, -0.10, 0.84))
        c[f"arm_{s}"] = {"off": hang.lerp(apart.lerp(together, meet), up), "pole": Vector((side * 0.8, 0.5, -0.3)), "space": "world", "twist": -60 * up,
                         "hand": (0, 0, side * 20 * up)}
    c["hip"] = Vector((0, 0, -0.02 - 0.03 * meet))
    c["chest"], c["head"] = (4 + 4 * meet, 0, -4), (-8 - 6 * meet, 0, E_LOOK)
    c["blink"] = 0.8 * meet
    return c


# ---------------------------------------------------------------- Beat 3, the table (table.py): he hears the party and hides
STARTLE_LOOK = 40.0                          # degrees his head snaps round to his left, toward the big tree, at the startle
DIVE_REACH = 1.89                            # rig units his hips travel forward through dive_in (0.95 m): from where he stands into the sack
DIVE_FIRST = 1.30                            # of which this much by the time he is in up to the hips (frame DIVE_IN)
DIVE_HIP_Z = -0.03                           # his hips' height in the sack against their rest, rig units
DIVE_IN, DIVE_KICK, DIVE_TUCK, DIVE_STILL = 20, (20, 40), (40, 50), 50     # in up to the hips; the kicking; legs drawn in; still


def startle(t):
    """He hears them: a jolt off his heels, arms flung up, ears pricked, his head snapped round toward the big tree
    behind his left shoulder; he drops back into a crouch, ready to run."""
    c = stand()
    fr = t * FPS
    jolt = bell(fr, 4, 3)
    hold = K(fr, [(2, 0), (6, 1), (13, 1), (20, 0)])
    land = bell(fr, 9, 2)
    ready = K(fr, [(12, 0), (20, 1)])
    c["hip"] = Vector((0, 0.02 * hold, -0.02 + 0.10 * jolt - 0.05 * land - 0.06 * ready))
    c["hip_rot"] = (2 - 6 * hold + 8 * ready, 0, 0)
    c["spine"] = (2 - 4 * hold + 4 * ready, 0, 0.25 * STARTLE_LOOK * hold)
    c["chest"] = (4 - 8 * hold + 4 * ready, 0, 0.35 * STARTLE_LOOK * hold)
    c["head"] = (-6 - 6 * hold, 0, STARTLE_LOOK * hold)
    for s, side in (("l", 1), ("r", -1)):
        hang, up = Vector((side * 0.13, -0.03, -0.555)), Vector((side * 0.34, -0.06, 0.06))
        c[f"arm_{s}"] = {"off": hang.lerp(up, hold), "pole": Vector((side * 0.6, 1, -0.2)), "hand": (-30 * hold, 0, 0)}
        c[f"foot_{s}"] = {"off": Vector((side * (0.02 + 0.03 * ready), 0, 0.18 * jolt)), "pitch": 20 * jolt, "yaw": 10.0 + 6 * ready, "toe": 20 * jolt}
    c["squash"] = (1 + 0.05 * land, 1 - 0.07 * land + 0.04 * jolt)
    c["ears"] = -0.7 * hold
    c["blink"] = bell(fr, 3, 1.5)
    return c


def dive_in(t):
    """Head first into the sack at his feet: a crouch, a leap that lays him out flat, in to the hips (DIVE_IN), his legs
    kicking out of its mouth (DIVE_KICK), drawn in after him (DIVE_TUCK), then still. Ears pinned all the way in so
    nothing pokes through. In place: his hips travel DIVE_REACH forward; table.py stands him that far from the sack."""
    c = stand()
    fr = t * FPS
    crouch = K(fr, [(0, 0), (6, 1), (9, 0)])
    lay = smooth(K(fr, [(6, 0), (15, 1)]))
    go, deeper = smooth(K(fr, [(7, 0), (DIVE_IN, 1)])), smooth(K(fr, [(DIVE_TUCK[0], 0), (DIVE_TUCK[1], 1)]))
    reach = DIVE_FIRST * go + (DIVE_REACH - DIVE_FIRST) * deeper
    lift = 0.22 * bell(fr, 13, 4)
    hz = -0.12 * crouch + lift + DIVE_HIP_Z * lay
    c["hip"] = Vector((0, -reach, hz))
    c["hip_rot"] = (10 * crouch + 90 * lay, 0, 0)
    c["spine"], c["chest"], c["head"] = (4 * lay, 0, 0), (4 * lay, 0, 0), (-6 - 14 * lay, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        back, over = Vector((side * 0.15, 0.20, -0.45)), Vector((side * 0.10, -0.05, 0.50))
        c[f"arm_{s}"] = {"off": Vector((side * 0.13, -0.03, -0.555)).lerp(back, crouch).lerp(over, lay), "pole": Vector((side * 0.6, 0.6, 0.0)), "hand": (0, 0, 0)}
    hips = Vector((0, -reach, 0.571 + hz))
    kick = K(fr, [(DIVE_KICK[0] - 2, 0), (DIVE_KICK[0] + 2, 1), (DIVE_KICK[1] - 4, 1), (DIVE_KICK[1], 0)])
    trail = smooth(K(fr, [(8, 0), (16, 1)]))
    for s, side, phase in (("l", 1, 0.0), ("r", -1, math.pi)):
        a = TAU * (fr - DIVE_KICK[0]) / 8 + phase
        bend = 0.5 + 0.5 * math.sin(a)
        behind = hips + Vector((side * 0.17, 0.58 - 0.26 * bend * kick, 0.04 + 0.26 * bend * kick))
        tucked = hips + Vector((side * 0.12, 0.30, 0.12))
        target = behind.lerp(tucked, deeper)
        ankle = Vector((side * 0.171, 0.019, 0.145))
        ground = Vector((side * (0.02 + 0.03 * crouch), 0, 0))
        c[f"foot_{s}"] = {"off": ground.lerp(target - ankle, trail), "pitch": 70 * trail + 20 * bend * kick, "yaw": 10.0, "toe": 20 * trail,
                          "pole": (side * 0.2, -1 + trail, -trail)}
    c["ears"] = 1.6 * smooth(K(fr, [(6, 0), (12, 1)]))
    c["blink"] = 0.9 * smooth(K(fr, [(11, 0), (14, 1)]))
    return c


# ---------------------------------------------------------------- Beat 3 (rest), the freeze (table.py): out of the sack, the look, the tip
def climb_out(t):
    """Out of the sack's neck: dive_in played backward, quicker (36 frames for its 54): his legs come out, he wriggles
    back, pushes up and stands where the dive started, facing the sack (table.py turns him from there)."""
    return dive_in(max(0.0, (54 - t * FPS * 1.5) / FPS))


def look_die(t):
    """Stands over the die and looks down at it, head cocked, hands on hips."""
    c = stand()
    k = smooth(K(t * FPS, [(0, 0), (8, 1)]))
    c["head"] = (6 + 18 * k, 6 * k, -28 * k)                  # the die is to his right: table.py half turns him to it
    c["chest"] = (2 + 6 * k, 0, -4 * k)
    for s, side in (("l", 1), ("r", -1)):
        hang, hip = Vector((side * 0.13, -0.03, -0.555)), Vector((side * 0.30, 0.02, -0.30))
        c[f"arm_{s}"] = {"off": hang.lerp(hip, k), "pole": Vector((side * 1.0, 0.4, 0.0)), "hand": (0, 0, side * -20 * k)}
    c["blink"] = bell(t * FPS, 12, 1.5)
    return c


def look_us(t):
    """Square to the camera (table.py turns his root to it): a flat look straight out, one slow blink, hands on hips."""
    c = stand()
    c["head"] = (-4, 0, 0)
    c["chest"] = (0, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        c[f"arm_{s}"] = {"off": Vector((side * 0.30, 0.02, -0.30)), "pole": Vector((side * 1.0, 0.4, 0.0)), "hand": (0, 0, side * -20)}
    c["blink"] = bell(t * FPS, 13, 2.5)
    return c


def shrug(t):
    """Shoulders up, palms turned up and out, head tilted: oh well."""
    c = stand()
    k = K(t * FPS, [(0, 0), (5, 1), (11, 1), (16, 0.3)])
    c["hip"] = Vector((0, 0, -0.015 + 0.03 * k))
    c["head"] = (-4, 14 * k, 0)
    c["chest"] = (-3 * k, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        hang, out = Vector((side * 0.13, -0.03, -0.555)), Vector((side * 0.36, -0.22, -0.20))
        c[f"arm_{s}"] = {"off": hang.lerp(out, k), "pole": Vector((side * 1.0, 0.3, -0.5)), "hand": (0, side * 70 * k, 0)}
    c["blink"] = bell(t * FPS, 6, 1.5)
    return c


def tip(t):
    """Tips the die toward himself and hops clear: both hands up on its top edge in front of him, a pull down and back,
    then a hop back with his arms up as it goes over (TIP_PULL)."""
    c = stand()
    fr = t * FPS
    reach = K(fr, [(0, 0), (5, 1), (10, 1), (13, 0.3)])
    pull = smooth(K(fr, [(7, 0), (11, 1)]))
    hop = bell(fr, 15, 3.5)
    c["hip"] = Vector((0, 0.10 * pull + 0.30 * smooth(K(fr, [(12, 0), (19, 1)])), -0.02 - 0.06 * pull + 0.20 * hop))
    c["hip_rot"] = (-10 * pull, 0, 0)
    c["chest"] = (-6 * reach - 6 * pull, 0, 0)
    c["head"] = (-14 * reach, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        up, back, hang = Vector((side * 0.18, -0.62, 1.62)), Vector((side * 0.24, -0.30, 1.30)), Vector((side * 0.34, -0.10, 0.84))
        c[f"arm_{s}"] = {"off": hang.lerp(up, reach).lerp(back, pull * (1 - hop)).lerp(Vector((side * 0.40, -0.10, 1.80)), hop), "pole": Vector((side * 0.8, 0.6, 0.0)),
                         "space": "world", "twist": 0, "hand": (0, 0, 0)}
    air = Vector((0, 0.05, 0.20)) * hop
    c["foot_l"] = {"off": Vector((0.03, 0.0, 0)) + air, "pitch": 20 * hop, "yaw": 10.0, "toe": 20 * hop}
    c["foot_r"] = {"off": Vector((-0.03, 0.10 * pull, 0)) + air, "pitch": 20 * hop, "yaw": 6.0, "toe": 20 * hop}
    c["ears"] = 0.6 * hop
    c["blink"] = bell(fr, 9, 1.5)
    return c


def shove(t):
    """Shoves the die over: sets his feet, both arms straight out with the palms flat on it at shoulder height, his
    body upright and his chin up to watch it (his big head stays behind his hands), a heave from the legs that drives
    him a step forward (contact at SHOVE_PUSH), then straightens and steps back."""
    c = stand()
    fr = t * FPS
    set_ = smooth(K(fr, [(0, 0), (6, 1)]))
    heave = K(fr, [(6, 0), (SHOVE_PUSH, 1), (16, 1), (22, 0.2)])
    c["hip"] = Vector((0, -0.04 * set_ - 0.12 * heave, -0.06 * set_ - 0.02 * heave))
    c["hip_rot"] = (3 * set_ + 3 * heave, 0, 0)
    c["chest"] = (1 * set_, 0, 0)
    c["head"] = (-6 - 12 * set_ - 4 * heave, 0, 0)
    for s, side in (("l", 1), ("r", -1)):
        hang, palm, far = Vector((side * 0.34, -0.10, 0.84)), Vector((side * 0.17, -0.66, 1.30)), Vector((side * 0.15, -0.86, 1.32))
        c[f"arm_{s}"] = {"off": hang.lerp(palm, set_).lerp(far, heave), "pole": Vector((side * 0.8, 0.4, -0.6)), "space": "world", "twist": 0, "hand": (-75 * set_, 0, 0)}
    c["foot_l"] = {"off": Vector((0.04, -0.18 * set_, 0)), "pitch": 0.0, "yaw": 10.0}
    c["foot_r"] = {"off": Vector((-0.04, 0.22 * set_ - 0.10 * heave, 0.02 * heave)), "pitch": 25 * set_, "yaw": 6.0, "toe": 25 * set_}
    c["ears"] = 0.5 * heave
    c["blink"] = bell(fr, SHOVE_PUSH, 1.5)
    return c


SHOVE_PUSH = 12                                       # the frame of shove at which his palms drive into the die


CLIPS = {      # name: (function, frames, loops, what it is for, kicks to loose parts as {frame: {bone: velocity}})
    "idle_alive": (idle_alive, 96, True, "Standing by: breathing, shifting weight, a look round, an ear flick, blinks.",
                   {49: {"ear.r.1": Vector((0.3, 0.9, 1.6))}, 80: {"ear.l.1": Vector((-0.3, 0.8, 1.4))}, 50: {"ear.r.2": Vector((0.2, 1.2, 2.0))}}),
    "greet": (greet, 48, False, "Notices the visitor, waves with the whole body, settles.", {}),
    "walk": (walk, 24, True, "Walk cycle in place: planted feet, hip sway, arms a beat behind the legs.", {}),
    "haul_rope": (haul_rope, 48, True, "Leaning back, hand over hand on a rope, heels dug in. Beat 1: hauling the island in.", {}),
    "pick_up": (pick_up, 54, False, "Looks, squats, reaches with one hand, lifts with the legs, holds the find up to look at it.", {}),
    "cheer": (cheer, 48, False, "Crouch, hop with both arms thrown up, land with a squash, one more pump, settle.", {}),
    "take_rope": (take_rope, 30, False, "Squats to the rope at his feet, takes it and straightens into the haul. Beat 1.", {}),
    "tie_off": (tie_off, 48, False, "Takes the rope twice round a post in front of him, hauls it tight, lets go. Beat 1.", {}),
    "dust_hands": (dust_hands, 30, False, "Brushes his palms together, a pleased nod, arms drop. Beat 1.", {}),
    "draw_taper": (draw_taper, 24, False, "A reach to his belt behind his right hip, a pull that draws the taper, a turn of the wrist as he looks it over. Beat 2.", {}),
    "dip_taper": (dip_taper, 30, False, "Squats, holds the taper's tip in the fire till it catches, rises hunched with a hand round the flame. Beat 2.", {}),
    "walk_shield": (walk_shield, SHIELD_LOOP, True, "Walk cycle in place, careful and brisk, hunched over the lit taper with a hand round its flame. Beat 2.", {}),
    "mount": (mount, 24, False, "Taper between his teeth, a hand on a peg each side, left foot up on the lowest, onto the post. Beat 2.", {}),
    "climb": (climb, 24, True, "Up the lantern post peg by peg, in profile from its free side; one loop is two pegs, stepped by how high he is. Beat 2.", {}),
    "light_lantern": (light_lantern, 66, False, "Swings out in front of the post, elbow hooked over the lantern's arm, takes the taper from his teeth, reaches out to the wick, it catches, he starts and grins, pinches it out, tucks it away, swings back to the post. Beat 2.",
                      {35: {"ear.l.1": Vector((0, -0.6, 1.8)), "ear.r.1": Vector((0, -0.6, 1.8))}}),
    "slide_down": (slide_down, 12, False, "Wraps the post and holds the pose he slides down in, stepped by how high he is. Beat 2.", {}),
    "land": (land, 24, False, "Drops off the post, lands with a squash; the hood's brim falls over his eyes. Beat 2.",
             {LAND_AT + 1: {"ear.l.1": Vector((0, 0, -3.0)), "ear.r.1": Vector((0, 0, -3.0))}, LAND_AT + 2: {"ear.l.2": Vector((0, 0, -3.5)), "ear.r.2": Vector((0, 0, -3.5))}}),
    "fix_hood": (fix_hood, 42, False, "Pushes the brim back, a step back with a shift of weight, looks up at the lantern, hands on hips, a nod. Beat 2.", {}),
    "blow_out": (blow_out, 72, False, "Looks up at the lantern: a wind-up and a puff, a look, then a bigger one from his toes that throws his whole body after it. Beat 2.",
                 {PUFFS[0] + 2: {"ear.l.2": Vector((0, -1.0, 1.6)), "ear.r.2": Vector((0, -1.0, 1.6))},
                  PUFFS[1] + 3: {"ear.l.2": Vector((0, -1.6, 2.4)), "ear.r.2": Vector((0, -1.6, 2.4)), "ear.l.1": Vector((0, -0.8, 1.2)), "ear.r.1": Vector((0, -0.8, 1.2))}}),
    "throw_rope": (throw_rope, 42, False, "Coil off his hip, two swings over his head, the throw up at the cloud; the line snaps taut and pulls him onto his toes, both hands onto it. Beat 3.", {}),
    "haul_cloud": (haul_cloud, 48, True, "Hand over hand up a line to the cloud, leaning back; stepped by the line taken in (HAUL_SPEED). Beat 3.", {}),
    "rain_start": (rain_start, 44, False, "A drop on his nose, a look up with a palm out, the brim yanked down, a hunch. Beat 3.", {}),
    "shake_cloud": (shake_cloud, 60, False, "Both hands up on the cord, three hard yanks down. Beat 3.", {}),
    "catch_flake": (catch_flake, 54, False, "Lets the cord go, a palm out, a flake lands, a peer at it, a shiver, hugs himself. Beat 3.", {}),
    "shoo": (shoo, 60, False, "A tug slips the loop, the rope back on his belt, both arms flapped up at the cloud twice with a hop. Beat 3.",
             {round(1.36 * FPS): {"ear.l.1": Vector((0, 0, -2.0)), "ear.r.1": Vector((0, 0, -2.0))}}),
    "scurry": (scurry, SCURRY_LOOP, True, "A quick eager trot, low and bouncy, ears up; stepped by distance (SCURRY_SPEED). Beat 4.", {}),
    "leap": (leap, 28, False, "A bound in place: crouch, spring, knees up and arms ahead in the air, a squashed landing; whoever plays it carries him along the arc (LEAP).",
             {LEAP[1]: {"ear.l.1": Vector((0, 0, -2.0)), "ear.r.1": Vector((0, 0, -2.0))}}),
    "drag_sack": (drag_sack, DRAG_LOOP, True, "Walking backward, sat back, both hands on the sack, heaving at each step; stepped by distance (DRAG_SPEED). Beat 4.", {}),
    "tip_sack": (tip_sack, 64, False, "Heaves the sack up mouth down, three shakes (a bundle out at each), flings it aside, hops back. Beat 4.",
                 {TIP_HOP[0]: {"ear.l.1": Vector((0, 0, -2.0)), "ear.r.1": Vector((0, 0, -2.0))}}),
    "line_up": (line_up, 40, False, "A hand on his hip, the other arm sweeping out at them twice: into line. Beat 4.", {}),
    "nudge": (nudge, 48, False, "Reaches out a foot and prods the nearest one's shin, then hops back, arms up, as it comes apart. Beat 4.",
              {NUDGE_HOP[0]: {"ear.l.1": Vector((0, 0, -2.0)), "ear.r.1": Vector((0, 0, -2.0))}}),
    "clap": (clap, 36, False, "Two claps in front of his chest: pack up. Beat 4, the second click.", {}),
    "startle": (startle, 20, False, "Hears the party: a jolt off his heels, arms up, ears pricked, a look round to the big tree; drops into a crouch. Beat 5.",
                {4: {"ear.l.2": Vector((0, -1.0, 1.6)), "ear.r.2": Vector((0, -1.0, 1.6))}}),
    "dive_in": (dive_in, 54, False, "Head first into the sack: a crouch, a leap that lays him flat, in to the hips, legs kicking, drawn in, still. In place; "
                "his hips travel DIVE_REACH. Beat 5.", {}),
    "climb_out": (climb_out, 36, False, "Out of the sack's neck: dive_in backward, quicker; ends standing where the dive started, facing the sack. Beat 3, the freeze.", {}),
    "look_die": (look_die, 18, False, "Looks down at the die, head cocked, hands on hips. Beat 3, the freeze.", {}),
    "look_us": (look_us, 24, False, "Square to the camera, a flat look and one slow blink, hands on hips (the page turns his root to the camera). Beat 3, the freeze.", {}),
    "shrug": (shrug, 16, False, "Shoulders up, palms up and out, head tilted. Beat 3, the freeze.", {}),
    "tip": (tip, 20, False, "Both hands up on the die's top edge, a pull, a hop back with arms up as it goes over. Beat 3, the freeze.",
            {15: {"ear.l.1": Vector((0, 0, -2.0)), "ear.r.1": Vector((0, 0, -2.0))}}),
    "shove": (shove, 24, False, "Arms straight out, both palms flat on the die ahead of his head, a heave from the legs that takes him a step on (contact at SHOVE_PUSH), straightens. Beat 3, the freeze.",
              {SHOVE_PUSH: {"ear.l.1": Vector((0, 0.6, -1.6)), "ear.r.1": Vector((0, 0.6, -1.6))}}),
}

# Where the taper is in each clip, from that frame on: the socket that carries it (goblin_lp.sockets) and whether it
# burns. A clip not named here leaves it in his belt, out.
TAPER = {
    "draw_taper": ((0, "belt_loop", False), (8, "grip.r", False)),
    "dip_taper": ((0, "grip.r", False), (16, "grip.r", True)),
    "walk_shield": ((0, "grip.r", True),),
    "mount": ((0, "grip.r", True), (8, "bite", True)),
    "climb": ((0, "bite", True),),
    "light_lantern": ((0, "bite", True), (15, "grip.r", True), (46, "grip.r", False), (53, "belt_loop", False)),
}
# The frames other things answer to: the lantern lit, the landing, the two puffs (the lantern dips at the first and goes out at the second).
CUES = {"dip_taper": {"catch": 16}, "light_lantern": {"lit": 33, "pinch": 46}, "land": {"contact": LAND_AT}, "blow_out": {"puff": PUFFS[0], "out": PUFFS[1]},
        "leap": {"off": LEAP[0], "on": LEAP[1]}}
CUES.update({"throw_rope": {"release": THROW[0], "catch": THROW[1]}, "shake_cloud": {"shakes": list(SHAKES)}, "catch_flake": {"lands": FLAKE},
             "shoo": {"slips": SLIPS, "belted": BELTED}})
CUES.update({"tip_sack": {"shakes": list(TIP_SHAKES), "fling": TIP_FLING, "hop": list(TIP_HOP)}, "nudge": {"prod": NUDGE_PROD, "hop": list(NUDGE_HOP)},
             "clap": {"claps": list(CLAPS)}})
CUES.update({"dive_in": {"in": DIVE_IN, "kick": list(DIVE_KICK), "tuck": list(DIVE_TUCK), "still": DIVE_STILL}})


def taper_at(name, frame):
    """The socket the taper is in at a frame of a clip, and whether it is lit."""
    where = ("belt_loop", False)
    for first, socket, lit in TAPER.get(name, ()):
        if frame >= first:
            where = (socket, lit)
    return where


# ---------------------------------------------------------------- loose parts
LOOSE = {}      # bone: (parent, stiffness, damping, most it may swing in degrees)


def _world(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


def extras(rig):
    """Add the small bones: two per ear, lids for blinking, and one for each hanging piece; hang the pieces on them."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    place = Matrix.Translation((0, -gm.HUNCH - 0.02, gm.NECK + 0.02 + 0.29 * gm.HEAD)) @ Matrix.Scale(gm.HEAD, 4)
    plan = []       # name, parent, head, tail, objects to hang, spring

    def named(prefix):
        return [o for o in objs if o.name.startswith(prefix)]

    def hang(name, parent, pieces, spring, top=None):
        pts = [p for o in pieces for p in _world(o)]
        zs = sorted(p.z for p in pts)
        hi, lo = zs[int(len(zs) * 0.92)], zs[int(len(zs) * 0.12)]
        head = top or sum((p for p in pts if p.z >= hi), Vector()) / sum(1 for p in pts if p.z >= hi)
        tail = sum((p for p in pts if p.z <= lo), Vector()) / sum(1 for p in pts if p.z <= lo)
        plan.append((name, parent, head, tail, pieces, spring))

    for s, side in (("l", 1), ("r", -1)):
        root, along = Vector((side * 0.195, 0.035, 0.035)), Vector((side * 0.80, 0.40, 0.46)).normalized()
        a, b, c = (place @ (root + along * d) for d in (0.07, 0.27, 0.46))
        plan.append((f"ear.{s}.1", "head", a, b, [], (230, 13, 28)))
        plan.append((f"ear.{s}.2", f"ear.{s}.1", b, c, [], (150, 9, 34)))
        eye = place @ Vector((side * gm.EYE[0], gm.EYE[1], gm.EYE[2]))
        lids = [o for o in named("gm_lid") if abs((o.matrix_world.translation - eye).length) < 0.02 and sum(p.z for p in _world(o)) / len(o.data.vertices) > eye.z]
        plan.append((f"lid.{s}", "head", eye, eye + Vector((0, -0.07, 0)), lids, None))
    hang("scarf_tail", "head", named("gm_cowl_tail"), (70, 6.5, 40))
    hang("hood_back", "chest", named("gm_hood_back"), (120, 10, 18))
    boxes = [o for o in named("gm_pouch") if "flap" not in o.name and "stud" not in o.name]
    for i, bx in enumerate(boxes):
        centre = sum(_world(bx), Vector()) / len(bx.data.vertices)
        mine = [o for o in named("gm_pouch") if min(boxes, key=lambda q: (sum(_world(q), Vector()) / len(q.data.vertices) - sum(_world(o), Vector()) / len(o.data.vertices)).length) is bx]
        hang(f"pouch.{i + 1}", bx.parent_bone, mine, (260, 15, 10), top=centre + Vector((0, 0, 0.07)))
    hang("rope", named("gm_rope_0")[0].parent_bone, named("gm_rope"), (110, 8, 22))
    hang("mallet", named("gm_mallet_handle")[0].parent_bone, named("gm_mallet"), (85, 6.5, 26))
    tail = named("gm_sash_tail")
    for o in tail:              # it was skinned to the torso; as a hanging end it swings better on a bone of its own
        o.modifiers.clear()
        o.vertex_groups.clear()
    hang("sash_tail", "hips", tail + named("gm_sash_knot"), (80, 6.5, 34))

    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, head, tail_, _, _ in plan:
        eb = rig.data.edit_bones.new(name)
        eb.head, eb.tail = head, tail_
        eb.parent = rig.data.edit_bones[parent]
        eb.use_connect = False
        eb.use_deform = name.startswith("ear")
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    for name, parent, _, _, pieces, spring in plan:
        for o in pieces:
            gm.ride(o, rig, name, o.matrix_world.copy())
        if spring:
            LOOSE[name] = (parent, *spring)

    # the ears are part of the head's skin, so the head becomes a skinned mesh: skull to the head bone, ears to theirs
    head = named("gm_head")[0]
    me = head.data.copy()
    me.transform(head.matrix_world)
    head.data = me
    head.parent, head.parent_type = rig, "OBJECT"
    head.matrix_world = Matrix.Identity(4)
    unplace = place.inverted()
    groups = {n: head.vertex_groups.new(name=n) for n in ("head", "ear.l.1", "ear.l.2", "ear.r.1", "ear.r.2")}
    for v in me.vertices:
        p = unplace @ v.co
        s, side = ("l", 1) if p.x > 0 else ("r", -1)
        t = (p - Vector((side * 0.195, 0.035, 0.035))).dot(Vector((side * 0.80, 0.40, 0.46)).normalized()) / 0.46
        w2 = smooth((t - 0.42) / 0.26) if abs(p.x) > 0.17 else 0.0
        w1 = max(0.0, smooth((t - 0.04) / 0.20) - w2) if abs(p.x) > 0.17 else 0.0
        for g, w in (("head", 1 - w1 - w2), (f"ear.{s}.1", w1), (f"ear.{s}.2", w2)):
            if w > 0.001:
                groups[g].add([v.index], w, "REPLACE")
    head.modifiers.new("rig", "ARMATURE").object = rig


def swing(body, frames, loops, kicks, pin=None):
    """Damped springs for the loose parts, driven by where the body takes their roots. Fills each frame's pose in place.
    `pin` is how far the ears are held back at each frame (the clips' `ears`): what they swing about turns that far."""
    order = sorted(LOOSE, key=lambda n: 0 if LOOSE[n][0] not in LOOSE else 1)
    n = len(frames)
    for name in order:
        parent, stiff, damp, most = LOOSE[name]
        rest_local = body.rest[parent].inverted() @ body.rest[name]
        length = body.length[name]
        tip = vel = None
        runs = (list(range(n)) * 2) if loops else ([0] * 14 + list(range(n)))        # run in before recording, so it starts settled
        for step, f in enumerate(runs):
            m0 = frames[f][parent] @ rest_local
            if pin and pin[f] and name in ("ear.l.1", "ear.r.1"):     # back about the head's own upright, and down a little
                root, side = Matrix.Translation(rest_local.translation), 1 if name == "ear.l.1" else -1
                turn = Matrix.Rotation(math.radians(EAR_PIN[0] * pin[f]) * side, 4, "Y") @ Matrix.Rotation(-math.radians(EAR_PIN[1] * pin[f]) * side, 4, "Z")
                m0 = frames[f][parent] @ root @ turn @ root.inverted() @ rest_local
            head, target = m0.translation, m0 @ Vector((0, length, 0))
            if tip is None:
                tip, vel = target.copy(), Vector()
            for _ in range(4):
                vel += ((target - tip) * stiff - vel * damp) * (1 / FPS / 4)
                tip = tip + vel * (1 / FPS / 4)
                tip = head + (tip - head).normalized() * length
            if f in kicks and name in kicks[f] and step >= len(runs) - n:
                vel += kicks[f][name] * 0.3
            local = (m0.to_3x3().inverted() @ (tip - head)).normalized()
            q = Vector((0, 1, 0)).rotation_difference(local)
            if q.angle > math.radians(most):
                q = Quaternion(q.axis, math.radians(most))
                tip = head + (m0.to_3x3() @ (q @ Vector((0, 1, 0)))) * length
            if step >= len(runs) - n:
                frames[f][name] = m0 @ q.to_matrix().to_4x4()


SLEW = math.radians(22)     # the most a limb's roll, or a holding hand's turn about what it holds, may change in one frame
STICK = 0.15                # how much better another turn must sit (Body.hold's measure) before a holding hand goes over to it
RING = 0.06                 # an elbow or a knee this near the line it bends from (rig units) has no side to speak of
SWING = math.radians(38)    # the most an arm bone may swing in one frame: at the page's pace and 60 frames a second, under 30 degrees a frame


def calm(angles, most=SLEW):
    """What to add to each of a run of angles to take its jumps out, and the run unwrapped. It is held to `most` a frame
    from each end and the two averaged: a step becomes a ramp about where it was, a blip is flattened, and a run that
    never moved faster than `most` is left exactly as it was. The first and the last are never changed, so a clip
    still starts and ends in the pose the clips before and after it run on from."""
    a = list(angles)
    for i in range(1, len(a)):
        a[i] = a[i - 1] + (a[i] - a[i - 1] + math.pi) % TAU - math.pi
    fore, back = list(a), list(a)
    for i in range(1, len(a)):
        fore[i] = fore[i - 1] + max(-most, min(most, a[i] - fore[i - 1]))
    for i in range(len(a) - 2, -1, -1):
        back[i] = back[i + 1] + max(-most, min(most, a[i] - back[i + 1]))
    add = [(f + b) / 2 - x for f, b, x in zip(fore, back, a)]
    last = max(1, len(a) - 1)
    return [d - lerp(add[0], add[-1], i / last) for i, d in enumerate(add)], a


def trail(run, most):
    """A run of ways (unit vectors) or of turns (quaternions) with no step in it over `most`: it is followed at that
    pace from the first on and from the last back, and the two are mixed, the first leading at the start of the run and
    the second at its end, so both ends stay exactly as they were and a quick move is spread about where it was."""
    def apart(a, b):
        if isinstance(a, Vector):
            return a.angle(b, 0.0)
        angle = a.rotation_difference(b).angle
        return min(angle, TAU - angle)

    def mix(a, b, k):
        return a.slerp(b, k, b) if isinstance(a, Vector) else a.slerp(b, k)

    def follow(seq):
        out = [seq[0].copy()]
        for x in seq[1:]:
            angle = apart(out[-1], x)
            out.append(x.copy() if angle <= most else mix(out[-1], x, most / angle))
        return out
    fore, back = follow(run), follow(run[::-1])[::-1]
    last = max(1, len(run) - 1)
    return [mix(f, b, i / last) for i, (f, b) in enumerate(zip(fore, back))]


def steady(body, controls):
    """Solve a one-shot clip in order and take out of it the jumps the solve puts in, which no arm makes. A frame is
    solved on its own, and four of its choices can land far from the frame before's with the hand hardly moved:
      - the turn of a holding hand about what it holds (Body.hold), where two turns sit about as well;
      - the side an elbow or a knee is on, which flips when the line it bends from swings past its pole;
      - the roll of an upper arm or a thigh about its own length, which `aimed` cannot fix once the limb points
        nearly the opposite way to its rest;
      - the roll of a forearm or a shin, the same, and with what it carries from the limb above.
    Each is followed through the clip and held to SLEW a frame (calm): joints stay where the solve put them, and so
    does a hand that holds something; a free hand turns with its forearm, as it did. Last, an arm that is thrown
    round faster than SWING a frame is slowed to it (trail), and there the hand does trail its mark."""
    body.near = {}
    frames, turns = [], []
    for c in controls:
        frames.append(body.solve(c))
        for s in "lr":
            if "grip" not in c[f"arm_{s}"]:
                body.near.pop(s, None)
        turns.append(dict(body.near))
    body.near = None
    for s in "lr":
        key, f = f"arm_{s}", 0
        while f < len(controls):
            g = f
            while g < len(controls) and s in turns[g]:
                g += 1
            if g > f + 1:
                add, run = calm([turns[i][s] for i in range(f, g)])
                for i, d, turn in zip(range(f, g), add, run):
                    controls[i][key] = dict(controls[i][key], turn=turn + d)
            f = max(g, f + 1)
    frames = [body.solve(c) if any("turn" in c[f"arm_{s}"] for s in "lr") else pose for c, pose in zip(controls, frames)]

    # the elbow and the knee: each lies somewhere on a ring about the line from shoulder to wrist (hip to ankle), and
    # the side of the ring the solve picks flips when that line swings past the pole. Its way round the ring is followed
    # from frame to frame and calmed; the two bones turn about the line together, and a free hand with them
    for s in "lr":
        for top, mid, end, arm in ((f"upperarm.{s}", f"lowerarm.{s}", f"wrist.{s}", True), (f"upperleg.{s}", f"lowerleg.{s}", f"foot.{s}", False)):
            was, ring, lines = None, [0.0], []
            for pose in frames:
                a, b, c = (pose[n].translation.copy() for n in (top, mid, end))
                along = (c - a).normalized()
                side = (b - a) - along * (b - a).dot(along)
                if was is not None:
                    kept = lines[-1][1].rotation_difference(along) @ was          # last frame's side, carried round with the line
                    ring.append(ring[-1] + (math.atan2(kept.cross(side).dot(along), kept.dot(side)) if min(kept.length, side.length) > RING else 0.0))
                was = side
                lines.append((a, along))
            for c, pose, (a, along), d in zip(controls, frames, lines, calm(ring)[0]):
                if abs(d) < 1e-6:
                    continue
                turn = Matrix.Translation(a) @ Matrix.Rotation(d, 4, along) @ Matrix.Translation(-a)
                for b in (top, mid) + ((end, f"hand.{s}") if arm and "grip" not in c[f"arm_{s}"] else ()):
                    pose[b] = turn @ pose[b]

    up = Vector((0, 1, 0))
    for s in "lr":
        for bone, hand in ((f"upperarm.{s}", False), (f"lowerarm.{s}", True), (f"upperleg.{s}", False), (f"lowerleg.{s}", False)):
            # its roll at each frame, against a frame of its own that is carried along its length with no roll at all
            ref = was = None
            rolls = []
            for pose in frames:
                m = pose[bone].to_3x3()
                way = (m @ up).normalized()
                ref = m if ref is None else was.rotation_difference(way).to_matrix() @ ref
                was = way
                local = ref.inverted() @ m
                rolls.append(math.atan2(local[0][2], local[0][0]))
            for c, pose, d in zip(controls, frames, calm(rolls)[0]):
                if abs(d) < 1e-6:
                    continue
                if hand and "grip" not in c[f"arm_{s}"]:      # a free hand is the forearm's to turn
                    at = pose[f"wrist.{s}"].translation
                    turn = Matrix.Translation(at) @ Matrix.Rotation(d, 4, pose[bone].to_3x3() @ up) @ Matrix.Translation(-at)
                    for b in (f"wrist.{s}", f"hand.{s}"):
                        pose[b] = turn @ pose[b]
                pose[bone] = pose[bone] @ Matrix.Rotation(d, 4, "Y")

    # a hand thrown across his body takes the arm round faster than a frame at a time can show: seen at the page's
    # pace it is a pop, not a move. Each arm bone's way is held to SWING a frame (trail), from the shoulder down, and
    # what hangs from it goes with it; then the wrist's whole turn. The hand trails its mark for the frame or two a
    # move like that takes, and is on it again when it lands
    for s in "lr":
        chain = [f"upperarm.{s}", f"lowerarm.{s}", f"wrist.{s}", f"hand.{s}"]
        for n, bone in enumerate(chain[:3]):
            whole = n == 2
            was = [pose[bone].to_quaternion() if whole else (pose[bone].to_3x3() @ up).normalized() for pose in frames]
            for pose, a, b in zip(frames, was, trail(was, SWING)):
                d = b @ a.inverted() if whole else a.rotation_difference(b)
                if min(d.angle, TAU - d.angle) < 1e-4:
                    continue
                at = pose[bone].translation.copy()
                turn = Matrix.Translation(at) @ d.to_matrix().to_4x4() @ Matrix.Translation(-at)
                for b2 in chain[n:]:
                    pose[b2] = turn @ pose[b2]
    return frames


def bake(rig, body, name):
    """Solve a clip at every frame and write it as an action."""
    fn, n, loops, _, kicks = CLIPS[name]
    count = n + 1                                   # frame n repeats frame 0 for loops, and holds the end for one-shots
    controls = [fn((f % n if loops else f) / FPS) for f in range(count)]
    frames = [body.solve(c) for c in controls] if loops else steady(body, controls)     # the loops are steady as they are
    pin = [c.get("ears", 0.0) for c in controls]
    if loops:
        swing(body, frames[:n], True, kicks, pin)
        frames[n] = dict(frames[0])
    else:
        swing(body, frames, False, kicks, pin)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = act
    if hasattr(act, "slots") and not len(act.slots):
        ad.action_slot = act.slots.new(id_type="OBJECT", name=rig.name)
    last = {}
    for f, (c, pose) in enumerate(zip(controls, frames)):
        for bone in pose:
            if bone == "root":
                continue
            pb = rig.pose.bones[bone]
            loc, q, _ = body.basis(pose, bone).decompose()
            if bone in last and last[bone].dot(q) < 0:
                q.negate()
            last[bone] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if bone == "hips":
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
            if bone == "cheeks":
                pb.scale = [1 + k * c.get("cheeks", 0.0) for k in CHEEK_PUFF]
                pb.keyframe_insert("scale", frame=f)
        root = rig.pose.bones["root"]
        wide, tall = c["squash"]
        root.scale = (wide, tall, wide)             # the root bone points up, so its own Y is the figure's height
        root.keyframe_insert("scale", frame=f)
    return act


def make(clip_names=None, fig=None):
    """The goblin with its extra bones and hero clips. Returns (handle, rig, {name: action}).
    `fig` is the module that builds him: the painted miniature unless told otherwise."""
    fig = fig or gm
    LOOSE.clear()
    for a in list(bpy.data.actions):        # an open session may still hold an earlier bake's clips, which would keep the names
        if a.name.split(".")[0] in CLIPS:
            bpy.data.actions.remove(a)
    top, rig, stock = fig.goblin("T-Pose", 0)
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    if hasattr(fig, "extras"):
        fig.extras(rig, LOOSE)
    else:
        extras(rig)
    rig.data.pose_position = "POSE"
    body = Body(rig)
    made = {name: bake(rig, body, name) for name in (clip_names or CLIPS)}
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    return top, rig, made


def play(rig, act, frame):
    ad = rig.animation_data
    ad.action = act
    if hasattr(act, "slots") and len(act.slots):
        ad.action_slot = act.slots[0]
    bpy.context.scene.frame_set(frame)


# ---------------------------------------------------------------- files
def _plain_materials(objs):
    """For export: the paint is a render-time shader a game engine cannot read, so each surface falls back to its base coat."""
    swap = {}
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in swap:
                old = m.node_tree.nodes
                new = bpy.data.materials.new(m.name.replace("gm_", "goblin_"))
                new.use_nodes = True
                b = new.node_tree.nodes["Principled BSDF"]
                src = next((x for x in old if x.type == "BSDF_PRINCIPLED"), None)
                if src:
                    b.inputs["Roughness"].default_value = src.inputs["Roughness"].default_value
                    b.inputs["Metallic"].default_value = src.inputs["Metallic"].default_value
                    b.inputs["Emission Strength"].default_value = src.inputs["Emission Strength"].default_value if not src.inputs["Emission Color"].links else 0.0
                    b.inputs["Emission Color"].default_value = src.inputs["Emission Color"].default_value
                if any(x.type == "ATTRIBUTE" for x in old) or m.name.startswith("goblin_eye"):
                    vc = new.node_tree.nodes.new("ShaderNodeVertexColor")
                    vc.layer_name = "paint"
                    new.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
                else:
                    flat = next((x for x in old if x.type == "RGB"), None)
                    b.inputs["Base Color"].default_value = flat.outputs[0].default_value if flat else (src.inputs["Base Color"].default_value if src else (1, 1, 1, 1))
                swap[m.name] = new
            slot.material = swap[m.name]
        if o.name.startswith("gm_eye"):         # the iris is a shader too: paint it onto the eyeball's points
            me = o.data = o.data.copy()
            attr = me.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
            for v in me.vertices:
                d = v.co.normalized().dot(Vector((0, -1, 0)))
                attr.data[v.index].color = ((0.008, 0.006, 0.004, 1) if d > 0.925 else (lerp(0.85, 1.0, smooth((d - 0.72) / 0.18)), lerp(0.40, 0.70, smooth((d - 0.72) / 0.18)), 0.08, 1)
                                            if d > 0.625 else (0.42, 0.37, 0.18, 1))
        for attr in getattr(o.data, "color_attributes", []):
            if attr.name == "paint":
                o.data.color_attributes.active_color = attr
                o.data.color_attributes.render_color_index = list(o.data.color_attributes).index(attr)


def build(fig=None, live=False):
    """Writes the library file and the kit's .glb for a goblin. `live`: in an open session, which must not be reset."""
    fig = fig or gm
    name = getattr(fig, "MODULE", "goblin__mini")
    scene = bpy.context.scene if live else kit.reset()
    scene.render.fps = FPS
    top, rig, made = make(fig=fig)
    bpy.context.view_layer.update()
    figure = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is not None]
    lo, hi = kit.world_bounds(figure)
    scale = 1.1 / (fig.figure_top(figure) if hasattr(fig, "figure_top") else hi.z - lo.z)
    top.scale = (scale,) * 3
    top.name = name
    col = bpy.data.collections.new("goblin")
    scene.collection.children.link(col)
    for o in list(scene.collection.objects):
        scene.collection.objects.unlink(o)
        col.objects.link(o)
    play(rig, made["idle_alive"], 0)
    rig.animation_data.action = None
    os.makedirs(gm.LIB, exist_ok=True)
    os.makedirs(KIT, exist_ok=True)
    lib = os.path.join(gm.LIB, name.replace("__", "_") + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=lib, copy=True)
    print(f"WROTE {lib} scale={scale:.4f} actions={len(bpy.data.actions)} bones={len(rig.data.bones)}")

    # the game file: one animation per hero clip, from the actions themselves (exported as NLA tracks, every clip came
    # out as the rest pose), base-coat materials (a faceted goblin's colours are already on its faces)
    faceted = getattr(fig, "FACETED", False)
    if not faceted:
        _plain_materials(figure)
    for a in list(bpy.data.actions):
        if a.name not in made:
            bpy.data.actions.remove(a)
    glb = os.path.join(KIT, name + ".glb")
    want = dict(filepath=glb, export_format="GLB", export_apply=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                export_skins=True, export_yup=True, export_vertex_color="MATERIAL", export_frame_range=False, export_cameras=False, export_lights=False)
    known = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in known})
    print(f"WROTE {glb} bytes={os.path.getsize(glb)}")
    manifest = {
        "module": name, "file": name + ".glb", "units": "metres", "height": 1.1, "origin": "between the feet, on the ground", "faces": "-Y in Blender, +Z in glTF",
        "fps": FPS,
        "clips": [{"name": n, "first": 0, "last": CLIPS[n][1], "seconds": round(CLIPS[n][1] / FPS, 2), "loop": CLIPS[n][2], "use": CLIPS[n][3],
                   **({"taper": [list(step) for step in TAPER[n]]} if n in TAPER else {}), **({"cues": CUES[n]} if n in CUES else {})} for n in CLIPS],
        "secondary_bones": sorted(LOOSE) + ["lid.l", "lid.r"],
        "swappable_parts": sorted({o.name.split(".")[0] for o in figure}),
        "fallback_clips": "76 pack clips (Idle, Walking_A, Interact, Sit_Chair_Idle and so on) are kept in the out/lib .blend only",
        "paint": "one flat colour a face, in vertex colour" if faceted else
                 "base coat only in the .glb; the wash and drybrush are a render-time shader in Blender and still have to be baked to textures",
    }
    if hasattr(fig, "sockets"):         # where the taper rides, and the bone that drops the hood's brim
        spot = lambda v: [round(x, 4) for x in v]                                              # noqa: E731
        manifest["taper"] = {
            "sockets": {b: {"parent": rig.data.bones[b].parent.name, "at": spot(rig.data.bones[b].head_local), "along": spot(rig.data.bones[b].matrix_local.to_3x3() @ Vector((0, 1, 0)))}
                        for b in ("grip.r", "bite", "belt_loop")},
            "rides": "a child of the socket bone, its grip at the bone's head and its stick along the bone (the bone's +Y); `at` and `along` are the "
                     "bone at rest in the rig's own units, 1 / scale of them to a metre. Clips without a `taper` entry leave it in belt_loop, out; "
                     "an entry is [frame, socket, lit] from that frame on.",
            "scale": round(1 / scale, 4), "rest": "belt_loop"}
        manifest["hood_brim"] = {"bone": "hood_brim", "degrees": BRIM_DROP,
                                 "note": "keyed by the clips as `brim` 0 to 1 of that turn: up everywhere but land, which drops it, and fix_hood, which pushes it back"}
        manifest["beat2"] = {"units_per_metre": round(1 / scale, 4), "post": round(POST * scale, 4), "post_yaw": POST_YAW, "climb_rise": CLIMB_RISE, "mount_t": MOUNT_T, "top_t": TOP_T,
                             "mount_from": [round(v * scale, 4) for v in MOUNT_FROM], "drop": DROP, "fire": round(FIRE * scale, 4), "step_back": round(STEP_BACK * scale, 4),
                             "walk_shield_speed": round(SHIELD_SPEED, 4), "look_up": -sum(LOOK_UP)}
    with open(os.path.join(KIT, "goblin_manifest.json" if name == "goblin__mini" else name + "_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print("WROTE manifest")
    if live:
        return

    # read it back the way the site will
    kit.reset()
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    names = sorted(a.name for a in bpy.data.actions)
    print("BACK clips", names)
    print("BACK bones", len(arm.data.bones), "loose", sorted(b.name for b in arm.data.bones if b.name in LOOSE or b.name.startswith("lid")))
    print("BACK meshes", sum(o.type == "MESH" for o in bpy.data.objects), "height", round(max((o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box), 3))


# ---------------------------------------------------------------- pictures
def _table(scene, samples, width, height):
    import tabletop
    kit.setup_cycles(scene, samples=samples, width=width, height=height)
    tabletop.build_table(scene)
    tabletop.room_world(scene, strength=0.18, cam_strength=0.14)
    tabletop.lamp(scene, target=(0, 0, 1), power=70000, dist=45, size=18)
    kit.add_area(scene, "rim", (16, 22, 9), (0, 0, 1.2), 9000, 10, (0.72, 0.82, 1.0))
    return tabletop


def sets():
    """What stands round him in each of Beat 2's clips, for the pictures: the kit pieces as (slot, where, yaw), where his
    root is at a frame as (x, y, z, yaw) and the camera as (where, what it looks at, lens). The post clips are laid out
    with the lantern post at the middle, turned as it stands in the camp; the others with him at the middle."""
    turn = math.atan2(camp.FIRE[1] - wa.LANTERN_AT[1], camp.FIRE[0] - wa.LANTERN_AT[0])
    post = [("lantern_post", (0, 0, 0), math.degrees(turn))]
    line, spot = Vector((POST_OFF, 0, 0)), LAND_SPOT.to_3d()                  # beside the post on its free side, and where he lands
    under = Vector((math.cos(turn), math.sin(turn), 0)) * LANTERN[0]
    face = math.degrees(math.atan2(under.x - spot.x, -(under.y - spot.y)))    # toward the lantern from there
    top = TOP_T * CLIMB_RISE
    # every camera looks the way the dock camera does (it stands at (0, -10.43, 1.72) and the post at (1.5, 0.9)): from
    # the island's -Y, a little to the left, nearly level
    way = Vector((-1.5, -11.33, 0.6)).normalized()

    def dock(look, far=4.6, lens=72):
        return tuple(Vector(look) + way * far), tuple(look), lens

    def fall(f):
        k = min(1.0, f / LAND_AT)
        at = line.lerp(spot, smooth(k))
        return at.x, at.y, DROP * (1 - k * k), POST_YAW + (face - POST_YAW) * smooth(k)

    def near(root):                # going up the post with him
        return lambda f: dock((0.15, 0.0, root(f)[2] + 0.75))

    at_fire = lambda f: (0, 0, 0, 105.0)                                                       # noqa: E731
    walking = lambda f: (0, 0, 0, 80.0)                                                        # noqa: E731
    mount_at = lambda f: (line.x, line.y, MOUNT_T * CLIMB_RISE, POST_YAW)                      # noqa: E731
    climb_at = lambda f: (line.x, line.y, CLIMB_RISE * f / FPS, POST_YAW)                      # noqa: E731
    top_at = lambda f: (line.x, line.y, top, POST_YAW)                                         # noqa: E731
    slide_at = lambda f: (line.x, line.y, lerp(top, DROP, smooth((f - 2) / 10)), POST_YAW)     # noqa: E731
    return {
        "draw_taper": dict(props=[], root=at_fire, cam=dock((0, 0, 0.62), 3.4)),
        "dip_taper": dict(props=[("campfire", (-FIRE / M * math.sin(math.radians(105.0)), FIRE / M * math.cos(math.radians(105.0)), 0), 0.0)], root=at_fire,
                          cam=dock((-0.4, 0, 0.55), 4.2)),
        "walk_shield": dict(props=[], root=walking, cam=dock((0, 0, 0.6), 3.4)),
        "mount": dict(props=post, root=mount_at, cam=near(lambda f: (0, 0, 0.1))),
        "climb": dict(props=post, root=climb_at, cam=near(climb_at), frames=range(round(MOUNT_T * FPS), round(TOP_T * FPS) + 1)),
        "light_lantern": dict(props=post, root=top_at, cam=dock((-0.05, -0.2, 2.05), 5.0)),
        "slide_down": dict(props=post, root=slide_at, cam=near(slide_at)),
        "land": dict(props=post, root=fall, cam=dock((0.3, -0.3, 0.75), 4.6)),
        "fix_hood": dict(props=post, root=lambda f: (spot.x, spot.y, 0, face), cam=dock((spot.x - 0.15, spot.y, 0.8), 4.2)),
        "blow_out": dict(props=post, root=lambda f: (spot.x, spot.y, 0, face), cam=dock((spot.x - 0.15, spot.y, 0.8), 4.2)),
        **weather_sets(),
        **encounters_sets(),
    }


def encounters_sets():
    """Beat 4's clips: him at the middle turned as he stands for them (yaw 66), the camera looking from where the dock
    camera stands as seen from the tip spot (1.60, -1.05)."""
    way = Vector((-1.6, -9.38, 1.72)).normalized()

    def cam(look, far):
        return tuple(Vector(look) + way * far), tuple(look), 72
    spot = lambda f: (0, 0, 0, 66.0)                                                           # noqa: E731
    return {name: dict(props=[], root=spot, cam=cam((0.1, 0, 0.62), 4.6)) for name in ("scurry", "drag_sack", "tip_sack", "line_up", "nudge", "clap")}


def weather_sets():
    """Beat 3's clips: him at the middle turned as he stands for them (facing +X, 8 degrees toward the camera), the
    camera looking from where the dock camera stands as seen from his spot (weather_look.STAGE)."""
    way = Vector((-1.9, -10.13, 1.0)).normalized()

    def cam(look, far):
        return tuple(Vector(look) + way * far), tuple(look), 72
    spot = lambda f: (0, 0, 0, 82.0)                                                           # noqa: E731
    return {"throw_rope": dict(props=[], root=spot, cam=cam((0.15, 0, 0.75), 6.2)),
            "haul_cloud": dict(props=[], root=spot, cam=cam((0.05, 0, 0.6), 4.6)),
            "rain_start": dict(props=[], root=spot, cam=cam((0.05, 0, 0.6), 4.2)),
            "shake_cloud": dict(props=[], root=spot, cam=cam((0.1, 0, 0.65), 4.4)),
            "catch_flake": dict(props=[], root=spot, cam=cam((0.05, 0, 0.6), 4.2)),
            "shoo": dict(props=[], root=spot, cam=cam((0.1, 0, 0.85), 5.4))}


def lantern_at(name, f):
    """How far the lantern is lit at a frame of a clip: lit in light_lantern, dipped and put out by the puffs of blow_out."""
    if name == "light_lantern":
        return 1.0 if f >= CUES[name]["lit"] else 0.0
    if name == "blow_out":
        return 0.0 if f >= PUFFS[1] else 0.35 if PUFFS[0] <= f < PUFFS[0] + 5 else 1.0
    return 1.0 if name in ("slide_down", "land", "fix_hood") else 0.0


class Shoot:
    """The low-poly goblin in the open session (already emptied), on turf under the island's sky, with his taper and
    whatever a clip's set stands round him: poses a frame of a clip and renders it."""

    def __init__(self, fig, names, samples, size):
        import assemble
        self.scene = scene = bpy.context.scene
        scene.render.fps = FPS
        kit.setup_cycles(scene, samples=samples, width=size[0], height=size[1])
        assemble.sky_stage(scene)
        turf = bpy.data.meshes.new("turf")
        turf.from_pydata([(math.cos(k / 24 * TAU) * 7.0, math.sin(k / 24 * TAU) * 7.0, 0.0) for k in range(24)], [], [list(range(24))])
        turf.materials.append(assemble.camp_flat("turf", wa.C["turf"], 0.9))
        scene.collection.objects.link(bpy.data.objects.new("turf", turf))
        self.top, self.rig, self.made = make(names, fig=fig)
        figure = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is not None]
        self.scale = 1.1 / fig.figure_top(figure)
        self.top.scale = (self.scale,) * 3
        with open(os.path.join(KIT, "manifest.json")) as fh:
            self.manifest = json.load(fh)
        self.load, self.cache, self.sets, self.placed = assemble.load, {}, sets(), []
        held = self.load(self.manifest, "taper", "a", self.cache)
        scene.collection.children.link(held)                 # linked whole, so it can ride a bone and its flame be turned upright
        self.taper = next(o for o in held.all_objects if o.parent is None)
        self.flame = next(o for o in held.all_objects if o.type == "EMPTY" and o.name.split(".")[0] == "flame")

    def dress(self, name):
        for o in self.placed:
            bpy.data.objects.remove(o, do_unlink=True)
        self.placed = []
        for slot, at, yaw in self.sets[name]["props"]:
            o = bpy.data.objects.new(slot, None)
            o.instance_type, o.instance_collection = "COLLECTION", self.load(self.manifest, slot, self.manifest["slots"][slot]["default"], self.cache)
            o.location, o.rotation_euler = at, (0, 0, math.radians(yaw))
            self.scene.collection.objects.link(o)
            self.placed.append(o)
        self.cam = self.sets[name]["cam"]
        at, look, lens = self.cam(self.frames(name)[0]) if callable(self.cam) else self.cam
        self.placed.append(kit.add_camera(self.scene, at, look, lens=lens))

    def frames(self, name):
        return list(self.sets[name].get("frames", range(CLIPS[name][1] + (0 if CLIPS[name][2] else 1))))

    def pose(self, name, f):
        n, loops = CLIPS[name][1], CLIPS[name][2]
        x, y, z, yaw = self.sets[name]["root"](f)
        self.top.location, self.top.rotation_euler = (x, y, z), (0, 0, math.radians(yaw))
        if callable(self.cam):                               # a camera that goes with him
            self.scene.camera.location = self.cam(f)[0]
            kit.look_at(self.scene.camera, self.cam(f)[1])
        at = f % n if loops else min(f, n)
        socket, lit = taper_at(name, at)
        t = self.taper                                       # a bone's children hang from its tail, turned as it is: the stick along it
        t.parent, t.parent_type, t.parent_bone = self.rig, "BONE", socket
        t.matrix_parent_inverse = Matrix.Identity(4)
        t.location, t.rotation_euler, t.scale = (0, -self.rig.data.bones[socket].length, 0), (-math.pi / 2, 0, 0), (1 / self.scale,) * 3
        play(self.rig, self.made[name], at)
        wa.glow(taper=1.0 if lit else 0.0, lantern=lantern_at(name, at))
        bpy.context.view_layer.update()
        self.flame.matrix_world = Matrix.Translation(self.flame.matrix_world.translation)      # a flame stands up whatever the stick does
        bpy.context.view_layer.update()

    def render(self, path):
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return path


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def _strips_live(folder, samples, names, cell, fig, per=6):
    import numpy as np
    shoot = Shoot(fig, names, samples, cell)
    os.makedirs(folder, exist_ok=True)
    for name in names:
        shoot.dress(name)
        frames = shoot.frames(name)
        picks = frames[::max(1, math.ceil(len(frames) / (2 * per)))]
        if picks[-1] != frames[-1]:
            picks.append(frames[-1])
        cells = []
        for f in picks:
            shoot.pose(name, f)
            path = shoot.render(os.path.join(kit.OUT, "work", f"strip_{name}_{f:03d}.png"))
            cells.append(_pixels(path))
            os.remove(path)
        cells += [np.ones_like(cells[0])] * (-len(cells) % per)
        rows = [np.concatenate(cells[i:i + per], axis=1) for i in range(0, len(cells), per)]
        full = np.concatenate(rows[::-1], axis=0)
        img = bpy.data.images.new("strip", full.shape[1], full.shape[0], alpha=False)
        img.pixels.foreach_set(full.ravel())
        out = os.path.join(folder, f"strip_{name}.png")
        img.filepath_raw, img.file_format = out, "PNG"
        img.save()
        wide = min(full.shape[1], 1600)
        img.scale(wide, round(wide * full.shape[0] / full.shape[1]))
        img.filepath_raw, img.file_format = out[:-4] + "_small.jpg", "JPEG"
        img.save()
        bpy.data.images.remove(img)
        print("WROTE", out, "frames", picks)


def stills(folder, samples, names, frames, size, fig, face=False):
    """Single frames of Beat 2's clips in their sets, large, in the open session: for a close look at a pose, or with
    `face` at his head from the same side."""
    shoot = Shoot(fig, names, samples, size)
    os.makedirs(folder, exist_ok=True)
    for name in names:
        shoot.dress(name)
        for f in frames:
            shoot.pose(name, f)
            if face:
                bone = shoot.rig.pose.bones["head"]
                cam, head = shoot.scene.camera, shoot.rig.matrix_world @ bone.tail
                if face == "front":     # from where he is looking, a little to one side
                    turn = shoot.rig.matrix_world.to_3x3() @ bone.matrix.to_3x3() @ bone.bone.matrix_local.to_3x3().inverted()
                    cam.location = head + (turn @ Vector((0.35, -1, 0.1))).normalized() * 1.5
                else:
                    cam.location = head + (cam.location - head).normalized() * 1.5
                kit.look_at(cam, head)
            out = shoot.render(os.path.join(folder, f"frame_{name}_{f:03d}{'_face' if face else ''}.png"))
            img = bpy.data.images.load(out)
            img.scale(*img.size)                             # reads it in, so it can be saved again
            img.file_format, img.filepath_raw = "JPEG", out[:-4] + "_small.jpg"
            img.save()
            bpy.data.images.remove(img)
            print("WROTE", out)


def _reel_live(folder, samples, names, size, fig):
    """Every frame of the clips asked for, as numbered stills: frame files sort into the order of CLIPS whichever clips a
    run renders, so the reel can be rendered a few clips at a time and put together afterwards."""
    shoot = Shoot(fig, names, samples, size)
    os.makedirs(folder, exist_ok=True)
    order = [n for n in CLIPS if n in shoot.sets]
    for name in names:
        shoot.dress(name)
        frames = shoot.frames(name)
        if CLIPS[name][2] and "frames" not in shoot.sets[name]:
            frames = frames * 2                              # a loop in place goes round twice
        for i, f in enumerate(frames[:-1] if not CLIPS[name][2] else frames):
            shoot.pose(name, f)
            shoot.render(os.path.join(folder, f"reel_{order.index(name):02d}_{name}_{i:03d}.png"))
        print("WROTE", name, len(frames), "frames in", folder)


def strip(out, samples=24, names=("greet", "walk", "cheer"), cell=(240, 340), fig=None, live=False):
    """`live`: in the open session, which must not be reset, with `fig` the module that builds him: `out` is then a
    folder, and each of Beat 2's clips named gets a strip of its own there, in its set (sets)."""
    if live:
        return _strips_live(out, samples, names, cell, fig)
    scene = kit.reset()
    scene.render.fps = FPS
    _table(scene, samples, *cell)
    top, rig, made = make(names)
    base = gm.mini_base(top, 0.95)
    base.location = (0, 0, 0.26)
    kit.add_camera(scene, (5.2, -11.5, 4.6), (0, 0, 1.78), lens=118, fstop=1.2, focus=(0, 0, 1.4))
    scene.camera.data.sensor_width = 36
    rows = []
    for name in names:
        n = CLIPS[name][1]
        picks = [f % n for f in range(0, 48, 4)]
        cells = []
        for f in picks:
            play(rig, made[name], f)
            scene.render.filepath = os.path.join(kit.OUT, "work", f"strip_{name}_{f:03d}.png")
            bpy.ops.render.render(write_still=True)
            cells.append(scene.render.filepath)
        rows.append(cells)
    import numpy as np
    bands = []
    for cells in rows:
        row = []
        for p in cells:
            img = bpy.data.images.load(p)
            w, h = img.size
            a = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            row.append(a.reshape(h, w, 4))
        bands.append(np.concatenate(row, axis=1))
    full = np.concatenate(bands[::-1], axis=0)
    new = bpy.data.images.new("strip", full.shape[1], full.shape[0], alpha=False)
    new.pixels.foreach_set(full.ravel())
    new.filepath_raw = out
    new.file_format = "PNG"
    new.save()
    print("WROTE", out)


def reel(out, samples=40, names=None, size=(540, 720), fig=None, live=False):
    """`live`: in the open session, which must not be reset: `out` is then a folder of numbered stills of Beat 2's
    clips (those named, or all of them), each in its set, for an encoder to put together."""
    if live:
        return _reel_live(out, samples, names or [n for n in CLIPS if n in sets()], size, fig)
    scene = kit.reset()
    scene.render.fps = FPS
    tabletop = _table(scene, samples, 1280, 720)
    top, rig, made = make()
    base = gm.mini_base(top, 0.95)
    base.location = (0, 0, 0.26)
    track = rig.animation_data.nla_tracks.new()
    plan = [("idle_alive", 1), ("greet", 1), ("walk", 2), ("haul_rope", 1), ("pick_up", 1), ("cheer", 1)]
    at = 0
    marks = []
    for name, times in plan:
        n = CLIPS[name][1]
        st = track.strips.new(name, at, made[name])
        if hasattr(st, "action_slot") and len(made[name].slots):
            st.action_slot = made[name].slots[0]
        st.action_frame_start, st.action_frame_end = 0, n
        st.repeat = times
        st.extrapolation = "NOTHING"
        marks.append((name, at, at + n * times))
        at += n * times

    def only_between(o, first, last):
        for f, hidden in ((0, True), (first, False), (last, True)):
            if f == 0 and first == 0:
                continue
            o.hide_render = hidden
            o.keyframe_insert("hide_render", frame=f)

    for name, first, last in marks:
        before = set(bpy.data.objects)
        side = name == "haul_rope"
        paper = tabletop.tag(scene, name.replace("_", " "), (-2.7, -0.4, 0) if side else (0.2, -2.6, 0), rot_z=-math.pi / 2 if side else 0.0, size=0.85)
        paper.scale.x = 0.36 * len(name) + 0.7
        for o in [x for x in bpy.data.objects if x not in before]:
            only_between(o, first, last)
        if name == "haul_rope":         # the rope he is hauling on, running off toward the island
            start = Vector((0, 0, 0.32)) + ROPE_FROM - ROPE_ALONG * 0.55
            rope = gm.tube("reel_rope", [start + ROPE_ALONG * d for d in (0, 0.5, 3, 9, 16)], 0.022,
                           gm.painted("gm_rope", color=gm.C["rope"], edge=0.6, edge_r=0.01, wash_dist=0.04, grain=0.4), seg=8)
            only_between(rope, first, last)
    profile = kit.add_camera(scene, (-13.4, -3.4, 3.9), (0, -0.5, 1.6), lens=58, fstop=1.4, focus=(0, 0, 1.4))      # the pull reads from the side
    profile.data.sensor_width = 36
    front = kit.add_camera(scene, (5.6, -12.6, 4.4), (0.1, -0.2, 1.72), lens=58, fstop=1.4, focus=(0, 0, 1.4))
    front.data.sensor_width = 36
    for name, first, last in marks:
        mark = scene.timeline_markers.new(name, frame=first)
        mark.camera = profile if name == "haul_rope" else front
    scene.render.use_persistent_data = True
    scene.frame_start, scene.frame_end = 0, at - 1
    r = scene.render
    try:
        if hasattr(r.image_settings, "media_type"):
            r.image_settings.media_type = "VIDEO"
        r.image_settings.file_format = "FFMPEG"
        r.ffmpeg.format = "MPEG4"
        r.ffmpeg.codec = "H264"
        r.ffmpeg.constant_rate_factor = "HIGH"
        r.ffmpeg.gopsize = 12
        r.filepath = out
        bpy.ops.render.render(animation=True)
        print("WROTE", out, "frames", at)
    except Exception as err:        # no video writer in this build: leave numbered stills
        print("VIDEO FAILED", err)
        r.image_settings.file_format = "PNG"
        r.filepath = out.replace(".mp4", "_")
        bpy.ops.render.render(animation=True)
        print("WROTE frames", r.filepath)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "build":
        build()
    elif args[0] == "strip":
        strip(os.path.abspath(args[1]), int(args[2]) if len(args) > 2 else 24, tuple(args[3].split(",")) if len(args) > 3 else ("greet", "walk", "cheer"))
    elif args[0] == "reel":
        reel(os.path.abspath(args[1]), int(args[2]) if len(args) > 2 else 40)
