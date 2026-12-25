import { useEffect, useRef, type RefObject } from 'react';
import HeroDom from './hero/HeroDom';
import Overlay from './ui/Overlay';
import Film from './ui/Film';
import Hud from './ui/Hud';
import { film, SHOW_HUD } from './stage/clock';
import { frameHooks } from './stage/bus';
import { scroller } from './site/ui';
import { themeSettle } from './site/theme';

// THE STORY ON THE HOMEPAGE: a film in the first screen (stage/clock.ts), mounted by Home once the play mark has carried
// the island to its framing, and gone again with "Back to the page", "Skip to the site" or a route change.
//
// The page is held still while it is open (Home.tsx). What is here is what the film needs of the page: its start, the
// paper it dips to between chapters, and the way past it, on which the island and the story's own DOM ride up with the
// scroll as the sections come in under them.

const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
/** scrolling on from the end leaves the film, but not with the end of a wheel that was turning as it came */
const LINGER = 600;

export default function Story({
  island,
  ready,
  onBack,
  release,
  onPast,
}: {
  /** the island's box, carried off with the story's DOM on the way past */
  island: RefObject<HTMLElement | null>;
  /** true once the stage has said it is resident (gg-ready), so the film need not wait for it. The ref, not its
   *  value: a value that changed mid-story would run the effect below again and send the film back to its start */
  ready: RefObject<boolean>;
  onBack: () => void;
  /** the page may scroll again */
  release: () => void;
  /** the sections are at the top of the window: Home folds the story away */
  onPast: () => void;
}) {
  const layer = useRef<HTMLDivElement>(null);
  const picture = useRef<HTMLDivElement>(null);
  const skip = useRef(() => {});
  const home = useRef({ release, onPast });
  home.current = { release, onPast };

  useEffect(() => {
    const root = document.documentElement;
    const box = island.current!;
    const dom = layer.current!;
    // the load gate: if the stage is not resident yet, the film waits until it says so
    let cap: ReturnType<typeof setTimeout> | undefined;
    const start = () => {
      clearTimeout(cap);
      root.classList.remove('gg-loading');
      film.open();
      if (document.hidden) resume = true;
      else film.play();
    };
    // out of sight it pauses, and goes on only if it was playing
    let resume = false;
    const sight = () => {
      if (document.hidden) {
        resume = film.state === 'playing' || film.state === 'waiting';
        film.pause();
      } else if (resume) film.play();
    };
    document.addEventListener('visibilitychange', sight);
    if (ready.current) start();
    else {
      root.classList.add('gg-loading');
      window.addEventListener('gg-ready', start, { once: true });
      cap = setTimeout(start, 8000); // a hard cap beats a film that never starts
    }

    // the dip to paper between chapters: the island and all that is written over it, but not the controls. Nothing
    // under the paper can be pressed
    let last = 0, ended = 0;
    const hook = () => {
      if (film.state !== 'ended') ended = 0;
      else ended ||= performance.now();
      const veil = film.veil;
      if (veil === last || !picture.current) return;
      last = veil;
      box.style.opacity = picture.current.style.opacity = veil > 0 ? String(1 - veil) : '';
      picture.current.inert = veil > 0;
    };
    frameHooks.push(hook);

    // Skip to the site: the page scrolls to its sections, and the stage goes up with it
    let leaving = false;
    const ride = () => {
      if (leaving) box.style.transform = dom.style.transform = `translate3d(0, ${-window.scrollY}px, 0)`;
    };
    const lenis = scroller.lenis;
    const offLenis = lenis?.on('scroll', ride);
    window.addEventListener('scroll', ride, { passive: true });
    skip.current = () => {
      if (leaving || root.classList.contains('gg-loading')) return;
      leaving = true;
      film.leave(false);
      home.current.release();
      const y = window.scrollY + document.querySelector('.home-sections')!.getBoundingClientRect().top;
      if (!lenis) {
        window.scrollTo(0, y);
        return home.current.onPast();
      }
      root.classList.remove('story-pinned');
      lenis.scrollTo(y, { duration: 1.2, easing: easeInOut, force: true, lock: true, onComplete: () => home.current.onPast() });
    };

    // and so does scrolling on, once the film has ended
    const over = () => ended > 0 && performance.now() - ended > LINGER;
    const wheel = (e: WheelEvent) => e.deltaY > 0 && over() && skip.current();
    let finger = 0;
    const touch = (e: TouchEvent) => (finger = e.touches[0].clientY);
    const drag = (e: TouchEvent) => finger - e.touches[0].clientY > 24 && over() && skip.current();
    const key = (e: KeyboardEvent) => ['ArrowDown', 'PageDown', 'End'].includes(e.key) && over() && skip.current();
    window.addEventListener('wheel', wheel, { passive: true });
    window.addEventListener('touchstart', touch, { passive: true });
    window.addEventListener('touchmove', drag, { passive: true });
    window.addEventListener('keydown', key);

    return () => {
      clearTimeout(cap);
      document.removeEventListener('visibilitychange', sight);
      window.removeEventListener('gg-ready', start);
      window.removeEventListener('scroll', ride);
      window.removeEventListener('wheel', wheel);
      window.removeEventListener('touchstart', touch);
      window.removeEventListener('touchmove', drag);
      window.removeEventListener('keydown', key);
      offLenis?.();
      frameHooks.splice(frameHooks.indexOf(hook), 1);
      film.close();
      box.style.transform = box.style.opacity = '';
      root.classList.remove('gg-loading');
      // the island's look writes the site's colours on the root (Overlay); what only the film did goes with the
      // story, what the visitor clicked stays
      themeSettle();
    };
  }, [island, ready]);

  return (
    <>
      <div className="story-stage" ref={layer}>
        <div className="story-picture" ref={picture}>
          <HeroDom />
          <Overlay />
        </div>
        <Film onBack={onBack} onSkip={() => skip.current()} />
      </div>
      {SHOW_HUD && <Hud />}
    </>
  );
}
