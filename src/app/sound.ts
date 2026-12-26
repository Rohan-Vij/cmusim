import type { Avatar } from '../avatar/avatar';
import type { SoundHandle } from '../audio';
import { sound } from '../audio/settings';
import type { SoundWorld } from '../audio/world';

/**
 * Sound, as the shell sees it. Nothing exists before the click that enters: the browser only lets a page make sound from
 * the player's own click or key, so the AudioContext is made inside that event; the engine (src/audio, its own chunk) and
 * the recordings are fetched after it, and not at all while muted. Silent on the pause screen, suspended in a hidden tab
 * and while there is nothing to hear. U mutes; the volume is in the weather panel (T). No audio device, or a browser
 * without Web Audio: everything here does nothing.
 */
export interface SoundDeps {
  app: SoundWorld;
  objects: Parameters<typeof import('../audio').startAudio>[2];
  overlay: HTMLElement;
  social: { onRemoteAvatar(fn: (a: Avatar, anim: string) => void): void };
}
export interface SoundShell { update(dt: number): void; readonly handle: SoundHandle | null; readonly ctx: AudioContext | null }

export function installSound(d: SoundDeps): SoundShell {
  let ctx: AudioContext | null = null, handle: SoundHandle | null = null, dead = false, live = false, quietT = 0;

  /** in a click or key press */
  const start = () => {
    if (dead || sound.off || document.hidden) return;
    try {
      if (!ctx) {
        const session = (navigator as unknown as { audioSession?: { type: string } }).audioSession;
        if (session) session.type = 'ambient'; // iOS: beside the player's own music, and quiet with the ring switch
        const C = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
        if (!C) { dead = true; return; }
        ctx = new C();
        void import('../audio').then((m) => { handle = m.startAudio(ctx!, d.app, d.objects); d.social.onRemoteAvatar((a, anim) => { if (live) handle!.remote(a, anim); }); })
          .catch((e) => { dead = true; console.warn('sound:', e); void ctx?.close().catch(() => {}); });
      }
      if (ctx.state !== 'running') void ctx.resume().catch(() => {});
    } catch (e) { dead = true; console.warn('sound:', e); }
  };

  const entered = () => d.overlay.hidden;
  d.overlay.addEventListener('click', start);
  // resumed late, unmuted, taken over by a phone call: the next press brings it back
  const press = () => { if (entered() && ctx?.state !== 'running') start(); };
  for (const t of ['pointerdown', 'pointerup', 'keydown']) addEventListener(t, press, { capture: true, passive: true });
  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyU' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target as HTMLElement | null;
    if (t && ((t.tagName === 'INPUT' && (t as HTMLInputElement).type !== 'range') || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    sound.toggle();
    if (entered()) start();
  });
  sound.subscribe(() => { if (live) handle?.volume(sound.off ? 0 : sound.volume); });
  document.addEventListener('visibilitychange', () => {
    if (!ctx || dead) return;
    if (document.hidden) { handle?.volume(0); live = false; void ctx.suspend().catch(() => {}); }
  });

  return {
    get handle() { return handle; },
    get ctx() { return ctx; },
    update(dt) {
      if (!handle || !ctx || dead) return;
      const on = !sound.off && entered() && !document.hidden;
      if (on !== live) {
        live = on; quietT = 0;
        if (on && ctx.state !== 'running') void ctx.resume().catch(() => {});
        handle.volume(on ? sound.volume : 0);
      }
      if (on) { if (ctx.state === 'running') handle.update(dt); }
      else if (quietT < 1 && (quietT += dt) >= 1) void ctx.suspend().catch(() => {}); // faded out
    },
  };
}
