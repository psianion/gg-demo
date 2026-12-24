"""The meadow's models: grass in low clumps, in rows along a joint and tall; daisies, buttercups, poppies, harebells and clover.

    sh out/v4/py plants_v5.py          writes out/v5/plants/plants__a.glb (after plants_paint_v5.py and its atlas.webp) and models.npz

One file holds them all, a node each, so that they share one picture and one material (`plant_meadow`). A blade is not a shape of its own
but painted, several to a card; a card is bent, leans out from its clump's middle and looks up, so that a clump is a rosette from above and
a tuft from the side. Heads, stems and bells are shapes.

Sizes were taken against the goblin (1.20 m; hand 0.157 long, 0.10 broad; foot 0.22 by 0.10) and the fighter (1.98 m; hand 0.22, foot 0.34).

Every point carries _BEND: its height over the root in metres, and 1 if it is of a flower's head. Blender's axes here, Z up.
"""
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb_v4 as gw  # noqa: E402

OUT = os.path.join(HERE, "out", "v5", "plants")
UP = np.array((0.0, 0.0, 1.0))
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)                               # noqa: E731
turn = lambda a: np.array((math.cos(a), math.sin(a), 0.0))                                        # noqa: E731


class Plant:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.P, self.N, self.U, self.C, self.H, self.T = [], [], [], [], [], []

    def add(self, P, N, U, T, shade=1.0, head=0):
        o = len(self.P)
        self.P += [tuple(p) for p in P]
        self.N += [tuple(unit(n)) for n in N]
        self.U += [tuple(u) for u in U]
        self.C += [float(c) for c in np.broadcast_to(shade, len(P))]
        self.H += [head] * len(P)
        self.T += [(a + o, b + o, c + o) for a, b, c in T]

    def card(self, rect, foot, way, wide, long, lean, rows=2, shade=1.0, flip=False, fan=1.12, twist=0.0, foot_part=0.62):
        """A bent card: its foot at `foot`, going out along the turn `way`, leaning lean[0] to lean[1] degrees from upright."""
        u0, v0, u1, v1 = R[rect]
        if flip:
            u0, u1 = u1, u0
        d, s = turn(way), turn(way + math.pi / 2)
        q, P, N, U = np.array((foot[0], foot[1], -0.008)), [], [], []
        for i in range(rows + 1):
            t = i / rows
            a = math.radians(lean[0] + (lean[1] - lean[0]) * t)
            if i:
                b = math.radians(lean[0] + (lean[1] - lean[0]) * (t - 0.5 / rows))
                q = q + (d * math.sin(b) + UP * math.cos(b)) * long / rows
            part = foot_part + (1 - foot_part) * min(1, 2 * t)    # the picture is cut in toward its foot, where the tuft is narrow
            half = s * wide / 2 * (1 + (fan - 1) * t) * part + d * twist * wide * t
            for k, u in ((-1, u0), (1, u1)):
                P.append(q + half * k)
                N.append(UP + d * 0.30 * math.sin(a) + s * k * 0.22)
                U.append(((u0 + u1) / 2 + (u - (u0 + u1) / 2) * part, v0 + (v1 - v0) * t))
        T = []
        for i in range(rows):
            a = 2 * i
            T += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        self.add(P, N, U, T, shade)

    def stem(self, foot, top, bow, thick, rect="stem", head=0):
        """Two narrow strips crossing, one bend in them, to a point."""
        u0, v0, u1, v1 = R[rect]
        a, c = np.array(foot, float), np.array(top, float)
        b, m = (a + c) / 2 + np.array((*bow, 0.0)), self.r.uniform(0, 3)
        for k in range(2):
            s = turn(m + k * math.pi / 2)
            self.add([a - s * thick, a + s * thick, b - s * thick * 0.8, b + s * thick * 0.8, c], [UP + s * q for q in (-0.5, 0.5, -0.5, 0.5, 0)],
                     [(u0 + (u1 - u0) * u, v0 + (v1 - v0) * v) for u, v in ((0.1, 0.02), (0.9, 0.02), (0.1, 0.5), (0.9, 0.5), (0.5, 0.98))], [(0, 1, 3), (0, 3, 2), (2, 3, 4)], 1.0, head)

    def thread(self, a, b, thick):
        """What a bell hangs by."""
        u0, v0, u1, v1 = R["stem"]
        u, v = (u0 + u1) / 2, v0 + 0.6 * (v1 - v0)
        for s in (turn(0.4), turn(1.97)):
            self.add([a - s * thick, a + s * thick, b], [UP] * 3, [(u, v)] * 3, [(0, 1, 2)], 1.0, 1)

    def head(self, rect, at, look, size, rings, n=8, spin=0.0):
        """A round head painted from above. rings: (how far out of its radius, how far up the way it looks), from its middle."""
        u0, v0, u1, v1 = R[rect]
        look = unit(look)
        x = unit(np.cross(look, (0.31, 0.95, 0.02)))
        y = np.cross(look, x)
        k = 1 / math.cos(math.pi / n)                             # so that the round picture touches the middles of the sides
        P, N, U = [np.array(at) + look * rings[0][1] * size], [look + UP * 0.35], [((u0 + u1) / 2, (v0 + v1) / 2)]
        for f, h in rings[1:]:
            for i in range(n):
                a = (i + 0.5) / n * math.tau
                e = x * math.cos(a + spin) + y * math.sin(a + spin)
                P.append(np.array(at) + (e * f * k + look * h) * size)
                N.append(look + UP * 0.35 + e * 0.35)
                g = min(1.0, f) if len(rings) < 3 else f / max(q for q, _ in rings)
                g = g if len(rings) < 3 or rect != "clover" else (0.62 if (f, h) == rings[1] else 1.0)
                U.append(((u0 + u1) / 2 + (u1 - u0) / 2 * g * k * math.cos(a), (v0 + v1) / 2 + (v1 - v0) / 2 * g * k * math.sin(a)))
        T = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for j in range(len(rings) - 2):
            a, b = 1 + j * n, 1 + (j + 1) * n
            for i in range(n):
                m = (i + 1) % n
                T += [(a + i, b + i, b + m), (a + i, b + m, a + m)]
        self.add(P, N, U, T, 1.0, 1)

    def dome(self, rect, at, look, size, high, part=0.27):
        """The button of a daisy, raised: the middle of the same picture."""
        u0, v0, u1, v1 = R[rect]
        look = unit(look)
        x = unit(np.cross(look, (0.31, 0.95, 0.02)))
        y = np.cross(look, x)
        P, N, U = [np.array(at) + look * high], [look], [((u0 + u1) / 2, (v0 + v1) / 2)]
        for i in range(4):
            a = i / 4 * math.tau
            e = x * math.cos(a) + y * math.sin(a)
            P.append(np.array(at) + e * size * part * 1.1), N.append(e + look * 0.5)
            U.append(((u0 + u1) / 2 + (u1 - u0) / 2 * part * math.cos(a), (v0 + v1) / 2 + (v1 - v0) / 2 * part * math.sin(a)))
        self.add(P, N, U, [(0, 1 + i, 1 + (i + 1) % 4) for i in range(4)], 1.0, 1)

    def bell(self, at, look, size, spin):
        """A harebell hanging the way it looks: crown, waist and mouth, four-sided."""
        u0, v0, u1, v1 = R["bell"]
        look = unit(look)
        x = unit(np.cross(look, (0.31, 0.95, 0.02)))
        y = np.cross(look, x)
        P, N, U = [np.array(at)], [UP - look * 0.3], [((u0 + u1) / 2, v1 - 0.03 * (v1 - v0))]
        for f, h, v in ((0.72, 0.55, 0.62), (1.0, 1.95, 0.0)):
            for i in range(5):
                a = i / 4 * math.tau + spin
                e = x * math.cos(a) + y * math.sin(a)
                P.append(np.array(at) + (e * f + look * h) * size), N.append(e + UP * 0.6)
                U.append((u0 + (u1 - u0) * i / 4, v0 + (v1 - v0) * v))
        T = [(0, 1 + i, 2 + i) for i in range(4)]
        for i in range(4):
            T += [(1 + i, 6 + i, 7 + i), (1 + i, 7 + i, 2 + i)]
        self.add(P, N, U, T, 1.0, 1)

    def arrays(self):
        P = np.array(self.P)
        return dict(P=P, N=np.array(self.N), U=np.array(self.U), C=np.array(self.C), B=np.stack([np.maximum(P[:, 2], 0), np.array(self.H, float)], 1), T=np.array(self.T))


# ---------------------------------------------------------------- grass
def low(seed, pairs, long, wide, pick, over=0.055, lean=((8, 24), (50, 78))):
    """A patch, not a rosette: pairs of cards back to back on one foot, crossing it, so that no bare middle shows from above; the pairs lie anyhow."""
    p = Plant(seed)
    r = p.r
    a0 = r.uniform(0, math.tau)
    for i in range(pairs):
        a, w = a0 + i * 2.2 + r.uniform(-0.4, 0.4), a0 + i * math.pi / pairs + r.uniform(-0.35, 0.35)
        q = turn(a) * over * (r.uniform(0.7, 1.2) if pairs > 1 else 0)
        for s in (0, math.pi):
            d = turn(w + s) * -0.014
            p.card(f"low{r.choice(pick)}", (q[0] + d[0], q[1] + d[1]), w + s + r.uniform(-0.22, 0.22), wide * r.uniform(0.85, 1.15), long * r.uniform(0.75, 1.15), (r.uniform(*lean[0]), r.uniform(*lean[1])), 2,
                   r.uniform(0.90, 1.0), r.random() < 0.5, 1.14, r.uniform(-0.15, 0.15))
    return p


def seam(seed, pairs, length, pick):
    """Along a joint (x): pairs of cards that stand in it and lap over the tile on either side, long and short."""
    p = Plant(seed)
    r = p.r
    for i in range(pairs):
        x = (i + 0.5) / pairs * length - length / 2 + r.uniform(-0.03, 0.03)
        w = math.pi / 2 + r.uniform(-0.5, 0.5)
        for s in (0, math.pi):
            p.card(f"low{r.choice(pick)}", (x + r.uniform(-0.03, 0.03), -math.sin(w + s) * 0.012), w + s + r.uniform(-0.25, 0.25), 0.215 * r.uniform(0.85, 1.2), 0.122 * r.uniform(0.70, 1.2), (r.uniform(8, 26), r.uniform(54, 80)), 2,
                   r.uniform(0.90, 1.0), r.random() < 0.5, 1.12, r.uniform(-0.15, 0.15))
    return p


def tall(seed, n, long, pick, short=2):
    p = Plant(seed)
    r = p.r
    a0 = r.uniform(0, math.tau)
    for i in range(n):
        a = a0 + i / n * math.tau + r.uniform(-0.3, 0.3)
        d = -r.uniform(0.012, 0.030)                              # the cards cross the middle
        p.card(f"tall{r.choice(pick)}", (math.cos(a) * d, math.sin(a) * d), a, 0.135 * r.uniform(0.9, 1.15) * long / 0.30, long * r.uniform(0.78, 1.08), (r.uniform(2, 9), r.uniform(26, 52)), 3, r.uniform(0.88, 1.0), r.random() < 0.5, 1.2, r.uniform(-0.10, 0.10))
    for i in range(short):                                        # a skirt of low blades round its foot
        a = a0 + (i + 0.5) / short * math.tau
        p.card(f"low{r.choice((0, 2, 5))}", (math.cos(a) * -0.01, math.sin(a) * -0.01), a, 0.20, 0.13, (15, 66), 2, 0.9, r.random() < 0.5)
    return p


# ---------------------------------------------------------------- flowers
def stand(p, n, high, spread, thick, rect="stem"):
    """n stems from one foot, each its own height: where each ends, and round which way its head looks."""
    r, a0 = p.r, p.r.uniform(0, math.tau)
    for i in range(n):
        a = a0 + i * 2.4 + r.uniform(-0.5, 0.5)
        h = high[0] + (high[1] - high[0]) * ((i + 0.5 + r.uniform(-0.4, 0.4)) / n)
        d = spread * r.uniform(0.35, 1.0)
        foot, top = turn(a) * 0.012 * (n > 1), turn(a) * d + UP * h
        foot[2] = -0.005
        p.stem(foot, top, turn(a + r.uniform(-1, 1))[:2] * -0.12 * d, thick, rect)
        yield top, turn(a + r.uniform(-0.7, 0.7)), i


def leaves(p, rect, n, wide, long, lean):
    a0 = p.r.uniform(0, math.tau)
    for i in range(n):
        a = a0 + i / n * math.tau + p.r.uniform(-0.3, 0.3)
        p.card(rect, turn(a)[:2] * 0.012, a, wide, long * p.r.uniform(0.85, 1.1), lean, 2, p.r.uniform(0.86, 1.0), p.r.random() < 0.5)


def daisy(seed, n, high=(0.12, 0.215)):
    p = Plant(seed)
    r = p.r
    for top, way, i in stand(p, n, high, 0.085, 0.0022):
        s = r.uniform(0.0230, 0.0285)
        look = UP * 0.95 + way * r.uniform(0.25, 0.75)
        p.head("daisy1" if r.random() < 0.3 else "daisy0", top, look, s, ((0, 0), (1, r.uniform(-0.10, 0.22))), 6, r.uniform(0, 6))
        p.dome("daisy0", top + unit(look) * 0.0008, look, s, 0.0065)
    leaves(p, "leaf_daisy", 3 if n > 3 else 2, 0.085, 0.062, (38, 72))
    return p


def buttercup(seed, n, high=(0.16, 0.27)):
    p = Plant(seed)
    r = p.r
    for top, way, i in stand(p, n, high, 0.095, 0.0018):
        p.head("buttercup", top, UP + way * r.uniform(0.2, 0.7), r.uniform(0.0170, 0.0205), ((0, 0), (0.94, 0.42)), 6, r.uniform(0, 6))
    leaves(p, "leaf_butter", 3 if n > 3 else 2, 0.095, 0.105, (12, 52))
    return p


def poppy(seed, n, high=(0.21, 0.29)):
    p = Plant(seed)
    r = p.r
    for top, way, i in stand(p, n, high, 0.075, 0.0022, "stem_red"):
        p.head("poppy", top, UP + way * r.uniform(0.35, 0.8), r.uniform(0.0265, 0.0295), ((0, 0), (0.55, 0.16), (0.98, 0.62)), 7, r.uniform(0, 6))
    leaves(p, "leaf_poppy", 3 if n > 1 else 2, 0.10, 0.125, (10, 50))
    return p


def harebell(seed, n, high=(0.16, 0.25)):
    p = Plant(seed)
    r = p.r
    for top, way, i in stand(p, n, high, 0.07, 0.0015):
        for k in range(2 if i % 2 == 0 else 1):
            w = turn(math.atan2(way[1], way[0]) + k * 2.6)
            fork = top * (1 - 0.14 * k)
            at = fork + w * r.uniform(0.010, 0.016) + UP * (0.001 if k == 0 else 0.007)
            p.thread(fork - UP * 0.004, at, 0.0011)
            p.bell(at, -UP * 0.9 + w * r.uniform(0.3, 0.8), r.uniform(0.0140, 0.0165), r.uniform(0, 6))
    leaves(p, "leaf_bell", 2, 0.075, 0.12, (6, 48))
    return p


def clover(seed, n, high=(0.070, 0.115), leafy=6):
    p = Plant(seed)
    r = p.r
    for top, way, i in stand(p, n, high, 0.075, 0.0018):
        p.head("clover", top + UP * 0.006, UP + way * 0.2, r.uniform(0.0150, 0.0185), ((0, 0.95), (0.80, 0.45), (0.98, -0.50)), 5, r.uniform(0, 6))
    a0 = r.uniform(0, 6)
    u0, v0, u1, v1 = R["trefoil"]
    for i in range(leafy):
        a, d, h = a0 + i * 2.4, r.uniform(0.02, 0.105), r.uniform(0.030, 0.062)
        q, s = turn(a) * d + UP * h, r.uniform(0.016, 0.022)
        look = unit(UP + turn(a) * r.uniform(0.1, 0.4))
        x = unit(np.cross(look, turn(a + r.uniform(0, 3))))
        y = np.cross(look, x)
        p.add([q - x * s - y * s, q + x * s - y * s, q + x * s + y * s, q - x * s + y * s], [look] * 4, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [(0, 1, 2), (0, 2, 3)], r.uniform(0.85, 1))
        s0, t0, s1, t1 = R["stem"]
        e, f = turn(a + 1.57) * 0.0013, turn(a) * d * 0.4
        p.add([f - e, f + e, q], [UP] * 3, [((s0 + s1) / 2, t0 + 0.01)] * 2 + [((s0 + s1) / 2, t1 - 0.01)], [(0, 1, 2)], 0.9)
    return p


R = {}


def models():
    m = {}
    m["low_a"], m["low_b"], m["low_c"] = low(1, 3, 0.150, 0.225, (0, 2, 5)), low(2, 2, 0.140, 0.235, (1, 3, 7), 0.045), low(3, 3, 0.165, 0.205, (0, 4, 6), 0.050, lean=((4, 18), (40, 70)))
    m["tuft_a"], m["tuft_b"] = low(4, 1, 0.105, 0.170, (0, 1, 7)), low(5, 2, 0.090, 0.140, (2, 3, 5), 0.035)
    m["seam_a"], m["seam_b"] = seam(6, 3, 0.48, (0, 2, 5)), seam(7, 2, 0.36, (1, 3, 5, 7))
    m["tall_a"], m["tall_b"], m["tall_c"] = tall(8, 5, 0.31, (0, 1, 4)), tall(9, 5, 0.27, (0, 3, 5)), tall(10, 4, 0.34, (2, 4, 0))
    m["daisy_a"], m["daisy_b"], m["daisy_c"] = daisy(11, 5), daisy(12, 3, (0.10, 0.18)), daisy(13, 1, (0.14, 0.16))
    m["buttercup_a"], m["buttercup_b"] = buttercup(14, 5), buttercup(15, 2, (0.15, 0.23))
    m["poppy_a"], m["poppy_b"] = poppy(16, 3), poppy(17, 1, (0.24, 0.27))
    m["harebell_a"], m["harebell_b"] = harebell(18, 3), harebell(19, 2, (0.15, 0.22))
    m["clover_a"], m["clover_b"] = clover(20, 3), clover(21, 2, (0.06, 0.09), 7)
    return m


def picture(o, path):
    raw = open(path, "rb").read()
    o.j["images"] = [dict(bufferView=o.view(raw), mimeType="image/webp")]
    o.j["samplers"] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    o.j["textures"] = [dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))]
    return len(raw)


def write(m):
    o = gw.Out()
    size = picture(o, os.path.join(OUT, "atlas.webp"))
    o.j["materials"] = [dict(name="plant_meadow", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=0.85), alphaMode="MASK", alphaCutoff=0.5, doubleSided=True)]
    for name, a in m.items():
        c = np.repeat(a["C"][:, None], 3, 1)
        d, _, _ = o.prim(a["P"], a["N"], a["T"], a["U"], color=c, mat=0)
        d["attributes"]["POSITION"] = o.acc(gw.up(a["P"]).astype(np.float32), False, 34962, True)          # in metres as they are: _BEND is scaled by the plant's own size alone
        d["attributes"]["_BEND"] = o.acc(a["B"].astype(np.float32), False, 34962)
        o.j["meshes"].append(dict(name=name, primitives=[d]))
        o.j["nodes"].append(dict(name=name, mesh=len(o.j["meshes"]) - 1))
        o.j["scenes"][0]["nodes"].append(len(o.j["nodes"]) - 1)
    o.j["extensionsUsed"], o.j["extensionsRequired"] = ["KHR_mesh_quantization", "EXT_texture_webp"], ["KHR_mesh_quantization", "EXT_texture_webp"]
    p = os.path.join(OUT, "plants__a.glb")
    o.save(p)
    return os.path.getsize(p), size


def main():
    R.update(json.load(open(os.path.join(OUT, "rects.json"))))
    m = {k: p.arrays() for k, p in models().items()}
    np.savez(os.path.join(OUT, "models.npz"), **{f"{k}|{q}": v for k, a in m.items() for q, v in a.items()})
    json.dump({k: dict(triangles=len(a["T"]), bounds=[round(float(v), 3) for v in (*a["P"].min(0), *a["P"].max(0))]) for k, a in m.items()}, open(os.path.join(OUT, "models.json"), "w"), indent=0)
    for k, a in m.items():
        print(f"{k:12s} {len(a['T']):4d} triangles, {a['P'][:, 2].max() * 100:5.1f} cm tall, {(a['P'].max(0) - a['P'].min(0))[:2].max() * 100:5.1f} across")
    if os.path.exists(os.path.join(OUT, "atlas.webp")):
        print("plants__a.glb: %d bytes, of them the picture %d" % write(m))


if __name__ == "__main__":
    main()
