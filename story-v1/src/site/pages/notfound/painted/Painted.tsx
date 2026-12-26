import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import { Link } from 'react-router';
import { signpost, type Board } from '../../../content/notfound';
import type { Player } from '../natural1';
import { useNatural1 } from '../useNatural1';
import { brushDie, brushGoblin } from './gouache';
import './painted.css';

// The 404 as a small gouache painting on the site's paper. The camp is painted ahead of time (mockups/404/paint) into two pictures a
// theme: the scene, and a sheet of the things that stand in it; the die and the goblin are painted over as they move (gouache.ts). The CSS places them in scene units (--u px each) from
// the die's place, so the paint, the die and the goblin keep together at every size.

const FLIES = [0, 1, 2, 3];
// how far each painting reaches from the die's place, in scene units, and how wide it is
const WIDE = { across: 7.5, up: 2.5, down: 0.86, line: 36 };
const TALL = { across: 3.95, up: 4.62, down: 1.52, line: 66 };
/** the picture in its window: as large as fits whole, low on the page, with the painted line in the paper over it.
    CSS picks the same painting by the same rule */
function frame(w: number, h: number) {
  const art = matchMedia('(max-aspect-ratio: 1/1)').matches ? TALL : WIDE, reach = art.up + art.down;
  const room = h - art.line - 44, u = Math.min(w / art.across, room / reach), spare = room - u * reach;
  const y = h - 22 - spare * 0.15 - u * art.down;
  return { u, x: w / 2, y, line: y - u * art.up - 12 - spare * 0.3 };
}

/** dust where the die lands: three painted puffs, thrown out and gone */
function dust(p: Player, layer: HTMLElement) {
  return p.on('impact', ({ x, y, strength }) => {
    if (strength < 0.3) return;
    for (let i = 0; i < 3; i++) {
      const puff = document.createElement('i');
      puff.className = 'n1p-puff';
      puff.dataset.n = String(i);
      puff.style.left = x + 'px';
      puff.style.top = y + 'px';
      layer.append(puff);
      const side = i - 1, far = (0.42 + 0.3 * strength) * frame(layer.clientWidth, layer.clientHeight).u;
      const s = 0.5 + strength * 0.5;
      puff
        .animate(
          [
            { transform: `translate(-50%, -60%) translate(${side * far * 0.55}px, 0) scale(${s * 0.5})`, opacity: 0.95 },
            { transform: `translate(-50%, -60%) translate(${side * far * 1.25}px, ${side ? -far * 0.18 : far * 0.3}px) scale(${s * 1.15})`, opacity: 0 },
          ],
          { duration: 460 + 260 * strength, easing: 'cubic-bezier(0.16, 0.8, 0.3, 1)', fill: 'both' },
        )
        .finished.then(() => puff.remove(), () => puff.remove());
    }
  });
}

/** one plank, cut to its label */
function Plank({ board, i }: { board: Board; i: number }) {
  // which of the painted planks this one is cut from: two for each way it can point
  const from = { className: board.points, style: { '--row': (board.points === 'left' ? 2 : 0) + ((i >> 1) % 2) } as CSSProperties };
  const face = (
    <>
      {i > 0 && <i className="n1p-cast" />}
      <span>{board.label}</span>
    </>
  );
  return (
    <li>
      {board.to.startsWith('/') ? (
        <Link to={board.to} {...from}>
          {face}
        </Link>
      ) : (
        <a href={board.to} target="_blank" rel="noopener noreferrer" {...from}>
          {face}
        </a>
      )}
    </li>
  );
}

export default function Painted() {
  const stage = useRef<HTMLDivElement>(null);
  const puffs = useRef<HTMLDivElement>(null);
  const camp = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const play = useNatural1(stage, {
    unit: (w, h) => frame(w, h).u,
    origin: frame,
    light: { day: [-5.5, 6.6, 3.4], night: [-5.4, 4.8, 2.6] },
    over: (ctx, box, feet) => brushGoblin(ctx, box, feet, frame(stage.current!.clientWidth, stage.current!.clientHeight).u),
    onPlayer(p) {
      const undo = [brushDie(p, camp.current!), dust(p, puffs.current!)];
      return () => undo.forEach((f) => f());
    },
  });

  // before the first paint: the line hangs from the picture's place
  useLayoutEffect(() => {
    const el = stage.current!;
    const read = () => setSize({ w: el.clientWidth, h: el.clientHeight });
    read();
    const watch = new ResizeObserver(read);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);

  // the paint is on before anything is shown
  const [painted, setPainted] = useState(false);
  useEffect(() => {
    let gone = false;
    const css = getComputedStyle(camp.current!);
    const wait = ['--camp', '--kit', '--sign', '--die', '--coat', '--shade'].map((name) => {
      const img = new Image();
      img.src = css.getPropertyValue(name).replace(/^url\(["']?|["']?\)$/g, '');
      return img.decode().catch(() => {});
    });
    void Promise.all(wait).then(() => gone || setPainted(true));
    return () => void (gone = true);
  }, []);

  // the line's last words stay a moment to fade as the new ones come
  const [last, setLast] = useState({ now: play.sentence, was: '' });
  if (last.now !== play.sentence) setLast({ now: play.sentence, was: last.now });

  const at = frame(size.w, size.h);
  const place = { '--u': at.u + 'px', '--ox': at.x + 'px', '--oy': at.y + 'px', '--line-y': at.line + 'px', '--boards': signpost.length } as CSSProperties;
  return (
    <div
      ref={camp}
      className="n1p"
      data-ready={(play.ready && painted) || undefined}
      data-still={play.still || undefined}
      data-value={play.settled ? play.value : undefined}
    >
      {/* the painted line's brush: an outline that wanders, paint thinner in places, and a little of the paper's tooth */}
      <svg className="n1p-defs" aria-hidden="true">
        <filter id="n1p-brush" x="-2%" y="-20%" width="104%" height="140%" colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="4" result="wander" />
          <feDisplacementMap in="SourceGraphic" in2="wander" scale="2.4" xChannelSelector="R" yChannelSelector="G" result="letters" />
          <feTurbulence type="fractalNoise" baseFrequency="0.11 0.16" numOctaves="2" seed="9" result="hairs" />
          <feColorMatrix in="hairs" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.9 0 0 0 -0.72" result="thin" />
          <feComponentTransfer in="letters" result="light">
            <feFuncR type="linear" slope="0.62" intercept="0.2" />
            <feFuncG type="linear" slope="0.62" intercept="0.25" />
            <feFuncB type="linear" slope="0.62" intercept="0.22" />
          </feComponentTransfer>
          <feComposite in="light" in2="thin" operator="in" result="streaks" />
          <feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="2" />
          <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -4 0 0 3.75" result="tooth" />
          <feMerge result="paint">
            <feMergeNode in="letters" />
            <feMergeNode in="streaks" />
          </feMerge>
          <feComposite in="paint" in2="tooth" operator="in" />
        </filter>
      </svg>

      <div className="n1p-scene" style={place}>
        <div className="n1p-line">
          <h1 aria-live="polite" aria-atomic="true">
            <span key={last.now} className={last.was ? 'fresh' : undefined}>
              {last.now}
            </span>
          </h1>
          {last.was && (
            <span key={last.was} className="was" aria-hidden="true">
              {last.was}
            </span>
          )}
        </div>
        <div
          ref={stage}
          className="n1p-stage"
          role="img"
          aria-label="A painted roadside camp at which a big 404 stands in the grass, its zero a red twenty-sided die, with the goblin behind it."
        >
          <div className="n1p-camp" />
          <i className="n1p-shadow goblin" />
          <i className="n1p-shadow die" />
          <i className="n1p-it n1p-post" />
          <i className="n1p-it n1p-lantern" />
          <div className="n1p-pool" />
          <i className="n1p-pole" />
          <i className="n1p-it n1p-four left" />
          <i className="n1p-it n1p-four right" />
          <i className="n1p-it n1p-rays" />
          <canvas className="n1p-die" />
          <i className="n1p-it n1p-blades" />
          <div ref={puffs} className="n1p-puffs" />
          <div className="n1p-flies">{FLIES.map((i) => <i key={i} />)}</div>
          <div className="n1p-grain" />
        </div>
        <button type="button" className="n1p-roll" aria-label="Roll again" aria-disabled={play.busy} onClick={play.roll} />
        <nav className="n1p-sign" aria-label="Signpost">
          <ul>
            {signpost.map((board, i) => (
              <Plank key={board.label} board={board} i={i} />
            ))}
          </ul>
        </nav>
      </div>
    </div>
  );
}
