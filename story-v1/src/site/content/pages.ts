// Every page that is written as a file of its own at build time, with its title and description: the build
// (react-router.config.ts), the sitemap and each page's head (meta.ts) all read this list. The build loads it on its
// own, without the project's Vite settings, so it takes in plain content files only.

import { releases } from './changelog';
import { docPages } from './docs';

export interface Page {
  path: string;
  /** the page's own; the homepage has none, and is named after the site (meta.ts) */
  title?: string;
  description: string;
  /** what a shared link shows, where that is not the title and the description */
  share?: { title: string; description: string };
  /** false keeps a page out of search and out of the sitemap */
  published: boolean;
}

export const ORIGIN = 'https://goodgobl.in';
export const DESCRIPTION =
  'Free, open-source virtual tabletop (VTT) tools for Game Masters: draw battle maps with dynamic lighting, run them live with fog of war, and host it all yourself.';

/** the homepage first */
export const pages: Page[] = [
  {
    path: '/',
    description: DESCRIPTION,
    share: {
      title: 'Good Goblin | VTT tools for Game Masters',
      description: 'Draw the map, run the table, keep the campaign. Free, and hosted on your own machine. Players join in the browser.',
    },
    published: true,
  },
  {
    path: '/about',
    title: 'About',
    description: 'Why Good Goblin makes free, open-source VTT tools that keep your table on your own machine: where it started, how it is designed and what it commits to.',
    published: true,
  },
  {
    path: '/roadmap',
    title: 'Road to 1.0',
    description: 'The Good Goblin roadmap to 1.0: what is being built now and what has shipped. Request features on Discord.',
    published: true,
  },
  {
    path: '/facts',
    title: 'Good Goblin at a glance',
    description: 'What Good Goblin is, who it suits, what it costs and what it does not do: the facts about the free, open-source virtual tabletop tools on one page.',
    published: true,
  },
  {
    path: '/legal',
    title: 'Legal',
    description: 'Free, open source, and not for sale. The licenses, credits and privacy for Good Goblin.',
    published: true,
  },
  {
    path: '/docs',
    title: 'Guides',
    description: 'Good Goblin guides: host your first table, invite your players, build your first map and play from a D&D Beyond sheet.',
    published: true,
  },
  ...docPages.map((p) => ({ path: `/docs/${p.slug}`, title: p.title, description: p.summary, published: !p.sample })),
  // the changelog is published with its first real release
  { path: '/changelog', title: 'Changelog', description: 'Every Good Goblin release, newest first.', published: releases.some((r) => !r.sample) },
  ...releases.map((r) => ({ path: `/changelog/${r.version}`, title: r.version, description: r.summary, published: !r.sample })),
];
