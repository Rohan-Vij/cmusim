# Roselawn Houses, 10 Roselawn Terrace (OSM way/27591588), slug `mm_house_27591588`

## Identity

- OSM tags: `building=dormitory`, `addr:housenumber=10`, `addr:street=Roselawn Terrace`. This is one of the three
  two-storey rows of CMU's **Roselawn Houses** on the private Roselawn Terrace, off Margaret Morrison St (Housing:
  upper-class students, five per house, apartment singles and doubles over a first and second floor).
- Quad3's renovation page: three two-storey buildings, four apartments each (6,420 sq ft per building), built in the
  1930s-40s, with Mission and Arts & Crafts influences. Original wood mantels, picture rails and crown mouldings were
  kept.
- This row is the middle one, W of the street: four townhouses side by side along the street (NNW-SSE). Its E front
  faces Roselawn Terrace and the second row across the street, which has the same porches. The taller row S of it
  (roof 30.6-32.5) is a separate building 0.6-1 m away.
- **Manifest name:** `Roselawn Houses (10 Roselawn Terrace)`. No building sign or lettering was seen. Google's
  "6 Roselawn Terrace" is the address label of the Street View pano, not a sign. If the facade pass finds real house
  numbers on the porches, add them as `SIGN_<n>` panels with `text`. The runtime draws those in real font glyphs, so
  no stroked or line lettering.
- Sources for the manifest:
  - https://www.cmu.edu/housing/our-communities/residences/roselawn.html
  - https://www.cmu.edu/conferences/accommodations/portfolio/roselawn-houses.html
  - https://www.quad3.com/carnegie-mellon-university-roselawn-terrace-student-housing.php

## Frames

- W (world): X east, Y north, Z = NAVD88 - 272.
- G (grid): rotated +28.55 deg from world, where u = x cos + y sin and v = -x sin + y cos.
  - +u = ENE, toward the street (E front).
  - +v = NNW, toward Margaret Morrison St (N end).
  - All edges below are in G. `src/massing.py` has the `G(u, v)` helper.

## Massing (MM_HOUSE_27591588_MASSING, 12 objects, 152 tris)

| Object | Extent (G) | z | Evidence |
|---|---|---|---|
| `M_Body_Ground` | walls u 365.45..375.85, v -592.45..-567.00 (10.40 x 25.45 m) | 20.34 -> 25.65 | eave line pulled in 0.45 m (Street View overhang); brick |
| `M_Body_Upper` | same | 25.65 -> 27.90 | stucco upper floor |
| `M_Roof` | eave u 365.00..376.30, v -592.90..-566.55; deck u 366.90..374.60, v -591.15..-568.15 | soffit 27.90, fascia 28.10, deck 29.20 | hip skirt profiles in `src/prof.py` / `prof2.py`: W 29.14 -> 28.34 over 1 m, then a flat 28.2 gutter band to u 365.0; E 29.26 -> 27.99 over 1.5 m; S 29.22 -> 28.00; N 29.31 -> 28.12; deck p10/50/90 28.95/29.18/29.30 |
| `M_Porch_S` | u 375.85..379.00, v -590.85..-580.20 | top plane z = -0.1716 u + 90.429 (25.94 at wall, 25.40 at edge), 0.35 m slab | plane fit over 1,064 returns, median abs res 0.07 |
| `M_Porch_N` | u 375.85..379.00, v -578.50..-568.25 | same plane | gap v -580.2..-578.5 between the porches has no returns at 24.9-26.3 |
| `M_Chimney_NW` | u 366.00..366.95, v -570.05..-568.65 | 27.90 -> 30.45 | 40 returns, z 30.05-30.50 |
| `M_Chimney_N` | u 372.55..374.25, v -567.75..-566.95 | 27.90 -> 30.45 | 20 returns, z 30.15-30.47; stands in the N roof skirt |
| `M_Chimney_S` | u 372.90..374.10, v -591.75..-590.95 | 27.90 -> 30.70 | 14 returns, z 29.5-30.81 |
| `M_Flue_1..3` | ~0.65 m squares at u ~368.5, v -585.4 / -579.4 / -573.3 | -> 30.75 | on the three party walls, about one 6.5 m house apart; dark roof vents in Google top-down |
| `M_Flue_4` | u 372.75..373.35, v -579.45..-578.85 | -> 30.70 | 3 returns, z 29.5-30.72 |

- Lots between the party walls (approx.), S to N: house 1 v -592.45..-586.0, house 2 -586.0..-579.5,
  house 3 -579.5..-573.2, house 4 -573.2..-567.0. The flues mark the party walls.
- Base 20.34 = lowest bare-earth cell within 1.5 m of the walls (20.64, at the N end) - 0.3 m.
- Grade along the walls:
  - 22.0-22.4 along the E front.
  - 22.2-23.2 behind, rising W to the hill.
  - Falls to ~21.3 at the NE corner.
  - The DEM drops to 20.0-20.5 just N of the N wall. Returns there sit at 22.4-23.5, so there is a terrace with
    shrubs or a low wall that the DEM smooths away.
- The first-floor level is about 22.9-23.0: the porches have 3-4 concrete steps up from the walk.
- Floor heights (estimated):
  - Ground-floor brick to the porch-roof / belt line at 25.65, so about 2.9 m storeys.
  - Upper floor 25.65 to the soffit at 27.90.
  - The roof skirt rises 1.1 m to the deck at 29.2.

World corners of the walls:

| Corner | World (x, y) |
|---|---|
| SW | 604.16, -345.75 |
| SE | 613.29, -340.78 |
| NE | 601.13, -318.42 |
| NW | 592.00, -323.40 |
| Centre | 602.63, -332.07 |

## Verify (hero/verify.json)

- Roof residual median abs 0.09 m, p95 0.41 m, bias -0.07, 142 cells. The worst cells are DSM max-surface smear
  round the flues (29.5-29.96 against the deck at 29.2).
- `iou_lidar_tolerant` 0.7684 (IoU waiver passed). The 123 lidar-only cells are classified by `src/iou_cells.py`
  (it reproduces verify's 123 exactly); none is structure of this row:
  - 33: the next Roselawn row 0.6-1 m S (flat roof 30.6-32.5 from v -593.5).
  - 32: Disability Resources' E wall and roof edge, 5 m W (roof 31.4-31.6, u < 362).
  - 31: multi-return crowns. The trees in the S gap, the front lawn E of the porches (u 380-382) and the N end.
  - 24: low smooth cells. The N-end terrace shrubs, the rear landings and the lawn kiosk.
  - 3: DSM-only or ambiguous. A steep slope at the NW, a few 27-28 m returns 2 m N of the N chimney (probably a
    branch), and the S row's porch zone.
- `cells_model_only_beyond_1m` = 0.
- The waiver text is in `hero/verify.json` (`iou_waiver`). Re-run `verify` with the same `--accept-iou` reason after
  changing the massing.

## For the facade pass (Street View Jul 2007 from Roselawn Terrace, headings 150 / 235 / 300; Google top-down)

**E front (street, +u)**
- Ground floor: dark red brick.
- Upper floor: cream / buff stucco.
- Trim, porch columns, window frames and rails are painted dark green. Reuse `MAT_WindowFrameGreen` /
  `MAT_DoorGreen`.
- Each townhouse has a front door with a lamp beside it, under the porch. There are two windows per floor per house.
- Upper windows are double-hung, single or paired, with multi-pane (e.g. 6-over-1) upper sashes. Lower windows are
  wider, also with multi-pane uppers.
- The two porches each span two houses:
  - shed roofs, dark shingle;
  - square wooden columns, about one per house edge plus intermediates;
  - X-pattern lattice railings between the columns;
  - concrete steps (3-4 risers) to each pair of doors.
- A small front-facing gable or pediment rises from the eave over the middle of the S porch. Not modelled in the
  massing: under 1 m and not separable in the lidar. Check it again with a closer pano.
- The roof skirt is dark grey shingle with a dark fascia and a ~0.45 m soffit.

**N and S ends**
- Brick ground floor and stucco upper floor, with the roof skirt hipped round.
- `M_Chimney_N` is a brick stack in the N skirt. Check whether it runs down the N wall as an exterior chimney: the
  lidar can't tell.
- The S end faces the next row across a 1-2 m gap that the lidar barely resolves.

**W back (-u)**
- Not seen in Street View. Housing photos show kitchens with back doors.
- The lidar has a flat 24.0-24.4 band 1.2-1.5 m above grade along u 362.9-364.9, v -594..-581. That is probably rear
  landings or stoops, or a low wall, at the back doors of houses 1-2.
- Use brick, the stucco upper floor, and one back door plus kitchen windows per house.

**Roof**
- White membrane deck.
- Three party-wall flues and three chimneys (modelled).
- A TV antenna mast beside `M_Chimney_S`, at u 372.3-372.96, v -592.3..-590.85, up to 32.4. It is in the 2007 Street
  View; add a thin mast if wanted, with `cm_collide = 0`.

**Uncertainties**
- The wall line comes from the eave pulled in 0.45 m, since the lidar can't see walls under eaves (+/- 0.2 m).
- The front gable.
- The rear landings.
- Whether the N chimney is exterior.
- The returns at u 379-382, v -585..-579.3 (z 25.0-26.2), E of the S porch: shrubs, or a projecting entry roof? Read
  here as lawn shrubs plus the notice-board kiosk visible in Street View.
- Imagery is 2007. Quad3's renovation came later and may have changed colours.

## Scripts (`src/`)

- `massing.py`: re-runnable. Rebuilds the massing collection, prints verify and saves.
- `an.py`: writes `_pts.npy` / `_uv.npy` and prints the 0.5 m height map.
- `prof.py`, `prof2.py`, `prof3.py`: cross and long profiles, the porch and W strip, and the high points
  (chimneys and flues).
- `iou_cells.py`: lidar-only cell classifier.

## Facades (`src/facades.py`, 2026-12-03)

Re-runnable. It re-execs `massing.py` (no verify / save), rebuilds every non-massing child collection, box-projects
UVs (1 unit = 1 m), runs the lidar check and saves. Skins sit `OFF` = 0.10 m proud of the massing walls, and glass
sits at w = 0.015, so the massing stays the shadow / collider source.

**Evidence** (reference only; nothing saved or traced):
- Street View Jul 2007, pano "6 Roselawn Terrace" (40.442063, -79.938224), heading 241: the E front square on.
- Street View Jul 2007, pano "5 Roselawn Terrace" (40.442226, -79.938332), heading 235: the N end from the NE.
- Street View 2019, pano "12 Roselawn Terrace" (40.441909, -79.938110), heading 300: the S row's identical porches,
  close up.
- Street View Jul 2007 (40.441981, -79.938162), heading 250: the S end and the TV mast.
- Google top-down: the white deck and the three party-wall flues.
- The Google 3D obliques did not load at this spot, and the W back is not visible from any pano.
- No house numbers or signage were legible, so there are no `SIGN_` panels.

**Collections and objects**

| Collection | Objects | Contents |
|---|---|---|
| `_FACADE_E/W/N/S` | `F_<side>_skin` | Brick skin from grade - 0.3 to the belt at 25.65. Stucco from 25.65 to the soffit. A green belt board. Window glass and door leaves. Green sills. Mullions of the twins. |
| `_PORCHES` | `F_Porches` | Brick foundation blocks and a concrete deck at FF 23.00. 0.26 m green posts (ends and either side of the steps). Post-line beam. Top rails. Concrete steps: S porch 6 risers of 0.17, N porch 7 of 0.19. Back stoops with steps. |
| `_ROOFS` | `F_Roof_gable_caps` | The front gable prism (v -587.5..-583.6, ridge 29.22, boarded face). Concrete caps on the chimneys and flues. |
| `_TRIM_DETAIL` (`cm_collide` = 0) | `F_*_detail`, `F_Porch_detail`, `F_Roof_detail` | Double-hung sashes (6-over-1 upper sash, meeting rail). Board casings with head caps. 9-lite glazed doors and lanterns. X-lattice rail panels (~0.7 m). Pipe handrails. Porch fascia and gutters. Main-eave fascia and gutter. Downspouts. Gable verge boards and louvre. Flue pots. TV mast (to 32.4) with three crossbars. Shelf and brackets under the gable windows. |

**Front layout (E, grid v), per porch pair**, porch centre vc = -585.53 (S) / -573.38 (N):
- Doors at vc +/- 0.75 (0.90 x 2.05).
- Twin windows (1.50) at vc +/- 3.90 on both floors.
- Upper singles (0.85) at vc +/- 1.05. The S pair's singles sit under the gable, with a plant shelf.
- Window rows (sill, head):
  - Upper: 26.15-27.55.
  - Ground, under the porch: 23.85-25.20.
- **The W back is ASSUMED.** Per pair, centred on the party walls -586.0 and -573.2:
  - Back doors (0.85) at +/- 1.10, each with a concrete stoop.
  - Kitchen singles (24.25-25.20) at +/- 2.45.
  - Twins at +/- 4.35 on both floors.
  - Upper singles at +/- 1.55.
- **N end:**
  - Brick chimney breast at u 372.45-374.35, full height, 0.22 m proud, with a corbel course at the belt.
    Street View heading 235 shows the brick running up to the eave there.
  - Two upper singles and one ground single. The windows are ASSUMED.
- **S end:** blank except one small upper window (ASSUMED). It faces the next row 0.6-1 m away.

**Materials** (8, which meets the 8-mesh pack budget): `MAT_BrickRed`, `MAT_Stucco`, `MAT_RoofShingle`,
`MAT_RoofMembrane`, `MAT_Soffit` (massing), `MAT_WindowFrameGreen` (Baker Hall's value; trim, doors, posts and rails
share it, since a separate `MAT_DoorGreen` would make 9), `MAT_Glass` (shared dark), `MAT_Concrete` (shared).

**Checks**
- `hero.mjs stats`: 6,975 triangles. Shadow 150. Collider 4,084. 8 materials. All ok.
- `hero.mjs verify` (re-run with the waiver), unchanged from massing or better:
  - roof residual median 0.09, p95 0.41;
  - `iou_lidar_tolerant` 0.7772 (was 0.7684);
  - 119 lidar-only cells (was 123);
  - 0 model-only cells.

**Renders** (`renders/review/`, EEVEE, eye 1.6 m over the DEM at the pano spots):
- `front.png` (pano 241), `ne.png` (235), `se.png` (250) and `back.png` (assumed side).
- Porch rhythm, window pattern, the gable and the trim colour match the panos.

**Open points for review**
- Trim colour is from the 2007 imagery. The later Quad3 renovation may have repainted it.
- Door and lamp positions within each pair are approximate. Street View shows the doors near the porch centre, but
  a table and the notice-board kiosk hide part of the S porch.
- The porch base is modelled as closed brick. The S row's 2019 pano shows lattice skirts between brick piers, which
  may also be true here.
- The rear 24.0-24.4 lidar band behind houses 1-2 (landings?) is still unresolved. The stoops are at FF.
