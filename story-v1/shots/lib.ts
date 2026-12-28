// What every guide's capture file shares: how one picture is taken, and how the pictures' sizes reach the page.
// Each guide keeps its own sizes in sizes/<guide>.json, and src/site/content/shots.ts is written again from all
// of them, so retaking one guide's pictures leaves the others' alone.
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import type { BrowserContextOptions, Locator, Page } from '@playwright/test';

export const site = `${import.meta.dirname}/..`;
const kept = `${import.meta.dirname}/sizes`;

/** the app's own background left around a shot, in CSS pixels */
const PAD = 16;
/** how far a ring stands off its control */
const RING = 6;
const WIDEST = 560;

export const LOOK: BrowserContextOptions = { deviceScaleFactor: 2, colorScheme: 'light', reducedMotion: 'reduce' };
export const DESK: BrowserContextOptions = { ...LOOK, viewport: { width: 1280, height: 1200 } };
export const PHONE: BrowserContextOptions = { ...LOOK, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true };

interface Size {
  w: number;
  h: number;
  ring?: { x: number; y: number; w: number; h: number };
}

const part = (n: number) => Math.round(n * 10000) / 10000;

/** The pictures of one guide: `shoot` takes one, `write` hands their sizes to the page once all are taken */
export function guideShots(guide: string) {
  const raw = `${import.meta.dirname}/.out/${guide}`;
  const served = `${site}/public/guides/${guide}`;
  mkdirSync(raw, { recursive: true });
  mkdirSync(served, { recursive: true });
  const sizes: Record<string, Size> = {};

  /** One picture: the box round `around`, `pad` wider on each side, and where the control to press is in it */
  async function shoot(page: Page, name: string, around: Locator[], { ring, pad = PAD }: { ring?: Locator; pad?: number } = {}) {
    await page.mouse.move(0, 0);
    await page.evaluate(async () => {
      (document.activeElement as HTMLElement | null)?.blur();
      await document.fonts.ready;
      await Promise.all(document.getAnimations().filter((a) => a.effect?.getComputedTiming().endTime !== Infinity).map((a) => a.finished.catch(() => {})));
    });
    const boxes = await Promise.all(around.map(async (a) => (await a.boundingBox())!));
    const x = Math.floor(Math.min(...boxes.map((b) => b.x)) - pad);
    const y = Math.floor(Math.min(...boxes.map((b) => b.y)) - pad);
    const w = Math.ceil(Math.max(...boxes.map((b) => b.x + b.width)) + pad) - x;
    const h = Math.ceil(Math.max(...boxes.map((b) => b.y + b.height)) + pad) - y;
    if (w > WIDEST) throw new Error(`${name}: ${w} wide, and a shot is at most ${WIDEST}`);
    await page.screenshot({ path: `${raw}/${name}.png`, clip: { x, y, width: w, height: h }, animations: 'disabled' });
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${raw}/${name}.png`, '-c:v', 'libwebp', '-lossless', '1', `${served}/${name}.webp`]);
    sizes[name] = { w, h };
    if (!ring) return;
    const r = (await ring.boundingBox())!;
    sizes[name].ring = {
      x: part((r.x - RING - x) / w),
      y: part((r.y - RING - y) / h),
      w: part((r.width + 2 * RING) / w),
      h: part((r.height + 2 * RING) / h),
    };
  }

  function write() {
    mkdirSync(kept, { recursive: true });
    writeFileSync(`${kept}/${guide}.json`, `${JSON.stringify(sizes, null, 2)}\n`);
    const guides = readdirSync(kept)
      .filter((f) => f.endsWith('.json'))
      .sort()
      .map((f) => {
        const lines = Object.entries(JSON.parse(readFileSync(`${kept}/${f}`, 'utf8')) as Record<string, Size>).map(([name, s]) => {
          const ring = s.ring && `, ring: { x: ${s.ring.x}, y: ${s.ring.y}, w: ${s.ring.w}, h: ${s.ring.h} }`;
          return `    '${name}': { w: ${s.w}, h: ${s.h}${ring ?? ''} },\n`;
        });
        return `  '${f.slice(0, -5)}': {\n${lines.join('')}  },\n`;
      });
    writeFileSync(`${site}/src/site/content/shots.ts`, `// Written by shots/. Do not edit by hand.\nexport const shots = {\n${guides.join('')}} as const;\n`);
  }

  return { shoot, write };
}
