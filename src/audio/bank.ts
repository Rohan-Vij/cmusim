import pack from './pack.json';
import { defOf, type PackIndex, type SoundName } from './sounds';
import type { SoundJob } from './synth.worker';

/**
 * The sounds as AudioBuffers, each readied the first time something asks for it (then it plays from the next time on): cut
 * from public/audio/sounds.bin and decoded, or made by the worker. One at a time, nothing on the main thread but a copy.
 */
const index = pack.sounds as unknown as PackIndex;

export class Bank {
  private readonly bufs = new Map<SoundName, (AudioBuffer | null | undefined)[]>();
  private readonly queue: SoundJob[] = [];
  private running = false;
  private readonly worker: Worker;
  private readonly file: Promise<ArrayBuffer | null>;
  readonly failed: string[] = [];

  constructor(private readonly ctx: BaseAudioContext) {
    this.worker = new Worker(new URL('./synth.worker.ts', import.meta.url), { type: 'module', name: 'cmusim-sound' });
    this.file = pack.v
      ? fetch(`${import.meta.env.BASE_URL}audio/sounds.bin?v=${pack.v}`, { priority: 'low' } as RequestInit).then((r) => (r.ok ? r.arrayBuffer() : null)).catch(() => null)
      : Promise.resolve(null);
  }

  /** the name whose sound really plays, and the pitch it plays at */
  source(name: SoundName): SoundName { const f = defOf(name).from; return !index[name] && f ? (f[0] as SoundName) : name; }
  pitch(name: SoundName): number { const f = defOf(name).from; return !index[name] && f ? f[1] : 1; }
  variants(name: SoundName): number { return index[name]?.length ?? defOf(name).n; }

  /** the sound (a `source` name), or null while it is not ready (asking fetches it) */
  get(name: SoundName, variant = 0): AudioBuffer | null {
    let l = this.bufs.get(name);
    if (!l) this.bufs.set(name, (l = []));
    const b = l[variant];
    if (b !== undefined) return b;
    l[variant] = null;
    this.queue.push({ name, variant });
    if (!this.running) void this.run();
    return null;
  }
  /** have it ready before it is needed */
  warm(name: SoundName) { const s = this.source(name); for (let i = 0; i < this.variants(s); i++) this.get(s, i); }
  get pending() { return this.queue.length + (this.running ? 1 : 0); }

  private async run() {
    this.running = true;
    for (let job = this.queue.shift(); job; job = this.queue.shift()) {
      try {
        const b = await this.make(job);
        if (b) this.bufs.get(job.name)![job.variant] = b;
        else this.failed.push(job.name);
      } catch { this.failed.push(job.name); }
    }
    this.running = false;
  }

  private async make(job: SoundJob): Promise<AudioBuffer | null> {
    const d = defOf(job.name), at = index[job.name]?.[job.variant];
    let rate = d.rate;
    const file = at ? await this.file : null;
    if (at && file) {
      const bytes = () => file.slice(at[0], at[0] + at[1]);
      let a: AudioBuffer;
      // decoding for a context of the sound's own rate keeps the memory down; a browser that refuses gets its own rate
      try { a = await new OfflineAudioContext(1, 1, rate).decodeAudioData(bytes()); } catch { a = await this.ctx.decodeAudioData(bytes()); }
      rate = a.sampleRate;
      job = { ...job, x: a.getChannelData(0).slice(), rate };
    } else if (d.real) return null;
    const x = await new Promise<Float32Array<ArrayBuffer> | null>((res) => {
      this.worker.onmessage = (e) => res(e.data);
      this.worker.onerror = () => res(null);
      this.worker.postMessage(job, job.x ? [job.x.buffer] : []);
    });
    if (!x) return null;
    const b = this.ctx.createBuffer(1, x.length, rate);
    b.copyToChannel(x, 0);
    return b;
  }
}
