# Cathedral of Learning: massing notes (pass 1)

University of Pittsburgh, 4200 Fifth Ave. OSM `way/30678664`, slug `cathedral_of_learning`, collection
`CATHEDRAL_OF_LEARNING`. **Not CMU: the manifest needs `"cmu": false`.**

Charles Z. Klauder (architect), built 1926-37, dedicated 1937. Late Gothic Revival skyscraper on a steel frame
clad in Indiana limestone. 42 storeys, 535 ft (163 m) published height. A four-storey Commons Room (a
half-acre Gothic hall, vaulted, ~16 m high) is under the tower. Nationality Rooms are on floors 1 and 3.
Sources: en.wikipedia.org/wiki/Cathedral_of_Learning, the University of Pittsburgh's Nationality Rooms pages,
and the USGS 3DEP PA_17County_D24 lidar (2024) in `ref.json`. Google Maps 3D was used for reference only (a
render-lock burst of 5 obliques, nothing saved).

## Frame

All numbers are in the plan frame used by `src/massing.py`. TH = 43.5 deg CCW from east:

    x = u cos TH - v sin TH,   y = u sin TH + v cos TH       (u = x cos TH + y sin TH, v = -x sin TH + y cos TH)

- u runs NE: u min is the **Bigelow Blvd** (west) end and u max is the **Heinz Chapel / Bellefield** (east) end.
- v runs NW: v min is the **Forbes Ave** front (Stephen Foster Memorial lies just past it) and v max is the
  **Fifth Ave** front.
- Tower centre (u -516.5, v 392.8) is world (-645.0, -70.6).
- Grade: 4.3-4.7 on the Forbes and Bigelow sides, 8.0-8.2 on the Fifth Ave side and the east lawn (DEM). The
  massing bottom is BOT = 3.0.
- The OSM outline sits about 1 m north (+v) of the lidar walls and is ~0.7 m short in v, so **the base is traced
  from the lidar, not from OSM**.

## Volumes (`CATHEDRAL_OF_LEARNING_MASSING`, 41 objects, 632 tris)

Base (Commons Room block), lidar wall lines: Forbes front v 358.5 (corner bays 357.3), Fifth front v 426.9
(bays 428.1-428.3), east end u -491.9, west wings u -570.8 (S) / -571.0 (N), west recess face u -562.1.

| object | plan (u; v) | top z | note |
|---|---|---|---|
| M_Base | u -562.1..-491.9; v 358.5..426.9 (+ east projection u -491.9..-488.5, v 389.8..395.8) | 21.35 | 3 m roof strip inside a parapet to **22.6** (facade pass) |
| M_BaseW_S / M_BaseW_N | u -570.8..-556.9; v 360.3..375.0 / u -571.0..-556.9; v 412.3..425.0 | 22.45 | the two Bigelow-side wings |
| M_BaseW_Mid | u -562.1..-556.9; v 375..412.3 | 21.35 | strip behind the raised west terrace |
| M_BaseW_Hump | u -566.8..-561.0; v 414.0..422.6 | 24.3 | raised roof on the north wing (23.4 at v 414-418) |
| M_Terrace | u -556.7..-496.3; v 362.7..423.0 | 24.75 | second roof level, parapet ~25.0 at its edge |
| M_Deck / M_Deck_NWx | u -550.6..-507.6; v 368.4..416.8 | 25.4 | inner deck round the tower, parapet 26.4 at its edge |
| M_Entry_S (Forbes) | u -520.7..-512.2; v 357.0..367.9 | 26.2 | entrance pavilion on the tower axis |
| M_Entry_N (Fifth) | u -520.7..-512.2; v 417.6..428.3 | 26.2 | entrance pavilion on the tower axis |
| M_Entry_W (Bigelow) | u -562.1..-551.5; v 388.3..397.8 | 25.4 | west pavilion, above the raised terrace |
| M_Bay_SW/SE, M_Bay_NW/NE | u -528.4..-524.7 and -507.7..-503.8, 1.2 m proud | 21.35 | projecting bays on Forbes and Fifth |
| M_Annex_S / M_Annex_N | u -502.4..-492.1; v 342.5..358.8 / 426.6..443.2 | 18.55 | low strips past the east corners (parapet 20.2 at the main block) |
| M_Terr_W | u -570.0..-562.0; v 375..411.8 | 8.1 | raised terrace between the west wings (balustrade 9.0 on the outer edge) |
| M_Stair_W | u -572.7..-570.0; v 380.6..407.6 | 6.9 | steps down to Bigelow grade (4.5): give it real treads |
| M_Sky_SW1 / M_Sky_SW2 | u -546.2..-542.9 / -536.2..-532.9; v 372.6..379.4 | 27.8 | skylight lanterns (`MAT_SkylightGlass`); no lidar returns through the glass |
| M_StairHouse_NW / _NW2 | u -536.2..-532.7; v 401.8..413.0 / 413.0..415.6 | 27.7 / 26.9 | roof structure on the NW deck |

Tower (a Greek cross of arms around a square shaft):

| object | plan (u; v) | top z | note |
|---|---|---|---|
| M_Arm_S (Forbes) / M_Arm_N (Fifth) | u -525.0..-507.8; v 367.9..379.6 / 405.9..417.6 | 67.0 | end gables to **69.4**, side parapets **68.2** |
| M_Wing_W (Bigelow) | u -540.6..-529.6; v 383.8..401.8 | 101.0 | parapet **102.5-103.2** |
| M_WingLow_W | u -551.5..-540.6; v 383.8..401.8 | 43.8 | parapet/gables 45.0-45.9 |
| M_Wing_E (Heinz Chapel side) | u -503.3..-492.1; v 383.8..401.3 | 52.0 | parapet 53.2 on the long sides |
| M_Shaft | u -529.8..-503.1; v 379.4..406.1, 1.2 m chamfers | 120.9 | main shaft; corner piers end at 120.9 (pinnacles to ~124) |
| M_ShaftCross | same, corners cut back 3.4 m | 128.8 | the 128.8 roof terrace; parapet **~130.0** on the outer edge |
| M_Upper | u -525.3..-507.5; v 383.7..401.7 | 151.1 | upper shaft |
| M_UpperFlank_W / _E | u -529.3..-525.1 / -507.7..-503.6; v 388.3..396.8 | 151.1 | side flanks of the upper shaft, parapet 152.3-153.3 |
| M_Crown | u -525.3..-507.5; v 383.7..401.7 | 158.2 | crown block; mid-side bays at 158.2, outer lip 156.3 |
| M_Turret_SW/SE/NW/NE | 6 m octagons centred (u -522.1 / -510.6, v 387.0 / 398.6) | 161.7 | crown corner turrets, pinnacle points to 163.3-165 |
| M_Lantern / M_LanternTop / M_Spire | u -521.0..-511.6; v 388..397.4 / -518.6..-514.1; 388.9..395.6 / -517.8..-515.2; 389.4..394.5 | 159.4 / 161.2 / 162.9 | stepped centre of the crown |

The highest lidar return is 177.5 (one point at u -518, v 394: the lightning rod or flagpole). The DSM peaks at
170.2. Neither is modelled.

## Lidar fit (`hero/verify.json`)

- roof_residual_median_abs **0.04 m**, p95 **0.40 m**, bias -0.02, 1399 cells compared.
- cells_model_only_beyond_1m **0**.
- iou_lidar_tolerant **0.873** (gate 0.95). There are 874 lidar-only cells, and **all of them are trees or
  canopy** inside the 6 m buffer: the Fifth Ave street-tree row (v 429-436), the east lawn trees (u -491..-485),
  the Bigelow and Forbes side trees, and the trees beside the north annex (u -510..-503, v 430-447). `src/gaps.py`
  checked them against the raw points. 716 are multi-level returns (z spread > 1 m or sd > 0.3). 95 are smooth
  but sit at scattered heights of 10-24 m outside the walls (crown tops, not a roof level). 61 have no raw
  points. With the tree-like cells masked, the tolerant IoU is **0.975**. The export pass needs
  `--accept-iou "<reason>"`, for example: "lidar-only cells are the Fifth Ave street trees, the east-lawn,
  Bigelow and Forbes trees inside the 6 m buffer (716 multi-return cells, 95 smooth crown tops at 10-24 m, 61
  DSM-only); tree-masked tolerant IoU 0.975, 0 model-only cells, roof median 0.04 m (src/gaps.py)".

## hideProcedural

The OSM `building:part` ways 841117936-841117946 (946 is the 115-vertex base part tagged 15.5 m against 70 m of
lidar) are all assigned to this outline in `build_buildings.py`. They are emitted as `parts` of `way/30678664`
itself, so the hero model already replaces them. **Do not list them in `hideProcedural`.** A hidden id is
dropped from `parts`, and the minimap and the model-load fallback draw the hero's footprint from those parts.
No other OSM outline lies inside the model: Stephen Foster Memorial (`way/121051329`) and the Log Cabin
(`way/154258438`) are separate neighbours and stay procedural. So `hideProcedural` is `[]`.

## For the facade pass

What matters most: the silhouette, setbacks, crown and vertical piers are seen from most of campus. Then detail
the lower floors and the Fifth / Forbes entrances.

- **Material**: one dominant stone, Indiana limestone. It reads as a pale buff-grey, darkened and streaked
  (soot) in the recesses between piers and lighter on the pier faces. Use `MAT_Limestone` for piers and walls and
  perhaps a darker `MAT_LimestoneDark` in the window recesses. Windows are dark, small-paned steel casements in
  tall vertical strips. Roofs are flat membrane, invisible from the ground.
- **Vertical piers**: every tower face is a set of continuous full-height limestone piers (buttress strips
  ~0.6-1.0 m proud) with recessed window strips between them, running uninterrupted from the base to the
  setbacks. Wall-point slices (`renders/sl1.png`, `sl2.png`) show a sawtooth of piers about 2.5-3 m on centre on
  the shaft faces (u -529.8 / -503.1 and v 379.4 / 406.1). Each pier ends at a setback in a crocketed pinnacle
  (the 120.9 corner piers, the 128.8 terrace, the 151.1 flanks and the 161.7 turrets).
- **Arms (Forbes / Fifth, to 67 m)**: the end face of each arm has a very tall pointed-arch window bay over the
  entrance pavilion, with the gable at 69.4. In Google 3D the Forbes arm end is a full-height Gothic window
  framed by two piers.
- **Entrances**: Fifth Ave pavilion (u -520.7..-512.2, outer face v 428.3, world centre about (-669.4, -44.8))
  and Forbes Ave pavilion (outer face v 357.0, world (-620.3, -96.5)). Both are pointed-arch portals on the
  tower axis into the Commons Room, at grade (Fifth ~8.1, Forbes ~4.6). The Bigelow-side pavilion (face u -562.1,
  world (-678.3, -101.9)) stands above the raised west terrace (8.1) with its stair down to the Bigelow grade
  (4.5).
- **Base (Commons Room block, roofs 21.35-26.2)**: three to four storeys of tall Gothic windows (the Commons Room
  inside is ~16 m high) between buttresses. Use the bay rhythm of the Forbes/Fifth fronts: projecting bays at
  u -528.4..-524.7 and -507.7..-503.8, recesses between them. Parapets: 22.6 at the outer edge and ~25.0 at the
  terrace step.
- **Crown**: four octagonal corner turrets (161.7, pinnacles to ~163.5) around a stepped lantern (159.4 /
  161.2 / 162.9). The mid-side bays between the turrets are at 158.2. The flanks below are at 151.1 with
  pinnacled parapets at 152.3-153.3.
- **Upper storeys**: the shaft between 67 and 120.9 has its windows in vertical strips between piers.

Uncertainties: the bay layout on the Fifth front's east half is hidden by street trees in the lidar (assumed to
mirror Forbes). The low annex strips (18.55) at the east corners are inferred from roofs only, and their purpose
is unknown (service wings?). Pier spacing is estimated from wall-point slices, not from drawings.

## Facades (pass 2, `src/facades.py`)

Re-runnable: it re-execs `massing.py` (no save), rebuilds every child collection of `CATHEDRAL_OF_LEARNING` and
saves. Collections: `_FACADE_N/S/E/W` (piers, buttresses, portals, stair; collide), `_ROOFS` (parapets, gables,
pinnacles, crown), `_WINDOW_DETAIL` (all glass, `cm_collide = 0`), `_TRACERY_DETAIL` (great-window mullions and
transoms), `_DOOR_DETAIL` (bronze door leaves, lanterns). 22,750 tris, 6 materials: `MAT_Limestone`,
`MAT_LimestoneDark`, `MAT_GlassDark`, `MAT_DarkBronze`, `MAT_RoofMembrane`, `MAT_SkylightGlass`.

Sources: Google Maps 3D obliques (Dec 2026; reference only, nothing saved) of the Fifth Ave face, the upper shaft
and crown, the Fifth Ave base and the east end; the lidar wall slices of the massing pass; the raw lidar points
for the Bigelow stair. Street View has no outdoor pano at the Fifth Ave doorway (it snaps to an indoor
Nationality Room photosphere), so the street-level comparison used low 3D obliques plus the renders
`renders/f_*.png`.

### Tower

- The tower massing (`M_Arm_S/N`, `M_Wing_W`, `M_WingLow_W`, `M_Wing_E`, `M_Shaft`, `M_ShaftCross`, `M_Upper`,
  `M_Crown`, `M_UpperFlank_W/E`) is rebuilt with its outer walls set back **D = 0.8 m**: that plane is the dark
  window recess (`MAT_LimestoneDark`). Interior (abutting) edges are pushed 1.1 m into the neighbour so no slot
  opens between volumes. Roof heights are unchanged. The shaft chamfers are not set back: they are the corner
  piers.
- **Piers**: 1.0 m wide, 0.8 m deep, back on the lidar wall line. Corner piers sit flush with the ends and the
  rest are evenly spaced at about 2.75 m on centre (2.5-3 m wall-point slices). Each rises from the roof it
  stands on to 0.35 m above its setback's parapet and ends in a 1.9 m pyramidal pinnacle. Shaft piers inside the
  cross plan run on to the 128.8 terrace (130.35 cap). Those in the cut-back corners stop at 120.9, and the four
  chamfer corner piers carry 3.3 m pinnacles (to 124.2, lidar about 124).
- **Windows**: one light per storey per bay on the recess plane (storey grid 25.4 + 3.62 k, sill +0.75, head
  +3.05). The top storey of each run has a pointed head.
- **Parapets**: 0.4 m thick on the recess line. Arms 68.2, with **gables** on the Forbes/Fifth ends to 69.4 and
  apex finials. Bigelow wing 102.8, low wing 45.4 (gable 45.9 on its Bigelow end). East wing 53.2 (gable 53.8).
  Cross terrace 130.0. Flanks 152.7 (gables 153.3). Crown 159.2.
- **Arm ends**: a great pointed window high under the gable. It is 9 m wide, with sill 49.4, springing 59.1 and
  crown about 65.5, in four lights with two transoms (3D obliques). Below it are four-light storeys between three
  stone mullion piers (26.2-48.3), with a string course at 48.3.
- **Upper shaft**: on the Forbes and Fifth faces a central great pointed bay (5.6 m wide, 131.0 to about 150.5)
  in two lights with three transoms, flanked by two narrow window bays a side (custom pier set). The crown's
  E/W faces above the flanks have three pointed lights each (152.2-155.6 + head).
- **Crown**: on each turret a band and corbelled cap (161.7-162.3), an octagonal spirelet to 165.0 (lidar
  pinnacle points 163.3-165) and eight small pinnacles. There are three pinnacles on each mid-side bay and
  pinnacles at the lantern steps, and the spire finial rises to 164.2. The flagpole/lightning rod (lidar 177.5)
  is not modelled.

### Base (Commons Room block)

- Buttresses 0.95 m wide and 0.45 m proud of the lidar wall line, about 4.3 m on centre. They have sloped
  weathered tops 1.6 m under the parapet and run from below grade, so they meet the ground on every slope.
  Features hidden by another volume, and the corner past the lidar (SW Forbes corner), are skipped.
- Per bay (3D obliques of the Fifth and east fronts): a ground storey of two square-headed lights (grade +1.2 to
  +3.6), a pair of tall pointed lights with stone hood moulds (from max(grade + 5, 11) to parapet - 4.2), and
  one small attic light. All lights have stone sills. The ground storey follows the local DEM grade (4.4 on
  Forbes / Bigelow, 8.1 on Fifth / the lawn). The wall behind the raised terrace takes its grade from the
  terrace (8.1).
- Parapets: 22.6 on the main block (1.25 m), 1.0 m on the wings, annexes and pavilion tops. The deck parapet
  is 26.4.

### Entrances

| entrance | faces | world (x, y) | sill | what is modelled |
|---|---|---|---|---|
| Fifth Ave (main, north) | Fifth Ave sidewalk, +v | door (-668.6, -45.7), face (-669.4, -44.8) | 8.10 (DEM 8.10 at the door, 8.04 6 m out) | pavilion cut back: a 1.2 m deep pointed-arch recess 3.5 m wide (springing 12.3, crown about 14.9) with walkable stone floor; bronze double doors; traceried glass tympanum over a transom bar; two orders of arch moulding; bronze lanterns either side; a three-light pointed window over it (16.3-23.0); corner buttresses with pinnacles; parapet 27.4 |
| Forbes Ave (south) | Forbes Ave / Schenley Plaza side, -v | door (-621.2, -95.7), face (-620.4, -96.5) | 4.72 (DEM 4.72 / 4.66 6 m out) | same as Fifth |
| Bigelow Blvd (west) | raised west terrace, -u | (-678.3, -101.8) | 8.10 (terrace) | pointed doorway 2.8 m wide in a 0.7 m proud stone surround, bronze double doors, tympanum glass, threshold step 0.15 |
| East (Heinz Chapel lawn) | the lawn, +u | (-624.7, -51.3) | 8.12 (DEM 8.07) | pointed doorway 2.2 m wide in a 0.5 m surround on the east projection (uncertain: inferred from the projection on the tower axis and the lawn walks; not confirmed in imagery) |

**Bigelow terrace stair** (raw lidar points, u -573.2..-570): a top landing at 8.1 on the doorway axis (v
389.5-396.5) opens through a gap in the terrace balustrade (9.0, lidar). Twelve risers of 0.175 m on 0.5 m treads
run down each way along the terrace wall to lower landings at 6.0 (lidar 6.0-6.3). From those, eight risers of
about 0.17 m on 0.36 m treads run west to Bigelow grade (4.4). Feet at (-681.4, -119.3) and (-695.9, -104.0).
Sloped 0.9 m cheek walls run on the outer edge of the flights. The westward last flights are inferred: the lidar
has no non-ground returns west of u -573.5, so their exact form is a guess.

Every collider riser is at most 0.175 m. The Fifth and Forbes recesses are walkable to the closed doors, and their
floors sit at grade, so there are no steps.

### Landscape hand-off

- The Fifth Ave forecourt walk from the sidewalk to the portal, (-669.4, -44.8) to about (-682, -31), at grade 8.1.
- The Forbes Ave forecourt and walk to the portal, (-620.4, -96.5) to about (-607, -111), at grade 4.7.
- The Bigelow Blvd walks from the two stair feet, (-681.4, -119.3) and (-695.9, -104.0), to the Bigelow
  sidewalk, and the planting bed or hedge at about 6-7.5 m along the terrace wall at u -575..-573 (lidar returns
  in front of the stair).
- The east lawn walk to the east doorway (-624.7, -51.3) and the Heinz Chapel lawn paths.
- The terrace paving on the raised west terrace (8.1), u -570..-562.

### Signage

No sign panel was modelled. The entrances carry no lettering that is legible in the imagery, and Pitt's
free-standing "Cathedral of Learning" ground signs belong to the landscape layer.

### Lidar check after the facades

roof_residual_median_abs 0.04, p95 0.40, bias -0.02, iou_lidar 0.820, **iou_lidar_tolerant 0.878** (up from 0.873:
the piers and buttresses fill the wall line), cells_lidar_only_beyond_1m 840 (trees, as before),
**cells_model_only_beyond_1m 0**. The SW Forbes corner buttress was left off because it alone produced one
model-only cell. model_max_z 165.0 (turret spirelets). The export pass still needs `--accept-iou`, with the
reason given above.

### Open questions for review

- The east doorway is inferred.
- The westward last flights of the Bigelow stair are inferred.
- The base bay rhythm (4.3 m) and the three window tiers are generic from the obliques, not counted bay by bay.
- The tower storey grid (3.62 m) is derived from 42 storeys, not from drawings.
- Pierced parapet tracery and crockets are not modelled (solid parapets and plain pyramids).

## Export pass (2026-12-11)

The review fixes are in `REVIEW.md` under "Fixes after review".
- `M_BaseW_Mid` is gone, and M_Base's ring stops at v 412.3 on the west.
- The turret bodies now reach 162.4.
- Every window, door and tympanum on a massing wall is a coplanar tile of that wall (`reg_hole` / `tile_massing` in
  `src/facades.py`). Glass is never laid over a face.
- The crown has a ring of screen walls at 163.5 and clusters of slim pinnacles on the turrets.
- After the fixes: 46,834 tris, collider 14,055 (exact), shadow 2,544. The IoU waiver cites 833 lidar-only cells.
