/**
 * Keeps the page from running far ahead of the GPU.
 *
 * WebGL takes a frame's commands long before the GPU has drawn them. Where a frame costs the GPU more than one screen
 * refresh, the browser may let the page queue frame after frame: what is on screen then lags the controls by a second or
 * more, and once the queue is full the page stands still until it has drained (single "frames" of 0.5 to 2 s, although the
 * GPU never paused). In a window browsers mostly stop at about 100 ms by themselves; this catches the rest.
 *
 * Each frame leaves a fence. The backlog is the number of unfinished frames times what the GPU lately took for one. Over
 * MAX_BACKLOG the refresh is left out and the next frame's dt covers it; the GPU still has that much to do, so it draws as
 * many as before. A plain limit on the number would not do: it makes the frames of a middling GPU uneven, and as the
 * browser reports a finished frame up to a few refreshes late, it would hold a fast machine below 120 or 144 Hz.
 */
type SyncGL = Pick<WebGL2RenderingContext, 'fenceSync' | 'getSyncParameter' | 'deleteSync' | 'flush' | 'isContextLost'
  | 'SYNC_GPU_COMMANDS_COMPLETE' | 'SYNC_STATUS' | 'SIGNALED'>;

/** GPU work (ms) that may wait before a refresh is left out */
export const MAX_BACKLOG = 150;
/** this many frames may always wait, however slow the GPU is */
export const FRAMES_AHEAD = 3;
/** a fence that says nothing for this long (ms) is given up: never stop drawing over it */
const GIVE_UP = 3000;

export class FramePacer {
  private readonly open: { sync: WebGLSync; at: number }[] = [];
  private readonly gl: SyncGL;
  /** what the GPU takes for a frame (ms, running mean), and when it was last seen to finish one */
  private frame = 0;
  private known = false;
  private done = 0;
  private looked = 0;

  constructor(gl: SyncGL) { this.gl = gl; }

  /** whether to draw a frame now */
  ready(now: number): boolean {
    const { gl, open } = this, gap = now - this.looked;
    this.looked = now;
    if (gl.isContextLost()) { open.length = 0; return true; }
    if (!open.length) return true;
    // time between two finished frames is GPU time only if the second was waiting already: after a gap it is mostly the
    // delay of the report, up to 50 ms. And after a hitch of the page nobody knows when they finished
    const waiting = open[0].at < this.done && gap < 50, since = Math.max(this.done, open[0].at);
    let n = 0;
    while (open.length && (gl.getSyncParameter(open[0].sync, gl.SYNC_STATUS) === gl.SIGNALED || now - open[0].at > GIVE_UP)) { gl.deleteSync(open.shift()!.sync); n++; }
    if (n) {
      const ms = (now - since) / n;
      if (waiting) { this.frame += (ms - this.frame) * (this.known ? Math.min(1, 0.2 * n) : 1); this.known = true; }
      else if (!this.known) this.frame = ms; // too long, but better than nothing
      this.done = now;
    }
    if (open.length < FRAMES_AHEAD) return true;
    return open.length * (this.frame || now - open[0].at) < MAX_BACKLOG;
  }

  /** the frame's commands are all given */
  submitted(now: number) {
    const sync = this.gl.fenceSync(this.gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!sync) return;
    this.open.push({ sync, at: now });
    this.gl.flush(); // or the fence itself could wait in the page's command buffer
  }
}
