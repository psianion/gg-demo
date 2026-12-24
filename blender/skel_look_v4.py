"""Quick pictures of the skeletons without a scene: a plain z-buffer with the page's key light, fill and sky, for the many
looks a form needs while it is being made. The pictures that are handed over are taken in the scene (skeleton_v4.py)."""
import struct
import zlib

import numpy as np

import skel_net_v4 as k
from skel_net_v4 import F, unit

KEY, FILL = unit(np.array([-0.52, -0.42, 0.74])), unit(np.array([27.0, -23.0, 18.0]))


def png(path, img):
    a = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)[:, :, :3]
    h, w = a.shape[:2]
    raw = np.hstack([np.zeros((h, 1), np.uint8), a.reshape(h, -1)]).tobytes()
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))           # noqa: E731
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 6)) + c(b"IEND", b""))


lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)           # noqa: E731
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)   # noqa: E731


def raster(P2, z, T, w, h):
    """(rows, columns, triangle, place in it) of what is in front, z larger is nearer."""
    s = max(w, h)
    y, x, t, b = k.texels(P2[T] / s, s)
    m = (x < w) & (y < h)
    y, x, t, b = y[m], x[m], t[m], b[m]
    d = (z[T[t]] * b).sum(1)
    o = np.argsort(d, kind="stable")
    own = np.full((h, w), -1)
    own[y[o], x[o]] = o
    i = own[own >= 0]
    return y[i], x[i], t[i], b[i], d[i]


def view(P, N, T, az, el, box, size=520, ss=2, uv3=None, maps=None, wire=False, colour=(0.60, 0.53, 0.42), rough=0.8, paper=(0.968, 0.96, 0.94), ambient=1.0):
    """The figure turned az round, seen from el above. box: (x, y, z, half height). maps: colour and normal pictures."""
    w, h = (size if isinstance(size, tuple) else (size, size))
    w, h = w * ss, h * ss
    a, e = np.radians(az), np.radians(el)
    way = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), np.sin(a), 0])
    up = np.cross(way, right) * -1 if np.cross(way, right)[2] < 0 else np.cross(way, right)
    q = P - np.array(box[:3])
    g = h / 2 / box[3]
    P2 = np.stack([q @ right * g + w / 2, h / 2 - q @ up * g], 1)
    y, x, t, b, d = raster(P2, q @ way, T, w, h)
    p = (P[T[t]] * b[:, :, None]).sum(1)
    n = unit((N[T[t]] * b[:, :, None]).sum(1))
    c = np.tile(lin(np.array(colour, F)), (len(p), 1))
    if maps is not None:
        u = (uv3[t] * b[:, :, None]).sum(1)
        s = maps["colour"].shape[0]
        i, j = np.clip((u[:, 1] * s).astype(int), 0, s - 1), np.clip((u[:, 0] * s).astype(int), 0, s - 1)
        c = lin(maps["colour"][i, j])
        if "normal" in maps:
            m = maps["normal"][i, j]
            q0, q1, s0, s1 = [v[t] for v in k.ways(P, T, uv3)]
            A1, B1 = np.cross(q1, n), np.cross(n, q0)
            tt, bb = A1 * s0[:, :1] + B1 * s1[:, :1], A1 * s0[:, 1:] + B1 * s1[:, 1:]
            sc = 1 / np.sqrt(np.maximum((tt * tt).sum(1), (bb * bb).sum(1)) + 1e-30)[:, None]
            n = unit(tt * sc * m[:, :1] + bb * sc * m[:, 1:2] + n * m[:, 2:])
    if colour is None:
        c = lin(n * 0.5 + 0.5)
    # the key's shadow
    X = unit(np.cross([0, 0, 1], KEY))
    M = np.stack([X, np.cross(KEY, X)])
    r = 0.0045
    o = (P @ M.T).min(0) - 0.02
    sp = (P @ M.T - o) / r
    W = int(sp.max()) + 6
    sy, sx, _, _, sd = raster(sp[:, ::1], P @ KEY, T, W, W)
    dep = np.full((W, W), -9.0)
    dep[sy, sx] = sd
    u = (p @ M.T - o) / r - 0.5
    lit = 0
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (0.5, 1.6), (1.6, 0.5), (-0.6, 0.5), (0.5, -0.6)):
        i, j = np.clip((u[:, 1] + dy).astype(int), 0, W - 1), np.clip((u[:, 0] + dx).astype(int), 0, W - 1)
        lit = lit + (dep[i, j] - p @ KEY < 0.014)
    lit = lit / 8
    key = np.clip(n @ KEY, 0, 1)[:, None] * lit[:, None] * lin(np.array([1, 0.85, 0.66], F)) * 1.75
    fill = np.clip(n @ FILL, 0, 1)[:, None] * lin(np.array([0.8, 0.87, 1.0], F)) * 0.6
    sky = (0.5 + 0.5 * n[:, 2:]) * lin(np.array([0.90, 0.925, 1.0], F)) + (0.5 - 0.5 * n[:, 2:]) * lin(np.array([0.48, 0.40, 0.31], F))
    if colour is not None:
        c = c * (key + fill + sky * 1.15 * ambient) / np.pi * 1.9
    img = np.tile(lin(np.array(paper, F)), (h, w, 1))
    img[y, x] = c
    if wire:
        img[y, x] = np.where((b.min(1) * np.sqrt(np.abs(np.cross(P2[T[t, 1]] - P2[T[t, 0]], P2[T[t, 2]] - P2[T[t, 0]]))) < 1.1)[:, None], np.array([0.03, 0.03, 0.05]), img[y, x])
    img = img.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3))
    return srgb(np.clip(img, 0, 1))


def sheet(cells, cols, gap=6):
    h, w = cells[0].shape[:2]
    rows = -(-len(cells) // cols)
    out = np.full((rows * h + (rows - 1) * gap, cols * w + (cols - 1) * gap, 3), 0.75)
    for i, c in enumerate(cells):
        r, q = divmod(i, cols)
        out[r * (h + gap):r * (h + gap) + h, q * (w + gap):q * (w + gap) + w] = c
    return out


# ---------------------------------------------------------------- a file's rig and clips, played without a scene
def play(path, clip, t, rig=None):
    """The file's bones at a time of a clip: {bone: 4 x 4 that carries a point of the rest pose to where it is}, in the
    rig's own units and Blender's axes."""
    import json
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    j, b = json.loads(raw[20:20 + n]), raw[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        m = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        return np.frombuffer(b, np.float32, a["count"] * m, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], m).astype(np.float64)
    nodes = j["nodes"]
    pose = {i: dict(t=np.array(o.get("translation", [0, 0, 0]), float), r=np.array(o.get("rotation", [0, 0, 0, 1]), float), s=np.array(o.get("scale", [1, 1, 1]), float)) for i, o in enumerate(nodes)}
    if clip:
        an = next(a for a in j["animations"] if a["name"] == clip)
        for c in an["channels"]:
            s = an["samplers"][c["sampler"]]
            x, y = acc(s["input"])[:, 0], acc(s["output"])
            i = int(np.clip(np.searchsorted(x, t) - 1, 0, max(len(x) - 2, 0)))
            g = 0 if len(x) < 2 else float(np.clip((t - x[i]) / (x[i + 1] - x[i]), 0, 1))
            p, q = y[i], y[min(i + 1, len(y) - 1)]
            if c["target"]["path"] == "rotation" and p @ q < 0:
                q = -q
            v = p * (1 - g) + q * g
            key = {"translation": "t", "rotation": "r", "scale": "s"}[c["target"]["path"]]
            pose[c["target"]["node"]][key] = v / np.linalg.norm(v) if key == "r" else v

    def mat(o):
        x, y, z, w = o["r"] / np.linalg.norm(o["r"])
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R * o["s"], o["t"]
        return M
    world = {}

    def go(i, up):
        world[i] = up @ mat(pose[i])
        for c in nodes[i].get("children", []):
            go(c, world[i])
    skin = j["skins"][0]
    kids = {c for o in nodes for c in o.get("children", [])}
    for i in range(len(nodes)):
        if i not in kids:
            go(i, np.eye(4))
    size = pose[next(i for i in range(len(nodes)) if i not in kids)]["s"][0]                          # the file's points are in metres
    inv = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    U = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])                        # Blender's axes to the file's
    out = {}
    for a, q in enumerate(skin["joints"]):
        M = np.linalg.inv(U) @ world[q] @ inv[a] @ U
        M[:3, 3] /= size
        out[nodes[q]["name"]] = M
    return out


def true(parts, az, el, box, size=520, paper=(0.968, 0.96, 0.94)):
    """The exact forms themselves, straight from their functions: what the net and its pictures have to live up to."""
    w, h = (size if isinstance(size, tuple) else (size, size))
    a, e = np.radians(az), np.radians(el)
    way = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], F)
    right = np.array([np.cos(a), np.sin(a), 0], F)
    up = np.cross(way, right)
    up = -up if up[2] < 0 else up
    g = box[3] / (h / 2)
    X, Y = np.meshgrid((np.arange(w) - w / 2 + 0.5) * g, (h / 2 - np.arange(h) - 0.5) * g)
    O = (np.array(box[:3], F) + X.ravel()[:, None] * right + Y.ravel()[:, None] * up).astype(F)
    best, nn = np.full(w * h, -9.0, F), np.zeros((w * h, 3), F)
    for p in parts:
        lo, hi = p.net.P.min(0) - 0.02, p.net.P.max(0) + 0.02
        c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - np.array(box[:3])
        cx, cy, cz = c @ right, c @ up, c @ way
        i = np.flatnonzero((X.ravel() > cx.min()) & (X.ravel() < cx.max()) & (Y.ravel() > cy.min()) & (Y.ravel() < cy.max()))
        if not len(i):
            continue
        t = np.full(len(i), cz.max(), F)
        live = np.ones(len(i), bool)
        for _ in range(70):
            j = np.flatnonzero(live)
            if not len(j):
                break
            d = k.ask(p.f, O[i[j]] + way * t[j, None])
            t[j] -= np.maximum(d, 0) * 0.7 + 0.0002
            live[j] = (d > 0.0006) & (t[j] > cz.min())
        hit = t > cz.min()
        i, t = i[hit], t[hit]
        m = t > best[i]
        i, t = i[m], t[m]
        if len(i):
            best[i] = t
            nn[i] = unit(k.grad(p.f, O[i] + way * t[:, None], p.e * 0.7))
    on = best > -8
    P = O[on] + way * best[on, None]
    ao = k.openness(P, nn[on], P, 48, px=g * 1.6, bias=0.010)
    n = nn[on]
    c = lin(np.array([0.80, 0.73, 0.60], F))
    key = np.clip(n @ KEY, 0, 1)[:, None] * 1.7 * np.clip(ao[:, None] * 1.6 - 0.2, 0, 1)
    sky = (0.55 + 0.45 * n[:, 2:]) * 1.0 * ao[:, None] ** 1.3
    img = np.tile(lin(np.array(paper, F)), (w * h, 1))
    img[on] = c * (key + sky + 0.4 * np.clip(n @ FILL, 0, 1)[:, None] * ao[:, None]) / np.pi * 2.0
    return srgb(np.clip(img.reshape(h, w, 3), 0, 1))
