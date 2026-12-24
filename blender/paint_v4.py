"""The brush every v4 figure is painted with: three values a material, laid by how buried a spot is, whether the form turns
out or in there, how far it looks up, and a slow wander; shadows go to the material's own dark, never to grey."""
import numpy as np

import sdf_v3 as s

F = np.float32


def hexa(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def mix(a, c, t):
    t = np.asarray(t, F)
    return a + (c - a) * (t[:, None] if t.ndim == 1 else t)


def over(c, col, t):
    return mix(c, hexa(col) if isinstance(col, str) else col, np.clip(t, 0, 1))


def glaze(c, col, t):
    return mix(c, c * (hexa(col) if isinstance(col, str) else col), np.clip(t, 0, 1))


def wander(P, f, seed=0):
    return (s.noise(P, f, seed) * 0.6 + s.noise(P, f * 2.3, seed + 3) * 0.28 + s.noise(P, f * 5.1, seed + 5) * 0.12 - 0.5) * 2


class Look:
    """What a painter is told of each texel, in handy form. k: how fine the figure is (a bend this sharp counts as an edge)."""

    def __init__(self, P, N, at, k=60.0):
        self.P, self.N, self.at = P, N, at
        self.ao = np.clip(at["ao"], 0, 1)
        b0, b1, b2 = at["b0"] / (k * 2.2), at["b1"] / k, at["b2"] / (k * 0.55)
        self.fine, self.mid, self.big = np.clip(b0, -1, 1), np.clip(b1, -1, 1), np.clip(b2, -1, 1)
        self.edge = np.clip(np.maximum(self.mid, 0.7 * self.fine), 0, 1)
        self.dent = np.clip(np.maximum(-self.mid, -0.7 * self.fine), 0, 1)

    def three(self, mat, f=6.0, wan=0.12, up=0.12, edge=0.55, dent=0.55, deep=0.62, seed=0, big=0.18):
        """Deep, base and light, blended; then the shadow that lies in what is buried."""
        d, c, l = (hexa(x) for x in mat)
        t = 0.5 + up * self.N[:, 2] + wan * wander(self.P, f, seed) + edge * 0.5 * self.edge - dent * 0.5 * self.dent + big * np.clip(self.big, -0.6, 0.6)
        t = np.clip(t, 0, 1)
        q = np.where((t < 0.5)[:, None], mix(d, c, s.step(0, 0.5, t)), mix(c, l, s.step(0.5, 1, t)))
        sh = (1 - np.clip(self.ao * 1.12, 0, 1)) ** 1.15
        return mix(q, q * mix(np.ones(3, F), d / np.maximum(c, 0.05), F(0.75)) * 0.92, np.clip(sh * deep * 1.35, 0, 0.92))

    def spot(self, c, r, p=2.0):
        """1 at a place, falling off: r one number or one a way."""
        L = np.stack([np.abs(self.at["L0"]), self.at["L1"], self.at["L2"]], 1)
        return np.exp(-s.norm((L - np.asarray(c, F)) / np.asarray(r, F)) ** p)

    def grain(self, f, k):
        """A little unevenness for the light to catch: the weave of cloth, the pores of leather."""
        return (np.random.default_rng(3).random((len(self.P), 2)).astype(F) - 0.5) * 2 * k


def dashes(t, n, fill=0.62):
    """A broken line: n stitches to one."""
    x = np.abs(np.mod(t * n, 1.0) - 0.5) * 2
    return s.step(fill + 0.12, fill - 0.12, x)


def line(d, w):
    return np.exp(-(d / w) ** 2)


SKIN = {}


def skin(look, mat, warm, f=7.0, seed=0, deep=0.55):
    c = look.three(mat, f, 0.10, 0.10, 0.25, 0.42, deep, seed, 0.14)
    thin = np.clip(1 - look.ao, 0, 1)
    c = over(c, warm, 0.16 * np.clip(look.edge, 0, 1) + 0.10 * thin * (1 - thin) * 4)               # blood where it is thin and at the lip of a shadow
    return c


def lid(look, at, mat, warm, lash, deep=0.32):
    """An upper lid. It is the skin of the face round it: in the shade the socket lies in, a little darker at its crease and
    along the lashes, never paler. at["row"]: 0 to 2 the edge, then up and back under the brow."""
    r = at["row"]
    keep, look.ao = look.ao, np.minimum(look.ao, 0.66)                                             # opened wide it is baked in the light; shut, it lies in the socket
    c = skin(look, mat, warm, deep=deep)
    look.ao = keep
    c = over(c, warm, 0.10)
    c = glaze(c, mat[0], 0.22 + 0.30 * s.step(3.2, 5.0, r))                                        # the crease
    return over(c, lash, 0.92 * s.step(2.75, 2.0, r) * s.step(0.15, 0.8, r))


def iris(at, cols, lit=(0.36, 0.42)):
    """An eye: g degrees from the way it looks; x, z its place on the ball. cols: white, iris, dark, light, ring (deg), pupil (deg)."""
    white, mid, dark, light, ring, pup = cols
    g, x, z = at["gaze"], at["ex"], at["ez"]
    n = len(g)
    c = np.zeros((n, 3), F) + hexa(white)
    c = over(c, "#b98a78", 0.30 * s.step(0.55, 1.0, np.abs(x)))                                  # pinker to the corners
    c = c * (1 - 0.42 * s.step(0.10, 0.46, z))[:, None]                                          # the upper lid's shadow
    c = c * (1 - 0.16 * s.step(-0.30, -0.60, z))[:, None]
    r = g / ring
    i = np.zeros((n, 3), F) + hexa(mid)
    t = np.arctan2(z, x)
    i = over(i, light, 0.75 * s.step(0.15, -0.55, z / np.sin(np.radians(ring))) * s.step(0.35, 0.7, r))
    i = over(i, light, 0.35 * np.clip(np.sin(t * 23) * np.sin(t * 9 + 1), 0, 1) * s.step(0.4, 0.7, r))
    i = over(i, dark, 0.80 * s.step(0.72, 0.98, r))
    i = over(i, dark, 0.45 * s.step(0.0, 0.62, z / np.sin(np.radians(ring))))
    i = over(i, "#0b0807", s.step(pup / ring + 0.05, pup / ring - 0.05, r))
    c = mix(c, i, s.step(1.05, 0.96, r))
    h = s.norm(np.stack([x - np.sin(np.radians(ring)) * lit[0], z - np.sin(np.radians(ring)) * lit[1]], 1))
    return over(c, "#ffffff", s.step(0.088, 0.055, h))
