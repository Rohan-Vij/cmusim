# Phi Delta Theta House (`greek_house_27630032`, OSM way/27630032): independent review

Pass 3, 2026-12-03. This review was done by an agent that built neither the massing nor the facades. It replaces
the lane's earlier self-review. That review is kept in `renders/review/self_review_prev.md`, and its one fix (the
round grille on the W block N face) is in the model. Nothing in the .blend was changed: every Blender run was `-b`
and no run saved the file.

Frame: grid G as in NOTES.md (`u = x cos + y sin`, `v = -x sin + y cos`, TH = -24.0 deg). World = `x = u cos - v sin`,
`y = u sin + v cos`.

## Evidence

- `node scripts/hero.mjs verify greek_house_27630032 --accept-iou "<the manifest's iouWaiver text>"` on the current
  .blend (11:55): roof median 0.01 m, p95 0.12 m, bias 0.00, 255 cells, 0 model-only cells, `iou_lidar_tolerant`
  0.718 (gate passed with the waiver, which was kept), `ok: true`. Worst cells: (300, 93) +1.14 m, (307, 93) -0.78 m
  (the S shed's low N eave against the 1 m DSM), (300, 86) +0.74 m, (329, 95) +0.70 m, (299, 94) +0.69 m.
- `node scripts/hero.mjs stats greek_house_27630032`: ok. 5,963 tris, 180 objects, 7 materials, glass = `MAT_GlassDark`
  only, no signs, SHADOW 506 / 3,000 (36 massing objects), COLLIDER 4,736 / 16,000.
- Fresh Workbench renders with REF hidden: `renders/review/indep/` (top-down, 8 obliques at 45 deg steps, 9 eye-level
  views at 1.6 m above the DEM) and `renders/review/indep/cull/` (5 views with backface culling). Script:
  `renders/review/multi.py`.
- `renders/review/probe.py`: every mesh island's lowest vertices against the DEM, faces longer than 3 m and thinner
  than 2 cm, and the materials list.
- Raw lidar (`src/_pts.npy`) 0.5 m max-z grids over the W block roof (u 232-240, v 203-211), the E block roof
  (u 258-268, v 211-224) and the S face of the E block (u 266-277, v 203-211).
- Google imagery, looked at but never saved or traced, in one `render-lock.mjs` slot:
  - Google 3D from the N (heading 180) and from the SSE (heading 340).
  - Street View on Morewood Ave, **Sep 2022** pano at 40.44584, -79.94236, heading 80. It is clear, unlike the
    privacy-blurred Apr 2023 one.
  - Street View on the Morewood Pl N drive (Nov 2020, heading 200).
  - Street View at the Morewood Pl E arm (Nov 2020, heading 300).

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.01 m and p95 0.12 m, with 0 model-only cells. Every roof level, the shed slopes, the bay tops (28.13), the chimney (29.15) and the RTU (28.45) come from the raw points. |
| Lidar fit (IoU) | 3 (waived) | 0.718 against the 0.95 gate. The deficit is canopy: the raw-point grids show tree crowns at 29-33 over the S lawn and the E end, and Google 3D shows the house buried in crowns on the S and N. The waiver is justified. |
| Massing | 5 | Matches Google 3D from both sides: the split-level W and E blocks, both sheds with their slope directions, three S bays and two N bays with light caps, the chimney stack at the N junction, the NW annex with its dark sloped extension, and the two W annexes. One W-block rooftop unit is cut short (defect 2). |
| W end (Morewood Ave) | 3 | The W shed's clerestory under its deep fascia, the F3 windows (one with an AC unit), the wing's stair strip, its F2/F3 window column and the wide ground-floor window under a concrete lintel all match the Sep 2022 pano. Missing: the glazed street entrance at the foot of the stair strip (defect 1). Also wrong: a window on the blank low W2 annex face (defect 3), and the concrete parts are thinner than the real ones (defect 5). |
| N side (service drive) | 4 | Matches the N-drive pano: the big blank wall of the NW annex, the chimney stack, the projecting stair tower with its 3-light window and AC unit, the buff band W of it, the green transformer box, the single and double service doors, and the round exhaust grille. Upper windows behind the N-drive tree are assumed. |
| E end | 5 | Blank brick faces stepping back, with the condenser and meter box at the NE corner, as in the E-arm pano. |
| S side (Quad) | 2 | Under canopy in every pano. Google 3D from the SSE confirms only the bay rhythm, and every opening is assumed. The model has no door at all on the Quad side, and the courtyard storefront has no door leaf (defect 4). |
| Roof | 4 | Membrane, light standing-seam shed tops, the dark seam roof on the NW extension, RTU, hatches, chimney cap and metal copings. The W-block unit is undersized (defect 2), and a 0.85 m vent at the E block N parapet is missing (defect 6). |
| Ground contact | 5 | `probe.py`: no island lies wholly below the DEM. Doors stand 0.06-0.11 m above the DEM on their concrete steps, and the condenser and transformer sit on grade. Everything else listed as "above grade" is wall-mounted (windows, sills, the meter box). Skins run 0.35 m below the lowest DEM under each wall. |
| Model quality (web) | 4 | 5,963 tris (budget 60k), 7 materials with shared names, box UVs, and details set to `cm_collide = 0`. No slivers. The culled renders show no flipped normals: the bright panes in `w_ave` and `s_lawn` are Workbench specular on front faces, not backfaces. Coplanar overlaps occur only within one material (coping corners). There are no `SIGN_` panels, which is correct: the panos show no lettering or crest on the building. The only sign is a freestanding CMU wayfinding post on the W lawn, a landscape item. |

## Defects (priority order)

No HIGH defects. Nothing at the building scale is mis-scaled, misplaced or missing.

### MEDIUM

**1. The street entrance on the W end (1063 Morewood Ave) is missing.**
- **Where:** `F_Wing_W_skin` / `F_Wing_W_detail` (wall `Wing_W`, u 229.10, v 203.0 → 193.8), at the N end of the
  SW wing's W face, under the stair strip (`slot` at v 202.2). World about (291.9, 91.1). Grade (DEM) there is 15.54.
- **Evidence:** the Sep 2022 Morewood Ave pano (heading 80) shows a dark-framed glazed door with a sidelight, at grade
  under a buff concrete lintel band. It sits right below the stair strip and E of the W1 annex's projecting bay. The
  model's W end has no door at all, so the building's street address has no entrance.
- **Fix** (in `src/facades.py`, block `w = W_["Wing_W"]`):
  `door(w, sv(w, 202.00), 1.00, w.g(sv(w, 202.00)) + 0.12, glazed=True)` (door about 15.66-17.81). Add a lintel
  `band(w, sv(w, 203.00), sv(w, 201.20), 17.90, 18.40)`, and keep the slot starting at 18.60. Re-run the script and
  check `w_ave`.

**2. The W-block rooftop unit is cut short.**
- **Where:** `M_Vent_1` is modelled as u 236.0-237.0, v 204.5-205.5, top 25.75. The lidar shows one unit at
  u 236.0-237.1, v 204.5-208.5 with a flat top of **25.86** (0.5 m grid: 25.81-25.91 over v 205.5-208.0, 25.68-25.78
  over v 204.5-205.5). There is also a small curb at u 237.5-238.0, v 207.5-208.5, z 24.85. World centre about
  (299.9, 92.6).
- **Evidence:** this is the verify worst cell, (300, 93) +1.14 m, and part of (299, 94) +0.69 m. NOTES.md calls it
  "an unmodelled small vent".
- **Fix:** in `src/massing.py`, make `M_Vent_1` u 236.0-237.1, v 204.5-208.5, top 25.86 (`MAT_MetalPanel`). In
  `facades.py`, give it a louvre band like the E RTU. Re-run massing, then facades, then `hero.mjs verify` (with
  the waiver). The worst-cell residual should drop below 0.3 m.

### LOW

**3. A spurious window on the low W2 annex.**
- **Where:** `F_AnxW2_W_detail` / skin, wall `AnxW2_W` (u 226.0, v 218.0-211.2), window at v 214.6, z 15.05-17.80.
  World about (294.2, 103.9).
- **Evidence:** the Sep 2022 pano shows the long low W2 face as blank brick with one small wall light. The first
  window N of the projecting bay belongs to the taller W1 annex, which the model already has at v 209.1.
- **Fix:** delete `window(w, sv(w, 214.60), ...)` under `w = W_["AnxW2_W"]` in `facades.py`. Optionally add a small
  wall light at about z 17.6.

**4. The Quad side has no entrance, and the courtyard storefront has no door.**
- **Where:**
  - `F_Court_S_detail`: the storefront at u 243.0-249.4, v 203.2, 4 fixed bays.
  - `FACADE_S` in general: every door in the model is on the N side.
- **Evidence (indirect):**
  - A glazed lounge front onto a courtyard with no door leaf is unlikely.
  - The raw lidar has sparse returns 2.0-2.6 m above grade (z 20.0-21.1; grade 18.2) at u 272-275.5, v 208.5-209.5,
    just S of wall `EBlk_S2` (v 210.0) and E of bay S3. That looks like a thin flat canopy under the tree crown: a
    likely Quad entrance. Also flagged in NOTES.md "Not modelled".
- **Fix:** make one storefront bay a glazed door, near u 246.2. At `EBlk_S2`, replace the F1 window at u 274.15 with
  `door(w, su(w, 274.15), 1.00, w.g(...) + 0.12, glazed=True)`. Add a flat canopy, `MAT_MetalDark` or
  `MAT_Concrete`, 0.15 m thick, at z 20.45-20.60, u 273.1-275.1, 1.2 m deep (v 208.8-210.0), with
  `cm_collide = 0`. Mark both as inferred in NOTES.md.

**5. The W-end concrete parts are thinner than the real ones.**
- **Where:**
  - `WBlk_W` band at z 21.15-21.65, proud 0.03 (the W shed's W face).
  - The W1 annex top band at z 18.85-19.30 on `AnxW1_W`.
- **Evidence:** in the Sep 2022 pano, the band across the W shed face is a deep projecting concrete fascia, about
  0.3 m proud. A concrete-clad box also caps the W1 annex's S end (above its S-face window) and runs into the shed
  wall.
- **Fix:**
  - Make the `WBlk_W` band proud 0.25-0.30 (`band(..., proud=0.28)`).
  - Add a `MAT_Concrete` box on the W1 annex S end: u 226.0-228.6, v 203.0-204.6, z 19.25-20.30, with
    `cm_collide = 0` for the overhang part.

**6. A small rooftop vent is missing at the E block N parapet.**
- **Where:** u 262.5-263.0, v 220.5-221.5, top 28.11, which is 0.85 m above the 27.25 roof. World about (329.6, 94.7).
  It is part of verify worst cell (329, 95) +0.70 m.
- **Fix:** in `F_Roof_detail`, add a 0.5 x 1.0 x 0.86 m box, `MAT_MetalPanel`.

**7. The S faces are assumed** (the window rhythm per pier and the slot windows in the S bays). Under canopy in every
pano, so there is nothing to fix without imagery. NOTES.md and the manifest note already say so.

## Notes for the export / integrate lane

- A plain `hero.mjs verify` fails the IoU gate and rewrites `hero/verify.json` without the waiver. Always pass
  `--accept-iou` with the manifest's `iouWaiver` text.
- After fixes 1-6: re-run `src/facades.py` (fix 2 needs `src/massing.py` first), then `verify` (with the waiver),
  `stats`, `export`, `pack` and `manifest`. The glb in `public/models/` (12:05) currently matches the .blend (11:55)
  and has none of these fixes.
- The tree clashes are listed at the end of NOTES.md: t2331 and t2332 are trunks inside the chimney / NW annex, plus
  crown clashes. They are handled by `tree_hero_clash.py --hero greek_house_27630032 --fix`, then
  `build_landscape.py`.

## Fixes after review (export lane, 2026-12-03)

All scripted in `src/massing.py` / `src/facades.py` (re-run `facades.py`, which re-execs `massing.py`). Pre-fix copies of
both scripts are in `renders/review/*_pre_fix.py.bak`. Check renders: `renders/review/fixes/` (w_door, s_entry,
court_door, air_w_roof).

1. **Street entrance on the W end (medium): fixed.** `Wing_W`: glazed door 1.00 m at v 202.0 (sill = grade + 0.12)
   with a concrete step and wall light, and a buff concrete lintel band at z 17.90-18.40 over v 201.2-203.0. The stair
   slot still starts at 18.60.
2. **W-block rooftop unit (medium): fixed.** `M_Vent_1` is now u 236.0-237.1, v 204.5-208.2, top 25.86, re-checked
   against the raw points (25.7-25.9 over v 204.6-208.1), with a dark louvre band at z 25.15-25.40 in `F_Roof_detail`.
   Verify cell (300, 93) is now model 25.86 / lidar 25.74 (was +1.14 m).
3. **Spurious W2 annex window (low): fixed.** Removed; a small dark wall light sits at z 17.50-17.72, v 214.7.
4. **Quad / courtyard entrances (low): fixed, inferred.** `EBlk_S2`: the F1 window at u 274.15 is now a glazed door
   (1.00 m), under a 0.15 m flat dark canopy at z 20.45-20.60, u 273.1-275.1, v 208.8-210.0 (`F_Roof_detail`,
   `cm_collide = 0`). The courtyard storefront's 3rd bay (u 246.2-247.8) is a glazed double door: meeting stiles,
   push bars and a concrete landing. Both are inferred from sparse lidar returns, not seen.
5. **W-end concrete (low): fixed, adapted.** The `WBlk_W` band is now 0.28 m proud. The concrete cap on the W1 annex
   S end is modelled as a concrete-clad fascia/rim (u 226.0-228.6, w -0.38..+0.32 from the S wall, so about v 202.7-203.4,
   z 19.20-20.05), not the 1.6 m deep box the review proposed: the raw points over v 203.4-204.6 are the 19.1-19.2 annex
   roof, and only v 203.0-203.35 reaches 19.8-20.1. A 20.30 box would have put the model 1 m above the lidar.
6. **E-block N parapet vent (low): fixed.** 0.5 x 0.8 m `MAT_MetalPanel` box, u 262.5-263.0, v 220.4-221.2, top 28.11
   (lidar 28.1 at u 262.5-263.0, v 220.5-221.0). Verify cell (329, 95) still reads 27.25 / 27.95: the vent covers only
   a small part of that 1 m cell and the cell's model sample misses it.
7. **S faces assumed (low):** unchanged; nothing to fix without imagery.

After fixes: `hero.mjs verify --accept-iou "<manifest waiver>"`: roof median 0.01 m, p95 0.12 m, 0 model-only cells,
IoU tolerant 0.7195 (waived, trees; gate ok). `hero.mjs stats`: 6,061 tris, 7 materials, glass naming ok,
SHADOW 506, COLLIDER 4,812 (no collapse). Export + `pack --glass-id`: `public/models/greek_house_27630032.glb`
216.7 kB, 7 meshes / 7 primitives, `hero/pack.json` ok. Manifest refreshed (metrics, note).
