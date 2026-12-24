"""What lies under every texel of a skeleton's picture, and the paint on it: chalky bone, warm where the light falls and
grey-brown in the hollows, stained at the joints; and iron, leather, rope, sackcloth."""
import numpy as np

import skel_net_v4 as k
from skel_form_v4 import EA, EB, ERU, ERV, EYE, HINGE, SQ, _w
from skel_net_v4 import A, F, noise, spots, step, unit


def hexed(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def mix(a, b, t):
    t = np.asarray(t, F)
    return a + (b - a) * (t[:, None] if t.ndim == 1 else t)


def layout(b, size=1024):
    """Everything on one square: faces first, what is hidden last."""
    w = {}
    for i in np.unique(b.isl):
        f = np.flatnonzero(b.isl == i)[0]
        p = b.parts[b.of[f]]
        g = p.dense
        if p.stuff in ("cloth", "feather") and p.f is None:
            s = p.more["side"][f - np.flatnonzero(b.of == b.of[f])[0]]
            g *= (1.0, 0.62, 0.7)[s]
        if p.name == "skull" and i == b.isl[np.flatnonzero(b.of == b.of[f])[0]] + 1:
            g *= 0.8                                                                                   # the back of the head
        w[i] = g
    return k.pack(b.uv, b.isl, w, size)


def under(b, uv, size):
    """For every texel: its row and column, its part, where the form is there, which way it faces, how it bends (small and
    broad), and the normal as the picture must say it."""
    uv3 = uv[b.face[:, None], b.corner]
    y, x, t, w = k.texels(uv3, size)
    T = b.T
    p = (b.P[T[t]] * w[:, :, None]).sum(1).astype(F)
    n = unit((b.N[T[t]] * w[:, :, None]).sum(1))
    who = b.of[b.face[t]]
    H, N, C = p.copy(), n.copy(), np.zeros((len(p), 2), F)
    first = {i: np.flatnonzero(b.of == i)[0] for i in range(len(b.parts))}
    miss = 0
    for i, q in enumerate(b.parts):
        m = np.flatnonzero(who == i)
        if not len(m):
            continue
        a, d = p[m], n[m]
        if q.f is None:
            fc = b.face[t[m]] - first[i]
            par = (q.more["par"][fc[:, None], b.corner[t[m]]] * w[m][:, :, None]).sum(1).astype(F)
            side = q.more["side"][fc]
            H[m], N[m] = q.more["face"](par, side)
            continue
        g = q.cage
        lo, hi = np.full(len(m), -1.6 * g, F), np.full(len(m), g, F)                                 # from outside in
        ts = np.linspace(g, -1.6 * g, 27).astype(F)
        found = np.zeros(len(m), bool)
        for j, s in enumerate(ts):
            r = np.flatnonzero(~found)
            if not len(r):
                break
            inn = k.ask(q.f, a[r] + d[r] * s) <= 0
            z = r[inn]
            lo[z], hi[z] = s, ts[max(j - 1, 0)]
            found[z] = True
        for _ in range(7):
            c = (lo + hi) / 2
            inn = k.ask(q.f, a + d * c[:, None]) <= 0
            lo, hi = np.where(inn, c, lo), np.where(inn, hi, c)
        h = a + d * lo[:, None]
        if (~found).any():                                                                            # nothing straight below: the nearest place instead
            z = np.flatnonzero(~found)
            miss += len(z)
            s = a[z]
            for _ in range(5):
                v = k.grad(q.f, s, 0.003)
                s = s - v * np.clip(k.ask(q.f, s), -0.02, 0.02)[:, None] / np.maximum((v * v).sum(1), 0.3)[:, None]
            h[z] = s
        H[m] = h
        N[m] = unit(k.grad(q.f, h, q.e))
        e0 = k.ask(q.f, h)
        for j, e in enumerate((0.0045, 0.013)):
            s = 0
            for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                s = s + k.ask(q.f, h + A(*v) * F(e))
            C[m, j] = (s / 6 - e0) / e
    way = [v[t] for v in k.ways(b.P, T, uv3)]
    M = k.written(N, n, way)
    return dict(y=y, x=x, who=who, P=H, N=N, C=C, M=M, size=size, miss=miss / len(p))


def bone(P, N, C, ao, q, K, joints):
    ivory, warm, cool, deep, stain = (hexed(h) for h in ("#f2e9d3", "#dbccaa", "#92826a", "#40342b", "#8f6234"))
    m = noise(P, 9, K["seed"]) * 0.65 + noise(P, 27, K["seed"] + 1) * 0.35
    c = mix(warm, ivory, step(0.30, 0.68, m))
    c = mix(c, c * hexed("#e6d9c0") / hexed("#f6efdc"), 0.55 * step(0.5, 0.75, noise(P, 15, K["seed"] + 4)))       # weathering in patches
    near = np.zeros(len(P), F)
    for j in joints:
        r = j[3] if len(j) > 3 else 0.03
        near = np.maximum(near, 1 - step(r * 0.45, r * 1.45, k.norm(P - A(*j[:3]))))
    c = mix(c, stain, 0.46 * near * (0.45 + 0.75 * noise(P, 48, K["seed"] + 2)))
    c = mix(c, cool, 0.88 * step(0.80, 0.34, ao))                                                      # the hollows go cool and grey-brown
    c = mix(c, deep, 0.92 * step(0.42, 0.08, ao))
    dip, top = np.clip(-C[:, 0] * 2.2, 0, 1), np.clip(C[:, 0] * 2.0 - 0.10, 0, 1)
    c = mix(c, mix(cool, stain, 0.45) * 0.72, 0.80 * dip)                                               # cracks, seams and pits
    c = mix(c, hexed("#fbf3de"), 0.55 * top * step(0.25, 0.6, ao))                                      # worn edges
    c = mix(c, hexed("#fbf3de"), 0.18 * np.clip(C[:, 1] * 2.2, 0, 1))
    c = mix(c, cool, 0.35 * np.clip(-C[:, 1] * 2.5, 0, 1))
    c = c * (1 + 0.05 * N[:, 2:3])
    dirt = step(0.17, 0.02, P[:, 2] + 0.05 * (noise(P, 30, 5) - 0.5))                                   # he has been in the ground
    c = mix(c, hexed("#6a5138"), 0.55 * dirt * (0.4 + 0.6 * noise(P, 55, 6)))
    r = 0.88 - 0.20 * top - 0.06 * step(0.55, 0.8, m) + 0.05 * dip
    return c, r


def paint(b, u, ao, K):
    n = len(u["y"])
    col, rough, metal = np.zeros((n, 3), F), np.full(n, 0.85, F), np.zeros(n, F)
    S = A(*K["head"])
    for i, q in enumerate(b.parts):
        m = np.flatnonzero(u["who"] == i)
        if not len(m):
            continue
        P, N, C, a = u["P"][m], u["N"][m], u["C"][m], ao[m]
        up, dn = np.clip(C[:, 0] * 2, 0, 1), np.clip(-C[:, 0] * 2.2, 0, 1)
        base = hexed(q.more["colour"]) if q.more.get("colour") else None
        if q.stuff in ("bone", "tooth"):
            c, r = bone(P, N, C, a, q, K, q.joints)
            L = q.more.get("line")
            if q.more.get("gristle"):                                                                 # dried gristle, darker and yellower than the bone
                M = P * A(-1, 1, 1) if q.more.get("mirror") else P
                g = step(q.more["gristle"] - 0.012, q.more["gristle"] + 0.012, L.near(M))
                d = mix(hexed("#a98a5c"), hexed("#8a6c45"), noise(P, 60, 3)) * (0.55 + 0.45 * step(0.1, 0.6, a))[:, None]
                c, r = mix(c, d, 0.75 * g), r - 0.18 * g
            if q.more.get("broken"):                                                                  # raw at the break
                e, rr = q.more["broken"]
                g = step(rr, rr * 0.45, k.norm(P - A(*e)))
                c = mix(c, mix(hexed("#7a4a34"), hexed("#e8d3a6"), step(0.35, 0.65, noise(P, 150, 4))), 0.75 * g)
            if q.name == "skull":
                Q = (P - A(*HINGE)) / S + A(*HINGE)
                Q = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1)
                v = Q - EYE
                h = -(v @ _w.astype(F))
                rr = (np.abs(v @ ERU / EA) ** SQ + np.abs(v @ ERV / EB) ** SQ) ** (1 / SQ)
                g = step(0.004, 0.050, h) * step(1.02, 0.95, rr) * (h < 0.16)
                c = mix(c, hexed("#17110f"), 0.94 * g)
                o = np.array([(0.0, 1.539), (0.023, 1.505), (0.043, 1.462), (0.030, 1.437), (0.0, 1.444), (-0.030, 1.437), (-0.043, 1.462), (-0.023, 1.505)])[::-1]
                z = step(0.003, -0.004, k.poly(Q[:, 0], Q[:, 2], o)) * np.maximum(step(0.0055, 0.0095, Q[:, 0]), step(-0.312, -0.300, Q[:, 1])) * step(-0.12, -0.16, Q[:, 1])
                c = mix(c, hexed("#1b1310"), 0.9 * z)
                r = mix(r[:, None], np.ones(1, F), np.maximum(g, z))[:, 0]
                hole = K["skull"].get("hole")
                if hole:
                    Q = (P - A(*HINGE)) / S + A(*HINGE)
                    cc, rr = A(*hole[0]), hole[1]
                    d = k.norm((Q - cc) - ((Q - cc) @ unit(cc - A(0, 0.045, 1.668)))[:, None] * unit(cc - A(0, 0.045, 1.668)))
                    deep = k.norm((Q - A(0, 0.05, 1.668)) / A(0.258, 0.30, 0.262))
                    g = step(rr * 1.25, rr * 0.9, d) * step(0.985, 0.93, deep) * (Q[:, 2] > 1.7)
                    c = mix(c, hexed("#1c1411"), 0.92 * g)
            if q.stuff == "tooth":
                g = step(0.012, -0.016, (P[:, 2] - q.net.P[:, 2].mean()) * (1 if q.name.startswith("teeth_up") else -1))
                c = mix(mix(c, hexed("#a5793f"), 0.45), hexed("#eddfb8"), 0.25 + 0.60 * g) * (0.50 + 0.50 * step(0.05, 0.55, a))[:, None]
                r = np.full(len(P), 0.42, F)
        elif q.stuff == "iron":
            rust = step(0.52, 0.70, noise(P, 13, 7) * 0.6 + noise(P, 36, 8) * 0.4 + 0.18 * dn + 0.16 * step(0.6, 0.25, a) - 0.10 * up)
            c = base * (0.72 + 0.5 * noise(P, 21, 2))[:, None]
            c = mix(c, hexed("#c3c4c0"), 0.70 * up)
            c = mix(c, base * 0.42, 0.75 * dn)
            c = mix(c, mix(hexed("#43291f"), hexed("#7a4c30"), step(0.3, 0.75, noise(P, 70, 9))), 0.92 * rust)
            c = c * (0.40 + 0.60 * step(0.05, 0.65, a))[:, None]
            r, metal[m] = 0.40 + 0.18 * noise(P, 60, 4) - 0.10 * up + 0.42 * rust, 0.92 * (1 - rust)
        elif q.stuff == "leather":
            c = base * (0.75 + 0.5 * noise(P, 30, 2))[:, None]
            c = mix(mix(c, base * 0.45, 0.8 * dn), hexed("#a3754e"), 0.55 * up) * (0.45 + 0.55 * step(0.05, 0.6, a))[:, None]
            r = 0.72 - 0.22 * up
        elif q.stuff == "rope":
            c = mix(base * 0.45, base * (0.85 + 0.35 * noise(P, 90, 2))[:, None], step(-0.25, 0.10, C[:, 0])) * (0.45 + 0.55 * step(0.05, 0.6, a))[:, None]
            r = np.full(len(P), 0.95, F)
        elif q.stuff == "wood":
            c = mix(base * 0.6, base * 1.15, noise(P @ q_frame(q), (30, 30, 260), 3)) * (0.55 + 0.45 * step(0.05, 0.6, a))[:, None]
            r = np.full(len(P), 0.8, F)
        elif q.stuff == "feather":
            c = mix(base * 0.62, base * 1.1, step(0.3, 0.7, noise(P, 170, 3)))
            r = np.full(len(P), 0.9, F)
        elif q.stuff == "cloth":
            c = np.tile(base, (len(P), 1)) * (0.80 + 0.40 * noise(P, 8, 5))[:, None]
            c = mix(c, base * A(0.60, 0.58, 0.62), 0.85 * step(0.75, 0.30, a))
            if q.more.get("wrap"):
                c = mix(c, base * 0.42, 0.85 * dn)
                c = mix(c, hexed("#6b3a2b"), 0.55 * step(0.62, 0.75, noise(P, 26, 15)))                # an old stain
            c = mix(c, hexed("#e9dcc0"), 0.16 * step(0.55, 0.75, noise(P, 24, 6)))                      # sun-bleached
            r = np.full(len(P), 0.96, F)
        else:
            c, r = np.tile(hexed("#120d0c"), (len(P), 1)), 0.95
        col[m], rough[m] = c, r
    return np.clip(col, 0.02, 1), np.clip(rough, 0.2, 1), metal


def q_frame(q):
    """The arrow's own axes, its length last."""
    v = q.net.P.astype(np.float64) - q.net.P.mean(0)
    _, _, V = np.linalg.svd(v, full_matrices=False)
    return V[[1, 2, 0]].T.astype(F)


def threads(b, u, uv, col, K):
    """Cloth on its own measure: weave, wear along the hem, holes darned with shadow, a thread's bump in the normals."""
    M = u["M"]
    size = u["size"]
    dens = None
    for i, q in enumerate(b.parts):
        if q.f is not None or q.stuff != "cloth":
            continue
        m = np.flatnonzero(u["who"] == i)
        P = u["P"][m]
        X, Y = u["x"][m] / size * 1024, u["y"][m] / size * 1024
        w = q.more.get("weave", 0.4)
        a = np.sin(X * 1.25) * np.sin(Y * 1.25 + np.pi * np.round(X / 2.5 % 2))
        col[m] *= (1 + 0.07 * w * a)[:, None]
        M[m, 0] += 0.10 * w * np.cos(X * 1.25) * np.sin(Y * 1.25)
        M[m, 1] += 0.10 * w * np.sin(X * 1.25) * np.cos(Y * 1.25)
        M[m] = unit(M[m])
        g = q.more["wear"][m] if "wear" in q.more else None
        if g is None:
            continue
    del dens
    return col


def bake(b, K, size=1024, ss=1, say=print):
    uv, g = layout(b, size)
    n = size * ss
    u = under(b, uv, n)
    j = np.random.default_rng(1).permutation(len(u["P"]))[: 900000]
    ao = k.openness(u["P"] + u["N"] * 0.002, u["N"], u["P"][j], 72, px=0.0075 if len(j) > 300000 else 0.009, bias=0.010)
    ao = np.clip(ao / np.percentile(ao, 97), 0, 1)
    col, rough, metal = paint(b, u, ao, K)
    # along a torn hem the cloth is dark with dirt and pale where it frays
    uv3 = uv[b.face[:, None], b.corner]
    y, x, t, w = k.texels(uv3, n)
    for i, q in enumerate(b.parts):
        if q.f is None and q.stuff == "cloth":
            m = np.flatnonzero(u["who"] == i)
            fc = b.face[t[m]] - np.flatnonzero(b.of == i)[0]
            v = (q.more["par"][fc[:, None], b.corner[t[m]]] * w[m][:, :, None]).sum(1)
            P = u["P"][m]
            s = q.more["side"][fc]
            d = step(0.62, 1.0, v[:, 1] + 0.25 * (noise(P, 22, 3) - 0.5))
            col[m] = mix(col[m], hexed("#3c2f26"), 0.62 * d)
            col[m] = mix(col[m], hexed(q.more["colour"]) * 1.35, 0.6 * step(0.955, 0.985, v[:, 1] + 0.03 * noise(P, 160, 4)))
            col[m] = col[m] * np.where(s == 1, 0.55, 1.0)[:, None]
    col = threads(b, u, uv, col, K)
    own = np.zeros((n, n), bool)
    own[u["y"], u["x"]] = True

    def lay(v, wide):
        img = np.zeros((n, n, wide), F)
        img[u["y"], u["x"]] = v.reshape(-1, wide)
        img = k.bleed(img, own, 8 * ss)
        return img.reshape(size, ss, size, ss, wide).mean((1, 3)) if ss > 1 else img
    C = lay(np.clip(col, 0, 1), 3)
    C[C.sum(2) == 0] = (0.55, 0.48, 0.38)
    N = lay(u["M"], 3)
    N[(N * N).sum(2) < 0.01] = (0, 0, 1)
    N = unit(N)
    R = lay(np.stack([rough, metal], 1), 2)
    R[R.sum(2) == 0] = (0.85, 0)
    say("texels a unit", round(g), "covered", round(float(own.mean()), 3), "with nothing straight below", round(u["miss"], 4))
    return uv, dict(colour=np.clip(C, 0, 1), normal=N, rough=np.clip(R, 0, 1)), dict(density=g, cover=float(own.mean()), miss=u["miss"])
