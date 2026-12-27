// The line a 12 m bus takes round every corner of the bus routes: tries wider lines (Swing, src/npc/cars/tracks.ts) and
// keeps the one whose wheels stay off the kerbs of streets.json and whose body clears poles and trunks. Run it when
// npc_nav.json, the kerbs or the routes change; the result goes into the `corners` of public/data/bus_routes.json.
// And how far over to the kerb a bus comes at every stop, by the same rules (`bays`).
//   node scripts/bus-corners.mjs [--dry]
import fs from 'node:fs';
import { bays, corners } from '../src/npc/cars/tests/buses.mjs';

const file = 'public/data/bus_routes.json', data = JSON.parse(fs.readFileSync(file, 'utf8'));
data.corners = corners(data, (line) => console.log(line));
data.bays = bays(data, (line) => console.log(line));
if (!process.argv.includes('--dry')) fs.writeFileSync(file, JSON.stringify(data));
console.log(`${data.corners.length} corners, ${Object.keys(data.bays).length} stops`);
