// Written by scripts/npc-fit.mjs --write: do not edit. What really fits through the scene's walls and buildings on the road
// network of public/data/npc_nav.json (ids are its ids; run it again when the network is rebuilt).

/** the largest vehicle for a lane or turn that does not take them all: 0 none, 1 a car, 2 a truck, 3 a bus (4: articulated) */
export interface Clearance { count: [lanes: number, turns: number]; lanes: Record<number, number>; turns: Record<number, number>; /** lanes used only from s m on */ from: Record<number, number>;
  /** lanes led around something at the kerb: [from s, to s, m to the right] */ shift: Record<number, [number, number, number][]> }

export const CLEARANCE: Clearance = {count: [376, 580], lanes: {71: 0, 123: 1, 140: 1, 245: 1, 256: 0, 330: 0, 331: 0}, turns: {53: 2, 69: 2, 202: 2, 503: 3, 553: 2, 578: 1, 579: 0}, from: {257: 82, 329: 80, 330: 80, 331: 80}, shift: {23: [[86, 95, -0.4]], 123: [[164, 181, -0.4]], 291: [[62, 71, -0.8]]}};
