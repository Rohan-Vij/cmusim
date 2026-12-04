# Residence on Fifth (`residence_on_fifth`, OSM way/739910512)

Notes from the massing pass, for the facade pass. Script: `src/massing.py`. It is re-runnable: it rebuilds
`RESIDENCE_ON_FIFTH_MASSING`, runs the lidar check and saves. Analysis helpers in `src/`:
- `ana.py`: one import gives `zs()` (z percentiles in a G box), `edge()` (per-slice edge extremes) and `grid()`
  (coded height grid). Use it instead of the one-shot scripts, which are slow to start here.
- `grid.py`, `fit.py`, `zstat.py`: the one-shot versions.
- `iou_cells.py`: map plus tree/flat classification of verify's lidar-only cells. Run it with
  `uv run --project pipeline python ...` because it needs shapely.

`_pts.npy` is the ref.json point cloud.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Building grid G is rotated +5.5 deg CCW (the Fifth Ave grid; N, S and E edge spreads are smallest at 5.5):
  `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`.
  u runs east along Fifth Ave and v runs north. The Fifth Ave face is the high-v face. All coordinates below are
  G (u, v) unless marked world.
- Compass: +v points to bearing 354.5. Looking at the front from Fifth Ave means looking along -v, bearing 174.5.

## The building (sources)

- 4700 Fifth Ave at S Neville St. Built as senior housing (a late-20th-century brick slab block). CMU bought it
  in May 2010 and opened 31 three-student apartments that fall. Phase II (summer 2011, $1.4 M, rezoned to very-high
  density) added 20 more apartments. Today it is first-year apartment housing for 126 residents, with the CMU
  Pantry, lounges, a fitness room and a movie room.
  https://www.cmu.edu/piper/briefs/2011/june/construction.html ,
  https://cmu.edu/housing/our-communities/residences/res-on-fifth.html
- Floors per CMU Housing: first floor (lounges), Mezzanine (rooms M1xx), floors 3, 4 and 5 (rooms 3xx, 4xx, 5xx).
  The postal address is "4700 Fifth Avenue, Second Floor". OSM gives `building:levels=6`. Architect not found.
- OSM neighbours: no other building or `building:part` way touches the footprint. `data/raw/osm.json` has only
  streets, footways, the surface lot to the E and the CMU campus polygon. So `hideProcedural` stays empty; the
  hero replaces only way/739910512.
- Google Maps 3D obliques (reference only; 8 headings plus top-down, Dec 2026) and Street View from Fifth Ave
  (Sep 2026):
  - Walls: plain red brick, five brick storeys with punched windows in pairs and singles.
  - Base: on the Fifth Ave side, a light cream concrete base storey with dark-framed glazing and a dark spandrel band.
  - Pilasters: slim light-concrete pilasters / columns stand at regular bays on the N, S and E faces. They run from
    grade up through the brick to about the top floor, read as "white vertical strips" from the air, and carry the
    base-storey front.
  - South side: the base storey shows as a light band above the lower south grade.
  - Roof: flat, light grey-white membrane, with a light coping on a low parapet.
  - Rooftop: a red brick penthouse, a white air handler with 8 fans, small units and a few vent stacks.
  - Entrance: a flat cream canopy with a dark fascia on two light square posts, on Fifth Ave left of centre.

## Plan (lidar, `edge()` at TH 5.5, roof points z 18-27, p50 [p10..p90] per 1 m slice)

| Edge | G value | note |
|---|---|---|
| Fifth Ave (N) face | v 229.46 [229.35..229.65] | OSM ~0.6 m north |
| S face | v 203.02 [202.87..203.14] | |
| E face (surface-lot side) | u -66.91 [-67.01..-66.79] | |
| W face (S Neville side), oblique | u = -0.2281 v - 57.403 (resid +-0.16) | 12.85 deg off the grid, parallel to OSM |

- Corners (G -> world): SW (-103.71, 203.02) -> (-122.69, 192.14); SE (-66.91, 203.02) -> (-86.06, 195.67);
  NE (-66.91, 229.46) -> (-88.59, 221.99); NW (-109.74, 229.46) -> (-131.23, 217.89).
- Face lengths: N 42.83 m, S 36.80 m, E 26.44 m, W 27.12 m. It is a trapezoid; the W face is the only oblique one.
- Wall returns are flush with the roof edge. There is no cornice overhang that the lidar can resolve. The facade
  skin can sit on the massing planes; keep relief (pilasters, sills, coping) within ~0.2-0.3 m.

## Heights

- Ground (DEM):
  - Fifth Ave sidewalk 5.08-5.42 (5.1 at the canopy). The site falls about 2.3 m to the south.
  - S side 2.74-3.52 (lowest at the SW).
  - E side 3.5 (S end) to 5.0 (N end).
  - W side 3.2 (S half) to 5.2 (N end).
- Massing base `z_ground` = 1.79 (min ground - 1 m, buried).
- Roof membrane 23.46 (p50 23.43-23.47 across the roof, 23.53 in the outer metre). The parapet / coping rises
  to 23.80 over the outer ~0.4-0.5 m (S p50 23.82, E 23.78, N 23.73), so it is a low curb with coping. The massing
  ring is 0.40 m wide from 23.36 to 23.80.
- Height: 18.4 m from the Fifth Ave sidewalk to the roof, 20.3-20.7 m from the S grade.
- Storeys (estimate, no section found): from Street View, a tall cream base storey plus five brick storeys.
  - From Fifth Ave: base 5.1 -> ~9.4 (the canopy top 9.3 lines up with the base-storey head / brick start).
  - Brick floors: ~9.4 -> 23.46 = 14.1 m / 5 = 2.8 m each.
  - On the S side the base is ~2.3 m taller (the lower "first floor" plus the mezzanine sit under the Fifth Ave
    level).
  - Check these against the window rows in Street View before fixing levels. The CMU floor numbering (1, M, 2?, 3,
    4, 5) does not map one-to-one onto the five brick rows I counted.
- Lighting `floorHeight` suggestion: 2.8.

## Rooftop (objects in `RESIDENCE_ON_FIFTH_MASSING`)

| Object | G box | top | note |
|---|---|---|---|
| `M_Penthouse` | L: u -90.09..-76.66, v 213.05..216.11 + u -90.09..-81.51, v 216.11..219.45 | 27.05 (p95 27.16-27.32) | red brick, flat roof; NE quarter cut out |
| `M_PenthousePad` | u -81.51..-76.69, v 216.11..219.38 | 24.29 | low enclosure / equipment platform in the cut-out |
| `M_AirHandler` | u -83.84..-81.59, v 208.14..211.76 | 25.88 | white AHU with 8 round fans on top (imagery) |
| `M_UnitS` | u -88.60..-87.10, v 209.90..211.20 | 25.15 | small white unit |
| `M_UnitW1` | u -91.80..-90.09, v 218.45..219.15 | 25.90 | unit on the penthouse W wall |
| `M_UnitW2` | u -92.40..-91.40, v 215.00..217.30 | 24.85 | duct / unit W of the penthouse (sparse points) |

There are vent stacks to z 29.9 on the penthouse roof (13 points, about u -81..-79, v 213-214) plus scattered
roof vents at ~23.7-24.0. They are not modelled; the facade pass can add thin stacks.

## Fifth Ave entrance canopy

- `M_Canopy`: u -88.03..-84.43 (3.6 m wide), from the wall out to v 234.12 (4.66 m deep). Top 9.28 (p50),
  underside ~8.90. Clear height above the 5.1 sidewalk is ~3.8 m.
- World centre at the wall (-107.83, 220.14), outer edge centre (-108.27, 224.78).
- `M_CanopyPost0/1`: 0.35 m square posts at the two outer corners, z 4.41 -> 8.90.
- Street View: cream soffit / slab with a dark fascia band and light square posts. The main entrance doors are
  under it, in the glazed base storey.

## Elevations (for the facade pass)

- N (Fifth Ave, 42.8 m):
  - Cream concrete base storey with dark-framed storefront glazing and a dark band at its head.
  - Five red-brick storeys above with punched windows (dark frames, light sills).
  - Light concrete pilasters at regular bays (about 6 across) running full height.
  - The canopy is left of centre (u -88..-84; the face runs u -109.7..-66.9).
  - Street trees hide much of the face from the street.
- S (36.8 m): the same brick and pilaster rhythm, with a taller light base band (lower grade). It faces the
  Central Catholic grounds and a service drive.
- E (26.4 m): brick and pilasters. It faces the surface parking lot; the lower level is exposed toward the S end.
- W (27.1 m, oblique, S Neville St): brick with punched windows. Trees screen most of it.
- Lettering: none was legible in the imagery. If a building name sign is added, use a `SIGN_<n>` panel with the
  real wording (real font glyphs via the runtime text renderer), never stroked boxes. Use a `(...)` note if the
  wording is unknown.

## Lidar check (`node scripts/hero.mjs verify residence_on_fifth`)

- Roof: residual median abs 0.04 m, p95 0.16 m, bias -0.01. `cells_model_only_beyond_1m` = 0, iou_osm 0.927.
- `iou_lidar_tolerant` 0.817 (`iou_lidar` 0.728) misses the gate (0.95) and the target. All 266 lidar-only cells
  are trees inside verify's 6 m ring. `src/iou_cells.py` with raw-point grids (`ana.grid`) shows:
  - 175 cells have rough z spread (tree crowns); 21 have no raw points (DSM smear).
  - The 70 "flat" cells are tree crowns too, on inspection:
    - Fifth Ave street trees N of both ends (v 230-237, z 12-16).
    - A tree line along the oblique W face (u -118..-108, z 6-17, mixed).
    - Trees and shrubs S of the building (u -103..-97 and -77..-70, v 195-199, z 5.5-12, mixed).
    - A low crown at the NW corner (u -115..-112, v 230-232, z 9-10, next to crowns at 16).
  - No structure outside the footprint is missing, and every roof cell is modelled.
- The export pass should therefore pass `--accept-iou` with this reason: "lidar-only cells are trees (iou_cells.py
  + raw-point grids): Fifth Ave street trees N of the building, the tree line along the oblique S Neville St (W)
  face, trees/shrubs S of the building; 0 model-only cells, roof median 0.04 m".
- Remaining worst roof cells: the 1 m max-surface DSM smearing the pad and penthouse edges (24.3 vs 23.46), and
  the vent stacks (27.9 vs 27.05).

## Uncertainties

- The exact storey heights and the base-storey height on each face; see Heights.
- Whether the base storey on Fifth Ave is recessed behind the pilasters. Street View suggests the glazing sits a
  little behind the column line; the lidar cannot tell.
- Pilaster count and spacing per face. Measure them from Street View in the facade pass.
- The "white strips" might be partly downspouts. Street View at the base shows real square columns, so they are
  treated as pilasters.
- The architect and construction year (senior housing, likely 1960s-80s) are unconfirmed.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; it re-execs `massing.py`, rebuilds every child collection, adds box UVs, runs the
lidar check and saves). 5,514 triangles, 7 materials, 120 punched windows, `SIGN_1` = "4700".

- **Evidence** (reference only, nothing saved or traced):
  - Street View Sep 2026, Fifth Ave: pano `S8fJRa07QilJ5HxAjS-p8g` (40.447091, -79.9468518; G u -91.9, v 242.1),
    headings 175 and 125.
  - Street View Nov 2020, the S service lane: pano `iLHSWl-Aph8-Dojy8xnEew` (40.4466779, -79.9467054), heading 354 at
    pitch 15 and 40; and pano `a73U4sR1ZlywGscjEQfP6A` (40.4467287, -79.9464672), headings 264 and 330 (SE corner, E face).
  - Street View Mar 2025, S Neville St: pano `09x59eHCOJqBA8dUlySNVw` (40.4468173, -79.9471366), heading 72. Trees are
    bare, so the W face is clear.
  - Google Maps 3D top-down (Dec 2026): roof vents, air handler, penthouse.
- **Storeys (corrects the massing estimate)**: four brick storeys, not five, on every face. The CMU numbering
  1 / M / 3 / 4 / 5 fits this: a ground floor plus a mezzanine in the base, then the brick floors (CMU's floors 3, 4, 5
  and one more). Heights come from the Fifth Ave pano. Its vertical fov is 90 deg (f = 347.5 px at 695 px), and the
  parapet (23.8) and the sidewalk (5.1) fix the camera at 11.9 m from the wall and z 7.06. The canopy top then reads
  9.38, against 9.28 from the lidar.
  - Brick underside `Z_B` 10.45. Belt courses at 13.6, 16.6 and 19.7, so floor lines are 10.45 / 13.52 / 16.59 / 19.66,
    at 3.07 m per storey. Windows are 1.25 x 1.40 m with the sill 1.18 m above the floor. **Lighting `floorHeight`: 3.07**.
  - Fifth Ave base: storefront 5.1-7.6, dark fascia 7.6-8.0, cream band 8.0-8.7 (the mezzanine floor), mezzanine
    ribbon glass 8.7-10.0, then a dark head band under the brick soffit.
  - S, E and W glazed box (S lane pano, with the parapet and the lane grade fixing the camera): brick plinth up to 5.6,
    bronze ribbon windows 5.6-7.05 (one segment per column bay), white panel band to 10.0, then a cream ledge.
- **Cantilever**: the brick block overhangs the base. Under the overhang, the Fifth Ave face is recessed 1.5 m and the
  N part of the S Neville face 2.0 m (the S Neville pano shows the soffit). `M_Main` is replaced by `M_MainUpper`
  (Z_B to the roof, the lidar outline, light concrete soffit) and `M_MainBase` (base ring `BASE_RING`, recessed). The
  roof fit is unchanged.
- **Columns**:
  - N and S faces: round light-concrete columns, 0.6 m across, standing half proud of the brick. They run from grade
    to the belt course under the top storey (19.8); the top storey has none, as in both panos. On Fifth Ave they stand
    free in front of the recessed base.
  - Column u centres, measured in both panos and averaged: -102.2, -95.9, -89.7, -83.35, -76.1, plus one at the E
    corner (-67.6). The N face has an extra one at the NW corner (-108.6), seen from S Neville St.
  - E and W end faces: a concrete grid. There are two square columns (W at s 10.3 and 18.4 from the NW; E mirrored from
    the S end) and exposed light concrete slab bands at the floor lines; the long faces have brick soldier courses
    instead.
- **Windows**: dark bronze frames and light sills, in punched openings.
  - N and S: a centred pair in each bay up to 7 m wide, two singles in a wider bay (the E bays of the N face), none in
    the narrow corner bays.
  - W: a single near each corner, a pair in the middle bay, and a triple unit in the lowest brick storey near the NW.
  - E: the same layout as W, without the triple.
- **Entrance**: the canopy is rebuilt with the lidar extent and a half-round front: dark fascia 8.90-9.22, a cream cap
  and soffit, and two light square posts. `SIGN_1` is a flat panel on the fascia apex with `text` "4700", the
  white numerals seen in Street View; the runtime draws them in a real font. Double glass doors are under it. There is
  no building-name lettering anywhere in the imagery.
- **Other base details**:
  - S face: the dark undercroft opening (u -96.4 to -90.7, top 4.4) and four louvre grilles in the plinth.
  - E face: a service door with a small dark canopy near the S end.
  - W face: the recessed part has a cream wall with two small mezzanine windows over a ribbon storefront.
- **Roof**:
  - A light coping 23.70-23.82 over the parapet, and a coping on the penthouse.
  - Penthouse: a door on its S wall and a louvre on its W wall.
  - 16 small mushroom vents (top 23.88), placed from the top-down imagery.
  - Three vent stacks on the penthouse (to 29.8, 29.2 and 28.2; lidar points reach 29.9).
  - 8 dark fan shrouds (2 x 4) on the air handler.
- **Lidar check** after facades (`hero.mjs verify`): roof median abs 0.04, p95 0.20 (was 0.16; the rise is the roof vents and
  the thin stacks, which the 1 m max-surface DSM does not resolve), bias 0.00, `cells_model_only_beyond_1m` 0,
  `iou_lidar_tolerant` 0.826 (was 0.817; the misses are still trees, see above), iou_osm 0.924. The IoU gate still
  needs the `--accept-iou` waiver at export.
- **Renders** (`renders/facades/`, WORKBENCH, eye 1.6 m above the DEM at the pano spots):
  - `front.png`, `south.png`, `se.png` and `west.png` match the panos: column rhythm, four brick storeys, the base layers,
    the canopy, the white band wrapping the SE corner, and the concrete grid on W.
  - `top.png` shows the roof.
- **Uncertain**:
  - The E face's column positions and window layout (only seen obliquely, from the SE).
  - The exact window pattern in the top storey: the panos suggest some pairs are offset from the lower rows.
  - The undercroft opening's height (the lane grade there is not well defined).
  - The round concrete planter drum at the W entrance (S Neville St) is left to landscaping.
