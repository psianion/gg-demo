// The pictures of the guide "Your first map", taken from the real Canvas, and their sizes for the page. One run
// retakes all of them and rewrites src/site/content/shots.ts (the command is in canvas.config.ts). They show the
// editor's own panels only, never the map or a picture of anything on it, so each is clipped to one panel, or to
// the part of it that holds no art.
import { drawRect, waitForBoot, waitFrame } from '../../../map-goblin/canvas/tests/e2e/helpers';
import { installStubs } from '../../../map-goblin/canvas/tests/e2e/publishStubs';
import { expect, ownPacksOnly, test } from './canvas';
import { DESK, guideShots } from './lib';

const { shoot, write } = guideShots('your-first-map');

test.use(DESK);

test('the pictures of "Your first map"', async ({ page }) => {
  await ownPacksOnly(page);
  await page.goto('/?e2e=1');
  await waitForBoot(page);

  // the home page's notice is as wide as the page, and the map tiles start right under it
  await page.setViewportSize({ width: 560, height: 1200 });
  await shoot(page, 'download-all', [page.getByTestId('v2-home-notice')], { ring: page.getByTestId('v2-download-all'), pad: 12 });

  // the dialog down to its size: under that come the pictures of the grounds, and "Create map" under them
  await page.setViewportSize(DESK.viewport!);
  await page.getByTestId('v2-new-map-card').click();
  const fresh = page.getByTestId('v2-new-map-modal');
  const name = fresh.getByLabel('Name', { exact: true });
  await name.fill('The Old Mill');
  await shoot(page, 'new-map', [fresh.getByRole('heading', { name: 'New map' }), name, fresh.getByText('The map keeps this size')], {
    ring: fresh.getByText('Blank', { exact: true }),
    pad: 14,
  });

  // wide enough that the map, fitted to the middle as it opens, is behind none of the panels at the sides, and
  // the panels kept from fading (they go see-through while the map is being worked on)
  await page.setViewportSize({ width: 1800, height: 1200 });
  await page.getByTestId('v2-new-map-submit').click();
  await expect(page.getByTestId('shell')).toBeVisible({ timeout: 30_000 });
  await page.evaluate(() => (window as unknown as { __store: { getState(): { setFocusMode(m: string): void } } }).__store.getState().setFocusMode('manual'));
  await waitFrame(page, 10);

  const panel = page.getByTestId('shell-tool-panel');
  await page.keyboard.press('u');
  await page.keyboard.press('r');
  await expect(panel).toContainText('Draw room');
  await shoot(page, 'draw-room', [panel], { ring: panel.getByRole('button', { name: 'Draw room' }), pad: 12 });
  await drawRect(page, 800, 400, 1000, 600);

  await page.keyboard.press('d');
  await page.keyboard.press('s');
  const style = page.getByTestId('shell-dock').locator('[data-column="Style"]');
  await shoot(page, 'door', [style.getByText('Style', { exact: true }), style.getByText('Single', { exact: true }), style.getByText('Stairs', { exact: true })], {
    ring: style.getByText('Single', { exact: true }),
    pad: 9,
  });

  await page.keyboard.press('e');
  await page.keyboard.press('l');
  const presets = page.getByTestId('light-presets');
  await shoot(page, 'light-presets', [presets], { ring: presets.getByRole('button', { name: /^Torch/ }), pad: 0 });

  await page.keyboard.press('u');
  await panel.getByRole('button', { name: 'Rooms list' }).click();
  const rooms = page.getByTestId('shell-rooms-sheet');
  const row = page.getByTestId('rooms-row');
  await row.click({ button: 'right', position: { x: 110, y: 12 } });
  const start = page.getByRole('menuitem', { name: 'Start the table here' });
  await expect(start).toBeVisible();
  await shoot(page, 'start-here', [rooms.getByText('Rooms', { exact: true }), row, page.getByRole('menuitem', { name: 'Delete room' })], { ring: start, pad: 12 });
  await page.keyboard.press('Escape');

  // the map shows through behind this dialog, so its picture stops just inside the dialog's round corners
  await installStubs(page, [
    { method: 'GET', path: /^\/api\/campaigns$/, respond: () => ({ json: { campaigns: [{ id: 'one', name: 'The Sunless Road' }] } }) },
  ]);
  await page.getByTestId('shell-publish').click();
  const publish = page.getByTestId('v2-publish-dialog');
  await publish.getByLabel('Admin pass').fill('pass');
  await publish.getByRole('button', { name: 'Continue' }).click();
  const campaign = publish.getByRole('button', { name: 'The Sunless Road' });
  await expect(campaign).toBeVisible();
  await shoot(page, 'publish', [publish], { ring: campaign, pad: -4 });

  write();
});
