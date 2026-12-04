import * as THREE from 'three';
import plumeData from '../../data/plumes.json';
import { env } from '../env';
import { renderUniforms } from '../render/materials';
import { onQuality } from './util';

/**
 * Steam plumes from stacks: the Bellefield Boiler Plant's "Cloud Factory". Its own chunk (src/landscape.ts loads it
 * with the low tree module, before the warm-up). Placement is data/plumes.json (bundled here): a stack lip x, y, z,
 * outer radius r and a rate, measured from the lidar, so it lines up with the procedural building and the hero alike.
 *
 * One draw call for every plume: camera-facing puffs (instanced quads, sorted back to front on the CPU, at most a
 * few hundred), one program ('cm-steam-plume'), never a shadow caster.
 *
 * Every puff is a pure function of the plume clock and the (smoothed) wind, never of frame history or Math.random:
 *   - puff slot i of N is born every T seconds at phase i T / N; its generation (which birth it is) is
 *     floor((t - i T / N) / T), so two clients on the same clock see the same puffs (seeded by slot and generation);
 *   - the plume clock is the sim clock while it runs at wall speed (live time: every client agrees); with the clock
 *     frozen or scaled (?time=, the weather panel) the puffs keep billowing on real seconds instead.
 * Path: a jet that slows over ~3 s plus a buoyant rise (both bent over by the wind) and a downwind drift that catches
 * up with the wind (stack-height wind = 1.35 x the 10 m wind, low-passed over ~10 s so gusts don't fling it about);
 * the direction meanders with the birth time, so the plume snakes. Puffs grow with distance and dissolve with age.
 * Weather: a visibility index from the air's saturation deficit (temperature, humidity estimated from the weather
 * state, more at night) sets how long the steam stays visible (5 s warm and dry, up to ~65 s cold and humid), how
 * dense it is and how far it spreads; strong wind dilutes it sooner and lays it over. Heating load (colder = more
 * steam) scales the output.
 * Light: the scene's sun / moon, sky and ground light (env), wrap-diffuse on a noise-bumped ball per puff, the
 * plume's shade side darker, a forward-scattering rim with the sun behind, fog and tone mapping as usual.
 * Cost: puffs that have dissolved are not drawn; a sprite nearer than its own size or covering most of the screen
 * fades out (no overdraw blow-up when flying through it); the static bounds cull the whole plume off screen.
 * `?plume=0` leaves it out. Debug: scene.getObjectByName('plume').userData.plume.
 */
interface PlumeSpec { id: string; x: number; y: number; z: number; r: number; rate?: number }

/** puff slots per plume by quality preset (fewer, bigger puffs on low) */
const SLOTS: Record<string, number> = { low: 80, medium: 150, high: 220, ultra: 260 };
const MAX_SLOTS = 260;
/** s: one cycle of the slots (every puff is reborn this often); must exceed the longest visible life */
const CYCLE = 80;
/** stack-height wind / 10 m wind (power law, ~75 m above the hollow) */
const WIND_AT_STACK = 1.35;
/** exit jet (m/s) and its decay time (s); downwind catch-up time (s); buoyant rise time (s) */
const JET = 4.5, JET_T = 3, CATCH_T = 2, RISE_T = 18;
/** furthest the steam may stay visible downwind (m) at full visibility (the plume clears in 40 to 150 m or so) */
const REACH = 190;

const VERT = /* glsl */ `
attribute vec4 iPos;
attribute vec4 iMisc;
attribute float iShade;
varying vec2 vP;
varying vec2 vN;
varying vec4 vMisc;
#include <fog_pars_vertex>
void main() {
  float r = iPos.w * 1.25;
  vec4 mvPosition = viewMatrix * vec4( iPos.xyz, 1.0 );
  float dist = length( mvPosition.xyz );
  // near the camera or filling the screen: fade out, so flying through the plume never stacks full-screen layers
  float a = iMisc.x * smoothstep( 0.6 * r, 2.2 * r, dist );
  a *= 1.0 - smoothstep( 0.45, 0.9, r * projectionMatrix[ 1 ][ 1 ] / max( - mvPosition.z, 0.1 ) );
  // the sprite stands a little in front of the puff's centre: it doesn't cut into the stack lip or a roof
  mvPosition.xyz -= normalize( mvPosition.xyz ) * min( 0.45 * iPos.w, 0.5 * dist );
  mvPosition.xy += position.xy * r;
  float c = cos( iMisc.z ), s = sin( iMisc.z );
  vP = position.xy;
  // noise across the puff: ~3 lattice cells of the shared value noise (32 per texture) per radius
  vN = vec2( c * position.x - s * position.y, s * position.x + c * position.y ) * 0.09 + iMisc.y * vec2( 0.371, 0.173 );
  vMisc = vec4( a, iMisc.w, iShade, 0.0 );
  gl_Position = projectionMatrix * mvPosition;
  if ( a < 0.003 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;

const FRAG = /* glsl */ `
uniform sampler2D uCmNoise;
uniform vec3 uSun;
uniform vec3 uSunDir;
uniform vec3 uAmb;
uniform vec3 uGround;
uniform float uDetail;
varying vec2 vP;
varying vec2 vN;
varying vec4 vMisc;
#include <fog_pars_fragment>
void main() {
  float d2 = dot( vP, vP );
  if ( d2 > 1.0 ) discard;
  // big billows (one octave) + finer curls (three octaves)
  float n1 = texture2D( uCmNoise, vN ).r;
  float n2 = texture2D( uCmNoise, vN * 1.9 + 0.37 ).a;
  float n = 0.6 * n1 + 0.4 * n2;
  float ball = sqrt( 1.0 - d2 );
  // a lumpy ball; dissolving steam (vMisc.y) loses its thin parts first, so the tail goes wispy
  float dens = ball * 0.95 + ( n - 0.5 ) * 1.1 - 0.7 * vMisc.y;
  float a = smoothstep( 0.04, 0.5, dens ) * vMisc.x;
  if ( a < 0.004 ) discard;
  // ball normal bumped by the noise (cauliflower billows); low skips the gradient taps
  vec3 nv = vec3( vP * ( 0.85 + 0.5 * n ), ball + 0.2 );
  if ( uDetail > 0.5 ) {
    float gx = texture2D( uCmNoise, vN + vec2( 0.008, 0.0 ) ).r - n1;
    float gy = texture2D( uCmNoise, vN + vec2( 0.0, 0.008 ) ).r - n1;
    nv.xy -= vec2( gx, gy ) * 5.0;
  }
  vec3 right = vec3( viewMatrix[ 0 ][ 0 ], viewMatrix[ 1 ][ 0 ], viewMatrix[ 2 ][ 0 ] );
  vec3 up = vec3( viewMatrix[ 0 ][ 1 ], viewMatrix[ 1 ][ 1 ], viewMatrix[ 2 ][ 1 ] );
  vec3 back = vec3( viewMatrix[ 0 ][ 2 ], viewMatrix[ 1 ][ 2 ], viewMatrix[ 2 ][ 2 ] );
  vec3 N = normalize( right * nv.x + up * nv.y + back * nv.z );
  // wrap diffuse, darkened on the plume's shade side (vMisc.z) and in the dense core
  float diff = clamp( ( dot( N, uSunDir ) + 0.35 ) / 1.35, 0.0, 1.0 ) * vMisc.z;
  diff *= 1.0 - 0.3 * smoothstep( 0.5, 1.1, dens ) * ( 1.0 - diff );
  // forward scattering (Henyey-Greenstein, g 0.6) through the thin edges when looking towards the sun
  float mu = dot( - back, uSunDir );
  float hg = 0.64 / pow( 1.36 - 1.2 * mu, 1.5 );
  float rim = hg * ( 1.0 - smoothstep( 0.15, 0.75, dens ) ) * 0.12;
  // thin edges and the crevices between billows scatter less light back: each puff's outline reads
  float body = 0.76 + 0.24 * smoothstep( 0.05, 0.75, dens );
  vec3 col = uSun * ( 0.3 * diff * body + rim ) + uAmb * ( 0.85 + 0.25 * N.y ) * ( 0.8 + 0.2 * vMisc.z ) * body + uGround * ( 0.1 - 0.08 * N.y );
  gl_FragColor = vec4( col * 0.97, a );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}`;

const _c = new THREE.Color();
const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** deterministic hash of three integers -> [0, 1) */
function hash(a: number, b: number, k: number): number {
  let h = Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul((b | 0) + 0x632be5ab, 0x165667b1) ^ Math.imul(k + 1, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** relative humidity guessed from the weather state (Open-Meteo's sync carries no humidity); damper at night */
function humidity(): number {
  const w = env.weather;
  let rh = w === 'fog' ? 1 : w === 'drizzle' || w === 'sleet' ? 0.95 : w === 'rain' || w === 'thunderstorm' ? 0.92
    : w === 'snow' || w === 'blizzard' ? 0.88 : w === 'overcast' ? 0.78 : w === 'partly_cloudy' ? 0.64 : 0.55;
  if (env.visibility < 5000) rh = Math.max(rh, 0.86);
  return Math.min(1, rh + 0.14 * env.night * (1 - rh) * 2);
}

/** 0 (warm, dry: a short wisp) .. 1 (cold, humid: a long dense cloud) from the saturation deficit of the air */
function visibilityIndex(tempC: number, rh: number): number {
  const es = 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5)); // hPa
  const deficit = Math.max(0.05, es * (1 - rh));
  return Math.min(1, Math.max(0, Math.log2(16 / deficit) / 5) + 0.15 * smooth(5, -10, tempC));
}

export interface Plumes {
  mesh: THREE.Mesh;
  /** current state, for probes: puffs drawn, visibility index, visible life (s), wind at the stack (m/s) */
  stats: { puffs: number; index: number; life: number; wind: number; clock: number };
}

/** builds the plumes of data/plumes.json into `parent` (null when there are none, or with ?plume=0) */
export function buildPlumes(parent: THREE.Object3D): Plumes | null {
  if (new URLSearchParams(location.search).get('plume') === '0') return null;
  const specs = (plumeData as { plumes: PlumeSpec[] }).plumes;
  if (!specs.length) return null;
  const P = specs.length;
  const cap = MAX_SLOTS * P;

  const base = new THREE.PlaneGeometry(2, 2);
  const geo = new THREE.InstancedBufferGeometry();
  geo.index = base.index;
  geo.setAttribute('position', base.getAttribute('position'));
  const pos = new Float32Array(cap * 4), misc = new Float32Array(cap * 4), shade = new Float32Array(cap);
  const aPos = new THREE.InstancedBufferAttribute(pos, 4).setUsage(THREE.DynamicDrawUsage);
  const aMisc = new THREE.InstancedBufferAttribute(misc, 4).setUsage(THREE.DynamicDrawUsage);
  const aShade = new THREE.InstancedBufferAttribute(shade, 1).setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute('iPos', aPos);
  geo.setAttribute('iMisc', aMisc);
  geo.setAttribute('iShade', aShade);
  geo.instanceCount = 0;
  // static bounds: every plume's whole reach in any wind (used for culling and the transparent sort)
  const box = new THREE.Box3();
  for (const s of specs) {
    const m = REACH + 45; // + the widest puff
    box.expandByPoint(new THREE.Vector3(s.x - m, s.z - 5, -s.y - m));
    box.expandByPoint(new THREE.Vector3(s.x + m, s.z + 140, -s.y + m));
  }
  geo.boundingBox = box;
  geo.boundingSphere = box.getBoundingSphere(new THREE.Sphere());

  const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
    uSun: { value: new THREE.Color() }, uSunDir: { value: new THREE.Vector3(0, 1, 0) },
    uAmb: { value: new THREE.Color() }, uGround: { value: new THREE.Color() }, uDetail: { value: 1 },
  }]);
  uniforms.uCmNoise = renderUniforms.uCmNoise; // shared value-noise texture (getter: built on first use)
  const mat = new THREE.ShaderMaterial({
    name: 'cm-steam-plume', uniforms, vertexShader: VERT, fragmentShader: FRAG, fog: true,
    transparent: true, depthWrite: false, depthTest: true, blending: THREE.NormalBlending,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'plume';
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  mesh.raycast = () => {}; // never picked or collided
  mesh.matrixAutoUpdate = false;

  let slots = SLOTS.high;
  onQuality((q) => {
    slots = SLOTS[q] ?? SLOTS.high;
    uniforms.uDetail.value = q === 'low' ? 0 : 1;
  });

  const stats = { puffs: 0, index: 0, life: 0, wind: 0, clock: 0 };
  // per-frame state (no allocations)
  const wind = new THREE.Vector2(env.wind.x, env.wind.y);
  let clock = NaN, lastSim = NaN, lastNow = NaN, lastFrame = -1;
  let index = NaN, load = NaN, drawn = 0, rate = 1;
  const depth = new Float32Array(cap), order = new Uint16Array(cap);
  const tmp = new Float32Array(cap * 9);
  const camPos = new THREE.Vector3(), camDir = new THREE.Vector3();

  const step = (renderer: THREE.WebGLRenderer, camera: THREE.Camera) => {
    const frame = renderer.info.render.frame;
    if (frame === lastFrame) return;
    lastFrame = frame;
    const now = performance.now();
    const dt = Number.isNaN(lastNow) ? 0 : Math.min(0.5, (now - lastNow) / 1000);
    lastNow = now;
    // the plume clock: the sim clock while it runs at wall speed (shared by every client), else real seconds
    // (frozen or scaled time: the steam keeps billowing). The rate is averaged so frame jitter can't flip it.
    const sim = env.time.getTime() / 1000;
    const ds = sim - lastSim;
    lastSim = sim;
    const jump = !(Math.abs(ds - dt) < 30);
    if (dt > 0 && !jump) rate += (ds / dt - rate) * (1 - Math.exp(-dt / 0.5));
    if (Number.isNaN(clock) || (Math.abs(rate - 1) < 0.15 && !jump)) clock = sim;
    else clock += dt;

    // weather, eased (a change of weather takes the plume ~10-20 s; a jump in time snaps it)
    const temp = env.temperatureC ?? 10;
    const idx = visibilityIndex(temp, humidity());
    const ld = 0.55 + 0.45 * smooth(18, -5, temp); // heating load: the plant works hardest in the cold
    if (Number.isNaN(index) || jump) { index = idx; load = ld; wind.set(env.wind.x, env.wind.y); }
    const kw = 1 - Math.exp(-dt / 10), ks = 1 - Math.exp(-dt / 15);
    wind.x += (env.wind.x - wind.x) * kw;
    wind.y += (env.wind.y - wind.y) * kw;
    index += (idx - index) * ks;
    load += (ld - load) * ks;
    const S = index;

    const U = wind.length() * WIND_AT_STACK;
    const dirE = U > 0.05 ? wind.x / (U / WIND_AT_STACK) : 1, dirN = U > 0.05 ? wind.y / (U / WIND_AT_STACK) : 0;
    let life = (8 + 64 * Math.pow(S, 1.1)) / (1 + 0.07 * Math.max(0, U - 2));
    life = Math.min(life, (REACH * (0.55 + 0.45 * S)) / Math.max(U, 0.5), CYCLE / 1.25);
    const dens = (0.38 + 0.62 * Math.pow(S, 0.7)) * (0.75 + 0.25 * load);
    const rise = (18 + 42 * S) * load / (1 + U / 2.5);
    const jetK = JET * JET_T / (1 + U / 6);
    const spacing = CYCLE / slots;

    // sun or moon (as the pipeline's key light); a plume 60-120 m up keeps a reddened sun a little past sunset
    const el = env.sunElevation;
    const sunLit = Math.max(env.sunIntensity, 1.6 * smooth(-1.5, 4, el) * (1 - 0.75 * Math.pow(env.cloudCover, 1.5)));
    const useMoon = sunLit < 0.05 && env.moonIntensity * 0.9 > sunLit;
    if (useMoon) {
      (uniforms.uSun.value as THREE.Color).copy(env.moonColor).multiplyScalar(env.moonIntensity * 0.9);
      (uniforms.uSunDir.value as THREE.Vector3).copy(env.moonDir);
    } else {
      (uniforms.uSun.value as THREE.Color).copy(env.sunColor).multiplyScalar(sunLit);
      (uniforms.uSunDir.value as THREE.Vector3).copy(env.sunDir);
    }
    const L = uniforms.uSunDir.value as THREE.Vector3;
    if (L.y < 0.02) { L.y = 0.02; L.normalize(); }
    // sky light: the hemisphere colour plus the horizon (the fog colour: orange at dusk, city glow at night), dimmed
    // at night like the sky's own clouds so the plume reads as a faint grey shape, not a glow
    const nightDim = 1 - 0.55 * env.night;
    (uniforms.uAmb.value as THREE.Color).copy(env.skyColor).multiplyScalar(env.ambientIntensity * 0.22 * nightDim)
      .add(_c.copy(env.fogColor).multiplyScalar(0.3 * nightDim));
    (uniforms.uGround.value as THREE.Color).copy(env.groundColor).multiplyScalar(env.ambientIntensity);

    camera.getWorldPosition(camPos);
    camera.getWorldDirection(camDir);
    const cyc = Math.floor(clock / CYCLE);
    const phase = clock - cyc * CYCLE;
    const swirl = clock % 3600;
    let n = 0;
    for (let p = 0; p < P; p++) {
      const s = specs[p];
      const rate = s.rate ?? 1;
      const r0 = s.r * 0.85 * (0.7 + 0.3 * load);
      for (let i = 0; i < slots; i++) {
        if (hash(i, p, 7) >= rate) continue;
        const born = i * spacing;
        let age = phase - born, gen = cyc;
        if (age < 0) { age += CYCLE; gen--; }
        const key = i + p * 1000;
        const h1 = hash(gen, key, 1), h2 = hash(gen, key, 2), h3 = hash(gen, key, 3), h4 = hash(gen, key, 4);
        const lifeP = life * (0.8 + 0.4 * h2);
        if (age >= lifeP) continue;
        // direction meanders with the birth time (the plume snakes; more in light air)
        const tb = (gen * CYCLE + born) % 86400;
        const th = (0.16 * Math.sin(tb * 0.029 + p) + 0.09 * Math.sin(tb * 0.083 + 2.1)) * (1 + 1.5 / (U + 0.7));
        const de = dirE * Math.cos(th) - dirN * Math.sin(th), dn = dirE * Math.sin(th) + dirN * Math.cos(th);
        const eJ = Math.exp(-age / JET_T), eC = Math.exp(-age / CATCH_T), eR = Math.exp(-age / RISE_T);
        const X = U * (age - CATCH_T * (1 - eC));
        const Z = jetK * (1 - eJ) + rise * (1 - eR);
        const path = Math.hypot(X, Z);
        const sig = 0.07 * path + 0.3 * Math.sqrt(age);
        const lat = sig * ((h1 * 2 - 1) * 1.1 + 0.35 * Math.sin(swirl * 0.37 + h4 * 6.283));
        const vert = sig * ((h2 * 2 - 1) * 0.7 + 0.3 * Math.cos(swirl * 0.29 + h3 * 6.283));
        const along = X + sig * (h3 * 2 - 1) * 0.6;
        let r = (r0 + 0.19 * path + 0.6 * Math.sqrt(age) * (0.6 + 0.6 * S)) * (0.72 + 0.56 * h4);
        // fewer slots (low): young fast puffs grow to close the gaps between them
        const speed = Math.hypot(U * (1 - eC), (JET * eJ) / (1 + U / 6) + (rise / RISE_T) * eR);
        r = Math.max(r, 0.62 * speed * spacing);
        const evap = smooth(0.35 * lifeP, lifeP, age);
        const a = dens * smooth(0, 0.4, age) * Math.pow(1 - evap, 1.5) * (0.7 + 0.3 * h1) / (1 + path * 0.01 * (1.5 - S));
        if (a < 0.004) continue;
        const x = s.x + de * along - dn * lat, y = s.y + dn * along + de * lat, z = s.z + Z + vert + 0.5 * r0;
        // three.js coordinates
        const X3 = x, Y3 = z, Z3 = -y;
        // the plume's shade side: offset from the axis against the light, scaled by how thick the plume is there
        const ox = -dn * lat, oy = vert, oz = -(de * lat);
        const ol = Math.hypot(ox, oy, oz) + 0.3 * sig + 0.01;
        const side = (ox * L.x + oy * L.y + oz * L.z) / ol;
        const sh = 1 - (0.5 - 0.5 * side) * (0.25 + 0.35 * Math.min(1, a * 1.4));
        const o = n * 9;
        tmp[o] = X3; tmp[o + 1] = Y3; tmp[o + 2] = Z3; tmp[o + 3] = r;
        tmp[o + 4] = a; tmp[o + 5] = h4 * 7.13 + age * 0.003; tmp[o + 6] = h3 * 6.283 + age * 0.05 * (h2 - 0.5);
        tmp[o + 7] = evap; tmp[o + 8] = sh;
        depth[n] = (X3 - camPos.x) * camDir.x + (Y3 - camPos.y) * camDir.y + (Z3 - camPos.z) * camDir.z;
        order[n] = n;
        n++;
      }
    }
    // back to front (insertion sort: the slot order is already close to the depth order along the plume)
    for (let i = 1; i < n; i++) {
      const v = order[i], d = depth[v];
      let j = i - 1;
      while (j >= 0 && depth[order[j]] < d) { order[j + 1] = order[j]; j--; }
      order[j + 1] = v;
    }
    for (let k = 0; k < n; k++) {
      const o = order[k] * 9, q = k * 4;
      pos[q] = tmp[o]; pos[q + 1] = tmp[o + 1]; pos[q + 2] = tmp[o + 2]; pos[q + 3] = tmp[o + 3];
      misc[q] = tmp[o + 4]; misc[q + 1] = tmp[o + 5]; misc[q + 2] = tmp[o + 6]; misc[q + 3] = tmp[o + 7];
      shade[k] = tmp[o + 8];
    }
    aPos.clearUpdateRanges(); aPos.addUpdateRange(0, n * 4); aPos.needsUpdate = true;
    aMisc.clearUpdateRanges(); aMisc.addUpdateRange(0, n * 4); aMisc.needsUpdate = true;
    aShade.clearUpdateRanges(); aShade.addUpdateRange(0, n); aShade.needsUpdate = true;
    // three uploads attributes before onBeforeRender: this frame draws what the last step wrote, with its count
    geo.instanceCount = drawn;
    drawn = n;
    stats.puffs = n; stats.index = +S.toFixed(3); stats.life = +life.toFixed(1); stats.wind = +U.toFixed(2); stats.clock = clock;
  };
  // per frame, only while the plume's bounds are in view (frustum-culled otherwise: no CPU, no upload, no draw)
  mesh.onBeforeRender = (renderer, _scene, camera) => step(renderer, camera);
  mesh.userData.plume = stats;
  parent.add(mesh);
  return { mesh, stats };
}
