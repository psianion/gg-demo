"""Look at a form before it is made light: the dense surface with its paint on the points.

    python clay_v3.py hand human        (Blender's own python.exe, as a plain script: it does not open Blender)
Writes out/v3/clay_<name>.npz; stage_v3.py GG_RUN=clay stands it in the open scene's studio and takes its picture.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf_v3 as s  # noqa: E402

OUT = os.path.join(HERE, "out", "v3")


def folk():
    import folk_v3
    return folk_v3


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def write(name, co, q, no, rgb):
    np.savez(os.path.join(OUT, f"clay_{name}.npz"), co=co, faces=q, no=no, rgb=lin(np.clip(rgb, 0, 1)).astype(np.float32))
    print("CLAY", name, len(co), "points", len(q), "faces")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    if sys.argv[1] == "hand":
        import hand_v3 as hv
        import looks_v3 as lk
        for who in sys.argv[2:]:
            H = lk.HANDS[who]
            f = lambda P: hv.field(P, H)  # noqa: E731
            co, q, no = s.mesh(f, *hv.REACH, 0.014)
            write("hand_" + who, co, q, no, lk.paint_hand(co, no, f, who))
    if sys.argv[1] == "whole":                                 # everything, stood in the rig's own units
        import importlib
        import hand_v3 as hv
        import looks_v3 as lk
        m = folk().find(sys.argv[2])
        got, n = [], 0
        def add(co, q, no, rgb, M, mirrored):
            global n
            for side in ((1, -1) if mirrored else (1,)):
                X = np.array((side, 1, 1), np.float32)
                got.append((M(co) * X, (q if side > 0 else q[:, ::-1]) + n, no * X, rgb))
                n += len(co)
        for group, M in ((m.HEADS, lambda c: c * m.HEAD + m.HEAD_AT), (m.WORN, lambda c: c)):
            for k, (fn, paint, lo, hi, h) in group.items():
                co, q, no = s.mesh(fn, lo, hi, h)
                add(co, q, no, np.concatenate([paint(co[i:i + 200000], no[i:i + 200000], s.parts(fn, co[i:i + 200000]), s.solid(fn)) for i in range(0, len(co), 200000)]), M, k in m.MIRRORED)
                print(k, len(co), "%.1f" % (time.time() - t0), flush=True)
        H = lk.HANDS[sys.argv[2]]
        f = lambda P: hv.field(P, H)  # noqa: E731
        co, q, no = s.mesh(f, *hv.REACH, 0.022)
        add(co, q, no, getattr(m, "PAINT_HAND", lk.paint_hand)(co, no, f, sys.argv[2]), lambda c: c * m.HAND @ getattr(m, "HAND_R", np.eye(3, dtype=np.float32)) + m.WRIST, True)
        write("whole_" + sys.argv[2], *(np.concatenate(z) for z in zip(*got)))
    if sys.argv[1] == "head":                                  # every piece of a head, both sides, as one lump
        import importlib
        for who in sys.argv[2:]:
            m = folk().find(who)
            got, n = [], 0
            for k, (fn, paint, lo, hi, h) in m.HEADS.items():
                co, q, no = s.mesh(fn, lo, hi, h)
                rgb = np.concatenate([paint(co[i:i + 200000], no[i:i + 200000], s.parts(fn, co[i:i + 200000]), s.solid(fn)) for i in range(0, len(co), 200000)])
                for side in ((1, -1) if k in m.MIRRORED else (1,)):
                    X = np.array((side, 1, 1), np.float32)
                    c2 = rgb
                    if side < 0 and k == "eye":
                        c2 = paint(co * X, no * X, None, None) if False else rgb
                    got.append((co * X, (q if side > 0 else q[:, ::-1]) + n, no * X, c2))
                    n += len(co)
            write("head_" + who, *(np.concatenate(z) for z in zip(*got)))
    print("%.1f s" % (time.time() - t0))
