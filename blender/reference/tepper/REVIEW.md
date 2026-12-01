# Tepper Building: independent fidelity review

Reviewer pass, 2026-11-30. I reviewed the model only and changed nothing (blend not saved, temp camera removed).
Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- `verify_against_lidar.py`, plus my own per-wing DSM residuals, a roof pinhole scan and a normal/coplanarity ray test.
- Google Maps 3D: top-down and 8 obliques (0–315° every 45°, tilt 60, 110 m) with Blender cameras at the same pose, plus a close oblique of the NW corner.
- Street View with matched Blender cameras (eye 1.6 m above REF_terrain):
  - 4763 Forbes (Nov 2024), h 0
  - 4818 Forbes (Nov 2024), h 10
  - 4765 Forbes / SE corner (Nov 2024), h 320
  - Quad pano (Nov 2017), h 280
  - 499 S Neville St (Mar 2025), h 95
- Published facts: CMU CDFD, Archello, Belden Brick. These confirm the 21-in Roman buff brick, fritted glass and the Pilkington Planar fin wall.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Heights within 0.1 m of lidar on every wing and the max Z is 34.8 vs DSM 34.74. Plan IoU (tolerant) is 0.991. Two entrance door sets are sunk about 0.45 m below the sidewalk. |
| Massing | 4 | Every wing, step, terrace, the vault, the tower, the high block and the penthouses match all 8 obliques. The whole field-level substructure at the west end (curved plaza deck, loading yard, retaining walls) is missing. |
| South / Forbes facade | 4 | Base, Coulter prow, recess, canopy, SE glass corner, loggias and window rows (3 above the base) match Street View. The panel-vs-brick split on the east block is doubtful and the signage is blank. |
| East / quad facade | 4 | Arcade with bronze columns, porch, Planar fin wall, NE glass box and window groups match the 2017 pano and the obliques. The only ground imagery is from 2017. |
| West / field + S Neville facade | 2 | The upper faces, tower and podium terraces are good. From S Neville St the main visible element, a 13 m concrete substructure with a curved cantilevered plaza and service doors, is just a smeared terrain cliff. |
| North facade | 3 | Consistent with Google 3D obliques (court notch, NE box, stair slot), but there is no ground-level imagery. The court geometry north of y 60 is still unresolved (builder's own note). |
| Roofs | 4 | Vault profile, penthouses, PV and mech match lidar (vault p95 0.20 m). One raised mech deck is missing and there are 4 tiny roof pinholes. The vault glass colour is wrong. |
| Model quality (web) | 3 | 34,107 tris, 15 clearly named materials, no flipped outer faces, almost no coplanar overlap. But there are no UVs on any mesh, 1,062 unmerged primitives, about 3.7k tris hidden behind opaque glass, and all glass is opaque. |

## Lidar metrics

`verify_against_lidar.py` (whole `TEPPER`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.08 m | ≤ 0.3 ✔ |
| roof_residual_p95_abs | 0.63 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.07 m | |
| iou_lidar (raw) | 0.935 | ≥ 0.95 ✘ (DSM edge smear, see below) |
| iou_lidar_tolerant | 0.991 | ✔ |
| iou_osm | 0.873 | OSM outline is coarse |
| cells lidar-only > 1 m | 69 | |
| cells model-only > 1 m | 0 | |
| model_max_z / dsm_max | 34.80 / 34.74 | |

My reading of the numbers:
- **Raw IoU (0.935).** The miss is the one-cell DSM edge smear. The tolerant IoU confirms the walls are in place.
- **The 69 lidar-only cells.** Most are trees: (−37,−42), (−34,−41), (8,50), (41–45,66–69) and (72,36) are 4–7 m blobs. The real miss is at (−59,−6) and (−55,−14), which is the west plaza deck (defect 1).
- **Worst cells.** They point to real but small rooftop misses: (22–27,−19) at 27.3 vs 29.7, and (25,48) at 27.3 vs 31.0 (defects 7 and 9). (−20,−17) is a roof pinhole (defect 8).

Per-part roof residual (model − DSM, flat cells only):

| Part | n | bias med | abs med | p95 |
|---|---|---|---|---|
| Forbes wing | 910 | −0.09 | 0.09 | 0.48 |
| North wing | 683 | −0.05 | 0.07 | 0.46 |
| Atrium / vault | 534 | −0.07 | 0.08 | 0.20 |
| Central tower | 335 | −0.08 | 0.09 | 0.58 |
| High block | 322 | −0.10 | 0.10 | 0.64 |
| Podium / terraces | 174 | −0.04 | 0.09 | 0.94 |
| Rooftop mech | 137 | −0.02 | 0.11 | 0.90 |
| Coulter / base | 102 | −0.02 | 0.04 | 0.50 |

Floor-to-floor is 4.49 m (L2 9.35, L3 13.84, L4 18.33, L5 22.81, roof 27.30). That matches the window rows in the three Forbes panos and the 2017 quad pano. Five storeys above the Forbes entry matches the published "five stories".

## Prioritized defects

### HIGH

**1. West field-level substructure missing (S Neville St / NW corner of the Forbes wing).**
- **Where:** about x −72…−52, y −30…0, z −12…+1. It is next to `M_WestStairTower`, `FSW_W_North_Skin`, `M_FieldTerrace_Ramp` and `FSW_Deck_N_Skin`.
- **Evidence:**
  - Street View, 499 S Neville St (Mar 2025, h 95), and the Google 3D close oblique from (−95,40) h 135 both show:
    - a curved, cantilevered concrete plaza deck at Forbes sidewalk level, carried on a round column
    - a loading / service yard under it at field level, with dumpsters
    - two roll-up doors, a dark louvre / glazing band and tall board-formed retaining walls
  - The DSM has a deck at z ≈ 1 over x −66…−54, y −18…−6, overhanging a DEM at −7…−11 at x −66…−62.
  - The model has nothing there. REF_terrain renders as a jagged 13 m clay cliff. This is the first thing a player sees walking up S Neville.
- **Fix:**
  - Model the deck slab (top about 1.0, curved edge with radius about 8 m) and the round column.
  - Model the retaining walls (−12 → 1), the service-yard floor at about −12, 2 roll-up doors, the louvre band and a deck guardrail.
  - Clip or flatten the terrain under it.

### MEDIUM

**2. Entrance doors sunk below grade.**
- `FSW_Coulter_Doors_Doors` at (−13.4,−36.8), the main Forbes entrance:
  - Its sill is at 3.00, but the DEM directly outside is 3.42–3.51.
  - The builder's own notes put the Coulter floor at about 3.4.
- `FSW_Base_W_Doors_Doors` at (−52.8,−35): its sill is at 1.50 against a grade of 2.0.
- **Fix:** raise the sills to grade (about 3.4 and about 2.0). Check that the curtain-wall bottom rails follow.

**3. No UVs, and draw calls not merged.**
- All 395 meshes have no UV layer, so brick coursing, frit, panel joints or lightmaps are impossible unless the game uses triplanar shading.
- There are 1,062 object × material primitives. `export_glb.py` does not merge them, which is heavy for a web scene.
- **Fix:**
  - Add box/cube-projected UVs at 1 unit = 1 m, at least on the skins and massing.
  - Join by material at export (for example gltf-transform `join` / `flatten`, or join in Blender per collection and material).

**4. Atrium vault and fin wall use the generic dark opaque glass.**
- `MAT_Glass` is base (0.10,0.14,0.18), which is about sRGB 89/105/118, with alpha 1. It is shared by `M_Atrium`, `FCR_Vault_*` and `FCR_Atrium_EastFin_CW`.
- In the Google top-down and every oblique, the vault and fin wall read pale aqua / white-green (fritted). The Street View windows read blue-green.
- Because the glass is opaque, the interior detail is invisible:
  - `FCR_Vault_Structure` (3,024 tris)
  - the fin-wall glass fins and truss inside `FCR_Atrium_EastFin_CW` (712)
  - `FCR_Atrium_Balconies_*`
- **Fix:**
  - Give the vault and fin wall their own `MAT_VaultGlass` (light aqua about (0.55,0.72,0.70), slight frit).
  - Either make it semi-transparent with a simple interior floor, or delete the hidden structure and save about 3.7k tris (11%).

**5. Forbes east-block cladding split is doubtful.**
- **Where:** `FSW_S_East_Skin`, x 18.8 → about 27.8.
- **What:** the model has a brick zone about 9 m wide between the light-panel zone and the SE glass box.
- **Evidence:**
  - 4818 Forbes (Nov 2024) shows smooth light panels running right up to a narrow (about 2 m) coursed buff-brick pier beside the glass box. The pier and the wall face the same direction, under the same light.
  - The same pano and 4763 Forbes show the west block uniformly pale. The light-panel / brick split at x ≈ −32 on `FSW_S_West_Skin` cannot be seen.
  - Note that the 2017 overcast quad pano shows the brick as distinctly tan, so the `MAT_Brick` colour itself is plausible.
- **Fix:** re-check against a close Forbes Street View. Probably narrow the brick at x 18.8–27.8 to about a 2 m pier and use `MAT_FacadePanel` for the rest.

**6. North elevation unverified at ground level.**
- **Where:** `FNE_N_NorthE_Skin`, `FNE_N_Court_*`, `FNE_N_NorthW_Skin`.
- **What:** window rows, court ribbons, loading doors and the stair foot come only from Google 3D. Street View has no coverage.
- **Unresolved (builder notes):**
  - The court diagonal north of y 60.2. The real court is up to 1.4 m wider; `FNE_N_CourtW_Skin` stands in that triangle.
  - The stair from the landing at 6.6 down to grade at x < 46.5.
- **Fix:**
  - Widen the court triangle (31.9,60.2) → (30.3,62.8).
  - Obtain a CMU/MRY north elevation photo if one exists.

### LOW

**7. Missing raised rooftop mech deck on the Forbes east roof.**
- **Where:** x 18–30, y −25…−15.
- **What:** the DSM is a continuous 28.7–29.8 surface. The model is the 27.3 roof with separate boxes `M_RoofMech_05/07/14` and a gap at (22–27,−19).
- **Fix:** add a slab or platform at about 28.7 to 29.8 under the units.

**8. Roof pinholes at re-entrant corners.** Each is about 0.2–0.4 m and shows through to the lower roof:

| Location | What |
|---|---|
| (−20.2,−17.0) | high block, `FCR_HighB_S1_Skin` / `FCR_HighB_SN_Skin` corner: falls through 32.8 → 27.3 |
| (11.6,−2.2) | high block / vault SW gable |
| (36.8,40.8) | `FCR_NE_Plenums` / vault NE gable |
| (−14.0,−36.6) | base roof / Coulter prow, 9.5 → 6.2 |

**Fix:** extend the parapet or skin ends by 0.3 m, or add filler quads.

**9. North-wing mech spine end.**
- `M_NorthWing_MechSpine` runs to x 14.9, where the DSM is flat roof (27.3) at (15–16,47).
- A tall unit or duct riser at about (24.5,47) is missing: DSM 31.0 vs model 29.6.
- **Fix:** trim the spine to x ≈ 19 and add a box at about (23.5–25.5, 44–50) to 31.0.

**10. Coplanar overlaps (z-fight risk).**

| Faces | Location | Area |
|---|---|---|
| `FSW_Coulter_6_CW` vs `FSW_Coulter_7_CW` | (−3.0,−33.2,10.5) | 1.5 m² |
| `FCR_Atrium_WestGlass_CW` vs `FCR_Tower_SW_Skin` | (9.65,19.55,21.9) | 1.5 m² |
| `FSW_N_TerrBack_CW` vs `M_ForbesWing` | (−27.0,−15.4,22.8) | 0.8 m² |
| `FSW_Base_S1_CW` vs `FSW_Base_S2_CW` | (−39.9,−35.55,9.55) | |

**Fix:** offset one face by 2–5 mm or trim the overlap.

**11. Signage absent.**
- The `FSW_Canopy_Canopy` sign band is blank. Street View shows "CARNEGIE MELLON / TEPPER SCHOOL OF BUSINESS" letters on the canopy fascia.
- The "DAVID A. TEPPER … SCHOOL OF BUSINESS" sign wall at the SE corner base, about (40,−31), is not modelled.
- **Fix:** add a text decal or low-poly letter meshes.

**12. Hidden internal faces between abutting massing volumes.**
- Each volume was inset 0.3 m, which leaves 0.29 m internal voids with full faces:
  - `M_CentralTower` / `M_Atrium` / `M_NorthWing`
  - `M_ForbesWing` / `M_WestStairTower`
  - the podiums
- Their cost is small (the massing is 959 tris), but they inflate the overdraw area. Optional cleanup.

## What checked out
- No floating parts.
- No visible flipped normals: a backface-culled render from 4 headings showed no holes.
- No corner slits at the tower / north wing, stair tower / wing or porch / north wing junctions in close renders.
- Every massing bottom is below grade.
- 15 materials, all sensibly named. Every glass material contains "Glass" (`MAT_Glass`, `MAT_SpandrelGlass`, `MAT_GlassRail`).
- Triangle count is 34,107 against the stated 70k budget.

## Fixes after review

Pass 4, 2026-11-30. Source: `facade_src/fixes.py` (new, runs last) plus small edits to the three facade scripts.
The whole chain was re-run from the scripts: `south_west.py` → `north_east.py` → `core_roofs.py` → `fixes.py`
(each re-runnable; re-running the unmodified chain first reproduced the reviewed model exactly, 34,107 tris and the
same lidar metrics).

| # | Defect | What was done |
|---|---|---|
| 1 | West field-level substructure missing | Modelled from Street View 499 / 485 S Neville St (Mar 2025), the Google 3D top-down and the 1 m DSM/DEM (`FIX_West_RetainingWall`, `FIX_West_PlazaDeck`). Board-formed retaining wall on the street, outer face x −69.3 (DSM edge between x −70 and −69), y −39.5 → −15.4, footing −12.6, parapet 1.1 m above the plaza grade (lidar 1.7–3.4), with the dark louvre band high on the wall and two louvred service doors at street level. Curved plaza deck (top 0.4, parapet 1.3, lidar 1.1–1.6) on a circle C (−59.65, −15.4), R 9.65 fitted through the DSM deck edge, tangent to the wall line and to the deck's straight north edge (y −5.75) that runs to the building; deep curved fascia over the yard, full-height wall where the planted bank rises. Round column (r 0.4) at (−64.0, −7.9). Loading yard under the deck at street level (−11.65) with a back wall at x −63 carrying two ribbed roll-up doors, a south wall with two slot windows and a door. **Terrain:** the 1 m DEM smears the 13 m wall into a slope from x −72 to −66, so `data/terrain_patches.json` (new, applied by `pipeline/build_terrain.py`) lowers the street/yard nodes to −11.7 and raises the plaza nodes to the plaza grade; every one-cell terrain step is hidden inside a wall ≥ 1 m thick (wall solid x −69.3 → −67.95, yard south wall y −16.05 → −14.95, back wall x −63 → −61.95). The landscape's stand-in `drive_wall_*` retaining walls (29 lines, up to 3 m above the plaza) were removed from `data/landscape/tepper_quad.json`. |
| 2 | Entrance doors sunk below grade | `FSW_Coulter_Doors` sill 3.0 → **3.45** (DEM 3.42–3.51), `FSW_Base_W_Doors` 1.5 → **2.0** (DEM 1.98–2.04), both with a threshold bar. All other entrances were sampled against REF_terrain: the SE corner entrance (`north_east.py`, No. 4765) was also 0.47 m low, 6.15 → **6.6** (DEM 6.62). Porch (9.25 vs 9.27–9.29), café / north-wing doors (9.25 vs 8.9–9.3), arcade (9.0 floor on its plinth above the falling grade), tower door (1.5 vs 1.35–1.63) were fine. The curtain-wall bottoms already run below grade. |
| 3 | No UVs, unmerged draw calls | Box-projected UVs (1 unit = 1 m, local axes: u along the wall, v up on facades) on all 284 mesh datablocks. Export is optimized with gltf-transform (`--palette false --instance false --prune-attributes false` so material names and UVs survive): 1,062 object×material parts → **13 meshes / 17 primitives**. |
| 4 | Vault + fin wall in dark opaque glass | New `MAT_GlassVault` (0.55, 0.72, 0.70), roughness 0.12, on the vault glazing, the Planar fin wall, its glass fins and the atrium west glass (`core_roofs.py`). `MAT_Glass` stays dark for punched windows and storefronts. The glass stays opaque, so the hidden `FCR_Vault_Structure` (3,024 tris) and `FCR_Atrium_Balconies_Slabs` are kept in the blend but set hide_render, which keeps them out of the export and the lidar check. |
| 5 | East-block cladding split | Confirmed with Street View 4818 Forbes (Nov 2024, close view h 10, pitch 20): smooth light panels run up to a narrow coursed brick pier beside the SE glass box. `FSW_S_East_Skin` is now `MAT_FacadePanel` from u 0 to 26.1 and brick only from the projecting fin (u 26.1) to the corner. The west block split at x ≈ −32 was kept: Street View 4763 Forbes (Nov 2024, pitch 25) shows visible coursing on the pale masonry east of the left panel bay. |
| 6 | North elevation / court | Court widened north of y 60.2 to the lidar diagonal: the triangle (31.86, 60.23) – (31.73, 62.95) – (30.27, 62.88) above 18.66 is cut out of `M_NorthWing` (exact boolean, green-roof floor, brick face) and split out of the skins and two L4/L5 window groups on `N_CourtW` / `N_NorthW` / `N_Court`; a diagonal parapet to 28.0 continues `Court_WedgeDiag` and the court parapet (19.75) runs along the widened north edge. Still no ground-level imagery of the north side (no Street View there); not changed otherwise. |
| 7 | Raised mech deck missing | Metal deck at 29.0 under the units on the Forbes east roof (x 21.6–28, y −23.3…−15.2). |
| 8 | Roof pinholes | Filler blocks at (−20.1, −17.0) to 32.80, (11.6, −2.3) and (12.1, −2.7) to 32.18, (36.6, 40.9) to 29.5. A 0.05 m ray grid around each now hits no 27.3 roof. (−14.0, −36.6) is not a hole: it is the open exterior nook between the base and the Coulter prow, where the ray hits the door head. |
| 9 | North-wing mech spine | Spine and its flanges trimmed to x 18.3; duct riser 23.4–26.4 × 43.8–50.2 to 31.0 (DSM 31.0) with a 30.0 plenum beside it. |
| 10 | Coplanar overlaps | `FSW_Coulter_7_CW` moved 10 mm out, `FSW_Base_S2_CW` 5 mm out and 4 mm up, `FSW_N_TerrBack_CW` and `FCR_Atrium_WestGlass_CW` 5 mm out. |
| 11 | Signage | Not done (still blank sign band). |
| 12 | Internal faces | Not done (small cost). |

### Verification after the fixes
- **Lidar** (`verify_against_lidar.py`, whole TEPPER): tolerant IoU **0.9912** (was 0.9911), roof median **0.08 m**, p95 **0.60 m** (was 0.63), model-only cells beyond 1 m **0**, lidar-only 68 (was 69), model max z 34.80 vs DSM 34.74.
- **Model:** 31,993 exported triangles (34,107 before; −3.1k hidden interior, +0.8k new parts), 17 materials.
- **Web export:** `public/models/tepper.glb` 663 KB (meshopt, quantized positions, float UVs), 13 meshes / 17 primitives
  (draw calls), 31,993 triangles, 17 materials with their names (the app's glass detection works on `*Glass*`).
- **App** (headless, 960×540, clear 14:00): Forbes eye level, quad and S Neville St views and the aerial were checked.
  The model sits where the procedural block was, on grade (Forbes sidewalk, quad arcade/porch, the patched west street
  and plaza), the vault and fin wall read as pale glass, nothing black or missing. The model's quantized Int16
  positions made the player collider's `mergeGeometries` fail (no collision at all), so `buildCollider`
  (`src/player.ts`) now copies positions to Float32. Not checked yet: the `?debug` colouring and the scripted walk into a
  wall after that fix.
- **Landscape:** the stand-in `drive_wall_*` lines are removed from `tepper_quad.json` in the working tree, where the
  tepper_quad landscaping pass is rewriting the spec (it excludes the model's west base); its `sw_drop_parapet`/rail at
  x −68.6 stand inside the model's retaining wall and can go.
