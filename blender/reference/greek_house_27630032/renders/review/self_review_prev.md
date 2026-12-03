# Phi Delta Theta House (`greek_house_27630032`, OSM way/27630032): review

Pass 3, 2026-12-03. Note: this lane had no way to start a separate reviewer agent, so this is a skeptical review by the
lane that resumed the facade pass (it did not build the massing or the first facades draft). A later independent pass
can replace it. The model was changed only by the fixes listed at the end.

Frame: grid G as in NOTES.md (`u = x cos + y sin`, `v = -x sin + y cos`, TH = -24.0 deg).

## Evidence

- `node scripts/hero.mjs verify greek_house_27630032`: roof median 0.01 m, p95 0.12 m, bias 0.00, 0 model-only cells,
  `iou_lidar_tolerant` 0.718 → gate passed only with `--accept-iou` (trees; reason in `hero/verify.json`).
- `node scripts/hero.mjs stats greek_house_27630032`: ok. 5,963 tris, 180 objects, 7 materials, glass naming ok, no signs,
  SHADOW 506, COLLIDER 4,736 (no collapse).
- `src/lidar_only.py`: 415 lidar-only cells, 291 tree-like (std > 0.6 m), 114 flat-ish (canopy tops over the N drive and
  the E end, 4-9 m above grade with zmax to 31), 10 empty. Nothing points at missing structure.
- Check renders `renders/facades/` (Workbench, `--hide-ref`): pano-position views `sv_w_morewood_ave`, `sv_n_drive_205`,
  `sv_n_drive_150`, `sv_n_morewood_pl`, `sv_e_end`, aerials `air_s`, `air_n`, `air_w`, close-ups `shed_w_roof`,
  `n_drive_grille`.
- Google Maps viewed only (nothing saved), inside a render-lock slot: Street View Apr 2023 Morewood Ave pano (heading 80)
  and Nov 2020 1057 Morewood Pl pano (heading 205, zoomed on the W block N face).
- Ray casts (`scene.ray_cast`) along the streaks in `shed_w_roof.png` and a sliver-face scan of every mesh (none > 3 m long
  and < 2 cm wide).

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.01 m, p95 0.12 m, 0 model-only cells; every roof level, bay top, chimney and shed slope from the raw points. |
| IoU / lidar fit | 3 (waived) | 0.718 < 0.95; the deficit is canopy (big Quad trees S, the N-drive tree, the E-end crown), checked in raw points. The OSM outline is coarse (iou_osm 0.71). |
| Massing | 5 | Split-level W / E blocks, two sheds with the right slope directions, five bays, chimney, three annexes, stair-tower curb all lidar-backed. |
| W end (Morewood Ave) | 4 | Clerestory under the dark fascia, F3 windows and buff band on the W shed face, one-storey annex in front, wing W face with a window column and a ground-floor window under a concrete lintel band. The 2023 pano is privacy-blurred over the N half; the column / lintel positions on the wing are within about 1 m of the 2023 view. |
| N side (service drive) | 4 | Matches the 2020 pano: projecting stair tower with a 3-light window and AC unit, buff band E of it, chimney stack, slot in the light well, service doors, E block N entrance with round grille. Missing on resume: the second round grille on the W block N face (fixed). Upper windows W of the tower are behind the big tree; their count is assumed. |
| E end | 4 | Blank brick with the NE condenser and meter box, as in the Morewood Pl E pano. |
| S side (Quad) | 2 | Under tree canopy in every view; openings repeat the N typology (assumed). Plausible, unverified. |
| Roof | 4 | Light standing-seam shed tops, dark seam roof on the NW extension, RTU, hatches, chimney cap, metal copings. Shed top material is light grey in the obliques; seam vs membrane unconfirmed. |
| Ground contact | 5 | Skins run 0.35 m below the lowest DEM under each wall; doors sit 0.12 m above local grade on concrete steps; no floating sills in any render. |
| Model quality | 4 | 7 materials, shared names and colours with the other Quad houses, box UVs on all 180 meshes, details `cm_collide = 0`, no slivers. Copings overlap at corners (offset 2 mm to avoid z-fighting). |

## Defects

| # | Severity | What | Where | Fix |
|---|---|---|---|---|
| 1 | medium | Round wall exhaust grille W of the W block N double door missing (2020 N-drive pano shows it next to the double door at door-head height) | `F_WBlk_N_detail`, u ~235.9, v 215.12, z ~ grade + 2.1 | add `round_grille` there; drop that door's wall light (none in the pano) |
| 2 | low | S (Quad) face openings are assumed | `FACADE_S`, all S walls | none possible without imagery under the canopy; documented in NOTES |
| 3 | low | Upper-floor window count on the W block N face W of the stair tower is assumed (behind the N-drive tree) | `F_WBlk_N_skin`, u 232-241 | keep; one F2 and one F3 window are visible in the pano and are modelled |
| 4 | low | No lettering / crest | n/a | none seen in any pano; no `SIGN_*` added (letters would have to be real font glyphs) |
| 5 | info | Light streaks across the W block roof in Workbench renders | `shed_w_roof.png` | Workbench shadow-volume artefact of open skin meshes (ray casts hit the membrane); not in the glb, no fix |

## Fixes after review

- Defect 1 fixed in `src/facades.py` (W block N face: `round_grille(w, su(w, 235.85), zsd_w + 2.00, r=0.40)`, double
  door `light=False`). Re-ran the script: 5,963 tris (+18), verify unchanged (median 0.01 m, p95 0.12 m, 0 model-only
  cells, IoU 0.718 waived). `renders/facades/n_drive_grille.png` shows it.
- All meshes have box-projected UVs (1 unit = 1 m, `box_uvs()` in `facades.py`).
