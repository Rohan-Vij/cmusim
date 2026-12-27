/**
 * Avatar costumes: the options, their palettes and the costume string players send each other.
 *
 * Dependency-free (no three.js, no relative imports): the unit tests (src/avatar/tests/costume.test.mjs), the
 * multiplayer fallback avatar and the customization panel all read it.
 *
 * The string travels through the multiplayer server unchanged, so it has to pass its token check
 * (src/net/protocol.ts sanitizeToken: 1..COSTUME_MAX chars of [a-z0-9_-], lowercased). It is a run of
 * two-character fields, a tag letter then one base-36 digit:
 *
 *   s skin tone   h hair colour   d hair style   t top style   c top colour   b bottoms style   p bottoms colour
 *   (the tartan when the bottoms are a kilt)   f shoe colour   a hat   k hat colour   g glasses
 *
 * `s` and `h` are always written first; the other fields only when they differ from DEFAULT, so this classic part is
 * at most 22 characters and the plain look is the old 's<skin>h<hair>' form. Then come blocks, 'x1' (clothes) and 'x2'
 * (body and face), with tags of their own (EXTRA). A value newer than the classic part (a coat, a new colour) is
 * written as its nearest classic value under the old tag and exactly in the block; the blocks never use the classic
 * tags, so older clients read a sensible classic look and skip the rest (docs/WARDROBE.md).
 *
 * Older strings ('s2h4') still parse: their
 * indices are the first six entries of SKIN_TONES / HAIR_COLOURS, which kept their colours. Decoding ignores
 * unknown tags, out-of-range values and stray characters, and never throws: a string with no usable field
 * decodes to null (callers keep the current look).
 */

export const SKIN_TONES = [
  '#f2cdb0', '#e3b08c', '#c8946e', '#a66e48', '#7b4c30', '#55331f', // 0-5: the original six (old strings)
  '#fbe2cf', '#d6a07c', '#8f5a38', '#3b2216',
] as const;
/** light to dark, for the swatch row */
export const SKIN_ORDER = [6, 0, 1, 7, 2, 3, 8, 4, 5, 9];

export const HAIR_COLOURS = [
  '#3a271b', '#16110e', '#6b4428', '#b08a52', '#7a3519', '#2c2c30', // 0-5: the original six (old strings)
  '#dcc48e', '#c9c6c0', // platinum blond, silver
  '#e0559a', '#3d7fd8', '#7d4fcb', '#25a07a', // dyed: pink, blue, purple, green
] as const;
export const HAIR_NAMES = ['dark brown', 'black', 'brown', 'dirty blond', 'auburn', 'charcoal', 'platinum', 'silver', 'pink', 'blue', 'purple', 'green'];
/** natural colours (the name-derived look never dyes) */
const HAIR_NATURAL = [0, 1, 2, 3, 4, 5, 6];

/** (the first CLASSIC.hair are the student model's; the others need the detailed character, src/avatar/wear.ts) */
export const HAIR_STYLES = ['short', 'buzz', 'long', 'ponytail', 'curly', 'bun', 'bald', 'side', 'bob', 'locs', 'ring'] as const;
export type HairStyle = (typeof HAIR_STYLES)[number];

export const TOP_STYLES = ['hoodie', 'tee', 'crewneck', 'jacket', 'button-up', 'plain-hoodie', 'sweater', 'tank', 'blazer', 'coat', 'puffer', 'raincoat', 'labcoat'] as const;
export type TopStyle = (typeof TOP_STYLES)[number];
export const TOP_NAMES = ['CMU hoodie', 't-shirt', 'crewneck', 'jacket', 'button-up', 'plain hoodie', 'sweater', 'tank top', 'blazer', 'coat', 'puffer', 'raincoat', 'lab coat'];

/** [colour, accent]: the accent is the hoodie's lettering and strings, the jacket's ribbing, the shirt's buttons */
export const TOP_COLOURS: readonly (readonly [string, string])[] = [
  ['#c41230', '#f4efe6'], // 0 Carnegie red (the default: the CMU hoodie)
  ['#9b9ca1', '#c41230'], // 1 heather grey
  ['#1f1f23', '#f4efe6'], // 2 black
  ['#ecebe6', '#c41230'], // 3 white
  ['#22314f', '#f4efe6'], // 4 navy
  ['#2f5b3d', '#f1e6c8'], // 5 forest
  ['#2f5fb4', '#f4efe6'], // 6 royal blue
  ['#d9a52b', '#2a2a2e'], // 7 mustard
  ['#a690c9', '#2a2a2e'], // 8 lavender
  ['#2a8a8a', '#f4efe6'], // 9 teal
  ['#b88a5a', '#2a2a2e'], // 10 camel
  ['#e06a2a', '#2a2a2e'], // 11 orange
  ['#e7a3b6', '#2a2a2e'], // 12 pink
  ['#6b1a2a', '#e8c25a'], // 13 maroon
  ['#f29a1f', '#22314f'], // 14 kesri (saffron)
  ['#5f6332', '#f1e6c8'], // 15 olive
];

export const BOTTOM_STYLES = ['jeans', 'chinos', 'shorts', 'skirt', 'kilt', 'leggings', 'joggers', 'long-skirt'] as const;
export type BottomStyle = (typeof BOTTOM_STYLES)[number];
export const BOTTOM_COLOURS = [
  '#3d5e8c', // 0 denim (the default)
  '#27364f', // 1 dark wash
  '#7e9dc4', // 2 light wash
  '#222226', // 3 black
  '#b9a27a', // 4 khaki
  '#5d6440', // 5 olive
  '#7c7f86', // 6 grey
  '#263552', // 7 navy
  '#ddd3bd', // 8 cream
  '#6a4a32', // 9 brown
  '#c41230', // 10 red
  '#a690c9', // 11 lilac
] as const;

/**
 * Kilt tartans: the bottoms colour field picks one when the bottoms are a kilt. A sett is the half threadcount of
 * a symmetric tartan (pivot to pivot: the pattern mirrors at both ends), [colour key, threads], as tartans are
 * written (e.g. Y/4 G4 R4 ...). The shader repeats it both ways (warp and weft) in a 2/2 twill.
 */
export interface Tartan { name: string; colours: Record<string, string>; sett: readonly (readonly [string, number])[] }
export const TARTANS: readonly Tartan[] = [
  {
    // Carnegie (the clan tartan CMU took as its official school colour, on the Kiltie Band and Scotty): a dark
    // blue field with green, red and yellow; Y/4 G4 R4 G4 R4 G12 K12 R4 B12 R4 B4 R4 B/6 (modern colours)
    name: 'Carnegie',
    colours: { Y: '#e8c13a', G: '#14563a', R: '#b8141f', K: '#141414', B: '#1d2c5a' },
    sett: [['Y', 4], ['G', 4], ['R', 4], ['G', 4], ['R', 4], ['G', 12], ['K', 12], ['R', 4], ['B', 12], ['R', 4], ['B', 4], ['R', 4], ['B', 6]],
  },
  {
    // a red dress tartan in the Royal Stewart manner
    name: 'Red',
    colours: { R: '#c01622', B: '#1d2f6b', K: '#141414', Y: '#e5c33c', W: '#efece4', G: '#1f5e3a' },
    sett: [['R', 36], ['B', 8], ['K', 12], ['Y', 2], ['K', 2], ['W', 2], ['K', 2], ['G', 16], ['R', 8], ['K', 2], ['R', 4], ['W', 2]],
  },
  {
    // a dark green and blue tartan in the Black Watch manner
    name: 'Green',
    colours: { B: '#1e2a52', K: '#121414', G: '#1d4a33' },
    sett: [['B', 22], ['K', 4], ['B', 4], ['K', 4], ['B', 4], ['K', 20], ['G', 24], ['K', 6], ['G', 24], ['K', 20], ['B', 22], ['K', 4], ['B', 4]],
  },
  {
    // a grey check with black and white
    name: 'Grey',
    colours: { L: '#a5a7ab', D: '#55585e', K: '#1a1b1e', W: '#ece9e2', R: '#a8202e' },
    sett: [['L', 24], ['K', 4], ['L', 4], ['K', 4], ['D', 20], ['W', 4], ['D', 20], ['K', 4], ['R', 2]],
  },
];

export const SHOE_COLOURS = ['#eceae5', '#26262a', '#c41230', '#8d9096', '#22314f', '#a87a4e', '#2f7a4a', '#e7a3b6'] as const;

/**
 * More colours, after the classic ones in the same field. The palettes above stay as they are: the crowd draws from them
 * by position (src/npc/people/look.ts), so a longer list there would dress everybody anew.
 */
export const ALL_HAIR_COLOURS: readonly string[] = [...HAIR_COLOURS, '#8d8b88', '#ece9e2', '#c4512a', '#8f2436'];
export const ALL_TOP_COLOURS: readonly (readonly [string, string])[] = [
  ...TOP_COLOURS,
  ['#3a3f4a', '#f4efe6'], ['#6d6a62', '#2a2a2e'], ['#5a4a3c', '#f1e6c8'], ['#8a6b4a', '#2a2a2e'], // slate, stone, brown, tan
  ['#e0b02c', '#2a2a2e'], ['#cfdcec', '#22314f'], ['#dfe8dc', '#2f5b3d'], ['#f3e6e0', '#6b1a2a'], // yellow, pale blue, sage, blush
  ['#3e6f8a', '#f4efe6'], ['#5b3a6e', '#f4efe6'], ['#29a38a', '#f4efe6'], ['#e8483c', '#f4efe6'], // steel blue, plum, mint, coral
];
export const ALL_BOTTOM_COLOURS: readonly string[] = [...BOTTOM_COLOURS, '#3a3d44', '#8d8574', '#2f5b3d', '#6b1a2a'];
export const ALL_SHOE_COLOURS: readonly string[] = [...SHOE_COLOURS, '#4a3022', '#1f1c1b', '#6e4a30', '#e8483c', '#2d7fd1', '#c9e23b'];
export const SHOE_STYLES = ['sneakers', 'boots', 'dress shoes'] as const;
export const BAGS = ['none', 'backpack', 'tote'] as const;
export const BAG_COLOURS = ['#22242a', '#2d3f5e', '#6b2731', '#4c5a41', '#8b8f96', '#a87c4f', '#2f6f73', '#c65a3a', '#e6dcc4', '#7e8a6a'] as const;
/** worn when the field is not 0: colour field - 1 */
export const SCARF_COLOURS = ['#a63a3a', '#3d5a45', '#c9b79a', '#2f4f7f', '#8a8f98', '#d9a52b', '#5b3a6e'] as const;
/** the fifty: the under-band whose triangle shows under a pagh's front (0 in the costume: the pagh's own colour) */
export const FIFTY_COLOURS = ['#ecebe6', '#1f1f23', '#c41230', '#f29a1f', '#f0c93a', '#2f5fb4', '#22314f', '#6b1a2a', '#e7a3b6'] as const;
export const GLOVE_COLOURS = ['#1f2023', '#3a3f4a', '#6b2731', '#5a4a3c'] as const;
export const PATTERNS = ['plain', 'fine stripes', 'stripes', 'wide stripes', 'small checks', 'checks', 'large checks'] as const;
/** the tops a pattern shows on */
export const PATTERNED: readonly TopStyle[] = ['tee', 'button-up', 'sweater', 'crewneck', 'plain-hoodie', 'tank'];
export const PATTERN_COLOURS = ['#ecebe6', '#22314f', '#1f1f23', '#c41230', '#d9a52b', '#c9a86a'] as const;
/** what shows under an open coat, blazer or lab coat */
export const INNER_COLOURS = ['#eef0f2', '#cfdcec', '#1f1f23', '#c41230', '#22314f', '#5d6440', '#8a8f98', '#d8c7a8', '#7fa3c7'] as const;
export const OPEN_TOPS: readonly TopStyle[] = ['blazer', 'coat', 'labcoat'];
export const EYE_COLOURS = ['#4a2f1c', '#3a2416', '#5b3b22', '#6b5a34', '#4c6a4f', '#4f6f8c', '#6f8796'] as const;
export const LIP_COLOURS = ['#a8323c', '#8c2f45', '#c0565c', '#7a2a30'] as const;
/** pagh: a Sikh turban (dastar) in the Patiala Shahi style; dumalla: the rounder, taller wrap. Both cover all the hair. */
/** hijab: covers hair, ears and neck; hood: a raised hood (tops in HOODED), in its colour */
export const HAT_STYLES = ['none', 'beanie', 'cap', 'pagh', 'dumalla', 'hijab', 'hood'] as const;
export type HatStyle = (typeof HAT_STYLES)[number];
export const HAT_NAMES = ['none', 'beanie', 'cap', 'pagh (dastar)', 'dumalla', 'hijab', 'hood up'];
export const HOODED: readonly TopStyle[] = ['hoodie', 'plain-hoodie', 'raincoat', 'jacket', 'coat', 'puffer'];
/** hats take the top palette (colour only): it holds the common pagh colours too (kesri, navy, black, white, maroon,
 * royal blue, pink, olive) */
export const HAT_COLOURS = TOP_COLOURS;
/** The turban a costume wears, if any (the far figure takes its shape). */
export function turbanOf(c: Costume): 'pagh' | 'dumalla' | null {
  const h = HAT_STYLES[c.hat];
  return h === 'pagh' || h === 'dumalla' ? h : null;
}
export const GLASSES = ['none', 'round', 'square', 'shades'] as const;
export type GlassesStyle = (typeof GLASSES)[number];

export interface Costume {
  skin: number;
  hairColour: number;
  hair: number;
  top: number;
  topColour: number;
  bottom: number;
  bottomColour: number;
  shoes: number;
  hat: number;
  hatColour: number;
  glasses: number;
  // ---- the detailed character's (docs/WARDROBE.md)
  shoeStyle: number;
  bag: number;
  bagColour: number;
  /** 0 none, else 1 + the colour */
  scarf: number;
  gloves: number;
  headphones: number;
  lanyard: number;
  pattern: number;
  patternColour: number;
  inner: number;
  /** 0 the pagh's colour, else 1 + the colour */
  fifty: number;
  /** 0 .. 16: 1.56 .. 1.88 m (heightOf) */
  height: number;
  /** slim .. broad, straight .. curved: DEFAULT is the student's body */
  build: number;
  curves: number;
  /** 0: the classic face; 1: the detailed one, which the fields below shape */
  face: number;
  jaw: number;
  faceWidth: number;
  eyeColour: number;
  eyeSize: number;
  eyeSlant: number;
  browWeight: number;
  browHeight: number;
  smile: number;
  /** 0 natural, else 1 + 2 * colour + (0 soft, 1 full) */
  lips: number;
  blush: number;
  stubble: number;
  beard: number;
  age: number;
  lashes: number;
}

/** the plain look: middle skin tone, short dark-brown hair, the red CMU hoodie, jeans, white sneakers */
export const DEFAULT_COSTUME: Readonly<Costume> = Object.freeze({
  skin: 2, hairColour: 0, hair: 0, top: 0, topColour: 0, bottom: 0, bottomColour: 0, shoes: 0, hat: 0, hatColour: 0, glasses: 0,
  shoeStyle: 0, bag: 0, bagColour: 0, scarf: 0, gloves: 0, headphones: 0, lanyard: 0, pattern: 0, patternColour: 0, inner: 0, fifty: 0,
  height: 11, build: 2, curves: 2, face: 0, jaw: 5, faceWidth: 3, eyeColour: 0, eyeSize: 3, eyeSlant: 3, browWeight: 2,
  browHeight: 3, smile: 4, lips: 0, blush: 2, stubble: 0, beard: 0, age: 0, lashes: 1,
});

const rgbOf = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
/** for each colour past the classic ones, the classic colour closest to it */
function nearest(all: readonly string[], classic: number): number[] {
  return all.slice(classic).map((hex) => {
    const a = rgbOf(hex);
    let best = 0, d = Infinity;
    for (let i = 0; i < classic; i++) {
      const b = rgbOf(all[i]);
      const e = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
      if (e < d) { d = e; best = i; }
    }
    return best;
  });
}
const at = (list: readonly string[], ...names: string[]) => names.map((n) => list.indexOf(n));

/**
 * Classic field tag, Costume key, how many values are classic (in the order written); for a field with newer values their
 * tag in block 1 and the classic value each falls back to.
 */
const FIELDS: readonly (readonly [string, keyof Costume, number, string?, number[]?])[] = [
  ['s', 'skin', SKIN_TONES.length],
  ['h', 'hairColour', HAIR_COLOURS.length, 'q', nearest(ALL_HAIR_COLOURS, HAIR_COLOURS.length)],
  ['d', 'hair', 7, 'e', at(HAIR_STYLES, 'short', 'long', 'long', 'buzz')],
  ['t', 'top', 5, 'i', at(TOP_STYLES, 'crewneck', 'crewneck', 'tee', 'jacket', 'jacket', 'jacket', 'jacket', 'jacket')],
  ['c', 'topColour', TOP_COLOURS.length, 'm', nearest(ALL_TOP_COLOURS.map((c) => c[0]), TOP_COLOURS.length)],
  ['b', 'bottom', 5, 'j', at(BOTTOM_STYLES, 'chinos', 'chinos', 'skirt')],
  ['p', 'bottomColour', BOTTOM_COLOURS.length, 'n', nearest(ALL_BOTTOM_COLOURS, BOTTOM_COLOURS.length)],
  ['f', 'shoes', SHOE_COLOURS.length, 'o', nearest(ALL_SHOE_COLOURS, SHOE_COLOURS.length)],
  ['a', 'hat', 5, 'l', at(HAT_STYLES, 'beanie', 'none')],
  ['k', 'hatColour', HAT_COLOURS.length],
  ['g', 'glasses', GLASSES.length],
];
/** block, tag, Costume key, option count. Never the classic tags (nor x): older clients would read them. */
const EXTRA: readonly (readonly [1 | 2, string, keyof Costume, number])[] = [
  [1, 'r', 'shoeStyle', SHOE_STYLES.length],
  [1, 'u', 'bag', BAGS.length],
  [1, 'v', 'bagColour', BAG_COLOURS.length],
  [1, 'w', 'scarf', SCARF_COLOURS.length + 1],
  [1, 'y', 'gloves', GLOVE_COLOURS.length + 1],
  [1, 'z', 'headphones', 2],
  [1, '0', 'lanyard', 2],
  [1, '1', 'pattern', PATTERNS.length],
  [1, '2', 'patternColour', PATTERN_COLOURS.length],
  [1, '3', 'inner', INNER_COLOURS.length],
  [1, '4', 'fifty', FIFTY_COLOURS.length + 1],
  [2, 'e', 'height', 17],
  [2, 'i', 'build', 11],
  [2, 'j', 'curves', 11],
  [2, 'l', 'face', 2],
  [2, 'm', 'jaw', 11],
  [2, 'n', 'faceWidth', 11],
  [2, 'o', 'eyeColour', EYE_COLOURS.length],
  [2, 'q', 'eyeSize', 7],
  [2, 'r', 'eyeSlant', 7],
  [2, 'u', 'browWeight', 7],
  [2, 'v', 'browHeight', 7],
  [2, 'w', 'smile', 9],
  [2, 'y', 'lips', 1 + 2 * LIP_COLOURS.length],
  [2, 'z', 'lashes', 5],
  [2, '0', 'blush', 6],
  [2, '1', 'stubble', 6],
  [2, '2', 'beard', 2],
  [2, '3', 'age', 6],
];
/** option counts per field (the panel and the tests) */
export const COSTUME_RANGES: Readonly<Record<keyof Costume, number>> = Object.freeze(Object.fromEntries([
  ...FIELDS.map(([, k, n, , more]) => [k, n + (more?.length ?? 0)]),
  ...EXTRA.map(([, , k, n]) => [k, n]),
]) as Record<keyof Costume, number>);
/** how many values of a field the classic character has */
export const CLASSIC: Readonly<Partial<Record<keyof Costume, number>>> = Object.freeze(Object.fromEntries(FIELDS.map(([, k, n]) => [k, n])));
/** the server's costume token limit (src/net/protocol.ts COSTUME_MAX), and what servers before it took */
export const COSTUME_CHARS = 128;
export const CLASSIC_CHARS = 24;
const KEYS = Object.keys(COSTUME_RANGES) as (keyof Costume)[];

/** Clamp every field into range (integers; out of range → the default). */
export function normalizeCostume(c: Partial<Costume>): Costume {
  const out = { ...DEFAULT_COSTUME };
  for (const key of KEYS) {
    const v = c[key];
    if (typeof v === 'number' && Number.isInteger(v) && v >= 0 && v < COSTUME_RANGES[key]) out[key] = v;
  }
  return out;
}

/** The nearest look the classic character can wear: what older clients see, and what shows until the parts are loaded. */
export function classicOf(c: Costume): Costume {
  const out = { ...DEFAULT_COSTUME, height: c.height };
  for (const [, key, n, , more] of FIELDS) out[key] = c[key] < n ? c[key] : more![c[key] - n];
  return out;
}

/** Does the look need the detailed character (src/avatar/wear.ts)? Height alone does not. */
export function isDetailed(c: Costume): boolean {
  for (const [, key, n] of FIELDS) if (c[key] >= n) return true;
  for (const [, , key] of EXTRA) if (key !== 'height' && c[key] !== DEFAULT_COSTUME[key]) return true;
  return false;
}

/** body height (m); the model is built at 1.78 */
export const heightOf = (c: Costume) => 1.56 + 0.02 * c.height;
export const scaleOf = (c: Costume) => (c.height === DEFAULT_COSTUME.height ? 1 : heightOf(c) / 1.78);

export function encodeCostume(c: Partial<Costume>): string {
  const n = normalizeCostume(c);
  let s = '';
  const block = ['', '', ''];
  for (const [tag, key, count, tag2, more] of FIELDS) {
    const v = n[key] < count ? n[key] : more![n[key] - count];
    if (tag === 's' || tag === 'h' || v !== DEFAULT_COSTUME[key]) s += tag + v.toString(36);
    if (n[key] >= count) block[1] += tag2! + (n[key] - count).toString(36);
  }
  for (const [b, tag, key] of EXTRA) if (n[key] !== DEFAULT_COSTUME[key]) block[b] += tag + n[key].toString(36);
  for (const b of [1, 2]) if (block[b]) s += `x${b}${block[b]}`;
  return s;
}

/** Decode a costume string (new or old form); null when nothing in it is usable. Never throws. */
export function decodeCostume(raw: unknown): Costume | null {
  if (typeof raw !== 'string' || !raw) return null;
  const str = raw.toLowerCase();
  // the old form, 's<skin>h<hair>' with decimal indices, clamped as it always was. Single digits read the same
  // as two new fields (and new strings use 6-9), so only a multi-digit index takes this path.
  const old = /^s(\d+)h(\d+)$/.exec(str);
  if (old && str.length > 4) {
    return { ...DEFAULT_COSTUME, skin: Math.min(Number(old[1]), 5), hairColour: Math.min(Number(old[2]), 5) };
  }
  const out: Partial<Costume> = {};
  let found = false, block = 0;
  for (let i = 0; i + 1 < str.length; i += 2) {
    const tag = str[i], v = parseInt(str[i + 1], 36);
    if (!Number.isInteger(v) || v < 0) continue;
    if (tag === 'x') { block = v; continue; }
    let key: keyof Costume | undefined, add = 0, n = 0;
    const classic = FIELDS.find((x) => x[0] === tag); // read anywhere, as older clients do: no block uses these tags
    if (classic) { key = classic[1]; n = classic[2]; } else if (block) {
      const f = block === 1 ? FIELDS.find((x) => x[3] === tag) : undefined;
      const e = EXTRA.find((x) => x[0] === block && x[1] === tag);
      if (f) { key = f[1]; add = f[2]; n = f[4]!.length; } else if (e) { key = e[2]; n = e[3]; }
    }
    if (!key || v >= n) continue;
    out[key] = v + add;
    found = true;
  }
  return found ? normalizeCostume(out) : null;
}

function hash(seed: string): number {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) h = Math.imul(h ^ seed.charCodeAt(i), 16777619);
  // avalanche, so neighbouring names differ in every field
  h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); h ^= h >>> 12; h = Math.imul(h, 0x297a2d39); h ^= h >>> 15;
  return h >>> 0;
}

/** hair styles the name-derived look uses (no bald, which the player can still pick) */
const NAME_HAIR = [0, 0, 1, 2, 2, 3, 4, 5];

/** A stable costume for a name (random when the name is empty): skin, natural hair; the CMU hoodie and jeans. */
export function costumeForSeed(seed: string, rand: () => number = Math.random): Costume {
  const base = seed || String(rand());
  const pick = (n: number, field = '') => hash(base + field) % n;
  return {
    ...DEFAULT_COSTUME,
    skin: pick(SKIN_TONES.length),
    hairColour: HAIR_NATURAL[pick(HAIR_NATURAL.length, ':h')],
    hair: NAME_HAIR[pick(NAME_HAIR.length, ':d')],
  };
}

/** Every classic field random: mostly natural hair, glasses and hats now and then. */
export function randomCostume(rand: () => number = Math.random): Costume {
  const r = (n: number) => Math.min(n - 1, Math.floor(rand() * n));
  const bottom = r(CLASSIC.bottom!);
  return normalizeCostume({
    skin: r(SKIN_TONES.length),
    hairColour: rand() < 0.75 ? HAIR_NATURAL[r(HAIR_NATURAL.length)] : r(HAIR_COLOURS.length),
    hair: r(CLASSIC.hair!),
    top: r(CLASSIC.top!),
    topColour: r(TOP_COLOURS.length),
    bottom,
    bottomColour: bottom === 4 ? r(TARTANS.length) : r(BOTTOM_COLOURS.length),
    shoes: r(SHOE_COLOURS.length),
    hat: rand() < 0.3 ? 1 + r(CLASSIC.hat! - 1) : 0,
    hatColour: r(HAT_COLOURS.length),
    glasses: rand() < 0.3 ? 1 + r(GLASSES.length - 1) : 0,
  });
}

/** The tartan a costume's kilt wears (a colour index past the tartans falls back to Carnegie). */
export function tartanOf(c: Costume): Tartan {
  return TARTANS[c.bottomColour] ?? TARTANS[0];
}

/** The mesh parts (blender/characters/src/build_student.py PARTS) a costume shows on the classic character. */
export function costumeParts(costume: Costume): string[] {
  const c = classicOf(costume);
  const hair = HAIR_STYLES[c.hair];
  const parts = ['body', `top_${TOP_STYLES[c.top]}`, `bottom_${BOTTOM_STYLES[c.bottom]}`];
  const hat = HAT_STYLES[c.hat];
  if (turbanOf(c)) {
    // the hair is tied up in a joora under it: only the sideburns and the nape show
    if (hair !== 'bald') parts.push('hair_pagh');
    parts.push(`hat_${hat}`);
  } else {
    if (hair !== 'bald') parts.push(`hair_${hair}`);
    // big hair (curls, a bun) takes the roomier hat
    if (hat !== 'none') parts.push(`hat_${hat}${hair === 'curly' || hair === 'bun' ? '_big' : ''}`);
  }
  const g = GLASSES[c.glasses];
  if (g !== 'none') parts.push(`glasses_${g}`);
  return parts;
}

/** Is the hood up? Only on a top that has one. */
export const hoodUp = (c: Costume) => HAT_STYLES[c.hat] === 'hood' && HOODED.includes(TOP_STYLES[c.top]);

/** sRGB hex → [r, g, b] 0..1 (still sRGB) */
export function hexRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

/** The tartan's average colour as sRGB hex, by thread share (what it reads as from afar). */
export function tartanAverage(t: Tartan): string {
  const lin = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const srgb = (c: number) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
  const acc = [0, 0, 0];
  let total = 0;
  for (const [k, n] of t.sett) {
    const rgb = hexRgb(t.colours[k] ?? '#808080');
    for (let i = 0; i < 3; i++) acc[i] += lin(rgb[i]) * n;
    total += n;
  }
  return '#' + acc.map((v) => Math.round(srgb(v / total) * 255).toString(16).padStart(2, '0')).join('');
}

/**
 * The colour (sRGB hex) of every shader slot for a costume: the vertex shader paints each vertex with its slot's
 * colour (src/avatar/avatar.ts; the slots are set per vertex by build_student.py). Slot 0 keeps the baked colour;
 * 8-10 and 12 are only on the far figure (src/avatar/lod.ts): forearm, shin, hair and bag; the first three show skin for short sleeves,
 * bare legs and no hair.
 */
export const SLOT_COUNT = 13;
export const SLOT = { fixed: 0, skin: 1, hair: 2, top: 3, accent: 4, bottom: 5, shoes: 6, hat: 7, farSleeve: 8, farShin: 9, farHair: 10, tartan: 11, farBag: 12 } as const;
export function slotColours(c: Costume): string[] {
  const skin = SKIN_TONES[c.skin];
  const [top, accent] = ALL_TOP_COLOURS[c.topColour];
  const bottomStyle = BOTTOM_STYLES[c.bottom];
  const bottom = bottomStyle === 'kilt' ? tartanAverage(tartanOf(c)) : ALL_BOTTOM_COLOURS[c.bottomColour];
  const topStyle = TOP_STYLES[c.top];
  const out = new Array<string>(SLOT_COUNT).fill('#ffffff');
  out[SLOT.skin] = skin;
  out[SLOT.hair] = ALL_HAIR_COLOURS[c.hairColour];
  out[SLOT.top] = top;
  out[SLOT.accent] = accent;
  out[SLOT.bottom] = bottom;
  out[SLOT.shoes] = ALL_SHOE_COLOURS[c.shoes];
  out[SLOT.hat] = HAT_COLOURS[c.hatColour][0];
  out[SLOT.farSleeve] = topStyle === 'tee' || topStyle === 'button-up' || topStyle === 'tank' ? skin : top;
  out[SLOT.farShin] = bottomStyle === 'kilt' ? '#ece6d6' : bottomStyle === 'shorts' || bottomStyle === 'skirt' ? skin : bottom;
  const hair = HAIR_STYLES[c.hair] === 'bald' ? skin : ALL_HAIR_COLOURS[c.hairColour];
  out[SLOT.farHair] = HAT_STYLES[c.hat] === 'hood' ? (hoodUp(c) ? top : hair) : c.hat ? HAT_COLOURS[c.hatColour][0] : hair;
  out[SLOT.farBag] = BAG_COLOURS[c.bagColour];
  return out;
}

/** localStorage key of the player's own costume (absent: the look follows the name, costumeForSeed) */
export const COSTUME_KEY = 'cmusim:costume';
/** window event the wardrobe dispatches on every change: detail { costume } (src/app/social.ts applies and sends it) */
export const COSTUME_EVENT = 'cmusim:costume';

/** The stored costume (normalized), or null when the player never chose one or storage is blocked. */
export function loadCostume(): string | null {
  try {
    const c = decodeCostume(localStorage.getItem(COSTUME_KEY));
    return c ? encodeCostume(c) : null;
  } catch { return null; }
}

/** Store the player's costume; null forgets it (back to the name-derived look). */
export function saveCostume(costume: string | null) {
  try {
    if (costume) localStorage.setItem(COSTUME_KEY, costume);
    else localStorage.removeItem(COSTUME_KEY);
  } catch { /* storage blocked: the look lasts this session */ }
}
