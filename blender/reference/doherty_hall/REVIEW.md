# Doherty Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing: the .blend was never saved, and every render,
probe and check ran from scratch scripts outside the repo. The only repo files I wrote are this one and the re-run
`hero/verify.json` / `hero/stats.json`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Grid frame G as in NOTES §2 (TH = −15.04°).
Model: `DOHERTY_HALL` in `blender/doherty_hall.blend` (220 objects, 32,832 tris, 20 materials). It was built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `node scripts/hero.mjs verify doherty_hall` and `stats doherty_hall`, both re-run by me, plus:
  - per-block DSM residuals (ray-cast at every 1 m DSM cell, grouped by the massing object hit)
  - raw-point checks of the roof stacks
  - a re-run of `src/classify_cells.py`
  - a glass-occlusion test: every glass face of every window object, with a point 0.25 m in front tested for being
    inside a massing solid, and a 3 m ray along the face normal
  - DEM/DSM profiles in front of every door
- Blender WORKBENCH renders (render lock held): top-down, 8 obliques (heading 0–315° every 45°, 32° elevation, 175 m,
  35 mm, target (87, −276, 20)), and street cameras at eye = DEM + 1.6. The street cameras were at the Mall forecourt
  axis, Mall SE, Mall SW, the light slot, the north drive (×2) and the east entrance. I also rendered close-ups of the
  wing/bar roof junctions and the slot.
- Google Maps 3D (viewed only, never saved): headings 345 at three ranges (the whole Mall front, the east half and the
  forecourt).
- Street View (viewed only, never saved):
  - **Jun 2013**, Mall at about (56.7, −318.6), h 345: the forecourt, the SW wing E face, the mid wing W face and the slot arch.
  - **Jun 2013**, east walk at about (153.8, −306.4), h 255: **the first frontal look at the east entrance**.
  - **Nov 2017**, Mall SE at about (107.7, −331.3), h 335: the SE re-entrant corner and the east block S face.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roofs are lidar-exact. Per-block DSM − model medians are +0.12…+0.17 on the pitched blocks (the expected uphill-cell bias, NOTES §5) and +0.01…+0.05 on the flats. Max Z 47.79 vs DSM 47.84. 0 model-only cells. I endorse the IoU waiver (below). The only scale errors are the stacks: one oversized and offset, two missing. |
| Massing | 4 | Matches the Google 3D top-down and the Mall obliques block for block. That covers the 1908 bar with its two cross gables, the NW/NE wings, the 1950 low-hip Mall wings, the east block's gable, the NE lift tower, the 2001 tower with its penthouse, the light slot and bridge, and the green forecourt. Wrong: `M_SETerrace` is a 2 m solid block where the real corner is a planted bed at walk level. Two chimneys are missing. |
| South (Mall) facade | 3 | The wing/forecourt/wing rhythm, green cornices, buff brick, belt course and single-light 1950 windows read right. Problems: the Mall door floats 1.1 m above the walk. The SE terrace block hides the east half's base. The forecourt's Mall wall is plain concrete where it is buff brick with a stone coping. The mid wing's top floor has blank panels in reality, and its W face has tall multi-light ground-floor windows. |
| East facade | 2 | The 2013 pano contradicts the composition of the entrance pavilion. The real arch is **two storeys tall**: a round arch with a tall fanlight, reached by a ~5-riser flight with rails. Above it are a **row of 5 single windows** under the gable and a round medallion. The model has a 3 m door arch at grade on a 0.1 m landing, with 2 rows of paired 1908 windows above. |
| North facade | 3 | 8 rows on the wings and the white-panel infill with its louvre band agree with the obliques and the NOTES' 2023 pano. The infill door is partly buried. I had no new north-side imagery. |
| West facade | 3 | Mostly against Wean (correctly bare). The 2001 tower W/N faces have punched windows; I had no imagery to confirm the rhythm. |
| Roofs | 4 | Pale grey standing seam, deep green eaves, flat membrane roofs with DSM-placed units, all matching the 3D. Problems: the low-hip plateaus of the 1950 wings have no seam ribs (the 3D shows seams to the crest). Two chimneys are missing and one is the wrong size. |
| Ground contact | 2 | Three of the four doors are wrong: the Mall door floats 1.1 m, the east entrance has no steps off a landing that ends 0.3–0.6 m above the walk, and the infill door sits 0.15–0.47 m below the DEM. Several bottom window rows are cut by the terrain. |
| Model quality (web) | 4 | 32.8k / 60k tris, 20 shared material names, glass naming ok, `SIGN_1` ok, SHADOW 1060 / 3000, COLLIDER 7776 / 8000. Problems: **~2.8k tris of window bays sit inside the massing** (11 objects fully, others partly), and some bays poke out between the 1950 wings' roofs and the bar walls. |

## Lidar metrics

`hero.mjs verify doherty_hall` (re-run 2026-12-02; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.116 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.348 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.8844** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.8796 | |
| cells lidar-only > 1 m | 740 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 47.79 / 47.84 | |

My own checks:
- **Per-block DSM − model** (median, cells where the block is the top surface):

  | Group | Values |
  |---|---|
  | Bar | BarWest +0.16, BarEast +0.16 |
  | Wings | NW +0.17, NE +0.16, SW +0.13, SMid +0.13 |
  | East | EastBlock +0.12, EastMiddle +0.15 |
  | Flats | WestTower +0.04, NEFlat +0.04, NEPenthouse +0.05, Forecourt +0.10 |

  The outliers are explained:
  - `M_Infill_N` +0.99 (sawtooth/skylights, NOTES §6)
  - `M_EastMiddle_NorthStrip` +0.83 (edge smear from the monitor)
  - `M_NEStrip` +0.61 (items at 37.5–37.9, NOTES §3)
  - `M_BarWest_Chimney` **−4.39** (see defect 7)
- **Stacks in the raw points.**
  - **Bar west:** top 41.29–41.56 over x 70.18–71.17, y −273.42…−272.10, i.e. ≈1.0 × 1.3 m centred (70.7, −272.75). The model is 1.7 × 2.3 m, centred (69.9, −272.9), top 41.2.
  - **Two more stacks, not modelled, on the bar east's north eave:**
    - x 91.4–92.3, y −279.0…−277.9, top **43.17** (G ≈ (161.3, −245.6))
    - x 107.9–108.8, y −283.5…−282.5, top **43.26** (G ≈ (176.8, −245.6))

    Both show in the Google 3D h345 views as tall brick stacks.
- **IoU waiver: I endorse it.** Re-running `src/classify_cells.py` gives 740 lidar-only cells: 99 Wean Hall (way/27551364), 516 tree,
  125 "solid". The masked tolerant IoU is 0.8983 with neighbours masked and **0.978** with neighbours and trees masked. I checked the
  "solid" cells against the Street View:
  - The SE-corner cells (u 167–205, v −270…−281, 2.6–5.4 m above the DEM) are the **shrubs, spruce and deciduous trees** in the Nov 2017 pano.
  - The rest are Wean's low structures, the north strip and tree crowns (NOTES §5).

  The text in NOTES §5 stands:
  `--accept-iou "Wean Hall abuts the west face (99 cells) + Mall/north/east tree canopy (516) + Wean-side low structures and sparse north crowns fill the 6 m buffer; neighbour+tree-masked tolerant IoU 0.978; 0 building cells missed (src/classify_cells.py)"`.
- **Glass occlusion.** Of 800 glass faces in window objects, **116 lie inside a massing solid** and 28 more face a massing surface within 0.5 m.
  - **Fully hidden objects:**
    - `FAC_BarEast_W_W3_0`, `FAC_BarEast_W_W4_0`
    - `FAC_BarWest_E_W3_0`, `FAC_BarWest_E_W4_0`
    - `FAC_NEWing_W_W1_0`, `FAC_NWWing_E_W0_5`, `FAC_NWWing_E_W1_2`
    - `FAC_SMidWing_W_W4_0`, `FAC_SWWing_E_W4_2`
    - `FAC_EastMiddle_S_W5_1`, `FAC_EastBlock_S_W5_2`
  - **Partly hidden:**
    - `FAC_BarWest_S_W4…W7` (7–8 of 12 panes each)
    - `FAC_BarEast_S_W4…W7` (4–7 of 8–12)
    - `FAC_BarEast_W_W5/W6`
    - `FAC_BarWest_E_W5/W6`

  In all, ≈2,820 tris are never visible.

## Prioritized defects

### HIGH

**1. Mall door floats 1.1 m above the Mall walk.**
- **Where:** `FAC_SWWing_S_MallDoor`, world (45.65, −304.87), G (123.2, −282.6). `zd = 20.05` is hard-coded in `facades.py` ("(2) Mall door").
- **Evidence:** DEM 18.93 at the wall and 18.95 / 18.90 / 18.84 at 1 / 2 / 3 m out. DSM 19.06 at 2 m and 18.89 at 3 m, so the walk is really at ~18.9.
  `sv_mall_sw` shows the door sill above the belt course, with no steps under it.
- **Fix:** derive `zd` from the ground: `max(gz)` 1–3 m in front of the door + 0.12 (≈ 19.07). Extend the stone surround down to it.
  Keep the belt course where it is, or break it around the door. If the 2017 pano shows steps, add a 0.9 m landing instead and
  steps down to 18.9. Verify the result with a street camera at (45.6, −309, 20.5) looking north.

**2. SE re-entrant "terrace" is a 2 m blank concrete block. In reality it is a planted bed at walk level.**
- **Where:** `M_SETerrace`, G u 169.8–189.5, v −269.2…−264.75, top 22.1. World bb x 94.1–114.3, y −309.2…−299.7.
- **Evidence:** the Nov 2017 pano from the Mall SE shows shrubs, a spruce, a small tree and a white sphere sculpture on a lawn/bed
  at about walk level, with no wall. `classify_cells.py` classes the cells around it as shrub/low canopy, and the 22.1 "deck" is that canopy.
  `sv_mall_se` and `obl000` show the block hiding the base of the mid wing's E face and the bar's S face.
- **Fix:** either delete `M_SETerrace`, re-run the massing so the wall faces behind it get their plinth and bottom windows, and leave the
  planting to the landscape pass, or make it a ≤ 0.45 m kerbed planter at local DEM + 0.45 with `MAT_GreenRoof` on top.
  Re-run `verify`: the waiver already covers the shrub cells. Note in the manifest/landscape hand-off that the bed has a sculpture and
  a spruce at about (106, −306).

**3. East entrance pavilion composition is wrong: the arch is one storey too short and there are no steps.**
- **Where:**
  - `FAC_East_Entrance`, `SIGN_1`, `FAC_EastBlock_CrossGable_E_W7_0` and `_W8_0` (the 2 rows of paired windows in the gable)
  - the `AVOID` entry for (`M_EastBlock_CrossGable`, E)
  - entrance centre world (135.29, −300.91), `g_e = 21.5`
- **Evidence (Street View, Jun 2013, h 255, frontal):**
  - The round arch rises from the landing to about the second-floor sill line, roughly 6 m: tall glazed doors under a tall fanlight with radial
    mullions, set in a deep stone surround with a keystone.
  - The entrance is reached by a **full-width flight of ~5 risers** with three handrails. The walk in front is ~0.9 m lower.
  - Above the arch is **one row of 5 single windows** in the gable top, then a round medallion/oculus in the pediment.
  - The flanking bays of the pavilion have single windows, not pairs.
  - A small blue plaque sits right (north) of the arch, at about door-head height.
- **Model:**
  - arch spring `g_e + 2.6`, R 1.5 (crown 4.1 m above the landing)
  - landing 2.2 m deep at `g_e + 0.12` with no steps (DEM 21.27 / 20.94 / 20.54 at 3 / 4 / 6 m out)
  - gable rows W7/W8 = 2 × 2 paired windows
- **Fix:**
  - Arch: `R ≈ 1.7`, spring ≈ `g_e + 4.3` (crown ≈ `g_e + 6.0`). Door leaf to `g_e + 2.7`, transom bar there, fanlight glass above.
  - `AVOID` on the gable: grow it to cover u ± 2.6, z ≤ `g_e + 6.8`.
  - Replace W7/W8 in the gable with a single row of 5 single lights (1950-style module) at the top floor, plus a 1.2 m round stone medallion centred in the pediment.
  - Add 5 steps (0.18 × 0.35 m) from the landing edge down to ≈ 20.6, full pavilion width, with rails in `_DETAIL`.
  - Keep `SIGN_1` on the north side of the arch at about `g_e + 2.0`.

### MEDIUM

**4. Infill north door is partly buried.**
- **Where:** `FAC_Infill_N_Windows` door bay, world (90.56, −249.59).
- **Evidence:**
  - The door floor/landing top is `g0 + 0.25 = −0.11`, where `g0` is the median grade of the whole face.
  - The DEM is 0.36 at the wall and 0.04 / −0.27 at 1 / 2 m out, so the landing is 0.15–0.47 m under the ground.
  - In `sv_north` only the top ~1 m of the door shows above the terrain.
  - NOTES §7 says the 2023 pano shows "a door up steps".
- **Fix:** put the door floor at `max(gz)` 0–1.5 m in front of the door bay + 0.15 (≈ 0.5), with the landing there and the 2 side steps
  stepping down toward the lower ground east of it (they already step sideways). Check with `sv_north` (eye at G (150, −196)).

**5. ≈2.8k triangles of window bays are inside the massing, and some bays poke out between the 1950 wing roofs and the bar walls.**
- **Where:** the object list under "Glass occlusion" above. Examples:
  - `FAC_BarWest_S_W6_0` glass at (40.13, −285.72, 26.38), inside `M_BarWest`
  - `FAC_BarEast_S_W8_0` at (78.35, −295.99, 33.8), facing the `M_SMidWing` roof 0.43 m away
  - in `jn_mid` (eye G (157, −292, 46)) the tops of BarEast S bays show just above the mid wing's crest at u ≈ 158–163
- **Cause:** `profile()` probes `cover()` at `fr.g(u, 0.3)`, i.e. 0.3 m outside the **inset** body face. On an inset side
  (`OVH = 0.75`), a neighbouring block that starts at the eave line is 0.45 m further out and is missed:
  - the 1950 wings start at v −265.95
  - the slot decks start at u 146.4
  - the infill starts at u 139.75 and 159.7

  The pocket-fill then encloses the bays.
- **Fix:** in `profile()`, probe at `0.3 + (OVH if inset else 0)`, or test `cover()` at both 0.3 and OVH + 0.3 and take the max. Re-run.
  This drops ~2.8k tris and removes the clipped bay tops. Re-check `stats` (the collider is unaffected because the windows are `cm_collide = 0`).

**6. Forecourt Mall wall is the wrong material and too blank.**
- **Where:** the Mall-edge wall of the forecourt (`FAC_Forecourt_Parapets` / `M_Forecourt` edge), G v −284.6…−281.2, u 126.8–148.2, top 20.45,
  `MAT_Concrete`.
- **Evidence:** the Jun 2013 pano shows a **buff-brick** retaining wall with a **cast-stone coping**, small vent grilles and a lawn running up to it.
  `sv_fore` / `sv_slot` read it as a 1.4 m grey slab.
- **Fix:** use `MAT_BuffBrick` for the wall faces and a 0.1 m `MAT_CastStone` coping (top 20.45 unchanged, so the verify cells do not move).

### LOW

**7. Bar-west chimney is oversized and offset. Two bar-east chimneys are missing.**
- **Where:** `M_BarWest_Chimney`, bb x 68.8–71.04, y −274.27…−271.61, top 41.2.
- **Evidence:**
  - Raw points give ≈1.0 × 1.3 m at (70.7, −272.75), top 41.3–41.56. The DSM cells over the model's west half read 36.8–37.6.
  - Missing stacks (raw points, both visible in the Google 3D h345 views):

    | Centre | Size | Top |
    |---|---|---|
    | (91.9, −278.5) | ≈1.0 × 1.1 m | 43.17 |
    | (108.4, −283.0) | ≈0.9 × 1.0 m | 43.26 |
- **Fix:**
  - Shrink and move the existing stack to a 1.0 × 1.3 m rectangle centred (70.7, −272.75), top 41.45.
  - Add `M_BarEast_ChimneyW` and `M_BarEast_ChimneyE` at the centres above, from the bar-east roof up to 43.15 / 43.2, `MAT_BuffBrick`.
    Use DSM-cell-sized boxes or larger so that verify sees them.

**8. The 1950 wings' low-hip plateaus have no seam ribs.**
- **Where:** `M_SWWing` and `M_SMidWing` tops (slope 0.09–0.10), and the matching gap in `ROOF_SeamRibs`.
- **Evidence:** `jn_mid` and `jn_sw` show flat grey plateaus between ribbed margins. In the Google 3D at h345 the seams run up to the crests.
- **Fix:** extend `rib_seg` to planes with |slope| ≥ 0.05, about +600 tris in `_DETAIL`.

**9. Mid-wing elevations simplified.**
- **Where:** `FAC_SMidWing_S_W7_0` and `FAC_SMidWing_W_W5_0` / `_W6_0`.
- **Evidence:**
  - **Nov 2017 pano (S face):** the top floor has blank recessed panels, not windows.
  - **Jun 2013 pano (W face, toward the forecourt):**
    - tall multi-light windows on the forecourt-level floor
    - a large dark louvre panel high on the face
    - an exterior steel fire stair
    - terra-cotta ornament panels under the cornice
- **Fix:**
  - **S face:** replace the W7 row with recessed `MAT_CastStone` panels.
  - **W face:** use a taller 3 × 3-light module on the forecourt-level row, add one `louvre_band` panel. The fire stair is optional (DETAIL, no collide).

**10. Bottom window rows cut by the terrain.**
- **Where:** the `FAC_BarEast_S_W4_0` run (x 77.6–92.7, z 17.03–19.74) in `sv_mall_se`, and the NEFlat/EastBlock E bottom rows in `sv_east`.
- **Cause:** `span_ok` uses the ground 0.3 m from the wall, which is lower than the terrain 1–2 m out.
- **Fix:** take `lo` as the max of `gz` at 0.3, 1.0 and 2.0 m out.

**11. Slot arch: check the glazing.**
- **Where:** `M_Slot_Bridge` arch spandrels and `FAC_Slot_ArchRing`.
- **Evidence:** in the Jun 2013 pano the arch at the north end of the forecourt reads as **glazed**: an arched multi-light window at
  forecourt level, under the bridge. The model leaves it as an open passage onto `M_Slot_Passage`.
- **Fix:** look again at a Mall pano on the slot axis. If it is glazed, fill the arch with `MAT_Glass` + `MAT_WindowFrameGreen`
  mullions (as in the east fanlight) and drop the passage ramp.

## Not defects (checked)

- Rooftop units (`ROOF_MechUnits`, 125 boxes) all sit 0.05 m into their roofs. None float or bury.
- `SIGN_1` is a 10-tri box with `text = "Doherty Hall"`. A plaque does exist right of the east arch (2013 pano), so the position is no longer only assumed.
- Glass naming, the shadow/collider budgets and the material vocabulary pass `hero.mjs stats`.

## Fixes after review

Export pass, 2026-12-02. Every fix is scripted in `src/massing.py` + `src/facades.py`; rebuild with
`blender -b blender/doherty_hall.blend --python src/massing.py --python src/facades.py` (both re-runnable).

| # | Defect | Fix | Result |
|---|---|---|---|
| 1 | Mall door floats 1.1 m | `zd` = max DEM 1–3 m in front + 0.12; stone surround extended down; cast-stone threshold slab; belt course and plinth break around the door (`BAND_GAPS`) | sill **19.08** (was 20.05) |
| 2 | SE "terrace" block | `M_SETerrace` deleted from `BLOCKS`; the faces behind now get plinth and bottom rows (BarEast S 8 bays, EastMiddle S 3). Planting left to the landscape pass (manifest note: bed, spruce, sphere sculpture near world (106, −306)) | 29 more shrub cells lidar-only (waiver updated) |
| 3 | East entrance pavilion | arch R 1.7, spring g_e + 4.3 (25.8), crown 27.5, deeper surround with imposts and keystone; 4 tall glazed door leaves to g_e + 2.7, transom bar, tall fanlight with muntins and radial bars; whole gable face kept off the window grid; one top row of 5 single lights (sill 33.15) + 1.2 m stone medallion (centre 36.95) in the pediment; landing 2.4 m + 5 risers 0.18 × 0.35 to 20.64, full width ± 3 m (`FAC_East_Steps`, collides); 3 handrails in `_DETAIL`; `SIGN_1` north of the arch at g_e + 1.7…2.3 | the lower treads sit up to ~0.2 m under the smoothed DEM (21.0–21.2 at 3–4 m out); the walk at 20.6 is reached at ~6 m |
| 4 | Infill door buried | door floor = max DEM 0–1.5 m in front + 0.15 = **0.51**; landing there; 6 side steps (0.15 rise, 0.3 tread) down to −0.36 on the **west** side, which is where the DEM is lower (the review said east; the DEM falls west here) (`FAC_Infill_N_DoorSteps`, collides) | |
| 5 | ~2.8k hidden window tris | `profile()` probes `cover()` at 0.3 m **and** OVH + 0.3 m on inset sides | glass-occlusion re-test: **0 of 601** glass faces inside a massing solid (was 116 of 800) |
| 6 | Forecourt Mall wall | `MAT_BuffBrick` faces to 20.35 + 0.10 `MAT_CastStone` coping (top 20.45 unchanged) + 4 small louvre vent grilles (`FAC_Forecourt_WallVents`, DETAIL) | verify cells unchanged |
| 7 | Chimneys | `M_BarWest_Chimney` 1.0 × 1.3 m at world (70.7, −272.75), top 41.45; new `M_BarEast_ChimneyW` (91.85, −278.45) top 43.15 and `M_BarEast_ChimneyE` (108.35, −283.0) top 43.2. The stacks start inside the roof body (`ZBOT`), so none shows below an inset eave. (The review's G coordinates for the two new stacks were slightly off; the world coordinates are used.) | |
| 8 | Plateau ribs | rib threshold \|slope\| ≥ 0.05 | 1145 ribs (was 1032) |
| 9 | Mid-wing elevations | `ROWSPEC`: S face row 7 = recessed cast-stone panels (`panel` module); W face row 5 = tall 3 × 3-light module (sill floor + 0.45, 3.0 m); row 7 first bay from the north = louvre panel. Fire stair not modelled | |
| 10 | Terrain-cut bottom rows | `lo` = max DEM 0.3 / 1.0 / 2.0 m out (`ground_out`); plinth runs from the wall-foot DEM − 0.4 to the outer ground + 0.75 | |
| 11 | Slot arch glazing | **not changed**: the NOTES' Nov 2017 pano read it as an open archway and no new slot-axis pano was checked in this pass. Still open | |

Lidar check after the fixes (`hero.mjs verify --accept-iou`):

| Metric | Review | After fixes |
|---|---|---|
| roof_residual_median_abs | 0.116 | **0.115** |
| roof_residual_p95_abs | 0.348 | **0.348** |
| iou_lidar_tolerant | 0.8844 | **0.8775** (the terrace's shrub cells are now lidar-only) |
| cells model-only > 1 m | 0 | **0** |
| model_max_z / dsm_max | 47.79 / 47.84 | 47.79 / 47.84 |

`src/classify_cells.py`: 783 lidar-only = 99 Wean + 530 tree + 154 "solid" (of these, 35 are shrub canopy in the former terrace area,
u 165–192, v −272…−262). The masked IoU is 0.8913 with neighbours masked and **0.9733** with neighbours and trees masked. Waiver:
"Wean Hall abuts the west face (99 cells) + Mall/north/east tree canopy (530) + shrub/spruce canopy over the walk-level planted bed at
the SE re-entrant corner (Street View Nov 2017) + Wean-side low structures and sparse north crowns fill the 6 m buffer;
neighbour+tree-masked tolerant IoU 0.973; 0 model-only cells (src/classify_cells.py)".

Budgets (`hero.mjs stats`): **28,353 tris** (was 32,832), 21 materials (new `MAT_RailSteel` in use), SHADOW 1048 / 3000,
COLLIDER 7695 / 8000 (no collapse decimation), glass naming ok, `SIGN_1` ok. Pack (`--glass-id`): 774.5 kB, 8 meshes,
20 primitives, 28,343 tris, `"ok": true`.

Visual check (WORKBENCH, render lock held): east entrance frontal + oblique, Mall door at (45.6, −309, 20.5), SE corner, infill
north door, mid wing W face over the forecourt, chimney obliques, south overview.
