import { createHash } from 'node:crypto';
import { globSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import { reactRouter } from '@react-router/dev/vite';

// every model and picture by its address, with a hash of its contents (src/kept.ts)
const PUBLIC = fileURLToPath(new URL('public/', import.meta.url));
const VERSIONS = Object.fromEntries(
  globSync('{models,art}/**/*.*', { cwd: PUBLIC }).sort().map((file) => [
    `/${file.replaceAll('\\', '/')}`,
    createHash('sha256').update(readFileSync(PUBLIC + file)).digest('hex').slice(0, 10),
  ]),
);

export default defineConfig({
  define: { __VERSIONS__: JSON.stringify(VERSIONS) },
  plugins: [
    reactRouter(),
    {
      name: 'kept-in-styles', // the pictures a stylesheet names
      enforce: 'pre',
      transform: (code, id) =>
        /\.css($|\?)/.test(id) ? code.replace(/url\('(\/(?:models|art)\/[^'?]+)'\)/g, (_, url) => `url('${url}?v=${VERSIONS[url]}')`) : null,
    },
  ],
});
