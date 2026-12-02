import * as THREE from 'three';
import { finalizeMaterial } from '../render/materials';

/**
 * Floating name tag: one canvas-texture quad per avatar (256 × 64 canvas, redrawn only when the name changes),
 * turned to face the camera each frame (a plain Mesh rather than THREE.Sprite, which three would otherwise pull
 * into the main chunk). Depth-tested, so walls and buildings hide it (no x-ray tags). Its world size grows with
 * distance so it stays readable (≈ constant screen height beyond ~8 m) and it hides beyond TAG_FAR m.
 * It compiles during the loader warm-up like the rest (the avatar shows every part on 'cmusim:warmup' begin).
 */
export const TAG_FAR = 40;
const W = 256, H = 64;
const FONT = 'VT323';

let quad: THREE.PlaneGeometry | null = null;
let fontAsked = false;
const waiting = new Set<NameTag>();

function askFont() {
  if (fontAsked || typeof document === 'undefined' || !document.fonts) return;
  fontAsked = true;
  void document.fonts.load(`40px ${FONT}`).then(() => {
    for (const t of waiting) t.redraw();
    waiting.clear();
  }).catch(() => { /* keep the fallback font */ });
}

export class NameTag {
  readonly mesh: THREE.Mesh;
  private readonly canvas: HTMLCanvasElement;
  private readonly texture: THREE.CanvasTexture;
  private name = '';
  private aspect = 4;

  constructor(name = '') {
    this.canvas = document.createElement('canvas');
    this.canvas.width = W;
    this.canvas.height = H;
    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.minFilter = THREE.LinearMipmapLinearFilter;
    this.texture.anisotropy = 2;
    const mat = finalizeMaterial(new THREE.MeshBasicMaterial({
      map: this.texture, transparent: true, depthTest: true, depthWrite: false, fog: false, toneMapped: false,
    }), 'emissive');
    // unit quad with its bottom edge at the origin
    quad ??= new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
    this.mesh = new THREE.Mesh(quad, mat);
    this.mesh.name = 'avatar:tag';
    this.mesh.renderOrder = 10;
    this.mesh.castShadow = false;
    this.mesh.receiveShadow = false;
    this.mesh.userData.collider = false;
    this.mesh.raycast = () => { /* never picked */ };
    this.set(name);
    askFont();
    waiting.add(this);
  }

  get text() { return this.name; }

  set(name: string) {
    this.name = name;
    this.redraw();
  }

  redraw() {
    const ctx = this.canvas.getContext('2d');
    if (!ctx) return;
    const name = this.name || ' ';
    ctx.clearRect(0, 0, W, H);
    ctx.font = `40px ${FONT}, ui-monospace, Consolas, monospace`;
    const tw = Math.min(W - 28, ctx.measureText(name).width);
    const bw = Math.max(64, tw + 28);
    const x0 = (W - bw) / 2;
    // terminal pill: near-black panel, cardinal edge, phosphor text
    ctx.fillStyle = 'rgba(14, 4, 6, 0.78)';
    roundRect(ctx, x0, 8, bw, 48, 8);
    ctx.fill();
    ctx.strokeStyle = 'rgba(196, 18, 48, 0.95)';
    ctx.lineWidth = 3;
    roundRect(ctx, x0 + 1.5, 9.5, bw - 3, 45, 7);
    ctx.stroke();
    ctx.fillStyle = '#ffe9ec';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(name, W / 2, 33, W - 28);
    this.aspect = W / H;
    this.texture.needsUpdate = true;
  }

  /**
   * Place above a head at (x, headY, z) in the parent's frame (which must not rotate), facing the camera
   * (`camQuat`: its world quaternion), for a camera `dist` metres away; hides beyond TAG_FAR.
   */
  place(x: number, headY: number, z: number, dist: number, show: boolean, camQuat?: THREE.Quaternion) {
    const s = this.mesh;
    s.visible = show && this.name.length > 0 && dist < TAG_FAR;
    if (!s.visible) return;
    const h = Math.min(0.9, Math.max(0.16, dist * 0.024));
    s.scale.set(h * this.aspect, h, 1);
    s.position.set(x, headY + 0.12, z);
    if (camQuat) s.quaternion.copy(camQuat);
  }

  dispose() {
    waiting.delete(this);
    this.texture.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.removeFromParent();
  }
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
