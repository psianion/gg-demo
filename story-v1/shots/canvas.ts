// Playwright for the Canvas capture files, from the product's own install (this project has none), and a page
// that never sees the art pack that is on this machine only: the pictures may show the project's own packs alone.
import type { Page } from '@playwright/test';

export { expect, test } from '../../../map-goblin/canvas/node_modules/@playwright/test/index.mjs';

/** Call before the first `goto`: the packs' list without the local pack, and nothing fetched from it */
export async function ownPacksOnly(page: Page) {
  await page.route('**/packs/index.json', async (route) => {
    const answer = await route.fetch();
    const list = await answer.json();
    delete list.packs['fa-test'];
    await route.fulfill({ response: answer, json: list });
  });
  await page.route('**/packs/fa-test/**', (route) => route.abort());
}
