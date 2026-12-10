# University Technology Development Center (`utdc`, OSM way/29094259): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and changed nothing in it. The .blend was never saved: every
check ran from read-only scripts (Blender `-b`, no `save_mainfile`). Renders and the Chrome session each held a
`render-lock.mjs` slot (`utdc`), released after each burst.
Plan numbers are in grid G from NOTES.md (TH = +5.49 deg, u east, v north): `x = u cos TH - v sin TH`,
`y = u sin TH + v cos TH`. Model: `UTDC` in `blender/utdc.blend` (22 mesh objects, 5,916 tris, 7 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.py verify` and `hero.py stats`, re-run into scratch without the waiver. The numbers match `hero/verify.json` and
  `hero/stats.json` exactly.
- `renders/review/audit.py` → `renders/review/audit.txt`: world bounds of all 22 objects in G, materials and culling,
  `cm_collide`, `text`, lowest vertices against the DEM, massing manifold check, buried-glass check (none), coplanar scan
  across objects, and my own classification of the 168 lidar-only cells (`renders/review/lidar_only.json`).
- WORKBENCH renders in `renders/review/` (`multi.py`): `top` (note: image up is grid S), 8 obliques `obl000`-`obl315`,
  eye-level `s_front`, `s_doors`, `sw`, `se`, `e_gap`, `n_front`, `entrance`, `ne`, `nw`, `w_side`, and `roof`. A
  back-face-culled set `cull_*` (se, n_front, roof, obl180) matches the normal renders, so there are no flipped faces.
- Google imagery, viewed only and never saved or traced:
  - satellite top-down
  - 3D obliques from the S (heading 355), E (264), NE (200-205) and N (175)
  - **Google Street View, Nov 2024, pano `tY6oKs02jD4d7P-8bgMm5A`** ("4598 Henry St"). It stands on Henry St just NE
    of the building and shows the whole N face's E half and the E face square to the NE corner. The facade pass did not
    have this pano: NOTES says Street View doesn't reach the side streets.
  - a user photo sphere (Apr 2024) on Winthrop St SW of the building, showing the whole S face at ground level.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.039 m, p95 0.12 m, bias 0.00. **0 model-only cells**, model max 28.92 vs DSM 28.88. The IoU gate is missed (0.8398), and I checked the explanation myself (Lidar metrics below): no lidar-only cell is inside the footprint. |
| Massing | 5 | One box with the W roof wedge, S coping and N parapet. The Google top-down matches the plan, the 15.9 × 49.4 m proportions and the plant layout: the HVAC unit at u -334.4..-331.1, v 150.8..160.9 measured against -334.4..-330.4 / 150.6..160.4 modelled; the duct U W of it; `M_RoofUnit2` at v 160-162.5; both hatches within 0.6 m. |
| S facade (Winthrop St) | 4 | It matches the photo sphere bay for bay: 3 pilaster bays × 2 windows, 5 rows with the short top row, a narrow blue door plus a blue double door under the W bay, and a dark door under the middle bay's E window. Off: the window sashes are blue, not dark (defect 3). There is a rock-faced stone base (defect 4). The E-bay ground opening is a wide low window with a flush infill panel above it, not a louvre (defect 6). |
| E facade | 3 | The window pairs and five rows broadly hold where Street View sees them. Off: the face has full-height piers between the pairs, like the S face, and the model has none. Windows have segmental-arched heads and blue sashes. The NE-end bay does not have a window on every floor (defect 5). |
| N facade & entrance (Henry St) | 2 | The two openings are in the right places (arch at u ≈ -328, opening at u ≈ -332.5), but both are misread (defect 1). The arch is a tall round-headed **window** over a projecting panel and an **oculus**, with no door and no steps. The "roll-up loading door" is the **main entrance**, a deep square recessed portal. The "illegible dark panel" over it is the building name in blue applied letters, and a red CMU banner is missing (defect 2). The window grid above (7 columns, floors 2-5) is consistent with Street View. |
| W facade | 4 | Blank, dark, white over the S end: consistent with the Google obliques and the photo sphere edge. It stands 1.2 m from 4517's E wing and is mostly hidden. NOTES calls this side "Utica Way", but Google's labels put Utica Way W of 4517 (nit). |
| Roofs | 4 | Rust membrane, white copings on all four edges, the HVAC unit, the duct U, the small unit and both hatches are all where the top-down shows them. Off: the unit's fans are a 2×2 cluster at its N end, not three along its centre line, and the light conduit runs along the roof are missing (defect 8). |
| Ground contact | 4 | All skins reach 0.26-1.7 m below the DEM. The S doors, the N opening and the steps sit on grade (detail bottom − DEM = 0.02..0.15). There are no buried windows. The only wrong ground element is the stair up to the non-existent arch door (defect 1). |
| Model quality (web) | 5 | 5,916 / 60k tris and 7 / 8 materials, all shared names. `MAT_GlassDark` is the only glass and is double-sided; the rest are culled. The massing is manifold with no degenerate faces. SHADOW 132 / 3,000, COLLIDER 4,238 / 16,000, `stats` ok. **Lettering rule: compliant.** `SIGN_1` is a 12-tri box with a `(...)` note and `cm_collide = 0`, and there are no modelled letters. Two harmless coplanar pairs (defect 9). |

## Lidar metrics

`hero.py verify utdc` (re-run 2026-12-09 into scratch, without the waiver):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.039 m | <= 0.15, met |
| roof_residual_p95_abs | 0.12 m | <= 1.0, met |
| roof_bias_median | 0.00 m | |
| iou_lidar (raw) | 0.7788 | |
| iou_lidar_tolerant | 0.8398 | gate 0.95 missed, target 0.97 missed (neighbours, see below) |
| iou_osm | 0.9439 | |
| cells lidar-only > 1 m | 168 | |
| cells model-only > 1 m | **0** | 0, met |
| model_max_z / dsm_max | 28.92 / 28.88 | |

My classification of the 168 lidar-only cells (`renders/review/audit.txt`, `LO` lines). **None of them lies inside
the footprint.**
- 49 cells inside the OSM outline of way/543159676 (4517 Utica Way).
- ~60 flat cells at u -342.4..-345, v 133-151, z 14.5-14.9 (6.3 m over grade), and the same strip rising W from
  15.8 to 17.7 over v 151-160. This is 4517's low E wing and its sloped part. They sit 1.3-4 m W of the UTDC W wall,
  just outside 4517's OSM outline, and the Google top-down shows the same roof there.
- 9 flat cells at u -343..-346, v 128-130, z 21.0-21.4: the S edge of 4517's main roof (OSM top 22.56), S of its
  outline.
- 25 multi-return tree cells (the Winthrop St / Utica corner crowns, u -341..-343, v 119-122, plus crowns further out),
  and 2 more cells at u -319, v 130-131 (h 7.8-8.7): the W edge of way/543159675.
- 8 low cells: E-gap objects at u -319..-321, v 137-138 (h 2.7) and vans on Henry St at v 176-177 (h 2.6).
- 3 cells with DSM values only.

The waiver in NOTES is accurate in substance. The export can pass it to `--accept-iou`. Update the counts to
168 / 49 neighbour-outline cells if they are quoted.

## Prioritized defects

### HIGH

**1. Henry St (N face) entrance composition is misread: an arched door with steps stands where the real façade has an
arched window over an oculus, and the real main entrance is modelled as a roll-up loading door.**
- **Where:**
  - `F_N_skin` / `F_N_detail`. `arch_entrance(WN, WN.sc(U_ARCH), 9.15, 2.20, 11.30)` at U_ARCH = -327.6, world
    (-342.67, 141.06): glazed double door, fanlight, archivolt, keystone, and 3 steps from Henry St 8.58.
  - The "loading door" at U_DOCK = -333.1, world (-348.14, 140.54): `facades.py` l. 418-426, the hole 4.0 m × grade..10.90,
    a DARK plane, 0.25 m slats and the roller box.
- **Evidence** (Street View Nov 2024 pano `tY6oKs02jD4d7P-8bgMm5A`, camera at about u -315.8, v 179.6; positions from
  bearings, heights scaled from the known pano distance, about ±0.5 m):
  - **u -326.9..-329.2 (centre ≈ -328.0):** a vertical "keyhole" relief, from the bottom up:
    - an **oculus**, a ~1.4 m circular window with a blue frame set in a deep round reveal, at z ≈ 9.1-10.6
      (sill ~0.5 m over Henry St);
    - over it, a rectangular panel in a recessed frame, slightly projecting, at z ≈ 10.5-12.5;
    - over that, a **tall round-headed window**, ~2.2 m wide, in a deep arched reveal, from z ≈ 13.0 to a crown at
      ≈ 16.5 (the top was outside the frame at the scale I measured).
  - There is no door and no stair at this position. The pavement runs flat along the face.
  - **u -330.3..-334.5 (centre ≈ -332.4):** the **main entrance**, a square-headed **recessed portal**, ~4.2 m wide,
    from grade (8.6) to z ≈ 11.2.
    - The portal is a deep dark recess with the entry doors inside (≥ 1.5 m deep).
    - Blue numerals "4516" are on the wall at its E jamb. A mailbox and a card reader stand at its E side, and a
      camera is on its W jamb.
  - Above the portal are blue applied letters (defect 2).
- **Fix:**
  1. Replace `arch_entrance(...)` with a keyhole relief at sc(-328.0):
     - the oculus: a hole of ~1.4 m (12-gon) with z centre 9.85, `GLASS` at G_W, a blue frame ring and a 0.25 m round
       reveal;
     - the panel: 2.3 × 2.0 m at z 10.5-12.5, 0.08 proud, in `PAINT`;
     - the round-headed window: reuse the arch code without the door, the kick plates or the steps. Width 2.2, sill
       ≈ 13.0, crown ≈ 16.5, and a 0.3 m arched reveal. Make it glass with a blue transom and muntins.
  2. Drop the N-face windows that the keyhole covers (the floor-2/3 windows of N_COL[0..1] that overlap the round-headed
     window, at z 13.30-18.50) so the relief reads. Check against the pano that columns 0 and 1 still have their
     floor-4/5 windows.
  3. Replace the roll-up door at U_DOCK with a **recessed portal**:
     - cut a 4.2 × 2.6 m notch, about 1.8 m deep, into the N end of `M_Body` (u -334.5..-330.3, v 171.25..173.05,
       z ≤ 11.2). This is a massing change, so re-run verify; the notch is under the roof and changes no roof cell;
     - line the notch with `PAINT` soffit / jambs;
     - put a dark glazed door pair at the back (`GLASS` + blue or dark frames);
     - delete the slats and roller box.
  4. Remove the three steps. Note the evidence in NOTES.

### MEDIUM

**2. The building's signs are legible, but the model carries a `(...)` placeholder, and the CMU banner is missing.**
- **Where:** `SIGN_1` (`UTDC_SIGNS`), u -334.73..-331.52, z 11.10-11.80, world ≈ (-348.1, 140.6).
- **Evidence:** the Nov 2024 pano shows the following.
  - Over the portal are individual **blue applied letters in four lines: "UNIVERSITY / TECHNOLOGY / DEVELOPMENT /
    CENTER"**. The block is ~2.5 m wide (u ≈ -331.5..-334.0) and spans z ≈ 11.4-13.2.
  - A **red Carnegie Mellon banner** hangs just W of the NE corner pier, beside the keyhole. It reads "Carnegie Mellon",
    a large vertical "UTDC", "University Technology Development Center" and "4516". It is ~1.1 × 1.8 m at z ≈ 12.7-14.5,
    around u ≈ -326.0. From its apparent width it is most likely a blade on brackets with its faces E/W, but it may be
    flush; confirm in the pano.
- **Fix:**
  - Move and resize `SIGN_1` to sc(-332.7), z 11.4-13.2, 2.5 m wide. Keep it a ≤ 48-tri box 0.02 proud of the skin,
    set `text = "UNIVERSITY\nTECHNOLOGY\nDEVELOPMENT\nCENTER"`, and keep `cm_collide = 0`.
  - Add `SIGN_2` for the banner: a 1.1 × 1.8 × 0.04 box (blade or flush, as the pano shows), with
    `text = "Carnegie Mellon\nUTDC\n^^University Technology Development Center\n^^4516"`.
  - Optional: `SIGN_3` "(4516 house numerals, blue)" as a note.
  - Style belongs in `data/signs.json`, which is shared, so the integrate step should add it: SIGN_1 has blue raised
    letters with no panel colour (wall colour); SIGN_2 is white on red.
  - Never model the letters themselves.

**3. Window sashes and frames are blue, not dark bronze.**
- **Where:** every `window()` frame and meeting rail in `F_S_detail`, `F_E_detail` and `F_N_detail` (`DARK` in
  `facades.py` l. 288-294).
- **Evidence:** the Winthrop St photo sphere (S face, all 30 windows) and the Henry St pano (E and N faces) show
  painted cobalt-blue sashes and frames on every window. The arched window and the oculus have them too. The colour
  matches the S-face blue doors.
- **Fix:**
  - Use `BLUE` (`MAT_DoorBlue`, already in the model, so the material count stays at 7) for window frames, meeting rails
    and the new arch / oculus frames.
  - Keep `DARK` for the hatches, scuppers, roof fans and door frames.
  - Update NOTES ("dark sashes" is wrong).

**4. No stone base: the ground storey has a rock-faced stone plinth.**
- **Where:** `F_S_skin`, `F_E_skin` and `F_N_skin` from below grade to about grade + 1.0. The S face is at world
  ≈ (-351.3, 90.5) .. (-335.5, 92.0).
- **Evidence:**
  - Photo sphere (S face): grey rock-faced ashlar about 0.8-1.2 m high runs along the whole S face at grade, around and
    between the doors and under the E-bay window.
  - The Nov 2024 pano shows the same grey base along the E face and on the NE corner pier.
- **Fix:** add a base band 0.06 proud of each skin, from `W.gmin() - 0.40` to `W.ground(s) + 1.0`, stepped with grade
  in ~3 m runs, cut round the door holes. Use a new shared stone material, e.g. `MAT_StoneRough` (grey 0.55), which
  makes 8 of 8 materials. About +150 tris.

**5. E face articulation: no piers, flat-headed windows, and the NE-end bay pattern is wrong.**
- **Where:** `F_E_skin` / `F_E_detail`, `E_WIN = [V_S + 8.6 + 8.3k ± 1.3] + [V_N - 2.5]`. The NE end is at world
  ≈ (-340.0, 138.6).
- **Evidence:** the Nov 2024 pano sees the N ~20 m of the E face nearly square-on.
  - The face has **full-height piers** (~0.6-0.8 m wide, slightly proud) between window bays, like the S face's
    pilasters, and a wide corner pier at the NE corner.
  - The windows have **segmental-arched heads** and projecting sills.
  - The NE-end bay (the model's single column at v 170.55) has a window **only on floor 1 and one upper floor**
    (floor 4, ~13-15 m up). Floors 2, 3 and 5 are blank there.
  - In the next pair (the model's v 164.2 / 166.8), the N window of the pair appears only on the top two floors. A
    downpipe runs down beside it. The S window has all five rows.
  - Further S the pairs and five rows read as the facade pass modelled them.
- **Fix:**
  - Add 0.10-proud piers on `WE` midway between pairs (v ≈ V_S + 12.75 + 8.3k) and a 0.8 m corner pier at each end.
    Run them from the base to the coping, as on the S face.
  - Give the E windows segmental heads: a 4-segment arc band at the hole top, or at least a raised head block.
  - Drop the floor-2, -3 and -5 windows of v 170.55 and the floor-1 to -3 windows of v 166.8 (check against the pano
    when editing).
  - About +200 tris.

### LOW

**6. S face, E bay ground storey: a basement window and a filled-in opening, not a louvre.**
- **Where:** `louvre(WS, WS.sc(_ul), g + 0.75, g + 1.45, 2.90)` at u ≈ -330.5, world ≈ (-340.8, 91.4).
- **Evidence:** the photo sphere shows two things here:
  - a wide (≈ 4 m) low window with a blue frame and 3-4 dark lights, sill ≈ grade + 0.2 and head ≈ grade + 1.3,
    sitting in the stone base;
  - above it, a flush, lighter painted infill panel ≈ 3.5 m × 1.8 m (an old door or loading opening, filled in).
- **Fix:** replace the louvre with `window(...)`-style glazing, 4.0 × 1.1 m with 3 mullions in blue. Add a 0.02 proud
  `PAINT` panel 3.5 × 1.8 over it. Optional: a horizontal pipe run along the ground storey (the photo shows a large
  standpipe dropping down the W pilaster and turning E at about grade + 2.5).

**7. N face windows read as narrow, deep slots.**
- **Where:** the `F_N_skin` window reveals (0.15 m).
- **Evidence:** in the pano, the N-face windows sit in deep vertical recesses with strong shadows, deeper than the S
  and E windows.
- **Fix:** for the N face only, set the glass plane back to w ≈ -0.20 (into the massing) or thicken the N skin. Or
  accept it as a nit.

**8. Roof plant details.**
- **Where:** `F_Roof_detail` fans (3 along u -332.4, v 152.2 / 155.5 / 158.8) and `F_Roof`.
- **Evidence:** the Google top-down and the E oblique show the condenser fans as a **2×2 cluster at the unit's N end**
  (v ≈ 158.5-160.5). Two thin light conduit runs also cross the roof: one from the unit's S end along u ≈ -329.5 to the
  S coping, and one E-W at v ≈ 145 to the E edge.
- **Fix:** re-place the fans as a 2×2 of r 0.55 at u -333.4 / -331.4, v 158.6 / 160.0. Optionally add two 0.15 m
  conduit boxes on sleepers in `TRIM_DETAIL`.

**9. Coplanar pairs (harmless).**
- **Where:**
  - The `F_Roof` lid lip's top face (z 28.80) is coplanar with `M_RoofUnit`'s top over 10.1 × 4.9 m, at world
    ≈ (-345.8, 123.0). Both are `MAT_MetalPanel`.
  - A 0.41 × 0.05 m `F_N_detail` / `F_N_skin` overlap at the archivolt foot (goes away with defect 1).
- **Fix:** drop the lip's top face (sides `"xXyYz"`) or raise it by 0.01.

**10. NOTES wording.**
- **Where:** `NOTES.md`.
- **Fix:**
  - "W, Utica Way" should read: faces a 1.2 m slot to 4517's E wing; Utica Way runs W of 4517.
  - The "E gap" is a public walkway visible from Henry St, so its upper storeys matter more than NOTES implies.
  - The Nov 2024 Henry St pano `tY6oKs02jD4d7P-8bgMm5A` should go into the evidence list.
  - The E and N walls read as warmer cream / beige painted brick (about 0.80/0.74/0.62) than the S face's off-white.
    Optionally split the E/N paint into its own shade only if the material budget allows (it does not once
    defect 4 adds stone), otherwise leave it.

## Fixes after review (export pass, 2026-12-09)

All fixes are scripted: `src/massing.py` (the portal notch) and `src/facades.py` (everything else), re-run with
`blender -b blender/utdc.blend --python blender/reference/utdc/src/facades.py`. Backups of the pre-fix state are
`src/massing_preexport.py.bak`, `src/facades_preexport.py.bak` and `src/_pre_export.blend.bak`. I checked the Nov 2024
pano (`tY6oKs02jD4d7P-8bgMm5A`) again in one render-lock burst before editing. Check renders are in `renders/export/`
(`pano`, `portal`, `entrance`, `ne`, `se`, `s_doors`, `e_gap`, `n_front`, `roof`; `renders/export/multi.py`).

| # | Defect | Fix |
|---|---|---|
| 1 | N entrance misread (high) | `arch_entrance` and its steps are gone. At sc(-328.0) there is now a keyhole relief: a 12-gon `oculus()` (r 0.70, centre z 9.85, glass at G_W, blue frame ring, round reveal, painted surround ring 0.08 proud), a 2.3 m `PAINT` panel 0.08 proud at z 10.70-12.50, and `arch_window()` (2.2 m wide, sill 13.00, crown 16.50, blue transom / mullion / rails / fanlight muntins, archivolt band, sill; no door, kick plates or steps). The floor-2/3 windows of N_COL[0..1] are dropped. The roll-up door, slats and roller box are gone. The main entrance is a recessed portal: `M_Body` is now one closed manifold mesh with a notch at u -334.5..-330.3, v 171.25..173.05, z 8.64 (`PORTAL_ZF`, street grade at the jambs) to 11.20. The skin reveals run back to the massing, and the back wall carries a glazed entry wall (door pair + side lites, transom) with dark frames. |
| 2 | Signs (medium) | `SIGN_1` is now a 2.5 x 1.8 m `PAINT` box 0.02 proud at sc(-332.75), z 11.40-13.20, text `UNIVERSITY\nTECHNOLOGY\nDEVELOPMENT\nCENTER`. `SIGN_2` is the CMU banner, flush (the pano shows it on the wall just W of the NE corner pier): a 1.1 x 1.8 x 0.04 box at sc(-326.0), z 12.70-14.50, text `Carnegie Mellon\nUTDC\n^^University Technology Development Center\n^^4516`. `SIGN_3` is the blue house number `4516` beside the portal's E jamb (0.7 x 0.3 m, z 10.15-10.45). All are 12-tri boxes with `cm_collide = 0`. **Integrate step:** add styles to `data/signs.json` (SIGN_1 blue raised letters on the wall colour; SIGN_2 white on red; SIGN_3 blue raised numerals). |
| 3 | Blue sashes (medium) | Every window frame, meeting rail and the new oculus / arch frames use `MAT_DoorBlue`. `MAT_DarkBronze` is kept for door frames, the portal's entry wall, hatches, scuppers, fans, sleepers and the downpipe. |
| 4 | Stone base (medium) | `stone_base()`: `MAT_StonePanelGrey` (shared name and colour 0.66/0.64/0.60, the grey base course of other heroes), 0.12 proud of the skin (it covers the 0.10 piers / pilasters), from `gmin() - 0.40` to grade + 1.0 in <= 3 m stepped runs, capped at 9.70 under the floor-1 sills. It runs along S, E and N, wraps both E corners, and is cut round the S doors, the S basement window, the N portal and the oculus. 8 of 8 materials. |
| 5 | E face (medium) | `window(..., rise=0.15)`: segmental-arched heads (4-segment arc, spandrels filled on the skin, curved reveal, glass segment, blue frame on the arc), projecting sills kept. The NE single column (v 170.55) keeps floors 1 and 4 only, and the N window of the last pair (v 166.8) keeps floors 4-5 only, as the pano shows. Full-height piers 0.70 wide, 0.10 proud, at v = V_S + 12.75 + 8.3k (k 0-3) and V_S + 45.0, plus 0.80 m corner piers at both ends, base to roof. A downpipe beside the last pair at v 165.5. |
| 6 | S E-bay ground storey (low) | The louvre is replaced by `basement_window()` (3.9 x 1.1 m, grade + 0.20..1.30, blue frame and 3 mullions) and a flush `PAINT` infill panel 3.5 m wide from grade + 1.45 up to 9.70 (the reviewer's 1.8 m would cut into the floor-1 sill course; it is 1.1 m). The standpipe is not modelled. |
| 7 | N windows deeper (low) | Not changed (the review allows accepting it). A deeper reveal needs the glass behind the massing wall, i.e. cutting the massing per window. |
| 8 | Roof plant (low) | Fans re-placed as a 2 x 2 cluster, r 0.55, at u -333.4 / -331.4, v 158.6 / 160.0. Two light conduit runs (0.15 m `MAT_MetalPanel` boxes on dark sleepers) in `F_Roof_detail`: N-S at u -329.3 from the S coping to the unit (moved 0.2 E of the reviewer's -329.5 to clear the hatch at u -330), and E-W at v 145 to the E edge. |
| 9 | Coplanar pairs (low) | The lid lip is built without its top face (`xXyYz`). The archivolt-foot overlap went with the old arch entrance. |
| 10 | NOTES wording (low) | NOTES.md is corrected: side names, the walkway, the pano as evidence, the waiver counts, and the E/N paint shade (left as one material, since the stone base uses the 8th). |

**After the fixes:** 7,202 triangles in Blender and 7,166 after pack, 8 materials and 8 primitives, 24 objects.
`SHADOW_UTDC` is 152 triangles and `COLLIDER_UTDC` 5,384 (not collapsed). `hero.py verify` with `--accept-iou` gives:
- `iou_lidar_tolerant` 0.8398;
- `roof_residual_median_abs` 0.038 m and `roof_residual_p95_abs` 0.13 m;
- 0 model-only cells and 168 lidar-only cells;
- `gate_missed` [], ok.

`public/models/utdc.glb` is 245.2 kB, and `hero/pack.json` reports `"ok": true`.
