/**
 * The race car's rear-view mirror: a wide strip at the top of the screen, in the driver's view only. (The chase camera has
 * none: a mirror belongs to the cockpit, that view is picked for a clean picture of the car, and so C is also its switch.)
 *
 * The picture is a second, small render of the scene (RenderPipeline.glance) from the car, looking back, into a target the
 * size of the strip. It is refreshed about 15 times a second and drawn over the finished frame every frame, turned left to
 * right, with the main picture's own exposure and grade. What keeps it cheap: few pixels, nothing small or far is
 * drawn, no shadow maps, no post passes, trees as cards, no people, grass or rain. It leaves the main view's state alone:
 * LODs, shadow tiles and draw batches are not advanced by it (src/render/sceneCull.ts).
 * The frame around it is an element (#car-mirror in src/style.css and src/ui/touch/touch.css), which also says where it is.
 */
import * as THREE from 'three';
import type { RenderPipeline } from '../render/pipeline';
import { DISPLAY, HDR, HEAD, pass, Quad, SANE, vec2 } from '../render/postPasses';
import type { Quality } from '../render/quality';
import { rearView } from '../render/rearView';
import { panels } from '../ui/panels';
import type { BuggyBody } from './physics';

/**
 * Per preset: ms between two pictures (at 45 fps every third frame, at 30 every second; never two frames running), the
 * smallest thing drawn (radius over distance; 0.007 is about a pixel and a half of the strip) and how far it sees (m).
 */
const LOOK: Record<Quality, { every: number; small: number; far: number }> = {
  low: { every: 70, small: 0.018, far: 300 }, medium: { every: 52, small: 0.015, far: 400 }, high: { every: 45, small: 0.012, far: 500 }, ultra: { every: 28, small: 0.004, far: 1500 },
};
/** degrees across, and how far it looks down: the road, and less sky */
const ACROSS = 58, DOWN = 2.2;
/** the glass in the car's frame: over the roll hoop, so nothing of the car itself is in the way */
const EYE = new THREE.Vector3(0, 1.2, 0.1);
/** children of the scene (or of its groups) that the mirror leaves out: too small for it, or drawn for the main camera only */
const LEAVE_OUT = new Set(['npc:people', 'plume', 'birds', 'Precipitation', 'grass-ring', 'plants:scatter', 'race-guide', 'feedback', 'swing-fx']);

const FRAG = /* glsl */ `${HEAD}
uniform sampler2D tColor;
uniform vec2 uSize, uAt;
uniform float uExposure;
out vec4 o;
${SANE}
${DISPLAY}
vec3 at( vec2 uv ) { vec3 c = sane( texture( tColor, uv ).rgb ) * uExposure; return c / ( 1.0 + max( c.r, max( c.g, c.b ) ) ); }
float luma( vec3 c ) { return dot( sqrt( c ), vec3( 0.299, 0.587, 0.114 ) ); }
void main() {
  vec2 uv = ( gl_FragCoord.xy - uAt ) / uSize;
  uv.x = 1.0 - uv.x;
  // edges smoothed as FXAA does it (its short version), on values squeezed into 0..1
  vec2 px = 1.0 / uSize;
  vec3 m = at( uv ), a = at( uv + vec2( -px.x, -px.y ) * 0.5 ), b = at( uv + vec2( px.x, -px.y ) * 0.5 ), c = at( uv + vec2( -px.x, px.y ) * 0.5 ), d = at( uv + px * 0.5 );
  vec4 l = vec4( luma( a ), luma( b ), luma( c ), luma( d ) );
  float k = luma( m ), lo = min( k, min( min( l.x, l.y ), min( l.z, l.w ) ) ), hi = max( k, max( max( l.x, l.y ), max( l.z, l.w ) ) );
  if ( hi - lo > 0.04 ) {
    vec2 dir = vec2( l.z + l.w - l.x - l.y, l.x + l.z - l.y - l.w );
    dir = clamp( dir / ( min( abs( dir.x ), abs( dir.y ) ) + max( ( l.x + l.y + l.z + l.w ) * 0.03, 0.008 ) ), -4.0, 4.0 ) * px;
    vec3 near = 0.5 * ( at( uv - dir / 6.0 ) + at( uv + dir / 6.0 ) ), wide = near * 0.5 + 0.25 * ( at( uv - dir * 0.5 ) + at( uv + dir * 0.5 ) );
    float w = luma( wide );
    m = w < lo || w > hi ? near : wide;
  }
  m /= max( 1.0 - max( m.r, max( m.g, m.b ) ), 1e-3 ) * uExposure;
  o = vec4( display( m, vec2( 0.5 ), uExposure ) * vec3( 0.95, 0.975, 0.985 ), 1.0 );
}`;
const GRADE = ['uContrast', 'uSaturation', 'uShadowTint', 'uHighlightTint', 'uLift', 'uTime'];

const _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _v = new THREE.Vector4(), _size = new THREE.Vector2();

export class Mirror {
  private el: HTMLElement | null = null;
  private target: THREE.WebGLRenderTarget | null = null;
  private readonly quad = new Quad();
  private readonly glass = pass('car-mirror', FRAG, {
    tColor: { value: null }, uSize: vec2(), uAt: vec2(), uExposure: { value: 1 }, uOutput: { value: 1 }, uGrade: { value: 1 }, uVignette: { value: 0 },
    ...Object.fromEntries(GRADE.map((k) => [k, { value: k.endsWith('Tint') ? new THREE.Vector3() : 0 }])),
  });
  private readonly out: THREE.Object3D[] = [];
  private last = 0;
  private before = 0;
  private frame = 16;
  private children = 0;
  private own: THREE.Object3D | null = null;
  private readonly off = typeof location !== 'undefined' && new URLSearchParams(location.search).has('nohud');
  /** false: no mirror (comparison) */
  enabled = true;
  /** pictures drawn so far */
  pictures = 0;

  constructor(private readonly scene: THREE.Scene) {}

  get on() { return rearView.on; }

  /** Once a frame, before what asks rearView: the car being driven from its seat, or null. */
  update(body: BuggyBody | null, own: THREE.Object3D | null) {
    const on = this.enabled && body !== null && !this.off && !panels.any();
    if (on !== rearView.on) this.show(on);
    if (!on) return;
    this.own = own;
    const c = rearView.camera;
    c.position.copy(EYE).applyQuaternion(body!.quaternion).add(body!.pos);
    c.quaternion.copy(body!.quaternion).multiply(_q.setFromEuler(_e.set(-DOWN * THREE.MathUtils.DEG2RAD, Math.PI, 0, 'YXZ')));
    rearView.aim();
  }

  private show(on: boolean) {
    rearView.on = on;
    if (!this.el) {
      this.el = document.createElement('div');
      this.el.id = 'car-mirror';
      document.body.append(this.el);
    }
    this.el.hidden = !on;
    document.documentElement.toggleAttribute('data-mirror', on); // (what else sits up there moves below it)
    this.last = this.children = 0;
  }

  /** what to leave out, looked up again when something came into the scene (the people load late) */
  private leaveOut() {
    if (this.children === this.scene.children.length && this.out.length) return;
    this.children = this.scene.children.length;
    this.out.length = 0;
    const find = (o: THREE.Object3D, deep: number) => {
      for (const c of o.children) if (LEAVE_OUT.has(c.name)) this.out.push(c); else if (deep && (c as THREE.Group).isGroup) find(c, deep - 1);
    };
    find(this.scene, 2);
  }

  /** The loader: its program, before the first drive. */
  warm(renderer: THREE.WebGLRenderer) {
    renderer.compile(new THREE.Mesh(new THREE.PlaneGeometry(), this.glass), rearView.camera);
  }

  /** Last thing in a frame (RenderPipeline.over). */
  readonly draw = (p: RenderPipeline, r: THREE.WebGLRenderer) => {
    if (!rearView.on) return;
    // (every frame: whatever moved the strip this frame, the picture is in it)
    const b = this.el!.getBoundingClientRect(), edge = this.el!.clientLeft, w = b.width - 2 * edge, h = b.height - 2 * edge;
    if (w < 8 || h < 8) return;
    const pr = r.getPixelRatio(), W = Math.round(w * pr), H = Math.round(h * pr), had = r.getRenderTarget(), auto = r.autoClear;
    const look = LOOK[p.quality], now = performance.now(), dt = Math.min(200, now - this.before);
    this.before = now;
    this.frame += (dt - this.frame) * 0.1;
    if (!this.target || this.target.width !== W || this.target.height !== H) this.resize(W, H);
    if (now - this.last > Math.max(look.every, this.frame * 1.6)) {
      this.last = now;
      if (rearView.camera.far !== look.far) { rearView.camera.far = look.far; rearView.camera.updateProjectionMatrix(); }
      this.look(p, look.small);
    }

    const u = this.glass.uniforms, y = r.getSize(_size).y - b.bottom + edge, x = b.left + edge, grade = p.grade;
    for (const k of GRADE) u[k].value = grade[k].value;
    u.tColor.value = this.target!.texture;
    u.uExposure.value = r.toneMappingExposure;
    r.getViewport(_v);
    r.autoClear = false;
    r.setRenderTarget(null);
    r.setViewport(x, y, w, h);
    (u.uAt.value as THREE.Vector2).set(Math.round(x * pr), Math.round(y * pr));
    (u.uSize.value as THREE.Vector2).set(W, H);
    this.quad.draw(r, this.glass, null);
    r.setViewport(_v);
    r.autoClear = auto;
    r.setRenderTarget(had);
  };

  private look(p: RenderPipeline, small: number) {
    this.leaveOut();
    const gone = [...this.out, ...(this.own ? [this.own] : [])].filter((o) => o.visible);
    for (const o of gone) o.visible = false;
    try { p.glance(rearView.camera, this.target!, small); } finally { for (const o of gone) o.visible = true; }
    this.pictures++;
  }

  private resize(W: number, H: number) {
    this.target?.dispose();
    this.target = new THREE.WebGLRenderTarget(W, H, { ...HDR, generateMipmaps: false });
    this.target.texture.name = 'cm.mirror';
    const c = rearView.camera, half = Math.tan(ACROSS / 2 * THREE.MathUtils.DEG2RAD);
    c.aspect = W / H;
    c.fov = 2 * Math.atan(half / c.aspect) * THREE.MathUtils.RAD2DEG;
    c.updateProjectionMatrix();
    this.last = 0;
  }

  dispose() {
    if (rearView.on) this.show(false);
    this.el?.remove();
    this.target?.dispose();
    this.glass.dispose();
  }
}
