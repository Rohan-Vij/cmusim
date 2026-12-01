// Read and resolve the feedback tags written by the in-app tool (src/feedback/, dev endpoint scripts/vite-feedback.mjs).
//
//   node scripts/feedback.mjs list [--owner <owner>] [--all] [--json]   open tags grouped by owner (--all: fixed too)
//   node scripts/feedback.mjs show <id>                                 one tag as JSON, plus its thumbnail path
//   node scripts/feedback.mjs resolve <id> [--note "..."] [--commit <sha>]   append an `op: resolve` line
//   node scripts/feedback.mjs reopen <id>                               append an `op: reopen` line
//   --file <path>   another feedback file (default: <main checkout>/data/feedback/feedback.jsonl, or CMUSIM_FEEDBACK_FILE)
//
// Owners: landscape-spec, hero-model, procedural-pipeline, renderer (see tools/skills/triage-feedback/SKILL.md).
// The file is append-only: this script never rewrites it.
import fs from 'node:fs';
import path from 'node:path';
import { feedbackFile, foldLines, readLines } from './vite-feedback.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : def; };
const flag = (name) => args.includes(`--${name}`);
const pos = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--') && !['--all', '--json'].includes(args[i - 1])));
const [cmd = 'list', id] = pos;
const file = opt('file', null) ? path.resolve(opt('file')) : feedbackFile(process.cwd());
const tags = foldLines(readLines(file));
const ORDER = ['landscape-spec', 'hero-model', 'procedural-pipeline', 'renderer'];

function oneLine(t) {
  const u = new URL(t.url);
  return [
    `  ${t.id}  [${t.pick.kind}] ${t.pick.label}${t.status === 'fixed' ? '  (fixed)' : ''}`,
    `      "${t.comment.replace(/\s+/g, ' ')}"`,
    `      repro: ${u.search.slice(1)}`,
  ].join('\n');
}

if (cmd === 'list') {
  const owner = opt('owner', null);
  const list = tags.filter((t) => (flag('all') || t.status !== 'fixed') && (!owner || t.pick.owner === owner));
  if (flag('json')) { console.log(JSON.stringify(list.map(({ thumbnail, ...t }) => ({ ...t, thumbnail: thumbnail && path.join(path.dirname(file), thumbnail) })), null, 1)); process.exit(0); }
  console.log(`${file}\n${list.length} ${flag('all') ? '' : 'open '}tag(s)${owner ? ` for ${owner}` : ''}`);
  const groups = new Map();
  for (const t of list) (groups.get(t.pick.owner) ?? groups.set(t.pick.owner, []).get(t.pick.owner)).push(t);
  for (const o of [...ORDER, ...[...groups.keys()].filter((k) => !ORDER.includes(k))]) {
    const g = groups.get(o);
    if (!g?.length) continue;
    console.log(`\n${o} (${g.length})`);
    for (const t of g) console.log(oneLine(t));
  }
} else if (cmd === 'show') {
  const t = tags.find((x) => x.id === id);
  if (!t) { console.error(`no tag ${id} in ${file}`); process.exit(1); }
  console.log(JSON.stringify(t, null, 1));
  if (t.thumbnail) console.log(`thumbnail: ${path.join(path.dirname(file), t.thumbnail)}`);
} else if (cmd === 'resolve' || cmd === 'reopen') {
  if (!tags.find((x) => x.id === id)) { console.error(`no tag ${id} in ${file}`); process.exit(1); }
  const line = { op: cmd, id, time: new Date().toISOString() };
  if (cmd === 'resolve') { if (opt('note')) line.note = opt('note'); if (opt('commit')) line.commit = opt('commit'); }
  fs.appendFileSync(file, JSON.stringify(line) + '\n');
  console.log(`${cmd}d ${id}`);
} else {
  console.error('usage: node scripts/feedback.mjs list|show <id>|resolve <id> [--note ..] [--commit ..]|reopen <id>');
  process.exit(1);
}
