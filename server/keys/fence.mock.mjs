// Test helpers for the Fence's shared key (used by server/keys/fence.test.mjs and src/fence/test/browser.test.mjs):
// a mock of the multiplayer server's shared-state registry and a PNG decoder for snapshot checks.
import zlib from 'node:zlib';

// ------------------------------------------------------------ PNG decode (any filter, RGB/RGBA 8-bit)
export function decodePng(buf) {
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

// ------------------------------------------------------------ mock registry (the multiplayer server's shape)
export class MockRegistry {
  constructor() { this.keys = new Map(); this.clients = new Set(); this.now = 0; this.dropped = 0; }
  registerKey(key, spec) { this.keys.set(key, { spec, state: spec.initial }); }
  /** a client; `deliver(value, op)` replaces local callbacks (e.g. a browser page) */
  connect(id, deliver = null) {
    const reg = this;
    const client = {
      id, subs: new Map(), deliver,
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
      if (c.deliver) { c.deliver(admin ? JSON.parse(JSON.stringify(k.state)) : undefined, JSON.parse(wire)); continue; }
      for (const cb of c.subs.get(key) ?? []) {
        const v = admin ? JSON.parse(JSON.stringify(k.state)) : undefined;
        queueMicrotask(() => cb(v, JSON.parse(wire)));
      }
    }
  }
}

