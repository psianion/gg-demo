// What every guide's capture file shares: how one picture is taken, how a clip's plates are, and how their sizes
// reach the page. Each guide keeps its own sizes in sizes/<guide>.json, and src/site/content/shots.ts is written
// again from all of them, so retaking one guide's pictures leaves the others' alone.
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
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

interface Point {
  x: number;
  y: number;
}

interface Box extends Point {
  w: number;
  h: number;
}

interface Size {
  w: number;
  h: number;
  ring?: Box;
  /** the size of the clip that plays in the picture's place */
  clip?: { w: number; h: number };
}

/**
 * What happens in a clip, in order, each step with its plates: pictures of the clip's one box. Boxes and points
 * are in CSS pixels from that box's corner. clips/build.mjs makes the film from these.
 */
type Beat =
  /** a plate for each character. `wakes`: the button that turns on as the field fills */
  | { kind: 'type'; field: Box; wakes: Box; plates: string[] }
  /** the pointer over the control, its button held down, what the product did, and the same with the pointer gone. The last two are left out where the press leaves the page, and the last where the pointer stays */
  | { kind: 'press'; control: Box; at: Point; hover: string; down: string; after?: string; left?: string }
  /** the same, with a plate for every point the held pointer goes through */
  | { kind: 'drag'; control: Box; at: Point; hover: string; down: string; path: (Point & { plate: string })[]; after: string; left: string }
  /** a finger held down, then what the product did */
  | { kind: 'tap'; at: Point; down: string; after: string }
  /** the product changed without a press */
  | { kind: 'change'; after: string };

const part = (n: number) => Math.round(n * 10000) / 10000;

/** The box round all of `around`, `pad` wider on each side, in whole pixels */
async function boxOf(around: Locator[], pad: number): Promise<Box> {
  const boxes = await Promise.all(around.map(async (a) => (await a.boundingBox())!));
  const x = Math.floor(Math.min(...boxes.map((b) => b.x)) - pad);
  const y = Math.floor(Math.min(...boxes.map((b) => b.y)) - pad);
  const w = Math.ceil(Math.max(...boxes.map((b) => b.x + b.width)) + pad) - x;
  const h = Math.ceil(Math.max(...boxes.map((b) => b.y + b.height)) + pad) - y;
  return { x, y, w, h };
}

/** Where the pointer presses a control: its lower right, past the end of its words */
const spotOn = (control: Locator): Promise<Point> =>
  control.evaluate((el) => {
    const r = el.getBoundingClientRect();
    const texts = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const words = document.createRange();
    let end = r.left + (r.width * 2) / 3;
    while (texts.nextNode()) {
      words.selectNodeContents(texts.currentNode);
      end = Math.max(end, words.getBoundingClientRect().right);
    }
    return { x: (end + r.right) / 2, y: r.top + r.height * 0.78 };
  });

/** The pictures of one guide: `shoot` takes one, `film` takes a clip's plates, `write` hands their sizes to the page once all are taken. `folder`: where the site serves them from. `widest`: how wide a picture or a clip may be */
export function guideShots(guide: string, { folder = `guides/${guide}`, widest = WIDEST } = {}) {
  const raw = `${import.meta.dirname}/.out/${guide}`;
  const served = `${site}/public/${folder}`;
  mkdirSync(raw, { recursive: true });
  mkdirSync(served, { recursive: true });
  const sizes: Record<string, Size> = {};

  /** One picture: the box round `around`, `pad` wider on each side, and where the control to press is in it. `box`: the picture's box itself, where one round the controls would reach past their panel */
  async function shoot(page: Page, name: string, around: Locator[], { ring, pad = PAD, box: given }: { ring?: Locator; pad?: number; box?: Box } = {}) {
    await page.mouse.move(0, 0);
    await page.evaluate(async () => {
      (document.activeElement as HTMLElement | null)?.blur();
      await document.fonts.ready;
      await Promise.all(document.getAnimations().filter((a) => a.effect?.getComputedTiming().endTime !== Infinity).map((a) => a.finished.catch(() => {})));
    });
    const box = given ?? (await boxOf(around, pad));
    const { x, y, w, h } = box;
    if (w > widest) throw new Error(`${name}: ${w} wide, and a shot is at most ${widest}`);
    await page.screenshot({ path: `${raw}/${name}.png`, clip: { x, y, width: w, height: h }, animations: 'disabled' });
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${raw}/${name}.png`, '-c:v', 'libwebp', '-lossless', '1', `${served}/${name}.webp`]);
    sizes[name] = { w, h };
    if (ring) {
      const r = (await ring.boundingBox())!;
      sizes[name].ring = {
        x: part((r.x - RING - x) / w),
        y: part((r.y - RING - y) / h),
        w: part((r.width + 2 * RING) / w),
        h: part((r.height + 2 * RING) / h),
      };
      // a panel's own button can be nearer to the edge than that, and the page's frame would cut the ring
      if (given) {
        const [left, top] = [Math.max(r.x - RING - x, 1), Math.max(r.y - RING - y, 1)];
        const [right, bottom] = [Math.min(r.x + r.width + RING - x, w - 1), Math.min(r.y + r.height + RING - y, h - 1)];
        sizes[name].ring = { x: part(left / w), y: part(top / h), w: part((right - left) / w), h: part((bottom - top) / h) };
      }
    }
    return box;
  }

  /**
   * The plates of the clip that plays in the place of the picture `name`, all of one box of the page, which shows
   * the clip's first state now. `end` writes down what was taken.
   */
  async function film(page: Page, name: string, box: Box) {
    if (box.w > widest) throw new Error(`${name}: ${box.w} wide, and a clip is at most ${widest}`);
    const dir = `${raw}/clips/${name}`;
    rmSync(dir, { recursive: true, force: true });
    mkdirSync(dir, { recursive: true });
    const beats: Beat[] = [];
    let taken = 0;

    const look = () => page.screenshot({ clip: { x: box.x, y: box.y, width: box.w, height: box.h }, animations: 'disabled' });
    const keep = (png: Buffer) => {
      const file = `${String(taken++).padStart(3, '0')}.png`;
      writeFileSync(`${dir}/${file}`, png);
      return file;
    };
    /** One plate, once the page has stopped changing */
    async function plate() {
      let was: Buffer;
      let now = await look();
      do {
        was = now;
        await page.waitForTimeout(60);
        now = await look();
      } while (!was.equals(now));
      return keep(now);
    }
    const inBox = ({ x, y }: Point) => ({ x: part(x - box.x), y: part(y - box.y) });
    const boxIn = async (l: Locator) => {
      const b = (await l.boundingBox())!;
      return { ...inBox(b), w: part(b.width), h: part(b.height) };
    };
    const away = () => page.mouse.move(0, 0);

    await page.evaluate(() => document.fonts.ready);
    await away();
    const open = await plate();

    return {
      /** Types into the field, which has the focus. `wakes`: the button that turns on as it fills */
      async type(field: Locator, text: string, wakes: Locator) {
        const plates: string[] = [];
        for (const c of text) {
          await page.keyboard.type(c);
          plates.push(await plate());
        }
        beats.push({ kind: 'type', field: await boxIn(field), wakes: await boxIn(wakes), plates });
      },

      /** Presses a control. `done` waits for what the product does; without it the clip ends with the button held down. `stay`: the pointer rests where it is. `spot`: the point of the page to press, when the control's lower right will not do. `right`: with the right button */
      async press(control: Locator, done?: () => Promise<unknown>, { stay = false, spot, right = false }: { stay?: boolean; spot?: Point; right?: boolean } = {}) {
        const at = spot ?? (await spotOn(control));
        const where = { control: await boxIn(control), at: inBox(at) };
        await page.mouse.move(at.x, at.y);
        const hover = await plate();
        const button = right ? 'right' : 'left';
        await page.mouse.down({ button });
        const down = await plate();
        await page.mouse.up({ button });
        if (!done) return void beats.push({ kind: 'press', ...where, hover, down });
        await done();
        const after = await plate();
        if (stay) return void beats.push({ kind: 'press', ...where, hover, down, after });
        await away();
        beats.push({ kind: 'press', ...where, hover, down, after, left: await plate() });
      },

      /** Drags from a point of the page by `dx` and `dy`, slow at both ends, with a plate for each of `steps` frames. `stir`: moves a hair once it has let go, for a row that was dropped: the browser lights what is under the pointer only then */
      async drag(control: Locator, from: Point, dx: number, dy: number, steps: number, { stir = false } = {}) {
        const where = { control: await boxIn(control), at: inBox(from) };
        await page.mouse.move(from.x, from.y);
        const hover = await plate();
        await page.mouse.down();
        const down = await plate();
        const path: (Point & { plate: string })[] = [];
        for (let i = 1; i <= steps; i++) {
          const k = (1 - Math.cos((Math.PI * i) / steps)) / 2;
          const to = { x: from.x + dx * k, y: from.y + dy * k };
          await page.mouse.move(to.x, to.y);
          path.push({ ...inBox(to), plate: await plate() });
        }
        await page.mouse.up();
        if (stir) await page.mouse.move(from.x + dx, from.y + dy + 0.5);
        const after = await plate();
        await away();
        beats.push({ kind: 'drag', ...where, hover, down, path, after, left: await plate() });
      },

      /** Taps the middle of a control with a finger; `done` waits for what the product does */
      async tap(control: Locator, done: () => Promise<unknown>) {
        const b = (await control.boundingBox())!;
        const at = { x: b.x + b.width / 2, y: b.y + b.height / 2 };
        // held for its plate by one touch and pressed by a second: a finger that rests too long is a long press
        const touch = await page.context().newCDPSession(page);
        await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [at] });
        await page.waitForTimeout(150);
        const down = keep(await look());
        await touch.send('Input.dispatchTouchEvent', { type: 'touchCancel', touchPoints: [] });
        await touch.detach();
        await control.tap();
        await done();
        // the browser leaves its pointer on what a finger tapped, a moment later: it goes, as the finger has
        await page.waitForTimeout(400);
        await away();
        beats.push({ kind: 'tap', at: inBox(at), down, after: await plate() });
      },

      /** Something that changes with no press in this window, as when a player joins; `done` waits for it */
      async change(done: () => Promise<unknown>) {
        await done();
        beats.push({ kind: 'change', after: await plate() });
      },

      /** `still`: the last plate is also the picture `name`, for a clip that has none of its own */
      end({ still = false } = {}) {
        const { w, h } = box;
        if (still) {
          execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${dir}/${String(taken - 1).padStart(3, '0')}.png`, '-c:v', 'libwebp', '-lossless', '1', `${served}/${name}.webp`]);
          sizes[name] = { w, h };
        }
        writeFileSync(`${dir}/clip.json`, `${JSON.stringify({ w, h, open, beats }, null, 2)}\n`);
        sizes[name].clip = { w, h };
      },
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
          const clip = s.clip && `, clip: { w: ${s.clip.w}, h: ${s.clip.h} }`;
          return `    '${name}': { w: ${s.w}, h: ${s.h}${ring ?? ''}${clip ?? ''} },\n`;
        });
        return `  '${f.slice(0, -5)}': {\n${lines.join('')}  },\n`;
      });
    writeFileSync(`${site}/src/site/content/shots.ts`, `// Written by shots/. Do not edit by hand.\nexport const shots = {\n${guides.join('')}} as const;\n`);
  }

  return { shoot, film, write };
}
