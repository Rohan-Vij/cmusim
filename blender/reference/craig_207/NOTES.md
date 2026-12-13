# 207 S. Craig St. / Crepes Parisiennes (OSM way/173057615), `craig_207`: massing notes

Not CMU (`cmu:false`). OSM: building=retail, amenity=fast_food, cuisine=crepe, name "Crêpes Parisiennes", addr 207 South
Craig Street, 125 m2. East side of S. Craig St between Fifth Ave and Winthrop St; the street front faces west. It is the
northernmost of a row of four attached flat-roofed brick row houses (207, 209 = way/173057616, way/173057617, and the
Winthrop corner way/173057618 "Michael J. Feigel, DMD"). 205 S. Craig (craig_205: red-clad storefront addition with the
coloured-diamond railing, then the slate-roofed house) is N across a 0.35-0.5 m gap. Zebina Way (alley) is behind.

Architect / year: not found (19th-c. Oakland row house, a later storefront). Height from lidar: front roof 16.3 over
sidewalk 6.2 = 10.1 m; two brick storeys + a slate mansard storey on the street front.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. `python blender/reference/craig_207/src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. `python .../prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
- `src/audit.py` (run in Blender): classifies the verify check's lidar-only cells by owner (`src/_audit.json`), then a
  raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 6.03-6.72 (sidewalk ~6.18). `Z_BASE` 5.73.
- Grid G = world rotated +5.07 deg CCW (the OSM outline's long edges, 5.074 / 5.104 deg):
  - `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear, Zebina Way), -u = the S. Craig St front, +v = north (205). All tables below are in G.
  - craig_205 uses 4.957 deg: at u -260 its v values are 0.51 m lower than here (v207 = v205 + 0.51), its u values
    0.29 m lower. 205's addition street face (-266.15 in its frame) is u -265.86 here.
- OSM outline in G: u -265.61..-244.14, v 139.92..145.75 (a rectangle; the vertex at u -249.51 on the S edge is where
  209's outline ends).

## Measured (USGS 3DEP 2024 lidar, 19,507 returns in ref.json)

| Part | Measure | Evidence |
|---|---|---|
| S side | party wall with 209 at v 139.92 (OSM); roofs run on at the same height, no seam | grid.py |
| N side | wall face v 145.66: N parapet returns 16.55-16.60 at v 145.38-145.65, wall-face returns below it; 205's gutter from v 146.2 | prof.py v |
| street front | flat ledge z 13.72-13.84 from u -266.30 to -265.65 = box cornice top + gutter; brick face set at u -265.98 (cornice projects 0.34) | prof.py u, Street View |
| mansard | 62 deg (slope 1.88): foot 13.75 at u -265.65, top 16.25 at u -264.32 | returns off the dormer |
| dormer | gabled, v 142.22..143.36 (centre 142.79), front face u -265.60, side eaves 15.3-15.5, ridge 15.81-15.85 | 12 returns 0.6-1.4 m above the mansard |
| main flat roof | z = -659.356 - 5.18634 u - 0.0099556 u^2 + 0.00198 v (412 returns, med abs res 0.013): 16.23 at the mansard top, crown 16.38 at u -260.47, 16.18 at the rear wall u -256.00 | fit |
| N firewall parapet | u -264.32..-256.0, v 145.45..145.66, top 16.58 | 7 returns |
| chimney | N party wall, u -262.92..-261.98, v 145.02..145.66, top 17.52 | 6 returns 16.95-17.52 |
| rear step | strip u -256.02..-255.32 behind the main rear wall, top 15.40 (returns 15.0-15.7) | grid.py |
| shed block | u -256.0..-249.85, v 139.92..144.10; roof z = 85.342 - 0.4985 v - 0.0012 u (183 returns, med abs res 0.016): 15.89 at the S wall, 13.80 at the N edge (slopes down to the N, 26.5 deg) | fit |
| shed rear parapet | u -250.25..-249.85, top = shed plane + 0.25 (returns 15.9-16.0 at v 140-141, 14.4-14.9 at v 142.5-143.5) | grid.py |
| wedge | u -256.0..-255.0, v 144.10..145.66, top 15.10 falling to 13.65 at u -255.0 (stair / skylight roof) | grid.py |
| low roof / light well | u -255.0..-249.85, v 144.10..145.66, z 10.72 (51 returns 10.68-10.75) | grid.py |
| rear annex | u -249.85..-244.50, v 139.95..145.68, deck roof z 10.98 flat (med abs res 0.02); railing returns to 12.0 on its edges; E edge: last deck returns u -244.64 under the big tree crown (z 16-21), OSM -244.14 | prof.py |
| exhaust stacks | returns 16.6-17.04 at u -249.98..-249.18, v 141.49..142.13 (one stack + cap, top ~17.0); one return 16.64 at u -251.06, v 140.52 (the second, lower stack?) | raw points |

## Objects (collection `CRAIG_207_MASSING`, 11 meshes, 148 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Main | u -265.98..-256.00, v 139.92..145.66 | 5.73 .. 16.38 | prism along v: brick walls to 13.75, a 0.33 m trim ledge, slate mansard face (u -265.65..-264.32), crowned membrane roof |
| M_Cornice | u -266.32..-265.96, full width | 13.20 .. 13.75 | cream box cornice (MAT_TrimWhite); brackets / dentils are facade detail |
| M_Parapet_N | u -264.32..-256.00, v 145.45..145.66 | 15.93 .. 16.58 | brick firewall parapet |
| M_Chimney | u -262.92..-261.98, v 145.02..145.66 | 16.02 .. 17.52 | brick |
| M_Dormer | u -265.60..-264.45, v 142.22..143.36 | 13.85 .. 15.85 | gable dormer: white-trim cheeks/face, slate roof; the window is facade detail |
| M_RearStep | u -256.02..-255.32, v 139.92..144.10 | 5.73 .. 15.40 | |
| M_Shed | u -256.02..-249.85, v 139.92..144.10 | 5.73 .. 15.90 | shed roof down to the N |
| M_Shed_Parapet | u -250.25..-249.85, v 139.92..144.10 | to shed + 0.25 | rear brick parapet (Street View shows it stepping down to the N) |
| M_Wedge | u -256.02..-255.00, v 144.10..145.66 | 5.73 .. 15.10 | |
| M_LowRoof_N | u -255.00..-249.85, v 144.10..145.66 | 5.73 .. 10.72 | light well / low roof N of the shed |
| M_Annex | u -249.87..-244.50, v 139.95..145.68 | 5.73 .. 10.98 | rear annex, tan siding (MAT_SidingTan), deck roof |

World coordinates (x, y): front centre at the brick face (-277.56, 118.73); front NW corner (-277.81, 121.58), SW
corner (-277.30, 115.87); storefront centre (-277.65, 119.74); door (-277.39, 116.82); dormer face (-277.18, 118.76,
z 15.85 apex); chimney (-274.27, 121.58, top 17.52); shed rear centre (-261.42, 119.36); stacks (-261.15, 119.19);
annex SE corner (-255.91, 117.80), NE corner (-256.42, 123.50).

## Facade notes (Street View Sep 2026 head-on from the W kerb of S. Craig, panos at 40.44605,-79.94880; Zebina Wy
Nov 2020 for the rear; Google 3D obliques for the roofs; all reference only, nothing saved)

Street (W) face, s = 145.66 - v (5.74 m wide). Scale estimated from the head-on view (~81 px/m at the 2nd floor).
- **Brick:** red running-bond brick (MAT_BrickRed, same as 205's house), a copper/red downspout at the N edge (s 0..0.15).
- **Ground floor (6.2-10.2):**
  - Storefront, s ~0.35..3.35 (v 145.31..142.31): dark green frames (a new `MAT_TrimGreen`, deep green ~(0.10, 0.25, 0.20)),
    six tall glazed leaves (French-door style) with a transom row, set on a ~0.8 m brick/stone base (sill ~7.0), head
    ~9.3; a green cornice / fascia board 9.3-9.55 over it projecting ~0.15.
  - Sign above the storefront, s ~1.0..2.9, z ~9.7..10.6: navy panel with a light grey frame, white script "Crêpes"
    over a light-blue banner "PARISIENNES". Make it `SIGN_1` with text `Crêpes\n^PARISIENNES` (style in data/signs.json is
    a shared file: leave it to integrate, or note the wish in the facade report). Three blue gooseneck lamps above it
    (z ~10.8, small detail, cm_collide 0).
  - Menu board on the pier between storefront and door, s ~3.75..4.5, z ~7.6..8.5: navy panel, white text
    "Crêpes / Panini / Espresso / French Tea / Pastries" -> `SIGN_2`.
  - Entrance, s ~4.4..5.6 (door opening v ~141.35..140.40): door up 3 steps (~0.55 m) with a curved black iron handrail on
    the N side; a glazed door with transom and a green pilaster surround with an entablature (eagle ornament in the
    frieze) and a red awning strip on top, ~9.4-9.9. The door frame carries "207". It sits right against 209's stone
    door surround (209's door is up the same steps, a modern steel rail; 209 is not part of this model).
  - Stone water table / base course at ~6.2-6.6.
- **Second floor (10.2-13.2):** three 2-over-2 sash windows in dark green frames, centred at v 144.67, 142.73, 140.78,
  ~1.0 m wide, sill ~10.9, head ~12.6; cream stone lintels and sills (MAT_TrimWhite).
- **Cornice (13.2-13.75):** cream box cornice with small brackets / dentil blocks, projects 0.34 m.
- **Mansard (13.75-16.25):** grey slate; the centred gable dormer (white trim, one sash, slate roof); two small flat
  skylight windows flush in the slate at about v 144.6 and 140.9 (white frames).
- **N side** (faces the gap to 205; mostly hidden): plain brick; the chimney on the party wall.
- **Rear (Zebina Way, SV Nov 2020):** the 3-storey brick rear wall of the shed block with a small window high up and a
  parapet stepping down to the N; the one-storey annex in tan horizontal siding with a door and a wall-mounted AC unit;
  its roof is a deck with a weathered wood railing (~1.0 m, top ~12.0, lidar) and chairs; two stainless kitchen exhaust
  stacks with mushroom caps rising from the deck in front of the brick wall (round, ~0.4 m, tops ~17.0 and ~16.6).
  The big tree behind the house (crown z 16-22) hangs over the annex.
- **Roofs:** the flat main roof and the shed are dark rolled roofing (MAT_RoofMembraneDark); HVAC units on the main
  roof are not resolvable in the lidar (no returns > 0.3 m above it except the parapet and chimney).

Material budget (pack: one mesh per material, <= 8): the massing uses 5 (BrickRed, Slate, RoofMembraneDark, TrimWhite,
SidingTan). The facade pass will need Glass, a green trim and a metal (stacks, rails, lamps): 8 in all, so reuse these
names and put the railings / lamps / stacks on one `MAT_MetalGrey` or `MAT_TrimDark`.

## Uncertainties

- Brick face u -265.98 is inferred (cornice edge -266.30 minus a typical 0.3 m projection); OSM says -265.61.
- Storefront / door / sign positions are from one head-on pano with perspective; widths +-0.2 m.
- The wedge (u -256..-255, N side) and the rear step are smeared edges in the 1 m-scale lidar; their shapes are guesses
  that fit the returns (a stair bulkhead or skylight), not seen in imagery (hidden by the tree and 205).
- The annex's E face is under the tree crown; set at u -244.50 (last deck returns -244.64, OSM -244.14).
- The S party wall is shared with 209: nothing in the lidar or the imagery separates the two roofs.

## Lidar check (`node scripts/hero.mjs verify craig_207`, report `hero/verify.json`)

- roof_residual_median_abs 0.041 m, p95 0.062 m (18 compared cells), bias -0.041. cells_model_only_beyond_1m 0.
  iou_osm 0.931.
- iou_lidar_tolerant 0.365: gate and target missed, as for craig_205. All 320 lidar-only cells are other structures
  inside the check buffer (`src/audit.py`, `src/_audit.json`): 205 S. Craig way/172944549 (100 inside + 10 next to its
  outline), 209 S. Craig way/173057616 (78 + 10), 4609 Winthrop St way/44156183 (13), and 108 on open ground: the
  S. Craig poles, wires, street lamp and street trees (u -270..-267), the big tree behind the house (u -243.5, z 16-21)
  and low structures in 209's back yard (v 138.3, z 9.6-11). None inside 207's own outline, so the neighbour/tree-masked
  tolerant IoU is 1.0. Export needs `--accept-iou` with that reason (like craig_205, craig_311, craig_407).
- Raw-point roof check (`src/audit.py`, every return over the model above z 12.5): 899 returns, 2 more than 1.5 m above
  (tree); the rest median |res| 0.035 m, p90 0.198, p95 0.366. The misfits > 0.6 m: the exhaust stacks (u -251..-250,
  v 141-142, +0.65..+1.5), the annex deck railing near the shed (u -250, v 144, +0.6..+1.2), wall-face / wire returns
  just below the N parapet and chimney (-1.0..-1.3), one wire return in front of the cornice (-1.4), and the dormer and
  skylight edges (+-0.65).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/craig_207.blend --python blender/reference/craig_207/src/facades.py` re-execs massing.py,
rebuilds every other child collection of `CRAIG_207`, box-UVs, prints stats, runs the lidar check and saves. Pre-pass
backup: `src/_pre_facades.blend.bak`. Walls get a skin 0.12 m proud of the massing face with the openings revealed back to
the glass (0.03), so the massing stays the shadow / collider source and the roof fit is unchanged.

Evidence (reference only, nothing saved): Street View Sep 2026 pano bUm8Y_UYsBlHjLxVLgxNVQ (W kerb in front of 207,
headings 85 / 100; ~60 px/m in the zoomed crop, cornice bottom 13.20 as the datum) and pano KVnCdWYCXabL7d6R5pYEtA (209,
heading 40: the shared stoop). Rear from the massing pass's Zebina Wy Nov 2020 view.

Collections: `FACADE_W` (street skin, storefront fascia, pilasters, entablature, awning, sills, lintels, water table,
cornice brackets, dormer face), `FACADE_E` (shed rear wall over the deck, annex E face, door step, AC unit), `FACADE_S`
(annex S face into 209's yard), `ENTRY` (stoop: landing + 2 steps), `ROOFS` (copings, chimney cap, deck boards, mansard
skylights, stack curb), `TRIM_DETAIL` (sashes, muntins, frames, casings, lamps, lantern, eagle, lap-siding lines,
downspout, skylight glass, stacks), `RAIL_DETAIL` (iron stoop rail, deck railing), `SIGN_DETAIL` (SIGN_1..3).

Street (W) face, s = 145.66 - v:
- Storefront s 0.35..3.45, sill 6.95, head 9.15, transom bar 8.80: six dark-green leaves (`MAT_WindowFrameGreen`),
  a centre muntin per leaf, a 0.30 m green kick rail, a green sill board; green fascia 9.15-9.46 (0.15-0.20 proud).
- SIGN_1 s 0.92..2.82, z 9.52-10.40, navy panel (`MAT_SignNavy`) in a light grey frame; three blue gooseneck lamps at
  s 0.88 / 1.87 / 2.86 (shades 10.54-10.70).
- Black wall lantern s 3.80 (8.36-8.62); SIGN_2 menu board s 3.52..4.04, z 7.52-8.28 (navy, grey frame).
- Door s 4.42..5.50 (v 141.24..140.16), sill 6.68, head 9.05: glazed door (2 x 3 lights, transom at 8.72), green
  pilasters s 4.10..4.42 and 5.50..5.74 with bases / capitals, architrave / frieze / cornice 9.05-9.68 over s 4.02..5.74,
  the spread eagle in the frieze (flat `MAT_TrimDark` silhouette), red awning strip 9.62-9.98 (`MAT_AwningRed`).
  SIGN_3 "207" on the N pilaster.
- Second floor: three 2-over-2 green sashes, centres s 0.99 / 2.93 / 4.88, 1.00 wide, sill 10.90, head 12.60; cream
  stone sills and 0.24 m lintels (`MAT_TrimWhite`).
- Cornice: the massing box cornice + a bed moulding and end brackets (12.88-13.20). Red downspout at the N corner.
- Stone water table to 6.42 (`MAT_Concrete`).
- Mansard: dormer face with one green 1-over-1 sash (14.02-15.12) in white casing, rake boards; two skylights (white
  frames, glass) at s 1.70 and 3.80, z 14.55-15.25.

Rear: shed rear wall skin from the deck (10.98) to the parapet line with a small 1-over-1 window (v 143.0, 12.90-13.70,
ASSUMED position); concrete coping on the sloped shed parapet and on the N firewall; chimney cap. Annex: tan lap siding
(shadow lines every 0.20 m), white fascia 10.73-10.98, back door (ASSUMED at v 140.9..141.85) on a concrete step, a
wall-mounted AC unit (v 143.5..144.3, 8.35-8.95); a wood deck surface (top 11.03) and a weathered wood railing (top
12.00, posts at <= 1.8 m, balusters at 0.13 m; `MAT_SidingTan`) on the S / E / N deck edges; two stainless stacks with
mushroom caps: (u -249.55, v 141.81) from the deck to 17.02 with two stays to the parapet, and (u -251.06, v 140.52)
through the shed roof to 16.64 on a flashing curb.

Materials (12): BrickRed, Slate, RoofMembraneDark, TrimWhite, SidingTan (massing) + Glass, WindowFrameGreen,
MullionSilver, TrimDark, Concrete, AwningRed (shared names / values) + SignNavy (new). Pack keeps one primitive per
material and regroups meshes to <= 8, so 12 materials is within the kit's budget (craig_205 has 15).

### Entrances

| Entrance | Faces | Where (G / world) | Sill | Approach |
|---|---|---|---|---|
| Main (Crepes Parisiennes) | S. Craig St sidewalk (W) | door s 4.42..5.50 = v 141.24..140.16 at u -266.0; world (-277.39, 116.65) | 6.68 (landing), threshold 6.70 | stoop: landing u -267.15..-266.10, v 139.92..141.71, top 6.68; 3 risers of 0.18 running down to the N (treads 6.50 at v 141.71..142.04, 6.32 at v 142.04..142.37; sidewalk 6.14 at the foot). Black iron rail on the street edge (cm_collide 0). From the street side the landing edge is 0.54 m (as in reality, behind the rail): walk in from the N end of the steps. |
| Rear / service (ASSUMED position) | Zebina Way (E) | annex E face u -244.50, v 140.90..141.85; world (-256.04, 119.21) | grade 6.15 + 0.17 | one concrete step 0.40 deep |

### Landscape hand-off

- The stoop is shared with 209 S. Craig (way/173057616, procedural): the model's landing stops at the party line
  v 139.92. 209's half of the landing (to its door, ~v 139.92..138.8) and its steps running down to the S with a
  steel pipe rail are not built here.
- Nothing else within 3 m (the sidewalk, poles, street trees and the Zebina Way paving belong to the landscape layer).

### Sign style wishes (for `data/signs.json` at integrate; not edited by this lane)

- SIGN_1: `Crêpes\n^PARISIENNES`, white script "Crêpes" (font `serif` or a script face), "PARISIENNES" in white small
  caps on a light-blue banner, background `#1f3357`, light grey border, align center.
- SIGN_2: menu board, white `sans` on `#1f3357`, align center.
- SIGN_3: "207", small white or gold `serif` on the green pilaster.

### Least certain

- Storefront / sign / door positions are from one head-on pano (+-0.15 m); stoop depth (1.05 m) and tread lengths are
  estimates; the riser count (3) fits the 0.54 m rise.
- Rear door, rear window and AC unit positions are assumed from a low-detail 2020 view.

### Lidar check after the facades

roof_residual_median_abs 0.041, p95 0.062, bias -0.041, cells_model_only_beyond_1m 0, iou_osm 0.946,
iou_lidar_tolerant 0.373 (was 0.365; still the neighbour / tree cells of the massing audit, needs `--accept-iou`),
model_max_z 17.59 (chimney cap; lidar chimney 17.52). Stats ok: 3319 tris, 12 materials, SHADOW 148 / 3000,
COLLIDER 2490 / 16000, signs SIGN_1..3.
