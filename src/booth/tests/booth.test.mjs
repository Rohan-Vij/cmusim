// The racing club's booth: where it stands, the address, the QR code, the prompt's reach.
//   node --test src/booth/tests/booth.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { BOOTH, BOOTH_OBSTACLES, boothDistance, CANOPY, CAR, JOIN_LINES, JOIN_URL, REACH, SIGN, TABLE, toBooth, toLocal } from '../place.ts';
import { QR_SIZE, qrCode } from '../qr.ts';

const read = (p) => readFileSync(new URL(`../../../${p}`, import.meta.url));
const json = (p) => JSON.parse(read(p));
const src = (p) => read(`src/booth/${p}`).toString();

// ------------------------------------------------------------------------------------------ the address
test('the address is the club\'s join page, over https, and the sign says the same', () => {
  const u = new URL(JOIN_URL);
  assert.equal(u.protocol, 'https:');
  assert.equal(u.hostname, 'www.carnegiemellonracing.org');
  assert.equal(u.pathname, '/join-us');
  assert.equal(`https://www.${JOIN_LINES.join('')}`, JOIN_URL);
});

test('the panel links to it in a new tab that cannot reach back, and nothing opens by itself', () => {
  const panel = src('panel.ts');
  assert.match(panel, /href="\$\{JOIN_URL\}" target="_blank" rel="noopener noreferrer"/);
  for (const f of ['panel.ts', 'index.ts']) assert.doesNotMatch(src(f), /window\.open|location\.(href|assign)|\.cb-join'\)[!?]?\.click/);
});

// ------------------------------------------------------------------------------------------ the QR code
/** a reader of its own for version 4: finds the mask in the format bits, checks both blocks' Reed-Solomon syndromes, reads the bytes */
function decode(m) {
  const N = m.length;
  assert.equal(N, 33);
  const finder = (cx, cy) => { for (let y = 0; y < 7; y++) for (let x = 0; x < 7; x++) assert.equal(m[cy + y][cx + x], x === 0 || y === 0 || x === 6 || y === 6 || (x > 1 && x < 5 && y > 1 && y < 5)); };
  finder(0, 0); finder(N - 7, 0); finder(0, N - 7);
  // format: along row 8 and down column 8, most significant bit first
  const at = [[0, 8], [1, 8], [2, 8], [3, 8], [4, 8], [5, 8], [7, 8], [8, 8], [8, 7], [8, 5], [8, 4], [8, 3], [8, 2], [8, 1], [8, 0]];
  const two = [...Array.from({ length: 7 }, (_, i) => [8, N - 1 - i]), ...Array.from({ length: 8 }, (_, i) => [N - 8 + i, 8])];
  const bits = (list) => list.reduce((v, [x, y]) => (v << 1) | (m[y][x] ? 1 : 0), 0);
  assert.equal(bits(at), bits(two), 'both copies of the format');
  const f = bits(at) ^ 0b101010000010010;
  let rem = f;
  for (let i = 14; i >= 10; i--) if (rem & (1 << i)) rem ^= 0b10100110111 << (i - 10);
  assert.equal(rem, 0, 'format checksum');
  assert.equal(f >> 13, 0, 'level M');
  const mask = (f >> 10) & 7;
  const inv = [(i, j) => (i + j) % 2, (i) => i % 2, (_i, j) => j % 3, (i, j) => (i + j) % 3, (i, j) => ((i >> 1) + Math.floor(j / 3)) % 2,
    (i, j) => ((i * j) % 2) + ((i * j) % 3), (i, j) => (((i * j) % 2) + ((i * j) % 3)) % 2, (i, j) => (((i + j) % 2) + ((i * j) % 3)) % 2][mask];
  const isFunction = (x, y) => (x < 9 && y < 9) || (x >= N - 8 && y < 9) || (x < 9 && y >= N - 8) || x === 6 || y === 6 || (Math.abs(x - 26) <= 2 && Math.abs(y - 26) <= 2);
  const stream = [];
  let up = true;
  for (const right of [32, 30, 28, 26, 24, 22, 20, 18, 16, 14, 12, 10, 8, 5, 3, 1]) {
    for (let k = 0; k < N; k++) for (const x of [right, right - 1]) { const y = up ? N - 1 - k : k; if (!isFunction(x, y)) stream.push(m[y][x] !== (inv(y, x) === 0) ? 1 : 0); }
    up = !up;
  }
  const words = Array.from({ length: 100 }, (_, i) => stream.slice(i * 8, i * 8 + 8).reduce((v, b) => (v << 1) | b, 0));
  const blocks = [0, 1].map((b) => words.filter((_, i) => i % 2 === b));
  const times = (a, b) => { let r = 0; for (; b; b >>= 1) { if (b & 1) r ^= a; a = a & 128 ? ((a << 1) ^ 0x11d) & 255 : a << 1; } return r; };
  for (const b of blocks) {
    assert.equal(b.length, 50);
    for (let e = 0, root = 1; e < 18; e++, root = times(root, 2)) assert.equal(b.reduce((v, c) => times(v, root) ^ c, 0), 0, `syndrome ${e}`);
  }
  const data = blocks.flatMap((b) => b.slice(0, 32)), nib = data.flatMap((d) => [d >> 4, d & 15]);
  assert.equal(nib[0], 4, 'byte mode');
  const len = nib[1] * 16 + nib[2];
  return new TextDecoder().decode(Uint8Array.from({ length: len }, (_, i) => nib[3 + 2 * i] * 16 + nib[4 + 2 * i]));
}

test('the QR code reads back as exactly the join address', () => {
  const q = qrCode(JOIN_URL);
  assert.equal(q.length, QR_SIZE);
  assert.equal(decode(q), JOIN_URL);
  assert.equal(decode(qrCode('a')), 'a');
  assert.throws(() => qrCode('x'.repeat(63)));
  // the sign draws the address's code, with a quiet zone of 4
  assert.match(src('art.ts'), /qrCode\(JOIN_URL\)/);
  assert.match(src('art.ts'), /QR_SIZE \+ 8/);
});

// ------------------------------------------------------------------------------------------ the place
const inside = ([x, y], ring) => {
  let c = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, ay] = ring[i], [bx, by] = ring[j];
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) c = !c;
  }
  return c;
};
const inRings = (p, rings) => rings.filter((r) => inside(p, r)).length % 2 === 1;
const land = json('public/data/landscape.json');
/** the topmost landscape surface at a point */
const surface = (p) => land.surfaces.filter((s) => inRings(p, s.rings)).at(-1);
/** points over everything that stands there, every 0.4 m, 0.3 m wider than it is */
const footprint = () => {
  const out = [];
  const add = (cx, cz, w, d, turn = 0) => {
    const a = (turn * Math.PI) / 180;
    for (let u = -w / 2 - 0.3; u <= w / 2 + 0.3; u += 0.4) for (let v = -d / 2 - 0.3; v <= d / 2 + 0.3; v += 0.4) out.push(toLocal(cx + u * Math.cos(a) - v * Math.sin(a), cz + u * Math.sin(a) + v * Math.cos(a)));
  };
  add(0, 0, CANOPY, CANOPY); add(SIGN.x, SIGN.z, SIGN.w, 0.3); add(CAR.x, CAR.z, CAR.w, CAR.l, CAR.turn);
  return out;
};

test('booth frame and local metres turn into each other', () => {
  for (const [x, z] of [[0, 0], [2, -1.3], [-3.7, 0.4]]) { const [a, b] = toBooth(...toLocal(x, z)); assert.ok(Math.hypot(a - x, b - z) < 1e-9); }
  const [fx, fy] = toLocal(0, -1), h = (BOOTH.heading * Math.PI) / 180;
  assert.ok(Math.hypot(fx - BOOTH.x - Math.sin(h), fy - BOOTH.y - Math.cos(h)) < 1e-9, 'the front looks along the heading');
});

test('it stands on the Cut\'s lawn, beside a walk and off it', () => {
  for (const p of footprint()) assert.match(surface(p)?.id ?? 'none', /^the_cut:lawn/, `${p}`);
  // the walk is in front, within a few steps, and the way from it to the table is free
  const walk = Array.from({ length: 60 }, (_, i) => i / 10).find((d) => surface(toLocal(0, TABLE.z - TABLE.d / 2 - d))?.type === 'concrete');
  assert.ok(walk > 1 && walk < 3, `the walk is ${walk} m from the table`);
});

test('the lawn there is level', () => {
  const m = json('public/data/meta.json').terrain, raw = read('public/data/terrain.bin'), t = new Float32Array(raw.buffer, raw.byteOffset, m.nx * m.ny);
  const h = footprint().map(([x, y]) => {
    const i = (x - m.x0) / m.cell, j = (y - m.y0) / m.cell, a = Math.floor(i), b = Math.floor(j), u = i - a, v = j - b, at = (p, q) => t[q * m.nx + p];
    return (at(a, b) * (1 - u) + at(a + 1, b) * u) * (1 - v) + (at(a, b + 1) * (1 - u) + at(a + 1, b + 1) * u) * v;
  });
  assert.ok(Math.max(...h) - Math.min(...h) < 0.2, `${Math.max(...h) - Math.min(...h)} m`);
});

test('clear of trees, site objects, walls and the Fence', () => {
  const gap = (x, y) => Math.min(...footprint().map((p) => Math.hypot(p[0] - x, p[1] - y)));
  for (const t of json('public/data/trees.json').trees) assert.ok(gap(t.x, t.y) > t.r + 1, `tree ${t.id}`);
  for (const o of land.objects) assert.ok(gap(o.x, o.y) > 1.5, `${o.type} ${o.id}`);
  for (const l of land.lines) for (const [x, y] of l.path) assert.ok(gap(x, y) > 2, l.id);
  const f = json('data/fence/placement.json').center;
  assert.ok(gap(f[0], f[1]) > 100, 'E and P never meet');
});

test('clear of the buggy course and of the ways people walk', () => {
  const gap = (x, y) => Math.min(...footprint().map((p) => Math.hypot(p[0] - x, p[1] - y)));
  for (const e of json('public/data/npc_nav.json').edges) for (let i = 1; i < e.path.length; i++) {
    const [a, b] = [e.path[i - 1], e.path[i]], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5) || 1;
    if (gap(a[0], a[1]) > 60) continue;
    for (let k = 0; k <= n; k++) assert.ok(gap(a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n) > e.width / 2, 'on a walk');
  }
  for (const [x, y] of json('data/race/course.json').points) assert.ok(gap(x, y) > 30);
  assert.equal(BOOTH_OBSTACLES.length, 3);
});

// ------------------------------------------------------------------------------------------ the prompt
test('the prompt shows at the table and the sign, not from the middle of the walk or behind the car', () => {
  const at = (x, z) => boothDistance(...toLocal(x, z)) < REACH;
  assert.ok(at(0, TABLE.z - TABLE.d / 2 - 0.4), 'at the table');
  assert.ok(at(SIGN.x, SIGN.z - 1), 'at the sign');
  assert.ok(at(0, 0.6), 'behind the table');
  assert.ok(!at(0, TABLE.z - TABLE.d / 2 - 3), 'across the walk');
  assert.ok(!at(CAR.x - 1.2, CAR.z), 'the far side of the car');
  assert.equal(boothDistance(...toLocal(TABLE.x, TABLE.z)), 0);
});
