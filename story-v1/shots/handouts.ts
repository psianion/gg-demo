// Playwright for the Handouts capture files, from Canvas's install (this project and Handouts have none), and the
// cards the clips begin with. No clip presses "Send to table", links a table or signs in: those reach a live server.
import type { Browser, Page } from '@playwright/test';
import { LOOK } from './lib';

export { expect, test } from '../../../map-goblin/canvas/node_modules/@playwright/test/index.mjs';

interface Row {
  name: string;
  text: string;
}

const title = (text: string, sub: string, align: string, hints = {}) => ({ kind: 'title', align, text: { text, sub }, hints });
const rule = (align: string) => ({ kind: 'divider', align, text: {} });
const words = (body: string, heading = '', style = 'paragraph') => ({ kind: 'text', text: { title: heading, body, style } });
const details = (rows: Row[]) => ({ kind: 'details', text: { title: '' }, rows });

/** A made-up spell. Without a name it asks for one, as a new card does */
export const spell = (name = '', level = '') => ({
  type: 'spell',
  sides: [
    [
      title(name, level, 'left', { text: 'Name', sub: 'Level and school' }),
      rule('left'),
      details([
        { name: 'Casting time', text: '1 action' },
        { name: 'Range', text: '60 feet' },
        { name: 'Components', text: 'V, S, M (a pinch of ash)' },
        { name: 'Duration', text: '1 hour' },
      ]),
      words('A ring of low blue flame opens around one creature you can see. Until the spell ends, the first blow that would strike it each round is turned aside, and the ring burns lower.'),
      words('The ring turns aside one more blow for each slot level above 2nd.', 'At higher levels'),
    ],
    [],
  ],
});

// entries, whose tools are few enough to fit beside a second sheet
const secret = {
  kind: 'entries',
  text: { title: 'Secret' },
  rows: [{ name: 'Under the floor', text: 'The miller drowned the ford’s tithe-collector here in a dry year. The dam was built to hide the body. It didn’t stay hidden.' }],
};
/** "The Drowned Mill", the app's own example, without its empty picture frame */
export const mill = ({ withSecret = false } = {}) => ({
  type: 'location',
  tint: '#e9d9b8',
  tintStrength: 45,
  sides: [
    [
      title('The Drowned Mill', 'Harrow Ford, on the old salt road', 'center'),
      rule('center'),
      words('A three-storey mill leaning into the river. The wheel still turns, though the race was dammed a generation ago, and the ground floor stands a hand deep in black water.'),
      words('Flour sacks stacked against the upper windows\nA fresh rope tied off at the wheel’s axle\nNo birds on the roof. None at all.', 'What you notice', 'list'),
      ...(withSecret ? [secret] : []),
    ],
    [],
  ],
});

/** The editor in a browser of its own, `card` open in it, or the first example */
export async function studio(browser: Browser, width: number, height: number, card?: object): Promise<Page> {
  const page = await (await browser.newContext({ ...LOOK, viewport: { width, height } })).newPage();
  const sheet = page.locator('.canvas .sheet').first();
  await page.goto('/');
  await sheet.waitFor();
  if (card) {
    await page.locator('.library input[type=file]').setInputFiles({ name: 'card.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(card)) });
    await kept(page);
    // opened again, without the note that a file was added
    await page.reload();
    await sheet.waitFor();
  }
  return page;
}

/** Waits until the last change is stored in the browser */
export const kept = (page: Page) => page.waitForTimeout(1000);
