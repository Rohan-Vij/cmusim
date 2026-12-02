// Swing tests (deterministic, fixed 1/60 s steps): bundles test/node.ts with rolldown and runs it in Node
// against a synthetic downtown and the campus massing (public/data buildings + lidar terrain).
//
//   node src/movement/swing/test/run.mjs [--only "<name substring>"]
// Exit code 1 when a test fails.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'rolldown';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../../../..');
const args = process.argv.slice(2);
const only = args.includes('--only') ? args[args.indexOf('--only') + 1] : undefined;

const out = path.join(os.tmpdir(), `cmusim-swing-test-${process.pid}.mjs`);
await build({ input: path.join(here, 'node.ts'), platform: 'node', logLevel: 'warn', output: { file: out, format: 'esm' } });
const { runAll } = await import(pathToFileURL(out).href);

const read = (f) => JSON.parse(fs.readFileSync(path.join(root, 'public/data', f), 'utf8'));
const meta = read('meta.json');
const t = meta.terrain;
const buf = fs.readFileSync(path.join(root, 'public/data', t.file));
const d = new Uint16Array(buf.buffer, buf.byteOffset, buf.length / 2);
const heights = new Float32Array(t.nx * t.ny);
for (let j = 0; j < t.ny; j++) {
  let q = 0;
  for (let i = 0, k = j * t.nx; i < t.nx; i++, k++) { q = (q + d[k]) & 0xffff; heights[k] = t.offset + q * t.scale; }
}
const t0 = performance.now();
const results = runAll({ buildings: read('buildings.json').buildings, meta, heights }, only);
fs.rmSync(out, { force: true });
let failed = 0;
for (const r of results) {
  if (!r.ok) failed++;
  console.log(`${r.ok ? 'ok  ' : 'FAIL'} ${r.name} (${r.ms.toFixed(0)} ms)\n     ${r.detail}`);
}
console.log(`\n${results.length - failed}/${results.length} passed in ${((performance.now() - t0) / 1000).toFixed(1)} s`);
process.exit(failed ? 1 : 0);
