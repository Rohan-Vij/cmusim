import type * as THREE from 'three';
import { AnchorPoints, treeAnchorPoints } from './anchors';
import type { MovementMode } from './contracts';
import { SwingFx } from './fx';
import { SwingMode, type SwingOptions } from './mode';

/**
 * Web swinging (Phase D2). A lazily loaded chunk: `const { createSwing } = await import('./movement/swing')`.
 * See ARCHITECTURE.md "Movement modes" for the hookup.
 */
export { AnchorPoints, findAimedAnchor, findAnchor, findZipTarget, scoreAnchor, treeAnchorPoints, type Anchor } from './anchors';
export type { ModeContext, ModeInput, MovementMode, PlayerState, PlayerStateSource, RayHit } from './contracts';
export { SwingFx } from './fx';
export { SwingMode, type CameraHints, type SwingAnim, type SwingFxSink, type SwingOptions, type SwingPhase } from './mode';
export { SWING } from './tuning';
export { RemoteWebs, decodeSwingAnim, encodeSwingAnim } from './remote';

/** The bit of the D1 player controller the swing needs (duck-typed). */
export interface ModeHost {
  registerMode(mode: MovementMode): void;
  setMode(id: string | null): void;
}

export interface CreateSwingOptions extends Omit<SwingOptions, 'fx' | 'points'> {
  /** the rope / puff meshes go here (before the loader's warm-up, so their one program compiles up front) */
  scene: THREE.Scene;
  /** public/data/trees.json records: tall crowns become anchors */
  trees?: { x: number; y: number; z?: number; h?: number }[];
  /** registers the mode and switches back to walking (setMode(null)) on landing */
  host?: ModeHost;
}

export interface SwingInstall {
  mode: SwingMode;
  fx: SwingFx;
  dispose(): void;
}

/**
 * Creates the swing mode and its web renderer, registers it with the player controller and returns both.
 * Per frame, while walking (no mode active): `if (swing.mode.wants(ctx)) host.setMode('swing')`.
 * While it is active the controller calls mode.update(dt, ctx); read `mode.anim` for the avatar and
 * `mode.hints` for the third-person camera.
 */
export function createSwing(o: CreateSwingOptions): SwingInstall {
  const fx = new SwingFx();
  o.scene.add(fx.group);
  const points = o.trees?.length ? new AnchorPoints(treeAnchorPoints(o.trees)) : null;
  const host = o.host;
  const mode = new SwingMode({
    ...o,
    fx,
    points,
    onDone: () => { o.onDone?.(); host?.setMode(null); },
  });
  host?.registerMode(mode);
  return { mode, fx, dispose: () => fx.dispose() };
}
