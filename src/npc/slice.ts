/**
 * The NPCs' preparing work, in slices and one at a time: long ones while the loading screen is up (the main thread mostly
 * waits for the shader compiler then), a few ms between frames once somebody plays.
 */
let long = true, since = 0, busy = false;
const queue: (() => void)[] = [];
const channel = new MessageChannel();
channel.port1.onmessage = next;

function next() {
  const go = queue.shift();
  if (!go) { busy = false; return; }
  since = performance.now();
  go(); // (its work runs before the next one's turn comes)
  schedule();
}
function schedule() {
  if (long) channel.port2.postMessage(0);
  else if ('requestIdleCallback' in globalThis) requestIdleCallback(next, { timeout: 60 });
  else setTimeout(next, 4);
}

/** somebody plays now: short slices */
export function playing() { long = false; }

/** waits for the next slice */
export function turn(): Promise<void> {
  return new Promise((go) => { queue.push(go); if (!busy) { busy = true; schedule(); } });
}

/** the slice is used up: time for `turn()` */
export const spent = () => performance.now() - since > (long ? 8 : 3);

/** runs a generator to its end, slice by slice */
export async function sliced<T>(work: Generator<void, T>): Promise<T> {
  for (;;) {
    if (spent()) await turn();
    const r = work.next();
    if (r.done) return r.value;
  }
}
