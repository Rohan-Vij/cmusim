# 213 S. Craig St. (OSM way/173057618), `craig_213`: massing notes

Not CMU (`cmu:false`). OSM: building=commercial, amenity/healthcare=dentist, addr 213 South Craig Street, 95 m2. A
dental office. The OSM `name` tag is a person's name; per the lane brief no person's name goes into the model or the
manifest beyond what a public sign shows, and the signs seen so far are not legible. Register it as
`--name "213 South Craig Street"`.

NE corner of S. Craig St and Winthrop St; the street front faces west, the side faces Winthrop St (south). The S end
of the row of four attached brick row houses: 207 (craig_207, Crepes Parisiennes), 209 (craig_209), 211 (craig_211),
213 (this). 211 is N of the N party wall. Zebina Way is behind (east).

Architect / year: not found (19th-c. Oakland row house, same build as 207 / 211: two brick storeys + a slate mansard
storey with one gabled dormer on the front, box cornice). Height from lidar: front roof 16.2-16.3 over sidewalk
5.7-5.8 = ~10.5 m; Winthrop parapet 16.7; chimneys 17.4.

Massing: `src/massing.py` (re-runnable, saves the .blend, runs the lidar check). Probes, all read-only (copies of
craig_211's):
- `src/grid.py`: height grids in G. `python blender/reference/craig_213/src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
- `src/prof.py`: profile along one axis inside a strip. `python .../prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
- `src/fit.py`: robust plane fit `python .../fit.py u0 u1 v0 v1 zlo zhi [quad]`.
- `src/audit.py` (run in Blender): classifies the verify check's lidar-only cells by owner (`src/_audit.json`), then a
  raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. Sidewalk in front (DEM) 5.71-5.84 (S. Craig falls to the S); Winthrop St
  falls to the E: 5.6 at the corner, 5.0 at the main block's rear, 4.7-4.8 at the ell's rear. `Z_BASE` 4.35.
- Grid G = world rotated +5.07 deg CCW, **the same frame as craig_207 / craig_211**:
  - `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (rear, Zebina Way), -u = the S. Craig St front, +v = north (211), -v = Winthrop St.
- OSM outline in G: u -265.60..-249.50, v 122.13..128.00 (a rectangle). 211 is v 127.95..133.80.

## Measured (USGS 3DEP 2024 lidar, 15,298 returns in ref.json)

| Part | Measure | Evidence |
|---|---|---|
| N side | party wall with 211 at v 127.95 (craig_211's line: the two ell roofs meet in a ridge at v 127.90) | 211 NOTES, fit.py |
| S side (Winthrop face) | roof returns end at v 122.00 along the whole main block (16.60-16.71, 15 returns at v 122.00-122.14); OSM 122.13 -> v 121.98 | prof.py v, raw points |
| street front | cornice + gutter 13.67-13.85 from u -266.1 to -265.6 (211 measured to -266.30); brick face u -265.98, the row's line | prof.py u |
| mansard | 13.78 at u -265.65, 14.10 at -265.35, 14.44 at -265.05, 14.76 at -264.90, 15.14 at -264.75, flat roof 16.21+ from -264.45. Modelled with 211's section (foot -265.62 / 13.76, top -264.38 / 16.20) so the two halves of the row meet with no step; the lidar suggests a gentler lower slope (~1.4) and a steep curb at the top (see Uncertainties) | prof.py u, two strips |
| dormer | gabled, centre v 125.12 (peak 15.84 at v 125.04, 15.79 at 125.22; returns 0.6-1.4 m above the mansard at v 124.47..125.76), modelled v 124.54..125.70, front face u -265.60, eaves 15.30, ridge 15.84 | raw points |
| main flat roof | craig_211's crowned surface z = 16.31029 - 0.0058756 (u+260) - 0.0073376 (u+260)^2: 16.20 at the mansard top, 16.31 crown at u -260.4, 16.16 at the rear wall. Own fit (370 returns, med abs res 0.019) agrees within 0.02 m | fit.py |
| S parapet | level top 16.66-16.68 (v 122.0-122.2, u -264..-256.6), modelled 16.70 over v 121.98..122.33 with a white coping. The roof ramps up to it: 16.30 at v 122.8, 16.39 at 122.6, 16.48 at 122.5, 16.56 at 122.4, 16.62 at 122.3 (modelled as a membrane ramp v 122.31..122.88). Front corner: the end wall follows the mansard 0.2-0.3 m proud (14.23 at (-265.48, 122.0), 15.14 at (-264.84, 122.09)) and curves up to the level top; rear corner: drops from 16.58 at u -256.05 to 16.20 at the rear wall (Street View: the coping turns down in a scroll) | prof.py v, raw points |
| chimney S1 | on the S wall, u -262.55..-261.85, v 121.96..122.76, top 17.42 | 8 returns 17.22-17.42 at u -262.45..-261.94 |
| chimney S2 | on the S wall, u -257.90..-257.22, v 121.96..122.80, top 17.41 | 6 returns 17.19-17.41 at u -257.78..-257.34 |
| main rear wall | u -255.80 (= 211): roof p50 16.16-16.22 to u -256.1, mixed at -255.95, the ell plane from -255.5 | prof.py u |
| rear ell (N half of the rear) | u -255.80..-249.90, v 123.45..127.95. Roof plane z = -48.96476 - 0.00531 u + 0.49569 v (162 returns, med abs res 0.021), 26 deg down to the S: 15.76 at the ridge on the party line (= 211's ell ridge), 13.84 at v 124.0, then level 13.84 to the S wall (13.78-13.93 at v 123.5-124.1: corbelled cornice / gutter). S wall v 123.45 (first returns 123.5). Rear wall u -249.90 (returns to -249.95, ground from -249.8) | fit.py, prof.py v / u |
| rear chimney | on the ell's rear wall, u -250.70..-249.90, v 125.62..126.56, top 16.09 | 9 returns 16.00-16.09; roof returns at (-250.68, 125.58), (-250.76, 126.10) bound it |
| brick bay | at the W end of the ell's S wall, u -255.82..-254.35, v 122.20..123.45, flat top 13.90 (returns 13.75-14.07 over u -255.3..-254.1, v 122.1..123.6). Street View: the tall stair window in a wall plane that projects from the ell wall on stepped brick corbels, above the wood addition. Modelled from 9.30 (the addition's roof) | raw points + Street View |
| wood addition | one storey across the ell's S side, u -255.82..-249.95, v 121.85..123.45. Shed roof z = 9.21 + 0.36 (v - 121.95) (35 returns 9.19-9.72): 9.17 at the Winthrop edge, 9.76 at the ell wall. No returns over v 122.8..123.4 (a shadowed strip against the ell wall). Returns start at u -254.85; the W end is extended to the main block's rear wall (Street View: the boards start at its corner) | raw points + Street View |
| hedge | v 120.0..121.6 along Winthrop, u -255.5..-249.5, top 7.0-7.3 (ground 4.8-4.9): a clipped yew hedge (Street View). Landscape, not modelled | grid.py |

## Objects (collection `CRAIG_213_MASSING`, 11 meshes, 260 triangles, all closed)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| M_Main | u -265.98..-255.80, v 121.98..127.95 | 4.35 .. 16.31 | prism along v: brick walls to 13.76, a navy ledge behind the cornice, slate mansard face (u -265.62..-264.38), crowned membrane roof. Same section as craig_211's M_Main |
| M_Cornice | u -266.32..-265.96, full width | 13.20 .. 13.76 | dark navy box cornice (MAT_PaintNavy); the red scroll brackets are facade detail |
| M_Parapet_S | u -265.98..-255.80, v 121.98..122.33 | on M_Main's top .. 16.70 | brick, white coping top face (MAT_TrimWhite); its bottom is exactly M_Main's top line, so no coplanar overlap |
| M_RoofRamp_S | u -264.38..-255.78, v 122.31..122.88 | 15.86 .. 16.62 | membrane ramp from the parapet down to the main roof |
| M_Chimney_S1 / S2 | see table | to 17.42 / 17.41 | brick, 0.02 proud of the S face (no coincident faces with the parapet) |
| M_Dormer | u -265.60..-264.45, v 124.54..125.70 | 13.86 .. 15.84 | gable dormer: white-trim cheeks / face, slate roof; the window is facade detail |
| M_Ell | u -255.82..-249.90, v 123.45..127.95 | 4.35 .. 15.76 | brick, roof down to the S, level strip 13.84 at the S wall |
| M_Chimney_Rear | u -250.70..-249.90, v 125.62..126.56 | 14.35 .. 16.09 | brick, flush with the ell's rear wall |
| M_Bay | u -255.82..-254.35, v 122.20..123.47 | 9.30 .. 13.90 | brick bay (corbels / window are facade work), membrane top |
| M_Addition | u -255.82..-249.95, v 121.85..123.47 | 4.35 .. 9.76 | dark brown board siding (MAT_WoodDeck, = craig_211's value), membrane shed roof |

World coordinates (x, y): front centre at the brick face (-275.98, 100.98); front SW corner (Craig / Winthrop)
(-275.72, 98.00), NW corner on the 211 line (-276.25, 103.94); S face centre (-270.66, 98.45), S rear corner
(-265.58, 98.90); dormer face (-275.62, 101.16); S1 (-271.99, 98.72); S2 (-267.37, 99.13); bay (-264.90, 99.18);
addition S face centre (-262.68, 99.02); ell S wall centre (-262.52, 100.64); ell rear wall centre (-260.03, 103.12);
rear chimney (-260.46, 103.48). Main entrance (door built by craig_211, see below): world (-276.31, 103.31).

## Facade notes (reference only, nothing saved or traced)

Evidence: Street View Sep 2026 static thumbnails of pano `KVnCdWYCXabL7d6R5pYEtA` (far side of S. Craig, yaw 118:
the whole front of 211 + 213 at ~60 px/m); Street View Nov 2024 pano `J3mpvIVV9ugmvflP-_Nsrw` (4606 Winthrop St,
across the street: yaw 315-355 for the Winthrop face, the ell, the bay and the addition, ~yaw 330 close-up); a user
photosphere (Apr 2024) from the SW corner of Craig / Winthrop showing the S end of the row; Google 3D obliques from
headings 0, 45, 225, 315.

Street (W) face, s = 127.95 - v (5.97 m wide):
- **Brick:** red running bond (MAT_BrickRed, = 207 / 211). A red-painted downspout runs full height at the S corner.
- **Ground floor:** the S half of the **shared double portico** with 211 sits at the N end (s 0..1.45; the corner
  house's red door with transom at s ~0.23..1.03, cream pilasters, entablature with red blocks, navy cap band). Then
  two tall 1-over-1 windows with blinds (centres about s 2.7 and 4.6, ~0.95 wide, sill ~7.3, head ~9.3; navy frames,
  red sash, cream stone sills / lintels, as at 211). Between the door and the first window: a small dark nameplate on
  the brick (~z 7.9) and a blue oval sign on a bracket over it (~z 8.6): wording not legible at the available
  resolution, so `(...)` notes if built as SIGN panels. Stone water table and basement grilles under the windows; the
  stoop's S flight runs down to the S in front of the first window (built by craig_211).
- **Second floor:** three 1-over-1 windows (centres about s 0.9, 2.9, 4.8), same type as 211 (sill ~10.9, head ~12.6).
- **Cornice (13.2-13.76):** dark navy box cornice with **red scroll brackets** at the 211 party line (211 built its
  half) and at the S corner, where the cornice meets the parapet's end.
- **Mansard (13.76-16.2):** dark grey slate, the gabled dormer (white trim, one sash) over the middle bay.

Winthrop (S) face:
- **Main block:** red brick, the shaped parapet with a white coping (scroll at both ends), two chimneys. Windows
  (approximate, from the obliques; recheck in the facade pass): two small windows high in the third storey toward
  the front, one or two on the second floor, two on the ground floor in the rear half, same trim as the front. The
  clipped hedge (landscape) hides the base.
- **Ell (set back 1.5 m):** brick with two 1-over-1 windows on the second floor (white sills / lintels, red sash) and a
  corbelled brick cornice at 13.6-13.84; a downspout at its W end.
- **Bay:** a tall window (navy frame, red sash) facing S, white lintel; stepped brick corbels under it, down onto the
  addition roof.
- **Addition:** dark brown horizontal board siding, a corner board at the E end, a small window with a blue-grey frame
  and red sash toward the W end facing Winthrop; metal flashing where its roof meets the ell wall, two vent pipes.
- **Rear (E):** open wooden porches / a stair at the ell's rear end (seen past the addition's E corner), a concrete
  stair and walkway from Winthrop into the rear yard along the addition's E end, a wood fence. These belong to the
  shared rear yard of 211 / 213 (craig_211 built its own porches only).

Materials so far (6): BrickRed, Slate, RoofMembraneDark, TrimWhite, PaintNavy, WoodDeck (shared names and values
with craig_211). The facade pass will need Glass, `MAT_AwningRed` (red sash / doors / brackets, as 211),
`MAT_TrimDark` / metal for rails and the flashing, Concrete.

## Coordination with neighbours

- **The shared portico, both doors, both stoop flights, the lanterns and a brick strip behind the corner house's
  half are already built by craig_211** (`CRAIG_211_ENTRY` / `FACADE_W`, s(211) 4.40..7.30 = v 129.40..126.50). This
  hero must not rebuild them. craig_211 put that brick strip on 211's brick line (u -265.98) and closed it back to
  u -265.60 because it expected a procedural corner house there; this massing's front face is also at u -265.98, so
  where the strip sits (v 126.50..127.95, up to z 9.70) the two are coplanar. The facade pass should keep this hero's
  W skin off v 126.50..127.95 below 9.70 (or the integrate step should drop 211's strip), and say which.
- The ell ridge meets craig_211's ell ridge on the party line at the same height (15.76); the main roof and mansard
  use 211's section, so every face on v 127.95 is hidden back-to-back.
- The 211 notes mention a future corner-house hero may trim the brick strip; lanes may not edit other buildings'
  files, so this is for integration.

## Uncertainties

- Mansard section: kept identical to 211's for a seamless row; the lidar here reads a lower slope with a steep curb
  near the top (0.3-0.7 m below the model at u -264.8..-264.5). Raw misfits -0.6..-0.8 m there.
- Party line N (127.95) is craig_211's (lidar-backed); the S face (121.98) is measured.
- The bay's E edge (u -254.35) and S face (v 122.20) are +-0.3 m (lidar mixes the bay top with the addition roof
  under it).
- The addition's W end (u -255.82) and the strip v 122.8..123.4 have no returns; both come from Street View.
- S-face window counts and positions are from obliques: +-0.3 m and possibly one window more or less per floor.

## Lidar check (`node scripts/hero.mjs verify craig_213`, report `hero/verify.json`)

- roof_residual_median_abs 0.027 m, p95 0.103 m (19 compared cells), bias -0.027. cells_model_only_beyond_1m 0.
  iou_osm 0.867. model_max_z 17.42 (S1), dsm max in footprint 17.41.
- iou_lidar_tolerant 0.559: gate and target missed, the same situation as craig_211 / craig_207: all 104 lidar-only
  cells are other structures or clutter inside the check buffer (`src/audit.py`, `src/_audit.json`): 211 S. Craig
  way/173057617 (75 inside + 7 next to its outline), 209 S. Craig way/173057616 (5 + 2), and 15 on open ground (the
  street tree / pole at the Craig-Winthrop corner, rear-yard fences, porches and trees at u -248..-245). None inside
  213's own outline, so the neighbour-masked tolerant IoU is 1.0. Export needs `--accept-iou` with that reason.
- Raw-point roof check (`src/audit.py`, every return over the model above z 12.5): 853 returns, 3 tree-like
  (> 1.5 m above); the rest median |res| 0.030 m, p90 0.268, p95 0.494. The 26 misfits > 0.6 m: the mansard curb
  (above), dormer cheeks / mansard foot (-1.4..-1.5 at (-265.4, 125.6)), chimney edges (-1.0..-1.1), and wall-face
  smear along the main block's rear wall over the ell and the bay (+0.6..+1.4 at u -255.7..-255.2; craig_211 reports
  the same band), one return in the ell roof near its rear corner (-1.35).
- Stats (`node scripts/hero.mjs stats craig_213`): ok, 260 triangles, 6 materials, SHADOW 224 / 3000,
  COLLIDER 224 / 16000.

Massing check renders (Blender workbench, not for the user): `renders/m_sw.png`, `renders/m_se.png`.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/craig_213.blend --python blender/reference/craig_213/src/facades.py` re-execs
massing.py, rebuilds every other child collection of `CRAIG_213`, box-UVs, prints stats, runs the lidar check and saves.
Pre-pass backup: `src/_pre_facades.blend.bak`. Walls get a skin 0.12 m proud of the massing face (the addition's
siding 0.06) with the openings revealed back to the glass, so the massing stays the shadow / collider source. Helpers are
craig_211's (craig_207's), copied unchanged; materials are the row's shared names and values (12: the massing 6 + Glass,
MullionSilver, TrimDark, Concrete, AwningRed, SignNavy).

Evidence (reference only, nothing saved or traced; Street View static thumbnails in Chrome):
- `olXQfjy_Q7-yIsSg14RNKg` (Sep 2026, SW corner of Craig / Winthrop), headings 52-100: the whole street front of 213
  (window bays, cream base with two basement grilles, red corner downspout, nameplate, oval sign on an arm, dormer,
  cornice brackets) and the Winthrop face end-on (window columns, the parapet's front scroll).
- `J3mpvIVV9ugmvflP-_Nsrw` (Nov 2024, Winthrop St opposite the addition), headings 280-10, level and looking up: the
  Winthrop face, bay, ell wall, addition, the concrete stair and gate. Window columns were placed by triangulating the
  pano (camera at G (-249.8, 115.4), fit residual < 0.9 deg on five known corners / chimneys) and intersecting the
  bearings with each wall plane.
- The street-front window bays were re-measured from the corner pano with a projective fit (pilaster edge and corner
  known): the bays are at s 0.98 / 3.04 / 5.10 (s = 127.95 - v), not 0.9 / 2.7 / 4.6 as estimated in the massing pass;
  the S window is 0.45 m from the corner (its frame is ~0.4 m from the red downspout in the photos).

Collections: `FACADE_W` (street skin above 211's strip, cream base, sills, lintels, corbel band, cornice end cap,
brackets, dormer face), `FACADE_S` (Winthrop skin, chimney breasts, bay, ell S wall + corbelled cornice, addition siding
and fascia), `FACADE_E` (bay E side, ell back wall, addition E end), `ENTRY` (Winthrop stair, yard landing, door step),
`ROOFS` (parapet coping, chimney caps, bay cap, flashings), `TRIM_DETAIL` (sashes, frames, basement grilles, siding laps,
dentils, downspouts, soffit, gutter lip, iron sign arm, flue pots, vent pipes), `RAIL_DETAIL` (stair handrail, gate),
`SIGN_DETAIL` (SIGN_1, SIGN_2).

Street (W) face, s = 127.95 - v (0..5.97; the frame runs 0.12 past the corner so the skins close it):
- **211's portico zone is left alone.** Below z 9.70 the street skin starts at s 1.45 (v 126.50), so nothing lies on
  craig_211's brick strip (s 0..1.45, face u -266.10, top 9.695); above 9.70 this skin covers s 0..1.45 up to the
  cornice. 211's strip end face at v 126.50 closes this skin's edge and its top face closes the gap under the upper
  skin, so **the integrate step keeps 211's strip as is** (nothing to drop). Doors, portico, lanterns, stoop and steps
  stay 211's.
- Brick to the cornice (13.20); cream stone base to 6.55 (0.15 proud) with two basement windows with dark iron grilles
  under the ground-floor windows (the first is partly behind 211's S flight, as in the photos).
- Second floor: three 1-over-1 sashes at s 0.98 / 3.04 / 5.10, 0.98 wide, 10.90-12.60, blinds in the upper 40 %.
  Ground floor: two at s 3.04 / 5.10, 0.95 wide, 7.30-9.35, blinds down. Navy frames, red sash, cream sills / lintels.
- Cornice: corbelled brick band (12.86-13.20), white soffit, red gutter lip, red scroll brackets at the 211 party line
  (this half) and wrapping the Winthrop corner; a navy end cap closes the box cornice over the corner.
- Red downspout at the S corner, gutter to sidewalk.
- **SIGN_1**: the blue-grey nameplate between the door and the first window (s 1.50-2.05, z 7.89-8.29; three lines,
  not legible) -> `(...)` note. **SIGN_2**: the blue oval hanging sign on a black iron arm and brace just S of the
  portico (arm at s 1.92, z 9.60, 0.86 out; oval 0.50 x 0.42, z 9.05-9.47, hung perpendicular to the wall; not
  legible) -> `(...)` note. Neither is drawn. No house number is visible.
- Dormer: one white 1-over-1 sash in cream casing, rake boards (as 211).

Winthrop (S) face, main block (s = u + 265.98, 0..10.18):
- Two window columns, Street View triangulated: A at u -262.00 (third storey + ground floor), B at u -259.60 (third,
  second and ground floor). Third storey 14.25-15.85 (0.72 wide), second 10.90-12.60, ground 7.30-9.35 (0.80 wide);
  same navy / red / cream trim as the front. The front 4 m is blank brick (as in both panos).
- White stone coping (0.14 thick, 0.05 overhang) along the whole shaped parapet: up the mansard at the front corner,
  level at 16.74, dropping in the rear scroll to 16.24; the chimney breasts rise flush from it (stone caps).
- Dark downspout near the rear corner (u -256.7), a small security light over column B's ground-floor window.
- The base is hidden by the 2.3 m yew hedge (landscape), so the brick runs to the ground.

Bay, ell, addition:
- Bay (u -255.82..-254.35): brick skin on its S and E sides, one tall stair window (0.80 x 2.40, 10.40-12.80) facing
  Winthrop, two stepped corbel courses at its foot on the addition roof, a white cap (13.78-13.96) where the parapet's
  scroll comes down onto it.
- Ell S wall (above the addition): two white 1-over-1 windows at u -253.30 / -251.30 (0.85 x 1.95, 10.75-12.70),
  corbelled brick cornice (plain course, dentils at 0.22, projecting top course to 13.88). Grey downspout at its rear
  corner from the eave to the yard landing.
- Addition: dark brown board siding (lap shadow lines every 0.21 m), corner boards, cream fascia; one window toward the
  W end (u -254.05, 0.95 x 1.30, sill 7.65) with a blue-grey frame (`MAT_SignNavy`), red sash and a white sill; metal
  flashing up the ell wall E of the bay, two vent pipes on the roof.
- Ell back (E) wall on the raised yard: brick from a concrete base (to 6.40), the rear chimney stack flush with it.
  **ASSUMED** (not visible from any public view): a back door at v 123.75..124.60 (sill 6.62) and one upstairs window.

### Entrances

| Entrance | Faces | Where (G / world) | Sill | Approach |
|---|---|---|---|---|
| Main (213) | S. Craig St (W) | door s 0.23..1.03 = v 127.72..126.92, built by craig_211; world (-276.31, 103.31) | 6.62 | craig_211's shared stoop: its S flight runs 5 risers down to the S to v 125.05, sidewalk 5.76; nothing of it is built here |
| Winthrop stair to the rear yard | Winthrop St sidewalk (S) | concrete stair along the addition's E end, u -249.87..-248.87, foot at v 120.00 (hedge line, world (-259.00, 97.49), ground 4.67), top at v 123.25 | yard 6.30 | 11 risers of 0.148, treads 0.325, black iron handrail on the open E side on three posts, a black iron gate at the top (non-colliding). Yard landing u -249.87..-248.60, v 123.25..124.90 at 6.30 (world (-259.19, 101.50)) |
| Back door (ASSUMED) | the raised rear yard (E) | ell back wall v 123.75..124.60, world (-259.77, 101.62) | 6.62 | landing 6.30 -> step 6.46 (0.35 deep) -> threshold 6.64 |

The lidar puts the rear yard at 6.3-6.7 behind the ell (returns at u -249.5..-248, v 125.5..127.5), while the 1 m DEM
reads 4.7 there (interpolated under the raised yard). The stair top and the landing use 6.30; the ell's back wall shows
a concrete base down to the DEM north of the landing.

### Landscape hand-off

- **Winthrop sidewalk misplaced**: `sidewalk_winthrop_31_59` in `data/landscape/craig_fifth.json` runs at v 121.1..123.6
  past this house (G; e.g. world (-273.53, 97.32) / (-273.77, 99.76)), i.e. up to 1.6 m inside the building's S wall
  (v 121.98). From the Winthrop pano the real walk is kerb to hedge, about v 118..120, with the hedge at v 120.0..121.7.
- **Yew hedge** along the whole Winthrop face, u -265.5..-249.9, v 120.0..121.7, clipped box about 2.3 m high
  (lidar top 7.0-7.3 over ground 4.8 at the rear end; lower toward the Craig corner in the photos).
- **Raised rear yard** behind the ell at about 6.3-6.6 (the DEM reads 4.7), shared with 211; E of the stair a timber
  retaining wall with a wood board fence on top along a small paved parking pad at sidewalk level (u -248.8..-245,
  v 121.5..123.5); a utility meter rack on the neighbouring wall E of the pad.
- The porches seen at two levels behind the ell from Winthrop St are craig_211's (N of its ell), not this house's.

### Sign style wishes (for `data/signs.json` at integrate; not edited by this lane)

- None: SIGN_1 and SIGN_2 are `(...)` notes.

### Least certain (facades)

- S-face window columns +-0.3 m (one triangulated pano); third-storey sill / head +-0.2 m.
- Bay window height, the addition window (+-0.15 m), the oval sign's size and drop.
- Stair riser count (11 assumed from the photo, 0.148 each) and the yard level 6.30 (+-0.15).
- The ell's back door and upstairs window are assumed.

### Lidar check after the facades (`node scripts/hero.mjs verify craig_213`)

roof_residual_median_abs 0.027, p95 0.103, bias -0.027, cells_model_only_beyond_1m 0, iou_osm 0.861,
iou_lidar_tolerant 0.5636 (was 0.559: still only the neighbour / clutter cells of the massing audit; export needs
`--accept-iou`), model_max_z 17.44 (chimney cap; DSM 17.41). Stats ok: 2,894 tris, 12 materials, SHADOW 224 / 3000,
COLLIDER 1,718 / 16000, signs SIGN_1, SIGN_2. Check renders (EEVEE, not for the user): `renders/f_front.png`,
`f_corner.png`, `f_winthrop.png`, `f_rear.png`, `f_air_sw.png`, `f_air_se.png` (rendered with absolute `--out` paths,
nothing written outside the repo).
