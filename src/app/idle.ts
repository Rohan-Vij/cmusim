import type { Tour, TourDeps } from '../idle';

/**
 * Sit and watch, the always-loaded part: the idle clock, the N key, the setting on the loading / pause screen and the
 * two per-frame hooks. The tour itself (camera, shots, captions, eating the input that ends it) is src/idle/index.ts,
 * its own chunk, loaded the first time it starts.
 *
 * - After IDLE_S seconds with no keyboard, mouse, wheel or touch input while plainly walking or standing in the world
 *   (src/main.ts `eligible`: no panel open, the pointer held, not racing, driving, swinging, flying or painting, not
 *   ?cinematic or ?bench), the tour starts. ?idle=<s> sets the delay (?idle=0: never by itself; N still works).
 * - N starts it at once (the touch menu's WATCH sends N).
 * - `> idle [ sit and watch: on ]` on the loading / pause screen turns the automatic start off and on
 *   (localStorage 'cmusim:idle' = 'off' | 'on').
 *
 * Cost while it isn't running: input listeners that store a timestamp, and one comparison per frame.
 */
export const IDLE_S = 60;
const KEY = 'cmusim:idle';

export interface IdleDeps extends Omit<TourDeps, 'onEnd'> {
  params: URLSearchParams;
  /** auto start only: standing still on the ground (the walk clip, nothing sliding) */
  settled(): boolean;
}

export interface Idle {
  /** the tour once its chunk has loaded (null before) */
  readonly tour: Tour | null;
  /** seconds without input before it starts by itself (0: never) */
  readonly delay: number;
  /** the automatic start, as stored */
  auto: boolean;
  /** start now (N); `first` picks the opening shot (tests) */
  start(first?: string): Promise<Tour | null>;
  /** before player.update(): during the tour the player's camera pose comes back; otherwise the idle check */
  frameStart(now: number): void;
  /** after the play layer: during the tour, the tour's camera for this frame's render */
  frameCamera(dt: number): void;
}

const lsGet = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const lsSet = (v: string) => { try { localStorage.setItem(KEY, v); } catch { /* storage blocked: this session only */ } };

export function installIdle(d: IdleDeps): Idle {
  const raw = d.params.get('idle');
  const delay = raw == null || raw === '' ? IDLE_S : Math.max(0, Number(raw) || 0);
  let lastInput = performance.now();
  let tour: Tour | null = null;
  let loading: Promise<Tour | null> | null = null;
  const touch = () => { lastInput = performance.now(); };
  for (const type of ['keydown', 'pointerdown', 'mousedown', 'mousemove', 'wheel', 'touchstart']) addEventListener(type, touch, { capture: true, passive: true });

  const load = () => (loading ??= import('../idle').then((m) => (tour = m.createTour({ ...d, onEnd: touch }))).catch((e) => {
    console.warn('sit and watch failed to load', e);
    loading = null;
    return null;
  }));

  const idle: Idle = {
    get tour() { return tour; },
    delay,
    auto: lsGet() !== 'off',
    async start(first?: string) {
      if (!d.eligible()) return null;
      const t = await load();
      t?.start(first ? { first } : undefined);
      return t;
    },
    frameStart(now) {
      if (tour?.active) { tour.restoreFrame(); return; }
      if (!delay || !idle.auto || now - lastInput < delay * 1000) return;
      lastInput = now - delay * 1000 + 1000; // not now: look again in a second
      if (d.eligible() && d.settled()) void idle.start();
    },
    frameCamera(dt) { if (tour?.active) tour.frame(dt); },
  };

  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyN' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target as HTMLElement | null;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    void idle.start();
  });

  // the setting, on the loading / pause screen under the name and look lines (src/ui/nameEntry.ts styles)
  const term = document.querySelector('#overlay .term-inner');
  if (term) {
    const row = document.createElement('div');
    row.className = 'av-name av-look av-idle';
    row.innerHTML = '<span class="av-name-prompt">&gt; idle</span><button type="button" class="av-look-btn"></button>' +
      `<span class="av-name-hint">a slow tour of campus after ${delay || IDLE_S} s away | N any time</span>`;
    const btn = row.querySelector('button')!;
    const show = () => { btn.textContent = `[ sit and watch: ${idle.auto ? 'on' : 'off'} ]`; };
    show();
    btn.addEventListener('click', () => {
      btn.blur();
      idle.auto = !idle.auto;
      lsSet(idle.auto ? 'on' : 'off');
      show();
    });
    for (const t of ['click', 'mousedown', 'mouseup', 'pointerdown', 'pointerup', 'dblclick']) row.addEventListener(t, (e) => e.stopPropagation());
    const after = term.querySelector('.av-look:not(.av-idle)') ?? term.querySelector('.av-name');
    if (after) after.after(row);
    else term.insertBefore(row, document.getElementById('status'));
  }
  return idle;
}
