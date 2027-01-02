// The pictures of the guide "Host your first table" and the plates of its clips: one GM's way from the Table's home
// page to "Start the table". The map is an empty one, and it is dragged out of the window before anything over the
// table is taken, so what is left round a panel is the app's plain background. A picture is taken first and its clip
// from the same screen after it, put back to how it was before the step.
import { ADMIN_PASS, expect, joinTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, film, write } = guideShots('host-your-first-table');

// narrow enough that the home page's "Host a game" and the sign-in form it leads to are in the same place, and low
// enough that the home page scrolls
const NARROW = { width: 600, height: 700 };
// narrow enough that the pickers stand above "Open the table" instead of beside it
const STACKED = { width: 580, height: 1200 };

test('the pictures of "Host your first table"', async ({ newContext }) => {
  test.setTimeout(300_000);
  // a press of "Copy link" says "Copied" only if the browser lets the page copy
  const page = await (await newContext({ ...DESK, permissions: ['clipboard-read', 'clipboard-write'] })).newPage();

  await page.goto('/?e2e=1');
  const host = page.getByTestId('home-first-visit').locator('> div').last();
  const pass = host.getByRole('link', { name: 'Use the host pass' });
  await shoot(page, 'use-the-host-pass', [host.getByRole('heading', { name: 'Host a game' }), pass], { ring: pass, pad: 24 });
  // the box starts under the form's "Server address", which is this machine's here, and the home page is scrolled by
  // as much as puts "Host a game" in it
  await page.setViewportSize(NARROW);
  await page.mouse.move(300, 300);
  await page.mouse.wheel(0, 12);
  const adminPass = page.getByLabel('Admin pass');
  const goOn = page.getByRole('button', { name: 'Continue' });
  const signIn = await film(page, 'use-the-host-pass', { x: 20, y: 338, w: 560, h: 182 });
  await signIn.press(pass, () => expect(adminPass).toBeVisible(), { stay: true });
  await signIn.press(adminPass, () => expect(adminPass).toBeFocused(), { stay: true });
  await signIn.type(adminPass, ADMIN_PASS(), goOn);
  await signIn.press(goOn);
  signIn.end();
  await page.setViewportSize(DESK.viewport!);

  const name = page.getByLabel('New campaign');
  await name.fill('The Sunless Road');
  const create = page.getByRole('button', { name: 'Create campaign' });
  const formBox = await shoot(page, 'new-campaign', [page.getByText('New campaign', { exact: true }), name, create], { ring: create });
  await name.fill('');
  await name.blur();
  // room under the button for the whole pointer, here and under "Open the table"
  const naming = await film(page, 'new-campaign', { ...formBox, h: formBox.h + 6 });
  await naming.press(name, () => expect(name).toBeFocused(), { stay: true });
  await naming.type(name, 'The Sunless Road', create);
  await naming.press(create);
  naming.end();

  const blank = page.getByTestId('host-blank');
  const card = page.getByTestId('library-card');
  await expect(blank).toBeEnabled();
  // under the heading's words, which stand closer than a shot's usual margin
  await shoot(page, 'add-a-map', [page.getByTestId('host-upload'), blank], { pad: 12 });
  // the clip's box has room for the map that comes in beside the two, and makes the tiles taller
  await page.setViewportSize(STACKED);
  // the page glides into its narrow layout
  await page.waitForFunction((w) => innerWidth === w && !document.getAnimations().length, STACKED.width);
  const scenes = (await page.getByRole('heading', { name: 'Open on this scene' }).boundingBox())!;
  const adding = await film(page, 'add-a-map', { x: 21, y: Math.floor(scenes.y) - 16, w: 538, h: 250 });
  await adding.press(blank, async () => {
    await expect(card).toBeVisible({ timeout: 30_000 });
    await expect(blank).toBeEnabled();
  });
  adding.end();

  // the app calls every blank map "Blank map" and gives it nowhere to start: in a second campaign of the same name one
  // goes up under the guides' own map name, with a party start on it
  await page.setViewportSize(DESK.viewport!);
  await page.goto('/host?e2e=1');
  await adminPass.fill(ADMIN_PASS());
  await goOn.click();
  await name.fill('The Sunless Road');
  await create.click();
  await page.route('**/api/campaigns/*/maps', (route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    const map = route.request().postDataJSON();
    Object.assign(map.mapSettings, { name: 'The Old Mill', fixedSize: { width: 30, height: 20, locked: true }, partyStart: { x: 15.5, y: 10.5 } });
    return route.continue({ postData: JSON.stringify(map) });
  });
  await expect(card).toHaveCount(0);
  await blank.click();
  await expect(card).toContainText('The Old Mill', { timeout: 30_000 });
  const spot = page.getByTestId('start-party');
  await spot.click();
  await page.setViewportSize(STACKED);
  const open = page.getByTestId('host-open');
  const openBox = await shoot(page, 'open-the-table', [page.getByRole('heading', { name: 'Open on this scene' }), open], { ring: open });
  // opened again, the campaign has its map and nothing picked. The app picks the party start itself with the map
  await page.reload();
  await expect(card).toBeEnabled({ timeout: 30_000 });
  await expect(page.getByText('Nobody has taken a seat yet.')).toBeVisible();
  const opening = await film(page, 'open-the-table', { ...openBox, h: openBox.h + 4 });
  await opening.press(card, async () => {
    await expect(spot).toBeVisible({ timeout: 30_000 });
    await expect(open).toBeEnabled();
  });
  await opening.press(open);
  opening.end();
  await page.setViewportSize(DESK.viewport!);

  const invite = page.getByTestId('invite-card');
  const code = invite.getByTestId('invite-code');
  await expect(code).toHaveText(/^[A-Z0-9]{6}$/, { timeout: 30_000 });
  const real = (await code.textContent())!;
  await expect(page.locator('[data-testid="game-canvas"] canvas')).toBeVisible({ timeout: 30_000 });
  for (let i = 0; i < 3; i++) {
    await page.mouse.move(1200, 900);
    await page.mouse.down({ button: 'middle' });
    await page.mouse.move(100, 900, { steps: 5 });
    await page.mouse.up({ button: 'middle' });
  }

  // no real code or address in a picture: a code with a letter O, which no real one has, at the hosted Table
  await code.evaluate((el) => (el.textContent = 'ROAD20'));
  await invite.getByTestId('invite-link').evaluate((el) => (el.textContent = 'https://table.goodgobl.in/join/ROAD20'));
  const title = invite.getByRole('heading', { name: 'Invite your players' });
  // the heading's box runs on above the QR code: its words do not
  await title.evaluate((h) => (h.style.width = 'fit-content'));
  const copy = invite.getByTestId('invite-copy');
  // 14 keeps the picture inside the card and clear of the QR code beside it
  const inviteBox = await shoot(page, 'invite-card', [title, invite.getByTestId('invite-body').locator('> div').first()], { ring: copy, pad: 14 });
  const sending = await film(page, 'invite-card', inviteBox);
  await sending.press(copy, () => expect(copy).toHaveText('Copied'));
  sending.end();
  await invite.getByTestId('invite-card-hide').click();

  const settings = page.getByRole('button', { name: 'Lobby settings' });
  await settings.click();
  const roster = page.getByTestId('lobby-roster');
  await expect(roster).toBeVisible();
  const lobby = await film(page, 'lobby-settings', await shoot(page, 'lobby-settings', [roster], { pad: 10 }));
  const own = roster.getByRole('switch', { name: 'Players can make their own character' });
  // further in than the pointer goes by itself, so that all of it is in the frame: a wider one would show the play area
  const knob = (await own.boundingBox())!;
  await lobby.press(own, () => expect(own).not.toBeChecked(), { spot: { x: knob.x + 18, y: knob.y + knob.height * 0.78 } });
  lobby.end();
  await own.click();
  await settings.click();
  await expect(roster).toBeHidden();

  const start = page.getByTestId('lobby-start');
  const ready = page.getByTestId('lobby-ready');
  const strip = await film(page, 'start-the-table', await shoot(page, 'start-the-table', [page.getByTestId('lobby-strip')], { ring: start, pad: 7 }));
  for (const [i, player] of ['Mira', 'Tomas'].entries()) {
    const seat = await (await newContext(DESK)).newPage();
    await strip.change(async () => {
      await joinTable(seat, real, player);
      await expect(ready).toHaveText(`${i + 1} of ${i + 1} ready`, { timeout: 30_000 });
    });
  }
  // and higher up here, for the same reason
  const button = (await start.boundingBox())!;
  await strip.press(start, undefined, { spot: { x: button.x + button.width - 7, y: button.y + 13 } });
  strip.end();

  write();
});
