"""Hair, beards and brows in locks: each a tapering shell with a direction, laid from the hairline back, one row lying
over the roots of the next. All the locks of a head share a few strips of the picture; what tells them apart (how deep a
lock lies, how light its tip is) is a colour on their points."""
import numpy as np

import base_v4 as b
import sdf_v3 as s
from sdf_v3 import A, F

SEC = np.radians([-104, -58, -18, 26, 64, 104])


class Locks:
    def __init__(self, name, kinds=3):
        self.name, self.kinds, self.list, self.rng = name, kinds, [], np.random.default_rng(7)

    def add(self, pts, out, wide, thick, rows=6, kind=None, tone=0.0, twist=0.0, point=0.06, root=0.55):
        """pts: the middle line; out: the way off the head at each of them; wide, thick: half width and height in the middle."""
        self.list.append(dict(pts=np.asarray(pts, F), out=np.asarray(out, F), wide=wide, thick=thick, rows=rows, kind=int(self.rng.integers(self.kinds)) if kind is None else kind, tone=tone, twist=twist, point=point, root=root))

    def piece(self):
        """All of them as one mesh; at: which lock, how far along, how far across."""
        ps = []
        for n, k in enumerate(self.list):
            u = np.linspace(0, 1, k["rows"] + 1) ** 0.92
            m = len(SEC)
            U, V = np.repeat(u, m), np.tile(np.arange(m) / (m - 1), len(u))
            p = b.Piece(self.name, np.zeros((len(U), 3)), np.ones((len(U), 3)), b.sheet(len(u), m), at=dict(lock=np.full(len(U), n, F), u=U, v=V))
            p.uv = np.stack([p.at["v"][p.Q], p.at["u"][p.Q]], -1).astype(F)
            ps.append(p)
        r = b.join(ps, self.name)
        return r

    def put(self, p):
        """Where the points of the strips lie, at whatever fineness."""
        P, O = np.zeros((len(p.O), 3), F), np.zeros((len(p.O), 3), F)
        tone = np.zeros(len(P), F)
        kd = np.zeros(len(P), F)
        lk = np.round(p.at["lock"]).astype(int)
        order = np.argsort(lk, kind="stable")
        cut = np.searchsorted(lk[order], np.arange(len(self.list) + 1))
        for n, k in enumerate(self.list):
            i = order[cut[n]:cut[n + 1]]
            u, v = p.at["u"][i], p.at["v"][i]
            c, o = s.curve(k["pts"], 60), s.curve(k["out"], 60)
            t = np.linspace(0, 1, 60)
            at = lambda q, w: np.stack([np.interp(w, t, q[:, j]) for j in range(3)], 1).astype(F)                # noqa: E731,B023
            T = s.unit(np.gradient(c, axis=0))
            m, tt, oo = at(c, u), s.unit(at(T, u)), at(o, u)
            oo = s.unit(oo - tt * (oo * tt).sum(1, keepdims=True))
            sd = np.cross(tt, oo)
            w = np.interp(u, (0, 0.12, 0.45, 0.78, 0.93, 1.0), (k["root"], 0.80, 1.0, 0.80, 0.45, k["point"])) * k["wide"]
            h = np.interp(u, (0, 0.15, 0.5, 0.85, 1.0), (0.45, 0.85, 1.0, 0.66, 0.12)) * k["thick"]
            a = np.interp(v, np.arange(len(SEC)) / (len(SEC) - 1), SEC) + k["twist"] * u
            st = strands(v, u, k["kind"])
            r = 1 + 0.0 * st
            P[i] = m + sd * (np.sin(a) * w * r)[:, None] + oo * (np.cos(a) * h + (st * 0.16 * k["thick"]) * np.clip(np.cos(a) + 0.4, 0, 1))[:, None]
            O[i] = m - oo * k["thick"]
            tone[i], kd[i] = k["tone"], k["kind"]
        p.O, p.D, p.P = O, P - O, P
        p.at["tone"], p.at["kind"] = tone, kd
        return p


def strands(v, u, kind):
    """The section of a lock: a few thick strands beside each other that run together at the tip, and fine ones on them."""
    seed = kind * 13.7
    x = v + 0.030 * np.sin(u * 5.0 + seed) * (1 - u)
    big = np.zeros_like(v)
    ct = [(0.17, 0.10), (0.36, 0.115), (0.53, 0.085), (0.70, 0.11), (0.87, 0.09)]
    big = np.max([np.sqrt(np.clip(1 - ((x - c - 0.015 * np.sin(seed + c * 40)) / w) ** 2, 0, 1)) for c, w in ct], 0)
    fine = np.sin(x * 74 + 2.2 * np.sin(u * 4 + seed) + seed) * 0.5 + np.sin(x * 131 + seed * 2 + 3 * u) * 0.3
    return (big - 0.75) * 0.9 + fine * 0.20


def over(f, az, z, h, O0=0.0):
    """Points on a head by the way round (degrees from the front) and height, h off the skin; and the way off it."""
    a = np.radians(np.asarray(az, F))
    z = np.asarray(z, F)
    o = np.stack([a * 0, a * 0 + O0, z * 0.55 + 0.02], 1).astype(F)
    t = np.stack([0.36 * np.sin(a), O0 - 0.40 * np.cos(a), z], 1)
    d = s.unit(t - o)
    P = o + d * b.reach(f, o, d, 0.9)[:, None]
    N = s.unit(s.grad(f, P, 0.01))
    return P + N * np.asarray(h, F)[:, None], N


def top(f, lat, th, h, c=(0, 0.03, 0.10)):
    """The same over the crown: lat is the side a line keeps to, th goes from the brow (0) over the top (90) and down behind."""
    a, t = np.radians(np.asarray(lat, F)), np.radians(np.asarray(th, F))
    d = np.stack([np.sin(a), -np.cos(a) * np.cos(t), np.cos(a) * np.sin(t)], 1).astype(F)
    o = np.tile(A(*c), (len(d), 1))
    P = o + d * b.reach(f, o, d, 0.9)[:, None]
    N = s.unit(s.grad(f, P, 0.01))
    return P + N * np.asarray(h, F)[:, None], N
