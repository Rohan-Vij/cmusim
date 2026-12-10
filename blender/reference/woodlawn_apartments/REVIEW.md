# Woodlawn Apartments: independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model. I only reviewed it and changed nothing: every probe and render
ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py`: object audit (bounds in grid G, bottom against the DEM, materials, `cm_collide`, UV layers), massing
  closure, buried / high openings, a polygon-clipped coplanar scan across objects, inward-facing wall faces, and a
  0.25 m top-down ray grid over the roof for holes. Output in `audit.txt`. The coplanar test measures plane offsets from
  a local origin (660.51, -284.84, 21.0). With world coordinates around 730 m, the Bramer-style `n . p` offset turns
  float noise in the normals into false hits: the first run reported glass "coplanar" with walls 2-5 cm behind it.
- `rv_probe.py`: dumps the faces of one object inside a grid-G box.
- `multi.py`: WORKBENCH renders, with REF hidden except the terrain:
  - `top`, plus 8 obliques `obl000` … `obl315` (45 m out, 40 m up, named by the world heading the camera looks toward);
  - eye level: `n`, `n_door`, `nw`, `ne`, `e`, `e_door`, `se`, `s`, `sw`, `w`;
  - close-ups: `bay_w`, `bay_s`, `fire`, `notch`, `roof`, `flue`;
  - `ghost1` / `ghost2` (`render_view.py`), which check a streak in `roof.png`. It is a WORKBENCH shadow, not geometry.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `woodlawn_apartments`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.1°). u runs ENE
toward Forbes Ave and v runs NNW toward Margaret Morrison St. Model: `WOODLAWN_APARTMENTS` in `blender/woodlawn_apartments.blend`,
built by `src/massing.py` and `src/facades.py`. It has 48 mesh objects, 6,589 tris, 11 materials and 4 signs.

Evidence used:
- `hero.mjs verify woodlawn_apartments --accept-iou "<the NOTES.md reason>"` and `hero.mjs stats woodlawn_apartments`,
  re-run. Both are identical to the facade pass.
- `rv_audit.py` (above), plus my own raw-point checks of the 0.3–2.5 m band outside every wall.
- Google Maps, Dec 2026, viewed only; nothing was saved or traced.
  - Satellite top-down, and the 3D obliques looking N (from the rear yard) and S (from Margaret Morrison).
  - Street View, Nov 2024: pano AtymMuF9HpAt6r7VPdL2wA (h 151, the N face square on) and sLbjguoZHVb7KkMMou3rHg
    (h 212, the Forbes / E face).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Walls are set from lidar wall-face returns (OSM is ~0.5 m small). Roof residual median 0.051 m, p95 0.197, bias −0.022, 199 cells; 0 model-only cells; model max 29.27 (chimney) vs DSM 28.73. Body 24.20 × 13.85 m, roof 27.03–27.30 under 27.66–27.95 parapets, which matches the ~11 m figure. |
| Massing | 5 | Google top-down and both 3D obliques match: flat light roof with a full-height rear light-well notch, red roofs on the W end and on the S face W of the notch, a brick stack on the S parapet E of the notch (~60 % of the way to the SE corner, model u 445.75), and the raised N bay and E panel parapets. The rooftop items (hatch, vents) sit where the top-down shows small objects. |
| N face (Margaret Morrison) | 4 | Matches pano AtymMuF9 closely: group order pair / pair / triple / bay / triple / pair / pair, toothed quoins on the bay and both corners, stair-hall singles at half levels, an arched entrance with a brick ring and a lettered tympanum, lanterns, card-reader pedestal, dark CMU plaque, FDC plate, a blank 1st floor E of the bay, a basement row at the W end, A/C units and belt course. Loses one point for the window frames: they are light beige in the pano, but the model has black `MAT_DarkBronze` (defect 2). |
| E face (Forbes, The Frame) | 5 | Matches pano sLbjguoZ: charcoal storefront to the cornice, a S display window (3 lights) and N display window, each under a flat dark canopy; a projecting portal with "THE FRAME" over a recessed double door up three risers; 4 lanterns; ramp at the S end; upper pair / triple / pair with **dark** frames (correct here) and A/C units; raised parapet panel. |
| S face, W face, bays, fire escape | 3 | The S face singles and stack agree with the rear 3D oblique. The cream bay under the W red roof and the fire escape follow the builder's W-face panos. The S bay is assumed: the 3D oblique shows a red roof on the S face with something under it, which is consistent, but the cladding is unseen. Loses points for the S bay floating over grade (defect 1), the bay windows having no frames (defect 3), and the fire escape stopping short of grade (defect 5). |
| Roofs | 5 | Membrane on the lidar plane (drains S), stone coping on every parapet run, raised N bay / E panel sections, hatch with a metal lip, brick stack with a stone cap, 5 vents. The 0.25 m top-down ray grid finds **0 holes**. First hits: membrane 4,716, coping 744, canopy red 302, bronze 140, concrete 66, charcoal 60, metal 52. |
| Ground contact | 4 | Wall skins are buried 0.21–1.66 m. Every door sits on grade: N door 16.47 over a 16.34 DEM (one step), Frame door 16.85 up three risers from 16.15, notch back door 16.86 over 16.82. The S bay floats up to 0.50 m (defect 1). The fire escape foot is 0.12–0.22 m over grade (defect 5). The W basement door is 0.11 m under the DEM (defect 6). |
| Model quality (web) | 4 | 6,589 / 60k tris. Glass naming ok (`MAT_GlassDark` is the only unculled material). SHADOW 220 / 3,000, COLLIDER 3,620 / 16,000. All 17 massing volumes are closed (0 non-manifold edges, positive volume). 0 inward-facing wall faces ≥ 1 m², 0 degenerate faces, every mesh has a UV layer, and the detail collections have `cm_collide = 0`. 11 materials: the pack regroups them to 8 meshes (6 largest opaque materials keep their own mesh, the 4 smallest opaque share one, glass one), as for baker_hall / craig_317_319, so this is fine. The only real coplanar faces are small sill / threshold strips (defect 4); the rest are massing faces hidden behind skins, or same-material faces. |

## Lidar metrics

`hero.mjs verify woodlawn_apartments --accept-iou …`, re-run 2026-12-09, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.051 m (199 cells) | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.197 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.022 m | |
| iou_lidar (raw) | 0.6353 | |
| iou_lidar_tolerant | **0.7568** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.7766 | (OSM is ~0.5 m small on every side) |
| cells lidar-only > 1 m | 142 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 29.27 / 28.73 | the chimney cap; the DSM 1 m cell averages it down |

**The IoU waiver is fair.** My band check of the raw points 0.3–2.5 m outside each wall agrees:
- **N band:** no returns above 17.5.
- **S band:** returns at 18.7–27 in scattered 1 m bins with large z spread. These are the rear-yard crowns, which
  NOTES.md and the 3D oblique both show against the S face.
- **E band:**
  - z 19.2–19.45 at u 450.8–451.1: the storefront canopies.
  - z 19.9–22.6 at v −579..−578: the SE-corner tree.
  - 11 scattered returns at z 27.1–27.6 up to 1.1 m off the E face at v −576.8..−572.9: the coping overhang plus
    wires or crown edges. This is not missing structure.
- **W band:** 116 returns at u 423.0–426.5, v −566.9..−563.0, flat at z 18.8–19.1, 2 m over the 16.99 DEM. This is the
  "NW object" in NOTES.md (dumpster enclosure or canopy). See defect 9.

Two bookkeeping issues:
- The waiver text says 145 lidar-only cells, but verify now reports 142, because the facade skins took a few cells.
  Update the count in the `--accept-iou` reason at export.
- `src/lidar_only.py` crashes at line 65 (`np.percentile` of an empty array) on a low-spread cell with no class-1
  points inside ±0.5 m. Its printed totals come before the crash, so the classification still holds (defect 8).

Suggested reason for the export lane (same substance, corrected count):
"142 lidar-only cells, none Woodlawn structure (src/lidar_only.py on raw points): tree crowns in the wooded rear yard S of
the building, street trees on Margaret Morrison St and Forbes, small rear-yard trees and crown tops 4-8 m up, cars and
dumpsters at the Margaret Morrison curb, a 2 m dumpster enclosure off the NW corner, two 12-13 m crowns off the NW and NE
corners, cells inside the neighbouring building way/544174407 (4 m S), and DSM-only Forbes signal poles/wires. 0
model-only cells; roof residual median 0.05 m, p95 0.20 m".

## Prioritized defects

No HIGH defects. The building reads right from both streets and the massing is lidar-exact.

### MEDIUM

**1. S bay floats over the yard: open slot under its E end.**
- **Where:** `F_Bay_S` (`WOODLAWN_APARTMENTS_FACADE_S`), u 430.17–436.33, v −578.58..−577.09. The brick base bottom is
  flat at **17.92** and the bay has no bottom face. The DEM under it falls toward Forbes:
  - 17.42 at (u 436.3, v −577.12), next to the wall: a **0.50 m** gap;
  - 17.52 at (436.3, −577.8);
  - 17.79 at the front E corner (436.3, −578.55): 0.13 m.

  Looking under the bay from the yard shows a wedge-shaped slot into a hollow, back-face-culled box (`sw.png`, `bay_s.png`).
  `F_Bay_W` is borderline: its base is 17.40 against a DEM of 17.45–17.84, so one corner is only 0.02 m under the ground.
- **Cause:** `bay()` in `facades.py` starts the base at `g - 0.30`, with `g` sampled at one point:
  - S bay: `gzu((SB[0]+SB[1])/2, SB[2]-0.3)`, the front middle (18.22);
  - W bay: `gzu(WB[0]-0.3, mid)`.
- **Fix:** pass `g = min(gzu(u, v) for the 4 bay corners and the 2 wall-side points)` to both calls. The S bay base then
  starts at about 17.12 and the W bay at about 17.15. Re-run `rv_audit.py`: `F_Bay_S` `bot-dem` should read ≤ −0.25 at
  every vertex.

**2. N face window frames are black. On the real front they are light beige.**
- **Where:** every N-face window unit from `window(W_N, …)` (facades.py lines 384, 387, 390): the frames, sashes and
  meeting rails in `F_W6_N_detail` and `F_W6_N_skin`, which use `MAT_DarkBronze`. In pano AtymMuF9 (Nov 2024, h 151)
  the N windows are single-light sashes in light beige/tan frames. Each unit of a group is framed separately, with a
  narrow light mullion between units. The E face windows in pano sLbjguoZ really are dark, so the E face is right.
  The W and S faces were not seen clearly.
- **Fix:** give `window()` a light frame on the N face only: `frame=COPE` (`MAT_StoneCoping`, 0.72/0.70/0.65), which reuses
  an existing material and adds no 12th. Keep `BRONZE` for the N entrance door, lanterns and transom bar, and for the E face.
  Optionally drop the vertical muntin in each N unit, since they read as one-over-one. Re-render `n` and `n_door`.

### LOW

**3. Bay windows have no frames or reveals.**
- **Where:** `F_Bay_W_windows` and `F_Bay_S_windows`. The glass is a flat slab 0.02 m proud of the plaster (W bay at
  u 424.68 against a wall at 424.70; S bay at v −578.57 against −578.55), with one stone mullion strip and a stone sill.
  Next to the main windows, which have a 0.10 m reveal, a dark frame and a meeting rail, they look pasted on
  (`bay_s.png`, `bay_w.png`, `w.png`).
- **Fix:** in `bay()`, add a 0.05 m frame border around each pane, in `MAT_StoneCoping` or `MAT_DarkBronze` to match
  whatever is chosen for defect 2, plus a meeting rail at mid-height.

**4. Small coplanar strips (z-fighting) at sills and the Frame threshold.**
- **Where:**
  - Sill tops coplanar with the reveal floors of the skins at every sill level, about 47 windows, each strip ≈ 0.014–0.05 m²
    (≈ 1.3 m² in total). Examples:
    - `F_W6_N_detail` / `F_W6_N_skin` at z 19.00 (u 435.88, 431.65, 428.40), also at 22.10 and 25.00;
    - `F_W4_S_E_detail` at (442.9 / 447.0 / 449.2, −577.14);
    - `F_W5_E_detail` at z 22.10;
    - the notch singles at 19.25 / 22.35 / 25.25 and 20.65 / 23.50.
  - `F_E_storefront` (concrete) / `F_W5_E_skin` (charcoal): the portal floor at z 16.85, (u 451.12, v −572.55), 0.20 m².
  - The portal head at z 19.60, 0.20 m².
  - `F_E_storefront_detail` / `F_W5_E_skin` charcoal at z 17.10 (display-window bases), 0.15 m², same material, harmless.
- **Fix:**
  - In `window()`, raise the sill top 0.01 m over the reveal floor, or start the reveal floor 0.01 m under the sill top.
  - Set the portal floor (top riser) to 16.86 and drop the portal head soffit 0.01.

**5. Fire escape stops 0.12–0.22 m above grade.**
- **Where:** `F_W_fire_escape`. The lower flight ends at z 18.15 around u 425.4–426.0, v −576.5..−574.5, where the DEM is
  17.92–18.03 (`fire.png`).
- **Fix:** extend the lower stringers to `gzu(...) - 0.05` at the foot, or add a 0.2 m concrete pad (`MAT_Concrete`).

**6. W basement door threshold is 0.11 m under the ground.**
- **Where:** the `F_W7_W_skin` door opening at v −564.6 (threshold 16.88). The DEM at (426.3, −564.6) is 16.99.
- **Fix:** raise the threshold to 17.00, or cut a 0.15 m areaway step there. Optional.

**7. N face trim tones and a missing downspout.**
- **Where:** `F_W6_N_detail`.
  - In the pano, the belt course (21.30–21.45) and the window sills read as brick soldier and rowlock courses, only
    slightly darker than the wall. The model has bright cast-stone bands.
  - A dark downspout runs from the parapet down the N face at about u 430.0 (between the 431.65 and 428.40 pairs), and
    a conduit runs along the wall E of the card reader. Neither is modelled.
- **Fix:** optional. Keep the stone for the coping and diamonds. Switch the belt and the sills to `MAT_BrickBuff`
  (proud 0.03) or leave them as they are. Add a 0.10 m `MAT_MetalGrey` downspout at u 430.0 from 27.0 to grade
  (`cm_collide = 0`).

**8. `src/lidar_only.py` crashes, and the waiver count is stale.**
- **Where:** line 65, `np.percentile(z, …)` on an empty `z` for a low-spread cell with no points within ±0.5 m.
- **Fix:** guard with `if len(z) == 0: print(...); continue`. Use 142 (not 145) in the `--accept-iou` reason (see above).

**9. The NW object at the W face is only partly modelled.**
- **Where:** raw lidar at u 423.0–426.5, v −566.9..−563.0, flat at z 18.8–19.1 (116 points, 2 m over the DEM). The model
  has only `F_W_door_canopy`, a 0.85 × 1.5 m red canopy at 19.23–19.38 over the basement door. The lidar shape is
  ~3.5 × 4 m and 0.2–0.3 m lower: a dumpster enclosure roof or a larger canopy. NOTES.md attributes it to dumpsters,
  following Google 3D.
- **Fix:** no Woodlawn change required. It is a site item; note it in the manifest. If the export lane wants it, add a
  flat 3.4 × 3.8 m roof at 19.0 on posts, `MAT_DarkBronze`, `cm_collide = 0`.

**10. Storefront canopies sit ~0.2 m high.**
- **Where:** lidar on the E face canopies reads z 19.24–19.45 (u 450.8–451.1, v −575.4..−572.9). The model has
  19.56–19.68 (`F_E_storefront_detail`).
- **Fix:** optional: drop the canopies to 19.33–19.45 and keep the window heads at 19.50. Within the floor-level
  uncertainty.

**11. Signs.** `SIGN_1` "WOODLAWN APARTMENTS" (the tympanum lettering is legible in the pano: white letters on dark),
`SIGN_2` "Woodlawn / Apartments" and `SIGN_4` "THE FRAME" are right.
- `SIGN_3` "FDC" uses `MAT_StoneCoping`. The real plate is red with white letters.
- **Fix:** style `SIGN_3` in `data/signs.json` (red panel, white text) at the integrate step. That file is shared, so
  the lane does not edit it.

**12. Assumed parts.** The S bay's cladding and windows, the notch walls' windows, the S-face window columns, the
fire-escape stair layout and the S-end ramp are inferred. The rear yard has no Street View.
- **Fix:** no change; say so in the manifest `note`.

**13. Site items (not this hero):**
- Rear-yard crowns touch the S face, so expect `tree_hero_clash` hits there: shrink `r` or acknowledge them; do not
  delete real trees.
- Street trees on Margaret Morrison St and the SE-corner tree.
- The Forbes traffic-signal pole and blue USPS mailbox at the NE corner.
- The NW dumpster enclosure.

## Notes for the export lane

- **Fix order:**
  - 1 (`bay()` ground sample, two-line change);
  - 2 (N-face frame material, no new material);
  - then 4 and 5;
  - 3, 6, 7, 9 and 10 are optional;
  - 8 is bookkeeping.
- **Re-run:**
  - `facades.py` (it re-execs the massing);
  - then `verify --accept-iou "<reason above, 142 cells>"`, `stats`, `export`, `pack`;
  - `renders/review/rv_audit.py`: `F_Bay_S` bot-dem ≤ −0.25 everywhere, the sill COPLANAR lines gone, ROOF_HOLES 0;
  - inside the render lock, re-render with
    `multi.py <outdir> n n_door sw bay_s bay_w fire e_door`.
- **Budgets:** plenty of room (6.6k / 60k tris, collider 3.6k / 16k). There are 11 materials, so do not add a 12th
  (the pack already folds the 4 smallest opaque materials into one mesh).
- **Manifest `sources`:** CMU Housing (Woodlawn Apartments) and The Frame gallery pages, as listed in NOTES.md.

## Fixes after review (export pass, 2026-12-09)

All fixes are in `src/facades.py` (pre-fix copy `src/facades_preexport.py.bak`), re-run headless with
`blender -b blender/woodlawn_apartments.blend --python src/facades.py`. Audit re-run into
`renders/review/audit_after_fix.txt`; renders in `renders/fix/` (`multi.py` inside the render lock).

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | S bay floats (0.50 m slot) | `bay()` takes `g = None` and samples the lowest grade on a 5x5 grid over the bay footprint grown 0.3 m on its three free sides; both bays use it | `F_Bay_S` z from 17.10, bot-dem −0.94..−0.32; `F_Bay_W` from 16.93, bot-dem −0.92..−0.45; `sw.png`, `bay_s.png` show no slot |
| 2 | N window frames black | `NFRAME = COPE` (`MAT_StoneCoping`) for every N-face window (upper groups, basement row, stair-hall singles). Door, transom, lanterns, E face keep `MAT_DarkBronze`. No new material | `n.png`, `n_door.png` |
| 3 | Bay windows unframed | `bay_frame()`: 0.05 m border + meeting rail per pane, 0.045 proud, `NFRAME` | `bay_s.png`, `bay_w.png` |
| 4 | Sill / threshold z-fighting | sill top 0.01 over the reveal floor in `window()`; Frame top riser at 16.86; portal soffit underside 19.59 | every sill / threshold COPLANAR line is gone from the audit (only massing-internal and same-material strips remain) |
| 5 | Fire escape foot above grade | stringer foot = lowest grade of 9 samples around the foot − 0.05 (17.84) | `F_W_fire_escape` bot-dem −0.22..−0.12; `fire.png` |
| 6 | W basement threshold under grade | threshold = max(old, grade at the wall + 0.01) = 16.99; canopy unchanged at 19.23 | `HIGHSILL` grade at the wall 17.0 |
| 7 | Downspout missing | 0.10 m `MAT_MetalGrey` downspout + shoe at u 430.0, grade → 27.0, in `F_N_entrance_detail` (`cm_collide = 0`). Belt / sills left as cast stone | `n.png` |
| 8 | `lidar_only.py` crash, stale count | empty cells skipped (`if len(z) == 0: continue`); script runs to the end. Waiver re-passed with 142 cells | `hero/verify.json` `iou_waiver` |
| 9–13 | NW enclosure, canopy height, SIGN_3 style, assumptions, site items | not changed: recorded in the manifest `note` (SIGN_3 red/white styling is for `data/signs.json` at integrate) | |

After the fixes: verify unchanged (roof median 0.051 m, p95 0.197, iou_lidar_tolerant 0.7568 waived, 142 lidar-only,
0 model-only), ROOF_HOLES 0. Stats: 7,665 tris, 11 materials, SHADOW 220, COLLIDER 4,481 (no collapse).
Pack: 254.3 kB, 8 meshes / 10 primitives, 7,617 tris, ok. hideProcedural: none (no OSM way overlaps the footprint).
The CMU Housing page gives a capacity of 28 residents (the task notes said 35).
