# PNC Bank, 4600 Fifth Avenue (`fifth_4600_pnc`, OSM way/34264357): massing notes

Not CMU (`cmu:false`): a PNC Bank branch (OSM amenity=bank, atm=yes, brand PNC Bank). It stands on the SE corner of
Fifth Ave and S Craig St, with Henry St behind it to the south and the Fairfax Apartments (way/152567349, 4614 Fifth Ave,
a tall brick block) across a narrow gap to the east. The Rand Building is across S Craig St to the west.

Published sources: none found (no architect or date). The sources used are the lidar, Google Maps 3D (top-down plus 8
headings, Dec 2026 session) and Street View: head-on from the S Craig St sidewalk (Sep 2026, pano at u -6.5 v 19.5,
heading 85), from Fifth Ave head-on (Sep 2026, pano at u 12.4 v 54.9, heading 175), from the NW corner (Dec 2024,
heading 135), from Henry St looking north into the undercroft (Nov 2024, heading 355), and from the SW corner (Sep 2026,
heading 45). From its look it is a late-1960s / 1970s modernist concrete pavilion.

## What it is

One long-span flat concrete roof, 23.3 m x 45.2 m, about 6.4 m above the sidewalk, on very few supports:

- Two deep **edge girders** run the full length under the W (S Craig St) and E long edges. In the Henry St view their
  south end faces carry a grid of round anchor plates (post-tensioning anchors). The same shows on the north end faces
  in the Fifth Ave view.
- **Transverse ribs** (E-W) bear on top of the girders, and the slab caps them. On the long elevations this reads as a
  band of short piers (the rib ends) with deep dark voids between, above the smooth girder face. Seen from underneath
  (undercroft, Fifth Ave plaza) the soffit is ribbed, painted light grey / white.
- **Four columns** (two under each girder) carry everything. The girders cantilever about 12 m past them at both ends.
- Under the north part stands a **glass banking hall**, set back from the roof edges on every side, so the roof
  overhangs it as a canopy (a covered walk along S Craig St, a plaza on Fifth Ave). Under the south part is an **open
  parking undercroft** entered from Henry St.
- At mid-roof is a small **penthouse**, with a **mechanical well** sunk into the slab beside it.

## Frame

- Grid G: origin O = (-279.23, 160.42), the OSM SW corner, rotated TH = 5.5 deg.
  u = dx cos + dy sin (+u = east, toward Fairfax); v = -dx sin + dy cos (+v = north, toward Fifth Ave).
  **West face (u 1.55) = S Craig St, north face (v 43.85) = Fifth Ave, south face (v -1.35) = Henry St, east face
  (u 24.85) = the gap to Fairfax.** Heights are absolute Z (NAVD88 - 272).
- World corners of the roof (SW, SE, NE, NW): (-277.56, 159.23), (-254.37, 161.46), (-258.70, 206.45), (-281.89, 204.22).
- The OSM outline (u 0..23.4, v 0..44.4) sits about 1.5 m west and 1 m north of the lidar. The model follows the lidar.
- Ground (DEM): Fifth Ave plaza 7.75-7.8; S Craig St sidewalk 7.0 at the south end rising to 7.8 at Fifth; Henry St
  edge 6.6-6.8; the gap to the east 7.0-7.6. The undercroft floor falls from about 7.4 at the hall to 6.7 at Henry St.
  Z_BASE = 6.25 (0.3 below the lowest ring cell, 6.55).

## Massing (`src/massing.py`, collection FIFTH_4600_PNC_MASSING, 21 objects, 252 tris)

| object | u | v | Z | note |
|---|---|---|---|---|
| M_Roof_S / N / W / E | 1.55..24.85 | -1.35..43.85 | 12.97..13.80 | slab + rib band, a ring around the well (hole u 13.45..20.50, v 20.15..25.35) |
| M_Girder_W | 1.55..2.35 | -1.35..43.85 | 11.45..12.98 | west edge girder, full length |
| M_Girder_E | 24.05..24.85 | -1.35..43.85 | 11.45..12.98 | east edge girder |
| M_Col_W1 / W2 | 1.60..2.30 | 10.15..10.85 / 31.65..32.35 | 6.25..11.46 | 0.7 m square, under the W girder |
| M_Col_E1 / E2 | 24.10..24.80 | same | 6.25..11.46 | under the E girder |
| M_Hall_N / W / E / S | 4.40..22.60 | 19.30..41.60 | 6.25..12.98 | glass banking hall (to the rib soffit), split round the well |
| M_Hall_Well | 13.45..20.50 | 20.15..25.35 | 6.25..11.96 | hall under the well: its top is the well floor |
| M_Penthouse | 7.50..13.45 | 20.15..25.60 | 13.70..15.72 | penthouse (roof access / plant) |
| M_Penthouse_Hi | 7.60..13.45 | 24.00..25.15 | 15.62..16.03 | higher strip on its north side (unit or hatch housing) |
| M_Well_Unit_1 | 16.25..17.50 | 20.15..21.15 | 11.91..14.78 | tall unit / fan in the well |
| M_Well_Unit_2 | 16.25..17.25 | 21.25..22.30 | 11.91..13.12 | |
| M_Well_Unit_3 | 17.50..18.10 | 22.40..24.85 | 11.91..12.85 | long low unit |
| M_Well_Duct | 13.45..14.10 | 20.60..22.85 | 11.91..14.05 | duct box against the penthouse's east wall |

Measurements (`src/prof.py` writes `_pts.npy` and prints point / DSM / DEM maps; `src/lidar_only.py` classifies the
IoU misses):

- Roof edges: the edge returns hold to 0.2 m over the full 45 m on both long sides (W 1.53-1.76, E 24.43-24.96, S
  -1.30..-1.48, N 43.75-43.88), which confirms the 5.5 deg rotation.
- Roof plane: lstsq over the open roof, 13.7694 + 0.00024 u + 0.00144 v, median |res| 0.014 m, 1-99 % 13.74-13.86.
  It is level to 6 cm, so it is modelled flat at 13.80. There is no parapet: the slab edge is the roofline. Google
  top-down shows a dark membrane with a light coping line at the edges.
- Mechanical well: floor returns 11.91-12.04 (p50 11.96), 1.8 m below the roof, at u 13.45-20.5, v 20.15-25.3, with
  units 12.3-14.8 inside. Its floor is lower than the slab soffit, so it hangs into the hall ceiling. The hall's top
  there is the well floor (M_Hall_Well).
- Penthouse: main roof p50 15.72 (15.65-15.76), higher strip p50 16.03. In Google 3D the penthouse and units read light
  grey / white.

### Under the roof: from Street View, not lidar (scaled; f = 319.5 px for the 90 deg vertical-fov panos)

- **Girder / band heights** (head-on S Craig St view, camera Z 9.75 from the roof edge): girder soffit **11.45** (4.0 m
  clear above the 7.45 sidewalk), girder top **12.97** (1.5 m deep), rib-end band + slab 12.97-13.77. Girder width
  0.8 m (its end face in the Henry St view). ±0.2 m.
- **North / south slab edges**: about 0.9 m deep (13.77 down to about 12.85) in the Fifth Ave view, with the ribs
  behind. The girder ends drop to 11.45 at the four corners.
- **Columns**: the S Craig St view puts the SW column at about v 10.7, and the Henry St view at v 8-13.6. The model uses
  v 10.5 for the south pair and the mirror about mid-length (v 32.0) for the north pair. **UNCERTAIN ±1.5 m.** The
  north columns may be inside the glass line or replaced by the hall walls. Check in Street View (NW corner pano, Dec 2024)
  before detailing.
- **Glass hall**: W face about u 4.4 (range 3.5-5.25 from the Craig St view), E face about 22.6 (22.1-23.7 from the Fifth
  Ave view), N face about 41.6 (40.6-42.7), S face 19.3 (where the glazing ends in the head-on Craig St view, with the
  undercroft beyond). **UNCERTAIN ±1 m on W, E and N.** It is set back 2.3-3 m under the roof on the west and north, and
  about 2 m on the east.

## Elevations (for the facade pass)

**West (S Craig St), the long street front.** From the bottom up:
- The glass hall, v 19.3-41.6: floor-to-soffit dark-framed (black / dark bronze) curtain wall, mullions at about 1.5 m,
  on a low dark base course at the sidewalk. Inside are art panels and counters, so model the glass dark and
  transparent-looking (MAT_GlassDark).
- The undercroft, v -1.35..19.3: open, cars visible. The SW column stands in it. A ramp with steel handrails runs down
  from the sidewalk along the south end of the hall into the lot, and accessible parking bays (blue hatching) sit at
  the hall's south end.
- Above: the smooth light-grey concrete girder face (11.45-12.97), then the pier band. Piers are about 0.45 m wide at
  about 2.1 m centres (count about 21-22 bays over 45 m from imagery). The voids between are deep and dark, up to the
  slab edge / coping at 13.5-13.77.
- Signs: a blue **PNC BANK** panel on the girder face near the south end of this elevation (seen from the SW corner,
  Sep 2026), and a **PNC BANK** sign at the NW corner on the roof edge (Dec 2024). Use `SIGN_n` panels with text
  `PNC BANK`, white letters on PNC blue / orange. No logo artwork.
- Sidewalk (landscape, not this model): bus shelter, street trees, benches.

**North (Fifth Ave), the entrance front.** The roof overhangs a paved plaza. The glass hall's north face has a centred
glass entrance door (a small address number over it, possibly "4600" — not legible enough to model as text) and light
lower panels / counters. ATMs (blue fascias) sit in the glazing toward the NW corner. The slab edge is thin (about 0.9 m)
and light grey, and the girder end faces at both corners show the anchor-plate grid. In the plaza (landscape, not this
model): a PNC sign pylon (a narrow blue / orange "PNC" blade on a grey post, about 3 m, at u about 11.5, v 46.5-48) and a
dark wayfinding post beside it.

**South (Henry St).** Open undercroft, the full width between the girder ends. The ribbed soffit is visible, with
ceiling lights. A low steel rail on bollards along the Henry St edge has a gap for the drive. The hall's south glass wall
shows at the back of the lot. A low light brick boundary wall runs along the east edge of the lot (landscape).

**East (gap to Fairfax).** The girder and pier band as on the west. Below them is the hall's east glass wall on the
north and the lot on the south. Not well seen in imagery.

**Roof.** Dark membrane (MAT_RoofMembraneDark) to the edges, with a light coping line. The penthouse is light grey, and
the units are light / galvanised grey.

## Not modelled (and why)

- The sloped canopy against the east roof edge: returns at 11.45 (u 25.1) falling to 10.8 (u 28.4), v 23.9-26.8, about
  3.3-3.8 m above the ground, between PNC and Fairfax. Its purpose (side door or service canopy) and owner are not seen
  in imagery. The facade pass may add a thin sloped canopy at u 24.85-28.4, v 23.9-26.8 if Street View shows it belongs
  to PNC.
- The overhead wires 2.8 m south of the south face, the bus shelter, street trees, the PNC pylon, and the Henry St rails
  and wall (landscape).

## Lidar fit (`node scripts/hero.mjs verify fifth_4600_pnc`)

Roof residual median 0.02 m, p95 0.06 m, bias -0.02 m, model-only cells beyond 1 m: 0, over 701 cells compared.

`iou_lidar_tolerant` is 0.828, which misses the 0.95 gate. **None of the misses is building.** `src/lidar_only.py`
attributes all 233 lidar-only cells:
- 117 trees / poles: returns spread ≥ 1 m or above the roof (S Craig St street trees, Fifth Ave trees, utility poles).
- 68 sparse DSM-only cells (≤ 3 raw returns) more than 1 m off the walls: street-tree crown edges, signal and utility
  poles, wires.
- 17 bus shelter on the S Craig St sidewalk (flat 10.0-10.1).
- 8 overhead wires south of the building.
- 8 east sloped canopy.
- 5 PNC sign pylon in the Fifth Ave plaza.
- 10 more: S Craig St tree crowns at u -1..-3, and Fairfax's side porch / steps at u 28-30.

Without them the tolerant IoU is 0.991. The export stage needs a waiver:
`--accept-iou "lidar-only cells are S Craig St street trees, bus shelter, overhead wires, poles, PNC pylon and a canopy off the east edge; roof fit 0.02/0.06 m, 0 model-only cells; IoU without them 0.991 (src/lidar_only.py)"`.

## Uncertainties

- Column positions (±1.5 m in v) and whether the north pair exists as free columns.
- Glass hall extents (±1 m on W, E, N).
- Girder width (0.8 m) and the slab-edge depth on N / S (0.9 m) are scaled from single panos.
- Rib spacing (about 2.1 m) is from one head-on pano, so recount before arraying.

## Facades (`src/facades.py`)

Re-runnable: it re-execs `massing.py` (no verify / save), edits the massing, rebuilds every other child collection of
FIFTH_4600_PNC, adds box UVs, runs the lidar check and saves. 39 objects, 3254 triangles, 8 materials.

### Evidence (Street View, reference only: nothing saved or traced)

| pano | where | what it settled |
|---|---|---|
| o4szDmrf... (Nov 2024) | NW corner of Fifth / S Craig, u -14.5 v 47.6, heading 128-140 | the whole west elevation; two blue walk-up ATMs in the hall's west glazing near the north end, headers "PNC BANK"; NW girder end with its anchor plates; the PNC BANK pole sign in the plaza (landscape) |
| OPNf9Dbq... (Sep 2026) | head-on from the S Craig St walk, u -6.1 v 19.6, heading 85 | f = 347.5 px (90 deg vertical fov on 1536 x 695). Piers at v 17.4, 19.3, 21.2, 23.2, 25.2, 27.1, 29.05, so the pitch is 1.95-2.0 m and the piers are about 0.4 m wide. SW column at v 10.2 (massing 10.5, kept). Hall south end at v 19.4. Tall glazing with a dark base course about 0.25 m high. Ramp, handrails and bollards at the south end |
| 3iSTYAGs... (Nov 2024) | Henry St, u 9.7 v -7.2, heading 355 | white coffered soffit: transverse ribs at about 2 m sit on the two girders. Both south columns. 2 x 5 round anchor plates on every girder end face. Hall south glass wall with a central door. Low buff wall on the east edge of the lot |
| 9fhoiEGP... (Sep 2026) | head-on from Fifth Ave, u 12.8 v 55.1, heading 175 | north front in 11 bays with a transom at 54 % of the visible glass height (about 2.8 m). Centred glass double door with "4600" between the door head and the transom. Dark solid NE end bay with an ATM |
| MDfVyIS5... (Nov 2024) | SW corner, Henry / S Craig, heading 45 | box sign on the west girder face above the SW column: blue face, orange base strip. Its mark / wording is not legible |

### What was built

- **Rib zone (massing edit).** The roof ring's underside is raised from 12.97 to the slab soffit **13.55** (painted
  white), and the glass hall's top goes to 13.55 too. **23 transverse ribs** (`S_Ribs_EdgeBeams`): 0.42 m wide, pitch
  1.965 m, centred on v = 17.35 + k x 1.965 (v -0.34 ... 42.90), Z 12.97-13.55, spanning the full width. Over each girder
  (0.8 m) the rib is concrete, so its end faces and the girder face read as the pier / void band on both long elevations.
  Between the girders it is white, giving the coffered soffit seen over the undercroft and the walks. Ribs are cut at the
  mechanical well.
- **N / S edge beams** between the girders: 0.35 m deep in v, Z 12.90-13.55. Outer face concrete, inside and underside
  white. With the slab edge above, the end edge is 0.9 m deep (as the Fifth Ave / Henry St views show).
- **Well lining**: 0.12 m concrete walls inside the well hole from the well floor (11.96) to the roof. They cover the
  hall glass that the well hole exposed.
- **Anchor plates**: 2 x 5 round plates (r 0.085, 0.27 m rows, Z 11.78-12.86) on each of the four girder end faces
  (TRIM_DETAIL).
- **Glass banking hall curtain wall** (one Wall per side, s along a CCW walk): dark mullions 0.07 x 0.10 at the bay lines
  (N / S 11 bays of 1.655 m, W / E 13 bays of 1.715 m), 0.12 m corner posts, a transom at Z 10.59 (2.8 m over the
  Fifth Ave sill), a dark head closure from 12.85 to the soffit, and a dark base course 0.22 m over the paving. The
  base course is stepped per bay because the grade under the hall rises 0.45 m from south to north (7.35 to 7.79).
- **Downlights** under the ribs: two rows over the covered walks beside the hall, three rows over the undercroft / plaza.
- **Roof**: a perimeter coping 0.30 m wide (13.80-13.84, 3 cm overhang), a penthouse coping, a fan grille and louvre
  faces on the tall well unit, louvres on the other units, and a louvre face on the higher penthouse strip.

### Entrances

| entrance | faces | where (grid G) | sill | built |
|---|---|---|---|---|
| Main door | Fifth Ave plaza | hall N face, centre bay, u 12.67-14.33, v 41.6 | **7.793** (plaza 7.75-7.79, level) | glass double door, dark stiles and rails, pull bars, door head at sill + 2.30, steel threshold plate 0.30 m out over the paving, SIGN_4 "4600" on the glass above the door |
| Walk-up ATMs (2) | S Craig St covered walk | hall W face, bays 1 and 2 from the north: centred on v 39.03 and v 37.31 | walk 7.74 / 7.70 | blue surrounds 1.24 x 2.45 m, 0.32 m proud of the glass. Screen, keypad shelf, cash slot, and a header SIGN_2 / SIGN_3 "PNC BANK" |
| ATM (NE) | Fifth Ave plaza | hall N face, NE end bay, u 20.95-22.6 | 7.70 | dark solid panel from floor to transom, with an ATM screen and shelf |
| Lot door | Parking undercroft (Henry St drive) | hall S face, centre bay, u 12.67-14.33, v 19.3 | **7.458** (lot 7.40-7.44) | pair of dark solid doors, threshold plate. The grille the Henry St view shows is not modelled |

There are no stoops or steps. The plaza and the walks meet the doors at grade (the terrain carries them), and the
collider is walkable up to every closed door.

### Signs (style suggestions for `data/signs.json`; a lane may not edit that file)

- `SIGN_1` is the box sign on the west girder, centred on the SW column: v 8.80-12.20, Z 11.85-12.97, standing 0.15 m
  proud, with a thin orange base line (Z 11.86-11.92). Text "PNC BANK" (legible in the Sep 2026 head-on pano cNJwnGx;
  fixed after review). Style: font sans-bold, colour `#ffffff`, background `#0b3c7a`, align center.
- `SIGN_2` and `SIGN_3` are the ATM headers, "PNC BANK". Suggested style: font sans-bold, colour `#ffffff`, background
  `#0b3c7a`, align center.
- `SIGN_4` is "4600" on the entrance glass. Suggested style: sans, colour `#f2f2f2`, background none (the panel is
  glass-coloured).

### Materials (8; the pack limit is 8 *meshes*, not materials: materials are never merged)

MAT_Concrete (girders, rib ends, columns, edge faces, well lining), MAT_TrimWhite (painted soffit, rib spans, inner faces
of the edge beams), MAT_RoofMembraneDark, MAT_GlassDark (hall glazing), MAT_MullionDark (frames, base course, doors, NE
panel, louvres), MAT_MetalGrey (copings, anchor plates, units, thresholds, downlights), MAT_SignBlue (box sign, ATMs),
MAT_SignOrange (box-sign base). A ninth material is allowed (the packer shares meshes between materials); the light
lower panel band reuses MAT_TrimWhite.

### Landscape hand-off (not part of this model)

- The accessible ramp with steel handrails, from the S Craig St walk down into the lot along the hall's south end, at
  about u 2.5-8, v 16.5-19. Also the orange bollards, the blue bollard and the blue accessible-parking hatching at the
  hall's south end (u 4-10, v 14-19).
- The low steel rail on bollards along the Henry St edge, with a gap for the drive (v -2.5, u 2-11 and 15-24), and the
  stop / no-parking signs there.
- The low buff brick wall along the east edge of the lot (u 25-26, v -1 to 19).
- The PNC BANK pole sign at the NW plaza corner (u -1, v 45), the PNC blade pylon and the dark wayfinding post in the
  Fifth Ave plaza (u 11.5, v 46.5-48), plus the bus shelter, benches and street trees on S Craig St.

### Uncertain / not modelled

- The north pair of columns is still the massing's mirrored guess. Every view of v 32 is blocked by a tree, the utility
  pole or the hall glass.
- The hall floor level is not seen. The transom is level at Z 10.59, and the base course and the mullion feet follow
  the grade.
- The east face is not seen. It is glazed like the west face, with no door.
- The lot-door grille and the interior (counters, art panels, brown wood panelling) are not modelled.
- The sloped canopy off the east edge (u 24.85-28.4, v 23.9-26.8) is still not modelled, because its owner is unclear.

### Checks

- Renders (EEVEE, eye 1.6 m over the DEM, at the five pano spots: `renders/f_craig.png`, `f_nw.png`, `f_henry.png`,
  `f_fifth.png`, `f_sw_close.png`) match the Street View geometry. The pier band, sign position, ATM pair, anchor-plate
  grids, Fifth Ave bay count / transom / door and the hall's south wall all line up. In the flat render light the rib
  coffers show less contrast than in the photos.
- `hero.mjs stats`: 3254 tris, 39 objects, 8 materials, shadow proxy 252 / 3000 (massing), collider 1342 / 16000. All
  checks are ok.
- `hero.mjs verify`: roof residual median 0.02 m, p95 0.06 m, 0 model-only cells, IoU (tolerant) 0.8285, so no
  regression (it was 0.828). It still exits 2 on the IoU gate, and the export pass needs the waiver above.

## Export pass (2026-12-13)

Review fixes 1-5 applied in `src/facades.py` (see REVIEW.md "Fixes after review"). The NE dark bay of the earlier notes is
the NW bay: the Fifth Ave ATM bay is now bay 10 (u 4.40-6.05).
