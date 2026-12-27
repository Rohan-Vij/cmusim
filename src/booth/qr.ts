/**
 * A QR code for a short address: version 4 (33 modules a side), error correction M, byte mode, which holds up to 62 bytes.
 * ISO/IEC 18004: data and Reed-Solomon words in two interleaved blocks of 32 + 18, all eight masks tried, the one with
 * the lowest penalty kept. No dependencies (node runs it as is): src/booth/tests/booth.test.mjs reads it back.
 */
export const QR_SIZE = 33;
const DATA = 64, BLOCKS = 2, ECC = 18, ALIGN = 26;

const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
for (let i = 0, x = 1; i < 255; i++) { EXP[i] = EXP[i + 255] = x; LOG[x] = i; x = x & 128 ? (x << 1) ^ 0x11d : x << 1; }
const mul = (a: number, b: number) => (a && b ? EXP[LOG[a] + LOG[b]] : 0);

/** the n Reed-Solomon words of a block */
function ecc(data: Uint8Array, n: number): Uint8Array {
  let gen = [1];
  for (let i = 0; i < n; i++) {
    const next = new Array<number>(gen.length + 1).fill(0);
    gen.forEach((g, k) => { next[k] ^= g; next[k + 1] ^= mul(g, EXP[i]); });
    gen = next;
  }
  const r = new Uint8Array(data.length + n);
  r.set(data);
  for (let i = 0; i < data.length; i++) { const f = r[i]; if (f) for (let k = 0; k <= n; k++) r[i + k] ^= mul(gen[k], f); }
  return r.slice(data.length);
}

const MASKS: ((x: number, y: number) => boolean)[] = [
  (x, y) => (x + y) % 2 === 0, (_x, y) => y % 2 === 0, (x) => x % 3 === 0, (x, y) => (x + y) % 3 === 0,
  (x, y) => (Math.floor(y / 2) + Math.floor(x / 3)) % 2 === 0, (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
  (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0, (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0,
];

/** the 15 format bits for level M and a mask */
function format(mask: number): number {
  let r = mask; // level M is 00
  for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >> 9) * 0x537);
  return ((mask << 10) | r) ^ 0x5412;
}

/** Rows of modules, true = dark. No quiet zone: leave 4 light modules around it. */
export function qrCode(text: string): boolean[][] {
  const bytes = new TextEncoder().encode(text);
  if (bytes.length > DATA - 2) throw new Error(`QR: ${bytes.length} bytes, at most ${DATA - 2}`);
  // mode 0100, 8 bits of length, the bytes, a 0000 terminator: everything sits half a byte off; then the pad words
  const data = new Uint8Array(DATA);
  data[0] = 0x40 | (bytes.length >> 4);
  data[1] = (bytes.length & 15) << 4;
  bytes.forEach((b, i) => { data[i + 1] |= b >> 4; data[i + 2] = (b & 15) << 4; });
  for (let i = bytes.length + 2, k = 0; i < DATA; i++, k++) data[i] = k % 2 ? 0x11 : 0xec;
  const per = DATA / BLOCKS, blocks = Array.from({ length: BLOCKS }, (_, b) => data.slice(b * per, (b + 1) * per)), checks = blocks.map((b) => ecc(b, ECC));
  const words: number[] = [];
  for (let i = 0; i < per; i++) for (const b of blocks) words.push(b[i]);
  for (let i = 0; i < ECC; i++) for (const c of checks) words.push(c[i]);

  const N = QR_SIZE, dark = Array.from({ length: N }, () => new Array<boolean>(N).fill(false)), fixed = dark.map((r) => r.slice());
  const set = (x: number, y: number, on: boolean) => { if (x >= 0 && y >= 0 && x < N && y < N) { dark[y][x] = on; fixed[y][x] = true; } };
  for (let i = 0; i < N; i++) { set(i, 6, i % 2 === 0); set(6, i, i % 2 === 0); }
  for (const [cx, cy] of [[3, 3], [N - 4, 3], [3, N - 4]]) for (let y = -4; y <= 4; y++) for (let x = -4; x <= 4; x++) {
    const d = Math.max(Math.abs(x), Math.abs(y));
    set(cx + x, cy + y, d !== 2 && d !== 4);
  }
  for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) set(ALIGN + x, ALIGN + y, Math.max(Math.abs(x), Math.abs(y)) !== 1);
  const writeFormat = (mask: number) => {
    const f = format(mask), bit = (i: number) => ((f >> i) & 1) === 1;
    for (let i = 0; i <= 5; i++) set(8, i, bit(i));
    set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) set(N - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) set(8, N - 15 + i, bit(i));
    set(8, N - 8, true);
  };
  writeFormat(0);
  // the words, in two-module columns from the right, up and down in turn
  let k = 0;
  for (let right = N - 1, up = true; right > 0; right -= 2, up = !up) {
    if (right === 6) right = 5;
    for (let i = 0; i < N; i++) for (let j = 0; j < 2; j++) {
      const x = right - j, y = up ? N - 1 - i : i;
      if (fixed[y][x]) continue;
      dark[y][x] = k < words.length * 8 && ((words[k >> 3] >> (7 - (k & 7))) & 1) === 1;
      k++;
    }
  }
  const flip = (m: number) => { for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) if (!fixed[y][x] && MASKS[m](x, y)) dark[y][x] = !dark[y][x]; };
  let best = 0, least = Infinity;
  for (let m = 0; m < 8; m++) {
    flip(m); writeFormat(m);
    const p = penalty(dark);
    if (p < least) { least = p; best = m; }
    flip(m);
  }
  flip(best); writeFormat(best);
  return dark;
}

function penalty(d: boolean[][]): number {
  const N = d.length;
  let p = 0, on = 0;
  const line = (at: (i: number) => boolean) => {
    let run = 0, last: boolean | null = null, bits = '';
    for (let i = 0; i <= N; i++) {
      const v = i < N ? at(i) : null;
      if (v !== null) bits += v ? '1' : '0';
      if (v === last) run++;
      else { if (run >= 5) p += run - 2; run = 1; last = v; }
    }
    for (let i = 0; i + 11 <= N; i++) { const s = bits.slice(i, i + 11); if (s === '10111010000' || s === '00001011101') p += 40; }
  };
  for (let a = 0; a < N; a++) { line((i) => d[a][i]); line((i) => d[i][a]); }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    if (d[y][x]) on++;
    if (x && y && d[y][x] === d[y - 1][x] && d[y][x] === d[y][x - 1] && d[y][x] === d[y - 1][x - 1]) p += 3;
  }
  return p + Math.floor(Math.abs((on * 20) / (N * N) - 10)) * 10;
}
