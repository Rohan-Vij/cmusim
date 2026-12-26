// src/groundWorker.ts without workers: the job runs on this thread, and one that fails says so instead of never settling.
import test from 'node:test';
import assert from 'node:assert/strict';
import { inGroundWorker } from '../groundWorker.ts';

test('no worker: the job runs here', async () => {
  globalThis.Worker = class { constructor() { throw new Error('blocked'); } };
  assert.equal(await inGroundWorker('ground', 20, (j) => j + 1), 21);
});

test('a job that throws here rejects, and the others waiting still finish', async () => {
  const made = [];
  globalThis.Worker = class { constructor() { made.push(this); } postMessage() {} terminate() {} };
  const bad = inGroundWorker('ground', 0, () => { throw new Error('no memory'); }), good = inGroundWorker('contact', 1, (j) => j + 1);
  made[0].onerror({ preventDefault() {} });
  await assert.rejects(bad, /no memory/);
  assert.equal(await good, 2);
});
