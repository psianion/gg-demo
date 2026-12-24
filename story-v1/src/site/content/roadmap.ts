// The road to 1.0, no dates. `plan` is the planned order. Now and Shipped follow the product repo's open and
// merged pull requests; a stage with no items yet has no tab.

import { links } from './links';

export type Stage = 'now' | 'next' | 'later' | 'shipped';

export interface RoadItem {
  id: string;
  title: string;
  line: string;
  stage: Stage;
  plan: number;
  sample: boolean;
}

export const roadmapIntro = {
  text: 'What we are building now, and what has already shipped on the way to 1.0.',
  sample: false,
};

// how feature requests come in
export const requests = {
  text: 'Missing something? Ask for it on',
  link: links.discord,
};

const item = (id: string, title: string, line: string, stage: Stage, plan: number): RoadItem => ({
  id, title, line, stage, plan, sample: false,
});

export const roadItems: RoadItem[] = [
  item('handouts-at-the-table', 'Handouts at the table', 'Send a card from Handouts to your game, for the players or for the GM only.', 'shipped', 1),
  item('handouts', 'Handouts', 'A card editor for letters, items, monsters and notices, to print or save as pictures.', 'shipped', 2),
  item('water', 'Water', 'Clear water that fills the low ground of a map and shows how deep it is.', 'shipped', 3),
  item('stairs', 'Stairs between levels', 'Straight, curved and spiral stairs join the floors of one map.', 'shipped', 4),
  item('sound', 'Sound at the table', 'Music for the lobby, the table and combat, and placed sounds that dull through walls.', 'shipped', 5),
  item('sheets', 'Discord and D&D Beyond', 'Sign in with Discord, and link D&D Beyond sheets through Beyond20.', 'shipped', 6),
  item('recordings', 'Session recordings', 'Each session is recorded, so the GM can play it back on the table.', 'shipped', 7),
  item('fog', 'Live fog of war', 'The map clears as the party explores, or by hand with a brush.', 'shipped', 8),
];
