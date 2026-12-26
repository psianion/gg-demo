// Tiny shared plumbing between the canvas loop and the DOM: per-frame hooks (the DOM
// overlay reads u here, so DOM and canvas can never disagree), fps counter, PRM flag.

export const frameHooks: ((u: number, dt: number) => void)[] = [];
export const stats = { frames: 0 };

// (there is no window while the pages are written at build time)
const mq = typeof window === 'undefined' ? null : window.matchMedia('(prefers-reduced-motion: reduce)');
export const prm = { reduced: !!mq?.matches };
mq?.addEventListener('change', () => (prm.reduced = mq.matches));

/** A moment of the page's opening or of the film, put on the browser's own timeline the first time it comes. */
const moments = new Set<string>();
export function moment(name: string) {
  if (moments.has(name)) return;
  moments.add(name);
  performance.mark(name);
}

/** where the page is, shared by the stage and the DOM */
export const nav = { stageVisible: true };
/** the visitor has reached for the play mark (Home.tsx): what only the film needs is fetched from here on (Stage.tsx) */
export const wanted = { film: false };
/** the stage has been ready once (its gg-ready event), and stays so for the rest of the page load */
export const stage = { ready: false };

/** the kit island's view of the toggles, for the rail (set by the stage; null till its chips are in) */
export const live = {
  effective: null as null | ((u: number) => import('./state').Effective | null),
};
/** the page's turn to the look the visitor chose, for the footer's switches (site/theme.ts sets it; null till the
 *  island's code is in: the theme brings three with it, which the site's other pages never load) */
export const theme = { settle: null as null | (() => void) };
// painted: how far the hero island's paint has crossed it (0 to 1), for the page's words to follow; night, rain and
// snow: the island's look, which the site's palette follows; island: the kit island is the one on screen
export const sceneOut = { night: 0, rain: 0, snow: 0, island: false, freeze: 0, painted: 0 };
/** Beat 3 (island/table.ts) and the turn pill (Overlay.tsx). The pill's Roll button asks for the throw (`roll`) and
 *  says where it is on the stage (`from`: the button's middle, -1 to 1 across and up). The island says what the pill
 *  shows and where, on the stage (-1 to 1, or null when not shown), the party's names and the damage number go */
export const table = {
  roll: null as null | (() => void),
  from: null as null | (() => { x: number; y: number } | null),
  /** `twenty`: the die has come up 20; `hit`: and his blow has landed */
  pill: 'turn' as 'turn' | 'roll' | 'rolling' | 'one' | 'twenty' | 'hit',
  /** where the performance is, in u (island/act.ts): what tells of something done waits for it */
  p: null as null | number,
  plates: [] as ({ x: number; y: number; k: number } | null)[],
  damage: null as null | { x: number; y: number; k: number },
  /** the die's disc on the stage (middle -1 to 1; reach in halves of the stage's height), for the names to give way */
  die: null as null | { x: number; y: number; r: number },
  /** the beat's captions and their spans of u (table.json cues.captions), once its file is read */
  captions: null as null | { text: string; show: [number, number] }[],
};
/** Beats 4 and 5 (island/room.ts): how far the room's paint has crossed a point of the window (-1 to 1 across and
 *  up), 0 for the pencil's paper to 1 for the painted room, for the captions over it (Overlay.tsx) */
export const room = { painted: null as null | ((x: number, y: number) => number) };
/** where the goblin is on the stage, for the play mark on him (Home.tsx): the middle of his body (-1 to 1 across and
 *  up) and how tall he is, as a share of the stage's height; null until he is painted, and while the room has the stage */
export const goblin = { at: null as null | { x: number; y: number; tall: number } };
