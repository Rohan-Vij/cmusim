import type * as THREE from 'three';

/**
 * Contracts between the NPC modules (docs/NPC.md). Types only: nothing here runs. Coordinates are the world's local
 * metres, x east and y north (three.js: x, height, -y). Angles are compass headings in radians (0 = north, clockwise).
 */
export type XY = [number, number];

/** public/data/npc_nav.json, written by pipeline/build_npc_nav.py, read by src/npc/nav.ts */
export interface NavData {
  /** one directed driving lane between two junctions (or the map edge) */
  lanes: NavLane[];
  /** a curve through a junction from the end of one lane to the start of another */
  turns: NavTurn[];
  junctions: NavJunction[];
  /** the walking graph: sidewalks, campus walks, plazas, stairs, crosswalks */
  nodes: XY[];
  edges: NavEdge[];
  /** things people do somewhere */
  spots: NavSpot[];
}
export interface NavLane { id: number; road: string; path: XY[]; /** m/s */ speed: number; width: number; junction: number; /** false: a car may not appear or leave here */ edgeIn: boolean; edgeOut: boolean; /** arc lengths of bus stops */ stops: number[];
  /** buses only: cars must not pick a turn into it */ bus?: boolean; }
export interface NavTurn { id: number; from: number; to: number; path: XY[]; kind: 'left' | 'right' | 'straight' | 'u'; junction: number; /** turn ids whose curves cross this one */ conflicts: number[]; /** crosswalk edge ids it drives over */ crosswalks: number[];
  /** the conflicting turns that go first (oncoming traffic before a left turn, the main road before a side street) */ yieldTo?: number[];
  /** buses only (from or into a bus lane) */ bus?: boolean; }
export interface NavJunction { id: number; at: XY; control: 'signal' | 'stop' | 'yield' | 'none'; /** signal only: lane ids that are green together, in order */ phases: number[][]; /** crosswalk edge ids that walk in each phase */ walk: number[][];
  /** seconds of green (or walk) of each phase */ green?: number[];
  /** lanes that stop at a stop sign / give way here before they go on */ stop?: number[]; yield?: number[]; }
export interface NavEdge { a: number; b: number; path: XY[]; /** usable width (m) */ width: number; kind: 'sidewalk' | 'path' | 'plaza' | 'steps' | 'crosswalk'; /** crosswalk only */ junction?: number; /** ids of the lanes a crosswalk crosses (almost always none: lanes end at it and turns drive over it) */ lanes?: number[];
  /** ids of the turns that drive over a crosswalk */ turns?: number[];
  /** on a bridge deck: the height of each path point (elsewhere the ground's) */ z?: number[]; }
export type SpotKind = 'door' | 'bench' | 'cafe' | 'busstop' | 'lawn' | 'stand' | 'court' | 'edge';
export interface NavSpot { kind: SpotKind; at: XY; heading: number; node: number; /** seat height, or the spot's height over the terrain (m) */ z?: number; capacity: number; /** building id, area or landscape object id */ ref?: string; }

export type LightState = 'green' | 'yellow' | 'red';
/** src/npc/signals.ts: a pure function of the shared wall clock, so every player sees the same lights */
export interface Signals {
  lane(laneId: number, time: number): LightState;
  /** may a pedestrian START crossing (enough walk time left)? */
  walk(crosswalkEdge: number, time: number): boolean;
}

/** what people do; the renderer picks clips by it */
export type Activity = 'walk' | 'jog' | 'stand' | 'talk' | 'phone' | 'sit' | 'sitLaptop' | 'sitGround' | 'lie' | 'eat' | 'wave' | 'photo' | 'throw' | 'catch' | 'umbrella' | 'dogwalk';

/** the people simulation's output, structure of arrays: written by src/npc/people/sim.ts, read by src/npc/people/render.ts */
export interface PeopleState {
  /** live agents are 0 .. count - 1 */
  count: number;
  readonly capacity: number;
  /** three.js world position of the feet */
  readonly x: Float32Array; readonly y: Float32Array; readonly z: Float32Array;
  readonly heading: Float32Array;
  /** ground speed (m/s): foot-plants the gait */
  readonly speed: Float32Array;
  readonly activity: Uint8Array;
  /** seconds since the activity began */
  readonly since: Float32Array;
  /** appearance: a stable random 32-bit seed per person (body, clothes, skin, hair, props) */
  readonly look: Uint32Array;
  /** a stable id; changes when the slot is reused */
  readonly uid: Uint32Array;
  // ---- optional extras (a renderer may ignore them) ----
  /** head turn relative to the body (radians, positive to the right), smoothed: glances at the player, at a friend */
  readonly gaze?: Float32Array;
  /** height of the seat over the feet (m) while sitting on something; else 0. x, y, z is the ground under the middle of the
   * seat from the moment a seated activity begins (the person then stands 0.36 m in front of it: SIT_FRONT in
   * people/sim.ts) until 1.3 s after it ends, when the origin moves to where the person stands. */
  readonly seat?: Float32Array;
}
/** 'throw' lets the disc go 0.72 s in and lasts until it lands, at 9 m/s; the partner's 'catch' begins 1.05 s before that. */
export const ACTIVITIES: readonly Activity[] = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'sitLaptop', 'sitGround', 'lie', 'eat', 'wave', 'photo', 'throw', 'catch', 'umbrella', 'dogwalk'];

/** something people avoid and cars brake for */
export interface Body { x: number; y: number; vx: number; vy: number; radius: number; /** height of the feet / wheels (three.js y); absent = on the ground */ z?: number; /** vehicles only: a bus standing with its doors open (true), or anything nobody can get on or off now (false); absent = judge by the radius */ open?: boolean;
  /** a vehicle's circles share the box they fill */ box?: BodyBox;
  /** somebody who lets the vehicles go first (they are not to wait for them) */ yields?: boolean;
  /** somebody on the way to a bus's open door */ boards?: boolean }

/** the oriented box of a vehicle (section): middle, unit heading, half length and width */
export interface BodyBox { x: number; y: number; hx: number; hy: number; hl: number; hw: number; /** seconds the vehicle has stood for people */ waited: number;
  /** a bus: its front and rear door on the right side, metres ahead of the box's middle; and when the next one can get on (0) or off (1) there, kept by the people */ doors?: readonly [number, number]; free?: [number, number] }

/** given to every NPC part by src/npc/index.ts */
export interface NpcContext {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer?: THREE.WebGLRenderer;
  nav: NavData;
  signals: Signals;
  /** the walking surface height (terrain, decks, steps) at local x, y. Where one passes over another (a bridge), the
   * highest that is no more than a step above `near`, the walker's present height; without it, the top one. */
  ground(x: number, y: number, near?: number): number;
  /** the players and driven buggies near the camera */
  players(): readonly Body[];
  /** NPC cars / people near a point; each part answers for its own kind (allocation-free: fills `out`, returns the count) */
  carsNear(x: number, y: number, r: number, out: Body[]): number;
  peopleNear(x: number, y: number, r: number, out: Body[]): number;
  /** seconds, the shared wall clock (Date.now() / 1000) */
  time(): number;
  /** people density 0..2 (quality, ?npc=); absent = 1 */
  density?(): number;
  /** footprints, trunks and furniture people must not walk through (the loaded buildings.json / trees.json / landscape.json) */
  obstacles?: import('./people/mask').ObstacleSource;
  /** the highest floor of a building model or the site within `reach` m below `top` at local x, y in the player's collision
   * world (no parked cars, no terrain); NaN: none */
  floor?(x: number, y: number, top: number, reach: number): number;
  /** traffic density 0..2: quality, ?npc=, the hour, the weekday and the weather; absent = 1 */
  traffic?(): number;
}
/** adds one upright box (three.js world: centre x, z, unit long axis ax, az, half length and width, bottom and top y);
 * `id` is a stable integer below 100000 */
export type AddBox = (id: number, x: number, z: number, ax: number, az: number, hl: number, hw: number, y0: number, y1: number) => void;
export interface NpcPart { group: THREE.Object3D; update(dt: number): void; near(x: number, y: number, r: number, out: Body[]): number; stats(): Record<string, number>; dispose(): void;
  /** the children of `group` to compile and show first; the rest (glass, shadows, ...) follows */
  first?: readonly THREE.Object3D[];
  /** all of `group` is shown now, not only `first` */
  whole?(): void;
  /** programs of its own (not on `group`) that it must not be shown without */
  ready?: Promise<unknown>;
  /** boxes the players bump into and stand on, for what is near one; asked every frame after update() */
  boxes?(add: AddBox): void;
  /** shadow blobs under the people near the camera: for the collect callback of ContactBodies.update (src/landscape/contact.ts) */
  contacts?(add: (x: number, y: number, z: number, radius: number, a: number) => void): void;
  /** vehicles only: those within r of x, y are gone at once, seen or not (the view cuts to a race's grid there) */
  clear?(x: number, y: number, r: number): void;
  /** people only: who walks within r of three.js x, z, for the sound of their steps (src/audio/world.ts) */
  walkers?(x: number, z: number, r: number, add: AddWalker): void }
/** somebody walking: a stable id, the feet (three.js world), the gait's phase (a foot lands at 0 and at 0.5) and the ground speed (m/s) */
export type AddWalker = (uid: number, x: number, y: number, z: number, phase: number, speed: number) => void;
export type MakePart = (ctx: NpcContext) => Promise<NpcPart>;
