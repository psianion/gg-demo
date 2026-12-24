"""Writes the warlock's file: export_v4.py's, and then the stone on her staff, which gives off its own light as today's does.

    python warlock_glow_v4.py [out.glb]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_v4 as ex  # noqa: E402
import glb_v4 as gw  # noqa: E402

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ex.KIT, "party__warlock.glb")
ex.write("warlock", path)
o = gw.Out()
o.j, blob = gw.read(path)
o.b = bytearray(blob[:o.j["buffers"][0]["byteLength"]])
m = {k: v for k, v in o.j["materials"][0].items() if k != "normalTexture"}
col = m["pbrMetallicRoughness"]["baseColorTexture"]
m.update(name="figure_orb", emissiveFactor=[1, 1, 1], emissiveTexture=dict(col), extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=1.6)))
o.j["materials"].append(m)
mesh = next(x for x in o.j["meshes"] if x["name"] == "warlock_orb")
mesh["primitives"][0]["material"] = len(o.j["materials"]) - 1
o.j["extensionsUsed"] = sorted(set(o.j["extensionsUsed"]) | {"KHR_materials_emissive_strength"})
o.save(path)
print("the stone glows", os.path.getsize(path))
