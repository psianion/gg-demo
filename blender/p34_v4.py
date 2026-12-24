"""What the bard's player (p3_v4) and the fighter's player (p4_v4) share: somebody sitting at the table, from the hips up,
arms out over it as their skeleton rests. The two differ in every measure; this file only knows how such measures become
pieces, paint and weights.

They are worked at the party's scale (U to a metre: a head is about 0.465, as the bard's), so the light and the bake see
them as finely as they see him, and are written down in the seat's own metres at the end.

    python p34_v4.py p3 768 [draft]        builds, bakes and writes out/v4/p3.npz and its pictures (figure_v4), in metres
"""
import importlib
import os
import sys

import numpy as np

import base_v4 as b
import body_v4 as bd
import cloth_v4 as cl
from gear_v4 import around
import hair_v4 as hr
import hand_v3 as hv
import hand_v4 as hn
import head_v4 as hd
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

U = 1.845
DOWN = 0.298                                                                                      # the party's shoulder stands this much higher than a sitter's
HAND_R = s.frame((-0.26, -0.96, 0.0), (0, 0, 1))
hn.ALONG = (0.62, 0.91, 1.00, 1.12, 1.84, 2.00, 2.18, 2.55, 2.86)                                 # a sitter's hand is small on the page: three rings at each joint, none between


def m(*v):
    return A(*v) * F(U)


def neck_rings(neck, rows):
    """The rings of a neck that ends inside a collar (head_v4 draws a longer one)."""
    a = np.radians(hd.ROUND)
    out = []
    for i, (zf, zb) in enumerate(rows):
        z = b.lerp(zf, zb, (1 - np.cos(a)) / 2).astype(F)
        t = (z - neck[0][2]) / (neck[1][2] - neck[0][2])
        y = b.lerp(neck[0][1], neck[1][1], np.clip(t, 0, 1))
        q = (0.25, 0.75, 1, 1)[i]
        o = np.stack([a * 0, y, z], 1).astype(F)
        p = o + np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * 0.22
        if i == 0:
            fr = np.exp(-(a / 0.75) ** 2)[:, None]
            p = p * (1 - fr) + np.stack([0.17 * np.sin(a), -0.205 + a * 0, z * 0 - 0.500], 1) * fr
        out.append((b.lerp(np.tile(hd.O_HEAD, (hd.C, 1)), o, q).astype(F), p.astype(F)))
    return out


class Face(hd.Head):
    """head_v4's head with the crease of the nostril's wing only behind and below it, for small smooth noses, and the skin
    under the jaw filled out, so the jaw's edge runs clean into the neck."""
    def nose(self, P0):
        n, crease = super().nose(P0)
        w, r = self.M["wing"]
        return n, crease * s.step(w[2] + r[2] * 0.75, w[2] - r[2] * 0.10, P0[:, 2])


class Folk:
    def __init__(self, HEAD, H, hands, hand, shoulder, elbow, wrist, body, skin, warm, hair, iris, **kw):
        self.HEAD, self.H, self.AT = HEAD, H, m(0, 0, 1.0422) + A(0, -0.0880 * U - HEAD.c[1] * H, 0)          # the eyes where the skeleton has them
        self.HANDS, self.HAND = hands, hand * U
        self.WRIST = m(*wrist)
        self.SH, self.EL = m(*shoulder), m(*elbow)
        self.B, self.SKIN, self.WARM, self.HAIR, self.IRIS = body, skin, warm, hair, iris
        self.o = dict(dict(lip="#b9604f", lip_hi="#e39a86", under=None, palm="#f6d3bd", nail=("#eebaa4", "#fff2e6"), lash="#3a1a10", freckle=None, brow_tone=0.0, ear_n=13, ear_tall=0.235, low_lash=0.25), **kw)
        self.grown = None
        # the arm's middle line, from inside the shoulder, round the elbow, to the wrist
        S, E, W = self.SH, self.EL, self.WRIST
        u1, u2 = s.unit(E - S), s.unit(W - E)
        self.line, self.fr = cl.pathway([S - u1 * 0.075, S, b.lerp(S, E, 0.55), E - u1 * 0.040 + u2 * 0.012, E + (u2 - u1) * 0.020, E + u2 * 0.045 - u1 * 0.010, b.lerp(E, W, 0.55), W, W + u2 * 0.050])
        q = self.line(np.linspace(0, 1, 400))
        L = np.concatenate([[0], np.cumsum(s.norm(np.diff(q, axis=0)))])
        self.long = float(L[-1])
        near = lambda p: float(L[np.argmin(s.norm(q - p))])                                       # noqa: E731
        self.s0, self.se, self.sw = near(S), near(E), near(W)

    # ---- where things are
    def place(self, P):
        return P * F(self.H) + self.AT

    def local(self, P):
        return (P - self.AT) / F(self.H)

    def world(self, P):
        """In the seat's own metres: what the skeleton is told."""
        return self.place(P) / F(U)

    def trunk(self, P):
        return self.B.trunk(P + A(0, 0, DOWN))

    # ---- the head
    def head(self):
        HEAD = self.HEAD
        p = HEAD.net()
        q = b.cast(p.copy(), HEAD.form, 0.95)                                                    # along the jaw's edge the net's points are spaced evenly before it is cut finer
        row = np.where(p.at["ring"][:, 0] == 0, np.arange(len(p.O)) // hd.C, -1)
        col = np.arange(len(p.O)) % hd.C
        on = (row == hd.R0) | (row == hd.R0 - 1) & (col > 5) | (row >= 17) & (row <= hd.R0) & (col > 8)
        mid = np.abs(q.P[:, 0]) < 1e-4
        for _ in range(30):
            b.settle(q, HEAD.form, on, 3, 0.006)
            q.P[mid, 0] = 0
        p.D = np.where(((p.at["ring"][:, 0] == 0) & (row > 14))[:, None], q.P - p.O, p.D).astype(F)
        p.at["low"] = on.astype(F)

        def put(p):
            Q = b.press((p.O + p.D).astype(F), HEAD.form, 0.005, 8, 0.03)                         # what lies between two such points goes to the skin by the shortest way: seen from inside the head the jaw's underside is edge on
            HEAD.place(p)
            w = s.step(0.0, 0.5, p.at["low"])[:, None]
            p.P = (p.P * (1 - w) + Q * w).astype(F)
            z, mid = p.P[:, 2], np.abs(p.P[:, 0]) < 1e-5
            skin = (p.at["ring"][:, 0] < 0.05) & (z < 0.02) & (z > -0.72)                        # the fine net evened out over cheeks, jaw and throat: no scratch where two of its rows run close
            nose = s.norm((p.P - A(0, -0.42, -0.12)) * A(1 / 0.075, 1 / 0.12, 1 / 0.09)) < 1
            for n, on_ in ((30, skin & ~nose & (z < HEAD.mo["z"] - 0.05)), (14, skin & ~nose)):
                b.settle(p, HEAD.form, on_ & ~mid, n, 0.006)
            x, y, z = p.P.T                                                                      # behind the jaw and down the neck the form has no detail worth its folds: evened out freely
            w = (p.at["ring"][:, 0] < 0.05) * np.maximum(s.step(-0.14, -0.22, z) * s.step(-0.14, -0.04, y), s.step(-0.50, -0.60, z))
            e, _ = b.edges(p.Q)
            e = e[e[:, 0] != e[:, 1]]
            i, j = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
            cnt = np.bincount(i, minlength=len(w)).clip(1)[:, None]
            w = np.where(np.bincount(i, minlength=len(w)) > 3, w, 0)[:, None]                     # not the open edges
            for _ in range(60):
                p.P = (p.P + 0.6 * w * (np.stack([np.bincount(i, p.P[j, c], len(w)) for c in range(3)], 1) / cnt - p.P)).astype(F)
                p.P[mid, 0] = 0
            sc, bd_ = self.grown(p.P)
            kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
            bd_ = bd_ * s.step(-0.004, -0.014, HEAD.lips(p.P)[1])
            n = b.normals(p.P, p.Q)
            n = n * np.sign((n * p.D).sum(1).mean())
            st = hr.strands(np.mod(np.arctan2(p.P[:, 0], -p.P[:, 1]) * 5.0, 1.0), p.P[:, 2] * 3, 1)
            hs, hb = self.o.get("pelt", (0.012, 0.014))
            p.P = (p.P + n * (sc * (hs + 0.005 * st) + bd_ * (hb + 0.0045 * st))[:, None]).astype(F)
            p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
            p.L = p.P
            p.P = self.place(p.P)
            return p
        return p, put

    def ear(self):
        p = hd.ear(self.HEAD, n=self.o["ear_n"], tall=self.o["ear_tall"])
        set_ = p.set

        def put(p):
            set_(p)
            p.P, p.D = self.place(p.P), np.tile(A(0.6, 0, 0), (len(p.P), 1))
            return p
        return p, put

    def moved(self, p):
        p.P = self.place(p.P)
        return p

    def lid(self):
        """head_v4's upper lid with one row more, so that shut it still reaches up under the brow at the inner corner."""
        p, h = hd.lid(self.HEAD), self.HEAD
        n = 13
        q = np.linspace(-0.03, 1.03, n)
        u, v = h.slit(np.clip(q, 0, 1) / 2, 0.0)
        P = h.look(u * 1.22 + np.where(q < 0, -3, 0) + np.where(q > 1, 3, 0), v + 80.0 * (0.85 + 0.15 * np.sin(np.pi * np.clip(q, 0, 1))), np.full(n, 1.040, F)).astype(F)
        k = len(p.O)
        top = p.Q[-(n - 1):]                                                                     # the last row's faces show which way round the next ones go
        more = np.where(top < k - n, top + n, top + n)
        r_ = b.Piece("lid", np.concatenate([p.O, np.tile(h.c, (n, 1))]), np.concatenate([p.D, P - h.c]), np.concatenate([p.Q, more]), at={a: np.concatenate([w, dict(row=np.full(n, 7.0), q=q, side=np.ones(n)).get(a)]) for a, w in p.at.items()})
        r_.P = np.concatenate([p.P, P]).astype(F)
        return r_, self.moved

    def eye(self):
        def put(p):
            p.P = self.HEAD.c + s.unit(p.P - self.HEAD.c) * self.HEAD.r
            return self.moved(p)
        return hd.ball(self.HEAD, 12), put

    def teeth(self):
        HEAD, ps = self.HEAD, []
        w = HEAD.mo["w"] * 0.745
        for up in (True, False):
            a = np.linspace(-1, 1, 9)
            x = w * np.sin(a * 1.25) / np.sin(1.25)
            y = np.interp(np.abs(x), HEAD.mx, HEAD.my) + 0.032 + 0.03 * a ** 2
            z = HEAD.mo["z"] + (-0.013 if up else -0.012)
            sg = 1 if up else -1
            P = np.concatenate([np.stack([x, y + dy, z + sg * dz + 0 * x], 1) for dy, dz in ((0.012, 0.0), (0.0, 0.0), (-0.002, 0.030), (0.010, 0.045))]).astype(F)
            p = b.Piece("teeth", P + A(0, 0.05, 0), np.tile(A(0, -1, 0), (len(P), 1)), b.sheet(4, 9), at=dict(row=np.repeat(np.arange(4.0), 9), a=np.tile(a, 4), low=np.full(36, float(not up), F)))
            p.P = P
            ps.append(cl.outward(p))
        a = np.linspace(-1, 1, 5)
        P = np.array([(0.052 * u * (1 - 0.25 * v), -0.300 + 0.05 * v ** 2 + 0.16 * (1 - v), HEAD.mo["z"] - 0.018 - 0.012 * u * u + 0.004 * v) for v in (0.0, 0.5, 1.0) for u in a], F)
        p = b.Piece("tongue", P - A(0, 0, 0.05), np.tile(A(0, 0, 1), (len(P), 1)), b.sheet(3, 5), at=dict(row=np.full(15, 9.0, F), a=np.tile(a, 3), low=np.ones(15, F)))
        p.P = P
        ps.append(cl.outward(p))
        p = b.join(ps, "teeth")

        def put(p):
            r, a = p.at["row"], p.at["a"]
            k = np.abs(np.mod(a * 4.0, 1.0) - 0.5)
            p.P = self.place(p.P + A(0, 1, 0) * (0.004 * s.step(0.40, 0.5, k) * (r < 2.2))[:, None])
            return p
        return p, put

    # ---- the hand
    def hand(self):
        p, put = hn.hand(self.HANDS)

        def out(p):
            put(p)
            p.L = p.P
            p.P = (p.P * F(self.HAND)) @ HAND_R + self.WRIST
            p.O = (p.O * F(self.HAND)) @ HAND_R + self.WRIST
            p.D = p.D @ HAND_R
            return p
        return p, out

    # ---- hair
    def tufts(self, make):
        def f():
            L = make()
            p = L.piece()

            def put(p):
                L.put(p)
                p.O, p.P = self.place(p.O), self.place(p.P)
                return p
            return p, put
        return f

    def brows(self, lines):
        def make():
            L = hr.Locks("brow", 1)
            f = self.HEAD.bone
            for sg in (-1, 1):
                for x0, x1, z0, z1, w in lines:
                    x = np.linspace(x0, x1, 4)
                    z = b.lerp(z0, z1, np.linspace(0, 1, 4)) + 0.004 * np.sin(np.linspace(0, np.pi, 4))
                    P = np.stack([x * sg, hd.front(f, np.stack([x, z], 1)) - 0.002, z], 1).astype(F)
                    L.add(P, s.unit(s.grad(f, P, 0.008)), w, w * 0.68, 3, root=0.7)
            return L
        return self.tufts(make)

    def free(self, P, form, gap, n=8):
        """Points of the head's measure moved out until they stand `gap` off a garment."""
        Q = self.place(P)
        for _ in range(n):
            d = form(Q)
            Q = Q + s.unit(s.grad(form, Q, 0.01)) * np.clip(gap * self.H - d, 0, 0.05)[:, None]
        return self.local(Q).astype(F)

    # ---- the sleeve and its cuff
    def sleeve(self, at, rs, folds=1.0, gather=0.008, many=11, around_=12, seed=0, soft=0.0):
        """at: the rings (0 the shoulder's joint, 1 the elbow, 2 the wrist); rs: (place, radius in metres)."""
        e, w = self.se - self.s0, float(self.sw - self.s0)
        way = lambda v: np.interp(np.asarray(v, F), (-1, 0, 1, 2, 3), (-w, 0, e, w, 2 * w - e)).astype(F)        # noqa: E731
        at = way(at) + self.s0
        x_, r_ = way([v[0] for v in rs]), np.array([v[1] for v in rs], F) * U
        p, a0, a1 = cl.ring(self.line, lambda q: -self.fr(q), at / self.long, around_, "sleeve")
        R = 0.088
        CROOK = [((e, 0.155), (e - 0.035, 0.070), (e - 0.050, -0.030)), ((e + 0.012, 0.145), (e + 0.042, 0.060), (e + 0.070, -0.035)), ((e - 0.004, 0.165), (e - 0.042, 0.220), (e - 0.065, 0.270)), ((e + 0.012, 0.165), (e + 0.050, 0.215), (e + 0.080, 0.265)),
                 ((e - 0.018, 0.120), (e - 0.090, 0.060), (e - 0.140, 0.010)), ((e + 0.030, 0.130), (e + 0.110, 0.085), (e + 0.175, 0.040))]
        PIT = [((0.040, 0.250), (0.105, 0.185), (0.190, 0.140)), ((0.040, -0.255), (0.110, -0.200), (0.200, -0.170)), ((0.055, 0.215), (0.100, 0.130), (0.130, 0.060))]
        HANG = [((e + 0.10, -0.12), (e + 0.18, -0.15), (e + 0.27, -0.16)), ((e + 0.09, 0.20), (e + 0.17, 0.215), (e + 0.26, 0.20)), ((e + 0.15, 0.02), (e + 0.22, 0.03), (e + 0.30, 0.01))]

        def put(p):
            a, x = b.angle(p), p.at["u"] * self.long - self.s0
            c, sn = np.cos(2 * np.pi * (a - 0.5)), np.sin(2 * np.pi * (a - 0.5))                  # c: 1 on top; sn: 1 toward the crook of the arm
            r = s.prof(x, x_, r_)
            r = r * (1 - 0.06 * c * s.step(0.05, 0.2, x)) + 0.010 * b.ridge(x - e, 0.045) * np.clip(-sn, 0, 1) ** 2         # the cloth hangs; the elbow's point pushes it out
            r = r + 0.008 * b.ridge(x - e - 0.10, 0.09) * np.clip(-sn * 0.6 + c * 0.5, 0, 1)                                # the forearm is full on its outer side, near the elbow
            r = r - 0.012 * s.step(0.09, -0.02, x) * np.clip(c, 0, 1)
            h = around(a, x, CROOK, 0.0175, 0.0120, R) + around(a, x, PIT, 0.0185, 0.0100, R) + around(a, x, HANG, 0.0180, 0.0075, R)
            h = h + cl.pipe(a * many + 0.6 * s.noise(np.stack([a * 0, a * 8, x * 6], 1), 1.0, 3 + seed)) * gather * s.step(w - 0.17, w - 0.075, x)
            if soft:                                                                              # a quilted or padded sleeve: rolls round the arm
                h = h + soft * (np.abs(np.sin(x * 30 + 0.8 * s.noise(np.stack([a * 0, c, sn], 1), 1.4, 5))) ** 0.6 - 0.6) * s.step(0.02, 0.08, x)
            r = r + h * folds + 0.004 * (s.noise(np.stack([x, c * 0.1, sn * 0.1], 1), 15, 2 + seed) - 0.5)
            p.P = (p.O + s.unit(p.D) * r[:, None]).astype(F)
            return p
        return p, put

    def cuff(self, z0, z1, r0, r1, ribs=20, n=12):
        """A knitted cuff from z0 to z1 (metres from the wrist, along the arm)."""
        X = np.array([z0 - 0.004, z0, z0 + 0.006, (z0 + z1) / 2, z1 - 0.002, z1, z1 - 0.012], F) * U + self.sw
        R = np.array([r0 - 0.0065, r0 - 0.0005, r0, (r0 + r1) / 2 + 0.0004, r1, r1 - 0.0050, r1 - 0.0062], F) * U

        def f(i, j):
            a = 2 * np.pi * j / n
            x, r = np.interp(i, np.arange(7), X), np.interp(i, np.arange(7), R)
            c, M = self.line((x / self.long).astype(F)), self.fr((x / self.long).astype(F))
            d = (np.cos(a)[:, None] * -M[:, 0] + np.sin(a)[:, None] * -M[:, 1]).astype(F)
            return c, c + d * r[:, None].astype(F), a
        p = cl.loft("cuff", lambda i, j: f(i, j)[:2], 7, n, True)
        p.at["cj"], p.at["sj"] = np.cos(2 * np.pi * p.at["j"] / n), np.sin(2 * np.pi * p.at["j"] / n)
        p.seams = {(r * n, (r + 1) * n) for r in range(6)}

        def put(p):
            j = (np.arctan2(p.at["sj"], p.at["cj"]) / (2 * np.pi)) % 1.0 * n
            i = p.at["i"]
            O, T, a = f(i, j)
            d = s.unit(T - O)
            k = s.step(0.6, 1.6, i) * s.step(5.6, 4.8, i)
            p.at["rib"] = np.cos(a * ribs).astype(F)
            p.O, p.D, p.P = O, T - O, (T + d * (0.0032 * p.at["rib"] * k)[:, None]).astype(F)
            return p
        return p, put

    # ---- a garment open down the front, hem to neck
    def coat(self, name, form, gap, rows, tops, cols, side, neck, folds, wide, high, lined, thick=0.014, band=0.010, seed=0):
        """form: what it lies on; gap(z): half the opening; rows: heights (metres) up to the shoulder; tops: how far in from
        the shoulder to the neck the last rows lie; side, neck: half widths there; lined: the body its lining closes on."""
        rows = np.array(rows, F) * U
        n0, n, k = len(rows), len(rows) + len(tops), len(cols)
        top = 1.030 * F(U) * 0 + float(self.SH[2])

        def f(i, j):
            t = np.interp(j, np.arange(k), cols).astype(F)
            zz = np.interp(np.minimum(i, n0 - 1), np.arange(n0), rows).astype(F)
            g = np.interp(i, np.arange(n0 - 1, n), np.concatenate([[0.0], tops])).astype(F)
            zc = b.lerp(zz, top + 0.16, g)
            wx, wy = b.lerp(0.20, neck[0], g), b.lerp(0.16, neck[1], g)
            wx = np.where(i > n0 - 1, b.lerp(side, neck[0], g), wx)
            p0 = np.arcsin(np.clip(gap(zc) / wx, 0, 0.98))
            a = p0 + (np.pi - p0) * t
            T = np.stack([wx * np.sin(a), 0.004 + 0.04 * g - wy * np.cos(a), zc], 1)
            O = np.stack([a * 0, a * 0 + 0.004, zz], 1)
            q = np.stack([T[:, 0] * 0.62, T[:, 1] * 0.45, a * 0 + top - 0.085], 1)
            h = s.step(0, 0.35, g)[:, None]
            return (O * (1 - h) + q * h).astype(F), T.astype(F)
        p = cl.loft(name, f, n, k)
        p.at["t"] = np.interp(p.at["j"], np.arange(k), cols).astype(F)
        p = cl.hemmed(p, [[c for c in range(k - 1, -1, -1)] + [r * k for r in range(1, n)]], thick, 0.03)

        def put(p):
            cl.lay(p, form)
            N = s.unit(p.D)
            fr = p.P[:, 1] < 0.0
            X = np.stack([np.abs(p.P[:, 0]), p.P[:, 2]], 1)
            on = 1 - p.at["in"]
            h = np.where(fr, cl.drawn(X, folds["front"], wide, high), cl.drawn(X, folds["back"], wide, high))
            h = h + 0.006 * (s.noise(p.P, 7, 4 + seed) - 0.5)
            if band:                                                                             # the edge down the front stands a little proud
                h = h + band * s.step(cols[1] + 0.012, cols[1] - 0.004, p.at["t"])
            p.P = p.P + N * (h * on)[:, None]
            e = p.at["back"]
            low = p.at["i"] < 0.5
            p.P = p.P + np.where(low[:, None], A(0, 0, 0.034), np.sign(p.P[:, 0:1] + 1e-6) * A(0.030, 0, 0)) * e[:, None] - N * (e * 0.005)[:, None]
            g = (e > 0) & ~low & (p.at["i"] < n0 + 0.5)                                            # down the front it goes on as a lining, round the body, until it lies on the shirt
            Q = p.P[g] + np.sign(p.P[g, 0:1] + 1e-6) * A(0.130, 0, 0) * e[g, None]
            off = b.lerp(lined(p.P[g]), 0.004, e[g])
            for _ in range(6):
                Q = Q - s.unit(s.grad(lined, Q, 0.01)) * (lined(Q) - off)[:, None]
            p.P[g] = Q
            return p
        return p, put

    def front(self, name, form, rows, half, top=None, m_=4, fold=(), thick=0.008):
        """The shirt that shows between a coat's edges. top: how far its upper edge falls toward the sides."""
        z = np.array(rows, F) * U

        def f(i, j):
            zz = np.interp(i, np.arange(len(z)), z).astype(F)
            x = half(zz) * np.asarray(j, F) / (m_ - 1)
            up = zz + (top(x) if top else 0) * s.step(len(z) - 2.5, len(z) - 1, i)
            return np.stack([x * 0.75, x * 0 + 0.01, up - 0.03 * s.step(1.5, 1.62, up)], 1).astype(F), np.stack([x, x * 0 - 0.17, up], 1).astype(F)
        p = cl.loft(name, f, len(z), m_)
        p = cl.hemmed(p, [[(len(z) - 1) * m_ + i for i in range(m_)]], thick, 0.02)

        def put(p):
            cl.lay(p, form)
            X = np.stack([np.abs(p.P[:, 0]), p.P[:, 2]], 1)
            h = cl.drawn(X, fold, 0.016, 0.0065) if len(fold) else 0
            p.P = p.P + s.unit(p.D) * np.asarray(h * (1 - p.at["in"]))[..., None]
            p.P[:, 1] += p.at["back"] * 0.012
            return p
        return p, put

    # ---------------------------------------------------------------- paint
    def nails(self, L):
        e, x, tip = np.full(len(L), 9.0, F), np.zeros(len(L), F), np.zeros(len(L), F)
        on = np.zeros(len(L), F)
        for nm, J, Up, fat in hv.digits(self.HANDS):
            u, r = s.unit(J[3] - J[2]), fat[3]
            q = L - J[3]
            a = q @ u / r / 0.98 + 0.05
            c = q @ np.cross(Up[2], u) / r / (0.86 if nm == "thumb" else 0.78)
            d = (np.abs(a) ** 3 + np.abs(c) ** 3 + 1e-9) ** (1 / 3)
            t = s.step(0.10, 0.32, q @ Up[2] / r) * (s.norm(q) < 2.4 * r)
            k = (t > 0) & (d < e)
            e, x, on = np.where(k, d, e), np.where(k, a, x), np.where(k, t, on)
            tip = np.maximum(tip, np.exp(-(s.norm(q) / (1.7 * r)) ** 2))
        return (e, x, on), tip

    def paint_hand(self, k, P, at):
        o = self.o
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        J = hv.bones(self.HANDS)
        web = b.lerp(J["thumb"][0][1], J["index"][0][0], 0.42)
        w = np.exp(-(s.norm(L - web) / 0.24) ** 4)                                                # the fork of the thumb: painted by what lies round it, not by its own crease
        k.ao = np.clip(k.ao + (0.92 - k.ao) * w, 0, 1)
        k.dent, k.mid, k.big = k.dent * (1 - w), k.mid * (1 - w), k.big * (1 - w)
        c = pt.skin(k, self.SKIN, self.WARM, deep=0.42)
        f = s.parts(lambda Q: np.stack([v for v in (lambda d: (d["_knuckle"], d["_crease"]))(hv.field(Q, self.HANDS))], 1), L)
        under = -(k.N @ HAND_R[2])
        pale = s.step(-0.05, 0.45, under) * s.step(-0.25, 0.0, L[:, 0])
        c = pt.over(c, o["palm"], 0.70 * pale)
        c = pt.over(c, self.WARM, 0.16 * f[:, 0] * (1 - pale))
        c = pt.glaze(c, "#cf9a80", 0.26 * f[:, 1] * (1 - w))
        kk, tip = self.nails(L)
        c = pt.over(c, self.WARM, 0.16 * tip)
        c = pt.glaze(c, "#a86a54", 0.50 * b.ridge(kk[0] - 1.05, 0.09) * kk[2])
        pl = s.step(1.02, 0.95, kk[0]) * kk[2]
        q = np.zeros_like(c) + pt.hexa(o["nail"][0])
        q = pt.over(q, o["nail"][1], 0.9 * s.step(0.70, 0.80, kk[1]))
        q = pt.over(q, o["nail"][1], 0.35 * s.step(-0.60, -0.85, kk[1]))
        return pt.mix(c, q, pl), 0.56 + 0.05 * pt.wander(P, 30, 2) - 0.24 * pl

    def paint_head(self, k, P, at):
        o, HEAD, SKIN, WARM = self.o, self.HEAD, self.SKIN, self.WARM
        n = len(P)
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        X = np.abs(L[:, 0])
        c = pt.skin(k, SKIN, WARM, deep=0.26)
        rough = 0.56 + 0.05 * pt.wander(P, 30, 2)
        ex = HEAD.c[0]
        tip = A(*HEAD.M["tip"][0])
        c = pt.over(c, WARM, 0.42 * k.spot(tip + A(0, -0.02, 0.0), (0.055, 0.07, 0.045)))
        c = pt.over(c, SKIN[2], 0.42 * k.spot((0, tip[1] + 0.02, -0.070), (0.015, 0.09, 0.075)))
        c = pt.over(c, WARM, o.get("blush", 0.36) * k.spot((0.185, -0.285, -0.125), (0.085, 0.13, 0.062)))
        c = pt.over(c, SKIN[2], 0.30 * k.spot((0, -0.36, 0.19), (0.17, 0.12, 0.070)))
        c = pt.over(c, o["under"], 0.88 * k.spot((ex + 0.006, -0.35, -0.066), (0.098, 0.12, 0.040), 4))              # thin skin under the eye: kept light and warm
        c = pt.over(c, SKIN[0], 0.12 * k.spot((ex + 0.006, -0.35, 0.050), (0.085, 0.08, 0.026)))
        if o["freckle"]:
            fr = s.spots(L, 46, 0.24, 4) * (k.spot((0.13, -0.33, -0.105), (0.125, 0.14, 0.055)) + 0.35 * k.spot((0.0, -0.36, 0.15), (0.2, 0.2, 0.08)))
            c = pt.glaze(c, o["freckle"], 0.70 * fr)
        _, red = HEAD.lips(L)
        y = np.interp(X, HEAD.mx, HEAD.my)
        lip = s.step(-0.004, 0.004, red) * (L[:, 1] < y + 0.035) * (X < HEAD.mo["w"] * 1.03)
        low = L[:, 2] < HEAD.zm(X)
        c = pt.over(c, o["lip"], 0.76 * lip)
        c = pt.over(c, o["lip_hi"], 0.48 * lip * low * np.clip(k.N[:, 2] * 1.4 - 0.1, 0, 1))
        rough = rough - 0.16 * lip
        gap = b.ridge(L[:, 2] - HEAD.zm(X), 0.0055) * s.step(1.12, 1.0, X / HEAD.mo["w"]) * (L[:, 1] < y + 0.05)
        c = pt.over(c, "#5a2219", 0.80 * gap)
        c = pt.over(c, "#6a231f", s.step(3.0, 3.8, at["mr"]))
        c = pt.over(c, "#3c0f10", s.step(4.6, 5.6, at["mr"]))
        rim = at["er"]
        c = pt.over(c, o.get("wet", "#d08c78"), 0.60 * s.step(2.2, 3.0, rim) * (L[:, 2] < 0.004))
        c = pt.over(c, o["lash"], o["low_lash"] * b.ridge(rim - 2.0, 0.24) * (L[:, 2] < 0.004))
        nos = s.ell(np.stack([X, L[:, 1], L[:, 2]], 1), HEAD.M["hole"][0], A(*HEAD.M["hole"][1]) * 1.05, s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14))
        c = pt.over(c, "#5a2418", 0.85 * s.step(0.0015, -0.003, nos))
        sc, bd_ = self.grown(L)
        st = np.clip(0.5 + 0.5 * hr.strands(np.mod(np.arctan2(L[:, 0], -L[:, 1]) * 5.0, 1.0), L[:, 2] * 3, 1), 0, 1)
        fur = self.strand(0.22 + 0.42 * st)
        c = pt.mix(c, fur, np.clip(np.maximum(sc, bd_ * o.get("bristle", 0.94)), 0, 1))
        rough = pt.mix(rough[:, None], np.full((n, 1), 0.62, F), np.clip(np.maximum(sc, bd_), 0, 1))[:, 0]
        return c, rough

    def paint(self, name, P, N, at):
        """What both have; None for a garment."""
        n = len(P)
        zero = np.zeros(n, F)
        if name == "eye":
            g = s.unit(P - self.place(self.HEAD.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ self.HEAD.T.T
            return pt.iris(dict(gaze=at["gaze"], ex=g[:, 0], ez=g[:, 2]), self.IRIS), np.full(n, 0.10, F), zero, None
        k = pt.Look(P, N, at)
        if name == "hand":
            c, r = self.paint_hand(k, P, at)
            return c, r, zero, k.grain(170, 0.025)
        if name == "head":
            c, r = self.paint_head(k, P, at)
            return c, r, zero, k.grain(170, 0.025)
        if name in ("ear", "lid"):
            if name == "ear":
                c = pt.skin(k, self.SKIN, self.WARM, deep=0.45)
                c = pt.over(c, self.WARM, 0.30 * s.step(0.35, 0.95, at["t"]) + 0.10)
                c = pt.over(c, self.SKIN[0], 0.30 * np.clip(1 - k.ao, 0, 1))
            else:
                deep = pt.mix(pt.hexa(self.SKIN[0]), pt.hexa(self.SKIN[1]), 0.55)                    # on a fair face the skin's own dark reads as a rubbed eye
                c = pt.lid(k, at, ("#%02x%02x%02x" % tuple(int(v * 255) for v in deep),) + tuple(self.SKIN[1:]), self.WARM, self.o["lash"])
                c = pt.mix(c, pt.hexa(self.SKIN[1]) * F(0.92), 0.50 * s.step(2.4, 3.2, at["row"]))
            return c, 0.56 + 0.05 * pt.wander(P, 30, 2), zero, k.grain(170, 0.025)
        if name == "teeth":
            r, a = at["row"], at["a"]
            c = np.zeros((n, 3), F) + pt.hexa("#f3e9d4")
            c = pt.over(c, "#b98d68", 0.50 * s.step(0.40, 0.5, np.abs(np.mod(a * 4.0, 1.0) - 0.5)))
            c = pt.over(c, "#c26a62", s.step(1.55, 1.95, r))
            c = pt.over(c, "#c65f5a", (r > 5) * 1.0)
            return np.clip(c * (0.62 + 0.38 * k.ao[:, None]) + 0.03, 0, 0.94), np.full(n, 0.25, F), zero, None       # a mouth is dark enough by itself
        if name in ("hair", "beard", "brow"):
            u, v, kd = at["u"], at["v"], at["kind"]
            st = np.clip(0.62 + 0.55 * hr.strands(v, u, kd) + 0.25 * k.mid, 0, 1)
            tone = {"hair": np.array([-0.14, -0.05, 0.03, 0.11, 0.20], F), "beard": np.array([-0.06, 0.05, 0.14], F), "brow": np.array([self.o["brow_tone"]], F)}[name][np.round(kd).astype(int)]
            return self.strand(np.clip(st * 0.75 + tone + 0.24 * s.step(0.25, 0.75, u) - 0.16 * s.step(0.22, 0.0, u) + 0.10 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)), 0, 1)), 0.52 - 0.10 * st, zero, None
        return None

    def strand(self, t):
        d, m_, l_ = (pt.hexa(x) for x in self.HAIR)
        return np.where((t < 0.5)[:, None], pt.mix(d, m_, t * 2), pt.mix(m_, l_, t * 2 - 1))

    # ---------------------------------------------------------------- the layout
    def density(self, name, p):
        if name != "head":
            return None
        L = p.L
        sc, _ = self.grown(L)
        w = np.where(sc > 0.6, 0.30, 1.0)
        w = w * (1 - 0.55 * s.step(-0.46, -0.66, L[:, 2])) * (1 - 0.25 * s.step(-0.05, 0.12, L[:, 1]))
        return np.where(p.at["ring"][:, 0] > 1.5, w * np.where(p.at["ring"][:, 1] > 3.5, 0.5, 1.25), w).astype(F)

    def spread(self, name, p):
        """head_v4's chart, with the rings round the eye and the mouth set evenly inside the gaps they fill."""
        q = hd.opened(p)
        n = int((p.at["ring"][:, 0] == 0).argmin()) // hd.C
        ix = np.arange(n * hd.C).reshape(n, hd.C)
        r0, r1, c0, c1 = hd.EYE_BOX
        eye = [ix[8, c0], ix[7, c0]] + [ix[r0, c] for c in range(c0, c1 + 1)] + [ix[r, c1] for r in range(r0 + 1, r1)] + [ix[r1, c] for c in range(c1, c0 - 1, -1)] + [ix[9, c0]]
        r0, r1, c0, c1 = hd.MOUTH_BOX
        mouth = [ix[r0, c] for c in range(c0, c1 + 1)] + [ix[r, c1] for r in range(r0 + 1, r1)] + [ix[r1, c] for c in range(c1, c0 - 1, -1)]
        k = n * hd.C
        for loop, mid, sizes in ((eye, None, (0.76, 0.60, 0.48, 0.38, 0.30)), (mouth, 0.0, (0.86, 0.72, 0.52, 0.40, 0.30, 0.20, 0.10))):
            o = q[loop].mean(0) if mid is None else np.array((0.0, (q[loop[0], 1] + q[loop[-1], 1]) / 2))
            for f in sizes:
                q[k:k + len(loop)] = o + (q[loop] - o) * f
                k += len(loop)
        assert k == len(q)
        return q

    def cut(self, name, p):
        if name != "head":
            return set()
        sc, _ = self.grown(p.L)
        return b.between(p.Q, sc[p.Q].min(1) > 0.6)

    # ---------------------------------------------------------------- weights
    def torso(self, P):
        """A garment on the trunk: the shoulder goes with the arm, the rest with the back."""
        X = b.mirror(P)
        u = s.unit(self.EL - self.SH)
        q = X - self.SH
        t = q @ u
        d = s.norm(q - t[:, None] * u)
        a = s.step(-0.045, 0.085, t) * s.step(0.215, 0.115, d) * s.step(0.06, 0.16, np.abs(P[:, 0]))
        c = s.step(1.107, 1.365, P[:, 2])
        l_ = P[:, 0] >= 0
        return {"spine": (1 - a) * (1 - c), "chest": (1 - a) * c, "upperarm.l": a * l_, "upperarm.r": a * ~l_}

    def arm(self, x):
        """x: how far along the arm, from the shoulder's joint."""
        a, e = s.step(-0.045, 0.085, x), s.step(self.se - self.s0 - 0.060, self.se - self.s0 + 0.060, x)
        w = 0.35 * s.step(self.sw - self.s0 - 0.035, self.sw - self.s0 + 0.015, x)
        return {"chest": 1 - a, "upperarm.l": a * (1 - e), "lowerarm.l": a * e * (1 - w), "wrist.l": a * e * w}

    def jaw(self, L, mr=None, mk=None):
        H = self.HEAD
        x, y, z = np.abs(L[:, 0]), L[:, 1], L[:, 2]
        zl = np.where(x < H.mo["w"], H.zm(x), np.interp(y, (-0.30, 0.02), (H.zm(A(H.mo["w"]))[0], -0.150)))
        w = np.where(x < H.mo["w"] * 1.05, 0.010, 0.045)
        j = s.step(0.4, -1.0, (z - zl) / w) * s.step(0.09, -0.09, y)
        j = j * s.step(-0.66, -0.50, z - 0.25 * np.clip(y + 0.25, 0, 1))
        if mr is not None:
            j = np.where(mr > 0.5, np.where(mk < 0.48, 0.0, np.where(mk > 0.52, 1.0, 0.5)), j)
        return j

    def neck(self, z):
        """The head's share, the neck's and the chest's, by height in the head's measure."""
        n, c = s.step(-0.44, -0.66, z), s.step(-0.74, -0.96, z)
        return 1 - n, n * (1 - c), n * c

    def weights(self, name, P, p):
        one = np.ones(len(P), F)
        if name == "sleeve":
            return self.arm(p.at["u"] * self.long - self.s0)
        if name == "cuff":
            x = (p.O - self.WRIST) @ s.unit(self.WRIST - self.EL)
            return self.arm(x + self.sw - self.s0)
        if name == "hand":
            L = p.L
            nm, W = hv.weights(L, self.HANDS)
            k = s.step(0.02, -0.26, L[:, 0])
            out = {f"{n}.l": W[:, i] * (1 - k) for i, n in enumerate(nm)}
            out["lowerarm.l"] = k
            return out
        if name in ("eye", "lid"):
            return {name + ".l": one}
        if name in ("ear", "hair"):
            return {"head": one}
        if name == "brow":
            return {"brow.l": (P[:, 0] >= 0) * one, "brow.r": (P[:, 0] < 0) * one}
        if name == "teeth":
            return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
        L = self.local(P)
        if name == "beard":
            j = self.jaw(L)
            j = np.where(L[:, 2] > self.HEAD.mo["z"] - 0.010, j * (np.abs(L[:, 0]) > self.HEAD.mo["w"] * 1.4), j)
            return {"jaw": j, "head": 1 - j}
        if name == "head":
            kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
            mk = np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi
            j = self.jaw(L, np.where(kind > 1.5, r - 0.5, 0), mk)
            h, n, c = self.neck(L[:, 2])
            return {"jaw": j * h, "head": (1 - j) * h, "neck": n, "chest": c}
        return self.torso(P)


FINGERS = [f"{f}.{k}.{x}" for x in "lr" for f in ("index", "middle", "ring", "little", "thumb") for k in (1, 2, 3)]
BONES = ["spine", "chest", "neck", "head", "jaw"] + [f"{n}.{x}" for x in "lr" for n in ("eye", "lid", "brow", "upperarm", "lowerarm", "wrist", "hand")] + FINGERS


def knit(k, P, mat, rows=62, seed=0, along=None):
    """A knitted cloth: rows of small stitches, the light soft on it."""
    c = k.three(mat, 8, 0.10, 0.12, 0.45, 0.62, 0.55, seed, 0.20)
    z = P[:, 2] if along is None else along
    v = np.abs(np.mod(z * rows, 1.0) - 0.5) * 2
    c = pt.over(c, mat[0], 0.20 * s.step(0.40, 0.0, v))
    return pt.over(c, mat[2], 0.08 * s.step(0.65, 1.0, v))


def thin(t, v, tol):
    """The keys a track can do without: those a straight line between its neighbours passes within tol of."""
    keep = np.zeros(len(t), bool)
    keep[[0, -1]] = True
    todo = [(0, len(t) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        k = ((t[i + 1:j] - t[i]) / (t[j] - t[i]))[:, None]
        e = np.abs(v[i] + (v[j] - v[i]) * k - v[i + 1:j]).max(1)
        n = int(e.argmax())
        if e[n] > tol:
            n += i + 1
            keep[n] = True
            todo += [(i, n), (n, j)]
    return keep


def slim(path):
    """The same file with its clips' needless keys left out (export_v4 writes one a frame)."""
    import json

    import export_v4 as ex
    import glb_v4 as gw
    j, blob = gw.read(path)
    size0 = os.path.getsize(path)
    o = gw.Out()
    done, img = {}, {x["bufferView"] for x in j.get("images", [])}
    anim = {s_[k] for a in j["animations"] for s_ in a["samplers"] for k in ("input", "output")}

    def view(i):
        if i not in done:
            v = j["bufferViews"][i]
            at = v.get("byteOffset", 0)
            done[i] = o.view(blob[at:at + v["byteLength"]], v.get("target"), v.get("byteStride"))
        return done[i]
    acc = {}
    for i, a in enumerate(j["accessors"]):
        if i not in anim:
            o.j["accessors"].append(dict(a, bufferView=view(a["bufferView"])))
            acc[i] = len(o.j["accessors"]) - 1
    for i in img:
        view(i)
    times = {}
    for a in j["animations"]:
        for c in a["channels"]:
            sm = a["samplers"][c["sampler"]]
            t, v = ex.values(j, blob, sm["input"])[:, 0], ex.values(j, blob, sm["output"])
            q = v.dtype == np.int16
            k = thin(t.astype(np.float64), v.astype(np.float64) / (32767 if q else 1), 0.0005 if q else 0.0001)
            t, v = t[k].astype(np.float32), v[k]
            key = t.tobytes()
            if key not in times:
                times[key] = o.acc(t, bounds=True)
            sm["input"], sm["output"] = times[key], o.acc(v, q)
    for x in j["meshes"]:
        for pr in x["primitives"]:
            pr["indices"] = acc[pr["indices"]]
            pr["attributes"] = {k: acc[v] for k, v in pr["attributes"].items()}
    for x in j["skins"]:
        x["inverseBindMatrices"] = acc[x["inverseBindMatrices"]]
    for x in j.get("images", []):
        x["bufferView"] = done[x["bufferView"]]
    o.j = dict(j, accessors=o.j["accessors"], bufferViews=o.j["bufferViews"])
    o.j["asset"]["generator"] = "p34_v4.py"
    o.save(path)
    print("slim", os.path.basename(path), size0 // 1024, "KB to", os.path.getsize(path) // 1024, "KB")
    del json


def picture(path, a, q=None):
    """figure_v4's own way of writing a picture, a little lighter: a table figure's file has 600 KB to live in."""
    import subprocess
    x = (np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = x.shape[:2]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-q:v", "6" if "normal" in path else "4", "-pix_fmt", "yuvj420p" if "orm" in path else "yuvj444p", path], input=x.tobytes(), check=True)


def listed(who):
    """The figure's own entry in the kit's manifest; the rest of it is written back as it was read."""
    import json

    import export_v4 as ex
    import glb_v4 as gw
    f = os.path.join(ex.KIT, f"folk__{who}.glb")
    j, _ = gw.read(f)
    said = json.load(open(os.path.join(ex.OUT, "actions.json"), encoding="utf8"))["figures"][who]["clips"]
    clips = [dict(name=a["name"], first=0, last=said[a["name"]]["frames"], seconds=said[a["name"]]["seconds"], loop=said[a["name"]]["loop"], use=said[a["name"]]["use"]) for a in j["animations"]]
    tri = sum(j["accessors"][x["indices"]]["count"] // 3 for q in j["meshes"] for x in q["primitives"])
    path = os.path.join(ex.KIT, "manifest.json")
    raw = open(path, encoding="utf8").read()
    m_ = json.loads(raw)
    m_["slots"][f"folk_{who}"] = dict(default="a", variants=dict(a=dict(glb=os.path.basename(f), source=f"blender/{who}_v4.py", units="metres, the seat's own space: the floor under the seat's middle, the table's top at 0.75", faces="-Y in Blender, +Z in glTF", fps=24, triangles=tri, clips=clips)))
    ind = 1 if raw.startswith("{\n \"") else 2 if raw.startswith("{\n  \"") else None
    tmp = path + "." + who
    with open(tmp, "w", encoding="utf8", newline="\r\n" if b"\r\n" in open(path, "rb").read() else "\n") as h:
        h.write(json.dumps(m_, indent=ind, ensure_ascii="\\u" in raw, separators=None if ind else (",", ":")) + ("\n" if raw.endswith("\n") else ""))
    os.replace(tmp, path)
    print("manifest", f"folk_{who}", "triangles", tri, "clips", len(clips))


def main():
    import figure_v4 as fg
    who = sys.argv[1]
    if sys.argv[2] == "install":                                                                 # python p34_v4.py p3 install: the kit's file and its own entry in the manifest
        sys.argv = [sys.argv[0], who, "export"]
        main()
        return listed(who)
    if sys.argv[2] == "export":                                                                  # python p34_v4.py p3 export [out.glb]
        import export_v4 as ex
        path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ex.KIT, f"folk__{who}.glb")
        ex.write(who, path)
        return slim(path)
    fg.png = picture
    fg.main()
    f = os.path.join(fg.OUT, who + ".npz")
    d = dict(np.load(f))
    for k in d:
        if k.endswith("/P"):
            d[k] = (d[k] / F(U)).astype(F)
    np.savez(f, **d)
    print("in metres now:", who)


if __name__ == "__main__":
    main()
