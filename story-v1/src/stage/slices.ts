// LONG WORK, A LITTLE AT A TIME. The island, the party and the room are put together while something moves on the screen
// (the pencil, the island at rest, the film). Done at one go that work holds a frame up for as long as it takes, so it is
// done in slices: whoever does it asks after each piece whether its slice is `spent`, and if it is, waits for the next
// (`breathe`), before which the browser may draw. It goes on by messages and not by frames, so that it is over as soon as it
// can be on a slow screen too.

/** milliseconds of work before the page is let draw, unless whoever asks says otherwise */
const SLICE = 4;

let from = 0;
const waiting: (() => void)[] = [];
const line = new MessageChannel();
line.port1.onmessage = () => {
  from = performance.now();
  waiting.shift()?.();
};

export const spent = (most = SLICE) => performance.now() - from > most;
export const breathe = () =>
  new Promise<void>((go) => {
    waiting.push(go);
    line.port2.postMessage(0);
  });

/** the page's next frame */
export const frame = () => new Promise<void>((go) => requestAnimationFrame(() => go()));
