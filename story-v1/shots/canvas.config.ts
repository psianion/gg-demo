// The same borrowing as playwright.config.ts, for the pictures taken in Canvas: its own dev server, no game
// server (the publish dialog is shown against the product's own stubs). Run it from Canvas's folder:
//
//   cd ../../map-goblin/canvas
//   pnpm exec playwright test -c ../../gg-demo/story-v1/shots/canvas.config.ts --project fast
//
// PW_PORT moves the dev server when another checkout's tests hold the usual port. Capture files for Canvas end
// in .canvas.ts, and take `test` and `expect` from ./canvas, never from '@playwright/test'.
import base from '../../../map-goblin/canvas/playwright.config';

const canvas = new URL('../../../map-goblin/canvas/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1');

export default {
  ...base,
  testDir: import.meta.dirname,
  testMatch: '*.canvas.ts',
  workers: 1,
  webServer: { ...base.webServer, cwd: canvas },
  outputDir: `${import.meta.dirname}/.out/run-canvas`,
};
