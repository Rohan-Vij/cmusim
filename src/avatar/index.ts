/**
 * Player avatars (Phase D1 "avatar"): the public surface of src/avatar/.
 *
 *   src/avatar/avatar.ts   createAvatar() / preloadAvatar(): the skinned CMU student, clips, LOD, costumes
 *   src/avatar/camera.ts   ThirdPersonCamera: over-the-shoulder rig with zoom and camera collision
 *   src/avatar/local.ts    LocalAvatar (avatar + rig + V toggle for the local player)
 *   src/avatar/nameTag.ts  floating name tags
 *   src/avatar/lod.ts      the far (rigid, ~150 tris) figure
 *   src/avatar/types.ts    AvatarInstance (dependency-free; PlayerState lives in src/player/state.ts)
 */
export {
  ANIMS, AVATAR_URL, Avatar, CULL, HAIR_COLOURS, LOD_NEAR, SKIN_TONES, animFor, costumeFor, createAvatar,
  isAvatarLoaded, parseCostume, preloadAvatar, setAvatarCamera,
} from './avatar';
export type { AvatarAnim } from './avatar';
export type { AvatarInstance } from './types';
export { MAX_DIST, MIN_DIST, ThirdPersonCamera } from './camera';
export type { CameraRigOptions, RayCollider, ViewMode } from './camera';
export { LocalAvatar, initialView } from './local';
export type { LocalAvatarOptions } from './local';
export { NameTag, TAG_FAR } from './nameTag';
