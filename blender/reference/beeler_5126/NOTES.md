# 5126 Beeler St (`beeler_5126`, OSM way/544174164): massing notes for the facade pass

Private house in Squirrel Hill North, on the SE side of Beeler St between Forbes Ave and Penton Rd. **Not CMU
(`cmu:false`).** Never record residents' or owners' names anywhere (manifest, signs, notes). There is no sign to
model; the house number "5126" is on the right-hand (SW) brick porch pier (Street View). Neighbours: 5124
(way/544174211, buff brick, 1.6 m SW of the SW wall), 5130 (way/544174210, dark brick, 1.1 m NE of the NE side
projection); 544174208 two doors SW is the tall white-sided one.

**Correction to the brief:** the main roof is **side-gabled**, not hipped. The lidar ridge runs at full height
(9.0 m) right out to both rakes (prof2/prof3: returns at u -3.9 and +4.3 reach 8.9-9.1 m at the ridge line),
Street View from the NE (heading 200, Nov 2024) shows the NE gable end with an attic window, and the Google 3D
obliques show the gable ends. Only the porch roof is hipped.

## Frame

- World: X east, Y north, Z = NAVD88 - 272. Heights below are `h = Z - 19.60` (median bare earth of ref.json).
- Grid G (all scripts): origin O = (665.52, -89.78) (the OSM rectangle's centre), rotated **35.2 deg**:
  `u = dx cos + dy sin` (+u = **NE**, along Beeler St), `v = -dx sin + dy cos` (+v = **NW**, toward Beeler St).
  World from grid: `x = 665.52 + u cos35.2 - v sin35.2`, `y = -89.78 + u sin35.2 + v cos35.2` (`G()` in massing.py).
  The house is turned 1.6 deg from the OSM rectangle (36.8 deg); 35.2 is the SW wall line (fit u = -0.008 v - 3.43,
  59 wall returns, median |res| 0.04 m) and makes the ridge level along u.
- Facing the house from the street (looking SE): **left = NE (+u)**, **right = SW (-u)**.

## Measured volumes (grid G; lidar USGS 3DEP 2024; scripts in `src/`)

| Element | u | v | h (Z = 19.60 + h) | Evidence |
|---|---|---|---|---|
| Walls (brick body) | -3.43 .. 3.85 (7.28 m) | -6.03 .. 2.45 (8.48 m) | base Z 19.02 | wall-return stacks: SW u -3.43, NE 3.82-3.85, rear v -6.02..-6.05; front = rear overhang mirrored, porch roof returns end at v 2.4 |
| Main roof, side gable | rakes -3.95 / 4.40 | eaves 3.05 (front) / -6.62 (rear) | ridge 9.06 at v -1.82; eaves 6.07 / 6.04 | median profile below; overhangs 0.60 front, 0.59 rear, 0.52 SW rake, 0.55 NE rake |
| Roof slab depth | | | 0.25 (shingle to soffit) | assumed (fascia ~0.2 in Street View) |
| Front dormer (gable to the street) | walls -0.98 .. 1.25, roof -1.13 .. 1.40 | face 2.20, roof edge 2.40, ridge dies into the main roof at v -1.04 | ridge 8.58 at u 0.13, dormer eaves 7.86 | 129 returns above the front plane; two slope fits (0.64 / 0.50) meet at u 0.12 h 8.58 |
| Chimney (brick, through the front slope at the NE gable) | 3.27 .. 3.97 | -0.82 .. 0.08 | top 9.70 (one 9.79 return: flue pot) | 12 cap returns 9.53-9.74 |
| Porch roof (low hip, full width) | -4.00 .. 4.40 | 2.45 (wall) .. 5.95 | eave 3.30, top at the wall 3.88, soffit 3.08 | plane over 271 returns h = 4.253 - 0.160 v (med \|res\| 0.04); side hips ~0.2 |
| Porch floor | -3.70 .. 4.10 | 2.45 .. 5.75 | top 0.95 (Z 20.55) **guessed** ±0.2 | not visible to lidar; four steps up from the walk in Street View; yard ~Z 19.85 |
| NE side projection (one storey, red-painted) | 3.85 .. 4.68 | -5.75 .. -1.75 | shed roof 3.66 at the wall -> 3.32 outside | 35 returns h 3.27-3.74 falling outward; Street View heading 200 |

Main-roof median profile (u -3.3 .. 3.0, dormer and chimney excluded; h p50 per 0.4 m of v):
v 3.0 6.23 (fascia) | 2.2 6.66 | 1.4 7.10 | 0.6 7.63 | -0.2 8.16 | -1.0 8.65 | -1.8 9.03 (ridge) | -2.6 8.62 |
-3.4 8.09 | -4.2 7.61 | -5.0 7.10 | -5.8 6.65 | -6.6 6.16 (fascia). Front pitch 0.614 (31.5 deg), rear 0.630 (32.2 deg).

Porch roof (median h per 0.25 m cell): front edge v 5.75-6.0: 3.26-3.43 across the whole width; at v 3.0: u -3.75
3.39, -2.0 3.78, 0.0 3.89, 2.0 3.72, 3.5 3.46, 4.0 3.44, i.e. hips on both short sides. Highest returns at the wall
(v 2.5) 3.9-4.6 are hits on the wall / window heads under the porch roof.

## Massing objects (`BEELER_5126_MASSING`, 124 triangles, all closed)

| Object | What | Z range |
|---|---|---|
| `M_Body` | walls + both gable ends, pentagonal prism up to the roof's underside | 19.02 - 28.46 |
| `M_Roof` | side-gable slab, rake to rake, eave to eave (shingle top, white soffit/fascia/rake ends) | 25.39 - 28.66 |
| `M_Dormer` | dormer face + cheeks (pentagon along v, buried in the roof) | 26.04 - 28.03 |
| `M_Dormer_Roof` | dormer gable slab | 27.28 - 28.18 |
| `M_Chimney` | brick stack | 26.82 - 29.30 |
| `M_Porch_Roof` | hipped porch roof against the front wall | 22.68 - 23.48 |
| `M_Porch_Floor` | porch platform (knee walls, piers, steps go on it in the facade pass) | 19.02 - 20.55 |
| `M_Side_NE` | NE one-storey projection with shed roof | 19.02 - 23.26 |

Key world points: front wall corners SW (661.30, -89.76), NE (667.25, -85.56); rear corners NE (672.14, -92.49),
SW (666.19, -96.68); porch front corners SW (658.82, -87.22), NE (665.69, -82.38); ridge ends (663.34, -93.54) and
(670.16, -88.73); chimney centre (668.69, -88.00); dormer face centre (664.36, -87.91); NE projection centre
(671.17, -90.38).

## Elevations (Street View Nov 2024 headings 145 and 200, Google 3D obliques; Google imagery is reference only)

- **Materials**: dark red-brown brick on all walls (`MAT_BrickRed`, a darker red than mm_house), white painted trim:
  window frames/casings, porch fascia and beam, main and dormer fascias/soffits/rakes, dormer cheeks and face
  (light siding) (`MAT_TrimWhite`); dark grey asphalt shingles on all roofs (`MAT_RoofShingle`); stone or concrete
  sills; the NE projection is painted red siding/boards (`MAT_PaintRed`); concrete steps and porch floor.
- **Floor heights (estimates)**: ground floor level ~Z 20.55 (porch floor); second floor ~Z 23.6 (sills of the
  upper windows sit just above the porch roof, ~Z 24.0); attic floor ~Z 26.4 (eave plate Z ~25.8 at the walls).
  Storey height ~3.0 m.
- **Front (NW, faces Beeler St, wall plane v 2.45)**, left to right as seen from the street (u +3.85 -> -3.43):
  - Ground floor (behind the porch): a wide window, two or three sashes, left of centre (approx. u 2.1 .. 0.2);
    the front **door on the right** (approx. u -1.5 .. -2.4, centre world ~(662.56, -88.87)), with a sidelight or
    narrow window possible; concrete steps down from the porch in front of the door (u ~-1.2 .. -2.8, v 5.95 ..
    ~7.2, 4 risers).
  - Porch: square **brick piers** at both front corners (u ~-3.7 and ~4.1, ~0.5 x 0.5 m) and one beside the
    steps (~u -0.9), a brick knee wall (~0.9 m high, capped) between them, white boxed beam under the porch roof
    fascia. "5126" on the right-hand (SW) pier. A hammock and plants on the porch in 2024 (not modelled).
  - Second floor: two single double-hung windows with white frames, roughly centred over the bays (approx. u 1.8
    and -1.4, ~0.9 x 1.6 m, sills ~Z 24.0), stone sills.
  - Dormer: two small side-by-side windows in a white face; small gable with a white rake.
- **NE side (faces 5130)**: brick, windows on both floors (at least one second-floor window and one attic window
  in the gable with a window AC unit in 2024); a white downspout at the front corner; the red-painted one-storey
  projection on the rear half (v -1.75 .. -5.75) with a low shed roof; the chimney rises above the front slope near
  this gable.
- **SW side (faces 5124, 1.6 m gap)**: brick, regular windows (not seen clearly; keep to 2-3 per floor), gable
  with an attic window, mirror of the NE gable.
- **Rear (SE)**: brick; under a tree in all imagery. Lidar shows a small stoop / door hood with steps at u -1.7 ..
  -0.6, 0.9-1.5 m behind the rear wall (returns 1.7-3.7 m): a rear door there.

## Not modelled in the massing

Rear stoop and door hood (above), the 1.6-1.8 m fence line along the NE lot line behind the house (u 4.0-4.5,
v -7 .. -13), the shrub in front of the porch (returns 1.75 m at u 1.3-2.1, v 6.0-6.6) and the large bush below
the porch, the tree over the SW rear corner (crown 9-14 m from v -4.5 rearward at u < -2), the window AC, the
neighbours.

## Lidar check

`node scripts/hero.mjs verify beeler_5126` (massing only): `iou_lidar_tolerant` 0.527, `roof_residual_median_abs`
0.219, `p95` 0.369, `roof_bias_median` -0.219, `cells_model_only_beyond_1m` 0, cells compared 11.

- **IoU**: `src/iou_cells.py` classifies all 124 lidar-only cells: 43 tree crown (the big tree behind the SW rear
  corner and the rear yards, 11-14.5 m), 42 neighbour 5124 (way/544174211), 34 neighbour 5130 (way/544174210),
  2 tree over 5124, 3 low smooth cells (5130's porch / side shrubs, one 5130 roof cell just outside its OSM
  outline). None is 5126 structure; 0 model-only cells. The house is 7.3 m wide with neighbours 1.1-1.6 m away,
  so the 6 m verify window is mostly neighbours. This needs `--accept-iou` at export, e.g.: "124 lidar-only cells,
  none 5126 structure (src/iou_cells.py): 76 the neighbouring houses 5124 and 5130 (1.1-1.6 m away), 45 tree
  crowns (the tree over the SW rear corner, rear yards), 3 low shrub / porch cells; 0 model-only cells".
- **Roof residual**: the 11 compared cells are all on the ridge, where the DSM (maximum return per 1 m cell)
  reads 0.2-0.4 m above the slope at the cell centre on a 0.61-0.63 pitch, so the bias is by construction
  (scobell_house and henderson_house show the same -0.19). `src/pointcheck.py` casts a ray at every raw return
  over the model instead: 1,906 roof returns, median |r| **0.048 m**, p95 0.139 m, bias -0.038 (main roof 0.052 /
  0.131 over 1,354; porch roof 0.032 / 0.081 over 364; dormer roof 0.058 median; NE projection 0.015). The chimney
  shows +0.4 because returns on its faces fall inside its plan square.

## Sources

- USGS 3DEP lidar PA_17County_D24 (2024, QL1), via ref.json.
- Google Street View (Nov 2024) and Google Maps 3D / top-down: reference only, never saved or traced.
- OSM way/544174164 (building=yes, no name).

## Uncertainties

- Porch floor height (Z 20.55 ± 0.2), the exact door and window positions (from one Street View frame, ±0.3 m),
  the SW side and rear window layouts (not seen), the front wall plane (v 2.45 ± 0.15: inferred from the rear
  overhang and where the porch-roof returns stop).
- The NE projection's use (side entry or bay): it is a one-storey red-painted box with a shed roof, ~0.8 m deep.

## Facades (pass 2, `src/facades.py`)

Re-runnable: re-execs `massing.py`, rebuilds every other child of `BEELER_5126`, box UVs (1 unit = 1 m), runs the
lidar check, saves. Every brick wall is a skin 0.10 m proud of its massing face with recessed openings (glass 0.015 m
out), so the massing stays the shadow / collider source.

**Evidence** (Street View Nov 2024; reference only, nothing saved or traced):
- Front, square on from across Beeler St (pano at world ~(652.2, -72.7), heading 146, fov 30, pitch 88 and 100).
  Measured on the wall plane at 75.8 px/m (the 7.28 m wall spans 552 px) and on the porch-front plane at 84 px/m:
  upper windows centred u 1.86 / -1.45 (casing 1.2 x 1.42 m); ground twin window centred u 1.25 (1.9 m over its
  casing); front door u -1.61 (0.86 x 2.0 m, dark leaf, white casing); piers u 3.50..4.10, -1.08..-0.48,
  -3.55..-2.95 (0.6 m); steps between the middle and the right pier with a black pipe handrail on the right;
  "5126" in light numerals on the right (SW) pier's front face 0.83 m above the porch floor.
- From the NE (5132 Beeler, heading 200) and the SW (5120 Beeler, heading 115): both side gables with white rake
  boards and boxed cornice returns; a second-floor window near the front of each side wall; an attic window in the
  SW gable; the chimney off the front slope at the NE gable; white downspouts at the front corners; a light concrete
  foundation band.

**Porch floor (massing change):** the door sill sits 3.27 m below the upper-window sills and 4.95 m below the eave
soffit, which puts the porch floor at Z 20.43-20.45. `PORCH_FLOOR_H` is now 0.85 (Z 20.45, was a guessed 20.55 ± 0.2).
The lidar can't see the porch floor, so verify is unchanged. With the walk at 19.75 (DEM), that gives 4 risers of
0.175 m.

**Levels:** ground-floor windows Z 21.20-22.55 (under the 22.68 porch soffit); upper windows 23.75-25.05; white
frieze 25.15-25.40 under a level boxed soffit (Z 25.40) that runs out under the rakes as the cornice returns; attic
windows 26.55-27.45; dormer windows 26.45-27.17; concrete foundation band up to 20.20 on the sides and rear, with
basement windows 19.75-20.10.

**Modelled:**
- Front (NW): two 3x2-over-1 double-hung upper windows; a twin window behind the porch; a three-panel dark door
  with a white casing and a porch light; a white frieze; downspouts at both corners down to the porch roof.
- Porch: three brick piers with concrete caps; a white boxed beam along the front and back to the wall on both
  sides; brick knee walls (0.85 m, concrete cap) on the front left of the middle pier and on both sides; 3
  concrete treads plus the porch floor (4 risers); a black pipe handrail; `SIGN_1` with text "5126" (a thin
  brick-coloured panel on the SW pier's front face, drawn with the light hero default).
- Gables (NE / SW): windows on both floors, an attic window centred under the ridge, basement windows.
- NE projection: red boards, white corner boards and fascias, one window on its NE face.
- Dormer: light lap-siding face, two small windows, white rakes (massing).
- Rear (SE, never seen; typical for the type): a back door at the lidar stoop (concrete stoop plus 2 steps, a
  shingled shed hood at Z 23.05-23.30 on white brackets), a kitchen window and one more ground window, two upper
  windows plus a small bath window, two basement windows.
- Roof: a level boxed soffit at both eaves, white gutters with downspout heads, a ridge cap, a concrete chimney cap
  and two flue tiles (top Z 29.40, matching the 9.79 m flue return).

**Collections:** `BEELER_5126_FACADE_NW/SE/NE/SW`, `_PORCH`, `_ROOFS`, `_TRIM_DETAIL` (all `cm_collide = 0`),
`_SIGN_DETAIL`. Materials (7, within the 8-mesh pack budget): `MAT_BrickRed`, `MAT_RoofShingle`, `MAT_TrimWhite`,
`MAT_PaintRed`, `MAT_Concrete`, `MAT_GlassDark`, `MAT_MullionDark`.

**Checks:** `hero.mjs stats` ok: 2,643 triangles, 26 objects, SHADOW 124 tris, COLLIDER 1,780 tris. `hero.mjs
verify` is unchanged from the massing pass: `iou_lidar_tolerant` 0.5267 (neighbours and trees, `--accept-iou`
reason above), `roof_residual_median_abs` 0.219 (ridge-cell bias), p95 0.369, 0 model-only cells, `model_max_z`
29.40. `src/pointcheck.py` over 1,910 returns: median |r| 0.048 m, p95 0.144 m (the chimney cap reads +0.36 over 24
returns, which hit its faces).

**Renders** (`renders/fac_front.png`, `fac_ne.png`, `fac_sw.png`, `fac_porch.png`; WORKBENCH, eye 1.6 m above the
DEM at the three pano spots): the composition matches Street View. Openings, piers, steps, the frieze, the cornice
returns and the chimney are where the photos show them.

**Uncertainties:** both side walls' ground floors and the whole rear were not seen, so those windows are typical
for the type (±0.5 m); the ground-floor twin window's ornamental upper lites are simplified to a 2x2 muntin grid;
the hammock, plants, window AC and the big shrub in front are not modelled (the shrub is a landscape item).
