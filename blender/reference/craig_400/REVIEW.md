# 400 S. Craig St. (`craig_400`, OSM way/121054817): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved. Every
check ran from read-only scripts in `renders/review/` (Blender `-b`, no `save_mainfile`). The render burst and the Chrome
session each held a `render-lock.mjs` slot (`craig_400`), released straight after.
Model: `CRAIG_400` in `blender/craig_400.blend`: 43 mesh objects, 1,708 tris, 12 materials, built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The numbers match NOTES (`hero/verify.json`, `hero/stats.json`).
- `renders/review/audit.py` → `audit.txt`: per-object bounds in grid G, materials, `cm_collide`, base vs DEM, massing
  manifoldness and volume, buried-glass scan, coplanar scan, and a classification of every lidar-only cell.
  `renders/review/coplanar_g.py` → `coplanar_g.txt` repeats the coplanar scan with boxes taken in grid G. The world-axis
  scan in `audit.txt` reports false overlaps for faces that only touch, because the grid is rotated 4.9°.
- WORKBENCH renders in `renders/review/` (`multi.py`):
  - `top` and `obl000`…`obl315`
  - street level: `st_front`, `st_ne`, `st_se`, `st_north`, `st_nw`, `st_lot`
  - close-ups: `cu_steps`, `cu_porch_n`, `cu_door`, `cu_side_door`, `cu_up_front`
  - aerials: `air_ne`, `air_nw`
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `tUg2M…` (319 S Craig), heading 275, fov 70: the full Craig front.
  - Street View Sep 2026, pano `V-S-c…` (315 S Craig, the NE corner of Craig / Filmore), heading 235 at fov 60 and
    heading 222 at fov 30: the porch, the steps, the signs and the Filmore face.
  - Google 3D top-down, and an oblique looking E from over the west lot.
  - The panos I tried on Filmore St west of the building were mis-oriented user photospheres. So I did not
    independently check the west face and the notch at street level. For those I rely on the top-down view and on
    NOTES' Nov 2024 panos.
- Ownership: OSM tags (`amenity=restaurant`, `name=BAO (CMU)`, toasttab `bao-cmu`), the CMU master building list 2019
  (no 400 S. Craig), and a web search that found no CMU or other owner record. I agree with NOTES: **`"cmu": false`**.
  "CMU" is only the restaurant's branch name.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.03 m, p95 0.51, bias −0.03, `cells_model_only_beyond_1m` 0, `iou_osm` 0.92. The IoU gate is missed (`iou_lidar_tolerant` 0.6685), but every lidar-only cell is explained (see below). The waiver is justified. |
| Massing | 5 | Google top-down matches: the NW notch, the low NE porch roof, the white annex at the SW corner, and all 5 RTUs plus the south-edge vents in the right places (RTU_3 NW, RTU_4 NE, RTU_2 centre, RTU_1 on the S edge, RTU_5 W). Coping height and the flat roof agree with the lidar. |
| E face (S. Craig) | 4 | SV `tUg2M…` h275 matches: two plate-glass bays under the first two awnings, a blind third bay with a flyer cluster, three red awnings of near-equal width, the light band at awning-top level, a light coping, rowlock sills, and a base that grows toward the south. The awning wording is right. Only small items differ (defect 4). |
| NE porch | 4 | Steps, landing, skirt with white trim, brown railing, white sign box over the white band, grey stone back wall with framed poster, and a glazed door at the SW inner corner all match SV `V-S-c…` h222. Wrong: a black steel post at the canopy corner that SV does not show (defect 1). |
| N face (Filmore) | 4 | Seven tall dark windows, the side door with transom, the continuous head band and the mid band between the openings all match SV h235/h222. Window centres are good to the ±0.3 m that NOTES gives (street trees hide some). |
| W face / notch / annex | 4 | Tan block, notch doors, gooseneck lamp and white panel annex agree with NOTES' Nov 2024 panos and with the top-down view (white box at the SW corner, notch at the NW). I could not see them at street level myself (see Evidence). |
| Roofs | 4 | Membrane, coping ring, RTU louvres and fan grilles are right. The roof hatch has no lidar support (defect 3). |
| Ground contact | 5 | Every skin starts 0.4–1.5 m below the DEM and the massing goes to 5.43. The porch post base is 0.07 below grade. Back-door sills 6.99/7.00 against lot grade 6.96/6.99. No buried glass. Nothing floats in any street render. |
| Entrances & approach | 4 | All four entrances are present at the right level. Main: 4 risers of 0.175 m from the S. Craig sidewalk (DEM 6.18 at the stair foot) up to the 6.88 landing and door sill. Side door: 6.85 sill over a 6.61 sidewalk, 0.24 m total, one step. Back and service doors are level with the lot. The railing is `cm_collide 0` and does not block the stair. One fault: the post adds a collidable obstacle on the public sidewalk at the corner (defect 1). |
| Model quality | 4 | 1,708 tris (≤ 60k), SHADOW 248 / 3,000, COLLIDER 1,301 / 16,000. Glass naming ok (`MAT_GlassDark`). Shared material names. Massing is closed with positive volumes. No degenerate faces. The grid-G coplanar scan finds only 6–7 cm threshold slivers and hidden same-material contacts (defect 5). |
| Signs | 4 | All five `SIGN_` panels are plain boxes with the real wording: "Dim Sum", "BoBa Tea", "Taiwanese Dishes", "芋见 BAO" and "HANDMADE HEALTHY FOOD\n^4126877777". All are confirmed in SV, and the phone number matches OSM. `SIGN_1` / `SIGN_2` are white panels and will draw white-on-white until `data/signs.json` gets the style entry from NOTES (defect 2). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.51, `roof_bias_median` −0.03, `iou_lidar_tolerant` 0.6685,
`iou_lidar` 0.572, `iou_osm` 0.9193, `cells_lidar_only_beyond_1m` 237, `cells_model_only_beyond_1m` 0,
`gate_missed` [iou], `targets_missed` [iou].

How the 237 lidar-only cells divide up (`audit.txt`, all outside our outline, 0 inside):
- 124 on the attached south neighbour way/324870286.
- 56 multi-return tree cells (the Filmore St street trees, v 13–16).
- 38 under 4 m:
  - a solid strip at u 32.2–35.4, v 1.4–12.4, h 2.6–3.7 m with flat single returns. This is a high vehicle parked at
    the S. Craig curb in the 2024 flight.
  - two cells at u 28.5–29.5, v 13.7, h 3.0–3.3. These are the one-way / stop sign plates on the Filmore curb.
- 10 solid over 4 m on Filmore (u 0.5–22.5, v 13–16, spread up to 1.5 m): tree crowns. There is also one single
  return at (−9.3, 6.0), h 9.1, in the west lot: a light pole.
- 9 DSM-only cells.

The worst roof cells are model 10.87 vs DSM 11.3–11.9 at the edges of RTU_2 and RTU_5. These are 1 m DSM smear off
the units, and the masked IoU is 1.0. The one model-high cell, (−304, 16) at model 11.42 vs DSM 10.90, is the roof
hatch (defect 3).

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. `F_Porch_post`: a black steel post under the canopy corner that the imagery does not show. It is a collidable
obstacle on the public sidewalk.**
- **Where:** `F_Porch_post` (`CRAIG_400_FACADE_E`), at u 29.27–29.43, v 12.27–12.43, Z 6.18–9.60, world ≈ (−286.05, 23.63).
  facades.py lines 449–453. It has no `cm_collide`, so it goes into the collider.
- **Evidence:** SV Sep 2026 `V-S-c…` h222 fov 30 (sharp) shows a cantilevered white canopy. Nothing stands under its
  NE corner, and the railing's corner post stops at the top rail. The only poles near the corner are the one-way /
  stop sign pole on the Filmore curb about 3 m further NE and the "DO NOT BLOCK" sign pole on the S. Craig curb south
  of the steps. Both are street furniture, not part of the hero. The post also sits 0.35 m north of the north wall
  line, outside the building on the Filmore sidewalk.
- **Fix:** delete the `PP` block (facades.py 449–453) and re-run facades.py. `M_PorchCanopy` / `M_PorchRoof` need no
  support. If a sign pole is wanted, it belongs in the landscape spec.

**2. `SIGN_1` / `SIGN_2` draw white text on white panels unless `data/signs.json` gets the craig_400 entries.**
- **Where:** `SIGN_1` "芋见 BAO" (u 29.75–29.78, v 9.37–12.38, Z 9.86–10.69) and `SIGN_2` (Z 9.28–9.74), both
  `MAT_PaintWhite`.
- **Evidence:** SV h222: dark plum letters on a white box, and dark grey letters on the white band below it. The
  runtime's default hero sign style is white lettering.
- **Fix:** this is not a model change. At the integrate step (the lane may not edit `data/signs.json`), add the JSON
  block from NOTES "Sign styles". Check that the CJK glyphs render with the canvas fallback font. If they do not,
  keep the panel and change only the style. Never fake the glyphs.

### LOW

**3. The roof hatch has no lidar support.**
- **Where:** `F_Roofs`, hatch box at u 10.2–11.1, v 5.6–6.5, Z 10.82–11.42, world ≈ (−304.15, 15.77). facades.py line 594.
- **Evidence:** the DSM cell (−304, 16) reads 10.90, which is bare roof, while the model reads 11.42. A 0.9 m box
  standing 0.55 m tall would raise a max-surface 1 m DSM. This is the only model-high cell. Nothing hatch-like is
  clear there in the Google top-down view.
- **Fix:** either remove the hatch or lower it to a 0.15 m curb, or move it to a spot where the DSM and imagery show
  one. Re-run verify (p95 should not change).

**4. Small material and detail mismatches on the S. Craig / porch side.**
- **Porch entry door** (`F_PS_skin` / `F_PS_detail`, u 26.80–27.80, v 9.37, world ≈ (−287.84, 20.49)): in SV it
  reads as a dark brown wood-framed glazed door. The model frames it in `MAT_MullionDark`. Optional fix: frame the
  door leaf in `MAT_WoodRedBrown` (darkened) and keep the sidelight dark.
- **Door orientation:** the door sits in the porch S wall, facing north. SV h222 agrees: plain brick is seen to the
  left of the door and the stone wall to the right, so the inner corner falls between them. A frontal view from
  Filmore would settle it, but I could not get one. No change asked.

**5. Door thresholds are coplanar with the wall face below them (6–7 cm z-fight slivers).**
- **Where** (`coplanar_g.txt`; `MAT_MullionDark` threshold face on the wall-face plane):
  - `F_PS_skin` at v 9.37, u 26.80–27.80, Z 6.82–6.89, world ≈ (−287.84, 20.49)
  - `F_N_skin` at v 12.12, u 12.0–13.1, Z 6.79–6.86, world ≈ (−302.77, 21.98)
  - `F_NW_skin` at u 1.33, v 10.30–11.25, Z 6.93–7.00, world ≈ (−313.83, 19.69)
  - `F_NS_skin` at v 8.17, u −0.88..0.15, Z 6.94–7.01, world ≈ (−315.31, 16.94)
- **Also:**
  - The railing bottom-rail ends touch the skirt and landing sides (`F_Porch_railing` vs `F_Porch_landing_steps` at
    v 12.0 / u 29.45 / u 28.6 / v 10.95, 2 cm, same material). These are invisible.
  - The `F_W_skin` / annex cap strip at u −2.47, Z 9.65–9.72 is hidden.
- **Fix:** push each threshold 0.01 m proud of the skin face, or inset it 0.01 m. The rest can stay.

## Notes for the export pass

- Manifest: `"cmu": false`. Waiver text along the lines of NOTES: "IoU 0.67: the attached south neighbour
  way/324870286 (124 cells), Filmore street-tree crowns, a high vehicle at the S. Craig curb and sign plates. 0 cells
  inside the outline, masked IoU 1.0."
- Viewpoints: the NE corner of Craig / Filmore looking SW (the porch and sign), and the far kerb of S. Craig looking W.
- The landscape hand-off in NOTES stands: the lamps with baskets, the Filmore trees, the lot fence and parking, the
  planter, the trash can, the bike racks, and the sign poles.

## Fixes after review (export pass, 2026-12-13)

All edits are in `src/facades.py` (re-run headless; it re-runs massing.py, rebuilds the facades, box UVs, verifies, saves).

| Defect | Severity | Fix |
|---|---|---|
| Black steel post under the porch canopy's NE corner (not in Street View; collidable on the Filmore sidewalk) | medium | Removed the `F_Porch_post` block. The canopy is cantilevered, as in the Sep 2026 corner view. The curb sign poles stay a landscape item. |
| `SIGN_1` / `SIGN_2` white panels would draw white-on-white | medium | Not fixable in this lane (data/signs.json is shared). The `craig_400` style block in NOTES.md "Sign styles" must be added at the integrate step; check the CJK glyphs of `SIGN_1` render with the canvas fallback font. |
| Roof hatch with no lidar support (the only model-above-lidar cell, (-304, 16)) | low | Removed. That cell is gone from the worst-cells list. |
| Porch entry door frame was dark aluminium | low | The glazed door leaf frame now uses a new `MAT_WoodDarkBrown` (0.20, 0.11, 0.07); the sidelight stays dark. `door()` takes `m_frame`. Position unchanged. |
| Door thresholds coplanar with the wall below (z-fighting strips) | low | Each threshold's front face now sits 0.01 m proud of the skin (w = OFF + 0.01), for all four doors. |

After the fixes: 1,678 visual triangles in the .blend (1,622 after pack), 13 materials, 42 objects. `hero.mjs stats` ok:
shadow proxy 248, collider 1,271 (no collapse). `hero.mjs verify` ok with the IoU waiver: `iou_lidar_tolerant` 0.6685,
`roof_residual_median_abs` 0.03 m, `roof_residual_p95_abs` 0.46 m (was 0.51), `cells_model_only_beyond_1m` 0,
`iou_osm` 0.9193. Pack: `public/models/craig_400.glb` 86.6 kB, 8 meshes / 13 primitives, `"ok": true`.
Manifest `data/heroes/craig_400.json`: `cmu: false`, no `hideProcedural` (the south neighbour way/324870286 is a
separate private building), three eye-level viewpoints (S Craig front, the corner porch, Filmore).
