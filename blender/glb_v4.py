"""Writes the kit's figure files byte by byte: meshes in small numbers (KHR_mesh_quantization, which three.js reads without
a decoder), pictures inside the file, and the skeleton and clips of a file that is there already, kept exactly.

Blender is Z-up and the files Y-up: (x, y, z) there is (x, z, -y) here.
"""
import json
import struct

import numpy as np

import sdf_v3 as s

F = np.float32
CT = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125, np.dtype(np.uint8): 5121, np.dtype(np.int8): 5120, np.dtype(np.int16): 5122}
KIND = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}
up = lambda P: np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)                                      # noqa: E731


def read(path):
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    j = json.loads(raw[20:20 + n])
    return j, raw[20 + n + 8:]


class Out:
    def __init__(self):
        self.j = dict(asset=dict(version="2.0", generator="glb_v4.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[{}])
        self.b = bytearray()

    def view(self, data, target=None, stride=None):
        while len(self.b) % 4:
            self.b.append(0)
        v = dict(buffer=0, byteOffset=len(self.b), byteLength=len(data))
        if target:
            v["target"] = target
        if stride:
            v["byteStride"] = stride
        self.b += data
        self.j["bufferViews"].append(v)
        return len(self.j["bufferViews"]) - 1

    def acc(self, a, norm=False, target=None, bounds=False):
        a = np.ascontiguousarray(a)
        k = 1 if a.ndim == 1 else a.shape[1]
        raw, stride = a, None
        if target == 34962 and (a.itemsize * k) % 4:                                             # each point on a multiple of four bytes
            w = -(-(a.itemsize * k) // 4) * 4 // a.itemsize
            raw = np.zeros((len(a), w), a.dtype)
            raw[:, :k] = a.reshape(len(a), k)
            stride = w * a.itemsize
        d = dict(bufferView=self.view(raw.tobytes(), target, stride), componentType=CT[a.dtype], count=len(a), type=KIND[k])
        if norm:
            d["normalized"] = True
        if bounds:
            q = a.reshape(len(a), k)
            d["min"], d["max"] = q.min(0).tolist(), q.max(0).tolist()
        self.j["accessors"].append(d)
        return len(self.j["accessors"]) - 1

    def prim(self, P, N, tri, uv=None, joints=None, weights=None, color=None, mat=None):
        """P, N in Blender's axes. Returns the primitive and the node scale and offset that undo the small numbers."""
        P, N = up(P), up(N)
        lo, hi = P.min(0), P.max(0)
        c, r = (lo + hi) / 2, float((hi - lo).max() / 2) + 1e-9
        a = dict(POSITION=self.acc(np.round((P - c) / r * 32767).astype(np.int16), True, 34962, True), NORMAL=self.acc(np.round(s.unit(N) * 127).astype(np.int8), True, 34962))
        if uv is not None:
            a["TEXCOORD_0"] = self.acc(np.round(np.clip(np.stack([uv[:, 0], 1 - uv[:, 1]], 1), 0, 1) * 65535).astype(np.uint16), True, 34962)
        if color is not None:
            a["COLOR_0"] = self.acc(np.round(np.clip(np.hstack([color, np.ones((len(color), 1))]), 0, 1) * 255).astype(np.uint8), True, 34962)
        if joints is not None:
            w = np.floor(weights / weights.sum(1, keepdims=True) * 255 + 1e-4).astype(int)
            w[np.arange(len(w)), weights.argmax(1)] += 255 - w.sum(1)
            a["JOINTS_0"] = self.acc(np.where(w > 0, joints, 0).astype(np.uint8), False, 34962)
            a["WEIGHTS_0"] = self.acc(w.astype(np.uint8), True, 34962)
        i = tri.ravel().astype(np.uint16 if len(P) < 65535 else np.uint32)
        d = dict(attributes=a, indices=self.acc(i, False, 34963))
        if mat is not None:
            d["material"] = mat
        self.j["extensionsUsed"] = self.j["extensionsRequired"] = ["KHR_mesh_quantization"]
        return d, c, r

    def image(self, path):
        raw = open(path, "rb").read()
        self.j.setdefault("images", []).append(dict(bufferView=self.view(raw), mimeType="image/png" if path.endswith("png") else "image/jpeg"))
        self.j.setdefault("samplers", [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)])
        self.j.setdefault("textures", []).append(dict(source=len(self.j["images"]) - 1, sampler=0))
        return len(self.j["textures"]) - 1

    def save(self, path):
        while len(self.b) % 4:
            self.b.append(0)
        self.j["buffers"] = [dict(byteLength=len(self.b))]
        for k in ("materials", "meshes"):
            if not self.j[k]:
                del self.j[k]
        t = json.dumps(self.j, separators=(",", ":")).encode()
        t += b" " * (-len(t) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(self.b)))
            f.write(struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(self.b), b"BIN\0") + bytes(self.b))


def plain(path, parts):
    """A file with nothing but shapes, to look at: parts is a list of (name, P, Q) or (name, P, Q, colour a point)."""
    import base_v4 as b
    o = Out()
    for name, P, Q, *c in parts:
        d, at, r = o.prim(P, b.normals(P, Q), b.tris(Q), color=c[0] if c else None)
        if c:
            o.j["materials"] = [dict(name="look", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=0.7), doubleSided=True)]
            d["material"] = 0
        o.j["meshes"].append(dict(name=name, primitives=[d]))
        o.j["nodes"].append(dict(name=name, mesh=len(o.j["meshes"]) - 1, translation=at.tolist(), scale=[r] * 3))
        o.j["scenes"][0]["nodes"].append(len(o.j["nodes"]) - 1)
    o.save(path)
