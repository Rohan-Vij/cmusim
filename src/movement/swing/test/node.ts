import { campusTests, runTests, syntheticTests, type Result } from './scenarios';
import { campusWorld, syntheticWorld, type CampusData } from './worlds';

/** Node entry of the swing tests (bundled and run by test/run.mjs): synthetic downtown + campus massing. */
export function runAll(data: CampusData, only?: string): Result[] {
  const filter = <T extends { name: string }>(ts: T[]) => (only ? ts.filter((t) => t.name.includes(only)) : ts);
  const out = runTests(filter(syntheticTests(syntheticWorld())));
  const campus = filter(campusTests(campusWorld(data)));
  if (campus.length) out.push(...runTests(campus));
  return out;
}
