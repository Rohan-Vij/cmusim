import * as THREE from 'three';
import type { LandObject } from '../data';
import { objectMaterials } from '../landscape/objects';
import type { SignalClock } from './signals';
import type { NavData } from './types';

/**
 * Working lamps for the site's traffic and pedestrian signals (src/landscape/objects.ts draws every lens lit): a cap over
 * each lens, dark or lit by the signal clock, in two InstancedMeshes (`npc:lamps`, `npc:ped-lamps`) on the objects' own
 * emissive material (the program they already use). A head shows the light of the nearest lane that drives towards it, a
 * pedestrian display that of the crosswalk it faces along. Checked four times a second, written only when a light changes;
 * a head whose tile the object LOD hides is left out too.
 */
const COLOURS = [['#3cff7a', '#0b2014'], ['#ffb21f', '#241a08'], ['#ff3b2f', '#260b09']].map((p) => p.map((c) => new THREE.Color(c)));
for (const p of COLOURS) p[1].multiplyScalar(0.35);   // (the emissive kind glows several times brighter at night)
const WALK = new THREE.Color('#f4f7ff').multiplyScalar(0.9), HAND = new THREE.Color('#ff7a1a'), OFF = new THREE.Color('#0d0804');
const EVERY = 0.25;

export type NavForLamps = Pick<NavData, 'lanes' | 'junctions' | 'edges'>;
const rad = (d: number) => (d * Math.PI) / 180;

/** The lane whose drivers look at a signal head (its lenses face compass heading `facing`, radians), or -1. */
export function laneOfHead(nav: NavForLamps, x: number, y: number, facing: number): number {
  let best = -1, bs = Infinity;
  for (const j of nav.junctions) {
    if (j.control !== 'signal' || Math.hypot(j.at[0] - x, j.at[1] - y) > 45) continue;
    const far = Math.hypot(j.at[0] - x, j.at[1] - y);
    for (const l of nav.lanes) {
      if (l.junction !== j.id || l.bus) continue;
      const e = l.path[l.path.length - 1], b = l.path[l.path.length - 2];
      const h = Math.atan2(e[0] - b[0], e[1] - b[1]), c = -Math.cos(h - facing);
      // drivers see it coming towards them; a head nobody drives at follows the traffic going the other way
      const turn = c > 0.5 ? (1 - c) * 20 : c < -0.7 ? 60 : 90;
      const side = Math.abs((x - e[0]) * Math.cos(h) - (y - e[1]) * Math.sin(h));
      const s = far * 2 + turn + side;
      if (s < bs) { bs = s; best = l.id; }
    }
  }
  return best;
}

/** The signalled crosswalk a pedestrian display belongs to (it faces the people walking towards it), or -1. */
export function crossingOf(nav: NavForLamps, clock: Pick<SignalClock, 'signalled'>, x: number, y: number, facing: number): number {
  let best = -1, bs = 14;
  nav.edges.forEach((e, i) => {
    if (e.kind !== 'crosswalk' || !clock.signalled(i)) return;
    const a = e.path[0], b = e.path[e.path.length - 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    for (const [p, q] of [[a, b], [b, a]]) {   // the display stands by p and looks towards q
      const c = ((q[0] - p[0]) * Math.sin(facing) + (q[1] - p[1]) * Math.cos(facing)) / l;
      const s = Math.hypot(p[0] - x, p[1] - y) + (1 - c) * 9;
      if (s < bs) { bs = s; best = i; }
    }
  });
  return best;
}

interface Lamp { at: THREE.Matrix4; /** lane or crosswalk edge */ of: number; /** 0 green 1 yellow 2 red; -1 pedestrian */ lens: number; tile: THREE.Object3D | null }

export function makeLamps(objects: readonly LandObject[], nav: NavData, clock: SignalClock, ground: (x: number, y: number) => number, scene: THREE.Object3D) {
  const heads: Lamp[] = [], peds: Lamp[] = [];
  const tiles = new Map<string, THREE.Object3D>();
  scene.traverse((o) => { if (o.name.startsWith('tile:objects:') && (o as THREE.LOD).isLOD) tiles.set(o.name.slice(13), (o as THREE.LOD).levels[0].object); });
  const base = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), one = new THREE.Vector3(1, 1, 1);
  for (const o of objects) {
    const mast = o.type === 'traffic_signal';
    if (!mast && o.type !== 'ped_signal') continue;
    base.compose(new THREE.Vector3(o.x, ground(o.x, o.y), -o.y), q.setFromAxisAngle(up, rad(-o.heading)), one);
    const at = (x: number, y: number, z: number, turn = 0) => base.clone().multiply(new THREE.Matrix4().makeRotationY(turn).setPosition(x, y, z));
    const tile = tiles.get(`${Math.floor(o.x / 64)},${Math.floor(o.y / 64)}:far`) ?? null;
    if (mast) {
      const L = o.length ?? 7, h = rad(o.heading);
      for (const f of [0.55, 0.95]) {
        const lane = laneOfHead(nav, o.x + Math.sin(h) * L * f, o.y + Math.cos(h) * L * f, h + Math.PI / 2);
        if (lane >= 0) for (let i = 0; i < 3; i++) heads.push({ at: at(0.156, 5.6 + 0.32 - i * 0.32, -L * f), of: lane, lens: 2 - i, tile });
      }
      const e = crossingOf(nav, clock, o.x, o.y, h + Math.PI / 2);
      if (e >= 0) peds.push({ at: at(0.343, 2.9, 0, -Math.PI / 2).multiply(new THREE.Matrix4().makeScale(0.73, 0.95, 1)), of: e, lens: -1, tile });
    } else {
      const e = crossingOf(nav, clock, o.x, o.y, rad(o.heading));
      const t = tiles.get(`${Math.floor(o.x / 64)},${Math.floor(o.y / 64)}:medium`) ?? tile;
      if (e >= 0) peds.push({ at: at(0, 2.6, -0.343), of: e, lens: -1, tile: t });
    }
  }
  const group = new THREE.Group();
  group.name = 'npc:signals';
  const mesh = (name: string, list: Lamp[], geo: THREE.BufferGeometry) => {
    const g = geo.toNonIndexed();
    g.deleteAttribute('uv');
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(g.getAttribute('position').count * 3).fill(1), 3));
    const m = new THREE.InstancedMesh(g, objectMaterials().emissive, Math.max(list.length, 1));
    m.name = name;
    m.count = 0;
    m.frustumCulled = false;  // the signals span the map
    m.matrixAutoUpdate = false;
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    m.setColorAt(0, OFF);
    group.add(m);
    return { m, list, state: new Int8Array(list.length).fill(-1) };
  };
  const sets = [mesh('npc:lamps', heads, new THREE.CylinderGeometry(0.106, 0.106, 0.036, 10).rotateZ(Math.PI / 2)),
    mesh('npc:ped-lamps', peds, new THREE.BoxGeometry(0.29, 0.33, 0.026))];
  let wait = 0;
  /** what a lamp shows: 0 hidden with its signal, 1 dark, 2 lit, 3 lit in the other colour */
  const look = (l: Lamp, time: number) => {
    if (l.tile && !l.tile.visible) return 0;
    if (l.lens >= 0) return clock.lamp(l.of, time) === l.lens ? 2 : 1;
    if (clock.walk(l.of, time)) return 3;
    return clock.walkLeft(l.of, time) > 0 && (time * 2) % 2 < 1 ? 1 : 2;   // the flashing hand while the last ones finish
  };
  return {
    group,
    heads: heads.length / 3, peds: peds.length,
    update(dt: number, time: number) {
      if ((wait -= dt) > 0) return;
      wait = EVERY;
      for (const s of sets) {
        let changed = false;
        for (let i = 0; i < s.list.length; i++) {
          const v = look(s.list[i], time);
          if (v !== s.state[i]) { s.state[i] = v; changed = true; }
        }
        if (!changed) continue;
        let n = 0;
        for (let i = 0; i < s.list.length; i++) {
          const v = s.state[i], l = s.list[i];
          if (!v) continue;
          s.m.setMatrixAt(n, l.at);
          s.m.setColorAt(n++, l.lens >= 0 ? COLOURS[l.lens][v === 2 ? 0 : 1] : v === 3 ? WALK : v === 2 ? HAND : OFF);
        }
        s.m.count = n;
        s.m.instanceMatrix.needsUpdate = true;
        s.m.instanceColor!.needsUpdate = true;
      }
    },
    dispose() { group.removeFromParent(); for (const s of sets) { s.m.geometry.dispose(); s.m.dispose(); } },
  };
}
