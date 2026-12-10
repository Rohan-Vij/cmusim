# 407 S. Craig St. (`craig_407`, OSM way/44157443): massing notes

This is a CMU building, map code 4SC. The 2001 FMS listing shows it with a garage. It stands on the **east side of
S Craig St** in the block between Forbes Ave and the 300 block. It is a party-wall row building:

- **South:** 411 S Craig (OSM way/172662340, the Grapow restaurant). This is private retail, **NOT CMU**. Never hide it
  or model it.
- **North:** 317-319 S Craig (OSM way/173058901). A brick Victorian pair with gables and dormers (Kohli's Indian
  Imports) that abuts the west ~24 m of our north wall. It is modelled as its own hero in this run.
- **NE:** OSM way/173059419 sits across a narrow open passage (v 14.45..16.3, u ~26..40) behind 317-319.
- **East (rear):** a service yard / alley next to the 4616/4620 Flossie Way car park.

Google labels the roof "Future Interfaces Group" (an HCII lab). I could not confirm the tenant from a published page.

Sources: the lidar; Google Maps 3D at headings 0/90/180/270 plus top-down; Street View Sep 2026 from 404 S Craig,
heading 90 (the front). CMU master building list 2019 (https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf)
gives the address and map code 4SC. I found no architect or construction date.

## Frames

- Grid G: origin O = (-266.0, -8.75) (the OSM SW corner), rotated TH = 5.0 deg.
  u = dx cos + dy sin (+u = east, away from the street); v = -dx sin + dy cos (+v = north).
  **The front (S Craig St) is the WEST face, at u = 1.00.** Heights: h = Z - 5.80 (Z = NAVD88 - 272).
- The OSM outline (u 0..37.9, v 0..15.5) is ~1.2 m north of the real building and ~1.8 m short at the east. The model
  follows the lidar: **u 1.00..39.65, v -1.25..14.45** (38.65 x 15.70 m, 607 m2).
- World corners: SW (-264.89, -9.91), SE (-226.39, -6.54), NE (-227.76, 9.10), NW (-266.26, 5.73).
  **For the 317-319 lane:** our north wall is the line NW→NE above. 317-319's south wall should sit on it, not on its
  OSM edge (v 15.5, 1 m further north).
- Ground: the S Craig St sidewalk (DEM 1 m outside the W face) falls from 5.46 at the north end to 4.96 at the south.
  The rear yard is higher, 5.87-6.22. The N passage runs 5.5 (W) to 6.3 (E). Model base Z 4.76 (lowest ring cell
  5.06 - 0.3).

## Massing (src/massing.py, collection CRAIG_407_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Main` | u 1.00..39.65, v -1.25..14.45 | base 4.76, parapet coping **13.77** (h 7.97), roof 13.43-13.60 | walls straight up to the coping; 0.30 m parapet; roof plane h = 7.72 + 0.00206 u - 0.00716 v (median abs res 0.04 m over 5,598 returns), i.e. 13.53 SW, 13.60 SE, 13.43 NW |
| `M_SolarArray` | u 9.55..31.20, v 1.75..7.85 | low edge 14.95 (h 9.15) at v 1.75, top 18.07 (h 12.27) at v 7.40, flat to v 7.85 | south-facing PV array on a rack, 29 deg (0.555 per m). The panel face is `MAT_SolarPanel`; the north skirt, ends and knee are `MAT_WhiteMetal` |
| `M_RTU_1`, `M_RTU_1b` | u 3.0..8.85, v 8.9..12.4; u 3.0..6.0, v 12.4..12.95 | tops 14.95 / 14.85 | NW rooftop unit |
| `M_RTU_2`, `M_Duct_2` | u 5.5..8.4, v -0.1..4.2; u 3.85..5.5, v 1.35..2.25 | 14.90 / 14.85 | SW unit + duct |
| `M_RTU_3`, `_hi`, `_s` | u 32.1..37.5, v 0.05..2.6; u 32.25..37.48, v 1.25..2.6; u 34.5..37.5, v 2.6..4.75 | 15.35 / 16.20 / 15.25 | the big SE HVAC, two tiers |
| `M_Vent_4` | u 34.5..35.45, v 8.55..12.0 | 14.75 | small vent unit (v1 11.1 -> 12.0 after review) |
| `M_Curb_5` | u 34.0..36.2, v 4.77..7.0 | 14.25 | curb / unit north of the SE fan box (added after review: lidar +0.6..0.8 m) |

Triangles: 140 (shadow 140, collider 140).

## Elevations (for the facade pass)

- **West, the S Craig St front (u 1.00, 15.7 m wide).** Two storeys in smooth **white-painted masonry / stucco**
  (Street View Sep 2026), plain parapet. At the **north end is the entrance bay**: glazed double door "407" under a
  dark (black / charcoal) vertical panel that rises through the second floor, flanked by white piers. A small black
  plaque sits right of the door. South of the bay:
  - the ground floor has a long horizontal ribbon of storefront glazing (dark frames, white blinds inside) on a
    raised white base. A thin red "Carnegie Mellon" wordmark runs along the sill line (`SIGN_*` with
    `text = "Carnegie Mellon"`). The base steps / slopes with the sidewalk, which falls south; a diagonal line right
    of the door may be a ramp or stair rail.
  - the second floor has large square-ish windows in white surrounds (about 3 across the south part, plus one over the
    entrance bay).
  Estimated floor levels: ground floor ~5.4 (the sidewalk at the door is ~5.45), second floor ~9.4, roof 13.5. The
  ground floor is taller than the upper one. Confirm from Street View.
- **East (rear, u 39.65).** Dark red / brown **brick**, two storeys. Google 3D from heading 270 shows a row of
  upper-floor windows and a light coping. The "garage" in the 2001 listing is probably a vehicle door at the rear
  ground floor, where the yard is ~0.8 m higher than Craig St. This is **unconfirmed**: check Street View from
  Flossie Way / the car park.
- **North (v 14.45).** The west ~24 m is a party wall hidden by 317-319. The east ~15 m (u 25..39.65) faces the
  narrow passage: brick in Google 3D, probably with a few windows.
- **South (v -1.25).** A party wall with 411. Only the top ~0.8 m (Z 13.0..13.77) shows above 411's roof (Z 12.95-13.05).
  Paint it as the parapet.
- **Roof.** Light grey / white membrane. A coping on all four sides. Rows of small flush skylights run west of and
  beside the array (Google 3D); their height is not in the lidar, so add them as flat dark panels. Units as above,
  all white / light grey sheet metal.

## Uncertainties and integration notes

- The lidar returns at u 0.1..-1.4, v 6-9.5, h 7.0-8.4 in front of the west face belong to the S Craig St street
  tree (Street View). They are not a canopy or sign.
- The solar array is an open rack: some lidar returns go through to the roof. The massing is a closed wedge for the
  shadow. The facade pass should model the panel plane, the white north skirt and the end frames, and should show the
  south 1.4 m knee as open rack legs, not a solid wall.
- **IoU: an `--accept-iou` waiver will be needed.** `iou_lidar_tolerant` is 0.619 because every lidar-only cell
  (439) is a neighbour inside the 6 m verify band: 411 S Craig (~148 cells), 317-319 (~134), way/173059419 and the
  passage (~69), and the S Craig street trees (~94). Model-only cells: 0. With those neighbours and trees masked, the
  tolerant IoU is 0.998 (plain IoU 0.979), with 1 stray lidar-only cell at the NE corner.
  Suggested reason: "lidar-only cells are the attached neighbours 411 S Craig (S) and 317-319 S Craig (N),
  way/173059419 across the N passage, and the S Craig St street trees; masked IoU 0.998, model-only cells 0".
- Integrate step (shared files, not this lane):
  - The procedural 411 S Craig (OSM top Z 14.57) overlaps our model in the strip v -1.25..0 and would stand 0.8 m
    above our coping. Its real roof is Z ~13.0. A height override in `data/overrides.json` (roof ~7.2 m above its
    base) would fix it.
  - The OSM 317-319 outline starts 1 m north of our real north wall, so the procedural 317-319 leaves a 1 m gap.
    This is moot if the 317-319 hero is integrated.
- `hideProcedural`: none. Only our own OSM way is replaced.

## Facades (src/facades.py)

Re-runnable. It re-execs massing.py, opens the solar rack, rebuilds every other child collection of `CRAIG_407`,
adds box UVs, runs the lidar check and saves. Each wall gets a skin `OFF` = 0.12 m proud of the massing face, with
openings recessed back to it (glass at w 0.02). The massing stays the shadow and collider source.

Evidence: Street View Sep 2026 from 404 S Craig (pano at heading 85, frontal, and heading 130) and from 411 S Craig
(heading 60). Positions were read off the frontal pano, where the facade spans 755 px for the lidar's 15.70 m
(48 px/m both ways), and cross-checked in the two oblique views. In the table, s is metres from the north corner
(v = 14.45 - s). The rear could not be seen from the street: the Filmore St panos are blocked by a hedge, there is no
pano in the yard, and the 3D camera clipped into the buildings.

| Collection | What |
|---|---|
| `CRAIG_407_FACADE_W` | **S Craig St front**, white paint (`MAT_PaintedMasonry`). Glazed double door with transom: s 1.35..3.25, sill Z 5.48 (sidewalk 5.45), head 8.10, transom bar 7.73, threshold and push bars. Black box canopy over the door: s 1.12..3.48, Z 8.10..9.58, 0.50 m deep, with 2 downlights. The tall window over the entrance: s 1.60..3.00, Z 9.85..12.42. Upper windows: s 4.10-6.25 / 6.77-8.85 / 9.48-11.67 / 12.08-14.38, Z 10.67..12.42. Ground-floor ribbon window: head s 6.10..14.45, Z 6.55..8.09, mullions at s 8.65 / 11.46 / 13.13. Its north end is a 45 deg slanted jamb from (s 6.10, head) to (s 7.50, sill), modelled as a white triangle plus a sloped reveal, which is how it reads in all three panos. White sill ledge. Red rail on 9 stand-offs, Z 5.60..5.66, s 7.55..14.35 |
| `CRAIG_407_FACADE_E` | **Rear**, brick (`MAT_BrickRed`). Upper floor (Z 10.70..12.30, after review, Google 3D from the E): one window at v 1.4..2.9, a group of three at v 5.0-6.3 / 6.45-7.75 / 7.9-9.2, a flush light `MAT_WhiteMetal` panel at v 11.7..13.1, plain brick between. **Ground floor, still estimates (no imagery reaches it):** a 3.0 m roll-up garage door at v 2.2..5.2, sill 6.11 (from the 2001 FMS "with garage"), a service door with a hood at v 7.6..8.6, sill 6.16, and 2 ground windows at v 11 / 13. Sills follow the DEM 0.75 m out |
| `CRAIG_407_FACADE_N` | East part of the north wall, on the N passage (u 24.5..39.65), brick. **Estimate:** 3 upper windows at u 28 / 33 / 37.4 (Google 3D from the NE shows dark brick with no legible openings and Street View cannot reach the passage; kept as estimates). The west part (u 1..24.5) is the party wall with 317-319 and keeps the massing paint |
| `CRAIG_407_ROOFS` | Light metal coping on all 4 parapets (Z 13.73..13.82). One roof hatch at u 9.3..10.3, v 11.6..12.6 |
| `CRAIG_407_ROOF_DETAIL` | `F_Roof_pavers` (cm_collide 0, after review): the ring of small dark squares round the array in the Google 3D top-down (ballast blocks / pavers, not skylights): 0.5 m squares at 0.7 m pitch, 0.05 m high, `MAT_MullionDark` (opaque, so they don't light up at night). N row v 9.05..9.55 and S row v 0.55..1.05 (31 each over u 9.6..31.2), E column u 31.45..31.95 (11 over v 1..9, between the array and `M_RTU_3`). The earlier 2 west skylights were dropped |
| `CRAIG_407_SOLAR_DETAIL` | The solar rack under the panels: 9 frames x 3 legs, rafters, 3 ballast rails, and module frames on the panel face (4 rows along the slope, 27 portrait columns) |
| `CRAIG_407_TRIM_DETAIL` | `F_W_joints`: the front cladding joints (11 vertical, ~1.31 m apart, cut round the openings; horizontal at Z 9.60 and 13.40), 0.02 m strips 0.005 m proud in `MAT_RoofMembraneLight` grey. Window and door frames, blinds (a white plane 1.4 cm behind the glass: 85 % drop in the upper windows, the south 3 lights of the ribbon), push bars, canopy lights, the rail, louvres and fan grilles on RTU 1 / 2 / 3 |
| `CRAIG_407_SIGN_DETAIL` | `SIGN_1` "Carnegie Mellon": the red wordmark on the white base, s 7.6..10.1, Z 5.67..5.95, panel in the wall paint. `SIGN_2` "407 S. Craig St.": the dark plaque right of the door, s 3.55..4.43, Z 6.96..7.48. `SIGN_3` "407" on the door transom |

**Massing change:** `M_SolarArray` is no longer a closed wedge. It is now a 0.08 m panel slab on the measured plane
(v 1.75 / h 9.15 to v 7.40 / h 12.27, then flat to v 7.85), plus `M_SolarSkirt`, the white north sheet (v 7.79..7.85,
from the roof to the top). The rack is open underneath. Both pieces are still massing, so they cast the shadow, and the
top surface is unchanged. The skirt's ends are inset 0.02 m (u 9.57..31.18) so they don't share the array's end faces.

**Materials (8):** `MAT_PaintedMasonry`, `MAT_BrickRed`, `MAT_RoofMembraneLight`, `MAT_SolarPanel`, `MAT_WhiteMetal`,
`MAT_GlassDark`, `MAT_MullionDark`, `MAT_PaintRed`.

**Stats:** 1,689 triangles in 23 objects. `SHADOW` 156 triangles, `COLLIDER` 1,265. `hero.mjs stats` passes.

**Verify:** no regression. `iou_lidar_tolerant` 0.6255 (0.6186 before), `iou_lidar` 0.5369, roof median 0.059 m,
p95 0.448 m, model-only cells 0, lidar-only 431. The IoU gate still needs the `--accept-iou` waiver described above.

**Street-level comparison:** renders/sv1_front.png, sv2_south.png and sv3_north.png at the three pano spots, eye 1.6 m
above REF_terrain. Also renders/aerial_se.png and rear_e.png. The proportions match the panos: the door head, ribbon
head and canopy underside line up; the upper sills sit just above the horizontal panel joint; the slanted jamb is at
the north end of the ribbon. Not modelled:
- the vertical panel joints of the white cladding (too faint to be worth the geometry);
- the street tree, light pole and bike rack.

**Integrate step:** suggested `data/signs.json` entries for `craig_407`:
- `SIGN_1`: red (#c41230) serif letters on no background, left-aligned.
- `SIGN_2`: white sans on #222.
- `SIGN_3`: white sans on no background.

## After review (export pass)

Fixes for the REVIEW.md defects are in src/massing.py and src/facades.py (both re-runnable): the rear upper windows,
roof pavers instead of skylights, `M_Curb_5` and the longer `M_Vent_4`, the PV grid (4 x 27), the front cladding joints,
the two coplanar overlaps and the rear door sills. **Stats:** 2,479 triangles in 26 objects (2,449 after pack, 8 draws,
105.4 kB), `SHADOW` 168, `COLLIDER` 1,909. **Verify:** `iou_lidar_tolerant` 0.6255 (waived, reason above), roof median
0.059 m, p95 0.386 m (0.448 before), model-only cells 0. Renders: renders/fix/ (top, st_rear, st_front, air_ne).
