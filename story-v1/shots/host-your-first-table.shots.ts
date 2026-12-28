// The pictures of the guide "Host your first table": one GM's way from the Table's home page to "Start the
// table". The map is an empty one, and it is dragged out of the window before anything over the table is taken,
// so what is left round a panel is the app's plain background.
import { ADMIN_PASS, expect, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, write } = guideShots('host-your-first-table');

test('the pictures of "Host your first table"', async ({ newContext }) => {
  const page = await (await newContext(DESK)).newPage();

  await page.goto('/?e2e=1');
  const host = page.getByTestId('home-first-visit').locator('> div').last();
  const pass = host.getByRole('link', { name: 'Use the host pass' });
  await shoot(page, 'use-the-host-pass', [host.getByRole('heading', { name: 'Host a game' }), pass], { ring: pass, pad: 24 });
  await pass.click();

  await page.getByLabel('Admin pass').fill(ADMIN_PASS());
  await page.getByRole('button', { name: 'Continue' }).click();
  const name = page.getByLabel('New campaign');
  await name.fill('The Sunless Road');
  const create = page.getByRole('button', { name: 'Create campaign' });
  await shoot(page, 'new-campaign', [page.getByText('New campaign', { exact: true }), name, create], { ring: create });
  await create.click();

  const blank = page.getByTestId('host-blank');
  await expect(blank).toBeEnabled();
  // under the heading's words, which stand closer than a shot's usual margin
  await shoot(page, 'add-a-map', [page.getByTestId('host-upload'), blank], { pad: 12 });

  // the app calls every blank map "Blank map" and gives it nowhere to start: this one goes up under the guides'
  // own map name, with a party start on it
  await page.route('**/api/campaigns/*/maps', (route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    const map = route.request().postDataJSON();
    Object.assign(map.mapSettings, { name: 'The Old Mill', fixedSize: { width: 30, height: 20, locked: true }, partyStart: { x: 15.5, y: 10.5 } });
    return route.continue({ postData: JSON.stringify(map) });
  });
  await blank.click();
  await expect(page.getByTestId('library-card')).toContainText('The Old Mill');
  await page.getByTestId('start-party').click();
  // narrow enough that the pickers stand above the button instead of beside it
  await page.setViewportSize({ width: 580, height: 1200 });
  const open = page.getByTestId('host-open');
  await shoot(page, 'open-the-table', [page.getByRole('heading', { name: 'Open on this scene' }), open], { ring: open });
  await page.setViewportSize(DESK.viewport!);
  await open.click();

  const card = page.getByTestId('invite-card');
  await expect(card.getByTestId('invite-code')).toHaveText(/^[A-Z0-9]{6}$/, { timeout: 30_000 });
  await expect(page.locator('[data-testid="game-canvas"] canvas')).toBeVisible({ timeout: 30_000 });
  for (let i = 0; i < 3; i++) {
    await page.mouse.move(1200, 900);
    await page.mouse.down({ button: 'middle' });
    await page.mouse.move(100, 900, { steps: 5 });
    await page.mouse.up({ button: 'middle' });
  }

  // no real code or address in a picture: a code with a letter O, which no real one has, at the hosted Table
  await card.getByTestId('invite-code').evaluate((el) => (el.textContent = 'ROAD20'));
  await card.getByTestId('invite-link').evaluate((el) => (el.textContent = 'https://table.goodgobl.in/join/ROAD20'));
  const title = card.getByRole('heading', { name: 'Invite your players' });
  // the heading's box runs on above the QR code: its words do not
  await title.evaluate((h) => (h.style.width = 'fit-content'));
  // 14 keeps the picture inside the card and clear of the QR code beside it
  await shoot(page, 'invite-card', [title, card.getByTestId('invite-body').locator('> div').first()], {
    ring: card.getByTestId('invite-copy'),
    pad: 14,
  });
  await card.getByTestId('invite-card-hide').click();

  const start = page.getByTestId('lobby-start');
  await shoot(page, 'start-the-table', [page.getByTestId('lobby-strip')], { ring: start, pad: 7 });

  await page.getByRole('button', { name: 'Lobby settings' }).click();
  const roster = page.getByTestId('lobby-roster');
  await expect(roster).toBeVisible();
  await shoot(page, 'lobby-settings', [roster], { pad: 10 });

  write();
});
