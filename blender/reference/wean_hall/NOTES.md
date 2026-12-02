# Wean Hall: massing notes (pass 1)

OSM `relation/21724639`, slug `wean_hall`, collection `WEAN_HALL` / `WEAN_HALL_MASSING`.
Scripts are in `src/`:
- `massing.py` rebuilds the massing and saves the .blend.
- `lidar_probe.py` holds the numpy probes: `grid`, `fine`, `vprof`, `uprof`, `hist`, `blobs`, `dsmprof`.
- `lidar_map.py` writes a DSM picture.
- `verify_dump.py` dumps every verify disagreement cell to `hero/verify_cells.json`.

## Frame

Building grid **G**: u runs along TH = **−16.0°**, the long axis, 16° clockwise from east (ESE). v is 90° further (NNE).

    x = u cos TH − v sin TH,   y = u sin TH + v cos TH
    u = x cos TH + y sin TH,   v = −x sin TH + y cos TH

The OSM outline is rectilinear in G to within 0.1 m. It sits 1–1.6 m off on the north side:
- the north annex face is at lidar v −234.0 (OSM −233.2);
- the north bump is at lidar −228.2 (OSM −226.6);
- the west wing's north face is at lidar −255.2 (OSM −253.9).

The massing follows the lidar.

## Building facts

- Built 1968–71 as **Science Hall**, later renamed for the Wean family / Raymond John Wean Foundation.
  - Architect: **Deeter Ritchey Sippel** (Dahlen Ritchey).
  - Brutalist, in rough, warm-tan board-formed / precast **concrete**.
  - It fills the gap in Hornbostel's quadrangle and is set back from the Hornbostel buildings.
  - Sources: SAH Archipedia PA-01-AL43 and node 17018; CMU Libraries history; CMU news (naming). All checked 2026-12.
- Room numbers run to the 8th floor (WEH 7500, 8427). Lidar-derived levels:
  - The north side (Hamerschlag Dr) ground is about **−4.3**. The south (campus mall) ground is about **14.0**.
  - With a **4.5 m floor-to-floor**:
    | Floor | Level |
    |---|---|
    | 1 | ≈ −4.2 (Hamerschlag Dr) |
    | 2 | 0.3 |
    | 3 | 4.8 |
    | 4 | 9.3 (the NSH bridge floor ≈ 9) |
    | **5** | **13.8 (campus level, south entrance, La Prima)** |
    | 6 | 18.3 |
    | 7 | 22.8 |
    | 8 | 27.3 |
    | Roof / mechanical deck | **31.8** |
  - Above the deck sits the slab's **louvred mechanical crown**, roof at 38.45.
  - These are inferred and must be checked against the window rows in imagery.

## Volumes (all in `WEAN_HALL_MASSING`, closed and opaque, 56 objects, 796 tris)

| Object | G extent (u / v) | Base → top | Notes |
|---|---|---|---|
| `M_SlabWest`, `M_SlabEast` | u 1.5–32.8 / 37.3–96.0, v −242.4 (N wall) … −267.9 (S wall) | −3.8 → crown profile | The 8-storey bar plus crown. Crown section N→S: wall cap 33.05 @ v −242.4…−242.9 → 45° louvre slope → 36.95 @ −246.7 → cap beam 39.40 (−246.7…−247.9) → flat roof **38.45** → south cap band 39.35 (−260.6…−263.8) → 45° slope → 32.95 @ −267.7. |
| `M_SlabJoint` | u 32.8–37.3 | → 36.58 | Central core / movement joint. The roof drops to 36.58 across the whole slab. The north louvre is open here (lidar sees the 31.8 deck). |
| `M_SlabCapEndW/E` | u 1.5–2.2, 95.3–96.0 | 38.15 → 39.40 | End parapets of the crown roof. |
| `M_NorthTower` + `_Par_N/W/E` | u 34.7–44.3, v −236.8…−246.7 | → 36.58, parapet ring 39.40 | Stair / service tower in the middle of the north face. Its south side opens into the joint. The NSH bridge lands on it. |
| `M_NorthAnnex` + `_Par_N` | u 44.3–93.7, v −234.0…−243.0 | −5.4 → 31.80, parapet 33.05 | East half of the north side, 8 storeys. |
| `M_CoolingTower1..3` | u 53.6–59.0, 65.5–71.0, 77.8–83.4; v −236.8…−243.0 | 31.5 → 39.75 (fans to 40.8) | Three cooling-tower cells sit on the north annex roof, in front of the louvre. Imagery shows a round fan shroud on top of each. |
| `M_NorthBump` + par N/W/E | u 86.6–94.2, v −228.2…−234.3 | → 31.80 / 33.05 | |
| `M_NEScreen` | u 89.2–93.7 | wedge 33.05 @ v −234 → 39.30 @ −240.6 … −242.4, then 37.25 to −246.6 | A north-facing louvre slope beside the NE tower. |
| `M_NETower` | u 93.7–99.4, v −233.3…−243.0 | → 40.85 (small plant to 42.2) | Highest part of the body, at the NE corner. |
| `M_EastBlock` + par N/E/S | u 95.5–104.9, v −232.9…−267.7 | −4.1 → 31.80 / 33.05 | East end. |
| `M_EastCore` | u 100.2–104.6, v −239.6…−258.6 | 31.5 → 35.00 | Raised core (stairs / elevators) on the east block. |
| `M_EastNub` + par | u 104.6–110.5, v −254.7…−261.5 | 6.7 → 30.80 / 31.90 | Link toward Doherty. |
| `M_EastShedS`, `M_EastShedN` | u 104.6–110.0; v −236…−246 / −230.8…−235.8 | → 4.90 / → 2.20 | One-storey service roofs (lidar-flat ±0.03) in the yard between Wean's east wall and Doherty's west wall (u 110.0). |
| `M_WestWing` + par N/W/S | u −17.2–1.8, v −255.2…−268.2 | −2.5 → 31.80 / 33.05 | West end. **Scott Hall abuts it at u ≈ −17.5** (Scott's 23 m and 28.7 m roofs). |
| `M_WestStair` | u −15.0…−8.8, v −262.2…−268.2 | 31.5 → 35.30 | Stair / elevator head on the south edge of the west wing. |
| `M_NWWing` + par N/W/S | u −5.1–1.8, v −242.4…−251.6 | → 31.80 / 33.05 | An **open notch** (lidar reaches the ground; something sits at ≈14 m) separates it from the west wing at v −251.6…−255.2. |
| `M_SouthAnnex` + par W/S/E | u 32.9–47.2, v −271.7…−285.0 | 12.8 → 29.00 / 30.05 | Square annex on the campus (mall) side. Roof is **reddish-brown** in imagery. Probably holds the large lecture hall(s). About 15 m above the mall. |
| `M_SouthAnnexLink` | same u, v −271.7…−267.7 | 30.05 sloping down to 27.10 | Link roof falling toward the slab's south wall. It may be glazed (check in Street View). |
| `M_PlantDeck`, `M_PlantStack`, `M_Duct` | deck u 38–47 / stack u 40–42.1, v −250…−258.3; duct u 47–71, v −252.8…−256.5 | 40.2 / 44.3 / 40.6 | Central rooftop plant. The large silver exhaust duct runs east along the roof. |
| `M_PVRow1..4` | u 73.7–82.8 | → 39.5 | Four rows of solar panels. They read dark in imagery. |
| `M_RoofBoxW/C/E` | small | 39.2–40.3 | Hatches and boxes. |
| `M_BridgeStub` | NSH frame u 40.8–46.0, v_nsh −228.6 → −237.6 | 8.95 → 12.75, crown 13.45 | Continues Newell-Simon's `M_BridgeWean`, which stops at v_nsh −228.6, to Wean's north tower and annex face. Same section and materials as NSH's: green barrel roof, glazed sides. |

## Elevations (for the facade pass)

All walls are tan concrete (`MAT_Concrete`). Board-formed texture, deep reveals, punched windows.

- **North (Hamerschlag Dr, v −242.4 west half / −234.0 north annex)**
  - 8 storeys plus the louvre crown, about 37 m above the street. This is the tallest face.
  - Imagery shows a dense grid of punched windows, about 26–28 per row across each half, in ~9 rows.
  - The west half reads as one plane.
  - The north stair tower (u 34.7–44.3) is a blank vertical shaft.
  - The NE tower (u 93.7–99.4) also reads as a vertical shaft with thin vertical slit windows.
  - The NSH bridge lands at floor 4 (≈ 9).
  - There are trees along the street.
- **South (campus mall, v −267.9)**
  - Only about 4 storeys show above the mall (14.0 → 33.05) under the sloped louvre crown.
  - Imagery shows long horizontal window bands with concrete spandrels.
  - A recessed glazed ground floor / arcade runs at mall level.
  - Lidar sees regular objects 2.5–3 m above the mall at v −268.5 on a **~6.2–6.4 m module** (u 52, 59, 65, 71, …). These are probably the arcade piers or bollards, and set the structural bay to try first.
  - The south annex (u 32.9–47.2) projects 17 m onto the mall.
  - The main campus entrance and La Prima Espresso are at floor 5 (13.8), around the annex.
- **East (u 104.9)**: mostly hidden. Doherty Hall is 5 m away, with service sheds in the yard between.
- **West (u −17.2)**: hidden by Scott Hall (2016), which abuts the west wing.
  - The NW wing's west face (u −5.1) and the notch are visible from the Scott Hall / Hamerschlag side.
- **Louvre crown**: a continuous 45° sloped screen on both long sides of the slab, 33.05 → 37.0.
  - It reads as closely spaced horizontal concrete-coloured louvres with deep shadow. The mechanical deck (31.8) sits behind it.
  - The cap beam on top is 39.4.
  - Model it as `MAT_MetalLouvre` slats over a dark recess.

## Uncertainties

- The floor levels are inferred from the room numbers and the two ground levels, not measured from windows.
- The 39.35 south cap band (v −260.6…−263.8) might be two parapets with a 1 m gutter at 38.45 between them. The raw points hint at this, but the 1 m DSM reads it as one band.
- The notch between the NW and west wings has returns at ≈14 m. It could be a canopy or small bridge; it is not modelled.
- The service sheds (`M_EastShed*`) are outside both OSM outlines and fill the yard to Doherty's wall. A ramp or stair (7.5 → 10.5, v −249…−254) and a tree over the 4.9 roof are not modelled.
- The south annex link roof (27.1 → 30.05) may be a sloped skylight.

## Lidar check (`hero/verify.json`)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.04 m** | ≤ 0.15 |
| `roof_residual_p95_abs` | **0.84 m** | ≤ 1.0 |
| `cells_model_only_beyond_1m` | **0** | 0 |
| `iou_lidar_tolerant` | **0.9103** | ≥ 0.97; gate ≥ 0.95 |

The IoU is below both the 0.97 target and the 0.95 gate. The gate is **waived**: run `hero.mjs verify wean_hall --accept-iou "..."`. The 425 lidar-only cells break down as follows (from `verify_dump.py`):

| Cause | Cells | What it is |
|---|---|---|
| Scott Hall | 112 | Abuts the west wing, u < −14 |
| Doherty Hall | 87 | Abuts the east end, u > 109.7 |
| Street trees | ~136 | Along Hamerschlag Dr, north |
| Other | 29 | Yard ramp and a tree, east |
| Other | 25 | Hedge / low wall strip along the annex's west side, south |
| Other | 22 | Low roofs between Scott and the NW wing |
| Other | 14 | Low stuff in front of the north wall |

Without the two neighbours and the trees, the IoU would be about 0.98. The export pass must repeat the waiver reason when it re-runs verify.

## Facades (pass 2)

Source: `src/facades.py` (with the helpers in `src/fac_kit.py`), run after `massing.py`. It is idempotent: it rebuilds
the facade collections and guards its massing edits with the custom properties `fac_done`, `fac_mat_done` and
`fac_lobby`. `src/views.py` renders the check views in one Blender session; hold the render lock around it.
`src/wall_density.py` and `src/wall_upattern.py` are the lidar probes described below.

    blender -b blender/wean_hall.blend --python blender/reference/wean_hall/src/facades.py
    blender -b blender/wean_hall.blend --python blender/reference/wean_hall/src/views.py -- <outdir> [names...]

The method is the same as Newell-Simon and Hamburg Hall:
- Each wall is a frame in G, with w = 0 on the lidar line.
- The skinned massing faces are pushed in by the reveal depth **D = 0.40 m**.
- A concrete skin with punched openings is built at w = 0.
- Window units (glass at the back of the reveal, dark-bronze frame and mullion) are shared meshes. They are placed with Array modifiers along u and up the storeys.

### Imagery used (none saved)
- **Street View, Sep 2023, 233 Hamerschlag Dr** (pano at G u 17.5, v −213.8, heading 196, pitch +18): the north face of the west half, the north stair tower and the NSH bridge.
  It shows smooth tan precast panels with a horizontal joint at every storey and **punched windows in pairs**: a narrow single light next to a wide two-light window, then a broad solid panel.
  The stair tower is a blank shaft. Dark slit windows are visible in its re-entrant corner.
- **Photosphere, Nov 2017, campus mall** (G u 60.4, v −292.5, heading 16, pitch +15): the south face east of the annex and the annex itself. It shows:
  - three storeys of the same window pairs, with a projecting sill band (deep shadow line) under every row;
  - a continuous low **ribbon window** at floor 5 behind a low retaining wall;
  - the louvred crown, read as a sloped band with thin ribs;
  - the south annex as a **blank board-formed box cantilevered over a recessed, glazed lobby**, with the campus entrance and steps under it on its east side. Its soffit is raked in reality and flat in the model.
- The SAH Archipedia campus entry (PA-01-AL43). A TribLive article describes the "rough-faced concrete" and "Corbusian" facade.

### The storey rhythm, read from the lidar
Glass returns few lidar points and horizontal ledges return many. The return density on a wall plane, plotted against height, therefore shows the window rows (`wall_density.py`).
All four long faces show the same storey, repeating every **4.5 m** on the floor levels above (F = −4.2 + 4.5 k):
- dense returns at F+0.0 … F+0.5: the sill band;
- sparse returns at F+0.5 … F+2.5: glass;
- wall-like returns at F+2.65 … F+4.5: the solid spandrel.

This confirms the 4.5 m floor-to-floor and the floor levels. Along the south wall the returns in the window zone peak every **~3.15 m** (`wall_upattern.py`), half the 6.3 m arcade module.
- **Bay grid:** bay edges at G u = 49.75 + 3.15 k, with one window pair per bay.
- **Narrow window:** 0.50 m, single light, centred 1.025 m below the bay centre in G u.
- **Wide window:** 1.30 m, two lights, centred 0.025 m above the bay centre.
- **Window rows:** glass from F+0.50 to F+2.45, sitting on a **sill band** that projects 0.22 m and is 0.30 m deep.
- **North wall:** its lidar peaks are noisier, so it uses the same grid. The narrow window is on the lower-G-u side on both long faces, as in the imagery.

### What is modelled
- **NORTH** (`_FACADE_NORTH`):
  - The west half (NW wing + slab, u −5.1 … 34.7): 12 bays × floors 1–8. A window is dropped where its sill is below the street.
  - The north annex (u 44.3 … 86.6): 13 bays. The pair at floor 4 is left solid where the Newell-Simon bridge lands (G u 42.4 … 47.7, z 8.95 … 13.45).
  - The north bump: 2 bays, plus one wide window per storey on each return.
  - The NE tower: three 0.32 m slit windows per storey.
  - The east block's north face: 1 bay.
  - The north stair tower (u 34.7 … 44.3) stays a blank shaft.
- **SOUTH** (`_FACADE_SOUTH`):
  - Floors 6–8 have the window pairs and sill bands.
  - East of the annex, floor 5 is a ribbon: one 2.9 m two-light opening per bay, F+0.5 … F+2.45, just above the mall.
  - West of the annex (u −17.2 … 32.9), the mall is about 1 m higher (14.8). Floor 5 there is a recessed storefront under a continuous concrete **ledge (17.10 … 17.45, 0.9 m proud)**. The lidar sees the ledge's top at 17.3, just outside the wall.
  - The **south annex** box is lifted to a flat soffit at **17.90**: its massing underside was raised by `facades.py`.
  - A new massing volume, `M_SouthAnnexLobby` (u 35.4 … 44.7, v −282.5 … −271.7), is the **recessed glazed lobby**, 2.5 m in from the annex's S, W and E faces. It has storefront glazing all round and bronze double doors on its east face, the campus entrance.
  - The annex walls above carry board-form joint ribs every 1.2 m. There are no windows on them: the lidar returns are uniform from 18 to the parapet.
- **EAST** (`_FACADE_EAST`): the east block's east face (mostly hidden by Doherty Hall) has window pairs above the service sheds and beside the nub.
- **WEST** (`_FACADE_WEST`):
  - The NW wing's west face: 3 bays.
  - The west wing's north face, facing the notch and the gap to Scott Hall.
  - Scott Hall covers the west wing's west face, which is not modelled.
- **Louvre crown** (`_LOUVRE_DETAIL`, `cm_collide = 0`):
  - The massing's 45° slope faces become `MAT_Void`.
  - Horizontal `MAT_MetalLouvre` blades sit in front of them: 0.55 m deep and 0.08 m thick, every 0.45 m up the slope.
  - A vertical fin every 6.3 m.
  - The NE screen gets the same blades.
- **Roofs** (`_ROOFS`):
  - Round fan shrouds on the three cooling-tower cells.
  - Dark, south-tilted PV modules (`MAT_SolarPanel`, new) on the four PV rows.
  - A thin coping on the 33.05 parapets.
- **Materials:**
  - `MAT_Concrete` (all walls), `MAT_Glass` (dark low-e glass), `MAT_DarkBronze` (sash, mullions, doors) and `MAT_Void`, as on the other heroes.
  - The massing's `MAT_MetalLouvre`, `MAT_MetalPanel`, `MAT_RoofMembrane`, `MAT_RoofMembraneRed` and `MAT_GlassDark`.
  - `MAT_SolarPanel`, new.
  - Ten materials in total.

### Numbers (final run)
- **Triangles:** 29,198 against the 60k budget, in 172 objects.
  - `_FACADE_NORTH` 13,942
  - `_FACADE_SOUTH` 7,838
  - `_FACADE_WEST` 3,600
  - `_FACADE_EAST` 2,196
  - `_LOUVRE_DETAIL` 628
  - `_ROOFS` 186
  - `_MASSING` 808 (57 objects, now including `M_SouthAnnexLobby`)
- **`hero.mjs stats`:** ok. SHADOW 808 / 3000, COLLIDER 2,036 / 8000, glass naming ok.
- **`hero.mjs verify`** (with the same `--accept-iou` waiver):
  - `iou_lidar_tolerant` **0.9132** (massing 0.9103)
  - `roof_residual_median_abs` 0.04
  - `roof_residual_p95_abs` 0.84
  - `cells_model_only_beyond_1m` **0**
  - `cells_lidar_only_beyond_1m` 412
  - `model_max_z` 44.3
  - `targets_missed`: `iou_lidar_tolerant` only. Nothing regressed.
- **Check renders** (`views.py`, Workbench): `sv_hamerschlag` and `sv_mall_east` match the two panos above. `mall_sw`, `street_north_e`, `air_se` and `air_nw` are context views.
  - `REF_terrain` is coarse, so the Hamerschlag Dr pano's eye sits behind the terrain lip of the retaining wall in the render.

### Left out / uncertain (for the review)
- **The entrance canopy is not modelled.** A trial canopy west of the annex (u 28.6 … 32.9, v to −271.2, 16.55 … 16.95) produced 2 model-only cells, so it was removed.
  The DSM there is 15.2–15.9, and the returns at 16.5–16.8 are only ~1.9 m above the mall: probably rails, planters or people.
  The real entrance is under the annex (photosphere), and that is where the doors now are.
- **The annex soffit is flat at 17.90.** In reality it is raked, rising toward the building. The glazed lobby's real extent under the box is estimated (2.5 m recess).
- **No `SIGN_*` panel.** The real wording and position of a building sign could not be confirmed.
  The "Four Birds" mural (2024, on the entrance's concrete walls; CMU news) is not modelled.
- **A Hamerschlag Dr street entrance** was not identified. Floor 1 has windows only where the sill clears the street.
- **Assumed from the south face:** the bay grid and pair order on the north and east faces. The pair order matches the Sep 2023 pano.
- **The crown:** the imagery reads it as a sloped band with thin ribs. The blade spacing (0.45 m) is not measured.
