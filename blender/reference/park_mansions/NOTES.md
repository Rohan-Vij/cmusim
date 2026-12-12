# Park Mansions (`park_mansions`, OSM way/544174646)

Notes from the massing pass, for the facade pass. Script: `src/massing.py`. It is re-runnable, rebuilds
`PARK_MANSIONS_MASSING`, runs the lidar check and saves the file. Analysis helpers in `src/`:

- `common_frame.py`: the building grid.
- `grid.py`: coded max-z grid.
- `hgrid.py`: coded height-above-DEM grid.
- `fit.py edge`: per-slice edge extremes.
- `zstat.py`: z percentiles in a box.
- `iou_cells.py`: run in Blender. It maps verify's lidar-only cells and sorts them into rough (tree) / flat / no-points.

`_pts.npy` is the ref.json point cloud. Not CMU: the manifest needs `cmu: false`.

## Identity (confirmed)

- OSM tags: name Park Mansions, 5023 Frew Street, 15213, `building:levels` 10, `building:year_built` 1926.
  Real-estate listings give 1927; 1926-27 is the likely construction window.
- The lane notes said "Squirrel Hill side near Forbes/Wightman". That is wrong. The building stands on
  **Frew St at Tech St / Schenley Dr**, on the W edge of CMU, between the Highmark Center for Health, Wellness &
  Performance (W/NW neighbour, low roofs) and Schenley Park. Google Maps labels it "Park Mansions" and the outline matches.
  Street View captions the S front "5299 Frew St". Geo: centre (world) x 384.4, y -495.0 = 40.44055, -79.94097.
- Use: a 10-storey luxury co-op / condominium block, 108 units, 24-hour doorman (apartments.com).
- Architect: unconfirmed. One lead is fatherpitt.com, which suggests John M. Donn of Washington DC, from a 1926 Iron City Sand
  & Gravel advertisement. Not verified. Leave it out of the manifest note unless the facade pass confirms it.
- Sources: https://www.apartments.com/building/park-mansions-pittsburgh-pa/1w1krg6/ ,
  https://fatherpitt.com/page/145 (architect lead), USGS 3DEP 2024 lidar (ref.json).

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Building grid G is rotated **-19.2 deg** (clockwise) from world. OSM edges measure -19.0 to -19.3 deg and the lidar faces agree:
  `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos` (cos = 0.94438, sin = -0.32887).
  +u points to bearing 109.2 (ESE, the Frew St / driveway side). +v points to bearing 19.2 (NNE, toward Tech St and the
  Highmark Center's N end). All coordinates below are G (u, v) unless marked world.
- Faces: **S face** (low v, bearing 199) looks onto Frew St and Schenley Park. It is the formal front, with a lawn and
  shrub bed. **E face** (high u, bearing 109) runs along a private driveway / parking lane off Frew St. **W face**
  (low u) faces a tree belt and the Highmark Center, 6 m away at u 507.9. **N face** (high v) faces Tech St and the service side.

## Massing (what `src/massing.py` builds)

Tower outline (roof edge, CCW, 28 vertices; `OUTLINE` in the script). The plan is a 51 x 22 m slab with four corner
pavilions, a light court on the E and a stepped recess on the W:

- **Corner pavilions** project 1.3 m from the S/N end faces and ~1 m from the E face. They are flush with the W face. Each is ~5.2 m wide
  (u) and ~10.8 m long (v):
  - SW: u 514.70..519.85, v -367.40..-356.60
  - SE: u 532.10..537.38, v -367.30..-356.60
  - NW: u 514.28..519.40, v -325.6..-314.85
  - NE: u 531.70..536.90, v -325.60..-314.72
- S face middle (between the pavilions) at v -366.02, u 519.85..532.10 (12.25 m). N face middle at v -315.98.
- E face: S block u 536.30 (v -356.60..-352.10). **Light court** face u 533.03 (v -352.10..-330.10, 22 m long,
  3.3 m deep). N block u 536.00 (v -330.10..-325.60).
- W face: u 514.70 (S part, v -367.40..-352.15), u 516.80 (-352.15..-346.30), **centre recess** u 519.65
  (-346.30..-336.10), u 516.75 (-336.10..-330.20), u 514.28 (N part, -330.20..-314.85). The 0.4 m difference
  between the N and S parts of the W face is in the lidar and was kept.
- Roof membrane 66.47 (p50 66.42-66.54 everywhere). Parapet ring 0.40 m wide, top **67.40**.
- Pavilion tops:
  - Each end face (S or N) carries a raised band ~1.6 m deep, top **68.10**.
  - Each long side carries a raised pier ~1.4 x 3 m at the pavilion's inner end, top **68.20**.
  - Google 3D shows these as stone-trimmed attic blocks with **verdigris copper caps** at the pavilion corners. Objects
    `M_Pav{SW,SE,NW,NE}_{End,Pier}` are Limestone walls with a CopperRoof top. The facade pass should replace them with the
    real parapet outline: corner piers with copper caps, and a lower balustrade or panel between them.
- **Penthouse spine** on the roof centre line, dark brick in Google 3D:
  - `M_PenthouseS` u 523.20..528.35, v -357.35..-353.50, top 70.95
  - `M_CorridorS` u 523.15..526.45, v -353.50..-343.90, top 70.75
  - `M_PenthouseC` u 526.35..529.90, v -344.00..-338.55, top 71.25. This is the elevator / stair head. `M_VentC` reaches 72.40.
  - `M_CorridorN` u 523.00..526.35, v -338.55..-329.20, top 70.80
  - `M_PenthouseN` u 522.95..528.05, v -329.20..-324.70, top 70.95
  - Chimneys: `M_ChimneyN` (u 524.7..526.5, v -321.45..-319.45, top 69.8) and `M_ChimneyS` (u 525.05..526.45,
    v -362.55..-360.40, top 69.4).
  - In Google 3D the spine has small windows along its sides. Its coping is lighter, about 0.15 m above the roof deck.
- **E entrance pavilion** `M_EntrancePavilionE`: u 533.03..535.40, v -345.40..-336.60, top 44.55, parapet ring to 45.15.
  It sits in the E light court. Limestone, ~9 m above the driveway grade (35.2-35.4), so two storeys.
- **E terrace** `M_TerraceE`: u 535.40..537.45, v -346.0..-338.1, top 38.45, a flat slab ~3 m above the DEM in front of the
  pavilion. It is probably the entrance canopy / porch roof over the E door; the facade pass should check this.
- **W terrace** `M_TerraceW`: u 514.28..516.75, v -343.2..-330.2, top 35.35, ~3.5 m above W grade (31.8). Google 3D shows a
  light balustraded porch here.
- **W vestibule** `M_VestibuleW`: u 516.75..519.65, v -339.1..-336.1, top 41.17 (~9 m). This is a stone bay in the W recess.
- The tower base is at z 29.92 (lowest DEM under the outline, 30.92, minus 1 m).

## Grade (DEM, 2 m outside each face)

- S face: 34.7 (W end) to 37.0 (E end).
- E face: 37.1 (S end) falling to 33.8 (N end). The court and driveway are at 35.2-35.4.
- N face: 31.1 (W end) to 33.1 (E end).
- W face: 33.9 (S end) falling to 31.0 (N half).
- Net effect: the building steps down ~6 m from the SE corner to the NW corner. An exposed basement / garage storey shows
  on the N and W faces. The 180-deg Google 3D oblique shows a garage door / service entrance in the N face, with a sloped
  driveway down to it along the W side.

## Elevations (Google 3D obliques, 8 headings + top-down, Dec 2026; Street View Sep 2022 S front; user photosphere Apr 2024, E driveway)

- **Shaft**: dark red-brown brick, all four faces, from the 3rd floor to the 9th floor.
- **Base**: light limestone / cast stone, two storeys on the S and E faces. On the N and W it also covers the exposed
  basement. The S front ground floor has tall, wide stone-framed windows: two large multi-pane windows, about 1.5 storeys
  high, in the S middle (Street View), and stone-framed groups on the pavilions. The E (driveway) face shows a smooth stone
  base with 6-over-1 type windows, carved diamond / lozenge ornaments at the stone-to-brick transition, and a basement areaway with
  small windows at grade.
- **Top storey (10th) and parapet**: stone trimmed. There is a light band / cornice under the parapet, and stone window
  surrounds on the pavilions. The corner pavilions carry copper-capped corner piers (verdigris green).
- **Windows**: regular punched windows, paired or single per bay. A pavilion end face has 2 windows per floor (a pair
  centred). The S middle has 3 bays. Each long face (W, E) has about 14-16 window bays per floor. Count these in the facade
  pass from the obliques; the numbers here are not exact.
- **Floor heights**:
  - Ground floor ≈ S/E grade + 0.5 → ~36.3.
  - 10 floors to the roof deck 66.47 → floor-to-floor ≈ 3.0 m. Floors at ~36.3, 39.3, ... 63.3.
  - The basement (N/W) is at ~32.5.
  - These are estimates; confirm them against window rows in the obliques.
- **Entrances**:
  - The formal front faces Frew St on the S. The facade pass should confirm the door position.
  - The S front at the Street View pano shows windows and a planted bed, and no door in the middle bay.
  - The most likely main door is the E entrance pavilion in the light court, off the driveway (the terrace slab is the
    canopy). There may be a second door on the W terrace.
  - A service / garage entrance is on the N face.
- **Roof**: flat, dark grey membrane (Google 3D), with the brick penthouse spine, small skylights / hatches and two chimneys.

## Lidar check (`node scripts/hero.mjs verify park_mansions`)

- roof residual median 0.05 m, p95 0.34 m, bias -0.02, over 356 cells. `cells_model_only_beyond_1m` = 0. Targets met.
- `iou_lidar_tolerant` **0.819**. This misses the gate. Every lidar-only cell (267) is vegetation or small site
  work (`src/iou_cells.py`):
  - **W tree belt** (163 cells, u 500-514, crowns z 38-52, 6-19 m above grade). These are the trees between Park
    Mansions and the Highmark Center (roof 33.8-38.2, ends at u 507.9). They are visible in every oblique.
  - **S front** (68 cells, v -366..-374). This is the shrub bed along the S face, flat-topped at z 38.7-39.0, 2.5-3 m
    above the DEM. The Street View (Sep 2022) shows a mulched bed of clipped shrubs with small trees, and **no porch**. There are
    also two trees off the SW and SE pavilions (crowns z 42-45).
  - **E / NE** (34 cells):
    - Trees NE of the NE pavilion (u 538-542, v -310..-316, z 48-50).
    - Two low, uneven features 2-4 m high: u 533-537, v -334.7..-329.1, z 37.3-39.1; and a diagonal strip at u 534-538,
      v -311..-315, z 35.4-36.5. These are probably retaining walls / stairs / shrubs at the driveway and the N
      service ramp. They were not modelled. The facade pass may add them if imagery shows masonry.
  - 2 no-point cells at the W recess edge, from DSM smear.
- The export pass needs `--accept-iou` with that reason. Every roof cell of the tower is modelled.

## Not modelled

- Trees and shrubs (above).
- The driveway retaining walls / stairs (above).
- The Highmark Center (neighbour, relation/22228892).

## Triangles

604 (massing only, 23 objects, 5 materials). The shadow proxy source is 604 tris (budget 3000).

## Facades (pass 2, `src/facades.py`)

Re-runnable; it keeps `PARK_MANSIONS_MASSING` and rebuilds every other child collection, then saves. Evidence (reference
only, nothing saved): Street View Sep 2022 S front (pano 40.44022,-79.94110, "5299 Frew St"); user photospheres Apr 2024 on
the E driveway (40.44058,-79.94079) and on the garage ramp N of the building (40.44095,-79.94083; its compass is ~25 deg
off); Google 3D obliques at headings 19 / 109 / 199 / 289 (Dec 2026).

**Massing change.** The lidar "E terrace" (`M_TerraceE`, top 38.45) is the main door's suspended verdigris copper
marquee, not a porch. `massing.py` now builds it as a copper slab 38.00-38.45 over open paving (footprint unchanged), so
the door is reachable. Verify is unchanged by it.

**Storeys.** Floor k at 35.70 + 3.05 (k - 1). Floor 0 (basement / garage) is at 32.65, the roof slab at ~66.2. Sash
sills are at floor + 0.85 and heads at floor + 2.45. Floor 10 sits at 63.15.

**Elevations as modelled.** A 0.14 m masonry skin sits over the massing with real window reveals. The glass is 0.03 m
proud of the massing and the white sash frames are recessed 0.04 m behind the skin face. Each window has a stone sill, a
double-hung meeting rail and mullions.
- Limestone base up to 42.25 (floors 1-2) on the pavilions, E and W faces. Carved lozenges (stone diamond, brick-red
  inset) sit at the stone/brick line over every floor-2 window, with a stone string course on top.
- S and N middle (between the pavilions): stone runs up to 45.45, round two **two-storey stone-framed windows**
  (39.00-44.70; 3 lights with a transom and upper panes, stone jambs and a moulded label). Two low windows under each
  sit at floor 1. Floors 4-10 have **two triples per floor** (narrow-wide-narrow white sash group, 3.0 m).
- Corner pavilions: one 1.3 m window per floor on each end face. Each long face has single, triple, single. A stone
  attic runs from 63.80, with two large lozenge panels on every end face over the top-floor window, and the end band
  rises to 68.10 under copper caps (massing).
- W face (S to N): S part = pair, then the pavilion's single, triple, single. Step S = pair. Centre recess = 4 singles
  (floors 1-2 hidden by the vestibule bay at its N end). Step N = pair. N part = pair, then the pavilion's single,
  triple, single.
- E face: SE pavilion single/triple/single, S block pair, **light court** 10 lights per floor (pair, single, [single,
  pair, single above the entrance pavilion], single, pair), N block pair, NE pavilion single/triple/single.
- Basement windows (floor 0) on the W and N where the grade falls below 33.2. Glass-block areaway lights at grade on the
  E driveway faces.
- Top: stone band 65.75-66.35 with a cornice over the top-floor windows, brick parapet to 67.40 with a stone coping
  (68.10 on the pavilion ends).
- Window counts come from the 3D obliques at ~1 m per pixel. Treat the W/E long-face columns as +-1 column per block.
  The S and N middle and the pavilion end faces are certain (Street View).
- Roof: light stone copings on the brick penthouse spine and the chimneys, small windows along both long faces of every
  spine block, steel roof doors on the S and N faces of the centre stair/elevator head.

**Entrances** (grid G / world; sill levels from `REF_terrain`):
1. **Main entrance, E light court** (off the private drive from Frew St). Door centre G (535.40, -342.05) = world
   (393.1, -499.1). It is a projecting limestone frontispiece (4 m wide, 0.18 proud, to 45.40) with a double dark wood
   door (1.8 m, glazed upper panels) 35.35-37.75 between stone pilasters and a lintel. A copper marquee (slab 38.00-38.45,
   fascia, valance, two tie rods to the wall, two lanterns) hangs over it. Above sit a carved cartouche with a lozenge,
   two tall narrow windows (40.15-42.70), a row of three small windows (43.15-44.05) and carved panels flanking. The
   attached limestone landing is G u 535.40-537.40, v -345.60..-338.50, top **35.35**. The DEM is 35.15-35.27 at the
   door and 35.17 at the drive, so there is one riser of 0.10-0.20 and the sill is on the landing. A small copper-hooded
   window sits N of the marquee (photo).
2. **W terrace door** (side / garden door from the W vestibule bay). Door centre G (516.75, -337.85) = world
   (376.9, -489.0). The french door's sill is at 35.70 and there are two 0.175 steps down to the terrace (35.35). The
   terrace has a stone balustrade on its S and W edges. Grade below it is ~31.2-31.9, and how the terrace meets the
   ground (stair or path) is not visible in any imagery.
3. **Garage**, N middle near the NW pavilion. Door G u 521.30-524.30 at v -315.98 = world (389.8, -470.3), grade **31.98**.
   A dark overhead door (2.4 m) sits in a white-painted concrete front (0.60 proud, to 35.00) with a black railing on
   top. The ramp comes down along the W side from Tech St (photosphere).
- No pedestrian door on the S front (Street View: windows over a shrub bed). No signage or address lettering is legible
  in any view, so no `SIGN_*` panels.

**Landscape hand-off** (beyond ~3 m or free-standing; not modelled here):
- The E drive / court paving (DEM 35.1-35.5). Two wooden benches either side of the main door and two large stone urns
  with planting on the landing edge (world ~395.6, -496.7). A low limestone planter curb (~0.4 m) runs along the court
  face N of the entrance (G u 533-535, v -338..-331; the lidar "uneven 2-4 m" cells there are shrubs in it).
- The garage ramp from Tech St down the W/NW side to the garage door (31.9). It has concrete retaining walls with yellow
  curbs and a light pole at the top (photosphere); the NE "diagonal strip" lidar cells are its wall.
- The S front lawn and mulched shrub bed (clipped shrubs, small trees) down to the Frew St sidewalk.
- Any stair from the W terrace (35.35) down to the W grade (~31.5).
- The tree belt between the tower and the Highmark Center (W), and the trees off the S and NE corners.

**Check.** `hero.mjs verify`: iou_lidar_tolerant **0.8333** (was 0.8189: the skin and frontispiece fill edge cells),
roof median 0.05, p95 0.34, bias -0.02, 356 cells, model-only beyond 1 m **0**, lidar-only 246 (all trees and shrubs, as
above). The IoU gate still needs `--accept-iou` with the vegetation reason. `hero.mjs stats`: **23,745 triangles**, 35
objects, 8 materials (`MAT_BrickBrown`, `MAT_Limestone`, `MAT_RoofMembrane`, `MAT_CopperRoof`, `MAT_MetalPanel`,
`MAT_Glass`, `MAT_TrimWhite`, `MAT_MullionDark`). Shadow proxy 604 tris; collider 14,566 / 16,000 tris. The collider is
close to its budget, so mark any further small detail `cm_collide = 0`.

Renders: `renders/facades/s_front.png` (Street View spot, Frew St), `e_entrance.png` (E drive photosphere, heading 220),
`n_garage.png` (ramp photosphere). All three are WORKBENCH renders, eye at DEM + 1.6, and match the imagery's layout.

**Uncertain:** the architect (John M. Donn lead unverified); exact window counts on the long W/E faces (see above); the
frontispiece's exact width and whether its top steps; the W terrace's access; where the garage door sits along the N
middle (photosphere heading is unreliable, placed from the 3D oblique).
