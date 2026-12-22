import { useCallback, useEffect, useRef, useState, type RefObject } from 'react';
import { reducedMotion } from '../../ui';
import { natural1, type Options, type Player } from './natural1';

// One mount of the 404's play in a look's stage: the player is made once the display face is in, kept to the stage's
// size and to the site's light switch, and its copy and state are handed to React.
// In development a still can be asked for in the address: ?act=<name>&t=<seconds>, ?still=1, ?roll=<presses> (with
// ?still=1), ?theme=night|day. The root gets data-ready once the first true picture is up.

export interface Look {
  /** css px to a metre of the scene, from the stage's width and height */
  unit: (w: number, h: number) => number;
  /** where on the stage the die's place on the paper is */
  origin: (w: number, h: number) => { x: number; y: number };
  light?: Options['light'];
  digit?: Options['digit'];
  /** work over each picture of him as it is drawn (see the player's `over`) */
  over?: Options['over'];
  /** the player, once it is up: hook the look's own effects to it here, and hand back how to unhook them */
  onPlayer?: (player: Player) => void | (() => void);
}

export interface Play {
  heading: string;
  sentence: string;
  /** the number on top of the die: 1, or 20 once he has turned it */
  value: number;
  /** an act is running: "Roll again" waits */
  busy: boolean;
  /** the die is at rest and the number can be read */
  settled: boolean;
  /** the first picture is up */
  ready: boolean;
  /** nothing moves (reduced motion, or a still asked for) */
  still: boolean;
  roll: () => void;
  player: RefObject<Player | null>;
}

const night = () => document.documentElement.classList.contains('night');

export function useNatural1(stage: RefObject<HTMLElement | null>, look: Look): Play {
  const [state, set] = useState({
    heading: 'Natural 1',
    sentence: 'Page not found. The goblin rolled for directions.',
    value: 1,
    busy: true,
    settled: false,
    ready: false,
    still: false,
  });
  const player = useRef<Player | null>(null);
  const shape = useRef(look);
  shape.current = look;

  useEffect(() => {
    const el = stage.current;
    if (!el) return;
    const ask = new URLSearchParams(import.meta.env.DEV ? location.search : '');
    const root = document.documentElement;
    if (ask.has('theme')) root.classList.toggle('night', ask.get('theme') === 'night');
    const still = ask.has('still') || ask.has('act') || reducedMotion();
    const undo: (() => void)[] = [];
    let gone = false;

    void (async () => {
      await document.fonts.load('600 100px "Bricolage Grotesque Variable"', '0123456789').catch(() => {});
      if (gone) return;
      const p = await natural1({
        stage: el,
        theme: night() ? 'night' : 'day',
        still,
        unit: () => shape.current.unit(el.clientWidth, el.clientHeight),
        origin: () => shape.current.origin(el.clientWidth, el.clientHeight),
        light: shape.current.light,
        digit: shape.current.digit,
        over: (ctx, box, feet) => shape.current.over?.(ctx, box, feet),
      });
      if (gone) return p.destroy();
      player.current = p;
      undo.push(
        () => (p.destroy(), (player.current = null)),
        p.on('says', (e) => set((s) => ({ ...s, heading: e.heading, sentence: e.sentence, value: e.value }))),
        p.on('busy', (e) => set((s) => ({ ...s, busy: e.busy, settled: !e.busy }))),
        p.on('cue', (e) => e.name === 'settled' && set((s) => ({ ...s, settled: true }))),
      );
      const size = new ResizeObserver(() => p.layout());
      size.observe(el);
      const lightSwitch = new MutationObserver(() => void p.setTheme(night() ? 'night' : 'day'));
      lightSwitch.observe(root, { attributes: true, attributeFilter: ['class'] });
      undo.push(() => size.disconnect(), () => lightSwitch.disconnect());
      const more = shape.current.onPlayer?.(p);
      if (more) undo.push(more);

      if (ask.has('act')) p.seek(ask.get('act')!, Number(ask.get('t') ?? 0));
      else {
        p.start();
        if (still) for (let i = Number(ask.get('roll') ?? 0); i > 0; i--) p.roll();
      }
      await p.drawn;
      if (gone) return;
      set((s) => ({ ...s, ready: true, still, ...(still ? { busy: false, settled: true } : {}) }));
      requestAnimationFrame(() => requestAnimationFrame(() => (root.dataset.ready = '1')));
    })();

    return () => {
      gone = true;
      undo.reverse().forEach((f) => f());
      delete root.dataset.ready;
    };
  }, [stage]);

  const roll = useCallback(() => void player.current?.roll(), []);
  return { ...state, roll, player };
}
