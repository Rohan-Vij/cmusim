// node --test --test-concurrency=3 src/npc/cars/tests/passengers*.test.mjs   (or npm run test:npc)
// People and turning vehicles, the longest place on its own.
import test from 'node:test';
import { crossing } from './passengers.mjs';

for (const [at, seconds] of [[[-340, -88], 4800]])
  test(`people cross in front of turning vehicles at ${at}`, { timeout: 900000 }, (t) => crossing(t, at, seconds));
