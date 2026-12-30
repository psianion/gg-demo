import { readdirSync, renameSync, rmdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Config } from '@react-router/dev/config';
import { factsText } from './src/site/content/facts';
import { ORIGIN, pages } from './src/site/content/pages';

export default {
  appDirectory: 'src',
  buildDirectory: 'dist', // the site itself is dist/client
  // every page in the list is written as a file at build time; there is no server to draw one later
  ssr: false,
  prerender: pages.map((p) => p.path),
  buildEnd({ reactRouterConfig }) {
    const site = join(reactRouterConfig.buildDirectory, 'client');
    // about/index.html would be served at /about/, and about.html is at /about, the address the page gives as its own
    const inner = pages.map((p) => join(site, p.path)).slice(1);
    for (const at of inner) renameSync(join(at, 'index.html'), `${at}.html`);
    for (const at of inner.reverse()) if (readdirSync(at).length === 0) rmdirSync(at);
    // what every address with no file of its own gets, with a 404 (wrangler.jsonc)
    renameSync(join(site, '__spa-fallback.html'), join(site, '404.html'));
    const urls = pages.filter((p) => p.published).map((p) => `  <url>\n    <loc>${ORIGIN}${p.path}</loc>\n  </url>\n`);
    writeFileSync(
      join(site, 'sitemap.xml'),
      `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('')}</urlset>\n`,
    );
    // the page /facts as plain markdown
    writeFileSync(join(site, 'llms.txt'), factsText);
  },
} satisfies Config;
