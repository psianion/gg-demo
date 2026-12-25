import { createRoot } from 'react-dom/client';
import Stage, { type Hold } from './Stage';

// THE STAGE OUTLIVES THE HOMEPAGE. The island is built once in a page load, in a box and a React root of its own that
// are made the first time the homepage asks and never taken down. The homepage takes the box in and gives it back as
// it leaves; between the two it is out of the document and its frame loop stands still. Only Home imports this, so
// three.js still loads with the homepage and not before.
const hold: Hold = { parked: true, turn: null };
let host: HTMLDivElement | null = null;

/** The homepage has the stage: it goes in as `into`'s first child, and if the island is there it is drawn at once. */
export function takeStage(into: HTMLElement): void {
  if (!host) {
    host = document.createElement('div');
    host.className = 'stage-host';
    createRoot(host).render(<Stage hold={hold} />);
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
