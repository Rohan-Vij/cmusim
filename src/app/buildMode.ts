/**
 * Build environment (vite.config.ts defines the two constants; docs/DEPLOY.md): 'production' (cmusim.com),
 * 'dev' (dev.cmusim.com) or 'local' (npm run dev / npm run build). Imported first by src/main.ts, so in production
 * the developer URL flags are gone before any module reads location.search.
 */
declare const __CMUSIM_ENV__: string | undefined;
declare const __CMUSIM_SERVER__: string | undefined;

export type BuildEnv = 'production' | 'dev' | 'local';
export const BUILD_ENV = (typeof __CMUSIM_ENV__ === 'string' ? __CMUSIM_ENV__ : 'local') as BuildEnv;
/** developer tools: the feedback tool (G / L), the backquote debug view, ?bench ?stress ?debug ?cinematic ?train, ?server= */
export const DEV_TOOLS = BUILD_ENV !== 'production';
/** the multiplayer server built in for this environment ('' = none; ?server= picks one when DEV_TOOLS) */
export const DEFAULT_SERVER = typeof __CMUSIM_SERVER__ === 'string' ? __CMUSIM_SERVER__ : '';

/** URL flags only developers use; production drops them (?perf, the read-only frame overlay, stays) */
const DEV_FLAGS = ['bench', 'benchlen', 'stress', 'stressshare', 'crowd', 'crowddraw', 'debug', 'cinematic', 'server', 'warm', 'raceline',
  'train', 'trainat', 'trainspeed', 'trainview', 'slowframes', 'autostep'];

if (!DEV_TOOLS) {
  const p = new URLSearchParams(location.search);
  if (DEV_FLAGS.some((k) => p.has(k))) {
    for (const k of DEV_FLAGS) p.delete(k);
    const q = p.toString();
    history.replaceState(history.state, '', `${location.pathname}${q ? `?${q}` : ''}${location.hash}`);
  }
  // verbose logs stay out of players' consoles; warnings and errors remain
  console.log = console.info = console.debug = () => {};
}

// dev.cmusim.com: a small corner badge (src/style.css #env-badge) so nobody mistakes it for the real site
if (BUILD_ENV === 'dev') {
  const b = document.createElement('div');
  b.id = 'env-badge';
  b.className = 'ui-panel';
  b.textContent = 'DEV';
  b.title = `development build | multiplayer: ${DEFAULT_SERVER || 'none'}`;
  document.body.append(b);
  document.body.classList.add('env-dev');
}
