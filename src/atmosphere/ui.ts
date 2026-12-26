/**
 * Weather panel (toggle with T or the corner button): live ⟷ manual, weather modes,
 * time of day + time speed, current conditions and last sync, and the Graphics quality picker
 * (Auto / Low / Medium / High / Ultra: src/render/qualityControl.ts) and the Sound row (src/audio/settings.ts). Never keeps keyboard focus,
 * so walking controls keep working; opening it with T releases the mouse.
 */
import { sound } from '../audio/settings';
import { env, fahrenheit } from '../env';
import { choiceLabel, CHOICES, qualityTitle, type QualityChoice } from '../render/qualityAuto';
import { graphics } from '../render/qualityControl';
import { panels } from '../ui/panels';
import { nyWallClock } from './astro';
import { MODES, PRESETS, type WeatherMode } from './weather';
import type { Atmosphere } from './index';

const ICONS: Record<WeatherMode | 'live', string> = {
  clear: '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4M5.3 5.3l1.7 1.7M17 17l1.7 1.7M5.3 18.7 7 17M17 7l1.7-1.7"/>',
  partly_cloudy: '<path d="M9 4.5v1.6M3.8 9.7h1.6M5.3 6l1.1 1.1M12.7 6l-1.1 1.1"/><path d="M6.6 11.2a3.4 3.4 0 0 1 6-2.4"/><path d="M8 19.5h9.2a3.6 3.6 0 0 0 .4-7.2 5 5 0 0 0-9.6 1.4A2.9 2.9 0 0 0 8 19.5z"/>',
  overcast: '<path d="M6.5 18.5h11a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 6.5 18.5z"/>',
  fog: '<path d="M4 9h16M6 13h12M4 17h16M8 21h8"/><path d="M7 6.5a5 5 0 0 1 10 0"/>',
  drizzle: '<path d="M6.5 14.5h11a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 6.5 14.5z"/><path d="M8 18v1M12 18v1M16 18v1"/>',
  rain: '<path d="M6.5 13.5h11a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 6.5 13.5z"/><path d="M8 16.5l-1 3.5M12 16.5l-1 3.5M16 16.5l-1 3.5"/>',
  thunderstorm: '<path d="M6.5 13h11a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 6.5 13z"/><path d="M12.5 13.5 10 18h3.5l-2 4"/>',
  sleet: '<path d="M6.5 13.5h11a4 4 0 0 0 .5-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 6.5 13.5z"/><path d="M8 16.5l-1 3.5M16 16.5l-1 3.5"/><circle cx="12" cy="18.5" r=".9"/>',
  snow: '<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/><path d="M9.5 4.5 12 6l2.5-1.5M9.5 19.5 12 18l2.5 1.5"/>',
  blizzard: '<path d="M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/><circle cx="18" cy="7" r=".9"/><circle cx="20" cy="19" r=".9"/>',
  live: '<circle cx="12" cy="12" r="2.2"/><path d="M7.8 7.8a6 6 0 0 0 0 8.4M16.2 7.8a6 6 0 0 1 0 8.4M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14"/>',
};
const SHORT: Partial<Record<WeatherMode, string>> = { partly_cloudy: 'Partly', thunderstorm: 'Storm' };
const SPEEDS: [string, number][] = [['❚❚', 0], ['1×', 1], ['60×', 60], ['10 min/s', 600], ['1 h/s', 3600]];
const svg = (body: string) => `<svg viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const pad = (n: number) => String(n).padStart(2, '0');

export class WeatherPanel {
  private readonly atm: Atmosphere;
  readonly button: HTMLButtonElement;
  readonly panel: HTMLDivElement;
  private readonly q: <T extends HTMLElement>(sel: string) => T;
  private open = false;
  private acc = 1;
  private buttonHtml = '';
  private sliding = false;

  constructor(atm: Atmosphere) {
    this.atm = atm;
    this.button = document.createElement('button');
    this.button.id = 'wx-toggle';
    this.button.className = 'ui-panel';
    this.button.type = 'button';
    this.button.title = 'Weather & time (T)';
    this.panel = document.createElement('div');
    this.panel.id = 'wx-panel';
    this.panel.className = 'ui-panel solid';
    this.panel.hidden = true;
    this.panel.innerHTML = `
      <header>
        <div class="wx-now"><span class="wx-icon" data-k="icon"></span><span class="wx-temp" data-k="temp"></span></div>
        <div class="wx-desc"><b data-k="cond"></b><small data-k="sync"></small></div>
      </header>
      <div class="wx-row">
        <span class="wx-label">Source</span>
        <div class="wx-seg">
          <button type="button" data-live="1">${svg(ICONS.live)}Live</button>
          <button type="button" data-live="0">Manual</button>
        </div>
      </div>
      <div class="wx-modes">${MODES.map((m) => `<button type="button" data-mode="${m}" title="${PRESETS[m].name}">${svg(ICONS[m])}<span>${SHORT[m] ?? PRESETS[m].name}</span></button>`).join('')}</div>
      <div class="wx-row wx-time">
        <span class="wx-label">Time</span>
        <span class="wx-clock" data-k="clock"></span>
        <button type="button" class="wx-now-btn" data-now>Now</button>
      </div>
      <input type="range" min="0" max="1439" step="1" data-k="slider" aria-label="Time of day" />
      <div class="wx-speeds">${SPEEDS.map(([l, n]) => `<button type="button" data-speed="${n}">${l}</button>`).join('')}</div>
      <div class="wx-gfx">
        <div class="wx-row"><span class="wx-label">Graphics</span><small class="wx-q-note" data-k="qnote"></small></div>
        <div class="wx-seg wx-q">${CHOICES.map((c) => `<button type="button" data-q="${c}"${c === 'ultra' ? ' title="Ultra: for powerful GPUs"' : ''}>${c === 'auto' ? 'Auto' : c === 'medium' ? 'Med' : qualityTitle(c)}</button>`).join('')}</div>
      </div>
      <div class="wx-row wx-sound">
        <span class="wx-label">Sound</span>
        <input type="range" min="0" max="100" step="1" data-k="volume" aria-label="Sound volume" />
        <button type="button" class="wx-now-btn" data-mute title="Mute (U)"></button>
      </div>
      <details class="wx-credits"><summary>Sound credits</summary><div data-k="credits"></div></details>
      <footer><span data-k="sun"></span><span><kbd>T</kbd> close</span></footer>`;
    document.body.append(this.button, this.panel);
    this.q = <T extends HTMLElement>(sel: string) => this.panel.querySelector(sel) as T;

    const noFocus = (e: Event) => (e.currentTarget as HTMLElement).blur();
    this.button.addEventListener('click', (e) => { noFocus(e); this.toggle(); });
    this.panel.querySelectorAll<HTMLButtonElement>('button').forEach((b) => b.addEventListener('click', (e) => {
      noFocus(e);
      if (b.dataset.live) this.atm.setLive(b.dataset.live === '1');
      else if (b.dataset.mode) this.atm.setMode(b.dataset.mode);
      else if (b.dataset.speed != null) this.atm.setTimeScale(Number(b.dataset.speed));
      else if (b.hasAttribute('data-now')) this.atm.setRealTime();
      else if (b.hasAttribute('data-mute')) sound.toggle();
      else if (b.dataset.q) graphics.choose(b.dataset.q as QualityChoice);
      this.refresh();
    }));
    graphics.subscribe(() => this.refreshGraphics());
    const slider = this.q<HTMLInputElement>('[data-k=slider]');
    slider.addEventListener('input', () => { this.sliding = true; this.atm.setMinuteOfDay(Number(slider.value)); });
    slider.addEventListener('change', () => { this.sliding = false; slider.blur(); });
    const volume = this.q<HTMLInputElement>('[data-k=volume]');
    volume.addEventListener('input', () => sound.setVolume(Number(volume.value) / 100));
    volume.addEventListener('change', () => volume.blur());
    sound.subscribe(() => this.refreshSound());
    const credits = this.panel.querySelector<HTMLDetailsElement>('.wx-credits')!;
    credits.addEventListener('toggle', () => { if (credits.open) void import('../audio/credits').then((m) => m.fillCredits(this.q('[data-k=credits]'))); });
    // keep the panel's clicks away from the "click to walk" overlay behind it
    for (const el of [this.panel, this.button]) el.addEventListener('pointerdown', (e) => e.stopPropagation());
    addEventListener('keydown', (e) => {
      if (e.code !== 'KeyT' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === 'INPUT' && (t as HTMLInputElement).type === 'text' || t.isContentEditable)) return;
      this.toggle();
    });
    document.addEventListener('pointerlockchange', () => {
      if (document.pointerLockElement) (document.activeElement as HTMLElement | null)?.blur?.();
    });
    this.refresh();
  }

  toggle(force?: boolean) {
    this.open = force ?? !this.open;
    this.panel.hidden = !this.open;
    this.button.classList.toggle('on', this.open);
    panels.set('weather', this.open); // before the unlock event, so it isn't treated as a pause
    if (this.open && document.pointerLockElement) document.exitPointerLock();
    this.refresh();
  }

  /** cheap periodic refresh (clock, sync age) */
  tick(dt: number) {
    this.acc += dt;
    if (this.acc < 0.5) return;
    this.acc = 0;
    this.refresh();
  }

  refresh() {
    const a = this.atm;
    if (!this.q) return;
    const temp = env.temperatureC != null ? `${fahrenheit(env.temperatureC)}°` : '–';
    const night = env.night > 0.6;
    const iconMode: WeatherMode = a.mode;
    const iconSvg = night && (iconMode === 'clear') ? svg('<path d="M19 14.5A7.5 7.5 0 1 1 9.5 5a6 6 0 0 0 9.5 9.5z"/>') : svg(ICONS[iconMode]);
    const cond = a.live ? (a.liveData?.description ?? (a.liveStatus === 'error' ? 'Clear (offline)' : 'Syncing…')) : PRESETS[a.mode].name;
    const html = `${iconSvg}<span>${temp}</span>`;
    if (html !== this.buttonHtml) { this.buttonHtml = html; this.button.innerHTML = html; } // skip re-parsing an unchanged SVG
    this.button.title = `Weather & time (T): ${cond}`;
    if (!this.open) return;

    this.q('[data-k=icon]').innerHTML = iconSvg;
    this.q('[data-k=temp]').textContent = env.temperatureC != null ? `${fahrenheit(env.temperatureC)}°F` : '–';
    this.q('[data-k=cond]').textContent = cond;
    let sync = 'Manual';
    if (a.live) {
      if (a.liveStatus === 'loading') sync = 'Live | syncing…';
      else if (a.liveStatus === 'error') sync = `Live | offline (${a.liveError || 'no connection'})`;
      else if (a.liveData) {
        const mins = Math.floor((Date.now() - a.liveData.fetchedAt) / 60000);
        sync = `Live | synced ${mins < 1 ? 'just now' : `${mins} min ago`} | wind ${a.liveData.windSpeed.toFixed(0)} m/s`;
      }
    } else if (a.liveData) sync = `Manual | live is ${a.liveData.description.toLowerCase()}, ${fahrenheit(a.liveData.temperatureC)}°F`;
    this.q('[data-k=sync]').textContent = sync;

    this.panel.querySelectorAll<HTMLButtonElement>('[data-live]').forEach((b) => b.classList.toggle('on', (b.dataset.live === '1') === a.live));
    this.panel.querySelectorAll<HTMLButtonElement>('[data-mode]').forEach((b) => {
      b.classList.toggle('on', b.dataset.mode === a.mode);
      b.classList.toggle('live', a.live);
    });
    const w = nyWallClock(a.simTime);
    const speed = a.realClock ? '' : a.timeScale === 0 ? ' | paused' : ` | ${a.timeScale}×`;
    this.q('[data-k=clock]').textContent = `${pad(w.h)}:${pad(w.mi)} | ${MONTHS[w.mo - 1]} ${w.d}${speed}`;
    if (!this.sliding) this.q<HTMLInputElement>('[data-k=slider]').value = String(w.h * 60 + w.mi);
    this.q('[data-now]').classList.toggle('on', a.realClock);
    this.panel.querySelectorAll<HTMLButtonElement>('[data-speed]').forEach((b) =>
      b.classList.toggle('on', !a.realClock && Number(b.dataset.speed) === a.timeScale));
    const el = env.sunElevation;
    const moon = ['New', 'Waxing crescent', 'First quarter', 'Waxing gibbous', 'Full', 'Waning gibbous', 'Last quarter', 'Waning crescent'][Math.round(env.moonPhase * 8) % 8];
    this.q('[data-k=sun]').textContent = `Sun ${el >= 0 ? '+' : ''}${el.toFixed(0)}° | ${moon} moon`;
    this.refreshGraphics();
    this.refreshSound();
  }

  /** the Sound row: the slider where the volume is (at zero while muted) */
  private refreshSound() {
    if (!this.open || !this.q) return;
    this.q<HTMLInputElement>('[data-k=volume]').value = String(sound.muted ? 0 : Math.round(sound.volume * 100));
    const b = this.q('[data-mute]');
    b.textContent = sound.off ? 'Muted' : 'Mute';
    b.classList.toggle('on', sound.off);
  }

  /** the Graphics row: the choice lit, what Auto resolved to, the preset compiling */
  private refreshGraphics() {
    if (!this.open || !this.q) return;
    const g = graphics.state;
    this.panel.querySelectorAll<HTMLButtonElement>('[data-q]').forEach((b) => {
      b.classList.toggle('on', b.dataset.q === g.choice);
      b.classList.toggle('busy', g.preparing !== null && b.dataset.q === g.choice);
      if (b.dataset.q === 'auto') b.textContent = g.choice === 'auto' ? choiceLabel('auto', g.auto) : 'Auto';
    });
    let note: string;
    if (g.preparing) note = `Preparing ${g.preparing[0].toUpperCase()}${g.preparing.slice(1)}…`;
    else if (g.choice === 'ultra') note = 'for powerful GPUs';
    else if (g.choice === 'auto') note = g.autoStep ? 'detected, steps down if slow' : 'detected';
    else note = g.url ? 'set by ?quality= in the URL' : 'your choice';
    this.q('[data-k=qnote]').textContent = note;
  }
}
