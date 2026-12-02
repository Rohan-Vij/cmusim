// Plan-view check that the course lies on the real streets: the pipeline's roads and building footprints
// (public/data/streets.json, buildings.json) with data/race/course.json drawn over them (sections coloured, gates,
// start / finish, the Chute), plus the AOI and terrain bounds from meta.json.
//
//   node data/race/overlay.mjs <out.png|out.svg> [--scale 1.2]
// A .png is rasterized in headless Chromium and holds a render-lock slot (scripts/render-lock.mjs) while it does.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const args = process.argv.slice(2);
const out = args.find((a) => !a.startsWith('--')) ?? 'course-overlay.png';
const scale = Number(args[args.indexOf('--scale') + 1]) || 1.2;
const json = (p) => JSON.parse(readFileSync(root + p, 'utf8'));
const course = json('data/race/course.json');
const streets = json('public/data/streets.json');
const { buildings } = json('public/data/buildings.json');
const meta = json('public/data/meta.json');

const pad = 40;
const xs = course.points.map((p) => p[0]), ys = course.points.map((p) => p[1]);
const x0 = Math.min(...xs) - pad - 60, x1 = Math.max(...xs) + pad + 60, y0 = Math.min(...ys) - pad - 40, y1 = Math.max(...ys) + pad + 70;
const W = Math.round((x1 - x0) * scale), H = Math.round((y1 - y0) * scale);
const X = (x) => ((x - x0) * scale).toFixed(1), Y = (y) => ((y1 - y) * scale).toFixed(1);
const path = (pts) => pts.map((p, i) => `${i ? 'L' : 'M'}${X(p[0])},${Y(p[1])}`).join('');
const inView = (pts) => pts.some(([x, y]) => x > x0 - 50 && x < x1 + 50 && y > y0 - 50 && y < y1 + 50);
const sAt = (s) => course.points[Math.min(course.points.length - 1, Math.max(0, Math.round(s / course.step)))];
const slice = (a, b) => course.points.slice(Math.round(a / course.step), Math.round(b / course.step) + 1);
const tangent = (s) => { const a = sAt(s - 2), b = sAt(s + 2); const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };

const parts = [];
parts.push(`<rect width="${W}" height="${H}" fill="#eef0ea"/>`);
// terrain + AOI bounds
const t = meta.terrain, aoi = meta.aoi;
const tb = [t.x0, t.y0, t.x0 + (t.nx - 1) * t.cell, t.y0 + (t.ny - 1) * t.cell];
parts.push(`<rect x="${X(tb[0])}" y="${Y(tb[3])}" width="${((tb[2] - tb[0]) * scale).toFixed(1)}" height="${((tb[3] - tb[1]) * scale).toFixed(1)}" fill="#e3e8dc" stroke="#9aa88c" stroke-dasharray="6 4"/>`);
const ax = [aoi.center[0] - aoi.half[0], aoi.center[1] - aoi.half[1], aoi.center[0] + aoi.half[0], aoi.center[1] + aoi.half[1]];
parts.push(`<rect x="${X(ax[0])}" y="${Y(ax[3])}" width="${((ax[2] - ax[0]) * scale).toFixed(1)}" height="${((ax[3] - ax[1]) * scale).toFixed(1)}" fill="none" stroke="#6b7a5c" stroke-width="1.5"/>`);
// the old AOI south edge, for reference
parts.push(`<line x1="${X(ax[0])}" x2="${X(ax[2])}" y1="${Y(-560)}" y2="${Y(-560)}" stroke="#b07a2a" stroke-dasharray="3 5"/><text x="${X(ax[0]) * 1 + 6}" y="${Y(-560) * 1 - 4}" font-size="11" fill="#b07a2a">old AOI south edge (y -560)</text>`);
// roads (pipeline widths) and buildings
for (const r of streets.roads) {
  if (!inView(r.path)) continue;
  parts.push(`<path d="${path(r.path)}" fill="none" stroke="#b9b6ad" stroke-width="${(r.width * scale).toFixed(1)}" stroke-linecap="round" stroke-linejoin="round"/>`);
}
for (const r of streets.roads) {
  if (!inView(r.path)) continue;
  parts.push(`<path d="${path(r.path)}" fill="none" stroke="#fff" stroke-width="0.8" stroke-dasharray="4 4"/>`);
}
for (const b of buildings) for (const part of b.parts ?? []) {
  const o = part.outer;
  if (!o || !inView(o)) continue;
  parts.push(`<path d="${path(o)}Z" fill="${b.model ? '#9c8f80' : '#c4bcb0'}" stroke="#857a6c" stroke-width="0.6"/>`);
}
// course sections
const colours = { hill1: '#c41230', hill2: '#e0603a', freeroll: '#2a6fdb', hill3: '#8a3fc2', hill4: '#6a2aa0', hill5: '#4b1a7a', chute: '#00a37a' };
for (const sec of course.sections) {
  if (sec.id === 'chute') continue;
  parts.push(`<path d="${path(slice(sec.from, sec.to))}" fill="none" stroke="${colours[sec.id] ?? '#333'}" stroke-width="3.2" stroke-linecap="round" opacity="0.9"/>`);
}
const ch = course.sections.find((s) => s.id === 'chute');
if (ch) parts.push(`<path d="${path(slice(ch.from, ch.to))}" fill="none" stroke="${colours.chute}" stroke-width="7" stroke-linecap="round" opacity="0.35"/>`);
// gates
for (const g of course.checkpoints) {
  const p = sAt(g.s), [tx, ty] = tangent(g.s), w = course.width[Math.round(g.s / course.step)] / 2 + 3;
  const a = [p[0] - ty * w, p[1] + tx * w], b = [p[0] + ty * w, p[1] - tx * w];
  const big = g.id === 'start' || g.id === 'finish';
  parts.push(`<line x1="${X(a[0])}" y1="${Y(a[1])}" x2="${X(b[0])}" y2="${Y(b[1])}" stroke="${big ? '#000' : '#222'}" stroke-width="${big ? 3 : 1.5}"/>`);
  const lx = p[0] + ty * (w + 4), ly = p[1] - tx * (w + 4);
  parts.push(`<text x="${X(lx)}" y="${Y(ly)}" font-size="${big ? 14 : 11}" font-weight="${big ? 700 : 500}" fill="#111" stroke="#fff" stroke-width="3" paint-order="stroke">${g.name}</text>`);
}
// legend
const legend = [['Hill 1', colours.hill1], ['Hill 2', colours.hill2], ['Freeroll', colours.freeroll], ['The Chute', colours.chute], ['Hill 3', colours.hill3], ['Hill 4', colours.hill4], ['Hill 5', colours.hill5]];
parts.push(`<rect x="10" y="10" width="250" height="${48 + legend.length * 17}" rx="6" fill="#fff" opacity="0.92"/>`);
parts.push(`<text x="20" y="31" font-size="14" font-weight="700">Sweepstakes course on the pipeline streets</text>`);
parts.push(`<text x="20" y="47" font-size="11" fill="#555">${course.length} m | OSM ways ${course.osmWays.length} | 1 px = ${(1 / scale).toFixed(2)} m</text>`);
legend.forEach(([n, c], i) => parts.push(`<rect x="20" y="${56 + i * 17}" width="26" height="6" fill="${c}"/><text x="54" y="${63 + i * 17}" font-size="11">${n}</text>`));
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="Segoe UI, system-ui, sans-serif">${parts.join('')}</svg>`;

if (out.endsWith('.svg')) {
  writeFileSync(out, svg);
  console.log(`wrote ${out} (${W}x${H})`);
} else {
  const { chromium } = await import('playwright');
  const { acquire, release } = await import(new URL('../../scripts/render-lock.mjs', import.meta.url).href);
  const owner = process.env.RENDER_LOCK_OWNER || `race-overlay:${process.pid}`;
  await acquire(owner);
  let browser;
  try {
    browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    await page.setContent(`<body style="margin:0">${svg}</body>`);
    await page.screenshot({ path: out });
    console.log(`wrote ${out} (${W}x${H})`);
  } finally {
    await browser?.close().catch(() => {});
    if (!process.env.RENDER_LOCK_OWNER) release(owner);
  }
}
