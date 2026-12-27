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
import { Course, RACE, raceKey } from '../../src/race/core.ts';

const COURSE_JSON = fileURLToPath(new URL('../../data/race/course.json', import.meta.url));

const STREET_JSON = fileURLToPath(new URL('../../data/race/street_course.json', import.meta.url));

/** The race car's street race (src/race/street.ts): the same rules on its own course, under its own key and leaderboard. */
export function registerStreet(registry, { course = loadCourse(STREET_JSON), clock = Date.now } = {}) {
  return register(registry, { course, clock, key: 'street-race' });
}

/** The course the server times against (data/race/course.json, built by data/race/build_course.py). */
export function loadCourse(path = COURSE_JSON) {
  return new Course(JSON.parse(readFileSync(path, 'utf8')));
}

/**
 * Registers the 'race' key. `clock` is injectable for tests. Returns the key definition.
 *
 * On top of the shared rules: one IP hosts at most RACE.maxRacesPerIp live races (so a few sockets can't fill the
 * global list), judged by the IP each host last sent from (in memory: after a restart, hosts that don't come back are
 * swept out by the World anyway).
 */
export function register(registry, { course = loadCourse(), clock = Date.now, key = 'race' } = {}) {
  const def = raceKey(course, clock);
  /** identity -> the IP it last sent an op from */
  const ipOf = new Map();
  const validate = (op, client, state) => {
    if (!def.validate(op, client, state)) return false;
    const ip = client?.ip;
    if (!ip) return true;
    if (op.t === 'create') {
      let hosted = 0;
      for (const r of state?.races ?? []) {
        if (r.status !== 'finished' && r.host !== op.by && ipOf.get(r.host) === ip) hosted++;
      }
      if (hosted >= RACE.maxRacesPerIp) return false;
    }
    ipOf.set(op.by, ip);
    if (ipOf.size > 4096) ipOf.delete(ipOf.keys().next().value);
    return true;
  };
  const spec = { ...def, validate };
  registry.registerKey(key, spec);
  return spec;
}

export default register;
