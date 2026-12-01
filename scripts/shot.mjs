// Headless screenshot of the running app (no need to drive the user's Chrome).
//
//   node scripts/shot.mjs "<query>" <out.png> [--port 5173] [--size 960x540] [--frames 20] [--eval "<js>"]
//
//   <query>  URL query for the app, e.g. "x=25&y=-50&heading=0&pitch=-5&alt=0&nohud&weather=rain&time=18:30"
//   --eval   JS run in the page after load (window.cmusim is the app API), before the final frames
//   --frames frames to render before capturing (lets particles/fades settle)
// Holds the machine-wide render lock (scripts/render-lock.mjs) while rendering, so concurrent
// agents' screenshots run one after another instead of all at once.
// Prints console errors from the page. Exit code 1 if the app reported an error.
import { chromium } from 'playwright';
import { acquire, release } from './render-lock.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : def;
};
const [query = '', out = 'shot.png'] = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
const port = opt('port', process.env.PORT ?? '5173');
const [w, h] = opt('size', '960x540').split('x').map(Number);
const frames = Number(opt('frames', '20'));
const evalJs = opt('eval', null);
// Reuse an outer lock (e.g. an agent holding it across rebuild + several shots): RENDER_LOCK_OWNER=<label>
const owner = process.env.RENDER_LOCK_OWNER || `shot:${process.pid}`;
const outer = Boolean(process.env.RENDER_LOCK_OWNER);

await acquire(owner);
let browser;
let failed = false;
try {
  browser = await chromium.launch({
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  const url = `http://localhost:${port}/?${query.replace(/^\?/, '')}`;
  await page.goto(url, { waitUntil: 'load', timeout: 300000 });
  await page.waitForFunction(() => window.cmusim?.ready, null, { timeout: 600000 });
  await page.evaluate(() => { const o = document.getElementById('overlay'); if (o) o.hidden = true; });
  if (evalJs) await page.evaluate(evalJs);
  await page.evaluate((n) => window.cmusim.ready(n), frames);
  await page.screenshot({ path: out, timeout: 600000 });
  const status = await page.evaluate(() => document.getElementById('status')?.textContent ?? '');
  console.log(`saved ${out} (${w}x${h}) from ${url}`);
  if (errors.length) console.log('page errors:\n  ' + errors.slice(0, 10).join('\n  '));
  if (status.startsWith('Error')) { console.log(status); failed = true; }
} finally {
  await browser?.close().catch(() => {});
  if (!outer) release(owner);
}
if (failed) process.exit(1);
