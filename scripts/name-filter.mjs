// Check names against the display-name filter (data/name_filter.json, src/net/nameFilter.ts).
//   node scripts/name-filter.mjs "name one" "name two"     prints blocked / ok per name; exit 1 when any is blocked
import fs from 'node:fs';
import { makeNameFilter } from '../src/net/nameFilter.ts';

const list = JSON.parse(fs.readFileSync(new URL('../data/name_filter.json', import.meta.url), 'utf8'));
const blocked = makeNameFilter(list);
let any = false;
for (const name of process.argv.slice(2)) {
  const b = blocked(name);
  any ||= b;
  console.log(`${b ? 'blocked' : 'ok     '}  ${name}`);
}
process.exit(any ? 1 : 0);
