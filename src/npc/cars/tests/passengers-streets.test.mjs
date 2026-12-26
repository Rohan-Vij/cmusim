// node --test --test-concurrency=3 src/npc/cars/tests/passengers*.test.mjs   (or npm run test:npc)
// People and turning vehicles at the two streets by the campus.
import test from 'node:test';
import { crossing } from './passengers.mjs';

for (const [at, seconds] of [[[336, -367], 2400], [[246, -45], 2400]])
  test(`people cross in front of turning vehicles at ${at}`, { timeout: 900000 }, (t) => crossing(t, at, seconds));
