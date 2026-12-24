"""Writes down the extended rigs' bones at rest (out/v4/rig_<name>.json), for export_v4.py. Only reads the scene.

    node live.mjs run rigs_v4.py
"""
import json
import os

import bpy

OUT = r"D:\dev\gg-demo\blender\out\v4"
for who in ("goblin", "bard", "fighter", "monk", "warlock", "gm", "p1", "p2", "p3", "p4"):
    r = bpy.data.objects.get(f"v3_{who}_rig")
    if r:
        d = {b.name: dict(parent=b.parent.name if b.parent else None, matrix=[list(x) for x in b.matrix_local], length=b.length) for b in r.data.bones}
        json.dump(d, open(os.path.join(OUT, f"rig_{who}.json"), "w"))
        print(who, len(d))
