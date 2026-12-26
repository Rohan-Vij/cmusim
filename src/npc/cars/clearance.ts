// Written by scripts/npc-fit.mjs --write: do not edit. What really fits through the scene's walls and buildings on the road
// network of public/data/npc_nav.json (ids are its ids; run it again when the network is rebuilt).

/** the largest vehicle for a lane or turn that does not take them all: 0 none, 1 a car, 2 a truck, 3 a bus (4: articulated) */
export interface Clearance { count: [lanes: number, turns: number]; lanes: Record<number, number>; turns: Record<number, number>; /** lanes used only from s m on */ from: Record<number, number>;
  /** lanes led around something at the kerb: [from s, to s, m to the right] */ shift: Record<number, [number, number, number][]> }

export const CLEARANCE: Clearance = {count: [391, 586], lanes: {74: 0, 126: 1, 143: 0, 175: 1, 248: 1, 259: 0, 340: 0, 341: 0}, turns: {54: 3, 70: 2, 163: 2, 166: 2, 168: 2, 182: 2, 200: 2, 232: 2, 321: 2, 324: 3, 331: 2, 378: 2, 479: 2, 481: 2, 502: 2, 553: 2, 581: 1, 582: 0}, from: {260: 82, 339: 80, 340: 80, 341: 80}, shift: {23: [[86, 95, -0.4]], 35: [[68, 77, -0.6]], 126: [[164, 181, -0.4]], 197: [[44, 49, 0.2]], 211: [[56, 65, -0.2]], 261: [[80, 89, 0.4]], 263: [[118, 125, 1]], 297: [[62, 71, -0.8]]}};
