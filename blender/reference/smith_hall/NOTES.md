# Smith Hall: massing hand-off notes

OSM way/27591104, slug `smith_hall`. Massing collection: `SMITH_HALL > SMITH_HALL_MASSING` in `blender/smith_hall.blend`
(14 objects, 172 tris). Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place.
The wall prism's bottom sits 1 m below the lowest bare-earth DEM cell under it (z 2.6).

Rebuild: `blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/massing.py`
(re-runnable, wipes and rebuilds `SMITH_HALL_MASSING`, saves). Analysis scripts, run with `uv run python` from `pipeline/`:
- `src/roof_fit.py`: the four-plane hip fit and the rooftop-object clusters
- `src/lidar_probe.py`: edges / box / hist / raster in grid G (`TH=2.5` env var)
- `src/classify_cells.py`: tree vs solid triage of the verify's lidar-only cells

## 1. What the building is

- A plain **rectangular block under a single hipped roof**, about 53.8 × 17.5 m at the walls.
  - It sits in the open south end of **Hamburg Hall's U** (Hamburg's west wing, central bar and east wing wrap it on the W, N and E).
  - The south side faces the Newell Garden and Newell-Simon Hall across a tree-filled lawn and paths.
- Same architectural family as Hamburg Hall, the former US Bureau of Mines Building A by Henry Hornbostel (1915).
  The evidence is the same green standing-seam hip roofs with deep eaves, the same buff brick, and the same ventilators.
  The site is part of the Bureau of Mines complex that CMU bought in 1985. **Smith Hall's own date, architect and
  original name were not found in published sources** (see §8). Treat the "Bureau of Mines era" reading as likely, not confirmed.
- In Google 3D its pin reads "Smith Hall (EDSH), Carnegie Mellon".

## 2. Plan grid

All walls follow one grid G: u along **TH = 2.5°** (CCW from east; the long axis, roughly ENE), v = 90° further (NNW).
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. The fit chose 2.5° because both eave lines are constant in v
along their whole length at 2.5°, while at 2.0° they drift 0.4 m.

| Line | G value | Source |
|---|---|---|
| Eave edge W / E | u −36.60 / 19.42 | raw roof-point extents (constant ±0.07 along every scanline) |
| Eave edge S / N | v −124.18 / −104.46 | raw roof-point extents |
| **Wall face S** | v −123.10 | 153 wall-height returns (z 5.5–12) in the bin v −123.25…−123.0 |
| **Wall face N** | v −105.60 | 426 wall-height returns in v −105.75…−105.5 |
| Wall face W / E | u −35.50 / 18.32 | **assumed**: the same 1.1 m overhang as S/N (the lidar has almost no end-wall returns) |
| Ridge | v −114.34, u −27.72 … 10.59 | intersection of the fitted planes |

World corners (x, y):

| | SW | SE | NE | NW |
|---|---|---|---|---|
| Walls | (−30.10, −124.53) | (23.67, −122.18) | (22.91, −104.70) | (−30.86, −107.05) |
| Eaves | (−31.15, −125.66) | (24.82, −123.21) | (23.96, −103.51) | (−32.01, −105.96) |
| Ridge ends | W (−22.71, −115.44) | E (15.57, −113.77) | | |

The OSM outline (54.3 × 18.1) lies within about 0.8 m of the modelled walls. It is shifted slightly east, as the ref notes warn.

## 3. Levels

| Z (local) | What | Source |
|---|---|---|
| 3.6 – 4.3 (median 4.07) | grade all round: flat lawn / paving S, service lane W, courtyard N, path E | DEM |
| ~6.9 | terrace deck **west of the west end** (x −40…−32, y −113.5…−105.5). **Not Smith Hall** (see §6) | raw points |
| 12.50 | eave soffit (model; fascia assumed 0.25 m deep) | assumed |
| **12.70** | eave line, all four planes (fit 12.68–12.70); model 12.75 (see §7) | lidar plane fit |
| **15.97** | ridge; model 16.02 | lidar plane fit |
| 15.3 – 16.9 | ventilator boxes, hatch, chimney top 16.59 | raw points |

- Wall height from grade to the eave is about **8.7 m**.
- Obliques show **three rows of windows** on the long elevations, which is tight for 8.7 m (about 2.9 m a storey).
  Two readings fit:
  - (a) three low storeys of about 2.9 m with the ground floor near grade, or
  - (b) a raised basement / half-sunk lower floor plus two storeys.
  **The facade pass must settle this at street level** (Street View from the south paths and the west lane).
- Working assumption until then: floor lines at about 4.3 / 7.2 / 10.0, with a sill band at the base.

## 4. Roof (lidar-exact)

- A **hip roof** of four planes. Median |residual| of the raw points to the fit is 0.015 m, and p95 is 0.083 m including the rooftop objects.
  - Long slopes (S and N): **18.4°** (rise/run 0.332). Run 9.84 m (S) / 9.88 m (N).
  - Hip ends (W and E): **20.3°** (0.371). Run 8.88 m (W) / 8.83 m (E). The hips are steeper than the long slopes.
- **Eave overhang about 1.1 m** on S and N (measured). E and W are assumed the same.
  The deep eave and fascia are what Hamburg Hall has too (Hamburg's is 1.7 m).
- The ridge is sharp: there is no continuous ridge cap or ridge vent in the points.
- **Material**: green standing-seam metal (verdigris / patinated-copper colour), seams running down the slope.
  It is identical in colour and seam pitch to Hamburg Hall, so reuse **Hamburg's roof material/colour** in the facade
  pass for consistency. Hamburg's review settled on about (0.08, 0.30, 0.22) linear.
  The massing uses `MAT_MetalRoof` (0.22, 0.48, 0.40). Rename or match it to Hamburg's roof material (`MAT_CopperRoof`)
  so the runtime shares it.
- Fascia / cornice: `MAT_Trim`, cream. Imagery shows a light fascia line under the green roof edge.

### Rooftop objects (massing objects, `MAT_MetalPanel` except the chimney)

Boxes are the raw-point extents of clusters more than 0.35 m above the roof. Tops are the highest return.
In imagery they read as **square louvred ventilator housings** (white / light grey) and a few small pipe vents.

| Object | u0…u1, v0…v1 (G) | world centre (x, y) | top | note |
|---|---|---|---|---|
| `M_RoofVent_SW1` | −28.02…−26.02, −117.46…−115.63 | (−21.9, −117.6) | 16.47 | S slope by the W hip apex |
| `M_RoofVent_SW2` | −23.26…−21.86, −117.42…−115.66 | (−17.5, −117.4) | 16.44 | S slope |
| `M_RoofVent_SE` | 2.47…4.53, −117.43…−115.73 | (8.6, −116.3) | 16.47 | S slope |
| `M_RoofVent_NW` | −21.20…−19.30, −113.40…−112.20 | (−15.3, −113.6) | 16.86 | N slope |
| `M_RoofVent_NC` | −2.40…−0.45, −113.40…−112.20 | (3.5, −112.8) | 16.80 | N slope |
| `M_RidgeVent_W/C/E` | u −24.4…−19.4 / −2.5…−0.4 / 4.4…7.4, v ≈ −114.8…−113.9 | on the ridge | 16.45–16.55 | low housings straddling the ridge; sparse points, less certain |
| `M_RoofHatch` | −10.28…−9.28, −111.08…−110.05 | (−4.9, −110.9) | 15.26 | flat white hatch / skylight, N slope (white square in imagery) |
| `M_RoofPipe_S` | −3.31…−2.49, −117.95…−117.13 | (2.2, −117.6) | 15.89 | pipe vent |
| `M_RoofPipe_E` | 13.29…14.00, −114.74…−113.98 | (18.6, −113.7) | 15.61 | pipe vent on the E hip by the apex |
| `M_Chimney` | −16.10…−14.97, −106.52…−105.40 | (−10.9, −106.5) | 16.59 | **brick chimney stack** at the N eave, 3.5 m above the roof; seen in the N obliques as a tall stack on the north slope west of centre |

The vents are modelled as boxes from z 13.5, buried in the roof. The facade pass can replace them with proper
louvred housings and round pipe vents. They are below 2 m and could go to a `_ROOF_DETAIL` collection with `cm_collide = 0`.

## 5. Elevations (for the facade pass)

Materials on all walls:
- **Buff / tan brick** (`MAT_Brick`, massing colour (0.78, 0.66, 0.48)), matching Hamburg Hall's light buff brick.
  Hamburg uses `MAT_BuffBrick` (0.80, 0.72, 0.56). **Use the same material name and colour** unless street level shows a difference.
- Window surrounds and sills look lighter (stone / cast stone).

### 5.1 South (main open side, faces Newell Garden / Newell-Simon), heading 182.5°, wall (−30.10,−124.53) → (23.67,−122.18), 53.8 m

- Three window rows. The wall is articulated by **brick piers / pilasters**, with recessed bays between them, each holding window groups (paired or tripled sash).
  - From the S oblique the rhythm is a regular bay of about **4 m**, giving about 13 bays (estimate).
- Large trees stand in front (x −28…+20, y −126…−135) and hide the lower floor in every oblique.
- **Entrance**: not resolved from the air. The centre of the S face is the likely main door. The lidar shows nothing projecting (no porch or canopy). Check Street View.

### 5.2 North (courtyard, faces Hamburg's rotunda and auditorium terrace), heading 2.5°, wall (22.91,−104.70) → (−30.86,−107.05)

- Three window rows (two visible above Hamburg's roofs in the steep obliques). Window groups are regular and paired.
- The brick **chimney** rises at about x −10.9. It may be a stack built into the wall: the lidar points straddle the wall line.
- Hamburg's **Teresa Heinz Rotunda** (half-cylinder, R 11 m, centre (−4.8,−87.7), reaching y ≈ −99) and its terrace
  (deck at 6.4–7.2) come within about 3–5 m of this face. The space between is a narrow service courtyard with parked cars and bins.
  A stair / deck with railings sits at the NE between the rotunda and Smith (seen in the NW oblique).

### 5.3 West end (service lane between Smith and Hamburg's west wing), heading 272.5°, wall (−30.86,−107.05) → (−30.10,−124.53), 17.5 m

- Windows in 3 rows, under the W hip.
- The raised **terrace at ~6.9** (x −40…−32, y −113.5…−105.5) abuts the NW part of this end. See §6.

### 5.4 East end (path toward the Gates / Hillman side), heading 92.5°, wall (23.67,−122.18) → (22.91,−104.70), 17.5 m

- About **6 windows across** the top row in the E oblique, under the E hip. Hamburg's east wing is about 8 m to the east.

## 6. Left out, and uncertainties

- **West terrace at z ~6.9**: x −40…−32, y −113.5…−105.5 (G u −45…−36.6, v −111.6…−104). It is a flat deck, about 2.9 m above the lane,
  continuous with Hamburg's auditorium terrace to the north.
  - Neither OSM building owns it.
  - Hamburg's notes leave it to landscaping (as "courtyard terrace SW").
  - It is not part of Smith Hall, so it is not modelled here. It accounts for 12 of the lidar-only cells.
  - **Integrate should flag it**: nobody models it at present.
- **End-wall positions** (u −35.50 / 18.32) assume the measured 1.1 m S/N overhang. They are good to about ±0.3 m.
- **Storey count / floor heights** are unresolved (§3). **Entrances** are unknown.
- **Building facts** (year, architect) are unverified.

## 7. Lidar check

`node scripts/hero.mjs verify smith_hall` → `hero/verify.json`:

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.111 m** | ≤ 0.15 ✔ |
| `roof_residual_p95_abs` | **0.161 m** | ≤ 1.0 ✔ |
| `cells_model_only_beyond_1m` | **0** | 0 ✔ |
| `iou_lidar_tolerant` | **0.850** | ≥ 0.97 ✘ (gate 0.95 ✘, **needs `--accept-iou`**) |
| model_max_z / DSM max in footprint | 16.86 / 16.86 | |

**Roof bias.** The raw-point plane fit is exact (median 0.015 m). Against the 1 m max-surface DSM, though, the fit reads
0.160 m low on every sloped cell (p25 0.147, p75 0.171). That equals 0.5 m × tan 18.4° = 0.166: the DSM stores the
highest point of each cell, which on an 18° slope is the uphill half-cell edge. The model roof is therefore lifted
**ROOF_LIFT = 0.05 m** above the fit, to the standing-seam rib tops. That brings the median to 0.111, and it stays inside
the rib height. Set `ROOF_LIFT = 0` in `massing.py` to model the raw fit exactly (median then 0.161).

**IoU.** Smith Hall is small and ringed by trees and neighbours, so the 6 m buffer is dominated by non-building cells.
All **218 lidar-only cells** were triaged against the raw points (`src/classify_cells.py`):

- **133 tree crowns**: returns penetrate, with a 10–90 % z spread over 1 m. 106 are in the S garden trees (y −126…−135) and 27 are N.
- **19 no-return / interpolated cells** (S 15, N 4).
- **About 44 cells are Hamburg Hall's auditorium terrace**: the deck at 6.4–7.2 m, x −35…−12, y −104…−100.
  Hamburg's hero models it (`M_Auditorium*`, x −38…−10, y −104…−89).
- **12 cells are the unowned west terrace** (§6).
- **About 10 S "solid" cells** have only 2–14 returns spread from 7.5 to 16 m: these are sparse tree crowns too (x 4–21, y −125…−129).

None of these is Smith Hall. Without the vegetation, no-return and neighbour cells, the tolerant IoU is about **0.99**.
The only remaining misses are the 12 west-terrace cells.
**Suggested waiver text:**
`--accept-iou "S garden trees + Hamburg auditorium terrace + unowned W terrace (6.9 m) fill the 6 m buffer; 0 building cells missed (src/classify_cells.py)"`.

## 8. Sources

- 2024 USGS 3DEP lidar (PA_17County_D24, QL1) via `ref.json`: every plan and height number.
- Google Maps 3D obliques (headings 0, 45, 135, 180, 270; viewed only, never saved).
  The top-down and SE views did not load (render stalls). Used for materials, roof form, ventilators, chimney and window rows.
- Wikipedia, "Main Building, U.S. Bureau of Mines" (https://en.wikipedia.org/wiki/Main_Building,_U.S._Bureau_of_Mines):
  Hamburg Hall = Building A, the complex bought by CMU in 1985.
- CMU CDFD building list (https://www.cmu.edu/cdfd/buildings/building-list.html): Hamburg Hall by Henry Hornbostel, 1915.
  **It has no Smith Hall entry.**
- `blender/reference/hamburg_hall/NOTES.md` for the shared material vocabulary and the neighbouring geometry.

## 9. Facades (pass 2)

Rebuild: `blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/facades.py`
(re-runnable after `massing.py`; rebuilds `SMITH_HALL_FACADE_{SOUTH,NORTH,WEST,EAST}`, `SMITH_HALL_ROOFS`,
`SMITH_HALL_DETAIL` and re-derives `M_MainBlock`, then saves). Result: 42 objects, **9,754 tris**; `hero.mjs stats` ok
(SHADOW 188/3000, COLLIDER 1,060/8,000, glass naming ok, `SIGN_1`).

### Street-level evidence (viewed only, never saved)

- Google Street View, Sep 2023, south path at about (−19.3, −129.1) and (10.6, −132.9), looking north at the S face.
- Google Street View, Jul 2007, west lane at the NW corner (−35.5, −105.0), looking south along the W end.
- User photosphere, Dec 2012, south path at about (−4.7, −140.5), looking E and W along the S face.
- Gates Center roof photosphere (Sep 2022): green standing-seam hips, white louvred ventilator boxes, dark gutter line.

### What that settled

- **Two storeys, not three.** Every street view shows two rows of windows; the "three rows" read from the obliques
  was wrong (probably the gutter line). Floor-to-floor about 4.05 m. This answers the §3 question; ignore the 3-row note.
- **Brick**: pale buff, nearly cream in sun, plain (no pilasters, piers or banding). Uses Hamburg's `MAT_BuffBrick`.
- **Windows**: dark-green frames (`MAT_WindowFrameGreen`, Hamburg's), dark glass (`MAT_Glass`), cast-stone sills.
  Wide units are 3 lights (narrow casement | wide fixed | narrow casement) under a transom, about 2.3 × 2.3 m.
  Each long face also has a single narrow window (0.9 m) near each corner.
- **Rhythm (long faces)**: narrow window centred 1.6 m from each corner, then 14 bays of 3.40 m (3.10…50.70 along the wall).
  Upper windows sit directly above the lower ones.
- **Main entrance**: the S face, 4th bay from the west (wall-local u 15.0, world about (−15.1, −123.9)).
  - It is a recessed vestibule about 2.4 m wide, 1.6 m deep and 3.0 m high, with white reveals and ceiling (`MAT_Plaster`)
    and a red quarry-tile floor at 4.20.
  - At the back: a green door with a glazed sidelight.
  - Globe sconces either side of the opening.
  - **`SIGN_1`**: dark panel west of the opening, text "Smith Hall / 4802 Forbes Ave. / Carnegie Mellon University",
    with the red CMU tag (read in the 2023 pano; the address matches CMU's master building list).
- **West end**: 4 bays (4.10 m). The south bay of the lower floor is a green service door (sill 4.23)
  with a concrete landing and a pipe rail.
- **Downspouts**: dark bronze, 4 on each long face.

### Levels (above each wall's median grade; S 3.92, N 4.01, W 3.99, E 4.04)

| | sill | head |
|---|---|---|
| lower windows | +1.15 | +3.45 |
| upper windows | +5.20 | +7.50 (about 11.5; 0.9 m of brick up to the soffit at 12.50) |

### Construction

- `M_MainBlock` is re-derived from the WALL constants: inset by the skin depth D = 0.30 on all sides,
  with the vestibule cut out by a boolean (its faces become `MAT_Plaster` and its floor `MAT_QuarryTile`).
- The brick skin's outer face stays on the lidar wall line, and the openings have real 0.30 m reveals.
- Windows are shared linked meshes, laid out with array modifiers and `cm_collide = 0`.
- Roof (`M_HipRoof`) keeps its lidar planes:
  - slopes are `MAT_CopperRoof` (Hamburg's reviewed green);
  - the fascia is `MAT_DarkBronze` (the dark gutter line seen at street level, replacing the cream assumed in pass 1);
  - the soffit is `MAT_Soffit`.
- Roof details:
  - `ROOF_SeamRibs` (DETAIL, 0.46 m pitch, clipped to the hips and ridge)
  - `ROOF_Gutters` (inside the eave line)
  - `ROOF_VentLouvres` (louvre panels plus an overhanging cap on each ventilator; the cap tops are the lidar tops)
  - `ROOF_ChimneyCap`
- The massing vent boxes are now `MAT_VentWhite`. The massing materials `MAT_Brick`, `MAT_MetalRoof`, `MAT_Trim`
  and `MAT_MetalPanel` are retired.

### Lidar check after the facades

| Metric | Value |
|---|---|
| `roof_residual_median_abs` | 0.109 (was 0.111) |
| `roof_residual_p95_abs` | 0.161 |
| `cells_model_only_beyond_1m` | 0 |
| `iou_lidar_tolerant` | 0.8496 (unchanged; still needs the §7 `--accept-iou` waiver) |
| `model_max_z` | 16.86 = DSM max |

No regression.

### Render comparisons

`render_view.py`, WORKBENCH, eye 1.6 m above grade, at the pano spots above:
- S entrance close-up from (−19.3, −129.1);
- S east half from (10.6, −132.9);
- W lane from (−35.5, −105.0);
- an aerial from the SE.

The window proportions (width/pitch about 0.68, sill-to-grade about 0.5 H, inter-storey gap about 0.75 H) match the
2023 panos within the precision of a perspective read.

### Still uncertain

- **North (courtyard) face**: no street-level imagery. It is modelled as the south rhythm with no entrance.
  A courtyard door is likely but unseen. The chimney stack is only modelled above the roof.
- **East end**: windows only (4 bays). No door was seen, but it was not photographed head-on.
- The upper-floor narrow windows at the corners are assumed to mirror the lower ones.
- Window head heights: ±0.2 m (perspective estimates).
- The 2024-lidar "terrace at 6.9 m" west of the west end (§6) does not appear in the 2007 lane view (flat lane at grade).
  It is newer than 2007 or misread; still not Smith Hall.
