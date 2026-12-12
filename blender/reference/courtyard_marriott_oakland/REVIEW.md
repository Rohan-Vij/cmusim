# Courtyard Pittsburgh University Center: independent fidelity review

2026-12-12. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. Renders and the Chrome session held a `render-lock.mjs` slot (owner `courtyard_marriott_oakland`).

Frame from NOTES.md: grid G, origin world (-776, 132), rotated +43.43 deg CCW. `x = -776 + u cos - v sin`,
`y = 132 + u sin + v cos`. u runs SW (Lytton Ave) to NE (Tennyson lot); v runs SE (Alumni Hall alley) to NW (wing).
Model: `COURTYARD_MARRIOTT_OAKLAND` in `blender/courtyard_marriott_oakland.blend`, 65 mesh objects, 20,909 tris,
11 materials, 4 signs. Not CMU: the manifest needs `"cmu": false`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below). `src/iou_cells.py` re-run (404 lidar-only cells:
  284 tree, 120 "flat"). `renders/rasterG.png` shows every outside cluster, the "flat" ones included, as round crowns.
- Read-only probes in `renders/review/`:
  - `probe.py`: object inventory with (u, v) extents, materials and custom props (`inventory.txt`).
  - `probe2.py`: builds `COLLIDER_COURTYARD_MARRIOTT_OAKLAND` in memory with `kit/proxies.py`, walks 17 approaches in 0.1 m
    steps (down-rays from z + 1.8 against max(DEM, collider)), fires horizontal rays into the doors, and casts rays
    at DEM + 0.05 m through every outer face to find a floating base (`probe2.txt`).
  - `probe4.py`: coplanar overlapping faces between different objects or materials (`probe4.txt`).
- Headless WORKBENCH renders in `renders/review/` (`multi.py`): `top`, `obl000…obl315`; eye level `sv_lytton`,
  `sv_lytton_nw`, `drive_in`, `lobby`, `medical`, `drive_ne`, `ne_lot`, `ne_door`, `wing_n`, `wing_w`, `restaurant`,
  `patio_se`, `alley`, `upper_strip`; aerials `air_roof`, `air_well`, `air_sw`, `air_nw`.
- Google imagery, viewed only (nothing saved or traced):
  - Google 3D obliques from the SW (heading 45, about 90 m up) and the NE (heading 225, 90 m and 45 m up).
  - Street View at 171 Lytton Ave (Sep 2022), heading 60: the drive-through, circle window, pylon, skylight,
    flagpoles, the Lytton canopy, the retaining wall with the UPMC sign and the stairs, the medical canopy and link.

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.03 m, p95 0.31 m, 0 model-only cells. Model top 45.20 (penthouse stacks) against DSM max 44.98. The IoU gate miss is trees only (see "Lidar"). |
| Massing | 4 | Slab, end pavilions, penthouse, SE plant well, both podiums, link and the gabled medical wing all match the Google 3D obliques from SW and NE. Minus one: the gable ridge cap floats across the plant well (defect 1), and two small rooftop items are missing (defect 9). |
| SW facade (Lytton) | 5 | The Google 3D SW oblique gives, NW to SE: circle window on the pavilion's plain half, pavilion pair, single, pair, single, brick shaft, three pairs, SE pavilion pair. That is exactly the model's sequence (4.75 / -2.0 / -9.0 / -15.5 / shaft / -31 / -38.5 / -45.6 / -53.9). 8 window rows, a white top band with the floor-9 windows cut into it. Street View confirms the drive-through, the skylight, three flagpoles and the dark canopy. |
| NE facade (Tennyson lot) | 2 | **Wrong rhythm.** The Google 3D NE oblique (45 m, heading 225) shows, SE to NW: SE pavilion pair, then five evenly spaced pairs, one single, one pair, then the NW pavilion as plain brick with only the circle window. That is 7 pairs and 1 single. The model has 11 columns: it alternates pairs and singles (singles at -47.2 / -37.5 / -26.5 / -15.5) and adds a pair column on the NW pavilion (4.75) that is not there (defect 2). The podium's seven arched windows and the white top band are right. |
| Ends (SE alley, NW over the link) | 4 | Pair columns, service doors with stoops and the lobby-level windows read plausibly. No imagery of the SE end was checked closely. |
| Medical wing and link | 4 | 4 storeys of buff brick, a dark gable inside a flat ring, a glazed link, a curved glass canopy with a purple fascia: all match Street View and the obliques. The E face is generic (NOTES says so). |
| Roofs | 3 | Standing seams, the penthouse coping, louvred end units and podium hatches are good. Minus two: the ridge cap floats 1.8 m over the plant well (defect 1), and the penthouse stacks are where lidar sees a flat roof (defect 7). The end decks are light grey / white membrane in Google 3D, but the model uses dark membrane (defect 8). |
| Ground contact | 3 | Base rays found gaps only under the SW patio. Its slab underside (10.40) floats up to 0.9 m over the falling Lytton grade (9.48-10.31) for v -49..-43 (defect 3). The NE podium's side door is sunk 0.27 m into the sidewalk, and its SE steel door and stoop are buried 0.50 m, because both use the wall's minimum grade (defect 4). |
| Entrances & street | 4 | Collider walks all pass. Lobby: drive 11.2 to curb/sidewalk 11.42 (max riser 0.25), stops at the door frame (v 2.76). Drive-through: both lanes run Lytton to lot with no step and ≥ 3.31 m headroom. Medical door: drive 11.27, door frame hit at u -13.51, sill 11.40. Restaurant: grade 11.16 to patio 11.30, door frame hit at u -29.28. Wing W door: landing 14.17, frame hit at u -29.34. SE alley doors: risers ≤ 0.13. Minus one: the buried and sunk podium doors (defect 4). Also, the patio's SE end is a 1.3 m drop to the Lytton walk. The patio rail is `cm_collide = 0`, so it guards nothing (defect 3). |
| Model quality (web) | 4 | 20,909 / 60k tris. `SHADOW` 552 / 3000. `COLLIDER` **15,813 / 16,000**: only 187 tris of headroom (defect 5). 9 shared visual material names; glass is `MAT_GlassDark` / `MAT_SkylightGlass`. The z-fight candidates are small: wing N glass vs frames (24 sample hits, z 16.0), and seam and penthouse bottoms that are hidden. |
| Signage | 4 | `SIGN_1..4` are plain panels with real `text` (clearance signs, two UPMC signs). No hotel lettering is right for the 2020-24 imagery. The "13' Clearance" wording on the same beam as "11'" is doubtful (defect 10). |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9214 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (trees only; waiver needed) |
| iou_lidar / iou_osm | 0.8501 / 0.8499 | |
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.31 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 407 | street trees on all four sides (`src/iou_cells.py`, `renders/rasterG.png`) |
| model_max_z / DSM max | 45.20 / 44.98 | penthouse stacks (defect 7) |

Worst roof cells:
- (-751, 95) and (-750, 94), u -7.3, v -44..-45.5: model 42.40, lidar 40.6. This is the ridge cap over the plant well (defect 1).
- (-769, 104), (-767, 105), (-770, 103) and (-766, 106): model 45.20, lidar 44.13-44.21. These are the penthouse stacks (defect 7).
- (-766, 92), (-767, 91) and (-770, 94), u -20..-22, v -32..-36: model 17.30, lidar 18.4-18.6. A rooftop unit on the SW podium is missing (defect 9).
- (-796, 154), u 0.6..1.3, v 29..29.7: model 31.3-31.5, lidar 32.1-32.4. `W_PlantRoom` stops about 0.8 m short (defect 9).

The waiver is valid: every lidar-only cell outside the outline is a round crown in `rasterG.png`, including the 120 the
classifier calls "flat" (u 31-35 v 28-48 E of the wing, u 12-32 v 47-51 on Bigelow). No building cell is missed.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The gable ridge cap floats 1.8-2.0 m over the SE plant well.**
- **Where:**
  - `R_RoofSeams` (ROOFS): the ridge-cap box `rfd.boxuv(-7.30, -6.85, G_V0, G_V1, 42.28, 42.40, ROOFM)` in `src/facades.py`
    (roofs section). It runs over v -49.6..2.5.
  - Under it, over v -49.0..-42.0, there is no gable, only `T_WellWall` (top 40.60) and the well floor at 38.40.
    The world centre is about (-749.9, 94.1).
- **Evidence:**
  - Verify's two worst cells: model 42.40 against lidar 40.6.
  - `air_well.png` shows the cap as a dark bar in the air.
  - The Google 3D SW oblique shows the ridge broken by the recessed fan well.
- **Fix:**
  - Split the cap into v G_V0..-49.0 (over `T_GableRim`) and v -42.0..G_V1.
  - Re-run verify: those two cells should drop to about 0.

**2. The NE face window columns do not match the real elevation.**
- **Where:** `T_SlabFacades` / `T_SlabWindowFrames`, the NE branch of the column layout in `src/facades.py`:
  - singles at v -47.2 / -37.5 / -26.5 / -15.5
  - pairs at -43 / -32 / -21
  - bay N pairs at -9.1 / -3.1
  - the NE pavilion pair at 4.75 (world around (-753, 112) mid-face)
- **Evidence:** the Google 3D NE oblique (camera about 40.44655,-79.9536, 45 m, heading 225, tilt 72) and the 90 m
  oblique from the same heading both show, SE to NW:
  - pair (SE pavilion)
  - pair, pair, pair, pair, pair: evenly spaced, with plain brick between them and **no singles**
  - **single**
  - **pair**
  - NW pavilion, **plain brick with only the circle window** (no pair column)

  That gives 8 columns. The model has 11 (`obl225.png`). NOTES admits the NE rhythm was "mirrored from the SW face".
- **Fix:**
  - Re-lay the NE face as: bay S pair about -53.7; five pairs evenly spaced over about -46..-16 (about 7.5 m pitch);
    a single about -9; a pair about -3 (both in bay N).
  - Drop the pair on the NW pavilion and keep its circle window.
  - Check the positions against the same oblique before fixing them (the far end is foreshortened).
  - Put any new frames in `_MULLION_DETAIL`. Fewer columns should also free collider tris (see defect 5).

**3. The SW patio floats above the Lytton grade at its SE end and is a 1.3 m unguarded drop.**
- **Where:** `P_SWPodium`: the patio slab `pod.boxuv(CAN[0], SW_POD[0], -48.60, -10.50, PATIO - 0.9, PATIO, CONC)`.
  It is u -34.2..-29.05, top 11.30, underside 10.40. The world at the SE end is about (-769.2, 75.1).
- **Evidence:**
  - DEM along u -35.2 falls from 11.27 (v -15) to 10.04 (v -45) and 9.50 (v -49).
  - `probe2` base rays pass under the slab at v -49..-43, where the gap is 0.1-0.9 m.
  - The walk `patio_edge_SE` is blocked by a 1.27 m face at u -34.1.
  - `patio_se.png` shows the slab end hanging over the slope.
  - The patio railing (`P_SWPodiumDetail`) is `cm_collide = 0`.
- **Fix:**
  - Take the slab down to the lowest grade along its outer edge minus 0.3 (about 9.2), so the raised SE end reads as
    a solid plinth or retaining edge in brick or concrete.
  - Alternatively, step the patio down with the grade south of the canopy (v < -35).
  - Optionally give the rail's top rail a thin colliding box where the edge is more than 0.5 m above grade.

**4. NE podium doors are sunk into or buried in the grade (they use the wall's minimum grade).**
- **Where:** `P_NEPodium`, all in `src/facades.py`:
  - **NW side entrance** (u 11.8, v -3.3, world (-765.2, 137.7)): `g_nn = NNW.gmin()` = 11.42, but the grade at the door
    is 11.69, so the glazed door and frame start 0.27 m below the sidewalk (`ne_door.png`).
  - **SE steel door** (u 13.5, v -57.75, world (-726.5, 99.3)): `g_ns = NSE.gmin()` = 8.33. The door bottom (8.48) and
    the stoop top (8.48) are 0.50 m under the 8.98 grade, so the stoop is invisible.
  - **SE roll-up door** (u 9.0, world (-729.8, 96.2)): its bottom is 0.27 m under the 8.60 grade.
- **Fix:** use the local grade at each door, `wall.g(s_door, w=1.0)` (as the wing W door already does), for the sill,
  stoop and door heights.

**5. The collider is at 15,813 / 16,000 tris.**
- **Where:** `COLLIDER_COURTYARD_MARRIOTT_OAKLAND` (render-minus-relief, 1,753 parts).
- **Risk:** any fix that adds colliding geometry (defects 2-4) can push the pack over budget.
- **Fix:**
  - Keep new frames, sills, rails and stacks in `_MULLION_DETAIL` or `cm_collide = 0`.
  - If needed, set `cm_collide = 0` on `W_WingFaces`' window sills and bands, or on the slab white pair frames
    (thin relief that walkers never reach above floor 2).
  - Re-check with `hero.mjs stats` after the fixes.

**6. IoU gate: export needs the waiver, and the manifest needs `cmu: false`.**
- **Where:** `node scripts/hero.mjs verify courtyard_marriott_oakland` exits 2 (`iou_lidar_tolerant 0.9214`).
- **Fix:**
  - Export with the `--accept-iou` text from NOTES ("street trees within 6 m of the outline on all four sides …
    no building cells missed").
  - Note in that text that `rasterG.png` shows the 120 "flat" cells as crowns.
  - Make sure `data/heroes/courtyard_marriott_oakland.json` has `"cmu": false`, and that its viewpoints include the
    Lytton drive-through view (`sv_lytton_nw`).

### LOW

**7. The penthouse vent stacks stand where lidar sees a flat roof.**
- **Where:** `R_RoofDetails`: 4 stacks of 0.7 m at u -15.8..-10.3, v -25.8..-25.1, top 45.20, world about (-767.9, 104.5).
- **Evidence:**
  - Lidar is 44.13-44.21 at those cells.
  - The DSM max is 44.98 at u -8.6, v -22.2, the NE half of the penthouse.
  - The Google 3D SW oblique shows the white stacks lower, standing against the penthouse's SW side, with plant on
    the roof's NE half.
- **Fix:** move the stacks to match (or drop them), and add a low unit around u -9..-8, v -23..-21 at about 45.0.

**8. End-deck membrane colour.**
- **Where:** the top faces of `T_Slab` / `T_SlabNW` (end decks at 38.45) use `MAT_RoofMembraneDark`.
- **Evidence:** Google 3D from both sides shows the end decks as light grey / white membrane. The podium decks are dark,
  as modelled.
- **Fix:** put a light membrane material (shared name, e.g. `MAT_RoofMembraneLight` if the kit has one, else
  `MAT_WhitePanel`) on the two end decks' top faces.

**9. Small rooftop misses.**
- **SW podium deck:** a rooftop unit is missing at u -22..-20, v -36..-31. Lidar has 18.4-18.6 against the model's
  17.30, world (-767.9, 92.9).
- **`W_PlantRoom`:** extend u 0.5 to 1.3. Lidar has 32.1-32.4 at u 0.6..1.3, v 29..29.7.
- **Fix:** add these boxes in `massing.py` as `P_UnitSW3`, and grow `W_PlantRoom`.

**10. The two clearance signs on one beam.**
- **Where:** `SIGN_1` "11' Clearance" (v 8.65..9.75) and `SIGN_2` "13' Clearance" (v 5.65..6.75), both on the Lytton
  fascia at u -17.0.
- **Problem:** the soffit is one level (14.55, i.e. 3.30 m over the 11.25 drive), so one beam can't carry both clearances.
  NOTES already doubts the "13'".
- **Fix:** give both panels "11' Clearance", or make `SIGN_2` a `(…)` note.

**11. Coplanar glass and frames on the wing's N face.**
- **Where:** `W_WingFaces` `MAT_GlassDark` and `W_WingWindowFrames` faces at normal (-0.69, 0.73, 0), e.g. (-788.75, 183.24,
  16.0). It shows as 24 sample hits in `probe4.txt`.
- **Fix:** offset the frame front faces 0.01-0.02 m out from the glass plane in `wing_face()`.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/massing.py` and `src/facades.py` (pre-fix copies: `src/*_preexport.py.bak`); the .blend
was rebuilt by running massing.py and then facades.py.

| Defect | Severity | Outcome |
|---|---|---|
| Ridge cap floats over the SE plant well | medium | Fixed: the cap is split into v G_V0..-49.0 and -42.0..G_V1. The two worst verify cells (42.40 vs 40.6) are gone. |
| NE face window columns mirrored from the SW face | medium | Fixed: re-laid from the Google 3D NE obliques, SE to NW: a pair on bay S (v -53.7); five pairs at v -46.0 / -38.5 / -31.0 / -23.5 / -16.0 (7.5 m pitch, floors 3-9); a single (v -9.0) and a pair (v -3.1) on bay N. The four singles and the NW pavilion pair are gone, and the pavilion keeps only its circle window. |
| SW patio floats above the falling Lytton grade | medium | Fixed: the patio is now a solid concrete plinth from the lowest grade along its outer edge minus 0.3 (9.22) up to 11.30. The patio top rail (both runs and the SE end rail) moved into P_SWPodium, so it collides (edge up to 1.8 m above grade). |
| NE podium doors set from the wall's minimum grade | medium | Fixed: every door uses the local grade `wall.g(s_door, w=1.0)`. NNW glazed door at 11.69 (the sidewalk, was 11.42); NSE steel door sill 9.13 on its stoop (grade 8.98, was buried at 8.48); roll-up at 8.62. The NNW windows and canopy, the SE alley doors (8.41 / 8.43) and the SW podium's SE service door also use local grade now. |
| Collider near budget | medium | Fixed: the NE re-layout removed columns, so the collider is 14,053 of 16,000 (the patio rail adds about 36). |
| IoU gate (0.9214) | medium | Waived: verify ran with `--accept-iou` (street trees on all four sides; every lidar-only cell is a crown). The manifest has `cmu: false` and the `lytton-drive-through` viewpoint (the sv_lytton_nw view). |
| Vent stacks on the penthouse roof | low | Fixed: the four 45.20 stacks are gone (lidar sees 44.13-44.21 there). A low unit at u -9.1..-8.2, v -22.9..-21.5, top 44.95, matches the DSM max of 44.98. |
| End decks dark | low | Fixed: the T_Slab and T_SlabNW tops use MAT_WhitePanel, so no new material was added. |
| SW podium unit and W_PlantRoom | low | Fixed: P_UnitSW3 is added (u -22..-20, v -36..-31, top 18.50), and W_PlantRoom now runs to u 1.3. |
| SIGN_2 "13' Clearance" | low | Fixed: both beam panels read "11' Clearance". |
| Wing N glass coplanar with frames | low | No change needed: in world space the glass sits at w 0.03 and the frame fronts at w 0.08, 0.05 m apart. probe4's plane test rounds d = n·p to 4 mm, but at about 800 m from the origin its float32 normals carry about 0.05 m of error in d, so the 24 hits are false positives. |

Verify after the fixes (`hero.mjs verify --accept-iou`):
- iou_lidar_tolerant 0.9214 (waived), roof median 0.03 m, p95 0.284 m, model-only cells 0, model max z 44.95 (DSM max 44.98).

Stats:
- 20,017 triangles. Shadow proxy 564 and collider 14,053, neither collapsed.

Pack (`--glass-id`):
- 648.9 kB, 8 meshes / 9 primitives, 19,969 triangles, pack ok.
