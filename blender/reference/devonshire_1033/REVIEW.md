# 1033 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. `verify` and `stats` ran straight through `hero.py` into
`renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` (which carries the IoU
waiver) was not overwritten. Scripts in `renders/review/` (adapted from the 1026 Devonshire review):
- `rv_audit.py` writes `audit.txt`: object bounds in grid G and bottoms against the DEM, materials, `cm_collide`, UVs,
  massing closure (non-manifold edges, signed volume), buried / high-sill glass, polygon-clipped coplanar overlaps across
  objects, a normals heuristic, and a 0.25 m top-down ray grid over the whole house looking for roof holes.
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]`: dumps faces inside a grid-G box.
- `multi.py`: WORKBENCH renders: `top`, 8 obliques `obl000` … `obl315` (named by the world heading the camera looks
  toward), eye level `w nw n ne e se s sw door backdoor`, close-ups `entry cornice chim_s chim_n xgable leanto canopy
  dormer`, and the three Street View matches `sv2008 sv2023 sv2017`. Contact sheets `sheet_obl.png`, `sheet_eye.png`,
  `sheet_close.png` (`sheet.py`).

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `devonshire_1033`); all were released.
Note for other lanes: Blender writes a bare relative `render.filepath` against the drive root (`C:/blender/reference/...`),
not the repo. My first render batch landed there; I moved it into `renders/review/` and made `multi.py` absolutize the
output path. `C:/blender/reference/` still holds stray render folders from other lanes.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: world rotated +0.9° about
the origin, +u E (rear; the street front faces −u), +v N (toward 1021). Model `DEVONSHIRE_1033` in
`blender/devonshire_1033.blend`, built by `src/massing.py` + `src/facades.py`: 52 mesh objects, 3,881 tris, 8 materials,
1 sign.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run: identical to the facade pass.
- `rv_audit.py`, `probe.py` and the renders above.
- Google Maps satellite top-down (~60 m) and 3D obliques from N, E, S, W, NE, SE and SW, plus a close 3D view from the
  E at ~22 m (looked at only, nothing saved or traced). The view from the NW is solid canopy.
- Google Street View, looked at only: May 2008 pano `0GLNuZL-EkysXk7aedYdUA` (front head-on, the builder's key view) and
  Sep 2023 at 40.4464105,−79.9438038 heading 125 (front + N corner from the NW).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.129 m, p95 0.213 m, bias −0.124 (26 cells); 1 model-only cell (the lean-to E eave, explained below); model max z 20.10 (S flue pot) against lidar 20.20. The satellite top-down agrees with the lidar over OSM: main block ≈ 1.4:1 (model 12.3 × 9.0 m), wing reaching ≈ 7 m E of the main E wall (model E rake u 178.0), lean-to S of the wing, light canopy patch in the NE corner. |
| Massing | 4 | Side-gabled main block with exterior end chimneys on both gables, the low wide rear cross gable rising to the main ridge, the 1½-storey E wing with one white gable dormer on its S slope, the light-roofed SE lean-to and the NE canopy all match the Google 3D obliques. All 24 massing volumes are closed (0 non-manifold edges, positive volumes). One point off because `M_Stack_Wing` is lidar-only (9 returns) and the lean-to S strip (porch vs room) is unconfirmed. |
| W front (Devonshire Rd) | 4 | Matches the 2008 head-on pano bay for bay (`sv2008.png`): three bays, giant pilasters framing the centre bay at ≈ 0.19 of the width (model 0.19), shuttered side windows, pedimented door surround, lantern between the pediment and the centre window, downspouts at the corners, green gutter. The low ground-window sills (≈ 0.25–0.3 m above the bed) are real: the 2008 pano shows the same. One point off for the 6/6 muntin grids (defect 3). |
| S side | 4 | Builder matched it to the 2017 pano; the S oblique confirms the gable chimney centred on the gable and the lean-to S strip with the hedge in front. Ground window behind the hedge assumed. |
| N side | 4 | The Sep 2023 pano shows the ground window near the front corner (u 164.10). The Google N oblique shows two windows per floor on the N gable, consistent with the assumed mirror of the S gable. The red-brown NE canopy shows in the N, NE and E obliques where it is modelled. |
| E / rear | 2 | Opening count and positions on the wing E gable match the close E oblique (two ground windows, one centred attic light), but both rear gable triangles are clad in dark grey siding/shingle, not brick, and the cross-gable face has two windows side by side where the model has one small one (defects 1, 2). These are the faces seen from the back yard and from any elevated camera looking W. |
| Roofs | 4 | Colours match the top-down: dark grey main roof, red-brown cross gable / wing / dormer / canopy, light grey lean-to. Boxed fascia, gutters, rake boards, chimney caps and pots are present. The 0.25 m top-down ray grid finds **0 holes** (first hits: slate 1,482, shingle 1,198, membrane 507, white 57, brick 10). Snow guards not modelled (noted by the builder). One point off for the duplicated lean-to roof overlap (defect 4). |
| Ground contact | 5 | Every skin and massing base is 0.40–0.87 m into the DEM; no buried glass or door. Front door sill 9.72 on a brick landing whose base is 0.3 m into the DEM; NE door sill 9.93 (0.14 above the DEM) with a brick step. All `HIGHSILL` hits are 2nd-floor, attic and dormer windows, as intended. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 3,881 of 60k tris; glass naming ok (`MAT_Glass` the only non-culled material); SHADOW 304 of 3,000 (24 massing objects); COLLIDER 1,993 of 16,000; all trim/sign objects have `cm_collide = 0`; every mesh has UVs; no degenerate faces; `SIGN_1` has `text` `1033`. 8 materials = 8 packed meshes, exactly at the budget, so any fix must reuse a material. The audit's 41 "inward" faces are heuristic artefacts at the block boundaries (checked by probe: the E skin, wing S skin and all massing faces point out; every massing volume has positive signed volume). One point off for the coplanar faces in defects 4 and 5. |

## Lidar metrics

`hero.py verify devonshire_1033`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.129 m (26 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.213 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.124 m | |
| iou_lidar (raw) | 0.4747 | |
| iou_lidar_tolerant | **0.6048** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.630 | (OSM's rear part is ~2.5 m too far N and the main block ~0.5 m too far E: NOTES.md) |
| cells lidar-only > 1 m | 163 | see below |
| cells model-only > 1 m | 1 | target 0 ✘ (explained) |
| model_max_z / dsm_max | 20.10 / 25.99 (tree crowns) | |

**The IoU waiver is fair.** The 2008 and 2023 panos and the W / NW obliques show the big front-lawn tree over the W
front and front slope, and the S oblique shows the tree and hedge row along the S side. The verify samples (155–164,
133–154) are all W of the front wall (u < 162.2) under that tree and the street trees. NOTES.md's per-cell audit (113
multi-return crowns, 29 crown tops, 27 shrub cells, none inside the outline or under the model) is consistent with what
the imagery shows. **The one model-only cell** (world 173, 137 = the lean-to E eave) has 6 lidar returns on the fitted
lean-to plane but falls under the 2.5 m structure mask because the lean-to is only ~2 m tall there; the close E oblique
shows the lean-to running to that edge, so the target miss is a mask artefact, not a model error. The worst roof cells
(164–167, 138–146) are on the main ridge with residuals of 0.13–0.22 m, the usual 1 m max-surface DSM bias.

`hideProcedural`: none needed beyond the hero's own way.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The rear cross gable's E face is grey siding/shingle with two windows, not brick with one small light.**
- **Where:** `M_XGable_Walls` E face (u 170.95, v 135.50–140.90, z 14.39–17.11, `MAT_BrickRed`), the `M_XGable_Roof`
  gable-end triangle (u 170.95, z 17.11–18.53, `MAT_BrickRed`) and `F_E_skin` over the same area (u 171.05, up to z
  18.32, brick). Glass: one attic light at v 138.07–138.77, z 16.15–16.90 (`F_E_skin` / `F_E_detail`).
- **What the imagery shows:** the close Google 3D view from the E (and the SE and NE obliques) shows the whole
  cross-gable face, from where it rises out of the main E slope up to the rakes, in a dark slate-grey cladding, clearly
  different from the red brick of the wing walls below it in the same light. It has **two** windows side by side, about
  symmetric about the ridge (≈ v 137.2 and 139.7), mid-height on the face (≈ z 15.4–16.5).
- **Fix:** in `facades.py`, give the `F_E_skin` faces above z 14.39 between v 135.5 and 140.9, and in `massing.py` the
  `M_XGable_Walls` E face and the `M_XGable_Roof` E gable-end faces, **`MAT_Slate`** (0.33, 0.35, 0.37; reuse it, because a
  new material would make 9 packed meshes and break the ≤ 8 budget). Replace the single attic light with two
  ≈ 0.75 × 1.05 m white-framed windows at v ≈ 137.2 and 139.7, z ≈ 15.45–16.50. No verify change.

**2. The wing's E gable triangle is the same grey cladding, not brick.**
- **Where:** `F_Wing_E_skin` (u 177.78–177.91, v 136.95–144.05) above z 12.76 up to 15.83, and the `M_Wing_Roof` E
  gable-end faces (u 177.75, v 136.75–144.25, z 12.76–16.04, `MAT_BrickRed`).
- **What the imagery shows:** the close E view shows the wing's gable red brick up to the eave line with the two ground
  windows, then dark grey from the eave line to the rakes around the single centred attic window. The window layout in
  the model (v 138.55 / 142.45 ground, attic at 140.50, z 13.45–14.55) matches.
- **Fix:** same as defect 1: `MAT_Slate` on the skin faces above z 12.76–12.97 and on the `M_Wing_Roof` E gable-end
  faces. Optional: a thin white band board at z ≈ 12.9 where brick meets cladding.

**3. Front windows have 6/6 muntin grids; the Sep 2023 pano shows 1/1 sashes.**
- **Where:** `F_W_detail` (`MAT_TrimWhite` bars) on the W front windows at v 136.17 / 142.83 (ground 9.83–11.62 and
  2nd floor 13.02–14.34) and the centre window at v 139.50 (13.30–14.30); the same 6/6 grid is repeated on the N, S, E,
  wing and dormer windows.
- **What the imagery shows:** the 2023 pano from the NW (heading 125) shows the 2nd-floor side and centre windows and the
  N ground window as plain two-sash windows with a meeting rail and no muntins; curtains are visible through the upper
  sash. The 2008 pano is too soft to show muntins either way (the builder read 6/6 from it). Confidence: medium. The
  2023 view is the more recent and the clearer one.
- **Fix:** in `facades.py`, drop the vertical and horizontal muntins and keep the frame and the meeting rail (1/1) on the
  street windows, or on all windows for consistency. This also saves triangles. If a later look at the 2008 pano at
  full zoom shows true divided lights, keep 6/6 and note it.

### LOW

**4. The two lean-to roofs overlap coplanar for 0.1 m.**
- **Where:** `M_LeanTo_S` (u 168.00–171.05) runs 0.10 m E into `M_LeanTo` (u 170.95–175.70). Their `MAT_RoofMembrane`
  tops coincide over 0.235 m² at G (172.27, 132.47), z ≈ 12.14 (audit `COPLANAR M_LeanTo / M_LeanTo_S`), and their brick
  S faces at v 131.0 coincide over 0.28 m² (behind `F_Lean_S_skin`, so hidden). Same material, so only shading noise
  from elevated views, but the shadow proxy and collider carry the duplicate too.
- **Fix:** in `massing.py`, end `M_LeanTo_S` at u 170.95 (the main E wall line).

**5. The pilaster flutes are coplanar with the pilaster face, so the fluting is invisible.**
- **Where:** `F_W_detail` flute strips (`MAT_TrimTaupe`, e.g. u 162.31, v 140.66–140.68 and 140.73–140.76, z
  10.20–14.01) lie in the `F_W_skin` pilaster face plane (u 162.31, v 140.52–140.82, z 10.07–14.16); audit
  `COPLANAR F_W_skin MAT_TrimTaupe / F_W_detail MAT_TrimTaupe`, 6 hits, 0.55 m², on both pilasters.
- **Fix:** in `facades.py`, set the flute strips 0.012 m proud (u 162.298) or drop them; at 0.30 m wide the flutes only
  read up close at the door anyway.

**6. Possible skylight on the main E slope S of the cross gable (uncertain).**
- **Where:** main E slope near u ≈ 168.5, v ≈ 134.5, z ≈ 16.5. The close E oblique shows a small dark blue-grey
  rectangle on the slope there. The lidar plane fit S of the cross gable (60 returns, med 0.029 m) rules out a dormer.
- **Fix:** optional: a flat 0.6 × 0.9 m `MAT_Glass` panel 0.02 m above the slope. Otherwise leave it.

**7. Record the assumed openings in the manifest note.**
- The E wall, wing, lean-to and NE entry layouts, the N gable's 2nd-floor and attic windows and the S ground window are
  assumed (NOTES.md "ASSUMED"). Put "rear (E) elevations, wing and SE addition never seen from the street: openings
  assumed from Google 3D obliques" in the manifest `note`.

## Things checked and found correct

- **Front composition against the 2008 pano** (`sv2008.png` against the live pano): pilaster spacing, window bays,
  door and pediment heights (pediment top ≈ 2.7 m above the bed, model 12.48 − 9.72 = 2.76), lantern, the corner
  downspouts and the green gutter. Taupe pilasters and door surround match 2023 (white in 2008).
- **Low ground-floor sills** (builder's open item): the 2008 pano shows the sills ≈ 0.3 m above the planting bed, as modelled.
- **Top-down plan** against the satellite image: proportions, the wing's E extent, lean-to position S of the wing and E of
  the main block, the wing dormer on the S slope, roof colours.
- **Chimneys:** both exterior end stacks rise above the ridge by ≈ 0.9 m (lidar p50 19.28 / 19.30; model 19.45 / 19.40
  + caps), with the S pot to 20.10 (lidar max 20.20). No coplanar cap faces.
- **Massing overlaps:** the remaining coplanar pairs (`M_Main_Walls` bottom against `M_LeanTo_S` / chimneys at z 9.11;
  `M_LeanTo_S` E face vs `F_E_skin` at u 171.05 inside `M_LeanTo`; door-head and canopy-post slivers ≤ 0.044 m²) are
  buried or hidden.
- **Main E wall openings:** the 2nd-floor windows at v 134.35 / 136.05 sit 0.34 m above the lean-to roof (12.68 at u 171)
  and clear of the wing W-bay roof's S eave (v 136.75); the window at 143.85 clears the NE canopy (12.72 there).
- **Roof closure:** 0 holes in the top-down ray grid.
- **Proxies:** SHADOW from the 24 massing volumes (304 tris), COLLIDER render-minus-relief (1,993 tris, 278 relief parts
  dropped), so shutters, muntins, lantern and the sign never collide.

## Fixes after review (export pass, 2026-12-10)

All fixes are scripted in `src/massing.py` and `src/facades.py` (backups of the reviewed versions:
`src/massing_preexport.py.bak`, `src/facades_preexport.py.bak`). Re-run with `facades.py` (it re-execs the massing), then
`hero.mjs verify --accept-iou` (same waiver), `stats`, `export`, `pack --glass-id`. Check renders:
`renders/export/` (`xgable`, `obl270`, `obl315`, `sv2023`, `entry`, rendered with `renders/review/multi.py` under the render lock).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Rear cross-gable face brick with one attic light | `massing.py` `recolour_face()` gives the E face of `M_XGable_Walls` and the E cap of `M_XGable_Roof` MAT_Slate (reused, so 8 materials). `facades.py` `facade_e`: the cross-gable skin is brick up to the main soffit (14.54) and MAT_Slate above it, with a white band board at 14.52-14.66. The single attic light is replaced by two 0.75 x 1.05 m white-framed windows at v 137.2 and 139.7, z 15.45-16.50, with white sills. |
| 2 (medium) | Wing E gable triangle brick | `M_Wing_Roof` E cap recoloured to MAT_Slate. `F_Wing_E_skin` is brick to the wing soffit (12.77) and MAT_Slate above it, with a white band board at 12.79-12.93. The attic light keeps its place and gets a white sill instead of the brick one. |
| 3 (medium) | 6/6 muntins | `MUNTINS = False` in `facades.py`: every double-hung window is now 1/1 (frame + meeting rail). This applies to all windows, for consistency with the 2023 view. Visual tris 3,881 -> 2,981. |
| 4 (low) | Lean-to overlap | `LEANTO_S` now ends at u 170.95, where `M_LeanTo` starts. |
| 5 (low) | Coplanar pilaster flutes | The flutes stand 0.012 m proud (front at u 162.298) with side faces, so they read in renders. |
| 6 (low) | Possible skylight | Added: a 0.70 x 0.60 m (plan) MAT_Glass panel 0.02 m above the main E slope at u 168.15-168.85, v 134.2-134.8, in `F_Roof_detail` (no collision). Uncertain, as the review says. |
| 7 (low) | Manifest note | The note in `data/heroes/devonshire_1033.json` lists the assumed rear, wing, SE addition, N-gable, S-ground and skylight openings. |

After the fixes: verify unchanged (roof median 0.129 m, p95 0.213 m, tolerant IoU 0.6048 under the same waiver, 1 model-only
cell at the lean-to eave). Stats: 2,981 tris, 8 materials, SHADOW 304, COLLIDER 2,039 (not collapsed). Pack: 109.2 kB,
8 meshes / 8 primitives, 2,971 tris, `"ok": true`. hideProcedural: none (no other OSM outline touches the model).
