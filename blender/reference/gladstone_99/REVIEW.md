# 99 Gladstone Road: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and did not change it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. The renders and the one Chrome session each held a
`render-lock.mjs` slot (owner `gladstone_99`). Scripts in `renders/review/`:
- `audit.py`: object audit (bounds in grid G, bottom against the DEM), massing closure, buried-glass check, coplanar
  scan, lidar-only classification. Adapted from the Boss House review; output in `audit.txt` and `lidar_only.json`.
- `lidar_fit.py`: raw returns (ref.json, 66k points) against the visible model surface by ray cast, binned per roof
  part, plus wall-face returns against each wall line. Output in `lidar_fit.txt`.
- `multi.py`: WORKBENCH renders (top, 8 obliques `obl000`–`obl315`, eye level `front`, `front_sw`, `front_ne`,
  `door`, `sw_end`, `ne_end`, `rear`, `rear_w`, `rear_ne`, `annex`, `annex_up`).
- `probe.py`: faces of named objects inside a grid-G box.

Frame: X east, Y north, Z = NAVD88 − 272. Plan numbers (u, v) are grid G from NOTES.md: origin (654.745, −379.095),
+28.87°, +u NE along Gladstone Rd, +v NW away from the street; the street front is the SE face (wall v −0.50).
Model: `GLADSTONE_99` in `blender/gladstone_99.blend`, built by `src/massing.py` and `src/facades.py`: 30 mesh
objects, 2,316 tris, 8 materials, 1 sign.

Evidence used:
- `hero.mjs verify gladstone_99 --accept-iou` and `hero.mjs stats gladstone_99`, re-run: identical to the facade pass
  (the lane's verify.json, with its waiver text, was restored afterwards).
- Google Street View, viewed only, nothing saved or traced:
  - Jul 2011, pano UBfbk9Em3T1StNiq7bPbIg, heading 331: the SE front head-on.
  - Jul 2011, pano jae62VTt0rKYTL3WhFDkkg, heading 20: road bend, front from the SW with the exterior SW chimney.
  - Jun 2019, pano bsTXse0evSxzZJjZS41uTA, heading 300: the front and NE end from the NE.
- Google Maps satellite / 3D top-down at the site: the roof is almost entirely under canopy. Only the SW hip and the
  front patio (two parked cars) are visible, so the 8 obliques could only be compared for the SW and front parts.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof**, raw returns against the model surface (`lidar_fit.py`): SE slope +0.010 median (567 returns, p5–p95 −0.07…+0.06), NW slope −0.014 (365, −0.08…+0.05), SW hip +0.041 (102), NE hip +0.040 (10), wing +0.002 (121, −0.06…+0.10), NW flat porch roof −0.040 (31). **Walls**, wall-face returns against the massing lines: SE p50 −0.01 (54 returns), NE +0.00 (4), SW +0.08 (23). The skins are 0.06 m proud of these lines, inside the scatter. The 0.168 DSM median is the max-of-cell bias that NOTES.md explains; the raw fit confirms it. Do not move the roof. |
| Massing | 4 | A two-storey brick block under a 22° hip, with a rear wing under its own hip, an exterior SW chimney and a ridge chimney right of centre. SV 2011 / 2019 show the same, including the centre chimney position (my head-on fit puts it at u ≈ 8.9 against the model's 9.0) and the exterior SW chimney with a flue pot (pano jae62, heading 20). One point off because the rear porch roof and the annex are lidar-only interpretations (defects 5, 6). |
| SE front (street) | 5 | Matches the 2011 head-on pano element by element: the short wide upper pair under the eave at the SW end; the taller single left of the door; plain brick over the NE half; the tall ground pair; the white downspout between them; the door under the shingled gabled hood with a white "99" pediment on brackets; the pair right of the door; the service mast and meter; the small white wall vent; the NE corner window; the rock-faced stone from the pair to the NE corner; the round concrete slab; the iron rails and the steps going down NE. Two small colour/trim misses (defects 1, 3). |
| NE end | 4 | SV 2019: corner-window return, the ground pair, two upper windows, a downspout, stone to 36.20 along the whole end and the white basement door with a lamp. The back-corner downspout is assumed. |
| SW end | 3 | The exterior chimney is confirmed (position from 31 lidar returns, form from SV). The windows on both floors (v 0.75, 4.65, 7.00) are assumed: no pano sees this wall behind the chimney and the fenced, wooded side yard. The real chimney steps in (a shoulder) at about eave height; the model stack is a plain prism (defect 7). |
| Rear (NW) + porch | 2 | Nothing of the rear is visible in any public view, so every opening is ASSUMED, as NOTES.md says. The rear porch roof is a measured but noisy plane (defect 5). Plausible, consistent and clearly labelled, but not verified. |
| Roofs | 5 | Brown-grey shingle hip, white boxed eaves with gutters, concrete chimney caps, the SW flue pot, the vent stack and two box vents near the ridge: all visible in the 2011 head-on pano at the modelled positions. |
| Ground contact | 4 | The BURIED-glass list is empty. Every skin and massing foot is 0.3–3.7 m under the DEM. The front door sill (36.15) sits on the stoop landing; the NE basement door is within 0.1 m of grade; the rear door and the porch door are within ±0.1 m. The wing NW door's bottom is 0.13–0.23 m under grade at the wall face (defect 4). The SW chimney's foot (35.11) is 0.3–0.5 m under grade, which is correct. |
| Model quality (web) | 4 | 2,316 / 60k tris; SHADOW 116 / 3,000; COLLIDER 1,626 / 16,000. All 9 massing volumes are closed, with positive volume. Glass naming is ok (`MAT_Glass`, double-sided; everything else is back-face culled). Every detail object has `cm_collide = 0`. `SIGN_1` has `text` "99" (10 tris, `cm_collide = 0`). There are no degenerate faces. Cross-material coplanar overlaps are limited to the rear door casing buried in the stone (defect 2). The 8 materials are exactly the pack cap (defect 8). |

## Lidar metrics

`hero.mjs verify gladstone_99 --accept-iou`, re-run 2026-12-11; unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| cells_compared | 23 | (canopy over most of the roof) |
| roof_residual_median_abs | 0.168 m | ≤ 0.15 ✘ (DSM max-of-cell bias; raw fit 0.002–0.041) |
| roof_residual_p95_abs | 0.232 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.168 m | |
| iou_lidar_tolerant | **0.4208** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.7197 | (OSM outline shifted and 1.3 m too deep; the annex adds area) |
| cells lidar-only > 1 m | 278 | see below |
| cells model-only > 1 m | **0** | ✔ |
| model_max_z / dsm_max | 42.92 (SW flue pot) / 52.67 (canopy) | |

My classification of the 278 lidar-only cells (`audit.py`). All are in the 6 m ring; none is inside OSM.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 250 | tree crowns over the house, the back slope and the annex |
| crown > 14 m above grade | 12 | crown tops |
| solid > 4 m | 9 | front-yard crowns 2.3–5.9 m in front of the SE wall at Z 43–50 (5.8–14 m above grade, above the 40.47 eave), and one cell 17.1 / −4.7 at 40.2 over the road bend. None touches the house. |
| DSM only | 6 | interpolation under crowns |
| low (< 4 m) | 1 | u −2.8, v 0.5, Z 39.05: foliage beside the SW corner (SV 2011 shows only leaves there) |

None of these cells is house structure. **The waiver is fair.** Waiver reason for the export lane, with these counts:
"278 lidar-only cells, none house structure (renders/review/audit.py): 250 multi-return canopy over the house, rear
slope and annex; 12 crown tops; 9 front-yard crowns at Z 43-50 above the eave; 6 DSM-only under crowns; 1 foliage
beside the SW corner; 0 model-only cells; raw-return roof fit median |res| 0.02-0.05 m".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried; the roof and walls sit on the raw lidar to a
few centimetres; the street front matches Street View; the budgets pass.

### MEDIUM

**1. The service mast on the street front is black; the real one is light grey/white.**
- **Where:** `F_SE_detail` (`GLADSTONE_99_TRIM_DETAIL`), `MAT_RailSteel` boxes from `facade_se()` in `src/facades.py`:
  - the vertical conduit at u 11.59–11.64, Z 36.66–39.98;
  - the horizontal run at u 10.35–11.64, Z 39.93–39.98;
  - the gooseneck/lamp bracket at u 10.30–10.42, Z 39.88–40.02.
  The meter box (u 11.48–11.75, Z 36.25–36.66) can stay dark grey.
- **Evidence:** in SV 2011 (heading 331) and SV 2019 (heading 300), the pipe from the gooseneck under the gutter
  down to the meter reads as a pale grey/white pipe against the red brick, like the downspouts. In `renders/review/front.png`
  and `door.png` it is the darkest, most eye-catching line on the front.
- **Fix:** in `facade_se()`, use `WHITE` for the three conduit/bracket boxes, keeping `STEEL` only for the meter. That
  uses no new material.

### LOW

**2. The rear basement door's white casing is buried 5 mm behind the stone face.**
- **Where:** `F_NW_detail`, door at u 12.30 on the main rear wall (`facade_nw()`, `door(..., casing=True)`). The
  casing jambs are at u 11.79–11.87 / 12.73–12.81 and the head at Z 35.06–35.16, with their front faces at
  v 5.845. The `F_NW_skin` `MAT_Fieldstone` face is at v 5.85 (`probe.py`).
- **Evidence:** `door()` places the casing at `W.off .. W.off + 0.025` (0.06–0.085), but on stone walls the face is at
  `STONE_W` (0.09). The casing is invisible and its front sits 5 mm behind the stone face. At distance this can
  z-fight (white through stone), as in the audit's `COPLANAR ('F_NW_detail', 'MAT_TrimWhite', 'F_NW_skin',
  'MAT_Fieldstone')` hit at (12.3, 5.84), Z 35.11.
- **Fix:** give `door()` a `w0` parameter (default `W.off`) and pass `STONE_W` for doors set in stone. Or pass
  `casing=False` there, as the NE basement door already does.

**3. The front windows read flatter than the real ones.**
- **Where:** `window()` in `src/facades.py`: every frame sits inside the reveal (GW … GW + 0.04, behind the skin face).
  Most visible on the SE front's SW pairs (upper u 0.50, ground u 1.95) and on the NE corner window.
- **Evidence:** SV 2011 heading 331 and 20 show a broad white surround on the two SW pairs and on the corner window,
  with a visible white return on the side away from the camera. The surround is flush with or slightly proud of the
  brick. The single windows and the pair right of the door look ordinary.
- **Fix (optional):** for those three windows, add a 0.08 m white surround on the skin face (`W.off` to
  `W.off + 0.03`, `cm_collide = 0` through `db`).

**4. The wing NW walk-out door is set 0.13–0.23 m under grade at the wall.**
- **Where:** `F_WNW_skin` / `F_WNW_detail`, door at u 2.25 (`facade_nw()`, `g_d = gz(2.25, WW_NW + 0.6)`). The sill
  is 33.68. The DEM at the wall face (0.05 m out) is 33.81–33.91 across the door; 0.5 m out it is 33.65–33.69.
- **Fix:** sample the grade at the wall face (`WW_NW + 0.05`) and take the max over the jambs, as for a sill:
  `g_d = max(gz(u, WW_NW + 0.05) for u in (1.80, 2.25, 2.70))`. The door is ASSUMED anyway.

**5. The rear porch roof (`M_RearPorch`) is one plane over noisy, canopy-mixed returns.**
- **Where:** `M_RearPorch`, u 4.47–11.25, v 5.71–8.65; roof z = 37.772 + 0.1535u + 0.0284v (38.6 SW → 39.7 NE).
- **Evidence:** 129 raw returns within ±0.6 m of the model give median +0.018 but |median| 0.099 and p5–p95
  −0.30…+0.35, against 0.02–0.03 on the main roof planes. Binned in 1 m × 0.5 m cells, u 5.5–6.5 rises toward the NW
  (38.8 → 39.4), u 9.5 is flat at 39.6, and u 7.5–8.5 has low cells at 37.8–38.5. That does not read as one shed
  plane. It may be a flat deck or sleeping porch at upper-floor level (~39.0–39.6) with canopy contamination. As
  modelled, the roof at 39.7 covers the upper-floor rear wall to 0.57 m below the soffit, which is unusual.
- **Fix:** no geometry change without a view; this is the rear of a private wooded slope and invisible from any
  public spot. Keep it as ASSUMED in the manifest `note`.

**6. The annex (way/544174033) is a blank, doorless brick box.**
- **Where:** `M_Annex` + `F_Annex_coping`, u 16.94–21.86, v 18.60–23.89, Z 24.50–28.80. It stands 1.8–3.9 m above the
  sloping grade (DEM 24.9–27.0), 12 m behind the house (`renders/review/annex.png`, `annex_up.png`).
- **Evidence:** its height comes only from the absence of returns below 28.85 inside the outline (10 raw returns
  within 0.6 m of the top; 694 canopy returns over it). No imagery shows it. The workflow notes call way/544174033
  a porch/chimney/annex "on the same parcel"; the massing pass found it detached and 8–10 m downhill.
- **Fix (optional):** one plain door (0.9 × 2.0) in `MAT_TrimWhite` on the downhill (NW, v 23.89) face at grade, so it
  reads as a shed or garage rather than a solid block. Either way, hide way/544174033 in the manifest
  (`--hide way/544174033`), as NOTES.md says.

**7. The SW chimney has no shoulder.**
- **Where:** `M_Chimney_SW`, u −1.12…−0.40, v 1.95…3.45, Z 35.11–42.68, uniform.
- **Evidence:** SV 2011 heading 20 shows a wider breast below about eave height, stepping in with a sloped shoulder
  to the stack that rises past the hip. The lidar returns (u −1.07…−0.31, v 1.92…3.52) only see the stack.
- **Fix (optional):** widen the part below Z ≈ 40.3 by ~0.15 m on each side in v (v 1.80…3.60), with a short sloped
  `MAT_BrickRed` cap. Keep the stack as measured. Shadow/collider are unaffected (the stack stays in `_MASSING`).

**8. The materials are at the pack cap.**
- There are 8 materials, so 8 meshes after pack, which is the `model-pack.mjs` limit. Any fix above must reuse
  `MAT_TrimWhite`, `MAT_BrickRed` or `MAT_RailSteel`; do not add a 9th.

**9. Same-material coplanar overlaps (no visible flicker expected).**
- Brick sills against brick skins at the window rows (`F_*_detail` vs `F_*_skin`, Z 39.05 / 36.55); the massing
  bottoms of `M_Main` and `M_Wing` at 32.57 (buried); the white fascias of `M_RoofMain` and `M_RoofWing` where the
  wing's SW hip meets the main SW hip at u −0.98, v 2.65. All are same-colour or buried. No fix needed.

**10. Site items (landscape, not this hero):**
- The front-yard crowns at Z 43–50 and the canopy over the whole lot.
- The black iron fence along the front and the NE side, the concrete walk from the road, and the brick patio.
- At integration, run `tree_hero_clash.py --hero gladstone_99`. The canopy is directly over the roof, so expect
  clashes on the trunks around the house.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify gladstone_99 --accept-iou "<reason>"` with the reason above (or the lane's
  shorter one). Leave the roof on the points: the raw fit is 0.002–0.041 m.
- **Fix order:**
  - Defect 1 (recolour the mast), then 2 (door casing in stone) and 4 (wing door sill).
  - Optionally 3, 6 and 7.
  - All of these are in `src/facades.py`, except 7, which is in `src/massing.py`.
  - Re-run `facades.py`, then `verify --accept-iou …`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: `BURIED` must stay empty, and the `F_NW_detail` / `F_NW_skin` cross-material
    coplanar hit must be gone.
  - Re-render `front` and `door` with `multi.py … front door` inside the render lock.
- **Manifest:** `--hide way/544174033`. In `note`, record that the rear, the SW-end windows, the rear porch and the
  annex are assumed.

## Fixes after review (export lane, 2026-12-11)

All in `src/facades.py` (backup `src/facades_preexport.py.bak`), re-run headless; still 8 materials.

1. **Service mast (MEDIUM):** the conduit, the horizontal run and the lamp bracket are `MAT_TrimWhite`; only the meter
   (u 11.48-11.75) stays `MAT_RailSteel`.
2. **Rear basement door casing (low):** `door()` takes `w0` (default `W.off`); the NW door at u 12.30 passes `STONE_W`, so
   its casing sits on the stone face. The `F_NW_detail` / `F_NW_skin` (TrimWhite / Fieldstone) coplanar hit is gone
   (`renders/review/audit_after_fix.txt`); `BURIED` stays empty.
3. **White surrounds (low):** new `surround()` adds a 0.08 m flat white surround (sides + head, W.off..W.off+0.03, detail
   mesh) on the front SW upper pair, the front SW ground pair and the front leg of the NE corner window.
4. **Wing walk-out door (low):** `g_d = max(gz(u, WW_NW + 0.05) for u in (1.80, 2.25, 2.70))`; the door sill is now 33.98
   (was 33.68), on grade at the wall face.
5. **Rear porch (low):** no geometry change; recorded as ASSUMED (possibly a flat deck / sleeping porch) in the manifest note.
6. **Annex (low):** one plain 0.9 x 2.0 `MAT_TrimWhite` door at grade (24.89) on the downhill NW face (v 23.89, u centre
   19.40), non-colliding detail. way/544174033 is in `hideProcedural`.
7. **SW chimney breast (low):** `F_ChimneyBreast_SW` (FACADE_SW, `MAT_BrickRed`, 12 tris) widens the chimney by 0.15 m each
   side in v (v 1.80-1.95 and 3.45-3.60, u -1.12 to the skin face) from its foot (35.11) to a sloped shoulder rising from
   39.95 to 40.20 at the stack, under the 40.27 soffit. The stack and the massing are unchanged (done in facades.py, not
   massing.py, so the shadow proxy and the lidar fit are untouched).
8-9. No change needed.

After the fixes: `hero.mjs verify --accept-iou` unchanged (tolerant IoU 0.4208 waived, roof median 0.168, p95 0.232,
0 model-only cells); stats 2,384 tris, 8 materials, shadow 116, collider 1,688; packed glb 93.8 kB, 8 primitives,
2,374 tris, pack ok. Renders: `renders/export/` (front, door, front_sw, annex, rear; inside the render lock).
