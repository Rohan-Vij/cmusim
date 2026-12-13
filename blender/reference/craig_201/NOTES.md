# 201 S. Craig St. (OSM way/173057992), `craig_201`: massing notes

Private retail/office building, not CMU (`cmu: false` in the manifest). OSM: building=retail, building:levels=3,
addr 201 South Craig Street, 222 m2. Listings call it the **Craig-Henry Building**: built 1895, about 9,000 sq ft,
small offices plus a corner suite with street access from S. Craig St (loopnet / cityfeet listings, which may be
out of date).

**Location fix:** the building stands at the SE corner of **S. Craig St and Henry St**, not Fifth Ave. Fifth Ave is the
next block N, past the PNC Bank. Its long side (29 m) runs along Henry St (N). The short side (8.6 m) faces S. Craig
St (W). 203 S. Craig (craig_203) is S, with a ~0.5 m gap at the eaves. 4612 Henry St (way/173059417) is ~5 m E,
past a side yard.

Neighbours:
- 203 S. Craig (craig_203) is already a hero.
- The OSM outline (u -264.12..-235.18, v 164.78..172.46 in G) is ~0.75 m short at the N (Henry St) side of the corner
  block and ~0.45 m long at the E.

Two parts, both red brick:
1. **Corner block** (W, on Craig): 4 storeys with a flat roof at 17.22.
   - Low brick parapets on the Craig (W) and S edges.
   - On the E edge, a stepped parapet that is also the W gable wall of the main roof.
   - An L-shaped bay runs 2.9 m further E along Henry St. It steps ~1.2 m forward of the main block's wall and carries
     a wide cream-sided top floor (3 windows).
2. **Main block** (E, along Henry): basement + 2 storeys of brick to a bracketed cornice at ~15.
   - A steep (48 deg) dark grey shingle gable roof, ridge 19.02 along u. The gable end at the E is cream-sided.
   - Cream-sided flat-roofed dormers: two N, two S. The SE one is a long shed dormer.
   - A decorated N cross gable (white/cream, ornamented) over a shallow bay.
   - A plain S cross gable.
   - A brick chimney at the junction with the corner bay.

## Files

- `src/massing.py`: re-runnable. Rebuilds `CRAIG_201_MASSING`, runs the lidar check and saves the .blend.
- Read-only probes:
  - `src/grid.py`: height grids in G. Usage: `python src/grid.py min|max|med|rng|n cell u0 u1 v0 v1 [zlo zhi]`.
  - `src/prof.py`: profile along one axis. Usage: `python src/prof.py u|v lo hi bin s0 s1 [zlo zhi]`.
  - `src/fits.py`: roof plane fits. Its N-gable fits are polluted by the main slope; use the profiles in the table
    below.
  - `src/audit.py` (run in Blender): classifies the verify check's lidar-only cells by owner (writes
    `src/_audit.json`), then runs a raw-point roof check against the model.
- `src/_pts.npy`: the lidar points from ref.json.

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m. DEM ring 1.5 m out: 6.48-6.96. `Z_BASE` 6.18.
- Grid G = world rotated **+5.525 deg** CCW (the OSM long side). Note: this is not craig_203's 4.957 deg grid; 203's N
  eave line, v203 = 161.75, is v ≈ 164.26 in this grid.
  - `u = x cos + y sin`, `v = -x sin + y cos`
  - `x = u cos - v sin`, `y = u sin + v cos`
  - +u = east (side yard / 4612 Henry), -u = the S. Craig St front, +v = north (Henry St), -v = 203.

## Measured (USGS 3DEP 2024 lidar, 20,486 returns in ref.json)

| Part | Plane / edge | Evidence |
|---|---|---|
| corner block roof | flat 17.19-17.26 (median 17.23), u -264.50..-259.35, v 164.60..173.20 | prof.py u/v |
| corner block W parapet | 17.5-17.67 at u -264.5..-264.2 | prof.py u |
| corner block S parapet | 17.5-17.65 at v 164.5..164.9 | prof.py v |
| corner block N edge | no parapet: the 17.1-17.2 roof runs out to v 173.25. Wall returns (z 8-14) at v 172.5-172.75 are glass / windows (Street View: plain brick, thin coping, no big cornice) | prof.py v |
| Henry St bay (L) | flat 17.2, u -259.35..-256.40, v 170.20..173.20 | grid.py max 0.25 |
| E parapet / W gable wall | u -259.6..-259.1: 17.9-18.0 at v 165.8-168.2, 17.3-17.6 elsewhere | grid.py |
| main S slope | z = 19.02 - 1.095 (168.78 - v), 47.6 deg; reaches 15.10 at v 165.20, then a box gutter (15.05-15.18) out to v 164.75 | 237 returns, prof.py |
| main N slope | z = 19.02 - 1.12 (v - 168.78), 48.2 deg; 15.10 at v 172.28, gutter out to v 172.55 | 302 returns |
| ridge | v 168.78, raw 18.97-19.08 → 19.02; runs from the W gable wall (returns from u -258.75) to the E verge | |
| E gable end | verge u -235.65 (no returns E of -235.5); wall returns down to z 8.4 at u -236.0 → wall -235.95 | prof.py u |
| main N wall | wall returns at v 171.75-172.25 → 172.00 (0.55 m eave overhang) | |
| main S wall | hidden by 203. Set at 165.20 (same overhang) | |
| N cross gable | ridge u -246.60, z 18.58. Sides 1.1/m (15.86 at u -249.25, 15.71 at -244.0) → eaves u -249.76..-243.44. Gable face v 172.95. Wall returns at v 172.5-172.75 under it → shallow bay to v 172.70 | prof.py u (v 172-173.1), prof.py v (u -247.25..-246.25) |
| S cross gable | E side z = -256.786 - 1.1057 u (19 returns, 0.033 med res): ridge u -248.28, z 17.74 (max 17.9), eaves u -250.67..-245.89. Face on the eave line v 164.85 | fits.py |
| dormer N_B | flat 16.84-16.92, u -256.10..-252.55, face v 172.30 | grid.py max 0.25 |
| dormer N_C | flat 17.1-17.2, u -240.10..-237.80, face v 172.25 | |
| dormer S_1 | flat 16.9-17.1, u -253.80..~-249.6 (dies into the S gable's W slope), face v 165.15 | |
| SE shed dormer | 17.10 at the face v 164.85, rising to 17.25-17.33 at v 166.75-167.0, where it meets the main S slope; u -244.10..-235.65 (flush with the E gable) | prof.py v (u -243..-240) |
| chimney | 18.3-18.6, u -256.85..-256.10, v 171.15..172.10 | |
| Henry St entrance hood | flat returns at z 9.7, u ~-254.0..-251.3, v 172.0..173.1 (white flat hood over the door; **not in the massing**, facade pass) | grid.py |

Trees and clutter:
- Henry St street trees reach z 9-12.4 at v 174-178 along the whole N side.
- A street tree at the Craig/Henry corner reaches z 9-11 at u -268..-266, v 165-171.
- Nothing overhangs the roofs.

## Objects (collection `CRAIG_201_MASSING`, 17 meshes, 228 triangles)

| Object | Extent (G) | z | Material |
|---|---|---|---|
| M_Corner | u -264.50..-259.35, v 164.60..173.20 | 6.18 .. 17.22 | MAT_BrickRed, top MAT_RoofMembrane |
| M_Corner_Bay | u -259.35..-256.40, v 170.20..173.20 | 6.18 .. 17.22 | same |
| M_Parapet_W / _S | W: u -264.50..-264.20; S: v 164.60..164.90 | 17.17 .. 17.60 | MAT_BrickRed |
| M_Parapet_E1 / E2 / E3 | u -259.60..-259.10; v 164.6..165.8 / 165.8..168.3 / 168.3..170.2 | 17.17 .. 17.55 / 17.98 / 17.55 | MAT_BrickRed |
| M_Main_Walls | u -259.35..-235.95, v 165.20..172.00 | 6.18 .. 14.85 | MAT_BrickRed |
| M_NBay_Walls | u -249.40..-243.80, v 171.90..172.70 | 6.18 .. 14.85 | MAT_BrickRed |
| M_Main_Roof | u -259.20..-235.65; eaves v 164.75 / 172.55; ridge v 168.78 | 14.85 .. 19.02 | MAT_RoofShingle; soffit + fascia MAT_TrimWhite; W cap MAT_BrickRed; E gable MAT_SidingCream |
| M_CrossGable_N | u -249.76..-243.44, v 168.20..172.95 (face) | 14.85 .. 18.58 | shingle, trim, face MAT_SidingCream |
| M_CrossGable_S | u -250.67..-245.89, v 164.85 (face)..168.00 | 14.85 .. 17.74 | same |
| M_Dormer_N_B / N_C | see table; bodies run back to the ridge (hidden) | 14.85 .. 16.88 / 17.15 | MAT_SidingCream, top MAT_RoofMembrane |
| M_Dormer_S_1 | u -253.80..-249.20, v 165.15..168.78 | 14.85 .. 16.97 | same |
| M_Dormer_S_Shed | u -244.10..-235.65, v 164.85..168.78, shed 17.10 → 17.30 | 14.85 .. 17.30 | same |
| M_Chimney | u -256.85..-256.10, v 171.15..172.10 | 14.85 .. 18.60 | MAT_BrickRed |

World coordinates of key points:

| Point | G (u, v) | x | y | z |
|---|---|---|---|---|
| NW corner (Craig x Henry) | -264.5, 173.2 | -279.95 | 146.93 | |
| SW corner | -264.5, 164.6 | -279.12 | 138.37 | |
| Craig front centre | -264.5, 168.9 | -279.53 | 142.65 | |
| "201" corner door (Craig face, at the NW corner) | ~-264.5, 172.3 | -279.86 | 146.0 | |
| Henry St entrance (white hood, z 9.7) | -252.6, 172.0 | -267.99 | 146.88 | |
| N cross gable face centre | -246.6, 172.95 | -262.11 | 148.40 | 18.58 apex |
| E gable end centre | -235.65, 168.78 | -250.81 | 145.31 | 19.02 apex |
| E side entrance (stair) | -235.95, ~170.5 | -251.27 | 146.99 | |
| chimney | -256.5, 171.6 | -271.83 | 146.11 | 18.60 |
| main ridge W / E | -259.2 / -235.65, 168.78 | -274.25 / -250.81 | 143.04 / 145.31 | 19.02 |

## Facade notes (Street View Sep 2026 on Craig and Nov 2024 on Henry; reference only, nothing saved)

Panos:
- 201 S Craig St, Sep 2026, NW corner, heading ~125: the corner block, both street faces.
- 201 S Craig St, Sep 2026, on Craig in front of 203, heading 95: the Craig face (left) and 203.
- 4699 Henry St, Nov 2024, heading 185: the main block head-on.
- 4699 Henry St, Nov 2024, heading 215: the Henry facade raking W, the corner bay, the dormers.
- 4601 Henry St, Nov 2024, from the NE, heading 235: the E gable end, the side entrance, the N dormers and the cross
  gable.

Google Maps 3D: the top-down view loaded (grey shingle main roof, the N cross gable as a triangle at the middle,
grey flat roof on the corner block). Oblique URLs from `landscape_context.py geo gmaps` pointed at the wrong block,
so the roof is from lidar + top-down + Street View.

### Corner block, S. Craig (W) face, u -264.50, v 164.6-173.2

- **Material:** red-brown brick, 4 storeys, flat top with a thin coping (no projecting cornice). Limestone water table
  / base course.
- **Ground floor:**
  - The **"201" entrance** is at the N end, right at the NW corner: a glazed aluminium double door in a limestone
    surround. A limestone lintel / hood carries "201", with a plain limestone panel (2 blank tablets) above.
  - Two or three steps up from the sidewalk.
  - S of the door, a large storefront window in a dark frame.
  - The task notes name Oliverio Hair & Nails and offices as tenants. Their signs were not legible in the views used
    here: confirm the wording in Street View, or use `(...)` notes.
- **Floors 2-4:** 1-over-1 windows with stone sills, 2 per floor across the narrow face (Street View: one near each
  edge). Floor levels are approximate: ground ~6.9, 2nd ~10.3, 3rd ~12.9, 4th ~15.0, roof 17.2.
- A street lamp with a blue CMU-style banner and a bus-stop sign stand on the Craig corner (landscape, not model).

### Corner block + bay, Henry (N) face, v 173.20, u -264.5..-256.4

- **Ground floor, corner block:** a large storefront window (3 lights plus transom, dark bronze frame) on a limestone
  sill / base. A "FOR RENT, APARTMENTS & OFFICES, 412-681-7634" placard hung in the window in 2024 (temporary, skip).
- **Floors 2-4:** 3 windows per floor on the corner block face.
- **The bay** (u -259.35..-256.4): brick to the cornice line (~14.9), then the cream-sided top floor with a band of 3
  windows up to the flat roof (17.2).

### Main block, Henry (N) face, wall v 172.00, u -256.4..-235.95

- **Material:** red brick over a rusticated dark stone / brick basement. Stone sills and flat stone lintels.
- **Entrance**, centre ~u -252.6:
  - Steps up to a white door surround with sidelight panels and a flat white hood / cornice slab at z ~9.7 (lidar),
    on brackets.
  - A round oculus window above the hood.
  - Brass mailboxes / buzzer panel to the right.
- **Floor 1:** tall 1-over-1 windows both sides of the door.
- **Floor 2:** windows, plus a black steel fire-escape balcony that spans 2 bays W of the entrance (brackets under it).
- **Cornice:** a bracketed white/cream wood cornice at the eave (14.85-15.1), with a box gutter. Downpipes at about u
  -251 and at the bay junction.
- **Dormers on the N slope:**
  - N_B (u -256.1..-252.55): cream siding, a window, a small cornice cap. From below it reads tall and narrow, next to
    the brick chimney.
  - N_C (u -240.1..-237.8): cream siding, paired windows.
  - The **N cross gable** (u -249.8..-243.4) over the shallow bay. Decorated: cream/white shingle-and-trim gable with
    an ornamented bargeboard / finial and a window. The 3-storey bay below has windows on each floor.
- Basement windows at sidewalk level, with a stair well near the W end.

### E gable end, u -235.95 (side yard)

- Brick 3 storeys plus the cream-sided gable with one window and a small vent / AC box.
- A side door on the ground floor, up a concrete / steel stair with a landing, at the N end (u -235.95, v ~170-172).
- Trash bins in the yard (landscape).
- The SE shed dormer's cheek is flush with this gable: cream siding.

### S face, v 165.20 (facing 203)

- Mostly hidden: the gap to 203 is ~0.5-1 m at the eaves.
- E of 203 (u > -246), the S wall faces 203's rear yard. Brick with plain windows (not surveyed).
- On the S slope: dormer S_1 (cream, flat roof), the S cross gable (plain) and the long SE shed dormer, cream-sided
  with windows.

### Roof

- Pitched roofs: dark grey asphalt shingle (Google top-down).
- Flat roofs (corner block, bay, dormers): grey membrane.
- No rooftop units seen on the corner block in the top-down view.

## Uncertainties

- **N face line of the corner block (v 173.20):** this is a lidar inference from the flat 17.1-17.2 returns. If Street
  View shows the corner block flush with the main block's wall, move it back to ~172.6.
- **The bay's full height** comes from Street View, where the wall right of the downpipe steps forward to the ground.
  Its S extent (v 170.2) is from the roof only.
- **The N cross gable's bay** (to v 172.70) rests only on wall returns. It may just be a gable overhang.
- **Floor levels** are estimates from Street View proportions.
- **Lidar check:**
  - `iou_lidar_tolerant` is 0.6346 (gate 0.95), but `cells_model_only_beyond_1m` = 0.
  - All 171 lidar-only cells are outside the outline (`src/audit.py`, `src/_audit.json`):
    - 203 S. Craig (way/172658859), 79 inc. its edge;
    - Henry St street trees and the Craig corner tree, 79;
    - 4612 Henry St (way/173059417), 13.
  - Roof median 0.06 m, p95 0.38 m, bias -0.06 m. The worst cells are the 1 m DSM catching the parapet tops and the
    ridge between cell centres.
  - The export pass needs `--accept-iou "<reason>"`, as on craig_205.

## Facades (pass 2, 2026-12-13)

Script: `src/facades.py` (re-runnable; re-execs `massing.py` without verify/save, rebuilds every other child
collection of `CRAIG_201`, adds box UVs, runs the lidar check, saves). Backup of the massing-only file:
`src/_pre_facades.blend.bak`. Helpers are copied from `craig_205/src/facades.py`. Every detailed wall is a skin
0.10 m proud of its massing face, with openings recessed to the glass at 0.03 m, so the massing stays the
shadow/collider source.

### Survey (Street View, reference only, nothing saved)

- `fLDdWgq9vNOkQ5aN8HYKsg` (Sep 2026, Craig x Henry NW corner), heading 130: both street faces of the corner block.
- `5UmyRvj9aM2WVCXVyCvElA` (Sep 2026, in front of 203), headings 40 and 85: the Craig face from the S.
- `3iSTYAGsvEaBJsOzPVYYrw` (Nov 2024, "4699 Henry St"), headings 150 and 200: the main block's Henry face.
- `6Hh7qyQp7shX-WnJcf_mdw` (Nov 2024, "4611 Henry St"), heading 225: the E end.

**Correction to the massing notes:** the corner block is **3 storeys** (ground + 2), not 4. OSM `building:levels=3`
agrees. Its Henry face is brick for the ground and 2nd floors, then a **cream-sided top floor** (4 windows) behind a
brick corner pier that runs to the parapet. On the Craig face the top floor is brick.

### What is modelled

Collections: `CRAIG_201_FACADE_W / _N / _E / _S`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`, `_RAIL_DETAIL`, `_SIGN_DETAIL`.

**Corner block, Craig (W) face**
- The "201" door: a glazed double door in a limestone surround, with a limestone transom panel and a thin dark hood.
  Above the hood, a limestone panel with 3 recessed tablets.
- A 2-light storefront with a transom (dark bronze frame) on the limestone water table (7.55-7.75), with 2 basement
  lights under it.
- A limestone string course (10.98-11.15) and a brick corbel band (13.95-14.10).
- 3 white 1-over-1 windows on each upper floor, with limestone sills and lintels.
- A limestone coping on the parapets, including the S and stepped E parapets.

**Corner block + bay, Henry (N) face**
- A tall 4-light storefront near the corner, the bay's ground-floor window, and basement lights.
- 4 brick-floor windows.
- A cream top floor with 4 white-cased windows, a sill board, a white fascia, and the brick corner pier.
- The bay's E return.
- A dark downpipe at the junction.

**Main block, Henry face (W part, N bay, E part)**
- A dark stone plinth to 7.70 with a stone cap, broken at the doors, and basement lights.
- Dark-framed 1-over-1 windows with flat limestone lintels and sills: 1st floor 8.60-10.60, 2nd floor 11.80-13.75.
- A white frieze board (14.40-14.85) and white brackets under the eave.
- The entrance (see below). Above it, a round oculus in a limestone ring and a white-cased window.
- A black steel fire escape across the entrance bay: deck at 11.70 over u -255.4..-249.8, railing to 12.70, and 4
  diagonal brackets. It is in `RAIL_DETAIL` with `cm_collide = 0`.

**E end**
- A side door near the S end, a wide 3-light and a narrow window on the 2nd floor, and two 1st-floor windows.
- The cream gable on the roof's end cap: one white-cased window, an AC box, white rakes.

**S wall E of 203** (u -246.5..-235.95): 3 bays of windows on each floor. These are **ASSUMED** (not surveyed).

**Dormers**
- N_B: one window W of centre.
- N_C: a pair of windows.
- S_1: one window.
- SE shed: 3 windows.
- All are cream with white-cased sashes and a white cornice cap.

**Cross gables**
- N, decorated: a pair of attic windows, 0.32 m white bargeboards, a collar tie and king post, and a finial at 18.95.
- S: one window and white rakes.

**Roofs:** a brick corbel cap on the chimney (18.42-18.58). No rooftop units (Google top-down).

**Sign:** `SIGN_1` reads "201", on the limestone transom over the Craig door. No tenant signs are legible in any of the
views; the task names Oliverio Hair & Nails and offices. The window placard (FOR RENT, APARTMENTS & OFFICES) is
temporary and skipped. A `(...)` note panel was not added, because there is no sign board to carry one.

Materials: the massing's `MAT_BrickRed`, `MAT_RoofShingle`, `MAT_RoofMembrane`, `MAT_SidingCream` and `MAT_TrimWhite`,
plus these shared names and values:
- `MAT_Glass` (dark, like 203/205)
- `MAT_Limestone`
- `MAT_LimestoneDark` (plinth)
- `MAT_DarkBronze` (storefronts, doors, main-block sash, downpipes)
- `MAT_RailSteel` (fire escape)
- `MAT_Concrete` (stoops, AC box)
- `MAT_MullionSilver` (mailbox panel, door pulls)

12 materials in all.

### Entrances

| Entrance | Faces | G (u, v) | World x, y | Sill | Grade | Approach |
|---|---|---|---|---|---|---|
| "201" corner suite (main retail) | S. Craig St sidewalk (W) | -264.5, 171.75 | -279.81, 145.48 | 7.02 | 6.68 | limestone landing + 1 step (2 risers 0.17); glazed double door, 0.08-0.16 m reveal |
| Offices / apartments (main hall) | Henry St sidewalk (N) | -252.6, 172.0 | -267.99, 146.88 | 7.05 | 6.61 | concrete landing (v 172.0-172.95) + 2 steps (risers 0.15, last ≤ 0.15) between brick planters (u -255.0..-253.95, -251.25..-250.2, top 7.36); flat white hood 9.55-9.75 on brackets |
| Side door | E side yard (toward 4612 Henry) | -235.95, 166.55 | -250.89, 143.06 | 6.95 | 6.79 | 1 concrete step (riser 0.16) |
| NE corner door (export pass, review defect 1) | E face, N end, stair to the Henry St sidewalk | -235.95, 171.25 | -251.34, 147.74 | 7.30 | 6.57 | concrete landing (v 170.55-171.95, u -235.85..-234.65) + 4 steps running N (risers 0.14, last 0.17) to v 173.15; black steel handrails both sides (RAIL_DETAIL, cm_collide 0). Direction (up to a ground-floor door) from the massing notes; Street View could not be re-checked in the export pass |

All four stoops are in `CRAIG_201_ENTRY`, so they collide. Every riser is ≤ 0.18 m.

### Landscape hand-off

- At the Craig/Henry corner (about world -282, 147): a street lamp with a blue CMU banner, a bus-stop sign, a bike
  rack, a USPS mailbox, and a parking sign.
- Hedges along the Henry St front (v 172.1-173.6, both sides of the entrance stoop) and along the Craig face S of
  the door.
- Trash bins in the E side yard (about world -249, 144).
- A street tree on Craig in front of the Craig face; a row of street trees along Henry.

### Checks

- `hero.mjs stats`: ok.
  - Triangles: 5,628 (budget 60k).
  - Collider 3,837 / 16k; shadow 228.
  - 53 objects, 12 materials; glass naming ok; signs ok.
- `hero.mjs verify`: unchanged apart from the IoU gate the massing already missed.
  - `iou_lidar_tolerant` 0.6404 (massing 0.6346); `iou_lidar` 0.5106.
  - Roof residuals: median 0.06 m, p95 0.38 m, bias -0.06 m.
  - Cells: `cells_model_only_beyond_1m` 0; `cells_lidar_only_beyond_1m` 169 (massing 171).
  - `model_max_z` 19.02 = `dsm_max_in_footprint`.
  - The export pass still needs `--accept-iou` (neighbours 203 S. Craig and 4612 Henry, plus street trees, as in the
    massing audit).
- Renders in `renders/facades/`, WORKBENCH, eye 1.6 m over the terrain, at the pano positions:
  - `v1_nw_corner`, `v2_henry_h200`, `v3_henry_h150` / `v3b`, `v4_east_h225`, `v5_craig_h40`, `v6_henry_far`.
  - They match the Street View layout: window rows, the entrance group, the fire escape, the oculus, the dormers, the
    N gable and finial, the chimney, and the cream top floor.

### Uncertainties (facades)

- **Floor and sill levels** come from Street View proportions (about ±0.2 m).
- **Window positions:**
  - The S wall windows are assumed.
  - The E end's ground-floor window positions are approximate.
  - The Craig upper windows are spaced evenly.
- **The N cross gable** has a pair of attic windows; one view suggests a taller and a shorter one (it may be a small
  oriel).
- **The fire escape** has no drop ladder modelled.
- **Render output path:** `render_view.py` resolves a relative `--out` against the drive root (`C:\blender\...`).
  Other lanes' renders sit there too. Pass absolute paths.
