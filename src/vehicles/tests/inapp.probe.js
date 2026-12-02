// In-app buggy check, run inside the real app (terrain, ColliderSet, streets) by scripts/probe.mjs:
//   node scripts/probe.mjs "x=310&y=-430&heading=200" "$(cat src/vehicles/tests/inapp.probe.js)" --port 5194
// It loads the vehicles chunk the way src/main.ts will, on today's first-person Player (legacy path), and steps
// player.update(1/60) + buggies.update(1/60) in loops. Returns a JSON report; `ok` is true when every check passed.
const c = window.cmusim;
const m = await import('/src/vehicles/index.ts');
const streets = await (await fetch('/data/streets.json')).json();
await c.player.collider?.ready;
const sys = m.createBuggySystem({
  scene: c.scene, camera: c.camera, terrain: c.terrain, collider: () => c.player.collider, streets, player: c.player,
});
await sys.preload();
const checks = {};
const step = (n, fn) => { for (let i = 0; i < n; i++) { c.player.update(1 / 60); sys.update(1 / 60); fn?.(i); } };
const r2 = (v) => Math.round(v * 100) / 100;

// --- Tech Street (the buggy course's Hill 1/2): find its downhill end
const tech = streets.roads.filter((r) => r.name === 'Tech Street').sort((a, b) => b.path.length - a.path.length)[0];
const [ax, ay] = tech.path[0], [bx, by] = tech.path[tech.path.length - 1];
const ha = c.terrain.heightAt(ax, ay), hb = c.terrain.heightAt(bx, by);
const [tx, ty, lx, ly] = ha > hb ? [ax, ay, bx, by] : [bx, by, ax, ay];     // top, low
const len = Math.hypot(lx - tx, ly - ty);
// stand 25 % of the way down, looking downhill (compass heading)
const sx = tx + (lx - tx) * 0.25, sy = ty + (ly - ty) * 0.25;
const heading = (Math.atan2(lx - tx, ly - ty) * 180) / Math.PI;
c.teleport(sx, sy, heading);
step(5);
checks.techStreet = { top: r2(Math.max(ha, hb)), low: r2(Math.min(ha, hb)), length: r2(len), grade: r2(Math.abs(ha - hb) / len) };

// --- spawn in front (B)
const h = sys.spawnInFront();
checks.spawn = { ok: !!h, placement: sys.lastPlacement, variant: h?.variant };
if (!h) return { ok: false, checks };
const b = h.body;
const roadDir = Math.atan2(-(lx - tx), (ly - ty));   // three yaw of the road direction (downhill)
checks.spawn.alignedWithRoad = Math.abs(Math.sin(b.yaw - roadDir)) < 0.05;
step(30);
checks.spawn.heldByParkingBrake = Math.abs(b.v) < 1e-3;

// --- enter (E): walk next to it first
const toBuggy = Math.hypot(b.pos.x - c.player.feet.x, b.pos.z - c.player.feet.z);
checks.enter = { distanceBefore: r2(toBuggy), nearest: !!sys.nearest() };
const entered = sys.enterNearest();
checks.enter.entered = entered && sys.driving === h;
// downhill along the road: release and let it roll, steering lightly to stay on the road, a push to start
const keys = sys.keys;
keys.add('KeyW');
let vmax = 0, impacts = 0, bumps = 0, scrape = 0, airborne = 0;
const z0 = b.odometer;
step(120);
keys.delete('KeyW');
step(60 * 12, () => {
  vmax = Math.max(vmax, b.v);
  impacts = Math.max(impacts, b.events.impact);
  bumps = Math.max(bumps, b.events.bump);
  scrape = Math.max(scrape, b.events.scrape);
  if (!b.grounded) airborne++;
  // a simple lane keeper: steer toward the road's centre line ahead
  const fx = -Math.sin(b.yaw), fz = -Math.cos(b.yaw);
  const ahead = { x: b.pos.x + fx * 6, y: -(b.pos.z + fz * 6) };
  const t = Math.max(0, Math.min(1, ((ahead.x - tx) * (lx - tx) + (ahead.y - ty) * (ly - ty)) / (len * len)));
  const cx = tx + (lx - tx) * t, cy = ty + (ly - ty) * t;
  const want = Math.atan2(-(cx - b.pos.x), -(-cy - b.pos.z));
  const err = Math.atan2(Math.sin(want - b.yaw), Math.cos(want - b.yaw));
  keys.delete('KeyA'); keys.delete('KeyD');
  if (err > 0.02) keys.add('KeyA'); else if (err < -0.02) keys.add('KeyD');
});
keys.delete('KeyA'); keys.delete('KeyD');
checks.roll = {
  distance: r2(b.odometer - z0), vmaxKmh: r2(vmax * 3.6), speedNowKmh: r2(b.v * 3.6), impacts: r2(impacts), bumps: r2(bumps),
  scrapeCm: r2(scrape * 100), airborneFrames: airborne, tipped: b.tipped,
  playerFollows: Math.hypot(c.player.feet.x - b.pos.x, c.player.feet.z - b.pos.z) < 1e-6,
  cameraBehindLow: c.camera.position.y - b.pos.y < 1.6,
};
// brake to a stop
keys.add('KeyS');
step(60 * 8);
keys.delete('KeyS');
checks.brake = { stopped: Math.abs(b.v) < 1e-3 };

// --- exit (E)
sys.exit();
const fx = c.player.feet;
checks.exit = {
  driving: sys.driving, mode: c.player.fly ? 'fly' : 'walk',
  besideBuggy: r2(Math.hypot(fx.x - b.pos.x, fx.z - b.pos.z)),
  parked: b.brakeHold && !b.occupied,
};
step(30);
checks.exit.stillParked = Math.abs(b.v) < 1e-3;

// --- a building: aim a buggy at the nearest wall the camera ray finds and send it at 12 m/s
// --- a building: from the parked buggy, find a wall 15-40 m away and send a buggy at it at 12 m/s (curbs off, so only
// the ColliderSet can stop it)
const solid = { ...sys.world, curbs: null, bodies: [] };
let target = null;
for (let a = 0; a < 72 && !target; a++) {
  const yaw = (a / 72) * Math.PI * 2;
  const o = b.pos.clone(); o.y += 0.3;
  const d = o.clone().set(-Math.sin(yaw), 0, -Math.cos(yaw));
  const hit = solid.raycast(o, d, 40);
  if (hit && hit.distance > 15 && Math.abs(hit.normal.y) < 0.3) {
    // the whole run must be clear at both probe heights, and the ground gentle
    const o2 = o.clone(); o2.y = b.pos.y + 0.1;
    const low = solid.raycast(o2, d, 40);
    if (low && Math.abs(low.distance - hit.distance) < 0.5) target = { yaw, distance: Math.min(hit.distance, low.distance), cls: hit.object?.name };
  }
}
checks.building = { found: !!target };
if (target) {
  const t2 = sys.spawnBuggy({ x: b.pos.x, z: b.pos.z }, target.yaw, 'viper');
  sys.remove(h);                       // the first buggy sat where this one starts
  const tb = t2.body;
  const start = tb.pos.clone();
  tb.brakeHold = false; tb.occupied = true; tb.v = 12;
  const dir = start.clone().set(-Math.sin(target.yaw), 0, -Math.cos(target.yaw));
  let maxAlong = -Infinity, imp = 0, impAt = null, crossed = 0, noseIn = 0;
  const prev = start.clone(), a = start.clone(), d2 = start.clone();
  for (let i = 0; i < 300; i++) {
    prev.copy(tb.pos);
    tb.step(1 / 60, { steer: 0, brake: 0, push: 0 }, solid);
    t2.sync();
    const along = (tb.pos.x - start.x) * dir.x + (tb.pos.z - start.z) * dir.z + tb.spec.length / 2;
    maxAlong = Math.max(maxAlong, along);
    if (tb.events.impact > imp) { imp = tb.events.impact; impAt = along; }
    // tunnelling: did the centre cross a surface this step, or is the nose tip behind one?
    a.set(prev.x, tb.pos.y + 0.3, prev.z);
    d2.set(tb.pos.x - prev.x, 0, tb.pos.z - prev.z);
    const ln = d2.length();
    if (ln > 1e-6 && solid.raycast(a, d2.divideScalar(ln), ln)) crossed++;
    a.set(tb.pos.x, tb.pos.y + 0.3, tb.pos.z);
    d2.set(-Math.sin(tb.yaw), 0, -Math.cos(tb.yaw));
    if (solid.raycast(a, d2, tb.spec.length / 2 - 0.02)) noseIn++;
  }
  checks.building = {
    found: true, wallDistance: r2(target.distance), hitMesh: target.cls, noseMaxAlong: r2(maxAlong), impact: r2(imp), impactAt: impAt && r2(impAt),
    centreCrossings: crossed, noseInsideSteps: noseIn,
    stoppedAtWall: crossed === 0 && noseIn === 0 && imp > 1 && impAt != null && Math.abs(impAt - target.distance) < 1,
  };
}

checks.curbs = sys.world.curbs?.count ?? 0;
checks.programs = c.renderer.info.programs?.length;
const ok = checks.spawn.ok && checks.spawn.alignedWithRoad && checks.spawn.heldByParkingBrake && checks.enter.entered &&
  checks.roll.distance > 20 && checks.roll.playerFollows && checks.brake.stopped && checks.exit.driving === null &&
  checks.exit.besideBuggy > 0.5 && checks.exit.besideBuggy < 3 && checks.exit.stillParked && (!target || checks.building.stoppedAtWall);
window.__buggies = sys;
return { ok, checks };
