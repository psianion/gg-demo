"""Someone sitting at the table: what the GM and the players p1 and p2 have in common. The body on its seated rig (arms
forward, elbows bent, cut off at the hips as the table hides the rest), a knitted or sewn top laid over it in one net with
its sleeves, and the paint and weights of a head, a hand and a top. Who each of them is, is in gm_v4, p1_v4 and p2_v4.

All of it is drawn at the party's size, a head being 0.465, so what the shared scripts are tuned to holds here too; U is how
much larger that is than the room's metres. gm_make_v4.py turns the finished figure back to metres.
"""
import json
import os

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

HERE = os.path.dirname(os.path.abspath(__file__))
U = 0.465 / 0.265
DROP = 0.3725                                                                                     # the party's shoulders stand this much higher than a sitter's
hn.ALONG = (0.62, 0.91, 1.00, 1.12, 1.84, 2.00, 2.18, 2.55, 2.86)                                 # a sitter's hand is small on the page: three rings at each joint, none between
hn.THUMB = (0.88, 1.00, 1.14, 1.84, 2.00, 2.18, 2.55, 2.86)
M_ = 14                                                                                           # points round an armhole and a sleeve
deg = np.radians


class Head(hd.Head):
    """A head with flesh on it. pads: soft masses laid over the bone, (middle, radii, how softly they join)."""

    def bone(self, P0):
        d = super().bone(P0)
        P = b.mirror(P0)
        for c, r, k in self.M.get("pads", ()):
            d = s.smin(d, s.ell(P, c, r), k)
        return d


class Sitter(bd.Human):
    """The body on its own rig. bust, wide, deep, limb, belly: how it differs from the next one."""

    def __init__(self, who, wide=1.0, deep=1.0, limb=1.0, belly=0.0, bust=0.0):
        super().__init__(wide, deep, limb, belly)
        self.bust = bust
        R = {n: np.array(v["matrix"]) for n, v in json.load(open(os.path.join(HERE, "out", "v4", f"rig_{who}.json"))).items()}
        self.R = R
        at = lambda n: (R[n][:3, 3] * U).astype(F)                                                # noqa: E731
        self.sh, self.el, self.wr, self.hand_at = at("upperarm.l"), at("lowerarm.l"), at("wrist.l"), at("hand.l")
        self.eye_at = at("eye.l")
        self.a1, self.a2 = s.unit(self.el - self.sh), s.unit(self.wr - self.el)
        self.L1, self.L2 = float(s.norm(self.el - self.sh)), float(s.norm(self.wr - self.el))
        self.c1 = s.unit(self.a2 - self.a1 * (self.a2 @ self.a1))                                 # into the crook
        self.out = s.unit(self.a1 - self.a2)                                                      # the elbow's point
        # the armhole: a ring about the shoulder, leaning the way the arm leaves it
        self.hc = self.sh + A(-0.004, 0.0, -0.022)
        self.hn = s.unit(A(0.90, -0.42, -0.10))
        self.he = s.unit(A(0, 0, 1) - self.hn * self.hn[2])
        self.hf = np.cross(self.hn, self.he)

    def trunk(self, P):
        Q = P + A(0, 0, DROP)
        d = super().trunk(Q)
        if self.bust:
            X = b.mirror(P)
            d = s.smin(d, s.ell(X, (0.092 * self.w, -0.108, 1.262), (0.092, 0.072 * self.bust, 0.088)), 0.055)
        return d

    def arm(self, P0):
        P, k = b.mirror(P0), self.k
        S, E, a1, a2, L1, L2, z = self.sh, self.el, self.a1, self.a2, self.L1, self.L2, A(0, 0, 1)
        g = lambda t: S + a1 * L1 * F(t)                                                          # noqa: E731
        h = lambda t: E + a2 * L2 * F(t)                                                          # noqa: E731
        d, _ = s.tube(P, [g(-0.08), g(0.35), g(0.75), E + self.out * 0.004, h(0.20), h(0.60), h(1.10)], A(0.074, 0.062, 0.051, 0.047, 0.053, 0.043, 0.034) * k, 26)
        R1, R2 = s.frame(a1, z), s.frame(a2, z)
        d = s.smin(d, s.ell(P, g(0.10) + z * 0.016, A(0.112, 0.074, 0.066) * k, R1), 0.030)          # the cap of the shoulder
        d = s.smin(d, s.ell(P, g(0.52) + self.c1 * 0.022, A(0.110, 0.045, 0.050) * k, R1), 0.030)    # biceps
        d = s.smin(d, s.ell(P, g(0.46) - self.c1 * 0.030, A(0.120, 0.042, 0.052) * k, R1), 0.030)    # triceps
        d = s.smin(d, s.ell(P, E + self.out * 0.040, A(0.026, 0.026, 0.022) * k), 0.022)            # the elbow's point
        d = s.smin(d, s.ell(P, h(0.22) + z * 0.018, A(0.110, 0.046, 0.036) * k, R2), 0.028)          # the forearm, wide by the elbow
        d = s.smin(d, s.ell(P, h(0.27) + self.out * 0.018 - z * 0.012, A(0.115, 0.036, 0.036) * k, R2), 0.028)
        return s.smin(d, s.ell(P, h(0.97) + self.out * 0.026 + z * 0.010, A(0.017, 0.013, 0.014) * k), 0.016)

    def all(self, P):
        return s.smin(self.trunk(P), self.arm(P), 0.060)

    def ring0(self, j):
        th = 2 * np.pi * np.asarray(j, F) / M_
        return (np.cos(th)[:, None] * self.he + np.sin(th)[:, None] * self.hf).astype(F)


# ---------------------------------------------------------------- the top: trunk and sleeves
LOW = (0.800, 0.832, 0.885, 0.965, 1.055, 1.150, 1.235, 1.300)
COL = np.array([0, 0.10, 0.21, 0.33, 0.41, 0.49, 0.57, 0.66, 0.77, 0.885, 1.0], F)
FZ, BZ = (1.335, 1.382, 1.427, 1.468), (1.345, 1.415, 1.485, 1.540)


class Top:
    """A garment for the trunk and the arms. ease: how far it stands off; hang(P): the way it falls below the chest;
    folds_f, folds_b: lines (x, z) on the front and the back; sleeve_folds: (row along, way round); full: a sleeve's
    fullness along it."""

    def __init__(self, body, ease=0.016, thick=0.012, hang=None, folds_f=(), folds_b=(), crook=(), drape=(), full=None, neck=(1.468, 1.540), side=0.096, fall=1.592, loose=0.012, ribs=20, hem=54, rib_deep=0.0045, cuff=0.0, at=(0, 1, 2, 3, 3.75, 4.3, 4.75, 5.3, 6, 7, 8, 9, 10, 11, 12)):
        self.at = at
        self.B, self.ease, self.thick, self.hang, self.ff, self.fb, self.crook, self.drape = body, ease, thick, hang, folds_f, folds_b, crook, drape
        self.full = full or (lambda u: 0 * u)
        self.fall, self.side, self.neck, self.loose, self.ribs, self.hem, self.rd, self.cuff = fall, side, neck, loose, ribs, hem, rib_deep, cuff

    def cover(self, P):
        """The cloth before its folds, over the trunk and the root of the arms."""
        d = self.B.trunk(P)
        if self.hang is not None:
            d = s.smin(d, self.hang(b.mirror(P)), 0.07)
        d = s.smin(d, self.B.arm(P), 0.060) - self.ease
        return s.smax(d, (P[:, 2] - (self.fall - 0.50 * np.sqrt(P[:, 0] ** 2 + 0.0004))) * 0.89, 0.05).astype(F)      # it does not climb the neck

    def trunk(self):
        B = self.B
        O, T, idx, rim, row, nk = [], [], {}, [], [], []

        def add(key, o, q, r=0.0, i=0.0, n=0.0):
            idx[key] = len(O)
            O.append(A(*o)), T.append(A(*q)), rim.append(r), row.append(i), nk.append(n)
        n = len(LOW)
        hole = {("r", c): 5 + c - 3 for c in range(3, 8)}
        hole.update({("f", 3): 1, ("f", 2): 2, ("f", 1): 3, ("f", 0): 4, ("b", 0): 10, ("b", 1): 11, ("b", 2): 12, ("b", 3): 13, "t": 0})
        ring = lambda key: (B.hc, B.hc + B.ring0(np.array([hole[key]]))[0] * 0.11)                  # noqa: E731
        for r, z in enumerate(LOW):
            for c, k in enumerate(COL):
                a = np.pi * k
                if r == n - 1 and 3 <= c <= 7:
                    add((r, c), *ring(("r", c)), 1.0, r)
                    continue
                zz = z + (0.030 * np.exp(-((k - 0.5) / 0.25) ** 2) if r == n - 2 else 0) * 0.6
                add((r, c), (0, 0.005, zz), (0.2 * np.sin(a), 0.005 - 0.16 * np.cos(a), zz), 0.0, r)
        z0, z1 = self.neck
        fz = [b.lerp(FZ[0], z0, q) for q in (0, 0.38, 0.72, 1.0)]
        bz = [b.lerp(BZ[0], z1, q) for q in (0, 0.38, 0.72, 1.0)]
        for k in range(4):
            i = n + k
            for c, x in enumerate((0.0, (0.062, 0.066, 0.070, 0.070)[k], (0.120, 0.122, 0.130, 0.140)[k])):
                zz = fz[k] + (0, 0.024, 0.048)[c] * (k == 3) + (0, 0.004, 0.012)[c] * (k == 2)
                add(("f", k, c), (x * 0.75, 0.0, zz - 0.01), (x, -0.2, zz + 0.01 * (k == 3)), 0.0, i, float(k == 3 and c < 2))
            add(("f", k, 3), *ring(("f", k)), 1.0, i)
            add(("b", k, 7), *ring(("b", k)), 1.0, i)
            for c, x in zip((8, 9, 10), ((0.140, 0.140, 0.140, 0.140)[k], 0.072, 0.0)):
                zz = bz[k] - (0.018 if c == 8 else 0.004 if c == 9 else 0) * (k > 1)
                add(("b", k, c), (x * 0.80, 0.01, min(zz, 1.45)), (x, 0.2, zz + (0.05 if k == 3 else 0)), 0.0, i, float(k == 3 and c > 8))
        add(("t", 1), (self.side * 0.78, 0.020, 1.42), (self.side, 0.022, 1.60), 0.0, n + 4, 1.0)
        add(("t", 2), (0.110 + self.side * 0.20, 0.014, 1.42), (0.128 + self.side * 0.21, 0.014, 1.60), 0.0, n + 4)
        add(("t", 3), *ring("t"), 1.0, n + 4)
        q = []
        f = lambda *k: q.append([idx[i] for i in k])                                              # noqa: E731
        for r in range(n - 1):
            for c in range(10):
                f((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
        for k in range(4):
            for c in range(3):
                lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("f", k - 1, c), ("f", k - 1, c + 1)]
                f(lo[0], lo[1], ("f", k, c + 1), ("f", k, c))
            for c in (7, 8, 9):
                lo = [(n - 1, c), (n - 1, c + 1)] if k == 0 else [("b", k - 1, c), ("b", k - 1, c + 1)]
                f(lo[0], lo[1], ("b", k, c + 1), ("b", k, c))
        for c in (1, 2):
            f(("f", 3, c), ("f", 3, c + 1), ("t", c + 1), ("t", c))
            f(("t", c), ("t", c + 1), ("b", 3, 9 - c), ("b", 3, 10 - c))
        bottom = [(0, c) for c in range(10, -1, -1)]
        top = [("f", 3, 0), ("f", 3, 1), ("t", 1), ("b", 3, 9), ("b", 3, 10)]
        O, T = np.array(O, F), np.array(T, F)
        p = b.Piece("top", O, T - O, q, at=dict(rim=np.array(rim, F), row=np.array(row, F), nk=np.array(nk, F)))
        p = b.aim(p, self.cover, 0.45)
        e = lambda *k: tuple(sorted((idx[k[0]], idx[k[1]])))                                      # noqa: E731
        p.seams = {e(("t", c), ("t", c + 1)) for c in (1, 2)} | {e((r, 5), (r + 1, 5)) for r in range(n - 1)}
        n0 = len(p.O)
        p = cl.hemmed(p, [[idx[k] for k in bottom], [idx[k] for k in top]], self.thick, 0.02)
        a, c = n0 + 5, n0 + 2 * len(bottom) + 2                                                   # the turned-in edges part where the sheet does: at the side and on the shoulder
        p.seams |= {tuple(sorted(x)) for x in ((idx[(0, 5)], a), (a, a + len(bottom)), (idx[("t", 1)], c), (c, c + len(top)))}

        def put(p):
            cl.lay(p, self.cover, 0.45)
            P, N = p.P, s.unit(p.D)
            x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
            fr = s.step(0.03, -0.03, y)
            X = np.stack([x, z], 1)
            h = cl.drawn(X, self.ff, 0.020, 0.011) * fr + cl.drawn(X, self.fb, 0.022, 0.011) * (1 - fr)
            h = h + 0.006 * (s.noise(P, 8, 4) - 0.5)
            al = np.arctan2(P[:, 0], -P[:, 1])
            up = s.step(0.872, 0.905, z)                                                          # above the ribbing
            bl = np.exp(-((z - 0.925) / 0.045) ** 2)
            h = h * up + bl * (self.loose + 0.008 * np.sin(al * 9 + 1.3 * np.sin(al * 3 + 0.7)) + 0.004 * np.sin(al * 17)) * s.step(0.866, 0.895, z)
            h = h + (1 - s.step(0.862, 0.880, z)) * (self.rd * np.cos(al * self.hem) - 0.010)
            r = p.at["rim"]
            seam = 0.0035 * b.ridge(r - 0.86, 0.07) - 0.0060 * b.ridge(r - 1.0, 0.06)
            k = s.step(1.0, 0.75, r)
            h = h * k * (1 - 0.6 * p.at["nk"]) + seam
            p.P = (P + N * (h * (1 - p.at["in"]))[:, None]).astype(F)
            bk = p.at["back"]
            p.P[:, 2] += bk * np.where(z < 1.0, 0.025, -0.020)
            return p
        return p, put

    # ---- the sleeve: rings from the armhole to the wrist
    def rings(self):
        B = self.B
        S, E, W = B.sh, B.el, B.wr
        g = lambda t: S + B.a1 * B.L1 * F(t)                                                      # noqa: E731
        h = lambda t: E + B.a2 * B.L2 * F(t)                                                      # noqa: E731
        line = np.array([B.hc, g(0.30), g(0.56), g(0.79), g(0.96), h(0.06), h(0.21), h(0.44), h(0.68), h(0.835), h(0.90), h(0.965), h(1.03)], F)
        t = np.stack([B.hn, B.a1, B.a1, s.unit(B.a1 * 0.88 + B.a2 * 0.12), s.unit(B.a1 * 0.64 + B.a2 * 0.36), s.unit(B.a1 * 0.36 + B.a2 * 0.64), s.unit(B.a1 * 0.10 + B.a2 * 0.90)] + [B.a2] * 6)
        t[1] = s.unit(B.hn * 0.45 + B.a1 * 0.55)
        e = s.unit(A(0, 0, 1) - t * t[:, 2:3])
        return line, e, np.cross(t, e)

    def sleeve(self):
        B = self.B
        base = self.rings()
        rows = np.array(self.at, F)                                                              # closer together round the elbow, so its outline stays round
        i = np.arange(len(base[0]))
        C_, E_, F_ = (np.stack([s.prof(rows, i, v[:, k]) for k in range(3)], 1) for v in base)
        E_, F_ = s.unit(E_), s.unit(F_)
        n, m = len(rows), M_
        O = np.repeat(C_, m, 0)
        th = np.tile(2 * np.pi * np.arange(m) / m, n)
        D = np.cos(th)[:, None] * np.repeat(E_, m, 0) + np.sin(th)[:, None] * np.repeat(F_, m, 0)
        row = np.repeat(rows, m)
        self.n = n
        form = self.over_arm
        p = b.Piece("sleeve", O, D, b.sheet(n, m, True), at=dict(row=row, ca=np.cos(th), sa=np.sin(th)))
        d0 = s.unit(p.D[:m]) * b.reach(self.cover, O[:m], D[:m], 0.45)[:, None]
        rest = s.unit(p.D[m:]) * form(p.O[m:], p.D[m:], row[m:])[:, None]
        p.D = np.concatenate([d0, rest]).astype(F)
        lowest = m // 2
        p.seams = {(r * m + lowest, (r + 1) * m + lowest) for r in range(n - 1)}
        last = [(n - 1) * m + (i + lowest) % m for i in range(m)]
        p = cl.hemmed(p, [last + [last[0]]], self.thick, 0.02)

        def put(p):
            r = p.at["row"]
            a = np.arctan2(p.at["sa"], p.at["ca"])                                                # 0 on top, a quarter on: the inner side
            d = s.unit(p.D)
            k0 = s.step(2.0, 0.0, r)
            R = form(p.O, p.D, r)
            at0 = np.flatnonzero(k0 > 0)
            r0 = b.reach(self.cover, p.O[at0], p.D[at0], 0.45)
            R[at0] = R[at0] + (np.minimum(r0, 0.15 + 0.35 * s.step(0.6, 0.0, r[at0])) - R[at0]) * k0[at0]
            t = (a / (2 * np.pi)) % 1.0
            h = around(t, r * 0.05, self.crook, 0.016, 0.0125) + around(t, r * 0.05, self.drape, 0.017, 0.0080)
            h += 0.005 * (s.noise(p.O + d * R[:, None], 11, 2) - 0.5)
            gath = np.exp(-((r - 8.7) / 0.85) ** 2)                                                 # bunched above the ribbing
            h += gath * (0.0085 * cl.pipe(t * 9 + 0.6 * s.noise(np.stack([t * 0, t * 6, r * 0.5], 1), 1.0, 3)) + 0.004 * np.sin(t * 2 * np.pi * 5 + 1.0))
            h *= s.step(0.0, 0.8, r) * (1 - s.step(9.35, 9.9, r))
            cf = s.step(9.55, 9.95, r)
            h += cf * self.rd * np.cos(t * 2 * np.pi * self.ribs)
            h += 0.0035 * b.ridge(r - 0.14, 0.07) - 0.0060 * b.ridge(r, 0.06)
            p.P = (p.O + d * (R + h - p.at["in"] * self.thick - p.at["back"] * 0.013)[:, None]).astype(F)     # turned in, it closes on the wrist
            p.P -= B.a2 * (p.at["back"] * 0.030)[:, None]
            return p
        return p, put

    def over_arm(self, O, D, r):
        """How far off its middle a sleeve lies: the arm, its ease, more of it hanging below, and the ribbing at the wrist."""
        d = s.unit(D)
        R = b.reach(self.B.arm, O, d, 0.16) + self.ease
        down = np.clip(-d[:, 2], 0, 1)
        R = R + self.full(r) * (0.45 + 0.85 * down)
        cf = s.step(9.2, 9.95, r)
        return R * (1 - cf) + (0.0500 + self.cuff + 0.002 * s.step(11.0, 12.0, r)) * cf

    # ---- weights
    def bones(self, P):
        z = P[:, 2]
        X = np.stack([np.abs(P[:, 0]), P[:, 1], z], 1)
        q = (X - self.B.hc) @ self.B.hn
        a = s.step(-0.105, 0.115, q) * s.step(1.255, 1.345, z) * s.step(0.065, 0.190, X[:, 0])          # nothing of an arm in the middle, where left and right meet
        c = s.step(1.03, 1.31, z)
        left = P[:, 0] >= 0
        t = 1 - a
        return {"spine": t * (1 - c), "chest": t * c, "upperarm.l": a * left, "upperarm.r": a * ~left}

    def arm_bones(self, P, r):
        B = self.B
        w = self.bones(P)
        a = s.step(-0.115, 0.125, (P - B.hc) @ B.hn)
        a = np.maximum(a, s.step(1.2, 2.8, r))
        e = s.step(-0.080, 0.080, (P - B.el) @ s.unit(B.a1 + B.a2) + 0.0)
        e = np.where(r < 1.5, 0, e)
        wr = 0.70 * s.step(9.6, 11.6, r)
        v = {"chest": 1 - a, "upperarm.l": a * (1 - e), "lowerarm.l": a * e * (1 - wr), "wrist.l": a * e * wr}
        k = s.step(0.0, 0.9, r)
        return {n: w.get(n, 0) * (1 - k) + v.get(n, 0) * k for n in set(w) | set(v) if n != "upperarm.r"}


# ---------------------------------------------------------------- the person
BONES = ["root", "spine", "chest", "neck", "head", "jaw"] + [f"{n}.{x}" for x in "lr" for n in ("eye", "lid", "lid_low", "brow", "upperarm", "lowerarm", "wrist", "hand")] + [f"{f}.{k}.{x}" for x in "lr" for f in ("index", "middle", "ring", "little", "thumb") for k in (1, 2, 3)]


class Person:
    """Head, hands, their paint and their weights. col: the colours; hz: the hairline (way round, height); line_w: how it
    breaks; mass(L, sc): how high the hair's body stands off the skull, with its locks in it."""

    def __init__(self, who, body, head, H, col, hands, hz, mass, iris, beard=None, bmass=0.026, freckles=0.0, lashes=0.9, nail="#eebaa4", lips=("#b9604f", "#e39a86"), under=None, blush=0.36, young=0.0, scalp=0.8, edge=0.010, nape=0.0, gloss=0.55, fur=None, grain=5.0):
        self.who, self.B, self.HEAD, self.H, self.col, self.hz, self.mass, self.iris = who, body, head, H, col, hz, mass, iris
        self.AT = body.eye_at - head.c * F(H)
        self.beard_, self.bmass, self.freckles, self.lashes, self.nail, self.lips_, self.under, self.blush, self.young, self.scalp, self.edge_, self.nape, self.gloss, self.fur, self.grain = beard, bmass, freckles, lashes, nail, lips, under, blush, young, scalp, edge, nape, gloss, fur, grain
        self.HANDS = hands
        d = body.a2 * 0
        R = body.R["hand.l"]
        self.HR = np.stack([R[:3, 1], np.cross(R[:3, 2], R[:3, 1]), R[:3, 2]]).astype(F)              # along the hand, across it (the thumb is at the far side), its back
        self.WR = body.wr
        self.HAND = float(s.norm((body.R["middle.1.l"][:3, 3] - body.R["wrist.l"][:3, 3]) @ self.HR.T) * U / np.linalg.norm(hv.bones(hands)["middle"][0][0]))
        off = [np.abs((J[k] * self.HAND @ self.HR + self.WR) / U - body.R[f"{n}.{k + 1}.l"][:3, 3]).max() for n, (J, _) in hv.bones(hands).items() for k in range(3)]
        self.off = float(max(off))
        assert self.off < 0.0015, ("the hand does not lie on its bones", off)

    def world(self, P):
        return P * F(self.H) + self.AT

    # ---- where hair grows on the skin
    def grown(self, L):
        az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
        e = self.edge_
        w = e * (s.noise(L, 30, 3) - 0.5) + e * (s.noise(L * A(1, 1, 0.25), 90, 5) - 0.5)
        sc = s.step(-0.008, 0.012, L[:, 2] - np.interp(az, *self.hz) + w)
        bd = sc * 0
        if self.beard_:
            bd = s.step(0.008, -0.016, L[:, 2] - np.interp(az, *self.beard_) + w) * s.step(92, 84, az) * s.step(-0.03, 0.03, L[:, 2] - np.interp(L[:, 1], (-0.33, -0.20, -0.08, 0.06), (-0.58, -0.49, -0.37, -0.22)) + w)
        return sc.astype(F), bd.astype(F)

    # ---- pieces
    def head(self):
        H_ = self.HEAD
        p = H_.net()
        # The shared net's ways graze the form under the jaw. Here its last row is laid along the jaw's own lower edge, the
        # row above and the first of the neck half way on, and these points look at the surface squarely, from just inside.
        q = H_.place(p.copy())
        last, C_ = q.P.copy(), hd.C
        r1 = len(hd.ROWS) - 1
        form = H_.form
        rows = hd.ROWS if H_.M["rows"] is None else np.asarray(H_.M["rows"], F)
        low = np.interp(hd.ROUND, (0, 30, 60, 90, 110), (H_.M["chin"][0][2] - 0.075, H_.M["chin"][0][2] - 0.050, -0.455, -0.385, -0.42))
        for c in range(C_):
            k = float(s.step(112, 88, hd.ROUND[c]))
            if k <= 0:
                continue
            g, z = np.radians(hd.ROUND[c]), np.linspace(np.interp(hd.ROUND[c], hd.AZ, rows[r1 - 2]), low[c], 60)
            o = np.tile(A(0, -0.03, -0.12), (60, 1))
            d = np.stack([0.24 * np.sin(g) + 0 * z, 0.02 - 0.32 * np.cos(g) + 0 * z, z], 1).astype(F) - o
            P = o + s.unit(d) * b.reach(form, o, d, 0.9)[:, None]
            best = P[np.argmax(0.80 * np.hypot(P[:, 0], P[:, 1] - 0.05) - 0.60 * P[:, 2])]
            q.P[r1 * C_ + c] = b.lerp(q.P[r1 * C_ + c], best, k)
        i = np.arange(C_)
        row = lambda r: r * C_ + i                                                                # noqa: E731
        q.P[row(r1 - 1)] = b.press((q.P[row(r1 - 2)] * 0.45 + q.P[row(r1)] * 0.55).astype(F), form, 0.006)
        q.P[row(r1 + 1)] = b.press((q.P[row(r1)] * 0.60 + q.P[row(r1 + 2)] * 0.40).astype(F), form, 0.006)
        near = np.zeros(len(q.P), bool)
        for r in (r1 - 1, r1, r1 + 1, r1 + 2):
            near[row(r)] = True
        soft = np.zeros(len(q.P), bool)
        soft[np.concatenate([row(r1 + 1), row(r1 + 2)])] = True
        mid = np.abs(q.P[:, 0]) < 1e-3
        for _ in range(3):
            b.settle(q, form, soft, 1, 0.006)
            q.P[mid, 0] = 0
        way = s.unit(p.D)
        p.D = (way * np.maximum(((last - p.O) * way).sum(1), 0.02)[:, None]).astype(F)               # as long as it really is, so what lies between two points is sent between them
        p.D[near] = q.P[near] - p.O[near]
        p.at["fit"] = near.astype(F)

        def put(p):
            H_.place(p)
            on = np.flatnonzero((p.at["fit"] > 1e-3) & (p.at["ring"][:, 0] < 1e-3))                  # these lie where the net has them, and go to the form the shortest way
            w = s.step(0, 0.6, p.at["fit"][on])[:, None]
            p.P[on] = b.press(b.lerp(p.P[on], p.O[on] + p.D[on], w).astype(F), form, 0.005, 7)
            p.P[np.abs(p.O[:, 0] + p.D[:, 0]) < 1e-4, 0] = 0
            sc, bd_ = self.grown(p.P)
            kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
            bd_ = bd_ * s.step(-0.004, -0.014, H_.lips(p.P)[1])
            n = b.normals(p.P, p.Q)
            n = n * np.sign((n * p.D).sum(1).mean())
            mid = np.abs(p.P[:, 0]) < 2e-4
            az = np.arctan2(p.P[:, 0], -p.P[:, 1])
            st = hr.strands(np.mod(az * 5.0, 1.0), p.P[:, 2] * 3, 1)
            m, v = self.mass(p.P)
            p.at["mv"] = v.astype(F)
            p.P = (p.P + n * (sc * m + bd_ * (self.bmass * (0.80 + 0.36 * st)))[:, None]).astype(F)
            p.P[mid, 0] = 0                                                                      # the two halves meet, whatever lies on them
            p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
            p.at["sc"], p.at["bd"] = sc, bd_.astype(F)
            p.L = p.P
            p.P = self.world(p.P)
            return p
        return p, put

    def ear(self, n=14, **kw):
        p = hd.ear(self.HEAD, n=n, **kw)
        set_ = p.set

        def put(p):
            set_(p)
            p.P, p.D = self.world(p.P), np.tile(A(0.6, 0, 0), (len(p.P), 1))
            return p
        return p, put

    def lid(self):
        """The upper lid, reaching further up under the brow than the shared one, so that shut it leaves no gap above it."""
        h = self.HEAD
        p = hd.lid(h, 12)
        g = np.radians(np.interp(p.at["row"], (0, 3, 4, 5, 6), (0, 0, 2.5, 6.5, 12.0)))              # its last rows are turned on about the eye
        q = (p.P - h.c) @ h.T.T
        y, z = q[:, 1] * np.cos(g) - q[:, 2] * -np.sin(g), q[:, 2] * np.cos(g) + q[:, 1] * -np.sin(g)
        p.P = (h.c + np.stack([q[:, 0] * (1 + 0.05 * (p.at["row"] > 4.5)), y, z], 1) @ h.T).astype(F)
        p.D = p.P - p.O
        return p, self.moved

    def eye(self):
        def put(p):
            p.P = self.HEAD.c + s.unit(p.P - self.HEAD.c) * self.HEAD.r
            return self.moved(p)
        return hd.ball(self.HEAD, 12), put

    def moved(self, p):
        p.P = self.world(p.P)
        return p

    def hand(self):
        p, put = hn.hand(self.HANDS)

        def out(p):
            put(p)
            p.L = p.P
            k = s.step(-0.06, -0.24, p.P[:, 0])[:, None]                                         # what the cuff covers is drawn in, so it stays covered when the hand turns
            q = p.P * (1 - k * A(0, 0.26, 0.20))
            p.P = (q * F(self.HAND) @ self.HR + self.WR).astype(F)
            return p
        return p, out

    def teeth(self):
        H_, ps = self.HEAD, []
        for up in (True, False):
            a = np.linspace(-1, 1, 9)
            x = H_.mo["w"] * 0.74 * np.sin(a * 1.25) / np.sin(1.25)
            y = np.interp(np.abs(x), H_.mx, H_.my) + 0.032 + 0.05 * (a ** 2) * 0.6
            z = H_.mo["z"] + (-0.013 if up else -0.012)
            sg = 1 if up else -1
            rows = [(0.012, 0.0), (0.0, 0.0), (-0.002, 0.030), (0.010, 0.045)]
            P = np.concatenate([np.stack([x, y + dy, z + sg * dz + 0 * x], 1) for dy, dz in rows]).astype(F)
            p = b.Piece("teeth", P + A(0, 0.05, 0), np.tile(A(0, -1, 0), (len(P), 1)), b.sheet(4, 9), at=dict(row=np.repeat(np.arange(4.0), 9), a=np.tile(a, 4), low=np.full(36, float(not up), F)))
            p.P = P
            ps.append(cl.outward(p))
        a = np.linspace(-1, 1, 5)
        y0 = float(H_.my[0]) + 0.105
        P = np.array([(0.052 * u * (1 - 0.25 * v), y0 + 0.05 * v ** 2 + 0.16 * (1 - v), H_.mo["z"] - 0.018 - 0.012 * u * u + 0.004 * v) for v in (0.0, 0.5, 1.0) for u in a], F)
        p = b.Piece("tongue", P - A(0, 0, 0.05), np.tile(A(0, 0, 1), (len(P), 1)), b.sheet(3, 5), at=dict(row=np.full(15, 9.0, F), a=np.tile(a, 3), low=np.ones(15, F)))
        p.P = P
        ps.append(cl.outward(p))
        p = b.join(ps, "teeth")

        def put(p):
            r, a = p.at["row"], p.at["a"]
            k = np.abs(np.mod(a * 4.0, 1.0) - 0.5)
            p.L = p.P.copy()
            p.P = self.world(p.P + A(0, 1, 0) * (0.004 * s.step(0.40, 0.5, k) * (r < 2.2))[:, None])
            return p
        return p, put

    def locks(self, make):
        def f():
            L = make()
            p = L.piece()

            def put(p):
                L.put(p)
                p.O, p.P = self.world(p.O), self.world(p.P)
                return p
            return p, put
        return f

    def eyebrows(self, spec, thick=0.0085, lift=0.002):
        def make():
            L, f = hr.Locks("brow", 1), self.HEAD.bone
            for sg in (-1, 1):
                for x0, x1, z0, z1, w in spec:
                    x = np.linspace(x0, x1, 4)
                    z = b.lerp(z0, z1, np.linspace(0, 1, 4)) + 0.004 * np.sin(np.linspace(0, np.pi, 4))
                    P = np.stack([x * sg, hd.front(f, np.stack([x, z], 1)) - lift, z], 1).astype(F)
                    L.add(P, s.unit(s.grad(f, P, 0.008)), w, thick, 3, tone=0.0, root=0.7)
            return L
        return self.locks(make)

    # ---- paint
    def paint_skin(self, name, P, N, at):
        SKIN, WARM = self.col["skin"], self.col["warm"]
        n, H_ = len(P), self.HEAD
        if name == "eye":
            g = s.unit(P - self.world(H_.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ H_.T.T
            c = pt.iris(dict(gaze=at["gaze"], ex=g[:, 0], ez=g[:, 2]), self.iris)
            return c, np.full(n, 0.10), np.zeros(n), None
        metal = np.zeros(n, F)
        if name == "teeth":
            r, a, ao = at["row"], at["a"], np.clip(at["ao"], 0, 1)
            c = np.zeros((n, 3), F) + pt.hexa("#f0e4cc")
            c = pt.over(c, "#b98d68", 0.55 * s.step(0.40, 0.5, np.abs(np.mod(a * 4.0, 1.0) - 0.5)))
            c = pt.over(c, "#c26a62", s.step(1.55, 1.95, r))
            c = pt.over(c, "#c65f5a", (r > 5) * 1.0)
            return c * (0.35 + 0.65 * ao[:, None]), np.full(n, 0.25), metal, None
        k = pt.Look(P, N, at)
        c = pt.skin(k, SKIN, WARM, deep=(0.30 - 0.12 * self.young) if name in ("head", "lid") else 0.46)
        rough, bump = 0.56 + 0.05 * pt.wander(P, 30, 2), k.grain(170, 0.025)
        if name == "ear":
            c = pt.over(c, WARM, 0.30 * s.step(0.35, 0.95, at["t"]) + 0.08)
            c = pt.over(c, SKIN[0], 0.35 * np.clip(1 - k.ao, 0, 1))
        if name == "lid":
            c = pt.lid(k, at, SKIN, WARM, self.col["lash"])
            c = pt.over(c, pt.hexa(SKIN[0]) * F(0.30) + pt.hexa(SKIN[1]) * F(0.70), 0.62 * s.step(2.6, 3.1, at["row"]))      # and no redder than the skin it shuts against
            c = pt.over(c, self.col["rim"], 0.7 * s.step(0.6, 0.1, at["row"]))                       # the wet edge
        if name == "hand":
            c, rough = self.palm(k, c, rough, at)
        if name == "head":
            c, rough = self.face(k, c, rough, at)
        return c, rough, metal, bump

    def face(self, k, c, rough, at):
        SKIN, WARM, H_, n = self.col["skin"], self.col["warm"], self.HEAD, len(c)
        M = H_.M
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        X = np.abs(L[:, 0])
        ex = float(H_.c[0])
        if self.young:                                                                           # an even cheek: no shade of its own under the cheekbone
            c = pt.over(c, SKIN[1], self.young * k.spot((0.205, -0.21, -0.150), (0.130, 0.200, 0.140), 3))
        c = pt.over(c, WARM, self.blush * 1.15 * k.spot(A(*M["tip"][0]) + A(0, -0.02, 0.0), (0.055, 0.07, 0.045)))
        c = pt.over(c, SKIN[2], 0.42 * k.spot((0, -0.43, -0.070), (0.015, 0.09, 0.075)))
        c = pt.over(c, WARM, self.blush * k.spot((0.190, -0.285, -0.125), (0.085, 0.13, 0.062)))
        c = pt.over(c, SKIN[2], 0.30 * k.spot((0, -0.36, 0.19), (0.17, 0.12, 0.070)))
        c = pt.over(c, SKIN[2], 0.24 * k.spot((0, -0.33, -0.44), (0.05, 0.08, 0.040)))
        c = pt.over(c, self.under or SKIN[1], 0.88 * k.spot((ex, -0.35, -0.074), (0.105, 0.14, 0.050), 4))
        c = pt.over(c, pt.hexa(SKIN[0]) * F(0.5) + pt.hexa(SKIN[1]) * F(0.5), 0.75 * s.step(-0.43, -0.49, L[:, 2]) * s.step(0.10, -0.25, k.N[:, 2]) * (np.abs(at["bd"]) < 0.05))      # one even shade under the jaw
        c = pt.over(c, SKIN[0], 0.14 * k.spot((ex, -0.35, 0.052), (0.085, 0.08, 0.026)))
        if self.freckles:
            fr = s.spots(L, 46, 0.24, 4) * (k.spot((0.13, -0.33, -0.105), (0.125, 0.14, 0.055)) + 0.35 * k.spot((0.0, -0.36, 0.15), (0.2, 0.2, 0.08)))
            c = pt.glaze(c, "#c07a50", self.freckles * fr)
        _, red = H_.lips(L)
        y = np.interp(X, H_.mx, H_.my)
        lip = s.step(-0.004, 0.004, red) * (L[:, 1] < y + 0.035) * (X < H_.mo["w"] * 1.03)
        low = L[:, 2] < H_.zm(X)
        c = pt.over(c, self.lips_[0], 0.72 * lip)
        c = pt.over(c, self.lips_[1], 0.48 * lip * low * np.clip(k.N[:, 2] * 1.4 - 0.1, 0, 1))
        rough = rough - 0.16 * lip
        gap = b.ridge(L[:, 2] - H_.zm(X), 0.0055) * s.step(1.12, 1.0, X / H_.mo["w"]) * (L[:, 1] < y + 0.05)
        c = pt.over(c, self.col["gap"], 0.80 * gap)
        c = pt.over(c, "#6a231f", s.step(3.0, 3.8, at["mr"]))
        c = pt.over(c, "#3c0f10", s.step(4.6, 5.6, at["mr"]))
        rim = at["er"]
        c = pt.over(c, self.col["rim"], 0.65 * s.step(2.2, 3.0, rim) * (L[:, 2] < 0.004))
        c = pt.over(c, self.col["lash"], 0.45 * self.lashes * b.ridge(rim - 2.0, 0.28) * (L[:, 2] < 0.004))
        nos = s.ell(np.stack([X, L[:, 1], L[:, 2]], 1), M["hole"][0], A(*M["hole"][1]) * 1.05, s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14))
        c = pt.over(c, self.col["hole"], 0.85 * s.step(0.0015, -0.003, nos))
        HAIR = self.col["hair"]
        sc, bd_, mv = np.clip(at["sc"], 0, 1), np.clip(at["bd"], 0, 1), at["mv"]
        st = np.clip(0.5 + 0.5 * hr.strands(np.mod(np.arctan2(L[:, 0], -L[:, 1]) * 5.0, 1.0), L[:, 2] * 3, 1), 0, 1)
        fur = pt.mix(pt.hexa(HAIR[0]), pt.hexa(HAIR[1]), 0.45 + 0.60 * st)
        t = np.clip(mv + 0.06 + 0.30 * k.mid, 0, 1)
        d, m, l = (pt.hexa(x) for x in HAIR)
        top = np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1))
        top = top * (0.76 + 0.24 * np.clip(k.ao * 1.15, 0, 1))[:, None]
        c = pt.over(c, pt.hexa(SKIN[1]) * F(0.88), 3.0 * bd_ * (1 - bd_))
        c = pt.over(c, SKIN[0], 0.8 * 4 * sc * (1 - sc) * (L[:, 1] < 0.0))
        if self.nape:                                                                            # clipped short below the hairline behind
            az = np.degrees(np.arctan2(X, -L[:, 1]))
            q = s.step(88, 110, az) * s.step(self.nape, 0.02, np.interp(az, *self.hz) - L[:, 2] + 0.02 * (s.noise(L, 40, 3) - 0.5))
            c = pt.over(c, HAIR[1], 0.55 * q * (0.7 + 0.3 * s.noise(L * A(1, 1, 0.3), 160, 6)))
        c = pt.mix(c, fur, bd_ * 0.94)
        c = pt.mix(c, top, sc)
        cov = np.maximum(sc, bd_)
        return c, rough * (1 - cov) + self.gloss * cov

    def palm(self, k, c, rough, at):
        SKIN, WARM, HD = self.col["skin"], self.col["warm"], self.HANDS
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        f = s.parts(lambda P: np.stack([v for v in (lambda d: (d["_knuckle"], d["_crease"]))(hv.field(P, HD))], 1), L)
        # the palm's side, by the way the skin faces: a little lighter than the back, and no redder
        face = k.N @ (self.HR[2] * (1 if at["sd"][0] > 0 else 1))
        pale = s.step(0.15, -0.45, face)
        c = pt.over(c, WARM, 0.20 * f[:, 0] * (1 - pale))
        c = pt.over(c, self.col["palm"], (0.55 + 0.25 * k.ao) * pale)
        c = pt.glaze(c, self.col["line"], 0.30 * f[:, 1])
        kk, tip = nails(L, HD)
        c = pt.over(c, WARM, 0.16 * tip * (1 - 0.6 * pale))
        c = pt.glaze(c, self.col["line"], 0.55 * b.ridge(kk[0] - 1.05, 0.09) * kk[2])
        pl = s.step(1.02, 0.95, kk[0]) * kk[2]
        q = np.zeros_like(c) + pt.hexa(self.nail)
        if not self.col.get("polish"):
            q = pt.over(q, "#fff2e6", 0.8 * s.step(0.70, 0.80, kk[1]))
        q = pt.over(q, "#ffe6d8", 0.35 * s.step(-0.60, -0.85, kk[1]))
        return pt.mix(c, q, pl), rough - (0.38 if self.col.get("polish") else 0.24) * pl

    def paint_hair(self, name, P, N, at, tones):
        k = pt.Look(P, N, at)
        u, v, kd = at["u"], at["v"], at["kind"]
        st = np.clip(0.62 + 0.55 * hr.strands(v, u, kd) + 0.25 * k.mid, 0, 1)
        tone = np.array(tones, F)[np.clip(np.round(kd).astype(int), 0, len(tones) - 1)]
        t = np.clip(st * 0.72 + tone - 0.10 + 0.20 * s.step(0.20, 0.55, u) - 0.20 * s.step(0.25, 0.0, u) - 0.24 * s.step(0.62, 1.0, u), 0, 1)      # it comes out of the hair's shade and goes back into it
        d, m, l = (pt.hexa(x) for x in self.col["hair"])
        c = np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1))
        return c, 0.50 - 0.10 * st, np.zeros(len(P), F), None

    # ---- layout and weights
    def density(self, name, p):
        if name != "head":
            return None
        L = p.L
        sc = p.at["sc"]
        w = np.where(sc > 0.6, self.scalp, 1.0)
        w = w * (1 - 0.55 * s.step(-0.50, -0.70, L[:, 2])) * (1 - 0.25 * s.step(-0.05, 0.12, L[:, 1]) * (sc < 0.6))
        return np.where(p.at["ring"][:, 0] > 1.5, w * np.where(p.at["ring"][:, 1] > 3.5, 0.5, 1.25), w).astype(F)

    def cut(self, name, p):
        if name != "head":
            return set()
        az = np.degrees(np.arctan2(np.abs(p.L[:, 0]), -p.L[:, 1]))
        on = p.L[:, 2] - np.interp(az, *self.hz) > 0.012                                         # along the hairline itself, not along its ragged edge
        e = b.edges(p.Q)[0]
        mid = (np.abs(p.L[:, 0]) < 1e-3) & on & (p.at["ring"][:, 0] < 0.5)
        part = {(int(a), int(c)) for a, c in e if a != c and mid[a] and mid[c]}                     # and a parting down the middle: the scalp lies flat in two halves, not in one
        return part | b.between(p.Q, on[p.Q].all(1) & (p.at["ring"][p.Q, 0].max(1) < 0.5))

    def spread(self, name, p):
        return hd.opened(p)

    def jaw(self, L, mr=None, mk=None):
        H_ = self.HEAD
        w0 = H_.mo["w"]
        x, y, z = np.abs(L[:, 0]), L[:, 1], L[:, 2]
        zl = np.where(x < w0, H_.zm(x), np.interp(y, (-0.30, 0.02), (H_.zm(A(w0))[0], -0.150)))
        w = np.where(x < w0 * 1.05, 0.010, 0.045)
        j = s.step(0.4, -1.0, (z - zl) / w) * s.step(0.09, -0.09, y)
        j = j * s.step(-0.66, -0.50, z - 0.25 * np.clip(y + 0.25, 0, 1))
        if mr is not None:
            j = np.where(mr > 0.5, np.where(mk < 0.48, 0.0, np.where(mk > 0.52, 1.0, 0.5)), j)
        return j

    def weights(self, name, P, p):
        one = np.ones(len(P), F)
        if name == "hand":
            nm, W = hv.weights(p.L, self.HANDS)
            k = s.step(0.02, -0.30, p.L[:, 0])
            out = {f"{n}.l": W[:, i] * (1 - k) for i, n in enumerate(nm)}
            out["wrist.l"] = k
            return out
        if name in ("eye", "lid"):
            return {name + ".l": one}
        if name in ("ear", "hair", "glasses", "lens", "bun", "pin", "tash", "ring"):
            return {"head": one}
        if name == "brow":                                                                       # both sides are in one piece
            l = P[:, 0] >= 0
            return {"brow.l": one * l, "brow.r": one * ~l}
        L = (P - self.AT) / F(self.H)
        if name == "teeth":
            return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
        if name == "beard":
            j = self.jaw(L)
            return {"jaw": j, "head": 1 - j}
        kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
        mk = np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi
        j = self.jaw(L, np.where(kind > 1.5, r - 0.5, 0), mk)
        n = s.step(-0.36, -0.62, L[:, 2] - 0.22 * np.clip(-L[:, 1] - 0.1, 0, 0.3))                       # the neck bends between the head and the chest
        c = s.step(-0.70, -0.90, L[:, 2])
        return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "neck": n * (1 - c), "chest": n * c}


def nails(L, HANDS):
    e, x, on, tip = np.full(len(L), 9.0, F), np.zeros(len(L), F), np.zeros(len(L), F), np.zeros(len(L), F)
    for nm, J, Up, fat in hv.digits(HANDS):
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


def cloth(k, mat, seed=2, f=8, grain=0.09, rough=0.88):
    """Wool or cotton: soft, darker in its folds, a little worn where it turns."""
    c = k.three(mat, f, 0.07, 0.10, 0.45, 0.66, 0.55, seed, 0.22)
    return c, rough + 0.04 * pt.wander(k.P, 40, 3), np.zeros(len(k.P), F), k.grain(300, grain)


def knitted(c, P, N, mat, a, z, k=0.16, size=0.016):
    """Rows of stitches, each a small V: more felt than seen."""
    x = np.mod(a / size, 1.0)
    v = np.mod(z / size * 0.8 + 0.55 * np.abs(x - 0.5) * 2, 1.0)
    d = np.clip(1 - np.abs(v - 0.5) * 3.4, 0, 1)
    e = np.clip(1 - np.minimum(x, 1 - x) * 7, 0, 1)
    c = pt.over(c, mat[0], k * np.maximum(d, 0.7 * e))
    return c


def swirl(P, middle, pole, many, warp=1.0, twist=0.0, seed=0):
    """A body of hair combed from one pole of the head to the other: how high each lock stands (0 in the line between two,
    1 on its back), and the fine strands on it."""
    v = s.unit(P - A(*middle))
    ax = s.unit(A(*pole))
    e1 = s.unit(np.cross(ax, A(0.31, 0.95, 0.05)))
    e2 = np.cross(ax, e1)
    c = v @ ax
    f = np.arctan2(v @ e2, v @ e1)
    w = f * many / 2 + warp * 2 * (s.noise(P, 5.0, seed) - 0.5) + twist * c
    r = np.abs(np.sin(w))
    fine = 0.5 + 0.5 * np.sin(w * min(7.0, 78.0 / many) + 2.0 * s.noise(P, 9, seed + 2))             # no finer than the dense net can hold
    lift = 0.5 + 0.5 * np.sin(np.floor(w / np.pi) * 2.4 + 3 * c)
    k = s.step(0.985, 0.90, np.abs(c))                                                            # at the crown itself all lines would meet: there they fade
    return 0.72 + (np.sqrt(np.clip(r, 0, 1)) - 0.72) * k, 0.5 + (fine - 0.5) * k, lift, c


def neck_net(neck, rows=((-0.520, -0.625), (-0.580, -0.670), (-0.700, -0.750), (-0.910, -0.880))):
    """The rings of a neck that ends inside a collar: head_v4 draws a longer one."""
    a, out = np.radians(hd.ROUND), []
    for i, (zf, zb) in enumerate(rows):
        z = b.lerp(zf, zb, (1 - np.cos(a)) / 2).astype(F)
        t = (z - neck[0][2]) / (neck[1][2] - neck[0][2])
        y = b.lerp(neck[0][1], neck[1][1], np.clip(t, 0, 1))
        o = np.stack([a * 0, y, z], 1).astype(F)
        p = o + np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F) * 0.22
        if i == 0:                                                                               # under the chin
            fr = np.exp(-(a / 0.75) ** 2)[:, None]
            p = p * (1 - fr) + np.stack([0.17 * np.sin(a), -0.205 + a * 0, z * 0 - 0.500], 1) * fr
        out.append((b.lerp(np.tile(hd.O_HEAD, (hd.C, 1)), o, (0.25, 0.70, 1, 1)[i]).astype(F), p.astype(F)))
    return out


def lie(f, P, N, body, k, lift=0.0):
    """A lock's middle line on the hair's own body: k is how much of that body lies beneath it, point by point."""
    return P + N * (body(P) * np.asarray(k, F) + F(lift))[:, None]


def neck_band(me, top, sec, name, high, tip=0.0, ribs=30, deep=0.0040, cols=11, slump=None):
    """A knitted collar that rises from the edge of the garment's neck to the neck itself. sec, from the inside over the top
    and down outside: (how near the garment's edge and not the neck it lies, how far off that, how near the edge's height and
    not the top's, and off that). high: the top's height behind; tip: how much lower it lies before the throat."""
    sec = np.asarray(sec, F)
    n = len(sec)
    y0 = 0.034
    neck = lambda P: me.HEAD.bone((P - me.AT) / F(me.H)) * F(me.H)                                # noqa: E731
    p, put = top.trunk()
    e = put(p).P[np.isin(np.round(p.at["nk"], 3), (1.0,)) & (p.at["in"] < 0.5)]
    a = np.arctan2(e[:, 0], -(e[:, 1] - y0))
    o = np.argsort(a)
    A_, E_ = a[o], np.stack([np.hypot(e[:, 0], e[:, 1] - y0), e[:, 2]], 1)[o]
    A_ = np.concatenate([-A_[1:2], A_, 2 * np.pi - A_[-2:-1]])                                      # the edge goes on smoothly over the middle
    E_ = np.vstack([E_[1:2], E_, E_[-2:-1]])

    def spot(i, j):
        a = (np.pi * j / (cols - 1)).astype(F)
        w, off, wz, dz = (s.prof(i, np.arange(n), sec[:, k]) for k in range(4))
        er, ez = s.prof(a, A_, E_[:, 0]), s.prof(a, A_, E_[:, 1])
        z = b.lerp(high - tip * (0.5 + 0.5 * np.cos(a)), ez, wz) + dz
        c = np.stack([a * 0, a * 0 + y0, np.minimum(z, high - 0.02 - tip)], 1).astype(F)
        d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
        r = b.lerp(np.minimum(b.reach(neck, c, d, 0.25), 0.105), er, w) + off
        return c, np.stack([r * np.sin(a), y0 - r * np.cos(a), z], 1).astype(F), a
    p = cl.loft(name, lambda i, j: spot(i, j)[:2], n, cols)

    def put(p):
        i, j = p.at["i"], p.at["j"]
        _, P, a = spot(i, j)
        e = 0.05
        up = spot(np.clip(i + e, 0, n - 1), j)[1] - spot(np.clip(i - e, 0, n - 1), j)[1]
        N = s.unit(np.cross(up, np.stack([np.cos(a), np.sin(a), a * 0], 1)))
        out = np.stack([np.sin(a), -np.cos(a), a * 0], 1)
        N = N * np.sign((N * out).sum(1)[(i > n - 4) & (i < n - 1.5)].mean())
        h = deep * np.cos(a * ribs) + (0 if slump is None else slump(i, a))
        p.P = (P + N * np.asarray(h, F)[:, None]).astype(F)
        p.P[:, 0] = np.where((j < 1e-3) | (j > cols - 1.001), 0, np.maximum(p.P[:, 0], 0))
        p.O, p.D = P - N * F(0.03), N.astype(F)
        return p
    return p, put


def fade(L, hz, w):
    """Hair comes out of the skin at its line, it does not begin with a step."""
    az = np.degrees(np.arctan2(np.abs(L[:, 0]), -L[:, 1]))
    return s.step(-0.25 * w, w, L[:, 2] - np.interp(az, *hz)).astype(F)


def sweep(pts, r, around, rows, name, up=(0, 0, 1), relief=None):
    """A round thing along a line, round again however finely it is cut. r: its radius at each point of the line."""
    c = s.curve(np.hstack([np.asarray(pts, F), np.asarray(r, F)[:, None]]), 80)
    T = s.unit(np.gradient(c[:, :3], axis=0))
    E1 = s.unit(np.asarray(up, F) - T * (T @ np.asarray(up, F))[:, None])
    E2 = np.cross(T, E1)
    i, j = np.meshgrid(np.arange(rows + 1), np.arange(around), indexing="ij")
    u, a = (i.ravel() / rows).astype(F), (2 * np.pi * j.ravel() / around).astype(F)
    p = b.Piece(name, np.zeros((len(u), 3)), np.ones((len(u), 3)), b.sheet(rows + 1, around, True), at=dict(u=u, ca=np.cos(a), sa=np.sin(a)))
    p.seams = {(k * around, (k + 1) * around) for k in range(rows)}

    def put(p):
        w = np.linspace(0, 1, 80)
        g = lambda M: np.stack([np.interp(p.at["u"], w, M[:, k]) for k in range(M.shape[1])], 1)      # noqa: E731
        a = np.arctan2(p.at["sa"], p.at["ca"])
        m, e1, e2 = g(c), s.unit(g(E1)), s.unit(g(E2))
        d = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
        r = m[:, 3] + (0 if relief is None else relief(p.at["u"], a))
        p.O, p.D, p.P = m[:, :3].astype(F), d.astype(F), (m[:, :3] + d * r[:, None]).astype(F)
        return p
    return p, put


def bib(body, H, eye):
    """The top of the chest, for what an open collar shows, a little inside the garment; in the head's own measure."""
    at = body.eye_at - A(*eye) * F(H)
    return lambda P: s.smax(s.smax(body.trunk(P * F(H) + at) / F(H) + 0.012, P[:, 1] - 0.02, 0.06), np.abs(P[:, 0]) - 0.31, 0.06)


def growing(f, c, phi, psi, o=(0, 0.05, 0.10)):
    """A line on the head the way hair grows: out from the crown c; phi round it (0 the brow, 180 the nape, his left above 0),
    psi how far from it, both in degrees and one a point. Returns the points on the bone and the way off it."""
    c = s.unit(A(*c))
    e1 = s.unit(A(0, -1, 0) - c * (c @ A(0, -1, 0)))
    e2 = np.cross(c, e1)
    e2 = e2 if e2[0] > 0 else -e2
    a, t = np.radians(np.asarray(phi, F)), np.radians(np.asarray(psi, F))
    d = np.cos(t)[:, None] * c + np.sin(t)[:, None] * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)
    o = np.tile(A(*o), (len(d), 1))
    P = o + d.astype(F) * b.reach(f, o, d.astype(F), 0.9)[:, None]
    return P, s.unit(s.grad(f, P, 0.01))


def grows_to(f, c, phi, hz):
    """How far from the crown the hairline is, that way."""
    psi = np.linspace(20, 165, 60)
    P, _ = growing(f, c, np.full(60, phi), psi)
    az = np.degrees(np.arctan2(np.abs(P[:, 0]), -P[:, 1]))
    out = P[:, 2] < np.interp(az, *hz)
    return float(psi[np.argmax(out)] if out.any() else psi[-1])
