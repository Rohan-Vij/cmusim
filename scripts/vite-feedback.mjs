// Vite plugin: the dev / preview server endpoint for the in-app feedback tool (src/feedback/).
//
//   POST /__cmusim/feedback            body {op: 'save', ...tag} | {op: 'delete', id} | {op: 'resolve', id, note?, commit?}
//                                      appends one JSON line to the feedback file; a `thumbnail` data URL is written to
//                                      thumbs/<id>.jpg next to it and the line stores "thumbs/<id>.jpg" instead
//   GET  /__cmusim/feedback            {file, tags}: the folded current tags (later lines win, deletes drop)
//   GET  /__cmusim/feedback/thumbs/<id>.jpg
//
// The file is <main checkout>/data/feedback/feedback.jsonl, found through `git rev-parse --git-common-dir`, so every
// worktree's dev server writes to the same place. Override with CMUSIM_FEEDBACK_FILE=<path>.
// Lines are only ever appended (an agent may append `resolve` lines too); nothing rewrites the file.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

export const ROUTE = '/__cmusim/feedback';
const MAX_BODY = 4 * 1024 * 1024;
const ID_RE = /^[A-Za-z0-9_-]{1,80}$/;

/** <main checkout>/data/feedback/feedback.jsonl (or CMUSIM_FEEDBACK_FILE) */
export function feedbackFile(root = process.cwd()) {
  if (process.env.CMUSIM_FEEDBACK_FILE) return path.resolve(process.env.CMUSIM_FEEDBACK_FILE);
  let main = root;
  try {
    const common = execFileSync('git', ['rev-parse', '--path-format=absolute', '--git-common-dir'], { cwd: root, stdio: ['ignore', 'pipe', 'ignore'] })
      .toString().trim();
    if (path.basename(common) === '.git') main = path.dirname(common);
  } catch { /* not a git checkout: use the project root */ }
  return path.join(main, 'data', 'feedback', 'feedback.jsonl');
}

/** Fold JSONL records into the current tags (mirrors foldLines() in src/feedback/types.ts). */
export function foldLines(lines) {
  const out = new Map();
  for (const l of lines) {
    if (!l || typeof l.id !== 'string') continue;
    const op = l.op ?? 'save';
    if (op === 'delete') out.delete(l.id);
    else if (op === 'resolve') { const t = out.get(l.id); if (t) { t.status = 'fixed'; t.resolution = { time: l.time ?? '', note: l.note, commit: l.commit }; } }
    else if (op === 'reopen') { const t = out.get(l.id); if (t) { t.status = 'open'; delete t.resolution; } }
    else {
      const { op: _op, ...tag } = l;
      const prev = out.get(l.id);
      out.set(l.id, { ...tag, status: prev?.status ?? 'open', resolution: prev?.resolution });
    }
  }
  return [...out.values()];
}

export function readLines(file) {
  if (!fs.existsSync(file)) return [];
  const out = [];
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    if (!line.trim()) continue;
    try { out.push(JSON.parse(line)); } catch { /* a torn line: skip */ }
  }
  return out;
}

function send(res, code, body) {
  res.statusCode = code;
  res.setHeader('content-type', 'application/json');
  res.setHeader('cache-control', 'no-store');
  res.end(JSON.stringify(body));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > MAX_BODY) { reject(new Error('body too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function middleware(getFile) {
  return async (req, res, next) => {
    const url = new URL(req.url ?? '/', 'http://x');
    // mounted at ROUTE: url.pathname is the rest ('/' or '/thumbs/<id>.jpg')
    const sub = url.pathname.replace(/\/+$/, '') || '/';
    const file = getFile();
    try {
      if (req.method === 'GET' && sub === '/') return send(res, 200, { file, tags: foldLines(readLines(file)) });
      const thumb = /^\/thumbs\/([A-Za-z0-9_-]+)\.jpg$/.exec(sub);
      if (req.method === 'GET' && thumb) {
        const p = path.join(path.dirname(file), 'thumbs', `${thumb[1]}.jpg`);
        if (!fs.existsSync(p)) return send(res, 404, { error: 'no thumbnail' });
        res.setHeader('content-type', 'image/jpeg');
        res.setHeader('cache-control', 'no-store');
        return res.end(fs.readFileSync(p));
      }
      if (req.method !== 'POST' || sub !== '/') return next();
      const body = JSON.parse(await readBody(req));
      const op = body.op ?? 'save';
      if (!ID_RE.test(String(body.id ?? ''))) return send(res, 400, { error: 'bad id' });
      if (!['save', 'delete', 'resolve', 'reopen'].includes(op)) return send(res, 400, { error: `bad op ${op}` });
      fs.mkdirSync(path.dirname(file), { recursive: true });
      const line = { ...body, op };
      if (op === 'save' && typeof line.thumbnail === 'string' && line.thumbnail.startsWith('data:image/')) {
        const m = /^data:image\/(jpeg|png);base64,(.*)$/s.exec(line.thumbnail);
        if (m) {
          const dir = path.join(path.dirname(file), 'thumbs');
          fs.mkdirSync(dir, { recursive: true });
          fs.writeFileSync(path.join(dir, `${line.id}.jpg`), Buffer.from(m[2], 'base64'));
          line.thumbnail = `thumbs/${line.id}.jpg`;
        } else line.thumbnail = null;
      }
      if (op !== 'save') line.time ??= new Date().toISOString();
      delete line.synced;
      fs.appendFileSync(file, JSON.stringify(line) + '\n');
      return send(res, 200, { ok: true, file, id: line.id, op });
    } catch (e) {
      return send(res, 500, { error: String(e?.message ?? e) });
    }
  };
}

/** The plugin: `plugins: [feedback()]` in vite.config.ts. */
export default function feedback() {
  let root = process.cwd();
  let file = null;
  const getFile = () => (file ??= feedbackFile(root));
  return {
    name: 'cmusim-feedback',
    configResolved(config) { root = config.root; },
    configureServer(server) {
      server.middlewares.use(ROUTE, middleware(getFile));
      server.config.logger.info(`  feedback  ${ROUTE} → ${getFile()}`, { timestamp: false });
    },
    configurePreviewServer(server) {
      server.middlewares.use(ROUTE, middleware(getFile));
    },
  };
}
