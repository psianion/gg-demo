"""The warlock's boots: tall, close at the calf, a heel, a red edge at the top and two buckled straps."""
import numpy as np

import base_v4 as b
import cloth_v4 as cl
import paint_v4 as pt
import sdf_v3 as s
from gear_v4 import slab
from monk_person_v4 import opened_slab
from sdf_v3 import A, F

FX = 0.139
TOP = 0.735
TURN = s.rot((0, 0, 1), -7)[:2, :2]


def leg(P):
    import warlock_v4 as w
    return w.B.leg(P)


def outline(k):
    """The sole's outline, k from 0 to 1 round it from the heel, outer side first (x from the foot's middle, y)."""
    pts = np.array([(0.000, 0.096), (0.028, 0.086), (0.040, 0.060), (0.037, 0.005), (0.038, -0.060), (0.052, -0.128), (0.056, -0.180), (0.045, -0.236), (0.020, -0.280), (-0.010, -0.294), (-0.036, -0.274), (-0.048, -0.222), (-0.049, -0.162), (-0.040, -0.095), (-0.030, -0.030), (-0.035, 0.040), (-0.027, 0.083)], F)
    c = s.curve(np.vstack([pts[-1:], pts, pts[:2]]), 600)[:, :2]
    i0, i1 = np.argmin(((c[:100] - pts[0]) ** 2).sum(1)), 400 + np.argmin(((c[400:] - pts[0]) ** 2).sum(1))
    c = c[i0:i1 + 1]
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    k = np.asarray(k) % 1.0
    return np.stack([np.interp(k * L[-1], L, c[:, 0]), np.interp(k * L[-1], L, c[:, 1])], -1).astype(F)


_K = outline(np.linspace(0, 1, 200))


def lift(y):
    """She stands a little up on her heel: the height of the ground under the foot."""
    return 0.030 * s.step(-0.115, -0.005, y)


def foot(P):
    q = P.copy()
    q[:, :2] = (P[:, :2] - A(FX, 0.0)) @ TURN
    y = q[:, 1]
    hw = np.interp(-y, -_K[:101][:, 1], _K[:101][:, 0])
    lw = np.interp(-y, -_K[100:][::-1][:, 1], _K[100:][::-1][:, 0])
    up = lift(y)
    top = s.prof(-y, (-0.12, -0.07, 0.0, 0.06, 0.12, 0.18, 0.24, 0.295), (0.120, 0.170, 0.182, 0.138, 0.104, 0.086, 0.074, 0.048))
    c, w = (hw + lw) / 2, np.maximum((hw - lw) / 2, 0.004) * 0.98
    z = q[:, 2] - 0.018 - up
    e = np.sqrt(((q[:, 0] - c) / w) ** 2 + (np.maximum(z, 0) / np.maximum(top - 0.018 - up, 0.01)) ** 2 + 1e-9)
    d = s.smax((e - 1) * np.minimum(w, 0.05) * 0.9, np.maximum(-y - 0.292, y - 0.102), 0.036)
    d = s.smin(d, s.ell(q, (0.0, 0.050, 0.092), (0.040, 0.050, 0.060)), 0.020)                     # the heel's cup
    return np.maximum(d, 0.018 + up - P[:, 2])


def leather(P):
    z = P[:, 2]
    sh = np.maximum(s.smax(leg(P) - 0.019, z - 0.80, 0.01), 0.09 - z)
    return s.smin(sh, foot(b.mirror(P)), 0.050).astype(F)


LINE = np.array([(-0.004, 0.720), (-0.004, 0.690), (-0.006, 0.645), (0.000, 0.600), (0.012, 0.520), (0.020, 0.430), (0.024, 0.335), (0.026, 0.260), (0.026, 0.205), (0.024, 0.160), (0.018, 0.128), (0.006, 0.112), (-0.042, 0.088), (-0.098, 0.066), (-0.150, 0.056), (-0.200, 0.051), (-0.245, 0.047), (-0.272, 0.045)], F)
TILT = np.radians(np.array([0, 0, 0, 0, 0, 0, 0, 0, 2, 10, 26, 44, 72, 84, 90, 90, 90, 90], F))
SAG = [((-0.27, 0.252), (-0.12, 0.230), (0.02, 0.240), (0.16, 0.222)), ((-0.10, 0.202), (0.03, 0.190), (0.17, 0.204)), ((0.05, 0.276), (0.16, 0.264), (0.27, 0.280)), ((-0.20, 0.172), (-0.10, 0.160), (0.0, 0.154), (0.10, 0.162)),
       ((-0.28, 0.655), (-0.17, 0.640), (-0.08, 0.650)), ((0.28, 0.640), (0.17, 0.632), (0.08, 0.645)), ((-0.28, 0.612), (-0.18, 0.604), (-0.10, 0.590)), ((0.28, 0.600), (0.18, 0.598), (0.10, 0.582)), ((-0.10, 0.700), (0.0, 0.690), (0.10, 0.702))]


def boot():
    n, m = 12, len(LINE)
    O, D, u = [], [], []
    for r in range(m):
        y, z = LINE[r]
        x = FX + 0.12 * np.clip(-y, 0, 1) * 0.8 * (z < 0.12)
        f = A(0, -np.cos(TILT[r]), np.sin(TILT[r]))
        for i in range(n):
            a = 2 * np.pi * i / n + np.pi
            O.append((x, y, z)), D.append(np.cos(a) * f + np.sin(a) * A(1, 0, 0)), u.append(r)
    q = b.sheet(m, n, True).tolist()
    O.append((FX + 0.024, -0.262, 0.045)), D.append((0.02, -1, -0.05)), u.append(m)
    e = (m - 1) * n
    q += [[e + i, e + (i + 1) % n, len(O) - 1, len(O) - 1] for i in range(n)]
    p = b.Piece("boot", O, D, q, at=dict(row=np.array(u, F)))
    p.seams = {(r * n, (r + 1) * n) for r in range(m - 1)}

    def put(p):
        b.cast(p, leather, 0.30)
        P = p.P
        al = np.arctan2(P[:, 0] - FX, -(P[:, 1] - 0.015))
        X = np.stack([al * 0.09, P[:, 2]], 1)
        k = s.step(12.5, 9.5, p.at["row"])
        h = sum(cl.drawn(X + A(w * 0.09 * 2 * np.pi, 0), SAG, 0.0140, 0.0072) for w in (-1, 0, 1)) * k
        q = (P[:, :2] - A(FX, 0)) @ TURN
        toe = cl.drawn(np.stack([q[:, 0], q[:, 1]], 1), [((-0.045, -0.120), (0.0, -0.132), (0.050, -0.112)), ((-0.040, -0.146), (0.005, -0.156), (0.050, -0.138))], 0.009, 0.0040) * s.step(0.05, 0.075, P[:, 2])
        p.P = (P + s.unit(p.D) * (h + toe + 0.004 * (s.noise(P, 10, 3) - 0.5))[:, None]).astype(F)
        p.at["al"] = al.astype(F)
        return p
    return p, put


def sole():
    """Thin under the ball, a block under the heel, one piece."""
    n = 18
    k = np.arange(n) / n
    rows = [(0.60, 0.056, 1), (1.070, 0.046, 1), (1.095, 0.026, 1), (1.065, 0.004, 0), (0.60, 0.000, 0)]
    P, at = [], []

    def spot(k, g, z, up):
        c = outline(k)
        mid = np.stack([c[:, 0] * 0 + 0.002, np.clip(c[:, 1], -0.21, 0.05)], 1)
        w = mid + (c - mid) * np.asarray(g)[:, None]
        y = w[:, 1]
        waist = np.exp(-((y + 0.045) / 0.030) ** 2)                                                # the ground does not touch it before the heel
        zz = z + lift(y) * up + (1 - up) * 0.022 * waist
        xy = w @ TURN.T + A(FX, 0.0)
        return np.stack([xy[:, 0], xy[:, 1], zz], 1).astype(F)
    for g, z, up in rows:
        P.append(spot(k, np.full(n, g, F), np.full(n, z, F), np.full(n, up, F)))
        at.append(np.stack([np.full(n, g), np.full(n, z), np.full(n, up)], 1))
    P, at = np.concatenate(P), np.concatenate(at).astype(F)
    q = b.sheet(5, n, True).tolist()
    e = 4 * n
    q += [[e + i, e + i + 1, e + n - i - 1, e + (n - i) % n] for i in range(0, n // 2)]
    p = b.Piece("sole", P * A(1, 1, 0) + A(0, 0, 0.015), P - A(FX, -0.09, 0.015), q)
    p.P = P
    return p, lambda p: p


def ringat(z, n, tilt=0.0, wave=0.0):
    a = 2 * np.pi * np.arange(n) / n
    y = float(np.interp(z, LINE[::-1][:, 1], LINE[::-1][:, 0]))
    o = np.stack([a * 0 + FX, a * 0 + y, z + tilt * -np.cos(a) + wave * np.cos(2 * a)], 1).astype(F)
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
    return o, d, b.reach(leather, o, d, 0.25)


def edge():
    """The red edge: rolled over the leather, and down inside it."""
    n = 14
    sec = ((-0.018, 0.004), (-0.016, 0.0105), (0.000, 0.0130), (0.008, 0.0070), (0.004, -0.0060), (-0.030, -0.0120))
    P, O = [], []
    for dz, h in sec:
        o, d, r = ringat(TOP - 0.012, n, 0.0, 0.004)
        P.append(o + d * (r + h)[:, None] + A(0, 0, dz)), O.append(o)
    P, O = np.concatenate(P).astype(F), np.concatenate(O).astype(F)
    p = b.Piece("bootband", O, P - O, b.sheet(len(sec), n, True))
    p.P = P
    p.seams = {(r * n + 7, (r + 1) * n + 7) for r in range(len(sec) - 1)}
    return p, lambda q: q


def straps():
    ps, kd = [], []
    for z, tl in ((0.300, 0.012), (0.505, -0.010)):
        o, d, r = ringat(z, 12, tl)
        pts = o + d * (r + 0.001)[:, None]
        p = cl.band("strap", pts, d, 0.0145, 0.0072, (0,))
        ps.append(p), kd.append(np.zeros(len(p.O), F))
        i = 2                                                                                      # the buckle, in front to the outside
        n_ = d[i]
        M = np.stack([s.unit(np.cross(A(0, 0, 1), n_)), A(0, 0, 1), n_]).astype(F)
        c = opened_slab(slab(pts[i] + n_ * 0.0085, (0.0150, 0.0190, 0.0045), M, 0.35))
        ps.append(c), kd.append(np.ones(len(c.O), F))
    for p in ps:
        p.at = dict(side=p.at["side"], across=p.at.get("across", np.zeros(len(p.O), F)))
    p = b.join(ps, "strap")
    p.at["kd"] = np.concatenate(kd)
    return p, lambda q: q


def paint(name, k, P, N, at, hide, COAT, BLACK, BRASS):
    n = len(P)
    if name == "sole":
        return k.three(("#0c090e", "#241d2a", "#4a4056"), 14, 0.14), np.full(n, 0.75), np.zeros(n, F), None
    if name == "strap":
        c, rough = hide(k, BLACK, 0.35, 12, 12)
        c = pt.over(c, "#94606e", 0.6 * pt.line(np.abs(at["across"]) - 0.62, 0.10) * pt.dashes(np.arctan2(P[:, 0] - FX, P[:, 1]) / 6.283, 26) * (at["kd"] < 0.5))
        m = at["kd"] > 0.5
        br = k.three(BRASS, 20, 0.10, 0.18, 0.7, 0.8, 0.8, 3)
        q = np.abs(P[:, 2] - np.where(P[:, 2] > 0.4, 0.505, 0.300))
        br = pt.over(br, "#2a1608", 0.8 * s.step(0.0115, 0.0085, q) * (k.N[:, 1] < -0.5))             # the leather seen through it
        return np.where(m[:, None], br, c), np.where(m, 0.33, rough).astype(F), np.where(m, 0.85, 0).astype(F), None
    c, rough = hide(k, COAT, 0.62, 11, 10)
    z, al = P[:, 2], at["al"]
    c = pt.glaze(c, "#5a5064", 0.8 * pt.line((np.abs(al) - np.pi) * 0.09, 0.0024) * (z > 0.06))            # the seam up the back
    c = pt.over(c, "#94606e", 0.55 * pt.line((np.abs(al) - np.pi + 0.10) * 0.09, 0.0014) * pt.dashes(z, 85) * (z > 0.12))
    q = (np.stack([np.abs(P[:, 0]), P[:, 1]], 1) - A(FX, 0)) @ TURN
    c = pt.over(c, "#94606e", 0.6 * pt.line(q[:, 1] + 0.200 - 7.0 * q[:, 0] ** 2, 0.0026) * pt.dashes(q[:, 0], 62) * (z < 0.15))
    c = pt.over(c, "#6f6270", 0.30 * s.step(0.10, 0.02, z) * s.step(0.3, 0.7, s.noise(P, 14, 2)))             # the road's dust
    return c, rough, np.zeros(n, F), k.grain(150, 0.045)
