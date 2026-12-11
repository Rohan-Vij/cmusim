# 203 S. Craig St. (`craig_203`, OSM way/172658859): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it: the .blend was never saved. All checks
ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). Every render and the Chrome session
held a `render-lock.mjs` slot (`craig_203`), released after each use.

Model: `CRAIG_203` in `blender/craig_203.blend` (saved 01:29). 36 mesh objects, 2,394 tris, 8 materials, built by
`src/massing.py` + `src/facades.py`. The facade-pass renders in `renders/facades/` (01:27-01:29) partly predate the last save;
for example `roof_nw.png` still shows the yellow S1 cap sliver that the facade pass later re-materialled. The review renders
in `renders/review/` show the current model.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (`hero/verify.json`, `hero/stats.json`).
- A world-space audit of every object in grid G: bounds, tris, materials, `cm_collide`, zero-area faces, manifoldness, signed
  volume. Plus a face-normal orientation scan, and backface-culled Workbench renders (`renders/review/cull_*.png`), because
  the glTF runtime culls backfaces.
- `src/grid.py` (raw lidar) across the seam with craig_205. `src/_audit.json` for the owners of the lidar-only cells. The DEM
  from `ref.json` at the stoops and wall feet.
- Review renders in `renders/review/`: `top` (ortho), `obl_000`..`obl_315` (8 obliques, 32 m out, 22 m up), `st_head_on`,
  `st_sw`, `st_nw`, `cu_entry`, `cu_seam_s`, `cu_s_gables_air`, `cu_n_xgable`, `cu_rear`, plus `cull_*` versions.
- craig_205's NOTES.md and REVIEW.md, for the seam contract and the shared values.
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `B6uiM…` (in front of 200 S Craig), heading 55, pitch 12, fov 75.
  - Street View Sep 2026, pano `5UmyR…` (201 S Craig), heading 88, pitch 18, fov 50 (nearly head-on).
  - Google 3D was not checked. The Chrome tab group was closed from outside mid-session, and I did not reopen it.
    The massing pass also reports that 3D tiles did not load here. The roof is judged from lidar and Street View only.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.136 m (target ≤ 0.15), p95 0.291, bias -0.040, `cells_model_only_beyond_1m` 0. Model max 19.47 is the C2 cap; the DSM max is 19.32 and the raw C2 returns go to 19.48. The worst cells are the hip ridge, sampled at cell centres: model 18.35-18.54 vs DSM 18.64-18.68. `iou_lidar_tolerant` 0.4701 misses the gate. But `_audit.json` puts every lidar-only cell outside 203's outline (201 S. Craig, 205 S. Craig and the rear tree), so **the `--accept-iou` waiver is justified**. The street wall (u -260.70) and front gable face (-260.99) line up with craig_205's front gable face (u -261.0). |
| Massing | 4 | The hip roof, the N-side front gable (ridge v 158.85), the rear gable, the N cross gable and the S1/S2 pair all sit on the lidar planes. Raw lidar (`grid.py max 0.5`) shows the S1 ridge at 17.7-17.8 running unbroken from v 152.0 through 154.0. Problems: (1) a 0.10 m open slot at the seam with craig_205 (defect 1). (2) The S1/S2 valley is filled solid, so raw returns there are 0.6-1.1 m below the model (defect 6). |
| W face (street) | 4 | Very close to the head-on pano. Checks that agree: mustard painted brick, charcoal plinth, cornice band with paired brackets at the gable feet, wide single-pane ground window (SV ≈ 2.1 m with casing, centre ≈ v 158.35; model 1.90 m at 158.50), entrance at the S end (sidelight N, glass door S, transom, charcoal hood, camera box), three upper windows under charcoal hoods. The gable has mustard clapboard, charcoal rakes and eave returns, and one near-square attic window (SV ≈ 0.86 m wide; model 0.90). Wrong: the upper and ground windows lack their **dark casings** (defect 2). The door frame reads light / silver in both panos, but the model's is charcoal (defect 3). |
| N face | 3 | Plain red brick at the front, which matches SV in the gap to 201. The two window bays, the exterior C2 chimney breast and the downspout are ASSUMED, but plausible. The breast is a good reading of the lidar stack 0.5 m past the wall line. |
| E / S faces | 3 | Not verifiable. S is a 1.35 m slot behind 205, and the rear is not visible from any public pano. The assumed bays mirror craig_205's N / E walls, which keeps the twins consistent. The rear door, the 3-step stoop and the sided rear gable are plausible. |
| Roofs | 4 | Brown asphalt, as both panos show (the hip S of the gable reads mid-brown; the render is a touch redder, noted in NOTES). The ridge caps and the three chimneys with corbel bands and caps are good. The flat 1.45 m S eave strip at 14.85 follows the lidar. Issues: the seam slot (defect 1), coplanar and near-coplanar faces on the S1 / S2 ends (defects 4, 5), and the filled valley (defect 6). |
| Ground contact | 4 | Massing goes to Z_BASE 6.32, under the DEM everywhere (6.58-6.82). Front stoop: landing at FF 7.60, 4 treads with 0.186 m risers, base at 6.42. The DEM at the foot (u -262.8) is 6.58, while the script's grade sample is 6.67, so the bottom riser is ~0.28 m against the 1 m DEM (defect 7). Rear stoop 7.57 / 7.30 / 7.04 against DEM 6.77. Nothing floats or is buried in any render. |
| Model quality | 4 | 2,394 tris (≤ 60k). SHADOW 200 / 3,000, COLLIDER 1,353 / 16,000. Glass is `MAT_Glass` only, 0 zero-area faces, and all 14 massing objects are closed with positive volume. `cm_collide = 0` on all TRIM / SIGN detail, while the stoop steps collide. Backface-culled renders show no missing faces. Issues: 1 cm cap skins over yellow massing faces (z-fight at range with the standard 24-bit depth, near 0.1), and a coplanar fascia / cap at v 152.95 (defects 4, 5). |
| Signs | 4 | `SIGN_1` "203", 0.40 × 0.25 m, sits on the door glass at 9.15-9.40, 2-12 mm proud of the glass: correct wording and place (upper door, light vinyl numerals). The panel is a plain 10-tri open box in `MAT_Glass`; the runtime draws the text, and the pack keeps SIGN_ nodes out of glazing. Optional: the pano also shows a small "203" on the transom / sidelight head. |
| Twin consistency (205) | 3 | Shared values agree: MAT_BrickRed / TrimWhite / Concrete / Glass, floor levels (7.4-7.6 / 10.9 / 14.3-14.4), eave and fascia heights (14.62 / ~14.9), the G grid, S1's ridge (u -252.75, z 17.70) and the matching side-wall bays. The trim colour (205 white, 203 charcoal) and roof colour (slate vs brown) differ on purpose; SV supports both. **But the seam contract is broken:** craig_205's export pass fixed its N cross gable to end at v 152.85 "with no gable face", and asked 203 to start there. 203 starts at v 152.95 (defect 1). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.136, `roof_residual_p95_abs` 0.291, `roof_bias_median` -0.040
- `iou_lidar_tolerant` 0.4701, `iou_lidar` 0.3455, `iou_osm` 0.7669 (the stoop projects past the OSM outline)
- `cells_lidar_only_beyond_1m` 204, `cells_model_only_beyond_1m` 0, cells_compared 6
- `gate_missed` / `targets_missed`: iou only

Worst cells (world x, y: model vs DSM):
- (-266, 135) / (-267, 135) / (-268, 135) / (-269, 135): 18.35-18.64 vs 18.64-18.68. This is the main ridge cap; the DSM takes
  each 1 m cell's max and the model is sampled at the cell centre on a sloped hip. Fine.
- (-260, 135): 17.70 vs 17.57. This is the rear gable ridge at u ≈ -247.4, +0.13.
- (-271, 136): 17.68 vs 17.72. This is the front gable ridge.

Waiver reason for the manifest (as in NOTES): every lidar-only cell is 201 S. Craig (way/173057992, 111 inside + 3 just
outside), 205 S. Craig (way/172944549, 69 + 9), or the big tree behind 205 (13). None is inside 203's outline. Roof median
0.136 m, p95 0.291 m, 0 model-only cells.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. 0.10 m open slot through the shared S cross gable at the craig_205 seam.**
- **Where:**
  - `M_CrossGable_S1`: u -255.55..-249.95, v **152.95**..153.80, ridge z 17.70.
  - `F_S_XGable_skin`: v 152.94, MAT_RoofShingleBrown.
  - The S1 ridge cap in `F_Roofs` stops at v 152.95.
  - craig_205's `M_CrossGable_N` ends at v **152.85** with a plain slate seam face and no rakes (205 NOTES, "Export pass
    2026-12-11": "203's lane continues this cross gable … from v 152.85 … with no gable face at the seam").
  - World: seam centre ≈ (-265.0, 130.5, 16.5).
- **Evidence:** `python src/grid.py max 0.5 -256 -249 152 155 14 19` shows ridge returns of 17.5-17.8 at u -253..-252.5 in every
  row from v 152.0 to 154.5, with no break at the gap. In the sim the two heroes leave a 10 cm slot down the ridge: a dark line
  from the air, and sky through it from roof height to the E or W. On the S side, the slot also exposes the yellow strip
  described in defect 5.
- **Fix:** in `src/massing.py`, start `M_CrossGable_S1` at v **152.84**. That is 1 cm into 205's volume, so there is no slot and
  no coplanar back-to-back faces; the profiles differ by only 2 cm (205 u -255.57..-249.93). Keep the ridge u -252.75 / z 17.70
  and the slopes. Delete `F_S_XGable_skin`, which is never visible once joined, or move it to 152.84. Run the S1 ridge cap in
  `F_Roofs` to 152.84. Leave `M_Eave_S` at 152.95: the eave gap to 205 (152.65-152.95) is real.

### LOW

**2. The windows on the street wall lack their dark casings.**
- **Where:** `F_W_Main_detail` (MAT_TrimWhite frames) and `F_W_Main_skin` openings.
  - Upper sashes: v 159.80 / 157.40 / 155.00, z 11.50-13.45, u ≈ -260.80.
  - Ground window: v 158.50 ± 0.95, z 8.25-10.40.
- **Evidence:** in `5UmyR…` heading 88 (zoomed, head-on), every window has a ~0.08-0.10 m dark charcoal casing round the
  jambs and head, between the hood cap and the sill, framing white sashes. `B6uiM…` heading 55 shows the same. The model puts
  the white frame straight onto the mustard brick (`st_head_on.png`, `st_sw.png`), so the windows read lighter and smaller
  than in SV.
- **Fix:** add a 0.08 m MAT_TrimCharcoal casing (flat boxes ~0.02 m proud of the skin) up both jambs of each of the 4 street
  windows, joining the hood cap above and the sill below. Keep the white sash frames inside. Mark the casings
  `cm_collide = 0` in TRIM_DETAIL. The attic window already has a dark frame.

**3. The entrance door and sidelight frame should be light (aluminium / white), not charcoal.**
- **Where:** `F_W_Main_detail` stiles, rails and mullion at the entrance: v 154.30-155.80, z 7.60-10.40, u ≈ -260.75.
  World ≈ (-273.1, 131.9).
- **Evidence:** in both panos the door assembly under the charcoal hood is outlined light grey / white against dark glass,
  like a storefront aluminium door. In the model it is charcoal (`cu_entry.png`). Moderate confidence: the pano is blurred at
  this size.
- **Fix:** switch the door / sidelight / transom frame parts to `MAT_TrimWhite`, or `MAT_MullionSilver` if that shared name
  exists elsewhere. Keep the charcoal hood cap and the kick panel.

**4. 1 cm roofing skins over yellow massing end faces: these z-fight at range.**
- **Where:**
  - `F_S1_Cap_skin` (v 153.81) over `M_CrossGable_S1`'s N face (v 153.80, MAT_SidingYellow).
  - `F_S2_Cap_skin` (v 153.79) over `M_CrossGable_S2`'s S face (v 153.80, MAT_SidingYellow).
  - `F_S_XGable_skin` (v 152.94) over S1's S face (v 152.95, MAT_SidingYellow).
  - The parts that show are S1's N cap W of u -254.73 and above z 17.53, and S2's S cap E of u -249.95.
- **Evidence:** the runtime uses a standard depth buffer (near 0.1, far 4000; no reversed or log depth). 1 cm separation
  resolves only out to ~100 m, so past that the yellow massing faces flicker through the brown. The massing is in the visual
  glb, not only in the proxies.
- **Fix:** in `src/massing.py`, give these massing end faces `MAT_RoofShingleBrown` directly (the facade pass already decided
  they are valleys, not walls). Then drop `F_S1_Cap_skin` / `F_S2_Cap_skin` (and `F_S_XGable_skin`, per defect 1). This also
  saves 6 tris.

**5. A coplanar fascia / cap at v 152.95, and an exposed yellow strip under S1's S face.**
- **Where:** the `M_Eave_S` S fascia (MAT_TrimCharcoal, z 14.62-14.85) and `M_CrossGable_S1`'s S face (MAT_SidingYellow,
  z 14.62-17.70) share the plane v 152.95 over u -255.55..-249.95. `F_S_XGable_skin` only covers z 14.90 and up, which leaves
  a yellow strip at 14.85-14.90 (visible as a yellow line at the gable foot in `obl_180.png`).
- **Fix:** the defect 1 fix covers this, because S1's S face moves to 152.84 and buries the fascia segment inside S1. If
  defect 1 is not done, inset the eave fascia by 0.01 m under S1 and run the S skin down to 14.62.

**6. The S1 / S2 valley is filled.**
- **Where:** v 153.8-154.2, u -253..-251 (world ≈ (-265.3, 130.7)). The model is solid at ~17.5 there; raw returns max out at
  ~16.5 (NOTES, `audit.py` misfits).
- **Evidence:** NOTES "Uncertainties"; `grid.py` shows the dip. The facade pass reads it as a valley (roofing on the caps).
- **Fix:** optional. Notch a V valley into the junction (S1's N slope and S2's S slope meeting at ~16.5), or leave it. It is
  only visible from the air, and the roof median and p95 already meet target.

**7. Bottom riser of the front stoop is ~0.28 m against the DEM.**
- **Where:** `F_Entry`, foot tread top 6.856 at u -262.54..-262.82, v 154.05-156.05. The stoop grade is sampled at u -262.30
  (6.67), but the DEM at the foot is 6.58.
- **Fix:** optional. Sample the grade at `U_FOOT` (6.58) and add a 5th tread, which makes the rise 0.17. Or leave it as is:
  the DEM is a 1 m grid and the SV stoop is 4-5 steps. At integrate, the collision walk should check that the player climbs
  the stoop.

**8. Integrate notes (no lane change).**
- Manifest: `--accept-iou` with the waiver reason above, and no `hideProcedural` (201 S. Craig, way/173057992, is private and
  must stay; nothing of 203 intrudes past v 161.83, while 201's outline starts at 162.16).
- `tree_hero_clash.py --hero craig_203`: the big tree behind 205 (u -245..-242, v 148-152) is near the rear SE corner.
  The rear stoop (v 156.6-158.0) is clear of it.

## Not defects (checked)

- **Upper window positions:** the pano measurements (centres ≈ v 159.8 / 157.5 / 155.3-155.5, from oblique views) agree with
  the model's 159.80 / 157.40 / 155.00 within the perspective error.
- **Colour break at the seam:** S1's brown slopes meet craig_205's slate cross gable at the property line. craig_205's review
  saw "205's slate cross-gable ridge running into 203's brown roof" in Google 3D, so a colour change exists. The model puts it
  at the seam, which is the most plausible place.
- **Front gable:** it covers only the N ~5 m of the front, the brown hip shows S of it, and the cornice runs on to the S corner.
  All of this matches `B6uiM…`.
- **Chimney C2:** the exterior breast on the N wall is a reasonable reading of the stack, which sits 0.5 m past the wall line.
- 201 S. Craig is not touched or hidden.
- All lettering is the runtime sign panel; no stroke or box letters.

## Fixes after review (export pass)

All fixes are scripted: `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-execs the massing). Backups of
the pre-export state: `src/massing_preexport.py.bak`, `src/facades_preexport.py.bak`, `src/_pre_export.blend.bak`.
Check renders (EEVEE, taken under the render lock): `renders/export/entry.png`, `seam_s.png`, `street_sw.png`.

1. **Medium, the open slot at the 205 seam: fixed.** `M_CrossGable_S1` now starts at v 152.84 (`S1_V0`), 1 cm inside
   craig_205's N cross gable, which ends at 152.85. The ridge (u -252.75, z 17.70) and the slopes are unchanged.
   `F_S_XGable_skin` is gone, and the S1 ridge cap in `F_Roofs` now runs from 152.84. `M_Eave_S` still ends at 152.95.
2. **Low, street window casings: fixed.** `street_window()` adds 0.08 m `MAT_TrimCharcoal` jamb casings from the sill to
   the hood cap, 0.02 m proud of the skin, on all 4 street windows. They are in TRIM_DETAIL (`cm_collide = 0`). The white
   sashes stay inside.
3. **Low, entrance frame colour: fixed.** The door frame, transom bar, mullion, stiles and rails are now `MAT_TrimWhite`.
   The sidelight kick panel and the hood cap stay charcoal, and the pull handle is now charcoal so it reads against the
   white stile.
4. **Low, 1 cm roofing skins over yellow faces: fixed.** In the massing, the end caps of S1 and S2 are
   `MAT_RoofShingleBrown`. `F_S1_Cap_skin` and `F_S2_Cap_skin` are dropped, so there are no coplanar or 1 cm layers left
   there.
5. **Low, coplanar fascia and the yellow strip at v 152.95: fixed by 1.** S1's S face moved to 152.84, so the `M_Eave_S`
   fascia segment between u -255.55 and -249.95 is buried inside S1.
6. **Low, the filled S1 / S2 valley: not changed.** It can only be seen from the air, and the roof fit already meets the
   target (median 0.136, p95 0.291).
7. **Low, bottom stoop riser: fixed.** The stoop grade is now sampled at the foot (6.63), and the stoop has 5 steps plus
   the landing (rise 0.162, foot at u -263.10). Still to do at integrate: confirm in the collision walk that the player
   can climb it.
8. **Integrate notes:** the manifest carries the `--accept-iou` waiver (201: 111 + 3, 205: 69 + 9, the rear tree: 13; none
   inside 203). `hideProcedural` is empty. Still to do at integrate: run `tree_hero_clash.py --hero craig_203`.

Verify after the fixes: roof median 0.136 m, p95 0.291 m, bias -0.040, model-only cells 0, `iou_lidar_tolerant` 0.4701
(waived), iou_osm 0.7669, `model_max_z` 19.47. Stats: 2,444 triangles, 8 materials, SHADOW 200 / 3,000, COLLIDER 1,397 /
16,000 (no collapse). Pack (`--glass-id`): 92.5 kB, 8 meshes / 8 primitives, 2,434 triangles, 44 punched glazing
triangles, ok.
