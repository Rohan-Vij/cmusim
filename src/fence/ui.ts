/**
 * Spray-can panel: palette (8 colours + a custom one), nozzle size, and the key hints. Shown while the can
 * is equipped. Its layout CSS is injected here; the panel look is the shared theme (.ui-panel, src/ui/theme.css). It sits above the pause overlay, so the
 * custom colour picker can be used after Esc frees the mouse.
 */
import { intToHex } from './core';

export const PALETTE: { name: string; c: number }[] = [
  { name: 'Carnegie red', c: 0xc41230 },
  { name: 'White', c: 0xf4f3ef },
  { name: 'Black', c: 0x161618 },
  { name: 'Gold', c: 0xf3c43a },
  { name: 'Blue', c: 0x2457c5 },
  { name: 'Green', c: 0x2f9e4b },
  { name: 'Purple', c: 0x7a3fb0 },
  { name: 'Orange', c: 0xf07c1e },
];
export const NOZZLES = [
  { name: 'fine', m: 0.03 },
  { name: 'medium', m: 0.06 },
  { name: 'wide', m: 0.11 },
  { name: 'fat cap', m: 0.18 },
];

const CSS = `
#fence-panel { position: fixed; left: 50%; bottom: 50px; transform: translateX(-50%); z-index: 40; display: flex; align-items: center;
  gap: 10px; padding: 12px 12px 6px; user-select: none; max-width: calc(100vw - 2 * var(--ui-mm-side)); flex-wrap: wrap; justify-content: center;
  font-size: var(--ui-fs-sm); }
#fence-panel[hidden] { display: none; }
#fence-panel .sw { width: 22px; height: 22px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.25); cursor: pointer; position: relative; padding: 0; }
#fence-panel .sw:hover { border-color: var(--ui-key); }
#fence-panel .sw.on { border-color: #fff; box-shadow: 0 0 0 2px var(--ui-accent); }
#fence-panel .sw small { position: absolute; left: 50%; top: -14px; transform: translateX(-50%); font: 400 13px/1 var(--ui-font); color: var(--ui-dim); }
#fence-panel .sw.on small { color: var(--ui-key); }
#fence-panel .custom { width: 22px; height: 22px; border-radius: 50%; overflow: hidden; border: 2px dashed rgba(255,255,255,0.45); position: relative; cursor: pointer; }
#fence-panel .custom.on { border-style: solid; border-color: #fff; box-shadow: 0 0 0 2px var(--ui-accent); }
#fence-panel .custom:focus-within { outline: 2px solid var(--ui-focus); outline-offset: 2px; }
#fence-panel .custom input { position: absolute; inset: -6px; width: 34px; height: 34px; border: 0; padding: 0; cursor: pointer; background: none; }
#fence-panel .sizes { display: flex; align-items: center; gap: 6px; padding-left: 8px; border-left: 1px solid var(--ui-sep); }
#fence-panel .sz { width: var(--d); height: var(--d); border-radius: 50%; background: var(--ui-text); opacity: 0.4; cursor: pointer; }
#fence-panel .sz.on { opacity: 1; background: var(--ui-key); }
#fence-panel .hint { color: var(--ui-muted); padding-left: 8px; border-left: 1px solid var(--ui-sep); white-space: nowrap; }
#fence-panel .net { color: var(--ui-dim); }
#fence-panel .hint.warn { color: var(--ui-warn); }
`;

const HINT = 'hold left mouse to spray | 1-9 colour | wheel or [ ] nozzle | P put the can away';

export interface PanelState { color: number; custom: number; size: number; online: boolean }

export class SprayPanel {
  readonly el: HTMLDivElement;
  private swatches: HTMLButtonElement[] = [];
  private custom: HTMLLabelElement;
  private input: HTMLInputElement;
  private sizes: HTMLSpanElement[] = [];
  private net: HTMLSpanElement;
  private hint: HTMLSpanElement;

  constructor(private onColor: (c: number, custom: boolean) => void, private onSize: (i: number) => void) {
    if (!document.getElementById('fence-css')) {
      const st = document.createElement('style');
      st.id = 'fence-css';
      st.textContent = CSS;
      document.head.appendChild(st);
    }
    const el = (this.el = document.createElement('div'));
    el.id = 'fence-panel';
    el.className = 'ui-panel';
    el.hidden = true;
    PALETTE.forEach((p, i) => {
      const b = document.createElement('button');
      b.className = 'sw';
      b.dataset.i = String(i);
      b.title = `${p.name} (${i + 1})`;
      b.style.background = intToHex(p.c);
      b.innerHTML = `<small>${i + 1}</small>`;
      b.addEventListener('click', (e) => { e.stopPropagation(); this.onColor(p.c, false); });
      this.swatches.push(b);
      el.appendChild(b);
    });
    this.custom = document.createElement('label');
    this.custom.className = 'custom';
    this.custom.title = 'Custom colour (9; Esc frees the mouse to pick)';
    this.input = document.createElement('input');
    this.input.type = 'color';
    this.input.addEventListener('input', () => this.onColor(parseInt(this.input.value.slice(1), 16), true));
    this.custom.addEventListener('click', (e) => e.stopPropagation());
    this.custom.appendChild(this.input);
    el.appendChild(this.custom);
    const sizes = document.createElement('div');
    sizes.className = 'sizes';
    NOZZLES.forEach((n, i) => {
      const s = document.createElement('span');
      s.className = 'sz';
      s.dataset.i = String(i);
      const px = 6 + i * 4;
      s.style.setProperty('--d', `${px}px`);
      s.title = `${n.name} nozzle ([ / ])`;
      s.addEventListener('click', (e) => { e.stopPropagation(); this.onSize(i); });
      this.sizes.push(s);
      sizes.appendChild(s);
    });
    el.appendChild(sizes);
    const hint = (this.hint = document.createElement('span'));
    hint.className = 'hint';
    hint.textContent = HINT;
    el.appendChild(hint);
    this.net = document.createElement('span');
    this.net.className = 'net';
    el.appendChild(this.net);
    document.body.appendChild(el);
  }

  set visible(v: boolean) { this.el.hidden = !v; }

  private aimOff: boolean | null = null;
  /** the can points at nothing paintable (no cursor ring): say where to look */
  setAim(onFence: boolean): void {
    if (this.aimOff === !onFence) return;
    this.aimOff = !onFence;
    this.hint.textContent = onFence ? HINT : "look at the Fence, within arm's reach (the ring shows where it paints) | P put the can away";
    this.hint.classList.toggle('warn', !onFence);
  }

  render(s: PanelState): void {
    PALETTE.forEach((p, i) => this.swatches[i].classList.toggle('on', p.c === s.color));
    const isCustom = !PALETTE.some((p) => p.c === s.color);
    this.custom.classList.toggle('on', isCustom);
    this.custom.style.background = intToHex(s.custom);
    this.input.value = intToHex(s.custom);
    this.sizes.forEach((el, i) => el.classList.toggle('on', i === s.size));
    this.net.textContent = s.online ? 'shared fence' : 'offline: paint stays on this computer';
  }

  dispose(): void { this.el.remove(); }
}
