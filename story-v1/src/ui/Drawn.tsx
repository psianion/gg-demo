import type { Weather } from '../stage/state';

// The site's drawn hand, in pencil: the ring of the play mark and of the film's controls, the icons of the round buttons, and the small icons. All of it
// is drawn here, inline, in the text's colour, so it is there with the page and turns with it day and night. Styles:
// overlay.css.

// the ring in a 72 box: a circle gone round twice, its ends running past where it closes, the second pass lighter
const FIRST = 'M21.8 13.6C25.2 10.6 29.8 8.5 34.4 7.8C38.6 7.1 43.5 7.6 47.6 8.9C51.7 10.2 56.1 12.5 59.2 15.5C62.3 18.5 65.1 22.7 66.4 26.9C67.7 31.1 67.6 36.2 66.8 40.6C66 45 64.1 49.7 61.4 53.4C58.7 57.2 54.9 60.8 50.8 63C46.8 65.2 41.7 66.4 37.1 66.6C32.5 66.9 27.5 66.3 23.3 64.7C19 63.1 14.8 60.3 11.8 57C8.9 53.7 6.8 49.2 5.6 44.9C4.4 40.6 4 35.7 4.8 31.2C5.5 26.7 7.4 21.7 10.1 17.9C12.9 14.1 17 10.6 21.2 8.2C25.4 5.7 33.1 4.1 35.4 3.2';
const SECOND = 'M49.3 3.5C51.3 4.9 58.2 8.2 61.3 11.6C64.5 15.1 66.8 19.7 68.2 24.1C69.6 28.5 70.2 33.5 69.7 38C69.2 42.6 67.6 47.4 65.2 51.3C62.8 55.1 59.1 58.5 55.3 60.9C51.5 63.4 46.9 65.3 42.4 66C37.9 66.7 32.8 66.4 28.5 65C24.2 63.7 20 60.9 16.7 57.8C13.4 54.7 10.4 50.7 8.7 46.5C7 42.4 6 37.3 6.3 32.9C6.6 28.4 8.3 23.6 10.5 19.7C12.8 15.8 16 12 19.7 9.5C23.3 6.9 28 5 32.3 4.4C36.6 3.8 41.5 4.5 45.5 5.9C49.6 7.2 54.8 11.3 56.7 12.4';

// the ways the one drawing is turned and mirrored, so that no two on the screen are the same. The first is the play
// mark's; the others keep the lighter pass's loose end low or to the side, where it stays part of the ring
const WAYS = ['', 'rotate(142)', 'scale(-1 1) rotate(64)', 'scale(-1 1) rotate(198)'];

/** The drawn ring, filling the box it is put in, with the page's paper inside it. `way`: which of its turns */
export function Ring({ way = 0 }: { way?: number }) {
  return (
    <svg className="drawn-ring" viewBox="-36 -36 72 72" aria-hidden="true">
      <g transform={WAYS[way]}>
        <g className="drawn-ink" transform="translate(-36 -36)">
          <path className="drawn-paper" d={FIRST + SECOND} />
          <path className="drawn-first" d={FIRST} pathLength={1} />
          <path className="drawn-second" d={SECOND} pathLength={1} />
        </g>
      </g>
    </svg>
  );
}

// THE ROUND BUTTONS' ICONS, in a 48 box. All that one button can show is in the page from the start and lies on one
// centre, so nothing is fetched and nothing moves when it changes: overlay.css shows the part that is on.
const BULB = [
  'M19.3 33.8C19.2 30.8 17.4 29 15.5 27C13.4 24.8 12.3 22.7 12.3 20.2C12.4 13.8 17.5 8.9 24.1 8.9C30.7 9 35.7 13.9 35.7 20.3C35.6 23 34.4 25 32.4 27.1C30.5 29.1 28.9 30.8 28.7 33.6',
  'M18.9 34.6C22.2 35.1 25.7 35 29.1 34.4',
  'M19.6 38.7C22.5 39.2 25.6 39.1 28.5 38.5',
  'M21.9 42.6C23.3 43 24.8 42.9 26.1 42.4',
  'M19.3 20.7C20.8 22.5 22.3 24.2 23.9 25.9C25.5 24.3 27.1 22.6 28.7 20.9',
  'M23.9 26.2C24.1 28.8 23.9 31.6 24 34.4',
];
const RAYS = [
  'M24 5.2C24.1 3.9 23.9 2.6 24 1.3',
  'M35.4 9.1C36.5 8.1 37.4 7 38.5 6',
  'M12.7 9.2C11.6 8.2 10.7 7 9.6 6',
  'M40 20.3C41.7 20.2 43.3 20.5 45 20.3',
  'M8 20.1C6.4 20.3 4.7 20.1 3 20.3',
  'M37.7 30.4C38.9 31.2 40.1 31.9 41.2 32.8',
  'M10.3 30.3C9.1 31.2 7.9 31.8 6.7 32.7',
];
const SKY = {
  // the sun
  clear: [
    'M24.4 14.2C30 14.4 33.8 18.8 33.6 24.2C33.4 29.8 29.2 33.8 23.8 33.6C18.2 33.4 14.2 29 14.4 23.6C14.6 18.4 18.8 14 24.8 14.6',
    'M24 4.6L24.3 9.6',
    'M24.1 38.6L23.8 43.4',
    'M4.6 24.2L9.6 23.9',
    'M38.4 23.8L43.4 24.1',
    'M10.2 10.4L13.6 13.8',
    'M34.6 34.2L37.8 37.6',
    'M37.6 10.2L34.2 13.4',
    'M13.8 34.4L10.4 37.8',
  ],
  // a drop, with a tick of light in it
  rain: [
    'M24 4.5C21.8 10 18.4 14.5 15.5 19.1C13.2 22.7 11.5 25.9 11.6 29.6C11.8 36.6 17.2 42 24.1 41.9C31 41.8 36.4 36.4 36.4 29.5C36.4 25.9 34.8 22.7 32.6 19.2C29.7 14.7 26.5 10.3 24.4 5',
    'M17.3 29.4C17.5 32.9 19.8 35.7 23.1 36.4',
  ],
  // a snowflake: three strokes that cross, and a v near each end
  snow: [
    'M24.1 4.4C23.8 17.4 24.3 30.6 23.9 43.6',
    'M7.2 14C18.4 20.7 29.6 27.2 40.9 33.9',
    'M40.8 14.2C29.7 20.6 18.3 27.4 7.1 33.8',
    'M19.2 7.8C20.7 9.7 22.4 11.3 24 13C25.7 11.3 27.3 9.6 28.9 7.7',
    'M19.1 40.3C20.7 38.4 22.4 36.7 24 35.1C25.7 36.8 27.4 38.4 28.8 40.4',
    'M7.4 20.1C9.8 19.7 12.1 19.1 14.4 18.5C13.8 16.1 13.1 13.8 12.5 11.5',
    'M35.5 36.7C34.9 34.3 34.2 31.9 33.7 29.6C36 28.9 38.4 28.4 40.7 27.8',
    'M35.4 11.3C34.8 13.7 34.3 16 33.6 18.3C35.9 19.1 38.3 19.5 40.7 20.2',
    'M12.6 36.8C13.1 34.4 13.8 32 14.3 29.7C12 29 9.6 28.5 7.3 27.9',
  ],
};
// one sword lies over the other, whose blade stops at it
const SWORDS = [
  'M33.1 29L13.5 9.6L8.7 7.9L10.1 12.7L29.7 32.5',
  'M35.5 26.5C33.9 29.4 30.1 33.3 26.9 34.9',
  'M31.7 31L39.1 38.6',
  'M40.6 37.3C40.1 38.5 39.1 39.5 37.8 40',
  'M25.1 18.9L34.5 9.6L39.3 7.9L37.9 12.7L28.4 22.2',
  'M19.7 24.3L14.9 29',
  'M23.1 27.7L18.3 32.5',
  'M12.5 26.5C14.1 29.4 17.9 33.3 21.1 34.9',
  'M16.3 31L8.9 38.6',
  'M7.4 37.3C7.9 38.5 8.9 39.5 10.2 40',
];

const draw = (strokes: string[]) => strokes.map((d) => <path key={d} d={d} />);
const box = { viewBox: '0 0 48 48', 'aria-hidden': true } as const;

/** Light: a bulb. Its rays go when the button is on, which is night */
export function LightIcon() {
  return (
    <svg className="drawn-icon" {...box}>
      <g>{draw(BULB)}</g>
      <g className="drawn-rays">{draw(RAYS)}</g>
    </svg>
  );
}

/** Weather: the sun, a drop or a snowflake, for the weather it is */
export function WeatherIcon({ now }: { now: Weather }) {
  return (
    <svg className="drawn-icon drawn-sky" {...box}>
      {(['clear', 'rain', 'snow'] as const).map((k) => (
        <g key={k} className={k === now ? 'now' : undefined}>
          {draw(SKY[k])}
        </g>
      ))}
    </svg>
  );
}

/** Encounters: crossed swords, in the gold pencil while the button is on */
export function SwordsIcon() {
  return (
    <svg className="drawn-icon drawn-swords" {...box}>
      {draw(SWORDS)}
    </svg>
  );
}

// the d20 seen on one of its faces, in a 112 box, in the order the hand makes it: its edge gone round twice, the second
// pass lighter; the face that is toward us; the edges between; a few quick strokes on the side away from the light. Each
// with its width and strength, and when it starts, in seconds
const EDGE: [d: string, width: number, strength: number, at: number][] = [
  ['M55 4.6C70.2 12.4 86.4 21.2 101.4 29.6C100.7 47 101.6 65 101 82.4C86.2 90.8 71 99.4 55.8 108.2C41.2 99.6 26 91 10.8 82.2C11.4 64.8 10.5 47.2 11.2 29.8C26 21.4 41.6 12.2 57.4 3.6', 2.4, 1, 0],
  ['M59.4 5.6C43 13.2 27.2 22.4 12.8 31.6C12.2 48 12.8 65.4 12.2 80.8C26.4 90.2 41.4 98 56.8 106.4C71.2 98.8 85.2 90.4 99.6 81.2C100.4 64.6 99.2 47.6 99.9 31C86 22.2 71.8 14.6 56.4 6.6', 1.3, 0.5, 0.08],
];
const FACES: [d: string, width: number, strength: number, at: number][] = [
  ['M56.5 20.2C45.8 38 35.4 56 24.4 74.4', 2, 1, 0.2],
  ['M24 74C45 73.3 66.4 74.5 88 73.8', 2, 1, 0.24],
  ['M87.6 74.6C77 56.4 66.4 38.2 55.6 19.4', 2, 1, 0.28],
  ['M56.2 5C55.8 10 56.4 15 56 19.6', 1.4, 0.8, 0.32],
  ['M56.6 20.2C71.4 23.2 86 26.8 100.6 30', 1.4, 0.8, 0.33],
  ['M55.4 20.2C40.6 23.4 26 26.6 11.6 30.2', 1.4, 0.8, 0.34],
  ['M24.4 73.4C20 59.4 15.8 44.6 11.4 30.6', 1.4, 0.8, 0.35],
  ['M24.2 74.2C19.8 76.8 15.4 79.4 11.4 81.8', 1.4, 0.8, 0.36],
  ['M25 74.6C35.2 85.4 45.6 96.8 55.6 107.4', 1.4, 0.8, 0.37],
  ['M87 74.6C76.8 85.6 66.4 96.6 56.4 107.4', 1.4, 0.8, 0.38],
  ['M87.8 74.2C92.2 76.8 96.6 79.2 100.8 81.8', 1.4, 0.8, 0.39],
  ['M87.6 73.4C92 59.2 96.4 44.8 100.6 30.8', 1.4, 0.8, 0.4],
  ['M89.6 78.4C83 83.2 77.4 87 71.2 92.8', 1.1, 0.5, 0.42],
  ['M94.6 80.2C86.6 85.6 77 91.4 66.8 98.4', 1.1, 0.5, 0.44],
  ['M96 81.8C86.8 88 76.4 93.8 63.4 102', 1.1, 0.5, 0.46],
  ['M98.4 46.4C96.6 54.8 94.2 63.4 91.4 72.2', 1.1, 0.5, 0.48],
  ['M99 55.6C97.8 62.6 96.2 69 94 74.6', 1.1, 0.5, 0.5],
];
/** A slip of the page's paper for a line to be written on, its edge gone round twice in pencil. It is stretched to the box
 *  it is put in */
export function Slip() {
  return (
    <svg className="drawn-slip" viewBox="0 0 190 50" preserveAspectRatio="none" aria-hidden="true">
      <path className="drawn-paper" d="M2 3L187 2L189 48L2.5 49Z" />
      <path d="M-3 2.9C17 2.6 37.1 2.3 57.1 2.2 78.5 2 100 1.7 121.4 1.7 141.9 1.6 162.5 0.5 183 1.8 185.2 2 187.7 3.8 188 6 189.9 18.5 190.2 31.4 189.3 44 189.1 46.1 187.1 48.4 185 48.5 162.2 49.8 139.3 48.1 116.4 48.2 97.7 48.2 78.9 48.7 60.2 49 42.4 49.2 24.7 50.9 7 49.7 4.9 49.5 2.9 47.1 2.7 45 1.3 29.1 2.4 13 2.2 -3" />
      <path className="drawn-second" d="M190.8 53C190.3 37 191.6 20.9 189.4 5 189.2 3.1 185.9 3.5 184 3.5 161 3 138 3.5 115 3.5 100.7 3.5 86.5 3.4 72.3 3.2 50.9 2.9 29.4 0.6 8 1.8 5.8 1.9 4.3 4.8 4 7 2.2 19.2 0.7 31.7 1.7 44 1.8 46.1 4.9 47.3 7 47.4 30.9 48.3 54.9 46.9 78.8 46.8 93.9 46.8 109 47 124.1 47 147 47 170 47 193 46.9" />
    </svg>
  );
}
/** The die to be thrown, in solid ink with its edges scratched out in paper, and a word where its number would be */
export function Die({ word }: { word: string }) {
  const line = (className?: string) => ([d, width, strength, at]: (typeof EDGE)[number]) => (
    <path key={d} className={className} d={d} pathLength={1} strokeWidth={width} opacity={strength} style={{ animationDelay: `${at}s` }} />
  );
  return (
    <svg className="drawn-die" viewBox="0 0 112 112" aria-hidden="true">
      <path className="drawn-solid" d="M56 4L101 30V82L56 108L11 82V30Z" />
      {FACES.map(line())}
      {EDGE.map(line('drawn-edge'))}
      <text x="56" y="68.5" textAnchor="middle">
        {word}
      </text>
    </svg>
  );
}

// an icon in a 20 box, one pass of the pencil for each stroke
const icon = (...strokes: string[]) =>
  function Icon() {
    return (
      <svg className="drawn-icon" viewBox="0 0 20 20" width={20} height={20} aria-hidden="true">
        {strokes.map((d) => (
          <path key={d} d={d} />
        ))}
      </svg>
    );
  };

export const ArrowUpRight = icon('M4.7 15.5C7.8 12.1 11.4 8.7 14.9 5.2', 'M6.8 4.9C9.5 5 12.4 4.8 15.4 4.6', 'M15.2 4.9C15.4 7.5 15.2 10.2 15.3 12.5');
export const ArrowRight = icon('M3 10.3C7.4 9.7 12 9.8 16.5 10.1', 'M11.5 4.6C13 6.6 14.9 8.4 17 10', 'M16.8 10.4C14.9 11.7 13.2 13.3 11.9 15.1');
export const ArrowDown = icon('M9.7 3C10.3 7.4 10.2 12 9.9 16.5', 'M15.4 11.5C13.4 13 11.6 14.9 10 17', 'M9.6 16.8C8.3 14.9 6.7 13.2 4.9 11.9');
export const ArrowLeft = icon('M17 9.8C12.6 10.4 8 10.2 3.5 10', 'M8.4 4.8C6.9 6.7 5.1 8.4 3 9.9', 'M3.2 10.2C5.2 11.6 7 13.4 8.3 15.4');
export const Play = icon('M6.4 4.1C6.1 8 6.5 12 6.2 16', 'M6.9 4C10 5.9 13.2 8 16.2 9.9', 'M16 10.3C12.9 12.2 9.8 14.2 6.7 16');
export const Pause = icon('M7 4.2C6.7 8 7.1 12 6.8 15.8', 'M13.2 4.4C13 8.1 13.4 11.9 13.1 15.9');
export const CaretDown = icon('M3.5 7.2C5.8 9 8 11.1 10.2 13.5', 'M9.9 13.4C11.9 11 14.1 8.9 16.4 6.9');
export const Github = icon(
  // up one side of the neck, round the head and its ears, and down the other
  'M7 18.3C7.1 17.2 6.9 16.2 7.2 15.1C7.4 14.4 7.7 13.8 8.2 13.5C5.4 12.9 3.3 11.5 3.3 7.9C3.3 6.7 3.7 5.6 4.5 4.8C4.1 3.7 4.1 2.7 4.6 1.8C5.7 1.8 6.8 2.3 7.9 3.1C9.5 2.7 11.5 2.6 13.2 3.1C14.3 2.3 15.4 1.7 16.4 1.9C16.8 2.9 16.9 3.8 16.5 4.9C17.2 5.7 17.6 6.7 17.6 7.9C17.5 11.4 15.5 12.8 12.7 13.4C13.4 14 13.8 14.8 13.8 15.7C13.9 16.6 13.7 17.5 13.9 18.4',
  // the tail
  'M6.8 16.5C5.2 17 4.3 16.3 3.6 15.4C3.1 14.6 2.6 14 1.7 13.8',
);
export const Discord = icon(
  // the head from the brow round the left side to the foot, and the same on the right
  'M7.7 4.6C7.6 4.1 7.4 3.6 7 3.2C5.7 3.4 4.5 3.8 3.4 4.4C1.6 7.4 0.9 10.8 1.2 14.4C2.5 15.5 3.9 16.2 5.4 16.6C5.9 16 6.3 15.3 6.6 14.5',
  'M12.4 4.5C12.5 4 12.7 3.5 13.1 3.2C14.4 3.4 15.6 3.7 16.7 4.3C18.5 7.3 19.2 10.8 18.8 14.3C17.6 15.4 16.1 16.1 14.7 16.6C14.1 16 13.7 15.2 13.4 14.4',
  // brow and chin
  'M6.2 5C8.7 4.3 11.4 4.3 13.9 4.9',
  'M5 13.8C8.2 15.4 11.9 15.4 15.1 13.7',
  // the eyes
  'M7.1 9.5C6.6 9.9 6.7 10.7 7.2 10.8C7.7 10.6 7.7 9.8 7.1 9.5',
  'M12.8 9.4C12.3 9.8 12.4 10.6 12.9 10.8C13.4 10.6 13.4 9.7 12.8 9.4',
);
