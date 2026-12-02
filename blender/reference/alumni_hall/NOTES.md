# Alumni Hall (Central Catholic High School gymnasium): massing notes

OSM `way/544174664` (`building=school`, `name=Alumni Hall`). This is **not a CMU building**. It is the home gym of
**Central Catholic High School** (4720 Fifth Ave), on the east side of S Neville St between the school's main building
(north, on Fifth Ave), the Zupancic Family STEM Center (NW, across the parking lot) and the Central Catholic football
field (east). The OSM neighbours "The Brother's House" (way/544174672) and "Zupanic Family STEM Center" (way/879491687)
belong to the same campus. All numbers below come from the 2024 lidar (USGS 3DEP PA_17County_D24, Apr-May 2024),
checked against Google 3D obliques (headings 0/45/90/135/180/225/315 plus top-down; 270 did not load) and Street View
(S Neville St, Mar 2025). Google imagery was used as reference only.

## Building

- **Alumni Hall** opened in **1978** (school history page). It holds the basketball court ("Chuck Crummie Court"),
  volleyball, wrestling and intramurals. The school's fast facts list three main buildings: the main building, the
  Zupancic STEM Center and Alumni Hall. No architect or floor count was found.
- **Status risk:** in May 2025 the school took a plan for a 102,000 sf, 3-storey student center (HDG Architects) on
  the Neville St side, "between Neville and the football field", to the Pittsburgh Planning Commission, with "the
  current gym" to be demolished for it. The 2024 lidar and the Mar 2025 Street View still show the gym. We model the
  building as it stood in 2024-25. Flag this in the manifest notes.
- Form: a plain **red-brown brick box** (the gym), 26.95 × 41.23 m, flat **black EPDM roof** (light seam lines in a
  ~3 m grid, see imagery) with a light metal coping. A one-storey **brick annex** with a stepped plan on the north end
  (lobby / lockers, facing the school parking lot and the main building).

Sources for the manifest:
- https://www.centralcatholichs.com/page.cfm?p=507 (Mission & History: Alumni Hall opened 1978)
- https://www.centralcatholichs.com/pages/fast-facts
- https://www.centralcatholichs.com/pages/facilities (403 to automated fetch; athletics facilities page)
- https://www.yahoo.com/news/central-catholic-plans-102-000-134452307.html (2025 student-center plan, gym demolition)

## Frames

- W = world: X east, Y north, Z = NAVD88 − 272.
- **G = building grid, rotated +18.45° (CCW) from world.** `x = u·cos − v·sin`, `y = u·sin + v·cos`.
  u runs across the gym (ENE), +v along it (NNW). At 18.45° every lidar wall line is flat to < 0.1 m over its length
  (src/fit_edges.py). The OSM outline is drawn at 17.8°, and its south edge is 1.4 m short of the real south wall.
- Elevation names use G: **west = S Neville St** (−u), **east = parking lot / football field** (+u),
  **north = annex, school parking lot** (+v), **south = yard above the Schenley tunnel portal** (−v).

## Ground (DEM, Z frame)

- North and east sides: −3.1 to −3.2 (parking lot, flat). This is the main grade.
- West side (Neville St bank): −3.2 north of v 100, falling to −4.7 / −4.9 at the SW corner (Neville descends south).
  The building sits at the top of a grassed bank with a dry-stone retaining wall at the sidewalk and a row of
  **conifers** (Street View); they are the lidar-only cells at world (−92, 87), (−90, 81), (−89, 78).
- South side: −3.3 at the SE corner, −4.9 at the SW corner.
- Volume bases are DEM min − 1 m (−5.72 for the gym, −4.23 for the annex), so they never float.

## Volumes (collection `ALUMNI_HALL_MASSING`, 244 tris, 15 objects)

| Object | G extent (u; v) | Base → top (Z) | Notes |
|---|---|---|---|
| `M_Gym` | u −53.75..−26.80; v 86.05..127.28 | ground → **5.30** | roof deck. DSM median 5.30 (p25 5.23 / p75 5.37); slight drainage crowns to 5.45-5.48 around v 107-111 and 125 |
| `M_GymParapet_S/N/W/E` | 0.35 m ring on the gym edge | 5.30 → **5.55** | edge points p50 5.46-5.52, p95 5.53-5.61. Top face `MAT_MetalPanel` = coping |
| `M_Annex` | stepped polygon, see below | ground → **1.08** | DSM median 1.07, raw 0.9-1.1. Parapet returns 1.17-1.23 (facade pass: 0.15 m coping) |
| `M_RoofUnit_W` / `_E` | u −51.30..−44.40 / −35.90..−29.40; v 92.50..96.10 | 5.30 → 7.20 | two identical L-shaped AHU / intake hoods (white-grey), p90 7.21 |
| `M_RoofUnit_W_Leg` / `_E_Leg` | u −50.95..−49.10 / −31.50..−29.45; v 96.10..98.00 | 5.30 → 6.90 | the turned-down duct leg of each L (p90 6.92) |
| `M_RoofVent_S` / `_N` | octagon r 0.85 at (−40.25, 104.65) / (−40.25, 118.85) | 5.30 → 6.25 / 6.15 | mushroom exhaust fans (white domes in imagery) |
| `M_AnnexUnit` | u −40.35..−38.90; v 128.45..131.15 | 1.08 → 2.30 | small rooftop unit on the annex |
| `M_AnnexCurb_W` / `_E` | (−47.30..−46.30; 131.95..133.05) / (−34.35..−33.20; 132.25..133.05) | 1.08 → 1.65 | hatches / vent curbs |

Annex plan (G, CCW from the gym's NW contact): (−52.20, 127.28) → (−28.45, 127.28) → (−28.45, 133.35) →
(−31.00, 133.35) → (−31.00, 136.80) → (−35.30, 136.80) → (−35.30, 138.28) → (−45.25, 138.28) → (−45.25, 136.80) →
(−49.70, 136.80) → (−49.70, 133.35) → (−52.20, 133.35). The plan is symmetric about u ≈ −40.3 (the gym's centre line is
−40.28). Tier A is 23.75 m wide, B 18.7 m, C 9.95 m. The annex is inset 1.55 m (W) and 1.65 m (E) from the gym walls.

Key world coordinates: gym SW (−78.22, 64.62), SE (−52.66, 73.15), NE (−65.70, 112.26), NW (−91.27, 103.73);
annex north face (tier C) from (−86.69, 116.85) to (−77.25, 120.00). Centre of the west (Neville) face (−84.76, 84.21),
east face (−59.19, 92.73), south face (−65.46, 68.87).

How the walls were placed: wall-return points sit at v 86.06 on S (p25-p75 85.99-86.12, the same at every height),
u −26.82 on E (p25-p75 −26.92..−26.73) and v 127.26 on N (above the annex). The 1st/99th percentiles of the roof
points agree. The raw min/max extents run 0.2-0.3 m further out (edge mixing) and are not used.

## Verify (hero/verify.json)

iou_lidar_tolerant **0.9939**, roof_residual_median_abs **0.06**, p95 **0.17**, bias +0.01, cells_model_only_beyond_1m **0**,
cells_lidar_only_beyond_1m 9. All targets are met. The 9 lidar-only cells are not the building:
- 5 are the conifers on the Neville St bank, west of the gym.
- 4 are low structures along the south wall, discussed next.

The worst residual cells are DSM smear around the two exhaust fans and the annex curbs.

## Elevations (for the facade pass)

Heights: the gym is about **8.4 m** above the north/east grade (−3.1 → 5.30, coping 5.55) and about 10.2 m at the
SW corner (−4.9). The annex is about **4.2 m** (−3.1 → 1.08, coping ~1.2).

- **West, S Neville St (`ALUMNI_HALL_FACADE_W`)**: the main show face. Red-brown face brick with **5 tall recessed
  panels** between full-height brick piers (≈1.1 m piers, ≈6.9 m panels; 5 × 6.9 + 6 × 1.1 ≈ 41.1 m). Each panel is
  recessed about 0.2-0.3 m. Near its top it has a **band of clerestory glazing** (dark blue-tinted, ≈1 m tall, full
  panel width), with a slim dark mullion frame and vertical mullions about 1.5 m apart. Above it is a plain brick
  frieze (~1.2 m) up to the coping. The lower panel is blank brick with faint vertical lines of soldier courses at the
  panel edges. There are no doors on this face. Small wall-pack lights sit high on the piers. The ground is a grass /
  mulch bank with conifers.
- **East, parking lot / field (`_FACADE_E`)**: the same pier-and-recessed-panel rhythm (5 bays) and the same
  clerestory band. Cars park against it. Wall points show the piers at u −26.82, with occasional returns at −25.0 to
  −25.4 (downspouts or light fixtures at v ≈ 100, 108, 116-124; verify in imagery).
- **South (`_FACADE_S`)**: flat brick, no recessed panels. A row of **small narrow windows** (~0.6 × 1.2 m, about 6,
  irregular) sits at about 2/3 height. A few small square windows / louvres and a light horizontal band (metal louvre
  or vent) lie below it, and a service door sits low at the SW. The yard below is lower (−3.4 to −4.9).
  - Lidar shows **flat-topped objects ~2.5 m tall** against this wall: u −41..−37 / v 79..85.4 (z −0.95) and
    u −33..−29 / v 84..85 (z −0.75..−0.95). The imagery shows **storage containers / sheds and a stack of aluminium
    bleachers** in the yard, plus a red trailer. They are not modeled; leave them to landscaping.
  - **Field floodlights**: a cluster of floodlight heads is mounted at the roof edge near the SE corner (imagery). The
    lidar shows small objects above the coping at (−52.3, 87.5) z 6.5, (−39, 87.4) z 6.2 and (−27.9, 87.6) z 6.2.
    They can go into `_DETAIL` (cm_collide 0).
- **North / annex (`_FACADE_N`)**: a one-storey brick annex with a stepped plan, facing the school parking lot. The
  gym's north wall rises 4.2 m above the annex roof as blank brick, with the clerestory band probably continuing
  (unverified). The annex holds the entrance: lidar shows a **low flat canopy at z −1.37** (≈1.75 m above grade,
  possibly a canopy whose ground is higher, or a railing/landing) at u −36.5..−31.7, v 136.7..139.9, in the inside
  corner NE of tier C. A similar low element at z −1.5 runs at u −26..−23, v 132.5..134 (a ramp rail or stair east of
  tier A). **The entrance location and doors are unverified**: no Street View pano faced the annex (the Nov 2020 pano
  at the lot entrance shows the STEM Center). Check this first in the facade pass.
- **Roof (`_ROOFS`)**: black membrane with light seam lines (~3 m grid). Membrane over the annex, too. White L hoods,
  two mushroom fans and a metal coping are already in the massing.

## Materials

`MAT_BrickRed` (0.45, 0.20, 0.15; name shared with Morewood E-Tower), `MAT_RoofMembraneDark` (0.17, 0.17, 0.18; new,
black EPDM), and `MAT_MetalPanel` (shared; units, fans, coping). The facade pass needs glazing (`MAT_GlassDark` or a
blue-tinted `*Glass*` material for the clerestory) and a dark mullion material (`MAT_MullionDark`).

## Uncertainties

- The demolition plan above: the building may already be gone or going.
- Bay count on E (5 assumed, mirroring W), the clerestory on the N and S faces, and the annex entrance details.
- No published floor plan exists. The gym is one tall volume; a lower level is unlikely, because the floor sits near
  the north/east grade.
- Roof drainage crowns (±0.1 m) are not modeled; the roof is flat at 5.30.

## Scripts

- `src/massing.py`: re-runnable; rebuilds `ALUMNI_HALL_MASSING`, runs verify, saves.
- `src/lidar_probe.py`: rasters / sections / edge scans (env `TH=18.45` for G).
- `src/fit_edges.py`: point extents per slice (arg = TH).
- `src/ground_probe.py`: DEM along each side + wall-return percentiles.
- Rasters: `raster_all.png`, `dsm.png`, `raster_rot.png` (TH 17.8), `raster_annex.png` (TH 17.8, z −2..3).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/alumni_hall.blend --python blender/reference/alumni_hall/src/facades.py` re-execs
`massing.py` (no verify / save), rebuilds every non-massing child of `ALUMNI_HALL`, adds box UVs (1 unit = 1 m), runs the
lidar check and saves. 1,594 tris, 42 objects, 6 materials.

**Massing changes made for the skin** (in `massing.py`, so a stand-alone massing run stays consistent):
- `M_Gym` core is inset `CORE_WE` = 0.40 m on W/E and `CORE_S` = 0.25 m on S. The brick skin sits on the measured lines.
- Tier C (the north-most 1.48 m of the annex) is no longer in `M_Annex`. It is the open entrance porch, built in the
  facade (see below). The shadow proxy therefore drops the porch slab (~15 m²) and the 0.25-0.40 m skin strips.

**Imagery checked** (reference only, nothing saved):
- Street View Mar 2025, pano at the school-lot entrance on S Neville St (world ≈ (−111, 119)). It looks ESE at the
  annex, headings 96-120, and resolves the annex entrance question from the massing pass.
- Pano opposite the west face (≈ (−97, 78)): head-on at h72 (parapet level in the frame, so image x is linear in v),
  plus an oblique at h40.
- Google 3D obliques from the E (h252), S (h341), N (h180) and NW (h135).

**West (S Neville St), `_FACADE_W`:** a flat brick south section from v 86.05 to 98.1. In it:
- a light louvre (v 95.65-97.4, Z −1.95..−1.15)
- a low brick enclosure on the step in the bank. Lidar shows its flat top at −1.95, and it stands out from the wall
  to u −55.95, v 95.0-98.4. It has a metal cap.
- a light service door "D" (v 92.6-93.6) on the lower yard (DEM −4.7)
- two wall-packs

North of that section:
- 5 recessed panels, 4.9 m wide, between 0.6 m piers, from v 98.1 to 125.0, then a 2.28 m corner pier.
  The head-on photo gives two 10 m spans with their middle piers hidden by conifers, plus one 4.7 m panel.
- Panel brick sits 0.20 m behind the piers, with a 0.30 m stepped strip at each side at −0.10. These are the double
  vertical lines in the photos.
- Clerestory: blue-grey `MAT_Glass` at −0.30, Z 2.80-3.70, full panel width, in a dark frame with 2 mullions
  (3 lites), on a metal sill.
- A flush brick frieze runs from 3.70 to the roof, with a metal coping lip at 5.42-5.57.
- Image proportions: frieze 0.21, glass 0.10 of the visible wall height in Street View, against 0.22 / 0.10 in the
  model render.

**East (lot / field), `_FACADE_E`:** the same panel system, starting at v 99.0. The lidar returns put the flat
section and piers at u −26.72 and the panel zone at −26.95 (a 0.2 m recess). The flat section runs to v 98.7 and the
panels start from v 99.3. The 3D oblique (h252) shows 5 equal panels in the north two-thirds. The flat south section
has a louvre (v 88.5-90.0) and a dark double service door (v 96.4-98.2, sill −3.12). Both positions are approximate,
read from the 3D mesh. The lidar returns at u −24..−25.5, z −1.3..−1.7 along this face are parked cars.

**South, `_FACADE_S`:** flat brick on the measured line over a 0.25 m-deep core. It has 4 pairs of slit windows
(0.6 m slits with a 0.6 m gap, centres u −48.85 / −43.06 / −37.60 / −32.16, Z 2.55-3.75, glass 0.15 m in, metal sills),
read from the 3D oblique, and a light service door at the SW (u −52.6..−51.6, on the −4.65 yard). The lower wall is
hidden by the sheds and bleachers in every view. The "light band / louvres" guessed in the massing notes are not
modeled.

**North / annex, `_FACADE_N`:**
- Metal coping (Z 1.08-1.22, 0.30 m wide) on every free annex edge, and the gym's north coping lip.
- **Porch (tier C):** 5 brick fins, 0.40 m wide, the full 1.48 m deep (4 openings of 1.99 m). They stand under a
  brick fascia and roof slab with its soffit at Z −0.45 (openings ~2.65 m, fascia ~1.5 m, read from the Street View
  proportions).
- Glass double doors (1.8 × 2.3 m, dark frames, push bars) in the two middle bays on the tier-B line. The doors are
  an **assumption**: the bays read dark in Street View and the doors themselves can't be seen. The outer bays are
  brick.
- `SIGN_1` (`text` = "Welcome!\n^Visitor Parking", 1.4 × 1.0 m, `MAT_SignYellow`) on tier B's north face at u −47.1..−48.5,
  Z −1.35..−0.35. In the photo it is a yellow posted sign with an up-arrow.
- Dark bronze door with a wall-pack on tier A's west face next to the gym corner (v 127.6-128.6, seen). The same door
  on tier A's east face is **assumed by symmetry**.
- The gym's north wall above the annex is blank brick (3D oblique). The massing note's lidar "low canopy" NE of tier C
  (z −1.37) and the element east of tier A (z −1.5) are parked cars like those along the east face. They are not
  structures.

**Roofs / detail:**
- `_ROOFS`: light seam lines on the gym membrane (every 3.0 m across, 3 along) and 2 on the annex. They carry
  `cm_collide` 0.
- `_TRIM_DETAIL` (`cm_collide` 0): clerestory frames and mullions, door frames, wall-packs, and 3 field floodlights
  on short masts at the south roof edge, at the lidar objects (−52.3, 87.5) z 6.5, (−39.0, 87.4) and (−27.9, 87.6) z 6.2.

**Materials:** `MAT_BrickRed`, `MAT_MetalPanel`, `MAT_RoofMembraneDark`, `MAT_Glass` (0.10, 0.14, 0.18; shared name),
`MAT_MullionDark` (shared name), `MAT_SignYellow` (new).

**Renders vs Street View:** EEVEE renders from `render_view.py` at the same spots, eye 1.6 m above the DEM, all under
the render lock:
- the lot-entrance pano at h112 (annex + NW corner) and h96 (porch, sign)
- the west pano at h72 (head-on) and h40
- an aerial from the E
- a porch head-on view and an aerial from the SW

The bay rhythm, the flat south sections, the porch, the sign, and the door and wall-pack positions all match. The
renders show more of the Neville St bank than the photos, because the 1 m DEM puts the camera lower than the Street
View car.

**Verify after facades** (`hero.mjs verify`): iou_lidar_tolerant **0.9959** (was 0.9939), roof median 0.06, p95 0.17,
bias +0.01, model-only cells 0, lidar-only cells **6** (was 9: the conifers and one south shed). gate_missed [] and
targets_missed []. Stats: SHADOW 228/3000, COLLIDER 1218/16000, all ok.

**Facade uncertainties:**
- W panel edges are ±0.5 m (perspective read through trees). E panel edges come from the 3D mesh plus the lidar step.
- The porch doors, the east-side annex door, and the E louvre and door positions.
- The S lower wall (not visible).
