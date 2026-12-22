// Bakes the goblin's 404 performance to sprite sheets and one manifest, then checks what it wrote. See README.md.
//
//   node mockups/404/bake/bake.mjs [--ppm 320] [--fps 15] [--idle-fps 10] [--crf 30] [--check]
//                                  [--site http://127.0.0.1:5181] [--scratch <folder>]
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync, existsSync, rmSync, readdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { inflateSync, deflateSync, crc32 } from 'node:zlib';

const args = process.argv.slice(2);
const opt = (name, fallback) => (args.includes(`--${name}`) ? args[args.indexOf(`--${name}`) + 1] : fallback);
const PPM = +opt('ppm', 320), FPS = +opt('fps', 15), IDLE_FPS = +opt('idle-fps', 10), CRF = opt('crf', '30');
const SITE = opt('site', 'http://127.0.0.1:5181');
const OUT = join(dirname(fileURLToPath(import.meta.url)), '../../../public/art/404');
const SCRATCH = opt('scratch', join(tmpdir(), 'goblin-404-bake'));
const SHEET = 2048;
const THEMES = ['day', 'night'], PAPER = { day: [247, 245, 240], night: [21, 23, 28] };
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
mkdirSync(OUT, { recursive: true });
mkdirSync(SCRATCH, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- the page in a headless Chrome
async function open() {
  const profile = join(tmpdir(), `bake-profile-${process.pid}`);
  mkdirSync(profile, { recursive: true });
  const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=900,900', 'about:blank'], { stdio: 'ignore' });
  const close = async () => {
    chrome.kill();
    await sleep(400);
    try { rmSync(profile, { recursive: true, force: true }); } catch {}
  };
  try {
    const portFile = join(profile, 'DevToolsActivePort');
    for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
    const port = readFileSync(portFile, 'utf8').split('\n')[0].trim();
    const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page');
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    const waiting = new Map();
    let id = 0, broke = '';
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.method === 'Runtime.exceptionThrown') broke = m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text;
      waiting.get(m.id)?.(m);
      waiting.delete(m.id);
    };
    const send = (method, params = {}) => new Promise((res) => { waiting.set(++id, res); ws.send(JSON.stringify({ id, method, params })); });
    const run = async (expression) => {
      const { result } = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
      if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
      return result.result.value;
    };
    await send('Runtime.enable');
    await send('Network.enable');
    await send('Network.setBlockedURLs', { urls: ['*/@vite/client*'] }); // or a file saved elsewhere reloads the page mid-bake
    await send('Page.navigate', { url: `${SITE}/mockups/404/bake/bake.html?ppm=${PPM}` });
    for (let i = 0; i < 200 && !(await run("document.documentElement.dataset.ready === '1'")); i++) {
      if (broke) throw new Error(broke);
      await sleep(200);
    }
    return { run, close };
  } catch (e) {
    await close();
    throw e;
  }
}

// ---- pictures: { w, h, px } with four straight bytes a pixel
function png({ w, h, px }, file) {
  const rows = Buffer.alloc(h * (w * 4 + 1));
  for (let y = 0; y < h; y++) px.copy(rows, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  const chunk = (type, data) => {
    const b = Buffer.alloc(data.length + 12);
    b.writeUInt32BE(data.length);
    b.write(type, 4, 'latin1');
    data.copy(b, 8);
    b.writeUInt32BE(crc32(b.subarray(4, data.length + 8)), data.length + 8);
    return b;
  };
  const head = Buffer.alloc(13);
  head.writeUInt32BE(w);
  head.writeUInt32BE(h, 4);
  head.set([8, 6], 8);
  writeFileSync(file, Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', head), chunk('IDAT', deflateSync(rows, { level: 4 })), chunk('IEND', Buffer.alloc(0))]));
}
const blank = (w, h) => ({ w, h, px: Buffer.alloc(w * h * 4) });
const paste = (to, from, x, y) => {
  for (let r = 0; r < from.h; r++) from.px.copy(to.px, ((y + r) * to.w + x) * 4, r * from.w * 4, (r + 1) * from.w * 4);
};
/** the same picture: a held pose comes out byte for byte, give or take a rounding */
function same(a, b) {
  if (a.box.some((n, i) => n !== b.box[i])) return false;
  for (let i = 0; i < a.px.length; i++) if (Math.abs(a.px[i] - b.px[i]) > 2) return false;
  return true;
}
/** the clear pixels take the colour of the drawn ones nearest, coarser with distance, so that the encoder has no edge of
 *  black to smear into his outline */
function spread({ w, h, px }) {
  const levels = [];
  let now = { w, h, c: new Float32Array(w * h * 4) };
  for (let i = 0; i < px.length; i += 4) {
    const a = px[i + 3] / 255;
    for (let k = 0; k < 3; k++) now.c[i + k] = px[i + k] * a;
    now.c[i + 3] = a;
  }
  for (;;) {
    levels.push(now);
    if (now.w === 1 && now.h === 1) break;
    const n = { w: Math.ceil(now.w / 2), h: Math.ceil(now.h / 2) };
    n.c = new Float32Array(n.w * n.h * 4);
    for (let y = 0; y < now.h; y++) for (let x = 0; x < now.w; x++) for (let k = 0; k < 4; k++) n.c[((y >> 1) * n.w + (x >> 1)) * 4 + k] += now.c[(y * now.w + x) * 4 + k] / 4;
    now = n;
  }
  for (let l = levels.length - 2; l >= 0; l--) {
    const a = levels[l], b = levels[l + 1];
    for (let y = 0; y < a.h; y++) for (let x = 0; x < a.w; x++) {
      const i = (y * a.w + x) * 4, j = ((y >> 1) * b.w + (x >> 1)) * 4, need = 1 - Math.min(1, a.c[i + 3]);
      if (!need || !b.c[j + 3]) continue;
      for (let k = 0; k < 4; k++) a.c[i + k] += (b.c[j + k] / b.c[j + 3]) * need;
    }
  }
  const rgb = Buffer.alloc(w * h * 3), alpha = Buffer.alloc(w * h), c = levels[0].c;
  for (let i = 0; i < w * h; i++) {
    for (let k = 0; k < 3; k++) rgb[i * 3 + k] = Math.min(255, Math.round(px[i * 4 + 3] === 255 ? px[i * 4 + k] : c[i * 4 + k] / c[i * 4 + 3]));
    alpha[i] = px[i * 4 + 3];
  }
  return { rgb, alpha };
}
function ffmpeg(list) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...list], { encoding: 'utf8' });
  if (r.status) throw new Error(`ffmpeg: ${r.stderr.slice(-800)}`);
}
/** AVIF holds the colour and the alpha as two pictures; the alpha without loss, or clear pixels come back tinted */
function avif(image, file) {
  const { rgb, alpha } = spread(image), a = join(SCRATCH, 'colour.raw'), b = join(SCRATCH, 'alpha.raw'), size = `${image.w}x${image.h}`;
  writeFileSync(a, rgb);
  writeFileSync(b, alpha);
  ffmpeg(['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', size, '-i', a, '-f', 'rawvideo', '-pix_fmt', 'gray', '-color_range', 'pc', '-s', size, '-i', b,
    '-filter_complex', '[0:v]scale=out_color_matrix=bt709:out_range=pc:flags=accurate_rnd+full_chroma_int,format=yuv444p,setparams=range=pc:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709[c];[1:v]format=gray,setparams=range=pc[a]',
    '-map', '[c]', '-map', '[a]', '-c:v', 'libaom-av1', '-still-picture', '1', '-cpu-used', '4', '-row-mt', '1', '-crf:v:0', CRF, '-crf:v:1', '0', '-aom-params:v:1', 'lossless=1:tune-content=screen', '-b:v', '0', '-frames:v', '1', file]);
}

const name = (theme, i) => `goblin-${theme}-${String(i).padStart(2, '0')}.avif`;
const kb = (n) => `${(n / 1024).toFixed(0)} KB`;

async function bake(page) {
  const facts = await page.run('__bake.facts()');
  console.log('graphics card:', facts.card);
  if (facts.size[0] !== facts.size[1]) throw new Error(`the canvas came out ${facts.size[0]} wide, not ${facts.size[1]}`);
  const shoot = async (theme, act, t, box) => {
    const r = await page.run(`__bake.shoot('${theme}','${act}',${t}${box ? `,${JSON.stringify(box)}` : ''})`);
    return { box: r.box, own: r.own, root: r.root, w: r.box[2], h: r.box[3], px: inflateSync(Buffer.from(r.data, 'base64')) };
  };
  const { acts } = facts;
  const alike = acts.reroll.performance === acts.reroll2.performance && JSON.stringify(acts.reroll.die) === JSON.stringify(acts.reroll2.die);
  if (!alike) throw new Error('the second reroll is no longer the first again: bake it as its own act');
  // from the 20 only the die should differ
  let apart = 0;
  for (let i = 0; i < 120; i += 6) if (!same(await shoot('day', 'reroll', i / FPS), await shoot('day', 'reroll20', i / FPS))) apart++;
  if (apart) throw new Error(`he differs between reroll and reroll20 in ${apart} frames`);

  // ---- every step of every act by day; a picture seen before in its act is not kept again
  const kept = [], groups = {};
  const film = [['idle', facts.loop * IDLE_FPS, IDLE_FPS], ...['opening', 'reroll', 'twenty'].map((a) => [a, Math.round(acts[a].duration * FPS) + 1, FPS])];
  let off = 0;
  for (const [act, count, fps] of film) {
    const g = (groups[act] = { frames: [], root: [] });
    // the third reroll begins as the others do, and always comes after them: that much it takes from their sheets
    const pool = act === 'twenty' ? [...new Set(groups.reroll.frames)] : [];
    for (let i = 0; i < count; i++) {
      const shot = await shoot('day', act, i / fps);
      g.root.push(shot.root);
      let at = pool.findLast((k) => same(kept[k].day, shot));
      if (at === undefined) {
        at = kept.push({ act, t: i / fps, day: shot }) - 1;
        pool.push(at);
        kept[at].night = await shoot('night', act, i / fps, shot.box);
        if (kept[at].night.own.some((n, k) => n !== shot.box[k])) throw new Error(`${act} at ${i / fps}: the night picture is cut differently`);
      } else if (!same(kept[at].night, await shoot('night', act, i / fps, shot.box))) off++;
      g.frames.push(at);
    }
    console.log(act, count, 'steps,', kept.filter((k) => k.act === act).length, 'pictures of its own');
  }
  console.log('repeats by day that differ by night:', off);

  // ---- on to sheets in rows, each act from a new sheet
  const sheets = [];
  let act = '', x, y, row;
  for (const k of kept) {
    const { w, h } = k.day, wide = w + (w & 1), high = h + (h & 1);
    if (k.act === act && x + wide > SHEET) [x, y, row] = [0, y + row, 0];
    if (k.act !== act || y + high > SHEET) {
      sheets.push({ act: k.act, w: 0, h: 0 });
      [act, x, y, row] = [k.act, 0, 0, 0];
    }
    const s = sheets.at(-1);
    k.frame = [sheets.length - 1, x, y, w, h, k.day.box[0], k.day.box[1]];
    x += wide;
    row = Math.max(row, high);
    s.w = Math.max(s.w, x);
    s.h = Math.max(s.h, y + row);
  }
  for (const f of readdirSync(OUT)) if (/^(goblin|still)-/.test(f)) rmSync(join(OUT, f));
  for (const theme of THEMES)
    sheets.forEach((s, i) => {
      const image = blank(s.w, s.h);
      for (const k of kept) if (k.frame[0] === i) paste(image, k[theme], k.frame[1], k.frame[2]);
      png(image, join(SCRATCH, name(theme, i).replace('avif', 'png')));
      avif(image, join(OUT, name(theme, i)));
    });

  const at = (a) => groups[a].frames[Math.round(acts[a].cues.punch * FPS)];
  const stillFrames = { one: at('opening'), twenty: at('twenty') }, stills = {};
  for (const theme of THEMES) {
    stills[theme] = {};
    for (const [which, k] of Object.entries(stillFrames)) {
      const file = (stills[theme][which] = `still-${which}-${theme}.webp`), tmp = join(SCRATCH, 'still.png');
      const { rgb, alpha } = spread(kept[k][theme]), { w, h } = kept[k].day, px = Buffer.alloc(w * h * 4);
      for (let i = 0; i < w * h; i++) px.set([rgb[i * 3], rgb[i * 3 + 1], rgb[i * 3 + 2], alpha[i]], i * 4);
      png({ w, h, px }, tmp);
      ffmpeg(['-i', tmp, '-c:v', 'libwebp', '-pix_fmt', 'yuva420p', '-quality', '92', '-frames:v', '1', join(OUT, file)]);
    }
  }

  const entry = (a) => {
    const { die, cues, says, endsIdleAt } = acts[a];
    const film = a === 'reroll20' ? { goblin: 'reroll' } : { fps: FPS, frames: groups[a].frames, root: groups[a].root, sheets: [...new Set(groups[a].frames.map((k) => kept[k].frame[0]))].sort((p, q) => p - q) };
    return { duration: +acts[a].duration.toFixed(4), ...film, die, cues, says, ...(a === 'reroll' ? { says2: acts.reroll2.says } : {}), endsIdleAt, value: a === 'twenty' ? 20 : 1 };
  };
  writeFileSync(join(OUT, 'manifest.json'), JSON.stringify({
    version: 1, el: facts.el, ppm: PPM, die: facts.die,
    sheets: Object.fromEntries(THEMES.map((t) => [t, sheets.map((_, i) => name(t, i))])),
    stills, stillFrames,
    frames: kept.map((k) => k.frame),
    idle: { fps: IDLE_FPS, frames: groups.idle.frames, root: groups.idle.root[0], duration: facts.loop, sheets: [...new Set(groups.idle.frames.map((k) => kept[k].frame[0]))] },
    acts: Object.fromEntries(['opening', 'reroll', 'twenty', 'reroll20'].map((a) => [a, entry(a)])),
  }));
}

/** read it all back as a player would */
async function check(page) {
  const m = JSON.parse(readFileSync(join(OUT, 'manifest.json'), 'utf8')), wrong = [];
  const must = (ok, what) => ok || wrong.push(what);
  must(m.die.verts.length === 12 && m.die.faces.length === 20 && new Set(m.die.faces.map((f) => f.n)).size === 20, 'the die has its corners, faces and numbers');
  const turn = ([x, y, z, w], [a, b, c]) => {
    const p = y * c - z * b, q = z * a - x * c, r = x * b - y * a;
    return [a + 2 * (w * p + y * r - z * q), b + 2 * (w * q + z * p - x * r), c + 2 * (w * r + x * q - y * p)];
  };
  const middle = (f) => [0, 1, 2].map((k) => f.v.reduce((s, i) => s + m.die.verts[i][k], 0) / 3);
  for (const f of m.die.faces) {
    const [a, b, c] = f.v.map((i) => m.die.verts[i]), u = b.map((n, i) => n - a[i]), v = c.map((n, i) => n - a[i]), n = middle(f);
    must((u[1] * v[2] - u[2] * v[1]) * n[0] + (u[2] * v[0] - u[0] * v[2]) * n[1] + (u[0] * v[1] - u[1] * v[0]) * n[2] > 0, `face ${f.n} is counter-clockwise`);
    must(Math.abs(Math.hypot(...f.up) - 1) < 1e-4 && Math.abs(f.up.reduce((s, x, i) => s + x * n[i], 0)) < 1e-3, `face ${f.n}: its up is a unit vector in its plane`);
    const opposite = m.die.faces.find((o) => middle(o).every((x, i) => Math.abs(x + n[i]) < 1e-2));
    must(opposite?.n === 21 - f.n, `face ${f.n} and its opposite make 21`);
  }
  for (const [a, act] of Object.entries(m.acts)) {
    const film = act.goblin ? m.acts[act.goblin] : act, steps = Math.round(act.duration * film.fps + 1e-3) + 1; // durations are written rounded: a half step must not fall the other way
    must(film.frames.length === steps && film.root.length === steps, `${a}: ${steps} steps`);
    must(film.frames.every((k) => m.frames[k] && film.sheets.includes(m.frames[k][0])), `${a}: its frames are on its sheets`);
    const n = Math.round(act.duration * 60) + 1;
    must(act.die.pos.length === n && act.die.quat.length === n, `${a}: ${n} die samples`);
    must(act.die.quat.every((q) => Math.abs(Math.hypot(...q) - 1) < 1e-4), `${a}: unit quaternions`);
    const end = act.die.quat.at(-1), top = m.die.faces.map((f) => [turn(end, middle(f))[1], f]).sort((p, q) => q[0] - p[0])[0][1], up = turn(end, top.up);
    must(top.n === act.value, `${a}: ends on ${act.value}, not ${top.n}`);
    must(up[2] < -0.999, `${a}: the number stands upright to us`);
    must(Math.abs(act.die.pos.at(-1)[1] - m.die.restY) < 0.01, `${a}: at rest on the ground, ${act.die.pos.at(-1)}`);
  }
  must(m.idle.frames.length === m.idle.duration * m.idle.fps && m.idle.frames.every((k) => m.frames[k]), 'the idle loop');

  // ---- the sheets as Chrome decodes them, against what went in
  const art = {}, bytes = {};
  for (const theme of THEMES) {
    art[theme] = [];
    bytes[theme] = m.sheets[theme].map((f) => statSync(join(OUT, f)).size);
    let most = 0, total = 0, count = 0, dirty = 0;
    for (const [i, file] of m.sheets[theme].entries()) {
      const r = await page.run(`__bake.decode('/art/404/${file}')`), got = { w: r.w, h: r.h, px: inflateSync(Buffer.from(r.data, 'base64')) };
      art[theme].push(got);
      must(r.w <= SHEET && r.h <= SHEET, `${file} is too large`);
      m.frames.forEach((f, k) => f[0] === i && must(f[1] >= 0 && f[2] >= 0 && f[1] + f[3] <= r.w && f[2] + f[4] <= r.h, `frame ${k} is inside ${file}`));
      const raw = join(SCRATCH, 'was.raw');
      ffmpeg(['-i', join(SCRATCH, file.replace('avif', 'png')), '-f', 'rawvideo', '-pix_fmt', 'rgba', raw]);
      const was = readFileSync(raw);
      // the error that shows: both laid on the theme's paper
      for (let p = 0; p < was.length; p += 4) {
        const a = was[p + 3], b = got.px[p + 3];
        if (!a && !b) continue;
        if (!a && b > 3) dirty++;
        count++;
        for (let k = 0; k < 3; k++) {
          const e = Math.abs((was[p + k] * a + PAPER[theme][k] * (255 - a) - got.px[p + k] * b - PAPER[theme][k] * (255 - b)) / 255);
          total += e / 3;
          if (e > most) most = e;
        }
      }
      must(got.px[(r.w * 1 + 1) * 4 + 3] === 0, `${file}: a clear pixel has alpha 0`);
    }
    console.log(`${theme}: ${kb(bytes[theme].reduce((a, b) => a + b, 0))} in ${bytes[theme].length} sheets; error on the paper, mean ${(total / count).toFixed(2)}, most ${most.toFixed(0)} of 255; clear pixels that came back tinted: ${dirty}`);
    for (const a of ['idle', 'opening', 'reroll', 'twenty']) {
      const film = a === 'idle' ? m.idle : m.acts[a];
      console.log(`  ${a}: ${film.frames.length} steps, ${new Set(film.frames).size} pictures, sheets ${film.sheets} = ${kb(film.sheets.reduce((s, i) => s + bytes[theme][i], 0))}`);
      contact(film.frames.filter((_, i) => i % 4 === 0).map((k) => m.frames[k]), art[theme], theme, join(SCRATCH, `contact-${a}-${theme}.png`), m.ppm);
    }
  }
  for (const [a, act] of Object.entries(m.acts)) console.log(a, act.duration, 'ends in the idle at', act.endsIdleAt, JSON.stringify(act.cues));
  console.log('manifest', kb(statSync(join(OUT, 'manifest.json')).size), wrong.length ? `WRONG:\n${wrong.slice(0, 20).join('\n')}` : 'and every check passes');
  if (wrong.length) process.exitCode = 1;
}
/** frames in order on the theme's paper, a third of their size */
function contact(frames, art, theme, file, ppm) {
  const DOWN = 3, W = Math.round((2.2 * ppm) / DOWN), H = Math.round((1.9 * ppm) / DOWN), cols = 7, rows = Math.ceil(frames.length / cols);
  const image = blank(cols * W, rows * H);
  for (let i = 0; i < image.px.length; i += 4) image.px.set([...PAPER[theme], 255], i);
  frames.forEach(([s, x, y, w, h, ox, oy], n) => {
    const left = (n % cols) * W + Math.round(W / 2), top = Math.floor(n / cols) * H + Math.round(H * 0.85), src = art[s];
    const sum = new Map();
    for (let r = 0; r < h; r++) for (let c = 0; c < w; c++) {
      const i = ((y + r) * src.w + x + c) * 4, a = src.px[i + 3] / 255;
      if (!a) continue;
      const o = ((top + Math.floor((oy + r) / DOWN)) * image.w + left + Math.floor((ox + c) / DOWN)) * 4;
      if (o < 0 || o >= image.px.length) continue;
      const v = sum.get(o) ?? sum.set(o, [0, 0, 0]).get(o);
      for (let k = 0; k < 3; k++) v[k] += ((src.px[i + k] - PAPER[theme][k]) * a) / DOWN ** 2;
    }
    for (const [o, v] of sum) for (let k = 0; k < 3; k++) image.px[o + k] = Math.max(0, Math.min(255, Math.round(image.px[o + k] + v[k])));
  });
  png(image, file);
}

const page = await open();
try {
  if (!args.includes('--check')) await bake(page);
  await check(page);
  console.log('contact sheets in', SCRATCH);
} finally {
  await page.close();
}
process.exit();
