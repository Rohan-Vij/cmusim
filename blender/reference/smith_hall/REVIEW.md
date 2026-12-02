# Smith Hall: independent fidelity review

Reviewer pass 3, 2026-12-01. I reviewed the model only and changed nothing: the .blend was never saved, and all my
renders and probes ran from scratch scripts outside the repo.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Model: `SMITH_HALL` in `blender/smith_hall.blend`
(42 objects, 9,754 tris, 17 materials). It was built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `verify_against_lidar.py` (whole `SMITH_HALL`), re-run by me, plus:
  - my own raw-point residuals per roof plane
  - a wall-return histogram (S/N/E/W)
  - a re-run of `src/classify_cells.py`
- Blender WORKBENCH renders: top-down, 8 obliques (heading 0–315° every 45°, tilt 60°, 95 m, 35 mm, target (−3.6, −114.4, 9)),
  and street cameras at the pano spots below (eye = ground + 1.6).
- Google Maps 3D:
  - top-down at 130 m and 290 m
  - two N-side obliques (heading 180, tilt 55–62) that show the courtyard (N) face and the rooftop flue
  - the other tilted obliques stalled while loading (the same problem pass 1 reported), so the massing comparison for the S/E/W sides rests on
    the top-down, the street views and my renders
- Street View (viewed only, never saved):
  - **Sep 2023, south path** at about (−19.3, −129.1): h 0, 60 and 310. Shows the entrance, the S face rhythm and the SW corner.
  - **Nov 2020, west lane** at about (−35, −115 ± 2.5): h 95 and 40. This is the first frontal look at the **W end**; pass 2 only had a 2007 corner view.
  - Gates roof photosphere (Sep 2022). Not decisive.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | The roof is lidar-exact: every plane sits 0.05 m above the raw-point fit (the intended `ROOF_LIFT`). S/N wall lines match 972 / 670 wall-height returns within 0.25 m. The max Z equals the DSM max (16.86). The E/W wall lines are **assumed** (the lidar has 0 E-wall returns and only scattered W returns), but they are consistent with the measured eave. |
| Massing | 4 | A single hipped block, correct in plan, height and pitch, and it matches the Google top-down. Roof furniture positions match the top-down one-for-one (see Roofs). The "brick chimney" is actually a round metal flue. |
| South facade | 4 | Matches the 2023 pano: two storeys, 3-light + transom windows, the corner narrow window, the entrance as the 4th bay from the W, the white recessed vestibule with red tile, the dark sign with the red tag, the sconces and the downspout beside the opening. The windows are probably ~0.15–0.2 m too short. Brick banding and spandrel panels are missing. The door/sidelight handing may be mirrored. |
| West facade | 2 | The 2020 pano contradicts the composition. The real face has a **narrow window at each corner on both floors** and 4 bays at about 3.35 m pitch, with the service door in the bay next to the S narrow window. The model has 4 bays at 4.10 m, no narrow windows, and the door in the end bay. The door landing is a 0.26 m block where reality is flush. The wall sign is missing. |
| East facade | 2 | No ground imagery (same as pass 2). It is modelled as 4 wide bays per floor. The W end, which is the same design, has 6 openings across (narrow + 4 + narrow), and pass 1 counted **about 6 windows across the top row** on this face from the E oblique. So the E end is very likely missing both corner narrow windows on each floor. |
| North facade | 3 | Two rows at the long-face rhythm agree with the N obliques. A **door with a light surround in the lower row, east of the rotunda (x ≈ 8–15)** is missing. There is no ground-level imagery. |
| Roofs | 4 | Lidar residual median 0.109 / p95 0.161. All 13 roof objects line up with the Google top-down. Problems: the flue is modelled as a brick stack; the cap and stack tops are coplanar (z-fight); two ridge housings are dark brown in imagery, not white. |
| Ground contact | 4 | Every wall and the main block are buried 1 m below the lowest DEM cell, so nothing floats. The vestibule floor is 4.20 against ground 4.13–4.16 (fine). Problems: a 0.30 m slot in the vestibule floor at the threshold, and the W door landing stands 0.26 m above the lane with no step or ramp. |
| Model quality (web) | 4 | 9,754 tris (seam ribs 1,920 in DETAIL), box UVs on every mesh, a clean shared material vocabulary, linked window modules, shadow proxy 188 / collider 1,060 tris. The only overlap issues are back-to-back coplanar faces (harmless with culling), the chimney cap z-fight, and louvres floating 1.2 cm off the vent boxes. Sill heights step at the corners. |

## Lidar metrics

`verify_against_lidar.py` (whole `SMITH_HALL`, re-run 2026-12-01; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.109 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.161 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.109 m | (DSM max-surface bias on an 18° slope, see NOTES §7) |
| iou_lidar (raw) | 0.765 | |
| iou_lidar_tolerant | **0.850** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.892 | |
| cells lidar-only > 1 m | 218 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 16.86 / 16.86 | |

My own checks:
- **Raw roof points against the model planes** (points within 0.35 m of the surface):

  | Plane | n | median |
  |---|---|---|
  | S | 9,057 | −0.048 |
  | N | 8,562 | −0.048 |
  | W | 1,602 | −0.056 |
  | E | 1,580 | −0.064 |

  The p10/p90 spread is within 0.07 on every plane, so the roof is a 0.05 m lift over an essentially perfect fit.
- **Wall lines.** Wall-height returns (z 5.5–12):
  - S face: peak in the bins v −123.25 / −123.0 (972 pts). The model is at −123.10.
  - N face: peak in the bins v −105.75 / −105.5 (670 pts). The model is at −105.60.
  - E face: **zero** returns.
  - W face: only 57 scattered returns at u −38 … −35.5. These are the structure west of the building, not the wall.

  So the end walls at u −35.50 / 18.32 rest on the "same 1.1 m overhang" assumption. Nothing contradicts it: the 2020 W pano shows the W eave as deep as the S one.
- **IoU waiver: I endorse it.** Re-running `src/classify_cells.py` confirms 218 lidar-only cells. Excluding only trees and no-return cells gives a tolerant IoU of **0.949** (NOTES §7 rounds the full exclusion to ~0.99). The rest are neighbours:
  - Hamburg's auditorium deck (x −24…−12, y −104…−100, 2.7–4.9 m above the DEM)
  - the west structure (below)

  None of them is Smith Hall. Suggested text, unchanged from NOTES §7:
  `--accept-iou "S garden trees + Hamburg auditorium terrace + W courtyard-classroom wall (6.9 m) fill the 6 m buffer; 0 building cells missed (src/classify_cells.py)"`.
- **The "unowned W terrace at 6.9" is real.** The 2020 W pano shows a **white precast-panel wall, about 3 m tall**, running from Hamburg's west wing east to near Smith's NW corner. That fits the GBBN "courtyard classroom clad in textured concrete panels" that Hamburg's REVIEW cites. It is absent in 2007 because it was built later (around 2014–16).
  - It is **Hamburg's** (the courtyard classroom / auditorium addition), not Smith's.
  - It is the same object as Hamburg REVIEW defect 5 ("SW courtyard structure, x −36.5…−32.5, y −112.5…−108.5").
  - **Integrate should route it to Hamburg.**

## Prioritized defects

### HIGH

**1. West end composition is wrong (no corner narrow windows, wrong bay pitch, door in the wrong bay).**
- **Where:** `FAC_W_WinLo_0`, `FAC_W_WinUp_0`, `FAC_W_ServiceDoor`, `FAC_W_Skin`, `FAC_W_Landing`, `FAC_W_Detail`.
  The wall runs (−30.86, −107.05) → (−30.10, −124.53). Local u runs from the NW corner, and world y ≈ −107.05 − u.
- **Evidence:** Street View, Nov 2020, west lane (h 95 frontal-oblique, h 40 toward the NW corner). From N to S:
  - **upper floor:** narrow | wide | wide | wide | wide | narrow
  - **lower floor:** narrow | wide | wide | wide | **door** | narrow

  The narrow windows (≈0.9 m) sit about 1.4–1.6 m from each corner, as on the long faces. The door sits under the 4th upper wide window, not at the end.
  My angular reconstruction puts the openings, measured from the S corner, at:
  - narrow 1.35
  - door / bay 4.2
  - wide 7.0
  - wide 10.6
  - wide ≈ 14.0
  - narrow ≈ 15.9

  (±0.5 m each.)
- **Model:** 4 bays at `END_BAY = 4.10` (local u 2.6 / 6.7 / 10.8 / 14.9), no narrow windows, and the door at u 14.95 (y ≈ −122.0) in the end bay.
- **Fix** (in `facades.py` west block):
  - Add `NARROW` windows at local u 1.6 and L − 1.6 on both rows.
  - Use 4 bays at pitch **3.35**, centred on the wall: local u ≈ 3.72 / 7.07 / 10.42 / 13.77, so S-corner distances ≈ 13.78 / 10.43 / 7.08 / 3.73.
  - Put the door in the bay at u ≈ 13.77 (world ≈ (−30.26, −120.8)), with a wide window above it.
  - Check the result with a camera matched to the 2020 pano.

**2. East end very likely has the same 6-across composition (missing corner narrow windows).**
- **Where:** `FAC_E_WinLo_0`, `FAC_E_WinUp_0`, `FAC_E_Skin`. The wall runs (23.67, −122.18) → (22.91, −104.70).
- **Evidence:**
  - The building is symmetric: same hip ends, same eave, same long-face corner narrows.
  - The W end shows narrow + 4 + narrow.
  - Pass 1 counted "about 6 windows across the top row" on this face in the E oblique (NOTES §5.4), which pass 2 dropped to 4.
- **Fix:** Build the E face with the same layout as the corrected W face: narrow windows at 1.6 from each corner on both rows, and 4 wide bays at 3.35. Leave out the door until it is seen.
- **Verify:** look at the Google oblique heading 270 (from the Gates side) or a Street View on the path east of Smith if one loads.

### MEDIUM

**3. North (courtyard) face is missing a door.**
- **Where:** `FAC_N_WinLo_0` / `FAC_N_Skin`, lower row, about x 8–15, y ≈ −105.2. The most likely bay is k = 2 from the NE corner (local u 11.6, world (11.3, −105.2)).
- **Evidence:** In the Google 3D obliques (h 180, tilt 55 and 62), the lower row has a door with a light (cast-stone or precast) surround, one bay wide, clearly east of the rotunda's east edge (x ≈ 6). The rest of the lower row continues at the 3.4 m rhythm.
- **Fix:** Replace that bay's lower window with a door hole (about 1.8 × 2.4 m, sill at local grade + 0.05) with a cast-stone surround and a green door, matching the S vestibule door vocabulary but flush, not recessed.
- **Confidence:** medium on the exact bay. A courtyard door is certain.

**4. The "brick chimney" is a round metal flue. Its cap also z-fights.**
- **Where:** `M_Chimney` (box 1.13 × 1.12 m, `MAT_BuffBrick`, z 12.5–16.59) and `ROOF_ChimneyCap` (`MAT_CastStone`, top 16.59) at (−10.9, −106.5).
- **Evidence:**
  - Both N obliques show a **light-grey cylindrical flue with a dark cap** rising from the N slope at the eave. It is not a brick stack.
  - In the model, the cap top and the stack top are coplanar at z 16.59 with different materials, so they z-fight.
- **Fix:**
  - Replace both objects with an 8–12-sided cylinder, radius about 0.35–0.45 m, top 16.59 (the lidar top), from below the roof surface.
  - Material: a galvanised grey (`MAT_RailSteel` or a new `MAT_FlueSteel`).
  - Add a slightly wider dark cap ring whose top is 2 cm above the pipe top, not coplanar with it.
  - Shadow and collider proxies need no change.

**5. W service door: a 0.26 m landing block where the real door is at grade, and no ramp.**
- **Where:**
  - `FAC_W_Landing`: top 4.23, lane 3.96–4.03, footprint about x −31.75…−30.17, y −122.9…−121.0.
  - `FAC_W_ServiceDoor`: sill 4.23.
  - `FAC_W_Detail`: rail.
- **Evidence:**
  - In the 2020 pano the door bottom is flush with the concrete walk.
  - The pipe rail runs **diagonally down toward the S corner** along the wall: the walk ramps down to the south.
  - In the sim the 0.26 m block is an un-stepped curb in the collider.
- **Fix:**
  - Set `z_door = g_door + 0.03`.
  - Make the landing a flush pad (top = z_door) that becomes a ramp sloping S along the wall to the SW corner.
  - Put the rail on the ramp's outer edge, following the slope.
  - Move the door with defect 1.

**6. Wide windows probably about 0.15–0.2 m too short (heads low).**
- **Where:** `WIN_H = 2.30` and `ROWS` in `facades.py`. Affects every `FAC_*_Win*` and every skin hole.
- **Evidence:**
  - Measured height/width of the wide window: 1.07 (W 2020 pano, near-frontal) and about 1.1 (S 2023 pano). With a 2.30 m width that is about 2.45–2.5 m tall.
  - The W pano gives a lower sill about 1.1 m above the lane, which agrees with the model's 1.15. So the extra height belongs at the head.
  - In the matched S render, the lower-window head sits about 0.5 m above the vestibule head, against about 0.7 m in the photo.
- **Fix:**
  - Set `WIN_H` to about 2.45 and keep the sills. The upper head then sits about 0.75 m below the soffit, which still clears it.
  - Move the transom (`zt = H − 0.55`) with it.
- **Confidence:** medium (perspective reads ±0.15 m).

**7. 0.30 × 2.4 m slot in the vestibule floor at the threshold.**
- **Where:**
  - The S vestibule mouth, x −16.35…−13.95, y ≈ −124.1…−123.8, z 4.20.
  - The `FAC_S_Skin` hole for the vestibule is built with `"sill": None`.
  - The `M_MainBlock` notch floor (`MAT_QuarryTile`, face centre (−15.15, −122.93)) starts only at the inset line v0 + 0.30.
- **Effect:**
  - The skin depth has no floor between the brick face and the tile.
  - Terrain shows through 5–6 cm below.
  - The collider has a gap at the most-used door.
- **Fix:** Give that hole `"sill": "MAT_QuarryTile"`, which makes `skin()` emit the 0.30 m floor strip at z_floor. Alternatively, start the notch floor at the wall line.

**8. Brick is modelled plain. The W end shows banding, spandrel panels and a base course.**
- **Where:** `MAT_BuffBrick` on all `FAC_*_Skin`.
- **Evidence:** In the 2020 W pano (overcast, so the brick reads true):
  - a **darker brick course about every 7th course** over the whole wall
  - **soldier-bond spandrel panels** the width of each wide window, between the lower head and the upper sill
  - a soldier / water-table course at the base

  NOTES §9 says "plain (no pilasters, piers or banding)". That holds for pilasters, but not for banding.
- **Fix:**
  - Add per-bay spandrel faces (a second brick material such as `MAT_BuffBrickSoldier`, a shade darker, recessed 1–2 cm or just split as faces) between head and upper sill on every wide bay of all four faces.
  - Leave the coursing bands to the brick texture (the box UVs are already metric).
- **Verify:** check the S face for the same panels (the 2023 pano is too bright and tree-covered to confirm).

### LOW

9. **Entrance door / sidelight handing looks mirrored.**
   - `FAC_S_EntranceDoor` has the leaf in the W part (a + 0.55…1.55) and the sidelight E (a + 1.62…2.10).
   - The 2023 pano, viewed from the SW (so the camera sees the central and east part of the back wall), shows the **door leaf at the east end with a vision panel** and a narrow glazed strip west of it.
   - Swap leaf and sidelight and add a small vision-panel glass to the leaf. Re-check in the pano before changing.
10. **Two ridge housings are dark brown, not white.**
    - The Google top-down shows brown boxes at about x −18.5 (the W half of `M_RidgeVent_W`) and x ≈ 10.9 (`M_RidgeVent_E`, about (10.9, −114)).
    - The other housings are white.
    - Give those two a `MAT_DarkBronze`-like housing.
11. **Window rows are not level around the building.**
    - Sills are set from each wall's median grade (S 3.92, N 4.01, W 3.99, E 4.04).
    - Lower sills come out at S 5.07, N 5.16, W 5.14 and E 5.19, so there is a **12 cm jump at the SE corner** where the S narrow window meets the E window row.
    - Floors are level inside: use one datum, for example the S grade or the mean, for all four faces.
12. **Downspouts stop at the soffit.**
    - `FAC_S_Detail` / `FAC_N_Detail` run to `Z_SOFFIT + 0.1` at the wall face, while the gutter (`ROOF_Gutters`) is 1.1 m out at the eave line.
    - Add a short gooseneck: a horizontal 1.1 m leg under the soffit to the gutter.
13. **Louvre panels float 1.2 cm off the vent boxes.**
    - `ROOF_VentLouvres` uses `e = 0.012` outside the `M_RoofVent_*` faces, with a different material (`MAT_Louvre` on `MAT_VentWhite`).
    - At 50–150 m in WebGL this will shimmer.
    - Raise `e` to 0.03, or drop the louvre-side faces from the massing boxes.
14. **Wall furniture on the W end is missing.**
    - A green "Hamburg Hall ♿ accessible entrance ←" sign right of the lower S narrow window (a `SIGN_2` candidate).
    - A floodlight under the W eave above the NW wide window.
    - Both are small, but the sign is wayfinding text.
15. **Back-to-back coplanar faces.**
    - The window frame bar sides, tops and bottoms coincide with the skin's jamb, head and sill faces (about 450 pairs found by a plane-bucket test).
    - They face opposite ways and both are back-face culled, so nothing is visible.
    - This is noted only so that nobody turns culling off on `MAT_WindowFrameGreen` / `MAT_BuffBrick`.

## Not defects (checked)

- **Storeys.** Pass 2 corrected pass 1's three rows to two storeys. Every view I saw agrees on two.
- **S face.**
  - The entrance is in the 4th bay from the W: three wide bays plus the corner narrow window lie west of it.
  - The entrance opening is about the width of a window and about 3.0 m high (photo 3.03 m against model 3.0).
  - The sign panel sits left of the opening at sill level.
  - A downspout sits immediately E of the opening.
  - All of these match the 2023 pano.
- **Roof furniture against the Google top-down:**
  - SW1, SW2, SE, the S pipe (white box at x ≈ 2), the hatch (white square on the N slope at x ≈ −5), the NW / NC / ridge housings and the E-hip pipe all line up within about 1 m.
  - The green standing seam, dark gutter line and dark soffit match.
- **Ground contact.** Nothing floats:
  - skins bottom at 2.8–3.0 and the main block at 2.6, against a DEM of 3.6–4.3
  - entrance door bottom 4.20, against ground 4.13–4.16 at the mouth
- **Materials.** These are the shared Hamburg vocabulary, all named `MAT_*`, with `MAT_Glass` the only glass.
- **Proxies.** `hero/stats.json` is ok (SHADOW 188 / 3000, COLLIDER 1,060 / 8,000).

## Fixes after review (pass 4, 2026-12-01)

All fixes are scripted in `src/facades.py` (re-runnable; re-run headless on `blender/smith_hall.blend`, 10,726 tris, same as before the
re-run). `src/check_fixes.py` is a read-only geometric check of the fixes; `src/render_cpu.py` is a Cycles-CPU fallback for
`render_view.py` (the Workbench GL context segfaulted repeatedly while other lanes held the GPU).

| # | Defect | Fix (facades.py) | Checked |
|---|---|---|---|
| 1 | W end composition (HIGH) | `END_PITCH` 3.35: narrow at u 1.6 / L-1.6 on both rows, 4 wide bays centred (u 3.73 / 7.08 / 10.43 / 13.78), service door in the bay at u 13.78 (world (-30.26, -120.81)) with a wide window above | W render (Workbench) reads upper narrow\|wide x4\|narrow, lower narrow\|wide x3\|door\|narrow; check_fixes: `FAC_W_Nar*` x2 per row, `FAC_W_WinUp` x4, `FAC_W_WinLo` x3 |
| 2 | E end composition (HIGH) | Same layout as W, no door | check_fixes: `FAC_E_Nar*` x2, `FAC_E_Win*` x4 per row |
| 3 | N courtyard door (MED) | `FAC_N_Door` (1.8 x 2.4 m pair of green leaves with vision panels, flush 0.20 in the reveal) at N bay k = 2, world (11.32, -105.21), sill 4.18 = grade + 0.05, 0.25 m cast-stone surround + head in `FAC_N_Detail` | check_fixes bbox x 10.43..12.23, z 4.18..6.58 |
| 4 | Brick chimney / cap z-fight (MED) | `M_Chimney` removed; `ROOF_Flue` = 12-sided r 0.40 `MAT_FlueSteel` pipe to 16.57 + r 0.46 `MAT_DarkBronze` cap ring 16.43..16.59 (lidar top) | no `M_Chimney` / `ROOF_ChimneyCap` left; cap top 16.59 > pipe top 16.57 (no coplanar tops) |
| 5 | W door landing block (MED) | `z_door = g_door + 0.03` (4.17 at grade 4.14), flush pad + ramp sloping S to the SW corner (3.93), rail follows the slope | W render; collider has no curb block |
| 6 | Windows too short (MED) | `WIN_H` 2.45, sills kept, transom moves with the head | all rows 2.45 high (z 5.04..7.59, 9.09..11.64) |
| 7 | Vestibule floor slot (MED) | vestibule hole sill `MAT_QuarryTile` | |
| 8 | Plain brick (MED) | per-bay `MAT_BuffBrickSoldier` spandrel faces between lower head and upper sill on every wide bay, all four faces | W render |
| 9 | Entrance handing (LOW) | sidelight W, leaf E with a vision panel | |
| 10 | Brown ridge housings (LOW) | `M_RidgeVent_W` / `M_RidgeVent_E` + their caps `MAT_VentBronze` | |
| 11 | Rows not level (LOW) | one `DATUM` 3.99 (mean of the four wall grades) for all faces | sills 5.04 / 9.09 on every face |
| 12 | Downspouts stop at soffit (LOW) | gooseneck under the soffit out to the gutter | |
| 13 | Louvre shimmer (LOW) | louvre offset e = 0.03 | |
| 14 | W wall furniture (LOW) | `SIGN_2` "Hamburg Hall / ♿ Accessible Entrance ←" (green) S of the lower S narrow window; floodlight under the W eave over the NW wide bay | W render |
| 15 | Back-to-back frame faces | no change (back-face culling kept on) | |

Re-verify after the fixes (`hero.mjs verify --accept-iou`): roof median 0.109 m, p95 0.161 m, iou_lidar_tolerant 0.8496 (waiver
unchanged), model-only cells beyond 1 m = 0, model max z 16.86 = DSM max. Stats: 48 objects, 10,726 tris, 21 materials, SHADOW 176,
COLLIDER 1,282 (no collapse). Pack: 275.8 kB, 8 meshes / 19 primitives, 10,706 tris, ok.

Open items for integrate: the W courtyard-classroom deck (z ~6.9, x -40..-32, y -113.5..-105.5) belongs to neither OSM building
(route to Hamburg or landscaping). Hamburg's manifest viewpoint `courtyard` (x -5, y -118) lies inside Smith Hall's footprint and
should move north of the N face (y about -100).
