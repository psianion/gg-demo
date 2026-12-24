"""The six looks (docs/2026-12-23-story-models-review/looks.md), written into chips.json: what the island is lit and
washed with by day and by night, clear, in rain and in snow, and how the weather lies on the kit.

    node live.mjs run looks_v4.py GG_LOOKS=write      out/kit/chips.json and the site's own copy of it

It adds `looks`, changes the numbers of `weather.look` named below and says which cloud the weather's is; everything else in the file is kept as it
is, so run it again after chips.py, weather_chip.py, encounters_chip.py or light_take.py have written it. It touches
nothing in the open scene.

The strengths here are the page's own (three.js intensity), not Blender's; colours are sRGB hex.
"""
import json
import os

HERE = r"D:\dev\gg-demo\blender"
FILES = (os.path.join(HERE, "out", "kit", "chips.json"), os.path.join(HERE, "..", "story-v1", "public", "models", "kit", "chips.json"))


def look(sky, haze, world, key, back, fire, lantern, pool=1.0):
    """sky: what the sky is painted in (SKY below). haze: what distance fades into. world: the light from all
    round, from above, from below, its strength. key: the sun or the moon. back: by day a light from behind the
    island, by night the moon's from the camera's side. fire, lantern: their lamps. pool: how much of the light the
    lantern throws on the ground under it (night.py) there is: snow gives back four times what the earth does, and the
    fire's and the pool's together left the clearing one white patch, so over snow both are lower than looks.md has them."""
    return dict(sky=sky, haze=haze, world=dict(color=world[0], ground=world[1], strength=world[2]),
                key=dict(color=key[0], strength=key[1]), back=back, fire=fire, lantern=lantern, pool=pool)


def sky(low, mid, high, light, shaft, shade, body, lit):
    """The painted sky (story-v1/src/island/sky.ts), as the screen shows it before the paper comes through (half of it by day, a quarter by
    night), so these are stronger than what is seen: the wash low, in the middle and high; the light's own colour and the shafts';
    a far cloud's shaded base, its body and its lit side."""
    return dict(low=low, mid=mid, high=high, light=light, shaft=shaft, shade=shade, body=body, lit=lit)


SKY = dict(
    day=dict(
        clear=sky("#f0984f", "#efd9b4", "#3a90d0", "#ffbe55", "#fff3d2", "#5a78ba", "#93a9d6", "#fffaf0"),
        rain=sky("#a6b1bb", "#b3bec8", "#8496a8", "#d2d9df", "#e3e7ea", "#6f7e92", "#a1adbb", "#d6dde4"),
        snow=sky("#c0d1e4", "#cddbeb", "#8fb3d8", "#eaf2fa", "#f4f8fc", "#7f9ac0", "#b6c9e1", "#fafcff"),
    ),
    night=dict(
        clear=sky("#41547c", "#1c2949", "#0b1226", "#9fb6e0", "#8fa6cf", "#1c2946", "#43567f", "#93a6c8"),
        rain=sky("#313c4b", "#212a35", "#151b25", "#5d6b7e", "#46525f", "#1d2530", "#35414f", "#566577"),
        snow=sky("#40506c", "#28344c", "#172034", "#8ea0bd", "#63748f", "#25314a", "#475976", "#8194b2"),
    ),
)
LOOKS = dict(
    day=dict(
        clear=look(SKY["day"]["clear"], "#f3dcc0", ("#e6eeff", "#8a6f4e", 1.12), ("#ffd7a0", 1.90), 0.35, 0.75, 0.85),
        rain=look(SKY["day"]["rain"], "#dae0e5", ("#bccadc", "#5d5a50", 1.10), ("#dfe0e4", 1.00), 0.20, 0.40, 0.85),
        snow=look(SKY["day"]["snow"], "#e2ecf6", ("#dde8fb", "#8f97a6", 1.20), ("#fff0de", 1.60), 0.25, 0.30, 0.85, 0.2),
    ),
    night=dict(
        clear=look(SKY["night"]["clear"], "#262b3a", ("#4a63a8", "#20242f", 1.05), ("#b4c9ff", 0.80), 0.95, 1.10, 0.85),
        rain=look(SKY["night"]["rain"], "#262b33", ("#5f7196", "#262830", 1.05), ("#b8c8e6", 0.50), 0.80, 0.60, 0.85),
        snow=look(SKY["night"]["snow"], "#29303f", ("#6f86bd", "#363c4f", 1.10), ("#cddaff", 0.72), 0.95, 0.38, 0.85, 0.2),
    ),
)
# the light from behind by day: its colour, and the way it comes from (island axes)
BACK = dict(color="#fff0d2", way=(-0.25, 0.85, 0.45))
# rain: `tint_by` of the tint, and no facet rougher than `rough`. Snow: whiter, on faces that look up by `cover`; the
# greens under it keep `greens` of their saturation and of their value
# `cloud`: the grey over the weather's cloud, light, since that cloud (world_make_v4.py H5) is painted dark already. `flames`: how
# wide and how high the fire is, down to its embers in snow
WET = dict(rough=0.42, tint_by=0.55, cloud="#d3d9e2")
SNOW = dict(color="#f6f9fe", cover=(0.45, 0.80), greens=(0.72, 0.92), cloud="#eef1f6", flames=(0.78, 0.3))
# it is larger than the one it takes the place of: at 1.8 as wide as that was at 2. `puff`, where the line holds it, is in its own metres.
# `paint`: the power its paint is raised to, so that it comes in pale, as the fair day's clouds are, and is dark only as it rains
CLOUD = dict(scale=1.8, puff=(-0.581, 0.05), paint=dict(clear=0.18, rain=0.62, snow=0.38))
CLOUD_FILE = "cloud__storm.glb"


def write():
    for path in FILES:
        with open(path) as fh:
            d = json.load(fh)
        d["looks"] = dict(LOOKS, back=BACK)
        d["weather"]["look"]["wet"].update(WET)
        d["weather"]["look"]["snow"].update(SNOW)
        d["weather"]["look"]["cloud"].update(CLOUD)
        d["files"]["cloud"] = CLOUD_FILE
        with open(path, "w") as fh:
            json.dump(d, fh, separators=(",", ":"))
        print("WROTE", os.path.normpath(path), os.path.getsize(path), "bytes")


if os.environ.get("GG_LOOKS") == "write":
    write()
