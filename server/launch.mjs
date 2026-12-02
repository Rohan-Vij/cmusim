// `npm run server` entry: installs the server's own dependencies (ws) on first use, then runs it.
// Usage: node server/launch.mjs [server flags]   |   node server/launch.mjs --test [test files]
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
if (!existsSync(path.join(here, 'node_modules', 'ws'))) {
  console.log('[server] installing server dependencies (one time)...');
  const r = spawnSync('npm', ['install', '--no-audit', '--no-fund'], { cwd: here, stdio: 'inherit', shell: process.platform === 'win32' });
  if (r.status !== 0) process.exit(r.status ?? 1);
}
const args = process.argv.slice(2);
const test = args[0] === '--test';
const cmd = test
  ? ['--import', './test/register.mjs', '--test', '--test-concurrency=1', ...(args.length > 1 ? args.slice(1) : ['test/*.test.ts'])]
  : ['index.ts', ...args];
const r = spawnSync(process.execPath, cmd, { cwd: here, stdio: 'inherit' });
process.exit(r.status ?? 1);
