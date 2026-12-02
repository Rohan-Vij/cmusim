# Highmark Center: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; massing and facades were already built and verified). I reviewed the model
only and changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in Blender
`-b` with no `save_mainfile`. The scripts are copied to `renders/review/multi.py` and `renders/review/audit.py`. Every
render and the Chrome session held a `render-lock.mjs` slot.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = −15.5°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. World (x, y) is given where it helps find the spot.
Model: `HIGHMARK_CENTER` in `blender/highmark_center.blend` (160 mesh objects, 13,395 tris, 12 materials, 1 sign), built
by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify highmark_center` and `hero.mjs stats highmark_center`, re-run by me. Both are identical to the
  facade pass.
- A world-space audit of all 160 objects (`renders/review/audit.py`):
  - bounds in G, plus bottom vertices against the DEM
  - massing closure (0 non-manifold edges, all 19 volumes with positive signed volume)
  - a coplanar scan across objects (≤ 5 mm, normals within 2.5°)
  - material `use_backface_culling`
- Lidar points (`src/_pts.npy`) above the north-bar roof, to check the roof furniture.
- WORKBENCH renders (REF hidden except terrain) in `renders/review/`:
  - `top`, plus 8 obliques `obl000`…`obl315`. Each is 120 m out and 95 m up, looking at G (459, −334); the number is
    the heading the camera looks toward.
  - Eye-level views: Margaret Morrison St (`n_mm_w`, `n_mm_head`, `n_mm_e`), the NW corner, the west mid-block and NW
    slant (`w_mid_close`, `w_nwslant`), the east service yard (`e_service`, `e_arena`), Frew St (`s_frew`), the SW
    corner, and the court garden.
- Google Street View, viewed only and nothing saved:
  - **5299 Frew St, Sep 2022** (pano `WehJ9LDHkWfGEZ2Gc7UafA`, at G ≈ (461.7, −414.0), 16 m south of the south wall).
    I looked at headings 15, 55 and 340. It is the latest capture there (older: Nov 2020, 2012, 2011, 2008, 2007).
  - **5000 Tech St, Nov 2024**, h105: the south metal block, the sign and the hall band.
  - **5086 Tech St, Nov 2024**, h40: the west curtain wall, the diagonal soffit and the NW glass volume.
  - Margaret Morrison St: still no pano. The east drive has only a user photosphere (Apr 2024) that shows trees.
- Google Maps 3D (h195, from the north): construction-era imagery. It confirms the two white hall roofs with the joint
  strip, the dark north-bar and concourse roofs, and the Park Mansions tower to the east.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.03 m, p95 0.143 m, bias −0.01, 0 model-only cells, model max 39.22 (RTU3) against DSM 42.88 (trees). The gate passes without a waiver. The target miss (IoU tolerant 0.9563 < 0.97) is explained: I converted the 12 lidar-only samples to G, and they lie 4–8 m west of the Tech St faces (planter walls and their trees) or over the east and south walls (tree crowns). |
| Massing | 4 | Every volume follows the lidar edges. Google 3D (2023) shows the same plan: north bar, court ring, concourse strip, two hall roofs with a lower joint between them, the dock canopy. The volume called the "competition arena" (M_HallS) is in fact the retained 1923 Skibo Gymnasium (defect 1). Its size is right; its identity is wrong. |
| West facade (Tech St) | 4 | Street View, Nov 2024, matches: the white diagonal soffit falls from the mid-block canopy to the NW corner, with finned dark glass above and a glazed storey plus silver vertical-seam base below. The NW glass volume reaches the ground. The south block has folded silver metal, one long storefront window and the sign low at its north end. Above the concourse, the tan patterned brick band has a small square window. The fins look light silver in the photo, not bright white. I could not measure them, so this is not a defect. |
| South facade (Frew St) | 1 | Street View shows the 1923 Skibo Gymnasium face: buff brick, a row of large round-arched windows with green multi-light sash, a dark-brick frieze, and a projecting green tile eave with cresting. The model has new tan brick with the sine-wave terracotta relief, 5 rectangular clerestories and a brick gable triangle (defect 1). |
| North facade (Margaret Morrison St) | 3 | Plausible light brick with a regular punched-window grid and the finned glass NW corner, but it is not verified: there is no pano, and Google 3D is construction-era. It has no entrance on the street, and the western half has about 4 m of blank brick above grade. The facade pass flagged both as open questions, and I could not settle either. |
| East facade (service / Park Mansions) | 3 | Hidden by trees in every source. The dock canopy, posts and service doors are reasonable, but the overhead doors run up through the canopy (defect 4). The south 57 m of this wall is the old gym's east wall, which probably matches the Frew St face rather than the new relief (defect 1, unverified). |
| Court | 4 | The garden at 31.82, the lower slot at 27.87, the glass guard on the slot edge, the brick walls with ribbon windows, and the sloped atrium glazing on M_CourtS all agree with the lidar sections. It is not photo-verified. Planting is only token blobs. |
| Roofs | 3 | The hall roofs, the joint strip, the RTU1–4 positions, the ridge cap and the copings are right. On the north bar, though, the invented furniture is not in the lidar, and the units the lidar does see are missing (defect 2). The parapets are 0.3 m too low (defect 5). |
| Ground contact | 4 | Every grade-bearing skin and massing object runs below the DEM (−0.2 to −10 m). The NW-slant, W-main (v ≈ −297) and tooth doors start at grade (mullion bottoms −0.35 / +0.09 / +0.09 m from the DEM). The dock posts are seated 0.3 m below grade. Two problems: the dock doors clash with the canopy (defect 4), and at the SE corner the south relief's lower ends are buried (grade 32.4 against relief 31.08…34.12; goes away with defect 1). |
| Model quality (web) | 3 | 13,395 / 60k tris and 12 distinct real materials. `model-pack` regroups them into ≤ 8 meshes. Glass naming is ok. `SIGN_1` is a 5-face panel with `text` and `cm_collide = 0`. SHADOW 336 / 3,000, COLLIDER 8,302 / 16,000, massing closed and outward. Against that: 5 opaque materials are double-sided (defect 3), and there are small mullion/fin coplanar end faces at every finned curtain-wall end (defect 6). |

## Lidar metrics

`hero.mjs verify highmark_center` (re-run 2026-12-02, identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.143 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.01 m | |
| iou_lidar (raw) | 0.9154 | |
| iou_lidar_tolerant | **0.9563** | ≥ 0.97 ✘ (gate 0.95 ✔) |
| iou_osm | 0.9304 | (the OSM outline is 2.3–2.7 m short at the south and at the concourse) |
| cells lidar-only > 1 m | 294 | trees over the E / S walls, Tech St planters, cars, street trees |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 39.22 / 42.88 | |

`gate_missed` is [], and `targets_missed` is `iou_lidar_tolerant 0.9563`. The miss is accepted, for the reasons in the
scorecard. No `--accept-iou` waiver is needed. `hero.mjs stats`: ok.

The 4 worst roof cells, world (375–376, −390…−392), are the invented north-bar AHU: model 37.7 against lidar 36.6
(defect 2). The next three, (385, −398), (355, −395) and (380, −396), are real rooftop units the model lacks: model 36.6
against lidar 37.3–37.4.

## Prioritized defects

### HIGH

**1. The south (Frew St) face is the historic 1923 Skibo Gymnasium (Hornbostel), not a new arena wall.**
- **Where:** `F_S_Arena_Skin`, `F_S_Arena_Trim`, `F_S_Arena_Mullions` and `F_S_Arena_Relief` (`HIGHMARK_CENTER_FACADE_S`
  and the details), on wall G v −397.6, u 449.2…478.8, z ≤ 38.44. World centre ≈ (340.8, −507.4). In `facades.py` this
  is the `HS = Wall("S_Arena", ...)` block: the 5 `glaze(HS, c ± 1.6, 34.6, 36.6)` clerestories, the brick gable
  triangle, `relief(HS, ..., 31.0, 34.2, period=11.0)` and the rake copings.
- **Evidence:**
  - Street View, 5299 Frew St, Sep 2022. The pano is 16 m south of the wall's middle, looking straight at it (h15),
    plus h340 and h55 along it. The wall is buff / cream brick. It carries a row of large round-arched windows with green
    multi-light sash: four arches are visible from h15 and two more to the east from h55, so about 6 at roughly 4.5–5 m
    centres. Each is about 3.0 m wide and 2.6 m tall, with its sill about 2 m above the sidewalk in the middle of the
    wall. Under the eave runs a dark-brown brick frieze (≈ 0.8 m) with a decorative course. The eave is a projecting
    green terracotta-tile roof edge with cresting, about 0.4–0.6 m deep. The wall rises above a planted strip with no
    door on this face. The west ≈ 3–4 m of the face was white / rendered in 2022, where Thistle Hall abutted.
  - The facts in NOTES.md fit: the 16,000 sf renovated Skibo gym is now the field house. M_HallS is 29.6 × 57.2 m =
    1,693 m² ≈ 18,200 sf, and its almost-flat hip/gable (eave 37.88, ridge 38.44) fits a re-roofed 1920s gym. NOTES.md
    still lists the Skibo shell as "not located"; it is M_HallS.
  - DEM along the wall, 1.5 m out: u 450 25.7, 453 27.8, 456 29.0, 462 29.9, 468 30.7, 474 31.7, 477 32.4.
- **Fix** (`facades.py`, S_Arena block):
  - Delete the 5 clerestories and the `relief(HS, ...)` call. Keep `skin(HS, Z0, Z_EAVE, caps=(True, True))` in
    `MAT_BuffBrick`.
  - Add the arched windows as holes in the skin. Use 6 centres at u_local 4.0, 8.4, 12.8, 17.2, 21.6, 26.0 (the
    middle four are the ones seen head-on; adjust ±1 m against the pano). Each is 3.0 m wide, sill 32.3, spring 34.0,
    semicircular head to 35.5. The rectangular part is a `glaze(...)` hole; for the head, build a 6–8 segment fan of
    `GLASS` quads over a brick spandrel, or let a rectangular hole to 35.5 carry a 6-segment brick infill that makes
    the arch. Use multi-light green sash: mullions on ≈ 0.5 m and transoms on ≈ 0.6 m in a new material
    `MAT_SashGreen` (≈ 0.16, 0.30, 0.24). At the west end, where grade drops to 25.7, the sill stays at 32.3, so the
    windows sit high on plain brick, as in the photo.
  - Add a frieze band as a proud strip on the skin: w P…P + 0.04, z 36.6…37.4, in a dark-brown brick material
    `MAT_BrickBrown` (≈ 0.36, 0.24, 0.16), with a thin light string course at 36.55 (`MAT_CastStone`, or the existing `MAT_TerraCotta` to save a material).
  - Add the green tile eave: a box w −0.05…P + 0.55, z 37.45…37.88, top sloped back to the roof, in a new
    `MAT_GreenTile` (≈ 0.20, 0.38, 0.30). Optionally add a cresting row of 0.15 m blocks on ≈ 0.5 m. Run the eave around
    the SW corner along `F_W_HallLow` (v −397.6…−383) and around the SE corner along `F_E_Hall` from v −397.6 to the
    joint at v −340.4. Keep w ≤ 0.85 so `cells_model_only_beyond_1m` stays 0. The lidar edge (−397.5…−398.0) already
    includes the eave, so the eave must not be pushed further out.
  - Replace the brick gable triangle above the eave (Z_EAVE → Z_RIDGE) with `MAT_RoofMembrane` set back 0.6 m (a hip
    face). From the street the old gym shows only the tile eave, never a gable.
  - East wall, v −397.6…−340.4 (`E_Hall`, local u 0…57.2): use the same arch rhythm, frieze and eave instead of the
    relief and the clerestories. This is unverified: trees hide this wall in every source, so give it a note in
    NOTES.md. Keep the new relief / clerestory treatment north of the joint (v > −340.4), which is the new addition.
  - Rename the NOTES.md entry for M_HallS to "Skibo Gymnasium (1923, field house)" and put the arena in M_HallN. Add
    the Sep 2022 Frew St pano description to the manifest `sources` as a reference.

### MEDIUM

**2. The north-bar roof furniture is invented and misplaced. The lidar's rooftop units are missing.**
- **Where:** `F_Roof_Vents` (`HIGHMARK_CENTER_ROOFS`). In `facades.py`: the "small AHU" `roof_box(rx, 465.0, 467.5,
  -277.5, -275.5, Z_N - 0.05, Z_N + 1.1)` (world ≈ (375.4, −391.0)), the roof hatch at u 452.0…453.2, v −278.0…−276.8,
  and the 5 exhaust caps at (445, −275), (460, −274.5), (475, −275), (486, −280), (442, −290).
- **Evidence:**
  - Lidar points above 36.9 on the north-bar roof (u 437…490, v −298…−270) show no return at the AHU footprint.
    These 4 cells are the worst roof residuals in verify: model 37.7 against lidar 36.6.
  - Units the lidar does see:
    - u 443.5…446.0, v −297.0…−295.0, top 38.05 (18 points)
    - u 446.5…448.0, v −287.0…−285.0, top 38.07 (13 points)
    - u 476.5…478.0, v −282.5…−280.5, top 37.75 (6 points)
    - a stack at u 478.0…480.0, v −296.5…−295.5, top 39.5. This one is on the court-east / tooth roof (38.2).
- **Fix:** delete the AHU, the hatch and the exhaust caps. Add the four objects above with `roof_box(...)` in
  `MAT_Louvre` (`MAT_MetalPanel` for the stack), from Z_N − 0.05 (Z_RIM − 0.05 for the stack) to the lidar tops.
  Re-run verify; the roof p95 should fall slightly.

**3. Five opaque materials are double-sided.**
- **Where:** `MAT_BuffBrick`, `MAT_MetalPanel`, `MAT_RoofMembrane`, `MAT_Paving` and `MAT_GreenRoof` have
  `use_backface_culling = False`. They come from the `MATS` loop in `massing.py`; `facades.py` only asserts they exist.
  The facade materials made by `mat()` are culled correctly.
- **Evidence:** the glTF exporter writes `doubleSided: true`. `src/heroes/materialLibrary.ts` keys shared materials by
  side, so these land in DoubleSide classes instead of the FrontSide ones most heroes share. This is the same finding
  as Alumni Hall defect 3 and Zupancic defect 3. Every skin face is built facing outward (`MB.face` orients by normal),
  and the massing is closed, so culling exposes no holes.
- **Fix:** set `m.use_backface_culling = True` in the `MATS` loop of `massing.py`. Leave the three glass materials
  double-sided. Then re-run `facades.py` and `hero.mjs stats`.

**4. The dock overhead doors run up through the canopy, and they are personnel-door width.**
- **Where:** `F_E_Hall_Skin` holes, plus `MAT_Louvre` panels and slats in `F_E_Hall_Mullions`. They sit at local u
  uc0 + 0.6…uc0 + 2.4 and uc0 + 2.9…uc1 − 0.6 (G v −315.6…−313.8 and −313.3…−311.6) on u 478.8. The canopy is
  `M_DockCanopy`, u 478.8…488.0, v −316.2…−311.0, z 26.6…27.1; world centre ≈ (382.0, −431.4). In `facades.py`, see the
  `for (a, b) in ((uc0 + 0.6, uc0 + 2.4), ...)` loop.
- **Evidence:** the audit puts the door grade `gd` at 23.64, so the head `gd + 3.6` is at 27.24: 0.64 m above the
  canopy underside and 0.14 m above its top. Render `e_service` shows a louvred strip sticking out above the slab. The
  doors are 1.8 m and 1.7 m wide. The comment in `facades.py` promises "a white fascia on the canopy slab", but none is
  built.
- **Fix:**
  - Make one overhead door 3.4 m wide, v −315.4…−312.0, with its head at `min(gd + 3.6, 26.6 - 0.25)` = 26.35. Add a
    1.0 m personnel door at v −311.8…−310.8 (hole to `gd + 2.2`) beside it.
  - Add the white fascia promised in the comment: `MAT_WhiteMetal`, a 0.25 m band around the canopy's three free
    edges, z 26.6…27.15.

### LOW

**5. The north-bar and court parapets are about 0.3 m too low.**
- **Where:** the copings of `F_N_Bar_Trim`, `F_E_Bar_Trim`, `F_E_BarArm_Trim`, `F_S_BarArm_Trim` and
  `F_S_BarStep_Trim` sit at Z_N … Z_N + 0.12 = 36.6…36.72 over the skins' top at 36.6.
- **Evidence:** lidar returns along the north edge (v −271…−272) sit at 36.91–37.11 over the 36.6 membrane, so the
  real parapet stands about 0.45 m above the roof.
- **Fix:** take the brick skins of the north bar to Z_N + 0.35 and set the coping at Z_N + 0.35…Z_N + 0.47. Inner
  face: add a 0.3 m parapet return (P thick) so it doesn't read as a sheet. Do the same on the court rim if the court
  section shows it (`sec_court_*`).

**6. Coplanar mullion and fin end faces at the end of every finned curtain wall.**
- **Where:** `fins()` and `curtain()` both put a member at u = a and u = b, clipped to the same end. The fin's L/R face
  (w 0.20…0.75, `MAT_WhiteMetal`) then overlaps the mullion's L/R face (w 0.20…0.30, `MAT_MullionSilver`). Hits:
  - `F_W_NorthBar_Mullions` / `F_W_NorthBar_Fins`, world (348.56, −377.06), 16.4 m tall
  - `F_N_Bar_Mullions` / `F_N_Bar_Fins`, (348.87, −376.89)
  - `F_W_Main_Mullions` / `F_W_Main_Fins`, (325.95, −431.29)
  - `F_W_NWSlant_*`, (346.46, −385.31)
  - `F_W_Recess0…3_*`, (≈ 325–327, −431…−447)
  - Two `MAT_WhiteMetal`-on-`MAT_WhiteMetal` overlaps: `F_W_Main_Trim` / `F_W_Main_Fins` (55 faces) and
    `F_S_BarStep_Skin` / `F_E_Bar_Skin` (brick, 36.6). They are invisible because the material is the same.
- **Evidence:** the coplanar scan in `renders/review/audit.py`. The overlap strips are 0.1 m wide on the corner end
  faces, so they flicker only at grazing angles.
- **Fix:** in `fins()`, start at `i = 1` and stop at `n - 1` when the curtain already has end mullions (or inset the
  end fins by 0.06 m). The fins at the NW corners can then be one shared corner fin.

**7. The north facade has no street entrance, and the facade pass gave it a 4 m blank brick base (not verified).**
- **Where:** `F_N_Bar_Skin`, G v −270.2, u 436.9…480. Grade is 16.5 at the NW and 19–20 east; the lowest window row
  starts at 20.6.
- **Evidence:** NOTES.md lists University Health Services and CaPS in this bar. A street door on Margaret Morrison St
  is likely, but no imagery confirms or refutes it: there is no pano, and Google 3D dates from 2023.
- **Fix:** none required now. Leave a NOTES.md flag. If a later Street View capture appears, add the ground-floor
  glazing and entry, and check the window grid (1.6 m on 3.0 m, 4 floors).

## Not defects (checked)

- `SIGN_1`: a 5-face box at G u 428.47…428.5, v −352.1…−347.3, z 23.15…24.75, `cm_collide = 0`, text "^^Carnegie
  Mellon University\nHIGHMARK CENTER FOR HEALTH, WELLNESS AND ATHLETICS". Nov 2024 Street View shows the lettering
  low on the north end of the metal block, so the placement is right within the stated ±2 m.
- Fins (w 0.20…0.75) and the entrance canopy edge (w ≤ 1.0) stay under 1 m from the massing:
  `cells_model_only_beyond_1m` = 0.
- The fins have no back face on the glass plane (`"FTDLR"`), so there is no glass/fin z-fight.
- The coplanar hits at z 15.62 are the massing bottoms, buried 1–10 m under the DEM and never seen.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py` headless; it rebuilds the massing
in-process and saves). Check renders (WORKBENCH, render lock held) are in `renders/export/`: `s_frew`, `se_corner`,
`dock`, `e_service` (terrain hides the doors from there) and `roof_n`.

| # | Defect | Fix |
|---|---|---|
| 1 | Frew St face is the 1923 Skibo Gymnasium | `F_S_Skibo_*` (was `F_S_Arena_*`): the relief, clerestories, brick gable and rake coping are removed. Six round-arched windows at u 4.0…26.0 (3.0 m wide, sill 32.3, spring 34.0, head 35.5) with green multi-light sash (`MAT_SashGreen`, not `MAT_WindowFrameGreen` because src/heroes/conventions.ts glazingRole() treats any name with "window" as open glazing) and cast-stone sills. Light string course 36.50–36.60 (`MAT_CastStone`), dark-brown frieze 36.60–37.40 (`MAT_BrickBrown`), and a green tile eave 37.45–37.88, w −0.05…0.85, with cresting (`MAT_GreenTile`), wrapping the SW and SE corners. Massing: the M_HallS ridge stops 0.6 m short of the south wall (`HIP`), so the gable end is a membrane hip behind the eave. The west corner (`F_W_HallLow_*`, 2 windows) and the east wall v −397.6…−340.4 (new `F_E_Skibo_*`, 11 windows; the one at u 4.0 is skipped because grade 32.7 is above the sill) get the same treatment. Both are flagged as unverified in NOTES.md, where M_HallS is now the Skibo Gymnasium. The pano is noted in NOTES.md only, because manifest sources never cite Google imagery. |
| 2 | Invented north-bar roof furniture | AHU, hatch and 5 caps deleted. The 4 hall-roof vents are deleted too: their lidar max is 37.90 over the 37.82 roof. Units placed from 0.5 m lidar clusters, which are smaller than the review's boxes: u 444.5–446.0 v −296…−295 (38.05), u 447.0–448.0 v −286…−285 (38.07), u 477.0–478.0 v −281.5…−280.5 (37.75), plus a vent at u 472.2 v −280.0 (37.75; the 4th missing unit at world (380, −396)). The stack u 478.5–480.0 v −296.5…−295.5 to 39.5 stands on a new massing block, `M_Penthouse` (u 477.9…481.4, v −298.2…−293.3, top 38.15). The lidar shows that 38.1–38.3 plateau north of the NE tooth, and the massing pass had left it at 36.6. |
| 3 | 5 opaque materials double-sided | `m.use_backface_culling = True` in the massing.py MATS loop. Only the 3 glass materials stay double-sided. |
| 4 | Dock doors through the canopy | One 3.4 m overhead door at v −315.4…−312.0 (grade 23.97, head 26.35 < canopy underside 26.6) and a 1.0 m personnel door at v −311.8…−310.8 (head grade + 2.2). `F_Dock_Fascia`: `MAT_WhiteMetal` on the canopy's three free edges, z 26.6–27.15. The east wall is split into `E_Skibo` and `E_Hall` (the new gym's relief, clerestories and dock). |
| 5 | North-bar parapets 0.3 m low | N_Bar, E_Bar, S_BarStep, E_BarArm and S_BarArm skins now rise to 36.95, with the coping to 37.07 and an inner return face over the roof. The N_Bar glass-corner opening reaches the parapet. `E_Tooth` got its missing end cap. |
| 6 | Fin and mullion coplanar end faces | `fins()` insets the end fins 0.06 m, everywhere. |
| 7 | North facade unverified | No change, still flagged in NOTES.md. |

**Verify after fixes** (`hero.mjs verify highmark_center`): roof_residual_median_abs 0.03, p95 0.141, bias −0.01;
iou_lidar 0.9219; iou_lidar_tolerant **0.9617** (was 0.9563; gate passes, no waiver); iou_osm 0.9229;
lidar-only > 1 m 258 (was 294); model-only > 1 m 0; model max 39.50 (the stack). `targets_missed` is still
`iou_lidar_tolerant 0.9617`: the tree crowns over the east and south walls and the Tech St planters, as above. The
invented AHU is gone from the worst cells. The residuals left are 0.7 m smear at unit edges and the internal steps.
**Stats:** 13,891 tris, 16 materials, glass naming ok, SIGN_1 ok, SHADOW 348 / 3,000, COLLIDER 9,544 / 16,000
(not collapsed).

**Export:** `hero.mjs export` + `pack --glass-id` → `public/models/highmark_center.glb`, 432.6 kB, 8 meshes, 16 primitives
(draw calls), 13,881 tris, 3 glazing primitives; pack.json ok. Only the 3 glass materials are `doubleSided`. Manifest
`data/heroes/highmark_center.json`: hideProcedural [] (the only overlapping outline, Park Mansions way/544174646, is a
separate building east of the hall), 3 viewpoints, 4 published sources.
