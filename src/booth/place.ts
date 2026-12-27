/**
 * The Carnegie Mellon Racing recruiting booth on the Cut: where it stands, how big it is and the address it points to.
 * Pure numbers (no three.js, no DOM), so the minimap, the crowd's obstacle mask and node tests read it too.
 *
 * Booth frame: origin on the ground under the middle of the canopy, x to the right and z to the back for somebody standing
 * behind the table, -z the front (objects.ts' convention), metres.
 */

/** The one place to move it. Local metres (x east, y north); heading = the way the front looks, compass degrees. */
export const BOOTH = {
  /** on the_cut:lawn3, 3.2 m south of the walk that crosses the Cut from Warner Hall to the University Center */
  x: 226.1, y: -135.2,
  /** square to that walk */
  heading: 16.3,
} as const;

/** The club's own "join us" page (docs/CONTROLS.md says how it was found). The QR code on the sign holds exactly this. */
export const JOIN_URL = 'https://www.carnegiemellonracing.org/join-us';
/** as written on the sign and the panel: the site redirects the bare domain to the address above */
export const JOIN_LINES = ['carnegiemellonracing.org', '/join-us'] as const;

/** the canopy's side */
export const CANOPY = 3;
export const TABLE = { x: 0, z: -1.02, w: 1.83, d: 0.76, h: 0.75 } as const;
/** the pull-up sign beside the table */
export const SIGN = { x: 2.0, z: -1.3, w: 0.85, h: 2.0 } as const;
/** the race car on show: middle and turn (degrees clockwise from the booth's own heading) */
export const CAR = { x: -3.7, z: -0.35, turn: -24, l: 3.1, w: 1.44 } as const;

/** "Drive the car" puts one on the walk before the booth, lengthways: looked for from here (and mirrored), along the walk */
export const LANE = { x: 2.75, z: -4.6 } as const;

/** the prompt shows within this many metres of the table or the sign */
export const REACH = 2.4;

const H = (BOOTH.heading * Math.PI) / 180, C = Math.cos(H), S = Math.sin(H);

/** booth frame -> local metres (east, north) */
export function toLocal(x: number, z: number): [number, number] {
  return [BOOTH.x + x * C - z * S, BOOTH.y - x * S - z * C];
}

/** local metres -> booth frame [x, z] */
export function toBooth(east: number, north: number): [number, number] {
  const dx = east - BOOTH.x, dy = north - BOOTH.y;
  return [dx * C - dy * S, -dx * S - dy * C];
}

/** metres from a point (east, north) to the table and the sign, 0 over them */
export function boothDistance(east: number, north: number): number {
  const [x, z] = toBooth(east, north);
  const d = (cx: number, cz: number, hw: number, hd: number) => Math.hypot(Math.max(0, Math.abs(x - cx) - hw), Math.max(0, Math.abs(z - cz) - hd));
  return Math.min(d(TABLE.x, TABLE.z, TABLE.w / 2, TABLE.d / 2), d(SIGN.x, SIGN.z, SIGN.w / 2, 0.1));
}

/** what the crowd walks round (src/npc/people/mask.ts): middle, heading and size (across, along) */
export const BOOTH_OBSTACLES = ([[0, 0, 0, CANOPY + 0.2, CANOPY + 0.2], [SIGN.x, SIGN.z, 0, SIGN.w, 0.3], [CAR.x, CAR.z, CAR.turn, CAR.w, CAR.l]] as const)
  .map(([x, z, turn, w, d]) => {
    const [e, n] = toLocal(x, z);
    return { type: 'booth', x: e, y: n, heading: BOOTH.heading + turn, size: [w, d] };
  });
