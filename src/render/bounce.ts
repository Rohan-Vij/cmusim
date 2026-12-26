import * as THREE from 'three';
import { env } from '../env';
import { composeLit, sunMix } from './bounceGrid';
import { bounceLight } from './bounceLight';
import type { LoadedBounce } from './bounceLoad';
import { getShadingDetail, renderUniforms } from './materials';

/**
 * The baked bounced light at runtime (docs/BOUNCE_LIGHT.md), its own chunk, imported after the first frames. The grid
 * is fetched and unpacked in a worker, uploaded one slice per frame and faded in. Weather, season, night and lightning are
 * uniforms. Only the sun's direction is in a texture: once it has moved TURN, the coarse set is blended again for the new place,
 * CHUNK probes or ROWS rows of upload a frame.
 */
const FADE = 2.5; // s
/** cosine of the turn (1.2 degrees, about 5 minutes) after which the sun's bounce is blended again */
const TURN = Math.cos(1.2 * Math.PI / 180);
const CHUNK = 450; // (some 0.02 ms; all of them in about 650 frames, uploads included)
const ROWS = 32;   // rows of a slice sent at once, in a frame of their own

export class BounceLighting {
  /** 'off' until something needs it (low has none), then 'loading', 'uploading', 'on', or 'failed' */
  state: 'off' | 'loading' | 'uploading' | 'on' | 'failed' = 'off';
  /** strength on top of the fade (0..1, for comparisons) */
  amount = 1;
  /** times the sun's bounce was blended */
  blends = 0;
  private g: LoadedBounce | null = null;
  private visSrc: THREE.Data3DTexture | null = null;
  private litSrc: THREE.Data3DTexture | null = null;
  private vis: THREE.Data3DTexture | null = null;
  private lit: THREE.Data3DTexture | null = null;
  private slice = 0;
  private at = 0;   // probes worked out
  private sent = 0; // rows sent
  private readonly mean = [0, 0, 0, 0, 0]; // sums over the probes worked out: the four values, the weight
  private busy = false;
  private readonly sun = new THREE.Vector3(0, 0, 0);
  private mix = new Float32Array(1);
  private fade = 0;
  private readonly box = new THREE.Box3();
  private readonly to = new THREE.Vector3();

  constructor(private readonly renderer: THREE.WebGLRenderer, private readonly url = `${import.meta.env.BASE_URL}data/bounce.bin`) {}

  private load() {
    this.state = 'loading';
    const w = new Worker(new URL('./bounce.worker.ts', import.meta.url), { type: 'module' });
    const fail = (e: unknown) => { w.terminate(); this.state = 'failed'; console.warn('bounced light failed to load', e); };
    w.onerror = (e) => { e.preventDefault(); fail(e.message); };
    w.onmessage = ({ data }: MessageEvent<LoadedBounce | { error: string }>) => {
      if ('error' in data) { fail(data.error); return; }
      w.terminate();
      this.g = data;
      const { h } = data.data;
      const src = (px: Uint8Array<ArrayBuffer>, x: number, z: number, n: number) => { const t = new THREE.Data3DTexture(px, x, z, n); t.format = THREE.RGBAFormat; t.unpackAlignment = 4; return t; };
      const dst = (name: string, x: number, z: number, n: number) => {
        const t = src(null as never, x, z, n);
        t.name = name;
        t.magFilter = t.minFilter = THREE.LinearFilter;
        t.source.dataReady = false; // storage only: the slices come one by one
        t.needsUpdate = true;
        this.renderer.initTexture(t);
        return t;
      };
      this.visSrc = src(data.vis, h.nx, h.nz, h.layers + 1);
      this.litSrc = src(new Uint8Array(h.lx * h.lz * h.layers * 4), h.lx, h.lz, h.layers);
      this.vis = dst('cm-bounce-vis', h.nx, h.nz, h.layers + 1);
      this.lit = dst('cm-bounce-lit', h.lx, h.lz, h.layers);
      this.mix = new Float32Array(h.sun.basis.length + 1);
      renderUniforms.uBncBox.value.set(h.x0, h.z0, 1 / (h.nx * h.cell), 1 / (h.nz * h.cell));
      this.state = 'uploading';
    };
    w.postMessage(new URL(this.url, location.href).href);
  }

  private put(src: THREE.Data3DTexture, dst: THREE.Data3DTexture, slice: number, y0 = 0, y1 = Infinity) {
    const i = src.image as { width: number; height: number };
    this.box.min.set(0, y0, slice);
    this.box.max.set(i.width, Math.min(y1, i.height), slice + 1);
    this.renderer.copyTextureToTexture(src, dst, this.box, this.to.set(0, y0, slice));
  }

  /** One step of the sun's blend: some probes worked out, or a finished band of rows sent to the GPU. */
  private blend(film: boolean) {
    const { h } = this.g!.data, n = h.lx * h.lz, all = n * h.layers;
    do {
      const slice = Math.floor(this.sent / h.lz), y = this.sent % h.lz, y1 = Math.min(y + ROWS, h.lz), need = slice * n + y1 * h.lx;
      if (this.at < need) {
        const end = film ? all : Math.min(this.at + CHUNK, need);
        const px = (this.litSrc!.image as { data: Uint8Array }).data, m = this.mean;
        composeLit(this.g!.data as never, this.mix, px, this.at, end);
        // every 8th probe is plenty for the mean; the more it gets back, the nearer it stands to walls
        for (let o = this.at * 4; o < end * 4; o += 32) { const w = px[o]; m[0] += w * w; m[1] += w * px[o + 1]; m[2] += w * px[o + 2]; m[3] += w * px[o + 3]; m[4] += w; }
        this.at = end;
      } else {
        this.put(this.litSrc!, this.lit!, slice, y, y1);
        this.sent += y1 - y;
      }
    } while (film && this.sent < h.lz * h.layers);
    if (this.sent === h.lz * h.layers) {
      const m = this.mean, k = 1 / (255 * Math.max(m[4], 1));
      renderUniforms.uBncMean.value.set(m[0] * k, m[1] * k, m[2] * k, m[3] * k);
      this.busy = false;
      this.blends++;
    }
  }

  /** Per frame, after the pipeline has placed its key light: `dir` toward it, its colour and intensity. */
  update(dt: number, dir: THREE.Vector3, colour: THREE.Color, intensity: number) {
    const k = renderUniforms.uBncK.value;
    if (this.state === 'off') { if (getShadingDetail() > 0) this.load(); return; }
    if (!this.g) return;
    if (!this.busy && this.sun.dot(dir) < TURN) {
      this.sun.copy(dir);
      sunMix(this.g.data.h, dir.x, dir.y, dir.z, this.mix);
      this.at = this.sent = 0;
      this.mean.fill(0);
      this.busy = true;
    }
    const film = getShadingDetail() >= 3; // cinema: frames may be slow, but none may show a half-done step
    while (this.state === 'uploading' && this.slice <= this.g.data.h.layers) { this.put(this.visSrc!, this.vis!, this.slice++); if (!film) return; }
    if (this.busy) this.blend(film);
    if (this.state === 'uploading') {
      if (this.busy) return;
      renderUniforms.uBncVis.value = this.vis;
      renderUniforms.uBncLit.value = this.lit;
      this.g.vis = null as never; // it lives on the GPU now
      this.visSrc = null;
      this.state = 'on';
    }
    this.fade = film ? 1 : Math.min(1, this.fade + dt / FADE);
    const [min, step] = this.g.data.h.base;
    const L = bounceLight({
      sunColor: [colour.r, colour.g, colour.b], sunIntensity: intensity, skyColor: [env.skyColor.r, env.skyColor.g, env.skyColor.b], ambientIntensity: env.ambientIntensity,
      groundColor: [env.groundColor.r, env.groundColor.g, env.groundColor.b], snowCover: env.snowCover, wetness: env.wetness,
    });
    // by night the ambient light is a floor that keeps the campus readable: cover takes less of it away
    k.set(this.amount * this.fade * this.fade * (3 - 2 * this.fade) * (1 - 0.3 * env.night), L.white, min, step * 255);
    renderUniforms.uBncGround.value.fromArray(L.ground);
    renderUniforms.uBncSky.value.fromArray(L.sky);
    renderUniforms.uBncSun.value.fromArray(L.sun);
  }
}
