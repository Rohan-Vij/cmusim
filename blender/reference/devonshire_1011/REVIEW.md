# 1011 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. I ran `verify` and `stats` straight through `hero.py` into
`renders/review/verify_review.json` and `stats_review.json`, so the builder's `hero/verify.json` and `hero/stats.json`
were not overwritten. The scripts in `renders/review/` are adapted from the 1021 Devonshire review:
- `rv_audit.py` writes `audit.txt`: object bounds in grid G and their bottoms against the DEM, materials,
  `cm_collide`, UVs, massing closure (non-manifold edges, signed volume), buried and high-sill glass/doors, coplanar
  overlaps across objects (polygon-clipped), a normals heuristic, and a 0.25 m top-down ray grid for roof holes.
- `normchk.py` writes `normchk.txt`: a stricter normals test (is the point 0.15 m along a skin face's normal inside a
  massing volume?).
- `probe.py -- u0 u1 v0 v1 z0 z1 [name]` dumps the faces inside a grid-G box. `signchk.py` dumps `SIGN_1`.
- `multi.py` makes WORKBENCH renders: `top`, 8 obliques `obl000` … `obl315` (named by the world heading the camera
  looks toward), eye-level `w nw n ne e se s sw door sbay wing_s sun`, close-ups
  `pediment chim_n chim_s dorm_w dorm_wing wing_e roof_e backdoor sun_se`, and the builder's three Street View
  cameras `sv2008_front sv2023_portico sv2023_sw` with the eye at 2.5 m. Contact sheets: `sheet_obl.png`,
  `sheet_eye.png`, `sheet_close.png`, `sheet_sv.png`, `sheet_defects.png`.

Every render run and the Chrome session held a `render-lock.mjs` slot (owner `devonshire_1011`), and every slot was
released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: rotated +0.9° about the
origin, +u E (away from the street, so the front faces −u), +v N (toward 4914 Fifth Ave). The model is
`DEVONSHIRE_1011` in `blender/devonshire_1011.blend`, built by `src/massing.py` and `src/facades.py`: 64 mesh objects,
6,236 tris, 8 materials (the pack limit), 1 sign.

Evidence used (looked at only; nothing saved or traced):
- `hero.py verify` and `hero.py stats`, re-run. Identical to the facade pass.
- `rv_audit.py`, `normchk.py`, `probe.py`, the raw lidar points (`src/_pts.npy`) over the stacks, and the renders.
- Street View at 40.4468808,−79.9438188 heading ~100: Sep 2023 and May 2008 (the 2008 one is the only view of the
  whole front before the lawn tree leafs out).
- Street View Sep 2023 at 40.4466785,−79.9438183 heading 60 (across the 1019 lawn toward the S gable).
- Google Maps satellite top-down and the 3D tilt view from the S (looking N over the 1019 driveway).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Raw-point roof check: median 0.042 m over 1,502 returns, bias +0.002. `cells_model_only_beyond_1m` is 0. The front's openings line up with the 2008 pano (N corner → N window → portico → S corner in the right proportions for the oblique). The DSM metrics miss the targets for the reasons in "Lidar metrics" below, not because of misfit. One point off because the N eave, the wing E rake and every wall line are set by rule (eave − 0.30 / rake − 0.20) with no wall returns at all. |
| Massing | 4 | The T plan matches the lidar planes, the top-down and the S 3D oblique: steep 45° side-gabled front block with two W gable dormers and a N gable stack, slightly lower main body with an E gable, the wing 2.8 m S of the main axis with its white S dormer, the S chimney beside the valley, the lean-to S bay in the re-entrant corner and the low N sun room. All 24 massing volumes are closed (0 non-manifold edges, positive volumes). |
| W front (Devonshire Rd) | 4 | Opening for opening against the May 2008 pano: one shuttered 6/6 ground window under dormer A, shuttered 2nd-floor windows over it and over the portico, plain brick S of the portico, the white portico with two round columns, sidelights and a dark door, the oval plaque S of it (`SIGN_1`, a `(...)` note, correctly not drawn), and the white sun room with French doors set back N of the front wall. One point off: the portico's columns and pediment are a fair reading of a tree-hidden element and the lantern / door colour come from one close-up. |
| S side | 3 | The Sep 2023 S pano and the S 3D oblique confirm the shuttered window high in the front S gable, white gable dormers with white cheeks, both stacks, the low S bay, the main-body 2nd-floor window above the S bay roof and the wing's white dormer. Two points off: the back door is a blank white slab (defect 1), and the S bay roof is light membrane where the oblique shows dark red-brown (defect 2). |
| N, E, wing | 3 | Never seen: everything N and E is under canopy in every view. The assumed openings (one window per floor per wall, attic lights in the gables, two windows per wing side) are plausible for a 1930 house and are labelled ASSUMED in NOTES.md. |
| Roofs | 4 | Red / terracotta tile is right: the Sep 2023 S pano and the 2026 aerial both show it (the 2023 front pano reads grey only because the slope is in deep shade under the tree; 2008 was grey before a re-roof). White fascias and K-gutters on every eave. The 0.25 m top-down ray grid finds **0 holes** (first hits: tile 2,550, membrane 208, white 77, concrete 75, brick 1). One point off for the S bay roof material and the stack tops (defects 2 and 3). |
| Ground contact | 5 | Every skin and massing base is 0.55–0.82 m into the DEM; no glass or door is buried. Front stoop to 9.52 under `FF` 9.55 with risers to the walk (DEM ~9.16); back door on a concrete step to `FFW` 9.40; sun room sill 9.40 over grade ~9.05–9.10. Every `HIGHSILL` hit is a 2nd-floor, gable, dormer or transom light, or the door's upper panels, as intended. |
| Model quality (web) | 4 | `hero.py stats` passes every check: 6,236 of 60k tris; `MAT_Glass` is the only glass and the only non-culled material; SHADOW 306 of 3,000 (24 massing objects); COLLIDER 2,504 of 16,000 (697 relief parts dropped); trim and sign objects have `cm_collide = 0`; every mesh has UVs; no degenerate faces. `normchk.py`: 153 skin faces, 1 suspect, which I checked by hand (`F_N_Wing_skin` at u 175.6, normal +v, outward): 0 flipped. The audit's 31 "inward" faces are heuristic artefacts at block boundaries. One point off for the back-door slab and two same-material coplanar slivers (defect 5). 8 materials is the pack limit, so no fix may add a material. |

## Lidar metrics

`hero.py verify devonshire_1011`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.192 m (8 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✘ |
| roof_residual_p95_abs | 3.745 m | ≤ 1.0 ✘ |
| roof_bias_median | −0.166 m | |
| iou_lidar (raw) | 0.3366 | |
| iou_lidar_tolerant | **0.4565** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.7119 | (OSM traced the roof outline and misses the S wing offset, S bay, sun room and portico: NOTES.md "OSM vs lidar") |
| cells lidar-only > 1 m | 281 | all trees, see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 20.11 / 24.24 | the 24.24 is tree crown; 20.11 is the N flue tiles (defect 3) |

**The roof-residual misses are sampling artefacts, and I accept the builder's reading.** On 45° slopes only 8 DSM
cells pass the flat-neighbourhood test. Seven sit on the front ridge (u ≈ 159–160 in world x), where the 1 m
max-surface DSM keeps the ridge height while the model is sampled at the cell centre on the slope, so the model reads
0.15–0.26 m low. The eighth, world (173, 204), is a tree crown over the wing's N slope (model 13.76, DSM 17.51), and it
is the whole p95. The raw-point check (`src/audit.py`: 1,502 returns over the model, median |r| 0.042 m, p95 0.201 m,
bias +0.002) is the real roof evidence.

**The IoU waiver is fair.** The satellite top-down and the 3D view show the lot under canopy on every side: the
front-lawn tree W, a dense crown over the N side and the sun room, and a big tree E of the wing. `src/audit.py` puts
all 281 lidar-only cells in tree classes (204 multi-return crowns, 32 crown tops > 6 m off the house, 46 shrub /
low-canopy cells), and none is inside the OSM outline. Recommended waiver text for the export:
`--accept-iou "tree canopy over the whole lot (front-lawn tree, N crown over the sun room, big tree E of the wing) and shrubs: all 281 lidar-only cells are trees, none inside the OSM outline; 0 model-only cells; raw-point roof median 0.042 m"`.

`hideProcedural`: none needed beyond the hero's own way. The detached garage at the end of the 1019 driveway is a
separate building and is not part of this hero.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The wing's back door is hidden behind a solid white slab.**
- **Where:** `F_S_Wing_detail`, one `MAT_TrimWhite` quad facing −v at v 195.87 covering u 171.02–172.08,
  z 9.38–11.46 (area 2.205 m² = the whole opening plus casing). It sits 0.10 m in front of the white six-panel leaf and
  the glazed top light (both at v 195.96–195.97), so neither can be seen. `renders/review/backdoor.png` and `sbay.png`
  show a blank white rectangle. This is the S side, the one seen from the 1019 driveway.
- **Cause:** `src/facades.py` line 536,
  `w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.03, FFW - 0.02, FFW + 2.06, WHITE, "FTLR")`, was meant as a casing but is
  a full-size box with a front face.
- **Fix:** replace it with a frame: two jambs `w.db.box(a - 0.08, a, OFF, OFF + 0.03, FFW - 0.02, FFW + 2.06, WHITE, "FTLR")`
  and `w.db.box(b, b + 0.08, …)`, plus a head `w.db.box(a - 0.08, b + 0.08, OFF, OFF + 0.03, FFW + 1.98, FFW + 2.06, WHITE, "FTDLR")`
  (the same pattern as the window head casings at lines 663–664). No lidar change.

**2. The S bay roof is light membrane, but the Google 3D S oblique shows it dark red-brown.**
- **Where:** `M_SBay` top face (`MAT_RoofMembrane`, 0.82 grey), u 166.45–170.55, v 196.90–198.80, z 11.80–12.40.
  `src/massing.py` line 289 (`lean_to` → `prism(..., ["MAT_BrickRed", "MAT_RoofMembrane"], ...)`) for the call at line 292.
- **Evidence:** in the 3D tilt view from the S, the lean-to under the main body's white 2nd-floor window has the same
  red-brown tone as the main and wing slopes, and the satellite top-down shows that corner dark, not as a bright patch.
  It is an 18° lean-to (lidar), which is a pitched roof, not a flat membrane. In the model it reads as a white patch
  in every oblique (`obl000`, `obl045`, `obl315`, `top`) and from the driveway.
- **Fix:** give the `M_SBay` top `MAT_RoofTileRed` (a separate material list for `lean_to("M_SBay", …)`, or a flag on
  `lean_to`). Keep `MAT_RoofMembrane` on `M_NPorch`: the sun room top (7°) is never seen. No new material, no lidar change.

### LOW

**3. The stack tops carry flue tiles (and on the S stack, the cap) above every lidar return.**
- **Where:** `F_Roof_detail` flue tiles: N stack two tiles at u 161.98–162.27 / 162.93–163.22, v 206.01–206.29,
  z 19.91–20.11; S stack one tile at u 166.26–166.54, v 199.23–199.51, z 19.68–19.88. `F_Roofs` concrete caps:
  N 19.85–19.91, S 19.62–19.68.
- **Evidence (`src/_pts.npy`):** N stack 17 returns, max 19.92 (p50 19.83); S stack 16 returns, max 19.61. Nothing is
  above the caps. At ~15 returns/m² a 0.28 m tile should catch about one return per tile. The flues are marked ASSUMED
  in NOTES.md. The S massing top (19.62) plus the cap puts the S cap top 0.07 m above the highest return.
- **Fix:** in `facades.py`, drop the flue tiles or cut them to 0.05 m. In `massing.py`, lower `M_Chimney_S` to 19.55
  so the S cap top lands at 19.61; the corbel derives from `z1` and moves with it. `model_max_z` drops to 19.91.

**4. The N stack's E face pokes 5 cm through the sun room's E wall.**
- **Where:** `M_Chimney_N` E face at u 163.55, v 206.20–206.60, z 8.49–12.35, against `F_E_Sun_skin` at u 163.43–163.50
  (`M_NPorch` E wall at u 163.40). Below the sun room roof the stack should be inside the sun room. Instead a 0.4 m brick
  strip stands proud of the sun room's SE corner. It visually merges with the front block's N wall (`sun_se.png`), so
  the effect is small, but it is a real intersection.
- **Fix (either):** in `massing.py`, move the `NPORCH` E edge from 163.40 to 163.50 (its skin face then lands at 163.60,
  in front of the stack; lidar extent 159.3–163.4 tolerates 0.1 m); or split `M_Chimney_N` below z 12.35 into a shaft
  ending at u 163.35.

**5. Two same-material coplanar slivers.**
- `F_E_Main_skin` and `F_E_MainMid_skin` (both `MAT_BrickRed`) overlap at u 170.65, v 202.70–202.80, z 11.5–14.38
  (0.29 m²). The part above the wing's N slope (z ≈ 12.3–14.38) is visible. **Fix:** in `facades.py`, end the
  `E_MainMid` skin at v 202.70 or start `E_Main` at v 202.80.
- `M_Front_Roof`'s N gable face and `F_N_Main_skin` are both at v 206.20 near u 162.6–164 (0.087 m²). **Fix:** push
  the main N skin 1 cm out (v 206.21).

  Both are the same colour, so they only flicker if the runtime ever gives brick a texture. The other coplanar pairs in
  `audit.txt` are hidden (massing bottoms at z 8.49, rake plates inside the main body, the wing W rake plates behind
  `F_E_MainGable_skin`).

**6. Record the assumed elevations and the roof-colour evidence in the manifest note.**
- Unseen in any imagery that resolves openings: the N walls (front gable below the sun room roof, main body), the
  main body's E gable, the whole wing apart from its dormer, the sun room's N and E sides, and the front S gable's
  lower two floors (behind the driveway trees). Put "N and E elevations, rear wing walls and sun room N/E hidden by
  trees: openings assumed" in the manifest `note` together with the IoU waiver reason.
- Roof: red clay tile, from the 2023 S pano and the 2026 aerial; 2008 shows grey before a re-roof.

## Things checked and found correct

- **W front against the May 2008 pano:**
  - The 2nd floor has two shuttered windows, one over the ground window and one over the portico.
  - The W dormers sit over those two windows and are white gable dormers with white cheeks (also in the 2023 S pano).
  - There is plain brick S of the portico, and the small plaque is S of the portico.
  - The sun room is white with French doors between multi-pane windows and transoms, and is set back from the front
    wall.
- **Portico against the Sep 2023 front pano:** columns, sidelights and a dark door, and the 2nd-floor shuttered window
  just above the pediment apex. The model leaves 0.23 m between the apex (12.65) and the window sill (12.88).
- **S side against the Sep 2023 S pano:** the high shuttered gable window, white rake trim, the N stack above the ridge
  and the white W dormers.
- **S side against the 3D oblique:**
  - the slender S stack rising from the main S slope beside the valley;
  - the white-framed main-body 2nd-floor window over the S bay roof (u 168.50);
  - the wing's single white gable dormer roughly centred on the wing;
  - the wing's W rake meeting the S bay roof.
- **Plan against the satellite top-down:** the front block, main body and S-offset wing in the right proportions, the
  dark S bay corner and the N stack at the N gable.
- **Stack positions:** both stacks sit on their lidar footprints. The N stack's massing top is 19.85 against a lidar
  p50 of 19.83.
- **Roof closure and proxies:** the top-down ray grid finds 0 holes. SHADOW comes from the 24 closed massing volumes
  (306 tris). COLLIDER is render-minus-relief (2,504 tris), so sashes, shutters, muntins, gutters, the lantern and the
  sign never collide.

## Fixes after review (export pass, 2026-12-10)

All fixes are scripted in `src/massing.py` and `src/facades.py`. The model was rebuilt with
`blender -b blender/devonshire_1011.blend --python blender/reference/devonshire_1011/src/facades.py`, which re-runs the massing,
redoes the box UVs (1 unit = 1 m) on every mesh and saves the file.

1. **Back door (medium): fixed.** `facades.py` `facade_wing()`. The solid white 2.2 m² casing slab is now a frame with
   two 0.08 m jambs and a head (`FTDLR`), the same pattern as the window head casings. The white six-panel leaf and its
   glazed top light are visible again (`renders/export/backdoor.png`, `renders/export/sbay.png`).
2. **S bay roof colour (medium): fixed.** `massing.py` `lean_to()` takes `roof_mat`. `M_SBay` uses `MAT_RoofTileRed`;
   `M_NPorch` keeps `MAT_RoofMembrane`. Still 8 materials.
3. **Flues above the lidar (low): fixed.** The flue tiles were dropped. `M_Chimney_S` top went from 19.62 to 19.55, so
   the S cap top is now 19.61, the lidar max, and the corbel moved with it. `model_max_z` went from 20.11 to 19.91,
   which is the N cap top against a lidar max of 19.92.
4. **N stack through the sun room (low): fixed.** In `massing.py` the `NPORCH` E edge moved from 163.40 to 163.50. The
   `E_Sun` skin is now at u 163.60, in front of the stack's E face (163.55), so the stack sits inside the sun room below
   its roof.
5. **Coplanar slivers (low): fixed.** The `E_MainMid` skin now ends at v 202.70, where `E_Main` begins. The `N_Main` skin
   moved out to v 206.21. Re-running `renders/review/rv_audit.py` (`renders/review/audit_after_fix.txt`) brings the
   COPLANAR count from 12 to 10. Both pairs are gone, and the remaining 10 are the hidden pairs listed above.
6. **Manifest note (low): done.** `data/heroes/devonshire_1011.json` `note` records the assumed elevations, the
   roof-colour evidence and the IoU waiver.

`hero.mjs verify --accept-iou "tree canopy over the whole lot ..."` returns ok. The figures are:
- `iou_lidar_tolerant` 0.4642 (was 0.4565). The sun room is now 0.1 m wider.
- `iou_lidar` 0.3404 and `iou_osm` 0.7039.
- `cells_model_only_beyond_1m` 0 and `cells_lidar_only_beyond_1m` 277.
- DSM roof median 0.192 on 8 cells, for the reason given above; the raw-point median is 0.042.
- `gate_missed` is empty.

Stats: 6,224 tris, 8 materials, SHADOW 306, COLLIDER 2,502, all ok.

Pack: 177.4 kB, 8 meshes / 8 primitives, 6,214 tris, glass-id 110 punched, `"ok": true`.
