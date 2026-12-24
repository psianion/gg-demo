"""Puts a figure together: every piece at both densities, one layout, the bake, the paint, the weights, and the mesh
the page gets. Runs on numpy alone (Blender's own Python, outside the open session, so nothing here can touch it).

    python figure_v4.py bard [size] [draft]        writes out/v4/<who>.npz and the three pictures
"""
import importlib
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_v4 as bk  # noqa: E402
import base_v4 as b  # noqa: E402
import cloth_v4 as cl  # noqa: E402
import head_v4 as hd  # noqa: E402
import sdf_v3 as s  # noqa: E402

F = np.float32
OUT = os.path.join(HERE, "out", "v4")


class Part:
    pass


def whole_sides(p):
    """Both halves of a piece as one mesh; the first half of the faces are the ones drawn."""
    f = b.flip(p)
    r = b.join([p, f])
    k = r.P.copy()
    mid = np.abs(k[:, 0]) < 2e-4
    r.P[mid, 0] = 0
    k[mid, 0] = 0
    side = np.concatenate([np.ones(len(p.P)), -np.ones(len(p.P))]).astype(F)
    r.at["side"] = np.where(mid, 0, side).astype(F)
    if hasattr(p, "L"):
        r.L = np.concatenate([p.L, p.L * np.array((-1, 1, 1), F)])
    return b.weld(r, 1e-6, np.hstack([k, np.where(mid, 0, side)[:, None]]))


def build(fig, log=print):
    """Every piece: the game mesh, and the high one it was cut from."""
    out = []
    for name, (make, how, lv, *opt) in fig.PARTS.items():
        t = time.time()
        opt = opt[0] if opt else {}
        p, put = make()
        base = opt.get("game", 0)                                                              # how often the drawn net is cut for the game mesh
        drawn = p
        for _ in range(base):
            p = b.finer(p)
        n0 = len(p.O)
        h = p
        for _ in range(lv):
            h = b.finer(h)
        h = cl.outward(put(h))
        seams = p.seams
        lo = p.copy()
        lo.P = calm(h, opt.get("calm", 0))[:n0].copy()
        lo.at = {k: v[:n0] for k, v in h.at.items()}
        if hasattr(h, "L"):
            lo.L = h.L[:n0]
        if float((b.normals(lo.P, lo.Q) * b.normals(h.P, h.Q)[:n0]).sum(1).mean()) < 0:             # the high one was turned to face out
            lo = b.turned(lo)
            h.flip = True                                                                        # the finer mesh was numbered from the other side
        lo0 = lo
        if base:                                                                                # the layout is made on the net as drawn, and cut with it
            n = len(drawn.O)
            lo0 = drawn.copy()
            lo0.P, lo0.at = lo.P[:n].copy(), {k: v[:n] for k, v in lo.at.items()}
            if hasattr(h, "L"):
                lo0.L = h.L[:n]
            if getattr(h, "flip", False):
                lo0 = b.turned(lo0)
        q = Part()
        q.lo0, q.game = lo0, base
        q.name, q.how, q.opt, q.lo, q.hi, q.lv, q.seams = name, how, opt, lo, h, lv, seams
        q.w = opt.get("dense", 1.0)
        out.append(q)
        log(f"{name:8s} game {len(b.tris(lo.Q)) * (1 if how == 'one' else 2):5d}  high {len(h.P):6d}  {time.time() - t:.1f}s")
    return out


def calm(h, n):
    """The high model's points with the small folds evened out, for the game mesh to follow; open edges stay."""
    if not n:
        return h.P
    e, inv = b.edges(h.Q)
    cnt = np.bincount(inv[inv >= 0].ravel(), minlength=len(e))
    fast = np.zeros(len(h.P), bool)
    fast[e[(cnt == 1) & (e[:, 0] != e[:, 1])].ravel()] = True
    e = e[e[:, 0] != e[:, 1]]
    a, c = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    m = np.bincount(a, minlength=len(h.P)).clip(1)[:, None]
    P = h.P.astype(np.float64)
    for i in range(n * 2):                                                                       # in and out again, so nothing shrinks
        q = np.stack([np.bincount(a, P[c, k], len(P)) for k in range(3)], 1) / m
        P = np.where(fast[:, None], P, P + (0.6 if i % 2 == 0 else -0.61) * (q - P)) if n > 40 else np.where(fast[:, None], P, P + 0.5 * (q - P))
    return P.astype(F)


def midline(q, P, N):
    """On the line where a piece meets its mirror image nothing leans to either side."""
    if q.how == "whole":
        m = np.abs(P[:, 0]) < 2e-4
        N[m, 0] = 0
        N[m] = s.unit(N[m])
    return N


def corners(lo_uv, Q0, lv, flip=False):
    """The layout of a finer mesh from the game mesh's: cut the same way, so point for point the high model's."""
    p = b.Piece("x", np.zeros((int(Q0.max()) + 1, 3)), np.zeros((int(Q0.max()) + 1, 3)), Q0, lo_uv)
    if flip:
        b.turned(p)
    for _ in range(lv):
        p = b.finer(p)
    return b.turned(p) if flip else p


def lay_out(parts, fig, size, log=print):
    """Unwraps and packs. A 'whole' piece has a place of its own for each side; a 'mirror' piece shares one."""
    isl, who = [], []
    for k, q in enumerate(parts):
        share = q.opt.get("strips")
        if share:                                                                               # locks: a few strips for all of them
            w, l = q.opt["strip"]
            t = np.array([[[0, 0], [w, 0], [w, l]], [[0, 0], [w, l], [0, l]]], F) * q.w
            for i in range(share):
                isl.append(t), who.append((k, "strip", i))
            continue
        lo = q.lo0
        if hasattr(fig, "cut"):
            lo.seams = set(lo.seams) | fig.cut(q.name, lo)
        w = fig.density(q.name, lo) if hasattr(fig, "density") else None
        if q.opt.get("full"):                                                                    # both halves laid out as one: no seam down the middle
            m = lo.copy()
            m.at["dw"] = w
            m.seams = lo.seams
            m = whole_sides(m)
            n = len(lo.Q)
            st = np.stack([fig.spread(q.name, lo) * np.array((x, 1), F) for x in (1, -1)])          # opened out like a map to begin with
            a, c = st[0][lo.Q], st[1][lo.Q][:, ::-1].copy()
            tri = lo.Q[:, 3] == lo.Q[:, 2]
            c[tri] = st[1][lo.Q[tri]][:, (1, 0, 2, 2)]
            uv2, own = bk.unwrap(m, w=m.at["dw"], start=np.concatenate([a, c]))
            log(f"{q.name}: folded triangles in the layout {bk.folded(uv2, m.Q)}")
            tri = lo.Q[:, 3] == lo.Q[:, 2]
            back = uv2[n:][:, ::-1].copy()
            back[tri] = uv2[n:][tri][:, (1, 0, 2, 2)]
            q.sideuv, q.sideown = (uv2[:n], back), (own[:n], own[n:])
            for c in np.unique(own):
                t = np.concatenate([b.tris(lo.Q[o == c], u[o == c])[1] for u, o in zip(q.sideuv, q.sideown)]) * q.w
                isl.append(t.astype(F)), who.append((k, "full", c))
            continue
        uv, own = bk.unwrap(lo, q.opt.get("hard", False), w)
        if not q.opt.get("hard") and bk.folded(uv, lo.Q):
            log(f"{q.name}: folded triangles in the layout {bk.folded(uv, lo.Q)}")
        q.uv0 = uv
        q.own = own
        sides = (0, 1) if q.how == "whole" else (0,)
        for sd in sides:
            for c in np.unique(own):
                f = np.flatnonzero(own == c)
                t = b.tris(lo.Q[f], uv[f])[1] * q.w
                if sd:
                    t = t * np.array((-1, 1))
                isl.append(t.astype(F)), who.append((k, sd, c))
    g, put = bk.pack(isl, size)
    used = sum(b.area2(t).sum() / 2 for t in put)
    log(f"layout: {len(isl)} islands, {used * 100:.0f}% used, {g * size:.0f} texels a unit at density 1")
    for q in parts:
        if q.opt.get("strips"):
            q.strip = {}
        else:
            q.uv = {sd: np.zeros((len(q.lo0.Q), 4, 2), F) for sd in ((0, 1) if q.how == "whole" else (0,))}
    for t, (k, sd, c) in zip(put, who):
        q = parts[k]
        if sd == "strip":
            q.strip[c] = t                                                                    # corners: (0,0) (w,0) (w,l) / (0,0) (w,l) (0,l)
            continue
        for side in ((0, 1) if sd == "full" else (sd,)):
            f = np.flatnonzero((q.sideown[side] if sd == "full" else q.own) == c)
            Q = q.lo0.Q[f]
            tri = Q[:, 3] == Q[:, 2]
            u = np.zeros((len(f), 4, 2), F)
            n = len(f)
            u[:, 0], u[:, 1], u[:, 2] = t[:n, 0], t[:n, 1], t[:n, 2]
            u[~tri, 3] = t[n:n + (~tri).sum(), 2]
            u[tri, 3] = u[tri, 2]
            q.uv[side][f] = u
            t = t[n + (~tri).sum():]
    for q in parts:
        if q.game and not q.opt.get("strips"):
            for sd in q.uv:
                x = corners(q.uv[sd], q.lo0.Q, q.game, getattr(q.hi, "flip", False))
                assert (x.Q == q.lo.Q).all(), q.name
                q.uv[sd] = x.uv
    return g


def strip_uv(q, p):
    """A lock's place on its strip."""
    kd, u, v = np.round(p.at["kind"]).astype(int), p.at["u"], p.at["v"]
    uv = np.zeros((len(u), 2), F)
    for i, t in q.strip.items():
        k = kd == i
        o, ax, ay = t[0, 0], t[0, 1] - t[0, 0], t[1, 2] - t[1, 0]
        m = 0.02
        uv[k] = o + ax * (m + (1 - 2 * m) * v[k][:, None]) + ay * (m + (1 - 2 * m) * u[k][:, None])
    return uv


def bake(parts, fig, size, log=print):
    """Texel buffers for the whole figure at the working size."""
    B = dict(P=np.zeros((size, size, 3), F), N=np.zeros((size, size, 3), F), nm=np.zeros((size, size, 3), F), rgb=np.zeros((size, size, 3), F), rm=np.zeros((size, size, 2), F))
    own = np.zeros((size, size), bool)
    cloud = []
    for q in parts:
        q.hn = midline(q, q.hi.P, b.normals(q.hi.P, q.hi.Q))
        c = q.hi.P
        if q.opt.get("sees", True):
            cloud.append(c)
            if q.how != "one":
                cloud.append(c * np.array((-1, 1, 1), F))
    cloud = np.concatenate(cloud)
    log(f"high model: {len(cloud)} points")
    for q in parts:
        t0 = time.time()
        h, lo = q.hi, q.lo
        ln = midline(q, lo.P, b.normals(lo.P, lo.Q))
        bend = bk.bends(h.P, h.Q, q.hn)
        ao = bk.openness(h.P + q.hn * 0.002, q.hn, cloud, None, None, 72, up=0.25)
        q.ao = ao
        attr = {k: v for k, v in h.at.items() if v.ndim == 1}
        attr.update(ao=ao, b0=bend[:, 0], b1=bend[:, 1], b2=bend[:, 2])
        if hasattr(h, "L"):
            for i in range(3):
                attr[f"L{i}"] = h.L[:, i]
        names = list(attr)
        V = np.concatenate([h.P, q.hn, np.stack([attr[k] for k in names], 1)], 1).astype(F)
        strips = q.opt.get("strips")
        for sd in ((0, 1) if q.how == "whole" else (0,)):
            m = np.array((-1, 1, 1), F) if sd else np.ones(3, F)
            if strips:                                                                          # only the first lock of each kind is written down
                keep, seen = np.zeros(len(h.Q), bool), {}
                lk, kd = np.round(h.at["lock"]).astype(int), np.round(h.at["kind"]).astype(int)
                for n in range(lk.max() + 1):
                    i = np.flatnonzero(lk == n)[0]
                    seen.setdefault(int(kd[i]), []).append(n)
                pick = [v[len(v) // 2] for v in seen.values()]
                keep = np.isin(lk[h.Q[:, 0]], pick)
                hq, huv = h.Q[keep], strip_uv(q, h)[h.Q[keep]]
                lkl = np.round(lo.at["lock"]).astype(int)
                kl = np.isin(lkl[lo.Q[:, 0]], pick)
                lq, luv = lo.Q[kl], strip_uv(q, lo)[lo.Q[kl]]
            else:
                x = corners(q.uv[sd], lo.Q, q.lv, getattr(h, "flip", False))
                hq, huv = x.Q, x.uv
                lq, luv = lo.Q, q.uv[sd]
            T, U = b.tris(hq, huv)
            y, xx, t, w = b.texels(U, size, 0.001)
            vv = (V[T[t]] * w[:, :, None]).sum(1)
            # the game mesh's own normal and layout slopes at the same texels
            Tl, Ul = b.tris(lq, luv)
            idx = np.full((size, size), -1, np.int32)
            wl = np.zeros((size, size, 3), F)
            for grow in (0.35, 0.0):
                yl, xl, tl, w2 = b.texels(Ul, size, grow)
                idx[yl, xl] = tl
                wl[yl, xl] = w2
            k = idx[y, xx]
            ok = k >= 0
            y, xx, vv, k = y[ok], xx[ok], vv[ok], k[ok]
            W = wl[y, xx]
            nl = s.unit((ln[Tl[k]] * W[:, :, None]).sum(1))
            e1, e2 = lo.P[Tl[:, 1]] - lo.P[Tl[:, 0]], lo.P[Tl[:, 2]] - lo.P[Tl[:, 0]]
            d1, d2 = Ul[:, 1] - Ul[:, 0], Ul[:, 2] - Ul[:, 0]
            if sd:                                                                              # the other half is this one seen in a mirror
                e1, e2, nl2 = e1 * m, e2 * m, nl * m
            else:
                nl2 = nl
            a, c = np.cross(e2[k], nl2), np.cross(nl2, e1[k])
            hand = np.where((np.cross(e1, e2)[k] * nl2).sum(1) < 0, -1, 1)[:, None]               # a half seen in the mirror runs the other way round
            Tt = (a * d1[k][:, 0:1] + c * d2[k][:, 0:1]) * hand
            Bt = (a * d1[k][:, 1:2] + c * d2[k][:, 1:2]) * hand
            sc = 1 / np.sqrt(np.maximum(np.maximum((Tt * Tt).sum(1), (Bt * Bt).sum(1)), 1e-20))[:, None]
            M = np.stack([Tt * sc, Bt * sc, nl2], 2).astype(np.float64)
            hn = s.unit(vv[:, 3:6]) * m
            det = np.abs(np.linalg.det(M)) > 1e-5
            n3 = np.zeros((len(hn), 3))
            n3[~det] = (0, 0, 1)
            n3[det] = np.linalg.solve(M[det], hn[det][:, :, None])[:, :, 0]
            n3[n3[:, 2] < 0.08, 2] = 0.08
            fn = np.cross(e1, e2)[k] * hand                                                      # a face of the game mesh that lies folded cannot tell the light anything: flat there
            fold = s.step(0.80, 0.55, (s.unit(fn) * hn).sum(1))[:, None]
            n3 = n3 + (np.array((0, 0, 1.0)) - n3) * fold
            n3 = n3 / np.linalg.norm(n3, axis=1, keepdims=True)
            at = {n: vv[:, 6 + i] for i, n in enumerate(names)}
            at["sd"] = np.full(len(vv), -1 if sd else 1, F)
            P = vv[:, :3] * m
            rgb, rough, metal, bump = fig.paint(q.name, P, hn, at)
            B["nm"][y, xx] = n3 if bump is None else s.unit(n3 + np.hstack([bump, np.zeros((len(bump), 1))]))
            B["rgb"][y, xx], B["rm"][y, xx, 0], B["rm"][y, xx, 1] = rgb, rough, metal
            own[y, xx] = True
        log(f"baked {q.name:8s} {time.time() - t0:.1f}s")
    return B, own


def png(path, a, q=None):
    """Rows from the bottom, 0 to 1."""
    x = (np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = x.shape[:2]
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-"]
    args += ["-q:v", str(q), "-pix_fmt", "yuvj444p" if q <= 3 else "yuvj420p"] if q else []
    subprocess.run(args + [path], input=x.tobytes(), check=True)


def game(parts, fig):
    """The mesh the page gets: every piece, both sides, with its layout, weights and the colour that tells locks apart."""
    out = {}
    for q in parts:
        lo = q.lo
        nl = b.normals(lo.P, lo.Q)
        wt = fig.weights(q.name, lo.P, lo)
        for sd in ((0, 1) if q.how != "one" else (0,)):
            m = np.array((-1, 1, 1), F) if sd else np.ones(3, F)
            Q = lo.Q
            if q.opt.get("strips"):
                uv = strip_uv(q, lo)[Q]
            else:
                uv = q.uv[sd if q.how == "whole" else 0]
            T, U = b.tris(Q, uv)
            if sd:
                T, U = T[:, ::-1], U[:, ::-1]
            P, N = lo.P * m, nl * m
            if q.how == "whole":                                                                # the two halves share a normal along the middle
                mid = np.abs(P[:, 0]) < 2e-4
                N[mid, 0] = 0
                P[mid, 0] = 0
                N = s.unit(N)
            col = fig.tint(q.name, lo, q.ao[:len(lo.P)]) if hasattr(fig, "tint") else None
            col = np.ones((len(P), 3), F) if col is None else col
            swap = lambda n: n[:-2] + (".r" if n.endswith(".l") else ".l") if sd and n[-2:] in (".l", ".r") else n             # noqa: E731,B023
            W = {}
            for n, v in wt.items():
                W[swap(n)] = np.asarray(v, F)
            grp = q.opt.get("group", "skin")
            out.setdefault(grp, []).append((q.name, P.astype(F), N.astype(F), T, U.astype(F), W, col))
    return out


def merge(items, bones):
    """One mesh: corners that agree in every way are one point; at most four bones a point."""
    P, N, U, J, W, C, T = [], [], [], [], [], [], []
    n = 0
    for _, p, nn, t, uv, w, c in items:
        k = np.stack([w.get(x, np.zeros(len(p), F)) for x in bones], 1)
        miss = set(w) - set(bones)
        assert not miss, miss
        o = np.argsort(-k, 1)[:, :4]
        v = np.take_along_axis(k, o, 1)
        assert (v.sum(1) > 0.5).all(), "a point with no bone"
        v = v / v.sum(1, keepdims=True)
        f = t.ravel()
        P.append(p[f]), N.append(nn[f]), U.append(uv.reshape(-1, 2)), J.append(o[f]), W.append(v[f]), C.append(c[f])
        T.append(np.arange(len(f)).reshape(-1, 3) + n)
        n += len(f)
    P, N, U, J, W, C, T = (np.concatenate(x) for x in (P, N, U, J, W, C, T))
    key = np.hstack([np.round(P * 2e4), np.round(N * 200), np.round(U * 16384), J, np.round(W * 255), np.round(C * 255)]).astype(np.int64)
    _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    T = inv.ravel()[T.ravel()].reshape(-1, 3)
    P, N, U, J, W, C = P[i], N[i], U[i], J[i], W[i], C[i]
    a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]) & (np.linalg.norm(a, axis=1) > 1e-9)
    q = np.unique(np.round(P * 2e4), axis=0, return_inverse=True)[1].ravel()[T]                 # by place alone, as the check counts
    ok &= (q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])
    T, q = T[ok], np.sort(q[ok], 1)
    T = T[np.sort(np.unique(q, axis=0, return_index=True)[1])]                                  # one face to a place
    use, inv = np.unique(T, return_inverse=True)                                                # a point no face is left on goes too
    return dict(P=P[use], N=N[use], U=U[use], J=J[use], W=W[use], C=C[use], T=inv.reshape(-1, 3))


def main():
    who = sys.argv[1]
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    draft = len(sys.argv) > 3
    fig = importlib.import_module(who + "_v4")
    t = time.time()
    parts = build(fig)
    lay_out(parts, fig, size)
    k = 1 if draft else 2
    B, own = bake(parts, fig, size * k)
    for n in ("rgb", "nm", "rm"):
        x = b.bleed(B[n], own, 10 * k)
        if n == "nm":
            x[~own & (np.abs(x).sum(-1) < 1e-6)] = (0, 0, 1)
        B[n] = b.halve(x, k) if k > 1 else x
    nm = s.unit(B["nm"])
    png(os.path.join(OUT, who + "_color.jpg"), B["rgb"], 3)
    png(os.path.join(OUT, who + "_normal.jpg"), nm * 0.5 + 0.5, 2)
    rm = np.stack([np.ones(B["rm"].shape[:2], F), B["rm"][..., 0], B["rm"][..., 1]], -1)
    png(os.path.join(OUT, who + "_orm.jpg"), b.halve(rm, 2), 3)
    g = game(parts, fig)
    data, tot = {}, 0
    for grp, items in g.items():
        m = merge(items, fig.BONES)
        tot += len(m["T"])
        for a, v in m.items():
            data[f"{grp}/{a}"] = v
        print(grp, "points", len(m["P"]), "triangles", len(m["T"]))
    np.savez(os.path.join(OUT, who + ".npz"), bones=np.array(fig.BONES), **data)
    print("triangles", tot, f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
