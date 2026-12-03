// Run flyctl with the given arguments, wherever it is installed: FLYCTL=<path>, then `flyctl` / `fly` on PATH,
// then the installer's default (~/.fly/bin/flyctl[.exe], or $FLYCTL_INSTALL/bin). Used by the npm scripts:
//   npm run deploy:server        node scripts/fly.mjs deploy --config fly.toml --ha=false       (cmusim-mp, wss://mp.cmusim.com)
//   npm run deploy:server:dev    node scripts/fly.mjs deploy --config fly.dev.toml --ha=false   (cmusim-mp-dev, wss://mp-dev.cmusim.com)
// (--ha=false: one machine per app, since the world lives on one volume)
//   node scripts/fly.mjs <any flyctl arguments>
// Run from the repository root (the Docker build context: Dockerfile + .dockerignore). Needs `flyctl auth login` once.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const win = process.platform === 'win32';
const exe = win ? '.exe' : '';

function onPath(name) {
  const r = spawnSync(win ? 'where' : 'which', [name], { encoding: 'utf8' });
  return r.status === 0 ? r.stdout.split(/\r?\n/).find(Boolean)?.trim() : null;
}

function findFlyctl() {
  if (process.env.FLYCTL && fs.existsSync(process.env.FLYCTL)) return process.env.FLYCTL;
  for (const n of ['flyctl', 'fly']) { const p = onPath(n); if (p) return p; }
  const homes = [process.env.FLYCTL_INSTALL, path.join(os.homedir(), '.fly')].filter(Boolean);
  for (const h of homes) for (const n of ['flyctl', 'fly']) {
    const p = path.join(h, 'bin', n + exe);
    if (fs.existsSync(p)) return p;
  }
  return null;
}

const fly = findFlyctl();
if (!fly) {
  console.error('flyctl not found: install it (https://fly.io/docs/flyctl/install/) or set FLYCTL=<path to flyctl>');
  process.exit(1);
}
const args = process.argv.slice(2);
console.log(`> ${fly} ${args.join(' ')}`);
const r = spawnSync(fly, args, { cwd: ROOT, stdio: 'inherit' });
process.exit(r.status ?? 1);
