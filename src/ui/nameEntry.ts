/**
 * Optional player name on the loading / enter screen: one terminal prompt line (`> name  ________`) inside
 * #overlay .term-inner, just above #status, in the loader's VT323 phosphor style (CSS under the avatar section of
 * src/style.css). Stored in localStorage ('cmusim:name'), at most NAME_MAX characters, sanitized.
 *
 * Clicks and keys inside the field never reach the overlay (its click locks the pointer and enters the world);
 * Enter commits the name and enters, Escape just leaves the field.
 *
 * A second line, `> look  [ wardrobe ]`, opens the wardrobe (src/ui/wardrobe.ts, its own chunk): the costume chosen
 * there is stored and worn as soon as the world starts (I opens it again in the world).
 *
 *   const nameEntry = installNameEntry();           // at boot, while the loader shows
 *   nameEntry.get()                                 // '' when the player gave none
 *   nameEntry.onChange((name) => me.setName(name))  // committed on blur / Enter
 */
import nameList from '../../data/name_filter.json';
import { makeNameFilter } from '../net/nameFilter';

export const NAME_MAX = 20;
const KEY = 'cmusim:name';
/** the server's display-name filter (src/net/nameFilter.ts): a blocked name is not kept, and the hint says why */
export const nameBlocked = makeNameFilter(nameList);
const HINT = 'optional | shown above your head';

/** Trim, drop control / format / bidi characters and markup brackets, collapse spaces, cap at NAME_MAX. */
export function sanitizeName(raw: string): string {
  let s = String(raw ?? '').normalize('NFKC');
  s = s.replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}<>`"\\]/gu, '');
  s = s.replace(/\s+/g, ' ').trim();
  return Array.from(s).slice(0, NAME_MAX).join('').trim();
}

export function loadName(): string {
  try {
    const n = sanitizeName(localStorage.getItem(KEY) ?? '');
    return nameBlocked(n) ? '' : n;
  } catch { return ''; }
}

export function saveName(name: string) {
  try {
    if (name) localStorage.setItem(KEY, name);
    else localStorage.removeItem(KEY);
  } catch { /* storage blocked: the name lasts this session */ }
}

export interface NameEntry {
  get(): string;
  onChange(cb: (name: string) => void): () => void;
  /** the input element (hidden when the overlay pauses mid-session only if the caller wants) */
  readonly input: HTMLInputElement;
  dispose(): void;
}

export function installNameEntry(opts: { container?: HTMLElement | null; before?: HTMLElement | null } = {}): NameEntry {
  const container = opts.container ?? document.querySelector<HTMLElement>('#overlay .term-inner') ?? document.body;
  const before = opts.before === undefined ? document.getElementById('status') : opts.before;
  let name = loadName();
  const subs = new Set<(n: string) => void>();

  const row = document.createElement('label');
  row.className = 'av-name';
  const prompt = document.createElement('span');
  prompt.className = 'av-name-prompt';
  prompt.textContent = '> name';
  const input = document.createElement('input');
  input.type = 'text';
  input.maxLength = NAME_MAX * 2; // sanitize trims; surrogate pairs count double here
  input.autocomplete = 'off';
  input.spellcheck = false;
  input.placeholder = 'anonymous scottie';
  input.value = name;
  input.setAttribute('aria-label', 'Your name (optional, shown above your character)');
  const hint = document.createElement('span');
  hint.className = 'av-name-hint';
  hint.textContent = HINT;
  const refuse = (bad: boolean) => {
    hint.textContent = bad ? 'not allowed here | pick another name' : HINT;
    hint.classList.toggle('bad', bad);
  };
  row.append(prompt, input, hint);
  if (before && before.parentElement === container) container.insertBefore(row, before);
  else container.appendChild(row);

  const lookRow = document.createElement('div');
  lookRow.className = 'av-name av-look';
  lookRow.innerHTML = '<span class="av-name-prompt">&gt; look</span><button type="button" class="av-look-btn">[ wardrobe ]</button>' +
    '<span class="av-name-hint">hair, skin, clothes | I in the world</span>';
  row.after(lookRow);
  const lookBtn = lookRow.querySelector('button')!;
  lookBtn.addEventListener('click', () => {
    lookBtn.blur();
    void import('./wardrobe').then((m) => m.openWardrobe({ name: () => name, inWorld: false }));
  });

  const commit = () => {
    let n = sanitizeName(input.value);
    // the server would refuse it (others would see "Guest N"): keep the previous name and say so
    if (n && nameBlocked(n)) { n = name; refuse(true); } else refuse(false);
    input.value = n;
    if (n === name) return;
    name = n;
    saveName(n);
    for (const cb of subs) cb(n);
  };
  const stop = (e: Event) => e.stopPropagation();
  for (const t of ['click', 'mousedown', 'mouseup', 'pointerdown', 'pointerup', 'dblclick', 'wheel'] as const) {
    row.addEventListener(t, stop);
    lookRow.addEventListener(t, stop);
  }
  input.addEventListener('keydown', (e) => {
    e.stopPropagation(); // WASD / F / T / B / V typed here must not reach the game
    if (e.key === 'Enter') {
      commit();
      input.blur();
      // enter the world like a click on the overlay would
      row.closest('#overlay')?.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    } else if (e.key === 'Escape') {
      input.value = name;
      input.blur();
    }
  });
  input.addEventListener('keyup', stop);
  input.addEventListener('input', () => {
    const n = sanitizeName(input.value);
    if (Array.from(input.value).length > NAME_MAX) input.value = n;
    refuse(!!n && nameBlocked(n));
  });
  input.addEventListener('blur', commit);
  input.addEventListener('change', commit);

  return {
    input,
    get: () => name,
    onChange(cb) { subs.add(cb); return () => subs.delete(cb); },
    dispose() { subs.clear(); row.remove(); lookRow.remove(); },
  };
}
