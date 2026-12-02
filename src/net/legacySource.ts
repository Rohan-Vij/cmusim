import * as THREE from 'three';
import type { PlayerState, PlayerStateSource } from './playerState';

/**
 * PlayerStateSource for the current first-person controller (src/player.ts `Player`: `feet`, `fly`), until
 * the walking package's controller (which implements getState() itself) lands. Velocity is the smoothed
 * position change between calls, heading / pitch come from the camera (YXZ yaw / pitch).
 * Duck-typed, so it compiles whatever shape the controller has.
 */
export function legacyPlayerSource(player: { feet: THREE.Vector3; fly?: boolean }, camera: THREE.Camera): PlayerStateSource {
  const state: PlayerState = {
    position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, pitch: 0,
    grounded: true, mode: 'walk', speed: 0,
  };
  const last = new THREE.Vector3().copy(player.feet);
  const euler = new THREE.Euler(0, 0, 0, 'YXZ');
  const v = new THREE.Vector3();
  let lastAt = performance.now();
  return {
    getState() {
      const now = performance.now();
      const dt = (now - lastAt) / 1000;
      if (dt > 0.005) {
        v.subVectors(player.feet, last).divideScalar(dt);
        // a jump of > 40 m between calls is a teleport, not a velocity
        if (v.lengthSq() * dt * dt > 1600) v.set(0, 0, 0);
        state.velocity.lerp(v, Math.min(1, dt * 8));
        if (state.velocity.lengthSq() < 1e-4) state.velocity.set(0, 0, 0);
        last.copy(player.feet);
        lastAt = now;
      }
      state.position.copy(player.feet);
      euler.setFromQuaternion(camera.quaternion, 'YXZ');
      state.heading = euler.y;
      state.pitch = euler.x;
      state.mode = player.fly ? 'fly' : 'walk';
      state.grounded = !player.fly && Math.abs(state.velocity.y) < 0.5;
      state.speed = Math.hypot(state.velocity.x, state.velocity.z);
      return state;
    },
  };
}
