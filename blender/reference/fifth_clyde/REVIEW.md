# Fifth and Clyde Residence Hall: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model and changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. The scripts are `renders/review/audit.py`
(object audit, buried-glass check, coplanar scan, lidar-only classification; adapted from the Welch House review,
output in `renders/review/audit.txt` and `renders/review/lidar_only.json`) and `renders/review/multi.py` (renders).
Every render and the one Chrome session held a `render-lock.mjs` slot (owner `fifth_clyde`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+5.55°):
`u = x cos + y sin` (east, along Fifth Ave), `v = −x sin + y cos` (north). Model: `FIFTH_CLYDE` in
`blender/fifth_clyde.blend` (86 mesh objects, 16,366 tris, 7 materials, `SIGN_1`), built by `src/massing.py` +
`src/facades.py`.

Evidence used:
- `hero.mjs verify fifth_clyde` and `hero.mjs stats fifth_clyde` (re-run; identical to the facade pass).
- `renders/review/audit.py`: bounds of all 86 objects in grid G with their bottoms against the DEM; massing closure
  (16 volumes, 0 non-manifold edges, all positive volume); vertical `*Glass*` faces whose bottom sits > 0.15 m under the
  DEM 0.6 m outside them (none); a cross-object coplanar scan; verify's masks re-run to sort every lidar-only cell.
- Raw lidar (`ref.json` points, 34,648): z histograms of the lidar-only clusters, and a 0.5 m max-z grid plus wall-return
  bands under the roof along the E side (u 15–24, v 258–300).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain): `top`, 8 obliques `obl000`…`obl315` (85 m out,
  75 m up; the number is the world heading the camera looks toward), and eye-level `s_front` (the facade pass's
  square-on Fifth Ave pano spot), `s_lobby`, `sw`, `w_court`, `court`, `court_s`, `se`, `e_clyde`, `ne`, `n_lot`, `nw`,
  `soffit`.
- Google Street View, viewed only, nothing saved or traced:
  - Fifth Ave, Sep 2026, pano 40.4471705, −79.9458051 (u −2.45, v 242.4): heading 354 (fov 90, square-on to the S face)
    and heading 330 (fov 35, the SW lobby and the ground floor E of it).
  - Fifth Ave W of the building, Sep 2026, pano 40.447147, −79.9461444 (≈ u −31, v 243): heading 45 (fov 75) and
    heading 25 (fov 40), the SW corner, the W face and the lettered lobby fascia.
  - Fifth & Clyde corner, Sep 2026, pano 40.4471994, −79.9454211 (≈ u 30, v 242.5): heading 315 (fov 90) and
    heading 340 (fov 25), the SE corner, the deep SE soffit and **a second, lettered entrance on the Clyde St side**.
  - Clyde St, Sep 2022: 717 Clyde (≈ v 274, heading 250; ≈ v 304, heading 200) and 661 Clyde (N end, heading 175,
    the N face). Street trees hide most of the E ground floor in the 2022 imagery.
  - No coverage of the courtyard or the N face square-on (as the facade pass found).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.03 m, p95 0.13 m, bias −0.02, 0 model-only cells, `model_max_z` 28.37 vs DSM 28.53 (the penthouse; the DSM max is a screen-edge smear). Tolerant IoU 0.898 misses the gate, but I confirm all 209 lidar-only cells are vegetation (below). The street walls follow the lidar wall returns. |
| Massing | 4 | The C plan, the overhanging roof cap (deep at the W end, the SE corner and over the S-bar courtyard face), the one-storey courtyard wing, the green-roof tray, the penthouse, the open-top screen with the AHU and the small roof units all match the lidar and the obliques. One error: the E wall between the S bar and the E wing, v 276.3–≈284.5, is built 2.4 m too far out (defect 1). |
| S elevation (Fifth Ave) | 4 | Square-on pano (heading 354): 6 window columns on floors 2–6 plus the E bay (two-storey lounge on floors 5–6, two windows on floors 3–4, lounge on floor 2 and on the ground, all with rust-red fins) line up with `s_front.png`; the ground-floor window at u ≈ −1.6 (model −1.3); lobby recessed under a metal fascia. The fascia lettering sits in the wrong place (defect 3). |
| E elevation (Clyde St) | 3 | The SE soffit, the S-bar E-end lounge on floors 3–4, the NE lounge and the punched grid are right. Missing: the glazed Clyde St entrance with its lettered fascia and the recessed metal-panel slot above it (defect 1). |
| N elevation | 4 | 661 Clyde view: grey-blend brick, a regular punched grid in 6 rows, glazed stack at the W end, a dark base band near Clyde. Column count is not checkable square-on (trees, no pano), so the 10 evenly spaced columns stay a reasonable reading. |
| W end & courtyard | 3 | SW views (headings 45 and 25): the S-bar W face is brick from the corner past one window column, then the 5 stacked glazed bays, then metal panel. The model has the bays at the corner and the window column in the panel (defect 2). Courtyard faces are unseen anywhere; the model's guess (metal panel, punched grid, glazed ground floor) is plausible. |
| Entrances | 3 | SW lobby: recessed storefront under a metal fascia, door pair, lobby wrapping W under the cap: right. The Clyde St entrance (door pair, rust-red jamb, fascia lettered "Carnegie Mellon University", ramp and planter walls) is not modelled (defect 1). |
| Roofs | 5 | Membrane, sedum tray with the stack and vent, metal coping, louvred screen, AHU grille, penthouse louvres; on the points (median 0.03). |
| Ground contact | 5 | BURIED list is empty. Ground-storey skins run 0.2–1.5 m below the DEM; storefronts start at grade + 0.05; service doors sit on the max grade of their span; `M_Base` goes 1.15–2.74 m into the DEM. Nothing floats. |
| Model quality (web) | 5 | 16,366 / 60k tris; 7 materials, shared names; glass naming ok (`MAT_Glass`, double-sided); opaque materials back-face culled; SHADOW 432 / 3,000, COLLIDER 13,850 / 16,000; massing closed; every `TRIM_DETAIL` and `ROOFS` object and `SIGN_1` has `cm_collide = 0`. `SIGN_1` (12 tris, `text = "Carnegie Mellon University"`) is 0.05 m proud of the fascia face. Only cosmetic coplanar overlaps (defect 5). |

## Lidar metrics

`hero.mjs verify fifth_clyde` (re-run 2026-12-03, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.13 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.02 m | |
| iou_lidar (raw) | 0.798 | |
| iou_lidar_tolerant | **0.8982** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.878 | |
| cells lidar-only > 1 m | 209 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 28.37 / 28.53 | |

The worst roof cells (world (−14, 308) and (−22, 309), DSM 28.06 / 27.90 over a modelled 24.75) are DSM smear off the
3.6 m screen walls and the penthouse edge, as NOTES.md says; the N-bar roof is on the points elsewhere.

My classification of the 209 lidar-only cells (all in the 6 m ring, none inside the OSM outline, none in a neighbour
building; `renders/review/lidar_only.json`):

| zone | cells | what it is |
|---|---|---|
| E, Clyde St (u > 21.4) | 124 | the columnar street trees 1–5 m off the wall: 66 multi-return, 31 smooth crown tops 4.0–9.6 m over grade (5–13 points, spread 0.2–1.5 m), 15 low crowns 2.5–3.9 m, 12 DSM-only |
| courtyard (u −19…7, v 286–310) | 48 | plaza trees and planting: 19 multi-return, 25 low 2.6–3.8 m, 4 crown tops 4.0–5.6 m (u −1…5, v 292–298) |
| W / SW plaza (u −25…−20) | 23 | small trees by the SW lobby and the NW steps: raw points 6.05–7.72 (p5–p95) with no flat layer (the densest 0.2 m bin holds 34 of 160 points), so not a canopy |
| S, Fifth Ave | 9 | street trees at u −23…−21 |
| N | 5 | a tree at u 4.6, v 316 and DSM-only cells |

None of these cells is the building. NOTES.md's waiver reason is fair. Suggested reason (re-count after defect 1, which
does not touch these cells): "209 lidar-only cells, all vegetation: 124 the Clyde St columnar street trees (66
multi-return, 31 crown tops 4-9.6 m over grade, 15 low crowns, 12 DSM-only), 48 courtyard plaza trees and planting, 23
small trees in the W/SW plaza (scattered returns 6.0-7.7, no flat layer), 9 Fifth Ave street trees, 5 N; 0 model-only
cells (src/iou_cells.py, src/treecheck.py, renders/review/audit.py)."

## Prioritized defects

### HIGH

**1. The Clyde St entrance is missing, and the E wall between the S bar and the E wing is 2.4 m too far out.**
- **Where:** v 276.3 → ≈ 284.5 on the E side. Upper storeys: `M_Upper` and `F_U03_skin` / `F_U03_detail` (E face at
  u 21.00 from v 276.3) and the short return `F_U02_skin` (u 18.6–21.0 at v 276.3). Ground storey: `M_Base`,
  `F_L04_skin`, `F_L05_skin` (u 20.8–21.0). In `massing.py` the corner is `(U_SE, S_V1)` → `(U_E, S_V1)` in `U_RING`
  and `L_RING` (lines 263–270). Renders `e_clyde.png`, `se.png`.
- **Evidence:**
  - Lidar: under the cap, the raw points over **u 20.0–21.5, v 270–284** form a flat layer with max z **8.3–8.9** in
    every 0.5 m × 1 m bin, and nothing higher. With a wall at u 21.00 from v 276.3, the bins at u 20.0–21.0 would be
    inside the building and the bins at u 21.0–21.5 would collect wall returns up to the cap. So above z ≈ 8.9 there
    is no wall east of u ≈ 20 for v 270–284.5, and a roof or canopy at ≈ 8.4 reaches out to u ≈ 21.2. North of v 285
    the returns are wall returns at u 21.0–21.4, as modelled.
  - Street View, Fifth & Clyde, Sep 2026, heading 340, fov 25: at the S-bar / E-wing junction, under the deep SE
    soffit, there is a recessed, full-height **metal-panel slot** between the S-bar brick and the E-wing brick. Below it is a
    **glazed entrance**: a storefront with a glazed door pair and a rust-red jamb at its N end, under a light metal
    fascia band lettered **"Carnegie Mellon University"**. A concrete ramp with planter walls leads up to it from
    the Fifth/Clyde corner. Heading 315 (fov 90) shows the same fascia below the SE soffit. The 2022 Clyde St view (717
    Clyde, heading 250) shows the rust-red jambs and glazing at ground level there behind the street trees.
- **Fix:**
  - In `massing.py`, move the S-bar E-end set-back north. Replace `(U_SE, S_V1), (U_E, S_V1)` with
    `(U_SE, 284.5), (U_E, 284.5)` in `U_RING`. The upper wall at v 276.3–284.5 is then at u 18.60, flush with the S-bar
    E end, under `M_CapSouth` / `M_CapEast`, which stay at u 21.40. The lidar only bounds the wall at ≤ 20.0; the photo
    puts the slot behind both brick planes, so 18.6 is the simplest choice.
  - Do the same for the ground storey in `L_RING`, then recess the entrance 1.0 m: storefront glass at
    u ≈ 17.6 for v ≈ 270.5–284.0, with a door pair centred at v ≈ 280 and a rust-red (`MAT_FinRust`) jamb at the N end.
  - Add a canopy slab, top 8.40, over u 18.6–21.2, v 270.0–284.5 (`MAT_MetalPanel`, colliding, in `FACADE_E`), with a
    fascia band 7.60–8.40 on its E face at u 21.2.
  - Add `SIGN_2` (box panel ≤ 48 tris, `cm_collide = 0`, 0.02 m proud of the fascia's E face, about 6 m long,
    z 7.80–8.20, centred v ≈ 277) with `text = "Carnegie Mellon University"`.
  - In `facades.py`, build the slot faces (u 18.6, v 276.3–284.5, 8.4 → 23.6) as `PANEL` with `panel_joints`, and give
    them no surrounds. The E-face columns at v 279.6 and 283.2 fall into the slot: keep them as plain punched
    windows in the panel, or drop them. The real slot shows no windows from the corner, but it is seen only obliquely.
  - Close the slot's N return at v 284.5 (u 18.6 → 21.0) in brick. That is the S end of the E-wing brick.
  - Leave the ramp and planter walls for the landscape pass (see 7).
  - Re-run verify. The cells at u 19–21, v 276–284 are inside the 2 m-dilated model coverage, so the IoU should not
    move.

### MEDIUM

**2. S-bar W face: the stacked glazed bays and the window column are swapped, and the brick runs too short.**
- **Where:** wall `i == 15` in `facades.py` (lines ~426–447): `F_U15_skin` / `F_U15_detail` at u −16.40, v 262.2–273.0.
  The bays are at `W.sc(263.5)`…`W.sc(265.9)`, the window column at v 269.6, and the brick only covers v 262.2–263.0
  (`sb = W.sc(263.0)`). Render `sw.png`.
- **Evidence:** Street View W of the building, Sep 2026, headings 25 (fov 40) and 45 (fov 75). Going N from the SW
  corner, the W face is **brick with one window column** (rust-red jambs, the same corbelled surrounds as the S face),
  then the **5 stacked glazed bays** (floors 2–6, light metal frames, projecting), then **light metal panel** to the
  courtyard end under the cap soffit. Projected into the frame with the facade pass's frame (±1–1.5 m): brick about
  v 262.2–266, window column at v ≈ 264.5, bays at v ≈ 266–269, panel from v ≈ 269 to 273.0.
- **Fix:** in the `i == 15` branch:
  - Set the brick/panel split at v 266.0: `sb = W.sc(266.0)`, brick for v < 266.0, panel beyond.
  - Move the window column to v 264.4 with `surround=True, red=0.6`, so it matches the S-face windows.
  - Move the bays to v 266.4–268.8 (the same 2.4 m width and 0.60 m projection).
  - Keep `panel_joints` on the panel part only.

### LOW

**3. `SIGN_1` is in the wrong place and twice the real length.**
- **Where:** `SIGN_1`, u −16.0…−9.4, v 261.93–261.98, z 7.78–8.22 (`facades.py` line ~526).
- **Evidence:** Street View heading 25 (fov 40) from W of the building. The lettering, about 3 m long, sits at the
  **W end** of the S fascia, about u −19.0…−16.3, just W of the upper brick corner, under the deep SW cap. The fascia E
  of it is plain. The fascia band also looks about 1.2–1.4 m tall where the model has 0.80 m (7.60–8.40).
- **Fix:** move `SIGN_1` to u −19.0…−16.0 (3.0 m long, z 7.85–8.15) on the same plane. Optionally drop the fascia
  bottom from 7.60 to ≈ 7.20 (S band `gbox(fb, … 7.60, Z_BASE …)` and the storefront head 7.55 → 7.15).

**4. Ground-floor fascia, lobby and door on the S face: not fully confirmed.**
- **Where:** `F_L00_skin` / `F_LobbyFascia` (u −18.9…−6.0), door pair at u −11.0.
- **Evidence:** a street tree hides the fascia between u ≈ −10 and −4 in both Fifth Ave panos. The heading-330 view
  shows a door at u ≈ −10 and a brick pier to the ground at u ≈ −3.3, then the punched ground window at u ≈ −1.6. The
  SW view shows a door pair close E of the lettering (u ≈ −15). Within the ±1.5 m these views allow, the lobby
  extent (to u −6.0) is acceptable.
- **Fix:** none required. If the export lane re-checks from a pano E of the tree, line up the door and the lobby's E
  end with what it sees.

**5. Coplanar faces (shimmer only).** From `audit.txt`, checked against `facades.py`:
- **Real overlap:** the floor-2 lounge hole on the S face (u 10.0–17.6) is clipped to z 8.40. Its brick sill face
  (`F_U00_skin`, facing up, w −0.15…0) sits in the same plane as the ground-storey skin top (`F_L02_skin` /
  `F_L03_skin`, `MAT_RoofMembrane`, facing up, w −0.20…0) at z 8.40. Brick and membrane z-fight in a 0.15 × 7.6 m
  strip, visible only from above. The same kind of same-object overlaps appear at z 20.73 (`F_U00_skin`, `F_U03_skin`)
  and 13.97 / 14.49 (`F_U04_skin`, `F_U01_skin`), where a lounge frame top meets the brick.
- **Fix:** skip the `rect_z(...za, 1, m)` sill face when `za` equals `Z_BASE`, or lift it by 5 mm. For the frame
  overlaps, start the lounge frame boxes 5 mm proud (w 0.005).
- **False positives:** the window-head surrounds against the brick reveal soffits (z 10.5 and 7.0, × 96 / 82 / 68),
  the panel-joint corners at 8.04, and `M_Cap*` against `M_Parapet`. The audit's world-axis box test on a grid
  rotated 5.55° makes these look coplanar, but they only share edges or are the same material. `M_Base`'s concave top
  (8.40) against the skin tops is also a bounding-box artefact; that face is hidden under `M_Upper` except over the
  courtyard wing.

**6. The rust-red reveals are commoner than modelled.**
- **Where:** `window(...)` `red=` shares 0.35–0.6 in `punched_cols`.
- **Evidence:** Street View headings 25 and 340: on the S and E faces nearly every punched window shows a rust-red
  jamb, and the S-face windows seen from the SW all show it on the same side.
- **Fix (optional):** raise `red` to ≈ 0.85 on the street faces. Pick the side per face (S face: the W jamb) instead
  of by `rnd()`.

**7. Site items (landscape / integration, not this hero):**
- The concrete ramp and planter walls up to the Clyde St entrance (u 21–30, v 262–278).
- The raised planters and benches along Fifth Ave and the SW plaza.
- The columnar street trees on Clyde St, 1–4 m off the E wall. They will clash with the cap and the E-face windows.
- The plaza trees in the courtyard and W/SW plaza.

## Notes for the export lane

- Fix order:
  1. Defect 1 in `massing.py` (ring corner) and `facades.py` (slot, entrance, canopy, `SIGN_2`).
  2. Defect 2.
  3. Optionally 3, 5 and 6.
  4. Re-run `facades.py` (it re-execs the massing and saves).
  5. `verify --accept-iou "<reason>"`, with the reason above re-counted.
  6. `stats`, `export` and `pack`.
  7. Re-run `renders/review/audit.py`: BURIED must stay empty and the massing must stay closed.
- Keep the roof as it is (median 0.03, p95 0.13).
- Budgets have room: 16.4k / 60k tris, collider 13.9k / 16k. Watch the collider after the entrance and slot are added;
  keep new trim in `TRIM_DETAIL` with `cm_collide = 0`.
- Manifest `sources`: the five links in NOTES.md. `viewpoints`: the Fifth Ave pano spot (u −2.45, v 242.4, heading
  square-on to the S face) and the Fifth & Clyde corner (u 30, v 242.5, looking NW at the SE soffit and the Clyde St
  entrance).
- Integration (task note): after `build_buildings.py`, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero fifth_clyde --fix`, then
  `uv run python build_landscape.py` in `pipeline/`. Re-check to 0 unresolved and commit the tree fix with the hero.
  Expect clashes with the Clyde St columnar trees along the E face and the courtyard plaza trees.

## Fixes after review (export lane)

All fixes are scripted: `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-execs the massing and saves).

1. **High, the Clyde St entrance (fixed).** `massing.py`: new `V_SLOT = 284.50`. The upper ring (`U_RING`) now runs
   (U_SE, V_S) -> (U_SE, 284.5) -> (U_E, 284.5), so the upper wall stands at u 18.60 under the unchanged caps from
   v 262.2 to 284.5. The E-wing brick face (u 21.00) starts at v 284.5. The ground ring (`L_RING`) gains the storefront
   recess: (U_SE, 270.5) -> (17.60, 270.5) -> (17.60, 284.5) -> (U_E, 284.5). `facades.py`:
   - `F_U01`: brick up to v 276.3, then metal panel with panel joints. There are plain punched windows at v 279.6 and
     283.2 (no surround), and the E-face columns at 279.6 and 283.2 are dropped. `F_U02` is the brick N return at
     v 284.5.
   - `F_L05`: a recessed storefront at u 17.6 (v 270.65-284.35), a door pair at v 280.0 and a `MAT_FinRust` jamb at
     the N end. `F_L04` / `F_L06` are the brick returns.
   - `F_ClydeCanopy` (FACADE_E, collides): a slab of z 8.10-8.40 over u 18.6-21.2, v 270.0-284.5, with a 7.60-8.10
     fascia on its E face.
   - `SIGN_2` "Carnegie Mellon University" (12 tris, `cm_collide 0`) on the fascia: u 21.20-21.25, v 274-280,
     z 7.80-8.20.
   - The lidar fit is unchanged, because the canopy is under the cap: median 0.03, p95 0.13, IoU 0.8982 with
     209 lidar-only cells (the same vegetation cells) and 0 model-only.
2. **Medium, the S-bar W face order (fixed).** `sb = W.sc(266.0)`, so the face is brick for v < 266 and panel
   beyond. The window column moved to v 264.4 (corbelled surround, red 0.6). The bays moved to v 266.4-268.8 (same
   2.4 m width and 0.60 m projection), and the panel joints run on the panel part only.
3. **Low, SIGN_1 (fixed).** It is now u -19.0..-16.0 (3.0 m), z 7.85-8.15. The S and W lobby fascia bottoms are
   lowered to 7.20, and the S lobby storefront head to 7.15.
4. **Low, coplanar faces (fixed).** `skin()` skips the hole sill at Z_BASE, where the ground-storey skin top already
   closes it. The lounge floor bands and frame boxes start at w 0.005. The remaining COPLANAR lines in
   `renders/review/audit_after_fix.txt` are the same world-axis bounding-box false positives. The new ones between
   `F_ClydeCanopy` and `M_Base` / `F_L03`-`F_L04` only share edges.
5. **Low, the rust-red jambs (fixed).** `window(..., side=)` fixes the jamb per face. The S face (U00, L02) uses the
   W jamb, and the E faces (U01, U03, L03, L07) use the S jamb. The share is 0.85 on these street faces. The N face
   is unchanged (0.4, random side).
6. **Low, the S lobby E end (no change).** As the review recommended.
7. **Site items and the tree clash (not done here).** These belong to the landscape pass and to integration, which
   lanes may not touch: `tree_hero_clash.py --hero fifth_clyde --fix`, then `build_landscape.py`, then commit
   `public/data/trees.json`. They are recorded in the manifest note.

Checks after the fixes:
- `hero.mjs verify --accept-iou` ok: median 0.03, p95 0.13, IoU 0.8982 (waived, the reason above, re-counted the
  same), 0 model-only cells.
- `stats` ok: 16,252 / 60k tris, 7 materials, `SIGN_1` and `SIGN_2`, shadow 440 / 3k, collider 13,678 / 16k, not
  collapsed.
- `export` and `pack --glass-id` ok: `public/models/fifth_clyde.glb` is 496.2 kB, with 7 meshes / 7 primitives,
  16,228 tris, collider 13,671 and shadow 433.
- `renders/review/audit.py`: no BURIED or DEGEN, and all 16 massing volumes are closed with 0 non-manifold edges.
- Check renders (WORKBENCH, under the render lock): `renders/review/fix_corner.png`, `fix_clyde.png` and
  `fix_west.png`.
