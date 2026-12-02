/**
 * Player avatars (Phase D1 "avatar"): the public surface of src/avatar/.
 *
 *   src/avatar/avatar.ts   createAvatar() / preloadAvatar(): the skinned CMU student, clips, LOD, costumes
 *   src/avatar/camera.ts   ThirdPersonCamera: over-the-shoulder rig with zoom and camera collision
 *   src/avatar/local.ts    LocalAvatar (avatar + rig + V toggle for the local player), LegacyPlayerState
 *   src/avatar/nameTag.ts  floating name tags
 *   src/avatar/lod.ts      the far (rigid, ~150 tris) figure
 *   src/avatar/types.ts    local copy of PlayerState / PlayerStateSource (owner: src/player/state.ts)
 */
export {
  ANIMS, AVATAR_URL, Avatar, CULL, HAIR_COLOURS, LOD_NEAR, SKIN_TONES, animFor, costumeFor, createAvatar,
  isAvatarLoaded, parseCostume, preloadAvatar, setAvatarCamera,
} from './avatar';
export type { AvatarAnim, AvatarInstance } from './avatar';
export { MAX_DIST, MIN_DIST, ThirdPersonCamera } from './camera';
export type { CameraRigOptions, RayCollider, ViewMode } from './camera';
export { LegacyPlayerState, LocalAvatar, initialView } from './local';
export type { LocalAvatarOptions } from './local';
export { NameTag, TAG_FAR } from './nameTag';
export type { PlayerState, PlayerStateSource } from './types';
