// THE MODELS AND THE ART ARE KEPT FOR GOOD. Browsers may keep everything under /models/ and /art/ for a year without asking
// again (public/_headers), so each file is asked for by an address that says what is in it: `?v=` and a hash of its contents,
// worked out at build time (vite.config.ts). A file that changes has another address. Every request for one goes through here,
// or, from a stylesheet, through the build.

declare const __VERSIONS__: Record<string, string>;
const VERSIONS = __VERSIONS__;

export const kept = (url: string) => (VERSIONS[url] ? `${url}?v=${VERSIONS[url]}` : url);
