import { useEffect, useRef, useState } from 'react';
import { frameHooks, live, room, sceneOut, table } from '../stage/bus';
import { themeTo } from '../site/theme';
import { clock, film, secsAt } from '../stage/clock';
import { lerp, seg, settle, smooth, window01 } from '../stage/ease';
import { click, shownAs, storyVisit, type Chip } from '../stage/state';
import { Die, LightIcon, Slip, SwordsIcon, WeatherIcon } from './Drawn';
import TableFrame from './TableFrame';
import './overlay.css';

// The DOM over the canvas. Everything here is shown, hidden and moved by u in ONE
// frame hook that runs inside the canvas loop, so type and picture can't disagree.

// a, b: its span of u. It comes and goes in seconds of the film (CAP), whatever the pace of the place it is at. `cue`: the
// span is table.json's (cues.captions, that index) once the island has read it; a and b are the old film's. `till`: it stays
// on past that span's end, to be read
interface Cap { a: number; b: number; text: string; small?: boolean; cue?: number; till?: number }
const CAP = { fade: 0.25, drawn: 0.35 };
const CAPTIONS: Cap[] = [
  { a: 0.9, b: 2.05, text: 'Every world needs a stagehand.' }, // whole by 1.2, as the goblin hauls
  { a: 2.3, b: 4.0, text: 'You decide. He does.' },
  // Beat 3's cues: the party's arrival, and his line once the hit has landed (the crit, the file's second, is the turn
  // pill's)
  { a: 8.4, b: 10.1, text: 'Your players sit down. The table’s already set.', cue: 0 },
  { a: 12.6, b: 12.98, text: 'You’re welcome.', small: true, cue: 2, till: 13.36 },
  // the room's two, one straight after the other, over its reveals and the cheer
  { a: 13.37, b: 16.01, text: 'Runs on the GM’s machine. Nothing for players to install.' },
  { a: 16.015, b: 16.85, text: 'They never see me. That’s the job.' },
];
const ROOM_U = 13; // captions from here are over the room (island/room.ts)

const CHIPS: { id: Chip; label: string; seg: [number, number] }[] = [
  { id: 'light', label: 'Light', seg: [2, 4] },
  { id: 'weather', label: 'Weather', seg: [4, 6] },
  { id: 'encounters', label: 'Encounters', seg: [6, 8] },
];

export default function Overlay() {
  const root = useRef<HTMLDivElement>(null);
  const [wx, setWx] = useState<'clear' | 'rain' | 'snow'>('clear');
  const [used, setUsed] = useState<Record<Chip, boolean>>({ light: false, weather: false, encounters: false });

  useEffect(() => {
    const el = root.current!;
    const q = <T extends HTMLElement>(s: string) => el.querySelector(s) as T;
    const caps = [...el.querySelectorAll<HTMLElement>('.caption')];
    const rail = q('.rail');
    const chips = [...el.querySelectorAll<HTMLElement>('.chip')];
    const pill = q('.turn-pill');
    const pillTexts = [...pill.querySelectorAll<HTMLElement>(':scope > span')];
    const ask = q('.ask');
    const roll = q<HTMLButtonElement>('.roll');
    let asked = false; // the Roll has been given the focus, this time round
    const damage = q('.damage');
    // the throw leaves from the Roll button, wherever the window has put it (island/table.ts)
    table.from = () => {
      const box = el.getBoundingClientRect(), r = roll.getBoundingClientRect();
      if (!box.width || !r.width) return null;
      return { x: ((r.left + r.width / 2 - box.left) / box.width) * 2 - 1, y: 1 - ((r.top + r.height / 2 - box.top) / box.height) * 2 };
    };
    const at = (p: { x: number; y: number }, e: HTMLElement, dy: number) =>
      (e.style.transform = `translate(${((p.x + 1) / 2) * el.clientWidth}px, ${((1 - p.y) / 2) * el.clientHeight + dy}px) translate(-50%, 0)`);
    const chrome = q('.product');
    const chromeParts = [...chrome.querySelectorAll<HTMLElement>('[data-from]')];
    let lastWx = '';
    let last = -1;
    // this is the story's DOM: a visit to it starts here, and what is clicked in it holds only till it ends
    storyVisit(true);

    const hook = (u: number) => {
      // the site's colours follow the island's look (site/theme.ts), blended, every surface at once
      themeTo(sceneOut.night, sceneOut.rain, sceneOut.snow);
      const island = live.effective?.(u);
      const eff = island && shownAs(island); // a clicked chip shows where it is going at once (state.ts)
      if (eff && eff.weather !== lastWx) {
        lastWx = eff.weather;
        setWx(eff.weather);
      }
      // the chips' states change with a click while u stands still
      chips.forEach((c, i) => {
        const [a, b] = CHIPS[i].seg;
        c.classList.toggle('current', u >= a && u < b);
        const on = !eff ? false : i === 0 ? eff.night > 0.5 : i === 1 ? eff.weather !== 'clear' : eff.shown;
        c.classList.toggle('on', on);
        c.classList.toggle('working', !!eff?.busy[CHIPS[i].id]);
      });
      // the turn pill, the Roll and the number follow the die (island/table.ts), and change while u stands still. Without the kit island the old film's timings stand
      const st = table.roll ? table.pill : u < 11.6 ? 'turn' : u < 12.24 ? 'one' : 'hit';
      const face = st === 'one' ? 1 : st === 'twenty' ? 2 : st === 'hit' ? 3 : 0;
      pillTexts.forEach((t, i) => t.classList.toggle('on', i === face));
      pill.classList.toggle('crit', st === 'hit');
      // the die is offered: the picture is veiled and the Roll is in the middle of it, with the focus on it as soon as it
      // can have it (not under a cut's paper). The pill gives way to it
      const asks = st === 'roll';
      ask.classList.toggle('on', asks);
      pill.classList.toggle('away', asks);
      roll.disabled = !asks;
      if (!asks) asked = false;
      else if (!asked && film.veil === 0) {
        roll.focus({ preventScroll: true });
        asked = document.activeElement === roll;
      }
      const hit = table.damage;
      damage.style.visibility = hit ? 'visible' : 'hidden';
      if (hit) {
        damage.style.opacity = String(window01(hit.k, 0, 1, 0.25));
        at(hit, damage, -48 * smooth(hit.k) - 30);
      }
      if (Math.abs(u - last) < 1e-5) return;
      last = u;

      CAPTIONS.forEach((c, i) => {
        const [a, b] = (c.cue !== undefined && table.captions?.[c.cue]?.show) || [c.a, c.b];
        const now = secsAt(u), from = secsAt(a);
        const o = window01(now, from, secsAt(c.till ?? b), CAP.fade);
        const draw = smooth(seg(now, from, from + CAP.drawn));
        caps[i].style.opacity = String(o);
        caps[i].style.visibility = o > 0.001 ? 'visible' : 'hidden';
        // over the room the caption turns pale on a dark glow as the paint crosses the wall behind it: the paint's
        // share along its line, from one end to the other
        if (c.a >= ROOM_U && o > 0.001 && room.painted) {
          const box = el.getBoundingClientRect(), r = caps[i].getBoundingClientRect();
          const y = 1 - ((r.top + r.height / 2 - box.top) / box.height) * 2;
          let k = 0;
          for (let j = 0; j < 9; j++) k += room.painted(((r.left + (r.width * j) / 8 - box.left) / box.width) * 2 - 1, y) / 9;
          caps[i].style.setProperty('--dark', k.toFixed(3));
        }
        caps[i].style.clipPath = `inset(-20% ${(1 - draw) * 100}% -20% 0)`;
        caps[i].style.transform = `translate(-50%, ${lerp(8, 0, smooth(seg(now, from, from + CAP.drawn)))}px)`;
      });

      const ro = window01(u, 1.85, 8.2, 0.2);
      rail.style.opacity = String(ro);
      rail.style.visibility = ro > 0.001 ? 'visible' : 'hidden';
      rail.style.setProperty('--slide', `${(1 - smooth(seg(u, 1.85, 2.1))) * 24 - smooth(seg(u, 7.95, 8.2)) * 24}px`);

      const po = window01(u, 8.55, 12.98, 0.15);
      pill.style.opacity = String(po);
      pill.style.visibility = po > 0.001 ? 'visible' : 'hidden';

      // Beat 5: the island becomes the product's map: its cards come in round it, and there the film ends
      const ci = seg(u, 16.85, 17.25);
      chrome.style.visibility = ci > 0 ? 'visible' : 'hidden';
      chromeParts.forEach((p, i) => {
        const k = settle(seg(ci, i * 0.08, 0.6 + i * 0.08));
        const from = p.dataset.from!;
        const d = (1 - k) * 100;
        p.style.transform = from === 'top' ? `translateY(${-d}%)` : from === 'left' ? `translateX(${-d}%)` : from === 'right' ? `translateX(${d}%)` : `translateY(${d}%)`;
        p.style.opacity = String(smooth(clamp01(k * 2)));
      });
    };
    frameHooks.push(hook);
    return () => {
      frameHooks.splice(frameHooks.indexOf(hook), 1);
      table.from = null;
      storyVisit(false);
    };
  }, []);

  const press = (id: Chip) => {
    const eff = live.effective?.(clock.u);
    if (!eff) return;
    click(id, eff);
    setUsed((u) => ({ ...u, [id]: true }));
  };

  return (
    <div id="overlay" ref={root}>
      {CAPTIONS.map((c) => (
        <p key={c.text} className={`caption${c.small ? ' small' : ''}${c.a >= ROOM_U ? ' room' : ''}`}>
          {c.text}
        </p>
      ))}

      <nav className="rail" aria-label="Try the canvas">
        {CHIPS.map((c) => (
          <button
            key={c.id}
            type="button"
            className={`chip${used[c.id] ? ' used' : ''}`}
            onClick={() => press(c.id)}
          >
            <span className="chip-ring">
              {c.id === 'light' ? <LightIcon /> : c.id === 'weather' ? <WeatherIcon now={wx} /> : <SwordsIcon />}
            </span>
            <span className="chip-label">{c.label}</span>
            <svg className="chip-tick" viewBox="0 0 14 12" aria-hidden="true">
              <path d="M1.5 6.5 L5 10 L12.5 1.5" />
            </svg>
          </button>
        ))}
      </nav>

      <div className="turn-pill" aria-live="polite">
        <span className="on">&#9656; Rook&rsquo;s turn</span>
        <span>
          Rook rolled <D20 n={1} />
        </span>
        <span>
          Rook rolled <D20 n={20} />
        </span>
        <span>
          <D20 n={20} /> Critical hit!
        </span>
      </div>

      <b className="damage" aria-hidden="true">
        20
      </b>

      {/* the Roll, over the veiled picture. (Paused meanwhile, the film goes on from the press) */}
      <div className="ask">
        <p className="ask-line">
          <Slip />
          <span>Rook&rsquo;s turn</span>
        </p>
        <button
          type="button"
          className="roll"
          aria-label="Roll the d20 for Rook"
          onClick={() => {
            table.roll?.();
            film.play();
          }}
        >
          <Die word="Roll" />
        </button>
      </div>

      <TableFrame />
    </div>
  );
}

const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** The d20's mark in the pill: its outline in ink, a number on its face. */
function D20({ n }: { n: number }) {
  return (
    <svg className="d20" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 2 L21 7 L21 17 L12 22 L3 17 L3 7 Z" />
      <path d="M12 2 L7.5 9.5 L16.5 9.5 Z M7.5 9.5 L3 17 M16.5 9.5 L21 17 M7.5 9.5 L12 22 M16.5 9.5 L12 22 M3 7 L7.5 9.5 M21 7 L16.5 9.5" opacity={0.35} />
      <text x="12" y="16.2" textAnchor="middle">
        {n}
      </text>
    </svg>
  );
}
