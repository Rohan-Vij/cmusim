// Hero-building kit: one command chain from an OSM id to a registered, packed model.
//
//   node scripts/hero.mjs <stage> <slug> [--osm way/N] [options]
//
// stages (in chain order; `all` runs them in this order):
//   ref       lidar/OSM reference      pipeline/export_reference.py        → blender/reference/<slug>/ref.json
//   blend     bootstrap the .blend     blender/scripts/new_building.py     → blender/<slug>.blend
//   verify    lidar check              blender/scripts/hero.py verify      → blender/reference/<slug>/hero/verify.json
//   export    glTF + proxies           blender/scripts/hero.py export      → public/models/<slug>.raw.glb (+ hero/export.json)
//   pack      join/weld/meshopt        scripts/model-pack.mjs              → public/models/<slug>.glb    (+ hero/pack.json)
//   manifest  register the model       (this script)                       → data/heroes/<slug>.json
//   stats     budget report only       blender/scripts/hero.py stats       → blender/reference/<slug>/hero/stats.json
//   all       ref, blend, verify, export, pack, manifest ("ref"/"blend" are skipped when their output exists)
//
// options
//   --osm way/N|relation/N   OSM id (required for ref; else read from data/heroes/<slug>.json)
//   --name "<name>"          display name for the manifest (default: existing manifest, then the OSM name)
//   --hide way/1,way/2       OSM ids whose procedural mesh the model replaces (manifest hideProcedural)
//   --pad 25                 reference padding in metres (ref)
//   --ref <ref.json>         reference file for verify (default blender/reference/<slug>/ref.json)
//   --glass-id               bake the _GLASSID vertex attribute while packing
//   --accept-iou "<reason>"  verify: waive the IoU gate (e.g. trees over the footprint); the reason lands in
//                            verify.json and the manifest (metrics.iouWaiver). Thresholds: blender/scripts/kit/common.py
//   --allow-unpacked         manifest: register a model without an ok pack report (legacy glbs only)
//   --force                  re-run ref/blend in `all` even if their output exists
//   --keep-raw               keep public/models/<slug>.raw.glb after pack (default: deleted)
//   --blender <exe>          Blender executable (default env BLENDER, then the Windows install path, then `blender`)
//   --dry-run                print every stage with resolved paths and commands; run nothing
//
// Blender runs headless on one file per building and hero.py never saves it, so lanes can run in parallel.
// The manifest (data/heroes/<slug>.json, schema in data/heroes/README.md) is per building: lanes never
// edit a shared file. pipeline/build_buildings.py merges the manifests into public/data/buildings.json.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const STAGES = ['ref', 'blend', 'verify', 'export', 'pack', 'manifest', 'stats'];
const CHAIN = ['ref', 'blend', 'verify', 'export', 'pack', 'manifest'];
const VALUED = new Set(['--osm', '--name', '--hide', '--pad', '--ref', '--blender', '--accept-iou']);

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d; };
const flag = (k) => args.includes(`--${k}`);
const pos = args.filter((a, i) => !a.startsWith('--') && !VALUED.has(args[i - 1]));
const [stage, slug] = pos;
if (!slug || !(STAGES.includes(stage) || stage === 'all') || !/^[a-z0-9_]+$/.test(slug)) {
  console.error(`usage: node scripts/hero.mjs <${[...STAGES, 'all'].join('|')}> <slug: lower_snake_case> [--osm way/N] [--dry-run] ...`);
  process.exit(1);
}
const dry = flag('dry-run');

const rel = (p) => path.relative(ROOT, p).split(path.sep).join('/');
const readJson = (p) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; } };
const P = {
  pipeline: path.join(ROOT, 'pipeline'),
  scripts: path.join(ROOT, 'blender', 'scripts'),
  refDir: path.join(ROOT, 'blender', 'reference', slug),
  ref: path.resolve(opt('ref', path.join(ROOT, 'blender', 'reference', slug, 'ref.json'))),
  blend: path.join(ROOT, 'blender', `${slug}.blend`),
  reports: path.join(ROOT, 'blender', 'reference', slug, 'hero'),
  raw: path.join(ROOT, 'public', 'models', `${slug}.raw.glb`),
  glb: path.join(ROOT, 'public', 'models', `${slug}.glb`),
  manifest: path.join(ROOT, 'data', 'heroes', `${slug}.json`),
};
const report = (name) => path.join(P.reports, `${name}.json`);
const existing = readJson(P.manifest);
const osm = opt('osm', existing?.osm);

function blenderExe() {
  if (opt('blender')) return opt('blender');
  if (process.env.BLENDER) return process.env.BLENDER;
  const win = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe';
  return process.platform === 'win32' && fs.existsSync(win) ? win : 'blender';
}
const BLENDER = blenderExe();
const heroPy = (cmd, extra = []) => ({
  exe: BLENDER, cwd: ROOT,
  argv: ['-b', P.blend, '--python', path.join(P.scripts, 'hero.py'), '--', slug, cmd, '--json', report(cmd), ...extra],
});

/** Stage table: what runs, what it reads, what it writes. */
function plan(name) {
  switch (name) {
    case 'ref': return {
      exe: 'uv', cwd: P.pipeline, needs: ['--osm'],
      argv: ['run', 'python', 'export_reference.py', osm ?? '<--osm way/N>', slug, '--pad', opt('pad', '25')],
      inputs: [path.join(ROOT, 'data', 'raw')], outputs: [path.join(P.refDir, 'ref.json')],
    };
    case 'blend': return {
      exe: BLENDER, cwd: ROOT,
      argv: ['-b', '--factory-startup', '--python', path.join(P.scripts, 'new_building.py'), '--', slug],
      inputs: [path.join(P.refDir, 'ref.json')], outputs: [P.blend],
    };
    case 'verify': return {
      ...heroPy('verify', [...(opt('ref') ? ['--ref', P.ref] : []), ...(opt('accept-iou') ? ['--accept-iou', opt('accept-iou')] : [])]),
      inputs: [P.blend, P.ref], outputs: [report('verify')],
    };
    case 'export': return { ...heroPy('export', ['--out', P.raw]), inputs: [P.blend], outputs: [P.raw, report('export')] };
    case 'stats': return { ...heroPy('stats'), inputs: [P.blend], outputs: [report('stats')] };
    case 'pack': return {
      exe: process.execPath, cwd: ROOT,
      argv: [path.join(ROOT, 'scripts', 'model-pack.mjs'), P.raw, P.glb, '--report-file', report('pack'), ...(flag('glass-id') ? ['--glass-id'] : [])],
      inputs: [P.raw], outputs: [P.glb, report('pack')], after: flag('keep-raw') ? null : `delete ${rel(P.raw)}`,
    };
    case 'manifest': return {
      internal: true, inputs: [report('verify'), report('pack'), P.ref].filter(Boolean), outputs: [P.manifest],
    };
  }
  throw new Error(name);
}

function writeManifest() {
  const verify = readJson(report('verify')) ?? {};
  const pack = readJson(report('pack'));
  // integration gate: the glb must have come through export + pack with its proxies and budgets ok
  if (!flag('allow-unpacked')) {
    if (!pack) throw new Error(`no pack report (${rel(report('pack'))}): run \`hero.mjs export ${slug}\` and \`hero.mjs pack ${slug} --glass-id\` first`);
    if (!pack.ok) throw new Error(`pack report is not ok (${rel(report('pack'))}): fix the budgets it lists, re-export and re-pack`);
  }
  const ref = readJson(P.ref);
  const m = existing ?? {};
  const metrics = { ...(m.metrics ?? {}) };
  if (verify.iou_lidar_tolerant != null) metrics.iou = verify.iou_lidar_tolerant;
  if (verify.roof_residual_median_abs != null) metrics.roofMedian = verify.roof_residual_median_abs;
  if (pack?.tris != null) Object.assign(metrics, { tris: pack.tris, calls: pack.primitives, kb: pack.kb });
  if (verify.iou_waiver) metrics.iouWaiver = verify.iou_waiver;
  const hide = opt('hide') ? opt('hide').split(',').map((s) => s.trim()).filter(Boolean) : null;
  const out = {
    slug,
    osm: osm ?? m.osm,
    name: opt('name', m.name ?? ref?.name ?? slug),
    model: m.model ?? `models/${slug}.glb`,
    hideProcedural: hide ?? m.hideProcedural ?? [],
    lighting: m.lighting ?? {},
    viewpoints: m.viewpoints ?? [],
    metrics,
    sources: m.sources ?? [],
    ...Object.fromEntries(Object.entries(m).filter(([k]) => !['slug', 'osm', 'name', 'model', 'hideProcedural', 'lighting', 'viewpoints', 'metrics', 'sources'].includes(k))),
  };
  if (!out.osm) throw new Error('manifest needs --osm (no existing manifest to read it from)');
  fs.mkdirSync(path.dirname(P.manifest), { recursive: true });
  fs.writeFileSync(P.manifest, JSON.stringify(out, null, 2) + '\n');
  return out;
}

function show(name, p, skip) {
  const cmd = p.internal ? '(internal) merge reports into the manifest' : [p.exe, ...p.argv].map((a) => (/\s/.test(a) ? `"${a}"` : a)).join(' ');
  console.log(`\n[${name}]${skip ? `  SKIP (${skip})` : ''}`);
  if (!p.internal) console.log(`  cwd     ${p.cwd}`);
  console.log(`  run     ${cmd}`);
  for (const i of p.inputs ?? []) console.log(`  in      ${i}${fs.existsSync(i) ? '' : '   (missing)'}`);
  for (const o of p.outputs ?? []) console.log(`  out     ${o}${fs.existsSync(o) ? '   (exists)' : ''}`);
  if (p.after) console.log(`  then    ${p.after}`);
}

function run(name) {
  const p = plan(name);
  let skip = null;
  if (stage === 'all' && (name === 'ref' || name === 'blend') && !flag('force') && p.outputs.every((o) => fs.existsSync(o))) skip = 'output exists; --force to redo';
  if (name === 'ref' && !osm) skip = skip ?? (dry ? null : 'no --osm');
  show(name, p, skip);
  if (dry || skip) {
    if (name === 'ref' && !osm && !dry && stage === 'ref') throw new Error('ref needs --osm way/N');
    return;
  }
  if (p.internal) {
    const m = writeManifest();
    console.log(`  wrote   ${rel(P.manifest)}: ${JSON.stringify(m.metrics)}`);
    return;
  }
  for (const o of p.outputs) fs.mkdirSync(path.dirname(o), { recursive: true });
  const t0 = Date.now();
  const r = spawnSync(p.exe, p.argv, { cwd: p.cwd, stdio: 'inherit' });
  if (r.error) throw new Error(`${name}: ${r.error.message}`);
  if (r.status !== 0) throw new Error(`${name}: exit ${r.status} (see output above${['verify', 'export', 'stats', 'pack'].includes(name) ? `; report ${rel(report(name))}` : ''})`);
  if (p.after && name === 'pack') fs.rmSync(P.raw, { force: true });
  console.log(`  done    ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}

console.log(`hero ${stage} ${slug} | root ${ROOT} | osm ${osm ?? '(none)'} | blender ${BLENDER}${dry ? ' | DRY RUN' : ''}`);
try {
  for (const s of stage === 'all' ? CHAIN : [stage]) run(s);
} catch (e) {
  console.error(`\nhero ${stage} ${slug}: FAILED — ${e.message}`);
  process.exit(1);
}
