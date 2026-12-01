// Run JS in the headless app and print its (JSON) result — for scripted tests (walking/collision,
// counts, benchmarks) without taking screenshots. Holds a render-lock slot like shot.mjs.
//
//   node scripts/probe.mjs "<query>" "<async js returning a value>" [--port 5173] [--timeout 600]
//   e.g. node scripts/probe.mjs "x=0&y=-60&heading=0" "return cmusim.player.local()"
// The js runs as the body of an async function after the app is ready; window.cmusim is the app API.
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const [query = '', body = 'return null'] = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
const port = opt('port', process.env.PORT ?? '5173');
const owner = process.env.RENDER_LOCK_OWNER || `probe:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);

await acquire(owner);
let browser, code = 0;
try {
  browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto(`http://localhost:${port}/?${query.replace(/^\?/, '')}`, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: Number(opt('timeout', '600')) * 1000 });
  await page.evaluate(() => window.cmusim.ready(3));
  const result = await page.evaluate(`(async () => { ${body} })()`);
  console.log(JSON.stringify(result, null, 1));
  if (errors.length) { console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  ')); }
} catch (e) {
  console.log(`probe failed: ${e.message}`);
  code = 1;
} finally {
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
process.exit(code);
