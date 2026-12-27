/**
 * What moves and lights up on the race car, on top of its glb: the steering wheel with the driver's hands and forearms on
 * it, the dash (a canvas texture, real glyphs), headlights with their pool on the road, tail lights and the brake bar.
 * BuggyVisual makes one per race car (own, parked and remote) and calls update() from sync().
 *
 * Lamps share five materials between all cars, of the paint's own program (only the emission differs); a lamp changes state by
 * taking another one. The light on the road has the traffic's look (src/npc/cars/material.ts groundMaterial), laid over the ground and
 * up what stands in its way (beam.ts). Places are in the car's
 * frame, three.js axes: x right, y up, -z ahead; they fit blender/vehicles/build_racecar.py.
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { env } from '../env';
import { groundMaterial } from '../npc/cars/material';
import { fontCss } from '../render/groundText';
import { finalizeMaterial } from '../render/materials';
import { Beam } from './beam';
import { LEDS, Pack, dashBars, lampsWanted, type LightSwitch } from './dash';
import type { BuggyBody, BuggyWorld } from './physics';

const WHEEL = new THREE.Vector3(0, 0.538, 0.128);
/** the steering column leans back: the wheel's face looks up at the driver */
const WHEEL_TILT = -28 * Math.PI / 180;
/** turns of the steering wheel per turn of the road wheels */
const RATIO = 1.6;
const ELBOW = [new THREE.Vector3(-0.235, 0.465, 0.36), new THREE.Vector3(0.235, 0.465, 0.36)];
const GRIP = [new THREE.Vector3(-0.118, 0, 0.012), new THREE.Vector3(0.118, 0, 0.012)];
/** a low strip under the line of sight: the road shows right above the nose */
const DASH = { y: 0.632, z: -0.02, w: 0.336, h: 0.056, tilt: -16 * Math.PI / 180 };
const NOSE = 1.05;
const TEX_W = 1200, TEX_H = 200;
const UP = new THREE.Vector3(0, 1, 0);

// ------------------------------------------------------------------------------------------------ geometry
function part(g: THREE.BufferGeometry, colour: string, m?: THREE.Matrix4): THREE.BufferGeometry {
  const o = g.index ? g.toNonIndexed() : g;
  if (m) o.applyMatrix4(m);
  o.deleteAttribute('uv');
  const c = new THREE.Color(colour), n = o.getAttribute('position').count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) c.toArray(a, i * 3);
  o.setAttribute('color', new THREE.BufferAttribute(a, 3));
  return o;
}
const at = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) => new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz)).setPosition(x, y, z);
const box = (w: number, h: number, d: number) => new THREE.BoxGeometry(w, h, d);
const merge = (...p: THREE.BufferGeometry[]) => mergeGeometries(p)!;

function build() {
  const dark = '#141519', grey = '#2c2e34';
  // a flat-bottomed wheel: two grips, top and bottom bars, a plate with buttons and a paddle behind each side
  const button = (x: number, y: number, c: string) => part(new THREE.CylinderGeometry(0.0075, 0.0075, 0.012, 10), c, at(x, y, 0.016, Math.PI / 2));
  const wheel = merge(
    ...[-1, 1].flatMap((s) => [
      part(new THREE.CapsuleGeometry(0.0145, 0.082, 3, 10), dark, at(s * 0.118, 0, 0)),
      part(new THREE.CapsuleGeometry(0.011, 0.045, 2, 8), dark, at(s * 0.094, 0.064, 0, 0, 0, s * 0.95)),
      part(new THREE.CapsuleGeometry(0.011, 0.045, 2, 8), dark, at(s * 0.094, -0.064, 0, 0, 0, -s * 0.95)),
      part(box(0.05, 0.03, 0.004), grey, at(s * 0.085, 0.012, -0.024)),
    ]),
    part(new THREE.CapsuleGeometry(0.011, 0.13, 2, 8), dark, at(0, 0.082, 0, 0, 0, Math.PI / 2)),
    part(new THREE.CapsuleGeometry(0.011, 0.13, 2, 8), dark, at(0, -0.082, 0, 0, 0, Math.PI / 2)),
    part(box(0.205, 0.075, 0.014), grey, at(0, 0, 0)),
    part(box(0.008, 0.018, 0.026), '#b3121d', at(0, 0.082, 0)),      // the mark at the top
    button(-0.07, 0.02, '#c81e28'), button(-0.045, 0.02, '#1f8f86'), button(0.07, 0.02, '#2f9e44'), button(0.045, 0.02, '#e08a1e'),
    button(-0.058, -0.014, '#e8e6e0'), button(0.058, -0.014, '#e8e6e0'),
    part(new THREE.CylinderGeometry(0.014, 0.014, 0.014, 14), '#0c0d10', at(0, -0.014, 0.014, Math.PI / 2)),
    part(new THREE.CylinderGeometry(0.016, 0.016, 0.16, 8), dark, at(0, 0, -0.085, Math.PI / 2)),
  );
  const glove = '#17181c';
  const hands = merge(...[-1, 1].flatMap((s) => [
    part(new THREE.CapsuleGeometry(0.024, 0.042, 3, 8), glove, at(s * 0.124, 0.002, 0.008)),
    part(new THREE.CapsuleGeometry(0.0115, 0.03, 2, 6), glove, at(s * 0.1, 0.034, 0.02, 0, 0, s * 0.9)),       // thumb
    part(box(0.012, 0.05, 0.03), '#b3121d', at(s * 0.15, 0.002, 0.01)),
  ]));
  // one unit long, from the elbow up its own y
  const arm = merge(
    part(new THREE.CylinderGeometry(0.03, 0.043, 0.86, 10), '#8f1a22', at(0, 0.43, 0)),
    part(new THREE.CylinderGeometry(0.03, 0.031, 0.14, 10), glove, at(0, 0.93, 0)),
    part(new THREE.SphereGeometry(0.043, 10, 6).scale(1, 0.2, 1), '#8f1a22', at(0, 0, 0)),
  );
  const pod = (s: number) => [
    part(new THREE.CapsuleGeometry(0.031, 0.07, 3, 10), dark, at(s * 0.228, 0.385, -NOSE + 0.055, Math.PI / 2)),
    part(box(0.05, 0.012, 0.05), dark, at(s * 0.2, 0.372, -NOSE + 0.06)),
  ];
  const housing = merge(
    ...pod(-1), ...pod(1),
    part(box(0.3, 0.045, 0.016), dark, at(0, 0.31, 1.069)),
    part(box(DASH.w + 0.012, DASH.h + 0.01, 0.018), dark, at(0, DASH.y, DASH.z - 0.0105, DASH.tilt)),
    part(box(0.09, 0.05, 0.014), dark, at(0, 0.588, DASH.z - 0.018)),
  );
  const lens = merge(...[-1, 1].map((s) => part(new THREE.CylinderGeometry(0.026, 0.026, 0.012, 14), '#f4f2ea', at(s * 0.228, 0.385, -NOSE - 0.014, Math.PI / 2))));
  const strips = merge(...[-1, 1].map((s) => part(box(0.014, 0.24, 0.014), '#7a0f14', at(s * 0.5, 0.93, 1.441))));
  const bar = part(box(0.27, 0.026, 0.01), '#7a0f14', at(0, 0.31, 1.079));
  const screen = new THREE.PlaneGeometry(DASH.w, DASH.h);
  return { wheel, hands, arm, housing, lens, strips, bar, screen };
}

// ------------------------------------------------------------------------------------------------ shared materials
type Lamp = 'headOff' | 'headOn' | 'tailOff' | 'tailOn' | 'brake';
/** emission, as the traffic's lamps have it (src/npc/cars/material.ts) */
const LAMPS: Record<Lamp, [string, number]> = {
  headOff: ['#fff6e2', 0.12], headOn: ['#fff6e2', 6], tailOff: ['#ff0a05', 0.02], tailOn: ['#ff0a05', 0.45], brake: ['#ff0a05', 1.5],
};

interface Kit { geo: ReturnType<typeof build>; paint: THREE.Material; lamps: Record<Lamp, THREE.MeshStandardMaterial>; ground: THREE.ShaderMaterial }
let kit: Kit | null = null;
function shared(paint: THREE.Material): Kit {
  if (kit) return kit;
  const lamps = {} as Kit['lamps'];
  for (const k of Object.keys(LAMPS) as Lamp[]) {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.3, metalness: 0.05, emissive: LAMPS[k][0] });
    m.name = `RaceCar:${k}`;
    lamps[k] = finalizeMaterial(m, 'emissive');
  }
  return kit = { geo: build(), paint, lamps, ground: beamMaterial() };
}

/** the traffic's pool of light, on points of its own (beam.ts) instead of a flat patch */
function beamMaterial() {
  const m = groundMaterial();
  m.name = 'racecar-beam';
  m.side = THREE.DoubleSide;
  m.vertexShader = /* glsl */ `
attribute vec3 aLook;
varying vec2 vUv2;
varying vec3 vK;
uniform float uGlow;
#include <fog_pars_vertex>
void main() {
  vUv2 = aLook.xy;
  vK = vec3( 0.0, uGlow * aLook.z, 0.0 );
  vec4 mvPosition = viewMatrix * vec4( position, 1.0 );
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
  m.uniforms.uGlow = { value: 0 };
  return m;
}

// ------------------------------------------------------------------------------------------------ one car
export class RaceCarLive {
  readonly group = new THREE.Group();
  /** 'auto': on in the dark and in the wet; H switches the driver's own */
  lights: LightSwitch = 'auto';
  /** redraw the dash (only in the car you sit in, seen from the seat) */
  dashOn = false;
  readonly pack = new Pack();
  private readonly kit: Kit;
  private readonly wheel = new THREE.Group();
  private readonly hands: THREE.Mesh;
  private readonly arms: THREE.Mesh[];
  private readonly lens: THREE.Mesh;
  private readonly strips: THREE.Mesh;
  private readonly bar: THREE.Mesh;
  private readonly pool: THREE.Mesh;
  private readonly beam = new Beam();
  /** what the headlights fall on (set by whoever puts the car on the road) */
  world: BuggyWorld | null = null;
  private readonly screen: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>;
  private canvas: CanvasRenderingContext2D | null = null;
  private drawnAt = -1e9;
  private last = 0;
  private occupied = false;
  private readonly v = new THREE.Vector3();

  constructor(paint: THREE.Material) {
    const k = this.kit = shared(paint), g = k.geo;
    this.group.name = 'racecar:live';
    const add = <T extends THREE.Mesh>(m: T, name: string, parent: THREE.Object3D = this.group) => { m.name = name; m.receiveShadow = true; parent.add(m); return m; };
    this.wheel.position.copy(WHEEL);
    this.wheel.rotation.x = WHEEL_TILT;
    this.group.add(this.wheel);
    add(new THREE.Mesh(g.wheel, k.paint), 'steering-wheel', this.wheel);
    this.hands = add(new THREE.Mesh(g.hands, k.paint), 'hands', this.wheel);
    this.arms = ELBOW.map((p, i) => { const a = add(new THREE.Mesh(g.arm, k.paint), `forearm-${i}`); a.position.copy(p); return a; });
    add(new THREE.Mesh(g.housing, k.paint), 'housings');
    this.lens = add(new THREE.Mesh(g.lens, k.lamps.headOff), 'headlights');
    this.strips = add(new THREE.Mesh(g.strips, k.lamps.tailOff), 'tail-lights');
    this.bar = add(new THREE.Mesh(g.bar, k.lamps.tailOff), 'brake-light');
    // the picture is drawn at the screen's own brightness, whatever the scene is exposed for
    const mat = new THREE.MeshBasicMaterial({ color: '#05070a', map: blank(), fog: false });
    this.screen = add(new THREE.Mesh(g.screen, finalizeMaterial(mat, 'emissive')), 'dash');
    this.screen.position.set(0, DASH.y, DASH.z);
    this.screen.rotation.x = DASH.tilt;

    const pg = new THREE.BufferGeometry(), dyn = (a: THREE.BufferAttribute) => a.setUsage(THREE.DynamicDrawUsage);
    pg.setAttribute('position', dyn(new THREE.BufferAttribute(this.beam.pos, 3)));
    pg.setAttribute('aLook', dyn(new THREE.BufferAttribute(this.beam.look, 3)));
    pg.setIndex(dyn(new THREE.BufferAttribute(this.beam.index, 1)));
    this.pool = add(new THREE.Mesh(pg, k.ground), 'headlight-pool');
    this.pool.frustumCulled = false; this.pool.renderOrder = 1; this.pool.visible = false;
    this.group.traverse((o) => { o.userData.dynamic = true; o.userData.collider = false; });
    this.setOccupied(false);
    this.steer(0);
  }

  setOccupied(on: boolean) {
    this.occupied = on;
    this.hands.visible = on;
    for (const a of this.arms) a.visible = on;
    if (!on) { this.lights = 'auto'; this.dashOn = false; }
  }

  /** are the headlights lit now? */
  get lit() { return lampsWanted(this.lights, this.occupied, env.night, env.precipitation !== 'none' ? env.precipIntensity : 0); }
  toggleLights() { this.lights = this.lit ? 'off' : 'on'; return this.lit; }

  /** everything on, for the loader's shader warm-up */
  warm() { this.setOccupied(true); this.pool.visible = true; this.drawDash(null); }

  private steer(angle: number) {
    this.wheel.rotation.z = -angle * RATIO;
    this.wheel.updateMatrix();
    for (let i = 0; i < 2; i++) {
      const v = this.v.copy(GRIP[i]).applyMatrix4(this.wheel.matrix).sub(ELBOW[i]), len = v.length();
      this.arms[i].quaternion.setFromUnitVectors(UP, v.divideScalar(len));
      this.arms[i].scale.set(1, len, 1);
    }
  }

  update(body: BuggyBody) {
    const now = performance.now(), dt = Math.min(0.1, (now - this.last) / 1000), L = this.kit.lamps, lit = this.lit;
    this.last = now;
    this.steer(body.steer);
    for (const k of Object.keys(LAMPS) as Lamp[]) L[k].emissiveIntensity = LAMPS[k][1] / (0.35 + 2.65 * env.night); // (the 'emissive' kind scales with the night)
    this.lens.material = lit ? L.headOn : L.headOff;
    this.strips.material = body.braking ? L.brake : lit ? L.tailOn : L.tailOff;
    this.bar.material = body.braking ? L.brake : L.tailOff;

    const glow = 0.8 * Math.max(0, Math.min(1, (env.night - 0.1) * 1.6)) / Math.max(env.exposure, 0.2);
    this.pool.visible = lit && glow > 0.01 && !body.tipped && this.world !== null;
    if (this.pool.visible) {
      this.beam.lay(body, this.world!);
      this.kit.ground.uniforms.uGlow.value = glow;
      const g = this.pool.geometry;
      g.getAttribute('position').needsUpdate = g.getAttribute('aLook').needsUpdate = g.index!.needsUpdate = true;
      g.setDrawRange(0, this.beam.count);
    }
    if (this.occupied) this.pack.step(dt, body);
    if (this.dashOn && now - this.drawnAt > 66) { this.drawnAt = now; this.drawDash(body); }
  }

  private drawDash(body: BuggyBody | null) {
    const mat = this.screen.material;
    if (!this.canvas) {
      const el = document.createElement('canvas');
      el.width = TEX_W; el.height = TEX_H;
      this.canvas = el.getContext('2d')!;
      const t = new THREE.CanvasTexture(el);
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
      mat.map = t;
    }
    mat.color.setScalar(1.1 / Math.max(env.exposure, 0.2));
    if (body) paintDash(this.canvas, body, this.pack, this.lit);
    mat.map!.needsUpdate = true;
  }

  dispose() {
    this.pool.geometry.dispose();
    this.screen.material.map?.dispose();
    this.screen.material.dispose();
  }
}

/** a one-pixel picture, so a screen that is off has the program of one that is on */
function blank() {
  const t = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true;
  return t;
}

function paintDash(c: CanvasRenderingContext2D, body: BuggyBody, pack: Pack, lit: boolean) {
  const W = TEX_W, H = TEX_H, d = dashBars(body, pack), GREY = '#97a1ad', PALE = '#f4f6f8', OFF = '#1a1e24';
  c.fillStyle = '#06080b'; c.fillRect(0, 0, W, H);
  // along the top: a strip that fills with speed
  const step = W / LEDS;
  for (let i = 0; i < LEDS; i++) {
    c.fillStyle = i < d.leds ? (i < LEDS * 0.5 ? '#35d05a' : i < LEDS * 0.8 ? '#ffb21e' : '#ff3524') : OFF;
    c.fillRect(i * step + 4, 6, step - 8, 18);
  }
  const text = (s: string, x: number, y: number, px: number, col: string, align: CanvasTextAlign = 'left') => {
    c.font = fontCss('sans-bold', px); c.fillStyle = col; c.textAlign = align; c.textBaseline = 'alphabetic'; c.fillText(s, x, y);
  };
  // speed in the middle, a gauge on each side, then the gear, and the lamps at the ends
  text(String(d.mph), W / 2 + 18, 182, 176, PALE, 'right');
  text('MPH', W / 2 + 34, 182, 46, GREY);
  text(d.gear, W / 2 + 84, 122, 84, pack.kw < -0.5 ? '#38a5ff' : PALE, 'center');
  const gauge = (x: number, value: string, unit: string, k: number, col: string) => {
    text(value, x, 112, 76, PALE);
    const w = c.measureText(value).width;
    text(unit, x + w + 8, 112, 40, GREY);
    c.fillStyle = OFF; c.fillRect(x, 136, 226, 42);
    c.fillStyle = col; c.fillRect(x, 136, 226 * Math.max(0, Math.min(1, k)), 42);
  };
  const regen = pack.kw < -0.5;
  gauge(152, String(Math.round(pack.charge * 100)), '%', pack.charge, pack.charge > 0.2 ? '#35d05a' : '#ff3524');
  gauge(822, String(Math.abs(Math.round(pack.kw))), regen ? 'kW IN' : 'kW', d.power, regen ? '#38a5ff' : '#ffb21e');
  // the aero's state, under a small stop light
  const half = (y: number, s: string, col: string) => {
    c.fillStyle = col; c.fillRect(W - 124, y, 112, 68);
    text(s, W - 68, y + 46, 34, col === '#11151a' ? '#46505b' : '#ffffff', 'center');
  };
  const lamp = (x: number, a: string, b: string, on: boolean, col: string) => {
    c.fillStyle = on ? col : '#11151a'; c.fillRect(x, 40, 112, 146);
    text(a, x + 56, 104, 38, on ? '#ffffff' : '#46505b', 'center');
    text(b, x + 56, 150, 38, on ? '#ffffff' : '#46505b', 'center');
  };
  lamp(12, 'HEAD', 'LTS', lit, '#1b7f4d');
  half(40, 'STOP', body.braking ? '#d11a1a' : '#11151a');
  half(118, body.flap > 0.5 ? 'OPEN' : body.flap < -0.5 ? 'BRAKE' : 'GRIP', body.flap > 0.5 ? '#1b7f4d' : body.flap < -0.5 ? '#d11a1a' : '#1f5fa8');
}
