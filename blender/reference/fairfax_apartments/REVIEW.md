# Fairfax Apartments: independent fidelity review

Reviewer pass 3, 2026-12-03 (redone after the queue reorder). I did not build this model and changed nothing in it: the
.blend was never saved. Probes ran in Blender `-b` with no `save_mainfile`: `renders/review/audit.py` (object audit,
massing closure, buried glass, coplanar scan, lidar-only classification → `audit.txt`, `lidar_only.json`),
`renders/review/door_probe.py` (low glazing against the DEM) and `renders/review/multi.py` (renders). The one Chrome
session held a `render-lock.mjs` slot (owner `fairfax_apartments`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+5.55°):
`u = x cos + y sin` (east along Fifth Ave), `v = −x sin + y cos` (north; the Fifth Ave face is high v). Model:
`FAIRFAX_APARTMENTS` in `blender/fairfax_apartments.blend` (88 mesh objects, 42,168 tris, 8 materials, no `SIGN_`),
built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify fairfax_apartments --accept-iou "<existing reason>"` and `hero.mjs stats fairfax_apartments`, re-run
  2026-12-03: identical to the facade pass.
- `_pts.npy` (ref.json points): a 0.5 m max-z grid over the annex-entry pavilion, u −173.5…−168.5, v 228.5…235.
- WORKBENCH renders in `renders/review/` (REF hidden except terrain): `top`, `obl000`…`obl315`, `roof`, eye level
  `n_street`, `n_pano`, `entrance`, `base_w`, `nw`, `ne`, `w_end`, `annex_n`, `annex_e`, `court`, `fireesc`, `sw`, `se`.
  (`lightcourt` is mis-aimed: from u −176, v 240 it looks at the bar's N face, because the bar closes the light court
  on the Fifth Ave side.)
- Google Street View, viewed only, nothing saved or traced:
  - Fifth Ave, Sep 2026, pano `GXSruw2IVyYRTLgaJ_wUKg`: heading 174 (fov 90, plus zooms on the entrance and the
    upper floors) and heading 190 (pitch 45, the centre stack to the roof).
  - Fifth Ave E of the building, Sep 2026, pano `ikAouDoT0vgJi8JJNb9FkQ` (40.44705, −79.94759), heading 200, fov 70:
    the annex front, its entrance and the NE corner, square-on enough to count openings. Also pano `hW__d8…`, heading 140.
  - Fifth Ave W of the building, Nov 2020, pano `0bbbyNV8…` (40.44695, −79.94853), heading 125: the NW corner bay and
    the W end face.
  - Zebina Way / Henry St, Nov 2020, pano `xbjQq08J…` (40.44625, −79.94826), heading 0, pitch 25: **the S end faces of
    both wings**, which no earlier pass had seen at street level.
- Google Maps 3D: obliques looking S (from Fifth Ave), N (from Henry St), W (from the annex lot) and NE (over PNC Bank).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.04 m, p95 0.22 m, bias −0.03, 0 model-only cells, `model_max_z` 40.32 vs DSM 40.41. The plan (bar 61.04 × 14.93 m, wings 15.02 m wide to v ≈ 185, annex 11.64 × 37.56 m) sits on the lidar edges. Tolerant IoU 0.9255 misses the 0.95 gate; the waiver holds (classification below). |
| Massing | 4 | U-plan bar + wings, penthouses W (L-shaped) and E, stair bulkheads, chimney, hatches and units all match the obliques in position and height. The shaped gables are where the Fifth Ave oblique has them. One error: `M_AnnexEntry` is a shrub, not a building (defect 1). |
| N (Fifth Ave) elevation | 4 | Square-on pano: 9 storeys; plinth with basement grilles; ground windows, diamond spandrel panels and 2nd-floor windows in limestone frames; stringcourse; quoined piers; the 3-light centre stack with shield panels; slits beside the stack; lobby glazing and doors at ±6.56 / ±8.86; lanterns and plaques at ±3.31 / ±7.92. All line up with `n_pano.png`. Wrong: the cartouche height (defect 4) and the sash pattern (defect 5). |
| Bar end faces (W/E) | 4 | NW pano: the corner bay (pairs in limestone frames on floors 1–2, diamond panels), the corner quoins, the stringcourse, plain brick end face with few openings. All as `nw.png`. |
| Wings, courtyard and rear | 2 | Henry St pano + the N-looking oblique: the steel fire escapes are on the **S end faces** of both wings, centred, with a ground-floor door under each, and pair / centre opening / pair on every floor. The model puts them mid-way along the courtyard faces and gives the S faces 4 plain pairs (defect 2). The obliques that see the courtyard faces show no fire escape there. |
| Annex | 2 | The annex front is buff masonry on the ground storey with a dark hipped standing-seam canopy, then red brick with **two window pairs and a round oculus** per upper floor. The model has 4 evenly spaced single windows on every floor, all brick, and a flat strip canopy (defect 3). Plan, height and the door position (u ≈ −166) are right. |
| Entrances | 4 | Main door: a 3.0 m Tudor arch with clustered colonnettes, glazed bronze double doors, a step, lanterns and plaques. It reads correctly. The arch curve is rounder than the real flat four-centred arch (defect 6). Lobby doors and tall glazing sit on grade (door probe: gaps 0.03–0.26 m). The annex entry door is right; the "entry pavilion" door is invented (defect 1). |
| Roofs | 4 | Membrane at 35.56 on the points; parapet ring 36.73 with limestone coping; penthouses, bulkheads, chimney with cap, skylight and vents. All in the obliques. Gable outlines were not checked closer than the Fifth Ave oblique allows. |
| Ground contact | 5 | `audit.py` BURIED list is empty. The skins run 0.17–2.4 m below the DEM, so nothing floats, including along the SE fall of the site. Doors and lobby glazing start 0.03–0.26 m above grade. W end ground windows sit 0.55 m over the ramp grade. |
| Model quality (web) | 4 | 42,168 / 60k tris; 8 materials with shared names; `MAT_GlassDark` is the only glass (double-sided), opaque materials back-face culled; SHADOW 780 / 3,000, COLLIDER 14,374 / 16,000; every massing volume closed except `M_Gables` (48 non-manifold edges, harmless: the shadow builder takes it planar); all `WINDOW_DETAIL` / `ROOF_DETAIL` objects have `cm_collide = 0`. Thin offsets will shimmer at range (defect 7). |
| Signage | 5 | Correct to have no `SIGN_`: there is no building name on the front, and the bronze and red plaques are unreadable at pano resolution. |

## Lidar metrics

`hero.mjs verify fairfax_apartments` (re-run 2026-12-03, unchanged):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.22 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| iou_lidar (raw) | 0.8457 | |
| iou_lidar_tolerant | **0.9255** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| cells lidar-only > 1 m | 183 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 40.32 / 40.41 | |

The worst roof cells (DSM 36.2–36.9 over the 35.56 membrane at (−207, 183), (−232, 195…197), (−226…−222, 209…210),
(−196…−195, 209…210)) are parapet-edge smear (parapet top 36.73) and courtyard-tree crowns leaning over the wing
parapets. They are not roof errors.

My classification of the 183 lidar-only cells (`audit.py`, same masks as verify): 133 multi-return (trees), 22 DSM-only
with no points (crown edges), 12 crown tops > 14 m over grade, 11 "solid" > 4 m. Of the 11, 3 are PNC Bank's roof
(u −237.4, z 13.66) and 8 are sparse 1–8-point hits at 9–14 m over grade in the courtyard and S of the wings, which
are the courtyard tree. Then 3 low cells: 2 at u −234…−232, v 215.5 (a ~3.2 m object in the PNC nook W of the bar)
and 1 in the courtyard. Finally 2 DSM-only cells inside the OSM outline at u −178.7, v 208–210 (3.1–3.3 m over
grade, no points), in the light court between the E wing and `M_CourtLinkN`. None is a missing part of the Fairfax.
The waiver reason stands. After defect 1 removes `M_AnnexEntry`, about 10 more ring cells (the shrub dome) will become
lidar-only, so add "the ~3 m round shrub at the bar's NE corner (u −173…−169.5, v 231.5…234.5)" to the reason.

## Prioritized defects

### HIGH

**1. `M_AnnexEntry` (the one-storey "annex entry pavilion") is a shrub; the real building has nothing there.**
- **Where:** `M_AnnexEntry` (MASSING) u −172.52…−169.70, v 229.4…234.6, top 9.20; its skins `F_AnnexEntry_N2_skin`,
  `_E1_skin`, `_S0_skin`, `_W3_skin`; the glazed door and canopy at u −171.11 in `F_AnnexEntry_N2_detail`.
  `massing.py` builds it (NOTES "Annex ... M_AnnexEntry"). `facades.py` lines ~727–731 add the door and canopy. Renders
  `annex_n.png`, `ne.png`, `obl180.png`.
- **Evidence:**
  - Street View pano `ikAouDoT…`, heading 200, square-on to this corner. Between the annex front and the Fairfax E
    end, at the sidewalk, stand a **round clipped shrub about 3 m tall** and, against the annex's W end, a
    light-grey box about 1.5 m tall (a utility / transformer cabinet). There is no brick pavilion, door or canopy. Pano
    `hW__d8…`, heading 140, shows the same shrub against the Fairfax's NE corner.
  - Lidar 0.5 m max-z grid: the returns form a **dome**, 9.53 at the centre (u −171.5, v 232.5) falling to
    8.4–8.6 at the rim, over about u −173…−169.5, v 231.5…234.5. That is a 3 m shrub over grade 6.45, not a flat
    roof. The cabinet shows as z ≈ 8.0 at u −172.5…−171.5, v 229.0. The annex canopy is a separate strip of returns,
    9.2–9.9, at v 229.5…230.0.
- **Fix:**
  - Delete `M_AnnexEntry` in `massing.py` and its door and canopy in `facades.py` (the `wall("AnnexEntry", ...)` block).
  - The 1.7 m slot between the bar E end (u −172.52) and the annex W face (u −170.78) is then open to Fifth Ave. Make
    sure `F_Main_E7_skin` (bar E end, v 220.9…234.1) and `F_Annex_W3_skin` get their walls in that stretch: the clip
    against the pavilion will no longer remove them.
  - Optional: an un-collided box `ROOF_DETAIL`-style cabinet, 0.9 × 0.6 × 1.5 m, `MAT_MetalPanel`, at
    u −172.2…−171.3, v 229.5…230.1, `cm_collide = 0`.
  - Leave the shrub to the landscape pass (note 9). Re-run verify, re-count the lidar-only cells and extend the waiver
    as above.

**2. The fire escapes are on the wrong faces, and the wing S end faces have the wrong layout.**
- **Where:** `facades.py` lines ~789–808. The fire-escape loop puts them on `("Main", "E", MS["WW1"], 205.5)` (W wing
  courtyard face, u −211.12, `F_Main_E1_detail`) and `("Main", "W", MS["EW0"], 205.5)` (E wing courtyard face,
  u −195.02, `F_Main_W3_detail`). The wing S end faces `F_Main_S0_skin` (W wing, v 185.12, u −226.14…−211.12) and
  `F_Main_S4_skin` (E wing, v 185.04, u −195.02…−180.00) get the generic `auto_windows` (4 pairs per floor). Renders
  `court.png`, `fireesc.png`, `sw.png`, `se.png`.
- **Evidence:**
  - Henry St / Zebina Way pano `xbjQq08J…` (Nov 2020), heading 0: each wing's S end face carries one black steel
    fire escape, **centred on the face**, with platforms at every floor from the 2nd to the 9th, zig-zag stairs, and a
    door at grade under it on the W wing. Each floor reads **pair | one opening behind the platforms | pair**.
  - The Google 3D oblique looking N from Henry St shows the same on both wings.
  - The obliques looking W (W wing courtyard face) and NE (E wing courtyard face) show plain window grids and no
    fire escape.
- **Fix:**
  - In the fire-escape loop, use `("Main", "S", <W wing S line 185.12>, vc=-218.63)` and
    `("Main", "S", <E wing S line 185.04>, vc=-187.51)`. Keep the platform width 4.8 m, depth 0.85 m and
    `FLOOR_Z`. Drop the two courtyard entries.
  - Give those two faces their own branch before the generic pass: pairs centred at u c ± 4.6 (c = −218.63 /
    −187.51) on all rows, and one single opening (0.95 m) at u c on floors 2–9, sill at floor level, because it
    opens onto the platform.
  - Add a ground-floor door (1.0 × 2.3 m, `door()`) at u c on the W wing S face, and the same on the E wing if its
    grade allows; the E wing's grade is 5.1–6.0.
  - Keep `cm_collide = 0` on the stairs (they are in `WINDOW_DETAIL`).
  - The courtyard faces keep the generic window rhythm.

### MEDIUM

**3. The annex front (Fifth Ave face) is a generic window grid; the real one has a stone base, a hipped canopy, two
pairs and an oculus.**
- **Where:** `F_Annex_N2_skin` / `F_Annex_N2_detail` (v 229.46, u −170.78…−159.14), `M_AnnexCanopy`
  (u −170.78…−163.4, z 8.75…9.10) and its fascia in `F_Roof_detail`. The generic `auto_windows(W, ROWS_AX, kind="single",
  spacing=2.7)` branch places 4 singles on rows 7.55 / 10.30 / 13.05. Render `annex_n.png`.
- **Evidence:** pano `ikAouDoT…`, heading 200 (zoomed):
  - **Ground storey:** buff stone / light block from grade to about 9.2, holding the glazed entrance (door + sidelight,
    u ≈ −166) and three windows W of it (u ≈ −170.3…−167.4), with one window E of it (u ≈ −162).
  - **Floors 2 and 3:** red brick, a **window pair** (two-light, about 1.6 m wide) near each end, about u −168.2 and
    −161.8, and a **round oculus** (about 0.6 m) on the centre line (u ≈ −164.96) on both floors.
  - **Top floor:** recessed horizontal brick banding.
  - **Canopy:** a **dark standing-seam hipped canopy**, from just W of the annex corner (u ≈ −171.5) to
    u ≈ −165, top ≈ 9.8 (lidar 9.2–9.9 at v 229.5–230.0). It is not a thin flat strip.
- **Fix:**
  - Give `Annex N` its own branch:
    - The ground storey takes `MAT_Limestone` up to 9.20 (an `m_of` rule on that face), with the door at −166.5 kept
      and three singles at u −170.0 / −169.0 / −168.0 (or one 2.4 m glazed band) plus one at −162.0.
    - Floors 2–3 get pairs at u −168.2 and −161.8 (`pair`, `muntins=False`).
    - Each of those floors gets an oculus at u −164.96: an octagonal or 12-sided `MAT_GlassDark` disc with a
      `MAT_Limestone` ring, radius 0.30, centre z ≈ 11.0 / 13.6.
  - Replace the flat `M_AnnexCanopy` with a hipped canopy: a low pyramid-roofed box u −171.5…−165.0, v 229.46…230.9,
    eaves 9.0, ridge 9.8, `MAT_DarkBronze`. Keep it in MASSING only if it should cast a shadow; otherwise put it in
    `ROOF_DETAIL` with `cm_collide = 0`.

**4. The carved cartouche over the main entrance is one storey too low.**
- **Where:** `F_Main_N8_skin`, the cartouche box and shield at u −203.04, z 10.92…11.87 (`facades.py` ~line 690:
  `zc0 = EAP + SUR_W + 0.40`). That is between the hood mould and the 2nd-floor triple window. Render `entrance.png`,
  `n_pano.png`.
- **Evidence:** pano `GXSruw2…`, heading 174 (zoomed on the entrance) and heading 190 (pitch 45). The 2nd-floor
  triple window sits directly over the arch's hood mould. The carved coat of arms (shield with scrolls, about 1.3 m
  wide) is **above** that window, breaking through the stringcourse at the base of the 3rd floor, with small stone
  corbels either side.
- **Fix:** set `zc0 = 13.80` (R_2 top 13.75 + 0.05), so the cartouche spans about 13.80–14.85 and projects 0.20 m
  (proud of the stringcourse's 0.07). Leave the hood mould where it is. Optionally widen the cartouche to 1.3 m.

### LOW

**5. Sash pattern: the real front windows are 6-over-1, the model has 6-over-6.**
- **Where:** `sash()` in `facades.py` (~line 437), `muntins=True` on the front, the bar end faces and the NW/NE bays.
- **Evidence:** pano `GXSruw2…`, heading 174, zoomed on floors 2–5. The upper sash of every double-hung window shows a
  3 × 2 grid of lights and the lower sash is a single pane.
- **Fix:** in `sash()`, draw the vertical muntins only from `zm` to `zh - fw` and the horizontal muntin only at
  `(zm + zh) / 2`. Drop the one at `(za + zm) / 2`. This also saves about 1.5k tris.

**6. The entrance arch is rounder than the real flat four-centred (Tudor) arch.**
- **Where:** `arch_z()` (exponent 2.2, springing 9.45, apex 10.10) and the arch ring faces, u −204.54…−201.54.
- **Evidence:** the same entrance zoom. The arch rises steeply from the capitals for about 0.25 m, then runs almost
  straight and flat to a slight point at the apex, under a square label mould with carved spandrels. The model's
  curve reads as a segmental ellipse (`entrance.png`).
- **Fix:** use a four-centred profile:
  `z = ESP + 0.30 * min(1, (EH - |x|) / 0.30) ** 0.5` for |x| > EH − 0.30, and
  `z = ESP + 0.30 + (EAP - ESP - 0.30) * (1 - |x| / (EH - 0.30))` inside that, which gives a shallow point at the apex.

**7. Detail planes 4–5 mm off the wall will shimmer at range.**
- **Where:** from `audit.txt`:
  - AC sleeve grilles `W.db.rect_w(..., OFF + 0.004, ...)` (`window()`, ~line 483): 84 hits on `F_Main_N8_detail`,
    27 on each courtyard face.
  - Basement grilles at `OFF + 0.004` (~line 625).
  - Sill-box tops 5 mm over the reveal bottom (`window()`: `za + 0.005`), which `audit.txt` lists as `Limestone`
    against `BrickBrown` at z 8.1 / 15.1 and so on.
- **Fix:** raise the grilles to `OFF + 0.015` and the sill tops to `za + 0.015`. A 4 mm gap is below the depth
  precision of the runtime's shadow and main passes at 40–80 m.

**8. The light-court blocks (`M_CourtLinkS` / `M_CourtLinkN`) are still unidentified.**
- **Where:** u −176.8…−173.4, v 201.1…215.4, tops 7.58 / 7.85 (brown brick skins).
- **Evidence:** the bar closes the light court on Fifth Ave and no pano reaches it. The N-looking oblique shows a
  low, light-roofed object in the court at that position, so a structure is there; its use and material are unknown.
  The DSM-only cells at u −178.7, v 208–210 (3.1–3.3 m over grade) sit between it and the E wing and may be a
  canopy or a covered walk joining them.
- **Fix:** none required. Keep them as they are.

**9. Site items (landscape / integration, not this hero):**
- The ~3 m round shrub at u −173…−169.5, v 231.5…234.5 (after defect 1) and the lawn and beds in front of the annex.
- The courtyard tree (crown to z ≈ 29) and the trees W/S of the W wing and S of the E wing. `tree_hero_clash.py`
  must keep the courtyard tree: its trunk is in the open courtyard, not under the model.
- The ramp, railing and low wall along the bar's W end (NW pano), and the Fifth Ave street trees and lamp posts.

## Notes for the export lane

- Fix order:
  1. Defect 1 (`massing.py` + `facades.py`).
  2. Defect 2 (`facades.py`).
  3. Defects 3 and 4.
  4. Optionally 5–7.
  5. Re-run `facades.py`: it re-execs `massing.py`, rebuilds and saves.
  6. Re-run `hero.mjs verify --accept-iou` with the waiver reason extended for the shrub cells (defect 1). Expect a
     small IoU drop: the shrub's ~10 cells become lidar-only.
  7. `stats`, `export`, `pack`, then `manifest --hide way/172944551` (the annex is part of the Fairfax, per NOTES).
  8. Re-run `renders/review/audit.py`: BURIED must stay empty, the massing closed, and the coplanar list shorter.
- Keep the roof, the gables and the Fifth Ave bay rhythm as they are.
- Lettering: there is still no legible wording, so keep zero `SIGN_` panels. If a later pass reads the plaques, use a
  flat `SIGN_<n>` with `text` (the runtime draws real font glyphs), never stroked geometry.

## Fixes after review

Export lane, 2026-12-03. All the fixes are in `src/massing.py` and `src/facades.py`, which are still re-runnable. I re-ran
`facades.py`: it re-execs massing, rebuilds and saves. Check renders are in `renders/fixes/` (`annex_n`, `ne`,
`entrance`, `n_pano`, `sw`, `se`), and the audit re-run is in `renders/review/audit_after_fix.txt`.

| # | Defect | Fix |
|---|---|---|
| 1 | `M_AnnexEntry` was a shrub | Removed from `LOW_BOXES`, together with its door and canopy block in `facades.py`. The bar E end (`F_Main_E7_skin`) and the annex W face now fill the open slot down to grade, and the E end gets its ground-floor windows. I added a grey utility cabinet (0.9 × 0.6 × 1.5 m, `MAT_MetalPanel`, in `F_Roof_detail`, `cm_collide = 0`) at u −172.2…−171.3, v 229.5…230.1. The shrub is left to landscape. |
| 2 | Fire escapes on the wrong faces | Both stacks now sit centred on the wing S end faces, at u −218.63 (`F_Main_S0`) and u −187.51 (`F_Main_S4`), with the same 4.8 m platforms at `FLOOR_Z`. The courtyard faces keep the generic window rhythm and have no fire escape. Each S face has its own branch: pairs at c ± 4.6 on every row, a 0.95 m opening at c on floors 2–9 with its sill 0.08 m over the platform level, and a 1.0 × 2.3 m glazed door at grade under each stack. |
| 3 | Annex front was a generic grid | The annex front has its own branch. A limestone ground storey runs to 9.20, with the door kept at −166.5, three narrow windows (0.75 m) at −170.0 / −169.0 / −168.0 and a single at −162.0. Floors 2–3 have 1.6 m pairs at −168.2 and −161.8 and a 12-sided glazed oculus (r 0.30, limestone ring 0.12 m proud) at −164.96, centred at z 11.05 / 13.70. The flat `M_AnnexCanopy` box is replaced by a closed hipped canopy (`MAT_DarkBronze`, still in MASSING, so it casts a shadow) running u −171.5…−165.0 out to v 230.9: top 9.80 at the wall, eaves 9.00, hipped ends, 0.15 m fascia. The old fascia in `F_Roof_detail` is gone. Not done: the recessed top-floor brick banding, which is too fine to read at the runtime's distances. |
| 4 | Cartouche one storey low | `zc0 = R_2 top + 0.05 = 13.80`. The cartouche is now 1.30 m wide and 1.05 m tall (13.80–14.85), projects 0.20 m with the shield face at 0.24, breaks through the stringcourse, and has a stone corbel each side. It replaces the centre shield panel of that interval. The hood mould is unchanged. |
| 5 | 6-over-6 sashes | `sash()` now draws 6-over-1: two vertical muntins in the upper sash only and one horizontal at `(zm + zh) / 2`. |
| 6 | Arch too round | `arch_z()` is now four-centred: a 0.30 m steep haunch (square-root rise) at each springing, then straight flanks to a shallow point at 10.10. The sample points are concentrated on the haunch. |
| 7 | 4–5 mm offsets | AC sleeve grilles and basement grilles are now at `OFF + 0.015`, and sill tops at `za + 0.015`. The audit's coplanar list went from 50 to 19 entries. The remaining 19 are same-material limestone stringcourse overlaps at the outside corners and hidden massing-internal faces. I also cleared a new canopy-soffit / window-head coplanar by setting the annex ground row top to 8.80. |
| 8 | Light-court blocks | No change, as the review recommended. |
| 9 | Site items | Left to landscape / `tree_hero_clash.py --hero fairfax_apartments --fix` at integration. Keep the courtyard tree, whose trunk is in the open court. |

The re-run checks:

- **Audit:** the BURIED list is empty, and every massing volume is closed, including the new `M_AnnexCanopy`. `M_Gables` has the same 48 non-manifold edges as before, which are harmless.
- **Verify** (`hero.mjs verify --accept-iou`, with the waiver extended for the shrub): roof median 0.04 m, p95 0.22 m, bias −0.03, tolerant IoU 0.9238 (was 0.9255), 183 → 187 lidar-only cells and 0 model-only cells. The 4 new lidar-only cells are the shrub dome (u −171.2…−170.2, v 232.6…234.6, 2.5–3.0 m over grade).
- **Stats:** 40,599 tris (was 42,168), 8 materials, 82 objects, SHADOW 772 and COLLIDER 14,040, neither collapsed.
- **Pack** (`--glass-id`): 919.8 kB, 8 meshes / 8 primitives, ok.
- **Manifest:** `--hide way/172944551`.
