import { StrictMode } from 'react';
import { hydrateRoot } from 'react-dom/client';
import { HydratedRouter } from 'react-router/dom';

hydrateRoot(
  document,
  <StrictMode>
    <HydratedRouter />
  </StrictMode>,
  // the page as it was written and as it is first drawn here must be the same: where they are not, say so
  { onRecoverableError: (error, { componentStack }) => console.error(error, componentStack) },
);
