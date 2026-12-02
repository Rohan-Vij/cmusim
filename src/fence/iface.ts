/**
 * Local copies of the Phase D shared interfaces the Fence consumes, with the same shapes as
 * src/net/shared.ts and src/player/state.ts (owned by the multiplayer / walking packages). The integrator
 * replaces these with re-exports of the real modules once they are on main:
 *   export type { SharedStateClient } from '../net/shared';
 *   export type { PlayerState, PlayerStateSource } from '../player/state';
 */
import type * as THREE from 'three';

export interface SharedStateClient {
  get<T = unknown>(key: string): T | undefined;
  subscribe(key: string, cb: (value: unknown, op?: unknown) => void): () => void;
  /** server validates + applies + broadcasts */
  send(key: string, op: unknown): void;
}

export interface PlayerState {
  position: THREE.Vector3;
  velocity: THREE.Vector3;
  heading: number;
  pitch: number;
  grounded: boolean;
  mode: 'walk' | 'fly' | 'swing' | 'drive';
  speed: number;
}

export interface PlayerStateSource { getState(): PlayerState }
