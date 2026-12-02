import type { Cut } from './timeline';

/**
 * The preview's scrub bar and status line (DOM; never part of a captured frame). Shots are blocks sized by
 * duration; click or drag anywhere on the bar to scrub. Styled like the loading screen (VT323, red phosphor).
 */
export class PreviewBar {
  readonly root = document.createElement('div');
  private readonly bar = document.createElement('div');
  private readonly head = document.createElement('div');
  private readonly line = document.createElement('div');
  private readonly help = document.createElement('div');
  private cut: Cut | null = null;
  private text = '';

  constructor(private readonly onScrub: (t: number) => void) {
    const r = this.root;
    r.id = 'cinematic-bar';
    Object.assign(r.style, {
      position: 'fixed', left: '0', right: '0', bottom: '0', zIndex: '40', padding: '6px 12px 8px',
      background: 'rgba(10,2,3,0.82)', color: '#ff6b7e', font: '18px/1.2 "VT323", ui-monospace, Consolas, monospace',
      userSelect: 'none',
    } satisfies Partial<CSSStyleDeclaration>);
    Object.assign(this.bar.style, { position: 'relative', height: '22px', margin: '4px 0', cursor: 'pointer', background: '#1a0508' });
    Object.assign(this.head.style, { position: 'absolute', top: '-3px', bottom: '-3px', width: '2px', background: '#fff', pointerEvents: 'none' });
    Object.assign(this.help.style, { color: '#a8394a', fontSize: '16px' });
    this.help.textContent = '[space] play  [←/→] frame  [shift+←/→] 1 s  [PgUp/PgDn] shot  [1-9] shot N  [Home/End] shot start/end  ' +
      '[X] letterbox  [O] guides  [C] free camera  [K] keyframe → console  [H] hide';
    this.bar.appendChild(this.head);
    r.append(this.line, this.bar, this.help);
    let dragging = false;
    const scrub = (e: PointerEvent) => {
      if (!this.cut) return;
      const b = this.bar.getBoundingClientRect();
      this.onScrub(Math.min(Math.max((e.clientX - b.left) / b.width, 0), 1) * this.cut.duration);
    };
    this.bar.addEventListener('pointerdown', (e) => { dragging = true; this.bar.setPointerCapture(e.pointerId); scrub(e); e.stopPropagation(); });
    this.bar.addEventListener('pointermove', (e) => { if (dragging) scrub(e); });
    this.bar.addEventListener('pointerup', () => { dragging = false; });
    document.body.appendChild(r);
  }

  setCut(cut: Cut) {
    this.cut = cut;
    for (const el of [...this.bar.querySelectorAll('.cin-seg')]) el.remove();
    cut.entries.forEach((e, i) => {
      const seg = document.createElement('div');
      seg.className = 'cin-seg';
      Object.assign(seg.style, {
        position: 'absolute', top: '0', bottom: '0', left: `${(e.start / cut.duration) * 100}%`, width: `${(e.dur / cut.duration) * 100}%`,
        borderLeft: i ? '1px solid #ff2b47' : 'none', color: '#a8394a', fontSize: '15px', overflow: 'hidden', whiteSpace: 'nowrap',
        padding: '2px 4px', boxSizing: 'border-box', background: e.shot.placeholder ? 'repeating-linear-gradient(135deg, #2a0a10 0 6px, #1a0508 6px 12px)' : 'none',
      } satisfies Partial<CSSStyleDeclaration>);
      seg.textContent = `${i + 1} ${e.shot.id}`;
      seg.title = `${e.shot.title}${e.shot.placeholder ? `\nplaceholder: ${e.shot.placeholder}` : ''}`;
      this.bar.insertBefore(seg, this.head);
    });
  }

  update(t: number, status: string) {
    if (this.cut) this.head.style.left = `${(t / this.cut.duration) * 100}%`;
    if (status !== this.text) { this.text = status; this.line.textContent = status; }
  }

  set hidden(v: boolean) { this.root.hidden = v; }
  get hidden() { return this.root.hidden === true; }

  dispose() { this.root.remove(); }
}
