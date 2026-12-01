import * as THREE from 'three';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

/**
 * Display-space colour grade (runs after OutputPass tone mapping + sRGB encode):
 * gentle filmic S-curve, saturation, split toning (cool shadows / warm highlights),
 * vignette and blue-noise-ish dithering against sky banding.
 */
export const GradeShader = {
  name: 'CMGradeShader',
  uniforms: {
    tDiffuse: { value: null as THREE.Texture | null },
    uContrast: { value: 0.12 },
    uSaturation: { value: 1.06 },
    uShadowTint: { value: new THREE.Vector3(-0.012, 0.0, 0.02) },
    uHighlightTint: { value: new THREE.Vector3(0.025, 0.01, -0.02) },
    uVignette: { value: 0.28 },
    uLift: { value: 0.0 },
    uTime: { value: 0 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uContrast, uSaturation, uVignette, uLift, uTime;
    uniform vec3 uShadowTint, uHighlightTint;
    varying vec2 vUv;
    float h12( vec2 p ) { vec3 p3 = fract( vec3( p.xyx ) * 0.1031 ); p3 += dot( p3, p3.yzx + 33.33 ); return fract( ( p3.x + p3.y ) * p3.z ); }
    void main() {
      vec4 src = texture2D( tDiffuse, vUv );
      vec3 c = clamp( src.rgb, 0.0, 1.0 );
      c = mix( c, c * c * ( 3.0 - 2.0 * c ), uContrast );
      float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
      c = mix( vec3( l ), c, uSaturation );
      c += uShadowTint * ( 1.0 - smoothstep( 0.0, 0.45, l ) ) + uHighlightTint * smoothstep( 0.45, 1.0, l );
      c = c * ( 1.0 - uLift ) + uLift;
      vec2 v = vUv - 0.5;
      c *= 1.0 - uVignette * smoothstep( 0.2, 0.85, dot( v, v ) * 2.0 );
      c += ( h12( gl_FragCoord.xy + fract( uTime ) * 61.0 ) - 0.5 ) / 255.0;
      gl_FragColor = vec4( c, src.a );
    }`,
};

export function createGradePass() {
  return new ShaderPass(GradeShader);
}
