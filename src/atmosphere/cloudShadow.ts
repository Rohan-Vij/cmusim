/**
 * Cloud shadows for material shaders (optional, for src/render). Matches the sky's cloud
 * layer: projects the fragment's world position along the sun onto the cloud base and
 * samples the same noise. Needs these uniforms from envUniforms: uSunDir, uCloudTex,
 * uCloudOffset, uCloudParams.
 *
 *   shader.uniforms.uCloudTex = envUniforms.uCloudTex; ... (all four)
 *   fragment: `${CLOUD_SHADOW_GLSL}` then `directLight *= 1.0 - cloudShadow(vWorldPos);`
 *
 * Returns 0 (sunlit) .. uCloudParams.z (fully shadowed). It is 0 for clear skies and for
 * full overcast (env.sunIntensity already accounts for the deck), so it only matters in
 * broken-cloud weather. env.sunIntensity is the area-average sun, so if you apply cloud
 * shadows, divide the direct sun by (1 - 0.5 * uCloudParams.z) to keep sunlit spots bright.
 */
export const CLOUD_SHADOW_GLSL = /* glsl */ `
uniform sampler2D uCloudTex;
uniform vec2 uCloudOffset;
uniform vec4 uCloudParams; // x 1/tile (1/m), y coverage threshold, z strength, w cloud base (m)
float cloudShadow(vec3 worldPos) {
  if (uCloudParams.z <= 0.0 || uSunDir.y <= 0.02) return 0.0;
  vec2 xz = worldPos.xz + uSunDir.xz * (uCloudParams.w - worldPos.y) / uSunDir.y;
  float n = texture2D(uCloudTex, (xz - uCloudOffset) * uCloudParams.x).r;
  return smoothstep(uCloudParams.y - 0.02, uCloudParams.y + 0.12, n) * uCloudParams.z;
}`;
