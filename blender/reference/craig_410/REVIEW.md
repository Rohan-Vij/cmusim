# S Craig St storefront (Caliban Book Shop), `craig_410`: independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers per-object bounds in grid G, material slots, massing closure, a scan for
  coplanar same-facing overlaps, `REF_terrain` samples along the front, sides and rear, glass bottoms and material
  settings.
- `multi.py`: WORKBENCH renders with back-face culling on and REF hidden except the terrain:
  - `top`, and 8 obliques `obl000`–`obl315` (0 = from the north);
  - `st_front`, `st_se`, `st_ne` (the facade-pass Street View spots), `st_door`;
  - `rear`, `rear_sw`, `roof_low`, `box_top`.
- `noter.py`: `top_noter` / `st_se_noter`, the same views with the terrain hidden too, to show buried geometry.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_410`).

Frame: grid G from NOTES.md, origin (-312.031, -17.05), rotated 4.7°. +u = east (toward S Craig St), +v = north,
h = Z - 6.05. The model is `CRAIG_410`: 18 mesh objects, 1,348 tris, 16 named materials, `SIGN_1..3`. It is built by
`src/massing.py` and `src/facades.py` (facades re-execs massing).

Evidence:
- `hero.mjs verify craig_410 --accept-iou "..."` and `hero.mjs stats craig_410`, both re-run. The numbers are
  identical to NOTES.md. Note that `hero/verify.json` now carries my placeholder waiver text; the export pass re-runs
  verify with the real reason.
- Google Street View, Sep 2026, 411 S Craig St pano (viewed only; nothing saved or traced):
  - heading 272 at fov 70 (the whole front);
  - heading 262 at fov 30 (the display bay, the raised box, the Caliban front);
  - heading 292 at fov 25 (the dentist bay, its signs, the N pier, the neighbour's red stair).
- Google satellite top-down at 45 m: roof curbs, seams, RTUs and the raised box.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** median abs residual 0.057 m and p95 0.228 m over 163 cells, both targets met. The worst cells are the two vent stubs (model cell max 9.96 / 10.01 against DSM 9.05 / 9.13): sub-cell objects, which is fine. **Outline:** u 0.95..29.50, v -0.40..14.45 with the NW and NE notches, as NOTES describes. `iou_osm` 0.904. **Raised box:** top 9.97, u 27.00..29.48, v 3.50..9.80, matching the lidar p1/p99. |
| Massing | 5 | One-storey slab, the raised front box over the middle bay, three RTUs on the S edge and two vent stubs. All 7 massing solids are closed (0 open edges, positive volume). The satellite view confirms the box at the front-middle and the three grey boxes along the S edge. The NW notch reads as the areaway. |
| East (S Craig St) elevation | 5 | Matches Street View bay for bay, south to north: <br>• Dark brick S pier, then the two-lite display bay (light frame, low transom bar, dark base, plain navy fascia, light coping cap). <br>• Raised box: dark brick corner piers to its top, light grey render face with a projecting band and goosenecks. <br>• Navy Caliban front: recessed brown door by the lamp post, two windows with transoms, the red door with a glazed upper half, the light-framed glass door. <br>• Dentist bay: wood-framed window, dark-framed glass door, aluminium "410" door, black sign over white sign, light cornice cap. <br>• Dark brick N pier with the neighbour's red stair beyond. <br>Proportions and heights in `st_front` line up with the pano at heading 262. |
| S / W / N faces | 3 | **S:** the front pier's brick return is right. The rest is a party wall. **W (rear, car park) and the notch faces:** plain painted block with control joints and a flush coping, plausible from the satellite and 3D. No ground photo exists and no rear door was modelled (see the uncertainties). **N:** party wall under the neighbour's eave. |
| Roofs | 2 | **Plan:** the curb layout in `facades.py` (6 skylight curbs in 2 rows, 1 hatch, seams) matches the satellite well. **Built:** none of it is on the roof. The curbs, the seams and the bottom of the RTU louvres are built about 6 m too low, below the ground (defect 1). In `top.png`, `obl*` and `roof_low.png` the roof is a bare dark membrane with only the RTUs, vents and box. Even after the height fix, each curb panel is exactly coplanar with its rim top (defect 2). The parapet coping, RTU fan grilles and vent rain caps are correct. |
| Entrances & street | 5 | All 5 front doors are present, in the right place and at grade, as NOTES "Entrances" lists and as Street View shows. Thresholds against `REF_terrain` 0.1 m out: <br>• red door: sill 5.39, threshold top 5.40, terrain 5.385; <br>• glass door: 5.39 / 5.40 against 5.393; <br>• recessed wood door: 5.35 against 5.33; <br>• dentist glass door: 5.53 against 5.495; <br>• "410" door: 5.56 against 5.53. <br>Every riser is ≤ 0.04 m. The door leaves are in the colliding skin at w 0.04, behind piers and pilasters that stand only 0.15–0.17 m proud, and nothing blocks the approach. Glass bottoms are all ≥ 0.2 m above the sidewalk except the doors. |
| Ground contact | 4 | **Facades:** the massing base is at 4.82, buried 0.3–0.7 m below the front sidewalk (5.17–5.54) and 1.5 m below the rear car park (6.3–6.7). Every skin starts at that base, so nothing floats. **Roof detail:** it is buried 2–3.7 m below grade (defect 1). With the terrain hidden (`st_se_noter.png`) the buried curb panels show under the building. In the culled terrain renders, thin slivers of the buried seams already leak through (`st_front.png` lower right, `top.png` NE). |
| Model quality (web) | 3 | **Budgets:** 1,348 / 60k tris, SHADOW 132 / 3,000, COLLIDER 1,092 / 16,000. **Materials:** 16 named, no empty slots, glass is `MAT_GlassDark` (double-sided), opaque materials are back-face culled, detail objects have `cm_collide = 0`, and there are no zero-area faces. **Against it:** <br>• `F_Roofs` (colliding) carries 7 buried curb boxes, i.e. collider and visual triangles that can never be seen; <br>• 6 large coplanar z-fight pairs (curb rim vs panel, 1.0–11.2 m² each); <br>• a 4 cm coplanar band where the flush coping ring overlaps the `M_Main` wall top (defect 3). |
| Signs | 4 | **`SIGN_2` and `SIGN_3`:** wording confirmed in the heading-292 pano: "410 Mario Czonstkowsky, DMD / PRACTICE LIMITED TO ENDODONTICS" and "LiveWell DENTISTRY of Oakland". **`SIGN_1`:** "CALIBAN BOOK SHOP" is certain. The second line is assembled from fragments seen through the tree, as NOTES says. **Panels:** all are 10-tri boxes with `text`, and the largest face is the street face. Styles need `data/signs.json` entries at integrate (gold serif on navy, cream on black, blue-grey on white). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.057 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.228 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.5617 | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.9044 | |
| cells_lidar_only_beyond_1m | 334 | explained |
| cells_model_only_beyond_1m | 28 | 0 ✘ (explained) |

**The waiver reason in NOTES.md is fair.** `src/_audit.json` places every lidar-only cell outside our outline: the two
party-wall neighbours, the S Craig street trees and the rear trees. All 28 model-only cells have raw returns whose
median sits on the modelled roof (8.61–8.71). They fail the DSM - DEM > 2.5 m mask only because this one-storey roof
stands 2.0–2.5 m above the raised car park. Moving the walls or the roof would make the model wrong. Fixing defect 1
puts the curbs at most 0.12 m above the membrane, which is inside the lidar noise, so the metrics should not change.

## Prioritized defects

### HIGH

**1. Roof curbs, seams and RTU louvre bottoms are built about 6 m too low, below ground, because `roof()` returns a
height h, not Z.**
- **Where:** `src/facades.py`, the ROOFS section.
  - `roof = MS["roof"]` is massing.py's `roof(u, v) = 2.589 + ...`. That is **h above 6.05**: the massing loft
    converts it, and `M_FrontBox` / the RTUs use it as h as well.
  - `facades.py` uses it directly as world Z in three places:
    - the curb loop `zr = max(roof(u0, v0), ...)`;
    - the seam loops `zr = max(roof(u0, v), ...)` and `zr = max(roof(u, v0), ...)`;
    - the RTU louvre `zb = roof(u0, v0) + 0.15`.
- **Result:**
  - `F_Roofs` spans z 2.54..10.01 and `F_Roof_detail` z 2.58..10.14 (`audit.txt`).
  - The 6 skylight curbs and the hatch (e.g. the curb at u 12.5–15.5, v 1.4–5.6, panel at Z 2.71 instead of ~8.76)
    and all 5 white seams sit at Z 2.5–2.7. That is inside the massing and 2.4–3.7 m below the sidewalk and car park.
  - The roof shows a bare membrane (`top.png`, `obl090.png`, `roof_low.png`), while the satellite shows a strong
    white grid of 6 raised skylights.
  - Each RTU louvre panel runs from Z 2.84 up to 9.87, through the roof and the ground.
  - The buried curb boxes are in the colliding `F_Roofs`, so they also add dead collider triangles.
  - Seam slivers already leak through the terrain in the WORKBENCH renders.
- **Fix:** in facades.py add `rz = lambda u, v: Z(roof(u, v))` and use `rz` in the curb loop, both seam loops and the
  louvre `zb` (`zb = rz(u0, v0) + 0.15`). Re-run `facades.py`, then confirm:
  - `F_Roofs` and `F_Roof_detail` min z ≈ 8.59;
  - the curbs show in a top render;
  - `hero.mjs verify`: the roof median and p95 stay within target (curb tops are only +0.12 m).

### MEDIUM

**2. Each skylight panel is exactly coplanar with its curb rim (a z-fight over the whole skylight).**
- **Where:** `F_Roofs`, the curb loop in facades.py.
  - The rim is `gbox(RM, u0, u1, v0, v1, zr + 0.10, zr + 0.12, WHITE, "T")`, a top face over the **full** curb
    rectangle.
  - The panel is `gbox(RM, u0 + 0.12, ..., zr + 0.115, zr + 0.12, CURB, "T")`, also a top face at zr + 0.12.
  - `audit.txt` lists 7 TrimWhite / RoofMembraneLight overlaps of 1.0–11.2 m² (e.g. centred at u 14.0, v 3.5 and
    u 7.05, v 10.2).
  - Once defect 1 is fixed these will flicker white and grey from every aerial view.
- **Fix:** raise the panel top to zr + 0.125. Better: build the rim as a 0.12 m ring with `ring_solid` (outer = the
  curb, inner = inset 0.12) so the panel is the only face inside. Re-run `audit.py`: no Trim / MembraneLight pairs.

### LOW

**3. The flush coping ring overlaps the `M_Main` wall tops (a 4 cm coplanar band).**
- **Where:** `F_Roofs`, the main coping `ring_solid(RM, outer, inner, Z_COPE - 0.04, Z_COPE + 0.05, ...)`.
  - The outer offsets are 0 on the S, E, N, W and NW-notch edges, so its outer side faces lie on the massing wall
    planes from 8.69 to 8.73.
  - `audit.txt`: S wall 1.14 m², N 0.87, E 0.57, W (rear) 0.55, NW notch 0.20 + 0.04.
  - It shows only on the rear and the exposed S end (u < 6), where light coping meets grey block. On the E and N it is
    behind the skins and caps.
- **Fix:** start the ring at `Z_COPE + 0.001` (the wall top is 8.73), or push its outer edge out by 5 mm on those
  edges. Pushing it out moves the verify's real-roof edge cells by less than 1 cm.

**4. Same-material coplanar slivers.**
- `F_E_skin` and `F_SR_skin` coping caps overlap at the S corner (u 29.6, v -0.4, Z 8.55 / 8.78; 0.009 m², both
  `MAT_MetalCoping`).
- The `frame()` jambs and transoms of the dentist window and doors overlap at the corners (`F_E_detail`, 0.006 m²
  each).
- Same material on both sides, so nothing visible. Fix only if convenient, e.g. skip the SR coping's "L" end, or end
  the frame bars short of the jambs.

**5. The raised box's side faces are the massing's `MAT_PaintedMasonry`.**
- **Where:** `M_FrontBox`, the S / N / W faces above the roof, u 27.0..29.48, Z 8.64..9.97.
- NOTES says the S side reads grey-blue from the pano south of 411. Painted masonry grey is close enough at sim
  range. Optional: give those faces `MAT_Stucco` so the box reads as one rendered volume.

**6. Hand-offs, not model defects.**
- `data/signs.json` styles for `SIGN_1` (serif, ~#c9a85a on #171c38), `SIGN_2` (cream serif on black) and `SIGN_3`
  (blue-grey sans on white). The runtime defaults would draw them in the wrong colours.
- The landscape items NOTES lists: lamp post, P sign, two street trees, book carts, the iron gate in the S gap, and
  the neighbour's red stair.

## Uncertainties (not scored as defects)

- **Rear wall:** never seen from the ground. Google pins Karen's Book Row on the rear half of the roof, so a rear
  service or public door on the car-park side is plausible but unconfirmed. If the integrator or a later pass finds
  one, it belongs on `F_W_*` at car-park grade (~6.33).
- **`SIGN_1` second line:** only partly legible through the tree.
- **North end of the dentist bay:** v 13.30 against the roof returns at 13.75. The 0.45 m pier difference is not
  visible at sim range.

## Fixes after review

Export pass, 2026-12-13. Every fix is in `src/facades.py`, which is still re-runnable (it re-execs massing, re-applies
box-projected UVs to all 18 meshes, verifies and saves). Check renders (`renders/fix/fixshots.py`, inside a
`render-lock` slot) are `renders/fix/top.png`, `obl135.png`, `roof_low.png` and `st_se.png`. The re-audit (review
`audit.py`) is in `renders/audit_after_fix.txt`.

| # | Severity | Fix | Result |
|---|---|---|---|
| 1 | high | New helper `rz(u, v) = Z(roof(u, v))`, used in the curb loop, both seam loops and the RTU louvre (`zb = rz(u0, v0) + 0.15`). | `F_Roofs` z 8.59..10.01, `F_Roof_detail` z 8.63..10.14 (they were 2.54 / 2.58). In the top render the 6 skylight curbs, the hatch and the white seam grid now sit on the roof. The louvres run from the roof to the top of each RTU. |
| 2 | medium | The curb rim is now a 0.12 m `ring_solid` ring (zr+0.10..0.12), and the light panel top sits inside it at zr+0.11, 1 cm below the rim. | No TrimWhite / RoofMembraneLight overlaps left (there were 7). |
| 3 | low | The main coping ring's flush edges now stand 5 mm proud (the offsets that were 0.0 are now -0.005). | All `M_Main` / coping overlaps are gone. |
| 4 | low | Dropped the 'L' end face of the SR coping. The rear-wall control joints moved out from w 0.004 to 0.012 (a 0.07 m² masonry / dark overlap). | 13 coplanar pairs are left, down from 26. All are ≤ 0.11 m² and use the same material on both faces (coping caps and frame-bar ends), or they are hidden under the coping (`F_NEa_skin` top, 0.015 m²). Nothing visible flickers. |
| 5 | low | `M_FrontBox` slot 0 is now `MAT_Stucco`, so the box reads as one rendered volume. | Its sides above the roof are light grey render. |
| 6 | hand-off | Not a model change. For the integrate step: `data/signs.json` needs SIGN_1 serif ~#c9a85a on #171c38, SIGN_2 cream serif on black, SIGN_3 blue-grey sans on white. The landscape props (lamp post, P sign, street trees, book carts, iron gate, the neighbour's red stair) are for a landscape-area spec. | |

Re-run `hero.mjs verify craig_410 --accept-iou "<NOTES waiver text>"`: roof median 0.039 m (it was 0.057, because
the curbs now fill the cells), p95 0.21 m, `iou_lidar_tolerant` 0.5617 (waived, with the real reason now in
`hero/verify.json`), 28 model-only cells (explained above), ok. Stats: 1,556 tris, SHADOW 132, COLLIDER 1,300 (no
collapse), 16 materials, glass naming ok. Pack: 79.9 kB, 8 visual meshes, 14 primitives, 1,526 tris, `"ok": true`.
