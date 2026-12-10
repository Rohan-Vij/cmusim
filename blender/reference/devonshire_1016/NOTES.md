# 1016 Devonshire Road (`devonshire_1016`, OSM way/544174660): massing notes

CMU-owned single-family house, 1920, brick (workflow brief; ~145 m² OSM footprint, OSM tags: 2 levels + 1 roof level).
It's a two-storey Colonial Revival house on the W side of Devonshire Rd and faces E toward the street. Neighbours:
1012 Devonshire (way/544174649) to the N, and 1020 Devonshire (way/544174662, white-painted brick, attached garage)
to the S, across 1016's driveway. 1016 has two hipped parts:
- a **north block**: red brick, square-ish, hipped roof at 35°;
- a **south wing**, set back 3 m from the front: two storeys, low 18° hipped roof, brick ground floor with the garage,
  white lap siding upstairs.

Trees cover the north block's NW corner (back-yard trees, crowns to z 25.8) and the yard W/SW of the south wing. The
front lawn has a small street tree and a big front tree NE. Most of the roof is clear in the lidar.

## Frames and lines

- World: X east, Y north, Z = NAVD88 − 272 m. Ground: DEM 9.1–9.3 around the house (front 9.1–9.2, back 9.3). The
  driveway S of the north block falls to 8.94 at the street end.
- Grid G (all numbers below): rotated +0.9° about O = (125, 197), so u ≈ x and v ≈ y here:
  `u = (x−125)cos + (y−197)sin + 125`, `v = −(x−125)sin + (y−197)cos + 197`. +u = E (street front), +v = N.
  The roof planes ascend within 0.2–2.1° of these axes (src/fit.py), and the OSM outline is drawn at 0.9°.
- OSM is off. Its north block sits **1.9 m too far N**: OSM N wall y 205.1, but the lidar N eave is v 203.45 and the
  N-wall returns are at v 203.15. Its S and E edges agree with the lidar to ~0.3 m. The lidar wins.
- North block walls in world: SE (131.17, 195.90), NE (131.05, 203.25), NW (121.25, 203.09), SW (121.37, 195.74).
  South wing S wall corners: SE (128.24, 189.55), SW (120.62, 189.43).

## Massing objects (`DEVONSHIRE_1016_MASSING`, src/massing.py, 8 objects, 108 tris)

All wall bases sit at z 8.44, 0.5 m under the lowest DEM cell near the house.

| object | what | grid extents / heights |
|---|---|---|
| `M_North_Walls` | north block walls, brick | u 121.35–131.15, v 195.80–203.15, top 14.22 (the soffit) |
| `M_North_Roof` | hipped roof, 4 slopes; 0.18 m fascia, flat white soffit | eaves u 121.05 / 131.45, v 195.50 / 203.45 at z 14.38 (0.30 m overhang). Ridge E–W at v 199.475, z 17.12, from u 124.85 to 127.40 (slopes: N/S 0.689, W 0.721, E 0.677) |
| `M_Chimney_W` | exterior brick chimney on the W wall, through the W eave | u 120.75–121.40, v 198.60–200.18, top 18.05 |
| `M_South_Walls` | south wing ground floor, brick (garage) | u 120.50–128.12, v 189.50–195.85, top 12.25 |
| `M_South_Walls_Upper` | south wing upper storey, white lap siding | same plan, z 12.25–14.26 |
| `M_South_Roof` | low hipped roof, 18°; 0.18 m fascia, white soffit | eaves u 120.20 / 128.42, v 189.20 at z 14.42. Ridge N–S at u 124.32, z 15.77, from the S hip apex v 193.31 N to v 197.57, where it dies into the north block's S slope. The W and E eaves run N to v 195.61. The closing N face lies 0.03 m under the north block's S slope |
| `M_Dormer` | small gabled dormer in the valley on the S wing's E slope; front (window) faces S | u 125.35–127.15, front v 196.05, runs back to v 198.95 (buried in the north roof). Cheeks to z 16.15, ridge along v at u 126.20, z 16.68. Bottom z 14.95 is buried |
| `M_BackEntry` | one-storey back entry on the W side, flat roof | u 119.55–121.40, v 193.55–197.60, top 12.12 |

The south wing's W eave (u 120.20) is 0.85 m W of the north block's W eave (u 121.05). Between u 120.20 and 121.05,
the S wing's roof gets a short N fascia along v 195.61. There, the S wing's closing face shows as a sliver of roof
that continues the north block's S slope.

## Elevations for the facade pass

Floor levels are estimated from Street View (Sep 2023) and scaled to the 5.1 m grade-to-eave height:
- first floor ≈ z 9.5;
- second floor ≈ z 12.25 (the brick/siding line on the south wing);
- soffit 14.2, eave 14.38.

**E front, north block (u 131.15, brick, v 195.8–203.15)**:
- Two full bays N of a narrow S bay.
- 2nd floor: a narrow double-hung window near the S end (v ≈ 196.6), then two double-hung windows with black
  louvred shutters (≈ v 199.3 and 201.6).
- Ground floor: a white-framed narrow opening at the S end (v ≈ 196.3; probably the front door or a side light), then
  a small 6-light window, then two double-hung windows with black shutters under the upper ones.
- A white downspout runs at v ≈ 198.0 from the eave to grade.
- The main entrance is not clearly visible (shrubs and the parked car). It may sit in the S bay next to the south
  wing, or on the N side. Check in Street View before placing it.

**E front, south wing (u 128.12)**:
- Ground floor: red brick with the garage. Two dark panelled garage doors (or one wide door split by a brick pier)
  span most of the width, v ≈ 190.0–194.8.
- Upper storey: white lap siding with two double-hung windows with black shutters (≈ v 191.4 and 193.8).
- The siding may sit 0.05–0.1 m proud of the brick (a small drip line at 12.25).

**S (v 189.5, toward 1020)**:
- The south wing's S end: brick ground floor, siding above. Only grazing views exist (a fence and tall shrubs sit
  between the houses).
- ASSUMED: one window a floor.

**N (v 203.15)**: red brick, two storeys, two double-hung windows a floor with black shutters (Google 3D from N).

**W (back)**: hidden by trees.
- North block: brick, with the exterior chimney at v 198.6–200.2.
- The south wing's W wall is behind the back entry.
- Back entry: one storey, flat roof at 12.12. The material is not seen, and white siding is ASSUMED. Returns at
  12.0–12.1 reach 0.8 m in under the S wing's W eave (oblique pulses). The roof therefore runs to the walls, but it
  could also be an open porch roof on posts.

**Roofs**: dark grey asphalt shingle (`MAT_RoofShingle`) on everything, with boxed white eaves, fascias and gutters
on all eaves (Street View).
- The dormer has white siding cheeks and face, a shingle roof and one window facing S.
- A thin white flue pipe and a small brick stub show near the valley in Street View (not modelled).
- The chimney is red brick and needs a cap in the facade pass.

Materials: `MAT_Brick` (red-brown, rgb ≈ 0.42/0.17/0.13), `MAT_SidingWhite`, `MAT_RoofShingle`. Shutters are black
and trim is white.

## Lidar evidence (USGS 3DEP 2024, src/)

- `fit.py` / `edges.py` (grid 0.9°):
  - North block: N plane z = 157.468 + 0.0027u − 0.7052v (209 inliers, mad 0.02), E plane z = 103.069 − 0.6730u
    − 0.0011v (139), W plane z = −70.631 + 0.7061u − 0.0020v (70). Edge percentiles: N v 203.38, E u 131.40,
    W u 121.14; the S eave E of the wing is at v 195.52. Raw ridge maxima are 17.03–17.07 at v 199.25–199.67 over
    u 124.6–127.6.
  - South wing: W z = −27.084 + 0.3302u + 0.0094v (167), E z = 57.307 − 0.3346u (150), S z = −45.275 − 0.0061u
    + 0.3197v (94). Eaves: W u 120.17, E u 128.42, S v 189.19, all at z 14.40–14.45.
- Wall position: only the N wall has returns under its eave (38 returns at v 202.99–203.29, median 203.14, z 10.8–13.1),
  which puts the N wall at 203.15. The other walls are set 0.30 m in from their eaves.
- Chimney: 11 returns at z 17.59–18.01 over u 120.86–121.42, v 198.68–200.10. No other chimney rises above the roofs
  in the lidar.
- Dormer: a max-z map at 0.25 m (`grid.py`-style) shows a gabled bump. It peaks at 16.6–16.7 at u 126.0–126.25 over
  v 196.5–198.5, and its cheeks are at ~16.15–16.2.
- `ptcheck.py` is a model-vs-raw-return check over the plan:
  - 1,300 scored returns: median |r| 0.030 m, p90 0.084, p95 0.115, bias −0.009, and 98.2 % within 0.3 m.
  - 64 returns lie > 1 m below the model and are counted separately: the N-wall face under the eave, the back-entry
    roof under the S wing's W eave, the SE shrub, and the parked car under the S wing's E eave. With them included,
    the median is 0.032 and the p95 1.29.
  - 109 returns lie > 1.5 m above the model, all tree crowns.

## Verify (`hero.mjs verify`, waiver)

| metric | value |
|---|---|
| cells_compared | 35 |
| roof_residual_median_abs | 0.136 m (target ≤ 0.15) |
| roof_residual_p95_abs | 0.467 m (target ≤ 1.0) |
| roof_bias_median | −0.136 m (the 1 m max-surface DSM reads high on slopes) |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.4036 |
| iou_osm | 0.77 |

The IoU gate is waived (`--accept-iou`, stored in verify.json `iou_waiver`). The 6 m verify window is mostly trees
and the two neighbours. `src/audit.py` sorts the 266 lidar-only cells:
- **160 trees**: z spread > 1.2 m, p90 above the chimney, or no planar fit over a 3×3 m block. They are the NW
  back-yard trees, the canopy W/SW of the S wing (566 returns, plane mad 0.61 m, z 12.0–20.7), and the front-lawn
  and street trees E.
- **106 neighbour cells**: within 2.5 m of 1020's or 1012's OSM outline.

None are unexplained, and building-only, the tolerant IoU is 1.0.

**The low dome at the S wing's SE corner** (u 127.25–130.3, v 187.5–191.1, z 12.3–12.9, highest in the middle)
looked like a gabled canopy in the z map. Street View (Sep 2023, from the street at heading 255) shows a tall shrub
plus a fence there between 1016 and 1020, and no roof. It is not modelled. The returns at z 10.8–10.9 E of the S wing
are the parked SUV in the driveway.

## Uncertainties

- **Wall lines** other than N are 0.30 m in from the measured eaves (Street View shows tight boxed eaves).
- **Back entry**: an enclosed room vs an open porch roof on posts, and its material, are both unseen. Its S end
  (v 193.55) is the last return.
- **South wing W wall**: back-entry roof returns reach u 121.0 under the W eave. The ground-floor W wall could be set
  back behind the back entry.
- **Dormer**: S-facing in Google 3D from the S. Its front-face position (v 196.05) is ±0.2 m.
- **Chimney base**: modelled as an exterior stack from the ground. Only its top is measured.
- **Front door** position (see above).

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr–May 2024, QL1), via ref.json.
- Google Street View, Devonshire Rd, Sep 2023:
  - pano near (143, 197), heading 270: front with the garage;
  - pano near 40.4466785,-79.9438183, heading 300: SE oblique of both parts;
  - pano near 40.4465888,-79.9438131, heading 320 and 255: S end and the gap to 1020.
- Google Maps 3D obliques from E, SE, NE, S, N and W, and top-down. Camera URLs are
  `@lat,lon,50a,35y,<h>h,45t` with the camera 50 m from the house. The landscape_context `120a` URLs open far too
  wide here.
- All Google imagery is reference only: nothing was saved or traced.
- Year and material (1920, brick) are from the workflow brief (CMU property list).

## Facades (src/facades.py, facade pass 2026-12-10)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of `DEVONSHIRE_1016`
(`_FACADE_E/N/S/W`, `_ENTRY`, `_ROOFS`, `_TRIM_DETAIL`, `_SIGN_DETAIL`). It then adds box UVs (1 unit = 1 m), runs the
lidar check and saves. Every wall gets a skin 0.10 m proud of its massing face: brick, or white siding with 0.20 m lap
lines. Openings are recessed back to the glass at 0.03 m, and the massing stays the shadow / collider source.
5,183 triangles, 37 mesh objects, 7 materials, all shared hero names and values: `MAT_Brick`, `MAT_RoofShingle`,
`MAT_SidingWhite`, `MAT_TrimWhite`, `MAT_Glass`, `MAT_MullionDark` (shutters, garage doors, lanterns), `MAT_Concrete`.

**The two open questions from the massing pass**:
- **Front door: on the N wall, not the street front.** The E front of the north block is two symmetric bays with no
  door. The walk from the street steps runs N of the house to a white panelled door in the middle of the N wall. It
  has white pilasters, an entablature, a pointed pediment, a black lantern E of it and two concrete risers (sill
  9.52, walk 9.22). The "white-framed narrow opening at the S end" in the massing notes is a side door on the north
  block's S wall, facing the driveway, beside the garage.
- **Back entry: an enclosed room.** Google 3D from the W / SW shows a light-coloured wall with a W window under the
  S wing's W eave, not an open porch on posts. It is modelled as white siding with a W window, a flat roof with a
  white fascia band, an ASSUMED storm door on its 0.95 m S face and a concrete step.

**Massing changes in this pass** (backups `src/massing_prefacades.py.bak` and `src/_pre_facades.blend.bak`):
- `Z_FLOOR2` 12.25 → 11.40. The siding upper storey of the S wing starts at ~11.45 over a white header band, and the
  garage door heads are at ~11.12 (head-on).
- `M_South_Walls` (the brick ground floor) now ends at `GAR_U` = 127.35 instead of 128.12. The garage front is set
  back ~0.77 m under a garrison overhang of the siding storey. The evidence:
  - From the SE, the side door and a brick pier show W of the siding corner.
  - Head-on, the garage doors scale ~8 % smaller than the siding above them.
  The roof is unchanged, so verify is unchanged.

**Street View (Sep 2023, reference only; camera positions fitted to known corners)**:
- pano `1wc_m4cRlclaZUnocZJ81w` (40.4467691,-79.943823; ≈ world (142.7, 195.5)), heading 270 at 50y and 268 at
  20y: the front head-on.
- pano `iXpqAYIyeWvDyfsk4i16Nw` (40.4468604,-79.9438264; ≈ (146.2, 206.2)), heading 235/240 at 50y and 30y: the NE
  corner, quoins, the N wall and the door.
- pano `BFR7Jaqn-nftC1xxLv6EtQ` (40.4466785,-79.9438183; ≈ (141.4, 188.3)), heading 300: the SE oblique, the
  overhang, the north block's S wall, the dormer, the W chimney top.
- Google Maps 3D from W (90h) and SW (45h): the back, the chimney and the back entry.

**North block E front (u 131.15)**:
- Two bays at v 198.07 and 200.88, mirrored about the ridge v 199.475. The S window glass is 197.65–198.49 head-on.
- White 6-over-6 double-hung windows 0.86 m wide: ground z 10.15–11.53, upper 12.59–13.95. 0.42 m black louvred
  shutters, brick rowlock sills, a thin white head trim.
- Raised brick quoins up both front corners and the NW corner: alternating 0.58 / 0.36 m blocks, 0.28 m high on a
  0.335 m course.
- A white downspout at the SE corner (on the S face).
- Not modelled: a small brown vent box between the floors at mid-front.

**North block N wall (v 203.15)**: shuttered 6/6 windows at u 129.9 and 124.2 on both floors, plus u 126.8 upstairs
over the door. Door u 126.35–127.25, z 9.52–11.60. Concrete stoop to 9.49 plus one step. ASSUMED downspout at the NW
corner.

**North block S wall E of the wing (v 195.8, u 127.35–131.15)**, from the SE oblique:
- White storm door u 127.57–128.37 at the inside corner, under the overhang's N end.
- Lantern at u 128.62.
- Small 6-light window u 129.69–130.45, z 10.55–11.53.
- Narrow 4-light 2nd-floor window u 128.61–129.23, z 12.69–13.95.

**S wing**:
- **E front**:
  - Upper: white siding with shuttered 6/6 windows at v 191.33 and 194.00, z 12.70–14.00.
  - White overhang fascia 11.16–11.42, white soffit boards under it.
  - Recessed brick ground floor with two dark panelled sectional doors (4 × 5 panels) at v 190.40–192.72 and
    193.24–195.56, head 11.12, split by a 0.5 m pier.
  - `SIGN_1` (text `1016`) on the lowest siding course at v 194.93–195.43, z 11.45–11.60: black numerals head-on.
    It is a plain siding-white panel, so the runtime draws the numerals. Default sign style; `data/signs.json` is a
    shared file and was not edited.
- **S face**: brick to 11.40, siding above, white band at the floor line. The upper siding is plain (SE pano, heading
  300; the export pass removed the assumed upper window). One ground-floor window at u 124.3 is ASSUMED (the shrub
  hides it in every view).
- **W face**: ASSUMED one window a floor at v 191.5, brick to 11.40, siding above, white band at the floor line.

**Roofs**:
- K-style white gutters on every eave. The north block W gutter breaks at the chimney.
- W chimney: corbelled brick course and a concrete cap, top 18.01 (export pass: brick top 17.95, no flue tile, so the
  cap meets the highest lidar return).
- The dormer gets a 6-light S window, white casing and rake trim.
- Roof vents (export pass): three dark 8-sided stacks with caps (0.24 m across, 0.30 m above the roof) at
  (123.8, 199.6) and (126.0, 200.0) on the north block and (124.2, 192.2) on the wing, from the satellite top-down
  (±0.5 m).
- The back entry's flat roof is `MAT_RoofMembraneDark` (export pass), which makes 8 materials.
- Not modelled: the thin flue pipe on the wing roof (SE pano; its position is not fixed by any view).

**Renders** (`renders/facades_*.png`, EEVEE, REF hidden, eye 1.6 m above the DEM, size 1536x639):
- `sv_front` (lens 16), `sv_ne` (28) and `sv_se` (16) match the three panos above. `back_sw` shows the back.
- Compared with Street View, these line up: the front bays and shutters, the brick / siding split, the garage pair
  and overhang, the N door, and the side door with the small window.

**Verify after the pass** (`hero.mjs verify`, same IoU waiver; ok):
- cells_compared 35; roof_residual_median_abs 0.136, p95 0.467, bias −0.136; cells_model_only_beyond_1m 0.
- iou_lidar 0.3139, iou_lidar_tolerant 0.4036 (unchanged), iou_osm 0.7654; model_max_z 18.27 (the flue tile).
- `hero.mjs stats`: 5,183 triangles, SHADOW 108 tris, COLLIDER 2,391 tris, all checks ok.

**Facade uncertainties**:
- The overhang depth (0.77 m ±0.4).
- The N-wall window positions (±0.3 m; a grazing 30y view).
- The window heights (±0.1 m).
- Everything ASSUMED above: the S wing S/W windows, the north block W ground window, the back entry door and step,
  and the NW / SW downspouts.
