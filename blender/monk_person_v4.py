"""What the monk and the warlock share: a head with its ears, eyes and teeth, a hand that goes on into its forearm, the
paint of skin, and the weights of a body. Everything that makes them two people comes in from their own scripts."""
import numpy as np

import base_v4 as b
import body_v4 as bd
import cloth_v4 as cl
import hair_v4 as hr
import hand_v3 as hv
import hand_v4 as hn
import head_v4 as hd
import paint_v4 as pt
import sdf_v3 as s
from sdf_v3 import A, F

deg = np.radians


class Body(bd.Human):
    """The shared body on a rig whose arms and hips stand a little closer."""

    def __init__(self, sh, el, wr, leg, **kw):
        super().__init__(**kw)
        self.SH, self.EL, self.WR, self.lx = sh, el, wr, leg

    def leg(self, P):
        Q = b.mirror(P)
        Q[:, 0] += 0.141 - self.lx
        return bd.Human.leg(self, Q)


class Person:
    def __init__(self, HEAD, H, AT, HANDS, WRIST, HAND, body, skin, warm, lips, nail, eye, grown, hairs, elf, blood=1.0, palm=("#eebda0", 0.4), lash="#1a0d0a", scalp=0.35, deep=0.32):
        self.HEAD, self.H, self.AT, self.HANDS, self.WRIST, self.HAND, self.B = HEAD, H, AT, HANDS, WRIST, HAND, body
        self.skin, self.warm, self.lipc, self.nail, self.eyec, self.grown, self.hairs, self.elf = skin, warm, lips, nail, eye, grown, hairs, elf
        self.blood, self.palmc, self.lash, self.scalp, self.deep = blood, palm, lash, scalp, deep

    def world(self, P):
        return P * F(self.H) + self.AT

    def moved(self, p):
        p.P = self.world(p.P)
        return p

    # ---------------------------------------------------------------- the head
    def head(self):
        H = self.HEAD
        p = H.net()

        def put(p):
            H.place(p)
            sc, bd_ = self.grown(p.P)
            kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
            n = b.normals(p.P, p.Q)
            n = n * np.sign((n * p.D).sum(1).mean())
            p.P = (p.P + n * (sc * 0.012 + bd_ * 0.004)[:, None]).astype(F)
            p.at["mr"], p.at["er"] = np.where(kind > 1.5, r, 0).astype(F), np.where((kind > 0.9) & (kind < 1.1), r, 0).astype(F)
            p.L = p.P
            p.P = self.world(p.P)
            return p
        return p, put

    def ear(self):
        """A person's ear whose upper half is drawn out into a point: up, out and back."""
        e = self.elf
        p = hd.ear(self.HEAD, n=22, tall=e["tall"], out=e.get("out", 30), lean=e.get("lean", 14))
        set_ = p.set
        c = A(*self.HEAD.M["ear"])
        way = s.unit(A(*e["way"]))
        up = s.unit(A(0.10, 0.22, 1.0))
        g = np.radians(e.get("out", 30))
        fore = s.unit(A(np.sin(g), np.cos(g), 0))                                                  # across the ear, front to back

        def put(p):
            set_(p)
            q = p.P - c
            t = np.clip((q @ up) / (0.5 * e["tall"]), -1, 1.05)
            k = np.clip((t + 0.10) / 1.10, 0, 1)
            x = q @ fore
            m = 0.012 * F(1) + 0.02 * k                                                            # the middle it narrows to
            q = q + fore * ((m - x) * 0.95 * k ** e.get("narrow", 3.4) - 0.0 * x)[:, None]
            q = q + way * (e["long"] * k ** e.get("draw", 1.35))[:, None] + A(0, 0, 1) * (e.get("bow", 0.02) * k ** 4)[:, None]
            p.at["up"] = k.astype(F)
            p.P, p.D = self.world((q + c).astype(F)), np.tile(A(0.6, 0, 0), (len(p.P), 1))
            return p
        return p, put

    def lid(self):
        """head_v4's upper lid, its upper rows laid by turning its own edge up about the level axis it blinks on: so, shut, it is
        as wide at the top as at the edge and covers the inner corner too. One row more than there, to reach under the brow."""
        p, h = hd.lid(self.HEAD), self.HEAD
        n = 13
        q = np.linspace(-0.03, 1.03, n)
        u, v = h.slit(np.clip(q, 0, 1) / 2, 0.0)
        e = h.look(u * 1.03 + np.where(q < 0, -3, 0) + np.where(q > 1, 3, 0), v, np.ones(n, F)) - h.c

        def up(g, rho):
            g = deg(g)
            return (h.c + np.stack([e[:, 0], e[:, 1] * np.cos(g) + e[:, 2] * np.sin(g), e[:, 2] * np.cos(g) - e[:, 1] * np.sin(g)], 1) * rho).astype(F)
        P = p.P.reshape(-1, n, 3).copy()
        for r, g, rho, w in ((3, 7, 1.070, 0.5), (4, 22, 1.066, 1), (5, 40, 1.062, 1), (6, 57, 1.052, 1)):
            P[r] = b.lerp(P[r], up(g, rho), F(w))
        P = np.concatenate([P.reshape(-1, 3), up(74, 1.040)]).astype(F)
        new = dict(row=np.full(n, 7.0), q=q, side=np.ones(n))
        r = b.Piece("lid", np.tile(h.c, (len(P), 1)), P - h.c, np.concatenate([p.Q, p.Q[-(n - 1):] + n]), at={a: np.concatenate([w, new[a]]) for a, w in p.at.items()})
        r.P = P
        return r, self.moved

    def eye(self):
        def put(p):
            p.P = self.HEAD.c + s.unit(p.P - self.HEAD.c) * self.HEAD.r
            return self.moved(p)
        return hd.ball(self.HEAD), put

    def teeth(self):
        """Two rows on their gums, and the tongue: they show when the jaw drops."""
        H = self.HEAD
        ps = []
        w = H.mo["w"] * 0.75
        for up in (True, False):
            a = np.linspace(-1, 1, 9)
            x = w * np.sin(a * 1.25) / np.sin(1.25)
            y = np.interp(np.abs(x), H.mx, H.my) + 0.034 + 0.03 * a ** 2
            z = H.mo["z"] + (-0.013 if up else -0.012)
            sg = 1 if up else -1
            P = np.concatenate([np.stack([x, y + dy, z + sg * dz + 0 * x], 1) for dy, dz in ((0.012, 0.0), (0.0, 0.0), (-0.002, 0.030), (0.010, 0.045))]).astype(F)
            p = b.Piece("teeth", P + A(0, 0.05, 0), np.tile(A(0, -1, 0), (len(P), 1)), b.sheet(4, 9), at=dict(row=np.repeat(np.arange(4.0), 9), a=np.tile(a, 4), low=np.full(36, float(not up), F)))
            p.P = P
            ps.append(cl.outward(p))
        a = np.linspace(-1, 1, 5)
        y0 = float(np.interp(0, H.mx, H.my)) + 0.10
        P = np.array([(w * 0.6 * u * (1 - 0.25 * v), y0 + 0.05 * v ** 2 + 0.16 * (1 - v), H.mo["z"] - 0.018 - 0.012 * u * u + 0.004 * v) for v in (0.0, 0.5, 1.0) for u in a], F)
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

    # ---------------------------------------------------------------- the hand and the forearm, one skin
    def hand(self, arm_to, rows=6, worn=None):
        """arm_to: where up the arm it ends (the rig's x). worn(L, P, digit): how far a glove stands off, if there is one."""
        H = self.HANDS
        p, put0 = hn.hand(H)
        n0, J = len(p.O), hv.bones(H)
        half = lambda P: s.least(hv.field(P, dict(H, claw=False)))                                 # noqa: E731
        up_ = lambda P: self.B.arm(P * F(self.HAND) + self.WRIST) / F(self.HAND)                   # noqa: E731

        def both(P):                                                                               # the one passes over into the other along the wrist
            w = s.step(-0.12, -0.56, P[:, 0])
            return (half(P) * (1 - w) + up_(P) * w).astype(F)
        far_x = (arm_to - self.WRIST[0]) / self.HAND
        a20 = deg(-72 + 18 * np.arange(20))
        O, D, q, extra = [p.O], [p.D], p.Q.tolist(), []
        idx = n0
        first = list(range(20))
        d0 = s.unit(p.D[:20] * A(0, 1, 1))
        e20 = np.stack([a20 * 0, np.sin(a20), np.cos(a20)], 1)
        zc = lambda x: 0.0                                                                         # noqa: E731
        O.append(np.stack([np.full(20, -0.47), a20 * 0, a20 * 0], 1)), D.append(s.unit(d0 * 0.5 + e20 * 0.5))
        r1 = list(range(idx, idx + 20))
        idx += 20
        q += [[first[(i + 1) % 20], first[i], r1[i], r1[(i + 1) % 20]] for i in range(20)]
        seams = set(p.seams) | {(first[i], r1[i]) for i in (9, 19)}
        at_ = lambda x: (x - self.WRIST[0]) / self.HAND                                             # noqa: E731
        el = self.B.EL                                                                             # three rings close together at the elbow, where a raised arm is wrung
        xs = [-0.66] + [at_(v) for v in np.linspace(at_(0) * 0 + self.WRIST[0] - 0.66 * self.HAND, el + 0.034, rows)[1:]] + [at_(el), at_(el - 0.034)] + ([at_(b.lerp(el - 0.034, arm_to, 0.5))] if el - 0.034 - arm_to > 0.05 else []) + [far_x]
        e10 = e20[1::2]
        prev, k = r1, 0
        for x in xs:
            O.append(np.stack([np.full(10, x), np.zeros(10), np.zeros(10)], 1)), D.append(e10)
            r = list(range(idx, idx + 10))
            idx += 10
            if k == 0:                                                                             # twenty round the wrist become ten up the arm
                for j in range(10):
                    a0, a1, a2 = prev[2 * j + 1], prev[(2 * j + 2) % 20], prev[(2 * j + 3) % 20]
                    q.append([a1, a0, r[j], r[j]]), q.append([a2, a1, r[j], r[(j + 1) % 10]])
                seams |= {(prev[9], r[4]), (prev[19], r[9])}
            else:
                q += [[prev[(j + 1) % 10], prev[j], r[j], r[(j + 1) % 10]] for j in range(10)]
                seams |= {(prev[4], r[4]), (prev[9], r[9])}
            prev, k = r, k + 1
        O, D = np.concatenate(O).astype(F), np.concatenate(D).astype(F)
        m = len(O) - n0
        at = {key: np.concatenate([v, np.full((m,) + v.shape[1:], {"finger": -1, "far": 0.9, "side": 1}.get(key, 0), F)]) for key, v in p.at.items()}
        at["arm"] = np.concatenate([np.zeros(n0, F), np.ones(m, F)])
        at["arm"][:20] = 0.001
        r = b.Piece("hand", O, D, q, at=at)
        r.seams = {tuple(sorted(e)) for e in seams}
        r.P = np.concatenate([p.P, O[n0:] + s.unit(D[n0:]) * b.reach(both, O[n0:], D[n0:], 0.9)[:, None]]).astype(F)

        def put(p):
            arm = p.at["arm"] > 0
            keep = p.P[arm].copy()
            p.P[arm] = p.P[arm] * A(0, 1, 1) + A(-0.35, 0, 0)
            put0(p)
            t, i = J["thumb"][0], J["index"][0]                                                    # the skin of the thumb's fork lies in one sheet: evened out by itself
            web = b.lerp(t[1], i[0], 0.45)
            fork = np.clip(1.25 - s.norm((p.P - web) * A(1, 1, 0.8)) / 0.20, 0, 1) * (p.at["arm"] <= 0)
            p.P = smoothed(p.P, p.Q, fork, 25 * int(round(len(p.O) / 900 + 1)))
            p.P[arm] = b.press(keep, both, 0.004, 6, 0.08)
            p.L = p.P.copy()
            if worn is not None:
                N = b.normals(p.P, p.Q)
                N = N * np.sign((N * (p.P - p.O)).sum(1).mean())
                p.at["worn"], out = worn(p.L, p.L * F(self.HAND) + self.WRIST)
                on = p.at["worn"] * (p.at["finger"] > -0.5)
                p.P = smoothed(p.P, p.Q, on.astype(F), 3 * int(round(len(p.O) / 900 + 1)))            # leather bridges the skin's creases
                N = b.normals(p.P, p.Q)
                N = N * np.sign((N * (p.P - p.O)).sum(1).mean())
                p.P = (p.P + N * out[:, None]).astype(F)
            p.P = (p.P * F(self.HAND) + self.WRIST).astype(F)
            return p
        return r, put

    # ---------------------------------------------------------------- brows
    def brows(self, rows):
        L = hr.Locks("brow", 1)
        f = self.HEAD.bone
        for sg in (-1, 1):
            for x0, x1, z0, z1, w, h in rows:
                x = np.linspace(x0, x1, 4)
                z = b.lerp(z0, z1, np.linspace(0, 1, 4)) + 0.004 * np.sin(np.linspace(0, np.pi, 4))
                y = hd.front(f, np.stack([x, z], 1))
                P = np.stack([x * sg, y - 0.002, z], 1).astype(F)
                L.add(P, s.unit(s.grad(f, P, 0.008)), w, h, 3, tone=0.0, root=0.7)
        return L

    def tufts(self, make):
        def f():
            L = make()
            p = L.piece()

            def put(p):
                L.put(p)
                p.O, p.P = self.world(p.O), self.world(p.P)
                return p
            return p, put
        return f

    # ---------------------------------------------------------------- paint
    def paint_eye(self, P, at):
        g = s.unit(P - self.world(self.HEAD.c) * (A(-1, 1, 1) if at["sd"][0] < 0 else 1)) @ self.HEAD.T.T
        c = pt.iris(dict(gaze=at["gaze"], ex=g[:, 0], ez=g[:, 2]), self.eyec)
        return c, np.full(len(P), 0.10), np.zeros(len(P)), None

    def paint_skin(self, name, k, at):
        P, n = k.P, len(k.P)
        SK, W, bl = self.skin, self.warm, self.blood
        c = pt.skin(k, SK, W, deep=self.deep if name in ("head", "lid") else 0.5)
        rough = 0.55 + 0.05 * pt.wander(P, 30, 2)
        if name == "ear":
            c = pt.over(c, W, 0.22 * bl * s.step(0.35, 0.95, at["t"]) + 0.20 * bl * at["up"])
            c = pt.over(c, SK[0], 0.40 * np.clip(1 - k.ao, 0, 1))
            c = pt.over(c, SK[2], 0.30 * k.edge)
        if name == "lid":
            c = pt.lid(k, at, SK, W, self.lash)
        if name == "head":
            c, rough = self.face(k, c, rough, at)
        return c, rough

    def face(self, k, c, rough, at):
        HEAD, SK, W, bl = self.HEAD, self.skin, self.warm, self.blood
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        X = np.abs(L[:, 0])
        n = len(L)
        ex, ey, ez = HEAD.c
        tip = A(*HEAD.M["tip"][0])
        c = pt.over(c, W, 0.40 * bl * k.spot(tip + A(0, -0.02, 0), (0.055, 0.07, 0.045)))
        c = pt.over(c, SK[2], 0.40 * k.spot((0, tip[1] + 0.02, -0.070), (0.014, 0.09, 0.075)))
        c = pt.over(c, W, 0.34 * bl * k.spot((0.190, -0.275, -0.120), (0.085, 0.13, 0.062)))
        c = pt.over(c, SK[2], 0.30 * k.spot((0, -0.36, 0.19), (0.17, 0.12, 0.070)))
        c = pt.over(c, SK[2], 0.22 * k.spot((0, HEAD.M["chin"][0][1] - 0.05, HEAD.M["chin"][0][2]), (0.045, 0.06, 0.035)))
        c = pt.over(c, SK[2], 0.24 * k.spot((0.225, -0.225, -0.075), (0.070, 0.09, 0.030)))              # the cheekbone's top
        c = pt.over(c, pt.mix(pt.hexa(SK[1]), pt.hexa(SK[2]), F(0.45)), 0.70 * k.spot((ex + 0.004, -0.35, ez - 0.062), (0.090, 0.12, 0.034), 3))          # no shadow under the eye: it reads as tired
        c = pt.over(c, SK[0], 0.15 * k.spot((ex + 0.004, -0.35, ez + 0.052), (0.085, 0.08, 0.026)))
        c = pt.over(c, SK[1], 0.40 * k.spot((0, tip[1] + 0.05, HEAD.M["nose_z"] - 0.022), (0.060, 0.09, 0.024)))          # no moustache of shadow under the nose
        _, red = HEAD.lips(L)
        y = np.interp(X, HEAD.mx, HEAD.my)
        lip = s.step(-0.004, 0.004, red) * (L[:, 1] < y + 0.035) * (X < HEAD.mo["w"] * 1.03)
        low = L[:, 2] < HEAD.zm(X)
        c = pt.over(c, self.lipc[0], 0.70 * lip)
        c = pt.over(c, self.lipc[1], 0.55 * lip * low * np.clip(k.N[:, 2] * 1.4 - 0.1, 0, 1))
        rough = rough - 0.17 * lip
        gap = b.ridge(L[:, 2] - HEAD.zm(X), 0.0050) * s.step(1.10, 0.98, X / HEAD.mo["w"]) * (L[:, 1] < y + 0.05)
        c = pt.over(c, self.lipc[2], 0.80 * gap)
        c = pt.over(c, "#6a231f", s.step(3.0, 3.8, at["mr"]))
        c = pt.over(c, "#3c0f10", s.step(4.6, 5.6, at["mr"]))
        rim = at["er"]
        c = pt.over(c, self.lipc[0], 0.55 * s.step(2.2, 3.0, rim) * (L[:, 2] < 0.004))
        c = pt.over(c, self.lash, 0.45 * b.ridge(rim - 2.0, 0.28) * (L[:, 2] < 0.004))
        nos = s.ell(np.stack([X, L[:, 1], L[:, 2]], 1), HEAD.M["hole"][0], A(*HEAD.M["hole"][1]) * 1.05, s.rot((0, 0, 1), 16) @ s.rot((1, 0, 0), -14))
        c = pt.over(c, self.lipc[2], 0.85 * s.step(0.0015, -0.003, nos))
        sc, bd_ = self.grown(L)
        st = np.clip(0.5 + 0.5 * hr.strands(np.mod(np.arctan2(L[:, 0], -L[:, 1]) * 5.0, 1.0), L[:, 2] * 3, 1), 0, 1)
        fur = pt.mix(pt.hexa(self.hairs[0]), pt.hexa(self.hairs[1]), self.scalp + 0.60 * st)
        t = np.clip(np.maximum(sc, bd_ * 0.80), 0, 1)
        c = pt.mix(c, fur, t)
        rough = rough + (0.60 - rough) * t
        return c, rough

    def paint_teeth(self, k, at):
        r, a = at["row"], at["a"]
        n = len(r)
        c = np.zeros((n, 3), F) + pt.hexa("#f0e4cc")
        c = pt.over(c, "#b98d68", 0.55 * s.step(0.40, 0.5, np.abs(np.mod(a * 4.0, 1.0) - 0.5)))
        c = pt.over(c, "#b8605a", s.step(1.55, 1.95, r))
        c = pt.over(c, "#c65f5a", (r > 5) * 1.0)
        return c * (0.35 + 0.65 * k.ao[:, None]), np.full(n, 0.25), np.zeros(n), None

    def paint_hair(self, name, at, k, tones, root=0.16):
        d, m, l = (pt.hexa(x) for x in self.hairs)
        u, v, kd = at["u"], at["v"], at["kind"]
        st = np.clip(0.55 + 0.55 * hr.strands(v, u, kd) + 0.25 * k.mid, 0, 1)
        tone = np.array(tones, F)[np.clip(np.round(kd).astype(int), 0, len(tones) - 1)]
        t = np.clip(st * 0.72 + tone + 0.18 * s.step(0.25, 0.75, u) - root * s.step(0.22, 0.0, u) + 0.12 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)), 0, 1)
        c = np.where((t < 0.5)[:, None], pt.mix(d, m, t * 2), pt.mix(m, l, t * 2 - 1))
        return c, 0.48 - 0.10 * st, np.zeros(len(u)), None

    def palm(self, k, c, rough, at):
        """Knuckles and tips warmer, the palm paler, nails set in their beds."""
        L = np.stack([at["L0"], at["L1"], at["L2"]], 1)
        f = s.parts(lambda P: np.stack([v for v in (lambda d: (d["_knuckle"], d["_crease"]))(hv.field(P, self.HANDS))], 1), L)
        # the palm's side: where the skin faces down, not merely where it lies low
        pale = s.step(0.10, -0.45, k.N[:, 2]) * s.step(-0.40, -0.05, L[:, 0])
        c = pt.over(c, self.palmc[0], self.palmc[1] * pale * (0.55 + 0.45 * k.ao))
        c = pt.over(c, self.warm, 0.18 * self.blood * f[:, 0] * (1 - pale))
        c = pt.glaze(c, self.palmc[2], 0.40 * f[:, 1])
        kk, tip = self.nails(L)
        c = pt.over(c, self.warm, 0.18 * self.blood * tip * (1 - 0.6 * pale))
        c = pt.glaze(c, self.palmc[2], 0.55 * b.ridge(kk[0] - 1.05, 0.09) * kk[2])
        pl = s.step(1.02, 0.95, kk[0]) * kk[2]
        q = np.zeros_like(c) + pt.hexa(self.nail[0])
        q = pt.over(q, self.nail[1], 0.9 * s.step(0.70, 0.80, kk[1]))
        q = pt.over(q, self.nail[1], 0.35 * s.step(-0.60, -0.85, kk[1]))
        return pt.mix(c, q, pl), rough - 0.24 * pl

    def nails(self, L):
        e, x, on, tip = np.full(len(L), 9.0, F), np.zeros(len(L), F), np.zeros(len(L), F), np.zeros(len(L), F)
        for nm, J, U, fat in hv.digits(self.HANDS):
            u, r = s.unit(J[3] - J[2]), fat[3]
            q = L - J[3]
            a = q @ u / r / 0.98 + 0.05
            c = q @ np.cross(U[2], u) / r / (0.86 if nm == "thumb" else 0.78)
            d = (np.abs(a) ** 3 + np.abs(c) ** 3 + 1e-9) ** (1 / 3)
            t = s.step(0.10, 0.32, q @ U[2] / r) * (s.norm(q) < 2.4 * r)
            k = (t > 0) & (d < e)
            e, x, on = np.where(k, d, e), np.where(k, a, x), np.where(k, t, on)
            tip = np.maximum(tip, np.exp(-(s.norm(q) / (1.7 * r)) ** 2))
        return (e, x, on), tip

    # ---------------------------------------------------------------- weights
    def torso(self, P, soft=0.079):
        """A garment on the trunk and the arms: the shoulder rounds over as the arm comes down."""
        B = self.B
        ax, z, l = np.abs(P[:, 0]), P[:, 2], P[:, 0] >= 0
        top = s.step(1.70, 1.84, z)                                                                # over the shoulder it goes over slowly, so the cloth rounds
        a = np.maximum(s.step(B.SH + 0.047, B.SH + 0.137, ax) * (1 - top), s.step(B.SH - 0.098 - 0.045 * top, B.SH + 0.047 + 0.070 * top, ax) * s.step(1.60, 1.74, z))
        e = s.step(B.EL - soft, B.EL + soft, ax)
        h, c = s.step(1.16, 1.33, z), s.step(1.42, 1.64, z)
        t = 1 - a
        out = {"hips": t * (1 - h), "spine": t * h * (1 - c), "chest": t * h * c}
        for x, k in (("l", l), ("r", ~l)):
            out["upperarm." + x], out["lowerarm." + x] = a * (1 - e) * k, a * e * k
        return out

    def legs(self, P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        a = s.step(1.115, 0.960, z - 0.25 * np.clip(np.abs(x) - 0.14, 0, 0.1))
        n = s.step(0.725, 0.565, z)
        d = z - 0.55 * np.clip(-y - 0.02, 0, 0.12)
        f = s.step(0.205, 0.095, d)
        t = s.step(-0.105, -0.165, y) * f
        out = {"hips": 1 - a}
        l = s.step(-0.035, 0.035, x)
        for q, k in (("l", l), ("r", 1 - l)):
            out["upperleg." + q], out["lowerleg." + q], out["foot." + q], out["toes." + q] = a * (1 - n) * k, a * n * (1 - f) * k, a * n * f * (1 - t) * k, a * n * f * t * k
        return out

    def jaw(self, L, mr=None, mk=None):
        H = self.HEAD
        x, y, z = np.abs(L[:, 0]), L[:, 1], L[:, 2]
        w0 = H.mo["w"]
        zl = np.where(x < w0, H.zm(x), np.interp(y, (-0.30, 0.02), (H.zm(A(w0))[0], -0.150)))
        w = np.where(x < w0 * 1.05, 0.010, 0.045)
        j = s.step(0.4, -1.0, (z - zl) / w) * s.step(0.09, -0.09, y)
        j = j * s.step(-0.66, -0.50, z - 0.25 * np.clip(y + 0.25, 0, 1))
        if mr is not None:
            j = np.where(mr > 0.5, np.where(mk < 0.48, 0.0, np.where(mk > 0.52, 1.0, 0.5)), j)
        return j

    def weights(self, name, P, p):
        """Those of the head, the eyes and the hands; None for what is worn."""
        one = np.ones(len(P), F)
        if name == "hand":
            nm, W = hv.weights(p.L, self.HANDS)
            k = s.step(-0.02, -0.26, p.L[:, 0])
            u = s.step(self.B.EL + 0.032, self.B.EL - 0.032, P[:, 0])
            c = s.step(self.B.SH + 0.09, self.B.SH - 0.05, P[:, 0])
            out = {f"{n}.l": W[:, i] * (1 - k) for i, n in enumerate(nm)}
            out["lowerarm.l"], out["upperarm.l"], out["chest"] = k * (1 - u), k * u * (1 - c), k * u * c
            return out
        if name in ("eye", "lid"):
            return {name + ".l": one}
        L = (P - self.AT) / F(self.H)
        if name == "teeth":
            return {"jaw": p.at["low"], "head": 1 - p.at["low"]}
        if name == "head":
            kind, r = p.at["ring"][:, 0], p.at["ring"][:, 1]
            mk = np.abs(np.arctan2(p.at["k"][:, 1], p.at["k"][:, 0])) / np.pi
            j = self.jaw(L, np.where(kind > 1.5, r - 0.5, 0), mk)
            n = s.step(-0.52, -0.84, L[:, 2])
            return {"jaw": j * (1 - n), "head": (1 - j) * (1 - n), "chest": n}
        return None

    # ---------------------------------------------------------------- the layout
    def density(self, name, p):
        """Where the picture's room goes: the face first, the scalp and what a collar hides last."""
        if name == "hand":
            return np.where(p.at["arm"] > 0.5, 0.55, 1.0).astype(F)
        if name != "head":
            return None
        L = p.L
        sc, _ = self.grown(L)
        w = np.where(sc > 0.6, 0.30, 1.0)
        w = w * (1 - 0.45 * s.step(-0.46, -0.74, L[:, 2])) * (1 - 0.25 * s.step(-0.05, 0.12, L[:, 1]))
        return np.where(p.at["ring"][:, 0] > 1.5, w * np.where(p.at["ring"][:, 1] > 3.5, 0.5, 1.25), w).astype(F)

    def cut(self, name, p):
        if name != "head":
            return set()
        sc, _ = self.grown(p.L)
        return b.between(p.Q, sc[p.Q].min(1) > 0.6)


BONES = ["hips", "spine", "chest", "head", "jaw"] + [f"{n}.{x}" for x in "lr" for n in ("eye", "lid", "upperarm", "lowerarm", "wrist", "hand", "upperleg", "lowerleg", "foot", "toes")] + [f"{f}.{k}.{x}" for x in "lr" for f in ("index", "middle", "ring", "little", "thumb") for k in (1, 2, 3)]


def smoothed(P, Q, k, n):
    """Points evened out among their neighbours, each as far as its k says."""
    a = np.concatenate([Q[:, i] for i in range(4)] + [Q[:, (i + 1) % 4] for i in range(4)])
    c = np.concatenate([Q[:, (i + 1) % 4] for i in range(4)] + [Q[:, i] for i in range(4)])
    on = k[a] > 0
    on &= a != c
    a, c = a[on], c[on]
    cnt = np.bincount(a, minlength=len(P)).clip(1).astype(F)[:, None]
    w = (0.6 * k)[:, None]
    for _ in range(min(n, 400)):
        m = np.stack([np.bincount(a, P[c, i], len(P)) for i in range(3)], 1) / cnt
        P = np.where(w > 0, P + w * (m - P), P).astype(F)
    return P


def solid(name, P, q, seams=(), mid=None, **at):
    """A piece whose points are given outright."""
    P = np.asarray(P, F)
    c = P.mean(0) if mid is None else np.asarray(mid, F)
    p = b.Piece(name, np.broadcast_to(c, P.shape).copy(), P - c, q, at={k: np.asarray(v, F) for k, v in at.items()})
    p.P = P.copy()
    p.seams = {tuple(sorted(e)) for e in seams}
    return p


def opened_slab(p):
    """A bar (gear_v4.slab) with the edges it is laid out along: round both ends, and one of its corners."""
    p.seams = {tuple(sorted((k + i, k + (i + 1) % 8))) for k in (0, 8) for i in range(8)} | {(0, 8)}
    return p


def lathe(name, line, r, n=8, squash=1.0, up=(0, 0, 1), caps=(True, True), bend=33):
    """Rings along a line of points: r the radius at each. at: u along (0 to 1 by point), ca, sa round."""
    c = np.asarray(line, F)
    r = np.asarray(r, F)
    t = s.unit(np.gradient(c, axis=0))
    P, O = [], []
    a = 2 * np.pi * np.arange(n) / n
    for i in range(len(c)):
        M = s.frame(t[i], up)
        P.append(c[i] + (np.cos(a)[:, None] * M[1] * squash + np.sin(a)[:, None] * M[2]) * r[i]), O.append(np.tile(c[i], (n, 1)))
    P, O = np.concatenate(P), np.concatenate(O)
    q = b.sheet(len(c), n, True).tolist()
    u = np.repeat(np.linspace(0, 1, len(c)), n)
    ca, sa = np.tile(np.cos(a), len(c)), np.tile(np.sin(a), len(c))
    m = len(c) * n
    if caps[0]:
        P, O, u = np.vstack([P, c[:1]]), np.vstack([O, c[:1] + t[0] * 0.01]), np.append(u, 0)
        q += [[(i + 1) % n, i, m, m] for i in range(n)]
        m += 1
    if caps[1]:
        e = (len(c) - 1) * n
        P, O, u = np.vstack([P, c[-1:]]), np.vstack([O, c[-1:] - t[-1] * 0.01]), np.append(u, 1)
        q += [[e + i, e + (i + 1) % n, m, m] for i in range(n)]
    ca, sa = np.append(ca, np.zeros(len(P) - len(ca))), np.append(sa, np.zeros(len(P) - len(sa)))
    p = b.Piece(name, O, P - O, q, at=dict(u=u.astype(F), ca=ca, sa=sa))
    p.P = P.astype(F)
    p.seams = {(i * n, (i + 1) * n) for i in range(len(c) - 1)}
    return cl.outward(p)
