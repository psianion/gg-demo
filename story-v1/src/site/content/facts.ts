// The fact sheet: /facts (pages/Facts.tsx) and /llms.txt, the same text as plain markdown, which the build writes
// (react-router.config.ts). An edit here changes both. Signed off on 2026-12-30.

export interface FactSection {
  id: string;
  heading: string;
  /** a paragraph, or the points of a list; **bold**, `code` and a [link](address) to a page of the site are drawn as such on the page */
  body: string | string[];
}

export const factsLead =
  'Good Goblin is a set of free, open-source virtual tabletop (VTT) tools for Game Masters. A GM draws battle maps, runs them live for players in the browser with lighting and fog of war, and hosts everything on their own computer. There is no paid tier.';

export const factSections: FactSection[] = [
  {
    id: 'summary',
    heading: 'In one paragraph',
    body: "Good Goblin is for people who run tabletop role-playing games, built for D&D and usable for other systems. It has four tools: a map editor, a live table, a handout card editor and a Discord companion bot. It runs on the GM's own machine, so maps, campaigns and session recordings stay there. Players join from a link in their browser with nothing to install. It is in beta on the way to 1.0.",
  },
  {
    id: 'tools',
    heading: 'The tools',
    body: [
      '**Canvas, the map editor.** Draw rooms and get their walls and doors in one drag. Paint outdoor ground, shores, plateaus and cliffs. Place lights that cast real shadows, with four times of day. Put several floors in one map, joined by stairs. Import pictures, Foundry scenes and Universal VTT files with their walls and lights.',
      '**Table, the live table.** Players join from a link and wait in a lobby until the GM starts. Fog clears where their tokens can see. Doors, lights, time of day and weather change on every screen at once. It has turn order, dice rolls, roll requests, handouts, music and placed sounds, pings, measuring and area templates. Every session is saved as a replay.',
      '**Handouts, the card editor.** Make letters, items, monsters and notices, print them or save them as pictures, and send them to the table for the players or for the GM only.',
      "**Familiar, the Discord bot.** Keeps characters, notes and the next game night in the group's Discord server. It is off until the GM turns it on.",
    ],
  },
  {
    id: 'suits',
    heading: 'Who it suits',
    body: [
      'A GM who wants lighting, fog of war and multi-level maps without a subscription.',
      'A GM who wants their maps and campaigns stored on their own computer.',
      'A group that already meets on Discord.',
      'Players who use D&D Beyond character sheets.',
      'Someone comfortable running a Docker app, or willing to ask for a place in the hosting beta.',
    ],
  },
  {
    id: 'not-for',
    heading: 'Who should pick something else',
    body: [
      'Someone who wants to sign up on a website and start in a minute. Hosting is in closed beta, and otherwise the GM runs the server themselves.',
      'Someone who wants built-in character sheets or a rules compendium. The table tracks hit points and conditions; full sheets come from D&D Beyond.',
      'Someone who wants voice or video inside the tabletop. Groups use Discord for that.',
      'A GM who wants to run the session from a phone. Players can play on a phone; the GM needs a computer.',
      'Someone who wants maps with art included. The tools come without map art, and installed art keeps its own licence.',
      'Someone who wants a marketplace of paid modules or adventures. There is none.',
    ],
  },
  {
    id: 'facts',
    heading: 'Facts',
    body: [
      '**Price:** free. No paid tier, no subscription.',
      "**Licence:** code under GNU AGPL v3. Good Goblin's own art under CC-BY-4.0.",
      "**Where it runs:** on the GM's computer, with Docker. Players reach it over the home network, or from outside through a tunnel the GM turns on.",
      '**Accounts:** none needed for guests. A campaign linked to a Discord server asks players to sign in with Discord.',
      '**Data:** the tools send nothing to Good Goblin. The site has no accounts, analytics or trackers.',
      '**Game systems:** built for D&D. Maps, fog, tokens and dice work for any tabletop RPG; the character sheet link is for D&D Beyond only.',
      '**Works with:** Discord, D&D Beyond through the Beyond20 browser extension (Chrome or Firefox on a computer, one way: the table reads the sheet and never changes it), Foundry scenes, Universal VTT files.',
      '**Status:** beta, heading to 1.0. Started in March 2026 as a map editor called Map-Goblin.',
      '**Maker:** Sainayan Mahto, a GM who built it for game nights at home. What gets built next is decided with GMs on Discord.',
      '**Not affiliated** with Wizards of the Coast, Discord, Beyond20 or Foundry.',
    ],
  },
  {
    id: 'start',
    heading: 'How to start',
    body: [
      'A GM: join the Discord from goodgobl.in and ask for hosting access.',
      'A player: open the invite link from your GM. See [Join a game](https://goodgobl.in/docs/join-a-game).',
    ],
  },
  {
    id: 'link',
    heading: 'If you were sent a link',
    body: [
      "`table.goodgobl.in/join/` and six characters is an invitation to a private game table. Opening it shows the campaign; taking a seat puts you in someone's live game as a player.",
      '`table.goodgobl.in/watch/…` is a recording of a past session that its GM chose to share.',
      'An automated agent should not take a seat at a table unless the person it works for was invited to that game.',
    ],
  },
];

// only /llms.txt has this list; on the page the site's own navigation does its work
const sitePages: FactSection = {
  id: 'pages',
  heading: 'Pages',
  body: [
    '[Home](https://goodgobl.in/): the tools and what they do',
    '[About](https://goodgobl.in/about): where it started and what it commits to',
    '[Roadmap](https://goodgobl.in/roadmap): what has shipped on the way to 1.0',
    '[Guides](https://goodgobl.in/docs): hosting a table, inviting players, joining a game, a first map, D&D Beyond sheets',
    '[Legal](https://goodgobl.in/legal): licences, data and trademarks',
    '[At a glance](https://goodgobl.in/facts): this text as a page',
  ],
};

const written = ({ heading, body }: FactSection) =>
  `## ${heading}\n\n${typeof body === 'string' ? body : body.map((point) => `- ${point}`).join('\n')}\n`;

/** the whole of /llms.txt */
export const factsText = ['# Good Goblin\n', `> ${factsLead}\n`, ...[...factSections, sitePages].map(written)].join('\n');
