import {
  ALL_BOTTOM_COLOURS, ALL_HAIR_COLOURS, ALL_SHOE_COLOURS, ALL_TOP_COLOURS, BAG_COLOURS, BOTTOM_STYLES, COSTUME_RANGES, EYE_COLOURS, FIFTY_COLOURS, GLOVE_COLOURS, HAIR_STYLES,
  HAT_COLOURS, HAT_STYLES, INNER_COLOURS, LIP_COLOURS, PATTERNED, PATTERN_COLOURS, SCARF_COLOURS, SHOE_STYLES, SKIN_TONES, TOP_STYLES, normalizeCostume, type Costume,
} from './costume';
import { STEPS, type Stepped } from './wearLook';
import { FIFTY_SHADE, linear, person, SLOT, type Climate } from '../npc/people/look';
import { ACTIVITIES } from '../npc/types';

/**
 * A random person for the wardrobe: somebody the crowd could have made (src/npc/people/look.ts person()), in a season
 * drawn at random, read back into a costume. What they carry in their hands and the wheelchair stay behind: a player has
 * no such things yet. Colours and shapes go to the nearest one the wardrobe offers.
 */
const SEASONS: readonly Climate[] = [
  { temp: 27, rain: false, snow: false, sunny: true }, { temp: 19, rain: false, snow: false, sunny: true }, { temp: 17, rain: false, snow: false, sunny: false },
  { temp: 11, rain: false, snow: false, sunny: false }, { temp: 12, rain: true, snow: false, sunny: false }, { temp: 3, rain: false, snow: false, sunny: true },
  { temp: -3, rain: false, snow: true, sunny: false },
];

type Rgb = readonly [number, number, number];
/** nearest by eye: compared in display values */
const eye = (c: Rgb): Rgb => [Math.sqrt(c[0]), Math.sqrt(c[1]), Math.sqrt(c[2])];
function nearest(c: Rgb, list: readonly string[]): number {
  const a = eye(c);
  let best = 0, least = Infinity;
  list.forEach((hex, i) => {
    const b = eye(linear(hex));
    const e = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
    if (e < least) { least = e; best = i; }
  });
  return best;
}
const style = <T extends string>(list: readonly T[], name: T) => list.indexOf(name);
const TOP_OF: Record<string, (typeof TOP_STYLES)[number]> = { hoodie_plain: 'plain-hoodie', shirt: 'button-up' };

export function randomPerson(seed: number): Costume {
  const roll = (n: number) => Math.imul(seed ^ (n * 0x9e3779b9), 0x85ebca6b) >>> 8;
  const p = person(seed, ACTIVITIES.indexOf(roll(1) % 12 === 0 ? 'jog' : 'walk'), SEASONS[roll(2) % SEASONS.length]);
  const l = p.look, rgb = (i: number): Rgb => [l[i * 4], l[i * 4 + 1], l[i * 4 + 2]], at = (i: number, j: number) => l[i * 4 + j];
  const has = (n: string) => p.parts.includes(n);
  const part = (prefix: string) => p.parts.find((x) => x.startsWith(prefix))?.slice(prefix.length) ?? '';
  const step = (k: Stepped, v: number) => Math.max(0, Math.min(COSTUME_RANGES[k] - 1, Math.round((v - STEPS[k].from) / STEPS[k].by)));
  const top = part('top_'), topStyle = TOP_OF[top] ?? (top as (typeof TOP_STYLES)[number]);
  const hair = part('hair_'), hat = part('hat_').replace('_big', ''), glasses = part('glasses_');
  const age = step('age', (at(22, 2) - 0.07) / 0.10 + 0.05);
  // checks and stripes; the crowd's flecked grey has no counterpart
  const kind = PATTERNED.includes(topStyle) ? at(22, 0) : 0, size = at(22, 1);
  const pattern = kind === 1 ? 1 + Math.max(0, Math.min(2, Math.round((size - 0.03) / 0.025))) : kind === 2 ? 4 + Math.max(0, Math.min(2, Math.round((size - 0.045) / 0.025))) : 0;
  const lips = at(23, 1);
  return normalizeCostume({
    skin: nearest(rgb(SLOT.skin), SKIN_TONES),
    hairColour: nearest(rgb(SLOT.hair), ALL_HAIR_COLOURS),
    hair: hair === 'pagh' ? style(HAIR_STYLES, 'bun') : hair ? style(HAIR_STYLES, hair as (typeof HAIR_STYLES)[number]) : has('hijab') ? 0 : style(HAIR_STYLES, 'bald'),
    top: style(TOP_STYLES, topStyle),
    topColour: nearest(rgb(SLOT.top), ALL_TOP_COLOURS.map((c) => c[0])),
    bottom: style(BOTTOM_STYLES, part('bottom_').replace('_', '-') as (typeof BOTTOM_STYLES)[number]),
    bottomColour: nearest(rgb(SLOT.bottom), ALL_BOTTOM_COLOURS),
    shoes: nearest(rgb(SLOT.shoes), ALL_SHOE_COLOURS),
    shoeStyle: style(SHOE_STYLES, has('shoes_boot') ? 'boots' : has('shoes_dress') ? 'dress shoes' : 'sneakers'),
    hat: style(HAT_STYLES, has('hijab') ? 'hijab' : has('hood') ? 'hood' : hat ? (hat as (typeof HAT_STYLES)[number]) : 'none'),
    hatColour: nearest(rgb(SLOT.hat), HAT_COLOURS.map((c) => c[0])),
    glasses: ['', 'round', 'square', 'shades'].indexOf(glasses),
    bag: has('backpack') ? 1 : has('tote') ? 2 : 0,
    bagColour: nearest(rgb(SLOT.bag), BAG_COLOURS),
    scarf: has('scarf') ? 1 + nearest(rgb(SLOT.scarf), SCARF_COLOURS) : 0,
    gloves: at(SLOT.hand, 0) !== at(SLOT.skin, 0) ? 1 + nearest(rgb(SLOT.hand), GLOVE_COLOURS) : 0,
    headphones: has('headphones') ? 1 : 0,
    lanyard: has('lanyard') ? 1 : 0,
    pattern,
    patternColour: nearest(rgb(27), PATTERN_COLOURS),
    fifty: hat === 'pagh' && Math.abs(at(SLOT.fifty, 0) - at(SLOT.hat, 0) * FIFTY_SHADE) + Math.abs(at(SLOT.fifty, 2) - at(SLOT.hat, 2) * FIFTY_SHADE) > 1e-4 ? 1 + nearest(rgb(SLOT.fifty), FIFTY_COLOURS) : 0,
    inner: nearest(rgb(SLOT.inner), INNER_COLOURS),
    height: Math.max(0, Math.min(COSTUME_RANGES.height - 1, Math.round((p.scale * 1.78 - 1.56) / 0.02))),
    build: step('build', at(20, 1)), curves: step('curves', at(20, 0)),
    face: 1, jaw: step('jaw', at(20, 2)), faceWidth: step('faceWidth', at(20, 3)),
    eyeColour: nearest(rgb(24), EYE_COLOURS), eyeSize: step('eyeSize', at(23, 3) + 0.012 * age), eyeSlant: step('eyeSlant', at(26, 2)),
    browWeight: step('browWeight', at(23, 0)), browHeight: step('browHeight', at(26, 3)), smile: step('smile', at(26, 1)),
    lips: lips ? 1 + 2 * nearest(rgb(25), LIP_COLOURS) + (lips > 0.6 ? 1 : 0) : 0,
    blush: step('blush', at(26, 0)), stubble: step('stubble', at(23, 2)), beard: has('beard') ? 1 : 0, age, lashes: step('lashes', at(24, 3)),
  });
}
