# 407 S. Craig St. (`craig_407`, OSM way/44157443): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from read-only scripts (Blender `-b`, no `save_mainfile`): `renders/review/audit.py` (adapted from the
beeler_5126 review), `renders/review/multi.py` (cameras), and a small face probe in the session scratchpad. The renders
and the Chrome session each held a `render-lock.mjs` slot (`craig_407`), released afterwards.
Model: `CRAIG_407` in `blender/craig_407.blend` (23 mesh objects, 1,689 tris, 8 materials), built by `src/massing.py` +
`src/facades.py`. CMU building (map code 4SC).

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run by me into `renders/review/verify.json` and `renders/review/stats.json`.
  The numbers match NOTES exactly.
- `renders/review/audit.txt`: world-space bounds, materials, `cm_collide`, `text`, zero-area faces (none), massing closure
  and signed volume (all 11 massing objects closed, all positive), buried glass (none), a coplanar scan, and a
  classification of every lidar-only cell.
- A 1 m grid of lidar returns above the fitted roof plane over the whole roof (u 0..40, v -1..15), to check the units,
  the array and the skylights.
- WORKBENCH renders in `renders/review/`: `top`, `obl_000`…`obl_315` (heading = view direction), eye-level `st_front`,
  `st_front_n`, `st_front_s`, `st_door`, `st_ribbon`, `st_rear`, `st_rear_ne`, `st_passage`, aerials `air_ne`, `air_sw`,
  close-ups `cu_canopy`, `cu_roof_sw`.
- Google imagery, viewed only and never saved:
  - Google 3D top-down at two zooms, and obliques from the W (over S Craig St), the E (over the Filmore St / Flossie Way
    car park) and the NE.
  - Street View Sep 2026 at 411 S Craig (pano `7nfrLS…`, heading 85), at 404 S Craig (`Z8_ZFH…`, heading 80, frontal to
    the entrance bay) and at 400 S Craig (`lK_a2…`, heading 150, from the north).
  - Street View Nov 2024 on Filmore St at 4616 (`rVrjoA…`, headings 205 and 270): the rear is hidden by the hedge, as
    NOTES says.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.059 m, p95 0.448, bias −0.047, `cells_model_only_beyond_1m` 0. Footprint u 1.00..39.65, v −1.25..14.45 sits on the lidar walls. The IoU gate is missed (0.6255); every one of the 431 lidar-only cells is outside the model ring (my classification: 411 S Craig 135, 317-319 117, way/173059419 42, multi-return trees 82, street-tree crown and a block N of the passage 43 "solid", 8 low, 4 DSM-only). `dsm_max_in_footprint` 20.47 is 317-319's gable inside the OSM ring (the ring is 1.2 m north of the real wall). Two small roof items are missing or short (defect 3). |
| Massing | 4 | Google 3D agrees: a flat-roofed 2-storey box between 411 and 317-319, the south-facing PV array across the middle, the NW and SW units, the two-tier SE HVAC with its fan box and the NE vent. The lidar grid confirms every unit top within ~0.15 m and the array plane (h +1.5 at v 1 to +4.8 at v 7 above the roof). Seen from the NE, the array's north side reads as a closed, shaded face, so the white skirt is plausible. |
| West front (S Craig St) | 5 | Matches both Sep 2026 panos: the north entrance bay (white pier, glazed double door with "407" on the transom, the dark box over the door about 1.5 m tall), the dark plaque with a red tab, 4 upper windows plus the tall one over the entrance, the ribbon with its slanted north jamb and blinds in the south lights, the red serif "Carnegie Mellon" on the red rail and stand-offs, and the white pier at the south end against Grapow. Only the panel joints are missing (defect 5). |
| East rear | 2 | Brick and the light coping are right. The upper row of 5 equal windows does not match Google 3D from the east, which shows one window near the S end, a wide dark opening in the middle and a light square panel at the N end (defect 1). The garage door, service door and the two ground windows remain unverified estimates; I could not see the ground floor either. |
| North (passage) | 3 | Brick on u 24.5..39.65 is right (Google 3D from the NE). The three upper windows are estimates: no openings are legible in the 3D mesh (defect 6). The west part is hidden by 317-319, whose gables stand up to 7 m above our roof (lidar), so leaving it as massing paint is fine. |
| Roofs | 3 | Coping, membrane, units and array are right. Wrong: the 8 spaced "skylights" (and 2 west ones) are really a dense ring of small dark squares round the array, and they use glass (defect 2); the module grid is 3 × 20 where the imagery shows 4 × ~27 (defect 4); a ~0.7 m item north of the SE fan box is missing (defect 3). |
| Ground contact | 5 | Skins start at Z 4.76, below every DEM cell. Front door sill 5.48 against DEM 5.45. Rear garage door 6.18 against 6.09–6.14, service door 6.22 against 6.15: a few cm of brick lip, acceptable (defect 8). No buried glass. |
| Model quality | 4 | 1,689 tris (≤ 60k), SHADOW 156 / 3000, COLLIDER 1,265 / 16,000, 8 materials with shared names, glass naming ok, no degenerate faces, massing closed with outward normals. Two same-material coplanar overlaps (defect 7). The coplanar hits at the canopy soffit and the E ground sills are false positives (edge-adjacent, or 5 mm apart). |
| Signs | 5 | `SIGN_1` "Carnegie Mellon", `SIGN_2` "407 S. Craig St.", `SIGN_3` "407": all confirmed in the 404 S Craig pano, at the right places. Each is a ≤ 10-tri panel with `text`, `cm_collide = 0`. |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.059, `roof_residual_p95_abs` 0.448, `roof_bias_median` −0.047, `iou_lidar_tolerant` 0.6255,
`iou_lidar` 0.5369, `iou_osm` 0.8009, `cells_lidar_only_beyond_1m` 431, `cells_model_only_beyond_1m` 0,
`gate_missed` [iou], `targets_missed` [iou]. Worst cells (world x, y, model z, lidar z), in grid G:
- (−265, −1/0/1/4), 13.43–13.48 / 13.82–14.17: u ≈ 1.7, v 6.5–12 on the front parapet. The S Craig street tree's crown
  hangs over it (seen in the 404 pano). Accepted.
- (−232, 1) 13.54 / 14.21 and (−231, 1) 13.55 / 14.15: u 34.7–35.7, v 6.7. An unmodelled ~0.7 m item (defect 3).
- (−232, 6) 13.51 / 14.14: u 35.1, v 11.7, the north end of `M_Vent_4`, which is 0.9 m short (defect 3).
- (−231, −3) 15.25 / 15.82: the edge of `M_RTU_3_s`. Accepted.
- (−250..−254, −1) 17.5–17.7 / 17.9–18.0: the array's high edge; DSM smear over the module frames. Accepted.
- (−253, 3) 13.47 / 13.93: u 14.0, v 10.6, by the skylight row. Accepted.

**The waiver is justified.** No cell is model-only, and every lidar-only cell is a neighbour, a street tree or the
passage. The reason in NOTES ("lidar-only cells are the attached neighbours 411 S Craig (S) and 317-319 S Craig (N),
way/173059419 across the N passage, and the S Craig St street trees; masked IoU 0.998, model-only cells 0") can go into
the manifest as written.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The rear upper-floor window rhythm is wrong: 5 equal 1.2 m windows where Google 3D shows one window, a wide opening and a light panel.**
- **Where:**
  - `F_E_skin` / `F_E_detail`, facades.py EAST: `for v in (0.4, 3.4, 6.4, 9.4, 12.4): window(E, …, *E_UP …)`, Z 10.70..12.30.
  - The face is u 39.65 (+0.12 skin), world (−226.4, −6.5)..(−227.8, 9.1). See `renders/review/st_rear.png`.
- **Evidence:** the Google 3D oblique from the east (over the 4616 Filmore car park). The rear face spans about 375 px for
  15.7 m (about 24 px/m), so positions are good to about ±0.5 m:
  - one dark window near the S end, about v 1.4..2.9;
  - a wide dark opening (or a tight group of windows) across about v 5.0..9.2;
  - a light grey/white square at about v 11.7..13.1, on the same row (a vent panel, a filled opening or a unit);
  - plain brick between them. The ground floor is too smeared to read; bins/equipment stand in the yard near mid-width.
- **Fix:**
  - Replace the 5-window loop with: one window at v 1.4..2.9; a band of 3 windows (or one wide window with 2 mullions) at
    v 5.0..9.2; and a flush `MAT_WhiteMetal` panel at v 11.7..13.1. Keep Z 10.70..12.30 and the painted sills.
  - Keep the ground-floor openings, but add a line in NOTES that they are still estimates (the garage door is not
    visible in any imagery). Do not add more ground detail without evidence.

### LOW

**2. The roof "skylights" are really a dense ring of small dark squares round the array. As `MAT_GlassDark` they will light up at night.**
- **Where:** `F_Roofs`, facades.py `SKY = [(u, 9.3) for u in (11.0 … 28.5)] + [(1.9, 5.2), (1.9, 7.0)]`: 10 panels of
  about 1 × 1 m, `MAT_GlassDark` on `MAT_WhiteMetal` curbs. See `renders/review/top.png`.
- **Evidence:**
  - Google 3D top-down (two zooms): one row of about 25–30 dark squares of about 0.5 m at about 0.7 m pitch, about 1.5 m
    north of the array's high edge (v ≈ 9.3, so the row is in the right place). It runs the full array length,
    u ≈ 9.6..31, turns down the array's east end (u ≈ 32, v 1..9), and repeats about 1 m south of the low edge
    (v ≈ 0.5..1.0). The NE oblique shows the same ring.
  - They look like ballast blocks or pavers for the PV rack, not skylights. The lidar shows them flush (< 0.2 m).
  - The two "west skylights" at u 1.9..2.9 are not visible in the top-down (that strip looks like plain membrane).
- **Fix:**
  - Replace `SKY` with three strips of 0.5 × 0.5 m flat squares at 0.7 m pitch: N row v 9.05..9.55, u 9.6..31.2; S row
    v 0.55..1.05, same u; E column u 31.75..32.25, v 1.0..9.0. Make them about 0.05 m high, with no curbs.
  - Use a non-glass dark material (`MAT_MullionDark`, or a new `MAT_ConcreteDark` if the pack's material count allows),
    so night lighting does not treat them as glazing. Put them in a `_DETAIL` collection with `cm_collide = 0`.
  - Drop the two west skylights unless the reviewer of the fixes can point to them.
  - Triangles: about 100 quads (~200 tris), well within budget. A single quad per square is enough.

**3. A ~0.7 m roof item north of the SE fan box is missing, and `M_Vent_4` stops 0.9 m short.**
- **Where:** roof at u 34.0..36.2, v 4.75..7.0, world about (−231.8..−229.6, −2.8..−0.6). `M_Vent_4` is u 34.5..35.45,
  v 8.55..11.1.
- **Evidence:**
  - The lidar grid shows returns of +0.6..+0.8 m above the roof in cells u 34–36, v 5–7 (the model has bare roof there).
    The verify worst cells (−232, 1) +0.67 and (−231, 1) +0.60 are in this area.
  - Returns of +1.1..+1.4 m run from v 8 to v 12 at u 34–35, and the worst cell (−232, 6) +0.63 is the vent's missing
    north end.
  - In the Google 3D top-down, piping or a low box leads north from the fan box here.
- **Fix:** in massing.py add `M_Curb_5` (u 34.0..36.2, v 4.75..7.0, top Z ≈ 14.25, `MAT_WhiteMetal`), and set `M_Vent_4`
  v1 to 12.0. Re-run facades.py and verify (the worst-cell list should lose those 3 cells; IoU unchanged).

**4. The PV module grid is 3 rows × 20 columns. The imagery shows 4 rows × about 27 columns.**
- **Where:** `F_Solar_detail` module frames (facades.py, the panel-face frame loop; 3 rows along the slope, 20 columns).
- **Evidence:** Google 3D top-down: 4 bands along the slope (about 1.6 m each over the 6.45 m slope) and narrow portrait
  columns of about 0.8 m over the 21.65 m length.
- **Fix:** 4 rows, 27 columns. Each frame line is a single thin bar, so the triangle cost is about the same.

**5. The white cladding has no panel joints.**
- **Where:** `F_W_skin`, the whole S Craig St face (u 0.88).
- **Evidence:** both Sep 2026 panos (411 and 404 S Craig) show a clear grid of large panels: vertical joints about 1.2–1.5 m
  apart over the full height, and horizontal joints at the floor line between the ribbon head and the upper sills (about
  Z 9.6) and just under the coping. At street level this grid is what makes the face read as cladding and not stucco.
  NOTES dropped it as "too faint". It is faint in the frontal pano, but plain in the 411 oblique.
- **Fix (optional):** thin 0.02 m `MAT_MullionDark`-coloured strips (or slightly darker paint) set 0.005 m proud, in
  `CRAIG_407_TRIM_DETAIL` with `cm_collide = 0`. Skip the openings. About 30 strips (~60–180 tris).

**6. The north (passage) windows are unverified.**
- **Where:** `F_N_skin` / `F_N_detail`, windows at u 28 / 33 / 37.4, Z 10.70..12.30.
- **Evidence:** Google 3D from the NE shows dark brick and the parapet, but no legible openings. Street View cannot reach
  the passage.
- **Fix:** keep them, but mark them in NOTES as an estimate (they are). If an export reviewer prefers, drop them: a blank
  brick party-style wall is the safer guess for a 1.85 m passage.

**7. Same-material coplanar overlaps in the massing.**
- **Where:**
  - `M_SolarArray` and `M_SolarSkirt` west end faces at u 9.55, 3.19 × 0.06 m (centre v 5.67, Z 17.0).
  - `M_RTU_3` and `M_RTU_3_hi` east faces at u 37.5, 1.91 × 1.35 m (centre v 1.33, Z 14.4).
- **Evidence:** `renders/review/audit.txt` (COPLANAR). Both pairs are `MAT_WhiteMetal`, so the flicker is between
  identical colours. That is invisible now, but it is still fragile if either object gets louvres or a different finish.
- **Fix:** inset `M_RTU_3_hi` u1 to 37.48, and start `M_SolarSkirt` at u 9.57 / end at 31.18.

**8. The rear ground doors sit a few cm above the yard, and the garage door is unconfirmed.**
- **Where:** facades.py EAST, `Z_YARD = 6.22`. Garage door v 2.2..5.2 bottom 6.18 (DEM 6.09–6.14); service door v 7.6..8.6
  sill 6.22 (DEM 6.15).
- **Fix:** take each sill from the DEM 0.75 m out (garage 6.11, service door 6.16). The brick below the openings
  already prevents a see-through gap, so this is cosmetic.

## Notes for the export pass and the integrator

- Fix defect 1, then 2 and 3, then re-run `hero.mjs verify` (expect `iou_lidar_tolerant` ≈ 0.63, model-only 0, roof median
  about 0.05), and `export` / `pack` with `--accept-iou` and the NOTES reason.
- For the 317-319 lane: the lidar has a flat solid block, about 7.5 m tall with its top at Z 13.5–13.8, at u 23.5..24.8,
  v 15.8..19.7 (world about (−243.6, 8.5..12.5)). It is just north of our wall, at the west end of the N passage, and is
  outside both OSM rings. It is probably 317-319's rear ell or a connector; it is not part of 407.
- NOTES' integration items stand: the 411 height override (real roof Z ≈ 13.0) and the 317-319 1 m gap (moot if
  that hero is integrated). The `data/signs.json` suggestions match the panos (red serif wordmark; white on dark plaque).
- The canopy box uses `MAT_MullionDark` (metallic 0.5). It renders grey under the Workbench studio light, but the real
  box is matte black. Acceptable, since the material is shared.

## Fixes after review

All in the re-runnable scripts (src/massing.py, then src/facades.py, which re-execs massing). Checked with renders in
renders/fix/ (top, st_rear, st_front, air_ne; under the craig_407 render lock).

| Defect | Severity | Fix |
|---|---|---|
| Rear upper windows | medium | Fixed. The 5 equal windows are replaced by one window at v 1.4..2.9, three windows across v 5.0..9.2 (5.0-6.3 / 6.45-7.75 / 7.9-9.2, 0.15 m brick piers), and a flush `MAT_WhiteMetal` panel at v 11.7..13.1, all at Z 10.70..12.30 with painted sills. NOTES says the ground-floor openings are still estimates |
| Roof "skylights" | low | Fixed. `F_Roof_pavers` in `CRAIG_407_ROOF_DETAIL` (cm_collide 0): 73 dark 0.5 m squares at 0.7 m pitch, 0.05 m high, no curbs, `MAT_MullionDark` (not glass). N row v 9.05..9.55 and S row v 0.55..1.05 over u 9.6..31.2; the E column is at u 31.45..31.95 (not 31.75..32.25, which would cut into `M_RTU_3` at u 32.1), v 1..9. The 2 west skylights are dropped |
| Missing roof item, short vent | low | Fixed. `M_Curb_5` u 34.0..36.2, v 4.77..7.0 (0.02 m off `M_RTU_3_s` to avoid a shared face), top Z 14.25; `M_Vent_4` v1 = 12.0. Roof p95 0.448 -> 0.386 m |
| PV module grid | low | Fixed. 4 rows (3 seams, ~1.6 m along the slope) x 27 portrait columns |
| Front cladding joints | low | Fixed. `F_W_joints` in TRIM_DETAIL (cm_collide 0): 11 vertical joints ~1.31 m apart, cut round the door, canopy and windows, plus horizontal joints at Z 9.60 and 13.40; 0.02 m strips 0.005 m proud. They reuse `MAT_RoofMembraneLight` (a slightly darker grey) to stay at 8 materials / 8 draws |
| North passage windows | low | Kept and marked as estimates in NOTES |
| Coplanar overlaps | low | Fixed. `M_RTU_3_hi` u1 = 37.48; `M_SolarSkirt` u 9.57..31.18 |
| Rear door sills | low | Fixed. Garage sill 6.11, service door sill 6.16 (DEM 0.75 m out) |

`hero.mjs verify craig_407 --accept-iou "<NOTES reason>"`: ok. `iou_lidar_tolerant` 0.6255 (waived), `iou_lidar`
0.5369, roof median 0.059 m, p95 0.386 m, model-only cells 0, lidar-only 431 (all neighbours / street trees). `hero.mjs
stats`: 2,479 tris, 8 materials, glass naming ok, SHADOW 168, COLLIDER 1,909 (no collapse). Packed glb: 105.4 kB,
8 primitives, 2,449 tris, `pack.json` ok.
