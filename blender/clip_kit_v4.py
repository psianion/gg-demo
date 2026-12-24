"""A clip of ours seen on the figure in the kit: its file is read, its mesh posed by the clip's own curves, and drawn. Nothing
is written to the kit, and nothing in the scene is touched but the objects v4_act_kit_*.

    node live.mjs run clip_kit_v4.py GG_RUN=kit GG_JOBS="monk:cheer:0,8,14:page;bard:blink:3:face" GG_OUT=<folder> GG_SIZE=330,300

views: front; page (the story's camera as it stands to that figure in the cheer); face (close, front and from the side).
The pictures: kit_<name>.jpg, a row a job.
"""
import importlib
import json
import math
import os
import sys

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import clip_core_v4 as c4  # noqa: E402
import clip_hands_v4 as ch  # noqa: E402
import glb_v4 as gw  # noqa: E402

importlib.reload(ch)
V, E = Vector, os.environ
KIT = r"D:\dev\gg-demo\story-v1\public\models\kit"
FILE = dict(goblin="goblin__lp", gm="folk__gm", p1="folk__p1", p2="folk__p2", p3="folk__p3", p4="folk__p4", **{w: f"party__{w}" for w in c4.PARTY})
PAGE = dict(fighter=(-7.04, -2.85, 4.79), monk=(-6.63, -3.62, 4.78))         # from his feet, 1.2 m up, in his own axes (table.json, u 12.8)
AT = V((300, 60, 0))
KINDS = {5120: (np.int8, 127), 5121: (np.uint8, 255), 5122: (np.int16, 32767), 5123: (np.uint16, 65535), 5125: (np.uint32, 1), 5126: (np.float32, 1)}
WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def values(j, blob, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    t, most = KINDS[a["componentType"]]
    k, size = WIDE[a["type"]], np.dtype(t).itemsize
    step = v.get("byteStride") or k * size
    raw = np.frombuffer(blob, np.uint8, v["byteLength"], v.get("byteOffset", 0))[a.get("byteOffset", 0):]
    raw = np.lib.stride_tricks.as_strided(raw, (a["count"], k * size), (step, 1))
    out = np.ascontiguousarray(raw).view(t).reshape(a["count"], k)
    return out / most if a.get("normalized") else out


def turn(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def clear():
    """Nothing of ours stays in the scene after the pictures."""
    for o in [o for o in bpy.data.objects if o.name.startswith("v4_act_kit_")]:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    for m in [m for m in bpy.data.materials if m.name.startswith("v4_act_kit_")]:
        bpy.data.materials.remove(m)
    for i in [i for i in bpy.data.images if i.name.startswith("v4_act_kit_")]:
        bpy.data.images.remove(i)


class Figure:
    def __init__(self, who):
        self.who = who
        path = os.path.join(KIT, FILE[who] + ".glb")
        self.j, self.blob = j, blob = gw.read(path)
        sk = j["skins"][0]
        self.names = [j["nodes"][i]["name"] for i in sk["joints"]]
        at = {i: k for k, i in enumerate(sk["joints"])}
        self.up = {at[c]: at[i] for i in sk["joints"] for c in j["nodes"][i].get("children", []) if c in at}
        ibm = values(j, blob, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        self.ibm, self.rest = ibm, np.linalg.inv(ibm)
        self.objs = []
        clear()
        for n in j["nodes"]:
            if "mesh" not in n:
                continue
            for pr in j["meshes"][n["mesh"]]["primitives"]:
                A = pr["attributes"]
                co = values(j, blob, A["POSITION"]).astype(float)
                tri = values(j, blob, pr["indices"]).reshape(-1, 3).astype(int)
                me = bpy.data.meshes.new(f"v4_act_kit_{n['name']}")
                me.from_pydata([(x, -z, y) for x, y, z in co], [], tri.tolist())
                uv = values(j, blob, A["TEXCOORD_0"]).astype(float)
                lay = me.uv_layers.new(name="uv")
                lay.data.foreach_set("uv", np.stack([uv[tri.ravel(), 0], 1 - uv[tri.ravel(), 1]], 1).ravel())
                me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
                me.materials.append(self.paint(pr["material"]))
                if me.validate():
                    raise RuntimeError(me.name + " needed mending")
                o = bpy.data.objects.new(me.name, me)
                c4.coll().objects.link(o)
                o.location = AT
                w = values(j, blob, A["WEIGHTS_0"]).astype(float)
                self.objs.append((o, np.c_[co, np.ones(len(co))], values(j, blob, A["JOINTS_0"]).astype(int), w / w.sum(1, keepdims=True)))

    def paint(self, i):
        m = self.j["materials"][i]
        name = f"v4_act_kit_{self.who}_{i}"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bs.outputs[0], out.inputs[0])
        bs.inputs["Roughness"].default_value = 0.7
        pb = m.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in pb:
            t = self.j["textures"][pb["baseColorTexture"]["index"]]
            src = t.get("source", (t.get("extensions", {}).get("EXT_texture_webp") or {}).get("source"))
            im = self.j["images"][src]
            v = self.j["bufferViews"][im["bufferView"]]
            f = os.path.join(bpy.app.tempdir, f"{name}.{im['mimeType'].split('/')[1]}")
            open(f, "wb").write(self.blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
            old = bpy.data.images.get(name)
            if old:
                bpy.data.images.remove(old)
            img = bpy.data.images.load(f)
            img.name = name
            img.pack()
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = img
            nt.links.new(tx.outputs[0], bs.inputs["Base Color"])
        else:
            c = pb.get("baseColorFactor", (0.8, 0.8, 0.8, 1))
            bs.inputs["Base Color"].default_value = c
        if m.get("alphaMode") == "BLEND":
            bs.inputs["Alpha"].default_value = 0.12
        return mat

    def pose(self, act, f):
        """The file's own bones turned by a clip's curves, as the page's player turns them; what the clip leaves alone rests."""
        cur = {}
        for c in ch.bag_of(act).fcurves:
            cur.setdefault(c.data_path.split('"')[1], {}).setdefault(c.data_path.split(".")[-1], {})[c.array_index] = c.evaluate(f)
        done = {}

        def world(k):
            if k in done:
                return done[k]
            b = cur.get(self.names[k], {})
            L = np.eye(4)
            if "rotation_quaternion" in b:
                L[:3, :3] = turn(np.array([b["rotation_quaternion"][i] for i in range(4)]))
            if "scale" in b:
                L[:3, :3] = L[:3, :3] * np.array([b["scale"].get(i, 1.0) for i in range(3)])
            if "location" in b:
                L[:3, 3] = [b["location"].get(i, 0.0) for i in range(3)]
            P = world(self.up[k]) @ np.linalg.inv(self.rest[self.up[k]]) @ self.rest[k] if k in self.up else self.rest[k]
            done[k] = P @ L
            return done[k]
        W = np.stack([world(k) for k in range(len(self.names))])
        D = W @ self.ibm
        for o, co, J, w in self.objs:
            p = np.einsum("vi,vijk,vk->vj", w, D[J], co)[:, :3]
            o.data.vertices.foreach_set("co", np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1).ravel())
            o.data.update()
        return {n: V((W[k][0, 3], -W[k][2, 3], W[k][1, 3])) for k, n in enumerate(self.names)}


def main():
    import review as rv
    out, size = E["GG_OUT"], tuple(int(x) for x in (E.get("GG_SIZE") or "330,300").split(","))
    book = json.load(open(os.path.join(c4.OUT, "actions.json"), encoding="utf8"))["figures"]
    rows = []
    for job in E["GG_JOBS"].split(";"):
        who, clip, frames, view = job.split(":")
        fig, row = Figure(who), []
        act = bpy.data.actions[book[who]["clips"][clip]["action"]]
        with c4.studio([o for o, *_ in fig.objs], 12) as cam:
            for f in frames.split(","):
                at = fig.pose(act, int(f))
                if view == "face":
                    e = (at["eye.l"] + at["eye.r"]) / 2
                    d = (at["eye.l"] - at["eye.r"]).length
                    for az in (0, 35):
                        a = math.radians(az)
                        c4.look_from(cam, AT + e + V((math.sin(a), -math.cos(a), 0.05)) * d * 6.2, AT + e, 16)
                        row.append(c4.label(rv.shoot(None, size, "#8d8579"), f"{who} {clip} {f}", 13))
                else:
                    mid = V((0, 0, at["head"].z * 0.82))
                    way = V(PAGE[who]) if view == "page" else V((0, -6, 0.6))
                    c4.look_from(cam, AT + mid + way.normalized() * 6.0, AT + mid, 24)
                    row.append(c4.label(rv.shoot(None, size, "#8d8579"), f"{who} {clip} {f} {view}", 13))
        rows.append(row)
    c4.sheet(rows, os.path.join(out, f"kit_{E.get('GG_NAME') or 'look'}.jpg"))
    clear()


if __name__ == "__main__" or E.get("GG_RUN") == "kit":
    E["GG_RUN"] = ""
    main()
