import '@fontsource/vt323/latin-400.css';

/**
 * Loading / pause screen: a red-phosphor terminal that prints the real load steps
 * with timings and counts as they finish, then waits for a click to enter.
 * Separators: pipes between fields, commas inside lists (no middle dots).
 *
 * DOM lives in index.html (#overlay > .term-word, pre#boot, #status). #overlay and
 * #status keep their ids: screenshot scripts hide #overlay and read #status for errors.
 */
export interface LogLine {
  /** replace this line's text (e.g. when an async result arrives) */
  update(text: string): void;
}

const escape = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
/** **bold** → <b> after escaping, so callers can highlight numbers safely */
const markup = (s: string) => escape(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');

export class LoadingScreen {
  readonly overlay = document.getElementById('overlay')!;
  private readonly pre = document.getElementById('boot')!;
  private readonly status = document.getElementById('status')!;
  private readonly t0 = performance.now();
  private finished = false;

  constructor() {
    this.overlay.classList.add('booting');
    this.setPrompt('loading', false);
    // the log shrinks with the window, and when the name and wardrobe rows appear: keep its last lines in view
    new ResizeObserver(() => { this.pre.scrollTop = this.pre.scrollHeight; }).observe(this.pre);
  }
  private scroll = 0;

  /** Append `[ t.ttt] tag      text` — use **…** to highlight numbers. */
  log(tag: string, text: string): LogLine {
    const line = document.createElement('div');
    const stamp = ((performance.now() - this.t0) / 1000).toFixed(3).padStart(7, ' ');
    const head = `[${stamp}] ${tag.padEnd(8, ' ')} `;
    line.innerHTML = escape(head) + markup(text);
    this.pre.appendChild(line);
    // once per frame: reading scrollHeight lays the whole log out, and the models add a line each
    this.scroll ||= requestAnimationFrame(() => { this.scroll = 0; this.pre.scrollTop = this.pre.scrollHeight; });
    return { update: (t: string) => { line.innerHTML = escape(head) + markup(t); } };
  }

  /** Let the browser paint the latest lines before the next blocking step. */
  async flush() {
    await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
  }

  /** Loading finished: show the controls and the click-to-enter prompt. */
  ready() {
    this.finished = true;
    this.overlay.classList.remove('booting');
    this.log('controls', 'WASD move, Shift run, Space jump, C crouch | V camera, wheel zoom, M map | F fly, T weather, I wardrobe, N watch, U mute | Esc release mouse');
    this.log('play', 'hold left mouse web swing, right mouse zip | B race car, E get in / out, C its camera | P spray can, 1-9 colour, [ ] nozzle | R race');
    this.log('tools', 'G / middle-click tag, L tags | ` height debug | full list in docs/CONTROLS.md');
    this.log('cmusim', 'welcome to campus **:-)**');
    this.setPrompt('click to enter', true);
  }

  /** Shown again when the pointer is released mid-session. */
  paused() {
    if (!this.finished) return;
    this.setPrompt('paused | click to resume', true);
  }

  error(message: string) {
    this.log('error', message);
    this.status.textContent = `Error: ${message}`;
    this.status.classList.remove('blink');
  }

  private setPrompt(text: string, blink: boolean) {
    this.status.textContent = `> ${text}`;
    this.status.classList.toggle('blink', blink);
  }
}

/** Month → season label for the boot log (matches what the tree renderer shows). */
export function seasonLabel(d: Date): string {
  const m = d.getMonth() + 1;
  if (m === 12 || m <= 2) return 'winter';
  if (m <= 5) return 'spring';
  if (m <= 8) return 'summer';
  if (m <= 10) return 'autumn';
  return 'late autumn';
}

export const fmt = (n: number) => n.toLocaleString('en-US');
