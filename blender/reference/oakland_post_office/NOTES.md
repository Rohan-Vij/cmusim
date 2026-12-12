# Oakland Post Office (`oakland_post_office`, OSM way/535897424): massing notes for the facade pass

USPS **Oakland Station**, 345-347 S Bouquet Street, Oakland (OSM: `amenity=post_office`, `building=public`,
`building:levels=2`, `roof:shape=flat`, addr 347 S Bouquet St, operator USPS). **Not CMU (cmu:false).**
The task notes placed it near Forbes Ave / Schenley Plaza. That is wrong: the building is **not on Forbes**. It
stands on the NE side of **S Bouquet St** between Pier St / Bates St (SE) and **Joncaire St** (N tip), with Yarrow Way
along its NE side. The Google Maps label "United States Postal Service" and the Street View address cards
(345 / 352 S Bouquet St) confirm the location. Year built and architect were not found. The front reads as a
mid-century (1950s-60s) federal post office.

Sources: OSM tags; USPS location page (tools.usps.com/locations/details/1375794, from the OSM `website` tag).
Visual reference, not saved: Google Maps 3D obliques from 8 headings plus top-down. Street View on S Bouquet St
(345 S Bouquet, Nov 2022; 352 S Bouquet and 3898 Bates St, Mar 2025) and on Joncaire St (344 Joncaire, Mar 2025).

## Frame

Grid G is rotated +53.4 deg from world (`src/frame.py`): `x = u cos - v sin`, `y = u sin + v cos`.
u runs NE (S Bouquet St -> Yarrow Way). v runs NW (the truck lot / Bates St end -> the Joncaire St end). The
Bouquet St face lies at u = const and every rectangular edge holds to +-0.15 m in this frame (`src/fit_edges.py`).
`src/massing.py` has `G()` / `rectG()`. Every number below is in G unless it is marked world.

| Line | G | Measured |
|---|---|---|
| Bouquet St face (front block SW wall) | u = -813.85 | strip-roof min u per 2 m slice -813.71..-814.01 |
| front block rear wall / step to the lower roof | u = -803.80 | front deck max u -803.9..-804.1, lower roof min u -803.2..-803.6 |
| NW face (party wall with 343 S Bouquet, then the Joncaire-side lot) | v = 177.75 | 177.4..177.9 on both roofs |
| front block SE end wall | v = 150.10 | 150.0..150.4 |
| work-room SE wall (behind the dock canopy) | v = 151.05 for u <= -790.5, v = 150.0 beyond | 150.96..151.3 / rows at 150.0-150.5 |
| NE face (Yarrow Way) | u = -782.80 + 0.68 (v - 151) | last flat-roof cell per 0.5 m row (`src/ne_scan.py`); trees overhang it |
| Joncaire St tip (chamfer) | u = -768.75 - 0.75 (v - 175) | rows v 175-177 |
| dock canopy | SE edge v 142.65, W edge u -808.30, NE edge u = -794.90 + 0.69 (v - 142.65) | z 1.8-2.4 returns |

World corners:

| Corner | G | World (x, y) |
|---|---|---|
| front S (Bouquet x SE end) | -813.85, 150.10 | (-605.74, -563.88) |
| front W (Bouquet x NW face) | -813.85, 177.75 | (-627.94, -547.39) |
| step x NW face | -803.80, 177.75 | (-621.95, -539.33) |
| step x work-room SE wall | -803.80, 151.05 | (-600.51, -555.24) |
| work-room SE jog | -790.50, 151.05 / 150.0 | (-592.58, -544.57) |
| work-room E corner | -783.48, 150.00 | (-587.55, -539.56) |
| NE face x tip | -767.56, 173.41 | (-596.85, -512.82) |
| tip x NW face | -770.81, 177.75 | (-602.28, -512.84) |
| canopy S / E / NE end | (-808.30, 142.65) / (-794.90, 142.65) / (-789.79, 150.0) | (-596.45, -563.87) / (-588.46, -553.11) / (-591.32, -544.62) |

The OSM outline is about 0.7 m inside the real Bouquet face. It puts the canopy's SE edge 1.4 m too far NW and
leaves out the canopy's W 1.2 m. The model follows the lidar.

## Volumes (`OAKLAND_POST_OFFICE_MASSING`, 20 objects, 268 tris)

- `M_Front` (MAT_Stucco walls, dark roof): the **two-storey front block** on S Bouquet St, u -813.85..-803.80
  (10.05 m deep), v 150.10..177.75 (27.65 m long). Deck **4.43** (4.35-4.56). `M_Front_ParapetSW/NW/SE` are 0.30 m
  wide to **4.75** (4.71-4.79) on the street, NW and SE sides. There is **no parapet on the rear** (u -803.8) edge:
  the deck simply ends above the 3.25 m step wall down to the work-room roof.
- `M_FrontUnit1..5` (MAT_MetalPanel): rooftop units on the front deck (`src/roof_blobs.py`). Tops 5.33, 6.15, 6.20,
  5.20 and 5.40. Units 2 and 3 are the ~1.7 m air handlers seen in the 3D view.
- `M_Main` (MAT_PaintedMasonry walls, dark roof): the **work-room block** behind, a 7-sided plan. It is **lower**
  than the front block: deck **1.18** (1.12-1.25). `M_Main_ParapetNW`, `M_Main_ParapetNE` and `M_Main_ParapetTip`
  are 0.30 m to **1.52** (1.37-1.60). The SE (dock) edge has no parapet (1.18-1.29).
- `M_MainUnit` (MAT_MetalPanel): the rooftop unit at u -794.1..-788.6, v 162.05..164.55, top **2.65** (stepped
  2.1-2.7). In the top-down view it sits in a darker checkerboard of roof patches (texture, not geometry). Small
  vents stand 0.4 m high at about (u -790.6, v 168), (-784.1, 168.3) and (-769.9, 170): facade-pass detail.
- `M_Canopy` (MAT_TrimDark fascia, dark roof): the **open loading-dock canopy**. It is a flat slab with the roof at
  **2.03** (1.99-2.07) and the soffit at **1.40** (~4.3 m over the lot at -2.9; assumed from the box trucks that
  back under it). It hangs off the SE walls of both blocks: v 142.65 to the walls (150.10 at the front block,
  151.05 / 150.0 at the work room), from u -808.30 to the diagonal NE edge.
- `M_CanopyPost1..5` (MAT_TrimDark, 0.25 m): steel posts along the SE edge (u -807.9, -803.4, -798.9, -795.2) plus
  one near the NE edge at v 148. In Street View (Bates St, Mar 2025) there is a row of thin dark posts on the lot
  side, but the spacing is not certain. The facade pass may re-space them, keeping a clear drive under the canopy.

Every wall volume runs down to `ground_min - 1` (-7.8 for the front block, -15.5 for the work room). The terrain
hides what lies below grade.

## Ground, floors

- **S Bouquet St** sidewalk along the face: -3.06 at the SE end (v 150) falling to -3.81 at the NW end (v 177).
  The lobby floor is about -2.9 (the public door near the SE end is about level with the sidewalk).
- The **truck lot** under and SE of the canopy is level at -2.85..-2.95. At the canopy's NE end it drops over a
  retaining edge to -4.6 / -7.4 (Yarrow Way slope).
- The **NE side (Yarrow Way)** falls from -9.1 (SE end) to -14.3 (near the tip). The **NW side** (the lot behind the
  Joncaire St row houses) falls from -4.2 at the front block to -14.3 at the tip. The **Joncaire tip** is at -14.7.
- The front block has two storeys of ~3.65 m: lobby -2.9, second floor ~+0.75, roof 4.43. The upper windows sit
  ~4.6-6 m above the sidewalk.
- The work room is one tall storey at Bouquet level (floor ~-2.9, roof 1.18). On the slope below it there are 1-2
  lower levels (mail handling / garage): the Joncaire tip wall stands ~16 m tall (-14.7 to 1.5) with a vehicle
  door at its base. Its internal floors are unknown. Treat them as two lower storeys of ~5.9 m for window rows.

## Elevations (for the facade pass)

- **SW / S Bouquet St (main, public face)**, front block, u = -813.85. Smooth painted render / stucco in light
  grey-beige (`MAT_Stucco`) with a slightly darker grey horizontal band at second-floor sill level (~z +0.9).
  The parapet coping is plain and flush.
  - **Upper floor:** a regular row of ~11-12 single punched windows (~1.2 m wide x 1.4 m tall, dark frames, plain
    sills) spaced evenly over the whole length, heads ~1.2 m under the parapet.
  - **Ground floor, NW to SE:** two pairs of **blue steel double doors** with transoms (service / PO box access)
    near the NW end (v ~170-176). Then a dark aluminium storefront window pair and two plain windows (v ~163-169).
    A small square **grey plaque / emblem panel** at v ~164 sits just above door-head height. Three or four
    **glass-block window panels** (v ~152-161) follow. The **main public entrance** is a single aluminium-and-glass
    door with a sidelight / transom near the SE end, **v ~154.5, world about (-609.3, -561.3)**, with a wall lamp
    over it and the blue USPS collection boxes on the sidewalk beside it. A **dark brown service door** sits
    nearest the SE corner (v ~151.5), in a recessed darker grey wall panel.
  - **Lettering** (real wording, raised metal letters in three lines on the band above the ground-floor openings,
    centred about **v 159, world (-612.9, -558.6)**, ~5 m wide):
    `UNITED STATES POST OFFICE` / `OAKLAND STATION` / `PITTSBURGH PENNSYLVANIA`. Use a `SIGN_` panel with
    `text` = those three lines (no fake letters).
  - The overhead power lines and a utility pole run close along this face (lidar returns 2 m out at z ~2): street
    furniture, not the model.
- **SE end of the front block (truck lot / Bates St side)**, v = 150.10. Same light grey render, with a grey
  lower dado. It reads as blank in the Mar 2025 pano. A **flagpole** (US flag + POW/MIA
  flag) rises ~7 m from the roof at the S corner, **about (u -812.5, v 151.0), world (-605.7, -562.3)**. A
  blue-fenced dumpster enclosure stands at grade between the sidewalk and the canopy (landscape, not model).
- **Dock (under the canopy)**, work-room SE wall v 151.05 / 150.0 and the front block's SE wall behind
  u -808.3..-803.8. Light grey painted wall with **loading-dock doors** (overhead doors / dock openings,
  3-4 bays) facing the lot, and dark shadow under the canopy. The canopy has a deep dark-grey steel fascia (~0.6 m)
  and a flat dark roof.
- **NW face** (party wall with 343 S Bouquet for the front block, then exposed over the lower lot), v = 177.75.
  **White-painted brick** (`MAT_PaintedMasonry`), almost blank. It holds a few small high windows in the work-room
  part, rising to ~16 m tall at the Joncaire end. Ivy grows over the lower part near the tip.
- **Joncaire St tip** (the chamfer face between NE x tip and tip x NW face, ~5.4 m wide). White-painted brick with
  a brick-lined **garage door** (~3 m wide x 3 m tall, rusted steel lintel) at grade (-14.7), **about
  (u -769.2, v 175.6), world (-599.6, -512.8)**. The face above is blank.
- **NE face (Yarrow Way)**. White / light grey painted masonry, 10-14 m tall. Trees hide most of it; only a few small
  windows show in the oblique. Treat it as utilitarian.
- **Roof**: dark grey membrane on both decks. The front-block parapet coping is the render colour.

## Lidar check (`node scripts/hero.mjs verify oakland_post_office`)

Roof residual median **0.04 m**, p95 **0.16 m**, 0 model-only cells, iou_osm 0.92. `iou_lidar_tolerant` is **0.79**,
which fails the 0.95 gate. All 358 lidar-only cells lie outside the building: `src/classify_cells.py` re-creates the
verify masks exactly (0.7898) and checks every cell against the raw points (`renders/iou_cells.png`):

- 83 are inside / within 1.5 m of the neighbour **343 S Bouquet** (way/535897328, roof 3.0, sharing the NW wall of
  the front block) and other neighbour rings.
- 184 are multi-return **tree crowns** (z spread > 1.2 m): the woods along Yarrow Way (NE), the Joncaire slope (N)
  and the street trees.
- 91 are smooth / DSM-only: 21 are the overhead wires and pole along the Bouquet face, 16 are the parked box trucks
  and LLVs in the lot and at the canopy's NE end, 25 + 25 + 4 are vegetation on the Joncaire and Yarrow Way slopes
  (z -8..-2 over ground at -14..-9, beyond the walls).

With the neighbour and tree-crown cells masked, the tolerant IoU is **0.937**. The rest is wires, vehicles and
single-surface vegetation. The export pass will need `--accept-iou` with that reason.

## Uncertainties

- Canopy soffit height (1.40) and post layout: assumed from the trucks and one oblique street photo.
- The lower-level floor heights of the work room and the windows on the NE face (under trees).
- Door and window positions along the Bouquet face are estimated from two panos (+-1 m). Re-check them in Street
  View at 345 S Bouquet (Nov 2022) when placing them.
- No date or architect was found. The style is mid-century federal.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/oakland_post_office.blend --python blender/reference/oakland_post_office/src/facades.py`.
It re-execs `massing.py` (no verify, no save), rebuilds `M_Front` / `M_Main` inset by 0.30 m (the parapet width)
behind every wall that has openings, and puts wall slabs on the measured wall lines with full-depth reveals. The front
block's NW party wall and its rear step wall stay on the line. The massing is still closed and is still the shadow
source. 2,678 tris, 51 objects, 8 materials: `MAT_Stucco`, `MAT_PaintedMasonry`, `MAT_RoofMembraneDark`,
`MAT_MetalPanel`, `MAT_TrimDark` from massing, plus `MAT_Glass`, `MAT_GlassBlock` and `MAT_DoorBlue`. That is the full
8-material budget, so the grey lower band and dado are relief, not a ninth colour.

Imagery (reference only, nothing saved), inside a render-lock burst:
- Street View 345 S Bouquet, Nov 2022: the head-on pano opposite the face. A face parallel to the image maps
  linearly, at 31.7 px/m along v; heights are scaled between the parapet top (4.75) and the sidewalk.
- Street View 362 S Bouquet, Mar 2025: the SE end, flagpole, dock canopy, posts and knee braces.
- Street View 344 Joncaire St, Mar 2025: the tip garage door and the high NW windows.

Wide comparison renders are in `renders/facades/`: `sv_bouquet_wide`, `sv_se`, `sv_tip` (eye 1.6 m over
`REF_terrain` at the pano spots), plus `aerial_sw` and `aerial_ne`.

**S Bouquet St face**, s = 177.75 - v:
- **Upper floor (sill 2.17, head 3.33):** windows at v 176.05, 173.65, 170.78, 168.42, 166.05, 163.75, 160.51 and
  158.39. They are 0.85 m double-hung with a meeting rail at 2.75 and dark frames. A two-light window 1.70 m wide is
  at v 156.06. Glass-block panels 0.95 m wide are at v 153.60 and 151.58.
- **Ground floor (heads -0.11, window sills -1.57), NW to SE:**
  - a blue single door at v 176.85 (1.05 m) and a blue double door at v 175.20 (1.90 m), both with transom glass from -1.02, and a lamp
  - a window at v 172.99 (1.13 m) and a two-light storefront at v 170.18 (3.20 m)
  - glass-block panels at v 165.93 (1.64), 161.17 (1.07), 158.93 (1.64) and 156.50 (1.07)
  - the aluminium-and-glass public door at v 155.09, with transom from -0.56 and a lamp
  - the SE corner bay, v 153.5..150.4, recessed 0.30 m up to 0.41, with a blue double door at v 151.96 and a soffit lamp
- **Lettering and plaque:** `SIGN_1` (MAT_Stucco, flush) spans v 166.75..160.30 at z 0.04..1.05 and carries the three
  lines `UNITED STATES POST OFFICE` / `OAKLAND STATION` / `PITTSBURGH PENNSYLVANIA`. The pano puts its centre at
  v 163.5, not the massing estimate of 159. `SIGN_2` is the round emblem plaque at v 168.95..168.0, z 0.12..0.98, with
  a note only.
- **Relief:** a drip line at 1.10-1.20 where the lighter upper render meets the grey lower band (it wraps the S corner
  to the canopy), a frieze line at 3.52-3.58, and a coping lip at the parapet.
- **For the integrate step:** the real letters are raised, silver-white metal on the grey band. A `data/signs.json`
  entry with `effect: raised` and a light colour would match. The lane does not edit shared files.

**SE end of the front block:** a render dado (0.03 proud, up to 0.41) as far as the canopy, and a steel service door
at u -806.55 under the canopy (EST, not seen directly).

**Dock (work-room SE wall under the canopy):** three at-grade sectional overhead doors, 3.0 x 3.2 m, at
u -801.4 / -797.15 / -792.9, with vision lites, lamps and steel jamb guards. Sills are -2.87, -2.85 and -3.21; the lot
falls toward the NE end. The jog and the work-room walls carry a closed upstand from the deck (1.18) to the canopy
soffit (1.40).

**Canopy:** steel beams under the soffit at each post, two knee braces per post along the SE fascia (Street View
2025), and three soffit lights. The posts are still the massing posts.

**NE (Yarrow Way) and NW faces:** white-painted brick with a row of small high clerestory windows (0.75 x 1.10,
z -1.30..-0.20, meeting rail): 5 on the NE face and 6 on the NW face at u -774..-799. The rest is blank. Lower-level
windows are unknown: the NW face is blank with ivy in the 2025 pano, and the NE face is hidden by trees.

**Joncaire tip:** a sectional garage door 3.0 x 3.0 m at grade (-14.46), recessed 0.30 m, with a rusted steel lintel
(MAT_TrimDark, 3.4 m) and a wall lamp over it.

**Roof:** a flagpole (8-sided, to 11.2) with a base plate at the S corner, world (-605.66, -562.26). The US and
POW/MIA flags are not modelled: they would need a ninth material. Three small vents on the work-room deck and a roof
hatch on the front deck (EST).

### Entrances

| Entrance | Faces | World (x, y) | Sill | Grade 1.5 m out |
|---|---|---|---|---|
| Public door (main), aluminium and glass, transom, lamp | S Bouquet St sidewalk | (-609.75, -560.90) | -3.04 | -3.10 |
| Blue double door in the recessed SE corner bay (staff / PO box service) | S Bouquet St sidewalk | (-607.23, -562.77) | -3.01 | -3.06 |
| Blue double door with transom | S Bouquet St sidewalk (NW end) | (-625.89, -548.91) | -3.68 | -3.74 |
| Blue single door with transom | S Bouquet St sidewalk (NW end) | (-627.22, -547.93) | -3.72 | -3.76 |
| Steel service door (EST) | truck lot, under the canopy | (-601.39, -558.02) | -2.94 | -2.95 |
| Loading dock, 3 overhead doors | truck lot, under the canopy | (-599.08, -553.32), (-596.55, -549.91), (-594.01, -546.49) | -2.87 / -2.85 / -3.21 | lot |
| Garage door | Joncaire St (tip) | (-599.57, -512.83) | -14.46 | -14.66 |

Every door is at grade with no steps (the sidewalk is within 0.06 m of each Bouquet sill), and each recess is
walkable up to the door leaf.

### Landscape hand-off

- The S Bouquet St sidewalk along the whole face, about -3.0 (SE) to -3.8 (NW), and the curb.
- The blue USPS collection boxes on the sidewalk beside the public door and the recessed bay, about (-609.4, -562.6).
- The truck lot under and SE of the canopy (asphalt, about -2.9), its curb cut from S Bouquet St, and the retaining
  edge and guard rail at the NE end of the lot (the drop to Yarrow Way).
- The blue-fenced dumpster enclosure between the sidewalk and the canopy, about (-601.35, -564.84).
- The utility poles and overhead wires along the Bouquet face (street furniture, also lidar-only IoU cells).
- The Joncaire St apron in front of the garage door, about (-599.6, -511) at -14.5. Also the ivy on the lower NW wall
  near the tip, and the woods on the Yarrow Way slope.

### Verify after the facade pass

`node scripts/hero.mjs verify oakland_post_office`:

| Metric | Massing pass | After facades |
|---|---|---|
| iou_lidar_tolerant | 0.7898 | 0.7915 |
| iou_lidar | 0.7099 | 0.7129 |
| iou_osm | 0.9216 | 0.921 |
| roof residual median / p95 | 0.04 / 0.16 | 0.04 / 0.16 |
| cells_model_only_beyond_1m | 0 | 0 |

There is no regression. The IoU gate miss is unchanged (neighbour, trees, wires, trucks; see the lidar check above),
so the export pass still needs `--accept-iou`. model_max_z is now 11.36 because of the flagpole, a thin pole the
lidar does not resolve. `hero.mjs stats` passes: 2,678 tris, SHADOW 268/3000, COLLIDER 1,664/16,000, glass naming
and signs ok.

### Remaining uncertainties (facades)

- The SE-end service door, the lower-level windows on the NE / NW faces, and the dock door count and sizes are not
  seen directly.
- Ground-floor heights are scaled from one pano (+-0.3 m).
- The S-end upper glass-block bays read as glass block in 2022; the 2025 pano is too coarse to confirm them.
- The diagonal coping seen at the rear of the SE end wall (2025 pano) is not modelled. The massing keeps the lidar
  parapet.
