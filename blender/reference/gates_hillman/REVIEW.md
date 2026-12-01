# Gates and Hillman Centers: independent fidelity review (pass 3)

Reviewer pass, 2026-12-01. I did not build this model and I changed nothing: the .blend was never saved, all renders and
diagnostics went to my temp dir, and `src/verify_last.json` was not rewritten.
Frame: X = east, Y = north, Z = NAVD88 − 272 m.

Evidence used:
- `verify_against_lidar.py` on `GATES_HILLMAN`, a re-run of the builder's tree filter (written to temp), and my own DSM/DEM sampling around the lightwell, the entrances and the leftover lidar-only cells.
- A headless scene inspection: material slots, non-manifold edges, coplanar faces against the massing, window sills against the DEM, and UVs.
- WORKBENCH renders: a top-down, 8 obliques (heading 0–315°, 60° tilt, 190 m from (84,−160,12)), 5 eye-level cameras at the Street View spots (eye = REF_terrain + 1.6) and 2 close roof obliques.
- Google Maps 3D obliques at headings 0, 90, 180 and 270 (tilt 60, about 170 m out). I looked at these only and saved nothing.
- Street View:
  - Hillman north walk (93.6,−90.5), Jun 2019, h 200
  - Pausch bridge (131,−222), Jun 2019, h 315
  - South tip / garage drive (70,−232), Sep 2023, h 0
  - Interior pano in the glass corridor at about (89,−142), Jan 2018, h 190, looking at the Gates north face

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof heights match lidar almost perfectly: median 0.02 m, p95 0.15 m, max Z 40.04 vs DSM 39.97, no model-only cells. Hillman, the connector, the NW block and the east terrace all sit where lidar says. Two misses: the lightwell collar is 2 m low, and the shared tolerant IoU fails (0.852). That failure is mostly canopy (0.979 with trees removed, which I reproduced). |
| Massing | 3 | The main Gates block, the SW wing, the east terrace block, Hillman's trapezoid and the glass connector all match the 4 Google obliques. Four things are wrong or missing: the south tip is a solid zinc prism down to grade, where it should be a cantilever over a light concrete garage podium; the lightwell has the wrong shape; the SW glazed ramp/walkway is missing; and a low green roof against the Gates north wall is missing. |
| Gates west facade | 3 | The overall shape and the undercroft recess under the cantilever read correctly against the Google 90° oblique. The windows are pseudo-random with ±12 % jitter, while Google shows near-regular staggered rows. The south end should stand on slender columns and does not. |
| Gates south / SE facade (garage, Pausch) | 2 | From the Pausch bridge, the glazed slot, the terrace glass storey and the guard rail all match. From the garage drive, the main visible element is wrong: the model shows dark zinc to grade with a 6.5 × 3 m black slot half-buried by terrain. The real elevation is a light concrete base with roll-up doors and a "P" sign, with a glazed walkway over it and the zinc tower cantilevered above a deep soffit. The concrete piers seen from the bridge are missing. |
| Gates east facade | 4 | Window density and the surrounds look consistent with the Pausch pano and the 270° oblique. The green terrace and its glazing are correct. |
| Gates north / courtyard facade | 2 | The model glazes the whole Gates north face from grade to 27.2 as curtain wall. The 2018 pano from the glass corridor at about (89,−142) shows zinc with tall punched windows and silver surrounds on that face, above a planted low roof. The full-height glazing is probably right only for the connector and part of the Hillman south face. |
| Hillman | 4 | The north face has 3 window rows over a light concrete plinth, with the glazed door at x ≈ 79, which matches the 2019 pano. The windows render a little small and square compared with the tall framed windows in the pano. The roof penthouse and the skylight monitor match lidar and the 180°/270° obliques. |
| Roofs | 3 | Every top is on lidar. But the Gates rooftop is a jumble of about 40 raster-edged boxes (the ±0.5 m stair-stepping is visible in the close oblique). Google shows a few clean penthouses and a sloped light-coloured collar around the lightwell, which is missing (2 m residual). The roof colour is right. |
| Ground contact | 3 | All volumes run below grade and nothing floats. `ENT_Hillman_North` (9.43 on 9.45 grade) and `ENT_Gates_Courtyard` (7.54 on 7.49) are good. `ENT_Garage` is half-buried by a terrain hump. Two windows have their sills below the adjacent grade. The Pausch door is about 0.3–0.5 m above the lidar deck. |
| Model quality (web) | 4 | 19,967 tris, UVs on every mesh, 13 clean `MAT_*` names, glass naming OK, proxies OK. Massing is closed (0 non-manifold edges on the prisms). Minor issues: an empty material slot, a few non-manifold edges on the roof blobs, 2 coplanar door-frame faces, and 398 separate window objects (draw calls). |

## Lidar metrics (shared `verify_against_lidar.py`, whole `GATES_HILLMAN`)

| Metric | Value | Target | |
|---|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 | pass |
| roof_residual_p95_abs | 0.15 m | ≤ 1.0 | pass |
| cells_model_only_beyond_1m | 0 | 0 | pass |
| iou_lidar_tolerant | **0.852** | ≥ 0.97 | **fail** |
| iou_lidar (raw) / iou_osm | 0.775 / 0.892 | | |
| cells_lidar_only_beyond_1m | 845 | | |
| model_max_z / dsm_max | 40.04 / 39.97 | | |

I re-ran the builder's tree filter in temp:
- 739 of the 845 lidar-only cells are canopy, which gives **iou_lidar_tolerant_no_trees = 0.979**. I accept the argument that the formal IoU miss is mostly trees (the ravine woods, the courtyard trees, and the street trees on Hillman's north side).
- The 106 smooth leftover cells are **not** all non-building, though:
  - **SW deck** (x 42–56, y −189…−202), about 55 cells. Top 3.8–4.1 over a DEM of −1.6 to −3.7. Street View from (70,−232) shows a light concrete garage/base structure under a glazed walkway here, so this is probably part of Gates (defect 1), not just landscape.
  - **(82–86, −143…−145), z 11.3–11.9**, 9 cells. This is 3.6 m over the 8.2 courtyard grade, against the Gates north wall. The 2018 corridor pano shows a planted low roof there. Missing (defect 4).
  - **(52–59, −140…−146), z 6.2–8.2**. These are 2.9–3.7 m over grade at the Gates NW corner, probably a canopy or stair cover. Unverified.
  - **(82–88, −194…−195), z 14.4–15.4**: the Pausch bridge deck, which belongs to the bridge pipeline.
  - Single smooth tree crowns in the courtyard.
- **Worst cells**: (64–70, −173…−190) model 35.38 vs DSM 37.1–37.4 is the lightwell collar (defect 3). (78,−159) 37.99 vs 39.84 is a penthouse edge. (79–80,−148) and (106–107,−155) at +1.0 m are parapet or raised-edge strips.

## Prioritized defects

### HIGH

**1. South tip / garage elevation is wrong: solid zinc to grade instead of a cantilever over a light concrete garage podium and walkway.**
- **Objects**: `M_Gates_SWWing` (55–68.4, −213.4…−198.1, bottom −6.4), the south tip of `M_Gates_Main` (65–91, −213.6…−198), `ENT_Garage` (73.1–79.6, −211.1…−207.3, −3.62…−0.67), and the windows `W_Gates_Main_*` / `W_Gates_SWWing_*` on those faces.
- **Evidence**:
  - Street View from (70,−232), h 0, Sep 2023:
    - The zinc tower at the south tip sits on a deep dark soffit about a third of the way up.
    - Under it is a **light (white/grey) concrete base about 2 storeys high** with roll-up garage doors, a "P" sign and a blue dumpster in the drive, at roughly x 60–70.
    - A **horizontal glazed walkway** runs west from the tower over the base. This explains the unmodelled "SW sloped ledge" lidar strip (11.7 → 18.4 along (47,−188)→(58,−199)) in NOTES §5.
  - The Google 90° oblique shows the south end standing on slender columns with open space beneath.
  - The Pausch pano shows concrete piers under the south block.
  - The lidar "SW deck" at 3.8–4.1 (x 42–56, y −189…−202) fits the roof of that base.
- **Model now**: dark zinc from −6.4 to 26.9 with punched windows down to about z 3. There is a single black slot for the garage, and terrain humps over its lower half (see the render from (70,−232)).
- **Fix**:
  1. Cut `M_Gates_SWWing` and the south tip of `M_Gates_Main` below a soffit at about L3/L4 (≈ 7–11; take it from the pano's soffit line, measured on a matched camera).
  2. Add a light concrete podium (`MAT_Concrete`) under the soffit with 2–3 roll-up garage doors at grade (≈ −3.6 … −4.5), and put the "P" sign (`SIGN_1`) only if its wording is legible.
  3. Add round concrete columns under the cantilever's free edge.
  4. Model the glazed SW walkway/ramp following the lidar ledge (z 11.7 → 18.4, 1.5–2 m deep).
  5. Remove the windows below the soffit.
  6. Re-sample `ENT_Garage` (or its replacement) against the DEM, so the drive reaches the door sill without the terrain hump. Flag the driveway ramp for landscape.

### MEDIUM

**2. Gates north (courtyard) face is over-glazed.**
- **Object**: `CW_Glazing` faces on the Gates north wall (67.6,−142.1)→(91.1,−148.4), z grade → 27.2, plus their mullions in `CW_Mullions`.
- **Evidence**:
  - The 2018 pano from the glass corridor at about (89,−142), h 190, shows this wall as **zinc shingles with tall punched windows and silver surrounds**, above a planted roof.
  - The published "conventional curtain wall faces the courtyards" is real, but it applies to the connector and part of Hillman's south face, not this whole wall.
- **Fix**:
  - Keep the curtain wall on `M_Connector`, `M_Connector_EastLow` and the Hillman south face.
  - On the Gates north wall, put back zinc with punched windows from about L4 up, and limit the glazing to the lower lobby storeys around `ENT_Gates_Courtyard` (x 69–74).
  - Re-check against a pano taken in the courtyard itself, if one exists.

**3. Lightwell has the wrong shape.**
- **Object**: the hole in `M_Gates_Main` (OSM quad (75.3,−176.1),(69.5,−173.6),(65.1,−184.4),(69.1,−185.1)) and its `CW_Glazing` walls.
- **What lidar shows** (DSM rows y −171…−188, x 61–78):
  - The open shaft (returns 2.0–2.5) is only about **5 × 6 m** (x 69–74, y −177…−182), with a **ledge/landing at 18.2–19.3** on its NW and SW sides.
  - The shaft is ringed by a **4–6 m wide raised collar at 37.1–37.5** that slopes in toward the opening, with cells grading 37.4 → 36.3 → 33 → 31 at the inner edge. Google 0° and 270° show this light-coloured canted collar clearly.
- **Model now**: a 10 × 11 m vertical shaft at roof height 35.38, with no collar. This accounts for the 8 worst residual cells (−2.0 m).
- **Fix**:
  - Add the collar as a sloped frame: outer edge on the OSM quad plus about 2 m, top 37.4, inner lip falling to about 31 at the shaft edge.
  - Narrow the shaft's glazed walls to the 5 × 6 m opening below the collar, and add the 18.3 landing slab.

**4. Missing low green roof on the Gates north face.**
- **Where**: x 82–86, y −143…−146, top ≈ 11.5–11.9, grade 8.2.
- **Evidence**: 9 smooth lidar-only cells, and the planted roof seen through the corridor glass in the 2018 pano.
- **Fix**: add a one-storey volume or terrace slab (top about 11.6) against the wall with `MAT_GreenRoof` on top. Extend it to the connector if the pano confirms that.

**5. Gates rooftop reads as raster noise.**
- **Objects**:
  - `M_Gates_Roof_L0_01` (62–92, −193…−143, 197 verts, 4 non-manifold edges)
  - `M_Gates_Roof_L1_01`
  - `M_Gates_Roof_L2_01..03`
  - `M_Gates_Roof_L0_03` (1 non-manifold edge)
- **Evidence**: in the close oblique from (40,−230,90) the roof is a jumble of stepped boxes with 0.5 m stairs. Google shows 3–4 clean rectangular penthouses with a mech yard, plus the lightwell collar.
- **Fix**:
  - Replace each blob with 1–3 hand-placed rotated boxes aligned to the facade grid (the facade pass was allowed to do this).
  - Keep the lidar tops (37.4 / 38.0 / 39.5–40.0).
  - Snap edges to the dominant roof directions, about 69–75° and 165°.

**6. Windows on the Gates west and south faces are too random.**
- **Objects**: `W_Gates_Main_*`.
- **Evidence**: the Google 90° and 0° obliques show near-regular rows with a staggered (checkerboard-like) offset between floors. The model uses ±12 % jitter at a 2.9 m pitch, which reads as scattered.
- **Fix**: switch to a regular per-floor pitch with a half-bay offset on alternate floors, and keep the varied surround depth and tilt that give the facade its character. Keep the count near the imagery density.

### LOW

7. **Pausch door height.** `ENT_PauschBridge_L5` (77.7–82.0, −197.3…−194.1) has its sill at 15.0. The lidar deck at x 82–83 reads 14.5–14.7 (DSM max, so railings may lift it). Re-check against the bridge pipeline's deck height after integration, and drop the sill to the deck walking surface if it is lower.
8. **Two windows below grade.** `W_Gates_Main_034` (89.2,−207.9) has its sill at 3.19 against an adjacent grade of 3.56, and `W_Gates_Main_053` (85.7,−199.5) has 3.15 against 3.58. Raise them or delete them (they fall inside the defect-1 podium zone anyway).
9. **Newell-Simon covered bridge** (`way/1569849805`, deck/roof about 14, x 24–48, y −187…−181). Unmodelled and unowned (`build_bridges.py` only builds highway bridges). Flag it at integration, or the Gates west face will show a bare stub-less wall at (45–48, −184…−187).
10. **Empty material slot.** `M_Gates_Main` has an empty third material slot (no faces use it). Remove it so glTF export does not emit a default material.
11. **Coplanar door frames.** One face each of `ENT_Gates_Courtyard` (71.5,−143.2,10.9) and `ENT_Hillman_North` (79.0,−107.3,12.8) is coplanar with the massing wall, which risks z-fighting. Offset them 5 mm outward.
12. **Draw calls.** There are 398 window objects (24 shared meshes). Make sure the export emits them as instances or merges per material, or the web scene pays about 400 draw calls for this building.
13. **Zinc tone.** `MAT_ZincDark` (0.11 linear) reads near-black in WORKBENCH. In the sunlit 2019 panos the shingle field is a mid charcoal grey with visible diamond texture. Consider about 0.16–0.18, or a subtle diamond normal/roughness pattern on the box UVs.

## hideProcedural

NOTES lists `relation/21724637`, `relation/21724638`, `relation/21724636`, `way/1569847706`, `way/1569847708` and `way/1569847709`. That covers the required `way/1569847706` and `relation/21724638`. OK.

## Verdict

The massing and the roof heights are survey-grade, and Hillman, the connector, the east terrace and the Pausch-bridge side are faithful.
The formal tolerant-IoU target fails, and I accept the tree explanation for that. Before export, fix defect 1 (the south-tip garage podium, the cantilever and the SW walkway). It is the first thing a walker sees from the garage drive and from Newell-Simon, and it is clearly wrong today.
Defects 2–5 are worth one more facade pass.

# Fixes after review (pass 4)

All fixes are scripted. Re-run them in this order:

```
cd pipeline && uv run python ../blender/reference/gates_hillman/src/extract_p4.py      # lidar -> src/p4_spec.json
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/massing.py
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/facades.py -- --verify
blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/verify.py   # tree-filtered IoU
```

`src/p4.py` merges `p4_spec.json` into `massing_spec.json`, so `massing.py` and `facades.py` read the same tiers. `massing.py` also drops the stale `FAC_orig_*` snapshots.

| # | Defect | Fix |
|---|---|---|
| 1 HIGH | South tip solid zinc to grade | Imagery: Street View (70,−232), Sep 2023, rechecked this pass. It shows a light concrete base with roll-up doors, a glazed storey, slender columns and a deep light soffit. The model now matches that. `M_Gates_Main` and `M_Gates_SWWing` are cut (EXACT boolean) below **SOFFIT = 11.0** (L4) inside the south-tip polygon, which is everything south of the line (57,−196)→(86,−200.3), with the Main and SW-wing parts welded together. The soffit faces are `MAT_MetalPanel`. `M_Gates_SouthBase` (`MAT_Concrete`) is the tip inset 2.5 m: concrete up to the podium deck level, then a curtain-wall storey up to the soffit. `COL_SouthTip` adds 7 round concrete columns (r 0.35) 1 m inside the free edge. `M_Gates_Podium` (`MAT_Concrete`) comes from the lidar SW deck (top 4.01, 307 m²). `ENT_GarageDoor_1..3` are ribbed roll-up doors at grade (−4.5) in the podium's south face. `ENT_Garage` (void, 6.6 m) is re-seated at the lowest grade on the base's south face. `M_Gates_SWRamp` is a 1.6 m glazed enclosure on the SW face with a sloped roof fitted to the lidar ledge (13.6→15.9). Windows are suppressed below SOFFIT + 0.4 inside the tip, which removes W_Gates_Main_034/053 (low 8). |
| 2 MED | Gates north face over-glazed | The Gates north wall (91.1,−148.4)→(67.6,−142.1) is zinc with punched windows again. Only the lobby bay x 67.9–76.0 is curtain wall, from grade to L4 − 0.1, with a window keep-out around it. The connector, the east-low block and the Hillman south face keep their curtain wall. |
| 3 MED | Lightwell shape | The open shaft comes from the DSM cells below 30, fitted with its own minimum rotated rectangle. That rectangle is **not** on the facade grid: it is 10.6 × 4.75 m at about 56°, trimmed 0.4 m for mixed edge cells. The `M_Gates_Main` hole is that lip rectangle + 1.6 m. `LW_CollarLip` is a closed funnel: zinc shaft walls from the floor to the **31.0 lip**, a light-panel slope up to the **37.35 collar**, and a 0.35 m flat rim. The collar roof boxes at 37.45 ring it. `LW_Landings` adds the north and south landings (top **18.3**) and the shaft floor (2.2). The shaft walls are curtain wall from the floor to 30.6. The former −2.0 m worst cells are gone. |
| 4 MED | Missing low green roof | `M_Gates_NorthLow` comes from the lidar blob of 28 smooth cells at 10.6–12.15 against the north wall, snapped to the facade grid. It is 47 m², top 11.36, with a `MAT_GreenRoof` cover. The 2018 pano does not confirm that it continues to the connector, so it was not extended. |
| 5 MED | Rooftop raster noise | The 7 raster blobs are replaced by `M_Gates_Roof_L0` (8 boxes, ≥ 36.1: collar and raised bands at 36.97–37.45), `_L1` (4 boxes, the 38.0 NW band and penthouse bases) and `_L2` (8 boxes, penthouses at 39.53–39.67). They come from a greedy max-rectangle cover on a 0.5 m raw-return raster, resampled in the **facade frame** (u = 75.3°, v = 165.3°), so every edge is parallel to the walls and nothing stair-steps. Each component gets at most 4 boxes (8 for the collar ring). A box's top is the median of its own-layer returns. The old non-manifold blobs no longer exist. |
| 6 MED | Windows too random | Each wall run and floor now uses a regular 2.9 m pitch, centred on the wall, with a half-bay offset on alternate floors and no jitter. The size (6 tall sizes) and the surround variant (depth, tilt, flare) still vary per window. Result: 387 windows (Gates 302, Hillman 85). |
| 7 low | Pausch door high | `ENT_PauschBridge_L5` sill is now 14.6, on the lidar deck at 14.5–14.7. |
| 8 low | Windows below grade | Grade is now sampled at both 0.6 m and 2.0 m out, and the sill must clear the higher sample + 0.5. Both cited windows were in the podium zone and are gone. |
| 9 low | NSH covered bridge | Not modelled (out of scope). Still unowned: flag `way/1569849805` at integration. |
| 10 low | Empty material slot | `clean_slots()` runs on every mesh (massing and facades) and drops empty or unused slots. `prism()` no longer duplicates a slot when the wall and roof materials are the same. |
| 11 low | Coplanar door frames | Frame boxes and canopies now start 5 mm off the wall. |
| 12 low | 398 window objects | The windows are merged into `W_Gates_Windows` and `W_Hillman_Windows` (2 materials each). The exported glb has **13 draw calls**. |
| 13 low | Zinc too black | `MAT_ZincDark` is now 0.17/0.175/0.18, set in both `massing.py` and `facades.py`. |

Every mesh has box-projected UVs (1 unit = 1 m). The collections are rebuilt on every run. The new one is `GATES_HILLMAN_FACADE_SOUTH` (base and columns).

**Lidar after the fixes** (shared `verify_against_lidar.py`, whole `GATES_HILLMAN`):

| metric | before | after | target |
|---|---|---|---|
| roof_residual_median_abs | 0.02 | **0.02** | ≤ 0.15 |
| roof_residual_p95_abs | 0.15 | **0.17** | ≤ 1.0 |
| cells_model_only_beyond_1m | 0 | **0** | 0 |
| iou_lidar_tolerant | 0.852 | **0.876** | ≥ 0.97 (still fails because of tree canopy) |
| iou_lidar_tolerant_no_trees | 0.979 | **0.992** | n/a |
| model_max_z / dsm_max | 40.04 / 39.97 | 39.93 / 39.97 | |

669 of the 712 lidar-only cells are canopy. The 43 smooth leftovers are:
- the NW-corner canopy or stair cover (52–59, −140…−146, z 5.8–7.7; unverified)
- the Pausch deck (82–88, −194…−195; bridge pipeline)
- single smooth tree crowns in the courtyard

Visual check: WORKBENCH from the Street View spot (70,−232). It now reads like the Sep 2023 pano: a light base with doors, a glazed storey, columns, and the zinc tower over a light soffit. I also checked a SW oblique and a courtyard view of the north wall (zinc + punched windows, glazed lobby bay).

**Export:** `public/models/gates_hillman.glb` is 432.6 KB (meshopt). It has 12 meshes and 13 primitives (draw calls), 19,720 triangles and 13 materials.

**Still open:**
- The soffit height (11.0) and the base inset (2.5 m) are read from one pano, not from drawings.
- The SW ramp enclosure is inferred from a 1 m lidar strip.
- The "P" sign was not modelled because no legible wording was confirmed.
- Landscape owns the driveway ramp to the garage mouth (terrain hump at x 70–80, y −206…−212).
