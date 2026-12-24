"""The second version of the kit: one builder and one paint treatment that every proposed model goes through.

A model is a Build: parts are added to it as plain points and faces, each face with a paint (a name in PAINTS or a
'#rrggbb'), and finish() turns it into one mesh with one corner colour, `Col`. In the page's terms that is still a
vertex colour, no textures. What finish() paints on top of the flat colours, the same way for every model:

  crease   how much of the sky a corner sees (rays against the model itself): hidden corners go darker and cooler
  edge     corners on sharp outward edges, and the chamfers a part is built with, go lighter and warmer
  rise     a gradient up the model, darker at its foot
  facet    a small difference from face to face
  gloss    in the colour's alpha: 0 chalk, 0.3 leather, 0.5 varnish, 0.8 metal. The page's material can read it

Sizes are metres, a piece faces -Y, up is +Z, like the rest of the kit.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

V = Vector
TAU = math.tau

# name: (colour, gloss)
PAINTS = {
    # wood
    "wood": ("#96592b", 0.12), "wood_d": ("#6e3c1c", 0.10), "wood_l": ("#c08142", 0.14), "wood_red": ("#8d4524", 0.14), "end": ("#d3a266", 0.05), "end_d": ("#a87443", 0.05),
    "bark": ("#6a4429", 0.0), "bark_d": ("#4a2e20", 0.0), "bark_l": ("#8a5f3a", 0.0), "char": ("#33231d", 0.0), "ember": ("#ff7a24", 0.0),
    # stone, ground
    "stone": ("#85838d", 0.10), "stone_l": ("#a5a1a4", 0.12), "stone_d": ("#5f5c6c", 0.08), "stone_w": ("#8f8279", 0.08), "soot": ("#46414a", 0.0),
    "rock": ("#77707f", 0.08), "rock_l": ("#9a939b", 0.10), "rock_d": ("#544d60", 0.05), "earth": ("#6b4632", 0.0), "earth_d": ("#4c3029", 0.0), "path": ("#c0854f", 0.0), "path_l": ("#d49c62", 0.0),
    # plants
    "leaf": ("#79ad2f", 0.06), "leaf_l": ("#a9cf45", 0.08), "leaf_d": ("#4a8228", 0.04), "pine": ("#2f8048", 0.05), "pine_l": ("#57a452", 0.06), "pine_d": ("#1d5a3b", 0.03),
    "grass": ("#5f9f2c", 0.05), "grass_l": ("#a3cb48", 0.06), "grass_d": ("#3a7428", 0.02), "stem": ("#5d8f33", 0.02), "petal": ("#fbf4e4", 0.10), "petal_s": ("#e4d3c4", 0.05), "pollen": ("#f0ae2b", 0.05),
    "moss": ("#6c9a2c", 0.0), "moss_l": ("#93b93c", 0.0), "snow": ("#eef3fb", 0.20), "snow_d": ("#bccbe6", 0.10),
    # metal
    "iron": ("#4b4d5c", 0.75), "iron_l": ("#7d8090", 0.80), "iron_d": ("#2f303c", 0.60), "steel": ("#a9afba", 0.90), "steel_d": ("#6d7383", 0.80), "brass": ("#d99e36", 0.85), "brass_d": ("#96631f", 0.70), "rust": ("#8d4b28", 0.15), "gold": ("#f2bd45", 0.90),
    # cloth, leather, rope
    "leather": ("#7a4527", 0.35), "leather_l": ("#a5653a", 0.35), "leather_d": ("#4a2b1d", 0.30), "strap": ("#38231a", 0.40), "linen": ("#cbb58a", 0.0), "linen_d": ("#94805c", 0.0), "linen_l": ("#e9dab4", 0.0),
    "rope": ("#d08a3e", 0.05), "rope_d": ("#9c642c", 0.0), "rope_l": ("#edbb6e", 0.05), "sackcloth": ("#b98d57", 0.0), "sackcloth_l": ("#d3ac74", 0.0), "sackcloth_d": ("#7f5a34", 0.0),
    "red": ("#c2421f", 0.05), "red_d": ("#8a2a1b", 0.03), "red_l": ("#e5682d", 0.05), "thread": ("#efdcae", 0.0),
    # bone, ink, glow
    "bone": ("#dccfae", 0.0), "bone_d": ("#a08a66", 0.0), "bone_l": ("#f1e8cf", 0.05), "ink": ("#1b1418", 0.10), "wax": ("#eedcae", 0.45), "wax_d": ("#cba768", 0.40),
}
GLOW = {}           # name: (colour, strength): faces that are light themselves
GLOW.update(fire_w=("#fff3b0", 5.0), fire_y=("#ffc93a", 3.4), fire_o=("#ff8a1e", 2.4), fire_r=("#e8420f", 1.5), lamp=("#ffc65c", 3.0), lamp_hot=("#fff0bd", 5.5), ember_hot=("#ff6a1c", 2.6),
            soul=("#8fe9ff", 3.2), soul_g=("#a6ff8f", 3.0), orb=("#c07bff", 3.2), orb_hot=("#f1d6ff", 5.0))


GAIN = 1.22         # the paints are named a little under what the page's light needs


def lin(h):
    if not isinstance(h, str):
        return tuple(h)
    h = h.lstrip("#")
    s = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in s)


def paint_of(p):
    """(linear rgb, gloss, glow strength) of a paint."""
    if p in GLOW:
        return lin(GLOW[p][0]), 0.0, GLOW[p][1]
    if isinstance(p, tuple):                                 # ("#rrggbb", gloss)
        return lin(p[0]), p[1], 0.0
    if p in PAINTS:
        return lin(PAINTS[p][0]), PAINTS[p][1], 0.0
    return lin(p), 0.05, 0.0


def mixp(a, b, t):
    (ca, ga, _), (cb, gb, _) = paint_of(a), paint_of(b)
    c = [x + (y - x) * t for x, y in zip(ca, cb)]
    s = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in c]
    return ("#" + "".join("%02x" % max(0, min(255, round(x * 255))) for x in s), ga + (gb - ga) * t)


def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1.0):
    """Place: turned about X, then Y, then Z (degrees), scaled, then moved."""
    S = Matrix.Diagonal((*(s if hasattr(s, "__len__") else (s, s, s)), 1))
    d = math.radians
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(d(rz), 4, "Z") @ Matrix.Rotation(d(ry), 4, "Y") @ Matrix.Rotation(d(rx), 4, "X") @ S


def along(a, b, ref=(0, 0, 1)):
    """A matrix whose Z runs from a toward b, at a."""
    a, b = V(a), V(b)
    z = (b - a).normalized()
    r = V(ref)
    if abs(z.dot(r)) > 0.97:
        r = V((0, 1, 0)) if abs(z.y) < 0.9 else V((1, 0, 0))
    x = r.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = a
    return m


def curve(pts, n):
    """n points along a smooth line through pts (Catmull-Rom), evenly in parameter."""
    pts = [V(p) for p in pts]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / (n - 1)) for i in range(n)]
    P = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(n):
        x = i / (n - 1) * (len(pts) - 1)
        k = min(len(pts) - 2, int(x))
        t = x - k
        a, b, c, d = P[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


class Build:
    def __init__(self, name, seed=1):
        self.name, self.r = name, random.Random(seed)
        self.v, self.f, self.p, self.e, self.b, self.part = [], [], [], [], [], []
        self.M, self.bone, self.parts = Matrix.Identity(4), "", 0
        self.stack = []

    # ---- where the next parts go, and which bone carries them
    def at(self, M=None, bone=None):
        self.stack.append((self.M, self.bone))
        if M is not None:
            self.M = self.M @ M
        if bone is not None:
            self.bone = bone
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.M, self.bone = self.stack.pop()

    def raw(self, verts, faces, paint, edge=0.0, M=None):
        """Points and faces; paint is one paint or one a face, edge (0 to 1, how much of a lit edge it is) likewise."""
        base, m = len(self.v), self.M @ M if M is not None else self.M
        flip = m.determinant() < 0
        self.v += [m @ V(p) for p in verts]
        many, emany = isinstance(paint, list), isinstance(edge, list)
        for i, f in enumerate(faces):
            f = [base + k for k in f]
            self.f.append(f[::-1] if flip else f)
            self.p.append(paint[i] if many else paint)
            self.e.append(edge[i] if emany else edge)
            self.b.append(self.bone)
            self.part.append(self.parts)
        self.parts += 1
        return base

    # ---- parts
    def box(self, size, M=None, paint="wood", ch=None, taper=(1, 1), wob=0.0, ends=None, axis=0, low=None):
        """A chamfered block. taper: the top's size over the foot's. ends: the paint of the two ends on `axis`."""
        x, y, z = (s / 2 for s in size)
        ch = min(size) * 0.14 if ch is None else ch
        ch = min(ch, min(size) * 0.45)
        vs, idx = [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    k = taper if sz > 0 else (1, 1)
                    j = V((self.r.uniform(-wob, wob) for _ in range(3))) if wob else V((0, 0, 0))
                    c = V((sx * x * k[0], sy * y * k[1], sz * z)) + j
                    for a in range(3):                       # the corner's point on the face across axis a
                        d = V((sx * ch, sy * ch, sz * ch))
                        d[a] = 0
                        idx[sx, sy, sz, a] = len(vs)
                        vs.append(c - d)
        fs, ps, es = [], [], []
        g = lambda s, a: idx[(*s, a)]                                                       # noqa: E731
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[a], k[b], k[c] = s, u, w
                    q.append(g(k, a))
                fs.append(q if s > 0 else q[::-1])
                ps.append(ends if ends and a == axis else low if low and a == 2 and s < 0 else paint)
                es.append(0.0)
            for u in (-1, 1):                                # the chamfers along a
                for w in (-1, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[a], k0[b], k0[c] = -1, u, w
                    k1[a], k1[b], k1[c] = 1, u, w
                    q = [g(k0, b), g(k1, b), g(k1, c), g(k0, c)]
                    fs.append(q if u * w > 0 else q[::-1])
                    ps.append(paint)
                    es.append(1.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = [idx[sx, sy, sz, 0], idx[sx, sy, sz, 1], idx[sx, sy, sz, 2]]
                    fs.append(q if sx * sy * sz > 0 else q[::-1])
                    ps.append(paint)
                    es.append(1.0)
        return self.raw(vs, fs, ps, es, M)

    def beam(self, a, b, w, d=None, paint="wood", ref=(0, 0, 1), **kw):
        """A block from a to b, w across and d deep."""
        a, b = V(a), V(b)
        L = (b - a).length
        return self.box((w, d or w, L), along(a, b, ref) @ Matrix.Translation((0, 0, L / 2)), paint, axis=2, **kw)

    def rings(self, rings, paint, close=(True, True), edge=0.0, M=None, caps=None):
        """A skin over rings of points (all the same count, or 1 for a tip). paint: one, a list a band, or fn(band, side)."""
        vs, start = [], []
        for r in rings:
            start.append(len(vs))
            vs += r
        fs, ps, es = [], [], []
        pick = (lambda i, k: paint(i, k)) if callable(paint) else (lambda i, k: paint[i]) if isinstance(paint, list) else (lambda i, k: paint)
        epick = (lambda i: edge[i]) if isinstance(edge, list) else (lambda i: edge)
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            n, A, B = max(len(a), len(b)), start[i], start[i + 1]
            for k in range(n):
                k1 = (k + 1) % n
                if len(a) == 1:
                    fs.append([A, B + k1, B + k])
                elif len(b) == 1:
                    fs.append([A + k, A + k1, B])
                else:
                    fs.append([A + k, A + k1, B + k1, B + k])
                ps.append(pick(i, k))
                es.append(epick(i))
        c = caps or (pick(0, 0), pick(len(rings) - 2, 0))
        if close[0] and len(rings[0]) > 2:
            fs.append(list(range(len(rings[0])))[::-1])
            ps.append(c[0])
            es.append(0)
        if close[1] and len(rings[-1]) > 2:
            fs.append([start[-1] + k for k in range(len(rings[-1]))])
            ps.append(c[1])
            es.append(0)
        return self.raw(vs, fs, ps, es, M)

    def lathe(self, prof, seg=10, paint="wood", M=None, squash=1.0, wob=0.0, phase=0.0, close=(True, True), edge=0.0, caps=None, fn=None):
        """Turned about Z: prof is [(radius, height)]. fn(angle, i) scales the radius."""
        rs = []
        for i, (r, z) in enumerate(prof):
            if r <= 1e-6:
                rs.append([V((0, 0, z))])
                continue
            q = []
            for k in range(seg):
                a = (k + phase) / seg * TAU
                rr = r * (1 + self.r.uniform(-wob, wob)) * (fn(a, i) if fn else 1)
                q.append(V((math.cos(a) * rr, math.sin(a) * rr * squash, z + self.r.uniform(-wob, wob) * r * 0.5)))
            rs.append(q)
        return self.rings(rs, paint, close, edge, M, caps)

    def tube(self, pts, radii, sides=6, paint="rope", close=(True, True), flat=1.0, ref=(0, 0, 1), twist=0.0, shape=None, M=None, edge=0.0, caps=None):
        """A limb along points. radii: one or one a point (0 at an end is a point). shape(k) scales side k's radius."""
        pts = [V(p) for p in pts]
        n = len(pts)
        radii = radii if hasattr(radii, "__len__") else [radii] * n
        rs, up = [], V(ref)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            side = d.cross(up)
            if side.length < 1e-3:
                side = d.cross(V((0.3, 1, 0.1)))
            side.normalize()
            up = side.cross(d).normalized()
            if radii[i] <= 1e-6:
                rs.append([p])
                continue
            q = []
            for k in range(sides):
                a = k / sides * TAU + twist * i
                rr = radii[i] * (shape(k) if shape else 1)
                q.append(p + (side * math.cos(a) + up * math.sin(a) * flat) * rr)
            rs.append(q)
        return self.rings(rs, paint, close, edge, M, caps)

    def cord(self, pts, r, turns=9.0, n=None, paint="rope", dark="rope_d", light="rope_l", M=None, strands=3):
        """A laid rope: three strands wound round each other, with the lay showing as a dark groove."""
        L = sum((V(a) - V(b)).length for a, b in zip(pts, pts[1:]))
        n = n or max(4, int(L / (r * 1.7)))
        s = strands * 2
        line = curve(pts, n) if len(pts) != n else pts
        return self.tube(line, r, s, paint=lambda i, k: light if k % 2 else paint, twist=TAU / s * 0.5 * (turns / 9.0),
                         shape=lambda k: 1.10 if k % 2 else 0.86, M=M, caps=(dark, dark))

    def ball(self, at, r, sub=1, paint="stone", wob=0.0, M=None, fn=None):
        """A faceted ball, r one radius or three. fn(unit normal) picks a paint."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        r = V(r) if hasattr(r, "__len__") else V((r, r, r))
        dirs = [v.co.normalized() for v in bm.verts]
        vs = [V(at) + V((d.x * r.x, d.y * r.y, d.z * r.z)) * (1 + self.r.uniform(-wob, wob)) for d in dirs]
        fs = [[v.index for v in f.verts] for f in bm.faces]
        ps = [fn((dirs[a] + dirs[b] + dirs[c]).normalized()) for a, b, c in fs] if fn else paint
        bm.free()
        return self.raw(vs, fs, ps, 0.0, M)

    def hull(self, pts, paint="stone", M=None, fn=None, flat=0.12):
        """The skin round a cloud of points. Neighbouring facets that nearly agree are made one."""
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        junk = {g for k in ("geom_interior", "geom_unused") for g in res[k] if isinstance(g, bmesh.types.BMVert)}
        bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=flat, verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.verts.index_update()
        vs = [v.co.copy() for v in bm.verts]
        fs = [[v.index for v in f.verts] for f in bm.faces]
        ps = [fn(f.normal.copy(), f.calc_center_median()) for f in bm.faces] if fn else paint
        bm.free()
        return self.raw(vs, fs, ps, 0.0, M)

    def stone(self, at, r, paint="stone", light="stone_l", dark="stone_d", n=22, floor=None, M=None, moss=0.0):
        """A chipped boulder: a hull with its top planes lighter, and moss on some if asked."""
        r = V(r) if hasattr(r, "__len__") else V((r, r, r))
        pts = []
        for i in range(n):
            z = 1 - 2 * (i + 0.5) / n
            a = i * 2.39996 + self.r.uniform(-0.35, 0.35)
            q = math.sqrt(max(0, 1 - z * z))
            k = self.r.uniform(0.84, 1.08)
            p = V(at) + V((math.cos(a) * q * r.x, math.sin(a) * q * r.y, z * r.z)) * k
            if floor is not None:
                p.z = max(p.z, floor)
            pts.append(p)
        def fn(no, c):
            if moss and no.z > 0.55 and self.r.random() < moss:
                return "moss" if self.r.random() < 0.6 else "moss_l"
            return light if no.z > 0.6 else dark if no.z < -0.1 else paint if self.r.random() < 0.75 else mixp(paint, light, 0.5)
        return self.hull(pts, paint, M, fn)

    def prism(self, outline, depth, M=None, paint="wood", ch=0.0, back=None, side=None):
        """A flat outline (x, z) given a depth along Y, its front edge chamfered."""
        n, d = len(outline), depth / 2
        c = V((sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        if area < 0:
            outline = outline[::-1]
        def ring(y, k):
            out = []
            for i in range(n):
                a, p, b = V(outline[i - 1]), V(outline[i]), V(outline[(i + 1) % n])
                e0, e1 = (p - a).normalized(), (b - p).normalized()
                nrm = V((-(e0.y + e1.y), e0.x + e1.x))
                nrm = nrm.normalized() if nrm.length > 1e-6 else (c - p).normalized()
                q = p + nrm * k
                out.append(V((q.x, y, q.y)))
            return out
        rs = [ring(-d, ch), ring(-d + ch, 0), ring(d - ch, 0), ring(d, ch)] if ch else [ring(-d, 0), ring(d, 0)]
        side = side or paint
        fs, ps, es, vs = [], [], [], [p for r in rs for p in r]
        for i in range(len(rs) - 1):
            for k in range(n):
                k1 = (k + 1) % n
                fs.append([i * n + k, i * n + k1, (i + 1) * n + k1, (i + 1) * n + k][::-1])
                ps.append(side)
                es.append(1.0 if ch and i != 1 else 0.0)
        # caps as fans round ears cut by bmesh later (finish triangulates)
        fs.append(list(range(n)))
        fs.append([(len(rs) - 1) * n + k for k in range(n)][::-1])
        ps += [paint, back or paint]
        es += [0, 0]
        return self.raw(vs, fs, ps, es, M)

    def blade(self, foot, way, lean, tall, wide, paints=("grass_d", "grass", "grass_l"), seg=3, fold=0.35, M=None, droop=1.6):
        """A leaf of grass: folded down its middle, bending over toward its tip."""
        foot, way = V(foot), V(way).normalized()
        across = V((-way.y, way.x, 0)).normalized()
        vs, fs, ps = [], [], []
        for i in range(seg):
            t = i / seg
            w = wide * (0.62 + 0.75 * t) * (1 - t) ** 0.55 if i else wide * 0.62
            mid = foot + V((0, 0, tall * (t - 0.10 * lean * t * t))) + way * (lean * tall * t ** droop)
            vs += [mid - across * w, mid - way * w * fold, mid + across * w]
        tip = len(vs)
        vs.append(foot + V((0, 0, tall * (1 - 0.18 * lean))) + way * (lean * tall))
        for i in range(seg):
            a, b = i * 3, i * 3 + 3
            q = paints[min(len(paints) - 1, int(i / seg * len(paints) + 0.01))]
            if i < seg - 1:
                fs += [[a, a + 1, b + 1, b], [a + 1, a + 2, b + 2, b + 1]]
            else:
                fs += [[a, a + 1, tip], [a + 1, a + 2, tip]]
            ps += [q, q]
        return self.raw(vs, fs, ps, 0.0, M)

    def take(self, o, paint=None, M=None, bone=None, rename=None, keep=None):
        """Take in a Blender mesh. paint: one, a fn(centre, normal, material name, colour) or None for its own colours."""
        me = o.data
        m = (M if M is not None else o.matrix_world)
        n3 = m.to_3x3().inverted().transposed()
        ca = me.color_attributes[0] if len(me.color_attributes) else None
        names = [(x.name if x else "") for x in me.materials] or [""]
        vs, fs, ps, back = [], [], [], {}
        for p in me.polygons:
            c, nn = m @ p.center, (n3 @ p.normal).normalized()
            if keep and not keep(c, nn):
                continue
            if ca is not None:
                i = p.loop_indices[0] if ca.domain == "CORNER" else p.vertices[0]
                own = tuple(ca.data[i].color[:3])
            else:
                own = (0.5, 0.5, 0.5)
            q = paint(c, nn, names[min(p.material_index, len(names) - 1)], own) if callable(paint) else paint if paint is not None else (own, 0.05)
            f = []
            for v in p.vertices:
                if v not in back:
                    back[v] = len(vs)
                    vs.append(m @ me.vertices[v].co)
                f.append(back[v])
            fs.append(f)
            ps.append(q)
        old = self.bone
        if bone is not None:
            self.bone = bone
        self.raw(vs, fs, ps, 0.0)
        self.bone = old

    # ---- the paint, and the mesh
    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def finish(self, col, ao=0.46, reach=None, edge=0.50, rise=0.13, jitter=0.07, sharp=28.0, occluders=None, rays=12, cool=(0.72, 0.74, 0.95), warm=(1.0, 0.93, 0.80), ground=None, name=None, lit=False):
        """One mesh object in collection `col`. Returns it."""
        name = name or self.name
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        verts = [bm.verts.new(p) for p in self.v]
        tag = bm.faces.layers.int.new("src")
        for i, f in enumerate(self.f):
            if len(set(f)) < 3:
                continue
            try:
                bm.faces.new([verts[k] for k in f])[tag] = i
            except ValueError:
                pass
        # each part's faces outward (parts are closed or nearly), then triangles
        bmesh.ops.triangulate(bm, faces=bm.faces[:], ngon_method="EAR_CLIP")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context="FACES_ONLY")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.verts.index_update()
        bm.faces.index_update()
        bm.normal_update()
        faces = bm.faces[:]
        src = [f[tag] for f in faces]
        co = [v.co.copy() for v in bm.verts]
        lo = V([min(c[i] for c in co) for i in range(3)])
        hi = V([max(c[i] for c in co) for i in range(3)])
        size = max(hi - lo)
        reach = reach or size * 0.22
        tree = BVHTree.FromPolygons(co + [p for t in (occluders or []) for p in t[0]],
                                    [[v.index for v in f.verts] for f in faces] + self._shift(occluders, len(co)))
        # sharp outward edges, by place so that parts built with split points still count
        key = lambda c: (round(c.x, 4), round(c.y, 4), round(c.z, 4))                         # noqa: E731
        bend = {}
        for ed in bm.edges:
            lf = ed.link_faces
            if len(lf) == 2:
                a, b = lf
                ang = a.normal.angle(b.normal, 0.0)
                if ang > math.radians(sharp):
                    mid = (a.calc_center_median() + b.calc_center_median()) / 2
                    k = min(1.0, (ang - math.radians(sharp)) / 1.0)
                    if (mid - ed.verts[0].co).dot(a.normal + b.normal) < 0:
                        for v in ed.verts:
                            bend[key(v.co)] = max(bend.get(key(v.co), 0), k)
        dirs = []
        for i in range(rays):                                # cosine spread
            u, a = (i + 0.5) / rays, i * 2.39996
            q = math.sqrt(u)
            dirs.append((q * math.cos(a), q * math.sin(a), math.sqrt(1 - u)))
        rng = random.Random(7)
        shade = {}
        F_co, F_gl, glow_i = np.ones((len(faces) * 3, 4), np.float32), {}, np.zeros(len(faces), np.int32)
        gl_names = []
        for fi, f in enumerate(faces):
            s = src[fi]
            rgb, gloss, glow = paint_of(self.p[s])
            if glow:
                nm = self.p[s]
                if nm not in gl_names:
                    gl_names.append(nm)
                glow_i[fi] = 1 + gl_names.index(nm)
                F_co[fi * 3:fi * 3 + 3, :3] = rgb
                continue
            if (s, "j") not in shade:
                shade[s, "j"] = 1 + rng.uniform(-jitter, jitter)
            j = GAIN * shade[s, "j"] * (1 + rng.uniform(-jitter, jitter) * 0.35)
            n = f.normal
            x = n.orthogonal().normalized()
            y = n.cross(x)
            mid = f.calc_center_median()
            for k, v in enumerate(f.verts):
                p = v.co.lerp(mid, 0.18) + n * size * 0.0015
                hit = 0.0
                for dx, dy, dz in dirs:
                    d = x * dx + y * dy + n * dz
                    t = tree.ray_cast(p, d, reach)
                    if t[0] is not None:
                        hit += 1 - 0.55 * (t[3] / reach)
                    elif ground is not None and d.z < -1e-4 and (p.z - ground) / -d.z < reach:
                        hit += 1 - 0.55 * ((p.z - ground) / -d.z / reach)
                o = min(1.0, hit / rays * 1.35) * ao
                e = max(self.e[s], bend.get(key(v.co), 0) * 0.62) * edge * (1 - o)
                h = (v.co.z - lo.z) / max(1e-6, hi.z - lo.z)
                g = j * (1 - rise + 1.5 * rise * h)
                for c in range(3):
                    q = rgb[c] * g * (1 - o * (1.35 - 0.6 * cool[c] / 0.95 * 0.75))
                    q = q + (warm[c] * 0.9 - q) * e * 0.28 + q * e * 0.75
                    F_co[fi * 3 + k, c] = max(0.0, min(1.0, q))
                F_co[fi * 3 + k, 3] = gloss
        bm.faces.layers.int.remove(tag)
        bm.to_mesh(me)
        bm.free()
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        a.data.foreach_set("color", F_co.ravel())
        me.color_attributes.active_color = a
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        me.materials.append(lit_material() if lit else facet_material())
        for nm in gl_names:
            me.materials.append(glow_material(nm))
        me.polygons.foreach_set("material_index", glow_i)
        me.update()
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        self.vbone = self._bones(co)
        return o

    def _shift(self, occ, base):
        out = []
        for vs, fs in occ or []:
            out += [[base + k for k in f] for f in fs]
            base += len(vs)
        return out

    def _bones(self, co):
        """The bone each part was put on, by place."""
        d = {}
        for f, b in zip(self.f, self.b):
            for k in f:
                d[k] = b
        return {tuple(round(x, 5) for x in self.v[k]): b for k, b in d.items()}


# ---------------------------------------------------------------- materials
def _tree(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    return nt, nt.nodes, nt.links


def facet_material():
    """Reads Col: its colour, and its alpha as gloss. What the page would do in its own material."""
    m = bpy.data.materials.get("rv2_facet")
    if m:
        return m
    m = bpy.data.materials.new("rv2_facet")
    nt, N, L = _tree(m)
    out, b, a = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeAttribute")
    a.attribute_name = "Col"
    L.new(b.outputs[0], out.inputs[0])
    L.new(a.outputs["Color"], b.inputs["Base Color"])

    def ramp(lo, hi, a0, a1):
        n = N.new("ShaderNodeMapRange")
        n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = lo, hi, a0, a1
        L.new(a.outputs["Alpha"], n.inputs[0])
        return n.outputs[0]
    L.new(ramp(0.0, 0.9, 0.95, 0.30), b.inputs["Roughness"])
    L.new(ramp(0.5, 0.9, 0.0, 0.18), b.inputs["Metallic"])
    L.new(ramp(0.0, 0.6, 0.05, 0.6), b.inputs["Specular IOR Level"])
    return m


def lit_material():
    """The facet material with a little of its own light: clouds, which the page would give an emissive."""
    m = bpy.data.materials.get("rv2_lit")
    if m is None:
        m = facet_material().copy()
        m.name = "rv2_lit"
        N, L = m.node_tree.nodes, m.node_tree.links
        b, a = N["Principled BSDF"], next(n for n in N if n.type == "ATTRIBUTE")
        L.new(a.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.22
    return m


def glow_material(name):
    m = bpy.data.materials.get("rv2_glow_" + name) or bpy.data.materials.new("rv2_glow_" + name)
    nt, N, L = _tree(m)
    out, e = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*lin(GLOW[name][0]), 1)
    e.inputs[1].default_value = 1.0
    L.new(e.outputs[0], out.inputs[0])
    return m


# ---------------------------------------------------------------- hanging a mesh on a skeleton
def skin(o, rig, build, sources, extra=None):
    """Bind a finished mesh to a rig. A part put on a bone rides it; the rest takes the weights of the nearest points of
    `sources` (skinned meshes at rest, in the same space). extra(point, weights) may change the weights of a point."""
    pts, ws = [], []
    for s in sources:
        names = {g.index: g.name for g in s.vertex_groups}
        for v in s.data.vertices:
            w = {names[g.group]: g.weight for g in v.groups if g.weight > 0.01 and names[g.group] in rig.data.bones}
            if w:
                pts.append(s.matrix_world @ v.co)
                ws.append(w)
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    groups = {}
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        b = build.vbone.get(tuple(round(x, 5) for x in v.co), "")
        if b:
            w = {b: 1.0}
        else:
            w, total = {}, 0
            for _, i, d in kd.find_n(p, 6):
                k = 1 / (d + 0.004) ** 2
                total += k
                for n, x in ws[i].items():
                    w[n] = w.get(n, 0) + x * k
            w = {n: x / total for n, x in w.items()}
        if extra:
            w = extra(p, w, b) or w
        w = dict(sorted(w.items(), key=lambda e: -e[1])[:4])
        t = sum(w.values()) or 1
        for n, x in w.items():
            groups.setdefault(n, []).append((v.index, x / t))
    for n, vs in groups.items():
        g = o.vertex_groups.new(name=n)
        for i, x in vs:
            g.add([i], x, "REPLACE")
    mod = o.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    return o


def mesh_of(o):
    """(points in the world, faces) of a mesh: an occluder for finish()."""
    return [o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
