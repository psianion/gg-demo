"""What every face needs, on whatever head: eyes in sockets with lids that follow them, brows, a mouth that opens.

A head is worked in its own space: x to its left (our right, seen from the front it faces us along -y), z up. Only the
half with x above 0 is thought about; the other is its mirror.
"""
import numpy as np

import sdf_v3 as s
from sdf_v3 import A, F


def surface(f, xz, y0=-0.70, y1=0.05):
    """The y where the front of a form lies, for a list of (x, z)."""
    xz = np.asarray(xz, F)
    ys = np.linspace(y0, y1, 400, dtype=F)
    P = np.stack([np.repeat(xz[:, 0], 400), np.tile(ys, len(xz)), np.repeat(xz[:, 1], 400)], 1)
    d = f(P).reshape(len(xz), 400)
    k = (d < 0).argmax(1)
    k = np.maximum(k, 1)
    a, b = d[np.arange(len(k)), k - 1], d[np.arange(len(k)), k]
    return ys[k - 1] + (ys[k] - ys[k - 1]) * a / (a - b + 1e-9)


def stroke(P, pts, wide, front=True):
    """How near a line drawn on the face, 1 on it: pts are (x, z), or (x, z, width)."""
    p = np.asarray(pts, F)
    w = p[:, 2:3] if p.shape[1] > 2 else np.ones((len(p), 1), F)
    c = s.curve(np.hstack([p[:, :2], w]), 4 * len(p))
    q = P[:, [0, 2]]
    best = np.zeros(len(P), F)
    for a, b in zip(c[:-1], c[1:]):
        t, d = s.along(q, a[:2], b[:2])
        best = np.maximum(best, np.exp(-(d / (wide * np.maximum(a[2] + (b[2] - a[2]) * t, 1e-3))) ** 2))
    return best * (P[:, 1] < 0.02) if front else best


class Eye:
    """An eyeball, its two lids and the hole they sit in. up, low: how far the lids stand from the middle (degrees)."""

    def __init__(self, at, r, up=30, low=24, wide=0.90, tall=0.80, tilt=0.0, turn=0.0, back=0.10):
        self.c, self.r, self.up, self.low = A(*at), r, up, low
        self.wide, self.tall, self.back = wide, tall, back
        self.R = s.rot((0, 1, 0), tilt) @ s.rot((0, 0, 1), turn)          # tilt: the outer corner up; turn: the eye faces outward
        self.lid = r * 1.165

    def mound(self, d, P, k=0.035, grow=1.30, squash=0.95):
        """The flesh round the eye."""
        return s.smin(d, s.ell(P, self.c, A(grow * 1.04, grow, grow * squash) * self.r, self.R), k)

    def hole(self, d, P, k=0.012):
        q = s.local(P, self.c, self.R)
        a, b = self.r * self.wide * 1.10, self.r * self.tall * 1.10
        e = (np.sqrt((q[:, 0] / a) ** 2 + (q[:, 2] / b) ** 2 + 1e-9) - 1) * min(a, b)
        cut = s.smax(e, q[:, 1] - self.r * self.back, 0.01)
        d = s.smax(d, -cut, k)
        return s.smax(d, -(s.norm(q) - self.lid * 1.004), 0.004)

    def ball(self, P):
        return s.norm(P - self.c) - self.r

    def _side(self, q, deg):
        a = np.radians(deg)
        return q[:, 2] * np.cos(a) + q[:, 1] * np.sin(a)                     # above 0: over the plane through the eye's own axis

    def upper(self, P, deg=None):
        q = s.local(P, self.c, self.R)
        m = self.r * 1.09
        d = np.abs(s.norm(q) - m) - self.r * 0.072
        d = s.smax(d, -self._side(q, self.up if deg is None else deg), self.r * 0.10)
        back = self._side(q, (self.up if deg is None else deg) + 92)
        return s.smax(d, back - self.r * 0.0, self.r * 0.05)

    def lower(self, P):
        q = s.local(P, self.c, self.R)
        d = np.abs(s.norm(q) - self.r * 1.075) - self.r * 0.060
        d = s.smax(d, self._side(q, -self.low), self.r * 0.10)
        return s.smax(d, self._side(q, -self.low - 92) * -1 - 0, self.r * 0.05)

    def look(self, P):
        """The angle from where the eye looks, and round it, for the paint."""
        q = s.unit(P - self.c)
        return np.degrees(np.arccos(np.clip(-q[:, 1], -1, 1))), q


class Mouth:
    """A line of the lips from the middle (u 0) to the corner (u 1), a slit along it and a hollow behind."""

    def __init__(self, f, wide, z, smile, gap=0.006, corner=0.0, bow=0.0, deep=0.16, tall=0.042, power=2.0, open_mid=0.0, broad=0.80):
        self.w, self.z, self.smile, self.gap, self.p, self.bow, self.mid = wide, z, smile, gap, power, bow, open_mid
        u = np.linspace(0, 1, 9)
        x, zz = u * wide, self.line(u * wide)
        y = surface(f, np.stack([x, zz], 1))
        self.pts = np.stack([x, y, zz], 1).astype(F)
        self.deep, self.tall, self.broad = deep, tall, broad

    def line(self, x):
        u = np.minimum(np.abs(x) / self.w, 1.25)
        return self.z + self.smile * u ** self.p + self.bow * np.exp(-(u / 0.30) ** 2)

    def off(self, P):
        """How far over (above 0) or under the line of the mouth a point is."""
        return P[:, 2] - self.line(P[:, 0])

    def lips(self, d, P, up=0.016, low=0.020, k=0.022, lift=0.013, out=0.002):
        """Both lips as soft rolls along the line."""
        p = self.pts
        fade = np.array([1, 1, 1, 0.98, 0.93, 0.85, 0.72, 0.52, 0.25], F)
        a, _ = s.tube(P, np.hstack([p[:, :1], p[:, 1:2] + up * 0.45 - out, p[:, 2:] + (lift * fade)[:, None]]), up * fade, 14)
        b, _ = s.tube(P, np.hstack([p[:, :1], p[:, 1:2] + low * 0.45 - out, p[:, 2:] - (lift * 1.15 * fade)[:, None]]), low * fade, 14)
        self_a, self_b = a, b
        return s.smin(s.smin(d, a, k), b, k), self_a, self_b

    def cut(self, d, P):
        x = P[:, 0]
        u = np.clip(x / self.w, 0, 1.2)
        g = self.gap * (1 - 0.35 * u ** 3) + self.mid * np.clip(1 - u * u, 0, 1)
        slit = np.abs(self.off(P)) - g
        slit = np.maximum(np.maximum(slit, (x - self.w) * 0.8), P[:, 1] - (np.interp(x, self.pts[:, 0], self.pts[:, 1]) + 0.022 + (self.deep - 0.022) * np.clip(1 - u, 0, 1) ** 0.7))
        c = A(0, self.pts[0, 1] + self.deep * 0.60, self.z + 0.006)
        room = s.ell(P, c, (self.w * self.broad, self.deep * 0.46, self.tall))
        hole = s.smin(slit, room, 0.012)
        return s.smax(d, -hole, 0.008), hole


def goggle(P, E, sclera, iris, dark, bright, wide=33, pupil=15, slit=1.0):
    """The paint of an eye: white, a ringed iris lit from below, pupil, and two lights."""
    from looks_v3 import hexa, mix
    a, q = E.look(P)
    ang = np.arctan2(q[:, 2], q[:, 0])
    c = np.zeros((len(P), 3), F) + hexa(sclera)
    c = c * (0.70 + 0.30 * s.step(1.02, 0.55, q[:, 2] / 0.62))[:, None]                   # the upper lid's shade
    c = mix(c, hexa("#c07858"), 0.35 * s.step(48, 75, a))
    fib = 0.5 + 0.5 * np.sin(ang * 23 + 3 * np.sin(ang * 7))
    i = mix(np.zeros((len(P), 3), F) + hexa(iris), hexa(bright), np.clip(0.55 * s.step(0.25, -0.45, q[:, 2]) + 0.25 * fib * s.step(pupil, wide, a), 0, 1))
    i = mix(i, hexa(dark), 0.55 * s.step(0.0, 0.42, q[:, 2]))
    i = mix(i, hexa(dark), 0.9 * s.step(wide - 7, wide - 1, a))
    c = mix(c, i, s.step(wide + 1.5, wide - 0.5, a))
    pa = np.degrees(np.arccos(np.clip(-q[:, 1], -1, 1)))
    c = mix(c, hexa("#120b0a"), s.step(pupil + 1.2, pupil - 0.8, pa))
    for (x, z), r, k in (((-0.25, 0.28), 0.115, 1.0), ((0.22, -0.24), 0.060, 0.55)):       # the same side in both eyes: that is where the light is
        h = np.hypot(q[:, 0] - x, q[:, 2] - z)
        c = mix(c, hexa("#ffffff"), k * s.step(r, r * 0.72, h) * (q[:, 1] < 0))
    return c


# ---------------------------------------------------------------- shared by the fighter and the people at the table
def leaf(P, line, up, wa, wb, cup=0.02, fold=0.008, thick=0.0050, rim=0.0060, root=0.02, point=False):
    """An ear: a cupped leaf along a line, with a rolled rim and an inner fold. wa, wb: how wide above and below."""
    n = 16
    c = s.curve(line, n)
    best, u = np.full(len(P), 9.0, F), np.zeros(len(P), F)
    X, Y, Z = (np.zeros(len(P), F) for _ in range(3))
    for i in range(n - 1):
        t, d = s.along(P, c[i], c[i + 1])
        k = d < best
        fr = s.frame(c[i + 1] - c[i], up)
        q = P - c[i]
        X, Y, Z = np.where(k, q @ fr[0], X), np.where(k, q @ fr[1], Y), np.where(k, q @ fr[2], Z)
        u, best = np.where(k, (i + t) / (n - 1), u), np.where(k, d, best)
    over = np.where(u > 0.999, X - s.norm(c[-1] - c[-2]), F(-1))
    under = np.where(u < 0.001, -X, F(-1))
    us = np.linspace(0, 1, len(wa))
    a, b = s.prof(u, us, wa), s.prof(u, us, wb)
    w = np.where(Z > 0, a, b)
    v = Z / w
    front = Y * (1 if s.frame(c[n // 2] - c[n // 2 - 1], up)[1][1] < 0 else -1)
    n0 = cup * (np.minimum(v * v, 1.3) - 0.25) + fold * np.exp(-((np.hypot(v, (u - 0.5) * 1.6) - 0.52) / 0.16) ** 2)
    th = thick + rim * s.step(0.72, 0.92, np.maximum(np.abs(v), np.abs(u - 0.5) * 1.9)) + root * s.step(0.34, 0.0, u)
    if point:                                                  # it thins toward the tip
        th = th * (0.40 + 0.60 * s.step(1.0, 0.62, u))
    d = s.smax((np.abs(front - n0) - th) * 0.85, (np.abs(v) - 1) * w * 0.8, thick)
    d = s.smax(d, np.maximum(over, under), thick)
    return dict(skin=d, _u=u, _v=v, _in=front - n0)


def paint_leaf(P, N, L, f, who, pink, deep):
    import looks_v3 as lk
    ao, bd = s.occlusion(f, P, N, 0.05), s.bend(f, P, 0.008)
    c = lk.body(lk.SKIN[who], P, N, ao, bd, 10, 0.08, up=0.08)
    c = lk.over(c, lk.WARM[who], 0.35)
    ins = s.step(-0.001, 0.003, L["_in"]) * s.step(0.90, 0.70, np.abs(L["_v"]))
    q = lk.mix(np.zeros((len(P), 3), F) + lk.hexa(pink), lk.hexa(deep), np.clip(1.6 * (1 - ao), 0, 1))
    return lk.mix(c, q, 0.8 * ins)


def tooth(P, a, b, r, bow=0.0, blunt=0.6):
    a, b = A(*a), A(*b)
    return s.tube(P, [a, (a + b) / 2 + A(bow, -abs(bow), 0), b], [r, r * 0.92, r * blunt], 8)


def locks(P, lines, k=0.012, n=14, middle=(0, 0.03, 0.05)):
    """Hair as formed locks: each a tapering tube (points x, y, z, radius), melted a little into the next. Gives the
    form, the nearest lock's own distance, how far across that lock a point is (for strands that run along it), which."""
    d, near = None, None
    C = A(*middle)
    across, who = np.zeros(len(P), F), np.zeros(len(P), F)
    for i, l in enumerate(lines):
        c = s.curve(np.asarray(l, F), n)
        e, x = None, None
        for a, b in zip(c[:-1], c[1:]):
            t, q = s.along(P, a[:3], b[:3])
            r = a[3] + (b[3] - a[3]) * t
            side = s.unit(np.cross(b[:3] - a[:3], (a[:3] + b[:3]) / 2 - C))
            y = ((P - a[:3]) @ side) / np.maximum(r, 0.004)
            q = q - r
            if e is None:
                e, x = q, y
            else:
                m = q < e
                e, x = np.where(m, q, e), np.where(m, y, x)
        if d is None:
            d, near, across = e, e, x
        else:
            m = e < near
            near, across, who = np.where(m, e, near), np.where(m, x, across), np.where(m, i, who)
            d = s.smin(d, e, k)
    return d, near, across, who


def strands(P, across, who, many=9.0):
    """Fine grooves along a lock: 1 on a strand's back, -1 between two."""
    return np.sin(across * many + who * 1.9 + 1.1 * s.noise(P, 11))


def paint_hair(P, N, L, f, tone, grain=(260, 40, 60)):
    """Deep between the locks, light on their backs, fine strands along them."""
    import looks_v3 as lk
    ao, bd = s.occlusion(f, P, N, 0.05), s.bend(f, P, 0.007)
    ao = 0.35 + 0.65 * ao                                      # hair lets light through: no black gaps
    c = lk.body(tone, P, N, ao, bd * 1.4, 9, 0.10, up=0.12, crease=1.1)
    st = s.noise(P, grain, 3) * 0.6 + s.noise(P, tuple(2 * g for g in grain), 5) * 0.4
    c = lk.over(c, tone[2], 0.24 * s.step(0.55, 0.80, st) * ao)
    c = lk.over(c, tone[0], 0.24 * s.step(0.45, 0.22, st))
    if "_grow" in L:                                           # where it begins, skin shows between the hairs
        c = lk.over(c, L["_skin"], 0.80 * s.step(0.75, 0.10, L["_grow"] + 0.5 * (s.noise(P, (240, 240, 60), 9) - 0.5)))
    if "_part" in L:
        c = lk.over(c, tone[0], 0.75 * L["_part"])
        c = lk.over(c, tone[2], 0.35 * s.step(0.5, 0.0, L["_part"]) * np.clip(N[:, 2], 0, 1))
    return c


def paint_mouthful(P, N, L, f):
    """Teeth, gums and tongue."""
    import looks_v3 as lk
    c = lk.over(np.zeros((len(P), 3), F) + lk.hexa("#b5564f"), "#e08a7c", 0.6 * np.clip(N[:, 2], 0, 1))
    rest = np.minimum(L["gum"], L.get("tongue", L["gum"]))
    if "tongue" in L:
        g = L["tongue"] < np.minimum(L["tooth"], L["gum"])
        c = np.where(g[:, None], lk.over(np.zeros((len(P), 3), F) + lk.hexa("#cf6660"), "#8e3440", 0.6 * np.exp(-(P[:, 0] / 0.007) ** 2)), c)
    i = lk.mix(np.zeros((len(P), 3), F) + lk.hexa(L.get("_stain", "#d9bf8a")), lk.hexa("#fbf3dc"), s.step(0.05, 0.55, L["_u"]))
    return np.where((L["tooth"] < rest)[:, None], i, c)


# ---------------------------------------------------------------- hair that grows on the face
def round_the_head(P, r=0.17):
    """A place on the front of a head, unrolled: how far round (in the head's units), and how high."""
    return np.stack([r * np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 0.0)), P[:, 2]], 1).astype(F)


def eyebrow(P, o, pts, thick=0.0075):
    """A brow lying on the ridge: the skin itself (its distance o) raised along a line. pts: (degrees round, z, half width)."""
    q = round_the_head(P)
    p = np.asarray(pts, F)
    c = s.curve(np.stack([np.radians(p[:, 0]) * 0.17, p[:, 1], p[:, 2]], 1), 22)
    best, at, side = np.full(len(P), 9.0, F), np.zeros(len(P), F), np.zeros(len(P), F)
    for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
        t, d = s.along(q, a[:2], b[:2])
        w = a[2] + (b[2] - a[2]) * t
        n = s.unit(A(-(b[1] - a[1]), b[0] - a[0]))
        k = d - w < best
        best, at, side = np.where(k, d - w, best), np.where(k, (i + t) / 21, at), np.where(k, (q - a[:2]) @ n / w, side)
    hump = np.sqrt(np.clip(1 - np.clip(side, -1, 1) ** 2, 0, 1))
    h = np.sin((side * 5.5 - at * 34) + 2.2 * s.noise(P, 40))
    d = s.smax(o - thick * hump * (0.75 + 0.25 * s.step(1.0, 0.7, at)) - 0.0006 * h, best, 0.004)
    return dict(hair=s.smax(d, -(o + 0.006), 0.003), _h=h, _u=at)


def paint_eyebrow(P, L, N, dark, light):
    import looks_v3 as lk
    return lk.mix(np.zeros((len(P), 3), F) + lk.hexa(dark), lk.hexa(light), np.clip(0.30 + 0.28 * L["_h"] + 0.30 * N[:, 2], 0, 1))


THROAT = ((-0.150, 0.02), (-0.172, -0.06), (-0.225, -0.15), (-0.232, -0.30))


def whiskers(P, line, back=0.004, top=0.10, soft=0.034, jaw=THROAT):
    """Where a beard grows, 0 to 1: behind a line drawn on the cheek (z, y), in front of the ear, above the throat, from
    the hair down. The edge is uneven and thins out."""
    l, j = np.asarray(line, F), np.asarray(jaw, F)
    z = P[:, 2]
    n = 0.014 * (s.noise(P, 46, 5) - 0.5) + 0.012 * (s.noise(P, 18, 8) - 0.5)
    y0 = s.prof(-z, -l[:, 0], l[:, 1])
    k = s.step(-soft * 0.2, soft, P[:, 1] + n - y0) * s.step(back + soft * 0.25, back - soft * 0.55, P[:, 1] + 0.25 * n - 0.55 * np.clip(-0.10 - z, 0, 0.08))
    low = s.prof(-P[:, 1], -j[:, 1], j[:, 0])
    return k * s.step(low - 0.006, low + 0.024, z + n) * s.step(top + 0.02, top - 0.01, z)


def rows(P, M, up, tall, back, grow, seams, canine=0.0):
    """One row of teeth: a curved band with a tooth between every two seams (each at a fraction of the mouth's half
    width), rounded at the edge and set in its gum. Gives the band, how far down a tooth, and the gum."""
    X = s.mirror(P)
    us = np.linspace(0, 0.94, 9)
    x = us * M.w
    y = np.interp(x, M.pts[:, 0], M.pts[:, 1]) + back
    z = M.line(x) * 0.55 + M.z * 0.45 + (0.0 if up else 0.0)
    best, u, rad = np.full(len(P), 9.0, F), np.zeros(len(P), F), np.zeros(len(P), F)
    zc = np.zeros(len(P), F)
    for i in range(8):
        a, b = A(x[i], y[i]), A(x[i + 1], y[i + 1])
        t, d = s.along(X[:, :2], a, b)
        k = d < best
        best, u, zc = np.where(k, d, best), np.where(k, us[i] + (us[i + 1] - us[i]) * t, u), np.where(k, z[i] + (z[i + 1] - z[i]) * t, zc)
    sg = 1 if up else -1
    v = (P[:, 2] - zc) * sg                                     # from the bite into the gum
    e = np.min([np.abs(u - q) for q in seams], 0) * M.w
    width = np.diff(np.asarray(seams)).mean() * M.w
    edge = -grow - 0.0016 * (1 - s.step(0.0, width * 0.40, e)) * -1 - canine * np.exp(-((u - seams[2] - 0.5 * (seams[3] - seams[2])) / 0.07) ** 2)
    slab = np.stack([best - 0.0030, np.abs(v - (edge + tall) / 2) - (tall - edge) / 2], 1)
    d = s.norm(np.maximum(slab + 0.0022, 0)) + np.minimum(slab.max(1) + 0.0022, 0) - 0.0022
    d = d + 0.0016 * np.exp(-(e / 0.0014) ** 2)
    d = np.maximum(d, (u - seams[-1]) * M.w)
    g = np.hypot(np.maximum(best - 0.003, 0), v - tall * 1.02) - 0.0072
    g = np.maximum(g, (u - 0.78) * M.w)
    return d, np.clip((tall - v) / (tall - edge + 1e-6), 0, 1), g, np.exp(-(e / 0.0018) ** 2)


def paint_rows(P, N, L, f, stain="#d8c295"):
    import looks_v3 as lk
    ao = s.occlusion(f, P, N, 0.02)
    c = lk.over(np.zeros((len(P), 3), F) + lk.hexa("#b85c55"), "#e39084", 0.6 * np.clip(N[:, 2] * 0.5 - N[:, 1] * 0.5, 0, 1))
    if "tongue" in L:
        g = L["tongue"] < np.minimum(L["tooth"], L["gum"])
        c = np.where(g[:, None], lk.over(np.zeros((len(P), 3), F) + lk.hexa("#cf6660"), "#8e3440", 0.45 * np.exp(-(P[:, 0] / 0.007) ** 2)), c)
    i = lk.mix(np.zeros((len(P), 3), F) + lk.hexa(stain), lk.hexa("#fbf5e4"), s.step(0.0, 0.45, L["_u"]))
    i = lk.glaze(i, "#b79a72", 0.55 * L["_seam"])
    rest = np.minimum(L["gum"], L.get("tongue", L["gum"]))
    return np.where((L["tooth"] < rest)[:, None], i, c) * (0.72 + 0.28 * ao)[:, None]
