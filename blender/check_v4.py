"""Section 6 of the plan, measured on what was built and on the file the page gets.

    python check_v4.py bard            prints the numbers and writes out/v4/check_<name>.json
"""
import importlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import base_v4 as b  # noqa: E402
import export_v4 as ex  # noqa: E402
import figure_v4 as fg  # noqa: E402
import glb_v4 as gw  # noqa: E402
import hand_v3 as hv  # noqa: E402
import head_v4 as hd  # noqa: E402
import sdf_v3 as s  # noqa: E402

BUDGET = dict(goblin=20000)
who = sys.argv[1]
fig = importlib.import_module(who + "_v4")
H = fig.HEAD
R = {}


def say(k, v, want="", ok=None):
    R[k] = dict(value=v, want=want, ok=None if ok is None else bool(ok))
    print(f"{'    ' if ok is None else ' ok ' if ok else 'OUT '} {k}: {v}" + (f"   ({want})" if want else ""))


parts = {p.name: p for p in fg.build(fig, lambda *a: None)}
# ---------------------------------------------------------------- face (in heads: chin to crown is one)
L = parts["head"].hi.L
f = lambda x, z: float(hd.front(H.form, np.array([[x, z]], np.float32))[0])                      # noqa: E731
chin = float(getattr(fig, "CHIN", H.M["chin"][0][2] - H.M["chin"][1][2]))                           # the bone's lowest point, not the beard's
crown = float(getattr(fig, "CROWN", 0.5))
tall = crown - chin
say("eye line, of the head's height", round((0 - chin) / tall, 3), "0.45 to 0.55", 0.45 <= -chin / tall <= 0.55)
u, v = H.slit(np.linspace(0, 1, 400, endpoint=False), 0.0)
E = H.look(u, v, np.full(400, 1.07))
wide = float(np.ptp(E[:, 0]))
gap = float(E[:, 0].min() * 2)
say("eyes apart, in eye widths", round(gap / wide, 3), "0.9 to 1.1", 0.9 <= gap / wide <= 1.1)
row = np.abs(L[:, 2]) < 0.012
hw = float(np.abs(L[row & (L[:, 1] > -0.25), 0]).max()) * 2
say("head's width at the eyes, in eye widths", round(hw / wide, 2), "about 5", 4.2 <= hw / wide <= 5.8)
fr = float(H.c[1] - H.r)
brow, nose = float(np.min([f(x, z) for x in (0.08, H.c[0]) for z in np.linspace(0.05, 0.16, 12)])), f(0, 0.0)
say("front of the eye behind the brow, and behind the bridge", [round(fr - brow, 3), round(fr - nose, 3)], "above 0", fr > brow and fr > nose)
ring = getattr(fig, "IRIS", 30.0)
cover = (ring - H.M["up"]) / (2 * ring)
say("iris under the upper lid", round(cover, 3), "0.10 to 0.20", 0.10 <= cover <= 0.20)
say("lower lid against the iris's bottom edge (degrees above it)", round(ring - H.M["low"], 1), "0 or more: no white", ring - H.M["low"] >= 0)
if hasattr(fig, "NOSE_W"):
    nw = fig.NOSE_W * 2
else:
    nw = 2 * (H.M["wing"][0][0] + H.M["wing"][1][0])
say("nose's wings, in gaps between the eyes", round(nw / gap, 2), "about 1", 0.85 <= nw / gap <= 1.25)
say("mouth's width, in pupil distances", round(2 * H.mo["w"] / (2 * float(H.c[0])), 2), "about 1", 0.8 <= H.mo["w"] / float(H.c[0]) <= 1.15)
say("upper lip against lower", round(H.mo["up"] / H.mo["low"], 2), "below 1", H.mo["up"] < H.mo["low"])
back = float(L[L[:, 2] > -0.05, 1].max()) if who != "goblin" else None
if back is not None:
    nk = L[(np.abs(L[:, 2] + 0.55) < 0.05), 1].max()
    say("back of the head beyond the back of the neck", round(back - float(nk), 3), "well behind: 0.1 or more", back - nk > 0.1)
if "ear" in parts and who != "goblin":
    e = (parts["ear"].hi.P - fig.AT) / fig.H
    say("ear's top and bottom (0 is the eye line, the nose's foot is %.2f)" % H.M["nose_z"], [round(float(e[:, 2].max()), 3), round(float(e[:, 2].min()), 3)], "brow to the nose's foot", abs(e[:, 2].max() - 0.05) < 0.05 and abs(e[:, 2].min() - H.M["nose_z"]) < 0.05)
    prof = L[:, 1]
    say("ear's middle against the head's, in profile", round(float(e[:, 1].mean()) - float((prof[L[:, 2] > -0.2].min() + prof[L[:, 2] > -0.05].max()) / 2), 3), "behind: above 0", None)
# ---------------------------------------------------------------- hands
HD = fig.HANDS
J = hv.bones(HD)
ln = {n: float(sum(np.linalg.norm(J[n][0][k + 1] - J[n][0][k]) for k in range(3))) + float(HD["fat"][i][3]) for i, n in enumerate(hv.NAMES)}
hl = max(J["middle"][0][3][0] + HD["fat"][1][3], 0) * fig.HAND
unit = getattr(fig, "H", getattr(fig, "K", 1)) * tall
say("hand, wrist to the tip of the middle finger, in heads", round(float(hl) / unit, 2), "about 0.75", 0.62 <= hl / unit <= 0.85)
say("palm against the middle finger", round(float(J["middle"][0][0][0]) / ln["middle"], 2), "about 1", 0.85 <= J["middle"][0][0][0] / ln["middle"] <= 1.15)
say("fingers' lengths (index, middle, ring, little; palm = 1)", [round(ln[n], 2) for n in hv.NAMES], "middle, then ring and index, then little", ln["middle"] > max(ln["ring"], ln["index"]) and min(ln["ring"], ln["index"]) > ln["little"])
sg = [np.linalg.norm(J["middle"][0][k + 1] - J["middle"][0][k]) for k in range(3)]
say("a finger's three segments", [1.0, round(float(sg[1] / sg[0]), 2), round(float(sg[2] / sg[0]), 2)], "1 : 0.65 : 0.55", abs(sg[1] / sg[0] - 0.65) < 0.08 and abs(sg[2] / sg[0] - 0.55) < 0.08)
hp = parts["hand"].hi
hf = lambda P: s.least(hv.field(P, dict(HD, claw=False))).astype(np.float32)                       # noqa: E731
w = [float(b.reach(hf, np.array([[x, 0, -0.02]] * 2, np.float32), np.array([[0, 1, 0], [0, -1, 0]], np.float32), 0.9).sum()) for x in (-0.20, 0.80)]
say("wrist's width against the palm's", round(float(w[0] / w[1]), 2), "below 1", w[0] < w[1])
# ---------------------------------------------------------------- the game mesh
tot, folds, quads, trisn = 0, 0, 0, 0
for p in parts.values():
    lo = p.lo
    k = 1 if p.how == "one" else 2
    t3 = lo.Q[:, 3] == lo.Q[:, 2]
    quads += int((~t3).sum()) * k
    trisn += int(t3.sum()) * k
say("faces drawn: quads and triangles at poles", [quads, trisn], "quads, nearly all", trisn < quads * 0.08)
kd, rj = parts["head"].lo0.at["ring"][:, 0], parts["head"].lo0.at["ring"][:, 1]
say("closed loops round each eye, and round the mouth to where the lips meet", [int(len(np.unique(rj[kd == 1]))), int(len(np.unique(rj[(kd == 2) & (rj < 4)])))], "3 or more", len(np.unique(rj[kd == 1])) >= 3 and len(np.unique(rj[(kd == 2) & (rj < 4)])) >= 3)
import hand_v4 as hn  # noqa: E402
say("rings at a finger's joints", [sum(abs(a - j) < 0.25 for a in hn.ALONG) for j in (1, 2)], "3 each", all(sum(abs(a - j) < 0.25 for a in hn.ALONG) >= 3 for j in (1, 2)))
# where the outline of a limb is two parallel lines
d = np.load(os.path.join(fg.OUT, who + ".npz"))
g = {k.split("/")[0] for k in d.files if "/" in k}
stray = dup = 0
for q in g:
    P, T, W = d[q + "/P"], d[q + "/T"], d[q + "/W"]
    used = np.zeros(len(P), bool)
    used[T] = True
    stray += int((~used).sum())
    m = np.sort(np.unique(np.round(P * 2e4), axis=0, return_inverse=True)[1].ravel()[T], 1)
    dup += len(m) - len(np.unique(m, axis=0))
    assert (np.abs(W.sum(1) - 1) < 1e-4).all()
    tot += len(T)
say("points in no face; faces lying on another", [stray, dup], "0, 0", stray == 0 and dup == 0)
# ---------------------------------------------------------------- the file
path = os.path.join(ex.KIT, fig.FILE)
j, blob = gw.read(path)
src = os.path.join(ex.OUT, "source", fig.FILE)
have = os.path.exists(src)                                                                       # the table's five have no file of their own today
n3 = {m["name"]: sum(j["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"]) for m in j["meshes"]}
say("triangles in the file", dict(n3, all=sum(n3.values())), f"at most {BUDGET.get(who, 16000)}", sum(n3.values()) <= BUDGET.get(who, 16000))
j0, blob0 = gw.read(src) if have else (dict(meshes=[], skins=[dict(joints=[])], nodes=[], animations=[]), b"")
say("size of the file, KB, and of today's", [round(os.path.getsize(path) / 1024), round(os.path.getsize(src) / 1024) if have else 0])
say("draw calls (meshes), and today's", [len(j["meshes"]), len(j0["meshes"])])
say("bones, and today's", [len(j["skins"][0]["joints"]), len(j0["skins"][0]["joints"])])
nm = lambda q: [n["name"] for n in q["nodes"]]                                                    # noqa: E731
old_b = [n for n in j0["nodes"] if "mesh" not in n]
now = {n["name"]: n for n in j["nodes"]}
par = lambda q: {q["nodes"][c]["name"]: n["name"] for n in q["nodes"] for c in n.get("children", [])}      # noqa: E731
pa, pb = par(j), par(j0)
bad = [n["name"] for n in old_b if n["name"] not in now or any(n.get(k) != now[n["name"]].get(k) for k in ("translation", "rotation", "scale")) or pa.get(n["name"]) != pb.get(n["name"])]
say("bones of today's file changed in name, parent or rest", bad or 0, "0", not bad)


def posed(j, blob, a, frames):
    """Where every bone's head stands in every frame of a clip."""
    par = {c: i for i, n in enumerate(j["nodes"]) for c in n.get("children", [])}
    tr = {}
    for c in a["channels"]:
        sm = a["samplers"][c["sampler"]]
        t = ex.values(j, blob, sm["input"])[:, 0]
        v = ex.values(j, blob, sm["output"]).astype(np.float64)
        v = v / 32767 if v.shape[1] == 4 and np.abs(v).max() > 2 else v
        at = frames / 24
        v = v[np.clip(np.searchsorted(t, at + 1e-4, "right") - 1, 0, len(t) - 1)] if sm.get("interpolation") == "STEP" else np.stack([np.interp(at, t, v[:, k]) for k in range(v.shape[1])], 1)
        tr[c["target"]["node"], c["target"]["path"]] = v
    done = {}

    def world(i):
        if i not in done:
            n = j["nodes"][i]
            T, q, S = (tr.get((i, p), np.array(n.get(p, d), float)[None]) for p, d in (("translation", (0, 0, 0)), ("rotation", (0, 0, 0, 1)), ("scale", (1, 1, 1))))
            q = q / np.linalg.norm(q, axis=1, keepdims=True)
            x, y, z, w = q.T
            R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
            M = np.tile(np.eye(4), (len(frames), 1, 1))
            M[:, :3, :3] = R * S[:, None, :]
            M[:, :3, 3] = T
            done[i] = world(par[i]) @ M if i in par else M
        return done[i]
    return {j["nodes"][i]["name"]: world(i)[:, :3, 3] for i in j["skins"][0]["joints"]}


J = json.load(open(os.path.join(ex.OUT, "actions.json")))["figures"][who]["clips"]
clips = {a["name"]: a for a in j["animations"]}
long = {n: max(float(ex.values(j, blob, m["input"]).max()) for m in a["samplers"]) for n, a in clips.items()}
bad = sorted(set(clips) ^ set(J)) + [n for n in clips if abs(long[n] - J[n]["frames"] / 24) > 1e-4]
say("clips in the file; those that miss, or have another length than the list", [len(clips), bad or 0], "0", not bad)
far, again, miss = (0.0, ""), (0.0, ""), []
for a in j0["animations"]:
    n = a["name"]
    if n not in clips or abs(max(float(ex.values(j0, blob0, m["input"]).max()) for m in a["samplers"]) - long[n]) > 1e-3:
        miss.append(n)
        continue
    fr = np.arange(J[n]["frames"] + 1, dtype=float)
    A, B = posed(j0, blob0, a, fr), posed(j, blob, clips[n], fr)
    e = max((float(np.linalg.norm(A[k] - B[k], axis=1).max()), f"{n} {k}") for k in A)
    if "regrip" in J[n]["action"]:
        again = max(again, e)
    else:
        far = max(far, e)
if have:
    say("today's clips that miss or have another length", miss or 0, "0", not miss)
    say("furthest a joint stands from today's in any frame, metres (the clip builder eased fast turns)", [round(far[0], 4), far[1]])
    say("the same in the clips whose hands were set again", [round(again[0], 4), again[1]])
json.dump(R, open(os.path.join(fg.OUT, f"check_{who}.json"), "w"), indent=1)
