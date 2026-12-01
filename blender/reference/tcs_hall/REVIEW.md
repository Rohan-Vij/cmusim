# TCS Hall: independent fidelity review

Reviewer pass (pass 3), 2026-12-01. I reviewed the model only and changed nothing: the .blend was never saved, and the
cameras and checks ran in throw-away headless sessions. Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- `verify_against_lidar.py` (whole `TCS_HALL`). I classified every lidar-only cell myself from the raw `REF_lidar` points.
- A ground-contact probe: `REF_terrain` raycasts plus the DEM/DSM, sampled 1.5 m outside every door, the garage and the canopy column.
- WORKBENCH renders: 8 obliques (heading 0–315, every 45°, 30° elevation, 150 m) and a top-down; two backface-culled
  obliques (45°, 225°); 5 street cameras at the pano positions.
- Google Maps 3D obliques: headings 0, 90, 180 and 270 (tilt 60). Viewed only, not saved.
- Street View, all Nov 2024:
  - 4650 Forbes on the bridge, h 318 and h 330
  - 4648 Forbes, h 0
  - 4621 Forbes, h 40
  - 4634 Filmore St, h 180

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median residual 0.04 m and p95 0.33 m. Model max 24.40 vs DSM 24.43, and 0 model-only cells. Every face sits on the lidar lines. The two porch doors are sunk about 0.3 m below the plaza (defect 2). |
| Massing | 4 | The canopy, set-back L5, W/E module strips, low north block, chiller well and roof frame all match the four Google 3D obliques. Missing: the NW stair / retaining wall to Filmore (in pano and lidar), the canopy's upturned SW edge and a few rooftop items under 1.4 m. |
| South / Forbes facade | 4 | The 4648 Forbes pano gives the same element order: glass box over a recessed storefront on round columns, dark soffit, grey stone pier, L5 glass under the white canopy, and the SW entrance canopy. The SE corner build-up is doubtful (defect 1) and the sign is a blank plate (defect 7). |
| East / Junction Hollow facade | 4 | White panels with narrow dark-framed windows staggered by floor, a glazed base behind piers, and the set-back L5. All of these are confirmed by the 4650 Forbes panos. Google 3D renders this face tan, but that is a texture colour cast: the panos are unambiguous. The south glass bay position is ±3 m (builder's own note), and the SE corner is the same issue as defect 1. |
| West / plaza facade | 4 | 4621 Forbes confirms the light module strip with deep slot windows over dark L1 glass, the two-storey porch, the flat canopy on one column and the dark top-storey box. Google 3D again tints the strip buff, which is a colour cast. |
| North / Filmore facade | 3 | The 4634 Filmore pano confirms the element layout: centre garage with bollards, louvre on the W, ribbon window, 4-bay window on the E, metal panel NW, buff box with windows above, and the light corrugated screen. But the low block and piers are a warm red-brown brick, and the model makes them neutral charcoal grey (defect 3). The NW stair / wall is missing (defect 4). |
| Roofs | 4 | Canopy, frame, chiller well with 12 fan decks, AHU and screen all match the top-down and the obliques. Small misses are listed under defect 6. |
| Model quality (web) | 3 | 9,594 tris (very lean), 19 clearly named materials, all glass named `*Glass*`. The backface-culled obliques show no holes and nothing floats. But none of the 87 meshes has a UV layer, and there are 234 object×material primitives (defect 5). |

## Lidar metrics

`verify_against_lidar.py` (whole `TCS_HALL`), reproduced exactly as the builder reported it:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | **0.04 m** | ≤ 0.15 ✔ |
| roof_residual_p95_abs | **0.33 m** | ≤ 1.0 ✔ |
| roof_bias_median | −0.04 m | |
| cells_model_only_beyond_1m | **0** | 0 ✔ |
| iou_lidar_tolerant | **0.872** | ≥ 0.97 ✘ (not a building miss, see below) |
| iou_lidar / iou_osm | 0.808 / 0.914 | |
| cells_lidar_only_beyond_1m | 339 | |
| model_max_z / dsm_max | 24.40 / 24.43 | |

**My check of the 339 lidar-only cells.** I classified each cell from the points inside it:

| Class | Cells | What it is |
|---|---|---|
| Point z standard deviation > 0.3 m | 254 | Vegetation: the Junction Hollow tree belt along the whole east face and the SE notch, plus trees W and NW |
| Highest point < 4 m above DEM | 41 | Lot edge, fences, low walls |
| DSM-only, no points | 19 | Edge smear |
| Flat and > 4 m above DEM | 25 | See the breakdown below |

The 25 flat-and-high cells break down as:
- 20 are the **Forbes bridge deck and footway** at y −44 … −49, z 2.1–3.3, with vehicles to 6.9. The DEM below it is the hollow floor (−3 … −9.7).
- 4 are at the east face: (−127,−20) z 13.1, (−126,−35) z 10.8, (−124,−11) z 10.7, (−127,−12) z 3.5. Each has 2–22 points with a standard deviation of 0.03–0.28. They are 1.5–4 m beyond the face and away from any bay, so they are sparse tree-crown returns.
- 1 is (−142,34) z 0.4: the Filmore retaining wall / stair (defect 4).

So I agree with the builder: **no building surface is missing**, and 0.97 is unreachable without modelling trees and the bridge.
I accept the IoU shortfall.

**Worst roof cells.** All are under 1.4 m:

| Cell | Model z | DSM z | Note |
|---|---|---|---|
| (−144…−145, 15) | 22.10 | 23.45 | Frame / screen strip missing on the north mech roof |
| (−153…−154, 9) | 22.35 | 23.12 | Item on the west top strip by the NW light well |
| (−136…−137, 8) | 22.70 | 23.30 | `M_Roof_EastMech` too low |
| (−147, −17) | 24.40 | 23.46 | `M_RoofMech_AHU_S` footprint slightly too far south |
| (−158, 17…18) | 6.45 | 7.0 | Low-block roof edge / coping is wider than modelled |

## Prioritized defects

### MEDIUM

**1. SE corner build-up not supported by the panos.**
- **Where:**
  - `F_SE_Notch_E_wall`, x −132.1…−132.4, y −43.85…−36.6
  - the `F_S_Forbes_wall` glass stack at u 12.3–14.64, x −134.5…−132.1
  - `F_SE_Notch_S_wall`
- **What the model has:** a full-height glass stack on the east-facing notch face, with **0.8 m projecting concrete balcony slabs and rails at L2, L3 and L4**, plus a 2.3 m glass stack east of the grey pier.
- **What the panos show:** both 4650 Forbes panos (Nov 2024; h 318, and h 330 at pitch 20) show the grey stone pier ("Carnegie Mellon University / TCS HALL" at its foot) followed directly by **white panels with tall glazed openings**. After that comes a glass bay between thin white fins, recessed and not projecting. **No projecting balcony slabs are visible** anywhere at the SE corner.
- **The conflict:** Google 3D from the south (h 0) does show a stack of horizontal slab edges near the SE corner. Which face carries them, and whether they project, is unresolved.
- **Fix:**
  1. Re-survey with a close pano from the east end of the bridge (about (−124,−48), h 300–340, pitch 20) and a Google 3D view from h 315 at about 60 m.
  2. Most likely change: make the notch E face white panels with two columns of tall windows. Drop the 0.8 m slabs, or keep the slabs on a recessed glass bay with no projection beyond the face. Check whether the grey pier actually reaches the Forbes/notch corner (u 8.8 → 14.64).

**2. Porch entrance doors sunk below the plaza.**
- **Where:**
  - `F_W_Porch_S_wall`: door at u 2.6–4.4, about (−153.6,−29.3), sill **2.10**. Plaza outside (−153.6,−30.8): REF_terrain/DEM **2.35**.
  - `F_W_Porch_W_wall`: door at u 1.6–3.4, about (−157.2,−26.9), sill **2.10**. Plaza (−158.7,−26.9): **2.41**.
- The porch curtain walls also start at 2.10, so their bottom rail is buried 0.25–0.31 m.
- The other entrances are fine:

| Entrance | Sill | Grade outside |
|---|---|---|
| SW diagonal door | 2.20 | 2.12 |
| Forbes recess door | 2.20 | Footway bridge deck ≈ 2.05 |
| Garage | max-of-grade | about −2.6 |
| Low-block W service door | | 1.1 |
| Low-block E service door | | −3.75 |
| Canopy column base | 2.30 | 2.30 |

- **Fix:** in `facades.py` (PORCH loop) use `max(w.ground(...), FL["L1"] - 0.1)` for the door sill and curtain-wall bottom. In practice that means sill ≈ 2.40 on both porch faces, with the concrete base `skin` running up to it.

**3. North-side brick hue is wrong (low block and dark piers).**
- **Where:** `MAT_DarkBrick` (0.17, 0.15, 0.15) on:
  - `F_LB_North_wall`, `F_LB_West_wall`, `F_LB_East_wall`
  - the NE/NW piers on `F_N_Main_wall`, `F_NW_Notch_*`, `F_W_North_wall`
- **What it shows:** a neutral grey/charcoal.
- **Evidence:** the 4634 Filmore St pano (Nov 2024, h 180) shows a **warm red-brown / chocolate brick** on the low block and on the pier masses beside the buff box.
- **Fix:**
  - Add `MAT_BrownBrick` at about (0.20, 0.10, 0.07) linear and use it for the low block and the north/NW piers.
  - Keep `MAT_DarkBrick` only where the panos show charcoal: the SW diagonal pier and the porch faces read dark in 4621 Forbes. Re-check those in a close pano before changing them.

**4. NW stair / retaining wall to Filmore St missing.**
- **Where:** x −160…−141, y 27…35, along the low block's north side, W of the garage apron.
- **Evidence:**
  - The 4634 Filmore pano shows a tall board-formed concrete retaining wall, a stepped wall and stair with steel rails, and a planted bed rising W of the garage.
  - The lidar has about 3 m structure at x −159, y 28–33 (builder note) and the lidar-only cell (−142,34) z 0.4 over DEM −2.95.
- **Why it matters:** without it, the low-block corner meets a smeared DEM slope. This is the main pedestrian view from Filmore.
- **Fix:** model the wall (top ≈ lot grade 2.3), the stair flights and the rails as a small `F_LB_Site_*` group. Alternatively, hand it to the Filmore landscaping spec, and say in NOTES which one owns it.

**5. No UVs and many draw primitives (the same as Tepper defect 3).**
- 87/87 meshes have no UV layer. There are 234 object×material primitives across 87 objects.
- **Fix:** do what Tepper pass 4 did:
  - box-projected UVs (1 unit = 1 m) on all skins and massing
  - gltf-transform join/flatten at export (`--palette false --instance false --prune-attributes false`) so material names survive

### LOW

**6. Rooftop residuals (all under 1.4 m).**
- Add the missing frame / screen strip at x −146…−143, y 13.5…16.5 to 23.30. The DSM is 23.4–23.5 there; the model shows the 22.10 roof.
- Raise `M_Roof_EastMech` (x −139.3…−133.7, y 0.5…8.4) from 22.70 to about 23.3, at least at its N end (y 7–8.4).
- Add a box of about 0.8 m on the west top strip at about (−154,9) to 23.1.
- Trim `M_RoofMech_AHU_S` y0 from −17.0 to about −16.0. The DSM at (−147,−17) is 23.46.

**7. Sign is a blank plate.**
- `SIGN_1` (x −137.7…−135.1, y −43.86, z 6.75–7.55) is a light box with no letters.
- The panos show "Carnegie Mellon University" in small letters over a larger "TCS HALL" at the foot of the pier.
- **Fix:** use a text-mesh or decal. Optionally split it into two lines.

**8. Canopy fascia shape.**
- 4621 Forbes and 4648 Forbes show the canopy's SW and S edge as a thin edge that **sweeps up** (an upturned, knife-edge prow at the SW corner).
- The model has a flat 0.92 m white slab plus a 0.25 m lip (`M_Top_Canopy`, `F_Canopy_*_lip`). This shows in the silhouette from the plaza and from Forbes.
- **Fix:** taper the fascia to about 0.3 m at the outer edge and lift the SW corner vertex (−147.73,−41.97) by about 0.6 m with a sloped soffit. Keep the 23.22 roof plane, since the lidar agrees.

**9. Terrain gap at the Forbes SW corner (for the Integrate step).**
- The sim's footway bridge (OSM way/1275789485) starts at x −145.1.
- Between it and the building's SW corner (x −146.8), the DEM in front of the glass box drops from 1.9 to 0.8 (y −45). Directly in front of the Forbes door (x −141.8) the DEM is −1.5, so the bridge deck alone carries the sidewalk.
- The model is fine: its concrete base runs to −9.4 under the bridge. But the sim will show a dip or trench at the corner.
- **Fix (integration):** add a `data/terrain_patches.json` patch with `max 2.0` over x −148…−144.5, y −47…−43.9. Alternatively, extend the footway bridge to the corner.

**10. Hidden internal faces.**
- The massing volumes stack on coplanar 18.05 faces: `M_Top_L5`, `M_Top_West` and `M_Top_North` bottoms on the `M_Body_L1_L4` roof.
- `M_Body_L1_L4` (inset 0.30 m behind the skins) keeps full side faces.
- None of this is visible from outside, and the cost is negligible at 9.6k tris. Optional cleanup.

## What checked out
- The plan is in place on every face (lidar lines ±0.1 m), and the roof heights are exact.
- The element order and proportions on Forbes, the west plaza and Filmore match the panos (see the street cameras).
- The east and west-strip panels are white/light, as the builder said. Google 3D's tan tint on these faces is a texture colour cast; the Nov 2024 panos are unambiguous.
- Nothing floats. The canopy column base is at grade (2.30), and all skins and curtain walls run below grade.
- Backface-culled obliques at 45° and 225° show no holes, so there are no flipped outer faces.
- The canopy slab (22.30) and the L5 top (22.29) are separated by 1 cm. I found no coplanar exterior faces.
- Materials are sensibly named. `MAT_GlassRail` is the only alpha material (0.3, BLEND).
- Triangle count is 9,594, which leaves headroom for the fixes above.

## Fixes after review

Pass 4, 2026-12-01. Every fix is scripted in the two existing sources, `src/massing.py` (roof items) and
`src/facades.py` (everything else, plus UVs). `facades.py` re-execs `massing.py`, so one run rebuilds the whole model:
`blender -b blender/tcs_hall.blend --python blender/reference/tcs_hall/src/facades.py`. It runs the lidar check and saves.
I re-surveyed with one locked Chrome burst (no imagery saved):
- 4650 Forbes on the bridge (Nov 2024), h 310, pitch 15. This is the close SE view that defect 1 asked for.
- 4634 Filmore St (Nov 2024), h 225, looking at the NW corner.

| # | Defect | What was done |
|---|---|---|
| 1 | SE corner build-up | The new pano settles it. The grey stone pier runs from the glass box **to the SE corner**: the 2.3 m glass stack east of it is gone, and the pier keeps one end cap. `F_SE_Notch_E_wall` is now **white panels with tall (1.2 × 3.2 m) windows staggered by floor**, two per floor, over a dark L1 storefront, a white frame rail and a round concrete column. **The 0.8 m balcony slabs are removed.** `F_SE_Notch_S_wall` is the recessed glass bay with flush dark slab / spandrel lines between two 0.5 m white fins, with a white head band; it has no projection. The slab lines Google 3D shows near the corner belong to this south-facing bay. |
| 2 | Porch doors sunk | In the PORCH loop, sill = max(L1 − 0.1, max plaza grade 1.5 m out + 0.03): **W_Porch_S 2.38, W_Porch_W 2.44, W_Porch_S_Strip 2.46** (was 2.10). The doors, the curtain-wall bottoms and the concrete base skin all follow the sill. |
| 3 | North brick hue | New `MAT_BrownBrick` (0.20, 0.10, 0.07), confirmed again in 4634 Filmore h 225 as warm chocolate brick. It is on the low block (N/W/E walls, garage reveals, massing sides), the N_Main NE/NW piers, `NW_Notch_*` and `W_North`. The SW diagonal pier and the porch faces stay `MAT_DarkBrick`. |
| 4 | NW retaining wall / stair | 4634 Filmore h 225 shows a board-formed concrete retaining wall at the low block's NW corner. Its face is toward the garage apron, it returns west along Filmore with lower steps, it has a steel picket rail on top, and a low planter with shrubs sits at its foot. It has a sloped walk with handrails, but **no separate stair flight** visible from the street. Modelled as `F_LB_Site_Wall_E_wall` (face x −159.0, y 26.6 → 34.6, top 2.05; DSM 1.9–2.2), `F_LB_Site_Wall_N_wall` (to x −164, three steps 1.6 → 1.0), rails (posts, top and mid bars, see-through infill) and `F_LB_Site_Planter_planter` (x −158.5…−156.9, y 27.2…32.0). The planting and ground beyond the wall are left to the Filmore landscaping spec. |
| 5 | No UVs / draw calls | Box-projected UVs (1 unit = 1 m; local axes, so facades get u along the wall and v up) on all 60 mesh datablocks (87+ objects; window modules and fans share data). The export was optimized with gltf-transform (`--palette false --instance false --prune-attributes false`): 90 objects → **13 meshes / 22 primitives**. |
| 6 | Rooftop residuals | `M_RoofFrame_NStrip` (x −146.6…−143.2, the frame stepping south to y ≈ 14.5) to 23.30. `M_RoofFrame_EastMechN` (N end of the east mech box, y ≈ 7–8.4) to 23.30; the rest of `M_Roof_EastMech` stays 22.70, because the DSM is 22.7 over y 1–6. `M_RoofMech_WestBox` (−154.5…−152.5, 8.5…9.5) to 23.10. `M_RoofMech_AHU_S` y0 −17.0 → **−16.3** (the DSM edge is between −17 and −16). |
| 7 | Blank sign | `SIGN_1` "Carnegie Mellon University" (0.19 m) over `SIGN_2` "TCS HALL" (0.42 m): flat filled text meshes 12 mm proud of the pier at its foot, 284 tris. |
| 8 | Canopy fascia | `M_Top_Canopy` was rebuilt with a **0.30 m white fascia** on the outer edges and a soffit sloping up from the L5 head (22.30). The SW corner is a knife-edge prow with its top **lifted 0.15 m** to 23.37. I used 0.15 m, not 0.6 m, because the DSM there is 23.33–23.37, so the lidar does not support 0.6 m. The internal W/N ends keep the full 0.92 m. The separate `F_Canopy_*_lip` objects are removed. |
| 9 | Terrain gap at the Forbes SW corner | Not a model change; left to Integrate: add a `max 2.0` patch over x −148…−144.5, y −47…−43.9 in `data/terrain_patches.json`, or extend the footway bridge. |
| 10 | Hidden internal faces | Not changed (optional; negligible). |

**Lidar after fixes** (whole `TCS_HALL`): roof median 0.04 m ✔, p95 0.32 m ✔ (was 0.33), bias −0.02, model-only cells 0 ✔,
iou_lidar_tolerant 0.872 (338 lidar-only cells, was 339). The shortfall is the vegetation, bridge and low-object set
classified above. Model max 24.40 vs DSM 24.43.

**Export:** `public/models/tcs_hall.glb`, **236 KB** (raw 819 KB, meshopt), 13 meshes / **22 draw primitives**,
**10,152 triangles**, 22 materials (all `MAT_*`, names kept; `MAT_GlassRail` is the only BLEND material).
Check renders (WORKBENCH: SE from the bridge, Filmore NW, porch, aerial SW) match the panos. They are not kept in the repo.
