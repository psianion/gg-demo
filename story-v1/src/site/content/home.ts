// The homepage sections below the hero. "Why" holds only what is true today (confirmed by Nayan,
// 2026-11-24); every other line was checked against the product's code on 2026-12-22.

export interface Item {
  title: string;
  line: string;
  sample: boolean;
}

// a Blender render from blender/out/look, copied into public/images
export interface Picture {
  src: string;
  width: number;
  height: number;
  alt: string;
}

// why Good Goblin: the true claims, so no Sample mark. The first is the lead point.
export const why: Item[] = [
  { title: 'Every pro tool, free', line: 'Dynamic lighting, live fog of war, multi-level maps and full control of your table, at no cost.', sample: false },
  { title: 'Your table, on your machine', line: 'It runs on your own computer, so your maps and campaign stay yours. Sessions at a real table need no login.', sample: false },
  { title: 'Open source', line: 'Read the code, change it, keep it. No subscription can lock your campaign away.', sample: false },
];

// the three products; `id` is the anchor on the homepage, `docs` the guide group it links to
export interface Product extends Item {
  id: string;
  docs: string;
  picture: Picture;
}
export const products: Product[] = [
  {
    id: 'map-editor',
    title: 'Map editor',
    line: 'Build battle maps with walls, dynamic lighting and multiple levels, ready before the session.',
    docs: 'map-editor',
    sample: false,
    picture: {
      src: '/images/map-editor.jpg',
      width: 1400,
      height: 1114,
      alt: 'The floating island seen from above: the camp, the path of stones, the trees and the flowers around the rim.',
    },
  },
  {
    id: 'live-table',
    title: 'Live table',
    line: 'Run the night with live fog of war and full control over what every player sees.',
    docs: 'live-table',
    sample: false,
    picture: {
      src: '/images/live-table.jpg',
      width: 1100,
      height: 875,
      alt: 'The island standing on a gridded map on a round wooden table, lit by two candles.',
    },
  },
  {
    id: 'discord-bot',
    title: 'Discord bot',
    line: 'Bring the party in online and keep them together between sessions, in your own server.',
    docs: 'discord-bot',
    sample: false,
    picture: {
      src: '/images/discord-bot.jpg',
      width: 1400,
      height: 604,
      alt: 'The party in a row: a horned mage with a staff, an orc with an axe, a woman in yellow, a red-bearded dwarf and the goblin.',
    },
  },
];

// four features across the products; `guide` is a docs page slug
export interface Feature extends Item {
  product: string;
  guide: string;
}
export const features: Feature[] = [
  { title: 'Dynamic lighting', product: 'Map editor and live table', line: 'Walls throw real shadows, and a torch lights the way for whoever carries it.', guide: 'dynamic-lighting', sample: false },
  { title: 'Live fog of war', product: 'Live table', line: 'The map clears as the party explores, or by hand with a brush.', guide: 'fog-of-war', sample: false },
  { title: 'Multi-level maps', product: 'Map editor', line: 'Towers, dungeons and cellars as floors of one map, joined by stairs the party can walk.', guide: 'multi-level-maps', sample: false },
  { title: 'Full DM control', product: 'Live table', line: 'Decide what the party sees, hand a letter to one player, and undo a slip mid-session.', guide: 'dm-controls', sample: false },
];

// the smaller table features; `icon` names the glyph the page draws beside each
export interface SmallFeature {
  title: string;
  icon: 'dice' | 'initiative' | 'ruler' | 'handout' | 'condition' | 'pin' | 'notes' | 'sound';
}
export const smallFeatures: SmallFeature[] = [
  { title: 'Dice roller', icon: 'dice' },
  { title: 'Initiative tracker', icon: 'initiative' },
  { title: 'Grid and measuring', icon: 'ruler' },
  { title: 'Handouts', icon: 'handout' },
  { title: 'Token conditions', icon: 'condition' },
  { title: 'Map pins', icon: 'pin' },
  { title: 'Session notes', icon: 'notes' },
  { title: 'Ambient sound', icon: 'sound' },
];

// start here: six steps, each into the guides; `guide` is a docs page slug
export interface Step extends Item {
  guide: string;
}
export const steps: Step[] = [
  { title: 'Install', line: 'Start it on your computer with Docker.', guide: 'install', sample: false },
  { title: 'Host your first table', line: 'Make a campaign and get its invite link.', guide: 'host-your-first-table', sample: false },
  { title: 'Invite your players', line: 'Send the link. It opens in the browser.', guide: 'invite-your-players', sample: false },
  { title: 'Make your first map', line: 'Draw it, then publish it to your campaign.', guide: 'your-first-map', sample: false },
  { title: 'Run a session', line: 'Start when everyone has a seat.', guide: 'running-a-session', sample: false },
  { title: 'Add the bot', line: 'Schedule, roll and take notes in Discord.', guide: 'add-the-bot', sample: false },
];

// the closing band
export const closingPicture: Picture = {
  src: '/images/campfire.jpg',
  width: 1600,
  height: 1272,
  alt: 'The goblin warming himself at the campfire, the signpost, the bench and the lantern around him.',
};

// the not-found page
export const lostPicture: Picture = {
  src: '/images/goblin.jpg',
  width: 600,
  height: 804,
  alt: 'The goblin in his brown hood, looking straight out with a toothy grin.',
};
