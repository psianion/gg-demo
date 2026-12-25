// /legal: the short page signed off on 2026-12-17 (docs/2026-12-17-legal-copy.md), with the maker's name and
// contact email as given on 2026-12-23.

export interface LegalSection {
  id: string;
  heading: string;
  paragraphs: string[];
  sample: boolean;
}

export const LEGAL_UPDATED = 'December 26, 2026';

export const legalLead =
  'Good Goblin is a set of tools I built for my own game nights and open-sourced for yours. It’s free, it isn’t for sale, and it runs on your own machine. This page says what that means.';

const section = (id: string, heading: string, ...paragraphs: string[]): LegalSection => ({ id, heading, paragraphs, sample: false });

export const legalSections: LegalSection[] = [
  section(
    'yours',
    'What you make is yours',
    'Maps, scenes and campaigns you make with Good Goblin belong to you. Use them however you like, with no fee or credit line. Any art you placed in them keeps its own license.',
  ),
  section(
    'licenses',
    'Licenses',
    'The tools (Canvas, Table, Handouts and Familiar) are open source under the GNU AGPL v3. Our own art is under CC-BY-4.0.',
    'The tools come without map art. Art you install is under its own license, and it’s up to you to have the right to use it.',
  ),
  section(
    'data',
    'Your data',
    'This site keeps no data about you: no accounts, no analytics, no trackers. During the beta, Cloudflare sets one cookie for security. The site only remembers your Light and Weather choice, in your own browser.',
    'The tools run on your computer and send nothing to us. What your table and Familiar store, including Discord names for players who sign in, stays in the copy you host.',
  ),
  section(
    'warranty',
    'No warranty',
    'Good Goblin comes as it is, without warranty, as far as the law allows. You run your own copy, so keep backups of anything you care about.',
  ),
  section(
    'trademarks',
    'Trademarks',
    'Good Goblin is unofficial and not affiliated with Wizards of the Coast. Dungeons & Dragons, D&D and D&D Beyond are trademarks of Wizards of the Coast LLC. Discord, Beyond20, Foundry Virtual Tabletop and Universal VTT belong to their owners; we name them only to say what Good Goblin works with.',
  ),
  section(
    'credits',
    'Credits',
    'The island is built from CC0 models by KayKit (Kay Lousberg) and Quaternius. Fonts: Bricolage Grotesque and Schibsted Grotesk (SIL Open Font License).',
  ),
  section(
    'contact',
    'Contact',
    'Good Goblin is made by Sainayan Mahto. Questions, or a security problem to report privately: psianion@gmail.com.',
  ),
];
