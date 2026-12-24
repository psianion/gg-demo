"""The work beside Blender: dense forms, then the paint of the light model's texture. Plain numpy, run with Blender's own
python.exe as a script (it opens nothing).

    python bake_v3.py dense goblin            out/v3/dense_goblin.npz       every piece, dense
    (light_v3.py in the open scene thins them, lays them out flat: out/v3/light_goblin.npz)
    python bake_v3.py paint goblin 2048       out/v3/paint_goblin.npz       texture, normals, weights
"""
import importlib
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hand_v3 as hv  # noqa: E402
import looks_v3 as lk  # noqa: E402
import sdf_v3 as s  # noqa: E402

OUT = os.path.join(HERE, "out", "v3")
F = np.float32


def folk():
    import folk_v3
    return folk_v3


def pieces(m):
    """name: (field, paint, lo, hi, cell, scale, place, axes)"""
    I = np.eye(3, dtype=F)
    out = {k: (*v, m.HEAD, m.HEAD_AT, I) for k, v in m.HEADS.items()}
    out.update({k: (*v, 1.0, s.A(0, 0, 0), I) for k, v in m.WORN.items()})
    H = lk.HANDS[m.NAME]
    f = lambda P: hv.field(P, H)                                                             # noqa: E731
    out["hand"] = (f, lambda P, N, L, g: getattr(m, "PAINT_HAND", lk.paint_hand)(P, N, f, m.NAME, L), *hv.REACH, 0.017, m.HAND, m.WRIST, getattr(m, "HAND_R", I))
    return out


def near_skin(d):
    """The shipped skin's weights for points in the rig's units: a soft mean of the nearest dozen."""
    co, W, names = d["co"], d["w"], [str(n) for n in d["names"]]

    def fn(P):
        out = np.zeros((len(P), W.shape[1]), F)
        for i in range(0, len(P), 400):
            q = P[i:i + 400]
            dd = ((q[:, None] - co[None]) ** 2).sum(-1)
            j = np.argpartition(dd, 14, 1)[:, :14]
            k = 1 / (np.take_along_axis(dd, j, 1) + 0.012 ** 2)
            out[i:i + 400] = (W[j] * k[..., None]).sum(1) / k.sum(1)[:, None]
        return {n: out[:, i] for i, n in enumerate(names) if out[:, i].max() > 1e-3}
    return fn


CORNERS = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [(1.7, 0, 0), (-1.7, 0, 0), (0, 1.7, 0), (0, -1.7, 0), (0, 0, 1.7), (0, 0, -1.7)], F) / F(1.7)


def softened(fn, r):
    """The same form averaged over a small ball: sharp lines between locks lose their teeth, and it thins cleanly."""
    def g(P):
        L = fn(P)
        main = "hair" if "hair" in L else "boot"
        out = {k: v for k, v in L.items() if k != main and k[0] != "_"}                      # a pin or a tie stays as sharp as it is
        out["all"] = (sum(fn(P + c * F(r))[main] for c in CORNERS) / F(len(CORNERS))).astype(F)
        return out
    return g


def whole(q, n):
    """Without the crumbs: loose bits of a few triangles beside a large form."""
    e, p = np.concatenate([q[:, [0, 1]], q[:, [1, 2]]]), np.arange(n)
    for _ in range(500):
        was = p.copy()
        m = np.minimum(p[e[:, 0]], p[e[:, 1]])
        np.minimum.at(p, e[:, 0], m)
        np.minimum.at(p, e[:, 1], m)
        p = p[p]
        if (p == was).all():
            break
    size = np.bincount(p[q[:, 0]], minlength=n)
    return q[size[p[q[:, 0]]] >= 0.002 * size.max()]


def dense(who, only=()):
    """All the pieces, or only those named (the rest kept from the last time)."""
    m = folk().find(who)
    p = os.path.join(OUT, f"dense_{who}.npz")
    out = dict(np.load(p)) if only else {}
    for k, (fn, _, lo, hi, h, sc, at, R) in pieces(m).items():
        if only and k not in only:
            continue
        r = getattr(m, "SOFTEN", {}).get(k)
        co, q, no = s.mesh(softened(fn, r) if r else fn, lo, hi, h)
        hid = m.unseen(k, co)
        q = whole(q[~hid[q].all(1)], len(co))
        used = np.zeros(len(co), bool)
        used[q] = True
        new = np.cumsum(used) - 1
        out[k + "/co"], out[k + "/q"] = (co[used] * F(sc) @ R + at).astype(F), new[q].astype(np.int32)
        print(k, used.sum(), "points", flush=True)
    np.savez(p, **out)


def onto(f, P, h):
    for _ in range(2):
        g = s.grad(f, P, h * 0.5)
        P = P - g * np.clip(s.parts(f, P) / np.maximum((g * g).sum(1), 0.3), -1.5 * h, 1.5 * h)[:, None]
    return P


def paint(who, size, looks=("",)):
    m = folk().find(who)
    L = np.load(os.path.join(OUT, f"light_{who}.npz"))
    near = near_skin(np.load(os.path.join(OUT, f"skin_{who}.npz"))) if os.path.exists(os.path.join(OUT, f"skin_{who}.npz")) else None
    img = {l: np.zeros((size, size, 3), F) for l in looks}
    have = np.zeros((size, size), bool)
    out = {}
    for k, (fn, pf, lo, hi, h, sc, at, R) in pieces(m).items():
        t0 = time.time()
        co = (L[k + "/co"] - at) @ R.T / F(sc)
        tri, uv = L[k + "/tri"], L[k + "/uv"]
        f = s.solid(fn)
        # ---- normals, a corner at a time, looked up a little inside the triangle so that creases stay creases
        c = co[tri]
        mid = c.mean(1, keepdims=True)
        q = (c + (mid - c) * 0.12).reshape(-1, 3)
        g = s.grad(f, q, h * 0.8)
        q = q - g * np.clip(s.parts(f, q) / np.maximum((g * g).sum(1), 0.3), -2 * h, 2 * h)[:, None]
        n = s.unit(s.grad(f, q, h * 0.8)).reshape(-1, 3, 3)
        flat = s.unit(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]))
        bad = (n * flat[:, None]).sum(-1) < 0.05
        n = np.where(bad[..., None], flat[:, None], n)
        acc = np.zeros((len(co), 3), F)
        np.add.at(acc, tri.ravel(), n.reshape(-1, 3))
        acc = s.unit(acc)[tri]
        n = np.where(((n * acc).sum(-1) > 0.80)[..., None], acc, n)                              # one normal where the form is round
        out[k + "/no"] = (n @ R).astype(F)
        # ---- weights
        W = hv.weights(co, lk.HANDS[m.NAME]) if k == "hand" else None
        if k == "hand":
            names, w = W
            x = co[:, 0]
            a, b = s.step(-0.32, -0.12, x), s.step(0.05, 0.28, x)
            d = {"lowerarm.l": 1 - a, "wrist.l": a * (1 - b)}
            for i, nm in enumerate(names):
                d["hand.l" if nm == "hand" else nm + ".l"] = w[:, i] * (b if nm == "hand" else 1) * a
            t = sum(d.values())
            d = {i: v / t for i, v in d.items()}
        else:
            d = m.weights(k, co, near)
        out[k + "/wn"] = np.array(list(d))
        out[k + "/w"] = np.stack([np.broadcast_to(v, (len(co),)) for v in d.values()], 1).astype(F)
        # ---- texture
        y, x, t, b = s.texels(uv, size)
        P = (co[tri[t]] * b[..., None]).sum(1).astype(F)
        near_, face_ = P, flat[t]
        P = onto(f, P, h)
        N = s.unit(s.grad(f, P, h * 0.4))
        for far in (0.8, 1.6, 2.6):                              # a thin form (a lip): a texel must not land on its other side
            wrong = np.flatnonzero((N * face_).sum(1) < 0.25)
            if not len(wrong):
                break
            P[wrong] = onto(f, near_[wrong] + face_[wrong] * F(far * h), h)
            N[wrong] = s.unit(s.grad(f, P[wrong], h * 0.4))
        fields = s.parts(fn, P)
        for l in looks:
            m.HOOD = l or "hood"
            if l and k not in ("hood", "mantle"):
                img[l][y, x] = img[looks[0]][y, x]
                continue
            img[l][y, x] = np.clip(pf(P, N, fields, f), 0, 1)
        have[y, x] = True
        print(k, len(co), "points", len(tri), "tris", len(y), "texels %.1f s" % (time.time() - t0), flush=True)
    for l in looks:
        a, _ = s.spread(img[l], have, 8)
        a = a.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))
        hv2 = have.reshape(size // 2, 2, size // 2, 2).any((1, 3))
        a, _ = s.spread(a, hv2, 6)
        out["tex" + ("_" + l if l else "")] = a.astype(F)
    np.savez(os.path.join(OUT, f"paint_{who}.npz"), **out)
    print("used", have.mean())


if __name__ == "__main__":
    t = time.time()
    if sys.argv[1] == "dense":
        dense(sys.argv[2], sys.argv[3:])
    else:
        paint(sys.argv[2], int(sys.argv[3]), tuple(x if x != "-" else "" for x in sys.argv[4:]) or ("",))
    print("%.0f s" % (time.time() - t))
