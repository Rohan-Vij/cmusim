/**
 * Which facade uplights can reach a wall pixel (archLighting.ts, CM_ARCH_FACADE in shaderchunks.ts).
 *
 * A hero has up to ARCH_MAX uplights round its foot, 12 m apart, and each lights a narrow cone: a wall pixel is lit by one or
 * two of them. Looping over all of them cost every wall pixel up to 48 texture reads at night. Instead the hero's
 * box is cut into GRID x GRID cells and each cell lists the uplights whose light reaches it, nearest first; a pixel reads its
 * cell and then only those. The light is the same, less what a cone gives beyond ARCH_REACH (under 2 % of its peak).
 * Plain numbers, no three.js: src/render/tests/archGrid.test.mjs compares it with the full loop.
 */
export const ARCH_MAX = 48;
export const ARCH_GRID = 16;
/** uplights a cell can list */
export const ARCH_CELL = 8;
/** horizontal distance (m) past which an uplight adds nothing worth a read */
export const ARCH_REACH = 6.5;
/** "no uplight" in a packed list */
const NONE = 63;

/** a hero's row in the arch texture (texels): 0 options, 1 colour, 2.. uplights, then the grid's box, then its cells */
export const ARCH_BOX = ARCH_MAX + 2, ARCH_CELLS = ARCH_BOX + 1, ARCH_WIDTH = ARCH_CELLS + ARCH_GRID * ARCH_GRID;

/** share of its light an uplight puts `dy` m up and `horiz` m to the side (as CM_ARCH_FACADE, without the facing term) */
export function washAt(horiz: number, dy: number): number {
  if (dy < -0.3 || dy > 20) return 0;
  const spread = 0.6 + dy * 0.22, t = Math.min(1, Math.max(0, (dy + 0.3) / 0.8));
  return Math.exp(-(horiz * horiz) / (spread * spread)) * Math.exp(-dy / 7) * t * t * (3 - 2 * t);
}

/**
 * Write the grid of `lights` (x, z pairs, world) into `row` (the hero's floats, 4 per texel) from texel ARCH_BOX on.
 * A cell's texel holds eight numbers, two in each float (a + 64 b). Returns the most uplights any cell wanted.
 */
export function writeArchGrid(lights: ArrayLike<number>, row: Float32Array): number {
  const n = lights.length / 2, G = ARCH_GRID;
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  for (let i = 0; i < n; i++) {
    x0 = Math.min(x0, lights[i * 2]); x1 = Math.max(x1, lights[i * 2]);
    z0 = Math.min(z0, lights[i * 2 + 1]); z1 = Math.max(z1, lights[i * 2 + 1]);
  }
  if (!n) x0 = z0 = x1 = z1 = 0;
  // wide enough for every lit wall: a pixel past the edge reads the edge's cell, which is out of reach of the wall there
  x0 -= ARCH_REACH; z0 -= ARCH_REACH; x1 += ARCH_REACH; z1 += ARCH_REACH;
  const cw = (x1 - x0) / G, cd = (z1 - z0) / G;
  row.set([x0, z0, 1 / cw, 1 / cd], ARCH_BOX * 4);
  let most = 0;
  for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) {
    const near: [number, number][] = [];
    for (let k = 0; k < n; k++) {
      const x = lights[k * 2], z = lights[k * 2 + 1];
      const dx = Math.max(x0 + i * cw - x, 0, x - x0 - (i + 1) * cw), dz = Math.max(z0 + j * cd - z, 0, z - z0 - (j + 1) * cd);
      const d = Math.hypot(dx, dz);
      if (d < ARCH_REACH) near.push([d, k]);
    }
    near.sort((a, b) => a[0] - b[0]);
    most = Math.max(most, near.length);
    const at = (ARCH_CELLS + j * G + i) * 4;
    for (let c = 0; c < 4; c++) row[at + c] = (near[c * 2]?.[1] ?? NONE) + 64 * (near[c * 2 + 1]?.[1] ?? NONE);
  }
  return most;
}

/** The uplights a wall at (x, z) reads, as the shader finds them. */
export function archCell(row: Float32Array, x: number, z: number): number[] {
  const b = ARCH_BOX * 4, clamp = (v: number) => Math.min(ARCH_GRID - 1, Math.max(0, Math.floor(v)));
  const at = (ARCH_CELLS + clamp((z - row[b + 1]) * row[b + 3]) * ARCH_GRID + clamp((x - row[b]) * row[b + 2])) * 4;
  const out: number[] = [];
  for (let k = 0; k < ARCH_CELL; k++) {
    const v = row[at + (k >> 1)], id = k & 1 ? Math.floor(v / 64) : v % 64;
    if (id > ARCH_MAX) break;
    out.push(id);
  }
  return out;
}
