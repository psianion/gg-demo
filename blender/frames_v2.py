"""The overall frames and the six looks: today's models and the proposed ones, stood where the page stands them.

    node live.mjs run frames_v2.py GG_RUN=frames GG_IDS="F1 F2 ... F11 L1 ... L6" GG_KINDS="now new near"

What the page drew was written down once (out/v2/page/<id>.json): the camera, the lights, every bone and every loose
piece. The same numbers are put on both sets of models here, so the two pictures differ only in the models (and, in the
looks, in the proposed light). Everything made for a picture is taken away after it.
"""
import importlib
import json
import math
import os
import random
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import goblin_v2 as g2  # noqa: E402
import kit_v2 as k2  # noqa: E402
import party_v2 as pv  # noqa: E402
import review as rv  # noqa: E402
import skeleton_v2 as sk  # noqa: E402

V = Vector
FH = V((600, 0, 0))                                          # where the frames are stood: far from the scene and the studio
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # the page's axes to Blender's
Ci = C.inverted()
UN = 2.769231                                                # island metres in one of the page's units
KIT = rv.KIT
PAGE = os.path.join(rv.WORK, "page")
OUT = os.path.join(rv.PACK, "frames")
AT = Matrix.Translation(FH)

js = lambda f: json.load(open(os.path.join(KIT, f), encoding="utf8"))      # noqa: E731
LAYOUT = js("layout.json")["instances"]
TABLE = js("table.json")
LAND = TABLE["table"]["land"]


def mat(e):
    """A matrix as the page writes it (by columns), in Blender's axes."""
    return C @ Matrix([e[i::4] for i in range(4)]) @ Ci


def raw(e):
    return Matrix([e[i::4] for i in range(4)])


# ---------------------------------------------------------------- the looks
# paper, wash (low, mid, high: as the screen shows them), sky light (over, under, strength), key (colour, strength),
# rim, fire, lantern, how much of a face the snow takes (from, to: how far up it looks), what tints the plants
TODAY = {
    "L1": dict(paper="#f7f5f0", wash=("#f5d2a6", "#f8ead2", "#e9eff0"), hemi=("#e6ecff", "#7a6650", 1.15), key=("#ffd9a8", 1.75), rim=0.0, fire=0.50, lamp=0.0),
    "L2": dict(paper="#161b2b", wash=("#2b3158", "#1b2240", "#10162b"), hemi=("#3f5a9c", "#1d222d", 1.303), key=("#a9c2ff", 0.656), rim=0.875, fire=0.74, lamp=0.49),
    "L3": dict(paper="#eceef0", wash=("#f5d2a6", "#f8ead2", "#e9eff0"), hemi=("#bbc5d5", "#625441", 1.03), key=("#d7d1d1", 0.88), rim=0.0, fire=0.20, lamp=0.0),
    "L4": dict(paper="#f4f8fc", wash=("#f5d2a6", "#f8ead2", "#e9eff0"), hemi=("#e0e8f6", "#77644d", 1.38), key=("#f5e8e1", 1.3125), rim=0.0, fire=0.57, lamp=0.0),
    "L5": dict(paper="#1a1f28", wash=("#2b3158", "#1b2240", "#10162b"), hemi=("#98a4bb", "#4f4538", 1.173), key=("#bccaea", 0.33), rim=0.875, fire=0.30, lamp=0.49),
    "L6": dict(paper="#1b2234", wash=("#2b3158", "#1b2240", "#10162b"), hemi=("#bfc9dd", "#645644", 1.56), key=("#d6e0ff", 0.49), rim=0.875, fire=0.86, lamp=0.48),
}
LOOKS = {
    "L1": dict(paper="#f7f5f0", wash=("#f7d3a2", "#f9ead0", "#e6eff1"), hemi=("#e6eeff", "#8a6f4e", 1.12), key=("#ffd7a0", 1.90), rim=0.35, fire=0.75, lamp=0.0),
    "L2": dict(paper="#151a2c", wash=("#2a2f4c", "#1c2239", "#161b2d"), hemi=("#4a63a8", "#20242f", 1.05), key=("#b4c9ff", 0.80), rim=0.95, fire=1.10, lamp=0.85),
    "L3": dict(paper="#eceef0", wash=("#d3dae0", "#e0e5e9", "#e9ecee"), hemi=("#bccadc", "#5d5a50", 1.10), key=("#dfe0e4", 1.00), rim=0.20, fire=0.40, lamp=0.0),
    "L4": dict(paper="#f1f6fb", wash=("#dbe7f4", "#e8f0f8", "#eef4fa"), hemi=("#dde8fb", "#8f97a6", 1.20), key=("#fff0de", 1.60), rim=0.25, fire=0.80, lamp=0.0),
    "L5": dict(paper="#191e27", wash=("#2a313d", "#20262f", "#1a1f28"), hemi=("#5f7196", "#262830", 1.05), key=("#b8c8e6", 0.50), rim=0.80, fire=0.60, lamp=0.85),
    "L6": dict(paper="#1a2133", wash=("#323b54", "#242c41", "#1b2234"), hemi=("#6f86bd", "#363c4f", 1.10), key=("#cddaff", 0.72), rim=0.95, fire=1.10, lamp=0.85),
}
PALETTES = {                                                 # the page's own tokens, proposed; a look that is not here keeps today's
    "L2": {"--paper": "#151a2c", "--paper-2": "#1c2238", "--paper-3": "#252c45", "--line": "#f0e9da", "--quiet": "#bcb9c8", "--pine": "#5fae74", "--pine-deep": "#86c998"},
    "L4": {"--paper": "#f1f6fb", "--paper-2": "#e6eef7", "--paper-3": "#d9e4f0", "--line": "#1c2431", "--quiet": "#445062", "--pine": "#25664a", "--pine-deep": "#1b4f39"},
    "L5": {"--paper": "#191e27", "--paper-2": "#202631", "--paper-3": "#29303c", "--line": "#e4e6ea", "--quiet": "#b3b8c2", "--pine": "#5aa673", "--pine-deep": "#81c096"},
    "L6": {"--paper": "#1a2133", "--paper-2": "#222a40", "--paper-3": "#2c3650", "--line": "#eef3fa", "--quiet": "#bdc6d6", "--pine": "#5cab7c", "--pine-deep": "#85c79f"},
}
OLD = {
    "L1": {"--paper": "#f7f5f0", "--paper-2": "#efece5", "--paper-3": "#e7e3da", "--line": "#222222", "--quiet": "#4a4844", "--pine": "#2f6b3f", "--pine-deep": "#24532f"},
    "L3": {"--paper": "#eceef0", "--paper-2": "#e3e6ea", "--paper-3": "#d9dde3", "--line": "#23272d", "--quiet": "#4a4f57", "--pine": "#2f6b3f", "--pine-deep": "#24532f"},
    "L4": {"--paper": "#f4f8fc", "--paper-2": "#eaf0f7", "--paper-3": "#dfe7f1", "--line": "#1f2530", "--quiet": "#47505e", "--pine": "#2f6b3f", "--pine-deep": "#24532f"},
    "L2": {"--paper": "#161b2b", "--paper-2": "#1d2336", "--paper-3": "#252c42", "--line": "#eee8da", "--quiet": "#b9b6c4", "--pine": "#8cc79a", "--pine-deep": "#a9d8b4"},
    "L5": {"--paper": "#1a1f28", "--paper-2": "#212732", "--paper-3": "#29303c", "--line": "#e4e6ea", "--quiet": "#b3b7c0", "--pine": "#8cc79a", "--pine-deep": "#a9d8b4"},
    "L6": {"--paper": "#1b2234", "--paper-2": "#232b40", "--paper-3": "#2c354c", "--line": "#eef2f8", "--quiet": "#bcc3d2", "--pine": "#8cc79a", "--pine-deep": "#a9d8b4"},
}
SCENE = {"F1": "day", "F2": "day", "F3": "night", "F4": "rain", "F5": "snow", "F6": "day", "F7": "day", "F8": "day", "F9": "day", "F10": "room", "F11": "room",
         "L1": "day", "L2": "night", "L3": "rain", "L4": "snow", "L5": "night rain", "L6": "night snow"}
AS_LOOK = {"day": "L1", "night": "L2", "rain": "L3", "snow": "L4", "night rain": "L5", "night snow": "L6"}


# ---------------------------------------------------------------- weather on the materials
def weathered(m, wx, new):
    """A copy of a material that takes snow on what faces up, or goes darker and glossier in the rain."""
    if m is None or not m.node_tree:
        return m
    name = f"rvf_{m.name}_{wx.replace(' ', '_')}_{'new' if new else 'now'}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return m
    c = m.copy()
    c.name = name
    nt = c.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = b.inputs["Base Color"].links
    src = link[0].from_socket if link else None
    if src is None:
        return c
    night = "night" in wx
    def mixer(kind, fac, a, col):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", kind
        n.inputs[0].default_value = fac
        nt.links.new(a, n.inputs[6])
        n.inputs[7].default_value = (*col, 1)
        return n
    if new and (night or "snow" in wx):                      # the plants lose their summer: duller and cooler
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = 0.72 if "snow" in wx else 0.98
        hs.inputs["Value"].default_value = 0.92 if "snow" in wx else 1.0
        nt.links.new(src, hs.inputs["Color"])
        src = hs.outputs[0]
    if "rain" in wx:
        n = mixer("MULTIPLY", 0.75 if not new else 0.55, src, rv.lin("#afb9c9"))
        src = n.outputs[2]
        for l_ in list(b.inputs["Roughness"].links):
            nt.links.remove(l_)
        b.inputs["Roughness"].default_value = 0.55 if not new else 0.42
    if "snow" in wx:
        geo, sep, mr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        lo, hi = (0.40, 0.85) if not new else (0.45, 0.80)
        mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = lo, hi, 0, 0.92
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], mr.inputs[0])
        n = mixer("MIX", 0, src, rv.lin("#eef3f8" if not new else "#f6f9fe"))
        nt.links.new(mr.outputs[0], n.inputs[0])
        src = n.outputs[2]
    nt.links.new(src, b.inputs["Base Color"])
    return c


class Stage:
    """Copies of models, stood for one picture and taken away after it."""

    def __init__(self, wx="day", new=False):
        self.c = rv.coll("rv_frame", rv.coll("review_v2"))
        self.drop()
        self.wx, self.new = wx, new

    def drop(self):
        for o in list(self.c.objects):
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and d.users == 0:
                (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights if isinstance(d, bpy.types.Light) else bpy.data.armatures).remove(d)

    def put(self, o, M, wx=True):
        """One mesh, its place in its own file kept, moved by M (island metres)."""
        c = o.copy()
        c.parent = None
        c.animation_data_clear()
        for md in list(c.modifiers):
            c.modifiers.remove(md)
        self.c.objects.link(c)
        c.matrix_world = AT @ M @ Matrix.Translation(-V(rv.HOME)) @ o.matrix_world
        c.hide_render = False
        if wx and self.wx != "day" and self.wx != "night" or (wx and self.new and self.wx == "night"):
            for s in c.material_slots:
                m = s.material
                s.link = "OBJECT"
                s.material = weathered(m, self.wx, self.new)
        return c

    def puts(self, objs, M, wx=True, skip=()):
        return [self.put(o, M, wx) for o in objs if o.type == "MESH" and not any(o.get("part", o.name).startswith(s) for s in skip)]

    def mesh(self, name, vs, fs, material):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in vs], [], fs)
        me.materials.append(material)
        o = bpy.data.objects.new(name, me)
        self.c.objects.link(o)
        o.matrix_world = AT
        return o

    def lamp(self, at, colour, power, soft=0.05, kind="POINT", down=None, reach=UN):
        L = bpy.data.lights.new("rvf_lamp", kind)
        L.energy, L.color, L.shadow_soft_size = 4 * math.pi * power * reach * reach, rv.lin(colour), soft
        L.use_shadow = False                                 # as on the page
        o = bpy.data.objects.new("rvf_lamp", L)
        self.c.objects.link(o)
        o.location = FH + V(at)
        if kind == "SPOT":
            L.spot_size, L.spot_blend = math.radians(110), 0.8
        return o


def flat(name, colour, glow=1.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out, em, tr, mx = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "Emission", "BsdfTransparent", "MixShader"))
        em.name, mx.name = "em", "mx"
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    n = m.node_tree.nodes
    n["em"].inputs[0].default_value, n["em"].inputs[1].default_value, n["mx"].inputs[0].default_value = (*rv.lin(colour), 1), glow, alpha
    return m


# ---------------------------------------------------------------- posing
def binds(slot, cache={}):
    """Each joint's place at rest, in the file's own space, from the file."""
    if slot not in cache:
        b = open(os.path.join(KIT, slot + ".glb"), "rb").read()
        n = struct.unpack_from("<I", b, 12)[0]
        g = json.loads(b[20:20 + n])
        body = b[28 + n:]
        nodes, sk_ = g["nodes"], g["skins"][0]
        ac = g["accessors"][sk_["inverseBindMatrices"]]
        bv = g["bufferViews"][ac["bufferView"]]
        a = np.frombuffer(body, "<f4", ac["count"] * 16, bv.get("byteOffset", 0) + ac.get("byteOffset", 0)).reshape(-1, 16)
        cache[slot] = {nodes[j]["name"]: raw(list(map(float, a[i]))).inverted() for i, j in enumerate(sk_["joints"])}
    return cache[slot]


def norm(n):
    return n.replace(".", "").replace("_", "").lower()


def stand_rig(st, objs, slot, skin, faces=None, move=None):
    """Copies of a rig and all that hangs on it, posed."""
    new = {}
    for o in objs:
        if o.type in ("ARMATURE", "MESH"):
            c = o.copy()
            c.animation_data_clear()
            st.c.objects.link(c)
            c.hide_render = False
            new[o] = c
    rig = None
    for o, c in new.items():
        if o.type == "ARMATURE":
            rig = c
            for pb in c.pose.bones:
                pb.matrix_basis = Matrix.Identity(4)
    src = next(o for o in new if o.type == "ARMATURE")
    for o, c in new.items():
        if o.parent in new:
            c.parent = new[o.parent]
            c.parent_type, c.parent_bone = o.parent_type, o.parent_bone
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        elif o.type == "ARMATURE":
            c.parent = None
        for md in c.modifiers:
            if md.type == "ARMATURE":
                md.object = new.get(md.object, md.object)
    pose(rig, slot, skin, src.matrix_world.copy(), move)
    for o, c in new.items():                                 # a skin moves with its rig
        if o.type == "MESH" and o.parent not in new:
            c.parent = None
            c.matrix_world = rig.matrix_world @ src.matrix_world.inverted() @ o.matrix_world
    if faces:
        faces(rig)
    bpy.context.view_layer.update()
    return rig, list(new.values())


def pose(rig, slot, skin, M, move=None):
    """Put the page's bones on a rig (today's or ours: the shared bones have the same rest). M: the rig's place at rest."""
    S = binds(slot)
    rest_world = Matrix.Translation(-V(rv.HOME)) @ M
    bones = {norm(k): v for k, v in skin["bones"].items()}
    want = {}
    for n, b in S.items():
        e = bones.get(norm(n))
        if e:
            D = C @ raw(e) @ b.inverted() @ Ci
            want[norm(n)] = move @ D if move else D
    A = want["root"] @ rest_world
    rig.matrix_world = AT @ A
    Ai = A.inverted()
    done = {}
    for b in rig.data.bones:
        B = b.matrix_local
        above = done[b.parent.name] @ b.parent.matrix_local.inverted() @ B if b.parent else B
        D = want.get(norm(b.name))
        P = Ai @ D @ rest_world @ B if D is not None else above
        rig.pose.bones[b.name].matrix_basis = above.inverted() @ P
        done[b.name] = P
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- the island, dressed
OURS = dict(hero_tree="hero_tree", pine="pine", bush="bush", grass="grass", flowers="flowers", rock_large="rock_large", rock_medium="rock_medium", rock_small="rock_small",
            anvil="anvil", banner="banner", barrel="barrel", bench="bench", chest="chest", crate="crate", seat_log="log_mushrooms", signpost="signpost", table="table", mushroom="mushroom",
            path_stones="path_stones", rubble="rubble", d20="d20")
CAP = dict(hero_tree="hero_tree", pine="pine", bush="bush", rock_large="rock_large", rock_medium="rock_medium", rock_small="rock_small", anvil="anvil", barrel="barrel", bench="bench", chest="chest",
           crate="crate", seat_log="seat_log", signpost="signpost", table="table", mushroom="mushroom", lantern_post="lantern_lit", banner="banner")


def place(i):
    p = i.get("pos") or i["at"]
    s = i.get("scale", 1)
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(i.get("yaw", 0)), 4, "Z") @ Matrix.Scale(s, 4)


def slot_file(i):
    f = i["slot"] + "__" + (i.get("variant") or "")
    if os.path.exists(os.path.join(KIT, f + ".glb")):
        return f
    return next(i["slot"] + e for e in ("__lp", "__a", "__wide") if os.path.exists(os.path.join(KIT, i["slot"] + e + ".glb")))


def ours(name):
    return bpy.data.objects["v2_" + name]


def by_part(slot, part):
    return next(o for o in rv.shipped(slot) if o.type == "MESH" and o.get("part") == part)


def page_mesh(d, name):
    return next((m for m in d["meshes"] if m["name"] == name or norm(m["name"]) == norm(name)), None)


def tuft(p, q, a, b):
    t = max(0.0, min(1.0, (q - a) / (b - a)))
    return t * t * (3 - 2 * t)


def camp(st, d, fid):
    wx, new = st.wx, st.new
    night, rain, snow = "night" in wx, "rain" in wx, "snow" in wx
    grown = page_mesh(d, "land_grow") is not None
    s = TABLE["scroll"]["land"]["s"][min(500, int(round((max(d["u"], d["p"]) - 8) * 100)))] if grown else 1.0
    gone = set()
    if grown:
        k = 1 - tuft(0, max(d["u"], d["p"]), *LAND["cleared_shrink"])
        gone = {(round(c["at"][0], 2), round(c["at"][1], 2)): k for c in LAND["cleared"]}
    for i in LAYOUT:
        n = i["slot"]
        if n in ("campfire", "lantern_post", "sack", "cloud", "d20", "goblin"):
            continue
        M = place(i)
        if gone:
            k = gone.get((round(i["pos"][0], 2), round(i["pos"][1], 2)), 1)
            if k < 0.02:
                continue
            M = M @ Matrix.Scale(k, 4)
        if n == "island":
            if new:
                for o in bpy.data.collections["v2_nature"].objects:
                    if not o.name.startswith(("v2_land", "v2_map")) and not grown:
                        st.put(o, M)
                if not grown:
                    st.put(ours("island_new"), M)
            else:
                st.puts(rv.shipped("island__lp"), M, skip=("turf", "crag", "boulder", "fringe") if grown else ())
            continue
        if new:
            st.put(ours(OURS[n]), M)
            if snow and n in CAP:
                st.put(ours("snow_" + CAP[n]), M, wx=False)
        else:
            st.puts(rv.shipped(slot_file(i)), M)
    if grown:
        src = next(o for o in rv.shipped("land__grow") if o.type == "MESH")
        L = next(o for o in bpy.data.collections["v2_nature"].objects if o.name.startswith("v2_land")) if new else src
        kb = L.data.shape_keys.key_blocks
        ks, names = LAND["keys"], [k.name for k in kb]
        was = [k.value for k in kb]
        w = dict.fromkeys(names, 0.0)
        for a, b in zip(ks, ks[1:]):
            if a <= s <= b + 1e-6:
                t = (s - a) / (b - a)
                for q, x in ((a, 1 - t), (b, t)):
                    nm = f"s{q:g}"
                    if nm in w:
                        w[nm] = x
        for k in kb:
            if k.name in w and k.name != "Basis":
                k.value = w[k.name]
        st.keys = (kb, was)
        # the file is the land at its largest; its shapes are the smaller ones
        st.put(L, Matrix.Identity(4))
        for p in LAND["pieces"]:
            k = tuft(0, s, *p["pop"])
            if k > 0.03:
                M = place(p) @ Matrix.Scale(k, 4)
                if new:
                    st.put(ours(OURS[p["slot"]]), M)
                else:
                    st.puts(rv.shipped(slot_file(p)), M)
    for i in LAYOUT:
        n, M = i["slot"], place(i)
        if n == "campfire":
            if new:
                st.put(ours("campfire_" + ("rain" if rain else "snow" if snow and fid[0] == "X" else "day")), M, wx=False)
            else:
                for o in rv.shipped("campfire__a"):
                    if o.type == "MESH":
                        c = st.put(o, M, wx=not o["part"].startswith("flame"))
                        if rain and o["part"].startswith("flame"):
                            c.matrix_world = c.matrix_world @ Matrix.Scale(0.5, 4)
        if n == "lantern_post":
            if new:
                st.put(ours("lantern_" + ("lit" if night else "unlit")), M)
                if snow:
                    st.put(ours("snow_lantern_lit"), M, wx=False)
            else:
                st.puts(rv.shipped("lantern_post__a"), M)
    if fid[0] == "L":                                        # the small clouds round the island
        for i in LAYOUT:
            if i["slot"] == "cloud":
                M = place(i)
                if new:
                    st.put(ours("cloud_" + i["variant"]), M, wx=False)
                else:
                    st.puts(rv.shipped("cloud__" + i["variant"]), M, wx=False)
    pm = page_mesh(d, "puff")
    if pm:                                                   # the cloud he hauls in
        a = by_part("cloud__a", "puff")
        D = mat(pm["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted()
        if new:
            st.put(ours("cloud_storm" if rain else "cloud_a"), D, wx=False)
        else:
            st.puts(rv.shipped("cloud__a"), D, wx=False)
    sm_ = page_mesh(d, "sack")
    if sm_:
        a = by_part("sack__a", "sack")
        D = mat(sm_["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted()
        if new:
            st.put(ours("sack_" + ("bulging" if grown and d["u"] < 9 else "full")), D)
        else:
            st.puts(rv.shipped("sack__a"), D)
    hauling = fid == "F1"
    if new:
        key = "rope_haul" if hauling else "rope_tied"
        st.put(ours(key), Matrix.Identity(4))
    else:
        o = next(o for o in rv.shipped("rope__a") if o.type == "MESH")
        kb = o.data.shape_keys.key_blocks
        st.rope = (kb, [k.value for k in kb])
        kb["haul"].value, kb["tied"].value = (1, 0) if hauling else (0, 1)
        st.put(o, Matrix.Identity(4))
    dm = page_mesh(d, "d20c_body")
    if dm:
        a = by_part("d20__c", "d20c_body")
        D = mat(dm["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted()
        st.put(ours("d20"), D, wx=False) if new else st.puts(rv.shipped("d20__c"), D, wx=False)
    if new:                                                  # the new pieces, where they would live
        on = lambda n, x, y, z, yaw=0, k=1, wx=True: st.put(ours(n), Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(k, 4), wx)        # noqa: E731
        on("tools", -2.75, 0.62, 0.12, 20, 0.8)
        for x, y, k in ((-0.55, -1.35, 1.0), (1.25, -1.9, 0.9), (0.6, -3.1, 1.1), (-1.1, 0.4, 0.9)):
            on("pebbles", x, y, 0.13, x * 90, k)
        if not snow and not rain and not night:
            on("butterfly", -1.35, -2.55, 0.95, 40, 1.5)
        if "night" == wx:
            on("moth", 1.72, 0.40, 2.05, 30, 1.6)
        if fid in ("F1", "F2", "L1", "L3"):
            on("bird", -2.66, -0.32, 2.27, 25, 1.35, False)
        if rain:
            for x, y, k in ((0.35, -2.35, 0.95), (1.75, -1.15, 0.6), (-0.75, -1.25, 0.55)):
                on("puddle", x, y, 0.135, x * 40, k)


def figures(st, d, fid):
    new = st.new
    n_sk = 0
    for s in d["skins"]:
        ch = s["chain"]
        if "goblin" in ch:
            if new:
                def look(rig):
                    g2.hold(rig, "closed" if fid in ("F1", "F8") else "loose")
                    g2.face(rig, brow=-6 if fid in ("F1", "F8") else 5, ears=-8 if fid in ("F4", "F5", "L3") else 6)
                rig, _ = stand_rig(st, [ours("goblin_rig"), ours("goblin")], "goblin__lp", s, look)
            else:
                rig, os_ = stand_rig(st, [o for o in rv.shipped("goblin__lp")], "goblin__lp", s)
                for o in os_:
                    if o.get("part", "").startswith("gl_rope") and page_mesh(d, "gl_rope") is None:
                        o.hide_render = True
            tm = page_mesh(d, "taper_stick")
            if tm:
                a = by_part("taper__a", "taper_stick")
                D = mat(tm["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted()
                st.put(ours("taper"), D, wx=False) if new else st.puts(rv.shipped("taper__a"), D, wx=False)
        elif "skeleton" in ch:
            kind = ("guard", "tall", "small")[n_sk % 3]
            n_sk += 1
            if new:
                stand_rig(st, [ours(f"skeleton_{kind}_rig"), ours("skeleton_" + kind)], "skeleton__a", s, (lambda r, k=kind: sk.stance(r, k)) if fid == "F6" else None)
            else:
                stand_rig(st, rv.shipped("skeleton__a"), "skeleton__a", s)
        elif "party__" in ch:
            who = next(w for w in ("bard", "fighter", "monk", "warlock") if "party__" + w in ch)
            stand_rig(st, [ours(who + "_rig"), ours(who)] if new else rv.shipped("party__" + who), "party__" + who, s)


def sheet(st, d):
    """The map the island hangs over, fading into the paper with distance as the page's fog does."""
    M = Matrix.Translation((0, 10, -1))
    src = next(o for o in bpy.data.collections["v2_nature"].objects if o.name.startswith("v2_map")) if st.new else next(o for o in rv.shipped("map_sheet__wide") if o.type == "MESH")
    c = st.put(src, M, wx=False)
    base = src.material_slots[0].material
    name = "rvf_sheet_" + ("new" if st.new else "now")
    m = bpy.data.materials.get(name)
    if m is None:
        m = base.copy()
        m.name = name
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        surf = out.inputs[0].links[0].from_socket
        cd, mr, tr, mx = (nt.nodes.new("ShaderNode" + k) for k in ("CameraData", "MapRange", "BsdfTransparent", "MixShader"))
        mr.inputs[1].default_value, mr.inputs[2].default_value = 9.0, 24.0
        mr.interpolation_type = "SMOOTHSTEP"
        nt.links.new(cd.outputs["View Distance"], mr.inputs[0])
        nt.links.new(mr.outputs[0], mx.inputs[0])
        nt.links.new(surf, mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    for s in c.material_slots:
        s.link = "OBJECT"
        s.material = m


def weather(st, d):
    """The streaks and flakes where the page had them."""
    wx = st.wx
    for i in d["inst"]:
        if i.get("c") == "6f8bab" and "rain" in wx:
            vs, fs = [], []
            r = 0.0075 if st.new else 0.006
            for e in i["a"]:
                M = mat(e)
                n = len(vs)
                vs += [M @ V((math.cos(a) * r, math.sin(a) * r, z)) for z in (0, -1) for a in (0, 2.09, 4.19)]
                fs += [[n, n + 1, n + 4, n + 3], [n + 1, n + 2, n + 5, n + 4], [n + 2, n, n + 3, n + 5]]
            st.mesh("rvf_rain", vs, fs, flat("rvf_rain", "#6f8bab" if "night" not in wx else "#8ea6c8", 0.9, 0.55))
        if i.get("c") == "f4f7fb" and "snow" in wx:
            vs, fs = [], []
            for e in i["a"]:
                M = mat(e)
                n = len(vs)
                vs += [M @ V(p) for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                fs += [[n + a, n + b, n + c] for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
            st.mesh("rvf_snow", vs, fs, flat("rvf_snow", "#f4f7fb" if "night" in wx else "#ffffff", 0.75 if "night" in wx else 1.0, 1.0))
        if i.get("c") == "f7ff7c" and "night" in wx:
            vs, fs = [], []
            for e in i["a"]:
                p = mat(e).translation
                n = len(vs)
                vs += [p + V(q) * 0.022 for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
                fs += [[n + a, n + b, n + c] for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
            st.mesh("rvf_fly", vs, fs, flat("rvf_fly", "#f7ff7c", 2.2, 1.0))


# ---------------------------------------------------------------- light, camera, paper
def light(st, d, look, room):
    k, f = bpy.data.objects["rv_key"], bpy.data.objects["rv_fill"]
    Ls = d["lights"]
    H = next(l for l in Ls if l["type"] == "HemisphereLight")
    suns = [l for l in Ls if l["type"] == "DirectionalLight"]
    way = lambda l: mat(l["m"]).translation.normalized()                                       # noqa: E731
    def sun(o, l, colour, power):
        o.data.energy, o.data.color = power, rv.lin(colour)
        o.rotation_euler = way(l).to_track_quat("Z", "Y").to_euler()
    if look:
        rv.sky(look["hemi"])
        sun(k, suns[0], *look["key"])
    else:
        rv.sky(("#" + H["c"], "#" + H["g"], H["i"]))
        sun(k, suns[0], "#" + suns[0]["c"], suns[0]["i"])
    if room:
        f.data.energy = 0
        for l in Ls:
            if l["type"] == "PointLight":
                st.lamp(mat(l["m"]).translation, "#" + l["c"], l["i"], 0.05, reach=1.0)
        return
    sun(f, suns[1], "#" + suns[1]["c"], suns[1]["i"])
    rim = look["rim"] if look else suns[2]["i"]
    if rim > 0.01:                                           # the page's light from behind
        L = bpy.data.lights.new("rvf_lamp", "SUN")
        L.use_shadow = False
        L.energy, L.color, L.angle = rim, rv.lin("#9aa8ff" if not look or "night" in st.wx else "#fff0d2"), math.radians(2)
        o = bpy.data.objects.new("rvf_lamp", L)
        st.c.objects.link(o)
        o.rotation_euler = V((-0.25, 0.85, 0.45) if look else way(suns[2])).to_track_quat("Z", "Y").to_euler()
    pts = [l for l in Ls if l["type"] == "PointLight"]
    for n, l in enumerate(pts):
        p = l["i"] if not look else look["fire"] if n == 0 else look["lamp"] if n == 1 else l["i"]
        if p > 0.01:
            st.lamp(mat(l["m"]).translation, "#" + l["c"], p, 0.08)
    for l in Ls:
        if l["type"] == "SpotLight" and l["i"] > 0.01:
            st.lamp(mat(l["m"]).translation, "#" + l["c"], l["i"] * (1.15 if look else 1.0) * 0.5, 0.08, "SPOT")


def camera(cam, d, near=None):
    c = d["cam"]
    M = mat(c["m"]) if False else C @ raw(c["m"])
    R = M.to_3x3().normalized()
    p = M.translation.copy()
    if near:                                                 # eased closer to the act: toward `at`, by k
        at, k, lift = near
        p = p.lerp(V(at), k) + V((0, 0, lift))
        R = (p - V(at)).to_track_quat("Z", "Y").to_matrix()
    cam.matrix_world = AT @ Matrix.Translation(p) @ R.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = math.radians(c["fov"])
    v = c["view"] if c["view"] and c["view"]["enabled"] and not near else None
    big = max(v["width"], v["height"]) if v else 1
    # with the sensor fitted by height, a shift of 1 is one picture height
    cam.data.shift_x = v["offsetX"] / v["height"] if v else 0
    cam.data.shift_y = -v["offsetY"] / v["height"] if v else 0
    bpy.context.view_layer.update()
    return c["aspect"]


def backdrop(w, h, paper, d, wash):
    """The page's paper with its wash of sky round the island (stage/Stage.tsx, SKY)."""
    base = np.ones((h, w, 3)) * np.array(rv.srgb(paper)).reshape(1, 1, 3)
    if not wash:
        return base
    y, x = np.mgrid[0:h, 0:w]
    nx, ny = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
    s = d["sky"]
    qx, qy = (nx - s["uCentre"][0]) / s["uReach"][0], (ny - s["uCentre"][1]) / s["uReach"][1]
    lo, mid, hi = (np.array(rv.srgb(c)).reshape(1, 1, 3) for c in wash)
    t = np.clip(0.5 + qy * 0.22, 0, 1)[..., None]
    c = np.where(t < 0.5, lo + (mid - lo) * t * 2, mid + (hi - mid) * (t * 2 - 1))
    ss = lambda a, b, v: (lambda k: k * k * (3 - 2 * k))(np.clip((v - a) / (b - a), 0, 1))       # noqa: E731
    a = ((1 - ss(1.0, 2.3, np.hypot(qx, qy))) * (1 - ss(0.75, 1.0, np.abs(ny))))[..., None]
    return base * (1 - a) + c * a


def blur(a, r):
    k = np.exp(-0.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2)
    k /= k.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), ax, a)
    return a


def bloom(rgb, k, strength=0.55):
    """The glow on what is brightest and warm, imitated: Stage 2 gives the page its own."""
    lum = rgb.min(2, keepdims=True) * 0.25 + rgb.max(2, keepdims=True) * 0.75
    warm = np.clip((rgb[..., :1] - rgb[..., 2:3]) * 2.2 - 0.55, 0, 1)
    hot = rgb * np.clip((lum - 0.90) / 0.10, 0, 1) * warm * k
    h, w = rgb.shape[:2]
    small = rv.shrink(hot, w // 4, h // 4)
    g = blur(small, 4) * 0.8 + blur(small, 14) * 1.2
    g = np.repeat(np.repeat(g, 4, 0), 4, 1)
    H, W = g.shape[:2]
    out = rgb.copy()
    out[:H, :W] = 1 - (1 - np.clip(out[:H, :W], 0, 1)) * (1 - np.clip(g * strength, 0, 1))
    return out


# ---------------------------------------------------------------- the room
def room(st, d, fid):
    screen = page_mesh(d, "laptop_screen")
    if st.new:
        for o in bpy.data.collections["v2_room"].objects:
            who = next((w for w in ("dm", "p1", "p2", "p3", "p4") if o.name.startswith("v2_room_" + w)), None)
            M = Matrix.Identity(4)
            if who:
                import room_v2 as rm
                sp = rm.PEOPLE[who]
                rest = {"dm": (0.8784222602844238, 0.47788530588150024), "p1": (0.4493884742259979, 0.8933364748954773), "p2": (0.15049861371517181, 0.9886103272438049), "p3": (-0.15049861371517181, 0.9886103272438049), "p4": (-0.4493884742259979, 0.8933364748954773)}[who]
                B = Matrix.Translation(V((sp["at"][0], sp["at"][1], 0))) @ Quaternion((rest[1], 0, 0, rest[0])).to_matrix().to_4x4()
                head = o.name.endswith("_head")
                key = f"{who}_headpivot/" if head else f"/{who}/Line"
                e = next((m for m in d["meshes"] if key in m["chain"] and (head or "headpivot" not in m["chain"]) and m["name"] == ""), None)
                if head:
                    B = B @ Matrix.Translation(V((0, -0.005, 0.95)))
                if e:
                    M = mat(e["m"]) @ B.inverted()
            st.put(o, M, wx=False)
        dice = [m for m in d["meshes"] if m["name"] == "d20c_body"]
        a = by_part("d20__c", "d20c_body")
        for m in dice:
            st.put(ours("d20"), mat(m["m"]) @ (Matrix.Translation(-V(rv.HOME)) @ a.matrix_world).inverted(), wx=False)
    else:
        parts = {norm(o.name.replace("now_room_", "")): o for o in rv.shipped("room__a") if o.type == "MESH"}
        for m in d["meshes"]:
            o = parts.get(norm(m["name"])) if m["name"] else None
            if o is not None:
                c = st.put(o, Matrix.Identity(4), wx=False)
                c.matrix_world = AT @ mat(m["m"])
            elif m["name"].startswith("d20c"):
                a = by_part("d20__c", m["name"])
                c = st.put(a, Matrix.Identity(4), wx=False)
                c.matrix_world = AT @ mat(m["m"])
            elif m["name"]:
                print("ROOM: no", m["name"])
    # the island on the laptop's screen: a picture of it laid on the screen's own four corners
    src = by_part("room__a", "laptop_screen")
    M = mat(screen["m"])
    q = [M @ v.co for v in src.data.vertices]
    c0 = sum(q, V()) / 4
    n = src.data.polygons[0].normal
    n = (M.to_3x3() @ n).normalized()
    up = (V((0, 0, 1)) - n * n.z).normalized()
    if n.y > 0 or True:
        eye = (C @ raw(d["cam"]["m"])).translation
        if n.dot(eye - c0) < 0:
            n = -n
    right = up.cross(n).normalized()
    xs, ys = [(p - c0).dot(right) for p in q], [(p - c0).dot(up) for p in q]
    vs = [c0 + right * x + up * y + n * 0.0012 for x, y in ((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)))]
    pic = os.path.join(rv.WORK, "screen_%s.jpg" % ("new" if st.new else "now"))
    name = "rvf_screen_" + ("new" if st.new else "now")
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    img = bpy.data.images.load(pic, check_existing=False)
    img.name = "rvf_screen"
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out, em, tx = (nt.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "Emission", "TexImage"))
    tx.image = img
    nt.links.new(tx.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    o = st.mesh("rvf_screen", vs, [[0, 1, 2, 3]], m)
    uv = o.data.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c


# ---------------------------------------------------------------- one picture
NEAR = {"F1": ((-1.95, -0.85, 0.75), 0.52, 0.10), "F3": ((1.35, 0.35, 1.15), 0.50, 0.05), "F6": ((2.75, -1.45, 0.62), 0.50, 0.22)}


def shot(fid, kind, w=1280):
    d = json.load(open(os.path.join(PAGE, fid + ".json"), encoding="utf8"))
    new = kind != "now"
    wx = SCENE[fid]
    st = Stage(wx if wx != "room" else "day", new)
    st.keys = st.rope = None
    try:
        look = None
        if wx == "room":
            room(st, d, fid)
            paper = "#4a3f39"
        else:
            camp(st, d, fid)
            figures(st, d, fid)
            weather(st, d)
            look = (LOOKS if new else TODAY)[AS_LOOK[wx]] if (fid[0] == "L" or new) else None
            paper = (look or TODAY[AS_LOOK[wx]])["paper"]
            if fid in ("F1", "F2", "F3", "F4", "F5", "F6"):
                sheet(st, d)
        rv.show(list(st.c.objects))
        cam = bpy.data.objects["rv_cam"]
        light(st, d, look if new else None, wx == "room")
        asp = camera(cam, d, NEAR.get(fid) if kind == "near" else None)
        size = (w, int(round(w / asp / 4)) * 4)
        back = backdrop(size[0], size[1], paper, d, look["wash"] if fid[0] == "L" else None)
        path = os.path.join(OUT, f"{fid}_{kind}.jpg")
        rv.shoot(path, size, back, 88, (lambda rgb, k: bloom(rgb, k)) if new else None)
        n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in st.c.objects if o.type == "MESH" and not o.hide_render)
        print("FRAME", fid, kind, size, "triangles in frame", n)
    finally:
        for pair in (st.keys, st.rope):
            if pair:
                for k, v in zip(*pair):
                    k.value = v
        st.drop()


def screen(new):
    """The island as the laptop shows it: the page's own camera for it is overhead."""
    d = json.load(open(os.path.join(PAGE, "F9.json"), encoding="utf8"))
    st = Stage("day", new)
    st.keys = st.rope = None
    try:
        camp(st, d, "F9")
        figures(st, d, "F9")
        rv.show(list(st.c.objects))
        light(st, d, LOOKS["L1"] if new else None, False)
        cam = bpy.data.objects["rv_cam"]
        p = V((0.15, -9.6, 18.6))
        cam.matrix_world = AT @ Matrix.Translation(p) @ (p - V((0.25, -0.75, 0))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        cam.data.angle_y, cam.data.shift_x, cam.data.shift_y = math.radians(36), 0, 0
        bpy.context.view_layer.update()
        rv.shoot(os.path.join(rv.WORK, "screen_%s.jpg" % ("new" if new else "now")), (1120, 700), "#5b8a2a", 92, (lambda rgb, k: bloom(rgb, k, 0.4)) if new else None)
        print("SCREEN", new)
    finally:
        for pair in (st.keys, st.rope):
            if pair:
                for k, v in zip(*pair):
                    k.value = v
        st.drop()


def rope_haul():
    if "v2_rope_haul" not in bpy.data.objects:
        import props_v2 as pr
        pr.stand(pr.rope_keyed("haul"), "rope_haul", reach=0.12, **pr.OPT["rope"])


if __name__ == "__main__" or os.environ.get("GG_RUN") == "frames":
    os.environ["GG_RUN"] = ""
    ids, kinds = os.environ.get("GG_IDS", "").split(), os.environ.get("GG_KINDS", "now new").split()
    for m in [m for m in bpy.data.materials if m.name.startswith("rvf_")]:
        bpy.data.materials.remove(m)
    rope_haul()
    with rv.studio(24):
        for i in ids:
            for k in kinds:
                if i == "SCREEN":
                    screen(k == "new")
                elif k != "near" or i in NEAR:
                    shot(i, k)
