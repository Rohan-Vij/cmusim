# Information Networking Institute (`ini`, OSM way/44156184): independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run: massing and facades were already built and verified). I reviewed the model
only and changed nothing in the model. The .blend was never saved: every probe and render ran from scratch scripts
outside the repo (Blender `-b`, no `save_mainfile`). The Blender render batch and the Chrome session each held a
`render-lock.mjs` slot and released it afterwards.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = 5.5°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `INI` in `blender/ini.blend` (43 mesh objects, 2,328 tris, 8 materials), built by `src/massing.py` and
`src/facades.py`.

Evidence used:
- `hero.mjs verify ini` (with the same `--accept-iou` reason) and `hero.mjs stats ini`, re-run by me. Both were
  identical to the facade pass.
- A world-space audit of every model object:
  - bounds in G, materials, custom properties (`cm_collide`, `text`) and triangle counts
  - bottom vertices against the DEM
  - closedness and signed volume of the massing (all 23 closed, all positive, so normals point outward)
  - a scan for coplanar same-facing overlaps (≤ 5 mm, normals within 3°) and back-to-back coincident faces
  - material flags (`use_backface_culling`)
- Lidar max-z grids (`src/zgrid.py`) along the NE part of the north wall, in the east gap, around the rooftop units
  and at the south tower front.
- Blender WORKBENCH renders, with REF hidden except the terrain:
  - top-down (ortho 48 m)
  - 8 obliques, every 45°, 70 m out, 50 m up, 35 mm, aimed at G (−202, 137)
  - eye-level views: Winthrop head-on from the Street View spot G (−197.8, 120.6), the Winthrop/Zebina corner
    (h 40 / 20), the roll-up door, the east windows, the entrance close-up, Zebina Way N and S, the Henry St lot
    (from the Street View spot G (−203.6, 178.6)), the Henry St entrance close-up, the NE alley in both directions,
    the east gap, and the roof from the SW
- Google Maps 3D (viewed only, nothing saved): top-down, oblique from the S (h 0), oblique from the N (h 180).
- Google Street View (viewed only, nothing saved):
  - 4625 Winthrop St, Nov 2024: h 355, pitched up (head-on at the tower), and h 320 (SW part, pipe, louvre,
    corner lettering)
  - Winthrop/Zebina corner, Nov 2024: h 25
  - Zebina Way, Nov 2020: h 140 and h 40 (west face, both directions)
  - 4618 Henry St lot, Nov 2024: h 183, zoomed (north side and Henry St entrance)

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.023 m, p95 0.222 m, bias −0.022, 0 model-only cells, model max 16.48. The raw tolerant IoU of 0.796 misses the 0.97 target. The waiver is justified: I re-checked the lidar-only cells and they are the abutting row houses (way/543159700), the rear neighbours (way/543159694 / 705), the building across Zebina Way and the 23–28 m tree crown over the NE corner. The worst residual cells are 1 m DSM smear in the gaps between the AHU boxes; the 0.5 m lidar grid has no returns there. The rear block's attribution (by elimination) and the east RTUs under the crown (±0.5 m) remain soft. |
| Massing | 4 | Google 3D top-down and the obliques from S and N match the model: the flat box with a continuous light coping, the round-fronted south tower east of centre rising about 2.2 m above the parapet, the half-round north tower, the lower flat rear block east of it, the dark mono-pitch annex west of it, and the rooftop AHU cluster west of the ridge with the six-fan hood. The south tower reads nearly semicircular in Street View, while the model uses r 1.9 on a 5.85 m front. The lidar row at v 124.0–124.5 (4.5 m wide) does not allow much more, so I accept it. |
| South facade (Winthrop St) | 4 | Street View head-on and h 320 / h 25 match closely. West of the tower: the 5.5 m and 8.6 m R2/R3 ribbons, the small window against the tower, the vent pipe with its elbow above the roll-up door, the louvre left of the pipe, the grey roll-up door, the red "ini" logo with the plaque below, and the sidelight + door + transom entrance against the tower. East of the tower: three stacked 3-lite ribbons. Also the tower lamp at about 7 m, the corner flood lamp and the "Carnegie Mellon University" lettering over the SW R3 window. Small street-level items are missing (defect 6). |
| West facade (Zebina Way) | 4 | Street View Nov 2020: two rows of four ribbon windows in deep reveals, a blank Winthrop level and a plain annex wall. The windows read as single large lites rather than 2 lites (defect 5). |
| North facade (Henry St lot) | 2 | The composition matches Street View from the lot: the R3 7 m window and the 1.15 m window over the dark annex roof, the CMU lettering above them, the roof guardrail, the half-round tower, and the rear block with its glass door pair, the window above it and the lamp. But the rear block's "ini" logo and "4616" signs are empty meshes (defect 1). The whole NE stretch of the main north wall has no stucco skin (defect 2). |
| East facade | 4 | A party wall against the row houses (4625–4627 Winthrop) and under the NE tree crown. Plain stucco with a coping lip is right for what can be seen. |
| Roofs | 4 | The membrane deck has two lidar planes (ridge u −201.94) and a parapet ring with metal coping. The AHU / fan boxes are at the lidar positions (checked cell by cell on the 0.5 m grid) and the annex has its standing-seam roof and gutter. The units are plain boxes: no six-fan hood detail and no white duct runs to the east units. Two RTU tops are coplanar and overlap (defect 4). |
| Ground contact | 5 | Every grade-bearing object reaches below the DEM: `M_Main` −1.1…−5.5, skins −0.3…−3.5, towers / annex / rear block −1.0…−1.9. The entrance threshold (2.86) is level with the sidewalk 1.5 m out (2.86) and the roll-up door bottom (2.96) is level with the apron. The Henry St door glass is 0.05 m into the DEM at the wall. |
| Model quality (web) | 3 | 2,328 / 60k tris, 8 materials (6 visual + 2 sign) with shared names. Glass naming is ok, all opaque materials cull back faces, and only `MAT_Glass` is double-sided. SHADOW 392 / 3,000, COLLIDER 1,730 / 16,000, massing closed and outward. But `SIGN_5` / `SIGN_6` have 0 polygons, which `hero.py stats` does not catch (defect 1). The NE north skin is missing (defect 2). The sign text would render near-white on white panels (defect 3). There is one coplanar top overlap (defect 4). Back-to-back coincident faces (`M_TowerN`/`M_RearBlockNE` 28.8 m², `M_TowerN`/`M_AnnexNW` 14.5 m², the annex/gutter and annex/N-skin contacts) are all internal, opposite-facing and culled, so no action is needed. |

## Lidar metrics

`hero.mjs verify ini --accept-iou "<reason from verify.json>"`, re-run 2026-12-02 (identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.023 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.222 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.022 m | |
| iou_lidar (raw) | 0.7273 | |
| iou_lidar_tolerant | **0.7961** | ≥ 0.97 ✘ (waived) |
| iou_osm | 0.8181 | |
| cells lidar-only > 1 m | 231 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 16.48 / 27.48 (tree) | |

`gate_missed` is [] and `targets_missed` is ["iou_lidar_tolerant 0.7961 (>= 0.97)"]. The miss comes from neighbours
and the tree, not from the model (see the Scale row; NOTES.md gives a masked IoU of 0.984). `hero.mjs stats`: ok.

## Prioritized defects

### HIGH

**1. `SIGN_5` ("ini" logo) and `SIGN_6` ("4616") at the Henry St entrance are empty meshes.**
- **Where:** `INI_FACADE_N` / `SIGN_5` (meant for G u −201.70…−200.50, v 152.30, z 9.20…10.45; world ≈ (−214.8, 132.3))
  and `SIGN_6` (u −202.40…−201.65, z 9.00…9.35; world ≈ (−215.7, 132.2)). Source: `facades.py`, the two `sign(...)`
  calls in the "rear block" section, lines 412–413.
- **Evidence:**
  - The audit dump shows both objects with 0 polygons, 0 vertices and `text` set.
  - The `Rear_N` wall runs east → west, so `sr(u) = RB_E − u` falls with u: `sr(-201.70) = 1.70 > sr(-200.50) = 0.50`.
    `MB.box` returns early when `u1 − u0 < 1e-4`, so nothing is built. `hero.py stats` only checks that `text`
    exists, so `signs.ok` is true.
  - The `henry_close` render shows no panels. Street View (4618 Henry St lot, Nov 2024, h 183 zoomed) shows the red
    "ini" logo at the east end of the rear block and "4616" just east of the glass door at about the door head.
  - The runtime would get two empty `SIGN_` nodes (or none, depending on the exporter) and draw no text.
- **Fix:** swap the arguments:
  `sign(w, sr(-200.50), sr(-201.70), zr + 2.35, zr + 3.60, "ini\n^Information\n^Networking\n^Institute", side="N")` and
  `sign(w, sr(-201.65), sr(-202.40), zr + 2.15, zr + 2.50, "4616", side="N")`. Re-run `facades.py` and check that
  both have 10 triangles. Suggestion for the integrate agent (shared file, not this lane): make `hero.py stats` flag a
  `SIGN_` object with 0 polygons.

### MEDIUM

**2. The NE part of the main north wall (u −200.00…−185.55) has no stucco skin.**
- **Where:** `F_Main_N_skin` (`INI_FACADE_N`), wall line v 148.45, u −200.00…−185.55, z ≈ 5.2…13.31; world centre
  ≈ (−206.1, 129.3). Source: `facades.py` line 391, `skin(w.mb, sn(-200.00), sn(M_E), zbE, ZPB, holes, ...)`.
- **Evidence:**
  - `Main_N` runs east → west, so `sn(-200.00) = 14.45` and `sn(M_E) = 0`. `skin()` gets `s0 > s1`: it emits no
    wall face and clips every hole away, so the R2/R3 window there gets no reveals.
  - The polygon dump of `F_Main_N_skin` east of u −200.5 holds only the two glass panes (v 148.19), their sills
    (to v 148.50) and the coping-lip end cap. No stucco face exists on v 148.45.
  - What shows instead is the `M_Main` core face, 0.30 m back at v 148.15. The `M_Parapet_N` underside overhangs it
    by 0.30 m, the glass sits 4 cm proud of the core with no reveal, and the metal sills stick out of the recessed
    face (renders `east_gap` and `ne_alley_w`).
  - This stretch faces a 1–2 m gap: the lidar has no returns at v 149.5–150.5, u −199…−192, and way/543159705 /
    543159694 start at v 151.1 / 151.6. So it is seen from the air, from the east gap and partly from the Henry St
    lot (a dark recessed band shows there in Street View).
- **Fix:** `skin(w.mb, sn(M_E), sn(-200.00), zbE, ZPB, holes, STUCCO, 0.0, -CORE)`.
  - `zbE` is taken at v 150. The DEM at the wall line is lower at the east end (5.56 at u −187 against 5.64 at
    v 150), so use `min(min(gzG(u, 148.6), gzG(u, 150.0)) for u in range(-200, -185)) - 0.4` to keep the skin
    buried.
  - Lidar and IoU do not change, because the skin is on the measured line.

**3. Sign wording would render as near-white letters on white panels on white stucco.**
- **Where:**
  - `SIGN_1` (S, u −202.65…−201.50, z 4.75…6.05)
  - `SIGN_3` (S, u −218.20…−213.60, z 12.18…12.75)
  - `SIGN_4` (N, u −218.40…−212.60, z 12.22…12.80)
  - after defect 1, `SIGN_5` / `SIGN_6`
  - all on `MAT_SignWhite` (0.88), with no entry in `data/signs.json`
- **Evidence:** `src/render/text.ts` uses `HERO_DEFAULT` (`colour #f2f2f2`, no background) unless `data/signs.json`
  has a style, and a style there applies even when the glb carries `text` extras (`heroSignText`). Street View
  (Winthrop head-on, h 320, Henry St lot) shows red letters: the "ini" logo is red with grey sub-lines, and the CMU
  wordmark is red serif.
- **Fix** (at integrate, since `data/signs.json` is shared): add `heroes.ini` with
  - `SIGN_1` / `SIGN_5`: `{ "font": "sans-bold", "colour": "#c41230", "background": "none", "align": "left" }`
  - `SIGN_3` / `SIGN_4`: `{ "font": "serif", "colour": "#c41230", "background": "none", "align": "center" }`
  - `SIGN_6`: `{ "font": "sans", "colour": "#4a4a4a", "background": "none" }`
  - sources: Street View Nov 2024, Winthrop St h 355 and the Henry St lot h 183

### LOW

**4. `M_RTU_A` and `M_RTU_B` tops are coplanar and overlap (z-fighting from above).**
- **Where:** `INI_MASSING`, both tops at z 15.38, overlap u −204.50…−204.00, v 133.50…134.00 (0.25 m²); world
  ≈ (−216.1, 113.6). Source: `massing.py` `ROOF`.
- **Fix:** start `M_RTU_B` at u −204.00 (`(-204.00, -202.00, 132.50, 134.00)`), or drop its top to 15.36. The
  lidar there is 15.3–15.4 either way. Re-run `massing.py` and then `facades.py`.

**5. The west-face (Zebina Way) ribbon windows read as single lites; the model splits each into 2.**
- **Where:** `F_Main_W_skin` / `F_Main_W_detail`, the eight windows v 128.80…147.90 (R2, R3); world ≈ (−231.3, 116.4)
  for the middle. Source: `facades.py` WEST, `window(w, holes, sv(v1), sv(v0), row, 2)`.
- **Evidence:** Street View Zebina Way, Nov 2020, h 40 / h 140: each near window is one large reflective pane in a
  dark frame with no centre mullion. This is a 1.5 m-range view, so confidence is moderate.
- **Fix:** `lites=1` for the west windows (−4 mullion boxes per window).

**6. Small street-level items are missing on Winthrop St** (optional; they matter only at eye level):
- the wall lamp left of the "ini" logo (u ≈ −202.9, z ≈ 5.0)
- the red fire-department connection below it (u ≈ −202.0, z ≈ 3.6)
- the grey conduit / meter at the SW corner on the west face (v ≈ 127, z 3.5…6)
- a silver exhaust fan in the planting bed east of the tower (u ≈ −192.5, v ≈ 125.3). It stands on the ground, so it
  may belong to landscaping rather than the hero.

Each is a box or two on `F_Main_S_detail` / `F_Main_W_detail` (`cm_collide = 0`).

## Notes for the export pass

- Fix defects 1 and 2 before export. Both are one-line argument swaps in `facades.py`. Then re-run `hero.mjs verify ini`
  with the same `--accept-iou` reason (metrics should not change) and `hero.mjs stats ini`. Expect +20 tris for the
  signs and about +30 for the NE skin.
- The rear block (`M_RearBlockNE`) is confirmed by Street View from the Henry St lot. Its north face holds the INI's
  Henry St entrance, the window above it, the "ini" logo and "4616", so the lidar attribution by elimination is
  right.
- The south tower radius (r 1.9) stays: the lidar caps it, and Street View only says "broad and rounded".

## Fixes after review (export pass)

All fixes are scripted in `src/facades.py` / `src/massing.py`. Rebuild with
`blender -b blender/ini.blend --python blender/reference/ini/src/facades.py`, which re-execs massing.py.

1. **High, SIGN_5 / SIGN_6 empty: fixed.** I swapped the s-arguments: `sign(w, sr(-200.50), sr(-201.70), ...)` and
   `sign(w, sr(-201.65), sr(-202.40), ..., "4616")`. Both now have 5 faces / 10 tris. World bounds: SIGN_5
   x -215.37..-214.17, z 9.20..10.45; SIGN_6 x -216.07..-215.32, z 9.00..9.35.
2. **Medium, NE north wall without skin: fixed.** The call is now `skin(w.mb, sn(M_E), sn(-200.00), zbE, ...)`, with
   `zbE = min(min(gzG(u,148.6), gzG(u,150.0)) for u in -200..-185) - 0.4`. `F_Main_N_skin` now reaches world x -198.9
   (u -185.55) and goes down to z 5.11. The NE R2/R3 windows have their reveals.
3. **Medium, sign colours: not fixed here, because `data/signs.json` is a shared file.** For integrate, add
   `heroes.ini`: SIGN_1/SIGN_5 {font sans-bold, colour #c41230, background none, align left}; SIGN_3/SIGN_4
   {font serif, colour #c41230, background none, align center}; SIGN_6 {font sans, colour #4a4a4a, background none}.
   The manifest `note` repeats this.
4. **Low, RTU_A / RTU_B coplanar tops: fixed.** `M_RTU_B` is now (-204.00, -202.00, 132.50, 134.00), which only abuts
   RTU_A, so the tops no longer overlap.
5. **Low, west ribbons: fixed.** They are now single lites (`lites=1`).
6. **Low, street-level items: mostly added** to the `_detail` meshes (`cm_collide = 0`):
   - the wall lamp left of the ini logo (u -202.95, z 5.0)
   - the fire-department connection (u -202.0, z 3.45..3.75), in MAT_MetalPanel. A red material would add a ninth material to the 8-mesh budget.
   - the grey conduit and meter box on the west face near the SW corner (v about 127)

   I did not add the planting-bed exhaust fan, because it is landscaping.

Shared-file suggestion for integrate: `hero.py stats` should flag `SIGN_*` objects that have 0 polygons.

**Re-verify** (`node scripts/hero.mjs verify ini --accept-iou ...`):
- roof residual: median 0.023 m, p95 0.228 m
- model-only cells: 0
- iou_lidar_tolerant 0.7961: waived for the same reason as before (neighbours plus the NE tree crown, 0.984 masked)
- gate ok

**Stats:**
- 2,394 tris, 8 materials, glass naming ok, signs ok
- SHADOW_INI 392
- COLLIDER_INI 1,782, not collapsed

**Pack** (`--glass-id`): `public/models/ini.glb` is 97.8 kB, with 6 meshes / 6 primitives and 2,334 tris. The pack report is ok.

**hideProcedural:** none. The model footprint (main block, towers, annex, rear block) overlaps no neighbouring OSM
outline by more than 0.05 m² (shapely check against `ref.json` neighbors).
