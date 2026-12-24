"""Puts a built figure (figure_v4.py) on its skeleton with its clips and writes the kit's file.

    python export_v4.py bard [out.glb]

The skeleton is that of the file the site had, number for number: out/v4/source/<file>.glb. The bones it lacks (fingers,
eyes, lids, jaw, brows) come from the extended rig (rigs_v4.py). They rest in the pose the figure's own file asks for
(REST), and the skin is bound to the straight one. A figure with no file there (the table's five) gets its whole skeleton
from the extended rig, SIZE metres to a unit (1 if its file does not say).
The clips are the ones out/v4/actions.json names, as acts_v4.py wrote them down (out/v4/acts_<name>.npz).
"""
import importlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb_v4 as gw  # noqa: E402
import sdf_v3 as s  # noqa: E402

OUT = os.path.join(HERE, "out", "v4")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])
NP = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8, 5122: np.int16}
K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def values(j, blob, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    k = K[a["type"]]
    return np.frombuffer(blob, NP[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], k)


def quat(M):
    """A turning matrix as x, y, z, w."""
    m = M[:3, :3]
    t = np.trace(m)
    if t > 0:
        r = np.sqrt(1 + t) * 2
        q = [(m[2, 1] - m[1, 2]) / r, (m[0, 2] - m[2, 0]) / r, (m[1, 0] - m[0, 1]) / r, r / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        r = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / r]
        q[i], q[j], q[k] = r / 4, (m[j, i] + m[i, j]) / r, (m[k, i] + m[i, k]) / r
    q = np.array(q)
    return q / np.linalg.norm(q)


def rot(ax, deg):
    M = np.eye(4)
    M[:3, :3] = s.rot(ax, deg).T
    return M


FINGERS = ("index", "middle", "ring", "little")


def curl(rig, pose, fans=(-11, -3, 5.5, 15)):
    """Finger bones bent toward the palm. pose: side -> dict(f=three joints, more=a finger, close, t=thumb, across).
    Returns bone -> its turn in the rig's own axes."""
    out = {}
    M = {n: np.array(b["matrix"]) for n, b in rig.items()}
    for x, g in pose.items():
        sg = 1 if x == "l" else -1
        for i, n in enumerate(FINGERS):
            for k in range(3):
                m = M[f"{n}.{k + 1}.{x}"]
                along, up = m[:3, 1], m[:3, 2]
                a = np.asarray(g["f"][k] if np.ndim(g["f"][k]) == 0 else g["f"][k][i]) + g["more"][i] * (0.5 if k == 2 else 1)
                R = rot(np.cross(up, along), a)
                if k == 0:
                    R = R @ rot(up, -fans[i] * g["close"] * sg)
                out[f"{n}.{k + 1}.{x}"] = R
        for k in range(3):
            m = M[f"thumb.{k + 1}.{x}"]
            R = rot(np.cross(m[:3, 2], m[:3, 1]), g["t"][k])
            if k == 0:
                R = rot((1, -0.12 * sg, 0.10 * sg), g["across"] * sg) @ R
            out[f"thumb.{k + 1}.{x}"] = R
    return out


def bare(who, rig, size):
    """What a source file would have held of a figure that has none: a node for the figure and the bones without a parent."""
    top = [n for n in rig if not rig[n]["parent"]]
    nodes = [dict(name=f"{who}_rig", children=list(range(1, len(top) + 1)))]
    ibm = []
    for n in top:
        L = C @ np.array(rig[n]["matrix"])
        nodes.append(dict(name=n, translation=(L[:3, 3] * size).round(6).tolist(), rotation=quat(L).round(7).tolist(), scale=[size] * 3))
        ibm.append(np.linalg.inv(np.diag([size, size, size, 1.0]) @ L))
    return dict(nodes=nodes, scenes=[dict(name="Scene", nodes=[0])], skins=[dict(joints=list(range(1, len(top) + 1)))]), ibm


def qmul(a, b):
    x1, y1, z1, w1 = a
    x2, y2, z2, w2 = b.T
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], 1)


ROT, LOC, BIG = "rotation_quaternion", "location", "scale"
TURNS_ONLY = ("eye", "lid", "lid_low")                                                           # these stand where the figure's own eye is


def clips(who, rig, o, at, size):
    """The clips as tracks of the file's bones. What never leaves the bone's rest is left out: a player puts it there anyway."""
    d = np.load(os.path.join(OUT, f"acts_{who}.npz"))
    tracks = {}
    for k in d.files:
        if "/" in k:
            c, bone, path = k.split("/")
            tracks.setdefault(c, []).append((bone, path, k))
    times, worst = {}, 0.0
    for c in d["clips"]:
        c = str(c)
        q = dict(name=c, channels=[], samplers=[])
        n = max(len(d[k]) for _, _, k in tracks[c])

        def when(still):
            """The frames' times, or for a track that keeps still the clip's first and last."""
            if (n, still) not in times:
                times[n, still] = o.acc(np.array([0, (n - 1) / 24] if still else np.arange(n) / 24, np.float32), bounds=True)
            return times[n, still]
        for bone, path, k in tracks[c]:
            if bone not in at or (path != ROT and bone.split(".")[0] in TURNS_ONLY):
                continue
            node, v = o.j["nodes"][at[bone]], d[k].astype(np.float64)
            M = np.array(rig[bone]["matrix"])
            par = rig[bone]["parent"]
            L = np.linalg.inv(np.array(rig[par]["matrix"])) @ M if par else C @ M
            if path == ROT:
                x = v[:, [1, 2, 3, 0]]
                v = qmul(quat(L), x / np.linalg.norm(x, axis=1, keepdims=True))
                turn = np.cumprod(np.concatenate([[1.0], np.where((v[1:] * v[:-1]).sum(1) < 0, -1.0, 1.0)]))      # the short way round from each frame to the next
                v = v * turn[:, None]
                rest = np.array(node.get("rotation", (0, 0, 0, 1)), float)
                same = np.abs((v * rest).sum(1)).min() > 1 - 1e-9
                if not same:
                    a = np.round(v * 32767).astype(np.int16)
                    worst = max(worst, float(np.abs(a / 32767 - v).max()))
            else:
                k0 = 1.0 if par else size0(node)
                v = (L[:3, 3] + v @ L[:3, :3].T) * k0 if path == LOC else v * k0
                rest = np.array(node.get("translation", (0, 0, 0)) if path == LOC else node.get("scale", (1, 1, 1)), float)
                same = np.abs(v - rest).max() < 2e-5
                a = v.astype(np.float32)
            if same:
                continue
            still = bool((a == a[0]).all())
            a, t = a[[0, -1]] if still else a, when(still)
            q["samplers"].append(dict(input=t, output=o.acc(a, path == ROT), interpolation="LINEAR"))
            q["channels"].append(dict(sampler=len(q["samplers"]) - 1, target=dict(node=at[bone], path={ROT: "rotation", LOC: "translation", BIG: "scale"}[path])))
        assert q["channels"], c
        o.j["animations"].append(q)
    return worst


def size0(node):
    return float(node.get("scale", (1, 1, 1))[0])


def write(who, path=None):
    fig = importlib.import_module(who + "_v4")
    rig = json.load(open(os.path.join(OUT, f"rig_{who}.json")))
    src = os.path.join(OUT, "source", fig.FILE)
    have = os.path.exists(src)
    if have:
        j, blob = gw.read(src)
    else:
        j, ibm = bare(who, rig, getattr(fig, "SIZE", 1.0))
    has = {n.get("name") for n in j["nodes"]}
    for n in rig:                                                                               # an eye and its lids turn about the middle of the eye they were made for
        if n.split(".")[0] in ("eye", "lid", "lid_low") and n not in has:
            m = np.array(rig[n]["matrix"])
            m[:3, 3] = fig.world(fig.HEAD.c) * ((1, 1, 1) if n.endswith(".l") else (-1, 1, 1))
            rig[n]["matrix"] = m.tolist()
    d = np.load(os.path.join(OUT, who + ".npz"))
    o = gw.Out()
    o.j["asset"]["generator"] = "export_v4.py"
    # ---- the nodes that are not models, as they are
    old = j["nodes"]
    keep = [i for i, n in enumerate(old) if "mesh" not in n]
    to = {a: b for b, a in enumerate(keep)}
    for i in keep:
        n = {k: v for k, v in old[i].items() if k not in ("children", "skin")}
        ch = [to[c] for c in old[i].get("children", []) if c in to]
        if ch:
            n["children"] = ch
        o.j["nodes"].append(n)
    o.j["scenes"] = [dict(name=j["scenes"][0].get("name", "Scene"), nodes=[to[c] for c in j["scenes"][0]["nodes"] if c in to])]
    at = {n["name"]: i for i, n in enumerate(o.j["nodes"])}
    skin = j["skins"][0]
    joints = [to[i] for i in skin["joints"]]
    if have:
        ibm = [m.reshape(4, 4).T for m in values(j, blob, skin["inverseBindMatrices"]).astype(np.float64)]
    names = [o.j["nodes"][i]["name"] for i in joints]
    # the file binds in metres, the rig is in its own units; else the two agree on every bone they share
    size = float(np.linalg.norm(np.linalg.inv(ibm[0])[:3, 0]))
    SC = np.diag([size, size, size, 1.0]) @ C
    worst = max(np.abs(np.linalg.inv(ibm[k])[:3] - (SC @ np.array(rig[n]["matrix"]))[:3]).max() for k, n in enumerate(names) if n in rig)
    print("bones shared", len([n for n in names if n in rig]), "of", len(names), "furthest apart", round(float(worst), 5))
    # ---- the bones it lacks
    pose = curl(rig, fig.REST)
    added = [n for n in rig if n not in at]
    done = set(at)
    while added:
        for n in list(added):
            par = rig[n]["parent"]
            if par not in done:
                continue
            Mp, M = np.array(rig[par]["matrix"]), np.array(rig[n]["matrix"])
            loc = np.linalg.inv(Mp) @ M
            if n in pose:
                m3 = M.copy()
                m3[:3, 3] = 0
                loc = loc @ np.linalg.inv(m3) @ pose[n] @ m3
            o.j["nodes"].append(dict(name=n, translation=loc[:3, 3].round(6).tolist(), rotation=quat(loc).round(6).tolist()))
            k = len(o.j["nodes"]) - 1
            o.j["nodes"][at[par]].setdefault("children", []).append(k)
            at[n] = k
            joints.append(k), names.append(n), ibm.append(np.linalg.inv(SC @ M))
            added.remove(n), done.add(n)
    o.j["skins"] = [dict(name=who, joints=joints, inverseBindMatrices=o.acc(np.array([m.T.ravel() for m in ibm], np.float32)))]
    if "skeleton" in skin:
        o.j["skins"][0]["skeleton"] = to[skin["skeleton"]]
    # ---- the pictures and the material
    tex = [o.image(os.path.join(OUT, f"{who}_{k}.jpg")) for k in ("color", "normal", "orm")]
    o.j["materials"] = [dict(name="figure", pbrMetallicRoughness=dict(baseColorTexture=dict(index=tex[0]), metallicRoughnessTexture=dict(index=tex[2]), metallicFactor=1, roughnessFactor=1), normalTexture=dict(index=tex[1]))]
    soft = json.loads(json.dumps(o.j["materials"][0]))
    if getattr(fig, "BOTH_SIDES", False):
        o.j["materials"][0]["doubleSided"] = True
    soft["doubleSided"] = True
    soft["name"] = "figure_soft"
    o.j["materials"].append(soft)
    # ---- the meshes, beside the ones they replace
    home = next(i for i, n in enumerate(old) if any("skin" in old[c] for c in n.get("children", []))) if have else 0
    grp = sorted({k.split("/")[0] for k in d.files if "/" in k}, key=lambda g: (g != "skin", g))
    bones = [str(x) for x in d["bones"]]
    idx = np.array([names.index(n) for n in bones])
    tot = 0
    for g in grp:
        P, N, U, J, W, T = (d[f"{g}/{k}"] for k in "PNUJWT")
        w = np.floor(W / W.sum(1, keepdims=True) * 255 + 1e-4).astype(int)
        w[np.arange(len(w)), W.argmax(1)] += 255 - w.sum(1)
        a = dict(POSITION=o.acc((gw.up(P) * size).astype(np.float32), False, 34962, True), NORMAL=o.acc(np.round(s.unit(gw.up(N)) * 127).astype(np.int8), True, 34962),
                 TEXCOORD_0=o.acc(np.round(np.clip(np.stack([U[:, 0], 1 - U[:, 1]], 1), 0, 1) * 65535).astype(np.uint16), True, 34962),
                 JOINTS_0=o.acc(np.where(w > 0, idx[J], 0).astype(np.uint8), False, 34962), WEIGHTS_0=o.acc(w.astype(np.uint8), True, 34962))
        nm = fig.NAME if g == "skin" else f"{fig.NAME}_{g}"
        o.j["meshes"].append(dict(name=nm, primitives=[dict(attributes=a, indices=o.acc(T.ravel().astype(np.uint16 if len(P) < 65535 else np.uint32), False, 34963), material=1 if g == "soft" else 0)]))
        o.j["nodes"].append(dict(name=nm, mesh=len(o.j["meshes"]) - 1, skin=0))
        o.j["nodes"][to[home]].setdefault("children", []).append(len(o.j["nodes"]) - 1)
        tot += len(T)
        print(nm, "triangles", len(T), "points", len(P))
    o.j["extensionsUsed"] = o.j["extensionsRequired"] = ["KHR_mesh_quantization"]
    # ---- the clips
    o.j["animations"] = []
    clips(who, rig, o, at, size)
    path = path or os.path.join(KIT, fig.FILE)
    o.save(path)
    print("wrote", path, os.path.getsize(path), "triangles", tot, "bones", len(joints), "clips", len(o.j["animations"]))


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
