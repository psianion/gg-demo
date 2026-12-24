// Bakes the page's paper: one tile that repeats without a seam. It is a smooth drawing paper: a fine, even tooth, the
// same in every direction, and no fibres, dents or side light. Mid-grey where the sheet is level, darker in the tooth's
// hollows and lighter on its tops. styles.css lays it over the page colour (hard-light), so the one tile is white paper
// by day (the hollows show) and dark grey paper by night (the tops show).
//
//   node mockups/paper/bake.mjs      (from story-v1; needs ffmpeg on the path)  ->  public/art/paper.webp
//
// Nothing here is random between runs: the same seed gives the same sheet.
import { deflateSync } from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, statSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const N = 512;
const OUT = join(dirname(fileURLToPath(import.meta.url)), '../../public/art/paper.webp');
/** the tooth, in pixels: how far each grain is softened, and how wide a neighbourhood it is levelled against (which is
 *  what keeps blotches out) */
const TOOTH = { soft: 0.68, level: 1.7 };
/** a breath of softer mottle under it, so the sheet is not a machine's: the same two sizes, and its share */
const MOTTLE = { soft: 2.4, level: 7, share: 0.12 };
/** the tile's contrast: one standard deviation, in parts of the whole range; and where its rare extremes are eased
 *  off, in deviations, so no single speck stands out */
const DEPTH = 0.06;
const EASE = 2.2;

let seed = 20261224;
const rnd = () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const wrap = (i) => ((i % N) + N) % N;

// ---- grain by grain, softened with a bell curve that wraps at the tile's edge
function soften(from, wide) {
  const R = Math.ceil(wide * 3.5), bell = Array.from({ length: 2 * R + 1 }, (_, i) => Math.exp(-((i - R) ** 2) / (2 * wide * wide)));
  const sum = bell.reduce((a, b) => a + b, 0), mid = new Float32Array(N * N), out = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let i = -R; i <= R; i++) mid[y * N + x] += (from[y * N + wrap(x + i)] * bell[i + R]) / sum;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let i = -R; i <= R; i++) out[y * N + x] += (mid[wrap(y + i) * N + x] * bell[i + R]) / sum;
  return out;
}
/** features between the two sizes and nothing else, at a deviation of 1 */
function band({ soft, level }) {
  const grain = Float32Array.from({ length: N * N }, () => rnd() * 2 - 1), a = soften(grain, soft), b = soften(grain, level);
  const v = a.map((x, i) => x - b[i]), dev = Math.sqrt(v.reduce((m, x) => m + x * x, 0) / v.length);
  return v.map((x) => x / dev);
}
const tooth = band(TOOTH), mottle = band(MOTTLE);
const v = tooth.map((x, i) => EASE * Math.tanh((x + mottle[i] * MOTTLE.share) / EASE));

// ---- as a grey PNG, then ffmpeg to WebP
const raw = Buffer.alloc(N * (N + 1));
for (let y = 0; y < N; y++)
  for (let x = 0; x < N; x++) raw[y * (N + 1) + 1 + x] = Math.round(Math.min(1, Math.max(0, 0.5 + v[y * N + x] * DEPTH)) * 255);
const CRC = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n >>> 0;
});
const chunk = (type, data) => {
  const body = Buffer.concat([Buffer.from(type, 'ascii'), data]), out = Buffer.alloc(body.length + 8);
  let c = 0xffffffff;
  for (const byte of body) c = CRC[(c ^ byte) & 0xff] ^ (c >>> 8);
  out.writeUInt32BE(data.length, 0);
  body.copy(out, 4);
  out.writeUInt32BE((c ^ 0xffffffff) >>> 0, body.length + 4);
  return out;
};
const head = Buffer.alloc(13);
head.writeUInt32BE(N, 0);
head.writeUInt32BE(N, 4);
head.set([8, 0, 0, 0, 0], 8); // 8 bits, grey
const png = Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
const dir = mkdtempSync(join(tmpdir(), 'paper-'));
const tmp = join(dir, 'paper.png');
writeFileSync(tmp, png);
if (process.argv.includes('--png')) writeFileSync(OUT.replace(/\.webp$/, '.png'), png);
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', tmp, '-c:v', 'libwebp', '-quality', '86', '-compression_level', '6', OUT]);
rmSync(dir, { recursive: true });
console.log(`${OUT}: ${N} x ${N}, ${(statSync(OUT).size / 1000).toFixed(1)} KB`);
