// node src/npc/people/tests/trace.mjs <out.png> [mini|real] [x,y] [metres] [seconds] [hour] [rain 0..1] [cars]
// Plan view of the last 40 s of everybody's walk (a dot a second; black: where they are now, red: facing), and what the rules saw.
import { ENV, miniCampus, realCampus, summary, trace } from './world.mjs';
const [out, which = 'mini', at, metres = '160', secs = '150', hour = '12.2', rain = '0', cars] = process.argv.slice(2);
const world = which === 'real' ? realCampus() : miniCampus();
if (!world) { console.error('no npc_nav.json'); process.exit(1); }
if (at) world.center = at.split(',').map(Number);
const r = trace(world, { seconds: +secs, env: ENV({ hour: +hour, rain: +rain, wet: +rain }), cars: cars === 'cars' }, out, +metres);
console.log(JSON.stringify(summary(r)));
if (r.saw.popList.length) console.log(JSON.stringify(r.saw.popList.slice(0, 12)));
if (r.saw.worstWall.length) console.log(JSON.stringify(r.saw.worstWall.slice(0, 12)));
