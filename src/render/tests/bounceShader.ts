import * as THREE from 'three';
import { groundMaterial } from '../../groundcover';
import { installCinema } from '../cinema';
import { cmCinema, facadeMaterial, finalizeMaterial } from '../materials';
import '../shadowReceiver';

/** A material's whole fragment shader, includes resolved, with its own defines (bounce.test.mjs counts its texture units). */
export function fragment(what: 'ground' | 'facade' | 'hero', cinema: boolean): { src: string; defines: Record<string, unknown> } {
  if (cinema && !cmCinema.pars) try { installCinema({} as never); } catch { /* the look is in, the probe needs a renderer */ }
  let mat: THREE.Material;
  if (what === 'ground') mat = groundMaterial({ map: { uniforms: () => ({}) } } as never);
  else if (what === 'facade') mat = facadeMaterial();
  else { mat = finalizeMaterial(new THREE.MeshStandardMaterial(), 'facade'); Object.assign(mat.defines!, { CM_ARCH: '', CM_ARCH_MAX: 48, USE_MAP: '' }); }
  const shader = { uniforms: {}, vertexShader: THREE.ShaderLib.physical.vertexShader, fragmentShader: THREE.ShaderLib.physical.fragmentShader };
  mat.onBeforeCompile(shader as never, null as never);
  const include = (s: string): string => s.replace(/^[ \t]*#include +<([\w./]+)>/gm, (_, n: string) => include((THREE.ShaderChunk as Record<string, string>)[n] ?? ''));
  return { src: include(shader.fragmentShader), defines: { ...mat.defines } };
}
