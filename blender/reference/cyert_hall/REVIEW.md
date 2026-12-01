# Cyert Hall: independent fidelity review

Reviewer pass, 2026-12-01. I reviewed the model only and changed nothing: the .blend was never saved and every probe and
render script ran read-only from my temp dir.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers marked **G** are in the builder's grid frame
(u along TH = −15.06°, v toward Forbes; `x = 0.96566u + 0.25981v`, `y = −0.25981u + 0.96566v`).

Evidence used:
- `verify_against_lidar.py` (whole `CYERT_HALL`), my own per-object roof residuals, a raw-point roughness split of the
  lidar-only cells, a 360° × 40-height horizontal ray ring and a 0.75 m vertical ray grid (flipped first hits and faces
  of different objects within 4 mm), and DEM samples at every door, entry and base.
- WORKBENCH renders: top-down (ortho), 8 obliques (heading 0–315°, tilt 60°, 150 m from (130, −80, 15)) and 9 eye-level
  views (eye = DEM + 1.6), including the builder's four pano poses, the NE entry (2 views), the south court, the east
  walk and the SW corner.
- Google Maps: 2D satellite top-down, plus 3D obliques from the N (h 180), S (h 0) and E (h 270) at tilt 60, about 100 m up.
  Nothing was saved.
- Street View:
  - 4921 Forbes Ave (Nov 2024), h 170: NE entry, steps, ramp, sign and bay 5.
  - East walk between Cyert and Warner (Nov 2017), h 216: the east strip.
  - South service court (Jun 2019), h 15: south face (mostly behind trees).
  - The NW Forbes pose at (103.7, −47.4) returned no pano.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.16 m, zero model-only cells. Max z is 28.03 vs DSM 28.00. Every part's roof is within 0.1 m except the 3-cell NorthBay4 sample (−0.25). The IoU target miss comes from trees (checked independently below). |
| Massing | 4 | Main core, 5-bay Forbes sawtooth, west wing, south bays, east strip, two monitors, two roof boxes and the HVAC all match the top-down and the N/S/E obliques. Missing: the low HVAC pad / duct curb (lidar). Unresolved: the monitors read bright white and possibly sloped in Google 3D. |
| North / Forbes facade | 3 | Bay count, stepping, rounded grey corner columns, curved tops, about 6 lites per bay and about 10 rows on bay 5 all match Nov 2024 Street View. But the main entrance is buried by terrain, the Warner-side wall floats, and bay 5's entry face is a 4 m brick wall (defects 1–3). |
| East facade (east strip) | 4 | Low glass, grey band and bullnose roll match the 2017 pano. The base is a 0.8 m brown brick band where the pano shows a low dark-grey kick strip, and there are 3 glass rows instead of the builder's own count of 4. |
| South facade | 3 | Brick base (about 1.3–1.5 m in the 2019 pano) under a long glass wall with a grey top band is consistent. Most of it is hidden by trees, and there is no current imagery. Unverified, not wrong. |
| West facade | 4 | The 4 m brick service storey, roll-up and man doors on grade (DEM 8.16–8.20), the louvred SW enclosure, and glass above all agree with the builder's 2020 pano. I could not re-check it on Street View myself. |
| Roofs | 4 | Deck, parapet roll, monitors, boxes, HVAC and fans are within 0.1 m of lidar. Missing: the 0.3–0.8 m pad / curb wrapping the HVAC (worst residual −0.71 m). Monitor finish is too dark against the imagery. |
| Ground contact | 2 | Service doors and most bases are good. The Forbes entrance storefront sill (12.9) sits up to 3.4 m under REF_terrain, so it is invisible and unreachable. The canopy's Warner-side wall hangs 2.4 m above the landing. |
| Model quality (web) | 3 | 27,752 tris (budget 60k), 14 well-named materials, all glass is `*Glass*`, UVs on every mesh, no flipped first hits, 4 negligible near-coplanar pairs, `SIGN_1` text OK, detail collection `cm_collide = 0`. But 17.6k tris (63 %) are the bullnose eaves, which are tessellated every 0.25 m along straight edges. |

## Lidar metrics

`verify_against_lidar.py` (whole `CYERT_HALL`; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.16 m | ≤ 1.0 ✔ |
| roof_bias_median | 0.00 m | |
| iou_lidar (raw) | 0.762 | |
| iou_lidar_tolerant | **0.830** | ≥ 0.97 ✘ (gate 0.95 ✘): trees, see below |
| iou_osm | 0.926 | |
| cells lidar-only > 1 m | 466 | |
| cells model-only > 1 m | 0 | = 0 ✔ |
| model_max_z / dsm_max | 28.03 / 28.00 | |

**IoU miss: confirmed as vegetation.** Splitting the 466 lidar-only cells by raw-point spread, 431 have an in-cell
point std ≥ 0.3 m or fewer than 3 points (tree crowns). Without them the tolerant IoU is **0.985**.
- The 35 "smooth" leftovers are dense crown cores, not missing structure:
  - Forbes street trees about 2 m north of bays 1–3: (122–123, −58…−60) and (148–150, −55…−58), DSM 15–18 over DEM 10.4–11.5.
  - Trees NW and SW of the west wing: (95–108, −61…−89).
  - The tree belt between the east strip and Warner Hall: (159–166, −73…−85), G u ≈ 175, v −32…−40. DSM 21.5–25.5 over the 16.4 east walk, with birches visible in the 2017 east-walk pano.
- I recommend `hero.mjs verify --accept-iou "Forbes street trees, NW/SW trees and the Cyert–Warner tree belt; IoU excluding rough (vegetation) cells 0.985"`.

Per-object roof residual (model − DSM, flat cells):

| Part | n | bias | abs med | p95 | worst |
|---|---|---|---|---|---|
| M_Main | 862 | −0.00 | 0.03 | 0.17 | −0.71 at (142, −96), G (162.1, −55.8): HVAC pad, defect 6 |
| M_WestWing | 102 | +0.08 | 0.08 | 0.11 | +0.13 |
| M_EastStrip | 29 | −0.03 | 0.05 | 0.54 | −0.55 at (153, −98): parapet roll edge |
| M_NorthBay5 | 28 | +0.02 | 0.03 | 0.28 | |
| R_SkylightGlazing | 26 | −0.01 | 0.01 | 0.03 | |
| M_SouthBayE / NorthBay3 / RoofBoxW / RoofBoxE / SWEnclosure | 4–17 | ≤ 0.08 | ≤ 0.10 | ≤ 0.15 | |

## Prioritized defects

### HIGH

**1. Forbes main entrance buried in terrain.**
- **Where:** `F_EntryGlass` / `F_EntryFrame` (storefront plane G v −24.77, u 169.9–172.8; world (157.6, −68.1) → (160.4, −68.8)), under `M_NECanopy` / `F_EntryCanopy`.
- **What:**
  - The storefront runs from 12.9 (the landing) up to the 15.85 soffit.
  - The 1 m DEM smears the 16.4 east walk across the recess: REF_terrain is 16.31–16.36 at the storefront foot and 12.4 at the canopy's north edge.
  - In `close_entry` / `sv_entry` a 3.4 m terrain ramp fills the whole recess up to the soffit. The doors cannot be seen or reached.
- **Evidence:** Street View 4921 Forbes (Nov 2024, h 170).
  - About 6 curved concrete steps and a railed ramp rise only about 1 m from the sidewalk (12.4) to a landing at about 13.0–13.4.
  - The dark storefront and the light "CYERT HALL" letters on the dark fascia sit at the back of that landing.
  - The fascia is level with about the 4th glass row of bay 5, which fits a 15.85 soffit over a landing at about 13.
  - This confirms the builder's canopy reading. Only the ground is wrong.
- **Fix:**
  - Add a terrain patch to `data/terrain_patches.json` (integrate step, shared file): mode `set`, z 13.0, `id: cyert_ne_entry_landing`. Polygon in world x/y = the canopy footprint G (169.3…174.0, −24.8…−19.8): `[[157.05,-67.93],[161.59,-69.16],[162.89,-64.33],[158.35,-63.10]]`.
  - Set `ENTRY_Z` to the patched landing (13.0) instead of the DEM max.
  - Hide the one-cell step to the 16.4 east walk inside a ≥ 1 m thick retaining wall on the Warner side (defect 2).
  - The steps and ramp from Forbes belong to landscaping (`data/landscape/…`). Flag them for that pass.

### MEDIUM

**2. Canopy's Warner-side wall floats.**
- **Where:** `F_EntryCanopy`, concrete part at G u 174.0–174.3, v −24.8…−19.8, world about (162.4, −66.8).
- **What:** its bottom is `demG(174.6,−22.3) − 0.5` = 15.36, so it is a 0.45 m strip hanging under the canopy at 15.36–15.80. Grade below it is 13.5 at the north end. Street View shows a full-height concrete wall here, from the landing up to the canopy, retaining the east walk.
- **Fix:** model it as a solid retaining wall from the landing (13.0 − 0.5) to 16.4 (east-walk grade + a 0.1 m coping), and to the soffit where it carries the canopy. Make it ≥ 1 m thick (u 174.0 → 175.0) so it can hide the patched terrain step.

**3. Bay 5's entry-side face is a 4.6 m brick wall.**
- **Where:** `F_Base_NorthBay5_0` (FACADE_EAST), G u 169.3, v −24.8…−18.8, world about (157.8, −65.0). Brick runs 11.79 → 16.36.
- **What:** `base_top = gmax + 0.4` picked up the smeared 15.88 DEM. In reality this face looks onto the entry landing at about 13. The Nov 2024 pano shows glass to near landing level beside the recess, with no tall masonry.
- **Fix:** after the terrain patch, clamp `base_top` on this run to landing + 0.4 (about 13.4) so the curtain wall (rows, mullions) runs down to it. More generally, sample the base grade from the patched terrain (or cap it at the min-grade + 1.5 m) for runs that face a recess.

**4. Bullnose eaves use 63 % of the triangle budget.**
- **Where:** `R_Eave_*` (Main 9,478; EastStrip 2,968; WestWing 2,114; NorthBay1–5 and SouthBayW/E 644–1,134 each). That is 17,606 of 27,752 tris; `MAT_MetalPanelDark` holds 20,468.
- **What:** `eave()` subdivides every flat edge into 0.25 m segments to resolve exposure, then emits one 7-quad profile slice per segment and never merges collinear slices.
- **Fix:** after the exposure test, collapse consecutive collinear segments with the same exposure into one span. Only corner arcs keep their 6 segments. Expect about 1.5–2k tris for all the eaves, which frees about 15k tris for missing detail (defects 5–7). Optionally drop the profile to 4 segments.

### LOW

**5. East strip base material and row count.**
- **Where:** `F_Base_EastStrip_1` (FACADE_EAST, 39 m along G u 173.9), brick 15.78 → 17.17; `F_MulH/MulV_EastStrip_1`.
- **What:** the 2017 east-walk pano shows the glass running down to a low dark-grey kick strip (about 0.3–0.5 m), not brown brick. The rounding up to the 17.17 row line leaves 3 lite rows. The builder counted 4 under the band.
- **Fix:** on east-strip runs use `MAT_MetalPanelDark` (or concrete) for a 0.4 m base, start the rows at about 16.8, and get 4 rows.

**6. HVAC equipment pad / duct curb missing.**
- **Where:** main roof around `M_HVAC`. Lidar 25.1–25.7 along G v −57…−56.4 for u 153–161, 25.3–25.4 at u 160–161, v −56…−54, and a 25.6–25.7 pad at u 153–154, v −57…−54. World about (136…144, −93…−98).
- **What:** the model is the bare 24.9 deck there. These are the verify worst cells (DSM 25.1–25.6 vs 24.9).
- **Fix:** add a 0.7 m metal curb / duct box (G u 153.0–161.3, v −57.4…−56.4, top 25.65), a 0.4 m pad strip east of the unit (u 159.3–161.3, v −56.4…−53.3, top 25.3), and the west pad (u 153.0–154.3, v −57…−53.3, top 25.7). This also matches the builder's note "a 25.7 pad sits on its west side".

**7. Skylight monitors too dark.**
- **Where:** `R_SkylightGlazing`, `MAT_SkylightGlass` (0.55, 0.62, 0.66, metallic 0.3).
- **What:** in the 2D top-down and the N and S Google obliques, both monitors read bright white / pale. From the N they look like sloped faces. The model renders them mid-grey, darker than the roof membrane.
- **Fix:** lighten to about (0.78, 0.82, 0.85) with metallic 0 (or white-framed glazing). The lidar tops are flat (26.95 / 27.15), so keep the form.

**8. Small brick-base shortfall at the west wing's north face.**
- **Where:** `F_Base_WestWing_2`, bottom 8.77 against a grade minimum of 8.60 near the NW corner, G (113.3…114, −34.3), world about (100.5, −62.6).
- **What:** a 0.17 m sliver of `MAT_GlassDark` massing shows under the brick.
- **Fix:** take `zbot = min(gmin) − 0.6` over the full run plus its corner arc. Equivalently, sample the grade at 0.5 m out as well as 1 m out.

**9. Near-coplanar pairs (cosmetic).**

| Faces | Location | Gap |
|---|---|---|
| `R_SkylightGlazing` / `R_SkylightRibs` | G (145.9, −43.1), z 25.5 | glazing at +0.02 inside the rib boxes |
| `F_Bands_Main_2` / `F_MulV_Main_2` | G (134.0, −56.4), z 16.0 | |
| `F_Bands_NorthBay1_1` / `F_MulV_NorthBay1_1` | G (122.3, −33.0), z 12.0 | mullion end faces |
| `M_Main` roof / `R_Eave_Main` inner foot | G (131.75, −55.75), z 24.88 vs 24.90 | |

Each occurs at fewer than 6 of about 13k rays. **Fix:** optional. Offset the glazing to +0.07 (outside the ribs) and drop the eave foot to 24.85.

**10. Notes / docstring mismatch.** The `facades.py` docstring says the corner radius is R 1.0 m, but the code (`RC = 0.8`) and NOTES say 0.8. Fix the docstring.

## What checked out
- **Placement and heights:** every volume's top is within 0.1 m of lidar.
- **Openings:** the west service doors sit exactly on grade (sill 8.16, DEM 8.16–8.20).
- **Normals:** no flipped first hits in 13,344 horizontal rays or the vertical grid.
- **Roof:** no holes in the roof footprint.
- **Ground contact:** every massing bottom is below grade.
- **Materials:** 14 materials, all `MAT_*`. Glass naming passes. UVs on all 194 meshes.
- **Collections and sign:** `SIGN_1` carries `text = "CYERT HALL"` and `cm_collide = 0`. `CYERT_HALL_MULLION_DETAIL` has `cm_collide = 0`.
- **Proxies:** the shadow (872 tris) and collider (3,946 tris) proxies are within budget (`hero/stats.json`).
- **Forbes front vs Nov 2024 Street View:** the bay sawtooth (5 bays, each about 3 m further north), the rounded grey corner columns, the curved roof edges and the about 1.5 m lite module all match.

## Fixes after review

Pass 4, 2026-12-01. All fixes are in `src/facades.py`, which still re-runs `massing.py` first, so one run
rebuilds the whole model: `blender -b blender/cyert_hall.blend --python blender/reference/cyert_hall/src/facades.py`.
The pass-3 script is unchanged apart from the edits below.

| # | Defect | What was done |
|---|---|---|
| 1 (high) | Forbes NE entrance buried by the smeared DEM | `ENTRY_Z` = **13.0**: the storefront (`F_EntryGlass`, frame, door transom at +2.4) now runs from 13.0 to the 15.85 soffit. New `grade()` returns 13.0 inside `ENTRY_PATCH_G` and the DEM elsewhere; every base and corner height uses it. **Terrain patch for the integrate step** (not written here, because `data/terrain_patches.json` is shared; it is also in the manifest as `terrainPatchNeeded`): `{"id": "cyert_ne_entry_landing", "mode": "set", "z": 13.0, "polygon": [[155.28,-68.71],[161.17,-70.29],[161.48,-69.13],[162.74,-69.47],[164.04,-64.64],[156.89,-62.72]]}`. In G this is u 167.8-175.2, v -24.8..-19.8, plus u 167.8-173.9 down to v -26.0. It is deliberately 1 m wider than the review's polygon, into bay 5 and the east strip, because a preview with the patch applied to REF_terrain in memory showed one-cell terrain spikes at the storefront/bay 5 corner when the grid nodes next to the walls were left unpatched. With the wider polygon the recess is a flat landing (`entry_sv`/`entry_obl` renders). **Steps and ramp** from the Forbes sidewalk (about 12.4) up to the landing belong to the landscaping pass. |
| 2 (medium) | Floating 0.45 m strip as the Warner-side wall | Replaced by `F_EntryRetainingWall` (FACADE_EAST, collides): solid concrete, G u 174.0-176.6, v -25.8..-18.8, from 12.5 up to a 16.5 coping (0.1 m over the east walk), and 1 m past the canopy toward Forbes. It is 2.6 m thick so the one-cell terrain step from the 13.0 landing to the 16.4 walk (patch edge at u 175.2, ±1 grid cell) falls inside it. The canopy fascia now stops at the wall (u 174.0). |
| 3 (medium) | 4.6 m brick base on bay 5's face into the recess | It falls out of `grade()`: `F_Base_NorthBay5_0` now tops out at **13.4** (landing + 0.4), with the curtain wall (3 bays, 8 rows) down to it. |
| 4 (medium) | Eaves at 17.6k triangles | `eave()` still resolves exposure on 0.25 m pieces, but now keeps only ring vertices and the run ends, so each straight edge is one span. The model total is **10,368 tris (27,752 before)**, with the same profile (K = 6) and corner arcs. |
| 5 (low) | East strip base / rows | East-walk faces of `M_EastStrip`: 0.4-0.5 m dark kick strip (`MAT_MetalPanelDark`, top 16.85), then **4 equal glass rows** up to the band at 19.68. |
| 6 (low) | HVAC curb / pads missing | `R_HVACCurbPads`, refitted to a 0.5 m DSM map around the unit (the review's boxes left 0.75 m residuals at their ends): duct curb G u 157.8-162.5, v -57.2..-55.8, top 25.60; concrete pad east u 159.3-161.5, v -55.8..-52.4, top 25.35; pad west u 153.0-154.3, v -56.5..-53.3, top 25.20. The worst roof cell is now 0.55 m (it was 0.71). |
| 7 (low) | Skylights too dark | `MAT_SkylightGlass` (0.78, 0.82, 0.85), metallic 0. |
| 8 (low) | Glass sliver under the west wing's NW base | Every brick or kick base now runs down to its volume's bottom (`Z0[name]`, DEM min - 1), so no massing glass can show under it. |
| 9 (low) | Near-coplanar faces | Skylight glazing 0.04 m proud with ribs 0.12 m deep (was 0.02 / 0.06), and the eave inner foot at roof - 0.05 (24.85). Band/mullion end faces were not changed. |
| 10 (low) | Docstring radius | R 0.8 m. |
| UVs | | Box-projected UVs (1 unit = 1 m) on every mesh: the builder meshes as before, plus a final pass over all objects in `CYERT_HALL`. |

### Verification after the fixes
- **Lidar** (`hero.mjs verify --accept-iou`, the tree reason above): roof median **0.03 m**, p95 **0.16 m**, model-only cells
  beyond 1 m **0**, tolerant IoU 0.8312 (was 0.8297; the 462 lidar-only cells are the tree crowns), model max z 28.03 vs DSM 28.00.
  `gate_missed` is empty. The only target missed is the IoU (trees), which is waived in verify.json and the manifest.
- **Budgets** (`hero.mjs stats`): 10,368 tris, 14 materials, glass naming ok, `SHADOW_CYERT_HALL` 874, `COLLIDER_CYERT_HALL`
  3,985, no collapse.
- **Pack** (`hero.mjs pack --glass-id`): `public/models/cyert_hall.glb` **304.3 kB**, 8 meshes / **14 primitives**, 10,366 tris,
  glass ids on 4 glazing primitives (290 open / 82 punched tris), `hero/pack.json` ok.
- **Renders** (WORKBENCH, REF_terrain patched in memory, never saved): NE entry at Forbes eye level and an oblique, plus a roof oblique.
  The storefront is visible and reachable from the landing, the canopy fascia and SIGN_1 are intact, and the skylights read light.
- **Manifest**: `data/heroes/cyert_hall.json` (hideProcedural none: no other OSM building way overlaps the footprint;
  way/1001793197 in the reference neighbours is across Forbes), 3 eye-level viewpoints, sources, `terrainPatchNeeded`.
