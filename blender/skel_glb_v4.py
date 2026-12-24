"""Writes a skeleton's figure file: today's bones and clips byte for byte, his own net, pictures and weights.
The file's points are in metres and Y-up; the net's are in the rig's units and Z-up."""
import json
import struct

import numpy as np

F = np.float32
UNIT = 0.5793
CT = {"f": 5126, "H": 5123, "B": 5121, "b": 5120}
up = lambda P: np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)                                      # noqa: E731


def read(path):
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20:20 + n]), raw[28 + n:]


def write(path, src, d, name, size, pics):
    """d: a kept skeleton (skeleton_v4.kept); pics: the three pictures on disk and the sockets' small one."""
    j, b = read(src)
    out = dict(asset=dict(version="2.0", generator="skel_glb_v4.py"), scene=0, scenes=[dict(name="Scene", nodes=[])], nodes=[], meshes=[], materials=[], skins=[], animations=[], accessors=[], bufferViews=[], buffers=[], images=[], textures=[],
               samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], extensionsUsed=["KHR_mesh_quantization"], extensionsRequired=["KHR_mesh_quantization"])
    blob = bytearray()

    def view(data, target=None, stride=None):
        while len(blob) % 4:
            blob.append(0)
        v = dict(buffer=0, byteOffset=len(blob), byteLength=len(data))
        if target:
            v["target"] = target
        if stride:
            v["byteStride"] = stride
        blob.extend(data)
        out["bufferViews"].append(v)
        return len(out["bufferViews"]) - 1

    def acc(a, kind, target=None, norm=False, bounds=False):
        a = np.ascontiguousarray(a)
        w = 1 if a.ndim == 1 else a.shape[1]
        raw, stride = a, None
        if target == 34962 and a.itemsize * w % 4:
            k = -(-a.itemsize * w // 4) * 4 // a.itemsize
            raw = np.zeros((len(a), k), a.dtype)
            raw[:, :w] = a
            stride = k * a.itemsize
        c = dict(bufferView=view(raw.tobytes(), target, stride), componentType=CT[a.dtype.char], count=len(a), type=kind)
        if norm:
            c["normalized"] = True
        if bounds:
            c["min"], c["max"] = a.reshape(len(a), w).min(0).tolist(), a.reshape(len(a), w).max(0).tolist()
        out["accessors"].append(c)
        return len(out["accessors"]) - 1
    carried = {}

    def carry(i):
        if i not in carried:
            a = dict(j["accessors"][i])
            v = j["bufferViews"][a["bufferView"]]
            n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]] * 4 * a["count"]
            assert a["componentType"] == 5126 and "byteStride" not in v
            o = v.get("byteOffset", 0) + a.pop("byteOffset", 0)
            a["bufferView"] = view(b[o:o + n])
            out["accessors"].append(a)
            carried[i] = len(out["accessors"]) - 1
        return carried[i]
    # the bones, without today's meshes
    keep = [i for i, n in enumerate(j["nodes"]) if "mesh" not in n]
    new = {i: q for q, i in enumerate(keep)}
    for i in keep:
        n = {a: v for a, v in j["nodes"][i].items() if a != "children"}
        c = [new[q] for q in j["nodes"][i].get("children", []) if q in new]
        if c:
            n["children"] = c
        out["nodes"].append(n)
    top = new[j["scenes"][0]["nodes"][0]]
    assert abs(out["nodes"][top]["scale"][0] - UNIT) < 1e-3
    unit = out["nodes"][top]["scale"][0]
    out["nodes"][top]["scale"] = [unit * size] * 3
    out["scenes"][0]["nodes"] = [top]
    sk = j["skins"][0]
    out["skins"] = [dict(joints=[new[i] for i in sk["joints"]], inverseBindMatrices=carry(sk["inverseBindMatrices"]), **({"skeleton": new[sk["skeleton"]]} if "skeleton" in sk else {}))]
    bones = [j["nodes"][i]["name"] for i in sk["joints"]]
    for a in j["animations"]:
        out["animations"].append(dict(name=a["name"], channels=[dict(sampler=c["sampler"], target=dict(node=new[c["target"]["node"]], path=c["target"]["path"])) for c in a["channels"]],
                                      samplers=[dict(s, input=carry(s["input"]), output=carry(s["output"])) for s in a["samplers"]]))

    def pic(p):
        out["images"].append(dict(bufferView=view(open(p, "rb").read()), mimeType="image/png" if p.endswith("png") else "image/jpeg", name=name + "_" + p.replace("\\", "/").split("/")[-1].split(".")[0].split("_")[-1]))
        out["textures"].append(dict(source=len(out["images"]) - 1, sampler=0))
        return dict(index=len(out["textures"]) - 1)
    c, n, r, s = [pic(p) for p in pics]
    out["materials"] = [dict(name=name, pbrMetallicRoughness=dict(baseColorTexture=c, metallicRoughnessTexture=r, metallicFactor=1.0, roughnessFactor=1.0), normalTexture=n),
                        dict(name="skeleton_sockets", pbrMetallicRoughness=dict(baseColorTexture=s, metallicFactor=0.0, roughnessFactor=0.95))]
    rig = next(i for i, q in enumerate(out["nodes"]) if q["name"] == "Rig")
    where = np.array([bones.index(str(q)) for q in d["names"]])
    counts = []
    for m, tag in ((~d["spark"][d["face"]], ""), (d["spark"][d["face"]], "_sockets")):
        T, uv = d["T"][m], d["uv3"][m]
        t = np.round(np.stack([uv[..., 0], uv[..., 1]], -1) * 65535).astype(np.int64)                  # rows run down the picture, as v does in the file
        key = np.concatenate([T.reshape(-1, 1), t.reshape(-1, 2)], 1)
        q, inv = np.unique(key, axis=0, return_inverse=True)
        i, st = q[:, 0], q[:, 1:].astype(np.uint16)
        W = d["W"][i]
        o = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, o, 1)
        if w.shape[1] < 4:
            w, o = np.pad(w, ((0, 0), (0, 4 - w.shape[1]))), np.pad(o, ((0, 0), (0, 4 - o.shape[1])))
        g = np.floor(w * 255 + 1e-4).astype(int)
        g[:, 0] += 255 - g.sum(1)
        at = dict(POSITION=acc((up(d["P"][i]) * unit).astype(F), "VEC3", 34962, bounds=True), NORMAL=acc(np.round(up(d["N"][i]) * 127).astype(np.int8), "VEC3", 34962, True), TEXCOORD_0=acc(st, "VEC2", 34962, True),
                  JOINTS_0=acc(np.where(g > 0, where[o], 0).astype(np.uint8), "VEC4", 34962), WEIGHTS_0=acc(g.astype(np.uint8), "VEC4", 34962, True))
        assert len(i) < 65535
        out["meshes"].append(dict(name=name + tag, primitives=[dict(attributes=at, indices=acc(inv.ravel().astype(np.uint16), "SCALAR", 34963), material=len(out["meshes"]))]))
        out["nodes"].append(dict(name=name + tag, mesh=len(out["meshes"]) - 1, skin=0))
        out["nodes"][rig].setdefault("children", []).append(len(out["nodes"]) - 1)
        counts.append((len(T), len(i)))
    while len(blob) % 4:
        blob.append(0)
    out["buffers"] = [dict(byteLength=len(blob))]
    t = json.dumps(out, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(blob)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))
    return counts, 28 + len(t) + len(blob), bones
