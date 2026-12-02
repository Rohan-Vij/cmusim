# Posner Hall (`posner_hall`, OSM way/27591241): massing notes for the facade pass

## Building

- Posner Hall, Tepper School of Business (undergraduate programme, Carnegie Bosch Institute), 4980 Margaret
  Morrison St / Tech St. Completed **1993** as the GSIA addition, about 60,000 sq ft. It roughly doubled the 1953
  GSIA building to the south, which is now **Hall of the Arts** (renovated for CFA in 2021) and abuts the south face.
  Architect: Kallmann McKinnell & Wood (project page on kmwarch.com).
- Design intent (KMW page): **buff brick, painted metal windows and a trellised metal cornice**, scaled to
  Hornbostel's campus buildings. The main facade faces Hornbostel's gymnasium across **Tech St** (east). A
  **semicircular forecourt at the bottom of the sloping site, marked by an iconic column**, leads into the student
  areas (north end). Inside, a long central hall and a linear grand stair run to the old building's lobby. A
  triple-height, clerestory-lit atrium (the gabled roof skylight) is surrounded by offices. The flat roof was
  designed for a future 4th floor.
- **4th floor added in 2000** (Design Alliance Architects, 22,400 sq ft, "glass bridge / meeting area", tiered
  classroom, executive lounge). In the lidar and the obliques this is the storey above the 1993 metal cornice
  (33.35-33.97). Its walls are flush with the brick below, and the old cornice stays as a 1.5 m ledge around three sides.
- Setting: Kraus Campo (the CFA sculpture garden with red serpentine paths) is on the west side, and its grade is
  ~24.5. Tech St with street parking and a row of street trees is on the east, grade 19-21. On the north is the
  forecourt toward Margaret Morrison / the Posner Center (earth-sheltered, terraced planters NW of the corner), grade
  19.2-19.9. Hall of the Arts adjoins the south face (its roofs are at 33.4 and 31.4, directly against our wall).
  The gym / Highmark Center construction is across Tech St.

## Frame

Grid frame G, TH = -15.8 deg (bounding-box minimum of the lidar roof returns):
`x = u cos TH - v sin TH, y = u sin TH + v cos TH`, `u = x cos TH + y sin TH, v = -x sin TH + y cos TH`.
u runs ESE across the building (Kraus Campo -> Tech St), v runs NNE along the long axis (Hall of the Arts -> north
forecourt). Z = NAVD88 - 272. Footings go to 18.08 (lowest grade - 1 m).

The plan is **not rectangular**. The west and south walls are on the grid. The north wall is 0.8 deg off. The east (Tech St)
wall splays 2.84 deg: `u_E(v) = 398.44 + 0.04956 (v + 355)`, so the building is 29.9 m wide at the north end and
25.2 m at the south end. The west wall jogs 0.9 m inward south of v -343.6, where Hall of the Arts' west wing meets it.
The OSM outline is roughly right but slants differently on the north edge (iou_osm 0.865).

World corners (wall line at roof level): NW (280.71, -374.59), NE (309.57, -382.34), SE (285.33, -454.20),
SW (261.06, -447.33). West jog at (264.49, -431.93) -> (265.35, -432.18).

## Massing objects (POSNER_HALL_MASSING, src/massing.py), all lidar-fitted

| Object | Plan (G frame) | z | Notes |
|---|---|---|---|
| M_BodyN | u 372.1..u_E, v -312.0..north wall (-284.0 W / -283.6 E), minus the entrance recess | 18.08 -> 37.59 | north roof band |
| M_BodyM | u 372.1..u_E, v -331.0..-312.0 | -> 38.21 | middle roof band, 0.6 m higher (prof rows -312.5..-330.5) |
| M_BodyS | u 372.1 (373.0 south of v -343.6)..u_E, v -359.35..-331.0 | -> 37.68 | south roof band |
| entrance recess | u 383.6..391.4, v north wall..-286.9, below 33.35 | | low wall returns at v -287..-286.75, none at -284 between u 383-392 |
| M_NorthBay | u 383.6..391.4, v -287.2..north wall | 33.35 -> 38.57 | centre bay above the recess, no cornice ledge across it |
| M_CorniceW / NW / NE / E | 1.5 m out from the walls (W outer 370.6; N outer -282.5; E outer u_E + 1.5) | 33.35 -> 33.97 | 1993 trellised metal cornice; W stops at v -343.6, E stops at v -357.0; none on the south |
| M_RoofStrip | u 383.6..391.4, v -312.0..-287.2 | -> 38.21 | raised centre strip along the long hall |
| M_Skylight | u 383.6..391.1, v -317.8..-300.0 | eaves 38.75, ridge 40.0 at u 387.35 | gabled atrium skylight (glazed, pitch 0.337 = 18.6 deg) |
| M_RoofBox | u 383.9..390.2, v -331.2..-317.9 | -> 40.47 | flat-topped roof box south of the skylight (2000 addition / clerestory) |
| M_MechDeck + M_MechScreenN/S/W/E | u 380.6..392.7, v -347.9..-334.2 | deck 39.5, screen top 42.95 | louvred screen ring, 0.4 m thick in the massing |
| M_MechUnit | u 383.0..390.0, v -346.5..-335.5 | -> 43.8 | air handler |
| M_Fan1 / M_Fan2 | centres (386.7, -337.3) / (386.7, -343.4), r 1.6 | -> 45.3 | two round fan stacks (obliques) |
| M_SouthBox | u 378.0..384.8, v -359.35..-356.8 | -> 40.5 | stair / elevator overrun at the south wall |
| M_Duct1 / M_Duct2 | u 383.5..385.5, v -356.5..-348.0 / u 385.5..387.6, v -353.8..-349.3 | -> 38.8 / 38.6 | low duct casings |

Key world points: entrance recess centre (295.15, -380.13); north bay W/E edges (291.82, -377.57) / (299.35, -379.59);
skylight ridge N/S ends (291.03, -394.13) / (286.18, -411.26); mechanical yard centre (279.18, -433.44);
south overrun centre (269.49, -448.42).

## Elevations (for the facade pass)

Sources: Google Maps 3D obliques from 8 headings plus top-down, and Street View on Tech St (June 2013).
Reference only, nothing saved.

- **Materials**: buff / cream brick body. Street View shows bands of slightly lighter and darker buff courses and a
  darker rusticated brick base course of ~0.8 m at grade. Cast-stone sills and a cast-stone string course sit at
  the 2nd-floor line. Windows are tall punched openings with deep reveals, grey-painted metal frames and a vertical
  mullion. The cornice ledge and the 4th-floor trim are light grey metal (`MAT_MetalPanel`), which reads near-white
  in the obliques.
- **Floors** (estimate, not measured: confirm by counting in Street View). The 1993 building has 3 storeys up to the
  cornice at 33.35-33.97, about 4.0 m each: ~21.4 (Tech St entry level), ~25.4, ~29.4. The north and east grade at
  19-20 exposes a taller base, so there may be a partial lower level. The west (Kraus Campo, 24.5) shows 3 storeys.
  The 4th floor (2000) runs 34.0 -> 37.6 roof (3.6 m).
- **East (Tech St)**: the long main elevation, ~76 m. Regular punched-window bays: ~15-16 windows per floor in
  the Street View frame (pitch ~2.9-3.0 m; measure it). The 4th floor has a continuous row of closely spaced
  windows between slender piers, directly under a thin roof edge. A row of street trees stands in front, and green
  dumpsters plus a low enclosure sit at the SE corner (lidar 2.5-3.5 m high at u 402-405, v -353..-345).
- **West (Kraus Campo)**: the same brick and window system as the east. The obliques show 3 floors of punched
  windows above the garden plus the 4th-floor window band and the cornice ledge. Hall of the Arts' lower wing
  (with a blue-painted wall) abuts the south part of this face (v < -343.6).
- **North (forecourt)**: symmetric. Two brick end blocks (u 372.1..383.6 and 391.4..u_E) carry the cornice ledge.
  The centre bay (u 383.6..391.4) is recessed 2.9 m below 33.35 as a tall glazed entrance. A **tall slender
  free-standing column** (the "iconic column") stands in front of it in the semicircular forecourt. Steps and
  forecourt paving are for the landscape pass. Above the recess, the bay (33.35-38.57) is glazed curtain wall
  under a flat roof edge (2000 "glass bridge"?). The column is not resolved in the lidar, so place it from imagery,
  on the centre line ~4-8 m north of the recess.
- **South**: mostly hidden by Hall of the Arts (roof 33.4 / 31.4 against the wall). The 4th floor shows above it
  with the same window band. The SE corner has a small entrance / notch at grade in the OSM outline (285.3, -450.0)
  -> (284.4, -453.2), with a low wall or canopy at v -361.5..-362 in the lidar.
- **Roof**: grey membrane. The centre strip carries the gabled glass skylight (green-tinted glazing, metal ribs,
  `MAT_SkylightGlass` or a `*Atrium*` glass name so it lights at night), then the light-grey roof box, then the
  louvred grey mechanical screen with two round fan housings visible inside, then the small white overrun box at
  the south wall. There is no parapet in the lidar: the roof is flat to the wall line (edge returns 37.6-37.8). A
  ~0.2 m metal coping is enough.

Materials used so far: `MAT_BuffBrick` (walls), `MAT_RoofMembrane` (roofs), `MAT_MetalPanel` (cornice, screens,
overruns, ducts), `MAT_SkylightGlass` (skylight). Window glazing must use a `*Glass*` name (`MAT_Glass`).

## Lidar fit (hero.py verify, hero/verify.json)

- roof_residual_median_abs **0.04**, p95 **0.28**, bias -0.04, cells_model_only_beyond_1m **0**: roof targets met.
- iou_lidar_tolerant **0.882** (gate 0.95, target 0.97), with 340 lidar-only cells. `src/classify_cells.py`
  classifies all of them against the raw points and the neighbour outlines in ref.json:
  - 178 are **Hall of the Arts** (inside its OSM outline): its roofs adjoin the south and SW faces inside the 6 m buffer.
  - 103 are **tree crowns** (raw returns penetrate), and ~25 more are compact street-tree crowns along Tech St
    (u 403-405.4, v -331..-300, 3-12 m above grade, sparse returns) that the spread test calls "solid".
  - 19 are the **dumpster enclosure / vehicles** at the SE corner on Tech St (2.5-3.6 m above grade).
  - 6 are the **Posner Center terrace walls / planters** off the NW corner (2.6-4.0 m above grade, u 366-369).
  - 8 are **low structures south of the SE corner** (Hall of the Arts east entry / canopy, v -361..-364).
  - 7 are cells with no returns.
  With neighbour, tree and no-return cells removed the tolerant IoU is **0.980**. No unexplained building
  structure remains. The export pass will need
  `--accept-iou "lidar-only cells are Hall of the Arts (abuts S/SW faces, 178 cells), Tech St street-tree crowns, SE dumpster enclosure and Posner Center terrace walls; neighbour+tree-masked tolerant IoU 0.980 (src/classify_cells.py)"`.
- Stats: 22 massing objects, **324 triangles** (shadow proxy 324, collider 324).

## Uncertainties

- Floor levels and window module (estimates above), and whether a lower level is exposed on the north / east.
- Entrance recess depth (2.9 m from the sparse wall returns) and whether it is full width of the bay; the iconic
  column's position and height.
- The north bay's top floor: curtain wall vs. brick. The obliques show glazing.
- Screen ring thickness: lidar returns spread 1-1.5 m, modelled 0.4 m. Fan housing diameter (~3.2 m) from returns.
- Cornice: modelled as a solid 0.6 m slab. The real one is a trellis (open metal grid), so the facade pass may
  open it up (keep its plan and top).

## Sources

- KMW Architecture, "Carnegie Mellon University Graduate School of Industrial Administration Posner Hall":
  https://www.kmwarch.com/carnegie-mellon-university-graduate-school-of-industrial-administration-posner-hall
  (1993, 60,000 sf, three storeys, buff brick, painted metal windows, trellised metal cornice, iconic column)
- SchoolDesigns, "Carnegie Mellon University, Posner Hall": https://schooldesigns.com/Projects/carnegie-mellon-university-posner-hall
  (third-floor addition, Design Alliance Architects, completed August 2000, 22,400 sf)
- CMU campus map entry: https://www.cmu.edu/enrollment/admission/map/posner.html
- Lidar: USGS 3DEP PA_17County_D24 (2024). Google Maps 3D / Street View were viewed as reference only and nothing
  was saved.

Working files: raster_g.png (roof, TH -15.8), raster_low.png, raster_north_low.png, raster_south_low.png,
secg_all.png (sections), massing_se.png, massing_nw.png, massing_lidar_n.png. Older probe images from the first
attempt (raster_all.png, raster_uv.png, sec_*.png, sx_all.png) use other frames. Scripts: src/lidar_probe.py,
src/walls.py, src/classify_cells.py, src/massing.py.

## Facades (pass 2, `src/facades.py`)

`src/facades.py` re-runs `massing.py` in-process (no save), then rebuilds `POSNER_HALL_FACADE_{EAST,NORTH,WEST,SOUTH}`,
`POSNER_HALL_ROOFS`, `POSNER_HALL_WINDOW_DETAIL`, `POSNER_HALL_CORNICE_DETAIL` and `POSNER_HALL_ROOF_DETAIL` and saves
the .blend. It is re-runnable. Every wall is a frame walked counter-clockwise (s along the wall, w outward). The brick
bodies' walls (all ten wall lines, including the recess returns and the west jog) are pushed in by D = 0.30, so the
outer face of the new skin stays on the lidar wall line and openings get 0.30 m reveals. Corners are offset-line
meets, so the splayed Tech St wall stays exact.

### Imagery survey (render lock held, tab closed)

Street View: Tech St lawn (Jun 2013, G u 409 / v -320), Tech St mid-block (Nov 2024, u 417 / v -303), Tech St at the SE
corner (Nov 2024, u 415 / v -353) and the north forecourt (Nov 2017, u 387 / v -259). Google 3D obliques from the
NE and the W. Nothing was saved. Changes to the massing pass's assumptions:

- **The 4th floor (2000) is not brick.** It is pale grey-white panel cladding (`MAT_WhitePanel`) with a row of wide
  twin-light windows (light frames) on the bays below and a thin projecting roof fascia. The SE corner block on
  Tech St is the exception: it is plain brick all the way to the roof with a light coping and no trellis.
- **The 1993 cornice is a green steel trellis** (`MAT_CorniceGreen`): brackets at every pier carrying a grille deck
  and an outer fascia, 1.5 m out. A dark green frieze band (32.60-33.35) runs over the 3rd-floor heads.
- **North centre bay**: brick piers (1.5 m, faces 1.3 m behind the wall line) with stacked narrow windows flank a
  recessed back wall with a tall arched glazed entrance (2.6 m, crown 26.0) and a small window above. A curved
  green fascia hangs under the glazed 4th-floor "bridge" (curtain wall, 4 lights x 2, dark top band). The **iconic
  column** is a slender white column (r 0.30, plinth and capital) at the mouth of the recess, from the landing to
  the fascia's low point (32.05), at G (387.50, -284.34) = world (295.44, -379.11). It is not 4-8 m out in the
  forecourt as the massing notes guessed.
- The stone plaque on the north front is on the **east** end block by the NE corner. It is `SIGN_1`, with a note
  text because the wording is not legible.

### Levels and the window system

| Item | z / size | Source |
|---|---|---|
| ground floor | 19.8 | north landing (DEM 19.6 at the wall, stair up from the street at 16.9) |
| water table (cast stone) | 20.25-20.45; ground-floor sills sit on it | Street View 2013 |
| ground-floor windows (E) | 1.30 wide, sill max(20.45, grade + 0.5), head 23.60, 2 lights + transom | Street View 2013 / 2024 |
| string course (cast stone) | 24.45-24.85 | Street View |
| 2nd floor windows | 1.75 wide, 25.05-28.45 (west 25.30, over Kraus Campo grade 24-25), spandrel 0.62 | Street View; north view scaled from the landing |
| 3rd floor windows | 1.75 wide, 29.40-32.35, spandrel 0.55 | same |
| window detail | cast-stone surround 0.20 wide, 0.05 proud, projecting sill; grey frame (`MAT_MullionSilver`), centre mullion, transom; grey spandrel panel | Street View 2024 |
| frieze / trellis | 32.60-33.35 / deck 33.80-33.97, fascia 33.58-34.00 | Street View; deck top = lidar ledge |
| 4th floor windows | 2.55 wide, 34.75-36.65, twin lights | Street View 2024, obliques |
| roof fascia | 0.45 proud, roof - 0.35 .. roof + 0.05 on every band | Street View 2024 |

Bays: east 24 at 3.062 m (SE corner block 2.35 m excluded), west north part 20 at 2.98 m, west south part 5 and
south 8 (4th floor only, since Hall of the Arts abuts below 33.4). North end blocks have 2 stacks each at the block
centre +-1.6 m. On the west, ground-floor windows exist only where the grade falls toward the forecourt (1 bay).

### Roofs

Skylight: 16 rafters per slope plus eave rails and a ridge cap (`MAT_MullionSilver`). Roof box: clerestory window
band (4 lights on each long side) and a white coping. Mechanical screen: 10 rows of louvres all round, plus a dark
grille on each fan. Light roof boxes (roof box, south overrun, centre strip, bay sides) are `MAT_WhitePanel`.

### Materials (9)

`MAT_BuffBrick` (0.79, 0.71, 0.58), `MAT_CastStone`, `MAT_Glass`, `MAT_MullionSilver` (frames, spandrels, ribs),
`MAT_WhitePanel` (4th floor, boxes, fascias), `MAT_CorniceGreen` (trellis, frieze, bay fascia, SE service door),
`MAT_MetalPanel` (screen, AHU, fans, ducts), `MAT_RoofMembrane`, `MAT_SkylightGlass`. The pack regroups to ≤ 8 meshes.

### Checks

- `hero.mjs stats`: 21,642 triangles; shadow proxy 324 (massing); collider 14,687 (≤ 16k); glass naming ok; 1 sign.
- `hero.mjs verify`: iou_lidar_tolerant **0.8887** (massing 0.882, so no regression; the IoU waiver from the massing
  pass still applies), roof median 0.04, p95 0.28, model-only cells 0, lidar-only cells 321 (was 340).
- Resumed check (2026-12-02): `hero.mjs stats` and `verify` re-run on the saved .blend give the same numbers. Nothing was rebuilt.
- Renders (EEVEE, eye 1.6 m above the DEM, at the Street View spots): `fac_north.png`, `fac_mid.png`, `fac_se.png`,
  `fac_lawn.png`, `fac_west.png`, `fac_entrance.png`, `fac_aerial_ne.png`.

### Uncertainties

- Floor levels are scaled from Street View, not measured. The window module (1.75 m) and the 3.05 m pitch come from
  bay counts in the obliques. The real east ground floor has some blank stretches (2013 pano) that are not modelled:
  every bay has a window.
- The ground-floor window width varies along Tech St (narrow ~1.0 m in the 2013 lawn pano, ~1.5 m in 2024
  mid-block). It is modelled as 1.30 m throughout.
- The south face above Hall of the Arts was not seen. Its 4th-floor window row is assumed to match the other faces.
- The trellis grille is a solid thin deck (keeps the lidar plan and top). Its real mesh panels slope up slightly
  at the outer edge.
- The plaque wording is unknown, so `SIGN_1` carries a note text.
