/**
 * The sounds made in code: what suits synthesis best (rushing air, spray, steam, the web's shot) and a stand-in for every
 * recording that is missing, except where nothing convincing comes out (SOUNDS `real`: those stay silent). Pure: runs in
 * src/audio/synth.worker.ts and in the Node tests. Levels don't matter here, src/audio/logic.ts finish() sets them.
 */
import { SOUNDS, type SoundName } from './sounds';

type Buf = Float32Array;
const TAU = Math.PI * 2;

/** 0..1, repeatable */
function dice(seed: number) {
  let s = (Math.imul(seed + 1, 0x9e3779b1) ^ 0x5bd1e995) >>> 0 || 1;
  return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

/** a two-pole filter (RBJ): returns the per-sample function; `set` retunes it */
function filter(kind: 'lp' | 'hp' | 'bp', sr: number, f0: number, q = 0.7) {
  let b0 = 0, b1 = 0, b2 = 0, a1 = 0, a2 = 0, x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  const set = (f: number, qq = q) => {
    const w = TAU * Math.min(0.45, Math.max(1e-4, f / sr)), c = Math.cos(w), al = Math.sin(w) / (2 * qq), n = 1 / (1 + al);
    if (kind === 'bp') { b0 = al * n; b1 = 0; b2 = -al * n; }
    else { const s = kind === 'lp' ? 1 - c : 1 + c; b0 = b2 = (s / 2) * n; b1 = (kind === 'lp' ? s : -s) * n; }
    a1 = -2 * c * n; a2 = (1 - al) * n;
  };
  set(f0);
  const run = (x: number) => { const y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; return y; };
  return Object.assign(run, { set });
}

/** slow random movement around 1: `depth` 0..1, about `hz` changes a second */
function drift(r: () => number, sr: number, hz: number, depth: number) {
  let a = r(), b = r(), t = 0;
  const d = hz / sr;
  return () => { if ((t += d) >= 1) { t -= 1; a = b; b = r(); } const k = t * t * (3 - 2 * t); return 1 + depth * (2 * (a + (b - a) * k) - 1); };
}

export function synth(name: SoundName, variant: number, sr = SOUNDS[name].rate): Buf | null {
  const r = dice(variant * 131 + name.length * 17 + name.charCodeAt(0) * 7 + name.charCodeAt(name.length - 1));
  const w = () => 2 * r() - 1;
  const make = (s: number) => new Float32Array(Math.floor(s * sr));
  const each = (o: Buf, f: (t: number, i: number) => number) => { for (let i = 0; i < o.length; i++) o[i] += f(i / sr, i); return o; };

  /** a burst of filtered noise: starts at `at`, rises in `a`, dies away with `d` (s) */
  const burst = (o: Buf, at: number, a: number, d: number, f: number, q: number, g: number, kind: 'bp' | 'lp' | 'hp' = 'bp') => {
    const flt = filter(kind, sr, f, q), i0 = Math.floor(at * sr), n = Math.min(o.length - i0, Math.floor((a + d * 7) * sr));
    for (let i = 0; i < n; i++) { const t = i / sr; o[i0 + i] += flt(w()) * g * (t < a ? t / a : Math.exp(-(t - a) / d)); }
  };
  /** a decaying tone, gliding from f0 to f1 */
  const tone = (o: Buf, at: number, d: number, f0: number, f1: number, g: number, a = 0.001) => {
    const i0 = Math.floor(at * sr), n = Math.min(o.length - i0, Math.floor(d * 7 * sr));
    let p = 0;
    for (let i = 0; i < n; i++) { const t = i / sr; p += (TAU * (f1 + (f0 - f1) * Math.exp(-t / (d * 0.8)))) / sr; o[i0 + i] += Math.sin(p) * g * (t < a ? t / a : Math.exp(-(t - a) / d)); }
  };
  /** crunch: `n` little grains thrown over `len` seconds, most of them early */
  const grains = (o: Buf, at: number, len: number, n: number, lo: number, hi: number, d: number, g: number) => {
    for (let k = 0; k < n; k++) { const u = r(); burst(o, at + len * u * u, 0.0006, d * (0.5 + r()), lo + (hi - lo) * r(), 2.5, g * (0.25 + 0.75 * r()) * (1 - 0.6 * u)); }
  };
  /** a whistled syllable */
  const whistle = (o: Buf, at: number, len: number, f0: number, f1: number, bend: number, g: number, over = 0.06) => {
    const i0 = Math.floor(at * sr), n = Math.min(o.length - i0, Math.floor(len * sr));
    let p = 0;
    for (let i = 0; i < n; i++) {
      const u = i / n, f = f0 + (f1 - f0) * u + bend * Math.sin(Math.PI * u);
      p += (TAU * f) / sr;
      o[i0 + i] += g * Math.sin(Math.PI * Math.pow(u, 0.7)) ** 1.2 * (Math.sin(p) + over * Math.sin(2 * p));
    }
  };
  /** an engine: harmonics of the firing rate, each cylinder a little different, rough at slow speed */
  const engine = (o: Buf, hz: number, bright: number, rough: number, g: number) => {
    const cyl = Array.from({ length: 4 }, () => 1 + rough * w()), wob = drift(r, sr, 3, 0.012), lp = filter('lp', sr, bright), lp2 = filter('lp', sr, bright * 1.6), hp = filter('hp', sr, 45);
    let p = 0, k = 0;
    each(o, () => {
      p += (hz * wob()) / sr;
      if (p >= 1) { p -= 1; k = (k + 1) & 3; }
      return g * hp(lp2(lp(cyl[k] * Math.exp(-p * 7) * Math.sin(TAU * p * 5) + rough * 0.35 * w() * Math.exp(-p * 9))));
    });
  };
  const step = () => { const o = make(0.42), j = 0.9 + 0.2 * r(); return { o, j, toe: 0.075 + 0.04 * r() }; };

  switch (name) {
    // ---------------------------------------------------------------- feet
    case 'step_concrete': case 'step_asphalt': case 'step_brick': {
      const { o, j, toe } = step();
      burst(o, 0, 0.001, 0.008, 1050 * j, 1.1, 1);
      burst(o, 0.001, 0.002, 0.016, 520 * j, 1.1, 0.75);
      tone(o, 0, 0.018, 190 * j, 120, 0.1);
      burst(o, toe, 0.01, 0.025, 1700 * j, 0.8, 0.14);
      burst(o, toe + 0.012, 0.002, 0.009, 900 * j, 1, 0.26);
      return o;
    }
    case 'step_grass': {
      const { o, j, toe } = step();
      burst(o, 0, 0.018, 0.045, 700 * j, 0.7, 0.8);
      burst(o, 0.01, 0.03, 0.055, 2300 * j, 0.7, 0.26);
      tone(o, 0, 0.03, 130 * j, 80, 0.12, 0.006);
      grains(o, 0.01, 0.2, 16, 1200, 4200, 0.003, 0.3);
      burst(o, toe + 0.03, 0.03, 0.05, 1700 * j, 0.7, 0.24);
      return o;
    }
    case 'step_gravel': {
      const { o, j, toe } = step();
      tone(o, 0, 0.02, 170 * j, 110, 0.12);
      grains(o, 0, 0.16, 38, 550, 2300, 0.005, 0.9);
      grains(o, toe, 0.22, 34, 700, 3200, 0.004, 0.6);
      burst(o, 0, 0.01, 0.06, 900, 0.7, 0.35);
      return o;
    }
    case 'step_wood': {
      const { o, j, toe } = step();
      for (const [f, d, g] of [[118, 0.05, 0.2], [205, 0.045, 0.6], [342, 0.035, 0.6], [590, 0.02, 0.45]]) tone(o, 0, d, f * j, f * j * 0.97, g);
      burst(o, 0, 0.001, 0.007, 1400 * j, 0.8, 3.2);
      for (const [f, d, g] of [[190, 0.04, 0.2], [330, 0.03, 0.2]]) tone(o, toe, d, f * j, f * j, g);
      burst(o, toe, 0.004, 0.012, 2100, 0.8, 0.18);
      return o;
    }
    case 'step_snow': {
      const { o, j } = step();
      const c = filter('bp', sr, 720 * j, 1.1), e = filter('bp', sr, 1700 * j, 1.3), crush = drift(r, sr, 210, 0.95);
      each(o, (t) => { const env = Math.min(1, t / 0.04) * Math.exp(-Math.max(0, t - 0.14) / 0.065), n = w(); return env * crush() ** 2 * (c(n) + 0.5 * e(n)) * 0.6; });
      grains(o, 0.01, 0.3, 34, 600, 2400, 0.004, 0.4);
      tone(o, 0, 0.035, 150, 100, 0.08, 0.01);
      return o;
    }
    case 'step_wet': {
      const { o, j } = step();
      burst(o, 0, 0.004, 0.035, 2100 * j, 0.7, 0.8);
      burst(o, 0.02, 0.02, 0.06, 3600, 0.7, 0.22);
      for (let k = 0; k < 9; k++) { const f = 700 + 2200 * r(); tone(o, 0.015 + 0.2 * r() * r(), 0.006 + 0.012 * r(), f, f * (1.2 + 0.5 * r()), 0.22 * r()); }
      return o;
    }
    // ---------------------------------------------------------------- wheels and engines
    case 'car_drive': {
      const o = make(8), a = filter('bp', sr, 950, 0.55), b = filter('lp', sr, 190), c = filter('hp', sr, 2600), m = drift(r, sr, 2.2, 0.12), m2 = drift(r, sr, 7, 0.1);
      each(o, () => { const n = w(); return (a(n) * 1.0 + b(n) * 1.5 + c(n) * 0.05) * m() * m2(); });
      const e = make(8); engine(e, 58, 420, 0.12, 1);
      return each(o, (_, i) => e[i] * 0.35);
    }
    case 'motor': {
      // an electric racer: the motor's whine with its gear mesh over it, a little rough; pitched with the speed
      const o = make(5), n1 = filter('bp', sr, 1300, 1.6), m = drift(r, sr, 6, 0.1), wob = drift(r, sr, 2, 0.004);
      let p = 0;
      return each(o, () => { p += (TAU * 310 * wob()) / sr; return (Math.sin(p) + 0.5 * Math.sin(2 * p) + 0.34 * Math.sin(5 * p + 0.4) + 0.2 * Math.sin(7.02 * p) + 0.5 * n1(w())) * m(); });
    }
    case 'squeal': {
      // rubber sliding on asphalt: a wavering, slightly split howl in a bed of hiss
      const o = make(4), hiss = filter('bp', sr, 1500, 0.8), rub = filter('bp', sr, 820, 5), wob = drift(r, sr, 9, 0.035), m = drift(r, sr, 14, 0.3);
      let p = 0, q = 0;
      return each(o, () => { const k = wob(), n = w(); p += (TAU * 830 * k) / sr; q += (TAU * 1010 * k) / sr; return (Math.sin(p + 0.7 * Math.sin(2 * p)) + 0.55 * Math.sin(q) + 0.3 * Math.sin(2 * p) + 0.5 * hiss(n) + 1.6 * rub(n)) * m(); });
    }
    case 'car_idle': { const o = make(5); engine(o, 27, 260, 0.2, 1); const h = filter('bp', sr, 900, 0.6); return each(o, () => h(w()) * 0.05); }
    case 'bus_drive': {
      const o = make(7); engine(o, 47, 560, 0.4, 1);
      const a = filter('bp', sr, 700, 0.5), t = filter('bp', sr, 2300, 5), m = drift(r, sr, 3, 0.15);
      return each(o, () => { const n = w(); return (a(n) * 0.28 + t(n) * 0.05) * m(); });
    }
    case 'bus_idle': { const o = make(5); engine(o, 24, 480, 0.5, 1); const a = filter('bp', sr, 1400, 0.7); return each(o, () => a(w()) * 0.05); }
    case 'loco': { const o = make(8); engine(o, 21, 300, 0.45, 1); const a = filter('lp', sr, 160), h = filter('bp', sr, 1100, 1.2), m = drift(r, sr, 1.5, 0.2); return each(o, () => { const n = w(); return (a(n) * 0.9 + h(n) * 0.09) * m(); }); }
    case 'door': { const o = make(1.1); burst(o, 0, 0.01, 0.12, 3400, 0.5, 1); burst(o, 0.22, 0.03, 0.09, 2500 + 900 * r(), 0.6, 0.5); burst(o, 0.62, 0.002, 0.02, 300, 1, 0.8); return o; }
    case 'horn': {
      const o = make(0.55), f = [405 + 25 * variant, 507 + 25 * variant], lp = filter('lp', sr, 2600);
      const len = 0.3 + 0.12 * variant;
      return each(o, (t) => { let s = 0; for (const h of f) for (let k = 1; k < 9; k++) s += Math.sin(TAU * h * k * t) / Math.pow(k, 0.75); return lp(s) * Math.min(1, t / 0.012) * (t < len ? 1 : Math.exp(-(t - len) / 0.025)); });
    }
    case 'train_roll': {
      const o = make(14), a = filter('lp', sr, 170), b = filter('bp', sr, 520, 0.6), c = filter('bp', sr, 3100, 2), m = drift(r, sr, 1.2, 0.25), s = drift(r, sr, 0.8, 0.9);
      each(o, () => { const n = w(); return (a(n) * 1.8 + b(n) * 0.5 + c(n) * 0.05 * s()) * m(); });
      // the four axles of two trucks over each joint, about 6.7 m/s
      for (let t = 0.3; t < 13.4; t += 1.9 + 0.12 * w()) for (const d of [0, 0.27, 0.62, 0.89]) { burst(o, t + d, 0.002, 0.03, 430 + 160 * r(), 1.4, 0.9); tone(o, t + d, 0.05, 92, 74, 0.35); burst(o, t + d, 0.001, 0.008, 2300, 1.2, 0.22); }
      return o;
    }
    case 'wheels': case 'wheels_rough': {
      const o = make(7), a = filter('bp', sr, 300, 1.1), b = filter('bp', sr, 950, 0.9), c = filter('lp', sr, 150), m = drift(r, sr, 5, 0.18), g = drift(r, sr, 60, 0.45);
      each(o, (t) => { const n = w(), turn = 1 + 0.16 * Math.sin(TAU * 11.3 * t) + 0.1 * Math.sin(TAU * 13.1 * t); return (a(n) * g() + b(n) * 0.2 + c(n) * 0.5) * m() * turn; });
      for (let k = 0; k < 26; k++) burst(o, 6.8 * r(), 0.001, 0.008, 500 + 900 * r(), 1.5, 0.5 * r());
      return o;
    }
    // ---------------------------------------------------------------- birds and insects
    case 'robin': {
      const o = make(2.6); let t = 0.02;
      for (let k = 0, n = 5 + Math.floor(3 * r()); k < n && t < 2.3; k++) {
        const f = 2050 + 1000 * r(), up = r() < 0.5, l = 0.16 + 0.1 * r();
        whistle(o, t, l * 0.52, f, up ? f * 1.22 : f * 0.86, 160 * w(), 0.8); whistle(o, t + l * 0.5, l * 0.5, up ? f * 1.12 : f * 0.9, up ? f * 0.9 : f * 1.15, -120, 0.7);
        t += l + 0.07 + 0.1 * r();
      }
      return o;
    }
    case 'cardinal': {
      const o = make(2.7), slow = variant % 2 === 0, n = slow ? 6 : 9, f = 2200 + 250 * r();
      for (let k = 0, t = 0.02; k < n; k++) { const l = slow ? 0.3 : 0.17; if (slow) whistle(o, t, l, f * 1.9, f * 0.85, -500, 0.8); else whistle(o, t, l, f * 0.95, f * 1.75, 260, 0.8); t += l + (slow ? 0.1 : 0.075); }
      return o;
    }
    case 'sparrow': {
      const o = make(1);
      for (let k = 0, t = 0.01, n = 1 + Math.floor(3 * r()); k < n; k++) { const f = 3300 + 700 * r(); whistle(o, t, 0.045, f, f * 1.25, 900, 0.8, 0.35); whistle(o, t + 0.04, 0.05, f * 1.35, f * 0.8, 200, 0.6, 0.35); t += 0.17 + 0.2 * r(); }
      return o;
    }
    case 'wings': { const o = make(1.1); for (let k = 0, t = 0; k < 9 && t < 1; k++) { burst(o, t, 0.012, 0.018, 900 + 500 * r(), 0.6, 0.9 * Math.exp(-k / 6)); burst(o, t + 0.01, 0.004, 0.01, 2800, 0.7, 0.4 * Math.exp(-k / 6)); t += 0.085 + 0.012 * k * 0.5 + 0.01 * r(); } return o; }
    case 'cricket': {
      const o = make(12);
      for (let c = 0; c < 6; c++) {
        const f = 4100 + 900 * r(), gap = 0.36 + 0.16 * r(), g = c < 1 ? 1 : 0.5 * r() + 0.08;
        for (let t = r() * gap; t < 11.8; t += gap * (1 + 0.04 * w())) for (let k = 0; k < 3; k++) whistle(o, t + k * 0.032, 0.021, f, f * 0.985, 0, g * (0.6 + 0.2 * k), 0.02);
      }
      return o;
    }
    case 'cicada': {
      const o = make(12), a = filter('bp', sr, 5200, 3), b = filter('bp', sr, 7000, 4), sw = drift(r, sr, 0.35, 0.6);
      let p = 0;
      return each(o, () => { p += 172 / sr; p -= Math.floor(p); const n = w() * Math.exp(-p * 5); return (a(n) + 0.7 * b(n)) * sw(); });
    }
    // ---------------------------------------------------------------- weather
    case 'wind': {
      const o = make(18), a = filter('bp', sr, 260, 0.8), b = filter('bp', sr, 620, 1.6), l = filter('lp', sr, 1200), m = drift(r, sr, 0.35, 0.55), f1 = drift(r, sr, 0.3, 0.35), f2 = drift(r, sr, 0.5, 0.3);
      return each(o, (_, i) => { if (i % 64 === 0) { a.set(260 * f1()); b.set(620 * f2()); } const n = l(w()); return (a(n) + 0.28 * b(n)) * m(); });
    }
    case 'leaves': { const o = make(13), a = filter('bp', sr, 3300, 0.45), b = filter('bp', sr, 900, 0.7), m = drift(r, sr, 0.6, 0.7), g = drift(r, sr, 24, 0.35); return each(o, () => { const n = w(); return (a(n) + 0.3 * b(n)) * m() * g(); }); }
    case 'rain': case 'rain_heavy': case 'fountain': {
      const hv = name === 'rain_heavy', ft = name === 'fountain', o = make(11), a = filter('hp', sr, 1500), b = filter('bp', sr, hv ? 700 : 1100, 0.5), l = filter('lp', sr, ft ? 5200 : 7800), m = drift(r, sr, 0.8, 0.08);
      each(o, () => { const n = w(); return l(a(n) * 0.28 + b(n) * (hv ? 0.9 : ft ? 0.7 : 0.25)) * m(); });
      for (let k = 0, n = ft ? 900 : hv ? 700 : 1300; k < n; k++) { const f = ft ? 400 + 1500 * r() : 1800 + 5000 * r(); tone(o, 10.9 * r(), 0.002 + 0.005 * r(), f, f * (ft ? 1.5 : 0.95), 0.5 * r() ** 3); }
      return o;
    }
    case 'thunder_near': case 'thunder_far': {
      const near = name === 'thunder_near', L = near ? 8 : 10, o = make(L), a = filter('lp', sr, 100, 0.6), a2 = filter('lp', sr, 260), m = drift(r, sr, 2.4, 0.85), m2 = drift(r, sr, 9, 0.5), swell = near ? 0.05 : 1.1 + r();
      each(o, (t, i) => { if (i % 64 === 0) a.set(near ? 110 + 700 * Math.exp(-t / 0.7) : 80 + 60 * Math.exp(-t / 3)); return a2(a(w() * 3)) * m() * m2() * Math.min(1, t / swell) * Math.exp(-Math.max(0, t - swell) / (near ? 1.9 : 2.6)); });
      if (near) for (let k = 0; k < 7; k++) burst(o, 0.02 + 0.5 * r() ** 2, 0.001, 0.02 + 0.05 * r(), 500 + 1600 * r(), 0.5, 0.35 * r());
      return o;
    }
    // ---------------------------------------------------------------- people
    case 'crowd': case 'crowd_big': {
      // many talkers far enough away that only the melody and rhythm of speech are left
      const o = make(12), lp = filter('lp', sr, 1900), F = [[320, 2200], [500, 1800], [700, 1200], [420, 900], [600, 1500]];
      for (let v = 0; v < 11; v++) {
        const f0 = r() < 0.5 ? 100 + 40 * r() : 180 + 60 * r(), g = 0.3 + 0.7 * r(), a = filter('bp', sr, 500, 5), b = filter('bp', sr, 1500, 7), mel = drift(r, sr, 2.5, 0.16);
        let p = 0, end = 0, len = 0, at = 0, amp = 0, talk = r() * 3, quiet = r() < 0.4;
        each(o, (t) => {
          if (t >= talk) { quiet = !quiet; talk = t + (quiet ? 0.6 + 2.5 * r() : 1.2 + 3 * r()); }
          if (t >= end) { len = 0.13 + 0.14 * r(); at = t; end = t + len; amp = quiet ? 0 : 0.3 + 0.7 * r(); const m = F[Math.floor(r() * F.length)]; a.set(m[0]); b.set(m[1]); }
          p += (f0 * mel()) / sr; p -= Math.floor(p);
          const s = (Math.exp(-p * 9) - 0.11 + 0.05 * w()) * amp * Math.sin((Math.PI * (t - at)) / len);
          return g * (a(s) + 0.5 * b(s));
        });
      }
      for (let i = 0; i < o.length; i++) o[i] = lp(o[i]);
      return o;
    }
    // ---------------------------------------------------------------- made here for good
    case 'air': { const o = make(12), a = filter('bp', sr, 420, 0.5), l = filter('lp', sr, 1500), m = drift(r, sr, 1.1, 0.2), f = drift(r, sr, 0.7, 0.25); return each(o, (_, i) => { if (i % 64 === 0) a.set(420 * f()); return l(a(w())) * m(); }); }
    case 'spray': { const o = make(4), a = filter('hp', sr, 4200), b = filter('bp', sr, 7200, 0.8), m = drift(r, sr, 12, 0.1); return each(o, () => { const n = w(); return (a(n) * 0.5 + b(n)) * m(); }); }
    case 'plume': { const o = make(9), a = filter('lp', sr, 240), b = filter('bp', sr, 1300, 0.6), m = drift(r, sr, 0.9, 0.18); return each(o, () => { const n = w(); return (a(n) * 1.6 + b(n) * 0.12) * m(); }); }
    case 'shake': { const o = make(0.9); for (let k = 0; k < 7; k++) { const t = 0.03 + k * 0.115 + 0.012 * w(); tone(o, t, 0.012, 3100 + 500 * r(), 3000, 0.7); tone(o, t, 0.018, 1720, 1700, 0.4); burst(o, t, 0.001, 0.006, 5200, 1, 0.5); } return o; }
    case 'thwip': { const o = make(0.3), a = filter('bp', sr, 1000, 1.4); return each(o, (t, i) => { if (i % 16 === 0) a.set(900 + 4200 * Math.min(1, t / 0.09)); return a(w()) * Math.min(1, t / 0.006) * Math.exp(-t / 0.05); }); }
    default: return null;
  }
}
