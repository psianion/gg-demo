import { createRoot } from 'react-dom/client';
import type { Hold } from './Stage';

// THE STAGE OUTLIVES THE HOMEPAGE. The island is built once in a page load, in a box and a React root of its own that
// are made the first time the homepage asks and never taken down. The homepage takes the box in and gives it back as
// it leaves; between the two it is out of the document and its frame loop stands still. Only Home imports this, so
// three.js still loads with the homepage and not before. The stage's own code is asked for as soon as this file is in, and in
// the browser alone: it cannot run where the pages are written at build time.
const code = import.meta.env.SSR ? null : import('./Stage');
const hold: Hold = { parked: true, turn: null };
let host: HTMLDivElement | null = null;

/** The homepage has the stage: it goes in as `into`'s first child, and if the island is there it is drawn at once. */
export function takeStage(into: HTMLElement): void {
  if (!host) {
    host = document.createElement('div');
    host.className = 'stage-host';
    const root = createRoot(host);
    void code?.then(({ default: Stage }) => root.render(<Stage hold={hold} />));
  }
  into.prepend(host);
  hold.parked = false;
  hold.turn?.();
}

/** The homepage has gone: the stage waits, still, for the next one. */
export function leaveStage(): void {
  hold.parked = true;
  hold.turn?.();
  host?.remove();
}
