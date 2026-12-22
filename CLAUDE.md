# Good Goblin site

The website for Good Goblin, a free, open-source virtual tabletop. `README.md` has the folder map; read it first.

## Working here

- `story-v1/` is the only app. Run every npm command from there: `npm run dev` (http://127.0.0.1:5181), `npm run build`.
- `npm run build` type-checks and bundles. It is the only automated check, so also open the page and scroll the story to the end card after changing anything it uses.
- Check visual changes at phone width as well as desktop.

## Things that are easy to get wrong

- The scroll story runs on one value, `u`, from 0 to 18. What is on screen should follow from `u` and the visitor's choices in `stage/state.ts`.
- Files in `story-v1/public/models/kit/` are exported by the scripts in `blender/`. Don't edit them by hand; `manifest.json` names the models, so a file that no code mentions may still be in use.
- `hero/film/` is not the old film. It holds the pencil lines the island is drawn with and the hero's camera framing, and both are in use.
- Page copy lives in `site/content/`. `sample: true` marks a placeholder; remove the flag only when the real text or link is in.
- There is no waitlist and no beta date: every call to action is the Discord invite in `site/content/links.ts`.
- `docs/` is not in git. Comments that cite a file in `docs/` or a "plan step" point to notes you may not have.
