# Warwick Plaza (`warwick_plaza`, OSM way/166507535): massing notes

5048 Fifth Avenue, Pittsburgh 15232 (Shadyside / Squirrel Hill North edge, south side of Fifth Ave, east of
Amberson Ave). Not CMU: **cmu:false**. A 1959 mid-century modern **co-operative apartment** building (real-estate
listings say "built 1959" and call it a co-op with ~2,400 sq ft three-bed units; unit numbers 101 and 306 mean three
residential floors). Architect not found. The OSM tags are building=apartments, name=Warwick Plaza, source=Bing.

Sources: apartments.com "Warwick Plaza" listing; Estately / Weichert / BHHS listings for 5048 Fifth Ave (#101, #306).
Imagery (reference only, not saved): Google Maps 3D obliques at headings 0 / 90 / 180 plus top-down, and Street View
(Sep 2026) from Fifth Ave at x 470 / 440 / 505 (headings 120-235).

Frame: Blender X = east, Y = north, Z = NAVD88 − 272 m. Script `src/massing.py` (re-runnable; rebuilds
`WARWICK_PLAZA_MASSING`, runs the lidar check, saves). Lidar tools: `src/fit.py`, `src/zstat.py`, `src/grid.py`,
`src/mask.py`, `src/iou_cells.py` (all read `src/_pts.npy`, a dump of the ref.json points).

## Plan and grids

Three parts:

| part | grid | outline (roof EAVE edges, measured) |
|---|---|---|
| W bar | A = rotated −6.0° (`u = x cos + y sin`, `v = −x sin + y cos`, TH −6) | N face v 315.79, W end u 421.75, S face v 296.72 |
| E bar | B = rotated +17.3° | N face v 114.71, E end u 553.25, S face v 95.60 |
| S wing (rear, uphill) | world axes, S face +5.2° | W face x 465.35 (notch face x 466.85 above y 242.35), S face y 234.33 @ x 466.5 → 235.55 @ x 480, E face x 487.5, step at y 244.15 back to x 485.05 → 484.55 at the E bar S face |

The Fifth Ave front bends ~23° at the kink (473.83, 267.73). Ring (world, CCW, = `RING` in massing.py):
(452.45, 269.98) NW, (450.46, 251.01) SW, (466.85, 249.29), (466.85, 242.35), (465.35, 242.35), (465.35, 234.23) wing SW,
(487.5, 236.23) wing SE, (487.5, 244.15), (485.05, 244.15), (484.55, 251.05), (499.79, 255.80) E bar SE,
(494.11, 274.04) NE, (473.83, 267.73) kink. The OSM outline agrees to ~0.3 m.

**All outline lines are roof-eave edges.** The roof is a thin flat slab with a white fascia that overhangs the brick
walls on every street side (Street View: a clear shadow line under the eave; estimate 0.4-0.6 m on the N front, less on
the ends). The facade pass should set the brick walls back from the massing outline by that overhang and keep the eave
slab at the outline. The massing volume is a single closed prism (`M_Main`, ground−1 m to 27.29) plus the eave band
(`M_Eave`, 27.29-27.74, `MAT_TrimWhite` sides).

## Heights

- Roof membrane z **27.74** (p50 27.72-27.77 on every part; the edge ring only +0.03-0.06 m, so no parapet, just a
  thin coping on the eave). Fascia depth ~0.45 m (`EAVE_T`).
- Ground: Fifth Ave sidewalk z ~15.3-15.6 at the N face; the site climbs south: ~16.5 under the canopy, ~17.5 at the
  W bar S face, 18.6-19.5 at the wing's S end (wooded hillside behind, Warwick Terrace above). Lowest DEM in the
  buffer 13.86 (NW, toward Amberson / the W drive), so `M_Main` starts at 12.86.
- Storeys (front): ground / lobby / garage storey from ~16.0 to the canopy level, then three residential floors under
  the roof. Canopy top 19.55 → floors 2-4 at roughly **19.9 / 22.5 / 25.0**, roof structure 27.3 (2.5-2.6 m
  floor-to-floor; tune against the window rows: in Street View each floor's window head sits just under the next
  spandrel). At the S wing the ground is ~3 m higher, so the rear has only the three residential floors above grade.

## Elevations (Street View Sep 2026)

- **Material:** tan-orange "Roman"-proportion brick (`MAT_BuffBrick`, set to (0.66, 0.46, 0.31)) on all walls,
  white painted eave fascia (`MAT_TrimWhite`), dark grey roof membrane with white seam outlines (`MAT_RoofMembraneDark`).
- **N front (Fifth Ave), both bars:** vertical window stacks between brick piers: each stack is a column of three
  windows (one per floor) with **sea-green / grey-green spandrel panels** (opaque glass or enamel: name it
  `*SpandrelGlass*`) between them, forming continuous green-and-glass strips from the canopy to the eave. The W bar
  front (≈21.5 m) has a solid brick end bay at the W corner, then ~3 wider stacks (paired sash windows); the E bar
  front (≈21 m) has ~6 narrower stacks and a solid brick end bay at the E corner. Windows are horizontal-sliding /
  awning units in thin light frames; some lower panes have white blinds.
- **Ground storey (N):** recessed behind the line of the upper walls and shaded by a long **cantilevered flat canopy**
  (`M_Canopy`, top 19.58, 0.30 thick, front edge 1.2 m beyond the eave, x 454 → 492 along the front; lidar top
  p50 19.55). Under it: brick planter walls (≈1-1.5 m) with shrubs, a dark glazed lobby, a recessed vehicle
  drop-off / drive-under area (cars parked under the canopy), a brick panel with projecting header pattern near the
  entrance, and **"WARWICK PLAZA"** in metal letters on the low brick wall west of the entrance (sign candidate,
  `SIGN_1`, text `WARWICK PLAZA`). Lidar shows a lower element at z ~18.9 at x 474-479, y 269-271 (canopy dip or
  entrance soffit) and the canopy appears to sweep up at its W end in the oblique view from the west.
- A low stone-capped retaining wall along the Fifth Ave sidewalk (≈0.6-0.9 m) with ivy beds behind it and a "5048"
  address plaque at the E driveway: landscaping, not part of this model.
- **W end:** brick end wall; small stacked balconies (concrete slabs) near the N corner; a driveway climbs from Fifth
  Ave along the W side toward the rear (lidar returns z 21 / 24-25 within 1 m W of the eave = balcony slabs).
- **E end:** brick end wall with **three stacked cantilevered concrete balconies** (white slab edges, dark green
  glass rails) toward the N corner, a **roll-up garage door** at the ground storey, and an "EXIT" driveway sloping
  down to Fifth Ave. Lidar sees slab returns at z 24-25 just beyond the E eave.
- **S side / wing:** hidden by the hillside woods in every view (lidar canopy to z 44 over the wing). Assume the same
  brick with window stacks; the wing's S end faces the slope.

## Roof elements (lidar + 3D imagery)

| object | x | y | top | notes |
|---|---|---|---|---|
| `M_ElevOverrun` | 474.5-479.6 | 249.3-252.9 | 32.64 | brick elevator overrun, a mast/antenna on top (imagery) |
| `M_Penthouse` | 476.0-479.6 | 252.9-260.2 | 30.13 | lower stair / machine penthouse attached to its N side |
| `M_UnitE1` | 479.6-481.1 | 253.8-258.2 | 29.05 | HVAC units E of the penthouse |
| `M_UnitE2` | 481.0-483.6 | 258.3-262.4 | 28.90 | condenser group (white outline patch around it in the imagery) |
| `M_UnitW` | 464.0-466.5 | 255.6-262.0 | 28.85 | condenser group on the W bar (white outline patch) |
| `M_UnitWing` | 476.5-481.0 | 245.6-246.6 | 28.50 | low unit/vent row on the wing roof |

A dark ponding patch on the E bar roof (about world (492, 262); the review corrected the earlier W bar guess) and small vents are visible in the imagery
(facade-pass detail). A ~0.8 m item at (485, 258.5) in the DSM is also unmodelled.

## Lidar check (`node scripts/hero.mjs verify warwick_plaza`)

- roof residual median 0.04 m, p95 0.19 m, bias −0.03 m (664 cells); **cells_model_only_beyond_1m = 0**.
- `iou_lidar_tolerant` 0.681 (gate waived with `--accept-iou`): 641 lidar-only cells, all vegetation. ~605 of them
  are canopy > 6 m above ground (the hillside woods covering the S wing edges and the W/E ends, Fifth Ave street
  trees N of the front); the remainder are low crown edges / shrubs with scattered returns. The low-returns scan
  (h 2-9 m) found no flat structure outside the ring. Re-run `src/iou_cells.py '<ring json>'` for the map.
- Triangles: 188 (massing only).

## Uncertainties

- Exact eave overhang and storey heights (no drawings found); check against the window rows in Street View.
- The wing's E face x (487.5 ± 0.3: trees) and its S face E of x 481 (extrapolated at 5.2°).
- The canopy outline and the shape of its W end (sweep up toward the W drive) and the 18.9 m element under it.
- Rear (S) facade composition, unseen.

## Facades (pass 2, `src/facades.py`)

Re-runnable after `massing.py` (which rebuilds `WARWICK_PLAZA_MASSING` from scratch; then re-run `facades.py`).
Evidence: Street View Sep 2026 on Fifth Ave, panos at about world (465, 288) headings 190 / 200 (frontal on the W
bar and the entrance), (455, 288) heading 165 (the whole front in one view), (475, 289) heading 160, (495, 291)
heading 225 and (510, 280) heading 235 (E end); lidar points (`src/_pts.npy`) for the canopy, hood and balconies.
Comparison renders: `renders/fac_sv165b.png`, `fac_sv190.png`, `fac_sv225.png`, `fac_entry.png`, `fac_eend.png`,
`fac_aerial_nw.png`, `fac_aerial_se.png`.

### Massing edits (made by facades.py, inside `WARWICK_PLAZA_MASSING`)

- `M_Main` is replaced by **`M_Upper`** (floors 2-4, z 19.58-27.29) and **`M_Base`** (ground storey, z 12.86-19.58).
  Brick walls sit behind the eave edge: **0.50 m on the Fifth Ave fronts, 0.35 m elsewhere** (`OH_F`, `OH_S`). The
  eave slab (`M_Eave`) stays on the lidar outline, so the roof check does not change.
- End-wall **balcony recesses** in `M_Upper`: 1.40 m behind the eave. W end over grid-A v 297.82-314.79, E end over
  grid-B v 96.60-111.91, with a 2.8 m brick pier at the NE corner (Street View).
- **Ground storey front** (`M_Base`), set back between the two brick end bays: 2.60 m behind the eave along the lobby
  walls, and 4.00 m at the drive-under (grid-A u > 437.5, grid-B u < 538.0). The end bays come down to the ground at
  the wall line.
- **`M_Canopy` rebuilt to the lidar extent.** Points at z 19.52-19.58 run from grid-A u 427.0 (5.25 m from the NW
  eave corner) through the kink to grid-B u 547.6 (5.65 m from the NE corner). The front edge is 1.10 m beyond the
  eave (lidar 1.0-1.2). Top 19.58, 0.30 thick. The massing pass had x 454-492, but its W end was low points near the
  NW corner (z 18.6-19.1, probably shrub or tree), and the end bays stop the canopy in Street View.
- **`M_CanopyHood`** is new: the lower porte-cochère hood at the kink, with the yellow clearance sign in Street View.
  The lidar top is 18.86-18.93, 2.0-2.5 m beyond the eave, at grid-A u 440-444 and grid-B u 529-534. Modelled with
  top 18.95, 0.40 thick, 2.45 m out, plus a riser up to the canopy soffit. Clearance over the drive is about 2.65 m.

### Elevations

- **Storeys:** FFL 19.60 / 22.25 / 24.90 (lidar balcony slabs at about 19.5 / 22.2 / 24.9), eave soffit 27.29.
  Windows run sill to head 20.05-21.70, 22.70-24.35 and 25.35-27.00.
- **Fifth Ave fronts** (`FACADE_N`): each bar has 4 window stacks (2.30 m, piers 1.85 m), starting 0.95 m from the
  kink, so the solid brick end bays come out 5.55 m (W) and 5.29 m (E) at the wall line. Each stack has sea-green
  spandrel panels (`MAT_SpandrelGlassSeaGreen`), one dark window per floor with a centre mullion and a transom, white
  sills, a head bar and light metal jambs 0.16 m proud. The mullions and jambs are in `MULLION_DETAIL`.
- **Ground storey under the canopy (W bar):** the glazed lobby storefront and double doors sit right beside the W end
  bay. Next to them are two panels of projecting header bricks (the cross pattern), and the **"WARWICK PLAZA"**
  letters (`SIGN_1`, brick-coloured panel, z 18.12-18.46) are near the E end of the wall. In Street View the letters
  are EAST of the cross panel and the door, not west as the massing notes guessed.
- **Ground storey under the canopy (E bar):** a single glazed door beside the E end bay, plus two header-pattern
  panels.
- **Canopy:** dark concrete with a white fascia lip.
- **W and E ends** (`FACADE_W`, `FACADE_E`): three stacked balconies on each end.
  - White slabs 0.22 m thick, reaching 0.70 m beyond the eave (lidar returns at grid-B u 553.3-554.0 along the whole
    E end, and grid-A u 420.5-421.0 along the W end).
  - Dark green glass rails (`MAT_GlassRailTeal`) with a metal top rail and posts, in `RAIL_DETAIL`
    (`cm_collide = 0`).
  - Sliding glass doors on the recess back wall.
  - E end only: a ribbed roll-up garage door (grid-B v 101.5-105.0, sill 15.75) on the EXIT drive.
- **Rear S faces and the wing** (`FACADE_S`): these can't be seen in any view, so 12 window stacks are *assumed*,
  centred on the W bar S face, the wing's W, S and E faces and the E bar S face. The short step faces are plain
  brick.
- **Roof** (`ROOFS`, `ROOF_DETAIL`):
  - White coping on the eave edge (+0.06 m, as the lidar edge ring shows).
  - White membrane outlines around the two condenser groups.
  - Fan grilles on the units, and six vent stacks placed off the 1 m lidar cell centres.
  - A 1.8 m mast on the elevator overrun (`model_max_z` 34.40), and the penthouse roof door.

### Entrances

| entrance | where (world) | faces | sill | notes |
|---|---|---|---|---|
| Main lobby | grid-A u 427.15-428.35 on the recessed W bar wall (about x 457.6-458.8, y 266.8) | N, onto the drive under the canopy | 15.49 (max DEM across the door, 0.3 m out) | narrow dark single-leaf door, 1.2 x 2.3 m, metal frame, 0.6 m concrete landing; reached from Fifth Ave by the W drive and the covered drive |
| E side door | grid-B u 546.35-547.45 on the recessed E bar wall (about x 488.9, y 269.7) | N, drive under the canopy | 15.44 | single glazed door |
| Garage (roll-up) | E end, grid-B v 101.5-105.0 (about x 497, y 262) | E, onto the EXIT drive | 15.75 | ribbed charcoal metal door |

No steps are needed: the drive under the canopy is at grade, and the terrain carries it.

### Landscape hand-off

- The low stone-capped retaining wall along the Fifth Ave sidewalk (0.6-0.9 m), and the ivy and shrub beds behind
  it.
- Brick planter walls (1-1.5 m) along the canopy edge between the beds and the covered drive (about y 270-274 in
  front of the W bar; x 456-490).
- The covered drive / drop-off lane under the canopy (grade ~15.3-16.2), the W drive up the W side, and the "EXIT"
  drive down to Fifth Ave at the E end with its "EXIT" and "5048 Entrance" signs.
- The brick steps and the black fence west of the W end, and the dark opening (garage or service) in the retaining
  wall there (about x 445-450, y 262-268).

### Uncertainties (facades)

- The recess depths of the ground storey (2.6 / 4.0 m) and the lobby glazing height. The soffit hides them, so the
  numbers are estimates from the visible soffit depth.
- The balcony spans along each end, especially the W end (seen only edge-on), and the width of the NE brick pier.
- The rear and wing window composition (assumed), and what is at the back of the drive-under (modelled as plain
  brick).
- The canopy's exact W end shape. The "sweep up" seen in an oblique view is not modelled.
- The hood's own yellow sign can't be read, so it is not modelled. (The "LOW CLEARANCE 9'3\"" sign in Street View is on the garage opening in the retaining wall W of the building, about (445-450, 262-268): landscape hand-off, not the hood.) `SIGN_1` has no style entry in
  `data/signs.json`, which is a shared file. The letters are individual metal letters on brick.

### Check

- `hero.mjs verify --accept-iou` gives ok, unchanged or better than the massing pass:
  - roof residual median 0.04 m, p95 0.19 m, bias −0.03 m (664 cells)
  - `cells_model_only_beyond_1m` 0
  - `iou_lidar_tolerant` 0.6912 (massing 0.6814), lidar-only cells 621 (massing 641), all trees, waived
  - `iou_lidar` 0.6201, `iou_osm` 0.9273
- `hero.mjs stats`: 4874 triangles, 22 objects, 8 materials. Shadow proxy 334 tris, collider 2052 tris.
- Backup of the .blend before this pass: `src/_prefacades.blend.bak`.

## Export pass (fixes after review)

`src/facades.py` now carries the review fixes (backup of the previous script: `src/facades_preexport.py.bak`, of the
.blend: `src/_preexport.blend.bak`). Lobby door narrowed to a 1.2 x 2.3 m single leaf; dark recessed band (18.58 to
the soffit) with a coping over the screen walls under the canopy; teal panels on a concrete kerb and a concrete column
at the back of the drive-under; lowered soffit widened to u_A 438 / u_B 537 under the canopy; one large header-brick
cross per bar; white solid balcony end returns; charcoal garage door; `SIGN_1` = "WARWICK PLAZA\n^5048" (panel
17.85-18.46); door sills from the max DEM across the door width; floor-2 windows dropped where the hillside rises
into them (4 stacks on the wing's S face). `SIGN_1` still needs a `data/signs.json` style at integrate (light raised
metal letters on brick).
