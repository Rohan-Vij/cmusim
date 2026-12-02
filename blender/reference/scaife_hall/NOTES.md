# Scaife Hall (new, 2023): massing notes

OSM `way/27550292` is the **demolished 1962 Scaife Hall** (tag `note=Demolished 2020`). Its outline is close to the
new building (west wing ≈ new tower, east wing ≈ new bar), but every number below comes from the 2024 lidar
(USGS 3DEP PA_17County_D24, Apr-May 2024), checked against Google 3D obliques (8 headings + top-down) and Street View
(Nov 2024). Google imagery was used as reference only.

## Building

- **Alan Magee Scaife Hall of Engineering**, Mechanical Engineering. Architect **KieranTimberlake**; construction
  manager PJ Dick; landscape OLIN. Construction began Jan 2021; grand opening Nov 2023. About 85,000 sf, LEED Gold
  target, 6 storeys total. Address 4805 Frew St.
- Three volumes (Architectural Record; CMU CDFD):
  - **Plinth/podium**: 2 storeys of **black brick** dug into the Junction Hollow slope (labs, drone arena, levels A and B).
    Its roof is the paved plaza at campus grade.
  - **Bar ("north mass")**: 2 storeys of seminar rooms and offices, **lifted** above a ground storey. It contains the
    **portal**, an emergency-vehicle passage from Frew St to the plaza and Hamerschlag Dr.
  - **Tower ("south mass", the cube at the SW corner)**: 4 storeys above the plaza (auditorium of 200+ seats, faculty
    offices), on top of the plinth. That gives 6 storeys on the hollow side.
- Upper volumes: **champagne-coloured aluminium rainscreen panels and vertical fins**, back-painted glass spandrels in
  the window bays. **Unitized curtain wall on the cube's north and east elevations** (Street View shows dark glass
  with fins on the tower's east face). Black brick on the plinth and on the bar's ground storey.

Sources for the manifest:
- https://www.architecturalrecord.com/articles/17815-kierantimberlakes-partially-buried-scaife-hall-revitalizes-a-neglected-corner-of-carnegie-mellons-campus
- https://www.cmu.edu/cdfd/buildings/scaife/index.html
- https://www.cmu.edu/news/stories/archives/2023/november/cmu-celebrates-alan-magee-scaife-hall-grand-opening
- https://aiaphiladelphia.org/news/context-winter-2025/1318/1318-Design-Profile-Alan-Magee-Scaife-Hall-Of-Engineering-At-Carnegie-Mellon-University

## Frames

- W = world: X east, Y north, Z = NAVD88 − 272.
- **G = building grid, rotated −15.8° (clockwise) from world.** `x = u·cos − v·sin`, `y = u·sin + v·cos` with th = −15.8°.
  u runs along the bar (ESE, the "east" direction), and +v is NNE ("north"). Tower, bar, plinth and yard are all square
  on G. Both the tower and the bar fit −15.8° ±0.5° (src/fit_edges.py). All of src/massing.py works in G.
- Elevation names below use the G directions: "south" = Frew St / courtyard side (−v), "west" = Junction Hollow (−u),
  "north" = plaza / Hamerschlag side, "east" = Porter Hall side.

## Volumes (collection `SCAIFE_HALL_MASSING`, 280 tris)

| Object | G extent (u; v) | z | Notes |
|---|---|---|---|
| `M_Tower` | −80.85..−54.40; −420.25..−392.05 (26.45 × 28.2 m) | ground → **26.45** roof | From grade (≈ −2.7 W lane, ≈ 0..7 S slope) up. Black brick below the plaza line 8.1 on the W and S faces |
| `M_TowerParapet_[NSEW]` | 0.8 m ring inside the roof edge | 26.45 → **27.7** | Top of the fin/panel rainscreen |
| `M_Bar_Upper` | −65.00..−21.35; −397.65..−381.05/−380.55, notched by the tower's NE corner (u < −54.4 → south edge = tower N face −392.05) | **12.40** soffit → **22.30** roof | Lifted 2 storeys. North edge drifts 0.5 m over its length |
| `M_Bar_Ground_W` | −64.0..−42.5, set back 1.0 m from the upper faces | ground → 12.40 | Ground storey W of the portal (café / lobby: wood + glazing at the W, black brick) |
| `M_Bar_Ground_E` | −36.5..−22.35, set back 1.0 m | ground → 12.40 | Ground storey E of the portal (black brick, see Street View from Frew St) |
| **portal** (void) | u −42.5..−36.5, full depth of the bar | 8.1 → 12.40 | Through-passage Frew St → plaza. Width from Street View 2024-11 (±1 m) |
| `M_Plinth_North` | −78.30..−54.40; −392.05..−363.00 | ground → **8.10** | Plinth north of the tower. Roof = plaza paving (DSM 8.0-8.2; the lidar ground class includes it). Exposed black-brick wall on the W (lane at −2.7) and N (ground 1..4) |
| `M_PlinthRail_W`, `_N` | 0.3 m walls on the plinth's W edge and on its N edge from u −78 to −63 | 8.10 → 9.20 | Guard wall / railing line (dense returns at u −78.1 and v −362.5) |
| `M_ServiceYard_N` | −21.35..−13.60; −384.5..−379.5 | ground → 11.70 | Covered service/dumpster yard between the bar's E end and Porter Hall's W wall |
| `M_ServiceYard_S` | −18.2..−15.0; −392.0..−384.5 | ground → 11.45 | Narrow covered strip running south |
| `M_RoofPenthouse` | −71..−63; −416..−402 | 26.45 → **30.50** | Main mechanical penthouse (light grey in imagery) |
| `M_RoofMech_*` | see massing.py `MECH` | 27.85 … 30.5 | N AHU block 28.85, step 29.55, E units 28.45 / 28.05, W exhaust fans 30.5 (stacks to 31.3), W unit 28.6, SE 29.25 / 27.85 |

Key world corners: tower SW (−192.22, −382.36), SE (−166.77, −389.56), NE (−159.09, −362.43), NW (−184.54, −355.22);
bar NW (−166.30, −348.95), NE (−124.16, −360.36), SE (−128.82, −376.81), bar/tower SE notch (−160.62, −367.81);
portal S mouth (−149.17, −371.05)…(−143.39, −372.69); plinth NW (−174.18, −327.97).

## Levels and floor lines

- Plinth: Level B ≈ −2.7 (the flat paved lane along the W foot of the plinth and tower, DSM −2.7), Level A ≈ +2.7.
- Plaza / L1 = **8.1** (plinth roof, N plaza, S courtyard at Frew St ≈ 8.0-8.7).
- Slab-edge returns on the bar's long faces and on the tower's E face: **12.3-12.4** and **17.6**. Bar soffit 12.4, so the
  bar's floors are about 12.9 and 17.6, and its roof is 22.3. The tower shares these lines; its 4th floor is about 22.0
  and its roof 26.45. Floor-to-floor ≈ 4.6-4.8 m (lab building).
- The tower's E curtain wall: slab edges / sunshades reach u ≈ −53.8, 0.6 m outside the parapet line (−54.4). The
  facade pass can project its fins/shades to there.

## Elevations (for the facade pass)

- **Bar south (Frew St courtyard), u −54.4..−21.35:** 2 storeys of champagne aluminium with full-height vertical fins,
  about **2.6-2.8 m bays** (≈ 12-13 bays). Each bay has a tall window per floor and a narrow spandrel band at the floor
  line. There is a thin flat roof slab with a small overhang at 22.3. The ground storey is recessed and dark: black
  brick at the E, wood soffit and glazing at the W near the café. The portal mouth is under the bar at u −42.5..−36.5
  (bollards, paving runs through).
- **Bar north (plaza):** the same 2-storey fin rhythm (≈ 17 bays over 44 m). The ground storey is darker and set back,
  with café/lobby glazing.
- **Bar east end (Porter side):** black-brick ground storey; the aluminium-fin upper volume overhangs it slightly. The
  service yard (dumpsters, green container in Street View) is tucked between it and Porter Hall.
- **Tower east (courtyard) and north:** unitized curtain wall (dark glass) with champagne vertical fins and horizontal
  shades at the floor lines. 4 storeys above the plaza.
- **Tower south and west:** champagne aluminium panels with vertical fins and punched/strip windows, 4 storeys. Below
  the plaza line (8.1) is **black brick** with 2 rows of windows (labs). On the W this is ≈ 10.8 m of black brick
  (−2.7 → 8.1). On the S it tapers with the slope to Frew St.
- **Plinth W face (hollow side, north of the tower):** 2 storeys of black brick with windows, a guard wall at 9.2,
  and the paved lane at −2.7 at its foot (retaining wall beyond, outside the model).
- **Roofs:** bar = **green roof** (sedum trays, a dark grid in imagery), flat at 22.3, no parapet in the lidar. Tower
  = light membrane with a parapet at 27.7 and the grey penthouse plus units listed above.
- **Plaza (plinth roof) between the bar and Hamerschlag:** light/dark striped paving with planters and a stair down to
  the W lane at the NW. This is landscape (`landscape-area`), not part of the hero.

## Lidar fit (hero.mjs verify)

roof residual median **0.05 m**, p95 **0.15 m**, bias −0.05, cells_model_only_beyond_1m **0**,
**iou_lidar_tolerant 0.9398** (misses both the 0.95 gate and the 0.97 target), iou_lidar 0.81.
I checked all 112 lidar-only cells against the raw points:

| cells | what | why it is not modelled |
|---|---|---|
| 30 | Junction Hollow slope W of the tower and plinth | Tree crowns (DSM 9-16 over DEM −6) and the paved lane / retaining edge at −2.7 (about 2.5 m over the interpolated DEM). Site, not building |
| 28 | Porter Hall's west wing and eaves (u −14..−12, DSM 18-25) | A neighbour building inside the 6 m verify band around the old OSM outline |
| 27 | Courtyard E of the tower | Ornamental trees (Street View), DSM 10-15, plus curtain-wall returns spilling 1.4 m |
| 12 | S of the tower | Shrubs and stairs on the slope (sparse 6-8 m points) |
| 8 + 4 | Along the bar's N face / in front of its S face | Planters and small trees (sparse returns at 10-12) |
| 3 | Bar E end at u −20 | DSM smear of the E-facade returns (12.2-17.6) |

Without the Porter Hall cells the tolerant IoU is **0.954**. Without trees and neighbours it is above 0.98. The export
pass should pass `--accept-iou "lidar-only cells are trees on the Junction Hollow slope and in the courtyard, plus
Porter Hall's west eaves inside the verify band of the demolished-building OSM outline; roof residual 0.05/0.15"`.

## Uncertainties

- Portal position and width (u −42.5..−36.5) come from one Street View frame (±1 m). Its clear height is the bar
  soffit 12.4 (≈ 4.3 m over the plaza).
- Ground-storey setback (1.0 m) and its exact glazing/brick split are estimated from imagery.
- The plinth's buried extent east of u −54 and under the plaza is unknown. The model only shows what stands above grade.
- The cooling towers (teal) seen near Roberts/Hamerschlag at the plaza's NW are not in this lidar crop as a
  structure, so they are not modelled.
- The bar roof has no detectable parapet (flat 22.3, with an edge overhang in imagery). A thin slab fascia belongs to the facade pass.

## Scripts

- `src/massing.py`: rebuilds the massing, runs the lidar check, saves. Re-runnable.
- `src/fit_edges.py`, `src/lidar_probe.py` (raster/dsm/edges/grid/section, env `TH=-15.8` for G),
  `src/verify_cells.py` (dumps every disagreeing cell with G coords).
- Images: `raster_all.png`, `raster_rot.png`, `raster_roof.png`, `raster_low.png`, `raster_mid.png`, `dsm.png`,
  `dem.png`, `sec_v386.png`, `sec_v405.png`, `sec_u72.png`.

## Facades (pass 2)

`src/facades.py` (re-runnable) re-runs `massing.py` without verify or save. It then rebuilds every other child
collection of `SCAIFE_HALL`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. The facade geometry sits
on the massing faces (relief 0.03-0.40 m, roof slab 0.9 m, tower E/N shades 0.6 m). No boolean cuts and no massing
edits, so the lidar fit is unchanged except that the relief fills edge cells.

Imagery used (reference only): Street View Nov 2024 at 4829 Frew St (h10 bar south, h300 tower east) and 4807 Frew St
(h345 tower south + sign), plus Google 3D obliques from S, SSE and W. Comparison renders are in `renders/`:
`sv1_frew_h10`, `sv2_frew_h300` and `sv3_frew4807_h345` at the same spots with the eye 1.6 m over REF_terrain, plus
`plaza_nw`, `plaza_n`, `air_sse` and `air_wnw`.

| Collection | Content |
|---|---|
| `SCAIFE_HALL_FACADE_SOUTH` | Bar S: 12 bays (Array of linked `FM_BarBay_win_*`). Each bay is a 0.70 m champagne pilaster (0.40 deep) and a window column: sill panel 12.4-13.0, L2 glass 13.0-17.0, spandrel 17.0-18.1, L3 glass 18.1-20.7, panel 20.7-21.4, recessed top panel to 22.3. A 1.4 m solid pilaster wraps the E corner. Slab edge under the bar at 12.1-12.4 and a thin roof slab at 22.30-22.62 overhanging 0.9 m. Ground storey W of the portal: timber cladding with battens, café storefront with doors, dark head band. Tower S: punched windows (7 columns on a 2.2 m pitch, 0.95 m wide, dark panel under the glass) on the W part, folded solid panels (alternate strips 0.13 m proud) on the E part, a 3-pane ground-band window, black-brick base with Level A windows where above grade, `SIGN_1` |
| `SCAIFE_HALL_FACADE_NORTH` | Bar N: 16 bays along the drifting edge, end pilasters wrap both corners. Ground storey: lobby/café storefront W of the portal (2 door pairs), black brick E of it with a glazed bay at the portal and a service door. Tower N: unitized curtain wall W of the bar (12.4-22.45, transoms 17.6/21.7, spandrel band, shades), storefront on the plaza with doors, fin storey 22.45-26.45 across the full width, parapet band. Brick below the plaza W of the plinth. Plinth N: black brick with Level A windows and the guard wall + concrete coping. Service-yard overhead door + fascia |
| `SCAIFE_HALL_FACADE_EAST` | Tower E: solid SE zone (5.8 m, one narrow window column), 2-storey curtain wall + 0.6 m shades, fin storey to 26.45, glazed ground storey behind a 3-column line, door. Bar E end: 6 solid bays |
| `SCAIFE_HALL_FACADE_WEST` | Tower W: 10 window columns on a 2.82 m pitch, 4 storeys above the plaza, over black brick (-2.7..8.4) with 2 rows of lab windows (Level B/A). Plinth W: brick with 2 window rows, guard wall to 9.2 with coping. Bar W end: 4 bays + lobby storefront under it |
| `SCAIFE_HALL_FIN_DETAIL` | Non-colliding mullions, transoms, fins, shades, door frames, sill frames, battens |
| `SCAIFE_HALL_ROOFS` | Bar green roof: 0.6 m paver margin, a field of light ballast pavers (the white dots in the obliques), 2 hatches. Tower: penthouse louvre band + cap, 3 exhaust stacks to 31.3, hatch, walkway pads |

Materials: new `MAT_AluminiumChampagne` (no other hero uses it; warm near-white matte, base 0.80/0.76/0.67, metallic 0.2
since the export pass), shared `MAT_DarkBrick`, `MAT_Glass` (bar + punched windows, dark blue-grey),
`MAT_GlassLight` (tower curtain wall, blue-grey), `MAT_GlassDark` (doors), `MAT_SpandrelGlass`, `MAT_MullionSilver`,
`MAT_DarkPanel`, `MAT_Louvre`, `MAT_Concrete`, `MAT_MetalPanel`, `MAT_GreenRoof`, `MAT_RoofMembrane`. New:
`MAT_WoodCladding` (café wall under the bar). 14 materials in total.

Sign: `SIGN_1` text `^Carnegie Mellon University\nSCAIFE HALL`, a 7.0 × 1.7 m panel on the tower S ground band
(u -63.6..-56.6, z 9.6-11.3). The real letters are dark grey on champagne. The hero default draws light letters, so
the **integrate step** should add `"scaife_hall": {"SIGN_1": {"text": ..., "style": {"colour": "#3b3b3b"}}}` to the
shared `data/signs.json`. That file is outside this lane, so I did not edit it.

Results: **6,414 tris** (60k budget), 54 mesh objects, 14 materials. `hero.mjs stats` ok: SHADOW 280/3000, COLLIDER
4,776/16,000. `hero.mjs verify` ok: **iou_lidar_tolerant 0.9565** (was 0.9398, so the 0.95 gate now passes),
iou_lidar 0.874, roof median 0.06 / p95 0.14 m, bias -0.05, model-only cells 0, lidar-only cells 81 (was 112),
model_max_z 31.3 (stacks) vs DSM 31.71. Only the 0.97 target is missed, for the reasons in "Lidar fit" above
(trees, plus Porter Hall's eaves in the verify band). The export pass no longer needs `--accept-iou`, but the review
should quote that explanation for the target miss.

Facade uncertainties:
- The ground storeys under the bar (glazing / brick split, door positions) and the tower's plaza-level entrances
  come from obliques only. The north side has no current Street View (the 2019 car imagery predates construction).
- Tower S window count and pitch (7 columns × 2.2 m), the folded-panel rhythm, and the tower W column count (10)
  are read from oblique imagery (±1 column).
- Tower N curtain wall: per NOTES/Architectural Record ("north and east"). It was seen only in a low-resolution oblique.
- The bar roof's white dots are modelled as light ballast pavers. They could be skylights or drains.
- Gotcha for later renders: `render_view.py --out` with a relative path writes under `C:/blender/...` (drive
  root). Pass an absolute path.

## Export pass (2026-12-02)

The review fixes are in REVIEW.md under "Fixes after review". These change the numbers above:
- The volumes are now **cores 0.30 m (`INS`) behind the measured lines**: tower, bar, and plinth W/N. The measured
  lines in the tables above are still the outer faces of the facade skins and slabs.
- `M_Bar_Ground_W` is the lobby at u −64..−50 only. Under the bar, u −50..−36.5 is an open undercroft joined to
  the portal, with `M_Cafe` in it.
- There are 3 new massing boxes on the tower roof: `M_RoofMech_C`, the moved `M_RoofMech_SE2`, and `M_TowerLedge_E`.
- 6,954 tris. Verify: tolerant IoU 0.9582, roof median 0.07 / p95 0.26.
- `src/offset_scan.py` checks for depth fighting. Re-run it after any facade change; glass must stay ≥ 0.2 m clear.
