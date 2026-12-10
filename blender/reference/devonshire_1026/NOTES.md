# 1026 Devonshire Road (`devonshire_1026`, OSM way/544174668): massing notes

CMU-owned single-family house, 1935, brick (workflow brief; ~198 m² floor area). It's a two-storey Colonial Revival
house on the W side of Devonshire Rd, facing E toward the street, between 1020 Devonshire (N, white painted brick,
attached garage) and the brick Tudor house on way/544174653 (S, across 1026's driveway). Trees hide nearly all of it
from above: a big street tree covers the front slope and the front lawn (crowns to z 34), and trees cover the back
yard (to z 23). Google 3D shows only canopy, so the forms come from the lidar where it reaches the roof and from
Street View (Sep 2023) for the front and N side.

## Frames and lines

- World: X east, Y north, Z = NAVD88 − 272 m. Ground: DEM 9.0–9.3 around the house (front lawn ~9.1, back yard
  9.1–9.3); the lot falls off to the W behind the back yard (6.8 at x 102, the WQED lot).
- Grid G (all numbers below): rotated +1.1° about O = (124, 160), so u ≈ x and v ≈ y here:
  `u = (x−124)cos + (y−160)sin + 124`, `v = −(x−124)sin + (y−160)cos + 160`. +u = E (street front), +v = N.
  Both main-roof planes rise at 1.1° / −178.8°, which sets this angle (src/fit.py).
- OSM is off. The outline is about 1 m too far N, and its rear (W) part is 1.3 m too far W. The lidar wins.
  Main block in world: SE corner (131.85, 155.10), NE (131.63, 166.15), SW (123.85, 154.95), NW (123.63, 165.99).

## Massing objects (`DEVONSHIRE_1026_MASSING`, src/massing.py, 12 objects, 160 tris)

| object | what | grid extents / heights |
|---|---|---|
| `M_Main_Walls` | main block walls, brick | u 123.75–131.75, v 154.95–166.00, z 8.42 (base, 0.5 m under the lowest DEM) – 14.48 |
| `M_Main_Roof` | side gable, ridge N–S, 38.0° (slope 0.781) | eaves u 123.45 / 132.05 at z 14.27, ridge u 127.75 z 17.63; gable triangles sit in the gable-wall planes v 154.95 / 166.00 |
| `M_CrossGable_Roof` | front-facing brick cross gable over the S half of the front | ridge along u at v 157.35, z 16.68, from u 129.0 (inside main roof) to the front wall u 131.75; N eave v 160.20 z 14.27; S rake foot on the S wall at z 14.65 |
| `M_Chimney_S` | exterior end chimney on the S gable | u 126.75–128.40, v 154.25–155.25 (0.7 m proud of the wall), top 18.30 |
| `M_Chimney_N` | exterior end chimney on the N gable (rises through the N wing roof) | u 126.80–128.25, v 165.70–166.65, top 18.15 |
| `M_Rear_Walls` | rear (W) two-storey wing | u 117.40–123.80, v 161.45–168.05; tops follow the roof |
| `M_Rear_Roof` (+ `M_Rear_Roof_Tie`) | asymmetric roof, ridge along u | S eave v 161.25 z 14.30 (13° slope), ridge v 164.47 z 15.06, N catslide (41°) to the eave v 168.30 z 11.75; u 117.15–124.10. The tie carries the ridge on into the main W slope at u 124.58 |
| `M_Wing_Walls` | one-storey N wing, white siding | u 126.30–131.00 (0.75 m back from the main front), v 166.0–168.95, top 11.88 |
| `M_Wing_Roof` | gable, ridge N–S | eaves u 126.0 / 131.3 at z 11.65, ridge u 128.65 z 13.85, to v 169.15 |
| `M_Canopy_W`, `M_Canopy_S` | back lean-to canopy in the inside corner (L, ~1 m deep, 0.15 m slab) | W leg u 122.5–123.75, v 158.15–161.45, z 12.06→12.60; S leg u 117.3–122.5, v 160.0–161.45, z 12.02→12.40 |

The rakes (0.20 m verges out to the lidar gable edges v 154.75 / 166.20, and the wing's to 169.15) are **not** in the
massing. The facade pass adds them as thin shingle slabs with rake boards.

## Elevations for the facade pass

Floor levels (Street View scaled to the 5.4 m grade-to-wall-top height): first floor ≈ z 9.55 (front stoop of
2 steps, ~0.4 m), second floor ≈ z 12.2, wall top 14.48, eave 14.27. The ground-floor windows have sills at
≈ z 10.2 and heads at ≈ 11.65. The second-floor windows have sills at ≈ 13.3 and heads at ≈ 14.2 (up to the eave).

**E (front, street, u 131.75)**, left to right (S→N). The v values are scaled from Street View along the front and
are good to ±0.3 m:
- Cross-gable bay v 154.95–160.2 is red brick on both floors, up into the gable. Ground floor: one double-hung
  window centred at v ≈ 157.5 (~1.1 m wide) with black louvred shutters. Second floor: one window centred at
  v ≈ 157.5 with a black iron window box under it. A small vent may sit in the gable peak (not legible).
- Front door: v ≈ 160.4–161.3 (white panelled door with sidelight trim and a white pilaster surround,
  v 160.1–161.7). A small white gabled hood/pediment sits over it, and a coach lantern hangs on the brick N of it.
- N part v 160.2–166.0: red brick on the ground floor up to ≈ z 12.0, white lap siding above to the eave. Ground
  floor: a wider double-hung window centred at v ≈ 163.6 (~1.3 m) with black shutters (v 162.4–165.1). Second
  floor: a small square window (≈ 0.55 m) at v ≈ 160.65 next to the cross gable, and a double-hung window with a
  window box at v ≈ 163.0–163.9. **A small front-facing wall gable / gable dormer sits over that window**
  (v ≈ 162.5–164.7, peak ≈ 1.1 m above the eave, white siding face, shingle roof). It is not in the massing: the
  street tree hides that part of the slope from the lidar.
- N wing front (u 131.0): white siding, one double-hung window with black shutters, black shingle roof eave at
  z 11.65.

**N (v 166.0)**: red brick gable end. There is a round oculus window in the gable under the ridge, and the exterior
chimney N stack is offset ~0.4 m W of the ridge. The one-storey white wing covers the lower part of the wall.

**S (v 154.95, driveway side)**: red brick gable end with the exterior chimney S stack straddling the ridge line.
Street View only shows it at a grazing angle, so window placement is unknown. Use two windows per floor on the
front-to-back module of the E front if needed.

**W (rear, u 123.75 / 117.4)**: never visible (trees, fence). Brick to match. The back canopy sits over a back door
in the inside corner, probably on the main block's W wall near v 159–160.

Roofs: dark grey asphalt shingle everywhere (`MAT_RoofShingle`). Gutters run along all eaves (Street View, front).
Materials: `MAT_Brick` (red-brown brick, rgb ≈ 0.42/0.17/0.13), `MAT_SidingWhite`, `MAT_RoofShingle`. Shutters
are black and trim is white.

## Lidar evidence (USGS 3DEP 2024, src/)

- `fit.py` / `edges.py`: the main W plane has 416 inliers, the main E plane 164 (mad 0.03). The ridge is level along
  v to 0.01 m. Edge percentiles give the W eave (u p0.5 123.46) and the gable verges (v 154.81 / 166.2). The E eave
  is under the street tree (last return u 131.84), so it is set symmetric to the W one (u 132.05).
- The cross gable shows as a level band z 16.5–16.7 across the E slope at v 157.0–157.8. The slopes fall to 15.7 at
  v 156.0 and 158.5 (grid.py at 0.25 m).
- Chimneys are flat-topped clusters z 17.95–18.47 (S) and 17.9–18.22 (N). Both reach past the gable verges.
- Rear wing: the S slope is a 13° plane with 163 inliers. The N slope falls 0.86 m/m to the eave at v 168.3.
- `ptcheck.py`: a model-vs-raw-return check on 1403 returns inside the plan gives median |r| 0.05 m, p90 0.35, p95 0.95
  (the p95 is from wall-face and eave returns). Another 742 returns sit > 1.5 m above the model, all tree crowns.

## Verify (`hero.mjs verify`, waiver)

cells_compared 18, roof_residual_median_abs 0.13, p95 0.467, cells_model_only_beyond_1m 0, iou_lidar_tolerant 0.43,
iou_osm 0.75. The IoU gate is waived (`--accept-iou`, stored in verify.json `iou_waiver`). The 6 m verify window is
mostly tree crowns and the two neighbours. `src/audit.py` sorts the 297 lidar-only cells:
- 197 are trees (spread > 1.2 m, p90 above the chimneys, or no planar fit).
- 85 are neighbours: 1020's garage starts at v 169.8, and way/544174653 is S of the driveway.
- 15 are other: a low, near-flat surface W of the back yard (u 104.5–113, v 163.5–170.5, z 11.4–13.1, irregular ±0.5 m
  cell to cell, no OSM building, hidden by canopy in Google 3D, most likely shrubs) and a 1.3 m strip at
  u 113.3–117, v 165.3–166.8, z 13.0–13.4 against the rear wing's W end (under a tree; could be a pergola or a small
  flat-roofed bump; no evidence of walls).

With trees and neighbours removed, the building-only tolerant IoU is 0.94 (all of the miss is those 15 cells). Only 18
DSM cells qualify for the residual because the DSM is canopy over most of the roof, so the point-level check above
is the stronger roof evidence.

## Uncertainties

- **Front wall line and cross-gable projection** (u 131.75): under the street tree. They are set from the
  symmetric eave with a 0.30 m overhang. Street View shows the cross gable flush with the front, maybe 0.1–0.2 m
  proud.
- **Front wall gable / dormer** over the N second-floor window: seen in Street View, but not in the lidar.
- The **rear wing roof** is unusual (shallow S slope, steep N catslide), but both planes fit cleanly. Nothing shows
  the rear walls; they are inset 0.25 m from the eaves.
- The **back canopy** is measured only at its outer edges, so its posts and depth are unknown. It may be a
  back-porch roof on posts.
- **Chimney bases**: modelled as exterior stacks from the ground. Only their tops are measured.
- West structure / shrubs (see Verify) are not modelled.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr–May 2024, QL1), via ref.json.
- Google Street View, Devonshire Rd, Sep 2023 (front and N side), and Google Maps 3D / top-down. Used as
  reference only: nothing was saved or traced.
- Year and material (1935, brick) are from the workflow brief (CMU property list).

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save), rebuilds every other child collection of `DEVONSHIRE_1026`
(`_FACADE_E/N/S/W`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`, `_SIGN_DETAIL`), adds box UVs (1 unit = 1 m), runs the lidar
check and saves. Every wall gets a skin 0.10 m proud of its massing face (brick, or white siding with 0.25 m lap
lines), with the openings recessed back to the glass at 0.03 m. The massing stays the shadow / collider source.
2841 triangles, 7 materials: `MAT_Brick`, `MAT_RoofShingle`, `MAT_SidingWhite`, `MAT_TrimWhite`, `MAT_Glass`,
`MAT_MullionDark`, `MAT_Concrete`. All of them are shared hero names and values.

**Massing changes made in this pass** (massing.py; backup `src/massing_prefacades.py.bak`, old .blend in
`src/_pre_facades.blend.bak`):
- `M_Main_Roof` is now four v segments (`M_Main_Roof`, `.1`, `.2`, `.3`). The 0.30 m front eave overhang is
  removed over the brick cross gable (v 154.95–160.2) and over the wall gable (v 162.75–164.35), because Street View
  shows those faces rising flush from the front wall with the fascia broken. The joint caps are white (they read as
  the eave returns). The no-overhang step at the wall plane is shingle.
- New `M_WallGable` is the front wall gable over the N 2nd-floor window. Its wall is v 162.75–164.35, centre 163.55,
  roof top 15.22 at the front, 45° rakes coming down to the main eave line, and a siding face. It runs back to
  u 131.15, where its ridge dies into the main E slope.
- 208 massing triangles. Verify is unchanged or slightly better (below).

**Street View (Sep 2023, reference only)**:
- pano 40.4464105,-79.9438038 (world 143.9, 156.6), heading 270: front head-on. Horizontal scale is 68.9 px/m on the
  11.05 m front. Heights run from the eave (14.27) to the grade at the wall (9.1).
- pano 40.4465888,-79.9438131 (143.1, 176.4), heading 235: NE corner, N gable, N wing.
- pano 40.4463232,-79.9437989 (144.3, 146.9), heading 300: SE corner, S gable.
- Note: the Maps URL `NNy` is the *vertical* fov. To match it in render_view.py at 1536x639, use lens 20
  (40y) or lens 13 (60y).

**E front (u 131.75)**, as measured head-on:
- Cross gable (brick to its rake): ground 1/1 window, glass v 156.80–158.28, z 10.25–11.58, with 0.62 m black
  louvred shutters. A semicircular blind rowlock brick arch over it springs at 11.62 (span 1.74, crown 12.48).
  2nd-floor 1/1 window v 156.82–158.27, z 13.28–14.20, with a black iron window box under it.
- Front door: black panelled leaf with a glazed top, v 160.40–161.40, z 9.55–11.58. White pilaster surround
  v 160.12–161.68 with an entablature to 12.07. Small gabled hood v 159.97–161.83, peak 12.89, 0.62 m deep: white
  cornice and tympanum, black shingle.
- House number "1026" reads down the N pilaster. It is `SIGN_1`, text `1\n0\n2\n6`, z 10.86–11.34.
- Coach lantern at v 162.0, z 10.9–11.4.
- Concrete stoop to 9.52, plus one step down to grade 9.08.
- N part: brick to z 12.00, then white lap siding to the frieze, with a white water-table board at 12.0. Ground 1/1
  window glass v 162.92–164.32 with 0.60 m shutters. Small square window v 160.49–161.05, z 13.40–14.06. Wall-gable
  window v 163.13–163.98, z 13.25–14.13, with a window box. White frieze 14.11–14.27 (broken at the wall gable),
  corner board at the NE corner.
- White downspouts at the SE corner (v 155.05) and the NE corner (v 165.88).

**N (v 166.0)**:
- Octagonal attic window, r 0.32 plus a 0.09 white frame, at u 130.2, z 13.7 (NE oblique: E of the chimney, at the
  2nd-floor level).
- ASSUMED: one window a floor at u 125.05, in the gap between the rear wing and the N wing.

**S (v 154.95)**: 2nd-floor window at u 129.65 (SE oblique). ASSUMED: the ground window under it (shrubs) and one
window a floor W of the chimney (u 125.2).

**N wing (siding)**:
- E window v 166.93–167.98, z 10.25–11.35, no shutters (head-on and NE oblique: dark blinds).
- N window at u 129.9 (NE oblique).
- W window ASSUMED.

**Back (never seen; all ASSUMED)**:
- Main W wall: back door v 159.75 (sill 9.24) under the canopy, with a concrete step. Windows at v 156.8 (both
  floors) and v 159.75 (2nd floor).
- Rear wing: two windows a floor on S, one a floor on W plus a ground window under the catslide, two ground windows
  on N, one on E.
- Canopy: four white 0.10 m posts at the L's outer corners and mid-span, with a white fascia.

**Roofs**:
- Main gable rakes: 0.20 m shingle slabs out to the lidar verges v 154.75 / 166.20, with white rake boards and
  soffits. The S rake stops at the cross-gable front rake.
- Cross gable and wall gable: 0.20 m front overhang slabs with white rake boards.
- White fascia and K-style gutters on every eave: the main front between the gables, the main back S of the rear
  wing (fascia only on the NW corner over the catslide), both rear-wing eaves and both N-wing eaves.
- White rake boards on the rear wing's asymmetric W gable and the N wing's N gable.
- Chimney caps: corbelled brick course, concrete cap, and two flue tiles each (tops +0.16).

**Renders** (`renders/facades_*.png`, EEVEE, REF hidden):
- `sv_front`, `sv_ne` and `sv_se` match the three Street View views above.
- `close_front` is a 6 m eye-level view of the door.
- `back_sw` is the back.
- Compared with Street View, the openings, the brick / siding split, the hood, the wall gable and the N gable
  octagon all line up.

**Verify after the pass** (`hero.mjs verify`, same IoU waiver):
- cells_compared 18; roof_residual_median_abs 0.13, p95 0.467, bias −0.119; cells_model_only_beyond_1m 0.
- iou_lidar 0.3277, iou_lidar_tolerant 0.4451 (massing: 0.4318), iou_osm 0.74.
- model_max_z 18.46 (the flue tiles).

**Facade uncertainties**:
- Everything W of the front plane except the S 2nd-floor window, the N octagon and the N wing windows.
- The S ground floor (shrubs).
- The canopy posts.
- The hood depth (±0.15 m).
- Window heights are read off one head-on view with a 5° pitch (±0.1 m).
