import { panels } from '../ui/panels';
import { fmtTime, type LeaderEntry, type Race, type Racer } from './core';

/**
 * Race DOM: the in-race HUD (countdown, timer, position, section, splits), the lobby panel (time trial, create /
 * join / start / leave, open races, leaderboard) and the results card. Styles are injected once from here.
 */

const CSS = `
#race-hud { position: fixed; top: 12px; left: 50%; transform: translateX(-50%); z-index: 18; pointer-events: none;
  display: flex; gap: 10px; align-items: stretch; font: 600 13px/1.2 ui-monospace, Consolas, monospace; color: var(--text, #f1eee8); }
#race-hud[hidden], #race-count[hidden], #race-splits[hidden], #race-lobby[hidden], #race-toast[hidden] { display: none; }
#race-hud .rh-box { background: var(--panel, rgba(20,22,26,.78)); border-radius: 8px; padding: 6px 12px; min-width: 70px; text-align: center;
  border: 1px solid rgba(255,255,255,.06); }
#race-hud .rh-k { display: block; font-size: 10px; letter-spacing: .12em; color: var(--muted, #b9b4ab); text-transform: uppercase; }
#race-hud .rh-v { display: block; font-size: 22px; font-variant-numeric: tabular-nums; }
#race-hud .rh-timer .rh-v { font-size: 28px; min-width: 128px; }
#race-count { position: fixed; inset: 0; display: grid; place-items: center; z-index: 19; pointer-events: none;
  font: 400 min(30vw, 240px)/1 "VT323", ui-monospace, monospace; color: #fff; text-shadow: 0 0 24px rgba(196,18,48,.9), 6px 6px 0 #4a0610; }
#race-count.go { color: #ffe066; }
#race-splits { position: fixed; right: 12px; top: 64px; z-index: 18; pointer-events: none; min-width: 230px;
  background: var(--panel, rgba(20,22,26,.78)); border-radius: 8px; padding: 8px 10px; font: 12px/1.5 ui-monospace, Consolas, monospace; }
#race-splits h4 { margin: 0 0 4px; font-size: 10px; letter-spacing: .14em; color: var(--muted, #b9b4ab); font-weight: 600; }
#race-splits .row { display: grid; grid-template-columns: 1fr auto auto; gap: 10px; font-variant-numeric: tabular-nums; }
#race-splits .row.pending { color: var(--muted, #b9b4ab); }
#race-splits .up { color: #ff7a8a; } #race-splits .down { color: #7ee2a8; }
#race-lobby { position: fixed; left: 50%; top: 50%; transform: translate(-50%, -50%); z-index: 25; width: min(560px, calc(100vw - 32px));
  max-height: calc(100vh - 48px); overflow: auto; padding: 16px 18px; border-radius: 12px; background: rgba(18,19,23,.94);
  border: 1px solid rgba(196,18,48,.45); box-shadow: 0 16px 40px rgba(0,0,0,.4); font: 14px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; }
#race-lobby header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 8px; }
#race-lobby h2 { margin: 0; font: 400 34px/1 "VT323", ui-monospace, monospace; color: #ff6b7e; letter-spacing: .03em; }
#race-lobby .sub { color: var(--muted, #b9b4ab); font-size: 12px; }
#race-lobby .net { font-size: 11px; padding: 2px 8px; border-radius: 10px; background: rgba(255,255,255,.08); }
#race-lobby .net.on { background: rgba(80,200,130,.18); color: #8be8b0; }
#race-lobby section { margin-top: 12px; }
#race-lobby h3 { margin: 0 0 6px; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: var(--muted, #b9b4ab); }
#race-lobby button { font: 600 13px/1 system-ui, sans-serif; color: #fff; background: #c41230; border: 0; border-radius: 6px;
  padding: 8px 12px; cursor: pointer; }
#race-lobby button.ghost { background: rgba(255,255,255,.08); }
#race-lobby button:disabled { opacity: .45; cursor: default; }
#race-lobby .actions { display: flex; flex-wrap: wrap; gap: 8px; }
#race-lobby .list { display: grid; gap: 4px; }
#race-lobby .item { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 6px 8px; border-radius: 6px;
  background: rgba(255,255,255,.04); font-variant-numeric: tabular-nums; }
#race-lobby .item.me { outline: 1px solid rgba(196,18,48,.6); }
#race-lobby .muted { color: var(--muted, #b9b4ab); font-size: 12px; }
#race-lobby table { width: 100%; border-collapse: collapse; font: 12px/1.6 ui-monospace, Consolas, monospace; }
#race-lobby td { padding: 0 4px; } #race-lobby td:last-child { text-align: right; }
#race-lobby .keys { margin-top: 12px; color: var(--muted, #b9b4ab); font-size: 12px; }
#race-toast { position: fixed; left: 50%; top: 96px; transform: translateX(-50%); z-index: 19; pointer-events: none;
  background: var(--panel, rgba(20,22,26,.78)); border-radius: 8px; padding: 6px 14px; font: 600 14px/1.3 system-ui, sans-serif; }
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
      <div class="rh-box rh-pos"><span class="rh-k">pos</span><span class="rh-v">-</span></div>
      <div class="rh-box rh-timer"><span class="rh-k">time</span><span class="rh-v">0:00.00</span></div>
      <div class="rh-box rh-sect"><span class="rh-k">section</span><span class="rh-v" style="font-size:15px;padding-top:4px">-</span></div>
      <div class="rh-box rh-speed"><span class="rh-k">mph</span><span class="rh-v">0</span></div>`);
    this.pos = this.root.querySelector('.rh-pos .rh-v')!;
    this.timer = this.root.querySelector('.rh-timer .rh-v')!;
    this.sect = this.root.querySelector('.rh-sect .rh-v')!;
    this.speed = this.root.querySelector('.rh-speed .rh-v')!;
    this.count = el('race-count');
    this.splits = el('race-splits');
    this.lobby = el('race-lobby');
    this.toastEl = el('race-toast');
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
      <header><div><h2>SWEEPSTAKES</h2><div class="sub">${esc(v.courseLine)}</div></div>
        <span class="net${v.online ? ' on' : ''}">${v.online ? 'online' : 'offline'}</span></header>
      ${cur ? `<section><h3>${cur.solo ? 'Time trial' : `Race ${esc(cur.id)}`} | ${cur.status}</h3><div class="list">${cur.racers.map(racerRow).join('')}</div>
        <div class="actions" style="margin-top:8px">
          ${cur.status === 'lobby' ? `<button data-act="start" ${amHost ? '' : 'disabled'}>${amHost ? 'Start countdown' : 'Waiting for host'}</button>` : ''}
          <button class="ghost" data-act="leave">${cur.status === 'finished' ? 'Close race' : 'Leave'}</button>
        </div></section>` : `<section><h3>Race</h3><div class="actions">
          <button data-act="solo">Solo time trial</button>
          <button data-act="create" ${v.online ? '' : 'disabled title="needs the multiplayer server"'}>Create race</button>
        </div></section>`}
      ${!cur && v.online ? `<section><h3>Open races</h3><div class="list">${open.length ? open.map((r) =>
        `<div class="item"><span>${esc(r.racers.find((x) => x.id === r.host)?.name ?? r.host)}'s race <span class="muted">${r.racers.length} racer${r.racers.length === 1 ? '' : 's'}</span></span>` +
        `<button data-act="join" data-id="${esc(r.id)}">Join</button></div>`).join('') : '<span class="muted">none open: create one</span>'}</div>
        ${live.length ? `<div class="muted" style="margin-top:6px">${live.length} race${live.length === 1 ? '' : 's'} on the course now</div>` : ''}</section>` : ''}
      <section><h3>Leaderboard${v.online ? '' : ' (this browser)'}</h3>${v.leaderboard.length ? `<table>${v.leaderboard.slice(0, 10).map((e, i) =>
        `<tr><td>${i + 1}</td><td>${esc(e.name)}</td><td class="muted">${e.solo ? 'TT' : 'race'}</td><td>${fmtTime(e.ms)}</td></tr>`).join('')}</table>` : '<span class="muted">no times yet</span>'}</section>
      <div class="keys">${esc(v.driveKeys)}</div>
      <div class="actions" style="margin-top:10px;justify-content:flex-end"><button class="ghost" data-act="close">Close (Esc)</button></div>`;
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
