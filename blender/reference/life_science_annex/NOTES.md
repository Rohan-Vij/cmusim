# Life Science Annex (`life_science_annex`, OSM way/154400668): massing notes

University of Pittsburgh, not CMU (`cmu:false` in the manifest). It is part of the Clapp / Langley / Crawford complex
on Pitt's upper campus. It is boxed in by Langley Hall's S wing on the NW and its E wing on the NE, with Clapp Hall
across a service courtyard to the SE and Tennyson Ave to the SW. OSM tags give architect Burt Hill, 4 levels and a
flat roof. The University Times (Oct 2005) reported that the $25.5 M annex had officially opened. Wikipedia's 2007 date
looks wrong. A Pitt EH&S occupant handbook lists floors 1-4, with egress "between Life Science Annex and Langley Hall".

## Frame

- World W: X east, Y north, Z = NAVD88 - 272.
- Grid G (`src/massing.py`, and `TH=43.35` for `src/lidar_probe.py`) is rotated +43.35 deg CCW from world:
  `x = u cos - v sin`, `y = u sin + v cos`. u runs NE (toward Langley's E wing), v runs NW (toward Langley's S wing).
  At 43.35 deg both long faces scan flat in the points. OSM's 44.1 deg is 0.7 deg off, and Clapp uses 43.2.
- Building centre is about G(-397, 587), world (-691.7, 154.4).
- Grade (DEM) is 10.3 at the S corner and 11.5 at the SE face's NE end. It is 11.3 on the SW face and rises to
  12.6-14.0 along the NW face, which sits against Langley. Every volume's base is ground_min - 1.0.

## Measured lines (G)

| line | value | evidence |
|---|---|---|
| SE facade | v 575.50 | p0.5 of roof returns per 1 m column, 575.31-575.66 |
| NW facade | v 599.40 | p99.5 per column, 599.2-599.6 (OSM 599.7-600.2) |
| SW face, v < 588.5 | u -419.70 | low SW strip, -419.56..-419.76 (OSM -420.5) |
| SW face, v > 588.5 | u -416.75 | full-height wall. The roof edge reads -416.3..-416.7 and the 37.4 parapet is in column -417 |
| SW notch | v 588.50 | OSM 588.9 |
| NE end | u -375.00 | the 36.3 roof stops in u -376..-375. Next comes a 30.9 strip, then Langley's 33.7 roof from -374 (Langley's OSM ring starts at -374.6) |
| upper storey SE face | v 582.60 | 37.0-37.5 coping returns in v 582.5-583.2 |
| 36.85 / 36.25 step | u -389.20 | |
| NE pocket | u -382.0..-375.0, v 591.5..599.4 | open roof at 31.9 |

## Levels

- 4th-floor roof / mechanical-well floor: **31.90** (p5-p95 31.90-32.20). That is 21.4 m over the S-corner grade,
  so four lab floors of about 5.0 m on a plinth. Floor lines are not measured; the facade pass should read them off
  Street View (expect sills near 11.3 / 16.3 / 21.3 / 26.3 on the SE face).
- Outer parapet coping on the low strips (SE face, SW strip, NE end of the well): **32.62**.
- Mechanical storey (upper box): roof **36.85**, parapet coping **37.40**. It covers u -416.75..-389.2 by
  v 582.6..599.4 (about 4.9 m over the 31.9 roof).
- NE step: **36.25** over u -389.2..-375.0 by v 582.6..591.5.
- Corrugated-metal monopitch: **35.75 at u -389.2 falling to 34.75 at u -382.0**, over v 591.5..599.4. It is clearly
  visible as a ribbed grey metal roof in the Google NW oblique.
- E-shaped penthouse on the upper box: **38.68**. The bar is u -416.55..-396.3 by v 591.5..594.3. Three legs point
  SE: W leg u -416.55..-413.2 by v 586.5..591.5 (38.68), middle leg u -407.2..-403.3 by v 587.7..591.5 (38.45), and
  E leg u -400.2..-397.0 by v 587.7..591.5 (38.45).
- Exhaust unit on the NE step: u -383.6..-381.6 by v 584.0..586.6, top 39.6 (39.1-40.0 returns).

## Mechanical well (SE strip v 575.5..582.6 and SW strip u -419.7..-416.75, v 575.5..588.5)

- Floor 31.9, with the outer parapet (`M_ParapetSE/SW/SWn/NE`, 0.45 m wide) at 32.62.
- Louvred mechanical screen: `M_ScreenSE` runs u -418.8..-377.2 at v 577.2..577.8, about 1.7 m behind the SE facade.
  `M_ScreenSW` runs u -418.8..-418.2 at v 577.8..588.0. Top 36.40, but the returns along the screen line read only
  p50 35.5 / p75 36.46, so it is louvred or partly open. From Clapp's side it reads as a light band above the stone
  cornice. Model it as metal louvres in the facade pass.
- Five air-handling units `M_AHU_0..4`, each about 3 m (u) by 4.5 m (v 578.05..582.55), top 36.45. They sit at u
  -413.0..-410.0, -409.5..-406.5, -403.0..-399.6, -389.5..-386.6 and -382.0..-379.5. Fans and small stacks reach
  about 39.9 on the units at u -410 and -384.
- `M_DuctBank`: u -416..-377.5, v 578.05..579.5, top 34.80. These are ducts between the units, with returns at
  34.7-34.8.

## Elevations and materials (Google 3D obliques, 8 headings plus top-down, 2026-12-12)

- **SE (courtyard facing Clapp; the only long public face):** buff limestone or cast-stone panels matching Langley
  and Clapp. A regular row of tall, narrow vertical window strips in dark green-tinted glass runs up the upper
  floors, about 14-15 strips at a roughly 3.0 m module over the 44.7 m face. A plain stone base sits under them and a
  flat stone cornice / parapet at 32.6 caps them. Above it come the light louvred screen and the AHUs, and the
  setback mechanical storey shows behind (pale, plain).
- **SW (Tennyson Ave end):** mostly blank stone. The low SW strip (v < 588.5) projects 3 m and carries two tall,
  narrow slot windows near its centre. The full-height wall NW of the notch is plain up to the 37.4 coping.
- **NW:** Langley's S wing roof (22.8-23.1) abuts it for u -403.6..-375. Above that it is a blank stone wall up to
  37.4. The W end (u -416.75..-403.6) is open down to the ground beside Langley's wing, with trees there.
- **NE:** a party wall against Langley's E wing (roof 33.7-34.2). Only the band above about 34 is visible: the 36.25
  step, the monopitch end and the open pocket's parapet.
- Roofs: black membrane (`MAT_RoofMembraneDark`). The NE monopitch is corrugated metal (`MAT_MetalRoof`). AHUs,
  screens and the exhaust unit are grey metal (`MAT_MetalPanel`). Walls are `MAT_Limestone`, currently Clapp's tan.
  The annex reads a little paler and greyer than Clapp in the imagery, so the facade pass may re-tone it.

## Entrances (massing-pass guesses; superseded by "Facades > Entrances" below)

- The EH&S handbook routes egress "between Life Science Annex and Langley Hall". That suggests a door on the NW or NE
  side at the Langley junction, or on the SW end next to Langley's S wing (u -416.75..-403.6 of the NW face is open
  to the ground).
- The SE courtyard is a service court shared with Clapp. A small free-standing white box, about 5-6 m tall (lidar
  17.3 at G(-391.4, 570.3), world (-676, 146)), stands about 5 m off the SE face. It is outside the OSM footprint
  and is not modelled. It may be a stair or elevator head or an exhaust plenum; the facade pass should check it.

## Massing objects (`LIFE_SCIENCE_ANNEX_MASSING`, 26 objects, 320 tris)

`M_Block` (footprint to 31.9). The `M_Parapet*` parapets (SE, SW, SWn, NE, PocketNW, PocketNE) to 32.62. `M_Upper`
(36.85) with `M_UpperParSE/SW/NW` (37.4), `M_UpperE` (36.25) and `M_Monopitch`. `M_ExhaustE`. `M_Penthouse` with
`M_PenthouseLegW/M/E`. `M_ScreenSE`, `M_ScreenSW`, `M_AHU_0..4` and `M_DuctBank`.

## Lidar fit (`hero/verify.json`)

- Roof residual median 0.03 m, p95 0.50 m, bias -0.02. 0 model-only cells.
- `iou_lidar_tolerant` is 0.766 because of the context, not the model. `src/iou_audit.py` classifies the 363
  lidar-only cells inside the 6 m buffer:
  - 273 are inside Langley Hall's outline. Its S and E wings wrap the NW and NE faces, so the buffer is half Langley.
  - 78 are multi-return tree columns (the SW trees along Tennyson Ave and the courtyard trees).
  - 12 are small flat bits: tree tops with few returns SW of the building, the courtyard box above, and the 1 m gap
    strip at the Langley junction.
  - With neighbour and tree cells masked, the annex-only tolerant IoU is **0.989** (12 lidar-only, 0 model-only).
  - The export pass will need `--accept-iou` with this reason.

## Uncertainties

- Floor-to-floor heights and the exact window count and module on the SE face. The obliques only give about 14-15
  strips.
- Whether the SE screen is a continuous louvre or separate panels around each AHU (the returns favour continuous).
- Whether the penthouse legs are walled enclosures or solid rooftop rooms: the top-down shows light parapet outlines
  with dark membrane inside, and the lidar reads flat 38.5-38.7 over them.
- The entrance location (see above).

## Sources

- OSM way/154400668 tags (architect Burt Hill, building:levels 4, operator University of Pittsburgh).
- University Times, "University Times" archive item of 27 Oct 2005 (annex opening, $25.5 M):
  https://www.utimes.pitt.edu/archives/?p=2165
- Pitt EH&S occupant handbook, Life Sciences Annex:
  https://www.safety.pitt.edu/sites/default/files/OccHandBooks/LifeSciencesAnnex.pdf
- Wikipedia, Clapp/Langley/Crawford Complex.
- USGS 3DEP PA_17County_D24 lidar (2024) via `ref.json`.
- Google Maps 3D / top-down: reference only, not saved.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/life_science_annex.blend --python blender/reference/life_science_annex/src/facades.py`.
It re-execs `massing.py` (no verify or save), re-tints the massing walls, dresses every exposed wall run found
automatically (the height of whatever is just outside each massing edge: another volume's roof, Langley Hall's S wing
at 23.1 or E wing at 33.9, or the DEM ground), adds the entrance, kiosk and roof detail, sets box UVs, runs the lidar
check and saves.

Imagery (reference only, nothing saved or traced): Street View, Sep 2022, on Tennyson Ave.
- Pano at the SW end (camera about 13.0): the SW face, the granite base, both window strips, the downspouts and the
  small top window.
- Pano at the S corner, looking NE down the service court: the SE face, its 14 strips and the stone intake kiosk.
- Pano at the W corner: the blank SW wall of the full-height block, and the stair along the NW face up to a door at
  the Langley junction.

Google 3D obliques failed to load in this session (the GPU was shared with other lanes), so the roof detail comes from
the lidar.

### Measured or read off the imagery
- **Stone:** pale cream stone or cast-stone panels about 1.5 m high, much paler than Clapp's tan, so the material is
  `MAT_CastStone` (0.80, 0.77, 0.69). It is modelled as a 0.20 m skin proud of the lidar wall line.
- **Granite base:** polished red-brown speckled granite (`MAT_GraniteRed`) with a thin cap, level at **13.80**.
  Street View at the SW end puts its top 5 deg above a camera at 13.0, 8.8 m off the wall. That is 3.5 m over the S
  corner grade (10.3), 2.3 m at the court's NE end (11.5), and about 1.5 m on the full-height SW wall.
- **Window strips:** tall, deep vertical strips from 13.92 (on a stone sill over the granite cap) to 30.00. The glass
  sits 0.17 m back in stone reveals, and the reveals' sunlit jambs read as white fins in Street View. The glass is
  dark green-grey (`MAT_Glass`) in dark bronze frames (`MAT_DarkBronze`). Each floor has two transoms (F+1.5, F+3.6)
  and an opaque green spandrel band at each floor line (F-0.4..F+0.5, `MAT_SpandrelGlass`).
  - Floors are 13.05 / 17.75 / 22.45 / 27.15, with the roof at 31.9: 4.7 m lab floors. Lab bottles stand on the
    first-floor sills, and the floor heights are estimated to ±0.3 m.
  - SE face: **14 strips**, 1.10 m wide on a 2.75 m module over u -415.0..-376.5. A blank stone bay of about 4.5 m is
    left at the S corner, as in Street View.
  - SW end face: **2 strips**, 1.50 m wide, centred at v 580.5 and 583.5, with a 1.5 m pier between them. A small
    0.56 x 0.85 m window sits over the pier above the string course (30.80..31.65).
- **String course** at 30.35..30.60 on the SE face, the SW end face and the notch face. A stone coping caps the 32.62
  parapets, and a 0.48 m deep coping runs over the parapet and skin.
- **Mechanical storey:** the SW and NW faces are stone up to the 37.4 coping, continuous with the wall below. The SE
  (court) face and the NE step face are ribbed light-grey metal panels with ribs every 0.9 m. The NE step block
  (`M_UpperE`) and the E-shaped penthouse are metal-clad. The monopitch's NW face is a stone wall with a sloped top and
  metal flashing; its NE end wall is corrugated metal.
- **Downspouts:** round white pipes, two on the SW end face (one stops at 16.2, as seen) and two on the SE face.
- **Mechanical well:** horizontal louvre blades at 0.30 m pitch on the screen's SE and SW faces, posts about every
  3 m, and louvred intake panels on the AHUs' SE faces.
  - Five lab exhaust stacks stand on the duct bank at u -409.5 / -403.0 / -396.2 / -389.9 / -383.3, v 580.9. They are
    about 0.9 m square, top 39.9, with banded caps. The lidar shows them as tight 1 m clusters at 39.8-40.0; they
    replace the massing note's "fans at -410 and -384".
  - The NE exhaust unit carries a fan housing to 40.0 and a flue to 40.55 (40.6 returns).
  - Roof hatches and vents sit on the membrane roofs, with metal copings on the penthouse and the NE step.
- **No signage** was seen on any face in Street View, so the model has no `SIGN_*` panels. The building is entered
  through Langley and Clapp.

### Entrances
| door | where (G / world) | faces | sill | modelled |
|---|---|---|---|---|
| NW egress door, pair of painted metal leaves (1.8 m) with a dark bronze frame, vision lites, panic bars, a small metal canopy and a wall light | u -406.3..-404.5 on the NW face, world (-706.4, 157.7) | NW, the passage between the annex and Langley's S wing, reached by the stair from Tennyson Ave | 13.88 (DEM at the landing 13.8-13.9) | yes |
| none on the SE (court) face | the granite base is unbroken in Street View as far as the court's NE end | | | - |
| none on the SW (Tennyson Ave) end | stone and granite only | | | - |

The EH&S handbook's egress "between Life Science Annex and Langley Hall" is this door. The public way in is through
Langley Hall and Clapp Hall (the complex is linked inside).

**Stair from Tennyson Ave (modelled, in `LIFE_SCIENCE_ANNEX_ENTRANCE`):** 2.0 m wide along the NW face (v 599.6..601.6).
- Foot pad at 11.50, world about (-718.7, 147.5).
- Flight 1: 8 risers of 0.159 with 0.32 treads, from u -421.1.
- Landing at 12.77, u -418.9..-412.5.
- Flight 2: 7 risers of 0.159, from u -412.5.
- Upper landing at 13.88, u -410.6..-403.7, in front of the door.
- All risers are at most 0.16 m, so the collider is climbable. The stone threshold fills the 0.2 m door recess.
- Handrails on both sides of both flights and a short rail at the head of the stair are in
  `LIFE_SCIENCE_ANNEX_RAIL_DETAIL` (`cm_collide = 0`).

### Service-court intake kiosk (modelled, `F_FACADE_SE`)
A free-standing stone box 5 m off the SE face, at u -392.3..-387.8, v 567.6..571.2 (world centre about (-674.5, 146.3)):
- pale stone base up to 15.75;
- two grey louvre panels per face up to 17.12 (Street View shows two on the SW face);
- a flat metal cap at 17.30 (lidar 17.2-17.4).

It is the annex's air intake. It was one of the 12 "small flat" lidar-only cells, so adding it lowers that count. It
is outside the OSM footprint but belongs to the annex, so it is part of the model.

### Landscape hand-off
- Tennyson Ave sidewalk and the planting bed along the SW end and the S corner: ivy, clipped shrubs, and five black
  cast-iron lantern posts along the granite base, including one at the W corner by the stair foot.
- The concrete walk from Tennyson Ave NE through the service court between the annex and Clapp: two lantern posts,
  lawn on the Clapp side. At its NE end, steps with a centre rail climb to Langley / Crawford, about world (-668, 170).
- The lawn and trees NW of the stair, in the passage toward Langley's S wing.

### Materials (8, one primitive each after pack)
`MAT_CastStone`, `MAT_GraniteRed` (new: red granite base), `MAT_Glass`, `MAT_SpandrelGlass`, `MAT_DarkBronze`,
`MAT_MetalPanel` (screens, AHUs, upper panels, doors, rails, pipes), `MAT_RoofMembraneDark`, `MAT_MetalRoof`.
`MAT_Limestone` is no longer used: the massing walls are re-tinted.

### Collections
`LIFE_SCIENCE_ANNEX_FACADE_SE/SW/NW/NE` (skins, granite, copings, kiosk), `_ENTRANCE` (stair, landings,
threshold), `_ROOFS` (stacks, hatches, copings), `_WINDOW_DETAIL` (frames, transoms, spandrels, louvre blades,
pipes, ribs, door leaves detail; `cm_collide = 0`), `_RAIL_DETAIL` (`cm_collide = 0`).

### Result
- **4,424 triangles** (budget 60k), 8 materials, 34 objects. Shadow proxy 320 tris, collider 2,410 tris
  (`hero.mjs stats` ok).
- Lidar (`hero.mjs verify`):
  - `iou_lidar_tolerant` 0.775, up from 0.766: the intake kiosk now matches its lidar.
  - roof median 0.03, p95 0.50, bias -0.01, model-only cells **0**, lidar-only 349, model_max_z 40.55 (DSM 40.28).
  - The gate still fails on IoU only, for the reason in "Lidar fit" above: Langley Hall and trees.
  - `src/iou_audit.py` on the facaded model gives a masked annex-only IoU of **0.988**: 270 Langley, 68 tree and 11
    flat cells. The export pass needs `--accept-iou`.
- Street-level check renders in `renders/facades/`: `sv_sw.png`, `sv_court.png`, `sv_stair.png`, `air_se.png`,
  `air_nw.png`.

### Open after facades
- Floor heights (±0.3 m) and the per-floor mullion pattern are read from two Street View panos, and the strip count
  (14) on the SE face from one oblique pano. A face-on view of the court would confirm both.
- The NE end of the SE face is not clearly visible in Street View, so a service door there may be missing.
- Whether the mechanical storey's SE face is metal panel or pale stone (it is hidden behind the screen from the
  ground).
