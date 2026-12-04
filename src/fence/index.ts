/**
 * The Fence on the Cut: a shared, spray-paintable object (its own chunk; see installFence).
 *
 *   const fence = await import('./fence').then((m) => m.installFence(api, { shared }));
 *   // render loop: fence.update(dt)
 *
 * - geometry.ts: posts + rails of built-up paint, one atlas island per surface (core.makeLayout)
 * - atlas.ts:    the paint atlas on the GPU (render-target splats, mirrored bit-for-bit by core's CPU raster)
 * - sync.ts:     server ordering, pending local strokes, offline mode (shared key 'fence')
 * - tool.ts:     the spray can (P), ui.ts: palette / nozzle panel (on touch: the colour tray, src/ui/touch)
 * - can.ts:      the can in the painter's hand (or the first-person view), the nozzle the mist leaves from
 * - core.ts:     what the client and server/keys/fence.mjs share (layout, ops, limits, dabs, rasterizer)
 * Placement: data/fence/placement.json (lidar-verified; blender/fence/NOTES.md).
 */
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import placement from '../../data/fence/placement.json';
import { FenceAtlas } from './atlas';
import { DEFAULT_BASE, hexToInt, makeLayout, type BaseCoat, type FenceSpec, type StrokeOp } from './core';
import { buildColliderGeometry, buildFenceGeometry, postPositions, type FenceFrame } from './geometry';
import type { SharedStateClient } from './iface';
import { FenceSync } from './sync';
import { SprayTool } from './tool';
import { PALETTE, SprayPanel } from './ui';
import { finalizeMaterial } from '../render/materials';

export type { SharedStateClient } from './iface';

export interface FenceApp {
  scene: THREE.Scene;
  camera: THREE.Camera;
  renderer: THREE.WebGLRenderer;
  terrain?: { heightAt(x: number, y: number): number } | null;
  /** the player controller; its `collider` (ColliderSet) gets the fence's collision proxy */
  player?: { collider?: unknown; eye?: (out?: THREE.Vector3) => THREE.Vector3 } | null;
}

export interface FenceOptions {
  /** shared state client (src/net/shared.ts); null / absent = offline, paint stays local */
  shared?: SharedStateClient | null;
  /** stroke id prefix: the local player's id when known (unique per session either way) */
  author?: string;
  /** keyboard + mouse + panel (default true) */
  input?: boolean;
  /** key that equips the can (default 'KeyP') */
  key?: string;
  /** what a server-relative snapshot URL resolves against: the multiplayer server's http(s) address */
  snapshotBase?: string | null;
}

export interface FenceHandle {
  readonly group: THREE.Group;
  readonly mesh: THREE.Mesh;
  readonly atlas: FenceAtlas;
  readonly sync: FenceSync;
  readonly tool: SprayTool;
  readonly layout: ReturnType<typeof makeLayout>;
  /** local frame (east, north) of the fence middle, its bearing and ground height */
  readonly placement: typeof placement;
  /** world <-> fence frame */
  toWorld(x: number, y: number, z: number, out?: THREE.Vector3): THREE.Vector3;
  update(dt: number): void;
  /** paint a ready-made stroke as the local player (tests, scripted painting) */
  paint(op: StrokeOp): void;
  /** the player is within a few metres of the Fence (where the "open the spray can" hint shows; touch: the CAN button) */
  near(): boolean;
  dispose(): void;
}

const session = () => Math.random().toString(36).slice(2, 8);

/**
 * Shadow depth for an opaque textured caster without the texture: three copies `material.map` onto whatever depth
 * material renders a caster, which makes a `uv` depth program that nothing else uses (and that compiled late, the
 * first time the caster came within its shadow distance). This one ignores the map, so the plain depth program
 * every untextured caster already uses draws it.
 */
function plainDepth(): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial();
  Object.defineProperty(m, 'map', { get: () => null, set: () => { /* opaque: the colour never matters to depth */ } });
  return m;
}

const _inv = new THREE.Matrix4();
const eyeAt = new THREE.Vector3();
const _ray = new THREE.Ray();

/**
 * Mesh.raycast through the geometry's MeshBVH (hits carry uv, which the spray tool paints by). Written here rather
 * than three-mesh-bvh's acceleratedRaycast: that one imports BatchedMesh, which would land in the main chunk
 * (three and three-mesh-bvh live there).
 */
function bvhRaycast(this: THREE.Mesh, raycaster: THREE.Raycaster, out: THREE.Intersection[]) {
  const bvh = (this.geometry as THREE.BufferGeometry & { boundsTree?: MeshBVH }).boundsTree;
  if (!bvh) { THREE.Mesh.prototype.raycast.call(this, raycaster, out); return; }
  _inv.copy(this.matrixWorld).invert();
  _ray.copy(raycaster.ray).applyMatrix4(_inv);
  const side = (this.material as THREE.Material).side;
  for (const h of bvh.raycast(_ray, side)) {
    h.point.applyMatrix4(this.matrixWorld);
    h.distance = h.point.distanceTo(raycaster.ray.origin);
    if (h.distance < raycaster.near || h.distance > raycaster.far) continue;
    h.object = this;
    out.push(h);
  }
}

function fenceMaterial(map: THREE.Texture): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ map, roughness: 0.58, metalness: 0, name: 'fence-paint' });
  // the atlas stores sRGB bytes in a linear render target: decode in the shader
  mat.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
#ifdef USE_MAP
  vec4 cmPaint = texture2D( map, vMapUv );
  diffuseColor *= vec4( sRGBTransferEOTF( vec4( cmPaint.rgb, 1.0 ) ).rgb, 1.0 );
#endif`);
  };
  finalizeMaterial(mat, 'hard');
  // 'hard' treats green-dominant albedo as moss (mottled, extra bump); paint is paint whatever its colour
  const fin = mat.onBeforeCompile;
  mat.onBeforeCompile = (shader, renderer) => {
    fin.call(mat, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace(/float leafy = [^;]+;/, 'float leafy = 0.0;');
  };
  const key = mat.customProgramCacheKey.bind(mat);
  mat.customProgramCacheKey = () => `${key()}|fence`;
  return mat;
}

export async function installFence(app: FenceApp, opts: FenceOptions = {}): Promise<FenceHandle> {
  const t0 = performance.now();
  const spec = placement as unknown as FenceSpec & typeof placement;
  const layout = makeLayout(spec);
  const base: BaseCoat = placement.base ? { rail: hexToInt(placement.base.rail), post: hexToInt(placement.base.post) } : DEFAULT_BASE;

  // frame: middle of the fence on the ground; +x along the bearing, +z to its right-hand side (the south face)
  const [cx, cy] = placement.center;
  const brg = THREE.MathUtils.degToRad(placement.bearing);
  const east = Math.sin(brg), north = Math.cos(brg);
  const ground = (x: number, y: number) => app.terrain?.heightAt(x, y) ?? placement.ground;
  const g0 = ground(cx, cy);
  const posts = postPositions(layout);
  const frame: FenceFrame = { posts, ground: posts.map((s) => ground(cx + east * s, cy + north * s) - g0) };

  const group = new THREE.Group();
  group.name = 'fence';
  group.position.set(cx, g0, -cy);
  group.rotation.y = Math.atan2(north, east); // local +x → three (east, -north)

  const atlas = new FenceAtlas(app.renderer, layout, (t) => { mat.map = t; });
  atlas.snapshotBase = opts.snapshotBase ?? null;
  const mat = fenceMaterial(atlas.texture);
  const geo = buildFenceGeometry(layout, frame);
  geo.boundsTree = new MeshBVH(geo);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'fence-paint';
  mesh.raycast = bvhRaycast;
  mesh.castShadow = true;
  mesh.customDepthMaterial = plainDepth();
  mesh.receiveShadow = true;
  mesh.userData.shadowMaxDist = 160;
  mesh.userData.collider = false; // the proxy below collides
  group.add(mesh);

  const collider = new THREE.Mesh(buildColliderGeometry(layout, frame));
  collider.name = 'fence-collider';
  collider.visible = false; // never drawn; added to the player's ColliderSet as its own body 'fence'
  group.add(collider);

  app.scene.add(group);
  group.updateMatrixWorld(true);
  group.traverse((o) => { o.matrixAutoUpdate = false; }); // C5: static once placed

  const col = (app.player as { collider?: { add?: (id: string, m: THREE.Mesh[], o?: { sync?: boolean }) => Promise<void> } } | null)?.collider;
  void col?.add?.('fence', [collider], { sync: true });

  const sync = new FenceSync(atlas, opts.shared ?? null, { base });
  sync.start();
  atlas.update();

  const author = (opts.author ?? 'p').replace(/[^\w-]/g, '').slice(0, 20) + '.' + session();
  const tool = new SprayTool(app.camera, app.scene, mesh, layout, sync, author,
    () => (app.player as { collider?: { raycastFirst?: unknown } } | null)?.collider as never,
    app.player?.eye ? (() => app.player!.eye!(eyeAt)) : null);

  // programs: the paint material (scene lights), the atlas passes and the tool helpers, before the first frame
  atlas.compile();
  for (const h of tool.helpers) h.visible = true;
  for (const o of [group, ...tool.helpers]) await app.renderer.compileAsync(o, app.camera, app.scene);
  for (const h of tool.helpers) h.visible = false;

  // input
  const disposers: (() => void)[] = [];
  let panel: SprayPanel | null = null;
  let hint: HTMLDivElement | null = null;
  const fenceBox = new THREE.Box3().setFromObject(mesh);
  const near = new THREE.Vector3();
  const HINT_DIST = 6; // m from the Fence's bounding box
  const isNear = () => {
    const feet = (app.player as { feet?: THREE.Vector3 } | null)?.feet ?? app.camera.position;
    return fenceBox.distanceToPoint(near.copy(feet)) < HINT_DIST;
  };
  if (opts.input !== false) {
    panel = new SprayPanel((c, custom) => tool.setColor(c, custom), (i) => tool.setSize(i));
    const render = () => {
      if (!panel) return;
      panel.visible = tool.equipped;
      panel.render({ color: tool.color, custom: tool.custom, size: tool.size, online: sync.online });
    };
    tool.onChange = render;
    render();
    const typing = (e: Event) => (e.target as HTMLElement | null)?.closest?.('input, textarea, [contenteditable]') != null;
    const key = opts.key ?? 'KeyP';
    const onKey = (e: KeyboardEvent) => {
      if (typing(e) || e.repeat) return;
      if (e.code === key) { tool.setEquipped(!tool.equipped); return; }
      if (!tool.equipped) return;
      const d = /^Digit([1-9])$/.exec(e.code);
      if (d) {
        const i = Number(d[1]) - 1;
        if (i < PALETTE.length) tool.setColor(PALETTE[i].c);
        else tool.setColor(tool.custom, true);
      }
      if (e.code === 'BracketLeft') tool.setSize(tool.size - 1);
      if (e.code === 'BracketRight') tool.setSize(tool.size + 1);
    };
    const onDown = (e: MouseEvent) => {
      if (e.button !== 0 || !tool.equipped || typing(e) || (e.target as HTMLElement)?.closest?.('#fence-panel')) return;
      if (document.pointerLockElement || (e.target as HTMLElement)?.id === 'scene') tool.setSpraying(true);
    };
    // mouse wheel = nozzle size while the can is out (the panel's nozzle buttons can't be clicked with the pointer locked).
    // Capture phase on window, so the third-person camera's wheel zoom (window, bubble) never sees it.
    let wheelAcc = 0;
    const onWheel = (e: WheelEvent) => {
      if (!tool.equipped || typing(e) || (e.target as Element | null)?.closest?.('#mm-full, #overlay')) return;
      e.stopPropagation();
      wheelAcc += e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
      if (Math.abs(wheelAcc) >= 60) { tool.setSize(tool.size + (wheelAcc < 0 ? 1 : -1)); wheelAcc = 0; } // wheel up = bigger
    };
    addEventListener('wheel', onWheel, { capture: true, passive: true });
    disposers.push(() => removeEventListener('wheel', onWheel, { capture: true }));
    const onUp = (e: MouseEvent) => { if (e.button === 0) tool.setSpraying(false); };
    const onBlur = () => tool.setSpraying(false);
    addEventListener('keydown', onKey);
    addEventListener('mousedown', onDown);
    addEventListener('mouseup', onUp);
    addEventListener('blur', onBlur);
    document.addEventListener('pointerlockchange', onBlur);
    disposers.push(() => {
      removeEventListener('keydown', onKey); removeEventListener('mousedown', onDown); removeEventListener('mouseup', onUp);
      removeEventListener('blur', onBlur); document.removeEventListener('pointerlockchange', onBlur);
    });
    // walk up to the Fence: a hint to open the can (hidden while it's out, or when the pointer isn't in the game)
    hint = document.createElement('div');
    hint.id = 'fence-hint';
    hint.className = 'ui-panel ui-toast';
    hint.innerHTML = `<kbd>${key.replace(/^Key/, '')}</kbd> open the spray can`;
    hint.style.cssText = 'position:fixed;left:50%;bottom:22%;transform:translateX(-50%);pointer-events:none;z-index:15';
    hint.hidden = true;
    document.body.appendChild(hint);
    const h = hint;
    disposers.push(() => h.remove());
    let online = sync.online;
    disposers.push(() => panel?.dispose());
    const poll = setInterval(() => { if (sync.online !== online) { online = sync.online; render(); } }, 1000);
    disposers.push(() => clearInterval(poll));
  }

  dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'fence', id: 'fence' } }));
  performance.measure?.('cm:fence', { start: t0, end: performance.now() });

  return {
    group, mesh, atlas, sync, tool, layout, placement,
    toWorld: (x, y, z, out = new THREE.Vector3()) => out.set(x, y, z).applyMatrix4(group.matrixWorld),
    update(dt: number) {
      tool.update(dt);
      if (tool.equipped) panel?.setAim(!!tool.hit);
      if (hint) {
        const show = !tool.equipped && !!document.pointerLockElement && isNear();
        if (hint.hidden === show) hint.hidden = !show;
      }
      atlas.update();
    },
    paint(op: StrokeOp) { sync.paint(op); atlas.update(); },
    near: isNear,
    dispose() {
      for (const d of disposers) d();
      tool.dispose();
      sync.stop();
      app.scene.remove(group);
      geo.boundsTree = undefined;
      geo.dispose(); collider.geometry.dispose(); mat.dispose(); atlas.dispose();
    },
  };
}
