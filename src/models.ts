import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { Building } from './data';
import { upgradeModelMaterial } from './render/materials';

/**
 * Hand-built hero models (Blender -> glTF). Models are authored in the shared local
 * frame (Blender X = east, Y = north, Z = elevation - elevOffset), and glTF's Y-up
 * conversion maps that exactly onto our three.js frame, so no transform is applied.
 */
export async function loadModels(buildings: Building[]) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const out: { building: Building; root: THREE.Object3D }[] = [];
  await Promise.all(buildings.filter((b) => b.model).map(async (b) => {
    try {
      const gltf = await loader.loadAsync(`${import.meta.env.BASE_URL}${b.model}`);
      gltf.scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        m.castShadow = m.receiveShadow = true;
        for (const mat of Array.isArray(m.material) ? m.material : [m.material]) upgradeModelMaterial(mat);
      });
      gltf.scene.name = `model:${b.id}`;
      out.push({ building: b, root: gltf.scene });
    } catch (e) {
      console.warn(`model for ${b.name || b.id} failed to load; using procedural mesh`, e);
      delete b.model;
    }
  }));
  return out;
}
