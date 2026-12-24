"""Writes down the clips blender/out/v4/actions.json names (out/v4/acts_<name>.npz), for export_v4.py. Only reads the scene.

    node live.mjs run acts_v4.py GG_WHO="goblin bard"

A clip is kept as each bone's turn, shift and size away from its rest, one row a frame. Every curve is read where it is, so
neither the frame nor any figure is touched. GG_WHO empty: all ten.
"""
import json
import os

import bpy
import numpy as np

OUT = r"D:\dev\gg-demo\blender\out\v4"
WIDE = dict(rotation_quaternion=4, location=3, scale=3)
STILL = dict(rotation_quaternion=(1, 0, 0, 0), location=(0, 0, 0), scale=(1, 1, 1))


def curve(f, at):
    n = len(f.keyframe_points)
    co = np.empty(n * 2, np.float32)
    f.keyframe_points.foreach_get("co", co)
    t, v = co.reshape(-1, 2).T.astype(np.float64)
    if any(k.interpolation == "CONSTANT" for k in f.keyframe_points) and np.ptp(v) > 1e-7:
        return v[np.clip(np.searchsorted(t, at + 1e-4, "right") - 1, 0, n - 1)]
    return np.interp(at, t, v)


def dump(who, info):
    out, names = {}, []
    for clip, c in info["clips"].items():
        a = bpy.data.actions[c["action"]]
        n = int(c["frames"])
        assert abs(a.frame_range[1] - n) < 1e-3 and abs(a.frame_range[0]) < 1e-3, (c["action"], tuple(a.frame_range))
        at = np.arange(n + 1, dtype=float)
        got = {}
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        if not f.data_path.startswith('pose.bones["'):
                            continue
                        bone, path = f.data_path[12:].split('"].')
                        if path not in WIDE:
                            continue
                        k = (bone, path)
                        if k not in got:
                            got[k] = np.tile(np.array(STILL[path], float), (n + 1, 1))
                        got[k][:, f.array_index] = curve(f, at)
        assert got, c["action"]
        names.append(clip)
        for (bone, path), v in got.items():
            out[f"{clip}/{bone}/{path}"] = v.astype(np.float32)
    np.savez_compressed(os.path.join(OUT, f"acts_{who}.npz"), clips=np.array(names), **out)
    print("acts", who, "clips", len(names), "tracks", len(out))


J = json.load(open(os.path.join(OUT, "actions.json")))
for who in (os.environ.get("GG_WHO") or " ".join(J["figures"])).split():
    dump(who, J["figures"][who])
