import { ACTIVITIES, type Activity, type Body, type BodyBox, type NavData, type NavSpot, type PeopleState, type Signals } from '../types';
import { KIND as SEED, seedOf } from './seed';
import { airTemp, classWave, dark, defaultEnv, dogs, joggers, lateness, outdoors, presence, sunbathing, umbrellas, WANT, WANTS, wants, type PeopleEnv, rush } from './demand';
import { hash01, hypot, KIND, SPOT, WalkGraph } from './graph';
import type { Floors } from './floor';
import type { ObstacleMask } from './mask';

/**
 * PeopleSim: who is outdoors around the camera, where they are going and how they move. Fills a `PeopleState`.
 *
 *  - State is structure of arrays (every column registered with `col`, so removing an agent copies the last one into
 *    its slot). A frame allocates nothing.
 *  - Everyone moves every frame (position along the heading, a few nanoseconds each); deciding is tiered by distance to
 *    the camera: < 50 m every frame, < 130 m every 3rd, farther every 12th.
 *  - Moving agents go forward only: steering turns the heading toward a point ahead on their line, so feet never slide.
 *    Along a route the line is the edge's centre line plus a lateral offset inside the edge's measured corridor
 *    (src/npc/people/graph.ts), to the right by habit, moved over by the predictive avoidance.
 *  - Population: the map is cut into 50 m cells. Cells whose centre comes within `reach` of the camera are filled, always
 *    beyond `show` (the distance by which the renderer has faded everybody out), with people mid-activity; cells left
 *    behind are emptied. In between, people come and go through doors and map edges only. Who sits where is a
 *    hash of the place and the shared clock, so a bench keeps its people when the player comes back.
 */
export interface SimOptions {
  nav: NavData;
  signals: Signals;
  ground(x: number, y: number, near?: number): number;
  time(): number;
  players?(): readonly Body[];
  carsNear?(x: number, y: number, r: number, out: Body[]): number;
  mask?: ObstacleMask | null;
  /** built beforehand (it takes some ms) */
  graph?: WalkGraph;
  /** floors of the building models (src/npc/people/floor.ts); without it people stand on `ground` */
  floors?: Floors;
  /** what the renderer has clips for; default: everything ('lie' needs 'sitGround' too: both happen on lawns). The rest is never planned nor written (see `INSTEAD`) */
  activities?: readonly Activity[];
  capacity?: number;
  seed?: number;
  /** what visitors take pictures of (local x, y) */
  landmarks?: readonly { x: number; y: number }[];
  /** lamps (local x, y): after dark people keep to them */
  lamps?: readonly { x: number; y: number }[];
  /** nobody appears or vanishes in the open nearer than this (m) */
  show?: number;
}

/** output activity codes: the order of ACTIVITIES in ../types.ts (checked by the tests) */
export const ACT = { walk: 0, jog: 1, stand: 2, talk: 3, phone: 4, sit: 5, sitLaptop: 6, sitGround: 7, lie: 8, eat: 9, wave: 10, photo: 11, throw: 12, catch: 13, umbrella: 14, dogwalk: 15 } as const;
/** seconds into 'throw' when the disc leaves the hand, and into 'catch' when it arrives */
export const THROW_RELEASE = 0.72, CATCH_AT = 1.05, DISC_SPEED = 9;
/** a seated clip starts from standing this far in front of the seat's middle; sitting down / getting up takes so long */
export const SIT_FRONT = 0.36, SIT_TIME = 1.6, GROUND_TIME = 1.8;

/** how an agent moves now */
export const MODE = { route: 0, local: 1, turn: 2, settle: 3, act: 4, rise: 5, dodge: 6 } as const;
/** what happens at the end of the local waypoints */
const AFTER = { seat: 0, stand: 1, gone: 2, route: 3, side: 4 } as const;
const ROLE = { student: 0, staff: 1, jogger: 2, dog: 3, visitor: 4 } as const;

/** nobody comes closer to anybody than this, centre to centre (seats and doors apart) */
export const APART = 0.4;
/** how far beside a walk people step on open ground (m) */
const SHOULDER = 0.8;
const R = 56; // route codes per agent
const CELL = 50;
const HASH = 2048;
const NEAR = 50, MID = 120;
/** camera this high over the ground (m): nobody up there sees steps, gestures or who makes room for whom */
const HIGH = 40;
/** seconds between two decisions of somebody far away or seen from the air */
const SLOW = 0.14;
const TAU = Math.PI * 2;
const NEEDS = 1, LATE = 2, UMB = 4, WAVED = 8, GLANCE = 16, GATE = 32, BOARD = 64, CUT = 128;
const MAXBALL = 16;
/** occupancy bit of a lawn that is the far end of somebody's frisbee game */
const FAREND = 1 << 30;

const wrap = (a: number) => (a > Math.PI ? a - TAU : a < -Math.PI ? a + TAU : a);
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
/** what somebody does whose activity has no clip: the first supported one down the chain; walk and stand always are */
const INSTEAD: Record<number, number> = {
  [ACT.jog]: ACT.walk, [ACT.talk]: ACT.stand, [ACT.phone]: ACT.stand, [ACT.sit]: ACT.stand, [ACT.sitLaptop]: ACT.sit, [ACT.eat]: ACT.sit,
  [ACT.lie]: ACT.sitGround, [ACT.sitGround]: ACT.stand, [ACT.wave]: ACT.stand, [ACT.photo]: ACT.phone, [ACT.throw]: ACT.stand, [ACT.catch]: ACT.stand,
  [ACT.umbrella]: ACT.walk, [ACT.dogwalk]: ACT.walk,
};
const SEATED = (a: number) => a === ACT.sit || a === ACT.sitLaptop || a === ACT.eat;

/** how far along (da, dc) from (a, c) a box of half sizes EA, EC begins; 99 when it is missed */
function enter(a: number, c: number, da: number, dc: number, EA: number, EC: number): number {
  if (Math.abs(a) < EA && Math.abs(c) < EC) return (EA - Math.abs(a) < EC - Math.abs(c) ? a * da : c * dc) < -0.02 ? 0 : 99; // against its side: walking into it or away
  let t0 = 0, t1 = 99;
  for (let k = 0; k < 2; k++) {
    const p = k ? c : a, d = k ? dc : da, E = k ? EC : EA;
    if (Math.abs(d) < 1e-6) { if (Math.abs(p) >= E) return 99; continue; }
    const u = (-E - p) / d, w = (E - p) / d;
    t0 = Math.max(t0, Math.min(u, w)); t1 = Math.min(t1, Math.max(u, w));
  }
  return t1 > t0 ? t0 : 99;
}

type Column = Float32Array | Int32Array | Uint32Array | Uint8Array | Int16Array;

export class PeopleSim {
  readonly state: PeopleState;
  /** per activity: is there a clip, and what to do instead (itself when there is) */
  private readonly can: boolean[];
  private readonly as: number[];
  /** can people play frisbee? */
  private readonly disc: boolean;
  readonly graph: WalkGraph;
  /** set by the owner before update() */
  env: PeopleEnv = defaultEnv();
  density = 1;
  readonly show: number;
  readonly reach: number;

  private readonly o: SimOptions;
  private readonly cap: number;
  private cols: { a: Column; n: number }[] = [];
  private rng: number;
  private now = 0;
  private clock = 0;
  private frame = 0;
  /** the camera: metres over the ground, in the air, too high to see anybody */
  private up = 0; private air = false; private gone = false;
  private uidNext = 1;
  private n = 0;

  // ---- agents (local metres: px east, py north)
  readonly px: Float32Array; readonly py: Float32Array;
  readonly mode: Uint8Array; readonly task: Uint8Array;
  private h: Float32Array; private spd: Float32Array; private act: Uint8Array; private since: Float32Array;
  private look: Uint32Array; private uid: Uint32Array; private gaze: Float32Array; private seatH: Float32Array;
  private outY: Float32Array; private gy: Float32Array; private vy: Float32Array; private gT: Float32Array;
  private turn: Float32Array; private last: Float32Array;
  private role: Uint8Array; readonly flags: Int32Array;
  readonly route: Int32Array; readonly rPos: Int32Array; readonly rLen: Int32Array;
  private s: Float32Array; private rem: Float32Array; private latT: Float32Array; private pref: Float32Array; private hold: Float32Array;
  private base: Float32Array;
  readonly goal: Int32Array; private goalNode: Int32Array; readonly spot: Int32Array; private seat: Int32Array; private gSeat: Int32Array; private loops: Int32Array; private dest: Int32Array;
  private detA: Float32Array; private detT: Float32Array; private wx: Float32Array; private wn: Uint8Array; private wi: Uint8Array; private after: Uint8Array;
  private sx: Float32Array; private sy: Float32Array; private fx: Float32Array; private fy: Float32Array; private faceH: Float32Array; private seatA: Uint8Array; private seatZ: Float32Array;
  private ax: Float32Array; private ay: Float32Array; private phase: Float32Array;
  private doT: Float32Array; private evT: Float32Array; private wait: Float32Array; readonly stuck: Float32Array; private ghost: Float32Array;
  /** seconds somebody has stood in the way */
  private touch: Float32Array;
  /** vehicles: none near before carT, none to touch before hitT; waiting for one (s); letting them go until; getting off a bus until */
  private carT: Float32Array; private hitT: Float32Array; private carWait: Float32Array; private yieldT: Float32Array; private passT: Float32Array;
  /** until then nobody can come near (`limit`) */
  private freeT: Float32Array;
  /** height of the model floor underfoot over the ground */
  private lift: Float32Array;
  private gateT: Float32Array;
  private line: Int32Array; // the bus stop somebody on the way to the door waited at
  readonly lead: Int32Array; readonly slot: Uint8Array; private gsize: Uint8Array; readonly friend: Int32Array;
  private ccx: Int16Array; private ccy: Int16Array;

  // ---- neighbour hash
  private head = new Int16Array(HASH).fill(-1);
  private next: Int16Array;
  private slotOf = new Map<number, number>();

  // ---- places
  private nSpots: number;
  private spKind: Uint8Array; private spX: Float32Array; private spY: Float32Array; private spH: Float32Array; private spCap: Uint8Array;
  private spNode: Int32Array; private spOcc: Uint32Array; private spStyle: Uint8Array; private spW: Float32Array; private spT: Float32Array;
  /** 0 unknown, 1 straight from its node, 2 through a via point, 3 cannot be reached */
  private spPath: Uint8Array; private spVX: Float32Array; private spVY: Float32Array;
  /** the far end of a frisbee lawn (-1 none, -2 not looked up yet) */
  private spMate: Int32Array; private spLm: Int16Array; private spIn: Float32Array; private spGot: Uint8Array;
  /** the next seat of the same bench or table (a ring) */
  private spSib: Int32Array;
  private readonly spots: NavSpot[];
  private lit: Uint8Array;
  private byKind: Int32Array[] = [];

  // ---- cells
  private cx0 = 0; private cy0 = 0; private cw = 0; private ch = 0;
  private cellOn: Uint8Array; private cellW: Float32Array; private dayW: Float32Array; private glow: Float32Array; private night = 0;
  private cellAnchor: Int32Array[] = []; private cellSpots: Int32Array[] = [];
  private onDoors: Int32Array; private nDoors = 0; private onCells: Int32Array; private nOn = 0;
  private camX = NaN; private camY = NaN; private camV = 0; private flew = false;
  private target = 0; private budget = 0; private cursor = 0; private popT = 0; private meetT = 0; private busT = 0;
  private want = new Float32Array(WANTS);

  // ---- bodies this frame
  private bodies: readonly Body[] = [];
  private carBuf: Body[] = [];
  // ---- avoidance result
  /** the neighbours seen by `avoid`: metres ahead, to the right, their speed along our heading */
  private readonly around = new Float32Array(60);
  private readonly hood = new Int32Array(32); private readonly hoodX = new Float32Array(32); private readonly hoodY = new Float32Array(32); private nNear = 0; private mvx = 0; private mvy = 0;
  private readonly vbox: BodyBox[] = new Array(12); private readonly vv = new Float32Array(12); private round = 0; private roundT = 0; private dirX = 0; private dirY = 1;
  private shift = 0; private cap_ = 99; private sqx = 0; private sqy = 0;
  // ---- seat pose result
  private qx = 0; private qy = 0; private qh = 0; private qa = 0; private qz = 0;

  // ---- catch
  private ball = { n: 0, a: new Int32Array(MAXBALL), b: new Int32Array(MAXBALL), phase: new Uint8Array(MAXBALL), t: new Float32Array(MAXBALL) };

  // counters for stats() and the tests
  readonly count = { spawned: 0, removed: 0, routes: 0, dodges: 0, meets: 0, waves: 0, boarded: 0, alighted: 0, unreachable: 0, recycled: 0, held: 0, turned: 0 };

  constructor(o: SimOptions) {
    this.o = o;
    const C = (this.cap = o.capacity ?? 400);
    this.rng = (o.seed ?? 1) | 0 || 1;
    this.show = o.show ?? 230;
    this.reach = this.show + 60;
    const f = (n = 1) => this.col(new Float32Array(C * n), n), i = (n = 1) => this.col(new Int32Array(C * n), n), b = (n = 1) => this.col(new Uint8Array(C * n), n), u = () => this.col(new Uint32Array(C), 1);
    this.px = f(); this.py = f(); this.mode = b(); this.task = b();
    this.h = f(); this.spd = f(); this.act = b(); this.since = f(); this.look = u(); this.uid = u(); this.gaze = f(); this.seatH = f();
    this.outY = f(); this.gy = f(); this.vy = f(); this.gT = f(); this.turn = f(); this.last = f();
    this.role = b(); this.flags = i(); this.route = i(R); this.rPos = i(); this.rLen = i();
    this.s = f(); this.rem = f(); this.latT = f(); this.pref = f(); this.hold = f(); this.base = f();
    this.goal = i(); this.goalNode = i(); this.spot = i(); this.seat = i(); this.gSeat = i(); this.line = i(); this.loops = i(); this.dest = i();
    this.wx = f(8); this.detA = f(); this.detT = f(); this.wn = b(); this.wi = b(); this.after = b();
    this.sx = f(); this.sy = f(); this.fx = f(); this.fy = f(); this.faceH = f(); this.seatA = b(); this.seatZ = f();
    this.ax = f(); this.ay = f(); this.phase = f();
    this.doT = f(); this.evT = f(); this.wait = f(); this.stuck = f(); this.ghost = f(); this.touch = f(); this.freeT = f(); this.carT = f(); this.hitT = f(); this.carWait = f(); this.yieldT = f(); this.passT = f(); this.lift = f(); this.gateT = f();
    this.lead = i(); this.slot = b(); this.gsize = b(); this.friend = i();
    this.ccx = this.col(new Int16Array(C), 1); this.ccy = this.col(new Int16Array(C), 1);
    this.next = new Int16Array(C);
    this.state = {
      count: 0, capacity: C, x: this.px, y: this.outY, z: new Float32Array(C), heading: this.h, speed: this.spd, activity: this.act, since: this.since,
      look: this.look, uid: this.uid, gaze: this.gaze, seat: this.seatH,
    };
    const known = new Set(o.activities ?? ACTIVITIES);
    this.can = ACTIVITIES.map((a, k) => k === ACT.walk || k === ACT.stand || known.has(a));
    this.as = ACTIVITIES.map((_, k) => { while (!this.can[k]) k = INSTEAD[k]; return k; });
    this.disc = this.can[ACT.throw] && this.can[ACT.catch];
    const m = o.mask ?? null;
    this.graph = o.graph ?? new WalkGraph(o.nav, m ? (x, y) => m.blocked(x, y) : null);
    this.lit = new Uint8Array(o.nav.edges.length); // crosswalks with a walk light
    const walked = new Set<number>(), signal = new Set<number>();
    for (const j of o.nav.junctions) if (j.control === 'signal') { signal.add(j.id); for (const ph of j.walk) for (const e of ph) walked.add(e); }
    o.nav.edges.forEach((e, k) => { if (e.kind === 'crosswalk' && (walked.has(k) || (walked.size === 0 && e.junction !== undefined && signal.has(e.junction)))) this.lit[k] = 1; });

    // places
    const lms = o.landmarks ?? [], sp = (this.spots = [...o.nav.spots, ...this.viewpoints(lms)]), S = (this.nSpots = sp.length);
    this.spMate = new Int32Array(S).fill(-2); this.spLm = new Int16Array(S).fill(-1); this.spIn = new Float32Array(S); this.spGot = new Uint8Array(S);
    this.spKind = new Uint8Array(S); this.spX = new Float32Array(S); this.spY = new Float32Array(S); this.spH = new Float32Array(S); this.spCap = new Uint8Array(S);
    this.spNode = new Int32Array(S); this.spOcc = new Uint32Array(S); this.spStyle = new Uint8Array(S); this.spW = new Float32Array(S); this.spT = new Float32Array(S);
    this.spPath = new Uint8Array(S); this.spVX = new Float32Array(S); this.spVY = new Float32Array(S);
    const kinds: number[][] = Array.from({ length: 9 }, () => []), nets = new Map<string, number>();
    sp.forEach((p, k) => {
      this.spKind[k] = SPOT[p.kind]; this.spX[k] = p.at[0]; this.spY[k] = p.at[1]; this.spH[k] = p.heading; this.spNode[k] = p.node;
      this.spCap[k] = clamp(Math.round(p.capacity || 1), 1, 30); this.spW[k] = 1;
      if (this.graph.comp[p.node] !== this.graph.main) { this.spPath[k] = 3; return; }
      // places nobody has the clips for
      if (p.kind === 'court' ? !this.disc : !this.can[ACT.sit] && (p.kind === 'bench' || (p.kind === 'cafe' && !this.can[ACT.eat]) || (p.kind === 'busstop' && (p.z ?? 0) > 0.2))) { this.spPath[k] = 3; return; }
      if (p.kind === 'court' && p.ref) {
        // the two ends of a tennis court face each other: nobody here has a racket, leave them empty
        const m = nets.get(p.ref);
        if (m === undefined) nets.set(p.ref, k);
        else if (Math.abs(Math.cos(p.heading - sp[m].heading) + 1) < 0.02 && Math.abs(hypot(p.at[0] - sp[m].at[0], p.at[1] - sp[m].at[1]) - 22.4) < 2) { this.spPath[m] = this.spPath[k] = 3; return; }
      }
      if (p.kind === 'stand') lms.forEach((l, q) => { if (hypot(l.x - p.at[0], l.y - p.at[1]) < 40) this.spLm[k] = q; });
      kinds[this.spLm[k] >= 0 ? 8 : SPOT[p.kind]].push(k);
    });
    // bus stops of the routes (npc_spots.py names them stop/<id>) and the shelters at them draw people, the others hardly
    const served = sp.filter((p) => p.kind === 'busstop' && p.ref?.startsWith('stop/'));
    if (served.length) for (const k of kinds[SPOT.busstop]) this.spW[k] = served.some((q) => hypot(q.at[0] - sp[k].at[0], q.at[1] - sp[k].at[1]) < 20) ? 2 : 0.3;
    const seats = new Map<string, number>();
    this.spSib = Int32Array.from({ length: S }, (_, k) => k);
    sp.forEach((p, k) => {
      if (!p.ref || p.z === undefined || this.spPath[k] === 3 || (p.kind !== 'bench' && p.kind !== 'cafe')) return;
      const m = seats.get(p.kind + p.ref);
      if (m === undefined) seats.set(p.kind + p.ref, k);
      else { this.spSib[k] = this.spSib[m]; this.spSib[m] = k; }
    });
    this.byKind = kinds.map((k) => Int32Array.from(k.filter((q) => this.spPath[q] !== 3)));
    this.onDoors = new Int32Array(S);

    // cells: weight, spots, anchors (points along the edges where a walker can be put)
    const g = this.graph;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let k = 0; k < g.nNodes; k++) { x0 = Math.min(x0, g.nx[k]); y0 = Math.min(y0, g.ny[k]); x1 = Math.max(x1, g.nx[k]); y1 = Math.max(y1, g.ny[k]); }
    for (const p of sp) { x0 = Math.min(x0, p.at[0]); y0 = Math.min(y0, p.at[1]); x1 = Math.max(x1, p.at[0]); y1 = Math.max(y1, p.at[1]); }
    this.cx0 = x0; this.cy0 = y0;
    const W = (this.cw = Math.max(1, Math.floor((x1 - x0) / CELL) + 1)), H = (this.ch = Math.max(1, Math.floor((y1 - y0) / CELL) + 1));
    this.cellOn = new Uint8Array(W * H); this.cellW = new Float32Array(W * H); this.dayW = new Float32Array(W * H); this.glow = new Float32Array(W * H); this.onCells = new Int32Array(W * H);
    const anchors: number[][] = Array.from({ length: W * H }, () => []), spots: number[][] = Array.from({ length: W * H }, () => []);
    const campus = new Float32Array(W * H), LEN = [0.55, 1, 1.5, 0.5, 0];
    for (let e = 0; e < g.nEdges; e++) {
      if (g.comp[g.ea[e]] !== g.main) continue;
      const n = Math.max(1, Math.round(g.len[e] / 12)), dl = g.len[e] / n;
      for (let k = 0; k < n; k++) {
        g.at(e * 2, (k + 0.5) * dl);
        const c = this.cell(g.x, g.y);
        this.cellW[c] += dl * LEN[g.kind[e]];
        if (g.kind[e] === KIND.path || g.kind[e] === KIND.plaza) campus[c] += dl;
        if (g.kind[e] < KIND.steps) anchors[c].push(e, Math.round((k + 0.5) * dl * 10));
      }
    }
    sp.forEach((p, k) => { if (this.spPath[k] !== 3) spots[this.cell(p.at[0], p.at[1])].push(k); });
    for (let c = 0; c < W * H; c++) {
      let near = 0;
      const cx = c % W, cy = (c / W) | 0;
      for (let j = -1; j <= 1; j++) for (let i2 = -1; i2 <= 1; i2++) if (cx + i2 >= 0 && cx + i2 < W && cy + j >= 0 && cy + j < H) near += campus[(cy + j) * W + cx + i2];
      this.cellW[c] *= 0.35 + 0.65 * Math.min(1, near / 250); // residential streets are quieter than campus
      this.dayW[c] = this.cellW[c];
    }
    const lamps = new Float32Array(W * H);
    for (const l of o.lamps ?? []) lamps[this.cell(l.x, l.y)]++;
    for (let c = 0; c < W * H; c++) {
      let near = 2 * lamps[c];
      const cx = c % W, cy = (c / W) | 0;
      for (let j = -1; j <= 1; j++) for (let q = -1; q <= 1; q++) if (cx + q >= 0 && cx + q < W && cy + j >= 0 && cy + j < H) near += lamps[(cy + j) * W + cx + q];
      this.glow[c] = o.lamps ? Math.min(1, near / 6) : 0.55;
    }
    this.cellAnchor = anchors.map((a) => Int32Array.from(a));
    this.cellSpots = spots.map((a) => Int32Array.from(a));
  }

  /** places to photograph a landmark from: beside the walks around it */
  private viewpoints(lms: readonly { x: number; y: number }[]): NavSpot[] {
    const g = this.graph, out: NavSpot[] = [];
    for (const l of lms) {
      const used: number[] = [];
      for (let k = 0; k < g.nNodes && used.length < 4; k++) {
        const dx = g.nx[k] - l.x, dy = g.ny[k] - l.y, d = hypot(dx, dy), a = Math.atan2(dx, dy);
        if (g.comp[k] !== g.main || d < 9 || d > 38 || used.some((q) => Math.cos(q - a) > 0.55)) continue;
        const r = Math.min(d - 1.2, 15);
        used.push(a);
        out.push({ kind: 'stand', at: [l.x + (dx / d) * r, l.y + (dy / d) * r], heading: wrap(a + Math.PI), node: k, capacity: 3 });
      }
    }
    return out;
  }

  private col<T extends Column>(a: T, n: number): T { this.cols.push({ a, n }); return a; }
  private rnd(): number {
    let x = this.rng;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    this.rng = x;
    return (x >>> 0) / 4294967296;
  }
  private cell(x: number, y: number) {
    return clamp(Math.floor((y - this.cy0) / CELL), 0, this.ch - 1) * this.cw + clamp(Math.floor((x - this.cx0) / CELL), 0, this.cw - 1);
  }
  private blocked(x: number, y: number) { return this.o.mask ? this.o.mask.blocked(x, y) : false; }
  /** slot of the agent with this uid, or -1 */
  slotFor(uid: number): number { return uid ? this.slotOf.get(uid) ?? -1 : -1; }

  // ------------------------------------------------------------------------------------------------ frame

  /** camX, camY local east / north; camAlt the camera's three.js height */
  update(dt: number, camX: number, camY: number, camAlt: number): void {
    dt = Math.min(dt, 0.1);
    this.now += dt; this.frame++;
    this.clock = this.o.time();
    this.bodies = this.o.players ? this.o.players() : [];
    this.track(dt, camX, camY);
    if (this.o.floors) { this.o.floors.budget = this.air ? 0 : 5; this.o.floors.tick(dt); } // in the air: only what is known
    const { px, py, h, spd, mode, since, uid, last, gy, vy, outY, turn, gT, after } = this, z = this.state.z;
    // seen from the air (or from afar) people keep to their line, a few decisions a second each, a slice of them a frame
    this.up = camAlt - this.o.ground(camX, camY, camAlt);
    this.air = this.up > (this.air ? HIGH - 5 : HIGH);
    this.gone = this.up > this.show + 15; // nobody can be made out from here
    this.rehash();
    const out = (this.show + 12) * (this.show + 12);
    for (let i = 0; i < this.n; i++) {
      since[i] += dt;
      const m = mode[i], dx = px[i] - camX, dy = py[i] - camY, dz = gy[i] - camAlt, d2 = dx * dx + dy * dy + dz * dz;
      const lite = this.air || d2 > MID * MID, asleep = this.gone || (d2 > out && !this.air);
      if (asleep) {
        // out of sight: on their way in larger steps
        if (this.now - last[i] < 0.4 + (uid[i] & 7) * 0.02) continue;
        if (this.gone) { last[i] = this.now; continue; }
      }
      if (m === MODE.settle || m === MODE.rise) this.slide(i, dt);
      else {
        const el = asleep ? Math.min(0.6, this.now - last[i]) : dt, v = spd[i] * el;
        if (turn[i] !== 0) h[i] = wrap(h[i] + turn[i] * el);
        if (v > 0) {
          const x = Math.sin(h[i]) * v, y = Math.cos(h[i]) * v;
          if (lite) { px[i] += x; py[i] += y; } else this.walkOn(i, x, y, v, dt);
        }
        gy[i] += vy[i] * Math.min(el, Math.max(0, gT[i] + 0.01 * el - this.now + el - dt)); // (not past the height aimed at)
      }
      const every = lite ? 12 : d2 < NEAR * NEAR ? 1 : 3;
      if (lite ? this.now - last[i] >= (m === MODE.act ? 0.45 : SLOW) + (uid[i] & 7) * 0.004 : every === 1 || (this.frame + uid[i]) % every === 0) {
        const el = Math.min(0.6, this.now - last[i]);
        last[i] = this.now;
        this.think(i, el, every);
        if (after[i] === 255) { this.remove(i); i--; this.rehash(); continue; }
      }
    }
    if (!this.gone || this.flew || this.frame % 6 === 0) {
      if (!this.gone) this.catchBalls(dt);
      if (!this.air || this.frame % 2 === 0) this.plans();
      this.population(this.gone ? dt * 6 : dt);
    }
    for (let i = 0; i < this.n; i++) { z[i] = -py[i]; outY[i] = gy[i]; }
    this.state.count = this.n;
  }

  private rehash() {
    const { head, next, px, py, ccx, ccy } = this;
    head.fill(-1);
    for (let i = 0; i < this.n; i++) {
      const cx = (ccx[i] = Math.floor(px[i] / 4)), cy = (ccy[i] = Math.floor(py[i] / 4));
      const k = (Math.imul(cx, 73856093) ^ Math.imul(cy, 19349663)) & (HASH - 1);
      next[i] = head[k]; head[k] = i;
    }
  }

  // ------------------------------------------------------------------------------------------------ deciding

  private think(i: number, dt: number, every: number) {
    const m = this.mode[i];
    if (this.evT[i] > 0) this.evT[i] -= dt;
    if (every < 12) this.reactions(i, dt, every);
    if (this.mode[i] !== m) return;
    if (m === MODE.route) this.follow(i, dt, every);
    else if (m === MODE.local) this.local(i, dt, every);
    else if (m === MODE.act) this.doing(i, dt);
    else if (m === MODE.turn) {
      const e = wrap(this.faceH[i] - this.h[i]);
      this.spd[i] = 0; this.rotate(i, e, dt, 3.2);
      this.standAct(i);
      if (Math.abs(e) < 0.12) this.sitDown(i);
    } else if (m === MODE.dodge) {
      this.phase[i] -= dt;
      this.rotate(i, wrap(this.faceH[i] - this.h[i]), dt, 14);
      const t = this.phase[i];
      const px = this.px[i] + Math.sin(this.h[i]) * 0.5, py = this.py[i] + Math.cos(this.h[i]) * 0.5;
      this.spd[i] = t > 0.12 && !this.blocked(px, py) ? Math.min(3.2, this.spd[i] + 16 * dt) : Math.max(0, this.spd[i] - 14 * dt);
      this.set(i, ACT.jog);
      if (t <= 0) {
        this.spd[i] = 0; this.mode[i] = MODE.act; this.after[i] = AFTER.side; this.seatA[i] = this.standCode(i);
        this.doT[i] = 1.2 + 1.6 * this.rnd(); this.faceH[i] = Math.atan2(this.ax[i] - this.px[i], this.ay[i] - this.py[i]);
      }
    }
    // the ground ahead, a few times a second; the height moves toward it steadily (steps become a ramp)
    if (this.now >= this.gT[i]) {
      const v = this.spd[i], tick = Math.max(1e-3, dt), step = Math.max(1, Math.ceil((v < 0.05 ? 0.5 : every === 12 ? 0.35 : 0.12) / tick - 0.05)) * tick;
      const y = this.ground(i, this.px[i] + Math.sin(this.h[i]) * v * step, this.py[i] + Math.cos(this.h[i]) * v * step, this.gy[i], every < 12);
      this.vy[i] = clamp((y - this.gy[i]) / step, -4, 4);
      this.gT[i] = this.now + step - 0.01 * tick;
    }
  }

  private set(i: number, a: number) { a = this.as[a]; if (this.act[i] !== a) { this.act[i] = a; this.since[i] = 0; } }
  private standCode(i: number) { return this.role[i] === ROLE.dog ? ACT.dogwalk : this.flags[i] & UMB ? ACT.umbrella : ACT.stand; }
  private standAct(i: number) { this.set(i, this.standCode(i)); }
  private walkAct(i: number) {
    this.set(i, this.role[i] === ROLE.jogger || (this.flags[i] & LATE && this.spd[i] > (this.act[i] === ACT.jog ? 1.6 : 2.2)) ? this.as[ACT.jog] : this.role[i] === ROLE.dog ? ACT.dogwalk : this.flags[i] & UMB ? ACT.umbrella : ACT.walk);
  }

  /** sets the turn rate (applied every frame) toward `err`: at most `max` rad/s, easing in and out */
  private rotate(i: number, err: number, dt: number, max: number) {
    const want = clamp(err * Math.min(5, 0.7 / dt), -max, max);
    this.turn[i] += clamp(want - this.turn[i], -max * 6 * dt, max * 6 * dt);
  }

  /** moves toward a point: heading, then speed (slower while turning hard) */
  private steer(i: number, tx: number, ty: number, v: number, dt: number) {
    const dx = tx - this.px[i], dy = ty - this.py[i], d = hypot(dx, dy);
    let err = 0;
    if (d <= 0.08) this.turn[i] = 0;
    else {
      const round = this.detT[i] > 0; // going round something solid
      if (round) this.detT[i] -= dt;
      err = wrap((round ? this.detA[i] : Math.atan2(dx, dy)) - this.h[i]);
      if (this.spd[i] > 0.05 || v > 0.05) this.rotate(i, err, dt, this.role[i] === ROLE.jogger ? 3.4 : this.spd[i] > 0.7 ? 2.1 : 3); else this.turn[i] = 0;
    }
    const a = Math.abs(err);
    v *= a > 1.3 ? 0.12 : a > 0.35 ? 1 - 0.85 * ((a - 0.35) / 0.95) : 1;
    const s = this.spd[i];
    this.spd[i] = v > s ? Math.min(v, s + 1.7 * dt) : Math.max(v, s - 3.2 * dt);
    if (this.spd[i] < 0.02 && v < 0.02) this.spd[i] = 0;
  }

  /** a person's own pace now */
  private pace(i: number): number {
    const e = this.env, r = this.role[i];
    let v = this.base[i];
    if (r === ROLE.jogger) return v;
    if (this.flags[i] & LATE) return v * 2.1;
    if (e.rain > 0.05) v *= this.flags[i] & UMB ? 1.1 : 1.3;
    if (e.snowCover > 0.3) v *= 0.9;
    return v;
  }

  private follow(i: number, dt: number, every: number) {
    const g = this.graph, { route, rPos, rLen, s, px, py, spd, latT } = this, b = i * R;
    if (rPos[i] >= rLen[i]) { if (this.goal[i] >= 0 && !(this.flags[i] & NEEDS)) this.approach(i, every); else this.idle(i, dt); return; }
    let code = route[b + rPos[i]], e = code >> 1, L = g.len[e];
    // progress along the line
    g.at(code, s[i]);
    const ex = px[i] - g.x, ey = py[i] - g.y, moved = spd[i] * dt;
    const along = ex * g.tx + ey * g.ty;
    let ds = clamp(along, 0.3 * moved, moved * 1.7 + 0.05);
    if (along < -1.6) ds = -0.5 * dt;
    s[i] = Math.max(0, s[i] + ds); this.rem[i] -= ds;
    let lat = ex * g.ty - ey * g.tx;
    const lastCode = rPos[i] === rLen[i] - 1;
    if (!lastCode && L - s[i] < 0.4 + Math.abs(lat)) {
      // past the mitre line of the corner?
      const nx = route[b + rPos[i] + 1], node = g.end(code), ctx = g.tx, cty = g.ty;
      g.at(nx, 0);
      const cross = (px[i] - g.nx[node]) * (ctx + g.tx) + (py[i] - g.ny[node]) * (cty + g.ty);
      const red = g.kind[nx >> 1] === KIND.crosswalk && !(this.flags[i] & GATE);
      if ((cross >= 0 || s[i] >= L) && !red) {
        this.rem[i] -= Math.max(0, L - s[i]);
        rPos[i]++; s[i] = 0; code = nx; e = code >> 1; L = g.len[e];
        this.flags[i] &= ~GATE;
        g.at(code, 0);
        lat = (px[i] - g.x) * g.ty - (py[i] - g.y) * g.tx;
      }
    }
    const left = L - s[i], end = rPos[i] === rLen[i] - 1;
    if ((this.goal[i] < 0 && this.goalNode[i] < 0) || this.flags[i] & CUT) { if (this.rem[i] < 40) this.flags[i] |= NEEDS; }
    // the end of the route: on to the seat / door, off the graph
    if (end && !(this.flags[i] & NEEDS) && left < 0.8 + Math.min(1.5, Math.abs(lat))) {
      if (this.goal[i] >= 0) { this.approach(i, every); return; }
      this.flags[i] |= NEEDS; // a jogger's next leg
    }
    // side events
    const kind = g.kind[e];
    if (this.evT[i] <= 0) this.sideEvent(i, code, left);
    if (this.mode[i] !== MODE.route) return;

    // speed
    let v = this.pace(i);
    if (kind === KIND.steps) v *= this.role[i] === ROLE.jogger ? 0.7 : 0.62;
    if (kind === KIND.crosswalk) v = Math.max(v, 1.35) * 1.08;
    let cap = 99, waiting = false;
    if (!end) {
      const nx = route[b + rPos[i] + 1];
      if (g.kind[nx >> 1] === KIND.crosswalk && left < 7) {
        if (!(this.flags[i] & GATE) || left > 0.3 || spd[i] < 0.6) {
          const go = left > 3.2 ? this.lightFor(nx >> 1) : this.gate(i, nx);
          if (left < 1 && go) this.flags[i] |= GATE; else this.flags[i] &= ~GATE;
          if (!go) {
            const stop = 0.45 + 1.1 * hash01(this.look[i] ^ 0x51);
            cap = left <= stop ? 0 : Math.sqrt(2 * 0.9 * (left - stop));
            waiting = cap < 0.25;
            if (waiting) cap = 0;
          }
        }
      } else if (g.kind[nx >> 1] === KIND.steps && left < 1.5) cap = 1.1;
    } else if (this.flags[i] & NEEDS) cap = left < 0.3 ? 0 : Math.sqrt(2 * (left - 0.3));
    // walking together
    const slotN = this.gsize[i];
    let slotLat = 0;
    g.corridor(code, s[i]);
    let lo = g.lo, hi = g.hi;
    const tight = hi - lo < 0.45;
    if (slotN > 1) {
      const w = hi - lo, per = clamp(Math.floor(w / 0.75) + 1, 1, Math.min(3, slotN)), row = (this.slot[i] / per) | 0, colN = this.slot[i] % per;
      slotLat = (colN - (Math.min(per, slotN - row * per) - 1) / 2) * 0.75;
      const l = this.slotFor(this.lead[i]);
      if (l >= 0 && l !== i) {
        const behind = this.dest[i] === this.dest[l] ? this.rem[i] - (this.rem[l] + row * 1.05) : this.dest[i] < this.dest[l] ? 3 : -3;
        if (kind !== KIND.crosswalk) {
          // at a walk or not at all: whoever is ahead of a lead who stands stands too, and far ahead waits for them
          const lv = this.mode[l] === MODE.route ? this.spd[l] : 0.9;
          v = Math.max(0.55, Math.max(lv, 0.5) * (1 + clamp(behind * 0.45, -0.4, 0.45)));
          if (this.dest[i] === this.dest[l] && behind < (spd[i] < 0.1 ? (lv < 0.2 ? 0.5 : -0.8) : lv < 0.2 ? 0 : -3)) {
            cap = 0;
            if (this.stuck[i] > 8) { this.lead[i] = 0; this.gsize[i] = 1; this.slot[i] = 0; } // that takes too long: on alone
          }
        }
      } else if (l === i) {
        const lag = this.groupLag(i);
        if (lag > 2.5 && kind !== KIND.crosswalk) { v *= lag > 6 ? 0 : 0.6; if (lag > 6) { this.wait[i] += dt; waiting = true; if (this.wait[i] > 60) this.disband(i); } }
      }
    }
    // look ahead on the line
    const look = 1 + 0.55 * spd[i] + 0.55 * Math.min(1.5, Math.abs(lat));
    let cs = s[i] + look, cp = rPos[i], cc = code;
    while (cs > g.len[cc >> 1] && cp < rLen[i] - 1 && !(cap < 90 && cp === rPos[i])) { cs -= g.len[cc >> 1]; cc = route[b + ++cp]; }
    g.corridor(cc, Math.min(cs, g.len[cc >> 1]));
    lo = g.lo; hi = g.hi;
    const w = hi - lo, spread = slotN > 1 ? Math.min(w / 2, (Math.min(3, slotN) - 1) * 0.375) : 0;
    const home = clamp(lo + w * (0.5 + 0.5 * this.pref[i]), lo + spread, hi - spread) + clamp(slotLat, -w / 2, w / 2);
    // others
    let goalLat = home;
    if (every === 12) this.round = 0;
    else {
      // beside a walk with open ground people may step off it to let others pass
      let offR = 0, offL = 0;
      if (g.soft[e] && slotN < 2) {
        const c = Math.cos(this.h[i]), q = Math.sin(this.h[i]), ax = px[i] + q * 1.2, ay = py[i] + c * 1.2;
        if (!this.blocked(ax + c * SHOULDER, ay - q * SHOULDER) && !this.blocked(px[i] + c * SHOULDER, py[i] - q * SHOULDER)) offR = SHOULDER;
        if (!this.blocked(ax - c * SHOULDER, ay + q * SHOULDER) && !this.blocked(px[i] - c * SHOULDER, py[i] + q * SHOULDER)) offL = SHOULDER;
      }
      g.at(code, s[i]);
      this.dirX = g.tx; this.dirY = g.ty;
      // somebody stands where the crosswalk ends: off it to the side
      if (kind === KIND.crosswalk && this.touch[i] > 0.7) { offR = offL = 1.6; lo -= 1.6; hi += 1.6; }
      this.avoid(i, dt, Math.min(v, cap), hi - lat + offR, lat - lo + offL);
      if (this.round > 0) hi = Math.max(hi, lat + this.round); else if (this.round < 0) lo = Math.min(lo, lat + this.round);
      if (this.shift > hi - lat && offR) hi = Math.min(hi + offR, lat + this.shift); else if (-this.shift > lat - lo && offL) lo = Math.max(lo - offL, lat + this.shift);
      if (this.cap_ < cap) cap = this.cap_;
      if (this.shift !== 0) { goalLat = lat + this.shift; this.hold[i] = 0.5; } else if ((this.hold[i] -= dt) > 0) goalLat = latT[i];
    }
    goalLat = clamp(goalLat, lo, hi);
    const rate = (this.hold[i] > 0 ? 1.5 : 0.4) * dt;
    latT[i] = clamp(latT[i] + clamp(goalLat - latT[i], -rate, rate), lo, hi);
    g.at(cc, cs);
    let tx = g.x + g.ty * latT[i], ty = g.y - g.tx * latT[i];
    const over = cs - g.len[cc >> 1];
    if (over > 0) { tx += g.tx * over; ty += g.ty * over; }
    if (waiting) {
      // stand at the kerb, facing across
      this.wait[i] += dt;
      spd[i] = Math.max(0, spd[i] - 3 * dt);
      if (!end) { g.at(route[b + rPos[i] + 1], 0); const err = wrap(Math.atan2(g.tx, g.ty) - this.h[i]); if (Math.abs(err) > 0.2) this.rotate(i, err, dt, 1.8); else this.turn[i] = 0; }
    } else {
      if (this.round !== 0 && this.roundT < 0.6) { tx = px[i] + this.dirY * this.round + this.dirX * 0.15; ty = py[i] - this.dirX * this.round + this.dirY * 0.15; } // along its side first
      this.steer(i, tx, ty, Math.min(v, cap), dt);
    }
    if (every < 12) {
      if (hi - lo > 0.45 && !tight) this.wall(i, every, tx, ty); // else: a gap the data knows better
      this.press(i, dt);
    }
    // clip
    if (spd[i] > 0.3) { if (this.since[i] > 0.25 || spd[i] > 0.9) this.walkAct(i); if (!waiting) this.wait[i] = 0; }
    else if (spd[i] < 0.06 && this.since[i] > 0.35) {
      if (waiting && this.wait[i] > 3.5 && this.slotFor(this.lead[i]) < 0 && !(this.flags[i] & UMB) && this.role[i] !== ROLE.dog && hash01(this.look[i] ^ 0x77) < 0.4) this.set(i, ACT.phone);
      else if (this.act[i] !== ACT.phone) this.standAct(i);
    }
    // no progress though nobody stops us
    if (!waiting && !(this.flags[i] & NEEDS) && v > 0.3 && spd[i] < 0.2) {
      this.stuck[i] += dt;
      if (this.stuck[i] > 2 && this.ghost[i] <= 0) this.ghost[i] = 3;
    } else if (spd[i] > 0.4) this.stuck[i] = Math.max(0, this.stuck[i] - dt);
    if (this.ghost[i] > 0) this.ghost[i] -= dt;
    if (this.touch[i] > 3 + 3 * hash01(this.look[i] ^ 0x88)) this.turnBack(i);
  }

  /** at the end of a route with no plan yet */
  private idle(i: number, dt: number) {
    this.flags[i] |= NEEDS; this.turn[i] = 0;
    this.spd[i] = Math.max(0, this.spd[i] - 2.5 * dt);
    if (this.spd[i] < 0.06) this.standAct(i);
  }

  private groupLag(i: number): number {
    let lag = 0;
    const u = this.uid[i];
    for (let j = 0; j < this.n; j++) {
      if (this.lead[j] !== u || j === i) continue;
      const d = this.dest[j] === this.dest[i] ? this.rem[j] - this.rem[i] - 1 : 0;
      if (this.mode[j] === MODE.route && d > lag) lag = d;
      if (this.mode[j] !== MODE.route) { const q = hypot(this.px[j] - this.px[i], this.py[j] - this.py[i]); if (q > lag) lag = q; }
    }
    return lag;
  }
  private disband(i: number) {
    const u = this.uid[i];
    for (let j = 0; j < this.n; j++) if (this.lead[j] === u) { this.lead[j] = 0; this.gsize[j] = 1; this.slot[j] = 0; }
  }

  private lightFor(edge: number): boolean {
    return this.lit[edge] ? this.o.signals.walk(edge, this.clock) : true;
  }

  /** may this walker step onto the crosswalk `code` now? */
  private gate(i: number, code: number): boolean {
    const edge = code >> 1, light = this.lit[edge] === 1;
    if (light && !this.o.signals.walk(edge, this.clock)) { this.yieldT[i] = this.now + 1.2; return false; } // nobody need stop for us
    if (!this.o.carsNear) return true;
    // no car on the crossing, and none that would reach our point of its lane about when we do
    const g = this.graph, L = g.len[edge];
    g.at(code, 0);
    const x0 = g.x, y0 = g.y, tx = g.tx, ty = g.ty, slack = light ? 0.9 : this.wait[i] > 9 ? 1.3 : 2;
    const n = this.o.carsNear(x0 + (tx * L) / 2, y0 + (ty * L) / 2, light ? 16 : 85, this.carBuf);
    for (let k = 0; k < n; k++) {
      const c = this.carBuf[k], dx = c.x - x0, dy = c.y - y0, along = dx * tx + dy * ty, off = dx * ty - dy * tx, v = c.vx * ty - c.vy * tx; // off, v: along the road
      const reach = c.radius + 1.6;
      // it has waited long enough: the next ones let it go
      if (c.box && c.box.waited > 8 && this.wait[i] < 9 && Math.abs(off) < 12 && along > -2 && along < L + 2) { this.yieldT[i] = this.now + 1.2; return false; }
      if (Math.abs(v) < 0.7) { if (Math.abs(off) < c.radius + 0.3 && along > -1 && along < L + 1 && this.wait[i] < 14) return false; continue; }
      const eta = -off / v, pad = reach / Math.abs(v);
      if (eta < -pad) continue; // has passed
      const at = along + (c.vx * tx + c.vy * ty) * Math.max(0, eta);
      if (at < -2.5 || at > L + 2.5) continue;
      const we = Math.max(0, at) / 1.45;
      if (eta - pad < we + slack && eta + pad > we - slack * 0.8) return false;
    }
    return true;
  }

  // ------------------------------------------------------------------------------------------------ keeping apart

  /**
   * The part of a move that brings nobody closer than APART to anybody (who is closer already may only get away) -> mvx, mvy.
   * People move one after the other, so this holds for every pair at any speed and distance from the camera; the planning in
   * `avoid` is there so that it rarely has to act. False: somebody was in the way.
   */
  private limit(i: number, dx: number, dy: number): boolean {
    if (this.now < this.freeT[i]) { this.mvx = dx; this.mvy = dy; return true; }
    const { px, py, fx, fy, gy, mode, head, next, hood, hoodX, hoodY } = this, X = px[i], Y = py[i], r = APART + 0.12 + Math.abs(dx) + Math.abs(dy);
    const R0 = 3, x0 = Math.floor((X - R0) / 4), x1 = Math.floor((X + R0) / 4), y0 = Math.floor((Y - R0) / 4), y1 = Math.floor((Y + R0) / 4);
    let n = 0, free = true, d2 = R0 * R0;
    for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++)
      for (let j = head[(Math.imul(cx, 73856093) ^ Math.imul(cy, 19349663)) & (HASH - 1)]; j >= 0; j = next[j]) {
        if (j === i || j >= this.n) continue;
        const up = mode[j] === MODE.rise, ox = (up ? fx[j] : px[j]) - X, oy = (up ? fy[j] : py[j]) - Y; // who gets up has the place they will stand on
        d2 = Math.min(d2, ox * ox + oy * oy);
        if (Math.abs(ox) < r && Math.abs(oy) < r && Math.abs(gy[j] - gy[i]) < 1.6 && n < hood.length) { hood[n] = j; hoodX[n] = ox; hoodY[n++] = oy; }
      }
    this.nNear = n;
    // nobody can be here before then: two at 4.2 m/s, one of them perhaps getting up from a seat 0.6 m off
    this.freeT[i] = this.now + (Math.sqrt(d2) - APART - 0.65) / 8.5;
    for (let pass = 0; pass < 2 && n; pass++) for (let k = 0; k < n; k++) {
      const ox = hoodX[k], oy = hoodY[k], ex = ox - dx, ey = oy - dy, d0 = hypot(ox, oy), d1 = hypot(ex, ey);
      if (d1 >= APART || d1 >= d0) continue;
      free = false;
      const nx = d0 > 1e-4 ? ox / d0 : 1, ny = d0 > 1e-4 ? oy / d0 : 0, over = dx * nx + dy * ny - Math.max(0, d0 - APART);
      if (over > 0) { dx -= nx * over; dy -= ny * over; }
    }
    if (!free) for (let k = 0; k < n; k++) {
      const ox = hoodX[k], oy = hoodY[k], d1 = hypot(ox - dx, oy - dy);
      if (d1 < APART - 0.004 && d1 < hypot(ox, oy) - 1e-5) { dx = dy = 0; break; }
    }
    this.mvx = dx; this.mvy = dy;
    return free;
  }

  /** a step along the heading; somebody in the way: along them, a little to the side, else not at all */
  private walkOn(i: number, dx: number, dy: number, v: number, dt: number) {
    const X = this.px[i], Y = this.py[i];
    if (this.step(i, dx, dy)) { this.px[i] = X + dx; this.py[i] = Y + dy; if (this.touch[i] > 0) this.touch[i] = Math.max(0, this.touch[i] - dt); return; }
    // the one in front: go round on the side where they are not, on the right when they are dead ahead
    let side = 1, best = 9;
    const hx = dx / v, hy = dy / v;
    for (let k = 0; k < this.nNear; k++) {
      const j = this.hood[k], ox = this.px[j] - X, oy = this.py[j] - Y, d = hypot(ox, oy);
      if (d < best && ox * hx + oy * hy > 0) { best = d; side = ox * hy - oy * hx > 0.06 ? -1 : 1; }
    }
    const q = side * Math.min(0.55 * dt, v);
    let mx = this.mvx, my = this.mvy;
    this.step(i, mx + hy * q, my - hx * q);
    if (hypot(this.mvx, this.mvy) > 1e-5 && (!this.blocked(X + this.mvx, Y + this.mvy) || this.blocked(X, Y))) { mx = this.mvx; my = this.mvy; }
    else { this.step(i, mx, my); mx = this.mvx; my = this.mvy; if (this.blocked(X + mx, Y + my) && !this.blocked(X, Y)) mx = my = 0; }
    this.px[i] = X + mx; this.py[i] = Y + my;
    const gone = Math.max(0, mx * hx + my * hy) / dt;
    if (gone < 0.5 * this.spd[i]) this.touch[i] += dt;
    this.spd[i] = Math.max(Math.min(this.spd[i], gone + 0.12), this.spd[i] - 5 * dt);
    this.count.held++;
  }

  /** two who cannot pass each other in a gap: one goes back the way they came */
  private turnBack(i: number) {
    const b = i * R, g = this.graph, code = this.route[b + this.rPos[i]];
    this.touch[i] = 0;
    if (this.rPos[i] >= this.rLen[i] || g.kind[code >> 1] === KIND.crosswalk) return;
    if (this.lead[i] === this.uid[i]) this.disband(i);
    this.lead[i] = 0; this.gsize[i] = 1; this.slot[i] = 0;
    this.freeGoal(i);
    this.route[b] = code ^ 1; this.rPos[i] = 0; this.rLen[i] = 1; this.s[i] = g.len[code >> 1] - this.s[i]; this.dest[i] = g.end(code ^ 1);
    this.latT[i] = -this.latT[i]; this.flags[i] = (this.flags[i] & ~(GATE | CUT)) | NEEDS; this.measure(i); this.count.turned++;
  }

  // ------------------------------------------------------------------------------------------------ vehicles

  /** the boxes of the vehicles within about 12 m -> vbox, vv (their speed); 0 at once while none can be near */
  private boxesNear(i: number): number {
    if (!this.o.carsNear || this.now < this.carT[i]) return 0;
    const X = this.px[i], Y = this.py[i], n = this.o.carsNear(X, Y, 24, this.carBuf), V = this.vbox;
    let m = 0, near = 22;
    for (let k = 0; k < n; k++) {
      const c = this.carBuf[k], b = c.box;
      if (!b || (m && V[m - 1] === b) || (c.z !== undefined && Math.abs(c.z - this.gy[i]) > 2.5)) continue;
      const dx = X - b.x, dy = Y - b.y, d = hypot(Math.max(0, Math.abs(dx * b.hx + dy * b.hy) - b.hl), Math.max(0, Math.abs(dx * b.hy - dy * b.hx) - b.hw));
      if (d < near) near = d;
      if (d > 12 || m >= V.length) continue;
      V[m] = b; this.vv[m++] = c.vx * b.hx + c.vy * b.hy;
    }
    // who comes at 15 m/s is not here before then: nothing to decide until carT, nothing to run into until hitT
    this.carT[i] = near > 14 ? this.now + (near - 12) / 18 : 0;
    this.hitT[i] = near > 2 ? this.now + (near - 1.5) / 18 : 0;
    return near > 12 ? 0 : m;
  }

  /**
   * Right of way, one rule for both sides (the other half is `people` in src/npc/cars/sim.ts). A vehicle is its box, never a
   * row of circles. Standing in our way: round the end that is nearer (`round`), or wait for it to go on when neither end is
   * free. Driving: let it pass, unless it is stopping for us or standing still would not help. Who has waited 3 s for a
   * vehicle that stands says so (`yields`): then it goes. Returns the speed allowed.
   */
  private vehicles(i: number, v: number, road: boolean, dt: number): number {
    this.round = 0;
    const n = this.passT[i] > this.now || this.flags[i] & BOARD ? 0 : this.boxesNear(i);
    let cap = 99, body = false;
    const X = this.px[i], Y = this.py[i], hx = this.dirX, hy = this.dirY, vi = Math.max(0.9, Math.min(v, 1.6)), V = this.vbox;
    for (let k = 0; k < n; k++) {
      const b = V[k], cv = this.vv[k], dx = X - b.x, dy = Y - b.y, a = dx * b.hx + dy * b.hy, c = dx * b.hy - dy * b.hx, da = hx * b.hx + hy * b.hy, dc = hx * b.hy - hy * b.hx;
      const EA = b.hl + 0.4, EC = b.hw + 0.4;
      // it waited for people and is let go, or creeps past: a step back from its side, its tail swings out as it turns
      const beside = Math.abs(c) - b.hw;
      if (beside < 1.1 && Math.abs(a) < EA && (Math.abs(cv) < 0.5 ? b.waited > 2 && this.yieldT[i] > this.now : cv < 3)) { const q = (c > 0 ? 1 : -1) * (1.1 - Math.max(0, beside)); this.sqx += b.hy * q; this.sqy -= b.hx * q; }
      if (Math.abs(cv) < 0.5) {
        const t = enter(a, c, da, dc, EA, EC);
        if (t > (road ? 4 : 2.5)) continue;
        // how far to the right of our line its corners lie
        const ra = hy * b.hx - hx * b.hy, rc = hy * b.hy + hx * b.hx, off = -(a * ra + c * rc), w = Math.abs(EA * ra) + Math.abs(EC * rc), R1 = off + w + 0.05, L1 = off - w - 0.05;
        const okR = R1 < 3.4 && this.gap(n, k, X + hx * t + hy * R1, Y + hy * t - hx * R1), okL = -L1 < 3.4 && this.gap(n, k, X + hx * t + hy * L1, Y + hy * t - hx * L1);
        if (okR || okL) {
          if (this.round === 0) { this.round = okR && (!okL || R1 <= -L1) ? R1 : L1; this.roundT = t; }
          if (t < 0.5) cap = Math.min(cap, 0.9);
        } else { cap = Math.min(cap, t < 0.4 ? 0 : Math.sqrt(1.6 * (t - 0.35))); if (t < 0.8) body = true; }
        continue;
      }
      // driving: where both are over the next seconds
      let hit = 9, still = false;
      for (let t = 0.2; t < 2.7; t += 0.3) {
        const q = a - cv * t;
        if (hit === 9 && Math.abs(q + da * vi * t) < EA + 0.5 && Math.abs(c + dc * vi * t) < EC + 0.1) hit = t;
        if (Math.abs(q) < EA && Math.abs(c) < EC) still = true;
      }
      if (hit === 9 || still) continue;
      if (road && b.waited > 0 && cv < 1.2 && a > 0) continue; // it lets us go
      cap = Math.min(cap, hit < 1.6 ? 0 : 0.5);
    }
    if (cap < 0.3) {
      this.carWait[i] += dt;
      if (body || this.carWait[i] > 3) this.yieldT[i] = this.now + 1.2;
    } else this.carWait[i] = Math.max(0, this.carWait[i] - 2 * dt);
    return cap;
  }

  /** nobody else's box over that point */
  private gap(n: number, but: number, x: number, y: number): boolean {
    for (let k = 0; k < n; k++) {
      if (k === but) continue;
      const b = this.vbox[k], dx = x - b.x, dy = y - b.y;
      if (Math.abs(dx * b.hx + dy * b.hy) < b.hl + 0.3 && Math.abs(dx * b.hy - dy * b.hx) < b.hw + 0.3) return false;
    }
    return !this.blocked(x, y);
  }

  /** keeps the move (mvx, mvy) out of the vehicles: along their sides, never deeper in; false: it was changed */
  private offCars(i: number): boolean {
    const n = this.now < this.hitT[i] || this.passT[i] > this.now || this.flags[i] & BOARD ? 0 : this.boxesNear(i);
    let free = true;
    for (let k = 0; k < n; k++) {
      const b = this.vbox[k], m = this.vv[k] > 0.3 ? 0.3 : 0.2, EA = b.hl + m, EC = b.hw + m, dx = this.px[i] - b.x, dy = this.py[i] - b.y;
      const a = dx * b.hx + dy * b.hy, c = dx * b.hy - dy * b.hx;
      let a1 = a + this.mvx * b.hx + this.mvy * b.hy, c1 = c + this.mvx * b.hy - this.mvy * b.hx;
      if (Math.abs(a1) >= EA || Math.abs(c1) >= EC) continue;
      if (Math.abs(c) >= EC) c1 = c > 0 ? EC : -EC;
      else if (Math.abs(a) >= EA) a1 = a > 0 ? EA : -EA;
      else if (Math.min(EA - Math.abs(a1), EC - Math.abs(c1)) <= Math.min(EA - Math.abs(a), EC - Math.abs(c))) continue;
      else if (EC - Math.abs(c) < EA - Math.abs(a)) { if (c1 * c < c * c) c1 = c; } // never deeper, but along it
      else if (a1 * a < a * a) a1 = a;
      free = false;
      const ma = a1 - a, mc = c1 - c;
      this.mvx = ma * b.hx + mc * b.hy; this.mvy = ma * b.hy - mc * b.hx;
    }
    return free;
  }

  /** `limit`, and out of the vehicles */
  private step(i: number, dx: number, dy: number): boolean {
    const free = this.limit(i, dx, dy);
    if (this.offCars(i)) return free;
    if (!this.limit(i, this.mvx, this.mvy) || !this.offCars(i)) this.mvx = this.mvy = 0;
    return false;
  }

  // ------------------------------------------------------------------------------------------------ avoidance

  /**
   * Predicts the closest approach to everybody near -> shift (lateral metres, right positive), cap_ (speed), sqx, sqy (push out
   * of an overlap). `roomR` / `roomL`: free width to each side. Head-on both keep right; at a crossing the higher uid gives way.
   */
  private avoid(i: number, dt: number, v: number, roomR: number, roomL: number) {
    const { px, py, h, spd, uid, ccx, ccy, head, next } = this;
    const hx = Math.sin(h[i]), hy = Math.cos(h[i]), rx = hy, ry = -hx, vi = Math.max(spd[i], 0.35 * v), X = px[i], Y = py[i];
    let sR = 0, sL = 0, cap = 99, nA = 0, passV = 99, passL = 0, passF = 0;
    const A = this.around;
    this.sqx = this.sqy = 0;
    const ghost = this.ghost[i] > 0, crossingRoad = this.mode[i] === MODE.route && this.graph.kind[this.route[i * R + this.rPos[i]] >> 1] === KIND.crosswalk;
    for (let oy = -1; oy <= 1; oy++) for (let ox = -1; ox <= 1; ox++) {
      const qx = ccx[i] + ox, qy = ccy[i] + oy;
      for (let j = head[(Math.imul(qx, 73856093) ^ Math.imul(qy, 19349663)) & (HASH - 1)]; j >= 0; j = next[j]) {
        if (j === i || j >= this.n || ccx[j] !== qx || ccy[j] !== qy) continue;
        const dx = px[j] - X, dy = py[j] - Y, d2 = dx * dx + dy * dy;
        if (d2 > 25) continue;
        const mj = this.mode[j], still = mj === MODE.act || mj === MODE.settle || mj === MODE.rise || mj === MODE.turn;
        const mates = this.lead[i] !== 0 && this.lead[i] === this.lead[j];
        if (d2 < 0.3) {
          const d = Math.sqrt(d2) || 0.01, push = (0.55 - d) * (still ? 1 : 0.5);
          this.sqx -= (dx / d) * push; this.sqy -= (dy / d) * push;
        }
        const f = dx * hx + dy * hy, l = dx * rx + dy * ry;
        if (nA < A.length) { A[nA] = f; A[nA + 1] = l; A[nA + 2] = spd[j] * Math.cos(h[j] - h[i]); nA += 3; }
        if (f < -0.25) continue;
        const vj = spd[j], c = Math.cos(h[j] - h[i]), wf = vj * c - vi, wl = vj * (Math.sin(h[j]) * rx + Math.cos(h[j]) * ry);
        const need = mates ? 0.5 : ghost ? 0.42 : 0.68;
        const w2 = wf * wf + wl * wl;
        let t = w2 > 1e-4 ? -(f * wf + l * wl) / w2 : f < 1 ? 0 : 9;
        if (t < 0) { if (d2 > need * need) continue; t = 0; }
        if (t > 2.8) continue;
        const lc = l + wl * t, fc = f + wf * t;
        if (Math.abs(lc) >= need || Math.abs(fc) > need + 0.3) continue;
        if (mates) { if (this.lead[i] !== uid[i] && f > 0.15 && Math.abs(l) < 0.45 && f < 1.1) cap = Math.min(cap, vj < 0.15 ? 0.2 : Math.max(0.5, vj * 0.95)); continue; }
        const near = t < 1.1 ? 1 : (2.8 - t) / 1.7;
        if (!still && vj > 0.25 && c > -0.5 && c < 0.6) {
          // crossing paths: one of the two gives way, both a little when it is too close
          if (!ghost && uid[i] > uid[j] && f > 0.2) cap = Math.min(cap, v * clamp(t / 1.6, 0.05, 0.9));
          if (t > 0.7) continue;
        }
        const moving = vj > 0.25 && !still;
        const right = moving && c < -0.5 ? lc < 0.24 : lc < 0; // head-on: pass on the right unless it is clearly free on the left
        const want = right ? lc + need : need - lc;
        if (right) sR = Math.max(sR, want * near); else sL = Math.max(sL, want * near);
        if (moving && c > 0.6 && f > 0.3) {
          // someone slower ahead: pass when there is room, else fall in behind
          if ((right ? roomR : roomL) < want && (right ? roomL : roomR) < need * 2 - want) cap = Math.min(cap, Math.max(0.15, vj * (f < 1 ? 0.85 : 1)));
          else if (vj < passV) { passV = vj; passF = f; passL = l; }
        } else if (!ghost && f < 0.75 && f > 0 && Math.abs(l) < 0.42) cap = Math.min(cap, 0.3);
      }
    }
    for (const p of this.bodies) {
      const dx = p.x - X, dy = p.y - Y, d2 = dx * dx + dy * dy;
      if (d2 > 90 || (p.z !== undefined && p.z > this.gy[i] + 2.6)) continue;
      const f = dx * hx + dy * hy, l = dx * rx + dy * ry, wf = p.vx * hx + p.vy * hy - vi, wl = p.vx * rx + p.vy * ry, need = 0.55 + p.radius, w2 = wf * wf + wl * wl;
      if (d2 < need * need * 0.6) { const d = Math.sqrt(d2) || 0.01, push = need * 0.8 - d; this.sqx -= (dx / d) * push; this.sqy -= (dy / d) * push; }
      if (f < -0.3) continue;
      const t = clamp(w2 > 1e-4 ? -(f * wf + l * wl) / w2 : f < 1.2 ? 0 : 9, 0, 9);
      if (t > 3.2) continue;
      const lc = l + wl * t, fc = f + wf * t;
      if (Math.abs(lc) >= need || Math.abs(fc) > need + 0.4) continue;
      const right = lc < 0.15, want = right ? lc + need : need - lc, near = t < 1.6 ? 1 : (3.2 - t) / 1.6;
      if (right) sR = Math.max(sR, want * near); else sL = Math.max(sL, want * near);
      if (f < 0.9 && f > 0 && Math.abs(l) < need) cap = Math.min(cap, 0.25);
    }
    const car = this.vehicles(i, v, crossingRoad, dt);
    if (car < cap) cap = car;
    let shift = 0;
    if (passV < 99) {
      // overtaking takes some seconds: only into a gap nobody else is in or comes into meanwhile
      const T = Math.min(3, (passF + 0.8) / Math.max(0.2, v - passV)), at = sR > sL ? sR : -sL;
      for (let k = 0; k < nA; k += 3) {
        const f = A[k], l = A[k + 1], f1 = f + (A[k + 2] - v) * T;
        if (Math.abs(l - passL) < 0.05 && Math.abs(f - passF) < 0.05) continue;
        if (Math.abs(l - at) < 0.6 && Math.min(f, f1) < 0.9 && Math.max(f, f1) > -0.6) { cap = Math.min(cap, Math.max(0.15, passV * (passF < 1.1 ? 0.85 : 1))); if (passF > 0.9) sR = sL = 0; break; }
      }
    }
    if (sR > 0 && sL > 0) {
      // squeezed from both sides: the freer side, slowly
      shift = sR <= sL && roomR > 0.2 ? Math.min(sR, 0.3) : -Math.min(sL, 0.3);
      cap = Math.min(cap, Math.max(0.35, v * 0.55));
    } else if (sR > 0) shift = roomR >= sR * 0.6 ? sR : roomL > 0.9 ? -Math.min(roomL, 0.95) : sR;
    else if (sL > 0) shift = roomL >= sL * 0.6 ? -sL : roomR > 0.9 ? Math.min(roomR, 0.95) : -sL;
    if (Math.abs(shift) < 0.03) shift = 0;
    if (this.round !== 0) shift = this.round;
    this.shift = shift; this.cap_ = cap;
    void dt;
  }

  /** eases overlapping bodies apart (never into a wall) */
  private press(i: number, dt: number) {
    dt = Math.min(dt, 0.05); // (the first decision near the camera comes long after the last one)
    const m = hypot(this.sqx, this.sqy);
    if (m < 0.01) return;
    const k = Math.min(1, (0.7 * dt) / m, 6 * dt), x = this.px[i] + this.sqx * k, y = this.py[i] + this.sqy * k;
    if (this.blocked(x, y) && !this.blocked(this.px[i], this.py[i])) return;
    this.step(i, this.sqx * k, this.sqy * k);
    this.px[i] += this.mvx; this.py[i] += this.mvy;
  }

  /** stops the coming step at a wall and turns along it */
  private wall(i: number, every: number, tx: number, ty: number) {
    if (!this.o.mask || this.spd[i] <= 0 || this.stuck[i] > 4) return; // wedged: squeeze past rather than stand there
    const d = Math.max(0.12, this.spd[i] * (every / 45)), x = this.px[i], y = this.py[i], h = this.h[i];
    if (!this.blocked(x + Math.sin(h) * d, y + Math.cos(h) * d) || this.blocked(x, y)) return;
    // the free direction nearest to where we want to go
    const want = this.detT[i] > 0 ? this.detA[i] : Math.atan2(tx - x, ty - y), q = Math.max(0.5, d);
    for (let k = 1; k <= 7; k++) for (let sg = -1; sg <= 1; sg += 2) {
      const a = want + sg * k * 0.3;
      if (this.blocked(x + Math.sin(a) * q, y + Math.cos(a) * q) || this.blocked(x + Math.sin(a) * 0.25, y + Math.cos(a) * 0.25)) continue;
      const err = wrap(a - h);
      this.turn[i] = clamp(err * 6, -5, 5); this.spd[i] = 0; this.detA[i] = wrap(a); this.detT[i] = 0.9; // turn first, then go
      return;
    }
    this.spd[i] = 0;
  }

  // ------------------------------------------------------------------------------------------------ the player

  private reactions(i: number, dt: number, every: number) {
    let gz = 0, best = 81;
    const m = this.mode[i], X = this.px[i], Y = this.py[i];
    for (const p of this.bodies) {
      const dx = p.x - X, dy = p.y - Y, d2 = dx * dx + dy * dy;
      if (d2 > 900 || (p.z !== undefined && Math.abs(p.z - this.gy[i]) > 3.5)) continue;
      const v = hypot(p.vx, p.vy);
      if (v > 4.2 && (m === MODE.route || m === MODE.local || (m === MODE.act && !this.sitting(i)))) {
        // something fast: is it coming at us?
        const t = -(dx * p.vx + dy * p.vy) / (v * v);
        if (t > 0 && t < 1.15) {
          const cx = dx + p.vx * t, cy = dy + p.vy * t, side = cx * p.vy - cy * p.vx > 0 ? 1 : -1; // which side of its line we stand on
          if (hypot(cx, cy) < p.radius + 0.75) { this.dodge(i, p, v, side); return; }
        }
      }
      if (d2 > best || m === MODE.settle) continue;
      const a = wrap(Math.atan2(dx, dy) - this.h[i]);
      if (Math.abs(a) > 1.9) continue;
      best = d2;
      if (!(this.flags[i] & GLANCE)) continue;
      gz = clamp(a, -1.15, 1.15) * (d2 < 36 ? 1 : (81 - d2) / 45);
      if (!(this.flags[i] & WAVED) && d2 < 42 && d2 > 4 && v < 3.2 && Math.abs(a) < 0.9) {
        this.flags[i] |= WAVED;
        const solo = this.gsize[i] < 2, chance = hash01(this.look[i] ^ (this.uid[i] * 31));
        if (!this.can[ACT.wave]) continue;
        if (chance < 0.1 && solo && m === MODE.route && this.role[i] !== ROLE.jogger && !(this.flags[i] & (LATE | UMB)) && this.canStop(i)) {
          this.pause(i, ACT.wave, 2.3, Math.atan2(dx, dy), 0); this.count.waves++;
        } else if (chance < 0.16 && m === MODE.act && this.act[i] === ACT.stand) { this.set(i, ACT.wave); this.faceH[i] = Math.atan2(dx, dy); this.phase[i] = 2.3; this.count.waves++; }
      }
    }
    if (best === 81 && this.flags[i] & WAVED && this.rnd() < dt * 0.02) this.flags[i] &= ~WAVED;
    if (gz === 0) {
      const f = this.slotFor(this.friend[i]);
      if (f >= 0 || this.gsize[i] > 1) {
        const o = f >= 0 ? f : this.slotFor(this.lead[i]);
        // now and then a look at the one beside
        if (o >= 0 && o !== i && hash01((this.uid[i] * 17 + Math.floor(this.now / 2.6)) | 0) < 0.45) gz = clamp(wrap(Math.atan2(this.px[o] - X, this.py[o] - Y) - this.h[i]), -1, 1);
      }
    }
    if (this.act[i] === ACT.lie || this.act[i] === ACT.phone) gz = 0;
    this.gaze[i] += (gz - this.gaze[i]) * Math.min(1, dt * 4.5);
    void every;
  }

  private sitting(i: number) { const a = this.act[i]; return SEATED(a) || a === ACT.sitGround || a === ACT.lie; }

  private dodge(i: number, p: Body, v: number, side: number) {
    // away from its line, across it only when a wall is in the way
    const nx = (p.vy / v) * -side, ny = (-p.vx / v) * -side;
    let a = Math.atan2(nx, ny);
    const free = (q: number) => !this.blocked(this.px[i] + Math.sin(q) * 0.6, this.py[i] + Math.cos(q) * 0.6) && !this.blocked(this.px[i] + Math.sin(q) * 1.3, this.py[i] + Math.cos(q) * 1.3);
    if (!free(a)) {
      const along = Math.atan2(p.vx, p.vy);
      a = free(a + 0.7) ? a + 0.7 : free(a - 0.7) ? a - 0.7 : free(a + Math.PI) ? a + Math.PI : along;
    }
    if (this.spot[i] >= 0) this.leaveSpot(i, false);
    this.mode[i] = MODE.dodge; this.phase[i] = 0.62; this.faceH[i] = wrap(a); this.ax[i] = p.x; this.ay[i] = p.y;
    this.h[i] = wrap(this.h[i] + clamp(wrap(a - this.h[i]), -0.9, 0.9));
    this.turn[i] = 0; this.spd[i] = Math.max(this.spd[i], 1.6); this.seatH[i] = 0; this.friend[i] = 0;
    this.count.dodges++;
  }

  // ------------------------------------------------------------------------------------------------ side events

  /** on an ordinary stretch with room to stand aside? */
  private canStop(i: number): boolean {
    const code = this.route[i * R + this.rPos[i]], e = code >> 1, k = this.graph.kind[e];
    return this.rPos[i] < this.rLen[i] && k !== KIND.crosswalk && k !== KIND.steps && this.s[i] > 2.5 && this.graph.len[e] - this.s[i] > 4 && this.graph.width[e] > 1.9;
  }
  /** stop on the way: `ahead` m further at the right edge, then `a` for `T` seconds facing `face` */
  private pause(i: number, a: number, T: number, face: number, ahead: number) {
    this.seatA[i] = this.as[a]; this.doT[i] = T; this.faceH[i] = wrap(face); this.after[i] = AFTER.side;
    if (ahead <= 0) { this.mode[i] = MODE.act; this.act[i] = this.standCode(i); this.since[i] = 0; return; }
    const g = this.graph, code = this.route[i * R + this.rPos[i]], s = this.s[i] + ahead;
    g.corridor(code, s);
    const l = g.hi;
    g.at(code, s);
    this.goLocal(i, g.x + g.ty * l, g.y - g.tx * l);
  }
  private goLocal(i: number, x: number, y: number) { this.mode[i] = MODE.local; this.wn[i] = 1; this.wi[i] = 0; this.wx[i * 8] = x; this.wx[i * 8 + 1] = y; this.stuck[i] = 0; }

  private sideEvent(i: number, code: number, left: number) {
    this.evT[i] = 14 + 50 * this.rnd();
    const r = this.role[i];
    if (this.gsize[i] > 1 || r === ROLE.jogger || this.flags[i] & (LATE | UMB) || left < 5 || !this.canStop(i)) return;
    const g = this.graph;
    g.at(code, this.s[i]);
    const along = Math.atan2(g.tx, g.ty);
    if (r === ROLE.dog) { this.evT[i] *= 0.5; this.pause(i, ACT.dogwalk, 2.5 + 5 * this.rnd(), along + 0.7, 1.6); return; }
    if (this.env.rain > 0.05 || airTemp(this.env) < -8) return;
    if (this.rnd() < 0.33) this.pause(i, ACT.phone, 6 + 20 * this.rnd(), along - 0.5 - this.rnd(), 1.8);
    else if (r === ROLE.visitor && this.rnd() < 0.5) this.pause(i, ACT.photo, 5 + 6 * this.rnd(), along - 1.5 + this.rnd(), 1.6);
  }

  /** two people who know each other stop for a chat */
  private meet() {
    const { px, py, n } = this;
    if (n < 2 || this.env.rain > 0.1 || this.env.storm) return;
    for (let k = 0; k < 6; k++) {
      const i = (this.rnd() * n) | 0;
      if (!this.social(i)) continue;
      for (let j = 0; j < n; j++) {
        if (j === i || !this.social(j)) continue;
        const d = hypot(px[j] - px[i], py[j] - py[i]);
        if (d > 9 || d < 3) continue;
        const ci = this.route[i * R + this.rPos[i]], cj = this.route[j * R + this.rPos[j]];
        if (ci !== (cj ^ 1) || this.rnd() < 0.4) continue;
        const g = this.graph, L = g.len[ci >> 1], sm = (this.s[i] + L - this.s[j]) / 2;
        if (L - this.s[j] < this.s[i] || sm < 3 || L - sm < 3) continue;
        this.chatAt(i, j, ci, sm);
        return;
      }
    }
  }
  private social(i: number) {
    const r = this.role[i];
    return this.mode[i] === MODE.route && this.gsize[i] < 2 && (r === ROLE.student || r === ROLE.staff) && !(this.flags[i] & (LATE | UMB)) && this.spd[i] > 0.6 && this.canStop(i);
  }
  private chatAt(i: number, j: number, code: number, s: number) {
    const g = this.graph, T = 12 + 45 * this.rnd();
    g.corridor(code, s);
    if (g.hi - g.lo < 1.7) return;
    const l = g.hi - 0.1;
    g.at(code, s);
    const cx = g.x + g.ty * l, cy = g.y - g.tx * l, a = Math.atan2(g.tx, g.ty), D = 0.52;
    const one = (k: number, dir: number, off: number) => {
      const x = cx - Math.sin(dir) * D, y = cy - Math.cos(dir) * D;
      this.seatA[k] = ACT.talk; this.doT[k] = T + off; this.faceH[k] = wrap(Math.atan2(cx - x, cy - y)); this.after[k] = AFTER.side;
      this.goLocal(k, x, y); this.friend[k] = this.uid[k === i ? j : i];
    };
    one(i, a, 0); one(j, a + Math.PI, 0.7);
    this.count.meets++;
  }

  // ------------------------------------------------------------------------------------------------ off the graph

  private local(i: number, dt: number, every: number) {
    const b = i * 8, k = this.wi[i], last = k >= this.wn[i] - 1, tx = this.wx[b + k * 2], ty = this.wx[b + k * 2 + 1];
    const dx = tx - this.px[i], dy = ty - this.py[i], d = hypot(dx, dy), gone = this.after[i] === AFTER.gone;
    let v = Math.min(this.pace(i), this.role[i] === ROLE.jogger ? 2.4 : 1.7);
    const stopAt = last && this.after[i] !== AFTER.route && !gone;
    if (stopAt) v = Math.min(v, 0.28 + Math.sqrt(1.6 * d));
    if (d < (stopAt ? 0.14 : this.flags[i] & BOARD ? 0.22 : 0.5) || (stopAt && d < 0.3 && this.stuck[i] > 3)) {
      if (!last) { this.wi[i]++; return; }
      this.arrive(i);
      return;
    }
    let ax = tx, ay = ty, cap = 99;
    if (every === 12) this.round = 0;
    else {
      this.dirX = dx / (d || 1); this.dirY = dy / (d || 1);
      this.avoid(i, dt, v, 1.2, 1.2);
      const inDoor = gone && last;
      if (this.shift !== 0 && d > 0.7 && !inDoor) { const hx = dx / d, hy = dy / d, q = Math.min(d, 1.6); ax = this.px[i] + hx * q + hy * this.shift; ay = this.py[i] + hy * q - hx * this.shift; }
      cap = inDoor ? Math.max(0.6, this.cap_) : this.cap_;
      if (stopAt && d < 0.6) cap = 99;
    }
    if (this.round !== 0 && this.roundT < 0.6) { ax = this.px[i] + this.dirY * this.round + this.dirX * 0.15; ay = this.py[i] - this.dirX * this.round + this.dirY * 0.15; }
    this.steer(i, ax, ay, Math.min(v, cap), dt);
    if (every < 12) {
      if (!(gone && last) && !(this.after[i] === AFTER.seat && last) && this.after[i] !== AFTER.route) this.wall(i, every, tx, ty);
      this.press(i, dt);
    }
    if (this.spd[i] > 0.25) { if (this.since[i] > 0.25 || this.spd[i] > 0.9) this.walkAct(i); } else if (this.spd[i] < 0.05 && this.since[i] > 0.35) this.standAct(i);
    this.stuck[i] += dt * (this.spd[i] < 0.2 ? 1 : 0.04);
    if (this.flags[i] & BOARD && k === 0) this.giveUp(i, dt);
    if (this.stuck[i] > 3 && this.ghost[i] <= 0) this.ghost[i] = 2.5;
    if (this.ghost[i] > 0) this.ghost[i] -= dt;
    if (this.stuck[i] > 9 && this.after[i] === AFTER.seat && this.spot[i] >= 0) { this.stuck[i] = 0; this.leaveSpot(i, true); }
  }

  private arrive(i: number) {
    const a = this.after[i];
    if (a === AFTER.gone) { this.after[i] = 255; return; }
    if (a === AFTER.route) {
      this.mode[i] = MODE.route; this.after[i] = AFTER.stand; this.stuck[i] = 0;
      if (this.rPos[i] < this.rLen[i]) this.join(i);
      return;
    }
    this.spd[i] = 0; this.turn[i] = 0;
    this.mode[i] = a === AFTER.seat ? MODE.turn : MODE.act;
    if (a === AFTER.seat) this.stuck[i] = 0;
    else this.standAct(i);
  }

  /** aligns the arc length and lateral offset with where we stand */
  private join(i: number) {
    const code = this.route[i * R + this.rPos[i]], g = this.graph;
    let s = clamp(this.s[i], 0, g.len[code >> 1]);
    for (let k = 0; k < 3; k++) { g.at(code, s); s = clamp(s + (this.px[i] - g.x) * g.tx + (this.py[i] - g.y) * g.ty, 0, g.len[code >> 1]); }
    this.rem[i] -= s - this.s[i]; this.s[i] = s;
    g.at(code, s);
    this.latT[i] = (this.px[i] - g.x) * g.ty - (this.py[i] - g.y) * g.tx;
  }

  /**
   * On a seat the clip carries the body from standing (SIT_FRONT ahead of the origin) onto it, so the origin goes under the
   * seat at once; only from beside a chair does it glide the rest of the way.
   */
  private sitDown(i: number) {
    const off = this.seatZ[i] > 0 ? SIT_FRONT : 0;
    this.mode[i] = MODE.settle; this.phase[i] = 0; this.h[i] = this.faceH[i];
    this.ax[i] = this.px[i] -= Math.sin(this.faceH[i]) * off; this.ay[i] = this.py[i] -= Math.cos(this.faceH[i]) * off;
    this.set(i, this.seatA[i]); this.spd[i] = 0; this.turn[i] = 0; this.vy[i] = 0;
    this.gy[i] = this.ground(i, this.sx[i], this.sy[i], this.gy[i]); this.seatH[i] = this.seatZ[i];
  }

  private slide(i: number, dt: number) {
    const down = this.mode[i] === MODE.settle, seat = this.seatZ[i] > 0, off = seat ? SIT_FRONT : 0;
    const p = (this.phase[i] = Math.min(1, this.phase[i] + dt / (seat ? SIT_TIME : GROUND_TIME))), q = clamp(down ? p * 1.6 : p * 1.6 - 0.6, 0, 1), k = q * q * (3 - 2 * q);
    const ox = this.fx[i] - Math.sin(this.faceH[i]) * off, oy = this.fy[i] - Math.cos(this.faceH[i]) * off;
    const ex = down ? this.sx[i] : ox, ey = down ? this.sy[i] : oy;
    this.px[i] = this.ax[i] + (ex - this.ax[i]) * k; this.py[i] = this.ay[i] + (ey - this.ay[i]) * k;
    if (p < 1) return;
    if (down) { this.mode[i] = MODE.act; this.px[i] = this.sx[i]; this.py[i] = this.sy[i]; }
    else { this.mode[i] = MODE.local; this.stuck[i] = 0; this.seatH[i] = 0; this.px[i] = this.fx[i]; this.py[i] = this.fy[i]; }
  }

  private doing(i: number, dt: number) {
    const side = this.after[i] === AFTER.side, a = this.act[i], T = this.task[i];
    this.spd[i] = 0;
    this.doT[i] -= dt;
    const err = wrap(this.faceH[i] - this.h[i]);
    if (Math.abs(err) > 0.03 && !this.sitting(i)) this.rotate(i, err, dt, 2.6); else this.turn[i] = 0;
    if (side) {
      if (Math.abs(err) < 0.5 && a !== this.seatA[i] && this.seatA[i] !== ACT.talk) this.set(i, this.seatA[i]);
      if (this.seatA[i] === ACT.talk) this.chat(i, dt);
      if (this.doT[i] <= 0) {
        this.friend[i] = 0; this.after[i] = AFTER.stand; this.mode[i] = MODE.route; this.stuck[i] = 0; this.evT[i] = 20 + 40 * this.rnd();
        if (this.rPos[i] < this.rLen[i]) this.join(i); else this.flags[i] |= NEEDS;
      }
      return;
    }
    if (a === ACT.wave && (this.phase[i] -= dt) <= 0) { this.standAct(i); }
    // weather turns: pack up
    if (this.doT[i] > 8 && this.sitting(i) && this.env.rain + this.env.snow > 0.08) this.doT[i] = 1 + 7 * this.rnd();
    if (T === WANT.stand && !this.friend[i] && a === ACT.stand && this.since[i] > 2.5) this.set(i, ACT.phone);
    if (T === WANT.bus && !this.sitting(i)) {
      if (a !== ACT.wave && a !== ACT.phone && this.since[i] > 6 && !(this.flags[i] & UMB) && hash01(this.look[i] ^ 0x99) < 0.45) this.set(i, ACT.phone);
    } else if (T === WANT.photo && a === this.as[ACT.photo] && this.since[i] > 7) this.standAct(i);
    else if (T === WANT.photo && a === ACT.stand && this.since[i] > 4) this.set(i, ACT.photo);
    if (this.since[i] > 20 && this.onFoot(this.spot[i])) { // the others have left the lawn: no reason to stand there alone
      const f = this.slotFor(this.friend[i]);
      if (f < 0 || this.mode[f] !== MODE.act || this.spot[f] !== this.spot[i]) {
        let j = 0;
        while (j < this.n && (j === i || this.spot[j] !== this.spot[i] || this.mode[j] !== MODE.act)) j++;
        if (j < this.n) this.friend[i] = this.uid[j]; else this.doT[i] = Math.min(this.doT[i], 3);
      }
    }
    if (T === WANT.bus) { this.boarding(i, dt); if (this.mode[i] !== MODE.act) return; }
    if (this.friend[i] && T !== WANT.court && !this.sitting(i) && T !== WANT.bus && !(T === WANT.lawn && this.spStyle[this.spot[i]] === 2)) this.chat(i, dt);
    if (this.doT[i] <= 0) {
      if (this.flags[i] & NEEDS) return;
      if (this.doT[i] < -900) { this.doT[i] = 0; this.getUp(i); return; } // the plan is in
      this.flags[i] |= NEEDS;
    }
  }

  /** a lawn where people stand together, as there is no clip for sitting on the grass */
  private onFoot(p: number) { return p >= 0 && !this.can[ACT.sitGround] && this.spKind[p] === SPOT.lawn && this.spStyle[p] !== 2; }

  /** talking and listening in turn */
  private chat(i: number, dt: number) {
    const f = this.slotFor(this.friend[i]);
    if (f >= 0 && this.mode[f] === MODE.act) {
      if (this.act[i] !== ACT.talk && this.act[i] !== ACT.stand && this.act[i] !== ACT.umbrella) this.standAct(i);
      if (this.since[i] > 2 && this.rnd() < dt * 0.35) this.set(i, this.act[i] === ACT.talk ? this.standCode(i) : this.flags[i] & UMB ? ACT.umbrella : ACT.talk);
    } else if (this.act[i] === ACT.talk) this.standAct(i);
  }

  /** a bus with open doors at the stop: on at the front, one after the other */
  private boarding(i: number, dt: number) {
    if (!this.o.carsNear || (this.gateT[i] -= dt) > 0 || this.flags[i] & BOARD) return;
    this.gateT[i] = 0.3 + 0.3 * this.rnd();
    const b = this.openBus(this.spX[this.spot[i]], this.spY[this.spot[i]], 14);
    if (!b) return;
    this.doorway(b, 0, 0.75);
    const d = hypot(this.qx - this.px[i], this.qy - this.py[i]), there = this.now + d / 1.25 + (this.sitting(i) ? 1.3 : 0);
    if (d > 14 || there < b.free![0]) return; // somebody else is at the door by then: a moment later
    b.free![0] = there + 1.5;
    const seated = this.sitting(i);
    if (seated) { this.ax[i] = this.px[i]; this.ay[i] = this.py[i]; this.phase[i] = 0; }
    this.line[i] = this.spot[i];
    this.leaveSpot(i, false); // (it writes a way home: ours comes after)
    const w = i * 8;
    const by = this.pastPlayer(b);
    this.doorway(b, 0, 0.9);
    this.wx[w] = this.qx + b.hx * by; this.wx[w + 1] = this.qy + b.hy * by;
    this.doorway(b, 0, -0.7);
    this.wx[w + 2] = this.qx + b.hx * by * 0.3; this.wx[w + 3] = this.qy + b.hy * by * 0.3;
    this.wn[i] = 2; this.wi[i] = 0; this.after[i] = AFTER.gone; this.stuck[i] = 0;
    if (seated) { this.mode[i] = MODE.rise; this.standAct(i); } else { this.mode[i] = MODE.local; this.seatZ[i] = 0; }
    this.flags[i] |= BOARD; this.count.boarded++;
  }

  /** on the way to the door, and it shuts or somebody stays in the way: back to the walk */
  private giveUp(i: number, dt: number) {
    if ((this.gateT[i] -= dt) > 0) return;
    this.gateT[i] = 0.3;
    if (this.stuck[i] < 6 && this.openBus(this.px[i], this.py[i], 14)) return;
    this.flags[i] &= ~BOARD; this.count.boarded--;
    this.homeward(i, this.line[i]);
  }
  /** a player stands before the front door: metres along the bus to go past on the side with more room (0: nobody there) */
  private pastPlayer(b: BodyBox): number {
    this.doorway(b, 0, 0.6);
    for (const q of this.bodies) {
      const dx = q.x - this.qx, dy = q.y - this.qy, along = dx * b.hx + dy * b.hy;
      if (hypot(dx, dy) < 0.9) return along > 0 ? along - 0.75 : along + 0.75;
    }
    return 0;
  }

  /** the nearest bus that stands with its doors open within r of (x, y) */
  private openBus(x: number, y: number, r: number): BodyBox | null {
    const n = this.o.carsNear!(x, y, r, this.carBuf);
    let best: BodyBox | null = null, bd = 1e9;
    for (let k = 0; k < n; k++) {
      const c = this.carBuf[k], b = c.box;
      if (!c.open || !b?.doors || hypot(c.vx, c.vy) > 0.2) continue;
      const d = hypot(c.x - x, c.y - y);
      if (d < bd) { bd = d; best = b; }
    }
    return best;
  }

  /** the point `out` m outside (negative: inside) a bus's door k -> qx, qy */
  private doorway(b: BodyBox, k: 0 | 1, out: number) {
    const a = b.doors![k], r = b.hw + out;
    this.qx = b.x + b.hx * a + b.hy * r; this.qy = b.y + b.hy * a - b.hx * r;
  }

  // ------------------------------------------------------------------------------------------------ places

  /** where seat k of a spot is -> qx, qy, qh, qa (activity), qz (seat height) */
  private seatPose(p: number, k: number, look: number) {
    const K = this.spKind[p], h = this.spH[p], fx = Math.sin(h), fy = Math.cos(h), rx = fy, ry = -fx, n = this.spCap[p];
    let x = this.spX[p], y = this.spY[p], a: number = ACT.stand, face = h, z = 0;
    const seat = this.spots[p].z;
    if (K === SPOT.bench) {
      const o = (k - (n - 1) / 2) * 0.62;
      x += rx * o; y += ry * o; z = seat ?? 0.45;
      a = ACT.sit;
    } else if (K === SPOT.cafe) {
      z = seat ?? 0.45; a = ACT.eat;
      if (n > 1) { const q = h + (k * TAU) / n; x += Math.sin(q) * 0.75; y += Math.cos(q) * 0.75; face = q + Math.PI; }
    } else if (K === SPOT.busstop && seat !== undefined && seat > 0.2) {
      z = seat; a = ACT.sit;
    } else if (K === SPOT.busstop) {
      // a loose line back along the kerb from where the front door will be (npc_spots.py), a little uneven, looking up the street or across
      const o = -0.85 * k + (hash01(p * 57 + k) - 0.5) * 0.3, back = hash01(p * 91 + k) * 0.35;
      x += rx * o - fx * back; y += ry * o - fy * back; face = h + (hash01(look ^ k) - 0.65) * 1.1;
    } else if (K === SPOT.stand && this.spLm[p] >= 0) { // a view worth a picture
      const o = (((k + 1) >> 1) * (k & 1 ? 1 : -1)) * 0.95, l = this.o.landmarks![this.spLm[p]];
      x += rx * o; y += ry * o; a = ACT.photo; face = Math.atan2(l.x - x, l.y - y);
    } else if (K === SPOT.stand) { // a few friends in a circle
      const q = h + (k * TAU) / Math.min(n, 4), r = 0.56 + 0.06 * Math.min(n, 4);
      x += Math.sin(q) * r; y += Math.cos(q) * r; face = q + Math.PI + (hash01(p + k * 5) - 0.5) * 0.5;
    } else if (K === SPOT.court || (K === SPOT.lawn && this.spStyle[p] === 2)) {
      const m = K === SPOT.lawn ? this.spMate[p] : -1;
      if (m >= 0) {
        if (k & 1) { x = this.spX[m]; y = this.spY[m]; }
        const o = k & 1 ? p : m;
        face = Math.atan2(this.spX[o] - x, this.spY[o] - y);
      } else { const o = k & 1 ? 1 : -1; x += fx * o * 4.6; y += fy * o * 4.6; face = o > 0 ? h + Math.PI : h; }
    } else if (K === SPOT.lawn) {
      if (this.spStyle[p] === 1) { // a circle of friends
        const m = Math.min(5, n), q = h + (k * TAU) / m, r = 0.55 + m * 0.12;
        x += Math.sin(q) * r; y += Math.cos(q) * r; face = q + Math.PI + (hash01(p + k * 5) - 0.5) * 0.4;
      } else {
        const q = h + k * (n > 3 ? 2.4 : TAU / 3), r = n > 3 ? 2.1 * Math.sqrt(k + 0.2) : 1.05;
        x += Math.sin(q) * r; y += Math.cos(q) * r; face = h + (hash01(p * 13 + k) - 0.5) * 1.6;
      }
      a = this.as[ACT.sitGround];
    }
    this.qx = x; this.qy = y; this.qh = wrap(face); this.qa = a; this.qz = z;
  }

  /** is there a way on foot from the spot's node? finds and remembers it */
  private reachable(p: number): boolean {
    if (this.spPath[p]) return this.spPath[p] !== 3;
    const m = this.o.mask, node = this.spNode[p], nx = this.graph.nx[node], ny = this.graph.ny[node], K = this.spKind[p];
    this.spPath[p] = 1;
    if (!m || K === SPOT.edge) return true;
    const x = this.spX[p], y = this.spY[p], near = K === SPOT.door ? 0.9 : K === SPOT.bench || K === SPOT.cafe || K === SPOT.busstop ? 1.15 : 0.3;
    if (m.clear(nx, ny, x, y, 0.3, near)) return true;
    for (let r = 1.5; r <= 4; r += 1.25) for (let k = 0; k < 10; k++) {
      const q = this.spH[p] + (((k + 1) >> 1) * (k & 1 ? 1 : -1) * TAU) / 10, vx = x + Math.sin(q) * r, vy = y + Math.cos(q) * r;
      if (m.clear(nx, ny, vx, vy, 0.3, 0) && m.clear(vx, vy, x, y, 0, near)) { this.spPath[p] = 2; this.spVX[p] = vx; this.spVY[p] = vy; return true; }
    }
    if (K === SPOT.door) return true; // the walk in the data leads here: trust it
    this.spPath[p] = 3; this.count.unreachable++;
    return false;
  }

  private freeSeat(p: number, look: number): number {
    const n = this.spKind[p] === SPOT.lawn && this.spStyle[p] === 2 ? 2 : this.spKind[p] === SPOT.lawn && this.spStyle[p] === 1 && this.spOcc[p] ? Math.min(5, this.spCap[p]) : this.spCap[p];
    const from = n > 2 ? ((hash01(look) * n) | 0) : 0;
    for (let q = 0; q < n; q++) {
      const k = (from + q) % n;
      if (this.spOcc[p] & (1 << k)) continue;
      this.seatPose(p, k, look);
      if (this.qz === 0 && this.blocked(this.qx, this.qy)) continue;
      return k;
    }
    return -1;
  }

  /** the pose for agent i at its reserved seat: seat, standing point in front of it, activity */
  private pose(i: number) {
    const p = this.spot[i], K = this.spKind[p], e = this.env;
    this.seatPose(p, this.seat[i], this.look[i]);
    let a = this.qa;
    if (K === SPOT.bench && this.task[i] === WANT.laptop) a = ACT.sitLaptop;
    if (K === SPOT.lawn && a === ACT.sitGround) {
      const u = hash01(this.look[i] ^ 0x1234);
      if (this.spStyle[p] === 0 && this.can[ACT.lie]) a = sunbathing(e) && u < 0.5 ? ACT.lie : ACT.sitGround;
    }
    if (a === ACT.stand) a = this.standCode(i);
    this.sx[i] = this.qx; this.sy[i] = this.qy; this.faceH[i] = this.qh; this.seatA[i] = this.as[a]; this.seatZ[i] = this.qz;
    // where to stand before sitting down: in front of a bench, behind a chair at a table
    let fx = this.qx, fy = this.qy;
    if (K === SPOT.bench || (K === SPOT.busstop && this.qz > 0)) { fx += Math.sin(this.qh) * SIT_FRONT; fy += Math.cos(this.qh) * SIT_FRONT; }
    else if (K === SPOT.cafe) {
      const q = this.qh + Math.PI + 0.65 * (hash01(p) < 0.5 ? 1 : -1); // behind the chair, a little to one side
      let ox = Math.sin(q) * 0.62, oy = Math.cos(q) * 0.62;
      if (this.blocked(fx + ox, fy + oy) && !this.blocked(fx - ox, fy - oy)) { ox = -ox; oy = -oy; }
      fx += ox; fy += oy;
    }
    this.fx[i] = fx; this.fy[i] = fy;
  }

  private outX = 0; private outY_ = 0;
  /** unit vector out of a door */
  private outward(p: number) {
    const n = this.spNode[p], dx = this.graph.nx[n] - this.spX[p], dy = this.graph.ny[n] - this.spY[p];
    let x = Math.sin(this.spH[p]), y = Math.cos(this.spH[p]);
    if (dx * x + dy * y < -0.3) { x = -x; y = -y; }
    this.outX = x; this.outY_ = y;
    // how far in the wall is: people start and end behind it
    if (!this.spIn[p]) {
      let d = 0.2;
      while (d < 5 && !this.blocked(this.spX[p] - x * d, this.spY[p] - y * d)) d += 0.2;
      this.spIn[p] = this.spKind[p] === SPOT.edge || d >= 5 ? 1.1 : d + 0.9;
    }
  }

  /** the end of the walk: from the graph to the goal */
  private approach(i: number, every: number) {
    const p = this.goal[i], K = this.spKind[p], b = i * 8, w = this.wx, seat = this.gSeat[i];
    this.goal[i] = this.goalNode[i] = this.gSeat[i] = -1; this.dest[i] = this.spNode[p]; this.rLen[i] = this.rPos[i] = 0; this.stuck[i] = 0; this.latT[i] = 0;
    let n = 0;
    const via = this.spPath[p] === 2, m = this.o.mask, node = this.spNode[p];
    // cut the corner at the node only when nothing stands there
    if (m && !m.clear(this.px[i], this.py[i], via ? this.spVX[p] : this.spX[p], via ? this.spVY[p] : this.spY[p], 0, via ? 0 : 1.2)) { w[b] = this.graph.nx[node]; w[b + 1] = this.graph.ny[node]; n = 1; }
    if (via) { w[b + n * 2] = this.spVX[p]; w[b + n * 2 + 1] = this.spVY[p]; n++; }
    this.mode[i] = MODE.local; this.wi[i] = 0;
    if (K === SPOT.door || K === SPOT.edge) {
      this.outward(p);
      const side = K === SPOT.door ? (hash01(this.look[i]) - 0.5) * 0.4 : 0;
      w[b + n * 2] = this.spX[p] + this.outX * 0.25 + this.outY_ * side; w[b + n * 2 + 1] = this.spY[p] + this.outY_ * 0.25 - this.outX * side; n++;
      w[b + n * 2] = this.spX[p] - this.outX * this.spIn[p]; w[b + n * 2 + 1] = this.spY[p] - this.outY_ * this.spIn[p]; n++;
      this.after[i] = AFTER.gone; this.wn[i] = n;
      return;
    }
    this.spot[i] = p; this.seat[i] = seat;
    this.pose(i);
    w[b + n * 2] = this.fx[i]; w[b + n * 2 + 1] = this.fy[i]; n++;
    this.wn[i] = n; this.after[i] = AFTER.seat;
    this.doT[i] = this.stay(this.task[i]);
    this.pairUp(i);
    void every;
  }

  private stay(t: number): number {
    const u = this.rnd();
    if (t === WANT.lawn && !this.can[ACT.sitGround]) return 200 + 600 * u;
    return t === WANT.bench ? 60 + 240 * u : t === WANT.laptop ? 240 + 900 * u : t === WANT.cafe ? 180 + 600 * u : t === WANT.lawn ? 240 + 900 * u
      : t === WANT.photo ? 14 + 30 * u : t === WANT.stand ? 40 + 150 * u : t === WANT.bus ? 300 + 500 * u : t === WANT.court ? 180 + 400 * u : 20;
  }

  /** friends at the same spot face each other's talk; two on a frisbee lawn or a court start to throw */
  private pairUp(i: number) {
    const p = this.spot[i], K = this.spKind[p], catching = K === SPOT.court || (K === SPOT.lawn && this.spStyle[p] === 2);
    for (let j = 0; j < this.n; j++) {
      if (j === i || (this.spot[j] !== p && (catching || !this.lead[i] || this.lead[j] !== this.lead[i] || this.spot[j] < 0))) continue;
      if (catching) {
        if ((this.seat[j] ^ 1) !== this.seat[i]) continue;
        this.friend[i] = this.uid[j]; this.friend[j] = this.uid[i];
        this.doT[i] = this.doT[j] = Math.max(60, this.doT[j], this.doT[i]);
        const B = this.ball;
        if (B.n < MAXBALL) { const k = B.n++; B.a[k] = this.uid[i]; B.b[k] = this.uid[j]; B.phase[k] = 0; B.t[k] = 1 + this.rnd(); }
        return;
      }
      if (K === SPOT.stand ? this.task[i] === WANT.stand : this.onFoot(p) ? this.spot[j] === p : this.lead[j] && this.lead[j] === this.lead[i]) { this.friend[i] = this.uid[j]; this.friend[j] = this.uid[i]; return; }
    }
  }

  private vacate(p: number, seat: number) {
    this.spOcc[p] &= ~(1 << seat);
    if (!this.spOcc[p] && this.spKind[p] === SPOT.lawn && this.spStyle[p] === 2) { this.spOcc[this.spMate[p]] &= ~FAREND; this.spStyle[p] = 0; }
  }
  private freeSpot(i: number) {
    const p = this.spot[i];
    if (p >= 0) this.vacate(p, this.seat[i]);
    this.spot[i] = -1;
  }
  private freeGoal(i: number) {
    const p = this.goal[i];
    if (p >= 0 && this.gSeat[i] >= 0) this.vacate(p, this.gSeat[i]);
    this.goal[i] = this.goalNode[i] = this.gSeat[i] = -1;
  }

  /** give the seat back; `replan` sends the agent back to its node with a new idea */
  private leaveSpot(i: number, replan: boolean) {
    const p = this.spot[i];
    this.freeSpot(i);
    this.friend[i] = 0;
    if (p >= 0 && (replan || this.rLen[i] === 0)) {
      this.rLen[i] = this.rPos[i] = 0; this.s[i] = 0; this.dest[i] = this.spNode[p];
      this.freeGoal(i); this.flags[i] |= NEEDS;
      this.homeward(i, p);
      if (replan) this.mode[i] = MODE.local;
    }
  }

  /** local waypoints from a spot back to its node */
  private homeward(i: number, p: number) {
    const b = i * 8, node = this.spNode[p];
    let n = 0;
    if (this.spPath[p] === 2) { this.wx[b] = this.spVX[p]; this.wx[b + 1] = this.spVY[p]; n = 1; }
    this.wx[b + n * 2] = this.graph.nx[node]; this.wx[b + n * 2 + 1] = this.graph.ny[node]; n++;
    this.wn[i] = n; this.wi[i] = 0; this.after[i] = AFTER.route; this.stuck[i] = 0;
  }

  /** the next plan is ready: off the seat and back to the walk */
  private getUp(i: number) {
    const p = this.spot[i];
    if (p < 0) { this.mode[i] = MODE.route; return; }
    if (this.sitting(i)) { // not while somebody stands right in front
      const x = this.fx[i], y = this.fy[i];
      for (let j = 0; j < this.n; j++) {
        const up = this.mode[j] === MODE.rise;
        if (j !== i && (up || !this.sitting(j)) && hypot((up ? this.fx[j] : this.px[j]) - x, (up ? this.fy[j] : this.py[j]) - y) < 0.5) { this.doT[i] = -1000; return; }
      }
    }
    this.homeward(i, p);
    this.ax[i] = this.px[i]; this.ay[i] = this.py[i]; this.phase[i] = 0;
    this.freeSpot(i); this.friend[i] = 0;
    if (this.sitting(i)) { this.mode[i] = MODE.rise; this.standAct(i); } else { this.mode[i] = MODE.local; this.seatZ[i] = 0; }
  }

  // ------------------------------------------------------------------------------------------------ plans

  private plans() {
    if (!this.n) return;
    let left = 1; // one route a frame
    for (let k = 0; k < this.n && left > 0; k++) {
      const i = (this.cursor = (this.cursor + 1) % this.n);
      if (this.flags[i] & NEEDS) { if (this.plan(i)) left--; }
    }
  }

  /** the node a new route starts from */
  private origin(i: number): number {
    if (this.rPos[i] < this.rLen[i]) return this.graph.end(this.route[i * R + this.rLen[i] - 1]);
    if (this.spot[i] >= 0) return this.spNode[this.spot[i]];
    return this.dest[i];
  }

  /** decides what comes next and how to get there; false when it cost nothing */
  private plan(i: number): boolean {
    const l = this.slotFor(this.lead[i]), g = this.graph;
    if (l >= 0 && l !== i) {
      // followers get their route from the leader; a lost one goes on alone
      if (this.flags[l] & NEEDS || this.goal[l] < 0) { if (this.mode[l] !== MODE.act || this.flags[l] & NEEDS) return false; }
      this.lead[i] = 0; this.gsize[i] = 1; this.slot[i] = 0;
    }
    const from = this.origin(i), resting = this.mode[i] === MODE.act && this.spot[i] >= 0;
    if (!(this.flags[i] & CUT) || this.goalNode[i] < 0) this.choose(i, from);
    const to = this.goalNode[i];
    // keep what is left of the present route in front
    const b = i * R, keep = this.rLen[i] - this.rPos[i];
    if (this.rPos[i] > 0) { this.route.copyWithin(b, b + this.rPos[i], b + this.rLen[i]); this.rPos[i] = 0; this.rLen[i] = keep; }
    if (to < 0) { this.flags[i] &= ~NEEDS; this.doT[i] = resting ? 20 : this.doT[i]; return true; }
    const last = keep ? this.route[b + keep - 1] : -1;
    const n = to === from ? 0 : g.route(from, to, this.look[i] & 0xffff, last < 0 ? -1 : last ^ 1, this.route, b + keep, R - keep, this.role[i] === ROLE.jogger);
    this.count.routes++;
    if (n === 0 && to !== from) { this.drop(i); return true; }
    const add = Math.abs(n);
    this.rLen[i] = keep + add;
    if (n < 0) this.flags[i] |= CUT; else this.flags[i] &= ~CUT;
    this.flags[i] &= ~(NEEDS | LATE);
    if (!keep) this.s[i] = 0;
    this.measure(i);
    this.dest[i] = to;
    if (this.can[ACT.jog] && lateness(this.env) && this.task[i] === WANT.door && this.role[i] === ROLE.student && this.gsize[i] < 2 && this.rnd() < 0.3) this.flags[i] |= LATE;
    if (resting) this.doT[i] = -1000;
    if (l === i) this.shareRoute(i, keep, add);
    if (this.rLen[i] === 0 && !resting && this.goal[i] >= 0) this.approach(i, 1); // already there
    return true;
  }
  private measure(i: number) {
    let r = -this.s[i];
    for (let k = this.rPos[i]; k < this.rLen[i]; k++) r += this.graph.len[this.route[i * R + k] >> 1];
    this.rem[i] = r;
  }

  /** the leader's friends come along: the same codes behind their own, their own seats at the goal */
  private shareRoute(i: number, keep: number, add: number) {
    const u = this.uid[i], p = this.goal[i];
    for (let j = 0; j < this.n; j++) {
      if (this.lead[j] !== u || j === i) continue;
      const b = j * R, kj = this.rLen[j] - this.rPos[j];
      if (this.origin(j) !== this.graph.start(this.route[i * R + keep]) && add) { this.lead[j] = 0; this.gsize[j] = 1; this.slot[j] = 0; this.flags[j] |= NEEDS; continue; }
      if (this.rPos[j] > 0) { this.route.copyWithin(b, b + this.rPos[j], b + this.rLen[j]); this.rPos[j] = 0; }
      const m = Math.min(add, R - kj);
      for (let k = 0; k < m; k++) this.route[b + kj + k] = this.route[i * R + keep + k];
      this.rLen[j] = kj + m;
      if (!kj) this.s[j] = 0;
      this.measure(j);
      this.task[j] = this.task[i]; this.dest[j] = this.dest[i]; this.goalNode[j] = this.goalNode[i];
      this.flags[j] = (this.flags[j] & ~(NEEDS | CUT)) | (this.flags[i] & CUT);
      if (p !== this.goal[j]) {
        this.freeGoal(j); this.goalNode[j] = this.goalNode[i];
        const K = p >= 0 ? this.spKind[p] : SPOT.door;
        if (p >= 0 && K !== SPOT.door && K !== SPOT.edge) {
          let q = p, k = -1; // beside the leader, or the next chair of the table
          do { k = this.freeSeat(q, this.look[j]); if (k < 0) q = this.spSib[q]; } while (k < 0 && q !== p);
          if (k >= 0 && this.reachable(q)) { this.gSeat[j] = k; this.spOcc[q] |= 1 << k; this.goal[j] = q; } else this.goalNode[j] = -1;
        } else this.goal[j] = p;
      }
      if (this.mode[j] === MODE.act && this.after[j] !== AFTER.side) this.doT[j] = -1000;
    }
  }

  /** picks the next thing to do -> task, goal, goalNode, a reserved seat */
  private choose(i: number, from: number) {
    const r = this.role[i], w = this.want, resting = this.spot[i] >= 0;
    let t: number = WANT.door;
    if (r === ROLE.jogger || r === ROLE.dog || this.loops[i] > 0) {
      // a loop: a few far corners, then home
      if (this.loops[i]-- > 0) {
        const g = this.graph;
        let best = -1, bv = -1;
        for (let k = 0; k < 10; k++) {
          const e = (this.rnd() * g.nEdges) | 0, n = g.ea[e], d = hypot(g.nx[n] - g.nx[from], g.ny[n] - g.ny[from]);
          if (g.comp[n] !== g.main || d < 90 || d > (r === ROLE.jogger ? 700 : 260)) continue;
          const v = this.rnd() + (g.kind[e] === KIND.path ? 0.5 : 0);
          if (v > bv) { bv = v; best = n; }
        }
        if (best >= 0) { this.freeGoal(i); this.goalNode[i] = best; this.task[i] = WANT.door; return; }
      }
      t = this.rnd() < 0.5 ? WANT.edge : WANT.door;
      this.loops[i] = 0;
    } else if (!resting && this.gsize[i] > 1) {
      const pair = this.gsize[i] === 2;
      let u = this.rnd() * (w[WANT.lawn] * 2.5 + w[WANT.cafe] * 1.2 + w[WANT.bench] + w[WANT.stand] * 2 + (pair ? w[WANT.court] * 1.5 : 0) + w[WANT.door] * 1.3);
      t = (u -= w[WANT.lawn] * 2.5) < 0 ? WANT.lawn : (u -= w[WANT.cafe] * 1.2) < 0 ? WANT.cafe : (u -= w[WANT.bench]) < 0 ? WANT.bench : (u -= w[WANT.stand] * 2) < 0 ? WANT.stand : pair && (u -= w[WANT.court] * 1.5) < 0 ? WANT.court : WANT.door;
    } else if (!resting || this.rnd() < 0.12) {
      let sum = 0;
      const visit = r === ROLE.visitor ? 4 : 1;
      for (let k = 0; k < WANTS; k++) if (k !== WANT.court) sum += w[k] * (k === WANT.photo ? visit : 1);
      let u = this.rnd() * sum;
      for (let k = 0; k < WANTS; k++) { if (k === WANT.court) continue; u -= w[k] * (k === WANT.photo ? visit : 1); if (u <= 0) { t = k; break; } }
    } else t = this.rnd() < 0.2 ? WANT.edge : this.rnd() < 0.12 ? WANT.bus : WANT.door;
    if (this.env.storm && t !== WANT.edge) t = WANT.door;
    if (t === WANT.lawn && !this.can[ACT.sitGround] && this.gsize[i] < 2) { this.stroll(i); this.choose(i, from); return; } // nobody stands on a lawn alone
    let p = this.pick(t, i, from);
    if (p < 0 && t !== WANT.door) p = this.pick((t = WANT.door), i, from);
    if (p < 0) p = this.pick((t = WANT.edge), i, from);
    this.freeGoal(i);
    this.task[i] = t;
    if (p < 0) return;
    const K = this.spKind[p];
    if (K !== SPOT.door && K !== SPOT.edge) {
      if (K === SPOT.lawn && !this.spOcc[p]) this.style(p, this.gsize[i]);
      const k = this.freeSeat(p, this.look[i]);
      if (k < 0) { this.vacate(p, 29); return; }
      this.gSeat[i] = k; this.spOcc[p] |= 1 << k;
    }
    this.goal[i] = p; this.goalNode[i] = this.spNode[p];
  }

  /** a walk for its own sake: a few corners nearby at an easy pace, then on */
  private stroll(i: number) {
    this.loops[i] = 1 + ((hash01(this.look[i] ^ 0x66) * 3) | 0);
    this.base[i] = 1 + 0.2 * hash01(this.look[i] ^ 0x33);
  }

  /** how the people on a lawn arrange themselves this time: 0 on their own, 1 in a circle, 2 frisbee */
  private style(p: number, group: number) {
    const slot = Math.floor(this.clock / 1200);
    this.spStyle[p] = group >= 2 || !this.can[ACT.sitGround] ? 1 : 0;
    const disc = this.disc && this.want[WANT.court] > 0.05 && (group === 2 ? this.rnd() < 0.6 : group === 0 && hash01((p * 71 + slot) | 0) < 0.22 * Math.min(1, this.want[WANT.court]));
    if (disc && this.partnerLawn(p) >= 0 && !this.spOcc[this.spMate[p]]) { this.spStyle[p] = 2; this.spOcc[this.spMate[p]] = FAREND; }
    else if (group === 0 && this.spCap[p] >= 3 && hash01((p * 37 + slot) | 0) < 0.45) this.spStyle[p] = 1;
  }
  /** the lawn spot 8 to 15 m away with nothing in between, no road either */
  private partnerLawn(p: number): number {
    if (this.spMate[p] !== -2) return this.spMate[p];
    const L = this.byKind[SPOT.lawn], x = this.spX[p], y = this.spY[p], m = this.o.mask;
    let best = -1, bd = 15;
    for (let k = 0; k < L.length; k++) {
      const q = L[k], d = hypot(this.spX[q] - x, this.spY[q] - y);
      if (q === p || d < 8 || d >= bd || this.spPath[q] === 3 || (m && !m.clear(x, y, this.spX[q], this.spY[q])) || this.crossesRoad(x, y, this.spX[q], this.spY[q])) continue;
      best = q; bd = d;
    }
    return (this.spMate[p] = best);
  }
  private crossesRoad(ax: number, ay: number, bx: number, by: number): boolean {
    for (const l of this.o.nav.lanes) for (let k = 1; k < l.path.length; k++) {
      const p = l.path[k - 1], q = l.path[k];
      if (Math.min(p[0], q[0]) > Math.max(ax, bx) || Math.max(p[0], q[0]) < Math.min(ax, bx) || Math.min(p[1], q[1]) > Math.max(ay, by) || Math.max(p[1], q[1]) < Math.min(ay, by)) continue;
      const side = (cx: number, cy: number, dx: number, dy: number, ex: number, ey: number) => (dx - cx) * (ey - cy) - (dy - cy) * (ex - cx) > 0;
      if (side(ax, ay, bx, by, p[0], p[1]) !== side(ax, ay, bx, by, q[0], q[1]) && side(p[0], p[1], q[0], q[1], ax, ay) !== side(p[0], p[1], q[0], q[1], bx, by)) return true;
    }
    return false;
  }

  /** a place of the wanted kind at a sensible distance, or -1 */
  private pick(t: number, i: number, from: number): number {
    const K = t === WANT.door ? SPOT.door : t === WANT.bench || t === WANT.laptop ? SPOT.bench : t === WANT.cafe ? SPOT.cafe : t === WANT.lawn ? SPOT.lawn : t === WANT.photo ? 8 : t === WANT.stand ? SPOT.stand : t === WANT.bus ? SPOT.busstop : t === WANT.court ? SPOT.court : SPOT.edge;
    const L = this.byKind[K], g = this.graph, x = g.nx[from], y = g.ny[from], need = Math.max(1, this.gsize[i]);
    if (!L.length) return -1;
    const lo = K === SPOT.door ? 60 : 15, wave = classWave(this.env);
    let best = -1, bv = 0;
    const tries = Math.min(L.length * 2, 26);
    for (let k = 0; k < tries; k++) {
      const p = L[(this.rnd() * L.length) | 0], d = hypot(this.spX[p] - x, this.spY[p] - y);
      if (p === this.spot[i] || d < lo || d > (K === SPOT.edge ? 1200 : 700)) continue;
      if (K !== SPOT.door && K !== SPOT.edge) {
        let used = this.spOcc[p], c = 0, free = 0;
        while (used) { used &= used - 1; c++; }
        if (c) free = this.spCap[p] - c; else { let q = p; do { if (!this.spOcc[q]) free += this.spCap[q]; q = this.spSib[q]; } while (q !== p); }
        if (free < need || (K === SPOT.court && need < 2)) continue;
        if (K === SPOT.lawn && this.spStyle[p] && c) continue;
      }
      if (!this.reachable(p)) continue;
      const v = (0.25 + this.rnd()) * this.spW[p] / (1 + d / (K === SPOT.door ? 260 + 80 * wave : 170));
      if (v > bv) { bv = v; best = p; }
    }
    return best;
  }
  /** attraction of doors (academic buildings, food); one weight per spot */
  setDoorWeights(f: (ref: string | undefined, index: number) => number) {
    for (let p = 0; p < this.nSpots; p++) if (this.spKind[p] === SPOT.door) this.spW[p] = f(this.spots[p].ref, p);
  }

  // ------------------------------------------------------------------------------------------------ playing catch

  private catchBalls(dt: number) {
    const B = this.ball;
    for (let k = 0; k < B.n; k++) {
      const a = this.slotFor(B.a[k]), b = this.slotFor(B.b[k]);
      if (a < 0 || b < 0 || this.friend[a] !== B.b[k] || this.friend[b] !== B.a[k]) {
        for (const q of [a, b]) if (q >= 0 && (this.act[q] === ACT.throw || this.act[q] === ACT.catch)) this.standAct(q);
        const n = --B.n;
        B.a[k] = B.a[n]; B.b[k] = B.b[n]; B.phase[k] = B.phase[n]; B.t[k] = B.t[n]; k--;
        continue;
      }
      const ready = this.mode[a] === MODE.act && this.mode[b] === MODE.act;
      B.t[k] -= dt;
      if (ready && B.phase[k] === 0 && B.t[k] <= 0) { B.phase[k] = 1; B.t[k] = THROW_RELEASE; this.set(a, ACT.throw); }
      else if (B.phase[k] === 1 && B.t[k] <= 0) {
        B.phase[k] = 2; B.t[k] = hypot(this.px[a] - this.px[b], this.py[a] - this.py[b]) / DISC_SPEED;
      } else if (B.phase[k] === 2) {
        if (B.t[k] <= CATCH_AT && this.act[b] !== ACT.catch) this.set(b, ACT.catch);
        if (B.t[k] <= 0) { const u = B.a[k]; B.a[k] = B.b[k]; B.b[k] = u; B.phase[k] = 3; B.t[k] = 0.75; this.standAct(a); }
      } else if (B.phase[k] === 3 && B.t[k] <= 0) { this.standAct(a); B.phase[k] = 0; B.t[k] = 0.7 + 2.4 * this.rnd(); }
    }
  }

  // ------------------------------------------------------------------------------------------------ population

  private track(dt: number, x: number, y: number) {
    const jump = Number.isNaN(this.camX) ? Infinity : hypot(x - this.camX, y - this.camY);
    this.camX = x; this.camY = y;
    this.flew = jump > 100;
    this.camV += ((dt > 0 && !this.flew ? jump / dt : 0) - this.camV) * Math.min(1, dt * 3);
    wants(this.env, this.want); this.adapt(this.want);
  }

  private population(dt: number) {
    const { cellOn, cw, ch } = this, all = this.flew, reach = this.reach + Math.min(70, this.camV * 0.45), off = reach + 45;
    // cells in and out of reach
    let changed = false, fills = all ? 9999 : 3;
    const c0 = clamp(Math.floor((this.camX - off - 60 - this.cx0) / CELL), 0, cw - 1), c1 = clamp(Math.floor((this.camX + off + 60 - this.cx0) / CELL), 0, cw - 1);
    const r0 = clamp(Math.floor((this.camY - off - 60 - this.cy0) / CELL), 0, ch - 1), r1 = clamp(Math.floor((this.camY + off + 60 - this.cy0) / CELL), 0, ch - 1);
    for (let k = 0; k < this.nOn; k++) {
      const c = this.onCells[k], d = this.cellDist(c);
      if (d > off) { cellOn[c] = 0; changed = true; }
    }
    // people left behind, and in empty cells beyond sight
    if (all || this.frame % 4 === 0) for (let i = 0; i < this.n; i++) {
      const d = hypot(this.px[i] - this.camX, this.py[i] - this.camY);
      if (d > off + 20 || (d > this.show + 12 && !cellOn[this.cell(this.px[i], this.py[i])] && d > reach)) { this.remove(i--); this.count.recycled++; }
    }
    if (changed || all) this.listCells();
    this.popT -= dt;
    if (this.popT <= 0 || all) { this.popT = 0.5; this.aim(); }
    // several cells may come into reach at once: the nearest first would need a sort; two a frame keep up with 135 m/s
    if (this.nOn === 0 || all || (this.camV > 20 ? this.frame % 2 : this.frame % 12) === 0) {
      for (let r = r0; r <= r1; r++) for (let q = c0; q <= c1; q++) {
        const c = r * cw + q;
        if (cellOn[c] || this.cellW[c] <= 0 || this.cellDist(c) > reach) continue;
        if (fills-- <= 0) { changed = true; break; }
        cellOn[c] = 1; changed = true;
        if (!all) this.fill(c);
      }
      if (changed) this.listCells();
      if (all) { this.aim(); for (let k = 0; k < this.nOn; k++) this.fill(this.onCells[k]); }
    }
    // arrivals through doors and from beyond sight
    const lack = this.target - this.n;
    if (lack > 0) {
      this.budget = Math.min(3, this.budget + dt * clamp(lack * (0.05 + 0.06 * classWave(this.env)), 0.15, 7));
      while (this.budget >= 1) { this.budget -= 1; if (this.rnd() < 0.62) this.fromDoor(); else this.fromAfar(); }
    } else if (lack < -this.target * 0.15 - 3 && this.frame % 20 === 0) {
      // too many (rain began, night fell): the unseen ones go first
      for (let k = 0; k < 8 && this.n; k++) { const i = (this.rnd() * this.n) | 0; if (hypot(this.px[i] - this.camX, this.py[i] - this.camY) > this.show + 8) { this.remove(i); break; } }
    }
    if ((this.busT -= dt) <= 0) { this.busT = 0.5; this.alight(); }
    this.meetT -= dt;
    if (this.meetT <= 0) { this.meetT = 0.6; this.meet(); }
  }
  private cellDist(c: number) {
    return hypot(this.cx0 + ((c % this.cw) + 0.5) * CELL - this.camX, this.cy0 + (((c / this.cw) | 0) + 0.5) * CELL - this.camY);
  }
  private listCells() {
    let n = 0, d = 0;
    for (let c = 0; c < this.cellOn.length; c++) {
      if (!this.cellOn[c]) continue;
      this.onCells[n++] = c;
      const L = this.cellSpots[c];
      for (let k = 0; k < L.length; k++) if (this.spKind[L[k]] === SPOT.door || this.spKind[L[k]] === SPOT.edge) this.onDoors[d++] = L[k];
    }
    this.nOn = n; this.nDoors = d;
  }
  /** people wanted now -> target, per metre of walk */
  private perM = 0;
  private aim() {
    const n = Math.round(dark(this.env) * 4) / 4;
    if (n !== this.night) { // after dark the lit walks and streets draw more, the unlit ones less
      this.night = n;
      for (let c = 0; c < this.cellW.length; c++) this.cellW[c] = this.dayW[c] * (1 + n * (1.1 * this.glow[c] - 0.6));
    }
    let w = 0;
    for (let k = 0; k < this.nOn; k++) w += this.cellW[this.onCells[k]];
    const f = presence(this.env, this.density), per = f / 17, room = this.cap * 0.94;
    this.target = Math.min(per * w, room * Math.min(1, 0.25 + 0.6 * f));
    this.perM = w > 0 ? this.target / w : 0;
  }

  private open(x: number, y: number, r: number): boolean {
    for (let i = 0; i < this.n; i++) { const dx = this.px[i] - x, dy = this.py[i] - y; if (dx * dx + dy * dy < r * r) return false; }
    return true;
  }
  private hidden(x: number, y: number) { return this.flew || this.gone || hypot(x - this.camX, y - this.camY) > this.show; }

  /** without a clip the wish goes to what is closest; who cannot sit on the grass stands around, takes a bench or strolls */
  private adapt(w: Float32Array) {
    const c = this.can;
    if (!c[ACT.sitLaptop]) { w[WANT.bench] += 0.6 * w[WANT.laptop]; w[WANT.laptop] = 0; }
    if (!c[ACT.sit]) { w[WANT.stand] += 0.5 * w[WANT.bench]; w[WANT.bench] = w[WANT.laptop] = 0; if (!c[ACT.eat]) w[WANT.cafe] = 0; }
    if (!c[ACT.sitGround]) { w[WANT.stand] += 0.5 * w[WANT.lawn]; if (c[ACT.sit]) w[WANT.bench] += 0.5 * w[WANT.lawn]; w[WANT.lawn] *= 0.9; }
    if (!this.disc) w[WANT.court] = 0;
  }

  /** puts people into a cell that just came into reach, in the middle of what they do */
  private fill(c: number) {
    const L = this.cellSpots[c], e = this.env, w = this.want, slot = Math.floor(this.clock / 900), busy = Math.min(1, outdoors(e)) * Math.min(1.3, this.density);
    let quota = this.perM * this.cellW[c];
    quota = Math.floor(quota) + (hash01(c * 733 + slot) < quota % 1 ? 1 : 0);
    let rest = Math.ceil(quota * 0.62);
    for (let q = 0; q < L.length; q++) {
      const p = L[(q + (hash01(c + slot) * L.length | 0)) % L.length], K = this.spKind[p];
      if (K === SPOT.door || K === SPOT.edge || this.spOcc[p] || (rest <= 0 && K !== SPOT.busstop)) continue;
      const t = K === SPOT.bench ? (hash01(p * 3 + slot) < w[WANT.laptop] / (w[WANT.bench] + w[WANT.laptop] + 0.01) ? WANT.laptop : WANT.bench) : K === SPOT.cafe ? WANT.cafe : K === SPOT.lawn ? WANT.lawn : K === SPOT.stand ? (this.spLm[p] >= 0 ? WANT.photo : WANT.stand) : K === SPOT.busstop ? WANT.bus : WANT.court;
      const like = w[t] * busy * (K === SPOT.bench ? 0.3 : K === SPOT.cafe ? 0.32 : K === SPOT.lawn ? 0.5 : K === SPOT.busstop ? (this.spW[p] > 1 ? (rush(e.hour) ? 0.28 : 0.45) : 0.1) : K === SPOT.court ? 0.6 : 0.35);
      if (!this.reachable(p)) continue;
      if (K === SPOT.lawn && hash01(p * 131 + slot) < like) this.style(p, 0);
      const pair = K === SPOT.court || (K === SPOT.lawn && this.spStyle[p] === 2);
      if (pair) { if (hash01(p * 131 + slot) < like && rest > 1) { for (let k = 0; k < 2; k++) if (this.settled(p, k, t)) rest--; this.vacate(p, 29); } continue; }
      if ((K === SPOT.lawn && this.spStyle[p] === 1) || (K === SPOT.stand && this.spLm[p] < 0)) { if (hash01(p * 131 + slot) < like) { const m = 2 + ((hash01(p * 7 + slot) * 3) | 0); for (let k = 0; k < m && rest > 0; k++) if (this.settled(p, k, t)) rest--; } continue; }
      // (those at a bus stop come on top: a stop without anybody looks closed)
      for (let k = 0; k < this.spCap[p] && (rest > 0 || K === SPOT.busstop); k++) if (hash01(p * 131 + k * 17 + slot) < like && this.settled(p, k, t)) rest--;
    }
    const walkers = quota - Math.ceil(quota * 0.62) + Math.max(0, rest), A = this.cellAnchor[c];
    if (!A.length) return;
    for (let k = 0; k < walkers; k++) this.walker(A, 0);
  }

  /** the surface somebody new stands on: the bridge deck whose height is given, else what lies on the ground (steps, ramps),
   * not the deck overhead */
  private floor(x: number, y: number, level: number): number {
    return this.o.ground(x, y, Number.isNaN(level) ? this.o.ground(x, y, -1e6) + 0.6 : level + 0.3);
  }
  /** what i stands on at (x, y), building models' floors included */
  private ground(i: number, x: number, y: number, near: number, keen = true): number {
    const f = this.o.floors;
    if (!f) return this.o.ground(x, y, near);
    const z = f.at(x, y, near, this.lift[i], keen);
    this.lift[i] = f.lift;
    return z;
  }

  /** a new agent at (x, y), `level` = height of the deck they are on; everything reset; returns its slot or -1 when full */
  /** the clothes go with the role: only for somebody just made */
  private recast(i: number) { this.look[i] = seedOf(this.look[i], this.role[i] === ROLE.jogger ? SEED.runner : this.role[i] === ROLE.dog ? SEED.dog : SEED.other); }
  private add(x: number, y: number, heading: number, level = NaN): number {
    if (this.n >= this.cap) return -1;
    const i = this.n++;
    for (const c of this.cols) c.a.fill(0, i * c.n, i * c.n + c.n);
    const e = this.env, look = (this.look[i] = (this.rnd() * 4294967296) >>> 0);
    this.uid[i] = this.uidNext++;
    this.slotOf.set(this.uid[i], i);
    this.px[i] = x; this.py[i] = y; this.h[i] = wrap(heading); this.gy[i] = this.floor(x, y, level); this.outY[i] = this.gy[i]; this.state.z[i] = -y; this.freeT.fill(0);
    this.goal[i] = this.goalNode[i] = this.gSeat[i] = this.spot[i] = -1; this.last[i] = this.now; this.gsize[i] = 1;
    this.pref[i] = 0.12 + 0.7 * hash01(look ^ 0x11); this.evT[i] = 6 + 50 * this.rnd();
    const u = this.rnd(), j = this.can[ACT.jog] ? joggers(e) : 0, d = dogs(e), alone = u >= j && u < j + d && !this.can[ACT.dogwalk]; // no dogs: they jog or stroll
    const r = (this.role[i] = u < j ? ROLE.jogger : u < j + d ? (!alone ? ROLE.dog : this.can[ACT.jog] && hash01(look ^ 0x77) < 0.3 ? ROLE.jogger : ROLE.staff) : u < j + d + 0.09 ? ROLE.visitor : u < j + d + 0.27 ? ROLE.staff : ROLE.student);
    this.base[i] = r === ROLE.jogger ? 2.5 + 0.9 * hash01(look ^ 0x22) : (r === ROLE.dog ? 1.08 : r === ROLE.visitor ? 1.12 : 1.34) + 0.32 * (hash01(look ^ 0x33) - 0.5);
    this.loops[i] = r === ROLE.jogger ? 2 + ((this.rnd() * 3) | 0) : r === ROLE.dog ? 1 + ((this.rnd() * 3) | 0) : 0;
    this.recast(i);
    if (alone && r === ROLE.staff) this.stroll(i);
    if (this.can[ACT.umbrella] && hash01(look ^ 0x44) < umbrellas(e) && r !== ROLE.jogger && r !== ROLE.dog) this.flags[i] |= UMB;
    if (hash01(look ^ 0x55) < 0.62) this.flags[i] |= GLANCE;
    this.after[i] = AFTER.stand;
    this.walkAct(i);
    this.count.spawned++;
    return i;
  }

  /** someone already sitting, standing or lying at a spot */
  private settled(p: number, k: number, t: number): boolean {
    this.seatPose(p, k, 1);
    if (!this.hidden(this.qx, this.qy) || this.spOcc[p] & (1 << k) || (this.qz === 0 && this.blocked(this.qx, this.qy)) || !this.open(this.qx, this.qy, 0.5)) return false;
    const lv = this.graph.nz[this.spNode[p]], i = this.add(this.qx, this.qy, this.qh, lv);
    if (i < 0) return false;
    this.role[i] = t === WANT.photo ? ROLE.visitor : hash01(this.look[i]) < 0.8 ? ROLE.student : ROLE.staff; this.recast(i); this.loops[i] = 0;
    this.base[i] = 1.2 + 0.3 * hash01(this.look[i] ^ 0x33);
    this.spot[i] = p; this.seat[i] = k; this.spOcc[p] |= 1 << k; this.task[i] = t;
    this.pose(i);
    this.px[i] = this.sx[i]; this.py[i] = this.sy[i]; this.h[i] = this.faceH[i]; this.gy[i] = this.floor(this.sx[i], this.sy[i], lv);
    this.seatH[i] = this.seatZ[i]; this.act[i] = this.seatA[i]; this.mode[i] = MODE.act;
    this.doT[i] = this.stay(t) * this.rnd(); this.since[i] = 5 + 60 * this.rnd();
    this.pairUp(i);
    return true;
  }

  /** a walker somewhere along the anchors of a cell; `inward` > 0: heading for the camera's side */
  private walker(A: Int32Array, inward: number): boolean {
    const g = this.graph;
    for (let t = 0; t < 4; t++) {
      const k = ((this.rnd() * (A.length >> 1)) | 0) * 2, e = A[k], L = g.len[e];
      let dir = this.rnd() < 0.5 ? 1 : 0, s = clamp(A[k + 1] / 10 + (this.rnd() - 0.5) * 11, 0.3, L - 0.3);
      g.at(e * 2, s);
      if (inward && (g.tx * (this.camX - g.x) + g.ty * (this.camY - g.y) > 0) !== (dir === 0)) dir ^= 1;
      const code = e * 2 + dir;
      if (dir) s = L - s;
      const pref = 0.12 + 0.7 * this.rnd();
      g.corridor(code, s);
      const l = g.lo + (g.hi - g.lo) * (0.5 + 0.5 * pref);
      g.at(code, s);
      const x = g.x + g.ty * l, y = g.y - g.tx * l, h = Math.atan2(g.tx, g.ty);
      if (!this.hidden(x, y) || this.blocked(x, y) || !this.open(x, y, 1.1)) continue;
      const i = this.add(x, y, h, g.deck(code, s));
      if (i < 0) return false;
      this.pref[i] = pref; this.latT[i] = l; this.s[i] = s; this.spd[i] = this.pace(i); this.mode[i] = MODE.route; this.walkAct(i);
      const b = i * R;
      this.route[b] = code; this.rLen[i] = 1;
      let c = code;
      for (let m = L - s; m < 60 && this.rLen[i] < 6; ) { c = g.onward(c, true); if (c < 0 || g.kind[c >> 1] === KIND.crosswalk) break; this.route[b + this.rLen[i]++] = c; m += g.len[c >> 1]; }
      this.measure(i);
      if (this.role[i] === ROLE.student && this.rnd() < 0.3) this.companions(i, x, y);
      return true;
    }
    return false;
  }
  /** friends walking beside i, already in step */
  private companions(i: number, x: number, y: number) {
    const m = this.rnd() < 0.7 ? 1 : 2, code = this.route[i * R], g = this.graph;
    g.at(code, this.s[i]);
    const tx = g.tx, ty = g.ty;
    g.corridor(code, this.s[i]);
    const wide = g.hi - g.lo > 0.75 * m;
    this.base[i] = 1.2; this.lead[i] = this.uid[i];
    let made = 0;
    for (let k = 1; k <= m; k++) {
      const o = wide ? -0.75 * k : 0, back = wide ? 0 : 1.05 * k, qx = x + ty * o - tx * back, qy = y - tx * o - ty * back;
      if (this.s[i] < back + 0.2 || this.blocked(qx, qy) || !this.open(qx, qy, 0.45)) continue;
      const j = this.add(qx, qy, this.h[i], this.gy[i]);
      if (j < 0) break;
      this.companion(j, i, ++made);
      this.mode[j] = MODE.route; this.s[j] = this.s[i] - back; this.latT[j] = this.latT[i] + o; this.spd[j] = this.spd[i];
      for (let q = 0; q < this.rLen[i]; q++) this.route[j * R + q] = this.route[i * R + q];
      this.rLen[j] = this.rLen[i]; this.measure(j);
    }
    if (!made) this.lead[i] = 0;
    else for (let j = 0; j < this.n; j++) if (this.lead[j] === this.uid[i]) { this.gsize[j] = made + 1; this.flags[j] &= ~LATE; }
  }
  private companion(j: number, i: number, slot: number) {
    this.role[j] = ROLE.student; this.recast(j); this.base[j] = 1.2; this.loops[j] = 0; this.pref[j] = this.pref[i]; this.lead[j] = this.uid[i]; this.slot[j] = slot;
    this.flags[j] = (this.flags[j] & ~UMB) | (this.flags[i] & UMB); this.friend[j] = 0;
    this.walkAct(j);
  }

  /** a bus stands at a stop: somebody gets off at its rear door, one after the other */
  private alight() {
    const L = this.byKind[SPOT.busstop];
    if (!this.o.carsNear) return;
    for (let k = 0; k < L.length; k++) {
      const p = L[k], x = this.spX[p], y = this.spY[p];
      if (this.now < this.spT[p] || this.spots[p].z !== undefined || hypot(x - this.camX, y - this.camY) > this.show) continue;
      const c = this.openBus(x, y, 12);
      if (!c || this.now < c.free![1]) continue;
      // three at most, then this stop rests until the next bus
      this.doorway(c, 1, 0.5);
      if (!this.open(this.qx, this.qy, 0.6)) { c.free![1] = this.now + 0.4; continue; } // somebody is right in front of it
      const left = this.spGot[p]++;
      if (left >= 3 || this.rnd() < 0.25) { this.spGot[p] = 0; this.spT[p] = this.now + 45; continue; }
      c.free![1] = this.now + 1.6;
      this.doorway(c, 1, -0.6);
      const i = this.add(this.qx, this.qy, Math.atan2(c.hy, -c.hx));
      if (i < 0) return;
      if (this.role[i] === ROLE.jogger || this.role[i] === ROLE.dog) { this.role[i] = ROLE.student; this.recast(i); this.base[i] = 1.3; this.loops[i] = 0; this.walkAct(i); }
      this.homeward(i, p);
      const b = i * 8, g = this.graph, node = this.spNode[p];
      this.doorway(c, 1, 0.8 + 0.5 * this.rnd());
      this.wx[b] = this.qx; this.wx[b + 1] = this.qy;
      this.wx[b + 2] = g.nx[node]; this.wx[b + 3] = g.ny[node]; this.wn[i] = 2;
      this.mode[i] = MODE.local; this.dest[i] = node; this.spd[i] = 0.6; this.flags[i] |= NEEDS;
      this.count.alighted++; this.passT[i] = this.now + 3;
    }
  }

  private fromAfar() {
    for (let k = 0; k < 8 && this.nOn; k++) {
      const c = this.onCells[(this.rnd() * this.nOn) | 0];
      if (this.cellDist(c) < this.show + 20 || !this.cellAnchor[c].length || this.rnd() > this.cellW[c] / 150) continue;
      if (this.walker(this.cellAnchor[c], 1)) return;
    }
  }

  private fromDoor() {
    let best = -1, bv = 0;
    for (let k = 0; k < 6 && this.nDoors; k++) {
      const p = this.onDoors[(this.rnd() * this.nDoors) | 0], v = this.rnd() * (this.spKind[p] === SPOT.edge ? 0.8 : this.spW[p]);
      if (v > bv && this.now > this.spT[p]) { bv = v; best = p; }
    }
    if (best < 0) return;
    const p = best, node = this.spNode[p], g = this.graph, edge = this.spKind[p] === SPOT.edge;
    if (edge && !this.hidden(this.spX[p], this.spY[p]) && hypot(this.spX[p] - this.camX, this.spY[p] - this.camY) < 60) return;
    this.reachable(p);
    this.outward(p);
    const ox = this.outX, oy = this.outY_;
    const x0 = this.spX[p] - ox * this.spIn[p], y0 = this.spY[p] - oy * this.spIn[p];
    if (!this.open(x0, y0, 0.6)) { this.spT[p] = this.now + 0.4; return; } // somebody is passing right there: a moment later
    const i = this.add(x0, y0, Math.atan2(ox, oy), g.nz[node]);
    if (i < 0) return;
    this.spT[p] = this.now + 1.4 + 1.5 * this.rnd();
    let size = 1;
    if (this.role[i] === ROLE.student && this.rnd() < 0.24) size = this.rnd() < 0.7 ? 2 : 3;
    const one = (j: number, k: number) => {
      const b = j * 8, off = (hash01(this.look[j]) - 0.5) * 0.4;
      let n = 0;
      this.wx[b] = this.spX[p] + ox * 0.5 + oy * off; this.wx[b + 1] = this.spY[p] + oy * 0.5 - ox * off; n = 1;
      if (this.spPath[p] === 2) { this.wx[b + n * 2] = this.spVX[p]; this.wx[b + n * 2 + 1] = this.spVY[p]; n++; }
      this.wx[b + n * 2] = g.nx[node]; this.wx[b + n * 2 + 1] = g.ny[node]; n++;
      this.wn[j] = n; this.wi[j] = 0; this.mode[j] = MODE.local; this.after[j] = AFTER.route; this.dest[j] = node; this.spd[j] = 0.8; this.flags[j] |= NEEDS;
      this.px[j] -= ox * 1.1 * k; this.py[j] -= oy * 1.1 * k; // the others come out behind
    };
    one(i, 0);
    if (size > 1) {
      this.lead[i] = this.uid[i]; this.base[i] = 1.2;
      let made = 0;
      for (let k = 1; k < size; k++) { if (!this.open(this.px[i] - ox * 1.1 * k, this.py[i] - oy * 1.1 * k, 0.6)) break; const j = this.add(this.px[i], this.py[i], this.h[i], this.gy[i]); if (j < 0) break; this.companion(j, i, ++made); one(j, k); }
      for (let j = 0; j < this.n; j++) if (this.lead[j] === this.uid[i]) this.gsize[j] = made + 1;
      if (!made) this.lead[i] = 0;
      this.spT[p] += 1.5 * made;
    }
  }

  /** no way on: try again later from here */
  private drop(i: number) {
    this.freeGoal(i); this.flags[i] &= ~(NEEDS | CUT);
    if (this.mode[i] === MODE.act) this.doT[i] = 5 + 10 * this.rnd();
  }

  private remove(i: number) {
    const u = this.uid[i];
    this.freeSpot(i); this.freeGoal(i);
    if (this.lead[i] === u) this.disband(i);
    this.slotOf.delete(u);
    const l = --this.n;
    if (l !== i) {
      for (const c of this.cols) for (let k = 0; k < c.n; k++) c.a[i * c.n + k] = c.a[l * c.n + k];
      this.state.z[i] = this.state.z[l];
      this.slotOf.set(this.uid[i], i);
    }
    this.count.removed++;
    // the neighbour lists hold slots: keep them valid until the next frame
    this.rehash();
  }

  // ------------------------------------------------------------------------------------------------ for the others

  /** people near a point, as bodies; one who waits to cross reports a slow step toward the road, so drivers can yield */
  near(x: number, y: number, r: number, out: Body[]): number {
    let n = 0;
    const x0 = Math.floor((x - r) / 4), x1 = Math.floor((x + r) / 4), y0 = Math.floor((y - r) / 4), y1 = Math.floor((y + r) / 4);
    const all = (x1 - x0 + 1) * (y1 - y0 + 1) > this.n;
    if (all) { for (let i = 0; i < this.n; i++) n = this.body(i, x, y, r, out, n); return n; }
    for (let cy = y0; cy <= y1; cy++) for (let cx = x0; cx <= x1; cx++)
      for (let i = this.head[(Math.imul(cx, 73856093) ^ Math.imul(cy, 19349663)) & (HASH - 1)]; i >= 0; i = this.next[i]) if (i < this.n && this.ccx[i] === cx && this.ccy[i] === cy) n = this.body(i, x, y, r, out, n);
    return n;
  }
  private body(i: number, x: number, y: number, r: number, out: Body[], n: number): number {
    const dx = this.px[i] - x, dy = this.py[i] - y;
    if (dx * dx + dy * dy > r * r) return n;
    const b = (out[n] ??= { x: 0, y: 0, vx: 0, vy: 0, radius: 0, z: 0 }), yields = this.yieldT[i] > this.now, v = this.spd[i] || (!yields && this.mode[i] === MODE.route && this.wait[i] > 0.2 ? 0.5 : 0);
    b.x = this.px[i]; b.y = this.py[i]; b.vx = Math.sin(this.h[i]) * v; b.vy = Math.cos(this.h[i]) * v; b.radius = 0.3; b.z = this.gy[i]; b.yields = yields; b.boards = (this.flags[i] & BOARD) !== 0;
    return n + 1;
  }

  // for the tests: standing still for a reason, seated, the crosswalk edge under the feet (or -1)
  waitingNow(i: number) { return this.wait[i] > 0 || (this.flags[i] & NEEDS) !== 0; }
  sittingNow(i: number) { return this.sitting(i); }
  /** between things that leave little more than a body's width */
  tightNow(i: number) {
    if (this.mode[i] !== MODE.route || this.rPos[i] >= this.rLen[i]) return false;
    for (let d = -1.2; d <= 1.2; d += 0.6) { this.graph.corridor(this.route[i * R + this.rPos[i]], this.s[i] + d); if (this.graph.hi - this.graph.lo < 0.45) return true; }
    return false;
  }
  crossingNow(i: number) {
    if (this.mode[i] !== MODE.route || this.rPos[i] >= this.rLen[i]) return -1;
    const e = this.route[i * R + this.rPos[i]] >> 1;
    return this.graph.kind[e] === KIND.crosswalk && this.s[i] > 0.3 ? e : -1;
  }

  stats(): Record<string, number> {
    return { people: this.n, target: Math.round(this.target), cells: this.nOn, balls: this.ball.n, ...this.count };
  }
}
