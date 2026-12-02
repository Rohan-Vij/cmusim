# Highmark Center: massing notes (pass 1)

Highmark Center for Health, Wellness and Athletics, 100 Tech St (corner of Tech St and Margaret Morrison St).
OSM `relation/22228892` (a multipolygon with one inner ring = the open court). Slug `highmark_center`, collection
`HIGHMARK_CENTER`, massing in `HIGHMARK_CENTER_MASSING` (19 objects, 336 tris), built by `src/massing.py`
(re-runnable, saves the .blend).

## Facts (published)
- Architect Bohlin Cywinski Jackson (Pittsburgh). CM Mascaro, structure KPFF, MEP Affiliated Engineers, civil Langan,
  landscape OJB. Completed August 2024, dedicated Oct 2024. About 160,000 gsf: a 144,000 sf addition plus the
  renovated 16,000 sf historic 1923 Skibo Gymnasium (Henry Hornbostel), now a field house. Thistle Hall and the North gym
  were demolished for the site. LEED Gold.
- Program: competition arena (1,000 bleacher seats), auxiliary gym, field house (old Skibo gym), varsity weights,
  University Health Services, CaPS, wellness, religious and spiritual life, Tartan Hall of Fame. Central stair spans
  three storeys (Guadalupe Maravilla's hammock mobile). The wellness garden is on the 4th floor in the court.
- Exterior (BCJ): light brick and terracotta in a varied pattern and texture. On Tech St, custom extruded terracotta
  panels in a rhythmic heartbeat / sine-wave pattern. The west concourse is heavily glazed, with vertical aluminium
  sunshade fins and a ceramic frit (bird-safe). A cascading facade follows the internal path from the main entry,
  through the concourse and along the gyms, out to a mid-block entry with park views. Meeting rooms sit above the main
  entrance. The court (wellness garden) uses a warm brick blend like Guastavino tile.
- Sources: https://cmu.edu/cdfd/buildings/highmark-center/index.html ,
  https://www.bcj.com/news/a-new-home-for-holistic-student-health-and-wellness-takes-shape-at-carnegie-mellon-university/ ,
  https://www.cmu.edu/news/stories/archives/2024/august/highmark-center-to-welcome-campus-community-as-destination-for-well-being ,
  https://www.kpff.com/project/university-highmark-center-for-health-wellness-athletics-at-carnegie-melon-university/

## Imagery caveats
- USGS lidar (Apr-May 2024) sees the finished roofs and drives every number here.
- Google Maps 3D / satellite is construction-era (2023): dark unfinished roofs, blue sheathing on the north and court
  walls, cranes. Use it for shape only, never for materials.
- Street View on Tech St is from Nov 2024 (finished building). Use it, and the Margaret Morrison St / Frew St panoramas,
  for the facades. As reference only: never save or trace them.

## Frame
G frame, TH = -15.5 deg (the same as ANSYS and Hamerschlag): `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
u runs ESE (Tech St toward Park Mansions); v runs NNE (Frew St toward Margaret Morrison St). `massing.py` has `W(u, v)`.
All plan numbers below are (u, v); z is in model metres (NAVD88 - 272).

## Site and grade (DEM)
- The building is cut into the slope. Grade is about 16.5-17 at the NW corner (Tech x Margaret Morrison), 19-20 along the
  north wall's east half, and 20-22 along Tech St. It rises to 23-27 on the east service side (v -300..-320), 27-31 along
  the east wall, and 25 (SW) to 33 (SE) along the south (Frew St) wall.
- Wall heights therefore run from about 20 m (north and west) down to about 5 m (SE arena corner). Facades must
  start at grade, not at the footing (15.62).

## Volumes (object: plan, top)
| Object | Plan (u, v) | Top z | What |
|---|---|---|---|
| M_North | u 436.9..490.2, v -270.2..-283.6; west arm u 436.9..449.2 to v -302.4; east arm u 478.0..488.4 (490.2 north of v -290) to v -297.6 | 36.60 flat | north bar on Margaret Morrison St: UHS / CaPS / wellness block, about 5 storeys over the NW grade |
| M_West | u 429.6..449.2, v -383.0..-279 (NW edge slanted along OSM 427.33,-281.37 -> 436.48,-278.81) | 33.85 at u 429.6 falling to 33.55 at u 449.2 | west concourse on Tech St (glazed, fins, frit). West face steps in at the mid-block entry along a slanted line: u 429.6 @ v -328.5, 432.0 @ -333, 432.4 @ -341, 431.4 @ -344.5, 431.0 @ -346.5 |
| M_Ledge | u 427.0 (v -384..-371) / 428.1 (-371..-363) / 428.8 (-363..-346.5) to u 431.0 | 30.65 | lower band west of the concourse: the cascading base / cantilever soffit line (metal panel) |
| M_LedgeN | u 428.2..432.2, v -342.5..-328.5 | 27.60 | lower roof at the mid-block entry |
| M_LedgeRamp | u 428.8..431.6, v -346.5..-342.5 | 30.65 -> 27.60 sloped | the cascading diagonal band, stepping down to the mid-block entry |
| M_HallN | u 449.2..478.8, v -336.9..-300.0, plus a NE tooth u 478.0..482.0, v -302.8..-297.2 | 37.82 flat | north gym (new; auxiliary gym or arena) |
| M_Joint | u 449.2..478.8, v -340.4..-336.9 | 37.17 | lower strip between the two gym roofs (expansion joint / clerestory) |
| M_HallS | u 449.2..478.8, v -397.6..-340.4 | gable: eaves 37.88 at u 449.2 and 478.8, ridge 38.44 at u 464.5 along v, small 0.6 m hip at the south end | **the retained 1923 Skibo Gymnasium** (Hornbostel; renovated 16,000 sf field house). Identified in review from Street View 5299 Frew St (Sep 2022, pano 16 m south of the wall): buff brick, round-arched windows with green sash, dark-brown brick frieze, green tile eave. Its 1,693 m2 footprint matches the 16,000 sf gym. The south wall is 2.3 m south of the OSM line (lidar edge -397.5..-398.0 in every column) |
| M_CourtW | u 449.2..455.8, v -300.0..-283.6 | 37.82 | hall ring west of the court |
| M_CourtN | u 455.8..478.0, v -284.6..-283.6 | 38.20 | court north rim (parapet) |
| M_CourtE | u 471.8..478.0, v -300.0..-290.6, plus u 476.9..478.0 to v -284.6 | 38.20 | court east rim |
| M_CourtS | u 455.8..471.8, v -300.0..-297.3 | sloped 35.5 at v -297.3 to 37.82 at v -299.7 | south side of the court: a sloped face (probably glazing / skylight over the stair) |
| M_CourtGarden | u 455.8..476.9 (471.8 south of v -290.6), v -292.4..-284.6 | 31.82 | 4th-floor wellness garden (planting, paving) |
| M_CourtSlot | u 455.8..471.8, v -297.3..-292.4 | 27.87 | lower court floor / light slot one storey down |
| M_RTU1..4 | u 459.8..462.2 / 466.0..472.0 v -325.4..-322.5; u 453.6..456.0 v -336.2..-334.9; u 451.6..455.7 v -320.1..-316.2 | 38.80 / 38.83 / 39.22 / 38.36 | rooftop units on the north gym |
| M_Penthouse | u 477.9..481.4, v -298.2..-293.3 | 38.15 | raised block north of the NE tooth (lidar 38.1-38.3 over the 36.6 roof), carries the 39.5 exhaust stack. Added in the export pass |
| M_DockCanopy | u 478.8..488.0, v -316.2..-311.0 | slab 26.6..27.1 | flat canopy off the east wall over the service area (needs posts in the facade pass; grade 23.5-26) |

The open court is the OSM hole (u 455.0..476.5, v -299.1..-283.1). It is open to the sky above the garden; its walls
are the inner faces of M_CourtW / N / E / S and M_North.

## Floor heights (derived, not published)
- Garden floor (4th floor) 31.82, lower court floor 27.87, M_LedgeN 27.6: about 4.0-4.4 m storeys.
  Approximate levels: L1 ~19 (concourse / Tech St entry), L2 ~23.5, L3 ~27.7, L4 ~31.8, and the north-bar roof 36.6.
  Treat these as guides and check them against the Street View window bands.
- The arena and auxiliary gym roofs (37.2-38.4) sit over double-height volumes. Their floors are probably at L1 to L2
  (the slope puts the SE grade at 31-33, so the arena's south and east walls are short).

## Facades (to model in pass 2)
- **West / Tech St (main public face)**:
  - The concourse is a full-height curtain wall with closely spaced vertical aluminium fins (about 1.2-1.5 m module)
    and frit.
  - The upper glass volume cantilevers over a recessed glazed ground floor with a light soffit.
  - A long diagonal band (soffit / sloped spandrel) runs down from the NW toward the mid-block entry: this is
    M_LedgeRamp and the step at u 431-433.
  - Below, a silver metal-panel base (M_Ledge, z to 30.65) with strip windows.
  - Planted terraces behind board-formed concrete retaining walls along the sidewalk are landscape: they explain the
    2.5-6 m lidar-only cells at u 424-428.
  - Terracotta "heartbeat" panels per BCJ.
- **NW corner (main entrance)**: a tall glass corner volume (meeting rooms above the entrance) cantilevered over
  ground-floor glazing. A stair and ramp come up from the corner of Tech and Margaret Morrison St.
- **North / Margaret Morrison St (M_North)**: about 5 storeys of light brick / terracotta with punched or ribbon
  windows. The construction-era 3D shows a regular window grid. Confirm the cladding with Street View.
- **Court**: warm brick blend (Guastavino-like) walls, garden planting on M_CourtGarden, and the sloped glazing on
  M_CourtS.
- **East (toward Park Mansions)**: the long arena wall, mostly hidden by a row of large trees. Brick / terracotta
  with high clerestory glazing likely. It carries the service area and M_DockCanopy at v -311..-316.
- **South / Frew St**: the short arena gable end over the high grade. Possibly a mid-block / park-side entry: check
  Street View on Frew St.
- **Roofs**: white membrane on the arena and gyms (Google shows white on the finished arena roof). The north-bar roof
  was dark in 2023; it is probably finished membrane by now.

## Uncertainties
- ~~Where the 1923 Skibo Gymnasium shell sits.~~ Settled in review: it is M_HallS (the low-gable hall on Frew St), see
  the volumes table and "Fixes after review" below.
- The 30.65 and 27.6 ledges may be soffits / canopies rather than solid lower roofs. They are modelled solid to grade
  for the shadow and collider. If Street View shows a walkable undercroft, the facade pass should cut it.
- M_CourtS slope: glazing or a sloped roof, not confirmed.
- The OSM outline is about 2.3-2.7 m short at the south (arena wall at -397.6 vs -395.3) and the concourse
  (-383.0 vs -380.8). The lidar edges are consistent in every column, so the model follows the lidar.

## Verify (`node scripts/hero.mjs verify highmark_center --accept-iou "..."`)
- roof_residual_median_abs 0.03 m, p95 0.141 m, bias -0.011; cells_model_only_beyond_1m 0.
- iou_lidar_tolerant 0.946, waived. All 361 lidar-only cells are outside the walls (0 inside the footprint): 175
  are tree crowns over the east wall, 56 are trees over the south wall (12-19 m above grade; section
  `sec_east_v-365.png` shows the roof ending at u 479 with the canopy beyond), and the rest are planter walls, cars
  and street trees along Tech St and Margaret Morrison St.
- The worst residual cells are DSM smear on internal steps (joint strip edges, RTU edges, about 0.5 m).

## Files
- `src/massing.py` (the model), `src/levels.py` (1 m G-frame level map from points / dsm / dem),
  `src/lidar_probe.py` (TH env), `src/iou_dump.py` + `src/iou_cells.py` (lists lidar-only cells; output in
  `hero/iou_cells.txt`).
- Images: `raster_z.png`, `raster_g.png`, `dsm.png`, `dsm_hag.png`, `sec_court_u466.png`, `sec_court_v-290.png`,
  `sec_east_v-365.png`, and massing renders `massing_nw.png` / `massing_se.png`.

## Facades (pass 2)
Built by `src/facades.py` (re-runs massing.py in-process, rebuilds every `HIGHMARK_CENTER_*` child except MASSING, saves).
Collections: `FACADE_W/N/E/S`, `COURT`, `ROOFS`, and `MULLION/FIN/RELIEF/PLANT/RAIL/ROOF_DETAIL` (cm_collide 0).
13,395 tris, 160 objects, 12 materials, 1 sign. `src/views.sh <absdir> [names]` renders the comparison views
(each render holds a render-lock slot; `--out` must be absolute or Blender drops the file); the renders are in `renders/`.

**Method.** The massing is never inset. Skins sit proud of the lidar line: masonry and metal skins are P = 0.30 thick,
with punched glass at w 0.10 in the reveal. Curtain walls sit at w 0.08 (lower) and 0.20 (upper), and the white fins
reach w 0.75, so nothing is more than 1 m outside the massing. Facades start at the footing (15.62), with sills and
doors set from the DEM grade 1.5 m outside each wall (`Wall.g`). Grade profiles are in `src/grade_probe.py`.

**Evidence.** Street View on Tech St from Nov 2024 (finished building), used as reference only. Panos are near
G (414.5, -325.1) and (411.5, -375.3); the photo scale puts the first one nearer u 405, so the views use u 405 / 403.
Headings 60/72/95/105/135. The Margaret Morrison St and NW-corner panos are 2013 (before the building) or missing, so the
north bar is not photo-verified.
- **West, north of the mid-block entry (v -281..-328.5) and the NW slant:** confirmed. A 4-storey dark-glass curtain
  wall sits behind deep white vertical fins (about 0.9 m module) and wraps the NW corner. A white diagonal soffit
  (fascia 0.55 m) cascades from the canopy (27.6 at v -328.5) down to grade at the NW corner. Under it is a glazed
  storey over a silver vertical-seam metal base, whose top is the soffit minus 3.8, clipped at grade. There are
  doors at v ~-297 where the base reaches grade, and main-entrance doors on the NW slant.
- **Mid-block entry (M_LedgeN face, u 428.2):** confirmed. A glazed band 23.3..27.0 sits under a thin white canopy
  fascia, over a metal base with two dark strip windows. Above the canopy, the finned glass continues on the slanted
  recess face, and the ramp face (M_LedgeRamp) is white.
- **South block (M_Ledge, v -346.5..-384):** confirmed. Folded silver metal panels, with the 428.8 / 428.1 / 427.0
  lidar steps read as the folds. There are standing seams, two horizontal fold lines, and one long storefront window
  (22.75..25.55, v -352.5..-375) that wraps the folds. `SIGN_1` reads "Carnegie Mellon University / HIGHMARK CENTER
  FOR HEALTH, WELLNESS AND ATHLETICS" and is placed on the metal north of the window, as in the photo. The metal band
  above (u 431) and the south faces are plain metal.
- **Hall band above the concourse roof (u 449.2):** confirmed tan brick with a few small square windows. The BCJ
  "heartbeat" terracotta is modelled as vertical terracotta pieces whose length follows a sine along the wall. The same
  brick and relief wrap the hall's west-low, east and south (gable) walls with a high clerestory band. That band is an
  assumption: the east and south walls are hidden by trees in every view.
- **East service side:** two overhead doors under M_DockCanopy, two canopy posts, and a service door on the NE tooth
  (assumed).
- **North bar (Margaret Morrison St):** assumed. Light brick with a regular grid of punched windows (1.6 m wide at
  3.0 m, four upper floors, plus a ground floor where the grade allows), terracotta string courses at L2/L3/L4, and a
  finned glass corner volume over the NW 10 m (the "meeting rooms above the main entrance").
- **Court:** brick walls with ribbon windows over the garden (and a second row on the slot walls), a glazed lower
  storey on the garden edge facing the slot, a glass guard, sloped `MAT_AtriumGlass` on M_CourtS with mullions,
  paths, and planting blobs.
- **Roofs:** louvres on the RTUs, exhaust caps, a hatch and a small AHU on the north-bar roof, vents on the gyms, a
  ridge cap on the arena, metal copings on the brick parapets and white copings on the concourse.

**Verify after facades** (no waiver needed now): iou_lidar_tolerant 0.9563, up from 0.946, so the gate passes;
iou_lidar 0.9154; iou_osm 0.9304; roof residual median 0.03, p95 0.143, bias -0.01; model-only beyond 1 m 0;
lidar-only beyond 1 m 294, down from 361. targets_missed ['iou_lidar_tolerant 0.9563 (>= 0.97)']: the remaining
lidar-only cells are the tree crowns over the east and south walls and the Tech St planters, cars and street trees
(see Verify above).

**Open questions for review.** The Skibo Gym shell is still not located; no face has a historic treatment, because no
1923 brick was seen from Tech St. The north bar's cladding and window grid are unverified, as are the east and south
clerestory bands. The south block's long window and sign positions come from photo proportions (about ±2 m). The
mid-block canopy may be deeper than modelled: lidar can't see under it, and the photo shows a covered terrace with a
glass rail at its south end that is not modelled.

## Fixes after review (export pass, 2026-12-02)
All scripted in `src/massing.py` + `src/facades.py` (re-run `facades.py`; it re-runs the massing in-process and saves).
- **Skibo Gymnasium (review defect 1).** `F_S_Skibo_*` (was `F_S_Arena_*`): buff brick, six round-arched windows at
  local u 4.0/8.4/12.8/17.2/21.6/26.0 (3.0 m wide, sill 32.3, spring 34.0, head 35.5) with green multi-light sash
  (`MAT_SashGreen`) and cast-stone sills, a light string course 36.50..36.60 (`MAT_CastStone`), a dark-brown brick
  frieze 36.60..37.40 (`MAT_BrickBrown`) and a projecting green tile eave 37.45..37.88, w -0.05..0.85, with cresting
  (`MAT_GreenTile`). The eave wraps the SW and SE corners. The brick gable triangle and its rake coping are gone. In the
  massing, the ridge now stops 0.6 m short of the south wall (`HIP`), so the gable end is a small membrane hip behind
  the eave. The relief and clerestories are off the south face.
- **Skibo west and east walls: UNVERIFIED.** `F_W_HallLow_*` (SW corner, v -383..-397.6; 2 arched windows, grade 25.4,
  so 7 m of plain brick below them) and the new `F_E_Skibo_*` (east wall v -397.6..-340.4; 11 arched windows at a 4.4 m
  pitch, the one at u 4.0 skipped because grade 32.7 is above the sill) get the same treatment. Trees hide the east
  wall in every source, and there is no imagery of the SW corner below the concourse roof. The hall band above the
  concourse (`W_HallBand`) keeps the tan "heartbeat" brick that Street View shows from Tech St.
- **Roof furniture (defect 2).** The invented north-bar AHU, hatch and five exhaust caps were deleted, and so were the four
  hall-roof vents, which have no lidar return either (max 37.90 over the 37.82 roof). Added from 0.5 m lidar clusters:
  units u 444.5..446.0 v -296..-295 (38.05), u 447.0..448.0 v -286..-285 (38.07), u 477.0..478.0 v -281.5..-280.5
  (37.75), a vent pipe at u 472.2 v -280.0 (37.75), and the exhaust stack u 478.5..480.0 v -296.5..-295.5 (39.5). The
  stack stands on `M_Penthouse`, a raised 38.15 block that the lidar shows north of the NE tooth and that the massing
  pass missed.
- **Backface culling (defect 3).** The massing materials (`MAT_BuffBrick`, `MAT_MetalPanel`, `MAT_RoofMembrane`,
  `MAT_Paving`, `MAT_GreenRoof`) are now single-sided. Only the three glass materials stay double-sided.
- **Dock (defect 4).** One 3.4 m overhead door (v -315.4..-312.0, head min(grade + 3.6, 26.35) = 26.35, below the 26.6
  canopy underside) and a 1.0 m personnel door (v -311.8..-310.8, head grade + 2.2). There is a white fascia on the
  canopy's three free edges (`F_Dock_Fascia`, z 26.6..27.15). The east wall is split into `E_Skibo` (gym) and `E_Hall`
  (the new north gym: relief, clerestories, dock).
- **North-bar parapets (defect 5).** The brick skins of N_Bar, E_Bar, S_BarStep, E_BarArm and S_BarArm now rise to
  Z_N + 0.35 = 36.95, with a metal coping to 37.07 (lidar 36.91-37.11) and an inner return face over the roof. The glass
  corner opening in N_Bar goes up to the parapet. `E_Tooth` got the end cap it was missing (its skin stops 0.4 m short
  of the tooth corner).
- **Fin and mullion end faces (defect 6).** `fins()` insets the end fins 0.06 m, so they no longer lie in the plane of
  the curtain wall's end mullions.
- **North facade (defect 7): no change.** Still flagged: there is no street entrance and the west half has a 4 m blank
  base, both unverified. Add ground-floor glazing and an entry if a Margaret Morrison St pano appears.
- Evidence pano (reference only, never saved or used as a source): Street View 5299 Frew St, Sep 2022, pano
  `WehJ9LDHkWfGEZ2Gc7UafA` at G (461.7, -414.0).
