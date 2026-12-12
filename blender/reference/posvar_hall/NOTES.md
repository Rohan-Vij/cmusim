# Wesley W. Posvar Hall: massing notes (pass 1)

OSM `way/154268802`, slug `posvar_hall`, collection `POSVAR_HALL` (`POSVAR_HALL_MASSING`). University of Pittsburgh,
230 S Bouquet St. **Not CMU (`cmu:false`).** Formerly Forbes Quadrangle, built 1975-78 on the Forbes Field site
(dedicated 19 Oct 1978). Brutalist, cast-in-place concrete with precast panels. The design came from a consortium
including Louis Valentour of Johnstone Newcomer & Valentour, with Max Abramowitz as the university's consultant.
Its height was capped at "five stories" so it would not compete with the Carnegie Institute. It has 744,695 sq ft,
about 2,000 windows, a central first-floor **Galleria** with escalators, and a two-level garage below (~500 spaces).
Enclosed passages connect it to David Lawrence Hall, the Barco Law Building and Litchfield Towers.
Forbes Field's home plate is set in the Galleria floor.

Script: `src/massing.py` (re-runnable, saves the .blend). The analysis scratch scripts are `src/_an.py`, `_an2.py`,
`_edges.py`, `_units.py`, `_img.py` and `_iou.py`. Banded lidar images are in `renders/_b_*.png` and `renders/_iou.png`.

## Frame

TH = **18.6°** CCW from east (every long OSM edge is 18.5-18.8°). **u** runs ENE, parallel to Forbes Ave and Roberto
Clemente Dr. **v** runs NNW, so +v is north, toward Hillman Library.
`x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. All coordinates below are (u, v) in metres. World plan polygons
(x, y) for every massing object are in `src/_plan.json`.

Elevations: **north** = Hillman / Forbes Quad plaza side (v ≈ -99). **east** = Schenley Dr (u ≈ -732.5).
**south** = Roberto Clemente Dr (v ≈ -150 / -163). **west** = S Bouquet St (u ≈ -868 / -871).

## Levels (lidar, NAVD88 - 272)

| what | z | source |
|---|---|---|
| grade | 1.2 (east, Schenley Dr) .. 2.4 (north plaza, south, Bouquet) .. 3.1 (NW) | DEM |
| ground storey top | 7.0 | **EST** (2.4 + 4.6) |
| floor lines 2-5 | ≈ 6.9 / 11.4 / 15.8 / 20.3 | **EST**: 5 storeys evenly between 2.4 and the roof (≈ 4.47 m) |
| lower roof (west wing, ledge round the top tier, east notch, courtyard) | **24.77** | 3600-cell median |
| lower-roof parapet / coping | **25.50** | rim cells |
| projecting piers, main block | top **24.25** | points |
| top tier roof | **30.07** | 4000+ cells |
| top tier parapet | **30.60** | rim cells |
| rooftop units on the top tier | 31.2-31.5 | 14 clusters |
| cooling-tower fan decks / shrouds / casings | 31.65 / 33.35 / 33.40 | points |
| SW block / west face piers | top 29.2 / 29.3 | points |
| galleria skylights | glazing 25.75 (north edge) .. 27.0 (south edge) | partial returns through glass |
| west-wing raised box | 26.27, rim 26.9 | cells |
| north pavilions | roof 7.30, parapet 7.85 | cells |
| corner volume (re-entrant corner, west wing / main block) | 11.5 | cells |

The **top tier** (24.77 → 30.07, 5.3 m) is set back about 3 m from the north, east and south faces of the main
block. It is flush with the west face (u -868) and with the SW cooling block. Whether it is a 6th occupied floor or
a mechanical penthouse is **uncertain**. The published "five stories" and the cooling towers and units on it suggest
a mechanical / top floor. In Google 3D its walls read as the same banded concrete with dark ribbon openings, so the
facade pass should give it a ribbon of dark louvre or glazing, not a blank wall.

## Massing objects (`POSVAR_HALL_MASSING`)

| object | plan (u, v) | z |
|---|---|---|
| `M_Ground` | outline as `M_Main`, but the south faces are at the OSM line: main v -148.3, SW block v -160.8 (**EST** ~2 m recess under the cantilever, colonnade of the piers) | ground .. 7.0 |
| `M_Main` | `BASE`: (-868,-163.3) (-808,-163.3) (-808,-150.2) (-732.5,-150.2) (-732.5,-99.2) (-834.3,-99.2) (-834.3,-109.5) (-842,-109.5) (-842,-45.5) (-871.3,-45.5) (-871.3,-127) (-868,-127) | 7.0 .. 24.77 |
| `M_Upper` | `UPPER`, from 4 pieces: south bar + SW block `UP_S` (v -147.0/-163.3 .. -133.3, u -868..-735.5 / -808); north bar `UP_N` (v -102.0 .. -116, deeper to v -126 for u -850.5..-772, with the notch u -845..-832 to v -112.5); west spine u -850.5..-844.5; cross-link u -795.5..-772 | 24.77 .. 30.07 |
| `M_Parapet_Low` | 0.5 m ring inside `BASE` | 24.77 .. 25.50 |
| `M_Parapet_Up` | 0.4 m ring inside `UPPER` + a ring round the courtyard `UP_HOLE` (u -844.5..-795.5, v -133.3..-126) | .. 30.60 |
| `M_Sky_1..5` | v -128 .. -133.3; u -866..-850.5, -844.5..-830.5, -828..-812.5, -809.5..-795.5, -772..-757.5. Lean-to, high side against the south bar | top 25.75 → 27.0 (`MAT_GlassAtrium`) |
| `M_RoofBox_W` (+ `_Rim`) | u -865.5..-845, v -65.5..-50 (pale flat roof in Google 3D: a raised roof or skylight over a large room) | 26.27, rim 26.9 |
| `M_Bump_W` | u -858..-853.5, v -49.5..-47.5 | 25.97 |
| `M_CT_Frame_A/B/C` | casings u -867.2..-847.4 / -846.7..-827.6 / -826.2..-809.4, v -160.4..-149.8, 0.6 m walls | 29.87 .. 33.40 |
| `M_CT_Fan_1..6` | centres u -862.8, -853.2, -843.3, -833.3, -823.3, -813.8 at v -155.3; deck r 3.0, shroud r 3.0..3.55 | deck 31.65, shroud 33.35 |
| `M_Units` | 14 boxes ~4.5 x 4.5 m (list `UNITS`), in two rows: v ≈ -107 (north bar) and v ≈ -142.5 (south bar) | 31.2-31.5 |
| `M_Piers` | 1.2 m wide projecting piers on the column grid, see below | ground .. 24.25 / 29.2 / 29.3 |
| `M_Pav_1..3` (+ `_Rim`) | north face, v -99.4 .. -93.0; u -810.6..-794.0, -792.2..-775.6, -773.9..-753.6 | 7.30, parapet 7.85 |
| `M_Notch` | u -842..-834.3, v -109.5..-101.5 (outside the OSM outline, in the re-entrant corner) | 11.5 |
| `M_Link_NW` (+ `_Rim`) | (-871,-64) (-873.2,-64) (-881.8,-45.3) (-877.6,-43.3) (-874,-50.8) (-871,-50.8): link block running NW off the west wing toward David Lawrence Hall | ground .. 24.77, rim 25.5 |

Piers (`PIERS` in the script), 1.2 m wide:
- North face: u -829.6, -811.2, -793.1, -774.7, -756.4, -738.2. They project from v -99.2 to -97.6; top 24.25.
- South face (main): u -792.3, -774.4, -756.0, -737.9. They project to v -151.8 and run back to the recessed ground
  wall at -148.3; top 24.25.
- SW block south face: u -865.8, -848.0, -829.4, -811.3. They project to v -165.0; top 29.2.
- West face (south bar / SW block): v -160.9, -148.1, -135.5. They project to u -870.0; top 29.3.
- West wing west face: v -113.9, -101.1. The projection to u -872.9 is **EST**.

Column grid along u is about **18.3 m** (-848, -829.6, -811.2, -793, -774.7, -756.4, -738). Along v on the west face
it is about 12.8 m. The lidar sees only the pier tops; more piers probably exist where trees hide them (west wing
west face north of v -101, wing east face).

## Elevations for the facade pass

- **Material**: light buff concrete / precast throughout (Google 3D reads warm grey-beige; Wikipedia says
  "limestone exterior"). Reuse `MAT_Concrete`. Use `MAT_Limestone` only if close-up imagery shows stone panels.
  Roofs are a light grey membrane. Fans and units are grey metal.
- **Storeys 2-5**: continuous horizontal **ribbon windows** (dark glass, recessed) between deep, smooth concrete
  spandrel bands. There are four ribbons below the lower roof on the north, east and south faces. The projecting
  piers break the ribbons into ~18.3 m bays. Stair / lift towers show as blank projecting concrete shafts. One is
  plain on the NW link (`M_Link_NW`, a blank wall in Google 3D from the SW); others are at the inside corners of
  the north face.
- **Ground storey**: recessed and dark behind the piers (colonnade) on the south (Roberto Clemente Dr) and on the
  west (Bouquet St) near the link; this is **EST** from Google 3D obliques, not visible to the lidar. Along the north
  plaza the three **pavilions** (`M_Pav_1..3`) have dark roofs (glazed or dark membrane, top-down) and dark glazed
  fronts. They are probably entrance vestibules or lounges off the Galleria level.
- **Top tier**: banded concrete with a dark opening band (louvres / glazing), set back about 3 m behind the
  lower-roof parapet on the north, east and south.
- **SW cooling block**: rises sheer from grade to 30.07 at the Bouquet / Roberto Clemente corner. The concrete
  casings of the 3 x 2 cooling-tower fans show above the roof (33.4); piers run full height on the south and west.
- **Entrances (EST, to confirm with Street View)**: (1) north, from the Hillman plaza through and between the
  pavilions into the Galleria; (2) west, S Bouquet St, near the curved sunken garden court NW of the SW block;
  (3) east, Schenley Dr, at the east end of the Galleria axis (v ≈ -128 .. -133, under skylight 5 / the low east
  roof notch u -772..-735.5, v -133.3..-116); (4) south, Roberto Clemente Dr, under the colonnade. The **Galleria**
  runs E-W under the skylight line (v ≈ -128 .. -133). Forbes Field's home plate is inside it, not visible outside.
- **Signs**: none read in the survey. Look for "Wesley W. Posvar Hall" lettering at the Bouquet St and Schenley Dr
  entrances in Street View before adding a `SIGN_*`. If none is legible, add none.

## Neighbours and context (do not model)

- **David Lawrence Hall**: OSM maps only its round drum (`way/868912377`). Its **rectangular wing** sits directly
  north of Posvar's west wing (u -871..-842, v -45..-25, roof ≈ 15-16, about 13 m above grade). It is in neither
  this footprint nor `buildings.json`, so **that wing is missing from the sim**. Integration or a DLH pass should
  add it. It is not part of Posvar.
- Barco Law Building and `relation/9927678` are west and north-west, across from the link. Hillman Library is
  north across the plaza.

## Lidar check (`hero/verify.json`)

| metric | value | target |
|---|---|---|
| `iou_lidar_tolerant` | **0.9471** | ≥ 0.97 (gate 0.95) |
| `roof_residual_median_abs` | **0.04 m** | ≤ 0.15 |
| `roof_residual_p95_abs` | **0.30 m** | ≤ 1.0 |
| `cells_model_only_beyond_1m` | **0** | 0 |
| `cells_lidar_only_beyond_1m` | 577 | |
| `iou_osm` | 0.938 | |

**The IoU gate needs `--accept-iou` at export.** Of the ~548 lidar-only cells (`src/_iou.py`), **none** is inside
the OSM footprint and none is a Posvar part:
- **144** are the unmapped David Lawrence Hall wing north of the west wing (13 m tall, flat roof). Google 3D
  (2026-12-11) shows it adjoining the DLH drum.
- **66** are the `relation/9927678` building west of the link (u < -874.5, v > -65).
- **338** are trees within 6 m of the outline: Bouquet St trees west of the wing, the tree east of the wing at
  u -840, v -80, the plaza trees whose crowns reach v -88, and the Roberto Clemente Dr street trees south of the
  main block. All are 3-13 m above grade, with irregular crown outlines.

Without the DLH wing IoU would be ≈ 0.963; without the DLH wing and `relation/9927678`, ≈ 0.969; without the trees
as well, ≈ 1.0. A suggested waiver: `--accept-iou "lidar-only cells are all outside the OSM outline: the unmapped
David Lawrence Hall wing (144), relation/9927678 (66) and street/plaza trees (338); 0 model-only cells, roof median
0.04 m"`.

Triangles (`hero.mjs stats`): **2084** visual (massing only); `SHADOW_POSVAR_HALL` 2081 of 3000;
`COLLIDER_POSVAR_HALL` 2081 of 16000. The shadow comes from the massing collection, so **keep the massing under
~2.9k tris**. Fan cylinders are 12-sided for that reason.

## Uncertainties

1. Ground-storey recess on the south (2 m to the OSM line), its height (7.0) and the colonnade reading. These come
   from Google 3D obliques only.
2. The NW link (`M_Link_NW`) is modelled solid to grade. Lidar returns on its axis are mostly roof (24.5-26), with a
   few lower returns on the tree side. Google 3D shows a blank concrete wall. It could have a passage under it
   at grade; check Street View on Bouquet St near the DLH drum.
3. Top tier use (occupied floor vs mechanical) and its wall treatment.
4. `M_Notch` (11.5) in the re-entrant corner. It could be a stair, escalator or entrance enclosure; it is outside the
   OSM outline.
5. Pavilion fronts and roofs (dark: glazed or dark metal). Pavilion 3 runs east to u -753.6 (lidar); OSM stops at -757.
6. Floor-line heights are evenly spaced (**EST**). Count the ribbons on Street View before cutting windows.
7. The west wing's raised box: raised flat roof vs skylight (pale, flat in Google 3D, solid lidar returns at 26.27,
   so probably opaque).

## Sources

- Wikipedia, "Wesley W. Posvar Hall" (history, architects, five-storey cap, area, Galleria, garage, connections).
- USGS 3DEP PA_17County_D24 lidar (2024), `ref.json`.
- Google Maps 3D obliques at headings 0/45/90/135/180/225/270/315 plus top-down, and a SW close-up of the NW corner
  (2026-12-11). Reference only: nothing saved or traced.

# Facades (pass 2)

Script: `src/facades.py` (re-runnable; re-execs `massing.py` without saving, then rebuilds every non-massing child
collection and saves). Imagery used (reference only, nothing saved or traced): Google Street View Nov 2024 on
S Bouquet St (west face head-on) and Schenley Dr (east face head-on, NE corner oblique), Oct 2024 on Roberto
Clemente Dr (south face, two positions), and Sep 2019 user photospheres in the passage under the west wing.

## What the facades are

The elevations are **not** flat ribbon walls. Between wide blank pilasters on the ~18.3 m pier grid, each bay is
an inverted ziggurat:
- **Storeys 4-5 (15.4 .. 24.77)** are a cantilevered "box" on the lidar outline. Each storey has one continuous
  ribbon window: dark glass, dark mullions every 1.5 m and a precast sill ledge.
- **Storey 3 (11.2 .. 15.4)** steps back 1.2 m and **storey 2 (7.0 .. 11.2)** steps back 2.4 m. Each step has a
  coffered soffit (ribs every 1.5 m and an edge beam) and its own ribbon.
- **The ground storey** sits 2.4 m back behind the pilasters (pilotis), as on the NE corner. On the N, W and
  wing-E faces it has storefront glazing. On **Roberto Clemente Dr** the garage podium (grade .. 7.0) is flush
  with the box face instead. It has a dark louvre band at the top, and its top makes a ledge in front of the
  recessed storey 2, as in the Oct 2024 views where the louvred wall stands in front of the upper floors.

Corner towers are blank precast full height (NE corner, SE corner, the NW re-entrant corner by `M_Notch`, the
wing's north end). The **SW cooling block** is sheer and blank from storey 2 to the top tier, as seen from
S Bouquet St and Roberto Clemente Dr. On the **top tier** each face carries one ribbon (26.5 .. 28.0), except the
cooling block. **Davits** are dark diagonal steel arms on the lower-roof parapet, 1-2 per bay.

All of this is IoU-neutral: the box zone keeps the lidar outline and roof, and the steps are below it.

Massing objects replaced: `M_Main` → `M_Main_Box` (BASE, 15.4 .. 24.77), `M_Main_S3` (BASE inset 1.2,
11.2 .. 15.4) and `M_Main_S2` (inset 2.4, 7.0 .. 11.2). `M_Ground` → `M_Ground_A` (inset 2.4, cut at the passage,
with the portico notch) and `M_Ground_B` (the wing north of the passage). `M_Fill` holds the pilasters, towers, the
sheer SW block (7.0 .. 15.4), the south garage podium (to 7.0, flush with the outline), the infill behind the
pavilions, the passage pilotis and the portico columns. Massing is 2554 tris (shadow 2550 / 3000).

| level | z | source |
|---|---|---|
| storey 2 floor / ground-storey top | 7.0 | massing (EST) |
| storey 3 floor, soffit under storey 3's step | 11.2 | **EST** |
| box underside (coffered soffit) | 15.4 | **EST** (Street View: soffit about 3/5 up the face) |
| ribbons (sill .. head) | 8.3-9.7, 12.5-13.9, 17.0-18.45, 21.55-23.0; top tier 26.5-28.0 | **EST** |
| south podium louvre band | 5.6 .. 6.7 | **EST** (Roberto Clemente Dr) |

Bays per face, in face coordinates s from the start point (fills are the blank pilasters / towers):
- **N** (v -99.2, s from u -834.3): fills 0-6.5, 21.3-24.9, 39.4-43.0, 57.8-61.4, 76.1-79.7, 94.3-101.8 (NE tower).
- **E** (u -732.5, s from v -150.2): one bay 3.6-43.0; NE tower 43-51 (blank, seen on Schenley Dr).
- **S** (v -150.2, s from u -732.5 going west): fills 0-7.2 (SE corner + pier), 21.7-25.3, 40.1-43.7, 58.0-61.6;
  the SW block's east face closes the last bay at u -808.
- **W wing west face** (u -871.3, s from v -45.5 going south): fill 0-20.3 (blank, the link side); a pier 32.7-36.3
  above the passage only; piers at v -101.1 / -113.9; glazed stair 75.5-81.5 (v -121 .. -127).
- **W wing east face** (u -842, s from v -109.5 going north): fills -2.4-8.5, 60-64; a pier 28-31.6 above the
  passage only.

## Entrances

| entrance | where (u, v) | faces | sill | grade at walk | what is modelled |
|---|---|---|---|---|---|
| **Schenley Dr (east, main)** | door line u -738.5, centre v -126 (Galleria axis) | Schenley Dr sidewalk | 1.16 | 1.07 | Portico: 4 columns (v -136 / -129.3 / -122.7 / -116, two storeys to 11.2) in front of a glazed recess 6 m deep. Two pairs of glass doors, transom, storefront to the soffit, three downlights, and a paved landing level with the sill out to the sidewalk (sloped lip, no curb). Street View Nov 2024 shows a glass entrance centred under the box. |
| **North pavilions 1-3 (Hillman plaza)** | v -93.0; centres u -802.3, -783.9, -763.8 | Forbes Quad / Hillman plaza | 1.93 / 1.88 / 1.93 | 1.85-1.87 | Glazed fronts (mullions, transom), a pair of glass doors centred in each, fascia, landing. **EST**: the plaza side had no Street View coverage. |
| **S Bouquet St (west)** | door line u -868.9, v -118.35 | Bouquet St sidewalk | 2.48 | 2.40 | (after review) Pair of glass doors in the recessed ground-storey glazing of the bay north of the glazed stair (W face s 70.2-75.5), landing out to the sidewalk. The stair's curtain wall starts at storey 2 over a solid base. |
| **Passage under the west wing** | south wall v -94.4, centre u -856.6 | passage, Bouquet St → plaza | 2.62 | 2.76 | Storefront along the passage's south wall with a pair of doors in the middle, landing. **EST**: the passage is seen in the Sep 2019 photospheres; the doors and their position are assumed. |

The through-passage under the west wing (v -92 .. -68, from Bouquet St to the plaza; the width is **EST**) is open
at grade under the storey-2 slab (7.0). It has 4 pilotis and is walkable in the collider.

## Landscape hand-off

- The plaza paving between the north pavilions and Hillman Library (v -93 .. -60, u -835 .. -735).
- The walk through the passage under the west wing (u -880 .. -835, v -92 .. -68) and its bike-lane markings. The
  **exterior stair** in the passage that rises along the wing toward the glazed lower floors (Sep 2019 photosphere)
  is not modelled: its run and landing are unknown.
- The curved sunken garden / planter court on S Bouquet St in front of the west wing (u -905 .. -875, v -140 .. -100)
  and the bollards.
- The Schenley Dr lawn and walks in front of the portico (u -732 .. -712, v -150 .. -99).
- **South terrace (review)**: a paved terrace at grade 2.4-2.9 runs from the recessed ground storey (v -147.8 / SW block
  v -160.9) out to a **louvred parapet at the street edge** (v ~ -171, u -812 .. -735, top ~3.5); Roberto Clemente Dr is
  0.5-3 m lower. 3-4 tree planters on the terrace (crowns at v -151 .. -163) and a stair at the SE end down to the street.
  This is landscape, not part of the hero (the facade pass first modelled it as a podium on the building face).
- **NW outdoor stair (review)**: a concrete stair runs along the two-storey glazed lobby in the NW inner corner (M_Notch)
  and under the wing (2019 photosphere); its run is not confirmed, so it is not modelled.
- The open SW corner loggia (u -868 .. -862, v -163.3 .. -151.3) is paved at grade; give it the Bouquet St sidewalk paving.

## Uncertainties (facades)

1. Storey split and step depths (11.2 / 15.4; 1.2 / 2.4 m) are read from obliques. Some bays on the north face
   seem to step on every floor. The model steps storeys 3 and 2 only.
2. Pilaster width (3.6 m) and whether the ground storey is fully recessed on the S podium.
3. Passage width and the doors in it; the exterior stair.
4. Pavilion fronts (no Street View on the plaza side).
5. Garage and dock positions on Roberto Clemente Dr.
6. **SW cooling block south face**: the Roberto Clemente Dr oblique may show a narrower blank tower
   (about u -844 .. -829) with ribbon bays on either side. The model keeps the whole block blank above the podium
   (lidar top-tier roof flush to v -163.3). A reviewer with better imagery should check this.
7. Street View pano positions put the cameras a few metres off. The render-vs-photo comparisons are by feature,
   not pixel.
8. **Signs**: no legible "Posvar Hall" lettering was seen in the views used, so there is no `SIGN_*`.

## Check (after facades)

`hero.mjs verify`: `iou_lidar_tolerant` **0.9485** (was 0.9471; still needs `--accept-iou`, see above),
`iou_lidar` 0.904, roof median 0.04 m, p95 0.30 m, model-only cells 0. `hero.mjs stats`: **13,886** visual tris,
6 materials, SHADOW 2550 / 3000, COLLIDER 7059 / 16000. Comparison renders in `renders/f_*.png` (Bouquet St,
NE corner, Schenley Dr, Roberto Clemente Dr, the passage), each with the eye 1.6 m above the DEM.

# Export pass (after review)

Every high and medium review defect is fixed. The details are in REVIEW.md under "Fixes after review".
- South frontage: no podium. A recessed ground storey with glazing sits behind pilasters that run to grade. The terrace
  and its street-edge parapet are in the landscape hand-off.
- SW block: south face stepped like the rest (face `SW_S`, storeys 2-3). It has a two-storey open corner loggia on
  Bouquet St, and the west face is blank to grade north of the loggia. This settles facade uncertainty 6.
- Bouquet St entrance: moved to the bay north of the glazed stair (v -118.35).
- NW inner corner: a two-storey glazed lobby.

Final numbers: verify iou_lidar_tolerant 0.9482 with `--accept-iou`, roof median 0.04 m, p95 0.30 m, 0 model-only cells.
14,596 triangles, 6 materials. SHADOW 2,604, COLLIDER 7,865. The glb is 431.9 kB with 6 primitives.
Manifest: `data/heroes/posvar_hall.json` (`cmu: false`, 4 viewpoints, hideProcedural none).
