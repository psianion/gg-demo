import { useEffect, useRef } from 'react';
import { frameHooks } from '../stage/bus';
import { film } from '../stage/clock';
import './table-frame.css';

// THE LAST FRAME OF THE FILM: Table's own screen round the island, in the middle of this story's fight. A picture of the
// product, so it is drawn as the product is (its colours, its cards, plain line icons) and not in the site's pencil; it
// takes no presses. Each card comes in from the edge it is on (`data-from`, Overlay.tsx's frame hook).

// the order of the fight, as the die left it: Rook's blow has just felled the first of the skeletons
const ORDER: { name: string; at: number; hp: number; of: number; monster?: boolean }[] = [
  { name: 'Rook', at: 18, hp: 31, of: 31 },
  { name: 'Skeleton', at: 15, hp: 0, of: 13, monster: true },
  { name: 'Mira', at: 14, hp: 17, of: 17 },
  { name: 'Bram', at: 11, hp: 22, of: 28 },
  { name: 'Skeleton', at: 9, hp: 13, of: 13, monster: true },
  { name: 'Tess', at: 6, hp: 15, of: 21 },
  { name: 'Skeleton', at: 4, hp: 13, of: 13, monster: true },
];

// the icons, in a 24 box
const ICONS = {
  down: 'M6 9.5l6 6 6-6',
  back: 'M14.5 6l-6 6 6 6',
  cross: 'M6.5 6.5l11 11M17.5 6.5l-11 11',
  select: 'M5 4l5.4 15.5 2.6-6.5 6.5-2.6z',
  ping: 'M12 12h.01M8.3 8.3a5.2 5.2 0 0 0 0 7.4M15.7 8.3a5.2 5.2 0 0 1 0 7.4M5.3 5.3a9.5 9.5 0 0 0 0 13.4M18.7 5.3a9.5 9.5 0 0 1 0 13.4',
  measure: 'M15.5 3.5l5 5-12 12-5-5zM12.7 6.3l2.1 2.1M9.7 9.3l2.1 2.1M6.7 12.3l2.1 2.1',
  template: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 2v5M12 17v5M2 12h5M17 12h5',
  draw: 'M4 20l1-4.6L16 4.4a2.2 2.2 0 0 1 3.1 0l.5.5a2.2 2.2 0 0 1 0 3.1l-11 11zM13.8 6.6l3.6 3.6',
  pin: 'M12 21.5s7-6.2 7-11.5a7 7 0 0 0-14 0c0 5.3 7 11.5 7 11.5zM12 7.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z',
  keys: 'M4 5.5h16A1.5 1.5 0 0 1 21.5 7v10a1.5 1.5 0 0 1-1.5 1.5H4A1.5 1.5 0 0 1 2.5 17V7A1.5 1.5 0 0 1 4 5.5zM6.5 9.5h.01M10.2 9.5h.01M13.8 9.5h.01M17.5 9.5h.01M7.5 14.5h9',
  undo: 'M8.5 14L4 9.5 8.5 5M4 9.5h10a5.2 5.2 0 0 1 0 10.4h-3',
  redo: 'M15.5 14L20 9.5 15.5 5M20 9.5H10a5.2 5.2 0 0 0 0 10.4h3',
  invite: 'M9 11a3.6 3.6 0 1 0 0-7.2A3.6 3.6 0 0 0 9 11zM2.5 20.2v-1.4a4.4 4.4 0 0 1 4.4-4.4h4.2a4.4 4.4 0 0 1 4.4 4.4v1.4M19 8v6M16 11h6',
  eye: 'M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  people: 'M9 11a3.6 3.6 0 1 0 0-7.2A3.6 3.6 0 0 0 9 11zM2.5 20.2v-1.4a4.4 4.4 0 0 1 4.4-4.4h4.2a4.4 4.4 0 0 1 4.4 4.4v1.4M16 4.2a3.6 3.6 0 0 1 0 6.4M21.5 20.2v-1.4a4.4 4.4 0 0 0-3.2-4.2',
  fog: 'M6.5 14.5a4.6 4.6 0 0 1 .6-9 5.8 5.8 0 0 1 11 2.1 3.6 3.6 0 0 1-.6 6.9M6 18h11M9 21.5h7',
  map: 'M3 6.5L9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20zM9 4v13.5M15 6.5V20',
  encounter: 'M4 3.5h3l10.5 11M4 3.5v3l11 10.5M13 19.5l6.5-6.5M17 17l3.5 3.5M20 3.5h-3L13 7.7M20 3.5v3L16 10.3M8.5 12.3L4.5 13l6.5 6.5M7 17l-3.5 3.5',
  story: 'M12 6.7c-1.5-1.6-3.6-2.2-9-2.2v13.8c5.4 0 7.5.6 9 2.2 1.5-1.6 3.6-2.2 9-2.2V4.5c-5.4 0-7.5.6-9 2.2zM12 6.7v13.8',
  scenes: 'M3.5 11h17v8a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 19zM3.5 11l-.8-3.7L19 3.5l.8 3.7zM8 6.1l2.6 3.2M13.5 4.8l2.6 3.2',
  dice: 'M5.5 3.5h13a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2zM8.2 8.2h.01M15.8 8.2h.01M12 12h.01M8.2 15.8h.01M15.8 15.8h.01',
  sound: 'M3 9.5h3.7L11.5 5v14l-4.8-4.5H3zM15.5 9a4.6 4.6 0 0 1 0 6M18.6 6a8.8 8.8 0 0 1 0 12',
  minus: 'M5.5 12h13',
  plus: 'M5.5 12h13M12 5.5v13',
  fit: 'M9 4H5.5A1.5 1.5 0 0 0 4 5.5V9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15M15 20h3.5a1.5 1.5 0 0 0 1.5-1.5V15',
  crown: 'M4.6 16.8L2.5 6.5l5.4 4.3L12 4l4.1 6.8 5.4-4.3-2.1 10.3zM5 20.5h14',
};
const Icon = ({ of, size = 16 }: { of: keyof typeof ICONS; size?: number }) => (
  <svg viewBox="0 0 24 24" width={size} height={size}>
    <path d={ICONS[of]} />
  </svg>
);

const TOOLS = [['select', 'V'], ['ping', 'P'], ['measure', 'M'], ['template', 'T'], ['draw', 'D'], ['pin', 'I'], ['keys', '?']] as const;
const TABS = [
  ['fog', 'Fog'], ['map', 'Map'], ['people', 'Tokens'], ['encounter', 'Encounter'], ['story', 'Story'], ['scenes', 'Scenes'], ['dice', 'Dice'], ['sound', 'Sound'],
] as const;
// who is at the table: the Game Master and the four players, each in a colour of their own
const PEOPLE = [['GM', '#b8430f'], ['BR', '#15803d'], ['MI', '#be185d'], ['RO', '#6d3fc0'], ['TE', '#0f766e']];

const share = (hp: number, of: number) => hp / of;
/** one of the party rail's discs: the hit points left as an arc round the name's first letters */
function Disc({ name, hp, of, monster, turn }: { name: string; hp: number; of: number; monster?: boolean; turn: boolean }) {
  return (
    <span className={`tf-disc${monster ? ' small' : ''}${turn ? ' turn' : ''}`}>
      <svg viewBox="0 0 52 52">
        <circle cx="26" cy="26" r="21.8" />
        {hp > 0 && <circle className="tf-arc" cx="26" cy="26" r="21.8" pathLength={1} strokeDasharray={`${share(hp, of)} 1`} transform="rotate(-90 26 26)" />}
      </svg>
      <i>{name.slice(0, 2).toUpperCase()}</i>
    </span>
  );
}

export default function TableFrame() {
  const root = useRef<HTMLDivElement>(null);

  // the film ends here and its controls come up: the dock folds to its tabs and stands over them (table-frame.css)
  useEffect(() => {
    const hook = () => {
      root.current!.classList.toggle('ended', film.state === 'ended');
    };
    frameHooks.push(hook);
    return () => {
      frameHooks.splice(frameHooks.indexOf(hook), 1);
    };
  }, []);

  return (
    <div className="product" ref={root} aria-hidden="true">
      <div className="tf-top">
        <div className="tf-title" data-from="left">
          <div className="tf-card">
            <b>The Sunken Road</b>
            <Icon of="down" />
            <span className="tf-pill">
              <span className="tf-day">Day</span>
              <span className="tf-night">Night</span>
            </span>
          </div>
        </div>
        <div className="tf-fight" data-from="top">
          <div className="tf-card">
            <span className="tf-num">Round 1</span>
            <span className="tf-cut" />
            <b>Rook&rsquo;s turn</b>
            <span className="tf-first">
              <Icon of="back" />
              First turn
            </span>
            <span className="tf-btn on">Next</span>
            <span className="tf-btn">End</span>
          </div>
        </div>
        <div className="tf-people" data-from="right">
          <div className="tf-card">
            <span className="tf-faces">
              {PEOPLE.map(([who, colour]) => (
                <i key={who} style={{ background: colour }}>
                  {who}
                </i>
              ))}
            </span>
            <span className="tf-cut" />
            <span className="tf-undo">
              <Icon of="undo" />
              <Icon of="redo" />
            </span>
            <span className="tf-do">
              <Icon of="invite" /> Invite
            </span>
            <span className="tf-do tf-btn">
              <Icon of="eye" size={14} /> As players see it
            </span>
            <span className="tf-do">
              <Icon of="eye" /> View
            </span>
            <span className="tf-do">
              <Icon of="people" /> Session
            </span>
          </div>
        </div>
      </div>

      <div className="tf-tools" data-from="left">
        <div className="tf-card">
          {TOOLS.map(([icon, key]) => (
            <span key={icon} className={icon === 'select' ? 'on' : undefined}>
              <Icon of={icon} size={18} />
              <sub>{key}</sub>
            </span>
          ))}
        </div>
      </div>

      <div className="tf-party" data-from="right">
        {ORDER.map((c, i) => (
          <Disc key={c.at} {...c} turn={i === 0} />
        ))}
        <span className="tf-disc gm">
          <i>
            <Icon of="crown" />
          </i>
        </span>
      </div>

      <div className="tf-bottom" data-from="bottom">
        <div className="tf-dock">
          <div className="tf-card">
            <div className="tf-fold">
              <div>
                <div className="tf-body">
                  <div className="tf-round">
                    <h4>Fight</h4>
                    <b>Round 1</b>
                    <span>{ORDER.length} in the order</span>
                    <span className="tf-btn">End</span>
                  </div>
                  <div className="tf-order">
                    <h4>Turn order</h4>
                    <div>
                      {ORDER.map((c, i) => (
                        <span key={c.at} className={`tf-turn${i === 0 ? ' on' : ''}${c.hp ? '' : ' down'}`}>
                          <span className="tf-num">{c.at}</span>
                          <Icon of="cross" size={14} />
                          <b>{c.name}</b>
                          <span className="tf-num">
                            {c.hp}/{c.of}
                          </span>
                          <span className="tf-bar">
                            <i style={{ width: `${share(c.hp, c.of) * 100}%` }} />
                          </span>
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div className="tf-tabs">
              {TABS.map(([icon, name], i) => (
                <span key={name} className={name === 'Encounter' ? 'on' : undefined}>
                  <Icon of={icon} />
                  <em>{name}</em>
                  <span className="tf-num">{i + 1}</span>
                </span>
              ))}
              <span className="tf-now">Round 1 &middot; Rook&rsquo;s turn</span>
              <span className="tf-zoom">
                <Icon of="minus" />
                <span className="tf-num">100%</span>
                <Icon of="plus" />
                <Icon of="fit" />
                <Icon of="down" />
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
