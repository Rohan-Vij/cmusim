/**
 * The left thumbstick of the touch controls (src/ui/touch/index.ts): a floating stick that centres where the thumb
 * lands in the left part of the screen and rests, faded, in the bottom-left corner. Output on screen axes, -1..1:
 * `x` right, `y` down, a dead zone and a smooth ramp past it. `over` is the thumb pulled out past the ring (the owner
 * runs once it has been held there a moment, and shows that with the `over` class). `axis: 'x'` locks it to steering
 * (the buggy, races): the knob only slides sideways.
 *
 * DOM only, no game state: the owner feeds it pointer positions and reads x / y / over.
 */
const DEAD = 0.2;
/** the thumb this far out (x the ring's radius) counts as pulled past it */
const OVER = 1.18;

export class Thumbstick {
  readonly el: HTMLElement;
  private readonly knob: HTMLElement;
  x = 0;
  y = 0;
  over = false;
  /** the pointer holding it, -1 when free */
  id = -1;
  axis: 'xy' | 'x' = 'xy';
  private cx = 0;
  private cy = 0;
  private r = 60;

  constructor(parent: HTMLElement) {
    this.el = document.createElement('div');
    this.el.className = 't-stick';
    this.el.innerHTML = '<i class="t-knob"></i>';
    this.knob = this.el.firstElementChild as HTMLElement;
    parent.appendChild(this.el);
  }

  get active() { return this.id >= 0; }

  /** A thumb comes down at (px, py) (client px): the stick centres there, kept on screen. */
  start(id: number, px: number, py: number) {
    this.r = this.el.offsetWidth / 2 || 60;
    const r = this.r, box = (this.el.offsetParent as HTMLElement | null)?.getBoundingClientRect();
    const w = box?.width ?? innerWidth, h = box?.height ?? innerHeight;
    this.id = id;
    this.cx = Math.min(Math.max(px, r + 8), w - r - 8);
    this.cy = Math.min(Math.max(py, r + 8), h - r - 8);
    this.el.classList.add('on');
    this.el.style.left = `${this.cx - r}px`;
    this.el.style.top = `${this.cy - r}px`;
    this.el.style.bottom = 'auto';
    this.move(px, py);
  }

  move(px: number, py: number) {
    const r = this.r;
    let dx = (px - this.cx) / r, dy = this.axis === 'x' ? 0 : (py - this.cy) / r;
    const d = Math.hypot(dx, dy);
    this.over = d > OVER;
    if (d > 1) { dx /= d; dy /= d; }
    const m = Math.min(d, 1);
    // (dx, dy) is m long: a dead zone, then a ramp from 0 at its edge to 1 at the ring, along the same direction
    const k = m < DEAD ? 0 : (m - DEAD) / (1 - DEAD) / m;
    this.x = dx * k;
    this.y = dy * k;
    this.knob.style.transform = `translate(${dx * r}px, ${dy * r}px)`;
  }

  /** the thumb lifts (or the controls hide): back to rest */
  end() {
    this.id = -1;
    this.x = this.y = 0;
    this.over = false;
    this.el.classList.remove('on', 'over');
    this.el.style.left = this.el.style.top = this.el.style.bottom = '';
    this.knob.style.transform = '';
  }
}
