# Warner Hall: massing hand-off notes (PASS 1)

These notes cover the massing collection `WARNER_HALL > WARNER_HALL_MASSING` in `blender/warner_hall.blend`, which has 25 objects and 300 triangles. Rebuild it with `src/massing.py` and check it with `src/verify.py`.

The frame is the shared one: X = east, Y = north, Z = NAVD88 − 272 m, 1 unit = 1 m. The building is modelled in place. Volumes that reach the ground start 1 m below the lowest DEM cell, at z 15.46.

## 1. Plan grid and orientation

The building has one orthogonal grid, G. The u axis runs along math angle −15° (compass 105°). The v axis runs along math 75° (compass 15°).
- From grid to world: `x = u·cos(−15°) − v·sin(−15°)`, `y = u·sin(−15°) + v·cos(−15°)`. This is `W(u, v)` in `massing.py`.
- The building is a plain rectangular slab, 18.85 m (u) × 33.95 m (v), with its long axis running NNE–SSW.
- The narrow **north end faces Forbes Ave** (outward normal at compass 15°).
- The long **east face** (compass 105°) looks onto the lawn and Walking to the Sky, and carries the main entrance and canopy.
- The **west face** (285°) looks toward Cyert Hall and carries a second entrance.
- The **south end** (195°) faces the campus / Purnell side.

| Corner | u, v | world x, y |
|---|---|---|
| SW | 187.35, −59.60 | (165.5, −106.1) |
| SE | 206.20, −59.60 | (183.7, −110.9) |
| NE | 206.20, −25.65 | (192.5, −78.1) |
| NW | 187.35, −25.65 | (174.3, −73.3) |

The OSM outline (way/27574704) sits about 1 m inside the lidar roof on the W and S sides and about 1–2 m short at the S end. The model follows the lidar. Grade is flat all round: DEM 16.3–16.8, median 16.64.

## 2. Levels

| z (local) | Source | What it is |
|---|---|---|
| 16.6 | DEM | grade on all sides (walkway on the N, lawns on the E and S, plaza on the W) |
| 20.35 | lidar, 126 points | top of the east entrance canopy (3.75 m above grade) |
| 21.60 | estimated from photos | underside of the L2 spandrel band, i.e. the top of the recessed ground floor. The ground floor is about 5 m tall. |
| 40.45 | lidar, wall-hit points | top of the four white piers, about 0.85 m below the coping |
| **40.75** | lidar, 5.5k points, IQR 40.74–40.78 | main roof membrane |
| **41.30** | lidar, edge-point p50 | parapet / coping top. The coping is a light concrete band. |
| 44.80 | lidar | top of the rim of the screened mech enclosure |
| **44.95** | lidar | penthouse roof |
| 46.3 – 47.1 | lidar | cooling units / louver housing above the penthouse line |
| 50.1 / 52.9 / 55.75 | lidar | platforms of the antenna mast, with the top at 55.75 |

Storeys: OSM gives `building:levels=6`. Street View shows a tall ground floor plus **5 curtain-wall storeys**. With L2 at about 21.6 and the roof at 40.75, the upper floors are about **3.83 m floor to floor**. These floor lines are inferred, not surveyed. Read the exact lines off the spandrel bands in the facade pass.

## 3. Published facts / sources

- Warner Hall is CMU's main administration building at 5000 Forbes Ave: Admission, Enrollment Services, the President's Office. The campus nickname is "the flashcube". It is named for John C. Warner, president 1950–65.
- It is a 1960s building. This search could not confirm the exact year or the original architect. The CMU building list and the admissions map page give no date. The SAH Archipedia page returned 403.
- The interiors were renovated by Perfido Weiskopf Wagstaff + Goettel (Landau Building Co., CM). The 2010 Warner Hall Plaza project and the 2009 patio renovation are listed in the CMU construction history.
- Imagery used:
  - Google Maps 3D obliques from the S and W. A Chrome contention problem blocked the other headings: the screenshot timed out, so the full 8-heading set was not captured.
  - Street View: E face (Jun 2013), N walkway (Nov 2017), S end (Nov 2017), W face (Nov 2017).
- Lidar: USGS 3DEP 2024 QL1, through `ref.json`.

## 4. Materials

- **MAT_CurtainWall**: the upper five storeys on every face are a dark curtain wall.
  - Bronze/grey-tinted vision glass in a grid of thin dark mullions. Each storey has a vision band over a dark glass spandrel band.
  - Strong horizontal mullions at each floor line.
  - It reads almost black from a distance with a slight bronze cast.
- **MAT_WhitePanel**: light concrete, a warm off-white / pale grey, possibly exposed-aggregate precast. It covers:
  - the four big piers
  - the coping band at the roof edge
  - the deep L2 spandrel / soffit band over the ground floor
  - the entrance canopy
- Ground floor: storefront glass with dark frames, plus **expanded-metal / diamond-mesh screen panels** in a dark grey frame with about 2 m modules. The screens cover the mechanical and office walls at the N and S ends and parts of the E and W faces.
- **MAT_RoofMembrane**: brown/red-brown membrane (imagery). There are small light patches.
- **MAT_MetalPanel**: penthouse walls and mech screens are light grey metal.
- **MAT_MetalDark**: the antenna mast.

## 5. Elevation by elevation

Coordinates are world (x, y). Headings are compass bearings of the outward normal.

### 5.1 East face (105°), the main entrance side: `M_Upper`, `M_GroundFloor`, `M_Pier_ES`, `M_Pier_EN`, `M_CanopyEast`

- The wall line runs (183.7,−110.9) → (192.5,−78.1), u = 206.20.
- **Piers.** Two full-height light-concrete piers, 3.5 m wide, project 0.95 m from the curtain wall (u 206.15 → 207.15).
  - South pier: v −56.5 … −53.0, world (185.5,−108.2)–(186.4,−104.8).
  - North pier: v −32.0 … −28.5, world (191.8,−84.5)–(192.7,−81.1).
  - Each pier has a central vertical reveal, so it reads as two leaves.
  - In Street View the piers **flare out toward the base**, a battered taper. The massing uses straight prisms; the facade pass should add the taper.
  - The pier tops are at 40.45, just under the coping.
- Bays:
  - The curtain wall between the piers is about 21 m, roughly 7–8 mullion bays of about 2.7–3.0 m, each subdivided.
  - Outside the piers there is a 3.1 m glazed bay at the S end and a 2.9 m bay at the N end, which wrap onto the end faces.
- **Ground floor.**
  - Storefront set back about 1 m under a light-concrete band at 21.6–22.6.
  - The main entrance is centred at about v −42.7 under **`M_CanopyEast`**: a flat white box canopy from (187.3,−97.6) to (192.0,−92.5), 3.15 m deep and 6.1 m wide, z 19.95–20.35.
  - Its fascia carries the building name in letters.
  - There are double glass doors, with mesh screen panels north of the doors.

### 5.2 West face (285°), toward Cyert Hall: `M_Pier_WS`, `M_Pier_WN`

- The wall line runs (165.5,−106.1) → (174.3,−73.3), u = 187.35.
- It mirrors the east face: piers at the same v ranges, u 186.40 → 187.40.
- The ground floor has a glazed storefront with a central pair of glass doors and a second door to the right (N). There are mesh panels at both ends.
- The ground-floor depth is an estimate: about 1 m behind the curtain wall.

### 5.3 North end (15°), Forbes Ave: `M_Upper`, `M_GroundFloor`

- The wall line runs (174.3,−73.3) → (192.5,−78.1), v = −25.65. It is all curtain wall above L2, with no piers on this face.
- **The ground floor is recessed about 2 m.**
  - The upper floors overhang a concrete soffit with recessed lights.
  - The ground-floor wall is a run of 9 or so diamond-mesh screen panels on a low concrete curb.
  - A concrete walkway (about 1.5 m) runs along it, with a gravel strip between the walk and the screens.
  - Square light-concrete **columns at the corners** carry the overhang (seen at the NW corner).
- Forbes Ave lies beyond a planted berm and a low retaining wall. That is landscape, not part of this model.

### 5.4 South end (195°): `M_Upper`, `M_GroundFloor`

- The wall line runs (165.5,−106.1) → (183.7,−110.9), v = −59.60.
- Curtain wall above a **deep light-concrete band** of precast panels at L2 (about 1.2 m).
- **The ground floor is recessed about 2.5 m.**
  - The wall is diamond-mesh screens (about 10 panels).
  - It is framed by the battered pier bases, which show here as two big tapered columns at the corners of the recess.

### 5.5 Roof (`M_Upper` roof face, `M_Parapet_*`, penthouse group)

- **Membrane** at 40.75. **Parapet** ring 0.40 m thick, top 41.30: `M_Parapet_N/S/E/W`.
- **`M_Penthouse`** is a metal-panel box, roof 44.95.
  - Plan u 193.25–200.45, v −43.6 … −34.4; world (175.4,−92.1) … (184.7,−85.1).
  - It is set back about 6 m from the W edge and 5.75 m from the E edge.
  - The lidar shows a small notch at about u 194–196.5, v −42 … −43.5 (z 41.5–42.4): a light well or stair landing, not modelled.
- **`M_PH_NorthLouver`**: louver/duct housing on the penthouse's north edge, top 46.9.
- **Screened mech enclosure** south of the penthouse: `M_Encl_WallW/E/S`.
  - Open-top metal screen walls 0.3 m thick, top 44.8, plan u 192.6–200.8, v −50.6 … −43.6.
  - Equipment inside:
    - `M_Encl_UnitWest`: 43.7
    - `M_Encl_CoolingEast`: 47.0, cooling units along the E side
    - `M_Encl_UnitsSouth`: 46.3
    - `M_Encl_EquipCentre`: 41.8, low pads
  - The real enclosure shows louvered/slatted screens and an open frame in the obliques.
- **`M_AntennaMast`**: a lattice communications mast at the enclosure's NW corner.
  - Centre about (175.2,−93.2); lidar footprint about 1.8 × 1.7 m.
  - Platforms at 50.1, 52.9 and 55.7, with antenna arrays.
  - The massing uses a solid box. The facade pass should replace it with a 3- or 4-leg lattice and three ring platforms.
- Small rooftop items:
  - `M_RoofUnit_West` (42.25) and `M_RoofUnit_West2` (42.0), W of the penthouse
  - `M_RoofVent_NW` (42.35)
  - `M_RoofStack_South` (46.8), S of the enclosure

## 6. Lidar check (`src/verify.py`)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | **0.06 m** | ≤ 0.15 |
| roof_residual_p95_abs | **0.61 m** | ≤ 1.0 |
| cells_model_only_beyond_1m | **0** | 0 |
| iou_lidar_tolerant (raw) | 0.851 | ≥ 0.97 (**not met: trees**) |
| iou_lidar_tolerant_no_trees | **0.9985** | |
| model_max_z / dsm max | 55.75 / 55.21 | |

The building stands in a ring of trees: Forbes street trees and berm planting to the N, lawn trees to the E and S, and trees on the W plaza. `verify.py` drops tree cells from the lidar mask, defined as:
- raw-point z spread (10–90 %) greater than 1.0 m in the cell, or
- 3×3 DSM std greater than 0.6.

That removes 235 cells and leaves **one** lidar-only cell, at (178,−113). Its raw points scatter over z 20.7–25.8 around a 16.7 DEM, so it is a tree crown 3.5 m S of the south face.

Some interior roof cells read DSM about 41.4 against points at 40.75. That is DSM max-surface noise, and the raw points agree with the model.

## 7. Uncertainties / for the facade pass

- Ground-floor recess depths (N 2.0, S 2.5, E/W 1.0 m) and the L2 line (21.6) are estimated from Street View. The lidar cannot see under the overhang.
- The pier taper is not in the massing. Base width and depth need a closer Street View check.
- The mullion module was not measured. Count it from E-face Street View (2013, pano at 40.4441,−79.9430, heading 285).
- The corner columns at the N end are seen only at the NW corner. Check the NE corner and the S end.
- Original architect and year are unconfirmed.

## 8. Facades (PASS 2)

Script: `src/facades.py`. It first re-runs `src/massing.py` (pristine massing), then edits a few massing objects in place (names kept) and rebuilds `WARNER_HALL_FACADE_E/W/N/S` and `WARNER_HALL_ROOFS`. Re-run it alone; it is idempotent and saves the .blend.

Result: **10,532 triangles** (budget 60k), 130 objects. `hero.py stats` ok: glass naming, `SIGN_1`, shadow proxy 352 tris, collider 476 tris.

### Imagery used this pass
- Street View W face (Nov 2017, pano at local (162.3, −89.3), heading 105). This was the main source for levels, bays and the ground-floor layout.
- Street View E face (Jun 2013, (214.0, −89.5), heading 285/275, close-up of the NE pier and the north bay).
- Street View S end (Jul 2007, from the old parking lot, (165.0, −122.2), heading 15).
- The N end from Forbes (Nov 2024) is hidden by street trees. No new 3D obliques: the Maps 3D view did not load on the building.
- Web search found no architect, date or published drawings (only the PWWG interior renovation credit).

### Levels (changed from pass 1)
Photogrammetry on the W pano: the camera is 7.9 m from the wall; Google `fov` = vertical fov, so f = 347.5 px in a 695 px window.

| z | What |
|---|---|
| 16.60 | grade; ground-floor curb top 16.85 |
| 19.00 | ground-floor transom / door-head line |
| **20.35** | soffit = underside of the white L2 band. This is the same as the lidar top of the east canopy. `massing.py` `Z_L2` changed 21.60 → 20.35, so `M_Upper` now starts at 20.35. |
| 21.35 | top of the 1.0 m white precast L2 band = sill of the first curtain-wall storey |
| 21.35 + k·3.82 | five curtain-wall storeys (floor lines 21.35, 25.17, 28.99, 32.81, 36.63), each with **4 equal rows of lights** (0.955 m) |
| 40.45 | top of curtain wall = pier tops = underside of the white coping band (40.45–41.30) |

### Curtain wall
- `M_Upper` was bisected into the L2 band, 20 rows of lights and the coping band. Its faces carry the materials:
  - the bottom row of each storey is `MAT_SpandrelGlass_Bronze` (opaque)
  - the other three rows are `MAT_GlassBronze` (dark bronze vision glass)
  - the band, coping and soffit are `MAT_WhitePanel`
- Mullions and transoms are dark bronze (`MAT_DarkBronze`), proud of the glass. Main mullions are 0.10 × 0.16, and there is one sub-mullion (0.06 × 0.11) per bay, so each bay has 2 lights. Floor-line transoms are 0.12 × 0.16 and row transoms 0.05 × 0.09.
- Bays:
  - Long faces: 1 bay outside each pier (S 3.10 m, N 2.85 m) and **7 bays of 3.0 m** between the piers. Counted on the W pano, where there are also 7 white band panels between the piers.
  - End faces: 6 bays of 3.14 m (S pano 2007).
- Segment meshes are linked data (`FM_CW_<bay>x<n>`), shared E/W and N/S. There are square corner posts at the 4 corners.
- The band and the coping have panel joints at every bay line (`F*_BandJoints`).

### Piers
The four `M_Pier_*` are rebuilt as two leaves with a central vertical reveal, 0.30 wide × 0.25 deep, as seen in the E pano. The taper toward the base is still **not** modelled: the 2013 E close-up shows straight piers, and the apparent flare in other views is wide-angle perspective.

### Ground floor (`M_GroundFloor` faces = `MAT_GlassStorefront`)
- **Frames:** dark-bronze verticals on a 1.5 m module aligned with the upper lights (grid v = −53 + 1.5k) on E/W, and 10 equal modules on N/S. There is a transom at 19.0, a head rail under the soffit, a sill rail on the curb, and a concrete curb (`F*_GF_Curb`, 0.25 m) with gaps at the doors.
- **Diamond expanded-metal screens** (`F*_Screen_*`, `MAT_MeshScreen`) are real strand geometry (0.30 m pitch, two tiers split at the transom). There is one linked mesh per panel width, and they fill every module not listed below.
- **E face:** storefront glass v −45.5…−39.5, with the main **double door** v −43.45…−41.55 centred under `M_CanopyEast`.
- **W face (pano 2017, N → S):**

  | v | Element |
  |---|---|
  | to −38 | screens |
  | −38 … −45.5 | glass, with a double door at −42.5 |
  | −45.5 … −48.5 | screens |
  | −48.5 … −51.5 | glass, with **two single doors** v −51…−49 split by the −50 mullion |
  | −51.5 on | screens |

- **N and S ends:** all screens, 10 panels each.
- **Doors:** linked `FM_DoorLeaf` (0.92 × 2.35, glass with a bronze frame and a push bar). Sills are at the DEM grade in front of each door (custom property `sill_z`), and each door has a concrete landing.
- `FN_Column_NW/NE`: 0.6 m square white columns under the N overhang corners. Only the NW one is confirmed in imagery.
- Recessed soffit lights under the N and S overhangs.
- East canopy: 3 downlights. **`SIGN_1`** sits on its east fascia with `text` = "WARNER HALL". The wording is assumed from the NOTES description of the building name on the fascia; the letters were not legible in the panos.

### Roofs (`WARNER_HALL_ROOFS`)
- **Penthouse:**
  - standing-seam ribs at 0.6 m: one rib mesh, an Array per wall
  - a dark metal coping
  - a door on its S face into the enclosure (position assumed)
- **Enclosure:**
  - horizontal louver blades at 0.30 m (Array) on the outer faces of the 3 screen walls
  - dark posts at about 2.4 m
- **Fan housings** on `M_Encl_CoolingEast` and `M_Encl_UnitsSouth`.
- **Antenna mast:** a lattice of 4 legs (1.1 m square) with X-bracing every 1.6 m. It has three platforms (50.10, 52.90, 55.70) with toe edges and 4 panel antennas hung under each, and tops out at 55.75. It replaces the solid `M_AntennaMast`, which is now `hide_render` (still in MASSING).
- A small roof hatch near the NW corner (position assumed).

### Verification
`src/verify.py` after the facade pass:

| Metric | Value |
|---|---|
| roof_residual_median_abs | 0.06 m |
| roof_residual_p95_abs | 0.61 m |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant (raw) | 0.855 (pass 1: 0.851) |
| iou_lidar_tolerant_no_trees | 0.9986 |
| model_max_z | 55.75 |

There is no regression. The one lidar-only cell left is still the tree crown at (178, −113).

Street-level renders were compared with each pano (`render_view.py`, eye 1.6 m above terrain):
- **W (162.3, −89.27, 18.2) → heading 105:** the bays, band panels, door and screen sequence match the 2017 pano one to one.
- **E (214.02, −89.53) → heading 285:** the piers with reveal, the 2-light N bay and the canopy match.
- **S (164.95, −122.2) → heading 15:** 6 bays, the band, the recessed screen wall and the piers seen edge-on at both corners match.

An aerial view from the SE checks the roof.

### Still uncertain
- The L2 / soffit line (20.35) and floor-to-floor (3.82) come from one pano's photogrammetry and are probably within about 0.2 m.
- The bottom row as spandrel is an inference: from the street, all 4 rows read as similar dark glass.
- E-face ground-floor layout outside the entrance: the canopy area is hidden by a tree in the 2013 pano.
- The NE corner column, the penthouse door, the roof hatch and the sign wording are assumed.
- The pier base taper is not modelled.
