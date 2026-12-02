/**
 * UI panels that take the mouse: the weather panel (T), the race lobby (R), the full map (M) and the feedback box/list (G).
 * Opening one releases the pointer lock so it can be clicked; while any is open, that unlock is not a pause, so main.ts
 * keeps the "paused | click to resume" screen hidden. When the last one closes, onAllClosed (set by main.ts) takes the
 * pointer back; the key press or click that closed it is the user gesture requestPointerLock needs.
 */
const open = new Set<string>();

export const panels = {
  /** called when the last open panel closes (main.ts: re-lock the pointer, or show the pause screen if refused) */
  onAllClosed: null as null | (() => void),
  set(name: string, on: boolean) {
    const had = open.size > 0;
    if (on) open.add(name);
    else open.delete(name);
    if (had && open.size === 0) panels.onAllClosed?.();
  },
  any() { return open.size > 0; },
};
