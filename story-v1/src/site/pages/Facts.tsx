import { Link } from 'react-router';
import { metaAt, useReveal } from '../meta';
import { factSections, factsLead } from '../content/facts';
import { ORIGIN } from '../content/pages';

// /facts: the fact sheet, laid out like About and Legal (a lead, then each section with its heading on the left and
// its text on the right). Words from content/facts.ts, which /llms.txt is written from too.

export const meta = () => metaAt('/facts');

/** a line of the sheet with its **bold**, its `code` and any [link](address) to a page of the site drawn */
const drawn = (text: string) =>
  text.split(/(\*\*.+?\*\*|`.+?`|\[[^\]]+\]\(https:\/\/goodgobl\.in\/[^)\s]*\))/).map((part, i) => {
    if (part.startsWith('**')) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (part.startsWith('`')) return <code key={i}>{part.slice(1, -1)}</code>;
    const link = /^\[([^\]]+)\]\((.+)\)$/.exec(part);
    if (link) {
      return (
        <Link key={i} to={link[2]!.slice(ORIGIN.length)}>
          {link[1]}
        </Link>
      );
    }
    return part;
  });

export default function Facts() {
  useReveal();
  return (
    <div className="wrap page-inner">
      <header className="page-head">
        <h1>Good Goblin at a glance</h1>
      </header>
      <p className="about-lead">{factsLead}</p>
      <div className="about-sections">
        {factSections.map((s) => (
          <section key={s.id} className="grid about-row" aria-labelledby={`ft-${s.id}`} data-reveal>
            <h2 id={`ft-${s.id}`}>{s.heading}</h2>
            <div>
              {typeof s.body === 'string' ? (
                <p>{drawn(s.body)}</p>
              ) : (
                <ul className="about-points">
                  {s.body.map((t) => (
                    <li key={t}>{drawn(t)}</li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
