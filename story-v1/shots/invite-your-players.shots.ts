// The pictures of the guide "Invite your players" and the plates of its clips: the invite on a GM's open table, and
// the code on the Table's home page. The map is dragged out of the window first, so what is left round a panel is the
// app's plain background. No real code or address is in a picture: the code has a letter O, which no real one has.
// The "Invite" button has no clip: what it opens comes up over the empty play area, which is not shown.
import { assertMapLoaded, enterAsDm, expect, holdDmPass, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, film, write } = guideShots('invite-your-players');

test('the pictures of "Invite your players"', async ({ newContext }) => {
  const table = await standUpTable('The Sunless Road');
  // a press of "Copy link" says "Copied" only if the browser lets the page copy
  const page = await (await newContext({ ...DESK, permissions: ['clipboard-read', 'clipboard-write'] })).newPage();
  await holdDmPass(page, table);
  await enterAsDm(page, table);
  await assertMapLoaded(page);
  for (let i = 0; i < 4; i++) {
    await page.mouse.move(1200, 900);
    await page.mouse.down({ button: 'middle' });
    await page.mouse.move(100, 900, { steps: 5 });
    await page.mouse.up({ button: 'middle' });
  }

  const card = page.getByTestId('invite-card');
  await expect(card.getByTestId('invite-code')).toHaveText(/^[A-Z0-9]{6}$/, { timeout: 30_000 });
  await card.getByTestId('invite-code').evaluate((el) => (el.textContent = 'ROAD20'));
  await card.getByTestId('invite-link').evaluate((el) => (el.textContent = 'https://table.goodgobl.in/join/ROAD20'));
  const title = card.getByRole('heading', { name: 'Invite your players' });
  // the heading's box runs on above the QR code: its words do not
  await title.evaluate((h) => (h.style.width = 'fit-content'));
  // 14 keeps the picture inside the card and clear of the QR code beside it
  const copy = card.getByTestId('invite-copy');
  const cardBox = await shoot(page, 'invite-card', [title, card.getByTestId('invite-body').locator('> div').first()], { ring: copy, pad: 14 });
  const sending = await film(page, 'invite-card', cardBox);
  await sending.press(copy, () => expect(copy).toHaveText('Copied'));
  sending.end();

  const bar = page.getByTestId('top-right');
  const invite = bar.getByTestId('invite-button');
  await shoot(page, 'invite-button', [bar.getByRole('button', { name: 'Undo' }), invite, bar.getByRole('button', { name: 'View' })], { ring: invite, pad: 12 });

  // the Table's home page on a first visit, as a player with only the code sees it
  const player = await (await newContext(DESK)).newPage();
  await player.goto('/?e2e=1');
  const join = player.getByTestId('home-first-visit').locator('> div').first();
  const code = player.getByLabel('Invite code');
  await code.fill('ROAD20');
  const go = join.getByRole('button', { name: 'Join' });
  const joinBox = await shoot(player, 'invite-code', [join.getByRole('heading', { name: 'Join a game' }), join.getByTestId('home-code-form')], {
    ring: go,
    pad: 24,
  });
  await code.fill('');
  await code.blur();
  const byCode = await film(player, 'invite-code', joinBox);
  await byCode.press(code, () => expect(code).toBeFocused(), { stay: true });
  await byCode.type(code, 'ROAD20', go);
  await byCode.press(go);
  byCode.end();

  write();
});
