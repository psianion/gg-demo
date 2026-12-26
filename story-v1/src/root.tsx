import { lazy, Suspense, useLayoutEffect, useState, type ReactNode } from 'react';
import { Links, Meta, Outlet, Scripts, ScrollRestoration, type Location } from 'react-router';
// display: Bricolage Grotesque, with its optical-size axis; text: Schibsted Grotesk (both SIL OFL, self-hosted)
import '@fontsource-variable/bricolage-grotesque/opsz.css';
import '@fontsource-variable/schibsted-grotesk/index.css';
import '@fontsource-variable/schibsted-grotesk/wght-italic.css';
import './styles.css';

// The document around every page. The pages themselves are in routes.ts.

// the site's theme is the island's look the visitor last chose (site/theme.ts): on the root before first paint
const LOOK = `try {
  var light = localStorage.getItem('gg.light'), weather = localStorage.getItem('gg.weather'), root = document.documentElement.classList;
  if (light === 'night') root.add('night');
  if (weather === 'rain' || weather === 'snow') root.add(weather);
} catch (e) {}`;

const GRAPH = {
  '@context': 'https://schema.org',
  '@graph': [
    { '@type': 'WebSite', name: 'Good Goblin', url: 'https://goodgobl.in/' },
    {
      '@type': 'SoftwareApplication',
      name: 'Good Goblin',
      url: 'https://goodgobl.in/',
      description:
        'Free, open-source VTT tools for Game Masters: draw maps with dynamic lighting, run them live with fog of war, and host it all on your own machine.',
      applicationCategory: 'GameApplication',
      isAccessibleForFree: true,
      license: 'https://www.gnu.org/licenses/agpl-3.0.html',
      offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
    },
  ],
};

// every full page load has the key 'default', so those are kept by address, or one page opens at another's scroll
const scrollKey = (l: Location) => (l.key === 'default' ? l.pathname : l.key);

export function Layout({ children }: { children: ReactNode }) {
  return (
    // (the script below puts the look's classes on it before the page is hydrated)
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta charSet="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Good Goblin | Free, open-source VTT tools for D&amp;D</title>
        <meta name="description" content="Free, open-source VTT tools for Game Masters: draw maps with dynamic lighting, run them live with fog of war, and host it all on your own machine." />
        <meta property="og:type" content="website" />
        <meta property="og:site_name" content="Good Goblin" />
        <meta property="og:title" content="Good Goblin | VTT tools for Game Masters" />
        <meta property="og:description" content="Draw the map, run the table, keep the campaign. Free, and hosted on your own machine. Players join in the browser." />
        <meta property="og:image" content="https://goodgobl.in/og.jpg" />
        <meta property="og:image:width" content="1200" />
        <meta property="og:image:height" content="630" />
        <meta property="og:image:alt" content="The Good Goblin goblin at his campfire, with a signpost, a bench and a lantern." />
        <meta name="twitter:card" content="summary_large_image" />
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(GRAPH) }} />
        <Meta />
        <meta name="theme-color" content="#ffffff" />
        <script dangerouslySetInnerHTML={{ __html: LOOK }} />
        <link rel="icon" type="image/png" href="/favicon.png" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
        <Links />
      </head>
      <body>
        {children}
        <ScrollRestoration getKey={scrollKey} />
        <Scripts />
      </body>
    </html>
  );
}

// an address with no file of its own is blank until its page's code is in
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
