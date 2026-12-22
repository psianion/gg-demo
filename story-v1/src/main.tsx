import { StrictMode, lazy, Suspense } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource/metamorphous/400.css';
import '@fontsource/cinzel/400.css';
import '@fontsource/cinzel/700.css';
import '@fontsource/vollkorn/400.css';
import '@fontsource/vollkorn/400-italic.css';
import '@fontsource/vollkorn/500.css';
import '@fontsource/vollkorn/600.css';
import './styles.css';

// The homepage is the hero in Home (the story plays in place from its "See for yourself"). Every other
// route is the site's (site/Site.tsx).
const HomePage = lazy(() => import('./Home'));
const Site = lazy(() => import('./site/Site'));

// ?island=1 — the pipeline proof: the Blender-built camp island, loaded from the kit
const ISLAND = new URLSearchParams(window.location.search).get('island') === '1';
const IslandProof = ISLAND ? lazy(() => import('./island/IslandProof')) : null;

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {IslandProof ? (
      <Suspense fallback={null}>
        <IslandProof />
      </Suspense>
    ) : (
      <Suspense fallback={null}>
        <Site Home={HomePage} />
      </Suspense>
    )}
  </StrictMode>,
);
