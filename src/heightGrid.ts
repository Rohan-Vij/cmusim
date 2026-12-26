/** The terrain's height grid, without three.js: shared by Terrain.heightAt() and the ground worker. */
export interface HeightGrid { nx: number; ny: number; cell: number; x0: number; y0: number }

/** Ground elevation at local (east, north), on the terrain mesh's triangles (a-b-e / a-e-c split). */
export function gridHeight(h: Float32Array, { nx, ny, cell, x0, y0 }: HeightGrid, x: number, y: number): number {
  const fx = Math.min(Math.max((x - x0) / cell, 0), nx - 1.001);
  const fy = Math.min(Math.max((y - y0) / cell, 0), ny - 1.001);
  const i = Math.floor(fx), j = Math.floor(fy);
  const tx = fx - i, ty = fy - j;
  const a = h[j * nx + i], b = h[j * nx + i + 1], c = h[(j + 1) * nx + i], e = h[(j + 1) * nx + i + 1];
  return tx >= ty ? a + (b - a) * tx + (e - b) * ty : a + (e - c) * tx + (c - a) * ty;
}
