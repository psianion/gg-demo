import { useEffect, useRef, useState } from 'react';
import { frameHooks } from '../stage/bus';
import { film, secsAt, U_MAX } from '../stage/clock';
import { ArrowLeft, ArrowRight, Pause, Play, Ring } from './Drawn';

// THE FILM'S CONTROLS, over the story: play and pause, the chapters on a pencil line with a mark where the film is, and the
// two ways out. They show for a while as the film opens and whenever the visitor stirs, and always while the film stands;
// playing on undisturbed it has the picture to itself. Out of sight they can still be reached with the keyboard, which
// brings them back. Styles: home.css.

/** they stay this long as the film opens, and after the visitor last stirred */
const OPENING = 3000, STAY = 2500;
/** going back within this many seconds of a chapter's start goes to the one before it */
const AGAIN = 2;
const SAID = { playing: 'Playing', paused: 'Paused', waiting: 'Waiting for your roll', ended: 'The end' };

// the line in a 1000 by 12 box, drawn along twice
const LINE = ['M2 6.4C120 5.2 236 7 352 6.1C470 5.2 588 6.9 706 6.2C804 5.6 902 6.6 998 5.8', 'M8 7.6C160 7.9 330 5.4 498 6.9C660 8.2 830 6.2 992 7.3'];

const chapterAt = (u: number) => film.chapters.reduce((n, c, i) => (u >= c.u - 1e-6 ? i : n), 0);
const along = (u: number) => secsAt(u) / secsAt(U_MAX);
const toggle = () => (film.state === 'playing' || film.state === 'waiting' ? film.pause() : film.play());

/** A way out: its words and an arrow in a ring drawn long, twice round as the play button's is, with the page's paper inside
 *  it; and the pencil line that is drawn under the words as the pointer or the keyboard comes */
const RING = [
  'M110.6 1.1C116.4 1.1 122.3 0.6 128.1 1.1 133.7 1.6 140.5 0.3 144.7 4 148.8 7.6 151.1 14.5 149.3 19.7 147.5 24.9 141.3 27.7 136 29.2 130.5 30.9 124.4 28.9 118.6 28.9 112.7 28.9 106.9 28.8 101.1 29 95.2 29.1 89.4 29.6 83.6 29.8 77.7 29.9 71.9 29.8 66.1 29.8 60.2 29.8 54.4 29.5 48.6 29.6 42.7 29.6 36.9 30 31.1 30.1 25.2 30.2 19 32.2 13.5 30.2 8.3 28.3 2.8 24.4 1.2 19.2 -0.4 13.9 1.1 6.8 5.2 3.2 9.5 -0.5 16.5 1.2 22.3 0.8 28.1 0.4 33.9 0.9 39.8 0.9 45.6 0.8 51.4 0.5 57.3 0.5 63.1 0.5 68.9 1.2 74.8 0.9 80.6 0.6 86.4 -0.7 92.3 -1.1 98.1 -1.6 103.9 -1.5 109.8 -1.8 115.6 -2.1 121.4 -2.6 127.3 -3',
  'M34.8 0.7C40.5 1 46.2 1.3 51.9 1.5 57.6 1.7 63.3 1.9 69 1.9 74.7 1.9 80.5 1.6 86.2 1.7 91.9 1.9 97.6 2.6 103.3 2.7 109 2.9 114.7 2.7 120.4 2.8 126.1 2.8 132 1.4 137.4 3 142.4 4.5 148.7 6.8 150.2 11.7 151.7 16.7 148.2 22.7 144.3 26.2 140.2 29.9 134 30.7 128.5 31.3 122.9 32 117.1 30.5 111.4 30.1 105.7 29.6 100 28.8 94.3 28.6 88.6 28.4 82.9 28.3 77.2 28.8 71.4 29.2 65.8 31.1 60.1 31.3 54.3 31.5 48.7 30.3 42.9 30.1 37.2 30 31.5 30.4 25.8 30.2 20.2 29.9 13.9 31.3 9 28.4 4.3 25.6 -0.7 20.3 -0.3 14.8 0.2 9.5 6 5.4 10.9 3.3 16 1.1 22.1 2.6 27.7 2.7 33.4 2.8 39.1 3.4 44.8 3.8',
];
const Way = ({ words }: { words: string }) => (
  <>
    <svg className="film-ring" viewBox="0 0 150 30" preserveAspectRatio="none" aria-hidden="true">
      <rect className="drawn-paper" x={0.5} y={0.5} width={149} height={29} rx={14.5} />
      <path d={RING[0]} />
      <path className="drawn-second" d={RING[1]} />
    </svg>
    <span>
      {words}
      <svg className="film-stroke" viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true">
        <path d="M1 3.6C22 2.4 46 4 66 3.1C78 2.6 90 3.4 99 2.7" pathLength={1} />
      </svg>
    </span>
  </>
);

export default function Film({ onBack, onSkip }: { onBack: () => void; onSkip: () => void }) {
  const root = useRef<HTMLDivElement>(null);
  const line = useRef<HTMLDivElement>(null);
  const [state, setState] = useState(film.state);
  const [now, setNow] = useState(0);
  const [stirred, setStirred] = useState(true);
  const [held, setHeld] = useState(false); // the pointer is on them, or the keyboard is
  const [, setLong] = useState(0); // the film's length, which changes once, as the party comes in
  const back = useRef(onBack);
  back.current = onBack;

  // where the film is, every frame
  useEffect(() => {
    const hook = () => {
      setState(film.state);
      setNow(chapterAt(film.bound));
      setLong(secsAt(U_MAX));
      line.current?.style.setProperty('--at', String(along(film.bound)));
      root.current?.classList.toggle('low', film.bound > 8.2);
    };
    frameHooks.push(hook);
    return () => {
      frameHooks.splice(frameHooks.indexOf(hook), 1);
    };
  }, []);

  useEffect(() => {
    let away = window.setTimeout(() => setStirred(false), OPENING);
    const stir = () => {
      setStirred(true);
      clearTimeout(away);
      away = window.setTimeout(() => setStirred(false), STAY);
    };
    const key = (e: KeyboardEvent) => {
      stir();
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
      const on = (e.target as Element).closest?.('button, a, input, select, textarea') ?? null;
      if (e.key === 'Escape') back.current();
      else if (e.key === ' ') {
        if (on) return; // (it presses what has the focus)
        e.preventDefault();
        if (!e.repeat) toggle();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        // a chip or a link the keyboard is on keeps its own keys (the Roll, which is given the focus, does not)
        if (on && !on.matches('.roll') && !root.current?.contains(on) && on.matches(':focus-visible')) return;
        e.preventDefault();
        const u = film.bound, i = chapterAt(u), start = film.chapters[i].u;
        const to = e.key === 'ArrowRight' ? i + 1 : secsAt(u) - secsAt(start) < AGAIN ? i - 1 : i;
        if (to < film.chapters.length) film.seek(film.chapters[Math.max(0, to)].u);
      }
    };
    window.addEventListener('pointermove', stir, { passive: true });
    window.addEventListener('pointerdown', stir, { passive: true });
    window.addEventListener('keydown', key);
    return () => {
      clearTimeout(away);
      window.removeEventListener('pointermove', stir);
      window.removeEventListener('pointerdown', stir);
      window.removeEventListener('keydown', key);
    };
  }, []);

  const runs = state === 'playing' || state === 'waiting';
  return (
    <div
      className={`film${state !== 'playing' || stirred || held ? ' on' : ''}`}
      ref={root}
      role="group"
      aria-label="The film"
      onPointerOver={(e) => e.pointerType !== 'touch' && setHeld(true)}
      onPointerLeave={(e) => e.pointerType !== 'touch' && setHeld(false)}
      onFocus={(e) => e.target.matches(':focus-visible') && setHeld(true)}
      onBlur={() => setHeld(false)}
    >
      <div className="film-ways">
        <button type="button" onClick={onBack}>
          <Way words="Back to the page" />
          <ArrowLeft />
        </button>
        <button type="button" onClick={onSkip}>
          <Way words="Skip to the site" />
          <ArrowRight />
        </button>
      </div>
      <div className="film-bar">
        <button type="button" className="film-play" aria-label={runs ? 'Pause' : 'Play'} onClick={toggle}>
          <Ring way={1} />
          {runs ? <Pause /> : <Play />}
        </button>
        <div className="film-line" ref={line}>
          <svg viewBox="0 0 1000 12" preserveAspectRatio="none" aria-hidden="true">
            <path className="film-under" d={LINE[0]} />
            {LINE.map((d) => (
              <path key={d} d={d} />
            ))}
          </svg>
          <svg className="film-gone" viewBox="0 0 1000 12" preserveAspectRatio="none" aria-hidden="true">
            <path d={LINE[0]} />
          </svg>
          {film.chapters.map((c, i) => (
            <button
              key={c.u}
              type="button"
              className="film-mark"
              style={{ left: `${along(c.u) * 100}%` }}
              aria-label={`Chapter ${i + 1} of ${film.chapters.length}`}
              aria-current={i === now ? 'step' : undefined}
              onClick={() => film.seek(c.u)}
            >
              <svg viewBox="0 0 8 20" aria-hidden="true">
                <path className="film-under" d="M4.4 2.6C3.8 7.4 4.3 12.4 3.7 17.4" />
                <path d="M4.4 2.6C3.8 7.4 4.3 12.4 3.7 17.4" />
              </svg>
            </button>
          ))}
          <span className="film-at" aria-hidden="true">
            <Ring way={3} />
          </span>
        </div>
      </div>
      <p className="sr-only" aria-live="polite">
        {SAID[state]}
      </p>
    </div>
  );
}
