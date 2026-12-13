/**
 * Avatar costumes: the options, their palettes and the costume string players send each other.
 *
 * Dependency-free (no three.js, no relative imports): the unit tests (src/avatar/tests/costume.test.mjs), the
 * multiplayer fallback avatar and the customization panel all read it.
 *
 * The string travels through the multiplayer server unchanged, so it has to pass its token check
 * (src/net/protocol.ts sanitizeToken: 1..COSTUME_MAX = 24 chars of [a-z0-9_-], lowercased). It is a run of
 * two-character fields, a tag letter then one base-36 digit:
 *
 *   s skin tone   h hair colour   d hair style   t top style   c top colour   b bottoms style   p bottoms colour
 *   (the tartan when the bottoms are a kilt)   f shoe colour   a hat   k hat colour   g glasses
 *
 * `s` and `h` are always written first; the other fields only when they differ from DEFAULT, so the longest string
 * is 22 characters and the plain look is the old 's<skin>h<hair>' form. Older strings ('s2h4') still parse: their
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

export const HAIR_STYLES = ['short', 'buzz', 'long', 'ponytail', 'curly', 'bun', 'bald'] as const;
export type HairStyle = (typeof HAIR_STYLES)[number];

export const TOP_STYLES = ['hoodie', 'tee', 'crewneck', 'jacket', 'button-up'] as const;
export type TopStyle = (typeof TOP_STYLES)[number];
export const TOP_NAMES = ['CMU hoodie', 't-shirt', 'crewneck', 'jacket', 'button-up'];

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

export const BOTTOM_STYLES = ['jeans', 'chinos', 'shorts', 'skirt', 'kilt'] as const;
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
/** pagh: a Sikh turban (dastar) in the Patiala Shahi style; dumalla: the rounder, taller wrap. Both cover all the hair. */
export const HAT_STYLES = ['none', 'beanie', 'cap', 'pagh', 'dumalla'] as const;
export type HatStyle = (typeof HAT_STYLES)[number];
export const HAT_NAMES = ['none', 'beanie', 'cap', 'pagh (dastar)', 'dumalla'];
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
}

/** the plain look: middle skin tone, short dark-brown hair, the red CMU hoodie, jeans, white sneakers */
export const DEFAULT_COSTUME: Readonly<Costume> = Object.freeze({
  skin: 2, hairColour: 0, hair: 0, top: 0, topColour: 0, bottom: 0, bottomColour: 0, shoes: 0, hat: 0, hatColour: 0, glasses: 0,
});

/** field tag, Costume key, option count (in the order written) */
const FIELDS: readonly (readonly [string, keyof Costume, number])[] = [
  ['s', 'skin', SKIN_TONES.length],
  ['h', 'hairColour', HAIR_COLOURS.length],
  ['d', 'hair', HAIR_STYLES.length],
  ['t', 'top', TOP_STYLES.length],
  ['c', 'topColour', TOP_COLOURS.length],
  ['b', 'bottom', BOTTOM_STYLES.length],
  ['p', 'bottomColour', BOTTOM_COLOURS.length],
  ['f', 'shoes', SHOE_COLOURS.length],
  ['a', 'hat', HAT_STYLES.length],
  ['k', 'hatColour', HAT_COLOURS.length],
  ['g', 'glasses', GLASSES.length],
];
/** option counts per field (the panel and the tests) */
export const COSTUME_RANGES: Readonly<Record<keyof Costume, number>> = Object.freeze(
  Object.fromEntries(FIELDS.map(([, k, n]) => [k, n])) as Record<keyof Costume, number>,
);
/** the server's costume token limit (src/net/protocol.ts COSTUME_MAX) */
export const COSTUME_CHARS = 24;

/** Clamp every field into range (integers; out of range → the default). */
export function normalizeCostume(c: Partial<Costume>): Costume {
  const out = { ...DEFAULT_COSTUME };
  for (const [, key, n] of FIELDS) {
    const v = c[key];
    if (typeof v === 'number' && Number.isInteger(v) && v >= 0 && v < n) out[key] = v;
  }
  return out;
}

export function encodeCostume(c: Partial<Costume>): string {
  const n = normalizeCostume(c);
  let s = '';
  for (const [tag, key] of FIELDS) {
    if (tag === 's' || tag === 'h' || n[key] !== DEFAULT_COSTUME[key]) s += tag + n[key].toString(36);
  }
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
  let found = false;
  for (let i = 0; i + 1 < str.length; i += 2) {
    const f = FIELDS.find((x) => x[0] === str[i]);
    if (!f) continue;
    const v = parseInt(str[i + 1], 36);
    if (!Number.isInteger(v) || v < 0 || v >= f[2]) continue;
    out[f[1]] = v;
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

/** Every field random (the panel's Randomize): mostly natural hair, glasses and hats now and then. */
export function randomCostume(rand: () => number = Math.random): Costume {
  const r = (n: number) => Math.min(n - 1, Math.floor(rand() * n));
  const bottom = r(BOTTOM_STYLES.length);
  return normalizeCostume({
    skin: r(SKIN_TONES.length),
    hairColour: rand() < 0.75 ? HAIR_NATURAL[r(HAIR_NATURAL.length)] : r(HAIR_COLOURS.length),
    hair: r(HAIR_STYLES.length),
    top: r(TOP_STYLES.length),
    topColour: r(TOP_COLOURS.length),
    bottom,
    bottomColour: bottom === 4 ? r(TARTANS.length) : r(BOTTOM_COLOURS.length),
    shoes: r(SHOE_COLOURS.length),
    hat: rand() < 0.3 ? 1 + r(HAT_STYLES.length - 1) : 0,
    hatColour: r(HAT_COLOURS.length),
    glasses: rand() < 0.3 ? 1 + r(GLASSES.length - 1) : 0,
  });
}

/** The tartan a costume's kilt wears (a colour index past the tartans falls back to Carnegie). */
export function tartanOf(c: Costume): Tartan {
  return TARTANS[c.bottomColour] ?? TARTANS[0];
}

/** The mesh parts (blender/characters/src/build_student.py PARTS) a costume shows. */
export function costumeParts(c: Costume): string[] {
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
 * 8-10 are only on the far figure (src/avatar/lod.ts): forearm, shin and hair, which show skin for short sleeves,
 * bare legs and no hair.
 */
export const SLOT_COUNT = 12;
export const SLOT = { fixed: 0, skin: 1, hair: 2, top: 3, accent: 4, bottom: 5, shoes: 6, hat: 7, farSleeve: 8, farShin: 9, farHair: 10, tartan: 11 } as const;
export function slotColours(c: Costume): string[] {
  const skin = SKIN_TONES[c.skin];
  const [top, accent] = TOP_COLOURS[c.topColour];
  const bottomStyle = BOTTOM_STYLES[c.bottom];
  const bottom = bottomStyle === 'kilt' ? tartanAverage(tartanOf(c)) : BOTTOM_COLOURS[c.bottomColour];
  const topStyle = TOP_STYLES[c.top];
  const out = new Array<string>(SLOT_COUNT).fill('#ffffff');
  out[SLOT.skin] = skin;
  out[SLOT.hair] = HAIR_COLOURS[c.hairColour];
  out[SLOT.top] = top;
  out[SLOT.accent] = accent;
  out[SLOT.bottom] = bottom;
  out[SLOT.shoes] = SHOE_COLOURS[c.shoes];
  out[SLOT.hat] = HAT_COLOURS[c.hatColour][0];
  out[SLOT.farSleeve] = topStyle === 'tee' || topStyle === 'button-up' ? skin : top;
  out[SLOT.farShin] = bottomStyle === 'kilt' ? '#ece6d6' : bottomStyle === 'shorts' || bottomStyle === 'skirt' ? skin : bottom;
  out[SLOT.farHair] = c.hat ? HAT_COLOURS[c.hatColour][0] : HAIR_STYLES[c.hair] === 'bald' ? skin : HAIR_COLOURS[c.hairColour];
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
