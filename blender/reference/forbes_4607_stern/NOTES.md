# Joseph Stern Building (Hillel Jewish University Center), 4607 Forbes Ave (`forbes_4607_stern`, OSM way/172661098): massing notes

Not CMU (`cmu:false`). OSM: `building=civic`, `building:levels=3`, `name=Joseph Stern Building`, website hilleljuc.org
(the building page that OSM links now returns 404). Hillel JUC, the Jewish student center for Pitt and CMU, uses it. The carved band on the
front reads **JEWISH UNIVERSITY CENTER** (Street View Nov 2024). I found no architect or year. From its look it is a 1990s / 2000s
infill building: buff brick, a glass entrance hall behind two round columns, and a sculptural east bay with white tube fins.

The row on the north side of Forbes, east of S Craig St (west to east): the Starbucks / Sushi Fuku block (`craig_428_starbucks`
and `craig_417` heroes), **Stern**, Pepper Space (`forbes_4609` hero, party wall), Chipotle (`forbes_4611_chipotle`), Zebina Way.
Behind (north): Union Grill (`craig_413`, one storey, roof ~8.9).

Sources: USGS 3DEP 2024 lidar (ref.json); Google Maps 3D obliques at headings 0/45/90/135/180/225/270/315 and a
top-down (Dec 2026 session); Street View Nov 2024, pano QOiImORoF0oroP8rvD_Gbw on the south side of Forbes (~world
(-238, -58)), heading 0, plus an upward view. Reference only: nothing saved or traced.

## Frame

- Grid G = the **forbes_4611_chipotle / forbes_4609 grid**, so the east party wall is one line in both heroes:
  O = (-223.20, -49.50), rotated TH = 2.5 deg. u = dx cos + dy sin (+u = east, toward Pepper Space); v = -dx sin + dy cos
  (+v = north, away from Forbes). **Stern lies at u -22.65..-8.04, v -0.75..26.90.** Heights are absolute Z.
- World corners: front SW (-245.82, -50.47), front SE of the east bay (-231.26, -49.25), NE (-232.41, -22.98),
  NW (-247.01, -23.61). Pylon nose (-236.15, -50.82) / (-235.46, -50.79).
- The OSM outline (u -24.99..-7.94 at the front, v 0.77..28.19) is about 1 m north and 2.3 m west of the real building at the front,
  as for its neighbours. The model follows the lidar.
- Ground (DEM): the Forbes walk, 1 m out from the front: Z 3.36 (u -23), 3.47 (-21), 3.35 (-17), 3.26 (-15), 3.18 (-13), 3.07 (-9).
  It falls east. The ground behind the rear wall is 5.3-5.65. **Z_BASE = 2.73.**

## The building (`src/massing.py`, collection FORBES_4607_STERN_MASSING, 29 objects, 408 tris)

| object | u | v | Z top | note |
|---|---|---|---|---|
| M_Front | -22.64..-8.04 (polygon) | 0.02 (W part) / 0.60 (E bay)..16.70 | roof plane 17.38 + 0.0025u - 0.0239v (17.0-17.35) | three-storey front block; the light court is cut from its SE part |
| M_Parapet_S | -22.63..-12.99 | 0.03..0.60 | 17.55 | low front parapet (metal-panel band + railing, see Facades) |
| M_Pylon | -13.00..-12.30 | -0.75..1.60 | 19.80 (front) -> 19.45 | tall brick pylon between the west part and the east bay, full height, projects 0.75 m |
| M_Pylon_Wall | (-12.92..-12.28, 1.2) -> (-13.97..-13.33, 6.4) | 1.2..6.4 | 19.45 -> 18.70 | the pylon's top wall runs back diagonally (NW) and falls |
| M_Fins_1 / _2 | -11.90..-10.90 / -10.40..-9.70 | 0.61..2.00 | 19.12 | fin tops of the east bay above the roof (placeholder boxes) |
| M_Pier_E | front pier -8.80..-8.05 at v 0.61..1.0, then diagonal: outer (-8.05, 1.0)->(-9.09, 7.0), inner (-8.80, 1.0)->(-9.90, 7.0) | 0.61..7.0 | 18.10 -> 17.50 | east brick pier and its diagonal top wall along the light court |
| M_Court | diagonal / -9.10..-8.04 | 1.0..12.15 | 7.50 | light court floor (open above 7.50) |
| M_Parapet_CourtN | -9.60..-8.05 | 12.16..12.55 | 18.00 | parapet on the court's north wall |
| M_Parapet_FE | -8.60..-8.05 | 12.54..16.69 | 17.60 | front block east parapet over Pepper Space |
| M_Rear | -22.44 / 417 line..-8.04 | 16.70..26.90 | roof plane 15.65 - 0.0194u - 0.0004v (16.08 W -> 15.81 E) | rear block, one storey lower |
| M_Parapet_RN | -22.64..-8.05 | 26.50..26.89 | 16.30 | rear parapet (returns 16.2-16.36) |
| M_Parapet_RE | -8.45..-8.05 | 16.71..26.50 | 16.35 | rear block east parapet |
| M_Fill_W | Starbucks/417 rear line -> our west face | 0.02..18.80 | 16.00 | slot filler, see West |
| M_RTU_F1 / F2 / F3 | -20.90..-17.40 / -12.90..-10.40 / -21.90..-17.65 | 6.30..8.10 / 8.20..9.95 / 10.45..12.95 | 19.30 / 18.64 / 18.51 | front-roof units (src/rtu.py p90) |
| M_RTU_R1 / R1b | -13.65..-11.65 / -14.40..-11.65 | 19.95..21.45 / 17.20..19.95 | 17.52 / 17.50 | rear-roof unit group |
| M_RTU_R2 / R3 / R4 | -16.65..-14.90 / -21.15..-18.65 / -13.00..-10.90 | 17.70..19.95 / 20.70..24.20 / 23.00..24.90 | 17.44 / 17.86 / 17.40 | |
| M_Duct_R, M_Stack_R | -13.70..-9.20, -13.20..-12.70 | 22.25..22.95, 22.20..22.75 | 16.95, 18.05 | duct box with a small stack |
| M_RTU_R5..R9 | see massing.py `RTUS` | | 16.72-17.95 | small units |

Measurements: `src/prof.py` writes `_pts.npy` (points in G) and prints a 0.5 m max-Z map. The edge histograms, roof fits and
0.25 m maps quoted in `massing.py` were made with numpy one-liners over `_pts.npy`. `src/rtu.py` clusters the rooftop
objects, and `src/lidar_only.py` classifies the IoU misses.

- **Front.** West part (u -22.64..-12.30): the upper-wall returns (Z 12-17.6) start at v 0.01-0.07. The carved band's top (Z 11.4-12.0)
  returns from v -0.12, so it projects ~0.12 m. The east bay (u -12.30..-8.04) has its first returns at v 0.46-0.74, so it is set back 0.6 m.
  The pylon returns reach v -0.75 (Z 15.3-19.8).
- **West.** The front block's roof returns start at u -22.6..-22.5 with no parapet. The roof runs to the edge at 17.1-17.3 with a slight
  coping. Between our wall and the Starbucks / craig_417 rear wall (from their NOTES: G (-23.06, -0.11) -> (-23.83, 17.71), jog to
  (-23.22, 18.78) and (-22.34, 18.82)) there is a **slot 0.4 m wide at the front and 1.1 m at v 17** with no returns at roof level. It holds
  only scattered wall-face returns at 9.8-16.6. It does not show from the street, because the Starbucks cornice laps over it. `M_Fill_W` closes it
  2 cm into their wall, topped at 16.0. North of v 18.8 the rear block meets craig_417's jog part directly (417 line
  (-22.34, 18.82) -> (-22.65, 26.57)).
- **East.** The party line is u -8.05 (forbes_4609's measured Stern wall). Our wall is at -8.04, 1 cm into Pepper. North of v 12.2 our
  returns reach -8.0. South of it lies the **light court**: no returns between the diagonal wall and the party line except 7.4-7.5
  (u -8.5..-8.25, v 3..6). The court's west face shows wall returns at u -9.1..-9.3 (Z 9.5-15), and its north face at v 12.2-12.5
  (Z 9-18). In Google 3D the east wall above Pepper Space is ivy-covered brick in the middle and paler buff brick near the front.
- **Step.** The front roof returns (16.9) end at v 16.65-16.75, and the rear roof (15.9-16.0) starts at 16.7. There is no parapet at the step:
  the front block's north wall drops ~1 m onto the rear roof.
- **Rear.** The rear parapet returns are at v 26.5-26.6 (16.2-16.36), and the wall-face returns reach v 26.86-26.99. Behind it is Union Grill's roof at 8.9.

## Elevations (for the facade pass)

**SOUTH (Forbes Ave), the only street front.** Sidewalk Z 3.1-3.45. Roof 17.0-17.35, parapet 17.55, railing top ~17.9.
Three tall storeys: the floor-to-floor is about 4.3 m (ground 3.3 -> ~7.6 -> ~11.7 -> roof ~16.3 under the parapet band).

- **West part, u -22.64..-12.30 (about 10.3 m):**
  - Buff brick piers: a wide pier at the Starbucks edge (u ~-22.6..-21.3) and one at the pylon.
  - **Ground and second storey:** a recessed two-storey glass wall (dark mullions, roughly 1.2 m modules) behind **two
    free-standing round white columns**. The columns are about 0.6 m in diameter, at u ≈ -18.4 and -15.3, and stand from the sidewalk to
    the band. Short white round stubs hang from the band between them. The lower-left corner has a brick base with a window
    (u -21.3..-18.5, sill ~4.5).
  - **Entrance:** a recessed aluminium-and-glass double door with transom at **u ≈ -15.0..-13.3**, at the foot of the pylon. A tall
    stainless **cylindrical lantern / sculpture** hangs in front of the glass at about u -14..-13.4, Z ~7-10. The doors are at sidewalk
    level (DEM 3.2-3.3); I saw no steps.
  - **Carved stone band** at Z ~10.9-11.65, projecting ~0.12 m, inscribed `JEWISH UNIVERSITY CENTER` in incised roman capitals.
    Make it a sign panel with that text, `roman` font, `carved` effect.
  - **Third storey:** three bays of tall windows between buff brick piers. Each bay holds two or three narrow lights with white
    round mullion tubes. Above them is a band of pale metal panels / louvres (Z ~16.3-17.5) and a thin steel railing on top.
- **Pylon (u -13.00..-12.30):** buff brick, projecting 0.75 m, rising to 19.8 with an angled top that falls back.
- **East bay, u -12.30..-8.04 (about 4.3 m), set back 0.6 m:** tall vertical glazing strips between **white round tube fins**. The
  fins rise above the roof to 19.1 (M_Fins_*). The bay is framed on the east by a buff brick pier (u -8.80..-8.05) whose top
  slopes back. At the ground the bay is white metal panel with a service door.

**EAST (over Pepper Space):** a party wall. The part that shows above Pepper's roofs (6.8 front, 10.3 main) is brick. It is buff near the
front and ivy-covered in the middle (v ~5..18) in Google 3D. The light court walls are plain brick / block. Above v 16.7 the wall is lower (rear block).

**NORTH (rear, over Union Grill's roof at 8.9):** a plain grey-beige block / stucco wall from 8.9 to 16.3 with no windows visible in
Google 3D, and a thin coping.

**WEST:** hidden by the Starbucks / Sushi Fuku block, which is 0.5-1.6 m taller. Only the coping shows.

**ROOFS:** dark membrane on both blocks. Grey rooftop units as listed above. The front roof also has a few small vents.

## Neighbours and coordination (read before integration)

- **forbes_4609 (Pepper Space)** has three `M_PartyWall_W_*` fillers that close the slot between Stern's *OSM* east edge and Pepper's
  wall, 3 cm under Pepper's roofs. Its NOTES say to delete them if Stern becomes a hero. With this hero the fillers sit
  inside Stern's volume and also **fill our light court up to ~10.3** (court floor 7.50). **The Pepper Space lane or the integrator
  should delete `M_PartyWall_W_Slope / _Main / _Rear`** when both heroes go in. This lane does not edit Pepper's files.
- **craig_428_starbucks / craig_417**: no change needed. M_Fill_W is 2 cm into their rear wall and 1.9 m under their parapets.
- The manifest should hide the procedural way/172661098 (the hero replaces it). No other procedural neighbour needs hiding.

## Lidar fit (`node scripts/hero.mjs verify forbes_4607_stern`)

Roof residual median 0.046 m, p95 1.199 m, bias -0.045 m, model-only cells beyond 1 m: 0, cells compared 134.

- **p95 misses the 1.0 m target because of DSM edge smear.** The DSM value at a cell is the max over the surrounding 1 m (checked: the
  median |DSM - max of points in [x-0.5, x+0.5)| is 0.07 m), so cells within 0.5 m of a taller surface read high. The worst 15 cells are
  all of this kind: the row of rear-roof cells just north of the 1 m step (v 16.9-17.1 reads the front roof at 16.95), the edges of the
  rear rooftop units and the stack (raw points there match the boxes), and one slot cell at u -22.67 that reads the Starbucks parapet (17.83).
- `iou_lidar_tolerant` is 0.509, because the 6 m window around a 14.6 m wide infill is mostly neighbours. `src/lidar_only.py`
  attributes all 476 lidar-only cells: 126 Union Grill, 119 Pepper Space (hero outline + OSM), 109 craig_417 (Sushi Fuku),
  82 craig_428_starbucks, 22 Forbes Ave (buses at the stop, poles, signal mast, trees), and 18 behind the rear wall. Without them the
  tolerant IoU is 1.0 and 0 cells are unexplained.

```
--accept-iou "lidar-only cells are all neighbours: Union Grill way/172662341 behind the rear wall, the forbes_4609 Pepper Space hero across the east party wall, the craig_417 (Sushi Fuku) and craig_428_starbucks heroes across the west slot, and Forbes Ave buses / poles / street trees (src/lidar_only.py: 0 unexplained, tolerant IoU 1.0 without them); model-only cells 0"
```

## Uncertainties

- **The light court** (v 1.0..12.15) is inferred from missing returns and from the wall-face returns on its sides. The floor at 7.50 is
  measured only at v 3..6, and the back part could be deeper. Whether it is truly open, or roofed with dark glass that gives no
  returns, is unconfirmed (Google 3D smears it).
- **The diagonal top walls** (pylon wall, east pier wall) follow the 0.25 m lidar maps. In Street View they read as angled brick tops
  that fall back from the street. Their exact thickness is ±0.2 m.
- **The slot filler top** (16.0) is a judgement: the slot is deep and narrow, and its floor is not seen.
- Column, door and bay positions on the front come from one Street View frame scaled to the lidar front (±0.4 m).

## Facades (`src/facades.py`)

Re-runnable. It re-runs `massing.py` (no verify / save), reshapes the Forbes side of the massing (see below), rebuilds every
non-massing child collection (`FACADE_S`, `TRIM_DETAIL`, `SIGN_DETAIL`, `ROOFS`, `ROOF_DETAIL`), adds box UVs, runs the
lidar check and saves. Sources: Street View Nov 2024, pano QOiImORoF0or... on the south side of Forbes. I looked at heading 0 fov 90
pitch 12 (whole front), heading 0 fov 60 pitch 35 (upper storey, band, curved glass, fins) and heading 5 fov 30 (entrance).
Positions come from the lidar wall returns in `_pts.npy` (oblique returns on columns, piers, glass and the door plate); the photos
give counts, materials and heights (+-0.15 m). Nothing saved or traced.

**Massing changes made in facades.py (massing.py untouched):**
- `M_Front` is split at the band soffit (Z 10.88). Above it, the west front is pulled back from v 0.02 to 0.35 so the brick skin
  goes on at v 0.02 (the measured upper wall) with the windows recessed to v 0.30, and the east bay front from 0.60 to 1.00 (glass at
  v 0.92, returns 0.72-1.0). Below it, `M_Front_Low` follows the **curved glass wall**: the ground and second storeys are one
  two-storey curtain wall that curves back from the west pier to the entrance, v = 0.60 + 0.045 (u + 21.45)^2 (returns: u -21.3 at
  v 0.6, -20.0 at 0.7, -18.1 at 1.1, -17.2 at 1.4, -15.7 at 1.9; the photo shows the transoms bowing). The entrance plane is v 2.40
  (door-head plate returns at v 2.2-2.8, Z 5.9-6.1).
- **`M_Pylon` leans forward**: its face runs from v +0.22 at the base to -0.75 at the top (min-v of the wall returns: Z 7-9 -0.05,
  Z 10-12 -0.3..-0.5, Z 15-19 -0.64..-0.75; the west pier measured the same way is plumb at v 0.04-0.12).
- `M_Parapet_S`'s front moves back to v 0.36, behind the louvre band.
- `M_Fins_1 / _2` become white wedges on the two big tube fins: 0.36 m wide at the tube, 0.66 m at v 2.0, flat top 19.10 (the
  lidar top is flat at 19.05-19.15 over v 0.5..2.0; the "sail" look in the photo is perspective).

**SOUTH (Forbes), west part u -22.64..-13.00:**
- Wide buff-brick west pier u -22.64..-21.45, full height (skin at v 0.02, return into the recess).
- **Curved curtain wall** (dark glass, silver mullions): brick base wall to Z 4.55 with a stone sill, glass to the soffit (10.88),
  transoms at 5.70 / 7.00 / 8.30 / 9.60, 8 lights from the pier to the entrance.
- **Two white round columns**, d 0.70, at u -18.97 and -15.65, v 0.35 (return clusters u -19.35..-18.60 and -15.64..-15.38, fronts at
  v 0.0), from the pedestal tops (5.70) to the soffit. They stand on **brick pedestals** u -19.50..-18.45 and -16.25..-15.15 with stone caps;
  the right one carries `4607` (SIGN_3) and the `A` placard (SIGN_4).
- Two short white tubes hang from the soffit at the bay centres (u -20.40, -17.30), Z 9.95-10.88.
- **Stone band** Z 10.88-11.65, face at v -0.10 (returns from v -0.12), from the pier to the pylon, with the soffit back to the glass.
  SIGN_1 = `JEWISH UNIVERSITY CENTER`.
- **Upper storey:** brick piers over the columns (dense returns at v 0.0-0.1 at u -19.5..-18.5 and -15.75..-15.25), so three bays
  u -21.45..-19.45, -18.45..-16.00, -15.00..-13.00. Each bay: glass recessed to v 0.30 from 11.65 to 16.25, two windows of 2 x 3 lights in
  silver frames either side of a white round tube (d 0.30), then a pale metal louvre band 16.25-17.50 (two grooves). The piers rise to
  17.70 with a stone cap. A steel railing (posts ~1.2 m, rails 17.70 / 17.95) runs along the top at v 0.20.
- Stainless cylindrical lantern (d 0.76, Z 7.45-9.80) at u -14.20, v 0.75, hung on two rods from the soffit, a lamp under it
  (returns u -14.4..-14.0, Z 7.6-7.9).
- Paving in the recess under the band, on REF_terrain + 0.02 (it rises ~7 % toward the glass, as REF_terrain does).

**Pylon u -13.00..-12.30:** buff brick (massing), leaning as above; a small lamp on its west face by the door.

**East bay u -12.30..-8.80:** white metal panels from the sidewalk to 5.70, six tall glazing strips (v 0.92) to 16.90 split by
two big white tube fins (d 0.35 at u -11.25 and -9.95, centre v 0.75, front 0.575, running up to 19.10 into the fin wedges) and three
slim white tubes (u -11.96, -10.59, -9.27); white floor-line transoms at 7.65 / 11.75; a white cap from 16.90 to the roof edge. The west
panel has the `B` (SIGN_5); the east panel is a service door with a `NO ACCESS` plaque (SIGN_6). East pier u -8.80..-8.05: brick
(massing).

**EAST / NORTH / WEST:** massing only (buff brick party wall and light court, grey rear wall over Union Grill, hidden west face).
Ivy on the party wall is not modelled.

**ROOFS:** grey metal copings on the front parapet, the court north parapet, the front-block east parapet and both rear parapets;
base flashing along the 1 m step; louvre panels and dark fan grilles on the units, raised seams on the duct. The stack keeps its
measured top (no rain cap, to keep the p95).

**Materials (8):** MAT_BuffBrick, MAT_CastStone, MAT_WhitePanel, MAT_GlassDark, MAT_MullionSilver, MAT_MetalGrey,
MAT_RoofMembraneDark, MAT_StuccoGrey (all shared names and colours).

### Entrances

| entrance | faces | where (G) | sill | notes |
|---|---|---|---|---|
| Main door | Forbes Ave sidewalk (south), through the recess under the band | u -15.08..-13.27 (pair), sidelight to -13.00, plane v 2.40 | Z 3.452 (REF_terrain + 0.02 at the door; the sidewalk at v -1 is 3.23, and the recess paving rises to it on REF_terrain) | aluminium double glass door with pull handles, stone plate `MILDRED AND JOSEPH STERN BUILDING` (SIGN_2) over it, dark glass to the soffit. No steps. |
| Service door | Forbes Ave sidewalk, east bay | u -9.72..-8.92, v 0.92 | REF_terrain at the bay (min of 3 samples) | flush white door in the white panel, `NO ACCESS` plaque; seen in the close-up (hinge marks and the plaque), low confidence that it is a door. |

There is no rear door: Union Grill's roof (8.9) sits against the rear wall.

### Landscape hand-off

- Two inverted-U bike racks on the Forbes sidewalk in front of the curved glass, about u -20.5 and -17.5, v -1.2.
- The no-parking sign post at about u -18.6..-19.0, v -1.0..-1.9 (lidar returns at Z 5-7).
- A temporary steel crowd barrier in the recess between the columns (u -18.4..-16.6, v ~0.8); not modelled.
- The utility pole / streetlight on the Forbes curb in front of Pepper Space (see forbes_4609).

### Signs (for data/signs.json at integration; this lane does not edit shared files)

```
"forbes_4607_stern": {
  "SIGN_1": { "style": { "font": "roman", "colour": "#8f897b", "background": "none", "align": "center", "effect": "carved", "tracking": 0.12 }, "source": "Street View Nov 2024: incised capitals in the stone band, unpainted" },
  "SIGN_2": { "style": { "font": "roman", "colour": "#e6e2d8", "background": "#77736b", "align": "center", "effect": "carved", "tracking": 0.06 }, "source": "Street View Nov 2024: light incised capitals on the grey stone plate over the doors" },
  "SIGN_3": { "style": { "font": "roman", "colour": "#7d7668", "background": "none", "align": "center", "effect": "carved" }, "source": "Street View Nov 2024: 4607 on the right pedestal's cap" },
  "SIGN_4": { "style": { "font": "sans-bold", "colour": "#222222", "background": "#f4f4f4", "align": "center" }, "source": "Street View Nov 2024: white A placard on the pedestal" },
  "SIGN_5": { "style": { "font": "sans", "colour": "#555555", "background": "none", "align": "center" }, "source": "Street View Nov 2024: grey B on the east-bay panel" },
  "SIGN_6": { "style": { "font": "sans-bold", "colour": "#333333", "background": "#f0f0f0", "align": "center" }, "source": "Street View Nov 2024: NO ACCESS plaque on the service door" }
}
```

### Lidar check after the facades

`node scripts/hero.mjs verify forbes_4607_stern --accept-iou "<the waiver above>"`: ok, gate_missed [].
- roof median |r| 0.048 m (0.046 at massing), p95 1.199 m (unchanged; the smear cells listed above), bias -0.045 m;
- iou_lidar_tolerant 0.5093, iou_lidar 0.4163, iou_osm 0.7987 (unchanged), cells_model_only_beyond_1m 0, cells compared 134;
- model_max_z 19.80 (the pylon), DSM max in footprint 21.3.

`hero.mjs stats`: 3,072 triangles, 54 objects, 8 materials, SHADOW 536 / 3000 (massing), COLLIDER 2,609 / 16000, six signs pass; ok.

Check renders (EEVEE, eye 1.6 m over REF_terrain at the Street View spot, world (-236.26, -69.09)): `renders/fac_front.png`
(heading 0, fov 90), `fac_up.png` (upper storey), `fac_door.png` (entrance, fov 30) and `fac_se.png` (from the SE; without the
neighbours the party wall shows).

### Uncertainties

- The curve of the glass wall is fitted to sparse returns (+-0.15 m). The real wall may be a true arc or facetted.
- Upper-storey bay widths come from where the pier returns are dense (+-0.2 m). The photo reads the bays slightly wider than the piers.
- The lean of the pylon is from the lidar only. In the head-on photo it cannot be seen.
- Heights of the pedestal tops, door head, base wall and louvre band are photo-scaled (+-0.15 m).
- The service door in the east bay is inferred from the plaque and marks on the panel.
- **Integration:** forbes_4609's `M_PartyWall_W_Slope / _Main / _Rear` still need deleting (see "Neighbours" above).
