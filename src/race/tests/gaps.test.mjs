// The street race's leaderboard numbers (src/race/gaps.ts): node --test src/race/tests/gaps.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Course } from '../core.ts';
import { boardRows, Gaps, gapText, turnList } from '../gaps.ts';
import { findBends, SIGN_TURN } from '../guide.ts';

test('a gap is the time since the one ahead was here, whatever the speeds', () => {
  const g = new Gaps();
  for (let t = 0; t <= 20; t += 0.1) { g.note('a', 20 * t, t); g.note('b', 15 * t, t); }
  assert.ok(Math.abs(g.behind('a', 300, 20) - 5) < 0.05);
  // backing up and coming again changes nothing: the first time counts
  g.note('a', 390, 21); g.note('a', 395, 22);
  assert.ok(Math.abs(g.behind('a', 300, 20) - 5) < 0.05);
  assert.equal(g.behind('nobody', 10, 20), null);
  assert.equal(g.behind('a', 900, 40), null);
  g.clear(); assert.equal(g.behind('a', 300, 20), null);
});

test('the leaderboard keeps the leader and the racers around you', () => {
  assert.deepEqual(boardRows(3, 1, 6), [0, 1, 2]);
  assert.deepEqual(boardRows(8, 0, 4), [0, 1, 2, 3]);
  assert.deepEqual(boardRows(8, 4, 4), [0, 3, 4, 5]);
  assert.deepEqual(boardRows(8, 7, 4), [0, 5, 6, 7]);
  for (let n = 1; n <= 8; n++) for (let me = 0; me < n; me++) for (const max of [4, 6]) {
    const r = boardRows(n, me, max);
    assert.ok(r.includes(me) && r[0] === 0 && r.length === Math.min(n, max) && r.every((x, i) => x < n && (!i || x > r[i - 1])));
  }
});

test('what stands behind a name', () => {
  const run = { status: 'racing', finishMs: null }, done = { status: 'finished', finishMs: 180000 };
  assert.equal(gapText(run, 0, run, null), 'leader');
  assert.equal(gapText(run, 1, run, 2.44), '+2.4');
  assert.equal(gapText(run, 1, run, null), '');
  assert.equal(gapText({ status: 'finished', finishMs: 183250 }, 1, done, null), '+3.3');
  assert.equal(gapText({ status: 'dnf', finishMs: null }, 2, done, 4), 'DNF');
});

test('the street course: every turn onto another street is there, the right way round', () => {
  const c = new Course(JSON.parse(readFileSync(new URL('../../../data/race/street_course.json', import.meta.url), 'utf8')));
  const t = turnList(findBends(c), c.data.sections, SIGN_TURN);
  for (const name of ['Morewood Ave', 'Fifth Ave', 'Bigelow Blvd', 'Tech St', 'Morrison St']) assert.equal(t.filter((q) => q.into === name).length, 1, name);
  assert.ok(t.every((q, i) => !i || q.from >= t[i - 1].to));
});
