/**
 * Player avatars (Phase D1 "avatar"): the public surface of src/avatar/.
 *
 *   src/avatar/avatar.ts   createAvatar() / preloadAvatar(): the skinned CMU student, clips, LOD, costumes
 *   src/avatar/camera.ts   ThirdPersonCamera: over-the-shoulder rig with zoom and camera collision
 *   src/avatar/local.ts    LocalAvatar (avatar + rig + V toggle for the local player)
 *   src/avatar/nameTag.ts  floating name tags
 *   src/avatar/lod.ts      the far (rigid, ~260 tris) figure
 *   src/avatar/costume.ts  costume options, palettes, tartans and the costume string (dependency-free)
 *   src/avatar/wear.ts     detailed looks: the crowd's clothes, body and face (a chunk of its own; wearLook.ts, random.ts)
 *   src/avatar/types.ts    AvatarInstance (dependency-free; PlayerState lives in src/player/state.ts)
 */
export {
  ANIMS, AVATAR_URL, Avatar, CULL, HAIR_COLOURS, LOD_NEAR, SKIN_TONES, animFor, costumeFor, createAvatar,
  isAvatarLoaded, parseCostume, preloadAvatar, setAvatarCamera,
} from './avatar';
export type { AvatarAnim, AvatarOptions } from './avatar';
export {
  BOTTOM_COLOURS, BOTTOM_STYLES, COSTUME_RANGES, DEFAULT_COSTUME, GLASSES, HAIR_NAMES, HAIR_STYLES, HAT_COLOURS, HAT_NAMES, HAT_STYLES,
  SHOE_COLOURS, SKIN_ORDER, TARTANS, TOP_COLOURS, TOP_NAMES, TOP_STYLES, costumeForSeed, decodeCostume, encodeCostume,
  randomCostume, slotColours, tartanAverage, turbanOf,
} from './costume';
export type { Costume } from './costume';
export type { AvatarInstance } from './types';
export { MAX_DIST, MIN_DIST, ThirdPersonCamera } from './camera';
export type { CameraRigOptions, RayCollider, ViewMode } from './camera';
export { LocalAvatar, initialView } from './local';
export type { LocalAvatarOptions } from './local';
export { NameTag, TAG_FAR } from './nameTag';
