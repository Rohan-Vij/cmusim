# 211 S. Craig St. (OSM way/173057617), `craig_211`: massing notes

Not CMU (`cmu:false`). OSM: building=commercial, addr 211 South Craig Street, 93 m2, no name. Tenant: Google Maps
(Dec 2026) lists **Neuraville Inc** (software company, floor 1) at 211; Street View shows an office row house with no
storefront and no readable name sign (small blue oval plaque by the door, papers taped to the door). The right-hand
door of the shared portico is **Horning Inc** (dentist, 213 S. Craig, the Winthrop corner house way/173057618, which
OSM calls "Michael J. Feigel, DMD LLC").

East side of S. Craig St between Fifth Ave and Winthrop St; the street front faces west. Third of the row of four
attached brick row houses: 207 (craig_207, Crepes Parisiennes), 209 (way/173057616), 211 (this), the Winthrop corner
(way/173057618). 209 is N of the N party wall, the corner house S of the S party wall. Zebina Way is behind.

Architect / year: not found (19th-c. Oakland row house, same build as 207: two brick storeys + a slate mansard storey
with one gabled dormer, box cornice). Height from lidar: front roof 16.2-16.3 over sidewalk 5.8-6.0 = ~10.3 m.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only:
- `src/grid.py`: height grids in G. `python blender/reference/craig_211/src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. `python .../prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
- `src/fit.py`: robust plane fit `python .../fit.py u0 u1 v0 v1 zlo zhi [quad]` (prints coefficients rounded to 5
  decimals: for a quadratic in u centre u first, see the main-roof fit in massing.py).
- `src/audit.py` (run in Blender): classifies the verify check's lidar-only cells by owner (`src/_audit.json`), then a
  raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. Sidewalk in front (DEM, u -267.5) 5.82 at the S party wall to 5.96 at
  the N one (S. Craig falls to the S, toward Winthrop). Rear yard 5.15-5.8. DEM ring 1.5 m out 4.74-6.09. `Z_BASE` 4.44.
- Grid G = world rotated +5.07 deg CCW, **the same frame as craig_207** (OSM long edges 5.10 / 5.06 deg):
  - `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear, Zebina Way), -u = the S. Craig St front, +v = north (209). All tables below are in G.
- OSM outline in G: u -265.60..-249.50, v 128.00..133.80 (a rectangle). 207 is v 139.92..145.66 in this frame, 209
  v 133.80..139.92, the corner house v ~122.13..128.0.

## Measured (USGS 3DEP 2024 lidar, 15,604 returns in ref.json)

| Part | Measure | Evidence |
|---|---|---|
| S side | party wall with the corner house at v 127.95: the two rear-ell roofs meet in a ridge at v 127.90 (z 15.78); front roof coping bump 16.33-16.38 at v 127.75-128.25; OSM 128.00 | fit.py both ells, prof.py v |
| N side | party wall with 209 at v 133.80 (OSM), through the middle of both party-wall chimneys; roofs run on with no seam | grid.py |
| street front | cornice + gutter ledge z 13.73-13.84 from u -266.30 to -265.70; brick face u -265.98 as at 207 (one continuous cornice line along the row) | prof.py u |
| mansard | foot 13.76 at u -265.62, top 16.20 at -264.38 (~61 deg). Returns off the dormer fit slope 1.62 (foot -265.55) but the flat-roof returns start at -264.4 | prof.py / line fit |
| dormer | gabled, v 129.86..130.98 (centre 130.42), front face u -265.60, eaves 15.30, ridge 15.80 (4 returns 1.1-1.5 m above the mansard, peak 15.77 at v 130.45) | raw points |
| main flat roof | z = 16.31029 - 0.0058756 (u+260) - 0.0073376 (u+260)^2 - 0.000365 (v-130.9) (436 returns, med abs res 0.019): 16.20 at the mansard top, crown 16.31 at u -260.4, 16.17 at the rear wall | fit |
| main rear wall | u -255.80 (roof p50 16.18-16.20 to u -256.0; the -255.75 bin mixed) | prof.py u |
| chimney C1 | party wall with 209, u -262.72..-262.06, v 133.36..134.34, top 17.32 | 9 returns 17.10-17.36 |
| chimney C2 | party wall with 209, u -258.12..-257.32, v 133.38..134.50, top 17.44 | 13 returns 17.29-17.58 |
| rear ell (S half of the rear) | u -255.80..-249.90, v 127.95..131.45; roof z = 82.20430 + 0.0039 u - 0.51162 v (142 returns, med abs res 0.012): 15.75 at the S party wall, 13.96 at the N eave (27 deg down to the N). The corner house's ell is the mirror half (ridge on the party line). Rear wall u -249.90 (shed returns to -250.25, ground from -249.75; OSM -249.5) | fit.py, prof.py u |
| rear chimney | on the ell's rear wall, u -250.75..-249.90, v 129.10..130.12, top 16.83 | 7 returns 16.75-16.83 |
| porch roof (N of the ell) | v 131.50..133.80 here (it runs on across the party line into 209 to v ~135.2), u -255.50..-248.90; plane z = -100.64417 - 0.47212 u - 0.02279 v (106 returns, med abs res 0.021), 23 deg down to the E: 16.98 at the top edge, 13.84 at the eave. No returns under it (cell range <= 0.2 m). Its top edge is 0.7 m above the main roof: a brick upstand u -255.70..-255.48 | fit.py, prof.py u |

## Objects (collection `CRAIG_211_MASSING`, 9 meshes, 124 triangles)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Main | u -265.98..-255.80, v 127.95..133.80 | 4.44 .. 16.31 | prism along v: brick walls to 13.76, a navy ledge behind the cornice, slate mansard face (u -265.62..-264.38), crowned membrane roof |
| M_Cornice | u -266.32..-265.96, full width | 13.20 .. 13.76 | dark navy box cornice (MAT_PaintNavy); the red scroll brackets are facade detail |
| M_Chimney_N1 / N2 | see table | to 17.32 / 17.44 | brick; built whole although they straddle the line with 209 (see below) |
| M_Dormer | u -265.60..-264.45, v 129.86..130.98 | 13.86 .. 15.80 | gable dormer: white-trim cheeks/face, slate roof; the window is facade detail |
| M_Ell | u -255.82..-249.90, v 127.95..131.45 | 4.44 .. 15.76 | brick, roof down to the N |
| M_Chimney_Rear | u -250.75..-249.90, v 129.10..130.12 | 14.3 .. 16.83 | brick, flush with the ell's rear wall |
| M_Porch_Upstand | u -255.70..-255.48, v 131.50..133.80 | 15.87 .. 16.98 | brick strip between the main roof and the porch roof's top edge |
| M_PorchRoof | u -255.50..-248.90, v 131.50..133.80 | 13.62 .. 16.98 | 0.22 m slab, membrane top, wood (MAT_WoodDeck) fascia / soffit. The porches under it are open: facade work |

World coordinates (x, y): front centre at the brick face (-276.51, 106.86); front NW corner (-276.76, 109.77), SW
corner (-276.25, 103.94); dormer face (-276.09, 106.44); C1 (-273.19, 110.14); C2 (-268.55, 110.64); ell rear wall
centre (-260.38, 107.11); rear chimney (-260.80, 106.98); porch eave centre (-259.65, 110.14); door, approx.
(-276.32, 104.74).

## Facade notes (Street View Sep 2026 from the S. Craig kerb in front of 209 / 211, panos KVnCdWYCXabL7d6R5pYEtA
heading 80-90 and olXQfjy_Q7-yIsSg14RNKg at the Winthrop corner; Winthrop St Nov 2024 pano HqMB4e7bWasaoYUjQIHGXA,
heading 310, for the rear; Google 3D obliques for the roofs; all reference only, nothing saved)

Street (W) face, s = 133.80 - v (5.85 m wide), three bays:
- **Brick:** red running bond (MAT_BrickRed, = 207). A red-painted downspout runs the full height at the N edge
  (s ~0.0-0.15) from the cornice to grade; another red one at the corner house's far edge.
- **Second floor (~10.2-13.2):** three tall 1-over-1 sash windows, evenly spaced (bay centres about s 1.0, 2.9, 4.85),
  ~0.95 m wide, sill ~10.9, head ~12.6; frames dark blue/navy with red-painted sash (the corner house's windows match);
  cream stone sills and lintels (MAT_TrimWhite).
- **Ground floor:** two windows of the same type with blinds in the N and middle bays (sill ~7.3, head ~9.3, cream
  sills / lintels). The entrance is in the S bay: a red-painted door with a transom (door ~0.9 m wide, ~v 128.3..129.2),
  up a stoop. It is the left half of a **shared double portico** with the corner house's door (Horning Inc): cream
  stone/wood pilasters on both sides and between the two doors, a cream entablature with a navy band and red dentil /
  bracket blocks, spanning about v 127.0..129.6 across the party line. Black iron stoop rails: 211's steps run down to
  the N (rail on the N side), the corner house's to the S. A black wall lantern each side of the portico. A small blue
  oval plaque on the brick N of the door (wording not legible: `(...)` note if built as SIGN).
- **Base:** stone water table ~0.5-0.7 m high with basement windows / grilles under the ground-floor windows.
- **Cornice (13.2-13.76):** dark navy box cornice, projects ~0.34 m, with **red scroll brackets** at each party line
  (one at s 0 shared with 209, one at the S party line shared with the corner house).
- **Mansard (13.76-16.2):** dark grey slate; the gabled dormer (white trim, one sash, slate roof) roughly over the
  middle window.
- **The arched passage:** an open round-arched passage (~1.2 m wide, dark, leads through to the back) sits just N of
  211's red downspout. It reads as part of 209's front (209 = 3 bays + the arch); not part of this model, but the
  landscape / 209 lane should know that the passage leads to the shared rear yard and porches behind 209 / 211.
- **Rear (Winthrop St, Nov 2024, partly hidden by the corner house's ell and the big tree behind 207):** two levels
  of open wooden porches / galleries with railings and a stair under the porch roof N of the ell, brick ell wall with
  the chimney, wood fence along the yard.
- **Roofs:** the flat main roof, ell and porch roof read light grey (Google 3D); MAT_RoofMembraneDark as at 207.

Materials so far (6): BrickRed, Slate, RoofMembraneDark, TrimWhite (= 207), PaintNavy, WoodDeck (shared names). The
facade pass will need Glass, a red trim/door paint (e.g. `MAT_DoorRed` / `MAT_AwningRed` value) and a dark metal
(rails, lanterns).

## Coordination with neighbours

- **Party-wall chimneys C1 / C2 straddle v 133.80** (the 209 line): (massing pass) built whole; (facade pass) now 211's halves only, see "Facades". If the craig_209 lane
  also builds them, one of the two must drop them (coincident boxes would z-fight). Coordinates above.
- The porch roof continues into 209 (v 133.8..~135.2); only 211's half is built. 209's half meets it flush at v 133.80.
- The shared portico and stoop straddle the S party line with the corner house (procedural / other lane): the facade
  pass should build 211's half up to v 127.95 (or both halves, like 207 did for the 207/209 stoop, and say so).

## Uncertainties

- Brick face u -265.98 is taken from 207's row line (OSM -265.60); cornice edge -266.32 is measured.
- Party line N (133.80) is OSM; the row's dormer positions allow +-0.5 m. The S line (127.95) is lidar-backed.
- Window / door positions are from perspective views at a 5-15 deg angle: +-0.2 m.
- The upstand behind the main roof (16.98 vs main roof 16.2) is only 2-3 returns wide; it may be the porch roof's
  ridge flashing rather than brick.
- What sits under the porch roof (enclosed rooms vs open porches over the full 6.6 m depth) is not visible from any
  public view; Street View shows open porches at the rear end.

## Lidar check (`node scripts/hero.mjs verify craig_211`, report `hero/verify.json`)

- roof_residual_median_abs 0.041 m, p95 0.172 m (19 compared cells), bias -0.041. cells_model_only_beyond_1m 0.
  iou_osm 0.909. model_max_z 17.44 (C2; raw returns to 17.58), dsm max in footprint 17.30.
- iou_lidar_tolerant 0.419: gate and target missed, the same situation as craig_207 / craig_205: all 198 lidar-only
  cells are other structures inside the check buffer (`src/audit.py`, `src/_audit.json`): 209 S. Craig way/173057616
  (79 inside + 8 next to its outline), the corner house way/173057618 (76 + 7), 207 (3) and 25 on open ground (209's
  rear annex / yard structures and fences at u -248..-247, wires). None inside 211's own outline, so the
  neighbour-masked tolerant IoU is 1.0. Export needs `--accept-iou` with that reason.
- Raw-point roof check (`src/audit.py`, every return over the model above z 12.5): 965 returns, 0 more than 1.5 m above;
  median |res| 0.024 m, p90 0.140, p95 0.373. The 26 misfits > 0.6 m are edge smear: wall-face returns at the mansard
  foot / dormer cheeks (-0.6..-1.4), the chimney sides (-0.6..-1.1), the main rear wall over the ell (+0.6..+1.5) and the
  porch roof / ell edge (-0.8).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/craig_211.blend --python blender/reference/craig_211/src/facades.py` re-execs massing.py,
rebuilds every other child collection of `CRAIG_211`, box-UVs, prints stats, runs the lidar check and saves. Pre-pass
backup: `src/_pre_facades.blend.bak`. Walls get a skin 0.12 m proud of the massing face with the openings revealed back
to the glass (0.03), so the massing stays the shadow / collider source. Helpers are craig_207's, copied unchanged.

Evidence (reference only, nothing saved or traced). The interactive Street View page would not screenshot (script
timeouts), so the panos were viewed as static Street View thumbnails in Chrome, under the render lock:
- `KVnCdWYCXabL7d6R5pYEtA` (Sep 2026, far side of S. Craig opposite 209 / 211): heading 95 (whole front, ~65 px/m at
  211, party lines at the red downspout + red bracket and at the portico's middle pilaster + the S red bracket),
  heading 100 looking down (water table, stoop, steps) and looking up (cornice, brackets, mansard, dormer);
- `olXQfjy_Q7-yIsSg14RNKg` (Sep 2026, Winthrop corner) heading 45: the corner house's half of the stoop (5 risers down
  to the S, brick plinth, stone coping);
- `HqMB4e7bWasaoYUjQIHGXA` (Nov 2024, Winthrop St) heading 310: the rear (gable end of the two ells with the chimney,
  open porches at two levels, partly hidden by a tree).

Massing change in this pass: the two N party-wall chimneys are now **211's halves only** (v ..133.80, on craig_209's u
extents and tops 17.32 / 17.45): craig_209 builds the 209 halves and caps them up to v 133.80. 211 caps its halves to
the same line. No coincident faces with 209 (verify unchanged).

Collections: `FACADE_W` (street skin, water table, portico, sills, lintels, corbel band, brackets, dormer face),
`FACADE_E` (ell back wall, main back wall inside the porches), `FACADE_N` (ell N wall into the porches), `ENTRY` (the
shared stoop), `PORCH` (decks, posts, beam, yard stair), `ROOFS` (chimney caps, ridge cap, flashing), `TRIM_DETAIL`
(sashes, frames, door leaves, lanterns, soffit, gutter lip, downspouts, gas meter, flue pots, porch gutter),
`RAIL_DETAIL` (iron stoop rails, wall handrail, porch railings, stair stringers), `SIGN_DETAIL` (SIGN_1).

Street (W) face, s = 133.80 - v (211's face s 0..5.85; the frame runs on to s 7.30 over the corner house's half of the
portico):
- Red running-bond brick to the cornice (13.20); cream-painted stone water table to 6.30 (`MAT_TrimWhite`, 0.15 proud)
  with two recessed basement panels under the ground-floor windows; gas meter at s 0.4.
- Second floor: three 1-over-1 sashes, centres s 0.98 / 2.98 / 4.90, 0.98 wide, sill 10.90, head 12.60; navy outer
  frames (`MAT_PaintNavy`), red-painted sash with a meeting rail (`MAT_AwningRed`), cream stone sills and 0.20 lintels.
  White blinds in the upper half of the middle one.
- Ground floor: two of the same type, centres s 0.95 / 3.05, 1.00 wide, sill 7.30, head 9.35, blinds down (drawn on
  the glass plane: the runtime glazing is opaque).
- Cornice: the massing navy box + a white soffit, a red gutter lip on top, a two-step corbelled brick band
  (12.86-13.20), red scroll brackets (12.50-13.20) at both party lines (211's halves, 0.24 wide).
- Red downspout at the N party line from the gutter to the sidewalk.
- Mansard: the dormer face with one white 1-over-1 sash in cream casing, rake boards.
- The shared portico (s 4.40..7.30): three cream pilasters (s 4.52..4.82, 5.62..6.08 on the party line, 6.88..7.18;
  0.20 proud, base + capital to 9.05), architrave, frieze with a pair of red blocks over each pilaster (9.19-9.45),
  cornice (to 9.60, 0.32 proud) and a navy cap band (9.60-9.70). Two red doors with a glazed upper half, navy frames and
  a transom light (211: s 4.82..5.62; the corner house / Horning Inc: s 6.08..6.88), sill 6.62, transom bar 8.72, head
  9.02. Black wall lanterns outside the outer pilasters (8.30-8.64). Behind the corner house's half a brick strip
  (s 5.85..7.30, to 9.70) stands on 211's brick line and closes back to the corner house's procedural wall (u -265.60).
- SIGN_1: the small blue oval plaque N of the portico (s 3.95, z 8.28, 0.44 x 0.26, `MAT_SignNavy` shared with 207):
  wording not legible, so its text is a `(...)` note and nothing is drawn.

Rear (ASSUMED where noted; the porches are only seen from a distance):
- Ell back wall (u -249.90): the N half of the shared gable end, brick to the roof line with the chimney stack on top
  (massing), one white 1-over-1 window on the ground floor (s 1.80 from the party line, 7.05-8.75; position from the
  Winthrop pano +-0.4 m), blank above, concrete base to 6.40. Two clay flue pots on the chimney cap.
- Ell N wall into the porches: a window per floor at s 1.60 from the rear corner, a back door (s 3.70..4.55) on the
  lower deck and a window over it (ASSUMED); galvanised gutter on its eave (13.92).
- Main back wall inside the porches (u -255.80): a back door onto each deck (v 132.40..133.25) and a small attic light
  (ASSUMED).
- Porches: decks at 6.62 and 10.15 (0.22 thick, `MAT_WoodDeck`) over u -255.68..-249.00, v 131.57..133.80; three
  posts on the eave line u -249.07 from the yard to a beam under the roof; four lower-deck support posts; wood railings
  (top 0.95 above the deck, balusters at 0.13) on the E edges and on the S edge where the decks pass the ell; a 5-riser
  yard stair (0.18) off the lower deck at the N edge, running E (ASSUMED position). Half-round gutter on the porch roof
  eave and a downspout at its S end. The porches continue across the party line into 209 (not built here; craig_209 has
  a solid ell there).
- Roofs: stone caps on the chimneys (211's halves stop at v 133.80), a metal ridge cap where the two ell roofs meet on
  the S party line, metal flashing along the main roof's back edge over the ell.

Materials (12): BrickRed, Slate, RoofMembraneDark, TrimWhite, PaintNavy, WoodDeck (massing) + Glass, MullionSilver,
TrimDark, Concrete, AwningRed (shared names and values with craig_207 / 209) + SignNavy (craig_207's, same value).

### Entrances

| Entrance | Faces | Where (G / world) | Sill | Approach |
|---|---|---|---|---|
| Main (211, Neuraville Inc) | S. Craig St sidewalk (W) | door s 4.82..5.62 = v 128.98..128.18 at u -266.10; world (-276.42, 104.56) | 6.62 (landing), threshold 6.64 | shared stoop: landing u -267.40..-266.10, v 126.45..129.40, stone coping top 6.62 on a brick body; 211's steps run down to the N: 3 treads (6.44 / 6.26 / 6.08, 0.28 deep) to v 130.24, sidewalk 5.90 at the foot (4 risers of 0.18). Iron rail on the street edge of the landing and steps, a wall handrail on the brick. Walk in from the sidewalk at world (-277.23, 106.37) heading S up the steps, then E to the door. From the street side the landing edge is 0.72 m high behind the rail (as in reality). |
| Corner house (213, Horning Inc; not 211's, built for the shared portico) | S. Craig St (W) | door s 6.08..6.88 = v 127.72..126.92; world (-276.31, 103.31) | 6.62 | the same landing; its 4 treads run down to the S to v 125.33 (5 risers of 0.17), sidewalk 5.76 at the foot, world (-276.78, 101.27). The landing behind the portico reaches back to the corner house's wall at u -265.60. |
| Rear porches (ASSUMED doors) | the shared back yard (E; reached from Winthrop St / Zebina Way, and through 209's arched passage) | lower-deck door on the ell N wall world ~(-261.4, 108.6) and on the main back wall; yard stair foot at u -247.7, v 133.4 = world (-258.42, 111.0) | deck 6.62 | 5 wooden risers of 0.18 from the yard (5.71) |

### Landscape hand-off

- The stoop is built whole (both halves of the shared landing and both flights). A future corner-house hero
  (way/173057618) must not rebuild it, the portico, its door or its lantern; it can trim the brick strip behind its half
  (s 5.85..7.30) if its own wall comes forward to u -265.98.
- The arched passage at the 209 / 211 line: the heading 95 view puts it between 209's dark downspout and 211's red
  downspout + red bracket, i.e. N of the 211 party line (the party-wall chimneys straddle v 133.80, so the line is at
  the red downspout). It belongs to 209's front, not to 211; craig_209's facades.py says the opposite and does not
  build it, so at present nobody does. Flag for the craig_209 lane / review: the passage (~1.2 m wide, round arch,
  a blocked window with a dark sill and lintel above it) is in 209's s ~3.9..5.9.
- The back yard (paving, fences, the wood fence on Winthrop St, the tree) is landscape.

### Sign style wishes (for `data/signs.json` at integrate; not edited by this lane)

- None: SIGN_1 is a `(...)` note. No name sign is visible on 211.

### Least certain

- Portico / door / pilaster positions from one oblique view (+-0.15 m); landing depth 1.30 m and tread depth 0.28 m
  are estimates; riser counts (4 N, 5 S) are counted in the panos.
- The rear: deck levels, post spacing, the back doors, the ell's N-wall windows and the yard stair are assumed; the
  ell's back window is +-0.4 m.

### Lidar check after the facades (`node scripts/hero.mjs verify craig_211`)

roof_residual_median_abs 0.041, p95 0.172, bias -0.041, cells_model_only_beyond_1m 0, iou_osm 0.900,
iou_lidar_tolerant 0.425 (was 0.419: still only the neighbour / clutter cells of the massing audit; export needs
`--accept-iou`), model_max_z 17.47 (chimney cap; lidar chimney returns to 17.58). Stats ok: 3,074 tris, 12 materials,
SHADOW 124 / 3000, COLLIDER 2,064 / 16000, signs SIGN_1.
