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
export interface NavLane { id: number; road: string; path: XY[]; /** m/s */ speed: number; width: number; junction: number; /** false: a car may not appear or leave here */ edgeIn: boolean; edgeOut: boolean; /** arc lengths of bus stops */ stops: number[]; }
export interface NavTurn { id: number; from: number; to: number; path: XY[]; kind: 'left' | 'right' | 'straight' | 'u'; junction: number; /** turn ids whose curves cross this one */ conflicts: number[]; /** crosswalk edge ids it drives over */ crosswalks: number[]; }
export interface NavJunction { id: number; at: XY; control: 'signal' | 'stop' | 'yield' | 'none'; /** signal only: lane ids that are green together, in order */ phases: number[][]; /** crosswalk edge ids that walk in each phase */ walk: number[][]; }
export interface NavEdge { a: number; b: number; path: XY[]; /** usable width (m) */ width: number; kind: 'sidewalk' | 'path' | 'plaza' | 'steps' | 'crosswalk'; /** crosswalk only */ junction?: number; /** lanes and turns a crosswalk crosses */ lanes?: number[]; }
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
  /** height of the seat over the feet (m) while sitting on something (x, y, z is then the point under the seat); else 0 */
  readonly seat?: Float32Array;
  /** flying discs and balls of the people playing catch */
  readonly things?: ThingState;
}
/** loose things people throw: live ones are 0 .. count - 1, three.js world positions of their centres */
export interface ThingState { count: number; readonly x: Float32Array; readonly y: Float32Array; readonly z: Float32Array; /** 0 frisbee, 1 ball */ readonly kind: Uint8Array; /** 1 while in the air, 0 in a hand */ readonly flying: Uint8Array }
export const ACTIVITIES: readonly Activity[] = ['walk', 'jog', 'stand', 'talk', 'phone', 'sit', 'sitLaptop', 'sitGround', 'lie', 'eat', 'wave', 'photo', 'throw', 'catch', 'umbrella', 'dogwalk'];

/** something people avoid and cars brake for */
export interface Body { x: number; y: number; vx: number; vy: number; radius: number; /** height of the feet / wheels (three.js y); absent = on the ground */ z?: number }

/** given to every NPC part by src/npc/index.ts */
export interface NpcContext {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  nav: NavData;
  signals: Signals;
  /** the walking surface height (terrain, decks, steps) at local x, y */
  ground(x: number, y: number): number;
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
}
export interface NpcPart { group: THREE.Object3D; update(dt: number): void; near(x: number, y: number, r: number, out: Body[]): number; stats(): Record<string, number>; dispose(): void }
export type MakePart = (ctx: NpcContext) => Promise<NpcPart>;
