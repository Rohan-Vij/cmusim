import type { BusMapSource, LiveBus } from '../npc/cars/buses';

/**
 * The buses on the maps (src/ui/minimap.ts): every bus under way as a small purple plate with its route number, on the full
 * map and on the corner minimap. They come from the traffic part, once that has loaded.
 */
const BUS = { edge: '#150d2b', plate: '#c9b8ff', text: '#140b2a' };
const FONT = '"VT323", ui-monospace, Consolas, monospace';
const LS = 'cmusim:map:buses';

export class BusMap {
  /** the plates on both maps */
  on: boolean;
  readonly button: HTMLButtonElement;
  private readonly find: () => BusMapSource | null | undefined;
  private readonly redraw: () => void;

  /** `find`: the traffic part's map source, null until it has loaded; `redraw`: the markers' canvas */
  constructor(find: () => BusMapSource | null | undefined, redraw: () => void, button: HTMLButtonElement) {
    this.find = find; this.redraw = redraw; this.button = button;
    let v: string | null = null;
    try { v = localStorage.getItem(LS); } catch { /* private mode */ }
    this.on = v !== '0';
    button.hidden = true;
  }

  toggle() {
    this.on = !this.on;
    try { localStorage.setItem(LS, this.on ? '1' : '0'); } catch { /* private mode */ }
    this.sync(); this.redraw();
  }

  /** the button: there once the traffic part is */
  sync() {
    this.button.hidden = !this.find();
    this.button.classList.toggle('on', this.on);
    this.button.setAttribute('aria-pressed', String(this.on));
  }

  private get list(): readonly LiveBus[] { return this.on ? this.find()?.live() ?? [] : []; }

  /** buses under way now */
  get live() { return this.list.length; }

  /** A plate per bus; `at`: metres to canvas units, W x H: the canvas, `u`: canvas units per CSS px, `size`: of the number, CSS px. Returns how many are on it. */
  draw(g: CanvasRenderingContext2D, at: (x: number, y: number) => [number, number], W: number, H: number, u: number, size: number): number {
    const list = this.list;
    if (!list.length) return 0;
    let n = 0;
    const h = size * u;
    g.save();
    g.font = `${Math.round(h)}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.strokeStyle = BUS.edge; g.lineWidth = 1.5 * u;
    for (const b of list) {
      const [x, y] = at(b.x, b.y);
      if (x < 0 || y < 0 || x > W || y > H) continue;
      const w = g.measureText(b.no).width + 6 * u;
      g.fillStyle = BUS.plate;
      g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, 3 * u); g.fill(); g.stroke();
      g.fillStyle = BUS.text; g.fillText(b.no, x, y + 0.5 * u);
      n++;
    }
    g.restore();
    return n;
  }
}
