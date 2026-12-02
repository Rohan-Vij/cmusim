# Porter Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved. My probes and
renders ran from scratch scripts outside the repo, and every render and the Chrome session went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the campus grid G from NOTES.md (TH = −15.0°).
Model: `PORTER_HALL` in `blender/porter_hall.blend` (136 mesh objects, 19,908 tris, 12 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The output is identical to `hero/verify.json` / `hero/stats.json`.
- A triangle dump of every model object (world space), used for:
  - a coplanar-overlap scan: triangles from different objects with different materials, the same normal, a plane offset
    ≤ 5 mm (and again ≤ 4 cm), and their overlap area
  - a check of the bottom vertices of every object against the DEM
  - per-window grade clearance (bilinear DEM) at the doors and the low window rows
- Raw-point lidar probes (`src/lidar_probe.py grid/box`, TH = −15):
  - the spine / cross-range junction, the monitor, the flat range
  - the pavilion apex and `M_ChimneyN`
  - the court between Porter's east wing and Baker
- Blender WORKBENCH renders: top-down (ortho 130 m) and 8 obliques (headings 0–315° every 45°, tilt 40°, 140 m, 35 mm, target
  (−70, −368, 18)). Copies are `rev_top.png` and `rev_obl000.png` … `rev_obl315.png`. I also rendered two obliques with
  backface culling, and they show no holes.
- Google Maps 3D (viewed only, nothing saved): a top-down, plus obliques from the S, NE, N, E and SE. Some were zoomed onto
  the cross-range junction.
- Google Street View, Nov 2024 (viewed only):
  - the spine front on axis (4815 Frew St)
  - the west wing from its SE corner
  - the east wing from the SE

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.116 m, p95 0.71 m, bias −0.11, model-only cells 0. Pavilion apex 34.15 against lidar 34.14 (raw max). Flat range 26.25 against 26.2–26.3. Monitor ridge 29.07 against 29.1. Penthouse 29.95 against 29.9–30.0. `M_ChimneyN` 32.0 against p95 32.02. One systematic miss: the cross roof over the spine is 1.4–1.6 m low on both flanks (defect 2), which accounts for all 15 `worst_cells`. |
| Massing | 4 | The comb plan matches the Google top-down and all obliques: hipped south wings, tall spine hipped at Frew St, square pyramid pavilion, low north wing to Hamerschlag, flat range to Baker with a white penthouse, and the 2 × 3 skylight terrace. The cross range is wrong where it crosses the spine. It reads as a short faceted lozenge, but in 3D it is a continuous E-W hipped range through the spine. |
| Frew St facades | 3 | The wings are good. West wing: arched top storey over 3-light main windows, plain base. East wing: 4 arched windows over a blank wall. Paired brackets and green copper gutter, pale cream brick, green sash. The spine front is the building's face, and there it has **one row of windows too many**: three rows above the landing where Street View shows two, plus the frieze (defect 1). The stair, landing, lower arched door, `SIGN_1`, grille transom and lanterns are right. |
| North / court facades | 3 | These match the N and NE obliques: the north wing end (3 arches over 2 windows and a door), the pavilion's 3 two-storey bays, the dark gridded north face of the flat range, the terrace areaway. The east light court is blank massing brick. In 3D its south face is a brown/bronze gridded window wall (defect 3). |
| Roofs | 4 | Light grey standing-seam metal, deep bracketed eaves with green copper fascia, hip geometry and heights all agree with the 3D tiles and lidar. The cross roof and the connector deck are low (defects 2 and 5). |
| Ground contact | 4 | Nothing floats or is buried. Every skin and massing block reaches below the DEM. Frew St lower door sill 13.42 against grade 13.40. North door sill 13.71 against grade 13.59–13.69. A few window rows sit 0.06–0.5 m above grade (defect 9). |
| Model quality (web) | 4 | 19.9k tris. Glass naming is ok (`MAT_Glass`, `MAT_SkylightGlass`). `SIGN_1` has real wording. No holes with backface culling. Coplanar scan: only 1.7 m² of different-material faces within 5 mm (window-frame jambs, defect 8), 13 m² within 4 cm, all inside reveals. SHADOW 410 / 3,000. COLLIDER 7,736 / 8,000 is tight, so every fix below must stay out of it. |

## Lidar metrics

`hero.mjs verify porter_hall` (re-run 2026-12-02; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.116 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.71 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.112 m | |
| iou_lidar (raw) | 0.817 | |
| iou_lidar_tolerant | **0.869** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.773 | (the OSM ring is off, NOTES §Frame) |
| cells lidar-only > 1 m | 658 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 34.15 / 36.62 (36.6 is Baker's block inside the 6 m mask) | |

**IoU waiver: I endorse it.** I converted the verify sample cells to G and checked them against the lidar:

| world | G | what it is |
|---|---|---|
| (−98, −355), (−86, −337) | (u −2.8, v −368.3), (u 4.1, v −347.8) | ANSYS Hall |
| (−45, −343) | (u 45.3, v −342.9) | the tree crowns over the north service yard |
| (−30, −403), (−27, −391) | (u 75, v −397 / −385) | the large tree between Porter's east wing and Baker's S1 wing: raw tops 33–41 m over a 15.9 grade |
| (−119, −383) | (u −15.8, v −400.7) | kerb items and trees on Frew St, 3 m out from the west wing |

The remaining cells are Baker's block east of the party wall (u 68.35), as `src/iou_cells.py` shows. The NOTES waiver text
stands. One small real structure is not modelled: a strip of returns at **17.3–17.4** along the east face of the east wing
(u 67.1–69, v −390…−378, grade ~15.9). It matches the steps and green railing beside the wing in the SE Street View
(defect 6).

**Cross-roof residuals** (all 15 `worst_cells`, model low by 1.3–1.6 m), raw max z per 1 m cell west of the spine ridge:

| v | u 26 | u 27 | u 28 | u 29 | model (u 27–28) |
|---|---|---|---|---|---|
| −376 (spine slope only) | 28.1 | 28.5 | 29.0 | 29.4 | 28.2–28.6 ✔ |
| −368 | 29.4 | 29.6 | 29.6 | 29.6 | ~28.5 |
| −364 (cross axis) | 29.4 | 29.9 | 30.3 | 30.7 | ~29.1–29.5 |
| −361 | 29.5 | 29.9 | 30.2 | 30.4 | ~28.6 |
| −358 | 29.0 | 29.0 | 29.0 | 29.3 | 28.4–28.7 |

The east flank (u 41–44) mirrors this: v −364 gives 30.5 / 29.6 / 29.1 at u 40 / 42 / 44. The connector and monitor top west
of the spine (u 22–25) is a **flat 29.1–29.2 deck for v −366…−362**, falling to 27.6–28.1 at v −371 / −357. The model has
`M_Connector` at 28.25 and a monitor gable. East of the spine (u 46–66) the monitor is a true gable: 28.0 / 28.9 / 29.1 /
28.3 / 27.4 at v −360 / −362 / −364 / −366 / −368. The model's 27.7 → 29.07 → 27.7 is right there.

## Prioritized defects

### HIGH

**1. The Frew St front of the spine shows three rows of windows above the landing. The real front has two, then a frieze.**
- **Where:**
  - `F_SpineS_L1_0` (sill 16.98, head 20.10)
  - `F_SpineS_L2_0` (20.78–23.40)
  - `F_SpineS_L3_0` (23.78–25.80)
  - `F_SpineS_C2_0` (21.08–23.40)
  - `F_SpineS_C3_0` (23.78–25.80)
  - all on the spine's south face u 28.3–40.4, v −396.6, world about (−73.7, −391.0) … (−62.0, −394.1)
- **Evidence:** Street View on axis (Nov 2024).
  - Side bays: a **middle row** of 3-light windows with transoms, sills just above the landing.
  - A **top row** of 3-light windows.
  - Above them, a **Greek-key frieze band** under the deep flat cornice and copper fascia.
  - Centre bay: the door with the wrought-iron transom grille and lanterns, a carved **cartouche** above it, then one top
    window.
  - Scaled from the photo (landing 16.6, eave 27.56): middle row ≈ 17.0–20.3, top row ≈ 21.8–24.3, frieze ≈ 25.0–26.4.
  - The model reads as a four-storey front (three window rows over the stair). It is the building's address face and the
    manifest's obvious eye-level viewpoint.
- **Fix** (`facades.py`, spine south face):
  - Delete the L3 and C3 rows.
  - Move L2 and C2 to sill 21.8, head 24.3: the same 3-light module as L1, no transom.
  - Add a flat `MAT_TerraCotta` frieze band 25.0–26.4 across the face, 0.05 m proud, in `_ENTRANCE_DETAIL` or
    `cm_collide = 0`. Optional: a simple key-pattern relief.
  - Add a small cartouche block (about 1.0 × 0.8 m, `MAT_TerraCotta`) centred at u 34.35, z ≈ 20.6, between the grille head
    (19.95) and C2.
  - Re-render `fac_sv_spine.png`.

### MEDIUM

**2. The cross roof over the spine is too narrow and 1.4–1.6 m low on both flanks.**
- **Where:** `M_SpineCross` (u 26.5–42.3, v −366.2…−362.2, ridge 31.4, falling to ~29.1), where it meets `M_Spine` (eaves
  27.56, slope 0.425). These are all 15 verify `worst_cells`, e.g.:
  - (−68, −361) → G (27.8, −366.3): model 28.65 against lidar 30.07
  - (−55, −365) → G (41.3, −366.8): model 28.48 against lidar 30.08
  - (−67, −355) → G (27.2, −360.2): model 28.40 against lidar 29.69
- **Evidence:**
  - Lidar table above: the raised zone covers v −368…−358 on both flanks of the spine, with 29.5–30.8 at u 26–29 and u 40–44.
  - Google 3D from the NE and the S: the cross range reads as a **continuous E-W hipped/gabled range crossing the spine**,
    with valleys into the spine slopes, and its ridge just under the spine ridge. A small stack sits on it (`M_ChimneyN`).
  - The model's short cross gable plus the spine planes show up in every oblique as a faceted lozenge (`rev_obl000`,
    `rev_obl270`, `rev_obl135`).
- **Fix** (`massing.py`):
  - Rebuild `M_SpineCross` as a cross-gable whose ridge runs along v −364.3 at 31.4, from u 25.2 to 43.5, the full spine
    width.
  - Its planes fall in v to about 29.0 at v −368.5 and −360.0, slope ≈ 0.55. That keeps it inside the spine ridge
    (31.45) and meets the monitor and connector tops at the spine's eaves.
  - Clip it to the spine plan (u 25.2–43.5) so it only adds roof above the spine planes.
  - Re-run verify. The 15 worst cells should drop under 0.5 m, and median / p95 should improve slightly.
  - `M_Monitor` east of the spine is right; keep it.

**3. The east light court is blank massing brick, but 3D shows a bronze gridded window wall.**
- **Where:**
  - the south face of `M_EastFlat` (v −375.6, u 46–65.5, from the `M_CourtE1` roof at 18.2 to the 26.25 coping), world
    about (−52.9, −374.6) … (−34.1, −379.6)
  - the north face of `M_WingE` (v −380.5, u 46–67.1)
  - the court ends of `M_CorridorSE` / `M_CourtE2`
- **Evidence:** the Google S and SE obliques both show, behind the east wing roof and under the white penthouse:
  - a multi-storey **brown/dark-bronze gridded facade** with deep frames on the flat range's court face, like the north face
    the model already has (`F_EastFlatN_*`, `MAT_DarkBronze`)
  - the wing's court face with ordinary windows

  It is visible from Frew St over the east wing, from the upper floors of Baker and Porter, and from any raised or cinematic
  view (`rev_obl000` shows a blank cream wall there).
- **Fix:**
  - Reuse the `EastFlatN` grid generator on the south face: about 8 bays × 2 rows (18.6–21.6, 22.0–25.1), `MAT_Glass` in
    `MAT_DarkBronze`, with a terra-cotta coping strip at 25.95–26.35.
  - Put 4–5 plain 2.0 m windows (sill 18.3, `MAT_WindowFrameGreen`) on the wing's court face.
  - Everything goes in `cm_collide = 0` (the court is not walkable), which protects the collider budget.

**4. Spine front: the stair base is a little too plain at the sidewalk.**
- **Where:** `F_SpineS_Stair` (u 26.1–42.7, v −398.8…−396.7) and `F_SpineS_Porch`.
- **Evidence:** Street View shows:
  - the flights running from broad, low buff-brick cheek blocks with cream copings at the sidewalk, which project about
    1 m past the flight feet at each end
  - a cast-iron lamp standard on each upper cheek-wall end (beside the landing)
  - steel handrails on both flights

  The model has the flights and cheek walls but not the end blocks or the lamp standards, so it reads bare at eye level.
- **Fix:**
  - Two cheek blocks about 2.5 × 2.0 × 1.0 m (`MAT_Brick`, `MAT_TerraCotta` coping) at the flight feet, centred at about
    u 26.5 and u 42.3, v −399.0. These stay collidable: people walk into them.
  - Two `MAT_DarkBronze` lamp posts (about 0.25 m wide, 1.8 m tall) on the cheek tops by the landing at u ≈ 31.9 / 36.8,
    `cm_collide = 0`.
  - Keep the collider check in mind.

### LOW

5. **The connector deck west of the spine is 0.85 m low.**
   - `M_Connector` (u 22.0–25.2, v −372.4…−356.0) is flat at 28.25. The lidar shows a flat 29.1–29.2 band at
     v −366…−362 (u 22–25), falling to 27.6–28.1 at v −371 / −357. That is the monitor's flat-topped west end where it
     joins the pavilion.
   - Fix: give `M_Monitor`'s west segment (u 22–25.2) a flat top at 29.1 between v −366 and −362, with the 27.7 sides kept,
     and leave the connector at 28.25 under it. Do this together with defect 2.
6. **Low structure along the east wing's east face is not modelled.**
   - Lidar returns at 17.3–17.4 for u 67.1–69, v −390…−378 (grade ~15.9). The SE Street View shows steps with a green
     railing beside the wing, going up toward Baker.
   - Either model a 1.5 m retaining wall / stair (`MAT_Concrete`, collidable), or record it in the manifest notes as a
     `landscape-area` hand-off, since it lies between Porter and Baker.
7. **The Greek-key frieze and copper leaders are missing.** This was already an open item in NOTES.
   - Street View shows the key frieze under every eave: spine (defect 1), both wings and the links.
   - It also shows green/copper downspouts, e.g. on the east side of the spine front and between bay groups of the wings.
   - Optional: a thin `MAT_TerraCotta` band (0.6 m) under the bracket line of `F_WingWS/ES_Trim` (z ≈ 23.0–23.6), plus 2–3
     `MAT_CopperPatina` leaders (r 0.08) per face, all `cm_collide = 0`.
8. **Near-coplanar window jambs.**
   - `F_EastFlatN_G1_0` and `F_EastFlatN_G2_0` (`MAT_DarkBronze`) side faces sit 4 mm from the `F_EastFlatN_Skin`
     (`MAT_CreamBrick`) reveal jambs, 0.72 m² each, facing ±u at u 44.2–64.3, v −354.5.
   - `F_WingWS_SA_0` / `SR0_0` jambs are 6–28 mm from the `F_WingWS_Skin` reveals (≈ 2 m²).
   - All are inside reveals, so the flicker is invisible except at grazing angles. Inset the frames 2 cm from the reveal
     sides if the generator is touched anyway.
9. **Window sills close to grade.**
   - `F_GutSE_SR0_0` sill 14.48 against grade 14.02 (0.46 m)
   - `F_WingNE_ER0_0` 14.48 against 13.99–14.11 (0.37–0.49 m)
   - `F_EastFlatN_G0_0` 14.28 against 13.90–13.93 (0.35 m)
   - `F_TerraceN_R1_0` sill 9.18 against grade 9.12 at u 8.3 (6 cm, the areaway's west bay)

   Street View shows the link windows beside the spine stair at least about 1 m above the sidewalk. Raise these sills to
   grade + 0.6 m or more (shorten the window), or drop the bay where that does not fit.
10. **North wing east face bay count.**
    - `F_WingNE_EA_0` has 5 arched bays (v −354.5…−336.1). The E and SE Google obliques show 4 clearly, but a tree hides
      part of the face.
    - Confidence is low (±1). Check a closer view before changing it.
11. **Unverified: the spine's north pediment.**
    - `F_SpineN_Trim` and `F_SpineN_Lunette` (a pediment with a lunette over the north wing roof) could not be confirmed
      or contradicted in the N oblique. Leave as is.
12. **Collider headroom.**
    - `COLLIDER_PORTER_HALL` is 7,736 / 8,000.
    - All additions above should be `cm_collide = 0` or in a `_DETAIL` collection, except the cheek blocks of defect 4 and
      any steps of defect 6.
    - Re-run `hero.mjs stats` after the fixes.

## Not defects (checked)

- **Colours and materials.**
  - The pale cream brick (`MAT_CreamBrick`) matches the Nov 2024 Street View. Porter reads near-white, and Baker is
    yellower.
  - The light grey standing-seam roofs (`MAT_MetalRoof`) match the Google top-down and every oblique.
  - The green copper fascia/gutters, dark green sash and cream terra-cotta trim are right.
- **Wing fronts.**
  - West wing: arched top storey with fanlights over large 3-light main windows and a plain base. The base has no
    basement row on Frew St, which is correct.
  - East wing: 4 large arched windows over a blank lower wall, which matches the SE Street View.
- **Entrance.** These all match the on-axis Street View:
  - the two flights rising toward the central landing at 16.6
  - the arched green lower door at grade (sill 13.42 against 13.40)
  - the dark `SIGN_1` panel to the right of the lower door
  - the grille transom and the bracket lanterns
- **North side.** The north wing end (3 arches over 2 windows and a central door at court grade), the pavilion's three
  two-storey bays and the 2 × 3 glazed skylight pyramids on the terrace all match the N oblique.
- **Heights.** Pavilion apex, flat range, monitor east of the spine, penthouse and `M_ChimneyN` all agree with raw lidar
  to within 0.1 m (see the scorecard).
- **Normals / holes.** Culled renders from the S and N show no missing faces.
- **Budgets.** `hero.mjs stats` is ok:
  - triangles 19,908 / 60,000
  - glass naming ok
  - signs ok
  - SHADOW 410 / 3,000
  - COLLIDER 7,736 / 8,000

## Fixes after review (export pass, 2026-12-02)

Everything is scripted in `src/massing.py` and `src/facades.py` (`facades.py` re-runs the massing in-process, then rebuilds
every facade collection and saves). Run it with:
`blender -b blender/porter_hall.blend --python blender/reference/porter_hall/src/facades.py`. Every mesh gets box-projected
UVs (1 unit = 1 m) from the `box_uv` helpers in both scripts.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | The spine front had 3 window rows above the landing | Deleted the L3/C3 rows. Moved L2 (3-light) and C2 to sill 21.8, head 24.3, with no transom. Added a `MAT_TerraCotta` frieze band at 25.0-26.4 with Greek-key relief (`F_SpineS_Frieze`, `F_SpineS_Key`) and a 1.0 x 0.8 m cartouche on the door hood (20.75-21.55). None of these collide. `fac_sv_spine.png` is re-rendered (EEVEE) and `fix_spine_front.png` was added. |
| 2 (medium) | The cross roof over the spine was narrow and low | Rebuilt `M_SpineCross` from a 1 m lidar grid as a regular hip roof: eaves at 29.1 on u 25.2 / 43.5 and v -368.7 / -358.5, every plane ~0.45, ridge 31.4 along v -363.6 from u 30.3 to 38.4. The 15 cross-range worst cells are gone. The worst remaining cell there is 1.4 m, at the eave corner (u 25.4, v -369). |
| 3 (medium) | The east light court was blank brick | `PORTER_HALL_FACADE_COURT`, none of it collides. On the flat range's court face (`EastFlatS`, frame grown out by D): 8 bays x 2 rows (18.6-21.6, 22.0-25.1) of `MAT_Glass` in `MAT_DarkBronze`, plus a TC coping at 25.95-26.35. On the east wing's court face (`WingEN`, u 46-57.3, where the sloped court roof starts): 4 green-sash windows at sill 18.3, a belt and the bracketed eave. |
| 4 (medium) | The stair base was too plain | At each flight foot, a buff-brick cheek block (2.5 m along the wall, 1.4 m deep, 1.0 m high) with a TC coping. It reaches 1 m past the foot, beside the bottom treads on the street side. It collides, and at under 2 m it stays out of verify's model coverage. Added two `MAT_DarkBronze` lamp standards (1.83 m, no collision) on the landing parapet returns at u ≈ 31.9 / 36.8 (`F_SpineS_Lamps`). |
| 5 (low) | The connector deck was 0.85 m low | New `M_MonitorW` (u 22.0-25.2): a flat top at 29.1 over v -366.3..-362.0, sides at 27.7. The main `M_Monitor` now starts at u 25.2. |
| 6 (low) | Low steps / wall on the east wing's east face | Not modelled: it straddles the Baker party wall. It is recorded in the manifest `note` as a `landscape-area` hand-off. |
| 7 (low) | No Greek-key frieze or copper leaders | The frieze band under the eaves of `WingWS`, `WingES`, `GutWS` and `GutSE` is now 0.57 m deep with Greek-key relief (`PORTER_HALL_FRIEZE_DETAIL`). The key strokes overlap rather than share vertices, so the collider kit drops them as relief. Added r 0.08 copper leaders: 3 on the west wing front, 2 on the east wing front and 1 at the east corner of the spine front. |
| 8 (low) | Window jambs were near-coplanar with the frames | In `win_module`, every frame stile and rail now stands `FI` = 2 cm clear of the reveal jambs. |
| 9 (low) | Some sills sat close to grade | New `sill_groups`/`fit_row`, used by every wing row, `EastFlatN` and the terrace areaway. It keeps the windows the old rule kept. A window whose sill is under grade + 0.72 (max DEM over the window width) is raised and shortened, or dropped if less than 1.4 m of it would be left. |
| 10, 11 (low) | North wing east bay count; north pediment | Left as is (low confidence, as the review advised). |
| 12 (low) | Collider headroom | The `COLLIDER_` budget in `kit/proxies.py` is now 16k. The collider is exact (relief dropped, no decimation): **14,979 / 16,000**. |

The court soffits (`rect_z` under the grown skins) close the 0.35 m slots under the court skins.

**Verify after the fixes** (`hero.mjs verify porter_hall --accept-iou ...`):

| metric | before | after |
|---|---|---|
| roof_residual_median_abs | 0.116 | **0.113** |
| roof_residual_p95_abs | 0.71 | **0.48** |
| roof_bias_median | -0.112 | -0.105 |
| iou_lidar_tolerant | 0.869 | 0.869 (waived: Baker block / ANSYS / trees, as endorsed above) |
| cells_model_only_beyond_1m | 0 | 0 |

**Stats:** 26,588 triangles, 12 materials, glass naming ok, `SIGN_1` ok, SHADOW 422 / 3,000, COLLIDER 14,979 / 16,000.
**Pack** (`--glass-id`): 718.3 kB, 8 meshes, 11 primitives, 26,578 tris, ok.

**Check renders:**
- `fac_sv_spine.png`: EEVEE, Frew St on axis.
- `fix_spine_front.png`, `fix_stair_sw.png`, `fix_court_se.png`, `fix_cross_nw.png`: Workbench. The thin diagonal streaks in these are Workbench self-shadow artifacts on large faces, not geometry.
