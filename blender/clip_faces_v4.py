"""Short clips of the face alone, for every rig, and the goblin's resting clips.

A face clip keys only the bones of the face and starts and ends at rest, so the page can lay it over anything else.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clip_core_v4 as c4
import clip_hands_v4 as ch
import clip_table_v4 as tb

from clip_core_v4 import G, V, smooth, spring, track  # noqa: E402

JAW = dict(goblin=17, fighter=19)
WHO = ("goblin",) + c4.PARTY + c4.TABLE


MEASURED = dict(goblin=39, bard=46, fighter=45, monk=47, warlock=47, gm=48, p1=48, p2=48, p3=48, p4=48)      # where the lids shut on the v4 heads, read in the kit's files by who built them


def lids(who):
    """How far the upper lid turns to meet the lower one, and the line across the eye it turns about: the lid bone's own level
    line, but for the goblin, whose eyes slant (roster_v3)."""
    import roster_v3 as ro
    s = ro.shut(who)
    return MEASURED.get(who, s["shut"]), s["axis"] if who == "goblin" else (1.0, 0.0, 0.0)


def face_basis(R, who, eye=(0, 0), blink=(0, 0), brow=(0, 0), jaw=0.0, squint=0.0, lid=None):
    """Turns of the face's bones from rest: eye (to his left, up) in degrees, blink 0 to 1 a side, brow up in degrees, jaw
    open in degrees, squint 0 to 1 (the lower lids)."""
    shut, ax = lid or lids(who)
    k = R.len["head"] / 0.17
    out = {}

    def put(b, turn, move=None):
        m = R.m[b].to_3x3()
        x = (m.inverted() @ turn @ m).to_4x4()
        if move is not None:
            x.translation = m.inverted() @ move
        out[b] = x
    rot = lambda a, d: Matrix.Rotation(math.radians(d), 3, V(a).normalized())                  # noqa: E731
    for i, (s, sg) in enumerate((("l", 1), ("r", -1))):
        a = (ax[0], ax[1] * sg, ax[2] * sg)
        put("eye." + s, rot((0, 0, 1), eye[0]) @ rot((1, 0, 0), -eye[1]))
        put("lid." + s, rot(a, shut * blink[i] - 0.55 * eye[1] - 0.35 * max(0, brow[i])))
        put("lid_low." + s, rot(a, -3 * blink[i] - 11 * squint - 0.2 * eye[1]))
        put("brow." + s, rot((0, 1, 0), -0.6 * brow[i] * sg), V((0, 0, (0.0009 * brow[i] - 0.0012 * blink[i]) * k)))
    put("jaw", rot((1, 0, 0), jaw))
    return out


def faces():
    """{clip: (frames, {track: keys}, its extreme frame, what it is)}. A clip of the eyes or lids turns those and nothing else, and
    no other face clip touches them: what is laid over another clip must not halve it."""
    dart = lambda x: [(0, (0, 0)), (3, (0, 0)), (6, (x, 0)), (24, (x * 1.04, 0.5)), (27, (0, 0)), (32, (0, 0))]          # noqa: E731
    return dict(
        blink=(8, dict(blink=[(0, (0, 0)), (2, (1, 1)), (3, (1, 1)), (8, (0, 0))]), 3, "One quick blink."),
        slow_blink=(26, dict(blink=[(0, (0, 0)), (8, (1, 1)), (13, (1, 1)), (26, (0, 0))]), 10, "A slow blink: heavy, or fond."),
        glance_left=(32, dict(eye=dart(24)), 14, "The eyes go to his or her own left, hold and come back."),
        glance_right=(32, dict(eye=dart(-24)), 14, "The same to the right."),
        brow_lift=(28, dict(brow=[(0, (0, 0)), (5, (11, 9)), (17, (9, 8)), (28, (0, 0))]), 7, "Both brows up, one a little higher."),
        jaw_open=(28, dict(jaw=[(0, 0), (8, 1), (15, 0.92), (28, 0)], brow=[(0, (0, 0)), (8, (4, 4)), (28, (0, 0))]), 9, "The mouth opens, holds and closes."),
    )


WIDTH = dict(eye=2, blink=2, brow=2, jaw=1, squint=1)


def make_faces(who, rig):
    R, lid = c4.Rest(rig), lids(who)
    made = []
    for clip, (n, tracks, peak, _) in faces().items():
        ch_ = {k: track(tracks.get(k, [(0, (0,) * w)]), n) for k, w in WIDTH.items()}
        used = {b for b, k in (("eye", "eye"), ("lid", "blink"), ("lid_low", "blink"), ("brow", "brow"), ("jaw", "jaw")) if k in tracks}
        if "eye" in tracks:
            used |= {"lid", "lid_low"}
        rows = [face_basis(R, who, ch_["eye"][f], ch_["blink"][f], ch_["brow"][f], ch_["jaw"][f][0] * JAW.get(who, 16), ch_["squint"][f][0], lid) for f in range(n + 1)]
        frames = {b: [r[b] for r in rows] for b in rows[0] if b.split(".")[0] in used}
        made.append(c4.write(rig, f"v4_{who}__{clip}", frames, False))
    return made


# ---------------------------------------------------------------- the goblin at rest
class Still(tb.Act):
    """A resting clip: body and legs from goblin_anim's controls, his hands led as at the table, his face keyed."""

    def __init__(self, n, controls, hands, face, more=None, curl=None, ears=None):
        self.who, self.n, self.loop, self.controls, self.hands, self.face, self.more, self.curl, self.ears = "goblin", n, False, controls, hands, face, more, curl, ears
        self.R = c4.Rest(bpy.data.objects["v3_goblin_rig"])
        self.S = Matrix.Translation((90, 0, 0))              # no table near him
        self.Si = self.S.inverted()

    def where(self, h, pose, spots, s, torso, turned):
        if "free" not in h:
            return super().where(h, pose, spots, s, torso, turned)
        w = f"wrist.{s}"
        q = (self.was[w].to_3x3() @ self.R.m[w].to_3x3().inverted()).to_quaternion()
        return self.was[w].translation.copy(), q, self.was[f"lowerarm.{s}"].translation - self.was[f"upperarm.{s}"].translation, 0, 0.0, 0.0, 0.0

    def solve(self):
        import goblin_anim as ga
        body = ga.Body(bpy.data.objects["v3_goblin_rig"])
        n, R = self.n, self.R
        base = [body.solve(self.controls(f / 24)) for f in range(n + 1)]
        ga.LOOSE.update({"ear.l.1": ("head", 230, 13, 28), "ear.r.1": ("head", 230, 13, 28), "ear.l.2": ("ear.l.1", 150, 9, 34), "ear.r.2": ("ear.r.1", 150, 9, 34),
                         "pouch.1": ("hips", 260, 15, 10), "rope": ("hips", 110, 8, 22)})
        try:
            ga.swing(body, base, False, self.ears or {}, [self.controls(f / 24).get("ears", 0.0) for f in range(n + 1)])
        finally:
            ga.LOOSE.clear()
        shapes = {s: c4.finger_track([(f, g) for f, _, g in ks], n) for s, ks in self.hands.items()}
        fk = {k: track(self.face.get(k, [(0, (0,) * w)]), n) for k, w in WIDTH.items()}
        zero = dict(shrug=np.zeros((n + 1, 4)))
        self.swing, self.eased, self.fault, self.turned = {s: np.zeros(n + 1) for s in "lr"}, None, dict(reach=0.0, bend=0.0, under=0.0, at={}), {}
        lid = lids("goblin")
        for go in range(2):
            out, self.poses, self.turned = {}, [], {}
            for f in range(n + 1):
                pose = {b: m.copy() for b, m in base[f].items()}
                self.was = base[f]
                torso = pose["chest"].to_3x3() @ R.m["chest"].to_3x3().inverted()
                turned = pose["head"].to_3x3() @ R.m["head"].to_3x3().inverted()
                extra = self.more(f) if self.more else {}
                for s, sg in (("l", 1), ("r", -1)):
                    self.arm(pose, f, s, sg, zero, 0.0, torso, turned, shapes, extra.get(s))
                fb = face_basis(R, "goblin", fk["eye"][f], fk["blink"][f], fk["brow"][f], fk["jaw"][f][0], fk["squint"][f][0], lid)
                for b, m in fb.items():
                    pose[b] = R.inherit(pose, b) @ m
                self.poses.append(pose)
                for b in pose:
                    if b in R.m and b != "root":
                        out.setdefault(b, []).append(R.basis(pose, b))
            if go == 0:
                self.eased = {}
                for s, a in self.swing.items():
                    a = np.pad(np.unwrap(a), 18, mode="edge")
                    for wide in (2.4, 3.2, 4.2, 5.4, 6.5):
                        w = np.exp(-0.5 * (np.arange(-18, 19) / wide) ** 2)
                        self.eased[s] = np.convolve(a, w / w.sum(), "valid")
                        if np.abs(np.diff(self.eased[s])).max() < math.radians(13):
                            break
        self.shapes = shapes
        return out


FREE = dict(free=True)
OPEN, EASE, CURL, PALM, FIST = ch.OPEN, ch.EASE, ch.CURL, ch.PALM, ch.FIST
CLAW = G((30, 52, 34), (0, 0, 2, 4), 0.1, (0, 12, 16), 10)


def base(**kw):
    import goblin_anim as ga
    c = ga.idle_alive(0.0)
    c["blink"] = 0.0
    return c


def add(c, k, v):
    c[k] = tuple(a + b for a, b in zip(c[k], v))


def yawn():
    import goblin_anim as ga
    K, bell = ga.K, ga.bell

    def ctl(t):
        c = base()
        up = K(t, [(0.15, 0), (0.95, 1), (1.75, 1), (2.25, 0)])
        out = bell(t, 2.35, 0.45)
        shake = math.sin(math.tau * 2.4 * (t - 2.35)) * K(t, [(2.35, 0), (2.5, 1), (2.75, 1), (3.0, 0)])
        c["hip"] = c["hip"] + V((0.015 * up, 0.03 * up, 0.022 * up - 0.03 * out))
        add(c, "hip_rot", (-3 * up, 2 * up, 0))
        add(c, "spine", (-5 * up + 4 * out, 1.5 * up, 0))
        add(c, "chest", (-9 * up + 7 * out, 2 * up, 4 * up))
        add(c, "head", (-15 * up + 9 * out, 7 * up, -6 * up + 7 * shake))
        c["ears"] = 0.55 * up - 0.25 * bell(t, 2.6, 0.3)
        for s, sg in (("l", 1), ("r", -1)):
            c[f"foot_{s}"] = dict(c[f"foot_{s}"])
        return c
    mouth = dict(space="head", at=(-0.010, -0.590, 1.545), d=(0.74, 0.02, 0.66), u=(-0.10, -0.98, 0.14), by="middle.2", pole=(-0.8, -0.1, -0.8))
    pat = dict(mouth, at=(-0.015, -0.640, 1.530))
    r = [(0, FREE, EASE), (8, FREE, EASE), (26, mouth, OPEN), (32, pat, PALM), (36, mouth, PALM), (41, pat, PALM), (46, mouth, OPEN), (66, FREE, CURL), (80, FREE, EASE)]
    # his other arm stretches out to the side, a fist that opens
    out = dict(at=(0.640, -0.050, 1.050), d=(0.72, -0.10, -0.62), u=(0.55, -0.25, 0.75), by="palm", pole=(0.5, 0.6, -0.6))
    l = [(0, FREE, EASE), (12, FREE, CURL), (30, out, FIST), (40, dict(out, at=(0.670, -0.040, 1.080)), OPEN), (62, FREE, CURL), (80, FREE, EASE)]
    face = dict(jaw=[(0, 0), (6, 0), (24, 16), (38, 17), (50, 3), (56, 5), (62, 0)], blink=[(0, (0, 0)), (10, (0.15, 0.2)), (24, (0.95, 0.9)), (42, (1, 1)), (54, (0.35, 0.45)), (59, (1, 1)), (62, (1, 1)), (68, (0, 0))],
                brow=[(0, (0, 0)), (22, (9, 7)), (42, (8, 6)), (58, (-3, -3)), (72, (0, 0))], squint=[(0, 0), (24, 0.8), (42, 0.8), (60, 0)])
    return Still(80, ctl, dict(l=l, r=r), face)


def scratch():
    import goblin_anim as ga
    K, bell = ga.K, ga.bell

    def ctl(t):
        c = base()
        k = K(t, [(0.10, 0), (0.55, 1), (1.95, 1), (2.45, 0)])
        rub = math.sin(math.tau * 4.6 * t) * K(t, [(0.60, 0), (0.75, 1), (1.75, 1), (1.95, 0)])
        c["hip"] = c["hip"] + V((0.045 * k, 0, -0.030 * k))
        add(c, "hip_rot", (2 * k, 5 * k, 0))
        add(c, "spine", (3 * k, -8 * k, -4 * k))
        add(c, "chest", (4 * k + 0.6 * rub, -9 * k + 0.8 * rub, -10 * k))
        add(c, "head", (6 * k, 9 * k + 0.8 * rub, -16 * k + 26 * bell(t, 2.05, 0.35)))
        c["ears"] = 0.25 * k + 0.05 * rub
        return c
    ribs = dict(space="chest", at=(-0.030, -0.440, 1.030), d=(0.90, 0.08, -0.34), u=(0.02, -0.96, 0.22), by="palm", pole=(-0.95, 0.2, 0.05))
    r = [(0, FREE, EASE), (4, FREE, EASE), (14, ribs, CLAW), (47, ribs, CLAW), (62, FREE, EASE)]
    l = [(0, FREE, EASE), (16, FREE, CURL), (44, FREE, CURL), (62, FREE, EASE)]

    def more(f):
        e = float(smooth((f - 14) / 4)) * float(smooth((47 - f) / 4))
        p = f / 24 * math.tau * 4.6
        return dict(r=(V((0, 0.006 * math.sin(p + 1), 0.045 * math.sin(p))) * e, (0, 5 * math.sin(p + 0.8) * e, 0)))
    face = dict(eye=[(0, (0, 0)), (10, (-16, -8)), (44, (-18, -9)), (47, (20, 2)), (56, (18, 2)), (60, (0, 0))], blink=[(0, (0, 0)), (14, (0.25, 0.25)), (26, (0.6, 0.72)), (42, (0.55, 0.7)), (47, (0, 0))],
                squint=[(0, 0), (22, 0.9), (42, 0.9), (48, 0)], brow=[(0, (0, 0)), (20, (4, -4)), (44, (4, -4)), (49, (6, 6)), (60, (0, 0))], jaw=[(0, 0), (22, 6), (42, 5), (48, 0)])
    return Still(62, ctl, dict(l=l, r=r), face, more)


def warm_hands():
    import goblin_anim as ga
    K, bell = ga.K, ga.bell

    def ctl(t):
        c = base()
        k = K(t, [(0.10, 0), (0.70, 1), (3.05, 1), (3.60, 0)])
        rub = K(t, [(1.45, 0), (1.65, 1), (2.15, 1), (2.35, 0)])
        c["hip"] = c["hip"] + V((0.012 * math.sin(math.tau * t / 1.9) * k, 0.02 * k, -0.075 * k))
        add(c, "hip_rot", (6 * k, 0, 0))
        add(c, "spine", (6 * k, 0, 0))
        add(c, "chest", (9 * k + 1.0 * math.sin(math.tau * 5 * t) * rub, 1.5 * math.sin(math.tau * t / 1.9) * k, 0))
        add(c, "head", (1 * k, 4 * math.sin(math.tau * (t - 0.3) / 2.4) * k, 5 * math.sin(math.tau * (t - 0.5) / 3.1) * k))
        c["ears"] = 0.30 * k
        for s, sg in (("l", 1), ("r", -1)):
            c[f"foot_{s}"] = dict(c[f"foot_{s}"], pole=(sg * (0.18 + 0.25 * k), -1, 0.05))
        return c
    near = lambda s, x, y, z: dict(at=(s * x, y, z), d=(-s * 0.10, -0.62, 0.78), u=(s * 0.12, 0.76, 0.62), by="palm", pole=(s * 0.8, 0.3, -0.7))           # noqa: E731
    flat = lambda s, a: dict(at=(s * 0.036, -0.520 + a, 1.030 - 0.3 * a), d=(-s * 0.05, -0.80, 0.58), u=(s * 1.0, 0, 0.05), by="palm", pole=(s * 0.8, 0.3, -0.6))        # noqa: E731
    SOFT = G((8, 14, 12), (0, 2, 4, 6), 0.0, (-6, 4, 8), 2)
    l = [(0, FREE, EASE), (3, FREE, EASE), (17, near(1, 0.170, -0.560, 0.990), SOFT), (28, near(1, 0.180, -0.590, 1.020), SOFT), (34, near(1, 0.160, -0.560, 0.985), SOFT), (40, flat(1, 0), ch.FLAT), (51, flat(1, 0), ch.FLAT), (60, near(1, 0.175, -0.590, 1.000), SOFT), (73, near(1, 0.165, -0.570, 0.985), SOFT), (88, FREE, EASE)]
    r = [(0, FREE, EASE), (6, FREE, EASE), (20, near(-1, 0.160, -0.590, 1.030), SOFT), (31, near(-1, 0.175, -0.555, 0.990), SOFT), (40, flat(-1, 0), ch.FLAT), (51, flat(-1, 0), ch.FLAT), (62, near(-1, 0.165, -0.560, 1.030), SOFT), (72, near(-1, 0.180, -0.590, 0.995), SOFT), (88, FREE, EASE)]

    def more(f):                                             # palm on palm, one up as the other goes down
        e = float(smooth((f - 39) / 3)) * float(smooth((52 - f) / 3))
        p = f / 24 * math.tau * 3.2
        a = V((0, -0.05, 0.035)) * math.sin(p) * e
        w = f / 24 * math.tau
        i = float(smooth((f - 18) / 5)) * (1 - e) * float(smooth((74 - f) / 6))
        return dict(l=(a + V((0, 0, 0.010 * math.sin(w * 0.9))) * i, (4 * math.sin(w * 1.1) * i, 0, 0)), r=(-a + V((0, 0, 0.010 * math.sin(w * 0.8 + 2))) * i, (4 * math.sin(w * 0.95 + 1.5) * i, 0, 0)))

    def curl(f, s):
        g = np.zeros(22)
        i = float(smooth((f - 20) / 6)) * float(smooth((74 - f) / 6)) * (1 - float(smooth((f - 36) / 3)) * float(smooth((55 - f) / 3)))
        for k in range(4):
            g[k * 3:k * 3 + 2] = 5 * math.sin(f / 24 * math.tau * 0.8 + k * 0.7 + (2 if s == "r" else 0)) * i
        return g
    face = dict(eye=[(0, (0, 0)), (12, (0, -13)), (52, (0, -13)), (55, (16, -4)), (66, (16, -4)), (69, (0, -10)), (84, (0, 0))], blink=[(0, (0, 0)), (22, (0.05, 0.05)), (26, (0.5, 0.5)), (38, (0.45, 0.45)), (44, (0, 0))],
                squint=[(0, 0), (24, 0.7), (74, 0.6), (86, 0)], brow=[(0, (0, 0)), (20, (3, 3)), (54, (3, 3)), (57, (8, 2)), (68, (4, 3)), (86, (0, 0))])
    return Still(88, ctl, dict(l=l, r=r), face, more, curl)


TAPS = (20, 28, 36, 44, 56, 62, 68)


def tap_foot():
    import goblin_anim as ga
    K, bell = ga.K, ga.bell

    def ctl(t):
        c = base()
        fr = t * 24
        k = K(fr, [(2, 0), (15, 1), (70, 1), (84, 0)])
        tap = max(bell(fr, f - 3, 3.4) for f in TAPS)
        hit = max(bell(fr, f, 2.0) for f in TAPS)
        huff = bell(fr, 50, 7)
        c["hip"] = c["hip"] + V((-0.050 * k, 0, -0.012 * k + 0.012 * huff - 0.004 * hit))
        add(c, "hip_rot", (0, 6 * k * -1, 3 * k))
        add(c, "spine", (-2 * k, 4 * k, 0))
        add(c, "chest", (-3 * k - 5 * huff, 5 * k, 3 * k))
        add(c, "head", (3 * k - 9 * huff + 1.8 * hit, 6 * k, K(fr, [(10, 0), (18, 20), (46, 20), (54, -14), (66, -12), (80, 0)])))
        c["ears"] = 0.35 * k - 0.1 * hit
        # the heel stays down and the ball comes up: his weight is on the other leg
        c["foot_l"] = {"off": c["foot_l"]["off"] + V((0.05 * k, -0.04 * k, 0.004 * tap)), "pitch": -19 * tap, "yaw": 10 + 12 * k, "toe": -10 * tap}
        return c
    hip = lambda s: dict(space="chest", at=(s * 0.300, -0.020, 0.900), d=(-s * 0.35, -0.72, -0.55), u=(s * 0.86, -0.42, 0.10), by="palm", pole=(s * 1.0, 0.45, 0.1))           # noqa: E731
    l = [(0, FREE, EASE), (4, FREE, EASE), (17, hip(1), ch.HIP), (70, hip(1), ch.HIP), (84, FREE, EASE)]
    r = [(0, FREE, EASE), (20, FREE, CURL), (68, FREE, CURL), (84, FREE, EASE)]

    def curl(f, s):                                          # his fingers drum his thigh between the taps
        g = np.zeros(22)
        if s == "r":
            for t in TAPS:
                for k in range(4):
                    g[k * 3] += 15 * bell(f, t + 1 + (3 - k) * 1.1, 2.4)
        return g
    face = dict(eye=[(0, (0, 0)), (9, (20, 3)), (45, (22, 3)), (49, (0, 10)), (53, (-22, 0)), (70, (-20, 0)), (76, (0, 0))], brow=[(0, (0, 0)), (14, (-5, 5)), (44, (-5, 6)), (50, (7, 7)), (58, (5, -5)), (72, (4, -4)), (84, (0, 0))],
                blink=[(0, (0, 0)), (12, (0.22, 0.22)), (46, (0.25, 0.25)), (49, (0.95, 0.95)), (52, (0.9, 0.9)), (56, (0.2, 0.2)), (72, (0.2, 0.2)), (82, (0, 0))], jaw=[(0, 0), (46, 0), (50, 7), (56, 0)])
    return Still(84, ctl, dict(l=l, r=r), face, None, curl)


SNIFFS = (12, 18, 24, 40, 45)


def sniff():
    import goblin_anim as ga
    K, bell = ga.K, ga.bell

    def ctl(t):
        c = base()
        fr = t * 24
        k = K(fr, [(2, 0), (10, 1), (52, 1), (64, 0)])
        s = max(bell(fr, f, 2.6) for f in SNIFFS)
        turn = K(fr, [(6, 0), (13, 16), (26, 18), (36, -20), (48, -22), (62, 0)])
        c["hip"] = c["hip"] + V((0.001 * turn, -0.045 * k, 0.012 * k))
        add(c, "hip_rot", (3 * k, 0, 0.15 * turn))
        add(c, "spine", (3 * k, 0, 0.15 * turn))
        add(c, "chest", (2 * k - 3 * s, 0, 0.2 * turn))
        add(c, "head", (-13 * k - 5 * s, 0.25 * turn, 0.8 * turn))
        c["ears"] = -0.5 * k
        for x in "lr":
            c[f"foot_{x}"] = dict(c[f"foot_{x}"], pitch=7 * k, toe=7 * k, off=c[f"foot_{x}"]["off"] + V((0, 0, 0.010 * k)))
        return c
    r = [(0, FREE, EASE), (12, FREE, OPEN), (48, FREE, CURL), (66, FREE, EASE)]
    l = [(0, FREE, EASE), (16, FREE, CURL), (40, FREE, OPEN), (66, FREE, EASE)]
    sn = lambda a, b: sorted([(0, a)] + [x for f in SNIFFS for x in ((f - 2.5, a), (f, b), (f + 2.5, a))] + [(66, a)])          # noqa: E731
    face = dict(eye=[(0, (0, 0)), (6, (14, 6)), (27, (16, 6)), (31, (-18, 4)), (50, (-20, 4)), (58, (0, 0))], squint=[(f, v) for f, v in sn(0.15, 0.9)], brow=[(f, (v, v)) for f, v in sn(0, 6)],
                blink=[(0, (0, 0)), (27, (0, 0)), (29, (1, 1)), (30, (1, 1)), (33, (0, 0)), (50, (0, 0)), (54, (0.6, 0.6)), (62, (0, 0))])
    return Still(66, ctl, dict(l=l, r=r), face, ears={13: {"ear.l.1": Vector((0.2, 0.8, 1.4))}, 41: {"ear.r.1": Vector((-0.2, 0.8, 1.4))}})


RESTS = dict(yawn=(yawn, "A stretch of one arm, a yawn behind his hand that he pats, a shake of the head."), scratch=(scratch, "Leans over and rakes at his belly, eyes half shut, then looks round to see who saw."),
             warm_hands=(warm_hands, "Crouches to the fire, palms out, rubs them together, palms out again."), tap_foot=(tap_foot, "Weight on one leg, a hand on his hip, a foot tapping; a huff at the sky; taps faster."),
             sniff=(sniff, "Up on his toes, nose in the air: three sniffs one way, two the other."))


def start_pose():
    """How his standing loop starts, face at rest: every resting clip leaves it and comes back."""
    C = ch.Clip("goblin", "idle_alive")
    P, R = C.pose(0), C.R
    out = {b: R.basis(P, b) for b in R.bones}
    for s in "lr":
        for b, q in c4.fingers(R.m, s, EASE).items():
            out[b] = q.to_matrix().to_4x4()
    for b, m in face_basis(R, "goblin").items():
        out[b] = m
    return out
