// Shared-state identity and the race key's abuse limits, against the real server process:
// - a session token (issued in 'welcome', sent back in 'hello') keeps a player's uid across reconnects and restarts;
//   a stranger never inherits it (ops are stamped with uids, not reused connection ids)
// - a racer whose player is gone past the grace leaves its race (lobbies of disconnected hosts close)
// - race ops that change nothing are refused, never logged or broadcast; one IP hosts at most RACE.maxRacesPerIp
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { after, describe, test } from 'node:test';
import { RACE } from '../../src/race/core.ts';
import { rawClient, sleep, startServerProc, tempDir, waitFor, type ServerProc } from './helpers.ts';

const servers: ServerProc[] = [];
const sockets: { close(): void }[] = [];
after(async () => {
  for (const c of sockets) { try { c.close(); } catch { /* */ } }
  for (const s of servers) await s.kill();
});

async function server(dataDir: string | null, graceMs = 1500) {
  const s = await startServerProc({ dataDir, args: ['--member-grace-ms', String(graceMs), '--snapshot-ms', '200'] });
  servers.push(s);
  return s;
}

interface RaceView { races: { id: string; host: string; status: string; racers: { id: string; status: string }[] }[] }

async function join(url: string, name: string, tok?: string) {
  const c = await rawClient(url, { t: 'hello', v: 1, name, ...(tok ? { tok } : {}) });
  sockets.push(c);
  const w = await waitFor(() => c.find((m) => m.t === 'welcome'), 5000, `${name} welcome`);
  c.send({ t: 'sub', k: 'race' });
  await waitFor(() => c.find((m) => m.t === 'sv' && m.k === 'race'), 5000, `${name} race value`);
  let r = 0;
  return {
    c, uid: w.uid as string, tok: w.tok as string, id: w.id as number,
    /** send a race op; resolves to 'ok' (its echo) or the reject code */
    async op(o: Record<string, unknown>): Promise<string> {
      const req = ++r;
      c.send({ t: 'op', k: 'race', o, r: req });
      const m = await waitFor(() => c.find((x) => (x.t === 'so' || x.t === 'sr') && x.r === req), 5000, `answer to ${JSON.stringify(o)}`);
      return m.t === 'so' ? 'ok' : m.c;
    },
    race(): RaceView {
      const last = [...c.msgs].reverse().find((m) => (m.t === 'so' || m.t === 'sv') && m.k === 'race' && m.v);
      return last?.v;
    },
  };
}

describe('identity', () => {
  test('a session token keeps the uid across reconnects and restarts; a stranger never inherits a racer', async () => {
    const dir = tempDir('identity');
    let s = await server(dir, 60000);
    let url = `ws://127.0.0.1:${s.port}`;
    const a = await join(url, 'Alice');
    assert.match(a.uid, /^u[0-9a-f]{15}$/);
    assert.ok(a.tok.length >= 22 && !a.uid.includes(a.tok));
    assert.equal(await a.op({ t: 'create', name: 'Alice' }), 'ok');
    const raceId = a.race().races.find((r) => r.host === a.uid)!.id;
    // a second connection presenting the same token while the first is live gets its own identity
    const twin = await join(url, 'Twin', a.tok);
    assert.notEqual(twin.uid, a.uid);
    twin.c.close();
    // hard kill + restart: the lobby persists under Alice's uid
    a.c.close();
    await sleep(400); // the snapshot / log append
    await s.kill();
    s = await server(dir, 60000);
    url = `ws://127.0.0.1:${s.port}`;
    const stranger = await join(url, 'Stranger');
    assert.notEqual(stranger.uid, a.uid);
    assert.equal(await stranger.op({ t: 'start', race: raceId }), 'invalid', 'a stranger cannot start the race of another player');
    assert.equal(stranger.race().races.find((r) => r.id === raceId)?.status, 'lobby');
    const back = await join(url, 'Alice', a.tok);
    assert.equal(back.uid, a.uid, 'the same token gives the same uid after a restart');
    assert.equal(await back.op({ t: 'start', race: raceId }), 'ok');
    assert.equal(back.race().races.find((r) => r.id === raceId)?.status, 'countdown');
  });

  test('a racer gone past the grace leaves: the lobby of a disconnected host closes, a reconnect within it keeps the place', async () => {
    const s = await server(null, 1500);
    const url = `ws://127.0.0.1:${s.port}`;
    const host = await join(url, 'Host');
    const watcher = await join(url, 'Watcher');
    assert.equal(await host.op({ t: 'create', name: 'Host' }), 'ok');
    const id = host.race().races.find((r) => r.host === host.uid)!.id;
    // a blip: back within the grace with the same token, still the host
    host.c.close();
    await sleep(300);
    const again = await join(url, 'Host', host.tok);
    assert.equal(again.uid, host.uid);
    await sleep(2500);
    assert.equal(again.race().races.find((r) => r.id === id)?.status, 'lobby', 'kept through a short disconnect');
    // gone for good: swept out after the grace, the lobby closes
    again.c.close();
    await waitFor(() => watcher.race().races.find((r) => r.id === id)?.status !== 'lobby', 8000, 'lobby closed after the host left');
  });
});

describe('race key limits', () => {
  test('ops that change nothing are refused and never logged; one IP hosts a bounded number of races', async () => {
    const dir = tempDir('race-abuse');
    const s = await server(dir, 60000);
    const url = `ws://127.0.0.1:${s.port}`;
    const a = await join(url, 'Spammer');
    const bystander = await join(url, 'Bystander');
    await sleep(300);
    const log = `${dir}/events.jsonl`;
    const size0 = fs.existsSync(log) ? fs.statSync(log).size : 0;
    const seen0 = bystander.c.msgs.length;
    for (let i = 0; i < 4; i++) assert.equal(await a.op({ t: 'leave', race: `r${900 + i}` }), 'invalid');
    await sleep(300);
    assert.equal(fs.existsSync(log) ? fs.statSync(log).size : 0, size0, 'no-op ops are not logged');
    assert.equal(bystander.c.msgs.slice(seen0).filter((m) => m.t === 'so').length, 0, 'no-op ops are not broadcast');
    // the rate on 'race' is low: a burst gets 'rate'
    const codes: string[] = [];
    for (let i = 0; i < 12; i++) codes.push(await a.op({ t: 'leave', race: 'r1' }));
    assert.ok(codes.includes('rate'), codes.join(','));
    // one IP (every test socket is 127.0.0.1): RACE.maxRacesPerIp live races, then 'create' is refused
    const hosts = [];
    for (let i = 0; i < RACE.maxRacesPerIp + 1; i++) hosts.push(await join(url, `Host${i}`));
    const res = [];
    for (const h of hosts) res.push(await h.op({ t: 'create', name: `Host${res.length}` }));
    assert.deepEqual(res, [...Array(RACE.maxRacesPerIp).fill('ok'), 'invalid']);
  });
});
