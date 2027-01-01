# Good Goblin site

The website for Good Goblin, a free, open-source virtual tabletop: a homepage whose island hero plays a short film, plus guides, changelog, roadmap and about pages.

- `story-v1/`: the site (Vite, React, three.js with react-three-fiber, GSAP ScrollTrigger, Lenis). This is the only app in the repo.
- `blender/`: the scripts that build the island, the characters and their animation. They need Blender.

## Run

```
cd story-v1
npm install
npm run dev     # http://127.0.0.1:5181
```

`npm run build` type-checks, bundles and writes every page as a file in `dist/client/`. `npm run check` then checks those files: each page's title, description, address, heading and words, and the sitemap. There are no other tests. `npm run preview` serves the build as Cloudflare does, the 404 page included.

## Deploy

The site is static files served by Cloudflare (`story-v1/wrangler.jsonc`), with one small Worker (`story-v1/worker/index.ts`) for the Online and Offline pills on the homepage. A timer runs it every two minutes to ask each live demo whether it is up. It keeps the answer, and when each demo was last online, in a KV store, and the page reads that from `/api/status`.

```
cd story-v1
npm run build
npx wrangler deploy
```

`public/_headers` says how long browsers keep each file. `public/.well-known/security.txt` has an `Expires` date that must be moved on once a year.

## Where things are

In `story-v1/src/`:

- `Home.tsx`: the homepage hero. `Story.tsx`: the story, a film that plays in place when the visitor clicks the play mark on the goblin.
- `island/`: the 3D island and each part of the story on it (docking, chips, table, room).
- `stage/`: the canvas, the camera and the visitor's choices. The film runs on one value, `u`, from 0 to 18, which `stage/clock.ts` moves on in time.
- `hero/film/`: the pencil lines the island is drawn with, and the hero's camera framing.
- `ui/`: the text and controls over the canvas, the film's controls and its last frame.
- `site/`: every other page. All page copy is in `site/content/`; anything marked `sample: true` is a placeholder.

Open `/?island=1` to see the island kit on its own.

## 3D assets

The scripts write to `blender/out/kit/` (not in git). The site loads the copies in `story-v1/public/models/kit/`. `node blender/fetch_kits.mjs` downloads the model packs the scripts need. Each script says how to run it in its first lines.

## 404 art

The 404 page has no 3D on it. The pictures in `story-v1/public/art/404/` are made ahead of time: `story-v1/mockups/404/bake/` photographs the goblin and writes the die's motion, and `story-v1/mockups/404/paint/` paints the camp. Each says how to run it in its first lines. The signpost's boards are a list in `story-v1/src/site/content/notfound.ts`.

## Guide pictures

Each guide is an answer, numbered steps and short questions, written in `story-v1/src/site/content/guides.ts`. Its pictures in `story-v1/public/guides/` are taken from the real Table and Canvas by the capture files in `story-v1/shots/`, one per guide, which need the product's checkout beside this one (`../map-goblin`). They show panels only, never a map. The two config files there say how to run them in their first lines; a run also writes the pictures' sizes to `story-v1/src/site/content/shots.ts`.

A picture can have a clip, which plays in its place unless the visitor asked for less motion. The capture file also photographs every state of the step, and `story-v1/clips/` puts those pictures in order with a pointer on top and renders them. After a run of the capture file, `HYPERFRAMES=<path to the HyperFrames CLI's script> node clips/build.mjs join-a-game`, from `story-v1/`, makes that guide's clips again. It needs the product's checkout (for the capture file), the HyperFrames CLI and ffmpeg.

## Older references

`docs/` is not in git, so code comments that cite a file in `docs/` or a "plan step" point to notes you may not have. The first version of the site (`story/`) and the old pencil film have been removed; they are in the git history up to `6af3b65`.
