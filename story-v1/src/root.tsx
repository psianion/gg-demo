import { lazy, Suspense, useLayoutEffect, useState, type ReactNode } from 'react';
import { Links, Meta, Outlet, Scripts, ScrollRestoration, type Location } from 'react-router';
// display: Bricolage Grotesque, with its optical-size axis; text: Schibsted Grotesk (both SIL OFL, self-hosted)
import '@fontsource-variable/bricolage-grotesque/opsz.css';
import '@fontsource-variable/schibsted-grotesk/index.css';
import '@fontsource-variable/schibsted-grotesk/wght-italic.css';
import display from '@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-opsz-normal.woff2?url';
import text from '@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2?url';
import './styles.css';
import { NOT_FOUND } from './site/meta';

// The document around every page. The pages themselves are in routes.ts.

// what the root has on it before first paint: on the homepage, that the hero's title is in view (Home.tsx keeps it from
// there on), and the site's theme, which is the island's look the visitor last chose (site/theme.ts)
const LOOK = `try {
  var root = document.documentElement.classList;
  if (location.pathname === '/') root.add('hero-title-in');
  var light = localStorage.getItem('gg.light'), weather = localStorage.getItem('gg.weather');
  if (light === 'night') root.add('night');
  if (weather === 'rain' || weather === 'snow') root.add(weather);
} catch (e) {}`;

// the words that wait for a script to bring them in (home.css, site.css) are there without one
const NO_SCRIPT = `.home-text, [data-reveal] > * { opacity: 1 !important; translate: none !important; filter: none !important; }`;

// every full page load has the key 'default', so those are kept by address, or one page opens at another's scroll
const scrollKey = (l: Location) => (l.key === 'default' ? l.pathname : l.key);

// the two files every page's first words are set in, asked for with the page and not after its styles
export const links = () =>
  [display, text].map((href) => ({ rel: 'preload', as: 'font' as const, type: 'font/woff2', crossOrigin: 'anonymous' as const, href }));

export function Layout({ children }: { children: ReactNode }) {
  return (
    // (the script below puts its classes on it before the page is hydrated)
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta charSet="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <Meta />
        <meta name="theme-color" content="#ffffff" />
        <script dangerouslySetInnerHTML={{ __html: LOOK }} />
        <link rel="icon" type="image/png" href="/favicon.png" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
        <Links />
        <noscript>
          <style dangerouslySetInnerHTML={{ __html: NO_SCRIPT }} />
        </noscript>
      </head>
      <body>
        {children}
        <ScrollRestoration getKey={scrollKey} />
        <Scripts />
      </body>
    </html>
  );
}

// The one file that answers for every address with none of its own (404.html): blank until the page's code is in. Every page
// has a head of its own in place of this title
export const meta = () => [{ title: NOT_FOUND }];
export function HydrateFallback() {
  return null;
}

// ?island=1, in development only (a production build leaves it out): the pipeline proof, the Blender-built camp island
// loaded from the kit
const IslandProof = import.meta.env.DEV ? lazy(() => import('./island/IslandProof')) : null;

export default function Root() {
  const [proof, setProof] = useState(false);
  useLayoutEffect(() => {
    if (IslandProof && new URLSearchParams(window.location.search).get('island') === '1') setProof(true);
  }, []);
  return IslandProof && proof ? (
    <Suspense fallback={null}>
      <IslandProof />
    </Suspense>
  ) : (
    <Outlet />
  );
}
