// Shared-state key 'race': buggy race lobbies, countdown, server-timed checkpoints, finish order, leaderboard.
//
// Wiring (server/, D1 multiplayer):   import { register } from './keys/race.mjs';  register(registry);
// `registry.registerKey(key, { initial, validate(op, client), apply(state, op), maxOpsPerSec, persist })`.
//
// The rules are src/race/core.ts, the same code the browser runs for the offline time trial; Node (>= 22.18 / 23.6)
// strips its types on import. validate() stamps each op with the sender (client.id) and the server time, so
// apply() is server-authoritative: splits are server clock minus the go signal, never client-reported times.
// If the registry hands apply() a copy of the op instead of the one validate() saw, it should pass the client as
// apply's third argument (the stamp is then rebuilt from it and the current time).
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Course, raceKey } from '../../src/race/core.ts';

const COURSE_JSON = fileURLToPath(new URL('../../data/race/course.json', import.meta.url));

/** The course the server times against (data/race/course.json, built by data/race/build_course.py). */
export function loadCourse(path = COURSE_JSON) {
  return new Course(JSON.parse(readFileSync(path, 'utf8')));
}

/** Registers the 'race' key. `clock` is injectable for tests. Returns the key definition. */
export function register(registry, { course = loadCourse(), clock = Date.now } = {}) {
  const def = raceKey(course, clock);
  registry.registerKey('race', def);
  return def;
}

export default register;
