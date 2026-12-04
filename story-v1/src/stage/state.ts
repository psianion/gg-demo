// The visitor's choices. Scroll never writes here; a click does, and from then on that
// toggle follows this store instead of the scroll sequence ("a clicked state stays").
//
// A click becomes an ACTION: a real-time clip the goblin performs (tau 0→1 over `dur`
// seconds). The state values the action changes are pure functions of tau, written by
// the actor each frame, so a clip can never leave a value half-set.

export type Chip = 'light' | 'weather' | 'encounters';
export type Weather = 'clear' | 'rain' | 'snow';
export type ActionKind = 'lightOn' | 'lightOff' | 'rain' | 'snow' | 'clear' | 'monsters' | 'swap';

export const DUR: Record<ActionKind, number> = {
  lightOn: 1.2,
  lightOff: 0.8,
  rain: 1.2,
  snow: 1.15,
  clear: 0.9,
  monsters: 1.2,
  swap: 1.0,
};

export const state = {
  light: { clicked: false, night: 0 },
  weather: { clicked: false, kind: 'clear' as Weather, cloud: 0, rain: 0, snow: 0, squash: 0, lastWet: 'clear' as Weather },
  encounters: { clicked: false, show: 0, set: 0, swap: 0 },
};

export interface Running {
  kind: ActionKind;
  tau: number;
  // values captured at start, so the clip blends out of whatever was on screen
  from: { night: number; cloud: number; rain: number; snow: number; show: number; swap: number };
  ax: number; // goblin anchor at start (island coords)
  az: number;
}

export const actions = {
  queue: [] as ActionKind[],
  cur: null as Running | null,
  /** the action the kit island is on (its trot to the take's start included), till its end state is applied */
  running: null as ActionKind | null,
  /** chip the cursor is over — the goblin glances at it */
  hover: null as Chip | null,
  /** the kit island plays the queue while it is on screen (island/chips.ts), the old film's director after it */
  island: false,
  /** a visit to the story is under way (Overlay.tsx); outside it the island is the homepage's, at rest */
  story: false,
};

/** The visitor's saved choice: the site's palette and the homepage's resting island. Read from storage at load,
 *  written there at a click; here it follows the island, so it changes as each take ends. The story starts from it
 *  and returns to it, but its scroll does not hold it (state.*.clicked is only what was clicked in this visit). */
export const saved = { night: 0, weather: 'clear' as Weather };

// what each chip will be once its actions are done — the chip shows this from the click on, and clicks decide off
// it, so a fast double click toggles twice instead of repeating the same action
const predicted = { night: -1, weather: '' as Weather | '', shown: -1 };

export interface Effective {
  night: number;
  weather: Weather;
  shown: boolean;
}

export const chipOf = (kind: ActionKind): Chip =>
  kind === 'lightOn' || kind === 'lightOff' ? 'light' : kind === 'monsters' || kind === 'swap' ? 'encounters' : 'weather';

export function click(chip: Chip, eff: Effective): void {
  // a chip holds at most one waiting action: a further click replaces it with the next state in its cycle. It
  // starts from where the chip's running action ends, if it has one, else from the screen
  const waiting = actions.queue.findIndex((k) => chipOf(k) === chip);
  const run = actions.running ?? actions.cur?.kind ?? null;
  const ran = run && chipOf(run) === chip ? run : null;
  let kind: ActionKind | null;
  if (chip === 'light') {
    const night = predicted.night >= 0 ? predicted.night > 0.5 : eff.night > 0.5;
    predicted.night = night ? 0 : 1;
    const from = ran ? ran === 'lightOn' : eff.night > 0.5;
    kind = from === !night ? null : night ? 'lightOff' : 'lightOn';
    persistLight(!night);
  } else if (chip === 'weather') {
    // clear → rain → snow → clear …: he fetches the cloud, shakes it, shoos it
    const weather = (predicted.weather || eff.weather) as Weather;
    const next: Weather = weather === 'clear' ? 'rain' : weather === 'rain' ? 'snow' : 'clear';
    if (next !== 'clear') state.weather.lastWet = next;
    predicted.weather = next;
    const from = ran ? (ran as Weather) : eff.weather;
    kind = from === next ? null : next;
    persistWeather(next);
  } else {
    // there is one set of monsters: the second click packs them away (`swap` plays monsters_off on the kit island)
    const shown = predicted.shown >= 0 ? predicted.shown > 0 : eff.shown;
    predicted.shown = shown ? 0 : 1;
    const from = ran ? ran === 'monsters' : eff.shown;
    kind = from === !shown ? null : shown ? 'swap' : 'monsters';
  }
  if (waiting >= 0 && kind) actions.queue[waiting] = kind;
  else if (waiting >= 0) actions.queue.splice(waiting, 1);
  else if (kind) actions.queue.push(kind);
  settled(chip);
}

/** A chip with nothing running and nothing waiting shows the island again */
export function settled(chip: Chip): void {
  const run = actions.running ?? actions.cur?.kind ?? null;
  if ((run && chipOf(run) === chip) || actions.queue.some((k) => chipOf(k) === chip)) return;
  if (chip === 'light') predicted.night = -1;
  else if (chip === 'weather') predicted.weather = '';
  else predicted.shown = -1;
}

/** The chips as the visitor sees them: where each is going from the moment it is clicked, and whether it is still
 *  working on it */
export function shownAs(eff: Effective): Effective & { busy: Record<Chip, boolean> } {
  return {
    night: predicted.night >= 0 ? predicted.night : eff.night,
    weather: (predicted.weather || eff.weather) as Weather,
    shown: predicted.shown >= 0 ? predicted.shown > 0 : eff.shown,
    busy: { light: predicted.night >= 0, weather: predicted.weather !== '', encounters: predicted.shown >= 0 },
  };
}

export function queueDrained(): void {
  predicted.night = -1;
  predicted.weather = '';
  predicted.shown = -1;
}

/** A visit to the story starts or ends: what was clicked in it no longer holds the scroll */
export function storyVisit(on: boolean): void {
  actions.story = on;
  state.light.clicked = state.weather.clicked = state.encounters.clicked = false;
}

// the light and weather choices are the site's theme, so they persist (index.html applies them before first paint)
try {
  const light = localStorage.getItem('gg.light');
  if (light === 'night' || light === 'day') saved.night = light === 'night' ? 1 : 0;
  const wx = localStorage.getItem('gg.weather');
  if (wx === 'clear' || wx === 'rain' || wx === 'snow') saved.weather = wx;
} catch {
  /* storage blocked — default sequence */
}

export function persistLight(night: boolean): void {
  try {
    localStorage.setItem('gg.light', night ? 'night' : 'day');
  } catch {
    /* fine */
  }
}

export function persistWeather(kind: Weather): void {
  try {
    localStorage.setItem('gg.weather', kind);
  } catch {
    /* fine */
  }
}
