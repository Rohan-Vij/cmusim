// A lost graphics context reloads the page where the player was, at most once a minute (src/app/contextLoss.ts).
import test from 'node:test';
import assert from 'node:assert/strict';
import { installContextLoss, poseUrl, reloadDelay } from '../app/contextLoss.ts';

test('the URL keeps the position and every other flag', () => {
  const u = new URL(poseUrl('https://a.test/?quality=low&place=quad&fly#h', { x: 1.26, y: -3, heading: -90, pitch: 4.6 }));
  assert.equal(u.search, '?quality=low&x=1.3&y=-3.0&heading=270&pitch=5');
  assert.equal(u.hash, '#h');
  assert.equal(new URL(poseUrl('https://a.test/', { x: 0, y: 0, heading: 0, pitch: 0, alt: 40 })).searchParams.get('alt'), '40.0');
  assert.equal(poseUrl('https://a.test/?x=5', null), 'https://a.test/?x=5');
  assert.equal(poseUrl('https://a.test/', { x: NaN, y: 0, heading: 0, pitch: 0 }), 'https://a.test/');
});

test('waits: a few seconds, none once it is back, a minute after the last reload', () => {
  assert.equal(reloadDelay(100000, 100000, 0, false), 5000);
  assert.equal(reloadDelay(101000, 100000, 0, true), 0);
  assert.equal(reloadDelay(100000, 100000, 80000, true), 40000);
});

test('one message, one reload, only while the tab is looked at', (t) => {
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'], now: 1e9 });
  const store = new Map(), went = [], notes = [], doc = new EventTarget();
  doc.hidden = false;
  doc.createElement = () => ({ setAttribute() {} });
  doc.body = { append: (n) => notes.push(n) };
  globalThis.document = doc;
  globalThis.sessionStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) };
  globalThis.location = { href: 'https://a.test/', replace: (u) => went.push(u) };
  const load = () => { const c = new EventTarget(); installContextLoss(c, () => ({ x: 7, y: 8, heading: 0, pitch: 0 })); return c; };

  let c = load();
  const lost = new Event('webglcontextlost', { cancelable: true });
  c.dispatchEvent(lost);
  assert.ok(lost.defaultPrevented);
  assert.equal(notes.length, 1);
  t.mock.timers.tick(4900);
  assert.equal(went.length, 0);
  t.mock.timers.tick(200);
  assert.equal(went.length, 1);
  assert.match(went[0], /x=7\.0&y=8\.0/);

  // lost again right after: not before the minute is over, restored or not; and not in a hidden tab
  c = load();
  c.dispatchEvent(new Event('webglcontextlost', { cancelable: true }));
  c.dispatchEvent(new Event('webglcontextrestored'));
  t.mock.timers.tick(50000);
  assert.equal(went.length, 1);
  doc.hidden = true;
  t.mock.timers.tick(20000);
  assert.equal(went.length, 1);
  doc.hidden = false;
  doc.dispatchEvent(new Event('visibilitychange'));
  assert.equal(went.length, 2);
});
