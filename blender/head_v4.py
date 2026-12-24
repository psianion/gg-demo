"""A head: one net of quads for everybody, over a skull that is each one's own.

A head is worked in its own measure: one unit is chin to crown, the eyes lie on z = 0, the face looks along -y. The net
is the same for all (rings round the eyes and the mouth, a line along the jaw, a pole on the crown, under the hair) and
is told by the measures where to lie; the form is bone first (skull, brow, cheekbone, jaw, chin), then what lies on it.
"""
import numpy as np

import base_v4 as b
import sdf_v3 as s
from sdf_v3 import A, F

HUMAN = dict(
    skull=((0, 0.045, 0.165), (0.325, 0.425, 0.335)), forehead=((0, -0.115, 0.165), (0.262, 0.292, 0.235)), nape=((0, 0.21, -0.02), (0.235, 0.215, 0.205)),
    glabella=(-0.368, 0.055), brow=((0.055, -0.366, 0.070), (0.125, -0.346, 0.094), (0.205, -0.286, 0.086), (0.258, -0.200, 0.046)), brow_r=(0.026, 0.030, 0.028, 0.024),
    maxilla=((0, -0.145, -0.120), (0.248, 0.236, 0.255)), malar=((0.160, -0.262, -0.100), (0.212, -0.205, -0.086), (0.258, -0.100, -0.064), (0.284, 0.010, -0.052)), malar_r=(0.038, 0.036, 0.024, 0.016),
    jaw=((0.228, 0.050, -0.150), (0.212, 0.020, -0.285), (0.150, -0.150, -0.396), (0.055, -0.268, -0.452)), jaw_r=(0.034, 0.038, 0.038, 0.040), mandible=((0, -0.070, -0.255), (0.236, 0.250, 0.200)),
    mastoid=((0.196, 0.085, -0.120), (0.086, 0.110, 0.130)),
    chin=((0, -0.292, -0.434), (0.070, 0.054, 0.054)), muzzle=((0, -0.244, -0.275), (0.136, 0.138, 0.120)), socket=((0.142, -0.418, 0.000), (0.092, 0.080, 0.062)),
    ridge=((0.040, -0.366), (0.005, -0.374), (-0.050, -0.412), (-0.110, -0.446), (-0.150, -0.464), (-0.172, -0.456), (-0.192, -0.426)), nose_w=((0.040, 0.022, 0.075), (0.000, 0.016, 0.058), (-0.050, 0.019, 0.058), (-0.110, 0.022, 0.064), (-0.150, 0.028, 0.060), (-0.192, 0.020, 0.050)), nose_top=0.045, nose_z=-0.186,
    tip=((0, -0.450, -0.150), (0.034, 0.032, 0.031)), wing=((0.044, -0.402, -0.160), (0.021, 0.044, 0.028)), hole=((0.0225, -0.436, -0.186), (0.0105, 0.026, 0.015)),
    eye=(0.134, -0.312, 0.0), r=0.066, wide=56, up=20, low=28, tilt=3.0, turn=7.0, fold=6.5,
    mouth=dict(w=0.122, z=-0.282, smile=0.016, bow=0.010, up=0.030, low=0.037, fat_up=0.0095, fat_low=0.0125),
    neck=((0, 0.075, -0.20), (0, 0.165, -0.88)), neck_r=(0.190, 0.200), sterno=0.034, adam=0.016, fold_deep=0.006, cheek_fat=0.0,
    ear=(0.296, 0.052, -0.070), rows=None, face=None, nose_net=None,
)
# rows from the crown down: how high each lies at the front, at 60 degrees round, at the ear (90), at 120, and at the back
ROWS = np.array([
    (0.505, 0.505, 0.505, 0.505, 0.505), (0.480, 0.480, 0.480, 0.480, 0.475), (0.430, 0.430, 0.430, 0.430, 0.415), (0.355, 0.355, 0.355, 0.350, 0.325), (0.270, 0.272, 0.270, 0.260, 0.225), (0.180, 0.186, 0.190, 0.170, 0.130),
    (0.098, 0.110, 0.120, 0.090, 0.050), (0.052, 0.062, 0.072, 0.040, -0.010), (0.000, 0.004, 0.025, -0.010, -0.070), (-0.050, -0.050, -0.022, -0.060, -0.130), (-0.096, -0.096, -0.068, -0.110, -0.190),
    (-0.130, -0.130, -0.105, -0.150, -0.240), (-0.160, -0.162, -0.140, -0.190, -0.290), (-0.190, -0.194, -0.175, -0.230, -0.335), (-0.208, -0.226, -0.208, -0.268, -0.375),
    (-0.246, -0.258, -0.236, -0.302, -0.410), (-0.284, -0.288, -0.262, -0.334, -0.445), (-0.326, -0.318, -0.286, -0.364, -0.480), (-0.370, -0.350, -0.310, -0.394, -0.515),
    (-0.425, -0.388, -0.334, -0.424, -0.550), (-0.486, -0.428, -0.362, -0.456, -0.585)], F)
AZ = (0, 60, 90, 120, 180)
ROUND = np.array([0, 7, 14, 22, 31, 40, 50, 60, 72, 85, 99, 115, 134, 157, 180], F)               # the net's columns, front to back
C, R0 = len(ROUND), len(ROWS)
FACE = {                                                                                        # where the first eight columns lie on the face's rows (x)
    6: (0, .030, .058, .096, .136, .172, .206, .240), 7: (0, .026, .050, 0, 0, 0, 0, .250), 8: (0, .023, .046, 0, 0, 0, 0, .254), 9: (0, .026, .050, 0, 0, 0, 0, .250), 10: (0, .030, .060, .094, .130, .166, .204, .242),
    11: (0, .030, .060, .092, .126, .162, .200, .238), 12: (0, .021, .056, .086, .120, .156, .194, .232), 13: (0, .012, .046, .080, .112, .146, .186, .226),
    14: (0, .012, .036, .066, .100, .136, .180, .222), 15: (0, 0, 0, 0, 0, .160, .196, .226), 16: (0, 0, 0, 0, 0, .166, .200, .226), 17: (0, 0, 0, 0, 0, .152, .190, .216), 18: (0, .024, .050, .076, .102, .126, .164, .196),
    19: (0, .022, .046, .070, .096, .124, .154, .182), 20: (0, .020, .042, .066, .092, .118, .146, .172)}
EYE_BOX, MOUTH_BOX = (6, 10, 2, 7), (14, 18, 0, 5)
O_HEAD = A(0, -0.03, 0.03)


class Head:
    def __init__(self, **kw):
        self.M = dict(HUMAN, **kw)
        M = self.M
        self.mo = dict(HUMAN["mouth"], **M["mouth"])
        self.c, self.r = A(*M["eye"]), M["r"]
        self.T = s.rot((0, 1, 0), M["tilt"]) @ s.rot((0, 0, 1), M["turn"])                        # rows: the eye's own right, back and up
        x = np.linspace(0, self.mo["w"] * 1.5, 40, dtype=F)
        self.mx = x
        self.my = front(self.bone, np.stack([x, self.zm(x)], 1))

    # ---- the form
    def bone(self, P0):
        """The head without its lips, nose holes or lids."""
        M, P = self.M, b.mirror(P0)
        d = s.ell(P, *M["skull"])
        d = s.smin(d, s.ell(P, *M["forehead"]), 0.09)
        d = s.smin(d, s.ell(P, *M["nape"]), 0.10)
        d = s.smin(d, s.ell(P, *M["maxilla"]), 0.10)
        d = s.smin(d, s.ell(P, *M["mandible"]), 0.09)
        j, _ = s.tube(P, M["jaw"], M["jaw_r"], 18)
        d = s.smin(d, j, 0.050)
        m, _ = s.tube(P, M["malar"], M["malar_r"], 14)
        d = s.smin(d, m, 0.100)
        d = s.smin(d, s.ell(P, *M["mastoid"]), 0.08)
        if M["cheek_fat"]:
            d = s.smin(d, s.ell(P, (0.165, -0.215, -0.200), A(1, 1, 1) * F(M["cheek_fat"])), 0.09)
        d = s.smin(d, s.ell(P, *M["muzzle"]), 0.075)
        d = s.smin(d, s.ell(P, *M["chin"]), 0.055)
        d = s.smax(d, -s.ell(P, *M["socket"]), 0.055)
        w, _ = s.tube(P, ((0, M["glabella"][0], M["glabella"][1]),) + tuple(M["brow"]), (M["brow_r"][0],) + tuple(M["brow_r"]), 18)
        d = s.smin(d, w, 0.050)
        d = s.smax(d, -s.ell(P, (0.375, -0.185, 0.095), (0.080, 0.150, 0.120)), 0.07)               # the temple
        n0, n1 = M["neck"]
        nk = s.cone(P * A(1, 1, 1), n0, n1, *M["neck_r"])
        nk = s.smin(nk, s.cone(P, (0.075, 0.215, -0.18), (0.100, 0.235, -0.92), 0.075, 0.080), 0.10)     # the two cords at the back
        d = s.smin(d, nk, 0.055)
        if M.get("under"):                                                                        # the trunk it stands on
            d = s.smin(d, M["under"](P0), 0.07)
        if M["sterno"]:
            st = s.cone(P, (0.262, 0.085, -0.190), (0.050, -0.030, -0.880), M["sterno"], M["sterno"] * 0.72)
            d = s.smin(d, st, 0.040)
        if M["adam"]:
            d = s.smin(d, s.ell(P, (0, -0.092, -0.640), (0.030, M["adam"] + 0.012, 0.042)), 0.045)
        return d

    def nose(self, P0):
        M, P = self.M, b.mirror(P0)
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        g, w = np.array(M["ridge"], F)[::-1], np.array(M["nose_w"], F)[::-1]
        yr = s.prof(z, g[:, 0], g[:, 1])
        t = np.clip((y - yr) / 0.075, -0.2, 1.6)
        wide = s.prof(z, w[:, 0], w[:, 1]) + (s.prof(z, w[:, 0], w[:, 2]) - s.prof(z, w[:, 0], w[:, 1])) * np.clip(t, 0, 1.6)
        n = s.smax((x - wide) * 0.88, (yr - y) * 0.86, 0.020)
        n = s.smax(s.smax(n, z - M["nose_top"], 0.03), M["nose_z"] + 0.004 - z + 0.10 * (yr + 0.03 - y) * 0, 0.022)
        n = np.maximum(n, y + 0.15)
        n = s.smin(n, s.ell(P, *M["tip"]), 0.022)
        n = s.smin(n, s.ell(P, *M["wing"]), 0.018)
        wc, wr = A(*M["wing"][0]), A(*M["wing"][1])
        crease = b.ridge(s.norm((P - wc) / (wr * A(1.22, 1.1, 1.18))) - 1, 0.13) * s.step(-0.004, 0.012, P[:, 0] - wc[0] * 0.75) * s.step(0.020, -0.010, P[:, 1] - wc[1] - 0.020)
        return n, crease

    def zm(self, x):
        """The line between the lips."""
        m = self.mo
        t = np.abs(x) / m["w"]
        return (m["z"] + m["smile"] * np.clip(t, 0, 1.6) ** 2.2 - 0.0045 * np.exp(-(t / 0.20) ** 2) + 0.0025 * np.exp(-((t - 0.36) / 0.2) ** 2)).astype(F)

    def rim(self, x, upper):
        """The border of the red of the lips."""
        m = self.mo
        t = np.clip(np.abs(x) / m["w"], 0, 1)
        if upper:
            h = m["up"] * (1 - t ** 2.1) ** 0.85 - m["bow"] * np.exp(-(t / 0.13) ** 2) * 0.8 + 0.0035 * np.exp(-((t - 0.24) / 0.10) ** 2)
        else:
            h = -m["low"] * (1 - t ** 2.4) ** 0.8
        h = h + (1 if upper else -1) * m.get("open", 0.0) * np.sqrt(1 - t ** 2)
        return self.zm(x) + h.astype(F)

    def lips(self, P0):
        """Two soft rolls along the line of the mouth, and how far a point is into the red."""
        P, m = b.mirror(P0), self.mo
        x, z = P[:, 0], P[:, 2]
        t = np.clip(x / m["w"], 0, 1.2)
        y = np.interp(x, self.mx, self.my).astype(F)
        z0 = self.zm(x)
        out = None
        for up, fat, h in ((True, m["fat_up"], m["up"]), (False, m["fat_low"], m["low"])):
            k = np.sqrt(np.clip(1 - np.clip(t, 0, 1) ** 2.2, 0, 1)) + 0.02
            full = 1.0 if up else 1.0
            if up:
                full = 1 + 0.20 * np.exp(-(t / 0.16) ** 2)
            rz, ry = h * 0.62 * k, fat * 1.15 * k * full + 0.004
            c = z0 + (1 if up else -1) * (h * 0.44 + m.get("open", 0.0)) * k
            q = np.hypot((z - c) / rz, (P[:, 1] - y - fat * 0.35) / ry)
            e = (q - 1) * np.minimum(rz, ry) * 0.9 + np.maximum(x - m["w"] * 1.02, 0)
            out = e if out is None else s.smin(out, e, 0.004)
        red = np.where(z > z0, self.rim(x, True) - z, z - self.rim(x, False))
        return out, np.where(x > m["w"], np.minimum(red, m["w"] - x), red)

    def form(self, P0):
        """Everything the head's net is sent out to."""
        M, P = self.M, b.mirror(P0)
        d = self.bone(P0)
        n, crease = self.nose(P0)
        d = s.smin(d, n, 0.030)
        d = d + 0.0065 * crease
        nz = M["nose_z"]
        wx = M["wing"][0][0] + M["wing"][1][0]
        y = P[:, 1] < -0.12
        fold, t = b.near(P[:, [0, 2]], ((wx + 0.010, nz + 0.040), (wx + 0.034, nz + 0.004), (self.mo["w"] * 0.86 + 0.030, self.mo["z"] + 0.030), (self.mo["w"] + 0.042, self.mo["z"] - 0.030)))
        d = d + M["fold_deep"] * b.ridge(fold, 0.016) * b.taper(t, 0.2, 0.45) * y
        phil = b.ridge(P[:, 0], 0.0095) - 0.55 * b.ridge(P[:, 0] - 0.020, 0.0075)
        d = d + 0.0055 * phil * s.step(self.mo["z"] + self.mo["up"] * 0.7, self.mo["z"] + self.mo["up"] * 1.4, P[:, 2]) * s.step(nz + 0.002, nz - 0.012, P[:, 2]) * y
        lp, _ = self.lips(P0)
        d = s.smin(d, lp, 0.012)
        d = d + 0.0065 * b.ridge(b.near(P[:, [0, 2]], ((0, self.mo["z"] - self.mo["low"] * 1.62), (0.040, self.mo["z"] - self.mo["low"] * 1.52), (0.075, self.mo["z"] - self.mo["low"] * 1.2)))[0], 0.018) * y
        w = self.mo["w"]
        corner = s.norm((P - A(w * 1.05, np.interp(w, self.mx, self.my), self.zm(A(w))[0])) / A(0.020, 0.030, 0.020))
        d = d + 0.0085 * np.exp(-corner ** 2)
        d = s.smax(d, -s.ell(P, M["hole"][0], M["hole"][1], s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14)), 0.006)
        ball = s.norm((P - self.c) @ self.T.T * A(1, 1, 1)) - self.r * 1.085                       # the lids' swelling
        return s.smin(d, np.maximum(ball, P[:, 1] - self.c[1] - 0.020), 0.045)

    # ---- the eye
    def look(self, u, v, rho):
        """A spot on the eye's own ball: u degrees outward, v up, rho its radii from the middle."""
        u, v = np.radians(u), np.radians(v)
        d = np.stack([np.sin(u) * np.cos(v), -np.cos(u) * np.cos(v), np.sin(v)], -1)
        return self.c + (d @ self.T) * (np.asarray(rho)[..., None] * self.r)

    def slit(self, k, more=0.0):
        """The edge of the opening. k goes round it, 0 to 1: the inner corner, over the top (0.25), the outer (0.5), below."""
        M = self.M
        k = np.asarray(k) % 1.0
        top = k < 0.5
        q = np.where(top, k * 2, (1 - k) * 2)
        W = M["wide"]
        u = -W * np.cos(np.pi * q)
        u = np.where(u < 0, u * 1.03, u)
        e = np.maximum(np.sin(np.pi * np.clip(np.where(top, q ** 0.90, q ** 1.12), 0, 1)), 0)
        v = np.where(top, (M["up"] + more) * e ** 0.72, -(M["low"] + more) * e ** 0.80)
        v = v - 3.5 * np.exp(-(q / 0.13) ** 2)
        return u * (1 + more / W * 0.45), v

    # ---- the net
    def net(self):
        M = self.M
        rows, face = ROWS if M["rows"] is None else np.asarray(M["rows"], F), FACE if M["face"] is None else M["face"]
        T = np.zeros((R0, C, 3), F)
        O = np.tile(O_HEAD, (R0, C, 1)).astype(F)
        for r in range(R0):
            z = np.interp(ROUND, AZ, rows[r]).astype(F)
            a = np.radians(ROUND)
            k = np.sqrt(np.clip(1 - (np.clip(z - 0.06, 0, 0.5) / 0.448) ** 2, 0.0, 1))
            k = k * (r > 0)                                                                       # the crown closes in one point
            low = s.step(-0.15, -0.50, z)
            rx, ry = 0.33 * k * (1 - 0.40 * low), 0.44 * k * (1 - 0.35 * low)
            T[r] = np.stack([rx * np.sin(a), 0.02 - ry * np.cos(a) + 0.03 * low, z], 1)
            if r in face:
                x = np.array(face[r], F)
                x = x * (self.spread(r) if M["face"] is None else 1)
                zz = z[:8].copy()
                got = [i for i in range(8) if i == 0 or x[i] > 0]
                y = front(self.form, np.stack([x[got], zz[got]], 1))
                T[r, got] = np.stack([x[got], y, zz[got]], 1)
        if M["face"] is None:
            T[6:11, 2:8, 0] += self.c[0] - 0.134
        if M["nose_net"]:                                                                         # a nose too long to be seen from inside the head has a middle line of its own
            for r, (o, q) in M["nose_net"].items():
                O[r, :3] = o
                T[r, :3] = q
        # the neck: rings that lie across it
        rows = [T]
        necks = []
        for i, (zf, zb) in enumerate(((-0.520, -0.625), (-0.575, -0.665), (-0.660, -0.730), (-0.760, -0.810), (-0.880, -0.900))):
            a = np.radians(ROUND)
            z = b.lerp(zf, zb, (1 - np.cos(a)) / 2).astype(F)
            t = (z - M["neck"][0][2]) / (M["neck"][1][2] - M["neck"][0][2])
            y = b.lerp(M["neck"][0][1], M["neck"][1][1], np.clip(t, 0, 1))
            q = (0.25, 0.60, 0.90, 1, 1)[i]
            o = np.stack([a * 0, y, z], 1).astype(F)
            d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
            p = o + d * 0.22
            if i == 0:
                fr = np.exp(-(a / 0.75) ** 2)[:, None]
                p = p * (1 - fr) + np.stack([0.17 * np.sin(a), -0.205 + a * 0, z * 0 - 0.500], 1) * fr
            necks.append((b.lerp(np.tile(O_HEAD, (C, 1)), o, q).astype(F), p.astype(F)))
        for zf, zs, zb, rx, yf in M.get("bib", ()):                                              # what an open collar shows, down onto the chest
            a = np.radians(ROUND)
            z = np.interp(ROUND, (0, 45, 90, 180), (zf, b.lerp(zf, zs, 0.45), zs, zb)).astype(F)
            o = np.stack([0.4 * rx * np.sin(a), 0.10 + 0 * a, np.maximum(z, -1.05)], 1).astype(F)
            necks.append((o, np.stack([rx * np.sin(a), 0.10 - (0.10 - yf) * np.cos(a), z], 1).astype(F)))
        if M.get("neck_net"):
            necks = [(np.asarray(o, F), np.asarray(q, F)) for o, q in M["neck_net"]]
        T = np.concatenate([T] + [n[1][None] for n in necks])
        O = np.concatenate([O] + [n[0][None] for n in necks])
        D = s.unit(T - O)
        R = len(T)
        # even out what is free to move
        fixed = np.zeros((R, C), bool)
        fixed[6:15, :8] = True
        fixed[14:19, :6] = True
        fixed[0] = True
        fixed[R0:] = True
        for _ in range(3):
            E = D.copy()
            E[1:-1, 1:-1] = s.unit(D[1:-1, 1:-1] * 2 + D[:-2, 1:-1] + D[2:, 1:-1] + D[1:-1, :-2] + D[1:-1, 2:])
            D = np.where(fixed[..., None], D, E)
        D = D * np.linalg.norm(T - O, axis=2, keepdims=True)                                      # as long as the way is, so what lies between two points is aimed between them
        idx = np.arange(R * C).reshape(R, C)
        q, tag = [], []
        for r in range(R - 1):
            for c in range(C - 1):
                if 6 <= r < 10 and 2 <= c < 7 or 14 <= r < 18 and c < 5:
                    continue
                f = [idx[r, c], idx[r + 1, c], idx[r + 1, c + 1], idx[r, c + 1]]
                q.append(f)
        O, D = O.reshape(-1, 3), D.reshape(-1, 3)
        O, D, q = list(O), list(D), q
        n = R * C
        ring = np.full((n, 4), 0.0, F)                                                       # kind, how far in, cos and sin of the place round it
        ring = list(ring)

        def add(o, d, r):
            O.append(o), D.append(d), ring.append(r)
            return len(O) - 1
        # ---- rings round the eye
        r0, r1, c0, c1 = EYE_BOX
        loop = [idx[8, c0], idx[7, c0]] + [idx[r0, c] for c in range(c0, c1 + 1)] + [idx[r, c1] for r in range(r0 + 1, r1)] + [idx[r1, c] for c in range(c1, c0 - 1, -1)] + [idx[9, c0]]
        n = len(loop)
        half = 9
        k = np.array([i / (2 * half) for i in range(n)], F)
        self.eye_n = n
        prev = loop
        o = O_HEAD
        b0 = np.array([O[i] + s.unit(D[i]) for i in loop])
        P0 = self.at_front([O[i] for i in loop], [D[i] for i in loop])
        for j, (more, rho, w) in enumerate(((16.0, 1.10, 0.52), (9.0, 1.085, 1.0), (0.0, 1.072, 1.0), (-1.0, 1.0, 1.0), (4.0, 0.985, 1.0))):
            if more >= 0 and j < 3:
                u, v = self.slit(k, more)
            else:
                u, v = self.slit(k, 0.0)
                if j == 4:
                    u, v = u * 1.10, v * 1.22 + np.where(k < 0.5, 2, -2)
            p = self.look(u, v, np.full(n, rho, F))
            p = P0 * (1 - w) + p * w
            row = [add(o, p[i] - o, np.array([1, j, np.cos(2 * np.pi * k[i]), np.sin(2 * np.pi * k[i])], F)) for i in range(n)]
            for i in range(n):
                q.append([prev[i], row[i], row[(i + 1) % n], prev[(i + 1) % n]])
            prev = row
        # ---- rings round the mouth (half of them: the middle is x = 0)
        r0, r1, c0, c1 = MOUTH_BOX
        loop = [idx[r0, c] for c in range(c0, c1 + 1)] + [idx[r, c1] for r in range(r0 + 1, r1)] + [idx[r1, c] for c in range(c1, c0 - 1, -1)]
        n = len(loop)
        k = np.linspace(0, 1, n).astype(F)
        prev = loop
        P0 = self.at_front([O[i] for i in loop], [D[i] for i in loop])
        w = self.mo["w"]
        t = np.where(k < 0.5, k * 2, (1 - k) * 2)
        x = w * np.sin(np.pi / 2 * t) ** 1.0
        for j in range(7):
            up = k < 0.5
            z1 = np.where(up, self.rim(x, True), self.rim(x, False))
            z0 = self.zm(x)
            if j == 0:
                xx = x * 1.10
                zz = np.where(up, self.rim(x, True) + 0.014, self.rim(x, False) - 0.016)
                p = np.stack([xx, front(self.form, np.stack([xx, zz], 1)), zz], 1)
                p = P0 * 0.40 + p * 0.60
            elif j in (1, 2):
                zz = z1 if j == 1 else b.lerp(z0, z1, 0.50)
                xx = x * (1.02 if j == 1 else 1.0)
                p = np.stack([xx, front(self.form, np.stack([xx, zz], 1)), zz], 1)
            else:
                p = self.inside(x, up, j - 3)
            row = []
            for i in range(n):
                row.append(add(o, p[i] - o, np.array([2, j, np.cos(np.pi * k[i]), np.sin(np.pi * k[i])], F)))
            for i in range(n - 1):
                q.append([prev[i], row[i], row[i + 1], prev[i + 1]])
            prev = row
        for i in range(n // 2):                                                                  # and a back to the mouth
            q.append([prev[i], prev[n - 1 - i], prev[n - 2 - i], prev[i + 1]])
        O, D, ring = np.array(O, F), np.array(D, F), np.array(ring, F)
        q = np.array(q)
        # ---- the nostril's own ring
        cell = np.flatnonzero((q == [idx[12, 1], idx[13, 1], idx[13, 2], idx[12, 2]]).all(1))
        p = b.Piece("head", O, D, q)
        inner = (ring[q][:, :, 0] == 2).any(1) & (ring[q][:, :, 1].max(1) > 2.5 - 0.0) & (ring[q][:, :, 0].max(1) == 2)
        cp = {(int(idx[r, C - 1]), int(idx[r + 1, C - 1])) for r in range(0, R - 1)}               # open from the crown down the back

        p.seams = b.between(p.Q, inner) | cp                                                      # the inside of the mouth lies apart
        p.at["ring"] = ring[:, :2] * 1.0
        p.at["k"] = ring[:, 2:] * 1.0
        p.at["side"] = np.ones(len(O), F)
        return p

    def spread(self, r):
        """How the face's columns widen for a wider face, and the nose's and mouth's for theirs."""
        M = self.M
        w = np.ones(8, F)
        nose = (M["wing"][0][0] + M["wing"][1][0]) / 0.063
        mouth = self.mo["w"] / 0.122
        if r in (11, 12, 13):
            w[1:3] = nose
        if 14 <= r <= 18:
            w[1:6] = mouth
            w[6] = (1 + mouth) / 2
        return w

    def at_front(self, O, D):
        O, D = np.array(O, F), np.array(D, F)
        return O + s.unit(D) * b.reach(self.form, O, D, 0.9)[:, None]

    def inside(self, x, up, j):
        """The mouth behind the lips: the line they meet on, then back over the teeth, then the hollow."""
        y = np.interp(np.abs(x), self.mx, self.my).astype(F)
        z0 = self.zm(x)
        sg = np.where(up, 1.0, -1.0)
        t = np.clip(np.abs(x) / self.mo["w"], 0, 1)
        k = np.sqrt(np.clip(1 - t ** 2, 0, 1))
        j = np.broadcast_to(np.asarray(j, F), x.shape)
        f = lambda a: np.interp(j, (0, 1, 2, 3), a)                                              # noqa: E731
        dy = f((-0.003, 0.018, 0.060, 0.190))
        op = self.mo.get("open", 0.0)
        dz = sg * k * f((0.0012 + op, 0.004 + op, 0.042 + op, 0.036 + op))
        return np.stack([x * f((1.0, 1.0) + tuple(self.mo.get("bag", (0.90, 0.62)))), y + dy, z0 + dz], 1).astype(F)

    def place(self, p):
        """Sends the net out to the form, and sets the edges of the lids and the inside of the mouth exactly."""
        b.cast(p, self.form, 0.95)
        kind, j = p.at["ring"][:, 0], p.at["ring"][:, 1]
        # a point between two rings is as far in as its neighbours say; the first ring and the net before it are cast
        ang = np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])
        eye = kind > 0.999
        eye &= kind < 1.001
        J = np.clip(j, 0, 4)
        w = s.step(1.0, 2.0, J) * eye
        k = (ang / (2 * np.pi)) % 1.0
        top = k < 0.5
        fd = self.M["fold"]
        more = np.where(top, np.interp(J, (1, 2, 3, 4), (fd * 2.1, fd, fd * 1.15, fd * 1.9)), np.interp(J, (1, 2, 3, 4), (9.0, 0, 0, 4.0)))
        uu, vv = self.slit(k, more)
        rho = np.where(top, np.interp(J, (1, 2, 2.35, 3, 4), (1.095, 1.105, 1.095, 1.035, 0.99)), np.interp(J, (1, 2, 2.4, 3, 4), (1.085, 1.072, 1.045, 0.995, 0.985)))
        g = self.look(uu, vv, rho.astype(F))
        p.P = b.lerp(p.P, g, w[:, None]).astype(F)
        mo = (kind > 1.999)
        J = np.clip(j, 0, 6)
        w = s.step(2.0, 3.0, J) * mo
        kk = np.clip(np.abs(ang) / np.pi, 0, 1)
        t = np.where(kk < 0.5, kk * 2, (1 - kk) * 2)
        x = self.mo["w"] * np.sin(np.pi / 2 * t)
        g = self.inside(x.astype(F), kk < 0.5, np.clip(J - 3, 0, 3))
        cap = mo & (J > 5.9)                                                                     # the hollow's back is filled from ring to ring
        if cap.any():
            kc, ks = p.at["k"][cap, 0], p.at["k"][cap, 1]
            top = self.inside((self.mo["w"] * ks).astype(F), np.ones(len(ks), bool), np.full(len(ks), 3.0, F))
            z0 = self.zm(self.mo["w"] * ks)
            full = np.sqrt(np.clip(1 - ks ** 2, 1e-4, 1))
            top[:, 2] = z0 + (top[:, 2] - z0) * kc / full
            g[cap] = top
        p.P = b.lerp(p.P, g, w[:, None]).astype(F)
        return p


def opened(p):
    """Where a head's points lie when its net is spread out like the chart it was drawn as: rows by how far they are from
    each other, columns by their angle, and the rings evenly inside the gaps they fill."""
    n = int((p.at["ring"][:, 0] == 0).argmin()) // C
    L = p.L[:n * C].reshape(n, C, 3)
    d = np.linalg.norm(np.diff(L, axis=0), axis=2)
    v = -np.concatenate([[0], np.cumsum(np.maximum(np.median(d[:, :8], 1), 0.012))])
    q = np.zeros((len(p.L), 2))
    q[:n * C, 0] = np.tile(np.radians(ROUND) * 0.33, n)
    q[:n * C, 1] = np.repeat(v, C)
    a = np.concatenate([p.Q[:, k] for k in range(4)] + [p.Q[:, (k + 1) % 4] for k in range(4)])
    c = np.concatenate([p.Q[:, (k + 1) % 4] for k in range(4)] + [p.Q[:, k] for k in range(4)])
    m = len(q)
    free = np.arange(m) >= n * C
    kd, r, k = p.at["ring"][:, 0], p.at["ring"][:, 1], p.at["k"]
    mid = (np.abs(p.L[:, 0]) < 1e-3) & free                                                      # the mouth's rings end on the middle line
    q[free] = q[:n * C].mean(0)
    cnt = np.bincount(a, minlength=m).clip(1)[:, None]
    for _ in range(1500):
        w = np.stack([np.bincount(a, q[c, i], m) for i in range(2)], 1) / cnt
        q[free] = w[free]
        q[mid, 0] = 0
    return q


def front(f, xz, y0=-1.1, y1=0.12, n=360):
    """Where the front of a form lies (y) for a list of (x, z)."""
    xz = np.asarray(xz, F)
    ys = np.linspace(y0, y1, n, dtype=F)
    P = np.stack([np.repeat(xz[:, 0], n), np.tile(ys, len(xz)), np.repeat(xz[:, 1], n)], 1)
    d = s.parts(f, P).reshape(len(xz), n)
    k = np.maximum((d < 0).argmax(1), 1)
    a, c = d[np.arange(len(k)), k - 1], d[np.arange(len(k)), k]
    return (ys[k - 1] + (ys[k] - ys[k - 1]) * a / (a - c + 1e-9)).astype(F)


def lid(h, n=13, m=6):
    """The upper lid: a shell on the eye's own ball that comes out from under the fold above it and turns with its bone.
    Rows from its edge up; the first three are the edge's thickness."""
    q = np.linspace(-0.03, 1.03, n)
    rows = [(0.0, 0.995), (0.0, 1.050), (1.2, 1.070), (7.0, 1.072), (22.0, 1.066), (42.0, 1.066), (62.0, 1.050)]
    P, at = [], []
    for i, (dv, rho) in enumerate(rows):
        u, v = h.slit(np.clip(q, 0, 1) / 2, 0.0)
        u = u * (1.0 + 0.10 * (i > 3) + 0.10 * (i > 4)) + np.where(q < 0, -3, 0) + np.where(q > 1, 3, 0)
        k = np.sin(np.pi * np.clip(q, 0, 1))
        P.append(h.look(u, v + dv * (0.35 + 0.65 * k if i < 4 else 0.85 + 0.15 * k), np.full(n, rho, F)))
        at.append(np.stack([np.full(n, i), q], 1))
    P = np.concatenate(P).astype(F)
    p = b.Piece("lid", np.tile(h.c, (len(P), 1)), P - h.c, b.sheet(len(rows), n, turn=False), at=dict(row=np.concatenate(at)[:, 0], q=np.concatenate(at)[:, 1], side=np.ones(len(P), F)))
    p.P = P
    return p


def ball(h, n=16):
    """The eyeball's front: rings round the way it looks, tight at the iris."""
    a = np.radians([0, 9, 17, 25, 31, 37, 50, 68, 88])
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ax = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], F) @ h.T
    D = [ax[2]]
    for x in a[1:]:
        D += list(np.sin(x) * (np.cos(t)[:, None] * ax[0] + np.sin(t)[:, None] * ax[1]) + np.cos(x) * ax[2])
    D = np.array(D, F)
    q = [[0, 1 + i, 1 + (i + 1) % n, 1 + (i + 1) % n] for i in range(n)]
    q = np.concatenate([np.array(q), b.sheet(len(a) - 1, n, True, 1)[:, ::-1]])
    uv = np.concatenate([[(0.5, 0.5)]] + [np.stack([0.5 + x / a[-1] * 0.5 * np.cos(t), 0.5 + x / a[-1] * 0.5 * np.sin(t)], 1) for x in a[1:]])
    p = b.Piece("eye", np.tile(h.c, (len(D), 1)), D, q, uv[q], dict(gaze=np.concatenate([[0], np.repeat(np.degrees(a[1:]), n)]), side=np.ones(len(D), F)))
    p.P = p.O + D * h.r
    return p


RIM = np.array([(-0.03, -0.50), (-0.13, -0.42), (-0.175, -0.26), (-0.19, -0.08), (-0.195, 0.10), (-0.175, 0.27), (-0.10, 0.42), (0.03, 0.50), (0.17, 0.45), (0.255, 0.31), (0.275, 0.12), (0.235, -0.07), (0.165, -0.24), (0.115, -0.38), (0.055, -0.48)], F)


def ear(h, n=18, tall=0.245, out=26, lean=10, lobe=1.0):
    """An ear: rings from its rim in to the hollow, with a rolled rim, the fold inside it, the hollow and its guard, and
    a back that comes round behind to the head."""
    c = s.curve(np.vstack([RIM[-1:], RIM, RIM[:2]]), 400)[:, :2]
    seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    i0, i1 = np.argmin(((c[:200] - RIM[0]) ** 2).sum(1)), 200 + np.argmin(((c[200:] - RIM[0]) ** 2).sum(1))
    mid = A(-0.045, -0.055)
    rings = [(1.0, 0), (0.90, 0), (0.76, 0), (0.55, 0), (0.30, 0), (0.0, 0)]
    back = [(0.97, 1), (0.66, 1), (0.34, 1)]
    pts, at, q = [], [], []
    for t, bk in rings[:-1] + back:
        for k in range(n):
            pts.append((t, k / n, bk))
    front_ = len(rings) - 1
    pts.append((0, 0, 0))
    q = [b.sheet(front_, n, True, 0)]
    e = (front_ - 1) * n
    q.append(np.array([[e + i, e + (i + 1) % n, len(pts) - 1, len(pts) - 1] for i in range(n)]))
    f = front_ * n
    q.append(np.array([[i, f + i, f + (i + 1) % n, (i + 1) % n] for i in range(n)]))
    q.append(b.sheet(3, n, True, f)[:, ::-1])
    q = np.concatenate(q)[:, ::-1]
    tr = q[:, 0] == q[:, 1]
    q[tr] = np.stack([q[tr, 2], q[tr, 3], q[tr, 0], q[tr, 0]], 1)
    pts = np.array(pts, F)
    p = b.Piece("ear", pts, pts * 0 + 1, q, at=dict(t=pts[:, 0], ck=np.cos(2 * np.pi * pts[:, 1]), sk=np.sin(2 * np.pi * pts[:, 1]), bk=pts[:, 2], side=np.ones(len(pts), F)))

    def set_(p):
        t, bk = p.at["t"], np.clip(p.at["bk"], 0, 1)
        k = (np.arctan2(p.at["sk"], p.at["ck"]) / (2 * np.pi)) % 1.0
        L = b.lerp(seg[i0], seg[i1], k)
        o = np.stack([np.interp(L, seg, c[:, 0]), np.interp(L, seg, c[:, 1])], 1)
        x = mid + (o - mid) * t[:, None]
        r = np.stack([x[:, 0], x[:, 1]], 1).astype(F)
        # the front's height, in ear heights
        roll = s.step(0.17, 0.30, k) * s.step(0.93, 0.80, k)                                     # the rim is rolled from its root round to the lobe
        w = 0.030 * b.ridge(t - 0.90, 0.10) * (0.25 + 0.75 * roll) - 0.050 * b.ridge(t - 0.72, 0.085) * roll
        d, u = b.near(r, ((0.02, 0.24), (0.115, 0.20), (0.150, 0.06), (0.110, -0.10), (0.045, -0.215), (-0.03, -0.235)))
        w = w + 0.050 * b.ridge(d, 0.034) * b.taper(u, 0.15, 0.2)
        d2, u2 = b.near(r, ((-0.06, 0.22), (0.06, 0.13), (0.14, 0.06)))
        w = w + 0.022 * b.ridge(d2, 0.026)
        d3, u3 = b.near(r, ((-0.185, 0.02), (-0.13, 0.015), (-0.05, 0.03), (0.03, 0.045)))
        w = w + 0.028 * b.ridge(d3, 0.022) * (1 - u3)
        w = w - 0.105 * np.exp(-s.norm((r - A(-0.035, -0.075)) / A(0.105, 0.125)) ** 4)
        w = w + 0.060 * np.exp(-s.norm((r - A(-0.158, -0.085)) / A(0.040, 0.062)) ** 2)
        w = w + 0.018 * np.exp(-s.norm((r - A(-0.03, -0.40)) / A(0.085, 0.075)) ** 2) * lobe
        w = np.where(t > 0.93, w - 0.020 * ((t - 0.93) / 0.07) ** 2, w)
        z = b.lerp(w, -0.060 - 0.16 * (1 - t) ** 0.8, bk)
        lx, lz = r[:, 0] * tall, r[:, 1] * tall
        T = s.rot((1, 0, 0), lean).T
        g = np.radians(out)
        # forward edge on the head, back edge standing off it
        loc = np.stack([(lx + 0.19 * tall) * np.sin(g) + z * tall * np.cos(g), (lx + 0.19 * tall) * np.cos(g) - z * tall * np.sin(g) - 0.19 * tall, lz], 1).astype(F)
        p.P = (loc @ s.rot((1, 0, 0), lean)) + A(*h.M["ear"])
        return p
    p.set = set_
    return set_(p)


def whole(p):
    """Both halves of a piece drawn on one side, sewn along the middle."""
    f = b.flip(p)
    r = b.join([p, f])
    k = r.P.copy()
    mid = np.abs(k[:, 0]) < 2e-4
    k[mid, 0] = 0
    r.P[mid, 0] = 0
    key = np.hstack([k, np.where(mid, 0, r.at["side"])[:, None]])
    return b.weld(r, 1e-6, key)
