// The pictures of the guide "Play from your D&D Beyond sheet with Beyond20": the lobby's own panel for it, folded
// and open. Nothing of D&D Beyond or of the extension is in them.
import { expect, joinTable, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, write } = guideShots('dnd-beyond-sheets');

test('the pictures of "Play from your D&D Beyond sheet"', async ({ newContext }) => {
  const table = await standUpTable('The Sunless Road');
  // a window this wide keeps the panel within a shot's widest
  const page = await (await newContext({ ...DESK, viewport: { width: 640, height: 1200 } })).newPage();
  await joinTable(page, table.inviteCode, 'Mira');

  const panel = page.locator('section[aria-labelledby="lobby-sheet-title"]');
  await expect(panel.getByTestId('lobby-beyond20')).toHaveText('Beyond20 not found', { timeout: 30_000 });
  const setUp = panel.getByRole('button', { name: 'Set it up' });
  await shoot(page, 'set-it-up', [panel], { ring: setUp });

  await setUp.click();
  // the hosted Table's line, not this machine's
  await panel.getByTestId('lobby-beyond20-line').evaluate((el) => (el.textContent = 'https://table.goodgobl.in/*'));
  await shoot(page, 'copy-the-line', [panel.getByTestId('lobby-beyond20-setup')], { ring: panel.getByTestId('lobby-beyond20-copy'), pad: 14 });

  write();
});
