# The Atrium (`the_atrium`, OSM way/855155659): massing notes for the facade pass

**Identity.** Atrium Condominium, 307 S Dithridge St, Pittsburgh PA 15213 (Google Maps place card: "307 S Dithridge,
Apartment building, located in: Atrium Condominium"). OSM: `building=apartments`, `name=The Atrium`,
`building:levels=8`, `roof:shape=flat`, address 307 South Dithridge Street. The street-front band over the W entrance
carries the word **ATRIUM** in raised capitals, with the house number **307** on the S pier (Street View, Nov 2024).
Not CMU: the manifest gets `cmu:false`. Architect and year: not found (brick, balconied mid-rise, probably 1970s-80s).
Displayed name: "The Atrium".

**Site.** One block east of Mellon Institute / Bellefield Hall: W face on **S Dithridge St**, N face on **Winthrop St**,
S face on **Filmore St** (surface parking across it), E face on a service drive and the parking lot behind the
CMU MSE building (way/34262288). Ground ~7.3 m (DEM 6.6-7.9, falling ~0.6 m to the east).

## Frame

Grid G is rotated +5.5 deg from world: `u = x cos + y sin`, `v = -x sin + y cos` (u east, v north). All numbers below
are G coordinates in m, z = NAVD88 - 272. `src/massing.py` has the helpers (`G(u, v)` to world).

## Massing objects (`THE_ATRIUM_MASSING`, 16 objects, 284 tris)

| Object | Extent (G) | z | Notes |
|---|---|---|---|
| `M_Main` | ring S 64.28, E -343.62, N 110.17, W -400.25, W recess face -396.60 for v 75.80..98.65 | 5.65 -> 33.65 | brick walls, white membrane roof |
| `M_Parapet` | same ring, 0.35 m wide | 33.55 -> 34.55 | brick parapet, flush with the wall (coping by facade pass) |
| `M_AtriumCurb` | base u -388.3..-352.3, v 72.4..101.3; top u -385.3..-355.3, v 75.3..98.5 | 33.55 -> 35.02 edge, crown 35.28 at u -370.3 | hipped curb round the atrium roof (light grey / white in imagery) |
| `M_AtriumRidge1..3` | u -381.1..-357.8, ridges v 81.10 / 87.00 / 93.05, half width 2.4 | eaves 35.48, ridge 36.25 | A-frame glazed ridges over the atrium (`MAT_AtriumGlass`) |
| `M_Penthouse` | u -372.22..-365.82, v 72.90..81.52 | -> 40.32 (coping to 40.6-40.9) | brick elevator penthouse; cuts through ridge 1 |
| `M_PenthouseS` | u -377.52..-372.22, v 70.56..75.73 | -> 37.23 | lower brick annex S of the penthouse |
| `M_StairSE` / `M_StairSE_N` | u -366.2..-361.4, v 69.8..71.0 / 71.0..72.9 | -> 39.00 / 38.05 | brick stair bulkhead SE of the penthouse |
| `M_CurbBoxN` | u -373.6..-367.9, v 99.0..101.8 | -> 37.33 | metal box on the N slope of the curb (unit / hatch) |
| `M_EastWing` | u -343.62..-340.46 for v 64.23..100.90, out to -336.60 for v 100.90..110.60 | 5.49 -> 10.60 | one-storey brick wing along the E face, light grey roof; not in OSM |
| `M_EntryLintel` | u -400.25..-399.35, v 75.80..98.65 | 9.60 -> 10.60 | brick band across the W recess carrying "ATRIUM" |
| `M_EntryPier0..2` | u -400.25..-399.35; v 75.80..76.60, 85.60..86.40, 97.85..98.65 | ground -> 9.65 | brick piers; the centre pier's position is from a Street View bearing (+-1 m) |

## Lidar check (`hero/verify.json`)

roof median |res| 0.08 m, p95 0.43 m, bias -0.06 m, **0 model-only cells**, iou_lidar_tolerant 0.870 (gate missed).
All 437 lidar-only cells are outside the building, inside the 6 m verify buffer of the OSM outline. The OSM outline
sits about 2 m north of the real N face and 2.6 m east of the E face, so the buffer reaches further out on those
sides. `src/iou_cells.py` puts them into these groups:

- **N (about 250 cells):** the Winthrop St street-tree canopy, v 111.5..117, z 9.7-16, in irregular clumps with gaps.
- **W (about 125 cells):** S Dithridge St street trees, u -406..-401.5, z 10.5-18.5. One crown stands in front of the entrance.
- **S (about 60 cells):** Filmore St trees (z 16-28, point spread 5-16 m), plus flat 3 m returns at u -371..-366 and
  -357..-355, v 60-63. Those are parked vans or trucks at the kerb (2020 Street View has a box truck and a pickup
  at the SE garage door).
- **Recess (27 cells):** the entry lintel cells (the real verify covers them) and the balconies on the recessed face.

With the cells outside the outline masked, the tolerant IoU is **0.991**. Export needs `--accept-iou` with that reason.
Worst roof cells are parapet-edge DSM smear (+0.9 m). There is also a thin line at z 38.0 along v 71.5-72.2 from u -379.5 to
-357.5 (a duct or screen on the S edge of the curb; not modelled, could be a facade-pass detail).

## Floors and heights

- 8 storeys: a tall ground floor (lobby, garage, entrance court) plus 7 residential floors.
- Balcony rail-top returns sit at z 13.8 / 16.6 / 19.5 / 22.3 / 25.1 / 28.0 / 30.9. That gives a **2.85 m floor
  pitch**, with floor levels about **12.75, 15.60, 18.45, 21.30, 24.15, 27.00, 29.85** and rails 1.05 m above the
  slab.
- Ground floor 7.3 -> 12.75 (5.4 m). Roof membrane 33.65, parapet 34.55.
- Street View from Filmore St shows 7 window rows over the ground floor on the E part of the S face, with the
  garage door below.

## Elevations (materials, openings)

Every face is orange-red brick (`MAT_BrickRed`, one tone, running bond). Windows are punched and close to
square, in dark bronze or brown frames. Some are paired, with thin brick piers between them. There are no
stone bands; the parapet is plain brick with a metal coping.

- **W (S Dithridge St, main entrance).**
  - Two wing ends, v 64.3..75.8 and 98.65..110.2, with a **4.4 m deep recess** between them (v 75.8..98.65).
    The recess is open to the sky above the ground-floor band; DSM shows grade at u -399..-397.
  - **Full-width projecting balcony stacks on both wing ends**, v 64..76.5 and 98.5..110.5, out to u ~-401.0
    (0.75 m). They have brick-faced fronts with a thin dark metal rail on top, one per floor from 12.75 up.
  - Balconies on the recessed face, v 88..97, project ~1 m (to u ~-397.5).
  - Ground floor: a brick band over the recess at the street line with "ATRIUM" in raised capitals, centred
    over the drive opening.
  - Under the band: the **garage drive-in on the S half** (dark opening, ~v 76.6..85.6) and a **pedestrian
    loggia on the N half** (v 86.4..97.85). The loggia has planters, the entrance doors and a wall lamp.
  - The N-end pier carries "307", and the centre pier carries the number again in smaller figures. Looking E
    from the kerb, left is N.
  - Model the band as a lintel on piers. The massing boxes are placeholders: open the drive and loggia for walking and keep the court floor at grade.
- **S (Filmore St).**
  - Two projecting balcony stacks, u -391.5..-377.5 and -361..-350, out to v 63.5-63.7 (0.65 m), with brick
    fronts and metal rails. Recessed balconies (dark voids) sit beside them.
  - Elsewhere, punched windows on a regular bay rhythm. The E third has single windows in columns.
  - **Garage door at the E end of the ground floor** (~u -350..-344, dark overhead door). Utility pole and
    streetlight at the kerb.
- **N (Winthrop St).** Two balcony stacks mirror the S face: u -391.5..-377.5 and -364..-349, out to v ~111.0
  (0.85 m). A small balcony run at the NW corner (u -399.5..-396). Punched windows between.
- **E (service drive).** Plain brick with punched windows and recessed balcony voids, no projecting balconies
  in the lidar. The one-storey `M_EastWing` covers its base: brick walls, light grey flat roof at 10.6, and
  the drive lies E of it.
- **Roof.**
  - White membrane with rust staining.
  - Central atrium roof: a raised hipped curb, light grey sloped sides, with three dark A-frame glazed ridges
    running E-W. Imagery could also be read as solar panels on A-frames. The ridges are symmetric (both
    slopes dark), so this reads as atrium skylight glazing, and the building's name supports that. Name the
    material `*Atrium*` / `*Glass*` so night lighting picks it up.
  - Brick elevator penthouse with a lower brick annex to the S and a stair bulkhead to the SE, small metal
    units, and roof hatches.

## Uncertainties

- The exact bay and window module per elevation: imagery shows the rhythm, but the facade pass should read
  it off Street View. Good panos: S Dithridge at the entrance (heading 95), Filmore St (heading 5), Filmore St
  SE corner (heading 330), and the Fifth Ave / Dithridge corner looking SE (heading 120).
- Positions of the entry piers (+-1 m) and the drive/loggia split.
- The E wing's use (garage ramp, storage or a covered walk). Imagery shows a closed brick base.
- Atrium ridges: glazing vs PV.

## Sources

- USGS 3DEP PA_17County_D24 lidar (2024), via `ref.json`.
- OSM way/855155659 tags.
- Google Maps place card "Atrium Condominium" (reference only).
- Google Street View (Nov 2024 S Dithridge entrance; Nov 2020 Filmore St).
- Google Maps 3D obliques from 8 headings (reference only, not saved).

## Scripts (`src/`)

`massing.py` (re-runnable, saves), `fit.py`, `zstat.py`, `grid.py`, `sec.py` (sections), `iou_cells.py`
(lidar-only cell groups + masked IoU), `_pts.npy` (points cache).

## Facades (facade pass, `src/facades.py`)

`src/facades.py` re-runs `massing.py` (no verify or save), moves the entrance piers, rebuilds every other child
collection of `THE_ATRIUM`, adds box UVs, runs the lidar check and saves. The approach is the same as
fairfax_apartments: every exposed massing face gets a brick skin 0.10 m proud of the massing, with recessed openings.
Glass sits 0.08 m back in the reveal. The massing stays the shadow source and the roof fit does not change.

**Collections.**
- `THE_ATRIUM_FACADE_S/E/N/W` hold the skins, balconies, sills and thresholds. They collide.
- `THE_ATRIUM_WINDOW_DETAIL` holds frames, slider stiles, rails, lamps, louvre blades and door frames, all with `cm_collide=0`.
- `THE_ATRIUM_ENTRANCE_DETAIL` holds the band coping and soffit, pier base courses, pier lamps and the four loggia planters (no collide).
- `THE_ATRIUM_SIGN_DETAIL` holds three signs:
  - `SIGN_1` reads "The ATRIUM".
  - `SIGN_2` and `SIGN_3` each read "307", one on each pier.
- `THE_ATRIUM_ROOFS` holds the metal copings.
- `THE_ATRIUM_ROOF_DETAIL` holds the glazing bars, ridge caps and eave rails on the atrium A-frames, the roof vents and a hatch.

**Materials (8).** `MAT_BrickRed`, `MAT_RoofMembrane`, `MAT_RoofMembraneDark`, `MAT_MetalPanel` and `MAT_AtriumGlass`
come from the massing. The facade pass adds `MAT_GlassDark` (windows and doors), `MAT_DarkBronze` (frames, rails,
steel doors, the garage door, the drive voids and the pots) and `MAT_Concrete` (balcony slabs and soffits, thresholds,
pier bases and the 307 plaques).

**Storeys: corrected to 9 (massing said 8).** The S Dithridge pano at heading 95 and pitch 35 shows, on each wing end,
7 balcony rows over one row of windows without balconies, all above the garage-level ground floor. The layout is:
- ground floor about 7.3 to 9.9 m, with about 2.2 m clear under the entrance band (9.6 to 10.6);
- floor 2 at 9.90, whose sill line is the top of the band;
- floors 3 to 9 at 12.75 + 2.85 k, which the lidar balcony rail tops (13.8 to 30.9) fix.

Window rows run from floor + 0.75 to floor + 2.15. A brick soldier band at 10.42 to 10.60 runs round the main faces.
OSM `building:levels=8` probably leaves out the garage level or floor 2. This is listed under "Uncertainties".

**Openings.**
- Windows are punched, 1.10 x 1.40 m horizontal sliders in dark bronze frames with brick rowlock sills.
- They follow an auto rhythm of about 3 m on S, N and E, and on the recessed W face.
- Each recess side wall has one column of windows.
- Floor 2 of each wing end has two 0.95 m windows.

**Balconies (floors 3-9).** Each one is a concrete slab with a light soffit, a brick front and cheeks to floor + 0.82,
and a dark metal rail at floor + 1.05 on posts, with a slider door behind it.
- W wing ends: one continuous balcony across each 11.5 m end, 0.75 m deep. Behind it are a 2.4 m slider and two windows.
- Recessed W face: v 88..97, 2 units, 1.0 m deep.
- S face: u -391.5..-377.5 (4 units) and -361..-350 (3 units), 0.70 m deep.
- N face: u -391.5..-377.5 and -364..-349 (4 units each), plus u -399.5..-396 (1 unit), 0.85 m deep.
- Recessed balcony voids are not modelled.

## Entrances

All on public sidewalks; grade is nearly flat (7.0-7.9), so there are no steps or ramps.

1. **Main lobby (S Dithridge St, W):**
   - **Street line.** The court is entered under the brick band at u -400.25. There are two drives and a pedestrian loggia.
   - **Piers.** Massing correction from the straight-on pano at heading 84.5: the piers stand at v 82.25..83.10 and
     90.45..91.30, each with a "307" plaque about 1.3 m up and a lamp on its court face. There are no end piers: the
     band springs from the wing walls.
   - **Lobby doors.** The doors are in the recessed face (u -396.6, about 3.7 m behind the street line). They are
     glazed bronze double doors 1.90 m wide by 2.40 m high with a transom, centred at v 86.7. They have 0.7 m
     glazed sidelights and a sconce each side. Sill about 7.47 on court grade (sidewalk 7.40).
   - **Loggia.** Four round dark planters stand in front of the doors, and a meter or intercom panel at v 83.4.
2. **Drive B (S)** runs from v 75.8 to the S pier, and **drive A (N)** from the N pier to v 98.65. Both have red paver
   floors and run into the building under floor 2. They are modelled as dark voids in the recessed face (v 76.4..81.7
   and 91.9..98.05, up to 9.55). The court is walkable up to them.
3. **S wing service door (S Dithridge):** a steel door at v 67.2, sill about 7.17, with a lamp.
4. **Filmore St (S):**
   - steel door at u -353.4, sill about 7.12, with a lamp;
   - dark overhead garage door at u -350.6..-344.6, about 2.6 m high, sill about 7.25, with a steel lintel;
   - two louvre grilles at u -385 and -371.
5. **Winthrop St (N):** steel doors at u -369.0 (sill about 7.68) and u -397.6 (sill about 7.90), each with a lamp, and a
   louvre at u -375.5.
6. **E wing:** a steel door on its S end (u -342.0, sill about 7.28) and two steel doors with louvres on the service-drive
   face.
7. **Roof:** steel doors on the S faces of the penthouse annex and the SE stair bulkhead.

## Landscape hand-off

- Entrance court between the band and the recessed face: u -399.35..-396.6, v 75.8..98.65, grade 7.36-7.6. Red brick
  pavers in both drives, concrete in the loggia. The curb cuts for drives A and B are on S Dithridge.
- Street trees with tree pits and bollards on S Dithridge. One crown stands in front of the S pier.
- Street trees on Winthrop and Filmore St.
- The utility pole and streetlight at the Filmore kerb.
- The low concrete wall and parking lot E of the E wing, and the service drive.

## Facade uncertainties

- The window module is an auto rhythm of about 3 m. The real columns are not individually surveyed, and some
  windows are wider or paired.
- The wing-end W faces may have more windows behind the balconies than the two plus the slider modelled.
- The storey count (9 vs OSM 8), as above.
- The band's "The ATRIUM" wording and its position: v 80.3..83.0, over drive B next to the S pier.
- The z 38.0 lidar line along v 71.5-72.2 (u -379.5..-357.5) is still not modelled. It is unclear what it is: a duct,
  a screen or a cable.
- The E wing's use is unknown (closed brick wall).

## Facade-pass check

- Lidar (`hero.mjs verify`):
  - tolerant IoU 0.892, up from 0.870: the balconies fill cells at the edges. It still misses the gate because of
    trees and vans, so export still needs `--accept-iou`.
  - roof median |res| 0.08 m, p95 0.43 m
  - 0 model-only cells
  - iou_lidar 0.828
- `hero.mjs stats` ok:
  - 29,482 visual triangles
  - 8 materials
  - shadow 272 / 3000
  - collider 13,071 / 16,000
- Renders (`renders/f1_*.png`, EEVEE, eye 1.6 m above grade) compared with the S Dithridge, Filmore 4504/4556 and
  Winthrop 4541 panos.
