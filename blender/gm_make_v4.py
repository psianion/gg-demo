"""Builds the GM, p1 or p2, turns what comes out to the room's metres, and writes the kit's file.

    python gm_make_v4.py build gm [size] [draft]     out/v4/<who>.npz and the three pictures
    python gm_make_v4.py file gm [out.glb]           the file (export_v4), its clips thinned, its lens clear
    python gm_make_v4.py list gm p1 p2                their entries in the kit's manifest.json
"""
import importlib
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import figure_v4 as fg  # noqa: E402
import glb_v4 as gw  # noqa: E402

F = np.float32


# ---------------------------------------------------------------- the build
def build(who, *more):
    fig = importlib.import_module(who + "_v4")
    sys.argv = ["figure_v4.py", who, *more]
    fg.main()
    path = os.path.join(fg.OUT, who + ".npz")
    d = dict(np.load(path))
    n = 0
    for k in d:
        if k.endswith("/P"):
            d[k] = (d[k] / fig.U).astype(F)
        if k.endswith("/T"):
            n += len(d[k])
    np.savez(path, **d)
    for k, q in (("color", 6), ("normal", 6), ("orm", 6)):                                       # small on the page: a lighter hand with the pictures
        p = os.path.join(fg.OUT, f"{who}_{k}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-q:v", str(q), "-pix_fmt", "yuvj420p" if k != "normal" else "yuvj444p", p + ".jpg"], check=True)
        os.replace(p + ".jpg", p)
        print(k, os.path.getsize(p) // 1024, "KB")
    print("in metres; triangles", n)


# ---------------------------------------------------------------- the file
def thin(t, v, tol):
    """The fewest of a track's own keys between which a straight line stays within tol of all the others."""
    n = len(t)
    keep, todo = {0, n - 1}, [(0, n - 1)]
    while todo:
        a, c = todo.pop()
        if c - a < 2:
            continue
        w = ((t[a:c + 1] - t[a]) / (t[c] - t[a]))[:, None]
        g = v[a] * (1 - w) + v[c] * w
        if v.shape[1] == 4:
            g = g / np.linalg.norm(g, axis=1, keepdims=True)
        e = np.linalg.norm(v[a:c + 1] - g, axis=1)
        k = int(e.argmax())
        if e[k] > tol:
            keep.add(a + k)
            todo += [(a, a + k), (a + k, c)]
    return np.array(sorted(keep))


def write(who, path=None):
    fig = importlib.import_module(who + "_v4")
    path = path or os.path.join(ex.KIT, fig.FILE)
    tmp = os.path.join(ex.OUT, f"{who}_whole.glb")
    big = fig.world
    fig.world = lambda P: big(P) / fig.U                                                         # the skeleton is in metres, the figure was drawn larger
    try:
        ex.write(who, tmp)
    finally:
        fig.world = big
    j, blob = gw.read(tmp)
    o = gw.Out()
    acc = {}

    def view(i, **kw):
        q = j["bufferViews"][i]
        return o.view(blob[q.get("byteOffset", 0):q.get("byteOffset", 0) + q["byteLength"]], q.get("target"), q.get("byteStride"))

    def carry(i):
        if i not in acc:
            a = dict(j["accessors"][i])
            a["bufferView"] = view(a["bufferView"])
            o.j["accessors"].append(a)
            acc[i] = len(o.j["accessors"]) - 1
        return acc[i]
    for k in ("asset", "scene", "scenes", "nodes", "materials", "textures", "samplers", "extensionsUsed", "extensionsRequired"):
        o.j[k] = j[k]
    o.j["images"] = [dict(q, bufferView=view(q["bufferView"])) for q in j["images"]]
    o.j["skins"] = [dict(q, inverseBindMatrices=carry(q["inverseBindMatrices"])) for q in j["skins"]]
    for m in j["meshes"]:
        for p in m["primitives"]:
            p["attributes"] = {k: carry(v) for k, v in p["attributes"].items()}
            p["indices"] = carry(p["indices"])
            if m["name"].endswith("_lens"):
                o.j["materials"].append(dict(name="lens", alphaMode="BLEND", doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[0.86, 0.94, 0.95, 0.16], metallicFactor=0, roughnessFactor=0.08)))
                p["material"] = len(o.j["materials"]) - 1
        o.j["meshes"].append(m)
    o.j["animations"], kept, was, times = [], 0, 0, {}
    for a in j["animations"]:
        q = dict(name=a["name"], channels=[], samplers=[])
        for c in a["channels"]:
            sm = a["samplers"][c["sampler"]]
            t, raw = ex.values(j, blob, sm["input"])[:, 0], ex.values(j, blob, sm["output"])
            turn = raw.dtype == np.int16
            v = raw.astype(np.float64) / (32767 if turn else 1)
            name = j["nodes"][c["target"]["node"]]["name"].split(".")[0]
            far = name in ("root", "spine", "chest", "neck", "head", "upperarm", "lowerarm")       # these move what hangs on them: held closer
            k = thin(t, v, (0.0010 if far else 0.0030) if turn else 0.0002)
            kept, was = kept + len(k), was + len(t)
            key = t[k].tobytes()
            if key not in times:
                times[key] = o.acc(t[k].copy(), bounds=True)
            q["samplers"].append(dict(input=times[key], output=o.acc(raw[k].copy(), turn), interpolation="LINEAR"))
            q["channels"].append(dict(sampler=len(q["samplers"]) - 1, target=c["target"]))
        o.j["animations"].append(q)
    o.save(path)
    os.remove(tmp)
    print("wrote", path, os.path.getsize(path) // 1024, "KB; keys", kept, "of", was, "; pictures", sum(j["bufferViews"][q["bufferView"]]["byteLength"] for q in j["images"]) // 1024, "KB")


def listed(*who):
    """These figures' own entries in the kit's list, read fresh and written back in one step; nothing else in it moves."""
    path = os.path.join(ex.KIT, "manifest.json")
    data = open(path, "rb").read()
    raw = data.decode("utf-8")
    J, was = json.loads(raw), json.loads(raw)
    said = json.load(open(os.path.join(ex.OUT, "actions.json"), encoding="utf-8"))["figures"]
    for w in who:
        f = os.path.join(ex.KIT, f"folk__{w}.glb")
        j, _ = gw.read(f)
        clips = [dict(name=a["name"], first=0, last=said[w]["clips"][a["name"]]["frames"], **{k: said[w]["clips"][a["name"]][k] for k in ("seconds", "loop", "use")}) for a in j["animations"]]
        tri = sum(j["accessors"][p["indices"]]["count"] // 3 for m in j["meshes"] for p in m["primitives"])
        J["slots"][f"folk_{w}"] = dict(default="a", variants=dict(a=dict(glb=os.path.basename(f), source=f"blender/{w}_v4.py", units="metres, the seat's own space: the floor under the seat's middle, the table's top at 0.75", faces="-Y in Blender, +Z in glTF", fps=24, triangles=tri, clips=clips)))
        print("listed", w, "triangles", tri, "clips", len(clips))
    out = json.dumps(J, indent=1, ensure_ascii="\\u" in raw) + ("\n" if raw.rstrip("\r\n") != raw else "")
    assert {k: v for k, v in json.loads(out)["slots"].items() if k[5:] not in who or k[:5] != "folk_"} == {k: v for k, v in was["slots"].items() if k[5:] not in who or k[:5] != "folk_"}
    with open(path + ".tmp1", "wb") as h:
        h.write(out.replace("\n", "\r\n").encode("utf-8") if b"\r\n" in data else out.encode("utf-8"))
    os.replace(path + ".tmp1", path)


if __name__ == "__main__":
    dict(build=build, file=write, list=listed)[sys.argv[1]](*sys.argv[2:])
