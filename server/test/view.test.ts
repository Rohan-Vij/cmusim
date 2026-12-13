// RemoteAvatars (src/net/view.ts) without a browser: a fake avatar factory and a fake PlayersSource.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import type { AvatarInstance } from '../../src/net/avatarTypes.ts';
import type { PlayersSource, RemotePlayer } from '../../src/net/types.ts';

// the view listens on window events; Node has EventTarget + CustomEvent but no global addEventListener
const bus = new EventTarget();
const g = globalThis as unknown as Record<string, unknown>;
g.addEventListener ??= bus.addEventListener.bind(bus);
g.removeEventListener ??= bus.removeEventListener.bind(bus);
g.dispatchEvent ??= bus.dispatchEvent.bind(bus);
const { RemoteAvatars } = await import('../../src/net/view.ts');

function player(id: string, x: number, name = `P${id}`): RemotePlayer {
  return {
    id, name, anim: 'idle',
    state: { position: new THREE.Vector3(x, 0, 0), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0 },
  };
}

function source(list: RemotePlayer[]) {
  const cbs = new Set<() => void>();
  const s: PlayersSource & { set(l: RemotePlayer[]): void } = {
    list: () => list,
    onChange: (cb) => { cbs.add(cb); return () => cbs.delete(cb); },
    set(l) { list = l; for (const cb of cbs) cb(); },
  };
  return s;
}

function factory() {
  const made: { name?: string; updates: number; disposed: boolean; inst: AvatarInstance }[] = [];
  const f = (o: { name?: string }) => {
    const rec = { name: o.name, updates: 0, disposed: false, inst: null as unknown as AvatarInstance };
    rec.inst = {
      object: new THREE.Object3D(),
      update: (s) => { rec.updates++; rec.inst.object.position.copy(s.position); },
      setName: (n) => { rec.name = n; },
      dispose: () => { rec.disposed = true; rec.inst.object.removeFromParent(); },
    };
    made.push(rec);
    return rec.inst;
  };
  return { f, made };
}

test('creates, shows the nearest, renames and disposes avatars', () => {
  const camera = new THREE.PerspectiveCamera();
  const players = Array.from({ length: 20 }, (_, i) => player(String(i), i * 10));
  players.push(player('far', 5000));
  const src = source(players);
  const { f, made } = factory();
  let changed = 0;
  addEventListener('cmusim:scene-changed', () => changed++);
  const view = new RemoteAvatars(src, { camera, factory: f, maxVisible: undefined });
  assert.equal(view.count, 21);
  assert.ok(changed >= 1, 'scene-changed on add');
  view.update(1 / 60);
  const visible = view.group.children.filter((o) => o.visible);
  assert.equal(visible.length, 16, 'default maxVisible 16, even when undefined is passed');
  // the nearest 16 (x = 0..150) are the visible ones; the 300 m+ one is hidden
  assert.ok(visible.every((o) => o.position.x <= 150));
  assert.equal(made.find((m) => m.name === 'Pfar')!.updates, 0);

  // rename + leave
  src.set(players.slice(0, 3).map((p, i) => (i === 0 ? { ...p, name: 'Renamed' } : p)));
  assert.equal(view.count, 3);
  assert.equal(made[0].name, 'Renamed');
  assert.equal(made.filter((m) => m.disposed).length, 18);

  // warm-up template: in the scene during the warm-up, out of it (but alive) afterwards
  dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'begin' } }));
  assert.equal(view.group.children.length, 4);
  dispatchEvent(new CustomEvent('cmusim:warmup', { detail: { phase: 'end' } }));
  assert.equal(view.group.children.length, 3);
  view.dispose();
  assert.ok(made.every((m) => m.disposed));
});

test('a costume change is worn in place when the avatar can, else the avatar is rebuilt', () => {
  const camera = new THREE.PerspectiveCamera();
  const a = { ...player('a', 0), costume: 's2h0' };
  const b = { ...player('b', 5), costume: 's1h1' };
  const src = source([a, b]);
  const worn: string[] = [];
  let built = 0;
  // 'a' can wear costumes in place; 'b' cannot (no setCostume)
  const f = (o: { name?: string; costume?: string }) => {
    built++;
    const inst: AvatarInstance = {
      object: new THREE.Object3D(), update: () => {}, setName: () => {}, dispose: () => {},
    };
    if (o.name === 'Pa') inst.setCostume = (c) => { worn.push(c); return true; };
    return inst;
  };
  const view = new RemoteAvatars(src, { camera, factory: f });
  assert.equal(built, 2);
  src.set([{ ...a, costume: 's9h3t2b4p0' }, { ...b, costume: 's3h2' }]);
  assert.deepEqual(worn, ['s9h3t2b4p0']);
  assert.equal(built, 3, 'only the avatar without setCostume is rebuilt');
  src.set([{ ...a, costume: 's9h3t2b4p0' }, { ...b, costume: 's3h2' }]);
  assert.equal(built, 3, 'no change, no work');
  view.dispose();
});
