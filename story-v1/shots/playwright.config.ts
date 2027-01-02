// The guides' screenshots are taken from the real Table, on the throwaway server its own e2e harness boots
// (a clean data folder, its own ports), never from the live demos. This config borrows that harness from the
// product's checkout beside this one and points it at the capture files here. Run it with the product's
// Playwright, from the Table client's folder:
//
//   cd ../../map-goblin/session/client
//   pnpm exec playwright test -c ../../../gg-demo/story-v1/shots/playwright.config.ts
//
// Nothing here may import '@playwright/test': it is not installed in this project. `test` and `expect` come
// from the product's fixtures.
import base from '../../../map-goblin/session/client/e2e/playwright.config';

const client = new URL('../../../map-goblin/session/client/', import.meta.url);

export default {
  ...base,
  testDir: import.meta.dirname,
  testMatch: '*.shots.ts',
  globalSetup: new URL('e2e/global-setup.ts', client).pathname.replace(/^\/(\w:)/, '$1'),
  webServer: { ...base.webServer, cwd: new URL('.', client).pathname.replace(/^\/(\w:)/, '$1') },
  outputDir: `${import.meta.dirname}/.out/run-table`,
};
