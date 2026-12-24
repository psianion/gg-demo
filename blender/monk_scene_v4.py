"""Puts the monk or the warlock into the open scene, each in a collection of its own (review_v4_monk, review_v4_warlock).
The work is blend_v4.py's; only where it goes is different. Safe to run again.

    node live.mjs run monk_scene_v4.py GG_WHO=monk GG_SAVE=1
"""
import os

WHO = os.environ["GG_WHO"]
assert WHO in ("monk", "warlock")
SRC = open(r"D:\dev\gg-demo\blender\blend_v4.py", encoding="utf-8").read()
for a, c in (('"review_v4"', f'"review_v4_{WHO}"'), ("figures.blend", f"party_two_{WHO}.blend")):
    assert a in SRC, a
    SRC = SRC.replace(a, c)
exec(compile(SRC, "blend_v4.py", "exec"), {"__name__": "scene"})
