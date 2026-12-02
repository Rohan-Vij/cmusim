# Alumni Hall (Central Catholic HS gym): independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; massing and facades were already built and verified). I reviewed the model
only and changed nothing. The .blend was never saved: every probe and render ran from scratch scripts outside the repo
(Blender `-b`, no `save_mainfile`). Every render and the Chrome session held a `render-lock.mjs` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the grid G from NOTES.md (TH = +18.45°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `ALUMNI_HALL` in `blender/alumni_hall.blend` (42 mesh objects, 1,594 tris, 6 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify alumni_hall` and `hero.mjs stats alumni_hall`, re-run by me: identical to the facade pass.
- A world-space audit of every model object:
  - bounds in G, materials, `cm_collide`, `text`
  - bottom vertices against the bilinear DEM, and every door-height vertical face against the DEM 0.8 m outside it
  - a coplanar scan between objects (BVH nearest ≤ 5 mm, normals within 2.6°, any facing)
  - massing normals against each block's centroid (all outward), zero-area and smooth-shaded faces (none)
  - material flags (`use_backface_culling`)
- Blender WORKBENCH renders (REF hidden except terrain): top-down, 8 obliques (headings 0–315° every 45°, 95 m out,
  62 m up, 35 mm, target (−72, 88.5, 0)), and eye-level views: Neville St head-on (h72) and oblique (h40) from the
  Street View spot (−97, 78); the lot entrance (−111, 119) at h96 and h112; east face from the lot; south face from the
  yard; porch head-on; annex from the NE; SW corner from Neville St. 2 of these again in EEVEE. 4 views with
  backface culling on (obliques h45 / h225, porch, west face), which show no holes.
- Google Maps 3D (viewed only, nothing saved): top-down at 70 m, and obliques from the W (h90), E (h255 / h270) and
  S (h345).
- Google Street View (viewed only, nothing saved), both Mar 2025:
  - 301 S Neville St, opposite the west face, h72 (head-on)
  - 291 S Neville St at the school-lot entrance, h105 wide and h104 zoomed on the annex west side

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.06 m, p95 0.17 m, bias +0.01, IoU tolerant 0.9959, 0 model-only cells, model max 7.20 against DSM 7.28. All targets met, no waiver needed. The 6 lidar-only cells are the Neville St conifers and one shed in the south yard (checked in Street View / 3D). The worst cells are DSM smear around the exhaust fans and annex curbs. |
| Massing | 5 | Google 3D top-down and obliques match: 26.95 × 41.2 m brick box, flat black membrane, the two white L hoods at the south end with their legs turned north at the outer ends, two mushroom fans on the centre line, the stepped one-storey annex with a small unit and two curbs. Footprint measured in the 70 m top-down (≈ 9.8 px/m) agrees within ~0.3 m. |
| West facade (S Neville St) | 5 | Street View h72 head-on matches closely: 5 recessed panels with double edge lines, a blue-grey clerestory band right under a ~0.22-height frieze (model 0.215), the middle pier hidden by a conifer as NOTES says, and the flat south section with the light louvre over the low capped brick enclosure, the light service door south of it and two wall-packs. |
| East facade (lot) | 4 | 3D h255: flat south third, then 5 recessed panels starting at ≈ v 98.9 (model 99.0), corner pier at the north. Flat-section openings are approximate (defect 6). |
| South facade | 4 | 3D h345: 4 pairs of slit windows high up at the right spacing, service door at the SW, roof-edge floodlights. Missing the two light horizontal louvres between pairs 1–2 and 3–4 (defect 4); floodlight heads are undersized (defect 5). |
| North / annex | 3 | The stepped annex, metal coping, the 4-opening porch with 5 fins under a brick fascia (fascia : opening ≈ 0.55 in Street View, 0.58 in the model) and the dark door on tier A's west face are right. The "Welcome! / Visitor Parking" sign has the right wording but is on the wrong face (defect 1). The "B" door label is missing (defect 7). The porch doors are an unverifiable assumption (dark in every view), acceptable. |
| Roofs | 4 | Hoods, fans, annex units and the light coping all fitted to the lidar. The seam lines are too dense (3 m vs ≈ 5 m) and sit only 12 mm above the membrane (defect 2). |
| Ground contact | 5 | Every grade-bearing object reaches below the DEM: `M_Gym` −1.04…−2.60, `M_Annex` −1.08…−1.22, skins −0.38…−2.03 m. Door sills are 0.02–0.14 m below the DEM 0.8 m outside each door (W service door −0.02…−0.21 on the sloping bank, E double door −0.04…−0.07, porch doors −0.08…−0.14, annex doors −0.01…−0.09). Nothing floats or is buried. |
| Model quality (web) | 4 | 1,594 / 60k tris, 6 materials (≤ 8 meshes after pack), glass naming ok (`MAT_Glass`), `SIGN_1` is a 10-tri panel with `text` and `cm_collide = 0`, SHADOW 228 / 3,000, COLLIDER 1,218 / 16,000. Box UVs on every mesh, flat shading, massing normals outward, no holes with culling. The coplanar scan finds only opposite-facing contacts that are enclosed (annex/gym party wall, unit bases on the roof, parapet bottoms on the core, coping bottoms on the annex roof); no same-facing different-material overlaps. But every material is double-sided (defect 3), and the seam strips z-fight at distance (defect 2). |

## Lidar metrics

`hero.mjs verify alumni_hall` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.06 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.17 m | ≤ 1.0 ✔ |
| roof_bias_median | +0.01 m | |
| iou_lidar (raw) | 0.9185 | |
| iou_lidar_tolerant | **0.9959** | ≥ 0.97 ✔ |
| iou_osm | 0.9398 | |
| cells lidar-only > 1 m | 6 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 7.20 / 7.28 | |

`gate_missed` [] and `targets_missed` []. No `--accept-iou` waiver is needed.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. `SIGN_1` ("Welcome! / Visitor Parking") is on tier B's north face. In reality it is on tier B's west face.**
- **Where:** `SIGN_1` (collection `ALUMNI_HALL_FACADE_N`), now at G u −48.50…−47.10, v 136.80…136.83, Z −1.35…−0.35, facing
  +v; world centre (−88.64, 114.65). Built in `facades.py` by `Wall("Annex_sign", (B_E, B_N), (B_W, B_N))`.
- **Evidence:** Street View Mar 2025 at the lot entrance (camera world (−111, 119) = G (−67.6, 148.0)), h104 zoomed. From
  there, west faces are seen ≈ 20° off-axis and north faces ≈ 70° off-axis (cos 0.33).
  - The sign reads as an almost undistorted rectangle, about 110 × 100 px, at 113 px/m from the annex wall height.
    On a north face it would be about 0.36 m wide and look like a narrow sliver, as it does in the model render from
    the same spot (aspect 0.76 against 1.1).
  - The wall it is on is frontal. It runs ≈ 2.7 m apparent (tier B west face 3.45 m × 0.94 ≈ 3.2) from a corner on its
    left (north) to a step on its right, and beyond the step a long frontal wall (tier A west face) runs to the dark
    door with the "B" label by the gym.
  - The sign sits about mid-face, a little to the south, centre ≈ 2.25 m above grade. It is about 1.05 m wide and 0.9 m
    tall: a pale yellow board with a crest, "Welcome!" in blue, an up-arrow, "Visitor Parking", and a white bottom strip.
- **Fix** (`facades.py`, the `Annex_sign` block):
  - Build the sign on `Wall("Annex_sign", (B_W, B_N), (B_W, A_N))`, which is the tier B west face. Its outward normal
    is −u, and s runs from v 136.80 south.
  - Span v 135.55…134.50 (s 1.25…2.30) and Z −1.30…−0.40, 0.03 m proud. The centre is world ≈ (−89.88, 112.33).
  - Keep `text` = "Welcome!\n^Visitor Parking" and `cm_collide = 0`.
  - Leave tier B's north face (u −49.70…−45.25) as plain brick.

**2. Roof seam strips sit 12 mm above the membrane and are twice as dense as the real ones.**
- **Where:** `F_Roof_seams` (`ALUMNI_HALL_ROOFS`): top faces at Z 5.312 / 5.314 over the gym (`ZS = Z_ROOF + 0.012`)
  and 1.092 over the annex. Gym cross lines every 3.0 m from v 89.25, and 3 long lines at u −47.0 / −40.3 / −33.5.
- **Evidence:**
  - Depth precision: the sim camera is near 0.1 / far 4000 with a standard depth buffer (`src/main.ts:144`; no
    logarithmic or reversed depth). The depth step at distance d is about d² / (0.1 · 2²⁴): 6 mm at 100 m and 15 mm
    at 160 m. So the 12 mm strips z-fight from about 140 m, and the building is that far from most of the AOI. In the
    WORKBENCH top-down render from 160 m, more than half of the seam lines already break up.
  - Spacing: Google top-down at 70 m (≈ 9.8 px/m) shows about 7–8 cross seams over the 41 m length (≈ 5–6 m apart) and
    2–3 long seams that are staggered between bays, not continuous. The model has 13 cross lines.
- **Fix** (`facades.py`, ROOFS block):
  - Raise the strips to `Z_ROOF + 0.04` (annex `Z_ANNEX + 0.04`). Better: give them 0.04 m sides so they read as
    seams and not decals. Keep `cm_collide = 0`.
  - Step the gym cross seams 5.5 m (`v += 5.5`, start ≈ v 91.5). That is 7 lines and about −12 tris.

**3. All 6 materials are double-sided.**
- **Where:** `MAT_BrickRed`, `MAT_MetalPanel`, `MAT_RoofMembraneDark` (created in `massing.py`), and `MAT_Glass`,
  `MAT_MullionDark`, `MAT_SignYellow` (created in `facades.py`). All have `use_backface_culling = False`, so the glTF
  exporter writes `doubleSided: true`.
- **Evidence:**
  - `src/heroes/materialLibrary.ts` keys canonical materials and merge classes by `side`, so these land in DoubleSide
    classes rather than the FrontSide classes most heroes share.
  - Most heroes' `mat()` defaults to `cull=True` for opaque materials (hall_of_the_arts, ansys_hall, porter_hall,
    cohon_uc, …).
  - The backface-culled renders (h45, h225, porch, west face) show no holes, so culling is safe here.
- **Fix:** set `m.use_backface_culling = True` for every material in the `MATS` loop of `massing.py` and in `mat()` in
  `facades.py`. `MAT_Glass` can be culled too: every glass face is built facing outward. Re-run `hero.mjs stats` and
  check that `model-pack.mjs` reports the same mesh count.

### LOW

**4. South face: the two light horizontal louvres between the slit-window pairs are missing.**
- **Where:** `F_Gym_S_skin`, v 86.05 (outward −v). They sit between pairs 1–2 and 3–4: G u ≈ −46.4…−44.2 (world centre
  ≈ (−70.2, 67.3)) and u ≈ −35.5…−33.3 (≈ (−59.9, 70.7)), at about the window-head height, Z ≈ 3.35…3.70.
- **Evidence:** Google 3D from the S (h345). Two light, wide, short rectangles at the same height as the slit-window
  heads, one in each of the two wide gaps between pairs. Scale from the 26.95 m face (≈ 11.5 px/m in the zoom).
- **Fix:** in the SOUTH block, add `w.mb.box(su(a), su(b), 0.0, 0.04, 3.35, 3.70, METAL, "FTDLR")` for both ranges, or
  put them in `w.db` with `cm_collide = 0`. That adds about 20 tris.

**5. The field floodlights are undersized.**
- **Where:** `F_Floodlights_detail` (`ALUMNI_HALL_TRIM_DETAIL`). Heads are 0.8 × 0.4 × 0.45 m on 0.12 m masts at G
  (−52.3, 87.5), (−39.0, 87.4) and (−27.9, 87.6), which is world ≈ (−77.30, 66.45), (−64.66, 70.57) and (−54.20, 74.27).
  Tops are at Z 6.5 / 6.2 / 6.2.
- **Evidence:** Street View h72 from Neville St shows the south-end unit above the coping as a multi-lamp array
  about 2 m wide on a short pole. Google 3D from the S shows the middle one as a large white array, not a small box.
- **Fix:** keep the lidar tops. Make each head a ≈ 1.8 × 0.3 m panel, 0.7 m tall (Zt − 0.7 … Zt), long axis along
  u, on a 0.15 m mast. They stay `cm_collide = 0` and in `_DETAIL`.

**6. The east face's flat south section is approximate.**
- **Where:** `F_Gym_E_skin` / `F_Gym_E_detail`. The louvre is at v 88.5–90.0, Z −1.90…−1.10, and the dark double door
  at v 96.4–98.2. The relevant wall point is world ≈ (−55.96, 83.06) at v 96.5.
- **Evidence:** Google 3D h255 / h270. The panel run (v ≈ 98.9 → 125) matches. On the flat section, the mesh shows a
  light rectangle high on the wall at about v 96–97 (upper half of the wall) above a dark opening at grade near
  v 97–98, and a dark item at about v 89. The model's louvre and door agree with the dark items. The light upper
  rectangle (probably a louvre or a panel) is not modeled.
- **Fix (optional, uncertain):** add a `MAT_MetalPanel` louvre about 1.2 m wide × 1.5 m tall at v 96.3–97.5, Z 0.3–1.8,
  0.04 m proud. Skip it if no clearer source turns up. No Street View pano reaches the lot.

**7. The "B" door label beside the tier A west door is missing.**
- **Where:** tier A west face (u −52.20, outward −u), just north of the door at v 127.6–128.6. The label goes at
  v ≈ 128.8–129.1, Z ≈ −1.60…−1.25. World ≈ (−90.32, 105.76).
- **Evidence:** Street View h104 zoomed. A white plate with a black "B" sits at the left (north) jamb of the dark door
  next to the gym corner.
- **Fix:** add a `SIGN_2` box panel, 0.3 × 0.35 m and 0.02 m proud, with `text` = "B" and `cm_collide = 0`. Optionally
  add a style entry in `data/signs.json` (that file is shared, so it belongs to the integrate step).

## Notes for the export pass

- None of the fixes touch `ALUMNI_HALL_MASSING`, so the lidar fit and the SHADOW proxy are unchanged. Re-run `hero.mjs verify`
  anyway after the facade re-run.
- Carry the 2025 demolition plan (NOTES.md "Status risk") into the manifest `notes`.
- Suggested manifest `viewpoints`:
  - Neville St head-on: eye (−97, 78, −4.2), target (−68.5, 87.3, 0)
  - lot entrance: eye (−111, 119, −0.7), target (−83.2, 107.8, −0.5)
  - porch: eye (−85.1, 127.9, −1.2), target (−82.0, 118.4, −1.5)

## Fixes after review (export pass)

All fixes are scripted in `src/facades.py` / `src/massing.py` and applied by re-running `facades.py` headless.

1. **SIGN_1 moved to tier B's west face** (medium): `Wall("Annex_sign", (B_W, B_N), (B_W, A_N))`, v 135.55..134.50,
   Z −1.30..−0.40, 0.03 m proud, outward −u. World centre (−89.89, 112.35); text and `cm_collide = 0` unchanged.
   Tier B's north face is plain brick again.
2. **Roof seams** (medium): strips now 0.04 m above the membrane with sides (cross seams `TFB`, long seams `TLR` at
   +0.06 so crossings don't fight, annex seams +0.04 `TLR`). Gym cross seams step 5.5 m from v 91.5 (8 lines, was 13 at 3 m).
3. **Backface culling** (medium): `use_backface_culling = True` in the `MATS` loop (massing.py) and in `mat()`
   (facades.py). The packed glb has `doubleSided: false` on every material.
4. **South louvres** (low): two `MAT_MetalPanel` boxes 0.04 m proud at G u −46.4..−44.2 and −35.5..−33.3, Z 3.35..3.70,
   in the non-colliding detail mesh.
5. **Floodlights** (low): heads are now 1.8 × 0.3 × 0.7 m (long axis along u) on 0.15 m masts; lidar tops kept.
6. **East flat-section louvre** (low, optional): skipped, no clearer source than the 3D mesh.
7. **"B" door label** (low): `SIGN_2` (text "B", `MAT_SignWhite`, 0.3 × 0.35 m, 0.02 m proud, `cm_collide = 0`) on tier A's
   west face at v 128.8..129.1, Z −1.60..−1.25, world centre (−90.34, 105.80).

After the fixes: `hero.mjs verify` iou_lidar_tolerant 0.9959, roof median 0.06 m, p95 0.18 m, 0 model-only cells,
no targets missed. `hero.mjs stats`: 1,660 triangles, 7 materials, SHADOW 228 / 3000, COLLIDER 1,242 / 16000 (no collapse).
Pack (`--glass-id`): 68.9 kB, 5 visual meshes / 5 primitives, 1,640 tris, SIGN_1 and SIGN_2 kept as nodes, ok.
