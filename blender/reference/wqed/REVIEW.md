# WQED (`wqed`, OSM way/544174673): independent fidelity review

Reviewer pass 3, 2026-12-04. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The review
renders and the Chrome session each held a `render-lock.mjs` slot (`wqed`), released afterwards.
Plan numbers are in grid G from NOTES.md (grid rotated +1.30 deg, u east, v north toward Fifth Ave; z = NAVD88 - 272).
Model: `WQED` in `blender/wqed.blend` (38 mesh objects, 16,266 tris, 7 materials), built by `src/massing.py` +
`src/facades.py`.

**CMU status:** not CMU. WQED Multimedia owns and runs the building (land leased from CMU). The manifest must carry
`cmu: false`.

Evidence used:
- `hero.mjs verify wqed` and `hero.mjs stats wqed`, re-run by me. The numbers match `hero/verify.json` and
  `hero/stats.json` exactly.
- The builder's `src/iou_cells.py`, re-run (144 lidar-only cells by its ring-only rule, 0 model-only), and my own DSM
  profiles over the roof (skylights, units, the SE roof strip, the NW raised roof).
- A world-space audit of all 38 objects: G bounds, materials, `cm_collide`, `text`, zero-area / smooth faces (none),
  non-manifold edges, lowest vertices against the bilinear DEM. Also a coplanar scan of face pairs from different
  objects or materials, a per-quad offset check of all 810 panel-joint quads against the wall behind them, and a
  sill-vs-grade check of every glazing quad.
- WORKBENCH renders in `renders/review/`: `top`, 8 obliques (`obl000`-`obl315`: camera looks toward that heading,
  75 m out, 55 m up), eye-level `front`, `entry`, `nw`, `wlot`, `notch1`, `notch3`, `sw`, `south`, `scourt`, `edrive`,
  `ne`, `se`, and `roof`, `roofn`. I also looked at the builder's `renders/facades/*`.
- Google imagery, viewed only and never saved:
  - satellite top-down at about 120 m;
  - 3D obliques from the S (heading 0), N (180), E (270) and W (90), zoomed on each elevation;
  - Street View Fifth Ave, Sep 2026, in front of the entrance walk (heading 190).

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.05 m, p95 0.27, bias -0.02, **0 model-only cells**. IoU 0.9574 passes the gate and misses the 0.97 target; I checked the explanation myself (Lidar metrics) and no lidar-only cell is building. |
| Massing | 4 | Google top-down and the 4 obliques agree on the plan: 4 W pavilions split by 3 open notches, the stepped E elevation with the two low blocks and the shaft, the Fifth Ave slot, the S court, penthouses and the 3 big dishes where the lidar puts them. Roof items the satellite clearly shows are missing (defect 4). |
| N facade (Fifth Ave) | 4 | Matches the Sep 2026 pano: blank studio box with the panel grid and the Q / WQED logo high near its E end, recessed two-storey entry with a balcony, stair tower above, NW pavilion with 3 rows of 4 windows. Off: the windows are too short and the piers too wide (defect 2). |
| W facade + notches | 4 | Google W oblique: pavilion W faces are blank, the notch back walls and side walls carry the bands, N3 holds the low glazed vestibule. Same band proportion issue as the N face. |
| S facade | 2 | The P-SW S face (4 bands of 4) is right, but **the SE block's S face is blank in Google 3D and the model gives it 5-wide window bands** (defect 1). |
| E facade | 4 | Blank precast steps, the shaft, coping bands, E11 door and E13 loading door. Google E oblique agrees on the blank faces and on a dark opening at the E11 foot; it is too coarse to confirm the E13 roll door (kept from the builder's 2020 panos). |
| Roofs | 3 | Membrane, parapet coping, penthouses with louvres and doors, units with grilles, paraboloid dishes with struts and feeds. Missing: 16 skylights, 2 small dishes, one unit and the SE roof's internal parapet; the long N-S penthouse reads light metal, not tan precast (defects 4, 7). |
| Ground contact | 4 | Massing to -2.59 (1.0-9.5 m under the DEM on the uphill sides), skins buried, doors and vestibule glazing start at or just under grade. One P-SW S window is 0.2-0.33 m into the ground (defect 3). |
| Model quality (web) | 4 | 16,266 / 60k tris, 7 materials, `MAT_GlassDark` the only glass. SHADOW 1,228 / 3,000, COLLIDER 12,262 / 16,000, `stats` ok. No zero-area or smooth faces. All 810 joint quads sit 5-13 mm proud of the wall behind them (none flush, buried or unbacked). The coplanar hits between different materials are all back-to-back or buried bottoms (Not defects). **Lettering rule: compliant.** `SIGN_1..4` are 12-tri box panels with `text` "Q" / "WQED", `cm_collide = 0`, no modelled letters. The sign panels float 2 cm off the wall (defect 6). |

## Lidar metrics

`hero.mjs verify wqed` (re-run 2026-12-04):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | <= 0.15, met |
| roof_residual_p95_abs | 0.27 m | <= 1.0, met |
| roof_bias_median | -0.02 m | |
| iou_lidar (raw) | 0.8777 | |
| iou_lidar_tolerant | 0.9574 | gate 0.95 met, target 0.97 missed (trees, see below) |
| iou_osm | 0.9285 | |
| cells lidar-only > 1 m | 134 | |
| cells model-only > 1 m | **0** | 0, met |
| model_max_z / dsm_max in footprint | 21.33 (DishS rim) / 26.53 (tree crown over the SE corner) | |

Independent check of the IoU explanation (`iou_cells.py`, which counts only the main, slot and E-block rings, so it
gives 144):
- The tall cells are trees: u 98-102, v 150-171 at z 17-32 over grade 5-7 (the SE-corner crown), u 86-93, v 150-153
  at 10-13 over grade 6.5-7 (S bank), u 101.8, v 165-171 at 11-12 (E edge). None of them is on the roof line.
- u 51.7-52.8, v 206.9-209.9 at z 3.5-3.8 is the N3 vestibule; it is modelled (`M_NotchVestibule`, top 3.85) and
  only the helper script leaves it out.
- u 49.8-56.8, v 167.8 at about 4.5 is DSM smear into notch N1 (no raw points), as NOTES says.
- Two cells at u 89.4, v 191-192 (z 6.0-6.3 over grade 3.2), just E of `M_EastShaft`, are unexplained: a small
  canopy, duct or shrub. Not worth modelling without a ground view.
- Worst roof cells are small: `M_RaisedRoofNW` E edge (u 57.8, v 210.8) model 15.62 vs lidar 14.33, a half-cell edge
  effect (DSM shows the raised part ending at u 57.3-57.8); u 51-54, v 201-204 lidar 15.2 vs 14.3 is an unmodelled unit
  (defect 4); u 90-91, v 157-169 lidar 14.5-15.2 is the internal parapet and a box on the SE roof (defect 4).
- **The recommended waiver text in NOTES.md is accurate.** It is not needed while the gate passes.

## Prioritized defects

### HIGH

**1. The SE block's S face has window bands; the real face is blank precast.**
- **Where:** `F_SkinS`, `F_GlassS`, `D_Frames` on ring edge 4 (S face v 154.65, u 64.6-80.0), set by
  `WIN_EDGES = {..., 4: (0.0, 15.4), ...}` in `facades.py` (line ~287). The model shows 5 windows per row on the 10.8
  and 7.3 floors and 2 on the 3.8 floor (`renders/review/south.png`, `scourt.png`, right of the court).
- **Evidence:** the Google 3D oblique from the S (heading 0), zoomed on the S elevation, shows the SE block's S face as
  a plain tan wall from the S court to the E end over the two top storeys (the lower storeys are behind the trees). The
  P-SW S face beside it shows its 4 x 4 bands clearly in the same view, so they are not just hidden. The only openings
  are two small dark windows stacked at the far E end (about u 90.5-92, upper two storeys). The facade pass took the
  bands from the massing pass's aerial note, which most likely read the P-SW face.
- **Fix:**
  - Drop edge 4 from `WIN_EDGES`, so it is a blank face with the panel grid like the other blank faces.
  - Optionally add two small windows (about 1.2 x 1.2 m) at u 90.5-91.7 on the 7.3 and 10.8 floors (sills about 8.3 and
    11.8), with the usual 0.22 m reveal. Low confidence on the exact size.
  - About -60 tris net. Re-render `south` to check.

### MEDIUM

**2. Office windows are too short and the piers too wide (every windowed face).**
- **Where:** `SILL, HEAD = 0.95, 2.65` and `END_PIER, PIER = 0.75, 0.55` in `facades.py` (lines ~60-61), used by
  `window_layout` / the band loop for all 141 windows (`F_Glass*`, `D_Frames`, `F_Skin*`). Most visible on the NW
  pavilion's Fifth Ave face (u 48.06-60.5, v 225.20; world about (51, 226)).
- **Evidence:** the Sep 2026 pano, square-on to the NW pavilion: windows are about 60% of the floor-to-floor height and
  the spandrel bands about 40% (window about 2.0-2.1 m, spandrel about 1.4-1.5 m on a 3.5 m floor). The model is
  1.70 / 1.80, so it reads as a punched wall with square-ish openings, not the strong horizontal bands of the real
  building (`renders/review/front.png` vs the pano). Piers between windows are about 0.35-0.4 m; the model has 0.55 m.
- **Fix:** `SILL, HEAD = 0.75, 2.80` and `PIER = 0.40` (keep `END_PIER` 0.75). Re-check the grade-drop rule afterwards
  (lower sills drop a few more ground-row windows on the sloping S and W sides, which is right). No tri change.

### LOW

**3. One P-SW S-face window is partly in the ground.**
- **Where:** `F_GlassS` quad centred at G(56.11, 154.87), floor 0.30 row, sill 1.25. The bilinear DEM at its bottom
  corner is 0.33 m above the sill at the face and 0.22 m at 0.5 m out.
- **Fix:** in the window loop, test the sill against the bilinear DEM at both window corners at t = 0 and t = +0.5
  (not the rounded-cell grade), and drop the window when it is less than 0.25 m above. Or just drop this one.

**4. Roof items visible in the satellite top-down and the obliques are not modelled.**
- 16 skylights on the SE block in two clusters of 2 rows x 4: u about 72-83, v 160-162.5 and v 172-174.5, each about
  1.0 x 1.0 m, curb top about 14.8 (DSM 14.8 on those cells). Light glazed tops, so `MAT_SkylightGlass` or reuse
  `MAT_GlassDark` with a light frame. About 16 x 10 tris.
- 2 small dishes (about 1.5 m) near the S parapet at about (u 72, v 158) and (u 86.5, v 159); same paraboloid helper,
  `r` about 0.75.
- A rooftop unit on the P-W3 pavilion at u 51-54, v 201-204, top about 15.2 (DSM), `MAT_MetalPanel`.
- An internal parapet on the SE roof at u about 90, v 154.65-173.9, top about 14.55, and a box at u 94-96, v 161-169,
  top about 14.9, which split off the E strip of the SE block in the top-down.
- **Fix:** add them in the roofs section of `facades.py` (`ROOFD` / `ROOFX`, collide on). About +350 tris in all.

**5. The slot balcony has a pipe rail; the 2026 pano shows a light solid (glass or panel) balustrade.**
- **Where:** `D_Frames` posts and rails at v 225.08-225.13, z 7.30-8.38, u 60.55-64.45 (`facades.py` lines ~400-404).
- **Fix:** keep the top rail, replace the mid rail and posts with one light panel (`MAT_GlassRail` if glass, else
  `MAT_PrecastTan`) from z 7.40 to 8.30, 0.02 m thick.

**6. The sign panels float 2 cm off the wall.**
- **Where:** `SIGN_1` / `SIGN_2` back faces at v 225.22 (wall at 225.20); `SIGN_3` / `SIGN_4` back faces at u 48.04
  (wall at 48.06). At a grazing angle a 2 cm sky-coloured slit shows round the logo.
- **Fix:** move each back face to 1 cm proud (clear of the 8 mm joints): v 225.21 and u 48.05.

**7. The long N-S penthouse reads light metal from above; the model makes it tan precast.**
- **Where:** `M_PenthouseMidE` (u 65.5-68.7, v 195.6-206.0, top 17.58) and the run of light housings N of it.
- **Evidence:** top-down satellite and the N and W obliques: a light grey / white segmented housing.
- **Fix:** give `M_PenthouseMidE` `MAT_MetalPanel` (or the shared light metal used on the other units). No tri change.

**8. (integrate step, not a model change) Sign colours.** The real logo is a blue "Q" roundel over a blue "WQED"
wordmark on the tan wall. As NOTES says, the integrate step should add `heroes.wqed.SIGN_1..4` to `data/signs.json`
(`font: sans-bold`, colour about `#1f4e9c`, `background: none`, `effect: raised`). The lane must not edit it.

## Not defects (checked)

- The coplanar scan's large "opposite-facing" overlaps (`M_Main` vs `F_Skin*`, `F_Skin*` vs `D_Frames`, skins
  against each other at the mitres) are back-to-back faces inside the wall. The "same-facing" ones are buried bottoms
  at z -2.59, skin tops under the parapet at 14.20, or same-material faces inside the parapet (`M_Parapet` vs
  `M_PenthouseS` at v 157.4; `M_UnitP6` vs `M_Main` at u 69.2, z 14.2-14.3). None of them can be seen.
- Joints: all 810 quads are backed by a wall and sit 5-13 mm proud of it (8 mm nominal); none is flush or buried.
- `F_GlassN` at the slot (sill 3.90) and the N3 vestibule glazing (`F_GlassN` / `F_GlassW`, sill 0.71-0.76) start
  0.04-0.13 m under grade on purpose: they are doors and storefront down to the floor.
- The NW pavilion's Fifth Ave face: 3 rows of 4 is right. The pano shows no separate ground storey under them.
- `M_RaisedRoofNW` extent: the DSM shows it at u 55.0-57.5, v 207-212.5, top 15.6-15.9; the model is within a half
  cell.
- Logos: studio box N face near the E end (pano 2026 and the N oblique) and the NW pavilion W face near its N corner
  (builder's 2016 / 2022 views). The studio box E face is blank in the E oblique, as the facade pass found.
- `top.png` renders with S at the top (the camera's up vector), not a model issue.

## Open questions

- The size and exact position of the two small windows at the E end of the SE block's S face (defect 1).
- The S court: the S oblique suggests a stair with tall slot windows in the court; the model has one steel door.
  There is no ground view of it.
- The E13 loading door and the 3 m object E of `M_EastShaft` (u 89.4, v 191-192): only the builder's 2020 panos show
  the door; the Google E oblique is too coarse.

## Fixes after review (export pass, 2026-12-04)

All in `src/facades.py` (re-runnable; the pre-fix script is kept as `src/facades_prereview.py.bak`). Re-run with
`blender -b blender/wqed.blend --python blender/reference/wqed/src/facades.py`.

1. **(high) SE block S face:** edge 4 is out of `WIN_EDGES`. It is now blank precast with the panel grid, apart from
   two small stacked windows (1.2 x 1.2 m) at u 90.5-91.7, sills 8.30 and 11.80, set 0.22 m back (`SMALL_WIN`). Their
   size is low-confidence. The skin is cut in bands around them, and the joint grid stops 8 cm short of them
   (`joints(..., holes=)`).
2. **(medium) Window proportions:** `SILL, HEAD = 0.75, 2.80` (2.05 m windows over 1.45 m spandrels) and `PIER = 0.40`,
   with `END_PIER` still 0.75. There are now 128 windows: the old 141, minus the 12 on edge 4, plus the 2 small ones,
   minus 3 dropped by the stricter grade rule.
3. **(low) Window partly in the ground:** the grade-drop rule also tests the bilinear DEM at both window corners, at
   t = 0 and t = +0.5, and drops a window whose sill is less than 0.25 m above it. The P-SW ground-row window at
   G(56.1, 154.9) is gone. An audit of every `F_Glass*` bottom against the bilinear DEM leaves only the slot doors
   and the N3 vestibule storefront, which reach the floor on purpose.
4. **(low) Roof items:** 16 skylights (two clusters of 2 x 4, 1 m metal curbs to 14.62, `MAT_GlassDark` tops to
   14.80); 2 small dishes (r 0.75, same aim as the big ones, posts and feed arm) at (72, 158) and (86.5, 159); a
   rooftop unit at u 51-54, v 201-204, top 15.2; the SE internal parapet at u 89.85-90.15, v 155.0-173.55, top 14.55;
   and a box at u 94-95.79, v 161-169, top 14.90. All collide.
5. **(low) Balcony rail:** the posts and the mid rail are gone. The top rail stays, over a 0.02 m light precast-tan
   balustrade panel from z 7.40 to 8.30. MAT_PrecastTan rather than MAT_GlassRail, which keeps the glb at 7
   materials and 7 draws.
6. **(low) Sign gap:** the SIGN_1..4 back faces are now 1 cm proud of the wall (v 225.21, u 48.05) and still clear
   the 8 mm joints.
7. **(low) Penthouse material:** `M_PenthouseMidE` uses `MAT_MetalPanel` on every slot, and its coping band is metal too.
8. **(integrate)** The sign style is recorded in the manifest note for the integrate step. data/signs.json was not
   touched.

Box UVs are re-projected on every mesh (40 meshes, 1 unit = 1 m).
Check renders (EEVEE, render lock held): `renders/export/south.png`, `front.png`, `entry.png`, `roof.png`.

**After the fixes:**
- `hero.mjs verify`: IoU tolerant 0.9577 (gate passed, target 0.97 missed for the tree and DSM-smear reasons above),
  roof median 0.05 m, p95 0.25 m, model-only cells 0.
- `hero.mjs stats`: ok, 15,916 tris, 7 materials, SHADOW 1,420 / 3,000, COLLIDER 12,000 / 16,000, not collapsed.
- Pack (`--glass-id`): `public/models/wqed.glb`, 475.7 kB, 7 meshes / 7 primitives, 15,868 tris, `ok: true`.
