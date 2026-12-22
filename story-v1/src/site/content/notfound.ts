// The signpost on the 404 page: one line here is one board, top to bottom. Each plank is cut to its label, so a new
// name or link needs nothing else changed. Made for three boards; two or four also stand.

import { links } from './links';

export interface Board {
  /** 3 to 14 characters reads best */
  label: string;
  /** a path on this site ('/docs'), or a full address */
  to: string;
  /** the side its cut end points to */
  points: 'left' | 'right';
}

export const signpost: Board[] = [
  { label: 'Guides', to: '/docs', points: 'right' },
  { label: 'Roadmap', to: '/roadmap', points: 'left' },
  { label: links.discord.label, to: links.discord.href, points: 'right' },
];
