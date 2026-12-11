# 1094 Devon Road: independent fidelity review

Reviewer pass 3, round 2 (2026-12-11, workflow relaunch). This re-reviews the model after the facade re-run that applied
the round-1 fixes (NOTES.md "Facade re-run, 2026-12-11"). Round 1 (2026-12-10) is kept in
`renders/review2/REVIEW_round1.md.bak`. Its Street View evidence still holds for every part that has not moved since.

I did not build this model and changed nothing in it. Every probe and render ran headless (`blender -b`) from the
read-only round-1 scripts in `renders/review/` (`rv_audit.py`, `normchk.py`, `probe.py`, `signchk.py`, `multi.py`,
`sheet.py`; grid G = -23.55 deg about (380, 22.7), +u ESE toward Devon Rd, +v NNE toward the garage). None of them calls
`save_mainfile`. The round-2 outputs are in `renders/review2/`:
- `verify_review.json` and `stats_review.json`, written by `hero.py` directly, so the builder's `hero/*.json` are untouched;
- `audit.txt` and `normchk_raw.txt`;
- 32 WORKBENCH renders with the sheets `sheet_obl.png` (top + 8 obliques), `sheet_eye.png` and `sheet_close.png`.

The render run held a `render-lock.mjs` slot (owner `devon_1094`), and I released it.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. The model is `DEVON_1094` in `blender/devon_1094.blend`: 40 mesh objects,
**3,834 tris**, 8 materials (the pack limit) and 1 sign.

## What changed since round 1 (audit diff of every object's bounds)

The only objects whose bounds or triangle counts changed are the ones the builder listed:
- `F_GAR_E_skin` / `F_GAR_E_detail`: the door is wider (round-1 #3).
- `F_RW_W_skin`: the fascia band wraps the corners (#4).
- `M_Garage_Gables`: the bottom moved from 33.33 to 33.34 (#4).
- `F_Roofs`: the cap tops are 1 cm above the stacks (#1).
- `F_E_detail`: 462 → 510 tris, the white archivolts (#6).
- `F_Entry_detail`: the lantern bottom moved from 33.07 to 33.37 (#5).

Nothing else moved, so the round-1 Street View comparisons (head-on pano jXiAEaDBbpphP9Rr1_IFgw, NE
-tY8Xc0eMGc_-jVG1U425A, SE GVJBzfJLH3aQYmNfn0Y3AA, Jun 2019; Google top-down and 3D) still apply to the rest of the model.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.039 m and p95 0.236 m on 66 DSM cells; 0 model-only cells. All five stack tops are within 0.03–0.10 m of the highest raw returns. The E, W and S wall lines come from wall returns. One point off: the N wall (v 28.12) is inferred from the overhang, because its only returns are the two chimney breasts. |
| Massing | 4 | The ~30° hip with the white low-hip deck, the three hipped dormers (S, W, N), the five stacks in the top-down order, the semicircular portico, the 1-storey rear wing and the detached gabled garage all match the satellite view and the panos. All 16 massing volumes are closed (0 non-manifold edges). One point off: the rear wing's extent and use come from flat-roof returns only. |
| E front (Devon Rd) | 5 | Matches the head-on pano opening for opening. Round-1 #6 is fixed: the three round-headed windows now have white reveals and 0.06 m white archivolts (`front_up.png`), as the pano shows. The panel position of `SIGN_1` is correct. Its colour belongs to the integrate step (defect 1). |
| N side | 4 | Unchanged, and it matches the NE pano: two full-height breasts, the window pattern between them, the N dormer and the NE downspout. |
| S, W, rear wing | 3 | Unchanged. They are never seen (street trees and canopy) and are marked ASSUMED in NOTES.md. Plausible for a 1912 Foursquare. |
| Roofs | 5 | Round-1 #1 is fixed. The audit finds no cap-to-stack COPLANAR rows, and `chimtop.png` shows clean concrete caps with the clay pot on SB. The top-down ray grid finds **0 holes**. |
| Garage | 5 | Round-1 #3 is fixed. The door is now 3.05 m (GG v 30.28–33.33), about 64% of the 4.76 m gable front, or about 70% with its casing. That is consistent with both panos (`garage.png`, `gap.png`). Brick walls, white rakes, a square louvre and a dark shingle roof. |
| Ground contact | 5 | Every wall skin and massing base is 0.3–2.9 m into the DEM, and no glass is buried. The portico floor is at 31.05 with 4 risers down to the walk at about 30.4. The back stoop lands in the yard at 30.6. The garage door bottom is 1–6 cm into the driveway. Every HIGHSILL row is an intended upper, arched, transom, dormer or lantern light. |
| Model quality (web) | 5 | `hero.py stats` ok. 3,834 of 60k tris. `MAT_Glass` is the only glass and the only material without back-face culling. SHADOW 418 of 3,000. COLLIDER 2,897 of 16,000. Detail and sign objects are `cm_collide = 0`, and every mesh has UVs. The only COPLANAR rows left are three buried massing bottoms at z 27.87 (`M_Main_Walls` against chimneys NW, NE and SB), which can't be seen. `normchk`: 143 faces checked, 1 suspect. It is the same false positive as in round 1 (`F_Entry` concrete stoop back face at u 373.91, v 27.10, hidden inside `F_RW_N_skin`), so 0 normals are flipped. |

## Lidar metrics

`hero.py verify devon_1094`, re-run 2026-12-11. Identical to round 1 and to the builder's `hero/verify.json`:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.039 m (66 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.236 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.037 m | |
| iou_lidar (raw) | 0.4978 | |
| iou_lidar_tolerant | **0.6397** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.7018 | OSM traced roughly the eave outline, shifted 0.25 m N |
| cells lidar-only > 1 m | 165 | trees and shrubs |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 40.02 / 39.94 | 40.02 is the SB clay pot (seen head-on) |

**The IoU waiver is still fair.** The round-1 fixes changed nothing measurable. The lidar-only sample cells lie S, SW and
W of the walls and on the front lawn, under the crowns that every pano and the satellite view show. `src/audit.py` puts
all of them in tree or shrub classes, and none is inside the model or the OSM outline. The builder's 2026-12-11
re-check of the returns 0–2.5 m outside the eaves found only non-planar returns, spread 1.2–2.2 m in z: a shrub, not a
missed porch roof. Waiver text for the export:
`--accept-iou "tree canopy round the house (street trees on the front lawn, large crowns S, SW and W toward the Greek Quad) and shrubs W of the rear wing: all lidar-only cells are trees, none inside the OSM outline; 0 model-only cells; roof median 0.039 m, p95 0.236 m"`.

`hideProcedural`: none needed beyond the hero's own way. The garage is not an OSM building, and the nearest procedural
building (way/544174107) starts 8 m N of it.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. `SIGN_1` ("1094") still has no style entry, so it will draw near-white on the white entablature.** This is open from
round 1 (#2) and is for the integrate step, not the lane.
- **Where:** `SIGN_1`, `MAT_TrimWhite`, 12 tris, text `1094`. It is a box at u 388.27–388.28, v 21.83–22.17,
  z 33.98–34.12, between the architrave fillet and the cornice lip, so the placement is right (`sign.png`).
- **Cause:** `data/signs.json` has no `devon_1094` key, so `src/render/text.ts` falls back to `HERO_DEFAULT`
  (`#f2f2f2`, no background). The head-on pano shows small dark numerals.
- **Fix (integrate step, shared file):** add
  `"devon_1094": { "SIGN_1": { "text": "1094", "style": { "font": "serif", "colour": "#1e1e1e", "background": "none", "align": "center" }, "source": "Street View Jun 2019, Devon Rd head-on: small dark numerals 1094 centred on the white portico entablature" } }`,
  after `devonshire_1019`. The model itself needs no change.

### LOW

**2. Export: pass the IoU waiver and record the assumptions in the manifest.** This carries over round-1 #7.
- Run `hero.mjs verify` / `all` with the `--accept-iou` text above, so it lands in `metrics.iouWaiver`.
- Manifest note:
  - Assumed: the S wall openings (behind trees); the whole W elevation and the rear wing (under canopy); the garage S and
    W sides; the dormer fronts (window or louvre).
  - The roof is red tile or shingle, judged from the satellite top-down.
  - The garage is not in OSM. It is modelled from the lidar and both panos as part of this hero.

**3. (Note, no fix needed) The S dormer's roof overhang runs into the stacks on either side.** In `M_Dormer_S`, the
`MAT_RoofTileRed` eave at u 378.47–380.60 runs 0.11 m into `M_Chimney_SA` (u ≤ 378.58) and 0.15 m into `M_Chimney_SB`
(u ≥ 380.45). The brick cheeks stop exactly at the stack faces. The real dormer sits tight between the stacks, all
volumes are closed and nothing shows through (`chimtop.png`, `chim_s.png`). Leave it.

## Round-1 defects: status

| # | Round-1 defect | Status | Evidence |
|---|---|---|---|
| 1 | Chimney caps z-fight with the stack tops (MEDIUM) | **Fixed** | No cap COPLANAR rows in `audit.txt`. `F_Roofs` top is 39.93 (NE stack 39.92). `chimtop.png` is clean |
| 2 | `SIGN_1` white on white (MEDIUM) | **Open**, integrate step | Defect 1 above |
| 3 | Garage door narrow (LOW) | **Fixed** | 2.75 → 3.05 m. `garage.png`, `gap.png` |
| 4 | Garage wall/gable and rear-wing fascia slivers (LOW) | **Fixed** | Both COPLANAR pairs are gone. Gable bottom 33.34 = wall top |
| 5 | Lantern hides the fanlight (LOW) | **Fixed** | Lantern glass 33.37–33.69, above the 33.38 fanlight crown. The radial muntins are clear in `door.png` and `front_up.png` |
| 6 | Arched windows' heads brick (LOW) | **Fixed** | White reveals and archivolts in `front_up.png` |
| 7 | Manifest assumptions and waiver (LOW) | Open, export step | Defect 2 above |

The eye-level `w`, `nw`, `sw` and `s` renders are mostly hidden by the DEM rise in front of the camera. That comes from
where I put the cameras, not from the model. The wing and back-door close-ups (`wing_w.png`, `backdoor.png`) cover those
sides.

## Fixes after review (export pass, 2026-12-11)

- **No model changes.** All five round-1 model fixes were already applied by the facade re-run and confirmed above.
  Round 2 found no model defect. Box-projected UVs (1 unit = 1 m) are set on every mesh by `src/facades.py` `box_uvs()`.
- **#1 `SIGN_1` style (medium):** open for the integrate step. `data/signs.json` is a shared file and lanes may not edit
  it. The entry to add is the one given in defect 1, after `devonshire_1019`. The manifest note repeats it.
- **#2 IoU waiver (low):** done. `node scripts/hero.mjs verify devon_1094 --accept-iou "..."` re-ran with the tree
  reason. Results match round 2: `iou_lidar_tolerant` 0.6397 (waived), roof median 0.039 m, p95 0.236 m,
  0 model-only cells, gate_missed [], ok true. The waiver is in `hero/verify.json` (`iou_waiver`) and the manifest
  (`metrics.iouWaiver`). The assumptions are in the manifest `note`.
- **#3 S dormer overhang into the stacks:** left as is, as the review advises.
- Budgets (`hero.mjs stats`): 3,834 tris, 8 materials, glass naming ok, `SHADOW_DEVON_1094` 418,
  `COLLIDER_DEVON_1094` 2,897 (no collapse decimation), ok.
- Export and pack: `public/models/devon_1094.glb`, 144.6 kB, 8 meshes / 8 primitives, 3,822 visual tris (+ `SIGN_1`
  12), `--glass-id` 116 punched glazing tris; `hero/pack.json` ok true.
- hideProcedural: none. The garage is not in OSM; the nearest other OSM building (way/544174107, a private Devon Rd
  neighbour) is 8 m N of the garage and stays procedural.
