// The site's one piece of server code. On a timer (wrangler.jsonc) it asks each live demo whether it is up and keeps
// the answer; /api/status hands that to the homepage (src/site/status.ts).

// the same three as `demos` in src/site/content/links.ts
const TOOLS = {
  canvas: 'https://canvas.goodgobl.in',
  table: 'https://table.goodgobl.in',
  handouts: 'https://handouts.goodgobl.in',
};
type Tool = keyof typeof TOOLS;

interface Stored {
  checked: number;
  tools: Record<Tool, { online: boolean; lastOnline: number | null }>;
}

interface Env {
  STATUS: {
    get(key: string): Promise<string | null>;
    put(key: string, value: string): Promise<void>;
  };
}

// up means the JSON the game server sends through the tool: any other path on these hosts answers 200 with a page, and
// a tunnel with nothing behind it answers with an error page
async function isUp(host: string) {
  try {
    const r = await fetch(`${host}/api/health`, { signal: AbortSignal.timeout(8000) });
    if (r.status !== 200) return false;
    const body = (await r.json()) as { ok?: unknown } | null;
    return body?.ok === true;
  } catch {
    return false;
  }
}

export default {
  async scheduled(_event: unknown, env: Env) {
    const names = Object.keys(TOOLS) as Tool[];
    const up = await Promise.all(names.map((n) => isUp(TOOLS[n])));
    const was: Partial<Stored> = JSON.parse((await env.STATUS.get('status')) ?? '{}');
    const now = Date.now();
    const tools = Object.fromEntries(
      names.map((n, i) => [n, { online: up[i], lastOnline: up[i] ? now : (was.tools?.[n]?.lastOnline ?? null) }]),
    );
    await env.STATUS.put('status', JSON.stringify({ checked: now, tools }));
  },

  async fetch(request: Request, env: Env) {
    if (new URL(request.url).pathname !== '/api/status') return new Response('Not found', { status: 404 });
    return new Response((await env.STATUS.get('status')) ?? '{}', {
      headers: { 'content-type': 'application/json', 'cache-control': 'public, max-age=60' },
    });
  },
};
