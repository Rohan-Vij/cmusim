# Greek house way/27630035 (Sigma Alpha Epsilon + Alpha Epsilon Pi, 1085 Morewood Ave): independent review

Reviewer pass 3, 2026-12-03, resumed after a pause (the facade lane built the model; this pass did not). Probes and
renders ran from read-only scripts in `renders/review/` (Blender `-b`, no save):
- `audit.py`: object audit, massing closure, coplanar scan, lidar-only classification (output `audit.txt`, and
  `audit_after_fix.txt` after the fixes below; `lidar_only.json`).
- `multi.py`: WORKBENCH renders: `top`, `obl000`..`obl315`, eye level `w_street`, `w_s`, `w_n`, `s_deck`, `n_deck`,
  `forbes`, `sw`, `se`, `e_lot`, `ne`, `n_end`, `nw` (after the fixes: `after/forbes`, `after/n_deck`, `after/w_s`).
- `coplanar_probe.py`: lists the face pairs behind the audit's cross-material coplanar hits.

Every render and the Chrome session held a `render-lock.mjs` slot (owner `greek_house_27630035`).
Frame: grid G from NOTES.md (-22.7 deg): u across the house (larger u = ESE, toward Alumni House), v along Morewood Ave
(larger v = NNE). Note: `top.png` comes out rotated 180 deg (camera up vector), so the wing appears on the right.

Evidence:
- `hero.mjs verify` / `stats`, re-run: identical to the facade pass before the fixes.
- Google Maps, Dec 2026, viewed only (nothing saved or traced): 3D obliques from the S (heading 15-20, tilt 50-72) and
  from the N (heading 200); Street View Forbes Ave Nov 2024 at 40.444545, -79.942593, heading 25.
- CMU fraternity history (https://www.cmu.edu/fsl/about/history.html): SAE and ATO moved into a 1957 duplex on the
  corner of Morewood and Forbes. This is the identity source the NOTES lacked.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.02 m, p95 0.26, 0 model-only cells, 295 cells compared. Walls on the lidar wall-face returns (NOTES table); the model follows the lidar, not the OSM outline that sits 0.4-1.1 m E. |
| Massing | 5 | Google 3D S and N obliques match `obl*` / `top`: long flat-roofed block, the W wing as two raised brick stair towers with a stucco recess, both raised terraces (N one with a stair), the E chase, two rooftop units with ducts at the N and S ends and the small vents in the middle. |
| W front (Morewood) | 4 | Matches the NOTES' Street View reading: tower / stucco layout, 3 bronze sliders per floor per stucco bay with AC units, the N storefront and SAE door under the "1085" canopy, the AEPi door and canopy in the S re-entrant corner, crests and letters as sign panels. The letters themselves are flat panels (the runtime draws the text). |
| S end (Forbes) | 3 -> 5 | The Forbes pano and Google 3D show the S end as blank red brick with only the stacked blue "ΑΕΠ" letters near the W corner (letters measured z 18.0-21.4 vs modelled 18.6-21.7: fine). The model had an assumed column of 3 white sliders at u 244.6, where the pano sees plain brick E of and above the tree (defect 1, fixed). |
| E side (lot) | 4 | Window rows / columns, AC units, exhaust hoods, meters, flue on the chase and condensers follow the E pano; positions ±0.3 m (wide-angle pano). |
| N end | 3 | Never seen at eye level (trees and the neighbour 15 m N block it in Street View and Google 3D); the one window column at u 240.0 stays assumed and is said so in the manifest note. |
| Roofs | 4 | Membrane, coping, raised tower parapets, units, ducts, vents all on the lidar. Coping had small coplanar strips against the tower parapets (defect 3, fixed). |
| Ground contact | 5 | Skins 0.3-0.8 m under the DEM everywhere; doors on the decks (15.05 / 15.00, the lidar DSM over the terraces); both stairs reach grade (2 risers to 14.67, 9 risers to 13.49). |
| Model quality (web) | 4 -> 5 | 4,418 / 60k tris, 8 visual materials (+ `MAT_SignPanel` on sign nodes), glass named `MAT_GlassDark` (double-sided), opaque culled. SHADOW 412 / 3k, COLLIDER 3,392 / 16k, no collapse. All massing volumes closed. Cross-material z-fighting on every W sill and both deck thresholds (defect 2, fixed). |

## Lidar metrics (after the fixes; unchanged by them)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.26 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar_tolerant | 0.8581 | ≥ 0.95 gate (waived), ≥ 0.97 target ✘ |
| cells_lidar_only_beyond_1m | 103 | |
| model_max_z / dsm max in footprint | 26.24 (flue cap) / 25.81 | the flue pipe is thinner than a DSM cell |

`audit.py` classification of the 103 lidar-only cells (raw points per cell): 49 multi-return tree crowns, 41 low (< 4 m)
shrubs / conifers along the wing's W face and beside both terraces, 9 dense crowns > 4 m (the Forbes tree row S of the
house, a tree on the Morewood face, shrubs NW of the N wall), 4 DSM-only edge cells at the SW corner. None is house
structure; the waiver is fair and now sits in `verify.json` and the manifest.

## Defects (priority order)

No HIGH defects.

### MEDIUM

1. **S end has a window column the real wall does not have.** `F_S_End_skin` / `F_S_End_detail`, 3 white sliders at
   u 244.6, v 67.85, rows 16.3-17.35 / 19.05-20.15 / 21.8-22.9. Forbes pano (Nov 2024, heading 25): the wall E of the tree
   and above it is blank brick up to the coping; the Google 3D S oblique shows no openings on that face either.
   Fix: drop the three `window()` calls on `S_End` in `facades.py`; keep `SIGN_5`.
2. **Cross-material z-fighting at every window sill and at both deck thresholds.** Each hole's bottom reveal (`skin()`
   rect_z at the sill height, w 0.02-0.12) lies in the plane of the sill box top (w 0-0.16): stucco vs `MAT_DarkBronze` on
   all 15 W sliders (`F_W_S_skin`, `F_W_N_skin`, e.g. (235.17, 75.1) z 21.8), brick vs brick on the E / N ones. The storefront
   and SAE door reveal (`F_W_N_skin`, z 15.00, u 235.88, v 93.3-97.9) and the AEPi door reveal (`F_TowerS_S_skin`, z 15.05,
   u 234.05) lie in the deck slab tops (`F_Terraces`, `MAT_Concrete`). Fix: no bottom reveal for holes with a sill; door
   and storefront holes start 1 cm over the deck.

### LOW

3. **Coping faces coplanar with the tower parapets.** `F_Coping` back faces at w = -pw (e.g. u 226.8, z 24.80-24.82) and the
   24.38 -> 24.82 step faces at u 226.8 (v 76.6-76.9 and 90.8-91.1) lie in the inner faces of `M_TowerParapet_S/_N` /
   parapets. Fix: back faces and step faces 1 cm toward the roof.
4. **Duplicate chase coping.** `F_Chase_E_detail` carries a dark coping box whose top (25.94) coincides with `F_Chase_cap`
   (same material). Fix: drop the detail one.
5. **N end window column assumed** (u 240.0, `F_N_End_detail`). Not verifiable from any imagery found; keep and say so in
   the manifest note.
6. **Identity.** The NOTES had no source and guessed a 1970s-80s date. CMU's fraternity history gives the 1957 SAE / ATO
   duplex at Morewood and Forbes. Name the manifest "Sigma Alpha Epsilon and Alpha Epsilon Pi House" and cite the source; note
   the stale "Sigma Nu" Google pin.
7. **Not modelled (accepted):** the ground-level light panel / door on the S end behind the Forbes fence (seen through the
   tree, unclear what it is), downspouts, the Morewood lawn steps and lion statues, the Forbes fence, dumpsters and bike rack
   (landscape).

## Fixes after review (pass 4)

All in `src/facades.py` (re-runnable; re-execs `massing.py`, saves):
- Defect 1: the `S_End` window column removed (comment cites the pano and Google 3D). FACADE_S is now 2 tris + `SIGN_5`.
- Defect 2: `window()` holes carry a no-bottom-reveal flag that `skin()` honours; `door()` and `storefront()` holes start
  1 cm over the deck (leaf / glass still start at the deck, hidden behind the threshold).
- Defect 3: coping `pw` + 0.01 (back faces 1 cm off the parapets); the tower step faces moved 1 cm toward the lower side.
- Defect 4: the chase-face coping in `F_Chase_E_detail` removed (`F_Chase_cap` stays).
- Defects 5-6: manifest note and name (`data/heroes/greek_house_27630035.json`), NOTES.md identity updated.

Checks after the fixes:
- `audit.py` -> `renders/review/audit_after_fix.txt`: the only cross-object coplanar pairs left are same-material massing
  overlaps (parapet boxes vs `M_Walls`, hidden under the skins and coping) and `M_Walls` vs the N plinth's N face
  (brick / brick, behind `F_N_End_skin`). No cross-material pair remains.
- `hero.mjs verify --accept-iou "<waiver>"`: median 0.02, p95 0.26, IoU 0.8581 (waived), 0 model-only, gate ok.
- `hero.mjs stats`: 4,418 tris, SHADOW 412, COLLIDER 3,392, glass naming / signs ok.
- `hero.mjs export` + `pack --glass-id`: `public/models/greek_house_27630035.glb`, 168.8 kB, 8 meshes / 8 primitives,
  4,346 tris, 8 materials, `pack.json` ok.
- Renders `renders/review/after/forbes.png` (blank S end with the letters panel), `after/n_deck.png` (storefront and door
  thresholds clean), `after/w_s.png`.
