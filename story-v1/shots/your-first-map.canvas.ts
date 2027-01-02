// The pictures of the guide "Your first map" and the plates of its clips, taken from the real Canvas, and their
// sizes for the page. One run retakes all of them and rewrites src/site/content/shots.ts (the command is in
// canvas.config.ts). They show the editor's own panels only, never the map or a picture of anything on it, so each
// is clipped to one panel, or to the part of it that holds no art.
import type { Locator } from '@playwright/test';
import { drawRect, waitForBoot, waitFrame } from '../../../map-goblin/canvas/tests/e2e/helpers';
import { installStubs } from '../../../map-goblin/canvas/tests/e2e/publishStubs';
import { expect, ownPacksOnly, test } from './canvas';
import { DESK, guideShots } from './lib';

const { shoot, film, write } = guideShots('your-first-map');

// narrow enough that the cards of the home page and the "New map" dialog that opens over them are in one box
const HOME = { width: 560, height: 1176 };
// wide enough that the map, fitted to the middle as it opens, is behind none of the panels at the sides
const WIDE = { width: 1800, height: 1200 };
// narrower than the dock wants to be, so it starts at the left whatever the tool and its buttons stay in place
const CLOSE = { width: 1180, height: 1200 };

test.use(DESK);

/** A box just inside a panel's round corners, as the drawing area shows past them. `h`: only so far down */
async function inside(panel: Locator, h = Infinity) {
  const b = (await panel.boundingBox())!;
  const [x, y] = [Math.ceil(b.x + 4), Math.ceil(b.y + 4)];
  return { x, y, w: Math.floor(b.x + b.width - 4) - x, h: Math.floor(Math.min(b.y + b.height - 4, y + h)) - y };
}

test('the pictures of "Your first map"', async ({ page }) => {
  test.setTimeout(900_000);
  await ownPacksOnly(page);
  await page.goto('/?e2e=1');
  await waitForBoot(page);
  // the map it opens with is saved once, and the word of that comes up over the page
  const saved = page.getByText('Autosaved');
  await expect(saved).toBeVisible({ timeout: 60_000 });
  await expect(saved).toBeHidden({ timeout: 30_000 });

  // the home page's notice is as wide as the page, and the map tiles start right under it
  await page.setViewportSize({ width: 560, height: 1200 });
  const notice = page.getByTestId('v2-home-notice');
  const all = page.getByTestId('v2-download-all');
  await shoot(page, 'download-all', [notice], { ring: all, pad: 12 });

  // the notice scrolled up to just under where "Downloaded 1 map" comes up, and the tiles left out below it
  await page.setViewportSize({ width: 560, height: 240 });
  await page.getByTestId('v2-home').evaluate((home) => home.scrollTo(0, 127));
  await page.evaluate(() => (document.activeElement as HTMLElement).blur());
  const line = (await notice.boundingBox())!;
  const said = page.getByText('Downloaded 1 map');
  const save = await film(page, 'download-all', { x: 4, y: 8, w: 552, h: Math.ceil(line.y + line.height + 12) - 8 });
  await save.press(all, () => expect(said).toBeVisible({ timeout: 30_000 }));
  save.end();
  await expect(said).toBeHidden({ timeout: 30_000 });

  // the dialog down to its size: under that come the pictures of the grounds, and "Create map" under them
  await page.setViewportSize(DESK.viewport!);
  const card = page.getByTestId('v2-new-map-card');
  await card.click();
  const fresh = page.getByTestId('v2-new-map-modal');
  const name = fresh.getByLabel('Name', { exact: true });
  const size = fresh.getByText('The map keeps this size');
  await name.fill('The Old Mill');
  await shoot(page, 'new-map', [fresh.getByRole('heading', { name: 'New map' }), name, size], {
    ring: fresh.getByText('Blank', { exact: true }),
    pad: 14,
  });

  // its clip starts at the "New map" card. The tile beside it is a picture of the map the editor made for itself;
  // once that is deleted the editor makes another, and its tile says "Empty"
  await page.setViewportSize(HOME);
  const top = Math.floor((await card.boundingBox())!.y) - 8;
  const end = (await size.boundingBox())!;
  await fresh.getByRole('button', { name: 'Close' }).click();
  await expect(fresh).toBeHidden();
  await page.getByRole('button', { name: 'Delete Untitled Map' }).click();
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  await expect(page.getByText('Map deleted')).toBeVisible();
  await expect(page.getByText('Map deleted')).toBeHidden({ timeout: 30_000 });
  const empty = page.getByTestId('v2-card-empty');
  await expect(empty).toBeVisible();
  await page.evaluate(() => (document.activeElement as HTMLElement).blur());
  const begin = await film(page, 'new-map', { x: 0, y: top, w: HOME.width, h: Math.ceil(end.y + end.height + 8) - top });
  await begin.press(card, () => expect(name).toBeFocused());
  await begin.press(name, () => expect(name).toBeFocused(), { stay: true });
  // no button waits for the name, so nothing but its field changes
  await begin.type(name, 'The Old Mill', name);
  await expect(empty).toHaveCount(1);
  begin.end();
  await fresh.getByRole('button', { name: 'Close' }).click();
  await expect(fresh).toBeHidden();

  // the panels are kept from fading (they go see-through while the map is being worked on)
  await page.setViewportSize(WIDE);
  await card.click();
  await name.fill('The Old Mill');
  await page.getByTestId('v2-new-map-submit').click();
  await expect(page.getByTestId('shell')).toBeVisible({ timeout: 30_000 });
  await page.evaluate(() => (window as unknown as { __store: { getState(): { setFocusMode(m: string): void } } }).__store.getState().setFocusMode('manual'));
  await waitFrame(page, 10);
  // the name of a button that comes up beside it under a resting pointer is left out: it stands partly outside the
  // panel, so a clip would show it cut off
  await page.addStyleTag({ content: '[role="tooltip"] { display: none }' });

  // U brings up the rooms tools, "Outline" first. The panel of "Draw room" is the taller one, so both pictures end
  // where the panel of "Outline" does, above "Rooms list"
  const panel = page.getByTestId('shell-tool-panel');
  await page.keyboard.press('u');
  await expect(panel).toContainText('Outline');
  const rooms = await inside(panel);
  const draw = panel.getByRole('button', { name: 'Draw room' });
  const arm = await film(page, 'draw-room', rooms);
  // pressed at its lower left: at the right the panel's edge would cut the pointer
  const key = (await draw.boundingBox())!;
  await arm.press(draw, () => expect(panel).toHaveAttribute('data-tool', 'roomDraw'), { spot: { x: key.x + 9, y: key.y + key.height - 3 } });
  await shoot(page, 'draw-room', [], { ring: draw, box: rooms });
  arm.end();
  await drawRect(page, 800, 400, 1000, 600);

  // D brings up the design tools, "Floor" first, and "Style" comes up in the dock with the door
  const dock = page.getByTestId('shell-dock');
  const style = dock.locator('[data-column="Style"]');
  const tools = dock.locator('[data-column="family"]');
  const single = style.getByText('Single', { exact: true });
  await page.keyboard.press('d');
  await page.keyboard.press('s');
  await shoot(page, 'door', [style.getByText('Style', { exact: true }), single, style.getByText('Stairs', { exact: true })], { ring: single, pad: 9 });
  await page.setViewportSize(CLOSE);
  await waitFrame(page, 10);
  const [from, to] = [(await tools.boundingBox())!, (await style.boundingBox())!];
  await page.keyboard.press('d');
  await page.keyboard.press('f');
  await expect(style).toHaveCount(0);
  const wide = await inside(dock);
  const x = Math.ceil(from.x) + 1;
  const hang = await film(page, 'door', { ...wide, x, w: Math.floor(to.x + to.width) - 1 - x });
  await hang.press(tools.getByRole('button', { name: 'Door' }), () => expect(single).toBeVisible());
  hang.end();
  await page.setViewportSize(WIDE);

  // the presets keep the last one picked: the clip comes to "Torch" from "Lantern", whose numbers in the dock are as
  // wide, so the presets stay in place
  await page.keyboard.press('e');
  await page.keyboard.press('l');
  const presets = page.getByTestId('light-presets');
  const torch = presets.getByRole('button', { name: /^Torch/ });
  const lights = await inside(presets);
  await shoot(page, 'light-presets', [], { ring: torch, box: lights });
  await presets.getByRole('button', { name: /^Lantern/ }).click();
  await page.evaluate(() => (document.activeElement as HTMLElement).blur());
  const light = await film(page, 'light-presets', lights);
  await light.press(torch, () => expect(torch).toHaveAttribute('aria-pressed', 'true'));
  light.end();

  await page.keyboard.press('u');
  await panel.getByRole('button', { name: 'Rooms list' }).click();
  const sheet = page.getByTestId('shell-rooms-sheet');
  const row = page.getByTestId('rooms-row');
  const menu = page.getByRole('menu');
  const start = page.getByRole('menuitem', { name: 'Start the table here' });
  const at = (await row.boundingBox())!;
  const spot = { x: at.x + 110, y: at.y + 12 };
  const list = await inside(sheet, 280);
  await page.evaluate(() => (document.activeElement as HTMLElement).blur());
  const party = await film(page, 'start-here', list);
  await party.press(row, () => expect(start).toBeVisible(), { stay: true, spot, right: true });
  await party.press(start, () => expect(page.getByLabel('The table starts here')).toBeVisible());
  // put back, for the picture
  await page.mouse.click(spot.x, spot.y, { button: 'right' });
  await page.getByRole('menuitem', { name: 'Stop starting the table here' }).click();
  await page.mouse.click(spot.x, spot.y, { button: 'right' });
  await expect(menu).toBeVisible();
  await shoot(page, 'start-here', [], { ring: start, box: list });
  party.end();
  await page.keyboard.press('Escape');

  // the map shows through behind this dialog, so its picture stops just inside the dialog's round corners. It is as
  // high at every step
  await installStubs(page, [
    { method: 'GET', path: /^\/api\/campaigns$/, respond: () => ({ json: { campaigns: [{ id: 'one', name: 'The Sunless Road' }] } }) },
    { method: 'POST', path: /^\/api\/campaigns\/one\/dm-token$/, respond: () => ({ json: { campaignId: 'one', identityId: 'gm', token: 'token' } }) },
    { method: 'POST', path: /^\/api\/campaigns\/one\/maps$/, respond: () => ({ json: { mapId: 'map', sceneId: 'scene', name: 'The Old Mill', sizeBytes: 1 } }) },
    { method: 'PUT', path: /^\/api\/maps\/map\/thumbnail$/, respond: () => ({ json: {} }) },
  ]);
  const open = page.getByTestId('shell-publish');
  const publish = page.getByTestId('v2-publish-dialog');
  const pass = publish.getByLabel('Admin pass');
  const go = publish.getByRole('button', { name: 'Continue' });
  const campaign = publish.getByRole('button', { name: 'The Sunless Road' });
  await open.click();
  await pass.fill('pass');
  await go.click();
  await expect(campaign).toBeVisible();
  const dialog = await shoot(page, 'publish', [publish], { ring: campaign, pad: -4 });
  await publish.getByRole('button', { name: 'Cancel' }).click();
  await expect(publish).toBeHidden();
  await open.click();
  await expect(pass).toBeFocused();
  const send = await film(page, 'publish', dialog);
  await send.type(pass, 'lantern', go);
  await send.press(go, () => expect(campaign).toBeVisible());
  await send.press(campaign, () => expect(publish.getByTestId('v2-publish-done')).toBeVisible({ timeout: 30_000 }));
  await send.press(publish.getByRole('button', { name: 'Open the table' }));
  send.end();

  write();
});
