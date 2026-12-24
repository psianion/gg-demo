"""The written half of the review pack: the notes on the frames and looks, the two tables and the contact sheets.

    node live.mjs run pack_v2.py GG_PACK="notes tables sheets"

Then review.py GG_DO=page writes index.html. The pictures themselves come from the model scripts and frames_v2.py.
"""
import importlib
import json
import os
import sys

import numpy as np

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import review as rv  # noqa: E402
import frames_v2 as fv  # noqa: E402

for m in (rv, fv):
    importlib.reload(m)

FR = os.path.join(rv.PACK, "frames")
NAMES = {"L1": "day", "L2": "night", "L3": "rain", "L4": "snow", "L5": "night with rain", "L6": "night with snow"}

FRAMES = {
    "F1": ("The haul", "The goblin and the taut rope read better, and the clouds and trees have more shape. He is still half hidden by grass from the page's camera, so new models alone do not fix this shot: the fourth picture, with the camera eased closer, does. The rope runs along today's line."),
    "F2": ("The island at rest", "The clearing is easier to read: the goblin has light and dark parts, the fire has a real shape, and the props no longer share one brown. The bushes and grass gain little at this size."),
    "F3": ("Night, the lantern lit", "The lantern and fire carry the shot. The glow round them is imitated (the page has none yet), and so is the rim of light on the goblin. The page's stars are not drawn in Blender. The fourth picture is the closer camera."),
    "F4": ("Rain", "A flat, heavy storm cloud instead of the white one, a low smoky fire and a puddle. The wet gloss is a Blender match for the page's, not the same shader; the page is a little greyer than the middle picture. Splashes are not drawn."),
    "F5": ("Snow", "Snow lies as caps with an edge rather than as a white tint. The mushrooms take almost none, and the embers in the snow are faint at this size. The page's scene is a little greyer than the middle picture."),
    "F6": ("Skeletons out", "The clearest gain of all: three different skeletons rather than one three times. Today's walk and idle are played on the new bodies. The name tags and contact shadows of the page are not drawn. The fourth picture is the closer camera."),
    "F7": ("The party arrived", "The outfits now have layers and each member holds their own gear, and the three skeletons can be told apart. The party still stands with its back or side to the camera, so the faces do little here. The grown trees are denser and darker, which pushes the figures forward. The page's lantern is dark by day; today's model in Blender shows it pale."),
    "F8": ("The die", "Staging cannot match in one way: on the page this moment is a pencil drawing with only the die and the goblin painted, and Blender shows everything painted. Position, camera and die are the page's. The die is unchanged but for its paint."),
    "F9": ("The critical hit", "Same staging as the page. The burst of sparks and the flash are the page's own and are not drawn in Blender. The figures hold up better at this distance than in F7."),
    "F10": ("The room, painted", "The five people are now in the same family as the party, and each player wears their character's colours. The GM's bigger hair and beard fill more of the left edge than today's short hair does; Stage 2 may have to ease the camera a little to the left. The screen shows our own overhead picture of the clearing, close to the page's but not the same camera."),
    "F11": ("The laptop, close", "A thinner bezel, a camera dot, and nothing else in the way of the map. The map on the screen is our own overhead picture. The lamp's base is very bright this close, today and in the proposal."),
}
LOOKN = {
    "L1": "Page colours stay as they are. The sun is a touch warmer and stronger and the wash a little cleaner. This is the smallest change of the six.",
    "L2": "Answers W3. The wash was a strong blue-violet that fought the page, so it now sits a step above the page colour and fades into it. The moonlight is less blue on the greens, the fire and lantern are stronger, and the page's green is deeper, so the buttons stop looking pastel.",
    "L3": "Page colours stay as they are. The peach wash behind a rainy island is replaced by a pale grey one. The island is a little lighter than today, so it stays readable under the cloud.",
    "L4": "Answers W4. The peach wash goes, and a frost one takes its place. Plants are duller and cooler, the snow is whiter and lies in caps, and the page's green leans to fir. The warm colour left in the picture is the fire.",
    "L5": "As L2, but grey rather than blue: a slate wash and a fire kept low by the rain. The paper barely moves; the green is the change that shows.",
    "L6": "Answers W3 and W4 together: a slate wash, cooler greens, snow that is blue in the shade and warm by the fire. More of the island is covered than today.",
}
PALN = {
    "L1": "No page colour changes in this look, so there is only the hero. The right one has the proposed wash and island light put on at run time. The models on the island are today's.",
    "L2": "Left of each pair is today, right is the proposal put on at run time. Look at the green of the buttons and the heading, and at the wash behind the island. The paper itself moves by very little. The proposed wash and lights are on as well; the models are today's.",
    "L3": "No page colour changes in this look, so there is only the hero, with the proposed wash and island light put on at run time. The grey wash is the change. The models are today's.",
    "L4": "The green leans to fir and the peach behind the island is gone. The paper is slightly bluer. The proposed wash and lights are on; the models, their greens and their snow are today's, so the island is brighter green here than in L4.",
    "L5": "The green is the only page colour that shows a change; the paper moves by one step. The wash turns from violet to slate. The proposed lights are on; the models are today's.",
    "L6": "The green and the wash change; the paper hardly does. With today's snow the proposed fire still bleaches the clearing round it, so on the page the fire over snow should be set lower than the number in looks.md if this shows with the new models too. The models are today's.",
}
TOKENS = ("--paper", "--paper-2", "--paper-3", "--line", "--quiet", "--pine", "--pine-deep")


def palette(id, new):
    return (fv.PALETTES.get(id) if new else None) or fv.OLD[id]


def notes():
    d = {}
    for i, (t, n) in FRAMES.items():
        pics = [["the page today", f"frames/{i}_page.jpg"], ["Blender, today's models", f"frames/{i}_now.jpg"], ["Blender, proposed models", f"frames/{i}_new.jpg"]]
        if i in ("F1", "F3", "F6"):
            pics.append(["proposed, camera eased closer", f"frames/{i}_near.jpg"])
        d[i] = dict(title=t, note=n, pics=pics)
    for i, n in LOOKN.items():
        sw = []
        for new, table in ((False, fv.TODAY), (True, fv.LOOKS)):
            wash = [[f"sky wash {w}", c] for w, c in zip(("low", "middle", "high"), table[i]["wash"])]
            sw.append(["proposed" if new else "today", [[t[2:], palette(i, new)[t]] for t in TOKENS] + wash])
        d[i] = dict(title=NAMES[i][0].upper() + NAMES[i][1:], note=n + " The glow and the rim of light are imitated in Blender.", swatches=sw,
                    pics=[["the page today", f"frames/{i}_page.jpg"], ["Blender, today's models and light", f"frames/{i}_now.jpg"], ["Blender, proposed", f"frames/{i}_new.jpg"]])
        pics = [["hero, today", f"frames/{i}_page.jpg"], ["hero, proposed", f"frames/{i}p_hero.jpg"]]
        if i in fv.PALETTES:
            pics += [["further down, today", f"frames/{i}p_below_today.jpg"], ["further down, proposed", f"frames/{i}p_below.jpg"]]
        d[i + "p"] = dict(title=NAMES[i][0].upper() + NAMES[i][1:] + (" (page colours unchanged)" if i not in fv.PALETTES else ""), note=PALN[i], pics=pics)
    for e in d.values():
        for _, f in e["pics"]:
            assert os.path.exists(os.path.join(rv.PACK, f)), f
    json.dump(d, open(os.path.join(rv.WORK, "frames.json"), "w", encoding="utf8"), indent=1)
    print("NOTES", len(d))


def contrast(a, b):
    f = lambda h: sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), rv.lin(h)[:3]))   # noqa: E731
    x, y = sorted((f(a), f(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def looks_md():
    o = ["# The six looks: every number that would change", "",
         "Today's light numbers were read off the running page at rest in each look. Strengths are the page's own (three.js intensity). Colours are as the screen shows them.",
         "The six page screenshots with the proposed colours on are L1p to L6p in `index.html`.", ""]
    for i, n in NAMES.items():
        a, b = fv.TODAY[i], fv.LOOKS[i]
        o += [f"## {i} {n}", "", "| | today | proposed |", "|---|---|---|"]
        for t in TOKENS:
            x, y = palette(i, False)[t], palette(i, True)[t]
            o.append(f"| page `{t}` | {x} | {y if x != y else 'same'} |")
        for t, e in (("--quiet", "small text"), ("--pine", "green")):
            c = [contrast(palette(i, k)[t], palette(i, k)["--paper"]) for k in (False, True)]
            o.append(f"| contrast, {e} on paper | {c[0]:.1f} | {c[1]:.1f} |")
        rows = [("sky wash, low", a["wash"][0], b["wash"][0]), ("sky wash, middle", a["wash"][1], b["wash"][1]), ("sky wash, high", a["wash"][2], b["wash"][2]),
                ("sky light, from above", a["hemi"][0], b["hemi"][0]), ("sky light, from below", a["hemi"][1], b["hemi"][1]), ("sky light, strength", a["hemi"][2], b["hemi"][2]),
                ("key light, colour", a["key"][0], b["key"][0]), ("key light, strength", a["key"][1], b["key"][1]),
                ("fill or rim from behind, strength", a["rim"], b["rim"]), ("fire lamp, strength", a["fire"], b["fire"]), ("lantern lamp, strength", a["lamp"], b["lamp"])]
        o += [f"| {r} | {x} | {y if x != y else 'same'} |" for r, x, y in rows] + [""]
    o += ["## Weather on the models", "", "| | today (`chips.json`) | proposed |", "|---|---|---|",
          "| rain, tint on every colour | #afb9c9, in full | #afb9c9, 55% of it |", "| rain, roughness | 0.55 of the dry value | 0.42 as a flat value |",
          "| snow, colour | #eef3f8 | #f6f9fe |", "| snow, starts on faces that look up by | 0.40 to 0.85, a straight ramp | 0.45 to 0.80, an eased ramp |",
          "| snow, how much it covers | 0.92 | same |", "| snow, on tops | the signpost has a cap | a modelled cap on 18 pieces (X10) |",
          "| snow, the plants under it | as in summer | saturation 0.72, value 0.92 |", "| night, the plants | as by day | saturation 0.98 |",
          "| storm cloud | #9aa3b0 over the white cloud | its own model and colour (H5) |", "",
          "## What to know before these go in", "",
          "- The rim light does not exist by day on the page today. By night the number is the present fill light from behind.",
          "- Glow round the fire and lantern was imitated in Blender. The lamp strengths above were judged with it on.",
          "- The fire over snow (L4, L6) may be too strong on the page: with today's snow it bleaches the clearing.",
          "- The run-time screenshots changed the page colours, the wash, the sky light, the key, the fire and the lantern. The rim and the weather on the models were left as today.", ""]
    open(os.path.join(rv.PACK, "looks.md"), "w", encoding="utf8").write("\n".join(o))


def tris_md():
    d = rv.items()
    G = [("Goblin", [("G0", 1)], 15000), ("Bard", [("PB0", 1)], 12000), ("Fighter", [("PF0", 1)], 12000), ("Monk", [("PM0", 1)], 12000), ("Warlock", [("PW0", 1)], 12000),
         ("Skeleton, guard", [("S1", 1)], 5000), ("Skeleton, tall", [("S2", 1)], 5000), ("Skeleton, small", [("S3", 1)], 5000)]
    G += [(d[f"R{n}"]["title"], [(f"R{n}", 1)], 6000) for n in range(1, 6)]
    count = {"N1": 7, "N2": 16, "N3": 20, "N4": 640, "N5": 63, "N6": 6, "N7": 6, "N8": 3, "C3": 2, "C10": 13, "C11": 3, "C12": 12, "H5": 7}
    once = ["H1", "H2", "H3", "H4", "H6", "H7", "C1", "C2", "C4", "C5", "C6", "C7", "C8", "C9", "R6", "R7", "R8", "R9", "R10", "I1", "I2", "I3", "X1", "X2", "X3", "X4", "X6", "X7", "X8", "X9"]
    # item H5 counts its models together; on the island each of the seven clouds is one of them, the biggest taken
    each = {"H5": (125, 644)}
    o = ["# Triangles", "", "Before is what the site ships, after is the proposal. `Placed` is how often the story stands it (the island, plus the land that grows round it).", "",
         "| id | piece | before, one | after, one | placed | before, all | after, all | budget, one |", "|---|---|---|---|---|---|---|---|"]
    A = B = 0
    over = []
    def row(i, title, tb, ta, n, cap=""):
        nonlocal A, B
        A, B = A + tb * n, B + ta * n
        o.append(f"| {i} | {title} | {tb:,} | {ta:,} | {n} | {tb * n:,} | {ta * n:,} | {f'{cap:,}' if cap else ''} |")
        if cap and ta > cap:
            over.append(title)
    for t, ids, cap in G:
        i = ids[0][0]
        row(i, t, d[i]["tb"], d[i]["ta"], 1, cap)
    for i in once + sorted(count, key=rv.order):
        tb, ta = each.get(i, (d[i]["tb"], d[i]["ta"]))
        row(i, d[i]["title"] + (" (the biggest one)" if i in each else ""), tb, ta, count.get(i, 1))
    row("X5", "Mushrooms on the log (added to C7)", 0, d["X5"]["ta"] - d["C7"]["ta"], 1)
    cap = {"hero_tree": 1, "pine": 4, "bush": 8, "rock_large": 2, "rock_medium": 3, "rock_small": 2, "barrel": 2, "mushroom": 5}
    import bpy
    snow = sum(rv.tris([ob]) * cap.get(ob.name[8:], 1) for ob in bpy.data.objects if ob.name.startswith("v2_snow_"))
    row("X10", "Snow caps on the island, every placed piece", d["X10"]["tb"], snow, 1)
    o += [f"| | **Whole story, everything loaded at once** | | | | **{A:,}** | **{B:,}** | **300,000** |", "",
          "Items about one part of a figure (G1 to G16, P?1 to P?6, S4 to S7) are counted in the whole figure.", "",
          "No moment of the story draws all of this. Drawn in one frame, today's models and then the proposed ones: F1 70,141 and 113,544; F6 75,793 and 127,093; F7 122,954 and 197,675; F8 128,676 and 211,252; F9 121,908 and 195,492; F10 and F11 7,727 and 29,550; L4 58,795 and 109,892.", "",
          "The figure pays for its triangles in one place, the plants in many: the 640 tufts of grass are unchanged in shape for that reason.",
          "", "Over budget: " + (", ".join(over) or "nothing") + ("" if B <= 300000 else f"; the whole story by {B - 300000:,}") + ".", ""]
    open(os.path.join(rv.PACK, "tris.md"), "w", encoding="utf8").write("\n".join(o))
    print("TRIS", A, B, "caps", snow, "over", over)


def strip(rows, path, w=640):
    """Frames side by side, one row to a frame."""
    gap, cap, out = 10, 28, []
    for lab, fs in rows:
        ims = []
        for f in fs:
            a = rv.load(os.path.join(FR, f + ".jpg"))[..., :3]
            ims.append(rv.shrink(a, w, int(w * a.shape[0] / a.shape[1])))
        h = max(a.shape[0] for a in ims)
        r = np.ones((h + cap, 3 * (w + gap) + gap, 3), np.float32)
        for k, a in enumerate(ims):
            r[h - a.shape[0]:h, gap + k * (w + gap):gap + k * (w + gap) + w] = a
        rv.write(r, lab, gap, h + 8, 15)
        out.append(r)
    rv.save(np.concatenate(out[::-1], 0), path, 86)


def sheets():
    d, S = rv.items(), os.path.join(rv.PACK, "sheets")
    os.makedirs(S, exist_ok=True)
    ids = lambda p: sorted((i for i in d if i.startswith(p)), key=rv.order)      # noqa: E731
    for name, p in (("goblin", "G"), ("party_bard", "PB"), ("party_fighter", "PF"), ("party_monk", "PM"), ("party_warlock", "PW"), ("skeletons", "S"), ("hero_props", "H"),
                    ("camp_props", "C"), ("nature", "N"), ("island", "I"), ("room", "R"), ("new_pieces", "X")):
        rv.look_sheet(ids(p), os.path.join(S, name + ".jpg"), cell=300, cols=3, stories=True, max_views=3)
    strip([(f"{i} {FRAMES[i][0]}: the page today, Blender with today's models, Blender with the proposed models", [f"{i}_page", f"{i}_now", f"{i}_new"]) for i in FRAMES], os.path.join(S, "frames.jpg"))
    strip([(f"{i} {NAMES[i]}: the page today, Blender with today's models, Blender with the proposal", [f"{i}_page", f"{i}_now", f"{i}_new"]) for i in NAMES], os.path.join(S, "looks.jpg"))


if __name__ == "__main__" or os.environ.get("GG_PACK"):
    do = os.environ.get("GG_PACK", "").split()
    os.environ["GG_PACK"] = ""
    if "notes" in do:
        notes()
    if "tables" in do:
        looks_md()
        tris_md()
    if "sheets" in do:
        sheets()
