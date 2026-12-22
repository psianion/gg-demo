import { Link } from 'react-router';
import { ArrowRight } from '@phosphor-icons/react';
import { Arrow } from './ui';
import { useReveal } from './meta';
import { promise, tools, worksWith } from './content/home';
import { links } from './content/links';

// The homepage below the hero, type-led (the live maps' art can't be shown yet): the tools as an index,
// each name large on the left with its claims as ruled lines beside it; what they work with; and the
// promise, set large, which ends the page with the way into the Discord. Words: content/home.ts.

const two = (i: number) => String(i + 1).padStart(2, '0');

export default function HomeSections() {
  useReveal();

  return (
    <div className="home-sections">
      {/* the tools: one row each, the name on columns 1 to 5, the claims on 6 to 12 */}
      <section className="wrap hs" id="tools" aria-labelledby="hs-tools">
        <h2 id="hs-tools" className="hs-kicker" data-reveal>
          The tools
        </h2>
        {tools.map((t, i) => (
          <article key={t.name} className="tool" aria-labelledby={`tool-${t.docs}`} data-reveal>
            <div className="tool-id">
              <span className="tool-n tnum" aria-hidden="true">
                {two(i)}
              </span>
              <h3 id={`tool-${t.docs}`} className="tool-name">
                {t.name}
              </h3>
              <p className="tool-what">{t.what}</p>
              <Link to={t.to} className="link-arrow tool-go">
                <span>See {t.name}</span> <ArrowRight aria-hidden="true" />
              </Link>
            </div>
            <ul className="tool-claims">
              {t.claims.map((c) => (
                <li key={c.title}>
                  <h4>{c.title}</h4>
                  <p>{c.line}</p>
                </li>
              ))}
            </ul>
            {t.also && (
              <p className="tool-also">
                <b>Also at the table:</b> {t.also}
              </p>
            )}
          </article>
        ))}
      </section>

      {/* works with: three columns, each under a dark rule */}
      <section className="wrap hs" aria-labelledby="hs-with">
        <h2 id="hs-with" className="hs-kicker" data-reveal>
          Works with
        </h2>
        <ul className="with" data-reveal>
          {worksWith.map((w) => (
            <li key={w.title}>
              <h3>{w.title}</h3>
              <p>{w.line}</p>
            </li>
          ))}
        </ul>
      </section>

      {/* the promise: its three titles as one line, what each means under it, then the Discord */}
      <section className="wrap hs hs-promise" aria-labelledby="hs-promise">
        <h2 id="hs-promise" className="promise-line" data-reveal>
          {promise.map((p, i) => (
            <span key={p.title}>
              {i === promise.length - 1 ? <em>{p.title}</em> : p.title}{' '}
            </span>
          ))}
        </h2>
        <ol className="promise-points" data-reveal>
          {promise.map((p, i) => (
            <li key={p.title}>
              <span className="tool-n tnum" aria-hidden="true">
                {two(i)}
              </span>
              <h3>{p.title}</h3>
              <p>{p.line}</p>
            </li>
          ))}
        </ol>
        <div className="promise-go" data-reveal>
          <a className="btn btn-lg" href={links.discord.href}>
            Join the Discord <Arrow />
          </a>
        </div>
      </section>
    </div>
  );
}
