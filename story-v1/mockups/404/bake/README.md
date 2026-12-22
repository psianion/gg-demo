# 404 sprite bake

Photographs the goblin of `../natural-1-camp.ts` (desktop staging) to transparent sprite sheets, day and night, and writes
the die's shape and motion as numbers. Everything goes to `public/art/404/`.

With the dev server up on 5181, from `story-v1/`:

    node mockups/404/bake/bake.mjs --scratch <folder for PNGs and contact sheets>

Options: `--ppm 320`, `--fps 15`, `--idle-fps 10`, `--crf 30` (lower is finer); these defaults are what the page ships, `--check` (only read back what is there).
Needs Chrome, `ffmpeg` with libaom, and nothing from npm. It ends with its own checks and exits 1 if one fails.

`bake.html?theme=night&act=twenty&t=9.4` shows one moment by hand.

## What the manifest does not say by itself

- A world point (x, y, z) lands at `x * ppm` across and `-(y * cos el - z * sin el) * ppm` down. A crop's `ox, oy` is from
  his root, which stands at `root` = (x, z) on the ground.
- `die.verts` are where the flat faces would meet. The real corners are rounded off at `die.reach` metres.
- A face's `size` is its numeral's height as drawn; `stretch` is how much of that is only lengthening (the 1 and the 20 are
  drawn 1.22 times as long as their own proportions); `at` is the numeral's middle. The 6 and the 9 carry a dot after them.
- `twenty` settles twice: `settledOne` on the 1, `settled` on the 20. `shove` is the first push, `contact` to `release` his
  hands turning it over.
- `twenty` starts as `reroll` does, so it shares those sheets. `reroll20` has a die track of its own and the reroll's goblin.
- `stillFrames` are the frames the two stills were cut from, for their size and place.

The numbers on the die are a table in `bake.ts`, read off the numerals in `d20__c.glb`. If that model changes, so must it.
