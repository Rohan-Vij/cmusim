import type { HandoffGrade, HandoffZone } from './handoff';
import { RHYTHM, type BeatGrade } from './rhythm';

/**
 * The push HUD: the stride beat meter and the hand-off prompt, stacked at the bottom centre over the controls strip,
 * where the racer looks while the pusher has the bar (src/race/session.ts drives both; src/race/rhythm.ts and
 * src/race/handoff.ts are the rules).
 *
 *  - #race-beat (a theme panel): a strip of the pusher's footfalls scrolling in from the right to the hit line (tall
 *    ticks the left foot, short the right; each tinted by its grade once it's passed), the key to tap, the last
 *    footfall's grade, the streak on the beat and the push it buys (the effort, as a %).
 *  - #race-ho: the hand-off prompt, the size of a callout's sub-line: the distance to the zone and the key while
 *    approaching, then (in it) a bar of the zone's thirds with the buggy's place on it, then the result.
 * The two strips are canvases redrawn each frame without allocating; the text only changes when its value does.
 */

const CSS = `
#race-beat { position: fixed; left: 50%; bottom: 48px; transform: translateX(-50%); z-index: 18; pointer-events: none; box-sizing: border-box;
  width: 316px; padding: 5px 10px 7px; display: grid; gap: 3px; font-variant-numeric: tabular-nums; }
#race-beat[hidden], #race-ho[hidden], #race-ho .rho-zone[hidden] { display: none; }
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
#race-ho[data-kind=perfect] .rho-text b { color: #ffe066; }
#race-ho[data-kind=good] .rho-text b { color: var(--ui-good); }
#race-ho[data-kind=bad] .rho-text b { color: var(--ui-bad); }
#race-ho[data-kind=bad] .rho-text { border-left-color: var(--ui-bad); }
#race-ho canvas { display: block; width: 240px; height: 16px; }
@media (max-width: 640px) {
  #race-beat { width: min(316px, calc(100vw - 2 * var(--ui-gap))); }
  #race-beat canvas { width: 100%; }
}
`;

/** px between footfalls on the strip, and the hit line's x (css px) */
const STEP_PX = 64, HIT_X = 64;
const BEAT_W = 296, BEAT_H = 26, ZONE_W = 240, ZONE_H = 16;
/** how long a grade / tap flash stays lit (s) */
const FLASH = 0.35;
const GRADE_TEXT: Record<BeatGrade, string> = { perfect: 'PERFECT', good: 'GOOD', off: 'OFF BEAT', miss: 'MISS' };
const GRADE_CODE: Record<BeatGrade, number> = { perfect: 1, good: 2, off: 3, miss: 4 };
const COLOURS = ['rgba(241, 238, 232, .85)', '#ffe066', '#8be8b0', '#ff7a8a', '#ff7a8a'];

export interface BeatView {
  /** the stride clock's steps (a footfall at each whole step) and the time (s) */
  step: number;
  t: number;
  effort: number;
  streak: number;
  lastGrade: BeatGrade | null;
  lastAt: number;
  lastTap: number;
  /** s between footfalls now (draws the on-beat window to scale) */
  interval: number;
  /** the tap was on the beat (flash bright) */
  tapOnBeat: boolean;
}

export class PushHud {
  readonly beat: HTMLElement;
  readonly ho: HTMLElement;
  private readonly beatCtx: CanvasRenderingContext2D | null;
  private readonly zoneCtx: CanvasRenderingContext2D | null;
  private readonly zoneCanvas: HTMLCanvasElement;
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
    this.beat.innerHTML = '<div class="rb-k"><span><kbd>W</kbd> stride</span><span class="rb-grade"></span><span class="rb-streak"></span><span class="rb-push"></span></div><canvas></canvas>';
    this.ho = document.createElement('div');
    this.ho.id = 'race-ho';
    this.ho.hidden = true;
    this.ho.setAttribute('role', 'status');
    this.ho.innerHTML = '<div class="ui-panel ui-toast rho-text"></div><canvas class="rho-zone"></canvas>';
    document.body.append(this.beat, this.ho);
    this.gradeEl = this.beat.querySelector('.rb-grade')!;
    this.streakEl = this.beat.querySelector('.rb-streak')!;
    this.pushEl = this.beat.querySelector('.rb-push')!;
    this.hoText = this.ho.querySelector('.rho-text')!;
    this.dpr = Math.min(2, Math.max(1, globalThis.devicePixelRatio || 1));
    const bc = this.beat.querySelector('canvas')!;
    bc.width = Math.round(BEAT_W * this.dpr); bc.height = Math.round(BEAT_H * this.dpr);
    this.beatCtx = bc.getContext('2d');
    this.zoneCanvas = this.ho.querySelector('canvas')!;
    this.zoneCanvas.width = Math.round(ZONE_W * this.dpr); this.zoneCanvas.height = Math.round(ZONE_H * this.dpr);
    this.zoneCtx = this.zoneCanvas.getContext('2d');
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
    const win = (RHYTHM.window / Math.max(0.05, v.interval)) * STEP_PX;
    ctx.fillStyle = 'rgba(196, 18, 48, .22)';
    ctx.fillRect(HIT_X - win, 2, 2 * win, BEAT_H - 4);
    // the footfalls: from one behind the hit line to the right edge
    const k0 = Math.floor(v.step) - 1;
    for (let k = k0; k <= k0 + 6; k++) {
      const x = HIT_X + (k - v.step) * STEP_PX;
      if (x < -4 || x > BEAT_W + 4) continue;
      const left = (k & 1) === 0;
      const h = left ? 20 : 12;
      const past = k <= v.step;
      const code = this.gradeStep[k & 7] === k ? this.grades[k & 7] : 0;
      ctx.globalAlpha = past ? Math.max(0, 1 - (v.step - k) * 0.9) : Math.min(1, 1.15 - (x - HIT_X) / (BEAT_W - HIT_X));
      ctx.fillStyle = COLOURS[code];
      ctx.fillRect(Math.round(x) - 2, mid - h / 2, 4, h);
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
    this.hoText.innerHTML = `<b>${title}</b>${sub}`;
    this.zoneCanvas.hidden = true;
    this.ho.hidden = false;
  }

  /** `zone` ahead of the buggy at s (m), or the buggy in it: the distance and the key, then the zone's bar */
  handoffPrompt(zone: HandoffZone, s: number, key: string) {
    const inside = s >= zone.a;
    const m = Math.max(0, Math.ceil(zone.a - s));
    if (this.hoMode !== (inside ? 2 : 1) || (!inside && m !== this.hoM)) {
      this.hoMode = inside ? 2 : 1;
      this.hoM = m;
      this.ho.dataset.kind = '';
      this.hoText.innerHTML = inside ? `<b>HAND-OFF</b>press <kbd>${key}</kbd> now` : `<b>HAND-OFF ZONE</b>${m} m | press <kbd>${key}</kbd>`;
      // the zone's bar once in it
      this.zoneCanvas.hidden = !inside;
    }
    this.ho.hidden = false;
    if (inside) this.drawZone(Math.min(1.08, (s - zone.a) / zone.length));
  }

  /** what the prompt shows: 0 nothing, 1 approaching, 2 in the zone, 3 a result */
  get handoffShown(): number { return this.ho.hidden ? 0 : this.hoMode; }
  private hoMode = 0;
  private hoM = -1;

  /** the zone's bar: early | good | perfect | good | late, and the buggy's place in it (u 0..1) */
  private drawZone(u: number) {
    const ctx = this.zoneCtx;
    if (!ctx) return;
    const d = this.dpr, W = ZONE_W, H = ZONE_H, pad = 8, w = W - 2 * pad;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(12, 6, 7, .8)';
    ctx.fillRect(0, 3, W, H - 6);
    // sixths: early, good, perfect (two), good, late
    for (let i = 0; i < 6; i++) {
      ctx.fillStyle = i === 0 || i === 5 ? 'rgba(255, 122, 138, .55)' : i === 1 || i === 4 ? 'rgba(139, 232, 176, .55)' : 'rgba(255, 224, 102, .8)';
      ctx.fillRect(pad + (i * w) / 6 + 1, 5, w / 6 - 2, H - 10);
    }
    const x = pad + u * w;
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(Math.round(x) - 1.5, 0, 3, H);
  }

  dispose() {
    this.beat.remove();
    this.ho.remove();
  }
}
