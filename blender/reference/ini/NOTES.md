# Information Networking Institute (`ini`, OSM way/44156184): massing notes for the facade pass

4616 Henry St. The front and main entrance are on **Winthrop St** (south). Zebina Way runs along the west side,
the Henry St parking lot lies to the north, and the row houses of 4625-4631 Winthrop St adjoin on the east.
The building is a flat-roofed box of painted, off-white stucco or parged concrete with deep, recessed horizontal
ribbon windows, plus two rounded stair/elevator towers. It reads as a 1960s-70s commercial building refitted for
CMU (the INI was founded in 1989).

## Frame

Grid **G** is rotated +5.5 deg CCW from world: `x = u cos - v sin`, `y = u sin + v cos`. u runs east along
Winthrop St and v runs north toward Henry St. `src/massing.py` has `G()`, `rectG()` and `roundrectG()`. The probes
take `TH=5.5` (`src/lidar_probe.py`); `src/zgrid.py` is a max-z grid in G.

Ground (DEM): Winthrop sidewalk 2.1 (SE) to 3.3 (SW), median about 2.7. Zebina Way is 4.8 at mid-block.
North / Henry St side is 6.4-6.9. The site falls about 4 m from north to south, so the Winthrop level is fully
exposed on the south and is below grade at the north.

## Measured volumes (all in `INI_MASSING`)

| Object | Plan (G) | Top | Notes |
|---|---|---|---|
| `M_Main` | core u -218.75..-185.85, v 126.75..148.15 (measured walls minus `CORE` 0.30) | two roof planes, ridge u -201.94 | see below |
| `M_Parapet_S/N/W/E` | ring on the measured lines u -219.05 / -185.55, v 126.45 / 148.45, width 0.45 | 14.27 | metal coping top (`MAT_MetalPanel`) |
| `M_TowerS` | u -199.45..-193.60, v 124.10..127.90, south corners r 1.9 (facade pass; was 1.5) | 16.46 | rounded front tower on Winthrop St, projects 2.35 m |
| `M_TowerN` | u -208.75..-204.55, v 147.60..153.85, north end half-round, r 2.09 (facade pass; was 1.6) | 16.44 | rounded tower toward the Henry St lot, projects 5.4 m |
| `M_AnnexNW` | u -219.05..-208.75, v 148.45..151.90 | mono-pitch 10.25 (S) to 9.12 (N) | one storey; flush with the W wall; dark metal coping (Street View) |
| `M_RearBlockNE` | u -204.55 (= N tower E face)..-200.00, v 148.40..152.30 | 14.20 flat | beside the N tower; dead-flat returns; outside every OSM outline |
| `M_RTU_*`, `M_Fan_*` | see `ROOF` in massing.py | 14.46-15.45 | rooftop AHUs, ducts, fans (tops are point p50) |

**Roof deck** (least squares on 5,800 returns, |r| median 0.015 m):
W plane `z = 19.52134 + 0.02867 u + 0.00078 v`, E plane `z = 7.79019 - 0.03029 u - 0.0005 v`.
The deck is 13.36 at both side walls and 13.84 at the ridge (u -201.94, running N-S). The parapet stands
0.43-0.9 m above the deck.

**Core inset:** the main block core is 0.30 m inside the measured wall lines on all four sides. The parapet ring
sits on the true line and overhangs that gap. The facade pass must build the stucco skin (spandrel bands, piers,
window reveals, base) out to the measured lines `M_W/M_E/M_S/M_N`, from ground up to the parapet underside
(about z 13.31). The towers, annex and rear block are on their measured lines with no inset.

## Elevations (Google Street View Nov 2024 / Nov 2020, Google 3D obliques: reference only)

- **Materials:** smooth off-white painted stucco / parged concrete on every elevation and both towers
  (`MAT_StuccoWhite`, 0.80/0.79/0.75). Window bands are dark glass in dark frames, set deep in the wall (about
  0.3 m reveals) with a projecting sill line. Parapet coping is metal.
- **Levels:** Winthrop sidewalk about 2.7 to parapet 14.27 is 11.6 m, which gives **three storeys above Winthrop
  at about 3.6 m floor-to-floor** (decks about 2.9 / 6.5 / 10.1, roof 13.4-13.8). CMU's INI building policies
  list a Winthrop level (reception, academic and student services, the DEC@Henry classroom), a garage, a
  basement and the roof. The 2nd floor is the student space. The Henry St (north) grade at 6.4-6.9 is close to
  the 2nd-floor level.
- **South (Winthrop St):** the round-fronted `M_TowerS` stands just east of centre (u -199.5..-193.6).
  - **West of the tower:** at street level is a glazed aluminium entrance door pair with a sidelight (about
    u -201.5..-200), the red/grey "ini Information Networking Institute" wall sign with an address plaque left of
    the door, and further west a grey **roll-up garage door** (u about -218..-213). Above are two ribbon-window
    rows; the lower one is long, about 9 m.
  - **East of the tower:** three stacked ribbon windows about 5.5 m long (Winthrop level, L2, L3), each in a
    deep reveal.
  - **Tower and base:** the tower is blank stucco with a wall-mounted light and conduit at about 3.5 m. The
    base is a planting strip with gravel in front of the wall.
- **West (Zebina Way):** long ribbon windows on 3 rows in deep reveals, separated by broad stucco spandrel
  bands and piers. The NW annex wall is plain stucco with a dark sloping coping that falls to the north.
- **North:** this side is mostly hidden by `M_TowerN` (rounded north end), the annex and the rear block. Facing
  the Henry St parking lot, the tower and rear block probably carry the Henry-side entrance (the INI pin sits
  there). The facade pass should confirm in Street View from Henry St / the lot.
- **East:** a party wall against way/543159700. A gap of about 1.5 m at z 12.2 is visible in the lidar between
  the parapets, so the east face is mostly hidden: plain stucco only.
- **Roof:** light grey membrane with rust patches. The AHU group west of the ridge is L-shaped, with a
  six-fan hood on its NE leg and white ducts running to the east units. There are about 10 small fans and
  hatches.

## Lidar fit (`node scripts/hero.mjs verify ini`)

roof_residual median 0.023 m, p95 0.222 m, bias -0.022; cells_model_only_beyond_1m 0; iou_lidar_tolerant
0.7935, waived (`--accept-iou`). All 234 lidar-only cells are outside the walls:

| Source | Cells | Detail |
|---|---|---|
| way/543159700 | 90 | abuts the E wall |
| way/543159694 and way/543159705 | 54 | behind the N wall |
| way/44156183 | 26 | across Zebina Way |
| tree crown | 44 | 28 m crown over the NE corner, HAG 15-23 m |
| street clutter and neighbour edges | 20 | edges the OSM outlines miss by 1-1.5 m |

With those masked, the tolerant IoU is **0.984** with 0 model-only cells (`src/iou_probe.py`). The worst
residual cells are DSM smear around the rooftop units (up to 1.4 m above the deck next to `M_RTU_A`/`D`).

## Uncertainties

- The east rooftop units `M_RTU_E1..E3` sit under the NE tree crown (points filtered z < 16.2). Their plan is
  approximate (±0.5 m).
- `M_RearBlockNE` is attributed to the INI by elimination (flat 14.2 roof, between the N tower and
  way/543159705). Its use (lobby / mechanical) is unknown, so check it from the Henry St lot.
- The tower corner radii (1.5 S, 1.6 N) are fitted from the 0.5 m edge rows. The south tower looks nearly
  semicircular at street level, so widen the radius in the facade pass if Street View confirms it.
- Floor heights are derived from the overall height. Window-row sill/head levels need a Street View check.

## Sources

- USGS 3DEP PA_17County_D24 lidar (2024), via `ref.json`.
- CMU INI facilities pages and building policies (2021/2023): https://www.cmu.edu/ini/about/facilities.html,
  https://www.cmu.edu/ini/student-services/resources-files/inibuildingpolicies-2023-8-25-23.pdf
- Google Maps 3D / Street View (Nov 2020, Nov 2024): reference only, nothing saved.

## Scripts

`src/massing.py` (rebuild + verify + save), `src/lidar_probe.py`, `src/zgrid.py`, `src/blobs.py` (rooftop
blobs), `src/iou_probe.py` (lidar-only cell classes + masked IoU). `src/_pts.npy` is a cache of the ref points.

## Facades (pass 2, `src/facades.py`)

`blender -b blender/ini.blend --python blender/reference/ini/src/facades.py` re-execs `massing.py` (no save), rebuilds
`INI_FACADE_S/W/N/E`, `INI_ROOFS` and `INI_TRIM_DETAIL` (`cm_collide = 0`), adds box UVs, runs the lidar check and saves.

**Sources (reference only, nothing saved):** Street View Nov 2024 from Winthrop St at the south tower (pano at
u -197.8 v 120.6, head-on), from the Winthrop / Zebina corner (u -217.6 v 120.4, headings 20 / 40 / 345) and from the
Henry St lot (u -203.6 v 178.6, heading 183, zoomed); Street View Nov 2020 in Zebina Way (u -220.5 v 141.3, 1.5 m
from the west wall). Positions were measured by fitting the head-on Winthrop camera to the door sill (2.85) and the
coping (14.27); the fit put the camera 5.96 m from the wall, which matches the pano position.

**Levels:** window rows R1 4.85-6.00, R2 7.75-8.95, R3 10.75-12.00 (about 3.0 m apart). All openings are punched
ribbons in 0.30 m reveals (back to the core), with dark glass at w -0.26, dark frames and mullions, and a light metal
sill. The Henry St grade (6.8) sits about 1 m below the R2 sill, so the rear-block entrance is at about the 2nd-floor
level.

| Elevation | Built (grid G u / v) |
|---|---|
| South, west of tower | R2 + R3: 5.5 m window u -218.20..-212.70 (3 lites), pier with the vent pipe (u -211.95, elbow at 5.6, 0.65 m over the coping), 8.6 m window -211.30..-202.70 (5 lites), 1.3 m window -201.05..-199.75. Ground: louvre -214.40..-212.90 (z 4.8-5.8), grey roll-up door -211.00..-208.60 (to 5.60), `SIGN_1` "ini" logo -202.65..-201.50, `SIGN_2` address plaque, entrance (sidelight + door + transom at +2.15) -201.40..-199.75 against the tower. `SIGN_3` "Carnegie Mellon University" -218.20..-213.60 at z 12.18-12.75. Flood lamp at the SW corner top. |
| South, east of tower | R1 / R2 / R3: 6.4 m windows u -193.30..-186.90 (3 lites; the R1 window has 3 lites in Street View). 1.35 m end pier. |
| South tower | Plain stucco, round front (r 1.9), metal coping band, wall lamp on the front at z 7.0. |
| West (Zebina Way) | R2 + R3: four windows, v 128.80-133.00, 134.20-138.40, 139.60-143.60, 144.80-147.90 (2 lites, 1.2 m piers). The Winthrop level is blank. The annex wall is plain. |
| North, west part | Over the annex roof: R3 7.0 m window u -218.42..-211.45 (4 lites) and 1.15 m window -210.40..-209.25. `SIGN_4` "Carnegie Mellon University" -218.40..-212.60 at z 12.22-12.80. Steel guardrail behind the parapet (u -217.45..-210.55, top 14.87). |
| North tower | Half-round north end (r 2.09), metal coping band. |
| Rear block (Henry St entrance) | Glass door pair u -204.50..-202.70 (2.2 m), R3 window above it, lamp over the door, `SIGN_5` "ini" logo (-201.70..-200.50) and `SIGN_6` "4616" beside the door. |
| North, NE part | R2 + R3 window u -199.60..-195.70 (2 lites), partly seen over the neighbour. |
| East | Party wall: plain stucco skin with a coping lip. |
| NW annex roof | Dark standing-seam metal (`MAT_MetalPanelDark`, 20 seams) falling north, with a charcoal eave gutter and west rake trim. |

**Materials (6 visual + 2 sign):** `MAT_StuccoWhite`, `MAT_RoofMembrane`, `MAT_MetalPanel` (sills, coping lips,
louvre slats, roll-up door, pipe, rail), `MAT_Glass`, `MAT_MullionDark`, `MAT_MetalPanelDark`; sign panels
`MAT_SignWhite` and `MAT_SignDark`.

**Checks:** `hero.mjs stats ini` passes: 2,328 triangles, shadow 392, collider 1,730. `hero.mjs verify ini --accept-iou`:
roof median 0.023, p95 0.222, tolerant IoU 0.7961 (up from 0.7935: the rounder towers removed 3 lidar-only cells),
0 model-only cells, max z 16.48. Renders matched to Street View: Winthrop head-on at the tower, the Winthrop/Zebina
corner (h 40), the Henry St lot (h 183) and Zebina Way (h 160). Openings, row levels, the louvre / roll-up door / pipe
order and the north-side composition line up.

**Open questions:**
- South tower radius: Street View reads as almost half-round, but the lidar edge row allows about r 1.9 at most. The
  r 1.9 is a compromise.
- The NE part of the north wall (u -200..-185.55) is mostly hidden by the neighbours, so the R2/R3 window there is a
  guess from one partial view.
- The west-face window ends are measured from 1.5 m away and have about 0.3 m of uncertainty. The north-most window
  may be shorter.
- Letter wording comes from Street View. No sign styles were added: `data/signs.json` is shared, so the runtime
  default font and colour apply. The real letters are red ("ini" logo and the serif CMU wordmark), with grey
  sub-lines on the ini logo.
- The rooftop guardrail height is read from one distant view.
