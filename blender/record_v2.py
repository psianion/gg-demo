"""Write down what is in the open scene, and compare it with an earlier record.

    node live.mjs run record_v2.py GG_TAG=before            writes out/v2/scene_before.json
    node live.mjs run record_v2.py GG_TAG=after GG_REF=before   also says what of "before" is gone or changed
"""
import hashlib
import json
import os

import bpy

OUT = r"D:\dev\gg-demo\blender\out\v2"
TAG, REF = os.environ.get("GG_TAG", "now"), os.environ.get("GG_REF", "")


def obj(o):
    act = o.animation_data.action.name if o.animation_data and o.animation_data.action else ""
    n = len(o.data.vertices) if o.type == "MESH" else (len(o.data.bones) if o.type == "ARMATURE" else 0)
    m = hashlib.md5(repr([round(x, 4) for r in o.matrix_basis for x in r]).encode()).hexdigest()[:8]
    return [o.type, n, act, o.parent.name if o.parent else "", m, o.hide_render, o.hide_viewport, sorted(c.name for c in o.users_collection)]


def act(a):
    curves = []
    try:
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += [(f.data_path, f.array_index, len(f.keyframe_points)) for f in bag.fcurves]
    except AttributeError:
        curves = [(f.data_path, f.array_index, len(f.keyframe_points)) for f in a.fcurves]
    return [len(curves), sum(c[2] for c in curves), [round(x, 3) for x in a.frame_range]]


s = bpy.context.scene
r = s.render
rec = {
    "file": bpy.data.filepath, "scenes": [x.name for x in bpy.data.scenes], "dirty": bpy.data.is_dirty,
    "objects": {o.name: obj(o) for o in bpy.data.objects}, "actions": {a.name: act(a) for a in bpy.data.actions},
    "collections": {c.name: len(c.objects) for c in bpy.data.collections}, "cameras": sorted(c.name for c in bpy.data.cameras),
    "materials": sorted(m.name for m in bpy.data.materials), "meshes": len(bpy.data.meshes), "armatures": sorted(a.name for a in bpy.data.armatures),
    "worlds": [w.name for w in bpy.data.worlds],
    "settings": {"engine": r.engine, "res": [r.resolution_x, r.resolution_y, r.resolution_percentage], "camera": s.camera.name if s.camera else None,
                 "film": r.film_transparent, "world": s.world.name if s.world else None, "frame": [s.frame_current, s.frame_start, s.frame_end], "fps": r.fps,
                 "view": [s.view_settings.view_transform, s.view_settings.look, round(s.view_settings.exposure, 3), round(s.view_settings.gamma, 3)],
                 "samples": s.cycles.samples if hasattr(s, "cycles") else None, "format": r.image_settings.file_format, "path": r.filepath,
                 "compositing": r.use_compositing, "node_group": s.compositing_node_group.name if getattr(s, "compositing_node_group", None) else None},
}
os.makedirs(OUT, exist_ok=True)
json.dump(rec, open(os.path.join(OUT, f"scene_{TAG}.json"), "w"), indent=1)
print({k: (len(v) if hasattr(v, "__len__") and not isinstance(v, str) else v) for k, v in rec.items() if k != "settings"})
print(rec["settings"])
if REF:
    old = json.load(open(os.path.join(OUT, f"scene_{REF}.json")))
    for k in ("objects", "actions", "collections"):
        gone = [n for n in old[k] if n not in rec[k]]
        diff = [n for n in old[k] if n in rec[k] and json.loads(json.dumps(rec[k][n])) != old[k][n]]
        print(k, "gone", gone[:20], "changed", [(n, old[k][n], rec[k][n]) for n in diff[:8]], len(diff))
    for k in ("cameras", "materials", "armatures", "worlds"):
        print(k, "gone", [n for n in old[k] if n not in rec[k]][:20])
    print("settings changed", {k: (old["settings"][k], v) for k, v in rec["settings"].items() if json.loads(json.dumps(v)) != old["settings"][k]})
