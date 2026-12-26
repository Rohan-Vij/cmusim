import type { Activity } from '../types';
import type { ClipInfo } from './data';
import type { Person } from './look';

/**
 * Which clip somebody plays. The motion is Microsoft Rocketbox's (public/licenses/rocketbox.txt), retargeted by
 * blender/npc_people/retarget.py: names are `f_` or `m_` + what it is, and every clip can also be laid over the arms and
 * the head of somebody walking or sitting (a mask: 1 left arm, 2 right arm, 4 neck and head).
 */
const LEFT = 1, RIGHT = 2, HEAD = 4;

/** the walks people prefer, by Person.gait; the common ones first */
const STYLE = ['walk', 'walk_b', 'walk_cool', 'walk_stroll'] as const;
const WALKS = ['walk', 'walk_b', 'walk_fast', 'walk_slow', 'walk_stroll'] as const, RUNS = ['jog', 'run'] as const;
const NAMES = { f: names('f'), m: names('m') };
function names(s: string) { const n = (l: readonly string[]) => l.map((x) => `${s}_${x}`); return { style: n(STYLE), walks: n(WALKS), runs: n(RUNS) }; }

/** The gait for a ground speed (m/s, on legs of the clips' length): the present or preferred one as long as its tempo stays
 * natural, else the one made nearest to that speed. */
export function gaitFor(clips: Map<string, ClipInfo>, p: Person, speed: number, now: ClipInfo | null): string {
  const run = speed > 2.05, n = NAMES[p.sex];
  const own = (c: ClipInfo) => c.stride / c.seconds;
  if (now && (own(now) > 2) === run) { const k = speed / own(now); if (k > 0.72 && k < 1.32) return now.name; }
  if (!run) {
    const g = p.gait, name = n.style[g < 0.4 ? 0 : g < 0.75 ? 1 : g < 0.92 ? 2 : 3], k = speed / own(clips.get(name)!);
    if (k > 0.82 && k < 1.2) return name;
  }
  let best = '', far = Infinity;
  for (const name of run ? n.runs : n.walks) {
    const k = Math.abs(Math.log(speed / own(clips.get(name)!)));
    if (k < far) { far = k; best = name; }
  }
  return best;
}

/** The share of a clip's stride somebody takes at `k` times the clip's own speed: slower than it was made for, the steps get
 * shorter as well as slower (never the long stride in slow motion). The pose pass bends the legs by that much less. */
export const strideFor = (k: number) => (k >= 0.8 ? 1 : Math.max(0.25, (k / 0.8) ** 0.65));
/** metres a foot goes round for every radian turned on the spot */
export const PIVOT = 0.22;

/** the whole body of somebody standing; `dice` 0..1 picks among the variants */
export function standingClip(p: Person, a: Activity, dice: number): string {
  const s = p.sex;
  switch (a) {
    case 'talk': return dice < 0.55 ? `${s}_talk` : dice < 0.92 || s === 'm' ? `${s}_listen` : 'f_laugh';
    case 'phone': return p.carry === 'call' ? 'm_call' : `${s}_text`;
    case 'umbrella': return `${s}_umbrella`;
    case 'wave': return `${s}_wave`;
    default: return p.carry === 'cup' ? `${s}_drink` : p.carry === 'call' ? 'm_call' : dice < 0.7 ? `${s}_idle` : `${s}_look`;
  }
}
export const seatedClip = (p: Person) => `${p.sex}_sit`;

/** seconds before the next choice: a short clip once or twice, a long one for a while */
export const stay = (c: ClipInfo, tempo: number, dice: number) => (c.loop ? (c.seconds < 6 ? c.seconds / tempo : 7 + 12 * dice) : c.seconds + 0.1);

/** what the arms do over the legs of somebody walking or sitting; standing people play the whole clip */
interface Over { clip: string; mask: number }
const OVER = { f: over('f'), m: over('m') };
function over(s: string) {
  return {
    text: { clip: `${s}_text`, mask: s === 'm' ? LEFT | RIGHT | HEAD : RIGHT | HEAD } as Over, call: { clip: 'm_call', mask: RIGHT | HEAD } as Over,
    cup: { clip: `${s}_drink`, mask: RIGHT | HEAD } as Over, umbrella: { clip: `${s}_umbrella`, mask: LEFT } as Over, wave: { clip: `${s}_wave`, mask: RIGHT | HEAD } as Over,
  };
}
export function overlayOf(p: Person, a: Activity, legs: boolean, wave: boolean): Over | null {
  const o = OVER[p.sex];
  if (wave) return o.wave;
  if (!legs) return null;
  if (a === 'umbrella') return o.umbrella;
  if (a === 'wave') return o.wave;
  return p.carry === 'cup' ? o.cup : p.carry === 'phone' ? o.text : p.carry === 'call' ? o.call : null;
}
