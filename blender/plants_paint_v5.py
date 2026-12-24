"""The meadow's one picture: every blade, petal and leaf the grass and the flowers are cut from, laid stroke by stroke.

    sh out/v4/py plants_paint_v5.py            writes out/v5/plants/atlas.png and rects.json; run again, it gives the same
    then: node live.mjs run plants_look_v5.py PL_DO=webp      (the page's own copy of it, atlas.webp)
    then: sh out/v4/py plants_v5.py                           (the models)

A stroke is a bent line with a width that changes along it. Its colour runs from root to tip, lighter on the side the light comes from,
with a few long hairs of the brush in it; it lays a soft shade on what it covers. What is cut away keeps the colour beside it and a tenth
of its alpha, so that no edge goes dark when the picture is made small.
"""
import json
import math
import os
import struct
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "v5", "plants")
W = H = 1024
SS = 4                                                            # painted this much larger
F = np.float32


def hexa(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], F)


def ramp(t, stops):
    """Colours along 0 to 1: stops are (place, colour)."""
    x = [p for p, _ in stops]
    c = np.array([hexa(k) if isinstance(k, str) else k for _, k in stops])
    return np.stack([np.interp(t, x, c[:, i]) for i in range(3)], -1).astype(F)


def hairs(s, seed, n=5):
    """Long soft hairs across a stroke: a smooth run of chance over s, -1 to 1."""
    r = np.random.default_rng(seed)
    k = r.uniform(-1, 1, n + 3)
    x = (np.clip(s, -1, 1) + 1) / 2 * n
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return k[i] * (1 - f) + k[i + 1] * f


BLADE = lambda t: np.interp(t, [0, 0.12, 0.35, 0.6, 0.8, 0.93, 1], [0.36, 0.72, 1, 0.88, 0.58, 0.25, 0.02])      # noqa: E731
PETAL = lambda t: np.interp(t, [0, 0.2, 0.5, 0.75, 0.9, 0.97, 1], [0.42, 0.62, 0.92, 1, 0.80, 0.48, 0.10])       # noqa: E731
LEAF = lambda t: np.interp(t, [0, 0.15, 0.4, 0.6, 0.85, 1], [0.16, 0.5, 0.98, 1, 0.55, 0.03])                    # noqa: E731
STALK = lambda t: np.interp(t, [0, 1], [1, 0.7])                                                                 # noqa: E731
DAB = lambda t: np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1))                                                     # noqa: E731


class Card:
    """One place in the picture. Its own metres are the picture's pixels: x to the right, y up from its foot."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = np.zeros((h * SS, w * SS, 3), F)
        self.a = np.zeros((h * SS, w * SS), F)

    def stroke(self, pts, width, stops, form=BLADE, light=0.17, rib=0.10, hair=0.07, seed=0, shade=0.30, side=-1, tint=None, end=None, n=36):
        """pts: a bent line of 2 to 4 places; width: half of it at its broadest; end(t, s): the colour's own say, laid last."""
        p = np.array(pts, float) * SS
        t = np.linspace(0, 1, n)
        k = len(p) - 1
        B = np.stack([math.comb(k, i) * t ** i * (1 - t) ** (k - i) for i in range(k + 1)], 1) @ p
        w = width * SS
        m = w * 2.4 + 2
        x0, x1 = int(max(0, B[:, 0].min() - m)), int(min(self.w * SS, B[:, 0].max() + m + 1))
        y0, y1 = int(max(0, B[:, 1].min() - m)), int(min(self.h * SS, B[:, 1].max() + m + 1))
        if x1 <= x0 or y1 <= y0:
            return
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        near = np.full(X.shape, 1e9)
        T, S = np.zeros(X.shape), np.zeros(X.shape)
        for i in range(n - 1):
            a, d = B[i], B[i + 1] - B[i]
            L = d @ d + 1e-9
            u = ((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L
            v = np.clip(u, 0, 1)
            qx, qy = X - a[0] - d[0] * v, Y - a[1] - d[1] * v
            r = qx * qx + qy * qy
            k = r < near
            near = np.where(k, r, near)
            T = np.where(k, (i + v) / (n - 1), T)
            S = np.where(k, np.sign(d[0] * qy - d[1] * qx), S)
        dist = np.sqrt(near)
        ww = w * form(T)
        inside = np.clip(ww - dist + 0.5, 0, 1)
        c, a = self.c[y0:y1, x0:x1], self.a[y0:y1, x0:x1]
        if shade:
            # what it covers lies in its shade, a little past its edge and down the page
            f = np.clip(1 - (dist - ww) / (w * 1.3 + 1), 0, 1) ** 2 * shade * np.clip(T * 3, 0, 1)
            c *= (1 - f[..., None] * np.array([1.0, 0.86, 0.80], F)).astype(F)
        s = np.where(ww > 0.3, S * dist / np.maximum(ww, 0.3), 0).clip(-1, 1)
        v = 1 + light * side * s + rib * np.exp(-(s / 0.20) ** 2) * (1 - 0.7 * T) + hair * hairs(s, seed) * (0.5 + 0.5 * np.sin(T * 5 + seed))
        q = ramp(T, stops)
        if end is not None:
            q = end(T, s, q)
        q = q * v[..., None]
        # what is lighter is warmer, what is darker cooler
        q = q * (1 + (v - 1)[..., None] * np.array([0.35, 0.05, -0.45]))
        if tint is not None:
            q = q * tint
        c[:] = c * (1 - inside[..., None]) + np.clip(q, 0, 1) * inside[..., None]
        a[:] = np.maximum(a, inside)

    def done(self):
        """At its own size, colour spread out under what is cut."""
        a = self.a.reshape(self.h, SS, self.w, SS).mean((1, 3))
        c = (self.c * self.a[..., None]).reshape(self.h, SS, self.w, SS, 3).mean((1, 3)) / np.maximum(a, 1e-4)[..., None]
        return c, a


# ---------------------------------------------------------------- greens: root, low, body, tip
FRESH = ("#456d28", "#669438", "#8fb84b", "#c6de78")
COOL = ("#3d6a31", "#588f43", "#7cae55", "#b0d284")
WARM = ("#516f28", "#7a9836", "#a9bb4d", "#dade85")
DRY = ("#5f6a2c", "#8f9444", "#bdb866", "#e0d89a")


def green(r, k, tip=1.0):
    """A blade's own run of colour: one of the greens, or between two."""
    a, b = (FRESH, COOL) if k < 0.62 else (FRESH, WARM)
    f = r.random() * 0.9
    c = [hexa(x) * (1 - f) + hexa(y) * f for x, y in zip(a, b)]
    c[3] = c[3] * tip + c[2] * (1 - tip)
    return c


def stops(c, dark=1.0):
    return [(0.0, c[0] * dark), (0.20, c[1] * dark), (0.58, c[2] * dark), (1.0, c[3] * dark)]


def turf(w, h, seed, blades, tall, spread, width, warm=0.3, dry=0.03, bend=0.5, base=0.21):
    """A tuft seen from the side: the far blades dark and first, the near ones light and last, fanning from a narrower foot."""
    r = np.random.default_rng(seed)
    card = Card(w, h)
    for i in range(blades):
        near = i / (blades - 1)
        u = r.uniform(-1, 1)
        u = np.sign(u) * abs(u) ** 0.85
        x = w / 2 + u * w * base
        up = h * tall * (1 - 0.40 * abs(u) ** 1.7) * r.uniform(0.55, 1.0) * (1.0 if near < 0.55 else 0.80)
        out = (u * spread + r.normal(0, 0.10)) * w
        top = min(up, h - 4)
        tipx = np.clip(x + out, 5, w - 5)
        droop = r.random() < bend
        a = (x, -3 + 0.075 * h * u * u)                          # the foot of a tuft is round
        b = (x + out * 0.12, top * 0.42)
        c = (x + out * (0.42 if droop else 0.55), top * (1.12 if droop else 0.80))
        d = (tipx, top * (r.uniform(0.70, 0.90) if droop else 1.0))
        if a[1] == d[1]:
            continue
        g = green(r, r.random() * (1 - 0.6 * warm) + 0.5 * warm * r.random())
        if r.random() < dry:
            g = [hexa(x) for x in DRY]
        dark = 0.78 + 0.22 * near ** 0.8
        card.stroke((a, b, c, d), width * r.uniform(0.75, 1.2) * (0.85 + 0.25 * near), stops(g, dark), seed=int(r.integers(1e6)), light=0.15 * (1 if r.random() < 0.75 else -0.6), shade=0.24)
    return card


def seeds(card, seed, n, reach):
    """Flowering stalks of the tall grass, over the tuft."""
    r = np.random.default_rng(seed)
    w, h = card.w, card.h
    for _ in range(n):
        x, lean = w / 2 + r.uniform(-0.16, 0.16) * w, r.uniform(-0.26, 0.26) * w
        top = h * reach * r.uniform(0.86, 1.0)
        P = [(x, 0), (x + lean * 0.2, top * 0.5), (x + lean * 0.6, top * 0.85), (x + lean, top)]
        straw = [(0, "#4c6428"), (0.6, "#8f9a4c"), (1, "#c2b271")]
        card.stroke(P, 1.15, straw, STALK, rib=0, shade=0.15, n=20)
        for k in range(26):                                       # the ear: a loose plume of small grains, broadest a third of the way up it
            u = k / 25
            t = 0.70 + 0.30 * u
            q = sum(math.comb(3, i) * t ** i * (1 - t) ** (3 - i) * np.array(P[i]) for i in range(4))
            s = (-1 if k % 2 else 1) * r.uniform(0.4, 1.0)
            L = 8.5 * math.sin(math.pi * min(1, 0.22 + 0.78 * u)) ** 0.8 + 2.5
            e = q + np.array((s * L * 0.62, L * 0.85))
            card.stroke((q, e), 0.5, [(0, "#8a8a4c"), (1, "#a59a5c")], STALK, rib=0, shade=0, hair=0, n=5)
            card.stroke((e - (0, 1.5), e + (s * 1.2, 4.0)), 1.35, [(0, "#8b7a4a"), (0.5, "#b49f68"), (1, "#d3c391")], LEAF, shade=0.12, rib=0.04, seed=k, n=7)


# ---------------------------------------------------------------- flowers, seen from above
def ringed(size, n, reach, width, st, seed, form=PETAL, start=0.0, loose=0.05, mid=0.10, end=None, light=0.09, curl=0.05, shade=0.22, layers=1):
    r = np.random.default_rng(seed)
    card = Card(size, size)
    m = size / 2
    for la in range(layers):
        order = list(range(n))
        r.shuffle(order)
        for i in order:
            a = start + (i + 0.5 * la) / n * math.tau + r.normal(0, loose)
            L = reach * m * r.uniform(0.90, 1.0) * (1 - 0.14 * la)
            d, s = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
            k = r.normal(0, curl) * m
            card.stroke((np.array((m, m)) + d * mid * m, np.array((m, m)) + d * L * 0.55 + s * k, np.array((m, m)) + d * L + s * k * 0.4), width * m * r.uniform(0.9, 1.08), st, form,
                        light=light * (1 if math.cos(a - 2.2) > 0 else -1), rib=-0.05, hair=0.06, seed=int(r.integers(1e6)), shade=shade, end=end, tint=0.93 + 0.07 * math.cos(a - 2.2) + r.uniform(-0.02, 0.02), n=16)
    return card


def dabs(card, r, n, reach, size, cols, light=(-0.5, 0.86)):
    """A button of small dabs, lit from the upper left."""
    m = card.w / 2
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * 2.39996
        d = np.array((math.cos(a), math.sin(a))) * q * reach * m
        lit = np.clip(0.5 + 0.5 * (d @ np.array(light)) / (reach * m) - 0.25 * q ** 3, 0, 1)
        c = ramp(np.array(lit + r.normal(0, 0.07)), cols)
        s = size * m * r.uniform(0.85, 1.15)
        w = np.array((math.cos(a), math.sin(a))) * s
        card.stroke((np.array((m, m)) + d - w, np.array((m, m)) + d + w), s * 0.8, [(0, c * 0.86), (1, np.clip(c * 1.1, 0, 1))], DAB, light=0.05, rib=0, hair=0, shade=0.20, n=6)


def daisy(size, seed, n, old=False):
    st = [(0, "#a9ae8a"), (0.28, "#d9d9cb"), (0.65, "#f5f1e6"), (1, "#fffaf0" if not old else "#f0cfcf")]
    c = ringed(size, n, 0.96, 0.118, st, seed, loose=0.06, mid=0.12, layers=2, curl=0.06, shade=0.20)
    dabs(c, np.random.default_rng(seed), 46, 0.27, 0.050, [(0, "#a45f12"), (0.45, "#e0a01e"), (1, "#ffdc5a")])
    return c


def buttercup(size, seed):
    def gloss(t, s, q):
        k = np.exp(-((t - 0.66) / 0.13) ** 2 - ((s + 0.25) / 0.42) ** 2)[..., None]
        return q * (1 - 0.6 * k) + hexa("#fff3a8") * 0.6 * k
    c = ringed(size, 5, 0.95, 0.42, [(0, "#9a7a10"), (0.25, "#d99f0e"), (0.6, "#f2c21c"), (1, "#ffd93c")], seed, loose=0.04, mid=0.02, end=gloss, light=0.06, shade=0.26, start=0.3)
    r = np.random.default_rng(seed)
    for i in range(16):                                           # the threads round its middle
        a = i / 16 * math.tau
        d, m = np.array((math.cos(a), math.sin(a))) * size, size / 2
        c.stroke(((m, m), np.array((m, m)) + d * r.uniform(0.12, 0.16)), size * 0.012, [(0, "#b98a14"), (1, "#ffe676")], STALK, rib=0, shade=0.15, n=5)
    dabs(c, r, 12, 0.13, 0.045, [(0, "#6f8420"), (1, "#c3c64a")])
    return c


def poppy(size, seed):
    def crease(t, s, q):
        k = 0.10 * np.sin(s * 15 + 2.5 * np.sin(t * 5)) * t
        dark = np.exp(-(t / 0.30) ** 4)[..., None]
        q = q * (1 + k[..., None])
        return q * (1 - 0.88 * dark) + hexa("#2a1420") * 0.88 * dark
    c = Card(size, size)
    st = [(0, "#6e130f"), (0.35, "#b3231a"), (0.75, "#d9402a"), (1, "#ee6a45")]
    for n, a0, reach, w in ((2, 0.4, 0.95, 0.60), (2, 0.4 + math.pi / 2, 0.88, 0.58)):
        k = ringed(size, n, reach, w, st, seed + n + int(a0 * 10), loose=0.08, mid=0.0, end=crease, light=0.10, curl=0.03, start=a0, shade=0.0)
        f = np.zeros_like(c.a)
        f[:] = np.clip(k.a, 0, 1)
        soft = np.clip(np.hypot(*(np.indices(c.a.shape) - c.a.shape[0] / 2)) / (0.9 * c.a.shape[0] / 2), 0, 1)
        c.c = c.c * (0.72 + 0.28 * soft[..., None] if a0 > 1 else 1)
        c.c = c.c * (1 - f[..., None]) + k.c * f[..., None]
        c.a = np.maximum(c.a, f)
    r, m = np.random.default_rng(seed), size / 2
    for i in range(26):
        a, q = i / 26 * math.tau + r.normal(0, 0.05), r.uniform(0.20, 0.30) * m
        e = np.array((m + math.cos(a) * q, m + math.sin(a) * q))
        c.stroke(((m, m), e), size * 0.007, [(0, "#1d1220"), (1, "#3a2634")], STALK, rib=0, shade=0, n=5)
        c.stroke((e - 1.0, e + 1.0), size * 0.017, [(0, "#251a2c"), (1, "#5a4a58")], DAB, rib=0, shade=0.1, n=5)
    dabs(c, r, 14, 0.13, 0.05, [(0, "#4e6330"), (1, "#a9b873")])
    return c


def clover(size, seed):
    """The head from above and, its rim, from the side: little tubes in rings, pale at their feet."""
    r = np.random.default_rng(seed)
    c, m = Card(size, size), size / 2
    for ring, n, a0 in ((0.96, 24, 0.0), (0.80, 21, 0.4), (0.62, 17, 0.1), (0.43, 12, 0.3), (0.25, 7, 0.0), (0.10, 3, 0.2)):
        for i in range(n):
            a = a0 + i / n * math.tau + r.normal(0, 0.05)
            d = np.array((math.cos(a), math.sin(a)))
            L = m * ring * r.uniform(0.93, 1.0)
            lit = 0.80 + 0.14 * math.cos(a - 2.2) + 0.12 * (1 - ring)
            c.stroke((np.array((m, m)) + d * max(0, L - 0.30 * m), np.array((m, m)) + d * L), 0.062 * m, [(0, "#8d5a7c"), (0.45, "#c884a8"), (1, "#f4cfdc")], PETAL, light=0.08, rib=0.05, seed=i, shade=0.30, tint=lit, n=7)
    return c


def bell(w, h, seed):
    """A harebell's side opened flat: once round, its foot down at the mouth, five points."""
    r = np.random.default_rng(seed)
    c = Card(w, h)
    Y, X = np.indices(c.a.shape)
    u, v = (X + 0.5) / c.a.shape[1], (Y + 0.5) / c.a.shape[0]     # v 0 at the mouth, 1 at the crown
    k = np.abs(((u * 5) % 1) - 0.5) * 2                           # 0 at a point's middle, 1 between two
    lip = 0.03 + 0.24 * k ** 1.6
    col = ramp(v, [(0, "#a9a2ea"), (0.22, "#8079d2"), (0.6, "#5d58b8"), (0.9, "#474493"), (1, "#54663c")])
    col = col * (1 - 0.13 * np.exp(-(k / 0.10) ** 2) + 0.06 * np.sin(k * 9 + 3 * v) - 0.16 * np.exp(-((1 - k) / 0.12) ** 2) * (v < 0.7))[..., None]
    col = col * (1 + 0.18 * np.exp(-((v - lip) / 0.06) ** 2))[..., None]
    c.c, c.a = np.clip(col, 0, 1).astype(F), np.clip((v - lip) * c.a.shape[0] + 0.5, 0, 1).astype(F)
    del r
    return c


def trefoil(size, seed):
    def mark(t, s, q):
        k = np.exp(-((t - 0.52 - 0.22 * (1 - np.abs(s))) / 0.07) ** 2)[..., None] * 0.42
        return q * (1 - k) + hexa("#b9cf9a") * k
    return ringed(size, 3, 0.95, 0.40, [(0, "#2f5426"), (0.4, "#467632"), (1, "#6b9a48")], seed, loose=0.05, mid=0.03, end=mark, light=0.12, shade=0.25, start=math.pi / 2)


def leafs(w, h, seed, n, width, form=LEAF, spread=0.5, cut=0, cols=FRESH, tall=0.95):
    """A flower's own leaves at its foot. cut: how many lobes a side."""
    r = np.random.default_rng(seed)
    c = Card(w, h)
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1 if n > 1 else 0.0
        u = u * (1 if i % 2 else -1)
        L = h * tall * r.uniform(0.75, 1.0) * (1 - 0.25 * abs(u))
        e = np.array((np.clip(w / 2 + u * w * spread, width + 2, w - width - 2), L))
        P = ((w / 2 + u * 3, -2), (w / 2 + u * w * spread * 0.3, L * 0.55), e)
        g = [hexa(x) for x in cols]
        st = stops(g, 0.72 + 0.28 * (i + 1) / n)
        for k in range(cut):
            t = 0.25 + 0.68 * k / max(1, cut - 1)
            q = sum(math.comb(2, j) * t ** j * (1 - t) ** (2 - j) * np.array(P[j]) for j in range(3))
            for s in (-1, 1):
                z = width * (2.7 - 1.9 * abs(t - 0.45)) * r.uniform(0.85, 1.15)
                c.stroke((q, q + np.array((s * z * 0.6, z * 0.45)), q + np.array((s * z, z * 1.05))), width * 0.42, st, LEAF, seed=k, shade=0.2, n=10)
        c.stroke(P, width * (0.45 if cut else 1.0), st, form, rib=0.16, light=0.14, seed=i + seed, n=22)
    return c


def stem(w, h, cols):
    c = Card(w, h)
    c.c[:] = ramp((np.arange(h * SS) + 0.5) / (h * SS), cols)[:, None, :]
    x = (np.arange(w * SS) + 0.5) / (w * SS)
    c.c *= (1 + 0.16 * np.cos((x - 0.3) * math.tau))[None, :, None].astype(F)
    c.a[:] = 1
    return c


# ---------------------------------------------------------------- the picture
def cards():
    """Name: (card, x, y from the top). Eight low tufts, six tall, then the flowers' parts."""
    out = {}
    low = dict(spread=0.36, bend=0.5)
    for i, k in enumerate((dict(blades=48, tall=0.96, width=3.8, warm=0.25), dict(blades=42, tall=0.86, width=4.2, warm=0.5), dict(blades=52, tall=0.92, width=3.6, warm=0.1), dict(blades=40, tall=0.78, width=4.0, warm=0.3, dry=0.10))):
        out[f"low{i}"] = (turf(248, 152, 10 + i, **{**low, **k}), 4 + 256 * i, 4)
    for i, k in enumerate((dict(blades=36, tall=0.95, width=3.5, warm=0.6, spread=0.46, bend=0.7), dict(blades=54, tall=0.72, width=3.5, warm=0.2, base=0.27), dict(blades=38, tall=0.90, width=4.0, warm=0.05, spread=0.42), dict(blades=46, tall=0.84, width=3.8, warm=0.4))):
        out[f"low{i + 4}"] = (turf(248, 152, 30 + i, **{**low, **k}), 4 + 256 * i, 164)
    for i, k in enumerate((dict(blades=28, tall=0.96, width=3.9, warm=0.2), dict(blades=24, tall=0.92, width=4.3, warm=0.05), dict(blades=27, tall=0.78, width=3.7, warm=0.5), dict(blades=30, tall=0.88, width=3.5, warm=0.7, dry=0.16), dict(blades=25, tall=0.97, width=4.0, warm=0.3), dict(blades=28, tall=0.72, width=3.8, warm=0.35))):
        c = turf(162, 344, 50 + i, spread=0.36, bend=0.55, base=0.15, **k)
        if i in (2, 5):
            seeds(c, 70 + i, 4, 0.97)
        out[f"tall{i}"] = (c, 4 + 170 * i, 326)
    y = 682
    for name, c, x, dy in (
            ("daisy0", daisy(136, 1, 17), 4, 0), ("daisy1", daisy(136, 5, 15, True), 148, 0), ("buttercup", buttercup(112, 2), 292, 0), ("poppy", poppy(152, 4), 412, 0), ("clover", clover(112, 6), 572, 0),
            ("trefoil", trefoil(104, 7), 692, 0), ("bell", bell(168, 104, 8), 804, 0), ("stem", stem(16, 152, [(0, "#2f5224"), (0.5, "#5a8436"), (1, "#7fa24c")]), 980, 0), ("stem_red", stem(16, 152, [(0, "#38502a"), (0.5, "#6a6a3a"), (1, "#8a7a4c")]), 1002, 0),
            ("leaf_daisy", leafs(180, 120, 9, 5, 13, spread=0.40), 4, 160), ("leaf_butter", leafs(150, 150, 10, 3, 15, spread=0.28, cut=4, tall=0.76), 192, 160), ("leaf_poppy", leafs(150, 170, 11, 3, 12, spread=0.26, cut=7, cols=COOL, tall=0.80), 350, 160),
            ("leaf_bell", leafs(120, 170, 12, 6, 3.6, form=BLADE, spread=0.36), 508, 160), ("bud", leafs(44, 60, 13, 1, 13, form=DAB), 640, 160), ("bud_poppy", leafs(44, 60, 14, 1, 12, form=DAB, cols=("#3a4a28", "#5a6a36", "#8a8a4a", "#c04a34")), 692, 160)):
        out[name] = (c, x, y + dy)
    return out


def png(path, a):
    a = np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
    if a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    h, w = a.shape[:2]
    raw = b"".join(b"\0" + a[i].tobytes() for i in range(h))
    chunk = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))                   # noqa: E731
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    os.makedirs(OUT, exist_ok=True)
    c, a = np.zeros((H, W, 3), F), np.zeros((H, W), F)
    rects = {}
    for name, (card, x, y) in cards().items():
        k, m = card.done()
        assert x + card.w <= W and y + card.h <= H and not a[y:y + card.h, x:x + card.w].any(), name
        c[y:y + card.h, x:x + card.w], a[y:y + card.h, x:x + card.w] = k[::-1], m[::-1]
        rects[name] = [x / W, 1 - (y + card.h) / H, (x + card.w) / W, 1 - y / H]         # u0, v0 (foot), u1, v1, from the lower left
    # the colour beside a cut edge runs on under what is cut
    known = a > 0.25
    q, k = np.where(known[..., None], c, 0), known.astype(F)
    for _ in range(26):
        sq, sk = np.zeros_like(q), np.zeros_like(k)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sq += np.roll(q * k[..., None], (dy, dx), (0, 1))
            sk += np.roll(k, (dy, dx), (0, 1))
        new = (k == 0) & (sk > 0)
        q[new] = sq[new] / sk[new][:, None]
        k[new] = 1
    q[k == 0] = hexa("#4f7a34")
    png(os.path.join(OUT, "atlas.png"), np.dstack([q, 0.1 + 0.9 * a]))
    json.dump(rects, open(os.path.join(OUT, "rects.json"), "w"), indent=0)
    print("painted", len(rects), "cards; covered", round(float((a > 0.5).mean()), 3))
    white = q * a[..., None] + (1 - a[..., None]) * hexa("#8d8f86")
    png(os.path.join(OUT, "atlas_view.png"), white)


if __name__ == "__main__":
    main()
