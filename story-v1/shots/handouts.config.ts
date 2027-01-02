// For the clips of Handouts, taken from the copy that runs on this machine at localhost:5623. It starts no server
// and changes none: Handouts keeps everything in the browser, and each run has a browser of its own. Playwright is
// Canvas's (Handouts has none), so run it from Canvas's folder:
//
//   cd ../../map-goblin/canvas
//   pnpm exec playwright test -c ../../gg-demo/story-v1/shots/handouts.config.ts
//
// Capture files for Handouts end in .handouts.ts, and take `test` and `expect` from ./handouts.
export default {
  testDir: import.meta.dirname,
  testMatch: '*.handouts.ts',
  workers: 1,
  timeout: 300_000,
  reporter: 'list',
  use: { baseURL: 'http://localhost:5623' },
  outputDir: `${import.meta.dirname}/.out/run-handouts`,
};
