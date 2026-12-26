import { useEffect } from 'react';
import { useLocation, type MetaDescriptor } from 'react-router';
import { DESCRIPTION, pages, type Page } from './content/pages';

// Each page's head, and the reveal of its blocks as they come into view.

const SITE = 'Good Goblin';
const ORIGIN = 'https://goodgobl.in';

export const NOT_FOUND = `Page not found | ${SITE}`;

interface Seo {
  title: string;
  description: string;
  share?: Page['share'];
  /** the page's own address; an address with nothing at it has none */
  path?: string;
  noindex?: boolean;
}

/** The head of a page, whole: a route's tags replace its parents', they do not add to them */
export function seo({ title, description, share = { title, description }, path, noindex }: Seo): MetaDescriptor[] {
  return [
    { title },
    { name: 'description', content: description },
    ...(noindex ? [{ name: 'robots', content: 'noindex' }] : []),
    ...(path ? [{ tagName: 'link' as const, rel: 'canonical', href: ORIGIN + path }] : []),
    { property: 'og:type', content: 'website' },
    { property: 'og:site_name', content: SITE },
    { property: 'og:title', content: share.title },
    { property: 'og:description', content: share.description },
    ...(path ? [{ property: 'og:url', content: ORIGIN + path }] : []),
    { property: 'og:image', content: `${ORIGIN}/og.jpg` },
    { property: 'og:image:width', content: '1200' },
    { property: 'og:image:height', content: '630' },
    { property: 'og:image:alt', content: 'The Good Goblin goblin at his campfire, with a signpost, a bench and a lantern.' },
    { name: 'twitter:card', content: 'summary_large_image' },
  ];
}

/** The head of the page at `path` (content/pages.ts), or of the page not found where there is none */
export function metaAt(path?: string): MetaDescriptor[] {
  const page = pages.find((p) => p.path === path);
  if (!page) return seo({ title: NOT_FOUND, description: DESCRIPTION, noindex: true });
  const title = page.title ? `${page.title} | ${SITE}` : `${SITE} | Free, open-source VTT tools for D&D`;
  return seo({ ...page, title, noindex: !page.published });
}

// Blocks marked data-reveal rise in once, as they enter the window (site.css); the children of each come in a
// beat apart. Under reduced motion the CSS leaves them where they are, so nothing here needs to run.
export function useReveal() {
  const { pathname } = useLocation();
  useEffect(() => {
    const els = document.querySelectorAll<HTMLElement>('[data-reveal]:not(.in)');
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      },
      { rootMargin: '0px 0px -6% 0px' },
    );
    els.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [pathname]);
}
