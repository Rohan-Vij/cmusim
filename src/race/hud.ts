import { panels } from '../ui/panels';
import { fmtTime, type LeaderEntry, type Race, type Racer } from './core';
import type { HandoffGrade } from './handoff';
import { PushHud } from './pushHud';

const HO_SHORT: Record<HandoffGrade, string> = { perfect: 'PERF', good: 'GOOD', early: 'EARLY', late: 'LATE', missed: 'MISS' };

/**
 * Race DOM: the in-race HUD (countdown, timer, position, phase, next checkpoint, speed, splits), the phase
 * callouts (a big banner for each phase of the course: src/race/phases.ts), the off-course / wrong-way warning,
 * the lobby panel (time trial, create /
 * join / start / leave, open races, leaderboard) and the results card. Styles are injected once from here; the look
 * (panels, buttons, labels) comes from the shared theme classes in src/ui/theme.css.
 */

const CSS = `
/* the top row: one height, fixed widths per box (no reflow as values change), one label size, one value size */
#race-hud { --rh-h: 56px; position: fixed; top: var(--ui-gap); left: 50%; transform: translateX(-50%); z-index: 18; pointer-events: none;
  display: flex; gap: 6px; font-variant-numeric: tabular-nums; }
#race-hud[hidden], #race-count[hidden], #race-splits[hidden], #race-lobby[hidden], #race-toast[hidden], #race-callout[hidden], #race-warn[hidden] { display: none; }
#race-hud .rh-box { box-sizing: border-box; flex: none; height: var(--rh-h); padding: 7px 10px 6px; min-width: 0;
  display: flex; flex-direction: column; justify-content: space-between; align-items: center; text-align: center; }
#race-hud .rh-pos, #race-hud .rh-speed { width: 66px; }
#race-hud .rh-timer { width: 128px; }
#race-hud .rh-sect, #race-hud .rh-next { width: 148px; }
#race-hud .rh-next[hidden] { display: none; }
#race-hud .rh-k { display: flex; align-items: center; justify-content: center; gap: 6px; max-width: 100%; height: 15px;
  color: var(--ui-dim); font-size: var(--ui-fs-sm); line-height: 15px; letter-spacing: .1em; text-transform: uppercase; white-space: nowrap; }
#race-hud .rh-k b { min-width: 0; overflow: hidden; text-overflow: ellipsis; font-weight: 400; color: var(--ui-muted); letter-spacing: .06em; }
#race-hud .rh-tag { flex: none; font-style: normal; font-size: 13px; line-height: 12px; letter-spacing: .06em; padding: 0 4px 1px;
  border: 1px solid currentColor; border-radius: var(--ui-r-xs); opacity: .95; }
#race-hud .rh-tag:empty { display: none; }
#race-hud .rh-v { display: block; max-width: 100%; height: 26px; font-size: 28px; line-height: 26px; color: var(--ui-bright);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#race-hud .rh-timer .rh-v { color: var(--ui-key); }
#race-hud .rh-sect[data-kind=push] .rh-v, #race-hud .rh-sect[data-kind=push] .rh-tag { color: var(--ui-key); }
#race-hud .rh-sect[data-kind=roll] .rh-v, #race-hud .rh-sect[data-kind=roll] .rh-tag { color: var(--ui-warn); }
#race-hud .rh-sect[data-kind=end] .rh-v, #race-hud .rh-sect[data-kind=end] .rh-tag { color: var(--ui-good); }
/* under the HUD and the warning, above the horizon of the low chase camera, where the chevrons run */
#race-callout { position: fixed; left: 50%; top: 118px; transform: translateX(-50%); z-index: 19; pointer-events: none;
  display: grid; justify-items: center; gap: 6px; text-align: center; white-space: nowrap; }
#race-callout .rc-bar { width: min(440px, 46vw); height: 3px; background: var(--ui-accent); box-shadow: 0 0 12px rgba(255, 43, 71, .7); }
#race-callout .rc-title { font: 400 clamp(48px, 8vw, 104px)/.86 var(--ui-font); color: var(--ui-bright); letter-spacing: .06em;
  text-shadow: 0 0 24px rgba(196, 18, 48, .9), 5px 5px 0 #4a0610; }
#race-callout .rc-sub { font-size: clamp(19px, 2.3vw, 28px); padding: 2px 14px; color: var(--ui-key); max-width: calc(100vw - 2 * var(--ui-gap)); box-sizing: border-box; white-space: normal; }
#race-callout .rc-sub[hidden] { display: none; }
#race-callout[data-kind=roll] .rc-title { color: #fff4d6; }
#race-callout[data-kind=end] .rc-title { color: #ffe066; }
#race-callout[data-kind=bad] .rc-title { color: var(--ui-bad); }
#race-callout.in .rc-title { animation: rc-in .2s cubic-bezier(.2, .9, .3, 1.2) both; }
#race-callout.in .rc-bar { animation: rc-wipe .24s ease-out both; }
#race-callout.in .rc-sub { animation: rc-up .2s .08s ease-out both; }
#race-callout.out { animation: rc-out .22s ease-in forwards; }
@keyframes rc-in { from { opacity: 0; transform: scale(1.35); letter-spacing: .3em; } to { opacity: 1; transform: none; } }
@keyframes rc-wipe { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes rc-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes rc-out { to { opacity: 0; transform: translate(-50%, -10px); } }
#race-warn { position: fixed; left: 50%; top: 80px; transform: translateX(-50%); z-index: 19; pointer-events: none; font-size: 22px;
  color: var(--ui-bad); border-color: var(--ui-bad); white-space: nowrap; animation: rw-blink 1s steps(2, jump-none) infinite; }
#race-warn b { font-weight: 400; color: var(--ui-bright); letter-spacing: .08em; margin-right: 8px; }
@keyframes rw-blink { 50% { border-color: var(--ui-line); } }
@media (prefers-reduced-motion: reduce) { #race-callout.in .rc-title, #race-callout.in .rc-bar, #race-callout.in .rc-sub, #race-callout.out, #race-warn { animation: none; } }
#race-count { position: fixed; inset: 0; display: grid; place-items: center; z-index: 19; pointer-events: none;
  font: 400 min(30vw, 240px)/1 var(--ui-font); color: #fff; text-shadow: 0 0 24px rgba(196,18,48,.9), 6px 6px 0 #4a0610; }
#race-count.go { color: #ffe066; }
#race-splits { position: fixed; right: var(--ui-gap); top: calc(var(--ui-gap) + 56px + 8px); z-index: 18; pointer-events: none; box-sizing: border-box;
  width: 236px; min-height: 56px; padding: 7px 10px 6px; font-size: var(--ui-fs); line-height: 20px; font-variant-numeric: tabular-nums; }
#race-splits h4 { display: flex; justify-content: space-between; gap: 8px; height: 15px; margin: 0 0 4px; color: var(--ui-dim); font-size: var(--ui-fs-sm);
  line-height: 15px; font-weight: 400; letter-spacing: .1em; text-transform: uppercase; white-space: nowrap; }
#race-splits h4 small { font-size: inherit; color: var(--ui-muted); letter-spacing: .06em; text-transform: none; }
#race-splits .row { display: grid; grid-template-columns: minmax(0, 1fr) 60px 60px; gap: 8px; white-space: nowrap; }
#race-splits .row > span:first-child { overflow: hidden; text-overflow: ellipsis; }
#race-splits .row > span:not(:first-child) { text-align: right; }
#race-splits .row.pending { color: var(--ui-muted); }
#race-splits .up { color: var(--ui-bad); } #race-splits .down { color: var(--ui-good); }
#race-splits .ho { display: grid; grid-template-columns: minmax(0, 1fr) repeat(3, 44px); gap: 4px; margin-top: 4px; padding-top: 4px;
  border-top: 1px solid var(--ui-sep); white-space: nowrap; }
#race-splits .ho > span { color: var(--ui-dim); font-size: var(--ui-fs-sm); letter-spacing: .06em; text-transform: uppercase; overflow: hidden; text-overflow: ellipsis; }
#race-splits .ho i { font-style: normal; text-align: right; color: var(--ui-muted); }
#race-splits .ho i.perfect { color: #ffe066; } #race-splits .ho i.good { color: var(--ui-good); }
#race-splits .ho i.early, #race-splits .ho i.late, #race-splits .ho i.missed { color: var(--ui-bad); }
#race-lobby { position: fixed; left: 50%; top: 50%; transform: translate(-50%, -50%); z-index: 25;
  width: min(560px, max(360px, calc(100vw - 2 * var(--ui-mm-side))), calc(100vw - 32px));
  max-height: calc(100vh - 48px); overflow: auto; padding: 14px 16px; }
#race-lobby header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 6px;
  padding-bottom: 8px; border-bottom: 1px solid var(--ui-sep); }
#race-lobby h2 { margin: 0; font-size: 34px; }
#race-lobby .sub { color: var(--ui-muted); font-size: var(--ui-fs-sm); }
#race-lobby .net { color: var(--ui-muted); border-color: var(--ui-line-soft); }
#race-lobby .net.on { color: var(--ui-good); border-color: rgba(139, 232, 176, .6); }
#race-lobby section { margin-top: 12px; }
#race-lobby h3 { margin: 0 0 6px; font-weight: 400; }
#race-lobby .ui-btn { padding: 4px 12px; }
#race-lobby .actions { display: flex; flex-wrap: wrap; gap: 8px; }
#race-lobby .list { display: grid; gap: 4px; }
#race-lobby .item { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 4px 8px; border-radius: var(--ui-r-sm);
  background: rgba(255,255,255,.04); border: 1px solid transparent; }
#race-lobby .item.me { border-color: var(--ui-line); }
#race-lobby .muted { color: var(--ui-muted); font-size: var(--ui-fs-sm); }
#race-lobby table { width: 100%; border-collapse: collapse; }
#race-lobby td { padding: 0 4px; } #race-lobby td:last-child { text-align: right; color: var(--ui-key); }
#race-lobby .keys { margin-top: 12px; color: var(--ui-muted); font-size: var(--ui-fs-sm); }
#race-toast { position: fixed; left: 50%; top: 104px; transform: translateX(-50%); z-index: 19; pointer-events: none; font-size: 20px; }
/* wide enough for the row and the splits side by side: the splits top-aligned with the row */
@media (min-width: 1100px) { #race-splits { top: var(--ui-gap); } }
/* phone width: the row in two lines under the weather button, the splits under it */
@media (max-width: 640px) {
  #race-hud { --rh-h: 46px; top: 52px; width: calc(100vw - 2 * var(--ui-gap)); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    grid-template-areas: "pos time time speed" "sect sect next next"; }
  #race-hud .rh-box { width: auto; padding: 5px 6px 4px; }
  #race-hud .rh-pos { grid-area: pos; } #race-hud .rh-timer { grid-area: time; } #race-hud .rh-speed { grid-area: speed; }
  #race-hud .rh-sect { grid-area: sect; } #race-hud .rh-next { grid-area: next; }
  #race-hud .rh-k { font-size: 13px; height: 13px; line-height: 13px; }
  #race-hud .rh-v { font-size: 22px; height: 20px; line-height: 20px; }
  #race-splits { top: calc(52px + 2 * 46px + 6px + 8px); width: 204px; min-height: 0; font-size: var(--ui-fs-sm); line-height: 17px; }
  #race-splits .row { grid-template-columns: minmax(0, 1fr) 50px 50px; gap: 6px; }
  #race-warn, #race-toast { top: calc(52px + 2 * 46px + 6px + 8px); max-width: calc(100vw - 2 * var(--ui-gap)); white-space: normal; }
  #race-callout { top: 45%; }
}
`;

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export type CalloutKind = 'push' | 'roll' | 'end' | 'bad';
export interface Callout { title: string; sub: string; kind: CalloutKind }

export interface SplitRow { name: string; ms: number | null; delta?: number | null }
export interface LobbyView {
  online: boolean;
  me: string;
  courseLine: string;
  races: Race[];
  current: Race | null;
  leaderboard: LeaderEntry[];
  driveKeys: string;
  title?: string;
  /** the races to choose from (none while you are in one) */
  tabs?: { id: string; label: string; on: boolean }[];
}
export interface LobbyActions {
  solo(): void;
  create(): void;
  join(id: string): void;
  start(): void;
  leave(): void;
  close(): void;
  tab(id: string): void;
}

export class RaceHud {
  readonly root: HTMLElement;
  private readonly timer: HTMLElement;
  private readonly pos: HTMLElement;
  private readonly sect: HTMLElement;
  private readonly speed: HTMLElement;
  /** the W tag by the speed: lit while the racer's own shove works (under 15 mph) */
  private readonly shove: HTMLElement;
  private readonly count: HTMLElement;
  private readonly splits: HTMLElement;
  private readonly lobby: HTMLElement;
  private readonly toastEl: HTMLElement;
  private readonly next: HTMLElement;
  private readonly nextK: HTMLElement;
  private readonly tag: HTMLElement;
  private readonly nextV: HTMLElement;
  private readonly calloutEl: HTMLElement;
  private readonly warnEl: HTMLElement;
  private toastTimer = 0;
  private last = { timer: '', pos: '', sect: '', speed: '', shove: '', count: '', nextK: '', nextV: '', warn: '' };
  /** when the callout on screen ends (the caller's clock, ms; -1 = none) */
  private calloutEnd = -1;
  private calloutOut = false;
  /** callouts shown so far (newest last) with the caller's clock: for probes and tests */
  readonly calloutLog: (Callout & { at: number })[] = [];
  /** the stride beat meter and the hand-off prompt (src/race/pushHud.ts) */
  readonly push: PushHud;

  constructor(actions: LobbyActions) {
    if (!document.getElementById('race-style')) {
      const st = document.createElement('style');
      st.id = 'race-style';
      st.textContent = CSS;
      document.head.appendChild(st);
    }
    const el = (id: string, html = '') => {
      const e = document.createElement('div');
      e.id = id;
      e.hidden = true;
      e.innerHTML = html;
      document.body.appendChild(e);
      return e;
    };
    this.root = el('race-hud', `
      <div class="ui-panel rh-box rh-pos"><span class="rh-k">pos</span><span class="rh-v">-</span></div>
      <div class="ui-panel rh-box rh-timer"><span class="rh-k">time</span><span class="rh-v">0:00.00</span></div>
      <div class="ui-panel rh-box rh-sect"><span class="rh-k">phase<i class="rh-tag"></i></span><span class="rh-v">-</span></div>
      <div class="ui-panel rh-box rh-next"><span class="rh-k">next<b></b></span><span class="rh-v">-</span></div>
      <div class="ui-panel rh-box rh-speed"><span class="rh-k">mph<i class="rh-tag rh-shove"></i></span><span class="rh-v">0</span></div>`);
    this.pos = this.root.querySelector('.rh-pos .rh-v')!;
    this.timer = this.root.querySelector('.rh-timer .rh-v')!;
    this.sect = this.root.querySelector('.rh-sect .rh-v')!;
    this.speed = this.root.querySelector('.rh-speed .rh-v')!;
    this.shove = this.root.querySelector('.rh-shove')!;
    this.next = this.root.querySelector('.rh-next')!;
    this.nextK = this.next.querySelector('.rh-k b')!;
    this.tag = this.root.querySelector('.rh-sect .rh-tag')!;
    this.nextV = this.next.querySelector('.rh-v')!;
    this.count = el('race-count');
    this.splits = el('race-splits');
    this.lobby = el('race-lobby');
    this.toastEl = el('race-toast');
    this.calloutEl = el('race-callout', '<div class="rc-bar"></div><div class="rc-title"></div><div class="ui-panel ui-toast rc-sub"></div>');
    this.calloutEl.setAttribute('role', 'status');
    this.warnEl = el('race-warn');
    this.warnEl.className = 'ui-panel ui-toast';
    this.splits.className = 'ui-panel';
    this.lobby.className = 'ui-panel solid';
    this.toastEl.className = 'ui-panel ui-toast';
    this.lobby.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest('button');
      if (!b || b.disabled) return;
      const a = b.dataset.act;
      if (a === 'solo') actions.solo();
      else if (a === 'create') actions.create();
      else if (a === 'join') actions.join(b.dataset.id!);
      else if (a === 'start') actions.start();
      else if (a === 'leave') actions.leave();
      else if (a === 'close') actions.close();
      else if (a === 'tab') actions.tab(b.dataset.id!);
    });
    this.push = new PushHud();
  }

  get lobbyOpen(): boolean { return !this.lobby.hidden; }

  showHud(on: boolean) {
    this.root.hidden = !on;
    this.splits.hidden = !on;
    if (!on) { this.setWarning(null); this.push.reset(); }
  }

  setTimer(ms: number | null) { this.set('timer', this.timer, fmtTime(ms)); }
  setPosition(p: number, of: number) { this.set('pos', this.pos, of > 1 ? `${p}/${of}` : 'TT'); }
  setSection(name: string) { this.set('sect', this.sect, name); }
  /** the phase box: its label, tinted by kind (pushed, rolling, at the end) */
  setPhase(label: string, kind: 'push' | 'roll' | 'end' | null) {
    this.set('sect', this.sect, label);
    const k = kind ?? '';
    const box = this.sect.parentElement!;
    if (box.dataset.kind !== k) {
      box.dataset.kind = k;
      this.tag.textContent = kind === 'push' ? 'pushed' : kind === 'roll' ? 'rolling' : '';
    }
  }
  /** the next checkpoint and how far along the course it is; null hides the box */
  setNext(name: string | null, metres = 0) {
    this.next.hidden = name == null;
    if (name == null) return;
    this.set('nextK', this.nextK, name);
    this.set('nextV', this.nextV, `${Math.max(0, Math.round(metres))} m`);
  }

  /**
   * Big centred banner for a phase change: animates in, holds, and animates out at `now + ms` (the caller's
   * clock, advanced by tickCallout). A new callout replaces the one on screen.
   */
  callout(c: Callout, now: number, ms = 1800) {
    this.calloutLog.push({ ...c, at: now });
    if (this.calloutLog.length > 64) this.calloutLog.shift();
    const el = this.calloutEl;
    el.dataset.kind = c.kind;
    (el.querySelector('.rc-title') as HTMLElement).textContent = c.title;
    const sub = el.querySelector('.rc-sub') as HTMLElement;
    sub.textContent = c.sub;
    sub.hidden = !c.sub;
    el.classList.remove('in', 'out');
    el.hidden = false;
    void el.offsetWidth; // restart the animation
    el.classList.add('in');
    this.calloutEnd = now + ms;
    this.calloutOut = false;
  }

  /** run the callout's out animation and hide it when its time is up (the caller's clock, ms) */
  tickCallout(now: number) {
    if (this.calloutEnd < 0) return;
    if (!this.calloutOut && now >= this.calloutEnd - 220) {
      this.calloutOut = true;
      this.calloutEl.classList.remove('in');
      this.calloutEl.classList.add('out');
    }
    if (now >= this.calloutEnd) {
      this.calloutEl.hidden = true;
      this.calloutEl.classList.remove('out');
      this.calloutEnd = -1;
    }
  }

  /** take the callout off the screen now (e.g. when the clock it was timed on goes away) */
  clearCallout() {
    this.calloutEl.hidden = true;
    this.calloutEl.classList.remove('in', 'out');
    this.calloutEnd = -1;
  }

  /** the title of the callout on screen, or null */
  get calloutShown(): string | null { return this.calloutEl.hidden ? null : this.calloutEl.querySelector('.rc-title')!.textContent; }

  /** the small warning under the HUD (off course, wrong way); null hides it */
  setWarning(title: string | null, text = '') {
    const key = title == null ? '' : `${title}|${text}`;
    if (key === this.last.warn) return;
    this.last.warn = key;
    this.warnEl.hidden = title == null;
    if (title != null) this.warnEl.innerHTML = `<b>${esc(title)}</b>${esc(text)}`;
  }

  /** the warning on screen, or null */
  get warning(): string | null { return this.warnEl.hidden ? null : this.warnEl.textContent; }
  /** speed (m/s); `shove`: the racer's W shove works at this speed (a lit W beside "mph") */
  setSpeed(ms: number, shove = false) {
    this.set('speed', this.speed, String(Math.round(Math.max(0, ms) * 2.23694)));
    this.set('shove', this.shove, shove ? 'W' : '');
  }

  /** big centre text: 5..1, GO, or null to hide */
  setCountdown(v: string | null) {
    if (v === this.last.count) return;
    this.last.count = v ?? '';
    this.count.hidden = v == null;
    this.count.textContent = v ?? '';
    this.count.classList.toggle('go', v === 'GO');
  }

  /** the splits; `handoffs` (the racer's hand-off grades in course order, null = not yet) adds a row under them */
  setSplits(title: string, rows: SplitRow[], handoffs: readonly (HandoffGrade | null)[] | null = null) {
    // compact while racing: the last split taken and the next one; the full list once every split is in
    const done = rows.filter((r) => r.ms != null).length;
    if (done < rows.length) rows = rows.slice(Math.max(0, done - 1), done + 1);
    const [head, ...rest] = title.split(' | ');
    const html = `<h4><span>${esc(head)}</span>${rest.length ? `<small>${esc(rest.join(' | '))}</small>` : ''}</h4>` + rows.map((r) => {
      const d = r.delta;
      const dcls = d == null ? '' : d > 0 ? 'up' : 'down';
      return `<div class="row${r.ms == null ? ' pending' : ''}"><span>${esc(r.name)}</span><span>${fmtTime(r.ms)}</span>` +
        `<span class="${dcls}">${d == null ? '' : fmtTime(d, true)}</span></div>`;
    }).join('') + (handoffs?.length ? `<div class="ho"><span>hand-offs</span>${handoffs.map((g) =>
      `<i class="${g ?? 'pending'}">${g ? HO_SHORT[g] : '-'}</i>`).join('')}</div>` : '');
    if (html !== this.splits.innerHTML) this.splits.innerHTML = html;
  }

  toast(text: string, ms = 2500) {
    this.toastEl.textContent = text;
    this.toastEl.hidden = false;
    clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => (this.toastEl.hidden = true), ms);
  }

  showLobby(v: LobbyView | null) {
    panels.set('race', !!v); // before the session unlocks the pointer, so the pause screen stays hidden
    if (!v) { this.lobby.hidden = true; return; }
    this.lobby.hidden = false;
    const cur = v.current;
    const amHost = !!cur && cur.host === v.me;
    const racerRow = (r: Racer) => `<div class="item${r.id === v.me ? ' me' : ''}"><span>${esc(r.name)}${cur && r.id === cur.host ? ' <span class="muted">host</span>' : ''}</span>` +
      `<span class="muted">${r.status === 'finished' ? fmtTime(r.finishMs) : r.status === 'racing' ? `lane ${r.lane + 1}` : `${r.status.toUpperCase()}${r.reason ? `: ${esc(r.reason)}` : ''}`}</span></div>`;
    const open = v.races.filter((r) => r.status === 'lobby' && !r.solo && r !== cur);
    const live = v.races.filter((r) => r.status === 'countdown' || r.status === 'running');
    this.lobby.innerHTML = `
      <header><div><h2 class="ui-title">${esc(v.title ?? 'SWEEPSTAKES')}</h2><div class="sub">${esc(v.courseLine)}</div></div>
        <span class="ui-chip net${v.online ? ' on' : ''}">${v.online ? 'online' : 'offline'}</span></header>
      ${v.tabs?.length ? `<section><div class="actions">${v.tabs.map((t) => `<button class="ui-btn${t.on ? ' primary' : ''}" data-act="tab" data-id="${t.id}" aria-pressed="${t.on}">${esc(t.label)}</button>`).join('')}</div></section>` : ''}
      ${cur ? `<section><h3 class="ui-label">${cur.solo ? 'Time trial' : `Race ${esc(cur.id)}`} | ${cur.status}</h3><div class="list">${cur.racers.map(racerRow).join('')}</div>
        <div class="actions" style="margin-top:8px">
          ${cur.status === 'lobby' ? `<button class="ui-btn primary" data-act="start" ${amHost ? '' : 'disabled'}>${amHost ? 'Start countdown' : 'Waiting for host'}</button>` : ''}
          <button class="ui-btn" data-act="leave">${cur.status === 'finished' ? 'Close race' : 'Leave'}</button>
        </div></section>` : `<section><h3 class="ui-label">Race</h3><div class="actions">
          <button class="ui-btn primary" data-act="solo">Solo time trial</button>
          <button class="ui-btn primary" data-act="create" ${v.online ? '' : 'disabled title="needs the multiplayer server"'}>Create race</button>
        </div></section>`}
      ${!cur && v.online ? `<section><h3 class="ui-label">Open races</h3><div class="list">${open.length ? open.map((r) =>
        `<div class="item"><span>${esc(r.racers.find((x) => x.id === r.host)?.name ?? r.host)}'s race <span class="muted">${r.racers.length} racer${r.racers.length === 1 ? '' : 's'}</span></span>` +
        `<button class="ui-btn primary" data-act="join" data-id="${esc(r.id)}">Join</button></div>`).join('') : '<span class="muted">none open: create one</span>'}</div>
        ${live.length ? `<div class="muted" style="margin-top:6px">${live.length} race${live.length === 1 ? '' : 's'} on the course now</div>` : ''}</section>` : ''}
      <section><h3 class="ui-label">Leaderboard${v.online ? '' : ' (this browser)'}</h3>${v.leaderboard.length ? `<table>${v.leaderboard.slice(0, 10).map((e, i) =>
        `<tr><td>${i + 1}</td><td>${esc(e.name)}</td><td class="muted">${e.solo ? 'TT' : 'race'}</td><td>${fmtTime(e.ms)}</td></tr>`).join('')}</table>` : '<span class="muted">no times yet</span>'}</section>
      <div class="keys${v.title ? ' street' : ''}">${esc(v.driveKeys)}</div>
      <div class="actions" style="margin-top:10px;justify-content:flex-end"><button class="ui-btn" data-act="close">Close (Esc)</button></div>`;
  }

  dispose() {
    for (const e of [this.root, this.count, this.splits, this.lobby, this.toastEl, this.calloutEl, this.warnEl]) e.remove();
    this.push.dispose();
  }

  private set(k: keyof RaceHud['last'], el: HTMLElement, text: string) {
    if (this.last[k] === text) return;
    this.last[k] = text;
    el.textContent = text;
  }
}
