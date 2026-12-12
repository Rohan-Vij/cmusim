# Pittsburgh Golf Club: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `pittsburgh_golf_club`).

Model: `PITTSBURGH_GOLF_CLUB` in `blender/pittsburgh_golf_club.blend`. It has 66 mesh objects, 28,107 tris and 11
materials, with no `SIGN_` panels. It covers two OSM ways: way/544173624 (the west building: racquet hall, "Cortile" wing,
north blocks) and way/544173665 (the clubhouse). They are one club complex joined by the enclosed bridge over the
service drive (Street View, Jul 2017), so the manifest must hide both:
`--hide way/544173624,way/544173665`. Not CMU: the manifest needs `"cmu": false`.

Frames are the NOTES ones: W frame TH −13.3° (west building), E frame TH −14.9° (clubhouse), with
u = x cos TH + y sin TH and v = −x sin TH + y cos TH. World x, y are given alongside.

Evidence:
- `hero.mjs verify --accept-iou "<NOTES reason>"` and `hero.mjs stats`, both re-run now. `verify.json` is `ok: true`
  with the waiver set.
- Read-only probes in `renders/review/`:
  - `probe.py` → `probe.txt`: inventory, and collider walks (3 lanes, 0.05 m steps) plus door rays for all 15 NOTES
    entrances. Also base gaps along every `_plan.json` edge, glass below grade, coplanar faces, and what sits at the
    verify worst cells.
  - `probe2.py` → `probe2.txt`: collider-top grids round the awning door, the north lower door and the west-porch stair.
    Walks onto the awning door from the drive court.
  - `probe3.py` → `probe3.txt`: awning faces and collider faces in the door frame, and the `F_Approach` pads.
  - `probe4.py`: PorchW / SouthPorch / PorticoPorch top vertices and the rail heights over PorchW.
  - `probe5.py` → `probe5.txt`: west-porch stair profile. `probe6.py`: inward-facing skin faces.
- WORKBENCH renders in `renders/review/` (`multi.py`):
  - `top`, `obl000…obl315`, `air_s`, `air_n`.
  - Eye level: `portico`, `portico_close`, `drivecourt_w`, `drivecourt_e`, `vestibule`, `westporch`,
    `westporch_stair`, `portico_west_end`, `ch_north`, `ch_ne`, `ch_east`, `awning`, `awning_close`, `wing_s`,
    `service_drive`, `garages`, `hall_s`, `hall_w`, `north_blocks`.
  - `portico_east_end` is unusable: the camera landed inside the LowE_S wall.
- Google imagery, viewed only (nothing saved or traced):
  - Street View, Jul 2017, drive-court pano in front of the portico, headings 15, 65, 300 and 330.
  - Street View, Jul 2017, service-drive pano at 40.44018, −79.93876, heading 195: clubhouse north block, bridge,
    wing garage.
  - Google 3D obliques from the S (50° tilt) and the SSW (45° tilt), plus a zoom on the clubhouse roof.
- DSM profiles along the main clubhouse ridge (ref.json `dsm`) to settle gable vs hip.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.139 m, p95 0.75 m, bias −0.096, iou_osm 0.863. The iou_lidar_tolerant of 0.914 is waived for canopy, as NOTES and `src/lidar_only.py` explain. The 5 model-only cells are the west-porch stair/landing and 0.18 m skins on walls that sit on the lidar edge, as NOTES says. Minus one: rooftop clutter is misplaced or missing in 5 places (defect 8). |
| Massing | 4 | Matches the S and SSW obliques: the light double-gable hall with ridges N–S, the dark-roofed wing with chimney, the flat north blocks (teal skylights on A, block C under the tree), the clubhouse main gable with portico, the flat porch wings and the bridge. The DSM settles the roof ends. The ridge stays at 63.0 from u 684 to 708, then falls to the 59.6 flat roofs within 1–2 m at u 682/683 and 709/710, so the ends are **gables**, as modelled. The Google 3D "hip" reading comes from the mesh smoothing. Block C's west end and height are still EST. |
| Clubhouse S front (drive court) | 3 | Very close to the head-on pano in most respects: 4 columns on plinths, a deep white entablature, a pediment with a green tympanum and a half-round fanlight, French doors behind the columns, tall porch glazing, a white fascia, and balustrades over all porch roofs. Two mismatches show from the main approach. The **west porch roof edge and balustrade slope** 1.2 m, while the pano shows them level with the portico porch (defect 3). The **SE vestibule** is a green-sided box with one door, while the real one is a white-framed, fully glazed vestibule under a dark rounded awning (defect 5). The columns are plain 16-gons, while the real ones are fluted with moulded capitals (optional). |
| Clubhouse N (Northumberland St / service drive) | 4 | Matches the service-drive pano. From the bottom: a lower level of small windows, a row of 6/6 windows, the screened sleeping porch with green awnings, and a white top storey with paired windows and a white roof railing. The green bridge with its brick pier at the wing end is there too. Minus one: the north lower-level door is buried 0.35 m (defect 6). |
| West building (hall, wing, north blocks) | 3 | The hall gables have small high windows and peak louvers. The wing has a brick front with 6/6 windows, and its east gable has three white sectional garages with lites (matches the service-drive pano). The awning sits at the corner. The hall W wall, the pool-house doors and the north-block door are EST (no Street View). The main door under the red awning is unreachable (defect 1). |
| Roofs | 4 | Standing-seam ribs on the hall, ridge caps, chimneys with caps and pots, teal skylights, the clubhouse cornice and the roof railing are all good. Clutter positions are partly off (defect 8). |
| Ground contact | 3 | `probe.py`: **0 base gaps** along every outer massing edge, except the open portico (expected) and the stale `_plan.json` rings (defect 9). Problems: one glass pane is 0.13 m below grade at the WStep west wall (defect 7). The **portico floor slab hangs over a void** at its W and E ends. A ~2 m DEM trench runs along the whole clubhouse south front and exposes a tall green base under the porch glazing (defect 4, `portico_west_end.png`). |
| Entrances & street | 2 | Collider walks pass at 11 of the 15 doors, with risers ≤ 0.32 m and door rays stopping at w −0.07…−0.13: the portico, the SE vestibule, 3 pool doors, the pool-house N door, the hall pool-deck door, the three garages and the north-block-B door. **The west building's main entrance under the red awning cannot be reached from any side** (defect 1). The west-porch stair has a **0.30 m open slot** across its full width under the landing nosing, and a 0.38 m first riser at its inner edge (defect 2). Terrain covers the north lower-level door by 0.35 m (defect 6) and stands 0.04–0.15 m above the WStep service-door sill (defect 7). |
| Model quality | 4 | 28,107 / 60k tris. Shadow proxy 420 / 3k, collider 12,219 / 16k. 11 materials; `model-pack` regroups them into ≤ 8 meshes. Glass naming is ok. `probe6`: no flipped walls; 7 small inward faces sit at volume junctions where they are hidden. The coplanar hits are mostly bbox false positives (rotated roof planes against skin tops) and hidden reveal soffits. The one visible z-fight risk is a 7 cm trim strip on the glass plane (defect 10). |
| Signage | 4 | No legible building sign in any of the panos, so having no `SIGN_` panel is correct. The entrance-drive sign is landscape. |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9143 | gate ≥ 0.95 ✘ (waived: canopy, NOTES), target ≥ 0.97 ✘ |
| iou_lidar / iou_osm | 0.8478 / 0.8631 | |
| roof_residual_median_abs | 0.139 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.75 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.096 m | |
| cells_model_only_beyond_1m | 5 | target 0 ✘: west-porch stair/landing (548, −573/−572) and skins on lidar-edge walls (535, −511), (548, −563), (555, −544). All explained in NOTES, and none is a misplaced volume. |
| cells_lidar_only_beyond_1m | 390 | canopy plus site work (pool terrace, drive deck, steps, shed way/544173711), per NOTES |
| model_max_z / DSM max | 64.88 / 67.62 | the DSM max is tree canopy |

Worst cells (model / lidar), identified by `probe.py`:
- (583, −567) `M_CH_MainE` 59.52 / 61.7, at E u 709 v −398. Lidar stays at ~61.7 for u 709–712, v −398…−400, so
  the east chimney mass (`M_CH_Chimney2`) is larger or sits further NE than modelled.
- (553, −551), (552, −552), (551, −553), (554, −550), (553, −550) `M_CH_NorthB` 56.38 / 57.6–57.97: a ~3 × 3 m rooftop unit
  is missing on the north block's west end.
- (590, −571), (592, −571), (592, −570) `M_CH_LowE_N` 56.58 / 57.9–58.2: the east-wing unit at E u 717–721, v −403…−399.5
  is still missing.
- (532, −520), (533, −519/−520) `M_NorthBlockB` 49.75 / 51.0: a unit is missing on block B.
- Model above lidar: (513, −510) `F_RoofDetail` teal skylight 53.95 / 52.66 (W u 616.6 v −378.3), and (560, −556)
  `F_RoofDetail` unit 57.7 / 56.45 (E u 684 v −393.3). Both are placed where the lidar has no bump.

## Prioritized defects

### HIGH

**1. West building main entrance (`west_bldg_main_awning`) is unreachable: the awning valance is below head height and the pad edge is a 0.93 m drop.**
- **Where:** `F_Awning` (AWNING_DETAIL), `F_Approach` pad x 520.26–525.39, y −540.27…−535.84 (flat at 47.11), door
  at (520.51, −537.41), sill 47.11, face `M_HallEast/E`. W-frame door axis u 630.2, v −403.3. Renders `awning.png` and
  `awning_close.png`.
- **Probe facts (`probe2/3`):**
  - The awning runs from the wall (door-local u 0) to u 4.62, v ±1.65. Its roof is 49.6 at the wall and 49.05 at the
    edge, and its valance hangs to **48.75** on the S and E edges.
  - Detail panels still collide (`kit/proxies.py`: "a panel collides"), so the valance is in `COLLIDER_`.
  - Valance clearance is 1.64 m over the pad and **1.47 m over the drive-court grade** (47.28–47.40) at its S edge, which
    is under the 1.8 m capsule. All three walks from the drive court stop at v −1.66, at 48.75.
  - From the east, the flat pad ends at u 4.6 over DEM 46.13–46.18, a **0.93 m** drop. The east walk is blocked at
    w 4.6.
  - On the SW the pad is 0.2–0.3 m *under* the DEM (47.32–47.42 at u 0, v −1.5), so terrain shows through it.
- **Fix (in `facades.py`, awning and approach builders):**
  - Raise the awning so the valance bottom is ≥ 49.45 (≥ 2.05 m over every grade point under its edge). For example,
    roof 49.90 at the wall to 49.65 at the edge, valance 0.20. That is 0.3 m over the 49.6 lidar top at the wall, which is
    within the roof residuals. Keep the posts.
  - Rebuild the pad to follow grade. Keep a 1.2 m landing at the sill (47.11; DEM at the door is 47.02). Then warp the
    pad top to DEM + 0.02 outward. Where the grade falls east (u > 2), either stop the pad at u ≈ 2 or give it ≤ 0.2 m
    risers down to 46.2.
  - On the SW side, let the pad rise to meet the drive court (≤ 1:12) instead of sitting under it.
  - Re-run `renders/review/probe2.py`. The awning walks from the S (u 0.8 / 1.5 / 3.0) and from the E must reach the
    door plane (w −0.07) with every rise ≤ 0.35.
  - If imagery shows the door actually faces S onto the drive court, move it rather than the pad. Google 3D only shows the
    awning at the corner; there is no Street View of the door.

### MEDIUM

**2. West-porch stair: a 0.30 m open slot under the landing nosing, and a 0.38 m first riser.**
- **Where:** `F_Approach`, the west-porch flight (E frame u 674.0–676.3, v −411.6…−413.0) and the landing (u 676.6–679.6,
  53.05).
- **Probe facts (`probe5.txt`):**
  - Collider and render both have **no surface for u 676.32–676.61** across the full flight width. The top tread ends
    at 52.87 and the landing starts 0.30 m later at 53.05, leaving a 2 m-deep gap to grade (≈50.9). `probe2`'s walk drops
    into it, and `westporch_stair.png` shows it as a dark slot.
  - The first tread (51.44) sits 0.38 m over DEM 51.06 at the porch-side edge (v −411.8) and 0.19 m at the outer edge.
- **Fix:**
  - Extend the top tread or the landing to close the slot (one more tread at 53.05, u 676.30–676.62, or start the
    landing at u 676.30).
  - Add a bottom step (or start the flight one riser lower, at 51.26 like the NOTES foot) so the first riser is ≤ 0.2 on
    every lane.
  - Re-run `probe5.py`.

**3. West sun-porch roof edge and balustrade slope 1.2 m; Street View shows them level.**
- **Where:**
  - `M_CH_PorchW` top front edge: (E u 677.8, v −411.5) 55.39 → (689.5, −411.5) 56.59; back edge 55.81 → 57.02.
  - The `F_Rails` balustrade over it rises 56.43 → 57.36, and the white fascia in `F_S_Wall` / `F_Cornices` follows the
    slope.
  - Renders `portico.png` (left side) and `drivecourt_w.png`.
- **Evidence:**
  - Drive-court pano headings 15, 300 and 330: the porch's fascia, window heads and balustrade are level and continuous
    with the portico porch's balustrade.
  - Lidar along v −409/−410.5 shows ~55.9 for u 679–683 and 56.6–57.3 for u 684–689. That is a roof drained behind the
    edge, plus the balustrade cap, not a sloped facade.
- **Fix:**
  - Make the front (S) edge, fascia and balustrade of PorchW level at 56.58, the same as `M_CH_PorticoPorch` /
    `M_CH_LowE_S`.
  - Keep the roof surface behind it as low as the lidar wants, either flat at ≈56.0 behind a 0.5 m parapet/fascia or
    sloping back.
  - The window heads stay level.
  - Re-run verify; the roof median should not move.

**4. South-front ground contact: a DEM trench, and the portico floor hanging over a void.**
- **Where:**
  - DEM along the clubhouse south front, E v −410…−412 for u 684–707 (`probe` table): 50.7–51.3, while the drive court
    is at 52.9–53.0 from v −414 outward.
  - The `F_Approach` portico floor (x 559.01–571.70, y −581.37…−574.85, z 52.44–53.05) is a 0.6 m slab. At its W end
    (E u 689.4) and E end (u 700.6) the DEM under the floor edge is 51.0–52.0, which leaves a 0.5–1.5 m void under it
    (`portico_west_end.png`). `probe.py` BASEGAP on the old portico ring confirms the open sides.
- **Evidence:** the panos show hedge beds at drive-court level right up to the porch base and the porch floor sitting on
  the drive. The 2 m trench is a bare-earth artefact (the ground is interpolated next to the walls), not a sunken
  areaway.
- **Fix:**
  - Model: give the portico floor a solid plinth down to DEM − 0.2 on its W and E (and S) faces (MAT_Concrete or stone).
    Optionally add a 0.3 m stone/green base skirt so the porch glazing does not stand on a 2 m green wall when seen from
    a low terrain.
  - Hand-off (landscape, shared files, not this lane): grade the beds along the clubhouse south front (E v −409…−413,
    u 676–724) to ≈52.8 to meet the drive court. Put this in NOTES "Landscape hand-off".

**5. SE vestibule (`M_CH_SouthPorch`) is a green clapboard box; the real one is a white glazed vestibule with a dark rounded awning roof.**
- **Where:**
  - `M_CH_SouthPorch` (E u 705.2–710.8, v −419.5…−411.5, roof 56.0), its skins in `F_S_Wall` / `F_E_Wall` / `F_W_Wall`,
    and the door at (576.28, −587.62).
  - Render `vestibule.png`.
- **Evidence:**
  - Drive-court pano heading 65: a one-storey, white-framed structure, glazed almost floor to head on its long W side
    (5–6 multi-pane bays) and its S end, with a white base panel.
  - Its roof reads as a dark, quarter-round (barrel) awning curving down at the S end. The model shows green siding, one
    French door, two narrow 2×4 windows and a flat white fascia.
- **Fix:**
  - Re-skin the vestibule's W, S and E faces with white trim (MAT_TrimWhite) and multi-pane glazing (4 × 3 lights per
    bay, ≈0.5 m white base), keeping the French door in the S face.
  - Replace the flat fascia with a dark curved roof edge: a 6–8 segment quarter-round along the S end and the eaves in
    MAT_RoofMembraneDark or MAT_RoofShingleGrey. Keep the lidar top at 56.0.

### LOW

**6. North lower-level door (`clubhouse_north_lower_level`) is buried 0.35 m.**
- **Where:**
  - Door at (555.17, −547.17), face `M_CH_NorthB/N`, sill 44.71.
  - DEM at the face is 45.06, at w 0.5 it is 44.9, and at w 1 it is 44.70.
  - The pad (x 554.30–556.33, y −547.56…−545.70, z 44.31–44.71) lies under the terrain within 0.6 m of the wall.
- **Evidence:** `probe` walk: grade rises 44.71 → 45.08 inside the reveal, and the 46.81 door head is then only 1.73 m
  over the terrain.
- **Fix:**
  - Raise the sill and landing to max(DEM in the reveal) + 0.02 ≈ 45.10 (door head +0.4).
  - Step the pad down to 44.4 with 2 risers ≤ 0.2.
  - Or keep the door and list a terrain cut in the landscape hand-off.
  - The position is EST, so keep it near the stone steps under the bridge.

**7. Terrain and glass at the low west bay (`M_CH_WStep`).**
- **Where:**
  - Service door (545.24, −560.86), sill 48.96: DEM in the reveal is 49.00–49.15.
  - `F_W_Glass` pane at (545.9, −557.7): bottom 48.40, DEM 0.6 m out 48.53.
- **Fix:** raise the door sill and pad to ≈49.17 with one 0.2 m step out. Lift that window's sill to ≥ DEM + 0.15 (≈48.70),
  or shorten the pane.

**8. Rooftop clutter off the lidar bumps.**
- **Where:** cells listed under Lidar.
- **Fix:**
  - Add a ~3 × 3 × 1.5 m unit on `M_CH_NorthB` at world (551.5–554.5, −553.5…−550).
  - Add the east-wing unit at E u 717–721, v −403…−399.5 (top 58.2).
  - Add a block B unit at (531.5–534, −521…−518.5), top ≈51.0.
  - Remove or lower the `F_RoofDetail` skylight at (513, −510) (lidar shows no box there; the bump is at W u 620,
    v −376.5) and the unit at (560, −556).
  - Widen or shift `M_CH_Chimney2` toward E u 709–712, v −398…−400.
  - All of these are in ROOF_DETAIL, so collider cost is nil. Re-run verify.

**9. Stale reference files.**
- `src/_plan.json` still has `M_WingNotch` and `M_CH_Portico`, which the facade pass removed or split. `lidar_only.py`
  and any later probe read wrong rings. Re-run `massing.py`'s plan writer after the facade edits, or write the plan from
  `facades.py`.
- `ref.json` `notes` says "way/544173624 (main clubhouse) + way/544173665 (east wing)". It is the other way round (544173624 is the
  west building). Fix the label in `src/export_ref.py`.

**10. Small coplanar strip on glass.**
- **Where:** `F_W_WindowDetail` trim coplanar with `F_W_Glass` at (545.96, −557.26, 49.3), 1.66 × 0.07 m, normal
  (−0.97, 0.26, 0).
- **Fix:** push the strip 5 mm proud of the glass. Other window-head faces coplanar with skin reveal soffits (normal −z)
  are hidden inside the reveal and need no fix.

**11. (Optional) Portico detail.** The real columns are fluted, with moulded capitals, and the cornices carry dentils
(pano heading 15). Add 16–20 shallow flutes as a TRIM-level shaft replacement only if the triangle budget allows. There is
31.9k tris of headroom; the collider is unaffected if the shafts stay in `PORTICO` with the same silhouette.

## Notes for the export pass

- Verify, export, pack and manifest need `--accept-iou` with the NOTES reason (363 of 445 lidar-only cells are canopy;
  ≈0.98 tolerant IoU without trees). The manifest needs `"cmu": false`, `--hide way/544173624,way/544173665` and
  `--name "Pittsburgh Golf Club"`.
- After defects 1, 2, 6 and 7, re-run `renders/review/probe.py`, `probe2.py` and `probe5.py`. Expected results:
  - every NOTES entrance walk ends at its door plane with max rise ≤ 0.35;
  - the awning door is reachable from the S and E;
  - no hole in the west stair;
  - no DEM above any sill.
- Collider headroom is 3.8k tris. The awning, pad and vestibule changes are small.
- Suggested manifest viewpoints (open drive or pavement; DSM ≈ DEM):
  - Drive court head-on to the portico: world (561.0, −596.3), heading ≈ 15°.
  - Drive court W, toward the west porch and wing: (539.4, −586.4), heading ≈ 65°.
  - Service drive under the bridge, looking S at the clubhouse north block: (570.5, −525.3), heading ≈ 215°.
- Sources: USGS 3DEP 2024 lidar, the WPGA founding-club page and the Pitt digital library record (already in NOTES).

## Fixes after review (export pass, 2026-12-12)

All fixes are in `src/facades.py` (re-runnable; it re-executes `massing.py` first). Probes re-run after the fixes:
`renders/review/probe.py`, `probe2.py`, `probe5.py`. New eye-level renders in `renders/export/`.

| # | Defect | What changed | Result |
|---|---|---|---|
| 1 | Awning door unreachable | The lidar has the awning sloping down **east** from the hall wall (49.65 at W u 631.5 to ~49.0 at u 634.5), so it is now a lean-to off the hall wall: roof 49.90 at the wall to 49.65 at the outer edge, 0.20 valance on the S and E edges (bottom 49.45 to 49.70), a red side panel down to the wing-porch fascia on the N. The flat 47.11 slab is replaced by `F_Apron`: a 12 x 8 heightfield on the DEM + 0.05, held at the sill (now 47.20) in the 1.2 m landing in front of the door, with skirts on its open S, E and N edges. | `probe2`: walks from the S at u 0.8 / 1.5 / 3.0 are no longer blocked (max rise 0.04). `probe`: all three lanes from the E reach the door plane (max rise 0.09-0.32); door rays stop at w -0.07. |
| 2 | West-porch stair slot, 0.38 m first riser | The flight now starts at the landing edge (the loop was off by one tread) and its foot is the lowest DEM across the flight width: 12 risers of 0.166. | `probe5`: no gap (52.88 then 53.05 at u 676.50/676.75); first tread 51.22 over DEM 51.06-51.26. `probe2` stair walks: max rise 0.166 on all three lanes, end on the landing at 53.05. |
| 3 | West porch edge and balustrade slope | `M_CH_PorchW` is split at E u 683.3, where the lidar roof steps: the west part has a flat 55.90 roof behind a level parapet to 56.58 (skin, fascia and coping follow the parapet; an inner parapet face closes it), and the east part (`M_CH_PorchW2`) is flat at 56.58 like PorticoPorch. The balustrade runs level at 56.62 on the parapet line. Window rows re-spaced across the split. | Level, continuous front with the portico porch (`renders/export/portico.png`). Roof median 0.139 -> 0.126. |
| 4 | South-front ground contact | The portico floor is a solid plinth down to the lowest DEM under it - 0.2 (was 0.4 under the drive-court grade only). The S faces of the porches (and the W face of the west porch) carry a concrete foundation band below 52.95 instead of green siding. Landscape hand-off added to NOTES. | No void under the floor ends (`renders/export/portico_west_end.png`); `probe` base gaps: only the open portico ring and the bridge (open by design). |
| 5 | SE vestibule a green box | White walls (`MAT_TrimWhite`) with a ~0.5 m base; glazing 53.45-55.30 on all three faces (4 bays of 4 x 3 lights each side, 3 x 3 side lights flanking the French door in the S face); the flat fascia is replaced by `F_VestibuleAwning`, a dark quarter-round awning edge (R 0.6 m, 7 segments, mitred at the two corners, crown 0.15 over the 56.0 lidar roof) with a soffit. | `renders/export/vestibule.png`. Door walk still passes. |
| 6 | North lower door buried | Sill from the DEM in the reveal (45.20); the generic door pad now adds steps (<= 0.18 m, last riser <= 0.28 m) where the grade falls away from the landing. | `probe`: walks reach the landing at 45.20 with max rise 0.18. |
| 7 | WStep door and pane | Service-door sill from the DEM in the reveal (49.10, steps out as above). The NorthA W pane at v -398.6 now starts at 48.70. | Walks max rise 0.18-0.19; no pane under the DEM. |
| 8 | Rooftop clutter | Re-read from the DSM: block B equipment over W u 636.5-642 (two units, tops 51.02 / 50.62) plus a small one at (636.6, -376.6); the units at (632, -380) and (683.6, -393.2) and the skylights at (616.3 / 623.7, -378.2) removed (no lidar bump); one skylight on the 54.2 bump at (620.6, -376.6); clubhouse north block: a 4.4 x 5 m mechanical block at E (675.3, -391.3) and a 2.2 m unit at (673.9, -394.2); the east dining-wing unit moved to E (718.5, -400.0), 4.4 x 3.4, top 58.20; `M_CH_EastStack` widened to E u 708.6. | Roof p95 0.75 -> 0.41; the listed worst cells at (583, -567), (590/592, -571), (553, -551), (513, -510), (560, -556) are gone. |
| 9 | Stale reference files | `facades.py` rewrites `src/_plan.json` after its massing edits (no `M_WingNotch` / `M_CH_Portico`; adds `M_CH_PorticoRoof`, `M_CH_PorticoPorch`, `M_Bridge`, `M_CH_PorchW2`). The labels in `src/export_ref.py` and the `ref.json` notes now say way/544173624 = west building, way/544173665 = clubhouse. | |
| 10 | Coplanar strip on glass | No change needed: the strip is the vertical frame stick of the NorthA W window, whose front face is at w 0.11, 6 cm proud of the glass (w 0.05). The probe's plane test uses each face's own normal, and on a 7 cm wide face float32 coordinates tilt that normal enough to move its plane offset by ~0.06 m at |p| ~ 860 m, so it read as coplanar. | |
| 11 | Portico flutes (optional) | Skipped. | |

Re-run numbers:
- `hero.mjs verify --accept-iou "<NOTES reason>"`: ok. `iou_lidar_tolerant` 0.9143 (waived, canopy), `roof_residual_median_abs`
  0.126, `roof_residual_p95_abs` 0.41, bias -0.087, `cells_model_only_beyond_1m` 5 (the same five cells NOTES explains:
  the west-porch stair/landing and three skins on lidar-edge walls).
- `hero.mjs stats`: ok. 28,632 triangles, 11 materials, shadow 432, collider 12,657 / 16k (not collapsed).
- `hero.mjs pack --glass-id`: ok. 727.4 kB, 8 meshes / 11 primitives.

Manifest note: `hideProcedural` lists only `way/544173665`. Listing the primary `way/544173624` too, as suggested above,
would make `build_buildings.py` set `hide` on the very entry that carries the model.
