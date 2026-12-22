import Sample from '../Sample';
import { usePageMeta, useReveal } from '../meta';
import { LEGAL_UPDATED, legalLead, legalSections } from '../content/legal';

// /legal: the short legal page, laid out like About (a lead, then each section with its heading on the left and
// its text on the right). Words from content/legal.ts.

export default function Legal() {
  usePageMeta('Legal', 'Free, open source, and not for sale. The licenses, credits and privacy for Good Goblin.');
  useReveal();
  return (
    <div className="wrap page-inner">
      <header className="page-head">
        <h1>Legal</h1>
        <p className="legal-updated">Last updated {LEGAL_UPDATED}</p>
      </header>
      <p className="about-lead">{legalLead}</p>
      <div className="about-sections">
        {legalSections.map((s) => (
          <section key={s.id} className="grid about-row" aria-labelledby={`lg-${s.id}`} data-reveal>
            <h2 id={`lg-${s.id}`}>{s.heading}</h2>
            <div>
              {s.paragraphs.map((t, n) => (
                <p key={t}>
                  {t}
                  {n === s.paragraphs.length - 1 && <Sample on={s.sample} />}
                </p>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
