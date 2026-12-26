# Newell-Simon Hall: independent fidelity review

Reviewer pass, 2026-12-01. I reviewed the model only and changed nothing: the blend was not saved, and the cameras and probes ran in
throwaway sessions. Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- `verify_against_lidar.py` (whole `NEWELL_SIMON`).
- My own audit, run headless in one session:
  - each object's bottom against the DEM
  - glass near grade
  - back-face ray test: a 720-ray horizontal ring at 10 heights, plus a top-down 1 m grid
  - a 0.2 m top-down pinhole scan
  - a per-object coplanar test (two objects hit within 2 mm with parallel normals)
  - re-classification of every lidar-only cell by raw-point z spread
  - DSM/DEM grids printed around the north entrance and the skylight
- Google Maps 3D obliques from N (h 180), S (h 0), W (h 90) and E (h 270): tilt 55, camera 125 m out and 100 m up. I compared them with matching Blender obliques (`obl_000…315`, top-down, tilt 30° / 120 m).
- Street View, 346 Hamerschlag Dr (Sep 2023), h 40, pitch 15: the south face.
- A user photosphere near the north plaza (Dec 2012). It is probably mislocated, so I used it only qualitatively.
- No imagery was saved.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Max z 19.69 vs DSM 19.71. Ridges and eaves sit on the raw points (slopes fit at 0.50). The plan matches every oblique. The IoU gate fails (0.859), but I confirmed the cause is the tree and landscape ring, not the building (see Lidar). |
| Massing | 4 | The ladder plan, hipped N pavilions, cross wing, both infills, lunette dormers, stacks, skylight, Wean bridge and Gates skybridge all match the four Google obliques. The north entrance deck over the areaway and the west-end arch are missing. |
| South facade | 4 | The Sep 2023 pano confirms it: 4 rock-faced block storeys with paired windows and cast-stone bands, 2 buff-brick storeys of 4-light windows, bracketed eave, louvres either side of the bridge. Bay rhythm is right. |
| North facade | 2 | The upper two brick rows and the entrance bay match the N oblique. But the main entrance hangs about 8 m above the sim terrain with no deck (defect 1). The base facing the open areaways is a blank wall with no imagery behind it. The pavilion skins stop above grade at the inner corners. |
| West facade | 3 | Hipped ends and the glass infill read right. The W oblique also shows a large round arch at the base of the north bar's west end and a solid lower storey under the infill glass, neither of which is modelled. The infill roof is visibly vaulted, but the model's is flat. |
| East facade | 3 | Curtain wall under the skylight and the skybridge match the E oblique. There is no ground-level check, and there are 3 roof pinholes at the infill / curtain-wall corner. |
| Roofs | 4 | All hips are on the lidar planes. Six capped ventilators, glass skylight and red infill roof are present. The east-infill deck sits 0.3–0.45 m below the DSM. The bar/pavilion hips are duplicated as coplanar faces. |
| Bridges | 3 | Truss, column bent and skybridge frame are good. But the Wean bridge barrel reads light grey/silver in all four obliques and is modelled green (`MAT_CopperRoof`). |
| Ground contact | 2 | The north doors and threshold (4.20) float over DEM −3.7…−4.4. `FAC_PavWN_Skin` and `FAC_PavEN_Skin` stop 1.2 and 2.3 m above grade. Wean bridge column feet and both curtain walls are fine. |
| Model quality (web) | 3 | 27,236 tris (60k budget), 14 well-named materials, glass naming ok, and only 2 of 10,905 rays hit back faces. However: a z-fight on the west-notch face, duplicated coplanar roof planes, 3 pinholes, 13–17 UV layers on every Array object, and no UVs on the 25 massing meshes. |

## Lidar metrics

`verify_against_lidar.py`, collection `NEWELL_SIMON`:

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | **0.859** | ≥ 0.97 ✘ (`hero.py verify` hard gate 0.95 ✘) |
| roof_residual_median_abs | 0.149 m | ≤ 0.15 ✔ (margin 1 mm) |
| roof_residual_p95_abs | 0.297 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 628 | |
| roof_bias_median | −0.137 m | |
| iou_lidar (raw) / iou_osm | 0.798 / 0.933 | |
| model_max_z / dsm_max_in_footprint | 19.69 / 19.71 | |

My reading of the numbers:

- **IoU.** I re-classified all 893 lidar-only cells by the raw-point z spread inside each cell. This count includes cells within 1 m of the model, which verify excludes.

  | Class | Cells |
  |---|---|
  | Tree (p90 − p10 > 1.5 m) | 456 |
  | Planar | 245 |
  | Sparse | 192 |

  Of the planar cells, 120 lie within 2 cells of the model. They are:
  - one-cell eave smear (DSM 13.8–14.1 next to the 13.9 eave)
  - **the north entrance deck** at 3.9–4.4 over DEM −3.6 (defect 1)
  - the north ramp at about −0.5 (x −14…−11, y −155)
  - SW yard walls at −8…−9 over DEM −11 (x −44…−38, y −203…−201)
  - low structures in front of the south face at x −36…−32, y −204…−202 (DSM −5.5…+3 over DEM −12)
  - a flat 9.1–9.3 shelf at (5…9, −214…−213), whose spread of 0.2 says planar rather than tree (defect 13)

  I agree with the builder: no eave or wall of NSH is missing. The model needs tree masking in the verify tool or a recorded waiver before `hero.py verify` can pass (defect 2).
- **Roof median.** It passes by 1 mm. The hips carry the expected max-of-cell bias on a 6:12 slope (about −0.2).
  - The worst flat cells are on the east-infill deck: (−6,−185) model 13.90 vs DSM 14.35, and (−5,−180) 13.95 vs 14.33.
  - The DSM over that deck is 14.1–14.3 almost everywhere (x −5…20, y −183…−189).
  - So the facade pass's drop of `M_InfillEast_Roof` to 13.95 is not supported off the vault band (defect 11).
  - The other worst cells are skylight-frame bumps at (−8,−178) and (−10,−182) (15.0–15.5 vs 14.2), which are not modelled.

## Prioritized defects

### HIGH

**1. North entrance floats about 8 m above the sim terrain. There is no deck over the areaway.**
- **Where:** `FAC_NorthEntrance_Doors`, `FAC_NorthEntrance_Glazing` and the threshold slab in `FAC_NorthBarN_Trim`.
  - Sill 4.20 at about (−5.6,−159.9).
  - The DEM under the threshold is −3.7 median (−4.4 to −2.7 within 2 m). `M_CanopyNorth` is above it at 8.15–8.6.
- **Evidence:**
  - The DSM is a flat 3.9–4.1 strip at x −8…−1 from the plaza at y ≈ −153 to the wall at y −159.5, while the DEM drops to −3…−4.8 there. It is a structure, not ground.
  - On both sides (x −18…−9 and x 7…10, y −151…−157) the DSM equals the DEM, so those areaways are open.
  - The Google N oblique shows a walled walkway deck from the plaza to the glazed bay.
  - Nothing in `data/landscape/gates_purnell.json` models it. Its NSH bike racks at (−7.6,−154.1) and (−1.1,−155.7) assume the plaza level. My render `n_plaza` shows the threshold and doors hanging over a terrain trench.
- **Fix:**
  - Add `FIX_NorthEntrance_Deck` to the hero, as Tepper's `FIX_West_PlazaDeck` was added:
    - slab top 4.0 from y ≈ −154.5 to the wall face, x ≈ −8.3…−1.0 (trace the DSM 3.9–4.1 cells), 0.5 m deep
    - side parapets or a railing (teal rail in the photosphere)
    - areaway retaining walls down to the DEM on both sides
  - Add a `data/terrain_patches.json` 'max 4.0' patch over the plaza north of y −154.5 if the DEM sags there (it is 3.7–4.1). Hand this to the Integrate / landscape step, since it is a shared file.
  - Optionally model the west ramp (x −14…−9, about −0.6 → 4.0) as landscape.

**2. Lidar gate fails: iou_lidar_tolerant 0.859 < 0.95 hard gate.**
- **Where:** the whole model. The misses are the ring of trees and landscape listed above.
- **Fix:** the geometry is not at fault, so this cannot be fixed by modelling. Either:
  - add tree masking to `verify_against_lidar.py` (exclude cells whose raw-point p90 − p10 > 1.5 m; shared file, Integrate step), or
  - record a reviewer waiver like Hamburg Hall's.

  I confirm the waiver grounds, except for the entrance deck (defect 1), which is real structure and should be modelled first. That would recover about 30 cells.

### MEDIUM

**3. Wean bridge roof colour is wrong.**
- `M_BridgeWean` uses `MAT_CopperRoof` (green) on its barrel. In the Google obliques from N, S, W and E the bridge barrel and sides are light grey/silver metal.
- Only the dormer where it meets NSH (`M_DormerBridge`) is green, and the 2016/2023 street views show a dark steel truss under a pale body.
- **Fix:** add `MAT_BridgeMetal` (about (0.72, 0.74, 0.74), metallic, rough 0.4) to the `M_BridgeWean` barrel and solid side panels. Keep `MAT_CopperRoof` on `M_DormerBridge`.

**4. Z-fight on the west notch face.**
- **What:** `FAC_NorthBarS_Notch_Skin` lies exactly on the south face of `M_NorthBar`.
  - `massing_edits()` insets `M_NorthBar` on "NWE" only, so its S face was never pulled back.
  - A probe at (−39.5,−174, z) looking north hits `M_NorthBar` (`MAT_BuffBrick`) at z 8 and −3, and the skin at z 2, at the same point (−39.5,−168.12).
  - It renders as a dark, noisy face in `west_fms` / `obl_090`.
- **Where:** x −42.4…−35.7, y −169.2…−167.3, z −8.5…13.6.
- **Fix:** inset `M_NorthBar`'s S face by 0.30 m over G u 4.2–11.0 (split the face, or add "S" with a u-range to `inset_prism`), or move the notch skin 5 mm out.

**5. Pavilion skins stop above grade at their inner corners.**
- `FAC_PavWN_Skin` has its bottom at 0.73, but the DEM at (−20.4,−151.6) is −0.5: a 1.2 m gap.
- `FAC_PavEN_Skin` (bottom −0.21) and `FAC_PavEN_Trim` (0.29) leave a 2.3 m gap at (12.0,−160.7), where the DEM is −2.5.
- The bare, recessed massing brick shows 0.3 m behind.
- **Fix:** take each `Wall.zbot` from the minimum DEM along the whole face, corners included and sampled 1.5 m beyond, minus 1 m.

**6. West end: the base arch and the infill base are not modelled.**
- The Google W oblique shows:
  - a large round-arched opening or loggia at yard level on the north bar's west end, by the infill, at about (−38.5,−166…−163), z −5…0. The model has the regular window pairs `FAC_NorthEndW_B1_0` / `B2_1` there.
  - the infill's glass starting above a solid, lighter lower storey
  - a red infill roof with a visibly vaulted edge and white fascia. The model's `FAC_InfillW_CurtainWall` is glass from −5.18 to 13.85, and `M_InfillWest` is flat.
- **Fix:**
  - Confirm with Street View or a photosphere in the FMS yard (around (−55,−180)).
  - Model the arch as a recessed opening (about 4 m span) and a solid base under the glass up to about −1.
  - Optionally use a 0.3 m-rise vault on the red roof. The lidar is flat to 0.1, so keep it low.

**7. North base facing the open areaways is an unverified blank wall.**
- **What:** `facades.py` says "the plaza terrace and ramp cover the wall at u 27..44" and drops all base rows there (`B3` only at cols 23.4, 47.85, 52.05; no B1/B2 anywhere on `NorthBarN`). The lidar contradicts this:
  - the deck covers only u ≈ 33.5–41
  - the ramp covers u ≈ 27–33
  - the areaways at x −18…−14 and x 7…10 are open to DEM −3…−4.8, 6–8 m below the plaza
- **Fix:** get a ground photo down the areaways. Until then, add the B2/B3 pairs at cols 23.4 and 47.85–52.05 where the grade allows (`window_row` already filters by grade).

### LOW

**8. Duplicated coplanar hip planes.**
- `M_NorthBar_Roof` vs `M_NorthPavilionE_Roof`: 375 ray hits, e.g. (24.09,−182.0,14.5).
- `M_NorthBar_Roof` vs `M_NorthPavilionW_Roof`: 362 hits, e.g. (−39.0,−149.9,14.0).
- The bar's end hips duplicate the pavilions' outer slopes. Both are `MAT_CopperRoof` (soffit below), so colour z-fight is mostly hidden, but they double the shadow and collider triangles and can flicker once seams are textured.
- **Fix:** trim the bar roof's end hips at the pavilion valleys, or delete the duplicated faces.

**9. Other coplanar overlaps.**

| Faces | Location |
|---|---|
| `FAC_SouthBarS_Skin` / `FAC_SouthEndW_Skin` | (−44.18,−197.36,−8.0), 38 hits |
| `FAC_NorthEndE_Skin` / `FAC_PavEN_Skin` | (28.14,−165.15,0.0), 24 hits |
| `M_NorthBar` / `M_NorthPavilionE` walls | (23.32,−182.0,−7.0), hidden behind the skin |
| each `FAC_Roof_StackCap_0n` / `M_RoofStack_0n` top disc | 18.70–18.80 |

**Fix:** trim the skin end caps at the corners by the skin depth, and drop the stack top caps (or lower them 5 mm).

**10. Roof pinholes.**
- There is no geometry at all at (21.4,−192.6) and (22.4…22.6,−187.2), at the corner of the east infill roof, the curtain wall and the bar eaves. From above, the ground shows through.
- **Fix:** extend `M_InfillEast_Roof` and the curtain-wall head 0.3 m into the bar soffits, or add filler quads.

**11. East-infill deck height.**
- **What:** `M_InfillEast_Roof` was lowered 14.25 → 13.95 ("skylight spring"). The DSM over the deck off the vault band is 14.1–14.3:
  - (−6,−185): 13.90 vs 14.35
  - (−5,−180): 13.95 vs 14.33
  - x 0…20, y −185…−188: 14.2–14.3
- **Fix:**
  - Put the deck back at about 14.2.
  - Keep only the vault spring at 13.95–14.0 inside the vault band.
  - Re-run verify, since the median margin is 1 mm.
  - Optionally add the frame / hatch boxes at (−10…−8, −182…−177) to 15.0–15.5.

**12. UV and export hygiene.**
- Every Array window and bracket object carries 13–17 UV layers. For example, `FAC_SouthBarS_U0_0` has 17 and `FAC_*_Brackets_*` have 13. glTF will export TEXCOORD_0…n.
- The 25 `M_*` massing meshes have no UVs.
- **Fix:**
  - Have `win_module` / `bracket_module` create one `UVMap` only, and remove extra layers before export.
  - Box-project 1 unit = 1 m UVs on the massing, as Tepper fix #3 did.

**13. Unexplained planar shelf south of the SE corner.**
- DSM 9.07–9.27 at (5,−213) and (9,−214), point spread 0.23, 15 m above the DEM.
- It could be flat tree crowns, or a canopy or landing at the Field Robotics side.
- **Fix:** check the 2016 photosphere or the S oblique. Model it if it is structure; otherwise it falls under the waiver.

**14. Assumed Wean bridge underside.**
- `M_BridgeWean` and `FAC_BridgeWean_Truss` bottom at 8.95 is assumed. The facade reading puts the bridge floor at about 9.8 (top storey 9.83).
- **Fix:** take the underside from the Hamerschlag Dr pano (the truss bottom chord against the 4-row base) and align the bridge floor with storey 9.83.

**15. Minor items.**
- `M_CanopyNorth` is a flat slab, while NOTES calls it curved.
- No `SIGN_*` panels. None were seen, which is acceptable.

## What checked out

- **Heights and roof geometry:** eaves 13.85 / 13.90, ridges 19.00 / 19.69 / 18.97, every hip on the 0.50 lidar planes, max z 19.69 vs DSM 19.71.
- **South elevation:** storeys, materials and bay rhythm match the Sep 2023 pano. That includes the paired base windows, the bands, the louvres and the bracketed eave.
- **Normals:** clean, with 2 back-face hits out of 10,905 rays (both at the inner pavilion side-skin ends, z −2).
- **Ground contact elsewhere:** massing and skin bottoms run below grade on the S, W and E faces. The Wean column feet sit at −7.77 vs DEM −7.3…−6.8, and both curtain walls run below the yard (−5.18 / −5.14 vs DEM −5.1).
- **Budgets and naming:** 27,236 tris, 14 materials all named `MAT_*`, glass naming ok (`MAT_Glass`, `MAT_SkylightVaultGlass`). Shadow proxy 572 / 3,000 and collider 7,085 / 8,000, per `hero/stats.json`.

## Fixes after review (pass 4, 2026-12-01)

All fixes are in scripts and can be re-run. Run them in this order: `src/massing.py` → `src/facades.py` → `src/fixes.py`, then `src/verify.py`.
`fixes.py` rebuilds the collection `NEWELL_SIMON_FIXES`. It also edits massing objects, and those edits are idempotent.
The pass-3 files are not kept in the repo.

| # | Defect | Fix |
|---|---|---|
| 1 | North entrance floats about 8 m up | `FIX_NorthEntrance_Deck` (fixes.py). Slab top **4.00** (DSM 3.9–4.1), 0.5 m deep, over G u 33.6–41.2, from the wall line v −155.45 to v −150.0, where it meets the plaza terrain. Retaining side walls run from 1 m below the lowest ground (−5.6) up to the deck, so the areaway under the deck is closed. `FIX_NorthEntrance_ParapetW/E` are 1.07 m split-face parapets with cast-stone coping. They are separate objects so that the collider kit, which boxes small objects, keeps the deck walkable at 4.0. The threshold slab (3.95–4.20) now sits on the deck. No terrain patch is needed. Not modelled: the ramp west of the deck (lidar about −0.5…2.6 at x −14…−9). It goes to landscape. |
| 2 | IoU gate | Re-verified (below). With tree cells masked as proposed (raw-point p90 − p10 > 1.5 m), tolerant IoU is **0.945**. With sparse cells (< 4 points) also excluded, it is **0.962**. The 146 planar lidar-only cells left are the west ramp, the SW yard walls, low structures in front of the south face, the 9.2 shelf (#13) and the FMS edge. All of them are landscape or neighbours. **Waiver requested** (reviewer confirmed the grounds), as for Hamburg Hall. verify_against_lidar.py is shared and was not edited. |
| 3 | Wean bridge barrel colour | The barrel slot of `M_BridgeWean` now uses `MAT_BridgeMetal` (0.72, 0.74, 0.74; metallic 0.6; roughness 0.4). `M_DormerBridge` stays `MAT_CopperRoof`. |
| 4 | West-notch z-fight | facades.py now insets `M_NorthBar` on its south face as well (`NSWE`), so the notch skin's outer face sits 0.30 m proud of the massing. The rest of that face is hidden behind the infills and the cross wing. The skin's end cap closes the slit at u 11.0. |
| 5 | Pavilion skins above grade | `Wall.zbot` is now the lowest DEM sampled every 0.5 m along the face, from 1.5 m before it to 1.5 m beyond it, at 0.3 m and 1.5 m outside, minus 1 m. Every skin now reaches below grade at its corners. |
| 6 | West-end arch / infill base | I checked a Google 3D oblique from the WSW (heading 74; render lock held; nothing saved). It shows a round-arched opening at yard level on the north bar's west end, in the window column next to the west infill. `FIX_WestEnd_Arch`: 2.9 m wide, crown 4.2 m above the yard (−4.98 → −0.78). It is glazed in dark glass with green radial bars and a cast-stone voussoir ring and jamb piers. facades.py drops the base window pairs under it (`ARCH_NW`). The west infill curtain wall now has a solid split-face base storey up to −1.0 with a cast-stone band. Not done: the vaulted red roof edge, because the lidar is flat to within 0.1 m. |
| 7 | Blank north base | The north bar's base rows B1–B3 are now built at cols 23.4 and 43.65–52.05, outside the ramp (u 27–33) and the deck (u 33.6–41.2). `window_row` still drops any window whose sill is not 0.25 m above grade. The cast-stone bands follow. This is still inferred from the south face, because no ground photo of the areaways exists. |
| 8 | Duplicated hip faces | fixes.py deletes the 4 faces of `M_NorthBar_Roof` that lie coplanar on the pavilion roofs (both end hips and both end fascias). |
| 9 | Corner / stack-cap overlaps | Skin end caps are dropped at every convex corner where two skins meet: S bar S face, pavilion N faces, and the hipped ends except their infill-side ends. The stack caps sit 1 cm above the stack tops. |
| 10 | Roof pinholes | `FIX_Roof_EastSeamFill` adds two membrane strips at G u 71.5–73.3, v −174.7…−174.1 and v −180.35…−179.5, z 13.5–13.9. |
| 11 | East-infill deck height | **Not changed, by choice.** A raw-point section across the infill (u 45–70, 0.5 m bins) gives medians of 13.91 at v −179.5, 14.27 at −177.0, 13.93 at −175.0, and gutters at 13.3–13.5 at v −180/−174.5. The vault model (13.95 → 14.30) sits on the points. The DSM's 14.3 cells at the deck edge are max-of-cell smear from the bar eaves, which rise from v −180.25 and −174.2. Raising the deck to 14.2 would move it off the points. |
| 12 | UV layers | The reviewer's "13–17 UV layers" was the mesh user count. Each shared window/bracket mesh had **one** layer, named `Float2`. `box_uv` now creates a single layer named `UVMap`. fixes.py adds box-projected UVs (1 unit = 1 m) to the 25 massing meshes, which had none. Every mesh now has exactly one `UVMap`. |
| 13 | 9.2 shelf SE | Not modelled. Its source is unknown, and it is covered by the waiver. |
| 14 | Bridge underside / canopy | Not changed. A truss bottom chord at 8.95 under a 9.83 floor is a consistent floor-structure depth. The canopy stays flat as measured. |

### Lidar check after fixes (`src/verify.py`)

| Metric | Pass 3 | Pass 4 | Target |
|---|---|---|---|
| iou_lidar_tolerant | 0.859 | **0.862** (0.945 tree-masked, 0.962 tree + sparse masked) | ≥ 0.97 (waiver) |
| roof_residual_median_abs | 0.149 | 0.149 | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.297 | 0.297 | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 628 | 616 | |
| model_max_z / DSM | 19.69 / 19.71 | 19.69 / 19.71 | |

### Export
- `hero.mjs stats`: ok. 28,533 visual tris, shadow 566 / 3k, collider 7,364 / 8k, glass naming ok, 16 materials.
- Output: `public/models/newell_simon.glb` from export_glb.py and gltf-transform optimize (meshopt). 539.7 KB, 14 meshes / 16 primitives (draw calls), 28,533 triangles.
- hideProcedural: none. No other OSM building way overlaps the model, the Wean bridge or the Gates skybridge. The only overlaps are NSH's own way/27551590 and the neighbouring Wean / Gates / FMS outlines, which keep their own meshes.
- Checked in WORKBENCH close views from N, W and NW: deck and parapets, arch, infill base, north base windows, pavilion corners to grade.

## Coplanar surfaces (2026-12-26)

The west-notch wall (x -41.5...-35.9) still flickered in bands: fix 4 pulled `M_NorthBar` back from the notch skin, but
`M_NorthPavilionW` has its south wall on the same plane (G v -172.55). Its plain brick lay on the split-face block, the
upper brick and the windows of `FAC_NorthBarS_Notch_Skin` and hid the windows. All in `facades.py` / `fixes.py`:

| Where | Change |
|---|---|
| West notch | `M_NorthPavilionW` is inset 0.30 m on its south face too (`NSWE`). The wall now shows block base, brick storeys and one window column, as in NOTES.md. |
| Block / brick joint, all faces | The transition band laps the brick by 2 cm (top 6.07), because the two skins overlapped by a few mm at 6.05 after quantization. |
| West-end arch | The sill and head bands stop inside the voussoir ring instead of crossing 5 mm in front of the glass. Radial bars 5.5 cm out (was 5). |
| West infill base | The block's top face under the cast-stone cap is gone. |
| Notch / infill corner | The transition band ends at the infill's corner mullion. |
| South louvre by the bridge | Its top stops under the lowest sill band (-7.73, was -7.57); it ran 1-2 cm from the band and a window sill. |
| `FIX_Roof_EastSeamFill` | Top 13.87 (was 13.90); underside of the south strip 13.53 (was 13.50). |

Overlaps of two materials within 2 cm that can be seen from outside: 75.4 m2 before, 0.12 m2 after (edge slivers a few
mm wide). What is left between equal materials (roof planes, hidden core walls) has the same colour, normal and UVs.

`COLLIDER_NEWELL_SIMON` is the previous one, copied with `src/keep_collider.mjs` between export and pack, so
`export.json` / `stats.json` list the collider the kit would build (8,115) and `pack.json` the one shipped (8,105).
A plain re-export moves the notch's collision surface up to 0.3 m into the wall. The lidar check is unchanged.
