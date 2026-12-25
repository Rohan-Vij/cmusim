import fs from 'node:fs';
import path from 'node:path';
import { defineConfig, loadEnv, type Plugin } from 'vite';
// @ts-ignore plain ESM helper without type declarations (shared with node scripts)
import feedback from './scripts/vite-feedback.mjs';
// @ts-ignore plain ESM helper without type declarations
import glslMin from './scripts/vite-glsl-min.mjs';
// @ts-ignore plain ESM helper without type declarations
import heroPack from './scripts/vite-hero-pack.mjs';

// Vite defaults otherwise (root '.', public/ served as-is, module workers).
// feedback(): the dev/preview endpoint /__cmusim/feedback for the in-app feedback tool (src/feedback/),
// appending to <main checkout>/data/feedback/feedback.jsonl.
// heroPack(): build only, bakes the hero glbs into dist/assets/pack (src/heroes/packFormat.ts).
// glslMin(): build only, strips GLSL indentation and whole-line comments from shader template literals.
//
// Build environment (docs/DEPLOY.md): VITE_CMUSIM_ENV = production | dev | local, from the environment or from
// `--mode prod` / `--mode dev` (npm run build:prod / build:dev, what Workers Builds runs); default local.
//   production  multiplayer at wss://mp.cmusim.com; developer URL flags, the backquote debug view, the feedback tool,
//               ?server= and console.log/info/debug off (src/app/buildMode.ts); no source maps
//   dev         wss://mp-dev.cmusim.com; every tool on; a DEV badge; source maps; noindex
//   local       today's behaviour: no default server (?server= picks one), every tool on
// VITE_CMUSIM_SERVER, when set, replaces the default server of any of them ('' = single-player).
const SERVERS: Record<string, string> = { production: 'wss://mp.cmusim.com', dev: 'wss://mp-dev.cmusim.com', local: '' };
const MODES: Record<string, string> = { prod: 'production', dev: 'dev' };

function buildEnv(mode: string, env: Record<string, string | undefined>): 'production' | 'dev' | 'local' {
  const v = (env.VITE_CMUSIM_ENV || MODES[mode] || 'local').toLowerCase();
  if (v === 'production' || v === 'prod') return 'production';
  if (v === 'dev' || v === 'development' || v === 'preview') return 'dev';
  return 'local';
}

/**
 * dist/_headers for the dev site: production's rules plus `X-Robots-Tag: noindex` on every path, and a CSP that lets
 * ?server= reach any ws(s):// server, ws://localhost included (no upgrade-insecure-requests); production allows only
 * the two mp hosts. Build only.
 */
function devHeaders(cmEnv: string): Plugin {
  let outDir = 'dist';
  return {
    name: 'cmusim-dev-headers',
    apply: 'build',
    configResolved(c) { outDir = path.resolve(c.root, c.build.outDir); },
    closeBundle() {
      if (cmEnv !== 'dev') return;
      const f = path.join(outDir, '_headers');
      if (!fs.existsSync(f)) return;
      const text = fs.readFileSync(f, 'utf8')
        .replace(/connect-src /g, 'connect-src ws: wss: ')
        .replace(/; upgrade-insecure-requests/g, '')
        .replace(/^\/\*\r?\n/m, '/*\n  X-Robots-Tag: noindex\n');
      fs.writeFileSync(f, text);
    },
  };
}

export default defineConfig(({ mode }) => {
  const env: Record<string, string | undefined> = { ...loadEnv(mode, process.cwd(), 'VITE_'), ...process.env };
  const cmEnv = buildEnv(mode, env);
  const server = env.VITE_CMUSIM_SERVER ?? SERVERS[cmEnv];
  return {
    plugins: [feedback(), glslMin(), heroPack(), devHeaders(cmEnv)],
    define: {
      __CMUSIM_ENV__: JSON.stringify(cmEnv),
      __CMUSIM_SERVER__: JSON.stringify(server),
    },
    build: {
      // production: no maps at all ("hidden" ones would still be served to anyone who guesses the name); dev: full maps
      sourcemap: cmEnv === 'dev',
    },
  };
});
