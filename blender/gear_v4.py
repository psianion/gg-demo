"""Hard and small things shared by the figures: buckles, rods, bars, bands round a body, folds that carry on round a tube."""
import numpy as np

import base_v4 as b
import cloth_v4 as cl
import sdf_v3 as s
from sdf_v3 import A, F


def around(a, x, lines, w, h, r=0.1):
    """Folds drawn on a tube opened flat along its seam: they carry on across it."""
    y = (a - 0.5) * 2 * np.pi * r
    return sum(cl.drawn(np.stack([x, y + k * 2 * np.pi * r], 1), lines, w, h) for k in (-1, 0, 1))


def hoop(form, z, tilt=0.0, n=28, y=0.004):
    """Points and ways out for a band round the waist."""
    a = 2 * np.pi * np.arange(n) / n
    o = np.stack([a * 0, a * 0 + y, z + tilt * -np.cos(a)], 1).astype(F)
    d = np.stack([np.sin(a), -np.cos(a), a * 0], 1).astype(F)
    r = b.reach(form, o, d, 0.4)
    return o + d * r[:, None], d


def frame_(name, w, h, bar, deep, at, R):
    """A buckle: a frame of square bar with its edges taken off."""
    sec = [(-1, 0.0), (-1, 0.7), (-0.62, 1.0), (0.62, 1.0), (1, 0.7), (1, 0.0)]
    cor = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], F)
    P = np.concatenate([np.stack([cor[:, 0] * (w + t * bar), cor[:, 1] * (h + t * bar), np.full(4, z * deep)], 1) for t, z in sec])
    q = b.sheet(len(sec), 4, True)
    p = b.Piece(name, P * A(0.9, 0.9, 0), P * A(0.1, 0.1, 1) + A(0, 0, 1e-4), q)
    p.P = (P @ np.asarray(R, F) + A(*at)).astype(F)
    p.D = (P - P * A(0.8, 0.8, 0)) @ np.asarray(R, F)
    return cl.outward(p)


def rod(name, a, c, ra, rb_, n=6, caps=True, squash=1.0, up=(0, 0, 1)):
    a, c = A(*a), A(*c)
    M = s.frame(c - a, up)
    t = 2 * np.pi * np.arange(n) / n
    rg = lambda o, r: o + (np.cos(t)[:, None] * M[1] + np.sin(t)[:, None] * M[2] * squash) * r                  # noqa: E731
    P = np.concatenate([rg(a, ra), rg(c, rb_)] + ([[a, c]] if caps else []))
    q = b.sheet(2, n, True).tolist()
    if caps:
        q += [[(i + 1) % n, i, 2 * n, 2 * n] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n + 1, 2 * n + 1] for i in range(n)]
    p = b.Piece(name, np.concatenate([np.tile(a, (n, 1)), np.tile(c, (n, 1))] + ([[a, c]] if caps else [])), np.zeros((len(P), 3)), q)
    p.P = P.astype(F)
    p.D = p.P - p.O + (np.array([[0, 0, 0]] * (2 * n) + [list(-M[0])] + [list(M[0])]) if caps else 0)
    return cl.outward(p)


def slab(c, h, ax=None, bev=0.25):
    """A bar with its long edges taken off: c the middle, h the half sizes, ax its axes."""
    sec = np.array([(-1, -1 + bev), (-1 + bev, -1), (1 - bev, -1), (1, -1 + bev), (1, 1 - bev), (1 - bev, 1), (-1 + bev, 1), (-1, 1 - bev)], F)
    P, n = [], len(sec)
    for x in (-1, 1):
        P.append(np.stack([np.full(n, x * h[0]), sec[:, 0] * h[1], sec[:, 1] * h[2]], 1))
    P.append(np.array([(-h[0], 0, 0), (h[0], 0, 0)], F))
    P = np.concatenate(P).astype(F)
    q = b.sheet(2, n, True).tolist() + [[(i + 1) % n, i, 2 * n, 2 * n] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n + 1, 2 * n + 1] for i in range(n)]
    O = P * A(0.8, 0, 0)
    if ax is not None:
        P, O = P @ np.asarray(ax, F), O @ np.asarray(ax, F)
    p = b.Piece("slab", O + A(*c), P - O, q)
    p.P = (P + A(*c)).astype(F)
    return cl.outward(p)
