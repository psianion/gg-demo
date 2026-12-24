"""The bushes and the mushrooms in the painted ground's colours: the bush's lime down to the lawn's greens with a light top and a dark foot,
the mushroom's red deeper, its stem and spots off white. Colour alone: each file's own vertex colours are written over in place.

    sh out/v4/py bush_mushroom_v5.py          candidates in out/v5/plants/
    sh out/v4/py bush_mushroom_v5.py kit      the page's kit

It reads the files as they were before this pass, so run again it gives the same.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import floor_place_v5 as fp  # noqa: E402
import glb_v4 as gw  # noqa: E402

lin = lambda h: np.array([(lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])         # noqa: E731
LEAVES = [lin(h) for h in ("#2c5023", "#42702c", "#6b993b", "#a3c456")]      # foot, shade, body, light


def bush(c, n, y):
    """n: how far each point's facet looks up; y: how high it is, 0 to 1. The old paint keeps a say, so that no two facets go flat."""
    red = c[:, 0] > c[:, 1]
    old = np.clip((c[:, 1] ** (1 / 2.2) - 0.35) / 0.55, 0, 1)
    t = np.clip(0.36 * old + 0.46 * (n * 0.5 + 0.5) + 0.32 * y - 0.08, 0, 1)
    out = np.stack([np.interp(t, (0, 0.33, 0.66, 1), [k[i] for k in LEAVES]) for i in range(3)], 1)
    out[red] = c[red] * (0.66, 0.75, 0.8)                         # its berries
    return out


def mushroom(c, n, y):
    red = c[:, 0] > 2.2 * c[:, 1]
    return np.where(red[:, None], c * (0.60, 0.62, 0.75), c * (0.74, 0.68, 0.56))


def paint(name, how):
    path = os.path.join(fp.WAS, name)
    j, b = gw.read(path)
    raw = bytearray(open(path, "rb").read())
    base = raw.index(b"BIN\0") + 4
    for m in j["meshes"]:
        for p in m["primitives"]:
            a = p["attributes"]
            i = ex.values(j, b, p["indices"]).ravel().reshape(-1, 3)
            P = ex.values(j, b, a["POSITION"]).astype(float)
            f = np.cross(P[i[:, 1]] - P[i[:, 0]], P[i[:, 2]] - P[i[:, 0]])
            up = np.zeros(len(P))
            up[i.ravel()] = np.repeat(f[:, 1] / (np.linalg.norm(f, axis=1) + 1e-12), 3)
            d = j["accessors"][a["COLOR_0"]]
            v = j["bufferViews"][d["bufferView"]]
            assert d["componentType"] == 5123
            at, step = base + v.get("byteOffset", 0) + d.get("byteOffset", 0), v.get("byteStride") or 8
            q = np.ndarray((d["count"], 4), "<u2", raw, at, (step, 2))
            q[:, :3] = np.round(np.clip(how(q[:, :3] / 65535, up, (P[:, 1] - P[:, 1].min()) / np.ptp(P[:, 1])), 0, 1) * 65535)
    with open(os.path.join(fp.KIT if "kit" in sys.argv[1:] else os.path.join(fp.V5, "plants"), name), "wb") as o:
        o.write(raw)
    print(name, len(raw), "bytes")


if __name__ == "__main__":
    paint("bush__lp.glb", bush)
    paint("mushroom__a.glb", mushroom)
