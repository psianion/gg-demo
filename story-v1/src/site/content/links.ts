// Every external link on the site, in one place. `sample: true` marks an address that is not in yet; a
// production build leaves that link out (listed.ts).

import { listed } from './listed';

export interface ExternalLink {
  label: string;
  href: string;
  sample: boolean;
}

export const links = {
  github: { label: 'GitHub', href: 'https://github.com/psianion/map-goblin', sample: false } as ExternalLink,
  discord: { label: 'Discord', href: 'https://discord.gg/xVsU34sW2h', sample: false } as ExternalLink,
  email: { label: 'Email', href: 'mailto:psianion@gmail.com', sample: false } as ExternalLink,
};

/** the ways to get in touch, on About */
export const contact = [links.github, links.discord, links.email].filter(listed);

// the licence line in the footer and on About
export const licence = { text: 'Free and open source. Code: AGPL-3.0. Art: CC-BY-4.0.', sample: false };
