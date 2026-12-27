// Costume strings: round trip, the server's token rules, old strings, junk.
//   node --test src/avatar/tests/costume.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  BOTTOM_STYLES, COSTUME_CHARS, COSTUME_RANGES, DEFAULT_COSTUME, HAIR_COLOURS, SKIN_TONES, TARTANS, costumeForSeed, costumeParts,
  decodeCostume, encodeCostume, normalizeCostume, randomCostume, slotColours, tartanAverage, tartanOf,
} from '../costume.ts';

// the server's check (src/net/protocol.ts sanitizeToken with COSTUME_MAX)
const TOKEN = /^[a-z0-9_-]+$/;
const { COSTUME_MAX, COSTUME_CLASSIC, fitCostume, sanitizeToken } = await import('../../net/protocol.ts');

/** a seeded generator, so failures reproduce */
function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 0x100000000; };
}

test('the server limit matches', () => {
  assert.equal(COSTUME_CHARS, COSTUME_MAX);
});

test('round trip: every random costume encodes to a valid token and decodes to itself', () => {
  const r = rng(7);
  for (let i = 0; i < 5000; i++) {
    const c = randomCostume(r);
    const s = encodeCostume(c);
    assert.ok(s.length >= 4 && s.length <= COSTUME_CLASSIC, `length ${s.length}: ${s}`);
    assert.match(s, TOKEN);
    assert.equal(s, s.toLowerCase());
    assert.deepEqual(decodeCostume(s), c, s);
  }
});

test('round trip: every value of every field, and all fields at their maximum', () => {
  for (const [key, n] of Object.entries(COSTUME_RANGES)) {
    for (let v = 0; v < n; v++) {
      const c = { ...DEFAULT_COSTUME, [key]: v };
      assert.deepEqual(decodeCostume(encodeCostume(c)), c, `${key}=${v}`);
    }
  }
  const max = Object.fromEntries(Object.entries(COSTUME_RANGES).map(([k, n]) => [k, n - 1]));
  const s = encodeCostume(max);
  assert.ok(s.length <= COSTUME_MAX, s);
  assert.match(s, TOKEN);
  assert.deepEqual(decodeCostume(s), max);
  // the server lowercases: the decoder does not care
  assert.deepEqual(decodeCostume(s.toUpperCase()), max);
});

test('the default look is the short old form', () => {
  assert.equal(encodeCostume(DEFAULT_COSTUME), 's2h0');
  assert.deepEqual(decodeCostume('s2h0'), { ...DEFAULT_COSTUME });
  assert.deepEqual(costumeParts(DEFAULT_COSTUME).sort(), ['body', 'bottom_jeans', 'hair_short', 'top_hoodie']);
});

test('old strings keep their skin and hair colours and get the default clothes', () => {
  // the first six tones / hair colours never moved
  assert.deepEqual(SKIN_TONES.slice(0, 6), ['#f2cdb0', '#e3b08c', '#c8946e', '#a66e48', '#7b4c30', '#55331f']);
  assert.deepEqual(HAIR_COLOURS.slice(0, 6), ['#3a271b', '#16110e', '#6b4428', '#b08a52', '#7a3519', '#2c2c30']);
  for (let s = 0; s < 6; s++) {
    for (let h = 0; h < 6; h++) {
      assert.deepEqual(decodeCostume(`s${s}h${h}`), { ...DEFAULT_COSTUME, skin: s, hairColour: h });
    }
  }
  // the old parser clamped big indices
  assert.deepEqual(decodeCostume('s12h99'), { ...DEFAULT_COSTUME, skin: 5, hairColour: 5 });
});

test('missing fields take the defaults; unknown, extra and out-of-range fields are ignored', () => {
  assert.deepEqual(decodeCostume('t2'), { ...DEFAULT_COSTUME, top: 2 });
  assert.deepEqual(decodeCostume('s3h1x9t1zz'), { ...DEFAULT_COSTUME, skin: 3, hairColour: 1, top: 1 });
  assert.deepEqual(decodeCostume('s3hzt1'), { ...DEFAULT_COSTUME, skin: 3, top: 1 }); // h out of range
  assert.deepEqual(decodeCostume('s3h1t'), { ...DEFAULT_COSTUME, skin: 3, hairColour: 1 }); // dangling tag
  assert.deepEqual(decodeCostume('s3h1-_t1'), { ...DEFAULT_COSTUME, skin: 3, hairColour: 1, top: 1 });
});

test('junk never throws and gives null', () => {
  for (const junk of [undefined, null, '', 'x', '#c41230', 'zzzz', '----', 42, {}, [], 'q1w2', '\u0000\u0001']) {
    assert.equal(decodeCostume(junk), null, String(junk));
  }
  const r = rng(99);
  const chars = 'abcdefghijklmnopqrstuvwxyz0123456789_-';
  for (let i = 0; i < 5000; i++) {
    let s = '';
    const n = 1 + Math.floor(r() * 24);
    for (let j = 0; j < n; j++) s += chars[Math.floor(r() * chars.length)];
    const c = decodeCostume(s);
    if (c) {
      for (const [k, max] of Object.entries(COSTUME_RANGES)) assert.ok(c[k] >= 0 && c[k] < max, `${s}: ${k}`);
      // whatever decoded re-encodes into a valid token
      const e = encodeCostume(c);
      assert.ok(e.length <= COSTUME_MAX && TOKEN.test(e), e);
    }
  }
});

test('normalize drops bad values', () => {
  assert.deepEqual(normalizeCostume({ skin: 99, top: -1, hair: 1.5, glasses: 2 }), { ...DEFAULT_COSTUME, glasses: 2 });
});

test('name-derived costumes are stable, keep the hoodie and jeans, and never dye', () => {
  const a = costumeForSeed('scotty');
  assert.deepEqual(costumeForSeed('scotty'), a);
  const seen = new Set();
  for (let i = 0; i < 300; i++) {
    const c = costumeForSeed(`player ${i}`);
    assert.equal(c.top, 0);
    assert.equal(c.bottom, 0);
    assert.ok(c.hairColour <= 6);
    assert.notEqual(c.hair, 6); // never bald by default
    seen.add(`${c.skin}/${c.hair}`);
  }
  assert.ok(seen.size > 30, `variety: ${seen.size}`);
});

test('kilts: the colour picks a tartan, Carnegie first; parts and slots follow the costume', () => {
  const kilt = BOTTOM_STYLES.indexOf('kilt');
  assert.ok(kilt >= 0);
  assert.equal(TARTANS[0].name, 'Carnegie');
  for (const t of TARTANS) {
    assert.ok(t.sett.length <= 14, `${t.name}: at most 14 stripes in the shader`);
    for (const [k] of t.sett) assert.ok(t.colours[k], `${t.name}: colour ${k}`);
    assert.match(tartanAverage(t), /^#[0-9a-f]{6}$/);
  }
  const c = { ...DEFAULT_COSTUME, bottom: kilt, bottomColour: 2 };
  assert.equal(tartanOf(c).name, TARTANS[2].name);
  assert.equal(tartanOf({ ...c, bottomColour: 11 }).name, 'Carnegie');
  assert.ok(costumeParts(c).includes('bottom_kilt'));
  assert.deepEqual(decodeCostume(encodeCostume(c)), c);
  // far figure: kilt reads as the tartan's average, shins as the hose
  const slots = slotColours(c);
  assert.equal(slots[5], tartanAverage(TARTANS[2]));
  // big hair takes the big hat; bald has no hair part
  assert.ok(costumeParts({ ...DEFAULT_COSTUME, hair: 4, hat: 1 }).includes('hat_beanie_big'));
  assert.ok(costumeParts({ ...DEFAULT_COSTUME, hair: 0, hat: 2 }).includes('hat_cap'));
  assert.ok(!costumeParts({ ...DEFAULT_COSTUME, hair: 6 }).some((p) => p.startsWith('hair_')));
});

// ---- the pagh (dastar) and the dumalla
const { HAT_STYLES, HAT_COLOURS, HAIR_STYLES, turbanOf, SLOT } = await import('../costume.ts');
const PAGH = HAT_STYLES.indexOf('pagh');
const DUMALLA = HAT_STYLES.indexOf('dumalla');

test('turbans: every hair style and colour round-trips within the token rules', () => {
  assert.ok(PAGH > 0 && DUMALLA > 0);
  for (const hat of [PAGH, DUMALLA]) {
    for (let hair = 0; hair < HAIR_STYLES.length; hair++) {
      for (let hatColour = 0; hatColour < HAT_COLOURS.length; hatColour++) {
        const c = { ...DEFAULT_COSTUME, skin: 9, hairColour: 11, hair, top: 4, topColour: 15, bottom: 4, bottomColour: 3, shoes: 7, hat, hatColour, glasses: 3 };
        const s = encodeCostume(c);
        assert.ok(s.length <= COSTUME_MAX, `${s} is ${s.length} chars`);
        assert.match(s, TOKEN);
        assert.deepEqual(decodeCostume(s), c, s);
      }
    }
  }
});

test('turbans: the hair is tied up under them (only hair_pagh), never the big hats', () => {
  for (const hat of [PAGH, DUMALLA]) {
    for (let hair = 0; hair < HAIR_STYLES.length; hair++) {
      const parts = costumeParts({ ...DEFAULT_COSTUME, hair, hat });
      const hairs = parts.filter((p) => p.startsWith('hair_'));
      assert.deepEqual(hairs, HAIR_STYLES[hair] === 'bald' ? [] : ['hair_pagh'], `${HAIR_STYLES[hair]}: ${parts}`);
      assert.ok(parts.includes(`hat_${HAT_STYLES[hat]}`));
      assert.ok(!parts.some((p) => p.endsWith('_big')));
    }
    assert.equal(turbanOf({ ...DEFAULT_COSTUME, hat }), HAT_STYLES[hat]);
  }
  assert.equal(turbanOf({ ...DEFAULT_COSTUME, hat: 1 }), null);
  // glasses go with a turban
  assert.ok(costumeParts({ ...DEFAULT_COSTUME, hat: PAGH, glasses: 2 }).includes('glasses_square'));
});

test('turbans: the far figure wears the turban colour (bald or not), and the palette holds the common pagh colours', () => {
  for (const hair of [0, HAIR_STYLES.indexOf('long'), HAIR_STYLES.indexOf('bald')]) {
    const c = { ...DEFAULT_COSTUME, hair, hat: PAGH, hatColour: 14 };
    assert.equal(slotColours(c)[SLOT.farHair], HAT_COLOURS[14][0]);
    assert.equal(slotColours(c)[SLOT.hat], HAT_COLOURS[14][0]);
  }
  const hex = HAT_COLOURS.map((x) => x[0]);
  for (const want of ['#f29a1f', '#22314f', '#1f1f23', '#ecebe6', '#6b1a2a', '#2f5fb4', '#e7a3b6', '#5f6332']) {
    assert.ok(hex.includes(want), `${want} (kesri, navy, black, white, maroon, royal blue, pink, olive)`);
  }
});

test('old strings decode exactly as before the turbans', () => {
  const D = DEFAULT_COSTUME;
  const cases = {
    s2h0: { ...D },
    s4h2: { ...D, skin: 4, hairColour: 2 },
    s9h3d4t4c3b4: { ...D, skin: 9, hairColour: 3, hair: 4, top: 4, topColour: 3, bottom: 4 },
    s1h8d5t1c6b3p2f2g3: { ...D, skin: 1, hairColour: 8, hair: 5, top: 1, topColour: 6, bottom: 3, bottomColour: 2, shoes: 2, glasses: 3 },
    s0h1a1kd: { ...D, skin: 0, hairColour: 1, hat: 1, hatColour: 13 },
    s5h5d6a2k4g1: { ...D, skin: 5, hairColour: 5, hair: 6, hat: 2, hatColour: 4, glasses: 1 },
    s12h99: { ...D, skin: 5, hairColour: 5 }, // the oldest form, clamped
  };
  for (const [s, c] of Object.entries(cases)) {
    assert.deepEqual(decodeCostume(s), c, s);
    assert.equal(encodeCostume(decodeCostume(s)), s === 's12h99' ? 's5h5' : s);
  }
  // their parts too (no turban, the same hats)
  assert.deepEqual(costumeParts(decodeCostume('s0h1a1kd')), ['body', 'top_hoodie', 'bottom_jeans', 'hair_short', 'hat_beanie']);
  assert.deepEqual(costumeParts(decodeCostume('s9h3d4a2')), ['body', 'top_hoodie', 'bottom_jeans', 'hair_curly', 'hat_cap_big']);
});

// ---- the detailed character's fields (docs/WARDROBE.md)
const {
  ALL_TOP_COLOURS, ALL_HAIR_COLOURS, ALL_BOTTOM_COLOURS, ALL_SHOE_COLOURS, CLASSIC, TOP_COLOURS, TOP_STYLES, BOTTOM_COLOURS, SHOE_COLOURS, classicOf, heightOf, isDetailed, scaleOf,
} = await import('../costume.ts');

/** the decoder as it shipped before the blocks: what a client that was never updated reads */
function oldDecode(raw) {
  const F = [['s', 'skin', 10], ['h', 'hairColour', 12], ['d', 'hair', 7], ['t', 'top', 5], ['c', 'topColour', 16], ['b', 'bottom', 5], ['p', 'bottomColour', 12],
    ['f', 'shoes', 8], ['a', 'hat', 5], ['k', 'hatColour', 16], ['g', 'glasses', 4]];
  const D = { skin: 2, hairColour: 0, hair: 0, top: 0, topColour: 0, bottom: 0, bottomColour: 0, shoes: 0, hat: 0, hatColour: 0, glasses: 0 };
  const str = raw.toLowerCase();
  const old = /^s(\d+)h(\d+)$/.exec(str);
  if (old && str.length > 4) return { ...D, skin: Math.min(Number(old[1]), 5), hairColour: Math.min(Number(old[2]), 5) };
  const out = { ...D };
  let found = false;
  for (let i = 0; i + 1 < str.length; i += 2) {
    const f = F.find((x) => x[0] === str[i]);
    if (!f) continue;
    const v = parseInt(str[i + 1], 36);
    if (!Number.isInteger(v) || v < 0 || v >= f[2]) continue;
    out[f[1]] = v;
    found = true;
  }
  return found ? out : null;
}
const OLD_KEYS = Object.keys(CLASSIC);
const oldPart = (c) => Object.fromEntries(OLD_KEYS.map((k) => [k, c[k]]));
const anyCostume = (r) => normalizeCostume(Object.fromEntries(Object.entries(COSTUME_RANGES).map(([k, n]) => [k, Math.floor(r() * n)])));

test('any detailed look: round trip, server rules, and an older client reads its nearest classic look', () => {
  const r = rng(21);
  let longest = 0;
  for (let i = 0; i < 20000; i++) {
    const c = anyCostume(r);
    const s = encodeCostume(c);
    longest = Math.max(longest, s.length);
    assert.equal(sanitizeToken(s, COSTUME_MAX, ''), s);
    assert.deepEqual(decodeCostume(s), c, s);
    const seen = oldDecode(s);
    assert.deepEqual(seen, oldPart(classicOf(c)), s);
    // what a server from before the limit passes on is that classic look too
    const cut = fitCostume(s, COSTUME_CLASSIC);
    assert.ok(cut.length <= COSTUME_CLASSIC && sanitizeToken(cut, COSTUME_CLASSIC, '') === cut);
    assert.deepEqual(oldDecode(cut), seen);
    assert.equal(isDetailed(decodeCostume(cut)), false);
  }
  assert.ok(longest <= 100, `longest ${longest}`);
});

test('every classic look encodes as it always did, and decodes to the same person in the old and new clients', () => {
  const r = rng(5);
  for (let i = 0; i < 20000; i++) {
    const c = { ...DEFAULT_COSTUME };
    for (const k of OLD_KEYS) c[k] = Math.floor(r() * CLASSIC[k]);
    const s = encodeCostume(c);
    assert.ok(!s.includes('x') && s.length <= 22, s);
    assert.equal(isDetailed(c), false);
    assert.deepEqual(oldDecode(s), oldPart(c));
    assert.deepEqual(decodeCostume(s), c);
    assert.deepEqual(oldPart(classicOf(c)), oldPart(c));
    assert.equal(fitCostume(s, COSTUME_CLASSIC), s);
  }
});

test('the crowd draws from the classic palettes by position: they must not grow', () => {
  assert.deepEqual([HAIR_COLOURS.length, TOP_COLOURS.length, BOTTOM_COLOURS.length, SHOE_COLOURS.length, SKIN_TONES.length], [12, 16, 12, 8, 10]);
  assert.equal(COSTUME_RANGES.topColour, ALL_TOP_COLOURS.length);
  assert.equal(COSTUME_RANGES.hairColour, ALL_HAIR_COLOURS.length);
  assert.equal(COSTUME_RANGES.bottomColour, ALL_BOTTOM_COLOURS.length);
  assert.equal(COSTUME_RANGES.shoes, ALL_SHOE_COLOURS.length);
  for (const k of ['hair', 'top', 'bottom', 'hat']) assert.equal(COSTUME_RANGES[k], { hair: HAIR_STYLES, top: TOP_STYLES, bottom: BOTTOM_STYLES, hat: HAT_STYLES }[k].length);
});

test('fields of later versions are skipped, and a block needs its header', () => {
  assert.deepEqual(decodeCostume('s2h0x1r1x7r2zzx2l1'), { ...DEFAULT_COSTUME, shoeStyle: 1, face: 1 });
  assert.deepEqual(decodeCostume('s2h0r1'), { ...DEFAULT_COSTUME });
  assert.deepEqual(decodeCostume('s2h0x1r9'), { ...DEFAULT_COSTUME });
});

test('height stays in its range and is a classic look by itself', () => {
  assert.equal(scaleOf(DEFAULT_COSTUME), 1);
  assert.equal(heightOf({ ...DEFAULT_COSTUME, height: 0 }).toFixed(2), '1.56');
  assert.equal(heightOf({ ...DEFAULT_COSTUME, height: COSTUME_RANGES.height - 1 }).toFixed(2), '1.88');
  assert.equal(isDetailed({ ...DEFAULT_COSTUME, height: 3 }), false);
});

test('the fifty: a colour of its own under a pagh', async () => {
  const { FIFTY_COLOURS, encodeCostume, decodeCostume, isDetailed } = await import('../costume.ts');
  for (let fifty = 0; fifty <= FIFTY_COLOURS.length; fifty++) {
    const c = { ...DEFAULT_COSTUME, hat: PAGH, hatColour: 14, fifty };
    assert.equal(decodeCostume(encodeCostume(c)).fifty, fifty);
    assert.equal(isDetailed(c), fifty > 0);
  }
});
