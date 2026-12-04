# WQED (`wqed`, OSM way/544174673): massing notes

4802 Fifth Ave. WQED Multimedia's studios and offices. **Not CMU (`cmu:false`)**: WQED owns the building, on
land leased from CMU since it opened in 1970. Neighbours are Central Catholic High School to the W (across the
parking lot), Fifth Ave to the N, the Devonshire Rd houses to the E (beyond the E drive and parking), and a
wooded bank with the "WQED Walkway" to the S.

- Architect: Paul Schweikher & Associates; construction photos from Sept 1968; opened 1970
  (SAH Archipedia PA-01-AL119 "WQED Studios, 1969, Paul Schweikher"; Historic Pittsburgh
  pitt:MSP285.B005.F02.I05). Studio A is now the Fred Rogers Studio.
- Sources used for shape: USGS 3DEP 2024 lidar (ref.json), Google Maps top-down plus 3D obliques from 8
  headings, Street View Fifth Ave Sep 2026 (looking S at the front) and Dec 2016 (NW corner, looking E). Google
  imagery is reference only.

## Frame

Grid G = world rotated +1.30 deg: `u = x cos + y sin`, `v = -x sin + y cos` (u east, v north). Every OSM edge is
axis-aligned in G. `massing.py` has the `G(u, v)` helper, and every coordinate below is in G (u, v) with
z = NAVD88 - 272.

Grade varies by about 7 m. W parking lot about 0 (-0.8 at the SW corner, +0.7 at notch N3). Fifth Ave
frontage about 4. E drive and parking 3-4.5. S edge rises from -1 (SW) to 7 (SE, wooded bank). Massing walls
start at z -2.59 (lowest DEM - 1) and are buried on the uphill sides.

## Massing objects (WQED_MASSING)

| Object | Extent (u, v) | z top | What |
|---|---|---|---|
| `M_Main` | ring `MAIN_RING` (32+4 pts), u 48.06-96.14, v 154.65-225.20 | 14.30 roof | whole building at main roof level |
| `M_Parapet` | 0.35 m ring on `MAIN_RING` | 14.65 | coping, lidar band tops 14.5-14.7 |
| `M_EastLow11` | u 73.00-85.35, v 179.45-188.10 | 10.95 | lower E block (2 storeys above the E drive) |
| `M_EastLow13` | u 69.50-87.57, v 188.10-200.10 | 12.78 | lower E block (service / loading side) |
| `M_EastShaft` | u 87.0-88.6, v 190.4-193.3 | 14.55 | tall shaft on the E13 block's E face |
| `M_EntrySlotN` | u 60.5-64.5 v 222.3-225.2, plus u 60.5-62.0 v 220.2-222.3 | 10.21 | Fifth Ave entrance slot between the studio box and the NW pavilion |
| `M_NotchVestibule` | u 50.3-54.0, v 205.7-210.7 | 3.85 | low one-storey element in notch N3 (W lot entrance?) |
| `M_PenthouseS` | u 62.0-65.5, v 157.4-162.9 | 18.29 | S penthouse (two stubs to about 19.9 on its N edge, not modelled) |
| `M_PenthouseMid` | u 62.1-65.5, v 195.7-201.6 | 18.19 | mid penthouse |
| `M_PenthouseMidE` | u 65.5-68.7, v 195.6-206.0 | 17.58 | mid penthouse, E part |
| `M_StairTowerN` | u 62.2-65.2, v 216.9-222.2 | 18.21 | stair / elevator head; from Fifth Ave it shows above the entrance slot |
| `M_UnitP5` | u 61.1-63.6, v 183.0-188.0 | 16.73 | rooftop unit |
| `M_UnitP6` | u 65.7-69.2, v 189.8-195.5 | 16.82 | rooftop unit |
| `M_UnitB7` | u 72.2-75.6, v 175.1-177.6 | 16.21 | rooftop unit |
| `M_UnitB8` | u 63.0-67.7, v 203.4-205.0 | 15.42 | rooftop unit |
| `M_RaisedRoofNW` | u 55.0-57.8, v 207.1-213.0 | 15.62 | raised roof part on the NW pavilion beside N3 |
| `M_DishS` (+`Post`) | centre (56.48, 156.42, 18.79), r 3.05 | 21.17 | satellite dish; its rim overhangs the S parapet |
| `M_DishW` (+`Post`) | centre (55.40, 177.65, 17.42), r 2.75 | 19.65 | satellite dish |
| `M_DishE` (+`Post`) | centre (76.97, 166.72, 17.46), r 2.65 | 19.53 | satellite dish |

All three dishes face SW (grid azimuth 213-216 deg) at about 38 deg elevation. That is the geostationary arc,
fitted from the lidar returns with `dish.py`. Each dish is modelled as a 16-sided disc 0.35 m thick on a
0.5 m post. The facade pass may swap in a shallow paraboloid and a real yoke.

### Key lines

- **W elevation: four pavilions split by three notches.** The notches are open to grade over the full height,
  with no lidar returns below the roof except wall returns.
  - Pavilion W faces, S to N: u 48.29, 48.25, 48.11 and 48.06.
  - Pavilion spans: P-SW v 154.65-166.71; P-W2 v 174.05-186.21; P-W3 v 193.44-205.70; P-NW v 213.00-225.20.
  - Notch backs: N1 (v 166.71-174.05) and N2 (v 186.21-193.44) at u 60.1; N3 (v 205.70-213.00) at u 54.0,
    which is shallower and holds the low vestibule.
- **E elevation, S to N:**
  - SE block face u 96.14 (v 154.65-169.90).
  - Steps to u 92.68 (v 169.90-173.90), then u 89.89 (to v 179.45).
  - The low blocks E11 and E13 step the face back to u 85.35 and u 87.57.
  - NE studio box face u 89.80 (v 200.10-225.20).
- **S face** v 154.65. A recess open to the sky at u 61.0-64.6, depth to v 157.4, has no returns at all and
  the DSM reads grade (3.4). It is probably a stair or service court under the S penthouse.
- **N face (Fifth Ave)** v 225.20.
  - NW pavilion u 48.06-60.5.
  - Entrance slot u 60.5-64.5 (roof 10.21, about 6 m above the Fifth Ave grade).
  - Blank studio box u 64.5-89.80.

## For the facade pass

**Materials.** Every wall is light tan precast concrete panel (`MAT_PrecastTan`, the shared name). On the blank
studio box, Street View shows a fine square panel-joint grid of roughly 1.5 m. Roofs are a dark membrane with
tan patching (`MAT_RoofMembraneDark`). Rooftop units are `MAT_MetalPanel` and the dishes `MAT_WhiteMetal`. The
penthouses and stair tower read as the same tan precast.

**Floors.** The pavilions have four storeys above the W lot (grade about 0), at roughly 3.5 m:
floor levels about 0.3 / 3.8 / 7.3 / 10.8, roof 14.30. From Fifth Ave (grade about 4) the NW pavilion shows
three window storeys above a ground storey that sits partly behind planting.

**Office pavilions (W, S and NW faces).** These have continuous horizontal window bands, one per storey, deeply
recessed behind full-width precast spandrel bands. The bands read as horizontal stripes from the obliques.
- N face of the NW pavilion (Street View 2026): four windows per storey, each about 2 m wide with about 0.6 m
  piers, over three storeys.
- The pavilion faces inside the notches carry the same banding.
- The SW pavilion and the S face of the SE block show the band pattern too. In the aerials the SE block's S
  face shows window bands on its W part only.

**Studio box (NE, N face u 64.5-89.8; E face v 200-225).** Blank precast with no windows. It carries the WQED
"Q" logo with the "WQED" wordmark:
- high on the N face near its E end (Street View Sep 2026);
- on the E face near its N end (3D oblique from the NE);
- in Dec 2016, on the NW pavilion's W face near its N corner.

Check which logos are current before you place `SIGN_*` panels. The wording is "WQED" under a large "Q"
roundel. Draw it with real font glyphs or leave a `(...)` note; never use stroked letters.

**Main entrance.** The Fifth Ave slot (u 60.5-64.5) is a glazed, recessed two-storey entry. A paved walk with
planters and a flagpole leads to it, and a small ornamental tree stands in front of it (u 62-68, v 226-231,
top about 8.8; not modelled, see below).

**Other faces and ground.**
- The E elevation has service and loading doors at the low blocks along the E drive and parking.
- Notch N3 holds a low one-storey element (top 3.85) at the W parking lot, possibly an entrance vestibule or
  canopy. Check Street View before detailing.
- The ground storey along the W lot runs at grade 0 to 0.8; the parking lot and Central Catholic's drive are
  to the W.

## Lidar check (hero.mjs verify)

| Metric | Value | Target |
|---|---|---|
| `iou_lidar_tolerant` | 0.9574 | 0.97 (missed, trees, see below) |
| `roof_residual_median_abs` | 0.05 m | 0.15 |
| `roof_residual_p95_abs` | 0.26 m | 1.0 |
| `cells_model_only_beyond_1m` | 0 | 0 |

`cells_lidar_only_beyond_1m` is 134. Almost all of it is vegetation within 6 m of the outline, checked cell by
cell with `src/iou_cells.py` against the raw points:

- **75 cells:** a large tree over the SE corner, plus trees along the E edge. DSM up to 32.4 at u 93-102,
  v 150-171, against a roof of 14.3. The crown is irregular, and the 3D view shows trees there.
- **27 cells:** trees and shrubs along the wooded S bank (u 52-93, v 149-153; 1.5-6 m above the sloping grade).
- **22 cells:** the small tree in front of the Fifth Ave entrance (u 62-68, v 226-231, z 6.5-8.8 over grade 4.0;
  visible in Street View).
- **7 cells:** DSM interpolation into notch N1 at v 167.8. There are no raw points there; the notch is open to
  grade.
- **3 cells:** a shrub W of the NW pavilion (u 47, v 220-221) and a pole or shrub E of the studio box
  (u 90.8, v 212).

Excluding the vegetation, the tolerant IoU would be about 0.99. **Recommended waiver:** if the gate ever
needs one, use `--accept-iou "trees: SE-corner tree crown (z to 32) and S-bank / Fifth Ave entrance trees
within 6 m of the outline"`. The gate (0.95) passes without it.

## Uncertainties

- The function of the S-face recess (u 61.0-64.6) and of the N3 low element: lidar shape only.
- Whether the E13 block's E-face shaft (u 87.0-88.6, top 14.55) is a stair, a flue or a duct.
- The two stubs on the S penthouse (z to about 19.9) and the small skylight boxes on the SE roof (white squares
  in the top-down) are not modelled.
- The pavilion W faces lean 0.23 m over 60 m in the lidar. They are modelled per pavilion, not as one line.

## Scripts (src/)

- `massing.py`: re-runnable build, lidar check and save.
- `zgrid.py`, `fit.py` (`fine` / `edge` modes): roof grids and edge fits.
- `box.py`: p1-p99 extents in a window and z band.
- `walls.py`: wall-return histograms.
- `dish.py`: dish plane fits.
- `iou_cells.py`: lists the lidar-only and model-only cells by the verify rule.

## Facades (`src/facades.py`)

Re-runnable: it re-execs `massing.py` (fresh massing, no save), applies the massing edits below, rebuilds every
other child collection of `WQED`, box-projects UVs (1 unit = 1 m), runs the lidar check and saves.

**Imagery used** (reference only, nothing saved): Street View Fifth Ave Sep 2026 (front, heading ~190); photo
sphere Dec 2016 at the Fifth Ave / W lot corner; Street View Clyde St Sep 2022; two E-drive / Fifth Ave panos from
Nov 2020 NE of the NE corner. Google 3D obliques could not be framed on WQED this run. The SE and S faces come
from the massing pass's aerial notes only, because the wooded bank hides them from the street.

**Corrections to the massing notes**
- The pavilions' **W faces are blank** precast with the panel grid. The 2016 sphere and the 2022 Clyde St view both
  show that the windows are on the faces inside the notches and on the Fifth Ave face. The "horizontal stripes" in
  the obliques are panel joints.
- **There is no logo on the studio box E face.** Both Nov 2020 panos stand NE of the NE corner, and the logo they
  show is the N-face one near the corner. The logos that are current are on the studio box N face near its E end
  (2020, 2026) and on the NW pavilion W face near its N corner (2016, still there in Sep 2022).

**Massing edits** (WQED_MASSING, still closed volumes)
- `M_Main` is rebuilt on `MAIN_RING` inset by D = 0.30 m. The facade skins fill the 0.30 m back out to the lidar
  line, and `M_Parapet` still sits on it, so the outline and the roof are unchanged. Window reveals are 0.22 m.
- `M_EntrySlotN` is recessed to v 223.90 (1.3 m) under `M_EntryCanopyN` (z 9.60-10.21, roof unchanged).
- `M_DishS/W/E` are now paraboloid shells (16 x 3 rings, depth 0.17 r, 0.08 m thick) with the same lidar centre,
  normal and radius. The posts are unchanged.

**What is modelled**
- **Skins** (`WQED_FACADE_<N/S/E/W>`, `F_Skin*`): solid tan precast pieces between the outer and inset lines,
  mitred at every corner. Bases sit on the lower E roofs (10.95 / 12.78) and the slot roof (10.21) where those
  adjoin, and the skins top out at 14.20 under the parapet.
- **Windows:** 141 in all. Bands follow floors 0.30 / 3.80 / 7.30 / 10.80 with sill +0.95 and head +2.65 (about 1.7 m
  tall). Piers are 0.55 m, end piers 0.75 m. The count is round(L / 3.1) per face, so the Fifth Ave face of the NW
  pavilion gets 4 per row (4 x 2.32 m), as in Street View. Glass is `MAT_GlassDark` at 0.22 m depth. Frames and a
  centre mullion are `MAT_MullionDark` in `WQED_WINDOW_DETAIL` (no collide).
- **Windowed faces** (ring edges): 0 (P-SW S face); 4 (SE block S face, W 15.4 m only, per the aerial note); 22
  (NW pavilion N face); 24-26 (notch N3); 28-30 (N2); 32-34 (N1). A window is dropped where its sill is less than
  0.25 m above the grade outside, or where it hits the N3 vestibule. Every other face is blank.
- **Panel joints** on blank faces (`WQED_JOINT_DETAIL`, `MAT_PrecastJoint`): 3 cm strips, 8 mm proud. Horizontal
  joints are every 2.2 m down from the top, and vertical joints every 1.5 m, staggered by row (Street View).
- **Fifth Ave entrance** (slot, u 60.5-64.5):
  - Glazed doors with sidelights and a transom at grade (about 4.0), 1.3 m back.
  - A precast balcony slab at 7.30 out to the face, with a pipe rail at v 225.08.
  - Dark glazing behind the balcony up to the canopy at 9.60.
- **N3 vestibule:** glazed storefront on its W and N faces with a precast fascia (3.20-3.85).
- **E side:**
  - On the E13 E face (u 87.57, v 194.1-199.1), a dark slatted loading door 3.4 m high under a 0.75 m precast lintel.
  - A steel door on the E11 E face.
  - Coping bands on E11 and E13.
  - A steel door at the back of the S-face court.
- **Roofs** (`WQED_ROOFS`):
  - Louvres on the penthouses and the stair tower, roof doors on two penthouses, coping bands.
  - Intake grille bands, curbs and fan housings on the four rooftop units.
  - Three struts and a feed horn on each dish.
- **Signs** (`WQED_SIGN_DETAIL`, box panels in `MAT_PrecastTan`, 2-7 cm proud). Each logo is a "Q" panel
  (2.3 x 2.3 m, z 11.75-14.05) over a "WQED" panel (3.0 x 0.85 m, z 10.80-11.65):
  - `SIGN_1` "Q" and `SIGN_2` "WQED": studio box N face, centred at u 85.1.
  - `SIGN_3` "Q" and `SIGN_4` "WQED": NW pavilion W face, centred at v 222.6.
  - The letters are blue on the tan wall, but the runtime default is white. The integrate step should add this to
    `data/signs.json` under `heroes.wqed.SIGN_1..4`: `{"style": {"font": "sans-bold", "colour": "#1f4e9c",
    "background": "none", "effect": "raised"}}`.

**Not modelled:**
- The WQED monument signs by the Fifth Ave walk and the NW corner (landscape items, outside the footprint).
- The flagpole and planters.
- The stairs from Fifth Ave down to the W lot along the NW pavilion.
- The small window above the slot roof under the stair tower.
- The penthouse stubs and roof skylights (as before).

**Checks**
- Stats: 16,266 triangles, 7 materials, SHADOW 1,228 / 3,000, COLLIDER 12,262 / 16,000, all ok.
- Verify: no regression. `iou_lidar_tolerant` 0.9574 (trees, see above), roof median 0.05, p95 0.27,
  `cells_model_only_beyond_1m` 0.
- Renders in `renders/facades/`:
  - `sv_front.png`, `sv_nw.png`, `sv_edrive.png`: eye 1.6 m above the DEM at the Street View positions.
  - `aerial_sw.png`, `aerial_ne.png`.

**Open questions for review**
- The window layout on the SE block's S and E faces, and the notch back walls (assumed windowed), have not been
  seen from the ground.
- The function of the E13 loading opening (roll door or open dock).
- Whether the slot balcony glazing has a door.
