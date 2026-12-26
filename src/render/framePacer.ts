/**
 * Keeps the page from running far ahead of the GPU.
 *
 * WebGL takes a frame's commands long before the GPU has drawn them. Where a frame costs the GPU more than one screen
 * refresh, the browser may let the page queue frame after frame: what is on screen then lags the controls by a second or
 * more, and once the queue is full the page stands still until it has drained (single "frames" of 0.5 to 2 s, although the
 * GPU never paused). In a window browsers mostly stop at about 100 ms by themselves; this catches the rest.
 *
 * One frame in the queue is marked with a fence at a time (a fence per frame cost 3 % fps on an integrated GPU). The
 * backlog is at least the frames given since then times what the GPU lately took for one (at most about twice that). Over
 * MAX_BACKLOG the refresh is left out and the next frame's dt covers it; the GPU still has that much to do, so it draws as many as before. A plain
 * limit on the number would not do: it makes the frames of a middling GPU uneven, and as the browser reports a finished
 * frame up to a few refreshes late, it would hold a fast machine below 120 or 144 Hz.
 */
type SyncGL = Pick<WebGL2RenderingContext, 'fenceSync' | 'getSyncParameter' | 'deleteSync' | 'isContextLost'
  | 'SYNC_GPU_COMMANDS_COMPLETE' | 'SYNC_STATUS' | 'SIGNALED'>;

/** GPU work (ms) that may wait before a refresh is left out */
export const MAX_BACKLOG = 150;
/** this many frames may always wait, however slow the GPU is */
export const FRAMES_AHEAD = 3;
/** a fence that says nothing for this long (ms) is given up: never stop drawing over it */
const GIVE_UP = 3000;
/** after a page hitch of this length (ms) nobody knows when the GPU finished */
const HITCH = 50;

export class FramePacer {
  private readonly gl: SyncGL;
  private sync: WebGLSync | null = null;
  /** frames given so far; the marked one and when it was given; the last one seen finished and when */
  private sent = 0;
  private mark = 0;
  private markAt = 0;
  private done = 0;
  private doneAt = 0;
  /** what the GPU takes for a frame (ms, running mean); known: from a time in which it never ran dry */
  private frame = 0;
  private known = false;
  private steady = false;
  private looked = 0;

  constructor(gl: SyncGL) { this.gl = gl; }

  /** whether to draw a frame now */
  ready(now: number): boolean {
    const { gl } = this;
    if (now - this.looked > HITCH) this.steady = false;
    this.looked = now;
    if (gl.isContextLost()) { this.sync = null; return true; }
    if (!this.sync) return true;
    if (gl.getSyncParameter(this.sync, gl.SYNC_STATUS) === gl.SIGNALED || now - this.markAt > GIVE_UP) {
      gl.deleteSync(this.sync);
      this.sync = null;
      const n = this.mark - this.done;
      if (this.steady) { const ms = (now - this.doneAt) / n; this.frame += (ms - this.frame) * (this.known ? 0.4 : 1); this.known = true; }
      else if (!this.known) this.frame = (now - this.markAt) / Math.max(1, this.sent - this.mark); // a first guess: it keeps up
      this.done = this.mark;
      this.doneAt = now;
      this.steady = this.sent > this.done; // more was waiting: the time to the next report is GPU time
      return true;
    }
    const n = this.sent - this.mark + 1;
    return n < FRAMES_AHEAD || n * (this.frame || now - this.markAt) < MAX_BACKLOG;
  }

  /** the frame's commands are all given */
  submitted(now: number) {
    this.sent++;
    if (this.sync) return;
    this.sync = this.gl.fenceSync(this.gl.SYNC_GPU_COMMANDS_COMPLETE, 0); // (sent off by the browser at the end of the frame)
    this.mark = this.sent;
    this.markAt = now;
  }
}
