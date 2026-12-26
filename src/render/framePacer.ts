/**
 * Keeps the page from running ahead of the GPU.
 *
 * WebGL takes a frame's commands long before the GPU has drawn them. Where a frame costs the GPU more than one screen
 * refresh, the browser may let the page queue frame after frame: what is on screen then lags the controls by a second or
 * more, and once the queue is full the page stands still until it has drained (single "frames" of 0.5 to 2 s, although the
 * GPU never paused). So each frame leaves a fence, and a new one starts only while fewer than `limit` are unfinished;
 * otherwise this refresh is left out and the next frame's dt covers it. The GPU always has the next frame waiting, so it
 * draws as many as before.
 */
type SyncGL = Pick<WebGL2RenderingContext, 'fenceSync' | 'getSyncParameter' | 'deleteSync' | 'flush' | 'isContextLost'
  | 'SYNC_GPU_COMMANDS_COMPLETE' | 'SYNC_STATUS' | 'SIGNALED'>;

/** frames the GPU may have waiting: with 2, a fast screen could outrun the browser's report that a frame is done */
export const FRAMES_AHEAD = 3;
/** a fence that says nothing for this long (ms) is given up: never stop drawing over it */
const GIVE_UP = 3000;

export class FramePacer {
  private readonly open: { sync: WebGLSync; at: number }[] = [];

  private readonly gl: SyncGL;
  private readonly limit: number;

  constructor(gl: SyncGL, limit = FRAMES_AHEAD) { this.gl = gl; this.limit = limit; }

  /** whether to draw a frame now */
  ready(now: number): boolean {
    const { gl, open } = this;
    if (gl.isContextLost()) { open.length = 0; return true; }
    while (open.length && (gl.getSyncParameter(open[0].sync, gl.SYNC_STATUS) === gl.SIGNALED || now - open[0].at > GIVE_UP)) gl.deleteSync(open.shift()!.sync);
    return open.length < this.limit;
  }

  /** the frame's commands are all given */
  submitted(now: number) {
    const sync = this.gl.fenceSync(this.gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!sync) return;
    this.open.push({ sync, at: now });
    this.gl.flush(); // or the fence itself could wait in the page's command buffer
  }
}
