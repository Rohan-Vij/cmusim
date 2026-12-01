import { ENDPOINT } from './store';
import type { FeedbackTag, PickIdentity } from './types';

/**
 * DOM for the feedback tool: the comment box (opens on a pin) and the tag list (key L). Built lazily on first
 * use; styles are injected once. Keys typed into these never reach the walk controls or the app's key
 * handlers (stopPropagation on the panel).
 */

const CSS = `
.fb-box, .fb-list, .fb-toast { position: fixed; z-index: 40; color: #f1eee8; background: rgba(20, 22, 26, 0.92);
  border: 1px solid rgba(255, 47, 180, 0.5); border-radius: 10px; box-shadow: 0 10px 30px rgba(0,0,0,0.35);
  font: 13px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; backdrop-filter: blur(8px); }
.fb-box { left: 50%; bottom: 64px; transform: translateX(-50%); width: min(560px, calc(100vw - 32px)); padding: 12px; }
.fb-box[hidden], .fb-list[hidden], .fb-toast[hidden] { display: none; }
.fb-kind { display: inline-block; padding: 1px 7px; margin-right: 6px; border-radius: 9px; background: #ff2fb4; color: #1a0512;
  font: 600 11px/1.6 ui-monospace, Consolas, monospace; text-transform: uppercase; letter-spacing: 0.04em; }
.fb-id { font: 12px/1.45 ui-monospace, Consolas, monospace; word-break: break-word; }
.fb-sub { margin-top: 2px; color: #b9b4ab; font: 11px/1.4 ui-monospace, Consolas, monospace; word-break: break-word; }
.fb-box textarea, .fb-item textarea { width: 100%; min-height: 64px; margin-top: 8px; padding: 8px; resize: vertical; border-radius: 6px;
  border: 1px solid rgba(255,255,255,0.15); background: rgba(0,0,0,0.35); color: inherit; font: 13px/1.4 system-ui, sans-serif; }
.fb-box textarea:focus, .fb-item textarea:focus { outline: 2px solid #ff2fb4; outline-offset: 0; }
.fb-hint { margin-top: 6px; color: #b9b4ab; font-size: 11px; display: flex; gap: 12px; flex-wrap: wrap; }
.fb-hint kbd { font: 11px ui-monospace, Consolas, monospace; padding: 0 4px; border-radius: 3px; background: rgba(255,255,255,0.12); }
.fb-list { right: 12px; top: 12px; bottom: 12px; width: min(420px, calc(100vw - 24px)); display: flex; flex-direction: column; }
.fb-list header { display: flex; align-items: center; gap: 8px; padding: 10px 12px; border-bottom: 1px solid rgba(255,255,255,0.08); }
.fb-list header h3 { margin: 0; font-size: 14px; flex: 1; }
.fb-list .fb-status { padding: 6px 12px; color: #b9b4ab; font-size: 11px; border-bottom: 1px solid rgba(255,255,255,0.06); word-break: break-all; }
.fb-items { overflow: auto; padding: 6px; flex: 1; }
.fb-item { display: grid; grid-template-columns: 96px 1fr; gap: 8px; padding: 8px; border-radius: 8px; }
.fb-item:hover, .fb-item.sel { background: rgba(255,255,255,0.06); }
.fb-item img, .fb-item .fb-noimg { width: 96px; height: 54px; object-fit: cover; border-radius: 4px; background: #000; cursor: pointer; }
.fb-item .fb-comment { white-space: pre-wrap; word-break: break-word; }
.fb-item .fb-actions { display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }
.fb-btn { border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: inherit; border-radius: 6px;
  padding: 3px 9px; font: 12px system-ui, sans-serif; cursor: pointer; }
.fb-btn:hover { border-color: #ff2fb4; }
.fb-btn.danger:hover { border-color: #ff4d5e; color: #ffb3ba; }
.fb-fixed { color: #7fdc8a; font-size: 11px; margin-left: 6px; }
.fb-unsynced { color: #ffb35c; font-size: 11px; margin-left: 6px; }
.fb-empty { padding: 24px 12px; color: #b9b4ab; text-align: center; }
.fb-toast { left: 50%; top: 16px; transform: translateX(-50%); padding: 8px 14px; pointer-events: none; }
`;

let styled = false;
function style() {
  if (styled) return;
  styled = true;
  const s = document.createElement('style');
  s.id = 'cmusim-feedback-style';
  s.textContent = CSS;
  document.head.appendChild(s);
}

const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);

/** keys typed in feedback UI stay there */
function isolate(el: HTMLElement) {
  for (const t of ['keydown', 'keyup', 'keypress'] as const) el.addEventListener(t, (e) => e.stopPropagation());
  for (const t of ['mousedown', 'mouseup', 'click', 'wheel'] as const) el.addEventListener(t, (e) => e.stopPropagation());
}

export function describe(p: PickIdentity): { kind: string; title: string; sub: string } {
  const sub: string[] = [];
  switch (p.kind) {
    case 'building':
      if (p.part) sub.push(`part ${p.part.id} (${p.part.kind}) · height ${p.part.height} m from ${p.part.heightSource} · roof ${p.part.roofShape}/${p.part.roofSource}${p.part.lidarHeight != null ? ` · lidar ${p.part.lidarHeight}` : ''}`);
      if (p.flags.length) sub.push(`flags: ${p.flags.join(', ')}`);
      break;
    case 'hero': sub.push(`glb ${p.glb ?? '?'} · mesh ${p.mesh ?? '?'}${p.node ? ` · node ${p.node} · material ${p.nodeMaterial}` : ''}`); break;
    case 'landscape': sub.push(`${p.source === 'spec' ? `spec area ${p.area ?? '?'}` : 'OSM streets.json'} · ${p.match}${p.matchDistance != null ? ` (${p.matchDistance} m)` : ''} · mesh ${p.mesh}${p.instanceId != null ? ` #${p.instanceId}` : ''}`); break;
    case 'tree': sub.push(`${p.treeKind ?? ''} h ${p.h ?? '?'} m r ${p.r ?? '?'} m · ${p.match} · mesh ${p.mesh}`); break;
    case 'terrain': sub.push(`ground class ${p.groundClass}${p.area ? ` · area ${p.area}` : ''}`); break;
    case 'bridge': sub.push(`mesh ${p.mesh}`); break;
    case 'sky': sub.push(`sun ${p.sunElevation}° · ${p.weather} · cloud ${p.cloudCover}`); break;
    default: sub.push(`material ${p.material ?? '?'}`);
  }
  sub.push(`owner: ${p.owner}`);
  return { kind: p.kind, title: p.label, sub: sub.join('\n') };
}

/** The comment box. resolve(text) on Enter, resolve(null) on Esc. */
export class CommentBox {
  private el: HTMLDivElement | null = null;
  private area!: HTMLTextAreaElement;
  private head!: HTMLDivElement;
  private done: ((v: string | null) => void) | null = null;

  get open() { return !!this.el && !this.el.hidden; }

  private build() {
    style();
    const el = document.createElement('div');
    el.className = 'fb-box';
    el.hidden = true;
    el.innerHTML = `<div class="fb-head"></div><textarea placeholder="What looks wrong here?" aria-label="Feedback comment"></textarea>
      <div class="fb-hint"><span><kbd>Enter</kbd> save</span><span><kbd>Shift+Enter</kbd> new line</span><span><kbd>Esc</kbd> cancel</span></div>`;
    isolate(el);
    this.head = el.querySelector('.fb-head')!;
    this.area = el.querySelector('textarea')!;
    this.area.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        const v = this.area.value.trim();
        this.finish(v);
      } else if (e.key === 'Escape') {
        e.preventDefault();
        this.finish(null);
      }
    });
    document.body.appendChild(el);
    this.el = el;
  }

  ask(identity: PickIdentity, initial = ''): Promise<string | null> {
    if (!this.el) this.build();
    this.done?.(null);
    const d = describe(identity);
    this.head.innerHTML = `<div class="fb-id"><span class="fb-kind">${esc(d.kind)}</span>${esc(d.title)}</div><div class="fb-sub">${esc(d.sub)}</div>`;
    this.area.value = initial;
    this.el!.hidden = false;
    // after the key that opened the box has been handled (so a 'g' doesn't land in the box)
    setTimeout(() => this.area.focus(), 0);
    return new Promise((res) => { this.done = res; });
  }

  /** for scripted use: fill and submit */
  submit(text: string) { if (this.open) this.finish(text); }
  cancel() { if (this.open) this.finish(null); }

  private finish(v: string | null) {
    if (this.el) this.el.hidden = true;
    this.area?.blur();
    const d = this.done;
    this.done = null;
    d?.(v);
  }
}

export interface ListActions {
  go(tag: FeedbackTag): void;
  select(tag: FeedbackTag | null): void;
  edit(tag: FeedbackTag, comment: string): void;
  remove(tag: FeedbackTag): void;
  download(): void;
  markersAlways(on?: boolean): boolean;
  close(): void;
}

/** The tag list panel (key L). */
export class ListPanel {
  private el: HTMLDivElement | null = null;
  private items!: HTMLDivElement;
  private status!: HTMLDivElement;
  private selected: string | null = null;
  private editing: string | null = null;

  constructor(private readonly actions: ListActions) {}

  get open() { return !!this.el && !this.el.hidden; }

  private build() {
    style();
    const el = document.createElement('div');
    el.className = 'fb-list';
    el.hidden = true;
    el.innerHTML = `<header><h3>Feedback tags</h3>
      <button class="fb-btn" data-a="markers" title="Show tag markers while walking (one draw call)"></button>
      <button class="fb-btn" data-a="download" title="Download every tag as JSONL">Download</button>
      <button class="fb-btn" data-a="close" title="Close (L)">Close</button></header>
      <div class="fb-status"></div><div class="fb-items"></div>`;
    isolate(el);
    el.addEventListener('keydown', (e) => {
      if ((e.key === 'Escape' || (e.key.toLowerCase() === 'l' && !(e.target instanceof HTMLTextAreaElement))) && !this.editing) { e.preventDefault(); this.actions.close(); }
    });
    el.querySelector('header')!.addEventListener('click', (e) => {
      const a = (e.target as HTMLElement).closest('button')?.dataset.a;
      if (a === 'download') this.actions.download();
      else if (a === 'close') this.actions.close();
      else if (a === 'markers') { this.actions.markersAlways(!this.actions.markersAlways()); this.syncMarkersButton(); }
    });
    this.items = el.querySelector('.fb-items')!;
    this.status = el.querySelector('.fb-status')!;
    document.body.appendChild(el);
    this.el = el;
    this.syncMarkersButton();
  }

  private syncMarkersButton() {
    const b = this.el?.querySelector<HTMLButtonElement>('[data-a="markers"]');
    if (b) b.textContent = this.actions.markersAlways() ? 'Markers: always' : 'Markers: panel';
  }

  show(tags: FeedbackTag[], status: string) {
    if (!this.el) this.build();
    this.el!.hidden = false;
    this.render(tags, status);
    this.el!.tabIndex = -1;
    this.el!.focus();
  }

  hide() {
    if (this.el) this.el.hidden = true;
    this.editing = null;
    this.selected = null;
  }

  render(tags: FeedbackTag[], status: string) {
    if (!this.el || this.el.hidden) return;
    this.status.textContent = status;
    if (!tags.length) {
      this.items.innerHTML = '<div class="fb-empty">No tags yet. Aim at something and press <b>G</b> (or middle-click).</div>';
      return;
    }
    this.items.innerHTML = '';
    for (const t of [...tags].reverse()) {
      const d = describe(t.pick);
      const row = document.createElement('div');
      row.className = 'fb-item' + (t.id === this.selected ? ' sel' : '');
      const src = !t.thumbnail ? '' : t.thumbnail.startsWith('data:') ? t.thumbnail : `${ENDPOINT}/${t.thumbnail}`;
      const when = new Date(t.updated ?? t.time).toLocaleString();
      row.innerHTML = `${src ? `<img alt="" src="${esc(src)}">` : '<div class="fb-noimg"></div>'}
        <div><div class="fb-id"><span class="fb-kind">${esc(d.kind)}</span>${esc(d.title)}${t.status === 'fixed' ? '<span class="fb-fixed">fixed</span>' : ''}${t.synced === false ? '<span class="fb-unsynced">local only</span>' : ''}</div>
        <div class="fb-sub">${esc(when)}</div>
        ${this.editing === t.id ? `<textarea>${esc(t.comment)}</textarea>` : `<div class="fb-comment">${esc(t.comment || '(no comment)')}</div>`}
        <div class="fb-actions">${this.editing === t.id
          ? '<button class="fb-btn" data-a="save">Save</button><button class="fb-btn" data-a="cancel">Cancel</button>'
          : '<button class="fb-btn" data-a="go">Go there</button><button class="fb-btn" data-a="edit">Edit</button><button class="fb-btn danger" data-a="delete">Delete</button>'}</div></div>`;
      row.addEventListener('click', (e) => {
        const a = (e.target as HTMLElement).closest('button')?.dataset.a;
        if (!a) {
          if ((e.target as HTMLElement).tagName === 'TEXTAREA') return;
          this.selected = this.selected === t.id ? null : t.id;
          this.actions.select(this.selected ? t : null);
          this.render(tags, status);
          return;
        }
        if (a === 'go') { this.selected = t.id; this.actions.go(t); }
        else if (a === 'edit') { this.editing = t.id; this.render(tags, status); row.ownerDocument.querySelector<HTMLTextAreaElement>('.fb-item textarea')?.focus(); }
        else if (a === 'cancel') { this.editing = null; this.render(tags, status); }
        else if (a === 'save') {
          const v = row.querySelector('textarea')?.value.trim() ?? t.comment;
          this.editing = null;
          this.actions.edit(t, v);
        } else if (a === 'delete') {
          if (confirm(`Delete this tag?\n\n${t.comment}`)) this.actions.remove(t);
        }
      });
      const ta = row.querySelector('textarea');
      ta?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); this.editing = null; this.actions.edit(t, ta.value.trim()); }
        else if (e.key === 'Escape') { e.preventDefault(); this.editing = null; this.render(tags, status); }
      });
      this.items.appendChild(row);
    }
  }
}

/** short status line at the top of the screen */
export class Toast {
  private el: HTMLDivElement | null = null;
  private timer = 0;
  show(text: string, ms = 2600) {
    style();
    if (!this.el) {
      this.el = document.createElement('div');
      this.el.className = 'fb-toast';
      this.el.setAttribute('role', 'status');
      document.body.appendChild(this.el);
    }
    this.el.textContent = text;
    this.el.hidden = false;
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => { if (this.el) this.el.hidden = true; }, ms);
  }
}
