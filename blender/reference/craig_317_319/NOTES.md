# 317-319 S. Craig St. (`craig_317_319`, OSM way/173058901): massing notes

A **pair of brick Victorian houses** on the east side of S Craig St, at the SE corner of S Craig and Filmore St. They
are CMU-owned. County use is retail with offices above. 317 is the south house: Kohli's Indian Imports & Food Mart,
with a brown shop awning. 319 is the north house: the former Lucca restaurant, with a brick-walled terrace. A
recessed two-storey glazed link joins the two houses. Neighbours:

- **South:** 407 S Craig (`craig_407`, modelled in this run). Its north wall is our south party wall, **v = 0**. The
  two-storey 407 hides the lower ~8 m of our south wall. Above that, the south cross gable of 317 shows over 407's roof.
- **North:** Filmore St. The north wall of 319 stands on the sidewalk, behind a strip of shrubs.
- **East (rear):** a service yard and the passage to way/173059419. Dumpsters stand on the Filmore side.
- **West:** a raised terrace (about 1 m, brick retaining / planter wall, central stair) and then the S Craig St
  sidewalk.

Sources:
- The lidar (USGS 3DEP 2024, spring).
- Google Maps 3D: top-down plus obliques from headings 45, 90, 135, 180, 225 and 270.
- Street View Sep 2026 and Nov 2024 from the S Craig St front (pano at 40.44511, -79.94874, heading 80). The time
  slider covers 2019-2026.
- Street View Nov 2024 from Filmore St: the north wall (heading 185) and the rear from the NE (heading 225).
- I found no architect, date or published floor count. The style (bracketed cornice, steep slate gables, stone
  base) suggests the 1880s-1890s.

## Frames

- **Grid G is shared with craig_407's north wall.** The origin O = (-266.26, 5.73) is the NW corner of 407. The grid
  is rotated TH = 5.0 deg.
  u = dx cos + dy sin (+u = east, away from the street); v = -dx sin + dy cos (+v = north, toward Filmore).
  Heights: h = Z - 5.80 (Z = NAVD88 - 272). `G(u, v)` in `src/massing.py` converts to world.
- The **front (S Craig St) is the WEST face**, with walls at u = 4.60. The OSM outline (u 2.5..23.6, v 1.0..19.4) is
  about 1 m short at the south (the real wall is on 407's line), and it cuts across the front. The model follows the
  lidar.
- World corners of the overall outline: SW (-261.68, 6.13), NW (-263.36, 25.41), NE (-244.83, 27.03),
  SE (-243.15, 7.75).
- Ground (DEM): the S Craig sidewalk falls from 6.06 at the north end to 5.53 at the south. Filmore St (1 m out) is
  5.76-6.03. The rear yard is 6.06-6.31. Model base Z 5.29, which is the lowest ring cell 5.59 minus 0.3. The terrace
  is raised about 1 m (Street View: about 6 risers at the central stair), so the **ground floor is estimated at
  Z ~6.9**. The DEM does not resolve the terrace.

## Massing (src/massing.py, collection CRAIG_317_319_MASSING)

Re-runnable. It runs the lidar check and saves the file. Helper scripts: `src/prof.py` writes `src/_pts.npy` (the
points in G), `src/map.py` prints height maps, `src/edges.py` prints edge extents, `src/prof2.py` prints roof
profiles, and `src/diag.py` reports residual cells, the lidar-only cells by cause, the masked IoU and raw-point
residuals.

| Object | Extent (G) | Heights (h; Z = 5.80 + h) | Notes |
|---|---|---|---|
| `M_House_S` (317) | u 4.60..18.55, v 0.00..9.05 | base -0.51, walls to 8.10 | brick box; the cornice / eave line is h ~8.3 |
| `M_House_N` (319) | u 4.60..18.35, v 10.55..19.35 | same | the rear face is 0.2 m west of 317's |
| `M_Gable_S` | u 4.45..18.65 (rakes) | ridge **14.40** at v 5.45; eaves 8.30 at v 1.85 / 9.17 | E-W gable, pitch 1.65 (59 deg). Planes `MAT_Slate`; the W and E gable ends are `MAT_SlateDark` (black slate, Street View) |
| `M_Gable_N` | u 4.45..18.45 | ridge 14.40 at v 16.05; N eave 8.36 at v 19.70 | same. Its S eave (v 12.40) is buried in the cross gable |
| `M_Cross_S` | v -0.30..5.45 | gambrel along u: eave 7.95 @4.45, knee 11.20 @7.18, **ridge 13.78 @11.70**, knee 11.36 @15.90, eave 8.00 @18.65 | south cross gable. Its S end is a brick gable wall at v 0 with a 0.3 m rake over 407's parapet (407 coping h 7.97) |
| `M_Cross_N` | v 10.35..16.05 | same profile, E eave 8.05 @18.45 | its S gable face (v 10.55) rises over the link roof |
| `M_Dormer_N` | u 9.95..11.95, v 17.00..19.60 | eaves 10.05, ridge 11.15 @ u 10.95 | brick wall dormer on the Filmore wall, with an arched window |
| `M_Link` / `M_Link_e` | u 6.00..12.00 / 12.00..18.35, v 9.03..10.57 | flat roofs 7.85 / 7.35 | glazed two-storey link. Its front is recessed to u 6.0; u 4.6..6.0 is an open entry recess |
| `M_WingS` | u 18.53..23.20, v 0..8.85 | roof h = 7.089 + 0.0353u + 0.0025v (7.76..7.92) | 317's rear wing, flat membrane (median abs res 0.02 m) |
| `M_LinkRear` | u 18.53..21.60, v 8.83..10.52 | 4.45 | one-storey rear link. u 21.6..23.2 of that strip is open (the OSM notch) |
| `M_WingN` | u 18.33..23.20, v 10.50..19.35 | 5.80 | 319's rear kitchen addition. Light painted / stucco block, glass-block windows (Street View NE) |
| `M_WingN_hi`, `_hi2` | u 18.33..20.00, v 10.5..15.0; u 20.0..20.6, v 12.5..14.6 | 7.75 / 7.60 | taller two-storey part next to the house |
| `M_Unit_N1`, `N2`, `N4`, `M_Flue_N3` | (see script) | 7.30 / 6.90 / 7.25 / 8.20 | kitchen HVAC on the wing roof. N3 is the stainless exhaust flue / hood box at the NE corner (Street View shows a tall stainless duct) |
| `M_Unit_S` | u 20.15..21.30, v 0.20..1.20 | 8.80 | unit on 317's wing |
| `M_Chimney_*` (8) | S_south u 14.9-16.4 v -0.1-0.6 (14.70); S_rear u 17.95-18.55 v 4.95-5.7 (16.40, a tall stack at the rear apex, only 4 returns); S_n1 u 6.95-7.95 v 8.0-8.8 (12.00); S_n2 u 12.05-13.3 v 7.7-8.75 (12.40); N_north u 12.0-13.35 v 18.15-19.4 (13.90); N_west u 7.0-9.2 v 18.8-19.45 (10.60); N_south u 14.8-16.25 v 10.65-11.5 (13.70); N_rear u 17.6-18.33 v 15.1-15.8 (14.60) | bottoms at 8.0 | brick. N_west is the corbelled chimney breast on the Filmore wall, with a short stack. N_north is the tall stack E of the dormer |

**Materials (5):** `MAT_BrickRed`, `MAT_Slate`, `MAT_SlateDark`, `MAT_RoofMembrane`, `MAT_WhiteMetal`.
**Triangles:** 360 in 27 objects. `SHADOW` 360, `COLLIDER` 360 (`hero.mjs stats` passes).

## Verify (hero/verify.json)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.126 m** | ≤ 0.15 ✓ |
| `roof_residual_p95_abs` | **0.403 m** | ≤ 1.0 ✓ |
| `cells_model_only_beyond_1m` | **0** | 0 ✓ |
| `iou_lidar_tolerant` | 0.6697 | ≥ 0.97 ✗ (waiver, see below) |
| `iou_lidar` / `iou_osm` | 0.5556 / 0.8698 | |

- **Roof residuals.** Only 23 DSM cells pass the "flat 3x3" filter on such steep roofs: the ridges plus the S wing.
  Their bias (-0.13) is the 1 m max-surface DSM reading the highest point of a sloped cell. Against the **raw points**
  (`src/diag.py`: 7,612 returns inside the walls, model top by raycast), the fit is unbiased: median abs 0.130 m,
  **bias 0.000**, and 72 % of points within 0.3 m. The large point residuals are returns on vertical faces: the N
  house's S gable face at v 10.4-10.8 (h 7.8..13.8 within 0.4 m of v), the chimney sides and the rear gable faces.
- **IoU: an `--accept-iou` waiver is needed.** All 217 lidar-only cells lie outside the building and are classified
  in `src/diag.py`:
  - 107: 407 S Craig's roof (v < 0).
  - 46: the **Lucca patio enclosure**, a blue awning-roofed tent over the N terrace (u -0.5..4.5, v 10..19.5,
    h 3.4-4.8 sloping to the street). It is in Street View from 2019 to Nov 2024 and in the spring-2024 lidar. It is
    **gone in Sep 2026**, which shows the bare brick-walled terrace, so it is deliberately not modelled.
  - 37: an object about 3.7 m high on Filmore St (v 20.8-25, u 9-18). Probably a parked truck at survey time; it is
    not in any imagery.
  - 18: the N passage / way/173059419 / 407 NE.
  - 9: the S Craig St street tree, the shop awning and 407's front.
  - Unexplained: none. With them masked, the tolerant IoU is **1.000** (plain 0.830, the rest being DSM edge smear).
    Model-only cells: 0.

  Suggested reason: "lidar-only cells are 407 S Craig (S party wall), the 2024 Lucca patio tent removed by Sep 2026,
  a vehicle on Filmore St, way/173059419 across the rear passage and the S Craig street tree; masked IoU 1.000,
  model-only cells 0".

## Elevations (for the facade pass)

Street View Sep 2026 front pano at heading 80 (both houses frontal). The two houses are near-twins.

- **West, the S Craig St front (u 4.60).** Each house front is about 9 m wide:
  - S house: v 0..9.05.
  - N house: v 10.55..19.35.
  - Recessed glazed link between them: v 9.05..10.55, set back to u 6.0.

  Details:
  - **Red brick, two storeys**, under a **bracketed wood cornice** at h ~8.1-8.4 (cream / light brackets with a dark
    frieze). The cornice runs across the full front and returns along the sides.
  - Above it, the **front gable face is clad in black slate** (`MAT_SlateDark`). It is a steep triangle (apex h 14.4)
    with a slight bellcast at the base, and in each house it holds one **double window** (third floor, about
    h 9.4..11.2) under a small hood. A thin vertical vent slit sits near the apex.
  - To the south of each front gable the **grey slate cross-gable slope** shows (`M_Cross_*`, west lower pitch).
  - Second floor: **4 tall 1-over-1 windows per house**, with stone sills and lintels. Their heights are not
    measured; scale them from the pano using the cornice (h ~8.3) and the terrace (Z ~6.9).
  - S house ground floor: a shopfront with the entrance and display windows behind a **brown fabric awning** reading
    "KOHLI'S INDIAN IMPORTS & FOOD MART". The awning spans about v 1..8.5, projects about 0.8 m (u 3.7..4.6) and sits
    at h ~3.6-4.4. Lidar returns at h 4.1-4.4 on u 3.7-4.4 confirm it. A cream signboard hangs under the awning.
  - N house ground floor: two large windows and a door at the terrace level. Painted murals sit on the brick between
    them (Sep 2026).
  - The glazed link front: a full-height glass bay (dark mullions) above the recessed entry. A wrought-iron
    gate / rail sits at the top of the stair.
  - A rough stone base (watertable) runs under both houses.
  - The terrace (not part of the building massing): a brick retaining / planter wall about 1 m high along the
    sidewalk at u ~0..1, with a central stair of about 6 risers at v ~8..10 and shrubs.
- **North, Filmore St (v 19.35).** Red brick on a rough-faced **stone base** (about 1.2 m, with a glass-block basement
  window):
  - Windows have stone lintels and sills. The pano (heading 185, so image left = east) shows a **wide ground-floor
    window at the east end** and narrower single windows elsewhere: about 3 per floor, staggered.
  - Positions are **not measured**: re-read them from the Filmore St pano (40.44529, -79.94852) in the facade pass.
  - The **wall dormer** (`M_Dormer_N`) has a round-arched window and stone coping.
  - The cornice continues at h ~8.3.
  - The **corbelled chimney breast** (`M_Chimney_N_west`, decorative brick panels in relief) rises from the second
    floor through the cornice at u ~7-9.
  - The tall stack `M_Chimney_N_north` rises just east of the dormer.
- **South (v 0).** The party wall. Below h 8 it is hidden by 407. Above, the **cross gable wall of 317** (brick, per
  Google 3D) rises to the apex at h 13.8, and `M_Chimney_S_south` stands on its rake. It probably has a small attic
  window (unconfirmed).
- **East (rear).** Each house has a black-slate rear gable end (Google 3D heading 270), above:
  - 317's rear wing (u 18.55..23.2): two storeys, brick, flat roof h 7.8, with a few rear windows (estimate).
  - 319's kitchen addition (u 18.35..23.2): light grey painted block / stucco walls, glass-block and small windows,
    a **stainless exhaust duct** running up the NE corner (`M_Flue_N3`), a rail on the upper roof and HVAC units.
  - The one-storey rear link between them, with a service door (estimate).
- **Roofs.**
  - Grey slate (`MAT_Slate`) on all pitched planes, with a ridge cap.
  - The gable ends of the E-W gables are black slate.
  - Gutters at the cornices.
  - Flat roofs (link and rear wings) in light membrane.

## Uncertainties

- The gambrel profile of the cross gables comes from the lidar (two pitches, both houses agree to 0.1 m). From the
  street it reads as a plain slope. Keep the knee.
- The exact wall line under the front cornice (the lidar puts wall returns at u 4.4-4.8). The cornice projection is
  probably only about 0.2-0.3 m, so the facade skin should sit at about u 4.6 and the cornice should project to
  about 4.35.
- `M_Chimney_S_rear` (top 16.4) rests on only 4 returns. It is probably a slender flue or stack at the rear apex.
- The rear ground floors could not be seen from the street. All rear openings are estimates.
- The 2026 tenant of 319 (Lucca has closed) is unknown. Do not add Lucca signage. Kohli's awning is current (Sep 2026).

## Integration notes (not this lane)

- `hideProcedural`: none. Only our own OSM way is replaced.
- The procedural 407 is replaced by the `craig_407` hero. Our south wall sits on its north wall line (v 0), and the
  south rake (v -0.3) overhangs 407's parapet by 0.3 m above its coping.
- Tree clash check: the S Craig street tree at the SW corner (u -3..1, v -2..4) stands in front of both heroes.

## Facades (src/facades.py)

Re-runnable. It re-execs massing.py, rebuilds every other child collection of `CRAIG_317_319`, adds box UVs, runs the
lidar check and saves. Each wall gets a skin `OFF` = 0.10 m proud of the massing face, with openings recessed back to
it (glass at w 0.02). The massing is unchanged and stays the shadow source. `src/vdiag.py` re-runs verify with one
facade object removed at a time, which is how the ridge-cap regression below was found.

**Evidence.**
- Street View Sep 2026 from the S Craig St front. Pano 40.44511,-79.94874 = G (-7.9, 7.2), at heading 80 / fov 90,
  heading 96 / fov 45 (317 frontal) and heading 58 / fov 45 (319). Also pano 40.44521,-79.94878, heading 110.
- Street View Nov 2024 on Filmore St. Pano 40.44529,-79.94852 = G (12.5, 25.5), headings 185 and 200 for the N wall,
  and pano 40.44533,-79.94835, heading 215, for the kitchen wing and the rear from the NE.

**Method.** I measured positions by back-projecting pixels onto the wall planes. For each pano I fitted a pinhole
camera to lidar anchors: the house corners, cornice h 8.35, gable apexes h 14.40, the dormer centre u 10.95 and the
chimney breast u 8.1. The camera model uses the URL pitch and heading, and the URL fov is the vertical fov. Residuals
are 0.1-0.5 m. The fitted cameras sit within 1.5 m of the GPS positions. The two Filmore views agree to about 0.15 m.

| Collection | What |
|---|---|
| `CRAIG_317_319_FACADE_W` | **S Craig St front**, brick. **2nd floor (both houses):** 4 one-over-one sash windows, sill h 5.50, head 7.40, stone sills and flat stone lintels. 317 at v 7.20-8.25 / 5.25-6.30 / 3.15-4.20 / 0.95-2.00; 319 at v 17.45-18.40 / 15.55-16.50 / 13.50-14.45 / 11.30-12.25. **317 ground floor (Kohli's):** brown wood door v 7.12-8.22, h 1.35-3.40; glazed shop door + sidelight v 5.08-6.54 to h 4.00 (transom bar 3.42); display window v 1.71-3.54, h 1.88-3.95. Brown fabric **awning** v 0.85-8.65: wall line h 5.00, front edge h 4.35 at 0.95 m out (the lidar's awning returns), 0.43 m valance, closed ends. **319 ground floor:** glazed double door with transom v 15.58-16.88, h 1.35-4.20; tall window v 12.08-13.12, h 1.75-4.10; heavy stone lintels. **Link front** (u 6.0): curtain wall h 1.35-7.43 (centre mullion, transoms 3.70 / 5.56, glass doors), brick fascia to 7.85. **Cornice** on both fronts and the recess returns: cream crown h 8.12-8.34 projecting 0.38, frieze board, cream block brackets every ~0.5 m (h 7.80-8.12). Narrow attic window in 319's S cross-gable wall over the link (u 7.40-7.90, h 8.75-10.10) |
| `CRAIG_317_319_FACADE_N` | **Filmore St wall of 319** (v 19.35), brick on a rough brown stone base (to h 1.10, glass-block basement window u 13.8-14.9). **Ground floor:** W window u 7.60-8.60, h 2.35-3.95, under the chimney breast; middle window u 11.00-11.80, h 1.95-3.20; wide E window u 13.95-15.95, h 1.95-3.25 (centre mullion). **Upper:** stair-landing window u 11.00-11.80, h 4.35-6.10; 2nd-floor E window u 14.40-15.60, h 5.40-7.35. **Corbelled chimney breast** u 7.0-9.2: rises through the cornice into `M_Chimney_N_west`, stepped corbels down to a pendant at h 4.7, 3 dark slots. **Wall dormer:** brick face 0.42 proud (v 19.77, in front of the main eave at 19.70), h 7.10 to the M_Dormer_N gable (eaves 10.05, apex 11.15). It has a round-arched window (u 10.53-11.37, sill 7.30, spring 9.00, apex 9.42) that breaks the cornice, plus stone rake coping and kneelers. Cornice segments either side |
| `CRAIG_317_319_FACADE_E` | Rear walls. **319 above its kitchen wing** (u 18.35, h 5.8-8.1): a door out to the wing-roof deck (pano 215 shows a door and rail). **Kitchen addition:** tan square-tile cladding (`MAT_TanTile`) on a brick base, light metal coping. On its Filmore face, a tall window at u 21.9-22.7, h 2.2-5.3 and a boarded opening (both pano 215). On its E face, a back door with a hood (estimate). **317's rear wing E face** (brick, estimates): 2 + 2 windows, an upper window and a service door, metal coping. **Rear link** E face: service door (estimate) |
| `CRAIG_317_319_ROOFS` | `F_Gables`: cream bargeboards on all 8 rakes (front and rear gables) and the cream hoods over the gable windows. `F_Roofs`: corbelled caps on the 8 chimneys |
| `CRAIG_317_319_TERRACE` | The raised terrace in front of both houses (Street View), top h 1.30 (stone paving, brick sides). It runs from the sidewalk wall at u 0.30 to the houses and into the link recess (to u 6.0). A 0.35 m brick planter parapet with a stone cap (h 1.55, kept < 2 m above the DEM so it adds no lidar cells) runs along S Craig and the Filmore end. A 6-riser stair at v 8.60-10.60 rises from the sidewalk to the link entry |
| `CRAIG_317_319_TRIM_DETAIL` | (cm_collide 0) Window frames and meeting rails, stone sills, bracket blocks. Front gables: double window (2 sashes, 1.9 m, h 9.00-10.30) with casing and sill, vent slit near the apex, bellcast slate flare over the cornice. Also: ridge caps (+1.5 cm only, see below), chimney flue tops, the roof-deck rail on the kitchen wing, louvres on the kitchen HVAC units, iron stair rails, the wrought-iron gate at the link entry, and the stone coping on 317's south cross-gable wall over 407 |
| `CRAIG_317_319_SIGN_DETAIL` | `SIGN_1` "KOHLI'S INDIAN IMPORTS & FOOD MART": on the awning valance, v 1.5-8.0, panel in `MAT_AwningBrown` |

**Materials (11):** from the massing, `MAT_BrickRed`, `MAT_Slate`, `MAT_SlateDark`, `MAT_RoofMembrane` and
`MAT_WhiteMetal`. Shared names, same colours as the other heroes: `MAT_GlassDark`, `MAT_MullionDark` and
`MAT_CastStone`. New: `MAT_BrownStone` (sandstone base, sills, lintels, copings), `MAT_AwningBrown` (the awning and
the wood door) and `MAT_TanTile`.

**Stats:** 3,492 triangles in 57 objects. `SHADOW` 360, `COLLIDER` 2,203. `hero.mjs stats` passes.

**Verify:** no regression.
- Roof median 0.126 m, p95 0.403 m, model-only cells 0, all as massing.
- `iou_lidar_tolerant` 0.6819 (0.6697 before): the awning, gate and stair fill lidar-only cells at the front. Lidar-only
  cells: 209.
- The IoU gate still needs the `--accept-iou` waiver given above.
- A first version had ridge caps 6 cm proud. That moved the roof median from 0.126 to 0.170, so the caps now sit
  +1.5 cm over the ridge.

**Street-level comparison:** renders/facades/ (EEVEE, eye 1.6 m above the DEM at the pano spots):
- sv1_front.png and sv2_317.png (front pano);
- sv5_n_corner.png (heading-110 pano);
- sv3_filmore.png and sv6_filmore_w.png (Filmore pano);
- sv4_ne.png (NE pano);
- air_nw.png.

They match the panos:
- the 4 + 4 upper windows, the awning band and the shopfront under it;
- 319's door and window, the glazed link with its gate, and the stair;
- the hooded double windows in the black-slate gables;
- the N wall's staggered window column under the dormer, with the arched dormer window crossing the cornice;
- the corbelled breast over the W window, and the wide E window.

Not modelled:
- the murals on 319's front;
- the cream signboard under the awning (not legible);
- the planters and shrubs on the terrace;
- the posters in the display window;
- the brick recessed panels in the frieze.

**Uncertain / estimates:**
- **Rear openings.** All of 317's rear wing, the rear link door, the kitchen wing's E door, and the door and deck rail
  behind 319 (placed from the pano-215 glimpse). No imagery reaches the yard.
- **Floor and terrace level.** Taken as h 1.30-1.35 from the door sills in the front panos. The DEM does not resolve the
  terrace.
- **Dormer height.** The dormer's gable keeps the lidar heights. In the Filmore pano its kneelers look closer to the
  cornice than the lidar eave (10.05).
- **Gable windows.** Width 1.9 m, as measured. Centred on the ridge line.

**Integrate step:** suggested `data/signs.json` entry for `craig_317_319` `SIGN_1`: cream (#e8dcc0) serif capitals on
no background (they are printed on the brown valance).

## After review (export pass)

The review fixes changed the massing: gambrel knees on the E-W gables at h 11.25, the rear-apex stack is now a brick
base plus a metal flue (`M_Flue_S_rear`), the dormer cheeks are brick, and `CROSS_N`'s E eave is 8.00. They also
added `FACADE_S` (two windows in 317's S cross gable) and the split terrace edge. See REVIEW.md, "Fixes after review".
The tables above describe the pre-review state wherever they differ.
