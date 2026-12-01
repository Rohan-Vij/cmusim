# Cyert Hall: massing notes (PASS 1, for the facade pass)

OSM way/27574718, slug `cyert_hall`, collection `CYERT_HALL` > `CYERT_HALL_MASSING`.
4910 Forbes Ave, on the south side of Forbes between Hamburg Hall (west) and Warner Hall (east). Purnell is
to the south-east and Gates/Hillman to the south.
Script: `src/massing.py` (re-runnable, saves the .blend). Checks: `src/verify.py` (lidar check plus a
tree split), `src/lidar_probe.py` (point probes in the building frame), `src/dsm_map.py` (DSM character map).

## Frame

The building grid is rotated: TH = -15.06 deg. In the frame G, u runs along the long axis (ESE) and v points
NNE toward Forbes:
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH` (the `W(u, v)` helper in `massing.py`).
All plan numbers below are G coordinates. The "north" facade faces Forbes (bearing about 15 deg). "West"
faces Hamburg Hall and "south" faces Gates/Hillman.

The OSM outline sits about 0.8 m east (+u) of the lidar. On the stepped Forbes front it also sits about 1 m
south (-v), so the bays in OSM are drawn about 1 m too shallow. The lidar edges are used everywhere.

## Published facts

- Completed in 1983. It was built as the University Computation Center (UCC) and is named for Richard Cyert,
  CMU president 1972-90. Today it holds Computing Services and the University Office of Admission. The Cyert
  computer cluster is in rooms 100A/B, and there is a floor-1 atrium (cmu.edu/computing).
- OSM tags: building:levels 2, roof:levels 0. Lidar and grade suggest 2 storeys plus a lower level on the east
  (Forbes / east-walk side). Toward the west the site falls away, adding a full basement/service level and a
  ~4 m masonry base under the west wing.
- I found no architect credit in the sources I checked. Search the CMU archives or the facilities space
  database if the facade pass needs one.

## Imagery survey (Street View 2017/2024, Google 3D obliques N and SW, top-down)

- **Envelope**: dark, reflective, grey-bronze glass curtain wall on every elevation above a plinth. Thin
  mullions run on a grid of about 1.5 m wide x 1.1 m tall lites, with no strong floor expression (only
  faint horizontal bands at the floor lines). The glass box corners are **radiused**: rounded vertical
  corners. The **top edges curve over into the roof**, a bullnose glass eave about 0.6-1.0 m radius. The
  lidar sees this curve as a 21.0-21.7 m rim on the outer metre of the 20.75 m low roofs.
- **Plinth**: on Forbes, a dark red-brown brick or stone plinth about 1.0-1.4 m tall under the glass. On the
  west (service) side, a tan **split-face concrete block** base about 4 m tall carries the glass. It has an
  overhead **garage door** (white, about 3.5 m wide) at the NW end of the west face, and a dark grey
  **louvred metal enclosure** (`M_SWEnclosure`) projects at the SW.
- **North / Forbes front**: a sawtooth of 5 glass bays. Each bay steps about 3 m north of its western
  neighbour and has its own rounded corners and curved top. A lawn with trees (street trees, not
  modelled) sits between the bays and the sidewalk.
- **NE corner**: the entrance from Forbes. Curved concrete steps and a ramp with steel railings rise along
  the east bay to a recessed entry under a flat canopy (`M_NECanopy`, lidar 16.3). A concrete retaining
  wall runs on the Warner side. The landscaping or facade pass should add the steps and ramp. Grade is
  about 12.4 at the sidewalk and 16.4 on the east walk behind.
- **South**: a low glass bay with a curved top edge (`M_SouthBayE`) sits in front of the taller core. A
  service drive / parking court and trees separate it from Gates/Hillman.
- **Roof**: grey ballasted membrane. The main roof carries two long, light-coloured skylight monitors
  (probably sloped glazing, which reads light in the top-down view), two square plant/stair boxes either
  side of them, and an HVAC unit with 4 exhaust fans to the south-east. Ductwork runs between them. The low
  roofs are plain membrane.

## Massing (lidar 2024 USGS QL1; G frame; z = NAVD88 - 272)

Grade runs from about 16.4 at the east side to about 8.3 at the NW corner. Forbes is about 12.4 at the NE
and 8.5 at the NW. Every volume's base = local DEM minimum - 1 m (custom property `ground` = that minimum).

| Object | u | v | top z | notes |
|---|---|---|---|---|
| `M_Main` | 122.3 to 169.3 (stepped plan) | north -33.8 / -31.2 / -25.0, south -53.6 / -56.4 / -62.6 | 24.90 | deck 24.85, parapet 25.1. Steps at u 131.6 (N and S), u 150.0 (N) and u 149.5 (S) |
| `M_WestWing` | 113.3 to 122.3 | -53.6 to -34.3 | 20.85 | about 12.5 m above the west grade: glass over a split-face base |
| `M_NorthBay1` | 122.3 to 131.6 | -33.8 to -30.7 | 20.78 | Forbes sawtooth bays, deck 20.75 |
| `M_NorthBay2` | 131.6 to 140.8 | -31.2 to -27.6 | 20.78 | |
| `M_NorthBay3` | 140.8 to 150.0 | -31.2 to -24.3 | 20.78 | |
| `M_NorthBay4` | 150.0 to 158.8 | -25.0 to -21.8 | 20.78 | |
| `M_NorthBay5` | 158.8 to 169.3 | -25.0 to -18.8 | 20.78 | the NE glass bay next to the entrance |
| `M_SouthBayW` | 122.3 to 131.6 | -56.7 to -53.6 | 20.78 | |
| `M_SouthBayE` | 140.3 to 149.5 | -62.6 to -56.4 | 20.78 | low south bay, curved top |
| `M_EastStrip` | 169.3 to 173.9 | -65.5 to -24.8 | 20.50 | deck 20.45, parapet 21.0. Only about 4 m above the east walk (16.4) |
| `M_NECanopy` | 169.3 to 174.3 | -24.8 to -19.8 | 15.85 to 16.35 slab | entry canopy over the NE entrance (not a solid) |
| `M_SWEnclosure` | 115.5 to 122.3 | -56.4 to -53.6 | 13.25 | louvred service box, about 2.5 m tall |
| `M_RoofBoxW` | 134.3 to 138.8 | -46.2 to -41.6 | 27.20 | |
| `M_SkylightMonitorW` | 142.3 to 145.9 | -50.2 to -40.8 | 26.95 | a 26.6 m bump continues at v -38.8 to -37.3 (vent or cap) |
| `M_SkylightMonitorE` | 149.8 to 153.3 | -50.2 to -37.8 | 27.15 | ends step down to 26.7-26.8 (sloped ends?) |
| `M_RoofBoxE` | 157.3 to 161.3 | -46.2 to -41.6 | 27.20 | |
| `M_HVAC` | 154.3 to 159.3 | -56.3 to -53.3 | 27.95 | 4 fans (top-down). A 25.7 pad sits on its west side |
| `M_EastMonitor` | 171.3 to 172.8 | -50.2 to -37.7 | 22.75 | on the east strip, 2.3 m tall. A small 23.5 m item sits at v -36 to -35 |

World coordinates of a few reference points (x, y):

| Point | G (u, v) | World (x, y) | Grade |
|---|---|---|---|
| West wing NW corner | (113.3, -34.3) | (100.5, -62.6) | 8.3 |
| West wing SW corner | (113.3, -53.6) | (95.5, -81.2) | 9.7 |
| Main NW | (122.3, -33.8) | (109.3, -64.4) | 10.3 |
| Bay 5 NE | (169.3, -18.8) | (158.6, -62.1) | 12.4 |
| East strip NE | (173.9, -24.8) | (161.5, -69.1) | 16.4 |
| East strip SE | (173.9, -65.5) | (150.9, -108.4) | 16.3 |
| Main SE | (169.3, -62.6) | (147.2, -104.4) | 16.1 |
| NE canopy centre | (171.8, -22.3) | (160.1, -66.2) | 12.8 |

## Floor heights (estimate for the facade pass)

- East-side entry level is about 16.4, matching the east walk. The NE Forbes entry steps up from 12.4.
  Upper floor about 20.6. The main roof deck at 24.85 gives two floors of about 4.2 m, which fits
  computer-centre floor-to-floor heights. The 20.45-20.75 low roofs line up with the upper floor level.
- On the Forbes front (grade 11.0-12.4) the glass bays run from about 12.5 to 20.75: a lower level plus the
  entry level.
- West wing (grade 8.3-9.7): split-face base 8.4 to about 12.5, then about 8 m of glass (two floors), roof
  20.85. The main core shows about 16 m of glass above the west grade.
- Glass module: about 1.5 m wide x 1.1 m tall, so about 4 lites per 4.2 m floor. Count them on Street View
  before committing.

## Verify (src/verify.py, `hero.mjs verify`)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.16, `cells_model_only_beyond_1m` 0,
`iou_osm` 0.93, `iou_lidar_tolerant` **0.826**: the IoU fails the 0.97 target.

All 476 lidar-only cells are within 6 m of the outline. 439 of them are tree crowns: their in-cell
point std is 0.7-2 m, against 0.02-0.03 m on the roofs. They are the Forbes street trees along the north
lawn, the trees NW of the west wing, the large tree south of `M_SouthBayW`, the trees south of the main
block, and the tree belt between the east strip and Warner Hall (u 174-186). The other 37 "smooth" cells
are scattered single cells inside those crowns. Without the vegetation cells, the tolerant IoU is
**0.984**. The other heroes have the same tree effect (Gates 0.88, Newell-Simon 0.86, Purnell 0.85).

## Uncertainties

- **NE canopy vs landing**: the 16.3 surface could be a raised landing at east-walk level instead of an
  overhead canopy. It is modelled as a slab so that people can pass under it. Check this against Street
  View at street level (eye 13.6) during the facade pass.
- **North-bay roof rim**: the 21.0-21.7 outer rim is read as the curved glass eave. It could also be a low
  parapet.
- **Skylight monitors**: the light colour in the top-down view suggests sloped glazing. The lidar tops are
  flat at 26.95 / 27.15, so they could also be flat-topped clerestories.
- **Footprint below the low roofs**: a lower level could be cut into the slope under parts of the north
  bays. The massing runs every volume down to grade.
- The 2017 south Street View is older than the 2024 imagery, so recheck the south bays and service court
  against a current view.

## Sources

- CMU campus building dates list (Cyert Hall 1983) and presidents-in-perpetuity list (Richard Cyert,
  1972-90), via search.
- CMU Computing Services lab page (Cyert Hall rooms 100A/B, floor-1 atrium):
  https://cmu.edu/computing/services/teach-learn/tes/computer-labs/locations/cyert-labs.html
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024) in `ref.json`.
- Google Street View (Nov 2024 Forbes; 2017 south) and Google Maps 3D: reference only, nothing saved.

## Facades (PASS 2)

Script: `src/facades.py` (re-runnable; it first re-runs `massing.py` without its save, so every run starts
from the pristine lidar massing, then rebuilds everything below and saves). Collections under `CYERT_HALL`:
`_FACADE_NORTH/EAST/SOUTH/WEST` (bases, bands, entrance, doors, sign), `_ROOFS` (eaves, skylight glazing,
louvres, fan rings), `_MULLION_DETAIL` (`cm_collide = 0`: mullions, storefront frame, louvre slats, monitor ribs).
`hero.mjs stats`: **27,752 tris**, 194 objects, 14 materials, shadow 872, collider 3,946; all checks pass.

### What the imagery shows (Street View: Forbes NE and NW Nov 2024, east strip from the NE Nov 2017, west door Nov 2020)

- Not a plain glass box: a **grey-framed curtain wall** of dark grey reflective lites about 1.5 m wide x 0.82 m
  tall (10 rows on the NE Forbes bay, 4 rows under the band on the east strip, so 5 rows per 4.1 m floor).
- **Rounded vertical corners are opaque grey metal columns** (not curved glass), and every roof edge is a
  **grey metal bullnose roll**. On the east/south faces of the low volumes a plain grey metal band about 1 m
  tall sits between the top glass row and the roll; on Forbes the glass grid runs up to the roll.
- **Base**: brown brick (darker taupe than "tan split-face"; the 2020 close-up shows coursed brick). Under
  the west wing it is a full service storey (grade 8.2 to 12.3) with a **roll-up service door** (about
  4.3 x 3.7 m) and a man door at the NW end of the west face. On Forbes it is a low plinth under the bays.
- **NE entrance**: a ramp and steps rise from the Forbes sidewalk along bay 5 to a recessed storefront under
  the flat canopy; light **CYERT HALL** letters run on the dark canopy fascia. The DEM under the canopy is
  12.9-13.5 while the lidar surface is 16.3, so the 16.3 surface **is a canopy** (soffit 15.85, about 2.9 m
  over the entry landing), which settles the pass-1 uncertainty.

### Modelled

- **Rounded corners** (R 0.8, 6 segments) on every exposed convex corner of the glass volumes. A corner counts
  as exposed when the diagonal point outside it is not inside an equal or taller volume. The massing meshes
  are rebuilt in place (same names, base, top and `ground`). Corner faces are `MAT_MetalPanelDark` above
  `MAT_BrickBrown` up to the local base height.
- **Curtain wall** on every exposed flat wall run. Runs come from 0.25 m samples tested against neighbouring
  volumes, so walls hidden behind lower volumes start at that volume's roof.
  - Vertical mullions: about 1.5 m bays, run length / round(L / 1.5). Horizontal transoms: on the global row
    lines 8.2 + k x 0.82, plus a sill transom. Both use shared meshes with Array modifiers.
  - `MAT_SpandrelGlass` rows just below the slabs at 12.3 / 16.4 / 20.5 (faint bands).
  - Top band under the eave: `MAT_SpandrelGlass` on Forbes, `MAT_MetalPanelDark` elsewhere.
  - `MAT_BrickBrown` base to the run's maximum grade + 0.4 (12.3 on the west wing).
- **Bullnose eaves**: a quarter-round roll swept along each exposed roof edge, 0.03 m proud of the wall.
  - Low ring: from 20.78, R 0.85, top 21.63. Lidar rim 21.0-21.7, so it is an eave and not a parapet.
  - Main core: from 24.5, R 0.6, top 25.1 (= lidar parapet).
  - East strip: from 20.45, R 0.55, top 21.0. West wing: from 20.85, R 0.85.
- **NE entrance**:
  - Storefront glass (`MAT_GlassEntry`) and frame on the east strip's north face, u 169.9-172.8, from 12.9
    to the 15.85 soffit, with a door transom at +2.4.
  - Dark fascia round the canopy, and a concrete wall on the Warner side.
  - `SIGN_1` with `text` = "CYERT HALL" on the canopy's north fascia.
- **West**: roll-up door (v -36.95 to -41.25, 3.7 m) and man door (v -35.55 to -36.55, 2.2 m) at grade 8.16.
- **SW enclosure**: horizontal louvre slats every 0.15 m on its south and west faces.
- **Roof**:
  - Skylight monitors get light `MAT_SkylightGlass` sides and a glazed top, with ribs every 1.2 m.
  - Roof boxes get a louvre panel (south face) and a door (north face).
  - The east monitor gets louvre bands. Four flat fan rings sit on the HVAC unit.
  - A duct run was tried and removed: the lidar shows nothing above the deck where it would be.

### Verify (no regression)

`iou_lidar_tolerant` 0.8297 (massing 0.826), `roof_residual_median_abs` 0.03, `p95` 0.16,
`cells_model_only_beyond_1m` 0, `iou_osm` 0.926. Excluding the 431 rough tree-crown cells, the IoU is
**0.985**. `hero.mjs verify` still exits non-zero on the 0.97 IoU target, for the tree reason given under
massing.

### Street-level comparisons (render_view.py WORKBENCH, eye = DEM + 1.6 at the pano positions)

| View | Pano (local x, y) | Heading | Result |
|---|---|---|---|
| Forbes NE | (152.9, -45.2) | 200 | Sawtooth of 5 bays with rounded grey corners, about 10 rows on bay 5, and the canopy at the left. Matches. |
| Forbes NW | (103.7, -47.4) | 135 | West wing on a brick base with a grey corner column, and the bays receding. Matches. |
| East strip from NE (2017) | (168.9, -69.2) | 235 | Low glass rows, a grey band and the bullnose roll, with the core's glass and roll behind. Matches. |
| West service door | (95.3, -63.4) | 100 | Corner column, man door and roll-up door in the brick base, glass grid above. Matches. |

### Open items for review

- The bay columns were counted on the Forbes NE bay only (6 bays of about 1.5 m vs 6-7 in the photo); other
  faces use the same module.
- The ramp, steps and railings at the NE entrance belong to landscaping. They are not modelled here.
- The south service-court faces were not seen in current imagery (the only south pano is from 2017, and the
  "south" pass-1 note was really this east-strip view). They get the same curtain-wall rules.
- The top of the skylight monitors is modelled as glazing from the light top-down colour. It could be
  light metal.
