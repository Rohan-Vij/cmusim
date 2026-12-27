import { fmtTime } from './core';
import type { Turn } from './gaps';

/**
 * What the screen shows during the street race (src/race/street.ts): the leaderboard in the left corner, under the weather button,
 * time and splits in the right one, and the next turn under the rear-view mirror (top centre in the chase view, where it also
 * shows the speed: in first person the dash does). Lobby, countdown, banners and warnings are the buggy race's (src/race/hud.ts).
 */

const CSS = `
#sr-board, #sr-time, #sr-turn { position: fixed; z-index: 18; pointer-events: none; box-sizing: border-box; font-variant-numeric: tabular-nums; white-space: nowrap; }
#sr-board[hidden], #sr-time[hidden], #sr-turn[hidden] { display: none; }
#sr-board { left: var(--ui-gap); top: calc(var(--ui-gap) + 40px); width: 236px; padding: 6px 0; font-size: 22px; line-height: 30px; overflow: hidden; }
#sr-board .r { display: grid; grid-template-columns: 18px minmax(0, 1fr) auto; gap: 8px; padding: 0 10px; }
#sr-board .r > :nth-child(2) { overflow: hidden; text-overflow: ellipsis; color: var(--ui-bright); }
#sr-board .r > :not(:nth-child(2)) { color: var(--ui-muted); }
#sr-board .r.me { background: var(--ui-accent); }
#sr-board .r.me > * { color: #fff !important; }
#sr-board .r.solo { grid-template-columns: minmax(0, 1fr) auto !important; } #sr-board .r.solo > :first-child { display: none; }
#sr-board .r.skip { margin-top: 5px; border-top: 1px solid var(--ui-sep); }
#sr-time { right: var(--ui-gap); top: var(--ui-gap); width: 264px; padding: 8px 12px; font-size: 20px; line-height: 24px; }
#sr-time .now { display: flex; justify-content: space-between; align-items: baseline; }
#sr-time .now b { font-weight: 400; font-size: 44px; line-height: 40px; color: var(--ui-bright); }
#sr-time .now i { font-style: normal; font-size: 26px; }
#sr-time .s { display: flex; gap: 14px; } #sr-time .s > :first-child { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; } #sr-time .s > :last-child { min-width: 52px; }
#sr-time .s > :empty { display: none; }
#sr-time .s > :not(:first-child) { text-align: right; }
#sr-time .s:first-child { margin-top: 6px; }
#sr-time .up { color: var(--ui-bad); } #sr-time .down { color: var(--ui-good); }
#sr-turn { left: 50%; top: var(--ui-gap); transform: translateX(-50%); height: 36px; padding: 0 14px; display: flex; align-items: center; gap: 9px; font-size: 24px; color: var(--ui-bright); }
#sr-turn svg { width: 22px; height: 22px; flex: none; fill: none; stroke: var(--ui-warn); stroke-width: 3.4; }
#sr-turn svg[data-dir=right] { transform: scaleX(-1); }
#sr-turn svg[data-dir=end] { display: none; }
#sr-turn .m { color: var(--ui-warn); min-width: 5ch; text-align: right; }
#sr-turn .v { color: var(--ui-text); padding-left: 10px; border-left: 1px solid var(--ui-sep); min-width: 7ch; text-align: right; }
html[data-mirror] #sr-turn .v { display: none; }
/* the mirror goes back to the top edge (there is no row above it), the turn under it, warnings and banners under both */
html[data-street] { --sr-top: var(--ui-gap); }
html[data-street][data-mirror] { --sr-top: calc(var(--ui-gap) + min(34vw, 62vh, 470px) * 0.215 + 8px); }
html[data-street] #sr-turn { top: var(--sr-top); }
html[data-street]:root #race-warn, html[data-street]:root #race-toast, html[data-street]:root #race-callout { top: calc(var(--sr-top) + 36px + 10px); }
/* a phone on its side: the map keeps the left edge, the leaderboard stands beside it, both panels smaller */
@media (max-width: 1000px), (max-height: 560px) {
  #sr-board { width: 160px; font-size: 18px; line-height: 23px; padding: 4px 0; }
  #sr-board .r { gap: 5px; padding: 0 7px; grid-template-columns: 12px minmax(0, 1fr) auto; }
  #sr-time { width: 176px; padding: 5px 9px; font-size: 17px; line-height: 20px; }
  #sr-time .now b { font-size: 30px; line-height: 28px; } #sr-time .now i { font-size: 20px; }
  #sr-time .s > :last-child { display: none; }
  #sr-time .s:not(:last-child) { display: none; } #sr-time .s { margin-top: 0 !important; }
  #sr-turn { height: 30px; font-size: 20px; padding: 0 10px; }
  html[data-street]:root #race-warn, html[data-street]:root #race-toast { max-width: min(280px, calc(100vw - 24px)); white-space: normal; text-align: center; font-size: 18px; }
}
html.touch #sr-board { left: calc(var(--t-sl) + 112px * var(--tk, 1) + 14px); top: calc(var(--t-st) + 56px); }
html.touch #sr-time { right: var(--t-sr); top: calc(var(--t-st) + 56px); }
html.touch[data-street] { --sr-top: var(--t-st); }
html.touch[data-street][data-mirror] { --sr-top: calc(var(--t-st) + min(34vw, 62vh, 470px) * 0.215 + 6px); }
/* a phone upright: the turn, then the two panels side by side, then the map */
@media (max-width: 640px) {
  html[data-street][data-mirror] { --sr-top: calc(var(--ui-gap) + 44px); }
  html.touch[data-street], html.touch[data-street][data-mirror] { --sr-top: calc(var(--t-st) + 56px); }
  html[data-street] #sr-board { left: max(12px, env(safe-area-inset-left, 0px)); top: calc(var(--sr-top) + 38px); width: calc(50vw - 16px); }
  html[data-street] #sr-time { right: max(12px, env(safe-area-inset-right, 0px)); top: calc(var(--sr-top) + 38px); width: calc(50vw - 16px); }
  html[data-street]:root #race-warn, html[data-street]:root #race-toast { top: calc(var(--sr-top) + 38px + 108px); }
  html[data-street]:root #race-callout { top: 45%; }
  html.touch[data-street]:root #minimap { top: calc(var(--sr-top) + 38px + 108px); }
}
`;

export interface BoardRow { place: string; name: string; gap: string; me?: boolean; /** racers are left out above it */ skip?: boolean }
export interface SplitLine { name: string; ms: number; delta: number | null }

export class StreetHud {
  private readonly board = panel('sr-board');
  private readonly time = panel('sr-time', '<div class="now"><b></b><i></i></div><div class="list"></div>');
  private readonly turn = panel('sr-turn', '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 21V13Q20 8 15 8H5M10 2.500L4.500 8L10 13.500"/></svg><span class="n"></span><span class="m"></span><span class="v"></span>');
  private readonly clock = this.time.querySelector('b')!;
  private readonly delta = this.time.querySelector('i')!;
  private readonly list = this.time.querySelector('.list') as HTMLElement;
  private readonly arrow = this.turn.querySelector('svg')!;
  private readonly name = this.turn.querySelector('.n') as HTMLElement;
  private readonly metres = this.turn.querySelector('.m') as HTMLElement;
  private readonly speed = this.turn.querySelector('.v') as HTMLElement;
  private readonly small = matchMedia('(max-width: 1000px), (max-height: 560px)');

  /** how many racers the leaderboard has room for */
  get rows() { return this.small.matches ? 4 : 6; }

  show(on: boolean) { this.board.hidden = this.time.hidden = !on; if (!on) this.turn.hidden = true; }

  setBoard(rows: BoardRow[]) {
    const html = rows.map((r) => `<div class="r${r.me ? ' me' : ''}${r.skip ? ' skip' : ''}${r.place ? '' : ' solo'}"><span>${esc(r.place)}</span><span>${esc(r.name)}</span><span>${esc(r.gap)}</span></div>`).join('');
    if (this.board.dataset.k !== html) { this.board.dataset.k = html; this.board.innerHTML = html; }
  }

  /** the clock (ms) and the last splits, newest last; the newest one's difference stands by the clock */
  setTime(ms: number | null, splits: SplitLine[]) {
    text(this.clock, fmtTime(ms));
    const last = splits[splits.length - 1]?.delta ?? null;
    text(this.delta, last == null ? '' : fmtTime(last, true));
    this.delta.className = sign(last);
    const html = splits.slice(-3).map((q) => `<div class="s"><span>${esc(q.name)}</span><span>${fmtTime(q.ms)}</span><span class="${sign(q.delta)}">${q.delta == null ? '' : fmtTime(q.delta, true)}</span></div>`).join('');
    if (this.list.dataset.k !== html) { this.list.dataset.k = html; this.list.innerHTML = html; }
  }

  /** the next turn (or the finish: `t` null) and how far it is; `mph` for the views without a dash */
  setTurn(t: Turn | null, metres: number, mph: number) {
    this.turn.hidden = false;
    const dir = t?.dir ?? 'end';
    if (this.arrow.dataset.dir !== dir) this.arrow.dataset.dir = dir;
    text(this.name, !t ? 'Finish' : t.into || (t.dir === 'left' ? 'Left' : 'Right'));
    // (in tens from far off: a number that runs is hard to read)
    const m = Math.max(0, metres);
    text(this.metres, `${m > 100 ? Math.round(m / 10) * 10 : Math.round(m / 5) * 5} m`);
    text(this.speed, `${Math.round(Math.max(0, mph))} mph`);
  }
  hideTurn() { this.turn.hidden = true; }

  dispose() { this.board.remove(); this.time.remove(); this.turn.remove(); }
}

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const sign = (d: number | null) => (d == null ? '' : d > 0 ? 'up' : 'down');
const text = (el: Element, s: string) => { if (el.textContent !== s) el.textContent = s; };
function panel(id: string, html = '') {
  if (!document.getElementById('street-style')) { const st = document.createElement('style'); st.id = 'street-style'; st.textContent = CSS; document.head.appendChild(st); }
  const e = document.createElement('div');
  e.id = id; e.className = 'ui-panel'; e.hidden = true; e.innerHTML = html;
  document.body.appendChild(e);
  return e;
}
