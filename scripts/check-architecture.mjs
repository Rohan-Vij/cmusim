// Keeps ARCHITECTURE.md honest.
//
//   node scripts/check-architecture.mjs [--allow-planned] [--doc ARCHITECTURE.md] [--json]
//
// Fails (exit 1) when
//   - a src/**/*.ts module is not mentioned in the doc (by its repo-relative path), or
//   - a repo path the doc mentions does not exist (git-ignored paths such as data/raw are fine).
// Paths are tokens starting with src/ scripts/ pipeline/ blender/ data/ public/ docs/ tools/ or a
// root file (package.json, index.html, ...). Tokens with placeholders (<slug>, *, {{X}}, ...) are skipped.
// --allow-planned: paths listed in a section whose heading contains "Planned" may be missing, and planned
// paths that already exist are only a reminder to move them into the module map. Without the flag, the
// "Planned" section must be empty of paths (the state after every package has merged and been documented).
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const allowPlanned = args.includes('--allow-planned');
const docArg = args.includes('--doc') ? args[args.indexOf('--doc') + 1] : 'ARCHITECTURE.md';
const docPath = path.resolve(ROOT, docArg);
const PREFIXES = ['src/', 'scripts/', 'pipeline/', 'blender/', 'data/', 'public/', 'docs/', 'tools/'];
const ROOT_FILES = ['package.json', 'package-lock.json', 'index.html', 'tsconfig.json', 'vite.config.ts', 'ARCHITECTURE.md'];

const rel = (p) => path.relative(ROOT, p).split(path.sep).join('/');
function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (e.name.endsWith('.ts')) out.push(rel(p));
  }
  return out;
}

if (!fs.existsSync(docPath)) {
  console.error(`check-architecture: ${rel(docPath)} not found`);
  process.exit(1);
}
const doc = fs.readFileSync(docPath, 'utf8');

// ---- path tokens, tagged with the heading they appear under
const tokenRe = /(?<![\w./-])((?:src|scripts|pipeline|blender|data|public|docs|tools)\/[A-Za-z0-9_.\-/<>{}*]+|(?:package(?:-lock)?\.json|index\.html|tsconfig\.json|vite\.config\.ts|ARCHITECTURE\.md))/g;
const mentions = [];
let heading = '';
let planned = false;
for (const line of doc.split(/\r?\n/)) {
  const h = /^(#+)\s+(.*)$/.exec(line);
  if (h) { heading = h[2].trim(); planned = /planned/i.test(heading); continue; }
  const plannedItem = planned && /^\s*[-*]\s/.test(line); // only list items under "Planned" are planned entries
  for (const m of line.matchAll(tokenRe)) {
    let p = m[1].replace(/[.,;:)]+$/, '');
    if (/[<>{}*]/.test(p)) continue;              // placeholder / glob
    if (!PREFIXES.some((x) => p.startsWith(x)) && !ROOT_FILES.includes(p)) continue;
    mentions.push({ path: p.replace(/\/$/, ''), heading, planned: plannedItem });
  }
}

function ignored(p) {
  // a directory pattern (data/raw/) only matches the path with a trailing slash when the path is absent
  return [p, `${p}/`].some((q) => spawnSync('git', ['check-ignore', '-q', q], { cwd: ROOT }).status === 0);
}

const problems = [];
const reminders = [];
const plannedPaths = new Set(mentions.filter((m) => m.planned).map((m) => m.path));
const seen = new Set();
for (const m of mentions) {
  if (seen.has(m.path)) continue;
  seen.add(m.path);
  const exists = fs.existsSync(path.join(ROOT, m.path));
  const inPlanned = plannedPaths.has(m.path);
  if (exists) {
    if (inPlanned) (allowPlanned ? reminders : problems).push(`${m.path} exists now: move it from "Planned" into the module map`);
    continue;
  }
  if (inPlanned && allowPlanned) continue;
  if (ignored(m.path)) continue;
  problems.push(`missing path: ${m.path} (under "${m.heading || 'top'}")${inPlanned ? ' [planned; pass --allow-planned]' : ''}`);
}

const mentioned = new Set(mentions.filter((m) => !m.planned).map((m) => m.path));
const modules = walk(path.join(ROOT, 'src')).sort();
for (const mod of modules) {
  if (mentioned.has(mod)) continue;
  if (plannedPaths.has(mod)) continue; // reported as a reminder above
  problems.push(`undocumented module: ${mod}`);
}

const result = { doc: rel(docPath), modules: modules.length, paths: seen.size, planned: plannedPaths.size, problems, reminders };
if (args.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const r of reminders) console.log(`note: ${r}`);
  for (const p of problems) console.log(`FAIL: ${p}`);
  console.log(`check-architecture: ${modules.length} src modules, ${seen.size} paths mentioned (${plannedPaths.size} planned)` +
    ` | ${problems.length ? `${problems.length} problem(s)` : 'OK'}`);
}
process.exit(problems.length ? 1 : 0);
