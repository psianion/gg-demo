// The guides tree: only guides that are written. A page is listed once its body is in guides.ts; the ones
// still to write are planned in docs/2026-11-24-guides-to-write.md. Slugs are the URL: /docs/<slug>.

import { guides } from './guides';

export interface DocPage {
  slug: string;
  title: string;
  summary: string;
  sample: boolean;
}

export interface DocGroup {
  id: string;
  title: string;
  line: string;
  pages: DocPage[];
  sample: boolean;
}

export const docsIntro = {
  text: 'The first guides, for players and GMs. More are being written.',
  sample: false,
};

const page = (slug: string, title: string, summary: string): DocPage => ({ slug, title, summary, sample: false });

const allGroups: DocGroup[] = [
  {
    id: 'getting-started',
    title: 'Getting started',
    line: 'From nothing to your first table.',
    sample: false,
    pages: [
      page('install', 'Install Good Goblin', 'Run Canvas, Table and Handouts on your own computer with Docker.'),
      page('host-your-first-table', 'Host your first table', 'How to host a game on Good Goblin Table: make a campaign, add a map, open the table and invite your players. Hosting is in closed beta.'),
      page('invite-your-players', 'Invite your players', 'How to invite players to a game on Good Goblin Table: send the invite link, read out the six-character code or show the QR code. Players join in a browser.'),
      page('join-a-game', 'Join a game', "How to join a game on Good Goblin Table: open your GM's invite link, type your name and pick a character. It runs in your browser, with nothing to install."),
    ],
  },
  {
    id: 'map-editor',
    title: 'Canvas, the map editor',
    line: 'Build battle maps before the session.',
    sample: false,
    pages: [page('your-first-map', 'Your first map', 'How to make your first battle map in Good Goblin Canvas: draw a lit room with a door, set where the party starts and publish it to your table.')],
  },
  {
    id: 'live-table',
    title: 'Table, the live table',
    line: 'Run the session with your players.',
    sample: false,
    pages: [
      page('dnd-beyond-sheets', 'Play from your D&D Beyond sheet with Beyond20', 'How to play from a D&D Beyond character sheet on Good Goblin Table with the free Beyond20 extension: its rolls, hit points and conditions reach the table on their own.'),
    ],
  },
  {
    id: 'self-hosting',
    title: 'Self-hosting',
    line: 'Run Good Goblin from your own machine.',
    sample: false,
    pages: [page('updating', 'Updating Good Goblin', 'Move to the latest build and keep your campaigns.')],
  },
];

// a page with no body in guides.ts is left out, and so is a group with none
export const docGroups: DocGroup[] = allGroups
  .map((g) => ({ ...g, pages: g.pages.filter((p) => p.slug in guides) }))
  .filter((g) => g.pages.length > 0);

/** every page in tree order, for previous and next */
export const docPages = docGroups.flatMap((g) => g.pages.map((p) => ({ ...p, group: g })));

/** where a link to a guide (or a guide group) goes: the guide itself once it is listed, else the guides landing */
export const guideHref = (slug: string) => (docPages.some((p) => p.slug === slug) ? `/docs/${slug}` : '/docs');
export const groupHref = (id: string) => (docGroups.some((g) => g.id === id) ? `/docs#${id}` : '/docs');
export const hasGuide = (slug: string) => docPages.some((p) => p.slug === slug);
