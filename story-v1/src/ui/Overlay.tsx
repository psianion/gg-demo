import { useEffect, useRef, useState } from 'react';
import { frameHooks, live, room, sceneOut, table } from '../stage/bus';
import { NAMES } from '../island/table';
import { themeTo } from '../site/theme';
import { clock } from '../stage/clock';
import { lerp, seg, settle, smooth, window01 } from '../stage/ease';
import { click, shownAs, storyVisit, type Chip } from '../stage/state';
import { Glyph } from './Glyph';
import { links } from '../site/content/links';
import EndCard from './EndCard';
import './overlay.css';

// The DOM over the canvas. Everything here is shown, hidden and moved by u in ONE
// frame hook that runs inside the canvas loop, so type and picture can't disagree.

// `cue`: it tells of something that is done, so it waits for the performance (island/act.ts) as well as the scroll; the
// span is table.json's (cues.captions, that index) once the island has read it; a and b are the old film's
interface Cap { a: number; b: number; text: string; small?: boolean; cue?: number }
const CAPTIONS: Cap[] = [
  { a: 0.9, b: 2.05, text: 'Every world needs a stagehand.' }, // whole by 1.2, as the goblin hauls
  { a: 2.3, b: 4.0, text: 'You decide. He does.' },
  // Beat 3's cues: the party's arrival, and his line once the hit has landed (the crit, the file's second, is the turn
  // pill's)
  { a: 8.4, b: 10.1, text: 'Your players sit down. The table’s already set.', cue: 0 },
  { a: 12.6, b: 12.98, text: 'You’re welcome.', small: true, cue: 2 },
  { a: 13.5, b: 15.05, text: 'Runs on the GM’s machine. Nothing for players to install.' },
  { a: 15.1, b: 16.15, text: 'They never see me. That’s the job.' },
];
const ROOM_U = 13; // captions from here are over the room (island/room.ts)
// the scroll gone on by itself takes the table's words away here, said or not (past it the performance may be put at
// its end: act.ts FAST.lost)
const LEFT: [number, number] = [ROOM_U, ROOM_U + 0.05];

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
    const roll = q<HTMLButtonElement>('.roll');
    const plates = [...el.querySelectorAll<HTMLElement>('.plate')];
    const plateSize: [number, number][] = []; // each name's box, measured once it has one
    const damage = q('.damage');
    // the throw leaves from the Roll button, wherever the window has put it (island/table.ts)
    table.from = () => {
      const box = el.getBoundingClientRect(), r = roll.getBoundingClientRect();
      if (!box.width || !r.width) return null;
      return { x: ((r.left + r.width / 2 - box.left) / box.width) * 2 - 1, y: 1 - ((r.top + r.height / 2 - box.top) / box.height) * 2 };
    };
    const at = (p: { x: number; y: number }, e: HTMLElement, dy: number) =>
      (e.style.transform = `translate(${((p.x + 1) / 2) * el.clientWidth}px, ${((1 - p.y) / 2) * el.clientHeight + dy}px) translate(-50%, 0)`);
    const join = q('.join-chip');
    const chrome = q('.product');
    const chromeParts = [...chrome.querySelectorAll<HTMLElement>('[data-from]')];
    const dim = q('.product-dim');
    const card = q('.card-stack');
    let lastWx = '';
    let last = -1, lastP = -1;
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
      // how far the story has got: as far as the scroll, and what is acted no further than it has been
      const p = table.p ?? u, told = Math.min(u, p), left = 1 - smooth(seg(u, LEFT[0], LEFT[1]));
      // the turn pill follows the die (island/table.ts), the names and the number follow the figures: all of them
      // change while u stands still. Without the kit island the old film's timings stand
      const st = table.roll ? table.pill : u < 11.6 ? 'turn' : u < 12.24 ? 'one' : 'hit';
      const face = st === 'one' ? 1 : st === 'twenty' ? 2 : st === 'hit' ? 3 : 0;
      pillTexts.forEach((t, i) => t.classList.toggle('on', i === face));
      pill.classList.toggle('crit', st === 'hit');
      roll.classList.toggle('on', st === 'roll' || st === 'rolling');
      roll.disabled = st !== 'roll';
      plates.forEach((p, i) => {
        const to = table.plates[i];
        let k = (to?.k ?? 0) * left;
        const D = table.die;
        if (to && D) {
          // a name gives way to the die: its box (centred under its figure's feet, 10 px down: `at`) against the
          // die's disc, gone where they touch, whole half the die's reach away
          const W = el.clientWidth, H = el.clientHeight;
          if (!plateSize[i]?.[0]) plateSize[i] = [p.offsetWidth, p.offsetHeight];
          const [w, h] = plateSize[i];
          const cx = ((to.x + 1) / 2) * W, top = ((1 - to.y) / 2) * H + 10;
          const dx = ((D.x + 1) / 2) * W, dy = ((1 - D.y) / 2) * H, r = (D.r * H) / 2;
          const gap = Math.hypot(Math.max(cx - w / 2, Math.min(dx, cx + w / 2)) - dx, Math.max(top, Math.min(dy, top + h)) - dy) - r;
          k *= smooth(clamp01(gap / (r * 0.5)));
        }
        p.style.visibility = k > 0.001 ? 'visible' : 'hidden';
        if (!to || k <= 0.001) return;
        p.style.opacity = String(k);
        at(to, p, 10);
      });
      const hit = table.damage;
      damage.style.visibility = hit ? 'visible' : 'hidden';
      if (hit) {
        damage.style.opacity = String(window01(hit.k, 0, 1, 0.25) * left);
        at(hit, damage, -48 * smooth(hit.k) - 30);
      }
      if (Math.abs(u - last) < 1e-5 && Math.abs(p - lastP) < 1e-5) return;
      last = u;
      lastP = p;

      CAPTIONS.forEach((c, i) => {
        const [a, b] = (c.cue !== undefined && table.captions?.[c.cue]?.show) || [c.a, c.b];
        const at = c.cue === undefined ? u : told;
        const o = window01(at, a, b, 0.14) * (c.cue === undefined ? 1 : left);
        const draw = smooth(seg(at, a, a + 0.3));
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
        caps[i].style.transform = `translate(-50%, ${lerp(8, 0, smooth(seg(at, a, a + 0.25)))}px)`;
      });

      const ro = window01(u, 1.85, 8.2, 0.2);
      rail.style.opacity = String(ro);
      rail.style.visibility = ro > 0.001 ? 'visible' : 'hidden';
      rail.style.setProperty('--slide', `${(1 - smooth(seg(u, 1.85, 2.1))) * 24 - smooth(seg(u, 7.95, 8.2)) * 24}px`);

      const po = window01(told, 8.55, 12.98, 0.15) * left;
      pill.style.opacity = String(po);
      pill.style.visibility = po > 0.001 ? 'visible' : 'hidden';

      const wo = window01(u, 0.35, 16.95, 0.25);
      join.style.opacity = String(wo);
      join.style.visibility = wo > 0.001 ? 'visible' : 'hidden';

      // Beat 5: the island becomes the product canvas — chrome draws in, then dims
      const ci = seg(u, 16.85, 17.25);
      chrome.style.visibility = ci > 0 ? 'visible' : 'hidden';
      chromeParts.forEach((p, i) => {
        const k = settle(seg(ci, i * 0.08, 0.6 + i * 0.08));
        const from = p.dataset.from!;
        const d = (1 - k) * 100;
        p.style.transform = from === 'top' ? `translateY(${-d}%)` : from === 'left' ? `translateX(${-d}%)` : from === 'right' ? `translateX(${d}%)` : `translateY(${d}%)`;
        p.style.opacity = String(smooth(clamp01(k * 2)));
      });
      const dm = smooth(seg(u, 17.25, 17.7));
      dim.style.opacity = String(dm * 0.62);
      dim.style.visibility = dm > 0 ? 'visible' : 'hidden';
      const ck = seg(u, 17.3, 17.85);
      card.style.visibility = ck > 0 ? 'visible' : 'hidden';
      card.style.opacity = String(smooth(clamp01(ck * 2.2)));
      card.style.transform = `translate(-50%, calc(-50% + ${(1 - settle(ck)) * 46}px)) rotate(${(1 - settle(ck)) * -1.6}deg)`;
      // the third and last look: his head rises from behind the card over its top edge (room.json beat5)
      card.style.setProperty('--rise', String(smooth(seg(u, 17.62, 17.8))));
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
              <Glyph name={c.id === 'weather' ? `weather-${wx}` : c.id} />
            </span>
            <span className="chip-label">{c.label}</span>
            <svg className="chip-tick" viewBox="0 0 14 12" aria-hidden="true">
              <path d="M1.5 6.5 L5 10 L12.5 1.5" />
            </svg>
          </button>
        ))}
      </nav>

      <div className="turn-pill" aria-live="polite">
        <span className="on">
          &#9656; Rook&rsquo;s turn
          <button type="button" className="roll" onClick={() => table.roll?.()} aria-label="Roll the d20 for Rook">
            <D20 /> Roll
          </button>
        </span>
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

      {(['fighter', 'warlock', 'monk', 'bard'] as const).map((w) => (
        <span key={w} className="plate" aria-hidden="true">
          {NAMES[w]}
        </span>
      ))}
      <b className="damage" aria-hidden="true">
        20
      </b>

      <a className="join-chip" href={links.discord.href}>
        Join the Discord
      </a>

      <div className="product" aria-hidden="true">
        <div className="pc-top" data-from="top">
          <b>Good Goblin</b>
          <span className="pc-tabs"><i className="on">Map</i><i>Table</i><i>Bot</i></span>
          <span className="pc-session">Session 12 &middot; The Sunken Road</span>
          <span className="pc-live">&#9679; live</span>
        </div>
        <div className="pc-left" data-from="left">
          {['Select', 'Paint', 'Props', 'Fog', 'Tokens', 'Light'].map((t) => (
            <i key={t}>{t}</i>
          ))}
        </div>
        <div className="pc-right" data-from="right">
          <h4>Initiative</h4>
          {['Rook 18', 'Skeleton 15', 'Mira 14', 'Bram 11', 'Skeleton 9', 'Tess 6', 'Skeleton 4'].map((t) => (
            <p key={t}>{t}</p>
          ))}
        </div>
        <div className="pc-bottom" data-from="bottom">
          <span>Discord &middot; 4 players connected</span>
          <span>Layer: Ground</span>
        </div>
      </div>
      <div className="product-dim" />

      <div className="card-stack">
        {/* behind the card: his head, 0.56 of its height down on the card's top edge at rest (room.json beat5) */}
        <img
          className="peek-head"
          src="/models/kit/peek_head.png"
          srcSet="/models/kit/peek_head.png 1x, /models/kit/peek_head@2x.png 2x"
          alt=""
          aria-hidden="true"
        />
        <EndCard />
      </div>
    </div>
  );
}

const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** The d20's mark in the pill: its outline in ink, a number on its face once it has one. */
function D20({ n }: { n?: number }) {
  return (
    <svg className="d20" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 2 L21 7 L21 17 L12 22 L3 17 L3 7 Z" />
      <path d="M12 2 L7.5 9.5 L16.5 9.5 Z M7.5 9.5 L3 17 M16.5 9.5 L21 17 M7.5 9.5 L12 22 M16.5 9.5 L12 22 M3 7 L7.5 9.5 M21 7 L16.5 9.5" opacity={n ? 0.35 : 1} />
      {n !== undefined && (
        <text x="12" y="16.2" textAnchor="middle">
          {n}
        </text>
      )}
    </svg>
  );
}
