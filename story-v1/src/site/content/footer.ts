// The footer's words: the line under the name, its rows of links, and the names of the two switches that set the
// look of the site from any page (the island's Light and Weather, the homepage's chips). The ways off the site,
// GitHub and Discord, are in links.ts.

import type { Weather } from '../../stage/state';
import { groupHref, guideHref } from './docs';

export const line = 'Free, open-source VTT tools for Game Masters, for D&D and any tabletop RPG.';

// each row is a line of links; its title is read out, not shown
export const rows: { title: string; links: { label: string; to: string }[] }[] = [
  {
    title: 'Product',
    links: [
      { label: 'Canvas guide', to: groupHref('map-editor') },
      { label: 'Table guide', to: groupHref('live-table') },
      { label: 'Install', to: guideHref('install') },
      { label: 'Roadmap', to: '/roadmap' },
    ],
  },
  {
    title: 'Project',
    links: [
      { label: 'About', to: '/about' },
      { label: 'Legal', to: '/legal' },
    ],
  },
];

// a switch says what it is on in its tooltip and to a screen reader: "Light: Day". Light's two are day, then night;
// Weather's are in the order a press goes through them
export const light: { title: string; options: { id: 'day' | 'night'; label: string }[] } = {
  title: 'Light',
  options: [
    { id: 'day', label: 'Day' },
    { id: 'night', label: 'Night' },
  ],
};

export const weather: { title: string; options: { id: Weather; label: string }[] } = {
  title: 'Weather',
  options: [
    { id: 'clear', label: 'Clear' },
    { id: 'rain', label: 'Rain' },
    { id: 'snow', label: 'Snow' },
  ],
};
