// The pictures of the guide "Join a game", taken from the real Table, and their sizes for the page. One run
// retakes all of them and rewrites src/site/content/shots.ts (the command is in playwright.config.ts). They show
// panels only, never the map: map art may not be on the site. Every name in them is made up, and the table they
// are taken at is gone when the run ends.
import { dmCommands, expect, joinTable, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, PHONE, guideShots, site } from './lib';

const { shoot, write } = guideShots('join-a-game');

test('the pictures of "Join a game"', async ({ newContext }) => {
  const table = await standUpTable('The Sunless Road');
  const page = await (await newContext(DESK)).newPage();

  // the Table's home page on a first visit. The code has a letter O, which no real code has
  await page.goto('/?e2e=1');
  const join = page.getByTestId('home-first-visit').locator('> div').first();
  await page.getByLabel('Invite code').fill('ROAD20');
  await shoot(page, 'invite-code', [join.getByRole('heading', { name: 'Join a game' }), join.getByTestId('home-code-form')], {
    ring: join.getByRole('button', { name: 'Join' }),
    pad: 24,
  });

  await page.goto(`/join/${table.inviteCode}?e2e=1`);
  await page.getByLabel('Your name').fill('Mira');
  const seat = page.getByRole('button', { name: 'Take a seat' });
  await shoot(page, 'take-a-seat', [page.locator('section[aria-labelledby="join-title"]')], { ring: seat });
  await seat.click();

  const row = page.getByRole('list', { name: 'At the table' }).getByRole('listitem');
  await expect(row).toHaveCount(4, { timeout: 30_000 });
  await shoot(page, 'pick-a-character', await row.all(), { ring: page.getByTestId('lobby-pc').filter({ hasText: 'Bram' }) });

  await page.getByText('Make your own', { exact: true }).click();
  await page.getByLabel("Your character's name").fill('Thistle');
  const make = page.getByRole('button', { name: 'Make character' });
  await shoot(page, 'make-your-own', [page.getByTestId('lobby-make-form')], { ring: make });
  await make.click();

  // the site's own goblin as the token, large in the circle: the picture is empty below his chin, so it is
  // zoomed until the head fills the circle, then dragged down until its top edge stops it
  await expect(page.getByRole('button', { name: 'Choose a picture' })).toBeVisible();
  await page.getByTestId('token-art-file').setInputFiles(`${site}/public/models/kit/peek_head@2x.png`);
  const view = page.getByRole('img', { name: /^Token picture/ });
  await expect(view).toBeVisible();
  const editor = page.getByTestId('token-art-editor');
  const zoom = editor.getByRole('slider');
  await zoom.focus();
  for (let i = 0; i < 65; i++) await zoom.press('ArrowRight');
  const disc = (await view.boundingBox())!;
  await page.mouse.move(disc.x + disc.width / 2, disc.y + 20);
  await page.mouse.down();
  await page.mouse.move(disc.x + disc.width / 2, disc.y + 190, { steps: 8 });
  await page.mouse.up();
  // the ring starts in the seat's own color, which is another one each run
  await page.getByTestId('token-art-ring-15803d').click();
  const title = page.locator('#seat-title');
  // the heading's box is as wide as both columns: its words are not
  await title.evaluate((h) => (h.style.width = 'fit-content'));
  await shoot(page, 'token-picture', [title, editor], { ring: editor.getByRole('button', { name: 'Save' }) });

  // the phone's bar has the map right above it, so its picture is the bar's own box and not a pixel more
  const phone = await (await newContext(PHONE)).newPage();
  await joinTable(phone, table.inviteCode, 'Mira');
  await dmCommands(table.token, [{ module: 'table', action: 'start', payload: { on: true } }]);
  const bar = phone.getByTestId('phone-bar');
  await expect(bar).toBeVisible({ timeout: 30_000 });
  await shoot(phone, 'phone-bar', [bar], { pad: 0 });

  write();
});
