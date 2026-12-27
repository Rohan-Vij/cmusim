/** Off the main thread: makes a sound (src/audio/synth.ts) or takes a decoded recording `x`, and readies it for playing. */
import { finish } from './logic';
import { synth } from './synth';
import { defOf, type SoundName } from './sounds';

export interface SoundJob { name: SoundName; variant: number; /** a decoded recording at the sound's rate (`rate` when it is another) */ x?: Float32Array<ArrayBuffer>; rate?: number }

addEventListener('message', (e: MessageEvent<SoundJob>) => {
  const { name, variant, x: given, rate } = e.data, d = defOf(name);
  let x: Float32Array<ArrayBuffer> | null = null;
  try { const raw = given ?? synth(name, variant); x = raw && finish(raw, rate ?? d.rate, !!d.loop, !given && d.exact); } catch { /* stays silent */ }
  (postMessage as (m: unknown, t: Transferable[]) => void)(x, x ? [x.buffer] : []);
});
