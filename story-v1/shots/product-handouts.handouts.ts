// The plates of the clips for the Handouts page, taken from the real card editor (the command is in
// handouts.config.ts), and their sizes for the page. They show the card with the panel or the bar that changes it,
// never the list of handouts, the clock beside the card's name or "Send to table". Each clip's last plate is also
// its still, for visitors who asked for less motion.
import type { Locator, Page } from '@playwright/test';
import { expect, kept, mill, spell, studio, test } from './handouts';
import { guideShots } from './lib';

const { film, write } = guideShots('handouts', { folder: 'product/handouts', widest: 960 });

const TALL = 800;
/** from the gap after the list of handouts to the window's right edge, and from under the buttons at the top to the line at the bottom */
const work = (width: number, right: number, height = TALL) => ({ x: 276, y: 64, w: width - right - 276, h: height - 34 - 64 });
/** the card, the bar under it and the panel */
const ALL = 1060;
const all = work(ALL, 8);
/** the card and the bar, in a window wide enough for all of the bar's groups */
const WIDE = 1340;
const bar = work(WIDE, 316);

const card = (page: Page) => page.locator('.canvas .sheet');
const tile = (page: Page, name: string) => page.locator('.dock').getByRole('button', { name, exact: true });
/** The end of a line on the card, whose box is no wider than its words */
async function endOf(line: Locator) {
  const b = (await line.boundingBox())!;
  return { x: b.x + b.width * 0.96, y: b.y + b.height * 0.8 };
}
/** On the desk beside the card: a press there puts the tools of the section away */
async function beside(sheet: Locator) {
  const b = (await sheet.boundingBox())!;
  return { x: b.x + b.width + 48, y: b.y + b.height * 0.72 };
}
/** The same on the card, where a low part of it is empty */
async function bare(sheet: Locator) {
  const b = (await sheet.boundingBox())!;
  return { x: b.x + b.width * 0.62, y: b.y + b.height * 0.66 };
}

test('the clips of Handouts', async ({ browser }) => {
  // the start screen, scrolled until the kinds are where the editor puts its card
  let page = await studio(browser, 1480, 760);
  await page.getByRole('button', { name: 'All handouts' }).click();
  const kind = page.locator('.type');
  await page.mouse.move(740, 400);
  await page.mouse.wheel(0, 186);
  await expect.poll(async () => Math.round((await kind.first().boundingBox())!.y)).toBe(78);
  const pick = await film(page, 'pick-a-kind', { x: 420, y: 66, w: 640, h: 516 });
  const k = (await kind.filter({ hasText: 'Spell' }).boundingBox())!;
  await pick.press(kind.filter({ hasText: 'Spell' }), () => expect(card(page)).toBeVisible(), { spot: { x: k.x + k.width * 0.66, y: k.y + k.height * 0.8 } });
  pick.end({ still: true });

  // tall enough that the card is clear of the shadow under its name at the top, which changes as the name is typed
  page = await studio(browser, ALL, 940, spell('', 'Level 2 abjuration'));
  const named = card(page).getByRole('textbox', { name: 'Name' }).first();
  const top = card(page).locator('.s-title');
  const typed = await film(page, 'type-on-the-card', { x: 276, y: 74, w: 460, h: 676 });
  await typed.press(named, () => expect(named).toBeFocused(), { stay: true, spot: await endOf(named) });
  await typed.type(top, 'Ember Ward', top);
  await typed.press(card(page), () => expect(page.locator('.canvas .selected')).toHaveCount(0), { spot: await bare(card(page)) });
  typed.end({ still: true });

  page = await studio(browser, WIDE, TALL, mill());
  const section = page.locator('.canvas .section');
  const quote = await film(page, 'add-a-section', bar);
  await quote.press(tile(page, 'Quote'), () => expect(section).toHaveCount(5), { stay: true });
  await quote.type(section.last(), 'Nobody drowns twice.', section.last());
  await quote.press(card(page), () => expect(page.locator('.canvas .selected')).toHaveCount(0), { spot: await beside(card(page)) });
  quote.end({ still: true });

  page = await studio(browser, WIDE, TALL);
  await page.getByRole('button', { name: 'All handouts' }).click();
  await page.locator('.type').filter({ hasText: 'Monster' }).click();
  await kept(page);
  await page.reload();
  await expect(card(page)).toContainText('Armor class');
  const block = await film(page, 'stat-block', bar);
  const box = page.getByRole('dialog');
  await block.press(tile(page, 'Stat block'), () => expect(box.getByRole('option').first()).toBeVisible(), { stay: true });
  await block.type(box, 'owl', box);
  await block.press(box.getByRole('option', { name: 'Owlbear' }), () => expect(card(page)).toContainText('Owlbear'));
  await block.press(card(page), () => expect(page.locator('.canvas .selected')).toHaveCount(0), { spot: await beside(card(page)) });
  block.end({ still: true });

  page = await studio(browser, ALL, TALL);
  await page.locator('.item').filter({ hasText: 'Letter from M. Quill' }).click();
  const face = (name: string) => page.locator('.inspector').getByRole('button', { name, exact: true });
  await face('Typewriter').click();
  const letters = await film(page, 'lettering', all);
  for (const [name, of] of [['Book', 'book'], ['Brush', 'brush'], ['Typewriter', 'typewriter']]) {
    await letters.press(face(name), () => expect(card(page)).toHaveClass(new RegExp(`lettering-${of}`)));
  }
  letters.end({ still: true });

  page = await studio(browser, ALL, TALL, spell('Ember Ward', 'Level 2 abjuration'));
  const tints = await film(page, 'paper', all);
  for (const name of ['Moss', 'Tide', 'Rose']) {
    const swatch = page.getByRole('button', { name, exact: true });
    await tints.press(swatch, () => expect(swatch).toHaveAttribute('aria-pressed', 'true'));
  }
  tints.end({ still: true });

  page = await studio(browser, 1240, TALL, mill({ withSecret: true }));
  const back = await film(page, 'back-side', work(1240, 8));
  await back.press(page.getByRole('switch', { name: 'Back side' }), () => expect(card(page)).toHaveCount(2));
  // a press beside the heading's words takes the section, and one on them would edit them
  const secret = page.locator('.canvas .section').filter({ hasText: 'Secret' });
  const s = (await secret.boundingBox())!;
  await back.press(secret, () => expect(secret.getByRole('toolbar')).toBeVisible(), { spot: { x: s.x + s.width * 0.7, y: s.y + 10 } });
  await back.press(page.getByRole('button', { name: 'Move to the back' }), () => expect(card(page).last()).toContainText('Secret'));
  await back.press(card(page).last(), () => expect(page.locator('.canvas .selected')).toHaveCount(0), { spot: await bare(card(page).last()) });
  back.end({ still: true });

  // as tall as makes the panel, scrolled to its end, begin with a whole group
  const LOW = 763;
  page = await studio(browser, ALL, LOW, mill({ withSecret: true }));
  await page.locator('.panel-sections > section').last().evaluate((el) => el.scrollIntoView({ block: 'end' }));
  const order = await film(page, 'reorder', work(ALL, 8, LOW));
  const row = page.locator('.sec');
  const notice = row.filter({ hasText: 'What you notice' });
  const g = (await notice.locator('.grip').boundingBox())!;
  const start = { x: g.x + 3, y: g.y + g.height / 2 };
  const over = (await row.filter({ hasText: 'A three-storey mill' }).boundingBox())!;
  await order.drag(notice, start, 0, over.y + 9 - start.y, 24, { stir: true });
  await expect(row.nth(2)).toContainText('What you notice');
  order.end({ still: true });

  write();
});
