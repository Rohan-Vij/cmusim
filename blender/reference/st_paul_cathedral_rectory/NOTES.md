# St. Paul Cathedral Rectory (`st_paul_cathedral_rectory`, OSM way/104431161): massing notes for the facade pass

The rectory (parish house) of Saint Paul Cathedral. It stands on the **east side of N Dithridge St at the Fifth Ave corner**,
across Dithridge from Webster Hall. The cathedral is about 25 m to the east, across a lawn and garden with a round
path, a grotto and big trees. **Not a CMU building**: set `"cmu": false` in the manifest.

- OSM tags: `addr 108 North Dithridge Street` (the cathedral's postal address; Street View labels the rectory frontage
  106 N Dithridge St), `building:material=limestone`, `building:colour=beige`, `amenity=polling_station`. The OSM tag
  `building=cathedral` is wrong: this is a house. A food pantry ("St Paul Cathedral Food Pantry") runs from the building.
- Style: Tudor / Collegiate Gothic stone house of the cathedral complex, probably c. 1906 with the cathedral. **I found
  no published architect or date.** SAH Archipedia lists the "adjoining synod house and rectory" as part of the
  cathedral grouping, but it names no architect. Don't claim Egan & Prindeville in the manifest.
- Google imagery (Street View Nov / Dec 2024, Google 3D) is reference only. Nothing was saved or traced.

Sources for the manifest `sources`:

- https://sah-archipedia.org/node/17010 (SAH Archipedia, St. Paul Cathedral: the rectory and synod house form one group with it)
- https://en.wikipedia.org/wiki/St._Paul_Cathedral_(Pittsburgh) (the cathedral complex)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

## Registration

There is a single OSM outline, `way/104431161`, so `hideProcedural` stays empty. The OSM outline also takes in a low
garden terrace on the east side (u -284..-278.3, v 384..405.8). The DSM there is only 0.3-2.8 m above the DEM, with
sparse returns: shrubs, a railing and a square light-well / garden feature seen in Google 3D, not a roof. It is **not
modelled**. The cathedral (`st_paul_cathedral`, a separate hero) is ~25 m east at its nearest point. Nothing touches it.

## Frame

TH = **24.0 deg** CCW from east. The OSM edges and every lidar eave edge are straight in this frame to ±0.1 m.
**u runs ~ENE**, from the Dithridge St front (west) toward the cathedral garden (east). **v runs ~NNW** along Dithridge
St, from the Fifth Ave gable (south) to the north end facing the parking lot.
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`, `u = x cos TH + y sin TH`, `v = -x sin TH + y cos TH`.
Z is NAVD88 - 272 m. Every object sits at the identity transform with world vertices.

Grade: DEM 10.4 at the Fifth Ave end, 10.65 mid-Dithridge front, 10.9 at the north end, 10.8-11.1 on the garden
side. Massing bottoms are at the DEM minimum minus 1 m.

Helpers in `src/` (plain python, run from `src/`): `grid.py th cell [u0 u1 v0 v1] [zmin]` is a max-z grid in the frame,
`sec.py th u|v c0 c1 lo hi step` is a section (max / p90 / p50 / n per bin), and `lidar_only.py` lists the lidar-only cells
(output in `src/lidar_only.txt`).

## Massing objects (collection `ST_PAUL_CATHEDRAL_RECTORY_MASSING`, 12 objects, 172 tris)

Walls are `MAT_Limestone` and sloped roofs `MAT_SlateBrown` (shared with the cathedral). The flat link roof is `MAT_RoofMembraneDark`.

| object | what | numbers (u, v, z) |
|---|---|---|
| `M_NorthBlock` | 3-storey main house | walls u **-296.6..-283.9** (12.7 m), v **395.8..415.4** (19.6 m); eaves **20.2** both sides; slate slopes (~1.2 W, ~1.1 E, ≈50°) to a **flat deck 23.5** at u -293.85..-286.85, running full length. The ends (S at v 395.8, N at 415.4) are vertical walls. The lidar shows the deck corners at ~23.9-24.0 (probably coping / kneeler stones) and the middle of each end band dipping to ~21.5-22 within ~1.5 m of the ends. Treat the ends as low hipped or gabled-and-coped ends in the facade pass |
| `M_NorthChimney` | stone stack on the deck's east edge near the south end | u -289.6..-288.2, v 397.3..399.6, top **26.2** |
| `M_Porch` | gabled stone **main entrance porch** on Dithridge St | u -299.15..-296.6 (projects 2.55 m), v 401.3..405.9, ridge **15.9** along u at v 403.6, eaves 14.1. In Street View it has a pointed-arch doorway, stone copings and steps up from the sidewalk. The floor is raised ~0.6-0.9 m |
| `M_Middle` | 2-storey link between the north block and the cross gable | u -296.3..-284.0, v 390.6..396.0, flat roof **17.9** (east part, falls 18.5 → 17.9 toward the garden) |
| `M_MiddleRoof` | the link's Dithridge-side range | gable along v, ridge **20.65** at u -293.6, west eave **17.55** at u -296.3, v 388.6..396.0 |
| `M_CrossGable` | big cross gable facing Dithridge St (W) and the garden (E) | u **-296.3..-281.0**, v 383.7..390.7, ridge **21.65** along u at v 387.2, eaves 17.6, slope 1.16 (49°). The lidar peaks at **22.2** on both gable ends: these are stone parapet copings / finials |
| `M_CrossGableEast` | lower garden-side extension of the cross gable | u -281.0..-277.8, v 384.4..390.0, ridge 19.1, eaves 15.6. In Google 3D its east face has a large multi-light window |
| `M_Catslide` | the cross gable's south roof plane carried down over the SW corner | u -296.3..-294.0, v 380.3..383.9, from 17.6 at v 383.7 down to **13.65** at v 380.3 |
| `M_SouthWing` | 1½-storey wing toward Fifth Ave | u **-294.2..-285.8**, v 374.4..384.6, ridge **18.5** along v at u -290.0, eaves **13.4** (slope 1.21). The south gable wall faces Fifth Ave at v 374.4 |
| `M_SouthBay` | flat-topped bay with the big mullioned window on the Fifth Ave gable | u -292.1..-287.9, v 373.4..374.6, top **15.9** |
| `M_SouthChimney` | tall stack at the SW corner of the Fifth Ave gable | u -294.5..-293.0, v 374.8..376.3, top **21.3** |
| `M_EastChimney` | stack where the cross gable meets the flat link, garden side | u -285.0..-283.6, v 389.9..390.9, top **22.7** |

## Lidar fit (`hero/verify.json`)

- `roof_residual_median_abs` **0.02 m**, `p95_abs` **0.39 m**, bias -0.02, `cells_model_only_beyond_1m` **0**.
- `iou_lidar_tolerant` is **0.749**. All 211 lidar-only cells are vegetation (`src/lidar_only.txt`):
  - 119 cells: a big garden tree NE of the north block, crown to 30 m, 7 m above the roof deck.
  - 38: a tree SE of the cross gable, 17-22 m.
  - 13: trees in front of the Fifth Ave gable.
  - 2: a Dithridge street tree.
  - 39: hedges and shrubs 2.5-3.5 m tall along Dithridge, at the foot of the Fifth Ave gable, and on the garden terrace.
  - With vegetation removed, no lidar-only cells remain.
- The export pass needs `--accept-iou "trees: garden trees NE/SE of the rectory and Fifth Ave trees (crowns 17-30 m) plus 2.5-3.5 m hedges; no building cell is missed"`.

## For the facade pass (Street View Nov 2024 from Dithridge; Dec 2024 from Fifth Ave; Google 3D obliques)

- **Walls**: rough-faced buff-grey limestone ashlar, coursed. Smooth dressed limestone for window surrounds, stone
  mullions and transoms, string courses, gable copings with kneelers, and the porch. Stone chimneys have cap mouldings.
- **Roofs**: mottled brown / purple-grey slate (`MAT_SlateBrown`), steep (~50°). The gables have **raised stone parapet
  copings** (Tudor style), not eaves with bargeboards. Copper or dark gutters are on the long eaves.
- **Floors (estimate)**: ground floor ~11.4 (raised ~0.7 m above the sidewalk, steps at the porch), 2nd floor ~14.9,
  3rd floor ~18.3 in the north block. The 3rd floor sits partly in the roof: windows in wall dormers / dormers on the
  west slope, and the lidar shows 22-23 m maxima all along the east slope (u -285.5..-284.5): a row of wall dormers on the garden side.
- **Dithridge (west) elevation, south → north**:
  1. The catslide corner and the cross-gable front: a tall coped gable (apex 22.2) with 3-light mullioned windows on
     the ground and 2nd floors and a small light in the gable.
  2. The middle range under the 17.55 eave: an oriel / bay at the 2nd floor and pointed-arch (Gothic) ground-floor windows.
  3. North block: the **main entrance porch** (pointed-arch door, gabled coping, a niche or plaque above, stone
     steps, a hand rail). A 2-storey oriel or bay at the south end of the block (lidar 16-18 m at u -297.5..-296.6, v
     399-400) rises into a gabled dormer. Then regular 2- and 3-light mullioned windows on the ground and 2nd floors,
     and 3rd-floor dormer windows (several with AC units).
- **Fifth Ave (south) elevation**: the coped gable of the south wing, with a large mullioned-and-transomed window in
  the flat-topped bay (M_SouthBay). A tall chimney rises at the SW corner. Hedges and an iron fence line the Fifth Ave sidewalk.
- **Garden (east) elevation**: the cross-gable east end with a big multi-light window (M_CrossGableEast), the flat
  2-storey link (a skylight on its roof, seen in Google 3D), the north block's east wall with wall dormers, and a
  grade-level terrace with shrubs (not massed).
- **North end**: a plainer end wall facing the parking lot and Dithridge Towers.

## Uncertainties

- No architect or date: the building has no Wikipedia entry and no PHLF or SAH text of its own.
- The north block end treatment: the deck dips at both ends, the corners peak at ~24. Hipped ends or coped
  gable-parapets? Check Google 3D from the north (heading ~155) before detailing.
- The exact oriel / dormer positions are from oblique imagery only. Window counts need a Street View pass per bay.
- The hedge-height cells south of the Fifth Ave gable (13.4-13.7 m, flat-topped) could be a low stone wall or terrace
  rather than a hedge. Fifth Ave Street View shows shrubs and a fence there.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/st_paul_cathedral_rectory.blend --python blender/reference/st_paul_cathedral_rectory/src/facades.py`.
It re-runs `massing.py` in-process, rebuilds `ST_PAUL_CATHEDRAL_RECTORY_FACADE_{W,S,E,N}`, `_ROOFS`, `_WINDOW_DETAIL`,
`_TRIM_DETAIL`, `_RAIL_DETAIL` (the three `_DETAIL` collections have `cm_collide = 0`) and `SIGN_1`/`SIGN_2`, cuts every window
pane into the massing face it lies on (66 panes, 0 loose), adds box UVs and saves. The builder helpers (frames, pointed
arches, knife-in panes, stone flights) are copied from the Saint Paul Cathedral lane, so the two heroes share one vocabulary
and one material set.

Survey: Street View, Nov 2024 along N Dithridge St (heading ~66 at the porch, from the Fifth Ave corner, and from the north
by the parking lot), and Dec 2024 from Fifth Ave and the cathedral lawn. These were reference only. Nothing was saved or traced.

**Massing changes made in this pass (massing.py; the old file is kept as `src/massing_prefacades.py.bak`):**
- `M_NorthBlock` is now lofted. Both ends are **twin coped gables**: the north end is clear in Street View, and the lidar
  shows the same thing at both ends, with apexes 23.96-24.01 at u -293.85 / -286.85 and a valley of 21.2-21.7 at u -291.6..-289.2.
  The valley rises back to the 23.5 deck 2.5 m in from the south end and 2.8 m in from the north end. This answers the
  open question from the massing pass: the ends are coped gables, not hips.
- `M_Porch` is now open. It is a gabled cap (ceiling 13.95) over the pointed arch, plus `M_PorchWallS`/`M_PorchWallN` and
  `M_PorchFloor` (11.35), so the recess can be walked up to the house door.
- `M_SouthBay`: the walls stop at 15.25, with a hipped lead roof up to 15.9 at the gable wall.
- `M_Catslide`: the cross gable's south roof plane now runs east until it meets the south wing's west slope (the valley
  line runs from u -294.2, v 380.3 to u -290.5, v 383.9). Before this, a stone triangle stood on the wing roof.
- Verify after the facades: `roof_residual_median_abs` 0.02, `p95_abs` 0.385 (was 0.391), bias -0.01,
  `iou_lidar_tolerant` **0.758** (was 0.749), `iou_lidar` 0.670, `iou_osm` 0.799, `cells_model_only_beyond_1m` 0,
  `model_max_z` 26.2 vs DSM 26.21. The IoU gate is still missed for the vegetation reasons above (206 lidar-only cells),
  so the export still needs `--accept-iou`.

**Materials (7)**: `MAT_Limestone` (rough ashlar and dressed trim), `MAT_SlateBrown`, `MAT_RoofMembraneDark` (link flat
roof), `MAT_GlassDark` (leaded glazing reads near-black), `MAT_LeadCopper` (gutters, downpipes, ridge rolls, the bay and
oriel roofs, the skylight curb), `MAT_DoorOak` (doors, the entrance sign), and `MAT_IronBlack` (handrails, the "108" plaque).
All names and colours match the cathedral hero.

**Elevations**
- **Dithridge (W)**, north block: a water table; three broad pointed-arch 2-light windows (transom, sub-arches, two
  chamfered orders) between low piers, a set-off course at 14.75, then 2-light / 1-light stone-mullioned windows with label
  moulds on the 2nd floor (one small light just over the porch ridge), a string course at 18.2, and 2-light windows, the
  tall 2-light stair window over the porch, and a 3-light window on the 3rd floor. Also a moulded eave course with a lead
  gutter, 3 downpipes, a full-height pier at the porch, the NW angle buttress and the SW pier. The 2-light **oriel** south
  of the porch is corbelled out 0.7 m at the 2nd floor and has a lead lean-to roof under the string course. Under it is
  a pointed 2-light window.
- **Porch**: a pointed arch (two orders) with an impost course that stops at the arch, a coped gable, a niche, stepped
  buttresses at both front corners, single lights in the side walls, an oak pointed door at the back of the recess, and
  the "108" plaque (`SIGN_1`) on the south pier.
- **Link (W)**: 2-light and 1-light windows on 2 floors, eave 17.55.
- **Cross gable (W)**: 1-, 2- and 1-light windows on the ground floor, 1-, 3- and 1-light windows on the 2nd, a slit lancet
  in the apex, and coped rakes. The south rake runs the length of the catslide down to the SW corner buttress (coping top 22.15).
  A small light sits under the catslide.
- **South wing (W)**: the pointed-arch **side door** between the catslide and the chimney, and the broad SW chimney base
  with a weathered shoulder at 13.4-14.3 and a cap moulding.
- **Fifth Ave (S)**: the coped gable (kneelers, apex block), the bay window (5 lights x 3 tiers on the front, 1 x 3 on each
  side, a cornice, and the lead hip), the SE corner buttress, and a narrow light in the catslide's south face.
- **Garden (E)**, *estimated* (the garden is not in Street View; only Google 3D obliques and the Fifth Ave view):
  2-light windows in the south wing; the cross-gable south face; the east extension with the big 4-light, 2-tier window
  and a coped gable; the cross gable's upper coped end with a lancet; the link with a parapet coping and a glazed hip
  skylight; and the north block with regular 2-light windows on 3 floors and a stone **wall dormer** at v 402.9..405.1
  (apex 22.95; lidar 23.1). All chimneys have cap mouldings.
- **North end**: the twin coped gables with lancets, 2-light windows, the pointed **north door**, string courses at 14.75
  and 18.2, and the NW buttress.
- **Roofs**: lead ridge rolls on the cross gable, the east extension, the south wing, the link range and the porch.

Triangles: **10,962** (budget 60k). Collider 8,405, shadow 228.

Comparison renders (`renders/f_w_porch.png`, `f_w_sw.png`, `f_fifth.png`, `f_north.png`, `f_garden.png`, `f_aerial.png`,
`f_porch_close.png`) are taken from the Street View pano positions, with the eye 1.6 m above `REF_terrain`. They match the
photos for bay counts, the twin north gables, the porch, the oriel, the catslide and the chimney.

## Entrances

| entrance | faces | plan (u, v) / local (x, y) | sill | approach |
|---|---|---|---|---|
| **Main door** (oak, pointed head, at the back of the open porch) | N Dithridge St (W) | u -296.6, v 403.6 / (-435.1, 248.1). Porch arch u -299.15 / (-437.4, 247.0) | porch floor **11.35** | 5 stone risers of 0.17 m, the lowest tread run on as a 1.47 m landing at 10.67 (where the planters stand), foot at u -301.9 / (-440.0, 245.9) on the walk (DEM 10.45). Iron handrails on both sides |
| **Side door** (oak, pointed) | Dithridge / the Fifth Ave corner (W), between the catslide and the SW chimney | u -294.2, v 378.3 / (-422.6, 225.9) | **10.62** | one stone step (0.15 m) from the lawn walk (DEM 10.47) |
| **North door** (oak, pointed) | the parking lot (N) | u -288.4, v 415.4 / (-432.4, 262.2) | **11.0** | one stone step (0.19 m) from the lot (DEM 10.81) |

There is no loading dock. A garden-side door onto the terrace is likely but was not seen, so it is not modelled.

## Landscape hand-off

- The ivy and shrub beds along the Dithridge front, between the wall and the walk (u -301..-296.6, v 380..415), and the
  2.5-3.5 m hedges (see lidar_only.txt).
- Two planters with flowers on the porch-step landing at about (u -301.0, v 402.3) and (u -301.0, v 404.9).
- The free-standing **"St. Paul Cathedral / Rectory / Entrance"** sign is modelled (`SIGN_2`, a brown arched board on two
  posts at u -300.2, v 398.6 / (-436.4, 242.0)). Move it to the landscape spec if the beds are re-authored there.
- The black iron fence and hedges along the Fifth Ave walk and the cathedral lawn, the lawn path to the side door, and the
  garden terrace on the east (u -284..-278.3, v 384..405.8: shrubs, a railing, and a light-well or garden feature).
- The utility pole in the Dithridge bed at about (u -299.3, v 406).

## Export pass changes (see REVIEW.md "Fixes after review")

- The water table stops at the side door, the north door and the porch arch. Every door is reached over its step with no
  ledge, and the porch floor (11.35) runs out to the arch face.
- The north-block deck is `MAT_RoofMembrane` (8 materials now). `MAT_Limestone` is the cathedral's 0.74/0.71/0.64.
- There are two pointed 2-lights south of the porch, with the oriel on the pier between them. The side and north door
  heads are equilateral-pointed.
- `SIGN_1` is on the north porch pier as a `(...)` note, because the number (106?) is not confirmed. The OSM addr 108 is the cathedral's.
