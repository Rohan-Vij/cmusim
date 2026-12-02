# Hall of the Arts (`hall_of_the_arts`, OSM way/1002857138): massing notes for the facade pass

Hall of the Arts (HoA, OSM addr 121 Tech St; the CMU facilities list gives 101-151 Tech St) is the former
**GSIA building** (Graduate School of Industrial Administration, later the Tepper School of Business). It sits on the
corner of **Frew St** (south) and **Tech St** (east), with Kraus Campo and the College of Fine Arts to the north-west
and **Posner Hall** built against its north-east side.

- Ground was broken in November 1950 and the building was dedicated in October 1952 (CMU digital collections, GSIA
  construction photos). The original architect is **not confirmed** by any source found.
- A west entry addition was built in 2008 (CMU facilities report: "Hall of the Arts: GSIA West Entry Addition",
  EDGE Studios). It is probably the projecting south-west block `M_SWAddition` described below, but that link is
  **inferred, not confirmed**.
- GBBN's "Posner + Hall of the Arts" project (LEED Gold, finished about 2021) gut-renovated the 71,200 SF HoA for the
  School of Music and the School of Art MFA program. It combined Cooper and Simon auditoriums into a 184-seat lecture
  hall and added two large cooling towers.

Sources for the manifest `sources`:

- https://www.gbbn.com/work/carnegie-mellon-university-posner-hall-of-the-arts-renovation/
- https://digitalcollections.library.cmu.edu/node/91424 (construction of the GSIA)
- https://digitalcollections.library.cmu.edu/node/91429 (exterior of GSIA building)
- https://www.cmu.edu/cdfd/process/drc/20-years-drc-collection.pdf (the 2008 west entry addition)
- https://www.usgs.gov/3d-elevation-program (lidar)

Massing numbers come from the 2024 USGS 3DEP lidar in `ref.json`. The look of the building comes from a Google Maps 3D
survey (8 headings plus top-down) and two Street View frames (Frew St looking N, Tech St looking W). All of it was
done inside render-lock bursts and is reference only: nothing was saved or traced.

## Helpers in `src/`

Run each with `uv run python ../blender/reference/hall_of_the_arts/src/<x>.py` from `pipeline/`.

- `probe.py`:
  - `box`: z percentiles in a plan box.
  - `sec`: sections.
  - `dsm`: height-above-ground map.
  - `med`: median-z map at any cell size.
- `planefit.py`: robust plane fits.
- `edges.py`: outermost-point wall lines per strip.
- `lidar_map.py`: ASCII max-z map.
- `lidar_only.py`: recomputes the verify masks from the massing rectangles and sorts the lidar-only cells by cause.
- `massing.py`: builds `HALL_OF_THE_ARTS_MASSING`. It is re-runnable and saves the .blend.

## Frame

The plan uses the campus grid G, shared with Baker, CFA and Doherty: TH = -15.04 deg. Every OSM edge of the outline
lies within about 0.5 deg of it.

- u runs ESE, along Frew St.
- v runs NNE, toward Posner Hall and Kraus Campo.
- `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
- Z is NAVD88 - 272 m. All massing sits at the identity transform.

Grade:

- About 22.5-23.7 on the west (Peace Garden / Kraus Campo) side.
- About 23.4-24.1 along Frew St.
- About 24.1-24.8 along Tech St.
- The open courtyard is about 24.7.

The OSM outline is only roughly right, and the lidar wins (`iou_osm` 0.81):

- OSM puts the west face at u 332.8. The lidar puts it at 333.65.
- OSM misses the 5 m westward widening and the SW addition, which projects 5.8 m south of the Frew St front.

## Plan

There are 19 convex blocks. Walls are wall/eave lines from raw points. Roofs are plane fits with median |res| of
0.01-0.03 m.

| object | what | plan (u0..u1 x v0..v1) | roof z | storeys (est.) |
|---|---|---|---|---|
| `M_SouthBar` (+ `M_SouthBarEdgeS/N/W/E`) | **south bar** along Frew St, the main 1952 block | 337.45..375.8 x -396.4..-378.2 | flat membrane 37.20 in a shallow tray: the outer 2.2-2.9 m of each side rises at 0.16 to 37.5-37.7 at the parapet | 3 above grade + raised basement (Frew St view: 3 window rows over a low basement band) |
| `M_RoofMech` | rooftop mechanical housing on the bar (white boxes in imagery) | 342.0..349.5 x -388.0..-385.6 | 39.00 | - |
| `M_Tower` | **SE tower** at the Tech St / Frew St corner, tan brick, near-blank faces | 371.15..387.35 x -393.9..-384.85 | 43.97 (rim 44.1-44.2) | 4-5 (east face: one stack of 4 windows + a louvre at the top) |
| `M_WestWing`, `M_WestWingN` | **west wing** facing Kraus Campo / the Peace Garden | 333.65..345.3 x -385.5..-363.3; 333.65..341.85 x -363.3..-358.35 | 36.53 | 3 + basement (same as the bar; roof 0.7 m lower) |
| `M_WestStrip` | westward widening of the wing's south end | 328.3..334.15 x -385.5..-379.7 | 36.58 | as the wing |
| `M_SWAddition` (+ `M_SWAdditionRoof`) | **SW addition** projecting south of the Frew St front (likely the 2008 west entry addition) | 328.3..337.6 x -402.15..-385.5 | rims 36.62 (u 328.3..330.3, gutter 336.25..337.45); raised **brown standing-seam** centre u 330.3..336.25, mono-pitch rising south from 37.45 (v -385.5) to 38.04 (v -402.15) | glazed ground floor with columns (Frew St view, left edge) |
| `M_NorthWing` + `M_NorthWingParapet` | **north wing** facing Kraus Campo, **blue panel** north face, grey roof | 341.85..367.3 x -364.4..-349.8 | 29.86 (north) to 29.56 (south), slope 0.021; court-side parapet wall v -364.4..-363.6 top 30.40 | 2 |
| `M_CourtStrip`, `M_CourtStripE` | one-storey strip between the north wing and the courtyard, plus its east arm | 345.3..368.3 x -369.8..-364.4; 366.6..368.3 x -376.5..-369.8 | 28.71 / 28.75 | 1 |
| `M_EastWing3` | east wing, west half (between the court and the lobby) | 368.3..375.8 x -378.2..-364.4 | 33.43 | 2 |
| `M_EastWing2` | **entrance lobby** on Tech St: one tall storey, a glass front under a flat projecting canopy, steps up from Tech St | 375.8..386.85 x -382.0..-364.4 | 31.33 (east rim 31.6) | 1 tall |
| `M_EntrySkylight` | strip between the lobby and the tower. The lidar has no returns here while the DSM partly reads about 31.7, so it is taken as **glazing** | 375.8..386.85 x -384.85..-382.0 | 31.33 (placeholder) | - |

**Open courtyard:** u 345.3..366.6 x v -377.6..-369.8. It is at grade (about 24.7), with trees whose canopy reaches
29-33. It is not modelled: no roof, and the facade pass should give it inner walls.

**Posner Hall** (way/27591241) is a separate building. It abuts the north wing's east wall (u 367.3) and the east
wings' north walls (v -364.4). Do not model its faces. The HoA walls on those lines are party walls, so they need no
windows.

Key points:

| point | G (u, v) | world (x, y) |
|---|---|---|
| bar SW corner (Frew St front, west end) | (337.45, -396.40) | (223.03, -470.39) |
| bar SE corner (meets the tower notch) | (375.80, -396.40) | (260.06, -480.34) |
| tower SW | (371.15, -393.90) | (256.22, -476.72) |
| tower SE (Tech / Frew corner) | (387.35, -393.90) | (271.87, -480.92) |
| tower NE | (387.35, -384.85) | (274.22, -472.18) |
| lobby front, middle (Tech St) | (386.85, -376.00) | (276.03, -463.51) |
| lobby NE (at Posner) | (386.85, -364.40) | (279.04, -452.30) |
| SW addition SW corner | (328.30, -402.15) | (212.70, -473.57) |
| west strip NW corner | (328.30, -379.70) | (218.52, -451.88) |
| west wing NW corner | (333.65, -358.35) | (229.23, -432.65) |
| north wing NW corner | (341.85, -349.80) | (239.37, -426.53) |
| north wing NE corner (Posner) | (367.30, -349.80) | (263.95, -433.13) |
| courtyard centre (open) | (356.00, -373.70) | (246.83, -453.28) |
| rooftop mechanical centre | (345.75, -386.80) | (233.53, -463.27) |

## Elevations (for the facade pass)

### Frew St (south) front of the bar, v -396.4

- **Walls:** very light cream / buff brick (lighter than CFA's buff), with flat parapet coping at about 37.6.
- **Windows:** three rows of large windows in a regular rhythm.
  - Each window is about 1.5-1.8 m wide, with white frames and a horizontal transom.
  - There are about 13-14 bays across the visible width.
  - The window heads run in continuous bands.
- **Base:** a low basement band at grade with small windows and a railing.
- **Trees:** a row of large street trees stands in front, with canopy to about 37-40.
- **Storeys:** estimated floor-to-floor about 4.0 m, with the ground floor at about grade + 0.8. The bar is about
  13.3 m tall. Uncertain: confirm in Street View.

### SE tower, east face on Tech St

- **Walls:** tan brick.
- **East face:** a single vertical stack of windows near the south edge: 4 levels, then a louvre panel at the top.
- **Sign:** two lines, small, on the lower-left (south) part of the east face, near the stairs:
  `Carnegie Mellon University` / `HALL OF THE ARTS`. Model it as `SIGN_1` with text
  `^^Carnegie Mellon University\nHALL OF THE ARTS`.
- **North face:** a narrow slot of louvres / windows is visible.
- **Roof:** flat, with a slightly raised rim.

### Tech St entrance (lobby, `M_EastWing2`)

- One tall storey (about 6.6 m), with a recessed glass curtain wall.
- A thin flat white canopy runs the full width at about 4.5-5 m, from the tower to the lobby's north end, and projects
  1-2 m east.
- A broad flight of steps with handrails climbs from Tech St to the doors. The lawn in front slopes down.
- Doors: a single glass door pair near the tower side, at about v -381.
- A small box rises behind the canopy line (seen over the canopy). It may be the skylight strip upstand.

### West wing and SW addition (Kraus Campo / Peace Garden side)

- **West wing:** tan / buff brick, with punched windows in rows (3 + basement).
- **SW addition:**
  - Ground floor glazed with dark columns.
  - Brown metal roof panel in the centre.
  - Tan brick upper walls.

### North wing (facing Kraus Campo)

- The north face is clad in **bright blue panels** (2 storeys), with a lettered band on it (wording not read).
- The roof is grey, with a raised south parapet above the court strip.

### Courtyard faces

- Plain brick, with windows on all sides.
- Trees fill the court.

## Roof elements

- **Bar:** a membrane tray (low point 37.20), white mechanical housing `M_RoofMech` (2.2 m tall), and small vents.
- **Tower:** flat, with a 0.15-0.25 m rim.
- **SW addition:** brown standing-seam centre, with grey membrane rims and gutter.
- **North wing:** grey membrane, and a 0.8 m parapet wall on the south (court) side.
- **Lobby:** membrane, and the skylight strip next to the tower.

## Verify (massing)

| metric | value | target |
|---|---|---|
| `roof_residual_median_abs` | 0.036 m | ≤ 0.15 m, met |
| `roof_residual_p95_abs` | 0.12 m | ≤ 1.0 m, met |
| `cells_model_only_beyond_1m` | 0 | = 0, met |
| `iou_lidar_tolerant` | **0.822** | ≥ 0.97, missed |

The IoU miss is fully explained by things that are not HoA. `src/lidar_only.py` sorts the 491 lidar-only cells:

| cause | cells |
|---|---|
| **Posner Hall**, the abutting neighbour, inside the 6 m verify buffer | 203 |
| **Frew St street trees** south of the bar (z spread p5-p95 31-40) | 141 |
| **Courtyard trees** (open court, canopy 29-33) | 104 |
| Shrubs / low garden objects west of the wing (1-4 m tall) | 34 |
| Tech St kerb-side objects | 6 |
| CFA corner | 3 |

Without the Posner and tree cells, the tolerant IoU is **0.981**. Export will need
`--accept-iou "Posner Hall abuts the north/east sides inside the 6 m verify buffer, plus Frew St and courtyard trees; 0 model-only cells, residual median 0.04 m"`.

## Uncertainties

- **Floor count and floor heights:** inferred from one Street View frame and the heights. Count window rows again on
  every face.
- **Tower storeys:** probably 4 window levels plus a mechanical top.
- **Skylight strip:** `M_EntrySkylight` is inferred from missing lidar returns, so it could also be a deep light well.
  Its roof level is a placeholder.
- **SW addition:** whether it is the 2008 EDGE Studios addition is not confirmed. Its rim strips (36.6) may be a
  parapet-less ledge or walkway.
- **Sign:** the wording and position need a closer Street View frame. The north wing's lettering was not read.
- **Bar roof edges:** the 0.16 perimeter slopes are real (fit med |res| 0.014). They may be tapered insulation behind
  a parapet. The facade pass can add a parapet coping at about 37.65 on the outer line.

## Facades

`src/facades.py` re-runs `massing.py` in-process (without saving), edits the massing, builds the facade collections
and saves the .blend. It is re-runnable. Run it with
`"<blender.exe>" -b blender/hall_of_the_arts.blend --python blender/reference/hall_of_the_arts/src/facades.py`.

New imagery for this pass (Street View, all inside render-lock bursts, reference only):

- Nov 2024: Frew St looking N at the bar, the SW addition from the SW, Tech/Frew corner, Tech St at the lobby.
- Jun 2013: the west wing's west face from the Peace Garden, looking S.

### Massing edits (plan tops unchanged, so the lidar fit is unchanged)

- **Skinned walls:** the brick skin is `D` = 0.30 m thick, with its outer face on the lidar line. Behind it, the
  massing is pushed in by `D`. These walls are:
  - the bar's Frew front: `M_SouthBar`, `M_SouthBarEdgeS` and `M_SouthBarEdgeW`, all at v0;
  - the tower's east and south faces;
  - the west faces of `M_WestWing`, `M_WestWingN` and `M_WestStrip`, plus the north faces of the last two.
    `M_WestWingN` also runs 0.3 m further east into the north wing, so no slot opens.
- **SW addition:**
  - `M_SWAddition` is now the grey panel box only. It starts at the undercroft soffit `SWA_SOFFIT` = 27.6.
  - New `M_SWALobby`: a glazed ground-floor lobby on the Frew front line (v -396.4), from the grade to the soffit.
  - Under the box is an open undercroft with concrete paving and two slender dark round columns at the front corners.
- **Tech St lobby:**
  - `M_EastWing2` and `M_EntrySkylight` now stop at the glass front `U_LOBBY` = 384.0.
  - New `M_LobbyCanopy` (u 384.0..386.85, soffit 30.55, top 31.33): the deep flat roof canopy. Its white fascia plus a
    0.27 m upstand gives the lidar east rim of 31.6.
- **Walls:** the massing walls use `MAT_CreamBrick`, which replaces the massing's `MAT_BuffBrick`.

### Elevations

| face | what | numbers |
|---|---|---|
| Frew St front (`S_BAR`) | 12 bays x 3 rows of white 3-light windows with a low transom, in 0.3 m reveals; continuous cast-stone sill course and head line at every row; low basement band; parapet coping | centres u 338.45 + 3.02 k; sills 25.6 / 29.5 / 33.4; windows 1.95 x 1.8; parapet 37.65. The last 3 m before the tower notch is blank brick |
| Frew railing | posts every 2 m, top + bottom rails, pickets, following the grade | 1.0 m in front of the face |
| tower east (`E_TW`) | one window stack near the north edge (v -387.5..-386.1): 3 two-light windows over grey spandrel panels, a grey panel, a louvre on top; `SIGN_1` lower on the south part | windows 25.5-28.2, 29.4-32.1, 33.3-35.9; louvre 37.7-39.5 |
| tower south (`S_TW`) | 4 tall louvres at the top; 2 small stair windows at the west end | louvres 0.9 x 1.9 at 40.6-42.5; windows 0.8 x 0.9 at 33.0 and 36.5 |
| tower north (`N_TW`) | the same 4 louvres, surface-mounted (the lobby abuts below) | |
| tower top | coping ring | 43.97-44.15 (lidar rim 44.1-44.2) |
| lobby front (`E_LOBBY`, u 384.0, under the canopy) | brick, with a glass door pair near the tower (v -381.9..-380.1) and a 6 x 2 curtain wall (v -377.95..-369.8) to 30.0; brick end pier at the Posner end; concrete landing | landing 24.8 |
| entry skylight | glazed top (`MAT_SkylightGlass`), 8 white glazing bars | |
| west wing west (`W_WW`) | 7 bays x 3 rows of 2-light windows (1.8 x 1.6) in reveals, sill courses; basement louvre at the north end (Street View 2013) | pitch 3.05 |
| west strip (`N_WS`, `W_WS`), north end (`N_WWN`) | 1, 1 and 2 bays x 3 rows; copings | |
| SW addition | grey panel box (`MAT_MetalPanel`) with dark joint reveals every 1.45 m; full-height glazed slots either side of the box on the Frew face (u 328.3..330.3 and 336.25..337.6) and the east return; a glazed strip on the west face; mullioned dark ground-floor glazing | soffit 27.6 |
| SW addition roof | brown standing-seam centre with 11 seams every 0.5 m, plus grey metal flashings on the rims | |
| north wing | bright blue panel cladding (`MAT_BluePanel`) on the north and west faces, with joint lines every 2.4 m, and a white top flashing | |
| courtyard (`C_BAR`, `C_WW`, `C_CT`, `C_CTE`) | surface-mounted 2-light windows: 7 x 3 on the bar's north face, 3 x 3 on the west wing's east face, 7 + 2 one-storey windows on the court strip. They are not inset, because an inset would open slots between abutting blocks | |
| roofs | cast-stone copings on the bar's other three edges, E9 and the court strip; louvre bands, a door and a cap on the rooftop mechanical box; 4 small roof vents | |

### Collections

- `HALL_OF_THE_ARTS_FACADE_SOUTH` / `_EAST` / `_WEST` / `_NORTH` / `_COURT`
- `_ROOFS`
- `_WINDOW_DETAIL`, `_RAIL_DETAIL` and `_ROOF_DETAIL`: these have `cm_collide = 0`, and so does every window, louvre
  and rail object.

### Materials

- `MAT_CreamBrick`, `MAT_CastStone`, `MAT_Glass`, `MAT_WhiteMetal`, `MAT_MetalPanel`, `MAT_Louvre`, `MAT_RailSteel`,
  `MAT_Concrete` and `MAT_SkylightGlass` use the same names and colours as other heroes.
- `MAT_RoofMembrane` and `MAT_MetalRoofBrown` come from the massing.
- `MAT_BluePanel` is new.

### Sign

`SIGN_1` is a 4.5 x 1.0 m panel in brick colour on the tower's east face, at z 27.95-28.95, from v -393.15 to
-388.65. Its text is `^Carnegie Mellon University\nHALL OF THE ARTS`. The real letters are dark metal on cream brick,
but the runtime's default hero style draws light letters with no background. **The integrate step should add a style
to `data/signs.json`** (a shared file, so the lane did not edit it):
`"hall_of_the_arts": {"SIGN_1": {"style": {"font": "sans", "colour": "#3b3a36", "background": "none", "align": "left"}}}`.

### Verify after the facades

`iou_lidar_tolerant` is 0.8245 (massing 0.8223). `roof_residual_median_abs` is 0.036 m, `roof_residual_p95_abs`
0.12 m, `cells_model_only_beyond_1m` 0, and `model_max_z` 44.15 against a DSM max of 44.28. The IoU miss is the
same as before: Posner Hall plus trees. Export still needs the `--accept-iou` waiver given in "Verify (massing)".

Stats: 10,604 triangles, 12 materials, collider 7,804, shadow 264. All checks pass.

### Facade uncertainties

- **Frew St window frames:** they are white in the Nov 2024 imagery. The west wing's frames were dark grey in 2013;
  they are modelled white on the assumption that the 2021 renovation replaced them. Confirm with newer imagery.
- **Lobby glass front:** `U_LOBBY` (canopy depth 2.85 m) and the canopy soffit were estimated from one oblique frame.
- **SW addition west face:** its layout (one glazed strip) comes from the 2013 frame, before the colour change to
  light grey.
- **Undercroft depth:** the lobby on the Frew line is inferred.
- **North wing:** whether it has windows, and the wording of its lettered band, are still unknown. No imagery shows the
  whole north face, so it is modelled as blank blue panels.
- **Courtyard windows:** the bay counts are spacing estimates; the faces are hidden by trees in all imagery.
