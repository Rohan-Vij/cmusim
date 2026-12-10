# 4615 Forbes Avenue (`forbes_4615`, OSM way/44157444): massing notes

CMU building: the former GATF (Graphic Arts Technical Foundation) building, CMU map code FRB. OSM still names it
"Center for Technology Transfer and Enterprise Creation" (CTTEC), which is out of date. Google labels on it today
include "Steel City NROTC". It stands on the north side of Forbes Ave, between Zebina Way (an alley to the west, with
the Chipotle / Pepper Space row beyond it) and the TCS Hall lawn (to the east). Flossie Way and a surface car park lie
behind it to the north. The Chipotle building (OSM way/171843174) is **not CMU**: never hide it or model it.

Published sources: none found in a quick search (no architect or date confirmed). From its style the building is
probably early 1960s. The sources used here are the lidar, Google Maps 3D (8 headings plus top-down) and Street View
(Nov 2024: front from Forbes at heading 0, oblique views at 45/320, and the SE corner from 4621 Forbes at heading 315).

## Frames

- Grid G: origin O = (-212.136, -45.869) (the OSM SW corner), rotated TH = 1.87 deg.
  u = dx cos + dy sin (+u = east, along Forbes); v = -dx sin + dy cos (+v = north, toward Flossie Way).
  **The front (Forbes Ave) is the SOUTH face, at v = 0.** Heights are absolute Z (NAVD88 - 272).
- The OSM outline (u 0..33.79, v 0..31.09) is 2.4 m east of the real building (lidar roof u -2.45..31.02). The model
  follows the lidar.
- World corners of the upper box: SW (-214.58, -46.07), SE (-181.13, -44.98), NE (-182.15, -13.75),
  NW (-215.60, -14.85).

## The building

A modernist box with two levels, on a podium:

1. **Upper storey (cantilevered box).** Its outer face is u -2.45..31.02, v -0.12..31.12, 33.5 x 31.2 m. All four
   sides carry deep, tapered white precast-concrete fins (vertical, about 1.1-1.2 m on centre on the front). The fins
   flare at the head into a top cornice band and at the foot into a bottom ledge band. Between the fins are tall,
   narrow dark windows over a spandrel strip. Street View front: roughly 28 bays across the front. Count them from the
   picture; the lidar does not resolve them. Heights:
   - bottom of the box (soffit) at **8.45**; the ledge band runs 8.45-8.95 (wall returns cluster at 8.50-9.00 on all
     four faces);
   - fins and window wall between 8.95 and 12.00;
   - cornice band 12.00-12.47, roof field **12.47** (19,130 returns, p25/50/75 12.44/12.46/12.48), and a low coping
     about 0.15 m higher on the edge (12.60).
2. **Ground floor (recessed under the cantilever)**, floor level **5.18**. The lidar sees flat returns at 5.16-5.20
   obliquely under the box edge, all along the east side (u 29.5..32.5) and along the west side (u -3.5..-1,
   v 0..19). Street View: a mostly glazed wall on the front, with dark-framed glass and a central double-door entry
   under a "4615 FORBES" sign panel. The east wall is glass at its south end and then red-brown brick. White columns
   stand near the box edge: 4 across the front, at roughly u 2.8 / 10.8 / 18.8 / 26.8 (about 8 m spacing; ±1 m from
   the photo), and more along the east edge. The recess depths are estimates from Street View and the most
   uncertain part of the massing:
   - front (S) glass line at v 2.60 (2.7 m behind the fin face; the doors stand at the top of the stair landing);
   - east wall at u 29.00, behind a terrace walk about 3.5 m wide with a white tube railing on the box edge line;
   - west side 1.5 m in (u -0.95). Rear (N) is taken flush at v 31.12, because the 3D mesh shows no deep shadow
     there.
3. **Podium / terraces** at 5.18 (M_Podium_W / _E / _C) wrap S, E and W under the overhang. They have brick base
   walls down to grade and a white railing at the edge. The site falls about 3 m from the NW to the SE (DEM 5.2 at
   Zebina/Flossie, 2.2 at the SE corner on Forbes), so at the rear the terrace is at or near grade.
4. **Front lower tier** (M_FrontTier_1..3): brick planter and retaining walls in front of the box face, top 4.40,
   out to v -1.60. The east planter is lower (4.10) and runs out to v -3.00, holding shrubs. Street View also shows a
   low brick wall about 1 m high with railings right at the sidewalk on the west. That is a facade-pass detail.
5. **Central stair** (M_Stair): u 10.0..18.5, 17 risers of 0.152 m and treads of 0.306 m. It climbs from the
   sidewalk (2.60) at v -3.40 to the landing (5.18) at v 1.80. Metal handrails and a central rail (Street View) are
   for the facade pass.
6. **Rear towers** (M_Tower_N1, N2): plain solid blocks running the full height from grade to 12.65. They project
   from the north wall at u 0.50..3.90 and u 24.20..27.50, to v 32.55 (the lidar roof returns reach v 32.4-32.8).
   In Google 3D the rear end bays (about 6 m at the east end) are also solid, with the fins between them. A striped
   metal canopy sits over a rear door near the west end at about 6.8-7.0 (lidar returns at 6.75-7.0 near the towers).
7. **Roof**: dark membrane. Google 3D shows a light raised curb outline (a rectangle over the north-centre part);
   it is under 0.1 m in the lidar, so it is not modelled. Rooftop units, measured by `src/rtu.py` plus the 0.5 m fine
   map (u0, u1, v0, v1, top):

   | object | u | v | top | note |
   |---|---|---|---|---|
   | M_RTU_AHU | 6.5..11.5 | 10.3..12.0 | 15.20 | tall air handler, 2.7 m |
   | M_RTU_B | 5.5..8.0 | 12.5..14.5 | 13.90 | |
   | M_RTU_C | 10.5..16.0 | 14.5..16.5 | 14.10 | + stack u 14.0..14.5 v 15..16 to 14.85 |
   | M_RTU_D | 13.5..16.5 | 17.0..19.5 | 14.10 | |
   | M_RTU_E | 15.5..18.5 | 12.5..15.5 | 13.25 | low unit / curb |
   | M_RTU_F | 19.0..21.0 | 13.0..16.0 | 13.90 | |
   | M_RTU_G | 17.5..20.5 | 22.5..24.0 | 14.20 | |
   | M_RTU_H | 7.5..9.0 | 19.5..21.0 | 13.75 | |
   | M_Skylight | 12.0..16.5 | 3.0..6.0 | 12.88 | flat hatch or skylight near the front |

## Materials (massing stand-ins; reuse these names)

`MAT_PrecastWhite` (fins, bands, columns, towers), `MAT_Glass` (window walls; dark tinted), `MAT_RoofMembrane`,
`MAT_Brick` (podium walls, planters, east ground-floor wall: dark red-brown), `MAT_Concrete` (terrace paving,
stairs), `MAT_RooftopMetal`. Railings are white tube. The window frames are dark bronze.

## Facade-pass guidance

- M_Upper_Core is the window-wall plane, 0.90 m inside the fin face (±0.3 m). Put the fins (tapered, flaring into
  both bands) between M_Upper_Ledge and M_Upper_Cornice on all four faces, but not across the rear towers or the solid
  rear end bays. Keep the fins in a `_DETAIL` collection (no collision) or merge them into one mesh. Watch the
  60k-triangle budget: about 115 fins in total.
- The ground-floor glazing, the columns, the "4615 FORBES" sign (SIGN_1, text `4615 FORBES`, white panel over the
  doors), the terrace railings, the sidewalk-edge brick wall and the stair rails are all facade-pass work.
- Things to check against Street View: the recess depths (S 2.7 / E 2.0 / W 1.5 / N 0 m) and the column positions.

## Lidar fit (`node scripts/hero.mjs verify forbes_4615`)

Roof residual median 0.03 m, p95 0.28 m, model-only cells beyond 1 m: 0. `iou_lidar_tolerant` is 0.876, below the
gate. The 174 lidar-only cells are all outside the building (`src/lidar_only.py` classifies them):

- 136 east of the building (u 32.5..36.7): the row of trees between this building and the TCS Hall lawn. Their DSM is
  5-8.5 m with irregular tops, and the Google 3D and Street View heading 315 views show trees there.
- 35 west (u -5.9..-4.4): the Chipotle roof edge (12.6-12.9) and things in Zebina Way at 6-8 m. Not CMU; not modelled.
- 7 north: trees at the NW and NE corners (crowns 13-14 m at u -3.7 v 35).

Without those cells the tolerant IoU is about 1.0. The export needs
`--accept-iou "lidar-only cells are the tree row between 4615 Forbes and TCS Hall, trees at the rear corners and the
neighbouring Chipotle roof across Zebina Way (not CMU); model-only cells 0"`.

## Scripts (`src/`)

`prof.py` writes `_pts.npy` (points in G). `hmap.py` prints the 1 m height map, `dem.py` the DEM/DSM grids,
`rtu.py` the rooftop clusters and `lidar_only.py` the classification of the IoU misses. `massing.py` is re-runnable:
it rebuilds FORBES_4615_MASSING, runs the lidar check and saves the file.

## Facades (`src/facades.py`)

`facades.py` is re-runnable. It re-execs `massing.py` (no verify or save), recesses the two bands, rebuilds every other
child collection of FORBES_4615 plus SIGN_1, box-maps UVs (1 unit = 1 m), runs the lidar check and saves.

Sources (reference only): Street View, Nov 2024. Head-on from Forbes Ave at the stair (pano at local -197.65, -56.46;
the URL `fov`/`y` is the vertical field, so a matching render is `--lens 7.5` at 1280x533). The SE corner from 4621
Forbes (h 315), the east half from 4634 Forbes looking west (h 270), the SW from 4609 Forbes (h 40). Google top-down
3D for the roof. The 3D oblique URLs would not frame the building this time; the top-down view was used instead.

- **Upper storey (egg-crate).** The fins are wedges in plan, 0.92 m deep from the glass (w -0.92) to the face
  (w 0). Each is 0.84 m wide at the glass and 0.30 m at the face. Seen head-on, each fin shows a lit flank and a shaded
  flank. In elevation they flare over 0.55 m at the head and foot (1.32 / 0.64 m wide), which gives the windows their
  chamfered corners. Every fin runs into a projecting block ("tooth") in each band, 0.68 m wide, with a sloped soffit
  on the top blocks and a sloped weathering on the bottom ones. The bands themselves (M_Upper_Ledge, M_Upper_Cornice)
  are recessed 0.30 m behind the teeth by `facades.py`. This gives the shadow gaps between blocks seen in every view,
  under the continuous coping (M_Roof_Coping, unchanged). Solid 0.9 x 0.9 m corner piers run from soffit to coping.
  - Module 1.86 m: head-on there are about 4.3 windows per 8 m column bay. That gives 17 windows between the corner
    piers on S and N (pitch 1.863) and 16 on E and W (1.84). 57 fins in all.
  - On the north face, no fins run across the two rear towers. The end bays beside them (u < 0.5 and u > 27.5) are
    solid precast infill (Google 3D). Each window has a dark bronze low transom (the blinds line at 9.80) and a sill.
- **Ground floor.** A dark bronze glass wall at v 2.60: 22 lites, base rail, a transom at the door head (7.45) and a
  head rail. A bank of 4 glass doors (u 12.90..16.50) sits under SIGN_1, a white panel (u 13.40..16.00, 7.55..8.10)
  with text `4615 FORBES`. Four white columns stand on the landing just in front of the glass, at u 2.80 / 10.85 /
  18.85 / 26.80. That matches the head-on view, so the 2.7 m front recess in the massing is confirmed: the columns
  stand at the top of the stair. Columns 0.55 m square also run along the east and west box edges at v 10.25 / 18.25 /
  26.25 (seen on the east; the west is mirrored). The east wall is glass up to v 10.30, then red-brown brick (4621 /
  4634 Forbes views).
- **Assumed (not seen at street level):**
  - The west ground floor mirrors the east (glass at the south end, then brick). Zebina Way is too tight to see it.
  - The rear ground floor is brick, with a dark bronze service door at u 5.3..6.3 under a metal canopy (u 4.1..7.4,
    out 2.15 m, 6.88..7.02) east of the west tower, where the lidar sees returns at 6.75-7.0.
- **Podium.**
  - White tube railings (1.05 m, posts at 1.8 m or less, top and mid rails) run on the east terrace edge, on the front
    edges either side of the stair, and on the west edge over Zebina Way up to v 25, where the grade reaches the
    terrace.
  - The stair has dark handrails on both cheeks and in the centre.
  - A low brick wall with a concrete cap (top 3.60) runs along the sidewalk west of the stair, with a dark pipe rail on
    top, in front of the higher planter tier.
- **Roof.**
  - The light raised curb outline from the top-down view: u 3.25..24.20, v 18.00..29.90, 0.20 m wide, +0.10.
  - Two condenser fan discs on unit G.
  - The air handler has an intake louvre on its south face and door seams on its north face.
  - The hatch / skylight has a glazed top.
- **Collections.**
  - Colliding: FACADE_S/E/N/W (fins, teeth, piers, columns, ground-floor brick, canopy, sidewalk wall) and ROOFS.
  - Non-colliding (`cm_collide = 0` or `_DETAIL`): FRAME_DETAIL (transoms, sills, glass-wall mullions, door frames)
    and RAIL_DETAIL (railings, handrails).
- **Materials (8 visual + sign):** MAT_PrecastWhite, MAT_Glass, MAT_RoofMembrane, MAT_Brick, MAT_Concrete,
  MAT_RooftopMetal (massing), plus MAT_DarkBronze (shared: frames, doors, handrails, fans, louvre), MAT_WhiteSteel
  (shared: white tube railings) and MAT_SignWhite (SIGN_1).
- **Budget:** 6,880 triangles (massing 440, facades 3,220, frame detail 2,232, rails 814, roofs 174). Shadow 434 of
  3,000; collider 4,896 of 16,000. `hero.mjs stats` passes.
- **Lidar check after facades:** iou_lidar_tolerant 0.8797 (was 0.8761: the east railing covers a few of the
  tree-row cells), median 0.03, p95 0.28, model-only cells 0, lidar-only 169. Still needs the same `--accept-iou`
  waiver at export.
- **For review:**
  - The fin section and flare are read from the photos (±0.1 m).
  - The west and rear ground floors are assumptions.
  - The worst roof cells (u 17-19, v 13-15, lidar 13.1-13.6 over a 12.47 model) look like a low unit or ducts between
    RTU_E and RTU_F that the massing leaves out.
- **Renders** (Workbench, `renders/`): `sv_front.png` (head-on), `sv_se.png` (4621 Forbes), `sv_e_w.png` (4634
  Forbes), `sv_sw.png` (4609 Forbes), `close_fins.png`, `aerial_nw.png`.
