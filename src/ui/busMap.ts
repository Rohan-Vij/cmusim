import type { BusMapSource } from '../npc/cars/buses';

/**
 * The bus routes on the maps (src/ui/minimap.ts): on the full map their streets as one line with the route numbers beside
 * it, every bus as a small plate with its number, and a legend whose numbers pick out one route with its stops. The corner
 * minimap only gets the plates' little cousins, dots. Everything comes from the traffic part, once that has loaded.
 */
const BUS = { line: '#a48bff', edge: '#150d2b', plate: '#c9b8ff', text: '#140b2a', label: '#ddd2ff' };
const FONT = '"VT323", ui-monospace, Consolas, monospace';
const LS = 'cmusim:map:buses';

/** 61A 61B 61C 61D 71A -> 61A-D 71A */
export function shorten(numbers: string[]): string {
  const out: string[] = [];
  for (let i = 0; i < numbers.length;) {
    const m = /^(\d+)([A-Z])$/.exec(numbers[i]);
    let k = i + 1;
    while (m && k < numbers.length && numbers[k] === m[1] + String.fromCharCode(m[2].charCodeAt(0) + k - i)) k++;
    if (k - i >= 3) { out.push(`${numbers[i]}-${numbers[k - 1].slice(-1)}`); i = k; } else out.push(numbers[i++]);
  }
  return out.join(' ');
}

interface Route { no: string; name: string; ends: string[]; paths: string[]; line: Path2D }
interface Tag { x: number; y: number; text: string; run: number }

/** the numbers beside the lines: each stretch with its own set of routes gets one, in the middle of its longest run */
export function tags(routes: { no: string; paths: string[] }[], line: (path: string) => number[]): Tag[] {
  const paths = new Map<string, number[]>();
  for (const r of routes) for (const p of r.paths) if (!paths.has(p)) paths.set(p, line(p));
  const near = (x: number, y: number) => {
    const on = new Set<string>();
    for (const [p, l] of paths) for (let i = 0; i < l.length; i += 2) if ((l[i] - x) ** 2 + (l[i + 1] - y) ** 2 < 22 * 22) { on.add(p); break; }
    return shorten(routes.filter((r) => r.paths.some((p) => on.has(p))).map((r) => r.no));
  };
  const best = new Map<string, Tag>();
  for (const l of paths.values()) {
    let text = '', from = 0;
    const close = (to: number) => {
      const run = (to - from) * 6, m = ((from + to) >> 1) * 2, old = best.get(text);
      if (text && run > 60 && (!old || old.run < run)) best.set(text, { x: l[m], y: l[m + 1], text, run });
    };
    for (let i = 0; i < l.length / 2; i += 4) {
      const t = near(l[i * 2], l[i * 2 + 1]);
      if (t !== text) { close(i); text = t; from = i; }
    }
    close(l.length / 2 - 1);
  }
  return [...best.values()].sort((a, b) => b.run - a.run);
}

export class BusMap {
  /** lines, plates and legend on the full map */
  on: boolean;
  readonly legend: HTMLDivElement;
  readonly button: HTMLButtonElement;
  private source: BusMapSource | null = null;
  private routes: Route[] = [];
  private tags: Tag[] = [];
  private picked = '';
  private readonly find: () => BusMapSource | null | undefined;
  private readonly redraw: () => void;

  /** `find`: the traffic part's map source, null until it has loaded; `redraw`: the markers' canvas */
  constructor(find: () => BusMapSource | null | undefined, redraw: () => void, button: HTMLButtonElement, legend: HTMLDivElement) {
    this.find = find; this.redraw = redraw; this.button = button; this.legend = legend;
    let v: string | null = null;
    try { v = localStorage.getItem(LS); } catch { /* private mode */ }
    this.on = v !== '0';
    button.hidden = legend.hidden = true;
    // above the footer, however many lines that takes (four on a phone)
    const foot = legend.nextElementSibling as HTMLElement | null;
    if (foot) new ResizeObserver(() => { if (foot.offsetHeight) legend.style.bottom = `${foot.offsetHeight + 16}px`; }).observe(foot);
    legend.addEventListener('click', (e) => {
      const no = (e.target as HTMLElement).closest('button')?.dataset.bus;
      if (no === undefined) return;
      e.stopPropagation();
      this.pick(no === this.picked ? '' : no);
    });
  }

  toggle() {
    this.on = !this.on;
    try { localStorage.setItem(LS, this.on ? '1' : '0'); } catch { /* private mode */ }
    this.sync(); this.redraw();
  }

  private pick(no: string) { this.picked = no; this.sync(); this.redraw(); }

  /** while the full map is open: fetches the routes once the traffic part is there */
  load() {
    if (!this.source) {
      const s = this.find();
      if (!s) return;
      this.source = s;
      this.routes = s.routes().map((r) => {
        const line = new Path2D();
        for (const p of r.paths) { const l = s.line(p); for (let i = 0; i < l.length; i += 2) if (i) line.lineTo(l[i], l[i + 1]); else line.moveTo(l[0], l[1]); }
        return { ...r, line };
      });
      this.tags = tags(this.routes, (p) => s.line(p));
      const list = this.legend.appendChild(document.createElement('div'));
      list.className = 'mmf-bus-list';
      for (const r of this.routes) {
        const b = list.appendChild(document.createElement('button'));
        b.dataset.bus = r.no; b.textContent = r.no; b.title = r.name;
      }
      this.legend.appendChild(document.createElement('small'));
      this.sync(); this.redraw();
    }
  }

  /** button, legend and its line of text (how often a route runs changes with the hour) */
  sync() {
    this.button.hidden = !this.source;
    this.button.classList.toggle('on', this.on);
    this.button.setAttribute('aria-pressed', String(this.on));
    this.legend.hidden = !this.source || !this.on;
    if (!this.source) return;
    for (const b of this.legend.querySelectorAll('button')) { const on = b.dataset.bus === this.picked; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); }
    const r = this.routes.find((q) => q.no === this.picked), n = r ? this.source.every(r.no) : 0;
    this.legend.querySelector('small')!.textContent = r ? `${r.no} ${r.name}: ${r.ends.join(' / ')} | ${n ? `about every ${Math.round(n)} min now` : 'not running now'}` : 'bus routes: pick a number';
  }

  /** buses under way now */
  get live() { return this.on ? this.find()?.live().length ?? 0 : 0; }

  /** Lines, stops, numbers and buses; `fx`, `fy`: metres to CSS px, `world`: sets the canvas to metres (y north). Returns the buses drawn. */
  drawFull(g: CanvasRenderingContext2D, k: number, fx: (x: number) => number, fy: (y: number) => number, W: number, H: number, world: () => void): number {
    const s = this.source;
    if (!s || !this.on) return 0;
    const pick = this.routes.find((r) => r.no === this.picked);
    g.save();
    world();
    g.lineJoin = g.lineCap = 'round';
    const lines = (list: Route[], width: number, alpha: number) => {
      g.globalAlpha = alpha;
      for (const pass of [0, 1]) {
        g.strokeStyle = pass ? BUS.line : BUS.edge; g.lineWidth = (pass ? width : width + 2) / k;
        const done = new Set<string>();
        for (const r of list) { const key = r.paths.join(); if (!done.has(key)) { done.add(key); g.stroke(r.line); } }
      }
    };
    lines(this.routes, 2, pick ? 0.35 : 0.9);
    if (pick) lines([pick], 4, 1);
    g.restore();
    g.save();
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    const text = (t: string, x: number, y: number) => { g.lineWidth = 3; g.strokeStyle = 'rgba(10, 5, 20, 0.92)'; g.strokeText(t, x, y); g.fillStyle = BUS.label; g.fillText(t, x, y); };
    const boxes: number[] = [];
    const free = (x: number, y: number, w: number, h: number) => {
      const a = x - w / 2, b = y - h / 2;
      if (a < 0 || b < 44 || a + w > W || b + h > H) return false;
      for (let i = 0; i < boxes.length; i += 4) if (a < boxes[i + 2] && a + w > boxes[i] && b < boxes[i + 3] && b + h > boxes[i + 1]) return false;
      boxes.push(a, b, a + w, b + h);
      return true;
    };
    if (pick) {
      g.font = `15px ${FONT}`;
      const seen = new Set<string>();
      for (const p of pick.paths) for (const q of s.stops(p)) {
        const x = fx(q.x), y = fy(q.y);
        g.beginPath(); g.arc(x, y, 3.5, 0, Math.PI * 2); g.fillStyle = '#fff'; g.fill(); g.lineWidth = 1.5; g.strokeStyle = BUS.edge; g.stroke();
        if (k > 1.3 && !seen.has(q.name) && free(x, y - 13, g.measureText(q.name).width + 4, 14)) { seen.add(q.name); text(q.name, x, y - 13); }
      }
    } else {
      g.font = `15px ${FONT}`;
      for (const t of this.tags) {
        const x = fx(t.x), y = fy(t.y) - 13, w = g.measureText(t.text).width + 6;
        if (t.run * k < 40 || !free(x, y, w, 15)) continue;
        // on a plate of its own: the names of buildings run under it
        g.fillStyle = 'rgba(20, 11, 42, 0.88)'; g.fillRect(x - w / 2, y - 7.5, w, 15);
        text(t.text, x, y);
      }
    }
    let n = 0;
    g.font = `14px ${FONT}`;
    for (const b of s.live()) {
      const x = fx(b.x), y = fy(b.y);
      if (x < -20 || y < -20 || x > W + 20 || y > H + 20) continue;
      const w = g.measureText(b.no).width + 6;
      g.globalAlpha = pick && pick.no !== b.no ? 0.45 : 1;
      g.fillStyle = BUS.plate; g.strokeStyle = BUS.edge; g.lineWidth = 1.5;
      g.beginPath(); g.roundRect(x - w / 2, y - 7, w, 14, 3); g.fill(); g.stroke();
      g.fillStyle = BUS.text; g.fillText(b.no, x, y + 0.5);
      n++;
    }
    g.restore();
    return n;
  }

  /** a dot per bus on the corner minimap (S: its size, device px); returns how many are on it */
  drawMini(g: CanvasRenderingContext2D, toScreen: (x: number, y: number) => [number, number], S: number, dpr: number): number {
    const list = this.find()?.live();
    let n = 0;
    if (!list || !this.on) return 0;
    g.fillStyle = BUS.plate; g.strokeStyle = BUS.edge; g.lineWidth = dpr;
    for (const b of list) {
      const [x, y] = toScreen(b.x, b.y);
      if (x < 0 || y < 0 || x > S || y > S) continue;
      g.beginPath(); g.rect(x - 2.5 * dpr, y - 2.5 * dpr, 5 * dpr, 5 * dpr); g.fill(); g.stroke();
      n++;
    }
    return n;
  }
}
