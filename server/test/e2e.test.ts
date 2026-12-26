// End-to-end: starts the real server process (node server/index.ts), connects Node clients (the browser
// client code from src/net running on Node's WebSocket, plus raw sockets for abuse cases), and checks sync,
// interpolation, interest management, join/leave, validation, rate limits and persistence across restarts.
// Every server started here is killed in `after` / at the end of its test.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { after, describe, test } from 'node:test';
import * as THREE from 'three';
import { CLOSE } from '../../src/net/protocol.ts';
import { botClient, rawClient, sleep, startServerProc, tempDir, waitFor, type ServerProc } from './helpers.ts';

const servers: ServerProc[] = [];
const cleanups: (() => void)[] = [];
after(async () => {
  for (const c of cleanups) c();
  for (const s of servers) await s.kill();
});

async function server(opts: Parameters<typeof startServerProc>[0]) {
  const s = await startServerProc(opts);
  servers.push(s);
  return s;
}

function bot(url: string, name: string, at?: THREE.Vector3) {
  const b = botClient(url, name, at);
  cleanups.push(() => b.close());
  return b;
}

describe('costumes', () => {
  const LONG = 's4h1d2t3c4b1x1i4r1u1v3w2y1x2e8i5j6l1w7';
  test('a detailed look (docs/WARDROBE.md) reaches the others whole', async () => {
    const s = await server({ dataDir: null });
    const url = `ws://127.0.0.1:${s.port}`;
    const a = bot(url, 'Alice');
    a.client.setCostume(LONG); // before the connection: the hello carries the classic part
    const b = bot(url, 'Bob', new THREE.Vector3(5, 0, 0));
    await waitFor(() => b.client.players.list().find((p) => p.name === 'Alice' && p.costume === LONG), 5000, 'B sees the whole costume');
    const c = bot(url, 'Carol', new THREE.Vector3(5, 0, 0));
    await waitFor(() => c.client.players.list().find((p) => p.costume === LONG), 5000, 'and so does a later one, from the roster');
  });

  test('a server without the longer limit gets the classic part only', async () => {
    const { WebSocketServer } = await import('ws');
    const wss = new WebSocketServer({ port: 0 });
    const got: string[] = [];
    wss.on('connection', (ws) => ws.on('message', (d) => {
      const m = JSON.parse(String(d)) as { t: string; costume?: string };
      if (m.costume) got.push(`${m.t} ${m.costume}`);
      if (m.t === 'hello') ws.send(JSON.stringify({ t: 'welcome', id: 1, uid: 'u', tok: '', name: 'A', ts: 0, hz: 15, send: 15, players: [], limits: { maxPlayers: 1 } }));
    }));
    const a = bot(`ws://127.0.0.1:${(wss.address() as { port: number }).port}`, 'A');
    a.client.setCostume(LONG);
    await waitFor(() => got.length >= 2, 5000, 'hello and costume');
    a.client.setCostume('s1h1');
    await waitFor(() => got.length >= 3, 5000, 'a classic costume');
    assert.deepEqual(got, ['hello s4h1d2t3c4b1', 'costume s4h1d2t3c4b1', 'costume s1h1']);
    a.close();
    wss.close();
  });
});

describe('world sync', () => {
  test('join, names, interpolated movement, interest management, rename, leave', async () => {
    const s = await server({ dataDir: null });
    const url = `ws://127.0.0.1:${s.port}`;
    const a = bot(url, '  Alice <script>  ');
    const b = bot(url, 'Bob', new THREE.Vector3(10, 0, 0));
    const c = bot(url, 'Carol (far)', new THREE.Vector3(1000, 0, 0));
    await waitFor(() => a.client.status === 'online' && b.client.status === 'online' && c.client.status === 'online', 5000, 'three clients online');
    assert.equal(a.client.name, 'Alice script', 'server sanitized the name');

    const aId = String(a.client.id);
    const seenByB = await waitFor(() => b.client.players.get(aId) && b.client.players.list().find((p) => p.id === aId), 3000, 'B sees A');
    assert.equal(seenByB.name, 'Alice script');
    assert.ok(c.client.players.list().find((p) => p.id === aId), 'C (far) still lists A (minimap trickle)');

    // count A's snapshot entries per receiver
    const counts = { b: 0, c: 0 };
    const count = (who: 'b' | 'c') => (m: { t: string; p?: unknown[][] }) => {
      if (m.t === 'S') for (const e of m.p ?? []) if (String(e[0]) === aId) counts[who]++;
    };
    b.client.onMessage(count('b') as never);
    c.client.onMessage(count('c') as never);

    // A runs east at 4 m/s for 2 s; B samples its view of A every 16 ms
    const truth: { t: number; x: number }[] = [];
    const view: { t: number; x: number; anim: string }[] = [];
    const t0 = performance.now();
    await new Promise<void>((resolve) => {
      let last = t0;
      const timer = setInterval(() => {
        const now = performance.now();
        const dt = (now - last) / 1000;
        last = now;
        if (now - t0 < 2000) {
          a.state.position.x += 4 * dt;
          a.state.velocity.set(4, 0, 0);
          a.state.speed = 4;
        } else {
          a.state.velocity.set(0, 0, 0);
          a.state.speed = 0;
        }
        truth.push({ t: now, x: a.state.position.x });
        // interpolate at this look's time (B's own update runs on another timer)
        b.client.players.update(b.client.serverNow(now));
        const p = b.client.players.get(aId);
        if (p) view.push({ t: now, x: p.state.position.x, anim: p.anim });
        if (now - t0 > 2600) { clearInterval(timer); resolve(); }
      }, 16);
    });

    const trueAt = (t: number) => {
      let best = truth[0];
      for (const r of truth) if (Math.abs(r.t - t) < Math.abs(best.t - t)) best = r;
      return best.x;
    };
    // during the run (after a warm-up), B shows A ~100-300 ms in the past, smoothly
    const during = view.filter((v) => v.t > t0 + 700 && v.t < t0 + 1900);
    assert.ok(during.length > 15, `samples ${during.length}`); // 16 ms timer; fewer on a loaded machine
    const lags = during.map((v) => (trueAt(v.t) - v.x) / 4 * 1000);
    lags.sort((p, q) => p - q);
    const median = lags[lags.length >> 1];
    assert.ok(median > 60 && median < 300, `median lag ${median.toFixed(0)} ms`);
    // smooth: the drawn position never moves much faster than the true 4 m/s between two looks
    let maxStep = 0, maxSpeed = 0;
    for (let i = 1; i < during.length; i++) {
      const dx = Math.abs(during[i].x - during[i - 1].x);
      maxStep = Math.max(maxStep, dx);
      maxSpeed = Math.max(maxSpeed, dx / Math.max(0.016, (during[i].t - during[i - 1].t) / 1000));
    }
    assert.ok(maxSpeed < 9, `drawn speed peaked at ${maxSpeed.toFixed(1)} m/s (true 4): no jumps`);
    assert.ok(during.filter((v) => v.anim === 'run').length > during.length * 0.8, 'anim "run" reaches B');
    // after stopping, B converges on A's final position
    const finalX = a.state.position.x;
    const pB = b.client.players.get(aId)!;
    assert.ok(Math.abs(pB.state.position.x - finalX) < 0.05, `settled at ${pB.state.position.x} vs ${finalX}`);
    assert.equal(pB.anim, 'idle');
    // interest management: B (10 m away) gets ~15 Hz, C (1 km away) a slow trickle
    assert.ok(counts.b >= 18, `B got ${counts.b} updates of A`);
    assert.ok(counts.c <= 4, `C got ${counts.c} updates of A`);
    console.log(`  median lag ${median.toFixed(0)} ms, max step ${maxStep.toFixed(3)} m, peak drawn speed ${maxSpeed.toFixed(1)} m/s, updates near/far ${counts.b}/${counts.c}`);

    // rename
    a.client.setName('Alice 2');
    await waitFor(() => b.client.players.get(aId)?.name === 'Alice 2', 2000, 'rename reaches B');

    // join + leave
    let changes = 0;
    b.client.players.onChange(() => changes++);
    const d = bot(url, 'Dave', new THREE.Vector3(5, 0, 5));
    await waitFor(() => d.client.status === 'online', 3000, 'D online');
    const dId = String(d.client.id);
    await waitFor(() => b.client.players.get(dId) && b.client.players.list().some((p) => p.id === dId), 3000, 'B lists D');
    d.close();
    await waitFor(() => !b.client.players.get(dId), 3000, 'B drops D after leave');
    assert.ok(changes >= 2, 'onChange fired for join and leave');
    assert.equal(b.client.players.list().length, 2);
  });

  test('teleports snap; speed limit rejects repeated jumps; bad states are refused', async () => {
    const s = await server({ dataDir: null });
    const url = `ws://127.0.0.1:${s.port}`;
    const r = await rawClient(url);
    await waitFor(() => r.find((m) => m.t === 'welcome'), 3000, 'welcome');
    const st = (x: number) => [x, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0];
    r.send({ t: 's', d: st(0), a: 'idle' });
    // six 500 m jumps in a row: the first three use the teleport burst, then 'speed' errors
    for (let i = 1; i <= 6; i++) r.send({ t: 's', d: st(i * 500), a: 'idle' });
    await waitFor(() => r.find((m) => m.t === 'err' && m.c === 'speed'), 2000, 'speed rejection');
    r.send({ t: 's', d: [1e7, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0], a: 'idle' });
    r.send({ t: 's', d: [0, 0, 0], a: 'idle' });
    await waitFor(() => r.find((m) => m.t === 'err' && m.c === 'state'), 2000, 'state rejection');
    assert.equal(r.closed, null, 'validation errors do not disconnect');
    r.close();
  });
});

describe('limits', () => {
  test('message flood: errors, then disconnect with 4008', async () => {
    const s = await server({ dataDir: null });
    const r = await rawClient(`ws://127.0.0.1:${s.port}`);
    await waitFor(() => r.find((m) => m.t === 'welcome'), 3000, 'welcome');
    for (let i = 0; i < 400; i++) r.send({ t: 'ping', c: i });
    await waitFor(() => r.closed, 3000, 'kick');
    assert.ok(r.find((m) => m.t === 'err' && m.c === 'rate'), 'got a rate error first');
    assert.equal(r.closed!.code, CLOSE.rate);
    const pongs = r.msgs.filter((m) => m.t === 'pong').length;
    assert.ok(pongs >= 70 && pongs <= 100, `answered ${pongs} pings (burst 80)`);
  });

  test('a kicked connection: nothing it already sent is processed, one kick per flood', async () => {
    const s = await server({ dataDir: null });
    const url = `ws://127.0.0.1:${s.port}`;
    const obs = await rawClient(url, { t: 'hello', v: 1, name: 'Observer' });
    await waitFor(() => obs.find((m) => m.t === 'welcome'), 3000, 'observer in');
    obs.send({ t: 'sub', k: 'counter:kick' });
    const k = await rawClient(url, { t: 'hello', v: 1, name: 'Kicked' });
    await waitFor(() => obs.find((m) => m.t === 'join'), 3000, 'join seen');
    // back to back: the bad json kicks; the op and the rename behind it must not apply
    k.send('{bad json');
    k.send({ t: 'op', k: 'counter:kick', o: { add: 5 } });
    k.send({ t: 'name', name: 'StillHere' });
    await waitFor(() => k.closed, 3000, 'kick');
    assert.equal(k.closed!.code, CLOSE.bad);
    await sleep(200);
    assert.ok(!obs.find((m) => m.t === 'name' || m.t === 'so'), 'no rename or op from the kicked socket');
    // a flood logs one kick, not one per buffered message
    const f = await rawClient(url, { t: 'hello', v: 1, name: 'Flooder' });
    await waitFor(() => f.find((m) => m.t === 'welcome'), 3000, 'flooder in');
    for (let i = 0; i < 600; i++) f.send({ t: 'ping', c: i });
    await waitFor(() => f.closed, 3000, 'flood kick');
    await sleep(200);
    const kicks = s.output.join('').split('\n').filter((l) => l.includes('kick #') && l.includes('Flooder'));
    assert.equal(kicks.length, 1, kicks.join('\n'));
    obs.close();
  });

  test('protocol: version mismatch, message before hello, max players', async () => {
    const s = await server({ dataDir: null, args: ['--max-players', '2'] });
    const url = `ws://127.0.0.1:${s.port}`;
    const v = await rawClient(url, { t: 'hello', v: 99 });
    await waitFor(() => v.closed, 3000, 'version close');
    assert.equal(v.closed!.code, CLOSE.version);
    const early = await rawClient(url, { t: 'ping', c: 1 });
    await waitFor(() => early.closed, 3000, 'hello-first close');
    assert.equal(early.closed!.code, CLOSE.bad);
    const p1 = await rawClient(url), p2 = await rawClient(url);
    await waitFor(() => p1.find((m) => m.t === 'welcome') && p2.find((m) => m.t === 'welcome'), 3000, 'two in');
    const p3 = await rawClient(url);
    await waitFor(() => p3.closed, 3000, 'full close');
    assert.equal(p3.closed!.code, CLOSE.full);
    assert.ok(p3.find((m) => m.t === 'full'));
    p1.close(); p2.close();
  });
});

describe('shared state', () => {
  test('validated ops, rate limit, and persistence across hard kills', async () => {
    const dir = tempDir('store');
    let s = await server({ dataDir: dir, args: ['--snapshot-ms', '300'] });
    let url = `ws://127.0.0.1:${s.port}`;
    const a = bot(url, 'Painter');
    const watcher = bot(url, 'Watcher');
    await waitFor(() => a.client.status === 'online' && watcher.client.status === 'online', 5000, 'online');
    const seen: unknown[] = [];
    watcher.client.shared.subscribe('counter:test', (v) => seen.push(v));
    const rejects: string[] = [];
    a.client.shared.onReject((k, code) => rejects.push(`${k}:${code}`));
    a.client.shared.subscribe('counter:test', () => {});
    await waitFor(() => a.client.shared.get('counter:test') === 0, 2000, 'initial value');
    for (const add of [5, 5, 5]) a.client.shared.send('counter:test', { add });
    a.client.shared.send('counter:test', { add: 1000 }); // invalid
    a.client.shared.send('counter:test', { add: 1, evil: true }); // invalid
    a.client.shared.send('nope', { add: 1 }); // unknown key
    await waitFor(() => watcher.client.shared.get('counter:test') === 15, 2000, 'watcher sees 15');
    await waitFor(() => rejects.length >= 3, 2000, 'rejections');
    assert.deepEqual(rejects.sort(), ['counter:test:invalid', 'counter:test:invalid', 'nope:unknown-key']);
    assert.deepEqual(seen.slice(-4), [0, 5, 10, 15]);

    // per-key op rate (10/s, burst 20): 30 at once -> some 'rate'
    for (let i = 0; i < 30; i++) a.client.shared.send('counter:burst', { add: 1 });
    await waitFor(() => rejects.includes('counter:burst:rate'), 2000, 'op rate limit');

    // hard kill right after an acknowledged op: the op was in events.jsonl before it was broadcast
    a.client.shared.send('counter:test', { add: 7 });
    await waitFor(() => watcher.client.shared.get('counter:test') === 22, 2000, '22');
    await s.kill();
    await waitFor(() => watcher.client.status !== 'online', 3000, 'clients notice');
    assert.ok(fs.existsSync(`${dir}/events.jsonl`));

    // restart 1: replays the event log (the snapshot may be older)
    s = await server({ dataDir: dir, port: s.port, args: ['--snapshot-ms', '300'] });
    url = `ws://127.0.0.1:${s.port}`;
    // the existing clients reconnect by themselves (backoff 1 s) and resubscribe
    await waitFor(() => watcher.client.status === 'online', 8000, 'watcher reconnected');
    await waitFor(() => watcher.client.shared.get('counter:test') === 22, 3000, 'value after restart 1');
    // a burst of ops, then wait for a snapshot, then more ops, then kill again
    await waitFor(() => a.client.status === 'online', 8000, 'a reconnected');
    a.client.shared.send('counter:test', { add: 3 });
    await waitFor(() => watcher.client.shared.get('counter:test') === 25, 2000, '25');
    await sleep(700); // > snapshot period: state.json now holds 25
    const snap = JSON.parse(fs.readFileSync(`${dir}/state.json`, 'utf8'));
    assert.equal(snap.values['counter:test'], 25);
    a.client.shared.send('counter:test', { add: -4 });
    await waitFor(() => watcher.client.shared.get('counter:test') === 21, 2000, '21');
    await s.kill();

    // restart 2: snapshot (25) + replay of the newer op (-4)
    s = await server({ dataDir: dir, args: ['--snapshot-ms', '300'] });
    const fresh = await rawClient(`ws://127.0.0.1:${s.port}`);
    await waitFor(() => fresh.find((m) => m.t === 'welcome'), 3000, 'welcome');
    fresh.send({ t: 'sub', k: 'counter:test' });
    const sv = await waitFor(() => fresh.find((m) => m.t === 'sv' && m.k === 'counter:test'), 3000, 'value after restart 2');
    assert.equal(sv.v, 21);
    assert.ok(s.output.join('').includes('events replayed'), 'server reported the replay');
    fresh.close();
    // the event log is append-only history
    const lines = fs.readFileSync(`${dir}/events.jsonl`, 'utf8').trim().split('\n').map((l) => JSON.parse(l));
    assert.ok(lines.length >= 6);
    assert.ok(lines.every((l, i) => i === 0 || l.seq > lines[i - 1].seq), 'seq strictly increasing');

    // a torn last line (crash mid-append): the next acknowledged op still survives the restart after it
    await s.kill();
    fs.appendFileSync(`${dir}/events.jsonl`, '{"seq":99,"ts":"x","k":"counter:te');
    const slow = ['--snapshot-ms', '60000']; // values come from the log replay, not a snapshot
    s = await server({ dataDir: dir, args: slow });
    const w = await rawClient(`ws://127.0.0.1:${s.port}`);
    await waitFor(() => w.find((m) => m.t === 'welcome'), 3000, 'welcome after torn line');
    w.send({ t: 'op', k: 'counter:test', o: { add: 1 }, r: 1 });
    const ack = await waitFor(() => w.find((m) => m.t === 'so' && m.r === 1), 3000, 'ack after torn line');
    assert.equal(ack.v, 22);
    w.close();
    await s.kill();
    s = await server({ dataDir: dir, args: slow });
    const r4 = await rawClient(`ws://127.0.0.1:${s.port}`);
    await waitFor(() => r4.find((m) => m.t === 'welcome'), 3000, 'welcome after second kill');
    r4.send({ t: 'sub', k: 'counter:test' });
    const sv4 = await waitFor(() => r4.find((m) => m.t === 'sv' && m.k === 'counter:test'), 3000, 'value after torn line');
    assert.equal(sv4.v, 22, 'the op acknowledged after a torn line survived');
    const tail = fs.readFileSync(`${dir}/events.jsonl`, 'utf8');
    assert.ok(tail.endsWith('\n') && tail.trim().split('\n').every((l) => JSON.parse(l)), 'every log line parses');
    r4.close();
  });

  test('key spray: per-connection op rate, bounded key families, no keys from subscribing', async () => {
    const dir = tempDir('spray');
    const s = await server({ dataDir: dir, args: ['--snapshot-ms', '200'] });
    const url = `ws://127.0.0.1:${s.port}`;
    const sp = await rawClient(url, { t: 'hello', v: 1, name: 'Sprayer' });
    await waitFor(() => sp.find((m) => m.t === 'welcome'), 3000, 'welcome');
    // subscribing to unwritten keys stores nothing; past 32 subscriptions they are refused
    for (let i = 0; i < 40; i++) sp.send({ t: 'sub', k: `counter:sub${i}` });
    await waitFor(() => sp.msgs.filter((m) => m.t === 'sv' || m.t === 'sr').length >= 40, 3000, 'sub answers');
    assert.equal(sp.msgs.filter((m) => m.t === 'sv').length, 32);
    assert.equal(sp.msgs.filter((m) => m.t === 'sr' && m.c === 'limit').length, 8);
    const answers = (from: number) => sp.msgs.filter((m) => (m.t === 'so' || m.t === 'sr') && typeof m.r === 'number' && m.r >= from);
    await sleep(2100); // the message bucket (40/s, burst 80) refills
    // one op bucket across keys (30/s, burst 60): 4 keys x 20 (their own bursts) still runs out at about 60
    for (let i = 0; i < 80; i++) sp.send({ t: 'op', k: `counter:spray${i % 4}`, o: { add: 1 }, r: i });
    await waitFor(() => answers(0).length >= 80, 3000, 'op answers');
    const rate = answers(0).filter((m) => m.t === 'sr' && m.c === 'rate').length;
    assert.ok(rate >= 15 && rate <= 20, `connection-wide rate limit (${rate} of 80 refused)`);
    await sleep(2100);
    // a new name per op: the family cap (16 counters, 4 exist) and the keys-per-connection cap (32) hold
    for (let i = 4; i < 74; i++) sp.send({ t: 'op', k: `counter:spray${i}`, o: { add: 1 }, r: 100 + i });
    await waitFor(() => answers(100).length >= 70, 3000, 'second answers');
    assert.equal(answers(100).filter((m) => m.t === 'so').length, 12, 'family cap');
    assert.equal(answers(100).filter((m) => m.t === 'sr' && m.c === 'limit').length, 58);
    await sleep(500); // > snapshot period
    const snap = JSON.parse(fs.readFileSync(`${dir}/state.json`, 'utf8'));
    const keys = Object.keys(snap.values);
    assert.equal(keys.length, 16, keys.join(','));
    assert.ok(keys.every((k) => k.startsWith('counter:spray')), 'only written keys are stored');
    sp.close();
  });
});

describe('client resilience', () => {
  test('offline mode: no server, one log line, no errors', async () => {
    // a port nothing listens on
    const b = bot('ws://127.0.0.1:9', 'Solo');
    await sleep(4500);
    assert.notEqual(b.client.status, 'online');
    assert.equal(b.client.players.list().length, 0);
    const unreachable = b.logs.filter((l) => l.includes('unreachable'));
    assert.ok(unreachable.length <= 1, `logged: ${b.logs.join(' | ')}`);
    // shared state works locally with a reducer while offline
    b.client.shared.reducer('counter:*', (s, op) => ((s as number) ?? 0) + (op as { add: number }).add);
    b.client.shared.subscribe('counter:x', () => {});
    b.client.shared.send('counter:x', { add: 2 });
    assert.equal(b.client.shared.get('counter:x'), 2);
    b.close();
  });
});
