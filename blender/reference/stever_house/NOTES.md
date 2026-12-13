# Stever House: massing notes (pass 1)

OSM way/27591700, "Stever House", `building=residential`, `building:levels=5`, 1030 Morewood Ave. CMU first-year
residence hall between Morewood Gardens (south) and Mudge House (north), on the west side of Morewood Ave.
Completed 2003 as "New House" and renamed in 2008 for President H. Guyford Stever. Architect Bohlin Cywinski Jackson
(Pittsburgh); construction manager Rycon. 71,140 sq ft. First LEED-certified university residence hall in the US
(LEED Silver, 2003). The roof is Energy Star white PVC (about 82 % reflectance). CMU Housing tours list rooms on
floors 1-5. The first-floor lobby and lounge were refit in 2017 ("Stever House Re-Imagined"), interior only.

Sources (for the manifest):
- CMU Campus Design & Facility Development, Stever House: https://www.cmu.edu/cdfd/buildings/stever/index.html
- CMU Green Buildings, Stever House: https://www.cmu.edu/environment/campus-green-design/green-buildings/stever-house.html
- CMU Housing, Stever: https://cmu.edu/housing/our-communities/residences/stever.html
- Stever House Re-Imagined (2017): https://www.cmu.edu/housing/about-us/news/2017/stever-house-reimagined.html

Imagery: Google Street View (Sep 2023) from Morewood Ave SE of the building (headings 255-330), from the SW corner
(heading 10) and from the west service drive (heading 50), plus one 2D satellite top-down. The 3D-mode obliques
would not render: Chrome timed out on every 3D screenshot while the machine was loaded. **The facade pass should
redo the 8-heading 3D survey.**

## Frames

- World: X east, Y north, Z = NAVD88 - 272 m.
- **Grid M** (main bar), rotated **+2.2 deg** (CCW) from world: `u = x cos + y sin`, `v = -x sin + y cos`;
  `x = u cos - v sin`, `y = u sin + v cos`. u runs east (toward Morewood Ave), v north. The W and E roof edges fit
  at 2.05-2.31 deg (src/rotfit.py, residual p50 0.10-0.12 m).
- **Grid S** (SE wing at the Morewood corner), rotated **-12.2 deg** (CW). Its E wall fits at -11.8 deg and its
  S wall at -12.6 deg. The wing follows the street, not the bar.
- `src/frames.py S2M us vs` / `M2S u v` converts between them. `src/massing.py` has `M(u, v)` / `S(u, v)` -> world.
- Grade (DEM): **12.75** median. It is 12.5-13.0 on the E (Morewood) side and along most of the W side, falls to
  11.2-11.8 at the N end, and to **10.2-10.8 along the S face** (toward Morewood Gardens), with 10.7-11.5 at the
  SW corner. Walls start at `ground_min - 1.0`.

## Plan (grid M unless marked S)

| element | extent | roof / top | notes |
|---|---|---|---|
| bar, south half (`M_Bar_S`) | u 234.3-252.5, v 107.0-138.8 | 29.15 | W face u 234.3. E face u 252.5 only at the entrance court (v 122.5-128.5); further south the SE wing covers it |
| bar, north half (`M_Bar_N`) | u 236.2-254.85, v 128.5-164.25 | 29.15 | W face steps in 1.9 m at v 138.8. N face v 162.65 (u 236.2-242.3). Recessed N entry: face runs (242.6, 160.9) -> (246.8, 159.6). NE block reaches v 164.25 (u 246.8-254.85) |
| main parapet (`M_Para_*`) | 0.45 m on the W, E and NW-N edges | **29.80** | lidar bands 29.7-29.9 |
| SW brick stair tower (`M_SWTower`) | u 234.1-242.45, v 103.15-107.1 | deck 32.2, parapet 32.88 (0.5 m) | brick shaft from grade, light concrete base, narrow stair windows on the W face (Street View). A brick wall, `M_SWLink` (u 241.4-242.45, v 107-110.8, top 32.8), runs from it to the raised block |
| raised central block (`M_Raised`) | u 241.35-248.4, v 110.75-127.8 | monopitch **33.09 (W) -> 33.39 (E)**, slope 0.043 | 4 m above the main roof. Purpose unknown (mechanical / attic). Not readable in Street View |
| penthouse (`M_Penthouse`) | u 241.4-248.35, v 127.8-134.2 | monopitch 37.27 (W) -> 37.57 (E) | mechanical / elevator penthouse. The highest point is 37.6 (24.8 m above grade). A small box shows over the roofline from the west drive |
| E stair bay (`M_EBay`) | u 254.7-256.6, v 128.6-133.8 | 29.15, parapet ring 30.8 over u 250.5-256.6, v 128.4-133.8 | **dark glass / metal curtain-wall stair** on the Morewood elevation, just N of the entrance (Street View). Its top reads taller than the brick |
| NE parapets (`M_NE_Para_*`) | W side u 247.0-247.6 (v 158.4-164.25), N side v 163.65-164.25, E side u 254.25-254.85 (v 160.5-164.25) | 30.8 | raised parapet around the NE block |
| SE wing (`M_Wing`, grid S) | S u_s 211.4-217.95, v_s 163.15-181.4 | 29.2 | in M: S wall from (245.4, 105.5) to (251.6, 103.9); E wall to (254.15, 113.7) |
| SE wing tall parapets (S) | S edge v_s 163.15-164.25; W return u_s 211.4-212.6 (v_s 164.25-167.8); E edge u_s 216.95-217.95 at 31.8 with an inner band u_s 215.95-216.95 at 31.0 | **31.8** | 2.6 m above the wing roof: screen walls / brick frame |
| block W of the gable (`M_Wing_Block`, S) | u_s 211.9-215.0, v_s 174.0-181.6 | 31.8 | |
| **Tudor gable pavilion** (`M_Gable`, S) | u_s 215.0-220.6, v_s 173.3-178.3 | eaves 31.8, **ridge 34.35** along u_s at v_s 175.8 | steep (about 48 deg) gable facing **east onto Morewood Ave**, with a brick stepped/parapet gable end. Lidar profile across: 31.8 (v_s 173.5) -> 34.3 (175.6-176.0) -> 31.8 (178.0) |
| gable-end wall (`M_GableEnd`, S) | u_s 219.8-220.6 | peak **35.6** (finial / raised parapet gable) | returns 35.3-35.7 over u_s 219.5-220.6 |
| pavilion N part (`M_Pav_N`, S) | u_s 215.0-219.8, v_s 178.3-181.4 | 29.2 inside 31.8 parapets (E, N) | E face at u_s 219.8 here (the gable bay projects to 220.6) |
| main entrance (`M_Porch`, `M_Vestibule`, `M_Canopy`; entrance fix Dec 2026) | porch block between the wing's N wall and v 124.35, u 252.45-255.25, top 15.9. Vestibule u 252.45-256.0, v 124.35-128.55, glazed roof 16.25, storefront at u 256.0. Canopy u 255.5-258.1, v 124.35-128.75, 16.25-16.85 | 15.8-15.9 / none / 16.7-16.9 | see "Entrance fix" below. The old two-slab canopy (a 15.85 -> 16.85 slope and a slab reaching v 123.0-129.4) was wrong |

The OSM outline sits within about 1 m of the lidar walls. It misses the SW tower's full width (OSM S face v 104.1,
lidar 103.15) and draws the S-face notch deeper (OSM v 109, lidar 107.0).

## Levels

| level | z | above grade 12.75 | evidence |
|---|---|---|---|
| grade E / S | 12.8 / 10.3 | 0 / -2.5 | DEM |
| entrance canopy | 15.9-16.9 | 3.1-4.1 | lidar |
| main roof (white PVC) | **29.15** | 16.40 | p50 29.13-29.17 over the whole bar |
| main parapet | 29.80 | 17.05 | |
| SE wing roof / tall parapets | 29.2 / 31.8 | | |
| E bay + NE parapets | 30.8 | | |
| SW tower deck / parapet | 32.2 / 32.88 | | |
| raised block | 33.09-33.39 | | |
| gable eaves / ridge / finial | 31.8 / 34.35 / 35.6 | | |
| penthouse | 37.27-37.57 | 24.8 | |

Floors: five residential floors (CMU Housing: floors 1-5). 16.4 m from grade 12.75 to the roof gives about
3.0-3.1 m floor-to-floor, with a taller first floor of about 3.6-4.0 m (lounges, lobby). The west elevation in Street
View shows six rows of openings from the drive, so a **lower level is probably exposed where grade drops on the S
and SW (10.3)**. The facade pass should confirm this from Street View on the south walk and the west drive.

## Materials (Street View 2023)

- Walls: **red-brown brick** (`MAT_Brick`) on all elevations, laid in running bond. Punched windows in pairs with
  dark frames. Light cast-stone or concrete base course at grade (`MAT_CastStone` / `MAT_Concrete`).
- The SE corner Tudor gable pavilion: brick with a stepped/parapet gable and a stone coping and finial.
- E stair bay: dark glass and black metal curtain wall (`MAT_DarkPanel`, plus a glass material with `Glass` in its
  name in the facade pass).
- Ground floor of the SE wing (Morewood side): light-coloured base with large glazed openings (the lounge and lobby).
- Roofs: white PVC membrane (`MAT_RoofMembrane`). The steep gable reads dark (`MAT_Slate`; check the colour in the 3D
  survey).

## Entrances

1. **Main entrance**, E side off Morewood Ave, under the canopy in the court between the SE wing and the E stair
   bay (M u 252.5-258, v 122.5-129.4).
2. N entry in the recess on the N face (u 242.6-246.8, v 159.6-160.9), facing Mudge House.
3. Service door at the base of the SW brick tower (Street View from the SW corner, steel door and light).

## Lidar check (`node scripts/hero.mjs verify stever_house`)

`iou_lidar_tolerant` 0.8855, `roof_residual_median_abs` 0.01, `roof_residual_p95_abs` 0.29,
`cells_model_only_beyond_1m` **0**. The IoU gate is waived with `--accept-iou`. All 169 lidar-only cells are
vegetation. src/iou_dump.py + src/iou_cells.py classify them as 109 trees by in-cell spread, 15 low edges and 45
other. With a 3 m window, 165 of 169 have a raw z spread (p90 - p10) > 1 m. They are the young street trees on the
Morewood lawn (u 256-261, z 15-20), the crowns between Stever and Mudge (v 163-168, z 13-22), and shrubs along the W
side. The last 4 are wall-edge mixes and a lamp or small tree 5 m off the walls. Without trees and low edges the IoU is 0.967.
Triangles: 464 (`hero.mjs stats`); the shadow and collider proxies are 456 each.

## Uncertainties

- What the raised central block and the penthouse are (mechanical vs. a 6th-floor lounge). No windows were
  visible from the street.
- Whether the 31.8 bands on the SE wing are solid brick screen walls or a roof structure. The 3D survey should check.
- Gable roof material and colour, and the exact profile of the stepped gable end.
- The entrance vestibule's roof is taken to be glazing because the lidar has no returns over it; not seen in imagery.

## Scripts (src/)

- `massing.py`: re-runnable build + lidar check + save.
- `zgrid.py u0 u1 v0 v1 step [TH] [max|p50|min|n]`: z grid in a rotated frame (TH 2.2 = M, -12.2 = S).
- `prof.py u|v a0 a1 step c0 c1 [zlo]`: binned z percentiles (env TH).
- `lidar_probe.py`: raster / dsm / box / hist / edges / grid (env TH).
- `rotfit.py`: face-angle fits. `frames.py`: M <-> S conversion.
- `iou_dump.py` (Blender) + `iou_cells.py`: lidar-only cell attribution.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/stever_house.blend --python blender/reference/stever_house/src/facades.py`. It
re-execs massing.py (no save), rebuilds `STEVER_HOUSE_FACADE_{W,S,E,N}`, `STEVER_HOUSE_ROOFS` and
`STEVER_HOUSE_TRIM_DETAIL` (every detail object has `cm_collide = 0`), adds box UVs, runs the lidar check and saves. The
massing is never edited. Every wall gets a skin 0.15 m proud of its massing face with recessed openings (glass 0.04 m
proud of the massing face, so 0.11 m reveals).

### Evidence (viewed only, nothing saved)

- **Google 3D obliques, Dec 2026, headings 0 / 45 / 90 / 135 / 180 / 225 / 270 / 315.** This is the 8-heading
  survey the massing pass could not do. The camera sat 70 m out at 45 m altitude with a 62° tilt; Chrome held a
  render-lock slot for the whole session.
- **Street View, Nov 2020**, at the Morewood Ave / Morewood Pl corner, heading 265: the SE wing, gable, court and
  E stair bay.
- **Street View, Sep 2023**, on Morewood Ave north of the building, heading 215: the NE corner and the E face.

### Answers to the massing pass's open questions

- **Storeys:** 5 on every face: a light ground storey plus 4 brick storeys of single punched windows with dark
  green frames. The floor lines are modelled at 12.9 / 16.6 / 19.75 / 22.9 / 26.05.
- **Exposed lower level (S / SW):** not visible in the obliques. Trees cover the S walk, and the S half's W face
  shows only 5 rows. Not modelled; the walls run to grade on a concrete plinth.
- **Raised block and penthouse:** windowless dark grey metal boxes in every oblique, so they read as mechanical
  space, not a lounge. They are clad in `MAT_MetalPanelDark` with standing seams.
- **31.8 bands on the SE wing:** solid brick walls carried up past the wing roof. They have a light stone band at
  the roof line (29.2) and white copings.
- **Gable roof:** dark grey (`MAT_Slate` kept). The E gable end is a pointed brick parapet with a stone rake
  coping and a short finial. It has a tall narrow window in the gable and 3-lite windows below on every floor.

### What is modelled

- **W face, S half** (u 234.3): brick to grade, 10 window columns × 5 rows.
- **W face, N half** (u 236.2): white base storey, 7 columns × 5 rows. The 1.9 m step face between the halves is
  plain brick.
- **SW tower:** brick to the 32.88 parapet, with a white coping. Its W face has a column of stair half-landing
  slots, its S face a service door, and the part above the bar roof is skinned on the N side.
- **Bar S face between the tower and the wing:** full-height dark curtain wall.
- **SE wing:** brick over a white base, with the stone band at 28.85-29.1.
  - S face: 2 columns.
  - E face: 3 columns.
  - Gable bay: 3-lite windows, the gable window, rake coping and finial.
  - Pavilion N part: 1 column.
  - N face to the court: 1 column (floors 2-5).
- **Entrance court** (u 252.5): main entrance doors under the existing canopy, with a full-height dark curtain wall
  above.
- **Court N side:** brick, 1 column.
- **E stair bay:** a glazed slot (silver grid) with 5 silver fins 0.3 m proud, between brick piers. The bay's N and
  S sides are brick.
- **E face, N half:** white base, 8 columns.
- **NE corner block** (E face v 158.4-164.25 and N face): white panel to 30.8 with columns of narrow windows.
- **Recessed N entry:** dark curtain walls on the NE block's W return and on the recessed face, with entrance
  doors.
- **NW block N face:** white panel, 2 columns of narrow windows.
- **Copings:** cast-stone copings on every parapet. Floors 2-5 have cast-stone sills, and the white base has a
  cast-stone cap at 16.6.
- **Roofs:**
  - Metal cladding on the raised block and penthouse.
  - 2 condenser banks with fan tops on the wing roof.
  - A dark duct running N from the penthouse.
  - Small vents on the main roof and a hatch on the SW tower deck.
- **Signs:** none. No legible wording was found in the imagery. The E stair bay glass shows vertical graphics in the
  2020 Street View, but they could not be read.

### Checks

- `hero.mjs verify --accept-iou "<tree reason>"`: `iou_lidar_tolerant` 0.8925 (was 0.8855),
  `roof_residual_median_abs` 0.02, `roof_residual_p95_abs` 0.28, `cells_model_only_beyond_1m` 0,
  `cells_lidar_only_beyond_1m` 159, `model_max_z` 37.56 = `dsm_max` 37.56. `ok:true` with the waiver; the only
  `targets_missed` is the IoU target (trees).
- `hero.mjs stats`: 10,535 triangles in 105 objects and 14 materials. Shadow proxy 456 tris, collider 7,463. All
  checks pass.
- `blender/scripts/render_view.py` renders (EEVEE, eye about 1.6 m above grade) are in `renders/`:
  `sv2020_morewood.png` (matches the Nov 2020 pano), `sv2023_north.png` (Sep 2023 pano) and `west_drive.png`.

### Remaining uncertainties

- How far the white panel extends on the N end. The obliques show both N end faces white; the Sep 2023 pano shows
  brick W of the white NE corner.
- Exact window column counts on the E face N half (8) and the S half W face (10). Both are counted from obliques.
- The exposed lower level on the S side, still unconfirmed.

## Entrance fix (Dec 2026)

The in-app entrance read as two floating slabs over doors at the back of an open court with lawn in it. Raw 2024 lidar
(all classes, 0.5 m cells in grid M) and Street View Sep 2023 (Morewood Ave, headings 262-268 and 315) give:

- **Low porch block**: roof 15.8-15.9, flat, over u 252.5-255.2, v 122.4-124.4. The old 15.85 -> 16.85 slope was edge
  mixing with the canopy. Street View: a white one-storey block with a tan band over dark double doors facing east.
- **Canopy**: 16.7-16.9 over u 255.5-258.1, v 124.3-128.8. It stops at v 124.3 (ground 12.9-13.0 under v 123-124.2), so the
  old slab to v 123.0 stuck out past the porch. Thick tan fascia, one row of downlights in the soffit.
- **Main doors**: a dark-framed glass storefront (doors in the middle) under the canopy, about 1.5-2 m behind the
  fascia and nearly flush with the stair bay's white S pier (no pier return shows in the 262-heading pano). The model puts it at
  u 256.0. Behind it, u 252.5-255.5 v 125.5-128.5 has no returns at all, which reads as a glazed vestibule roof, not an
  open court. The old doors at u 252.5 are gone (inside the vestibule massing now).
- **Sill**: lidar ground 12.85-12.95 across the plaza and at the walls; the doors start at grade + 0.02. No steps or ramp.
- The paving, planters, raised bed, bike rack and lamps are in `data/landscape/morewood.json` (stever_* ids).

`verify` is unchanged (tolerant IoU 0.8926, roof median 0.01, 0 model-only cells); waiver kept.
