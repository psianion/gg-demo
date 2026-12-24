"""The ground's painted atlas: every surface of the floor laid down stroke by stroke, as the figures' maps are.

    sh out/v4/py ground_atlas_v5.py                    all of it, into out/v5/ground/ (ground__color.webp, ground__normal.webp, atlas.json)
    sh out/v4/py ground_atlas_v5.py grass0 rock        only these, for a look (out/v5/ground/look_<name>.png)

Nothing here is a noise with a threshold. A surface is a ground tone, broad soft dabs over it, then strokes that follow its form: blades
out of the middle of their clump, grain and seams along a stone's bedding, moss in pads. Each stroke also raises or lowers the
surface a little, and the normal map is read off that.

The colours are painted a step lighter than they are meant to be seen: the floor's own vertex colours lie over them as a tint
(floor_v5.py divides by the region's mean, which atlas.json holds), and a tint can only darken. Painted at twice the size, then let down.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "v5", "ground")
SIZE = 1536
PPM = 488.0                                                       # texels a metre of floor: a tile is 372 across
F = np.float32
# where each surface lies: x, y, width, height of what may be used, in texels from the top left; six more round each are painted on
REGIONS = {
    "grass0": (6, 6, 372, 372), "grass1": (390, 6, 372, 372), "grass2": (6, 390, 372, 372), "grass3": (390, 390, 372, 372),
    "stone": (774, 6, 756, 756),
    "block0": (6, 774, 372, 164), "block1": (390, 774, 372, 164), "block2": (6, 950, 372, 164), "block3": (390, 950, 372, 164),
    "sod": (6, 1126, 756, 220), "edge": (6, 1358, 756, 36), "bark": (6, 1406, 756, 36), "lap": (6, 1454, 756, 36), "blade": (6, 1502, 756, 28),
    "rock": (774, 774, 756, 468), "earth": (774, 1254, 468, 276), "moss": (1254, 1254, 276, 276),
}
PAD = 6


def hexa(h):
    if not isinstance(h, str):
        return np.asarray(h, F)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Sheet:
    """A surface being painted, at twice its size, with its margin. h is how high the paint stands."""

    def __init__(self, w, h, ground, seed):
        self.m = PAD * 2
        self.w, self.t = w * 2, h * 2
        self.c = np.zeros((self.t + 2 * self.m, self.w + 2 * self.m, 3), F) + hexa(ground)
        self.h = np.zeros(self.c.shape[:2], F)
        self.r = np.random.default_rng(seed)

    def box(self, x0, y0, x1, y1):
        H, W = self.h.shape
        x0, x1 = max(0, int(math.floor(x0)) + self.m), min(W, int(math.ceil(x1)) + self.m + 1)
        y0, y1 = max(0, int(math.floor(y0)) + self.m), min(H, int(math.ceil(y1)) + self.m + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        s = (slice(y0, y1), slice(x0, x1))
        return s, np.arange(x0, x1, dtype=F)[None, :] - self.m, np.arange(y0, y1, dtype=F)[:, None] - self.m

    def stroke(self, pts, wide, cols, a=1.0, soft=1.0, lit=0.0, up=0.0, dry=0.0, chisel=False):
        """A brush drawn along pts. wide: half its width at each point; cols: its colours from end to end; lit: how much lighter its left
        side is than its right; up: how high it stands; dry: how much the hair of the brush shows along it;
        chisel: laid with the brush's corner, crisp along its left side and dying away toward its right."""
        P = np.asarray(pts, F)
        wide = np.broadcast_to(np.asarray(wide, F), len(P))
        e = float(wide.max()) + soft + 1
        b = self.box(P[:, 0].min() - e, P[:, 1].min() - e, P[:, 0].max() + e, P[:, 1].max() + e)
        if b is None:
            return
        s, X, Y = b
        best = None
        n = len(P) - 1
        for i in range(n):
            d = P[i + 1] - P[i]
            L = float(d @ d) + 1e-6
            f = np.clip(((X - P[i, 0]) * d[0] + (Y - P[i, 1]) * d[1]) / L, 0, 1)
            ox, oy = X - P[i, 0] - f * d[0], Y - P[i, 1] - f * d[1]
            q = np.sqrt(ox * ox + oy * oy) - (wide[i] + (wide[i + 1] - wide[i]) * f)
            side = (d[0] * oy - d[1] * ox) / math.sqrt(L)
            if best is None:
                best, t, S, W = q, (i + f) / n, side, wide[i] + (wide[i + 1] - wide[i]) * f
            else:
                k = q < best
                best, t, S, W = np.where(k, q, best), np.where(k, (i + f) / n, t), np.where(k, side, S), np.where(k, wide[i] + (wide[i + 1] - wide[i]) * f, W)
        k = step(soft, -soft, best) * a
        across = np.clip(S / np.maximum(W, 0.5), -1, 1)
        if chisel:
            k = k * np.clip((1 + across) / 2, 0, 1) ** 1.15
        if dry:
            f = float(self.r.uniform(0, 9))
            k = k * (1 - dry * (0.5 + 0.5 * np.sin(across * 5.3 + f + 1.5 * np.sin(t * 5 + f)) * np.sin(across * 11.7 + 2 * f)))
        cols = np.stack([hexa(c) if isinstance(c, str) else np.asarray(c, F) for c in (cols if isinstance(cols, (list, tuple)) else [cols])])
        if len(cols) == 1:
            C = np.broadcast_to(cols[0], (*k.shape, 3))
        else:
            x = t * (len(cols) - 1)
            i = np.minimum(x.astype(int), len(cols) - 2)
            g = (x - i)[..., None]
            C = cols[i] * (1 - g) + cols[i + 1] * g
        if lit:
            C = C * (1 - lit * across)[..., None]
        self.c[s] += (C - self.c[s]) * k[..., None]
        if up:
            self.h[s] += (up * (1 - 0.55 * across ** 2) - self.h[s] * 0.35 * (up > 0)) * k

    def dab(self, x, y, rx, ry, turn, col, a=1.0, hard=0.5, up=0.0, wob=0.16, lit=0.0):
        """One touch of a loaded brush: an oval, its outline a little unsure. lit: light toward its upper end."""
        e = max(rx, ry) * (1 + wob) + 2
        b = self.box(x - e, y - e, x + e, y + e)
        if b is None:
            return
        s, X, Y = b
        c, n = math.cos(turn), math.sin(turn)
        u, v = ((X - x) * c + (Y - y) * n) / rx, (-(X - x) * n + (Y - y) * c) / ry
        g = np.arctan2(v, u)
        p = self.r.uniform(0, 6.28, 3)
        d = np.sqrt(u * u + v * v) / (1 + wob * (0.55 * np.sin(2 * g + p[0]) + 0.35 * np.sin(3 * g + p[1]) + 0.25 * np.sin(5 * g + p[2])))
        k = step(1.0, hard, d) * a
        C = hexa(col) if isinstance(col, str) else np.asarray(col, F)
        if lit:
            C = C * (1 - lit * np.clip((Y - y) / max(rx, ry), -1, 1))[..., None]
        self.c[s] += (C - self.c[s]) * k[..., None]
        if up:
            self.h[s] += up * k

    def glaze(self, k, col):
        """A thin wash of one colour over all of it, as strong as k (an array of the sheet's size)."""
        self.c *= 1 - np.clip(k, 0, 1)[..., None] * (1 - hexa(col))

    def grid(self):
        H, W = self.h.shape
        return np.arange(W, dtype=F)[None, :] - self.m, np.arange(H, dtype=F)[:, None] - self.m

    def done(self):
        return half(self.c), half(self.h[..., None])[..., 0]


def half(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def blur(a, n):
    """Three box passes, near enough a soft brush's fall."""
    for _ in range(3):
        for ax in (0, 1):
            p = [(0, 0)] * a.ndim
            p[ax] = (n + 1, n)
            c = np.cumsum(np.pad(a, p, mode="edge"), ax, dtype=np.float64)
            hi = np.take(c, range(2 * n + 1, c.shape[ax]), ax)
            lo = np.take(c, range(0, c.shape[ax] - 2 * n - 1), ax)
            a = ((hi - lo) / (2 * n + 1)).astype(F)
    return a


def mix(a, b, t):
    a, b = (hexa(x) if isinstance(x, str) else np.asarray(x, F) for x in (a, b))
    return a * (1 - t) + b * t


def spread(r, n, w, h, gap, tries=30):
    """Places that keep their distance from each other."""
    out = []
    for _ in range(n * tries):
        p = np.array((r.uniform(0, w), r.uniform(0, h)))
        if all(np.hypot(*(p - q)) > gap for q in out):
            out.append(p)
            if len(out) == n:
                break
    return out


# ---------------------------------------------------------------- grass
def blade(s, x, y, way, L, w, cols, bend, a=1.0, shadow=0.30, up=0.5):
    """One blade from its root: bends as it goes, thickest a third of the way up, ends in a point, throws a little shade."""
    n = 5
    t = np.linspace(0, 1, n)
    ang = way + bend * t
    q = np.cumsum(np.stack([np.cos(ang), np.sin(ang)], 1) * L / (n - 1), 0)
    q = np.concatenate([[(0, 0)], q[:-1]]) + (x, y)
    W = w * np.array((0.65, 1.0, 0.95, 0.62, 0.10))
    if shadow:
        s.stroke(q + (1.4, 2.6), W * 1.25 + 0.6, "#31481f", shadow, 2.2)
    s.stroke(q, W, cols, a, 0.9, lit=0.10, up=up)


GREENS = (("#6d8c3c", "#94b04e", "#c3d272"), ("#648a42", "#87aa54", "#b4cb78"), ("#768c3c", "#9dae4e", "#c8d07a"), ("#5c8444", "#7aa055", "#a4c078"))


def grass(v):
    s = Sheet(372, 372, "#5c7a37", 40 + v)
    r, W = s.r, s.w
    clumps, gap, dry, reach = ((24, 120, 0.05, 1.0), (30, 104, 0.02, 0.78), (22, 122, 0.20, 0.92), (18, 142, 0.07, 1.18))[v]
    for _ in range(46):                                           # what shows between the blades: broad, soft, dark and mid
        s.dab(*r.uniform(-20, W + 20, 2), r.uniform(50, 130), r.uniform(40, 90), r.uniform(0, 3.1), ("#4c6a30", "#6b8a3e", "#587a3c", "#74873a")[r.integers(4)], 0.42, 0.1)
    if v == 2:                                                    # the dry one lets a little earth through
        for x, y in ((250, 470), (520, 210)):
            for _ in range(9):
                s.dab(x + r.normal(0, 34), y + r.normal(0, 24), r.uniform(16, 44), r.uniform(10, 26), r.uniform(-0.4, 0.4), ("#8a7347", "#9b8453", "#766038")[r.integers(3)], 0.6, 0.35)
    X, Y = s.grid()
    edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, W - Y))
    wave = 5 * np.sin(X * 0.031 + v) + 4 * np.sin(Y * 0.043 + 2 * v) + 3 * np.sin((X + Y) * 0.09)
    s.glaze(0.42 * step(40, -6, edge + wave), "#667a50")              # the tile's edge lies lower: shade, no line
    heads = spread(r, clumps, W, W, gap)
    tone = [(GREENS[r.choice(4, p=((0.45, 0.3, 0.1, 0.15), (0.2, 0.4, 0.05, 0.35), (0.3, 0.1, 0.5, 0.1), (0.35, 0.35, 0.15, 0.15))[v])], r.uniform(0.90, 1.10)) for _ in heads]

    def lay(n, spreadness, L0, L1, w0, w1, ramp, a, shadow, up, keep=1.0):
        q = []
        for _ in range(n):
            if r.random() < 0.40:                                 # the ground between the clumps, and the tile's edges, have blades of their own
                x, y = r.uniform(0, W, 2)
                if r.random() < 0.5:
                    k = r.uniform(-10, 24)
                    x, y = ((x, k), (x, W - k), (k, y), (W - k, y))[r.integers(4)]
                i = int(np.argmin([np.hypot(*((x, y) - q)) for q in heads]))
                off = np.array((x, y)) - heads[i]
            else:
                i = int(r.integers(len(heads)))
                off = r.normal(0, spreadness * gap, 2)
                x, y = heads[i] + off
            m = -12 if keep >= 1 else 4
            if not (m < x < W - m and m < y < W - m):
                continue
            q.append((y + r.normal(0, 26), i, x, y, off))
        for _, i, x, y, off in sorted(q, key=lambda k: k[0]):      # from the far side of the tile to the near one, as a painter would
            (d, m, l), k = tone[i]
            way = math.atan2(off[1], off[0]) + r.normal(0, 0.55)
            L = r.uniform(L0, L1) * reach
            # near the edge a blade may lap over it, but only by its tip
            ex, ey = x + math.cos(way) * L, y + math.sin(way) * L
            out = max(-ex, ex - W, -ey, ey - W, -40) - 8
            if out > 0:
                L = max(16, L - out * r.uniform(0.75, 1.35))
            cols = [np.clip(hexa(c) * k * r.uniform(0.94, 1.06), 0, 1) for c in ramp(d, m, l)]
            if r.random() < dry:
                cols = [mix(c, "#cdc074", 0.42) for c in cols]
            blade(s, x, y, way, L, r.uniform(w0, w1), cols, r.normal(0, 0.55), a, shadow, up)
    lay(1250, 0.50, 46, 96, 3.2, 5.2, lambda d, m, l: (mix(d, "#3f5a28", 0.45), d, mix(d, m, 0.6)), 0.92, 0.22, 0.35)
    lay(1080, 0.42, 42, 90, 2.5, 4.2, lambda d, m, l: (d, m, mix(m, l, 0.4)), 0.95, 0.30, 0.55)
    lay(620, 0.33, 38, 80, 2.1, 3.5, lambda d, m, l: (mix(d, m, 0.4), m, l), 0.95, 0.30, 0.8, 0.9)
    lay(150, 0.26, 34, 62, 1.8, 2.8, lambda d, m, l: (m, l, mix(l, "#eef0b4", 0.45)), 0.90, 0.22, 1.0, 0.9)
    # clover in small companies, and a few flowers no bigger than a fingernail
    for _ in range((1, 4, 0, 2)[v]):
        cx, cy = r.uniform(110, W - 110, 2)
        for _ in range(int(r.integers(9, 17))):
            x, y = cx + r.normal(0, 34), cy + r.normal(0, 26)
            t, z = r.uniform(0, 6.28), r.uniform(5.0, 7.6)
            col = mix("#5f9450", "#8cba6c", r.uniform(0, 1))
            s.dab(x + 1, y + 3, z * 1.9, z * 1.7, 0, "#33502a", 0.45, 0.3)
            for k in range(3):
                g = t + k * 2.094
                s.dab(x + math.cos(g) * z * 0.85, y + math.sin(g) * z * 0.85, z * 0.86, z * 0.74, g, col * r.uniform(0.94, 1.08), 1, 0.75, 0.3)
                s.dab(x + math.cos(g) * z * 0.95, y + math.sin(g) * z * 0.95, z * 0.34, z * 0.24, g + 1.57, mix(col, "#dfeac0", 0.5), 0.6, 0.3)
    for col, eye, n in ((("#f4f0e0", "#e2b63e", 5), ("#efe9dc", "#d9a838", 4), ("#ecd35a", "#c08a2a", 5), ("#cfc2ea", "#efe0a0", 7))[v],):
        hx, hy = r.uniform(130, W - 130, 2)
        for _ in range(n):
            x, y = hx + r.normal(0, 90), hy + r.normal(0, 70)
            if not (40 < x < W - 40 and 40 < y < W - 40):
                continue
            z, t = r.uniform(3.4, 5.0), r.uniform(0, 6)
            s.dab(x + 1, y + 3, z * 1.7, z * 1.6, 0, "#33502a", 0.45, 0.2)
            for k in range(5):
                g = t + k * 1.2566
                s.dab(x + math.cos(g) * z * 0.85, y + math.sin(g) * z * 0.85, z * 0.75, z * 0.55, g, hexa(col) * r.uniform(0.92, 1.0), 1, 0.7, 0.2)
            s.dab(x, y, z * 0.5, z * 0.5, 0, eye, 1, 0.6)
    return s


# ---------------------------------------------------------------- stone
def crack(s, x, y, way, L, w, dark, light, r, forks=1):
    """A hairline: it wanders, thins out, and one lip of it catches the light."""
    n = max(4, int(L / 26))
    p, a = [np.array((x, y), F)], way
    for _ in range(n):
        a += r.normal(0, 0.42)
        a += (way - a) * 0.25
        p.append(p[-1] + np.array((math.cos(a), math.sin(a))) * L / n)
    p = np.array(p)
    t = np.linspace(0, 1, n + 1)
    W = w * (1 - t) ** 0.6 + 0.35
    s.stroke(p + (1.5, 2.2), W * 1.1 + 0.8, light, 0.40, 1.8)
    s.stroke(p, W, dark, 0.66, 1.0, up=-1.3)
    for _ in range(forks):
        i = int(r.integers(1, n))
        crack(s, *p[i], way + r.choice((-1, 1)) * r.uniform(0.5, 1.0), L * r.uniform(0.25, 0.5), w * 0.6, dark, light, r, 0)


def pits(s, r, n, W, H, dark, light, z0=1.6, z1=8.0):
    """Small hollows, most of them tiny, in companies; the lower lip of each is lit."""
    heads = [r.uniform(0, 1, 2) * (W, H) for _ in range(max(2, n // 9))]
    for _ in range(n):
        x, y = heads[int(r.integers(len(heads)))] + r.normal(0, 46, 2)
        z = z0 + (z1 - z0) * r.random() ** 3.2
        s.dab(x + z * 0.15, y + z * 0.45, z * 1.35, z * 0.95, 0.2, light, 0.50, 0.3)
        s.dab(x, y, z * 1.15, z * 0.8, 0.2, dark, 0.72, 0.45, -1.2)


def planes(s, r, n, W, H, tilt, light, dark, z0, z1, a=0.5):
    """Where the stone has flaked: flat facets of tone, one side of each crisp, the other lost in the stone; the light ones face up, and
    here and there a crisp side has caught an edge of light."""
    for i in range(n):
        x, y, L = r.uniform(0, W), r.uniform(0, H), z0 + (z1 - z0) * r.random() ** 1.6
        w = L * r.uniform(0.10, 0.24)
        t = tilt + r.normal(0, 0.24) + (math.pi if r.random() < 0.5 else 0)
        d = np.array((math.cos(t), math.sin(t)), F)
        m = np.array((-d[1], d[0]))
        kink = r.normal(0, 0.07) * L
        p = np.array([(x, y) + d * L * (k - 0.5) + m * o for k, o in ((0, 0), (0.3, kink), (0.38, kink * 1.2), (0.75, kink * 0.3), (1, 0))])
        up = m[1] < 0                                             # which way its crisp side looks
        s.stroke(p, w * np.array((0.35, 0.9, 1.0, 0.8, 0.25)), light if up else dark, a * r.uniform(0.6, 1), 1.2, up=0.5 if up else -0.5, dry=0.25, chisel=True)
        if r.random() < 0.4:
            q = p + m * (w * np.array((0.35, 0.9, 1.0, 0.8, 0.25)))[:, None]
            s.stroke(q[1:4], (0.6, 1.8, 0.5), mix(light, "#fffaf0", 0.25), a * 0.8, 1.5)


def lichen(s, r, x, y, z, cols):
    """A pale crust: loose companies of small flat touches."""
    for _ in range(int(z * 1.5)):
        px, py = r.normal(0, z * 0.5, 2)
        k = 1.8 + 6.5 * r.random() ** 2.2
        s.dab(x + px, y + py * 0.7, k * 1.4, k, r.uniform(0, 3), cols[int(r.integers(len(cols)))], r.uniform(0.22, 0.5), 0.35, 0.15, 0.3)


def brushed(s, r, n, W, H, cols, tilt, L0, L1, w0, w1, a, dry=0.45, soft=0.5):
    """Broad strokes one over the other along the grain: the body of a stone's colour."""
    for _ in range(n):
        x, y, L, w = r.uniform(-40, W + 40), r.uniform(-20, H + 20), r.uniform(L0, L1), r.uniform(w0, w1)
        t = tilt + r.normal(0, 0.16)
        c, d = math.cos(t), math.sin(t)
        bow = r.normal(0, 0.10) * L
        p = [(x + c * L * k - d * bow * math.sin(k * 3.14), y + d * L * k + c * bow * math.sin(k * 3.14)) for k in (-0.5, -0.17, 0.17, 0.5)]
        s.stroke(p, w * np.array((0.55, 1, 0.95, 0.4)), cols[int(r.integers(len(cols)))], a * r.uniform(0.6, 1.0), w * soft, dry=dry)


def stone():
    """One great worn slab, a tile and a half each way of it: every paving stone is cut out of it somewhere, turned as it comes."""
    s = Sheet(756, 756, "#c9c0ae", 61)
    r, W = s.r, s.w
    tilt = 0.30
    brushed(s, r, 200, W, W, ("#d9cfbb", "#bfb8aa", "#d0c4ab", "#b9b3a7", "#c8c2b6", "#ddd6c6"), tilt, 160, 430, 34, 88, 0.42)
    # the four corners of it have each their own nature
    for _ in range(26):                                           # damp: olive and cool, in hollows
        x, y = np.array((1130, 370)) + r.normal(0, 1, 2) * (170, 150)
        s.dab(x, y, r.uniform(50, 130), r.uniform(34, 80), tilt + r.normal(0, 0.3), ("#9a9c86", "#8f9a86", "#a9a288")[r.integers(3)], 0.36, 0.05, -0.5)
    for _ in range(20):                                           # warmer, where iron has bled
        x, y = np.array((380, 1120)) + r.normal(0, 1, 2) * (190, 170)
        s.dab(x, y, r.uniform(50, 140), r.uniform(30, 70), tilt + r.normal(0, 0.3), ("#d6b487", "#cfae82", "#dcc29a")[r.integers(3)], 0.32, 0.05)
    for _ in range(9):                                            # and worn hollows here and there, dark on the upper side, light on the lower
        x, y, z = r.uniform(60, W - 60), r.uniform(60, W - 60), r.uniform(40, 86)
        s.dab(x + 4, y + z * 0.22, z * 1.25, z * 0.72, tilt, "#e2dac8", 0.34, 0.25)
        s.dab(x, y, z * 1.1, z * 0.56, tilt, "#a69f8f", 0.40, 0.15, -0.9)
    brushed(s, r, 420, W, W, ("#e4dcca", "#aaa294", "#d6ccb8", "#b1a797"), tilt, 60, 210, 2.0, 6.0, 0.34, 0.3, 0.7)      # the grain
    planes(s, r, 210, W, W, tilt, "#efe7d5", "#9a9080", 50, 330, 0.58)
    planes(s, r, 80, W, W, tilt + 1.35, "#e9e1d0", "#9c9283", 40, 200, 0.46)
    pits(s, r, 250, W, W, "#857c6e", "#e6decd")
    for x, y, t, L in ((130, 250, 0.6, 330), (1420, 830, 2.6, 380), (300, 1400, -0.6, 300), (900, 700, 0.9, 210)):
        crack(s, x, y, t, L, 2.7, "#6f665a", "#ebe3d2", r, 2)
    for x, y, z in ((300, 260, 40), (356, 330, 24), (1240, 1180, 46), (1160, 1240, 26), (700, 1230, 30), (820, 420, 22), (1420, 220, 32), (120, 860, 30), (600, 560, 18), (1010, 980, 24)):
        lichen(s, r, x, y, z, ("#dcdcbc", "#cfd2a4", "#e8e3cc", "#d7c48c"))
    for x, y in ((520, 120), (1300, 560), (180, 640), (860, 1100), (1400, 1400)):         # moss where a hollow holds water
        pads(s, r, x, y, 26, 24, 0.72)
    return s


def pads(s, r, x, y, n, sp, size=1.0):
    """Moss: round pads, dark under, lit on top, each made of small touches."""
    for _ in range(n):
        px, py, z = x + r.normal(0, sp), y + r.normal(0, sp * 0.7), r.uniform(6, 13) * size
        c = mix("#6d7d42", "#8d9a56", r.random())
        s.dab(px + 1, py + z * 0.35, z * 1.15, z * 0.95, 0, "#535f36", 0.5, 0.2)
        s.dab(px, py, z * r.uniform(0.9, 1.5), z * 0.78, r.normal(0, 0.5), c, 0.9, 0.35, 0.9, 0.3, 0.12)
        for _ in range(7):
            g, d = r.uniform(3.3, 6.1), z * r.uniform(0.1, 0.62)
            s.dab(px + math.cos(g) * d, py + math.sin(g) * d * 0.8, z * 0.24, z * 0.18, r.uniform(0, 3), mix(c, "#c3c786", r.uniform(0.3, 0.6)), 0.8, 0.4, 0.2)


def block(v):
    """The face of one dressed stone of the old wall: worn pale round its edge, corners knocked, damp drawn down it, moss on its head."""
    s = Sheet(372, 164, ("#cdbf9f", "#c3b89f", "#d2c19b", "#bfb7a4")[v], 80 + v)
    r, W, H = s.r, s.w, s.t
    brushed(s, r, 70, W, H, ("#d9cbab", "#b9ad94", "#cbbb98", "#c4baa6", "#ddd0b4"), 0.02, 120, 360, 20, 50, 0.45)
    X, Y = s.grid()
    for _ in range(5):                                            # damp drawn down from the joint above
        x = r.uniform(30, W - 30)
        L = r.uniform(0.4, 1.0) * H
        s.stroke([(x, -10), (x + r.normal(0, 6), L * 0.5), (x + r.normal(0, 10), L)], (r.uniform(12, 30), r.uniform(9, 20), 2), "#94896e", 0.34, 14, dry=0.4)
    s.dab(W * r.uniform(0.3, 0.7), H * 0.62, W * 0.30, H * 0.20, 0.05, "#aa9d82", 0.35, 0.1, -0.7)
    brushed(s, r, 110, W, H, ("#e6d9ba", "#a3977d", "#d8caa9", "#ac9f86"), 0.02, 50, 180, 1.8, 5.0, 0.36, 0.3, 0.7)
    planes(s, r, 44, W, H, 0.05, "#ebdfc2", "#9c9078", 50, 260, 0.52)
    planes(s, r, 14, W, H, 1.2, "#e6dabd", "#9f937b", 40, 130, 0.42)
    pits(s, r, 34, W, H, "#7c705a", "#e9ddc0")
    # its worn edge: short strokes along each side, broken here and there, lighter above than below
    for side in range(4):
        L = (W, H)[side % 2]
        x = -8
        while x < L:
            n = r.uniform(22, 80)
            if r.random() < 0.66:
                a, d = r.uniform(3, 15), r.normal(0, 3.0)
                p = [(x, a + d), (x + n * 0.5, a + r.normal(0, 2)), (x + n, a - d)]
                p = [[(u, w), (W - w, u), (u, H - w), (w, u)][side] for u, w in p]
                s.stroke(p, np.array((1.8, 4.6, 1.5)) * r.uniform(0.8, 1.3), ("#f2e7cd", "#dacca9", "#b8a98a", "#eadcbb")[side], r.uniform(0.3, 0.6), 4.0, up=0.6)
            x += n * r.uniform(0.7, 1.05)
    e = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y))
    s.glaze(0.42 * step(4, -5, e + 2.5 * np.sin(X * 0.07 + v) + 2 * np.sin(Y * 0.11)), "#7a6c55")
    for k in range(int(r.integers(1, 3))):                        # a knocked corner
        x, y = W * (k ^ (v & 1)), H * (v >> 1 & 1)
        s.dab(x, y, r.uniform(26, 46), r.uniform(18, 30), 0.5, "#a59878", 0.75, 0.75, -1.0)
        s.dab(x + (12 if x == 0 else -12), y + (10 if y == 0 else -10), 30, 5, 0.8 if (x == 0) == (y != 0) else -0.8, "#f0e4c8", 0.5, 0.4)
    if v in (1, 2):
        crack(s, W * 0.62, 0, 1.4 + 0.3 * v, H * 0.9, 2.4, "#6a5e4b", "#eee2c6", r, 1)
    lichen(s, r, W * r.uniform(0.2, 0.8), H * r.uniform(0.3, 0.7), 22, ("#d9dab4", "#e8e2c6", "#cfc07f"))
    if v in (0, 3):
        for x in (W * 0.22, W * 0.70)[: 1 + (v == 3)]:
            pads(s, r, x, 6, 14, 30, 0.95)
    return s


def rock():
    """The living rock: broken faces every way across each other, a few ledges among them, split by old joints."""
    s = Sheet(756, 468, "#bca585", 91)
    r, W, H = s.r, s.w, s.t
    tones = ("#cbb492", "#aa9477", "#c4a988", "#b7a695", "#d3bd9c", "#a99c8d")
    for tilt in (0.45, -0.5, 1.2):                                # laid criss-cross: strokes all one way would be planks
        brushed(s, r, 70, W, H, tones, tilt, 90, 260, 30, 74, 0.45)
    for tilt, n in ((0.25, 60), (-0.45, 60), (1.15, 55), (-1.2, 45)):
        planes(s, r, n, W, H, tilt, "#dcc6a2", "#907c64", 110, 380, 0.55)
    for x, y in ((180, 150), (760, 110), (1240, 250), (420, 420), (980, 520), (200, 700), (1330, 720), (700, 800)):       # ledges: short, tipped, each with its shade
        L, dip = r.uniform(150, 300), r.normal(0, 0.22)
        q = np.array([(x + L * (k - 0.5), y + dip * L * (k - 0.5) + r.normal(0, 7)) for k in (0, 0.3, 0.6, 1)], F)
        w = np.array((0.2, 1, 0.8, 0.2)) * r.uniform(0.8, 1.3)
        s.stroke(q[::-1] + (0, 24), w * 25, "#86705a", 0.42, 3.0, dry=0.2, chisel=True)
        s.stroke(q - (0, 4), w * 7, "#e3d0ae", 0.34, 5.0, up=0.8)
    for tilt in (0.6, -0.7):
        brushed(s, r, 60, W, H, ("#e0caa6", "#8f7b63", "#d0b893"), tilt, 40, 120, 1.8, 4.5, 0.26, 0.3, 0.7)
    pits(s, r, 110, W, H, "#6f5c48", "#e2cda9")
    for x, y0, t, L in ((150, 90, 1.7, 260), (820, 300, 1.4, 300), (1290, 120, 1.8, 240)):
        crack(s, x, y0, t, L, 3.4, "#5c4a39", "#ead7b5", r, 2)
    for x, y0, z in ((240, 300, 30), (1010, 180, 36), (1290, 720, 28), (640, 760, 24)):
        lichen(s, r, x, y0, z, ("#d5d2ac", "#c6c494", "#e4dabb"))
    return s


def lap():
    """The same lip where a stone lies in grass: blades and moss have grown in over it."""
    s = edge()
    r, W, H = s.r, s.w, s.t
    for _ in range(90):
        pads(s, r, r.uniform(0, W), H * r.uniform(0.86, 1.08), 3, 12, 0.6)
    for d, m, l in (("#5c7a38", "#77923f", "#8ea64c"), ("#6d8c3c", "#94b04e", "#c3d272")):
        for _ in range(420):
            x = r.uniform(-10, W + 10)
            thick = 0.55 + 0.45 * math.sin(x * 0.017 + 1.3) * math.sin(x * 0.0061 + 0.4)            # thin here, thick there
            blade(s, x, H + r.uniform(0, 12), -1.57 + r.normal(0, 0.5), r.uniform(16, 66) * (0.45 + 0.75 * thick), r.uniform(2.6, 4.4), [hexa(c) * r.uniform(0.9, 1.05) for c in (d, m, l)], r.normal(0, 0.5), 0.95, 0.35, 0.8)
    return s


def edge():
    """The worn lip of a paving stone, unrolled: the stone's face above, rubbed pale and chipped, and the damp foot below."""
    s = Sheet(756, 36, "#d3cab8", 101)
    r, W, H = s.r, s.w, s.t
    X, Y = s.grid()
    brushed(s, r, 60, W, H, ("#ddd4c1", "#c5bcac", "#d8cdb8"), 0.0, 80, 240, 8, 18, 0.5)
    s.glaze(0.42 * step(0.55, 1.10, Y / H + 0.10 * np.sin(X * 0.021) + 0.07 * np.sin(X * 0.057 + 2)), "#77704f")
    x = -10
    while x < W:
        n = r.uniform(30, 130)
        if r.random() < 0.88:
            y = H * r.uniform(0.24, 0.42)
            s.stroke([(x, y + r.normal(0, 3)), (x + n * 0.5, y + r.normal(0, 3)), (x + n, y + r.normal(0, 3))], np.array((2, 6.5, 2)) * r.uniform(0.7, 1.2), "#efe8d8", 0.45, 6.0, up=0.6)
        x += n * r.uniform(0.7, 1.0)
    for _ in range(26):                                           # chips
        x, z = r.uniform(0, W), r.uniform(7, 20)
        s.dab(x, H * r.uniform(0.35, 0.75), z * 1.3, z * 0.7, r.normal(0, 0.3), "#b5ac9a", 0.55, 0.5, -0.8)
        s.dab(x, H * 0.36 - z * 0.2, z * 1.1, 2.2, r.normal(0, 0.15), "#f6f0e2", 0.6, 0.4)
    for _ in range(20):
        pads(s, r, r.uniform(0, W), H * r.uniform(0.92, 1.05), 4, 14, 0.7)
    return s


# ---------------------------------------------------------------- soil and what hangs in it
def earth():
    s = Sheet(468, 276, "#8f6e4d", 111)
    r, W, H = s.r, s.w, s.t
    brushed(s, r, 90, W, H, ("#9e7c57", "#7f6144", "#a88863", "#8a6a50"), 0.05, 90, 300, 18, 46, 0.5)
    for _ in range(330):                                          # clods, each lit from above
        x, y, z = r.uniform(0, W), r.uniform(0, H), 4 + 20 * r.random() ** 2.4
        c = mix("#86664a", "#b2906a", r.random())
        s.dab(x, y + z * 0.45, z * 1.3, z * 0.8, 0, "#5e4531", 0.55, 0.3)
        s.dab(x, y, z * 1.2, z * 0.78, r.normal(0, 0.3), c, 0.9, 0.6, 0.7, 0.25, 0.10)
        s.dab(x - z * 0.15, y - z * 0.30, z * 0.7, z * 0.25, r.normal(0, 0.3), mix(c, "#d6b78c", 0.6), 0.6, 0.3)
    for _ in range(26):                                           # small stones
        x, y, z = r.uniform(0, W), r.uniform(0, H), r.uniform(7, 19)
        t = r.normal(0, 0.4)
        c = mix("#a59b8c", "#c4b698", r.random())
        s.dab(x + 1, y + z * 0.5, z * 1.35, z * 0.85, t, "#54402f", 0.7, 0.5)
        s.dab(x, y, z * 1.25, z * 0.8, t, c * 0.86, 1, 0.85, 1.0, 0.12)
        s.dab(x - z * 0.1, y - z * 0.22, z * 0.95, z * 0.45, t, mix(c, "#efe6d2", 0.35), 0.85, 0.5)
    for _ in range(7):                                            # threads of root
        x, y, a = r.uniform(0, W), r.uniform(0, H * 0.7), r.uniform(0.9, 2.2)
        p = [np.array((x, y))]
        for _ in range(6):
            a += r.normal(0, 0.4)
            p.append(p[-1] + np.array((math.cos(a), math.sin(a))) * r.uniform(18, 34))
        w = r.uniform(1.6, 3.4) * np.linspace(1, 0.2, 7)
        s.stroke(np.array(p) + (2, 3), w + 1, "#4e3828", 0.5, 1.5)
        s.stroke(p, w, ("#c5a27a", "#a98660"), 0.95, 0.9, 0.12, 0.7)
    return s


def moss():
    s = Sheet(276, 276, "#66793a", 121)
    r, W = s.r, s.w
    for _ in range(70):
        s.dab(*r.uniform(0, W, 2), r.uniform(26, 70), r.uniform(20, 50), r.uniform(0, 3), ("#5b6f34", "#738741", "#6a8040")[r.integers(3)], 0.5, 0.2)
    for x, y in sorted((tuple(r.uniform(-6, W + 6, 2)) for _ in range(1500)), key=lambda p: p[1]):
        pads(s, r, x, y, 1, 4, r.uniform(0.7, 1.5))
    return s


def sod():
    """The turf where it rolls over the rim, unrolled: top above, long blades falling, thinning into shade."""
    s = Sheet(756, 220, "#6f8c3e", 131)
    r, W, H = s.r, s.w, s.t
    X, Y = s.grid()
    for _ in range(60):
        s.dab(r.uniform(0, W), r.uniform(0, H), r.uniform(30, 90), r.uniform(40, 90), 1.57, ("#5c7a36", "#7d9a48", "#688a44", "#87983f")[r.integers(4)], 0.45, 0.15)
    s.glaze(0.62 * step(0.30, 1.0, Y / H + 0.08 * np.sin(X * 0.013)), "#5f7044")
    heads = [(x + r.uniform(-20, 20), GREENS[int(r.choice(4, p=(0.4, 0.3, 0.2, 0.1)))], r.uniform(0.92, 1.1)) for x in np.arange(-20, W + 40, 62)]
    for n, k0, k1, tone in ((700, -0.1, 0.9, 0), (800, -0.1, 0.72, 1), (360, -0.1, 0.55, 2)):
        q = []
        for _ in range(n):
            i = int(r.integers(len(heads)))
            q.append((r.uniform(k0, k1) * H, heads[i][0] + r.normal(0, 26), i))
        for y, x, i in sorted(q):
            hx, (d, m, l), k = heads[i]
            cols = [(mix(d, "#486030", 0.4), d, mix(d, m, 0.5)), (d, m, mix(m, l, 0.3)), (m, mix(m, l, 0.6), l)][tone]
            f = 1 - 0.26 * min(1, max(0, y / H))
            blade(s, x, y, 1.57 + (x - hx) * -0.010 + r.normal(0, 0.16), r.uniform(60, 150), r.uniform(2.6, 4.8), [np.clip(np.asarray(c if not isinstance(c, str) else hexa(c)) * k * f, 0, 1) for c in cols], r.normal(0, 0.25), 0.95, 0.30, 0.5 + 0.25 * tone)
    return s


def bark():
    s = Sheet(756, 36, "#a07f5f", 141)
    r, W, H = s.r, s.w, s.t
    brushed(s, r, 60, W, H, ("#b39170", "#8b6b4e", "#a98a6a"), 0.0, 160, 420, 8, 18, 0.55)
    brushed(s, r, 130, W, H, ("#cdab84", "#6f533b", "#bd9a75", "#7d6047"), 0.0, 60, 240, 1.4, 3.8, 0.62, 0.2, 0.6)
    planes(s, r, 24, W, H, 0.0, "#d9b991", "#664b35", 30, 90, 0.55)
    return s


def long_blade():
    """One long blade lying along the strip, root to the left: the few that are modelled at the rim are cut from it."""
    s = Sheet(756, 28, "#8aa24a", 151)
    r, W, H = s.r, s.w, s.t
    X, Y = s.grid()
    s.glaze(0.55 * step(0.45, 0.0, X / W), "#6b7d40")
    for _ in range(46):
        y, x = r.uniform(0, H), r.uniform(-100, W * 0.7)
        s.stroke([(x, y), (x + 200, y + r.normal(0, 3)), (x + r.uniform(300, 700), y + r.normal(0, 5))], (1.5, 4, 1), ("#b2c66a", "#7a9442", "#a3b85c", "#6f8a40")[r.integers(4)], 0.5, 2.5)
    s.stroke([(-10, H / 2), (W + 10, H / 2)], 3.2, "#c3d27c", 0.6, 3, up=0.6)
    return s


MAKE = {**{f"grass{k}": (lambda k=k: grass(k)) for k in range(4)}, "stone": stone, **{f"block{k}": (lambda k=k: block(k)) for k in range(4)},
        "sod": sod, "edge": edge, "lap": lap, "bark": bark, "blade": long_blade, "rock": rock, "earth": earth, "moss": moss}
LIFT = dict(grass=2.1, stone=1.45, block=1.6, sod=2.3, edge=1.6, lap=1.6, bark=2.0, blade=1.8, rock=1.9, earth=2.0, moss=2.4)      # and how much lighter it is let out than it was painted, for the tint to work on
BUMP = dict(grass=1.25, stone=1.0, block=1.1, sod=1.3, edge=0.9, lap=1.1, bark=1.0, blade=0.5, rock=1.3, earth=1.3, moss=1.4)     # how steep each surface's paint stands


def png(path, a, *more):
    """Rows from the top, 0 to 1."""
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", *more, path], input=a.tobytes(), check=True)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def light(c, k):
    """Lighter by k in the middle tones, its whites kept."""
    q = lin(c)
    q = q * k / (1 + (k - 1) * q ** 1.5)
    return np.where(q <= 0.0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - 0.055)


def relief(h, k):
    """The slope of the paint, as a normal map: red to the right, green up."""
    h = h + 1.2 * blur(h, 2)
    gy, gx = np.gradient(h)
    n = np.stack([-gx * k * 0.42, gy * k * 0.42, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def main(names):
    os.makedirs(OUT, exist_ok=True)
    col, nor = np.full((SIZE, SIZE, 3), 0.6, F), np.zeros((SIZE, SIZE, 3), F) + np.array((0.5, 0.5, 1), F)
    means = {}
    for n, make in MAKE.items():
        if names and n not in names:
            continue
        c, h = make().done()
        c = light(np.clip(c, 0, 1), LIFT[n.rstrip("0123")])
        x, y, w, t = REGIONS[n]
        N = relief(h, BUMP[n.rstrip("0123")])
        s = (slice(y - PAD, y + t + PAD), slice(x - PAD, x + w + PAD))
        col[s], nor[s] = c, N
        q = lin(c[PAD:-PAD, PAD:-PAD])
        if n in ("edge", "lap"):                                # only where it is stone: what has grown over it keeps its own green
            q = q[:t // 4]
        means[n] = [round(float(v), 4) for v in q.reshape(-1, 3).mean(0)]
        if names:
            png(os.path.join(OUT, f"look_{n}.png"), np.concatenate([c, N], 1 if t > 100 else 0))
    if names:
        print(means)
        return
    png(os.path.join(OUT, "ground__color.png"), col)
    png(os.path.join(OUT, "ground__normal.png"), nor)
    q0, q1 = os.environ.get("G_Q", "88 87").split()
    png(os.path.join(OUT, "ground__color.webp"), col, "-c:v", "libwebp", "-preset", "none", "-quality", q0, "-compression_level", "6")
    png(os.path.join(OUT, "ground__normal.webp"), nor, "-c:v", "libwebp", "-preset", "none", "-quality", q1, "-compression_level", "6")
    json.dump(dict(size=SIZE, ppm=PPM, regions=REGIONS, mean=means), open(os.path.join(OUT, "atlas.json"), "w"), indent=1)
    print({n: os.path.getsize(os.path.join(OUT, n)) for n in ("ground__color.webp", "ground__normal.webp")}, means)


if __name__ == "__main__":
    main(sys.argv[1:])
