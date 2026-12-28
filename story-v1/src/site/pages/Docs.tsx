import { useRef } from 'react';
import { Link, NavLink, useLocation, useParams, type MetaArgs } from 'react-router';
import { ArrowLeft, ArrowRight, CaretDown } from '../../ui/Drawn';
import Sample from '../Sample';
import NotFound from './NotFound';
import { metaAt, useReveal } from '../meta';
import { Arrow, Mount, useMarker } from '../ui';
import { docGroups, docPages, docsIntro } from '../content/docs';
import { guides, type Guide, type Shot } from '../content/guides';
import { links } from '../content/links';
import { ORIGIN } from '../content/pages';
import { shots } from '../content/shots';

// /docs: the guide groups; /docs/:slug: one article. Both sit beside the tree, which is a sidebar on
// a wide window and a collapsible list on a phone.

// the marker on the tree's left edge slides to the current guide
function Tree() {
  const { pathname } = useLocation();
  const box = useRef<HTMLDivElement>(null);
  useMarker(box, 'a[aria-current="page"]', pathname);
  return (
    <div className="docs-tree-box" ref={box}>
      <span className="tree-marker" aria-hidden="true" />
      <ul className="docs-tree">
        {docGroups.map((g) => (
          <li key={g.id}>
            <p className="label">{g.title}</p>
            <ul>
              {g.pages.map((p) => (
                <li key={p.slug}>
                  <NavLink to={`/docs/${p.slug}`}>{p.title}</NavLink>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Landing() {
  return (
    <>
      <header className="page-head">
        <h1>Guides</h1>
        {docGroups.length > 0 ? (
          <p className="lede">
            {docsIntro.text} <Sample on={docsIntro.sample} />
          </p>
        ) : (
          <p className="lede">
            There are no guides yet. Until they are written, ask us on{' '}
            <a href={links.discord.href} className="ul" target="_blank" rel="noopener noreferrer">
              Discord
            </a>
            .
          </p>
        )}
      </header>
      <ul className="docs-groups" data-reveal>
        {docGroups.map((g) => (
          <li key={g.id} id={g.id} className="docs-group" aria-labelledby={`dg-${g.id}`}>
            <Mount>
              <h2 id={`dg-${g.id}`}>{g.title}</h2>
              <p>
                {g.line} <Sample on={g.sample} />
              </p>
              <ul>
                {g.pages.map((p) => (
                  <li key={p.slug}>
                    <Link to={`/docs/${p.slug}`}>
                      {p.title} <ArrowRight />
                    </Link>
                  </li>
                ))}
              </ul>
            </Mount>
          </li>
        ))}
      </ul>
    </>
  );
}

const sizes: Record<string, Record<string, { w: number; h: number; ring?: { x: number; y: number; w: number; h: number } }>> = shots;
const two = (i: number) => String(i + 1).padStart(2, '0');
const pct = (n: number) => `${n * 100}%`;
const shotAt = (slug: string, shot: Shot) => `/guides/${slug}/${shot.name}.webp`;

/** a step's or a question's own address on the page: its first six words */
const idOf = (words: string) => words.toLowerCase().split(/[^a-z]+/).filter(Boolean).slice(0, 6).join('-');

// a picture of the app at its own size, never larger, with a ring round the control to press. The ring is placed
// in parts of the picture, so it stays on its control when a phone shows the picture smaller
function Picture({ slug, shot, first }: { slug: string; shot: Shot; first?: boolean }) {
  const { w, h, ring } = sizes[slug][shot.name];
  return (
    <Mount className="shot">
      <img src={shotAt(slug, shot)} alt={shot.alt} width={w} height={h} style={{ width: w }} decoding="async" loading={first ? undefined : 'lazy'} />
      {ring && <span className="shot-ring" aria-hidden="true" style={{ left: pct(ring.x), top: pct(ring.y), width: pct(ring.w), height: pct(ring.h) }} />}
    </Mount>
  );
}

// a guide in steps: what you need, the steps with their pictures, then short questions
function Steps({ slug, guide, app }: { slug: string; guide: Guide; app: string }) {
  const first = guide.steps.find((s) => s.shot);
  return (
    <div className="prose guide">
      {guide.need && (
        <p className="guide-need">
          <span className="label">You need</span> {guide.need}
        </p>
      )}
      <ol className="guide-steps">
        {guide.steps.map((s, n) => (
          <li key={s.title} id={idOf(s.title)}>
            <p className="guide-n">
              <span className="tnum" aria-hidden="true">
                {two(n)}
              </span>
              {s.optional && <span className="label">Optional</span>}
            </p>
            <h2>{s.title}</h2>
            <p>{s.text}</p>
            {s.note && <p className="guide-note">{s.note}</p>}
            {s.shot && <Picture slug={slug} shot={s.shot} first={s === first} />}
          </li>
        ))}
      </ol>
      <section className="guide-questions">
        <h2>Questions</h2>
        {guide.questions.map((q) => (
          <div key={q.q}>
            <h3 id={idOf(q.q)}>{q.q}</h3>
            <p>{q.a}</p>
            {q.see && (
              <p>
                <Link to={`/docs/${q.see}`}>See {docPages.find((p) => p.slug === q.see)?.title}</Link>
              </p>
            )}
            {q.shot && <Picture slug={slug} shot={q.shot} />}
          </div>
        ))}
      </section>
      <p className="guide-checked">
        Checked against {app} on{' '}
        <time dateTime={guide.checked}>{new Date(guide.checked).toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' })}</time>.
      </p>
    </div>
  );
}

function Article({ slug }: { slug: string }) {
  const i = docPages.findIndex((p) => p.slug === slug);
  const page = docPages[i];
  const prev = docPages[i - 1];
  const next = docPages[i + 1];
  const guide = guides[slug];
  return (
    <article>
      <header className="page-head">
        <Link className="crumb" to={`/docs#${page.group.id}`}>
          <ArrowLeft /> {page.group.title}
        </Link>
        <h1>{page.title}</h1>
        <p className="lede">{guide.answer}</p>
      </header>
      <Steps slug={slug} guide={guide} app={page.group.id === 'map-editor' ? 'Canvas' : 'the Table'} />
      <nav className="docs-pager" aria-label="Previous and next guide">
        {prev && (
          <Link to={`/docs/${prev.slug}`} rel="prev">
            <Mount>
              <span>
                <ArrowLeft /> Previous
              </span>
              {prev.title}
            </Mount>
          </Link>
        )}
        {next && (
          <Link to={`/docs/${next.slug}`} rel="next">
            <Mount>
              <span>
                Next <ArrowRight />
              </span>
              {next.title}
            </Mount>
          </Link>
        )}
      </nav>
    </article>
  );
}

// what a guide in steps says to machine readers: where it is, its steps and its questions
function graphOf(slug: string, guide: Guide) {
  const page = docPages.find((p) => p.slug === slug)!;
  const url = `${ORIGIN}/docs/${slug}`;
  const trail = [
    { name: 'Guides', item: `${ORIGIN}/docs` },
    { name: page.group.title, item: `${ORIGIN}/docs#${page.group.id}` },
    { name: page.title, item: url },
  ];
  return {
    '@context': 'https://schema.org',
    '@graph': [
      { '@type': 'BreadcrumbList', itemListElement: trail.map((t, n) => ({ '@type': 'ListItem', position: n + 1, ...t })) },
      {
        '@type': 'HowTo',
        name: page.title,
        description: page.summary,
        dateModified: guide.checked,
        step: guide.steps.map((s) => ({
          '@type': 'HowToStep',
          name: s.title,
          text: s.text,
          url: `${url}#${idOf(s.title)}`,
          ...(s.shot && { image: ORIGIN + shotAt(slug, s.shot) }),
        })),
      },
      {
        '@type': 'FAQPage',
        mainEntity: guide.questions.map((q) => ({ '@type': 'Question', name: q.q, acceptedAnswer: { '@type': 'Answer', text: q.a } })),
      },
    ],
  };
}

export const meta = ({ params }: MetaArgs) => {
  const tags = metaAt(params.slug ? `/docs/${params.slug}` : '/docs');
  const guide = params.slug ? guides[params.slug] : undefined;
  return guide ? [...tags, { 'script:ld+json': graphOf(params.slug!, guide) }] : tags;
};

export default function Docs() {
  const { slug } = useParams();
  const { pathname } = useLocation();
  useReveal();
  if (slug && !docPages.some((p) => p.slug === slug)) return <NotFound />;
  return (
    <div className="wrap grid page-inner docs">
      {docPages.length > 0 && (
        <>
          <nav className="docs-side" aria-label="Guides">
            <Tree />
          </nav>
          <div className="mount docs-fold-mount">
            <details className="mount-core docs-fold" key={pathname}>
              <summary>
                All guides <Arrow icon={<CaretDown />} />
              </summary>
              <nav aria-label="Guides">
                <Tree />
              </nav>
            </details>
          </div>
        </>
      )}
      <div className="docs-body">{slug ? <Article slug={slug} /> : <Landing />}</div>
    </div>
  );
}
