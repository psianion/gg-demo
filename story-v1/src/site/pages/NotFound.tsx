import { lazy, Suspense } from 'react';
import { metaAt } from '../meta';

// The page for an address with nothing at it: the painted camp where the goblin rolled a 1 for directions.
// It comes as its own file, so the guides and the changelog, which show it for an unknown page, do not carry it.
const Camp = lazy(() => import('./notfound/painted/Painted'));

export const meta = () => metaAt();

export default function NotFound() {
  return (
    <Suspense fallback={null}>
      <Camp />
    </Suspense>
  );
}
