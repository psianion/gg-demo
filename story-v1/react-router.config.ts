import type { Config } from '@react-router/dev/config';
import { pages } from './src/site/content/pages';

export default {
  appDirectory: 'src',
  buildDirectory: 'dist', // the site itself is dist/client
  // every page in the list is written as a file at build time; there is no server to draw one later
  ssr: false,
  prerender: pages.map((p) => p.path),
} satisfies Config;
