// The homepage sections below the hero. The words are the reviewed copy of 2026-12-17
// (docs/2026-12-17-home-copy.md), true of what ships today, so nothing here carries a Sample mark.

import { demos, links } from './links';

// one claim: a short lead, then one plain sentence
export interface Claim {
  title: string;
  line: string;
}

// the tools, each a row of the index (those with no claims share the last); `go` is the tool's link, `status` the
// live demo its pill is about
export interface Tool {
  name: string;
  what: string;
  go: { label: string; href: string };
  status?: keyof typeof demos;
  claims: Claim[];
  also?: string;
}
export const tools: Tool[] = [
  {
    name: 'Canvas',
    what: 'the map editor',
    go: { label: 'Open Canvas', href: demos.canvas },
    status: 'canvas',
    claims: [
      { title: 'Draw a room, get the walls.', line: 'Floors, walls and doors in one drag. Walls meet, join and cut where you draw them.' },
      { title: 'Paint the outdoors.', line: 'Ground, borders and shores with a feathered brush. Raise plateaus with rock slopes and cliffs.' },
      { title: 'Light it the way they’ll see it.', line: 'Torches and lanterns you can switch on and off, walls that cast real shadows, and four times of day.' },
      { title: 'Put the cellar under the tavern.', line: 'Every floor of a building in one map, joined by stairs. Copy a room from one level to the next.' },
      { title: 'Bring the maps you already have.', line: 'Images, Foundry scenes and Universal VTT files, walls and lights included.' },
    ],
  },
  {
    name: 'Table',
    what: 'the live table',
    go: { label: 'Open Table', href: demos.table },
    status: 'table',
    claims: [
      { title: 'Players join in the browser.', line: 'Send a link. They wait in the lobby with their seat until you start, and guests need no account.' },
      { title: 'The map opens as they walk.', line: 'Fog clears where their tokens can see, and hidden props never reach their screens until someone sees them.' },
      { title: 'Change the room while they’re in it.', line: 'Doors, lights, time of day and weather change on every screen at once.' },
      { title: 'Run the fight without the bookkeeping.', line: 'Portraits, rolls and turn order sit on the party rail. Monsters can take hidden turns, and their hit points stay with you.' },
      { title: 'Bring their sheets.', line: 'D&D Beyond characters link through Beyond20, so their rolls and hit points arrive at the table.' },
      { title: 'Watch the session back.', line: 'Every session is saved as a replay.' },
    ],
    also: 'handouts, music and placed sounds, scenes, roll requests, pins and pings, area templates, pause, token lock, undo, and a reset for the next group.',
  },
  {
    name: 'Handouts',
    what: 'the card editor',
    go: { label: 'Open Handouts', href: demos.handouts },
    status: 'handouts',
    claims: [],
  },
  // a Discord bot: it has no address of its own, so no pill
  {
    name: 'Familiar',
    what: 'the companion bot',
    go: { label: 'Join the Discord', href: links.discord.href },
    claims: [],
  },
];

// what the tools work with
export const worksWith: Claim[] = [
  { title: 'Discord', line: 'Players sign in with it, and Familiar, the companion bot, keeps characters, notes and the next game night in your server.' },
  { title: 'D&D Beyond', line: 'Character sheets join the table through Beyond20.' },
  { title: 'Foundry and Universal VTT', line: 'Scenes come in with their walls and lights.' },
];

// the promise that ends the page; its large line is made of the three titles
export const promise: Claim[] = [
  { title: 'Free to run.', line: 'Lighting, fog of war, multi-level maps and a live table, with nothing behind a paywall.' },
  { title: 'Yours to keep.', line: 'It runs on your computer, so your maps and campaigns stay with you, not on someone else’s server. No subscription can take them away.' },
  { title: 'Shaped by GMs.', line: 'Every tool started at a real game night, and what gets built next is decided with the GMs on Discord.' },
];
