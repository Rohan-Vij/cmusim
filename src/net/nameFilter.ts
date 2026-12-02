/**
 * Display-name filter, shared by the server (authoritative: server/src/server.ts hands it to the World) and the
 * loader's name prompt (src/ui/nameEntry.ts: a hint before the name is sent). The word list is data:
 * data/name_filter.json ({ substring, word, allow }); this file has no imports, so Node loads it directly.
 *
 * Matching runs on a folded copy of the name: lowercase, accents stripped, common Cyrillic look-alikes mapped to
 * Latin, leetspeak mapped to letters (0→o, 1→i or l, 3→e, 4/@→a, 5/$→s, 7/+→t, 8→b, 9/6→g, 2→z, !/|→i or l), and
 * everything that isn't a letter treated as a separator. Each list entry may repeat any of its letters
 * ("fuuuck" matches "fuck").
 *   substring  entries match anywhere in the name with separators removed ("f.u-c k" too): the strong terms
 *   word       entries must be a whole token, or the whole name with separators removed: short words that hide
 *              inside innocent ones ("ass" in "class")
 *   allow      folded words cut out before matching (place names and surnames that contain a substring entry)
 */

export interface NameFilterList {
  substring?: string[];
  word?: string[];
  allow?: string[];
}

const LEET: Record<string, string> = {
  '0': 'o', '3': 'e', '4': 'a', '@': 'a', '5': 's', '$': 's', '7': 't', '+': 't', '8': 'b', '9': 'g', '6': 'g', '2': 'z',
};
// Cyrillic and Greek letters that render like Latin ones
const HOMOGLYPH: Record<string, string> = {
  'а': 'a', 'в': 'b', 'е': 'e', 'ё': 'e', 'к': 'k', 'м': 'm', 'н': 'h', 'о': 'o', 'р': 'p', 'с': 'c', 'т': 't', 'у': 'y',
  'х': 'x', 'і': 'i', 'ї': 'i', 'ј': 'j', 'ѕ': 's', 'ԁ': 'd', 'ɡ': 'g', 'α': 'a', 'ε': 'e', 'ι': 'i', 'κ': 'k', 'ο': 'o',
  'ρ': 'p', 'τ': 't', 'υ': 'u', 'ν': 'v', 'χ': 'x',
};

/** the name as lowercase letters and single spaces; `one` is what 1 ! | stand for ('i' or 'l') */
function fold(name: string, one: 'i' | 'l'): string {
  let s = name.normalize('NFKD').toLowerCase().replace(/\p{M}+/gu, '');
  let out = '';
  for (const ch of s) {
    const c = HOMOGLYPH[ch] ?? LEET[ch] ?? (ch === '1' || ch === '!' || ch === '|' ? one : ch);
    out += c >= 'a' && c <= 'z' && c.length === 1 ? c : ' ';
  }
  s = out.replace(/ +/g, ' ').trim();
  return s;
}

const letters = (w: string) => w.toLowerCase().replace(/[^a-z]/g, '');
/** "ass" → "a+s+s+": every letter may repeat */
const stretch = (w: string) => Array.from(letters(w)).map((c) => `${c}+`).join('');

/** Build the filter; the returned function says whether a name is blocked. */
export function makeNameFilter(list: NameFilterList): (name: string) => boolean {
  const sub = (list.substring ?? []).map(stretch).filter(Boolean);
  const word = (list.word ?? []).map(stretch).filter(Boolean);
  const allow = (list.allow ?? []).map(letters).filter(Boolean).sort((a, b) => b.length - a.length);
  const subRe = sub.length ? new RegExp(sub.join('|')) : null;
  const wordRe = word.length ? new RegExp(`^(?:${word.join('|')})$`) : null;
  const cut = (s: string) => { for (const a of allow) s = s.split(a).join(' '); return s; };
  const test = (folded: string) => {
    const tokens = cut(folded).split(' ').filter(Boolean);
    const joined = tokens.join('');
    if (subRe && subRe.test(joined)) return true;
    if (wordRe && (wordRe.test(joined) || tokens.some((t) => wordRe.test(t)))) return true;
    return false;
  };
  return (name: string) => {
    if (typeof name !== 'string' || !name) return false;
    return test(fold(name, 'i')) || test(fold(name, 'l'));
  };
}
