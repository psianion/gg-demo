"""Clothes: sheets of quads laid over the body (or over the layer under them), with the cloth's own thickness turned in
at every opening, and folds that run from where the cloth is pulled or pressed."""
import numpy as np

import base_v4 as b
import sdf_v3 as s
from sdf_v3 import A, F


# ---------------------------------------------------------------- folds
def pipe(t):
    """The section of a gather: a round top and a narrow valley. t counts the folds."""
    return np.abs(np.cos(np.pi * t)) ** 0.75 - 0.62


def fold(d, w, side=0.0):
    """The section of one fold: a soft ridge with a sharper valley along its foot (on one side when side is not 0)."""
    x = d / w
    return np.exp(-x * x) - 0.42 * np.exp(-((np.abs(x) - 1.55) / 0.55) ** 2)


def drawn(X, lines, wide, high):
    """Folds as lines on a sheet: X the points in the sheet's own flat measure (N, 2); a line is points (x, y), and may
    carry its own width and height: (points, width, height)."""
    out = np.zeros(len(X), F)
    for ln in lines:
        pts, w, h = ln if isinstance(ln, tuple) and len(ln) == 3 and np.ndim(ln[1]) == 0 else (ln, wide, high)
        d, t = b.near(X, pts)
        k = b.taper(t, 0.35, 0.45)
        out = out + h * fold(d, w * (0.55 + 0.45 * k)) * k
    return out


# ---------------------------------------------------------------- a sheet with a thickness
def hemmed(p, border, thick, deep, name=None, inside=None):
    """Turns a sheet's open edges in: the edge itself, as thick as the cloth, then a strip running back inside. border is
    a list of loops or lines of points (in order); closed loops repeat their first point at the end. The new points
    carry `in` (how far through the thickness, 0 to 1) and `back` (how far back inside)."""
    n = len(p.O)
    O, D, q, uv = [p.O], [p.D], [p.Q], [p.uv]
    at = {k: [v] for k, v in p.at.items()}
    at["in"], at["back"] = [np.zeros(n, F)], [np.zeros(n, F)]
    edge = {}
    for f in p.Q:
        for i in range(4):
            if f[i] != f[(i + 1) % 4]:
                edge[(int(f[i]), int(f[(i + 1) % 4]))] = True
    to, more = {}, set()
    for line in border:
        line = [int(i) for i in line]
        closed = line[0] == line[-1]
        pts = line[:-1] if closed else line
        m = len(pts)
        for inn, bk in ((1.0, 0.0), (1.0, 1.0)):
            O.append(p.O[pts]), D.append(p.D[pts])
            for k in p.at:
                at[k].append(p.at[k][pts])
            at["in"].append(np.full(m, inn, F)), at["back"].append(np.full(m, bk, F))
        r1, r2 = n + np.arange(m), n + m + np.arange(m)
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            a, c = pts[i], pts[j]
            fwd = (a, c) in edge
            for u, v in ((pts, r1), (r1, r2)):
                f = [u[j], u[i], v[i], v[j]] if fwd else [u[i], u[j], v[j], v[i]]
                q.append(np.array([f]))
                uv.append(np.zeros((1, 4, 2), F))
        if closed:                                                                                # a tube's seam goes on over its hem
            more = more | {(pts[0], int(r1[0])), (int(r1[0]), int(r2[0]))}
        to[tuple(line)] = (r1, r2)
        n += 2 * m
    r = b.Piece(name or p.name, np.concatenate(O), np.concatenate(D), np.concatenate(q), np.concatenate(uv), {k: np.concatenate(v) for k, v in at.items()})
    r.seams = set(p.seams) | more
    r.thick, r.deep = thick, deep
    return r


def lay(p, form, far=0.6, thick=None):
    """Sends a hemmed sheet out to its form; what is turned in goes back by the cloth's thickness."""
    b.cast(p, form, far)
    if "in" in p.at:
        t = p.thick if thick is None else thick
        p.P = p.P - s.unit(p.D) * (p.at["in"] * t)[:, None]
    return p


def loft(name, f, rows, cols, around=False):
    """A sheet whose points a function gives: f(row, col), both arrays of numbers, returns (O, T): inside spot and target."""
    i, j = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    O, T = f(i.ravel(), j.ravel())
    p = b.Piece(name, O, T - O, b.sheet(rows, cols, around), at=dict(i=i.ravel(), j=j.ravel()))
    return p


def ring(line, frame, u, around, name="tube", caps=(None, None), more=None):
    """A sleeve or a leg: rings along a line; returns the piece and its two open edges. The seam runs where angle 0 is."""
    p = b.tube(name, line, frame, u, around)
    n = len(p.O) // len(u)
    first, last = list(range(n)) + [0], [(len(u) - 1) * n + i for i in range(n)] + [(len(u) - 1) * n]
    return p, first, last


def pathway(pts):
    """A smooth line and the two ways across it, for ring(): pts (x, y, z); the first way across is as near +z as it can be
    (for an upright line: the front, -y)."""
    p = np.asarray(pts, np.float64)
    c = s.curve(p, 240).astype(np.float64)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    L /= L[-1]
    t = s.unit(np.gradient(c, axis=0))
    up = np.array([0, 0, 1.0]) if abs(t[:, 2]).mean() < 0.7 else np.array([0, -1.0, 0])
    e1 = up - t * (t @ up)[:, None]
    e1 = s.unit(e1)
    e2 = np.cross(t, e1)
    pick = lambda v: (lambda u: np.stack([np.interp(u, L, v[:, k]) for k in range(3)], 1).astype(F))                 # noqa: E731
    f, g, h = pick(c), pick(e1), pick(e2)
    return f, (lambda u: np.stack([s.unit(g(u)), s.unit(h(u))], 1))


def outward(p):
    """Every sheet faces the way its points are sent."""
    n = b.normals(p.P, p.Q)
    if float(((n * s.unit(p.D)).sum(1)).mean()) < 0:
        b.turned(p)
    return p


def band(name, pts, ups, half, thick, rows=(-1, 0, 1), closed=True, round_=0.25):
    """A strap: a flat band along a line, `ups` pointing off the body, its edges as thick as the leather. Section goes
    round: out over the face, down the far edge, back under."""
    pts, ups = np.asarray(pts, F), s.unit(np.asarray(ups, F))
    n = len(pts)
    t = s.unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if closed else s.unit(np.gradient(pts, axis=0))
    sd = s.unit(np.cross(t, ups))
    sec = [(-1, 0.0), (-1, 1 - round_)] + [(r * 0.93, 1.0) for r in rows] + [(1, 1 - round_), (1, 0.0)]
    P = np.concatenate([pts + sd * (a * half) + ups * (h * thick) for a, h in sec])
    q = b.sheet(len(sec), n, closed)
    p = b.Piece(name, P, np.tile(ups, (len(sec), 1)), q, at=dict(across=np.repeat([a for a, _ in sec], n), h=np.repeat([h for _, h in sec], n)))
    p.P = P.astype(F)
    m = np.concatenate([pts] * len(sec))
    p.O = m.astype(F)
    p.D = (P - m + 1e-6).astype(F)
    return outward(p)


def trousers(form, waist, leg, crotch, axis, m=10, name="breeches"):
    """Half a pair: rings round the hips, then one leg's. waist, leg: heights from the top down; crotch: its height;
    axis(z): the leg's middle (x, y)."""
    O, T, lg = [], [], []
    a = np.linspace(0, np.pi, m + 1)
    for k, z in enumerate(waist):
        for i in range(m + 1):
            O.append((0.02 * np.sin(a[i]), 0.0, z)), T.append((0.3 * np.sin(a[i]), -0.25 * np.cos(a[i]), z - 0.02 * abs(np.cos(a[i])) * (k == len(waist) - 1))), lg.append(0)
    n0 = len(waist)
    q = b.sheet(n0, m + 1).tolist()
    top = [(n0 - 1) * (m + 1) + i for i in range(m + 1)]
    cr = []
    for y in (0.085, 0.0, -0.085):
        O.append((0, y * 0.5, crotch + 0.07)), T.append((0, y, crotch)), lg.append(0.35), cr.append(len(O) - 1)
    loop = top + cr
    n = len(loop)
    x0, y0 = axis(leg[0])
    P0 = np.array([T[i] for i in loop])
    ang = np.unwrap(np.arctan2(P0[:, 0] - x0, -(P0[:, 1] - y0)))
    even = ang[0] + 2 * np.pi * np.arange(n) / n
    prev = loop
    for r, z in enumerate(leg):
        k = min(1.0, 0.55 + 0.25 * r)
        g = ang * (1 - k) + even * k
        x, y = axis(z)
        row = []
        for i in range(n):
            O.append((x, y, z)), T.append((x + 0.1 * np.sin(g[i]), y - 0.1 * np.cos(g[i]), z)), lg.append(1), row.append(len(O) - 1)
        q += [[prev[i], prev[(i + 1) % n], row[(i + 1) % n], row[i]] for i in range(n)]
        prev = row
    O, T = np.array(O, F), np.array(T, F)
    p = b.Piece(name, O, T - O, q, at=dict(leg=np.array(lg, F)))
    f, seam = n0 * (m + 1) + 3, m + 2
    p.seams = {(f + i * n + seam, f + (i + 1) * n + seam) for i in range(len(leg) - 1)} | {tuple(sorted((loop[seam], f + seam)))}
    half = lambda P: np.maximum(form(P), -P[:, 0] - 0.004)                                       # noqa: E731

    def put(p):
        b.cast(p, half, 0.45)
        p.P[:, 0] = np.maximum(p.P[:, 0], 0)
        return p
    return p, put, prev
