// Checks the built site (dist/client) without a browser: npm run check, after npm run build. Every page of
// src/site/content/pages.ts is there as a file with its own head, one h1 and its words where they can be seen, and nothing
// else is there or in the sitemap.
import { existsSync, globSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { runnerImport } from 'vite';

const SITE = fileURLToPath(new URL('dist/client/', import.meta.url));
const content = async (name) => (await runnerImport(fileURLToPath(new URL(`src/site/content/${name}.ts`, import.meta.url)))).module;
const { DESCRIPTION, ORIGIN, pages } = await content('pages');
const { docGroups, docsIntro } = await content('docs');
const { guides } = await content('guides');
const { shots } = await content('shots');
const { promise, tools, worksWith } = await content('home');
const { aboutSections, signOff } = await content('about');
const { legalLead, legalSections } = await content('legal');
const { releases } = await content('changelog');
const { roadItems, roadmapIntro } = await content('roadmap');
const { line } = await content('footer');

const wrong = [];
const check = (ok, what) => ok || wrong.push(what);

const plain = (s) =>
  s.replaceAll('&lt;', '<').replaceAll('&gt;', '>').replaceAll('&quot;', '"').replaceAll('&#x27;', "'").replaceAll('&amp;', '&').replace(/\s+/g, ' ').trim();

/** what a guide says: its answer, its steps and its questions */
const linesOf = (guide) => [guide.answer, guide.need, ...guide.steps.flatMap((s) => [s.title, s.text, s.note]), ...guide.questions.flatMap((q) => [q.q, q.a])];

// ---- the fact sheet as plain markdown; the page /facts must say every line of it down to its list of pages
let sheet = '';
try {
  sheet = readFileSync(`${SITE}llms.txt`, 'utf8');
  check(sheet.startsWith('# Good Goblin\n'), 'llms.txt: it does not start with its title');
} catch {
  check(false, 'llms.txt: not there');
}
const sheetLines = sheet.split('\n## Pages\n')[0].split('\n').map((l) => l.replace(/^(#+|>|-) /, '').replace(/\*\*|`/g, '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1'));

/** what a page must say: every line of its content file */
function wordsOf(path) {
  if (path === '/facts') return sheetLines;
  if (path === '/') {
    const claims = tools.flatMap((t) => [t.name, t.what, t.also, ...t.claims.flatMap((c) => [c.title, c.line])]);
    return ['Free VTT tools you can host yourself.', 'Join the Discord', ...claims, ...[...worksWith, ...promise].flatMap((c) => [c.title, c.line])];
  }
  if (path === '/about') return [...aboutSections.flatMap((s) => [s.heading, ...s.paragraphs]), signOff.text];
  if (path === '/legal') return [legalLead, ...legalSections.flatMap((s) => [s.heading, ...s.paragraphs])];
  if (path === '/roadmap') return [roadmapIntro.text, ...roadItems.flatMap((r) => [r.title, r.line])];
  if (path === '/docs') return [docsIntro.text, ...docGroups.flatMap((g) => [g.title, g.line, ...g.pages.map((p) => p.title)])];
  if (path === '/changelog') return releases.length ? releases.flatMap((r) => [r.version, r.summary]) : ['There is no numbered release yet.'];
  if (path.startsWith('/docs/')) return linesOf(guides[path.slice(6)]);
  return releases.find((r) => path === `/changelog/${r.version}`).notes.flatMap((n) => [n.heading, ...n.items]);
}

const fileOf = (path) => (path === '/' ? 'index.html' : `${path.slice(1)}.html`);
const all = (html, find) => [...html.matchAll(find)].map((m) => plain(m[1]));
const meta = (html, name) => all(html, new RegExp(`<meta (?:name|property)="${name}" content="([^"]*)"/>`, 'g'));
/** a tag's one value, and that there is one of it */
const one = (at, name, found) => (check(found.length === 1, `${at}: ${found.length} of ${name}`), found[0]);

const lost = readFileSync(`${SITE}404.html`, 'utf8');
const LOST = one('404.html', 'title', all(lost, /<title>(.*?)<\/title>/g));
check(LOST === 'Page not found | Good Goblin', `404.html: its title is "${LOST}"`);
check(!lost.includes('rel="canonical"') && !lost.includes('og:url'), '404.html: it gives an address as its own');

const titles = new Map(), descriptions = new Map();
for (const { path, title, description, share, published } of pages) {
  const at = fileOf(path);
  let html;
  try {
    html = readFileSync(SITE + at, 'utf8');
  } catch {
    check(false, `${at}: not there`);
    continue;
  }

  // ---- the head
  const t = one(at, 'title', all(html, /<title>(.*?)<\/title>/g));
  const d = one(at, 'description', meta(html, 'description'));
  check(t !== LOST, `${at}: it has the title of the page not found`);
  check(!title || t === `${title} | Good Goblin`, `${at}: its title is "${t}"`);
  check(d === description, `${at}: its description is not the list's`);
  check(!titles.has(t), `${at}: the title of ${titles.get(t)}`);
  check(!descriptions.has(d), `${at}: the description of ${descriptions.get(d)}`);
  titles.set(t, at);
  descriptions.set(d, at);
  check(one(at, 'canonical', all(html, /<link rel="canonical" href="([^"]*)"\/>/g)) === ORIGIN + path, `${at}: its canonical is another address`);
  check(one(at, 'og:url', meta(html, 'og:url')) === ORIGIN + path, `${at}: its og:url is another address`);
  check(one(at, 'og:title', meta(html, 'og:title')) === (share?.title ?? t), `${at}: its og:title is not its own`);
  check(one(at, 'og:description', meta(html, 'og:description')) === (share?.description ?? d), `${at}: its og:description is not its own`);
  check(meta(html, 'robots').includes('noindex') === !published, `${at}: ${published ? 'kept out of search' : 'not kept out of search'}`);
  if (path === '/') {
    const graph = JSON.parse(html.match(/<script type="application\/ld\+json">(.*?)<\/script>/)?.[1] ?? '{}')['@graph'];
    check(graph?.some((g) => g.description === DESCRIPTION), `${at}: no structured data with its description`);
  }

  // ---- the body: one h1, and every word where it can be seen. React writes what comes late into hidden segments, which a
  // script then moves into place: none of the page may be in one. The router streams its own data scripts that way, after
  // the page, so there a segment may hold scripts and empty templates and nothing else
  const start = html.indexOf('<body>'), end = html.indexOf('<script>window.__reactRouterContext', start);
  check(start > 0 && end > start, `${at}: no telling the page from the router's scripts`);
  const page = html.slice(start, end), after = html.slice(end);
  check(page.includes('</footer>'), `${at}: its footer is not in the page itself`);
  for (const late of ['<div hidden id="S:', '<template id="B:', '$RC(']) check(!page.includes(late), `${at}: a hidden segment in the page (${late})`);
  const left = after.replace(/<script\b.*?<\/script>/gs, '').replace(/<!--.*?-->/g, '').replace(/<template id="B:\w+"><\/template>/g, '');
  check(/^(<div hidden id="S:\w+"><\/div>)*<\/body><\/html>$/.test(left), `${at}: more than scripts after the page (${left.slice(0, 80)})`);
  const body = page.replace(/<script\b.*?<\/script>/gs, '');
  check((body.match(/<h1[\s>]/g) ?? []).length === 1, `${at}: not one h1`);
  const words = plain(body.replace(/<[^>]+>/g, ' ')), tight = words.replaceAll(' ', '');
  for (const w of [...wordsOf(path), line]) if (w) check(tight.includes(w.replace(/\s+/g, '')), `${at}: it does not say "${w.slice(0, 60)}"`);
}

// ---- the guides' pictures: each has its size in shots.ts and its file in the build
for (const [slug, guide] of Object.entries(guides)) {
  for (const { shot } of [...guide.steps, ...guide.questions]) {
    if (!shot) continue;
    check(shots[slug]?.[shot.name], `${slug}: no size for its picture ${shot.name}`);
    check(existsSync(`${SITE}guides/${slug}/${shot.name}.webp`), `${slug}: its picture ${shot.name} is not there`);
  }
}

// ---- the files and the sitemap: these pages and no others
const same = (a, b) => JSON.stringify([...a].sort()) === JSON.stringify([...b].sort());
const files = globSync('**/*.html', { cwd: SITE }).map((f) => f.replaceAll('\\', '/'));
check(same(files, [...pages.map((p) => fileOf(p.path)), '404.html']), `the files are ${files.join(', ')}`);
const listed = all(readFileSync(`${SITE}sitemap.xml`, 'utf8'), /<loc>(.*?)<\/loc>/g);
check(same(listed, pages.filter((p) => p.published).map((p) => ORIGIN + p.path)), `the sitemap lists ${listed.join(', ')}`);

for (const w of wrong) console.error(w);
console.log(wrong.length ? `${wrong.length} wrong` : `${pages.length} pages, all as they should be`);
process.exit(wrong.length ? 1 : 0);
