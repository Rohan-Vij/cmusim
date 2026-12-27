/**
 * The wardrobe (character customization): own chunk, opened with I in the world (src/app/social.ts), from the
 * loading screen's "look" line (src/ui/nameEntry.ts) and the touch menu (WARDROBE).
 *
 * Left: a live turntable of your avatar in a small renderer of its own (its own canvas and GL context, a plain
 * material and studio lights, so it works on the loading screen too; drag to turn it, BODY / FACE to frame it).
 * Right: categories (body, face, hair, top, bottoms, shoes, extras) of style chips, colour swatches and sliders; the kilt's
 * colours are tartans; what a choice hides (a hat the headphones, say) is said beside it. Every change applies at once: the preview, localStorage (src/avatar/costume.ts saveCostume) and a
 * COSTUME_EVENT, which social.ts turns into the local avatar's look and (throttled) the multiplayer costume.
 * RANDOM dresses you as somebody the crowd could have made (src/avatar/random.ts); UNDO (or Ctrl+Z) takes back the last
 * changes, a RANDOM or a RESET too; RESET forgets the choice and goes back to the look your name gives you.
 *
 * While it is open the game gets no keys (a capture listener on window swallows keydown; keyup still passes so a
 * held key is released) and no mouse (the backdrop and panel stop the events); I or Esc or the X close it. In the
 * world it registers with src/ui/panels.ts and releases the pointer, which the closing key or click takes back.
 */
import * as THREE from 'three';
import { createAvatar, preloadAvatar, type Avatar } from '../avatar/avatar';
import {
  ALL_BOTTOM_COLOURS, ALL_HAIR_COLOURS, ALL_SHOE_COLOURS, ALL_TOP_COLOURS, BAG_COLOURS, BAGS, BOTTOM_STYLES, COSTUME_EVENT, COSTUME_RANGES, DEFAULT_COSTUME,
  EYE_COLOURS, FIFTY_COLOURS, GLASSES, GLOVE_COLOURS, HAIR_NAMES, HAT_COLOURS, HAT_NAMES, HAT_STYLES, HOODED, INNER_COLOURS, LIP_COLOURS, OPEN_TOPS, PATTERNED,
  PATTERNS, PATTERN_COLOURS, SCARF_COLOURS, SHOE_STYLES, SKIN_ORDER, SKIN_TONES, TARTANS, TOP_NAMES, TOP_STYLES, costumeForSeed,
  decodeCostume, encodeCostume, heightOf, loadCostume, saveCostume, scaleOf, turbanOf, type Costume, type Tartan,
} from '../avatar/costume';
import { randomPerson } from '../avatar/random';
import { lanyardShows, phonesShow, scarfShows } from '../avatar/wearLook';
import type { PlayerState } from '../player/state';
import { panels } from './panels';
import './wardrobe.css';

export interface WardrobeOptions {
  /** the player's name (the RESET look and the look before any choice) */
  name: () => string;
  /** in the world: register with panels and hand the pointer back on close (false on the loading screen) */
  inWorld: boolean;
  /** release / retake the pointer (player.controls); in the world only */
  controls?: { isLocked: boolean; lock(): void; unlock(): void } | null;
}

type Cat = 'body' | 'face' | 'hair' | 'top' | 'bottom' | 'shoes' | 'extras';
const CATS: [Cat, string][] = [['body', 'Body'], ['face', 'Face'], ['hair', 'Hair'], ['top', 'Top'], ['bottom', 'Bottoms'], ['shoes', 'Shoes'], ['extras', 'Extras']];
const HAIR_LABELS = ['short', 'buzz', 'long', 'ponytail', 'curly', 'bun', 'bald', 'side part', 'bob', 'locs', 'thinning'];
const BOTTOM_LABELS = ['jeans', 'chinos', 'shorts', 'skirt', 'kilt', 'leggings', 'joggers', 'long skirt'];
const TOP_COLOUR_NAMES = ['Carnegie red', 'heather grey', 'black', 'white', 'navy', 'forest', 'royal blue', 'mustard', 'lavender',
  'teal', 'camel', 'orange', 'pink', 'maroon', 'kesri (saffron)', 'olive', 'slate', 'stone', 'brown', 'tan', 'yellow', 'pale blue', 'sage', 'blush', 'steel blue', 'plum',
  'mint', 'coral'];
const BOTTOM_COLOUR_NAMES = ['denim', 'dark wash', 'light wash', 'black', 'khaki', 'olive', 'grey', 'navy', 'cream', 'brown', 'red', 'lilac', 'charcoal', 'taupe', 'forest', 'maroon'];
const SHOE_NAMES = ['white', 'black', 'red', 'grey', 'navy', 'tan', 'green', 'pink', 'dark brown', 'black leather', 'chestnut', 'coral', 'bright blue', 'lime'];
const SKIN_NAMES = ['light', 'light-medium', 'medium', 'medium-tan', 'tan-brown', 'deep brown', 'fair', 'light tan', 'brown', 'deepest'];
const HAIR_MORE = ['grey', 'white', 'copper', 'wine'];
const BAG_NAMES = ['black', 'navy', 'maroon', 'army green', 'grey', 'tan', 'teal', 'rust', 'canvas', 'sage'];
const SCARF_NAMES = ['brick', 'forest', 'sand', 'blue', 'grey', 'mustard', 'plum'];
const FIFTY_NAMES = ['white', 'black', 'red', 'kesri', 'yellow', 'royal blue', 'navy', 'maroon', 'pink'];
const GLOVE_NAMES = ['black', 'slate', 'maroon', 'brown'];
const INNER_NAMES = ['white', 'pale blue', 'black', 'Carnegie red', 'navy', 'olive', 'grey', 'sand', 'sky blue'];
const PATTERN_NAMES = ['white', 'navy', 'black', 'Carnegie red', 'mustard', 'camel'];
const EYE_NAMES = ['brown', 'dark brown', 'light brown', 'hazel', 'green', 'blue', 'grey'];
const LIP_NAMES = ['red', 'berry', 'rose', 'deep red'];
/** the fields that shape the detailed face: touching one puts it on */
const FACE_KEYS: ReadonlySet<keyof Costume> = new Set<keyof Costume>(['jaw', 'faceWidth', 'eyeColour', 'eyeSize', 'eyeSlant', 'browWeight', 'browHeight', 'smile', 'lips',
  'blush', 'stubble', 'beard', 'lashes']);
const UNDO_STEPS = 40;
const CLOSE_KEY = 'KeyI';
const KEEP_KEYS = new Set(['Escape', CLOSE_KEY, 'Tab', 'Enter', 'Space', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End', 'PageUp', 'PageDown']);

/** A CSS swatch for a tartan: its sett as warp and weft stripes, half see-through so they cross like the cloth. */
export function tartanCss(t: Tartan, px = 1.1): string {
  const seq = [...t.sett, ...t.sett.slice().reverse()];
  const stops = (alpha: string) => {
    let at = 0;
    return seq.map(([k, n]) => {
      const c = (t.colours[k] ?? '#808080') + alpha;
      const s = `${c} ${(at * px).toFixed(1)}px ${((at + n) * px).toFixed(1)}px`;
      at += n;
      return s;
    }).join(', ');
  };
  // the weft (horizontal stripes) at half opacity over the warp: where they cross, the colours mix as in the cloth
  return `repeating-linear-gradient(0deg, ${stops('88')}), repeating-linear-gradient(90deg, ${stops('')})`;
}

let instance: Wardrobe | null = null;

/** Open (or focus) the wardrobe. */
export function openWardrobe(opts: WardrobeOptions): Wardrobe {
  instance ??= new Wardrobe();
  instance.open(opts);
  return instance;
}

/** Toggle it (the I key). */
export function toggleWardrobe(opts: WardrobeOptions): void {
  if (instance?.isOpen) instance.close();
  else openWardrobe(opts);
}

export function wardrobeOpen(): boolean { return !!instance?.isOpen; }

class Wardrobe {
  readonly root: HTMLDivElement;
  private readonly canvas: HTMLCanvasElement;
  private readonly body: HTMLDivElement;
  private readonly codeEl: HTMLElement;
  private opts: WardrobeOptions | null = null;
  private look: Costume = { ...DEFAULT_COSTUME };
  private cat: Cat = 'top';
  isOpen = false;
  // preview
  private renderer: THREE.WebGLRenderer | null = null;
  private scene: THREE.Scene | null = null;
  private camera: THREE.PerspectiveCamera | null = null;
  private avatar: Avatar | null = null;
  private yaw = 0.5;
  private spin = 0;
  private dragX: number | null = null;
  private idleFor = 0;
  private face = false;
  /** the looks before the last changes, as strings ('' = the name's own); and the slider being dragged */
  private readonly past: string[] = [];
  private sliding = '';
  private camT = 0;
  private last = 0;
  private readonly state: PlayerState = {
    position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: Math.PI, pitch: 0, grounded: true, mode: 'walk', speed: 0,
  };

  constructor() {
    this.root = document.createElement('div');
    this.root.id = 'wardrobe';
    this.root.hidden = true;
    this.root.innerHTML = `
      <div class="wd-panel ui-panel solid" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="wd-title">
        <header class="wd-head">
          <div><span class="ui-title" id="wd-title">WARDROBE</span><small>your look | everyone sees it</small></div>
          <button type="button" class="ui-btn wd-x" data-act="close" aria-label="Close the wardrobe" title="Close (I)">✕</button>
        </header>
        <div class="wd-main">
          <section class="wd-stage">
            <canvas class="wd-canvas" aria-label="Your character, turning; drag to turn"></canvas>
            <div class="wd-frame" role="group" aria-label="Framing">
              <button type="button" class="ui-btn on" data-frame="body">BODY</button>
              <button type="button" class="ui-btn" data-frame="face">FACE</button>
            </div>
            <div class="wd-acts">
              <button type="button" class="ui-btn" data-act="random" title="Somebody you could meet on campus">⚄ RANDOM</button>
              <button type="button" class="ui-btn" data-act="undo" title="Take back the last change (Ctrl+Z)" disabled>↶ UNDO</button>
              <button type="button" class="ui-btn" data-act="reset" title="Back to the look your name gives you">↺ RESET</button>
            </div>
            <code class="wd-code" title="Your costume code (what other players receive)"></code>
          </section>
          <section class="wd-side">
            <nav class="wd-tabs" role="tablist">${CATS.map(([id, label]) => `<button type="button" role="tab" class="wd-tab" data-cat="${id}">${label}</button>`).join('')}</nav>
            <div class="wd-body" role="tabpanel"></div>
          </section>
        </div>
        <footer class="wd-foot"><span><kbd>I</kbd> / <kbd>Esc</kbd> close</span><span>drag the figure to turn it</span></footer>
      </div>`;
    document.body.appendChild(this.root);
    this.canvas = this.root.querySelector('.wd-canvas')!;
    this.body = this.root.querySelector('.wd-body')!;
    this.codeEl = this.root.querySelector('.wd-code')!;

    // nothing in here reaches the game (the overlay's click-to-enter, the web swing's mousedown, the camera's wheel)
    for (const t of ['click', 'mousedown', 'mouseup', 'pointerdown', 'pointerup', 'dblclick', 'wheel', 'contextmenu', 'touchstart'] as const) {
      this.root.addEventListener(t, (e) => e.stopPropagation(), { passive: t === 'wheel' || t === 'touchstart' } as AddEventListenerOptions);
    }
    // a click on the backdrop closes it
    this.root.addEventListener('click', (e) => { if (e.target === this.root) this.close(); });
    this.root.querySelectorAll<HTMLButtonElement>('[data-act]').forEach((b) => b.addEventListener('click', () => {
      const act = b.dataset.act;
      if (act === 'close') this.close();
      else if (act === 'random') this.set(randomPerson((Math.random() * 0x100000000) >>> 0));
      else if (act === 'undo') this.undo();
      else if (act === 'reset') this.reset();
    }));
    this.root.querySelectorAll<HTMLButtonElement>('[data-cat]').forEach((b) => b.addEventListener('click', () => {
      this.cat = b.dataset.cat as Cat;
      this.frameOn(this.cat === 'face');
      this.renderBody();
      this.body.scrollTop = 0;
    }));
    this.root.querySelectorAll<HTMLButtonElement>('[data-frame]').forEach((b) => b.addEventListener('click', () => this.frameOn(b.dataset.frame === 'face')));
    this.body.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-k]');
      if (!b) return;
      const key = b.dataset.k as keyof Costume;
      const v = Number(b.dataset.v);
      const next = { ...this.look, [key]: v };
      // the kilt's colours are tartans: start on Carnegie, and leave it for a plain colour
      if (key === 'bottom' && v === BOTTOM_STYLES.indexOf('kilt') && this.look.bottom !== v) next.bottomColour = 0;
      if (key === 'bottom' && BOTTOM_STYLES[v] !== 'kilt' && BOTTOM_STYLES[this.look.bottom] === 'kilt') next.bottomColour = DEFAULT_COSTUME.bottomColour;
      if (key === 'top' && HAT_STYLES[next.hat] === 'hood' && !HOODED.includes(TOP_STYLES[v])) next.hat = 0;
      if (FACE_KEYS.has(key) && v !== DEFAULT_COSTUME[key]) next.face = 1;
      this.set(next);
    });
    // sliders: the look follows the thumb; one drag is one step to undo
    this.body.addEventListener('input', (e) => {
      const el = e.target as HTMLInputElement, key = el.dataset.r as keyof Costume | undefined;
      if (!key) return;
      const next = { ...this.look, [key]: Number(el.value) };
      if (FACE_KEYS.has(key)) next.face = 1;
      this.set(next, this.sliding !== key, false);
      this.sliding = key;
      const out = el.parentElement?.querySelector('output');
      if (out) out.textContent = this.reading(key);
    });
    this.body.addEventListener('change', (e) => { if ((e.target as HTMLElement).dataset.r) { this.sliding = ''; this.renderBody(); } });
    // drag to turn
    this.canvas.addEventListener('pointerdown', (e) => {
      this.dragX = e.clientX;
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.canvas.addEventListener('pointermove', (e) => {
      if (this.dragX == null) return;
      this.yaw += (e.clientX - this.dragX) * 0.012;
      this.dragX = e.clientX;
      this.idleFor = 0;
    });
    const end = () => { this.dragX = null; };
    this.canvas.addEventListener('pointerup', end);
    this.canvas.addEventListener('pointercancel', end);
    addEventListener('keydown', this.onKey, true);
    addEventListener('resize', () => { if (this.isOpen) this.resize(); });
  }

  open(opts: WardrobeOptions) {
    this.opts = opts;
    const c = decodeCostume(loadCostume()) ?? costumeForSeed(opts.name());
    this.look = c;
    if (!this.isOpen) {
      this.isOpen = true;
      this.root.hidden = false;
      this.root.classList.toggle('in-world', opts.inWorld);
      if (opts.inWorld) {
        panels.set('wardrobe', true); // before the unlock, so main.ts doesn't show the pause screen
        if (opts.controls?.isLocked) opts.controls.unlock();
        else if (document.pointerLockElement) document.exitPointerLock();
      }
      (document.activeElement as HTMLElement | null)?.blur?.();
      this.startPreview();
    }
    this.renderBody();
    // focus inside the dialog (keyboard: Tab goes on from here), without a ring on any one control
    this.root.querySelector<HTMLElement>('.wd-panel')?.focus({ preventScroll: true });
  }

  /** Close; in the world, main.ts (panels.onAllClosed) takes the pointer back, or shows the pause screen when refused (Esc). */
  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    this.root.hidden = true;
    this.renderer?.setAnimationLoop(null);
    if (this.opts?.inWorld) panels.set('wardrobe', false);
  }

  private readonly onKey = (e: KeyboardEvent) => {
    if (!this.isOpen) return;
    if (e.code === 'Escape' || (e.code === CLOSE_KEY && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey)) {
      e.preventDefault();
      e.stopImmediatePropagation();
      this.close();
      return;
    }
    if (e.code === 'KeyZ' && (e.ctrlKey || e.metaKey)) this.undo();
    if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') this.stepTab(e.code === 'ArrowRight' ? 1 : -1);
    // the panel's own keyboard use (focus, buttons) still works; the game gets nothing
    e.stopImmediatePropagation();
    if (!KEEP_KEYS.has(e.code)) e.preventDefault();
  };

  /** arrows on a tab move between the tabs */
  private stepTab(by: number) {
    if (!(document.activeElement as HTMLElement | null)?.dataset?.cat) return;
    const i = (CATS.findIndex(([id]) => id === this.cat) + by + CATS.length) % CATS.length;
    const tab = this.root.querySelector<HTMLButtonElement>(`[data-cat="${CATS[i][0]}"]`)!;
    tab.click();
    tab.focus();
  }

  /** wear it, everywhere; remember what was worn before (undo) */
  private set(c: Costume, remember = true, render = true) {
    if (remember) this.remember();
    this.look = c;
    const s = encodeCostume(c);
    this.avatar?.setCostume(s);
    this.codeEl.textContent = s;
    saveCostume(s);
    dispatchEvent(new CustomEvent(COSTUME_EVENT, { detail: { costume: s } }));
    if (render) this.renderBody();
  }

  private remember() {
    const now = decodeCostume(loadCostume()) ? encodeCostume(this.look) : '';
    if (this.past.at(-1) === now) return;
    this.past.push(now);
    if (this.past.length > UNDO_STEPS) this.past.shift();
    this.undoState();
  }

  private undo() {
    this.sliding = '';
    const now = encodeCostume(this.look);
    let s = this.past.pop();
    while (s === now) s = this.past.pop();
    if (s === '') this.reset(false);
    else if (s) this.set(decodeCostume(s)!, false);
    this.undoState();
  }

  private undoState() { this.root.querySelector<HTMLButtonElement>('[data-act="undo"]')!.disabled = !this.past.length; }

  private reset(remember = true) {
    if (remember) this.remember();
    saveCostume(null);
    const c = costumeForSeed(this.opts?.name() ?? '');
    this.look = c;
    const s = encodeCostume(c);
    this.avatar?.setCostume(s);
    dispatchEvent(new CustomEvent(COSTUME_EVENT, { detail: { costume: s, reset: true } }));
    this.renderBody();
  }

  private frameOn(face: boolean) {
    this.face = face;
    this.root.querySelectorAll<HTMLButtonElement>('[data-frame]').forEach((x) => x.classList.toggle('on', (x.dataset.frame === 'face') === face));
  }

  // ------------------------------------------------------------------------------------------- the controls
  private renderBody() {
    const c = this.look;
    this.codeEl.textContent = encodeCostume(c);
    this.root.querySelectorAll<HTMLButtonElement>('[data-cat]').forEach((b) => {
      const on = b.dataset.cat === this.cat;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', String(on));
    });
    const chips = (key: keyof Costume, labels: readonly string[]) =>
      `<div class="wd-chips">${labels.map((l, i) => `<button type="button" class="ui-btn wd-chip${c[key] === i ? ' on' : ''}" data-k="${key}" data-v="${i}" aria-pressed="${c[key] === i}">${l}</button>`).join('')}</div>`;
    const swatches = (key: keyof Costume, hexes: readonly string[], names: readonly string[], order?: readonly number[]) =>
      `<div class="wd-swatches">${(order ?? hexes.map((_, i) => i)).map((i) => `<button type="button" class="wd-sw${c[key] === i ? ' on' : ''}" data-k="${key}" data-v="${i}" style="--sw:${hexes[i]}" title="${names[i] ?? ''}" aria-label="${names[i] ?? hexes[i]}" aria-pressed="${c[key] === i}"></button>`).join('')}</div>`;
    const slider = (key: keyof Costume, label: string, low: string, high: string) =>
      `<div class="wd-row wd-slide"><div class="ui-label" id="wd-l-${key}">${label}<output>${this.reading(key)}</output></div>` +
      `<input type="range" data-r="${key}" min="0" max="${COSTUME_RANGES[key] - 1}" step="1" value="${c[key]}" aria-labelledby="wd-l-${key}">` +
      `<div class="wd-ends" aria-hidden="true"><span>${low}</span><span>${high}</span></div></div>`;
    const sliders = (html: string) => `<div class="wd-slides">${html}</div>`;
    /** worn or not, and in which colour: value 0 is none */
    const worn = (key: keyof Costume, hexes: readonly string[], names: readonly string[], none = 'none') =>
      `<div class="wd-swatches">${['', ...hexes].map((hex, i) => `<button type="button" class="wd-sw${i ? '' : ' wd-none'}${c[key] === i ? ' on' : ''}" data-k="${key}" data-v="${i}"${i ? ` style="--sw:${hex}"` : ''} title="${i ? names[i - 1] : none}" aria-label="${i ? names[i - 1] : none}" aria-pressed="${c[key] === i}">${i ? '' : '✕'}</button>`).join('')}</div>`;
    const row = (label: string, html: string, note = '') => `<div class="wd-row"><div class="ui-label">${label}${note ? `<span>${note}</span>` : ''}</div>${html}</div>`;
    let html = '';
    switch (this.cat) {
      case 'body':
        html = row('Skin tone', swatches('skin', SKIN_TONES, SKIN_NAMES, SKIN_ORDER)) +
          sliders(slider('height', 'Height', 'shorter', 'taller') + slider('build', 'Build', 'slim', 'broad') +
            slider('curves', 'Shape', 'straight', 'curved') + slider('age', 'Age', 'young', 'old'));
        break;
      case 'face':
        html = row('Face', chips('face', ['simple', 'detailed']), c.face ? '' : 'a slider below puts the detailed one on') +
          row('Eyes', swatches('eyeColour', EYE_COLOURS, EYE_NAMES)) +
          sliders(slider('jaw', 'Jaw', 'square', 'soft') + slider('faceWidth', 'Width', 'narrow', 'wide') +
            slider('eyeSize', 'Eye size', 'small', 'large') + slider('eyeSlant', 'Eye slant', 'down', 'up') +
            slider('browWeight', 'Brows', 'fine', 'heavy') + slider('browHeight', 'Brow height', 'low', 'high') +
            slider('smile', 'Mouth', 'serious', 'smiling') + slider('lashes', 'Lashes', 'light', 'full') +
            slider('blush', 'Cheeks', 'plain', 'rosy') + slider('stubble', 'Stubble', 'none', 'dense')) +
          row('Beard', chips('beard', ['none', 'full'])) +
          row('Lip colour', `<div class="wd-chips"><button type="button" class="ui-btn wd-chip${c.lips ? '' : ' on'}" data-k="lips" data-v="0" aria-pressed="${!c.lips}">natural</button></div>` +
            `<div class="wd-swatches wd-lips">${LIP_COLOURS.flatMap((hex, i) => [1, 2].map((k) => `<button type="button" class="wd-sw${c.lips === 2 * i + k ? ' on' : ''}" data-k="lips" data-v="${2 * i + k}" style="--sw:${hex}${k === 1 ? 'a0' : ''}" title="${LIP_NAMES[i]}${k === 1 ? ', soft' : ''}" aria-label="${LIP_NAMES[i]}${k === 1 ? ', soft' : ''}" aria-pressed="${c.lips === 2 * i + k}"></button>`)).join('')}</div>`);
        break;
      case 'hair':
        html = row('Style', chips('hair', HAIR_LABELS), turbanOf(c) ? `tied up in a joora under the ${HAT_STYLES[c.hat]}` : HAT_STYLES[c.hat] === 'hijab' ? 'under the hijab' : '') +
          row('Colour', swatches('hairColour', ALL_HAIR_COLOURS, [...HAIR_NAMES, ...HAIR_MORE], [0, 1, 2, 3, 4, 5, 6, 7, 12, 13]), c.age > 1 ? 'age turns it grey' : '') +
          row('Dyed', swatches('hairColour', ALL_HAIR_COLOURS, [...HAIR_NAMES, ...HAIR_MORE], [8, 9, 10, 11, 14, 15]));
        break;
      case 'top': {
        const style = TOP_STYLES[c.top];
        html = row('Style', chips('top', TOP_NAMES)) +
          row('Colour', swatches('topColour', ALL_TOP_COLOURS.map((x) => x[0]), TOP_COLOUR_NAMES), style === 'hoodie' ? 'the lettering takes the contrast' : '') +
          (OPEN_TOPS.includes(style) ? row('Underneath', swatches('inner', INNER_COLOURS, INNER_NAMES)) : '') +
          (PATTERNED.includes(style) ? row('Pattern', chips('pattern', PATTERNS)) + (c.pattern ? row('Pattern colour', swatches('patternColour', PATTERN_COLOURS, PATTERN_NAMES)) : '') : '');
        break;
      }
      case 'bottom': {
        const kilt = BOTTOM_STYLES[c.bottom] === 'kilt';
        html = row('Style', chips('bottom', BOTTOM_LABELS));
        if (kilt) {
          html += row('Tartan', `<div class="wd-swatches wd-tartans">${TARTANS.map((t, i) =>
            `<button type="button" class="wd-sw wd-tt${c.bottomColour === i ? ' on' : ''}" data-k="bottomColour" data-v="${i}" style="background-image:${tartanCss(t)}" title="${t.name}" aria-label="${t.name} tartan" aria-pressed="${c.bottomColour === i}"><span>${t.name}</span></button>`).join('')}</div>`,
          c.bottomColour === 0 ? 'Carnegie: the CMU tartan' : '');
        } else {
          html += row('Colour', swatches('bottomColour', ALL_BOTTOM_COLOURS, BOTTOM_COLOUR_NAMES));
        }
        break;
      }
      case 'shoes':
        html = row('Style', chips('shoeStyle', SHOE_STYLES)) + row('Colour', swatches('shoes', ALL_SHOE_COLOURS, SHOE_NAMES));
        break;
      case 'extras':
        html = row('Headwear', chips('hat', HOODED.includes(TOP_STYLES[c.top]) ? HAT_NAMES : HAT_NAMES.slice(0, -1)), turbanOf(c) === 'pagh' ? 'Patiala Shahi style' : '') +
          (c.hat && HAT_STYLES[c.hat] !== 'hood' ? row(turbanOf(c) ? `${HAT_STYLES[c.hat] === 'pagh' ? 'Pagh' : 'Dumalla'} colour` : HAT_STYLES[c.hat] === 'hijab' ? 'Hijab colour' : 'Hat colour',
            swatches('hatColour', HAT_COLOURS.map((x) => x[0]), TOP_COLOUR_NAMES)) : '') +
          (turbanOf(c) === 'pagh' ? row('Fifty', worn('fifty', FIFTY_COLOURS, FIFTY_NAMES, 'like the pagh'), 'the band under the front') : '') +
          row('Glasses', chips('glasses', GLASSES)) +
          row('Bag', chips('bag', BAGS)) + (c.bag ? row('Bag colour', swatches('bagColour', BAG_COLOURS, BAG_NAMES)) : '') +
          row('Scarf', worn('scarf', SCARF_COLOURS, SCARF_NAMES), c.scarf && !scarfShows(c) ? `the ${HAT_STYLES[c.hat]} covers it` : '') +
          row('Gloves', worn('gloves', GLOVE_COLOURS, GLOVE_NAMES)) +
          row('Headphones', chips('headphones', ['none', 'on']), c.headphones && !phonesShow(c) ? (c.hat ? 'not with something on the head' : 'not over this hair') : '') +
          row('Lanyard', chips('lanyard', ['none', 'on']), c.lanyard && !lanyardShows(c) ? 'under the coat' : '');
        break;
    }
    // keep the focused control focused across the re-render (keyboard use)
    const f = document.activeElement as HTMLElement | null;
    const back = !f || !this.body.contains(f) ? '' : f.dataset.r ? `[data-r="${f.dataset.r}"]` : `[data-k="${f.dataset.k}"][data-v="${f.dataset.v}"]`;
    this.body.innerHTML = html;
    if (back) this.body.querySelector<HTMLElement>(back)?.focus({ preventScroll: true });
  }

  /** what a slider says beside its name */
  private reading(key: keyof Costume): string {
    const c = this.look;
    if (key === 'height') {
      const inches = Math.round(heightOf(c) / 0.0254);
      return `${heightOf(c).toFixed(2)} m | ${Math.floor(inches / 12)}'${inches % 12}"`;
    }
    return String(c[key] + 1);
  }

  // ------------------------------------------------------------------------------------------- the preview
  private startPreview() {
    if (!this.renderer) {
      try {
        this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
      } catch {
        this.canvas.replaceWith(Object.assign(document.createElement('div'), { className: 'wd-canvas wd-nogl', textContent: 'no 3D preview here' }));
        return;
      }
      this.renderer.outputColorSpace = THREE.SRGBColorSpace;
      this.renderer.toneMapping = THREE.NeutralToneMapping;
      this.renderer.toneMappingExposure = 1.05;
      this.scene = new THREE.Scene();
      this.camera = new THREE.PerspectiveCamera(28, 1, 0.1, 30);
      const sky = new THREE.HemisphereLight(0xfdf6ee, 0x3a2a2e, 1.15);
      const key = new THREE.DirectionalLight(0xfff1e2, 1.9);
      key.position.set(1.6, 3.2, 2.6);
      const rim = new THREE.DirectionalLight(0xff8090, 0.55); // a faint CMU-red rim from behind (stronger tints the clothes)
      rim.position.set(-2.2, 2.0, -2.4);
      const fill = new THREE.DirectionalLight(0xbcd2ff, 0.5);
      fill.position.set(-2.5, 1.0, 2.0);
      // a disc to stand on
      const disc = new THREE.Mesh(new THREE.CircleGeometry(0.62, 48), new THREE.MeshBasicMaterial({ color: 0x2a1015, transparent: true, opacity: 0.85 }));
      disc.rotation.x = -Math.PI / 2;
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.6, 0.62, 64), new THREE.MeshBasicMaterial({ color: 0xc41230 }));
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.001;
      this.scene.add(sky, key, rim, fill, disc, ring);
    }
    if (!this.avatar && this.scene && this.camera) {
      this.avatar = createAvatar({ name: '', costume: encodeCostume(this.look), camera: this.camera, plain: true });
      this.avatar.hideTag = true;
      this.scene.add(this.avatar.object);
      void preloadAvatar();
    }
    this.avatar?.setCostume(encodeCostume(this.look));
    this.resize();
    this.last = performance.now();
    this.renderer?.setAnimationLoop(() => this.frame());
  }

  private resize() {
    if (!this.renderer || !this.camera) return;
    const r = this.canvas.getBoundingClientRect();
    const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private frame() {
    const now = performance.now();
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    if (!this.renderer || !this.scene || !this.camera || !this.avatar) return;
    if (this.canvas.clientWidth && Math.abs(this.canvas.clientWidth * Math.min(devicePixelRatio, 2) - this.renderer.domElement.width) > 2) this.resize();
    // turntable: slow spin, held while dragging and for a moment after
    this.idleFor += dt;
    this.spin += ((this.dragX == null && this.idleFor > 2.5 ? 0.45 : 0) - this.spin) * Math.min(1, dt * 2);
    this.yaw += this.spin * dt;
    this.state.heading = this.yaw - Math.PI; // spawn facing: the avatar's yaw = heading + PI
    this.avatar.faceHeading();
    this.avatar.update(this.state, 'idle', dt);
    // framing: whole body, or the head and shoulders
    this.camT += ((this.face ? 1 : 0) - this.camT) * Math.min(1, dt * 5);
    const aspect = this.camera.aspect, tall = scaleOf(this.look);
    const fit = aspect < 0.62 ? 0.62 / aspect : 1; // narrow (phone) stages back off to keep the whole figure
    const dist = THREE.MathUtils.lerp(4.6 * fit * Math.max(1, tall), 1.25, this.camT);
    const y = THREE.MathUtils.lerp(0.92 * tall, 1.62 * tall, this.camT);
    this.camera.position.set(0, y + THREE.MathUtils.lerp(0.25, 0.02, this.camT), dist);
    this.camera.lookAt(0, y, 0);
    this.renderer.render(this.scene, this.camera);
  }
}
