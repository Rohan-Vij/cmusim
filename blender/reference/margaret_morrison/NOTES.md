# Margaret Morrison Carnegie Hall (`margaret_morrison`, OSM way/27591314): massing notes for the facade pass

Margaret Morrison Carnegie Hall is the Hornbostel (Palmer & Hornbostel) building of the former Margaret Morrison
Carnegie College for women, about 1907, extended later. It stands on Margaret Morrison St (OSM addr 5001) between Cohon
University Center / the tennis courts (north-west), Posner Hall and Tech St (south / south-east) and Donner Ditch
(east). Today it houses the School of Design and part of Architecture. The north studio wing's sawtooth skylights are
the design studios. Like Baker, Porter and Hamerschlag, it is buff Hornbostel brick with cast-stone / terracotta
trim. **The dates and names above are from memory and have not been checked.** Confirm them and put published
sources in the manifest `sources` (CMU history / Architecture pages, SAH Archipedia, the Hornbostel campus plan).

Sources for this pass:
- the 2024 USGS 3DEP lidar in `ref.json`, which gave every massing number;
- OSM tags;
- a Google Maps 3D oblique survey (reference only, nothing saved). It covered the south front at heading 15, the
  NE corner at heading 195, and wide context views. The heading 105 / 285 shots missed the building because the
  camera sat too far off. The facade pass should take the west (tennis-court side) and east (Donner Ditch side)
  elevations from Street View or obliques.

## Frame

Plan numbers are in a grid G (as in `src/massing.py`):
- u runs along TH = -15.5 deg, i.e. ESE. Edge fits on the long walls disagree by ≤ 0.3 deg.
- v runs 90 deg further, i.e. NNE: along the studio wing, toward Cohon UC / Forbes.
- `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Z is NAVD88 - 272 m.
- Everything is at the identity transform.

| point | G (u, v) | world (x, y) |
|---|---|---|
| rotunda court centre | (419.78, -236.2) | (341.4, -339.8) |
| west wing SW / east wing SE corner | (394.85, -243.9) / (444.3, -243.65) | (315.4, -340.4) / (363.0, -353.2) |
| studio wing NW (north strip) / NE | (393.6, -164.2) / (417.25, -164.2) | (335.6, -262.9) / (358.4, -269.2) |
| studio wing jog (east face) | (410.35 → 417.25, -188.6) | (345.2, -290.9) → (351.9, -292.7) |

The OSM outline agrees with the lidar to about 1 m on the long walls (`iou_osm` 0.88). It misses the colonnade ring
(only its inner north arc is in OSM) and puts the west drum about 0.5 m too far west.

## Plan in one paragraph

The building is an L-on-a-bar:
- **South block** (the front, facing SSW over the rotunda court toward Tech St / Posner), made of:
  - two hipped **wings**: `M_WestWing` u 394.85..410.45 and `M_EastWing` u 428.9..444.3, both v -243.9..-213.6,
    ridges along v at 36.3;
  - the lower hipped **central bar** `M_CentralBar`, v -233.9..-218.0, ridge along u at 34.55 (v -225.6),
    running between the wings;
  - in the bay between the wings, on the south: the **semicircular colonnade** `M_Colonnade` around the open
    rotunda court (centre (419.78, -236.2), radius 10.25..13.55);
  - flanking the court at the bar's south corners: two square **pavilions** with pyramid caps, `M_TowerW` and
    `M_TowerE`.
- **Studio wing** (north wing) runs NNE from the west wing for 47 m: `M_Studio_S` u 397..410.35, then wider
  `M_Studio_N` u 397..417.25 north of v -188.6. Its low hip roof carries **nine sawtooth skylight rows** (`M_Saw*`).
  Two of the gaps in the north part have a high fin and a band instead of a trough (`M_SawFin*`, `M_SawBand*`).
- A round **drum** on the west face of the west wing (`M_WestDrum`) and a shallow **bow** on the east face of the
  east wing (`M_EastBow`). Both sit at about 26.5-27.4, i.e. about 2 storeys below the eaves.

The ground falls about 10 m from the west / north (DEM 12.5-17) to the east (DEM 5-8 along the studio wing's east
side, 8-10 under the east wing). So the east elevations are 1-2 storeys taller than the west ones.

## Objects (collection `MARGARET_MORRISON_MASSING`, 56 objects, 1324 tris)

Wall bottoms are the local DEM minimum - 1 m, unless a z_bot is given below.

| object | what | z (bottom -> top) |
|---|---|---|
| `M_WestWing` | hip roof. W plane slope 0.529 (eave 32.15 at u 394.85), E mirrored, S 0.466, N 0.423; flat ridge 36.3 along u 402.73 (v -235.3..-222.6) | 7.4 -> 36.34 |
| `M_EastWing` | hip roof. E slope 0.515 (eave 32.4), W mirrored, S 0.465, N 0.446; flat ridge 36.3 along u 436.6 | 7.0 -> 36.34 |
| `M_CentralBar` | gable along u. N slope 0.295 (eave 32.3 at v -218.0), S 0.26 (eave 32.4 at -233.9), ridge 34.6 at v -225.6. The rect runs u 405.8..433.6 into both wings, because the ridge shows between the wing hips | 7.2 -> 34.65 |
| `M_TowerW`, `M_TowerE` | square pavilions u 407.5..413.1 / 426.6..432.0, v -234.95..-229.35; pyramid apex 36.95 at (410.3 / 429.3, -232.15), eaves ~35.8 | ground -> 37.0 |
| `M_TowerW_Chimney` | stack on the west pavilion, u 408.0..410.6, v -231.85..-229.9 | 35.0 -> 37.74 |
| `M_RotundaFront` | one-storey-lower flat strip u 409.5..430, v -235.3..-233.8: the straight north side of the court (main entrance), roof 26.4 | 12.8 -> 26.44 |
| `M_Colonnade` | entablature ring of the colonnade, angles -176..-4 deg about the court centre, R 10.25..13.55 (raw-point rim fit), roof 27.45. The lidar shows a 26.3 cornice lip on both edges and 27.4 across the middle (balustrade / roof) | 25.0 -> 27.45 |
| `M_Colonnade_Col00..10` | placeholder octagonal shafts r 0.55 at R 11.9, every 15 deg (-165..-15). **The count and spacing are a guess**: count the real columns and replace them | ground -> 25.05 |
| `M_WestDrum` | round bay, circle (392.9, -229.3) r 5.6, flat roof 26.65 (rim u 387.26 at v -229) | 10.6 -> 26.65 |
| `M_EastBow` | circular segment east of the east wing (circle (438.35, -229.15) r 9.55, u ≥ 444), v -236.7..-221.6, roof 27.4 (25.7 on its inner metre) | 7.0 -> 27.4 |
| `M_Studio_S`, `M_Studio_N` | studio wing main roof: flat 34.75 (the troughs between skylight rows), sloping 0.3 to eaves 34.15 at u 397.0 / 410.35 (S) / 417.25 (N), the south end v -211.4 and the north eave v -166.95 | 3.8 / 7.8 -> 34.79 |
| `M_Saw{S0..S4,N0..N3}` | sawtooth skylight rows, ridges along u. Peaks at v -208.95, -204.13, -199.33, -194.52, -189.70 (south part, plateau u 400.8..406.6) and -184.92, -180.14, -175.37, -170.52 (north part, plateau u 400.8..411.9). Profile, w = v - peak: steep face on the **south** side (slope 2.1, from 34.5 at w -1.5 to 36.92 at w -0.35); 0.7 m plateau 36.92; drop to 36.1 at w +0.5; slope 0.59 down to the next trough at w +3.3. The u ends fall at 1.3/m (west, and east of the S part) and 0.6/m (east of the N part) | 34.35 -> 36.72 |
| `M_Saw*_Cap` | the 0.7 m plateau of each row (glazed ridge / lantern cap) | 35.6 -> 36.96 |
| `M_SawFin0/1`, `M_SawBand0/1`, `M_SawFill0/1` | in the gaps after the -184.92 and -180.14 rows: a 0.5 m fin at 37.55 / 37.45 (v -182.25 / -177.5), a 36.8 band just north of it, and roof 35.25 instead of a 34.5 trough. Probably a parapet or gable wall plus a gutter walk; check in imagery | 34.35 -> 37.59 |
| `M_Studio_WestStrip` | 1.5 m strip along the studio wing's west face, u 395.75..397.2, roof 31.4. Probably the glazed top-floor studio band seen in the obliques, set below the eave | 9.5 -> 31.44 |
| `M_Studio_NWCorner` | u 393.6..397.2, v -172.7..-166.75, roof 32.2 | 11.6 -> 32.24 |
| `M_Studio_NorthStrip` | north end strip v -167.15..-164.2, roof 31.9. The obliques show a glazed attic band here | 11.6 -> 31.94 |
| `M_Studio_NorthGable` | raised centre piece of the north end, u 404.2..409.6, roof 35.6 | 30.5 -> 35.64 |
| `M_Studio_NorthPorch` | projection north of it, u 404.6..409.4 to v -162.3, roof 32.2 | 14.8 -> 32.24 |
| `M_Studio_EastEntry` | one-storey roof at the studio wing's east jog, u 410.15..417.25, v -190.4..-188.4, 12.4 | 7.7 -> 12.44 |
| `M_Studio_EastAreaway` | 1.3 m wide low wall / canopy along the studio wing's east face, u 412.0..413.3, v -210.6..-197.0, 9.45 (hard surface; point spread < 0.2 m) | 3.8 -> 9.49 |
| `M_Link` | roof valley between the studio wing's south end and the west wing's north hip, v -213.9..-211.2, 32.0 | 6.9 -> 32.04 |
| `M_Link_Chimney` | stack u 402.6..405.2, v -214.3..-211.6 | 31.0 -> 36.84 |

The massing is closed and opaque except at the colonnade. There the entablature ring floats on its columns, so the
shadow proxy and the collider already have an open colonnade.

## Elevations, materials, openings (imagery survey + lidar, to be detailed by the facade pass)

- **Walls**: buff brick (`MAT_BuffBrick`) with cast-stone / terracotta trim (`MAT_Limestone`): string courses, window
  surrounds and a heavy cornice under the hip eaves. The hip roofs are light grey (standing-seam metal or pale
  tile) as `MAT_MetalRoof`; confirm the material.
- **South front (rotunda court)**:
  - The wings end in plain brick end walls with tall windows.
  - Between them the court is closed by the colonnade: tall free-standing columns carrying an entablature with a
    frieze (the well-known inscription; put the real wording in a `SIGN_*` with `text` if it is legible) and a
    balustrade.
  - Behind the colonnade, the straight north side of the court (`M_RotundaFront`) has three large round-arched
    openings. The middle one is the main entrance.
  - Above it, the central bar's south slope has **three dormers**: lidar bumps at u 414.75, 419.75 and 424.5, to 32.7
    on the 32.4 eave. They were left out of the massing.
  - The pavilions `M_TowerW/E` frame the court and have small windows.
- **West (tennis-court side)**: the west wing face (4-5 storeys above DEM 13-15) and the round drum `M_WestDrum`. The
  studio wing's west face has a lower top band (`M_Studio_WestStrip`). Big studio windows are likely.
- **East (Donner Ditch / service side)**: 6 storeys under the east wing (DEM 7-10) and up to 7 under the studio
  wing (DEM 5). There is a bow `M_EastBow`, a low entry `M_Studio_EastEntry` and the areaway `M_Studio_EastAreaway`.
  The NE oblique shows a regular grid of tall windows, with a glazed top floor on the studio wing.
- **Studio wing roof**: the sawtooth rows read in the obliques as a run of small hipped glass-and-metal skylight
  roofs. Glaze the steep south faces and the caps with a `*Glass*` or `*Vault*` material so night lighting picks
  them up.
- **Floor heights (estimated)**: about 4.2-4.5 m.
  - South block west side: DEM ~14, eave 32.2, so 4 storeys plus basement.
  - Studio wing east side: DEM 5, eave 34.15, so 6 storeys plus the glazed attic.
  - Confirm from Street View window rows.

## Lidar fit (`hero/verify.json`)

| metric | value | target | status |
|---|---|---|---|
| `roof_residual_median_abs` | 0.117 | ≤ 0.15 | met |
| `roof_residual_p95_abs` | 0.526 | ≤ 1.0 | met |
| `cells_model_only_beyond_1m` | 0 | 0 | met |
| `iou_lidar_tolerant` | 0.812 | ≥ 0.97 target, 0.95 gate | **fails the gate** |

The `iou_lidar_tolerant` miss comes from the 619 lidar-only cells, all outside the OSM outline (0 inside):
- **478 are trees**: point spread over 1.2 m in the cell, mostly the mature trees hard against the west face, the
  NW corner and east of the studio wing.
- **46 are a smooth surface north of the studio wing** (u 389..412, v -163..-141, z 26-32, sloping down north and
  west). The facade pass read it as a raised tennis-court deck; the review (Street View, Nov 2017) puts the
  tennis courts west of the studio wing at grade and a tree-lined plaza here, so this is tree canopy. It is not
  part of MMCH and is not modelled.
- **83 are low hard objects under 22 m**: walls, steps, cars on Tech St, and the low terrace west of the drum
  (z 15.5).
- **12 are other**, mostly a dense tree crown east of the studio wing (u 418-424, v -186..-170).

Without the tree cells the tolerant IoU is about 0.950. Without the tree and deck cells it is about 0.966.
**Export should waive the IoU gate** with
`--accept-iou "trees against the west/north/east faces and the tree canopy over the plaza north of the studio wing (not MMCH); 0 model-only cells, residual median 0.12 m"`.

Analysis scripts are in `src/`:
- `lidar_map.py`: banded height PNG with the OSM outline;
- `section.py`, `table.py`, `edges.py`: profiles, p95 grids, edge fits;
- `planefit.py`, `runs.py`;
- `ringfit.py`, `rays.py`: the colonnade circle fit.
`_pts.npy` is a point cache rebuilt from `ref.json`. It is not git-ignored, so leave it out of the commit.

## Uncertainties

- Colonnade column count, diameter and spacing, and whether the court floor is raised on a podium. Only the
  entablature ring is lidar-fixed.
- The north part of the studio-wing roof (fins and bands) and the exact sawtooth glazing orientation. The steep faces
  point SSW in the lidar, which is odd for north-light studios; check it in imagery.
- What exactly the 31.4 west strip and the 31.9 north strip of the studio wing are: a glazed attic or a setback
  terrace.
- `M_Studio_EastAreaway` / `M_Studio_EastEntry`: they are hard surfaces in the lidar, but what they are has not been
  confirmed.
- Dates and attribution (see top).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/margaret_morrison.blend --python blender/reference/margaret_morrison/src/facades.py`.
The script re-runs `massing.py` in-process (no save), edits the massing, builds the child collections
`MARGARET_MORRISON_FACADE_{SOUTH,NORTH,EAST,WEST}`, `_ROOFS`, `_EAVE_DETAIL`, `_RAIL_DETAIL`, `_IW_DETAIL` and saves.
The skin / window / eave helpers are the Hornbostel kit from `porter_hall/src/facades.py` (copied), with a banding
option added to `skin()`.

Imagery (viewed only, nothing saved): a court photosphere from Nov 2017 (looking N at the entrance, S through the arcade,
and E along the ring); Street View from Tech St (Nov 2024, frontal and SE oblique); Margaret Morrison St east side (Nov 2020);
the tennis-court side west of the drum (Nov 2017); NE of the studio wing (Nov 2017); and a Google satellite top-down.

What the imagery showed, and how it changes the massing reading:
- **The "colonnade" is an arcade.** It is three round arches (the axial one plus one each side) between banded piers,
  each pier fronted by a pair of columns, with banded abutments where the ring runs into the wings, all under an
  entablature, cornice and balustrade. Bays, in degrees about the court centre: abutment -152..-137.5, arch ..-115.5,
  pier ..-101, arch ..-79, pier ..-64.5, arch ..-42.5, abutment ..-28.
  - Piers and spandrels are now massing (`M_Arcade`, R 10.25..12.75, court floor 16.3 up to 24.2). The ring
    `M_Colonnade` now starts at 24.2, so the top stays on the lidar (27.45). The 11 placeholder shafts are deleted.
  - Columns stand at R 13.08 (r 0.42, plinth, capital), 10 in all, and collide.
  - Arch crowns are 23.7 (inner) to 24.1 (outer) and spring at 21.7. The splay follows the ring.
- **Court walls are banded**: cream terra-cotta 0.55 m alternating with buff brick 0.25 m. This applies to the arcade,
  the entrance front and the short side walls.
  - The entrance front (`M_RotundaFront` S face) has an arched main door 2.8 m wide (crown 22.7) under an archivolt.
    Paired pilasters flank it. Each side bay has a tripartite window with a pediment cornice and a lunette above.
  - A raised terrace (1.0 m, 6 steps, iron railings) runs along the front.
  - In the photosphere the front reads as gently concave. The lidar puts it about 1 m deeper on the axis than at
    the ends; it is modelled straight.
- **Inscription**: `SIGN_1..5` on the court-side frieze, reading clockwise from the north wall: "TO MAKE AND INSPIRE
  THE HOME", "TO LESSEN SUFFERING AND INCREASE HAPPINESS", "TO AID MANKIND IN ITS UPWARD STRUGGLE", "TO ENNOBLE AND
  ADORN LIFE'S WORK HOWEVER HUMBLE", "THESE ARE WOMAN'S HIGH PREROGATIVES". Street View shows the "...WOMAN'S HIGH
  PREROGATIVES" fragment over the entrance with "TO MAKE AND INSPIRE THE HOME" next to it. The rest of the wording
  and its placement around the ring are from the published text, so **check them** in a frontal photo.
- **West drum** is a tempietto: a solid cream base (r 5.6) up to 17.4 with an arched door, then an open loggia of
  8 columns around a brick core (r 3.9) with windows, under an entablature disc (r 5.6, roof 26.65 as in the lidar).
  The massing is now `M_WestDrum` (base), `M_WestDrum_Core` and `M_WestDrum_Top`.
- **East bow**: three storeys of tripartite windows (L1-L3, plus L0 where the grade allows) at -30/0/+30 deg, with
  courses and a cornice under the 27.4 balustrade.
- **The studio wing's "low hip + sawtooth rows" is the Robert L. Preger Intelligent Workplace**, the steel-and-glass
  rooftop pavilion (Street View from the NE). The masonry stops at the cornice (31.4-31.9). Above it, glazed walls
  `F_IW_*` (`MAT_SkylightGlass`, silver mullions every ~1.6 m) run up to the 34.1 eave, and the steep faces of the
  `M_Saw*` rows are glazed (`MAT_SkylightGlass`). The SSW-facing clerestories are therefore the IW's, not 1907 studio
  skylights. The north-end porch has the door at grade (17.0).
- **Walls**: buff Hornbostel brick (`MAT_BuffBrick`, as Baker), cream terra-cotta trim (`MAT_TerraCotta`), deep
  bracketed eaves with green copper fascia (`MAT_CopperPatina`), grey standing-seam hips (`MAT_MetalRoof`), and
  dark green sash (`MAT_WindowFrameGreen`).
- **Levels** (FFL, scaled from Street View with the eave and grade as rulers): 9.0 / 13.1 / 17.4 (court entrance) /
  21.7 / 26.0, attic windows 30.05-30.85 in the frieze between ornamental panels. Window rows are `ROWS` in
  facades.py. Rows whose sill would sit within 0.72 m of grade are raised or dropped (`sill_groups`).
- **Bays**: wing south ends have 4 windows (one by the arcade, a pair, one at the outer corner). Wing outer faces
  have a pair plus a single either side of the drum/bow. The bar's north face has 6. The studio wing west face has
  8 structural bays of 4.86 m (the IW roof-row pitch) with paired windows and an arched lowest row; its east face has
  5 + 5 bays. The north end has 5 tall two-storey bays plus a top row.
- **Pavilions**: a small window pair, a belvedere band of 3 small windows and a deep green eave at 35.8.

Massing edits: skinned faces are inset by D = 0.35, and moved eave vertices go back onto their lidar roof plane, so
the roof residual does not drift.

Verify after facades: `iou_lidar_tolerant` 0.8315 (massing 0.8117), `roof_residual_median_abs` 0.117,
`roof_residual_p95_abs` 0.528, `roof_bias_median` -0.107, `cells_model_only_beyond_1m` 0, `model_max_z` 37.74.
The IoU gate still needs the waiver above.
Stats: 45,986 triangles, 11 materials, SHADOW 1,462 / 3,000, COLLIDER 15,433 / 16,000 (close to the cap).

Not done / open:
- The three dormers on the bar's south slope (lidar bumps, 32.7) are not modelled.
- Rooftop mechanical is not modelled.
- The IW's base walkway and rails are not modelled.
- The colonnade-side abutment doors are not modelled.
- Balusters are not modelled: the balustrade is the solid lidar ring with a cap and cornice.
- The monument sign on Margaret Morrison St is illegible in Street View and is not modelled.
- The IW north gable (`M_Studio_NorthGable`, 35.6) is left as massing.
- Dates and attribution at the top of this file are still unverified.
