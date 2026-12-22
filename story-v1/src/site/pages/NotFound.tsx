import { lazy, Suspense } from 'react';
import { usePageMeta } from '../meta';

// The page for an address with nothing at it: the painted camp where the goblin rolled a 1 for directions.
// It comes as its own file, so the guides and the changelog, which show it for an unknown page, do not carry it.
const Camp = lazy(() => import('./notfound/painted/Painted'));

export default function NotFound() {
  usePageMeta('Page not found');
  return (
    <Suspense fallback={null}>
      <Camp />
    </Suspense>
  );
}
