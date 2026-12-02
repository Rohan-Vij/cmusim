import { panels } from '../ui/panels';
import { fmtTime, type LeaderEntry, type Race, type Racer } from './core';

/**
 * Race DOM: the in-race HUD (countdown, timer, position, section, splits), the lobby panel (time trial, create /
 * join / start / leave, open races, leaderboard) and the results card. Styles are injected once from here; the look
 * (panels, buttons, labels) comes from the shared theme classes in src/ui/theme.css.
 */

const CSS = `
#race-hud { position: fixed; top: 12px; left: 50%; transform: translateX(-50%); z-index: 18; pointer-events: none;
  display: flex; gap: 8px; align-items: stretch; }
#race-hud[hidden], #race-count[hidden], #race-splits[hidden], #race-lobby[hidden], #race-toast[hidden] { display: none; }
#race-hud .rh-box { padding: 4px 12px 2px; min-width: 70px; text-align: center; }
#race-hud .rh-k { display: block; color: var(--ui-dim); font-size: var(--ui-fs-sm); line-height: 1; letter-spacing: .1em; text-transform: uppercase; }
#race-hud .rh-v { display: block; font-size: 28px; line-height: 1; color: var(--ui-bright); }
#race-hud .rh-timer .rh-v { font-size: 34px; min-width: 128px; color: var(--ui-key); }
#race-hud .rh-sect .rh-v { font-size: 20px; padding-top: 6px; }
#race-count { position: fixed; inset: 0; display: grid; place-items: center; z-index: 19; pointer-events: none;
  font: 400 min(30vw, 240px)/1 var(--ui-font); color: #fff; text-shadow: 0 0 24px rgba(196,18,48,.9), 6px 6px 0 #4a0610; }
#race-count.go { color: #ffe066; }
#race-splits { position: fixed; right: 12px; top: 72px; z-index: 18; pointer-events: none; min-width: 230px; padding: 6px 10px; font-size: 17px; }
#race-splits h4 { margin: 0 0 4px; color: var(--ui-dim); font-size: var(--ui-fs-sm); font-weight: 400; letter-spacing: .1em; }
#race-splits .row { display: grid; grid-template-columns: 1fr auto auto; gap: 10px; }
#race-splits .row.pending { color: var(--ui-muted); }
#race-splits .up { color: var(--ui-bad); } #race-splits .down { color: var(--ui-good); }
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
`;

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export interface SplitRow { name: string; ms: number | null; delta?: number | null }
export interface LobbyView {
  online: boolean;
  me: string;
  courseLine: string;
  races: Race[];
  current: Race | null;
  leaderboard: LeaderEntry[];
  driveKeys: string;
}
export interface LobbyActions {
  solo(): void;
  create(): void;
  join(id: string): void;
  start(): void;
  leave(): void;
  close(): void;
}

export class RaceHud {
  readonly root: HTMLElement;
  private readonly timer: HTMLElement;
  private readonly pos: HTMLElement;
  private readonly sect: HTMLElement;
  private readonly speed: HTMLElement;
  private readonly count: HTMLElement;
  private readonly splits: HTMLElement;
  private readonly lobby: HTMLElement;
  private readonly toastEl: HTMLElement;
  private toastTimer = 0;
  private last = { timer: '', pos: '', sect: '', speed: '', count: '' };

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
      <div class="ui-panel rh-box rh-sect"><span class="rh-k">section</span><span class="rh-v">-</span></div>
      <div class="ui-panel rh-box rh-speed"><span class="rh-k">mph</span><span class="rh-v">0</span></div>`);
    this.pos = this.root.querySelector('.rh-pos .rh-v')!;
    this.timer = this.root.querySelector('.rh-timer .rh-v')!;
    this.sect = this.root.querySelector('.rh-sect .rh-v')!;
    this.speed = this.root.querySelector('.rh-speed .rh-v')!;
    this.count = el('race-count');
    this.splits = el('race-splits');
    this.lobby = el('race-lobby');
    this.toastEl = el('race-toast');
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
    });
  }

  get lobbyOpen(): boolean { return !this.lobby.hidden; }

  showHud(on: boolean) {
    this.root.hidden = !on;
    this.splits.hidden = !on;
  }

  setTimer(ms: number | null) { this.set('timer', this.timer, fmtTime(ms)); }
  setPosition(p: number, of: number) { this.set('pos', this.pos, of > 1 ? `${p}/${of}` : 'TT'); }
  setSection(name: string) { this.set('sect', this.sect, name); }
  setSpeed(ms: number) { this.set('speed', this.speed, String(Math.round(Math.max(0, ms) * 2.23694))); }

  /** big centre text: 5..1, GO, or null to hide */
  setCountdown(v: string | null) {
    if (v === this.last.count) return;
    this.last.count = v ?? '';
    this.count.hidden = v == null;
    this.count.textContent = v ?? '';
    this.count.classList.toggle('go', v === 'GO');
  }

  setSplits(title: string, rows: SplitRow[]) {
    const html = `<h4>${esc(title)}</h4>` + rows.map((r) => {
      const d = r.delta;
      const dcls = d == null ? '' : d > 0 ? 'up' : 'down';
      return `<div class="row${r.ms == null ? ' pending' : ''}"><span>${esc(r.name)}</span><span>${fmtTime(r.ms)}</span>` +
        `<span class="${dcls}">${d == null ? '' : fmtTime(d, true)}</span></div>`;
    }).join('');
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
      <header><div><h2 class="ui-title">SWEEPSTAKES</h2><div class="sub">${esc(v.courseLine)}</div></div>
        <span class="ui-chip net${v.online ? ' on' : ''}">${v.online ? 'online' : 'offline'}</span></header>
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
      <div class="keys">${esc(v.driveKeys)}</div>
      <div class="actions" style="margin-top:10px;justify-content:flex-end"><button class="ui-btn" data-act="close">Close (Esc)</button></div>`;
  }

  dispose() {
    for (const e of [this.root, this.count, this.splits, this.lobby, this.toastEl]) e.remove();
  }

  private set(k: keyof RaceHud['last'], el: HTMLElement, text: string) {
    if (this.last[k] === text) return;
    this.last[k] = text;
    el.textContent = text;
  }
}
