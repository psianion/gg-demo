"""The five at the table: how each sits, what their hands do, a resting loop each and the short acts the room needs.

Everything is written in the person's own seat space (metres; they face -y, +x is their left, the table's top at 0.75)
or at a place in the room (room_v2's axes) turned into it. Each hand is led by what it touches: a finger's end, a
pinch, the palm. The arm follows, the elbow resting on the table where it can.
"""
import importlib
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clip_core_v4 as c4

importlib.reload(c4)
from clip_core_v4 import BASE, G, GRIP, R3, V, about, aimed, axes, elbow_at, fingers, smooth, spring, track, twist_of, wave  # noqa: E402

TOP = 0.75
SEAT = dict(gm=((-0.78, -0.70), (-0.10, -0.26)), p1=((-0.66, 0.59), (0, 0.1)), p2=((-0.24, 0.87), (0, 0.1)), p3=((0.24, 0.87), (0, 0.1)), p4=((0.66, 0.59), (0, 0.1)))
LAP_WAS = (-0.10, -0.26)                                     # where room_v2 stands the laptop: the middle of its base, facing -y
LAPTOP = dict(at=(-0.26, -0.33), yaw=-25.0)                  # where it stands here, and how far it is turned, in degrees
LAP_SIZE = (0.32, 0.22)                                      # its base: width, depth
LAP_M = Matrix.Translation((*LAPTOP["at"], 0)) @ Matrix.Rotation(math.radians(LAPTOP["yaw"]), 4, "Z")          # its own axes, the table top at 0.75
LAP_IN = LAP_M.inverted()
LAMP_WAS = (-0.39, 0.16)                                     # the lamp's foot in room_v2
LAMP = dict(at=(0.42, -0.22), turn=213.0, scale=0.7)         # its foot here, how far it is turned from there, its size
TUCK = ("p2", "p3")
PAD = 0.7707                                                 # the top of its trackpad
PLACES = dict(screen=tuple(LAP_M @ V((0, 0.133, 0.87))), gm=(-0.68, -0.62, 1.04), p1=(-0.52, 0.49, 1.03), p2=(-0.21, 0.80, 1.05), p3=(0.20, 0.80, 1.04), p4=(0.58, 0.52, 1.05), dice=(0.20, 0.32, 0.76), bowl=(0.30, 0.10, 0.79),
              us=(-0.55, -1.40, 1.08))


def seat(who):
    (x, y), look = SEAT[who]
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(look[0] - x, -(look[1] - y)), 4, "Z")


# ---------------------------------------------------------------- one performance
class Act:
    """Tracks in, posed bones out. `body`: {channel: [(frame, values)]}; `look`: [(frame, place)]; `hands`: {side: [(frame,
    where, shape)]}. `more(f)` may add to the hands' places: {side: (offset, (pitch, roll, yaw))}."""
    WIDTH = dict(root=6, spine=3, chest=3, tilt=3, shrug=4, brow=2, jaw=1, lid=1)

    def __init__(self, who, n, loop=False, body=None, look=None, hands=None, more=None, breaths=4, breath=1.0, seed=0, head=0.72, lively=1.0, still=(), curl=None):
        self.__dict__.update(locals())
        self.R = c4.Rest(bpy.data.objects[f"v3_{who}_rig"])
        self.S = seat(who)
        self.Si = self.S.inverted()

    def here(self, p):
        return self.Si @ V(PLACES[p] if isinstance(p, str) else p)

    def solve(self):
        n, loop = self.n, self.loop
        ch = {}
        for k, w in self.WIDTH.items():
            keys = (self.body or {}).get(k) or [(0, (0,) * w)]
            x = track(keys, n, loop)
            hz, z = dict(root=(1.3, 0.85), spine=(1.7, 0.8), chest=(1.9, 0.75), tilt=(1.8, 0.7), shrug=(2.6, 0.8)).get(k, (4.0, 1.0))
            ch[k] = spring(x, hz, z, loop)
        rnd = np.random.default_rng(self.seed + 11)
        a, b = rnd.uniform(0, math.tau, 6), rnd.uniform(0.75, 1.0, 3)
        fade = np.ones(n + 1) if loop else smooth(np.minimum(np.arange(n + 1) / 10, (n - np.arange(n + 1)) / 10))
        # breath: never two alike (its pace and depth drift over the loop), always nought at the loop's ends
        t = np.arange(n + 1) / n
        ph = math.tau * self.breaths * t + (0.5 * np.sin(math.tau * t) if self.breaths > 1 else 0)
        breath = (0.5 - 0.5 * np.cos(ph)) ** 0.8 * (0.86 + 0.14 * np.cos(math.tau * t + 1.0)) * self.breath
        drift = [(wave(n, 1, a[i]) * 0.6 + wave(n, 2, a[i + 3]) * 0.4) * b[i] * fade * self.lively for i in range(3)]
        # the look: the eyes go first and fast, the head comes after and only most of the way
        look = self.look or [(0, "screen")]
        P = [(f, self.here(p)) for f, p in look]
        quick = []
        for (f, p), prev in zip(P, [P[-1] if loop else P[0]] + P[:-1]):
            if f > 0:
                quick.append((f, prev[1]))
            quick.append((f + (3 if f > 0 else 0), p))
        if loop:
            quick = [q for q in quick if q[0] < n]
            quick.append((n - 0.01, P[-1][1]))
        aim = track(quick, n) if len(quick) > 1 else np.repeat(np.array(P[0][1])[None], n + 1, 0)
        if loop and len(P) > 1:                              # back to the first look over the loop's end
            aim[-4:] = [np.array(P[-1][1].lerp(P[0][1], u)) for u in (0.25, 0.6, 0.9, 1.0)]
            aim[0] = P[0][1]
        pivot = np.array([0, -0.06, 1.04])
        d = aim - pivot
        yaw, pit = np.degrees(np.arctan2(d[:, 0], -d[:, 1])), np.degrees(np.arctan2(-d[:, 2], np.hypot(d[:, 0], d[:, 1])))
        late = np.vstack([np.repeat([[yaw[0], pit[0]]], 2, 0) if not loop else np.stack([yaw[-3:-1], pit[-3:-1]], 1), np.stack([yaw, pit], 1)[:-2]])
        head = spring(late * self.head, 1.5, 0.82, loop)
        shapes = {s: c4.finger_track([(f, g) for f, _, g in ks], n, loop) for s, ks in self.hands.items()}
        out = {b: [] for b in self.R.bones}
        # twice through: the first finds which way each elbow swings, the second has it swing without a jump
        self.swing, self.eased, self.fault = {s: np.zeros(n + 1) for s in "lr"}, None, dict(reach=0.0, bend=0.0, under=0.0, at={})
        for f in range(n + 1):
            self.pose(f, ch, breath[f], [x[f] for x in drift], head[f], aim[f], shapes)
        self.eased = {}
        for s, a in self.swing.items():
            a, m = np.unwrap(a), 18
            p = np.concatenate([a[n - m:n] - (a[n] - a[0]), a, a[1:m + 1] + (a[n] - a[0])]) if loop else np.pad(a, m, mode="edge")
            for wide in (2.4, 3.2, 4.2, 5.4, 6.5):
                w = np.exp(-0.5 * (np.arange(-m, m + 1) / wide) ** 2)
                self.eased[s] = np.convolve(p, w / w.sum(), "valid")
                if np.abs(np.diff(self.eased[s])).max() < math.radians(13):
                    break
        self.turned = {}
        self.poses, self.fault = [], dict(reach=0.0, bend=0.0, under=0.0, at={})
        for f in range(n + 1):
            pose = self.pose(f, ch, breath[f], [x[f] for x in drift], head[f], aim[f], shapes)
            self.poses.append(pose)
            for b in out:
                out[b].append(self.R.basis(pose, b))
        import clip_rolls_v4 as cr
        for b in out:                                        # eyes and lids go fast, but over a few frames
            if b.split(".")[0] in ("eye", "lid", "lid_low"):
                out[b] = [q.to_matrix().to_4x4() for q in cr.ease_quats([m.to_quaternion() for m in out[b]], 27.0, loop)]
        self.ch, self.shapes = ch, shapes
        return out

    def pose(self, f, ch, br, dr, head, aim, shapes):
        R, pose = self.R, {}
        x = ch["root"][f]
        root = R.m["root"].copy()
        root.translation += V(x[:3])
        pose["root"] = about(root, R3(x[3] + 0.5 * dr[0], x[4] + 0.8 * dr[1], x[5]))
        pose["spine"] = about(R.inherit(pose, "spine"), R3(*(ch["spine"][f] + (-0.7 * br + 0.3 * dr[0], 0.5 * dr[1], 0.5 * dr[2]))))
        pose["chest"] = about(R.inherit(pose, "chest"), R3(*(ch["chest"][f] + (-1.5 * br, 0.4 * dr[1], 0.8 * dr[2]))))
        ti = ch["tilt"][f]
        want = R3(0, 0, head[0] + ti[2] + 0.8 * dr[2]) @ R3(head[1] + ti[0] + 0.5 * br + 0.7 * dr[0], ti[1] + 0.7 * dr[1], 0)
        up = R.inherit(pose, "neck")
        turn = (pose["chest"].to_3x3() @ R.m["chest"].to_3x3().inverted()).to_quaternion().slerp(want.to_quaternion(), 0.5).to_matrix()
        nk = turn.to_4x4() @ R.m["neck"].to_3x3().to_4x4()
        nk.translation = up.translation
        pose["neck"] = nk
        hd = (want @ R.m["head"].to_3x3()).to_4x4()
        hd.translation = R.inherit(pose, "head").translation
        pose["head"] = hd
        for b in ("jaw", "brow.l", "brow.r", "lid.l", "lid.r", "lid_low.l", "lid_low.r", "eye.l", "eye.r"):
            pose[b] = R.inherit(pose, b)
        jaw, brow, lid = ch["jaw"][f][0], ch["brow"][f], ch["lid"][f][0]
        turned = hd.to_3x3() @ R.m["head"].to_3x3().inverted()
        pose["jaw"] = about(pose["jaw"], turned @ R3(jaw) @ turned.inverted())
        down = 0.0
        for s, sg in (("l", 1), ("r", -1)):
            e = pose[f"eye.{s}"]
            w = turned.inverted() @ (V(aim) - e.translation)
            ey = max(-26, min(26, math.degrees(math.atan2(w.x, -w.y))))
            ep = max(-14, min(20, math.degrees(math.atan2(-w.z, math.hypot(w.x, w.y)))))
            down = max(0.0, ep)
            pose[f"eye.{s}"] = about(e, turned @ R3(ep, 0, ey) @ turned.inverted())
            pose[f"lid.{s}"] = about(pose[f"lid.{s}"], turned @ R3(0.75 * down + lid) @ turned.inverted())
            pose[f"lid_low.{s}"] = about(pose[f"lid_low.{s}"], turned @ R3(0.35 * down - 0.25 * lid) @ turned.inverted())
            m = about(pose[f"brow.{s}"], turned @ Matrix.Rotation(math.radians(-0.5 * brow[0 if s == "l" else 1] * sg), 3, "Y") @ turned.inverted())
            m.translation += turned @ V((0, 0, 0.0008 * brow[0 if s == "l" else 1]))
            pose[f"brow.{s}"] = m
        torso = pose["chest"].to_3x3() @ R.m["chest"].to_3x3().inverted()
        extra = self.more(f) if self.more else {}
        for s, sg in (("l", 1), ("r", -1)):
            self.arm(pose, f, s, sg, ch, br, torso, turned, shapes, extra.get(s))
        return pose

    def where(self, h, pose, spots, s, torso, turned):
        """A hand's key as the wrist's place and turn."""
        space = h.get("space", "seat")
        d, u, at, pole = V(h["d"]), V(h["u"]), V(h["at"]), V(h.get("pole", (0.5 if s == "l" else -0.5, 0.2, -0.6)))
        if space == "room":
            m3 = self.Si.to_3x3()
            at = self.Si @ at
            if h.get("way") != "seat":
                d, u = m3 @ d, m3 @ u
        elif space in ("head", "chest"):
            t = turned if space == "head" else torso
            o = pose[space].translation
            at, d, u = o + t @ (at - self.R.m[space].translation), t @ d, t @ u
        zk = h.get("zk", 0.0)
        if zk and self.who in TUCK:                          # the middle two have no room for their elbows on the table: they hang at their sides
            pole, zk = V((0.10 if s == "l" else -0.10, 0.45, -0.85)) if space != "head" else V((0.10 if s == "l" else -0.10, -0.45, -0.85)), 0.0
        q = axes(d, u) @ self.R.hand[s].inverted()
        return at - q @ spots[h.get("by", "palm")], q.to_quaternion(), pole, h.get("z", TOP + 0.045), zk, h.get("table", 0.0), float("plant" in h)

    def arm(self, pose, f, s, sg, ch, br, torso, turned, shapes, extra):
        R, ks = self.R, self.hands[s]
        g = shapes[s][f]
        if self.curl:
            g = g + self.curl(f, s)
        spots = R.spots(s, g)
        if self.loop and ks[-1][0] < self.n:
            ks = ks + [(self.n, ks[0][1], ks[0][2])]
        i = max(k for k in range(len(ks)) if ks[k][0] <= f)
        A = self.where(ks[i][1], pose, spots, s, torso, turned)
        if i + 1 < len(ks) and ks[i + 1][1] is not ks[i][1]:
            u = float(smooth((f - ks[i][0]) / (ks[i + 1][0] - ks[i][0])))
            if u > 0:
                B = self.where(ks[i + 1][1], pose, spots, s, torso, turned)
                qb = B[1] if A[1].dot(B[1]) >= 0 else -B[1]
                lift = ks[i + 1][1].get("arc", V((0, 0, min(0.03, 0.3 * (B[0] - A[0]).length))))
                uq = float(smooth((f - ks[i][0]) / (ks[i + 1][0] - ks[i][0]) * 1.12 - 0.06))      # the wrist turns a touch late and settles early
                A = (A[0].lerp(B[0], u) + V(lift) * math.sin(math.pi * u), A[1].slerp(qb, uq), A[2].lerp(B[2], u)) + tuple(a + (b - a) * u for a, b in zip(A[3:], B[3:]))
        at, q, pole, z, zk, onto, plant = A
        q3 = q.to_matrix()
        if extra:
            at, q3 = at + V(extra[0]), R3(*extra[1]) @ q3
        # the hand rests on what is under it, and never goes into it
        low, S = 9.0, self.S
        for k, p in spots.items():
            if k in ("pinch", "palm"):
                continue
            w = at + q3 @ p
            r = 0.0075 if "." not in k and k != "wrist" else 0.010 if k[-1] in "23" else 0.013 if k != "wrist" else 0.018
            o = S @ w
            if math.hypot(o.x, o.y) > 0.60:
                continue
            top = TOP
            q_ = LAP_IN @ o
            ex, ey = LAP_SIZE[0] / 2 - abs(q_.x), LAP_SIZE[1] / 2 - abs(q_.y)
            top += (PAD - TOP) * float(smooth(min(ex, ey) / 0.02 + 1.0))
            low = min(low, w.z - r - top)
        if low < 9:
            at = at - V((0, 0, low if low < 0 else low * onto))
            self.fault["under"] = max(self.fault["under"], -low)
        up = R.inherit(pose, f"upperarm.{s}")
        shr = ch["shrug"][f]
        i0 = 0 if s == "l" else 2
        up.translation += torso @ V((0, -shr[i0 + 1], shr[i0] + 0.0035 * br))
        a, b = R.arm[s]
        start = up.translation.copy()
        if plant > 0:                                        # the elbow stands on the table: the forearm swings about it, the shoulder gives
            E = V(next(h["plant"] for _, h, _ in ks if "plant" in h))
            z = max(-0.98 * b, min(0.98 * b, at.z - E.z))      # it slides on the wood as far as it must for the hand to stay where it is
            out = V((E.x - at.x, E.y - at.y, 0)).normalized() * math.sqrt(b * b - z * z)
            E = V((at.x + out.x, at.y + out.y, at.z - z))
            give = (E + (start - E).normalized() * a - start) * plant
            if give.length > self.fault.get("give", 0.0):
                self.fault["give"], self.fault["at"]["give"] = give.length, f
            up.translation += give
            start += give
            pole = pole.lerp(E - start, plant)
        v = at - start
        over = v.length - (a + b) * 0.995
        if over > 0:                                         # a shoulder follows a hand that goes far
            step = v.normalized() * min(over, 0.035)
            up.translation += step
            start += step
            if over > 0.035:
                self.fault["reach"] = max(self.fault["reach"], over - 0.035)
                self.fault["at"]["reach " + s] = f
        elbow, wrist = elbow_at(start, at, a, b, pole, z, zk)
        u = (wrist - start).normalized()
        e1 = V((0.75 * sg, 0.25, -0.62))
        e1 = (e1 - u * e1.dot(u)).normalized()
        e2, m = u.cross(e1), start + u * (elbow - start).dot(u)
        if self.eased is None:
            self.swing[s][f] = math.atan2((elbow - m).dot(e2), (elbow - m).dot(e1))
        else:
            phi = self.eased[s][f]
            elbow = m + (e1 * math.cos(phi) + e2 * math.sin(phi)) * (elbow - m).length
        pose[f"upperarm.{s}"] = aimed(up, elbow - start)
        fore = aimed(R.inherit(pose, f"lowerarm.{s}"), wrist - elbow)
        w0 = R.m[f"wrist.{s}"].to_3x3()
        hand = q3 @ w0
        rel = (fore.to_3x3() @ R.rel[f"wrist.{s}"].to_3x3()).inverted() @ hand
        tw = twist_of(rel.to_quaternion())
        if self.eased is not None:
            tw += math.tau * round((self.turned.get(s, tw) - tw) / math.tau)
            self.turned[s] = tw
        own, near = abs(tw) * 0.65, math.radians(70)          # a forearm rolls no further than some 84 degrees: the wrist has the rest
        own = own if own < near else near + math.radians(14) * math.tanh((own - near) / math.radians(14))
        fore = fore @ Matrix.Rotation(math.copysign(own, tw), 4, "Y")
        pose[f"lowerarm.{s}"] = fore
        m = hand.to_4x4()
        m.translation = R.inherit(pose, f"wrist.{s}").translation
        pose[f"wrist.{s}"] = m
        bend = math.degrees((wrist - elbow).angle(q3 @ (R.hand[s] @ V((0, 1, 0)))))
        if bend > self.fault["bend"]:
            self.fault["bend"], self.fault["at"]["bend"] = bend, (s, f)
        pose[f"hand.{s}"] = R.inherit(pose, f"hand.{s}")
        for bn, qf in fingers(R.m, s, g).items():
            pose[bn] = R.inherit(pose, bn) @ qf.to_matrix().to_4x4()


def seal(first, frames, a=5, b=9):
    """An act starts and ends in the pose the resting loop starts from."""
    n = len(next(iter(frames.values()))) - 1
    for bone, ms in frames.items():
        z = first[bone]
        zq, zt = z.to_quaternion(), z.translation
        for f in range(n + 1):
            u = float(smooth(f / a)) * float(smooth((n - f) / b))
            if u < 1:
                q = ms[f].to_quaternion()
                q = q if q.dot(zq) >= 0 else -q
                m = zq.slerp(q, u).to_matrix().to_4x4()
                m.translation = zt.lerp(ms[f].translation, u)
                ms[f] = m


# ---------------------------------------------------------------- the things they touch
def isles(src):
    """The middle of every loose piece of a mesh."""
    up = list(range(len(src.data.vertices)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for e in src.data.edges:
        up[root(e.vertices[0])] = root(e.vertices[1])
    out = {}
    for v in src.data.vertices:
        out.setdefault(root(v.index), []).append(v.co)
    return [sum(c, V()) / len(c) for c in out.values()]


def part_out(src, name, inside):
    """A mesh of ours made of the loose pieces of an existing one that `inside` picks (or all it does not)."""
    bm = bmesh.new()
    bm.from_mesh(src.data)
    seen, gone = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        isle, todo = [], [v]
        seen.add(v)
        while todo:
            w = todo.pop()
            isle.append(w)
            for e in w.link_edges:
                o = e.other_vert(w)
                if o not in seen:
                    seen.add(o)
                    todo.append(o)
        c = sum((w.co for w in isle), V()) / len(isle)
        if not inside(c):
            gone += isle
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if me.validate():
        raise RuntimeError(name + " needed mending")
    for m in src.data.materials:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    c4.coll().objects.link(o)
    return o


HELD = dict(mug=("snacks", (-0.33, 0.20), 0.066), pencil=("sheets", (0.10, 0.475), 0.105), die=("sheets", (-0.30, 0.46), 0.017), crisp=None)


MOVED = ((-0.475, 0.335), (-0.50, 0.10))                     # p1's red mug stands where her chest comes when she leans in: from, to


GREEN = ((-0.400, -0.300), (-0.44, -0.10))                   # the GM's green mug stands where the laptop comes: from, to


def the_crisp():
    """The middle of the crisp p4 takes: the one on his own side of the bowl, so that he need not reach across his face."""
    return min(isles(bpy.data.objects["v2_room_snacks"]), key=lambda c: (c - V((0.3445, 0.1395, 0.7984))).length)


def lamp_place():
    """What takes the lamp from where room_v2 has it to its place here."""
    return Matrix.Translation((*LAMP["at"], TOP)) @ Matrix.Rotation(math.radians(LAMP["turn"]), 4, "Z") @ Matrix.Scale(LAMP["scale"], 4) @ Matrix.Translation((-LAMP_WAS[0], -LAMP_WAS[1], -TOP))


def room():
    """The table and all on it, with the mug, the pencil and the die that somebody holds taken out as pieces of their own."""
    c4.drop("v4_act_room")
    col, objs = c4.coll(), {}
    B = Matrix.Translation(BASE)
    src = {k: bpy.data.objects["v2_room_" + k] for k in ("table", "laptop", "lamp", "sheets", "snacks")}
    for k in ("table", "laptop", "lamp"):
        o = bpy.data.objects.new("v4_act_room_" + k, src[k].data)
        col.objects.link(o)
        o.matrix_world = B @ dict(laptop=LAP_M @ Matrix.Translation((-LAP_WAS[0], -LAP_WAS[1], 0)), lamp=lamp_place()).get(k, Matrix.Identity(4))
        objs[k] = o
    near = lambda c, k: math.hypot(c.x - HELD[k][1][0], c.y - HELD[k][1][1]) < HELD[k][2]      # noqa: E731
    pen = lambda c: near(c, "pencil") and abs((c.x - 0.10) * math.sin(math.radians(64)) - (c.y - 0.475) * math.cos(math.radians(64))) < 0.004 and c.z > TOP + 0.0045 and c.z < TOP + 0.006      # noqa: E731
    die = lambda c: near(c, "die") and c.z > TOP + 0.008                                      # noqa: E731
    red = lambda c: math.hypot(c.x - MOVED[0][0], c.y - MOVED[0][1]) < 0.066                   # noqa: E731
    green = lambda c: math.hypot(c.x - GREEN[0][0], c.y - GREEN[0][1]) < 0.066                 # noqa: E731
    objs["snacks"] = part_out(src["snacks"], "v4_act_room_snacks", lambda c: not near(c, "mug") and not red(c) and not green(c))
    objs["green"] = part_out(src["snacks"], "v4_act_room_green", green)
    objs["green"].matrix_world = B @ Matrix.Translation((GREEN[1][0] - GREEN[0][0], GREEN[1][1] - GREEN[0][1], 0))
    objs["red"] = part_out(src["snacks"], "v4_act_room_red", red)
    objs["red"].matrix_world = B @ Matrix.Translation((MOVED[1][0] - MOVED[0][0], MOVED[1][1] - MOVED[0][1], 0))
    objs["mug"] = part_out(src["snacks"], "v4_act_room_mug", lambda c: near(c, "mug"))
    objs["sheets"] = part_out(src["sheets"], "v4_act_room_sheets", lambda c: not pen(c) and not die(c))
    objs["pencil"] = part_out(src["sheets"], "v4_act_room_pencil", pen)
    objs["die"] = part_out(src["sheets"], "v4_act_room_die", die)
    top = the_crisp()
    objs["crisp"] = part_out(src["snacks"], "v4_act_room_crisp", lambda c: (c - top).length < 1e-5)
    objs["crisp"].data.transform(Matrix.Translation(-top))
    for k in ("snacks", "sheets", "mug", "pencil", "die", "crisp"):
        objs[k].matrix_world = B
        print("PROP", k, len(objs[k].data.vertices))
    # their own middles: the mug stands on its foot, the pencil's point is at +x, the die turns about its middle
    objs["mug"].data.transform(Matrix.Rotation(math.radians(-100), 4, "Z") @ Matrix.Translation((0.33, -0.20, -TOP)))
    objs["pencil"].data.transform(Matrix.Rotation(math.radians(-64), 4, "Z") @ Matrix.Translation((-0.10, -0.475, -TOP - 0.0052)))
    objs["die"].data.transform(Matrix.Translation((0.30, -0.46, -TOP - 0.014)))
    return objs


def hang(prop, rig, bone, M):
    """A thing carried by a bone: M is its place in the bone's own axes (its head, not its tail)."""
    prop.parent, prop.parent_type, prop.parent_bone = rig, "BONE", bone
    prop.matrix_parent_inverse = Matrix.Translation((0, -rig.data.bones[bone].length, 0))
    prop.matrix_basis = M


# ---------------------------------------------------------------- what may not touch what
MUGS = dict(mug_r=MOVED[1], mug_t=(0.375, 0.400), mug_p=(0.505, 0.195), mug_g=GREEN[1])


def clash(act):
    """How deep a hand or a sleeve goes into a mug, the lamp, the laptop's lid, the head, or the other hand: {what: (metres, frame)}."""
    R, S, out = act.R, act.S, {}

    def say(k, depth, f):
        if depth > 0.004 and depth > out.get(k, (0, 0))[0]:
            out[k] = (round(depth, 3), f)
    lid = math.radians(15)
    for f, p in enumerate(act.poses):
        pts = {}
        for s in "lr":
            a = [(p[f"{n}.{k}.{s}"].translation, 0.009) for n in c4.FINGERS + ("thumb",) for k in (1, 2, 3)]
            a += [(p[f"{n}.3.{s}"] @ V((0, R.len[f"{n}.3.{s}"], 0)), 0.006) for n in c4.FINGERS + ("thumb",)]
            pts[s] = a
            e, w = p[f"lowerarm.{s}"].translation, p[f"wrist.{s}"].translation
            arm = [(e.lerp(w, k / 6), 0.036 - 0.010 * k / 6) for k in range(7)]
            for q, r in a + arm:
                o = S @ q
                for m, (x, y) in MUGS.items():
                    if o.z < TOP + 0.078 + r * 0.7:
                        say(f"{s} {m}", 0.037 + r - math.hypot(o.x - x, o.y - y), f)
                say(f"{s} lamp post", 0.012 + r - math.hypot(o.x - LAMP["at"][0], o.y - LAMP["at"][1]), f) if o.z < TOP + 0.31 * LAMP["scale"] else None
                d = LAP_IN @ o - V((0, 0.11, TOP + 0.016))
                along, off = d.y * math.sin(lid) + d.z * math.cos(lid), d.y * math.cos(lid) - d.z * math.sin(lid)
                if abs(d.x) < 0.155 and 0 < along < 0.205:
                    say(f"{s} lid", 0.004 + r - abs(off), f)
            t = (p["head"].to_3x3() @ R.m["head"].to_3x3().inverted()).inverted()
            for q, r in a:
                h = t @ (q - p["head"].translation) - V((0, -0.010, 0.085))
                k = math.sqrt((h.x / 0.088) ** 2 + (h.y / 0.112) ** 2 + (h.z / 0.115) ** 2)
                say(f"{s} head", (1 - k) * 0.09 + r * 0.5, f)
        say("hands", max(ra + rb - (qa - qb).length for qa, ra in pts["l"] for qb, rb in pts["r"]), f)
    return out


def steps(act):
    """The most any bone of an arm turns in one frame, in degrees, and where."""
    worst = (0, "", 0)
    for f in range(1, len(act.poses)):
        for b in ("upperarm.l", "lowerarm.l", "wrist.l", "upperarm.r", "lowerarm.r", "wrist.r", "head", "chest"):
            a = math.degrees(act.poses[f][b].to_quaternion().rotation_difference(act.poses[f - 1][b].to_quaternion()).angle)
            a = min(a, 360 - a)
            worst = max(worst, (round(a, 1), b, f))
    return worst
