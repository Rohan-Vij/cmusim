# Frick Fine Arts Building (`frick_fine_arts`, OSM way/810149910): massing notes for the facade pass

University of Pittsburgh, 650 Schenley Drive, on the south edge of Schenley Plaza, opposite the Carnegie Library and
Museums. **It is not a CMU building**: set `"cmu": false` in the manifest. The one OSM neighbour in `ref.json` is the
Carnegie Library (way/31899524), a separate building, so `hideProcedural` stays empty. The Mary Schenley Memorial
Fountain in front of the steps is landscape. It is not part of this model.

- Built 1962-65 and opened in May 1965. Architect **Burton Kenneth Johnstone & Associates** (a reworking of an earlier
  Eggers & Higgins scheme), commissioned by Helen Clay Frick. Neo-Renaissance, modelled on Pope Julius III's **Villa
  Giulia** in Rome. The cupola is said to follow quattrocento models such as Francesco di Giorgio's San Bernardino in
  Urbino.
- Walls are **white limestone and marble**. Roofs are **terracotta tile** hips. The cornice is a moulded dentil cornice
  with about 0.6-0.7 m overhang (Street View, Dec 2018).
- Inside: the open **Nicholas Lochoff Cloister** at the centre (21 copies of Renaissance paintings, plus marble
  Annunciation figures), a two-storey library whose reading room looks over Schenley Park (the NE / rear side), a
  200-seat auditorium, and the University Art Gallery.
- Wikipedia says the octagonal cupola over the central rotunda "rises 45 feet above the ground". The lidar puts the
  pyramid apex at 22.15, about 20.3 m (67 ft) above the rear grade of 1.8. The 45 ft probably measures the drum or
  the rotunda inside. **The model follows the lidar.**
- Google imagery is reference only. Nothing was saved or traced.

Sources for the manifest `sources`:

- https://en.wikipedia.org/wiki/Frick_Fine_Arts_Building (architect, 1962-65, Villa Giulia, limestone and marble,
  terracotta tile roof, octagonal cupola, cloister, library, auditorium, Malvina Hoffman relief over the entrance)
- https://sah-archipedia.org/buildings/PA-01-AL40 (SAH Archipedia, "Henry Clay Frick Fine Arts Building": Eggers &
  Higgins scheme reworked by Johnstone; cupola after San Bernardino, Urbino)
- https://www.haa.pitt.edu/sites/default/files/Nicholas%20LochoffIntro.pdf (the Lochoff cloister)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

## Helpers in `src/`

Run the numpy helpers from the slug folder (`cd blender/reference/frick_fine_arts`) with `python src/<x>.py`.
`src/prep.py` writes `_uvz.npy` (the raw points in the plan frame). `_pts.npy` holds the raw x, y, z.

- `grid.py u0 u1 v0 v1 step [max|med|p10|min]`: a z grid of the raw points. `sec.py u|v c0 c1 lo hi step`: a section
  showing max / median / count per bin. `edges.py u|v lo hi step seed zlo zhi`: the roof-edge extents per band.
  `fit.py u|v b0 b1 c0 c1`: a robust plane-slope fit. `dem.py`: the bare-earth grid. `uvimg.py lo hi out.png`: a colour
  height image (`renders/analysis/`).
- Blender, no save: `point_check.py` compares the massing top with every raw point, per object.
  `iou_cells.py` re-runs the verify coverage test and lists every lidar-only and model-only cell
  (`renders/analysis/iou_cells.txt`). `closed_check.py` reports non-manifold edges.
- `massing.py` (Blender): rebuilds `FRICK_FINE_ARTS_MASSING`. It can be re-run and saves the .blend.

## Frame

TH = 59.4 deg CCW from east, along the OSM walls. **u runs NE** (toward the Carnegie Library / Schenley Drive
bridge side). **v runs NW** (toward Schenley Plaza). **The front (main entrance) is the +v side**, facing NW over the
fountain. The rear (+cupola) faces SE toward Panther Hollow. Conversions: `x = u cos TH - v sin TH`,
`y = u sin TH + v cos TH`, `u = x cos TH + y sin TH`, `v = -x sin TH + y cos TH`. Z is NAVD88 - 272 m. Every object
sits at the identity transform, with its vertices in world coordinates. The cupola axis is at u -564.68, v 197.99,
which is x -457.0, y -385.6.

Grade (DEM): about 0.9-1.0 along the front (plaza), 1.0-1.2 down the SW side, falling to -0.5 at the SW rear corner
and to -2 beyond it (the SW annex sits on this slope), and 1.6-2.0 along the rear and NE side.

- **Main floor is about 2.45-2.75.** The entrance terrace in the front recess reads 2.4-2.5 (raw points), and the
  open cloister court floor reads a flat 2.7-2.8. Both sit about 1.5 m above the plaza, so the entrance is reached by
  steps (see Entrances).
- The main eave is 10.5-10.8, about 8 m above the main floor: **two tall storeys of about 4 m**. Street View shows
  small square mezzanine or attic windows just under the cornice on the front.

## Massing objects (collection `FRICK_FINE_ARTS_MASSING`, 25 objects, 382 tris)

All main roofs have **slope 0.40 (21.8 deg)**: robust plane fits give 0.393-0.406 on every main slope, with a
residual median of 0.03 m. The front wing's court slope is the one exception at 0.737. **Every ridge is at 13.3.**
Roof solids are convex hips over the **eave outline** (the lidar edge). Their overlaps make the valleys. Walls stand
inside the eave line, as measured from the lidar facade returns under the eaves:

| object | what | numbers (u, v, z) |
|---|---|---|
| `M_Roof_Rear` | rear (SE) wing, full width | eaves u -588.75..-530.55 x v 189.62..206.0. Planes reach 13.3 at v 196.46 (S) and 199.18 (N), u -581.79 (SW end) and -537.44 (NE end). **Flat ridge deck at 13.3** for v 196.5..199.2 (grey membrane or lead in Google 3D, with one small rooftop unit) |
| `M_Roof_RearCourt` | court side of the rear wing between the side-wing ridges | N eave v 209.7 at slope 0.427, reaching 13.3 at v 203.1 |
| `M_Roof_SW` | SW wing plus the SW front pavilion | eaves u -587.2..-574.0, front v 244.9. Ridge u -580.46; the front hip reaches 13.3 at v 238.0 |
| `M_Roof_NE` | NE wing plus the NE front pavilion | eaves u -555.5..-541.75, front v 244.7. Ridge u -548.43; the front hip reaches 13.3 at v 237.8 |
| `M_Roof_Front` | front wing between the pavilions | between the side ridges. Outer eave v 241.1 (the recess) at slope 0.406; court eave v 230.15 at slope 0.737. Ridge v 234.3 |
| `M_Wall_Rear / _RearCourt / _SW / _NE / _Front` | wall blocks from below grade to 10.25 | outer walls 0.65 m inside the eave: SW u -586.55, NE -542.4, rear v 190.27, front recess 240.45, pavilion fronts 244.25 / 244.05, NE-extension end u -531.2 and its N face v 205.35, SW step u -588.1. Court walls (above the lean-tos) and the pavilion faces into the recess are 0.35 m inside: u -574.35 / -555.15, v 209.35 / 230.5 |
| `M_Cloister_W/E/S/N` | lean-to arcade roofs round the open court, mitred at the corners | the court (inner eave) is u -569.3..-559.8 x v 213.37..226.44, at **7.9**. The roofs rise away from the court at 0.23 (W, E) and 0.26-0.27 (N, S) to 8.8-9.1 at the wing walls. They are solid down to the ground for now |
| `M_CupolaBase`, `M_CupolaBaseRoof` | square rotunda block over the rear centre | roof eave u -573.9..-555.5 x v 189.0..206.85 (it projects 0.6 m past the rear wing on the SE face). Walls 0.6 m in (rear wall v 189.6 from facade points). Eave **14.7**; a low hip at 0.40 rises under the drum |
| `M_Drum`, `M_DrumEave`, `M_DrumRoof` | octagonal cupola, faces square to u / v and to the diagonals | walls apothem 5.8 to 19.45. Eave apothem 6.25 at 19.72. Tile pyramid to the **apex at 22.15** (lidar max 22.16; no lantern) |
| `M_RearAnnex` (+ `_ParS/_ParW/_ParE`) | one-storey flat block behind the cupola base | u -572.4..-557.1 x v 184.2..189.8. Deck 6.25 and parapet 7.75 (0.6 m thick, 0.7 m on the SE face). Google 3D shows it as a roof terrace with a stone parapet |
| `M_SWAnnex` | low flat block off the SW rear corner, on falling ground | u -607.6..-587.7 x v 195.8..202.85, flat top **1.95**. Its grade falls from 0.6 at the building to -1.9 at the far end. Google 3D shows a flat grey roof with walls and a curving path beside it. Probably a lower-level entrance, service area or link |
| `M_NEAnnex` | small flat block in the NE re-entrant corner | u -541.35..-535.8 x v 205.0..209.8, top **6.65** |

Materials: `MAT_Limestone` (walls), `MAT_RoofTileRed` (every pitched roof face, including the cupola), and
`MAT_RoofMembraneLight` (annex decks). The flat ridge deck of `M_Roof_Rear` currently gets tile colour, because the
massing assigns material by face normal. The facade pass should make that strip `MAT_RoofMembraneLight`.

## For the facade pass

- **Front (NW, v 240.45 recess / 244.25 pavilions, faces Schenley Plaza and the fountain).** The two pavilions
  (u -586.55..-574.35 and -555.15..-542.4) project 3.8 m. Between them the recess is about 19.2 m wide.
  - **Main entrance** (Street View, Dec 2018): **three tall wooden double doors** with raised panels, in plain
    limestone surrounds. Each door has a moulded cornice hood, and the centre hood is a little higher. The doors are
    at the terrace level (about 2.45).
  - Above the centre door is the round **Frick portrait relief** (Malvina Hoffman, 1965). Over it is the carved
    inscription **"HENRY CLAY FRICK / FINE ARTS BUILDING"** in roman capitals, two lines just under the cornice. Draw
    it as a `SIGN_` panel with `text` and the `roman` font, carved effect. Never use boxes for the letters.
  - Small square windows sit high in the recess walls near the pavilion corners. The wall is ashlar limestone in
    large blocks.
  - In front, the lidar sees the terrace at 2.45 across the recess (v 240.45..~246.5). There are curved low walls or
    balustrades at 3.0-3.3 around v 245-249, fanning out to u -577 / -553. These are probably curved steps down to
    the plaza at 0.9-1.0: about 1.5 m, or roughly 9 risers. Check the step count in Street View before you model it.
- **SW and NE sides.** These are two storeys of regular rectangular windows. Count the bays in Google 3D or Street
  View. The SW side has a curving path or exedra wall near the front corner. The NE side is mostly hidden by trees.
- **Rear (SE).** The cupola base faces SE with a row of **arched windows** high up (about 5, Google 3D), over the
  rear annex roof terrace. The rear wing ends are tall plain walls, including the NE-extension end at u -531.2.
- **Cupola.** An octagonal drum with round (oculus) windows, one per face, under a projecting eave, then the tile
  pyramid. In Google 3D the drum walls read light (stucco or stone) like the main walls.
- **Cloister.** An open court with round-arched arcades under the lean-tos (Google 3D shows 4-5 arches a side). The
  massing pieces are solid. The facade pass should open the arcades: arcade line about 0.3-0.5 m inside the court
  eave (u -569.3 / -559.8, v 213.37 / 226.44), with the walk floor at about 2.75. The court holds a fountain and the
  Annunciation figures (lidar returns at 2.6-4.8): that is landscape or detail, not massing.
- **Cornice.** A dentil cornice all round at the eave (10.15-10.6), and on the cupola base (14.4-14.7) and the drum
  (19.35-19.72).

## Entrances (for the facade pass to confirm)

- **Main**: three double doors on the front recess wall v 240.45, centred near u -564.8 (spread over about 12 m),
  sill about 2.45 on the terrace. Steps go down to the plaza at 0.9-1.0. The fountain is on this axis, about 15 m
  out.
- The SW annex (top 1.95, its grade -1.9..0.6) and the rear annex probably hold the lower-level or service doors. The
  library and gallery may also have side doors on the NE / rear. Not yet verified: check Street View.

## Lidar fit (2026-12-11)

`node scripts/hero.mjs verify frick_fine_arts`:

- Roof residual over **795 flat-ish cells: median |r| 0.133, p95 0.268, bias -0.133.** The bias is the 1 m
  max-surface DSM on 0.40 slopes: a cell's max sits about 0.2 m above its centre. Per raw point
  (`src/point_check.py`, 50k points within 1.5 m): **median +0.03, median |r| 0.046, p95 0.155**. Main roofs 0.048 /
  0.149, cloister 0.020 / 0.073, cupola-base roof 0.064, drum roof 0.042, and the annexes 0.04-0.08. Only 0.2% of the
  points over the model are more than 1.5 m above it, and those are overhanging tree crowns. Of the points more than
  1.5 m *below* the model top, 92% are within 0.9 m of an eave line: facade returns under the cornice overhang.
- `iou_lidar_tolerant` **0.877**, `iou_osm` 0.869. OSM is shifted about 0.8 m toward +v and narrower than the eaves.
  - **The 390 lidar-only cells are all trees or site features** (`src/iou_cells.py`):
    - 293 rough multi-layer crowns
    - 40 smooth crown tops 6-21 m above grade
    - 25 cells with no raw points (DSM filled under crowns)
    - 12 cloister-court contents (fountain and statues, 2.6-3.8 m)
    - 11 in the front recess: the entrance terrace balustrade, plus two 7-9 m features flanking the doors near the
      pavilion corners (u -573..-571 and -558..-556, v 241-243), probably clipped evergreens
    - 10 low scrub or tree skirts

    The trees crowd the NE side (u > -541) and the NW / W corners.
  - **The 29 model-only cells are all `M_SWAnnex`.** Its top, 1.95, matches the DSM (1.9-2.0). The ground there is
    -0.5..0.1, so the annex stands 2.0-2.45 m high. The model counts as covered above 2.0 m, but the lidar mask
    needs 2.5 m, so these cells come from the threshold gap, not a modelling error.
  - **The export pass needs `--accept-iou "trees crowd the NE side and the W/NW corners, plus the cloister fountain/statues and the entrance-terrace balustrade/evergreens, are lidar-only; the 29 model-only cells are the 2.0-2.45 m SW annex (model top 1.95 = DSM) between the 2.0 m model and 2.5 m lidar coverage thresholds"`.**
- `model_max_z` 22.15 against `dsm_max_in_footprint` 22.12.
- Triangles: 382. Shadow proxy 376 / 3000; collider 376 / 16000 (`node scripts/hero.mjs stats frick_fine_arts`).

## Uncertainties

- The two 7-9 m features flanking the entrance. Evergreens are likely, but lanterns or flagpoles are possible.
- What the SW annex is (sunken service court, lower entrance, or covered link), and where its doors are.
- The NE annex (6.65) is small and half under a tree. Its use is unknown.
- The front wing's steep court-side slope (0.737) is measured, not explained. It may be a clerestory or monitor face
  over the lobby. Check it in Google 3D from the court.
- The pavilion faces into the recess are set 0.35 m inside the eave. The lidar facade points there are ambiguous
  (0.1-0.8 m).

## Facades (pass 2, 2026-12-11)

Script: `src/facades.py` (headless; re-runs `massing.py` in-process, then builds the facades and saves). Collections
under `FRICK_FINE_ARTS`: `_FACADE_NW / _NE / _SE / _SW / _COURT`, `_ENTRANCE`, `_ROOFS`, and the detail collections
`_WINDOW_DETAIL`, `_TRIM_DETAIL`, `_DENTIL_DETAIL`, `_RAIL_DETAIL`, `_ROOF_DETAIL`, `_LIGHT_DETAIL` (`cm_collide = 0`).

Imagery (reference only, nothing saved or traced; all under the render lock, tab closed, lock released): Google 3D from
the NW (front), straight down, SE (rear), S (SW end and SW annex) and NE (hidden by trees). Street View user panoramas
at the Mary Schenley fountain (May 2014 head-on, Nov 2016).

### What the pass changed in the massing
- **Every outer wall, both pavilion faces into the recess and the four court walls are moved 0.30 m inward** (`D`).
  The `facades.py` exec edits `o = OVH` and the court-wall offsets, and does not touch `massing.py` itself. A 0.30 m
  limestone skin stands on the lidar wall line in front of them, so every window and door is recessed 0.30 m. The
  skins run to the convex corners and 0.30 m past the re-entrant ones, so no gap opens at a corner.
- **Cloister**: the four solid lean-tos are rebuilt. The walk block now stops 0.30 m behind a **glazed round-arched
  arcade** 0.45 m inside the court eave (arcade line u -569.75 / -559.35, v 213.82 / 225.99). The sides carry 5
  arches (W, E: 2.43 m pitch, openings 1.91) and 4 arches (N, S: 2.60 m pitch, openings 2.08), springing 5.95, with
  imposts, archivolts and a frieze at 7.28-7.48. New `M_CloisterEave_*` slabs (soffit 7.62, top on the same lean-to
  planes) carry the 0.45 m overhang to the lidar eave line. The court floor is a paved slab at **2.75**. The arches
  are **glazed**, because the Lochoff paintings hang in the cloister walk (an assumption, see Uncertainties).
- `M_Roof_Rear`'s flat ridge deck (z 13.3) is now `MAT_RoofMembraneLight`.

### Elevations
- **Storeys**: main floor about 2.45-2.75. Lower windows are 1.45 x 2.60 (sill 3.15, head 5.75), with a transom and
  centre mullion. Upper windows are square, 1.45 x 1.40 (7.95-9.35), just under the frieze, as in Street View. Each
  window has a moulded architrave proud 0.10 and a projecting sill. Frames are dark bronze and glass is `MAT_GlassDark`.
- **Bays**: the pavilion fronts have **2 bays** each (Street View, May 2014). Each pavilion face into the recess has 1.
  The SW and NE wing sides have **9** each, and these counts are not verified (NE hidden by trees, SW only partly seen
  in Google 3D). The rear has 3 bays SW of the rotunda block and 6 NE of it. The NE-extension end has 3 and its N face
  2 (the lower one only where the NE annex does not stand). The rear wing's SW end has **3 upper windows only**
  (Google 3D) plus the service door.
- **Trim**: a water table / plinth runs to 2.60 with a cap to 2.72, with a string course at 6.75-6.95. The cornice is
  a frieze 9.55-9.75, a **dentil course** (0.14 m blocks at 0.30 m) at 9.85-10.03 and a bed moulding to the 10.15
  soffit, all round, including the court walls. The rotunda block and drum get the same treatment at 14.4 / 19.3.
- **Rotunda block, SE face**: **six round-arched windows in three pairs** (Google 3D from the SE), 1.10 wide, sill
  10.9, crown 13.1. The NE, NW and SW faces are blank: little of them shows above the roofs.
- **Drum**: one **oculus** per face (8, diameter 1.04 glass, moulded ring 1.40) at 17.85, between a base band (16.05-16.35,
  where it clears the rotunda roof) and a frieze and bed moulding under the drum eave.
- **Roofs**: tile caps on every convex ridge and hip of the hip roofs, the rotunda roof and the pyramid. One rooftop unit
  (3.1 x 2.5 m, top 14.45) stands on the N edge of the ridge deck at u -581.3..-578.2, v 198.9..201.4. The lidar
  shows only this one, at 14.4-14.5. Copings go on the rear-annex parapet, the NE annex and the SW annex. The SW
  annex coping is flush with its 1.95 top, so the threshold cells do not grow.

### Entrances
- **Main entrance (NW, faces Schenley Plaza and the fountain)**: three panelled oak double doors, 1.90 m wide, sill
  **2.45** on the terrace. The two outer doors are 3.10 m high and the centre one 3.30 m. Each sits in a 0.24 m
  architrave under a cornice hood on consoles, and the centre hood is higher (Street View). World xy of the door
  centres: (-492.46, -360.35), (-494.45, -363.71), (-496.43, -367.06). Above the centre door is the **Frick portrait
  roundel** (moulded ring r 0.92 with a raised disc, centre z 7.25). Above that is `SIGN_1` (8.6 x 0.95 m panel at
  8.45-9.40, `text` "HENRY CLAY FRICK\nFINE ARTS BUILDING"). Two small square windows (0.9 m) sit high in the recess
  wall near the pavilion corners.
  - **The approach**: the paved **terrace** at 2.45 fills the recess and runs out to a front balustrade on the
    entrance axis (v 248.3). It joins the two curved **stair arms of the horseshoe**, which bend outward round the
    sunken lawn (centres u -570.0 / -559.5, v 253.0, radii 4.7-7.7: a fit to the lidar balustrade arcs). The arms
    then run straight NW to the plaza at v 257.8.
  - **Steps**: each arm is a landing at terrace level, then **9 risers of 0.172 m** with 1.20 m treads, down to the
    plaza at 0.90. The feet of the arms are at world (-515.38, -364.63) for the SW arm and (-503.72, -344.92) for the
    NE arm.
  - **Balustrades**: stone, 0.86 m high with plinth, balusters and handrail, run on both sides of each arm and along
    the terrace front, with pedestals at the ends and corners. The terrace slab and treads collide, and so do the
    balustrade plinth and rail. The balusters are `_RAIL_DETAIL`.
  - Two lantern posts stand on the terrace by the pavilion corners (Street View shows one each side of the doors).
- **Service / lower-level door (SW end of the rear wing)**: a dark steel double door, 1.90 x 2.55, at grade **0.70**,
  world (-465.46, -407.97). It sits next to the SW annex and faces SW: Google 3D shows a dark opening at the foot of
  that wall beside the sunken drive along the annex.
- No other public doors could be seen. The NE side is under trees, and the rear annex (roof terrace) may have doors
  on its SE face.

### Landscape hand-off
- The **sunken lawn inside the horseshoe** (plaza level about 0.9), its planting bed along the terrace retaining wall,
  and the walks that continue from the two stair feet. Do not add steps here: the arms are in the hero.
- The **two clipped evergreens** at the pavilion corners on the terrace (u -573..-571 and -558..-556, v 241-243,
  7-9 m in the lidar). Street View shows tall dark conical yews / arborvitae. These are the lidar-only cells in the
  recess.
- The **Mary Schenley Memorial Fountain** about 15 m out on the axis, and the plaza paths.
- **Cloister court contents**: the fountain and the marble Annunciation figures on the 2.75 court floor (lidar 2.6-4.8).
- The **sunken service drive** along the SE side of the SW annex, down to the service door.

### Lidar check after the pass
`node scripts/hero.mjs verify frick_fine_arts`:
- Roof median 0.134, p95 0.269, bias -0.130 over 795 cells (massing: 0.133 / 0.268).
- `iou_lidar_tolerant` 0.8743 (massing 0.8769), `iou_lidar` 0.789, `iou_osm` 0.865. Lidar-only cells 390 (unchanged).
  `model_max_z` 22.24: the pyramid hip caps sit 0.09 over the 22.15 apex.
- **Model-only cells: 39**, made up of:
  - the same 30 SW-annex threshold cells (29 before);
  - **9 cells on the entrance-terrace balustrade and its pedestals**. The lidar sees these at 3.0-3.4, which is 2.1-2.5
    m above the plaza: under the 2.5 m lidar coverage threshold but over the model's 2.0 m.
- The small IoU drop is these 9 real features.
- Proposed waiver for the export pass: `--accept-iou "trees crowd the NE side and the W/NW corners, plus the cloister fountain/statues and the entrance-terrace evergreens, are lidar-only; the model-only cells are the 2.0-2.45 m SW annex (model top 1.95 = DSM) and the entrance-terrace balustrade (lidar 3.0-3.4 = 2.1-2.5 m over the plaza), both between the 2.0 m model and 2.5 m lidar coverage thresholds"`.

### Budgets
`node scripts/hero.mjs stats frick_fine_arts`: **29,138 triangles**, 219 objects, **7 materials** (`MAT_Limestone`,
`MAT_RoofTileRed`, `MAT_RoofMembraneLight`, `MAT_GlassDark`, `MAT_DarkBronze`, `MAT_DoorWood`, `MAT_Concrete`), shadow
proxy 424 / 3000, collider 14,422 / 16,000 (the balustrades take most of it; if the export pass adds geometry, thin
the balusters first). The sign check passes.

### Sign style (for the integrate step, `data/signs.json`; a lane does not edit it)
`frick_fine_arts / SIGN_1`: `{"text": "HENRY CLAY FRICK\nFINE ARTS BUILDING", "style": {"font": "roman", "colour":
"#cfc6b4", "background": "none", "align": "center", "effect": "carved", "tracking": 0.12}}`. Carved roman capitals in
the limestone over the roundel. The two lines are the same size.

### Check renders (`renders/facades/`, Workbench)
`front_axis`, `entrance_close`, `front_nw_corner`, `aerial_nw`, `rear_se`, `sw_service` and `court_aerial` were
compared with the Street View and Google 3D views above. Eye level is 1.6 m over the lidar ground.

### Uncertainties (facades)
- Bay counts on the SW and NE wing sides (9) and the rear (3 + 6) are spaced evenly, not counted: trees hide them.
- The cloister arcades are **glazed**. That rests on the paintings in the walk, not on a photo of the court.
- The horseshoe arms are drawn as continuous flights of 9 risers. They may be a ramp with a few steps at the foot.
  The lidar only fixes the balustrade arcs and the 2.45 terrace.
- The rear annex's SE face is left blank: no window could be seen.
- The front wing's steep court-side slope (0.737) is kept as the massing measured it.
