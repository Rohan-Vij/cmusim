import { panels } from '../ui/panels';
import { JOIN_LINES, JOIN_URL } from './place';
import './booth.css';

/**
 * The booth's panel: what the club is, in its own words (carnegiemellonracing.org /team and /join-us, read 2026-12-27), a real link to
 * its join page and the key for the car. Nothing opens by itself: the link is an ordinary <a target="_blank">.
 *
 * Like the wardrobe it takes the mouse through src/ui/panels.ts and the game gets no keys while it is open; Esc, E, the X
 * or a click beside it close it, and the pointer goes back to the game.
 */
export interface PanelDeps {
  controls: { isLocked: boolean; unlock(): void };
  /** a race car on the walk by the booth */
  drive(): void;
}

/** what the browser itself needs in here: moving between the controls and pressing them */
const KEEP = new Set(['Tab', 'Enter', 'NumpadEnter', 'Space']);

export class BoothPanel {
  readonly root = document.createElement('div');
  isOpen = false;

  constructor(private readonly deps: PanelDeps) {
    this.root.id = 'cmr-booth';
    this.root.hidden = true;
    this.root.innerHTML = `
      <div class="cb-panel ui-panel solid" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="cb-title">
        <header>
          <span class="ui-title" id="cb-title">CARNEGIE MELLON RACING</span>
          <button type="button" class="ui-btn" data-act="close" aria-label="Close" title="Close (Esc)">✕</button>
        </header>
        <p>Undergraduates from across Carnegie Mellon who design, build and race a new Formula-style electric race car every year.</p>
        <p>All majors and experience levels are welcome.</p>
        <a class="ui-btn primary cb-join" href="${JOIN_URL}" target="_blank" rel="noopener noreferrer">
          <span>Open the join page</span><small>${JOIN_LINES.join('')} | opens a new tab</small></a>
        <footer>
          <button type="button" class="ui-btn" data-act="drive"><kbd>B</kbd> Drive the car</button>
          <span class="cb-esc"><kbd>Esc</kbd> close</span>
        </footer>
      </div>`;
    this.root.addEventListener('click', (e) => {
      const t = e.target as HTMLElement, act = t.closest<HTMLElement>('[data-act]')?.dataset.act;
      if (act === 'drive') this.drive();
      else if (act === 'close' || t === this.root) this.close();
    });
    // the game reads the mouse on window: nothing pressed in here is for it
    for (const type of ['mousedown', 'mouseup', 'click', 'wheel', 'pointerdown', 'pointerup', 'contextmenu']) this.root.addEventListener(type, (e) => e.stopPropagation());
    document.body.appendChild(this.root);
  }

  open() {
    if (this.isOpen) return;
    this.isOpen = true;
    this.root.hidden = false;
    addEventListener('keydown', this.onKey, true);
    panels.set('booth', true); // before the unlock, so main.ts doesn't show the pause screen
    if (this.deps.controls.isLocked) this.deps.controls.unlock();
    this.root.querySelector<HTMLElement>('.cb-panel')!.focus({ preventScroll: true });
  }

  /** main.ts (panels.onAllClosed) takes the pointer back */
  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    removeEventListener('keydown', this.onKey, true);
    if (this.root.contains(document.activeElement)) (document.activeElement as HTMLElement).blur();
    this.root.hidden = true;
    panels.set('booth', false);
  }

  private drive() {
    this.close();
    this.deps.drive();
  }

  private readonly onKey = (e: KeyboardEvent) => {
    e.stopImmediatePropagation(); // keyup still passes: a key held on the way in is let go
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code === 'Tab') this.tab(e);
    if (KEEP.has(e.code)) return;
    e.preventDefault();
    if (e.repeat) return;
    if (e.code === 'Escape' || e.code === 'KeyE') this.close();
    else if (e.code === 'KeyB') this.drive();
  };

  /** Tab goes round inside the panel */
  private tab(e: KeyboardEvent) {
    const all = [...this.root.querySelectorAll<HTMLElement>('a, button')], i = all.indexOf(document.activeElement as HTMLElement);
    e.preventDefault();
    all[e.shiftKey ? (i <= 0 ? all.length : i) - 1 : (i + 1) % all.length].focus();
  }

  dispose() { this.close(); this.root.remove(); }
}
