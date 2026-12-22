// The guides: the planned tree (docs/2026-11-24-guides-to-write.md). Every page is a Sample stand-in until
// its guide is written; then its flag comes off. Slugs are the URL: /docs/<slug>.

import { guides } from './guides';
import { listed } from './listed';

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
  text: 'The first guides, for players and DMs. More are being written.',
  sample: false,
};

// a page is real once its body is in guides.ts
const page = (slug: string, title: string, summary: string): DocPage => ({ slug, title, summary, sample: !(slug in guides) });

const allGroups: DocGroup[] = [
  {
    id: 'getting-started',
    title: 'Getting started',
    line: 'From nothing to your first table.',
    sample: true,
    pages: [
      page('what-is-good-goblin', 'What is Good Goblin?', 'The map editor, the live table and the Discord bot, and how they fit together.'),
      page('install', 'Install Good Goblin', 'Get Good Goblin running on your own machine.'),
      page('host-your-first-table', 'Host your first table', 'Make a campaign, add a map, open the table and start the session.'),
      page('invite-your-players', 'Invite your players', 'Send the link, the code or a QR code, and check it works before game night.'),
      page('join-a-game', 'Join a game', "Open your DM's invite, take a seat and pick a character."),
      page('playing-in-person', 'Playing in person', 'Run Good Goblin on a screen at the table, with no internet and no accounts.'),
      page('any-ttrpg', 'Using Good Goblin with any TTRPG', 'Built with D&D in mind, ready for Pathfinder, Call of Cthulhu or your own system.'),
    ],
  },
  {
    id: 'map-editor',
    title: 'Map editor',
    line: 'Build battle maps before the session.',
    sample: true,
    pages: [
      page('your-first-map', 'Your first map', 'Build one lit room with a door, and send it to your table.'),
      page('walls-and-doors', 'Walls and doors', 'Draw walls that block movement and sight, and doors your players can open.'),
      page('dynamic-lighting', 'Dynamic lighting', 'Light the scene with torches, lanterns and spells, and let walls cast the shadows.'),
      page('fog-of-war', 'Fog of war', 'Hide the map and reveal it live as the party explores.'),
      page('multi-level-maps', 'Multi-level maps', 'Stack floors, cellars and towers in one map, and move the party between them.'),
      page('importing-maps-and-tokens', 'Importing maps and tokens', 'Bring in your own map images, tokens and art.'),
    ],
  },
  {
    id: 'live-table',
    title: 'Live table',
    line: 'Run the session with your players.',
    sample: true,
    pages: [
      page('running-a-session', 'Running a session', 'Everything you do on the night, from opening the table to wrapping up.'),
      page('dm-controls', 'DM controls', 'Decide what each player sees and can touch, and set the table up your way.'),
      page('dice-and-initiative', 'Dice and initiative', 'Roll in the open or in secret, and keep turn order in combat.'),
      page('showing-handouts', 'Showing handouts', 'Share images, letters and maps with the whole party or one player.'),
      page('dnd-beyond-sheets', 'Play from your D&D Beyond sheet', 'Link your sheet with the Beyond20 extension, so its rolls, hit points and conditions reach the table.'),
    ],
  },
  {
    id: 'discord-bot',
    title: 'Discord bot',
    line: 'Play online, and keep the party together between sessions.',
    sample: true,
    pages: [
      page('add-the-bot', 'Add the bot to your server', 'Invite the Good Goblin bot to your Discord server and link it to your table.'),
      page('playing-online', 'Playing online through Discord', 'How players join your table from Discord.'),
      page('rolls-in-discord', 'Rolls in Discord', 'Roll dice in your Discord channels.'),
      page('session-reminders', 'Session reminders', 'Remind the party before game night, automatically.'),
    ],
  },
  {
    id: 'self-hosting',
    title: 'Self-hosting',
    line: 'Run Good Goblin from your own machine.',
    sample: true,
    pages: [
      page('your-machine-as-host', 'Your machine as host', 'What your computer needs, and what happens while a session runs.'),
      page('updating', 'Updating Good Goblin', 'Move to a new release without losing anything.'),
      page('backups', 'Backups', 'Keep your maps and campaigns safe.'),
    ],
  },
  {
    id: 'help',
    title: 'Help',
    line: 'Common questions and fixes.',
    sample: true,
    pages: [
      page('faq', 'Frequently asked questions', 'Is it free, do players need accounts, which systems it supports, and more.'),
      page('troubleshooting', 'Troubleshooting', 'Fixes for the problems DMs run into most.'),
    ],
  },
];

// the body every placeholder article shares, until its real text is written
export const placeholderBody = {
  paragraphs: [
    'This page is a placeholder. The real guide will be written here, in short steps, with a picture where one helps.',
    'Nothing on this page describes how Good Goblin works yet.',
  ],
  sample: true,
};

// a production build lists only written guides (listed.ts), and leaves out a group with none
export const docGroups: DocGroup[] = allGroups
  .map((g) => ({ ...g, pages: g.pages.filter(listed), sample: g.pages.every((p) => p.sample) }))
  .filter((g) => g.pages.length > 0);

/** every page in tree order, for previous and next */
export const docPages = docGroups.flatMap((g) => g.pages.map((p) => ({ ...p, group: g })));

/** where a link to a guide (or a guide group) goes: the guide itself once it is listed, else the guides landing */
export const guideHref = (slug: string) => (docPages.some((p) => p.slug === slug) ? `/docs/${slug}` : '/docs');
export const groupHref = (id: string) => (docGroups.some((g) => g.id === id) ? `/docs#${id}` : '/docs');
export const hasGuide = (slug: string) => docPages.some((p) => p.slug === slug);
