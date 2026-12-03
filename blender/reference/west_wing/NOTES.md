# West Wing: massing notes (pass 1)

OSM way/27591351, "West Wing", 5125 Margaret Morrison St, `building=dormitory`. CMU residence hall on the south
side of Gesling Stadium, between the Cohon University Center (west) and Resnik House (east, ~11 m gap). West Wing
and Resnik House opened in 1990 as part of the East Campus Project (CMU News, 7 Jan 2002). They share a TV room,
a rec room and a computer cluster on West Wing's ground floor (CMU Housing). Resnik House is the near mirror image
to the east, with the same buff brick, attic band and hip-roofed end pavilions.
I couldn't find the architect or a published floor count; cmu.edu housing pages reset the connection.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m.
- Grid G (all numbers below): rotated **-16.1 deg** (CW) from world. `x = u cos - v sin`, `y = u sin + v cos`.
  u runs along the long bar (ESE, toward Resnik), v across it (NNE, toward the stadium). At -16.1 deg the S and N
  roof-edge scanlines are flat to < 0.1 m over 30 m. The OSM outline sits at -15.6 deg and is 1-3 m off:
  the W wing really runs 3.3 m further north (v -116.55, OSM -123.4).
- Grade is flat on every side: DEM 16.73-16.99, median **16.85**. There's no basement exposure.

## Plan (G)

Plan: a long bar with a **W wing** that projects north at its west end, and a taller **E pavilion** that projects
north and east at its east end. Together they form a U open to the north (stadium side). The court is full of trees.

| element | wall / ledge line (body, z to 30.50) | attic / roof edge (z 30.5 -> roof) |
|---|---|---|
| W wing W face | u 423.35 | u 424.00 |
| W wing E face (court) | u 432.15 | u 431.43 |
| W wing N gable end | v -116.20 | v -116.55 |
| W wing S end (bulges 1.06 m past main S) | v -146.14, u 423.35..431.50 | v -145.74, u 424.0..431.1 |
| main S face | v -145.08 | v -144.67 |
| main N face (court) | v -130.72 | v -131.09 |
| E end S (bulges 1.07 m past main S) | v -146.15, u 466.90..475.37 | v -145.78, u 467.32..474.40 |
| E end E face (S of pavilion) | u 475.37 | u 474.40 |
| E pavilion | u 469.35..477.00, v -136.95..-125.75, walls flush to the 34.50 eave | hip roof |

The ledge line is also the wall face. Wall returns on the S face (z 28.9-30.2) sit at v -145.0..-145.2, so
there is no deep cornice overhang. The attic storey is set back 0.35-0.75 m behind it. The setback is widest on
the W wing's W and E faces (0.65-0.75 m).

## Levels

| level | z | above grade | evidence |
|---|---|---|---|
| grade | 16.85 | 0 | DEM |
| belt course / base ledge (uncertain) | 21.4 | 4.55 | 1 m strips of flat returns z 21.2-21.5 hugging the E pavilion E face (u 477-478, v -136..-128) and the SE corner (v -145..-150, u 474-478); Resnik shows the same on its W side |
| main cornice / ledge | **30.50** | 13.65 | continuous flat band z 30.42-30.61, 0.35-1.0 m wide, on every face |
| main flat roof (membrane) | **33.21** | 16.36 | p5-p95 33.14-33.24 over 7,250 returns |
| W wing gable eaves / ridge | 33.42 W, 33.48 E / **34.42** at u 427.72 | | plane fits, see below |
| E pavilion eave / ridge | **34.505** / 35.52 | | hip fit, see below |

Floors (inferred from the levels and five window rows in the Google 3D obliques): a ground floor of ~4.5 m to the
21.4 belt course (lounges), three residential floors of ~3.03 m (21.4 / 24.4 / 27.5 -> 30.5), and a fifth floor
in the 2.7 m attic band behind the cornice. Window sills therefore sit at about 17.6 / 22.3 / 25.3 / 28.4 / 31.2.
The facade pass should check this against Street View.

## Roofs

- Main bar + E end south of the pavilion: flat white membrane at 33.21, attic band walls 30.45 -> 33.21.
- W wing: gable along v with gable ends N and S (the ridge holds 34.30-34.36 to both ends), shallow (15 deg).
  Least squares on returns z 33.3-34.6 gives W plane `z = 0.26916 u + 0.00010 v - 80.69323` and E plane
  `z = -0.25299 u + 0.00061 v + 142.70709`, with |r| median 0.015 / 0.020 m. The ridge is at u 427.72.
  Light grey metal in the imagery.
- E pavilion: hip roof, eave 34.505, slope k = 0.2656 (14.9 deg), from a fit of `eave + k * distance-to-edge`
  on 1,600 returns (|r| median 0.017 m). The ridge runs along v from v -133.12 to -129.58, z 35.52 (DSM max 35.46).
  Light grey metal.
- Rooftop items on the main roof (lidar clusters): two vents at (435.7-436.25, -136.9..-136.35) top 34.00 and
  (437.55-437.9, -139.75..-139.25) top 33.95, a hatch or unit at (466.0-467.65, -140.05..-139.35) top 34.25,
  and a small vent at (467.2-468.0, -135.95..-135.45) top 33.50.

## Elevations and materials (Google 3D obliques, Dec 2026 survey, headings 0/90/180/270 + overview)

- Walls: **buff / yellow brick** on all sides (`MAT_BuffBrick`), with light cast-stone trim. The cornice at 30.5
  reads as a light band (`MAT_CastStone` on the ledge top).
- Attic band 30.5 -> 33.2 (fifth floor): light grey, possibly a mansard-like metal band with the top window row in
  it. The lidar shows a near-vertical rise within 0.3-0.5 m, so it is not a shallow mansard.
  The massing uses `MAT_MetalRoof`; the facade pass should confirm whether it is metal or brick with a grey coping.
- Punched windows in a regular grid, 4 rows below the cornice plus the attic row. Windows are paired and single
  on the long faces. Count them for each bay in the facade pass.
- **Tall glazed stair / lounge bays** (vertical glass stacks with mullions, grade to cornice), measured as ledge
  returns that stick out past the wall line:
  - S face of the W wing end: u 426.7..428.9, projects to v -146.9 (0.8 m)
  - S face of the E end: u 469.9..472.2, projects to v -147.0 (0.85 m)
  - N face of the E pavilion: u 471.9..475.4, projects to v -124.75 (1.0 m)
  - E face of the E pavilion: about v -134..-126, projects to u 477.8 (0.8 m) (noisy)
  - W wing N gable end: a central glazed bay is visible in the imagery (ledge returns to v -115.2 around u 427-429)
  - W wing W face: a central bay is visible in the imagery (ledge returns to u 422.0 around v -136..-130; noisy)
  These bays are left out of the massing because they are within 1 m of the wall. The facade pass should model them.
- Entrances: probably on the S walk and in the court toward Resnik House (the shared lounges). The low strips at
  21.4 on the E/SE may be an entrance canopy or a projecting ground-floor base. Check in Street View.

## Objects (WEST_WING > WEST_WING_MASSING), built by `src/massing.py`

| object | what | z |
|---|---|---|
| `M_Body` | masonry body, 12-gon on the ledge lines (overlaps into the pavilion) | ground-1 (15.64) -> 30.50 |
| `M_AtticMain` | attic band + flat roof, main bar | 30.45 -> 33.21 |
| `M_AtticEast` | attic band + flat roof, E end south of the pavilion | 30.45 -> 33.21 |
| `M_AtticWestWing` | attic band + gable roof (pentagon section along v) | 30.45 -> 34.42 |
| `M_PavilionEast` | E pavilion walls to the 34.505 eave + hip roof | ground-1 -> 35.52 |
| `M_Vent_1..3`, `M_Hatch_E` | rooftop items | 33.11 -> 33.5-34.25 |

Massing has 152 triangles. All volumes are closed with outward normals. The facade pass can skin the body faces
on the measured ledge lines. For a set-back core like INI's, shrink `M_Body` by the skin depth.

## Verify (`node scripts/hero.mjs verify west_wing`)

- roof_residual median 0.03 m, p95 0.15 m, bias -0.03; cells_model_only_beyond_1m **0**.
- iou_lidar_tolerant **0.7525**: this misses the gate. All 368 lidar-only cells are vegetation inside the 6 m
  buffer: the dense crowns west of the W wing (z 25-27), the stadium-side court trees (z 23-27), the row of small
  trees along the S walk (z 19-21), and a few crowns on the E/N.
  `src/classify_cells.py` labels each cell as tree when the in-cell z spread is > 1 m or the plane-fit rms
  within 1.5 m is > 0.25 m (roofs fit to 0.02-0.06 m). The result: 360 tree / no-return cells, 7 isolated small
  "solid" cells (shrub tops at hag 2.8-7). **Tree-masked tolerant IoU: 0.9938.**
  The export stage needs `--accept-iou` with that reason. The Google 3D imagery confirms the court and the W side
  are wooded.

## Uncertainties

- Attic band material (metal mansard or brick) and whether its top window row is dormers or flush windows.
- The 21.4 belt course or canopy on the E/SE faces: what it is and how far it projects.
- Floor-to-floor heights are inferred, not published.
- The W wing W face roof edge drifts 0.28 m over 24 m (424.12 -> 423.84 from S to N). The face may be 0.6 deg
  off the grid; I kept it straight at 424.00.

## Files

- `src/massing.py`: the massing (re-runnable; runs the lidar check and saves).
- `src/lidar_probe.py`: raster / section / profile tool (TH env). `src/edges2.py`: roof / ledge / wall edge scanlines.
- `src/classify_cells.py`: tree / solid classification of the lidar-only cells.
- `raster_rot.png` (TH -16.1, z 29.5-36), `dsm.png`, `sec_*.png`, `massing_se.png`, `massing_nw.png`.

Sources: USGS 3DEP PA_17County_D24 lidar (2024); OSM way/27591351; CMU News 7 Jan 2002
(https://www.cmu.edu/cmnews/020107/020107_res.html); CMU Housing, West Wing
(https://cmu.edu/housing/our-communities/residences/west-wing.html); Google Maps 3D obliques (reference only).

## Facades (pass 2)

Built by `src/facades.py` (re-runnable): it re-execs `massing.py` with `INSET = 0.30`, rebuilds every child
collection of `WEST_WING` except the massing, adds box UVs, runs the lidar check and saves.
`blender -b blender/west_wing.blend --python blender/reference/west_wing/src/facades.py`

**Imagery** (reference only, nothing saved): Street View Nov 2017 on the S walk, pano at about (u 447.2, v -151.8),
headings 16 (head-on), 60, 290 and 332, plus the W wing S end. Street View Nov 2017 and Jun 2013 in the E gap to
Resnik House (about u 481, v -140, h 286 and u 482, v -118, h 220) and the SE corner. Google Maps 3D obliques
from the S (u 450, v -240), N (u 450, v -40) and W (u 375).

**What the imagery settled**
- The attic storey is **buff brick** with a cast-stone coping, not metal. `M_Attic*` walls are now `MAT_BuffBrick`.
- The 21.4 m lidar strips on the E/SE are **low brick screen walls** with cast-stone caps in the E gap. One runs
  E from the SE corner along the S line and ends in a pier toward Resnik House. The other is a wing wall along the
  E pavilion's E face. They are not a belt course or a canopy.
- Massing fix: the main attic now runs into the E pavilion. The lidar membrane holds 33.21-33.24 at
  u 465-469.5, so the old `M_AtticMain` left a 1.7 m gap. This raised the tolerant IoU to 0.7828.

**Elevations** (window pitch 3.89 m; on the S and N faces the 9 bays sit at u = 433.64 + 3.89 k, with the centre at 449.2)
- Levels: grade 16.85; a cast-stone plinth to 17.30; ground-floor French windows 17.35-20.30 with stone heads; belt
  course 21.20-21.60; floors 2-3 with windows 22.30-23.90 and 25.33-26.93 (stone sills and flat heads); a string
  course 28.10-28.30 that also serves as the floor-4 sill line; floor-4 windows 28.30-29.80; cornice 30.15-30.55 in two
  steps (it covers the ledge); attic windows 31.00-32.55; coping 33.10-33.32.
- **Main S face** (S walk) and **main N face** (court): 9 bays. The ground floor has tall white French windows
  (2 leaves, 3 panes and a transom) between brick pilasters. The centre bay has the entrance (door pair and
  transom in a stone surround, with wall lamps). Floors 2-4 have one white window per bay (centre mullion and
  transom); the centre bay is a triple (window plus two 0.42 m sidelights). The attic has one 2.0 m 3-lite window
  per bay. The N face layout is copied from the S face: the 3D N view shows 9 attic windows and the centre triple,
  but trees hide its ground floor.
- **Glazed stair bays**: white mullion grid (narrow/wide/wide/narrow, transoms about every 0.95 m), on a corbelled
  stone base at the belt, with a stone cap. Each stands over a glazed entrance with two wall lamps.
  - W wing S end: u 426.65-428.85, 0.80 m deep
  - W wing N gable end: same u, 0.90 m deep
  - W wing W face: v -132.42..-129.92, 0.90 m deep
  - E end S face: u 469.95-472.25, 0.85 m deep
  - These four run up to the cornice, with a 2.2 m 3-lite attic window above.
  - E pavilion N face: u 471.90-475.40, 1.0 m deep, up to 33.35.
  - There is no glazed bay on the pavilion's E face. The noisy returns there are the screen wall.
- **W wing**: the W face has 3 windows on each side of the bay on every floor, at v -131.17 ± 3.6 / 7.4 / 11.2.
  The court (E) face has the 3 northern columns. The S and N ends are plain brick around the bay.
  The gable roof is grey standing-seam metal laid 0.04 m over the massing planes, with a 0.25 m eave overhang
  W and E, a fascia and soffit, and a ridge cap. The gable ends have raking cast-stone copings.
- **E end E face** (gap): a door pair at v -144.2 with a narrow (0.70 m) window column above it, and a single door at
  v -141.9 with a normal column at v -140.4. Wall lamps.
- **E pavilion**: the same bands, plus a frieze at 33.40-33.62 and a projecting eave fascia and soffit (0.35 m)
  under the hip roof. The Jun 2013 pano shows a deep eave there. Hip and ridge caps.
  The E face has 2 window columns (v -135.4 / -130.6, floors 2-4 and the attic); its ground floor is behind
  the screen wall. The court (W) face has 1 column.
- Rooftop vents and the hatch come from the massing. There are no signs on the building in any view (the banners
  are on the lamp posts), so it has no `SIGN_*`.

**Collections**: `WEST_WING_FACADE_S/N/E/W` hold the skins (brick, stone, glass, sills and heads),
`WEST_WING_ROOFS` holds the W wing roof, and `WEST_WING_TRIM_DETAIL` holds frames, mullions, seams, caps and
lamps (`cm_collide = 0`). The model uses 7 materials: `MAT_BuffBrick`, `MAT_CastStone`, `MAT_Glass`,
`MAT_WhiteSteel`, `MAT_MetalRoof`, `MAT_RoofMembrane` and `MAT_MetalPanel`.

**Checks**: `hero.mjs stats` is ok. There are 13,004 visual triangles and 58 objects; SHADOW has 156 triangles and
COLLIDER has 7,220. `hero.mjs verify`:
- roof residual median 0.03 m, p95 0.122 m (was 0.15), bias -0.03
- iou_lidar_tolerant 0.7828 (was 0.7525), iou_lidar 0.6752, iou_osm 0.8704
- cells_model_only_beyond_1m 0, cells_lidar_only_beyond_1m 323 (trees, as before)
- model_max_z 35.60 (the hip ridge cap) vs DSM 35.46

Only the IoU gate fails, and it fails because of the trees. The export still needs `--accept-iou`.

**Comparison renders** (`render_view.py`, with the eye 1.6 m above the terrain at the pano spots):
- `sv_s16.png`, `sv_s60.png` and `sv_s332.png` (S walk)
- `sv_sw30.png` (W wing S end)
- `sv_e286.png` and `sv_ne220.png` (E gap)
- `air_s/n/w/e.png` (obliques like the 3D views)

**Still uncertain**
- The ground floor of the N (court) face and the W wing W face, which trees hide.
- The exact window positions on the E end and pavilion E faces, because the gap panos are close and their
  positions are approximate.
- The ground-floor rustication (horizontal bands of lighter and darker brick) is not modelled.
- The curved plan of the wing wall at its N end is modelled straight.
