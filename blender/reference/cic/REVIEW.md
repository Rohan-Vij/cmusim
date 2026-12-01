# Collaborative Innovation Center (CIC): independent fidelity review

Reviewer pass 3, 2026-12-01. I reviewed the model only. Nothing in `blender/cic.blend` was changed or saved
(every check ran headless with temporary cameras, and render scripts never save).
Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- `verify_against_lidar.py` on `CIC`, plus my own DSM edge traces, a raw-point scan west of the west wall and
  around the lidar-only clusters, a buried-opening ray test against `REF_terrain`, a coplanar-face scan and a
  backface-culled render from 4 headings.
- Blender WORKBENCH renders with `--hide-ref`-equivalent settings: top-down, 8 obliques (heading 0–315 every 45°,
  about 110 m range, tilt 60) and close-ups of the east ledge, the SE diagonal and the roof.
- Google Maps 3D obliques (Dec 2026) from the W (h 90), S/SE (h 0), N (h 180) and E (h 270).
  The machine was heavily loaded and Street View panoramas would not load in time (the east-plaza pano
  returned no imagery), so ground-level checks rely on the builder's four documented panos plus the 3D mesh.
- CyLab "CIC Garage Parking" guide (cylab.cmu.edu/_files/documents/cic-parking.pdf): garage entry is off
  S Neville St "just before the train tracks", a gated entrance under a slat screen, clearance bar 6'-8".

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.06 m and p95 0.24 m, zero model-only cells, max Z 29.20 vs DSM 29.14. The south and east edges trace the DSM to within one cell along their whole length. However, **iou_lidar_tolerant is 0.954, which misses the 0.97 target** (see Lidar). |
| Massing | 4 | The lower body, the 16.67 ledges, the set-back glass top floor, the eave, the NW raised frame, the full-height SE end and the penthouse all match the four Google obliques. Missing: the garage vehicle entrance at the NW, and the north ramp structure. |
| North / Forbes facade | 4 | Matches the Google h 180 oblique: 3 paired-window bays on the east part, the glazed stair strip at the x −90.2 step, the NW block with a single + pair column running flush to the roof, and the top-floor glass under the white eave. Missing: the projecting pilasters between bays. Garage vents are buried under the slope at the east end. |
| East / Hamburg facade | 3 | The 11-column paired windows, ground arcade, set-back top floor and ledge all match. But the "trellis" sits at head height (1.4 m clear) and the SE notch is terra cotta where Google shows a dark glazed full-height slot. |
| South + SE diagonal | 3 | South wall: ribbon floors with white ledges over the garage band match (lidar shows the wall is straight). SE diagonal: the model has 5 even paired windows × 4 rows, while the real face has 3 pilaster-framed bays of paired windows with a sunshade hood over each window. |
| West / railroad facade | 3 | The zoning is right: terra-cotta NW tower, 4 glazed floors + top floor over a 5-level slat-screen garage. But the real upper floors carry slender multi-storey white fins and a mid-face glass bay; the model has flat piers every 7.5 m. The NW tower's west face differs (see defect 9). |
| Roofs | 3 | Heights are excellent: membrane 20.86, parapet 21.17, penthouse 27.15. But the mechanical area is a stepped pile of about 60 solid tan boxes, while Google shows one tall rectangular louvred screen fence enclosing the units, and a row of 4 large exhaust fans on the penthouse (the model has 2). |
| Ground contact | 3 | Entrance sills sit at grade: E doors 3.63 vs DEM 3.59, NE doors 2.81 vs 2.81. But 9 vent arrays run partly or fully under grade, by up to 7.9 m, and the east trellis is at head height. |
| Model quality (web) | 3 | 18,182 tris, 15 clearly named materials, no flipped faces (the backface-culled renders show no holes) and a manifold massing. However, no mesh has UVs (0/229), there are 352 object × material primitives, the M_Eave / M_Parapet / M_TopFloor faces are coplanar, window surrounds are coplanar with the skin, roof louvres are duplicated, there are two internal 2,850 m² caps inside `M_Base`, and a dark seam runs across the east ledge. |

## Lidar metrics

`verify_against_lidar.py` (whole `CIC`, run headless by `src/verify.py`):

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | **0.9542** | ≥ 0.97 ✘ |
| roof_residual_median_abs | 0.06 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.24 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| roof_bias_median | −0.04 m | |
| iou_lidar / iou_osm | 0.886 / 0.969 | |
| cells_lidar_only_beyond_1m | 159 | |
| model_max_z / dsm_max_in_footprint | 29.20 / 29.14 | |

My reading of the numbers:
- **The IoU miss is mostly not building.** I agree with the builder's diagnosis for the south and SE clusters (trees, cars, service-road clutter, std 1–4 m).
- **Two clusters are real built structures the model lacks:**
  - **NW, in front of the NW block's north face.** About x −104 … −96, y −77 … −74. DSM −11.1 / −10.5 over a DEM of −13.9, and 86 raw returns at z −11.8 … −8.7, which is 2–5 m above street grade. This sits right where the CyLab guide puts the gated garage entrance (off S Neville, below the Forbes bridge, by the tracks). It is probably the entrance canopy, gate booth or clearance frame (defect 2).
  - **North ramp.** x −90 … −79, y −74 … −71. A flat surface rising from z −5 at x −88 to about +0.5 at x −79, up to 4 m above the DEM (58 returns, z −5.3 … −4.7 at x −88). It is a built walk / drive on structure along the north face, not ground. This is site work and can go to the landscape pass, but it explains some of the "north blobs".
- **The west face is clean.** The only returns 0.6–0.9 m outside the fitted west line are wall hits (z −12 … +19 in vertical stacks at y −140 and −80). Nothing projects. So the "two-storey projecting glass bay" the builder saw does not extend beyond the wall line; it is flush or recessed.
- **Worst roof cells are about 1 m low over rooftop screens.**
  - (−91,−120), (−92,−120), (−87,−95), (−86,−92): model 20.86 vs DSM 21.6–21.8.
  - (−92…−93, −98…−100) and (−84…−85, −128…−129): model 24.03 vs DSM 24.8.
  - These are the screen-fence runs and units between the extracted boxes (defect 4).

## Prioritized defects

### HIGH

**1. East "trellis canopy" is at head height and blocks the main east entrance.**
- **Where:** `F_E_Canopy` (CIC_FACADE_E). Beams at y −125.5 / −118.5 / −113, x about −67.2 … −63.8, z 5.00 → 5.40. The door at (−66.6, −119) runs z 3.63 → 6.08. Local grade (REF_terrain) is 3.59.
- **What is wrong:**
  - The clearance under the beams is only **1.41 m**. In the builder's own plaza camera (eye 5.2 = 1.6 m above grade, h 255) the beam is exactly at eye level.
  - The beam also cuts through the door leaf, which is 2.45 m tall.
  - The lidar returns it was fitted to (z 5.2–5.4) are only 1.6–1.8 m above grade. That is the height of handrails, bike racks, planters or pedestrians, not of a canopy.
- **Fix:** remove the trellis (preferred, since no imagery shows one), or confirm it in Street View and raise it to ≥ 2.7 m clear (z ≥ 6.4). Either way, keep the doors clear.

**2. Garage vehicle entrance not modelled.**
- **Where:** most likely the north face of the NW block, wall B13 (x −102.5 … −90.2, grade −10.5 … −13.9), currently `F_B13_skin` with the vent arrays `F_B13_vent_*`. The other candidate is the first 12 m of the west wall.
- **Evidence:**
  - The CyLab parking guide: "turn slight LEFT (just before the train tracks) into CIC parking garage". Its photos show the approach under the Forbes bridge, then a gate arm, a "CLEARANCE 6'-8"" bar, and a horizontal slat screen above the opening.
  - The unexplained lidar structure at (−104 … −96, −77 … −74), 2–5 m above grade, sits exactly there.
- **Fix:**
  - Open a vehicle portal about 7 m wide × 2.6 m tall at street grade (about −13.5) in the B13 base.
  - Put the slat screen above it and a dark interior plane behind it.
  - Add a gate arm, a clearance bar and a small canopy/booth fitted to the lidar cluster.
  - Confirm the exact side with the S Neville St Street View under the Forbes bridge before building.

### MEDIUM

**3. Vent arrays buried under the sloping grade.**
- **Cause:** `place_vents` places whole rows using the wall's minimum grade (`gmin`), so on sloped walls most of a row ends up underground. Faces whose top is below REF_terrain, sampled 1.5 m outside the wall:

| Object | Location | Buried |
|---|---|---|
| `F_B11_vent_-5.7` | N face east part, x −80 … −73 | 24/30 louvre faces; up to **7.85 m** below grade at (−73.2, −74.6) |
| `F_B11_vent_-2.1` | same wall | 16/30 faces; 4.25 m |
| `F_B11_vent_1.5` | same wall | 4/30 faces; 0.65 m |
| `F_B13_vent_-12.9` | NW block north face | 15/18 faces; 3.1 m at (−92.8, −76.6) |
| `F_B02_vent_1.5` | SE diagonal | 14/30 faces; 2.4 m at (−69.2, −137.5) |

- **Visible effect:** vents sliced by the slope in the NE (`svNE`), north-ramp and SE close-up renders, plus wasted tris.
- Note that wall B11 has grade −1.3 … +2.8, so garage vents at −5.7 and −2.1 cannot be seen from outside at all. The real north face there shows no garage openings above the planted bank.
- **Fix:** sample the grade per vent column (`grade(*wall.xy(u + WIN_W/2, 1.5))`) and skip any vent whose top is less than 0.3 m above it. Emit vents per column (or clip the Array count) rather than one row across the wall.

**4. Rooftop mechanical area reads as a pile of boxes, not a screen enclosure. Fan count is wrong.**
- **Where:** the 60 `M_RoofMech_*` boxes plus the `R_Louvre_*` blades, x −100 … −76, y −140 … −95.
- **What the real roof has:** the Google obliques from h 90 and h 270 show one continuous, tall, tan louvred screen fence enclosing a large rectangle, with AHUs inside and **4 large exhaust fans in a north–south row** on the penthouse.
- **What the model has:** 2 fans (`R_ExhaustFans` at (−82.0,−111.8) and (−81.7,−118.7)). The DSM shows 0.8–1.0 m misses at screen runs between the boxes (worst cells above).
- **Fix:**
  - Replace the box pile with screen walls about 0.15 m thick, top about 24.0–24.8, following the outer boundary of the extracted rectangles (one simplified rectangle or L per cluster). Put the louvre blades on those walls, keep 4–6 of the largest boxes inside as AHUs, and make the floor inside the roof membrane.
  - Place 4 fans (r about 1.0, top 29.2) evenly along x ≈ −82, y −121 … −110.

**5. SE diagonal facade rhythm is wrong.**
- **Where:** `F_B02_skin` / `F_B02_tc_win_*`, the wall from (−74.0, −153.9) to (−68.4, −135.0).
- **What is wrong:** the model has 5 evenly spaced 2.4 m paired windows (3.6 m pitch) on F1–F4. The Google oblique from the south shows the 20 m face as **3 bays framed by projecting full-height pilasters**, each with a paired window per floor and a **horizontal sunshade hood blade** over every window, about 5 rows above the base, with the top-floor glass band and eave above.
- **Fix:** use `wins=[(u, 2.4) …]` with 3 columns centred in the bays, add pilasters (0.25 proud, about 1.0 wide) at the bay lines, and add a 0.6 m deep white sunshade blade over each window.

**6. Z-fighting coplanar faces.**
- **Eave, parapet and top floor:**
  - Where the eave line equals the top-floor line (north, south, SE and the NW legs), `M_Eave`, `M_Parapet` and `M_TopFloor` share outer faces. Examples: (−95.3, −148.0, 19.6) on the south and (−95.5, −76.6, 18.8) on the north.
  - This shows as the hatched/striped band along the eave in every oblique render.
  - **Fix:** push `M_Eave` out 0.03 m on those edges, or trim the parapet and top floor 0.02 m inside.
- **Window surrounds:**
  - `F_B06_tc_win_*` and the other `*_tc_win_*` surrounds are coplanar with their `F_*_skin`, e.g. (−67.6, −89.9, 9.4 / 12.5 / 15.6).
  - In close-ups this gives the dashed flicker around every window frame.
  - **Fix:** offset the surround 0.01–0.02 m proud of the skin.
- **Roof:**
  - Duplicated louvre blades on stacked roof boxes: `R_Louvre_03_*` vs `R_Louvre_37_*`, `_06_` vs `_38_`, `_01_` vs `_36_`.
  - `M_Penthouse_61` vs `M_RoofMech_36` share a face at (−87.6, −115.4, 23.4).
  - **Fix:** skip blades on faces that coincide with another box, or merge boxes before blading (this goes away with defect 4).

**7. West upper facade lacks its fins.**
- **Where:** `F_B14_ribbon` / `F_B14_mullions`, y −136 … −89.
- **What is wrong:** the Google oblique from h 90 shows slender white vertical fins in pairs standing in front of the glass and running through F1–F4 at roughly 3–4 m spacing, plus a darker 2-storey glazed bay mid-face. The model has flat terra-cotta piers every ~7.5 m and 1.25 m mullions, so it reads as a generic curtain grid.
- **Fix:** add about 0.15 × 0.5 m white fins (shared mesh + Array) on the ledge line from F1 to 16.4, and a darker glazing panel for the mid-face bay. Keep everything within w ≤ 0, since lidar shows nothing projecting.

### LOW

**8. SE notch should be glazed.**
- **Where:** walls B03–B05 (x −70.9 … −65.7, y −135 … −129.9) are terra cotta, with punched windows on B04.
- **Evidence:** the Google oblique from h 270 shows a dark recessed glass slot running the full height between the SE terra-cotta block and the east body. It is probably the glazed stair/lobby.
- **Fix:** use `MAT_Glass` curtain wall with mullions on B04, and keep B03 and B05 as terra-cotta returns.

**9. NW tower, west face.**
- **Where:** `tc_wall(14, 0, 12.4)`.
- **What is wrong:** the model has 3 columns of punched windows plus terra-cotta vents down to grade. In Google h 90 the narrow tower shows a single stacked column of wide windows, and the garage slat screen appears to continue under it.
- **Fix:** re-check against the S Neville Street View, then probably use 1 window column and the slat screen below about 3.5.

**10. Dark diagonal seam across the east 16.67 ledge.**
- **Where:** roughly x −75 … −71, y −112 … −92. It is visible in the `obl225`, `obl270`, `closeE_top` and `closeRoof` renders.
- **Cause:** `M_Base`'s top cap is a single concave 15-gon at 16.67, and the eave east line U_E is not parallel to P_E. The seam is likely a long sliver triangle from the n-gon triangulation or the `M_Eave` underside. It shows in Workbench even with shadows off.
- **Fix:** split the ledge cap into quads (or triangulate with beauty) and check it in EEVEE.

**11. North face pilasters missing.**
- **Where:** B11, the east part of the north face.
- **Evidence:** Google h 180 shows projecting vertical pilasters between the 3 window bays and at the corners.
- **Fix:** add 0.2 m proud boxes from F1 to 16.4.

**12. Hidden internal geometry.**
- **Where:** `M_Base`.
- **What:** `M_Base` is 3 stacked prisms whose internal caps at 3.5 and 7.4 (about 2,850 m² each) are fully hidden and coincide with the bottoms of the prisms above.
- **Cost:** small in tris, but it causes overdraw and internal coplanar faces.
- **Fix:** delete the internal caps, or build one prism with per-band side insets.

**13. No UVs and unmerged draw calls.**
- **What:** 0 of 229 meshes have a UV layer, and there are 352 object × material primitives.
- **Fix:** do the same as Tepper's fix pass: box-projected UVs (1 unit = 1 m), and a join-by-material at export with gltf-transform (`--palette false --instance false --prune-attributes false`).

**14. Signage absent.**
- **What:** there is no "Robert Mehrabian Collaborative Innovation Center" sign at the NE Forbes entrance and no CyLab tenant sign.
- **Fix:** add `SIGN_<n>` panels from a close photo.

## What checked out
- The plan outline follows the lidar on all sides. The south wall is straight and the SE end is full height, both confirmed by the DSM edge trace. No raw returns project beyond the west wall.
- Heights are right everywhere the DSM sees: the 16.67 ledges, the 20.86 roof, the 21.17 parapet, the 22.95 NW frame and the 27.15 penthouse.
- The north elevation's window columns, stair strip, NW block, set-back top floor and white eave match Google h 180.
- The east 11-bay paired windows, arcade and ledge match Google h 270.
- The south ribbon floors with white ledges over the garage band match.
- The east and NE entrance sills are at grade, and the NE canopy columns land on grade (2.81).
- No flipped normals: the backface-culled renders from 4 headings show no holes. `M_Base`, `M_TopFloor`, `M_Eave` and `M_Parapet` are manifold.
- There are 15 materials, all with clear names, and every glass material contains "Glass".
- At 18,182 tris the model is well within budget.

Review renders (temporary, not part of the repo) are in the session scratchpad: `obl000…obl315`, `top`, `top2`, `svN/E/W/S/NE/NWramp`, `closeE_top`, `closeSE`, `closeRoof`, `cull045…cull315`.

## Fixes after review

Pass 4, 2026-12-01. All fixes are scripted and re-runnable. Rebuild from scratch in this order:

```
blender -b blender/cic.blend --python blender/reference/cic/src/massing.py    # massing (penthouse only on the roof)
blender -b blender/cic.blend --python blender/reference/cic/src/facades.py    # M_Base, facades, roof kit
blender -b blender/cic.blend --python blender/reference/cic/src/uvs.py        # box UVs (1 unit = 1 m)
blender -b blender/cic.blend --python blender/reference/cic/src/verify.py     # lidar check
```

| # | Defect | Fix (script) |
|---|---|---|
| 1 HIGH | East trellis at head height | **Removed** (`facades.py canopy_east`, now `F_E_Doors`). Its lidar returns were 1.6–1.8 m above the plaza and no imagery shows a canopy. The doors stay at grade 3.63 in the arcade storefront. |
| 2 HIGH | Garage vehicle entrance missing | Built on the NW block's north face (B13, `garage_portal`), fitted to the lidar cluster. The lidar shows a sunken drive at z −12.1 between two low walls (x −102 top −11.0, x −97 top −8.8) running north from the wall, under a frame at DSM −8.1…−9.2. The model has a 4.6 m × 2.6 m portal (x −97.2…−101.8) with a dark interior, a concrete canopy 2 m deep (−9.3…−8.6) with a steel fascia, posts, a yellow clearance bar at 6'-8" on chains, a gate operator and arm, the slat screen above the opening (to −4.4), a drive slab, and the two drive retaining walls. The north "ramp" at x −88…−79 is **not** building: the DSM shows a 5 m retaining-wall step at x −89 with a sloped terrace east of it, and the DEM smooths over it. That belongs to the landscape pass. |
| 3 MED | Vents buried by the slope | `place_vents` now samples grade per vent column (max of 3 points along the vent × 0.5 / 1.5 m out) and keeps a vent only if its sill is ≥ 0.3 m above it. Vents are written into the wall mesh (no Array rows). 30 vents remain and none are below grade. |
| 4 MED | Roof = pile of 60 boxes, 2 fans | `M_RoofMech_*` and `R_Louvre_*` are gone. `R_ScreenFence`: the union of the extracted roof rectangles is rasterised at 0.5 m in the 2.57° grid, closed, and hole-filled, then one 0.15 m tan screen wall (top 23.9) runs on its outer outline with horizontal louvre blades outside (2 enclosures, 193 m of fence). `R_AHUs`: the 24.0–26.0 layer units and the low solid kit (34 boxes, grey `MAT_AHU`) stand inside, open-topped between them. `R_ExhaustFans`: **4** fans (r 0.85, top 29.2) at x −82.3, y −111.3 / −113.4 / −117.6 / −119.7. These are the two DSM hot-spot pairs on the penthouse. |
| 5 MED | SE diagonal rhythm | B02 now has 3 bays with a 3.0 m paired window each (`SE_WINS`), 1.0 m pilasters 0.25 proud at the 4 bay lines (`SE_PIL`), and a 0.6 m white hood blade over every window. Vents sit under the windows only where above grade. |
| 6 MED | Coplanar faces | `M_Eave` is offset 0.03 m out. The `M_Parapet` ring is 0.02 m inside the top-floor line and starts at the roof (19.32…20.86 was hidden). The NW frame legs are 0.05 m proud. Window surrounds are 15 mm proud of the skin. The roof box/louvre duplicates and the penthouse-vs-RoofMech face no longer exist. |
| 7 MED | West fins / mid bay | `ribbon_wall(fins=True)` places pairs of white fins (0.15 × 0.5, 0.6 m apart) at the quarter points of every pier bay (~3.8 m spacing) from F1 to 16.37, all inside the wall line (shared `FM_FinPair` mesh + Array). The middle pier bay of B14 is dark full-height glazing from F2 to F4 (`dark=`). The builder's terra-cotta piers are kept. |
| 8 LOW | SE notch should be glass | B04 is now a dark curtain wall (`notch_curtain`): mullions at 1.25 m, spandrel bands at F2–F4, white head band and coping. B03 and B05 stay terra-cotta returns. |
| 9 LOW | NW tower west face | **Not changed.** The builder's S Neville Street View comparison matched the 3-column terra-cotta north end. The reviewer's Google-mesh reading (1 wide column) is lower-resolution evidence. Recheck when a pano loads. |
| 10 LOW | Dark seam on the east ledge | The `M_Base` roof cap is beauty-triangulated. Not visible in the fix-pass renders. |
| 11 LOW | North pilasters | 4 pilasters (0.8 wide, 0.2 proud) on B11 at the corner and between the 3 window bays plus the stair strip (`n_pilasters`). |
| 12 LOW | Hidden caps in `M_Base` | `M_Base` is one shell. Between bands only the visible ledge/soffit strips are built (`rebuild_base`), and `M_TopFloor` has no bottom face. CIC_MASSING dropped from 1,108 to 339 tris (the roof boxes moved to `CIC_ROOF`). |
| 13 LOW | No UVs | `src/uvs.py` gives box-projected UVs (1 unit = 1 m) on all 50 meshes (shared modules once). Draw calls are joined by material at export (gltf-transform). |
| 14 LOW | Signage | **Not added.** No close photo with legible lettering was available, and no wording was invented. |

**Lidar after fixes** (`src/verify.py`, whole `CIC`):

| Metric | Before | After | Target |
|---|---|---|---|
| iou_lidar_tolerant | 0.9542 | **0.9586** | ≥ 0.97 ✘ |
| roof_residual_median_abs | 0.06 | 0.06 | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.24 | 0.24 | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 159 | 144 | |
| model_max_z / DSM max | 29.20 / 29.14 | 29.20 / 29.14 | |

The garage entrance recovered 15 lidar-only cells net, even after the east trellis cells were given up. The remaining 144 are the
trees, parked cars and service-road clutter on the S / SE (raw-z std 1–4 m), the north terrace step (terrain), and DSM smear.
Reaching 0.97 would mean modelling vegetation and ground as building, so the target is knowingly left unmet.

Fix-pass renders (WORKBENCH, session scratchpad, render lock held): `nw_garage`, `se_diag`, `east_door`, `west_fins`,
`roof`, `north`. The model is 18,203 tris with 17 materials (`MAT_SafetyYellow` and `MAT_AHU` added).

**Export:** `export_glb.py` (MODEL_COLLECTION `CIC`, 99 objects) then `gltf-transform optimize … --compress meshopt
--simplify false --texture-compress false --palette false --instance false --prune-attributes false`.
`public/models/cic.glb` is **411 KB** with 12 meshes / **17 draw calls** (mesh × primitive), **18,203 triangles** and
17 materials. TEXCOORD_0 is kept as float because it is outside [0, 1]. The `.raw.glb` was deleted.
`hideProcedural`: none. No other OSM building or part overlaps the CIC footprint; the model replaces only way/27591069 itself.
