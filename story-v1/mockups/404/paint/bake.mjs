// To repaint: node mockups/404/paint/bake.mjs [name ...]   (writes public/art/404/painted/*.webp; no names paints all)
// paint.js runs in a headless Chrome page, so the site's display face and the canvas are the browser's own.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '../../..');
const out = join(root, 'public/art/404/painted');
const font = readFileSync(join(root, 'node_modules/@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-opsz-normal.woff2')).toString('base64');
const names = process.argv.slice(2);
const profile = join(tmpdir(), `paint-${process.pid}`);
mkdirSync(profile, { recursive: true });
mkdirSync(out, { recursive: true });
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  const portFile = join(profile, 'DevToolsActivePort');
  while (!existsSync(portFile)) await sleep(100);
  await sleep(200);
  const port = readFileSync(portFile, 'utf8').split('\n')[0].trim();
  const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0;
  const waiting = new Map();
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    waiting.get(m.id)?.(m);
  };
  const run = (expression) =>
    new Promise((r) => {
      waiting.set(++id, (m) => (m.result?.exceptionDetails ? (console.error(m.result.exceptionDetails.exception?.description), r(null)) : r(m.result?.result?.value)));
      ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } }));
    });
  await run(`(async () => { const f = new FontFace('Display', 'url(data:font/woff2;base64,${font})', { weight: '200 800' }); await f.load(); document.fonts.add(f); })()`);
  await run(readFileSync(join(here, 'paint.js'), 'utf8'));
  for (const name of names.length ? names : await run('Object.keys(PICTURES)')) {
    const url = await run(`PICTURES[${JSON.stringify(name)}]()`);
    if (!url) continue;
    const bytes = Buffer.from(url.split(',')[1], 'base64');
    writeFileSync(join(out, name + '.webp'), bytes);
    console.log(name, (bytes.length / 1024).toFixed(0) + ' KB');
  }
  ws.close();
} finally {
  chrome.kill();
  await sleep(300);
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
