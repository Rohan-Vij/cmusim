# 4609 Winthrop St. (`winthrop_4609`, OSM way/44156183): massing notes for the facade pass

CMU building, map code GL. It is a small two-storey, flat-roofed block on the **NW corner of Winthrop St and
Zebina Way**, behind the S Craig St shops (205 S Craig and neighbours, whose rear yards and a large tree lie to the
west). The INI hero (`ini`, 4616 Henry St) is directly across Zebina Way to the east. The building's own wall sign
reads "4609 Winthrop St." (Street View Nov 2024), although the Street View pano is labelled 4610. OSM has no
architect, year or levels, and I found no published drawings. It reads as a mid-century commercial/light-industrial
building (painted brick base, horizontal "Roman" brick coursing, glass-block windows) that was re-clad in light metal
panels on the upper storey when CMU refitted it.

## Frame

Grid **G** is rotated +4.96 deg CCW from world: `u = x cos + y sin`, `v = -x sin + y cos`, so
`x = u cos - v sin`, `y = u sin + v cos`. u runs east along Winthrop St (larger u is toward Zebina Way) and v runs
north toward the Henry St lot. `src/massing.py` has `G()` and `rect()`. The probes in `src/` (`ugrid.py`,
`edges.py`, `fit.py`, `lidar_probe.py` with `TH=4.96`) all work in G.

Ground (DEM, NAVD88 - 272): the Winthrop sidewalk is 4.4 at the SW corner and 3.6 at the SE corner. Zebina Way
runs from 3.6 (S) to 4.7 (v 132) and 5.0 (v 137.5). The west alley is 4.4 (S) to 6.0 (NW), and along the N wall
it is 5.0 (NE) to 6.0 (NW). The site rises about 2.4 m from SE to NW, so the ground storey is fully out of the
ground on Winthrop St and Zebina Way and about 1.5 m into the slope at the NW corner.

## Measured volumes (all in `WINTHROP_4609_MASSING`; base z 3.02 = lowest DEM - 0.4)

| Object | Plan (G) | Top | Notes |
|---|---|---|---|
| `M_SouthBlock` | u -241.15..-222.60, v 121.60..128.25 | 10.55 flat | full-width front block on Winthrop St |
| `M_NorthBlock` | u -241.15..-229.05, v 128.15..137.50 | 11.26 (S) -> 11.15 (N) | 0.65 m higher than the south roof; W two thirds only |
| `M_Annex_Strip` | u -229.10..-223.70, v 128.15..129.55 | 10.45 | strip along the roof step, E of the north block |
| `M_Annex_W` | u -229.10..-226.60, v 129.50..131.30 | 10.45 | |
| `M_Annex_Slope` | u -226.62..-224.60, v 129.50..132.35 | 10.45 -> 8.70 falling E | roof falls toward Zebina Way |
| `M_Annex_E` | u -224.62..-223.70, v 129.50..132.35 | 8.70 | Zebina face of the annex, set back 1.1 m from the south block's E face |
| `M_Annex_LowNW` | u -229.10..-226.55, v 131.25..132.35 | 7.75 | low projection on the annex's N side (returns 7.6-7.8): entry canopy or vestibule |
| `M_RTU` | u -232.35..-228.70, v 125.60..128.25 | 11.50 | rooftop unit on the south roof against the step (p50 11.45, max 11.64) |
| `M_RoofFan` | u -232.95..-232.15, v 129.20..130.65 | 11.85 | fan / vent box on the north roof |
| `M_ExhaustStack` | octagon r 0.20 at u -230.90, v 130.47 | 13.70 | exhaust stack, 2.5 m above the north roof |

The annex objects (u > -229.1, v > 128.15) together make one L-shaped one-storey volume, clad in dark grey metal
(`MAT_MetalPanelDark`). NE of it (u -229.05..-222.6, v 132.35..137.5) the OSM outline includes **open ground**:
there are no returns above the 1.5 m threshold. Street View (Zebina Way, Nov 2020) shows a paved yard opening onto
the Henry St lot, and the north block's east face (light panels with windows) is set back behind it.

**Wall lines vs OSM:** OSM (u -240.40..-223.58, v 121.65..138.40) is 0.75 m short on the W side and 1 m short on the
E side (the south block). It is 0.9 m long on the N side, and it misses the L shape. The measured lines are the
outermost roof-level returns. Strip extremes agree to within 0.1-0.2 m along every face, and the edges have no
drift, so the 4.96 deg rotation is right.

**No parapet.** Both roofs run flat to the edge, and the E-edge returns sit 0.1-0.4 m below the deck, which points
to a rounded/fascia metal edge (Google 3D shows a rounded metal coping on the Zebina side). The facade pass should
add a thin metal fascia/coping (about 0.15-0.25 m) at the top of every wall, not a parapet wall. Keep its top at or
below the deck levels above (10.55 / 11.26-11.15 / 10.45).

## Elevations (Google Street View Nov 2024 / Nov 2020, Google 3D obliques: reference only)

Materials:
- **Ground storey:** white-painted brick (`MAT_PaintedMasonry`, 0.80/0.80/0.77) in long, thin "Roman" brick
  courses, on every street face.
- **Upper storey:** light grey/silver metal panels (`MAT_AluminiumPanel`, 0.70/0.71/0.71) in a grid of large panels
  about 1.3-1.5 m wide and 0.8-1 m high, with visible joints. They are weathered, with dark streaks.
- **Panel band height:** the band starts at roughly 3.5 m above the Winthrop sidewalk (z ~7.6) and runs up to the
  roof edge (10.55).
- **Roofs:** dark membrane (`MAT_RoofMembraneDark`).
- **NE annex:** dark charcoal metal panels (`MAT_MetalPanelDark`), with graffiti at street level on Zebina Way and a
  galvanised downspout at its NE corner.

Floors: two storeys above Winthrop at about 3.2-3.4 m floor-to-floor. The ground floor is about z 4.0, the 2nd floor
about z 7.3-7.5, and the roof is 10.55 (south) / 11.2 (north block, probably a taller 2nd floor or a higher roof
structure over the rear).

- **South (Winthrop St, front).** The positions below are approximate (+-0.7 m) and were triangulated from the
  Google 3D head-on oblique and Street View. Please confirm them.
  - West part, u -241.15 to about -231: a long ground-floor window band in three groups of aluminium-framed windows
    with white mullions, about 1.2 m sill and 1.6 m high. A small dark "4609" address plaque sits on the brick pier
    just W of the entrance.
  - **Entrance recess** at about u -230.6..-227.5. It is a full-height recess in the ground storey, about 1.5 m deep,
    with white stucco side walls, a tall narrow sidelight, and a glazed aluminium door pair at the back. The metal
    panel band runs across above it, so the recess has a soffit with downlights. Two small concrete planters stand on
    the step in front.
  - A smooth white stucco pier at about u -227.5..-225.3 carries the dark grey CMU wall sign "4609 Winthrop St."
    (red CMU tab at its right end) at about 1.6 m. Painted brick then runs to the SE corner.
  - Upper storey: metal panels across the whole face. A ribbon of windows (2-3 units) sits at the W end behind the
    street tree, and a horizontal louvre is near the middle (about u -235..-233). A wall lamp is mounted at the top
    of the panels near the middle.
- **East (Zebina Way).**
  - South block (v 121.6..128.25): painted brick with **glass-block windows**. There are two panels, about
    1.2 x 1.2 m and 1.0 x 0.8 m, in the southern half.
  - Upper storey: metal panels with one window (about v 126-128) that has a brown horizontal louvre/grille below it.
    The top edge is a rounded metal coping.
  - From v 128.25 northward, the dark annex steps back 1.1 m (E face u -223.7). It is plain dark panels about 4.5 m
    high on the Zebina side (top 8.7 vs street 4.5) with a downspout at the N end. Above and behind it is the north
    block's E face (u -229.05) in light panels with windows.
- **North (Henry St lot side).** In the Google 3D obliques this face is light painted wall with one or two windows.
  The low projection `M_Annex_LowNW` is probably a door canopy/vestibule for a rear entrance off the yard. Survey it
  in the facade pass; it is mostly hidden from Street View.
- **West (alley behind the S Craig St shops).** This face is mostly hidden by the large tree. The obliques show light
  metal panels on the upper storey with two horizontal louvres near the N end and a small window, and white masonry
  below. It is a plain secondary face.
- **Roof:** dark membrane with:
  - the RTU (light grey box) against the step on the south roof;
  - a fan box and the tall exhaust stack on the north roof;
  - a few small vents 0.3-0.4 m tall (lidar clusters at about (u -235.0, v 133.5), (-238.9, 130.9),
    (-235.0, 129.1), (-237.3, 126.6), (-240.4, 137.3)), which are optional detail.

## Lidar fit (`node scripts/hero.mjs verify winthrop_4609`)

| Metric | Value |
|---|---|
| roof_residual_median_abs | 0.033 m |
| roof_residual_p95_abs | 0.328 m |
| roof_bias_median | -0.031 m |
| cells_model_only_beyond_1m | 0 |
| iou_osm | 0.795 |
| iou_lidar_tolerant | 0.648 (gate missed) |

The tolerant IoU misses the gate only because of the cells outside the building that verify compares (everything
within 6 m of the OSM outline). All 165 lidar-only cells are outside the measured walls (`src/iou_probe.py`):

| Source | Cells | Detail |
|---|---|---|
| rough tree returns (p90-p10 > 0.6 m in the cell) | 62 | large tree W/NW of the building (crown 10-12, overhangs the NW corner) plus the Fairfax/Craig St crowns north |
| way/44156184 (INI) | 45 | INI's parapet, across Zebina Way, 3.5-5 m from our E wall |
| W/SW tree canopy | 22 | ragged 6.8-10 returns at u < -241.6 (Street View: tree at the SW corner over the alley) |
| way/173057615 (Crepes Parisiennes rear) | 12 | S Craig St shop rear additions NW of the building |
| north of the N wall | 10 | sheds/structures in the Henry St lot, and a straight run of returns at v 139.5, z 7.6-7.8 (overhead cable or fence) |
| INI edge beyond its OSM outline | 9 | u > -221.5 |
| Winthrop St street tree | 5 | crown 8-10.6 at v < 121 |

With those cells masked, the tolerant IoU is **1.0** with 0 model-only cells. The export pass needs
`--accept-iou`, for example:
`--accept-iou "lidar-only cells are neighbours (INI across Zebina Way, S Craig St shop rears, Henry St lot sheds) and tree crowns W/SW/N and on Winthrop St; 1.0 with those masked (NOTES.md)"`.

The worst roof cells are DSM smear around the RTU and at the 0.65 m roof step. The roof planes themselves fit with
|r| median 0.017 m.

`node scripts/hero.mjs stats winthrop_4609`: 136 triangles, 10 mesh objects. SHADOW 136 tris, COLLIDER 136 tris.

## Uncertainties

- The positions of the entrance, pier and windows on the south face are triangulated from imagery (+-0.7 m).
- The annex roof profile is a fit to sparse returns (|r| median 0.17 m across the falling part). It may really be a
  flat 8.7 roof with a raised curb/parapet toward the west rather than a slope, and the facade pass may reshape it
  within those heights. `M_Annex_LowNW` (7.75) is from about 10 returns; its use (canopy vs vestibule) is unconfirmed.
- The north and west faces have only oblique coverage.
- The north block's 11.2 roof could be a taller second storey or a raised roof over a rear workshop. Either way,
  keep the 0.65 m step at v 128.25 visible on the E end (above the annex) and the W face.

## Facades (pass 2, `src/facades.py`)

`blender -b blender/winthrop_4609.blend --python blender/reference/winthrop_4609/src/facades.py` re-execs `massing.py`
(no save), rebuilds `WINTHROP_4609_FACADE_S/E/N/W`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL` (both `cm_collide = 0`),
adds box UVs, runs the lidar check and saves.

**Massing change:** the entrance recess is too deep for a skin, so `massing.py` now cuts it into the ground storey:
`M_SouthBlock_Low` (z_ground..7.28, notch u -231.55..-227.87 back to v 123.00) under `M_SouthBlock` (7.28..10.55, full
outline). The roof and the lidar outline are unchanged, and the collider now lets you walk into the entrance.

**Sources (reference only, nothing saved):**
- Street View Nov 2024, head-on of the front from Winthrop St (pano 40.44588,-79.94831 = G -229.0, 117.0, heading
  355). The camera was fitted to the SE corner, the coping and the sidewalk: vertical fov 90, pitch 8, 4.6 m from the
  wall. The pano's lat/lon sits about 1.1 m north of the fitted position. All front positions were back-projected
  onto v 121.60. The same pano at heading 20 / fov 20 gave the wall sign close up.
- Street View Nov 2024, SW oblique (G -240.4, 116.2, headings 20 / 40), for the west half of the front.
- Street View Nov 2024 at the Winthrop / Zebina corner (G -218.5, 117.1, heading 330), for the E face.
- Street View Nov 2020 in Zebina Way (G -219.5, 129, heading 250), for the E-face glass block, window and louvre close up.
- Street View Nov 2020 at the N end of Zebina Way (G -222, 139, headings 215 / 175), for the annex N face, the vestibule
  and the north block's E face.
- W and N faces: no street-level imagery (alley and the private Henry St lot), so the massing pass's Google 3D notes.

**Skins:** painted brick / concrete block and stucco sit OFF 0.10 proud of the massing. The metal panel band sits BAND
0.18 proud, so it overhangs the brick by 8 cm with a lit underside at 7.28, as the obliques show. The light metal
coping runs 10.42..10.55 on the south block (flush with the deck), and a dark coping runs 11.05..11.15 on the north
block.

| Elevation | Built (grid G) |
|---|---|
| South (Winthrop St) | **Ground:** three window groups u -239.60..-237.20 / -236.45..-235.55 / -235.00..-232.85 (glass 5.25-6.50, 3 lights, the narrow one 2; the upper lights are pale with blinds), with white piers and round white columns in front (u -237.00, -236.65, -235.27). Under them a deep concrete sill ledge, above them a projecting brick course at 6.62-6.72 (W corner to the recess). `SIGN_1` "4609" plaque u -232.64..-232.28 (5.49-5.76). Entrance recess -231.55..-227.87: white stucco walls, a sidelight u -231.10..-230.55, a low white block -230.50..-229.42 (to 5.98), a glazed door pair -229.36..-228.05 with a transom at 6.60, a narrow sidelight on the E return, a white soffit with 2 downlights, a concrete landing (top 4.26) and two white planters. A white stucco pier -227.87..-225.53 carries `SIGN_2` "4609 Winthrop St." (-227.53..-226.69, 5.44-5.84) with the red CMU tab. Painted brick to the SE corner. **Band:** 2.2 m panels, joints at u -224.35 / -226.50 / -228.67 / -230.85 / -232.95 / -235.05 / -237.20 / -239.30 and z 7.64 / 8.26 / 9.03 / 9.80. Windows W1 -239.45..-237.30, W2 -236.40..-235.50 and W3 -235.05..-232.95 (8.26-9.80, 3 lights). Wall lamp at u -229.8. |
| East (Zebina Way, south block) | Glass block v 122.60..124.00 (5.85-6.65) over an infilled opening (5.20-5.85), and glass block v 125.50..126.50 (5.40-6.40). In the band, a 2-light window v 125.75..126.65 (8.55-9.75) over a dark louvre/grille (7.95-8.40). Conduit along the top, wall pack at the N corner. The 1.1 m return at v 128.25 is brick + band. |
| Annex E (u -223.70) | Dark metal panels: the tall strip (to 10.45) v 128.25..129.55, then 8.70. Vertical seams, two horizontal joints, a downspout at the NE corner. |
| Annex N (v 132.35, u -223.70..-226.60) | Dark metal following the roof (8.70 falling-edge up to 10.45) with a fascia, grey door u -226.45..-225.55, two lamps. |
| Vestibule (`M_Annex_LowNW`) | Glass-block front u -227.55..-228.95 (to 7.25) under a 0.45 m dark canopy (7.45-7.75). |
| North block E (u -229.05) | Painted concrete block. A small 2-light window over the vestibule (v 131.45..132.25, 8.60-9.60). A big 3x2 window v 133.80..136.90 (8.45-9.95) with pale blinds in the top lights. A glazed sectional door v 133.30..134.60 (2.3 m). A grey door v 135.55..136.50. Downspout at the NE corner. |
| North block N (v 137.50) | Painted concrete block, one 2-light window u -234.60..-236.60 (8.60-9.90). **Guess** from the obliques (+-1 m). |
| West (alley) | Painted brick below 7.28. The metal band runs the full length (to 11.05 over the north block, 10.42 over the south block). Two dark louvres v 137.0..135.8 / 135.4..134.2 (9.20-9.75) and a small window v 130.9..130.0. **Guess** from the obliques (+-1 m). |
| Roofs | RTU louvred S face and fan, five small vents (0.35 m, at the lidar clusters), a stack cap, and light coping along the roof step. |

**Corrections to the massing notes:**
- The band panels are about 2.2 m wide, not 1.3-1.5 m.
- The north block's E and N faces are painted concrete block with a dark coping, not metal panels. Only the south
  block (S, E) and the W face carry the panel band.
- The annex reads mid-grey in the 2020 images, but `MAT_MetalPanelDark` is kept.

**Materials (12):** `MAT_PaintedMasonry`, `MAT_AluminiumPanel`, `MAT_RoofMembraneDark`, `MAT_MetalPanelDark`, `MAT_MetalGrey`,
`MAT_StuccoWhite` (as INI), `MAT_WhiteMetal`, `MAT_Concrete`, `MAT_Glass`, `MAT_GlassLight` (as FMS: glass block and
blinds), `MAT_SignDark`, `MAT_SignRed`.

**Signs:** `SIGN_1` "4609" (small dark plaque) and `SIGN_2` "4609 Winthrop St." (dark grey CMU wall sign). No style was
added, because `data/signs.json` is shared. Suggestion for the integrate step: `SIGN_2` as the Hamburg Hall CMU sign
(`sans`, `#f4f4f4` on `#3a3c3f`, left), and `SIGN_1` `sans` light on dark.

**Checks:**
- `hero.mjs stats`: ok. 2,445 triangles, 39 objects, shadow 164, collider 1,091.
- `hero.mjs verify`: roof median 0.033, p95 0.328, bias -0.031, 0 model-only cells. Tolerant IoU is 0.6596, up from
  0.6482 because the band and skin offsets took 5 lidar-only edge cells. The gate is still missed for the reasons
  above. `src/iou_probe.py` with those cells masked gives 1.0 with 0 model-only cells, so the export still needs
  `--accept-iou`.
- Renders (`renders/facades/front|sw|corner|zebina|rear.png`, EEVEE, eye 1.6 m over the DEM at the pano positions)
  match the Street View compositions:
  - front: entrance, pier, sign and window groups;
  - SW oblique: W1/W2/W3 and the ground groups;
  - corner: glass blocks, window + louvre, downspout;
  - rear yard: annex slope, door, vestibule, big window, glazed door, door.

**Least certain:**
- The W and N faces (no street imagery).
- The exact widths of the window groups on the front. The two panos disagree by about 0.6 m, and the values are a
  compromise (+-0.3 m).
- The recess depth (1.40 m, +-0.2).
- The vestibule front is modelled flush with the canopy edge (v 132.35). In reality it is set back about 0.3 m.
