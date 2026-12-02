// Assemble a cut from frames that are already rendered, without rendering anything: an edit list of frame ranges
// from any frame folders (earlier captures of other cuts, the frame cache) is laid end to end into one numbered
// sequence (hard links where the file system allows, copies otherwise), which encode.mjs then encodes.
//
//   node scripts/cinematic/assemble.mjs <edit.json> [--out <dir>] [--encode -- <encode.mjs options>]
//
// edit.json:
//   { "fps": 30, "width": 1920, "height": 1080, "cut": "launch30",
//     "sources": { "v3": "../.cmusim-wt/launch30-v3/scripts/cinematic/out/launch30", … },
//     "entries": [ { "shot": "title-open", "src": "v3", "from": 0, "count": 77 }, … ] }
// `from` is the first frame index in the source folder (frame_NNNNN.jpg|png), `count` the number of frames. Every
// frame must exist (nothing is invented); the result's capture.json lists where each entry came from.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const dash = argv.indexOf('--');
const args = dash >= 0 ? argv.slice(0, dash) : argv;
const encArgs = dash >= 0 ? argv.slice(dash + 1) : [];
const opt = (n, d) => { const i = args.indexOf(`--${n}`); return i >= 0 && i + 1 < args.length ? args[i + 1] : d; };
const editFile = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--out');
if (!editFile) { console.log('usage: node scripts/cinematic/assemble.mjs <edit.json> [--out <dir>] [--encode -- <encode options>]'); process.exit(2); }
const edit = JSON.parse(fs.readFileSync(editFile, 'utf8'));
const base = path.dirname(path.resolve(editFile));
const out = path.resolve(opt('out', path.join(here, 'out', `${edit.cut ?? 'assembled'}-assembled`)));
fs.mkdirSync(out, { recursive: true });
for (const f of fs.readdirSync(out)) if (/^frame_\d{5}\.(jpg|png)$/.test(f)) fs.rmSync(path.join(out, f));

const findFrame = (dir, i) => {
  for (const ext of ['jpg', 'png']) {
    const p = path.join(dir, `frame_${String(i).padStart(5, '0')}.${ext}`);
    if (fs.existsSync(p)) return p;
  }
  return null;
};
let n = 0, ext = null;
const shots = [];
for (const e of edit.entries) {
  const dir = path.resolve(base, edit.sources[e.src] ?? e.src);
  const start = n;
  for (let k = 0; k < e.count; k++) {
    const src = findFrame(dir, e.from + k);
    if (!src) { console.log(`missing: ${e.shot} needs frame ${e.from + k} of ${dir}`); process.exit(1); }
    const x = path.extname(src).slice(1);
    if (ext && x !== ext) { console.log(`mixed frame types (${ext} / ${x}): convert first`); process.exit(1); }
    ext = x;
    const dst = path.join(out, `frame_${String(n).padStart(5, '0')}.${x}`);
    try { fs.linkSync(src, dst); } catch { fs.copyFileSync(src, dst); }
    n++;
  }
  shots.push({ id: e.shot, start: start / edit.fps, dur: e.count / edit.fps, from: e.src, frames: [e.from, e.from + e.count - 1], placeholder: null });
  console.log(`  ${(start / edit.fps).toFixed(3)}-${(n / edit.fps).toFixed(3)} s  ${e.shot.padEnd(18)} ${e.src} frames ${e.from}-${e.from + e.count - 1}`);
}
fs.writeFileSync(path.join(out, 'capture.json'), JSON.stringify({
  cut: edit.cut ?? 'assembled', frames: n, fps: edit.fps, width: edit.width ?? 1920, height: edit.height ?? 1080,
  duration: n / edit.fps, assembled: true, sources: edit.sources, shots, at: new Date().toISOString(),
}, null, 1));
console.log(`${n} frames (${(n / edit.fps).toFixed(3)} s) → ${out}`);
if (args.includes('--encode')) {
  const r = spawnSync(process.execPath, [path.join(here, 'encode.mjs'), out, ...encArgs], { stdio: 'inherit' });
  process.exit(r.status ?? 1);
}
