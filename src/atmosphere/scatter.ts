/**
 * Single-scattering atmosphere (Rayleigh + Mie, Earth-shadowed), shared between the
 * sky shader (GLSL, per vertex) and the CPU (for ambient / fog colours that match the sky).
 * Model after Nishita 1993 / wwwtyro's glsl-atmosphere, with an added planet-shadow test
 * so the upper sky stays lit through civil twilight (blue hour) while the horizon darkens.
 */
export const ATMO = {
  rPlanet: 6371e3,
  rAtmos: 6471e3,
  /** observer radius (≈ Pittsburgh at 300 m ASL) */
  r0: 6371.3e3,
  kRlh: [5.5e-6, 13.0e-6, 22.4e-6] as const,
  /** ozone absorption (Chappuis band) on the Rayleigh profile — makes twilight blue */
  kOz: [0.98e-6, 2.8e-6, 0.13e-6] as const,
  kMie: 21e-6,
  shRlh: 8e3,
  shMie: 1.2e3,
  g: 0.758,
  iSteps: 16,
  jSteps: 6,
};

export const SCATTER_GLSL = /* glsl */ `
const float R_PLANET = ${ATMO.rPlanet.toFixed(1)};
const float R_ATMOS = ${ATMO.rAtmos.toFixed(1)};
const float R_OBS = ${ATMO.r0.toFixed(1)};
const vec3 K_RLH = vec3(${ATMO.kRlh.map((k) => k.toExponential(3)).join(', ')});
const vec3 K_OZ = vec3(${ATMO.kOz.map((k) => k.toExponential(3)).join(', ')});
const float K_MIE = ${ATMO.kMie.toExponential(3)};
const float SH_RLH = ${ATMO.shRlh.toFixed(1)};
const float SH_MIE = ${ATMO.shMie.toFixed(1)};

vec2 rsi(vec3 r0, vec3 rd, float sr) {
  float b = 2.0 * dot(rd, r0);
  float c = dot(r0, r0) - sr * sr;
  float d = b * b - 4.0 * c;
  if (d < 0.0) return vec2(1e5, -1e5);
  float s = sqrt(d);
  return vec2((-b - s) * 0.5, (-b + s) * 0.5);
}

// Integrates in-scattering along a view ray. Outputs the Rayleigh / Mie sums (phase applied
// per pixel) and the view-ray transmittance (for the sun disc).
void scatterIntegrals(vec3 dir, vec3 sunDir, out vec3 rlh, out vec3 mie, out vec3 trans) {
  vec3 r0 = vec3(0.0, R_OBS, 0.0);
  vec2 p = rsi(r0, dir, R_ATMOS);
  float tEnd = p.y;
  vec2 pg = rsi(r0, dir, R_PLANET);
  if (pg.x > 0.0) tEnd = min(tEnd, pg.x);
  float ds = tEnd / float(${ATMO.iSteps});
  float odR = 0.0, odM = 0.0;
  rlh = vec3(0.0); mie = vec3(0.0);
  for (int i = 0; i < ${ATMO.iSteps}; i++) {
    vec3 pos = r0 + dir * (float(i) + 0.5) * ds;
    float h = length(pos) - R_PLANET;
    float dR = exp(-h / SH_RLH) * ds;
    float dM = exp(-h / SH_MIE) * ds;
    odR += dR; odM += dM;
    // Earth shadow: skip samples whose sun ray hits the ground
    vec2 sg = rsi(pos, sunDir, R_PLANET);
    if (sg.x > 0.0 && sg.y > sg.x) continue;
    float dj = rsi(pos, sunDir, R_ATMOS).y / float(${ATMO.jSteps});
    float jR = 0.0, jM = 0.0;
    for (int j = 0; j < ${ATMO.jSteps}; j++) {
      vec3 jp = pos + sunDir * (float(j) + 0.5) * dj;
      float jh = length(jp) - R_PLANET;
      jR += exp(-jh / SH_RLH) * dj;
      jM += exp(-jh / SH_MIE) * dj;
    }
    vec3 att = exp(-(K_MIE * (odM + jM) + (K_RLH + K_OZ) * (odR + jR)));
    rlh += dR * att;
    mie += dM * att;
  }
  rlh *= K_RLH;
  mie *= K_MIE;
  trans = exp(-(K_MIE * odM + (K_RLH + K_OZ) * odR));
}
`;

function rsiFar(ox: number, oy: number, oz: number, dx: number, dy: number, dz: number, sr: number): number {
  const b = 2 * (dx * ox + dy * oy + dz * oz);
  const c = ox * ox + oy * oy + oz * oz - sr * sr;
  const d = b * b - 4 * c;
  if (d < 0) return -1e5;
  return (-b + Math.sqrt(d)) * 0.5;
}
function rsiNear(ox: number, oy: number, oz: number, dx: number, dy: number, dz: number, sr: number): number {
  const b = 2 * (dx * ox + dy * oy + dz * oz);
  const c = ox * ox + oy * oy + oz * oz - sr * sr;
  const d = b * b - 4 * c;
  if (d < 0) return 1e5;
  return (-b - Math.sqrt(d)) * 0.5;
}

/** true if the ray from o along d hits the sphere in front of o */
function hitsPlanet(ox: number, oy: number, oz: number, dx: number, dy: number, dz: number, sr: number): boolean {
  const b = 2 * (dx * ox + dy * oy + dz * oz);
  const c = ox * ox + oy * oy + oz * oz - sr * sr;
  const d = b * b - 4 * c;
  return d >= 0 && (-b - Math.sqrt(d)) * 0.5 > 0;
}

/**
 * CPU version of the shader: radiance (before the sky brightness scale) for a view direction,
 * written into out[0..2]. Phase functions included. Allocation-free.
 */
export function skyRadiance(dx: number, dy: number, dz: number, sx: number, sy: number, sz: number, out: Float32Array | number[]) {
  const { rPlanet, rAtmos, r0, kRlh, kOz, kMie, shRlh, shMie, g, iSteps, jSteps } = ATMO;
  let tEnd = rsiFar(0, r0, 0, dx, dy, dz, rAtmos);
  const pg = rsiNear(0, r0, 0, dx, dy, dz, rPlanet);
  if (pg > 0) tEnd = Math.min(tEnd, pg);
  const ds = tEnd / iSteps;
  let odR = 0, odM = 0;
  let rR = 0, rG = 0, rB = 0, mR = 0, mG = 0, mB = 0;
  for (let i = 0; i < iSteps; i++) {
    const t = (i + 0.5) * ds;
    const px = dx * t, py = r0 + dy * t, pz = dz * t;
    const h = Math.sqrt(px * px + py * py + pz * pz) - rPlanet;
    const dR = Math.exp(-h / shRlh) * ds, dM = Math.exp(-h / shMie) * ds;
    odR += dR; odM += dM;
    if (hitsPlanet(px, py, pz, sx, sy, sz, rPlanet)) continue;
    const dj = rsiFar(px, py, pz, sx, sy, sz, rAtmos) / jSteps;
    let jR = 0, jM = 0;
    for (let j = 0; j < jSteps; j++) {
      const tj = (j + 0.5) * dj;
      const qx = px + sx * tj, qy = py + sy * tj, qz = pz + sz * tj;
      const jh = Math.sqrt(qx * qx + qy * qy + qz * qz) - rPlanet;
      jR += Math.exp(-jh / shRlh) * dj;
      jM += Math.exp(-jh / shMie) * dj;
    }
    const m = kMie * (odM + jM), r = odR + jR;
    const aR = Math.exp(-(m + (kRlh[0] + kOz[0]) * r)), aG = Math.exp(-(m + (kRlh[1] + kOz[1]) * r)), aB = Math.exp(-(m + (kRlh[2] + kOz[2]) * r));
    rR += dR * aR; rG += dR * aG; rB += dR * aB;
    mR += dM * aR; mG += dM * aG; mB += dM * aB;
  }
  const mu = dx * sx + dy * sy + dz * sz;
  const pR = (3 / (16 * Math.PI)) * (1 + mu * mu);
  const gg = g * g;
  const pM = (3 / (8 * Math.PI)) * ((1 - gg) * (mu * mu + 1)) / (Math.pow(1 + gg - 2 * mu * g, 1.5) * (2 + gg));
  out[0] = pR * kRlh[0] * rR + pM * kMie * mR;
  out[1] = pR * kRlh[1] * rG + pM * kMie * mG;
  out[2] = pR * kRlh[2] * rB + pM * kMie * mB;
}

/** Mie phase used in the shader, exported so CPU and GPU agree */
export const MIE_G = ATMO.g;
