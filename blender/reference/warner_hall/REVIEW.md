# Warner Hall: independent fidelity review

Reviewer pass (PASS 3), 2026-12-01. I reviewed the model only and changed nothing: every Blender run was read-only and nothing was saved. I did not touch `src/*.py`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Grid G: u along compass 105°, v along compass 15°, with u = 0.9659·x − 0.2588·y and v = 0.2588·x + 0.9659·y.

Evidence used:
- The shared `verify_against_lidar.py` (whole `WARNER_HALL`), the builder's `src/verify.py` (tree-filtered IoU) and `hero.py warner_hall stats`.
- My own raw-point analysis of `ref.json` (157k values, i.e. 52k points). I checked:
  - strips 0–4.5 m beyond each face
  - pier extents and tops
  - the canopy
  - the height of every lidar-only cell
  - the tops of all rooftop objects
  - DEM at every door and pier base
- A coplanar-overlap, inverted-volume and degenerate-face scan over all 129 render meshes (ray test at ±4 mm).
- Renders (WORKBENCH, REF hidden except terrain, cameras built the same way as `render_view.py`). All were taken under the render lock.
  - top-down, plus 8 obliques at headings 0–315°, tilt 60, range 110 m, around (179, −92, 28)
  - the builder's three pano poses (W, E and S) at eye 18.2
  - close-ups of the NE corner, the S-end recess and the E canopy
  - four backface-culled aerials and a close roof view
- **Imagery limits.** the browser was tried inside a locked burst: Google Maps 3D at 0° and the W Street View pano at 105°. Every screenshot timed out ("script injection timed out"), so I closed the tab and released the lock. Another lane's Maps tab was active in the same window. This is the same contention the builder hit. **No pass, including this one, has seen Google 3D obliques of Warner Hall.** Facade judgments below rest on the builder's pano records, the lidar and the renders.
- Web search confirms these facts:
  - main administration building at 5000 Forbes Ave
  - student nickname "the flashcube" (CMU Admission map page)
  - named for John C. Warner, president 1950–65
  - PWWG / Landau interior renovation

  It found no original architect, date, drawings or exterior description.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.06 m, p95 0.61 m, zero model-only cells. Model max Z 55.75 vs DSM 55.21 and raw points to 55.85. Raw roof points are 40.65–40.81 against a model roof of 40.75. Penthouse raw 44.90–44.97 vs 44.95. Pier tops: raw max 40.41–40.47 on all four piers vs 40.45. Pier projection: raw u 206.5–207.3 vs model 206.15–207.15. Canopy top: raw p50/p90 20.30/20.35 vs 20.35. Slab ends: there are no roof-level points beyond 0.5 m outside any face. |
| Massing | 4 | The slab, 4 piers, recessed ground floor, penthouse, screened enclosure, cooling units and mast all agree with the lidar. Two gaps: (1) the massing has never been compared with Google 3D obliques; (2) the lidar notch in the penthouse's SW corner (u ≈ 194–196.5, v −42…−43.5, z 41.5–42.4) is filled to 44.95. |
| West facade | 4 | The builder matched bays, band panels, doors and the screen sequence one-to-one against the 2017 pano, and the W render at the same pose is consistent with that record. I could not re-open the pano. |
| East facade | 3 | Piers with central reveal, the N 2-light bay and the canopy are verified (lidar plus the 2013 pano). The ground-floor layout outside the entrance is a guess, because the canopy area was hidden by a tree. The sign wording "WARNER HALL" was never legible. |
| South facade | 4 | 6 bays, the deep L2 band, the 2.5 m recess with a screen wall, and the piers seen edge-on match the 2007 pano. That pano is old: the parking lot it was taken from is gone. |
| North facade (Forbes) | 3 | It is hidden by street trees in every pano. The 10 screen panels, the 2 m recess depth and `FN_Column_NE` are inferred: only the NW column was seen. |
| Roofs | 4 | Rooftop tops are within ±0.15 m of raw p90 on the penthouse, parapets, `M_RoofUnit_West/West2`, `M_Encl_CoolingEast`, `M_Encl_EquipCentre`, `M_Encl_UnitWest` and `M_PH_NorthLouver`. Three issues: `R_RoofHatch` has no lidar support at all, `M_Encl_UnitsSouth` is about 0.6 m low, and the penthouse SW notch is missing. |
| Ground contact | 5 | Door sills 16.62 / 16.62 / 16.67 against the DEM in front of them: 16.60–16.62 (E), 16.62–16.65 (W main), 16.66 (W south pair). Pier and column bases start at 15.46 under a 16.5–16.7 grade, so nothing floats or is buried. Curb tops are at 16.85 over a 16.6 grade. |
| Model quality (web) | 4 | 10,532 tris (budget 60k). 13 well-named materials, glass naming ok, UVs on every mesh. Proxies: shadow 352, collider 476. No inverted closed volumes, no degenerate faces, and no visible z-fighting: the coplanar hits are back-to-back contacts or same-material. But about 37 % of the triangles are hair-thin diamond-mesh strands that will alias and shimmer at distance, and there are 129 objects to merge at export. |

## Lidar metrics

`verify_against_lidar.py` (whole `WARNER_HALL`, run headless):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.06 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.61 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.06 m | |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| iou_lidar (raw) | 0.756 | |
| iou_lidar_tolerant | **0.855** | ≥ 0.97 ✘ |
| iou_osm | 0.777 | The OSM outline is about 1 m inside the lidar on W/S and short at the S end. |
| cells_lidar_only_beyond_1m | 132 | |
| model_max_z / dsm_max | 55.75 / 55.21 | |
| `src/verify.py` iou_lidar_tolerant_no_trees | 0.9986 | 221 tree cells removed, 1 left at (178, −113) |

**IoU shortfall: I independently confirm it is vegetation, not a missing building part.**
- Of the 132 lidar-only cells, 119 contain raw points. In every one of them the **highest point is below 30 m**: median 24.2, p90 27.2, max 29.9. The roof is at 40.75 and the walls are vertical, so nothing of the building lives there.
- The median 10–90 % z spread per cell is 2.4 m, which is canopy-like.
- The highest lidar-only cells are (183–186, −70…−72) at 28.6–29.9 m. That is a Forbes street-tree crown 3.5–5 m north of the N face.
- Strips 0.5–4.5 m outside the N and S faces hold only points below 25 m.
- Outside E and W, all wall-height hits end at u + 1.0 m, which is the pier projection.
- The worst DSM cells, for example (175, −82) at DSM 41.49 against model 40.75, are DSM max-filter noise. The raw points there are 40.65–40.74, with one stray at 41.52.

**Recommendation:** pass the gate with `hero.py warner_hall verify --accept-iou "tree canopy: all 132 lidar-only cells have raw max z < 30 m vs roof 40.75; tree-filtered tolerant IoU 0.9986"`. Do not change the geometry to chase the IoU.

## Prioritized defects

### HIGH

There are no geometry defects at this level. The highest risk is unverified imagery (defect 1). It is a process gap, not a known error.

**1. No Google 3D obliques in any pass. N face and E ground floor never seen clearly.**
- **What:**
  - The massing and all four elevations were checked only against lidar and four Street View panos (2007, 2013, 2017, 2017).
  - The obliques would settle the open questions:
    - whether the E ground floor outside the entrance really is screens on both sides
    - whether there are columns at both N corners
    - whether the S-end corners carry columns
    - whether the rooftop items and the light well are right
- **Fix:** in a quiet Chrome window, outside any other lane's burst, capture Google 3D at heading 0/45/…/315, tilt 60, 110 m around (179, −92).
  - URL: `landscape_context.py geo gmaps 179 -92 <h> 60 110`.
  - Compare against `top.png` / `obl*.png` made with the same camera recipe.
  - Then resolve defects 2–4.

### MEDIUM

**2. East ground-floor layout outside the entrance is a guess.**
- **Objects:** `FE_Screen_00…07` (v −59.6…−45.5, world ≈ (183.5, −108.3) → (186.5, −97.1)) and `FE_Screen_12…19` (v −39.5…−25.65, world ≈ (188.1, −91.3) → (191.2, −79.8)).
- **What:** the model has screens everywhere except 4 glass modules around the double door (`FE_Door_0a/0b`, v −43.45…−41.55). The PASS 1 notes only say "mesh screen panels north of the doors". PASS 2 NOTES §8 says the canopy area was hidden by a tree in the 2013 pano.
- **Why it matters:** the E face is the main entrance on the lawn / Walking to the Sky side, so it is the most-walked frontage in the sim.
- **Fix:** look for a leaf-off Street View or a CMU photo of the Warner east entrance. Then re-assign modules in `facades.py`: screens vs `MAT_GlassStorefront` per 1.5 m module.

**3. `SIGN_1` text and placement are assumed.**
- **Object:** `SIGN_1` on the E canopy fascia, (190.8…191.55, −96.83…−94.03, z 20.02–20.28), with `text` = "WARNER HALL".
- **What:** the wording was never legible in any pano. The runtime renders this text, so a wrong string is a visible fidelity error.
- **Fix:** confirm it from a photo. If it cannot be confirmed, keep the sign but leave a flag in the manifest notes. Removing it is safer than inventing text.

**4. N-end corner column `FN_Column_NE` and the N screen count are inferred.**
- **Objects:** `FN_Column_NE` (191.62…192.35, −78.83…−78.10, z 15.46–20.35) and `FN_Screen_00…09`.
- **What:** only `FN_Column_NW` was seen. The NE column was mirrored.
- **Fix:** check a Forbes-side view in winter / leaf-off Street View, or the 3D oblique at heading 180 (looking S from Forbes). Remove the column if the NE corner is free-spanning.

**5. Diamond-mesh screens: shimmer and triangle share (web).**
- **What:**
  - There are 49 `F*_Screen_*` objects with about 3.9k tris, roughly 37 % of the model.
  - They are real strands at 0.30 m pitch, only a few cm wide.
  - In three.js with MSAA they will moiré and sparkle when seen from more than about 20 m, which covers the whole Cut / Forbes approach.
- **Fix, either of:**
  - (a) Replace each panel with a single quad using an alpha-tested diamond texture. `MAT_MeshScreen` already has UVs; the material name has no "Glass", so it stays opaque-classified. This is mip-mapped and saves about 3.7k tris.
  - (b) Keep the strands, but export a second LOD. The quad option is preferred.

### LOW

**6. `R_RoofHatch` contradicted by lidar.**
- **Where:** footprint (175.70…176.92, −79.43…−78.21), top 41.30, which is 0.55 m proud of the roof.
- **What:** the 12 raw points over it are all 40.76–40.79, plain membrane. The builder marked its position as assumed.
- **Fix:** delete it, or move it to a spot where the lidar shows a small bump, after inspecting the raw points.

**7. `M_Encl_UnitsSouth` about 0.6 m low.**
- **Where:** (173.2…177.2, −99.5…−96.3).
- **What:** the model top is 46.30, while the raw p90 is 46.96 and the max 47.27. The fan housings in `R_Fans` sit on it and partly make up the gap.
- **Fix:** raise the box to about 46.8, or raise the housings, and keep `R_Fans` on top.

**8. Notch in the penthouse's SW corner not modelled.**
- **Where:** lidar notch at u ≈ 194–196.5, v −42…−43.5, z 41.5–42.4. In world terms that is about (176.5…178.5, −92.9…−90.8).
- **What:** this lies inside the `M_Penthouse` footprint (u 193.25–200.45, v −43.6…−34.4). The model is therefore a full-height 44.95 box over a spot where the lidar sees only 41.5–42.4. That is about 2.5–3 m too high over roughly 2.5 × 1.5 m.
- **Fix:** cut the notch out of `M_Penthouse` (and the `R_PH_Ribs_S/W` / `R_PH_Coping_S/W` that wrap it) down to about 42.0, as a stair landing or areaway. Re-check `R_PH_Door`, which sits right there.

**9. Assumed small items.**
- `R_PH_Door` (176.5…177.5, −92.77…−92.46) and the roof hatch (defect 6) are placeholders.
- `R_PH_Door` is harmless as long as it stays inside the enclosure, where it is invisible from the ground.

**10. `M_Encl_CoolingEast` interpenetrates `M_Encl_WallE`.**
- **Where:** a shared coplanar face of about 12.6 m² at about (181.7, −97.8, 42.8). The boxes overlap at x 180.6–182.4.
- **What:** both are `MAT_MetalPanel`, so there is no visible z-fight today. A future material change on either would flicker.
- **Fix:** trim the cooling box to the wall's inner face, or offset it 5 mm.

**11. Pier N-edge on the E face is possibly 0.5 m long.**
- **Object:** `M_Pier_EN` spans v −32.0…−28.5.
- **What:** E-side wall hits above 30 m end at v ≈ −29.0. There are only 2 hits in −29.0…−28.5, against 19 on the W twin, `M_Pier_WN`.
- **Fix:** it is within lidar edge noise, so re-check against an oblique before changing anything. If the oblique agrees, trim `M_Pier_EN` to −29.0.

**12. Draw-call count.**
- **What:** 129 objects × materials.
- **Fix:** merge by material at pack time with the same gltf-transform settings Tepper's pass 4 used (`--palette false --instance false --prune-attributes false`).

## What checked out
- Every metric target except raw IoU, and that exception is vegetation (see above).
- Placement and height:
  - pier extents, projection and tops
  - canopy height and depth
  - penthouse and parapet heights
  - the mast top (55.75 vs raw 55.85)
- Ground contact:
  - all three door sills are within 0.03 m of the DEM in front
  - landings span grade
  - pier and column feet are below grade, with no floating or buried doors
- Backface-culled aerials from 4 headings show no holes or flipped faces. No closed mesh has negative volume, and there are no degenerate faces.
- The soffit / ground-floor junction is a back-to-back contact. The head rails top out at 20.35 against the 20.35 soffit, so there is no visible z-fight.
- Materials are sensibly named and coloured:
  - bronze vision and spandrel glass
  - white precast
  - red-brown membrane
  - light metal penthouse

  Glass naming passes. `SIGN_1` has its `text` property.
- Budgets: 10,532 tris against 60k; shadow proxy 352 against 3k; collider 476 against 8k. `hero.py stats` is ok.

Renders for this review are in the reviewer's session scratch directory and were not committed:
- `top.png`
- `obl000…315.png`
- `svW/E/S/N.png`
- `cuNE.png`, `cuSW.png`, `cuCanopy.png`, `cuSend.png`
- `cull*.png`
- `roofclose.png`

## Fixes after review

PASS 4, 2026-12-01. All edits are in `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-runs `massing.py` first). Then `hero.mjs verify --accept-iou`, `export` and `pack --glass-id` were run.

| # | Defect | Outcome |
|---|---|---|
| 1 | No Google 3D views | **Partly done.** One locked Chrome burst: Google 3D obliques looking W at the E face and SSW at the N face from about 130 m. They confirm the slab, the two pier pairs on the E face, the six-bay N end, and the penthouse, enclosure and mast placement. In the 3D mesh, too, tree crowns hide the ground floor on the E and N sides, so defects 2 and 4 stay unconfirmed. (Note for later passes: in the Maps URL, `lat,lng` is the camera and `Na` is its height above ground. `landscape_context.py geo gmaps 179 -92 … 110` puts the camera inside the target, not 110 m from it.) |
| 2 | E ground-floor layout is a guess | **Not changed.** No imagery resolves it. Flagged in the manifest `note`. |
| 3 | `SIGN_1` text is assumed | **Removed.** No SIGN is exported, so no invented string is rendered. `facades.py` says where to add it back once a photo confirms the wording. |
| 4 | `FN_Column_NE` mirrored | **Kept.** The 2 m N overhang is symmetric, and the 3D view cannot see under the trees. Flagged in the manifest `note`. |
| 5 | Diamond-mesh strands alias | **Fixed.** Each screen panel is now one quad per tier (49 panels, 4 tris each) in `MAT_MeshScreen`, retoned to the mean look of the open mesh over the dark recess (0.15 grey, rough 0.6, metal 0.5). This took about 3.7k tris off the model. An alpha-tested diamond texture was not used: no hero carries textures yet, and a textured material would add a shader program to the runtime. The UVs are in place if one is added later. |
| 6 | `R_RoofHatch` contradicted by the lidar | **Deleted.** |
| 7 | `M_Encl_UnitsSouth` 0.6 m low | **Raised** from 46.30 to 46.80. The two south `R_Fans` housings moved up with it. |
| 8 | Penthouse SW notch | **Modelled.** `M_Penthouse` is now an L in plan (`PH_RING`). The new `M_PH_Landing` fills u 193.25–196.0, v −43.6…−42.0 with its top at 41.90 (raw 41.5–42.4). The standing-seam ribs and coping follow all six faces (`R_PH_Ribs_0..5`, `R_PH_Coping_0..5`); on the two notch faces the ribs start on the landing. `R_PH_Door` now opens south onto the landing. The landing has a 1.07 m guard rail on its open S and W edges (`R_PH_LandingRail`). |
| 10 | `M_Encl_CoolingEast` coplanar with `M_Encl_WallE` | **Fixed.** The box is trimmed to u 199.40–200.495, 5 mm short of the wall's inner face. The east `R_Fans` were re-centred on it at u 199.95. |
| 11 | `M_Pier_EN` maybe 0.5 m long | **Not changed.** The oblique cannot resolve 0.5 m, and the lidar evidence is edge noise. |
| 12 | Draw calls | **Fixed at pack.** 133 objects became 8 meshes with 12 primitives, one per material. |
| — | IoU gate | **Waived.** `--accept-iou "tree canopy: …; tree-filtered tolerant IoU 0.9986"` is recorded in `hero/verify.json` and the manifest. |

UVs: every mesh has box-projected UVs at 1 unit = 1 m. `MB.mesh` sets them, and `facades.py` §1e covers the massing prisms, `M_PH_Landing` included.

Lidar check after the fixes (shared `verify_against_lidar.py`, whole `WARNER_HALL`):
- roof median 0.06 m, p95 0.61 m, model-only cells 0
- tolerant IoU 0.855, which misses the 0.97 target because of trees and is waived
- tree-filtered tolerant IoU 0.9986
- model max z 55.75

Stats:
- 6,858 tris and 12 materials
- `SHADOW_WARNER_HALL` 372 tris, `COLLIDER_WARNER_HALL` 496 tris

Pack (`hero/pack.json` ok):
- `public/models/warner_hall.glb` is 177.7 kB
- 8 meshes with 12 primitives, 6,858 tris
- glass id: 3 primitives, 164 open and 20 punched tris

Manifest: `data/heroes/warner_hall.json`, with 3 viewpoints, sources and a note. `hideProcedural` is empty: no other OSM way overlaps the footprint.
