# Saint Paul Cathedral (`st_paul_cathedral`, OSM way/104431158): massing notes for the facade pass

Roman Catholic cathedral of the Diocese of Pittsburgh, 108 N Dithridge St, on the north side of Fifth Ave between
N Dithridge St (west) and N Craig St (east). **Not a CMU building**: set `"cmu": false` in the manifest.

- Designed by **Egan & Prindeville** (Chicago) on the model of Cologne Cathedral: twin west-front spires and a
  five-aisled nave. Cornerstone 1903, dedicated 1906; general contractor Thomas Reilly. Gothic Revival
  (Visit Pittsburgh calls it "Decorated Gothic").
- Walls, towers and spires are **limestone** (OSM `building:material=limestone`). PHLF notes that limestone was new
  to soot-darkened Pittsburgh. Roofs are **dark slate**, brown-grey in the orthophoto. The flat aisle roofs read light grey.
- **Height 247 ft (75.3 m).** The lidar spire tips are at 85.2, which is 75.2 m above the 10.0 grade. The published
  height and the lidar agree.
- 2005-07 renovation. In 2020 the stone facing, roof and stained glass were restored.
- Google imagery is reference only. Nothing was saved or traced. The orthophoto confirmed the plan: twin spires on
  Fifth Ave, a cross plan with the apse to the north, a wide west aisle and a narrow east one.

Sources for the manifest `sources`:

- https://en.wikipedia.org/wiki/St._Paul_Cathedral_(Pittsburgh) (Egan & Prindeville, 1903-06, 247 ft, limestone,
  Cologne model, the grotto of "Our Lady of Craig Street" on the east side, the 2020 exterior restoration)
- https://sah-archipedia.org/node/17010 (SAH Archipedia: twin spires and five-aisled nave after Cologne)
- https://www.visitpittsburgh.com/things-to-do/arts-culture/architecture/churches/ (Decorated Gothic)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

## Registration (for the manifest step)

All **9 OSM parts are `way/104431158#auto0..8`**, which are lidar-step auto parts of the one outline. Registering the
hero on `way/104431158` replaces all of them, so **`hideProcedural` stays empty**. The rectory (`way/104431161`,
west of the cathedral at x -440..-410) is a separate hero in this run. It is not modelled here.

## Frame

TH = **5.4 deg** CCW from east. I fitted it to the lidar: the nave eaves, the back faces of both towers, and the line
through the two spire tips. The OSM outline runs at ~4.2 deg and drifts ~1 m off at the chancel. Don't use it for
alignment. **u runs ~east along the Fifth Ave front. v runs ~north along the nave**, from the front at v 262.4 to the
apse at v 329.7. Conversions: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`, `u = x cos TH + y sin TH`,
`v = -x sin TH + y cos TH`. Z is NAVD88 - 272 m. Every object sits at the identity transform with world vertices.
The **symmetry axis is u -338.9**: the nave ridge, the mid-point of the spire tips, and the transept ends at
-360.7 / -317.0. The plan is symmetric about it except the aisles: the west side has an extra outer row.

Grade is flat: DEM 9.9-10.1 at the front, 10.1 along the sides, 10.4 at the west transept, 10.0 at the rear.
The massing bottoms are at 7.85, the DEM minimum minus 1 m. Remember that **the trees and the street are at ~10.0**.

Helpers in `src/`, run from `blender/reference/st_paul_cathedral`:

- `probe.py`: writes `_uvz.npy` from `_pts.npy`.
- `grid.py u0 u1 v0 v1 step [zmin]`: a max-z grid.
- `sec.py u|v c0 c1 lo hi step`: a section showing max / median / count per bin.
- `uvimg.py lo hi out.png`: a height image (`renders/analysis/uv54_12_46.png`).
- `point_check.py` (Blender): the massing top against 0.5 m lidar maxima per region.
- `tower_check.py` (Blender): the tower and spire profile.
- `iou_cells.py` (Blender): the lidar-only cells with height and spread (`renders/analysis/lidar_only.txt`).

## Massing objects (collection `ST_PAUL_CATHEDRAL_MASSING`, 50 objects, 818 tris)

| object | what | numbers (u, v, z) |
|---|---|---|
| `M_Nave` | nave + chancel walls (clerestory), one ring with a 3-sided apse | u -346.4..-331.4 (15.0 m) from v 262.4 to 324.4, then chamfers to the apse end face v 329.7, u -342.2..-335.6. Parapet / gutter top **34.7** |
| `M_NaveRoof` | slate roof | the planes rise at **1.28 (52 deg)** from **1.13 m inside** the 34.7 parapet line to the **ridge 42.85** at u -338.9. Gable at the front, hipped over the apse (ridge ends ~v 322). Plane-fit residual ~0 |
| `M_FrontGable`, `M_FrontFinial` | Fifth Ave gable wall between the towers | v 262.4..263.4, coping 35.4 -> apex 43.6. The lidar shows a statue or cross on the apex at **46.2** (u -340..-338) |
| `M_Transept`, `M_TransRoof` | transept | u **-360.7..-317.0**, v 300.6..315.8 (the `M_Transept` box runs between the 1 m gable walls, -359.7..-318.0, so no face doubles a gable face). Same parapet 34.7 and 52-deg planes; ridge 42.85 along u at v 308.2 |
| `M_TransGable_W/E`, `M_TransFinial_W/E` | transept end gables (the great windows face W onto Dithridge side / E onto N Craig St) | 1 m walls at the ends, coping apex 43.6, cross 46.2 |
| `M_Tower_W/E` (+ `_Belfry`, `_Octagon`), `M_Spire_W/E` (+ `_Finial`) | twin towers on Fifth Ave | axes **W (-353.35, 266.92)**, **E (-324.37, 266.92)**, 29.0 m apart. Shaft 9.0 m square (v 262.4..271.4) to **43.5** (balustrade level); belfry stage half 4.0 to **53.4**; octagonal stage apothem 3.6 to **62.5**; octagonal spire apothem 2.65 -> 84.6; finial + cross to **85.2**. Spire slope ~8.3. The lidar suggests crockets / gablets between 53 and 62 |
| `M_StairTurret_E`, `_Cone` | round stair turret on the east tower's east face (Craig St side) | centre (-320.3, 266.9), apothem 3.7, wall 22.3, conical roof to 29.6 (lidar 29.0 at the tower face) |
| `M_LeanTo_NaveW/E` | inner-aisle lean-to roofs against the clerestory | W u -351.0..-346.4 (25.3 -> 27.5), E u -331.4..-326.9 (25.5 -> 27.6), v 262.4..295.1. Buttress / pinnacle tops at **28.4** on their outer edge every ~5.2 m (v ~275.5, 280.6, 285.8, 291.0, 296.1) |
| `M_LeanTo_TransSW/SE/NW/NE` | lean-tos along the transept walls | S: v 295.1..300.6 rising 25.5 -> 27.3; N: v 315.8..321.6 falling 27.8 -> 25.5; u from the turrets (-356.5 / -321.4) to the nave walls |
| `M_Aisle_W` | west aisles, flat **21.2** (21.4 parapets) | inner aisle u -356.0..-351.0, v 271.4..295.1; outer chapel row u -361.7..-356.0, v 275.6..292.6 (two rows = the "five-aisled" plan; there is no outer row on the east) |
| `M_Aisle_E` | east aisle, flat 21.2 | u -326.9..-322.6, v 271.4..295.1 |
| `M_Ledge_W` / `M_Ledge_E` | plinth ledges outside the aisle walls | W u -362.4..-361.7 at **17.7**; E u -322.6..-321.7 at **13.3**, with buttress caps at 18.4 every ~5.2 m |
| `M_Turret_SW/NW/SE/NE` (+ `_Octagon`, `_Spire`) | four turrets flanking the transept gables | centres (-358.8, 297.7), (-358.8, 319.0), (-319.0, 297.8), (-319.1, 319.1); 4.6 m body to 41.0, run on in v to the transept wall (S turrets to v 300.6, N turrets from 315.8; review fix), octagon (apothem 2.1) to 43.8, spirelet (apothem 1.6) to **51.5** |
| `M_Annex_W` / `M_Annex_E` | flat rear annexes (sacristies) either side of the chancel | W u -360.2..-346.4, E u -331.4..-317.0, v 315.8..329.0; tops 17.7 / 17.6 |
| `M_Ambulatory` | low ring round the apse | to v 332.0 at the axis, top 17.9 |
| `M_Chimney` | round stone stack at the chancel's NW corner (Google 3D) | 16 sides, centre (-346.75, 323.55), 2.84 m across, **45.2**; cap band in trim |
| `M_Porch_NW` / `M_Porch_NE` | low rear entrance canopies | u -358.3..-355.0 / -325.2..-321.0, v 329.0..~331, top 12.7 (2.7 m) |

Materials: `MAT_Limestone` (walls, towers, spires, gable copings) and `MAT_SlateBrown` (sloped roofs, dark brown-grey as in
Google 3D; it replaced the blue-grey shared `MAT_Slate` after the review). `MAT_Limestone` is shared
with other heroes.

## For the facade pass

- **Main entrance: the Fifth Ave front (south, v 262.4)**, between and in the towers, facing the plaza and steps on
  Fifth Ave. Expect a central portal under the gable plus a door in the base of each tower, as at Cologne. Confirm
  the count, the gable / rose window above, and the steps in Street View. The lidar sees nothing over 1.5 m in front
  of v 262.4 except street trees and two ~2-7 m objects at (u -351..-347, v 254-255) and (u -335..-332, v 254-255),
  which are likely statues or lamp standards.
- Side doors: probably in the transept ends (W toward Dithridge, E toward N Craig St) and the rear canopies
  `M_Porch_NW/NE` (v ~330). The grotto of "Our Lady of Craig Street" is on the east side, in the garden between the
  east aisle and N Craig St. The orthophoto shows a low walled enclosure there, under 1.5 m in the lidar.
- Floor heights: aisle walls ~11 m (to 21.2), clerestory from the lean-to (27.7) to the parapet (34.7) = 7 m,
  transept gables to 43.6. Nave bays ~5.2 m between the buttresses, about 6 bays from the towers (v 271.4) to the
  transept (v 300.6). Chancel ~2 bays plus the apse.
- Tower stages: the shaft top at 43.5 is a balustrade / gallery ring. The belfry (louvred lancets) is 43.5-53.4.
  Pinnacles / gablets and the octagon are 53.4-62.5, then the crocketed stone spire with finial and cross.
  Transept turrets have the same vocabulary at small scale.
- Roof elements: the gable crosses 46.2 on all three gable apexes, the chimney 45.2, and the lean-to pinnacles 28.4.

## Uncertainties / not modelled

- **IoU waiver (verify ran with `--accept-iou`)**: tolerant IoU 0.9075, 305 lidar-only cells (307 at the review), 0 model-only.
  Most are trees:
  - 116 west of the west wall: big trees beside the west tower and the transept, which overhang the gap between the
    tower and the outer aisle row (u -361.7..-359, v 263..274)
  - 54 east, along N Craig St
  - 65 south, the Fifth Ave street trees
  - 63 north of the apse: trees, the canopies, a **~5 m-high link** (z ~15, u -352..-347, v 329..339) and a **flat
    25.9 roof NW of the apse** (u -366..-354, v 330..341). Neither is in the cathedral outline or OSM as a part of it;
    they are probably parish buildings. **Not modelled (decision after the review, defect 4):** both lie at y 297-312, north of
    the map's AOI edge (`pipeline/config.py`: y max 280). OSM is cropped there, so no building north of y 280 exists in the
    sim anywhere along this edge; the cathedral is only included because its outline crosses the edge. Modelling an
    unsurveyed neighbour (its outline runs past the lidar crop at v ~353) as part of this hero would be guesswork. If the
    AOI is ever widened north, the block becomes its own OSM building or hero.
  - Roof fit: median 0.09 m, p95 0.21 m.
- The spire and turret profiles fit within ~1 m of the lidar maxima. Crockets, gablets and pinnacles are for the
  facade pass.
- The front portal configuration and the stairs to Fifth Ave are unverified. Check them in Street View.

## Facades (pass 2, `src/facades.py`, re-runnable; it re-runs `massing.py` in-process first)

Survey: Google Street View, Dec 2024 from Fifth Ave head-on (pano at u -342.5 v 237.4), from Fifth and Craig (SE), from
Fifth and Dithridge (SW), and Nov 2024 from N Craig St at the east transept. All of it is reference only: nothing was
saved or traced. Proportions were scaled from the head-on view against the lidar stage heights (shaft 43.5, belfry
53.4, gable apex 43.6). Check cameras are in `src/views.py`. Renders are in `renders/facades/` (`wb_*` = Workbench,
`fifth_*` / `craig_*` = EEVEE). The diagonal light streaks in the Workbench renders are shadow acne in the render, not
geometry.

**Massing change (small, lidar-neutral).** The lidar shows nothing over 1.5 m in front of v 262.4, but Street View shows
the portal gables standing well proud of the wall. So the portal group sits in a **1.4 m recess**:

- `M_Nave` walls now start at v 263.8. The new `M_FrontUpper` closes the wall above the porch from 22.9 to 34.7.
- `M_FrontGable` now starts at the eaves.
- The roof and every lidar-facing top are unchanged.
- `M_LeanTo_NaveW/E` are split at v 271.4 (`*_Front`), so they no longer overlap the towers with coplanar faces.

Verify is unchanged: median 0.09, p95 0.21, bias +0.06, 0 model-only cells, tolerant IoU 0.9069 (was 0.8997).

Collections (all `ST_PAUL_CATHEDRAL_*`):

- `FACADE_S/E/W/N`: portals, doors, piers, buttresses, terrace, steps, cheek walls, water tables. These collide.
- `WINDOW_DETAIL`, `TRIM_DETAIL`, `SPIRE_DETAIL`, `RAIL_DETAIL`: `cm_collide = 0`.
- `ROOFS`: metal ridge caps that hug the 52-deg slate. The slate itself is the massing.
- `SIGN_1/2`: the two notice boards.

Materials:

- shared: `MAT_Limestone`, `MAT_StainedGlass` (as Heinz Chapel), `MAT_DoorOak`, `MAT_IronBlack`,
  `MAT_GlassDark`
- new: `MAT_LeadCopper` (ridge caps), `MAT_SlateBrown` (roofs); shared `MAT_SignWhite` (notice boards, after the review)

Stats: 56.2k triangles, shadow 848, collider 15.5k (budget 16k, tight). After the review fixes: 58.1k triangles, 8 materials,
shadow 918, collider 15.5k (walk zone exact 7.4k, upper decimated 8.1k).

Modelled:

- **Fifth Ave front.**
  - Three gabled portals in the recess. Centre: opening 3.3 m, oak double doors with iron strap hinges. Sides:
    opening 2.3 m, glazed inner doors with the oak leaves folded back on the reveals.
  - Each portal has three stepped orders with roll mouldings and colonnettes, a traceried tympanum, a crocketed gable
    with a roundel and finial, pinnacles on the four piers, and statues on the two inner piers.
  - The gallery arcade runs across the whole front at 20.6-22.9. Over the porch it stands back on a ledge behind the
    portal gables.
  - Great window: 4 lights, sill 23.7, apex 33.6, rose tracery in the head, hood mould. Statues and pinnacles on the
    flanking buttresses, and a figure at the window foot.
  - Gable: crocketed rakes, three lancets, cross arms on the finial.
  - Notice boards on the strips between the portal group and the towers: white panels in stone frames.
- **Towers.**
  - Shallow corner buttresses: 0.6 / 0.45 / 0.3. The lidar puts the faces at the buttress fronts.
  - Tower doors: two orders, hood, traceried tympanum, oak leaves.
  - Stage 2 front: a single tall lancet between two canopied statue niches, with statues on the front buttresses (Street
    View; review fix). The W tower's outer face keeps a 2-light window.
  - Stage 3: paired tall lancets with a hood on all four faces.
  - String courses, and a pierced balustrade at 43.5 with corner pinnacles.
  - Belfry: four louvred lancets a face, in two pairs under gablets, with a cornice and a balustrade at 53.4.
  - Octagon: corner pinnacles to 63.4, an open lancet and gablet on each face.
  - Spire: crockets on the arrises, two bands, four lucarnes, cross arms at the tip.
  - East stair turret: three slit windows and a cornice.
- **Nave and apse.**
  - Clerestory: 6 bays a side (2-light, sill 28.2, apex 33.9) and 2 chancel bays.
  - Apse: 3 tall windows over the ambulatory.
  - Cornice and pierced parapet on the 34.7 eaves, broken at the transept.
  - Lean-to walls: small 2-light windows. Pinnacles to 29.0 on the lidar 28.4 buttress tops.
- **Aisles.**
  - East: tall 2-light windows (14.0-19.6), small lancets in the 13.3 base ledge, buttresses capped at 18.4, cornice
    and coping.
  - West chapel row: lower windows on the 17.7 ledge face, small upper 2-lights, buttresses capped at 17.7, and
    end windows on the S and N faces.
- **Transept ends (E on N Craig St, W).**
  - Traceried door: two orders and a hood, with oak leaves.
  - Single lancets either side of the door and higher up.
  - String course, then the arcade at 20.2-22.0.
  - Great 4-light window (22.5-35.1) with rose tracery.
  - Gable: three lancets and cross arms. Turrets: lancets at three levels, a cornice, and lancets in the octagon.
- **Rear.** Round-headed windows in the annexes and the ambulatory. Oak doors in the two rear porches, with a step and
  landing.

### Entrances (sill = the floor level, 10.95, unless noted)

| entrance | where (plan u, v -> shared x, y) | faces | sill / approach |
|---|---|---|---|
| Main: centre portal (oak double doors) | u -338.9 v 263.8 -> x -362.1 y 229.3 | Fifth Ave (S) | 10.95. Terrace 2.4 m deep, then 5 risers of 0.18 to the landing (10.05, 3.7 m deep), then 3 risers to the Fifth Ave sidewalk (foot v ~253; the east part of the width gets extra treads where the sidewalk falls). 4 handrails at u AX +-3.0 and +-8.4 |
| W / E side portals (glazed inner doors) | u -344.15 / -333.65, v 263.8 -> x -367.3 y 228.8 / x -356.9 y 229.8 | Fifth Ave | 10.95, same terrace and stairs |
| W / E tower doors (oak) | u -353.35 / -324.37, v 262.4 -> x -376.5 y 228.0 / x -347.6 y 230.7 | Fifth Ave | 10.95, on the terrace, which runs u -358.4..-319.3 (planters below it, outside the flight) |
| East transept door (oak) | u -317.0 v 308.2 -> x -344.6 y 277.0 | N Craig St | 10.95. Landing 1.3 m, then 12 risers of 0.165, landing at ~10.2, down to the Craig St walk at 8.8 (foot u ~-308) |
| West transept door (oak) | u -360.7 v 308.2 -> x -388.1 y 272.9 | drive / Dithridge side | 10.95. Landing, then 4 risers to 10.24. Confirmed in Google 3D (NW oblique) by the review |
| **West side door (glazed double door, probable accessible entrance)** | u -358.85 v 275.6 -> x -383.2 y 240.6 | south, off the west drive beside the W tower | grade + 0.15 (one 0.15 threshold step, step-free approach from Fifth Ave along u ~-359). Round window above (centre z 17.5) under a pointed hood. Street View Dec 2024 from Fifth & Dithridge (review defect 2) |
| Rear porches NW / NE (oak) | u -356.65 v 330.6 / u -323.1 v 331.0 -> x -386.2 y 295.6 / x -352.8 y 299.1 | rear yard (N) | ground + 0.17, one step. Still not surveyed |

The accessible entrance is probably the west side door above (OSM wheelchair=yes; no ramp on Fifth Ave or Craig St).
Originally: OSM says wheelchair=yes, but Street View shows no ramp on Fifth Ave or Craig
St. It is probably at the rear or the west side. To check.

### Landscape hand-off (not modelled: further than ~3 m out, or free-standing)

- **Fifth Ave forecourt.** Raised planting beds with low limestone curb walls either side of the main stairs:
  - west bed u -362..-349, v 252..260
  - east bed u -329..-316, v 252..260
  - beds at ~10.0, curb tops ~0.5 m over the sidewalk
- **Lamps.** Lantern posts at the ends of the upper flight (u ~-350.5 and -327.3, v ~258.5). Two double-headed lamp
  standards on the planter curbs near u -351 / -326, v 254. These are the ~2-7 m lidar objects.
- **Litter bins** at the top of the lower flight.
- **Ground sign.** A stone and black-panel sign reading "St Paul Cathedral / Diocese of Pittsburgh" in the west bed
  near Fifth Ave (u ~-363, v ~254).
- **East lawn** between the east aisle and N Craig St: a low stone retaining wall with a coping along the Craig St
  sidewalk, plus the walk to the transept stairs. The grotto of "Our Lady of Craig Street" (brick, 2004) is in this
  garden. Its exact position is not surveyed.
- **West side.** Black iron fence along Fifth Ave west of the cathedral, and the drive between the cathedral and the
  rectory.

### Open questions for review

- The west transept door and stairs, the rear porch doors, and all window counts on the west and north sides are
  inferred. They were not seen.
- The tower stage-2 window on the E tower's east face is omitted, because the stair turret is there.
- Front heights were scaled from Street View: door heads 13.6-14.1, gallery 20.6-22.9, great-window sill 23.7.
  Expect up to ~0.5 m error.
- The notice-board wording is not legible, so `SIGN_1/2` carry `(...)` notes only.

## Fixes after review (export pass, `src/massing.py` + `src/facades.py`, re-runnable)

- **Glass knifed into the walls (defect 1).** `pane()` now records every glass / louvre polygon, and `knife_panes()` cuts it
  into the massing face it lies on (same plane and facing, inside the face, no other coplanar face): the face is
  re-triangulated around the hole (`mathutils.geometry.tessellate_polygon` with holes) and the hole takes the pane's
  material, sharing its boundary vertices. 221 panes went into 104 faces; the massing stays closed; the proxies dissolve
  coplanar faces, so shadow and collider shapes are unchanged. The tympana, the side-portal glazed doors and the tower /
  transept door tympana became panes too. Only the 8 spire lucarne louvres lie on no massing face; they are loose 0.15 m
  out. `renders/fixes/check_fixes.py`: 0 glass faces with an opaque face 5 mm-10 cm behind (was 136 faces, 944 m2).
- **West chapel-row front (defect 2):** glazed double door (2.0 x 3.1 m with transom, oak stiles, stone surround, threshold
  step) under a 2.2 m round window with spokes and a pointed hood. Door parts are trim detail; the step collides.
- **Turret slots (defect 3):** turret bodies run on to the transept walls; SE lean-to meets its turret. `probe_slots.py`:
  every ray now stops on the turret face.
- **NW block (defect 4):** not modelled, beyond the AOI north edge (see Uncertainties).
- **Roof colour (5):** `MAT_SlateBrown` (0.29, 0.25, 0.22). **Chimney (6):** 16-sided round stack + cap band.
  **Notice boards (7):** `MAT_SignWhite` panels in limestone frames. **Tower stage 2 (8):** lancet between niches.
  **Inside corners (9):** four pinnacles to 37.3 at the nave / transept re-entrant corners (lidar 36.9-37.3).
- Budget: arcade arches 2 segments a side and wider tower / belfry balustrade pitch pay for the knife (+2.9k triangles).
