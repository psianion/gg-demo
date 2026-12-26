import { Suspense, useEffect, useLayoutEffect, useRef, useState, type ComponentType, type CSSProperties } from 'react';
import {
  createBrowserRouter,
  Link,
  NavLink,
  Outlet,
  RouterProvider,
  ScrollRestoration,
  useLocation,
  useNavigate,
} from 'react-router';
import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Sample from './Sample';
import { JoinDiscord, reducedMotion, scroller, useMarker } from './ui';
import { licence, links } from './content/links';
import * as foot from './content/footer';
import { persistLight, persistWeather, saved, state, type Weather } from '../stage/state';
import { theme } from '../stage/bus';
import { Discord, LightIcon, WeatherIcon } from '../ui/Drawn';
import '../ui/overlay.css'; // before the site's own styles, which build on it
import './site.css';

gsap.registerPlugin(ScrollTrigger);

// The site: one layout (the floating nav, the page, the footer) around every route. Each page loads on
// its own, before the route changes to it, so three.js and the kit only load on the homepage and a
// crossfade never fades to an empty page.

const page = (load: () => Promise<{ default: ComponentType }>) => async () => ({ Component: (await load()).default });
const Docs = page(() => import('./pages/Docs'));
const Changelog = page(() => import('./pages/Changelog'));

// the changelog's link joins these at the first real release; its route is there already
const NAV = [
  { to: '/docs', label: 'Guides' },
  { to: '/roadmap', label: 'Roadmap' },
  { to: '/about', label: 'About' },
];

// The nav is a pill floating over the page. On the homepage it leaves the name and the Discord button to the
// hero's own while the hero's title is in view (Home.tsx sets html.hero-title-in); everywhere else both are there. A
// small pine bar slides under the current page. On a phone the pill holds the name and the menu button,
// whose two lines turn into an X; the menu opens over the whole screen.
function Header({ menu, setMenu }: { menu: boolean; setMenu: (m: boolean) => void }) {
  const { pathname } = useLocation();
  const list = useRef<HTMLElement>(null);
  useMarker(list, 'a[aria-current="page"]', pathname);

  return (
    <header className="site-header">
      <div className="wrap site-header-in">
        <div className="pill-nav">
          <div className="mark-slot">
            <div>
              <Link to="/" className="site-mark">
                Good Goblin
              </Link>
            </div>
          </div>
          <nav className="nav-links" aria-label="Main" ref={list}>
            <ul>
              {NAV.map((n) => (
                <li key={n.to}>
                  <NavLink to={n.to}>{n.label}</NavLink>
                </li>
              ))}
            </ul>
            <span className="nav-bar" aria-hidden="true" />
          </nav>
          <div className="join-slot">
            <div>
              <JoinDiscord className="btn btn-sm nav-join" />
            </div>
          </div>
          <button
            type="button"
            className={`menu-btn${menu ? ' open' : ''}`}
            aria-expanded={menu}
            aria-controls="menu"
            aria-label={menu ? 'Close the menu' : 'Open the menu'}
            onClick={() => setMenu(!menu)}
          >
            <span />
            <span />
          </button>
        </div>
      </div>
    </header>
  );
}

// the phone menu: paper glass over the whole screen, the links rising in one after another
function Menu({ open, close }: { open: boolean; close: () => void }) {
  const first = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    if (!open) return;
    first.current?.focus({ preventScroll: true });
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && close();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [open, close]);
  return (
    <div id="menu" className={`menu${open ? ' open' : ''}`} inert={!open}>
      <nav aria-label="Menu">
        <ul>
          {[{ to: '/', label: 'Home' }, ...NAV].map((n, i) => (
            <li key={n.to} style={{ '--i': i } as CSSProperties}>
              <NavLink to={n.to} end ref={i === 0 ? first : undefined}>
                {n.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <div className="menu-foot" style={{ '--i': NAV.length + 1 } as CSSProperties}>
        <JoinDiscord className="btn btn-lg" />
      </div>
    </div>
  );
}

// The look the site is in, read off the root's classes (index.html puts them there, the island's theme keeps
// them: theme.ts), so the footer's switches also follow the homepage's chips and the story.
interface Look {
  night: boolean;
  weather: Weather;
}
const lookNow = (): Look => {
  const c = document.documentElement.classList;
  return { night: c.contains('night'), weather: c.contains('rain') ? 'rain' : c.contains('snow') ? 'snow' : 'clear' };
};
// (a page is written at build time in the look by day, clear; the visitor's own is read before the browser next paints)
function useLook() {
  const [look, setLook] = useState<Look>({ night: false, weather: 'clear' });
  useLayoutEffect(() => {
    const read = () =>
      setLook((was) => {
        const now = lookNow();
        return now.night === was.night && now.weather === was.weather ? was : now;
      });
    read();
    const seen = new MutationObserver(read);
    seen.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    return () => seen.disconnect();
  }, []);
  return look;
}

// The rain and the snow over the page (fall.ts), which go by the same classes. Their code comes the first time it rains
// or snows, and stays
function PageFall() {
  const wet = useLook().weather !== 'clear';
  useEffect(() => {
    if (wet) void import('./fall').then((m) => m.startFall());
  }, [wet]);
  return null;
}

// A choice in the footer is a click on the island's own toggle (stage/state.ts): it is the visitor's, it is saved,
// and on the homepage the island turns to it at once, with no take played. Once the island's code is in, the page
// keeps its own record of the look and turns to the choice in its own time (theme.ts, asked through the bus). On a
// visit that has not loaded it the classes alone hold the look, and the old one dissolves into the new where the
// browser has view transitions.
function chooseLook(next: Partial<Look>) {
  if (next.night !== undefined) {
    const night = next.night ? 1 : 0;
    Object.assign(state.light, { clicked: true, night });
    saved.night = night;
    persistLight(next.night);
  }
  if (next.weather) {
    const kind = next.weather;
    const wet = kind === 'clear' ? 0 : 1;
    Object.assign(state.weather, { clicked: true, kind, rain: kind === 'rain' ? 1 : 0, snow: kind === 'snow' ? 1 : 0, cloud: wet });
    if (wet) state.weather.lastWet = kind;
    saved.weather = kind;
    persistWeather(kind);
  }
  if (theme.settle) return theme.settle();
  const root = document.documentElement.classList;
  const turn = () => {
    root.toggle('night', saved.night > 0.5);
    root.toggle('rain', saved.weather === 'rain');
    root.toggle('snow', saved.weather === 'snow');
  };
  if ('startViewTransition' in document && !reducedMotion()) document.startViewTransition(turn);
  else turn();
}

// The footer is one more row of the homepage's index: under a dark rule the name where a tool's name goes, over
// the tagline and the license line; beside them the site's links set large, and under those a row of
// drawn icons: Light and Weather, the homepage's two chips again, then the way off the site, the Discord. Words:
// content/footer.ts.
function Footer() {
  const look = useLook();
  const { light, weather } = foot;
  const wx = weather.options.findIndex((o) => o.id === look.weather);
  const lightNow = `${light.title}: ${light.options[look.night ? 1 : 0].label}`;
  const weatherNow = `${weather.title}: ${weather.options[wx].label}`;
  return (
    <footer className="site-footer">
      <div className="wrap foot">
        <div className="foot-id">
          <p className="foot-mark" aria-hidden="true">
            Good Goblin
          </p>
          <p className="foot-line">{foot.line}</p>
        </div>
        <div className="foot-index">
          <nav aria-label="Footer">
            {foot.rows.map((row) => (
              <ul className="foot-links" aria-label={row.title} key={row.title}>
                {row.links.map((l) => (
                  <li key={l.to}>
                    <Link to={l.to} className="ul">
                      {l.label}
                    </Link>
                  </li>
                ))}
              </ul>
            ))}
          </nav>
          <div className="foot-chips">
            {/* Light is day or night; each press of Weather goes on to the next of its kinds */}
            <button
              type="button"
              className="foot-chip"
              aria-pressed={look.night}
              aria-label={lightNow}
              title={lightNow}
              onClick={() => chooseLook({ night: !look.night })}
            >
              <LightIcon />
            </button>
            <button
              type="button"
              className="foot-chip"
              aria-pressed={look.weather !== 'clear'}
              aria-label={weatherNow}
              title={weatherNow}
              onClick={() => chooseLook({ weather: weather.options[(wx + 1) % weather.options.length].id })}
            >
              <WeatherIcon now={look.weather} />
            </button>
            <a
              className="foot-chip foot-away"
              href={links.discord.href}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={links.discord.label}
              title={links.discord.label}
            >
              <Discord />
            </a>
            <Sample on={links.discord.sample} />
          </div>
        </div>
        <p className="foot-licence">
          {/* each sentence in a box of its own, so a line never breaks inside a license's name */}
          {licence.text.split('. ').map((s, i, all) => [<span key={s}>{i < all.length - 1 ? `${s}.` : s}</span>, ' '])}
          <Sample on={licence.sample} />
        </p>
      </div>
    </footer>
  );
}

// where an element sits in the page by layout alone, so a block still rising in (the reveal's offset)
// is not aimed short; less its scroll margin, the nav's band
function layoutTop(el: HTMLElement) {
  let y = 0;
  for (let e: HTMLElement | null = el; e; e = e.offsetParent as HTMLElement | null) y += e.offsetTop;
  return y - (parseFloat(getComputedStyle(el).scrollMarginTop) || 0);
}

// a link to /page#id scrolls to it once the page has loaded and drawn it
function useHashScroll() {
  const { hash, key } = useLocation();
  useEffect(() => {
    if (!hash) return;
    let tries = 0;
    let raf = 0;
    const find = () => {
      const el = document.getElementById(decodeURIComponent(hash.slice(1)));
      if (!el) {
        if (tries++ < 120) raf = requestAnimationFrame(find);
        return;
      }
      const y = layoutTop(el);
      if (scroller.lenis) scroller.lenis.scrollTo(y, { immediate: true, force: true });
      else window.scrollTo(0, y);
    };
    find();
    return () => cancelAnimationFrame(raf);
  }, [hash, key]);
}

// Lenis eases the wheel and drives ScrollTrigger; under reduced motion the page scrolls natively
function useSmoothScroll() {
  useEffect(() => {
    if (reducedMotion()) return;
    const lenis = new Lenis({ lerp: 0.11, wheelMultiplier: 0.95 });
    scroller.lenis = lenis;
    lenis.on('scroll', ScrollTrigger.update);
    const raf = (time: number) => lenis.raf(time * 1000);
    gsap.ticker.add(raf);
    gsap.ticker.lagSmoothing(0);
    return () => {
      gsap.ticker.remove(raf);
      lenis.destroy();
      scroller.lenis = null;
    };
  }, []);
}

// Route changes crossfade where the browser has view transitions: a click on a link to another page
// goes through the router with its view transition on (and back and forward replay it). Elsewhere, and
// under reduced motion, the router's own links swap the page as before.
function useCrossfade() {
  const navigate = useNavigate();
  useEffect(() => {
    if (!('startViewTransition' in document) || reducedMotion()) return;
    const click = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null;
      if (!a || a.target || a.hasAttribute('download')) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin || url.pathname === location.pathname) return;
      e.preventDefault();
      navigate(url.pathname + url.search + url.hash, { viewTransition: true });
    };
    document.addEventListener('click', click, true);
    return () => document.removeEventListener('click', click, true);
  }, [navigate]);
}

function Layout() {
  const { pathname, key } = useLocation();
  const home = pathname === '/';
  const [menu, setMenu] = useState(false);
  useHashScroll();
  useSmoothScroll();
  useCrossfade();

  // the menu closes on every route change; while it is open the page under it holds still
  useEffect(() => setMenu(false), [key]);
  useEffect(() => {
    document.documentElement.classList.toggle('menu-open', menu);
    if (menu) scroller.lenis?.stop();
    else scroller.lenis?.start();
  }, [menu]);

  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <PageFall />
      <Header menu={menu} setMenu={setMenu} />
      <Menu open={menu} close={() => setMenu(false)} />
      {/* the footer comes in with the page: while a page's code is still on its way neither is there, or the footer
          would stand alone under the header until the page pushed it down */}
      <Suspense fallback={null}>
        <main id="main" tabIndex={-1} className={home ? 'home-main' : 'page'} inert={menu}>
          <Outlet />
        </main>
        <div inert={menu}>
          <Footer />
        </div>
      </Suspense>
      {/* every full page load has the key 'default', so those are kept by address, or one page opens at another's scroll */}
      <ScrollRestoration getKey={(l) => (l.key === 'default' ? l.pathname : l.key)} />
    </>
  );
}

const Empty = () => null;

export default function Site({ Home }: { Home: ComponentType }) {
  const [router] = useState(() =>
    createBrowserRouter([
      {
        element: <Layout />,
        HydrateFallback: Empty,
        children: [
          { path: '/', element: <Home /> },
          { path: '/docs', lazy: Docs },
          { path: '/docs/:slug', lazy: Docs },
          { path: '/changelog', lazy: Changelog },
          { path: '/changelog/:version', lazy: Changelog },
          { path: '/roadmap', lazy: page(() => import('./pages/Roadmap')) },
          { path: '/about', lazy: page(() => import('./pages/About')) },
          { path: '/legal', lazy: page(() => import('./pages/Legal')) },
          { path: '*', lazy: page(() => import('./pages/NotFound')) },
        ],
      },
    ]),
  );
  return <RouterProvider router={router} />;
}
