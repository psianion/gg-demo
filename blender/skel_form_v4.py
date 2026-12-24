"""Every bone of a skeleton as a form, with the net that is laid on it. Measures are in the rig's own units (1.7263 to a
metre), -Y ahead, Z up, X to his left; the figure stands in the rig's rest pose, arms out.

The numbers come first (4.1 of the plan). The rig fixes the joints; its trunk is a man's trunk at 1 unit = 0.85 m, its
legs are short and its head is large, so:

    head        vertex to chin 0.72 (37% of the height: the story's figures have large heads; today's is 42%)
                hinge of the jaw at 0.37 of that (life 0.36 to 0.40), eyes at 0.51 (life 0.50)
                braincase 0.54 wide, 0.67 long with the brow and the upper jaw, 0.51 across the cheek arches: broader
                than life, so the face reads small on a screen
                eye sockets 0.148 wide and 0.136 high (0.20 and 0.19 of the head; life 0.19 and 0.17)
    trunk       shoulder joints 0.424 apart, which at 0.85 m a unit is a man's 36 cm
                ribcage 0.41 wide and 0.35 deep with the backs of the ribs: the widest thing in the trunk
                seven pairs of ribs for life's twelve: at the size they have in the story twelve close up to a grey band
                pelvis 0.40 across the wings: the rig's thighs stand far apart, so it is nearly as wide as the ribs
    arm         upper arm 0.242, forearm 0.259 (the rig's), hand 0.26 as it hangs, curled: 0.36 of the skull, not the
                three quarters a real skull would ask, which on this large head would make a hand twice the forearm
                finger lengths middle, ring, index, little; joints 1 : 0.62 : 0.52
    leg         thigh 0.228, shin 0.147, ankle at 0.145 (the rig's); foot 0.35, heel to toe
    thickness   shafts about 1.5 times life, ends 1.3 times: a shaft is still half the width of its ends
"""
import numpy as np

import skel_net_v4 as k
from skel_net_v4 import A, F, Line, box, cast, ell, noise, seam, smax, smin, spots, step, unit

HINGE = (0.0, 0.024, 1.476)                                  # today's jaw bone, which stays where it is


class Part:
    def __init__(self, name, bone, f, net, stuff="bone", joints=(), dense=1.0, cage=0.012, e=0.0016, **more):
        self.name, self.bone, self.f, self.net, self.stuff = name, bone, f, net, stuff
        self.joints, self.dense, self.cage, self.e = [tuple(j) for j in joints], dense, cage, e
        self.more = more

    def flip(self):
        """The same on his right."""
        f = self.f
        swap = lambda b: b[:-2] + ".r" if b.endswith(".l") else b                                     # noqa: E731
        bone = swap(self.bone) if isinstance(self.bone, str) else (lambda P, g=self.bone: {swap(n): w for n, w in g(P * A(-1, 1, 1)).items()})
        p = Part(self.name[:-2] + ".r" if self.name.endswith(".l") else self.name + ".r", bone, lambda P: f(P * A(-1, 1, 1)), self.net.flip(), self.stuff,
                 [(-x, y, z, *r) for x, y, z, *r in self.joints], self.dense, self.cage, self.e, **self.more)
        return p


def warp(p, S, C):
    """The part stretched about a point."""
    S, C, f = A(*S), A(*C), p.f
    m = float(S.min())
    if f is None:                                            # a sheet
        g = p.more["face"]

        def face(par, side):
            q, n = g(par, side)
            return (q - C) * S + C, unit(n / S)
        p.more["face"] = face
    else:
        p.f = lambda P: f((P - C) / S + C) * m
    p.net.P = (p.net.P - C) * S + C
    p.joints = [(*((A(*j[:3]) - C) * S + C), *j[3:]) for j in p.joints]
    return p


# ---------------------------------------------------------------- the skin of bone
def worn(P, d, ax=(0, 0, 1), ends=(), grain=1.0, pit=1.0, seed=0):
    """What is on every bone: a faint grain along it, a soft unevenness, and at its ends the open, pitted bone of a joint."""
    ax = unit(np.array(ax, float))
    q = P * 120 - (P @ ax)[:, None] * ax * 104
    d = d + 0.0010 * grain * (noise(q, 1, seed) - 0.5) + 0.0022 * (noise(P, 34, seed + 3) - 0.5)
    if len(ends) and pit:
        near = np.zeros(len(P), F)
        for e in ends:
            near = np.maximum(near, 1 - step(e[3] * 0.55 if len(e) > 3 else 0.02, e[3] * 1.35 if len(e) > 3 else 0.055, k.norm(P - A(*e[:3]))))
        d = d + 0.0019 * pit * near * spots(P, 88, 0.42, seed + 5) + 0.0022 * near * (noise(P, 62, seed + 6) - 0.5)
    return d


def shaft(name, bone, pts, rn, rb=None, ref=(0, 0, 1), us=(0.08, 0.3, 0.7, 0.92), n=5, caps=(1, 1), phase=0.0, lumps=(), grain=1.0, seed=0, blend=0.02, nets=(), joints=None, carve=None, dense=1.0, stuff="bone", cage=0.01, far=None):
    """A bone along a line: lumps are (centre, radii[, turn]) grown onto it; carve(P, d) cuts into it."""
    L = Line(pts, rn, rb, ref, 34)
    ax = np.asarray(pts[-1], float) - np.asarray(pts[0], float)
    joints = joints if joints is not None else [(*pts[0], max(np.max(L.r[0]) * 1.5, 0.02)), (*pts[-1], max(np.max(L.r[-1]) * 1.5, 0.02))]

    def f(P):
        d, _ = L.round(P)
        for m in lumps:
            d = smin(d, ell(P, *m), blend)
        if carve:
            d = carve(P, d)
        return worn(P, d, ax, joints, grain, seed=seed)
    net = k.tube(f, L, us, n, caps, phase, far)
    if nets:
        net = k.join([net] + [m(f) for m in nets])
    return Part(name, bone, f, net, stuff, joints, dense, cage)


# ---------------------------------------------------------------- the skull
EYE = A(0.112, -0.268, 1.575)
_w = unit(np.array([0.24, -0.97, 0.0]))
_u = unit(np.cross([0, 0, 1], _w))                           # outward across the socket, on his left
_c, _s = np.cos(np.radians(-9)), np.sin(np.radians(-9))
_v0 = np.cross(_w, _u)
ERU, ERV = (_u * _c + _v0 * _s).astype(F), (_v0 * _c - _u * _s).astype(F)
EA, EB, SQ = 0.074, 0.068, 2.25                              # the socket's half breadth and height, and how square it is
MID = A(0, -0.01, 1.62)


def rim_at(a, g):
    """A point of the socket's rim: a the way round, g how far out (1 on the rim)."""
    c, s = np.cos(a), np.sin(a)
    m = (np.abs(c) ** SQ + np.abs(s) ** SQ) ** (-1 / SQ)
    return EYE + ERU * (EA * m * c * g) + ERV * (EB * m * s * g)


def skull(K):
    top, cut = Line([(0.012, -0.274, 1.632), (0.075, -0.284, 1.657), (0.150, -0.254, 1.655), (0.210, -0.190, 1.615)], [0.022, 0.026, 0.024, 0.017], n=12), K["skull"]
    low = Line([(0.038, -0.282, 1.530), (0.080, -0.278, 1.500), (0.145, -0.254, 1.492), (0.204, -0.195, 1.530), (0.213, -0.182, 1.600)], [0.016, 0.018, 0.021, 0.019, 0.015], n=14)
    nose = Line([(0, -0.262, 1.632), (0, -0.284, 1.585), (0, -0.313, 1.542)], [0.026, 0.024, 0.021], [0.024, 0.022, 0.015], ref=(0, -1, 0), n=8)
    gum = Line([(0.096, -0.165, 1.392), (0.094, -0.215, 1.390), (0.070, -0.270, 1.386), (0.0, -0.298, 1.384)], 0.021, 0.028, n=12)

    def base(P):
        M = P.copy()
        M[:, 0] = np.abs(M[:, 0])
        x, y, z = M.T
        S = M.copy()                                         # the two halves run into each other softly
        S[:, 0] = np.sqrt(M[:, 0] ** 2 + 1.6e-4)
        d = ell(M, (0, 0.050, 1.668), (0.250, 0.300, 0.262))
        d = smin(d, ell(S, (0.080, 0.130, 1.690), (0.182, 0.212, 0.215)), 0.06)                       # the parietal bulge
        d = smin(d, ell(S, (0.045, -0.080, 1.722), (0.165, 0.198, 0.180)), 0.07)                      # the forehead
        d = smax(d, 1.462 + 0.22 * np.maximum(y - 0.06, 0) - z, 0.07)                                 # the base, rising to the back of the head
        d = smin(d, ell(M, (0, 0.09, 1.478), (0.100, 0.120, 0.034)), 0.05)                            # where the neck meets it
        d = smax(d, -ell(M, (0.318, -0.135, 1.595), (0.092, 0.120, 0.125)), 0.05)                     # the hollow of the temple
        d = smin(d, ell(M, (0, -0.195, 1.440), (0.112, 0.108, 0.092)), 0.05)                          # the upper jaw
        d = smin(d, ell(M, (0.100, -0.165, 1.565), (0.120, 0.105, 0.098)), 0.04)                      # what the sockets are cut from
        d = smin(d, ell(M, (0, -0.215, 1.535), (0.070, 0.075, 0.075)), 0.04)
        d = smin(d, gum.round(M)[0], 0.03)
        d = smin(d, ell(M, (0.168, -0.226, 1.494), (0.054, 0.056, 0.038), k.rot((0, 1, 0), 18)), 0.045)      # the cheekbone
        d = smin(d, low.round(S)[0], 0.025)
        d = smin(d, top.round(S)[0], 0.030)
        d = smin(d, nose.round(M)[0], 0.026)
        d = smin(d, ell(M, (0.203, 0.075, 1.478), (0.026, 0.036, 0.056)), 0.04)                      # behind the ear
        d = smin(d, ell(M, (0.196, 0.012, 1.517), (0.034, 0.050, 0.020)), 0.035)                      # the root of the cheek arch, before the jaw's hinge
        d = smin(d, ell(M, (0.196, -0.190, 1.497), (0.026, 0.040, 0.030)), 0.030)                     # and where it leaves the cheekbone
        d = smax(d, -ell(M, (0.252, 0.056, 1.494), (0.030, 0.013, 0.014)), 0.010)                     # the ear, behind it
        d = smax(d, -ell(M, (0, -0.165, 1.335), (0.068, 0.100, 0.058)), 0.02)                         # the palate
        d = smax(d, -ell(M, (0.135, -0.262, 1.448), (0.032, 0.030, 0.034)), 0.035)                    # the hollow under the cheek
        # the sockets
        q = M - EYE
        a, b, h = q @ ERU, q @ ERV, -(q @ _w.astype(F))
        g = np.clip(1 - 1.7 * np.clip(h, 0, 0.12), 0.6, 1.0)
        rr = ((np.abs(a) / EA) ** SQ + (np.abs(b) / EB) ** SQ + 1e-9) ** (1 / SQ)
        d2 = (rr - g) * min(EA, EB)
        d = smax(d, -smax(d2, h - 0.118, 0.06), 0.013)
        # the nose: a pear on its head, a spur at its foot
        nz = np.minimum(ell(M, (0.021, -0.32, 1.468), (0.028, 0.095, 0.036), k.rot((0, 1, 0), 24)), ell(M, (0, -0.33, 1.503), (0.024, 0.095, 0.036)))
        d = smax(d, -nz, 0.010)
        d = np.minimum(d, ell(M, (0, -0.262, 1.476), (0.0045, 0.055, 0.052)))                         # the thin wall inside it
        d = smin(d, ell(M, (0, -0.312, 1.431), (0.010, 0.012, 0.009)), 0.012)
        return d

    ball = lambda Q: unit((Q - A(0, 0.050, 1.668)) / A(0.258, 0.30, 0.262)) * F(0.28)                    # noqa: E731
    sut = [([(0.0, -0.10, 1.925), (0.10, -0.085, 1.90), (0.19, -0.075, 1.82), (0.243, -0.075, 1.72)], 0.010), ([(0.0, -0.10, 1.925), (0.004, 0.05, 1.935), (0, 0.20, 1.905), (0, 0.30, 1.81)], 0.011),
           ([(0, 0.30, 1.81), (0.09, 0.30, 1.74), (0.175, 0.24, 1.65), (0.205, 0.17, 1.57)], 0.011)]
    ball_line = lambda q: unit(k.curve(ball(np.array(q, F)), 26)) * F(0.28)                            # noqa: E731
    sut = [(ball_line(q), w) for q, w in sut]
    lines = [(ball_line(q), w, deep) for q, w, deep in cut.get("cracks", ())]

    def f(P):
        d = base(P)
        M = P.copy()
        M[:, 0] = np.abs(M[:, 0])
        near = d < 0.03
        g = np.zeros(len(P), F)
        if near.any():
            Q, R = M[near], P[near]
            h = np.zeros(len(Q), F)
            BQ, BR = ball(Q), ball(R)
            up = step(1.50, 1.56, Q[:, 2]) * step(-0.16, -0.10, Q[:, 1])
            for pts, w in sut:
                h -= 0.0050 * up * seam(BQ, pts, 0.0032, w, 62, 4, 40)
            h += 0.0045 * seam(Q, [(0.205, -0.20, 1.63), (0.222, -0.10, 1.73), (0.232, 0.03, 1.76), (0.235, 0.14, 1.70)], 0.012, n=14)     # the line the jaw's muscle held to
            front = 1 - step(-0.20, -0.05, Q[:, 1])
            h -= 0.0016 * spots(R, 58, 0.36, 7) * step(0.56, 0.72, noise(R, 13, 8)) * (0.45 + 0.55 * front * (1 - step(1.60, 1.72, Q[:, 2])))
            h += 0.0055 * (noise(Q * A(1, 1, 0.35), 70, 9) - 0.5) * (1 - step(1.375, 1.43, Q[:, 2])) * front       # the roots of the teeth
            h += 0.0040 * (noise(R, 21, 2) - 0.5) + 0.0012 * (noise(R, 80, 3) - 0.5)
            for pts, w, deep in lines:
                h -= deep * seam(BR, pts, w, 0.012, 42, 11, 40)
            g[near] = h
        d = d - g
        if "hole" in cut:
            c, r = cut["hole"]
            jag = 0.026 * (noise(P, 26, 21) - 0.5)
            d = smax(d, -(ell(P, c, (r, r * 1.15, 0.20), cut.get("turn")) + jag), 0.004)
            inner = ell(P * A(1, 1, 1), (0, 0.045, 1.668), (0.215, 0.265, 0.228))
            d = np.minimum(d, inner + 0.012)
        for c, r, R in cut.get("nicks", ()):
            d = smax(d, -(ell(P, c, r, R) + 0.004 * (noise(P, 60, 9) - 0.5)), 0.003)
        return d
    # the net: rings round the sockets, the nose and the teeth, then points strewn as thickly as the form asks
    def on(p, w, back=0.17):                                 # the outermost of the form on a line through p along w
        p = np.asarray(p, F)
        return cast(f, p - A(*w) * back, np.repeat(A(*w)[None], len(p), 0), back + 0.10, True)
    half, dirs = [], []
    n = 13
    ring = lambda g, s=0.0: np.array([rim_at((i + s) / n * 2 * np.pi, g) for i in range(n)])           # noqa: E731
    mid = on(EYE[None], _w)
    edge = on(ring(1.05), _w)
    cd = unit(edge.mean(0) - MID)
    for g, s in ((1.27, 0.5), (1.05, 0.0), (0.88, 0.0), (0.60, 0.0)):
        q = on(ring(g, s), _w)
        half += list(q)
        dirs += list(unit(q - MID) if g > 1 else unit(cd + (unit(edge - MID) - cd) * (g / 1.05)))
    half += list(mid)
    dirs.append(cd)
    nose_rim = np.array([(0.0, 1.543), (0.027, 1.505), (0.052, 1.460), (0.036, 1.430), (0.0, 1.439)])
    nc = np.array([0.0, 1.480])
    for g in (1.13, 0.80):
        q = nc + (nose_rim - nc) * g
        e = on(np.stack([q[:, 0], np.full(5, -0.30), q[:, 1]], 1), (0, -1, 0))
        half += list(e)
        if g > 1:
            rim_d = unit(e - MID)
        dirs += list(rim_d if g > 1 else unit(unit(np.array([0, -0.31, 1.48]) - MID) + (rim_d - unit(np.array([0, -0.31, 1.48]) - MID)) * 0.7))
    first = len(half)
    half += [(0, -0.36, 1.57), (0, -0.33, 1.605), (0.028, -0.32, 1.56)]
    half += [(0.100, -0.17, 1.358), (0.099, -0.225, 1.358), (0.073, -0.288, 1.356), (0.038, -0.312, 1.356), (0.0, -0.318, 1.356)]     # the edge of the gum
    half += [(0.118, -0.17, 1.402), (0.116, -0.232, 1.402), (0.084, -0.298, 1.402), (0.043, -0.322, 1.402), (0.0, -0.328, 1.400)]
    half += [(0.060, -0.17, 1.362), (0.050, -0.235, 1.368), (0.0, -0.262, 1.366), (0.0, -0.17, 1.40), (0.05, -0.10, 1.41), (0, -0.08, 1.43)]
    half += [(0.205, 0.075, 1.40), (0.236, 0.075, 1.45), (0.19, 0.03, 1.44), (0.19, 0.12, 1.44), (0.212, 0.125, 1.49)]
    half += [(0.232, -0.030, 1.522), (0.238, 0.012, 1.530), (0.232, 0.045, 1.518), (0.224, 0.006, 1.497), (0.222, -0.150, 1.505)]     # the cheek arch's two roots
    half += [(0.215, -0.22, 1.488), (0.168, -0.262, 1.462), (0.150, -0.23, 1.452), (0.196, -0.18, 1.462)]
    dirs = dirs + [unit(np.array(p, float) - MID) for p in half[first:]]
    own = [0.055] * len(dirs)
    set_ = {tuple(np.round(d, 5)): p for d, p in zip(unit(np.array(dirs))[:first], half[:first])}
    set_.update({(-a, b, c): p * A(-1, 1, 1) for (a, b, c), p in list(set_.items()) if a > 1e-4})
    m = 2600
    i = np.arange(m) + 0.5
    z = 1 - 2 * i / m
    a = np.pi * (1 + 5 ** 0.5) * i
    cand = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    cand = np.concatenate([[[0, -np.cos(t), np.sin(t)] for t in np.linspace(-np.pi, np.pi, 90)], cand[cand[:, 0] > 0.10]])
    cand = cand[np.lexsort((cand[:, 0] > 0.02, np.round(-cand[:, 1], 1)))[::-1]]
    cand = cand[np.argsort(cand[:, 0] > 0.02, kind="stable")]

    def want(d):
        face = (1 - step(-0.75, -0.35, d[1])) * (1 - step(0.25, 0.6, d[2]))
        return 0.245 - 0.105 * face
    D = np.array(dirs)
    for d in cand:
        g = np.arccos(np.clip(D @ d, -1, 1))
        if (g > np.maximum(want(d), 0)).all() or ((g[: len(own)] > want(d) * 0.72).all() and (g[len(own):] > want(d)).all()):
            D = np.vstack([D, d])
    D = np.concatenate([D, D[D[:, 0] > 1e-6] * [-1, 1, 1]])
    if "hole" in cut:
        c, r = cut["hole"]
        d0 = unit(np.array(c) - MID)
        X = unit(np.cross(d0, (0, 1, 0)))
        Y = np.cross(d0, X)
        rad = r / float(np.linalg.norm(np.array(c) - MID))
        D = D[np.arccos(np.clip(D @ d0, -1, 1)) > rad * 1.55]
        for g, m in ((1.25, 11), (0.90, 11), (0.45, 5)):
            t = (np.arange(m) + (0.5 if g == 0.9 else 0)) / m * 2 * np.pi
            D = np.vstack([D, unit(d0 + (np.cos(t)[:, None] * X + np.sin(t)[:, None] * Y) * rad * g)])
        D = np.vstack([D, d0])
    D = unit(D)
    T = k.hull(D)
    P = cast(f, np.repeat(MID[None], len(D), 0), D, 0.5, True)
    for i, d in enumerate(np.round(D, 5)):                   # the rings lie where they were laid
        if tuple(d) in set_:
            P[i] = set_[tuple(d)]
    cd = unit(D[T].mean(1))
    fr = cd[:, 1] < 0.12
    uv, isl = np.zeros((len(T), 4, 2), F), np.where(fr, 0, 1)
    for i in (0, 1):
        t = T[isl == i]
        u, inv = np.unique(t, return_inverse=True)
        t = inv.reshape(-1, 3)
        q = k.flatten(P[u], t, 60)
        a = q[t]
        s = np.sign(np.median((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])))
        uv[isl == i] = (q * [s, 1])[t][:, (0, 1, 2, 2)]
    net = k.Net(P, T[:, (0, 1, 2, 2)], uv, isl)
    return Part("skull", "head", f, net, joints=[(0, 0.10, 1.44, 0.10), (0.205, 0.075, 1.42, 0.05), (-0.205, 0.075, 1.42, 0.05)], dense=1.25, cage=0.035, e=0.0018)


def arch():
    return shaft("arch.l", "head", [(0.186, -0.215, 1.497), (0.216, -0.165, 1.497), (0.237, -0.105, 1.501), (0.239, -0.045, 1.506), (0.222, 0.004, 1.512), (0.186, 0.030, 1.518)],
                 [0.018, 0.0125, 0.0095, 0.0095, 0.0110, 0.012], [0.029, 0.0215, 0.0160, 0.0155, 0.0170, 0.016], us=(0.0, 0.18, 0.38, 0.58, 0.78, 1.0), n=5, caps=(0, 0), joints=(), grain=0.7)


def jaw(K):
    J = K["jaw"]
    half = [(0.188, 0.028, 1.472), (0.187, 0.016, 1.405), (0.181, -0.004, 1.330), (0.152, -0.105, 1.279), (0.110, -0.200, 1.262), (0.058, -0.262, 1.257), (0.0, -0.280, 1.256)]
    ram = Line([(0.188, 0.028, 1.472), (0.187, 0.016, 1.405), (0.183, 0.002, 1.325)], [0.019, 0.013, 0.015], [0.018, 0.037, 0.045], (0, 1, 0), n=12)
    bod = Line([half[2]] + half[3:] + [(-a, b, c) for a, b, c in half[3:-1][::-1]] + [(-half[2][0], *half[2][1:])], [0.015, 0.018, 0.020, 0.022, 0.024, 0.022, 0.020, 0.018, 0.015], [0.034, 0.043, 0.041, 0.042, 0.045, 0.042, 0.041, 0.043, 0.034], (0, 0, 1), n=36)
    cor = Line([(0.183, -0.020, 1.375), (0.178, -0.042, 1.425), (0.172, -0.050, 1.468)], [0.011, 0.009, 0.006], [0.028, 0.019, 0.009], (0, 1, 0), n=8)

    def f(P):
        M = P.copy()
        M[:, 0] = np.abs(M[:, 0])
        d = smin(bod.round(P)[0], ram.round(M)[0], 0.03)
        d = smin(d, cor.round(M)[0], 0.022)
        d = smin(d, ell(M, (0.020, -0.302, 1.232), (0.034, 0.018, 0.021)), 0.025)                    # the chin
        d = smin(d, ell(M, (0.192, 0.012, 1.318), (0.014, 0.035, 0.030)), 0.02)                      # the corner
        q = M - A(0.052, -0.300, 1.262)
        d = d + 0.007 * np.exp(-(q * q).sum(1) / 0.0055 ** 2)                                        # the little hole beside the chin
        d = d + 0.006 * (noise(M * A(1, 1, 0.35), 70, 5) - 0.5) * step(1.272, 1.292, P[:, 2]) * (1 - step(1.33, 1.36, P[:, 2]))
        for pts, w, deep in J.get("cracks", ()):
            d = d + deep * seam(P, pts, w, 0.010, 45, 12)
        for c, r in J.get("nicks", ()):
            d = smax(d, -(ell(P, c, r) + 0.012 * (noise(P, 40, 8) - 0.5)), 0.003)
        return worn(P, d, (0, 1, 0), [(0.188, 0.028, 1.472, 0.035), (-0.188, 0.028, 1.472, 0.035)], 0.7, seed=6)
    net = k.tube(f, bod, (0.0, 0.10, 0.19, 0.27, 0.37, 0.50, 0.63, 0.73, 0.81, 0.90, 1.0), 6, phase=1 / 12, far=0.066)
    c1 = k.join([k.tube(f, cor, (0.25, 0.85), 5, (0, 1)), k.tube(f, ram, (0.05, 0.32, 0.62, 0.92), 6, (1, 1), 1 / 12, 0.066)])
    return Part("jaw", "jaw", f, k.join([net, c1, c1.flip()]), joints=[(0.188, 0.028, 1.472, 0.04), (-0.188, 0.028, 1.472, 0.04)], dense=1.1, cage=0.016)


def teeth(K):
    """Ten above and ten below, each its own size and lean; the lost ones leave their gap."""
    r = np.random.default_rng(K["seed"])
    up, down = [], []
    for row, out in ((0, up), (1, down)):
        ax, ay, cy = (0.0905, 0.121, -0.178) if row == 0 else (0.0845, 0.1125, -0.1755)
        t = np.linspace(0, np.pi, 400)
        q = np.stack([ax * np.cos(t), cy - ay * np.sin(t)], 1)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        wide = np.array([1.12, 1.12, 0.92, 0.95, 1.12] if row == 0 else [1.15, 1.1, 0.95, 0.9, 0.86])
        wide = np.concatenate([wide, wide[::-1]])
        edge = np.concatenate([[0], np.cumsum(wide)]) / wide.sum() * s[-1]
        for i in range(10):
            if i in K["teeth"][row]:
                continue
            a = np.interp((edge[i] + edge[i + 1]) / 2, s, t)
            c = np.array([ax * np.cos(a), cy - ay * np.sin(a)])
            n2 = unit(np.array([np.cos(a) / ax, -np.sin(a) / ay]))
            w = (edge[i + 1] - edge[i]) * 0.50
            back = i in (0, 1, 8, 9)
            long = (0.027 if not back else 0.024) * (1.18 if i in (2, 7) else 1.0) * r.uniform(0.86, 1.08) * K["teeth"][2].get((row, i), 1.0)
            z0, z1 = (1.376, 1.358 - long) if row == 0 else (1.288, 1.306 + long)
            tw, tl = r.uniform(-6, 6), r.uniform(-4, 4)
            X = np.append(np.array([-n2[1], n2[0]]), 0)
            Y = np.append(n2, 0)
            R = np.stack([X, Y, [0, 0, 1]]) @ k.rot((0, 0, 1), tw) @ k.rot((float(Y[0]), float(Y[1]), 0), tl)
            cz = np.array([c[0], c[1], (z0 + z1) / 2])
            h = abs(z1 - z0) / 2
            thick = 0.016 if back else 0.0105
            sharp = i in (2, 7)

            def f(P, cz=cz, R=R, w=w, h=h, thick=thick, row=row, back=back, sharp=sharp, sd=i + row * 10):
                q = (P - cz.astype(F)) @ R.T.astype(F)
                v = q[:, 2] / h * (-1 if row == 0 else 1)                                              # 1 at the biting edge
                g = 1 - 0.10 * step(-0.2, -1, v) * 1.0 - (0.30 if sharp else 0.06) * step(0.2, 1.05, v)
                q = np.stack([q[:, 0] / g, q[:, 1] / (1 - (0.45 if not back else 0.1) * step(0.0, 1.05, v)), q[:, 2]], 1)
                d = box(q, (0, 0, 0), (w, thick, h), 0.0075)
                if back:
                    d = d + 0.0018 * np.exp(-(q[:, 0] / 0.004) ** 2) * step(0.6, 1, v)
                return d + 0.0009 * (noise(P * A(1, 1, 0.15), 160, sd) - 0.5)
            L = Line([cz + R[2] * (z0 - cz[2]), cz, cz + R[2] * (z1 - cz[2])], w, thick, ref=Y, n=5)
            out.append((f, k.tube(f, L, (0.15, 0.85), 4, (0, 1), 0.125, 0.06)))
    parts = []
    for name, bone, row in (("teeth_up", "head", up), ("teeth_low", "jaw", down)):
        for j, (f, n) in enumerate(row):
            parts.append(Part(f"{name}{j}", bone, f, n, "tooth", dense=1.15, cage=0.008, e=0.0012))
    return parts


# ---------------------------------------------------------------- the trunk
SPINE = Line([(0, 0.052, 1.455), (0, 0.040, 1.37), (0, 0.046, 1.28), (0, 0.078, 1.18), (0, 0.122, 1.08), (0, 0.142, 0.97), (0, 0.130, 0.87), (0, 0.098, 0.77), (0, 0.068, 0.68), (0, 0.072, 0.60), (0, 0.092, 0.565)], 0.03, ref=(0, -1, 0), n=80)


def _z(z):
    i = int(np.argmin(np.abs(SPINE.c[:, 2] - z)))
    return SPINE.c[i], SPINE.t[i]


NECK = [1.425, 1.375, 1.325, 1.275, 1.222, 1.168]
THOR = [1.118, 1.072, 1.026, 0.980, 0.934, 0.888, 0.842]
LUMB = [0.792, 0.740, 0.688, 0.636, 0.588]


def vertebra(i, z, kind, K):
    c, t = _z(z)
    up = -t if t[2] < 0 else t
    fw = unit(np.array([0, -1, 0]) - up * (up @ np.array([0, -1, 0])))
    X = A(1, 0, 0)
    B = K["bone"]
    rx, ry, h = {"n": (0.036, 0.029, 0.045), "t": (0.034, 0.031, 0.041), "l": (0.044, 0.034, 0.047)}[kind]
    rx, ry = rx * (0.5 + 0.5 * B), ry * (0.5 + 0.5 * B)
    M = np.stack([X, fw, up]).astype(F)
    tw = np.random.default_rng(K["seed"] * 50 + i).uniform(-1, 1, 3) * (5, 4, 6)
    M = (M @ k.rot((1, 0, 0), tw[0]) @ k.rot((0, 1, 0), tw[1]) @ k.rot((0, 0, 1), tw[2])).astype(F)
    G = lambda a, b, v: c + a * M[0] + b * M[1] + v * M[2]                                             # noqa: E731
    if kind == "n":
        sp = [G(0, -0.026, 0.0), G(0, -0.056, -0.008), G(0, -0.080 - (0.014 if i > 3 else 0), -0.018)]
        ts = [G(-0.052, -0.014, 0.0), G(0, -0.020, 0.004), G(0.052, -0.014, 0.0)]
    elif kind == "t":
        sp = [G(0, -0.026, 0.0), G(0, -0.058, -0.016), G(0, -0.084, -0.046)]
        ts = [G(-0.058, -0.045, 0.006), G(0, -0.030, 0.004), G(0.058, -0.045, 0.006)]
    else:
        sp = [G(0, -0.028, 0.0), G(0, -0.060, -0.004), G(0, -0.090, -0.010)]
        ts = [G(-0.082, -0.026, 0.0), G(0, -0.028, 0.004), G(0.082, -0.026, 0.0)]
    LS = Line(sp, [0.015, 0.0085, 0.0095], [0.016, 0.013, 0.012 if kind != "l" else 0.018], ref=M[2], n=8)
    LT = Line(ts, [0.0105, 0.013, 0.0105], [0.011, 0.012, 0.011], ref=M[2], n=8)
    MF, cf = M, c.astype(F)

    def f(P):
        q = (P - cf) @ MF.T
        v = q[:, 2] / (h / 2)
        w = 1 - 0.13 * (1 - np.clip(v * v, 0, 1)) + 0.02 * step(0.7, 1, np.abs(v))
        r = np.sqrt((q[:, 0] / rx) ** 2 + (q[:, 1] / ry) ** 2 + 1e-9)
        d = smax((r - w) * min(rx, ry), np.abs(q[:, 2]) - h / 2 + 0.003 * (1 - np.clip(r, 0, 1)), 0.010)
        d = smin(d, LS.round(P)[0], 0.014)
        d = smin(d, LT.round(P)[0], 0.012)
        d = d + 0.0026 * spots(P, 85, 0.36, i) * (1 - step(0.2, 0.6, np.abs(v)))
        return worn(P, d, (0, 0, 1), (), 0.8, seed=i)
    LB = Line([G(0, 0, -h / 2), G(0, 0, 0), G(0, 0, h / 2)], rx, ry, ref=M[1], n=5)
    net = k.join([k.tube(f, LB, (0.14, 0.86), 6, (1, 1), 0.0, 0.055), k.tube(f, LS, (0.06, 0.85), 4, (0, 1), 0.125 * 0, 0.03), k.tube(f, LT, (0.0, 1.0), 4, (1, 1), 0.0, 0.025)])
    if kind == "n":
        bone = "head" if z > 1.30 else "chest"
    else:
        w = step(0.90, 1.02, z)
        g = step(0.575, 0.655, z)
        ws = {"chest": float(w), "spine": float((1 - w) * g), "hips": float((1 - w) * (1 - g))}
        ws = {n: v for n, v in ws.items() if v > 0.02}
        bone = lambda P, ws=ws: {n: np.full(len(P), v, F) for n, v in ws.items()}                    # noqa: E731
    return Part(f"vert_{kind}{i}", bone, f, net, joints=[(*G(0, 0, h / 2), 0.045), (*G(0, 0, -h / 2), 0.045)], cage=0.010, dense=0.85)


RIBS = dict(W=[0.098, 0.139, 0.166, 0.184, 0.195, 0.198, 0.190], zs=THOR, yf=[-0.108, -0.128, -0.143, -0.154, -0.163, -0.166, -0.150],
            drop=[0.022, 0.042, 0.060, 0.074, 0.084, 0.088, 0.080], zf=[1.106, 1.068, 1.030, 0.992, 0.958, 0.932, 0.0], n=7)


def rib_line(i):
    c, _ = _z(RIBS["zs"][i])
    W, yf, dr, zf = RIBS["W"][i], RIBS["yf"][i], RIBS["drop"][i], RIBS["zf"][i]
    z0 = RIBS["zs"][i] + 0.006
    yb = c[1] + 0.040
    ym, D = (yb + yf) / 2, (yb - yf) / 2
    pts = [(0.030, c[1] + 0.012, z0)]
    for a in (28, 58, 88, 116, 142) if i < 6 else (28, 58, 88, 112):
        t = np.radians(a)
        s, co = np.sin(t), np.cos(t)
        pts.append((W * s ** 0.85, ym + D * np.sign(co) * abs(co) ** 0.9, z0 - dr * (step(0, 125, a) - 0.22 * step(118, 145, a)) - 0.004 * i * step(20, 110, a)))
    if i < 6:
        pts.append((0.030, yf - 0.004, zf))
    return pts


def ribs(K):
    out = []
    B, sx, sy = K["bone"], K["cage"][0], K["cage"][1]
    for i in range(RIBS["n"]):
        for side in (1, -1):
            pts = rib_line(i)
            pts = [(x * (sx if j else 1), y if y > 0.1 else 0.1 + (y - 0.1) * sy, z) for j, (x, y, z) in enumerate(pts)]
            m = len(pts)
            how = K["ribs"].get((side, i))
            if how == "gone":
                pts, m = pts[:2] + [tuple(np.array(pts[1]) * 0.72 + np.array(pts[2]) * 0.28)], 3
            rn = [0.012, 0.0115, 0.010, 0.0095, 0.0095, 0.0090, 0.0095][:m]
            rb = [0.012, 0.0155, 0.0170, 0.0170, 0.0165, 0.0140, 0.0125][:m]
            rn, rb = [r * (0.35 + 0.65 * B) for r in rn], [r * (0.35 + 0.65 * B) for r in rb]
            L = Line(pts, rn, rb, ref=(0, 0, 1), n=30)
            tip = i >= 6 or how in ("gone", "short")
            stop = 0.66 if how == "short" else 1.0
            brk = how in ("gone", "short")
            ce, st, _, ct, _ = L.at(np.array([stop]))
            crack = L.at(np.array([0.52]))[0][0] if how == "crack" else None

            def f(P, L=L, brk=brk, ce=ce[0], ct=ct[0], i=i, crack=crack, stop=stop, whole=how is None and i < 6):
                d, u = L.round(P)
                if whole:                                                                               # the bone ends in a small step, the gristle goes on
                    d = d + 0.0022 * step(0.80, 0.84, u) - 0.0020 * np.exp(-((u - 0.795) / 0.02) ** 2)
                d = d + 0.0020 * step(0.0, 0.5, 1 - np.abs(((P - L.at(u)[0]) * L.at(u)[2]).sum(1)) / 0.012)       # a shallow groove along it
                if brk:
                    cutp = (P - ce) @ ct + 0.016 * (noise(P, 75, i) - 0.5) + 0.004
                    d = smax(d, cutp, 0.0025)
                if crack is not None:
                    d = d + 0.007 * np.exp(-(((P - crack) @ L.at(np.array([0.52]))[3][0] + 0.022 * (noise(P, 45, 3) - 0.5)) / 0.0035) ** 2)
                return worn(P, d, L.t[15], (), 0.8, seed=i)
            if brk:
                us = np.linspace(0.05, stop * (0.78 if how == "gone" else 0.94), 3 if how == "gone" else 5)
            else:
                us = np.array([0.02, 0.16, 0.31, 0.46, 0.61, 0.76, 0.99 if not tip else 0.97])
            net = k.tube(f, L, us, 4, (0, 1 if tip else 0), 0.125, 0.05)
            a, b = (("chest", "spine"))
            w = float(step(0.84, 0.90, RIBS["zs"][i]))
            p = Part(f"rib{i}.l", a if w > 0.5 or i < 6 else a, f, net, joints=[(*pts[0], 0.03)], cage=0.009, dense=0.9, line=L, gristle=0.80 if how is None and i < 6 else None, broken=(tuple(ce[0]), 0.022) if brk else None)
            out.append(p if side > 0 else p.flip())
            if side < 0 and p.more["broken"]:
                c = p.more["broken"][0]
                out[-1].more = dict(p.more, broken=((-c[0], c[1], c[2]), 0.022))
            if side < 0:
                out[-1].more["mirror"] = True
    # the breastbone
    L = Line([(0, -0.106, 1.136), (0, -0.116, 1.100), (0, -0.134, 1.052), (0, -0.152, 0.990), (0, -0.164, 0.935), (0, -0.166, 0.893)], [0.034, 0.041, 0.023, 0.026, 0.028, 0.009], [0.012, 0.0135, 0.012, 0.0115, 0.011, 0.007], ref=(0, -1, 0), n=20)

    def fs(P):
        d, u = L.round(P)
        d = d + 0.0035 * np.exp(-((u - 0.27) / 0.018) ** 2) + 0.002 * np.exp(-((u - 0.82) / 0.015) ** 2)
        d = d - 0.0025 * np.exp(-((((u * 9.0) % 1.0) - 0.5) / 0.16) ** 2) * step(0.3, 0.4, u)
        return worn(P, d, (0, 0, 1), (), 1.0, seed=31)
    q = Part("sternum", "chest", fs, k.tube(fs, L, (0.03, 0.20, 0.36, 0.62, 0.84), 6, (1, 1), 0.0, 0.06), joints=[(0, -0.11, 1.13, 0.03)], cage=0.01)
    q = warp(q, (1, sy, 1), (0, 0.1, 1.0))
    return out + [q]


def shoulders(K):
    B = K["bone"]
    sy = K["cage"][1]
    r = lambda *v: [x * (0.4 + 0.6 * B) for x in v]                                                   # noqa: E731
    y0 = 0.1 + (-0.112 - 0.1) * sy
    col = shaft("collar.l", "chest", [(0.030, y0, 1.142), (0.085, y0 - 0.014, 1.160), (0.140, -0.076, 1.170), (0.190, -0.020, 1.166), (0.222, 0.012, 1.158)],
                r(0.0175, 0.0125, 0.0115, 0.0130, 0.0165), us=(0.03, 0.25, 0.5, 0.75, 0.96), n=5, seed=41)
    c, X, Y = A(0.138, 0.150, 1.012), unit(np.array([0.76, -0.64, 0])), unit(np.array([-0.05, -0.16, 1.0]))
    rim = [(-0.062, 0.088), (-0.074, 0.02), (-0.066, -0.055), (-0.038, -0.118), (-0.018, -0.112), (0.012, -0.040), (0.050, 0.030), (0.080, 0.070), (0.066, 0.100), (0.030, 0.092), (-0.020, 0.106)]
    Z = unit(np.cross(X, Y))
    V = k.curve(np.array(rim + rim[:1]), 45)[:-1]
    spn = Line([(0.082, 0.184, 1.062), (0.128, 0.170, 1.082), (0.180, 0.132, 1.118), (0.222, 0.075, 1.150), (0.240, 0.020, 1.158)], r(0.008, 0.010, 0.011, 0.0115, 0.010), r(0.009, 0.013, 0.014, 0.017, 0.018), ref=(0.5, 0.8, 0.1), n=16)
    nk = Line([(0.172, 0.118, 1.085), (0.186, 0.075, 1.098), (0.190, 0.034, 1.107)], r(0.013, 0.016, 0.019), r(0.018, 0.021, 0.027), n=8)

    def f(P):
        q = P - c
        a, b, z = q @ X, q @ Y, q @ Z
        z = z - 0.012 * (a * a + b * b) / 0.01 * 0.6
        d2 = k.poly(a, b, V)
        t = 0.0055 + 0.005 * step(-0.030, -0.004, d2)
        d = smax(d2, np.abs(z) - t, 0.008)
        d = smin(d, spn.round(P)[0], 0.012)
        d = smin(d, nk.round(P)[0], 0.016)
        return worn(P, d, Y, (), 1.2, seed=43)
    lift = lambda a, b: 0.012 * (a * a + b * b) / 0.01 * 0.6                                           # noqa: E731
    net = k.join([k.disc(f, c, X, Y, rim, (0.62,), lift, 0.05), k.tube(f, spn, (0.10, 0.40, 0.70, 0.95), 4, (0, 1), 0.0, 0.04), k.tube(f, nk, (0.2, 1.0), 5, (0, 1), 0.0, 0.05)])
    blade = Part("blade.l", "chest", f, net, joints=[(0.190, 0.034, 1.107, 0.04), (0.240, 0.02, 1.158, 0.03)], cage=0.012, dense=0.9)
    return [col, col.flip(), blade, blade.flip()]


def pelvis(K):
    sx = K["hips"]
    c, X = A(0.108, 0.030, 0.578), unit(np.array([0.50, -0.86, 0.0]))
    Y = unit(np.array([0.30, 0.10, 0.95]))
    Y = unit(Y - X * (X @ Y))
    Z = unit(np.cross(X, Y))
    rim = [(-0.118, -0.012), (-0.108, 0.038), (-0.066, 0.078), (-0.010, 0.094), (0.050, 0.086), (0.098, 0.050), (0.112, 0.012), (0.082, -0.018), (0.070, -0.050), (0.020, -0.092), (-0.030, -0.070), (-0.070, -0.052)]
    V = k.curve(np.array(rim + rim[:1]), 49)[:-1]
    bow = lambda a, b: -0.9 * (a * a) - 0.6 * b * b                                                    # noqa: E731
    ring = Line([(0.140, -0.012, 0.505), (0.100, -0.075, 0.484), (0.040, -0.106, 0.462), (0.012, -0.108, 0.440), (0.036, -0.082, 0.412), (0.074, -0.020, 0.382), (0.094, 0.035, 0.398), (0.118, 0.045, 0.450), (0.134, 0.026, 0.500)],
                [0.026, 0.0155, 0.0150, 0.0165, 0.0115, 0.0185, 0.0210, 0.0180, 0.024], [0.026, 0.0165, 0.0190, 0.0230, 0.0130, 0.0190, 0.0230, 0.0190, 0.024], n=52)

    def f(P):
        q = P - c
        a, b, z = q @ X, q @ Y, q @ Z
        z = z - bow(a, b)
        d2 = k.poly(a, b, V)
        t = 0.0065 + 0.0085 * step(-0.034, -0.006, d2) * step(-0.03, 0.03, b)
        d = smax(d2, np.abs(z) - t, 0.010)
        d = smin(d, ell(P, (0.140, 0.000, 0.516), (0.036, 0.046, 0.048)), 0.025)
        d = smin(d, ring.round(P)[0], 0.016)
        d = smax(d, 0.0035 - P[:, 0], 0.005)                                                         # where the two halves meet
        d = smax(d, -ell(P, (0.172, -0.006, 0.518), (0.036, 0.033, 0.033)), 0.006)                     # the cup the thigh sits in
        return worn(P, d, X, [(0.17, 0, 0.512, 0.05)], 1.0, seed=51)
    net = k.join([k.disc(f, c, X, Y, rim, (0.66,), bow, 0.06), k.tube(f, ring, (0.02, 0.14, 0.27, 0.38, 0.50, 0.63, 0.76, 0.96), 5, (0, 0), 0.0, 0.05)])
    wing = Part("wing.l", "hips", f, net, joints=[(0.17, 0, 0.512, 0.05), (0.0, -0.106, 0.44, 0.03), (0.04, 0.125, 0.56, 0.05)], cage=0.013)
    wing = warp(wing, (1.10 * sx, 1, 1), (0, 0, 0.5))
    L = Line([(0, 0.092, 0.572), (0, 0.122, 0.530), (0, 0.142, 0.480), (0, 0.142, 0.430), (0, 0.118, 0.392)], [0.062, 0.056, 0.041, 0.022, 0.009], [0.026, 0.025, 0.020, 0.014, 0.008], ref=(0, 1, 0.2), n=18)

    def fs(P):
        M = P.copy()
        M[:, 0] = np.abs(M[:, 0])
        d, u = L.round(P)
        for i in range(4):
            z = 0.552 - i * 0.030
            d = d + 0.010 * np.exp(-(((M[:, 0] - 0.029 + i * 0.003) / 0.0075) ** 2 + ((P[:, 2] - z) / 0.0070) ** 2))
            d = d + 0.0025 * np.exp(-((P[:, 2] - z + 0.015) / 0.003) ** 2)
        d = smin(d, ell(M, (0, 0.165, 0.500), (0.008, 0.012, 0.055)), 0.012)
        return worn(P, d, (0, 0, 1), (), 1.0, seed=52)
    sac = Part("sacrum", "hips", fs, k.tube(fs, L, (0.04, 0.30, 0.55, 0.80), 6, (1, 1), 0.0, 0.10), joints=[(0, 0.10, 0.56, 0.06)], cage=0.012, dense=0.9)
    sac = warp(sac, (1.10 * sx, 1, 1), (0, 0, 0.5))
    return [wing, wing.flip(), sac]


# ---------------------------------------------------------------- the arm (his left, held straight out: palm down, thumb ahead)
def stout(B, limb):
    """A limb's widths: all by the skeleton's own thickness, and the shafts by `limb` more than the ends, so an arm or a leg
    still shows at the size it has in the story."""
    return lambda *v: [x * B * (limb + (1.14 - limb) * float(step(0.018, 0.036, np.float64(x)))) for x in v]


def arm(K):
    B = K["bone"]
    r = stout(B, K["limb"])
    X, Z = (1, 0, 0), (0, 0, 1)
    out = []
    hum = shaft("humerus.l", "upperarm.l", [(0.214, 0.001, 1.107), (0.248, 0.002, 1.106), (0.300, 0.002, 1.107), (0.360, 0.005, 1.107), (0.408, 0.011, 1.107), (0.438, 0.013, 1.107)],
                r(0.034, 0.0265, 0.0190, 0.0175, 0.0185, 0.0190), r(0.036, 0.0265, 0.0195, 0.0180, 0.0250, 0.0300), us=(0.0, 0.14, 0.32, 0.60, 0.82, 1.0), n=6,
                lumps=[((0.232, -0.014, 1.124), r(0.022, 0.018, 0.018)), ((0.432, 0.012, 1.137), r(0.018, 0.015, 0.015)), ((0.434, 0.012, 1.080), r(0.017, 0.014, 0.014)), ((0.443, 0.006, 1.107), r(0.012, 0.019, 0.026))], seed=61, joints=[(0.214, 0, 1.107, 0.042), (0.440, 0.012, 1.107, 0.038)])
    out.append(hum)
    out.append(shaft("ulna.l", "lowerarm.l", [(0.434, 0.040, 1.106), (0.464, 0.034, 1.105), (0.520, 0.027, 1.108), (0.600, 0.028, 1.112), (0.668, 0.025, 1.111), (0.703, 0.024, 1.110)],
                     r(0.0135, 0.0190, 0.0130, 0.0112, 0.0105, 0.0135), r(0.0150, 0.0205, 0.0150, 0.0122, 0.0110, 0.0135), us=(0.02, 0.14, 0.34, 0.66, 0.96), n=5,
                     lumps=[((0.468, 0.016, 1.104), r(0.015, 0.014, 0.017))], seed=62))
    out.append(shaft("radius.l", "lowerarm.l", [(0.470, -0.014, 1.109), (0.496, -0.015, 1.108), (0.550, -0.019, 1.104), (0.620, -0.022, 1.103), (0.675, -0.017, 1.106), (0.707, -0.012, 1.107)],
                     r(0.0165, 0.0115, 0.0110, 0.0120, 0.0170, 0.0220), r(0.0165, 0.0115, 0.0115, 0.0120, 0.0145, 0.0170), us=(0.02, 0.18, 0.42, 0.72, 0.96), n=5, seed=63))
    out += hand(K)
    return out


FINGERS = dict(  # y at the wrist, at the knuckle; z of the knuckle; metacarpal's end x; the length of the three joints; how far each bends; how it fans
    index=(-0.026, -0.046, 1.114, 0.862, 0.120, (16, 20, 16), -5), middle=(-0.008, -0.015, 1.118, 0.868, 0.133, (20, 24, 18), -1),
    ring=(0.010, 0.016, 1.114, 0.860, 0.125, (25, 28, 20), 3), little=(0.026, 0.044, 1.106, 0.848, 0.100, (30, 30, 22), 8))


def small(name, bone, a, b, r0, seed, ref=(0, 1, 0), tip=False, us=None, n=4, caps=(0, 1), mid=0.66, bow=0.0, B=1.0, dense=0.85):
    """A finger's or a toe's bone: a base, a waist, a knuckle (or a blunt point)."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    up = unit(np.cross(b - a, np.array(ref, float)))
    p = lambda u, w=0.0: tuple(a + (b - a) * u + up * w * L)                                            # noqa: E731
    r0 = r0 * B
    if tip:
        pts, rn = [p(0), p(0.3), p(0.7), p(1)], [r0, r0 * 0.70, r0 * 0.62, r0 * 0.42]
    else:
        pts, rn = [p(0), p(0.28, bow), p(0.65, bow), p(0.9), p(1)], [r0 * 1.02, r0 * mid * 1.06, r0 * mid, r0 * 0.98, r0 * 0.90]
    return shaft(name, bone, pts, rn, us=us or ((0.02, 0.45) if tip else (0.03, 0.45, 0.93)), n=n, caps=caps, ref=ref, phase=0.125, grain=0.5, seed=seed, joints=[(*a, r0 * 1.7), (*b, r0 * 1.7)] if not tip else [(*a, r0 * 1.7)], cage=0.006, dense=dense)


def hand(K):
    B = K["bone"] * 1.10
    out = []
    # eight small bones of the wrist in two rows, one form
    row = [(0.727, -0.022, 1.108, 0.0170), (0.726, 0.002, 1.110, 0.0165), (0.728, 0.024, 1.107, 0.0150), (0.755, -0.030, 1.107, 0.0155), (0.752, -0.011, 1.112, 0.0160), (0.753, 0.010, 1.113, 0.0165), (0.751, 0.029, 1.106, 0.0145)]

    def fc(P):
        d = np.full(len(P), 9.0, F)
        for x, y, z, r in row:
            d = smin(d, ell(P, (x, y, z), (r * B * (1.12 - 0.2 * (y > 0)), r * B * 0.95, r * B * (0.92 + 0.2 * (x > 0.74)))), 0.003)
        return worn(P, d, (1, 0, 0), (), 0.6, seed=70)
    rim = [(-0.030, -0.016), (-0.018, -0.040), (0.010, -0.046), (0.030, -0.030), (0.034, 0.0), (0.028, 0.030), (0.006, 0.044), (-0.022, 0.036), (-0.030, 0.012)]
    out.append(Part("wrist.l", "wrist.l", fc, k.disc(fc, (0.740, 0.0, 1.109), (1, 0, 0), (0, 1, 0), rim, (0.6,), None, 0.05), joints=[(0.740, 0, 1.109, 0.05)], cage=0.010, dense=0.9))
    for i, (n, (y0, y1, z1, x1, Lf, bend, fan)) in enumerate(FINGERS.items()):
        a = np.array((0.768, y0, 1.110))
        b = np.array((x1, y1, z1))
        out.append(small(f"palm_{n}.l", "hand.l", a, b, 0.0128, 71 + i, us=(0.0, 0.45, 1.0), B=B, bow=0.05, caps=(0, 0)))
        s = np.array((1, 0.62, 0.52))
        s = s / s.sum() * Lf
        p, ang, f = b + unit(b - a) * 0.004, 0.0, np.radians(fan)
        for j in range(3):
            ang += np.radians(bend[j])
            q = p + s[j] * np.array((np.cos(ang) * np.cos(f), np.cos(ang) * np.sin(f), -np.sin(ang)))
            rr = (0.0122, 0.0108, 0.0098)[j]
            out.append(small(f"{n}{j}.l", "hand.l", p, q - (q - p) * 0.03, rr, 80 + i * 4 + j, tip=j == 2, B=B, us=(0.0, 0.45, 1.0) if j == 0 else (0.0, 1.0) if j == 1 else (0.0, 0.80), caps=(0, 0 if j < 1 else 1)))
            p = q
    pts = [(0.742, -0.040, 1.098), (0.784, -0.074, 1.082), (0.826, -0.094, 1.066), (0.862, -0.101, 1.048)]
    for j in range(3):
        out.append(small(f"thumb{j}.l", "hand.l", pts[j], np.array(pts[j + 1]) * 0.97 + np.array(pts[j]) * 0.03, (0.0140, 0.0128, 0.0112)[j], 97 + j, ref=(0.5, 0.5, 0.6), tip=j == 2, B=B, us=(0.0, 0.45, 1.0) if j == 0 else (0.0, 1.0) if j == 1 else (0.0, 0.80)))
    return out


# ---------------------------------------------------------------- the leg (his left)
def leg(K):
    B, sx = K["bone"], K["hips"]
    r = stout(B, K["limb"])
    Y = (0, 1, 0)
    fem = shaft("femur.l", "upperleg.l", [(0.164, -0.004, 0.524), (0.200, 0.0, 0.504), (0.205, -0.004, 0.450), (0.190, -0.010, 0.390), (0.178, -0.008, 0.340), (0.171, -0.006, 0.312)],
                r(0.0200, 0.0220, 0.0220, 0.0205, 0.0260, 0.0380), r(0.0200, 0.0220, 0.0215, 0.0205, 0.0230, 0.0280), ref=Y, us=(0.0, 0.20, 0.38, 0.62, 0.82, 1.0), n=6,
                lumps=[((0.166, -0.004, 0.523), r(0.031, 0.031, 0.031)), ((0.218, 0.006, 0.522), r(0.021, 0.024, 0.028)), ((0.196, 0.010, 0.309), r(0.021, 0.027, 0.023)), ((0.147, 0.010, 0.308), r(0.021, 0.027, 0.023)), ((0.150, -0.002, 0.326), r(0.020, 0.018, 0.020))],
                carve=lambda P, d: smax(d, -ell(P, (0.171, 0.020, 0.290), (0.010, 0.030, 0.022)), 0.010), seed=101, joints=[(0.166, 0, 0.523, 0.036), (0.171, 0, 0.308, 0.045)])
    cap = lambda P: worn(P, ell(P, (0.171, -0.041, 0.304), (0.0245 * B, 0.0165, 0.0255 * B)), Y, [(0.171, -0.05, 0.305, 0.03)], 1.0, 0.6, 102)     # noqa: E731
    rim = [(0.025 * np.cos(a), 0.026 * np.sin(a)) for a in np.arange(6) / 6 * 2 * np.pi]
    kneecap = Part("kneecap.l", "lowerleg.l", cap, k.disc(cap, (0.171, -0.041, 0.304), (1, 0, 0), (0, 0, 1), rim, (0.62,), None, 0.05), joints=[(0.171, -0.041, 0.304, 0.03)], cage=0.008)
    tib = shaft("tibia.l", "lowerleg.l", [(0.168, 0.000, 0.273), (0.166, -0.004, 0.250), (0.163, -0.006, 0.205), (0.162, 0.004, 0.162), (0.163, 0.012, 0.128)],
                r(0.0410, 0.0290, 0.0195, 0.0180, 0.0250), r(0.0290, 0.0250, 0.0210, 0.0180, 0.0225), ref=Y, us=(0.0, 0.20, 0.52, 0.80, 1.0), n=6,
                lumps=[((0.168, -0.024, 0.250), r(0.013, 0.012, 0.018)), ((0.139, 0.012, 0.112), r(0.011, 0.015, 0.019))], seed=103, joints=[(0.168, 0, 0.275, 0.05), (0.160, 0.010, 0.135, 0.04)])
    fib = shaft("fibula.l", "lowerleg.l", [(0.212, 0.018, 0.256), (0.212, 0.020, 0.215), (0.206, 0.020, 0.160), (0.200, 0.016, 0.100)], r(0.0135, 0.0085, 0.0085, 0.0125), us=(0.04, 0.35, 0.72, 0.95), n=4, phase=0.125, ref=Y, seed=104)
    return [fem, kneecap, tib, fib] + foot(K)


def foot(K):
    B = K["bone"]
    out = []
    heel = Line([(0.172, 0.118, 0.036), (0.172, 0.082, 0.048), (0.172, 0.040, 0.070), (0.172, 0.005, 0.084), (0.171, -0.040, 0.066)], [0.024, 0.027, 0.030, 0.031, 0.034], [0.034, 0.030, 0.028, 0.026, 0.022], n=14)

    def f(P):
        d, _ = heel.round(P)
        d = smin(d, ell(P, (0.171, 0.012, 0.096), (0.029 * B, 0.032, 0.026)), 0.010)                   # the ankle's own bone
        d = smin(d, ell(P, (0.172, 0.125, 0.030), (0.022, 0.016, 0.026)), 0.014)
        for pts, w in (([(0.12, -0.004, 0.10), (0.172, -0.010, 0.125), (0.22, -0.004, 0.09)], 0.004), ([(0.125, -0.022, 0.05), (0.172, -0.026, 0.11), (0.215, -0.018, 0.05)], 0.0035), ([(0.14, 0.05, 0.10), (0.142, 0.02, 0.07), (0.14, -0.01, 0.060)], 0.004), ([(0.204, 0.06, 0.095), (0.204, 0.02, 0.072), (0.205, -0.01, 0.068)], 0.004)):
            d = d + 0.007 * seam(P, pts, w * 1.2, 0.002, 60, 2)
        d = smax(d, 0.006 - P[:, 2], 0.006)
        return worn(P, d, (0, 1, 0), [(0.171, 0.012, 0.115, 0.04)], 0.8, seed=110)
    net = k.join([k.tube(f, heel, (0.03, 0.28, 0.55, 0.76, 0.97), 6, (1, 1), 0.0, 0.09)])
    out.append(Part("ankle.l", "foot.l", f, net, joints=[(0.171, 0.012, 0.115, 0.045)], cage=0.012))
    for i in range(5):                                       # great toe first, on the inner side
        g = i / 4
        x0, x1 = 0.147 + 0.052 * g, 0.130 + 0.086 * g
        y0, y1 = -0.036 + 0.022 * g, -0.128 + 0.034 * g ** 1.3
        r = 0.0165 if i == 0 else 0.0125 - 0.0008 * i
        a, b = (x0, y0, 0.066 - 0.022 * g), (x1, y1, 0.026 - 0.006 * g)
        out.append(small(f"sole{i}.l", "foot.l", a, b, r, 120 + i, ref=(1, 0, 0), us=(0.0, 0.5, 1.0), caps=(0, 0), B=B, bow=-0.05))
        L = (0.072, 0.066, 0.060, 0.053, 0.044)[i]
        c = np.array(b) + (0.002 * (g - 0.3), -0.005, 0)
        e = c + np.array((0.010 * (g - 0.35), -L, -0.008))
        m = c + (e - c) * 0.55 + (0, 0, 0.008)
        LT = Line([c, c + (m - c) * 0.6 + (0, 0, 0.002), m, m + (e - m) * 0.4, e], [r * 0.95, r * 0.66, r * 0.88, r * 0.70, r * 0.42], ref=(1, 0, 0), n=10)

        def ft(P, LT=LT, i=i):
            d, u = LT.round(P)
            d = d + 0.004 * np.exp(-((u - 0.52) / 0.035) ** 2)
            return worn(P, d, (0, 1, 0), (), 0.5, seed=130 + i)
        out.append(Part(f"toe{i}.l", "toes.l", ft, k.tube(ft, LT, (0.0, 0.86), 4, (0, 1), 0.125, 0.05), joints=[(*c, r * 1.8), (*m, r * 1.2)], cage=0.006, dense=0.85))
    return out


# ---------------------------------------------------------------- one skeleton's bones
def both(ps, lost=()):
    out = []
    for p in ps:
        for q in (p, p.flip()):
            if q.name not in lost:
                out.append(q)
    return out


def bones(K):
    import skel_gear_v4 as gear
    on, rest = gear.worn(K["kind"], K)
    head = [skull(K), *both([arch()]), jaw(K), *teeth(K), *gear.eyes(K), *on]
    head = [warp(p, K["head"], HINGE) for p in head]
    trunk = [vertebra(i, z, "n", K) for i, z in enumerate(NECK)] + [vertebra(i + 6, z, "t", K) for i, z in enumerate(THOR)] + [vertebra(i + 13, z, "l", K) for i, z in enumerate(LUMB)]
    trunk += ribs(K) + shoulders(K) + pelvis(K)
    return head + trunk + both(arm(K) + leg(K), K.get("lost", ())) + rest
