// About. The origin's dates are from the product repo's history. The sign-off is still a Sample, and a
// production build leaves it out (listed.ts).

import { listed } from './listed';

export interface AboutSection {
  id: string;
  heading: string;
  paragraphs: string[];
  sample: boolean;
}

const allSections: AboutSection[] = [
  {
    id: 'origin',
    heading: 'Where it started',
    paragraphs: [
      'Good Goblin started in March 2026 as a map editor called Map-Goblin. Making one battle map took too many tools: one to draw it, another to light it, and then every wall again by hand.',
      'The live table and its fog of war arrived in July. By the end of August there was a Discord bot and a new name.',
    ],
    sample: false,
  },
  {
    id: 'privacy',
    heading: 'Your table, your data',
    paragraphs: [
      'Good Goblin runs on your own computer. Your maps, campaigns and session recordings are stored there.',
      'The Discord bot, and the tunnel that lets players in from outside your home, are both off until you turn them on.',
    ],
    sample: false,
  },
  {
    id: 'philosophy',
    heading: 'How it is designed',
    paragraphs: [
      'Good Goblin is the stagehand. It looks after the light, the fog, the turn order and the sound while you run the story.',
      'The DM keeps the last word. Clear the fog by hand, keep a roll to yourself, or undo a change in the middle of a session.',
    ],
    sample: false,
  },
  {
    id: 'commitment',
    heading: 'What we commit to',
    paragraphs: ['Every tool stays free, with no paid tier. The code stays open, so your campaign never depends on us.'],
    sample: false,
  },
];
export const aboutSections = allSections.filter(listed);

export const signOff = { text: 'Placeholder sign-off', sample: true };
