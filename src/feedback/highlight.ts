import * as THREE from 'three';
import type { Overlay } from './pick';

/**
 * Everything the feedback tool draws, under one `feedback` group added to the scene on first use:
 *   - the highlight of the picked thing (translucent overlay of its triangles + a bounding box that shows
 *     through walls), present only while a tag is being written or reviewed
 *   - tag markers: one InstancedMesh (one draw) of small diamonds above the saved tags, shown only while the
 *     list panel is open unless "markers always" is on
 * Nothing casts shadows, nothing collides, and the group stays out of the per-frame matrix update
 * (matrixWorldAutoUpdate = false; world matrices are composed here when content changes).
 * When idle (no highlight, markers hidden) the group is empty or invisible: no draws, no per-frame work.
 */

const HIGHLIGHT = 0xff2fb4;
const MARKER = 0x19e3ff;

export class FeedbackLayer {
  readonly group = new THREE.Group();
  private readonly fill = new THREE.MeshBasicMaterial({
    color: HIGHLIGHT, transparent: true, opacity: 0.45, depthWrite: false, side: THREE.DoubleSide, fog: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, toneMapped: false,
  });
  private readonly line = new THREE.LineBasicMaterial({ color: HIGHLIGHT, depthTest: false, transparent: true, fog: false, toneMapped: false });
  private readonly markerMat = new THREE.MeshBasicMaterial({ color: MARKER, fog: false, toneMapped: false });
  private readonly markerGeo = new THREE.OctahedronGeometry(0.22, 0).scale(1, 1.6, 1);
  private highlight: THREE.Object3D[] = [];
  private markers: THREE.InstancedMesh | null = null;
  private attached = false;

  constructor(private readonly scene: THREE.Scene, private readonly renderer?: THREE.WebGLRenderer, private readonly camera?: THREE.Camera) {
    this.group.name = 'feedback';
    this.group.matrixAutoUpdate = false;
    this.group.matrixWorldAutoUpdate = false;
    this.group.userData.collider = false;
    this.fill.name = 'feedback:highlight';
    this.line.name = 'feedback:box';
    this.markerMat.name = 'feedback:marker';
  }

  /** add the group to the scene (first use only) */
  private attach() {
    if (this.attached) return;
    this.attached = true;
    this.scene.add(this.group);
    this.changed();
  }

  /** compile new programs now (no-op once cached); they are only ever needed after the first pin */
  private compile(obj: THREE.Object3D) {
    if (!this.renderer || !this.camera) return;
    try { this.renderer.compile(obj, this.camera, this.scene); } catch { /* compiles on first draw instead */ }
  }

  private changed() {
    this.group.updateMatrixWorld(true);
    dispatchEvent(new CustomEvent('cmusim:scene-changed', { detail: { source: 'feedback' } }));
  }

  /** Show the overlay triangles and the box of a pick (replaces any previous highlight). */
  show(overlays: Overlay[], box: THREE.Box3 | null) {
    this.attach();
    this.clearObjects();
    for (const o of overlays) {
      const m = new THREE.Mesh(o.geometry, this.fill);
      m.name = 'feedback:highlight';
      m.matrixAutoUpdate = false;
      m.matrix.copy(o.matrix);
      m.renderOrder = 998;
      m.frustumCulled = false;
      m.userData.collider = false;
      this.group.add(m);
      this.highlight.push(m);
    }
    if (box && !box.isEmpty()) {
      const b = box.clone().expandByScalar(0.05);
      const helper = new THREE.Box3Helper(b, HIGHLIGHT);
      (helper.material as THREE.Material).dispose();
      helper.material = this.line;
      helper.name = 'feedback:box';
      helper.renderOrder = 999;
      helper.updateMatrixWorld(true);
      helper.matrixAutoUpdate = false;
      this.group.add(helper);
      this.highlight.push(helper);
    }
    this.compile(this.group);
    this.changed();
  }

  /** remove the highlight (shared geometry stays with its owner; geometry built for the overlay is freed) */
  clear() {
    if (!this.highlight.length) return;
    this.clearObjects();
    this.changed();
  }

  private clearObjects() {
    for (const o of this.highlight) {
      this.group.remove(o);
      const g = (o as THREE.Mesh).geometry;
      if (g && (g.userData.feedbackOwned || o instanceof THREE.Box3Helper)) g.dispose();
    }
    this.highlight = [];
  }

  /** Rebuild the marker instances (three.js positions of saved tags) and set their visibility. */
  setMarkers(points: THREE.Vector3[], visible: boolean) {
    if (!points.length && !this.markers) return;
    this.attach();
    if (!this.markers || this.markers.instanceMatrix.count < points.length) {
      if (this.markers) { this.group.remove(this.markers); this.markers.dispose(); }
      this.markers = new THREE.InstancedMesh(this.markerGeo, this.markerMat, Math.max(16, points.length * 2));
      this.markers.name = 'feedback:markers';
      this.markers.matrixAutoUpdate = false;
      this.markers.frustumCulled = false;
      this.markers.userData.collider = false;
      this.group.add(this.markers);
    }
    const m = new THREE.Matrix4();
    points.forEach((p, i) => this.markers!.setMatrixAt(i, m.makeTranslation(p.x, p.y + 0.6, p.z)));
    this.markers.count = points.length;
    this.markers.instanceMatrix.needsUpdate = true;
    this.markers.visible = visible && points.length > 0;
    if (this.markers.visible) this.compile(this.markers);
    this.changed();
  }

  setMarkersVisible(visible: boolean) {
    if (!this.markers) return;
    const v = visible && this.markers.count > 0;
    if (v === this.markers.visible) return;
    this.markers.visible = v;
    if (v) this.compile(this.markers);
  }
}
