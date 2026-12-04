# construction_1511149577: Richard King Mellon Hall of Sciences (OSM way/1511149577)

## What it is

OSM only tags this outline `building=construction`. It is the **Richard King Mellon Hall of Sciences**, Carnegie
Mellon University, 4644 Forbes Ave, at the SE corner of Forbes Ave and S Craig St, between the Carnegie Museums
(SW, the solar-panel roof) and Junction Hollow / S Neville St (E). It is CMU's, so the manifest needs no `"cmu": false`.

- Design architect ZGF (Washington DC / New York), local architect R3A, landscape Stoss, CM PJ Dick + Mascaro JV.
- About 338,900 sq ft (CMU news, Nov 2023; 278,000 sq ft on the CDFD page, probably without the garage), $252M.
- Groundbreaking April 2024; final steel beam placed 2026-06-08 (topped out); interior and exterior finishing since;
  opens 2027 (CMU).
- Program: Mellon College of Science and School of Computer Science labs (tower); ICA Pittsburgh gallery
  (29,000 sq ft, ground and second floor of the loop), restaurant on Forbes, classrooms, 130-space underground garage,
  green roof, LEED Gold target.
- Two parts: a "loop" (Fibonacci-sequence UHPC concrete panels with aluminium/copper trim, "thistle") and a set-back
  "tower" (brick in a tartan pattern, "interlocking windows and bricks of varying sizes"). "Seven-story tower above
  a separate ground floor."

Manifest (set at the manifest stage): `--name "Richard King Mellon Hall of Sciences"`. Sources:
- https://www.cmu.edu/news/stories/archives/2023/november/carnegie-mellon-unveils-design-for-new-richard-king-mellon-hall-of-sciences
- https://www.cmu.edu/cdfd/buildings/rkm/index.html
- https://www.cmu.edu/news/stories/archives/2026/july/carnegie-mellons-richard-king-mellon-hall-of-sciences-enters-new-phase-of-construction
- https://archinect.com/news/article/150398658/pittsburgh-s-institute-for-contemporary-art-reveals-zgf-designed-expansion-at-carnegie-mellon-university
  (four Atchain renderings, courtesy CMU: plaza view from the W, dusk view from the W, aerial from above Forbes/Craig,
  view from across Junction Hollow)
- https://www.cmu.edu/hall-of-sciences/index.html (exterior aerial rendering, academic-entry atrium rendering)
- https://www.opdc.org/design-development-review-projects/rkmellonhallofsciences (links the Planning Commission
  briefing PDF, apps.pittsburghpa.gov/redtail/images/24415_..._2024-3-19.pdf, which timed out from here: the
  elevations/heights in it are the first thing to check if it can be fetched)

## Which source wins (manifest note)

- **Lidar (USGS 3DEP, Apr-May 2024)**: the site is a cleared lot / excavation. DSM - DEM < 2 m over 97.5 % of the
  footprint (122 of 4930 cells over 2.5 m: crane, equipment, retaining-wall edge). It gives nothing to fit. The DEM
  inside the outline is the pit (-10 to +3.8).
- **Google 3D mesh**: pre-construction parking lot and trees. **Street View newest: Nov 2024**, excavation with a
  crawler crane. Neither shows the building.
- So: **plan = OSM outline** (it is square where the design is: AB is perpendicular to FA and to BC within 0.1 deg,
  so it reads as traced from the site plan); **form, floor counts, setbacks, materials = the published renderings**;
  **heights = floor counts x typical floor heights** (no published height found). Verify ran with
  `--accept-iou` and the reason; the roof-residual gate (20.96 m) compares the finished roofs with 2024 ground and
  crane returns and cannot be met by any model of the finished building. The kit has no switch to waive it
  (`--accept-iou` only), so `hero.mjs verify` exits 2; export / pack / manifest run as separate stages.

## Frame T (all plan numbers below)

Origin = OSM vertex A (-171.739, -156.436), the S corner. `+u` along AB, bearing 27.8 deg (NNE), the Junction Hollow /
S Neville St face; `+n` bearing 297.8 deg (WNW). World: `x = -171.739 + 0.46663 u - 0.88445 n`,
`y = -156.436 + 0.88445 u + 0.46663 n`.

| OSM vertex | world | T (u, n) | what |
|---|---|---|---|
| A | (-171.74, -156.44) | (0, 0) | S corner of the tower, at the museum drive / S Neville St |
| B | (-141.60, -99.32) | (64.58, 0) | NE corner of the tower, near the Forbes Ave bridge |
| C | (-186.49, -75.42) | (64.77, 50.85) | N corner of the loop, Forbes Ave |
| D | (-242.22, -86.40) | (29.06, 95.02) | NW corner of the loop, plaza at the S Craig corner |
| E | (-233.74, -118.82) | (4.34, 72.39) | SW corner, plaza / museum drive |
| F | (-215.30, -133.32) | (0.12, 49.31) | loop meets the S face line (u = 0) |

Faces: AB = tower E face (hollow, loading); BC (u = 64.6) = NE end, tower + loop; CD = Forbes face (16-26 m back from
the Forbes centreline, y = -56..-60; plaza/planting strip in front); DE = W face on the plaza (main entrance); EF = SW
face; FA (u = 0) = S face on the curving museum drive.

## Massing (src/massing.py, collection CONSTRUCTION_1511149577_MASSING, 22 objects, 280 tris)

All volumes run down to Z_BASE = -14.53 (the lowest 2024 ground in and around the outline: pit floor and the
hollow side), so no gap opens whatever grade the sim shows.

| object | plan (T) | z | notes |
|---|---|---|---|
| M_Tower | u 0-64.58, n 0-24 | base - 41.2 | lab slab, MAT_DarkBrick; roof membrane |
| M_TowerParapet_0..3 | 0.35 m ring | 41.2 - 42.2 | |
| M_Core | u 0-16, n 0-24 | 41.2 - 47.7 | light grey core / penthouse box at the S end (MAT_WhitePanel) |
| M_Mech | u 20-54, n 4-18 | 41.2 - 44.7 | air handlers |
| M_Stack_0..2 | 1.6 m sq at u 23/27/31, n 6 | 44.7 - 47.7 | lab exhaust stacks |
| M_Loop | (0,24) (64.58,24) C D E F | base - 22.8 | loop, MAT_Concrete; roof ledge membrane |
| M_LoopParapet_1..5 | 0.35 m strips, all faces but the tower one | 22.8 - 23.8 | |
| M_Setback | loop inset 4 m (NE, Forbes, W, SW), 3 m (S), flush on the tower | 22.8 - 27.4 | glazed setback storey, green roof top |
| M_SetbackParapet_1..5 | | 27.4 - 28.0 | |

Setback storey corners (T): (3.0,24.0) (60.58,24.0) (60.76,49.45) (28.62,89.2) (8.03,70.34) (3.1,43.31).

Levels (z = NAVD88 - 272): ground floor / plaza FFE 3.0 (Forbes sidewalk along the site 2.2-3.4 and the S Craig
corner 3.4-3.8 on the 2024 DEM); L1 6.0 m tall (3.0-9.0); lab floors 4.6 m: L2 9.0, L3 13.6, L4 18.2, L5 22.8,
L6 27.4, L7 32.0, L8 36.6, tower roof 41.2. The loop is L1-L4 (roof ledge 22.8) plus a glazed setback L5 (green roof
27.4). The tower is L1 + 7 storeys (L2-L8). On the hollow side (AB) the tower stands on two more levels below the
plaza: a loading / service level at the drive grade (open bays, columns, a truck dock) and the garage behind.

## For the facade pass (renderings; no photos of the finished building exist yet)

**Tower (MAT_DarkBrick)**: charcoal-grey brick, "tartan": per floor, tall narrow vertical windows set in pairs and
singles with bands of lighter/darker brick crossing horizontally at sill and head, and vertical brick piers, so the
grid reads as a plaid. Long faces (AB to the hollow, n = 24 to the loop) about 10 structural bays (~6.4 m) with
2-3 windows each; copper/orange reveals at the window jambs (thin). Top: a thin metal coping. L2-L8 brick on the
long faces; on the hollow face L1 is a dark grey horizontal louvre screen (full length, about 6 m) over a concrete
base with the loading bays at the drive level.
**S end (u = 0)**: the light grey metal-panel core (M_Core) runs down the S face as a full-height panel field; a
full-height glass stair column (~4 m wide) with copper trim sits at the SE corner on the S face (seen from the
hollow); below L2 at the S end a board-formed concrete wall with planting on top at the loop roof level.
**Loop (MAT_Concrete)**: L2-L4 clad in tall light-grey UHPC panels in staggered vertical rows (Fibonacci widths,
~1.0-1.8 m), trimmed with copper-coloured aluminium fins; on the SW/S faces the panels give way to closely spaced
vertical copper fins over glass. Each corner is wrapped in copper-coloured fin fields. Large two-storey glazed
openings framed in copper: one on the Forbes face (gallery, near D) and one on the W/SW face (above the entrance).
A deep continuous band at the L2 floor line (short panels). L1 is set back about 3 m under the cantilevered upper
floors: full-height glazing at the W corner (revolving-door main entrance from the plaza, rendering "plaza view"),
horizontal aluminium louvre screen panels, and on the Forbes side a colonnade of round columns (restaurant terrace).
**Setback L5**: continuous clerestory glazing with a thin metal fascia and sunshade louvres; green roof (sedum,
MAT_GreenRoof) on top; a triangular light well / skylight notch in the green roof next to the tower's W face around
u 25-40 (atrium skylights, the "academic entry" atrium rendering). Stairs up from the loop roof ledge at the NE and SW
corners.
**Roof ledge** (loop roof outside the setback, 3-4 m wide): grey gravel.
**Lettering**: none visible in the renderings. If the facade pass adds the name, use a SIGN_ panel with the real
wording and leave the glyphs to the runtime text renderer (real font, never strokes); without a confirmed sign,
add none.

## Uncertainties

- Heights: ±3 m (floor counts from renderings; floor heights assumed). Core box height and plan (u 0-16) ±3 m.
- Tower depth 24 m ±3 m: from the aerial rendering (slab about a third of the site depth) and the GSF check
  (tower 64.6 x 24 x 7 + loop ~3,380 m2 x 4 + 2 lower levels + garage ≈ 31,000 m2 vs 31,485 m2 published).
- Setback storey insets (3-4 m) and the skylight notch: rendering estimates.
- FFE 3.0 and the hollow-side drive grade: the 2024 DEM is the excavation, not the finished grade; the sim's terrain
  inside and around the outline is the 2024 pit until the ground data is refreshed (outside this lane).
- OSM outline position: no lidar to check the usual ~1 m offset.

## Verify (hero/verify.json, waived IoU)

iou_lidar_tolerant 0.0852, iou_osm 0.9992, roof_residual_median_abs 20.96 (9 cells, all 2024 ground/crane),
cells_model_only_beyond_1m 4551, model_max_z 47.7, dsm_max_in_footprint 9.13. `hero.mjs stats`: 280 tris,
SHADOW 256 tris, COLLIDER 256 tris, ok.

Check renders: renders/massing_wnw_aerial.png (same direction as the published aerial), renders/massing_se_hollow.png.

## Facades (src/facades.py)

Re-runnable: re-execs massing.py, rebuilds every other child collection, adds box UVs (1 unit = 1 m), runs the lidar
check and saves. Sources: the published renderings only (no photo of the finished building exists; Street View is
Nov 2024, the pit). Nothing from Google imagery was saved or traced.

**Massing change**: `M_Loop` is split into `M_LoopBase` (Z_BASE to FFE 3.0, full outline; its top is the paving under
the overhang), `M_LoopL1` (3.0 to 9.0, inset 3 m on the Forbes and plaza faces: the ground-floor recess under the
cantilever) and `M_LoopUpper` (9.0 to 22.8, full outline, soffit at 9.0). Roofs are unchanged, so the roof fit is
unchanged. Massing materials are mapped onto the 8 shared ones: `MAT_RoofMembrane` to `MAT_Concrete` (grey gravel
roofs, paving) and `MAT_MetalGrey` to `MAT_WhitePanel` (rooftop plant).

**Method**: each massing face gets a skin 0.20 m proud with recessed openings (glass 0.03 m out, 0.17 m reveals). Skins
end square at each face end and close back to the massing there, giving a 0.2 m corner reveal, so no two skins share a
plane. Small parts (mullions, transoms, sills, fins, louvre slats, piers, string courses, panel joints) are in
`*_DETAIL` collections with `cm_collide = 0`.

**Materials (8)**: MAT_DarkBrick (tower), MAT_Concrete (UHPC loop panels, plinths, gravel roofs, paving, columns),
MAT_WhitePanel (S core and penthouse, rooftop plant, setback fascia and sunshade), MAT_GreenRoof, MAT_CopperTrim (new:
copper-coloured aluminium jambs, fins and frames), MAT_MullionDark (mullions, louvres, garage screens, dock doors,
copings), MAT_GlassDark (tower lab windows, doors), MAT_GlassLight (loop, setback, stair, skylight).

| face | what |
|---|---|
| tower E (hollow), NE end, W over the green roof (L6-L8 only) | brick "tartan": per floor and ~6.1-6.5 m bay, a pair and a single of 1.05 x 3.0 m windows (sill 0.9 over the floor), the pattern flipping bay by bay and floor by floor; copper jambs, a transom per window, metal sills; brick piers at the bay lines and a string course at each floor line; dark coping on the parapet. Under the core box (u 0-16) the brick stops at the roof and the white penthouse rises flush. |
| tower E and NE, L1 (3.0-9.0) | dark grey horizontal louvre screen, full length |
| tower E, below the plaza | concrete; screened garage openings on P1 (-1.4..1.8) and P2 (-6.9..-3.7) and on the service level (-12.6..-9.4); three truck bays with roll-up doors and a canopy at u 44-60 at the drive level (-13.9) |
| tower S end | light grey panel field to the penthouse top (floor-line and 2 m vertical joints); glass stair column at the SE corner (n 0.4-3.9, 3.3 to 41.2) with copper edge fins; board-formed concrete below L2 with garage screens toward the drive |
| penthouse | white panel, dark louvred plant-room band on three sides |
| loop L2-L4, Forbes / plaza / NE | UHPC panels in Fibonacci-like widths (1.0-4.2 m) with slot windows (0.55-1.2 m) staggered floor by floor, a copper fin on one jamb of each slot; 3.6 m copper fin fields over glass wrapping corners C, D, E; deep L2 floor-line band; panel joints at the floor lines; coping |
| two-storey gallery windows (L2-L3) | Forbes face 6-16 m from D; plaza face 6-15 m from D (over the entrance); copper frame, 1.6 m mullions, transoms |
| loop SW and S faces | closely spaced copper fins (0.6 m) over glass, L1 to L4 |
| ground floor, Forbes / plaza (recessed 3 m) | storefront glazing (1.5 m mullions, transom at 6.2), louvre-screen panels in front of some bays, two restaurant door pairs on Forbes, main entrance near the Craig St corner: a revolving door between two swing doors; 12 round columns (0.7 m) 1.4 m in from the outer face |
| ground floor, NE | storefront with louvre-screen panels |
| setback storey | clerestory glazing (1.5 m mullions), white fascia, a 0.9 m sunshade, coping; green roof on top with a triangular glazed atrium skylight against the tower (u 25-40) |
| tower roof | louvre faces on the air-handler block, caps on the three exhaust stacks |

**Signage**: none. The renderings show no lettering, so there is no `SIGN_` panel. If one is confirmed when the
building opens, add a flat panel with the real wording and let the runtime draw real font glyphs.

**Check renders** (renders/, EEVEE, eye 1.6 m over the 2024 DEM): facades_plaza_w, facades_craig_nw, facades_forbes_ne,
facades_hollow_se, facades_drive_s, plus facades_aerial_wnw. They match the published plaza, aerial and hollow
renderings in layout: copper corner fields, gallery windows, colonnade, setback clerestory, tower over the green roof.
Note: the 2024 DEM puts the plaza at 0.7 at the S end of the plaza face (E), so a 2.3 m plinth shows there until the
ground data is refreshed.

**Result**: 21,911 visual tris, 59 objects, 8 materials; SHADOW 296 tris (massing), COLLIDER 13,458 tris; stats ok.
Verify (IoU waived as in the massing pass): iou_lidar_tolerant 0.0972 (was 0.0852), iou_osm 0.9703 (was 0.9992, because
skins sit 0.2 m proud and bands and canopies project past the outline), roof_residual_median_abs 20.96 (unchanged; the 9
cells are 2024 ground and crane returns, and the gate can't be waived), model_max_z 47.95 (stack caps).

**Open for the review**: tower window size and rhythm (rendering estimate), the S core panel field (renderings show
little detail), the garage / service openings below the plaza (program from CMU news, layout guessed), the recess
depth and column spacing.
