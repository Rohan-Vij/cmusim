# Greek house way/27630035 (Alpha Epsilon Pi + Sigma Alpha Epsilon, 1085 Morewood Ave): massing notes

OSM way/27630035 (`building=yes`, no name). Collection `GREEK_HOUSE_27630035`, massing in `GREEK_HOUSE_27630035_MASSING`
(`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630035.blend --python blender/reference/greek_house_27630035/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and the `.blend` were made fresh with
`hero.mjs ref` / `hero.mjs blend` at the start of this pass.

Analysis scripts (all in `src/`, numpy on `ref.json`, grid G below): `look.py` (max-z grid at any step / window, also
writes `_pts.npy`), `edges.py` (per side: outermost roof points and wall-face return histogram), `lidar_only.py`
(classifies every lidar-only cell of the IoU check; adapted from alumni_house).

## Identity (suggested manifest name)

**"Alpha Epsilon Pi and Sigma Alpha Epsilon House"** (or "AEPi / SAE House, 1085 Morewood Ave").
- One OSM way, but a double chapter house: two halves with their own entrances on the Morewood Ave (W) side.
- **S half = Alpha Epsilon Pi.** Street View Nov 2024 from Forbes Ave: large Greek letters "ΑΕΠ" mounted vertically on the
  S (Forbes) end wall near its W corner. Street View Apr 2023 on Morewood Ave: an AEPi crest panel (dark, with "ΑΕΠ" over
  it) beside the S entrance door in the S stair tower.
- **N half = Sigma Alpha Epsilon.** Street View Apr 2023 on Morewood Ave: "ΣΑΕ" in large blue-and-gold letters down the N
  stair tower, a "ΣΑΕ" crest panel below them, and the number **"1085"** on the canopy over the N entrance.
- Google Maps place pins on the roof read "Alpha Epsilon Pi" (S) and "Sigma Nu" (N); the Sigma Nu pin looks stale (the
  2023 signage is SAE). Chapter occupancy changes; note it as "as of 2023-2024 Street View".
- The pano positions are labelled 1060 / 1085 Morewood Ave by Google. It is at the NE corner of Forbes Ave and Morewood Ave,
  W of the Alumni House (way/27630034, ~25 m E across a parking lot reached from Forbes). Review pass: CMU's fraternity
  history (https://www.cmu.edu/fsl/about/history.html) has Sigma Alpha Epsilon and Alpha Tau Omega moving into a 1957 duplex
  on the corner of Morewood and Forbes, i.e. this building; the stucco panels / sliders look like a later re-clad.
  Manifest name: "Sigma Alpha Epsilon and Alpha Epsilon Pi House".
- No published sources found in this pass (only Google imagery, reference only).

## Google survey (one render-lock burst, viewed only, nothing saved)

Top-down satellite (2D, 70 m), one 3D oblique, and Street View: Forbes Ave Nov 2024 (heading 355, S end), Morewood Ave at
Forbes Apr 2023 (heading 72-75, S half of the W side), Morewood Ave Apr 2023 (heading 118-120, wing + N half), E parking lot
Nov 2020 (heading 290, E side).

- **Overall:** 3 storeys, flat roof with a low parapet and dark metal coping, no visible roof structures from the street.
- **Materials:** red-brown face brick on the S and N end walls, the whole E side, both wing stair towers and the plinths;
  **tan / beige stucco (EIFS-like) panels** on the W faces of the long block's S and N parts (between the wing and the end
  bays) and on the S part's W face as seen from Forbes, plus the narrow recessed strip between the wing's two towers.
- **Windows:** dark bronze aluminium, mostly paired sliders / double-hung about 1.2 x 1.0 m, many with window AC units;
  in the stucco walls 3 per floor per bay. E side (brick): irregular, ~1.0 x 0.9 m sliders with AC units, 3 rows, plus
  small high windows; a round wall fan / vent and electrical boxes at ground level, a big stainless flue pipe at the N end.
- **W (Morewood Ave) side:** the wing = two red-brick stair towers (each ~6.5 m wide on the W face) that rise to a
  slightly higher parapet, with a recessed tan strip (1.8 m wide, 1.65 m deep) between; the S tower has a tall narrow
  vertical glazing slot (stair window) on its S return, the N tower carries the ΣΑΕ letters and crest. Entrance doors are
  in the towers' outer returns: AEPi door (dark, glazed) in the S face of the S tower near the SW corner of the long block,
  SAE door under a dark flat canopy "1085" next to the N tower. In front of each half a **raised terrace** on a red-brick
  plinth with white/grey metal pipe railings: the S terrace W of the long block's S part (u ~229.7-235.25, v ~69.5-76.6),
  the N terrace W of the N part (u ~229.5-235.95, v 91.1-~95), each with a ramp / stair running W along the wing wall down to
  the Morewood Ave lawn, which has straight concrete steps (two red lion-head statues on posts flank the N steps).
  N terrace: a wide ground-floor storefront of dark-framed glazing (lounge) behind the deck.
- **S (Forbes) end:** a plain red-brick gable-less end wall, a few windows; the "ΑΕΠ" letters near its W corner (~3 m tall
  stack, gold on blue); trees and shrubs in front.
- **N end:** red brick (not seen close; the neighbour way/27630033 is ~15 m N).
- **E side:** faces the parking lot shared with Alumni House: dumpsters, a bike rack, AC condensers along the wall.

## Frame

Grid G: TH = **-22.7 deg** (clockwise from east).
- u = x cos + y sin runs ACROSS the house (larger u = ESE, toward Alumni House).
- v = -x sin + y cos runs ALONG Morewood Ave (larger v = NNE, away from Forbes).
- Inverse: x = u cos - v sin, y = u sin + v cos.
At -22.7 deg every OSM edge is axis-parallel (bearings 157.3 / 67.1 deg). The OSM outline sits ~0.4-1.1 m E of the lidar
walls on the W side; the model follows the lidar.

## Massing (all heights Z = NAVD88 - 272)

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Walls` (one concave prism) | long block u 235.25 / 235.95 (S / N part W walls) .. 247.65-248.45, v 67.85..98.80; wing u 226.30..235, v 76.60..91.10 with a recess v 83.20..85.00 back to u 227.95 | ground - 1 (12.45) → **24.18** (membrane) | `edges.py`: S wall returns peak v 67.8-68.0 (360 returns), N 98.6-98.9; W S part 235.1-235.5, W N part 235.9-236.05; wing W 226.2-226.5, wing S 76.3-76.8, wing N 91.0-91.2; recess band v 83 min u 227.96. Roof membrane: 1000s of points 24.1-24.25. |
| E wall steps | v 67.85-71.8 u 247.95; v 71.8-81.5 u 247.65; v 81.5-92.8 u 247.95; v 92.8-98.8 u **248.45** | | per-metre bands, roof p98 / wall-return medians 247.84-247.91, 247.49-247.79, 247.86-248.07, 248.16-248.60. The step at v 71.8 shows in the E lot pano. |
| `M_Parapet_01..` (13 boxes) | 0.30 m inside every wall line except the wing's W front | 24.13 → **24.38** | edge cells 24.3-24.45 all round; brick with a metal coping (top = `MAT_MetalPanel`). |
| `M_TowerParapet_S/_SR/_R/_NR/_N` | 0.50 m strips on the wing's W face (u 226.30-226.80) and around the recess (u 226.30-228.45, v 82.70-83.20 / 85.00-85.50; recess back u 227.95-228.45) | → **24.82** | edge points 24.65-24.90 over u 226.2-226.9 (v 76.6-91.1) and around the recess; the two stair towers read higher than the stucco in Street View. |
| `M_RTU_N` | u 241.10..244.45, v 94.10..96.00 | → 25.65 | rooftop unit, points 25.4-25.8 (fan centre 25.8) |
| `M_Duct_N` | u 244.45..247.75, v 95.00..96.50 | → 25.15 | duct / curb running E, 25.1-25.2 |
| `M_RTU_S` | u 241.05..244.50, v 70.60..72.50 | → 25.65 | rooftop unit, 25.4-25.9 |
| `M_Duct_S` | u 244.50..247.50, v 70.00..71.50 | → 25.15 | 25.1-25.2 |
| `M_Vent_1..6` | small boxes at u 236.6-240.5 around v 81-86, and u 238.5-239.05 v 72.1-72.95 | 25.0-25.3 | single 0.5-1 m clusters 0.8-1.2 m above the membrane (exhaust fans / hatches) |
| `M_Chase_E` | u 247.80..248.95, v 82.00..84.60 | ground → **25.92** | roof points 25.80-25.93 out to u 249.1; wall returns u 248.5-248.9 (a brick chase on the E wall; the E pano shows a large stainless flue at the N end of the E side, check which). |

30 objects, 416 triangles. Materials: `MAT_BrickRed` (walls, parapets, chase: shared name), `MAT_RoofMembrane` (light grey
flat roof), `MAT_MetalPanel` (coping tops, rooftop units, ducts, vents). The facade pass adds the stucco panels
(`MAT_Stucco`, shared with Donner House), glazing, terraces, railings and signs.

**Grade** (DEM): S (Forbes) 14.9-15.0; E lot 14.4-14.8 (falling N); N 14.0-14.5; **W (Morewood Ave) 13.4-13.5** along the
wing; the S terrace area 13.6-14.5. So the W side sits ~1.5 m lower than the E lot.

**Floor levels (estimate):** roof membrane 24.18, parapet 24.38. Terrace / main floor about **16.0** (terrace rail tops
17.0-17.45 = deck + ~1.05 m railing; the N storefront glazing stands on the deck). Three storeys from ~16.0 to the roof:
floor-to-floor ~2.75 m (16.0 / 18.75 / 21.5), roof structure ~0.4. On the E lot (grade ~14.6) the ground-floor windows sit
~1.5 m above grade; on Morewood Ave (13.45) the terraces' brick plinths stand ~2.5 m tall, with a lower level / crawl space
behind (vent grille in the plinth under the N deck).

Key world points (x, y):

| Point | x, y |
|---|---|
| Long block corners SW / SE / NE / NW | 243.21, -28.19 / 254.93, -33.09 / 267.33, -4.73 / 255.80, 0.09 |
| Wing W corners S / N | 238.33, -16.66 / 243.93, -3.29 |
| Recess centre (W face) | 241.23, -9.75 |
| House centre | 254.36, -16.43 |
| E chase | 261.30, -19.01 |
| Rooftop units N / S | 260.65, -6.06 / 251.58, -27.74 |

## Lidar check (`hero.mjs verify`, report `hero/verify.json`)

- `roof_residual_median_abs` **0.02** (target 0.15), `roof_residual_p95_abs` **0.26** (target 1.0), bias -0.02,
  `cells_model_only_beyond_1m` **0**, 295 cells compared. Worst cells are 1 m DSM cells that catch a vent / unit corner
  (+0.4-1.0 m).
- `iou_lidar_tolerant` **0.8516**, waived with `--accept-iou` (gate ok, target 0.97 missed): all 107 lidar-only cells are
  not building (`lidar_only.py`, raw points per cell):
  - the row of trees along Forbes Ave S of the house (v 61.8-66.8, z 18-23, spread 0.3-1.7 m): 42 cells;
  - shrubs (flat tops z 15.9-16.5, DEM 13.4) and a tree (z to 24.6, spread 1-2.4 m) along the Morewood Ave face, u 221-225;
  - the railings of the raised S terrace / ramp (u 226-230.5, v 70-76, z 16.95-17.45, spread < 0.4) and the N terrace /
    stair (u 226.8-229.9, v 92.2-93.5, z 16.8-17.1): the facade pass's railings will cover most of these;
  - shrubs NW of the N wall (u 231.5-236.7, v 100-103.4, z 17-18.7);
  - 4 empty edge-smear cells at the SW corner (no raw points).

## Not modelled (facade pass / landscape)

- Stucco panels, windows (+ AC units), doors, the SAE canopy "1085", stair-slot glazing, letters and crests (as `SIGN_*`:
  "ΑΕΠ" on the S end wall and S tower, "ΣΑΕ" on the N tower; the runtime draws text on a panel, letters may need to be
  modelled or noted).
- Raised terraces: brick plinths with a deck at ~16.0, metal pipe railings (~1.05 m), ramps / stairs W down to the lawn,
  the Morewood steps with the two red lion statues (landscape or a small detail).
- Downspouts, the E-side flue pipe, AC condensers, wall fan, meters; dumpsters and bike rack (landscape).

## Uncertainties

- Which chapter occupies which half today (signage 2023 / 2024); the N half's "Sigma Nu" Google pin.
- Whether the E chase (u 247.8-248.95) is brick or the stainless flue in a frame; and the exact E-wall step positions
  (0.3 m steps from wall-return medians).
- The N end wall and the N half's E side were not seen up close.
- The 24.82 tower parapets: lidar shows only a 0.5 m raised strip on the wing's W front; the towers' roofs themselves are at
  the main roof level.
- Floor levels are estimates from the terrace rails and the window rows in Street View.

## Integration note (from the lane brief)

After integration run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero greek_house_27630035 --fix`,
then `uv run python build_landscape.py` in `pipeline/`, re-check, and commit the tree fix. Expect clashes with the
tree row along Forbes in front of the S end and the tree / shrubs on the Morewood Ave side of the wing.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630035.blend --python
blender/reference/greek_house_27630035/src/facades.py` (re-execs massing.py, rebuilds every other child collection, box UVs,
lidar check, save). Every PLAN edge (CCW, right = outward) gets a skin 0.12 m proud of the massing wall with 0.10 m window
reveals; convex corners extend the skins to meet, concave ones trim them. Collections: `_FACADE_E/S/N/W` (skins, canopies),
`_WINDOW_DETAIL` (frames, stiles, AC units, hoods, flue, lamps; no collide), `_ROOFS` (dark coping on every parapet, chase
cap), `_ROOF_DETAIL` (RTU fan rings / louvres), `_TERRACES` (plinths, decks, stairs), `_RAIL_DETAIL` (pipe railings; no
collide), `_SITE_DETAIL` (2 AC condensers on the E lot; no collide), `SIGN_DETAIL`. 4656 tris total, 8 visual materials:
`MAT_BrickRed`, `MAT_RoofMembrane`, `MAT_MetalPanel` (massing), `MAT_StuccoTan` (new: tan EIFS, linear 0.52/0.42/0.29),
`MAT_GlassDark`, `MAT_DarkBronze`, `MAT_WhitePanel`, `MAT_Concrete` (shared names/colours). Signs use `MAT_SignPanel` or
the wall's own material (letters on brick).

Street View this pass (reference only, nothing saved): Morewood Ave panos "1085" (40.444982, -79.942863, hdg 113) and
(40.445058, -79.942818, hdg 125), "1060" (40.444904, -79.942911, hdg 85), all Apr 2023; Forbes Ave (40.444545, -79.942593,
hdg 15, Nov 2024); E lot (40.444814, -79.942365, hdg 295, Nov 2020).

**Levels (revised from the massing estimate).** The lidar DSM over both terraces is flat at 14.95-15.10: the S terrace is
level with the Forbes Ave lawn (DEM 14.9-15.0), the N one stands 1.4 m over the Morewood lawn. So the first floor / decks are
**15.05 (S) / 15.00 (N)**, not ~16.0. The 16.7-17.4 DSM strips that the massing pass read as terrace rails (W of the decks
and along the towers' S and N faces) are shrubs, low conifers and the two red-leaf trees seen in Street View.
Window rows (sill, head), one set for all sides: ground **16.30-17.35**, middle **19.05-20.15**, top **21.80-22.90**. From the
E lot pano with a rectilinear model anchored on the parapet (24.38) and lot grade (14.6): ground 16.2-17.1, middle
18.8-19.8, top 21.6-22.8; from the Morewood panos scaled on the stair towers: middle 19.3-20.4, top 21.8-23.0. Averaged.
Floors ~15.05 / 18.0 / 20.9 (assumed, sills 1.0-1.25 above them).

| Elevation | Material | Openings |
|---|---|---|
| S end (Forbes) | brick | "ΑΕΠ" stacked letters `SIGN_5` near the W corner (s 0.6-1.35, z 18.6-21.7, measured on the Forbes pano); one column of white sliders at u 244.6 (**assumed**: the tree hides the middle and E part) |
| E side (lot) | brick | white-framed 2-pane sliders (1.0-1.4 m wide), columns measured on the E pano and re-anchored on the chase edges: upper rows v 70.4 / 74.95 / 77.43 / 78.8 / 80.85 / 85.3 / 87.73 / 89.26 / 92.0 / 94.3 / 96.9, ground v 70.4 / 73.0 / 75.87 / 78.57 / 80.85 / 85.35 / 88.13 / 91.16 / 94.3 / 96.9 (v 70.4 and 94.3 / 96.9 outside the pano: assumed); AC units in 8; round galvanised exhaust hoods at v 73.55 and 93.45 (z 17.9, r 0.42); 2 meter cabinets with conduit; stainless flue (0.35 m) up the chase face to 26.22 with a rain cap; dark coping on the chase |
| N end | brick | one column of white sliders at u 240.0 (**assumed**, not seen) |
| W, long block S part | tan stucco, brick pier v 67.85-68.45 | 3 dark-bronze sliders per floor at v 75.1 / 72.6 / 70.1, 1.2 m, AC units in 4 |
| W, long block N part | tan stucco, brick pier v 98.2-98.8 | upper floors 3 sliders at v 96.95 / 94.85 / 92.75; ground floor a 5-bay bronze storefront v 93.3-97.9 (15.0-17.5, transom 17.1) and the SAE door v 91.45-92.45 under a dark flat canopy (u 234.0-235.95, v 91.1-93.4, 17.55-17.8) with "1085" (`SIGN_6`) on its W fascia |
| Stair towers (W fronts) | brick, raised parapet 24.82 | blank; "ΣΑΕ" vertical letters `SIGN_1` (N tower near its N edge, z 18.5-21.3), small "ΣΑΕ" `SIGN_2` + crest `SIGN_3` (15.75-17.15); AEPi crest `SIGN_4` "ΑΕΠ" low on the S tower near its S edge (15.7-17.15); a wall lamp on each |
| S tower S face | brick | tall stair slot (u 226.75-227.0, 15.65-23.6, 4 glazing bars); AEPi door u 233.55-234.55 onto the S deck under a dark canopy (u 232.6-235.25, out 1.6 m) |
| N tower N face, recess | brick / stucco | blank |

**Terraces.** S (AEPi): brick plinth + concrete deck u 230.8-235.25, v 69.6-76.6 at 15.05, pipe rails (1.05 m) on the W and S
edges (the S one is the fence seen from Forbes), a 2-riser stair down W at v 69.7-71.1. N (SAE): plinth + deck u 230.0-235.95,
v 91.1-98.8 at 15.00, rails on the W and N edges, a 9-riser stair down W at v 95.4-96.8 toward the lion-statue steps
(landscape), a white vent grille in the plinth's W face. Rails are non-colliding (walkable decks and stairs collide).

**Lidar check after the pass** (`hero.mjs verify --accept-iou`, `hero/verify.json`): roof median 0.02, p95 0.26,
`iou_lidar_tolerant` **0.8581** (massing 0.8516; the plinths / decks cover some cells), `cells_model_only_beyond_1m` 0,
lidar-only 103 (all vegetation / edge smear, see the waiver), `iou_osm` 0.898 (skins and decks outside the OSM outline,
which sits E of the lidar walls), model max z 26.24 (flue cap). A first try with the decks at ~16.1 (massing estimate)
made 22 model-only cells over the N terrace; the DSM showed the decks at 15.0. `hero.mjs stats`: 4656 tris, shadow 412,
collider 3580, ok.

Renders (`renders/facades/*.png`, WORKBENCH, eye 1.6 m over the DEM at each pano): `w1085`, `w1060`, `n1085`, `elot`,
`forbes`. They match the panos in tower / stucco layout, window rows and counts, entrances, canopies and terraces.

**Uncertainties / not modelled:** the S and N end window columns (assumed); exact E window positions (±0.3 m, wide-angle
pano); floor levels; the chase is 2.6 m wide in the massing but reads ~1.9 m in the E pano; downspouts, wall fans and small
vents; the lion statues, lawn steps, dumpsters and bike rack (landscape); which chapter occupies each half today (signage
2023-2024).

## Review and fixes (pass 3 + 4)

See `REVIEW.md`. Fixed in `src/facades.py`: the S end window column removed (the wall is blank brick but for the letters),
window bottom reveals dropped under their sills, door / storefront thresholds 1 cm over the deck slabs, coping back faces
and tower step faces 1 cm off the parapet faces, the duplicate chase coping removed (z-fights). 4418 tris.
