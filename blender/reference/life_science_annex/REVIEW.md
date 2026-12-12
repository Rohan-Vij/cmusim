# Life Science Annex: independent fidelity review

**Round 1**, 2026-12-12. I did not build this model, and I changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `life_science_annex`).

Plan frame G from NOTES.md (TH 43.35°): `u = x cos + y sin` (NE, toward Langley's E wing), `v = −x sin + y cos` (NW, toward
Langley's S wing). Model: `LIFE_SCIENCE_ANNEX` in `blender/life_science_annex.blend`, 34 mesh objects, 4,424 tris,
8 materials, no `SIGN_*`. University of Pittsburgh building, so the manifest needs `cmu:false`.

Evidence used:
- `hero.mjs stats` (ok) and `hero.mjs verify`, re-run now. verify fails the IoU gate only (0.775) and rewrote verify.json
  with `ok: false`. The export pass re-runs it with `--accept-iou` anyway.
- `renders/review/audit.py` → `audit.txt` (full output in `audit_raw.txt`). It checks per-object extents against the DEM,
  the manifold check of the massing, buried glass, coplanar faces across objects, and the lidar-only cell classes.
- `renders/review/collider_walk.py` → `collider_walk.txt`. It builds `COLLIDER_LIFE_SCIENCE_ANNEX` in memory with
  `kit.proxies.build_all` and profiles three lines up the NW stair, the door axis, the approach from the NW passage and
  the stair foot.
- Lidar point grids (`src/lidar_probe.py grid`, TH 43.35) at 1 m and 0.5 m over the mechanical well and the upper roof.
- Headless WORKBENCH renders in `renders/review/`, made by `multi.py`: `top`, `obl000…obl315`, `sw_end`, `s_corner`,
  `court`, `court_ne`, `se_ne_end`, `se_mid`, `w_corner`, `stair`, `door`, `kiosk`, `roof_s`, `roof_n`, `well`.
- Google Maps 3D, viewed only and nothing saved:
  - top-down at about 40.44639, −79.95367;
  - a near head-on oblique of the SE face from over Clapp Hall (heading 313°, used for the bay count);
  - a SW oblique (heading 43°) of the SW end and the well;
  - a NW oblique (heading 140°).
- Street View, Sep 2022, viewed only: 139 Tennyson Ave (SW end face) and 136 Tennyson Ave (S corner, looking NE along
  the SE face).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.50 m, bias −0.01. 0 model-only cells. Model max 40.55 against a DSM max of 40.28 (the flue). The tolerant IoU of 0.775 misses only because of context; the audit puts all 349 lidar-only cells in the 6 m ring: 270 inside Langley Hall, 52 multi-return trees, 13 "solid" cells that are the tree crowns in the NW passage (v 601–606), 12 DSM-only, 1 low and 1 crown. The waiver is justified. |
| Massing | 4 | Matches the Google top-down and obliques: the long 4-storey slab, the mechanical well along the SE and SW edges behind a screen, the set-back upper storey, the E-shaped penthouse with three walled legs, the corrugated NE monopitch, the NE step with its exhaust unit, five stacks and the court kiosk. Two units in the well are missing and the SW screen sits 0.7 m too far out (defects 4, 5). |
| SE facade (service court, the only long public face) | 2 | Stone, granite base, string course, coping, deep strips with transoms and spandrels all read right. But the window rhythm is wrong: 14 uniform strips 1.10 m wide on a 2.75 m module, where the real face has 12 wider strips on about 3.1 m, grouped in 6 pairs with a small slot window over each pair's inner pier and a vertical line at each pair division (defect 1). A downspout runs down the middle of a window (defect 2). |
| SW end (Tennyson Ave) | 4 | Matches Street View at 139 Tennyson: two 1.5 m strips with a pier, the small top window over the pier, two downspouts (one stopping high), the granite base, and the blank full-height wall NW of the notch. The real glazing has many more transoms and reads pale green, not dark, but that is a tint choice. |
| NW / NE faces | 4 | NW is blank stone up to 37.4 with the egress door at the Langley junction, as in the NW oblique. The NE face is a party wall against Langley's E wing and is correctly left plain below 33.9. |
| Roofs | 4 | Membrane flats, the walled penthouse legs, the corrugated monopitch, the AHUs with intake louvres, the duct bank, five banded stacks at 39.9 and the NE flue at 40.55 all match the lidar and the obliques. Two hatches stand 0.55 m proud where the lidar is flat, and a real 38.0 roof item is missing (defect 7). The screen and AHUs read pale cream in Google 3D, not mid-grey (defect 6). |
| Entrances & street | 3 | The only door (a NW egress pair at 13.88) is in the right place and at the right level. The collider walk shows risers of 0.16 at most, the landing reached from both the stair and the NW passage (+0.11), and the wall stopping the player at v 599.42 on the door axis. No rail blocks the way (rails are `cm_collide = 0`). But the stair layout ignores the DEM: the mid landing at 12.77 is 0.6 m above grade at one end and up to 0.28 m under it at the other, and the first two treads are up to 0.24 m under the DEM (defect 3). |
| Ground contact | 4 | Skins and the granite base run 0.4–1.9 m under the DEM. No glass is below grade (audit BURIED: none), and the kiosk sits in the ground. The only problem is the stair (defect 3). |
| Model quality (web) | 4 | 4,424 / 60k tris, 8 materials (one primitive each), shared names, glass named `MAT_Glass` / `MAT_SpandrelGlass`. All 26 massing volumes are closed with positive volume, and there are no degenerate faces. SHADOW 320 / 3,000, COLLIDER 2,506 / 16,000. The spandrel bands sit only 1 cm in front of the glass (defect 8), and there are two minor coplanar tops (defect 9). |
| Signage | 5 | No lettering on any face in Street View or the obliques, so no `SIGN_*` is right. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.775 | ≥ 0.97 ✘ (gate needs `--accept-iou`: Langley Hall wraps the NW and NE faces, and trees; masked annex-only IoU 0.988 per NOTES) |
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.50 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 349 | all in the ring outside the walls (see the audit classes above), 0 inside the footprint |

Worst cells, converted to G:
- (−378.95, 581.89): model 31.9, lidar 36.06.
- (−416.39, 580.10): model 31.9, lidar 35.87.

Both are missing well units (defect 4). The 0.5–0.8 m cells on the upper roof are the hatches and the roof item in
defect 7, plus edge aliasing along the 36.85/37.4 parapet and the NE pocket's NW parapet.

## Prioritized defects

### HIGH

**1. The SE face has the wrong window rhythm: 12 strips in 6 pairs on a ≈3.1 m module (with slot windows and pair
divisions), not 14 uniform strips on 2.75 m.**
- **Where:** `facades.py` line 350, `SE_STRIPS = [(-415.0 + 38.5 * (k + 0.5) / 14, 1.10) for k in range(14)]`. It drives
  the holes in `F_FACADE_SE` and the frames, transoms, spandrels and sills in `F_WINDOW_DETAIL`. Face: v 575.5,
  u −419.7…−375.0 (44.7 m).
- **Evidence:** a near head-on Google 3D oblique of the SE face (camera over Clapp Hall, heading 313°, tilt 72°) shows
  the full face from the S corner to Langley's E wing, about 920 px for 44.7 m.
  - **12 tall strips** (counted twice), evenly spaced 63–65 px ≈ **3.1 m**, each ≈ 1.5 m wide: about the same as the SW
    end's 1.50 m strips, against 1.10 m modelled.
  - The first strip centre is ≈5.5 m from the S corner and the last ≈5.0 m from the NE end.
  - The strips are grouped **in pairs** by 7 thin vertical lines that run from the base to the coping at the pair
    divisions: ≈3.5, 9.7, 16.0, 22.2, 28.6, 34.8 and 41.4 m from the S corner. These are either recessed joints or the
    downspouts; the two pipes the facade pass saw in Street View fall on two of these lines.
  - **6 small slot windows**, one centred over the inner pier of each pair, sit on the string course just under the
    coping. This is the same detail as the SW end's small top window over its pier, so the SE face repeats the SW end's
    composition 6 times.
  - Street View at 136 Tennyson Ave shows the slot nearest the S corner.
  - The model's 14 narrow strips and plain top band read as a different building from the court and from every oblique.
- **Fix:**
  - `SE_STRIPS = [(-414.2 + 3.1 * k, 1.50) for k in range(12)]` (centres u −414.2 … −380.1).
  - In the `facing_se` branch, add six slot holes at `u = -412.65 + 6.2 * j` (j = 0…5), each 0.56 m wide, at 30.80…31.65
    like the SW end. 3D suggests they may be a little taller, about 30.70…31.80. Add the same frame and glass detail as
    the SW small window.
  - At the pair divisions, u −416.2, −410.0, −403.7, −397.5, −391.1, −384.9 and −378.3, add 0.10 m wide, 0.04 m deep
    recessed joints in the skin from the granite cap (13.80) to the coping. Or, if a Street View check of the court shows
    they are pipes, put round pipes there; this resolves defect 2.
  - Keep the 4.5–5.5 m blank bay at the S corner.

### MEDIUM

**2. A downspout runs down the middle of SE window strip 2 and starts in mid-air.**
- **Where:** `facades.py` line 521, the pipe `(-411.0, V_SE, 18.0, 31.70, "v")` in `F_WINDOW_DETAIL`. It spans
  u −411.07…−410.93 at 0.04–0.18 m off the skin, from z 18.0 to 31.7. Strip 2 spans u −411.43…−410.33 (13.92…30.00).
- **Evidence:** `renders/review/se_mid.png`: the pipe crosses the glass, frames and spandrels of the second strip and ends
  above the second floor.
- **Fix:** put the SE pipes on piers, never over glass. With the defect 1 layout that means the pair-division lines at
  u −410.0 and −378.3. Run each to the granite cap at 13.80 with a shoe, or to `Z_GR`, unless Street View shows it
  stopping high.

**3. The NW stair doesn't follow the grade. The mid landing is buried up to 0.28 m at its NE end, and the first treads
are under the DEM.**
- **Where:** `F_ENTRANCE` (`LIFE_SCIENCE_ANNEX_ENTRANCE`), v 599.6…601.6.
  - Pad at 11.50.
  - Flight 1: 8 × 0.159 from u −421.1.
  - Landing at 12.77 over u −418.9…−412.5.
  - Flight 2: 7 × 0.159 from −412.5.
  - Upper landing at 13.88.
- **Evidence:** `collider_walk.txt`, DEM maximum across the stair width:
  - u −421.6…−420.6: the DEM is 11.65–11.90, but the treads are 11.50 / 11.66 / 11.82, so they are 0.07–0.24 m under
    the terrain.
  - The DEM has a plateau of **12.11–12.31 over u −419.5…−416.5**, then rises to 13.58 by u −410.2. The model's 12.77
    landing is therefore **0.6 m above grade** at u −418.6 and **0.05–0.28 m under it** over u −414.4…−412.4.
  - The terrain will poke through the landing and the bottom treads in the app (`stair.png` and `w_corner.png` show the
    terrain wedge over the lower flight).
  - Walkability is fine: the largest rise is 0.16, the upper landing is reached from the stair and from the NW passage
    (+0.11), and the door-axis ray stops at v 599.42.
- **Fix:** re-fit the flights to the DEM's real steps.
  - Flight 1: 5 risers of 0.15 from u −421.6 (11.45 → 12.20).
  - Mid landing at **12.20** over u −420.0…−416.3, which keeps it within ±0.1 of the DEM.
  - Flight 2: 11 risers of 0.153 (12.20 → 13.88) from u −416.3 to −412.8.
  - Upper landing at 13.88 over u −412.8…−403.7.
  - Where the upper flight and landing stand above the DEM on the outer side (v 601.6, up to ≈0.8 m at u −412.6), add a
    stone cheek wall (`MAT_CastStone`, 0.25 m) down into the grade.
  - Keep every tread at least 0.03 above the DEM, and move the rails with the flights. Re-run `collider_walk.py`.

**4. Two units in the mechanical well are missing; they are the two worst verify cells.**
- **Where / evidence** (lidar p90 per cell, `lidar_probe.py grid`):
  - **SW end:** u −417.0…−413.2, v 579.5…582.5. Returns are 35.4–36.2 (0.5 m grid: 35.4, 35.5, 35.8, 35.9, 36.1, 36.2),
    against the model's floor at 31.9. Verify cell (−701, 136) = G(−416.39, 580.10) is model 31.9 against lidar 35.87.
    It is a sixth air handler or a fan unit between `M_ScreenSW` and `M_AHU_0`.
  - **NE end:** u −379.5…−378.0, v 579.5…582.5. Returns are 34.4–35.6, against 31.9. Verify cell (−675, 163) =
    G(−378.95, 581.89) is model 31.9 against lidar 36.06. It is a lower unit hung off `M_AHU_4`, which itself ends at
    −379.5.
- **Fix:** in `massing.py` add `M_AHU_5`, `rectG(-417.0, -413.2, 579.5, 582.55)`, top 35.7, and `M_Unit_NE`,
  `rectG(-379.5, -378.0, 579.5, 582.55)`, top 35.3, both `MAT_MetalPanel` on `Z_ROOF4`. Give `M_AHU_5` intake louvres
  in `facades.py` like the others. Re-run verify; the worst-cell list should then be edge aliasing only.

### LOW

**5. `M_ScreenSW` sits about 0.7 m too far SW.**
- **Where:** `massing.py` line 109, `M_ScreenSW`, `rectG(-418.80, -418.20, 577.80, …)`. `M_ScreenSE` also starts at
  −418.8.
- **Evidence:**
  - The 1 m grid column u −418…−417 reads 36.5 in every row from v 577 to 588 (the screen). The column u −419…−418,
    where the model has the screen, reads 32.0 (the well floor).
  - The 0.5 m grid puts the 36.5 returns in u −418.0…−417.5.
- **Fix:** `M_ScreenSW` → `rectG(-418.0, -417.4, 577.8, V_NOTCH - PW)`, and start `M_ScreenSE` at −418.0. The louvre
  blades in `facades.py` follow the massing.

**6. The screen, the AHUs and the upper storey's SE face read pale cream in the imagery, not mid-grey metal.**
- **Where:** `MAT_MetalPanel` (0.70, 0.71, 0.72): `M_ScreenSE/SW`, the louvre blades, `M_AHU_*`, the ribbed panels on
  the `M_Upper` SE face and `M_UpperE`.
- **Evidence:** in the SE and SW Google 3D obliques the screen is a light band almost the colour of the cast stone, with
  pale AHUs behind it. The upper storey's court face looks plain and pale; any ribs are not visible at that distance.
- **Fix:** the material budget is full (8 of 8), so lighten `MAT_MetalPanel` to about (0.80, 0.79, 0.76). That is still
  distinct from `MAT_CastStone` (0.80, 0.77, 0.69) through its roughness and metallic. The rails, door leaves and pipes
  share this material and stay acceptable that light; the Street View pipes are white.

**7. Roof hatches are not where the lidar has them.**
- **Where:** `facades.py` line 578, hatches 0.9 × 0.9 × 0.55 in `F_ROOFS`.
- **Evidence:**
  - Hatches at (−405.0, 596.5) and (−394.0, 589.0) top out at 37.40, but the lidar there is flat at 36.80–36.86 (verify
    cells (−704, 156) and (−691, 158), both −0.54 / −0.60).
  - The hatch at (−378.5, 595.5) tops out at 32.45, against 31.92 (cell (−684, 173)).
  - The lidar does show a real item about 1 × 2 m at u −406.0…−405.0, v 584.0…586.0, top ≈ 38.0 (grid 38.0 / 37.7; verify
    cells (−696, 147), (−697, 147) and (−697, 146) are model 36.85 against 37.4–37.63). It is not modelled.
- **Fix:** replace the (−405.0, 596.5) hatch with a box `u −406.0…−405.0, v 584.0…586.0, 36.85 → 37.95`. Lower the other
  hatches to 0.25 m high, or drop them.

**8. The spandrel bands are only 1 cm in front of the glass.**
- **Where:** `strip()` in `facades.py`: `rect_w(d, …, WG + 0.01, 1, SPAN)` over `rect_w(wall.skin, …, WG, 1, GLASS)`.
  The audit measures the SE glass plane at 575.47 and the spandrels at 575.46 (COPLANAR 15 on the SE face and 3 on the
  SW).
- **Evidence:** a 1 cm separation will shimmer at the 100–200 m distances the sim shows this building from Fifth Ave
  and Bigelow Blvd.
- **Fix:** set the spandrel offset to `WG + 0.03`, or cut the glass at the bands (`F - 0.40 … F + 0.50`) so that they
  don't overlap.

**9. Hygiene (nits).**
- A `MAT_MetalPanel` top face in `F_ROOFS` is coplanar with the `M_UpperParNW` top (membrane) at 37.40 near
  G(−402.75, 599.17). It z-fights from above; raise it 0.02.
- `F_FACADE_NW` and `F_FACADE_SW` skins overlap 0.25 × 0.2 m at G(−419.94, 588.63), z 30.48, and the SE and SW copings
  overlap at G(−397.35, 575.25), z 32.58. Both pairs are the same material, so the overlaps are invisible. No change
  needed.
- The bottom faces of the massing volumes are all coplanar at 31.9. They are hidden.

### Noted, not defects
- The NE face below 33.9 and the NW face u −403.6…−375 below 23.1 are plain massing faces: party walls covered by
  Langley Hall. That is correct.
- In Street View the glass reads pale green in the lower panes and bluer above, with more transoms than modelled
  (about every 1.2 m). The dark `MAT_Glass` is the shared material, which is acceptable.
- The kiosk (u −392.3…−387.8, v 567.6…571.2, top 17.30) matches its lidar and Street View; it is part of the annex.
- The penthouse legs are walled enclosures with dark roofs inside (Google 3D SW oblique). Modelling them as solid boxes
  at the coping height is fine at this scale.
- `verify` without `--accept-iou` rewrote `hero/verify.json` with `ok: false`. The export pass must re-run it with the
  waiver ("Langley Hall wraps the NW and NE faces (270 cells) plus trees in the NW passage and along Tennyson Ave; masked
  annex-only IoU 0.988").
- Landscape hand-off: the lantern posts, ivy and the shrub bed along the SW end and the S corner, the court walk and the
  lawn are in NOTES.md and belong to a landscape spec.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/massing.py` and `src/facades.py` (pre-fix copies `src/*_preexport.py.bak`). The model is
rebuilt by `facades.py`, which re-runs `massing.py`. Box UVs (1 unit = 1 m) are re-applied to every mesh.

| # | Severity | Fix |
|---|---|---|
| 1 | high | The SE face now has `SE_STRIPS = [(-414.2 + 3.1k, 1.50)]`, k = 0..11: 12 strips 1.50 m wide on a 3.1 m module, in 6 pairs. It also has 6 slot windows (0.56 m, 30.80..31.65, with the SW end's glass and transom) over each pair's inner pier at u -412.65 + 6.2j. 7 recessed joints (0.10 wide, 0.04 deep, granite cap to roof) sit at the pier centres u -415.75 + 6.2j; these are the pair divisions plus both ends. I kept them at the true pier centres, 0.15-0.45 m off the review's measured lines, so they never touch glass. The S-corner and NE blank bays are 4.75 and 4.35 m. |
| 2 | medium | The SE downspouts stand on two of the pair-division joints (u -409.55 and -378.55) and run from the granite cap at 13.80 to 31.70. None crosses glass. |
| 3 | medium | The NW stair is re-fitted to the bilinear DEM maximum across the 2 m band (`renders/review/stair_grade.py`). Flight 1 has 6 risers of 0.145 from the sidewalk (11.45 at u -422.45). The mid landing at 12.32 spans u -420.95..-417.2, where the DEM max is 11.83..12.28. Flight 2 has 10 risers of 0.166. The upper landing is at 13.98 over -414.5..-403.7; its DEM max is 13.93 at the NE end, so the door sill rose from 13.88 to 13.98. A 0.25 m stone cheek wall, 0.30 m over the treads, runs along the open side of flight 2 and the high part of the upper landing, with a guard rail on it. The rails follow the flights. `collider_walk_after_fix.txt`: every stair-line sample has the collider above grade (minimum clearance >= 0.06 on the centre, inner and outer lines). Risers on the centre line are at most 0.17, apart from a 0.20 first riser off the sidewalk (player STEP 0.36). The door-axis ray stops at the wall (v 599.42). The landing from the NW passage is a 0.21 step. |
| 4 | medium | Added `M_AHU_5` (u -417.0..-413.2, v 579.5..582.55, top 35.7) with intake louvres above the duct bank, and `M_Unit_NE` (u -379.45..-378.0, top 35.3). Both are in facades' `MECH` set. Cell (-675,163) went from 31.9 to 35.3 against lidar 36.06. Cell (-701,136) is no longer in the worst list. |
| 5 | low | `M_ScreenSW` is now u -418.0..-417.4 and `M_ScreenSE` starts at -418.0 (`U_SCREEN_SW`). The louvre blades and posts follow. The SW-strip hatch that now sat under the screen is dropped. |
| 6 | low | `MAT_MetalPanel` is (0.80, 0.79, 0.76) in both scripts. |
| 7 | low | The (-405, 596.5) hatch is replaced by the roof item u -406..-405, v 584..586, 36.85..37.95. The remaining hatches are 0.25 m high, which also clears the coplanar 37.40 top in nit 9. |
| 8 | low | The spandrel glass is at `WG + 0.03`, 3 cm proud of the glass. |
| 9 | nit | The coplanar F_ROOFS top is gone with fix 7. I made no change to the invisible same-material overlaps. |

Verify, re-run with `--accept-iou` (Langley Hall wraps the NW/NE faces, trees in the NW passage and on Tennyson Ave, DSM-only edge
cells; masked annex-only IoU 0.988): `ok: true`, iou_lidar_tolerant 0.775 (waived), roof median 0.03 m, p95 0.45 m
(was 0.50), 0 model-only cells. The worst cells left are the AHU front edges and the 37.4 parapet edge aliasing.

Budgets (`hero.mjs stats`): 4,594 tris, 8 materials, SHADOW 344 / 3,000, COLLIDER 2,796 / 8,000, no collapse.
Pack: `public/models/life_science_annex.glb` 157.9 kB, 8 meshes / 8 primitives, `pack.json` ok. Renders after the fixes are in
`renders/after_fix/` (court, se_mid, stair, w_corner, well, door).
