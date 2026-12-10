# Tech House: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model, and I changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. The scripts are in `renders/review/`:
- `rv_audit.py`: object audit (bounds in grid G, bottom against the DEM, materials, `cm_collide`, UV layers), massing
  closure, buried / high openings, a polygon-clipped coplanar scan across objects, a rough inward-normal scan, and a
  0.25 m top-down ray grid over the roofs for holes. Output in `audit.txt`.
- `normals.py`: a ray test for skin faces that point into the massing, and the main E skin's bottom edge measured
  against the wing roof surface.
- `multi.py`: WORKBENCH renders: top, 8 obliques, 11 eye-level views, 2 Street View matches and 7 close-ups.
- `probe.py`: dumps the faces of given objects inside a grid-G box.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `tech_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.55°):
`u = x cos + y sin` runs ENE (larger u = garage), `v = −x sin + y cos` runs NNW (larger v = the drive). The model is
`TECH_HOUSE` in `blender/tech_house.blend`, built by `src/massing.py` and `src/facades.py`. It has 34 mesh objects,
3,766 tris, 8 materials and 0 signs.

Evidence used:
- `hero.mjs verify tech_house --accept-iou "<the builder's reason>"` and `hero.mjs stats tech_house`, re-run. Both are
  identical to the facade pass.
- The builder's `src/iou_cells.py` and `src/resid.py`, re-run. Their output is identical to NOTES.md.
- `rv_audit.py` and `normals.py` (above).
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`, and 8 obliques `obl000` … `obl315` (40 m out, 40 m up, numbered by the world heading the camera looks toward);
  - eye level: `w_front`, `w_entry`, `nw`, `n_drive`, `ne_garage`, `e`, `se`, `s`, `sw`;
  - `pano12` and `pano6`, from the two 2007 Street View positions (grid (386.7, −601.2) and (386.6, −592.0));
  - close-ups: `chim`, `dormer`, `wing_join`, `hood`, `ejoin_s`, `ejoin_n`, `garage_n`.
- Google Maps, Dec 2026, viewed only. Nothing was saved or traced.
  - Satellite / 3D top-down: the grey hip roof with a chimney near the apex, the low wing strip on the E side, the darker
    flat garage roof NE opening to the drive, and canopy S and SE. The plan and roof layout match the model.
  - Street View, Jul 2007, "12 Roselawn Terrace", heading 100, zoomed. The W front is cream lap siding. Ground floor: a
    narrow / wide / narrow triple N of centre. Upper floor: three singles (N, middle, over the door), with a window
    high up in the dormer. The front door is near the S corner under a hood on slim columns. **The hood has a shallow
    gabled (pedimented) top over an arched opening**, not a flat top (defect 2).
  - Street View, Jul 2007, "6 Roselawn Terrace", heading 125. The NW corner shows the N face cream in 2007, with a
    multi-light ground-floor group and an upper window. The low wing is visible. The garage is white with a **dark
    band at the roof edge** (defect 5).
  - No newer Street View exists down the private street.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | The raw-point roof check (`src/resid.py`, re-run) gives 1,569 main-roof returns, median \|r\| 0.046 m, p95 0.140, bias +0.007, and 451 wing-roof returns, median \|r\| 0.029, p95 0.088. Ridge 33.36 = ground 24.3 + 9.06, which matches the published ~9 m. The plan totals ~174 m² (main 82 + wing 37 + garage 55) against the OSM 176.6 m². The "~292 m²" in the notes reads as floor area: 2 × 82 + 37 + 55 = 256 m² above grade, plus a basement. The model sits on the lidar, which is 0.5–1 m W of OSM. `cells_model_only_beyond_1m` 0. |
| Massing | 4 | Two-storey near-pyramid hip (four RANSAC planes, 25.7–26.5°), W shed dormer, chimney, one-storey E wing under an 11° hip, flat-roofed garage, entry hood: all from raw returns and all consistent with the Google top-down. Loses a point because the S wall line and the wing wall lines are assumed (canopy; stated in NOTES), and because the hood is a flat box where Street View shows a pedimented top (defect 2). |
| W front (Street View 2007) | 4 | Matches the pano well (`pano12.png`, `w_front.png`): cream lap siding with white corner boards, the triple at u 397 / v −609.9 ± 1, the red-brown door with a transom near the S corner, three upper singles in the right places, the dormer's 2-lite window, the foundation band, and 2 steps to FF 25.15. Loses a point for the hood shape (defect 2). |
| N face, wing, garage | 4 | Brick ground floor with two 4 × 2 casement groups, a white belt and cream upper storey, matching the recent Google 3D. The wing has a 3-unit N window. The garage has two white sectional doors. The 2007 pano shows the N ground floor cream, and the builder's reasoning for brick (newer imagery) is sound. Small issues: the garage-door lites (defect 4) and the coping colour (defect 5). |
| E and S elevations | 3 | Assumed (under the canopy), and plausible: window rhythm matching the W front, three upper E windows over the wing roof (seen in 3D), and a blank garage E wall. Loses two points for the bare strip between the main E skin and the wing roof (defect 1), which shows from the SE yard and from any aerial view. |
| Roofs | 4 | Grey shingle hips, white boxed eaves with fascia and gutters, a brick chimney with a corbel course, concrete cap and flue tile (34.25 vs chimney returns to 34.23), the garage's flat dark membrane with coping, and step flashing at the wing ridge. The 0.25 m ray grid finds no holes (first hits: shingle 2,254, membrane 772, white 207, concrete 33). The wing/main join is incomplete (defect 1). |
| Ground contact | 5 | Every wall skin runs 0.22–0.85 m below the DEM. No glass or door face starts below grade (0 BURIED). FF 25.15 over DEM 24.67 at the W door with a concrete landing and 2 × 0.215 m risers down to 24.69. The garage slab is 23.62 against DEM 23.5–23.7 at the doors. Downspouts end 0.01–0.02 m under grade. The ground-floor sills (25.85–25.95) sit 0.6–1.9 m above the DEM; the N / E grade falls to 23.3–23.9. |
| Model quality (web) | 4 | 3,766 / 60k tris. Glass naming ok (`MAT_Glass`, the only unculled material). SHADOW 104 / 3,000, COLLIDER 1,797 / 16,000. All 8 massing volumes are closed (0 non-manifold edges, positive volume). The ray test finds no skin face pointing into the massing; the hits are box inner faces of gutters and fascias, and the chimney cap's hidden top. Every mesh has a UV layer, and every `TRIM_DETAIL` object has `cm_collide = 0`. 8 materials = the pack's 8-mesh cap. Coplanar overlaps that can show are tiny (defect 6). The rest are hidden massing bottoms. |

## Lidar metrics

`hero.mjs verify tech_house --accept-iou …`, re-run 2026-12-09, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.19 m (22 cells) | ≤ 0.15 target ✘ (≤ 0.3 gate ✔) |
| roof_residual_p95_abs | 0.303 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.156 m | |
| iou_lidar (raw) | 0.4867 | |
| iou_lidar_tolerant | **0.5904** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8261 | |
| cells lidar-only > 1 m | 170 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 34.25 / 40.23 | the DSM max is canopy |

**Roof median target missed (0.19 > 0.15).** I accept the builder's explanation. Only 22 DSM cells are usable (canopy
and the 1 m step mask hide the rest). On a 26° hip, a max-surface 1 m DSM reads the top of each cell, which is 0.33 m
(median of 44 cells, `resid.py`) above the model at the cell centre where verify casts its ray. The flat garage roof
reads 26.55–26.60 in the DSM against point p50 / p90 of 26.34 / 26.49. Against raw returns the roofs fit to 3–5 cm.
Raising the roof would make it wrong.

**IoU waiver.** I re-ran `src/iou_cells.py`. It reproduces 171 lidar-only cells (verify now counts 170): 135 TREE
(multi-return crowns of the closed belt S / SE and the spruce W of the entry), 12 CROWN tops above 35.8, 17 OTHER
(sparse branches / shrubs W of the hood, under the canopy SE of the garage, and the shrub mass N of the garage), 6 LOW
(shrubs, the basketball hoop) and 1 NBR. **None is inside OSM, and none is Tech House structure.** The waiver is fair.
Keep the builder's reason in `hero/verify.json` and update the cell count if a fix moves it.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. Main E wall: bare strip of untrimmed massing between the wing roof and the E skin.**
- **Where:** `F_E_skin` and `F_E_detail` (`TECH_HOUSE_FACADE_E` / `_TRIM_DETAIL`), face u 405.70, v −614.90 … −605.05.
  World from (650.20, −346.15) to (645.58, −337.67).
  - The skin's bottom is a flat line at z0 = `WROOF z_ridge + 0.02` = **28.66**, with a bottom cap. It steps to
    28.89–28.95 at the window reveals.
  - The wing roof against the wall (`normals.py`, at u 405.8) is 27.90 at v −614.8, rising to 28.60 at
    v −610.35 … −608.53 and falling to 28.00 at v −605.15. The step flashing covers only v −610.35 … −608.53.
  - Between them, `M_Main_Walls`' E face (plain `MAT_SidingCream` with no lap lines, 0.10 m behind the skin) shows as
    two wedges 0.7–0.8 m tall at the S and N ends, about 4 m² in all. The skin's white bottom cap reads as a false
    ledge.
  - Renders: `ejoin_s.png`, `ejoin_n.png`, `wing_join.png`, `se.png`.
- **Fix:** in `facades.py` `facade_e()`:
  - Give the skin a bottom that follows the wing roof: the wing roof at u = UE + OFF, minus 0.03, which is
    `S z = 139.221 − 0.0272 u + 0.1631 v` S of −610.35, the ridge 28.64 between, and `N z = −68.241 − 0.0213 u − 0.1734 v`
    N of −608.53.
  - The simplest way: keep the rectangle from 28.66 and add two cream gusset pieces (trapezoids at w = OFF from that
    roof line up to 28.66, for v −614.90 … −610.35 and −608.53 … −605.05). Drop `bottom=True` on the caps, or apply it
    only along the ridge stretch.
  - Extend `laps()` and `corner_boards()` down to the roof line.
  - Extend the step-flashing strip (the `gbox(rd, UE, UE + 0.12, …)` in the trim section) along both hip segments as
    sloped strips (or 4–5 stepped boxes each).
  - Check with `normals.py`: the ESKIN_BOT rows should come within 0.05 m of WINGROOF. Re-render `ejoin_s` and `ejoin_n`.

**2. The entry hood is a flat-topped box. Street View shows a shallow pediment over the arch.**
- **Where:** `M_Entry_Hood` (`TECH_HOUSE_MASSING`, u 396.10–397.10, v −614.30 … −611.50, z 27.95–28.60), and the
  crown moulding in `F_Entry_detail` (top 28.62). World about (641.29, −348.83).
  - The 2007 pano (12 Roselawn Terrace, zoomed) shows the hood's top edges rising from both column caps to a low peak
    over the arch centre: a small gable facing the street, ridge along u.
  - The 13 lidar returns (28.0–28.65) fit a peak of about 28.65 at v −612.9 with eaves about 28.15–28.25 at the sides
    as well as they fit the flat box.
  - Renders: `hood.png`, `w_entry.png`, `w_front.png`.
- **Fix:**
  - In `massing.py`, make `M_Entry_Hood` a gable prism. Bottom 27.95, eaves 28.25 at v −614.30 / −611.50, ridge 28.65
    at v −612.90, running u 396.10 → 397.10. Its top faces become `MAT_RoofShingle`, or `MAT_WhitePanel` if it reads
    as painted metal; no new material.
  - In `facades.py`, follow the rakes with the crown moulding (two sloped boards on the W face plus the soffit) and
    keep the segmental arch below.
  - Re-run verify: the IoU and roof metrics should not move, because the hood is small and under the eave.

### LOW

**3. Assumed elevations and the brick / clapboard split.**
- **Where:** `_FACADE_S` (all), `F_Wing_E_skin`, `F_Wing_S_skin`, `F_Garage_E_skin`, `F_Garage_S_skin`, and the main E
  window positions. These are all under the canopy.
- The N ground floor (and the wing N) is brick from recent Google 3D, but cream in 2007. The W front stays cream
  because no newer view of it exists.
- I found no newer evidence either way. The choice is reasonable, but the W ground floor may also be brick now.
- **Fix:** no change. Say so in the manifest `note`.

**4. Garage-door lites straddle the top joint and run across the stiles.**
- **Where:** `F_Garage_N_detail` (`_TRIM_DETAIL`). Two glass bars, one per door: u 410.52–412.52 and 413.72–415.72,
  z (slab + 2.15) − 0.60 … − 0.32 = 25.17–25.45. World about (650.15, −333.88) and (652.96, −332.35).
  - The top sectional joint is at slab + 1.6125 = 25.23, and the three stiles run behind the bar.
  - The result reads as one black letterbox slot per door, not a row of panel lites (`garage_n.png`, `ne_garage.png`).
- **Fix:** in `facade_garage()`, put the lites inside the top section only (z joint + 0.06 … zt − 0.10, that is
  25.29–25.67), and split each into 4 lites between the stiles, with 0.08 m margins.

**5. Garage coping colour.**
- **Where:** `F_Roof_caps` (`_ROOFS`): the white coping round the garage roof (N, E, S), z 26.28–26.41.
- The 2007 pano from the NW shows a dark (brown / black) band at the garage roof edge over the white walls.
- **Fix:** optional. Use `MAT_RoofMembraneDark` for the coping's outer faces, or for the whole coping (no new
  material). The evidence is one low-resolution 2007 frame, so leaving it is acceptable.

**6. Tiny coplanar overlaps at window casings.**
- **Where:** `F_W_detail` / `F_W_skin`, `F_S_detail` / `F_S_skin`, `F_N_detail` / `F_N_skin`, `F_E_detail` /
  `F_E_skin`, `F_Wing_E_detail`, `F_Wing_S_detail`, `F_Dormer_detail`.
  - The casings' inner side faces (`MAT_WhitePanel`) are coplanar with the skin's reveal faces (`MAT_SidingCream`).
  - That is about 45 hits, each ≤ 0.013 m², about 0.3 m² in all (`audit.txt`, COPLANAR). They can flicker as thin
    lines in the reveals up close.
- **Fix:** optional. In `casing()`, inset the inner edge by 0.005 m, or start the casing at the reveal. The garage-door
  head overlap is the same material and doesn't matter.

**7. No basement openings where grade falls away.**
- **Where:** the main N and E walls and the wing N wall. The DEM is 23.3–23.9 there, against FF about 25.15. The brick
  below the N casement sills (25.85) is up to 1.9 m of blank wall at u 403–405.
- **Fix:** none required (not seen). If the landscape pass finds a bulkhead or areaway (the 25.4–25.5 band under the N
  eave at u 403–407.5), model it then.

**8. Signs.** No sign or house number is legible in any view. Having no `SIGN_` panels is correct.

**9. Site items (not this hero):** the spruce W of the entry and the closed tree belt S and SE. Their crowns overhang
the S eave, so expect `tree_hero_clash` hits: shrink `r` or acknowledge them; don't delete real trees. Also the shrub
mass and basketball hoop N of the garage, the hedge along the N wall, the yellow curb and walk of the turning area,
and the drive. These belong to the landscape / tree specs.

## Notes for the export lane

- **Fix order:** defect 1 (`facade_e()` gussets, laps, corner boards and flashing), then 2 (`M_Entry_Hood` gable and
  the hood trim), then 4. Defects 5 and 6 are optional.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou "<reason>"`, `stats`, `export` and `pack`.
  - Re-run `renders/review/rv_audit.py` (no new COPLANAR beyond the casing slivers, ROOF_HOLES 0) and
    `renders/review/normals.py` (ESKIN_BOT within 0.05 m of WINGROOF).
  - Re-render `ejoin_s ejoin_n wing_join hood w_entry garage_n` with `multi.py <outdir> <views>` inside the render lock.
- **Budgets:** plenty of room (3.8k / 60k tris, collider 1.8k / 16k). **Do not add a 9th material.**
- **Manifest:** `sources`: the CMU Roselawn housing page (context only). The `note` should record the brick / clapboard
  decision, the assumed S / E / wing layouts, and the DSM max-cell bias behind the roof-median target miss.

## Fixes after review (export pass)

Scripts backed up as `src/massing_preexport.py.bak` and `src/facades_preexport.py.bak`; `src/facades.py` (which
re-execs `src/massing.py`) rebuilds everything and saves. Check renders (WORKBENCH, inside the render lock) are in
`renders/export/` (`ejoin_s ejoin_n wing_join hood w_entry garage_n se`).

1. **Main E wall bare strip (medium): fixed.** `facade_e()` now ray-casts `M_Wing_Roof` (`roof_line()`, lowest of the
   massing face u 405.60 and the skin plane u 405.70) and adds one cream skin quad per roof segment (breaks at
   v -614.90, -610.50, -610.35, -608.53, -608.40, -605.05) from the roof line - 0.03 up to 28.66. The bottom cap is
   gone (the edge is buried in the roof). `laps()` takes a `floor` and drops courses where the roof is above them;
   the corner boards run down to the roof line. The step flashing now runs up the S hip, along the 28.64 ridge and down
   the N hip (outer face u 405.74, 0.015 m proud of the corner boards). `normals.py`: every ESKIN_BOT row is within
   0.03 m below the wing roof (e.g. v -614.90 skin 27.853 / roof 27.883, v -610.50 28.585 / 28.600, v -605.05
   27.952 / 27.982).
2. **Entry hood (medium): fixed.** `M_Entry_Hood` is a gable prism running u 396.10-397.10 (white sides and gable end,
   `MAT_RoofShingle` slopes). The ridge is 28.45 at v -612.90 and the eaves 28.15, not the suggested 28.65 / 28.25: at
   28.65 the peak ran into the sill (bottom 28.49) of the upper window over the door, so the top lidar returns at the
   wall line are that sill / window head. The flat crown moulding is replaced by an eave moulding on the N, S and W
   (three strips, no faces buried in the hood) and two rake boards up the W gable edges to the peak; the segmental
   arch, spandrel and columns are unchanged.
3. Assumed layouts / brick vs cream (low): recorded in the manifest `note`.
4. **Garage door lites (low): fixed.** Four small lites per door inside the top section only (joint + 0.06 to head
   - 0.10, z 25.29-25.67), 0.08 m in from each stile.
5. **Garage coping colour (low): done.** The coping is `MAT_RoofMembraneDark` (no new material).
6. **Casing slivers (low): fixed.** `casing()` and `corner_boards()` sit flush on the skin face (d0 = OFF, not
   OFF - 0.005); the casing head also got its underside. `rv_audit.py` (`renders/review/audit_after_fix.txt`): the
   casing / corner-board COPLANAR hits (about 45) are gone. Left: the garage door head (same material), two massing
   bottoms below grade, and one hood-slope vs rake-top hit, a false positive (the rake top is 0.02 m over the slope;
   the check compares n.p at ~740 m from the origin with float32 normals). ROOF_HOLES 0. `normals.py`'s remaining
   INWARD? hits are the inner faces of the gutters and downspout legs and the chimney corbel top (closed detail boxes
   against the walls), as before the fixes.
7. Basement openings (low): no change (not seen).

**After the fixes:** `hero.mjs verify --accept-iou` (same reason): IoU tolerant 0.5904 (waived), roof median 0.19,
p95 0.303, 0 model-only cells: unchanged. `hero.mjs stats`: 3,920 triangles, 8 materials, glass naming ok, shadow
108 tris, collider 1,953 tris (not collapsed). Pack: `public/models/tech_house.glb` 131.8 kB, 8 meshes / 8 primitives,
3,920 tris, glass id 66 punched triangles, `"ok": true`.
