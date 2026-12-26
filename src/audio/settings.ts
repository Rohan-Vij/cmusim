/**
 * The sound settings: volume 0..1 and mute, kept in localStorage ('cmusim:sound'), shared by the weather panel's Sound row,
 * the touch menu and key U (src/app/sound.ts). Tiny and free of audio code: it is in the main chunk, the engine is not.
 */
const KEY = 'cmusim:sound';
/** moderate: the mix peaks around -9 dBFS here */
export const DEFAULT_VOLUME = 0.6;

export function parseSound(s: string | null): { volume: number; muted: boolean } {
  try {
    const o = JSON.parse(s ?? '') as { v?: unknown; m?: unknown } | null;
    const v = Number(o?.v);
    return { volume: o && typeof o.v === 'number' && v >= 0 && v <= 1 ? v : DEFAULT_VOLUME, muted: o?.m === true };
  } catch { return { volume: DEFAULT_VOLUME, muted: false }; }
}

const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const listeners = new Set<() => void>();
const state = parseSound(typeof localStorage === 'undefined' ? null : read());

function changed() {
  try { localStorage.setItem(KEY, JSON.stringify({ v: state.volume, m: state.muted })); } catch { /* storage blocked */ }
  for (const f of listeners) f();
}

export const sound = {
  get volume() { return state.volume; },
  get muted() { return state.muted; },
  /** nothing to hear: muted, or the slider at zero */
  get off() { return state.muted || state.volume <= 0; },
  /** moving the slider also unmutes */
  setVolume(v: number) {
    state.volume = Math.round(Math.min(1, Math.max(0, v)) * 100) / 100;
    if (state.volume > 0) state.muted = false;
    changed();
  },
  /** mute / unmute; unmuting a slider left at zero brings the default back */
  toggle() {
    if (state.volume <= 0) { state.volume = DEFAULT_VOLUME; state.muted = false; } else state.muted = !state.muted;
    changed();
  },
  subscribe(f: () => void) { listeners.add(f); return () => { listeners.delete(f); }; },
};
