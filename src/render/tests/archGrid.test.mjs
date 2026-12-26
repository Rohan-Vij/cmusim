// node --test src/render/tests/archGrid.test.mjs
// Facade uplights: a wall pixel that reads only its cell's list gets the light the loop over all of them gave.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { ARCH_CELL, ARCH_GRID, ARCH_MAX, ARCH_WIDTH, archCell, washAt, writeArchGrid } from '../archGrid.ts';

const area = (p) => p.reduce((s, [x, y], i) => { const [a, b] = p[(i + 1) % p.length]; return s + x * b - a * y; }, 0) / 2;
/** the ring and uplights archLighting.ts gives a building: [[x, z] ...], walls in three's x / z */
function uplights(building, spacing) {
  let ring = building.parts.reduce((b, p) => (!b || Math.abs(area(p.outer)) > Math.abs(area(b)) ? p.outer : b), null);
  if (!ring) return null;
  if (area(ring) <= 0) ring = [...ring].reverse();
  const out = [];
  let carry = spacing / 2;
  for (let i = 0; i < ring.length && out.length < ARCH_MAX; i++) {
    const [x0, y0] = ring[i], [x1, y1] = ring[(i + 1) % ring.length], len = Math.hypot(x1 - x0, y1 - y0);
    if (len < 1e-3) continue;
    const ux = (x1 - x0) / len, uy = (y1 - y0) / len;
    for (let s = carry; s < len && out.length < ARCH_MAX; s += spacing) out.push([x0 + ux * s + uy * 0.7, -(y0 + uy * s - ux * 0.7)]);
    carry = (carry - len) % spacing;
    if (carry < 0) carry += spacing;
  }
  return { ring, out };
}

const data = JSON.parse(fs.readFileSync(new URL('../../../public/data/buildings.json', import.meta.url), 'utf8'));
const heroes = (data.buildings ?? data).filter((b) => b.hero && b.parts.length);

test('every hero wall gets the same wash from its cell as from the whole ring', () => {
  assert.ok(heroes.length > 100);
  let worst = 0, reads = 0, pixels = 0, before = 0;
  for (const b of heroes) {
    const u = uplights(b, b.lighting?.spacing ?? 12);
    if (!u) continue;
    const row = new Float32Array(ARCH_WIDTH * 4);
    const most = writeArchGrid(u.out.flat(), row);
    assert.ok(most <= ARCH_CELL, `${b.name}: a cell wants ${most} uplights`);
    for (let i = 0; i < u.ring.length; i++) {
      const [x0, y0] = u.ring[i], [x1, y1] = u.ring[(i + 1) % u.ring.length], len = Math.hypot(x1 - x0, y1 - y0);
      for (let s = 0.3; s < len; s += 1.7) {
        const x = x0 + (x1 - x0) * s / len, z = -(y0 + (y1 - y0) * s / len), ids = archCell(row, x, z);
        reads += ids.length; before += u.out.length; pixels++;
        for (const dy of [0.5, 3, 8, 15, 20]) {
          const sum = (list) => list.reduce((t, k) => t + washAt(Math.hypot(u.out[k][0] - x, u.out[k][1] - z), dy), 0);
          worst = Math.max(worst, Math.abs(sum(ids) - sum(u.out.map((_, k) => k))));
        }
      }
    }
  }
  console.log(`uplight reads per wall pixel: ${(before / pixels).toFixed(1)} before, ${(reads / pixels).toFixed(2)} + 2 now; worst change of the wash ${worst.toFixed(4)}`);
  assert.ok(worst < 0.03, `worst change ${worst}`);
  assert.ok(reads / pixels < 4);
});

test('no uplights: every cell is empty', () => {
  const row = new Float32Array(ARCH_WIDTH * 4);
  assert.equal(writeArchGrid([], row), 0);
  for (let i = 0; i < ARCH_GRID; i++) assert.deepEqual(archCell(row, i - 6, i - 6), []);
});
