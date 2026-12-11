# Ruskin Hall (`ruskin_hall`): massing notes for the facade pass

University of Pittsburgh residence hall at N Bellefield Ave and Ruskin Ave (OSM way/154400675). Not CMU: `cmu:false`.
Built 1921-22 by H. L. Stevens & Company as the Ruskin Apartments. The annex facing N Bellefield Ave was added
in 1925-26. Graves Design Group renovated it in 2008 into 178 apartment units. 240 rooftop solar panels were added in 2024.
It is a contributing building in the Schenley Farms Historic District (NRHP 1983). Wikipedia says 8 stories and OSM says
`building:levels 9`. The obliques show eight window rows plus an attic storey above a cornice band.

Sources: Wikipedia "Ruskin Hall" (https://en.wikipedia.org/wiki/Ruskin_Hall); Graves Design Group project page
(https://www.gravesdesigngroup.com/ruskin-hall); OSM tags (architect H.L. Stevens & Company, brick, flat roof).
Geometry: USGS 3DEP 2024 lidar (ref.json). Appearance: Google Maps 3D obliques, used only as a visual reference.

## Frame

Script: `src/massing.py`, which can be re-run. Analysis helpers: `src/lidar_util.py`, `src/profiles.py`, `src/fit_edges.py`,
`src/roof_objects.py`, `src/lidar_only.py`, and `src/plot_uv.py` for the plan plot with `_plan.json` overlaid.

- Plan frame `TH = 43.6 deg` CCW from east. **u** runs NE along the long south wing. **v** runs NW toward Bigelow Blvd.
  `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`. `_plan.json` stores the polygons in (u, v).
- The Bellefield annex at the east end is on a second grid turned `PH = -24.5 deg` from (u, v):
  `s = u cos PH + v sin PH`, `t = -u sin PH + v cos PH`. Its walls are s -486.85 (W), s -471.65 (E, the N Bellefield
  front), t 411.2 (S) and t 429.1 (N).
- The original 43.6 deg grid was fitted from the lidar. The OSM outline is drawn about 0.4 deg off, and its south wall
  is about 0.9 m too far north.

## Plan (u, v), walls fitted on roof and parapet returns

The plan is a fat "E" lying on its back, open toward the NE (Information Sciences Building) and the W (Ruskin Ave):

| Part | Extent |
|---|---|
| South wing (long, parking-lot side) | v 571.6 .. 587.22 (586.8 west of the spine), u -323.8 .. annex |
| West spine | u -312.3 .. -297.25, v 586.8 .. 605.95 |
| North wing | v 605.95 .. 621.15, u -323.8 .. -294.35 (it steps out to -294.35 north of v 613.8) |
| Light-well notch | u -297.25 .. -292.75, v 583.4 .. 587.22, roofed at 18.0 one storey up (`M_LightwellRoof`) |
| West court (Ruskin Ave side) | u < -312.3 between v 586.8 and 605.95, full of trees 15-20 m tall |
| East court (between the spine and the ISB) | open to the NE, with trees by the spine |
| Annex (N Bellefield) | rectangle on the skew grid; corners in world x, y: SE (-580.24, 234.23), NE (-586.09, 251.15), NW (-600.46, 246.17) |

Outline corners in world x, y are in `_plan.json` as (u, v); use `W(u, v)` in massing.py to convert. Examples:
SW corner (-628.67, 190.64), NW corner (-662.84, 226.52), NE corner of the N wing (-641.52, 246.83),
S wall meets the annex at (-584.42, 232.78).

## Heights (z = NAVD88 - 272)

| Item | z |
|---|---|
| Grade | 11.2-11.8 along the S wall, parking lot and N Bellefield (lowest); 12.8 at the W wall of the S wing; 13.1-13.6 in the courts and notch; 13.6-14.1 along the N wing (highest) |
| Roof, west part (wings + spine) | 41.40 (`M_Body_W`); membrane 41.25-41.5 with crickets |
| Roof, south wing east of the spine + annex | 41.22 (`M_Body_E`) |
| Parapet coping | 41.93, 0.5 m thick, on the whole outline (`M_Parapet`, faces `MAT_Limestone` on top) |
| Wall height above grade | about 29.5 m at the S wing and annex, about 28 m at the N wing |

Floor module: 8 floors + attic over about 28-30 m, so about 3.1-3.2 m floor to floor. A raised base is visible on
the low (south and east) sides because grade falls about 2.5 m from the N wing to the parking lot.

## Roof objects (boxes from 0.25 m point grids; tops = point medians + 0.04 m DSM lift)

| Object | Extent (u, v) | Top |
|---|---|---|
| M_PH_Spine (big stair/elevator head) | -306.2..-300.8 x 593.3..599.25 | 46.20 |
| M_PH_SpineUnit (low unit against the E parapet) | -300.8..-297.75 x 593.45..599.4 | 42.38 |
| M_PH_North (elevator overrun) | -309.9..-306.5 x 608.2..611.45 | 46.35 |
| M_PH_NorthBase (machine room under it) | -311.0..-305.5 x 608.05..612.15 | 44.42 |
| M_PH_NorthUnit / NorthUnit2 | -308.0..-305.4 x 612.4..614.35 / -305.0..-303.3 x 606.5..608.6 | 42.86 / 42.88 |
| M_PH_SouthW | -309.85..-306.45 x 581.1..584.35 | 43.69 |
| M_PH_SouthMid (long) | -304.2..-300.55 x 576.8..584.3 | 44.09 |
| M_PH_Notch | -295.7..-290.15 x 579.4..583.35 | 45.45 (point tops 45.16-45.69, possibly a slight slope) |
| M_PH_SouthVent / SouthVent2 | -313.0..-311.45 x 581.15..582.85 / -319.0..-318.0 x 578.6..579.6 | 42.55 / 43.40 |
| M_PH_Annex (s, t grid) | s -483.95..-480.9, t 419.35..422.4 | 46.35 |
| M_PH_AnnexBase | s -483.95..-480.85, t 418.55..423.3 | 44.27 |

In the obliques the penthouses are buff brick with dark flat tops. Two light rooftop units (HVAC) sit on the spine
and the S wing. The 2024 solar panels do not show as a separate level in the lidar (the membrane reads 41.2-41.5).

## Appearance for the facades (obliques)

- **Walls:** buff / tan brick (`MAT_BrickBuff`) on every elevation, including the courts. There are light stone
  quoin-like trims at the corners and a light (limestone or cast-stone) cornice band below the attic storey. The
  parapet has a light coping.
- **Windows:** dense regular punched windows, single and paired double-hung. Each long wing has about 20-25 bays.
  The S wing facade facing the parking lot is the most visible, with its long run of windows; the N Bellefield annex
  front has about 6-7 bays per floor.
- **Base:** the ground floor/raised basement on the S and E sides is partly exposed by the falling grade. The parking
  lot (Music Building / Dept. of Music) runs along the S wing. A low retaining wall and ramp run along the S wall in
  the obliques.
- **Entrances:** not confirmed at oblique resolution. Probably on N Bellefield Ave (annex front) and/or Ruskin Ave
  (W court). The facade pass should check Street View.
- **Uncertainties:** the window counts and cornice level are read off obliques, not measured. Wall faces on the
  N/E sides show returns about 0.3-0.4 m outside the parapet-top extent, which may be a small cornice projection
  (left to the facade pass). The S and W walls are fitted on parapet-top extents only (they were self-shadowed in the
  scan), so they may sit about 0.1 m further out.

## Lidar check (hero.mjs verify)

roof_residual_median_abs 0.04, p95 0.19, bias +0.03, cells_model_only_beyond_1m 0, iou_lidar_tolerant 0.863.
The verify was run with `--accept-iou`: all 329 lidar-only cells are tree crowns within 6 m of the walls (see
`renders/lidar_only.png`, `src/lidar_only.py`). They are the west court trees, the east court trees by the spine,
the corner trees and a street tree on N Bellefield. None reaches roof level and their points spread vertically.
Massing: 17 objects, 372 triangles.

## Facades (pass 2, src/facades.py)

Re-runnable: `blender -b blender/ruskin_hall.blend --python blender/reference/ruskin_hall/src/facades.py`. It re-runs
massing.py in-process (no save), rebuilds every other child collection of `RUSKIN_HALL`, adds box UVs, runs the lidar
check and saves. 27,312 tris (massing 372), 7 materials, all shared names: `MAT_BrickBuff`, `MAT_RoofMembraneDark` (from the
massing), `MAT_Limestone`, `MAT_GlassDark`, `MAT_WhitePanel`, `MAT_DarkBronze` and `MAT_MetalPanel`. Collider 11,808 / 16,000,
shadow 372 / 3,000. Helpers: `src/geo.py` (plan to lat/lon and DEM), `src/svray.py` (Street View bearing rays) and
`src/render_nomass.py` (renders with the massing hidden, to find holes in the skin).

Collections: `RUSKIN_HALL_FACADE_{S,E,N,W}` hold the skins, cornices, sills, mullions, porch, landings and steps, and all
of them collide. `_WINDOW_DETAIL` holds the sashes, balustrades, balconettes, lanterns, grilles, plaque and roof doors, and
has `cm_collide = 0`. `_ROOFS` holds the parapet coping.

Imagery (reference only, nothing saved or traced):
- Street View Nov 2024 from N Bellefield Ave, pano `VZWhgMY2nfPkEAVdOQpJJg` (40.4471363, -79.9521848). It shows the annex
  front head-on and up to the roof, the annex S return, and the S wing face along the drive.
- Street View Nov 2024, pano `iw_ZHlLgoLUOLc_lpz7IWQ`. It shows the annex S face over the trailer in the Music lot.
- Street View Aug 2021 from Ruskin Ave, pano `FgaDyBo2faD5Af8y8DxtMg` (40.4467943, -79.9532471). It shows the W court, the
  main entrance and the N wing W end, with the window rows counted up its corner.
- Google satellite (top down). It shows the roof units only. The imagery predates the 2024 solar.

### How it is built
- Same method as fairfax_apartments. Each exposed band of each massing face gets a skin 0.10 m proud with real reveals.
  The massing stays the shadow and collider source, so the roof fit does not change. The wall frame is general, because
  the annex walls and their joins are skewed.
- **Storeys**:
  - Main floor 14.30. Ground floor windows 14.95-17.45 (round-arched in the W court).
  - Base cornice 18.00-18.40, projecting 0.22. The light-well roof at 18.0 independently confirms the 2nd-floor level.
  - Floors 2-8 at 18.00 + 2.95 k, windows sill +0.85, head +2.55.
  - Main cornice 38.30-38.72, projecting 0.35. This is the small projection the massing saw on the N and E returns.
  - Attic storey windows 39.20-40.75, then the parapet and coping to 41.97.
  - Where the grade falls (S wing, annex, E court) there is a raised-basement row at 12.35-13.75.
  - This gives 9 window rows, as counted in Street View: ground, 7 brick floors and the attic.
- **W side (Ruskin Ave)**: the W ends of both wings, the W court and the spine.
  - Limestone base up to the base cornice. Round-arched ground-floor windows with keystones and basement grilles under them.
  - Balustrade panels on the base cornice under the 2nd-floor windows. Single windows on 3.2 m bays.
- **Annex front (N Bellefield, 17.9 m)**: 6 windows a row.
  - A two-storey limestone base: the basement row, then the 1st floor with black iron balconettes.
  - Balustrade panels under the 2nd floor, and brick above.
- **S wing along the drive and the other brick faces**: alternating paired and single double-hung windows on 3.0 m bays,
  as in Street View. Stone water table about 1 m above the grade.
- **Every face**: the main cornice runs round the whole outline, with balustrade panels on it under each attic window.
- **Sashes**: white painted double-hung (head and sill rails, meeting rail) on dark glass, with stone sills. Pairs have a
  brick mullion.
- **Roof**:
  - Limestone coping on the parapet.
  - Penthouses are skinned in buff brick, and the low units (`PH_SpineUnit`, `PH_NorthUnit*`, `PH_SouthVent*`) in grey
    metal. Their flat tops stay as massed.
  - Steel roof doors on the S/W face of the spine, notch, south-mid and annex penthouses.
  - **The 2024 solar array (240 panels) is not modelled.** The only top-down imagery predates it, and the lidar
    (Apr-May 2024) shows no panel level, so its layout is unknown. Add it if newer imagery turns up.
- **No SIGN**: no lettering shows on any face in the imagery. Pitt's blue post sign on the W court lawn is landscape.

### Entrances
| Entrance | Faces | Plan (u, v) / world (x, y) | Sill | Notes |
|---|---|---|---|---|
| Main entrance, glazed double doors + transom, narrow side lights | W court walk from Ruskin Ave (the building's address is on Ruskin Ave) | (-312.85, 596.38) / (-637.83, 216.13), on the spine W face centre | 14.30 | Limestone porch bay 6.4 m wide, 0.45 m proud, with a pilastered door surround. A balcony slab with a balustrade sits on top at the base cornice, and pedimented hoods are on the 2nd-floor windows each side. Landing 4.4 x 2.1 m at 14.30, then 4 risers of about 0.16 m down to the court walk (DEM 13.65), 4.0 m wide. All of these collide. There are wall lanterns each side. In Street View (Aug 2021) a temporary white event tent stands over the steps; it is not modelled. |
| Annex door, single glazed leaf with transom | N Bellefield Ave sidewalk | front t ≈ 421 (s -471.65), world (-581.93, 244.01) at the landing edge | 11.96 | Stone architrave and cornice hood, a wall lantern on the left and a small plaque on the right. Landing 2.4 x 1.5 m (collides), then a single riser of about 0.2 m to grade (DEM 11.77). In Street View the door is recessed; here it sits on the massing plane, so the surround gives the depth. |
| Service opening, 2 bays, dark (no doors seen) | Driveway along the S wing to the Music Building lot | centred u ≈ -273.1 on the S wall, world (-591.61, 225.24) | grade (≈11.3) | Two 2.5 m bays with a pier and a stone lintel at 14.1. In Street View there are yellow bollards in front. Placed about 10 m W of the annex corner from one oblique Street View angle, so it is approximate (±2 m). |
| Others | E court (toward the ISB), N face | — | — | Not seen. There is no Street View into the E court or along the N face, so no doors are modelled there. |

### Landscape hand-off
- **W court (Ruskin Ave)**:
  - The court walk runs from the Ruskin Ave sidewalk (about u -336, DEM 12.2) to the foot of the main steps
    (u ≈ -317.4, DEM 13.65), about 4 m wide. Partway along it there are 3 more steps. Two short lamp posts stand at the
    top of those steps.
  - Lawns each side, with the court trees (15-20 m), shrubs and the blue Pitt "Ruskin Hall" post sign on the S lawn.
- **N Bellefield Ave**:
  - A short walk from the sidewalk to the annex landing, at about world (-580.5, 245.5).
  - Planting beds (shrubs and seasonal flowers) along the annex front.
  - The driveway ramps down along the S wing to the Music Building lot, with a curb and a low retaining wall.
- **Music Building lot**: the white modular trailer with green trim, south of the S wing, is not part of this building.

### Uncertainties
- Window counts on the E court, N face and annex N/W walls are not photographed. They use the rhythm rules above.
- The W court base is stone on every W-facing and court face. The ground floor of the E court faces is assumed brick.
- Floor heights are scaled from the Street View rows between the DEM grade and the lidar roof. They are not measured.

### Lidar check after the pass
`hero.mjs verify --accept-iou` (same tree-crown reason):
- roof_residual_median_abs 0.04, p95 0.19, bias +0.03: unchanged.
- iou_lidar_tolerant 0.8797, up from 0.8634: the skin and cornice now fill part of the tree-masked edge.
- cells_lidar_only_beyond_1m 292 (was 329), all trees. cells_model_only_beyond_1m 0.
- model_max_z 46.39 vs DSM 46.43. Gate ok.
- iou_osm fell from 0.925 to 0.873, because the 0.10 m skin and the 0.45 m main cornice run outside the OSM outline,
  which is itself about 0.9 m off. This is not a lidar regression.
- Renders for comparison: `renders/sv_bellefield.png`, `sv_court.png`, `sv_drive.png`, `sv_entrance.png`,
  `sv_annex_door.png`, `wb_annex_door.png` and `aerial_sw.png`, with eyes at the Street View pano positions, 1.6 m
  above the DEM.
