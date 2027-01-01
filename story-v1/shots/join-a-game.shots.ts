// The pictures of the guide "Join a game" and the plates of its clips, taken from the real Table, and their sizes
// for the page. One run retakes all of them and rewrites src/site/content/shots.ts (the command is in
// playwright.config.ts). They show panels only, never the map: map art may not be on the site. Every name in them
// is made up, and the table they are taken at is gone when the run ends. A picture is taken first and its clip
// from the same screen after it, put back to how it was before the step.
import { dmCommands, expect, joinTable, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, PHONE, guideShots, site } from './lib';

const { shoot, film, write } = guideShots('join-a-game');

// a window this narrow stacks "Your seat" in one column as wide as the row of characters, so one box holds both
const NARROW = { width: 640, height: 1200 };
// and this narrow, that column is as wide as the token editor
const SLIM = { width: 392, height: 1200 };

test('the pictures of "Join a game"', async ({ newContext }) => {
  test.setTimeout(300_000);
  const table = await standUpTable('The Sunless Road');
  const page = await (await newContext(DESK)).newPage();

  // the Table's home page on a first visit. The code has a letter O, which no real code has
  await page.goto('/?e2e=1');
  const join = page.getByTestId('home-first-visit').locator('> div').first();
  const code = page.getByLabel('Invite code');
  await code.fill('ROAD20');
  const go = join.getByRole('button', { name: 'Join' });
  const joinBox = await shoot(page, 'invite-code', [join.getByRole('heading', { name: 'Join a game' }), join.getByTestId('home-code-form')], {
    ring: go,
    pad: 24,
  });
  await code.fill('');
  await code.blur();
  const byCode = await film(page, 'invite-code', joinBox);
  await byCode.press(code, () => expect(code).toBeFocused(), { stay: true });
  await byCode.type(code, 'ROAD20', go);
  await byCode.press(go);
  byCode.end();

  await page.goto(`/join/${table.inviteCode}?e2e=1`);
  const name = page.getByLabel('Your name');
  await name.fill('Mira');
  const seat = page.getByRole('button', { name: 'Take a seat' });
  const seatBox = await shoot(page, 'take-a-seat', [page.locator('section[aria-labelledby="join-title"]')], { ring: seat });
  // the page puts the cursor in the name field as it opens
  await page.reload();
  await expect(page.getByText('The Sunless Road')).toBeVisible();
  await expect(name).toBeFocused();
  const byName = await film(page, 'take-a-seat', seatBox);
  await byName.type(name, 'Mira', seat);
  await byName.press(seat);
  byName.end();

  const row = page.getByRole('list', { name: 'At the table' }).getByRole('listitem');
  await expect(row).toHaveCount(4, { timeout: 30_000 });
  const bram = page.getByTestId('lobby-pc').filter({ hasText: 'Bram' });
  await shoot(page, 'pick-a-character', await row.all(), { ring: bram });

  // the clip's box goes from "Your seat", which comes up where the row of characters was, to the words under the
  // token's circle
  const title = page.locator('#seat-title');
  await page.setViewportSize(NARROW);
  const card = { x: 41, y: Math.floor((await row.first().boundingBox())!.y) - 16, w: 558, h: 350 };
  const pick = await film(page, 'pick-a-character', card);
  await pick.press(bram, () => expect(title).toBeVisible());
  pick.end();
  await page.getByTestId('lobby-change').click();
  await expect(row).toHaveCount(4);
  await page.setViewportSize(DESK.viewport!);

  const own = page.getByText('Make your own', { exact: true });
  const called = page.getByLabel("Your character's name");
  const form = page.getByTestId('lobby-make-form');
  await own.click();
  await called.fill('Thistle');
  const make = page.getByRole('button', { name: 'Make character' });
  await shoot(page, 'make-your-own', [form], { ring: make });
  await form.getByRole('button', { name: 'Cancel' }).click();
  await page.setViewportSize(NARROW);
  await own.click();
  await expect(called).toBeFocused();
  const maker = await film(page, 'make-your-own', card);
  await maker.type(called, 'Thistle', make);
  await maker.press(make, () => expect(title).toBeVisible());
  maker.end();
  await page.setViewportSize(DESK.viewport!);

  // the site's own goblin as the token, large in the circle: the picture is empty below his chin, so it is
  // zoomed until the head fills the circle, then dragged down until its top edge stops it
  await expect(page.getByRole('button', { name: 'Choose a picture' })).toBeVisible();
  const goblin = () => page.getByTestId('token-art-file').setInputFiles(`${site}/public/models/kit/peek_head@2x.png`);
  await goblin();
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
  // the heading's box is as wide as both columns: its words are not
  await title.evaluate((h) => (h.style.width = 'fit-content'));
  const save = editor.getByRole('button', { name: 'Save' });
  const tokenBox = await shoot(page, 'token-picture', [title, editor], { ring: save });
  // the same picture chosen again starts at no zoom, in the middle
  await page.setViewportSize(SLIM);
  await goblin();
  await expect(editor.getByText('100%')).toBeVisible();
  const at = (await title.boundingBox())!;
  const token = await film(page, 'token-picture', { ...tokenBox, x: Math.floor(at.x) - 12, y: Math.floor(at.y) - 16 });
  const thumb = editor.locator('[data-slot="slider-thumb"]');
  const knob = (await thumb.boundingBox())!;
  await token.drag(thumb, { x: knob.x + knob.width / 2, y: knob.y + knob.height / 2 }, 67, 0, 24);
  const circle = (await view.boundingBox())!;
  await token.drag(view, { x: circle.x + circle.width * 0.68, y: circle.y + circle.height * 0.36 }, 0, 68, 24);
  await token.press(save, () => expect(page.getByTestId('lobby-returning')).toBeVisible());
  token.end();

  // the phone's bar has the map right above it, so its picture is the bar's own box and not a pixel more
  const phone = await (await newContext(PHONE)).newPage();
  await joinTable(phone, table.inviteCode, 'Mira');
  await dmCommands(table.token, [{ module: 'table', action: 'start', payload: { on: true } }]);
  const bar = phone.getByTestId('phone-bar');
  await expect(bar).toBeVisible({ timeout: 30_000 });
  const tabs = await film(phone, 'phone-bar', await shoot(phone, 'phone-bar', [bar], { pad: 0 }));
  for (const tab of ['character', 'log', 'map']) {
    const button = phone.getByTestId(`phone-tab-${tab}`);
    await tabs.tap(button, () => expect(button).toHaveAttribute('aria-pressed', 'true'));
  }
  tabs.end();

  write();
});
