# Clapp Hall (University of Pittsburgh): massing notes for the facade pass

OSM `way/154400669`, 4249 Fifth Avenue. University of Pittsburgh (biological sciences), **not CMU** (manifest
`cmu: false`). Completed 1956, architects Trautwein & Howard (successor to Charles Klauder's office). Six storeys,
textured Indiana limestone matched to the Cathedral of Learning, aluminium windows, a stone portal entrance set
diagonally on the axis of the Cathedral of Learning. Inside: a streamlined Art Deco lobby (terrazzo, stainless
steel doors), a 404-seat lecture hall and a 4th-floor greenhouse. Joined later to Langley Hall and Crawford Hall
(Clapp/Langley/Crawford complex). Source: Wikipedia "Clapp Hall" (en), which cites Pitt facilities history.
OSM says `building:levels=3`; that is wrong (the lidar and the published six storeys agree).

The massing is checked against the USGS 3DEP 2024 lidar (`ref.json`), Google 3D obliques (headings 0, 45, 90,
135, 180, 270, 315 and top-down; 225 loaded badly) taken on 2026-12-12. Google imagery was used as reference only.

## Frames

- World W: X east, Y north, Z = NAVD88 − 272.
- Grid G: rotated **+43.2°** CCW from world. `x = u cos − v sin`, `y = u sin + v cos`. u runs NE (toward Ruskin
  Ave), v runs NW (toward Langley Hall). Every wing, the tower and the plinths follow G. At 43.2° the OSM NE face
  holds u −359.4..−359.8 over 47 m and the lidar wall lines are straight to ±0.1 m.
- **The entrance pavilion alone is world-aligned**: its front faces due south (world −Y) at y 111.5, square to
  Fifth Avenue's view toward the Cathedral of Learning. It meets the two G-aligned wings on 45° diagonals.

## Plan in one line

A setback "wedding cake" on a square-ish plan turned 45° to the street: a 6-storey tower in the N quadrant, two
stepped wings (W and E quadrants), a 2-storey entrance pavilion with a taller stone portal block in the S quadrant,
and one-storey plinths filling the rest of the OSM outline (the triangular courtyards either side of the pavilion
and the strips along the outer faces of the wings).

## Ground

DEM: 9.0 at the portal (front, y 109), 8.4–8.9 along Fifth Ave / Ruskin Ave / Tennyson Ave, rising to 11.1 at the
N corner (Langley side). Each volume's base is `ground_min − 1.0` (hidden below grade).

## Objects (`CLAPP_HALL_MASSING`), measured tops

All tops are lidar point medians (p5–p95 given in `src/massing.py`). Volumes overlap; the ray-cast top wins.

| Object | Plan (grid G unless noted) | Top Z | Storeys over ~9.0 grade |
|---|---|---|---|
| `M_PlinthW` | u −407.35..−400.9, v 540.6..561.8 | 12.60 | 1 (parapet 12.9 on outer edges) |
| `M_PlinthW_Unit` | u −407.2..−405.6, v 549.6..555.4 | 13.75 | rooftop box/skylight on the W strip |
| `M_PlinthSW` | SW courtyard triangle, u −400.85.., v 530.1..543.8 (rest inside the pavilion) | 13.20 | 1, wall at u −400.7 rises to 14.1 |
| `M_PlinthE` | E courtyard, u −390.3..−376.8, v 520.4..531.5 | 13.20 | 1 |
| `M_PlinthSE` | strip v 513.55..516.9 along the E wing's SE face, wraps the E corner to v 520.3 at u −364..−359.05 | 12.60 | 1 |
| `M_Pavilion` | **world** x −655.0..−640.0, y 111.5..138.5 | 16.57 | 2 |
| `M_Portal` | **world** x −653.0..−642.5, y 111.5..116.8 | 17.54 (front parapet edge 18.2) | portal block |
| `M_WWing_Step` | u −404.0..−400.9, v 543.7..555.3 | 19.89 (parapet 20.9) | 3, a terrace on the W wing's SW face |
| `M_WWing` | u −401.0..−376.9, v 543.7..561.8 | 23.52 | 4 (NW strip and W corner) |
| `M_WWing_End` | u −401.0..−396.3, v 543.7..555.5 | 24.85 | |
| `M_WWing_EndTop` | u −400.6..−396.3, v 549.5..555.5 | 25.42 | |
| `M_WWing_Core` | u −396.3..−376.9, v 543.7..560.1 | 24.85 | parapet ring of the upper roof |
| `M_WWing_Upper` | u −396.1..−376.9, v 545.6..551.6 | 26.79 | 5 |
| `M_WWing_UpperN2` | u −396.1..−376.9, v 551.6..557.3 | 27.20 | 5 |
| `M_WWing_UpperN` | u −384.5..−376.9, v 557.3..559.5 | 26.78 | |
| `M_WWing_Glass` | u −396.1..−384.5, v 557.3..559.4 | 25.30 | **sloped glazing** 23.4→26.2 (skylight) |
| `M_WWing_Ridge` | u −396.1..−376.9, v 547.7..551.6 | 28.24 | ridge / clerestory along the wing |
| `M_EWing` | u −376.9..−359.05, v 516.9..544.0, notch u > −364 below v 520.3 | 19.85 (parapet 20.9) | 3, a roof terrace ring |
| `M_EWing_CoreS` | u −375.0..−361.8, v 522.6..531.2 | 23.05 | greenhouse bay S |
| `M_EWing_CoreN_W` | u −375.0..−372.0, v 531.2..543.2 | 22.35 | greenhouse bay N, low side of the slope |
| `M_EWing_CoreN` | u −372.0..−361.8, v 531.2..543.2 | 23.45 | greenhouse bay N |
| `M_EWing_RidgeS` | u −367.2..−364.6, v 526.5..531.2 | 25.00 | glass ridge |
| `M_EWing_RidgeN` | u −366.0..−363.6, v 531.2..543.2 | 25.10 | glass ridge |
| `M_Tower` | u −377.0..−359.2, v 543.9..561.8 | 30.41 | NW ledge 1.7 m deep (v 560.1..561.8) |
| `M_TowerTop` | u −377.0..−359.2, v 543.9..560.1 | 32.57 | 6 + parapet |
| `M_TowerTopN` | u −363.3..−359.2, v 560.0..561.8 | 32.57 | N corner keeps full height |
| `M_StackHousing` | u −364.0..−360.5, v 549.8..558.4 | 34.50 | mechanical housing on the NE edge |
| `M_Stack_0..3` | octagons r 0.75 at u −361.5, v 551.3 / 553.5 / 555.6 / 557.6 | 37.40 | exhaust stacks (lidar max 37.7) |

World corners (for orientation): tower S (−647.15, 138.41), E (−634.17, 150.60), N (−646.42, 163.65),
W (−659.40, 151.46); W wing S (−664.50, 121.84), W (−676.89, 135.03); E wing S (−628.59, 118.80), E (−615.58,
131.02); plinth W corner (−681.52, 130.68), plinth E corner (−613.29, 128.58); pavilion front corners (−655.0,
111.5) and (−640.0, 111.5).

## Elevations and materials (3D obliques)

- **Material**: tan textured limestone everywhere (`MAT_Limestone`, matched to the Cathedral of Learning). Flat
  roofs are light grey membrane. Window frames aluminium (silver).
- **South front (world −Y, Fifth Ave)**: the 2-storey pavilion with the projecting **stone portal block** in the
  middle, x −653.0..−642.5 (10.5 m wide), 5.3 m deep, top 17.5 with an 18.2 front parapet. The main entrance is in
  this portal (stainless steel doors behind a tall stone frame; the 3D view shows a deep recessed opening with
  vertical piers). The pavilion's flanks run back on world x −655.0 and −640.0 until they meet the wings. A
  paved triangular forecourt with trees (2004) lies in front; the lidar shows its trees at (−641, 107), (−636, 110).
- **Setbacks**: every tier is a limestone wall with a plain coping; the wings step back in 1–2 m terraces (W wing:
  19.9 terrace on the SW face, 23.5 / 24.9 / 26.8–27.2 / 28.2 tiers; E wing: 19.85 terrace all round a glass
  greenhouse roof). Expect parapets 0.5–1.0 m above each deck (edge points at 20.9 over 19.85 decks, 12.9 over
  12.6).
- **Tower**: tall vertical window strips between limestone piers (Collegiate-Gothic/Deco verticality like the
  CoL), 5–6 bays per face from the obliques; top 32.57 with a plain parapet; a row of 4–6 round **exhaust stacks**
  on a housing at the NE edge (silver/grey).
- **Greenhouses / skylights**: the E wing's upper roof is a ridged glazed greenhouse (two bays, ridges at 25.0–25.1,
  eaves ~22.3–23.0); the W wing has a long glazed sloped skylight strip on its NW side (u −396..−384.5, v
  557.3..559.4) and a ridge at 28.2. Use `*Glass*` materials for these.
- **NE (Ruskin Ave) and NW (Langley side) faces**: punched/vertical windows in limestone; the NW face of the tower
  and W wing butts the Langley connectors (see below), so it is mostly hidden.
- Floor-to-floor ~3.6–3.9 m (6 storeys in 23.6 m from the 9.0 grade to the tower roof).

## Neighbours: joining cleanly

- **Langley Hall** (`way/154400674`, a separate hero in this run): its outline shares Clapp's NW face on the line
  v 561.8 between u −373.3 and −363.7 (world (−656.7, 153.9) → (−649.7, 160.5)). Its tall block (34–36 m) stands
  just beyond, u −375..−362, v 562..572. Clapp's massing stops at v 561.8; Langley should start its wall there.
- **Life Science Annex** (`way/154400668`): its SE face is at v ≈ 575, 13 m beyond Clapp's NW face. The gap holds
  low links that belong to no OSM outline: a 17.3 roof at u −394..−390, v 568..570 (world ≈ (−674, 145)), a 13.7 /
  12.3 strip at u −388..−376, v 562..570 (world ≈ (−661, 154)) and a 13.6 roof NE of Langley (world ≈ (−648, 166)).
  They are not modelled here (outside every outline).

## Verify (hero.mjs verify)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.61, `cells_model_only_beyond_1m` 0, `iou_osm` 0.970,
`iou_lidar_tolerant` **0.878** (gate 0.95). All 294 lidar-only cells are outside the Clapp outline
(`src/iou_audit.py` → `renders/review/lidar_only.json`): 184 tree-like columns (street trees on Fifth Ave, Ruskin
Ave and Tennyson Ave and the forecourt trees), 38 inside Langley Hall's outline, and 72 flat cells that are tree
crowns with few returns or the unowned links listed above. No lidar-only cell is inside the Clapp outline. The
export pass needs `--accept-iou "trees around the building, Langley Hall and the unowned Langley/Annex links
inside the 6 m verify buffer; 0 lidar-only cells inside the outline"`.

## Uncertainties

- Window bay counts and the exact portal design are from 3D obliques only; check Street View from Fifth Ave
  (front) and Ruskin Ave (NE face).
- The greenhouse/skylight shapes are flat-topped boxes here; the real roofs are sloped glass (see the tops above).
- The 13.75 box on the W plinth (`M_PlinthW_Unit`) may be a skylight rather than a unit.
- The 404-seat lecture hall is probably behind the pavilion/plinth; not visible outside.

## Scripts

- `src/massing.py`: builds the massing and runs the verify (re-runnable, saves the .blend).
- `src/lidar_probe.py` (raster / box / edges / section, `TH=43.2` for grid G), `src/charmap.py` (banded top-surface
  map), `src/lowmap.py` (fine z window map), `src/iou_audit.py` (classifies lidar-only cells).
- Renders of the lidar: `renders/raster_all.png`, `renders/raster_rot.png`, `renders/sec_*.png`.

## Facades (pass 2, `src/facades.py`)

Imagery (reference only, nothing saved or traced): Street View on Fifth Ave in front of the forecourt (Oct 2024: portal,
pavilion, SE faces of both wings, tower penthouse, inscription), on Tennyson Ave (Sep 2022: SW plinth and W wing) and
on Ruskin Ave (Aug 2021: NE face of the E wing and the tower, the 4 exhaust stacks); Google 3D top-down.

How it is built: `facades.py` re-execs `massing.py`, then finds every **exposed wall run** on its own. For each
massing edge it samples, 0.35 m outside, whatever is there (another volume's roof, Langley Hall's block, or the
DEM), so each run is the visible strip of that wall. Each run gets:
- a limestone skin **0.20 m proud** of the lidar wall line with real holes, so the glass sits 0.17 m back on the
  massing plane. Corners are closed (skins run +0.2 at convex corners and −0.2 at concave ones, with end caps);
- window bands at absolute heights, taken from Street View (Ruskin Ave gives the clearest, 7 bays on the E wing):
  - A, ground storey: sill 10.25, head 12.05, 1.35 wide, 3×3 aluminium lites, one per ~3.4 m bay. Windows are
    skipped where the slope (NW face, N corner at 10.3–11.1) would bury them;
  - B, the two storeys over the plinth roof: one tall bay per 3.4 m, 1.45 wide. Lower window 13.55–15.55, a light
    spandrel panel (`MAT_WhitePanel`) to 16.65, upper window to 18.65 (3×4 lites);
  - C and D, storeys 4 and 5: tower windows 1.3 × 2.1 on a 3.6 m bay (5 per face). The W wing tiers get small
    attic windows, 1.0–1.05 wide;
- stone sills; a base course to 9.75 on runs that meet the ground; a string course at 12.55–12.85 wherever a run
  passes the plinth roof line; parapets with copings using the measured edge heights: plinths +0.3, the 19.85 E wing
  terrace +1.05 (lidar edge 20.9), the W wing step +1.0, W wing +0.45, others +0.35. No parapet goes where a
  stacked volume carries the wall on up.
- **Tower penthouse**: Street View shows the tower's limestone ending under a plain cornice about 5 m below the top,
  with a light grey ribbed metal penthouse above. It is modelled as limestone to `Z_PH` 27.6 (5 storeys of 3.6 m
  from 9.3, plus 0.3), a cornice at 27.3–27.6, then `MAT_MetalPanel` to 32.57 with lighter vertical panel strips
  (2.3 m pitch). The housing and the 4 stacks get banded caps to 37.55 (DSM max 37.64).
- **Greenhouse and skylights**: the E wing core and ridge volumes have `MAT_SkylightVaultGlass` walls and roof
  glazing 3 cm above their tops, with mullions every 1.2 m. `M_WWing_Glass` is now a sloped NW-light skylight
  (26.2 at v 557.3 down to 24.95 at v 559.4) with a glass top and 11 mullions.
- **Langley Hall** contact (u −375..−362 on v 561.8) is plain massing with no skin or windows: Langley's lane owns
  that wall.

### Fifth Ave front: pavilion and portal (custom)
- Pavilion flanks (x −655..−653, −642.5..−640): blank limestone, base course, parapet to 16.87.
- Portal (x −653..−642.5): the face rises from the landing to the **18.2 front parapet**. It has 4 piers, 0.25 m
  proud (outer piers 1.0 m wide, inner 1.4 m), each topped by a carved shield block (16.2–17.1). Between them are
  3 openings 1.9 m wide and 3.8 m high (9.3–13.1), 1.1 m deep. In each opening are two stainless-and-glass door
  leaves (2.25 m), a transom bar and a 2×2 transom. Above each opening is a 0.9 m square stone panel (14.1–15.0).
  Four lanterns hang on the piers beside the outer doorways (11.85–12.5).
- To make the recesses real, `M_Pavilion` is split: `M_Pavilion_Base` (ground → 13.1) has its plan notched to the
  door plane y 112.4, and `M_Pavilion` (13.1 → 16.57) keeps the full rectangle, so the roof is unchanged for verify.
- Inscription `SIGN_1` across the attic band (17.32–17.86): "GEORGE HUBBARD CLAPP HALL". The Fifth Ave pano reads
  "GEORGE HUBBARD CLAPP"; a street tree hides the last word in every pano. "HALL" is assumed from the building's name.
  For the integrate step, a `data/signs.json` entry such as `{ "font": "roman", "effect": "carved" }` would suit
  (that is a shared file, so this lane did not edit it).

### Entrances
| Entrance | Faces | Where | Sill | Modelled |
|---|---|---|---|---|
| Main portal, 3 doorways (2 leaves each) | Fifth Ave forecourt (world S) | door plane y 112.4, doorways x −652.0..−650.1, −648.7..−646.8, −645.4..−643.5 | landing 9.30 | yes: 5 risers of 0.15 m (0.40 m treads) from 8.55 at y 105.0 to the landing at y 106.6. Landing 106.6..111.3 and into the recesses, x −656.4..−638.6. Cheek blocks 9.6 at both ends. 4 rails (x −656.1, −649.4, −646.1, −638.9, `cm_collide 0`) |
| Side doors / loading | not confirmed | trees hide the SW plinth (Tennyson Ave) in Street View. There is a handrail near its S end (about world (−676, 126)), which may be a side door. The NE corner on Ruskin Ave has a limestone service enclosure and a transformer | – | no (uncertain). Today the complex is entered mostly through Langley / Crawford |

### Landscape hand-off
- Forecourt in front of the portal (world x −662..−630, y 86..105): paving at about 8.5–8.6, benches and the
  forecourt trees (−641, 107), (−636, 110). The DEM rises smoothly from 8.5 to 9.2 under the steps, so the lower
  1–2 risers sit up to 0.15 m below the DEM surface. The landscape spec should flatten the paving to 8.55 at the
  foot of the steps (y ≤ 105).
- Lawns on the Tennyson Ave side (SW) and the Ruskin Ave side (NE). The limestone service enclosure wall about
  1.6 m high, with a transformer, near the tower's NE face at about world (−615, 140) is outside the outline.

### Uncertainties (facades)
- Bay counts on the SW (Tennyson) and NW faces are inferred, since trees and the Annex links hide them. The
  Tennyson pano suggests grouped triples of narrow windows on part of the W plinth.
- Tower window counts (5 per face per storey) are generic; Street View shows fewer, narrower tower windows on the
  NE face.
- The penthouse base height (27.6) is estimated from Street View proportions, ±1 m.
- The pavilion side walls are left blank (probably the lecture hall).

### Result
13,902 triangles, 8 materials (`MAT_Limestone`, `MAT_RoofMembrane`, `MAT_MetalPanel`, `MAT_MetalDark`, `MAT_Glass`,
`MAT_MullionSilver`, `MAT_SkylightVaultGlass`, `MAT_WhitePanel`), 110 windows, `SIGN_1`. `hero.mjs stats` passes:
SHADOW 520/3000, COLLIDER 8,564/16,000. Verify: median 0.03, p95 0.64, model-only cells 0, iou_osm 0.956 (the
0.2 m skin), iou_lidar_tolerant 0.884 (up from 0.878; the same waiver applies at export). Check renders are in
`renders/facades/` (front, portal, steps, ruskin, tennyson, sw_court, se_court, air_s, air_n).

## Export pass changes (after review)

See REVIEW.md, "Fixes after review". The massing table above is superseded for these rows:
- `M_WWing_UpperN2`: an L at 27.20. The strip u −396.1..−384.5, v 551.6..552.9 (gutter deck) plus u −384.5..−376.9, v 551.6..555.4.
- `M_WWing_UpperN`: u −384.5..−376.9, v 555.4..559.5, 26.78.
- `M_WWing_Glass`: u −396.1..−384.5, v 552.9..559.4, a north-light ridged glass roof: 27.2 at v 552.9 → ridge 28.1 at
  v 553.8 → 25.3 at v 559.4 (`MAT_SkylightVaultGlass` top, limestone gable ends). Built in massing.py (`prof`).
- `M_WWing_Ridge`: from v 547.5.
- `M_EWing_CoreS`: limestone with a membrane roof (not a greenhouse). `M_EWing_RidgeS`: a metal rooftop unit. Only
  the E wing's N bay is glass.
- Langley contact: no skin only on u −373.0..−363.1 above 15.0 (`Z_BRIDGE`, the bridge soffit); skin below.
- Manifest: `data/heroes/clapp_hall.json` (`cmu: false`, 3 viewpoints, no hideProcedural: the 6 parts are
  auto-parts of way/154400669).
