# Zupancic Family STEM Center (Central Catholic HS): independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; massing and facades were already built and verified). I reviewed the model
only and changed nothing. The .blend was never saved: every probe and render ran from scratch scripts outside the repo
(Blender `-b`, no `save_mainfile`). Every render and the Chrome session held a `render-lock.mjs` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G19 from NOTES.md (TH = 19°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `ZUPANIC_STEM` in `blender/zupanic_stem.blend` (63 mesh objects, 4,584 tris, 13 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify zupanic_stem` and `hero.mjs stats zupanic_stem`, re-run by me: identical to the facade pass.
- A world-space audit of every model object:
  - bounds in G19, materials, `cm_collide`, `text`
  - bottom vertices against the DEM, and door / sill heights against the DEM at the wall and 1.5 m out
  - massing normals by ray parity (all outward, all closed)
  - a coplanar scan between and within objects (≤ 5 mm, normals within 3°)
  - material flags (`use_backface_culling`)
- Blender WORKBENCH renders (REF hidden except terrain): top-down, 8 obliques (every 45°, 85 m out, 55 m up, 35 mm,
  target G19 (−43, 176)), and eye-level views: Neville St head-on (from the Street View spot G19 (−66.3, 171.8)), SW
  corner, W lower-campus door, S lot, SE oblique, E plaza, plaza/lobby corner, N lot (Street View spot G19
  (−45.8, 211.9)), N stair from the NE, the gap between the stair and the annex, the low wing's east face, the roof
  from the SW. 3 views again with backface culling (obliques h45 / h225, stair gap).
- Google Maps 3D (viewed only, nothing saved): top-down (heading 71), obliques from W (h71), NNW (h161), E (h251),
  SE (h296), S (h341), and a close view of the SE tower's east face (h271).
- Google Street View (viewed only, nothing saved):
  - 212 S Neville St, Mar 2025: h60 (W face south section and its L1) and h45 pitched up (parapet lettering)
  - 306 S Neville St, Mar 2025: h341 (south face, from the S end of Neville St)
  - north lot, Nov 2020: h150 (north face, door at the landing, stair)

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.02 m, p95 0.21 m, bias −0.01, IoU tolerant 0.9896, 0 model-only cells, model max 19.75 against DSM 20.38. All targets met, no waiver. The 11 lidar-only cells are the Neville St planting / retaining wall, the trees E of the low wing and the SE tower's east-face smear (NOTES.md). The worst cells are the stack tops and the low wing's small units. |
| Massing | 4 | Google 3D top-down and obliques match: the 13.9 × 44.9 m main block with a full white coping, the two W bays where the coping steps down, the L-shaped SE tower with two rounded east corners rising above the main roof, the taller NE tower, the annex north of it, and the one-storey low wing on the plaza. The NE tower's SE corner is rounded in imagery and square in the model (defect 7). The open triangle at the lobby corner could not be confirmed or refuted from imagery; the lidar reading (grade returns) stands. |
| West facade (S Neville St) | 4 | Street View matches closely: 3 sections of 3 tall 2-lite groups with clear / blue / clear / blue / clear bands, the two bays with a narrow strip over a small window, the cast-stone belt course, the louvre under the S bay, the grey "D" service door, and both parapet lettering panels. But the L1 "double door under a canopy" is not there (defect 2), and `SIGN_1` sits about 3.5 m too far north (defect 8). |
| South facade (lower campus) | 2 | The 3D oblique from the S and Street View from 306 S Neville St both show, west to east: group, group, a tall light-glass strip, then the SE tower's plain brick front with its rounded corner. The model has its 2nd group where the strip is, and the strip on the tower front, which is blank in reality (defect 1). The white canopy and the glass entrance under the strip are right. |
| East facade (plaza) | 4 | 3D h251 / h296: 4 curtain-wall bays between brick piers with two blue spandrel bands, the cross on the SE tower's east face (arm high up, as the lidar ledge), the tall glass slit on the NE tower, the glazed low-wing storefront on the plaza. The cross bar's foot (z 1.6, 2.7–3.0 m above grade) could not be checked. |
| North facade / annex | 4 | Street View Nov 2020: 3 groups, the east one with a glass door at a raised landing, a concrete flight rising from the east with a steel rail, the lower annex face east of the main block and the low wing's north door with a metal canopy. The flight's south side is open (defect 4). |
| Roofs | 4 | Penthouse (light ribbed box), 5 stacks at the lidar positions, 3 RTUs, the low wing's two units and the NE tower louvre all in place. The RTUs read as dark fan arrays in the top-down, not light boxes (defect 9). |
| Ground contact | 4 | Every grade-bearing object reaches below the DEM (`M_Main` −1.2…−6.6, skins −0.6…−5.0, tower / annex / wing −1.1…−2.1). N door threshold on the landing, plaza doors at grade +0.0, W service door −0.0…−0.05. The W double door's top 0.21 m runs behind the canopy slab (defect 2), and the S L1 window at u −45.3 has its sill 0.0–0.15 m below the DEM at the wall line (defect 6). |
| Model quality (web) | 3 | 4,584 / 60k tris, 13 materials (all distinct real materials; `model-pack.mjs` regroups them into ≤ 8 meshes, one primitive per material), glass naming ok, 2 `SIGN_` panels (10 tris, `text`, `cm_collide = 0`), SHADOW 220 / 3,000, COLLIDER 3,037 / 16,000, massing closed and outward. But the N stair is open on its south side east of the main block (defect 4), every material is double-sided (defect 3), and there are two small coplanar overlaps (defect 5). |

## Lidar metrics

`hero.mjs verify zupanic_stem` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.21 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.014 m | |
| iou_lidar (raw) | 0.8768 | |
| iou_lidar_tolerant | **0.9896** | ≥ 0.97 ✔ |
| iou_osm | 0.8635 | (OSM outline is 1.1 m off) |
| cells lidar-only > 1 m | 11 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 19.75 / 20.38 | |

`gate_missed` [] and `targets_missed` []. No `--accept-iou` waiver is needed. `hero.mjs stats`: ok.

## Prioritized defects

### HIGH

**1. South face layout is shifted by one bay: the 2nd window group and the tall glass strip are in the wrong places, and
the SE tower's front should be blank brick.**
- **Where:** `F_Main_S_skin` / `F_Main_S_detail` (`ZUPANIC_STEM_FACADE_S`, wall v 153.5, u −52.45…−40.0) and
  `F_TowerSE_S_skin` / `F_TowerSE_S_detail` (wall v 153.55, u −40.0…−35.7). In `facades.py`: the SOUTH block
  (`for uc in (-48.7, -42.8): group(...)`) and the `TowerSE_S` block (`flush_glazing(t, 0.55, 3.75, ...)` +
  `strip_frame`). Now: groups centred at u −48.7 and −42.8 (2.4 m wide); light-glass strip at u −39.45…−36.25 on the
  tower front. World centre of the current strip ≈ (−86.9, 133.1).
- **Evidence:**
  - Google 3D from the S (h341, ≈ 19.5 px/m on the face): from the SW corner, group 1 at u ≈ −50.9…−48.1, group 2 at
    u ≈ −47.1…−44.3, a tall light-glass strip at u ≈ −43.2…−40.6 under the lower (main) parapet, then the tower front
    (u ≈ −40.3…−34.5) in plain brick that rises above the main roof. The tower top's L-notch is directly above the
    strip, so the strip is on the main block, not the tower.
  - Street View, 306 S Neville St, Mar 2025, h341 (zoomed): the same order, group, group, strip, blank tower front with
    the rounded corner on the right. The strip's head and sill line up with the groups'. The glass door under the
    canopy sits under the strip.
  - Model render `s_lot` / `obl000` shows group, group(over the strip location), strip on the tower front.
- **Fix** (`facades.py`):
  - SOUTH: groups at `uc in (-49.5, -45.7)`, width 2.4. L1 windows under them: `(-49.5, -45.7)` (see defect 6 for the
    sill at −45.7).
  - Add the strip as a punched opening in the Main_S skin: `punched(w, holes, su(-43.3), su(-40.45), Z_G0, Z_G1,
    GLASS_C, 3, [Z_G0 + 1.5 * k for k in range(1, 8)])` plus `surround(w.db, su(-43.3), su(-40.45), Z_G0, Z_G1)`
    (or a projecting `strip_frame` on the skin). It leaves 0.45 m of brick to the tower corner at u −40.0. Keep the
    glass entrance at u −43.2…−41.4 under it.
  - TowerSE_S: delete the `flush_glazing(t, 0.55, 3.75, ...)` strip and its `strip_frame`; keep the belt, the canopy
    and the grade-level glass doors. The tower front is brick from grade to 19.72.
  - Optional (low confidence): a narrow dark-glass slit near the rounded corner, u −36.9…−36.5, z 3.0…15.0
    (3D h341 shows a thin vertical slit there).

### MEDIUM

**2. West face L1: the canopy and the white double door at v 158.9–160.7 are not in the imagery; there is a second
window pair there. The modelled door also runs up behind the canopy.**
- **Where:** `F_Main_W_skin` (canopy box `MAT_MetalPanel`, G19 u −55.30…−52.45, v 157.0…162.5, z −0.45…−0.10, world
  centre ≈ (−103.5, 133.3)), fascia in `F_Main_W_detail` (u −55.31…−55.25), and the `door_in` at v 158.9…160.7
  (`facades.py`: `for va, vb in ((154.6, 156.4), (158.9, 160.7))` and the two `w.mb.box(sv(162.5) ...)` /
  `w.db.box(sv(162.45) ...)` lines).
- **Evidence:**
  - Street View 212 S Neville St, Mar 2025, h60 (zoomed on L1): north to south below the belt course: the louvre under
    the S bay, a pair of tall narrow reflective lites (≈ v 164), a second identical pair (≈ v 160), then the grey
    double door with a "D" plate (≈ v 155.5). No canopy projects anywhere along the W face; the door heads sit about
    1.5 m under the belt course in plain brick.
  - The door's DEM-based bottom is −2.54, so its head is at −0.24, while the canopy underside is −0.45: 0.21 m of the
    door hides behind the slab (render `w_canopy`).
  - The lidar object at z −0.10 is within 3 m of the wall, on the planting strip between the building and the Neville
    St retaining wall (trees / the wall cap); it is not a canopy.
- **Fix:**
  - Replace the `door_in` at v 158.9…160.7 by the same opening as v 164: `punched(w, holes, sv(160.8), sv(158.8),
    -1.45, 0.75, GLASS_C, 2, (0.2,))` + `surround(..., 0.10)`. Keep the service door at v 154.6…156.4.
  - Delete the canopy and its fascia. Expect one or two more lidar-only cells; no gate or target is at risk
    (massing IoU was 0.9845 without the canopy).

**3. All 13 materials are double-sided.**
- **Where:** `MAT_BrickRed`, `MAT_CastStone`, `MAT_RoofMembraneDark`, `MAT_MetalPanel` (created in `massing.py`
  `MATS` loop) and the 9 created by `mat()` in `facades.py`. All have `use_backface_culling = False`, so the glTF
  exporter writes `doubleSided: true`.
- **Evidence:** `src/heroes/materialLibrary.ts` keys canonical materials by `side`, so these land in DoubleSide classes
  rather than the FrontSide classes most heroes share (same finding as Alumni Hall, defect 3). The backface-culled
  renders (`obl045_cull`, `obl225_cull`) show no holes in the shell; the only open geometry is the stair (defect 4).
- **Fix:** set `m.use_backface_culling = True` in the `MATS` loop of `massing.py` and in `mat()` of `facades.py`.
  Fix defect 4 first. Glass can be culled too: every pane is built facing outward. Re-run `hero.mjs stats`.

**4. The north stair is open on its south side where it runs past the main block's NE corner.**
- **Where:** `F_N_stair_skin` (`ZUPANIC_STEM_FACADE_N`): the step boxes are built with sides `"BTR"` (no south `F`
  face). From u −38.55 (main NE corner) to u −36.10 the steps stand clear of any wall: the annex north face is at
  v ≈ 196.7…196.1 there, 1.7–2.3 m south of the stair (v 198.4…200.0). World ≈ (−99.4, 175.6).
- **Evidence:** render `stair_gap` (eye at G19 (−35.2, 196.6), looking NW): each step is a hollow sliver with no south
  side, a saw-tooth of thin walls. Street View (north lot, Nov 2020) shows a closed concrete flight running along the
  wall from the east up to the landing.
- **Fix** (`facades.py`, N stair block): give every step `"FBTR"` (the hidden ones cost 2 tris each), or add one
  stepped profile polygon at v = 198.4 facing −v over u −38.55…−36.1 from `zlo` to each step top. Keep `MAT_Concrete`.

### LOW

**5. Two small coplanar same-facing overlaps.**
- `F_Main_W_detail` fascia top (`MAT_WhiteMetal`, z −0.10) on the W canopy top (`MAT_MetalPanel`, z −0.10), strip
  u −55.30…−55.25, v 157…162.5. Goes away with defect 2.
- `F_LowWing_0_detail` first storefront mullion (`MAT_MullionSilver`): its east face at u −38.51 lies on the east
  curtain-wall pane (`F_Main_E_CW_skin`, `MAT_GlassBlue`, bay 3) over v 175.29…175.41, z 2.0…5.6; world ≈
  (−93.6, 153.4). Fix: start the low-wing storefront mullions at s = 0.06 (or skip the k = 0 mullion on `LowWing_0`;
  the curtain wall's pier/mullion covers the joint).

**6. South L1 window at u −45.3 is partly under grade.**
- **Where:** `F_Main_S_skin`, punched opening u −46.25…−44.35, sill −1.45 (stone sill box down to −1.59). The DEM at
  the wall line is −1.31…−1.48 there (−1.67…−1.83 1.5 m out); the S face grade rises from −2.66 at the SW corner to
  −1.05 at u −43.2.
- **Fix:** with defect 1, put the L1 window under group 2 (u −45.7) with its sill at `max(-1.45, dem_at_wall + 0.35)`
  ≈ −1.0, head 0.75. The window under group 1 (u −49.5, DEM −2.4) keeps −1.45.

**7. The NE tower's SE corner is rounded in reality, square in the model.**
- **Where:** `M_TowerNE` corner `TNE[1]` = G19 (−35.13, 182.00), world ≈ (−92.5, 160.6); also its coping lips
  `F_TowerNE_lip0/1_detail` and the low-wing diagonal that ends there.
- **Evidence:** Google top-down (h71) and 3D h161 / h251: the corner reads as a radius like the SE tower's (r ≈ 1.2).
- **Fix:** replace `TNE[1]` in `massing.py` by a 3-segment arc of r 1.2 between the S wall (G19 v 182.0) and the
  E wall (G5 u −76.65), like `arc19` for `TSE`; rebuild the lips along it. Re-run verify (expected change < 0.001).

**8. `SIGN_1` ("Rudolph F. Zupancic '50") sits about 3.5 m too far north.**
- **Where:** `SIGN_1` (`ZUPANIC_STEM_FACADE_W`), G19 u −52.47…−52.45, v 165.6…170.8, z 15.82…16.40, centred over
  the S bay (v 168.2).
- **Evidence:** Street View 212 S Neville St, h45 pitched up: the lettering starts just south of the bay's strip
  window and runs over the north group of the S section (group at v 164.0); "Science / Technology / Engineering /
  Math" is over the S-most group as modelled.
- **Fix:** move `SIGN_1` to v 161.8…167.0 (same z, text, `cm_collide = 0`). `SIGN_2` stays.

**9. Rooftop units read too light.**
- **Where:** `M_RTU1..3` (`MAT_MetalPanel` boxes) and the fan plates in `F_Roof_items_detail`.
- **Evidence:** Google top-down: RTU1/RTU2 (u −47.5…−44.6, v 159…165) and RTU3 (u −48.4…−44.3, v 188.6…190.9) are
  dark-grey fan arrays (2 × 3 round fans), while the penthouse is the light ribbed box (as modelled).
- **Fix (optional):** give the RTU tops 3 fan discs per unit in `MAT_Louvre`, or move the RTU top faces to
  `MAT_Louvre`. Keep the lidar tops.

## Notes for the export pass

- Defects 1, 2, 4, 5, 6, 8 and 9 are facade-only and do not touch `ZUPANIC_STEM_MASSING`, so the SHADOW proxy is
  unchanged. Defect 7 touches the massing. Re-run `hero.mjs verify` after the facade re-run in any case.
- The south canopy depth (1.3 m held for the lidar vs ≈ 2.4 m in Street View and the 3D mesh) is a deliberate
  compromise recorded in NOTES.md; I agree with keeping it.
- `data/signs.json` is a shared file; the style suggestion in NOTES.md (light metal letters on brick) belongs to the
  integrate step.
- Suggested manifest `viewpoints`:
  - S Neville St, W face head-on: eye (−118.6, 140.9, 0.3), target (−105.6, 145.6, 6.0)
  - S end of Neville St, SW corner: eye (−109.9, 110.2, −2.3), target (−101.0, 139.7, 5.0)
  - plaza, east curtain wall: eye (−73.6, 152.3, 3.3), target (−92.1, 149.1, 7.0)
  - north lot: eye (−112.3, 185.4, 4.4), target (−104.3, 173.9, 6.0)

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run
`facades.py`, which rebuilds the massing in-process and saves). The pre-fix .blend was backed up outside the repo
before the run. Check renders (WORKBENCH, backface culling on, under the `zupanic_stem` render-lock slot): S lot,
W lower-campus wall, stair gap, plaza corner, obliques h45 / h225, roof, SE oblique. No holes.

| # | Sev. | Fix |
|---|---|---|
| 1 | high | South face re-laid out W→E: groups at u −49.5 and −45.7 (2.4 m), L1 windows under both, and the tall light-glass strip as a punched opening in `Main_S` at u −43.3..−40.45 (z 3.0–14.5, 3 columns, transoms every 1.5 m, cast-stone surround) over the kept glass entrance at u −43.2..−41.4. The glazing strip and its frame are gone from `TowerSE_S`; the tower front is plain brick with the belt, canopy and grade doors, plus a narrow dark slit at u −36.9..−36.5, z 3–15. |
| 2 | medium | W face L1: the double door at v 158.9–160.7 and the metal canopy + fascia are deleted. In their place is a second pair of tall narrow lites (v 158.8–160.8, sill −1.45, head 0.75, surround), like the one at v 164. |
| 3 | medium | `use_backface_culling = True` on every material (massing.py `MATS` loop and facades.py `mat()`). |
| 4 | medium | N stair: every step past the main block's NE corner (u > −38.55) is built `FBTR`, so the flight's south side is closed. |
| 5 | low | The W canopy fascia overlap went with defect 2. The low wing's south storefront skips its k = 0 mullion (`flush_glazing(..., skip=(0,))`), so nothing lies on the E curtain-wall pane at u −38.51. |
| 6 | low | L1 sills are now max(−1.45, DEM at the wall line + 0.35): the S window at u −45.7 sits at −0.99, and the others stay at −1.45. |
| 7 | low | The NE tower's SE corner is a 3-segment r 1.2 fillet (`fillet()` / `ARC_NE` in massing.py). The low wing outline wraps the same arc. `TowerNE_S` ends at the arc, and the tower copings follow it (7 lips). |
| 8 | low | `SIGN_1` moved to v 161.8..167.0 (same z, text, `cm_collide = 0`). |
| 9 | low | RTU tops are `MAT_Louvre` (dark), each with a 2 × 3 array of `MAT_RailSteel` fan plates in place of the 2 light plates. |

After the fixes (`hero.mjs verify` / `stats`):

| Metric | Before | After |
|---|---|---|
| iou_lidar_tolerant | 0.9896 | 0.9885 |
| roof_residual_median_abs | 0.02 m | 0.02 m |
| roof_residual_p95_abs | 0.21 m | 0.23 m |
| cells lidar-only > 1 m | 11 | 12 (the removed W canopy at (−103, 132), as the review expected) |
| cells model-only > 1 m | 0 | 0 |
| targets_missed / gate_missed | none | none |
| triangles | 4,584 | 4,766 (packed 4,746) |
| SHADOW / COLLIDER | 220 / 3,037 | 244 / 3,165 (no collapse) |

Export + pack (`--glass-id`): `public/models/zupanic_stem.glb` is 169.5 kB, with 8 meshes, 13 primitives, 4,746 triangles
and 13 materials. The glass ids are 4 glazing primitives, with 68 open and 206 punched triangles. `hero/pack.json` has `"ok": true`.
Manifest: `data/heroes/zupanic_stem.json`. `hideProcedural` is empty because no other OSM building overlaps the footprint.
It has 3 viewpoints (neville-st-west, south-lot, east-plaza) and 4 sources.
