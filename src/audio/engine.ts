import { Bank } from './bank';
import { airCutoff, doppler, falloff, Pool, vary, VOICES } from './logic';
import { defOf, SOUNDS, type SoundName } from './sounds';

/**
 * The mixer: VOICES fixed channels (lowpass → gain → pan), handed out by loudness (logic.ts Pool), into one volume and a
 * limiter. Sources are the only nodes made while playing: one per one-shot, one per loop that starts.
 *
 *   place(x, y, z, …)     where a sound is: sets gain, pan, cutoff and pitch for the next play() / loop()
 *   play(name, gain)      a one-shot
 *   begin(group) … loop(id, name, gain) … end(group)
 *                         the loops of one owner: whatever is not asked for again between begin and end fades out
 */
/** quieter than this, a sound is not played at all */
const FLOOR = 0.0025;
const NAMES = Object.keys(SOUNDS) as SoundName[];

interface Voice { lp: BiquadFilterNode; gain: GainNode; pan: StereoPannerNode; src: AudioBufferSourceNode | null; group: number; g: number; p: number; f: number; r: number }

export class Engine {
  readonly bank: Bank;
  readonly pool = new Pool();
  private readonly voices: Voice[] = [];
  private readonly master: GainNode;
  private readonly last = new Map<SoundName, number>();
  private readonly code = new Map(NAMES.map((n, i) => [n, i]));
  private tick = 0;
  private group = 0;
  /** one-shots played and turned away */
  played = 0; refused = 0;

  // the listener: place, unit vector to its right (level), velocity
  readonly ear = { x: 0, y: 0, z: 0, rx: 1, rz: 0, vx: 0, vy: 0, vz: 0 };
  // what place() worked out
  gain = 1; pan = 0; cutoff = 18000; pitch = 1; dist = 0;
  /** m/s, + = coming nearer */
  closing = 0;

  constructor(readonly ctx: BaseAudioContext) {
    this.bank = new Bank(ctx);
    this.master = ctx.createGain();
    this.master.gain.value = 0;
    // a limiter for the pile-ups (thunder over rain over a bus); the usual mix stays under its threshold
    const lim = ctx.createDynamicsCompressor();
    lim.threshold.value = -9; lim.knee.value = 6; lim.ratio.value = 14; lim.attack.value = 0.003; lim.release.value = 0.2;
    this.master.connect(lim).connect(ctx.destination);
    for (let i = 0; i < VOICES; i++) {
      const lp = ctx.createBiquadFilter(), gain = ctx.createGain(), pan = ctx.createStereoPanner();
      lp.type = 'lowpass'; lp.Q.value = 0.4;
      gain.gain.value = 0;
      lp.connect(gain).connect(pan).connect(this.master);
      this.voices.push({ lp, gain, pan, src: null, group: 0, g: 0, p: 0, f: 0, r: 0 });
    }
  }

  get now() { return this.ctx.currentTime; }
  /** 0..1 on the slider: squared, for even steps to the ear */
  volume(v: number, tau = 0.08) { this.master.gain.setTargetAtTime(v * v * 1.6, this.now, tau); }

  /** no place: straight ahead, untouched */
  flat() { this.gain = 1; this.pan = 0; this.cutoff = 18000; this.pitch = 1; this.dist = 0; }
  /** a source at a point, moving; heard fully within `ref` metres, gone at `max`. False: out of earshot */
  place(x: number, y: number, z: number, ref: number, max: number, vx = 0, vy = 0, vz = 0): boolean {
    const e = this.ear, dx = x - e.x, dy = y - e.y, dz = z - e.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz);
    this.dist = d;
    this.gain = falloff(d, ref, max);
    if (this.gain <= 0) return false;
    const k = 1 / Math.max(0.01, d), side = (dx * e.rx + dz * e.rz) * k, ahead = (dx * e.rz - dz * e.rx) * k;
    this.pan = side * 0.85 * (d / (d + 1.5));
    this.cutoff = airCutoff(d) * (ahead < 0 ? 1 + 0.35 * ahead : 1); // a little duller from behind
    this.closing = ((e.vx - vx) * dx + (e.vy - vy) * dy + (e.vz - vz) * dz) * k;
    this.pitch = doppler(this.closing);
    return true;
  }

  /** a one-shot at the place set; `gain` 1 is a peak of half scale before the volume */
  play(name: SoundName, gain: number, pitch = 1, delay = 0): boolean {
    const s = this.bank.source(name), g = gain * this.gain;
    if (g < FLOOR) return false;
    const k = vary(this.bank.variants(s), this.last.get(s) ?? -1, Math.random());
    const b = this.bank.get(s, k);
    if (!b) return false;
    this.last.set(s, k);
    const rate = pitch * this.pitch * this.bank.pitch(name), now = this.now;
    const i = this.pool.claim(-1, g, now, now + delay + b.duration / rate + 0.05);
    if (i < 0) { this.refused++; return false; }
    this.played++;
    this.start(i, b, false, g, rate, now + delay);
    return true;
  }

  begin(group: number) { this.group = group; this.tick++; }
  /** a loop at the place set, kept from tick to tick by its owner's `id` (0 .. 65535); `gain` 1 is an RMS of 0.1 before the volume */
  loop(id: number, name: SoundName, gain: number, pitch = 1, tau = 0.1) {
    const g = gain * this.gain, s = this.bank.source(name), rate = pitch * this.pitch * this.bank.pitch(name);
    const key = (this.code.get(s)! << 20) | (this.group << 16) | id;
    let i = this.pool.find(key);
    if (g < FLOOR) return;
    if (i < 0) {
      const b = this.bank.get(s, 0);
      if (!b) return;
      i = this.pool.claim(key, g, this.now, Infinity);
      if (i < 0) return;
      this.start(i, b, true, g, rate, this.now);
    }
    const v = this.voices[i], t = this.now;
    v.group = this.group;
    this.pool.seen[i] = this.tick;
    this.pool.loud[i] = g;
    // only what changed enough to hear
    if (Math.abs(g - v.g) > 0.02 * v.g) { v.g = g; v.gain.gain.setTargetAtTime(g, t, tau); }
    if (Math.abs(this.pan - v.p) > 0.01) { v.p = this.pan; v.pan.pan.setTargetAtTime(this.pan, t, tau); }
    if (Math.abs(this.cutoff - v.f) > 0.04 * v.f) { v.f = this.cutoff; v.lp.frequency.setTargetAtTime(this.cutoff, t, tau); }
    if (Math.abs(rate - v.r) > 0.002) { v.r = rate; v.src!.playbackRate.setTargetAtTime(rate, t, tau); }
  }
  end(group: number) {
    const p = this.pool;
    for (let i = 0; i < VOICES; i++) if (p.busy[i] && p.key[i] >= 0 && this.voices[i].group === group && p.seen[i] !== this.tick) this.release(i);
  }

  /** fade a voice's source out on its own gain's way down; the channel counts as taken until then, by the quietest of sounds */
  private release(i: number) {
    const v = this.voices[i], t = this.now;
    v.gain.gain.cancelScheduledValues(t);
    v.gain.gain.setTargetAtTime(0, t, 0.06);
    v.src?.stop(t + 0.35); // (kept: a sound that takes the channel sooner cuts it off)
    this.pool.key[i] = -1; this.pool.loud[i] = 0; this.pool.end[i] = t + 0.35; // busy until it is quiet
  }

  private start(i: number, b: AudioBuffer, loop: boolean, g: number, rate: number, at: number) {
    const v = this.voices[i], now = this.now, gg = v.gain.gain;
    if (v.src) { try { v.src.stop(now); } catch { /* ended */ } }
    const src = this.ctx.createBufferSource();
    src.buffer = b;
    src.loop = loop;
    src.playbackRate.value = rate;
    v.lp.frequency.cancelScheduledValues(now); v.lp.frequency.setValueAtTime(this.cutoff, now);
    v.pan.pan.cancelScheduledValues(now); v.pan.pan.setValueAtTime(this.pan, now);
    gg.cancelScheduledValues(now);
    if (loop) { gg.setValueAtTime(0, now); gg.setTargetAtTime(g, now, 0.15); } else gg.setValueAtTime(g, now);
    src.connect(v.lp);
    // two owners of the same loop are not to beat against each other
    src.start(at, loop ? Math.random() * b.duration : 0);
    src.onended = () => src.disconnect();
    v.src = src; v.g = g; v.p = this.pan; v.f = this.cutoff; v.r = rate;
  }

  /** how long a sound lasts, if it is ready */
  ready(name: SoundName) { return this.bank.get(this.bank.source(name), 0) !== null; }
  loopNames(): string[] { return this.voices.flatMap((_, i) => (this.pool.busy[i] && this.pool.key[i] >= 0 ? [NAMES[this.pool.key[i] >> 20]] : [])); }
  static isLoop(name: SoundName) { return !!defOf(name).loop; }
}
