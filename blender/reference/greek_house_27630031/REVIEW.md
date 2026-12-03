# Greek Quad house way/27630031 (Delta Delta Delta & Alpha Chi Omega): review

Independent review pass, 2026-12-03, by an agent that did not build the model. It replaces the earlier self-review,
whose findings and fixes are kept at the end. Nothing in the .blend was changed: every Blender run was `-b` with no
`save_mainfile`.

Evidence:
- `node scripts/hero.mjs verify greek_house_27630031` and `stats` on the current .blend (09:16). A plain `verify`
  fails the IoU gate (0.818) and rewrites `hero/verify.json` without the waiver, so it was re-run straight away with
  `--accept-iou` and the original reason. `verify.json` has `ok: true` and `iou_waiver` again.
- Fresh WORKBENCH renders of the current .blend: `renders/review/indep/` (top, 8 obliques, 9 eye-level views, all
  from `renders/review/multi.py`), and `renders/review/indep/cull/` (5 of those views with backface culling, to find
  flipped normals).
- `renders/review/indep/probe.py`: material values, plus each mesh island's lowest vertices against the DEM (to find
  floating parts).
- Lidar on the mid roof (`src/zgrid.py 279 291 129 137 0.5 28.55`).
- Google imagery, looked at but never saved or traced, in one `render-lock.mjs` slot: Street View from the front lot
  (40.44490, -79.94194, heading 23, Nov 2020), Street View from Morewood Pl (40.44499, -79.94143, heading 280,
  Nov 2020), satellite top-down, and a Google 3D oblique from the NNE (heading 200).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.02 m, p95 0.08 m over 271 cells, bias +0.01. The 15 worst cells (0.3-0.5 m) are the 1 m DSM blurring two small roof vents at u 281.5-282.5 / 285.5-286.5, v 134 (lidar z 28.97-28.99), and both vents are modelled. Chimney top 29.88 against lidar p50 29.80. |
| Massing | 5 | Matches satellite and Google 3D: the long bar with end bays stepped forward, the front chimney, the rear block in the middle of the N side with its wider N part, the two roof fans with white ducts running to the front coping at the end bays, two mid-roof vents, and the brick lean-tos at both ends. |
| S front (lot) | 5 | Matches Street View window for window. Upper floors have 1 + pair + 1 per half, with the last window tight against the chimney. The 1st floor has 3 plus a narrow window behind each round exhaust cap. The end bays have stair windows at the half-landings. Basement windows and louvres, 6 window AC units, the two white masts with meter boxes, the dark conduit at the chimney's E edge and the thin dark coping are all there. |
| E side (Morewood Pl) | 4 | The end wall is blank with two small windows (3rd: 26.75-27.70, pano reads about 26.9-27.95; 2nd: 24.05-25.10, pano about 24.0-25.2) at about 36-40 % of the wall from the S. The E lean-to has its timber gate at the N end of its E face and the brick screen wall continues N from it, which confirms the earlier fix. The rear neck's E face has cream panels with one AC window per floor over a dark storefront, and the N block has its full-height stair glass strip, canopy and glazed door. The entrance step floats and the real handrails are missing (defect 1). |
| N side (quad) | 3 | Google 3D from the NNE confirms the cream main-bar N face E of the rear block, with 2 window columns. Tree crowns hide the rear N face and the W recess, so the 3 window columns on 3 floors there are assumed. |
| W side | 3 | Only the edge of the front pano. The W lean-to with its red mono-pitch roof and white door is there, but the door is about 2 m too far W (defect 2). The W end wall mirrors the E one, which is assumed. |
| Roofs | 4 | Grey membrane, two fan boxes with hoods and white ducts, chimney cap, the two vents, copings on every edge. The dark streaking on the real membrane is a texture, not geometry. |
| Ground contact | 4 | Every wall skin runs below the DEM, and the backface-culled renders show no holes. One visible float: the E entrance step (defect 1). The W lean-to door sits up to 0.21 m above grade at one corner (defect 2). |
| Model quality (web) | 4 | 3,832 tris (budget 60k), 47 objects, 8 materials packed to 8 meshes, 140 KB. Glass is only `MAT_GlassDark`. SHADOW 156 / 3,000 from 13 closed massing boxes with 0 non-manifold edges. COLLIDER 2,856 / 16,000. Detail has `cm_collide = 0`. No flipped normals. The only coplanar overlaps left are same-material ones (copings at corners, massing roofs at 28.42), which can't be seen. There are no `SIGN_` panels: no lettering is readable on the building in Street View, which is correct. |

## Lidar metrics (`hero.mjs verify`, with the vegetation waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | <= 0.15 ✔ |
| roof_residual_p95_abs | 0.08 m | <= 1.0 ✔ |
| iou_lidar_tolerant | 0.818 | >= 0.95 gate ✘ (waived), >= 0.97 target ✘ |
| cells lidar-only > 1 m | 146 | all vegetation |
| cells model-only > 1 m | 2 | the E lean-to, real (target 0 ✘, explained) |

The waiver holds. The lidar-only cells sit in the ring outside the footprint, under the two big crowns off the NW and
NE corners of the rear block. The satellite and the 3D oblique both show those crowns covering the N side, and
`audit.py` already classified the cells (116 multi-return crowns, 22 dense crown, 7 DSM-only, 1 low). The 2
model-only cells are the outer half of the E lean-to. It is 1.8-2.4 m tall, below the 2.5 m structure mask, and
clearly visible in the Morewood Pl pano.

## Prioritized defects

No HIGH defects. Nothing is mis-scaled or missing at the building scale, and the front matches Street View.

### MEDIUM

**1. The E entrance step floats, and the real steps and handrails are missing.**
- **Where:** `F_RearE_E_skin`, the step island in front of the N block's E glazed door. Centre u 291.61, v 145.25
  (world about 325.5, 12.4), z 18.23-18.55 (0.32 m thick). The grade along that face falls from 18.66 (N) to 17.69
  (S), so the step's underside is up to 0.38 m above the DEM at its S end. The view `indep/e_plaza.png` shows it as
  a hanging slab.
- **Evidence:** the Morewood Pl pano (heading 280) shows steps with steel handrails rising from the plaza to the
  canopy-covered entrance. NOTES.md (Site) says the same.
- **Fix:** in `src/facades.py`, make the step a solid block from DEM - 0.2 (about 17.5) up to the threshold 18.55,
  shaped as 2-3 risers (about 0.17 m each) stepping down E/S onto the plaza. Add two steel handrails (about 0.04 m
  bars at +0.9 m, `MAT_MetalDark`) in `_TRIM_DETAIL` with `cm_collide = 0`. Keep the block colliding.

### LOW

**2. The W lean-to's white door is about 2 m too far W and sits slightly above grade.**
- **Where:** `F_Roof_detail`, the door island on the S face of `M_Shed_W` at u 265.0-266.0, v 125.78,
  z 16.89-18.94. Its bottom is up to 0.21 m above the DEM at one corner.
- **Evidence:** the front-lot pano (heading 23) shows the door at the lean-to's E end, right against the W bay's
  corner, with plain brick W of it.
- **Fix:** move the door to u 267.0-268.0 and drop its bottom to the local DEM - 0.02. Lower ground there is about
  17.2.

**3. Small wall and site items seen in Street View are not modelled.**
- **Where / what:** about three ground-standing AC condenser boxes against the basement wall on the front lot (about
  u 279 and u 289-291, v 125.0-125.8, 0.9 m tall). The wall light over the E lean-to on the E end wall (about
  u 299.5, v 128.3, z 20.5). A white blank panel in one E-half 1st-floor window (about u 292.9).
- **Fix:** optional. The condensers can be `MAT_MetalPanel` boxes in `_TRIM_DETAIL` (`cm_collide = 0`). The rest
  are not worth triangles.

**4. The brick reads pink-brown, while the real brick is orange-red.**
- **Where:** `MAT_BrickRed`, base (0.45, 0.20, 0.15) linear. That is about sRGB #B37A6B. Street View shows a more
  saturated orange-red common bond.
- **Fix:** none in this lane. The same name and value are shared by about 10 heroes (Alumni Hall, Boss, McGill,
  Henderson, Morewood E-Tower, the other Greek Quad houses...) and the runtime shares materials by name and colour.
  Retune them all in one palette pass if needed.

**5. Assumed elevations (kept from the self-review).** The rear N face (3 window columns × 3 floors) and the
W recess / W end wall are assumed or mirrored. Google 3D from the NNE shows only tree crowns there. Keep the
manifest note that says so. There is nothing to fix without imagery.

## Defects as JSON (for the export pass)

```json
[
  {"severity": "medium", "what": "E entrance step floats (underside up to 0.38 m above grade); real entrance has steps with steel handrails from the plaza", "where": "F_RearE_E_skin step island, u 291.61 v 145.25 (world ~325.5, 12.4), z 18.23-18.55", "fix": "solid 2-3 riser stair block from DEM-0.2 to 18.55 stepping down onto the plaza; two steel handrails in _TRIM_DETAIL, cm_collide=0"},
  {"severity": "low", "what": "W lean-to white door ~2 m too far W and up to 0.21 m above grade", "where": "F_Roof_detail door on S face of M_Shed_W, u 265.0-266.0, v 125.78, z 16.89-18.94", "fix": "move to u 267.0-268.0 against the W bay corner, bottom at local DEM-0.02"},
  {"severity": "low", "what": "ground AC condensers on the front lot, E end-wall light not modelled", "where": "front lot u ~279 and ~289-291, v 125.0-125.8; E wall u ~299.5 v ~128.3 z ~20.5", "fix": "optional MAT_MetalPanel boxes in _TRIM_DETAIL, cm_collide=0"},
  {"severity": "low", "what": "MAT_BrickRed reads pink-brown vs the real orange-red brick", "where": "MAT_BrickRed (0.45, 0.20, 0.15) shared by ~10 heroes", "fix": "none in this lane; global palette pass"},
  {"severity": "low", "what": "rear N face and W recess / W end wall assumed (trees, no Street View)", "where": "F_Rear_N, F_NorthW_N, F_NeckW_W, F_End_W", "fix": "none; keep the manifest note"}
]
```

## Earlier self-review (same day, kept for history)

The lane's own review found two defects, and both were fixed in `src/facades.py` before this pass:
- The E lean-to's timber gate was on its S face. It was moved to the E face at the N end (u 301.95, v 130.70-131.90),
  and the brick screen wall `F_ShedE_screen` (`_FACADE_E`, colliding) was added N of it. This review confirmed it
  against the Morewood Pl pano.
- Brick sills sat coplanar with the cream reveal floors, and door steps with the brick reveal floors (5 mm). The
  sill and step tops were lifted +0.02 m. This review found no cross-material coplanar faces left.

After those fixes the model was 47 mesh objects and 3,832 tris, and verify was unchanged. The glb and manifest
(09:18) were exported after the last .blend save (09:16).

## Fixes after review (export pass, 3 Dec 2026)

All fixes are scripted in `src/facades.py`, which was re-run headless on `blender/greek_house_27630031.blend` (it rebuilds
massing + facades, box UVs 1 unit = 1 m on all 47 meshes, and saves). Check renders are in `renders/review/fix/`.

- **Medium: E entrance step floats. Fixed.** The new `entrance_stair()` replaces the 0.32 m slab with a solid CREAM
  (`MAT_CastStone`) stair in `F_RearE_E_skin` (colliding). It has a 1.0 m landing at the 18.55 threshold and 4 risers of
  about 0.17 m, with 0.30 m treads, stepping E down onto the plaza. Its sides run down to DEM min - 0.2 (no gap
  anywhere along the falling grade). Two steel handrails (`MAT_MetalDark`, 0.04 m bars, posts plus a rail 0.92 m above
  the landing and treads) are in `F_RearE_E_detail` (`_TRIM_DETAIL`, `cm_collide = 0`). The door keeps its glazing and
  frame; the W door keeps its simple step (`door(..., step=False)` only for the E one). See `fix/e_plaza.png` and
  `fix/e_stair_n.png`.
- **Low: W lean-to door. Fixed.** It is moved to u 267.0-268.0, at the lean-to's E end against the W bay corner. Its
  bottom is at the local DEM min - 0.02 (about 17.13), 2.05 m tall. See `fix/w_shed.png`.
- **Low: ground AC condensers. Fixed.** There are three `MAT_MetalPanel` boxes, 0.76 x 0.75 x 0.9 m, at u 279.0, 289.4
  and 290.6, v 125.05-125.80, in `F_Roof_detail` (`cm_collide = 0`). The E end-wall light was skipped, as the review
  advised. See `fix/lot.png`.
- **Low: MAT_BrickRed tone.** Not changed (shared across about 10 heroes; leave it for a palette pass).
- **Low: assumed N / W elevations.** Not changed; the manifest note still says so.

After the fixes: 3,978 tris (+146), 8 materials, `SHADOW` 156 tris, `COLLIDER` 2,982 tris (no collapse). Verify is
unchanged: tolerant IoU 0.818, roof residual median 0.02 m / p95 0.08 m, 146 lidar-only / 2 model-only cells. It was
re-run as `hero.mjs verify --accept-iou` with the same reason, so `hero/verify.json` is `ok: true` with `iou_waiver`.
Export and `pack --glass-id`: `public/models/greek_house_27630031.glb`, 145 kB, 8 meshes / 8 primitives, pack
`ok: true`. Manifest re-written (metrics updated; viewpoints, sources and note kept, with the note updated for the
stair, door and condensers).

Tree clash (`pipeline/tree_hero_clash.py --hero greek_house_27630031`, read-only): 3 unresolved, all outside every
landscape area, so the fixes go in `data/tree_overrides.json` at integrate (not edited in this lane):
- t2200 (293.0, 7.0), h 3.8: trunk-inside and crown-deep in the W lean-to. This is a lidar return off the lean-to
  roof, not a tree. Remove it.
- t2217 (327.0, 21.0), h 14.9, r 7.1: crown-graze, 2.2 m into the crown (the NE tree off the rear block). Shrink r.
- t2226 (307.0, 25.0), h 16.6, r 7.4: crown-graze, 1.6 m into the crown (the NW tree off the rear block). Shrink r.
`--fix` writes exactly these defaults.
