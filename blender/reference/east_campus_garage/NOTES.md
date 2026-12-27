# East Campus Garage (`east_campus_garage`, OSM way/27574237): massing notes for the facade pass

## What the garage is

- Carnegie Mellon's East Campus Garage, 5040 Forbes Ave (OSM `addr:housenumber` 5060). OSM: `building=parking`,
  `amenity=parking`, `parking=multi-storey`, `fee=yes`, `access=destination`. It opened in 1990 as part of the East
  Campus Project with Gesling Stadium, West Wing and Resnik House (https://www.cmu.edu/cdfd/about/greenaway.html, already
  cited by resnik_house and gesling_stadium). The Gesling Stadium home grandstand is built against its south side.
- CMU Transportation: level 1 is for leaseholders and visitors park on level 2 (https://www.cmu.edu/transportation/park/parking-policies.pdf);
  ParkMobile lists a 6'8" (2.03 m) clearance; 13 motorcycle spaces, 8 EV chargers; entrances on Forbes at the west end
  (by Devon Rd / the UC) and at the east end ("East Garage - East Entrance", at Forbes and Beeler St).
  Sources: https://www.cmu.edu/transportation/park/visitor.html,
  https://support.parkmobile.io/hc/en-us/articles/36854434843163-Carnegie-Mellon-University-Campus-Events-Pittsburgh-PA
- No published floor count or drawings were found. Level heights below the roof are estimates (see "Levels").
- Imagery used as reference only (nothing saved): Google Maps 3D obliques at headings 16 / 106 / 196 / 286 plus
  zoom-outs, Street View on Forbes (Nov 2024, mid-block and NW corner), the west end (Nov 2020), the NE corner /
  east entrance (May 2022 user photo), the SE corner and the south side of the west block (Jun 2013).

## Frame G (same as gesling_stadium)

Origin O = (411.95, -131.83) = the west end of the garage / grandstand shared edge, rotated -16.216 deg.
`x = 411.95 + u*0.96021 + v*0.27929`, `y = -131.83 - u*0.27929 + v*0.96021`.
u runs ESE along the garage (-42.7 .. 143.2), v NNE across it. v = 0 is the shared edge with the grandstand
(u 0 .. 99.9), v 31-34.2 is the Forbes Avenue face. Use this frame so both heroes line up exactly.

## Plan (measured from the lidar; OSM is 0.3-1 m inside on every face)

The garage is three blocks in a row, about 186 x 37-40 m:

| part | u | v | notes |
|---|---|---|---|
| west block | -42.7 .. -9.0 | -5.5 .. 31.0 | its south face is free (lawn, trees, the walk to the stadium) |
| middle | -9.0 .. 109.75 | 0 .. 34.2 | its Forbes face projects 3.2 m past the end blocks; the grandstand covers its south side |
| east block | 109.75 .. 143.2 | -5.1 .. 31.4 | its south face is free (big trees in front) |
| W stair tower | -9.0 .. 0.0 | -5.6 .. 2.0 | roof 31.70; returns reach u 0.5, clipped at the stand end (u 0) |
| E stair tower | 99.9 .. 109.75 | -5.5 .. 2.3 | roof 31.70; returns reach u 110.0, clipped at the stand end (u 99.9) and the jog |

Jogs in the Forbes face at u -9.0 and u 109.75 (returns stop at 109.5; the E tower ends at 110.0).

## Massing objects (`EAST_CAMPUS_GARAGE_MASSING`, 20 objects, 1,062 tris; SHADOW 342 / COLLIDER 342)

| object | extent (frame G) | top | measured from |
|---|---|---|---|
| `M_Deck_W`, `_MW`, `_M1`, `_M2`, `_ME`, `_E` | the tiles above (MW / ME are the deck north of the towers; M2 is north of the ramp, from v 14.6) | roof-deck heightfield, nodes every ~6 m in u and at v = edges, -2, 1, 5, 9, 14.5, 20, 26, 31: 27.18-27.68 | p35 of the 26.8-27.9 m returns in a ~6.4 x 3.2 m window per node, kept 0.7 m off the parapets and off the ramp. The deck is 27.6 along Forbes, 27.5 along the stadium, with a drainage valley at 27.2 along v ~14.5; the west end rises to 27.55 at u -42 and the east end to 27.5 at u 142 |
| `M_Ramp` | u 54.2 .. 99.9, v 0 .. 14.1 | plane `z = 20.876 + 0.06625 u - 0.02619 v` (24.45 at u 54.2, v 0; 27.13-27.50 at u 100) | least-squares fit to 3,000+ ramp returns, rms 0.032 m. This is the open roof ramp: you look down onto the level-3 ramp, which climbs 6.6 % east to the roof |
| `M_RampWall_N` | u 53.9 .. 99.9, v 14.1 .. 14.6 | 28.10 | barrier between the roof deck (27.2) and the ramp: max returns 28.0-28.2 in v 14.0-14.5 |
| `M_RampWall_W` | u 53.9 .. 54.2, v 0 .. 14.1 | 28.10 | slab edge over the ramp's low end: the deck drops 27.4 -> 24.4 within 0.5 m at u 54.0-54.5, max 28.0-28.2 at the edge |
| `M_Parapet_*` (9) | 0.3 m inside each free outer face (S_W, W, N_W, Jog_W, N_M, Jog_E, N_E, E, S_E) | 28.08 | parapet returns 28.0-28.1 on every face; deck beside them 27.5-27.6. No parapet along the grandstand (gesling_stadium owns the back wall there) |
| `M_Tower_W`, `M_Tower_E` | see plan | 31.70 | 1,048 / 1,196 returns in 31.50-31.75, flat |

Bases are the DEM minimum under each part minus 0.5 m (15.5-16.9).

## Meeting Gesling Stadium (shared edge v = 0, u 0 .. 99.9)

- gesling_stadium models everything at v < 0: the stands, the tan back wall (the garage's south parapet, v -1.3..-0.6,
  top 28.05) and the deck strip v -0.6..0 at the garage deck height (27.6 for u < 55.0, then a ramp 24.51 -> 27.56).
  This hero starts at v = 0 and has no parapet there. Do not add one in the facade pass.
- The ramp heights agree at the edge: the stadium strip gives 24.99 at u 62 and this plane gives 24.98 at v 0.
  The only mismatch is the ramp's west end: the lidar puts the slab edge at u 54.2 (27.4 -> 24.4 between 54.0 and
  54.5 at v 0-13.5), and the stadium strip steps at u 55.0. That leaves a 0.8 m piece of stadium strip at 27.6 next to
  ramp at 24.5. It is a one-line change in gesling_stadium/src/massing.py (`55.0` -> `54.2` in `M_DeckStrip_W/E`);
  this lane cannot edit it. Raise it with the integrator.
- The towers are clipped to u <= 0 and u >= 99.9 so they butt onto the stand end walls. The lidar puts their faces
  0.5 m into the stand outline (u 0.5 and 99.5-100). That is within the DSM smear, so it was not modelled.
- The stadium's verify ring counted 29 lidar-only cells at the towers (405-408,-136 and 508-511,-165). These towers
  cover them now.

## Levels (only the roof and the level-3 ramp are measured)

- Roof deck 27.2-27.6 (measured). The ramp's low end is 24.3-24.45 (measured), so level 3 is ~24.35.
- Estimates at 3.1 m floor-to-floor (2.03 m clearance plus ~0.6-0.9 m double-tee and slab): L3 24.3, L2 21.2,
  L1 18.1. L1 is at the south / east grade (17.0-18.5). L2 is at the Forbes sidewalk in the west half (20.6-20.9).
  On Forbes, L1 sits half below the sidewalk: Street View shows a basement band with small grilled windows in a
  sunken areaway. The NE corner entrance is at ~18.5 (Forbes drops to 18.4 at the east end), so it enters L1.
- Stair towers: 4.0 m above the deck (31.7), so roofed stair / elevator heads.

## Elevations (Google 3D + Street View)

- **Material**: buff / tan brick (`MAT_BuffBrick`; it reads as the same tan as the stadium back wall, which
  gesling_stadium calls `MAT_PrecastTan`) with cast-stone caps and bands, and a light-colour frieze band under the
  parapet. A galvanised pipe rail runs on top of the parapet (visible all along Forbes).
- **Forbes face (north)**: it looks like a building, not an open deck. Brick pilasters about 1.2 m wide, each with a
  stepped cast-stone cap that rises a little above the parapet line. Between them are tall dark-green steel grille
  screens: a 3-wide x ~6-high grid with heavy mullions, spanning L2-L3 from ~22 to ~27. Behind them is the open
  parking (no glass). There is a white frieze band ~27.2-27.6 above the screens and an uplight sconce on each pilaster
  at ~23.5. Below that is a brick base with a projecting cast-stone sill at ~22; the basement band has small square
  grilled windows (one per bay) in a sunken areaway at the NW. The pilaster rhythm from the lidar caps (returns
  0.1-0.6 m outside the face): middle block every **3.75 m** (u -8.1, -0.3, 3.9, 7.6, 11.4, 15.1, 19.0, 23.0, 27.4,
  31.0, 34.9, 38.5, 42.4, 46.4, (50.2), 54.1, 58.2, 61.9, 65.6, 69.6, 73.3, 77.4, 81.3, 85.0, 89.2, 92.9, 97.0, 100.8,
  104.8, 108.9). West block about **3.9 m** (u -41.6, -37.75, -33.7, -30.1, -26.4, -22.3, -18.4, -14.6, -10.4). East
  block returns are sparse (u 111.4, 119.1, 122.4, 127.0, 134.9, 142.3), probably the same ~3.9 m. One wider 3-panel
  bay sits mid-block (Street View, Forbes ~5087).
- **West face (u -42.7)**: brick, with a large 3-panel grille screen high up on the north half. Below it at grade is
  the **west vehicle entrance**: a wide opening with a "P" sign, a white canopy / gate frame and the CMU red
  garage sign at the Forbes corner ("East Campus Garage ... OPEN"; a free-standing monument sign near the NW corner,
  position not measured, not on the building). The entrance drive runs south along the west face from Forbes.
- **South face of the west block (v -5.5)**: Street View 2013 shows a bay rhythm matching the north face. The lower
  bays (L1) have grey metal panels / louvres, the upper bays have open slots with pipe guard rails, and there is a
  white door with red signs at the W stair tower near the stand end. Trees t2028 and t2023 stand in front of it.
- **Towers**: brick boxes with a dark window / screen on the field side (Google 3D h16) and doors at grade. Both rise
  ~4 m above the deck with flat roofs.
- **East face (u 143.2, Beeler St)**: brick, two large grille screens on the upper level with pilasters at the
  corners (Google 3D h286). The SE corner (Street View 2013) has a tall brick corner with a small grille window, a
  white service door and a dark steel door at grade, beside the track's east end.
- **East entrance**: at the NE corner. The May 2022 photo, taken from Forbes at Beeler, shows the L1 vehicle opening
  under a concrete beam with a red-and-white "DO NOT ENTER" banner over the exit lane, plus a call box. The exact
  bay is not measured; it is on the Forbes / east face within ~10 m of the corner (u 130-143, v 31.4, or the
  north end of the east face).
- **South face of the east block (v -5.1)**: behind four big trees (t2010, t2008, t2006, t2005, 11.7-12.4 m tall).
  Google 3D shows a row of dark openings at the top level.

## Roof deck (detail for the facade pass, `cm_collide = 0` where noted)

- Concrete, yellow stall striping (review 4). Drive aisles run along u (Google 3D). Direction arrows sit near the ramp, and an
  orange-and-white crosswalk crosses at the W tower.
- **Light poles** (single heads ~32.5, two-arm heads 32.3-32.5 on the centre line), from `lidar_probe.py poles 30`:
  - north row, v 29.7-33.0, at u -33.9, -10.4, 15.3, 38.7, 61.8, 85.3, 111.1, 134.4
  - centre row, v 14.7-15.0 (two-arm heads 1.3-1.7 m along u), at u -18.4, 7.5, 31.1, 69.8, 93.1, 118.9
  - south row, v -0.1 / -3.5, at u -33.8, 15.3, 38.7, 62.1, 85.4. The ones at v ~0 stand in the stadium-side parapet
    strip: check them against gesling_stadium's back wall before adding.
  - u 141.7, v 8.4 (east edge)
  The poles are ~0.3 m with heads ~5 m above the deck, galvanised or dark grey.
- Cars are common on the deck (car-roof returns 28.5-29.3). Do not model them.

## Lidar check (`hero/verify.json`)

Run verify with the masked reference:
`node scripts/hero.mjs verify east_campus_garage --ref blender/reference/east_campus_garage/ref_masked.json`.
`src/mask_ref.py` writes `ref_masked.json`, which sets the DSM to the DEM inside the grandstand outline way/220799870
(1,331 cells: stands, press box, north masts, the stadium's parapet strip), mirroring gesling_stadium's own mask.
Re-run it (from pipeline/) whenever `ref.json` is regenerated.

- `iou_lidar_tolerant` **0.9599** (gate 0.95 passes, target 0.97 missed), `roof_residual_median_abs` **0.042**,
  `roof_residual_p95_abs` **0.097**, `cells_model_only_beyond_1m` **0**, `cells_lidar_only_beyond_1m` 287, over
  4,874 compared cells.
- **The IoU miss is vegetation and street furniture, not building.** Of the 272 lidar-only cells in an independent
  recount: 188 fall inside detected tree crowns (public/data/trees.json, r + 1.5 m): t2010 / t2008 / t2006 / t2005
  along the east block's south face (returns spread 22-29 m, a canopy profile, not a flat top), t2028 / t2023 at
  the west block's south face, t2047 at the west drive. 48 are on Forbes beyond the north face (young street trees
  and lamp posts, 2.8-4.2 m tall). The other ~36 are 2.6-6 m clusters south of the west block, at the west entrance
  drive and at the SE / NE corners (small trees and shrubs in Street View). No cell shows a flat structure top.
- Worst residual cells are cars (DSM 28.9-29.3 over a 27.2-27.5 deck; 26.2 over the ramp at 24.5).

## Scripts (`src/`)

- `massing.py`: builds `EAST_CAMPUS_GARAGE_MASSING`, runs verify against `ref_masked.json` and saves. Re-runnable:
  `"<blender>" -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/src/massing.py`.
  It reads `ref.json` points (numpy) for the deck heightfield.
- `mask_ref.py`: writes `ref_masked.json` (above).
- `lidar_probe.py`: the probes behind every number here (`grid`, `dsm`, `dem`, `vprof`, `uprof`, `hist`, `poles`),
  in frame G.

## Integration notes (for the integrate step, not this lane)

- After the manifest: `uv run --project pipeline python pipeline/tree_hero_clash.py --hero east_campus_garage --fix`,
  then `uv run python build_landscape.py` in pipeline/, re-check, and commit `public/data/trees.json` with the
  overrides. Expect clashes from t2010 / t2008 / t2006 / t2005 (crowns r 4.3-6.2 reaching the east block's south
  face at v -5.1) and t2028 / t2023 (west block). They are real trees: shrink `r` rather than remove them.
- The procedural building way/27574237 is the one to hide. The grandstand way/220799870 is gesling_stadium's.

## Uncertainties

- Levels below the roof (L1-L3) are estimates from the ramp and the grades; no section was found.
- Positions of the west entrance opening and the tower doors are not measured.
- The north-face screens: open steel grilles or glazing? Street View reads them as dark-green steel grids with the
  parking visible behind; treat them as open grilles (no `Glass` material) unless a closer look says otherwise.
- The deck heightfield is accurate to ~0.05 m (median), but crowns between nodes are linear.

## Facades (facade pass, `src/facades.py`)

Re-runnable: `"<blender>" -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/src/facades.py`.
It re-execs `massing.py` (no verify / save), rebuilds every other child collection of `EAST_CAMPUS_GARAGE`, adds
box UVs, runs verify against `ref_masked.json` and saves. Every part is placed in frame G through a `Face`
helper (s along the face, d outward, z up).

**Imagery this pass** (reference only, nothing saved): Street View Nov 2024 at 5087 Forbes (middle of the Forbes
face), Nov 2020 at the west end (Forbes / entrance drive), Nov 2024 at Forbes / Beeler (NE corner), Jun 2013 on the
south lawn of the west block.

**Collections** (32 objects, 19,832 tris, 11 materials, no glass):

| collection | what | collide |
|---|---|---|
| `_FACADE_N` | Forbes pilasters (1.2 m, 0.3 m proud, centre reveal, two-step cast-stone cap to 28.32 just above the parapet), white uplight sconces at 23.3, cast-stone sill 21.82-22.05, white frieze 27.2-27.7, basement-window sills, the east entrance (see "East entrance") | yes |
| `_FACADE_W` | west face: corner piers, two white-framed 3-panel screens (v 18.3-27.4, 3.7-10.6), vehicle entrance under the north one (v 18.8-26.9: white gate frame, lane post, header, 1.4 m white canopy), L1 opening with yellow bollards under the south one, SW corner white door | yes |
| `_FACADE_E` | east face: corner piers, two white-framed upper screens (v 17.3-27.5, 4.1-14.3), SE corner white service door + dark steel door, grilled window | yes |
| `_FACADE_S` | south faces of the end blocks: brick piers on the Forbes rhythm, grey louvred L1 panels, vents, L2 grilled openings, L3 open slots with sills | yes |
| `_TOWERS` | stair towers: 2-column grille stair window (21.0-30.6) on the field side, doors at grade (W white, E steel) with landings, steel roof-deck doors on the north faces, cast-stone coping ring (top 31.82) | yes |
| `_ROOFS` | cast-stone coping on all 9 parapets (top stays 28.08), concrete light-pole piers | yes |
| `_GRILLE_DETAIL` | dark open-level panels (`MAT_Void`, 0.01 m proud) + dark-green steel grilles (3 x 8 bays, `MAT_DoorGreen`), the lower L1 screen at the north end of the east face, basement-window grilles | `cm_collide 0` |
| `_RAIL_DETAIL` | galvanised two-rail pipe rail on every outer parapet (posts ~2.4 m), guard rails across the L3 slots | `cm_collide 0` |
| `_ROOF_DETAIL` | the 20 light poles (heads 32.45; two-arm heads on the centre row), 186 yellow stall dividers (2.75 m stalls; `../roof_stalls.json`, see Roof-deck parking below; draped on the deck by ray cast) | `cm_collide 0` |

Signs: `SIGN_1` "P" (blue, west face pier), `SIGN_2` / `SIGN_4` "DO NOT ENTER" and `SIGN_5` "ENTRANCE" (white boards under the east
entrance lintels, style in data/signs.json), `SIGN_3` "(door signs)" (note, not drawn: red signs on the W tower's field door, illegible).

Materials: `MAT_BuffBrick` (set to the shared 0.80/0.72/0.56; massing.py alone writes 0.80/0.71/0.55),
`MAT_Concrete`, `MAT_CastStone`, `MAT_DoorGreen`, `MAT_Void`, `MAT_WhiteMetal`, `MAT_SteelGalv`,
`MAT_MetalPanelDark`, `MAT_SafetyYellow`, `MAT_SignRed`, `MAT_SignBlue` (the last two only on signs).

**Street-level comparisons** (`renders/fac_*.png`, WORKBENCH, eye 1.6 m over the DEM at the Street View spots):
`fac_forbes.png` / `fac_forbes2.png` (5087 Forbes: pilaster rhythm, caps over the parapet, frieze, rail, the wide
3-screen bay, basement windows only east of it where the ground drops, as in Street View), `fac_west.png` (west end),
`fac_ne.png` (Forbes / Beeler), `fac_swlawn.png` (south lawn + W tower), `fac_aerial.png` (roof deck, ramp, poles).
The Street View pano at 5087 Forbes plots ~11 m from the face; the photo reads more like ~18 m (GPS offset).

**Lidar check after the pass** (`hero.mjs verify ... --ref ref_masked.json`): `iou_lidar_tolerant` 0.9615 (was
0.9599), `roof_residual_median_abs` 0.042, `p95` 0.097, `cells_model_only_beyond_1m` 0, lidar-only 276 (trees and
street furniture, see above), `iou_osm` 0.9617 (was 0.9725: the pilasters, canopy and copings stand 0.1-1.4 m outside
the OSM outline), `model_max_z` 32.45 (pole heads). `hero.mjs stats`: ok, SHADOW 342 / 3000, COLLIDER 10,290 / 16,000.

**Estimated, not measured** (check in review): the west entrance and L1 opening extents (from one oblique photo),
which west opening is the way in, the east-face
screen extents and the SE doors, the south-face L1/L2/L3 bay treatment (one 2013 photo through trees), the tower
stair windows and doors, sconce height. (The stall layout is now measured: see Roof-deck parking.)
Not modelled: the free-standing red CMU garage sign near the NW corner, the orange crosswalk and direction arrows on
the deck, gate arms / ticket machines (none seen).

**Open with gesling_stadium** (unchanged from the massing notes): its deck strip steps at u 55.0 against the ramp
edge at u 54.2 (one-line fix in gesling_stadium/src/massing.py). The south-row light poles at u 15.3 / 38.7 / 62.1 /
85.4 were moved from the lidar v ~ -0.1 (inside the stadium's parapet strip) to v 0.3 so they stand on this hero's
deck / ramp.

## East entrance (rebuilt Dec 2026; replaces the painted dark panel of the facade pass)

**Where it is.** On the Forbes face of the east block, next to the NE corner, not on the Beeler-side face (u 143.2), which
has only level-1 grilles and the SE service doors. OSM agrees: the `parking_entrance` node 12445628579 is at u 130.5,
v 31.4 and the service way 158266680 runs to it. Street View Nov 2024 (three panos at 5093 / 5094 Forbes) and the May 2022
photo show **three openings of two bays each**, between brick piers under every other pilaster; the first pass had one
opening over the two bays at the corner.

| opening | u | board | use |
|---|---|---|---|
| east | 135.18 .. 141.70 | DO NOT ENTER | exit; a walk behind a yellow kerb and bollards runs in along the corner pier |
| middle | 127.45 .. 133.98 | DO NOT ENTER | exit |
| west | 119.73 .. 126.25 | ENTRANCE (access symbols) | the way in, under a clearance bar |

**Sizes.** Openings 6.5 m wide; brick band 21.34..21.82; concrete lintel haunched from 21.10 mid-span to 20.76 at the
jambs (heights scaled in the panos from the grade 18.4 and the sill 21.82, about 0.1 m); clear height about 2.65 m, 2.35 m
under the boards. Boards 3.0 x 0.42 m. Gantry post (123.8, 37.0), arm to (126.9, 33.55), from two panos whose sight lines
cross there within about 0.5 m; the bar hangs 2.0-2.2 m over the ground (ParkMobile lists 6 ft 8 in). Kerbed nose with the
keep-right sign outside the pier at u 126.85.

**The hall** (`M_Entry_*` in massing.py, u 118.7..142.9, v 15..31.4): `M_Deck_E` keeps the roof and ends at the soffit
(21.34); the floor lies 3-5 cm over the DEM (18.45 at the threshold, 17.9 at the back; a flat slab would trap anybody put
down at terrain height inside). Seen in the imagery: the level-1 grille in the east wall
with the field behind it, the walk, a yellow-kerbed island with posts, light-coloured low walls deeper in. **Estimated**:
the depth (16 m), the island's outline, columns, double-tee stems, ceiling lights, and the back wall (1.1 m concrete with a
dark level beyond), which is where a walker stops.

After this change: 23,743 triangles, 646.3 kB, SHADOW 550, COLLIDER 11,067; the roof and the lidar check are unchanged.
`MAT_ConcreteHall` is dark on purpose: nothing in the renderer shades a deep room, so pale concrete reads as sunlit.
Not modelled: the red and grey garage totem and the maroon board on the street side (landscape), the pier notice.

## Roof-deck parking (stall lines and parked cars)

The roof deck is a parking lot in `data/parking.json` (the `deck` of way/27574237): its rows, in frame G, were measured
on Google top-down imagery turned to the frame (reference only), scaled by the parapets and anchored on the lidar's
centre light-pole line (v 14.85). Yellow 2.75 m stalls: a north row on the parapet (v 25.8-30.4 west / 28.3-33.6
middle / 26.2-30.8 east), a double row either side of the pale median under the centre poles (v 15.8-20.7 and
8.9-13.6), a south row on the end blocks only (v about -4.3..2.5; the grandstand side of the middle block is a drive
aisle), rows nosed to the west and east parapets inside the white lane loops (u -41.3..-36.0 and 137.0..142.3), and a
plain apron behind the E tower. Kept clear: the stair towers, the open ramp and its walls (it has stalls in reality),
the crosswalk at the W tower and every light-pole pier. `pipeline/build_parking.py` expands the rows into stalls (the
parked cars, 168 of them, at the deck height of this hero's heightfield, rebuilt from the same lidar returns) and
writes the dividers to `roof_stalls.json`; `src/facades.py` reads that file and drapes them on the deck, so the paint
and the cars share one layout. After changing the deck rows: `cd pipeline && uv run python build_parking.py`, then
`"<blender>" -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/src/facades.py`
(`CMUSIM_ROOT` points it at a worktree) and `node scripts/hero.mjs export|pack east_campus_garage`.
Not modelled: the white lane loops, arrows and the stalls on the ramp.
