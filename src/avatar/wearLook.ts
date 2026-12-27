import {
  ALL_BOTTOM_COLOURS, ALL_HAIR_COLOURS, ALL_SHOE_COLOURS, ALL_TOP_COLOURS, BAG_COLOURS, BAGS, BOTTOM_STYLES, DEFAULT_COSTUME, EYE_COLOURS, FIFTY_COLOURS, GLASSES, GLOVE_COLOURS,
  HAIR_STYLES, HAT_COLOURS, HAT_STYLES, INNER_COLOURS, LIP_COLOURS, PATTERN_COLOURS, PATTERNED, SCARF_COLOURS, SHOE_STYLES, SKIN_TONES, TOP_STYLES, heightOf, hoodUp,
  tartanAverage, tartanOf, turbanOf, type Costume,
} from './costume';
import { FIFTY_SHADE, linear, SLOT } from '../npc/people/look';

/**
 * What a costume is on the detailed character (src/avatar/wear.ts): the parts it draws and the numbers its shader reads,
 * in the crowd's own layout (src/npc/people/look.ts person(): colours per slot, then rows 20-27), so the crowd's surface
 * paint draws both. Pure; src/avatar/random.ts turns the same numbers back into a costume.
 */
export const LOOK_W = 28;
/** the slot of the kilt's cloth (free in the crowd's list; the shader weaves the tartan there) */
export const TARTAN_SLOT = 16;

/** a slider's step → the crowd's number: value(step) = from + step * by */
export const STEPS = {
  build: { from: -0.25, by: 0.125 }, curves: { from: -0.28, by: 0.14 }, jaw: { from: -0.45, by: 0.15 }, faceWidth: { from: -0.30, by: 0.15 },
  eyeSize: { from: 0.90, by: 0.04 }, eyeSlant: { from: -0.05, by: 0.037 }, browWeight: { from: 0.60, by: 0.17 }, browHeight: { from: -0.0021, by: 0.0007 },
  smile: { from: -0.30, by: 0.1625 }, blush: { from: 0, by: 0.17 }, stubble: { from: 0, by: 0.116 }, lashes: { from: 0.10, by: 0.225 }, age: { from: 0, by: 0.2 },
} as const satisfies Partial<Record<keyof Costume, { from: number; by: number }>>;
export type Stepped = keyof typeof STEPS;
export const stepped = (c: Costume, k: Stepped) => STEPS[k].from + STEPS[k].by * c[k];

const HAIR: Record<(typeof HAIR_STYLES)[number], string | null> = {
  short: 'hair_short', buzz: 'hair_buzz', long: 'hair_long', ponytail: 'hair_ponytail', curly: 'hair_curly', bun: 'hair_bun', bald: null,
  side: 'hair_side', bob: 'hair_bob', locs: 'hair_locs', ring: 'hair_ring',
};
const TOP: Record<(typeof TOP_STYLES)[number], string> = {
  hoodie: 'top_hoodie', tee: 'top_tee', crewneck: 'top_crewneck', jacket: 'top_jacket', 'button-up': 'top_shirt', 'plain-hoodie': 'top_hoodie_plain',
  sweater: 'top_sweater', tank: 'top_tank', blazer: 'top_blazer', coat: 'top_coat', puffer: 'top_puffer', raincoat: 'top_raincoat', labcoat: 'top_labcoat',
};
const BOTTOM: Record<(typeof BOTTOM_STYLES)[number], string> = {
  jeans: 'bottom_jeans', chinos: 'bottom_chinos', shorts: 'bottom_shorts', skirt: 'bottom_skirt', kilt: CLASSIC_PART('kilt'), leggings: 'bottom_leggings',
  joggers: 'bottom_joggers', 'long-skirt': 'bottom_long_skirt',
};
const SHOES: Record<(typeof SHOE_STYLES)[number], string> = { sneakers: 'shoes_sneaker', boots: 'shoes_boot', 'dress shoes': 'shoes_dress' };
/** the pieces taken from the student's own model */
function CLASSIC_PART(what: 'head' | 'kilt' | 'cap') { return `classic_${what}`; }

export interface WearParts {
  /** from the shoulders down */
  body: string[];
  /** from the neck up: left out in first person */
  head: string[];
}

/** hair too big for a hat of the usual size, for a hood, or for a headband */
const bigHair = (c: Costume) => ['curly', 'bun', 'locs'].includes(HAIR_STYLES[c.hair]);
/** wider than a hijab's drape: it goes inside the collar */
const coatLike = (c: Costume) => ['blazer', 'coat', 'puffer', 'raincoat', 'labcoat'].includes(TOP_STYLES[c.top]);
/** Why something chosen does not show, if so (the wardrobe says it). */
export const phonesShow = (c: Costume) => c.headphones > 0 && !c.hat && !bigHair(c);
export const scarfShows = (c: Costume) => c.scarf > 0 && HAT_STYLES[c.hat] !== 'hijab' && !hoodUp(c);
export const lanyardShows = (c: Costume) => c.lanyard > 0 && !['coat', 'puffer', 'raincoat', 'blazer', 'labcoat'].includes(TOP_STYLES[c.top]);

export function wearParts(c: Costume): WearParts {
  const body = ['hands', TOP[TOP_STYLES[c.top]], BOTTOM[BOTTOM_STYLES[c.bottom]], SHOES[SHOE_STYLES[c.shoeStyle]]];
  const bag = BAGS[c.bag];
  if (bag !== 'none') body.push(bag);
  if (lanyardShows(c)) body.push('lanyard');
  const head = [c.face ? 'head' : CLASSIC_PART('head')];
  const style = HAIR_STYLES[c.hair], hair = HAIR[style], hat = HAT_STYLES[c.hat], big = bigHair(c);
  if (turbanOf(c)) { if (hair) head.push('hair_pagh'); head.push(`hat_${hat}`); }
  else if (hat === 'hijab') head.push(coatLike(c) ? 'hijab_in' : 'hijab');
  else if (hoodUp(c)) {
    // what would come through the hood is shorter under it (as in src/npc/people/look.ts)
    if (hair) head.push(style === 'ring' ? hair : 'hair_buzz');
    head.push('hood');
  } else {
    if (hair) head.push(c.hat && style === 'side' ? 'hair_short' : hair); // (its quiff would stand out over a brim)
    if (hat === 'beanie') head.push(big ? 'hat_beanie_big' : 'hat_beanie');
    if (hat === 'cap') head.push(big ? CLASSIC_PART('cap') : 'hat_cap');
  }
  if (c.face && c.beard) head.push('beard');
  const g = GLASSES[c.glasses];
  if (g !== 'none') head.push(`glasses_${g}`);
  if (scarfShows(c)) head.push('scarf');
  if (phonesShow(c)) head.push('headphones');
  return { body, head };
}

const COATS = ['blazer', 'coat', 'labcoat', 'raincoat', 'puffer'];
const smooth = (t: number) => t * t * (3 - 2 * t);

/** The look texture's LOOK_W texels. */
export function wearLook(c: Costume, out = new Float32Array(LOOK_W * 4)): Float32Array {
  out.fill(0);
  const set = (i: number, v: readonly number[], w = 0) => { out[i * 4] = v[0]; out[i * 4 + 1] = v[1]; out[i * 4 + 2] = v[2]; out[i * 4 + 3] = w; };
  const age = stepped(c, 'age');
  const skin = linear(SKIN_TONES[c.skin]);
  const grey = linear('#c9c6c0'), dye = linear(ALL_HAIR_COLOURS[c.hairColour]);
  const hair = dye.map((x, i) => x + (grey[i] - x) * smooth(age));
  const [top, accent] = ALL_TOP_COLOURS[c.topColour];
  set(SLOT.skin, skin);
  set(SLOT.hair, hair);
  set(SLOT.top, linear(top));
  set(SLOT.accent, linear(accent));
  set(SLOT.bottom, linear(BOTTOM_STYLES[c.bottom] === 'kilt' ? tartanAverage(tartanOf(c)) : ALL_BOTTOM_COLOURS[c.bottomColour]));
  set(SLOT.shoes, linear(ALL_SHOE_COLOURS[c.shoes]));
  set(SLOT.hat, linear(HAT_COLOURS[c.hatColour][0]));
  set(SLOT.hand, c.gloves ? linear(GLOVE_COLOURS[c.gloves - 1]) : skin);
  set(SLOT.inner, linear(INNER_COLOURS[c.inner]));
  set(SLOT.fifty, c.fifty ? linear(FIFTY_COLOURS[c.fifty - 1]) : linear(HAT_COLOURS[c.hatColour][0]).map((x) => x * FIFTY_SHADE));
  set(SLOT.bag, linear(BAG_COLOURS[c.bagColour]));
  set(SLOT.scarf, linear(SCARF_COLOURS[Math.max(0, c.scarf - 1)]));
  // shape, face: person()'s rows
  const heavy = stepped(c, 'build'), h = heightOf(c), style = TOP_STYLES[c.top];
  set(20, [stepped(c, 'curves'), heavy, stepped(c, 'jaw')], stepped(c, 'faceWidth'));
  // (a shorter person's head is a little larger for the body)
  set(21, [1, 1, 1], 1 + (1.78 - h) * 0.35);
  const p = PATTERNED.includes(style) ? c.pattern : 0;
  const size = p > 3 ? 0.045 + 0.025 * (p - 4) : 0.03 + 0.025 * (p - 1);
  set(22, [p === 0 ? 0 : p > 3 ? 2 : 1, size, 0.10 * age], 0.10 * Math.max(0, heavy) + (COATS.includes(style) ? 0.05 : 0) + (style === 'puffer' ? 0.05 : style === 'raincoat' ? 0.08 : 0)
    + 0.03 * Math.max(0, stepped(c, 'curves')));
  set(23, [stepped(c, 'browWeight'), c.lips ? (c.lips % 2 ? 0.40 : 0.80) : 0, stepped(c, 'stubble')], stepped(c, 'eyeSize') - 0.06 * age);
  set(24, linear(EYE_COLOURS[c.eyeColour]), stepped(c, 'lashes'));
  set(25, linear(LIP_COLOURS[c.lips ? (c.lips - 1) >> 1 : 0]));
  set(26, [stepped(c, 'blush'), stepped(c, 'smile'), stepped(c, 'eyeSlant')], stepped(c, 'browHeight'));
  set(27, linear(PATTERN_COLOURS[c.patternColour]));
  return out;
}

/** What of a look the skeleton has to know (rad): arms clear of a broad body or a coat, the left one also of a tote; a stoop. */
export function bearing(c: Costume): { spread: number; left: number; run: number; stoop: number } {
  const l = wearLook(c);
  return { spread: l[22 * 4 + 3], left: BAGS[c.bag] === 'tote' ? TOTE_ARM + 1.3 * l[22 * 4 + 3] : 0, run: BAGS[c.bag] === 'tote' ? TOTE_RUN : 0, stoop: l[22 * 4 + 2] };
}
const TOTE_ARM = 0.2;
/** and so much more in a full run, whose forearm swings across it */
const TOTE_RUN = 0.12;

/** Does the geometry change between two costumes (or only colours)? */
export function shapeKey(c: Costume): string {
  const { body, head } = wearParts(c);
  return [...body, '|', ...head, c.build, c.curves, c.face ? c.jaw : DEFAULT_COSTUME.jaw, c.face ? c.faceWidth : 0, c.height].join(',');
}
