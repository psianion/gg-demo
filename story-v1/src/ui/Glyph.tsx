import { useEffect, useState, type ReactElement } from 'react';
import './overlay.css'; // the glyphs' own styles: the homepage draws them without the story

// Hand-drawn UI glyphs. The artist's SVGs (public/art/ui/*.svg, currentColor strokes)
// are used as a CSS mask so they take the text colour, day or night; until a file
// exists, a quick inline sketch stands in.

const known = new Map<string, Promise<boolean>>();
function exists(url: string): Promise<boolean> {
  if (!known.has(url)) {
    known.set(
      url,
      new Promise((res) => {
        const i = new Image();
        i.onload = () => res(true);
        i.onerror = () => res(false);
        i.src = url;
      }),
    );
  }
  return known.get(url)!;
}

const P = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round' } as const;

const FALLBACK: Record<string, ReactElement> = {
  light: (
    <svg viewBox="0 0 24 24" {...P}>
      <path d="M9 4 h6 l1 3 h-8 z" />
      <path d="M8.5 7 C7 11 7 15 9 18 h6 c2 -3 2 -7 0.5 -11" />
      <path d="M12 11 c-1 1.5 -1 3 0 4 c1 -1 1 -2.5 0 -4" />
      <path d="M9 18 v2 h6 v-2" />
    </svg>
  ),
  'weather-clear': (
    <svg viewBox="0 0 24 24" {...P}>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 3 v2 M12 19 v2 M3 12 h2 M19 12 h2 M5.6 5.6 l1.4 1.4 M17 17 l1.4 1.4 M5.6 18.4 l1.4 -1.4 M17 7 l1.4 -1.4" />
    </svg>
  ),
  'weather-rain': (
    <svg viewBox="0 0 24 24" {...P}>
      <path d="M6 14 a4 4 0 0 1 1 -7.8 a5 5 0 0 1 9.6 1 a3.5 3.5 0 0 1 1 6.8 z" />
      <path d="M8 17 l-1 3 M12 17 l-1 3 M16 17 l-1 3" />
    </svg>
  ),
  'weather-snow': (
    <svg viewBox="0 0 24 24" {...P}>
      <path d="M6 13 a4 4 0 0 1 1 -7.8 a5 5 0 0 1 9.6 1 a3.5 3.5 0 0 1 1 6.8 z" />
      <path d="M8 17 l0.01 0 M12 19 l0.01 0 M16 17 l0.01 0 M10 21 l0.01 0 M14 21.5 l0.01 0" strokeWidth={2.4} />
    </svg>
  ),
  encounters: (
    <svg viewBox="0 0 24 24" {...P}>
      <path d="M6 20 h12 l-1 -3 h-10 z" />
      <path d="M8 17 c-1 -3 0 -6 4 -7 c4 1 5 4 4 7" />
      <circle cx="12" cy="6.5" r="2.8" />
      <path d="M10 6 l1 0.4 M14 6 l-1 0.4" />
    </svg>
  ),
};

export function Glyph({ name }: { name: string }) {
  const url = `${import.meta.env.BASE_URL}art/ui/${name}.svg`;
  const [ok, setOk] = useState<boolean | null>(null);
  useEffect(() => {
    let live = true;
    exists(url).then((v) => live && setOk(v));
    return () => {
      live = false;
    };
  }, [url]);
  if (ok)
    return (
      <span
        className="glyph glyph-mask"
        style={{ WebkitMaskImage: `url(${url})`, maskImage: `url(${url})` }}
        aria-hidden="true"
      />
    );
  return <span className="glyph" aria-hidden="true">{FALLBACK[name] ?? null}</span>;
}
