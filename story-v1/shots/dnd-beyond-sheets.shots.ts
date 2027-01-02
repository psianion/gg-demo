// The pictures of the guide "Play from your D&D Beyond sheet with Beyond20" and the plates of its clips: the lobby's
// own panel for it, folded and open. Nothing of D&D Beyond or of the extension is in them.
import { dmCommands, expect, joinTable, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, film, write } = guideShots('dnd-beyond-sheets');

test('the pictures of "Play from your D&D Beyond sheet"', async ({ newContext }) => {
  const table = await standUpTable('The Sunless Road');
  // with its scene off, the lobby has a plain background where the clip's box runs past the card
  await dmCommands(table.token, [{ module: 'table', action: 'set-lobby', payload: { lobbyShowsScene: false } }]);
  // a press of "Copy" says "Copied" only if the browser lets the page copy; a window this wide keeps the panel within a shot's widest
  const page = await (await newContext({ ...DESK, viewport: { width: 640, height: 1200 }, permissions: ['clipboard-read', 'clipboard-write'] })).newPage();
  await joinTable(page, table.inviteCode, 'Mira');

  const panel = page.locator('section[aria-labelledby="lobby-sheet-title"]');
  await expect(panel.getByTestId('lobby-beyond20')).toHaveText('Beyond20 not found', { timeout: 30_000 });
  const setUp = panel.getByRole('button', { name: 'Set it up' });
  const folded = await shoot(page, 'set-it-up', [panel], { ring: setUp });

  // the clip's box is the panel's with its steps open, which make it 175 taller
  const finding = await film(page, 'set-it-up', { ...folded, h: folded.h + 175 });
  // by its id: the button says "Hide steps" once they are open
  await finding.press(panel.getByTestId('lobby-beyond20-steps'), async () => {
    // the hosted Table's line, not this machine's
    await panel.getByTestId('lobby-beyond20-line').evaluate((el) => (el.textContent = 'https://table.goodgobl.in/*'));
  });
  finding.end();

  const copy = panel.getByTestId('lobby-beyond20-copy');
  const steps = await shoot(page, 'copy-the-line', [panel.getByTestId('lobby-beyond20-setup')], { ring: copy, pad: 14 });
  // room under the button for the whole pointer
  const copying = await film(page, 'copy-the-line', { ...steps, h: steps.h + 24 });
  await copying.press(copy, () => expect(copy).toHaveText('Copied'));
  copying.end();

  write();
});
