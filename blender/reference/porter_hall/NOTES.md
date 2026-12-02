# Porter Hall (`porter_hall`, OSM way/27549961): massing notes for the facade pass

Porter Hall was designed by Palmer & Hornbostel (Henry Hornbostel). It is one of the first buildings of the
Carnegie Technical Schools, put up about 1905-06 as the engineering building, and later named for Henry Kirke
Porter. Today it houses Civil & Environmental Engineering (OSM `department`), plus EPP and Social & Decision
Sciences. It is the west (hollow-side) end of the **Baker-Porter** range on Frew Street (OSM addr 4815 Frew St).
**Baker Hall continues it to the east** and is modelled separately by the `baker_hall` lane. Like Baker,
Hamerschlag and Doherty, it is buff Hornbostel brick. Its roofs are low-pitched with a steep eave band, which reads
like Baker's "curb hips". Porter sits on the slope down to Junction Hollow, so it shows 3 storeys on upper Frew St
/ the Baker end and about 4-5 at the hollow end and on the north (Hamerschlag lower court) side.

Sources: the 2024 USGS 3DEP lidar in `ref.json` (all massing numbers) and OSM tags. **No imagery survey was done in
this pass.** The Chrome tab never returned a screenshot (every capture timed out while the other lanes' tabs were
open), so the tab was closed and the render slot released. The facade pass must do the Google Maps 3D / Street
View survey (8 headings + top-down; URLs from `cd pipeline && uv run python landscape_context.py geo gmaps|street
-72 -364 [heading]`). Treat everything below about materials, windows and entrances as campus-knowledge
placeholders to confirm. The dates and names above are from memory, not a checked source. Confirm them, and add
published sources (CMU history pages, SAH Archipedia PA-01-AL43) to the manifest `sources`.

## Frame

Plan numbers are in a campus grid G (as in `src/massing.py`). u runs along TH = -15.0 deg (ESE, along Frew St; every
OSM edge of the outline is at -14.7..-15.3 deg) and v runs 90 deg further (NNE, toward Hamerschlag / the Mall).
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. Z is NAVD88 - 272 m. All massing is at the identity transform.
**Baker's lane uses TH = -15.04** (shared with Doherty). The two frames differ by +0.26 m in u at this v
(u_baker ≈ u + 0.26). Baker's party wall at u' 68.6 is **u 68.35** here, and both models use that wall.

| point | G (u, v) | world (x, y) |
|---|---|---|
| west wing SW / NW (hollow end) | (-18.45, -397.4 / -380.1) | (-120.68, -379.08) / (-116.20, -362.37) |
| west wing SE | (23.1, -397.4) | (-80.54, -389.84) |
| spine south eave (Frew St) / north gable, on the ridge | (34.35, -396.7 / -356.0) | (-69.49, -392.07) / (-58.96, -352.76) |
| east wing SE / NE | (67.1, -397.5 / -380.5) | (-38.07, -401.32) / (-33.67, -384.90) |
| north wing north eave, on the ridge | (34.95, -334.6) | (-52.84, -332.24) |
| pavilion centre (pyramid apex) | (13.1, -364.2) | (-81.61, -355.18) |
| Baker party wall S / N (flat range) | (68.35, -371.6 / -358.6) | (-30.16, -376.63) / (-26.79, -364.07) |

**The OSM outline is off.** It stops 5 m short of the hollow end (OSM u -13.3, lidar roof edge -18.45, confirmed
by row-by-row edges). It puts the north wing about 5 m too far east (OSM u 31.5..47.7, lidar 26.6..43.3). It
ends about 8 m inside Baker's taller block (OSM u 76.1, lidar party wall 68.35, where the roof jumps from 26-29 to
33-36). The massing follows the lidar. `iou_osm` is about 0.78 because of this, and it is not a modelling error.

## Plan in one paragraph

Porter is a comb opening to the south (Frew St), with a cross range through its middle:

- Two south wings: `M_WingW` at the hollow end and `M_WingE` at the Baker end. Both are 17-18 m deep.
- Between them, the tall central N-S range, the **spine** (`M_Spine`, ridge 31.45). It runs from Frew St
  north to the low north wing (`M_WingN`) toward Hamerschlag.
- North of the south wings, an E-W cross range: the square pyramid-roofed **pavilion** (`M_Pavilion`) on the
  hollow side, the spine, then the flat range (`M_EastFlat`) to Baker's party wall. A gabled **roof monitor**
  (`M_Monitor`) runs along the cross range's axis, v -364.3.
- Light courts, open to the ground and left empty:
  - u 20.6..25.3, v -380..-373 (west of the spine)
  - u 46..67, v -380.4..-375.6 (south of the flat range; two small low roofs are in it)
  - the areaway u 7.6..16, v -334.6..-329.5 (north of the terrace)
- North-west: ANSYS Hall (2017, not modelled) is built against the link strip and the pavilion.
- West: Scaife Hall is 2 m across a gap.

## Objects (collection `PORTER_HALL_MASSING`, 29 objects, 410 tris)

Wall bottoms are local DEM minimum - 1 m (ground under the hollow end is ~8-9, at the Baker end ~14-15).

| object | what | z (bottom -> top) |
|---|---|---|
| `M_WingW` | hollow-end south wing, u -18.45..23.1, v -397.4..-380.1. Curb hip: eave 24.45, break 26.1 at 3.5 m in, ridge 26.8 along u at v -388.65 (u -11..15.6) | 7.2 -> 26.8 |
| `M_WingE` | Baker-end south wing, u 46.0..67.1, v -397.5..-380.5. Eave 24.4, break 26.1 at 3.4 m, ridge 26.73 at v -388.8 (u 53.2..60) | 12.7 -> 26.73 |
| `M_WingN` | north wing toward Hamerschlag, u 26.6..43.3, v -356.0..-334.6. Eave 24.45, break 26.1 at 3.2 m, ridge 26.78 along v at u 34.9 (from v -341.6 into the spine) | 9.9 -> 26.78 |
| `M_Spine` | central range, u 25.2..43.5, v -396.7..-356.0. Gable, slope 0.425, eaves 27.56, ridge 31.45 at u 34.35. Hipped at the Frew St end (hip apex v -387.55), square gable wall to the north | 11.2 -> 31.45 |
| `M_SpineCross` | cross gable on the spine at the monitor axis, ridge 31.4 over u 29.5..39.3, falling to ~29.1 at the eaves | 27.0 -> 31.4 |
| `M_SpineShelfE` | east shelf where the cross range meets the spine: 28.8 over u 41.5..44.6, eave falling to 27.6 at u 46.7 (v -372.5..-356) | 26.0 -> 28.8 |
| `M_ChimneyN` | raised stack / parapet across the spine near its north gable, u 31.8..37.6, v -358.2..-357.0 | 29.0 -> 32.0 |
| `M_Pavilion` | square pyramid-roofed pavilion, eave rim u 4.2..22.0, v -373.15..-355.3. Eaves 29.9, apex 34.15 (slope ~0.47). Tallest part of Porter, 25 m above the hollow-side grade | 9.0 -> 34.15 |
| `M_Connector` | flat link pavilion -> spine, u 22.0..25.2, v -372.4..-356.0 | 10.8 -> 28.25 |
| `M_Monitor` | gabled roof monitor along the cross range, u 22.0..68.35, v -368.1..-360.6. Sides 27.7, ridge 29.07 at v -364.3 | 25.8 -> 29.07 |
| `M_EastFlat`, `M_EastFlatE` | flat range spine -> Baker, u 43.0..65.5, v -375.6..-354.5, then u 65.5..68.35, v -371.6..-358.6 | 12.7 / 13.6 -> 26.25 / 26.3 |
| `M_Penthouse` | mechanical penthouse on the flat range, u 51.15..61.2, v -373.5..-367.5 | 25.8 -> 29.95 |
| `M_GutterWS`, `M_GutterSE` | valleys/gutters between the south wings and the spine (u 23.0..25.4 / 43.3..46.1) | -> 23.0 / 23.85 |
| `M_CorridorSE` | link along the spine's east wall between the flat range and the east wing, u 43.3..45.5, v -380.4..-375.6 | -> 25.5 |
| `M_LinkN` + `M_LinkN_A..E` | flat-roofed strip between the west wing and ANSYS Hall / the pavilion, u -17.4..14.0, v -379.9..-372.6, base roof 25.5 with rooftop steps 27.1-28.0 (mechanical / stair heads) | 7.0 -> 25.5 (steps 25 -> 27.1..28.0) |
| `M_CourtLow` | low roof in the light court behind the pavilion, u 14.0..21.0, v -380.0..-373.2 | 11.5 -> 21.45 |
| `M_CourtE1`, `M_CourtE2` | low roof / bridge (18.2) and a sloping roof 23.5 -> 17.3 (stair or ramp housing) in the east court | -> 18.2 / 23.5 |
| `M_TerraceN`, `M_TerraceN2`, `M_TerraceN3`, `M_TerraceNW` | one-storey base north of the pavilion under roof terraces: 15.2 (u 5.7..20.8, v -356..-334.6, 16.2 rim at v -335), 14.7 (u 20.8..26.6 to v -330), 14.6 step, and a 16.2 wall west of the areaway | ~7-9 -> 14.6..16.2 |

Materials in the massing are `MAT_Brick` (0.80, 0.70, 0.52), `MAT_RoofTile` (0.55, 0.30, 0.22) and
`MAT_RoofMembrane`. The first two use the same names and colours as the Baker Hall lane, so the shared range reads
as one material. The roof colour is a **placeholder**: confirm in the imagery whether the pitched roofs are red
clay tile, slate or metal, and keep the name and colour identical to Baker's.

## Grade and storeys

- **Frew St (south faces, v ~ -397.5)** falls west: DEM about 15.8 at u 60, 13.8 at u 40, 12.4 at u 20, 11.2 at
  u 0, 9.8 at u -15.
  - East wing: 9-10 m of wall to the 24.4 eave. About 3 storeys, matching OSM `building:levels=3`.
  - West wing: 13-15 m. About 4 storeys plus a raised basement.
  - Spine's south hip end: ~13.5 -> 27.56.
- **Hollow end (west face, u -18.45):** grade 8.0-8.7, so 16 m to the eave.
  - Between Porter and Scaife (u -23..-18.5) there is a strip of returns at 11.0-11.8, under 3 m above the DEM. It
    could be a low walkway/canopy or areaway rail. Check it in Street View. It is not modelled.
- **North side:**
  - The terrace deck (15.2) is level with the Hamerschlag lower-court / Mall-side plaza (DEM 14.9 north of v -330).
  - The open areaway u 7.6..16 goes down to grade ~8.5, so the north wing and the pavilion probably show a full
    lower storey there.
  - The pavilion rises from ~10 to the 29.9 eaves (about 5-6 storeys).
- Floor-to-floor: unknown without imagery. Assume ~4.3-4.6 m for a 1905 engineering building: three storeys
  between ~11.5 and the 24.4-24.45 eaves of the wings, and the spine one storey higher (eave 27.56).
  Porter/Baker floors are lettered from the bottom (A, B, ...), so the hollow end has the extra lower floors.

## Facade expectations (to confirm with imagery)

- Buff brick walls. Expect cream terra-cotta / cast-stone trim (sills, belt courses, cornice at the eaves) and
  tall multi-pane sash windows in regular bays. That is Hornbostel's vocabulary on Baker / Hamerschlag. The window
  module is likely ~3.0-3.7 m per bay. Measure it in Street View on the Frew St faces of the wings.
- The steep 3.3-3.5 m eave band on every pitched roof (24.45 -> 26.1) is real (raw-point profiles, 0.5 m bins). It
  probably reads as a tiled hip with a deep cornice. Do not flatten it into a parapet.
- Likely entrances (unverified):
  - the Frew St end of the spine, below its hip
  - the north side via the terrace / Hamerschlag court
  - the internal link to Baker at the party wall
- `M_ChimneyN` and the penthouse are lidar-solid. Whether the 32.0 element is a chimney stack or a raised gable
  parapet needs a photo.
- The monitor (`M_Monitor`) is probably a glazed clerestory/skylight. If it is, its long sides want `*Glass*`
  material names.

## Lidar fit (`node scripts/hero.mjs verify porter_hall`, hero/verify.json)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | 0.116 m | <= 0.15 OK |
| roof_residual_p95_abs | 0.70 m | <= 1.0 OK |
| roof_bias_median | -0.112 m | |
| cells_model_only_beyond_1m | 0 | 0 OK |
| iou_lidar_tolerant | 0.858 | >= 0.97 (gate 0.95) **missed, explained** |

`src/iou_cells.py` (after `src/iou_dump.py`) assigns the 707 lidar-only cells to causes:

| cause | cells |
|---|---|
| Baker Hall's taller block east of the party wall u 68.35 | 381 |
| ANSYS Hall | 120 |
| round tree crowns over the north service yard (u 44..66, v -338..-352, 16-21 m; visible as crowns in `raster_ne.png`) | 147 |
| scattered trees | 33 |
| unexplained | 26 |

The verify mask takes every structure cell within 6 m of the OSM outline. That outline runs 8 m into Baker's
block, which is why the Baker cells count. The 26 unexplained cells are the areaway walls (11.5), low items along the
Frew St kerb (13-15) and one court cell. **With the neighbour and tree cells removed, IoU ≈ 0.994.** The export pass
needs `--accept-iou` with a reason such as: "lidar-only cells are Baker Hall's taller block east of the shared party
wall (u 68.35; OSM outline overlaps it by 8 m), ANSYS Hall and tree crowns; Porter-only IoU ~0.99 (src/iou_cells.py)".
Do **not** extend Porter to the OSM edge at u 76: the `baker_hall` massing starts at the same party wall.

Remaining residual hot spots, each < 1.7 m:

- The spine/cross-range junction (u 27-29, v -366, and u 43-44): DSM smear of the spine slope.
- Small rooftop units on the flat range (u 45-50, 27.0-27.9).

## Scripts and images

- `src/massing.py` builds the massing (re-runnable, saves the .blend).
- `src/lidar_probe.py` is the probe, with `prof` added: run it with env `TH=-15` from `pipeline/`.
- `src/mask.py` draws verify's lidar mask in G.
- `src/iou_dump.py` and `src/iou_cells.py` attribute the IoU misses.
- `raster_all.png`, `raster_roof.png`, `raster_mid.png` and `raster_ne.png` are lidar max-z rasters in G. They
  show the OSM outline in white and the neighbours in green.
- `mask.png` is verify's structure mask.
- `massing_sw.png` is the massing from the south-west (Frew St / hollow side).

## Uncertainties

- No imagery: roof material and colour, window modules, entrances, cornice heights and the use of the terrace areas
  are all unconfirmed.
- The ANSYS / Porter boundary in the link strip (u -17.4..-5.6, v -379..-371) is taken from the lidar. OSM gives part
  of it to ANSYS. The strip's roof steps differ from ANSYS's 26.6 deck, so it is modelled as Porter.
- The 23.5 -> 17.3 sloping element in the east court (`M_CourtE2`) and the 18.2 bridge (`M_CourtE1`) are small
  and their nature is unknown.

## Facades (pass 2, `src/facades.py`)

`src/facades.py` re-runs `massing.py` in-process, then rebuilds `PORTER_HALL_FACADE_{SOUTH,WEST,EAST,NORTH}`,
`PORTER_HALL_ROOFS`, `PORTER_HALL_EAVE_DETAIL` and `PORTER_HALL_ENTRANCE_DETAIL`, and saves the .blend. It is
re-runnable. The mesh / skin / window helpers come from the hamerschlag_hall lane (same Hornbostel vocabulary).
Skinned faces of the massing are pushed in by D = 0.35, so the outer brick face stays on the lidar line. The
spine's side bands, the pavilion's S/W/E faces, the spine's north gable and the terrace areaway wall use frames
grown out by D instead, so no slot opens in the roofs next to them.

### Imagery survey (done in this pass, render-lock held, tab closed)

Google Maps 3D obliques (from the S, N and NE) and Street View on Frew St (Nov 2024: the spine front, the west
wing from its SE corner, the east wing). Findings that change the massing pass's placeholders:

- **Walls are pale cream brick, not buff.** In sunlight Porter reads almost white. Baker Hall, next to it in the
  same frames, is visibly yellower. The massing's `MAT_Brick` slots are remapped to `MAT_CreamBrick`
  (0.80, 0.76, 0.66), the same name and colour as Hamerschlag's cream brick. `MAT_Brick` (buff) stays only on the
  Frew St stair base, which is a darker buff brick in Street View.
- **Pitched roofs are light grey standing-seam metal, not tile.** `MAT_RoofTile` is remapped to `MAT_MetalRoof`
  (0.60, 0.61, 0.58), as on Hamerschlag. Baker's roofs look the same in the 3D imagery, so the baker_hall lane
  should probably drop its `MAT_RoofTile` placeholder for `MAT_MetalRoof` too. This lane did not touch Baker's files.
- The "curb hip" eave band is a deep bracketed eave. Each pitched block gets a frieze band, modillion brackets
  every ~1.15 m (EAVE_DETAIL, no collision), a corona/soffit 0.7 proud and a **green copper fascia-gutter**
  (`MAT_CopperPatina`). The copper is plain in Street View.
- Trim is cream terra-cotta / cast stone (`MAT_TerraCotta`): a sill course at 14.2-14.45, a belt at 17.75-18.1
  under the arched storey, the door surround and the copings. Sash and doors are dark green (`MAT_WindowFrameGreen`).
  The glass is dark (`MAT_Glass`).

### Storeys (level floors; scaled in Street View from the 24.45 eave and the Frew St grade)

| row | sill | height | width | where |
|---|---|---|---|---|
| arched top storey (fanlight, 3x3 sash) | 18.3 | 3.3 + r | 2.4 (2.8 on the east wing, 2.6 north wing N) | every wing face |
| main storey (Frew St level) | 14.6 | 2.9 | 2.4 | wings where grade + 0.45 < sill |
| basement | 11.2 | 2.0 | 2.0 | hollow faces only (not on Frew St: none in Street View) |
| sub-basement | 8.9 | 1.6 | 2.0 | hollow faces where the grade is ~8 |

### Faces

- **West wing, Frew St** (`WingWS`): 11 bays (pitch 3.6). An arched top storey runs over the main storey; at the
  hollow end the base is plain. **Hollow end** (`WingWW`): 4 bays down to the sub-basement (behind Scaife, not
  seen in imagery). **Link strip hollow face** (`LinkW`): 2 bays x 6 rows, coping at 25.5.
- **East wing, Frew St** (`WingES`): 4 large arched windows (2.8 wide, pitch 4.3) centred. The lower wall is
  mostly blank because the grade rises toward Baker (Street View). The east face has 4 bays.
- **Links** between the wings and the spine (`GutWS`, `GutSE`): one bay each, with their own lower copper eaves
  at 23.0 / 23.85.
- **Spine, Frew St front** (`SpineS`), Street View:
  - 3 bays. Side bays have wide 3-light windows on three floors. The centre bay has the main door with a carved
    surround, a hood, a wrought-iron transom grille (`MAT_DarkBronze`), and bracket lanterns either side.
  - The door stands on a landing at **16.6** (grade + 3.2), reached by **two flights that rise along the wall
    toward the centre** (19 risers each).
  - Buff brick cheek walls with cream coping. The lower (ground) door is a green arched door in the landing front.
  - **`SIGN_1`** is the dark CMU wayfinding panel right of the lower door: "Porter Hall / 4815 Frew St."
  - The lidar fixes the stair at ~2 m proud of the wall (ground again at v -399.5) and the parapet tops at
    17.4-17.5. The first try was 3 m deep and made the only model-only cell, so it is now 2.2 m.
- **Spine side bands** above the gutters: one clerestory row (sill 24.75) over the wing roofs, plus the eave.
  **North gable** over the north wing: pediment base, raking cornices and a lunette in the tympanum (Google 3D).
  The raised element `M_ChimneyN` gets a terra-cotta cap.
- **North wing** (`WingNN/NE/NW`):
  - North end (3D imagery): 3 arched windows over 2 windows and a central door to the Hamerschlag-side court,
    at the court grade.
  - The east face (service yard) and the west face (over the 14.7 terrace) have 5 bays each.
- **Pavilion** (`PavN`): north face over the roof terrace with three two-storey windows (lower sash, green
  spandrel, upper sash), pilasters between them and a lower row of 3. The S face over the court roof has 2 bays x
  2 rows. The W face above ANSYS's deck is plain. All four sides get the bracketed eave at 29.9.
- **Flat range to Baker, north face** (`EastFlatN`): 8 bays x 3 rows of dark-framed windows
  (`MAT_DarkBronze`). In the 3D imagery it reads as a later, gridded infill.
- **Roof terrace**: the areaway wall with 3 bays x 2 rows, a parapet with coping at 16.2, and **six glazed
  skylight pyramids** (2 x 3, `MAT_SkylightGlass`) on the 15.2 deck, as seen in the 3D imagery.

### Fit after facades (`node scripts/hero.mjs verify porter_hall`)

| metric | massing | facades |
|---|---|---|
| iou_lidar_tolerant | 0.858 | **0.869** (gate still missed, same explanation: Baker block / ANSYS / trees, see above) |
| roof_residual_median_abs | 0.116 | 0.116 |
| roof_residual_p95_abs | 0.70 | 0.71 |
| cells_model_only_beyond_1m | 0 | 0 |
| iou_lidar / iou_osm | 0.790 / 0.781 | 0.817 / 0.773 |

Stats: **19,908 triangles** (budget 60k), 12 materials, SHADOW 410 / 3000, COLLIDER 7,736 / 8,000 (close to its
budget; the collider kit decimates, so check this again if more geometry is added). The export pass still needs
`--accept-iou` (reason above).

Renders (EEVEE, `render_view.py`, eye 1.6 m above the DEM at the Street View pano spots):
`fac_sv_spine.png`, `fac_sv_wingw.png`, `fac_sv_winge.png`, `fac_sv_north.png`, and the oblique `fac_aerial_sw.png`.

### Still open

- The hollow (west) faces and the pavilion's west face are hidden by Scaife / ANSYS in all imagery. Their bays
  are assumed.
- The window counts on the spine's side bands, the north wing's east/west faces and the flat range are from
  oblique 3D tiles, so ±1 bay.
- The roof monitor (`M_Monitor`) reads as a plain grey gabled roof in the 3D tiles, so it is left as roof (no
  clerestory glass).
- Copper leaders (downspouts) between bay groups and the Greek-key frieze ornament are not modelled.
- Dates and architects in the header above are still unchecked. The manifest `sources` need a published
  reference (CMU Libraries "Baker and Porter Hall", SAH Archipedia PA-01-AL43).
