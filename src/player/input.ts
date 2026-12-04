import type { ModeInput } from './modes';

/**
 * Keyboard + mouse state → ModeInput (yaw / pitch are filled in by the controller from the camera).
 * The on-screen touch controls (src/ui/touch) feed this same path: their buttons send key and mouse events, and their
 * thumbstick writes `stick`, an analog axis added to the keys.
 */
export class KeyboardInput {
  readonly keys = new Set<string>();
  /** analog thumbstick (touch): -1..1 per axis, added to the keys and clamped; sprint ORs with Shift */
  readonly stick = { forward: 0, right: 0, sprint: false };
  private fire = false;
  private altFire = false;
  /** set on keydown of Space, consumed by the controller (jump buffering) */
  jumpPressed = false;

  constructor() {
    addEventListener('keydown', (e) => {
      if (e.code === 'Space' && !this.keys.has('Space')) this.jumpPressed = true;
      this.keys.add(e.code);
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.clear());
    addEventListener('mousedown', (e) => { if (e.button === 0) this.fire = true; else if (e.button === 2) this.altFire = true; });
    addEventListener('mouseup', (e) => { if (e.button === 0) this.fire = false; else if (e.button === 2) this.altFire = false; });
  }

  /** forget every held key and button (focus lost, pointer unlocked: their keyup may never arrive) */
  clear() {
    this.keys.clear();
    this.fire = this.altFire = false;
    this.jumpPressed = false;
    this.stick.forward = this.stick.right = 0;
    this.stick.sprint = false;
  }

  get crouch() { return this.keys.has('KeyC') || this.keys.has('ControlLeft') || this.keys.has('ControlRight'); }

  read(out: ModeInput): ModeInput {
    const k = this.keys, st = this.stick;
    out.forward = clamp1((k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0) + st.forward);
    out.right = clamp1((k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0) + st.right);
    out.up = (k.has('Space') ? 1 : 0) - (this.crouch ? 1 : 0);
    out.jump = k.has('Space');
    out.sprint = k.has('ShiftLeft') || k.has('ShiftRight') || st.sprint;
    out.fire = this.fire;
    out.altFire = this.altFire;
    out.interact = k.has('KeyE');
    return out;
  }
}

const clamp1 = (v: number) => (v > 1 ? 1 : v < -1 ? -1 : v);

export function emptyInput(): ModeInput {
  return { forward: 0, right: 0, up: 0, jump: false, sprint: false, fire: false, altFire: false, interact: false, yaw: 0, pitch: 0 };
}
