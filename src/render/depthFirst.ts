import * as THREE from 'three';

/**
 * Depth first: a wall that something nearer covers is shaded for nothing, and three sorts opaque draws by material
 * before distance. Near building meshes whose material says `userData.depthFirst` (its shader never discards a pixel)
 * are drawn once more, before everything else, into depth only (src/render/sceneCull.ts adds these twins to the camera
 * pass). That depth lies a little behind the real surface, so what is drawn next loses hidden pixels and nothing else.
 */
const DEPTH_ORDER = -8;

const materials = new Map<THREE.Side, THREE.Material>();
function depthMaterial(side: THREE.Side): THREE.Material {
  let m = materials.get(side);
  if (!m) {
    m = new THREE.RawShaderMaterial({
      name: 'cm-depth-first', glslVersion: THREE.GLSL3, side, colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 8,
      vertexShader: 'precision highp float;\nuniform mat4 projectionMatrix, viewMatrix, modelMatrix;\nin vec3 position;\nvoid main() { gl_Position = projectionMatrix * ( viewMatrix * ( modelMatrix * vec4( position, 1.0 ) ) ); }',
      fragmentShader: 'precision lowp float;\nout vec4 c;\nvoid main() { c = vec4( 1.0 ); }',
    });
    materials.set(side, m);
  }
  return m;
}

const twins = new WeakMap<THREE.Object3D, THREE.Mesh>();

/** The depth-only draw of `o`: its geometry where it stands, under the same layer and frustum tests. */
export function depthTwin(o: THREE.Mesh): THREE.Mesh {
  let t = twins.get(o);
  if (!t) {
    twins.set(o, (t = new THREE.Mesh(o.geometry, depthMaterial((o.material as THREE.Material).side))));
    t.name = `${o.name}:depth`;
    t.matrixAutoUpdate = t.matrixWorldAutoUpdate = false;
    t.matrixWorld = o.matrixWorld;
    t.layers = o.layers;
    t.renderOrder = DEPTH_ORDER;
  }
  t.geometry = o.geometry;
  t.material = depthMaterial((o.material as THREE.Material).side);
  t.frustumCulled = o.frustumCulled;
  return t;
}

export const drawsDepthFirst = (o: THREE.Object3D): o is THREE.Mesh =>
  (o as THREE.Mesh).isMesh && ((o as THREE.Mesh).material as THREE.Material).userData?.depthFirst === true && !(o as THREE.InstancedMesh).isInstancedMesh && !(o as THREE.SkinnedMesh).isSkinnedMesh;
