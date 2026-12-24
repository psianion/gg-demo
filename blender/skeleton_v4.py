"""The three skeletons of the story, bone by bone.

guard   middle height, square in the jaw and the shoulder
tall    long and thin, narrow in the skull
small   short and broad, big in the skull

    python skeleton_v4.py make a          the forms, the net, the pictures, the weights: out/v4/skel/a.npz (SS=2 for the final)
    node live.mjs run skel_scene_v4.py GG_SKEL="pictures place" GG_KINDS="a b c" GG_ONLY=
    python skeleton_v4.py export          out/v4/skeleton__a.glb to __c.glb and skeleton_manifest.json
    python skeleton_v4.py install         those into the kit
    python skeleton_v4.py see a "0,3 -35,8" 0,0,0.97,1.02 idle:0.5        a quick look, out/v4/skel/look.png

Blender's own Python runs the first and the last two (numpy is all they need); only skel_scene_v4.py needs the scene.
skel_form_v4.py has the bones, skel_gear_v4.py what they wear, skel_net_v4.py the nets, skel_paint_v4.py the paint.
"""
import os
import sys
import time

import numpy as np

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import skel_form_v4 as form  # noqa: E402
import skel_net_v4 as k  # noqa: E402
import skel_look_v4 as look  # noqa: E402

OUT = os.path.join(HERE, "out", "v4", "skel")
KIT_A = os.path.join(HERE, "..", "story-v1", "public", "models", "kit", "skeleton__a.glb")
TODAY = os.path.join(HERE, "out", "kit", "skeleton__a.glb")                                          # skeleton_lp.py's own: the bones and the clips
ROT = k.rot
KINDS = dict(
    a=dict(kind="a", name="guard", seed=3, size=1.09, bone=1.0, limb=1.35, head=(1.0, 1.0, 1.0), cage=(1.0, 1.0), hips=1.0,
           skull=dict(nicks=[((0.150, -0.285, 1.668), (0.0065, 0.042, 0.060), ROT((0, 1, 0), -32))], cracks=[([(0.165, -0.24, 1.70), (0.150, -0.235, 1.76), (0.178, -0.19, 1.80)], 0.0028, 0.006)]),
           jaw={}, ribs={(1, 3): "crack", (-1, 5): "short"}, teeth=((6,), (3,), {(0, 3): 0.60})),
    b=dict(kind="b", name="tall", seed=5, size=1.19, bone=0.88, limb=1.42, head=(0.92, 0.97, 1.05), cage=(0.92, 1.03), hips=0.94,
           skull=dict(cracks=[([(-0.05, -0.23, 1.76), (-0.075, -0.20, 1.83), (-0.045, -0.13, 1.89), (-0.09, -0.05, 1.92)], 0.0032, 0.007)]),
           jaw=dict(nicks=[((0.092, -0.230, 1.322), (0.030, 0.050, 0.046)), ((-0.185, 0.030, 1.300), (0.030, 0.026, 0.026))], cracks=[([(0.095, -0.232, 1.29), (0.088, -0.238, 1.26), (0.100, -0.225, 1.235)], 0.0028, 0.006)]),
           ribs={(1, 3): "gone", (1, 4): "short", (-1, 2): "crack"}, teeth=((3, 8), (0, 1, 2, 3), {(1, 6): 0.6})),
    c=dict(kind="c", name="small", seed=8, size=0.98, bone=1.14, limb=1.25, head=(1.08, 1.03, 0.98), cage=(1.07, 1.03), hips=1.05,
           skull=dict(hole=((0.135, -0.055, 1.882), 0.040), cracks=[([(0.135, -0.09, 1.88), (0.115, -0.16, 1.84), (0.125, -0.21, 1.77), (0.100, -0.25, 1.72)], 0.0036, 0.008), ([(0.10, -0.05, 1.90), (0.03, -0.03, 1.93), (-0.05, -0.05, 1.925)], 0.0032, 0.007),
                      ([(0.17, -0.04, 1.86), (0.225, -0.01, 1.79), (0.245, 0.03, 1.72)], 0.0032, 0.007), ([(0.14, -0.01, 1.89), (0.13, 0.07, 1.90), (0.16, 0.13, 1.87)], 0.0028, 0.006)]),
           jaw={}, ribs={(-1, 4): "short", (1, 1): "crack"}, teeth=((1, 5), (4, 8), {(0, 4): 0.7}), lost=("ulna.l",)),
)


class Body:
    """Every part of one skeleton in one net, with who each face and point belongs to."""

    def __init__(self, parts):
        self.parts = parts
        net = k.join([p.net for p in parts])
        self.P, self.Q, self.uv, self.isl = net.P, net.Q, net.uv, net.isl
        self.of = np.concatenate([np.full(len(p.net.Q), i) for i, p in enumerate(parts)])           # a face's part
        self.at = np.concatenate([np.full(len(p.net.P), i) for i, p in enumerate(parts)])           # a point's part
        self.T, self.face, self.corner = k.tris(self.Q)
        self.N = k.normals(self.P, self.Q)


def weights(b):
    """Each point's bones and shares, four at most."""
    names, W = [], {}
    for i, p in enumerate(b.parts):
        m = np.flatnonzero(b.at == i)
        for n, w in ({p.bone: np.ones(len(m))} if isinstance(p.bone, str) else p.bone(b.P[m])).items():
            W.setdefault(n, np.zeros(len(b.P)))[m] = w
    names = sorted(W)
    M = np.stack([W[n] for n in names], 1)
    assert ((M > 0).sum(1) <= 4).all()
    return names, M / M.sum(1, keepdims=True)


def make(kind, size=768, ss=1):
    """One skeleton, whole: his net, his pictures, his weights, kept in out/v4/skel/<kind>.npz."""
    import skel_paint_v4 as sp
    K = KINDS[kind]
    b = Body(form.bones(K))
    uv, maps, info = sp.bake(b, K, size, ss)
    names, W = weights(b)
    spark = np.array([p.stuff == "spark" for p in b.parts])[b.of]
    np.savez(os.path.join(OUT, kind + ".npz"), P=b.P, Q=b.Q, N=b.N, uv=uv, of=b.of, at=b.at, spark=spark, names=names, W=W, parts=[p.name for p in b.parts],
             colour=(maps["colour"] * 255 + 0.5).astype(np.uint8), normal=((maps["normal"] * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), rough=(maps["rough"] * 255 + 0.5).astype(np.uint8), info=[info["density"], info["cover"], info["miss"]])
    print("MADE", kind, "triangles", len(b.T), "points", len(b.P))


def kept(kind):
    d = dict(np.load(os.path.join(OUT, kind + ".npz")))
    d["T"], d["face"], d["corner"] = k.tris(d["Q"])
    d["uv3"] = d["uv"][d["face"][:, None], d["corner"]]
    d["maps"] = dict(colour=d["colour"] / 255, normal=k.unit(d["normal"] / 255 * 2 - 1))
    return d


def posed(d, clip, t):
    """His points and normals at a time of a clip."""
    B = look.play(TODAY, clip, t)
    P, N = np.zeros_like(d["P"], np.float64), np.zeros_like(d["N"], np.float64)
    for j, n in enumerate(d["names"]):
        w = d["W"][:, j:j + 1]
        P += w * (d["P"] @ B[n][:3, :3].T + B[n][:3, 3])
        N += w * (d["N"] @ B[n][:3, :3].T)
    return P.astype(np.float32), k.unit(N)


def export():
    """The three files, and the entries the kit's manifest would take."""
    import json
    import skel_glb_v4 as g
    dark = os.path.join(OUT, "sockets.png")
    look.png(dark, np.tile(np.array([0x12, 0x0D, 0x0C]) / 255, (4, 4, 1)))
    with open(os.path.join(os.path.dirname(TODAY), "manifest.json")) as f:
        was = json.load(f)["slots"]["skeleton"]["variants"]["a"]
    new = {}
    for x, K in KINDS.items():
        d = kept(x)
        path = os.path.join(HERE, "out", "v4", f"skeleton__{x}.glb")
        counts, size, bones = g.write(path, TODAY, d, "skeleton_" + x, K["size"], [os.path.join(OUT, f"{x}_{t}.jpg") for t in ("colour", "normal", "rough")] + [dark])
        tall = float(d["P"][:, 2][~np.isin(d["at"], [i for i, p in enumerate(d["parts"]) if str(p).startswith(("arrow", "feather"))])].max()) * g.UNIT * K["size"]
        new[x] = dict(was, glb=f"skeleton__{x}.glb", collection="v4_skel_" + x, source="blender/skeleton_v4.py: " + K["name"], height=round(tall, 3), triangles=sum(c[0] for c in counts), units_per_metre=round(1 / (g.UNIT * K["size"]), 4), copies=1)
        print("FILE", path, "KB", size // 1024, "triangles and points", counts, "bones", len(bones), "height", round(tall, 3))
    with open(os.path.join(HERE, "out", "v4", "skeleton_manifest.json"), "w") as f:
        json.dump(dict(skeleton=dict(default="a", variants=new)), f, indent=1)


def install():
    """The three files into the kit, and their entries into the skeleton slot of its manifest: nothing else in it moves."""
    import json
    import shutil
    kit, out = os.path.normpath(os.path.dirname(KIT_A)), os.path.join(HERE, "out", "v4")
    path = os.path.join(kit, "manifest.json")
    with open(path, encoding="utf8", newline="") as f:
        text = f.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    was = json.loads(text)
    flat = lambda m: json.dumps(m, indent=1).replace("\n", nl)                                        # noqa: E731
    assert flat(was) == text.rstrip(), "the manifest is not written the way this writes it"
    with open(os.path.join(out, "skeleton_manifest.json")) as f:
        new = json.load(f)["skeleton"]
    now = json.loads(text)
    now["slots"]["skeleton"] = new
    assert all(now[k] == was[k] for k in was if k != "slots") and all(now["slots"][k] == was["slots"][k] for k in was["slots"] if k != "skeleton")
    for v in new["variants"].values():
        shutil.copyfile(os.path.join(out, v["glb"]), os.path.join(kit, v["glb"]))
    with open(path, "w", encoding="utf8", newline="") as f:
        f.write(flat(now) + text[len(text.rstrip()):])
    print("INSTALLED", [(v["glb"], os.path.getsize(os.path.join(kit, v["glb"])) // 1024) for v in new["variants"].values()], "KB")


if __name__ == "__main__":
    t = time.time()
    os.makedirs(OUT, exist_ok=True)
    kind = sys.argv[1] if len(sys.argv) > 1 else "a"
    if kind == "make":
        make(sys.argv[2], 768, int(os.environ.get("SS", "1")))
        print("seconds", round(time.time() - t))
        sys.exit()
    if kind == "export":                                     # after skel_scene_v4.py has written the pictures
        export()
        sys.exit()
    if kind == "install":
        install()
        sys.exit()
    if kind == "see":                                        # see a "0,3 -35,8" x,y,z,half clip:t [plain]
        d = kept(sys.argv[2])
        P, N = posed(d, *((c := sys.argv[5].split(":"))[0], float(c[1]))) if len(sys.argv) > 5 and ":" in sys.argv[5] else (d["P"], d["N"])
        cells = [look.view(P, N, d["T"], *map(float, v.split(",")), [float(x) for x in sys.argv[4].split(",")], int(os.environ.get("CELL", "620")), uv3=d["uv3"], maps=d["maps"], wire="wire" in sys.argv) for v in sys.argv[3].split()]
        look.png(os.path.join(OUT, os.environ.get("NAME", "look") + ".png"), look.sheet(cells, int(os.environ.get("COLS", "2"))))
        print("seconds", round(time.time() - t))
        sys.exit()
    want = os.environ.get("ONLY")
    if want:                                                 # a part of him alone, for a look
        K = KINDS[kind]
        ps = {"head": lambda: [form.warp(p, K["head"], form.HINGE) for p in [form.skull(K), *form.both([form.arch()]), form.jaw(K), *form.teeth(K)]],
              "hips": lambda: [form.vertebra(i, z, "l", K) for i, z in enumerate(form.LUMB)] + form.pelvis(K) + form.both(form.leg(K)), "arm": lambda: form.arm(K), "leg": lambda: form.leg(K), "chest": lambda: [form.vertebra(i, z, *a) for i, (z, a) in enumerate([(z, ("n", K)) for z in form.NECK] + [(z, ("t", K)) for z in form.THOR] + [(z, ("l", K)) for z in form.LUMB])] + form.ribs(K) + form.shoulders(K)}[want]()
    b = Body(ps if want else form.bones(KINDS[kind]))
    n = {}
    for i, p in enumerate(b.parts):
        key = p.name.rstrip("0123456789.lr").split(".")[0]
        n[key] = n.get(key, 0) + int((b.of[b.face] == i).sum())
    print("triangles", len(b.T), n, "seconds", round(time.time() - t, 1))
    views = sys.argv[2] if len(sys.argv) > 2 else "0,3 -35,8 90,3 180,5"
    box = [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "0,0,0.97,1.02").split(",")]
    cells = [look.true(b.parts, *map(float, v.split(",")), box, 620) for v in views.split()] if "true" in sys.argv[4:] else [look.view(b.P, b.N, b.T, *map(float, v.split(",")), box, 620, wire="w" in sys.argv[4:]) for v in views.split()]
    look.png(os.path.join(OUT, os.environ.get("NAME", "look") + ".png"), look.sheet(cells, 2 if len(cells) != 3 else 3))
    print("done", round(time.time() - t, 1))
