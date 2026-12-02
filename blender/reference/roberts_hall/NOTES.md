# Roberts Engineering Hall: massing notes (pass 1)

OSM `way/27590641`, slug `roberts_hall`, collection `ROBERTS_HALL` / `ROBERTS_HALL_MASSING`.
Scripts are in `src/`:
- `massing.py` rebuilds the massing and saves the .blend. All plan numbers are constants at the top.
- `lidar_probe.py` holds the numpy probes: `outline`, `grid`, `fine`, `vprof`, `uprof`, `hist`, `blobs`, `dsmprof`, `demgrid`, `dsmgrid`.
  The frame angle can be overridden with the env var `TH`.
- `map05.py u0 u1 v0 v1` prints a 0.5 m max-return map. It was used for the pavilion prows, the rotunda and the atrium V.
- `verify_dump.py` dumps every verify disagreement cell to `hero/verify_cells.json` (run in Blender, read-only).
- `classify_cells.py [-v]` labels the lidar-only cells (neighbour, tree, low) and prints the masked IoU.

## Frame

Building grid **G**: u runs along TH = **−15.5°** (ESE, across the building). v is 90° further (NNE, along the long axis).

    x = u cos TH − v sin TH,   y = u sin TH + v cos TH
    u = x cos TH + y sin TH,   v = −x sin TH + y cos TH

This is **the same frame as `hamerschlag_hall`** (TH −15.5, same origin), so u/v numbers compare directly with
`hamerschlag_hall/src/massing.py` and Scott Hall's notes.

The OSM outline suggests TH −16, but with −16 the lidar wall lines drift 0.7 m over the 70 m length. With −15.5
they are straight to ±0.2 m:
- west face −79.1 ±0.2 (outermost returns);
- set-back face −74.25 ±0.15;
- ridge band −65.85 / −62.85.

The OSM outline is about **2–3 m east** of the lidar walls and skewed. Its north end is a crude diagonal. The massing follows the lidar.

| point | G (u, v) | world (x, y) |
|---|---|---|
| west band NW | (−79.6, −274.6) | (−150.09, −243.34) |
| west band SW | (−79.6, −346.9) | (−169.41, −313.01) |
| body NE (light-well face) | (−56.0, −275.4) | (−127.56, −250.42) |
| body SE (light-well face) | (−56.0, −345.3) | (−146.24, −317.78) |
| rotunda centre | (−68.5, −310.0) | (−148.85, −280.42) |
| north pavilion tip | (−61.05, −266.9) | (−130.16, −240.88) |
| south pavilion tip | (−60.8, −353.9) | (−153.16, −324.78) |
| cross wing east end (Hamerschlag tower face) | (−50.6, −310.5) | (−131.74, −285.68) |
| north link east end (Hamerschlag north wing) | (−49.0, −273.0) | (−120.17, −249.98) |

## Building facts

- **George A. Roberts Engineering Hall**, by **Payette Associates** (Boston), built **1993–97** and dedicated **19 May 1997**.
  It houses ECE and materials science research: the Data Storage Systems Center and clean rooms.
  - Sources: SAH Archipedia PA-01-AL43 (CMU campus entry, Roberts Hall), which says the building hangs on the
    escarpment between the railroad tracks and Hamerschlag Hall's podium; CMU Libraries, George A. Roberts
    collection page (dedication date). The Archipedia page returned 403 to the fetcher, so only search-snippet
    facts were used. The **floor count is not confirmed** by any source.
- **Siting.** The building is a long bar on the lip of **Junction Hollow**, west of and parallel to Hamerschlag Hall.
  - Its west front faces the hollow: the South Neville parking lot, the railroad and Boundary St.
  - Ground under the west foot (DEM, u −78) falls from about **−12.5 at the north end to −4.4 at the south end**.
    The lidar's lowest returns along the foot are about −10.5, so a ~3 m service strip or walls are likely
    (see "Lidar check").
  - The east side faces a narrow **light well** (u −56.0 … −49.0/−50.6, about 6.4 m wide) against Hamerschlag's west wall.
    Ground there is +0.8 (north) to +5 (south).
  - North of the north pavilion is the Hamerschlag Dr / Scott Hall service drive (ground −9 … −3).
    Scott Hall's south wall is at v ≈ −256.7 in this frame.
- **Imagery** (Google 3D obliques from 8 headings plus top-down, reference only).
  - The facade is **buff brick in Hamerschlag's colour**, with light stone or cast-stone trim, in a stripped-classical
    manner that answers Hamerschlag. Windows are mostly tall vertical openings in regular bays. The hollow side
    shows arched heads on the upper floors near the rotunda.
  - The west front is about 5 storeys above the hollow-side grade. Its parapet / cornice is at the 7.81 roof terrace.
  - Behind the terrace, a **set-back top storey** carries a continuous ribbon of windows under the 10.75 eave.
  - The **rotunda** (semicircular drum) is centred on the west front. A ribbon of windows runs round its top storey.
  - A **glazed gable atrium** runs east–west over the cross wing, from a pointed (V-plan) prow over the rotunda to
    Hamerschlag's tower. It has white or light-grey mullions, visible as a grid in the top-down view.
  - The main roofs are **light-grey metal** with darker brown bands along the eaves / ridge edges.
  - Both ends have a **prow-shaped pavilion** that rises about 2.5 m above the main roof (flat roof, a white rooftop unit on each).
  - SE of the south pavilion there is a fenced equipment yard (teal units) on a low deck. It is landscape, not massing.

## Levels (lidar, NAVD88 − 272)

| element | z |
|---|---|
| west roof terrace (top of the full-height west front) | **7.81** (flat, no parapet in the lidar; parapet ≤ 8.1 at the SW corner) |
| east and south ledge, north link roof | **7.86** |
| north link parapet | 8.9 |
| set-back storey eave (west) | **10.75**, flat to u −72.0, then the roof slopes up at 0.25 (14°) |
| ridge band (flat) | **12.85** at u −65.9 … −62.9. Steps of ≈ 0.6 m up from both slopes: a raised monitor or skylight band? Check imagery. |
| east eave | 10.88 at u −57.2 (slope 0.25 down from 12.32 at −62.9) |
| cross wing roof, rotunda roof | **12.85** |
| atrium glass | eaves 12.85 at v −306.4 / −314.6, ridge **14.30** at v −310.5. Flat glass ≈ 14.15 inside the V prow. |
| prow V frame | 15–16 (modelled 15.5). The tip is at u −73.2. |
| pavilion roofs | **15.28** (parapet returns to 15.5) |
| pavilion rooftop units | N 16.9, S 17.2 (peaks to 17.7–18) |

- **Floors (inferred, to be checked against window rows).**
  - The hollow-side foot is at about −11 (mid-length). With ~4 m floor-to-floor, five floors fit below the 7.81 terrace,
    at about −11, −7, −3, +1 and +4 (the last carrying the terrace).
  - The set-back top floor sits at ≈ 7.9–8.2.
  - The light-well side (ground +1 … +4) shows only the top ~2 storeys. Floors there are probably entered from the
    Hamerschlag side via the north link (roof 7.86, so its floor is ≈ +1 to +4) and the cross wing.
- **Entrances (unconfirmed).** Likely candidates are:
  - from the north drive at the north pavilion (ground −3 … −5);
  - through the north link and cross wing from Hamerschlag;
  - a service door on the hollow side.
  The facade pass should confirm all of these in Street View.

## Volumes (all in `ROBERTS_HALL_MASSING`, closed and opaque, 16 objects, 348 tris)

| Object | G extent (u / v) | base → top | Notes |
|---|---|---|---|
| `M_WestBand` | u −79.6 … −74.3, v −346.9 … −274.6 | −13.9 → 7.81 | Full-height west (hollow) front. Its roof is the terrace. |
| `M_Body` | u −74.6 … −56.0, v −345.3 … −275.4 | −12.8 → section | Section W→E: 10.75 flat to −72.0, slope to 12.27 at −65.9, step to the 12.85 ridge band (−65.9 … −62.9), step down to 12.32, slope to 10.88 at −57.2, drop to the 7.86 ledge (−57.2 … −56.0). Material by face normal: walls `MAT_BuffBrick`, roofs `MAT_MetalRoof`. |
| `M_LedgeS` | u −74.6 … −56.0, v −346.3 … −345.0 | → 7.86 | South ledge in front of the body's south roof edge. |
| `M_CrossBlock` | u −74.6 … −56.0, v −316.3 … −304.8 | 10.0 → 12.85 | Flat roof across the body at mid-length (the atrium's base). |
| `M_CrossEast` | u −56.3 … −50.6, v −316.4 … −304.6 | grade → 12.85 | The cross wing over the light well, butting Hamerschlag's tower (TU0 −50.6). |
| `M_Rotunda` | centre (−68.5, −310.0), r 8.4 (32 segments) | −9.7 → 12.85 | Semicircular drum on the west front. Its east half is buried in the body. The parts poking above the body roof at v −302 … −304.8 and −316.3 … −318.4 are real (lidar 12.9–13.0). |
| `M_AtriumRoof` | u −66.8 … −50.6 | 12.6 → 14.30 | Glazed gable, section (v, z): (−306.4, 12.85) → (−310.5, 14.30) → (−314.6, 12.85). `MAT_AtriumGlass`. |
| `M_AtriumProw` | triangle (−66.8, −306.4), (−66.8, −314.6), (−73.2, −310.5) | 12.6 → 14.15 | V-plan glazed prow over the rotunda. |
| `M_ProwFrameN/S` | 0.9 m wide along the two V arms | 12.6 → 15.5 | Raised V frame beams. Imagery shows them light-coloured. |
| `M_PavilionN` | prow (−66.2, −276.0), (−55.9, −276.0), (−55.9, −275.0), (−60.5, −266.9), (−61.6, −266.9), (−66.2, −274.8) | −8.1 → 15.28 | North stair / service pavilion. The prow points north at Scott Hall. |
| `M_PavilionS` | prow (−66.2, −344.6), (−55.6, −344.6), (−55.6, −345.3), (−60.2, −353.9), (−61.4, −353.9), (−66.2, −345.3) | 0.2 → 15.28 | South pavilion, mirror of the north one (centre u ≈ −61). |
| `M_PavUnitN` | u −63.1 … −59.4, v −273.8 … −271.8 | 15.08 → 16.9 | Rooftop unit (`MAT_MetalPanel`). |
| `M_PavUnitS` | u −64.2 … −59.6, v −348.2 … −345.3 | 15.08 → 17.2 | Rooftop unit (white in imagery). |
| `M_LinkN` + `M_LinkNPar` | u −56.4 … −49.0, v −275.2 … −270.9 | grade → 7.86, north parapet 8.9 (v −271.8 … −270.9) | Low link across the light well to Hamerschlag's north wing (U_WW −49.0). |

Materials:
- `MAT_BuffBrick` (0.80, 0.72, 0.56): the same name and colour as the other Hornbostel-area heroes.
- `MAT_MetalRoof` (0.60, 0.61, 0.58).
- `MAT_RoofMembrane` (0.62, 0.60, 0.56): flat roofs.
- `MAT_AtriumGlass` (0.32, 0.42, 0.47): night lighting picks it up by the `Atrium` / `Glass` name.
- `MAT_MetalPanel` (0.78, 0.78, 0.76): units and the V frame.

## Lidar check (`node scripts/hero.mjs verify roberts_hall`)

| metric | value | target |
|---|---|---|
| `roof_residual_median_abs` | **0.090 m** | ≤ 0.15 ✔ |
| `roof_residual_p95_abs` | **0.498 m** | ≤ 1.0 ✔ |
| `roof_bias_median` | −0.09 m | |
| `cells_model_only_beyond_1m` | **0** | 0 ✔ |
| `cells_lidar_only_beyond_1m` | 390 | |
| `iou_lidar_tolerant` | **0.841** | ≥ 0.97 ✘ (gate 0.95 ✘, **needs `--accept-iou`**) |
| `iou_osm` / `iou_lidar` | 0.804 / 0.764 | |

`src/classify_cells.py` sorts the 390 lidar-only cells (all in the 6 m buffer, none on Roberts itself):

| class | cells | what |
|---|---|---|
| Hamerschlag Hall | **247** | u > −51: Hamerschlag's west wall, tower base and the ledges at its foot. They sit 2–7 m west of its OSM outline, so they fall inside Roberts' 6 m buffer along the whole east side. The light well u −56.0 … −49.6 has no returns at all. |
| tree | 78 + 12 | Canopy along the hollow side, west of the west face (u −80 … −90). Returns spread −6 … +6 over 2 × 2 m. The 12 left as "building?" by the script are sparse edges of the same canopy (u −81 … −83.5, h 5–10). |
| low | 53 | h < 5 m outside the plan: the hollow-side service strip at ≈ −10.5 (DEM −13), the north drive, and the SE equipment-yard deck / wall (7.8–9.1 at u −59 … −55.5, v −346 … −357). |

With neighbour, tree and low cells masked, the tolerant IoU is **0.994**. No building cell is missed.

Suggested waiver for the export pass:

`--accept-iou "Hamerschlag Hall's lidar west wall + tower base fill the east 6 m buffer along the whole building (247 cells, its OSM is 2-7 m east of its wall); hollow-side tree canopy (90) and ground-level service strip / north drive / SE equipment-yard walls (53, h < 5 m); neighbour+tree-masked tolerant IoU 0.994, 0 model-only cells (src/classify_cells.py)"`

The remaining worst roof cells are one-cell edge smears at:
- the 7.86 ledge / 10.88 eave line;
- the 12.85 ridge-band edges (DSM 12.9–13.0 vs slope 12.25);
- the atrium eave and V-frame ends.

## For the facade pass

- **West (hollow) front, u −79.6.** About 5 storeys of buff brick, about 20 m high (grade −12.5 … −4.4 → 7.81).
  - It needs a cornice / parapet cap at 7.81, regular window bays, and a base course.
  - Trees hide much of the lower storeys, so check the base in Street View from the South Neville lot.
- **Set-back top storey, u −74.6** (7.81 → 10.75), all along the terrace: continuous ribbon windows.
- **Rotunda.** Curved brick drum with arched / tall windows, its top storey ringed with windows below the 12.85 roof.
  It is the centrepiece of the west elevation.
- **East (light-well) face, u −56.0.** Brick, ledge at 7.86, eave 10.88. Mostly hidden; a simple window rhythm will do.
- **Ends.**
  - The north and south faces of the body are the end walls behind the pavilions.
  - The pavilions are brick prows with a flat roof and parapet (15.28 / 15.5) and narrow vertical windows,
    probably stair glazing in the prow.
  - The north pavilion faces Scott Hall and the drive.
- **Roofs.**
  - Metal standing seam on the body slopes. Add the ridge-band step edges.
  - The atrium is glazed with a mullion grid (`MAT_AtriumGlass` plus mullion detail in `ROBERTS_HALL_ATRIUM_DETAIL`).
  - The V frame is a light-coloured metal or stone beam.
- **Links.**
  - The cross wing over the light well: brick walls N and S, glass roof above.
  - The north link: brick with parapet.
- **Signs.** None identified yet. Look for "Roberts Engineering Hall" lettering at the north entrance or in the link.

## Uncertainties

- **Floor count and levels** are inferred, and no source confirms them. Count the window rows on the west front.
- **The 12.85 ridge band:** is it a skylight / monitor (glazed) or a flat metal roof? Imagery shows a lighter strip
  with brown edges. It is modelled as an opaque roof.
- **Prow V frame:** the shape and height are uncertain (lidar 15–16 along the arms, 16 at the tip).
- **Hamerschlag overlap.**
  - `M_CrossEast` ends at Hamerschlag's tower face (u −50.6) and `M_LinkN` at its north wing face (−49.0), as modelled
    in `hamerschlag_hall/src/massing.py`, so the two heroes abut and do not overlap.
  - If the Hamerschlag lane moves those faces, re-check here.
- **Below grade:** the clean rooms are inside. Bases go to the lowest DEM under each volume − 1 m.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; it re-execs `massing.py` without saving, insets the skinned massing faces by
D = 0.30, rebuilds every child collection except `_MASSING`, box UVs, runs the lidar check, saves). `massing.py` now
only saves when run as the main script.

**Imagery used (reference only, never traced):**
- Street View, S Neville St pano (Mar 2025), headings 82 / 103 / 125. Note the Google URL `fov`/`y` is the *vertical*
  FOV: the matching render lens is ~20 mm at 1280×580. Shows the whole hollow-side front above the trees.
- Google 3D obliques from the west (h105, 30–45 m up), north (h150) and south (h40).
- No Street View reaches the light well, the north drive below Scott or the hollow-side foot; S Neville St is the
  only public street that sees the building.

**What the facade pass found and modelled:**
- **West front: 7 bays** at a 9.9 m pitch (bay centres 6.45 + 9.9k m from the north end; the middle one is on the
  rotunda axis). Flat brick pilasters (1.0 m, 0.15 proud) sit between the bays and at both corners.
  - **Window rows: 4 below the cornice** (5 storeys counting the set-back top floor). The rows are at sill/head
    −10.5/−8.0, −5.9/−3.4, −1.3/1.2 and a framed top row at 3.6/6.1, so the inferred floors are about −11.4, −6.8,
    −2.2, +2.4 and 7.9 (~4.6 m floor-to-floor). These are still estimates (pixel-scaled from the obliques), but the
    row count is now from imagery.
  - Lower rows have 3 windows per bay (1.2 m wide, 2.35 m apart). The centre one is a tall recessed strip with
    light cast-stone spandrel panels between the floors.
  - The framed top row is 3 windows in one 6.0 m opening with terracotta-coloured piers
    (`MAT_FrameTerracotta`, clearly orange in Street View). It has a cast-stone surround, a sill ledge and a string
    course under it.
  - The cast-stone cornice finishes flush at the 7.81 terrace (no extra height, so the lidar fit is unchanged). A
    sloped cast-stone water table follows the DEM grade. Rows whose sill would be < 0.6 m above the local DEM are
    dropped, so the south bays lose the lowest row.
- **Terrace (7.81):** brown membrane/pavers (`MAT_RoofBrown`). A thin steel railing runs along the cornice
  (detail collection, no collide).
- **Set-back storey (u −74.6):** continuous ribbon windows (sill 8.45, head 10.30, mullions ~1.6 m, transom) with
  a brown metal eave fascia at 10.75. The same ribbon is on the south face above the ledge and on the east
  top-storey face at u −57.2.
  - That east skin stands D proud of the massing instead of insetting it, because moving the eave vertex
    flattened the lidar-fitted slope and cost 0.07 m on ~40 roof cells.
- **Rotunda drum:** glazed all round above the terrace in light reflective glass (`MAT_GlassLight`), from 8.26 to
  12.20. It has a cast-stone sill band, a white metal coping band to 12.95, a mullion per 1.65 m segment and one
  transom. The roof is brown with a white rim, as in the obliques.
- **Roofs:**
  - Standing-seam ribs (0.6 m) on both metal slopes (`ROBERTS_HALL_ROOF_DETAIL`).
  - The flat 10.75 west eave strip and the 0.6 m ridge-band step faces are brown (the brown edge bands seen from
    above).
  - The ridge band itself stays opaque grey metal. The obliques show a light strip, not glazing, so it is **not
    a skylight**.
  - The atrium has a light mullion grid (1.62 m rafters, eave/mid/ridge purlins, and v-lines across the flat prow).
  - The pavilion rooftop units have louvre bands and white coping (`ROBERTS_HALL_ROOFS`).
- **Ends and light well:**
  - The west-band end faces carry one window column each.
  - The body's north face and the south ledge carry 2 windows per floor.
  - The pavilions have cast-stone coping at 15.28–15.45, terrace-line and string bands, and a single column of
    narrow stair windows on each long angled face.
  - The light-well faces carry one window row at 2.35 m spacing.
  - The cross wing over the light well carries 2 windows on two floors, N and S.
  - The north link carries 3 windows and a stone coping on its 8.9 parapet.
- **Entrance (inferred, NOT confirmed):** one bronze service door pair with a flat canopy on the north pavilion's
  NW face (`F_PavN4_*`), 1.4 m from the body corner and about 6.5 m from the prow tip, at the local DEM grade (sill −6.99, DEM −6.88). It is marked inferred in the manifest note. No imagery shows any Roberts entrance. The public way
  in is probably through Hamerschlag / Scott. **No signs** were found, so there are no `SIGN_*` objects.

**Materials** (15, all shared names): `MAT_BuffBrick`, `MAT_CastStone`, `MAT_FrameTerracotta`, `MAT_Glass`,
`MAT_GlassLight`, `MAT_AtriumGlass`, `MAT_MullionDark`, `MAT_WhiteMetal`, `MAT_MetalRoof`, `MAT_RoofBrown`,
`MAT_RoofMembrane`, `MAT_MetalPanel`, `MAT_Louvre`, `MAT_DarkBronze`, `MAT_RailSteel`.

**Collections:**
- `ROBERTS_HALL_FACADE_WEST`, `_FACADE_NORTH`, `_FACADE_SOUTH`, `_FACADE_EAST`, `_FACADE_ROTUNDA` and `_ROOFS`.
- `_WINDOW_DETAIL` and `_ROOF_DETAIL`, both with `cm_collide = 0`.

**Budget (`hero.mjs stats`, ok):** 10,578 visual triangles (≤ 60k), SHADOW 348 / 3000, COLLIDER 7281 / 8000.
The collider has the least headroom, so add more detail to the `_DETAIL` collections rather than to the facades.

**Lidar (`hero.mjs verify`), with no regression from the massing:**

| metric | massing | facades |
|---|---|---|
| `roof_residual_median_abs` | 0.090 | 0.090 |
| `roof_residual_p95_abs` | 0.498 | 0.493 |
| `iou_lidar_tolerant` | 0.841 | 0.8445 |
| `cells_lidar_only_beyond_1m` | 390 | 382 |
| `cells_model_only_beyond_1m` | 0 | 0 |

The IoU gate still needs the `--accept-iou` waiver above.

**Comparison renders:** `renders/`, EEVEE, `render_view.py`, under the render lock:
- `sv103.png`, `sv125.png`, `sv82.png`: eye at the S Neville pano, z −19 (Google altitude 253 m − 272; the pano is
  off the DEM patch).
- `obl_w.png`, `obl_nw.png`, `obl_se.png`, `rotunda.png`.
- The bay count, the framed top row, the centre strips, the cornice/terrace line, the glazed drum and the set-back
  ribbon all line up with the Street View frames.

**Open for review:**
- The floor levels are still pixel estimates.
- The door is a guess.
- The V frame over the rotunda reads as a solid light box end-on from the west. The 3D obliques show it dark and
  wing-like, so the massing shape/colour may want another look.
- The trees on the hollow side hide the base, so the water table and lowest row are unverified south of the
  rotunda.
