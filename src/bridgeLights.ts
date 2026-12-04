import * as THREE from 'three';
import { DECK_T, PIER_EVERY, type BridgeDeck } from './bridges';
import { envUniforms } from './env';
import { GeoBuilder } from './landscape/util';
import type { Terrain } from './terrain';

/**
 * Bridge LED lighting (the Randy Pausch Memorial Bridge), its own chunk: loaded by buildBridges() when a deck in
 * public/data/bridges.json carries `lights` (from data/bridge_lights.json, see pipeline/build_bridges.py).
 *
 * The real bridge: Color Kinetics ColorGraze units in the cavities of the aluminium screen that forms the south
 * rail, a pair per cavity (one under the hand rail facing down, one below the deck facing up), grazing the screen
 * panels; the north (glass) rail has white pedestrian downlights only.
 *
 * Here:
 *  - the screen itself (`lights.screen`): a solid panel band on one edge, from just below the deck soffit to the
 *    hand rail, merged into the deck mesh (same material, no extra draw; it is part of the deck's collider, like
 *    a wall);
 *  - ONE additive mesh per lit deck (`bridges:<k>:lights`, one program 'cm-bridge-lights', never a shadow caster):
 *    glow on both faces of the screen (brighter near the top and bottom fixtures, darker at each cavity's piers,
 *    a perforation glint up close), a colour wash on the deck beside it, on the soffit and on the pier tops, and
 *    the white pedestrian strip and wash on the other rail. All colour comes from the fragment shader: the
 *    pattern is a few uniforms set per frame, never a buffer rewrite.
 * It fades on with the night (uNight, like the string lights); by day the mesh is hidden. No pooled point light:
 * the lamp pool is one warm-white colour and bakes a ground pool under each point, which would put a warm disc on
 * the hollow 13 m below; the washes light the deck and soffit in the bridge's own colour instead.
 *
 * Patterns (`lights.patterns`, default `lights.pattern`): a pattern with `colour` is solid; with `wave` (m) a
 * rainbow travelling along the span, one cycle per `period` s; with only `period` the whole bridge cycles
 * through the spectrum. The clock is the sim clock (envUniforms.uTime) anchored to the wall clock (UTC) at
 * load, so every player sees the same colours at the same moment, and a cinematic capture advances the show
 * with its own timeline. Switch with `?bridgelights=<name>|off` or window event
 * 'cmusim:bridge-lights' {detail: '<name>' | 'off'}.
 */
export interface BridgeLights {
  screen: {
    side: 'left' | 'right'; from?: number; to?: number;
    /** below / above the deck surface (m) */
    bottom: number; top: number;
    /** panel band depth, outward from the deck edge (m) */
    depth: number;
    /** cavity length (m) and RGB elements per cavity along the span */
    cavity: number; elements: number;
    colour?: string;
  };
  pedestrian?: { side: 'left' | 'right'; from?: number; to?: number; colour?: string };
  pattern?: string;
  patterns?: Record<string, { period?: number; wave?: number; colour?: string }>;
}

/** fragment kinds (aL.z) */
const K_OUT = 0, K_IN = 1, K_DECK = 2, K_SOFFIT = 3, K_PED = 4, K_PED_WASH = 5, K_PIER = 6;
const GLOW_OFF = 0.012;       // glow layers sit this far off their surface (m)
const WASH_W = 1.8;           // deck wash width from the screen (m)
const PED_WASH_W = 1.3;
const PIER_WASH = 5;          // m down each pier

const VERT = /* glsl */ `
uniform float uNight;
attribute vec3 aL;
varying vec3 vL;
varying float vOn;
#include <fog_pars_vertex>
void main() {
  vec4 mvPosition = modelViewMatrix * vec4( position, 1.0 );
  vOn = smoothstep( 0.04, 0.3, uNight );
  vL = aL;
  gl_Position = vOn > 0.0 ? projectionMatrix * mvPosition : vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;

const FRAG = /* glsl */ `
uniform float uMode;
uniform float uPhase;
uniform float uWave;
uniform vec3 uSolid;
uniform vec3 uPed;
uniform vec3 uScreen;
varying vec3 vL;
varying float vOn;
#include <fog_pars_fragment>
vec3 hue( float h ) {
  vec3 c = clamp( abs( mod( h * 6.0 + vec3( 0.0, 4.0, 2.0 ), 6.0 ) - 3.0 ) - 1.0, 0.0, 1.0 );
  return c * c * ( 3.0 - 2.0 * c );
}
void main() {
  float s = vL.x, v = vL.y;
  int k = int( vL.z + 0.5 );
  vec3 c;
  if ( k >= ${K_PED} && k <= ${K_PED_WASH} ) c = uPed;
  else {
    // one colour per RGB element along the span
    float sq = ( floor( s / uScreen.y ) + 0.5 ) * uScreen.y;
    c = uMode < 0.5 ? hue( sq / uWave - uPhase ) : uMode < 1.5 ? uSolid : hue( uPhase );
  }
  float e;
  if ( k <= ${K_IN} ) {
    // grazed screen: brightest by the fixtures at the top and bottom, dark at the piers between cavities
    float g = 0.3 + 0.7 * ( exp( - v * 6.0 ) + exp( - ( 1.0 - v ) * 6.0 ) );
    float cav = fract( s / uScreen.x );
    float pier = smoothstep( 0.0, 0.06, cav ) * smoothstep( 1.0, 0.94, cav );
    pier = mix( 0.2 + 0.8 * pier, 0.85, clamp( fwidth( s / uScreen.x ) * 6.0, 0.0, 1.0 ) );
    // perforated aluminium: the holes glint up close, an even glow further off
    vec2 q = vec2( s, v * uScreen.z ) * 20.0;
    float hole = 1.0 - smoothstep( 0.2, 0.32, length( fract( q ) - 0.5 ) );
    float near = clamp( 1.6 - 2.0 * max( fwidth( q.x ), fwidth( q.y ) ), 0.0, 1.0 );
    e = g * pier * mix( 1.0, ( 0.5 + 1.6 * hole ) / 0.83, near ) * ( k == ${K_OUT} ? 1.5 : 0.8 );
  }
  else if ( k == ${K_DECK} ) e = 0.35 * ( 1.0 - v ) * ( 1.0 - v );
  else if ( k == ${K_SOFFIT} ) e = 0.3 * ( 1.0 - v ) * ( 1.0 - v );
  else if ( k == ${K_PED} ) e = 0.9;
  else if ( k == ${K_PED_WASH} ) e = 0.1 * ( 1.0 - v ) * ( 1.0 - v );
  else e = 0.35 * ( 1.0 - v ) * ( 1.0 - v );
  c *= e * vOn;
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  c *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif
  gl_FragColor = vec4( c, 1.0 );
}`;

/** a station along the deck: position (local x east, y north, z up), arc length s, unit left normal */
interface Station { s: number; x: number; y: number; z: number; nx: number; ny: number }

/** Stations of a deck path, with the same left normals as the deck ribbon in src/bridges.ts. */
function stations(path: BridgeDeck['path']): Station[] {
  const n = path.length, out: Station[] = [];
  let s = 0;
  for (let i = 0; i < n; i++) {
    const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, n - 1)];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    if (i) s += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
    out.push({ s, x: path[i][0], y: path[i][1], z: path[i][2], nx: -(b[1] - a[1]) / len, ny: (b[0] - a[0]) / len });
  }
  return out;
}

/** The stations between s0 and s1, with interpolated stations at both ends. */
function span(st: Station[], s0: number, s1: number): Station[] {
  const at = (s: number): Station => {
    let i = 1;
    while (i < st.length - 1 && st[i].s < s) i++;
    const a = st[i - 1], b = st[i], t = THREE.MathUtils.clamp((s - a.s) / (b.s - a.s || 1), 0, 1);
    const nx = a.nx + (b.nx - a.nx) * t, ny = a.ny + (b.ny - a.ny) * t, l = Math.hypot(nx, ny) || 1;
    return { s, x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t, nx: nx / l, ny: ny / l };
  };
  return [at(s0), ...st.filter((p) => p.s > s0 + 0.05 && p.s < s1 - 0.05), at(s1)];
}

/** three.js position of a station offset `off` m along its left normal, `dz` m above the deck */
const P = (p: Station, off: number, dz: number) => [p.x + p.nx * off, p.z + dz, -(p.y + p.ny * off)];

/**
 * Build the screens (merged into their deck meshes) and one light mesh per lit deck, and add the lights to
 * `group` (the 'bridges' group). Runs before the collider is built and before the shader warm-up.
 */
export function addBridgeLights(group: THREE.Group, decks: BridgeDeck[], terrain: Terrain) {
  const params = new URLSearchParams(location.search);
  decks.forEach((d) => {
    const lit = d.lights;
    if (!lit?.screen) return;
    const sc = lit.screen;
    const st = stations(d.path);
    const L = st[st.length - 1].s;
    const hw = d.width / 2;
    const sg = sc.side === 'left' ? 1 : -1;
    // never past the deck's landings (where it runs on under a hero's stub or the ground)
    const lo0 = d.ends?.[0]?.land ?? 0, hi0 = L - (d.ends?.[1]?.land ?? 0);
    const s0 = THREE.MathUtils.clamp(sc.from ?? 0, lo0, hi0), s1 = THREE.MathUtils.clamp(sc.to ?? hi0, s0, hi0);
    const run = span(st, s0, s1);
    const oIn = sg * (hw - 0.03), oOut = sg * (hw + sc.depth);
    const lo = Math.min(oIn, oOut), hi = Math.max(oIn, oOut);
    const H = sc.top - sc.bottom;

    // ---- the screen, merged into the deck mesh (outward faces wound counter-clockwise)
    const deck = group.children.find((o) => o.userData.deck === d.id) as THREE.Mesh | undefined;
    if (deck) {
      const gb = new GeoBuilder();
      gb.addGeometry(deck.geometry);
      const grey = new THREE.Color(sc.colour ?? '#9fa3a6'), dark = grey.clone().multiplyScalar(0.55);
      /** a vertical face along a -> b at offset `off`, facing left (+1) or right (-1) */
      const face = (a: Station, b: Station, off: number, zb: number, zt: number, facing: number, k: THREE.Color) => {
        if (facing < 0) gb.quad(P(a, off, zb), P(b, off, zb), P(b, off, zt), P(a, off, zt), k);
        else gb.quad(P(b, off, zb), P(a, off, zb), P(a, off, zt), P(b, off, zt), k);
      };
      for (let i = 0; i < run.length - 1; i++) {
        const a = run[i], b = run[i + 1];
        face(a, b, oOut, sc.bottom, sc.top, sg, grey);
        face(a, b, oIn, sc.bottom, sc.top, -sg, grey);
        gb.quad(P(a, lo, sc.top), P(b, lo, sc.top), P(b, hi, sc.top), P(a, hi, sc.top), grey);         // hand rail cap
        gb.quad(P(a, hi, sc.bottom), P(b, hi, sc.bottom), P(b, lo, sc.bottom), P(a, lo, sc.bottom), dark);
      }
      const e0 = run[0], e1 = run[run.length - 1];
      gb.quad(P(e0, hi, sc.bottom), P(e0, lo, sc.bottom), P(e0, lo, sc.top), P(e0, hi, sc.top), grey); // end caps
      gb.quad(P(e1, lo, sc.bottom), P(e1, hi, sc.bottom), P(e1, hi, sc.top), P(e1, lo, sc.top), grey);
      const old = deck.geometry;
      deck.geometry = gb.geometry();
      old.dispose();
    }

    // ---- light geometry: position + aL (s, v, kind)
    const pos: number[] = [], al: number[] = [];
    const quad = (p: number[][], v: number[], s: number[], k: number) => {
      for (const i of [0, 1, 2, 0, 2, 3]) { pos.push(...p[i]); al.push(s[i], v[i], k); }
    };
    /** a strip along the run at offsets o0 -> o1 (v 0 -> 1) and heights z0 -> z1 above the deck */
    const strip = (r: Station[], o0: number, o1: number, z0: number, z1: number, v0: number, v1: number, k: number, flip: boolean) => {
      for (let i = 0; i < r.length - 1; i++) {
        const a = r[i], b = r[i + 1];
        const p = [P(a, o0, z0), P(b, o0, z0), P(b, o1, z1), P(a, o1, z1)];
        const v = [v0, v0, v1, v1], s = [a.s, b.s, b.s, a.s];
        if (flip) { p.reverse(); v.reverse(); s.reverse(); }
        quad(p, v, s, k);
      }
    };
    const vAt = (z: number) => (z - sc.bottom) / H;
    // screen faces: outer from the bottom fixture to the top, inner above the deck (the deck hides the rest)
    strip(run, oOut + sg * GLOW_OFF, oOut + sg * GLOW_OFF, sc.bottom, sc.top, 0, 1, K_OUT, sg > 0);
    strip(run, oIn - sg * GLOW_OFF, oIn - sg * GLOW_OFF, 0.12, sc.top - 0.02, vAt(0.12), vAt(sc.top - 0.02), K_IN, sg < 0);
    // washes: deck beside the screen (faces up), the soffit across the deck (faces down)
    strip(run, oIn, oIn - sg * WASH_W, 0.008, 0.008, 0, 1, K_DECK, sg > 0);
    strip(run, oIn, -sg * hw, -DECK_T - 0.01, -DECK_T - 0.01, 0, 1, K_SOFFIT, sg < 0);
    // pier tops (the same piers src/bridges.ts draws), the face toward the screen side
    let along = 0;
    for (let i = 1; i < st.length - 1; i++) {
      along += st[i].s - st[i - 1].s;
      if (along < PIER_EVERY) continue;
      along = 0;
      const p = st[i], g = terrain.heightAt(p.x, p.y);
      if (p.z - DECK_T - g < 3 || p.s < s0 || p.s > s1) continue;
      const pw = Math.min(hw * 0.6, 2.5), pd = 0.9, ux = p.ny, uy = -p.nx; // ux, uy: along the deck
      const off = sg * (pw + GLOW_OFF), z0 = -DECK_T, z1 = Math.max(-DECK_T - PIER_WASH, g - p.z);
      const a = { ...p, x: p.x - ux * pd, y: p.y - uy * pd }, b = { ...p, x: p.x + ux * pd, y: p.y + uy * pd };
      const q = [P(a, off, z1), P(b, off, z1), P(b, off, z0), P(a, off, z0)];
      const vb = (z0 - z1) / PIER_WASH;
      quad(sg < 0 ? q : [q[1], q[0], q[3], q[2]], [vb, vb, 0, 0], [a.s, b.s, b.s, a.s], K_PIER);
    }
    // pedestrian lighting on the other rail: a strip under the hand rail and a white wash on the deck
    if (lit.pedestrian) {
      const ps = lit.pedestrian.side === 'left' ? 1 : -1;
      const f = THREE.MathUtils.clamp(lit.pedestrian.from ?? 0.3, lo0, hi0);
      const all = span(st, f, THREE.MathUtils.clamp(lit.pedestrian.to ?? hi0 - 0.3, f, hi0));
      strip(all, ps * (hw - 0.07), ps * (hw - 0.07), 0.95, 1.01, 0, 1, K_PED, ps < 0);
      strip(all, ps * (hw - 0.05), ps * (hw - 0.05 - PED_WASH_W), 0.008, 0.008, 0, 1, K_PED_WASH, ps > 0);
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('aL', new THREE.Float32BufferAttribute(al, 3));
    geo.computeBoundingSphere();
    geo.computeBoundingBox();
    const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      uMode: { value: 0 }, uPhase: { value: 0 }, uWave: { value: 64 },
      uSolid: { value: new THREE.Color() }, uPed: { value: new THREE.Color(lit.pedestrian?.colour ?? '#fff1dc') },
      // cavity length, element length, screen height (m)
      uScreen: { value: new THREE.Vector3(sc.cavity, sc.cavity / Math.max(1, sc.elements), H) },
    }]);
    uniforms.uNight = envUniforms.uNight; // shared: fades with the atmosphere's night factor
    const mat = new THREE.ShaderMaterial({
      name: 'cm-bridge-lights', uniforms, vertexShader: VERT, fragmentShader: FRAG, fog: true,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = `${deck?.name ?? 'bridges'}:lights`;
    mesh.userData.bridgeLights = d.id;
    mesh.castShadow = mesh.receiveShadow = false;
    mesh.raycast = () => {}; // never picked or collided
    mesh.matrixAutoUpdate = false;

    // ---- patterns
    const patterns = lit.patterns ?? { rainbow: { period: 40, wave: 64 } };
    let name = '', period = 40, anchor = NaN, warm = false;
    const setPattern = (p: string) => {
      const def = patterns[p];
      name = def ? p : p === 'off' ? 'off' : (lit.pattern ?? Object.keys(patterns)[0]);
      const q = patterns[name];
      if (q) {
        uniforms.uMode.value = q.colour ? 1 : q.wave ? 0 : 2;
        if (q.colour) (uniforms.uSolid.value as THREE.Color).set(q.colour);
        uniforms.uWave.value = q.wave ?? 64;
        period = q.period ?? 40;
      }
      mesh.userData.pattern = name;
    };
    setPattern(params.get('bridgelights') ?? lit.pattern ?? '');
    mesh.userData.setPattern = setPattern;
    addEventListener('cmusim:bridge-lights', (e) => setPattern(String((e as CustomEvent).detail ?? '')));
    // shown only at night, with a pattern; the warm-up draws it once so its program compiles in the loader.
    // The deck's own render decides for the next frame (the deck is drawn whenever the lights could be seen).
    const show = () => { mesh.visible = warm || (name !== 'off' && envUniforms.uNight.value > 0.01); };
    addEventListener('cmusim:warmup', (e) => { warm = (e as CustomEvent).detail?.phase === 'begin'; show(); });
    if (deck) deck.onBeforeRender = show;
    show();
    mesh.onBeforeRender = () => {
      // sim clock (uTime, s) anchored to the wall clock at the first lit frame
      const ut = envUniforms.uTime.value as number;
      if (Number.isNaN(anchor)) anchor = Date.now() / 1000 - ut;
      const t = anchor + ut;
      uniforms.uPhase.value = (((t / period) % 1) + 1) % 1;
    };
    mesh.userData.lights = { screen: [s0, s1], vertices: pos.length / 3 };
    group.add(mesh);
  });
}
