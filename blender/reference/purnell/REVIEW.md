# Purnell Center for the Arts: independent fidelity review

Reviewer pass (PASS 3), 2026-12-01. I reviewed the model only and changed nothing. All checks were headless and the
blend was never saved. Frame: X = east, Y = north, Z = NAVD88 − 272 m. Grid G (u, v) is the one in NOTES §1
(TH = −15.6°). `u = x·cosTH + y·sinTH`, `v = −x·sinTH + y·cosTH`.

Evidence used:
- `verify_against_lidar.py` on the whole `PURNELL` collection, and `node scripts/hero.mjs stats purnell`.
- My own probes, all headless: DSM / DEM / lidar points at the lidar-only cells; ground under every door object
  (ray onto `REF_terrain`); a coplanar-face scan across all 316 objects; closed-volume / signed-volume checks on
  the massing; backface-culled WORKBENCH renders (no holes showed).
- Google Maps 3D (Dec 2026 imagery). I looked at a top-down view, then obliques at headings 0 / 45 / 90 / 135 /
  225 / 315 (tilt 60), plus a close look at the SW pavilion and the bridge landing from heading 30. The 180 and 270
  views did not load because the camera clipped into Warner Hall or the page stalled.
- Matching Blender cameras at the same headings (`ob000…ob315`, `top`), close obliques (`c045`, `c090`, `c135`)
  and one eye-level view on the Pausch-bridge deck line. All renders ran under `render-lock.mjs`.
- No Street View of my own: Chrome stopped responding during the Street View burst. For the Cut arcade I rely on the
  builder's matched-pano notes (NOTES §10, eye checks 1–4) and on the 225/315 obliques.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roofs within 0.04 m median (p95 0.315 m), 0 model-only cells, max Z 43.47 vs DSM 43.54. Plan sits on the lidar edges. Raw tolerant IoU 0.849 misses the 0.97 target. Trees, the unmodelled Pausch bridge and the NW deck account for the miss; I spot-checked the sample cells and they are trees, DSM edge smear or the bridge. |
| Massing | 4 | All volumes match the top-down view and the obliques: fly tower, north-light monitor, both gabled pavilions, the two-tier rotunda, north box and penthouse, and the 33.2 / 31.47 step. Three things are missing or wrong: the glazed slope on the south bar, the multi-storey glass bay at the bridge landing (a facade element, but it reads as massing), and most of the rooftop units. |
| East / Cut facade | 4 | The 16-bay two-storey arcade, piers, attic windows, cornice, SE-pavilion green oriel on piers and SIGN_1 banner all agree with the 225/315 obliques. Cut-side doors are up to 0.65 m above the DEM inside the arcade because there is no arcade floor (defect 5). |
| South / rotunda facade | 3 | The rotunda drums, window tiers, lantern and SE pavilion are good. The SW pavilion's south face is wrong: the model has a 3 × 5 window grid, but imagery shows an almost blank buff wall. The tall glazed curtain-wall bay where the Pausch bridge lands is missing. The bridge door floats 7 m above grade. |
| West facade | 2 | The model has a 5 × 3 office-window grid, a lunette and a 4 × 2 lower row. Google 3D (90/135/45) shows a mostly blank wall with **one** row of about 7 squat windows just under the top string course, small vents, and a loading-dock canopy at the north end. The SW-pavilion gable end with its tall green oriel is right. |
| North / Forbes facade | 3 | The main-block north face (6 × 2 windows) and the north-box windows are consistent with the 135/225 obliques. The loggia doors are sunk about 0.4 m into the Forbes grade. The red "Drama" banner at the Forbes/Cut corner is left out as temporary, but it is still there in the 2026 imagery. |
| Roofs | 4 | Pavilion standing-seam roofs, fly-tower parapet and coping, monitor glazing and the lantern roof all match the lidar. The roof scatter is thin: the model has 3 units where Google shows about 15. The fly-tower parapet band is 0.4 m narrower than the lidar. The south-bar ridge is opaque where imagery shows a dark glazed strip. |
| Ground contact | 3 | Most Cut and SE doors are within 0.1 m of grade, and the scenery door is within 0.07 m. Exceptions: the Pausch-bridge door is 7.0 m above the DEM (the bridge does not exist in the sim), the loggia doors are 0.35–0.45 m buried, and the south arcade doors are 0.6–0.7 m above the interpolated DEM with no floor slab. |
| Model quality (web) | 4 | 13,700 tris (budget 60k), 316 objects, every mesh UV'd and material-assigned. 15 clearly named materials, 3 glass materials named correctly, and SIGN_1 carries `text`. Massing is closed and outward (positive signed volume, 0 non-manifold edges), and backface culling shows no holes. Proxies: SHADOW 586/3000, COLLIDER 5190/8000. Two problems: pavilion roof-shell soffit faces are coplanar with the brick walls (z-fight), and the fly tower uses `MAT_BuffBrick` though it is visibly paler. |

## Lidar metrics

`verify_against_lidar.py` (`MODEL_COLLECTION = "PURNELL"`), re-run by me. The numbers are identical to `hero/verify.json`.

| Metric | Value | Target | |
|---|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 | ✔ |
| roof_residual_p95_abs | 0.315 m | ≤ 1.0 | ✔ |
| roof_bias_median | −0.02 m | | |
| cells_model_only_beyond_1m | 0 | 0 | ✔ |
| iou_lidar_tolerant | 0.849 | ≥ 0.97 | ✘ (raw) |
| iou_lidar | 0.788 | | |
| iou_osm | 0.947 | | |
| cells_lidar_only_beyond_1m | 776 | | |
| model_max_z / dsm_max | 43.47 / 43.54 | | |

My reading of these numbers:
- **The IoU miss is real.** It is not a modelling error in the building, but a sign-off should record it as a waived
  target. I probed the sample lidar-only cells:
  - (173, −133) is DSM edge smear in the parking-notch corner. It has 1 point, at 31.5.
  - (139, −155) and (135, −167) are on the west drive. Their point spreads are 15.3–20.6 and 14.8–19.7 over a DEM
    of 12.7. That is tree canopy, possibly with the loading canopy of defect 2.
  - (126, −190) and (132, −196) are the Pausch-bridge deck and trees at about 9–10.
  - (144, −210) is a tree south of the rotunda (72 points, 14.8–21.9).
  - The Cut-side samples at G u 229–231 are the tree row.
  - The builder's vegetation-excluded IoU of 0.970 is plausible. Nothing at roof height lies outside the model.
- **Worst cells.** These are small, real misses:
  - (155–174, −160…−173): model 42.65 vs DSM 43.37–43.43. This is the fly-tower parapet band. The lidar band is
    about 2.2 m wide and the model's is 1.8 m (defect 10).
  - (158–160, −138…−144): model 34.2 vs DSM 33.2–33.5. A rooftop unit sits about 1.5 m off the lidar bump, which is
    at about G (190, −94); the model unit is at about G (192, −96) (defect 10).

## Prioritized defects

### HIGH

**1. West facade fenestration does not match imagery.**
- **Where:** `PF_W_Main_win_{2.0,6.0,10.0,14.0,18.0}_{18.3,22.8,27.4}`, the lunette on `PF_W_Main_Skin` at G v −106.6,
  `PF_W_Main_win_{35.0…47.6}_{13.8,18.3}`. The wall runs world (148.0, −129.8) → (130.9, −191.1).
- **Evidence:**
  - Google 3D at 90° (from the Gates side) and 135° (from the NW) both show the same thing. The main-block west
    wall is plain buff with **one** horizontal row of about 7 squat, wider-than-tall windows (≈ 3 × 2 m, ≈ 8 m
    centres, heads about 1.5 m under the 30.4 string course). That is the band at roughly z 27–29.
  - Below that row there are only a few small vents / grilles.
  - None of the model's 3-storey office grid or the lunette is visible.
  - Compare my `c090` and `c135` renders with the same Google views.
- **Fix:**
  - Delete the 15 north office windows and the lunette.
  - Add one row of about 7 windows (≈ 3.0 × 1.9 m, sill ≈ 27.0) spread evenly from G v −88 to v −134.
  - Keep lower-level openings only where they were seen. The south-end lower rows (v −120…−135, z 13.8/18.3) are
    hidden by trees in every view, so drop them, or keep at most 1–2 small windows near the SW pavilion.

**2. West service side: loading-dock canopy missing. The scenery door is unverified.**
- **Where:** north end of the west wall, around G u 177.5, v −88…−100 (world ≈ (147, −140)), at the west-drive grade
  of about 16.
- **Evidence:** Google 3D 90° and 135° show a dark flat canopy over a recessed loading dock at grade, with trucks
  parked at it. The model has no canopy there. The 5.2 × 7.6 m `PF_W_Main_scenery_26.2_12.7` (G v −114) cannot be
  seen in any view because of trees and the NSH roof.
- **Fix:**
  - Add a canopy about 9 m wide × 2.5 m deep at about z 20, with a dock door (or two) under it on the west wall.
  - Keep the scenery door, but note in NOTES that it is inferred from the program.

**3. SW pavilion south face is almost blank in reality. The model gives it a full window grid.**
- **Where:** `PF_S_SWPav_win_{2.1,6.1,10.1}_{9.3,13.8,18.3,22.8,27.4,32.2}` (16 objects) on `PF_S_SWPav_Skin`.
  The face is G v −148.8, u 177.5→195.1 (world ≈ (131.0,−195.0)→(148.0,−199.7)).
- **Evidence:**
  - Google 3D at 45° and the close heading-30 view over the Pausch bridge show this face as plain buff masonry,
    lit by the sun.
  - It has at most one small slot window high on the west edge. The only glazing is the tall oriel on the west
    gable end, which is modelled correctly.
  - Compare with `c045`, where the model shows a 3 × 5 grid plus attic lights.
- **Fix:** Remove the grid. Leave the face plain, or add at most one small high window near the west corner. Add the
  string courses or a base course so the wall does not read as bare massing.

**4. Glazed curtain-wall bay at the Pausch-bridge landing is missing.**
- **Where:** the re-entrant corner between the SW pavilion (u 195.1) and the rotunda lower drum, at the bridge
  landing. That is around G u 193–200, v −149…−156 (world ≈ (142…147, −196…−201)), next to `M_SouthBar_SWStep`
  and `PF_S_RotLo28_*`.
- **Evidence:** Google 3D at 45° and from heading 30 show a multi-storey dark glass wall with vertical mullions in
  this notch. It runs from about the bridge deck (17.6) up to about the 31.5 cornice, and the bridge deck runs
  straight into its base. The model has brick plus the canopied door `PF_S_RotLo28_door_0.2_17.6` (see the
  eye-level render on the bridge line).
- **Fix:**
  - Model the notch faces as a glazed bay from 17.6 to about 31.0: `MAT_Glass` with `MAT_WindowFrameGreen`
    mullions at about 1.5 m, and a transom at each floor (22.1, 26.6).
  - Put the bridge entrance in its base and drop the separate canopy.
  - Below 17.6, where the hillside exposes it, the wall is masonry.

### MEDIUM

**5. Pausch-bridge door floats 7 m above grade (the bridge exists nowhere in the sim).**
- **Where:** `PF_S_RotLo28_door_0.2_17.6`, world (145.9, −201.3). Door bottom is at 17.60 and the DEM is 10.5–10.6.
- **Evidence:** `data/landscape/gates_purnell.json` notes that the bridge "is NOT modelled -- needs a structure".
  The Gates hero only has its own landing.
- **Fix:** Either of these:
  - Add a short bridge-deck stub to the hero (deck at 17.5, about 3 m wide, running 6–8 m SW from the door along
    the bridge axis, with parapets and the first pier) and flag it as part of a future bridge structure.
  - Or record it in the manifest / integration notes so the integrate step adds the bridge.

Do not lower the door, because 17.6 is correct.

**6. No arcade floor. Cut doors float up to 0.7 m above the interpolated DEM.**
- **Where:** the Boolean-cut arcade of `M_EastRange`, 4.8 m deep, along the Cut. Doors `PF_E_CutBack_*` all have
  their bottoms at 17.45. The DEM is 16.77–16.82 under `PF_E_CutBack_sdoor_7.3_17.5` (world 178.9, −187.5) and
  16.94–17.06 under `PF_E_CutBack_door_11.6_17.5`. Further north it is 17.13–17.50.
- **Evidence:** No floor / slab / paving object exists in `PURNELL`. The DEM under the arcade is interpolated
  under the roof.
- **Fix:**
  - Add an arcade floor slab: `MAT_Concrete` or the paving material, top at 17.45, from the back wall to the pier
    line, along the whole 78 m.
  - Give it a 0.15–0.3 m nosing or step where the outside Cut grade is lower (south end).
  - Give it a collider, `cm_collide = 1`.

**7. North loggia doors are buried about 0.4 m.**
- **Where:** `PF_N_LoggiaBack_door_3.2_16.7` (world 192.0, −121.6) has its bottom at 16.72 vs a DEM of
  17.10–17.18. `PF_N_LoggiaBack_door_6.2_16.7` (189.1, −120.8) is at 16.72 vs 16.96–17.06.
- **Fix:**
  - Raise the loggia doors and the loggia floor line to about 17.15, the Forbes-side grade at the loggia.
  - Or add a loggia floor slab at 17.15 and move the doors to sit on it.
  - Check `PF_N_LoggiaBack_win_*` sills by the same offset.

**8. Pavilion roof-shell soffit faces are coplanar with the brick walls (z-fighting).**
- **Where:**
  - `PF_Roof_SWPav` vs `M_SWPavilion`: a 5.5 m² face at (142.66, −181.81, 35.27), normal N (the north eave
    above the 33.2 roof). Also two 1.9 m² faces at (148.7, −192.9, 36.05) and (150.3, −187.1, 36.05), normal E
    (the east gable above the south bar).
  - `PF_Roof_SEPav` vs `M_SEPavilion` / `M_EastRange`: a 5.3 m² face at (177.73, −195.29, 31.35), and two 1.3 m²
    faces at (167.8, −199.1, 32.08) and (168.9, −195.0, 32.08).
  - In each case `MAT_Soffit` (dark) sits exactly on `MAT_BuffBrick`.
- **Fix:** Delete those vertical faces from the roof shells, since the wall already closes them, or move them
  0.02 m outward.

**9. Fly tower material is too dark and too warm.**
- **Where:** `M_FlyTower` and `M_FlyTower_Parapet` use `MAT_BuffBrick`.
- **Evidence:** In every Google oblique (0/45/90/135/225/315) the stage house reads as a pale grey-white smooth
  surface. It is clearly lighter than the buff brick ranges below it, and the parapet band is a slightly different
  tone.
- **Fix:** Give the fly tower its own pale material, `MAT_StageHouseRender` (≈ #CFCBC2, rough, no brick). Use a
  slightly darker band for the parapet / coping courses.

### LOW

**10. Roof details.**
- **(a) Fly-tower parapet band.** It is modelled 1.8 m wide and the lidar band is about 2.2 m. This causes the
  worst cells at (155–174, −160…−173), where the model is 42.65 and the DSM about 43.4. Widen the inside of the
  band to 2.2 m.
- **(b) Rooftop unit placement.** The unit near world (159, −142), top 34.2, sits where the DSM is 33.2–33.5.
  Shift it onto the lidar bump at G (190, −94).
- **(c) Rooftop clutter.** Google top-down shows about 15 units / vents: a cluster of about 5 near the NW corner, a
  row of about 5 along the monitor's north side, and several on the main roof. The fly-tower roof has a row of
  4–5 smoke hatches, not one strip. Add simple boxes; the triangle budget has plenty of room.
- **(d) South-bar glazing.** `M_SouthBar_Ridge` (u 195–215, v −142.6…−141.2) is opaque. The 0° and 315° obliques
  show a dark glazed sloped strip, a skylight, along the south bar between the SW pavilion and the lantern. Give
  its sloped faces `MAT_SkylightGlass`.

**11. Forbes corner banner.**
- The red vertical "Drama" banner at the NE corner of the north block, on the Forbes face next to the corner arcade
  bay (≈ world (201, −120), z 20–27), is still there in the Dec 2026 3D imagery.
- It looks as permanent as SIGN_1, which is the same banner type. Add it as `SIGN_2` (`text`: "Drama", or the
  full wording once read from Street View).

**12. Window-frame / reveal coplanarity (minor).**
- Each `PF_S_RotLo*_win_*` and `PF_S_SEPav_win_*` has one upward face coplanar with its skin, at the sill / reveal
  bottom. It sits inside the reveal and is unlikely to flicker at game distances.
- Offset the frame bottoms by 0.01 m when the facade script next runs.

## What is good (keep)

- **Lidar fit.** It is excellent for a 5-volume hillside building: 0.04 m median, and 0 model-only cells. The
  cornice-line convention (brick face inset 0.35 m, cornice back out to the lidar edge) is applied consistently.
- **The Cut arcade.** 17 piers / 16 bays, 4.8 m deep, two storeys, architrave at 25.55–26.0. Together with the
  SE-pavilion oriel on stone piers and the SIGN_1 banner, it is the signature view, and it matches.
- **Rotunda geometry.** Concentric drums at R 14.95 / 8.8 with stepped cornices. The window tiers follow the grade
  falling to the SW.
- **Clean, budget-friendly scene.** 13.7k triangles, shared `PM_*` modules, every object tagged with `cm_part`,
  and all detail tagged `cm_collide = 0`.

## Re-verification after fixes

- Re-run `node scripts/hero.mjs verify purnell`. Defects 1–4 and 6–9 do not change the roof metrics; 10a–b should
  lower p95.
- Re-run `hero.mjs stats purnell`.
- Re-render the 45° / 90° / 135° obliques against Google 3D.
- Render an eye-level view on the bridge line (eye (128.7, −195.0, 18.4) → target (146, −201, 20)) to check the
  glass bay and the bridge stub.

## Fixes after review

PASS 4, 2026-12-01. Every fix is scripted. **`src/fixes.py` is now the entry point for the whole model.** It execs
`facades.py` up to its UV section (which execs `massing.py` first), adds the new elements to the child collection
`PURNELL_FIXES`, then runs the UV / `cm_part` / save tail. In-place edits in `massing.py` and `facades.py` carry a
`[review N]` tag. Before deciding the geometry for 2, 5 and 10, I re-probed the raw lidar points (`ref.json`).

| # | Defect | Fix |
|---|---|---|
| 1 | West fenestration | The office grid, lunette and south lower rows are gone. There is now **one row of 7 windows**, 3.0 × 1.9 m with sill 27.0, evenly spaced from G v −88 to −134 (7.7 m centres), plus 3 small louvred vents at 22.6. |
| 2 | Loading dock | The lidar does not support the review's 9 × 2.5 m canopy at about 20. It shows a flat **hood at 21.4** in the G u 177 cells only (about 1.5 m deep) over v −90.5…−103.5. The 19.6 returns at u 175–177, v −87…−94 are box-truck roofs (drive grade 16.2), and there is a **raised platform at 17.5** over u 172.5–177.5, v −95…−103 (DEM 16 → 12.6 below it). I modelled the hood (21.1–21.4) and two overhead dock doors (3.0 × 3.3, sill 17.55) at v −92 (truck bay, 1.23 m dock face, bumpers) and v −99 (on the platform). The platform is concrete at 17.55 with railings on its outer and south edges and `cm_collide = 1`. The scenery door is kept, and NOTES now says it is inferred. |
| 3 | SW pavilion south face | The grid is removed. One small high window (1.0 × 1.6 at 32.2) sits near the west corner, with the base course and the 17.35 / 31.4 string courses. |
| 4 | Bridge-landing curtain wall | Lower-drum segments 25–31 (angles 187.5°–240°, G u 193–200, v −149…−159) are now a dark curtain wall from 17.6 to 30.95, in `MAT_Glass` with green mullions at about 0.95 m and transoms at 22.1 and 26.6. Below 17.6 they are masonry with no bands. The old canopy is dropped. |
| 5 | Floating bridge door | Lidar: the deck centreline is y = −202.55 − 0.17 (x − 140), about 4 m between the rails, 17.27 at x 137 rising to 17.5 at x 142. A flat landing at 17.55 runs from x 142.5 to the drum between the rails at y −201 and −206. The door moved to the segment on that axis (**segment 29**, sill 17.6, in the base of the curtain wall). `PF_BridgeLanding` adds the landing plus a 5.5 m deck stub (x 137 → 142.5), with glass parapets and a metal top rail (teal glass per the `gates_purnell` landscape notes), `cm_collide = 1`. One concrete support column is inferred (not seen). The bridge from x 97 to 137 is still unmodelled, so **the integrate step must flag it** (OSM `way/158105937`). Because the stub ends open in the air, it can only be reached through the building. |
| 6 | Arcade floor | `PF_E_Cut_ArcadeFloor`: a concrete slab with its top at 17.45 from the back wall to a 6 cm nosing in front of the pier line, over the full 78 m. A lower step (top 17.15, 0.34 m deep) runs along the bays where the Cut grade is below 17.05, which is the south end. `cm_collide = 1`. Every Cut door now sits within 0.07 m of the slab. |
| 7 | Buried loggia doors | The loggia floor is 17.15 (`LG_FL`). Doors are at 17.15, windows at 17.95, and a slab with its top at 17.15 has a 6 cm nosing and `cm_collide = 1`. |
| 8 | Roof-shell z-fight | `gable_shell(grow=…)` pushes the shell 3 cm outward on the edges whose wall is not inset: SW pavilion north and east, SE pavilion north and west. Those fascia / soffit faces no longer lie in the brick planes. |
| 9 | Fly-tower material | `M_FlyTower` now uses `MAT_StageHouseRender` (0.81, 0.80, 0.76). The parapet band and the two courses use `MAT_StageHouseTrim` (0.70, 0.69, 0.66). |
| 10a | Parapet width | The `massing.py` parapet ring is now set per side from the lidar: W 2.2, S 2.2, N 2.0, E 1.4 m. The lidar band is narrow on the east side, so a uniform 2.2 m would have put the deck under the parapet there. |
| 10b | RTU placement | Units are re-fitted to the lidar bumps. `RTU_A` is a 1 m wide duct/unit at G u 189.55–190.6, v −94.5…−86.8 (34.15). `RTU_B` is at u 189.55–191.45, v −119.45…−117.55 (34.6), and `RTU_C` at u 206.55–209.45, v −106.45…−104.55 (34.5). |
| 10c | Roof clutter | The lidar roof is clean apart from 6 small fans (33.5–33.6), now added as 0.6 m boxes. The extra Google clutter is under the lidar's resolution, so I did not model it. The fly-tower strip is now **4 smoke hatches**, split at the lidar dips (u 203 / 207 / 211), plus one small unit by the south parapet (43.1). |
| 10d | South-bar skylight | The top and long faces of `M_SouthBar_Ridge` use `MAT_SkylightGlass`; the ends stay metal. |
| 11 | Forbes banner | **SIGN_2** (`text` "Drama", `MAT_SignBanner`, 1.25 × 7.0 m, z 21.6–28.6) hangs on the brick pier between the corner arcade bay and the loggia. |
| 12 | Sill coplanarity | The `win_mod` sill top is 12 mm above the reveal floor, which applies to every window. |
| UVs | | Box-projected UVs (1 unit = 1 m) are applied to every mesh, including the new ones, in the facades tail. |

**Ground contact after the fixes** (ray down from 0.7 m in front of each door onto colliding geometry + `REF_terrain`):
- All 11 Cut doors are within 0.07 m.
- The loggia doors are at 0.00 m.
- The rotunda entrances are within 0.05 m, and the bridge door is 0.05 m above the landing.
- The only flag is the v −92 dock door, at 1.23 m over the truck bay. That is intended: a truck dock face with bumpers.

**Lidar after the fixes** (`hero.mjs verify purnell`):

| Metric | Before | After | Target |
|---|---|---|---|
| roof_residual_median_abs | 0.04 | **0.04** | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.315 | **0.28** | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | **0** | 0 ✔ |
| iou_lidar_tolerant | 0.849 | **0.862** | ≥ 0.97 ✘ (waived: trees, the unmodelled bridge span and the bridge stairs, as above) |
| iou_osm | 0.947 | 0.930 | (drops because the dock platform and bridge landing lie outside the OSM outline) |
| model max z | 43.47 | 43.47 | DSM 43.54 |

The remaining worst cells are as follows:
- The fly-tower west parapet edge, at u 194.5 (one-cell smear).
- The SW-step roof at (147–148, −198…−200), where the model is 31.5 and the DSM 32.2. That is `M_SouthBar_SWStep`'s neighbour; it is under 0.75 m.
- The `RTU_A` north tip, which is off by 0.7 m.

**Stats**:
- Blender: 293 objects, 11,948 triangles, 17 materials (including `MAT_SignBanner`). SHADOW 586 / 3000, COLLIDER 4886 / 8000.
- Packed `public/models/purnell.glb`: **347 KB**, 8 visual meshes / **16 primitives**, plus SIGN_1, SIGN_2 and the 2 proxies. It has 11,924 visual triangles and `_GLASSID` baked (814 open / 4116 punched glazing triangles).

**Renders** (WORKBENCH, render lock held) were taken from the SW oblique, the west wall, eye level on the bridge line and Forbes. They show the curtain-wall bay, the landing and stub, the blank west wall with 7 windows, the hood and platform, the paler stage house, SIGN_2 and the loggia slab.

**Export note.** I used `node scripts/hero.mjs export purnell`, which is `export_glb.py` with `MODEL_COLLECTION = "PURNELL"`, `OUT_GLB = public/models/purnell.raw.glb`, proxies and extras. I then ran `scripts/model-pack.mjs` with `--glass-id`, which replaces the old `gltf-transform optimize` line. The repo's `node_modules` lacks `@gltf-transform/*`, so an unmodified copy of `model-pack.mjs` ran from an isolated scratch install of the locked versions (core / extensions / functions 4.5.1, meshoptimizer 1.1.1). The `.raw.glb` is deleted.
