# Carnegie Library of Pittsburgh - Main (Oakland), `carnegie_library_oakland`: massing notes (pass 1)

OSM `way/31899524`, 4400 Forbes Ave. **Not CMU** (`cmu:false`). Only this outline is in scope: the library block at
the west / south-west end of the Carnegie Institute. It abuts the **Carnegie Music Hall** (`carnegie_music_hall`, north,
way/154257484) and the **Carnegie Museum of Natural History** (`carnegie_natural_history`, north-east and east,
way/154257481), both modelled in parallel lanes, and is near the existing `carnegie_museum_of_art` hero (east).

## Facts (published)

- Longfellow, Alden & Harlow, dedicated 5 Nov 1895 in the Music Hall; enlarged by Alden & Harlow (1907). Italian
  Renaissance, buff sandstone. Carnegie had the two original towers removed in 1907.
- 47 names of scientists, authors, artists and musicians are carved along the top of the exterior (TribLIVE, 125th
  anniversary article). Which names sit on this block's frieze is not confirmed: the facade pass must read them from
  Street View, and lettering must be real font glyphs (`SIGN_*` panels with `text`, `font: roman`, `effect: carved`
  in data/signs.json), never strokes. Use a `(...)` note panel where the wording is not legible.

Sources for the manifest:
- https://www.carnegielibrary.org/clp_location/main-oakland/
- https://triblive.com/local/carnegie-museum-and-library-complex-in-oakland-turns-125-years-old-thursday
- https://en.wikipedia.org/wiki/Carnegie_Library_of_Pittsburgh
- USGS 3DEP lidar (2024)

## Frame and lidar

Plan frame `TH = 18.5°` (CCW from east), **the same frame as `carnegie_museum_of_art`**: **u** runs ENE (parallel to Forbes
Ave), **v** runs NNW. `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH` (helper `W(u, v)` in `src/massing.py`).
The AOI now reaches x −600, so ref.json covers the whole outline with lidar (237k points); no extension script needed.

The building is an **E in plan**, open to the west: a north range and a south range (both hipped at their west
pavilions), a central N-S range between them whose west face is the entrance court, and an E-W middle wing between two
light wells, with a later flat-roofed **stack block** filling the east side of the courtyard.

All roof pitches are 30° (0.58–0.62). Plane fits: median |r| 0.02–0.06 m.

## Massing objects (`CARNEGIE_LIBRARY_OAKLAND_MASSING`, 37 objects, 572 tris)

Walls (`M_Body_*`) go up to the cornice band. The roof solids carry a 0.6 m cornice overhang and a 1.0 m cornice band
below the eave, so the cornice line in the massing is the lidar roof edge.

| Object | Plan (u, v) | Heights (z, local) | Notes |
|---|---|---|---|
| `M_Body_N_W`, `M_RangeN_W` | u −522.5..−514.7 × v −79.5..−63.3 (cornice −523.1 / −80.1 / −62.7) | eave ≈ 20.1, ridge **25.40** at v −71.35 | NW pavilion, hipped west end (hip apex u −514.4). Its north face is exposed west of u −514.7 |
| `M_Body_N_E`, `M_RangeN_E`, `M_RangeN_E2` | u −514.7..−450.3 × v −79.5..−64.6 | ridge 25.40 (W of u −483.5), 25.28 (E of it) | north range. **North face at v −64.6 is a party wall**: the Music Hall's roofs / pediment (u −514..−482) and the Natural History hall wall (31.8, u −481..−447) stand at v −64.5..−63.5 |
| `M_Body_S`, `M_RangeS`, `M_RangeS_E` | u −522.5..−450.3 × v −131.45..−115.4 (cornice −132.05 / −114.8) | eave ≈ 20.1–20.3, ridge **25.40** / 25.28 at v −123.4 | south range = the **Schenley Dr front**, hipped at the SW pavilion. South wall face measured at v −131.2..−131.6 |
| `M_Body_C`, `M_RangeC`, `M_RangeC_N` | u −512.2..−487.6 (cornices −512.5 / −487.0) | eaves 17.5 (W) / 17.9 (E); flat crest **24.35** at u −500.9..−497.45 | central N-S range. Its crest dies into the south range at v −121.6, but **runs on north across the north range's north slope to the party wall** (`M_RangeC_N`, v −69.6..−64.6) |
| `M_Loggia` | u −515.0..−511.9 × v −103.4..−91.8 | flat **16.75** | the colonnaded entrance pavilion in the west court (Street View: 3 arched doors at the top of a broad stair, a colonnade above) |
| `M_Body_Mid`, `M_Wing_Mid` | u −487.6..−466.4 × v −103.6..−91.5 (cornices −104.1 / −90.9) | ridge **21.5** at v −97.2, eaves ≈ 17.6 | middle wing between the wells. Its hip end (apex u −472.6) runs into the stack, which cuts it at 18.7 |
| `M_Stack` | u −466.7..−452.0 × v −117.4..−76.9 | flat **27.90** (parapet 27.95) | book-stack block, tall grid windows on its west face (Google 3D); it rises through both range roofs |
| `M_Stack_Pent` | u −462.3..−459.6 × v −99.8..−97.3 | 30.10 | penthouse |
| `M_Strip_E` | u −452.2..−450.3 × v −115.4..−79.5 | 19.50 | low gutter roof between the stack and the Natural History party line |
| `M_XGable_NH` | u −462.0..−450.3 × v −132.05..−123.7 | ridge 25.2 at u −453.1, slopes 0.57 / 0.56 | the Natural History **south wing's N-S gable** (it abuts the library's south front at u −464.85..−450.3) runs north over the south range into its ridge. Inside this outline, so modelled here; **the NH lane should continue the same ridge south** |
| `M_Turret`, `M_Turret_Roof` | centre (−499.25, −131.6), r 5.5 (wall returns r 5.4 about v −131.8) | wall to 17.2, conical roof to **18.9** at the main wall | round bay on the south front, under the main cornice |
| `M_WellN_Deck` | north light well u −487.6..−466.7 × v −91.5..−79.5 | **3.55** | well floor at main-floor level (DSM 3.57) |
| `M_WellN_Roof` | u −479.0..−466.7 | 8.3 (W) → 6.6 (E) | low roof over the east half of the north well |
| `M_WellN_Unit`, `M_WellN_Tower` | u −487.6..−484.5 | 6.5; tower 15.15 at v −90.9..−88.2 | units / a stair or lift head against the middle wing |
| `M_WellS_Base`, `M_WellS_Tooth_1/2` | south light well u −487.6..−466.7 × v −115.4..−103.6 | base roof 9.35; two **north-light sawtooth skylights** (u −483.0..−467.0): rise 9.35→12.0 from v −114.4 / −109.4, glazed vertical faces at v −110.2 / −104.9 | the skylit room in the south well (glass faces north, `MAT_SkylightGlass`) |
| `M_WellS_Block`, `M_WellS_Tower` | SW corner of the south well (u −487.6..−482.6, v −115.4..−110.6); tower u −486.2..−484.2 | 21.15; tower 15.1 | |
| `M_Chimney_C1..C4`, `M_Vent_CE`, `M_Chimney_NE`, `M_RoofHouse_SW`, `M_RoofHouse_NE` | see `ROOF_BITS` in `src/massing.py` | 22.1–26.0 | chimneys on the central crest (u ≈ −499 at v −120.5, −111.5, −84.5, −74.5), a vent and roof houses |

Materials (shared names): `MAT_Sandstone` (**new**, buff sandstone (0.62, 0.55, 0.44); the Music Hall and Natural History
lanes should use the same name and colour), `MAT_SeamRoofGrey` (pitched roofs: grey-brown with fine down-slope seams in
Google 3D, so seamed metal or slate; the facade pass should confirm), `MAT_RoofMembrane` (stack, flat roofs),
`MAT_SkylightGlass` (sawtooth glazing).

## Ground and floors

- Ground: south (Schenley Dr side) 1.7–1.8; west 1.0–1.8 (lawn falling to 0.2 at the Schenley Drive Extension kerb);
  the entrance terrace at the top of the west stair is about **3.2** (points 3.22–3.26 at u −516).
- **Main floor about 3.3–3.6**: the entrance terrace (3.2) and the north well floor (3.55). The facade shows a raised
  basement under it (small windows near grade on the south and west faces).
- Storeys (Street View, Apr 2024 / Nov 2024): a rusticated ground (main) storey with rectangular windows, an upper
  storey with tall round-arched windows and roundels between them, then a frieze band (the names), and the cornice.
  Estimated levels: main floor 3.4, upper floor about 10.5, frieze about 17.5–19.3, cornice top 20.1–20.3 on the ranges,
  17.5–17.9 on the central range, 16.75 on the loggia. Floor-to-floor is unknown: take about 7 m per storey.
- Matching the neighbours: the Music Hall and Natural History lanes should carry the same cornice top (≈ 20.2) and roof
  pitch (30°) where their ranges continue the library's (the north range and the south range both run on east past
  u −450.3 into the Natural History with the same ridge 25.25–25.3).

## Elevations (Google 3D obliques from 8 headings + top-down, Street View; reference only)

- **West / entrance court (Schenley Drive Extension, u −522.5)**: two pavilions (NW, SW) with hipped roofs, three
  round-arched windows upstairs and a stone balcony on brackets on the SW pavilion; the recessed court face (u −512.2)
  between them has round-arched upper windows with roundels, and the **loggia** (u −515..−512) in the middle: three
  arched doorways at the top of a broad stair, a colonnade of about six columns above, cornice at 16.75. A low stone
  sign "CARNEGIE LIBRARY OF PITTSBURGH" stands on the lawn in front of the NW pavilion (landscape, not the hero).
- **South (Schenley Dr, v −131.45)**: the long front of the south range, round-arched upper windows in a regular rhythm,
  rectangular windows below, the round **turret** at u −499.25 (windows on two levels, conical roof under the main
  cornice). East of u −464.85 the Natural History south wing abuts.
- **North (v −63.3 / −64.6)**: only the NW pavilion's north face (u −522.5..−514.7) is exposed; the rest is party wall.
- **Courtyard**: the stack's west face (u −466.7) is a grid of tall dark windows over both wells (Google 3D). The wells'
  walls are plain sandstone with arched windows.
- **Roof**: grey-brown pitched roofs with chimneys on the central crest and the stack's flat roof with a penthouse.

## Lidar check (`node scripts/hero.mjs verify carnegie_library_oakland`)

`roof_residual_median_abs` **0.09**, `roof_residual_p95_abs` **0.40**, `roof_bias_median` −0.03,
`cells_model_only_beyond_1m` **0**, `iou_lidar_tolerant` **0.842**, `iou_osm` 0.941, cells compared 1041.
`gate_missed` []. `targets_missed` is the IoU only, **waived** with `--accept-iou`. `src/iou_cells.py` reproduces the
tolerant IoU exactly (0.8417) and attributes all 936 lidar-only cells; none lies inside the massing plan:

| cells | cause | inside OSM outline |
|---|---|---|
| 646 | the abutting Carnegie Museum of Natural History (separate lane) | 17 |
| 232 | the abutting Carnegie Music Hall (separate lane) | 36 |
| 58 | Schenley Dr trees and shrubs (point z-std 1.9) | 0 |

The 53 cells inside the OSM outline are the strip v −64.6..−62.6 along the north edge: the OSM outline runs about 2 m
past the measured party wall into the Music Hall's roofs and the Natural History hall wall (31.8).
My own point-by-point residual over every roof cell (slopes included, 0.5 m grid): median |d| 0.12, p95 0.46.
**The export pass must pass the same waiver**:

```
node scripts/hero.mjs verify carnegie_library_oakland --accept-iou "All 936 lidar-only cells lie outside the massing plan and are not library structure (src/iou_cells.py): 646 the abutting Carnegie Museum of Natural History and 232 the abutting Carnegie Music Hall (separate hero lanes; 53 of them inside the OSM outline, which runs ~2 m past the measured north party wall at v -64.6 into their walls), 58 Schenley Dr trees and shrubs. 0 model-only cells; roof residual median 0.09 m, p95 0.40 m."
```

## Scripts (`src/`)

- `massing.py`: rebuilds `CARNEGIE_LIBRARY_OAKLAND_MASSING` and saves; also writes `src/_plan.json`. Every number is a
  named constant at the top with its lidar evidence.
- `iou_cells.py`: attributes the lidar-only cells. Run from `pipeline/` after `massing.py`.
- `renders/massing_sw.png`, `massing_se.png`, `massing_court.png`: WORKBENCH checks of the massing.

## Uncertainties

1. **Party lines.** The east cut at u −450.3 is the OSM line (the lidar gutter is at −450.1), and the ranges' roofs run on
   into the Natural History with the same ridge. The north wall at v −64.6 is where the neighbours' higher walls start in
   the lidar. The Music Hall / Natural History lanes must meet these lines and not overlap them.
2. `M_XGable_NH` is the Natural History south wing's roof inside the library outline. If the NH lane also models it
   north of v −130.4, one of the two must drop it.
3. The well infills (deck, low roof, units, towers, sawtooth skylights) are measured from sparse returns (glass, small
   units). The 8.2 m scattered returns over the west half of the north well (u −486..−479) look like a light canopy or
   tree and are not modelled.
4. Floor levels are inferred from the terrace, the well floor and the cornice heights, not drawings.
5. The roof material (seamed metal vs slate) and the exact frieze names are for the facade pass to confirm.

## Facades (pass 2, `src/facades.py`)

Run: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_library_oakland.blend --python
blender/reference/carnegie_library_oakland/src/facades.py` (re-execs `massing.py` without saving, rebuilds every other
child collection, box UVs, lidar check, saves).

**Evidence** (reference only, nothing saved or traced): Street View photospheres by David Sadd, Dec 2019, at the foot of
the west stair (frontal view of the entrance court) and on the Schenley Dr lawn south of the turret (16-25 deg FOV
close-ups of the frieze); Daniel Klein, Apr 2024, on the Schenley Dr walk (the turret and the seven bays east of it up to
the Natural History south wing).

**Materials** (now shared with the `carnegie_music_hall` / `carnegie_natural_history` lanes): `massing.py` was changed so
`MAT_Sandstone` = (0.62, 0.58, 0.50), the siblings' value, and the pitched roofs + turret cone use **`MAT_MetalRoof`**
(0.42, 0.42, 0.40), the siblings' name and value (the roofs read grey with fine down-slope seams: metal). `MAT_SeamRoofGrey`
is gone. New here: `MAT_SandstoneDark` (0.36, 0.33, 0.27; channel joints, sunk roundel discs and balustrade panels).
Shared: `MAT_GlassDark`, `MAT_DarkBronze` (sash bars, door leaves, lanterns, stack spandrels). 7 materials in all.

**Section** (all fronts, from the SW pavilion frontal view scaled to ground 1.5 / cornice 20.2):

| z | element |
|---|---|
| grade-3.1 / 3.1-3.3 | smooth plinth (0.06 proud) with basement windows 2.05-2.85 / water-table moulding |
| 3.3-8.35 | rusticated main storey, channel joints every 0.55; rectangular windows 4.7-7.3 (1.5 wide) with eared surrounds, sill and hood |
| 8.35-8.7 | band course (0.2 proud) |
| 10.45-10.6 | sill course; biforate round-arched windows: sill 10.6, spring 13.15, half-width 0.95 (0.8 on the court front), archivolt 0.24, two lancets + colonnette + oculus; impost course at the spring |
| 15.2 | roundels (r 0.45) between the arches |
| 15.85-16.05 | string course |
| 16.3-16.9 | plain band with the carved names (SIGN panels) |
| 17.2-18.5 | frieze of sunk panels, one per bay |
| 18.6-19.1 | bed mould + modillions (0.9 m pitch) under the corona = the massing roof solid's 1.0 m band and 0.6 m overhang |

The court front (u −512.2) has the lower corona (band bottom 16.66): modillions 16.4-16.66, no frieze.

**Bays**: south front 3 west of the turret (s 3.85 / 8.05 / 12.25 from the SW corner) and 7 between the turret and the
NH south wing (u −493.75..−464.85, 4.13 m pitch); west pavilion faces 3 each with a stone **balcony** on brackets
(slab 9.55-9.95, solid balustrade with sunk panels to 10.9); pavilion returns into the court 2 each; court front 3 main
+ 4 arched each side of the loggia; turret 4 windows on both storeys on segments 1/4/7/10 of its 12-gon, a **door at
grade** on its east flank (segment 10; Apr 2024 pano), turret corona 16.75-17.16 (0.42 proud) under the cone, roundels
between the upper windows. NW pavilion north face: only u −522.5..−518.9 is exposed (the Music Hall auditorium starts at
u −518.9), so courses + one roundel, no windows.

**Entrance loggia** (`M_Loggia` split into `M_Loggia_Base` to 9.0, `M_Loggia_Back` 1.6 m behind the front,
`M_Loggia_PierS/N` 0.8 m corner piers and `M_Loggia_Top` 15.0-16.75; the top view is unchanged): three arched doorways
(dark double doors from the terrace 3.2 to the spring 6.15, glazed fanlights, keystones), two bronze lanterns, six
columns (shared mesh `F_LoggiaColumn`, linked 6x) at 0.75 m behind the front, five tall windows in the back wall,
entablature mouldings and a cornice cap. **Entrance stair**: terrace 3.2 (2.2 m deep) then 10 risers of 0.148 m (treads
0.4) to grade 1.72, between sloped cheek walls with blocks at the foot (`F_EntranceStair`).

**Light wells and stack** (`_COURT_DETAIL`, 127 windows): rectangular (4.7-7.3) and arched (10.6-13.0+) windows on every
well wall wherever no infill covers the wall (occlusion test against the massing BVH); the stack's west face is a grid
of 1.1 x 2.0 m dark windows with bronze spandrels every 2.3 m (Google 3D), stone coping. Chimney caps in `_ROOFS`.

**Signs (carved names; real font glyphs only, never strokes)**. Read in the Dec 2019 close-ups: the names sit one per
bay on the plain band east of the turret, cut with V for U. West of and over the turret the band is blank.

| node | wording | where |
|---|---|---|
| `SIGN_1` | RVMFORD | south front, 1st bay east of the turret |
| `SIGN_2` | FVLTON | 2nd bay |
| `SIGN_3` | WATT | 3rd bay |
| `SIGN_4` | note: only STEP... legible (probably STEPHENSON) | 4th bay |
| `SIGN_5..7` | notes: not legible (tree / blur) | 5th-7th bays, toward the NH wing |
| `SIGN_8`, `SIGN_9` | notes: the west pavilions' frieze band (lettering not legible) | SW / NW pavilion west faces |

For the integrate step (`data/signs.json` is shared, so not edited here): give `SIGN_1..3` the style used for carved
inscriptions, e.g. `{ "font": "roman", "colour": "#cfc6b2", "background": "none", "align": "center", "size": 0.45,
"effect": "carved", "tracking": 0.12 }` (the letters are about 0.5 m caps, incised, with no tablet). If a later pass reads
the remaining names from better photos, set their wording in the glb (`text`) or with `override: true` in signs.json.

**Renders** (`renders/`, EEVEE / WORKBENCH, eye 1.6 m above REF_terrain at the pano positions): `facades_west.png`
(west stair pano, heading 72), `facades_lawn.png` and `facades_walk.png` (the two Schenley Dr panos), `facades_loggia.png`
and `facades_south_frieze.png` (close-ups), `facades_air_sw.png`. Compared with the panos: the court composition (two
pavilions with balconies, recessed court with 4 + 4 arches, loggia with three doors and the colonnade), the rustication,
the window rhythm on the south front and the turret match. Not modelled: the lawn sign and lamps (landscape), the
balustrade carving (sunk panels only), capitals' volutes, the iron grilles on some basement windows.

**Lidar check after the facades** (`hero.mjs verify` with the waiver above): `roof_residual_median_abs` 0.09,
`roof_residual_p95_abs` 0.401, `roof_bias_median` −0.03, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.8421
(was 0.8417: the entrance stair/terrace now covers two lidar-only cells, so 934 lidar-only cells remain instead of 936;
the waiver text's "936" can be updated in the export pass), `iou_lidar` 0.7853, `iou_osm` 0.9394, `gate_missed` [],
`ok` true. **Stats**: 18,835 visual triangles (massing 620, stone detail 12,518, windows 2,213, court 2,216, west
facade 1,100, signs 108, roofs 60), 7 materials, SHADOW 618 / 3000, COLLIDER 13,441 / 16,000, ok true.

**Facade uncertainties**: the bays west of the turret (3) and on the pavilion returns (2) are counted from oblique views;
the turret window count (4) is from two partial views; the court face rhythm assumes 3 main-storey windows per side;
the lancets' sash pattern and the colonnade's capitals are simplified.

## Export pass (fixes after review, 2026-12-06)

Details in REVIEW.md "Fixes after review". What changed for the neighbours and the integrate step:

- **North party line with the Music Hall is now v -63.0** for u -514.75..-483.5 (`M_PartyN`, the raised gable end wall,
  coping on the lidar up to 28.3). The Music Hall should not extend south of -63.0.
- **East party line (u -450.3)**: the range roofs end on the Natural History cross wings' sections (north ridge v -70.88 at
  25.58, south v -122.90 at 25.45, from `carnegie_natural_history.blend` at 04:05). If the NH lane moves its ridges, re-run
  `facades.py` with `NH_N_*` / `NH_S_*` in `src/massing.py` set to theirs. `M_XGable_NH` follows NH `M_Link_1`'s section;
  NH should continue its east slope into a valley against `M_Cross_C` and stop `M_Link_1` at v -132.05.
- New signs `SIGN_10..18`: FREE TO THE PEOPLE and the court-front author tablets (wording in REVIEW.md); `SIGN_17/18` are notes.
  For `data/signs.json`: the carved roman style of `SIGN_1..3` for `SIGN_10..16`, about 0.22 m letters on the tablets.
- `MAT_MetalRoof` colour change (warm tan, about (0.36, 0.31, 0.25)) should be made in all three Carnegie lanes together.

Verify waiver used (`hero.mjs verify --accept-iou`): "All 882 lidar-only cells lie outside the model and are not library
structure (src/iou_cells.py): about 640 the abutting Carnegie Museum of Natural History and 186 the abutting Carnegie Music
Hall (separate hero lanes; 13 of them inside the OSM outline, a strip along v -64 east of u -483.5 where the outline runs into
the Natural History hall wall), 58 Schenley Dr trees and shrubs. The north party strip (the raised gable end wall to the Music
Hall) is modelled since the export pass. 0 model-only cells; roof residual median 0.08 m, p95 0.35 m."
