# 205 S. Craig St. (`craig_205`, OSM way/172944549): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model, and I changed nothing in it. The .blend was never saved. All checks
ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). The Chrome session held a
`render-lock.mjs` slot (`craig_205`), released after use.

Model: `CRAIG_205` in `blender/craig_205.blend`. 40 mesh objects, 3,888 tris, 14 materials, built by `src/massing.py` +
`src/facades.py`. The .blend was last saved 2026-12-10 02:55, so the review renders in `renders/review/` (02:58-02:59) show the
current model. The exception is `air_roof_w.png`, which is blank because its camera was inside a mesh.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (`hero/verify.json`, `hero/stats.json`).
- A world-space audit of every object in grid G (bounds, tris, materials, `cm_collide`, zero-area faces, manifoldness, signed
  volume), plus a scan of all glass faces and storefront mullions.
- `src/grid.py` (raw lidar) over the gap to 203. `src/_audit.json` for the owners of the lidar-only cells.
- Review renders `renders/review/` (top, obl_000..315, st_head_on / st_nw / st_sw / st_gap_n, cu_entry, cu_ramp_n,
  air_rear_se, air_roof_n / _s).
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `B6uiM…` (in front of 200 S Craig): heading 85 / pitch 10 / fov 70 and heading 88 / pitch 30 / fov 60.
  - Street View Sep 2026, pano `5UmyR…` (201 S Craig): heading 125 / fov 75 and heading 118 / pitch 28 / fov 30.
  - Google 3D: top-down, an oblique from the W (heading 85, two distances) and an oblique from the N (heading 180).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.043 m, p95 0.121, bias -0.002, `cells_model_only_beyond_1m` 0, model max 18.60 on the highest raw ridge returns. The IoU gate is missed (`iou_lidar_tolerant` 0.4244), but `_audit.json` puts all 274 lidar-only cells outside 205's outline: 207 / Crêpes 115, 203 89, and 70 for the rear tree, poles and wires. **The `--accept-iou` waiver is justified.** Only 10 cells are compared (the flat addition roof and the ridge); the massing pass's raw-point check (1,458 returns, median 0.109, p95 0.625) covers the slopes. |
| Massing | 4 | The addition box with its 0.65 m entrance notch, the hip roof, the front gable on the N half and the two offset cross gables all match the lidar planes, the Google top-down and both obliques. One problem: the N cross gable stops at v 152.85 with a closed gable face, but the lidar ridge continues unbroken across the gap into 203's roof (defect 3). |
| W face (street) | 4 | Very faithful in most respects: red vertical-board upper storey, the buff N pier at ground floor only, the full-height buff S pier, the 0.65 m entrance recess (sidelight / red panel / door), the dark canopy with the CMU sign, the dark cornice, the railing with 9 diamonds in the right colour order (blue, red, red, orange, orange, green, green, blue, blue), the ramp and handrail. Wrong: the storefront is **3** columns × 4 rows, not 4 × 4 (defect 1). The upper ribbon window is ~0.4 m short at its S end (defect 4). |
| N face | 4 | Addition N side matches Street View `5UmyR…`: buff brick, one dark upper window near the street corner, two glass-block lights low, the cladding wrapping round the corner, the railing and diamonds continuing. The house N wall (three bays on two floors) is ASSUMED. It is only glimpsed in a 1 m gap, and the real wall there is dark red brick, as modelled. |
| E / S faces | 3 | Not verifiable. E is behind the rear tree and S is a 0.7 m slot behind 207. The assumed E bays, door and stoop are plausible and unobtrusive. Leaving S as plain brick is correct. |
| Roofs | 3 | The geometry is right. Every gable face is **MAT_Slate** (dark grey), but Street View `5UmyR…` (heading 118, pitch 28) and the Google 3D W oblique show the front gable face as **white / light painted siding** (defect 2). A stainless flue with an elbow cap near the NW of the house roof is missing (defect 8). |
| Ground contact | 4 | Massing goes to Z_BASE 5.90, below the DEM everywhere. The door and landing are at 6.62. The ramp starts at 6.42 at the N end, where the DEM is 6.39. The landing's SW edge stands ~0.40 m above the DEM (6.19-6.29 at v 145.6-146.5), which fits a sidewalk that falls to the S. The real edge is hidden by a parked car, so it is unverified (defect 10). Rear stoop 7.37 / 7.16 / 6.94 against DEM ~6.66. Nothing floats in any render. |
| Model quality | 4 | 3,888 tris (≤ 60k), SHADOW 196 / 3,000, COLLIDER 2,878 / 16,000, glass naming ok (`MAT_Glass` only), 0 zero-area faces, all 15 massing objects closed with positive volume, `cm_collide = 0` on all detail. Two small items: a hidden coplanar overlap at the addition's S coping (defect 9), and a duplicate `MAT_Slate` slot on `M_FrontGable_Roof` (harmless). |
| Signs | 4 | `SIGN_1` "Carnegie Mellon University" (2.93 m on the canopy fascia, matching the real ~3 m lettering band) and `SIGN_2` "205" are correct wording, plain ≤ 10-tri panels. `SIGN_2` sits ~0.9 m too low (defect 5). The real canopy lettering is a white serif, which needs a `data/signs.json` entry at integrate (defect 11). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.043, `roof_residual_p95_abs` 0.121, `roof_bias_median` -0.002
- `iou_lidar_tolerant` 0.4244, `iou_lidar` 0.313, `iou_osm` 0.8679
- `cells_lidar_only_beyond_1m` 274, `cells_model_only_beyond_1m` 0, cells_compared 10
- `gate_missed` / `targets_missed`: iou only

Worst cells:
- (-268, 127) / (-266, 127) / (-265, 127) / (-267, 127): 18.39-18.59 model vs 18.47-18.52 DSM. This is the main ridge, within ±0.12 m.
- (-276, 127) / (-276, 128): 14.13 model vs 14.18-14.20 DSM. This is the addition roof, within 0.07 m (the railing smears into the DSM).

Waiver reason for the manifest (as in NOTES): every lidar-only cell is 207 S. Craig / Crêpes Parisiennes (way/173057615),
203 S. Craig (way/172658859), the big rear tree, or the S. Craig utility poles, wires and lamp. None is inside 205's outline.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The storefront is 3 columns × 4 rows. The model has 4 × 4.**
- **Where:**
  - `F_W_Add_skin` glass: u -266.18, v 148.60..152.60, z 6.95..10.00.
  - Mullions in `F_W_Add_detail`: verticals at v 149.6, 150.6 and 151.6, plus jambs at 148.6 and 152.56. Each light is 1.0 m wide.
  - World: storefront centre ≈ (-278.2, 125.4).
  - Visible in `st_head_on.png` and `cu_entry.png`.
- **Evidence:** Street View `B6uiM…` heading 85 (head-on, the facade parallel to the image plane) and `5UmyR…` heading 125
  both show 3 lights per row, about 1.33 m each, in light silver frames. There are 4 rows, and the frame extent
  s 0.52..4.54 matches the model.
- **Fix:** in `src/facades.py` (storefront grid), set the column count to 3. Put the verticals at v ≈ 149.93 and 151.27
  (jambs 148.60 / 152.60). Keep the 4 rows, the sill at 6.95 and the head at 10.00. This removes ~1 mullion column (fewer tris).

**2. The gable faces are dark `MAT_Slate`. The real front gable face is white / light painted siding.**
- **Where:**
  - `F_W_Gable_skin`: u -261.09..-261.12, v 148.14..152.65, z 14.92..17.21, materials MAT_Glass + MAT_Slate.
  - `M_FrontGable_Wall`: u -261.00..-260.12, v 148.39..152.35, z 14.02..14.62, MAT_BrickRed. This is the strip under the gable,
    above the addition roof.
  - The two cross gables, `F_N_XGable_skin` (v 152.86) and `F_S_XGable_skin` (v 145.71), use the same MAT_Slate.
  - World: front gable apex (-273.03, 127.41, 17.41).
- **Evidence:**
  - Street View `5UmyR…` heading 118, pitch 28, fov 30: behind the addition's N railing, the front gable's face is white /
    off-white under dark grey shingle slopes.
  - The Google 3D W oblique shows a light gable triangle with a white-trimmed window over a light strip, against the
    blue-grey slopes.
  - In the model (`obl_045.png`, `obl_135.png`) the gable reads as the same dark grey as the roof.
- **Fix:**
  - Give the gable-triangle polygons of `F_W_Gable_skin` a light siding material, e.g. a new shared `MAT_SidingWhite`
    (≈ #e8e6df) or the existing `MAT_TrimWhite`. Extend the skin down over the `M_FrontGable_Wall` strip, or re-material
    that strip, so the white runs down to the addition roof.
  - Do the same for both cross-gable faces (soft evidence: they are only seen from the air, but house-form gables on this
    row are sided, not shingled).
  - Keep the white rake boards and the window trim.

**3. The N cross gable ends in a gable face mid-gap, but the real ridge runs on into 203's roof.**
- **Where:**
  - `M_CrossGable_N`: u -255.57..-249.93, v 149.50..152.85, ridge z 17.70.
  - `F_N_XGable_skin` (gable face and glass at u -253.08..-252.43, z 15.30..16.40, v 152.86) and `F_N_XGable_detail`
    (white rake boards, v 152.86..152.95).
  - World: gable face centre ≈ (-265.0, 130.4).
- **Evidence:**
  - `python src/grid.py max 0.5 -257 -249 151.5 157 14 19`: the ridge returns (17.4-17.8) run without a break through
    rows v 152.5, 153.0, 153.5, 154.0, 154.5 and 155.0 at u -254..-252.5. The eaves either side read 14.8-15.0.
  - Google 3D from the N shows 205's slate cross-gable ridge running into 203's brown roof.
  - So there is no real gable face (and no window) at v 152.85.
  - `blender/reference/craig_203/` does not exist yet, so the far half has no owner. Until it does, the sim shows a ~1.3 m
    open slot between this gable face and 203's procedural box, visible from any raised view.
- **Fix (pick one, coordinate with the craig_203 lane / integrate):**
  - (a) Extend `M_CrossGable_N` and its roof planes to 203's OSM edge (v 154.15). The ridge stays at 17.70 and the slopes stay
    at ~45°. Drop the glass and rake trim at v 152.86 and close the end with a plain slate-coloured face. craig_203 then
    butts its roof onto that face.
  - (b) Keep the mid-gap split, but remove the glass rectangle and the white rake trim from `F_N_XGable_skin` /
    `F_N_XGable_detail`. That leaves a plain end face that will sit back-to-back with 203's. Record in NOTES that craig_203
    must start its half at exactly v 152.85 with no gable face of its own, so the two do not z-fight.
  - Either way, the fake attic window at v 152.86 should go.

### LOW

**4. The upper ribbon window is ~0.4 m short at its S end.**
- **Where:** `F_W_Add_skin` glass, u -266.18, v 147.47..152.33 (s 0.82..5.68), z 11.90..13.15, with frames in
  `F_W_Add_detail`.
- **Evidence:** in `B6uiM…` heading 85 (fov 70, facade parallel to the image plane, 62 px/m), the frame runs from s 0.80 to
  s 6.07, which leaves ~0.55 m of red cladding before the S pier (s 6.63). The model leaves 1.07 m. The vertical extent
  (outer frame ≈ 11.8..13.1) and the transom matches.
- **Fix:** extend the window to v 147.08 (s 6.07), with 4 equal lights of ~1.32 m. Keep the transom at 12.40.

**5. `SIGN_2` "205" sits ~0.9 m too low.**
- **Where:** `SIGN_2`, u -265.55, v 147.45..147.80, z 8.22..8.44, on the red panel between the door and the sidelight.
- **Evidence:** in `B6uiM…` heading 85 (zoomed), the numerals are near the top of the red panel, just under the canopy,
  at about z 9.2.
- **Fix:** move `SIGN_2` to z ≈ 9.10..9.32 (same v and u).

**6. The front-gable attic window is probably a paired (2-light) window, not a single 0.70 m sash.**
- **Where:** `F_W_Gable_skin` glass, u -261.09, v 150.18..150.88, z 15.15..16.35, with trim in `F_W_Gable_detail`.
- **Evidence (soft):** in the Google 3D W oblique, the white-trimmed opening at the base of the gable triangle is about 1.5 m
  wide with a central divider.
- **Fix:** 2 lights, v ≈ 149.80..151.26, centred on the ridge v 150.53. Same sill and head, a 0.08 m white centre mullion.

**7. The S cross-gable attic window can never be seen.**
- **Where:** `F_S_XGable_skin` glass, u -252.47..-251.82, v 145.71, z 15.30..16.40.
- **Evidence:** it sits entirely below 207's parapet (16.4-16.6), 0.45 m away from it.
- **Fix:** optional. Drop it, or leave it (4 tris, harmless). If defect 2 is done, the white face above 16.4 is the only
  part anyone sees.

**8. A metal flue near the NW of the house roof is missing.**
- **Where:** in Street View `5UmyR…` heading 118 / pitch 28, a stainless pipe (~0.2 m dia) with an elbow cap rises
  ~1 m above the N slope near the W end. It is just behind the addition's N railing, around u ≈ -259.5, v ≈ 151.8-152.2
  (position estimated).
- **Note:** the modelled vent mast `F_Roof_detail` (u -255.5, v 151.0, to z 18.33, MAT_TrimDark) comes from a single lidar
  return. It may be this flue's top or an antenna.
- **Fix:** add a small cylinder (8 sides, MAT_MullionSilver, `cm_collide = 0`) with a 90° cap at about (u -259.5, v 152.0),
  from the roof plane to ~1.0 m above it. Keep or drop the existing mast as you judge.

**9. Hidden coplanar overlap on the addition's S face.**
- **Where:** `M_Addition` S face (v 145.55, MAT_BuffBrick, z to 14.16) and `M_Addition_CopingS` S face (v 145.55,
  MAT_TrimDark, z 13.72..14.32) overlap over z 13.72..14.16.
- **Note:** it sits in the 0.3 m slot to 207's wall (v 145.23-145.27), so it is never seen. The N side has the same overlap,
  but `F_N_Add_skin` covers it.
- **Fix:** optional. Cut `M_Addition` (and `_FrontS`) to z 13.72 under the coping, or inset the coping's S face by 0.01 m.

**10. Entrance landing edge: verify it in the collision walk.**
- **Where:** the landing top (`F_Entry`, MAT_Concrete) at z 6.62 over u -267.55..-266.25, v 145.62..148.70. The DEM at its SW
  edge is 6.19-6.29, so there is a ~0.35-0.43 m face to the sidewalk.
- **Note:** this fits a sidewalk falling to the S, with the ramp keeping the landing level. The real S edge is hidden by a
  parked car in every pano.
- **Fix:** none needed for fidelity. At the integrate collision walk, check that the player does not snag on this face, and
  that the ramp (6.42 → 6.62 from the N) is the walkable way in.

**11. Sign style (integrate, shared file).**
- The real canopy lettering is a white serif.
- **Fix:** at integrate, add a `craig_205` / `SIGN_1` entry in `data/signs.json` with `"font": "serif"` and
  `"colour": "#f2f2f2"`, as NOTES already suggests. Lanes must not edit that file.

## Not defects (checked)

- From the street directly across (pano `B6uiM…`, camera ~7-8 m from the facade), nothing of the house shows above the
  railing. That is consistent with the model: the front-gable apex at 17.41 is hidden from closer than ~12 m.
  `st_head_on.png` shows the apex only because its camera is further back.
- Storefront frame extent (s 0.52..4.54), recess position, canopy width and S pier width (~0.9 m) all agree with the
  head-on pano within ~0.1 m.
- 207 (Crêpes) is not touched or hidden, and the S wall stays plain in the slot behind it.

## Fixes after review (export pass, 2026-12-11)

All changes are scripted in `src/massing.py` and `src/facades.py` (re-run headless: `facades.py` re-execs `massing.py`,
then rebuilds every facade collection, re-applies box UVs at 1 unit = 1 m to all 39 meshes, verifies and saves). Backups from
before this pass: `src/_pre_export.blend.bak`, `src/facades_preexport.py.bak`, `src/massing_preexport.py.bak`. Check renders
(EEVEE, under the render lock): `renders/export/head_on.png`, `nw_high.png`, `n_seam.png`.

| # | Defect | Action |
|---|---|---|
| 1 (med) | storefront 4 x 4 | **Fixed.** 3 columns x 4 rows; verticals at v 151.27 / 149.93, jambs 152.60 / 148.60, sill 6.95, head 10.00. |
| 2 (med) | gable faces slate | **Fixed.** New shared `MAT_SidingWhite` (0.80, 0.80, 0.77; same value as devonshire_1004 / 1016). The front gable skin is now siding from the soffit (14.62) to the rakes. `M_FrontGable_Wall` (the strip down to the addition roof) is siding. The S cross gable face is siding. White rakes, the frieze board and window trim are kept. The N cross-gable face is **not** siding: see 3. |
| 3 (med) | fake N cross-gable face + window | **Fixed (option b).** The split stays at v 152.85. The attic window and both rakes are gone, and the face is a plain slate seam flush with the cap (w 0.01), because there is no real gable face here. craig_203 must start its half of this cross gable at v 152.85 (ridge u -252.75, z 17.70, ~45 deg sides) with no gable face of its own. Noted in NOTES.md. |
| 4 (low) | ribbon window short | **Fixed.** s 0.82..6.07 (v 152.33..147.08), still 4 equal lights (~1.31 m), transom 12.40. |
| 5 (low) | SIGN_2 too low | **Fixed.** z 9.10..9.32, same u / v (top of the red panel under the canopy). |
| 6 (low) | front attic window single | **Fixed.** Paired 2-light window, v 151.26..149.80 (1.46 m, centred on ridge v 150.53), white centre mullion. Sill 15.10, head 16.12: the review's 16.35 head would push the casing (to +0.11) into the rake boards at the pair's outer edges, where the roof line is only ~16.46. |
| 7 (low) | hidden S attic window | **Fixed.** Removed. |
| 8 (low) | missing flue | **Fixed.** 8-sided `MAT_MullionSilver` tube r 0.10 at u -259.50, v 152.00, from the N slope (15.71) to 16.71, with a 90-degree horizontal elbow cap 0.28 m to the W. Detail (`cm_collide = 0`). The one-return dark vent mast at u -255.5 / v 151 is kept. |
| 9 (low) | coplanar coping overlap | **Fixed.** `M_Addition_CopingS` S face moved 0.01 m proud (v 145.54). |
| 10 (low) | landing edge vs DEM | No model change, as the review says. **Integrate:** in the collision walk, check that the player does not snag on the landing's SW edge (6.62 vs DEM 6.19-6.29) and that the ramp from the N end works as the way in. |
| 11 (low) | canopy lettering serif | Not done in the lane (shared file). **Integrate:** add `craig_205` / `SIGN_1` to `data/signs.json` with `"font": "serif"`, `"colour": "#f2f2f2"`. |

After the fixes:
- `hero.mjs verify` (with `--accept-iou`): roof_residual_median_abs 0.043, p95 0.121, bias -0.002, cells_model_only_beyond_1m 0,
  iou_lidar_tolerant 0.4244 (274 lidar-only cells, all 207 / 203 / rear tree, poles and wires; unchanged), iou_osm 0.8679.
- `hero.mjs stats`: ok. 3,814 tris (was 3,888), 15 materials, glass `MAT_Glass` only, SHADOW 196 / 3,000, COLLIDER 2,854 / 16,000
  (no collapse decimation).
- Pack (`--glass-id`): ok. 146.9 kB, 8 meshes, 15 primitives, 3,794 tris; 38 punched glazing triangles.
