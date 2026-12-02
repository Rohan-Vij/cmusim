/**
 * Swing tuning, in metres, seconds and m/s. Tuned for CMU's real heights: most rooflines are 15-35 m above
 * the ground (Tepper ~31 m, Hamerschlag ~25 m, Wean ~34 m, Gates ~40 m, Doherty ~44 m), lower than a
 * Manhattan block, so gravity is boosted while swinging to keep arcs quick and readable at that scale.
 */
export const SWING = {
  /** world gravity (m/s^2) and the scale applied while free-falling / swinging in swing mode */
  gravity: 9.81,
  fallScale: 1.35,
  swingScale: 2.3,

  /** player capsule (matches src/player.ts) */
  radius: 0.3,
  height: 1.8,
  /** where the web leaves the body: the raised hand, above the feet */
  hand: 1.75,

  /** anchor search: ray fan around the look/travel direction */
  rayMax: 100,
  /** preferred anchor distance band (full score inside it) */
  preferNear: 15,
  preferFar: 60,
  minAnchorDist: 6,
  /** an anchor must be at least this far above the hand */
  minAnchorRise: 3,
  /** flattest usable web (degrees above horizontal) */
  minElevation: 5,
  fanYaw: [-60, -42, -28, -16, -6, 6, 16, 28, 42, 60],
  fanPitch: [5, 9, 14, 21, 30, 42, 55, 70, 84],
  /** the physics pivot keeps this fraction of the anchor's sideways offset from the travel line (the web is
   *  drawn to the real anchor): swings carry you forward along the street instead of into the wall */
  /** score penalty for a web on a wall facing straight back at the player (0 = none, 1 = never) */
  facingPenalty: 0.65,
  lateralKeep: 0.15,
  lateralShift: 0.55,
  /** on attach, inward velocity is turned along the arc keeping this fraction of the lost speed */
  tautKeep: 0.85,
  /** web projectile speed: the rope attaches when the web reaches the anchor */
  webSpeed: 220,
  /** retry interval while the swing button is held without an anchor */
  retry: 0.1,

  /** rope: shortest length, reel speed toward the target length, ground clearance under the arc */
  minRope: 6,
  reelSpeed: 6,
  reelSpeedGrounded: 14,
  /** reel rate per metre of excess length, and its cap */
  reelGain: 1.4,
  reelMax: 32,
  /** holding forward shortens the rope by up to this fraction ("pulling") */
  pullFraction: 0.15,
  pullSpeed: 2.5,
  clearance: 4,

  /** holding the button auto-releases once the hand is this fraction of the rope length past the pivot, rising */
  autoRelease: 0.5,
  /** ...or after this long on one web, on the next upswing */
  maxHold: 2.4,
  /** hanging still on the rope this long releases it */
  hangRelease: 0.75,
  /** pinned against geometry on the rope (moving slower than pinnedSpeed) this long releases it */
  pinnedSpeed: 2.5,
  pinnedRelease: 0.35,
  /** a swing slower than spentSpeed for spentRelease seconds is let go */
  spentSpeed: 4,
  spentRelease: 1.2,

  /** steering accelerations */
  swingSteer: 13,
  /** A/D turn the swing's travel plane (rad/s at full input), so steering carves a curve instead of fighting sideDamp */
  swingTurn: 1.5,
  /** S on the rope: extra drag (1/s) along the travel direction, a gentle brake */
  swingBrake: 0.6,
  /** damping (1/s) of sideways velocity across the swing's travel plane */
  sideDamp: 1.6,
  airSteer: 8,
  /** swing assist: tangential push along the travel direction while below cruise speed */
  assist: 3.2,
  cruise: 22,

  /** quadratic air drag coefficient (a = k |v| v) */
  drag: 0.0022,
  maxSpeed: 42,
  maxHorizontal: 38,

  /** jump at the bottom of the arc: release with a boost (scaled by how close to the bottom) */
  jumpUp: 4.5,
  jumpUpBottom: 5.5,
  jumpForward: 3.5,
  /** no new web right after a jump release */
  jumpCooldown: 0.2,

  /** web zip: pull straight to the aimed point */
  zipRange: 90,
  zipSpeed: 34,
  zipAccel: 120,
  zipMaxTime: 3,
  zipPopUp: 5.5,

  /** wall stick: cling briefly when hitting a wall while airborne, slide slowly, jump off */
  wallTime: 1.2,
  wallSlide: 1.5,
  wallMinSpeed: 3,
  wallJumpOut: 7,
  wallJumpUp: 6.5,
  /** push off the wall when a web is fired from it */
  wallKick: 5,

  /** collision substep: no step moves further than this */
  maxStep: 0.2,
  maxSubsteps: 16,

  /** camera hints */
  fovBase: 0,
  fovMax: 18,
  fovSpeedLo: 10,
  fovSpeedHi: 36,
  leadTime: 0.18,
  leadMax: 5,
} as const;
