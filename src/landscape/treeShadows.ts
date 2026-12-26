import * as THREE from 'three';
import { env, envUniforms } from '../env';
import { bareMaterials } from './bareTrees';
import { solidMesh } from './solidTrees';
import type { TreeItem, TreeSet } from './trees';

/**
 * Tree shadows at low and medium (src/landscape/treeLow.ts): real shadows only near the camera, a soft ground blob
 * for every other tree.
 *
 * Near casters: per caster kind (a solid crown form at low, an archetype's LOD0 crown, wood or bare wood at medium) one
 * InstancedMesh on SHADOW_PROXY_LAYER (3), which only the sun's shadow camera sees (contract C2), refilled with the
 * trees within `radius` + `rest` m of the camera whenever the camera has moved half of `rest` (each refill makes the cached
 * shadow tiles redraw over the next half second, src/render/shadowCascades.ts: `rest` is what a flight covers meanwhile,
 * so a tree's real shadow is in the map before its blob goes). The cells' own tree meshes stop casting
 * (treeLow.ts flips their castShadow), so the shadow passes draw a few dozen trees instead of every cell in range.
 *
 * Ground blobs: one instanced draw of draped quads (the C3 exception, like the string lights: 2 triangles a tree,
 * ~6k for the map, culling it per cell would cost more than drawing it). Each quad sits on the terrain's local
 * plane under its tree, pushed away from the sun by the crown's height / tan(elevation) and stretched along the sun
 * as it gets lower. Strength follows the sun (elevation, intensity: gone at night and under overcast) and fades in
 * from radius - 2 m, where the real shadows stop. Black at alpha, no depth write.
 */
export interface CasterKind {
  name: string;
  geo: THREE.BufferGeometry;
  items: TreeItem[];
  /** instance matrix of a tree (default its own matrix) */
  matrix?: (it: TreeItem, out: THREE.Matrix4) => THREE.Matrix4;
  /** archetype crown: per-instance aLeaf with the thinned foliage depth material */
  leaf?: boolean;
  /** solid-crown kind (src/landscape/treeLow.ts): the solid material */
  solid?: boolean;
  /** leaf-off wood (src/landscape/bareTrees.ts): its material and depth variant (tertiary twigs don't cast) */
  bare?: boolean;
}

const BLOB_VERT = /* glsl */ `
uniform vec3 uSunDir;
uniform float uBlobK;
uniform vec2 uBlobNear;
attribute vec2 corner;
attribute vec4 aB0;
attribute vec4 aB1;
varying vec2 vUv;
varying float vA;
#include <fog_pars_vertex>
void main() {
  vec3 base = aB0.xyz;
  float r = aB0.w, h = aB1.x, hc = h * 0.6;
  float sl = length( uSunDir.xz );
  float cotE = min( sl / max( uSunDir.y, 0.05 ), 3.0 );
  vec2 dir = sl > 1e-3 ? - uSunDir.xz / sl : vec2( 1.0, 0.0 );
  vec2 c = base.xz + dir * hc * cotE;
  vec2 p = c + dir * corner.x * r * ( 1.1 + 0.4 * cotE ) + vec2( - dir.y, dir.x ) * corner.y * r * 1.1;
  float y = base.y + dot( aB1.yz, p - base.xz ) + 0.12;
  vec4 mvPosition = modelViewMatrix * vec4( p.x, y, p.y, 1.0 );
  vA = uBlobK * smoothstep( uBlobNear.x, uBlobNear.x + uBlobNear.y, distance( cameraPosition, base + vec3( 0.0, hc, 0.0 ) ) );
  vUv = corner;
  gl_Position = vA > 0.002 ? projectionMatrix * mvPosition : vec4( 2.0, 2.0, 2.0, 1.0 );
  #include <fog_vertex>
}`;

const BLOB_FRAG = /* glsl */ `
varying vec2 vUv;
varying float vA;
#include <fog_pars_fragment>
void main() {
  float a = vA * ( 1.0 - smoothstep( 0.1, 1.0, dot( vUv, vUv ) ) );
#if defined( USE_FOG ) && defined( FOG_EXP2 )
  a *= exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
#endif
  gl_FragColor = vec4( 0.0, 0.0, 0.0, a );
}`;

/** One per TreeSet: a THREE.LOD without levels, so the renderer calls update(camera) every frame. */
export class TreeShadows extends THREE.LOD {
  private readonly proxies = new Map<string, { kind: CasterKind; im: THREE.InstancedMesh; leaf?: THREE.InstancedBufferAttribute }>();
  private active: CasterKind[] | null = null;
  private radius = 30;
  private rest = 12;
  private warming = false;
  private readonly last = new THREE.Vector3(1e9, 0, 0);
  private readonly blob: THREE.Mesh;
  private readonly blobU: { uBlobK: THREE.IUniform<number>; uBlobNear: THREE.IUniform<THREE.Vector2> };
  private readonly cam = new THREE.Vector3();
  private readonly m = new THREE.Matrix4();

  constructor(private readonly set: TreeSet) {
    super();
    this.name = 'trees:shadows';
    this.matrixAutoUpdate = false;
    const inner = set.inner;
    const all: TreeItem[] = [];
    for (const items of inner.cells.values()) all.push(...items);
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('corner', new THREE.Float32BufferAttribute([-1, -1, 1, -1, 1, 1, -1, 1], 2));
    g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(12), 3));
    g.setIndex([0, 2, 1, 0, 3, 2]); // wound to face up (the xz corners map to x, z: the other order faces down and is culled)
    const b0 = new Float32Array(all.length * 4), b1 = new Float32Array(all.length * 4);
    all.forEach((it, i) => {
      const e = it.m.elements, x = it.t.x, y = it.t.y;
      const r = Math.hypot(e[0], e[1], e[2]);
      const gr = Math.min(r, 6);
      const sx = (inner.ground(x + gr, y) - inner.ground(x - gr, y)) / (2 * gr);
      const sn = (inner.ground(x, y + gr) - inner.ground(x, y - gr)) / (2 * gr);
      b0.set([e[12], e[13] + 0.05, e[14], r], i * 4);
      b1.set([Math.hypot(e[4], e[5], e[6]), THREE.MathUtils.clamp(sx, -1.5, 1.5), THREE.MathUtils.clamp(-sn, -1.5, 1.5), 0], i * 4);
    });
    g.setAttribute('aB0', new THREE.InstancedBufferAttribute(b0, 4));
    g.setAttribute('aB1', new THREE.InstancedBufferAttribute(b1, 4));
    g.instanceCount = all.length;
    const uniforms: Record<string, THREE.IUniform> = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      uBlobK: { value: 0 }, uBlobNear: { value: new THREE.Vector2(28, 6) },
    }]);
    uniforms.uSunDir = envUniforms.uSunDir;
    this.blobU = uniforms as unknown as TreeShadows['blobU'];
    const mat = new THREE.ShaderMaterial({
      name: 'cm-tree-blob', uniforms, vertexShader: BLOB_VERT, fragmentShader: BLOB_FRAG, fog: true,
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4,
    });
    this.blob = new THREE.Mesh(g, mat);
    this.blob.name = 'trees:blobs';
    this.blob.frustumCulled = false; // campus-wide, one draw
    this.blob.castShadow = this.blob.receiveShadow = false;
    this.blob.raycast = () => {};
    this.blob.matrixAutoUpdate = false;
    this.blob.visible = false;
    this.add(this.blob);
  }

  /** proxies for caster kinds (hidden until setActive names them) */
  addKinds(kinds: CasterKind[]) {
    const mats = this.set.inner.mats;
    for (const kind of kinds) {
      const cap = Math.max(kind.items.length, 1);
      let im: THREE.InstancedMesh, leaf: THREE.InstancedBufferAttribute | undefined;
      if (kind.solid) im = solidMesh(kind.geo, cap);
      else {
        const g = new THREE.BufferGeometry();
        g.setIndex(kind.geo.index);
        for (const [k, a] of Object.entries(kind.geo.attributes)) g.setAttribute(k, a);
        if (kind.leaf) g.setAttribute('aLeaf', (leaf = new THREE.InstancedBufferAttribute(new Float32Array(cap).fill(1), 1)));
        g.boundingSphere = kind.geo.boundingSphere?.clone() ?? null;
        const bm = kind.bare ? bareMaterials() : null;
        im = new THREE.InstancedMesh(g, kind.leaf ? mats.thinCrown : bm ? bm.wood : mats.wood, cap);
        im.setColorAt(0, new THREE.Color(1, 1, 1)); // same program variant as the cell meshes
        im.customDepthMaterial = kind.leaf ? mats.thinDepth : bm ? bm.depth : mats.fullDepth;
      }
      im.name = `trees:caster:${kind.name}`;
      im.layers.set(3);
      im.castShadow = true;
      im.receiveShadow = false;
      im.count = 0;
      im.visible = false;
      im.matrixAutoUpdate = false;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      this.add(im);
      im.updateMatrixWorld(true);
      this.proxies.set(kind.name, { kind, im, leaf });
    }
  }

  /** the kinds that cast now (null: none, and no blobs) */
  setActive(kinds: CasterKind[] | null, radius: number, rest: number, warming: boolean) {
    this.active = kinds;
    this.radius = radius;
    this.rest = rest;
    this.warming = warming;
    this.blobU.uBlobNear.value.set(radius - 2, 6);
    this.last.set(1e9, 0, 0);
    const on = new Set(kinds?.map((k) => k.name));
    for (const [name, p] of this.proxies) {
      // the warm-up shows every proxy (one instance) so its depth variant compiles
      if (warming) {
        p.im.count = 1;
        p.im.setMatrixAt(0, p.kind.items[0]?.m ?? this.m.identity());
        p.im.instanceMatrix.needsUpdate = true;
        p.im.visible = true;
      }
      else if (!on.has(name)) { p.im.count = 0; p.im.visible = false; }
    }
    this.blob.visible = warming || !!kinds;
  }

  override update(camera: THREE.Camera) {
    if (!this.active || this.warming) return;
    const k = THREE.MathUtils.smoothstep(env.sunElevation, 2, 12) * THREE.MathUtils.clamp(env.sunIntensity / 1.5, 0, 1) * (1 - env.night);
    this.blobU.uBlobK.value = 0.4 * k;
    this.blob.visible = k > 0.02;
    const c = this.cam.setFromMatrixPosition(camera.matrixWorld);
    if (c.distanceToSquared(this.last) < (this.rest / 2) ** 2) return;
    this.last.copy(c);
    const r2 = (this.radius + this.rest) ** 2;
    for (const kind of this.active) {
      const p = this.proxies.get(kind.name);
      if (!p) continue;
      const { im, leaf } = p;
      let n = 0;
      for (const it of kind.items) {
        const e = it.m.elements;
        const dx = e[12] - c.x, dy = e[13] + it.t.h * 0.5 - c.y, dz = e[14] - c.z;
        if (dx * dx + dy * dy + dz * dz > r2) continue;
        im.setMatrixAt(n, kind.matrix ? kind.matrix(it, this.m) : it.m);
        if (leaf) leaf.setX(n, it.leaf);
        n++;
      }
      im.count = n;
      im.visible = n > 0;
      if (!n) continue;
      im.instanceMatrix.clearUpdateRanges();
      im.instanceMatrix.addUpdateRange(0, n * 16);
      im.instanceMatrix.needsUpdate = true;
      if (leaf) { leaf.clearUpdateRanges(); leaf.addUpdateRange(0, n); leaf.needsUpdate = true; }
      im.computeBoundingSphere();
    }
  }
}
