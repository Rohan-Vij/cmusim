import { HANDOFF_GREEN, type HandoffGrade, type HandoffZone } from './handoff';
import { BEAT_STEPS, isBeat, perfectFor, windowFor, type BeatGrade } from './rhythm';

/**
 * The push HUD: the stride beat meter and the hand-off prompt, stacked at the bottom centre over the controls strip,
 * where the racer looks while the pusher has the bar (src/race/session.ts drives both; src/race/rhythm.ts and
 * src/race/handoff.ts are the rules).
 *
 *  - #race-beat (a theme panel): a strip of the beats (every third footfall of the pusher) scrolling in from
 *    the right to the hit line as wide markers (each tinted by its grade once it's passed), the on-beat window and
 *    its perfect core drawn to scale around the line, the key to tap, the last beat's grade, the streak on the beat and the push it buys (the effort, as a %).
 *  - #race-ho: the hand-off prompt, the size of a callout's sub-line: the distance to the zone and the key while
 *    approaching, then (in it) a bar of the zone's thirds with the buggy's place on it, then the result.
 * The two strips are canvases redrawn each frame without allocating; the text only changes when its value does.
 */

const CSS = `
#race-beat { position: fixed; left: 50%; bottom: 48px; transform: translateX(-50%); z-index: 18; pointer-events: none; box-sizing: border-box;
  width: 316px; padding: 5px 10px 7px; display: grid; gap: 3px; font-variant-numeric: tabular-nums; }
#race-beat[hidden], #race-ho[hidden], #race-ho .rho-zone[hidden], #race-ho .rho-text[hidden] { display: none; }
#race-beat .rb-k { display: flex; align-items: center; gap: 8px; height: 18px; line-height: 18px; font-size: var(--ui-fs-sm);
  color: var(--ui-dim); letter-spacing: .1em; text-transform: uppercase; white-space: nowrap; }
#race-beat .rb-k kbd { letter-spacing: 0; }
#race-beat .rb-grade { flex: 1; text-align: center; font-size: 19px; letter-spacing: .14em; color: var(--ui-muted); }
#race-beat .rb-grade[data-g=perfect] { color: #ffe066; text-shadow: 0 0 10px rgba(255, 224, 102, .55); }
#race-beat .rb-grade[data-g=good] { color: var(--ui-good); }
#race-beat .rb-grade[data-g=off], #race-beat .rb-grade[data-g=miss] { color: var(--ui-bad); }
#race-beat .rb-streak { min-width: 34px; text-align: right; color: var(--ui-key); letter-spacing: .04em; text-transform: none; }
#race-beat .rb-push { min-width: 70px; text-align: right; color: var(--ui-bright); letter-spacing: .04em; }
#race-beat .rb-push[data-lvl=hi] { color: var(--ui-good); }
#race-beat .rb-push[data-lvl=lo] { color: var(--ui-bad); }
#race-beat canvas { display: block; width: 296px; height: 26px; }
#race-ho { position: fixed; left: 50%; bottom: calc(48px + 66px + 8px); transform: translateX(-50%); z-index: 19; pointer-events: none;
  display: grid; justify-items: center; gap: 5px; text-align: center; white-space: nowrap; }
#race-ho .rho-text { font-size: clamp(19px, 2.3vw, 28px); line-height: 1.1; color: var(--ui-key); }
#race-ho .rho-text b { font-weight: 400; color: var(--ui-bright); letter-spacing: .08em; margin-right: 10px; }
#race-ho .rho-text kbd { font-size: .8em; vertical-align: 2px; }
#race-ho[data-kind=perfect] .rho-text b { color: #4fe07f; }
#race-ho[data-kind=good] .rho-text b { color: #ffc24d; }
#race-ho[data-kind=bad] .rho-text b { color: var(--ui-bad); }
#race-ho[data-kind=bad] .rho-text { border-left-color: var(--ui-bad); }
#race-ho .rho-qte { display: flex; align-items: center; gap: 10px; }
#race-ho .rho-qte[hidden] { display: none; }
#race-ho .rho-key { position: relative; width: 56px; height: 56px; display: grid; place-items: center; }
#race-ho .rho-key canvas { position: absolute; inset: 0; width: 56px; height: 56px; }
#race-ho .rho-key kbd { position: relative; font-size: 22px; min-width: 34px; height: 34px; line-height: 34px; padding: 0; text-align: center;
  border-radius: var(--ui-r); transition: background .08s, color .08s, transform .08s; }
#race-ho[data-st=wait] .rho-key kbd { opacity: .55; }
#race-ho[data-st=go] .rho-key kbd { background: #ffc24d; color: #0c0607; }
#race-ho[data-st=now] .rho-key kbd { background: #4fe07f; color: #0c0607; animation: rho-pulse .32s ease-in-out infinite alternate; box-shadow: 0 0 18px rgba(79, 224, 127, .8); }
#race-ho[data-st=late] .rho-key kbd, #race-ho[data-st=soon] .rho-key kbd { background: var(--ui-bad); color: #0c0607; }
#race-ho[data-st=now] .rho-text b { color: #4fe07f; }
#race-ho[data-st=go] .rho-text b { color: #ffc24d; }
#race-ho[data-st=late] .rho-text b, #race-ho[data-st=soon] .rho-text b { color: var(--ui-bad); }
#race-ho .rho-text .best { color: #4fe07f; }
@keyframes rho-pulse { from { transform: scale(1); } to { transform: scale(1.18); } }
#race-ho canvas.rho-zone { display: block; width: 300px; height: 22px; }
@media (max-width: 640px) {
  #race-beat { width: min(316px, calc(100vw - 2 * var(--ui-gap))); }
  #race-beat canvas { width: 100%; }
}
`;

/** px between beats (the strides the racer taps) on the strip, the hit line's x and a beat marker's width (css px) */
const BEAT_PX = 112, HIT_X = 56, MARK_W = 12;
const BEAT_W = 296, BEAT_H = 26, ZONE_W = 300, ZONE_H = 22, KEY_PX = 56;
/** the zone bar's lead-in before the zone's first line and its run-out after the last (x the zone's length) */
const LEAD = 0.75, TAIL = 0.08;
/** how long a grade / tap flash stays lit (s) */
const FLASH = 0.35;
const GRADE_TEXT: Record<BeatGrade, string> = { perfect: 'PERFECT', good: 'GOOD', off: 'OFF BEAT', miss: 'MISS' };
const GRADE_CODE: Record<BeatGrade, number> = { perfect: 1, good: 2, off: 3, miss: 4 };
const COLOURS = ['rgba(241, 238, 232, .85)', '#ffe066', '#8be8b0', '#ff7a8a', '#ff7a8a'];
/** the hand-off beat on the meter, the zone's green and the prompt's "now" */
const HO_GREEN = '#4fe07f';

export interface BeatView {
  /** the stride clock's steps (a footfall at each whole step) and the time (s) */
  step: number;
  t: number;
  effort: number;
  streak: number;
  lastGrade: BeatGrade | null;
  lastAt: number;
  lastTap: number;
  /** s between beats now (draws the on-beat window to scale) */
  interval: number;
  /** the tap was on the beat (flash bright) */
  tapOnBeat: boolean;
  /** the hand-off beat (its stride step: the first beat landing in a zone's green), drawn green and tall; null = none */
  handoffStep: number | null;
}

export class PushHud {
  readonly beat: HTMLElement;
  readonly ho: HTMLElement;
  private readonly beatCtx: CanvasRenderingContext2D | null;
  private readonly zoneCtx: CanvasRenderingContext2D | null;
  private readonly zoneCanvas: HTMLCanvasElement;
  private readonly ringCtx: CanvasRenderingContext2D | null;
  private readonly qte: HTMLElement;
  private readonly keyEl: HTMLElement;
  private readonly gradeEl: HTMLElement;
  private readonly streakEl: HTMLElement;
  private readonly pushEl: HTMLElement;
  private readonly hoText: HTMLElement;
  /** grades of recent footfalls by step (ring of 8: code 0 = not graded) */
  private readonly grades = new Int8Array(8);
  private readonly gradeStep = new Int32Array(8).fill(-99);
  private last = { grade: '', streak: -1, push: -1 };
  private dpr = 1;

  constructor() {
    if (!document.getElementById('race-push-style')) {
      const st = document.createElement('style');
      st.id = 'race-push-style';
      st.textContent = CSS;
      document.head.appendChild(st);
    }
    this.beat = document.createElement('div');
    this.beat.id = 'race-beat';
    this.beat.className = 'ui-panel';
    this.beat.hidden = true;
    this.beat.innerHTML = '<div class="rb-k"><span><kbd>W</kbd> on the beat</span><span class="rb-grade"></span><span class="rb-streak"></span><span class="rb-push"></span></div><canvas></canvas>';
    this.ho = document.createElement('div');
    this.ho.id = 'race-ho';
    this.ho.hidden = true;
    this.ho.setAttribute('role', 'status');
    this.ho.innerHTML = '<div class="ui-panel ui-toast rho-text"></div><div class="rho-qte"><div class="rho-key"><canvas></canvas><kbd>F</kbd></div><canvas class="rho-zone"></canvas></div>';
    document.body.append(this.beat, this.ho);
    this.gradeEl = this.beat.querySelector('.rb-grade')!;
    this.streakEl = this.beat.querySelector('.rb-streak')!;
    this.pushEl = this.beat.querySelector('.rb-push')!;
    this.hoText = this.ho.querySelector('.rho-text')!;
    this.dpr = Math.min(2, Math.max(1, globalThis.devicePixelRatio || 1));
    const bc = this.beat.querySelector('canvas')!;
    bc.width = Math.round(BEAT_W * this.dpr); bc.height = Math.round(BEAT_H * this.dpr);
    this.beatCtx = bc.getContext('2d');
    this.qte = this.ho.querySelector('.rho-qte')!;
    this.keyEl = this.ho.querySelector('.rho-key kbd')!;
    this.zoneCanvas = this.ho.querySelector('canvas.rho-zone')!;
    this.zoneCanvas.width = Math.round(ZONE_W * this.dpr); this.zoneCanvas.height = Math.round(ZONE_H * this.dpr);
    this.zoneCtx = this.zoneCanvas.getContext('2d');
    const rc = this.ho.querySelector<HTMLCanvasElement>('.rho-key canvas')!;
    rc.width = rc.height = Math.round(KEY_PX * this.dpr);
    this.ringCtx = rc.getContext('2d');
  }

  /** forget the footfall grades (a new run) */
  reset() {
    this.grades.fill(0);
    this.gradeStep.fill(-99);
    this.showBeat(false);
    this.hideHandoff();
  }

  /** a footfall (the stride clock's whole step `k`) was graded */
  mark(k: number, g: BeatGrade) {
    this.grades[k & 7] = GRADE_CODE[g];
    this.gradeStep[k & 7] = k;
  }

  showBeat(on: boolean) { if (this.beat.hidden === on) this.beat.hidden = !on; }

  drawBeat(v: BeatView) {
    if (this.beat.hidden) return;
    // the text: the last grade while fresh, the streak, the push
    const fresh = v.t - v.lastAt < FLASH * 2;
    const g = fresh && v.lastGrade ? v.lastGrade : '';
    if (g !== this.last.grade) {
      this.last.grade = g;
      this.gradeEl.dataset.g = g;
      this.gradeEl.textContent = g ? GRADE_TEXT[g] : '';
    }
    const streak = v.streak >= 2 ? v.streak : 0;
    if (streak !== this.last.streak) { this.last.streak = streak; this.streakEl.textContent = streak ? `x${streak}` : ''; }
    const push = Math.round(v.effort * 100);
    if (push !== this.last.push) {
      this.last.push = push;
      this.pushEl.textContent = `push ${push}%`;
      this.pushEl.dataset.lvl = push >= 100 ? 'hi' : push < 80 ? 'lo' : '';
    }
    const ctx = this.beatCtx;
    if (!ctx) return;
    const d = this.dpr;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, BEAT_W, BEAT_H);
    const mid = BEAT_H / 2;
    // the track
    ctx.fillStyle = 'rgba(255, 107, 126, .28)';
    ctx.fillRect(0, mid - 0.5, BEAT_W, 1);
    // the on-beat window around the hit line, at the current spacing
    const iv = Math.max(0.05, v.interval);
    const win = (windowFor(iv) / iv) * BEAT_PX, pw = (perfectFor(iv) / iv) * BEAT_PX;
    ctx.fillStyle = 'rgba(196, 18, 48, .22)';
    ctx.fillRect(HIT_X - win, 2, 2 * win, BEAT_H - 4);
    // the perfect core
    ctx.fillStyle = 'rgba(255, 224, 102, .16)';
    ctx.fillRect(HIT_X - pw, 2, 2 * pw, BEAT_H - 4);
    // the beats (every third footfall): from one behind the hit line to the right edge
    const k0 = Math.floor(v.step) - BEAT_STEPS;
    for (let k = k0; k <= k0 + 4 * BEAT_STEPS; k++) {
      if (!isBeat(k)) continue;
      const x = HIT_X + ((k - v.step) / BEAT_STEPS) * BEAT_PX;
      if (x < -MARK_W || x > BEAT_W + MARK_W) continue;
      const past = k <= v.step;
      const code = this.gradeStep[k & 7] === k ? this.grades[k & 7] : 0;
      ctx.globalAlpha = past ? Math.max(0, 1 - ((v.step - k) / BEAT_STEPS) * 1.2) : Math.min(1, 1.15 - (x - HIT_X) / (BEAT_W - HIT_X));
      // the hand-off beat: green, full height, wider (tapping it on the beat hands off)
      const ho = k === v.handoffStep && !code;
      if (ho) ctx.globalAlpha = Math.max(ctx.globalAlpha, 0.9);
      ctx.fillStyle = ho ? HO_GREEN : COLOURS[code];
      const h = ho ? BEAT_H : 20, mw = ho ? MARK_W + 6 : MARK_W, x0 = Math.round(x - mw / 2), y0 = mid - h / 2, r = 3;
      ctx.beginPath();
      ctx.moveTo(x0 + r, y0); ctx.arcTo(x0 + mw, y0, x0 + mw, y0 + h, r); ctx.arcTo(x0 + mw, y0 + h, x0, y0 + h, r);
      ctx.arcTo(x0, y0 + h, x0, y0, r); ctx.arcTo(x0, y0, x0 + mw, y0, r); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;
    // the hit line: flashes on a tap (bright on the beat, red off it) and in the grade's colour
    const tapAge = v.t - v.lastTap, gradeAge = v.t - v.lastAt;
    let col = 'rgba(255, 107, 126, .9)', w = 2;
    if (gradeAge < FLASH && v.lastGrade) { col = COLOURS[GRADE_CODE[v.lastGrade]]; w = 3; }
    if (tapAge < FLASH * 0.5) { col = v.tapOnBeat ? '#ffffff' : '#ff7a8a'; w = 4; }
    ctx.fillStyle = col;
    ctx.fillRect(HIT_X - w / 2, 0, w, BEAT_H);
  }

  /** hide the hand-off prompt */
  hideHandoff() {
    if (!this.ho.hidden) this.ho.hidden = true;
    this.hoMode = 0;
  }

  /** a hand-off's result (shown until hidden or replaced) */
  handoffResult(g: HandoffGrade, title: string, sub: string) {
    this.hoMode = 3;
    this.ho.dataset.kind = g === 'perfect' ? 'perfect' : g === 'good' ? 'good' : 'bad';
    this.ho.dataset.st = '';
    this.hoText.innerHTML = `<b>${title}</b>${sub}`;
    this.hoText.hidden = false;
    this.qte.hidden = true;
    this.ho.hidden = false;
  }

  /**
   * The hand-off prompt, from HANDOFF_PROMPT m out to the hand-off: the stride key's badge (the hand-off is a stride
   * on a green beat: handoff.ts) whose ring closes onto it as the green comes, lit green while a beat there would hand
   * off, and a bar of the lead-in and the zone (its first sixth, the green, its last sixth) with the buggy's place
   * sliding along it. The meter marks the beat to hit (BeatView.handoffStep). No text: the colours say when.
   */
  handoffPrompt(zone: HandoffZone, s: number, key: string, _t = 0) {
    const inside = s >= zone.a;
    const u = (s - zone.a) / zone.length;
    const st = !inside || u < HANDOFF_GREEN[0] ? 'wait' : u <= HANDOFF_GREEN[1] ? 'now' : 'late';
    // metres to the green, whole metres while approaching
    const m = Math.max(0, Math.ceil(zone.a + HANDOFF_GREEN[0] * zone.length - s));
    if (this.hoMode !== (inside ? 2 : 1) || st !== this.hoSt || (st === 'wait' && m !== this.hoM)) {
      this.hoMode = inside ? 2 : 1;
      this.hoSt = st;
      this.hoM = m;
      this.ho.dataset.kind = '';
      this.ho.dataset.st = st;
      this.keyEl.textContent = key;
      // no instruction text over the minigame: the bar, the badge and its ring say when
      this.hoText.hidden = true;
      this.qte.hidden = false;
    }
    this.ho.hidden = false;
    this.drawZone(zone, s);
    this.drawRing(zone, s, st);
  }

  /** what the prompt shows: 0 nothing, 1 approaching, 2 in the zone, 3 a result */
  get handoffShown(): number { return this.ho.hidden ? 0 : this.hoMode; }
  private hoMode = 0;
  private hoM = -1;
  private hoSt = '';

  /** the bar: a lead-in, then the zone: its first sixth (dim: strides only), the green, the last sixth (red: too late), and the buggy's marker */
  private drawZone(zone: HandoffZone, s: number) {
    const ctx = this.zoneCtx;
    if (!ctx) return;
    const d = this.dpr, W = ZONE_W, H = ZONE_H, pad = 8, w = W - 2 * pad;
    const L = zone.length, span = L * (1 + LEAD + TAIL), x0 = pad + (LEAD * L / span) * w, zw = (L / span) * w;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(12, 6, 7, .82)';
    ctx.fillRect(0, 4, W, H - 8);
    // the lead-in: a dim track with chevrons pointing at the zone
    ctx.fillStyle = 'rgba(241, 238, 232, .18)';
    ctx.fillRect(pad, H / 2 - 1, x0 - pad - 2, 2);
    for (let x = pad + 6; x < x0 - 8; x += 14) {
      ctx.beginPath(); ctx.moveTo(x, H / 2 - 4); ctx.lineTo(x + 4, H / 2); ctx.lineTo(x, H / 2 + 4); ctx.closePath(); ctx.fill();
    }
    const seg = (i: number, n: number, col: string) => { ctx.fillStyle = col; ctx.fillRect(x0 + (i * zw) / 6 + 1, 6, (n * zw) / 6 - 2, H - 12); };
    seg(0, 1, 'rgba(241, 238, 232, .25)'); seg(1, 4, HO_GREEN); seg(5, 1, 'rgba(255, 122, 138, .6)');
    // the buggy: clamped to the bar's left end while further out
    const u = Math.max(0, Math.min(1, (s - (zone.a - LEAD * L)) / span));
    const x = pad + u * w;
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(Math.round(x) - 1.5, 0, 3, H);
    ctx.beginPath(); ctx.moveTo(x - 5, 0); ctx.lineTo(x + 5, 0); ctx.lineTo(x, 5); ctx.closePath(); ctx.fill();
  }

  /** the key's ring: closes onto the key at the zone's centre, coloured by what a press would get now */
  private drawRing(zone: HandoffZone, s: number, st: string) {
    const ctx = this.ringCtx;
    if (!ctx) return;
    const d = this.dpr, c = KEY_PX / 2, r0 = 19, r1 = 27;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, KEY_PX, KEY_PX);
    // the target circle at the key
    ctx.lineWidth = 2;
    ctx.strokeStyle = 'rgba(79, 224, 127, .45)';
    ctx.beginPath(); ctx.arc(c, c, r0, 0, Math.PI * 2); ctx.stroke();
    // closes onto the key at the green's first line
    const g0 = zone.a + HANDOFF_GREEN[0] * zone.length;
    const k = Math.max(0, Math.min(1, (g0 - s) / (zone.length * (HANDOFF_GREEN[0] + LEAD))));
    if (s > zone.a + HANDOFF_GREEN[1] * zone.length) return; // past the green: the ring has closed
    ctx.lineWidth = 3;
    ctx.strokeStyle = st === 'now' ? HO_GREEN : st === 'late' ? '#ff7a8a' : 'rgba(241, 238, 232, .8)';
    ctx.beginPath(); ctx.arc(c, c, r0 + (r1 - r0) * k, 0, Math.PI * 2); ctx.stroke();
  }

  dispose() {
    this.beat.remove();
    this.ho.remove();
  }
}
