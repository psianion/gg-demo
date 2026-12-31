import { index, layout, route, type RouteConfig } from '@react-router/dev/routes';

// Every address of the site, inside the one layout (site/Site.tsx). The guides' landing and its articles are one
// file, and so are the changelog and its releases; the last line takes whatever else is asked for.
export default [
  layout('site/Site.tsx', [
    index('Home.tsx'),
    route('docs', 'site/pages/Docs.tsx', { id: 'docs' }),
    route('docs/:slug', 'site/pages/Docs.tsx', { id: 'doc' }),
    route('changelog', 'site/pages/Changelog.tsx', { id: 'changelog' }),
    route('changelog/:version', 'site/pages/Changelog.tsx', { id: 'release' }),
    route('roadmap', 'site/pages/Roadmap.tsx'),
    route('about', 'site/pages/About.tsx'),
    route('facts', 'site/pages/Facts.tsx'),
    route('legal', 'site/pages/Legal.tsx'),
    route('*', 'site/pages/NotFound.tsx'),
  ]),
] satisfies RouteConfig;
