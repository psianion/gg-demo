// Makes a guide's clips from the plates its capture file took (shots/.out/<guide>/clips/): each clip is its plates
// back to back at their own size, with a pointer that makes each change happen, rendered by HyperFrames to
// public/guides/<guide>/<clip>.mp4, and <clip>.start.webp, the first frame, to show until it plays. From story-v1/:
//
//   HYPERFRAMES=<path to the HyperFrames CLI's script> node clips/build.mjs join-a-game [clip ...]
//
// It needs ffmpeg and ffprobe. All times are in whole frames, so a cut is on the same frame in every render.
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';

const FPS = 30;
/** plates are taken at twice their CSS size, and a clip is as large as its plates */
const SCALE = 2;
const HEAVIEST = 400 * 1024;
/** the sets that are not a guide's: the folder the site serves them from, and how heavy a clip may be */
const SETS = {
  handouts: { folder: 'product/handouts', heaviest: 900 * 1024 },
  familiar: { folder: 'product/familiar', heaviest: 900 * 1024 },
};
/** how hard the film is packed: the first is the CLI's own "looks", and a clip too heavy at one takes the next */
const PACKED = [16, 18, 20, 22];

// how long things take, in frames
const OPEN = 15;
const SETTLE = 8; // the pointer stands still before it presses
const HELD = 3;
const PAUSE = 9; // between one step and the next
const TAPPED = 24; // what a tap did, before the next one
const LAST = 42;
const LEAVE = 15;
const FADE = 12;
/** from one typed character to the next: uneven, as a hand is */
const GAPS = [3, 2, 4, 3, 2, 3, 4, 2];

const here = import.meta.dirname;
const cli = process.env.HYPERFRAMES;
const [guide, ...only] = process.argv.slice(2);
if (!cli || !guide) throw new Error('HYPERFRAMES=<path to the HyperFrames CLI script> node clips/build.mjs <guide> [clip ...]');
const taken = `${here}/../shots/.out/${guide}/clips`;
const { folder = `guides/${guide}`, heaviest = HEAVIEST } = SETS[guide] ?? {};
const served = `${here}/../public/${folder}`;

const ffmpeg = (...args) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...args], { maxBuffer: 2 ** 30 });
const inside = (p, b) => p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h;

/** Every plate is of one even size, and typing changes nothing but the field and the button it turns on */
function checkPlates(name, clip) {
  const dir = `${taken}/${name}`;
  const files = readdirSync(dir).filter((f) => f.endsWith('.png'));
  const [w, h] = [clip.w * SCALE, clip.h * SCALE];
  for (const f of files) {
    const png = readFileSync(`${dir}/${f}`);
    const size = [png.readUInt32BE(16), png.readUInt32BE(20)];
    if (size[0] !== w || size[1] !== h || w % 2 || h % 2) throw new Error(`${name}/${f}: ${size.join('x')}, not ${w}x${h}`);
  }
  const pixels = (f) => ffmpeg('-i', `${dir}/${f}`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-');
  let before = clip.open;
  for (const b of clip.beats) {
    if (b.kind === 'type') {
      // a field's outline stands a few pixels off it
      const mayChange = [b.field, b.wakes].map((r) => ({ x: r.x - 5, y: r.y - 5, w: r.w + 10, h: r.h + 10 }));
      for (const f of b.plates) {
        const [was, now] = [pixels(before), pixels(f)];
        for (let i = 0; i < now.length; i++) {
          if (was[i] === now[i]) continue;
          const p = { x: (Math.floor(i / 3) % w) / SCALE, y: Math.floor(i / 3 / w) / SCALE };
          if (!mayChange.some((r) => inside(p, r))) throw new Error(`${name}/${f}: changed at ${p.x}, ${p.y}, outside the field`);
        }
        before = f;
      }
    } else before = b.left ?? b.after ?? b.down;
  }
  return files.length;
}

/** When each plate comes on and where the pointer is: `cuts` of plates, `moves` as lines of the clip's timeline */
function direct(clip) {
  const touch = clip.beats.some((b) => b.kind === 'tap');
  const cuts = [{ f: 0, plate: clip.open }];
  const moves = [];
  const px = (p) => `x: ${+(p.x * SCALE).toFixed(2)}, y: ${+(p.y * SCALE).toFixed(2)}`;
  const at = (f) => f / FPS;
  const cut = (f, plate) => cuts.push({ f, plate });
  const set = (f, what) => moves.push(`tl.set("#pointer", { ${what} }, ${at(f)});`);

  /** a point outside the frame, past the nearer of its right and bottom edges */
  const outside = (p) =>
    clip.w - p.x <= clip.h - p.y ? { x: clip.w + 24, y: p.y + 90 } : { x: p.x + 90, y: clip.h + 24 };
  /** moves the pointer and gives back, for a box, the first frame on which its tip is in (or out of) it */
  function travel(f, frames, from, to, ease) {
    moves.push(`tl.fromTo("#pointer", { ${px(from)} }, { ${px(to)}, duration: ${frames / FPS}, ease: "${ease}", immediateRender: false }, ${at(f)});`);
    const way = { 'power3.out': (t) => 1 - (1 - t) ** 4, 'power2.in': (t) => t ** 3 }[ease];
    return (box, within) => {
      for (let i = 0; i <= frames; i++) {
        const k = way(i / frames);
        if (inside({ x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k }, box) === within) return f + i;
      }
      return f + frames;
    };
  }

  let f = OPEN;
  let pointer = null; // where it is, once it is in the frame
  let over = null; // the control it is still on, with the plate of it gone
  if (!touch) set(0, `${px(outside(clip.beats.find((b) => b.at).at))}, scale: 1`);

  clip.beats.forEach((b, n) => {
    const last = n === clip.beats.length - 1;
    if (b.kind === 'type') {
      b.plates.forEach((plate, i) => {
        cut(f, plate);
        f += GAPS[i % GAPS.length];
      });
      f += PAUSE;
    } else if (b.kind === 'tap') {
      set(f, `${px(b.at)}, opacity: 0.35`);
      f += SETTLE;
      cut(f, b.down);
      set(f, 'scale: 0.8');
      f += HELD;
      cut(f, b.after);
      set(f, 'opacity: 0, scale: 1');
      if (!last) f += TAPPED;
    } else if (b.kind === 'change') {
      cut(f, b.after);
      over = null;
      if (!last) f += TAPPED;
    } else {
      const from = pointer ?? outside(b.at);
      const frames = Math.round(Math.min(27, 21 + Math.hypot(b.at.x - from.x, b.at.y - from.y) / 50));
      const when = travel(f, frames, from, b.at, 'power3.out');
      const on = when(b.control, true);
      if (over && when(over.control, false) < on) cut(when(over.control, false), over.plate);
      cut(on, b.hover);
      f += frames + SETTLE;
      cut(f, b.down);
      set(f, 'scale: 0.9');
      if (b.kind === 'drag') {
        for (const p of b.path) {
          f += 1;
          cut(f, p.plate);
          set(f, px(p));
        }
        f += 1;
      } else f += HELD;
      if (b.after) cut(f, b.after);
      set(f, 'scale: 1');
      pointer = b.path?.at(-1) ?? b.at;
      over = b.left ? { control: b.control, plate: b.left } : null;
      if (!last) f += PAUSE;
    }
  });

  f += LAST;
  // one press near an edge comes out a frame or so under the shortest clip: its last state stays on for those
  f = Math.max(f, 4 * FPS - (touch ? 0 : LEAVE) - FADE - 1);
  if (!touch) {
    const gone = travel(f, LEAVE, pointer, outside(pointer), 'power2.in');
    if (over) cut(gone(over.control, false), over.plate);
    f += LEAVE;
  }
  // the first plate comes back over the last, and is all there is on the last frame: the loop has no seam
  moves.push(`tl.fromTo("#again", { opacity: 0 }, { opacity: 1, duration: ${FADE / FPS}, ease: "none" }, ${at(f)});`);
  const fade = f;
  f += FADE + 1;
  if (f < 4 * FPS || f > 9 * FPS) throw new Error(`${f / FPS} s long, and a clip is 4 to 9`);
  return { touch, cuts, moves, fade, frames: f };
}

function page(clip, { touch, cuts, moves, fade, frames }) {
  const [w, h] = [clip.w * SCALE, clip.h * SCALE];
  const timed = (from, to) => `data-start="${from / FPS}" data-duration="${(to - from) / FPS}"`;
  // the later of two plates lies on top, so there is never a gap between them
  const plates = cuts.map(
    ({ f, plate }, i) =>
      `      <img id="plate-${i}" class="clip plate" ${timed(f, cuts[i + 1]?.f ?? frames)} data-track-index="0" src="assets/${plate}" alt="" />`,
  );
  const pointer = touch ? '<div id="pointer" class="dot"></div>' : `<div id="pointer" data-layout-allow-overflow>${readFileSync(`${here}/cursor.svg`, 'utf8').trim()}</div>`;
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${w}, height=${h}" />
    <script src="assets/gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${w}px; height: ${h}px; overflow: hidden; background: #fff; }
      #root { position: relative; width: ${w}px; height: ${h}px; overflow: hidden; }
      .plate { position: absolute; left: 0; top: 0; width: ${w}px; height: ${h}px; }
      #pointer { position: absolute; left: 0; top: 0; width: 36px; height: 56px; transform-origin: 0 0; }
      #pointer svg { display: block; overflow: visible; }
      #pointer.dot { left: -22px; top: -22px; width: 44px; height: 44px; border-radius: 50%; background: #222222; opacity: 0; transform-origin: 50% 50%; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${frames / FPS}" data-width="${w}" data-height="${h}">
${plates.join('\n')}
      ${pointer}
      <img id="again" class="clip plate" ${timed(fade, frames)} data-track-index="1" src="assets/${clip.open}" alt="" />
    </div>
    <script>
      const tl = gsap.timeline({ paused: true });
      ${moves.join('\n      ')}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
`;
}

for (const name of readdirSync(taken)) {
  if (only.length && !only.includes(name)) continue;
  const clip = JSON.parse(readFileSync(`${taken}/${name}/clip.json`, 'utf8'));
  const count = checkPlates(name, clip);
  const film = direct(clip);

  const project = `${here}/.out/${guide}/${name}`;
  rmSync(project, { recursive: true, force: true });
  mkdirSync(`${project}/assets`, { recursive: true });
  for (const f of new Set(film.cuts.map((c) => c.plate))) copyFileSync(`${taken}/${name}/${f}`, `${project}/assets/${f}`);
  copyFileSync(`${here}/../node_modules/gsap/dist/gsap.min.js`, `${project}/assets/gsap.min.js`);
  for (const f of ['hyperframes.json', 'package.json']) copyFileSync(`${here}/${f}`, `${project}/${f}`);
  writeFileSync(`${project}/index.html`, page(clip, film));

  const run = (...args) => execFileSync(process.execPath, [cli, ...args], { cwd: project, encoding: 'utf8', stdio: 'pipe', maxBuffer: 2 ** 26 });
  let found;
  try {
    found = run('check', '--json');
  } catch (e) {
    found = e.stdout; // it exits with an error when it finds one
  }
  writeFileSync(`${project}/check.json`, found);
  const said = JSON.parse(found);
  if (!said.ok) throw new Error(`${name}: HyperFrames found errors, see ${project}/check.json`);

  const crf = PACKED.find((n) => {
    run('render', '--quality', 'looks', `--crf=${n}`, '-o', 'raw.mp4', '--skill=hyperframes', '--quiet');
    return statSync(`${project}/raw.mp4`).size <= heaviest;
  });
  if (!crf) throw new Error(`${name}: over ${heaviest} bytes however it is packed`);
  // what a browser needs to start goes to the front of the file
  ffmpeg('-i', `${project}/raw.mp4`, '-c', 'copy', '-movflags', '+faststart', `${served}/${name}.mp4`);
  ffmpeg('-i', `${taken}/${name}/${clip.open}`, '-c:v', 'libwebp', '-lossless', '1', `${served}/${name}.start.webp`);
  const bytes = statSync(`${served}/${name}.mp4`).size;
  console.log(`${name}: ${clip.w}x${clip.h}, ${(film.frames / FPS).toFixed(2)} s, ${Math.round(bytes / 1024)} KB, ${count} plates, CRF ${crf}`);
}
