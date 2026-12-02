// The Fence: server side of shared key 'fence' (the multiplayer server wires it with register(registry)).
//
//   import { register } from './keys/fence.mjs';
//   const fence = register(registry, { dir: <data dir>/fence, snapshotUrl?: 'http://host:port/fence/atlas.png' });
//   // optional, when the server also speaks HTTP: if (fence.handleHttp(req, res)) return;
//
// State (src/fence/core.ts FenceState): epoch + base coat + the latest snapshot image + the strokes after it.
// Every accepted op is appended to <dir>/log.jsonl (never rewritten: abusive strokes can be rolled back from it).
// The server keeps the atlas raster in memory, paints each stroke into it as it arrives (the same CPU
// rasterizer the client mirrors on the GPU), and compacts it into a PNG snapshot every SNAP_OPS strokes or
// SNAP_MS, so a new client loads one image plus the recent strokes. Persisted: <dir>/meta.json,
// <dir>/raster.bin.gz (the raster at meta.snapSeq), <dir>/atlas.png (the same, for clients), log.jsonl.
//
// Moderation: per-author token buckets (strokes and points per second), stroke size / length / bounds checks,
// an admin "repaint" (wipe to a fresh base coat, like the real overnight repainting) and an admin "rollback"
// (drop an author's strokes, a list of ids, or everything from a sequence number on, rebuilt from the log).
// Admin ops carry FENCE_ADMIN_TOKEN (env, >= 16 chars; unset = admin ops disabled); the token is stripped
// from the op in validate() so it is never logged or broadcast.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import {
  ATLAS_W, ATLAS_H, DEFAULT_BASE, LIMITS, REPAINT_COATS, StrokeLimiter,
  baseImage, cleanBase, cleanStroke, makeLayout, rasterStroke,
} from '../../src/fence/core.ts';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
export const KEY = 'fence';
export const SNAP_OPS = 150;
export const SNAP_MS = 30_000;

export function loadSpec(file = path.join(ROOT, 'data', 'fence', 'placement.json')) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

// ---------------------------------------------------------------- PNG (RGB, filter "Sub", rows in buffer order)
const CRC = (() => {
  const t = new Int32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c; }
  return t;
})();
function crc32(buf) {
  let c = -1;
  for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 255] ^ (c >>> 8);
  return (c ^ -1) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
function pngRows(rgba, w, h) {
  const stride = w * 3 + 1;
  const raw = Buffer.alloc(stride * h);
  for (let y = 0; y < h; y++) {
    const o = y * stride;
    raw[o] = 1; // Sub
    let i = y * w * 4;
    let pr = 0, pg = 0, pb = 0;
    for (let x = 0; x < w; x++, i += 4) {
      const r = rgba[i], g = rgba[i + 1], b = rgba[i + 2];
      raw[o + 1 + x * 3] = (r - pr) & 255; raw[o + 2 + x * 3] = (g - pg) & 255; raw[o + 3 + x * 3] = (b - pb) & 255;
      pr = r; pg = g; pb = b;
    }
  }
  return raw;
}
function pngWrap(idat, w, h) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', idat), chunk('IEND', Buffer.alloc(0))]);
}
/** RGBA buffer (alpha ignored) → RGB PNG, deflated off the main thread */
export async function encodePng(rgba, w = ATLAS_W, h = ATLAS_H) {
  const raw = pngRows(rgba, w, h);
  const idat = await new Promise((res, rej) => zlib.deflate(raw, { level: 6 }, (e, b) => (e ? rej(e) : res(b))));
  return pngWrap(idat, w, h);
}
export function encodePngSync(rgba, w = ATLAS_W, h = ATLAS_H) {
  return pngWrap(zlib.deflateSync(pngRows(rgba, w, h), { level: 6 }), w, h);
}

// the stable identity (ClientInfo.uid, from the session token) when the server has one: admin rollback {author} and the
// per-author limits then follow a player across reconnects and restarts, and never match a stranger given a reused id
const clientId = (client) => String(client?.uid ?? client?.id ?? client?.clientId ?? client?.name ?? 'anon').slice(0, 64);

function tokenOk(token, admin) {
  if (!admin || admin.length < 16 || typeof token !== 'string') return false;
  const a = crypto.createHash('sha256').update(token).digest();
  const b = crypto.createHash('sha256').update(admin).digest();
  return crypto.timingSafeEqual(a, b);
}

export class FenceStore {
  /**
   * @param {{ dir: string, spec?: object, adminToken?: string, now?: () => number, snapshotUrl?: string,
   *           snapOps?: number, snapMs?: number, log?: (msg: string) => void }} opts
   */
  constructor(opts) {
    this.dir = opts.dir;
    this.spec = opts.spec ?? loadSpec();
    this.layout = makeLayout(this.spec);
    this.admin = opts.adminToken ?? process.env.FENCE_ADMIN_TOKEN ?? '';
    this.now = opts.now ?? Date.now;
    this.snapshotUrl = opts.snapshotUrl ?? null;
    this.snapOps = opts.snapOps ?? SNAP_OPS;
    this.snapMs = opts.snapMs ?? SNAP_MS;
    this.say = opts.log ?? ((m) => console.log(`[fence] ${m}`));
    this.limiters = new Map();
    this.rejects = new Map();
    this.png = null;
    this.compacting = null;
    this.timer = null;
    fs.mkdirSync(this.dir, { recursive: true });
    this.load();
  }

  // ------------------------------------------------------------ persistence
  get files() {
    return {
      meta: path.join(this.dir, 'meta.json'), raster: path.join(this.dir, 'raster.bin.gz'),
      png: path.join(this.dir, 'atlas.png'), log: path.join(this.dir, 'log.jsonl'),
    };
  }

  /** every log record of the current epoch (strokes and admin ops), in order */
  readEpoch(epoch) {
    const f = this.files.log;
    if (!fs.existsSync(f)) return [];
    const out = [];
    for (const line of fs.readFileSync(f, 'utf8').split('\n')) {
      if (!line) continue;
      try { const r = JSON.parse(line); if (r.e === epoch) out.push(r.op); } catch { /* torn last line */ }
    }
    return out;
  }

  load() {
    const F = this.files;
    let meta = null;
    try { meta = JSON.parse(fs.readFileSync(F.meta, 'utf8')); } catch { /* fresh */ }
    this.state = { v: 1, epoch: meta?.epoch ?? 1, rev: meta?.rev ?? 0, base: cleanBase(meta?.base) ?? DEFAULT_BASE, snap: null, seq: 0, ops: [] };
    this.raster = baseImage(this.layout, this.state.base);
    let snapSeq = 0;
    const recs = this.readEpoch(this.state.epoch);
    // a rollback logged after the snapshot means the snapshot still shows removed strokes: replay everything
    const stale = recs.some((op) => op.t === 'rollback' && op.q > (meta?.snapSeq ?? 0));
    if (meta?.snapSeq && !stale && fs.existsSync(F.raster) && fs.existsSync(F.png)) {
      try {
        const buf = zlib.gunzipSync(fs.readFileSync(F.raster));
        if (buf.length === this.raster.length) {
          this.raster.set(buf);
          snapSeq = meta.snapSeq;
          this.png = fs.readFileSync(F.png);
          this.state.snap = this.snapRef(snapSeq);
        }
      } catch (e) { this.say(`snapshot unreadable, replaying the log: ${e.message}`); }
    }
    // replay the log after the snapshot (and recover seq)
    let seq = meta?.seq ?? 0;
    const removed = new Set();
    for (const op of recs) if (op.t === 'rollback') for (const q of op.removed ?? []) removed.add(q);
    for (const op of recs) {
      seq = Math.max(seq, op.q ?? 0);
      if (op.t !== 's' || removed.has(op.q) || op.q <= snapSeq) continue;
      rasterStroke(this.raster, op, this.layout);
      this.state.ops.push(op);
    }
    // a log from a later epoch than meta (crash between append and meta write): take the newest epoch
    this.state.seq = Math.max(seq, this.maxSeqInLog());
    this.say(`epoch ${this.state.epoch}, seq ${this.state.seq}, snapshot at ${snapSeq}, ${this.state.ops.length} strokes after it`);
  }

  maxSeqInLog() {
    const f = this.files.log;
    if (!fs.existsSync(f)) return 0;
    let m = 0;
    for (const line of fs.readFileSync(f, 'utf8').split('\n')) {
      const k = line.indexOf('"q":');
      if (k < 0) continue;
      const v = parseInt(line.slice(k + 4), 10);
      if (v > m) m = v;
    }
    return m;
  }

  append(op) {
    fs.appendFileSync(this.files.log, JSON.stringify({ e: this.state.epoch, t: this.now(), op }) + '\n');
  }

  writeMeta(snapSeq) {
    const tmp = this.files.meta + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify({ epoch: this.state.epoch, rev: this.state.rev, base: this.state.base, seq: this.state.seq, snapSeq }));
    fs.renameSync(tmp, this.files.meta);
  }

  snapRef(seq) {
    if (this.snapshotUrl) return { seq, url: `${this.snapshotUrl}?e=${this.state.epoch}&s=${seq}` };
    return { seq, data: `data:image/png;base64,${this.png.toString('base64')}` };
  }

  // ------------------------------------------------------------ registry hooks
  /** validate(op, client): checks, rate limits, stamps author + time, strips admin tokens. */
  validate(op, client) {
    const who = clientId(client);
    const now = this.now();
    if (!op || typeof op !== 'object') return this.reject(who, 'not an object');
    if (op.t === 's') {
      const clean = cleanStroke(op, this.layout);
      if (typeof clean === 'string') return this.reject(who, clean);
      let lim = this.limiters.get(who);
      if (!lim) this.limiters.set(who, (lim = new StrokeLimiter(now)));
      if (!lim.allow(clean.p.length / 2, now)) return this.reject(who, 'rate limited');
      // the registry hands this same object to apply() and the broadcast: keep only clean fields
      for (const k of Object.keys(op)) delete op[k];
      Object.assign(op, clean, { a: who, ts: now });
      return true;
    }
    if (op.t === 'repaint' || op.t === 'rollback') {
      const ok = tokenOk(op.token, this.admin);
      delete op.token;
      if (!ok) return this.reject(who, `${op.t}: not admin`);
      if (op.t === 'repaint') {
        const base = op.base == null ? null : cleanBase(op.base);
        if (op.base != null && !base) return this.reject(who, 'repaint: bad base');
        for (const k of Object.keys(op)) delete op[k];
        Object.assign(op, { t: 'repaint', a: who, ts: now }, base ? { base } : {});
        return true;
      }
      const ids = Array.isArray(op.ids) ? op.ids.filter((s) => typeof s === 'string').slice(0, 1000) : undefined;
      const author = typeof op.author === 'string' ? op.author.slice(0, 64) : undefined;
      const since = Number.isInteger(op.since) ? op.since : undefined;
      if (!ids?.length && !author && since == null) return this.reject(who, 'rollback: nothing selected');
      for (const k of Object.keys(op)) delete op[k];
      Object.assign(op, { t: 'rollback', a: who, ts: now }, ids?.length ? { ids } : {}, author ? { author } : {}, since != null ? { since } : {});
      return true;
    }
    return this.reject(who, 'unknown op');
  }

  reject(who, why) {
    const n = (this.rejects.get(who) ?? 0) + 1;
    this.rejects.set(who, n);
    if (n <= 3 || n % 100 === 0) this.say(`rejected op from ${who}: ${why} (${n})`);
    return false;
  }

  /** apply(state, op): the store owns the state; the registry's copy is ignored and the live object returned. */
  apply(op) {
    const st = this.state;
    if (op.t === 's') {
      op.q = ++st.seq;
      this.append(op);
      rasterStroke(this.raster, op, this.layout);
      st.ops.push(op);
      if (st.ops.length >= this.snapOps) void this.compact();
      else this.arm();
      return st;
    }
    if (op.t === 'repaint') {
      op.q = ++st.seq;
      st.epoch++;
      st.base = op.base ?? REPAINT_COATS[st.epoch % REPAINT_COATS.length];
      op.base = st.base;
      op.epoch = st.epoch;
      st.ops = [];
      st.snap = null;
      this.raster = baseImage(this.layout, st.base);
      this.png = null;
      this.append(op);
      this.writeMeta(0);
      this.say(`repainted by ${op.a}: epoch ${st.epoch}`);
      return st;
    }
    if (op.t === 'rollback') {
      op.q = ++st.seq;
      const recs = this.readEpoch(st.epoch);
      const removed = new Set();
      for (const r of recs) if (r.t === 'rollback') for (const q of r.removed ?? []) removed.add(q);
      const ids = new Set(op.ids ?? []);
      const drop = [];
      for (const r of recs) {
        if (r.t !== 's' || removed.has(r.q)) continue;
        if (ids.has(r.id) || (op.author && r.a === op.author) || (op.since != null && r.q >= op.since)) drop.push(r.q);
      }
      op.removed = drop;
      for (const q of drop) removed.add(q);
      this.append(op);
      // rebuild the raster from the base coat and every surviving stroke of the epoch
      this.raster = baseImage(this.layout, st.base);
      for (const r of recs) if (r.t === 's' && !removed.has(r.q)) rasterStroke(this.raster, r, this.layout);
      st.rev++;
      st.ops = [];
      // snapshot synchronously: clients reload from this state as soon as the rollback is broadcast
      this.snapshotNow(encodePngSync(this.raster), Buffer.from(this.raster), st.seq);
      this.say(`rollback by ${op.a}: ${drop.length} strokes removed`);
      return st;
    }
    return st;
  }

  arm() {
    if (this.timer || !this.state.ops.length) return;
    this.timer = setTimeout(() => { this.timer = null; void this.compact(); }, this.snapMs);
    this.timer.unref?.();
  }

  /** Encode the raster into the snapshot image (strokes up to the current seq), persist, trim state.ops. */
  /**
   * Encode the raster into the snapshot image (strokes up to the current seq), persist, trim state.ops.
   * One encode at a time; a request during an encode runs once more afterwards if strokes piled up.
   */
  compact() {
    if (this.compacting) { this.again = true; return this.compacting; }
    if (!this.state.ops.length) return Promise.resolve();
    if (this.timer) { clearTimeout(this.timer); this.timer = null; }
    const run = (async () => {
      const epoch = this.state.epoch, seq = this.state.seq;
      const copy = Buffer.from(this.raster); // strokes arriving while encoding land after `seq`
      const png = await encodePng(copy);
      if (this.state.epoch !== epoch || this.state.snap?.seq >= seq) return; // repainted / rolled back meanwhile
      this.snapshotNow(png, copy, seq);
    })().catch((e) => this.say(`snapshot failed: ${e.message}`)).finally(() => {
      this.compacting = null;
      const again = this.again;
      this.again = false;
      if (again && this.state.ops.length >= this.snapOps) void this.compact();
      else this.arm();
    });
    this.compacting = run;
    return run;
  }

  /** resolves when no snapshot is being written (tests, shutdown) */
  async idle() { while (this.compacting) await this.compacting; }

  snapshotNow(png, raster, seq) {
    this.png = png;
    const F = this.files;
    fs.writeFileSync(F.png + '.tmp', png); fs.renameSync(F.png + '.tmp', F.png);
    fs.writeFileSync(F.raster + '.tmp', zlib.gzipSync(raster, { level: 1 })); fs.renameSync(F.raster + '.tmp', F.raster);
    this.writeMeta(seq);
    this.state.snap = this.snapRef(seq);
    this.state.ops = this.state.ops.filter((o) => o.q > seq);
  }

  /** GET <snapshotUrl>: the latest atlas PNG. Returns true when it handled the request. */
  handleHttp(req, res) {
    if (!this.snapshotUrl) return false;
    const want = new URL(this.snapshotUrl, 'http://x').pathname;
    const url = new URL(req.url ?? '/', 'http://x');
    if (url.pathname !== want) return false;
    if (!this.png) { res.writeHead(404, { 'access-control-allow-origin': '*' }); res.end(); return true; }
    res.writeHead(200, { 'content-type': 'image/png', 'cache-control': 'public, max-age=31536000, immutable', 'access-control-allow-origin': '*' });
    res.end(this.png);
    return true;
  }

  async close() {
    await this.idle();
    if (this.timer) { clearTimeout(this.timer); this.timer = null; }
  }
}

/**
 * Register key 'fence' on the shared-state registry (server/ of the multiplayer package):
 * registry.registerKey(key, { initial, validate(op, client), apply(state, op), maxOpsPerSec, persist }).
 * The store persists by itself (persist: false). Returns the store (admin tools, tests, handleHttp).
 */
export function register(registry, opts = {}) {
  const dir = opts.dir ?? path.join(registry?.dataDir ?? process.env.CMUSIM_DATA_DIR ?? path.join(ROOT, 'server', 'data'), 'fence');
  const store = new FenceStore({ ...opts, dir });
  registry.registerKey(KEY, {
    initial: store.state,
    validate: (op, client) => store.validate(op, client),
    apply: (_state, op) => store.apply(op),
    maxOpsPerSec: LIMITS.maxOpsPerSec,
    persist: false,
  });
  return store;
}

export default register;
