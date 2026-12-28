// The pictures of the guide "Invite your players": the invite on a GM's open table, and the code on the Table's
// home page. The map is dragged out of the window first, so what is left round a panel is the app's plain
// background. No real code or address is in a picture: the code has a letter O, which no real one has.
import { assertMapLoaded, enterAsDm, expect, holdDmPass, standUpTable, test } from '../../../map-goblin/session/client/e2e/fixtures';
import { DESK, guideShots } from './lib';

const { shoot, write } = guideShots('invite-your-players');

test('the pictures of "Invite your players"', async ({ newContext }) => {
  const table = await standUpTable('The Sunless Road');
  const page = await (await newContext(DESK)).newPage();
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
  await shoot(page, 'invite-card', [title, card.getByTestId('invite-body').locator('> div').first()], {
    ring: card.getByTestId('invite-copy'),
    pad: 14,
  });

  const bar = page.getByTestId('top-right');
  const invite = bar.getByTestId('invite-button');
  await shoot(page, 'invite-button', [bar.getByRole('button', { name: 'Undo' }), invite, bar.getByRole('button', { name: 'View' })], { ring: invite, pad: 12 });

  // the Table's home page on a first visit, as a player with only the code sees it
  const player = await (await newContext(DESK)).newPage();
  await player.goto('/?e2e=1');
  const join = player.getByTestId('home-first-visit').locator('> div').first();
  await player.getByLabel('Invite code').fill('ROAD20');
  await shoot(player, 'invite-code', [join.getByRole('heading', { name: 'Join a game' }), join.getByTestId('home-code-form')], {
    ring: join.getByRole('button', { name: 'Join' }),
    pad: 24,
  });

  write();
});
