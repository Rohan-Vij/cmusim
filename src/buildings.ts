import * as THREE from 'three';
import type { Building, HeightSource, Part, XY, XYZ } from './data';

export const SOURCE_COLOURS: Record<HeightSource | 'model', string> = {
  override: '#9b59d0',
  osm_height: '#3fae5a',
  osm_levels: '#2bb3a8',
  lidar: '#f08c2e',
  default: '#e0413a',
  model: '#f4f4f4',
};
export const SOURCE_LABELS: Record<HeightSource | 'model', string> = {
  override: 'Override file',
  osm_height: 'OSM height tag',
  osm_levels: 'OSM building:levels',
  lidar: 'USGS lidar 2024',
  default: 'Default (no data)',
  model: 'Hand-built Blender model',
};

const FLOOR_H = 3.6;   // stylized window rhythm
const BAY_W = 3.0;

/** One merged mesh for all procedural buildings (those without a hand-built model). */
export class BuildingMeshes {
  readonly mesh: THREE.Mesh;
  /** building index per vertex -> buildings[] (for picking) */
  readonly buildings: Building[];
  private readonly normalColours: Float32Array;
  private readonly debugColours: Float32Array;
  private readonly colourAttr: THREE.BufferAttribute;

  constructor(buildings: Building[], skip: (b: Building) => boolean) {
    this.buildings = buildings;
    const pos: number[] = [], col: number[] = [], dbg: number[] = [], uv: number[] = [], bid: number[] = [];
    const c = new THREE.Color(), d = new THREE.Color();
    buildings.forEach((b, bi) => {
      if (skip(b)) return;
      for (const p of b.parts) {
        d.set(SOURCE_COLOURS[p.heightSource] ?? '#888');
        const emit = (v: XYZ, colour: THREE.Color, u: number, w: number) => {
          // local (x east, y north, z up) -> three (x, z, -y)
          pos.push(v[0], v[2], -v[1]);
          col.push(colour.r, colour.g, colour.b);
          dbg.push(d.r, d.g, d.b);
          uv.push(u, w);
          bid.push(bi);
        };
        c.set(p.colour);
        addWalls(p, p.outer, p.wallTop, c, emit);
        p.holes.forEach((h, k) => addWalls(p, h, p.holeTop[k], c, emit));
        c.set(p.roofColour);
        for (const f of p.roofFaces) addFace(f.ring, f.holes, c, emit, true);
        if (p.minHeight > 0.5) {
          c.set(p.colour).multiplyScalar(0.7);
          addFace(p.outer.map(([x, y]) => [x, y, p.bottom] as XYZ),
            p.holes.map((h) => h.map(([x, y]) => [x, y, p.bottom] as XYZ)), c, emit, false);
        }
      }
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    this.normalColours = new Float32Array(col);
    this.debugColours = new Float32Array(dbg);
    this.colourAttr = new THREE.BufferAttribute(this.normalColours.slice(), 3);
    geo.setAttribute('color', this.colourAttr);
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    geo.setAttribute('bid', new THREE.Float32BufferAttribute(bid, 1));
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    this.mesh = new THREE.Mesh(geo, facadeMaterial());
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.name = 'buildings';
  }

  setDebug(on: boolean) {
    (this.colourAttr.array as Float32Array).set(on ? this.debugColours : this.normalColours);
    this.colourAttr.needsUpdate = true;
    (this.mesh.material as THREE.MeshStandardMaterial).userData.uniforms.uWindows.value = on ? 0 : 1;
  }

  buildingAt(faceIndex: number): Building | undefined {
    const bid = this.mesh.geometry.getAttribute('bid');
    return this.buildings[bid.getX(faceIndex * 3)];
  }
}

type Emit = (v: XYZ, c: THREE.Color, u: number, w: number) => void;

function addWalls(p: Part, ring: XY[], tops: number[], c: THREE.Color, emit: Emit) {
  let along = 0;
  const n = ring.length;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    const [x0, y0] = ring[i], [x1, y1] = ring[j];
    const len = Math.hypot(x1 - x0, y1 - y0);
    if (len < 1e-4) continue;
    const b = p.bottom, t0 = tops[i], t1 = tops[j];
    const h0 = 0, ht0 = t0 - b, ht1 = t1 - b;
    // Ring orientation (CCW outer / CW holes) gives outward-facing triangles.
    const A: XYZ = [x0, y0, b], B: XYZ = [x1, y1, b], C: XYZ = [x1, y1, t1], D: XYZ = [x0, y0, t0];
    emit(A, c, along, h0); emit(B, c, along + len, h0); emit(C, c, along + len, ht1);
    emit(A, c, along, h0); emit(C, c, along + len, ht1); emit(D, c, along, ht0);
    along += len;
  }
}

function addFace(ring: XYZ[], holes: XYZ[][], c: THREE.Color, emit: Emit, up: boolean) {
  if (ring.length < 3) return;
  const contour = ring.map(([x, y]) => new THREE.Vector2(x, y));
  const holeV = holes.map((h) => h.map(([x, y]) => new THREE.Vector2(x, y)));
  const all = ring.concat(...holes);
  const tris = THREE.ShapeUtils.triangulateShape(contour, holeV);
  for (const [a, b, d] of tris) {
    const A = all[a], B = all[b], D = all[d];
    // orientation: upward-facing roofs need CCW seen from above
    const cross = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]);
    const ccw = cross > 0;
    const [p, q, r] = ccw === up ? [A, B, D] : [A, D, B];
    emit(p, c, -1, -1); emit(q, c, -1, -1); emit(r, c, -1, -1);
  }
}

/** Vertex-coloured standard material with a procedural window grid on walls (uv.x >= 0). */
function facadeMaterial() {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0.0 });
  const uniforms = { uWindows: { value: 1 } };
  mat.userData.uniforms = uniforms;
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindows = uniforms.uWindows;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vFacade;')
      .replace('#include <uv_vertex>', '#include <uv_vertex>\nvFacade = uv;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec2 vFacade;\nuniform float uWindows;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        if (uWindows > 0.5 && vFacade.x >= 0.0 && vFacade.y > 1.2) {
          vec2 cell = vec2(fract(vFacade.x / ${BAY_W.toFixed(1)}), fract((vFacade.y - 0.9) / ${FLOOR_H.toFixed(1)}));
          float win = step(0.18, cell.x) * step(cell.x, 0.82) * step(0.28, cell.y) * step(cell.y, 0.82);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.27, 0.33), win * 0.85);
        }`);
  };
  return mat;
}
