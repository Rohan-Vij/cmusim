// node --test src/avatar/tests/wear.test.mjs
// The detailed character (src/avatar/wear.ts, wearLook.ts, random.ts): its file, its geometry, and what comes through what in
// every clip the player has. CLOTHES=all measures every top with every bottom.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { after, before, describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { openRig } from './wearRig.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
let r, C;
before(async () => { r = await openRig(); C = r.costume; });
after(() => r?.close());
const seeds = (n) => Array.from({ length: n }, (_, i) => Math.imul(i + 1, 0x9e3779b1) >>> 0);

test('the file stays small', () => {
  assert.ok(fs.statSync(path.join(root, 'public/models/characters/wardrobe.bin')).size < 240_000);
});

describe('dressing', () => {
  // (WARDROBE=<file> runs all of this on another wardrobe.bin)
  test('the hijab covers the neck, facing outward', () => {
    const p = r.lib.piece('hijab'), P = (v) => new r.THREE.Vector3().fromArray(p.pos, v * 3);
    for (const l of [p.fine, p.coarse]) {
      let around = 0, inward = 0;
      for (let i = 0; i < l.length; i += 3) {
        const [a, b, c] = [P(l[i]), P(l[i + 1]), P(l[i + 2])], mid = a.clone().add(b).add(c).divideScalar(3);
        if (mid.y > 1.56 || mid.y < 1.4) continue;
        const d = b.sub(a).cross(c.sub(a)).normalize().dot(mid.setY(0).normalize());
        if (d > 0.2) around++; else if (d < -0.2) inward++;
      }
      assert.ok(around > 10 && !inward, `${around} outward, ${inward} inward`);
    }
  });

  test('left alone, the fifty is the colour of the pagh, darker', () => {
    const l = r.look.wearLook(C.normalizeCostume({ hat: C.HAT_STYLES.indexOf('pagh'), hatColour: 14 }));
    for (let i = 0; i < 3; i++) assert.ok(l[13 * 4 + i] < l[7 * 4 + i]);
    const w = r.look.wearLook(C.normalizeCostume({ hat: C.HAT_STYLES.indexOf('pagh'), hatColour: 14, fifty: 1 }));
    assert.ok(w[13 * 4 + 2] > 0.6);
  });

  test('every option has its parts', () => {
    for (const key of ['hair', 'top', 'bottom', 'hat', 'glasses', 'shoeStyle', 'bag', 'scarf', 'headphones', 'lanyard', 'beard', 'face']) {
      for (let v = 0; v < C.COSTUME_RANGES[key]; v++) for (const more of [{}, { face: 1, hair: 4 }]) {
        const p = r.look.wearParts(C.normalizeCostume({ ...more, [key]: v }));
        for (const n of [...p.body, ...p.head]) assert.ok(r.lib.has(n), `${key} ${v}: ${n}`);
      }
    }
  });

  test('weights sum to one, indices in range, triangles within budget', async () => {
    const { randomPerson } = await r.load('/src/avatar/random.ts');
    let most = 0, far = 0;
    for (const s of seeds(150)) {
      const d = r.dress(randomPerson(s)), g = d.geometry, w = g.getAttribute('skinWeight').array, n = g.getAttribute('position').count;
      for (let i = 0; i < n; i++) assert.equal(w[i * 4] + w[i * 4 + 1] + w[i * 4 + 2] + w[i * 4 + 3], 255);
      assert.ok(n < 65536 && g.index.array.every((x) => x < n));
      assert.ok(g.getAttribute('position').array.every(Number.isFinite));
      const { near, far: f, nearBody, farBody } = d.ranges;
      assert.equal(nearBody[1] < near[1] && farBody[1] < f[1], true);
      most = Math.max(most, near[1] / 3); far = Math.max(far, f[1] / 3);
    }
    assert.ok(most <= 12_500, `${most} triangles near`);
    assert.ok(far <= 4500, `${far} triangles far`);
  });
});

describe('random', () => {
  test('is a detailed, valid, stable look that survives its string, and varies', async () => {
    const { randomPerson } = await r.load('/src/avatar/random.ts');
    const seen = {};
    for (const s of seeds(3000)) {
      const c = randomPerson(s);
      assert.deepEqual(c, C.normalizeCostume(c));
      assert.deepEqual(c, randomPerson(s));
      assert.equal(c.face, 1);
      assert.deepEqual(C.decodeCostume(C.encodeCostume(c)), c);
      for (const k of Object.keys(c)) (seen[k] ??= new Set()).add(c[k]);
      // the crowd's sense: no hood on what has none, no pattern where it cannot show, nothing worn that is hidden
      if (C.HAT_STYLES[c.hat] === 'hood') assert.ok(C.hoodUp(c));
      if (c.pattern) assert.ok(C.PATTERNED.includes(C.TOP_STYLES[c.top]));
      if (c.headphones) assert.ok(r.look.phonesShow(c));
      if (c.scarf) assert.ok(r.look.scarfShows(c));
    }
    for (const k of ['skin', 'hair', 'top']) assert.ok(seen[k].size >= C.COSTUME_RANGES[k] - 1, `${k}: ${seen[k].size}`);
    for (const k of ['height', 'build', 'curves', 'jaw', 'smile', 'age', 'hat', 'bottom']) assert.ok(seen[k].size >= 5, `${k}: ${seen[k].size}`);
  });
});

describe('nothing comes through', () => {
  const is = (...p) => (n) => p.some((q) => n.startsWith(q));
  const poses = () => [
    ...r.clips.list.flatMap((c) => [0, 0.17, 0.33, 0.5, 0.67, 0.83].map((p) => [c.name, p, {}])),
    ['idle', 0, { crouch: 0.26 }], ['run', 0.3, { crouch: 0.17 }], ['idle', 0, { twist: 1.5 }], ['walk', 0.2, { twist: -1.5 }],
    ['idle', 0, { lookYaw: 1.25, lookPitch: 0.42 }], ['idle', 0, { lookYaw: -1.25, lookPitch: -0.42 }],
  ];
  /** the most (cm²) of `under` that is ever over 8 mm outside `over`, having lain below it at rest */
  function worst(c, under, over) {
    const d = r.dress(C.normalizeCostume(c)), rest = r.pose(d, null, 0), cov = r.covered(d, rest, under, over);
    let area = 0, at = '';
    for (const [clip, phase, extra] of poses()) {
      const k = r.poke(d, r.pose(d, clip, phase, extra), cov, over, 0.05, 0.008);
      if (k.area * 1e4 > area) { area = k.area * 1e4; at = `${clip} ${phase} ${JSON.stringify(extra)}`; }
    }
    return { area, at };
  }
  const all = process.env.CLOTHES === 'all';

  test('trousers and skirts under tops', () => {
    for (let top = 0; top < C.TOP_STYLES.length; top++) for (const bottom of all ? C.BOTTOM_STYLES.keys() : [0, 4, 7]) {
      const w = worst({ top, bottom }, is('bottom', 'classic_kilt'), is('top'));
      assert.ok(w.area < 75, `${C.TOP_STYLES[top]} + ${C.BOTTOM_STYLES[bottom]}: ${w.area.toFixed(0)} cm² in ${w.at}`);
    }
  });
  test('any build', () => {
    for (const top of all ? C.TOP_STYLES.keys() : [1, 4, 9, 10]) for (const x of [{ build: 0 }, { build: 10 }, { curves: 10, build: 10 }, { curves: 0 }]) {
      const w = worst({ top, bottom: 0, ...x }, is('bottom'), is('top'));
      assert.ok(w.area < 60, `${C.TOP_STYLES[top]} ${JSON.stringify(x)}: ${w.area.toFixed(0)} cm² in ${w.at}`);
    }
  });
  test('tops under packs, scarves and hijabs; hair under hats', () => {
    for (let top = 0; top < C.TOP_STYLES.length; top++) for (const [x, over] of [[{ bag: 1 }, 'backpack'], [{ scarf: 1 }, 'scarf'], [{ hat: 5 }, 'hijab']]) {
      const w = worst({ top, ...x }, is('top'), is(over));
      assert.ok(w.area < 70, `${C.TOP_STYLES[top]} under the ${over}: ${w.area.toFixed(0)} cm² in ${w.at}`);
    }
    for (let hair = 0; hair < C.HAIR_STYLES.length; hair++) for (const hat of [1, 2]) {
      const w = worst({ hair, hat }, is('hair'), is('hat', 'classic_cap'));
      assert.ok(w.area < 6, `${C.HAIR_STYLES[hair]} under the ${C.HAT_STYLES[hat]}: ${w.area.toFixed(0)} cm² in ${w.at}`);
    }
  });
  test('the left arm clears a tote', () => {
    for (const top of [1, 2, 9]) for (const clip of ['idle', 'walk']) {
      const k = r.arms(r.dress(C.normalizeCostume({ top, bag: 2 })), r.pose(r.dress(C.normalizeCostume({ top, bag: 2 })), clip, 0.3));
      assert.ok(k.share < 0.06, `${C.TOP_STYLES[top]} ${clip}: ${(k.share * 100).toFixed(0)}% of the forearms inside the ${k.into}`);
    }
  });
});
