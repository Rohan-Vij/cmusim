import { BOTTOM_COLOURS, HAIR_COLOURS, SHOE_COLOURS, SKIN_ORDER, SKIN_TONES, TOP_COLOURS } from '../../avatar/costume';
import { ACTIVITIES, type Activity } from '../types';

/**
 * Who somebody is: a 32-bit seed (PeopleState.look) plus the weather → body, face, clothes, things carried and manner of
 * moving. Pure and stable: the same seed in the same weather is the same person on every machine. The renderer calls it
 * once per person (and again when the weather turns or the activity needs a prop) and hands the numbers to the shaders
 * (src/npc/people/shaders.ts reads LOOK_W texels: colours per slot 0..19, then the parameters).
 */
export interface Climate { /** °C */ temp: number; rain: boolean; snow: boolean; /** bright enough for shades */ sunny: boolean }
export type Carry = 'none' | 'cup' | 'books' | 'strap' | 'pockets' | 'phone' | 'call';
export interface Person {
  /** level 0 / 1 parts, most important first (the last ones are dropped if a block of triangles is full) */
  parts: string[];
  /** level 2 and 3 pieces ('base', 'hair', …: parts l2_*, l3_*) */
  far: string[];
  /** LOOK_W * 4 floats */
  look: Float32Array;
  scale: number; leg: number;
  gait: string; tempo: number; idles: string[]; carry: Carry;
  wheelchair: boolean; cane: boolean; waves: boolean;
  dog: number; // 0 none, else the breed 1..3 (only while walking a dog)
}

export const SLOT = { fixed: 0, skin: 1, hair: 2, top: 3, accent: 4, bottom: 5, shoes: 6, hat: 7, hand: 8, inner: 9, bag: 10, scarf: 11, prop: 12, dogA: 13, dogB: 14, sleeve: 17, shin: 18, farHair: 19 } as const;
const W = 28;

/** linear rgb of an sRGB hex */
export function linear(hex: string, k = 1): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  const f = (v: number) => { const c = v / 255; return (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4) * k; };
  return [f((n >> 16) & 255), f((n >> 8) & 255), f(n & 255)];
}

/** independent uniform numbers per named draw, so adding a draw never reshuffles the others */
export function dice(seed: number) {
  return (key: string): number => {
    let h = (seed ^ 0x9e3779b9) >>> 0;
    for (let i = 0; i < key.length; i++) h = Math.imul(h ^ key.charCodeAt(i), 0x01000193) >>> 0;
    h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16;
    return (h >>> 0) / 4294967296;
  };
}

const COATS = ['#2b2d33', '#8a6b4a', '#3a3f4a', '#6d6a62', '#1f2a3c', '#5a2530', '#b79b74', '#454b3c'];
const PUFFERS = ['#1d1e22', '#23324d', '#7a1f2b', '#4a5a3a', '#c98a2b', '#3e6f8a', '#8a8f98', '#e2dfd6', '#5b3a6e'];
const RAIN = ['#e0b02c', '#2f5d7c', '#4d6b46', '#b03a3a', '#26282d', '#8fa7b8'];
const SUITS = ['#23262d', '#2c3447', '#4c4f57', '#5a4a3c', '#3a3a3a'];
const SHIRTS = ['#eef0f2', '#cfdcec', '#f3e6e0', '#dfe8dc', '#b9c9de', '#f0ead8'];
const SPORT = ['#e8483c', '#2d7fd1', '#1f2023', '#c9e23b', '#f08a24', '#7f55c7', '#29a38a', '#e9e9ec'];
const BAGS = ['#22242a', '#2d3f5e', '#6b2731', '#4c5a41', '#8b8f96', '#a87c4f', '#2f6f73', '#c65a3a'];
const TOTES = ['#e6dcc4', '#d9d4c8', '#2a2c30', '#7e8a6a', '#b5654a'];
const LEATHER = ['#4a3022', '#1f1c1b', '#6e4a30', '#2d2320'];
const IRIS = ['#4a2f1c', '#3a2416', '#5b3b22', '#6b5a34', '#4c6a4f', '#4f6f8c', '#6f8796'];
const LIPSTICK = ['#a8323c', '#8c2f45', '#c0565c', '#7a2a30'];
const UMBRELLAS = ['#1f2126', '#24385c', '#7a2230', '#2f5b3d', '#d0a63a', '#8ea6bd', '#c8553d'];
const CUPS = ['#8a5a3a', '#c43a32', '#2f6b4f', '#e8e2d4'];
const COVERS = ['#2d5a88', '#8a2f3a', '#3d6b4a', '#c08a3a', '#4a4550'];
const CHAIRS = ['#25282e', '#2f5fb4', '#9a2c34', '#8d9096'];
const DOGS: readonly (readonly [string, string])[] = [['#b98a4e', '#e6cfa2'], ['#2a2420', '#8a5a34'], ['#6e4527', '#8b6040'], ['#e9e2d3', '#cdbd9e'], ['#1d1c1d', '#1d1c1d'], ['#8c8378', '#efece4'], ['#a5552b', '#f1ebdf']];

const actName = (a: number): Activity => ACTIVITIES[a] ?? 'stand';

export function person(seed: number, activity: number, cl: Climate): Person {
  const d = dice(seed);
  const pick = <T>(key: string, a: readonly T[]): T => a[Math.min(a.length - 1, Math.floor(d(key) * a.length))];
  const act = actName(activity);
  const look = new Float32Array(W * 4);
  const set = (slot: number, c: readonly number[]) => { look[slot * 4] = c[0]; look[slot * 4 + 1] = c[1]; look[slot * 4 + 2] = c[2]; };
  const row = (i: number, x: number, y: number, z: number, w: number) => { look[i * 4] = x; look[i * 4 + 1] = y; look[i * 4 + 2] = z; look[i * 4 + 3] = w; };

  // ---- who
  const jogging = act === 'jog';
  const u = d('role');
  const role = u < 0.66 ? 'student' : u < 0.76 ? 'grad' : u < 0.86 ? 'prof' : u < 0.97 ? 'neighbour' : 'lab';
  const age = role === 'student' ? 18 + 5 * d('age') : role === 'grad' || role === 'lab' ? 23 + 10 * d('age') : role === 'prof' ? 34 + 34 * d('age') : 22 + 56 * d('age') ** 0.8;
  const old = Math.max(0, Math.min(1, (age - 58) / 18));
  const fem = d('fem') < 0.5;
  const soft = fem ? 0.75 + 0.45 * d('soft') : -0.20 + 0.45 * d('soft') ** 2;
  const heavy = Math.min(1.25, 0.95 * d('heavy') ** 2.2 + 0.25 * Math.max(0, (age - 30) / 40));
  const height = (fem ? 1.645 : 1.770) + (d('h1') + d('h2') + d('h3') - 1.5) * 0.145 - 0.05 * old;
  const active = act !== 'jog' && act !== 'dogwalk' && act !== 'throw' && act !== 'catch';
  const seatedish = act === 'sitGround' || act === 'lie';
  const wheelchair = active && !seatedish && d('chair') < 0.012;
  const cane = active && !wheelchair && !seatedish && age > 62 && d('cane') < 0.45;
  const scale = wheelchair ? 1 : height / 1.78;

  // ---- skin, hair, face
  const tone = Math.min(SKIN_ORDER.length - 1, Math.floor(d('skin') * SKIN_ORDER.length));
  const skinHex = SKIN_TONES[SKIN_ORDER[tone]];
  const k = 0.94 + 0.12 * d('tone');
  const skin = linear(skinHex, k);
  const hc = d('hairc');
  let hairHex: string = HAIR_COLOURS[tone >= 5 ? (hc < 0.8 ? 1 : 0) : tone >= 3 ? (hc < 0.45 ? 1 : hc < 0.85 ? 0 : 2) : hc < 0.2 ? 1 : hc < 0.45 ? 0 : hc < 0.7 ? 2 : hc < 0.86 ? 3 : hc < 0.94 ? 4 : 6];
  if (role === 'student' && d('dye') < 0.05) hairHex = pick('dyec', HAIR_COLOURS.slice(8));
  const grey = Math.max(0, Math.min(1, (age - 42 + 14 * (d('grey') - 0.5)) / 24));
  const hair = linear(hairHex).map((c, i) => c * (1 - grey) + linear(d('silver') < 0.5 ? '#c9c6c0' : '#8d8b88')[i] * grey);

  // ---- head: covering, hat, hair
  const cover = d('cover');
  const covering = fem ? (cover < 0.055 ? 'hijab' : null) : cover < 0.030 ? 'hat_pagh' : cover < 0.040 ? 'hat_dumalla' : null;
  let style: string;
  const hs = d('hair');
  if (fem) style = old > 0.3 ? (hs < 0.55 ? 'hair_bob' : hs < 0.8 ? 'hair_side' : 'hair_bun') : hs < 0.30 ? 'hair_long' : hs < 0.50 ? 'hair_ponytail' : hs < 0.65 ? 'hair_bob' : hs < 0.77 ? 'hair_bun' : hs < 0.90 ? 'hair_curly' : tone >= 4 ? 'hair_locs' : 'hair_long';
  else {
    style = hs < 0.32 ? 'hair_short' : hs < 0.62 ? 'hair_side' : hs < 0.76 ? 'hair_buzz' : hs < 0.88 ? 'hair_curly' : hs < 0.94 ? (tone >= 4 ? 'hair_locs' : 'hair_bob') : 'hair_buzz';
    if (age > 38 && d('bald') < Math.min(0.6, (age - 34) / 50)) style = d('bald2') < 0.35 ? 'none' : 'hair_ring';
  }
  if (jogging && (style === 'hair_long' || style === 'hair_bob')) style = 'hair_ponytail';
  const cold = cl.temp < 6, cool = cl.temp < 14, hot = cl.temp > 23;
  let hat: string | null = covering;
  if (!hat && !wheelchair && cold && d('beanie') < (cl.temp < 0 ? 0.55 : 0.35)) hat = 'hat_beanie';
  else if (!hat && !cold && d('cap') < (jogging ? 0.25 : 0.10)) hat = 'hat_cap';
  const big = style === 'hair_curly' || style === 'hair_bun' || style === 'hair_locs';
  if (hat === 'hat_cap' && big) hat = null;
  if (hat === 'hat_beanie' && big) hat = 'hat_beanie_big';
  const beardy = !fem && age > 19 && d('beard') < (covering ? 0.75 : 0.16);
  const stubble = fem || beardy ? 0 : d('stubble') < 0.55 ? 0 : 0.18 + 0.4 * d('stubble2');

  // ---- clothes
  const parts: string[] = ['head', 'hands'];
  let top = 'top_tee', topC: string = pick('topc', TOP_COLOURS)[0], accent: string = pick('topc', TOP_COLOURS)[1];
  let bottom = 'bottom_jeans', bottomC: string = pick('denim', BOTTOM_COLOURS.slice(0, 4));
  let shoes = 'shoes_sneaker', shoeC: string = pick('shoec', SHOE_COLOURS);
  let inner = pick('shirt', SHIRTS), pattern = 0, patS = 0.05, patC: string = '#ecebe6';
  let hood = false, coatish = false;
  const t = d('top'), b = d('bottom');
  const wantCoat = cold ? 0.94 : cool ? 0.45 : 0;
  if (jogging) {
    top = cool ? 'top_sweater' : d('tank') < 0.5 ? 'top_tank' : 'top_tee';
    topC = pick('sport', SPORT);
    bottom = cold || (fem && d('tights') < 0.6) ? 'bottom_leggings' : 'bottom_shorts';
    bottomC = pick('sportb', ['#1f2023', '#26324a', '#3a3d44', '#1f2023']);
    shoeC = pick('sports', SPORT);
  } else if (role === 'lab') {
    top = 'top_labcoat'; topC = '#eceef0'; coatish = true;
    bottom = 'bottom_chinos'; bottomC = pick('chino', ['#2a2d34', '#b9a27a', '#4b5563']);
    inner = pick('labin', ['#7fa3c7', '#c7d6c0', '#8c3b45', '#3d4a63']);
  } else if (cl.rain && !cold && d('raincoat') < 0.55) {
    top = 'top_raincoat'; topC = pick('rainc', RAIN); coatish = true; hood = !covering;
  } else if (d('coat') < wantCoat) {
    const puffer = d('puffer') < (cl.temp < 2 ? 0.6 : 0.4) && role !== 'prof';
    top = puffer ? 'top_puffer' : cold ? 'top_coat' : d('jacket') < 0.6 ? 'top_jacket' : 'top_coat';
    topC = pick('coatc', puffer ? PUFFERS : COATS); coatish = true;
    if (top === 'top_jacket') { coatish = false; topC = pick('coatj', ['#22314f', '#1f1f23', '#5f6332', '#6b1a2a', '#8a6b4a']); accent = '#2a2a2e'; }
    inner = pick('under', ['#c41230', '#ecebe6', '#22314f', '#5d6440', '#8a8f98', '#d8c7a8']);
    hood = !covering && !hat && (cl.rain || cl.snow) && d('hood') < 0.5;
  } else if (role === 'prof' && d('suit') < 0.45) {
    top = 'top_blazer'; topC = pick('suitc', SUITS); accent = pick('tie', ['#7a2230', '#24385c', '#3d5a45', '#5a4a6e']); coatish = true;
    bottom = 'bottom_chinos'; bottomC = d('match') < 0.6 ? topC : pick('chino2', ['#8d8574', '#3a3d44', '#b9a27a']);
    shoes = 'shoes_dress'; shoeC = pick('leather', LEATHER);
  } else if (hot) {
    top = t < 0.62 ? 'top_tee' : t < 0.80 ? 'top_shirt' : 'top_tank';
  } else {
    top = role === 'prof' ? (t < 0.6 ? 'top_shirt' : 'top_sweater') : t < 0.16 ? 'top_hoodie' : t < 0.38 ? 'top_hoodie_plain' : t < 0.52 ? 'top_crewneck' : t < 0.66 ? 'top_sweater' : t < 0.76 ? 'top_shirt' : t < 0.84 ? 'top_jacket' : 'top_tee';
    if (cool && (top === 'top_tee' || top === 'top_shirt')) top = 'top_sweater';
    hood = top.startsWith('top_hoodie') && !covering && !hat && cl.rain && d('hood') < 0.7;
  }
  if (top === 'top_hoodie') { const c = pick('cmu', [TOP_COLOURS[0], TOP_COLOURS[0], TOP_COLOURS[1], TOP_COLOURS[2]]); topC = c[0]; accent = c[1]; }
  if (top === 'top_shirt' && !coatish) {
    if (d('shirtp') < 0.45) { pattern = 2; patS = 0.045 + 0.05 * d('shirts'); patC = pick('shirtc', ['#ecebe6', '#22314f', '#1f1f23', '#c9a86a']); }
    else topC = pick('shirtp2', SHIRTS);
  } else if ((top === 'top_tee' || top === 'top_sweater') && !jogging) {
    const q = d('pattern');
    if (q < 0.20) { pattern = 1; patS = 0.03 + 0.05 * d('stripe'); patC = pick('stripec', ['#ecebe6', '#22314f', '#1f1f23', '#c41230', '#d9a52b']); }
  }
  if (!pattern && (top.startsWith('top_hoodie') || top === 'top_crewneck' || top === 'top_sweater') && topC === '#9b9ca1') { pattern = 3; patC = '#75767c'; }
  if (!jogging && bottom === 'bottom_jeans') {
    if (hot && b < 0.55) { bottom = fem && b < 0.22 ? 'bottom_skirt' : 'bottom_shorts'; bottomC = pick('shortc', BOTTOM_COLOURS); }
    else if (fem && !cold && b < 0.20) { bottom = b < 0.10 ? 'bottom_long_skirt' : 'bottom_skirt'; bottomC = pick('skirtc', BOTTOM_COLOURS); }
    else if (fem && b < 0.42 && role !== 'prof') { bottom = 'bottom_leggings'; bottomC = pick('legc', ['#1f2023', '#26324a', '#3a3d44']); }
    else if (b > 0.80 && role === 'student') { bottom = 'bottom_joggers'; bottomC = pick('jogc', ['#3a3d44', '#8d9096', '#1f2023', '#26324a']); }
    else if (b > 0.55 || role === 'prof') { bottom = 'bottom_chinos'; bottomC = pick('chinoc', BOTTOM_COLOURS.slice(3)); }
    if (covering === 'hijab' && (bottom === 'bottom_shorts' || bottom === 'bottom_skirt')) bottom = 'bottom_long_skirt';
  }
  if (covering === 'hijab' && (top === 'top_tee' || top === 'top_tank' || top === 'top_shirt')) { top = 'top_sweater'; }
  if (!jogging && shoes === 'shoes_sneaker') {
    if ((cold || cl.snow || cl.rain) && d('boots') < 0.55) { shoes = 'shoes_boot'; shoeC = pick('bootc', LEATHER); }
    else if ((role === 'prof' || role === 'neighbour') && d('dress') < 0.45) { shoes = 'shoes_dress'; shoeC = pick('leather', LEATHER); }
  }
  parts.push(top, bottom, shoes);

  // hair last decides around the hat, hood or covering
  let farHair: readonly number[] = hair, longHair = false;
  if (covering === 'hijab') { parts.push('hijab'); }
  else if (covering) { parts.push('hair_pagh', covering); }
  else {
    if (hood) { parts.push('hood'); if (style !== 'none' && !big) parts.push(style === 'hair_long' || style === 'hair_bob' || style === 'hair_ponytail' ? 'hair_buzz' : style === 'hair_side' ? 'hair_short' : style); }
    else {
      if (style !== 'none') parts.push(style);
      if (hat) parts.push(hat);
      longHair = style === 'hair_long' || style === 'hair_locs';
    }
  }
  if (beardy) parts.push('beard');
  const hatC = covering ? pick('hatc', ['#22314f', '#1f1f23', '#6b1a2a', '#2f5b3d', '#c9b79a', '#a690c9', '#2a8a8a', '#e7a3b6', '#ecebe6', '#f29a1f']) : pick('hatc2', TOP_COLOURS)[0];
  if (hood) farHair = linear(topC); else if (hat || covering) farHair = linear(hatC); else if (style === 'none') farHair = skin;

  // ---- worn and carried
  const g = d('glasses');
  if (cl.sunny && !cold && d('shades') < 0.16) parts.push('glasses_shades');
  else if (g < 0.26 + 0.3 * old) parts.push(g < 0.13 ? 'glasses_round' : 'glasses_square');
  const scarf = cold && !jogging && covering !== 'hijab' && !hood && d('scarf') < 0.5;
  if (scarf) parts.push('scarf');
  const gloves = cl.temp < 2 && d('gloves') < 0.55;
  const bagU = d('bag');
  const sitting = act === 'sitGround' || act === 'lie';
  let pack = false, tote = false;
  if (!jogging && act !== 'throw' && act !== 'catch' && !sitting && !wheelchair) {
    pack = bagU < (role === 'student' ? 0.62 : role === 'grad' ? 0.55 : 0.12) && act !== 'sit' && act !== 'sitLaptop' && act !== 'eat';
    tote = !pack && act !== 'sit' && act !== 'sitLaptop' && act !== 'eat' && act !== 'dogwalk' && bagU > (fem ? 0.80 : 0.94);
  }
  if (pack) parts.push('backpack');
  if (tote) parts.push('tote');
  if (!hat && !covering && !hood && !big && d('phones') < (jogging ? 0.25 : role === 'student' ? 0.13 : 0.03)) parts.push('headphones');
  if ((role === 'grad' || role === 'lab' || role === 'prof') && !coatish && d('badge') < 0.4) parts.push('lanyard');

  let carry: Carry = 'none', propC = '#888888';
  const cu = d('carry');
  if (!wheelchair && !cane && (act === 'walk' || act === 'stand' || act === 'talk')) {
    if (cu < 0.13) carry = 'cup';
    else if (cu < 0.20) carry = 'books';
    else if (cu < 0.34 && pack) carry = 'strap';
    else if (cu < 0.50 && !tote) carry = 'pockets';
    else if (cu < 0.58 && act === 'walk') carry = 'phone';
    else if (cu < 0.61 && act !== 'talk') carry = 'call';
    if (carry === 'pockets' && act === 'talk') carry = 'none';
  }
  if (carry === 'cup') { parts.push('cup'); propC = pick('cupc', CUPS); }
  if (carry === 'books') { parts.push('book'); propC = pick('coverc', COVERS); }
  if (carry === 'phone' || carry === 'call' || act === 'phone' || act === 'photo') parts.push('phone');
  let umbrella = false, dog = 0;
  if (act === 'umbrella' && !wheelchair) { parts.push('umbrella'); propC = pick('umbc', UMBRELLAS); umbrella = true; }
  if (act === 'sitLaptop') parts.push('laptop');
  if (act === 'eat') parts.push('sandwich');
  if (act === 'lie' && d('prone') < 0.45) { parts.push('book_open'); propC = pick('coverc', COVERS); }
  if (act === 'throw' || act === 'catch') { parts.push('disc'); propC = pick('discc', ['#f2f1ec', '#e8483c', '#2d7fd1', '#f0c92f']); }
  if (cane) { parts.push('cane'); propC = '#5a3a24'; }
  if (wheelchair) { parts.push('wheelchair'); propC = pick('chairc', CHAIRS); }
  if (act === 'dogwalk') { dog = 1 + Math.floor(d('breed') * 3); parts.push('leash'); }

  // ---- colours
  set(SLOT.skin, skin); set(SLOT.hair, hair);
  set(SLOT.top, linear(topC, 0.9 + 0.2 * d('fade'))); set(SLOT.accent, linear(accent));
  set(SLOT.bottom, linear(bottomC, 0.85 + 0.3 * d('wash'))); set(SLOT.shoes, linear(shoeC)); set(SLOT.hat, linear(hatC));
  set(SLOT.hand, gloves ? linear(pick('glovec', ['#1f2023', '#3a3f4a', '#6b2731', '#5a4a3c'])) : skin);
  set(SLOT.inner, linear(inner)); set(SLOT.bag, linear(pack || !tote ? pick('bagc', BAGS) : pick('totec', TOTES)));
  set(SLOT.scarf, linear(pick('scarfc', ['#a63a3a', '#3d5a45', '#c9b79a', '#2f4f7f', '#8a8f98', '#d9a52b', '#5b3a6e'])));
  set(SLOT.prop, linear(propC));
  const bareArms = top === 'top_tee' || top === 'top_shirt' || top === 'top_tank';
  const bareLegs = bottom === 'bottom_shorts' || bottom === 'bottom_skirt';
  set(SLOT.sleeve, bareArms ? skin : linear(topC)); set(SLOT.shin, bareLegs ? skin : linear(bottomC)); set(SLOT.farHair, farHair);
  if (act === 'dogwalk') { const c = pick('dogc', DOGS); set(SLOT.dogA, linear(c[0])); set(SLOT.dogB, linear(c[1])); }

  // ---- shape, face
  const faceA = fem ? 0.55 + 0.65 * d('faceA') : -0.45 + 0.8 * d('faceA'), faceB = -0.35 + 1.05 * d('faceB') + 0.5 * heavy;
  const leg = 0.965 + 0.07 * d('legs');
  row(20, soft, heavy, faceA, faceB);
  row(21, scale, leg, 0.97 + 0.06 * d('arms'), (1.02 + (1.78 - height) * 0.35 + 0.05 * (d('headsize') - 0.5)) / 1);
  row(22, pattern, patS, 0.02 + 0.05 * d('posture') + 0.10 * old, 0.02 + 0.10 * heavy + (coatish ? 0.05 : 0) + (top === 'top_puffer' ? 0.05 : 0));
  row(23, (fem ? 0.75 : 1.15) + 0.5 * (d('brow') - 0.3), fem && !jogging && d('lips') < 0.35 ? 0.35 + 0.45 * d('lips2') : 0, stubble, (fem ? 1.04 : 0.95) + 0.12 * (d('eyes') - 0.5) - 0.06 * old);
  const ir = linear(tone >= 4 ? pick('iris', IRIS.slice(0, 2)) : tone >= 2 ? pick('iris', IRIS.slice(0, 4)) : pick('iris', IRIS));
  row(24, ir[0], ir[1], ir[2], fem ? 0.6 + 0.4 * d('lash') : 0.1);
  row(25, ...linear(pick('lipc', LIPSTICK)), 0);
  row(26, 0.25 + 0.6 * d('blush'), -0.3 + 1.3 * d('smile'), -0.05 + 0.22 * d('slant'), 0.0016 * (d('browh') - 0.5));
  row(27, ...linear(patC), 0);

  // ---- how they move
  const gw = d('gait');
  const gait = cane ? 'walk_cane' : old > 0.65 ? 'walk_stoop' : fem ? (gw < 0.45 ? 'walk_sway' : gw < 0.80 ? 'walk' : 'walk_brisk') : gw < 0.35 ? 'walk_easy' : gw < 0.80 ? 'walk' : 'walk_brisk';
  const iu = d('idle');
  const idles = iu < 0.25 ? ['idle_a', 'idle_fold'] : iu < 0.5 ? ['idle_a', 'idle_b'] : iu < 0.75 ? ['idle_pockets', 'idle_a'] : ['idle_a', 'idle_fold', 'idle_b'];
  // ---- far away
  const far = ['base'];
  if (style !== 'none' || hat || covering || hood) far.push('hair');
  if (longHair) far.push('hair_long');
  if (bottom === 'bottom_skirt' || bottom === 'bottom_long_skirt') far.push('skirt');
  if (coatish && top !== 'top_puffer' && top !== 'top_blazer') far.push('coat');
  if (pack) far.push('pack');
  if (umbrella) far.push('umbrella');
  if (wheelchair) far.push('chair');
  return { parts, far, look, scale, leg, gait, tempo: 0.9 + 0.2 * d('tempo'), idles, carry, wheelchair, cane, waves: d('wave') < 0.3, dog };
}

/** the dog of somebody walking one: its size, and the owner's dog colours in a look row of its own */
export function dogLook(owner: Person, seed: number): { parts: string[]; far: string[]; look: Float32Array; scale: number } {
  const d = dice(seed ^ 0x5bd1e995);
  const look = new Float32Array(owner.look);
  const scale = [1.05, 0.95, 0.58][owner.dog - 1] * (0.92 + 0.16 * d('dogsize'));
  look[21 * 4] = scale;
  return { parts: [['dog_a', 'dog_b', 'dog_c'][owner.dog - 1]], far: ['dog'], look, scale };
}

/** the weather the clothes follow, from the shared environment (src/env.ts) */
export function climateOf(e: { temperatureC: number | null; precipitation: string; precipIntensity: number; snowCover: number; cloudCover: number; night: number; time: Date }): Climate {
  // without a reported temperature: Pittsburgh's monthly mean by day
  const month = [1, 3, 8, 15, 21, 26, 28, 27, 23, 16, 9, 4][e.time.getMonth()] - 4 * e.night;
  const snow = e.precipitation === 'snow' || e.snowCover > 0.3;
  let temp = e.temperatureC ?? month;
  if (snow) temp = Math.min(temp, -1);
  return { temp, rain: e.precipitation === 'rain' && e.precipIntensity > 0.05, snow, sunny: e.cloudCover < 0.6 && e.night < 0.2 };
}
/** people change clothes when this changes, not with every degree */
export const climateKey = (c: Climate) => `${c.temp < 2 ? 0 : c.temp < 6 ? 1 : c.temp < 14 ? 2 : c.temp <= 23 ? 3 : 4}${c.rain ? 'r' : ''}${c.snow ? 's' : ''}`;
