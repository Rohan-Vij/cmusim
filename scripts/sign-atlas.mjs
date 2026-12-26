// Does every sign's text fit the sign-text atlas (src/render/text.ts)? Draws all landscape signs and the signs of every
// hero building with the app's own code in headless Chrome (canvas only, no GPU) and fails when one is left out.
//
//   npm run check:signs                      three orders of arrival; exit 1 and a list when a sign is not drawn
//   node scripts/sign-atlas.mjs --json f     also write every request (lines, size, style) to f
//   --exclusive                              wait in the GPU line of the render lock (plain slots starve when it is long)
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { build } from 'vite';
import { acquire, release } from './render-lock.mjs';
import glslMin from './vite-glsl-min.mjs';
import heroPack from './vite-hero-pack.mjs';

const root = fileURLToPath(new URL('..', import.meta.url)), args = process.argv.slice(2);
const json = args.includes('--json') ? args[args.indexOf('--json') + 1] : null;
const out = fs.mkdtempSync(path.join(os.tmpdir(), 'cmusim-signs-')), owner = `sign-atlas:${process.pid}`;
let browser = null, failed = 0;
try {
  await build({
    root, configFile: false, logLevel: 'warn', publicDir: false, plugins: [glslMin(), heroPack()],
    build: { outDir: out, emptyOutDir: true, minify: false, rolldownOptions: { input: path.join(root, 'scripts/sign-atlas.page.ts'), output: { entryFileNames: 'page.js' } } },
  });
  const type = { '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
  const server = http.createServer((rq, rs) => {
    const p = decodeURIComponent(new URL(rq.url, 'http://x').pathname);
    if (p === '/') return rs.writeHead(200, { 'content-type': 'text/html' }).end('<!doctype html><script type="module" src="/page.js"></script>');
    const file = [path.join(out, p), path.join(root, 'public', p)].find((f) => fs.existsSync(f));
    if (!file) return rs.writeHead(404).end();
    rs.writeHead(200, { 'content-type': type[path.extname(file)] ?? 'application/octet-stream' });
    fs.createReadStream(file).pipe(rs);
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  await acquire(owner, { exclusive: args.includes('--exclusive') });
  browser = await chromium.launch({ headless: true, args: ['--disable-gpu'] });
  for (const order of [0, 7, 4242]) {
    const page = await browser.newPage();
    page.on('pageerror', (e) => { failed++; console.error(String(e)); });
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.waitForFunction(() => window.signAtlas);
    const { info, list, missing } = await page.evaluate((o) => window.signAtlas(o), order);
    const wording = (r) => r.args[0].join('').trim();
    const lost = list.filter((r) => !r.drawn && wording(r));
    console.log(`order ${order}: ${list.length} faces, ${info.atlasFaces} cells, rows used ${info.atlasRows} of ${info.atlasSize}, fill ${info.fill}, ${lost.length} not drawn`);
    for (const r of lost) console.log(`  not drawn: "${r.args[0].join(' / ')}" (${r.hero ?? 'landscape'})`);
    if (missing.length) console.log(`  no pack entry: ${missing.join(', ')}`);
    failed += lost.length + missing.length;
    if (json && !order) fs.writeFileSync(json, JSON.stringify(list));
    await page.close();
  }
  server.close();
} finally {
  await browser?.close();
  release(owner);
  fs.rmSync(out, { recursive: true, force: true });
}
process.exit(failed ? 1 : 0);
