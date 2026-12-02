// Tests for the Fence's shared key: node --test server/keys/fence.test.mjs
//
// A mock of the multiplayer registry (registerKey / validate / apply / broadcast, ops JSON round-tripped like
// the wire) drives the real server store (fence.mjs) and the real client sync (src/fence/sync.ts) with a CPU
// atlas backend that paints with the same rasterizer. Checked: two clients painting at once end with
// identical atlases (and identical to the server); a late joiner loading snapshot + recent strokes matches;
// persistence across a server restart; per-author rate limits; invalid ops; admin repaint and rollback
// (token required, never broadcast or logged); offline painting.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { FenceStore, KEY, loadSpec, register } from './fence.mjs';
import {
  ATLAS_H, ATLAS_W, DEFAULT_BASE, LIMITS, PT_SCALE, SAMPLE_HZ, baseImage, hashBytes, makeLayout, rasterStroke,
} from '../../src/fence/core.ts';
import { FenceSync } from '../../src/fence/sync.ts';

const spec = loadSpec();
const layout = makeLayout(spec);
const TOKEN = 'test-admin-token-0123456789';
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'fence-test-'));
const flush = () => new Promise((r) => setTimeout(r, 0));

// ------------------------------------------------------------ PNG decode (any filter, RGB/RGBA 8-bit)
function decodePng(buf) {
  let o = 8, w = 0, h = 0, ct = 0;
  const idat = [];
  while (o < buf.length) {
    const len = buf.readUInt32BE(o), type = buf.toString('ascii', o + 4, o + 8), data = buf.subarray(o + 8, o + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); ct = data[9]; }
    if (type === 'IDAT') idat.push(data);
    o += 12 + len;
  }
  const bpp = ct === 6 ? 4 : 3, stride = w * bpp;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const out = new Uint8Array(w * h * 4);
  const prev = new Uint8Array(stride), cur = new Uint8Array(stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)];
    for (let i = 0; i < stride; i++) {
      const x = raw[y * (stride + 1) + 1 + i], a = i >= bpp ? cur[i - bpp] : 0, b = prev[i], c = i >= bpp ? prev[i - bpp] : 0;
      let v;
      if (f === 0) v = x; else if (f === 1) v = x + a; else if (f === 2) v = x + b; else if (f === 3) v = x + ((a + b) >> 1);
      else { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v = x + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c); }
      cur[i] = v & 255;
    }
    for (let x = 0; x < w; x++) {
      const d = (y * w + x) * 4;
      out[d] = cur[x * bpp]; out[d + 1] = cur[x * bpp + 1]; out[d + 2] = cur[x * bpp + 2]; out[d + 3] = 255;
    }
    prev.set(cur);
  }
  return out;
}

/** CPU stand-in for the GPU atlas (src/fence/atlas.ts) */
class CpuAtlas {
  constructor() { this.confirmed = new Uint8Array(ATLAS_W * ATLAS_H * 4); this.pending = []; }
  reset(base) { baseImage(layout, base, this.confirmed); }
  async loadSnapshot(snap) {
    const b64 = snap.data.slice(snap.data.indexOf(',') + 1);
    this.confirmed.set(decodePng(Buffer.from(b64, 'base64')));
  }
  apply(op) { rasterStroke(this.confirmed, op, layout); }
  setPending(ops) { this.pending = ops; }
  hash() { return hashBytes(this.confirmed); }
}

// ------------------------------------------------------------ mock registry (the multiplayer server's shape)
class MockRegistry {
  constructor() { this.keys = new Map(); this.clients = new Set(); this.now = 0; this.dropped = 0; }
  registerKey(key, spec) { this.keys.set(key, { spec, state: spec.initial }); }
  connect(id) {
    const reg = this;
    const client = {
      id, subs: new Map(), inbox: [],
      get(key) { const k = reg.keys.get(key); return k ? JSON.parse(JSON.stringify(k.state)) : undefined; },
      subscribe(key, cb) {
        const set = client.subs.get(key) ?? client.subs.set(key, new Set()).get(key);
        set.add(cb);
        const v = client.get(key);
        queueMicrotask(() => cb(v)); // initial value, like a join
        return () => set.delete(cb);
      },
      send(key, op) { reg.receive(client, key, JSON.parse(JSON.stringify(op))); },
    };
    this.clients.add(client);
    return client;
  }
  disconnect(c) { this.clients.delete(c); }
  receive(client, key, op) {
    const k = this.keys.get(key);
    if (!k) return;
    // per-client registry cap (maxOpsPerSec), a sliding one-second window
    client.window = (client.window ?? []).filter((t) => this.now - t < 1000);
    if (client.window.length >= k.spec.maxOpsPerSec) { this.dropped++; return; }
    client.window.push(this.now);
    if (!k.spec.validate(op, { id: client.id })) return;
    k.state = k.spec.apply(k.state, op);
    const wire = JSON.stringify(op);
    const admin = op.t !== 's';
    for (const c of this.clients) {
      for (const cb of c.subs.get(key) ?? []) {
        const v = admin ? JSON.parse(JSON.stringify(k.state)) : undefined;
        queueMicrotask(() => cb(v, JSON.parse(wire)));
      }
    }
  }
}

function makeClient(reg, id, clock) {
  const shared = reg.connect(id);
  const atlas = new CpuAtlas();
  const sync = new FenceSync(atlas, shared, { base: DEFAULT_BASE, now: () => clock.t });
  sync.start();
  return { id, shared, atlas, sync, n: 0 };
}

/** a plausible stroke: a short wobbly sweep on one island */
function stroke(client, rnd, extra = {}) {
  const isl = layout.islands[Math.floor(rnd() * layout.islands.length)];
  const r = 4 + Math.floor(rnd() * 20);
  const n = 2 + Math.floor(rnd() * 12);
  let x = isl.x + r + rnd() * (isl.w - 2 * r), y = isl.y + r + rnd() * (isl.h - 2 * r);
  const p = [];
  for (let k = 0; k < n; k++) {
    x = Math.min(isl.x + isl.w - 1, Math.max(isl.x + 1, x + (rnd() - 0.5) * 30));
    y = Math.min(isl.y + isl.h - 1, Math.max(isl.y + 1, y + (rnd() - 0.5) * 10));
    p.push(Math.round(x * PT_SCALE), Math.round(y * PT_SCALE));
  }
  return { t: 's', id: `${client.id}:${++client.n}`, i: isl.id, c: Math.floor(rnd() * 0xffffff), r, p, ts: 0, ...extra };
}
function rng(seed) { return () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296); }

test('two clients painting at once see identical atlases, equal to the server raster; a late joiner matches', async () => {
  const dir = tmp();
  const reg = new MockRegistry();
  const store = register(reg, { dir, now: () => reg.now, adminToken: TOKEN, snapOps: 40, log: () => {} });
  const clock = { t: 0 };
  const a = makeClient(reg, 'alice', clock), b = makeClient(reg, 'bob', clock);
  await flush();
  assert.ok(a.sync.online && b.sync.online, `online ${a.sync.online} ${b.sync.online} ${JSON.stringify(a.sync.stats)}`);
  const rnd = rng(7);
  for (let k = 0; k < 120; k++) {
    reg.now += 260; clock.t += 260; // within the rate limits
    a.sync.paint(stroke(a, rnd));
    b.sync.paint(stroke(b, rnd));
    if (k % 10 === 0) await flush();
  }
  await flush(); await flush();
  await store.idle();
  assert.equal(a.sync.pendingCount, 0);
  assert.equal(b.sync.pendingCount, 0);
  assert.equal(store.state.seq, 240);
  assert.equal(a.atlas.hash(), b.atlas.hash(), 'clients differ');
  assert.equal(a.atlas.hash(), hashBytes(store.raster), 'client differs from server');
  assert.ok(store.state.snap, 'compacted');
  assert.ok(store.state.ops.length < 40);
  const c = makeClient(reg, 'carol', clock);
  await flush(); await flush(); await flush();
  assert.equal(c.atlas.hash(), a.atlas.hash(), 'late joiner differs');
  await store.close();
});

test('restart: the fence persists (snapshot + log replay), and a new client sees the same atlas', async () => {
  const dir = tmp();
  let reg = new MockRegistry();
  let store = register(reg, { dir, now: () => reg.now, adminToken: TOKEN, snapOps: 25, log: () => {} });
  const clock = { t: 0 };
  const a = makeClient(reg, 'alice', clock);
  await flush();
  const rnd = rng(11);
  for (let k = 0; k < 60; k++) { reg.now += 300; clock.t += 300; a.sync.paint(stroke(a, rnd)); }
  await flush(); await store.idle();
  const before = hashBytes(store.raster), seq = store.state.seq;
  assert.equal(a.atlas.hash(), before);
  await store.close();
  // "restart": a new registry and store on the same directory
  reg = new MockRegistry();
  store = register(reg, { dir, now: () => reg.now, adminToken: TOKEN, log: () => {} });
  assert.equal(store.state.seq, seq);
  assert.equal(hashBytes(store.raster), before, 'server raster changed across restart');
  const b = makeClient(reg, 'bob', clock);
  await flush(); await flush();
  assert.equal(b.atlas.hash(), before, 'client after restart differs');
  // and painting continues with fresh sequence numbers
  reg.now += 1000; clock.t += 1000;
  b.sync.paint(stroke(b, rnd));
  await flush();
  assert.equal(store.state.seq, seq + 1);
  await store.close();
});

test('rate limits: a flood is cut to the token buckets; a paced painter is never limited', () => {
  const store = new FenceStore({ dir: tmp(), spec, adminToken: TOKEN, now: () => t, log: () => {} });
  let t = 0;
  const rnd = rng(3);
  const me = { id: 'flood', n: 0 };
  let ok = 0;
  for (let k = 0; k < 200; k++) {
    const op = stroke(me, rnd);
    if (store.validate(op, { id: 'flood' })) { store.apply(op); ok++; }
  }
  assert.ok(ok <= LIMITS.strokeBurst, `flood accepted ${ok}`);
  // a painter at the tool's own pace: one stroke of 6 samples every 200 ms
  const pace = { id: 'pace', n: 0 };
  let okPace = 0;
  for (let k = 0; k < 300; k++) {
    t += 200;
    const op = stroke(pace, rnd);
    op.p = op.p.slice(0, 12);
    if (store.validate(op, { id: 'pace' })) { store.apply(op); okPace++; }
  }
  assert.equal(okPace, 300);
  void SAMPLE_HZ;
});

test('invalid ops are rejected and never reach the log', () => {
  const dir = tmp();
  const store = new FenceStore({ dir, spec, adminToken: TOKEN, log: () => {} });
  const isl = layout.islands[0];
  const good = () => ({ t: 's', id: 'x:1', i: 0, c: 0xff0000, r: 8, p: [(isl.x + 20) * 4, (isl.y + 20) * 4, (isl.x + 40) * 4, (isl.y + 20) * 4] });
  const bad = [
    { ...good(), i: 999 }, { ...good(), c: -1 }, { ...good(), c: 0x1000000 }, { ...good(), r: 1000 }, { ...good(), r: 1 },
    { ...good(), p: [0, 0] }, { ...good(), p: [(isl.x + 20) * 4] }, { ...good(), p: new Array(200).fill((isl.x + 20) * 4) },
    { ...good(), p: [(isl.x + 20.3) * 4, (isl.y + 20) * 4] }, { ...good(), id: '' }, { ...good(), id: 'x'.repeat(100) },
    { ...good(), t: 'nuke' }, null, 'paint', { t: 'repaint' }, { t: 'repaint', token: 'wrong-token-wrong-token' },
    { t: 'rollback', token: TOKEN.slice(0, -1) + 'x', author: 'x' },
  ];
  for (const op of bad) assert.equal(store.validate(op, { id: 'evil' }), false, JSON.stringify(op)?.slice(0, 80));
  assert.equal(fs.existsSync(path.join(dir, 'log.jsonl')), false);
  const op = { ...good(), a: 'spoofed', q: 99, extra: 'x' };
  assert.equal(store.validate(op, { id: 'honest' }), true);
  assert.equal(op.a, 'honest');
  assert.equal(op.extra, undefined);
});

test('admin repaint wipes to a new base coat; the token is never broadcast or logged', async () => {
  const dir = tmp();
  const reg = new MockRegistry();
  const store = register(reg, { dir, now: () => reg.now, adminToken: TOKEN, log: () => {} });
  const clock = { t: 0 };
  const a = makeClient(reg, 'alice', clock), admin = makeClient(reg, 'admin', clock);
  await flush();
  const rnd = rng(5);
  for (let k = 0; k < 10; k++) { reg.now += 300; clock.t += 300; a.sync.paint(stroke(a, rnd)); }
  await flush();
  let seen = null;
  a.shared.subscribe(KEY, (_v, op) => { if (op?.t === 'repaint') seen = op; });
  reg.now += 300;
  admin.shared.send(KEY, { t: 'repaint', token: 'not-the-token-at-all', base: { rail: 0xff0000, post: 0x00ff00 } });
  await flush();
  assert.equal(store.state.epoch, 1, 'repaint without the token');
  reg.now += 300;
  admin.shared.send(KEY, { t: 'repaint', token: TOKEN, base: { rail: 0xc41230, post: 0xffffff } });
  await flush(); await flush();
  assert.equal(store.state.epoch, 2);
  assert.ok(seen && !('token' in seen), 'token broadcast');
  assert.equal(a.atlas.hash(), hashBytes(baseImage(layout, { rail: 0xc41230, post: 0xffffff })));
  assert.equal(a.atlas.hash(), hashBytes(store.raster));
  assert.ok(!fs.readFileSync(path.join(dir, 'log.jsonl'), 'utf8').includes(TOKEN), 'token logged');
  await store.close();
});

test('admin rollback removes an author\'s strokes (rebuilt from the log) and clients reload to match', async () => {
  const dir = tmp();
  const reg = new MockRegistry();
  const store = register(reg, { dir, now: () => reg.now, adminToken: TOKEN, snapOps: 15, log: () => {} });
  const clock = { t: 0 };
  const good = makeClient(reg, 'good', clock), troll = makeClient(reg, 'troll', clock), admin = makeClient(reg, 'admin', clock);
  await flush();
  const rnd = rng(9);
  const goodOps = [];
  for (let k = 0; k < 30; k++) {
    reg.now += 300; clock.t += 300;
    const g = stroke(good, rnd); goodOps.push(g); good.sync.paint(g);
    troll.sync.paint(stroke(troll, rnd));
  }
  await flush(); await store.idle();
  reg.now += 300;
  admin.shared.send(KEY, { t: 'rollback', token: TOKEN, author: 'troll' });
  await flush(); await flush(); await flush();
  const expect = baseImage(layout, DEFAULT_BASE);
  for (const op of goodOps) rasterStroke(expect, op, layout);
  assert.equal(hashBytes(store.raster), hashBytes(expect), 'server raster after rollback');
  assert.equal(good.atlas.hash(), hashBytes(expect), 'client after rollback');
  assert.equal(troll.atlas.hash(), hashBytes(expect));
  // and the rollback survives a restart
  await store.close();
  const again = new FenceStore({ dir, spec, adminToken: TOKEN, log: () => {} });
  assert.equal(hashBytes(again.raster), hashBytes(expect), 'rollback lost on restart');
});

test('offline: with no server the tool paints locally; an unanswered stroke is kept', async () => {
  const atlas = new CpuAtlas();
  const sync = new FenceSync(atlas, null, { base: DEFAULT_BASE });
  sync.start();
  const rnd = rng(1);
  const me = { id: 'solo', n: 0 };
  const ops = [stroke(me, rnd), stroke(me, rnd)];
  for (const op of ops) sync.paint(op);
  const expect = baseImage(layout, DEFAULT_BASE);
  for (const op of ops) rasterStroke(expect, op, layout);
  assert.equal(atlas.hash(), hashBytes(expect));
  // a server that went silent: the pending stroke times out and is kept locally
  const clock = { t: 0 };
  const silent = { get: () => ({ v: 1, epoch: 1, rev: 0, base: DEFAULT_BASE, snap: null, seq: 0, ops: [] }), subscribe: () => () => {}, send: () => {} };
  const atlas2 = new CpuAtlas();
  const s2 = new FenceSync(atlas2, silent, { base: DEFAULT_BASE, now: () => clock.t });
  s2.start();
  await flush();
  const op = stroke(me, rnd);
  s2.paint(op);
  assert.equal(s2.pendingCount, 1);
  clock.t += 5000;
  s2.tick();
  assert.equal(s2.pendingCount, 0);
  assert.equal(s2.stats.keptOffline, 1);
  const e2 = baseImage(layout, DEFAULT_BASE); rasterStroke(e2, op, layout);
  assert.equal(atlas2.hash(), hashBytes(e2));
});
