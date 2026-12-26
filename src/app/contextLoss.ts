/**
 * The browser took the graphics context away (a driver reset, a phone short of memory). Much of the scene's data is let
 * go once it is on the GPU, so it cannot be uploaded again: say so and reload, where the player was. That happens when
 * the context comes back or after a few seconds, only while the tab is looked at, and at most once a minute
 * (sessionStorage stamp), so a device that keeps losing it is not caught in a loop. Tested by src/tests/contextLoss.test.mjs.
 */
const KEY = 'cmusim:context-reload', WAIT = 5000, APART = 60_000;

export interface Pose { x: number; y: number; heading: number; pitch: number; /** m above the ground, flying only */ alt?: number }

/** this page's URL with the start pose set (src/app/places.ts resolveStart) */
export function poseUrl(href: string, p: Pose | null): string {
  if (!p || ![p.x, p.y, p.heading, p.pitch, p.alt ?? 0].every(Number.isFinite)) return href;
  const u = new URL(href), q = u.searchParams;
  for (const k of ['place', 'alt', 'fly']) q.delete(k);
  q.set('x', p.x.toFixed(1)); q.set('y', p.y.toFixed(1));
  q.set('heading', (((p.heading % 360) + 360) % 360).toFixed(0)); q.set('pitch', p.pitch.toFixed(0));
  if (p.alt !== undefined) q.set('alt', Math.max(0, p.alt).toFixed(1));
  return u.href;
}

/** how long to wait (ms) before the reload: `back` = the context has been restored */
export const reloadDelay = (now: number, lost: number, last: number, back: boolean) => Math.max(0, back ? 0 : lost + WAIT - now, last ? last + APART - now : 0);

/** `pose`: where the player is, or null before they are in */
export function installContextLoss(canvas: HTMLCanvasElement, pose: () => Pose | null) {
  let lost = 0, back = false, timer = 0, note: HTMLElement | null = null, at: Pose | null = null;
  const stamp = () => { try { return Number(sessionStorage.getItem(KEY)) || 0; } catch { return lost; } }; // storage blocked: a minute from the loss
  const go = () => {
    if (document.hidden) return; // visibilitychange asks again
    const now = Date.now(), wait = reloadDelay(now, lost, stamp(), back);
    clearTimeout(timer);
    if (wait > 0) { timer = setTimeout(go, wait) as unknown as number; return; }
    try { sessionStorage.setItem(KEY, String(now)); } catch { /* storage blocked */ }
    location.replace(poseUrl(location.href, at));
  };
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault(); // it may come back
    if (lost) return;
    lost = Date.now();
    try { at = pose(); } catch { at = null; }
    note = document.createElement('div');
    note.id = 'context-lost';
    note.className = 'ui-panel ui-toast';
    note.setAttribute('role', 'alert');
    note.textContent = 'Graphics were reset. Reloading...';
    document.body.append(note);
    go();
  });
  canvas.addEventListener('webglcontextrestored', () => { if (lost) { back = true; go(); } });
  document.addEventListener('visibilitychange', () => { if (lost) go(); });
}
