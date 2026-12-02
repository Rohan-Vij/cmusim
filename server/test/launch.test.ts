// Public-launch safety, against the real server process where it matters:
// - the display-name filter (data/name_filter.json through src/net/nameFilter.ts): leetspeak, separators, repeats,
//   innocent words; the server turns a blocked hello name into "Guest N" and refuses a blocked rename
// - the Origin allow-list (exact entries and `*` labels) and the proxy client IP (Fly-Client-IP, last XFF hop)
// - the operator API (/admin/, server/src/admin.ts): auth, players, kick, IP ban, Fence repaint / rollback, backups
import assert from 'node:assert/strict';
import fs from 'node:fs';
import type http from 'node:http';
import path from 'node:path';
import { after, describe, test } from 'node:test';
import WebSocket from 'ws';
import { makeNameFilter } from '../../src/net/nameFilter.ts';
import { clientIp, originMatcher } from '../src/server.ts';
import { sleep, startServerProc, tempDir, waitFor, type ServerProc } from './helpers.ts';

const LIST = JSON.parse(fs.readFileSync(new URL('../../data/name_filter.json', import.meta.url), 'utf8'));
const TOKEN = 'test-admin-token-0123456789';
const ORIGIN = 'https://cmusim.com';

const servers: ServerProc[] = [];
const sockets: WebSocket[] = [];
after(async () => {
  for (const s of sockets) { try { s.terminate(); } catch { /* */ } }
  for (const s of servers) await s.kill();
});

/** open a WebSocket with an Origin; resolves 'open' or 'refused' (HTTP upgrade rejected) */
function connect(port: number, origin?: string): Promise<{ ws: WebSocket; result: 'open' | 'refused'; msgs: Record<string, any>[]; closed: () => number | null }> {
  return new Promise((resolve) => {
    const ws = new WebSocket(`ws://127.0.0.1:${port}`, origin ? { origin } : {});
    sockets.push(ws);
    const msgs: Record<string, any>[] = [];
    let code: number | null = null;
    ws.on('message', (d) => { try { msgs.push(JSON.parse(String(d))); } catch { /* */ } });
    ws.on('close', (c) => { code = c; });
    ws.on('open', () => resolve({ ws, result: 'open', msgs, closed: () => code }));
    ws.on('unexpected-response', () => resolve({ ws, result: 'refused', msgs, closed: () => code }));
    ws.on('error', () => resolve({ ws, result: 'refused', msgs, closed: () => code }));
  });
}

async function admin(port: number, method: string, p: string, body?: unknown, token: string | null = TOKEN) {
  const r = await fetch(`http://127.0.0.1:${port}${p}`, {
    method,
    headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...(body ? { 'content-type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await r.text();
  let json: any = null;
  try { json = JSON.parse(text); } catch { /* raw file */ }
  return { status: r.status, json, text };
}

describe('name filter', () => {
  const blocked = makeNameFilter(LIST);
  test('blocks disguised entries', () => {
    for (const n of ['f.u.c.k', 'FUUUCK', 'sh1t', 'a s s', 'B1tchy', 'n1gg3r', 'аss', '$h!t', 'admin']) assert.equal(blocked(n), true, n);
  });
  test('keeps innocent names', () => {
    for (const n of ['Rohan', 'Badminton Bob', 'Scunthorpe FC', 'class act', 'Bass Player', 'Yamashita', 'skyscraper',
      'Fukuoka', 'Player1', 'Peacock', 'Grasshopper', 'Classic Cocktail', 'Guest 12', 'Andrew Carnegie', 'Essex']) {
      assert.equal(blocked(n), false, n);
    }
  });
});

describe('origins and client IP', () => {
  test('origin matcher: exact entries and one-label wildcards', () => {
    const ok = originMatcher(['https://cmusim.com', 'https://cmusim-dev.*.workers.dev', 'https://*-cmusim-dev.*.workers.dev'])!;
    assert.equal(ok('https://cmusim.com'), true);
    assert.equal(ok('https://cmusim-dev.someone.workers.dev'), true);
    assert.equal(ok('https://0f1e2d3c-cmusim-dev.someone.workers.dev'), true);
    assert.equal(ok('https://cmusim-dev.a.b.workers.dev'), false);
    assert.equal(ok('https://evil.com'), false);
    assert.equal(ok('https://cmusim.com.evil.com'), false);
    assert.equal(ok(undefined), false);
    assert.equal(originMatcher([]), null);
  });
  test('proxy client IP: Fly-Client-IP, else the last X-Forwarded-For hop', () => {
    const req = (headers: Record<string, string>) => ({ headers, socket: { remoteAddress: '10.0.0.1' } }) as unknown as http.IncomingMessage;
    assert.equal(clientIp(req({ 'fly-client-ip': '1.2.3.4', 'x-forwarded-for': '9.9.9.9, 1.2.3.4' }), true), '1.2.3.4');
    assert.equal(clientIp(req({ 'x-forwarded-for': '9.9.9.9, 5.6.7.8' }), true), '5.6.7.8');
    assert.equal(clientIp(req({ 'x-forwarded-for': '9.9.9.9' }), false), '10.0.0.1');
  });
});

describe('production-like server', () => {
  test('origins, names, operator API, bans and backups', async () => {
    const data = tempDir('launch');
    const s = await startServerProc({
      dataDir: data, args: ['--origins', `${ORIGIN},https://*-cmusim-dev.*.workers.dev`, '--snapshot-ms', '200'],
      env: { CMUSIM_ADMIN_TOKEN: TOKEN, CMUSIM_BACKUP_DAYS: '2' },
    });
    servers.push(s);

    // Origin: wrong or missing refused, listed and wildcard accepted
    assert.equal((await connect(s.port, 'https://evil.example')).result, 'refused');
    assert.equal((await connect(s.port)).result, 'refused');
    assert.equal((await connect(s.port, 'https://abc123-cmusim-dev.rohan.workers.dev')).result, 'open');
    const a = await connect(s.port, ORIGIN);
    assert.equal(a.result, 'open');

    // a blocked name becomes "Guest N"; a blocked rename is refused with err 'name'
    a.ws.send(JSON.stringify({ t: 'hello', v: 1, name: 'sh1t head' }));
    const w = await waitFor(() => a.msgs.find((m) => m.t === 'welcome'), 5000, 'welcome');
    assert.match(w.name, /^Guest \d+$/);
    a.ws.send(JSON.stringify({ t: 'name', name: 'F U C K' }));
    await waitFor(() => a.msgs.find((m) => m.t === 'err' && m.c === 'name'), 5000, 'name refusal');
    a.ws.send(JSON.stringify({ t: 'name', name: 'Scottie' }));

    // operator API: auth first
    assert.equal((await admin(s.port, 'GET', '/admin/status', undefined, null)).status, 401);
    assert.equal((await admin(s.port, 'GET', '/admin/status', undefined, 'wrong-token-wrong-token')).status, 401);
    const st = await admin(s.port, 'GET', '/admin/status');
    assert.equal(st.status, 200);
    assert.equal(st.json.players, 1);
    let players: { uid: string; name: string }[] = [];
    for (let i = 0; i < 50 && players[0]?.name !== 'Scottie'; i++) {
      players = (await admin(s.port, 'GET', '/admin/players')).json.players;
      if (players[0]?.name !== 'Scottie') await sleep(50);
    }
    assert.equal(players[0].name, 'Scottie');
    assert.equal(players[0].uid, w.uid);

    // the Fence: repaint (a new epoch) and a rollback by author, both through the store and logged
    const rp = await admin(s.port, 'POST', '/admin/fence/repaint', {});
    assert.equal(rp.status, 200);
    assert.equal(rp.json.epoch, 2);
    const rb = await admin(s.port, 'POST', '/admin/fence/rollback', { author: w.uid });
    assert.equal(rb.status, 200);
    assert.equal(rb.json.removed, 0);
    assert.equal((await admin(s.port, 'POST', '/admin/fence/rollback', {})).status, 400);
    const fence = await admin(s.port, 'GET', '/admin/fence');
    assert.equal(fence.json.epoch, 2);

    // backups: list, download, today's copy on the volume
    const list = await admin(s.port, 'GET', '/admin/backup');
    const names = list.json.files.map((f: { name: string }) => f.name);
    assert.ok(names.includes('fence/log.jsonl'), names.join());
    const log = await admin(s.port, 'GET', '/admin/backup/fence/log.jsonl');
    assert.match(log.text, /"repaint"/);
    assert.equal((await admin(s.port, 'GET', '/admin/backup/..%2F..%2Fetc%2Fpasswd')).status, 404);
    const now = await admin(s.port, 'POST', '/admin/backup/now');
    assert.ok(fs.existsSync(path.join(now.json.dir, 'fence', 'log.jsonl')));

    // kick, then an IP ban refuses new connections until lifted
    const k = await admin(s.port, 'POST', '/admin/kick', { uid: w.uid });
    assert.equal(k.json.kicked, 1);
    await waitFor(() => a.closed() === 4009, 5000, 'kick close code');
    const ip = (await connect(s.port, ORIGIN));
    ip.ws.send(JSON.stringify({ t: 'hello', v: 1, name: 'again' }));
    await waitFor(() => ip.msgs.find((m) => m.t === 'welcome'), 5000, 'welcome after kick');
    const who = (await admin(s.port, 'GET', '/admin/players')).json.players[0];
    const ban = await admin(s.port, 'POST', '/admin/ban', { ip: who.ip, hours: 1, note: 'test' });
    assert.ok(ban.json.kicked >= 1); // every connection from that IP, joined or not
    assert.equal((await connect(s.port, ORIGIN)).result, 'refused');
    assert.ok(JSON.parse(fs.readFileSync(path.join(data, 'bans.json'), 'utf8')).ips[who.ip]);
    assert.equal((await admin(s.port, 'POST', '/admin/unban', { ip: who.ip })).json.lifted, true);
    assert.equal((await connect(s.port, ORIGIN)).result, 'open');
  });

  test('no admin token: /admin/ does not exist', async () => {
    const s = await startServerProc({ dataDir: null, env: { CMUSIM_ADMIN_TOKEN: '', FENCE_ADMIN_TOKEN: '' } });
    servers.push(s);
    assert.equal((await admin(s.port, 'GET', '/admin/status')).status, 404);
    assert.equal((await connect(s.port, 'https://anything.example')).result, 'open'); // no --origins: any
  });
});
