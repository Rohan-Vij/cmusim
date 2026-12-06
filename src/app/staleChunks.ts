/**
 * After a deploy: a tab opened on the previous build still asks for that build's chunks (assets/net-<hash>.js ...),
 * which the new deploy removed, so a lazy import fails ("Failed to fetch dynamically imported module"). Vite reports
 * that as `vite:preloadError`; the page then reloads once and gets the new build. A second failure within a minute is
 * a chunk that is really missing: no reload then (sessionStorage stamp), the error goes through as before.
 * Imported by src/main.ts right after the build mode; does nothing under `npm run dev`.
 */
const KEY = 'cmusim:stale-reload';

if (import.meta.env.PROD) {
  window.addEventListener('vite:preloadError', () => {
    let last = 0;
    try { last = Number(sessionStorage.getItem(KEY)) || 0; } catch { /* storage blocked */ }
    if (Date.now() - last < 60_000) return;
    try { sessionStorage.setItem(KEY, String(Date.now())); } catch { return; } // no stamp, no loop guard: don't reload
    console.warn('a chunk of this build is gone (a new build was deployed): reloading');
    location.reload();
  });
}

export {};
