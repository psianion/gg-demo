"""Writes one figure's own entry in the kit's manifest: read fresh, its triangle count changed, put back in one step.

    python manifest_v4.py bard
"""
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402

who = sys.argv[1]
fig = importlib.import_module(who + "_v4")
j, _ = gw.read(os.path.join(ex.KIT, fig.FILE))
n = sum(j["accessors"][p["indices"]]["count"] // 3 for m in j["meshes"] for p in m["primitives"])
path = os.path.join(ex.KIT, "manifest.json")
t = open(path, encoding="utf-8", newline="").read()
i = t.index(f'"glb": "{fig.FILE}"')
k = t.index('"triangles": ', i) + len('"triangles": ')
assert '"glb": ' not in t[i + 8:k], "the entry has no count of its own"
e = k
while t[e].isdigit():
    e += 1
print(who, "triangles in the manifest:", t[k:e], "->", n)
t = t[:k] + str(n) + t[e:]
json.loads(t)
with open(path + ".new", "w", encoding="utf-8", newline="") as f:
    f.write(t)
os.replace(path + ".new", path)
