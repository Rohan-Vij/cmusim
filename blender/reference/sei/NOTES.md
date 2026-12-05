# Software Engineering Institute (`sei`, OSM way/44150733): massing notes

4500 Fifth Ave. CMU's Software Engineering Institute (FFRDC), CMU property, so `cmu` stays at the default.
**The OSM way covers two structures under one outline**:
- the SEI office block on Fifth Ave;
- the Dithridge Street Garage behind it to the S (open parking deck), joined to the SEI along their shared wall
  and by a bridge strip over the service court at the end of Henry St.

Both are modelled, because the hero replaces the whole OSM polygon. Neighbours:
- W: S Dithridge St, with the Mellon Institute beyond.
- N: Fifth Ave, with St. Paul Cathedral opposite to the NE.
- E: an open stepped plaza with a pergola and the flagpole, then the RAND building (4570 Fifth); Utica Way and the
  small building way/543159676 E of the garage.
- S: a row of trees.

- **Architect and date:** Bohlin Powell Larkin Cywinski with Burt Hill Kosar Rittelmann Associates (joint venture),
  completed 1987.
  - 1988 Pittsburgh AIA Design Award and 1988 PSA Silver Medal (AIA Pittsburgh newsletter Nov 1988, AIA PA 1989).
  - SAH Archipedia PA-01-AL44 / "High Tech Architecture and the Pittsburgh Technology Center": the facade has an
    exedra carved out of it that picks up the axis of St. Paul Cathedral across Fifth Ave.
  - The AIA newsletter calls it a "five-story structure".
- **Sources used for shape:**
  - USGS 3DEP 2024 lidar (ref.json).
  - Google Maps top-down, plus 3D obliques from 8 headings.
  - Street View Dec 2024 on Fifth Ave in front of the NE corner (headings 114, 125 and 190).
  - Street View Nov 2024 at the Fifth Ave / S Dithridge corner (heading 150).
  - Google imagery is reference only; nothing saved.

## Frame

Grid G = world rotated +5.70 deg: `u = x cos + y sin`, `v = -x sin + y cos` (u east, v north).
- Every edge is axis-aligned in G except two: the Fifth Ave face, at 13.41 deg in world (7.71 deg in G), which
  follows the street; and the rounded NE corner.
- `massing.py` has the `G(u, v)` helper. Every coordinate below is in G (u, v), with z = NAVD88 - 272.

**Grade.** Fifth Ave sidewalk about 9.1-10.0, falling E (9.1 at the flagpole). S Dithridge St falls from 9.8
at Fifth Ave to about 8 at the garage's S end. The plaza and landings in the NE corner are at 10.7-11.2. Massing
walls start at z 6.86 (lowest DEM - 1).

## Massing objects (SEI_MASSING)

| Object | Extent (u, v) | z top | What |
|---|---|---|---|
| `M_Main` | `MAIN_RING` (16 pts): W face u -397.95, Fifth Ave face line, NE arc, E face -343.7 / -342.4, S of N block v 186.05, notch W side -372.1, SW part to v 167.0 | 31.63 roof | SEI office block (flat roof, p10-p90 31.61-31.66) |
| `M_EdgeBandWN` / `M_EdgeBandE` | 0.30 m band inside the W, NW-chamfer, Fifth Ave, NE-arc and E edges | 32.35 | curtain-wall fins / coping: lidar band at 32.27-32.38 on those edges |
| `M_EastWing` | u -342.4..-334.2, v 200.4..212.6 | 32.87 | E wing toward the plaza / RAND |
| `M_EastWingN` | u -342.4..-334.2, v 212.6..215.6 | 33.77 | wing's N end (1 m higher) |
| `M_Bridge` | u -372.1..-358.8, v 172.6..174.3 | 32.41 | strip on the service court's S side, joining the SEI to the garage NE corner |
| `M_Penthouse` | L: W -389.0, S 186.25, E -378.7 (v < 195.8), S step 195.8, E -362.65, N 206.15 | 35.89 | mechanical penthouse |
| `M_CoolingUnits` | u -382.8..-367.0, v 198.9..202.6 | 37.51 | row of cooling units on the penthouse (separate fan boxes in the aerial) |
| `M_UnitPH_S` | u -388.0..-381.5, v 187.6..194.5 | 37.34 | unit on the penthouse S arm |
| `M_UnitRoofE` | u -377.5..-369.5, v 188.5..193.6 | 34.41 | unit on the main roof |
| `M_StairHeadSW` | u -394.65..-389.55, v 167.9..174.15 | 35.23 | SW stair head |
| `M_RoofDeckE` / `E2` | L: u -362.65..-355.0 v 201.6..205.6, plus u -362.65..-359.6 v 195.8..201.6 | 32.96 | raised platform or skylight E of the penthouse |
| `M_GarageDeckSW` | u -397.75..-379.3, v 132.55..142.5 | 26.34 | garage top deck (ramped) |
| `M_GarageDeckNW` | u -397.75..-379.3, v 142.5..167.0, plus the step to u -386.7 / v 172.6 | 27.05 | garage top deck |
| `M_GarageDeckE` | u -379.3..-358.8, v 132.55..172.6 | 27.97 | garage top deck, E half |
| `M_GarageParapetW/S/E` | 0.6 / 0.5 / 0.6 m on the W, S and E edges | 30.33 / 29.30 / 30.34 | precast screen parapets |
| `M_GarageWallNE` | u -360.3..-358.8, v 159.5..172.6 | 31.90 | taller E wall at the NE corner |
| `M_GarageStairSE` | u -365.2..-358.8, v 132.55..135.85 | 31.63 | SE stair tower |
| `M_GarageLift*` | u -379.2..-361.0, v 166.8..172.4 (W 28.73, machine room 32.57, overrun 33.80, E 28.74) | to 33.80 | N lift / stair group by the SEI |
| `M_JunctionUnit` | u -385.8..-379.3, v 171.6..177.9 | 33.22 | unit over the SEI / garage junction |

Triangles: 440. `SHADOW_SEI` and `COLLIDER_SEI` are both 440, well under their 3k and 16k budgets.

### Key lines

- **Wall faces sit outside the roof-edge fits.** The W face is at u -397.95: wall returns at z 14-28 sit at
  -397.9..-398.05, while the roof points end at -397.55. The Fifth Ave face is 0.40 m outside its roof line, and the
  E face is at -343.7 rather than the roof fit's -344.7. The massing uses the wall lines.
- **Fifth Ave face:** `v = 218.79 + (u + 394.01) * 0.1356` in G, from the NW chamfer (-395.1, 218.65) to the
  start of the NE arc (-352.6, 224.41).
- **NW chamfer:** (-397.95, 215.3) to (-395.1, 218.65). OSM shows it too.
- **NE corner:** a rounded convex glass corner, arc points (-344.3, 215.6), (-346.2, 218.4), (-348.0, 220.8),
  (-350.1, 222.75), (-352.6, 224.41). It is offset 0.7 m out from the traced roof edge to the glass returns. In front
  of it, at grade, is the curved precast **exedra wall** with the carved name (see below).
- **SW:** the SEI's S face at v 167.0 (u -397.95..-389.5) meets the garage deck. There is a step to v 168.8 and
  then u -386.7.
- **Service court (notch):** u -372.1..-343.7, v 174.3..186.05, open to the sky with no returns above about 2 m.
  It is the dead end of Henry St / Utica Way, closed on its S side by `M_Bridge`. The bridge's N wall shows returns
  at z 12-16, so it closes the court; whether there is a passage under it is unknown.
- **Garage:** W face u -397.75, S face v 132.55, E face u -358.8. The deck is ramped:
  - SW quarter 26.34, NW 27.05, E half 27.97, with 0.4-1.0 m spread inside each.
  - A low wall runs along u -379.3 between the halves.

## For the facade pass

**SEI materials.**
- Light grey-buff precast concrete panels with a fine joint grid: `MAT_Concrete`.
- Dark-tinted reflective glass curtain walls with silver mullions and projecting vertical fins. The fins rise
  above the roof edge, which gives the 32.35 band.
- Roof: a pale membrane with rust staining. The penthouse is precast, the units metal.

**Fifth Ave (N) face:** a two-storey precast base with tall narrow slot windows, from grade (~9.5) to about z 19.5,
under a full-width glass curtain wall from about 19.5 to the roof (Street View Dec 2024, heading 190).
- The base wall steps out slightly at the sidewalk, with small street trees in front.
- The curtain wall has vertical fins at about 1.5 m and horizontal mullions in rows.
- Count the floors in Street View. The AIA calls the building five storeys: likely two in the precast base and
  three in the glass, about 3.9 m each.

**W face (S Dithridge St):** the same scheme (Street View Nov 2024).
- A precast base with slot windows. Lidar wall returns are dense at z 14-20 (precast) and almost absent at
  z 20-26 (glass).
- Glass curtain wall above, with fins.
- The SW part beside the garage is precast.

**NE corner and main entrance.**
- The rounded glass corner sits over the exedra: a curved, concave precast retaining wall about 3 m high
  (top about 12.2-12.5) with "SOFTWARE ENGINEERING INSTITUTE" carved into it in serif capitals. It encloses a
  landing at about 11.2.
- Broad granite steps rise from the Fifth Ave sidewalk (9.1) to that landing. The glazed entrance doors are in the
  precast tower at the W end of the curve.
- Next to it on the E is the **east wing**: a precast tower with punched windows (`M_EastWing`, 32.87 / 33.77).
- The carved name is real wording. Use a `SIGN_*` panel with `text` "SOFTWARE ENGINEERING INSTITUTE" and a
  `roman` carved style in data/signs.json, or a `(...)` note. Never stroke letters.

**E side plaza (outside OSM, not modelled):**
- An open steel pergola frame at z 15-16: beams along v 186 and v 189 and along u -342 / -333, v 186-223,
  about 6 m above grade.
- Stepped landings at 10.7-11.2.
- A light standard.
- The flagpole (below).

These belong to the landscape pass or to `*_DETAIL` objects. They are not solid massing.

**Garage:** precast spandrel bands with open bays on the W (Dithridge), S and E faces, about 6 parking levels
at about 3 m (count in Street View). The top deck has painted stalls and light poles (lidar bumps at u -380 and
-398 around v 148). The SE stair tower and the N lift group are precast.

**Roof:** the penthouse has louvred walls (aerial). The cooling-unit row reads as six fan boxes in the top-down.

## Flagpole (US flag): for the main session's landscape flagpole object

**Do not model it in Blender.** The sim draws the animated US flag on a landscape flagpole object.

| | Value |
|---|---|
| Pole axis (world, local metres) | **x -351.9, y 193.85** (±0.3 m). G: u -330.9, v 227.8 |
| How measured | Lidar: the highest returns, z 28.27-28.28 at (-351.72, 193.96) and (-352.03, 193.82), are the pole top / truck. The flag hangs just NE (returns z 24.1-26.8 at x -351.2..-351.7, y 193.8-194.5). DSM cells (-352,194) 25.6, (-351,194) 24.1, (-352,193) 18.4 confirm a tall thin object there. Cross-check: from the Street View camera at (-373.93, 203.04), bearing 112.7 deg to this point; the pole appears at 111-113 deg in the Dec 2024 pano. |
| Grade at base | DEM 9.1 (Fifth Ave sidewalk at the foot of the steps) |
| Top | z 28.28, so **about 19.2 m above grade** (a 60 ft class pole). A photogrammetric check from the pano gives about 29.2 ±1. |
| Base type | A plain square concrete plinth, roughly knee-high (about 0.5-0.6 m), on the sidewalk at the W end of the bottom step run. The pole is a tapered silver aluminium shaft with a ball finial. |
| Flags | **US flag only**, on a single halyard (Street View Dec 2024). No state or other flag. |
| Setting | On the plaza between the SEI's NE corner / east wing and RAND, at the Fifth Ave sidewalk edge. 3.3 m E of the east wing's E-face line (u -334.2) and 12 m N of the wing's N face (v 215.6), at the sidewalk edge in front of the plaza. |

Lidar candidates that are **not** the flagpole:
- (-398, 195.6), z 20.1: a Fifth Ave street-tree crown or lamp in front of the SEI.
- (-420, 191-194), z 16.3: a cobra-head street-light arm.
- (-406, 190), (-395, 191) and (-384, 192.5) at h 3.6: pedestrian lights.

## Lidar check (hero.mjs verify)

| Metric | Value | Target |
|---|---|---|
| `iou_lidar_tolerant` | 0.9274 | gate 0.95, target 0.97 (both missed; non-building returns, see below) |
| `roof_residual_median_abs` | 0.03 m | 0.15 |
| `roof_residual_p95_abs` | 0.53 m | 1.0 |
| `cells_model_only_beyond_1m` | 0 | 0 |

The 337 lidar-only cells were classed by `src/iou_cells.py regions` and checked against the raw points and imagery:

- **107 cells:** the tree row S of the garage, v < 132.55, crowns 13-15 m above grade.
- **92 cells:** the NE plaza, outside OSM: the open pergola frame (z 15-16), the exedra wall and step landings,
  the flagpole and flag, and DSM smear off RAND's W wall.
- **85 cells:** E of the garage. The separate building way/543159676 (roof 18-22) and Utica Way, within 6 m of
  the outline.
- **42 cells:** Fifth Ave street trees N of the glass face (2.6-8 m above the sidewalk).
- **11 cells:** street lights on Dithridge St and DSM smear in the service court.

Excluding the trees, the neighbour and the plaza pergola, the tolerant IoU is about 0.997. **Recommended waiver
for export:** `--accept-iou "trees S of the garage and on Fifth Ave, neighbour way/543159676 on Utica Way, and the
open pergola / flagpole on the NE plaza (all outside the building, within 6 m of the outline)"`.

Remaining roof residuals (worst cells, 1-1.6 m) are on the garage deck (ramp walls and light poles, around u -376,
v 154) and at the penthouse unit edges.

## Uncertainties

- Floor count and levels: these come from images and lidar wall-return density, not drawings.
- Whether the bridge strip (`M_Bridge`) is open at grade, as a passage from the service court to the garage.
- The exact NE arc. Glass returns scatter 1-2 m because of the fins, and the exedra wall sits below it.
- The garage's level count, and its ramp layout under the top deck.
- The raised L E of the penthouse (`M_RoofDeckE*`, +1.3 m): a skylight or a platform.

## Scripts (src/)

- `massing.py`: re-runnable build, lidar check and save.
- `zgrid.py`: z grids in any rotation.
- `fit.py`: robust edge-line fits, world or G.
- `outline.py`: band outlines.
- `iou_cells.py`: verify-rule cells; `map`, `list`, `regions` modes.
- `poles.py`: isolated elevated returns, used to find the flagpole.
- `topview.py`: height image; also writes `_pts.npy`.

## Facades (`src/facades.py`)

Re-runnable: it re-execs `massing.py` (fresh massing, no save), applies the massing edits below, rebuilds every
other child collection of `SEI`, box-projects UVs (1 unit = 1 m), runs the lidar check and saves.

**Imagery used** (reference only, nothing saved):
- Street View Fifth Ave, Dec 2024: in front of the exedra (headings 135 and 200) and from RAND (heading 215).
- Street View S Dithridge St, Nov 2024:
  - the NW corner (heading 140);
  - frontal views at 246 S Dithridge (pitch 5 and 35), used to measure the proportions;
  - 211 S Dithridge (heading 45).
- Street View Winthrop St, Nov 2024 (heading 10): the garage S face.
- A user photo sphere on Utica Way, Apr 2024: the service court, the plaza entrance and the pergola.

**Findings that change the massing notes**
- **There is a drive-through passage.** A segmental-arched passage runs under the SEI's S wing from S Dithridge St to
  the service court. Its W portal is at the S end of the W face. Its E portal is in the court's W wall, and the
  Utica Way photo sphere sees it end-on: an arch with the curtain wall above and daylight through it.
  - Grade is flat at 9.0-9.3 (DEM).
  - The court W wall has no lidar wall returns below z 12.
  - Modelled at v 177.0-184.0, 7 m wide, with the arch spring at 13.4, the crown at 14.8 and a flat soffit at 14.85.
  - The width and arch height come from the photos (±0.5 m). The S edge of the court (`M_Bridge`) stays solid.
- **Base height.** The precast base tops out at **17.3**, and the curtain wall runs from there to the roof.
  - The frontal Dithridge views (camera about 8.9 m from the wall) give 17.26.
  - This fits the lidar: wall returns are dense at z 15-17 (precast) and absent at 18-26 (glass).
  - So the "z 19.5" in the massing notes is too high.
  - Slot windows sit at 12.5-14.6. The major pilasters come down to 14.9.
- **Curtain-wall rhythm.** The bays are about 3.25 m with two lights each, in 8 rows of 1.79 m.
  - Every second pilaster is a wide one (0.45 m, projecting 0.12 m past the base) that runs down into the base.
  - The ones between are narrower (0.30 m) and stop at the glass bottom.
  - Bay counts: 13 on Fifth Ave, 15 on the W face. The NW chamfer is one 3-light bay.
- **The garage wears the same curtain wall, with dark panels.** On its W and E faces it uses the same grid, but with
  dark panels (`MAT_DarkPanel`) in place of the reflective glass. The SEI / garage line on Dithridge falls on a major
  pilaster.
  - The SW corner is a solid precast pier (v 132.55-137.3), and so is the SE stair tower.
  - The garage S face (Winthrop St courtyard) is blank precast: a panel grid, a row of shallow blind niches at the
    slot-window level, and a coping band at 28.9-29.4.

**Massing edits** (`SEI_MASSING`, still closed volumes; the outline and roof are unchanged)
- `M_Main` is rebuilt on `MAIN_RING` inset by D = 0.35 m and split over the passage into three pieces:
  - `M_Main` (N);
  - `M_MainS` (the S wing S of the passage);
  - `M_PassageRoof` (14.85-31.63).
- The skins fill back out to the lidar line. The pilasters' outer faces sit on it, and the edge bands are unchanged.
- `M_EastWing` / `M_EastWingN` are rebuilt with recessed slots, with fill and cap boxes in the slots:
  - an N-face slot (u -339.45..-337.15, 1.0 m deep): the glazed slot of the entrance tower over the doors;
  - an E-face slot (v 206.85..209.15, 0.8 m deep).

**What is modelled**
- **Curtain walls** (`SEI_FACADE_<N/S/E/W>`):
  - on Fifth Ave, the NW chamfer, the W face, the court's W wall and the court's N side (the S face of the N block);
  - on the E face onto the plaza, which also has the glazed entrance;
  - on the garage W and E faces.
- **Curtain-wall parts:**
  - The glass is one recessed plane per face, 0.22 m behind the line (`MAT_GlassReflective`, blue-silver; the garage
    uses `MAT_DarkPanel`).
  - The pilasters rise to the 32.35 fin band. The court faces, which have no band, get a coping.
  - The row mullions and centre mullions are `MAT_MullionSilver` in `SEI_WINDOW_DETAIL`.
- **Base:**
  - A precast skin with slot windows, one centred per bay (`MAT_GlassDark`, with sills).
  - A granite plinth: 1.2 m above the sidewalk on Fifth Ave, up to z 11.6 on Dithridge, 0.9 m elsewhere.
  - The panel joint grid (`SEI_JOINT_DETAIL`): courses of 1.5 m, with verticals at half bays.
- **NE corner:**
  - Four glass facets over the precast exedra wall (grade to 13.2, granite at its foot).
  - A projecting blade frame at each facet joint, rising to 32.9-33.05.
- **Fifth Ave entrance:**
  - A granite landing at 10.80 (DSM 10.7-10.9) runs from the wing's N face and the arc out to v 222.6.
  - Broad steps lead down to the sidewalk (v 226.4).
  - The glazed doors are at the foot of the tower's N slot, with a small balcony (slab and rail) at 15.3.
- **Plaza entrance** (E face, v 191.5-196.5):
  - A glazed entrance with a projecting precast surround.
  - A landing at 10.75 with steps down E to the plaza walk.
- **Open steel pergola** (`SEI_PERGOLA_DETAIL` beams, no collide; columns in `SEI_ENTRANCES`):
  - Beams at z 15.35-15.85 on the lidar lines: along v 185.8 and v 189.0; along u -341.0 and u -335.0; the long beam
    along u -332.0 out to Fifth Ave (v 226); and one along v 216.2 N of the wing.
  - The column positions are guesses, because the lidar cannot see them.
- **Garage:**
  - Two lane openings on Dithridge (`MAT_Void`), each with a lintel, a gate arm, and a louvre panel above:
    - exit at v 146.0-149.6;
    - entrance at v 137.8-142.0.
  - The CMU pylon sign between them.
  - A barred vehicle gate on the E face at v 160.5-166.0.
- **Roofs** (`SEI_ROOFS`):
  - Louvre bands and a coping on the penthouse.
  - Six fan shrouds on the cooling-unit row, plus grille bands on it.
  - Intake grilles on the rooftop units.
  - A steel door on the SW stair head.
- **Garage top deck** (`SEI_ROOFS`):
  - A door and a window on the SE stair tower, and two lift doors on the lift group.
  - Stall lines along the parapets and a double row in the E half.
  - Two light poles at the lidar bumps.

**Signs** (`SEI_SIGN_DETAIL`). The integrate step should add the styles to `data/signs.json` under `heroes.sei`:

| Node | `text` | Where | Suggested style |
|---|---|---|---|
| `SIGN_1` / `SIGN_2` / `SIGN_3` | SOFTWARE / ENGINEERING / INSTITUTE | exedra wall under the NE glass corner, one word per facet, reading E to W, z 12.05-12.55 | `{"font": "roman", "colour": "#8f8b84", "background": "none", "align": "center", "effect": "carved", "tracking": 0.12}`: incised capitals, unpainted |
| `SIGN_4` | Carnegie Mellon\nUniversity | red band at the top of the garage pylon (S Dithridge, v 143.4) | `{"font": "serif", "colour": "#ffffff", "background": "#c41230", "align": "center"}` |
| `SIGN_5` | DITHRIDGE\nSTREET\nGARAGE | dark pylon body under the red band | `{"font": "sans-bold", "colour": "#ffffff", "background": "#2f3133", "align": "center"}` |
| `SIGN_6` | Exit | lintel over the N garage lane (v 148.2-150.8) | `{"font": "sans", "colour": "#5d5a55", "background": "none", "effect": "raised"}` |
| `SIGN_7` / `SIGN_8` | Entrance | lintels over the middle (v 144.3-146.9) and S (v 140.2-142.8) lanes | same as `SIGN_6` |

**Comparison renders:** `renders/facades/v1`-`v9` (WORKBENCH, eye 1.6 m above REF_terrain).
- `v1`-`v7` match the Street View spots: the exedra at 200 and 135 deg, the NW corner, the Dithridge frontal view, the
  garage SW corner, the plaza from RAND, and Winthrop St.
- `v8` looks W into the court at the passage portal.
- `v9` is a roof oblique.

**Lidar check after facades:**

| Metric | Value |
|---|---|
| `iou_lidar_tolerant` | 0.9412 (up from 0.9274: the pergola and the landings cover part of the plaza) |
| `roof_residual_median_abs` | 0.03 |
| `roof_residual_p95_abs` | 0.53 |
| `cells_model_only_beyond_1m` | 0 |
| `cells_lidar_only_beyond_1m` | 273 |

The gate is still missed for the same reasons: the trees, the neighbour way/543159676 / Utica Way, and the rest of
the plaza. The waiver recommended above still applies. Triangles: 12,542; `COLLIDER_SEI` 8,050; `SHADOW_SEI` 544.

**Facade uncertainties**
- The passage's exact width and arch height, and its v position (±1 m).
- The garage lane positions and which lane is the entrance.
- The E-face vehicle gate: its position and whether it is gated. It comes from one oblique photo sphere.
- The pergola columns.
- The NE-corner facets and blades are simplified. The real corner is a sawtooth of angled glass bays.
- The top curtain-wall row may lean back slightly; it is modelled flat.
- The penthouse louvres and the rooftop details come from aerial notes.

## Export pass (after review)

Review fixes are listed in REVIEW.md "Fixes after review". Changes to the facts above:
- The garage's Dithridge face has **three lanes** (N to S: Exit, Entrance, the CMU pylon at v 143.4, Entrance), no
  granite plinth, a blue reflective glass bay at v 135.0-137.3 and a 2.45 m solid pier at the SW corner.
- Pilasters and NE blade frames are `MAT_Concrete`; the top two curtain-wall rows are a band over a heavier transom.
- Fifth Ave plinth is about 1.8 m above the sidewalk; the east wing's E face has a precast ledge at 28.3-28.65.
- The pylon body is `MAT_DarkPanel` (the `SIGN_5` colour comes from data/signs.json).

Flagpole numbers above are unchanged and were confirmed independently by the review (world x -351.9, y 193.9;
grade 9.12; top z 28.28; about 19.2 m; US flag only). Nothing for it is in the glb.
