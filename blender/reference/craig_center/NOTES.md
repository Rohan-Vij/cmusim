# Craig Center (Berry Fresh II) (`craig_center`, OSM way/543159680)

Not a CMU building. OSM tags only `addr 311 South Craig Street, building=commercial`. The way covers the whole east
side of S Craig St between Winthrop St (N) and the lot N of Filmore St: a cluster of joined buildings. The user asked
for "the Berry Fresh near CMU campus": Berry Fresh II (self-serve frozen yogurt, opened Feb 2026 in the former Little
Asia space, Google place pin 40.4454709, -79.9485601) is the one-storey unit at the back of the courtyard
("301-303-305 South Craig Street" on the Craig Center post sign, "301 / 305" on its sidelight).

Scripts (all re-runnable, run from the worktree root):
- `src/massing.py`: rebuilds `CRAIG_CENTER_MASSING`, runs the lidar check, saves.
- `src/facades.py`: re-execs massing.py, rebuilds every other child collection, box UVs, lidar check, saves.
- `src/ana.py`: lidar helpers in grid G (`zs()`, `edge()`, `grid()`); `_pts.npy` is regenerated from ref.json.
- `src/iou_dump.py` (Blender, never saves) + `src/iou_cells.py` (plain python + numpy): verify's lidar-only cells
  classified by raw points (neighbour outline, tree roughness, pergola, sidewalk furniture).

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m. Ground: Craig St sidewalk 5.7-6.0, courtyard 5.65-5.75, Winthrop St
  falls from 5.56 (Craig corner) to 4.4 (E end).
- Grid G = the S Craig St grid, rotated +5.05 deg CCW (every OSM edge is within 0.15 deg of it):
  `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`. u runs east (away from
  Craig St), v north (toward Winthrop St). v is about world y + 23. All coordinates below are G unless marked world.
- Compass: the Craig St fronts face bearing 265 (G -u); Winthrop faces bearing 355 (G +v).

## Parts (S to N), massing objects and lidar numbers

| Part | Object(s) | G box / ring | Top (Z) | Notes |
|---|---|---|---|---|
| S row "313 S Craig" ("Craig Square Shops" / Craig Center 311) | `M_RowS` | u -261.3 .. -251.9, v 60.7 .. 84.4 | cornice 13.45, mansard to flat top 16.17 | front wall = OSM (wall-face points to z 8.5 at -261.3); cornice band raw points out to -262.0; mansard inset 1.7 (W) / 0.8 (S); flat top p50 16.2 (n 1151). S wall at v 60.7 (wall-face points, OSM 62.41 is 1.7 m short) |
| its rear ell | `M_RowS_Rear`, `M_RowS_RearHi0/1` | u -251.9 .. -245.0, v 60.0 .. 83.4 | 13.37 (p50), two higher wings 14.25 / 14.20 | a tree crown (7-10 m z spread) covers the S end and the yard E of it |
| link behind the passage | `M_Link` | u -251.9 .. -245.0, v 83.4 .. 86.4 | 10.15 | |
| passage / light well | (open) | u -260.9 .. -251.9, v 84.4 .. 86.4 | - | no returns above 1.5 m: open to the sky |
| N row (taller brick house) | `M_RowN` | u -260.9 .. -249.8, v 86.4 .. 93.5 | eave 14.5, mansard to 17.42 | chimneys to 18.9-19.6 on its S edge |
| its rear ell | `M_RowN_Rear` | u -249.8 .. -242.3, v 86.4 .. 93.5 | 13.12 at v 86.4, 13.22 at 89.0, rising to 15.2 at 93.5 | |
| low back strip along CMU 311 | `M_LowEast` | L ring u -245.0 .. -241.15, v 74.6 .. 93.5 | 9.75 | neighbour roof (18.1) starts at u -241.0 |
| low strip N of the rows | `M_Strip`, `M_StripUnit` | u -256.1/-255.5 .. -241.15, v 93.5 .. 98.9 | 9.80; unit 10.65 | its W end (v 96.3 .. 98.9) is the Berry Fresh II storefront |
| stucco block (EatUnique Cafe, 305) | `M_Stucco`, `M_StuccoEntryHead` | u -265.3 .. -260.9 (to -255.5 for v 93.5 .. 96.3), v 84.4 .. 96.3 | 10.25 (front coping 10.6) | NW corner entry recess u -265.3 .. -263.7, v 94.4 .. 96.3, head 8.7 |
| courtyard | (open) | u -265.3 .. -256.4, v 96.3 .. 103.6 | pergola 8.55 | |
| Berry Fresh II unit + back | `M_BerryFresh`, `M_BerryFreshE` | u -256.4 .. -250.3 / -241.15, v 98.9 .. 103.6 / 103.4 | 9.42 / 8.65 | |
| small back structures | `M_Shed1`, `M_Shed2` | u -245.2 .. -241.15, v 103.4 .. 105.7; u -243.4 .. -241.15, v 105.7 .. 108.5 | 9.8 / 9.0 | |
| Irish Design Center | `M_IrishDesign` | u -265.3 .. -254.8, v 103.6 .. 109.75 | cornice 10.35, mansard to 12.97 | roof p50 12.95; mansard on W and N (inset 0.6) |
| Winthrop block | `M_Winthrop` | u -254.8 .. -245.2, v 103.4 .. 110.05 | 11.92 | over the falling Winthrop grade |

Materials (massing): `MAT_BrickRed`, `MAT_BuffBrick`, `MAT_Stucco`, `MAT_Slate`, `MAT_RoofMembrane`,
`MAT_RoofMembraneDark`, `MAT_MetalPanel`.

Not modelled: Craig St street trees (u -272 .. -265), the rear-yard tree (u -251 .. -241, v 58-71), CMU's 311 S Craig
(way/44156182, u > -241.1) and the small buildings way/543159678 / 543159679 NE (separate OSM ways).

## Lidar check

Massing pass (`node scripts/hero.mjs verify craig_center`): roof median 0.10 m, p95 0.48 m, bias -0.08,
`cells_model_only_beyond_1m` 0, iou_osm 0.864, **iou_lidar_tolerant 0.710** (gate 0.95 missed, waiver needed).

`src/iou_cells.py` attributes all 449 lidar-only cells (verify's mask takes structure within 6 m of the outline):

| Class | Cells | Evidence |
|---|---|---|
| CMU's 311 S Craig, way/44156182 | 165 | inside / within 1 m of its OSM outline (u -241 .. -235) |
| way/543159678 | 68 | its OSM outline |
| neighbour edge (outline offset < 3 m) | 5 | |
| tree, rough (p90-p10 > 1 m in the cell) | 119 | Craig St street trees, the rear-yard tree, Winthrop trees |
| tree / DSM smear (no raw returns) | 57 | |
| tree, smooth crown parts (z > 15 outside the rows) | 4 | |
| Craig St sidewalk furniture (umbrellas, cafe planters, awnings, 2-5 m) | 14 | u < -265.3, z < 11 |
| courtyard pergola (beams 2.2-3 m) | 9 | the facade pass models the pergola, which covers some of them |
| unexplained flat | 8 | single cells at the outer ring: crowns (z 18-19, 2-5 points) and low Winthrop St objects |

Tolerant IoU without neighbour cells 0.839, without neighbour + tree cells **0.973**, without all explained cells
**0.993**. Suggested waiver for the export pass:
`--accept-iou "lidar-only cells are CMU's 311 S Craig (165) and way/543159678 (68) inside the 6 m buffer, tree crowns (180: Craig St street trees, the rear-yard tree), Craig St cafe umbrellas (14) and the courtyard pergola (src/iou_cells.py); neighbour+tree-masked tolerant IoU 0.973; 0 model-only cells, roof median 0.10 m"`

Worst roof cells: the rear-ell roofs (pitched rear wings, 13.2-14.4 against the flat 13.37 / 14.25 boxes), chimney
tops, and the 1 m DSM smear at the IDC / Winthrop step.

## Uncertainties (massing)

- Storeys: lidar says the S row is two tall brick storeys (raised ground floor, cornice 13.45 = 7.5 m above the
  sidewalk) plus the mansard storey, not three brick storeys plus a mansard.
- The OSM S edge (v 62.41) is 1.7 m inside the lidar S wall (v 60.7). The lidar edge is used.
- The rear-ell roofs are pitched in places; modelled as flat boxes at the measured levels.
- The two small back structures N of the Berry Fresh unit (`M_Shed1/2`) are inferred from sparse lidar (3-4.4 m).
- The rear-yard tree hides what is under it at the S end of the rear ell (assumed to continue at 13.37).

## Facades (pass 2)

Script `src/facades.py` (re-execs massing.py). Method as residence_on_fifth: a skin 0.10 m proud of each massing face
with recessed openings (reveals back to the glass just in front of the massing), so the massing stays the shadow /
collider source and the roof fit is unchanged. Collections: `CRAIG_CENTER_FACADE_ROWS`, `_FACADE_ROWN`,
`_FACADE_STUCCO`, `_COURTYARD`, `_FACADE_IDC`, `_FACADE_WINTHROP`, `_ROOFS`; non-colliding detail (frames, sashes,
brackets, rails, pergola beams, roses, strawberry, signs) in `_ROWS_DETAIL`, `_ROWN_DETAIL`, `_STUCCO_DETAIL`,
`_COURTYARD_DETAIL`, `_IDC_DETAIL`, `_WINTHROP_DETAIL`, `_ROOFS_DETAIL`, `_SIGN_DETAIL` (all `cm_collide = 0`).
Box UVs (1 unit = 1 m) on every mesh.

Evidence (reference only, nothing saved): Street View Sep 2026 panos bhSFsR0NWixkoB6XF52_cA (40.4457422, -79.948817;
courtyard, IDC, stucco block) and wNM8eibnowRmIP0jlr8rIA (40.445439, -79.9487831; the S row), Street View Nov 2024 on
Winthrop St (40.445845, -79.948560 heading 170), and the owner photo on the Berry Fresh II place page (Feb 2026).

What is modelled, per part:
- **S row (313 S Craig, "Craig Square Shops")**: two brick storeys on a raised sandstone base (floor 6.75, water table),
  three two-storey canted bays (centres v 70.4, 74.6, 80.6; 0.6 m deep, front window + narrow side windows), the tall
  glazed entrance slot (v 76.45 .. 77.75) with a 4-step sandstone stoop and blue-grey pipe rails, flat-wall windows
  (2 shop doors + windows S of the bays, a window pair N), light stone sills and lintels, a blue-grey bracketed cornice
  (12.85 .. 13.45) that wraps the S end, the slate mansard with two pointed gable dormers over the S bays and four small
  shed dormers, top trim, 7 chimneys at the lidar bumps; S end wall and rear ell / rear wall with plain sash windows.
- **N row**: brick above the stucco roof with 2 windows, blue-grey bracketed eave, steep mansard with three round-hooded
  dormers, N face (over the strip) with two rows of three windows and a cornice band, rear windows, two chimneys.
- **Stucco block (EatUnique Cafe)**: picture window + glass door under a dark awning (lettered valance), a second
  picture window, front / N coping (10.6), the NW corner entry recess with a slim dark column, a glass door with a
  sidelight at the back, two steps; N face to the courtyard with a window and the intercom box.
- **Courtyard + Berry Fresh II**: the storefront bay at u -256.4, v 96.42 .. 98.55, set 0.27 m into the stucco surround:
  black aluminium N sidelight ("301 / 305"), door with pull handle, S sidelight, full-width transom (8.21 .. 8.75);
  stucco parapet to 10.1 with a cap; BERRY / strawberry / FRESH and the maroon "frozen yogurt" band above the transom;
  the tan brick pier with a downspout on its N side. N of it the tan brick back wall with the large blue-grey framed
  window and the basket-weave parapet (0.3 m checker relief). Dark grey steel pergola from the lidar (one beam along
  the S edge of the walk bearing on the brick pier, a cross beam near the back wall tied into it, purlins, two posts).
  Split-face block planters with rose bushes on both sides, brick pavers, and the sign cluster (FROZEN YOGURT,
  WELCOME STUDENTS, CRAIG CENTER post sign, arrow sign) on two dark posts with a dark backing board in the S planter.
- **Irish Design Center**: blue-grey painted shopfront (corner and intermediate pilasters, two display windows with
  bulkhead panels, the glazed door between them, shopfront cornice), three green fascias, the tan brick band, the
  main blue-grey cornice at 10.1 .. 10.4, the slate mansard with two paired-sash dormers on Craig and two dormers on
  Winthrop; Winthrop face in tan painted panels with pilaster strips and a downspout; buff brick S face over the
  courtyard; the green blade sign at the S corner on a bracket.
- **Winthrop block**: peach stucco, three tall ground windows with segmental hoods and dark frames, four white upper
  sashes with grey surrounds, cornice; E return with a white door; the low white back building with black glazed
  doors (`shed2_N`).
- **Roofs**: copings on the low roofs, the strip's rooftop unit grille, two condensers on the Berry Fresh roofs, vent
  stacks on the row and IDC roofs.

Numbers: `hero.mjs stats`: **7,554 triangles** (budget 60k), 20 materials, SHADOW 268 / 3k, COLLIDER 4,260 / 16k, ok.
`hero.mjs verify` (with the IoU waiver above): roof median 0.10 m, p95 0.45 m, bias -0.08, `cells_model_only_beyond_1m`
0, `iou_lidar_tolerant` 0.727 (was 0.710 after massing; the pergola now covers its lidar cells), iou_osm 0.850,
gate ok with the waiver; target miss = IoU only (neighbours + trees, see "Lidar check").

Materials: `MAT_BrickRed`, `MAT_BuffBrick`, `MAT_Stucco`, `MAT_StuccoTan`, `MAT_Slate`, `MAT_RoofMembrane`,
`MAT_RoofMembraneDark`, `MAT_MetalPanel`, `MAT_CastStone`, `MAT_TrimBlueGrey`, `MAT_WhitePanel`, `MAT_GlassDark`
(the only glass; all windows and the storefront), `MAT_MullionDark` (black aluminium, pergola steel),
`MAT_SplitFaceBlock`, `MAT_Shrub`, `MAT_SignGreen`, `MAT_SignMaroon`, `MAT_SignPurple`, `MAT_SignPanel`, `MAT_SignRed`
(the strawberry).

### Signs (SIGN_ panels, 12 tris each, text in the `text` custom property)

Faces: "W 265" = toward Craig St (compass 265), the default "away from the hero centre" side for all of them except
the blade sign. Suggested styles for data/signs.json:

| Node | Text | Colours (text / background) | Font | Faces | Where / evidence |
|---|---|---|---|---|---|
| SIGN_1 | `CRAIG\nSQUARE\nSHOPS` | #e6e2d8 / #a49d8e, effect carved | roman | W 265 | stone plaque on the pier N of the S row entrance (Street View, legible deco capitals) |
| SIGN_2 | `CRAIG CENTER\n^^311 South Craig Street` | #ffffff / #1c2a4a (header bar) | sans-bold | W 265 | tenant directory under the plaque; tenant strips not legible |
| SIGN_3 | `eatunique` | #ffffff / #1e1e1f | sans | W 265 | awning valance on the stucco block; Street View shows "...unique", the start is behind the tree |
| SIGN_4 | `BERRY` | #d2232a with #ffffff outline (border), background none, effect raised | block | W 265 | Berry Fresh II channel letters, left of the strawberry (owner photo Feb 2026) |
| SIGN_5 | `FRESH` | as SIGN_4 | block | W 265 | right of the strawberry |
| SIGN_6 | `frozen yogurt` | #ffffff / #6d1f45 | serif (stands in for the script) | W 265 | maroon / purple swoosh band under BERRY FRESH |
| SIGN_7 | `301\n305` | #ffffff / none | sans-bold | W 265 | white vinyl on the N sidelight |
| SIGN_8 | `FROZEN\nYOGURT` | #ffffff / #3d2160 | block | W 265 | purple board with cone graphics, courtyard sign cluster |
| SIGN_9 | `WELCOME\nSTUDENTS` | #a3195b / #f6eef2 | sans-bold | W 265 | white / pink board; a smaller line below is not legible |
| SIGN_10 | `CRAIG\nCENTER\n^^301-303-305\n^^South Craig Street` | #ffffff / #1f2b45 | serif | W 265 | navy post sign over WELCOME STUDENTS |
| SIGN_11 | `(small white arrow sign ... '<- IR...' ...)` | note, not drawn | - | W 265 | partly hidden arrow sign over FROZEN YOGURT |
| SIGN_12 | `IRISH\n^^design center` | #ffffff / #0f7a43 | serif | W 265 | IDC fascia over the S display window (triskele logo left of IRISH is not drawn) |
| SIGN_13 | `IRISH\n^^design center` | #ffffff / #0f7a43 | serif | W 265 | IDC fascia over the door |
| SIGN_14 | `IRISH\n^^design center` | #ffffff / #0f7a43 | serif | W 265 | IDC fascia over the N display window |
| SIGN_15 | `(green blade sign ... set vertically)` | note, not drawn | - | S 175 (closed panel) | IDC blade sign at the S corner |

Not lettered (shop-window vinyl): "Oakland Fashion Optical / OFO / EYE EXAMS" in the S row's N bay windows,
"design" / "center" in green on the IDC windows, the Berry Fresh door roundel and hours, the OPEN neon.

### Viewpoints (world x, y; eye on the ground)

| Name | x | y | heading | pitch |
|---|---|---|---|---|
| craig-st-courtyard-mouth | -276.3 | 76.0 | 85 | 6 |
| berry-fresh-storefront | -268.1 | 74.4 | 85 | 10 |
| irish-design-center-corner | -280.2 | 82.1 | 115 | 5 |
| craig-square-shops-front | -278.2 | 48.5 | 75 | 10 |
| winthrop-st | -259.4 | 93.4 | 170 | 8 |

### Uncertainties / inferences (facades)

- The Berry Fresh storefront reads as N sidelight + door + S sidelight under one transom (owner photo); the brief
  mentioned one sidelight. The door's pull handle is on its N edge.
- The pergola layout is inferred from the lidar beam lines (z 8.4-8.55) and the Street View angle; a cluster of
  returns at u -260 .. -257, v 97-99.5, z 7.7-8.0 (an umbrella or a small tree) is not modelled.
- The rooftop patio umbrellas seen over the basket-weave parapet are not modelled: the 2024 lidar shows nothing there
  (they would be model-only cells).
- The corner entry of the stucco block: the recess is open to Craig St and toward the courtyard mouth; the S planter
  starts E of it. The door position at the back of the recess is inferred.
- S row ground-floor openings S of the bays (2 doors, 2 windows) and the rear / S-end window counts are approximate;
  the rear faces were not in the imagery.
- IDC: dormer positions on both faces are approximate; the IDC N face's tan panels have no windows in the 2024 view.
- Winthrop block window positions are from one oblique Street View frame (±0.3 m).
