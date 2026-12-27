// The page of mix.browser.mjs: the real engine and world on an OfflineAudioContext, over made-up scenes.
import { env } from '../../env.ts';
import { Bank } from '../bank.ts';
import { startAudio } from '../index.ts';
import { SOUNDS } from '../sounds.ts';
import pack from '../pack.json';
import { Vector3 } from 'three';
import { BuggyBody } from '../../vehicles/physics.ts';
import { RACECAR } from '../../vehicles/specs.ts';

const RATE = 48000, STEP = 1 / 30;
const CARS = [{ kind: 'car', id: 'sedan' }, { kind: 'car', id: 'suv' }, { kind: 'bus', id: 'bus' }, { kind: 'bike', id: 'scooter' }];
const calm = { weather: 'clear', precipitation: 'none', precipIntensity: 0, wetness: 0, snowCover: 0, lightning: 0, sunElevation: 35, temperatureC: 18 };

/** a world the engine can read: everything still and empty until a scene moves it */
function world() {
  const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; m[13] = 1.65;
  const n = 40, f = () => new Float64Array(n), places = { x: f(), y: f(), z: f(), hx: f(), hy: f(), id: new Int32Array(n).fill(-1) };
  const state = { position: { x: 0, y: 0, z: 0 }, velocity: { x: 0, y: 0, z: 0 }, grounded: true, mode: 'walk', speed: 0, heading: 0, pitch: 0 };
  const w = {
    cls: 'sidewalk', gait: null, phase: 0, people: [], walkers: [],
    camera: { matrixWorld: { elements: m } },
    player: { feet: state.position, state, modeId: 'walk', fly: false, motor: { crouching: false } },
    avatar: { avatar: { get gait() { return w.gait; }, get gaitPhase() { return w.phase; } } },
    terrain: { heightAt: () => 0, ground: { classAt: () => w.cls } },
    atmosphere: { cloudBase: 900 },
    buggies: { buggies: [], driving: null }, fence: { tool: { equipped: false, spraying: false } }, swing: { mode: { phase: 'free' } }, players: null,
    npc: { parts: { cars: { sim: { cars: [] }, places }, people: {
      near: (x, y, r, out) => { w.people.forEach((p, i) => { out[i] = p; }); return w.people.length; },
      walkers: (x, z, r, add) => { for (const p of w.walkers) add(p.uid, p.x, 0, p.z, p.phase, p.speed); },
    } } },
    car(k, type, x, y, hx, hy, v) { places.x[k] = x; places.y[k] = y; places.hx[k] = hx; places.hy[k] = hy; places.id[k] = k; w.npc.parts.cars.sim.cars.push({ id: k, slot: k, v, a: 0, look: k * 37, honk: 0, doors: 0, type }); },
    places,
    ear(x, y, z) { m[12] = x; m[13] = y; m[14] = z; },
  };
  return w;
}
const walk = (w, dt, gait, v) => { w.gait = gait; w.phase = (w.phase + (dt * (v / (gait === 'run' ? 6 : 2.6))) / 0.6667) % 1; w.player.state.speed = v; };
const traffic = (w) => { [[-60, -7, 1, 12], [-95, -7, 1, 13], [80, -10.5, -1, 11], [120, -10.5, -1, 13], [-140, -7, 1, 10], [30, -7, 1, 0], [38, -7, 1, 0]].forEach(([x, y, h, v], k) => w.car(k, CARS[k === 4 ? 2 : k % 2], x, y, h, 0, v)); };
const drive = (w, dt) => { for (const c of w.npc.parts.cars.sim.cars) w.places.x[c.slot] += w.places.hx[c.slot] * c.v * dt; };
const crowd = (w, n, r) => { for (let i = 0; i < n; i++) { const a = i * 2.4, d = 3 + (r - 3) * Math.sqrt((i + 0.5) / n); w.people.push({ x: Math.cos(a) * d, y: Math.sin(a) * d, z: 0, vx: 0, vy: 0, radius: 0.3 }); } };
const buggy = (w, v, more = {}) => { const b = { id: 1, variant: more.variant, body: { tyres: more.tyres, speed: v, velocity: (o) => o.set(0, 0, -v), pos: { x: 0, y: 0, z: 0 }, v, vLat: 0, grounded: true, tipped: 0, yaw: 0, events: { impact: 0, skid: 0 } } }; w.buggies.buggies.push(b); w.buggies.driving = b; w.player.state.mode = 'drive'; };

/**
 * The race car under its real physics on a flat road, 60 steps a second: `foot(t, v)` gives the pedals, `o.ground(x, z)` a height, `o.wall` a wall
 * that many metres ahead, `o.in` the second the driver gets in. The camera rides along.
 */
const race = (w, foot, o = {}) => {
  const body = new BuggyBody(RACECAR), car = { id: 1, variant: 'racecar', body };
  const wet = () => (1 - 0.32 * env.wetness) * (1 - 0.5 * env.snowCover) * (w.cls === 'lawn' ? 0.55 : w.cls === 'gravel' ? 0.7 : 1);
  const on = { heightAt: o.ground ?? (() => 0), gripAt: wet, raycast: o.wall ? (from, dir, max) => { const d = (-o.wall - from.z) / dir.z; return d > 0 && d < max ? { distance: d, point: new Vector3(from.x + dir.x * d, from.y, -o.wall), normal: new Vector3(0, 0, 1) } : null; } : null };
  body.place(0, 0, 0, on); body.freePlay = true;
  w.cls = o.cls ?? 'road'; w.buggies.buggies.push(car);
  w.race = body;
  w.go = (t, dt) => {
    if (t >= (o.in ?? 0) && t < (o.out ?? 1e9)) { w.buggies.driving = car; body.occupied = true; body.brakeHold = false; w.player.state.mode = 'drive'; } else { w.buggies.driving = null; body.occupied = false; }
    let hit = 0, bump = 0;
    for (let i = 0; i < 2; i++) { body.step(dt / 2, { steer: 0, brake: 0, push: 0, ...(body.occupied ? foot(t, body.v, body) : {}) }, on); hit = Math.max(hit, body.events.impact); bump = Math.max(bump, body.events.bump); }
    body.events.impact = hit; body.events.bump = bump; // (the app has a frame for every step)
    w.player.state.speed = body.speed;
    w.ear(body.pos.x, body.pos.y + 0.8, body.pos.z);
  };
};
/** W tapped to hold a speed, as on a keyboard */
const hold = (v0) => { let on = true; return (t, v) => { if (v > v0 + 0.4) on = false; else if (v < v0 - 0.4) on = true; return { push: on ? 1 : 0 }; }; };
const go = (w, t, dt) => w.go(t, dt);
/** no birds over the car: what is measured is the car */
const hush = { sunElevation: -12 };
/** another player's race car: along z, passing x metres to the side; speed(t) in m/s */
const rival = (w, x, z, speed, more = {}) => {
  const state = { mode: 'drive', position: { x, y: 0, z }, velocity: { x: 0, y: 0, z: 0 }, speed: 0, heading: more.heading ?? 0 };
  w.rivals ??= []; w.players ??= { list: () => w.rivals };
  w.rivals.push({ id: `r${w.rivals.length}`, anim: 'drive-racecar', state });
  return (t, dt) => { const v = speed(t), dir = more.dir ?? -1; state.speed = Math.abs(v); state.velocity.z = dir * v; state.position.z += dir * v * dt; state.velocity.x = more.aside?.(t) ?? 0; };
};
const kerb = (x, z) => (z < -60 && z > -63 ? 0.15 : 0);

const surfaces = { concrete: 'sidewalk', asphalt: 'road', brick: 'brick_pavers', grass: 'lawn', gravel: 'gravel', wood: 'wood_deck' };
export const SCENES = {
  quiet_noon: { s: 12, each: () => {} },
  ...Object.fromEntries(Object.entries(surfaces).map(([k, cls]) => [`walk_${k}`, { s: 6, init: (w) => { w.cls = cls; }, each: (w, t, dt) => walk(w, dt, 'walk', 2.6) }])),
  walk_snow: { s: 6, env: { snowCover: 0.9, temperatureC: -4 }, each: (w, t, dt) => walk(w, dt, 'walk', 2.6) },
  walk_wet: { s: 6, env: { wetness: 1 }, each: (w, t, dt) => walk(w, dt, 'walk', 2.6) },
  run_concrete: { s: 6, each: (w, t, dt) => walk(w, dt, 'run', 8) },
  forbes: { s: 16, init: traffic, each: (w, t, dt) => drive(w, dt) },
  crowd: { s: 12, init: (w) => crowd(w, 30, 25), each: () => {} },
  flight: { s: 60, each: (w, t) => { w.player.fly = true; w.player.state.mode = 'fly'; w.ear(0, 60, -45 * t); } },
  buggy: { s: 10, init: (w) => { w.cls = 'road'; buggy(w, 14); }, each: () => {} },
  // the race car (its physics is the real one)
  car_start: { s: 9, env: hush, init: (w) => race(w, (t) => ({ push: t > 5 ? 1 : 0 }), { in: 0.5 }), each: go },
  car_launch: { s: 7, env: hush, init: (w) => race(w, (t) => ({ push: t > 1 ? 1 : 0 })), each: go },
  car_30mph: { s: 40, env: hush, init: (w) => race(w, hold(13.4)), each: go },
  car_flat_out: { s: 40, env: hush, init: (w) => race(w, () => ({ push: 1 })), each: go },
  car_lift: { s: 12, env: hush, init: (w) => race(w, (t) => ({ push: t < 5 ? 1 : 0 })), each: go },
  car_brake: { s: 9, env: hush, init: (w) => race(w, (t) => ({ push: t < 5 ? 1 : 0, brake: t > 5.2 ? 1 : 0 })), each: go },
  car_slide: { s: 10, env: hush, init: (w) => race(w, (t) => ({ push: t < 3 || t > 5 ? 1 : 0, steer: t > 3.2 ? (t < 5 ? 1 : 0.4) : 0, hand: t > 3.4 && t < 4.6 ? 1 : 0 })), each: go },
  car_push: { s: 9, env: hush, init: (w) => race(w, (t) => ({ push: 1, steer: t > 3.5 ? 1 : 0 })), each: go },
  car_slide_wet: { s: 10, env: { ...hush, wetness: 1 }, init: (w) => race(w, (t) => ({ push: t < 3 || t > 5 ? 1 : 0, steer: t > 3.2 ? (t < 5 ? 1 : 0.4) : 0, hand: t > 3.4 && t < 4.6 ? 1 : 0 })), each: go },
  car_gravel: { s: 10, env: hush, init: (w) => race(w, hold(14), { cls: 'gravel' }), each: go },
  car_kerb: { s: 8, env: hush, init: (w) => race(w, hold(12), { ground: kerb }), each: go },
  car_crash: { s: 8, env: hush, init: (w) => race(w, (t, v, b) => ({ push: b.hitWall || (b.hitWall = b.events.impact > 1) ? 0 : 1 }), { wall: 60 }), each: go },
  car_tap: { s: 6, env: hush, init: (w) => race(w, (t, v) => ({ push: v < 3 && t < 3 ? 1 : 0 }), { wall: 8 }), each: go },
  car_pass: { s: 9, env: hush, init: (w) => { w.cls = 'road'; w.step = rival(w, 4, 130, () => 30); }, each: (w, t, dt) => w.step(t, dt) },
  car_rivals: { s: 14, env: hush, init: (w) => { race(w, () => ({ push: 1 })); traffic(w); const r = [[3, -8, 1], [-3, 6, 0.97], [5, 20, 0.94], [-6, 45, 1.02]].map(([x, z, k]) => rival(w, x, z, () => w.race.v * k, { aside: (t) => (t % 4 > 3 ? 9 : 0) })); w.step = (t, dt) => r.forEach((f) => f(t, dt)); }, each: (w, t, dt) => { w.go(t, dt); drive(w, dt); w.step(t, dt); } },
  // a minute as somebody might drive it
  car_drive: { s: 60, env: hush, init: (w) => race(w, (t, v) => {
    if (t < 4.5) return {};
    if (t < 10) return { push: 1 };
    if (t < 12) return { brake: 1 };
    if (t < 17) return { push: v < 14 ? 1 : 0, steer: t < 14 ? 0.6 : -0.6 };
    if (t < 21) return { push: 1 };
    if (t < 22.6) return { steer: 1, hand: 1 };
    if (t < 25) return { push: 1, steer: -0.3 };
    if (t < 40) return hold(14)(t, v);
    if (t < 50) return { push: 1 };
    if (t < 53) return {};
    return { brake: v > 0.3 ? 1 : 0 };
  }, { in: 1, out: 58 }), each: go },
  spray: { s: 5, each: (w, t) => { w.fence.tool.equipped = true; w.fence.tool.spraying = t % 2 > 0.6; } },
  rain: { s: 12, env: { precipitation: 'rain', precipIntensity: 0.6, wetness: 1, sunElevation: 20 }, each: () => {} },
  summer_night: { s: 12, doy: '07-30', env: { sunElevation: -25, temperatureC: 24 }, each: () => {} },
  spring_dawn: { s: 25, doy: '05-10', env: { sunElevation: 5 }, each: () => {} },
  // everything at once: a storm on Forbes, a crowd, running through puddles
  pile_up: { s: 22, env: { precipitation: 'rain', precipIntensity: 1, wetness: 1, temperatureC: 20 }, init: (w) => { traffic(w); crowd(w, 60, 25); for (let i = 0; i < 8; i++) w.walkers.push({ uid: i, x: Math.cos(i) * 3, z: Math.sin(i) * 3, phase: i / 8, speed: 1.4 }); env.lightningDir.set(0.5, 0.45, -0.74).normalize(); },
    each: (w, t, dt) => { walk(w, dt, 'run', 8); drive(w, dt); for (const p of w.walkers) p.phase = (p.phase + dt * 0.9) % 1; env.lightning = t % 6 < 0.1 ? 1 : 0; } },
};

window.renderScene = async (name, volume = 0.6) => {
  const sc = SCENES[name], w = world(), n = Math.round(sc.s / STEP);
  history.replaceState(null, '', `?season=${sc.doy ?? '05-15'}`);
  Object.assign(env, calm, sc.env); env.wind.set(2.5, 1); env.sunDir.set(0.5, 0.5, 0);
  sc.init?.(w);
  const ctx = new OfflineAudioContext(2, RATE * sc.s, RATE), h = startAudio(ctx, w, []);
  // ask for everything first: what is missing would only start late
  for (const s of ['step_concrete', 'step_asphalt', 'step_brick', 'step_grass', 'step_gravel', 'step_wood', 'step_snow', 'step_wet', 'car_drive', 'car_idle', 'bus_drive', 'bus_idle', 'crowd', 'crowd_big', 'air', 'wheels', 'wheels_rough', 'spray', 'shake', 'rain', 'rain_heavy', 'leaves', 'wind', 'ev_drive', 'ev_regen', 'ev_whistle', 'car_road', 'car_rough', 'car_brake', 'squeal', 'scrub', 'skid_wet', 'car_on', 'car_off', 'aero', 'car_thump', 'car_crash', 'cricket', 'cicada', 'robin', 'cardinal', 'sparrow', 'crow', 'jay', 'dove', 'thunder_near', 'thunder_far']) h.engine.bank.warm(s);
  while (h.engine.bank.pending) await new Promise((r) => setTimeout(r, 30));
  h.volume(volume);
  let cpu = 0, worst = 0, voices = 0;
  const log = [];
  const frame = (i) => { sc.each(w, i * STEP, STEP); const t = performance.now(); h.update(STEP); if (window.wantLog && w.race) log.push([+(i * STEP).toFixed(2), +w.race.v.toFixed(1), +w.race.tyres.front.toFixed(2), +w.race.tyres.rear.toFixed(2), +w.race.flap.toFixed(1), +w.race.events.impact.toFixed(1), +w.race.events.bump.toFixed(1), h.engine.loopNames().join(' ')]); const d = performance.now() - t; cpu += d; if (i > 30) worst = Math.max(worst, d); voices = Math.max(voices, h.engine.pool.count()); };
  for (let i = 1; i < n; i++) void ctx.suspend(i * STEP).then(() => { frame(i); void ctx.resume(); });
  frame(0);
  const t0 = performance.now(), out = await ctx.startRendering();
  const L = out.getChannelData(0), R = out.getChannelData(1);
  let peak = 0, over = 0, sum = 0, bad = 0;
  const secs = [];
  for (let s = 0; s < sc.s; s++) { let e = 0; for (let i = s * RATE; i < (s + 1) * RATE; i++) { const a = L[i], b = R[i]; if (!Number.isFinite(a + b)) bad++; e += (a * a + b * b) / 2; const p = Math.max(Math.abs(a), Math.abs(b)); if (p > peak) peak = p; if (p >= 1) over++; } sum += e; secs.push(e / RATE); }
  const db = (x) => +(10 * Math.log10(Math.max(1e-12, x))).toFixed(1);
  return { name, peakDb: db(peak * peak), rmsDb: db(sum / (RATE * sc.s)), firstDb: db(secs.slice(1, 6).reduce((a, b) => a + b, 0) / Math.min(5, sc.s - 1)), lastDb: db(secs.slice(-4).reduce((a, b) => a + b, 0) / 4), clipped: over, bad, voices, updateMs: +(cpu / n).toFixed(4), worstMs: +worst.toFixed(2), renderX: +((sc.s * 1000) / (performance.now() - t0)).toFixed(0), stats: h.stats(), log, wav: window.wantWav ? wav(L, R) : null };
};
/** each sound out of the bank: its length and level, the wait before it starts, the jump at a loop's seam against the largest inside */
window.renderClips = async () => {
  const bank = new Bank(new OfflineAudioContext(1, 1, RATE)), out = [];
  for (const [name, d] of Object.entries(SOUNDS)) {
    if (bank.source(name) !== name) continue;
    bank.warm(name);
    while (bank.pending) await new Promise((r) => setTimeout(r, 5));
    for (let v = 0; v < bank.variants(name); v++) {
      const b = bank.get(name, v);
      if (!b) { out.push({ name, variant: v, silent: true }); continue; }
      const x = b.getChannelData(0);
      let peak = 0, sum = 0, bad = 0, jump = 0, lead = -1;
      for (let i = 0; i < x.length; i++) { const a = Math.abs(x[i]); if (!Number.isFinite(a)) bad++; peak = Math.max(peak, a); sum += a * a; if (i) jump = Math.max(jump, Math.abs(x[i] - x[i - 1])); }
      for (let i = 0; i < x.length && lead < 0; i++) if (Math.abs(x[i]) > peak * 0.1) lead = Math.round((i / b.sampleRate) * 1000);
      let w = null;
      if (window.wantWav) { const c = new OfflineAudioContext(1, Math.ceil(b.duration * RATE), RATE), n = c.createBufferSource(); n.buffer = b; n.connect(c.destination); n.start(); const y = (await c.startRendering()).getChannelData(0); w = wav(y, y); }
      out.push({ name, variant: v, loop: !!d.loop, recorded: !!pack.sounds[name], seconds: b.duration, peak, rmsDb: +(10 * Math.log10(sum / x.length)).toFixed(1), bad, lead, seam: Math.abs(x[0] - x[x.length - 1]) / jump, wav: w });
    }
  }
  return out;
};
window.scenes = Object.keys(SCENES);

function wav(L, R) {
  const n = L.length, b = new DataView(new ArrayBuffer(44 + n * 4)), s = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
  s(0, 'RIFF'); b.setUint32(4, 36 + n * 4, true); s(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 2, true); b.setUint32(24, RATE, true); b.setUint32(28, RATE * 4, true); b.setUint16(32, 4, true); b.setUint16(34, 16, true); s(36, 'data'); b.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { b.setInt16(44 + i * 4, Math.max(-1, Math.min(1, L[i])) * 32767, true); b.setInt16(46 + i * 4, Math.max(-1, Math.min(1, R[i])) * 32767, true); }
  const u = new Uint8Array(b.buffer); let t = ''; for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
  return btoa(t);
}
