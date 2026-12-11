# 5216 Forbes Avenue: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model. I only reviewed it and changed nothing in the .blend: every
probe and render ran from read-only scripts in Blender `-b` with no `save_mainfile`. The scripts are in `renders/review/`:
- `audit.py`: object audit (bounds in grid G, bottom against the DEM, materials, `cm_collide`, `text`), massing
  closure, the buried-glass check, a coplanar scan and a lidar-only cell classification. It is adapted from the Boss
  House review. Output goes to `audit.txt` and `lidar_only.json`.
- `coplanar_g.py`: an exact overlap test of coplanar horizontal faces in grid G, where the facade faces are
  axis-aligned. `audit.py`'s world-axis bounding boxes over-report on a building rotated 30.8°.
- `lidar_fit.py`: raw points (`src/_pts.npy`) against the model's roof planes and the chimney.
- `multi.py`: WORKBENCH renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `forbes_5216`) and released it.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: origin (670.333,
−313.623), +30.82°, with +u = ENE toward Forbes Ave and +v = NNW toward 5210 Forbes. h = Z − 19.76. The model is
`FORBES_5216` in `blender/forbes_5216.blend`, built by `src/massing.py` and `src/facades.py`. It has 29 mesh objects,
1,852 tris, 7 materials and 1 sign.

Evidence used:
- `hero.mjs verify forbes_5216` (re-run with the same waiver) and `hero.mjs stats forbes_5216`. Both are identical to
  the facade pass.
- `audit.py`, `coplanar_g.py` and `lidar_fit.py`, as above.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`;
  - 8 obliques, `obl000` to `obl315`: 40 m out and 52 m up, numbered by the world heading the camera looks toward;
  - eye level: `e_street` (pano E30), `e_close`, `entry`, `se`, `ne`, `n_drive`, `nw`, `w_rear`, `sw`, `s_gap`.
- The facade pass's EEVEE pano-matched renders in `renders/facades/` (`E30`, `N22`, `SE35`, `NW_air`).
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - 3D top-down: the main gable's ridge runs parallel to Forbes and the wing projects toward Forbes from the N half,
    with its ridge across. The entry corner is S of the wing, the round patio is W of the rear wall, and 5220
    (orange roof) stands close on the S side. All of this matches `top.png` / `obl*.png`.
  - Street View, Nov 2024:
    - pano `Kvb2eamx…` (E30) at heading 245;
    - pano `z1ghJ7Hj…` (N22) at heading 222;
    - pano `8mIFbtbK…` in front of 5220 at heading 285.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof planes:** raw points against the model: main W slope median −0.001 m (629 pts, p5–p95 −0.11…+0.08), main E +0.002 (598), wing +0.003 (601, p5–p95 ±0.10), W pent 0.000 (25), hood +0.002 (34). **Chimney:** returns p50 7.43 / max 7.56 against the model top 7.52. **Walls:** S gable v −1.33 against wall-face returns median −1.31; N gable v 6.82 against 6.84. **Verify:** `cells_model_only_beyond_1m` 0, `model_max_z` 28.29 against `dsm_max_in_footprint` 28.24. **Gap to 5220:** no return above h 4 at v −1.6…−2.2. The nearest are 5220's roof at v ≤ −4.1 and a few crown points at h 8.5–10.7 near v −3.4, so the S rake at v −1.53 is right. |
| Massing | 5 | A side-gabled two-storey main block, a 1½-storey front-gabled wing on the N half of the E wall, the W pent at the floor line, the shed hood S of the wing, and the chimney at the wing ridge. Google 3D top-down and all three Street View panos show the same arrangement and proportions. |
| E front (wing gable) | 5 | E30 Street View matches: the wide white picture window with its transom row, roughly centred on the gable; the small square attic window under the apex; white rake boards; the "5216" plaque near the S corner; meters and the downpipe at the N corner. These were measured by the facade pass's camera fit (rms 4 px), and my view agrees. |
| E main wall / entrance | 3 | The hood, the white siding with one window above it, and the siding with a window N of the chimney over the wing roof all match the 8mIF and N22 panos. The entrance door's position is assumed: a conifer hides it in every frame. The post lantern is in the wrong place (defect 1). |
| N (drive) side | 5 | The N22 fit (rms 3 px) is confirmed: basement door and lamp, basement window, high ground-floor window in the wing N wall, two window columns on three floors in the main N gable, and meters on the wing's E face by the NE corner. |
| W rear | 3 | Brick below the pent, white siding above with two windows. This matches the general Google 3D read, but trees hide the rear, so every opening position is assumed. |
| S gable | 3 | The 8mIF pano shows only the E column, one window on each floor near the SE corner, which agrees with the model. The rest is assumed (it mirrors the N columns). The 5220 stair and trees hide it. |
| Roofs | 4 | Dark shingle on every roof, white fascia, rake boards and gutters, a concrete chimney cap, and the E gutter broken where the wing and chimney pass through. The gutters are built from 2 m flat steps (defect 3). |
| Ground contact | 5 | No glass face is buried (the BURIED list is empty). Every skin goes 0.5–3.4 m into the slope. The stoop landing and one riser sit on grade under the hood (grade 0.52–0.74 against a floor of 0.95). The basement door sill sits 0.15 m under the 1 m DEM at the drive edge, which reads as flush in `N22.png` / `ne.png`. The rear door sill is 0.06 m over the DEM. |
| Model quality (web) | 5 | 1,852 / 60k tris. 7 materials, under the pack's 8-mesh cap. Glass naming is ok (`MAT_Glass`, double-sided; opaque materials are back-face culled). SHADOW 108 / 3,000, COLLIDER 1,190 / 16,000. The 7 massing volumes are closed with positive volume. Every detail object has `cm_collide = 0`. `coplanar_g.py` finds no visible coplanar overlap: the only one is the buried shared base of `M_Main` / `M_Wing` at Z 17.63. `SIGN_1` has `text` "5216", but its default style makes it unreadable (defect 2). |

## Lidar metrics

`hero.mjs verify forbes_5216`, re-run 2026-12-11. The values are unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.174 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.405 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.153 m | |
| iou_lidar (raw) | 0.5023 | |
| iou_lidar_tolerant | **0.629** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.7949 | |
| cells lidar-only > 1 m | 82 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 28.29 / 28.24 | |

**The 0.174 roof median is the DSM's max-of-cell bias on 27–36° slopes over only 14 cells, not a geometry error.**
My raw-point check (`lidar_fit.py`) gives medians of −0.003 to +0.003 m on every roof plane, and NOTES.md's 5 × 5-ray
recheck (`src/iou_cells.py`) gives 0.091. Do not lift the roofs.

My own classification of the 82 lidar-only cells (`audit.py`, every one in the ring outside OSM, none inside):

| class | cells | what it is |
|---|---|---|
| neighbour outline | 33 | 29 are 5220 Forbes (way/544173747) and 4 are 5210 Forbes (way/544174407) |
| multi-return, spread > 1.5 m | 21 | tree crowns: the trees between this house and 5220, the rear yard and the front yard |
| DSM only | 11 | interpolation under crowns and between the houses |
| solid > 4 m | 10 | 8 are in the 5220 gap at v −3.5…−4.6, h 4.3–9.3 over the DEM: 5220's eave beyond its OSM ring and crowns. Raw returns there sit at v ≤ −4.1 or at h 8.5–10.7, above this ridge. 2 are the front-yard tree at u 19.4–19.9, v 2–2.8. |
| low (< 4 m) | 7 | hedges and shrubs (front hedge at u 14–19, rear) |

None of these cells is part of 5216's structure. The labels differ slightly from NOTES.md's split (42 / 21 / 15 / 4)
because of the class thresholds. Both splits total 82, and both put 0 cells on this house. **The waiver reason in
verify.json is fair; keep it.**

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried; the massing matches the lidar to centimetres;
and every budget passes.

### MEDIUM

**1. The black post lantern stands at the stoop. The real one stands at the top of the front steps, about 6 m away.**
- **Where:** `F_Entry_detail` (`FORBES_5216_TRIM_DETAIL`), the post and lantern head. The model has it at G (9.55,
  −1.52), world (679.31, −310.04), on grade h 0.6. Renders `entry.png` and `se.png`.
- **Evidence:** I intersected the bearings from two Street View panos.
  - From E30 (G about (29.7, 2.1), heading 245), the lantern head sits right on the line to the wing gable's S
    corner, at about plaque height.
  - From the 8mIF pano in front of 5220 (G about (30.6, −7.9), heading 285), it stands at the top of the front steps,
    about 3.7° N of that corner, in front of the picture window's S half.
  - The two lines cross at about **G (15.4, 0.3) ± 0.5 m**, world about **(683.40, −305.48)**. That is about 2.1 m E
    of the wing gable, near its S corner, where the DEM is h ≈ 0.1. The facade pass's comment says "at the top of the
    front steps", but it assumed the steps end at the stoop. In fact they arrive in front of the wing, and a walk
    leads S of the wing to the stoop.
- **Fix:** in `src/facades.py` ENTRY, set `pu, pv = 15.4, 0.3` in place of `L_U1 + 0.10, L_V0 - 0.12`. Keep the 1.85 m
  post and the head sizes; `pg = gz(pu, pv)` already drops it onto grade. Re-render `E30` / `SE35`: from E30 the head
  should stay just left of the wing's S corner, and from SE35 it should stand in front of the picture window's S half.

**2. `SIGN_1` "5216" will draw near-white numerals on a white plaque.**
- **Where:** `SIGN_1` (`FORBES_5216_SIGN_DETAIL`), at G u 13.29–13.31, v 0.10–0.44, Z 21.63–21.83, in
  `MAT_TrimWhite`. There is no `forbes_5216` entry in `data/signs.json`, so the runtime uses `HERO_DEFAULT`
  (`src/render/text.ts:157`, colour `#f2f2f2`, no background).
- **Evidence:** in E30 Street View the plaque is light with dark numerals. In the sim, the default gives white on
  white, which cannot be read.
- **Fix:** `data/signs.json` is a shared file, so this belongs to the integrate step. Add
  `"forbes_5216": { "SIGN_1": { "style": { "font": "sans-bold", "colour": "#1a1a1a", "background": "none", "align": "center" }, "source": "Street View Nov 2024 pano Kvb2eamx (E30): dark numerals on a light plaque by the wing's S corner" } }`.
  Leave the model as it is.

### LOW

**3. The eave gutters step about 3–4 cm every 2 m.**
- **Where:** `F_Roof_detail`, built by `gutter_v` / `gutter_u` in `src/facades.py`.
  - Each 2 m segment is a flat box at the segment's mean eave height. The main roof planes fall 0.0185 m (W) and
    0.0147 m (E) per metre along v, and the wing's eave falls 0.0035 m per metre along u.
  - This leaves 3–4 cm steps on the main W and E gutters, plainly visible along the W eave in `w_rear.png` and
    `nw.png`, and slight on the wing.
- **Fix:** build each gutter run as one prism whose top follows `h_fn` at both ends (8 verts per run, the same face
  set). Or use a single flat segment per run, hung 0.02 m under the run's lowest eave point. Either way the tri count
  falls.

**4. The entrance door, the W rear openings, the S gable beyond its E column, and the wing's S window are assumed.**
- **Where:** `F_E_main_S_skin` (door at v −0.42), `F_W_skin` / `F_W_detail`, `F_S_main_skin` / `F_S_main_detail`,
  `F_S_wing_skin` / `F_S_wing_detail`.
- **Evidence:** a conifer hides the door in every frame, trees hide the rear in Google 3D, and the 5220 stair hides
  the S gable. The 8mIF pano confirms one window on each floor in the S gable's E column, which agrees with the model.
- **Fix:** none needed now. The choices are plausible for a 1930 house, and NOTES.md flags them as ASSUMED. Revisit
  them if a rear or drive-level photo turns up.

**5. Basement door sill 0.15 m under the DEM.**
- **Where:** `F_N_wing_skin`, door u 10.71–11.61, sill h −1.62, against the drive DEM of −1.47.
- **Evidence:** the 1 m DEM blends the drive with the bank beside it. The renders read as flush.
- **Fix:** none needed. If the landscape pass paves the drive, check that its surface stays at or below h −1.60 at
  the door.

## For the export lane

- Verify waiver: keep the existing `iou_waiver` text. My independent classification agrees that none of the 82 cells
  is part of this house.
- Garage way/544174118: I agree with NOTES.md. There is no return ≥ 1.5 m over its outline, so it is a parking pad.
  Hide it in the manifest (`--hide way/544174118`).
- Fix defects 1 and 3 in `src/facades.py`, re-run it, and re-run `hero.mjs verify` / `stats`. The lidar metrics
  cannot change, because only `cm_collide = 0` detail moves. Defect 2 goes to the integrate step (`data/signs.json`).

## Fixes after review (export lane, 2026-12-11)

All fixes are in `src/facades.py`, which is still re-runnable. The pre-fix copy is `src/facades_preexport.py.bak`.
Check renders are in `renders/export/` (e_street, se, w_rear).

1. **Post lantern (MEDIUM): fixed.** `ENTRY` now sets `pu, pv = 15.4, 0.3`, the crossing of the E30 and 8mIF
   bearings, about 2.1 m E of the wing gable near its S corner. It was at G (9.55, -1.52). The post and head sizes
   are unchanged, and `pg = gz(pu, pv)` puts it on grade (Z 19.77, h 0.01). In `renders/export/se.png` it stands
   clear of the gable, in front of it.
2. **SIGN_1 numerals (MEDIUM): left to the integrate step.** `data/signs.json` is shared. Add
   `"forbes_5216": {"SIGN_1": {"style": {"font": "sans-bold", "colour": "#1a1a1a", "background": "none", "align": "center"}, "source": "Street View Nov 2024 pano Kvb2eamx (E30)"}}`.
   The model needs no change.
3. **Stepped gutters (LOW): fixed.** `gutter_v` / `gutter_u` now build one prism per run with `gbox_slope`. Its
   top follows the eave 0.02 m under it at both ends, and it is 0.15 m deep and 0.13 m wide as before. Every
   eave is planar along its run, so the gutter tracks it exactly. There are no more steps (`renders/export/w_rear.png`).
   Tris fell from 1,852 to 1,692.
4. **Assumed openings (LOW):** no change. They stay flagged ASSUMED in NOTES.md.
5. **Basement sill under the DEM (LOW):** no change. The landscape note stands: keep any drive paving at or below
   h -1.60 at the door.

Box UVs (1 unit = 1 m) were re-applied to all 29 meshes. `hero.mjs verify` with the same waiver gives ok, no gate
missed, and the same metrics as before (only `cm_collide = 0` detail moved). `hero.mjs stats` gives ok: 1,692 tris,
7 materials, SHADOW 108, COLLIDER 1,141, not collapsed.
