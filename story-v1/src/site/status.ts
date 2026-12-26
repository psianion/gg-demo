import { useEffect, useState } from 'react';
import type { demos } from './content/links';

// Whether each live demo is up, as worker/index.ts last found it. Asked once, when the homepage's sections mount.
// Until there is an answer, and where there is none (the dev server has no Worker) or it is stale, nothing is known and
// no pill is drawn.

export interface ToolStatus {
  online: boolean;
  /** when it was last found up, in ms; null if it never was */
  lastOnline: number | null;
}
type Statuses = Partial<Record<keyof typeof demos, ToolStatus>>;

export function useStatus() {
  const [tools, setTools] = useState<Statuses>({});
  useEffect(() => {
    let live = true;
    fetch('/api/status')
      .then((r) => (r.ok ? r.json() : null))
      .then((a) => {
        // an answer the timer has not renewed for ten minutes is no longer known to be true
        if (live && a?.tools && Date.now() - a.checked < 600_000) setTools(a.tools);
      })
      .catch(() => {}); // not JSON, or no network
    return () => {
      live = false;
    };
  }, []);
  return tools;
}

const relative = new Intl.RelativeTimeFormat('en');

/** "3 hours ago": minutes under an hour, hours under two days, then days */
export function ago(at: number) {
  const minutes = Math.max(1, Math.floor((Date.now() - at) / 60_000));
  if (minutes < 60) return relative.format(-minutes, 'minute');
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return relative.format(-hours, 'hour');
  return relative.format(-Math.floor(hours / 24), 'day');
}
