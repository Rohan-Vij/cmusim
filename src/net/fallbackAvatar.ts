import * as THREE from 'three';
import { decodeCostume, slotColours, SLOT } from '../avatar/costume';
import { personLod0 } from '../characters/geometry';
import { landscapeMaterial } from '../render/materials';
import type { AvatarInstance } from './avatarTypes';
import type { PlayerState } from '../player/state';

/**
 * Stand-in remote player until src/avatar lands: the crowd's placeholder person (~300 triangles, one draw)
 * in the player's costume colours (skin, hair on the crown, top, bottoms: src/avatar/costume.ts; a shirt colour from
 * the name when there is no costume), plus a floating name label (one sprite). Same AvatarInstance shape as
 * src/avatar's createAvatar, so the integrator can swap the factory without touching anything else.
 *
 * One shared material (the landscape 'object' material: vertex colours, same shading as site objects), so
 * every fallback avatar uses the same program; labels share one SpriteMaterial program.
 */
const LABEL_DIST = 45; // m: names further away are hidden
const LABEL_W = 256, LABEL_H = 64;

let sharedMaterial: THREE.MeshStandardMaterial | null = null;
/** the placeholder person's trousers and skin (src/characters/geometry.ts), as linear vertex colours */
const TROUSERS = new THREE.Color('#2f3442');
const SKIN = new THREE.Color('#c99a78');
let baseGeometry: THREE.BufferGeometry | null = null;

function material() {
  return (sharedMaterial ??= landscapeMaterial('object'));
}

/** Person geometry facing -Z (three.js yaw 0), feet at the origin. */
function geometry() {
  if (!baseGeometry) {
    baseGeometry = personLod0();
    baseGeometry.rotateY(Math.PI / 2); // the crowd mesh faces +X
    baseGeometry.deleteAttribute('aLimb');
  }
  return baseGeometry;
}

/** Stable colour from a string (player name / id). */
function hue(seed: string): number {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) h = Math.imul(h ^ seed.charCodeAt(i), 16777619);
  return ((h >>> 0) % 360) / 360;
}

export function createFallbackAvatar(opts: { name?: string; costume?: string; camera?: THREE.Camera; seed?: string }): AvatarInstance {
  // per-avatar geometry copy in its own colours (vertex colours: the shared material stays one program)
  const g = geometry().clone();
  const look = decodeCostume(opts.costume);
  const slots = look ? slotColours(look) : null;
  const shirt = slots ? new THREE.Color(slots[SLOT.top]) : new THREE.Color().setHSL(hue(opts.seed ?? opts.name ?? '?'), 0.55, 0.5);
  const col = g.getAttribute('color') as THREE.BufferAttribute;
  const pos = g.getAttribute('position') as THREE.BufferAttribute;
  const near = (i: number, c: THREE.Color) => Math.abs(col.getX(i) - c.r) + Math.abs(col.getY(i) - c.g) + Math.abs(col.getZ(i) - c.b) < 0.03;
  const trousers = slots ? new THREE.Color(slots[SLOT.bottom]) : null;
  const skin = slots ? new THREE.Color(slots[SLOT.skin]) : null;
  const hair = slots ? new THREE.Color(slots[SLOT.farHair]) : null;
  for (let i = 0; i < col.count; i++) {
    // the placeholder's shirt is the light grey (#d8d8d8 -> ~0.69 linear)
    if (col.getX(i) > 0.6 && Math.abs(col.getX(i) - col.getZ(i)) < 0.02) col.setXYZ(i, shirt.r, shirt.g, shirt.b);
    else if (trousers && near(i, TROUSERS)) col.setXYZ(i, trousers.r, trousers.g, trousers.b);
    else if (skin && hair && near(i, SKIN)) {
      const c = pos.getY(i) > 1.69 ? hair : skin; // the crown of the head is hair
      col.setXYZ(i, c.r, c.g, c.b);
    }
  }
  const body = new THREE.Mesh(g, material());
  body.name = 'player-body';
  body.castShadow = true;
  body.receiveShadow = false;
  body.userData.shadowMaxDist = 40; // C2: near players only

  const canvas = typeof document !== 'undefined' ? document.createElement('canvas') : null;
  let label: THREE.Sprite | null = null;
  let texture: THREE.CanvasTexture | null = null;
  if (canvas) {
    canvas.width = LABEL_W;
    canvas.height = LABEL_H;
    texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.generateMipmaps = false;
    texture.minFilter = THREE.LinearFilter;
    label = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, fog: false }));
    label.name = 'player-name';
    label.position.y = 2.15;
    label.scale.set(1.6, 0.4, 1);
    label.renderOrder = 10;
  }

  const draw = (name: string) => {
    if (!canvas || !texture) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, LABEL_W, LABEL_H);
    ctx.font = '600 34px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const w = Math.min(LABEL_W - 8, ctx.measureText(name).width + 28);
    ctx.fillStyle = 'rgba(16, 16, 20, 0.55)';
    ctx.beginPath();
    ctx.roundRect((LABEL_W - w) / 2, 8, w, LABEL_H - 16, 20);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.fillText(name, LABEL_W / 2, LABEL_H / 2 + 1, LABEL_W - 24);
    texture.needsUpdate = true;
  };
  draw(opts.name ?? '');

  const object = new THREE.Group();
  object.name = 'player';
  object.userData.dynamic = true; // C5
  object.add(body);
  if (label) object.add(label);
  const camPos = new THREE.Vector3();
  let bob = 0;

  return {
    object,
    update(state: PlayerState, anim: string, dt: number) {
      object.position.copy(state.position);
      object.rotation.set(0, state.heading, 0);
      // a little life: bob while walking / running, lean into flight
      const h = Math.hypot(state.velocity.x, state.velocity.z);
      if (anim === 'walk' || anim === 'run') {
        bob += dt * (anim === 'run' ? 11 : 7);
        body.position.y = Math.abs(Math.sin(bob)) * (anim === 'run' ? 0.06 : 0.03);
      } else body.position.y = 0;
      body.rotation.x = state.mode === 'fly' ? -Math.min(0.6, h / 60) : 0;
      if (label && opts.camera) {
        opts.camera.getWorldPosition(camPos);
        label.visible = camPos.distanceToSquared(object.position) < LABEL_DIST * LABEL_DIST;
      }
    },
    setName(name: string) { draw(name); },
    dispose() {
      g.dispose();
      texture?.dispose();
      (label?.material as THREE.SpriteMaterial | undefined)?.dispose();
      object.removeFromParent();
    },
  };
}
