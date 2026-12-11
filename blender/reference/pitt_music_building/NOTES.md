# Music Building (University of Pittsburgh), `pitt_music_building`: massing notes (pass 1)

OSM way/154464647, 4337 Fifth Ave at the corner of N. Bellefield Ave (the Bellefield side is addressed 119 N Bellefield
Ave). Not a CMU building: **cmu:false**. Collection `PITT_MUSIC_BUILDING`, massing in `PITT_MUSIC_BUILDING_MASSING`,
script `src/massing.py` (re-runnable, saves the .blend).

## What it is

- 1884 Richardsonian Romanesque house by Longfellow, Alden & Harlow, built for the Holland family (Carrie T. Holland's
  gift to W. J. Holland). Rock-faced buff/grey sandstone, steep dark slate roofs, tall stone chimneys, wall gables.
- One-storey addition (1920s per Wikipedia; its Romanesque stone facing is thought to date from the 1950s), flat-roofed,
  on the SW side of the house. It runs the full depth from the Fifth Ave front back to the parking lot. 2003 renovation
  added elevators (probably the small box on the addition's NW side).
- Sources: Wikipedia "Music Building (University of Pittsburgh)" (wikidata Q6941458); https://www.music.pitt.edu/.
  Google Maps 3D obliques from 8 headings plus top-down and two Street View panoramas (Nov 2024): Fifth Ave front
  from the SE, Bellefield side from the NE. Reference only, nothing saved.

## Frame

TH = 43.8 deg. u runs NE along the Fifth Ave front towards Bellefield Ave, v runs NW, away from Fifth towards the
parking lot and Ruskin Hall. `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Ground (DEM) slopes from 9.4 at
the S corner to about 10.0 at the Fifth x Bellefield corner and 10.7 at the back (NW).

Elevations: **SE = Fifth Ave** (main front), **NE = N. Bellefield Ave**, **SW = parking lot / Ruskin Ave side**,
**NW = parking lot (rear)**.

| Point | u, v | world x, y |
|---|---|---|
| addition S corner (Fifth x lot) | -304.75, 514.4 | -575.99, 160.34 |
| addition E corner on Fifth | -287.3, 514.4 | -563.40, 172.42 |
| addition W corner (lot) | -304.75, 545.45 | -597.49, 182.75 |
| house S corner (on Fifth, behind the terrace) | -289.5, 518.2 | -567.62, 173.64 |
| house E corner (Fifth x Bellefield) | -275.7, 518.2 | -557.66, 183.19 |
| house N corner (Bellefield, rear) | -275.7, 538.1 | -571.43, 197.56 |
| Fifth loggia centre | -278.5, 518.2 | -559.68, 181.25 |
| Bellefield wall-gable centre | -275.7, 527.35 | -563.99, 189.80 |
| back entrance canopy | -289.7, 546.2 | -587.14, 193.71 |
| stair/elevator box | -297.45, 547.0 | -593.29, 188.92 |

## Massing objects (all closed volumes, 548 tris; numbers are robust fits on the 2024 USGS 3DEP points)

- `M_Addition`: L-shaped flat block, roof **17.38** (point median 17.33). The edge returns reach 17.6-17.7, so the
  facade pass should add a **parapet/coping to about 17.7** on the outer walls. Outline: u -304.75..-287.3 for
  v 514.4..518.2 (it stands about 3.8 m in front of the house face), u ..-289.4 along the house, u ..-287.95 behind the
  house (v 538.1..545.45). The stair/elevator box (u -299.9..-295.0, v 545.45..548.5, same height 17.4) is part of the
  same polygon. Wall material `MAT_Sandstone`, roof `MAT_RoofMembraneDark`.
- `M_House`: u -289.5..-275.7 x v 518.2..538.1, one boolean-unioned closed volume:
  - main slate roof: ridge **26.99** along v at u -282.34 (v 524.9..531.4), slopes 1.18 (W) / 1.12 (E), i.e. about
    48 deg. Hipped 1.248 towards Fifth (SE) and 1.105 towards the back (NW).
  - `M_FrontGable` (Fifth): ridge **24.22** along v at u -279.99, slopes 1.075 / 1.054, spanning u -284.4..-275.7.
    This is the big stepped front gable over the loggia.
  - `M_FrontDormer` (Fifth): two-window dormer left of the front gable, ridge **22.37** at u -285.80, u -287.35..-284.4.
  - `M_SWGable`: cross gable towards the addition, ridge 24.16 along u at v 526.03, slopes 1.0/1.04. Only its upper part
    shows above the addition roof.
  - `M_NEDormer` (Bellefield): central **wall gable**, ridge **25.0** along u at v 527.35, v 524.6..530.3. It has a
    louvred vent in the peak and a band of 4 attic windows (Street View).
  - `M_NEDormerS` / `M_NEDormerN`: the small dormers at each end of the Bellefield slope. The S one has ridge 22.26 at
    v 520.9 (shallow 0.63 slopes); the N one is a sloped top, z = -35.115 - 0.639u - 0.226v (about 22).
  - `M_NWBlock`: flat-topped back block **23.25**, u -289.5..-285.0, v 534.1..538.1, with a steep (5:1) mansard-like
    drop to the NW eave at 19.3. East of u -285 the back is the plain NW hip.
  - Pieces unioned into the house stand 2 cm proud of the walls they share (coplanar faces break the exact boolean).
- Back wing (kitchen ell), flat/shed roofs, `MAT_RoofMembraneDark` (the top-down view is too dark to tell membrane from
  slate; the facade pass may change it):
  `M_Wing_W` shed 15.58 -> 14.12 (u -287.95..-283.2, v 538.1..545.6), `M_Wing_Bump` 16.55 (u -283.2..-282.0,
  v ..541.7), `M_Wing_E` 15.6 (u -282.0..-275.7, v 538.1..541.7), `M_Wing_Low` shed 15.9 -> 13.0 (u -283.2..-280.2,
  v 541.7..545.6).
- Chimneys (stone, from z 18 up), tops = p90 of their points:
  `M_Chimney_SW` 27.27 (u -286.9..-285.1, v 527.9..528.9, on the SW slope), `M_Chimney_SE` 25.08 (left of the Fifth
  dormer, at the S corner), `M_Chimney_NE_S` 25.06 and `M_Chimney_NE_N` 24.99 (flanking the Bellefield wall gable,
  flush with the NE wall), `M_Chimney_NW_W` 26.58, `M_Chimney_NW_Mid` 24.98, `M_Chimney_Wing` 23.31.
- `M_FrontWall`: low stone terrace wall in front of the house on Fifth, u -287.6..-280.1, v 514.4..515.5, top 11.78
  (points 11.83). Shrubs sit behind it, and the loggia steps are between the wall and the house face (v 515.5..518.2,
  no points above 1.5 m).
- `M_BackPorch`: flat entrance canopy on the parking-lot side at the addition/wing corner, u -291.2..-288.2,
  v 545.45..546.9, top 14.0.

## Elevations for the facade pass (Street View / 3D, approximate)

- **Fifth Ave (SE), addition**: rock-faced coursed sandstone, one tall storey over a raised basement. Four large
  **round-arched windows** with radiating voussoirs, sills at about 11.8 and springing at about 14.3. Small rectangular
  basement windows below (about 10.0-11.0). A moulded belt/cornice at about 15.8, then a plain parapet to about 17.7.
- **Fifth Ave (SE), house**: raised basement, ground floor, second floor, attic.
  - Ground floor: an open **loggia of two round arches** at the E corner under the front gable (about u -281.5..-276).
    This is the main entrance, reached by steps behind the terrace wall. Under the dormer there is one big arched
    window matching the addition's.
  - A belt course at the second-floor sill (about 15.0).
  - Second floor: 4 rectangular windows across the front gable and 1 under the dormer.
  - Attic: a band of 3 small windows in the front gable and 2 windows in the dormer.
  - The tall SE chimney rises at the S corner.
- **Bellefield (NE)**: rock-faced sandstone, three storeys plus attic.
  - Basement windows sit just above grade.
  - Ground floor, from Fifth (left) to the rear: the loggia's side arch, then a single window, a pair, a single, and
    two windows towards the wing.
  - A belt course at the second-floor sill, with paired 1-over-1 windows on the second floor.
  - The wall gable rises through the eave between the two chimney stacks, with a 4-window attic band and a louvred
    vent. Small dormers sit at both ends of the slope. There is a downspout left of centre.
- **SW (lot) side of the addition**: plain stone wall with a row of small high windows (clerestory, about 10 openings)
  under the parapet.
- **NW (rear)**: the addition's rear wall with the stair/elevator box, the back entrance canopy and the low wing.
- Materials: `MAT_Sandstone` (0.62, 0.58, 0.50, shared value) for all walls. The imagery reads buff-tan, rock-faced
  ashlar with darker weathering. Pitched roofs are `MAT_Slate` (shared value, dark grey slate), flat roofs
  `MAT_RoofMembraneDark`.
- Floor levels (estimates from Street View proportions): grade 9.7-10.0, raised ground floor about 11.3, second floor
  about 15.0, attic floor about 18.8, main eaves 18.4 (W) to 19.7 (E).

## Lidar check

`hero.mjs verify` gives: roof_residual median **0.04**, p95 **0.15** (336 flat cells, all on the addition); bias +0.03;
cells_model_only_beyond_1m **0**; iou_lidar_tolerant **0.8635**; iou_osm 0.926; model max 27.27 vs DSM max 26.97 (the
SW chimney; the DSM's 1 m cells average the stack top).

The IoU misses the 0.95 gate because of trees, not the building. Of the 150 lidar-only cells inside the 6 m verify
ring, about 126 are the large street tree on Fifth Ave in front of the addition (crown 14-17 m above grade, over the
addition's E corner). Most of the rest are the Bellefield street trees, including the small tree at
u -275..-272, v 526..529.5 that Street View confirms. A separate low flat-roofed building also falls in the ring
(roof 15.3, from v 548.8 NE of the stair box, with a point-free gap between it), as do a few parked vans on the SW lot.
`src/iou_cells.py` lists them. **The export pass needs**
`--accept-iou "street trees on Fifth Ave and N. Bellefield Ave and the separate low building behind fall inside the 6 m verify ring"`.

Verify only scores flat cells, so the pitched roof is checked against the raw points in `src/roofcheck.py`:

- house roof: median 0.10, p95 1.18; without points within 0.6 m of a chimney, median 0.10, p95 0.96.
- addition: median 0.05, p95 0.19.
- wing: median 0.09, p95 3.6; without chimney points, p95 1.9. This comes from the 1-2 m steps between the wing's small
  roofs, where the points straddle the edges.

## Uncertainties

- The **NW block** reads as a flat deck at 23.25 with a steep drop to the rear eave. It could be a flat-topped hip or
  a low gable behind a parapet; the rear is hidden by the wing in Street View.
- The **NE-north dormer** top is a single fitted plane (median residual 0.30); the real dormer is probably a small gable.
- **Back wing roof**: the levels are good, but whether they are slate or membrane is unclear.
- The **SW cross gable** is hidden behind the addition at street level, so only its roof is confirmed (lidar).
- The house's Fifth wall at v 518.2 follows the points. OSM puts the whole Fifth edge at v 515.5; that strip is the
  terrace/steps zone.
- The addition's front, 3.8 m forward of the house face, follows the points (514.6 first return) and matches Street View.

## Scripts

`src/massing.py` (build), `src/fit_planes.py` (roof fits), `src/lidar_grid.py` (1 m grids, TH 43.8),
`src/iou_cells.py` (lidar-only cell audit), `src/roofcheck.py` (model vs raw points), `src/_pts.npy` (points in u, v, z).

# Facades (pass 2)

Script `src/facades.py` (re-runnable; it re-runs `massing.py` in-process, carves the loggia, rebuilds the facade
collections and saves). Collections: `PITT_MUSIC_BUILDING_FACADE_{SE,NE,NW,SW}`, `_ROOFS`, `_WINDOW_DETAIL`,
`_TRIM_DETAIL`, `_ROOF_DETAIL` (the three `*_DETAIL` collections carry `cm_collide = 0`). 6 materials, all shared
names: `MAT_Sandstone`, `MAT_Slate`, `MAT_RoofMembraneDark`, `MAT_Glass` (dark sash glass), `MAT_TrimWhite` (cream
sash frames, downspouts), `MAT_DarkBronze` (doors, iron rails, ridge/hip rolls, flue pots). Box UVs, 1 unit = 1 m.

Survey: Google Street View Nov 2024 from four spots: Fifth Ave head-on from across the street, the Fifth x
Bellefield corner from the SE, the Bellefield side from the NE, and the rear path off Bellefield (backlit). Nothing
was saved. Renders from the same spots (eye 1.6 m over the DEM) are in `renders/facades/` (fifth, corner,
bellefield, rear).

How it is built: a rock-faced sandstone skin 0.3 m proud of every massing wall, so each opening has a real 0.3 m
reveal with the glass on the massing plane. Gable faces are skin pieces clipped to the massing roof outline, with
stone rake copings and kneelers. The low rear wing (walls only 2.5 m over the lidar ground) has no skin; its
windows sit flush on the massing face, so its cells stay inside the lidar edge.

- **Addition, Fifth front**: 4 round-arched windows (a group of 3 at u -300.75 / -298.0 / -295.25, plus one at
  -289.6), r 1.0, sill 12.3, springing 14.1. Each has a white frame, 3 lights, a transom at the springing, and 11
  radiating voussoirs with a keystone. Colonnettes with capitals stand between the grouped arches. Below are a
  continuous sill course (12.12-12.3), basement windows (head 11.0) and a louvred vent under the 4th arch, and a
  base course at 11.05-11.22. Above: a moulded cornice to 16.22, a parapet to 17.62 and a coping to 17.75 all
  round the addition (lidar edge returns 17.6-17.7).
- **Addition, SW (lot) side**: 10 small clerestory windows, 1.0 x 0.95 at 14.45. These follow the massing notes;
  there is no Street View of the lot.
- **Addition, rear and stair/elevator box**: plain walls, a small cornice, parapet and coping.
- **House, Fifth front**:
  - ground floor: the two-arch loggia (described under Entrances) and a glazed terrace door with a transom under
    the dormer line (u -285.45)
  - a belt course at 15.05-15.3
  - second floor: five 1-over-1 windows (0.95 x 2.0 at 15.42) at u -286.7 / -284.4 / -282.0 / -279.7 / -277.4
  - an eave string course at 18.48
  - the front wall gable with a grouped 3-window attic band (19.75-20.85)
  - the dormer with one window (Street View shows a single window, not two)
- **House, Bellefield (NE)**, from Fifth to the rear:
  - ground floor (12.0-14.1): the loggia side arch (sill 12.2, crown 14.3, voussoirs), then windows at v 522.6 and
    527.2 (both with carved panels above), 534.4, and a double window at 536.55
  - basement windows under the ground-floor windows; a water table at FL; a belt course at 15.3
  - second floor: windows at v 520.0, 525.0, a pair at 528.95 / 530.1, 534.4 and 536.9
  - an eave cornice at 19.55
  - the S dormer gable with one window
  - the central wall gable: a 4-window attic band (20.1-21.0) and a louvred vent in the peak (22.55-23.25), between
    the two chimney stacks, whose faces are skinned flush with the wall
  - the N dormer: a small window under the fitted massing slope
  - downspouts at v 523.75 and 535.3
  - the wing's double window at v 539.9
- **House rear (NW)**, above the wing: 2 windows at u -278.6 and -283.3, and an eave cornice at 19.62 (19.25 at the
  NW block).
- **House SW**, above the addition roof: the SW cross gable with 2 attic windows (assumed: hidden from the street),
  a window in the NW block's side face (assumed), and an eave course.
- **Wing**: windows on its NE, NW and rear faces, with copings at each roof level.
- **Roofs**:
  - dark ridge rolls on the main ridge (26.99), the Fifth gable, the SW cross gable, the Bellefield wall gable and
    two dormers
  - hip rolls on the four main hips, each stopped where it meets the front gable or the NW block
  - corbelled stone caps and flue pots on all seven chimneys, kept at or under each stack's lidar top
  - a metal-capped edge round the NW block's 23.25 deck
  - the addition roof is plain membrane. Its lidar reads 17.27-17.33 everywhere, so there are no hatches or units.
- **Signs**: none modelled. The only lettering seen is the low "University of Pittsburgh / Music Building" monument
  sign on the Fifth lawn, which belongs to the landscape layer. A glimpse of possible carved letters high on the
  addition's NE return was hidden by a tree and is not legible, so nothing was added.

## Entrances

| Entrance | Faces | Where (u, v) | Sill | What is modelled |
|---|---|---|---|---|
| **Main: loggia door** | Fifth Ave, reached by the corner stair | door at u -281.07, v 521.4 (back wall of the loggia) | 11.30 | See the loggia notes below |
| Back door (parking lot) | the Pitt lot NW of the building | addition rear wall SW of the stair box, u -302.4, v 545.45 | 10.88 (grade 10.58) | Cream solid double door 1.8 x 2.2, stone lintel, louvre 1.2 x 0.6 above (13.33-13.93), no canopy; colliding landing 2.6 x 1.5 at grade + 0.30 with one 0.15 step on its NE end (2 risers) |
| Fire-stair upper door (not an entrance from grade) | the lot, at the addition / wing corner | addition rear wall, u -289.7 | 13.75 | Solid dark door 1.0 x 2.1 on the steel fire-stair landing (deck 13.55-13.75 on posts, rail to 14.65, 18 risers of 0.176 down to grade at u -283.95); open steelwork, `TRIM_DETAIL`, no collision |

Fix pass: the earlier "terrace door" under the Fifth dormer (u -285.45) is a tall leaded window (sill 12.0, head 14.0), and
the earlier glazed back vestibule on `M_BackPorch` was really the fire-stair landing; `M_BackPorch` is no longer a
massing volume.

The main entrance in detail:

- The loggia is carved out of `M_House`: room u -282.4..-276.4, v 518.75..521.4, floor 11.30, soffit 14.6.
- There are two round arches on Fifth (r 1.2, springing 13.0, crown 14.2, 13 voussoirs each) and a side arch on
  Bellefield (r 0.8 over a 12.2 parapet). The arch infill runs through the wall thickness.
- The piers have carved capitals and bases.
- The door is a dark panelled double door, 1.5 m, with a transom to 14.3, a stone surround and a pendant lantern.
- The terrace in front (11.30) runs u -287.3..-275.7 behind the 11.78 terrace wall. From its E end the stair runs
  down NE along the front to the Bellefield sidewalk.
- The stair has 11 risers of 0.170 m on 0.30 m treads, from 11.30 to a 9.43 foot grade at u -275.2, v 514.6..516.4.
  It has a low stone stringer on the Fifth side, two iron handrails, and a level guard rail on the terrace edge.

**Rear path off Bellefield**: the rail seen running back between the wing and the next building is the fire stair
(review, rear SV); there is no separate wing entrance.

Collider: the loggia, terrace and stair are solid parts of FACADE_SE and the carved massing. The tallest riser is
0.17 m, the arches are open from 11.30, and the walk is level from the stair top to the door. Rails, frames and
voussoirs are in `*_DETAIL` collections.

## Landscape hand-off

- The low "University of Pittsburgh / Music Building" monument sign (dark panel on stone posts) on the Fifth Ave
  lawn, about u -291, v 509.
- The shrub row behind the terrace wall (u -287.6..-280.1, v 513.5..514.4) and the lawn in front of the addition.
- The street tree on Fifth in front of the addition's E corner, and the Bellefield street trees, including the small
  one at u -275..-272, v 526..529.5. All are in the lidar, so do not remove them.
- The Bellefield side lawn strip with its low concrete curb (u -275.7..-273, v 518..546).
- The concrete walk and rail along the rear path off Bellefield (about u -275..-272, v 543..548) and the parking lot
  paving on the SW and NW sides, including the apron in front of the back door (u -304..-300, v 547..550).
- The red-brick planter (about 4 x 1 x 0.7 m) at the rear end of the addition's SW (lot) wall.

## Lidar check after the facades

`hero.mjs verify --accept-iou "..."`: roof_residual median **0.04**, p95 **0.15** (336 cells), bias +0.03,
cells_model_only_beyond_1m **0**, iou_lidar_tolerant **0.8724** (was 0.8635; the waiver still applies),
iou_lidar 0.8068, iou_osm 0.9009, model max z **27.27** (unchanged, the SW chimney). Only the IoU target is missed,
for the reasons above.

The first facade build added 2 model-only cells: a stair handrail crossing a cell centre, and the skin on the low
rear wing corner. It also raised the max z to 27.39 (flue pots) and added two invented roof hatches with no lidar
support. All four were fixed: the rail moved, the wing windows went flush, the pots now stay under the stack tops,
and the hatches were removed.

`hero.mjs stats`: **13,174 triangles**, 6 materials, SHADOW 478 tris (from the massing), COLLIDER 11,674 tris.
All ok.

## Facade uncertainties (for the review)

- The rear (NW), the lot (SW) side of the addition, the SW cross gable and the NW block face are not in Street View,
  so their window counts are assumed.
- The rear entrance is a vestibule because the massing `M_BackPorch` is a solid block 3.3 m tall (lidar 13.7-14.1).
  If it is really an open canopy, the massing and this vestibule need changing together.
- The loggia depth (2.65 m inside), its soffit height and the door position were judged through the arches in
  Street View.
- The Bellefield ground-floor bays near the rear corner come from a projective fit of the Street View pano, good to
  about 0.5 m.

# Fix pass (after review)

- Chimneys: `CHIMNEY_Z0` in massing.py starts `M_Chimney_Wing` at 15.4 and `M_Chimney_NW_W` at 15.35 (under the wing
  roofs) instead of 18.0; nothing floats.
- Addition SW (lot) wall, rear wall and stair/elevator box: `MAT_BrickBuff` (buff stretcher-bond brick, shared value)
  with a flat parapet and thin stone coping, no cornice or base course. SW fenestration from the lot SV: 4 groups of
  3 cream blank panels (1.3 x 1.0, 14.9-15.9), 6 mid openings 1.6 x 1.6 (12.2-13.8; the ones at
  s 4.5 and 12.3 from the rear corner are blank), 4 basement windows 1.8 wide to 10.7 with segmental brick arches (the one
  by Fifth blank). The last 0.6 m by Fifth is the sandstone front's return. The stair box has a ground-floor window and
  a louvred vent on its lot face.
- Back entrance: see the Entrances table. Fire stair at the addition / wing corner replaces the invented vestibule.
- Low items: the Fifth dormer-line opening is a window; the wing's Bellefield window is a single 1-over-1 at v 540.0;
  gable skins under the slate planes sit 0.03 m below the roof so they no longer z-fight.
- 7 materials, 14,268 tris, SHADOW 466, COLLIDER 12,502.
