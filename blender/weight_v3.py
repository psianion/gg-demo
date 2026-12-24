"""What a figure weighs when its numbers are small: places in 16 bits, normals, weights and joints in 8, one JPEG.

    python weight_v3.py goblin fighter gm       reads out/v3/<who>_proof.glb and <who>.jpg, writes <who>_small.glb

It uses only KHR_mesh_quantization, which three reads without any decoder. The rest pose is folded into the skin's own
matrices, so nothing else changes. Prints the sizes and the largest error a point suffers.
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "v3")
TY = {5120: "<i1", 5121: "<u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def small(src, out, jpeg):
    b = open(src, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    g, body = json.loads(b[20:20 + n]), b[28 + n:]

    def get(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        c = N[a["type"]]
        return np.frombuffer(body, TY[a["componentType"]], a["count"] * c, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, c)

    prims = [p for m in g["meshes"] for p in m["primitives"]]
    every = np.concatenate([get(p["attributes"]["POSITION"]) for p in prims])
    mid, half = (every.max(0) + every.min(0)) / 2, float((every.max(0) - every.min(0)).max() / 2)
    blob, views, accs = bytearray(), [], []

    def put(a, ty, norm, kind, target=None, lim=False, stride=None):
        while len(blob) % 4:
            blob.append(0)
        v = dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes)
        if stride:
            v["byteStride"] = stride
        if target:
            v["target"] = target
        views.append(v)
        blob.extend(a.tobytes())
        c = dict(bufferView=len(views) - 1, componentType=ty, count=len(a), type=kind)
        if norm:
            c["normalized"] = True
        if lim:
            k = N[kind]
            c["min"], c["max"] = [x.item() for x in a[:, :k].min(0)], [x.item() for x in a[:, :k].max(0)]
        accs.append(c)
        return len(accs) - 1

    pad = lambda a, t: np.hstack([a, np.zeros((len(a), 1), a.dtype)]).astype(t)               # noqa: E731
    worst = 0
    for p in prims:
        A = p["attributes"]
        P = get(A["POSITION"])
        q = np.round((P - mid) / half * 32767).astype("<i2")
        worst = max(worst, float(np.abs(q / 32767 * half + mid - P).max()))
        cols = dict(POSITION=pad(q, "<i2"), NORMAL=pad(np.round(get(A["NORMAL"]) * 127).astype("<i1"), "<i1"))
        if "TEXCOORD_0" in A:
            cols["TEXCOORD_0"] = np.round(np.clip(get(A["TEXCOORD_0"]), 0, 1) * 65535).astype("<u2")
        w = np.round(get(A["WEIGHTS_0"]) * 255)
        w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1)
        cols["JOINTS_0"], cols["WEIGHTS_0"] = get(A["JOINTS_0"]).astype("<u1"), w.astype("<u1")
        if "COLOR_0" in A:
            c = get(A["COLOR_0"])
            cols["COLOR_0"] = (np.round(np.clip(c, 0, 1) * 255) if c.dtype.kind == "f" else c // 257).astype("<u1")
        rows = np.hstack([c.view("<u1").reshape(len(P), -1) for c in cols.values()])
        _, first, back = np.unique(rows, axis=0, return_index=True, return_inverse=True)       # points that are now the same are one
        idx = back.ravel()[get(p["indices"]).ravel()]
        order = np.unique(idx, return_index=True)
        order = order[0][np.argsort(order[1])]
        new = np.empty(len(first), int)
        new[order] = np.arange(len(order))
        keep, idx = first[order], new[idx]
        kinds = dict(POSITION=(5122, True, "VEC3", 8), NORMAL=(5120, True, "VEC3", 4), TEXCOORD_0=(5123, True, "VEC2", 4), JOINTS_0=(5121, False, "VEC4", 4), WEIGHTS_0=(5121, True, "VEC4", 4), COLOR_0=(5121, True, "VEC4", 4))
        p["attributes"] = {k: put(np.ascontiguousarray(c[keep]), kinds[k][0], kinds[k][1], kinds[k][2], 34962, k == "POSITION", kinds[k][3]) for k, c in cols.items()}
        p["indices"] = put(idx.astype("<u2" if len(keep) < 65535 else "<u4").reshape(-1, 1), 5123 if len(keep) < 65535 else 5125, False, "SCALAR", 34963)
    D = np.diag([half, half, half, 1.0])
    D[:3, 3] = mid
    for k in g["skins"]:
        m = get(k["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1) @ D
        k["inverseBindMatrices"] = put(m.transpose(0, 2, 1).reshape(-1, 16).astype("<f4"), 5126, False, "MAT4")
    shape = len(blob)
    j = open(jpeg, "rb").read()
    while len(blob) % 4:
        blob.append(0)
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(j)))
    blob.extend(j)
    g["images"] = [dict(name="paint", mimeType="image/jpeg", bufferView=len(views) - 1)]
    for t in g["textures"]:
        t["source"] = 0
    g["accessors"], g["bufferViews"] = accs, views
    while len(blob) % 4:
        blob.append(0)
    g["buffers"] = [dict(byteLength=len(blob))]
    for k in ("extensionsUsed", "extensionsRequired"):
        g[k] = sorted(set(g.get(k, [])) | {"KHR_mesh_quantization"})
    t = json.dumps(g, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    raw = struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(blob)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    open(out, "wb").write(raw)
    return len(raw) // 1024, shape // 1024, len(j) // 1024, worst


if __name__ == "__main__":
    note = os.path.join(OUT, "all.json")
    d = json.load(open(note, encoding="utf8")) if os.path.exists(note) else {}
    for who in sys.argv[1:]:
        tot, shape, pic, err = small(os.path.join(OUT, who + "_proof.glb"), os.path.join(OUT, f"{who}_small.glb"), os.path.join(OUT, who + ".jpg"))
        d.setdefault(who, {}).setdefault("size", {})["q512"] = tot
        print(who, "file", tot, "KB: shape", shape, "picture", pic, "worst error %.5f m" % err)
    json.dump(d, open(note, "w", encoding="utf8"), indent=1)
