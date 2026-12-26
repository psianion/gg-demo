import { ArrowUpRight } from '../ui/Drawn';
import { JoinDiscord } from './ui';
import { useReveal } from './meta';
import { promise, tools, worksWith, type Tool } from './content/home';
import { ago, useStatus, type ToolStatus } from './status';

// The homepage below the hero, type-led (the live maps' art can't be shown yet): the tools as an index,
// each name large on the left with its claims as ruled lines beside it, and the two with no claims sharing the
// last row; what they work with; and the promise, set large, which ends the page with the way into the
// Discord. Words: content/home.ts.

const two = (i: number) => String(i + 1).padStart(2, '0');

// a tool's live demo: a pill for up or down and, when it is down, when it was last up
function Status({ now }: { now?: ToolStatus }) {
  return (
    <div className="tool-status">
      {now && <span className={`tool-pill${now.online ? ' on' : ''}`}>{now.online ? 'Online' : 'Offline'}</span>}
      {now && !now.online && typeof now.lastOnline === 'number' && (
        <p>
          Last online{' '}
          <time
            dateTime={new Date(now.lastOnline).toISOString()}
            title={new Date(now.lastOnline).toLocaleString(undefined, { dateStyle: 'full', timeStyle: 'short' })}
          >
            {ago(now.lastOnline)}
          </time>
        </p>
      )}
    </div>
  );
}

// a tool's own column: its number, its name, what it is, whether its demo is up, and the way to it
function ToolStack({ tool: t, now }: { tool: Tool; now?: ToolStatus }) {
  return (
    <>
      <span className="tool-n tnum" aria-hidden="true">
        {two(tools.indexOf(t))}
      </span>
      <h3 id={`tool-${t.name}`} className="tool-name">
        {t.name}
      </h3>
      <p className="tool-what">{t.what}</p>
      {t.status && <Status now={now} />}
      <a className="link-arrow tool-go" href={t.go.href} target="_blank" rel="noopener noreferrer">
        <span>{t.go.label}</span> <ArrowUpRight />
      </a>
    </>
  );
}

export default function HomeSections() {
  useReveal();
  const status = useStatus();
  const now = (t: Tool) => t.status && status[t.status];

  return (
    <div className="home-sections">
      {/* the tools: one row each, the name on columns 1 to 5, the claims on 6 to 12; the two with no claims
          share a row on the same columns */}
      <section className="wrap hs" id="tools" aria-labelledby="hs-tools">
        <h2 id="hs-tools" className="hs-kicker" data-reveal>
          The tools
        </h2>
        {tools
          .filter((t) => t.claims.length > 0)
          .map((t) => (
            <article key={t.name} className="tool" aria-labelledby={`tool-${t.name}`} data-reveal>
              <div className="tool-id">
                <ToolStack tool={t} now={now(t)} />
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
        <div className="tool" data-reveal>
          {tools
            .filter((t) => t.claims.length === 0)
            .map((t) => (
              <article key={t.name} className="tool-id" aria-labelledby={`tool-${t.name}`}>
                <ToolStack tool={t} now={now(t)} />
              </article>
            ))}
        </div>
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
          <JoinDiscord className="btn btn-lg" />
        </div>
      </section>
    </div>
  );
}
