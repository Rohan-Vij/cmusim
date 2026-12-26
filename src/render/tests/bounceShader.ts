import * as THREE from 'three';
import { groundMaterial } from '../../groundcover';
import '../shadowReceiver';

/** The ground material's whole fragment shader, includes resolved (bounce.test.mjs counts its texture units). */
export function groundFragment(): string {
  const map = { uniforms: () => ({}) } as never, mat = groundMaterial({ map });
  const shader = { uniforms: {}, vertexShader: THREE.ShaderLib.physical.vertexShader, fragmentShader: THREE.ShaderLib.physical.fragmentShader };
  mat.onBeforeCompile(shader as never, null as never);
  const include = (s: string): string => s.replace(/^[ \t]*#include +<([\w./]+)>/gm, (_, n: string) => include((THREE.ShaderChunk as Record<string, string>)[n] ?? ''));
  return include(shader.fragmentShader);
}
