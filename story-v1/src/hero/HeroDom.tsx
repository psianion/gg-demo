import { useEffect, useRef } from 'react';
import { frameHooks } from '../stage/bus';
import { seg, smooth } from '../stage/ease';
import './hero.css';

// The hero's page furniture: the drafting sheet, which goes as the story starts.

export default function HeroDom() {
  const ghost = useRef<HTMLDivElement>(null);
  const page = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let last = -1;
    const hook = (u: number) => {
      if (Math.abs(u - last) < 1e-4) return;
      last = u;
      if (ghost.current) ghost.current.style.opacity = String(1 - smooth(seg(u, 0.25, 0.9)));
      if (page.current) page.current.style.opacity = String(1 - smooth(seg(u, 12.6, 13)));
    };
    frameHooks.push(hook);
    return () => {
      frameHooks.splice(frameHooks.indexOf(hook), 1);
    };
  }, []);

  return (
    <div id="hero-dom">
      <h1 className="sr-only">Good Goblin</h1>
      <p className="sr-only">
        A small island of a fantasy world floats on a sheet of paper, half painted and half still a
        pencil drawing. A goblin works at the edge of the painted part, carpenter&rsquo;s pencil in hand.
      </p>
      <div id="hero-page" ref={page} aria-hidden="true">
        <div id="hero-margin" />
        <span className="hero-tick t-n" />
        <span className="hero-tick t-s" />
        <span className="hero-tick t-e" />
        <span className="hero-tick t-w" />
        <div ref={ghost}>
          <div id="hero-gridghost" />
        </div>
      </div>
      <p id="hero-note" aria-hidden="true">
        sharpening pencils&hellip;
      </p>
    </div>
  );
}
