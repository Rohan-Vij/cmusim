# Roberts Engineering Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I did not build this model and changed nothing in it. I opened `blender/roberts_hall.blend`
(saved 04:55 by `src/facades.py`) read-only in background Blender and never saved it. No other Blender process had
the file open. All probes and renders ran from scratch scripts outside the repo. verify and stats wrote their JSON to
scratch, so `hero/*.json` is unchanged. Frame: X = east, Y = north, Z = NAVD88 − 272 m. Building grid G as in
NOTES.md (TH = −15.5°, `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`). Coordinates below are G (u, v) unless
marked world.

## State of the model

Both passes are finished and NOTES.md covers them. `ROBERTS_HALL` contains:

| Collection | Content |
|---|---|
| `_MASSING` | 16 volumes, 348 tris. All closed (0 non-manifold edges), positive volume. |
| `_FACADE_WEST/_NORTH/_SOUTH/_EAST/_ROTUNDA` | Facade skins |
| `_ROOFS` | Roof pieces |
| `_WINDOW_DETAIL`, `_ROOF_DETAIL` | Detail meshes, both `cm_collide = 0` |

Total: 106 meshes, 10,578 tris, 15 materials, no `SIGN_*`.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.09 m, p95 0.49 m, bias −0.09, 0 model-only cells. West wall at u −79.6 sits on the outermost wall returns (u −79.5, z 3.5–7.1, at v −285 / −300 / −330). The set-back face at −74.6 matches the 7.8→10.7 break at −74.5..−74.25. The terrace (7.80–7.83) and the 10.75 eave are exact. The IoU miss is all neighbour, tree or low cells (see below). |
| Massing | 4 | Bar, set-back storey, two-slope roof with ridge band, cross wing, rotunda, pavilions and north link all match the lidar and the Google 3D obliques. The V-prow frame is the wrong shape (defect 2). The atrium eaves sit 0.45 m low (defect 5). |
| West (hollow) front | 4 | Street View (S Neville St, Mar 2025) and the 3D west obliques confirm: 7 bays, the framed top row of 3 windows with terracotta piers, 3-window lower rows with a centre strip and light spandrels, the cornice at the terrace, ribbon windows on the set-back storey. The rotunda drum is glazed too high and its solid band is too thin (defect 3). |
| North / south ends, pavilions | 3 | Prow pavilions, coping, stair-window columns and brick returns are plausible and fit the lidar. The rooftop units are one box each, but imagery shows two round units on each pavilion (defect 8). The only door is a guess and NOTES mis-describes where it is (defect 7). |
| East (light well), cross wing, link | 3 | The geometry fits the lidar and abuts Hamerschlag's massing exactly: tower face U_HAM −50.6, wing face −49.0, tower v −320.4..−299.95 enclosing the cross wing v −316.4..−304.6. No imagery reaches the light-well walls, so the window rhythm there is unverified. |
| Roofs | 3 | The atrium gable with its mullion grid, the standing seams, the brown terrace, the brown 10.75 strip and the brown rotunda roof all match the top-down and oblique imagery. The **ridge band is grey but is clearly brown** in imagery (defect 1). The prow frame reads as an opaque box (defect 2). The ridge band z-fights with the cross block (defect 6). |
| Ground contact | 4 | Horizontal ray casts at DEM + 0.15 and + 1.0 hit facade skin on every sample: west face (103 samples), body N/S ends, light-well face. On the pavilions they hit skin or same-brick massing. Door sill −6.99 against DEM −6.88. One pavilion window is 0.12 m below grade (defect 10). |
| Model quality (web) | 4 | 10,578 visual tris (budget 60k), 15 shared material names, glass naming clean, SHADOW 348/3000, COLLIDER 7,281/8,000 (tight, defect 11). There is a large coplanar overlap at 12.85 (defect 6) and a few small same-material ones (defect 9). No flipped normals were found on the facades. |

## Lidar metrics

I re-ran `hero.py verify` and `stats` (scratch JSON). Both are identical to `hero/verify.json` / `hero/stats.json`
and to the NOTES facade table.

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.090 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.493 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.8445** | ≥ 0.97 ✘, gate 0.95 ✘: **needs the waiver** |
| iou_lidar / iou_osm | 0.7761 / 0.7953 | |
| cells lidar-only / model-only > 1 m | 382 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max_in_footprint | 17.23 / 34.22 | The 34.2 is the Hamerschlag tower inside the buffer. |

**IoU waiver: I endorse it.** I spot-checked verify's `lidar_only_sample_xy`:
- world (−127, −285) = G (−46.2, −308.6), (−130, −291) = (−47.5, −315.2), (−126, −282) = (−46.1, −305.4) and
  (−125, −277) = (−46.4, −300.3) are Hamerschlag's tower base. They lie east of U_HAM −50.6, inside its tower
  v −320.4..−299.95.
- (−124, −260) = (−50.0, −283.7) is the foot and ledge of Hamerschlag's north-wing west wall, 1 m west of
  U_WW −49.0. classify_cells puts it in the Hamerschlag class (u > −51).
- (−172, −315) = (−81.6, −349.5) and (−163, −283) = (−81.4, −316.3) are hollow-side canopy and the service strip west
  of the west face. There are no wall returns beyond u −79.5 in the uprof probes.
- (−154, −245) = (−82.9, −277.2) is canopy NW of the north end.

None of these is missing Roberts structure. `src/classify_cells.py` gives a masked IoU of 0.994.

**Worst roof cells.** The top two, world (−146, −278) and (−146, −279) = G (−66.4, −306.9), are the prow-frame /
atrium-eave corner: model 13.0–13.4 against DSM 14.1–14.3. The next group are all on the atrium's north eave line
v ≈ −306.5, at world (−141, −279), (−142, −279), (−138, −280), (−135, −281), (−134, −281): model 12.9–13.0 against
DSM 13.54–13.63 (defect 5). The rest are 1-cell smears on the ridge-band step edges (DSM 12.9–13.0 against slope 12.25).

`hero.py stats`: ok (numbers as in the scorecard).

## Defects (priority order)

No high-severity defects. The model is ready for export once the mediums are fixed or consciously deferred.

### Medium

1. **Ridge band is grey; imagery shows it brown.**
   - `M_Body`'s flat top at 12.85 (u −65.9..−62.9, v −345.3..−275.4) is `MAT_MetalRoof`.
   - The Google top-down and the NW / W obliques show this sequence from west to east: terrace, brown 10.75 strip, grey
     west slope, **brown ridge band**, grey east slope.
   - NOTES' "light strip, not glazing" is right that it isn't glass, but it is wrong about the colour. In the model's
     top render the band is the lightest strip on the roof, the opposite of the real one.
   - Fix in `facades.py`, in the `body.polygons` loop (around line 292): also set `i_brown` on faces with
     `p.normal.z > 0.99` and every vertex z within 0.02 of `Z_RIDGE` (12.85). Do defect 6 at the same time, or the
     cross-block z-fight becomes brown on grey.
2. **V-prow frame is a solid flat-topped box; the real one is thin sloped blades.**
   - `M_ProwFrameN/S` (massing.py L266–271) are 0.9 m wide, `MAT_MetalPanel` prisms running from Z_AT0 12.6 to a flat
     15.5. From the west they read as one opaque light-grey block standing 1.35 m above the prow glass. See the
     lane's own `renders/rotunda.png`, and scratch obl_W.
   - The lidar shows the frame **sloping**:
     - uprof v −311..−310: u −73 p50 15.30 / max 15.97, u −72 max 15.76;
     - vprof u −72..−67: max 15.86 at v −310 (near the tip), falling to 14.53 at v −307 and 14.48 at v −314 (near
       the eave ends at u −66.8).
   - The 3D obliques from W and NW show white V edges over the glass, not a box.
   - Fix in `massing.py`: build each arm as a sloped blade about 0.35 m wide. The top runs from **16.0 at the tip**
     (U_TIP −73.2, V_AT_R −310.5) down to **14.5 at (U_AT_W −66.8, V_AT_N / V_AT_S)**, the bottom stays at the prow
     glass (14.15 / Z_AT0), and the material is `MAT_WhiteMetal`.
   - This also fixes the worst verify cells at world (−146, −278 / −279).
3. **Rotunda drum glazed too high; solid band too thin.**
   - `facades.py` L492: `zg1 = Z_ROT − 0.65` = 12.20. That gives glass from 8.26 to 12.20 and a white band only from
     12.20 to 12.95.
   - In the 3D obliques (W, NW) the drum shows a window band from the terrace up to about two-thirds of its height,
     under a deep solid light band of about 1.2–1.5 m. Street View agrees, with a thinner-looking band at that
     distance.
   - Fix: `zg1 ≈ 11.5`, keeping the `MAT_WhiteMetal` band from `zg1` to `Z_ROT + 0.10`. Optionally make the band
     `MAT_CastStone`.
4. **Export must carry the IoU waiver.** `hero.mjs verify roberts_hall` fails the gate (reproduced: `ok: false`,
   "iou_lidar_tolerant 0.8445 (>= 0.95)"). Run verify with NOTES' suggested `--accept-iou` text (Hamerschlag west
   wall / tower base 247 cells, hollow-side canopy 90, low cells 53, masked IoU 0.994, 0 model-only cells) before
   `manifest`.

### Low

5. **Atrium eaves 0.45 m low.**
   - The model gable is 12.85 at v −306.4 / −314.6 and 14.30 at −310.5, a slope of 0.354.
   - The lidar is 14.31 at −310.5, 13.95 at −309.0, 13.48 at −307.0 and 13.43 at −314.0: a slope of 0.24, which
     reaches ≈ 13.3 at the eave lines, with a curb or upstand down to the 12.85 roof. These cells are the next-worst
     in verify.
   - Fix in `massing.py` L260: section `(V_AT_N, Z_AT0) → (V_AT_N, 13.30) → (V_AT_R, 14.30) → (V_AT_S, 13.30) →
     (V_AT_S, Z_AT0)`.
   - Make the 0.45 m upstand faces opaque (e.g. `MAT_WhiteMetal` or `MAT_MetalPanel`) and shift the eave purlins in
     `F_World_atrium` to match.
6. **Coplanar roofs at 12.85: `M_CrossBlock` top vs `M_Body` ridge band.**
   - Both tops are exactly at 12.85 over u −65.9..−62.9, v −316.3..−304.8. `MAT_RoofMembrane` overlaps
     `MAT_MetalRoof` on about 34 m².
   - About 10 m² is visible outside the atrium glass, at v −316.3..−314.6 and −306.4..−304.8. The rest is under the
     atrium.
   - Today the two greys (0.62 against 0.60) hide the flicker. After defect 1 it is brown on grey.
   - Fix: delete or skip the ridge-band top faces inside the cross-block v range, or raise the `M_CrossBlock` top to
     12.87 (lidar there is 12.79–12.84, so +2 cm is harmless).
7. **Door: unconfirmed, and NOTES places it wrongly.**
   - NOTES says the bronze door pair is "near the prow tip" of the north pavilion's NW face.
   - In the model (`F_PavN4_skin` / `F_PavN4_frames`, `pavilion(... door_face=4)`, `x1 = w.L − 1.6`) it is at
     G (−65.4, −273.4), 1.4 m from the body corner (−66.2, −274.8) and 6.5 m from the tip (v −266.9).
   - Its sill at −6.99 against DEM −6.88 is fine. No imagery showed any Roberts entrance in this pass either.
   - Fix: correct NOTES and mark the door as inferred in the manifest notes, or move it to `x1 = 1.6` if the tip end
     was intended.
   - No `SIGN_` is needed until lettering is found.
8. **Pavilion rooftop units are the wrong shape.**
   - The Google top-down shows two round fan units side by side on each pavilion roof.
   - `M_PavUnitN` (u −63.1..−59.4, v −273.8..−271.8, top 16.9) and `M_PavUnitS` (u −64.2..−59.6, v −348.2..−345.3,
     top 17.2) are each one louvred box.
   - Optional fix: two 10–12-segment cylinders per pavilion inside the same footprint and heights (the lidar tops stay
     as they are). Keep the trims in `_ROOFS`.
9. **Small same-material coplanar faces** (invisible today, cheap to clean):
   - `F_W_Front_skin` end returns against `F_N_Band_skin` at (−79.45, −274.6) and against `F_S_Band_skin` at
     (−79.45, −346.9), z ≈ −3.3. Brick on brick, 6.4 m² each.
   - `F_PavS3_skin` / `F_PavS4_skin` copings at (−55.74, −344.95, 15.23).
   - `F_PavN2_frames` against `F_PavN2_skin` at (−57.83, −271.43, −0.05).
   - `F_N_Body_frames` against `F_N_Body_skin` at (−72.0, −275.33, −10.54).
   - Fix: stop the west-front end returns 1 cm short of the band skins, and offset the coping and frame ends by 1 cm.
10. **One window below grade.** `F_PavN2_skin` glass at G (−58.17, −270.94): sill −1.30 against DEM −1.18 one metre
    out. Fix: in `pavilion()`, sample the ground under the actual window rather than `xc ± 1.0` on that face, or
    raise the clearance test to `g + 0.8`.
11. **Collider headroom.** COLLIDER is at 7,281 / 8,000. Put any new geometry from these fixes (blades, cylinders,
    curbs) in `_DETAIL` collections or mark it `cm_collide = 0` where it can't be reached on foot, and re-run
    `hero.mjs stats`.
12. **Unverified (no change asked).**
    - The light-well (east) face, the cross wing's ground storey (is there a passage under it?) and the north link
      have no reachable imagery.
    - Trees still hide the west front's lowest row south of the rotunda.
    - The lidar shows a ≈ 0.15 m lip at the cornice edge (u −79.0..−78.5, 7.93–8.02) that the model finishes flush
      at 7.81. It is within tolerance.

## What I checked, and how

- **Renders** (scratch only, under the render lock, WORKBENCH): an ortho top-down plus 8 obliques at 45° steps
  (130 m out, 75 m up). I also looked at the lane's EEVEE `renders/*.png`. No gaps, holes or floating parts are
  visible. The shading is consistent, with no dark inverted faces.
- **Google 3D** (Chrome, under the lock):
  - a top-down at the rotunda;
  - an oblique from the W (heading 105) at two distances;
  - an oblique from the NW (heading 142);
  - an oblique from the N (heading 195, mostly blocked by Scott Hall).
- **Street View:** S Neville St, Mar 2025, heading 105. The 7 bays, the framed row and the rotunda glass band were
  checked there.
- Imagery was used as reference only and nothing was saved.
- **Lidar:** `src/lidar_probe.py` uprof/vprof over the west wall, the atrium and the prow.
- **Geometry audit** (bpy, read-only):
  - closedness and volume of every massing object;
  - same-plane, same-facing overlaps between different objects;
  - door and glass bottoms against the DEM one metre outward;
  - horizontal ray casts at DEM + 0.15 / + 1.0 along every facade line.
- **Neighbour fit:** I compared against `hamerschlag_hall/src/massing.py` (U_WW −49.0, TU0 −50.6, tower
  v −320.4..−299.95, north plinth to v −271.2). Roberts abuts it and does not overlap.

## Fixes after review (export pass)

All fixes are scripted in `src/massing.py` / `src/facades.py` (run `facades.py`, which re-execs the massing and saves).

| # | Defect | Fix |
|---|---|---|
| M1 | Ridge band grey | The `M_Body` flat top faces at `Z_RIDGE` 12.85 are now `MAT_RoofBrown` (facades.py body loop). |
| M2 | V-prow frame was a solid flat-topped box | `M_ProwFrameN/S` are now 0.35 m `MAT_WhiteMetal` blades standing on the prow glass (bottom 14.03). The top slopes from 16.0 at the tip (U_TIP −73.2) to 14.5 at the eave ends. |
| M3 | Rotunda drum glazed almost to the roof | Glass band 8.26 → **11.5**, with a solid `MAT_WhiteMetal` band 11.5 → 12.95 above it. |
| M4 | IoU gate | `hero.mjs verify --accept-iou` with the NOTES waiver (Hamerschlag 247 / trees 90 / low 53 cells, masked IoU 0.994). |
| L1 | Atrium eaves 0.45 m low | `Z_AT_EAVE` = 13.30. The section is (V_AT_N, 12.6) → (V_AT_N, 13.30) → (V_AT_R, 14.30) → (V_AT_S, 13.30) → (V_AT_S, 12.6). The eave faces are opaque `MAT_WhiteMetal` upstands and the gable ends stay glass. The eave purlins and rafters in `F_World_atrium` start at 13.30. |
| L2 | z-fight between the cross block and the ridge band at 12.85 | The `M_CrossBlock` top is lowered to **12.83** (lidar 12.79–12.84), so the ridge band and the rotunda roof (both brown, 12.85) sit 2 cm above it. This also removes the coplanar overlap of the cross block and the rotunda roof. |
| L3 | Door unconfirmed, NOTES wrong | The position is unchanged. NOTES now describes it correctly, and the manifest note marks it inferred. No SIGN_. |
| L4 | One box unit per pavilion | Each unit is now two 12-segment cylinders (`M_PavFanN1/N2`, `M_PavFanS1/S2`) in the same footprint at the lidar heights (16.9 / 17.2), with `MAT_MetalPanel` sides and a `MAT_Louvre` grille top. |
| L5 | West-front end returns coplanar with the band skins | The `W_Front` skin end returns are removed; the N/S band skins close the corners. The coping and frame-end overlaps (same material, world box UVs) are left as they are. |
| L6 | Pavilion window 0.12 m below grade | `pavilion()` now also tests the max grade 0.4 m out from the face. `lower_holes()` now requires the sill to be ≥ 0.3 m above the max grade at the wall face, which also dropped one west-front lowest-row window whose sill was 3 cm under the DEM. A read-only check found no glass below DEM + 0.1. |
| L7 | Collider headroom | The collider is down to 7,233 / 8,000 (the blades are thinner than the old box frames). |
| L8 | Unverified east / link faces | Left as modelled. |

Box-projected UVs (1 unit = 1 m) are re-applied to every mesh by `facades.py`.

**After the fixes**

`hero.mjs verify --accept-iou`: ok. `iou_lidar_tolerant` 0.8445 (waived), roof median 0.083 (was 0.090), p95 0.432 (was 0.493), model-only cells 0. The worst cell left is (−146, −278), a one-cell smear at the north end of the north blade (model 13.42, DSM 14.31).

`hero.mjs stats`: ok. 10,422 triangles, 15 materials, SHADOW 500 / 3000, COLLIDER 7,233 / 8,000, not collapsed.

Export and `pack --glass-id`: `public/models/roberts_hall.glb` 357.2 kB, 8 meshes / 15 primitives, 3 glazing primitives. pack.json ok.

Manifest: `data/heroes/roberts_hall.json`, hideProcedural [] (no other OSM way lies inside the footprint), 3 viewpoints, 4 sources.
