import * as THREE from 'three';

/**
 * A small skeletal clip player (in place of THREE.AnimationMixer, which would pull ~15 kB of three's animation
 * system into the main chunk: three is one module, so whatever any lazy chunk uses of it lands in main). Plays
 * the glTF clips' quaternion and position tracks on the bones of one skeleton, with per-clip weights blended like
 * three's PropertyMixer (running slerp / weighted sum). Scale tracks are ignored (the rig never scales; the avatar
 * scales the head itself in first person). Uses the tracks' own interpolants (GLTFLoader already ships them).
 * Allocation-free per frame.
 */
interface Channel {
  bone: THREE.Bone;
  kind: 'quaternion' | 'position';
  interpolant: THREE.Interpolant;
}

export class ClipState {
  time = 0;
  timeScale = 1;
  weight = 0;
  readonly duration: number;
  readonly channels: Channel[] = [];
  readonly name: string;
  readonly loop: boolean;

  constructor(name: string, clip: THREE.AnimationClip, bones: Map<string, THREE.Bone>, loop: boolean) {
    this.name = name;
    this.loop = loop;
    this.duration = clip.duration;
    for (const track of clip.tracks) {
      const dot = track.name.lastIndexOf('.');
      const node = track.name.slice(0, dot), prop = track.name.slice(dot + 1);
      const bone = bones.get(node);
      if (!bone || (prop !== 'quaternion' && prop !== 'position')) continue;
      // createInterpolant is assigned per track by setInterpolation() (missing from the typings)
      const make = (track as unknown as { createInterpolant(): THREE.Interpolant }).createInterpolant;
      this.channels.push({ bone, kind: prop, interpolant: make.call(track) });
    }
  }

  advance(dt: number) {
    this.time += dt * this.timeScale;
    if (this.loop) {
      this.time %= this.duration;
      if (this.time < 0) this.time += this.duration;
    } else if (this.time > this.duration) {
      this.time = this.duration;
    }
  }

  /** normalized phase 0..1 */
  get phase() { return this.duration > 0 ? this.time / this.duration : 0; }
  set phase(p: number) { this.time = p * this.duration; }
}

const _q = new THREE.Quaternion();

export class ClipPlayer {
  readonly clips = new Map<string, ClipState>();
  /** the same clips as an array (iterated per frame without an iterator object) */
  readonly list: ClipState[] = [];
  private readonly bones: THREE.Bone[] = [];
  private readonly restQ: THREE.Quaternion[] = [];
  private readonly restP: THREE.Vector3[] = [];
  /** accumulated weight per bone (quaternion, position) this frame */
  private readonly wq: Float32Array;
  private readonly wp: Float32Array;
  private readonly index = new Map<THREE.Bone, number>();

  constructor(root: THREE.Object3D, clips: Iterable<THREE.AnimationClip>, once: Set<string> = new Set()) {
    const byName = new Map<string, THREE.Bone>();
    root.traverse((o) => {
      const b = o as THREE.Bone;
      if (!b.isBone) return;
      // track names are sanitized node names (PropertyBinding strips '.', '[', ']' ...)
      byName.set(THREE.PropertyBinding.sanitizeNodeName(b.name), b);
      byName.set(b.name, b);
      this.index.set(b, this.bones.length);
      this.bones.push(b);
      this.restQ.push(b.quaternion.clone());
      this.restP.push(b.position.clone());
    });
    this.wq = new Float32Array(this.bones.length);
    this.wp = new Float32Array(this.bones.length);
    for (const c of clips) this.clips.set(c.name, new ClipState(c.name, c, byName, !once.has(c.name)));
    this.list.push(...this.clips.values());
  }

  get(name: string) { return this.clips.get(name); }

  /** Advance every weighted clip by dt and write the blended pose (rest pose where nothing is weighted). */
  update(dt: number) {
    const { bones, wq, wp } = this;
    wq.fill(0);
    wp.fill(0);
    for (let ci = 0; ci < this.list.length; ci++) {
      const c = this.list[ci];
      if (c.weight <= 0) continue;
      c.advance(dt);
      const w = c.weight;
      for (let k = 0; k < c.channels.length; k++) {
        const ch = c.channels[k];
        const i = this.index.get(ch.bone)!;
        const v = ch.interpolant.evaluate(c.time) as unknown as ArrayLike<number>;
        if (ch.kind === 'quaternion') {
          _q.set(v[0], v[1], v[2], v[3]);
          const acc = wq[i] + w;
          if (wq[i] === 0) ch.bone.quaternion.copy(_q);
          else ch.bone.quaternion.slerp(_q, w / acc);
          wq[i] = acc;
        } else {
          const p = ch.bone.position;
          if (wp[i] === 0) p.set(v[0] * w, v[1] * w, v[2] * w);
          else p.set(p.x + v[0] * w, p.y + v[1] * w, p.z + v[2] * w);
          wp[i] += w;
        }
      }
    }
    for (let i = 0; i < bones.length; i++) {
      const b = bones[i];
      if (wq[i] === 0) b.quaternion.copy(this.restQ[i]);
      else if (wq[i] < 1) b.quaternion.slerp(this.restQ[i], 1 - wq[i]); // fade toward rest when under-weighted
      if (wp[i] === 0) b.position.copy(this.restP[i]);
      else {
        b.position.divideScalar(wp[i]);
        if (wp[i] < 1) b.position.lerp(this.restP[i], 1 - wp[i]);
      }
    }
  }
}
